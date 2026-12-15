import hashlib
import hmac
import json
import os
from datetime import datetime
import streamlit as st
import base64
from pathlib import Path


def _get_logo_data_uri() -> str:
    for candidate in (
        Path(__file__).resolve().parent / "assets" / "reelcraft_logo.jpeg",
        Path("assets/reelcraft_logo.jpeg"),
    ):
        if candidate.exists():
            encoded = base64.b64encode(candidate.read_bytes()).decode("ascii")
            return f"data:image/jpeg;base64,{encoded}"
    return ""
from dotenv import load_dotenv
from app import (
    TONE_MAP,
    LANG_MAP,
    SocialOutputs,
    WeeklyCalendarPlan,
    extract_video_id,
    get_transcript,
    generate_social_content,
    refine_single_section,
    generate_weekly_calendar,
)
from auth import (
    is_db_configured,
    get_user_by_email,
    register_user,
    login_user,
    increment_free_uses,
    upgrade_user_to_pro,
    update_user_brand_profile,
    save_generation,
    get_user_generations,
    rename_user_generation,
    delete_user_generation,
    admin_list_users,
    admin_set_user_plan,
    admin_reset_free_uses,
    admin_delete_user,
    admin_list_all_generations,
    admin_delete_generation,
    list_promo_codes,
    create_promo_code,
    toggle_promo_code,
    delete_promo_code,
    redeem_promo_code,
)

load_dotenv()

FREE_TRIAL_LIMIT = 2
HISTORY_LIMIT = 25

UI_LANG_MAP = {
    "hu": ("🇭🇺", "Magyar"),
    "en": ("🇬🇧", "English"),
    "es": ("🇪🇸", "Español"),
    "fr": ("🇫🇷", "Français"),
    "de": ("🇩🇪", "Deutsch"),
    "pt": ("🇧🇷", "Português"),
}

UI_TEXTS = {
    "hu": {
        "page_title": "ReelCraft – Creator Pack Studio",
        "kicker": "⚡ REELCRAFT CREATOR PACK STUDIO",
        "hero_title": "🎬 Egy videóból komplett tartalomcsomag – percek alatt",
        "hero_sub": "Alakíts át YouTube-leiratot, cikket vagy nyers jegyzetet rövid videós szkriptekké, 3 A/B nyitóhoroggá, formázott Facebook- és LinkedIn-posztokká, AI videópromptokká, X-szállá és hírlevél-vázlattá.",
        "m1_val": "7 formátum",
        "m1_lbl": "A/B Hook, Reels, Shorts, FB, LinkedIn, AI Prompt, X, Hírlevél",
        "m2_val": "9 sablon",
        "m2_lbl": "Street food, Tech, Shorts, B2B, Podcast, Tutorial",
        "m3_val": "Unicode formázás",
        "m3_lbl": "Facebookra és LinkedInre kész kiemelések",
        "m4_val": "Fiók + Pro",
        "m4_lbl": "Mentett előzmények, Pro kód vagy saját API kulcs",
        "guide_title": "💡 Új vagy itt? Így működik 30 másodpercben (Kezdő kalauz & Ötletek)",
        "guide_intro": "**Mi a ReelCraft lényege?** Egyetlen alapanyagból (YouTube-videóból, cikkből vagy nyers jegyzetből) **azonnal posztolható, formázott tartalomcsomagot** gyárt helyetted — így nem kell órákig a fehér lap felett ülnöd.",
        "guide_steps": "**Hogyan használd 3 egyszerű lépésben?**\n1. **Adj meg egy forrást:** Illessz be egy YouTube-linket, VAGY nyisd le lent a *Haladó beállításokat* és másold be a szövegedet (teszteléshez kattints a *Mintaforrás betöltése* gombra).\n2. **Állítsd be a stílust:** Válassz hangnemet (pl. *Pörgős* rövid videókhoz, *Szakmai* LinkedInre), kimeneti nyelvet és sablont.\n3. **Generálj és használd fel:** Másold ki egy kattintással a kész szkriptet, A/B hookokat és formázott posztokat, vagy töltsd le a teljes csomagot `.md` fájlban!",
        "guide_ideas": "**3 tuti ötlet, amire azonnal bevetheted:**\n- 🍔 **Helyi vállalkozás / Facebook + Reels:** Írd be a napi ajánlatot vagy újdonságot, és máris kész a Unicode-formázott Facebook-poszt és a Reels videószkript.\n- 🎥 **Videós újrahasznosítás:** Egy 10 perces videóból vágj ki 3–4 ütős TikTok / Reels / Shorts klipet a kész A/B hookokkal.\n- 💼 **Tartalomgyártás ügyfeleknek:** Készíts percek alatt kész tartalomcsomagokat más vállalkozóknak vagy podcastosoknak.",
        "ui_lang_label": "🌐 Language / Felület nyelve",
        "auth_title": "👤 Felhasználói fiók",
        "tab_login": "Belépés",
        "tab_register": "Regisztráció",
        "email_label": "E-mail cím",
        "pass_label": "Jelszó",
        "login_btn": "Bejelentkezés",
        "reg_btn": "Fiók létrehozása (2 ingyenes próba)",
        "logout_btn": "Kijelentkezés",
        "login_required": "🔐 A generáláshoz jelentkezz be vagy regisztrálj a bal oldali sávban (ingyenes fiókkal 2 próba jár)!",
        "step1_title": "🎛️ 1. Forrás, nyelv és célközönség beállítása",
        "url_label": "Videó URL (YouTube, TikTok, Instagram, Facebook) vagy ID",
        "url_placeholder": "YouTube, TikTok, Reels vagy Facebook link (vagy hagyd üresen és írj kézi szöveget)",
        "tone_label": "Hangnem",
        "out_lang_label": "Kimeneti nyelv",
        "preset_label": "Célközönség / tartalomsablon",
        "note_label": "Célközönség / extra instrukció (szerkeszthető)",
        "note_placeholder": "Pl.: gyakorlatias, mérnöki szemmel, vagy helyi vendéglátós közönségnek",
        "adv_title": "⚙️ Haladó beállítások (kézi szöveg / saját Gemini API kulcs – BYOK)",
        "byok_guide": "**BYOK (Bring Your Own Key) – 3 gyors lépés:**\n1. Nyisd meg a **Google AI Studio** felületét a Google-fiókoddal.\n2. Kattints a **Get API key** menüpontra, és hozz létre egy új kulcsot.\n3. Illeszd be az alábbi mezőbe (így a saját kvótádat használod, extra közvetítői díj nélkül).",
        "sample_btn": "🧪 Mintaforrás betöltése a kézi szövegmezőbe",
        "manual_label": "✍️ Alapanyag / Jegyzet / Ajánlat (bármit beírhatsz ide – ebből készül a tartalom)",
        "manual_placeholder": "Írd le szabadon a napi ajánlatot, akciót, ötletet, jegyzetet, cikket vagy videóleiratot...",
        "api_key_label": "Saját Gemini API kulcs (BYOK)",
        "run_btn": "🚀 Creator Pack generálása",
        "spinner": "Forrás elemzése és teljes Creator Pack felépítése...",
        "warn_missing_input": "Illessz be kézi forrásszöveget (cikk, jegyzet, poszt, felirat) — vagy adj meg egy érvényes YouTube-videó URL-t/ID-t.",
        "warn_empty_text": "A forrásszöveg üres.",
        "warn_limit_reached": "🔒 A fiókod elérte az ingyenes próba limitet ({limit} generálás). Aktiválj egy **Pro Hozzáférési Kódot** a bal oldali sávban (tartósan Pro lesz a fiókod), vagy adj meg saját Gemini API-kulcsot a Haladó beállításoknál!",
        "warn_yt_block": "A felhős szerverről most nem sikerült automatikusan lekérni a YouTube-feliratot (a YouTube gyakran korlátozza a felhős IP-kéréseket). Nyisd meg a lent kinyílt **Haladó beállítások** részt, kattints a **Mintaforrás betöltése** gombra vagy másold be a saját szövegedet, és indítsd újra a generálást!",
        "err_general": "Nem sikerült feldolgozni a kérést ({err}). Próbáld meg kézi forrásszöveggel a Haladó beállításoknál, vagy ellenőrizd a Gemini API-kulcsot.",
        "hist_title": "🗂️ Mentett előzmények",
        "hist_select": "Korábbi generálás betöltése",
        "hist_load_btn": "Kiválasztott betöltése",
        "hist_empty": "Ehhez a fiókhoz még nincs mentett generálás.",
        "api_box_title": "💎 Csomag & Hozzáférés",
        "pro_code_label": "Pro Kód aktiválása a fiókhoz",
        "pro_code_placeholder": "Írd be a VIP / Pro kódot...",
        "pro_activate_btn": "Pro kód aktiválása",
        "pro_active": "🌟 PRO Kényelmi Fiók aktív (Korlátlan, kulcs nélkül)",
        "brand_title": "🏷️ Márkaprofil / Fix adatok",
        "brand_label": "Cégnév, cím, nyitvatartás, állandó stílus",
        "brand_placeholder": "Pl.: Harap6 Büfékocsi | Nyíregyháza, Nyíregyházi út 2. | H–Szo 11:00–20:00 | Tegeződő, közvetlen stílus",
        "bp_name_lbl": "Márka / Cégnév",
        "bp_name_ph": "Pl.: ReelCraft",
        "bp_desc_lbl": "Rövid leírás / Profil",
        "bp_desc_ph": "Rövid háttérleírás",
        "bp_addr_lbl": "Cím / Helyszín (opcionális)",
        "bp_addr_ph": "",
        "bp_phone_lbl": "Telefonszám (opcionális)",
        "bp_phone_ph": "",
        "bp_contact_lbl": "E-mail / Weboldal (opcionális)",
        "bp_contact_ph": "",
        "bp_extra_lbl": "Egyéb / Stílus, nyitvatartás (opcionális)",
        "bp_extra_ph": "",
        "brand_save_btn": "💾 Márkaprofil mentése",
        "brand_saved": "✅ Márkaprofil elmentve!",
        "use_brand_chk": "🏷️ Mentett márkaprofil automatikus beépítése a posztokba",
        "pro_invalid": "❌ Érvénytelen Pro kód",
        "byok_active": "🔑 BYOK mód aktív (Saját API kulcs – Korlátlan)",
        "free_status": "🎁 Ingyenes keret: {used} / {limit} felhasználva",
        "step2_title": "📦 2. Elkészült Creator Pack",
        "active_pack": "Aktív csomag",
        "dl_md": "⬇️ Teljes csomag letöltése (.md)",
        "dl_json": "⬇️ Strukturált adat letöltése (.json)",
        "copy_hint": "Kattints a jobb felső sarokban lévő másolás ikonra, és illeszd be Notionbe vagy Google Docsba.",
        "tab_all": "📦 Teljes csomag egyben",
        "tab_tiktok": "🎵 TikTok / Reels",
        "tab_shorts": "▶️ YouTube Shorts",
        "tab_linkedin": "💼 LinkedIn",
        "tab_fb": "📘 Facebook",
        "tab_prompts": "🎬 AI Videópromptok",
        "tab_x": "🧵 X Thread",
        "tab_news": "📧 Hírlevél",
        "h_ab_hooks": "🎯 3 A/B Hook variáció (válassz nyitómondatot)",
        "h_hook": "Fő Hook (első 3 másodperc)",
        "h_script": "Szkript (30–45 mp)",
        "h_cues": "Vágási / vizuális tippek",
        "h_shorts": "Shorts címötletek és leírás",
        "h_li": "LinkedIn Poszt (Unicode formázva)",
        "h_fb": "Facebook Poszt (Unicode formázva – azonnal posztolható)",
        "h_prompts": "Másolható AI videópromptok",
        "h_x": "X / Twitter Szál",
        "h_news": "Hírlevél-vázlat",
        "char_count": "Hossz: {chars} karakter | {lines} sor",
    },
    "en": {
        "page_title": "ReelCraft – Creator Pack Studio",
        "kicker": "⚡ REELCRAFT CREATOR PACK STUDIO",
        "hero_title": "🎬 Turn one video into a full content pack – in minutes",
        "hero_sub": "Transform a YouTube transcript, article, or rough notes into short-form video scripts, 3 A/B hooks, Unicode-formatted Facebook & LinkedIn posts, AI video prompts, X threads, and newsletter drafts.",
        "m1_val": "7 formats",
        "m1_lbl": "A/B Hooks, Reels, Shorts, FB, LinkedIn, AI Prompts, X",
        "m2_val": "9 presets",
        "m2_lbl": "Street food, Tech, Shorts, B2B, Podcast, Tutorial",
        "m3_val": "Unicode format",
        "m3_lbl": "Ready-to-paste bold highlights for FB & LinkedIn",
        "m4_val": "Account + Pro",
        "m4_lbl": "Saved history, Pro Pass or own API key",
        "guide_title": "💡 New here? How it works in 30 seconds (Beginner Guide & Use Cases)",
        "guide_intro": "**What is ReelCraft?** It turns **one** piece of content (a YouTube video, article, or rough notes) into a **ready-to-publish, formatted content pack** — saving you hours of blank-page writing.",
        "guide_steps": "**How to use it in 3 simple steps:**\n1. **Add a source:** Paste a YouTube link, OR expand *Advanced settings* below and paste your text (click *Load sample source* for an instant demo).\n2. **Pick your style:** Choose a tone (e.g., *Pörgős/Punchy* for short videos, *Szakmai/Pro* for LinkedIn), output language, and preset.\n3. **Generate & publish:** Copy ready-to-read scripts, A/B hooks, and formatted posts with one click, or download the full `.md` pack!",
        "guide_ideas": "**3 high-impact ways to use it right away:**\n- 🍔 **Local business / Facebook + Reels:** Paste today's special or update and get a Unicode-formatted Facebook post + Reels script.\n- 🎥 **Video repurposing:** Turn one long video into scroll-stopping TikTok / Reels / Shorts scripts with 3 A/B hooks.\n- 💼 **Client content packs:** Deliver complete multi-channel content packages for creators, coaches, or businesses in minutes.",
        "ui_lang_label": "🌐 Language / Interface language",
        "auth_title": "👤 User Account",
        "tab_login": "Log In",
        "tab_register": "Sign Up",
        "email_label": "Email address",
        "pass_label": "Password",
        "login_btn": "Log In",
        "reg_btn": "Create Account (2 free trials)",
        "logout_btn": "Log Out",
        "login_required": "🔐 Please log in or create a free account in the left sidebar to generate (includes 2 free trials)!",
        "step1_title": "🎛️ 1. Source, language & audience setup",
        "url_label": "Video URL (YouTube, TikTok, Instagram, Facebook) or ID",
        "url_placeholder": "YouTube, TikTok, Reels vagy Facebook link (vagy hagyd üresen és írj kézi szöveget)",
        "tone_label": "Tone",
        "out_lang_label": "Output language",
        "preset_label": "Audience / content preset",
        "note_label": "Target audience / custom instructions (editable)",
        "note_placeholder": "E.g.: practical engineering lens, or local street-food audience",
        "adv_title": "⚙️ Advanced settings (manual text / own Gemini API key – BYOK)",
        "byok_guide": "**BYOK (Bring Your Own Key) – 3 quick steps:**\n1. Open **Google AI Studio** with your Google account.\n2. Click **Get API key** and create a new key.\n3. Paste it below to use your own quota with zero middleman markup.",
        "sample_btn": "🧪 Load sample source into manual text box",
        "manual_label": "✍️ Source text / Notes / Offer (write anything here – posts are generated from this)",
        "manual_placeholder": "Write any daily offer, idea, notes, article, or video transcript here...",
        "api_key_label": "Your Gemini API key (BYOK)",
        "run_btn": "🚀 Generate Creator Pack",
        "spinner": "Analyzing source and building your Creator Pack...",
        "warn_missing_input": "Provide a YouTube video URL/ID or paste manual source text.",
        "warn_empty_text": "Source text is empty.",
        "warn_limit_reached": "🔒 Your account reached the free trial limit ({limit} generations). Activate a **Pro Access Code** in the left sidebar to upgrade permanently, or paste your own Gemini API key under Advanced settings!",
        "warn_yt_block": "Could not automatically fetch the YouTube transcript from the cloud server (YouTube often restricts cloud IP requests). Expand **Advanced settings** below, click **Load sample source** or paste your own text, and run again!",
        "err_general": "Could not process the request ({err}). Try pasting manual text under Advanced settings or verify your Gemini API key.",
        "hist_title": "🗂️ Saved history",
        "hist_select": "Load previous generation",
        "hist_load_btn": "Load selected",
        "hist_empty": "No saved generations for this account yet.",
        "api_box_title": "💎 Plan & Access",
        "pro_code_label": "Activate Pro Code on Account",
        "pro_code_placeholder": "Enter VIP / Pro code...",
        "pro_activate_btn": "Activate Pro Code",
        "pro_active": "🌟 PRO Keyless Account active (Unlimited)",
        "brand_title": "🏷️ Brand Profile / Fixed Info",
        "brand_label": "Brand name, address, hours, default style",
        "brand_placeholder": "E.g.: Harap6 Food Truck | 2 Nyíregyházi út | Mon–Sat 11:00–20:00 | Friendly local tone",
        "bp_name_lbl": "Márka / Cégnév",
        "bp_name_ph": "Pl.: ReelCraft",
        "bp_desc_lbl": "Rövid leírás / Profil",
        "bp_desc_ph": "Rövid háttérleírás",
        "bp_addr_lbl": "Cím / Helyszín (opcionális)",
        "bp_addr_ph": "",
        "bp_phone_lbl": "Telefonszám (opcionális)",
        "bp_phone_ph": "",
        "bp_contact_lbl": "E-mail / Weboldal (opcionális)",
        "bp_contact_ph": "",
        "bp_extra_lbl": "Egyéb / Stílus, nyitvatartás (opcionális)",
        "bp_extra_ph": "",
        "brand_save_btn": "💾 Save Brand Profile",
        "brand_saved": "✅ Brand profile saved!",
        "use_brand_chk": "🏷️ Automatically include saved brand profile in posts",
        "pro_invalid": "❌ Invalid Pro code",
        "byok_active": "🔑 BYOK mode active (Custom API key – Unlimited)",
        "free_status": "🎁 Free quota: {used} / {limit} used",
        "step2_title": "📦 2. Generated Creator Pack",
        "active_pack": "Active pack",
        "dl_md": "⬇️ Download full pack (.md)",
        "dl_json": "⬇️ Download structured data (.json)",
        "copy_hint": "Click the copy icon in the top-right corner and paste into Notion or Google Docs.",
        "tab_all": "📦 Full Pack",
        "tab_tiktok": "🎵 TikTok / Reels",
        "tab_shorts": "▶️ YouTube Shorts",
        "tab_linkedin": "💼 LinkedIn",
        "tab_fb": "📘 Facebook",
        "tab_prompts": "🎬 AI Video Prompts",
        "tab_x": "🧵 X Thread",
        "tab_news": "📧 Newsletter",
        "h_ab_hooks": "🎯 3 A/B Hook Variations (pick your opener)",
        "h_hook": "Primary Hook (first 3 seconds)",
        "h_script": "Script (30–45s)",
        "h_cues": "Editing / visual cues",
        "h_shorts": "Shorts titles & description",
        "h_li": "LinkedIn Post (Unicode formatted)",
        "h_fb": "Facebook Post (Unicode formatted – ready to post)",
        "h_prompts": "Copy-ready AI video prompts",
        "h_x": "X / Twitter Thread",
        "h_news": "Newsletter draft",
        "char_count": "Length: {chars} characters | {lines} lines",
    },
}

for code in ("es", "fr", "de", "pt"):
    UI_TEXTS[code] = UI_TEXTS["en"].copy()

PRESET_MAP = {
    "egyedi": ("Egyedi / nincs előbeállítás", ""),
    "street_food_local": ("Street food / vendéglátás (Facebook + Reels)", "Helyi vendéglátós és street food közönség: barátságos, étvágygerjesztő hangnem, pontos helyszínnel és nyitvatartással, valamint kommentindító kérdéssel."),
    "tech_builder": ("Tech / mérnöki tartalomkészítők", "Gyakorlatias, műszaki szemléletű, konkrét tanulságokkal mérnököknek és építőknek."),
    "shorts_creator": ("Rövid videós / YouTube Shorts csatorna", "Maximális megtartás, azonnali hook, feszes tempó, vágásra kész fókusz."),
    "founder_b2b": ("Alapítók / B2B LinkedIn közönség", "Üzleti érték, tanulságok, tiszta struktúra és döntéshozóknak szóló hangvétel."),
    "podcast_clip": ("Podcast / interjú kivonat", "Beszélgetős, emberközeli, kiemelve a legütősebb gondolatokat és idézeteket."),
    "tutorial_how_to": ("Oktatóanyag / lépésről lépésre útmutató", "Világos, könnyen követhető lépések, tippek és gyakorlati megvalósítási tanácsok."),
    "product_launch": ("Termék- / szoftverbemutató és promó", "Fókuszban a fő előnyök, a megoldott probléma, az eredmények és egy erős záró gondolat."),
    "personal_story": ("Személyes márka / építői történet", "Őszinte, hiteles hangvétel, buktatókkal, tanulságokkal és közösségi kapcsolódással."),
}

SAMPLE_TRANSCRIPT = (
    "Sokan hiszik, hogy a legolcsóbb külföldi csodagép azonnal kiváltja a bevált eszközt, "
    "pedig a gyakorlatban hamar kiderülnek a kompromisszumok: a gagyi anyagminőség, a pontatlan "
    "ígéretek vagy a gyenge teljesítmény. Ugyanakkor ha okosan nézzük meg, mit kapunk a pénzünkért, "
    "és hol van a valós értékhatár, akkor tisztán látjuk, mikor érdemes spórolni, és mikor éri meg "
    "a minőségre és megbízhatóságra tenni. A legfontosabb tanulság mindig az, hogy ne a hangzatos "
    "marketingre dőljünk be, hanem a tényleges használati értékre és a rejtett buktatókra."
)


def _get_session_secret() -> str:
    try:
        if "SESSION_SIGNING_SECRET" in st.secrets:
            return str(st.secrets["SESSION_SIGNING_SECRET"]).strip()
        if "SUPABASE_KEY" in st.secrets:
            return str(st.secrets["SUPABASE_KEY"]).strip()
    except Exception:
        pass
    return os.getenv("SESSION_SIGNING_SECRET") or os.getenv("SUPABASE_KEY") or "reelcraft-local-dev-secret"


def _make_session_token(email: str) -> str:
    clean = email.strip().lower()
    sig = hmac.new(_get_session_secret().encode("utf-8"), clean.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    return f"{clean}|{sig}"


def _parse_session_token(token: str) -> str | None:
    if not token or "|" not in token:
        return None
    email_part, sig_part = token.rsplit("|", 1)
    expected = hmac.new(_get_session_secret().encode("utf-8"), email_part.encode("utf-8"), hashlib.sha256).hexdigest()[:24]
    if hmac.compare_digest(sig_part, expected):
        return email_part.strip().lower()
    return None


def _parse_brand_profile(raw: str) -> dict:
    data = {"name": "", "desc": "", "address": "", "phone": "", "contact": "", "extra": ""}
    s = (raw or "").strip()
    if not s:
        return data
    prefix_map = {
        "cégnév:": "name",
        "márkanév:": "name",
        "brand:": "name",
        "profil:": "desc",
        "leírás:": "desc",
        "profile:": "desc",
        "cím:": "address",
        "address:": "address",
        "telefon:": "phone",
        "phone:": "phone",
        "e-mail / web:": "contact",
        "email / web:": "contact",
        "elérhetőség:": "contact",
        "stílus / egyéb:": "extra",
        "style / other:": "extra",
    }
    matched_any = False
    leftover = []
    for part in [x.strip() for x in s.split("|") if x.strip()]:
        low = part.lower()
        found = False
        for pref, key in prefix_map.items():
            if low.startswith(pref):
                data[key] = part[len(pref):].strip()
                matched_any = True
                found = True
                break
        if not found:
            leftover.append(part)
    if not matched_any:
        data["extra"] = s
    elif leftover:
        data["extra"] = (" | ".join([data["extra"]] + leftover)).strip(" |")
    return data


def _format_brand_profile(data: dict) -> str:
    fields = [
        ("Cégnév", data.get("name", "")),
        ("Profil", data.get("desc", "")),
        ("Cím", data.get("address", "")),
        ("Telefon", data.get("phone", "")),
        ("E-mail / Web", data.get("contact", "")),
        ("Stílus / Egyéb", data.get("extra", "")),
    ]
    return " | ".join(f"{label}: {val.strip()}" for label, val in fields if val and val.strip())


def render_sidebar_card(text: str, accent: str = "indigo", container=None) -> None:
    borders = {
        "indigo": ("rgba(30, 41, 59, 0.92)", "rgba(167, 139, 250, 0.35)"),
        "emerald": ("rgba(6, 78, 59, 0.78)", "rgba(52, 211, 153, 0.45)"),
        "rose": ("rgba(127, 29, 29, 0.78)", "rgba(248, 113, 113, 0.45)"),
    }
    bg, border = borders.get(accent, borders["indigo"])
    target = container if container is not None else st.sidebar
    target.markdown(
        f"""
        <div style="
            background: {bg};
            border: 1px solid {border};
            border-radius: 12px;
            padding: 0.72rem 0.85rem;
            margin: 0.35rem 0 0.65rem 0;
            color: #f8fafc;
            font-size: 0.88rem;
            line-height: 1.45;
            word-break: break-word;
        ">{text}</div>
        """,
        unsafe_allow_html=True,
    )


def is_admin_user(email: str | None) -> bool:
    if not email:
        return False
    clean = email.strip().lower()
    raw_admins = ""
    try:
        if "ADMIN_EMAILS" in st.secrets:
            raw_admins = str(st.secrets["ADMIN_EMAILS"])
    except Exception:
        pass
    if not raw_admins:
        raw_admins = os.getenv("ADMIN_EMAILS", "kuknyo.bence@gmail.com")
    admins = {a.strip().lower() for a in raw_admins.split(",") if a.strip()}
    return clean in admins


def get_valid_pro_codes() -> set[str]:
    raw_codes = ""
    try:
        if "PRO_ACCESS_CODES" in st.secrets:
            raw_codes = str(st.secrets["PRO_ACCESS_CODES"])
    except Exception:
        pass
    if not raw_codes:
        raw_codes = os.getenv("PRO_ACCESS_CODES", "REELPRO2026")
    return {c.strip() for c in raw_codes.split(",") if c.strip()}


def _build_smart_label(source_id: str, tone_slug: str, lang_slug: str, stamp_short: str, result: SocialOutputs, manual_text: str = "") -> str:
    candidate = ""
    for raw in [
        result.short_video_hook,
        result.youtube_shorts_pack.splitlines()[0] if result.youtube_shorts_pack.strip() else "",
        result.facebook_post.splitlines()[0] if result.facebook_post.strip() else "",
        manual_text.strip(),
    ]:
        cleaned = " ".join(str(raw or "").split())
        cleaned = cleaned.lstrip("0123456789. )-#*•").strip()
        if len(cleaned) >= 6:
            candidate = cleaned
            break

    if candidate:
        if len(candidate) > 38:
            candidate = candidate[:38].rsplit(" ", 1)[0].strip() + "…"
        prefix = candidate
    else:
        prefix = "Kézi szöveg" if source_id == "demo_or_manual" else source_id

    return f"{prefix} ({tone_slug}, {lang_slug}) – {stamp_short}"


def build_markdown(source_id: str, tone_slug: str, lang_slug: str, result: SocialOutputs) -> str:
    hooks_md = "\n".join(f"{i + 1}. {h}" for i, h in enumerate(result.ab_hooks))
    cues_md = "\n".join(f"- {cue}" for cue in result.visual_cues)
    prompts_md = "\n".join(f"- {p}" for p in result.ai_video_prompts)
    thread_md = "\n".join(f"{i + 1}. {item}" for i, item in enumerate(result.x_thread))
    hook_fmt = _break_lines_readable(result.short_video_hook, paragraph_mode=False)
    script_fmt = _break_lines_readable(result.short_video_script, paragraph_mode=True)
    yt_fmt = _break_lines_readable(result.youtube_shorts_pack, paragraph_mode=False)
    fb_fmt = _break_lines_readable(result.facebook_post, paragraph_mode=True)
    li_fmt = _break_lines_readable(result.linkedin_post, paragraph_mode=True)
    news_fmt = _break_lines_readable(result.newsletter_draft, paragraph_mode=True)

    return (
        f"# ReelCraft kimenet – `{source_id}` ({tone_slug}, {lang_slug})\n\n"
        f"## A/B Hook variációk\n{hooks_md}\n\n"
        f"## TikTok / Reels Hook\n{hook_fmt}\n\n"
        f"## TikTok / Reels Szkript\n{script_fmt}\n\n"
        f"## Vágási / vizuális tippek\n{cues_md}\n\n"
        f"## Rövid videós cím és leírás\n{yt_fmt}\n\n"
        f"## Facebook Poszt\n{fb_fmt}\n\n"
        f"## LinkedIn Poszt\n{li_fmt}\n\n"
        f"## AI Videópromptok\n{prompts_md}\n\n"
        f"## X Thread\n{thread_md}\n\n"
        f"## Hírlevél-vázlat\n{news_fmt}\n"
    )


def _break_lines_readable(val: object, paragraph_mode: bool = False) -> str:
    import re
    typo_fixes = {
        "többfatoros": "többcsatornás",
        "Többfatoros": "Többcsatornás",
        "elköthetsz": "elkövethetsz",
        "Elköthetsz": "Elkövethetsz",
    }
    for wrong, right in typo_fixes.items():
        s = re.sub(rf"\b{re.escape(wrong)}\b", right, s)
    s = str(val or "").strip()
    if not s:
        return ""

    # Tárgy: sor kiemelese a hirlevel elejere, ha belul szerepel
    subject_line = ""
    subj_match = re.search(r"(?:^|\n)\s*(Tárgy:|Subject:)\s*(.+)", s, flags=re.IGNORECASE)
    if subj_match:
        prefix_lbl = subj_match.group(1).strip()
        subj_val = subj_match.group(2).strip()
        subject_line = f"**{prefix_lbl}** {subj_val}"
        s = (s[:subj_match.start()] + s[subj_match.end():]).strip()

    # Elvalaszto a mondatok/bekezdesek kozott
    sep = "\n\n" if paragraph_mode else "  \n"
    raw_lines = [ln.strip() for ln in s.splitlines() if ln.strip()]

    formatted_parts = []
    for line in raw_lines:
        is_list = line.startswith(("-", "*", "•")) or (
            len(line) > 2 and line[0].isdigit() and line[1:3] in (". ", ") ")
        )
        if is_list:
            formatted_parts.append(line)
            continue

        # Mondatvegi irasjelek menti szetbontas
        sentences = []
        buf = []
        i = 0
        n = len(line)
        while i < n:
            ch = line[i]
            buf.append(ch)
            if ch in ".!?" and (i + 1 == n or line[i + 1] == " "):
                piece = "".join(buf).strip()
                if piece and not (len(piece) <= 3 and piece[:-1].isdigit()):
                    sentences.append(piece)
                    buf = []
            i += 1
        if buf:
            tail = "".join(buf).strip()
            if tail:
                sentences.append(tail)

        # Ha az utolso mondat egy rovid email/elerhetoseg, osszefuzzuk az elotte levo mondattal
        merged = []
        for sent in sentences:
            if merged and len(sent) <= 45 and "@" in sent and not sent.lower().startswith(("írj ", "elérhetőség:", "kapcsolat:")):
                merged[-1] = f"{merged[-1]} {sent}"
            else:
                merged.append(sent)

        formatted_parts.append(sep.join(merged))

    body = "\n\n".join(formatted_parts)
    if subject_line:
        return f"{subject_line}\n\n{body}".strip()
    return body

def _hydrate_history_from_db(email: str) -> list[dict]:
    items: list[dict] = []
    for row in get_user_generations(email, limit=HISTORY_LIMIT):
        try:
            raw_obj = json.loads(row["json_text"])
            raw_obj.setdefault("ab_hooks", [raw_obj.get("short_video_hook", "")])
            raw_obj.setdefault("facebook_post", "")
            raw_obj.setdefault("ai_video_prompts", [])
            parsed_res = SocialOutputs.model_validate(raw_obj)
            items.append(
                {
                    "label": row["label"],
                    "markdown": row["markdown_text"],
                    "json": row["json_text"],
                    "md_name": row["md_name"],
                    "json_name": row["json_name"],
                    "result": parsed_res,
                }
            )
        except Exception:
            continue
    return items


if "ui_lang" not in st.session_state:
    st.session_state.ui_lang = "hu"
if "history" not in st.session_state:
    st.session_state.history = []
if "history_loaded_for" not in st.session_state:
    st.session_state.history_loaded_for = None
if "active_item" not in st.session_state:
    st.session_state.active_item = None
if "show_advanced" not in st.session_state:
    st.session_state.show_advanced = True
if "manual_text_value" not in st.session_state:
    st.session_state.manual_text_value = ""
if "user_email" not in st.session_state:
    st.session_state.user_email = None

if not st.session_state.user_email:
    restored_email = _parse_session_token(str(st.query_params.get("rc_sess", "")))
    if restored_email:
        st.session_state.user_email = restored_email

t = UI_TEXTS.get(st.session_state.ui_lang, UI_TEXTS["hu"])

st.set_page_config(page_title=t["page_title"], page_icon="🎬", layout="wide")



st.markdown(
    """
    <style>
        [data-testid="stAppViewContainer"] {
            background:
                radial-gradient(circle at 12% 14%, rgba(124, 58, 237, 0.14), transparent 36%),
                radial-gradient(circle at 88% 18%, rgba(14, 165, 233, 0.13), transparent 38%),
                radial-gradient(circle at 50% 92%, rgba(99, 102, 241, 0.10), transparent 45%),
                linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%);
        }
        [data-testid="stHeader"] {
            background: transparent;
        }
        [data-testid="stSidebar"] {
            background: linear-gradient(180deg, #0f172a 0%, #1e1b4b 100%);
        }
        [data-testid="stSidebar"] h1,
        [data-testid="stSidebar"] h2,
        [data-testid="stSidebar"] h3,
        [data-testid="stSidebar"] label,
        [data-testid="stSidebar"] .stCaption,
        [data-testid="stSidebar"] p {
            color: #f8fafc !important;
        }
        [data-testid="stSidebar"] [data-baseweb="input"],
        [data-testid="stSidebar"] [data-baseweb="input"] > div,
        [data-testid="stSidebar"] [data-baseweb="select"] > div,
        [data-testid="stSidebar"] input {
            background-color: #1e293b !important;
            color: #f8fafc !important;
            border-color: rgba(148, 163, 184, 0.45) !important;
        }
        [data-testid="stSidebar"] input::placeholder {
            color: #94a3b8 !important;
            opacity: 1 !important;
        }
        [data-testid="stSidebar"] button {
            background-color: #312e81 !important;
            color: #ffffff !important;
            border: 1px solid rgba(167, 139, 250, 0.55) !important;
        }
        [data-testid="stSidebar"] button * {
            color: #ffffff !important;
        }
        [data-testid="stSidebar"] button:hover {
            background-color: #4338ca !important;
            border-color: #c4b5fd !important;
        }
        [data-testid="stSidebar"] [data-baseweb="select"] span {
            color: #f8fafc !important;
        }
        .block-container {
            padding-top: 1.4rem;
            padding-bottom: 3.5rem;
            max-width: 1160px;
        }
        .rc-hero {
            position: relative;
            background: radial-gradient(circle at 15% 15%, rgba(139, 92, 246, 0.42), transparent 52%),
                        radial-gradient(circle at 85% 25%, rgba(14, 165, 233, 0.25), transparent 50%),
                        linear-gradient(125deg, #090d16 0%, #17153b 55%, #0f172a 100%);
            border: 1px solid rgba(167, 139, 250, 0.42);
            border-radius: 22px;
            padding: 2rem 2.15rem;
            margin-bottom: 1.35rem;
            color: #f8fafc;
            box-shadow: 0 22px 50px rgba(15, 23, 42, 0.22);
        }
        .rc-kicker {
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            font-size: 0.76rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #ddd6fe;
            background: rgba(139, 92, 246, 0.24);
            border: 1px solid rgba(167, 139, 250, 0.48);
            padding: 0.3rem 0.75rem;
            border-radius: 999px;
            margin-bottom: 0.85rem;
        }
        .rc-hero-title {
            font-size: 2.2rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            line-height: 1.15;
            margin: 0 0 0.55rem 0;
            color: #ffffff;
        }
        .rc-hero-sub {
            font-size: 1.02rem;
            line-height: 1.55;
            color: #cbd5e1;
            margin: 0 0 1.2rem 0;
            max-width: 840px;
        }
        .rc-metric-row {
            display: grid;
            grid-template-columns: repeat(4, minmax(140px, 1fr));
            gap: 0.75rem;
        }
        @media (max-width: 820px) {
            .rc-metric-row {
                grid-template-columns: repeat(2, minmax(140px, 1fr));
            }
        }
        .rc-metric-box {
            background: rgba(255, 255, 255, 0.07);
            border: 1px solid rgba(255, 255, 255, 0.15);
            border-radius: 14px;
            padding: 0.72rem 0.9rem;
            backdrop-filter: blur(6px);
        }
        .rc-metric-val {
            font-size: 1.05rem;
            font-weight: 750;
            color: #f8fafc;
        }
        .rc-metric-lbl {
            font-size: 0.78rem;
            color: #cbd5e1;
            margin-top: 0.1rem;
        }
        div[data-testid="stVerticalBlockBorderWrapper"] {
            border-radius: 18px !important;
            background: rgba(15, 23, 42, 0.78) !important;
            backdrop-filter: blur(8px) !important;
            border-color: rgba(124, 58, 237, 0.22) !important;
            box-shadow: 0 12px 30px rgba(15, 23, 42, 0.06) !important;
        }
        div.stButton > button[kind="primary"] {
            background: linear-gradient(90deg, #7c3aed 0%, #4f46e5 55%, #0ea5e9 100%) !important;
            border: none !important;
            color: #ffffff !important;
            border-radius: 12px !important;
            padding: 0.75rem 1.6rem !important;
            font-size: 1rem !important;
            font-weight: 700 !important;
            box-shadow: 0 10px 24px rgba(79, 70, 229, 0.32) !important;
            transition: transform 0.15s ease, box-shadow 0.15s ease !important;
        }
        div.stButton > button[kind="primary"]:hover {
            transform: translateY(-1px) !important;
            box-shadow: 0 14px 28px rgba(79, 70, 229, 0.42) !important;
        }
        div[data-testid="stExpander"] {
            border-radius: 16px !important;
            border: 1.5px solid rgba(124, 58, 237, 0.42) !important;
            background: linear-gradient(135deg, rgba(124, 58, 237, 0.08) 0%, rgba(14, 165, 233, 0.07) 100%), rgba(15, 23, 42, 0.78) !important;
            box-shadow: 0 10px 26px rgba(79, 70, 229, 0.10) !important;
            margin-bottom: 1.15rem !important;
            overflow: hidden !important;
        }
        div[data-testid="stExpander"] summary {
            padding: 0.35rem 0.6rem !important;
            font-weight: 700 !important;
            color: #f8fafc !important;
        }
        div[data-testid="stExpander"] summary:hover {
            background: rgba(124, 58, 237, 0.07) !important;
        }
        button[data-baseweb="tab"] {
            font-weight: 650 !important;
            border-radius: 10px 10px 0 0 !important;
            padding: 0.6rem 1rem !important;
        }
    
            div[data-testid="stExpander"],
            div[data-testid="stExpander"] > details,
            div[data-testid="stExpander"] details > summary,
            [data-testid="stExpanderDetails"] {
                background: rgba(15, 23, 42, 0.88) !important;
                background-color: rgba(15, 23, 42, 0.88) !important;
                color: #f8fafc !important;
                border-color: rgba(124, 58, 237, 0.42) !important;
            }
            div[data-testid="stExpander"] summary *,
            [data-testid="stExpanderDetails"] label,
            [data-testid="stExpanderDetails"] p,
            [data-testid="stExpanderDetails"] span {
                color: #f8fafc !important;
            }

            
            div[data-testid="stTextInput"] input,
            div[data-testid="stTextArea"] textarea,
            div[data-baseweb="input"] > div,
            div[data-baseweb="input"] input,
            div[data-baseweb="textarea"] > div,
            div[data-baseweb="textarea"] textarea,
            div[data-baseweb="select"] > div {
                background-color: rgba(15, 23, 42, 0.92) !important;
                background: rgba(15, 23, 42, 0.92) !important;
                color: #f8fafc !important;
                border-color: rgba(148, 163, 184, 0.35) !important;
            }
            div[data-testid="stTextInput"] input::placeholder,
            div[data-testid="stTextArea"] textarea::placeholder,
            div[data-baseweb="input"] input::placeholder,
            div[data-baseweb="textarea"] textarea::placeholder {
                color: rgba(203, 213, 225, 0.68) !important;
                opacity: 1 !important;
            }

            
            div[data-testid="stCode"] pre,
            div[data-testid="stCode"] code,
            .stCodeBlock pre,
            .stCodeBlock code,
            pre code {
                white-space: pre-wrap !important;
                word-break: break-word !important;
                overflow-wrap: anywhere !important;
            }

            
            /* ADMIN_CODE_DARK_CONTRAST */
            div[data-testid="stCode"],
            div[data-testid="stCode"] > div,
            div[data-testid="stCode"] pre,
            div[data-testid="stCode"] code,
            div[data-testid="stCode"] pre span,
            div[data-testid="stCode"] code span,
            .stCodeBlock,
            .stCodeBlock pre,
            .stCodeBlock code,
            .stCodeBlock pre span,
            .stCodeBlock code span,
            pre,
            code {
                background-color: #0f172a !important;
                background: #0f172a !important;
                color: #f8fafc !important;
                white-space: pre-wrap !important;
                word-break: break-word !important;
                overflow-wrap: anywhere !important;
            }

            </style>
    """,
    unsafe_allow_html=True,
)

st.sidebar.markdown(f"### {t['auth_title']}")

current_user = None
if st.session_state.user_email and is_db_configured():
    try:
        current_user = get_user_by_email(st.session_state.user_email)
        if current_user and st.session_state.history_loaded_for != current_user["email"]:
            st.session_state.history = _hydrate_history_from_db(current_user["email"])
            st.session_state.history_loaded_for = current_user["email"]
            if st.session_state.history and st.session_state.active_item is None:
                st.session_state.active_item = st.session_state.history[0]
    except Exception as db_err:
        render_sidebar_card(f"⚠️ {db_err}", "rose")

if not is_db_configured():
    render_sidebar_card("⚠️ Supabase nincs beállítva a Secrets-ben.", "rose")
elif current_user:
    render_sidebar_card(f"👤 <b>{current_user['email']}</b>", "indigo")
    if is_admin_user(current_user["email"]):
        if "admin_mode" not in st.session_state:
            st.session_state.admin_mode = False
        st.session_state.admin_mode = st.sidebar.toggle(
            "👑 Admin Központ megnyitása",
            value=st.session_state.admin_mode,
            key="admin_mode_toggle",
        )

    if st.sidebar.button(t["logout_btn"], use_container_width=True):
        st.session_state.user_email = None
        st.session_state.history = []
        st.session_state.history_loaded_for = None
        st.session_state.active_item = None
        if "rc_sess" in st.query_params:
            del st.query_params["rc_sess"]
        st.rerun()

    st.sidebar.divider()
    with st.sidebar.expander(t['brand_title'], expanded=False):
        saved_brand = str(current_user.get("brand_profile") or "")
        bp_parsed = _parse_brand_profile(saved_brand)
        bp_name = st.text_input(t.get("bp_name_lbl", "Márka / Cégnév"), value=bp_parsed["name"], placeholder=t.get("bp_name_ph", "Pl.: ReelCraft"), key="bp_name_w")
        bp_desc = st.text_area(t.get("bp_desc_lbl", "Rövid leírás / Profil"), value=bp_parsed["desc"], height=68, placeholder=t.get("bp_desc_ph", "Rövid háttérleírás"), key="bp_desc_w")
        bp_addr = st.text_input(t.get("bp_addr_lbl", "Cím / Helyszín (opcionális)"), value=bp_parsed["address"], placeholder=t.get("bp_addr_ph", ""), key="bp_addr_w")
        bp_phone = st.text_input(t.get("bp_phone_lbl", "Telefonszám (opcionális)"), value=bp_parsed["phone"], placeholder=t.get("bp_phone_ph", ""), key="bp_phone_w")
        bp_contact = st.text_input(t.get("bp_contact_lbl", "E-mail / Weboldal (opcionális)"), value=bp_parsed["contact"], placeholder=t.get("bp_contact_ph", ""), key="bp_contact_w")
        bp_extra = st.text_area(t.get("bp_extra_lbl", "Egyéb / Stílus, nyitvatartás (opcionális)"), value=bp_parsed["extra"], height=68, placeholder=t.get("bp_extra_ph", ""), key="bp_extra_w")
        brand_input = _format_brand_profile({
            "name": bp_name,
            "desc": bp_desc,
            "address": bp_addr,
            "phone": bp_phone,
            "contact": bp_contact,
            "extra": bp_extra,
        })
        if st.button(t["brand_save_btn"], use_container_width=True):
            try:
                update_user_brand_profile(current_user["email"], brand_input)
                st.success(t["brand_saved"])
                st.rerun()
            except Exception as bp_err:
                render_sidebar_card(f"⚠️ {bp_err}", "rose")
    st.divider()
    st.sidebar.divider()
    with st.sidebar.expander(t['hist_title'], expanded=False):
        if st.session_state.history:
            labels = [item["label"] for item in st.session_state.history]
            selected_idx = st.selectbox(
                t["hist_select"],
                options=range(len(labels)),
                format_func=lambda idx: labels[idx],
            )
            if st.button(t["hist_load_btn"], use_container_width=True):
                st.session_state.active_item = st.session_state.history[selected_idx]
                st.rerun()

            chosen_hist_item = st.session_state.history[selected_idx]
            st.caption("✏️ Átnevezés / Törlés")
            renamed_val = st.text_input(
                "Új elnevezés",
                value=chosen_hist_item["label"],
                key=f"hist_rename_input_{selected_idx}",
            )
            hc1, hc2 = st.columns(2)
            with hc1:
                if st.button("💾 Mentés", use_container_width=True, key=f"hist_rename_save_{selected_idx}"):
                    try:
                        if current_user and chosen_hist_item.get("md_name"):
                            rename_user_generation(current_user["email"], chosen_hist_item["md_name"], renamed_val)
                        st.session_state.history[selected_idx]["label"] = renamed_val.strip()
                        if st.session_state.active_item and st.session_state.active_item.get("md_name") == chosen_hist_item.get("md_name"):
                            st.session_state.active_item["label"] = renamed_val.strip()
                        st.rerun()
                    except Exception as r_err:
                        render_sidebar_card(f"⚠️ {r_err}", "rose", container=st)
            with hc2:
                if st.button("🗑️ Törlés", use_container_width=True, key=f"hist_del_btn_{selected_idx}"):
                    try:
                        if current_user and chosen_hist_item.get("md_name"):
                            delete_user_generation(current_user["email"], chosen_hist_item["md_name"])
                        removed_md = chosen_hist_item.get("md_name")
                        st.session_state.history.pop(selected_idx)
                        if st.session_state.active_item and st.session_state.active_item.get("md_name") == removed_md:
                            st.session_state.active_item = st.session_state.history[0] if st.session_state.history else None
                        st.rerun()
                    except Exception as d_err:
                        render_sidebar_card(f"⚠️ {d_err}", "rose", container=st)
        else:
            render_sidebar_card(t["hist_empty"], "indigo", container=st)

    st.sidebar.divider()
    with st.sidebar.expander(t['api_box_title'], expanded=False):
        is_pro_account = current_user.get("plan") == "pro"
        used_count = int(current_user.get("free_uses", 0))

        if is_pro_account:
            render_sidebar_card(t["pro_active"], "emerald", container=st)
        else:
            render_sidebar_card(t["free_status"].format(used=used_count, limit=FREE_TRIAL_LIMIT), "indigo", container=st)
            pro_code_input = st.text_input(
                t["pro_code_label"],
                type="password",
                placeholder=t["pro_code_placeholder"],
                key="pro_code_widget",
            ).strip()
            if st.button(t["pro_activate_btn"], use_container_width=True):
                if pro_code_input and (redeem_promo_code(pro_code_input) or pro_code_input.upper() in {c.upper() for c in get_valid_pro_codes()}):
                    try:
                        upgrade_user_to_pro(current_user["email"])
                        st.rerun()
                    except Exception as up_err:
                        render_sidebar_card(f"⚠️ {up_err}", "rose", container=st)
                else:
                    render_sidebar_card(t["pro_invalid"], "rose", container=st)

    st.divider()

else:
    auth_tab_login, auth_tab_reg = st.sidebar.tabs([t["tab_login"], t["tab_register"]])
    with auth_tab_login:
        login_email = st.text_input(t["email_label"], key="login_email_input")
        login_pass = st.text_input(t["pass_label"], type="password", key="login_pass_input")
        if st.button(t["login_btn"], use_container_width=True, key="login_submit_btn"):
            try:
                user_rec = login_user(login_email, login_pass)
                st.session_state.user_email = user_rec["email"]
                st.session_state.history_loaded_for = None
                st.session_state.active_item = None
                st.query_params["rc_sess"] = _make_session_token(user_rec["email"])
                st.rerun()
            except Exception as auth_err:
                render_sidebar_card(f"❌ {auth_err}", "rose")

    with auth_tab_reg:
        reg_email = st.text_input(t["email_label"], key="reg_email_input")
        reg_pass = st.text_input(t["pass_label"], type="password", key="reg_pass_input")
        if st.button(t["reg_btn"], use_container_width=True, key="reg_submit_btn"):
            try:
                user_rec = register_user(reg_email, reg_pass)
                st.session_state.user_email = user_rec["email"]
                st.session_state.history = []
                st.session_state.history_loaded_for = user_rec["email"]
                st.session_state.active_item = None
                st.query_params["rc_sess"] = _make_session_token(user_rec["email"])
                st.rerun()
            except Exception as reg_err:
                render_sidebar_card(f"❌ {reg_err}", "rose")

top_lang_col, _ = st.columns([1.6, 3.4])
with top_lang_col:
    chosen_ui = st.selectbox(
        t["ui_lang_label"],
        options=list(UI_LANG_MAP.keys()),
        index=list(UI_LANG_MAP.keys()).index(st.session_state.ui_lang),
        format_func=lambda code: f"{UI_LANG_MAP[code][0]}  {UI_LANG_MAP[code][1]} ({code.upper()})",
        key="ui_lang_picker_widget",
    )
    if chosen_ui != st.session_state.ui_lang:
        st.session_state.ui_lang = chosen_ui
        st.rerun()

_logo_uri = _get_logo_data_uri()
_hero_logo_html = (
    f'<img src="{_logo_uri}" alt="ReelCraft Logo" '
    f'style="display:block;width:auto;max-width:320px;max-height:150px;'
    f'margin-bottom:0.9rem;border:none;outline:none;border-radius:10px;'
    f'object-fit:contain;box-shadow:0 6px 18px rgba(0,0,0,0.32);" />'
    if _logo_uri else ""
)
st.markdown(
    f"""
    <div class="rc-hero">
            {_hero_logo_html}
        <h1 class="rc-hero-title">{t["hero_title"]}</h1>
        <p class="rc-hero-sub">{t["hero_sub"]}</p>
        <div class="rc-metric-row">
            <div class="rc-metric-box">
                <div class="rc-metric-val">{t["m1_val"]}</div>
                <div class="rc-metric-lbl">{t["m1_lbl"]}</div>
            </div>
            <div class="rc-metric-box">
                <div class="rc-metric-val">{t["m2_val"]}</div>
                <div class="rc-metric-lbl">{t["m2_lbl"]}</div>
            </div>
            <div class="rc-metric-box">
                <div class="rc-metric-val">{t["m3_val"]}</div>
                <div class="rc-metric-lbl">{t["m3_lbl"]}</div>
            </div>
            <div class="rc-metric-box">
                <div class="rc-metric-val">{t["m4_val"]}</div>
                <div class="rc-metric-lbl">{t["m4_lbl"]}</div>
            </div>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if current_user and is_admin_user(current_user["email"]) and st.session_state.get("admin_mode", False):
    with st.container(border=True):
        st.markdown("## 👑 ReelCraft Admin Központ")
        st.caption("Teljes rendszerfelügyelet: felhasználók, előfizetések, kuponkódok és generált csomagok.")

        all_users = admin_list_users(limit=500)
        all_gens = admin_list_all_generations(limit=150)
        all_promos = list_promo_codes()

        total_u = len(all_users)
        pro_u = sum(1 for u in all_users if u.get("plan") == "pro")
        free_u = total_u - pro_u
        total_g = len(all_gens)

        k1, k2, k3, k4 = st.columns(4)
        k1.metric("👥 Összes fiók", total_u)
        k2.metric("🌟 PRO ügyfelek", pro_u)
        k3.metric("🎁 Free próba fiókok", free_u)
        k4.metric("📦 Legyártott csomagok", total_g)

        st.markdown("")
        adm_tab_users, adm_tab_promos, adm_tab_gens = st.tabs([
            "👥 Felhasználók & Csomagok",
            "🎟️ Kuponkódok / PRO kulcsok",
            "🗂️ Összes generált tartalom",
        ])

        with adm_tab_users:
            search_q = st.text_input("🔍 Keresés e-mail cím vagy márkaprofil alapján", placeholder="pl. harap6 vagy gmail.com").strip().lower()
            filtered_users = [
                u for u in all_users
                if not search_q
                or search_q in str(u.get("email", "")).lower()
                or search_q in str(u.get("brand_profile", "")).lower()
            ]

            if filtered_users:
                st.dataframe(
                    [
                        {
                            "E-mail": u.get("email"),
                            "Csomag": "🌟 PRO" if u.get("plan") == "pro" else "🎁 Free",
                            "Elhasznált próba": f"{u.get('free_uses', 0)} / {FREE_TRIAL_LIMIT}",
                            "Márkaprofil": (u.get("brand_profile") or "—")[:60],
                            "Utolsó generálás": next(
                                (str(g.get("created_at", ""))[:16].replace("T", " ") for g in all_gens if g.get("user_email") == u.get("email")),
                                "—"
                            ),
                            "Regisztrált": str(u.get("created_at", ""))[:19].replace("T", " "),
                        }
                        for u in filtered_users
                    ],
                    use_container_width=True,
                    hide_index=True,
                )

                st.markdown("#### 🛠️ Fiók műveletek")
                user_emails = [u["email"] for u in filtered_users]
                target_email = st.selectbox("Válassz felhasználót a kezeléshez", options=user_emails, key="adm_target_user")
                target_obj = next((u for u in filtered_users if u["email"] == target_email), None)

                if target_obj:
                    c_act1, c_act2, c_act3, c_act4 = st.columns(4)
                    with c_act1:
                        if st.button("🌟 PRO-ra emelés", use_container_width=True, key="adm_btn_pro"):
                            admin_set_user_plan(target_email, "pro")
                            st.success(f"{target_email} mostantól PRO!")
                            st.rerun()
                    with c_act2:
                        if st.button("⬇️ Vissza Free-re", use_container_width=True, key="adm_btn_free"):
                            admin_set_user_plan(target_email, "free")
                            st.info(f"{target_email} visszaállítva Free csomagra.")
                            st.rerun()
                    with c_act3:
                        if st.button("🔄 Próba nullázása (0/2)", use_container_width=True, key="adm_btn_reset"):
                            admin_reset_free_uses(target_email, 0)
                            st.success(f"{target_email} próba-számlálója nullázva!")
                            st.rerun()
                    with c_act4:
                        if target_email != current_user["email"]:
                            if st.button("🗑️ Fiók törlése", use_container_width=True, key="adm_btn_del"):
                                admin_delete_user(target_email)
                                st.warning(f"{target_email} törölve.")
                                st.rerun()

                    with st.expander("🏷️ Ügyfél márkaprofiljának szerkesztése"):
                        adm_bp = st.text_area(
                            "Márkaprofil szövege",
                            value=str(target_obj.get("brand_profile") or ""),
                            height=90,
                            key="adm_bp_editor",
                        )
                        if st.button("💾 Ügyfél márkaprofiljának mentése", key="adm_bp_save"):
                            update_user_brand_profile(target_email, adm_bp)
                            st.success("Márkaprofil frissítve!")
                            st.rerun()
            else:
                st.info("Nincs a keresésnek megfelelő felhasználó.")

        with adm_tab_promos:
            st.markdown("#### ➕ Új PRO kuponkód létrehozása")
            pc1, pc2, pc3 = st.columns([2, 2, 1])
            with pc1:
                new_code = st.text_input("Kuponkód neve", placeholder="pl. HARAP6VIP vagy VIP2026", key="adm_new_code")
            with pc2:
                new_note = st.text_input("Megjegyzés (kinek készült)", placeholder="pl. Gábor büfékocsi", key="adm_new_note")
            with pc3:
                new_max = st.number_input("Max beváltás", min_value=1, max_value=10000, value=1, key="adm_new_max")

            if st.button("🎟️ Kuponkód létrehozása", type="primary", key="adm_create_promo"):
                try:
                    create_promo_code(new_code, new_note, int(new_max))
                    st.success(f"Kuponkód létrehozva: {new_code.strip().upper()}")
                    st.rerun()
                except Exception as pe:
                    st.error(f"Hiba: {pe}")

            st.markdown("#### 📋 Meglévő kuponkódok")
            if all_promos:
                st.dataframe(
                    [
                        {
                            "Kód": p.get("code"),
                            "Megjegyzés": p.get("note") or "—",
                            "Beváltva": f"{p.get('used_count', 0)} / {p.get('max_uses', 1)}",
                            "Állapot": "✅ Aktív" if p.get("is_active") else "⛔ Inaktív",
                            "Létrehozva": str(p.get("created_at", ""))[:19].replace("T", " "),
                        }
                        for p in all_promos
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
                sel_code = st.selectbox("Kuponkód kezelése", options=[p["code"] for p in all_promos], key="adm_sel_promo")
                sel_p_obj = next((p for p in all_promos if p["code"] == sel_code), None)
                if sel_p_obj:
                    pb1, pb2 = st.columns(2)
                    with pb1:
                        next_state = not bool(sel_p_obj.get("is_active", True))
                        btn_lbl = "⛔ Felfüggesztés" if not next_state else "✅ Újraaktiválás"
                        if st.button(btn_lbl, use_container_width=True, key="adm_toggle_promo"):
                            toggle_promo_code(sel_code, next_state)
                            st.rerun()
                    with pb2:
                        if st.button("🗑️ Kuponkód törlése", use_container_width=True, key="adm_del_promo"):
                            delete_promo_code(sel_code)
                            st.rerun()
            else:
                st.info("Még nincs kuponkód az adatbázisban (futtasd le a Supabase SQL-t!).")

        with adm_tab_gens:
            if all_gens:
                st.dataframe(
                    [
                        {
                            "Felhasználó": g.get("user_email"),
                            "Csomag címe": g.get("label"),
                            "Időpont": str(g.get("created_at", ""))[:19].replace("T", " "),
                        }
                        for g in all_gens
                    ],
                    use_container_width=True,
                    hide_index=True,
                )
                gen_options = [f"{g.get('user_email')} | {g.get('label')}" for g in all_gens]
                sel_g_idx = st.selectbox(
                    "Válassz egy csomagot megtekintésre vagy törlésre",
                    options=range(len(gen_options)),
                    format_func=lambda idx: gen_options[idx],
                    key="adm_sel_gen",
                )
                chosen_g = all_gens[sel_g_idx]
                gb1, gb2 = st.columns(2)
                with gb1:
                    st.download_button(
                        "⬇️ Csomag letöltése (.md)",
                        data=chosen_g.get("markdown_text", ""),
                        file_name=chosen_g.get("md_name", "pack.md"),
                        mime="text/markdown",
                        use_container_width=True,
                        key="adm_dl_gen",
                    )
                with gb2:
                    if st.button("🗑️ Előzmény törlése", use_container_width=True, key="adm_del_gen"):
                        admin_delete_generation(chosen_g["id"])
                        st.rerun()
                with st.expander("📄 Teljes generált tartalom előnézete", expanded=True):
                    st.code(chosen_g.get("markdown_text", ""), language="markdown", wrap_lines=True)
            else:
                st.info("Még nincs mentett generálás a rendszerben.")
    st.stop()

with st.expander(t["guide_title"], expanded=False):
    st.markdown(t["guide_intro"])
    g_col1, g_col2 = st.columns(2)
    with g_col1:
        st.markdown(t["guide_steps"])
    with g_col2:
        st.markdown(t["guide_ideas"])

with st.container(border=True):
    st.markdown(f"### {t['step1_title']}")
    with st.expander("🚀 30 másodperces ügyfél-indító (gyors példa helyi ajánlathoz)", expanded=False):
        st.caption("Egy kattintással betölt egy kész, helyi street food / napi ajánlat példát a kézi szövegmezőbe, hogy azonnal kipróbálhasd.")
        if st.button("🍔 Helyi napi ajánlat minta betöltése", key="starter_local_offer_btn"):
            st.session_state.manual_text_value = (
                "Ma 11:30-tól frissen sütjük a ropogós házi lecsós lángost és a sajtos-tejfölös klasszikust. "
                "A szaftos tépett húsos szendvicsből is korlátozott adag készült. "
                "Gyere be ebédre vagy délutáni beugróra, amíg a készlet tart!"
            )
            st.session_state.show_advanced = True
            st.rerun()
    url_input = st.text_input(
        t["url_label"],
        placeholder=t["url_placeholder"],
    )

    manual_text = st.text_area(
        t["manual_label"],
        value=st.session_state.manual_text_value,
        height=145,
        placeholder=t["manual_placeholder"],
        key="primary_source_textarea",
    )
    st.session_state.manual_text_value = manual_text

    col1, col2, col3 = st.columns(3)
    with col1:
        tone_key = st.selectbox(
            t["tone_label"],
            options=list(TONE_MAP.keys()),
            index=2,
            format_func=lambda k: f"{TONE_MAP[k][0].capitalize()} – {TONE_MAP[k][1]}",
        )
    with col2:
        lang_key = st.selectbox(
            t["out_lang_label"],
            options=list(LANG_MAP.keys()),
            index=0,
            format_func=lambda k: f"{LANG_MAP[k][1].capitalize()} ({LANG_MAP[k][0]})",
        )
    with col3:
        preset_key = st.selectbox(
            t["preset_label"],
            options=list(PRESET_MAP.keys()),
            index=0,
            format_func=lambda k: PRESET_MAP[k][0],
        )

    custom_note = st.text_input(
        t["note_label"],
        value=PRESET_MAP[preset_key][1],
        placeholder=t["note_placeholder"],
    )
    promo_offer = st.text_input(
        "🔥 Napi ajánlat / akció / ár / esemény (opcionális gyorsmező)",
        placeholder="Pl.: Csülkös babgulyás 2290 Ft, házi lángos 1190 Ft, péntek 18:00-ig",
        key="promo_offer_input",
    )
    active_brand_profile = ""
    if current_user and str(current_user.get("brand_profile") or "").strip():
        use_brand = st.checkbox(t["use_brand_chk"], value=True, key="use_brand_chk_widget")
        if use_brand:
            active_brand_profile = str(current_user.get("brand_profile") or "").strip()

    with st.expander(t["adv_title"], expanded=st.session_state.show_advanced):
        st.markdown(t["byok_guide"])
        if st.button(t["sample_btn"]):
            st.session_state.manual_text_value = SAMPLE_TRANSCRIPT
            st.rerun()



        custom_api_key = st.text_input(
            t["api_key_label"],
            type="password",
        ).strip()

    if current_user and current_user.get("plan") != "pro" and custom_api_key:
        render_sidebar_card(t["byok_active"], "emerald")

    st.markdown("")
    run_clicked = st.button(t["run_btn"], type="primary")

if run_clicked:
    has_manual = bool(manual_text.strip())
    has_url = bool(url_input.strip())

    if not current_user:
        st.warning(t["login_required"])
    else:
        is_pro_user = current_user.get("plan") == "pro"
        used_count = int(current_user.get("free_uses", 0))
        has_unlimited = is_pro_user or bool(custom_api_key)

        if not has_unlimited and used_count >= FREE_TRIAL_LIMIT:
            st.warning(t["warn_limit_reached"].format(limit=FREE_TRIAL_LIMIT))
        elif not has_manual and not has_url:
            st.warning(t["warn_missing_input"])
        else:
            try:
                with st.spinner(t["spinner"]):
                    if has_manual:
                        source_id = extract_video_id(url_input) if has_url else "demo_or_manual"
                        transcript = manual_text.strip()
                    else:
                        source_id = extract_video_id(url_input)
                        transcript = get_transcript(source_id, raw_source=url_input)

                    if not transcript.strip():
                        raise ValueError(t["warn_empty_text"])

                    tone_slug, tone_desc = TONE_MAP[tone_key]
                    lang_slug, lang_name = LANG_MAP[lang_key]
                    effective_note = custom_note
                    if promo_offer.strip():
                        effective_note = (f"{custom_note}\n" if custom_note.strip() else "") + f"Aktuális ajánlat / akció / ár / esemény: {promo_offer.strip()}"
                    result = generate_social_content(
                        transcript,
                        tone_desc,
                        lang_name,
                        effective_note,
                        api_key=custom_api_key,
                        brand_profile=active_brand_profile,
                    )

                    if not has_unlimited:
                        increment_free_uses(current_user["email"], used_count)

                    stamp_full = datetime.now().strftime("%Y%m%d_%H%M%S")
                    stamp_short = datetime.now().strftime("%H:%M:%S")
                    safe_id = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in source_id)[:24] or "custom_text"
                    base_name = f"{safe_id}_{tone_slug}_{lang_slug}_{stamp_full}"

                    item_label = _build_smart_label(source_id, tone_slug, lang_slug, stamp_short, result, manual_text=transcript)
                    md_name = f"{base_name}.md"
                    json_name = f"{base_name}.json"
                    md_text = build_markdown(source_id, tone_slug, lang_slug, result)
                    json_text = json.dumps(result.model_dump(), ensure_ascii=False, indent=2)

                    try:
                        save_generation(
                            email=current_user["email"],
                            label=item_label,
                            md_name=md_name,
                            json_name=json_name,
                            markdown_text=md_text,
                            json_text=json_text,
                        )
                    except Exception as save_err:
                        st.toast(f"Mentési figyelmeztetés: {save_err}")

                    new_item = {
                        "label": item_label,
                        "markdown": md_text,
                        "json": json_text,
                        "md_name": md_name,
                        "json_name": json_name,
                        "result": result,
                    }
                    st.session_state.history.insert(0, new_item)
                    st.session_state.history = st.session_state.history[:HISTORY_LIMIT]
                    st.session_state.history_loaded_for = current_user["email"]
                    st.session_state.active_item = new_item
                    st.session_state.show_advanced = False
                    st.rerun()

            except ValueError as ve:
                st.warning(str(ve))
            except Exception as exc:
                err_msg = str(exc)
                if "blocking requests from your IP" in err_msg or "cloud provider" in err_msg or "Could not retrieve a transcript" in err_msg:
                    st.session_state.show_advanced = True
                    st.warning(t["warn_yt_block"])
                else:
                    st.error(t["err_general"].format(err=err_msg))

active = st.session_state.active_item
if active:
    res = active["result"]
    st.markdown("")
    with st.container(border=True):
        st.markdown(f"### {t['step2_title']}")
        st.success(f"{t['active_pack']}: **{active['label']}**")

        dl1, dl2 = st.columns(2)
        with dl1:
            st.download_button(
                label=t["dl_md"],
                data=active["markdown"],
                file_name=active["md_name"],
                mime="text/markdown",
                use_container_width=True,
            )
        with dl2:
            st.download_button(
                label=t["dl_json"],
                data=active["json"],
                file_name=active["json_name"],
                mime="application/json",
                use_container_width=True,
            )

        st.markdown("")
        tab_all, tab_tiktok, tab_shorts, tab_fb, tab_linkedin, tab_prompts, tab_weekly, tab_x, tab_news = st.tabs([
            t["tab_all"],
            t["tab_tiktok"],
            t["tab_shorts"],
            t["tab_fb"],
            t["tab_linkedin"],
            t["tab_prompts"],
            "📅 Heti Naptár (5 nap)",
            t["tab_x"],
            t["tab_news"],
        ])

        with tab_all:
            st.caption(t["copy_hint"])
            st.code(active["markdown"], language="markdown", wrap_lines=True)

        with tab_tiktok:
            st.markdown(f"#### {t['h_ab_hooks']}")
            hooks_text = "\n\n".join(f"{i + 1}. {h}" for i, h in enumerate(res.ab_hooks))
            st.code(hooks_text, language="text", wrap_lines=True)
            st.markdown(f"#### {t['h_hook']}")
            st.code(res.short_video_hook, language="text", wrap_lines=True)
            st.markdown(f"#### {t['h_script']}")
            st.code(res.short_video_script, language="text", wrap_lines=True)
            st.markdown(f"#### {t['h_cues']}")
            cues_text = "\n".join(f"• {cue}" for cue in res.visual_cues)
            st.code(cues_text, language="text", wrap_lines=True)

        with tab_shorts:
            st.markdown(f"#### {t['h_shorts']}")
            st.code(res.youtube_shorts_pack, language="text", wrap_lines=True)

        with tab_fb:
            st.markdown(f"#### {t['h_fb']}")
            st.caption(t["char_count"].format(chars=len(res.facebook_post), lines=len(res.facebook_post.splitlines())))
            st.code(res.facebook_post, language="text", wrap_lines=True)

        with tab_linkedin:
            st.markdown(f"#### {t['h_li']}")
            st.caption(t["char_count"].format(chars=len(res.linkedin_post), lines=len(res.linkedin_post.splitlines())))
            st.code(res.linkedin_post, language="text", wrap_lines=True)

        with tab_prompts:
            st.markdown(f"#### {t['h_prompts']}")
            prompts_text = "\n\n".join(f"{i + 1}. {p}" for i, p in enumerate(res.ai_video_prompts))
            st.code(prompts_text, language="text", wrap_lines=True)

        with tab_x:
            st.markdown(f"#### {t['h_x']}")
            thread_text = "\n\n".join(f"{i + 1}. {item}" for i, item in enumerate(res.x_thread))
            st.code(thread_text, language="text", wrap_lines=True)

        with tab_news:
            st.markdown(f"#### {t['h_news']}")
            st.code(res.newsletter_draft, language="text", wrap_lines=True)
