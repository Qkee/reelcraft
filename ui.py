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


st.set_page_config(page_title="ReelCraft – Creator Pack Studio", page_icon="🎬", layout="wide")

st.markdown(
    """
    <style>
        .block-container {
            padding-top: 1.6rem;
            padding-bottom: 3.5rem;
            max-width: 1160px;
        }
        .rc-hero {
            position: relative;
            background: radial-gradient(circle at top left, rgba(124, 58, 237, 0.34), rgba(15, 23, 42, 0.94) 55%),
                        linear-gradient(125deg, #0f172a 0%, #1e1b4b 55%, #0f172a 100%);
            border: 1px solid rgba(167, 139, 250, 0.38);
            border-radius: 20px;
            padding: 2rem 2.1rem;
            margin-bottom: 1.4rem;
            color: #f8fafc;
            box-shadow: 0 20px 45px rgba(15, 23, 42, 0.22);
        }
        .rc-kicker {
            display: inline-flex;
            align-items: center;
            gap: 0.4rem;
            font-size: 0.76rem;
            font-weight: 700;
            letter-spacing: 0.08em;
            text-transform: uppercase;
            color: #c4b5fd;
            background: rgba(139, 92, 246, 0.22);
            border: 1px solid rgba(167, 139, 250, 0.45);
            padding: 0.3rem 0.75rem;
            border-radius: 999px;
            margin-bottom: 0.85rem;
        }
        .rc-hero-title {
            font-size: 2.25rem;
            font-weight: 800;
            letter-spacing: -0.02em;
            line-height: 1.15;
            margin: 0 0 0.55rem 0;
            color: #ffffff;
        }
        .rc-hero-sub {
            font-size: 1.03rem;
            line-height: 1.55;
            color: #cbd5e1;
            margin: 0 0 1.2rem 0;
            max-width: 820px;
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
            background: rgba(255, 255, 255, 0.06);
            border: 1px solid rgba(255, 255, 255, 0.14);
            border-radius: 13px;
            padding: 0.7rem 0.9rem;
        }
        .rc-metric-val {
            font-size: 1.05rem;
            font-weight: 750;
            color: #f8fafc;
        }
        .rc-metric-lbl {
            font-size: 0.78rem;
            color: #94a3b8;
            margin-top: 0.1rem;
        }
        div[data-testid="stVerticalBlockBorderWrapper"] {
            border-radius: 18px !important;
            border-color: rgba(124, 58, 237, 0.22) !important;
            box-shadow: 0 10px 28px rgba(15, 23, 42, 0.06) !important;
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
        button[data-baseweb="tab"] {
            font-weight: 650 !important;
            border-radius: 10px 10px 0 0 !important;
            padding: 0.6rem 1rem !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown(
    """
    <div class="rc-hero">
        <div class="rc-kicker">⚡ REELCRAFT CREATOR PACK STUDIO</div>
        <h1 class="rc-hero-title">🎬 Egy videóból komplett tartalomcsomag – percek alatt</h1>
        <p class="rc-hero-sub">
            Alakíts át YouTube-leiratot, cikket vagy nyers jegyzetet rövid videós szkriptekké,
            vágási tippekké, Shorts cím- és leíráscsomaggá, LinkedIn-poszttá, X-szállá és hírlevél-vázlattá.
        </p>
        <div class="rc-metric-row">
            <div class="rc-metric-box">
                <div class="rc-metric-val">6 formátum</div>
                <div class="rc-metric-lbl">Hook, Szkript, Shorts, LinkedIn, X, Hírlevél</div>
            </div>
            <div class="rc-metric-box">
                <div class="rc-metric-val">8 sablon</div>
                <div class="rc-metric-lbl">Tech, Shorts, B2B, Podcast, Tutorial, Launch</div>
            </div>
            <div class="rc-metric-box">
                <div class="rc-metric-val">5 nyelv</div>
                <div class="rc-metric-lbl">Magyar, Angol, Német, Spanyol, Francia</div>
            </div>
            <div class="rc-metric-box">
                <div class="rc-metric-val">BYOK + Export</div>
                <div class="rc-metric-lbl">Saját kulcs támogatás, .MD és .JSON</div>
            </div>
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
    st.markdown("### 🎛️ 1. Forrás, nyelv és célközönség beállítása")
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
            "Célközönség / tartalomsablon",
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
        st.markdown("### 📦 2. Elkészült Creator Pack")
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