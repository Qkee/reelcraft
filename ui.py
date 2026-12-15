import json
from datetime import datetime
from pathlib import Path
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

st.set_page_config(page_title="ReelCraft", page_icon="🎬", layout="wide")
st.title("🎬 ReelCraft – AI tartalom-újrageneráló")
st.caption("YouTube-videó leiratából vagy saját szövegből rövid videós szkriptek, LinkedIn-poszt, X-szál és hírlevél.")

if "history" not in st.session_state:
    st.session_state.history = []

st.sidebar.header("🗂️ Munkamenet előzményei")
if st.session_state.history:
    labels = [item["label"] for item in st.session_state.history]
    selected_idx = st.sidebar.selectbox(
        "Válassz egy mostani generálást",
        options=range(len(labels)),
        format_func=lambda idx: labels[idx],
    )
    chosen = st.session_state.history[selected_idx]
    with st.sidebar.expander("Előnézet megnyitása", expanded=False):
        st.markdown(chosen["markdown"])
else:
    st.sidebar.info("A jelenlegi munkamenetben még nem történt generálás.")

url_input = st.text_input(
    "YouTube videó URL vagy ID",
    placeholder="https://www.youtube.com/watch?v=...",
)

col1, col2 = st.columns(2)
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

preset_key = st.selectbox(
    "Célközönség / sablon előbeállítás",
    options=list(PRESET_MAP.keys()),
    index=0,
    format_func=lambda k: PRESET_MAP[k][0],
)

custom_note = st.text_input(
    "Opcionális célközönség vagy extra instrukció",
    value=PRESET_MAP[preset_key][1],
    placeholder="Pl.: gyakorlatias, mérnöki szemmel, vagy kezdő tartalomkészítőknek",
)

with st.expander("⚙️ Haladó beállítások (kézi szöveg / saját Gemini API kulcs)", expanded=False):
    manual_text = st.text_area(
        "Kézi leirat vagy forrásszöveg (ha nincs YouTube felirat, ezt használja)",
        height=140,
        placeholder="Másold be ide a videó átiratát vagy jegyzeteit...",
    )
    custom_api_key = st.text_input(
        "Saját Gemini API kulcs (opcionális – ha üres, a környezeti / .env kulcsot használja)",
        type="password",
    )

if st.button("Generálás indítása", type="primary"):
    has_manual = bool(manual_text.strip())
    has_url = bool(url_input.strip())
    if not has_manual and not has_url:
        st.warning("Add meg a YouTube-videó URL-jét, vagy illessz be kézi forrásszöveget.")
    else:
        try:
            with st.spinner("Forrás feldolgozása és tartalom generálása..."):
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
                st.session_state.history.insert(
                    0,
                    {
                        "label": f"{source_id} ({tone_slug}, {lang_slug}) – {stamp_short}",
                        "markdown": md_text,
                        "json": json_text,
                        "md_name": md_path.name,
                        "json_name": json_path.name,
                        "result": result,
                    },
                )

            st.success("Kész! A tartalomcsomag legenerálva és letölthető.")

            dl1, dl2 = st.columns(2)
            with dl1:
                st.download_button(
                    label="⬇️ Markdown letöltése (.md)",
                    data=md_text,
                    file_name=md_path.name,
                    mime="text/markdown",
                )
            with dl2:
                st.download_button(
                    label="⬇️ JSON letöltése (.json)",
                    data=json_text,
                    file_name=json_path.name,
                    mime="application/json",
                )

            st.divider()
            st.subheader("TikTok / Reels Hook")
            st.code(result.short_video_hook, language="text")

            st.subheader("TikTok / Reels Szkript")
            st.code(result.short_video_script, language="text")

            st.subheader("Vágási / vizuális tippek")
            cues_text = "\n".join(f"• {cue}" for cue in result.visual_cues)
            st.code(cues_text, language="text")

            st.subheader("Rövid videós cím és leírás")
            st.code(result.youtube_shorts_pack, language="text")

            st.subheader("LinkedIn Poszt")
            st.code(result.linkedin_post, language="text")

            st.subheader("X Thread")
            thread_text = "\n\n".join(f"{i + 1}. {item}" for i, item in enumerate(result.x_thread))
            st.code(thread_text, language="text")

            st.subheader("Hírlevél-vázlat")
            st.code(result.newsletter_draft, language="text")

        except ValueError as ve:
            st.warning(f"Bemeneti hiba: {ve}")
        except Exception as exc:
            st.error(
                f"Nem sikerült feldolgozni a kérést ({exc}). "
                "Ellenőrizd a videó feliratát (vagy adj meg kézi szöveget), és ellenőrizd a Gemini API-kulcsot."
            )