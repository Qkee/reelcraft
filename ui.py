import json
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

st.set_page_config(page_title="ReelCraft", page_icon="🎬", layout="wide")
st.title("🎬 ReelCraft – AI tartalom-újrageneráló")
st.caption("YouTube-videó leiratából vagy saját szövegből rövid videós szkriptek, LinkedIn-poszt és X-szál.")

st.sidebar.header("🗂️ Korábbi generálások")
out_dir = Path("outputs")
saved_mds = sorted(out_dir.glob("*.md"), key=lambda p: p.stat().st_mtime, reverse=True) if out_dir.exists() else []
if saved_mds:
    selected_md = st.sidebar.selectbox(
        "Válassz egy mentett fájlt",
        options=saved_mds,
        format_func=lambda p: p.name,
    )
    if selected_md:
        with st.sidebar.expander("Előnézet megnyitása", expanded=False):
            st.markdown(selected_md.read_text(encoding="utf-8"))
else:
    st.sidebar.info("Még nincs mentett fájl az outputs/ mappában.")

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

custom_note = st.text_input(
    "Opcionális célközönség vagy extra instrukció",
    placeholder="Pl.: gyakorlatias, mérnöki szemmel, vagy kezdő tartalomkészítőknek",
)

with st.expander("⚙️ Haladó beállítások (kézi szöveg / saját Gemini API kulcs)", expanded=False):
    manual_text = st.text_area(
        "Kézi leirat vagy forrásszöveg (ha nincs YouTube felirat, ezt használja)",
        height=140,
        placeholder="Másold be ide a videó átiratát vagy jegyzeteit...",
    )
    custom_api_key = st.text_input(
        "Saját Gemini API kulcs (opcionális – ha üres, a .env fájlt használja)",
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

            st.success(f"Kész! Mentve a lemezre: `{md_path}` és `{json_path}`")

            dl1, dl2 = st.columns(2)
            with dl1:
                st.download_button(
                    label="⬇️ Markdown letöltése (.md)",
                    data=md_path.read_text(encoding="utf-8"),
                    file_name=md_path.name,
                    mime="text/markdown",
                )
            with dl2:
                st.download_button(
                    label="⬇️ JSON letöltése (.json)",
                    data=json.dumps(result.model_dump(), ensure_ascii=False, indent=2),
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

            st.subheader("LinkedIn Poszt")
            st.code(result.linkedin_post, language="text")

            st.subheader("X Thread")
            thread_text = "\n\n".join(f"{i + 1}. {item}" for i, item in enumerate(result.x_thread))
            st.code(thread_text, language="text")

        except ValueError as ve:
            st.warning(f"Bemeneti hiba: {ve}")
        except Exception as exc:
            st.error(
                f"Nem sikerült feldolgozni a kérést ({exc}). "
                "Ellenőrizd a videó feliratát (vagy adj meg kézi szöveget), és ellenőrizd a Gemini API-kulcsot."
            )