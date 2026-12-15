import json
from datetime import datetime
import streamlit as st
from dotenv import load_dotenv
from app import (
    TONE_MAP,
    LANG_MAP,
    SocialOutputs,
    extract_video_id,
    get_transcript,
    generate_social_content,
)

load_dotenv()

PRESET_MAP = {
    "egyedi": ("Egyedi / nincs előbeállítás", ""),
    "tech_builder": ("Tech / mérnöki tartalomkészítők", "Gyakorlatias, műszaki szemléletű, konkrét tanulságokkal mérnököknek és építőknek."),
    "shorts_creator": ("Rövid videós / YouTube Shorts csatorna", "Maximális megtartás, azonnali hook, feszes tempó, vágásra kész fókusz."),
    "founder_b2b": ("Alapítók / B2B LinkedIn közönség", "Üzleti érték, tanulságok, tiszta struktúra és döntéshozóknak szóló hangvétel."),
    "podcast_clip": ("Podcast / interjú kivonat", "Beszélgetős, emberközeli, kiemelve a legütősebb gondolatokat és idézeteket."),
}

SAMPLE_TRANSCRIPT = (
    "Sokan hiszik, hogy a legolcsóbb külföldi csodagép azonnal kiváltja a bevált eszközt, "
    "pedig a gyakorlatban hamar kiderülnek a kompromisszumok: a gagyi anyagminőség, a pontatlan "
    "ígéretek vagy a gyenge teljesítmény. Ugyanakkor ha okosan nézzük meg, mit kapunk a pénzünkért, "
    "és hol van a valós értékhatár, akkor tisztán látjuk, mikor érdemes spórolni, és mikor éri meg "
    "a minőségre és megbízhatóságra tenni. A legfontosabb tanulság mindig az, hogy ne a hangzatos "
    "marketingre dőljünk be, hanem a tényleges használati értékre és a rejtett buktatókra."
)


def build_markdown(source_id: str, tone_slug: str, lang_slug: str, result: SocialOutputs) -> str:
    cues_md = "\n".join(f"- {cue}" for cue in result.visual_cues)
    thread_md = "\n".join(f"{i + 1}. {item}" for i, item in enumerate(result.x_thread))
    return (
        f"# ReelCraft kimenet – `{source_id}` ({tone_slug}, {lang_slug})\n\n"
        f"## TikTok / Reels Hook\n{result.short_video_hook}\n\n"
        f"## TikTok / Reels Szkript\n{result.short_video_script}\n\n"
        f"## Vágási / vizuális tippek\n{cues_md}\n\n"
        f"## Rövid videós cím és leírás\n{result.youtube_shorts_pack}\n\n"
        f"## LinkedIn Poszt\n{result.linkedin_post}\n\n"
        f"## X Thread\n{thread_md}\n\n"
        f"## Hírlevél-vázlat\n{result.newsletter_draft}\n"
    )


st.set_page_config(page_title="ReelCraft – Creator Pack", page_icon="🎬", layout="wide")

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1120px;
        }
        .rc-hero {
            background: linear-gradient(135deg, rgba(99, 102, 241, 0.12), rgba(16, 185, 129, 0.08));
            border: 1px solid rgba(148, 163, 184, 0.25);
            border-radius: 16px;
            padding: 1.5rem 1.75rem;
            margin-bottom: 1.25rem;
        }
        .rc-badge {
            display: inline-block;
            font-size: 0.78rem;
            font-weight: 600;
            letter-spacing: 0.03em;
            padding: 0.25rem 0.65rem;
            border-radius: 999px;
            background: rgba(99, 102, 241, 0.16);
            border: 1px solid rgba(99, 102, 241, 0.35);
            margin-bottom: 0.65rem;
        }
        .rc-title {
            font-size: 2rem;
            font-weight: 750;
            line-height: 1.2;
            margin: 0 0 0.4rem 0;
        }
        .rc-subtitle {
            font-size: 1rem;
            opacity: 0.85;
            margin: 0 0 1rem 0;
        }
        .rc-pills {
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
        }
        .rc-pill {
            font-size: 0.82rem;
            padding: 0.3rem 0.7rem;
            border-radius: 10px;
            background: rgba(15, 23, 42, 0.05);
            border: 1px solid rgba(148, 163, 184, 0.28);
        }
        .rc-section-card {
            border: 1px solid rgba(148, 163, 184, 0.24);
            border-radius: 14px;
            padding: 1.15rem 1.3rem;
            margin-bottom: 1.1rem;
            background: rgba(255, 255, 255, 0.02);
        }
        div.stButton > button[kind="primary"] {
            border-radius: 10px;
            padding: 0.65rem 1.35rem;
            font-weight: 650;
            box-shadow: 0 8px 20px rgba(99, 102, 241, 0.22);
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="rc-hero">
        <div class="rc-badge">REELCRAFT • CREATOR PACK STUDIO</div>
        <h1 class="rc-title">🎬 AI tartalom-újrageneráló alkotóknak</h1>
        <p class="rc-subtitle">
            Alakíts át egyetlen videóleiratot, cikket vagy jegyzetet rövid videós szkriptekké,
            Shorts csomaggá, LinkedIn-poszttá, X-szállá és hírlevél-vázlattá.
        </p>
        <div class="rc-pills">
            <span class="rc-pill">✨ 6 csatorna-kimenet</span>
            <span class="rc-pill">🎯 Célközönség sablonok</span>
            <span class="rc-pill">🔑 BYOK támogatás</span>
            <span class="rc-pill">📥 .MD & .JSON export</span>
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

if "history" not in st.session_state:
    st.session_state.history = []
if "active_item" not in st.session_state:
    st.session_state.active_item = None
if "show_advanced" not in st.session_state:
    st.session_state.show_advanced = False
if "manual_text_value" not in st.session_state:
    st.session_state.manual_text_value = ""

with st.container(border=True):
    st.markdown("### 1. Forrás és stílus beállítása")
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
        st.markdown(
            "**BYOK (Bring Your Own Key) – 3 gyors lépés:**\n"
            "1. Nyisd meg a **Google AI Studio** felületét a Google-fiókoddal.\n"
            "2. Kattints a **Get API key** menüpontra, és hozz létre egy új kulcsot.\n"
            "3. Illeszd be az alábbi mezőbe (így a saját kvótádat használod, extra közvetítői díj nélkül)."
        )
        if st.button("🧪 Mintaforrás betöltése a kézi szövegmezőbe"):
            st.session_state.manual_text_value = SAMPLE_TRANSCRIPT
            st.rerun()

        manual_text = st.text_area(
            "Kézi leirat vagy forrásszöveg (YouTube-blokk vagy hiányzó felirat esetén ezt használja)",
            value=st.session_state.manual_text_value,
            height=150,
            placeholder="Másold be ide a YouTube videó leiratát, cikkét vagy jegyzeteit...",
        )
        st.session_state.manual_text_value = manual_text

        custom_api_key = st.text_input(
            "Saját Gemini API kulcs (BYOK)",
            type="password",
        )

    st.markdown("")
    run_clicked = st.button("🚀 Creator Pack generálása", type="primary")

if run_clicked:
    has_manual = bool(manual_text.strip())
    has_url = bool(url_input.strip())
    if not has_manual and not has_url:
        st.warning("Add meg a YouTube-videó URL-jét, vagy illessz be kézi forrásszöveget.")
    else:
        try:
            with st.spinner("Forrás elemzése és teljes Creator Pack felépítése..."):
                if has_manual:
                    source_id = extract_video_id(url_input) if has_url else "demo_or_manual"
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

                stamp_full = datetime.now().strftime("%Y%m%d_%H%M%S")
                stamp_short = datetime.now().strftime("%H:%M:%S")
                safe_id = "".join(ch if ch.isalnum() or ch in ("_", "-") else "_" for ch in source_id)[:24] or "custom_text"
                base_name = f"{safe_id}_{tone_slug}_{lang_slug}_{stamp_full}"

                md_text = build_markdown(source_id, tone_slug, lang_slug, result)
                json_text = json.dumps(result.model_dump(), ensure_ascii=False, indent=2)

                new_item = {
                    "label": f"{source_id} ({tone_slug}, {lang_slug}) – {stamp_short}",
                    "markdown": md_text,
                    "json": json_text,
                    "md_name": f"{base_name}.md",
                    "json_name": f"{base_name}.json",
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
                    "Nyisd meg a lent kinyílt **Haladó beállítások** részt, kattints a **Mintaforrás betöltése** gombra vagy másold be a saját szövegedet, és indítsd újra a generálást!"
                )
            else:
                st.error(
                    f"Nem sikerült feldolgozni a kérést ({err_msg}). "
                    "Próbáld meg kézi forrásszöveggel a Haladó beállításoknál, vagy ellenőrizd a Gemini API-kulcsot."
                )

st.sidebar.markdown("### 🗂️ Munkamenet előzményei")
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
st.sidebar.markdown("### 🔑 API & Csomag mód")
if custom_api_key.strip():
    st.sidebar.success("BYOK mód aktív (Saját API kulcs)")
else:
    st.sidebar.caption("Alapértelmezett kulcs aktív. Saját kulcsot a Haladó beállításoknál adhatsz meg.")

active = st.session_state.active_item
if active:
    res = active["result"]
    st.markdown("")
    with st.container(border=True):
        st.markdown("### 2. Elkészült Creator Pack")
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

        st.markdown("")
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
            st.markdown("#### Hook (első 3 másodperc)")
            st.code(res.short_video_hook, language="text")
            st.markdown("#### Szkript (30–45 mp)")
            st.code(res.short_video_script, language="text")
            st.markdown("#### Vágási / vizuális tippek")
            cues_text = "\n".join(f"• {cue}" for cue in res.visual_cues)
            st.code(cues_text, language="text")

        with tab_shorts:
            st.markdown("#### Shorts címötletek és leírás")
            st.code(res.youtube_shorts_pack, language="text")

        with tab_linkedin:
            st.markdown("#### LinkedIn Poszt")
            st.code(res.linkedin_post, language="text")

        with tab_x:
            st.markdown("#### X / Twitter Szál")
            thread_text = "\n\n".join(f"{i + 1}. {item}" for i, item in enumerate(res.x_thread))
            st.code(thread_text, language="text")

        with tab_news:
            st.markdown("#### Hírlevél-vázlat")
            st.code(res.newsletter_draft, language="text")