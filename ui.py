import json
from datetime import datetime
import streamlit as st
from dotenv import load_dotenv
from app import (
    TONE_MAP,
    LANG_MAP,
    extract_video_id,
    get_transcript,
    generate_social_content,
    save_outputs,
)

load_dotenv()

PRESET_MAP = {
    "egyedi": ("Egyedi / nincs előbeállítás", ""),
    "tech_builder": ("Tech / mérnöki tartalomkészítők", "Gyakorlatias, műszaki szemléletű, konkrét tanulságokkal mérnököknek és építőknek."),
    "shorts_creator": ("Rövid videós / YouTube Shorts csatorna", "Maximális megtartás, azonnali hook, feszes tempó, vágásra kész fókusz."),
    "founder_b2b": ("Alapítók / B2B LinkedIn közönség", "Üzleti érték, tanulságok, tiszta struktúra és döntéshozóknak szóló hangvétel."),
    "podcast_clip": ("Podcast / interjú kivonat", "Beszélgetős, emberközeli, kiemelve a legütősebb gondolatokat és idézeteket."),
}

st.set_page_config(page_title="ReelCraft – Creator Pack", page_icon="🎬", layout="wide")
st.title("🎬 ReelCraft – AI tartalom-újrageneráló")
st.caption("Egyetlen videóból vagy szövegből kész TikTok/Reels szkript, Shorts leírás, LinkedIn-poszt, X-szál és hírlevél.")

if "history" not in st.session_state:
    st.session_state.history = []
if "active_item" not in st.session_state:
    st.session_state.active_item = None
if "show_advanced" not in st.session_state:
    st.session_state.show_advanced = False

url_input = st.text_input(
    "YouTube videó URL vagy ID",
    placeholder="https://www.youtube.com/watch?v=...",
)

col1, col2, col3 = st.columns(3)
with col1:
    tone_key = st.selectbox(
        "Hangnem",
        options=list(TONE_MAP.keys()),
        index=2,
        format_func=lambda k: f"{TONE_MAP[k][0].capitalize()} – {TONE_MAP[k][1]}",
    )
with col2:
    lang_key = st.selectbox(
        "Kimeneti nyelv",
        options=list(LANG_MAP.keys()),
        index=0,
        format_func=lambda k: f"{LANG_MAP[k][1].capitalize()} ({LANG_MAP[k][0]})",
    )
with col3:
    preset_key = st.selectbox(
        "Célközönség sablon",
        options=list(PRESET_MAP.keys()),
        index=0,
        format_func=lambda k: PRESET_MAP[k][0],
    )

custom_note = st.text_input(
    "Célközönség / extra instrukció (szerkeszthető)",
    value=PRESET_MAP[preset_key][1],
    placeholder="Pl.: gyakorlatias, mérnöki szemmel, vagy kezdő tartalomkészítőknek",
)

with st.expander("⚙️ Haladó beállítások (kézi szöveg / saját Gemini API kulcs – BYOK)", expanded=st.session_state.show_advanced):
    st.caption(
        "BYOK (Bring Your Own Key): megadhatod a saját Google Gemini API-kulcsodat (a Google AI Studio-ban hozható létre). "
        "Ha üresen hagyod, az alkalmazás az alapértelmezett kulcsot használja."
    )
    manual_text = st.text_area(
        "Kézi leirat vagy forrásszöveg (YouTube-blokk vagy hiányzó felirat esetén ezt használja)",
        height=150,
        placeholder="Másold be ide a YouTube videó leiratát, cikkét vagy jegyzeteit...",
    )
    custom_api_key = st.text_input(
        "Saját Gemini API kulcs (BYOK)",
        type="password",
    )

if st.button("🚀 Creator Pack generálása", type="primary"):
    has_manual = bool(manual_text.strip())
    has_url = bool(url_input.strip())
    if not has_manual and not has_url:
        st.warning("Add meg a YouTube-videó URL-jét, vagy illessz be kézi forrásszöveget.")
    else:
        try:
            with st.spinner("Forrás elemzése és teljes Creator Pack felépítése..."):
                if has_manual:
                    source_id = extract_video_id(url_input) if has_url else "manual_input"
                    transcript = manual_text.strip()
                else:
                    source_id = extract_video_id(url_input)
                    transcript = get_transcript(source_id)

                if not transcript.strip():
                    raise ValueError("A forrásszöveg üres.")

                tone_slug, tone_desc = TONE_MAP[tone_key]
                lang_slug, lang_name = LANG_MAP[lang_key]
                result = generate_social_content(
                    transcript,
                    tone_desc,
                    lang_name,
                    custom_note,
                    api_key=custom_api_key,
                )
                json_path, md_path = save_outputs(source_id, tone_slug, lang_slug, result)
                md_text = md_path.read_text(encoding="utf-8")
                json_text = json.dumps(result.model_dump(), ensure_ascii=False, indent=2)

                stamp_short = datetime.now().strftime("%H:%M:%S")
                new_item = {
                    "label": f"{source_id} ({tone_slug}, {lang_slug}) – {stamp_short}",
                    "markdown": md_text,
                    "json": json_text,
                    "md_name": md_path.name,
                    "json_name": json_path.name,
                    "result": result,
                }
                st.session_state.history.insert(0, new_item)
                st.session_state.active_item = new_item
                st.session_state.show_advanced = False
                st.rerun()

        except ValueError as ve:
            st.warning(f"Bemeneti hiba: {ve}")
        except Exception as exc:
            err_msg = str(exc)
            if "blocking requests from your IP" in err_msg or "cloud provider" in err_msg or "Could not retrieve a transcript" in err_msg:
                st.session_state.show_advanced = True
                st.warning(
                    "A felhős szerverről most nem sikerült automatikusan lekérni a YouTube-feliratot (a YouTube gyakran korlátozza a felhős IP-kéréseket). "
                    "Nyisd meg a lent kinyílt **Haladó beállítások** részt, másold be a videó leiratát vagy saját szövegét, és indítsd újra a generálást!"
                )
            else:
                st.error(
                    f"Nem sikerült feldolgozni a kérést ({err_msg}). "
                    "Próbáld meg kézi forrásszöveggel a Haladó beállításoknál, vagy ellenőrizd a Gemini API-kulcsot."
                )

st.sidebar.header("🗂️ Munkamenet előzményei")
if st.session_state.history:
    labels = [item["label"] for item in st.session_state.history]
    selected_idx = st.sidebar.selectbox(
        "Korábbi generálás betöltése",
        options=range(len(labels)),
        format_func=lambda idx: labels[idx],
    )
    if st.sidebar.button("Kiválasztott betöltése", use_container_width=True):
        st.session_state.active_item = st.session_state.history[selected_idx]
        st.rerun()
else:
    st.sidebar.info("A jelenlegi munkamenetben még nem történt generálás.")

st.sidebar.divider()
st.sidebar.subheader("🔑 API & Csomag mód")
if custom_api_key.strip():
    st.sidebar.success("BYOK mód aktív (Saját API kulcs)")
else:
    st.sidebar.caption("Alapértelmezett kulcs aktív. Saját kulcsot a Haladó beállításoknál adhatsz meg.")

active = st.session_state.active_item
if active:
    res = active["result"]
    st.divider()
    st.success(f"Aktív csomag: **{active['label']}**")

    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button(
            label="⬇️ Teljes csomag letöltése (.md)",
            data=active["markdown"],
            file_name=active["md_name"],
            mime="text/markdown",
            use_container_width=True,
        )
    with dl2:
        st.download_button(
            label="⬇️ Strukturált adat letöltése (.json)",
            data=active["json"],
            file_name=active["json_name"],
            mime="application/json",
            use_container_width=True,
        )

    tab_all, tab_tiktok, tab_shorts, tab_linkedin, tab_x, tab_news = st.tabs([
        "📦 Teljes csomag egyben",
        "🎵 TikTok / Reels",
        "▶️ YouTube Shorts",
        "💼 LinkedIn",
        "🧵 X Thread",
        "📧 Hírlevél",
    ])

    with tab_all:
        st.caption("Kattints a jobb felső sarokban lévő másolás ikonra, és illeszd be Notionbe vagy Google Docsba.")
        st.code(active["markdown"], language="markdown")

    with tab_tiktok:
        st.subheader("Hook (első 3 másodperc)")
        st.code(res.short_video_hook, language="text")
        st.subheader("Szkript (30–45 mp)")
        st.code(res.short_video_script, language="text")
        st.subheader("Vágási / vizuális tippek")
        cues_text = "\n".join(f"• {cue}" for cue in res.visual_cues)
        st.code(cues_text, language="text")

    with tab_shorts:
        st.subheader("Shorts címötletek és leírás")
        st.code(res.youtube_shorts_pack, language="text")

    with tab_linkedin:
        st.subheader("LinkedIn Poszt")
        st.code(res.linkedin_post, language="text")

    with tab_x:
        st.subheader("X / Twitter Szál")
        thread_text = "\n\n".join(f"{i + 1}. {item}" for i, item in enumerate(res.x_thread))
        st.code(thread_text, language="text")

    with tab_news:
        st.subheader("Hírlevél-vázlat")
        st.code(res.newsletter_draft, language="text")