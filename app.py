import json
import os
import re
import time
import urllib.request
import urllib.parse
from urllib.parse import parse_qs, urlparse
from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from youtube_transcript_api import YouTubeTranscriptApi
import streamlit as st

load_dotenv()

TONE_MAP = {
    "1": ("humor", "Könnyed, humoros, frappáns, szellemes hangnem."),
    "2": ("szakmai", "Szakmai, hiteles, lényegretörő, üzleti és szakértői hangnem."),
    "3": ("porgos", "Pörgős, lendületes, közvetlen, rövid mondatokkal és erős figyelemfelkeltéssel."),
}

LANG_MAP = {
    "hu": ("hu", "magyar"),
    "en": ("en", "angol"),
    "es": ("es", "spanyol"),
    "fr": ("fr", "francia"),
    "de": ("de", "német"),
    "pt": ("pt", "portugál"),
}

def format_social_unicode(text: str) -> str:
    # Tiszta, ékezethű posztformázás: eltávolítjuk a nyers csillagokat,
    # szebb listajelekre cseréljük a nyers '- ' sorokat, és kisimítjuk a felesleges üres sorokat.
    cleaned = re.sub(r"\*\*(.+?)\*\*", r"\1", text, flags=re.DOTALL)
    cleaned = re.sub(r"\*(.+?)\*", r"\1", cleaned, flags=re.DOTALL)
    cleaned = re.sub(r"(?m)^-\s+", "• ", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


class SocialOutputs(BaseModel):
    ab_hooks: list[str] = Field(
        description="3 különböző nyitó hook variáció az első 3 másodperchez / első sorhoz: 1) kíváncsiság/rejtett tanulság, 2) direkt probléma/ajánlat, 3) sztori/helyi vagy közösségi kötődés"
    )
    short_video_hook: str = Field(
        description="A legerősebb első 3 másodperces figyelemfelkeltő nyitómondat"
    )
    short_video_script: str = Field(
        description="30-45 másodperces TikTok/Reels videó szkript, jól tagolva"
    )
    visual_cues: list[str] = Field(
        description="3-5 konkrét vágási, B-roll vagy képernyőszöveg (on-screen text) javaslat"
    )
    youtube_shorts_pack: str = Field(
        description="Rövid videós csomag fix szerkezetben: külön sorokban 1., 2., 3. címötlet, utána üres sor, majd 'Leírás: ...', majd üres sor és 'Hashtagek: #tag1 #tag2 #tag3'."
    )
    linkedin_post: str = Field(
        description="Figyelemfelkeltő, strukturált LinkedIn poszt ütős nyitással, rövid bekezdésekkel, **kiemelt** részekkel és releváns hashtagekkel"
    )
    facebook_post: str = Field(
        description="Figyelemfelkeltő, pörgős és közösségépítő Facebook poszt: erős nyitósor, **kiemelt** fókuszpontok, emojikkal tagolt felsorolás, ütős záró kérdés és 2-3 hashtag"
    )
    ai_video_prompts: list[str] = Field(
        description="Pontosan 4 részletes, angol nyelvű AI videóprompt (téma, fények, kameramozgás), mindegyik végén fixen '--ar 9:16' paraméterrel."
    )
    x_thread: list[str] = Field(
        description="4-6 részes X (Twitter) thread, posztonként max 280 karakterben"
    )
    newsletter_draft: str = Field(
        description="Rövid hírlevél-vázlat tárgysorral, bevezetővel, 3 fő tanulsággal és záró kérdéssel"
    )


def detect_source_platform(url_or_id: str) -> str:
    raw = url_or_id.strip().lower()
    if not raw:
        return "manual"
    if "youtube.com" in raw or "youtu.be" in raw or (len(raw) == 11 and "/" not in raw and "?" not in raw):
        return "youtube"
    if "tiktok.com" in raw:
        return "tiktok"
    if "instagram.com" in raw:
        return "instagram"
    if "facebook.com" in raw or "fb.watch" in raw:
        return "facebook"
    return "link"


def extract_video_id(url_or_id: str) -> str:
    value = url_or_id.strip()
    if len(value) == 11 and "/" not in value and "?" not in value:
        return value
    parsed = urlparse(value if "://" in value else f"https://{value}")
    host = (parsed.hostname or "").lower()
    if host in ("youtu.be", "www.youtu.be"):
        vid = parsed.path.lstrip("/").split("/")[0]
        if len(vid) == 11:
            return vid
    if "youtube.com" in host:
        if parsed.path == "/watch":
            vid = parse_qs(parsed.query).get("v", [""])[0]
            if len(vid) == 11:
                return vid
        for prefix in ("/shorts/", "/embed/", "/v/"):
            if parsed.path.startswith(prefix):
                vid = parsed.path[len(prefix):].split("/")[0]
                if len(vid) == 11:
                    return vid

    platform = detect_source_platform(value)
    slug = re.sub(r"[^a-zA-Z0-9_-]+", "_", parsed.path.strip("/"))[:28].strip("_")
    if slug:
        return f"{platform}_{slug}"
    if host:
        clean_host = re.sub(r"[^a-zA-Z0-9_-]+", "_", host)[:24].strip("_")
        return f"{platform}_{clean_host}"
    return platform


def _fetch_youtube_oembed_fallback(video_id: str) -> str:
    watch_url = f"https://www.youtube.com/watch?v={video_id}"
    oembed_url = f"https://www.youtube.com/oembed?url={urllib.parse.quote(watch_url, safe='')}&format=json"
    req = urllib.request.Request(
        oembed_url,
        headers={"User-Agent": "Mozilla/5.0"},
        method="GET",
    )
    with urllib.request.urlopen(req, timeout=8) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="ignore"))
    title = str(data.get("title", "")).strip()
    author = str(data.get("author_name", "")).strip()
    parts = [p for p in [title, f"Csatorna: {author}" if author else ""] if p]
    return " — ".join(parts)


def _fetch_generic_oembed_fallback(source_url: str) -> str:
    clean_url = source_url.strip()
    if not clean_url.startswith(("http://", "https://")):
        return ""
    lower = clean_url.lower()
    endpoint = ""
    if "tiktok.com" in lower:
        endpoint = f"https://www.tiktok.com/oembed?url={urllib.parse.quote(clean_url, safe='')}"
    elif "instagram.com" in lower:
        endpoint = f"https://api.instagram.com/oembed/?url={urllib.parse.quote(clean_url, safe='')}"
    if not endpoint:
        return ""
    req = urllib.request.Request(endpoint, headers={"User-Agent": "Mozilla/5.0"}, method="GET")
    with urllib.request.urlopen(req, timeout=8) as resp:
        data = json.loads(resp.read().decode("utf-8", errors="ignore"))
    title = str(data.get("title", "")).strip()
    author = str(data.get("author_name", "")).strip()
    parts = [p for p in [title, f"Szerző: {author}" if author else ""] if p]
    return " — ".join(parts)


def get_transcript(video_id: str, raw_source: str = "") -> str:
    platform = detect_source_platform(raw_source or video_id)
    if platform == "youtube" and len(video_id) == 11:
        ytt_api = YouTubeTranscriptApi()
        try:
            transcript = ytt_api.fetch(video_id, languages=["hu", "en", "de", "es", "fr", "pt"])
            lines = [snippet.text.strip() for snippet in transcript if snippet.text.strip()]
            joined = " ".join(lines).strip()
            if joined:
                return joined
        except Exception:
            pass

        try:
            transcript_list = ytt_api.list(video_id)
            first_transcript = next(iter(transcript_list))
            transcript = first_transcript.fetch()
            lines = [snippet.text.strip() for snippet in transcript if snippet.text.strip()]
            joined = " ".join(lines).strip()
            if joined:
                return joined
        except Exception:
            pass

        fallback_meta = ""
        try:
            fallback_meta = _fetch_youtube_oembed_fallback(video_id)
        except Exception:
            fallback_meta = ""

        if fallback_meta:
            raise RuntimeError(
                f"Could not retrieve a transcript from cloud IP (video found: {fallback_meta}). "
                "Paste the video transcript or your own notes in manual text."
            )
        raise RuntimeError("Could not retrieve a transcript from cloud IP.")

    meta_text = ""
    try:
        meta_text = _fetch_generic_oembed_fallback(raw_source)
    except Exception:
        meta_text = ""

    if meta_text and len(meta_text) >= 15:
        return meta_text

    raise RuntimeError(
        f"A(z) {platform.upper()} linkből automatikusan nem érhető el teljes felirat/szöveg. "
        "Másold be a videó szövegét, leírását vagy a saját jegyzeteidet a kézi forrásmezőbe!"
    )


def _resolve_api_key(override_key: str = "") -> str:
    if override_key and override_key.strip():
        return override_key.strip()
    try:
        if "GEMINI_API_KEY" in st.secrets:
            secret_val = str(st.secrets["GEMINI_API_KEY"]).strip()
            if secret_val:
                return secret_val
    except Exception:
        pass
    env_val = os.getenv("GEMINI_API_KEY", "").strip()
    if env_val:
        return env_val
    raise RuntimeError("Nincs beállítva GEMINI_API_KEY a környezetben vagy a Streamlit Secrets alatt.")


def _fix_known_typos_text(s: str) -> str:
    s = s.replace("\nNked ", "\nNeked ").replace("\nnked ", "\nneked ")
    s = s.replace("\u00cdgygyárts", "\u00cdgy gyárts").replace("\u00edgygyárts", "\u00edgy gyárts")
    s = s.replace("órákig titeket a tökéletes mondat csiszolása", "órákig leköt a tökéletes mondat csiszolása")
    s = s.replace("Írj meg neked mi ", "Írd meg, neked mi ")
    s = s.replace("Hashtagjeink:", "Hashtagek:").replace("Hashtagok:", "Hashtagek:")
    return s

def _clean_hungarian_typos(val):
    if isinstance(val, str):
        val = _fix_known_typos_text(val)
        if val.startswith("Nked "): val = "Neked " + val[5:]
        if val.startswith("nked "): val = "neked " + val[5:]
        return val
    if isinstance(val, list):
        return [_clean_hungarian_typos(x) for x in val]
    if isinstance(val, dict):
        return {k: _clean_hungarian_typos(v) for k, v in val.items()}
    return val


def generate_social_content(
    transcript: str,
    tone_instruction: str,
    language_name: str,
    custom_note: str = "",
    api_key: str = "",
    brand_profile: str = "",
) -> SocialOutputs:
    resolved_key = _resolve_api_key(api_key)
    client = genai.Client(api_key=resolved_key)
    extra = f"\nCélközönség / extra instrukció: {custom_note.strip()}" if custom_note.strip() else ""
    if brand_profile.strip():
        extra += (
            f"\nMentett márkaprofil / állandó cégadatok (építsd be természetesen a posztokba és a videós leírásokba, "
            f"például a nevet, címet, nyitvatartást vagy elérhetőséget):\n{brand_profile.strip()}"
        )

    prompt = (
        "Te egy profi közösségi média tartalomstratéga és figyelemfelkeltő szövegíró vagy. "
        "Alakítsd át az alábbi forrásszöveget azonnal posztolható, ütős közösségi média csomaggá.\n"
        f"Kimeneti nyelv: {language_name} (kivéve az ai_video_prompts mezőt, ami mindig angol nyelvű legyen a videógenerátorok miatt!).\n"
        f"Elvárt stílus és hangnem: {tone_instruction}{extra}\n\n"
        "Fontos formázási és minőségi szabályok:\n"
        "- Az ab_hooks mezőbe pontosan 3 eltérő megközelítésű, ütős nyitómondatot írj (1. kíváncsiság/rejtett tanulság, 2. direkt probléma/ajánlat, 3. sztori/helyi vagy közösségi kötődés), és mindhárom hook tartsa be a megadott tegező/magázó formát.\n"
        "- A Facebook és LinkedIn posztok legyenek lendületesek, ízlésesek, figyelemfelkeltők és könnyen átfuthatók: erős, görgetés-megállító első sor, rövid bekezdések, szellős térközök, és beszédes emojik (pl. 🔥, 💡, 📍, 👇) vagy '•' / '▪️' listajelek.\n"
        "- Kerüld a hosszú CSUPA NAGYBETŰS mondatokat és a '**' csillagokat; legfeljebb 1-2 rövid címszót vagy kulcsszót emelj ki ízlésesen.\n"
        "- A márkaprofil mezőit okosan használd: a Cégnév mezőt használd márkanévként (de ne ismételd minden mondatban), a Profil / leírás és Stílus mezőket csak háttérként és hangnemként alkalmazd (SOHA ne másold be őket szó szerint mondatközi töltelékként), a Cím / Telefon / E-mail / Web adatokat pedig csak oda építsd be, ahol természetes (pl. poszt vége, leírás, hírlevél), ne a rövid videós hookba.\n"
        "- A Facebook poszt záruljon egy konkrét, vitaindító vagy élményre kérdező kérdéssel, és kerülje a sablonos 'Sziasztok!' kezdést.\n"
        "- Ne találj ki olyan tényt, árat vagy dátumot, ami nem szerepel a forrásszövegben.\n\n"
                "- Rövid videós (Reels, Shorts, TikTok) hookoknál és nyitósoroknál SOHA ne írj percet (pl. \"első három perc\"); mindig másodpercben (pl. első 2-3 másodperc) fogalmazz.\n"
                "- Kerüld a tipikus AI-kliséket és közhelyeket (pl. \"gyerekjáték\", \"egyszerűbb, mint gondolnád\", \"a legnagyobb illúzója\", \"nem is gondolnád\", \"megváltani a világot\", \"a megoldás kulcsa\").\n"
                "- Ne ismételd ugyanazokat a kulcsszavakat és fordulatokat minden blokkban: a szkript legyen természetes beszédnyelv, a Facebook és LinkedIn poszt eltérő nézőpontból bontsa ki a témát, az X thread és a hírlevél pedig ne másolja szó szerint a posztokat.\n"
                "- A véglegesítés előtt ellenőrizd a magyar helyesírást, és ne hagyj ki betűket a szavak elejéről.\n\n"
                "- A hírlevél-vázlat és minden formátum tartsa be a megadott tegező/magázó hangnemet (ne válts udvariaskodó magázásra, ha a stílus tegező), és ne ismételd ugyanazt a nyitómondatot több blokkban.\n"
                "- Tegező stílusnál a hírlevél mindig barátságos 'Szia!' vagy 'Szia,' megszólítással induljon (ne használd az 'Üdvözöllek!' formát).\n"
                "- A youtube_shorts_pack mezőt fix szerkezetben, külön sorokban add meg (1., 2., 3. cím külön sorban, alatta 'Leírás: ...', alatta 'Hashtagek: ...'), az ai_video_prompts mezőben pedig mind a 4 angol prompt végén szerepeljen a '--ar 9:16'.\n"
        f"Forrásszöveg:\n{transcript[:35000]}"
    )

    models_to_try = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3-flash-preview"]
    response = None
    last_exc = None
    for model_name in models_to_try:
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=SocialOutputs,
                        temperature=0.75,
                    ),
                )
                last_exc = None
                break
            except Exception as call_exc:
                last_exc = call_exc
                err_str = str(call_exc)
                if ("503" in err_str or "UNAVAILABLE" in err_str or "429" in err_str) and attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                break
        if response is not None and last_exc is None:
            break
    if response is None and last_exc is not None:
        raise last_exc

    if response.parsed is not None:
        out: SocialOutputs = response.parsed
    else:
        out = SocialOutputs.model_validate_json(response.text)

    out.facebook_post = format_social_unicode(out.facebook_post)
    out.linkedin_post = format_social_unicode(out.linkedin_post)
    return out

class WeeklyContentItem(BaseModel):
    day_label: str = Field(description="A nap megnevezése, pl. Hétfő, Kedd, Szerda, Csütörtök, Péntek")
    angle: str = Field(description="A napi tartalom szöge/típusa, pl. Napi ajánlat, Kulisszatitok, Gyors tipp, Közösségi kérdés, Hétvégi kedvcsináló")
    hook: str = Field(description="Ütős nyitómondat az adott naphoz")
    post_or_script: str = Field(description="Azonnal használható, szellős poszt vagy rövid videós vázlat (a márkaprofil stílusában, ** csillagok nélkül)")
    cta: str = Field(description="Záró felhívás vagy kommentindító kérdés")


class WeeklyCalendarPlan(BaseModel):
    items: list[WeeklyContentItem] = Field(description="Pontosan 5 különböző napra bontott poszt- és tartalomötlet")


def refine_single_section(
    section_name: str,
    current_content: str,
    instruction: str,
    tone_instruction: str,
    language_name: str,
    api_key: str = "",
    brand_profile: str = "",
) -> str:
    resolved_key = _resolve_api_key(api_key)
    client = genai.Client(api_key=resolved_key)
    brand_block = f"\nÁllandó márkaprofil (tartsd tiszteletben, stílusát alkalmazd): {brand_profile.strip()}" if brand_profile.strip() else ""

    prompt = (
        "Te egy profi közösségi média szövegíró és szerkesztő vagy. "
        "Az alábbi konkrét tartalmi blokkot kell finomítanod a felhasználó kérése alapján.\n"
        f"Kimeneti nyelv: {language_name}\n"
        f"Alap hangnem: {tone_instruction}{brand_block}\n"
        f"Szerkesztett blokk megnevezése: {section_name}\n"
        f"Finomítási kérés: {instruction.strip()}\n\n"
        "Szabályok:\n"
        "- Csak a finomított blokk végleges, posztolható szövegét add vissza, magyarázó bevezető vagy körítés nélkül.\n"
        "- Ne használj ** Markdown csillagokat; ha kiemelésre van szükség, használj tiszta tagolást, rövid bekezdéseket vagy '•' / emoji listajeleket.\n"
        "- Őrizd meg a magyar ékezeteket pontosan.\n\n"
        f"Eredeti szöveg:\n{current_content}"
    )

    models_to_try = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3-flash-preview"]
    response = None
    last_exc = None
    for model_name in models_to_try:
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(temperature=0.75),
                )
                last_exc = None
                break
            except Exception as call_exc:
                last_exc = call_exc
                err_str = str(call_exc)
                if ("503" in err_str or "UNAVAILABLE" in err_str or "429" in err_str) and attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                break
        if response is not None and last_exc is None:
            break
    if response is None and last_exc is not None:
        raise last_exc

    raw_out = (response.text or "").strip()
    return format_social_unicode(raw_out)


def generate_weekly_calendar(
    transcript: str,
    tone_instruction: str,
    language_name: str,
    custom_note: str = "",
    promo_offer: str = "",
    api_key: str = "",
    brand_profile: str = "",
) -> WeeklyCalendarPlan:
    resolved_key = _resolve_api_key(api_key)
    client = genai.Client(api_key=resolved_key)
    extra = f"\nCélközönség / extra instrukció: {custom_note.strip()}" if custom_note.strip() else ""
    if promo_offer.strip():
        extra += f"\nAktuális napi ajánlat / akció / ár / esemény: {promo_offer.strip()}"
    if brand_profile.strip():
        extra += f"\nMentett márkaprofil / állandó cégadatok: {brand_profile.strip()}"

    prompt = (
        "Te egy profi közösségi média tartalomstratéga vagy. "
        "Az alábbi alapanyagból készíts egy 5 napos (Hétfő–Péntek) heti tartalomnaptárt: "
        "minden nap eltérő tartalmi szöggel (pl. ajánlat/érték, kulisszatitok/folyamat, gyakorlati tipp, közösségi kérdés, hétvégi kedvcsináló).\n"
        f"Kimeneti nyelv: {language_name}\n"
        f"Elvárt hangnem: {tone_instruction}{extra}\n\n"
        "Szabályok:\n"
        "- Pontosan 5 elemet adj vissza (Hétfő, Kedd, Szerda, Csütörtök, Péntek).\n"
        "- Ne használj ** csillagokat a szövegekben; használj szellős bekezdéseket, '•' listajeleket vagy emojikat.\n"
        "- Ne találj ki olyan konkrét árat vagy dátumot, ami nincs megadva.\n\n"
        f"Alapanyag:\n{transcript[:35000]}"
    )

    models_to_try = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3-flash-preview"]
    response = None
    last_exc = None
    for model_name in models_to_try:
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_mime_type="application/json",
                        response_schema=WeeklyCalendarPlan,
                        temperature=0.75,
                    ),
                )
                last_exc = None
                break
            except Exception as call_exc:
                last_exc = call_exc
                err_str = str(call_exc)
                if ("503" in err_str or "UNAVAILABLE" in err_str or "429" in err_str) and attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                    continue
                break
        if response is not None and last_exc is None:
            break
    if response is None and last_exc is not None:
        raise last_exc

    if response.parsed is not None:
        plan: WeeklyCalendarPlan = response.parsed
    else:
        plan = WeeklyCalendarPlan.model_validate_json(response.text)

    for item in plan.items:
        item.hook = format_social_unicode(item.hook)
        item.post_or_script = format_social_unicode(item.post_or_script)
        item.cta = format_social_unicode(item.cta)
    return plan
