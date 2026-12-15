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

_BOLD_UPPER = "𝗔𝗕𝗖𝗗𝗘𝗙𝗚𝗛𝗜𝗝𝗞𝗟𝗠𝗡𝗢𝗣𝗤𝗥𝗦𝗧𝗨𝗩𝗪𝗫𝗬𝗭"
_BOLD_LOWER = "𝗮𝗯𝗰𝗱𝗲𝗳𝗴𝗵𝗶𝗷𝗸𝗹𝗺𝗻𝗼𝗽𝗾𝗿𝘀𝘁𝘂𝘃𝘄𝘅𝘆𝘇"
_BOLD_DIGIT = "𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵"


def _to_unicode_bold(text: str) -> str:
    out: list[str] = []
    for ch in text:
        code = ord(ch)
        if 65 <= code <= 90:
            out.append(_BOLD_UPPER[code - 65])
        elif 97 <= code <= 122:
            out.append(_BOLD_LOWER[code - 97])
        elif 48 <= code <= 57:
            out.append(_BOLD_DIGIT[code - 48])
        else:
            out.append(ch)
    return "".join(out)


def format_social_unicode(text: str) -> str:
    cleaned = re.sub(
        r"\*\*(.+?)\*\*",
        lambda m: _to_unicode_bold(m.group(1)),
        text,
        flags=re.DOTALL,
    )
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
        description="3 kattintásmágnes YouTube Shorts címötlet + rövid leírás hashtagekkel"
    )
    linkedin_post: str = Field(
        description="Figyelemfelkeltő, strukturált LinkedIn poszt ütős nyitással, rövid bekezdésekkel, **kiemelt** részekkel és releváns hashtagekkel"
    )
    facebook_post: str = Field(
        description="Figyelemfelkeltő, pörgős és közösségépítő Facebook poszt: erős nyitósor, **kiemelt** fókuszpontok, emojikkal tagolt felsorolás, ütős záró kérdés és 2-3 hashtag"
    )
    ai_video_prompts: list[str] = Field(
        description="3-5 konkrét, angol nyelvű AI videógenerátor prompt (kamera mozgás, fényelés, téma, jelenet) a vágási tippek és a szkript alapján"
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
        "- Az ab_hooks mezőbe pontosan 3 eltérő megközelítésű, ütős nyitómondatot írj (1. kíváncsiság/rejtett tanulság, 2. direkt probléma/ajánlat, 3. sztori/helyi vagy közösségi kötődés).\n"
        "- A Facebook és LinkedIn posztok legyenek lendületesek, figyelemfelkeltők és könnyen átfuthatók: az első sor azonnal fogja meg a figyelmet, a fő gondolatokat **dupla csillaggal** emeld ki, használj rövid bekezdéseket és beszédes emojikat/listajeleket.\n"
        "- A Facebook poszt záruljon egy konkrét, vitaindító vagy élményre kérdező kérdéssel, és kerülje a sablonos 'Sziasztok!' kezdést.\n"
        "- Ne találj ki olyan tényt, árat vagy dátumot, ami nem szerepel a forrásszövegben.\n\n"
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