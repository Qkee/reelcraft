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
        "hero_sub": "Alakíts át YouTube-leiratot, cikket vagy nyers jegyzetet rövid videós szkriptekké, vágási tippekké, Shorts cím- és leíráscsomaggá, LinkedIn-poszttá, X-szállá és hírlevél-vázlattá.",
        "m1_val": "6 formátum",
        "m1_lbl": "Hook, Szkript, Shorts, LinkedIn, X, Hírlevél",
        "m2_val": "8 sablon",
        "m2_lbl": "Tech, Shorts, B2B, Podcast, Tutorial, Launch",
        "m3_val": "Több nyelv",
        "m3_lbl": "Felületi és kimeneti nyelvi támogatás",
        "m4_val": "BYOK + Export",
        "m4_lbl": "Saját kulcs támogatás, .MD és .JSON",
        "ui_lang_label": "🌐 Language / Felület nyelve",
        "step1_title": "🎛️ 1. Forrás, nyelv és célközönség beállítása",
        "url_label": "YouTube videó URL vagy ID",
        "url_placeholder": "https://www.youtube.com/watch?v=...",
        "tone_label": "Hangnem",
        "out_lang_label": "Kimeneti nyelv",
        "preset_label": "Célközönség / tartalomsablon",
        "note_label": "Célközönség / extra instrukció (szerkeszthető)",
        "note_placeholder": "Pl.: gyakorlatias, mérnöki szemmel, vagy kezdő tartalomkészítőknek",
        "adv_title": "⚙️ Haladó beállítások (kézi szöveg / saját Gemini API kulcs – BYOK)",
        "byok_guide": "**BYOK (Bring Your Own Key) – 3 gyors lépés:**\n1. Nyisd meg a **Google AI Studio** felületét a Google-fiókoddal.\n2. Kattints a **Get API key** menüpontra, és hozz létre egy új kulcsot.\n3. Illeszd be az alábbi mezőbe (így a saját kvótádat használod, extra közvetítői díj nélkül).",
        "sample_btn": "🧪 Mintaforrás betöltése a kézi szövegmezőbe",
        "manual_label": "Kézi leirat vagy forrásszöveg (YouTube-blokk vagy hiányzó felirat esetén ezt használja)",
        "manual_placeholder": "Másold be ide a YouTube videó leiratát, cikkét vagy jegyzeteit...",
        "api_key_label": "Saját Gemini API kulcs (BYOK)",
        "run_btn": "🚀 Creator Pack generálása",
        "spinner": "Forrás elemzése és teljes Creator Pack felépítése...",
        "warn_missing_input": "Add meg a YouTube-videó URL-jét, vagy illessz be kézi forrásszöveget.",
        "warn_empty_text": "A forrásszöveg üres.",
        "warn_yt_block": "A felhős szerverről most nem sikerült automatikusan lekérni a YouTube-feliratot (a YouTube gyakran korlátozza a felhős IP-kéréseket). Nyisd meg a lent kinyílt **Haladó beállítások** részt, kattints a **Mintaforrás betöltése** gombra vagy másold be a saját szövegedet, és indítsd újra a generálást!",
        "err_general": "Nem sikerült feldolgozni a kérést ({err}). Próbáld meg kézi forrásszöveggel a Haladó beállításoknál, vagy ellenőrizd a Gemini API-kulcsot.",
        "hist_title": "🗂️ Munkamenet előzményei",
        "hist_select": "Korábbi generálás betöltése",
        "hist_load_btn": "Kiválasztott betöltése",
        "hist_empty": "A jelenlegi munkamenetben még nem történt generálás.",
        "api_box_title": "🔑 API & Csomag mód",
        "byok_active": "BYOK mód aktív (Saját API kulcs)",
        "default_key_active": "Alapértelmezett kulcs aktív. Saját kulcsot a Haladó beállításoknál adhatsz meg.",
        "step2_title": "📦 2. Elkészült Creator Pack",
        "active_pack": "Aktív csomag",
        "dl_md": "⬇️ Teljes csomag letöltése (.md)",
        "dl_json": "⬇️ Strukturált adat letöltése (.json)",
        "copy_hint": "Kattints a jobb felső sarokban lévő másolás ikonra, és illeszd be Notionbe vagy Google Docsba.",
        "tab_all": "📦 Teljes csomag egyben",
        "tab_tiktok": "🎵 TikTok / Reels",
        "tab_shorts": "▶️ YouTube Shorts",
        "tab_linkedin": "💼 LinkedIn",
        "tab_x": "🧵 X Thread",
        "tab_news": "📧 Hírlevél",
        "h_hook": "Hook (első 3 másodperc)",
        "h_script": "Szkript (30–45 mp)",
        "h_cues": "Vágási / vizuális tippek",
        "h_shorts": "Shorts címötletek és leírás",
        "h_li": "LinkedIn Poszt",
        "h_x": "X / Twitter Szál",
        "h_news": "Hírlevél-vázlat",
    },
    "en": {
        "page_title": "ReelCraft – Creator Pack Studio",
        "kicker": "⚡ REELCRAFT CREATOR PACK STUDIO",
        "hero_title": "🎬 Turn one video into a full content pack – in minutes",
        "hero_sub": "Transform a YouTube transcript, article, or rough notes into short-form video scripts, editing cues, Shorts titles & descriptions, LinkedIn posts, X threads, and newsletter drafts.",
        "m1_val": "6 formats",
        "m1_lbl": "Hook, Script, Shorts, LinkedIn, X, Newsletter",
        "m2_val": "8 presets",
        "m2_lbl": "Tech, Shorts, B2B, Podcast, Tutorial, Launch",
        "m3_val": "Multi-lang",
        "m3_lbl": "UI language switcher + output languages",
        "m4_val": "BYOK + Export",
        "m4_lbl": "Bring your own key, .MD and .JSON export",
        "ui_lang_label": "🌐 Language / Interface language",
        "step1_title": "🎛️ 1. Source, language & audience setup",
        "url_label": "YouTube video URL or ID",
        "url_placeholder": "https://www.youtube.com/watch?v=...",
        "tone_label": "Tone",
        "out_lang_label": "Output language",
        "preset_label": "Audience / content preset",
        "note_label": "Target audience / custom instructions (editable)",
        "note_placeholder": "E.g.: practical engineering lens, or beginner creators",
        "adv_title": "⚙️ Advanced settings (manual text / own Gemini API key – BYOK)",
        "byok_guide": "**BYOK (Bring Your Own Key) – 3 quick steps:**\n1. Open **Google AI Studio** with your Google account.\n2. Click **Get API key** and create a new key.\n3. Paste it below to use your own quota with zero middleman markup.",
        "sample_btn": "🧪 Load sample source into manual text box",
        "manual_label": "Manual transcript or source text (used on YouTube blocks or missing captions)",
        "manual_placeholder": "Paste video transcript, article, or notes here...",
        "api_key_label": "Your Gemini API key (BYOK)",
        "run_btn": "🚀 Generate Creator Pack",
        "spinner": "Analyzing source and building your Creator Pack...",
        "warn_missing_input": "Provide a YouTube video URL/ID or paste manual source text.",
        "warn_empty_text": "Source text is empty.",
        "warn_yt_block": "Could not automatically fetch the YouTube transcript from the cloud server (YouTube often restricts cloud IP requests). Expand **Advanced settings** below, click **Load sample source** or paste your own text, and run again!",
        "err_general": "Could not process the request ({err}). Try pasting manual text under Advanced settings or verify your Gemini API key.",
        "hist_title": "🗂️ Session history",
        "hist_select": "Load previous generation",
        "hist_load_btn": "Load selected",
        "hist_empty": "No generations yet in this session.",
        "api_box_title": "🔑 API & Plan mode",
        "byok_active": "BYOK mode active (Custom API key)",
        "default_key_active": "Default key active. Enter your own key under Advanced settings.",
        "step2_title": "📦 2. Generated Creator Pack",
        "active_pack": "Active pack",
        "dl_md": "⬇️ Download full pack (.md)",
        "dl_json": "⬇️ Download structured data (.json)",
        "copy_hint": "Click the copy icon in the top-right corner and paste into Notion or Google Docs.",
        "tab_all": "📦 Full Pack",
        "tab_tiktok": "🎵 TikTok / Reels",
        "tab_shorts": "▶️ YouTube Shorts",
        "tab_linkedin": "💼 LinkedIn",
        "tab_x": "🧵 X Thread",
        "tab_news": "📧 Newsletter",
        "h_hook": "Hook (first 3 seconds)",
        "h_script": "Script (30–45s)",
        "h_cues": "Editing / visual cues",
        "h_shorts": "Shorts titles & description",
        "h_li": "LinkedIn Post",
        "h_x": "X / Twitter Thread",
        "h_news": "Newsletter draft",
    },
    "es": {
        "page_title": "ReelCraft – Creator Pack Studio",
        "kicker": "⚡ REELCRAFT CREATOR PACK STUDIO",
        "hero_title": "🎬 De un video a un pack de contenido completo – en minutos",
        "hero_sub": "Convierte transcripciones de YouTube, artículos o notas en guiones de video corto, pistas de edición, títulos y descripciones para Shorts, LinkedIn, hilos de X y newsletters.",
        "m1_val": "6 formatos",
        "m1_lbl": "Hook, Guion, Shorts, LinkedIn, X, Newsletter",
        "m2_val": "8 plantillas",
        "m2_lbl": "Tech, Shorts, B2B, Podcast, Tutorial, Launch",
        "m3_val": "Multiidioma",
        "m3_lbl": "Idioma de interfaz y de salida",
        "m4_val": "BYOK + Export",
        "m4_lbl": "Tu propia clave, exportación .MD y .JSON",
        "ui_lang_label": "🌐 Language / Idioma de la interfaz",
        "step1_title": "🎛️ 1. Fuente, idioma y audiencia",
        "url_label": "URL o ID de video de YouTube",
        "url_placeholder": "https://www.youtube.com/watch?v=...",
        "tone_label": "Tono",
        "out_lang_label": "Idioma de salida",
        "preset_label": "Plantilla de audiencia / contenido",
        "note_label": "Audiencia objetivo / instrucción extra (editable)",
        "note_placeholder": "Ej.: enfoque técnico práctico, o creadores principiantes",
        "adv_title": "⚙️ Ajustes avanzados (texto manual / clave Gemini propia – BYOK)",
        "byok_guide": "**BYOK (Bring Your Own Key) – 3 pasos rápidos:**\n1. Abre **Google AI Studio** con tu cuenta de Google.\n2. Haz clic en **Get API key** y crea una clave nueva.\n3. Pégala abajo para usar tu propia cuota sin recargos.",
        "sample_btn": "🧪 Cargar texto de muestra en el cuadro manual",
        "manual_label": "Transcripción o texto manual (usado si YouTube bloquea o no hay subtítulos)",
        "manual_placeholder": "Pega aquí la transcripción, artículo o notas...",
        "api_key_label": "Tu clave de Gemini API (BYOK)",
        "run_btn": "🚀 Generar Creator Pack",
        "spinner": "Analizando fuente y creando tu Creator Pack...",
        "warn_missing_input": "Introduce una URL/ID de YouTube o pega un texto manual.",
        "warn_empty_text": "El texto de origen está vacío.",
        "warn_yt_block": "No se pudo obtener automáticamente la transcripción desde el servidor en la nube. Abre **Ajustes avanzados**, pulsa **Cargar texto de muestra** o pega tu texto y vuelve a intentarlo.",
        "err_general": "No se pudo procesar la solicitud ({err}). Prueba con texto manual o revisa tu clave de Gemini.",
        "hist_title": "🗂️ Historial de sesión",
        "hist_select": "Cargar generación anterior",
        "hist_load_btn": "Cargar seleccionada",
        "hist_empty": "Aún no hay generaciones en esta sesión.",
        "api_box_title": "🔑 Modo API y plan",
        "byok_active": "Modo BYOK activo (Clave propia)",
        "default_key_active": "Clave predeterminada activa. Añade la tuya en Ajustes avanzados.",
        "step2_title": "📦 2. Creator Pack generado",
        "active_pack": "Pack activo",
        "dl_md": "⬇️ Descargar pack completo (.md)",
        "dl_json": "⬇️ Descargar datos estructurados (.json)",
        "copy_hint": "Haz clic en el icono de copiar arriba a la derecha y pega en Notion o Google Docs.",
        "tab_all": "📦 Pack completo",
        "tab_tiktok": "🎵 TikTok / Reels",
        "tab_shorts": "▶️ YouTube Shorts",
        "tab_linkedin": "💼 LinkedIn",
        "tab_x": "🧵 Hilo de X",
        "tab_news": "📧 Newsletter",
        "h_hook": "Hook (primeros 3 segundos)",
        "h_script": "Guion (30–45 s)",
        "h_cues": "Indicaciones de edición / visuales",
        "h_shorts": "Títulos y descripción para Shorts",
        "h_li": "Publicación de LinkedIn",
        "h_x": "Hilo de X / Twitter",
        "h_news": "Borrador de newsletter",
    },
    "fr": {
        "page_title": "ReelCraft – Creator Pack Studio",
        "kicker": "⚡ REELCRAFT CREATOR PACK STUDIO",
        "hero_title": "🎬 D’une vidéo à un pack de contenu complet – en quelques minutes",
        "hero_sub": "Transformez une transcription YouTube, un article ou des notes en scripts courts, repères de montage, titres/descriptions Shorts, posts LinkedIn, threads X et brouillons de newsletter.",
        "m1_val": "6 formats",
        "m1_lbl": "Hook, Script, Shorts, LinkedIn, X, Newsletter",
        "m2_val": "8 modèles",
        "m2_lbl": "Tech, Shorts, B2B, Podcast, Tutoriel, Lancement",
        "m3_val": "Multilangue",
        "m3_lbl": "Langue de l’interface et de sortie",
        "m4_val": "BYOK + Export",
        "m4_lbl": "Votre propre clé, export .MD et .JSON",
        "ui_lang_label": "🌐 Language / Langue de l’interface",
        "step1_title": "🎛️ 1. Source, langue et audience",
        "url_label": "URL ou ID de la vidéo YouTube",
        "url_placeholder": "https://www.youtube.com/watch?v=...",
        "tone_label": "Ton",
        "out_lang_label": "Langue de sortie",
        "preset_label": "Modèle d’audience / contenu",
        "note_label": "Audience cible / instruction personnalisée (modifiable)",
        "note_placeholder": "Ex. : approche technique concrète, ou créateurs débutants",
        "adv_title": "⚙️ Paramètres avancés (texte manuel / clé Gemini perso – BYOK)",
        "byok_guide": "**BYOK (Bring Your Own Key) – 3 étapes rapides :**\n1. Ouvrez **Google AI Studio** avec votre compte Google.\n2. Cliquez sur **Get API key** et créez une clé.\n3. Collez-la ci-dessous pour utiliser votre propre quota sans majoration.",
        "sample_btn": "🧪 Charger un exemple dans la zone texte",
        "manual_label": "Transcription ou texte manuel (utilisé si YouTube bloque ou sans sous-titres)",
        "manual_placeholder": "Collez ici la transcription, l’article ou vos notes...",
        "api_key_label": "Votre clé API Gemini (BYOK)",
        "run_btn": "🚀 Générer le Creator Pack",
        "spinner": "Analyse de la source et création du Creator Pack...",
        "warn_missing_input": "Indiquez une URL/ID YouTube ou collez un texte manuel.",
        "warn_empty_text": "Le texte source est vide.",
        "warn_yt_block": "Impossible de récupérer automatiquement la transcription depuis le serveur cloud. Ouvrez **Paramètres avancés**, cliquez sur **Charger un exemple** ou collez votre texte, puis relancez.",
        "err_general": "Impossible de traiter la demande ({err}). Essayez un texte manuel ou vérifiez votre clé Gemini.",
        "hist_title": "🗂️ Historique de session",
        "hist_select": "Charger une génération précédente",
        "hist_load_btn": "Charger la sélection",
        "hist_empty": "Aucune génération dans cette session pour l’instant.",
        "api_box_title": "🔑 Mode API & offre",
        "byok_active": "Mode BYOK actif (Clé personnalisée)",
        "default_key_active": "Clé par défaut active. Ajoutez la vôtre dans Paramètres avancés.",
        "step2_title": "📦 2. Creator Pack généré",
        "active_pack": "Pack actif",
        "dl_md": "⬇️ Télécharger le pack complet (.md)",
        "dl_json": "⬇️ Télécharger les données structurées (.json)",
        "copy_hint": "Cliquez sur l’icône de copie en haut à droite et collez dans Notion ou Google Docs.",
        "tab_all": "📦 Pack complet",
        "tab_tiktok": "🎵 TikTok / Reels",
        "tab_shorts": "▶️ YouTube Shorts",
        "tab_linkedin": "💼 LinkedIn",
        "tab_x": "🧵 Thread X",
        "tab_news": "📧 Newsletter",
        "h_hook": "Hook (3 premières secondes)",
        "h_script": "Script (30–45 s)",
        "h_cues": "Repères de montage / visuels",
        "h_shorts": "Titres et description Shorts",
        "h_li": "Post LinkedIn",
        "h_x": "Thread X / Twitter",
        "h_news": "Brouillon de newsletter",
    },
    "de": {
        "page_title": "ReelCraft – Creator Pack Studio",
        "kicker": "⚡ REELCRAFT CREATOR PACK STUDIO",
        "hero_title": "🎬 Aus einem Video ein komplettes Content-Paket – in Minuten",
        "hero_sub": "Verwandle YouTube-Transkripte, Artikel oder Notizen in Short-Video-Skripte, Schnittideen, Shorts-Titel & -Beschreibungen, LinkedIn-Posts, X-Threads und Newsletter-Entwürfe.",
        "m1_val": "6 Formate",
        "m1_lbl": "Hook, Skript, Shorts, LinkedIn, X, Newsletter",
        "m2_val": "8 Vorlagen",
        "m2_lbl": "Tech, Shorts, B2B, Podcast, Tutorial, Launch",
        "m3_val": "Mehrsprachig",
        "m3_lbl": "Oberflächen- und Ausgabesprache",
        "m4_val": "BYOK + Export",
        "m4_lbl": "Eigener API-Key, .MD- und .JSON-Export",
        "ui_lang_label": "🌐 Language / Sprache der Oberfläche",
        "step1_title": "🎛️ 1. Quelle, Sprache & Zielgruppe festlegen",
        "url_label": "YouTube-Video-URL oder -ID",
        "url_placeholder": "https://www.youtube.com/watch?v=...",
        "tone_label": "Tonfall",
        "out_lang_label": "Ausgabesprache",
        "preset_label": "Zielgruppen- / Content-Vorlage",
        "note_label": "Zielgruppe / Zusatzanweisung (editierbar)",
        "note_placeholder": "Z. B.: praxisnaher Ingenieursblick oder Einsteiger-Creator",
        "adv_title": "⚙️ Erweiterte Einstellungen (manueller Text / eigener Gemini API-Key – BYOK)",
        "byok_guide": "**BYOK (Bring Your Own Key) – 3 schnelle Schritte:**\n1. Öffne **Google AI Studio** mit deinem Google-Konto.\n2. Klicke auf **Get API key** und erstelle einen neuen Key.\n3. Füge ihn unten ein, um dein eigenes Kontingent ohne Aufschlag zu nutzen.",
        "sample_btn": "🧪 Beispieltext in das manuelle Feld laden",
        "manual_label": "Manuelles Transkript oder Quelltext (bei YouTube-Blockade oder fehlenden Untertiteln)",
        "manual_placeholder": "Transkript, Artikel oder Notizen hier einfügen...",
        "api_key_label": "Eigener Gemini API-Key (BYOK)",
        "run_btn": "🚀 Creator Pack generieren",
        "spinner": "Quelle wird analysiert und Creator Pack erstellt...",
        "warn_missing_input": "Gib eine YouTube-URL/-ID ein oder füge manuellen Quelltext ein.",
        "warn_empty_text": "Der Quelltext ist leer.",
        "warn_yt_block": "Das Transkript konnte vom Cloud-Server nicht automatisch geladen werden. Öffne **Erweiterte Einstellungen**, klicke auf **Beispieltext laden** oder füge deinen Text ein und starte erneut.",
        "err_general": "Anfrage konnte nicht verarbeitet werden ({err}). Nutze manuellen Text oder prüfe deinen Gemini API-Key.",
        "hist_title": "🗂️ Sitzungsverlauf",
        "hist_select": "Frühere Generierung laden",
        "hist_load_btn": "Auswahl laden",
        "hist_empty": "In dieser Sitzung gibt es noch keine Generierungen.",
        "api_box_title": "🔑 API- & Paketmodus",
        "byok_active": "BYOK-Modus aktiv (Eigener API-Key)",
        "default_key_active": "Standard-Key aktiv. Eigenen Key unter Erweiterte Einstellungen hinterlegen.",
        "step2_title": "📦 2. Fertiges Creator Pack",
        "active_pack": "Aktives Paket",
        "dl_md": "⬇️ Komplettpaket herunterladen (.md)",
        "dl_json": "⬇️ Strukturierte Daten herunterladen (.json)",
        "copy_hint": "Klicke oben rechts auf das Kopieren-Symbol und füge es in Notion oder Google Docs ein.",
        "tab_all": "📦 Komplettpaket",
        "tab_tiktok": "🎵 TikTok / Reels",
        "tab_shorts": "▶️ YouTube Shorts",
        "tab_linkedin": "💼 LinkedIn",
        "tab_x": "🧵 X-Thread",
        "tab_news": "📧 Newsletter",
        "h_hook": "Hook (erste 3 Sekunden)",
        "h_script": "Skript (30–45 Sek.)",
        "h_cues": "Schnitt- / Bildhinweise",
        "h_shorts": "Shorts-Titel & Beschreibung",
        "h_li": "LinkedIn-Post",
        "h_x": "X- / Twitter-Thread",
        "h_news": "Newsletter-Entwurf",
    },
    "pt": {
        "page_title": "ReelCraft – Creator Pack Studio",
        "kicker": "⚡ REELCRAFT CREATOR PACK STUDIO",
        "hero_title": "🎬 De um vídeo a um pack de conteúdo completo – em minutos",
        "hero_sub": "Transforme transcrições do YouTube, artigos ou anotações em roteiros de vídeo curto, dicas de edição, títulos e descrições para Shorts, posts no LinkedIn, threads no X e newsletters.",
        "m1_val": "6 formatos",
        "m1_lbl": "Hook, Roteiro, Shorts, LinkedIn, X, Newsletter",
        "m2_val": "8 modelos",
        "m2_lbl": "Tech, Shorts, B2B, Podcast, Tutorial, Launch",
        "m3_val": "Multilíngue",
        "m3_lbl": "Idioma da interface e da saída",
        "m4_val": "BYOK + Export",
        "m4_lbl": "Sua própria chave, exportação .MD e .JSON",
        "ui_lang_label": "🌐 Language / Idioma da interface",
        "step1_title": "🎛️ 1. Fonte, idioma e público-alvo",
        "url_label": "URL ou ID do vídeo do YouTube",
        "url_placeholder": "https://www.youtube.com/watch?v=...",
        "tone_label": "Tom",
        "out_lang_label": "Idioma de saída",
        "preset_label": "Modelo de público / conteúdo",
        "note_label": "Público-alvo / instrução extra (editável)",
        "note_placeholder": "Ex.: visão prática de engenharia, ou criadores iniciantes",
        "adv_title": "⚙️ Configurações avançadas (texto manual / chave Gemini própria – BYOK)",
        "byok_guide": "**BYOK (Bring Your Own Key) – 3 passos rápidos:**\n1. Abra o **Google AI Studio** com sua conta Google.\n2. Clique em **Get API key** e crie uma nova chave.\n3. Cole abaixo para usar sua própria cota sem taxas extras.",
        "sample_btn": "🧪 Carregar texto de exemplo no campo manual",
        "manual_label": "Transcrição ou texto manual (usado em bloqueios do YouTube ou sem legendas)",
        "manual_placeholder": "Cole aqui a transcrição, artigo ou anotações...",
        "api_key_label": "Sua chave da Gemini API (BYOK)",
        "run_btn": "🚀 Gerar Creator Pack",
        "spinner": "Analisando fonte e montando seu Creator Pack...",
        "warn_missing_input": "Informe uma URL/ID do YouTube ou cole um texto manual.",
        "warn_empty_text": "O texto de origem está vazio.",
        "warn_yt_block": "Não foi possível buscar automaticamente a transcrição no servidor em nuvem. Abra **Configurações avançadas**, clique em **Carregar texto de exemplo** ou cole seu texto e tente novamente.",
        "err_general": "Não foi possível processar a solicitação ({err}). Tente usar texto manual ou verifique sua chave Gemini.",
        "hist_title": "🗂️ Histórico da sessão",
        "hist_select": "Carregar geração anterior",
        "hist_load_btn": "Carregar selecionada",
        "hist_empty": "Ainda não há gerações nesta sessão.",
        "api_box_title": "🔑 Modo API e plano",
        "byok_active": "Modo BYOK ativo (Chave própria)",
        "default_key_active": "Chave padrão ativa. Insira a sua em Configurações avançadas.",
        "step2_title": "📦 2. Creator Pack pronto",
        "active_pack": "Pack ativo",
        "dl_md": "⬇️ Baixar pack completo (.md)",
        "dl_json": "⬇️ Baixar dados estruturados (.json)",
        "copy_hint": "Clique no ícone de copiar no canto superior direito e cole no Notion ou Google Docs.",
        "tab_all": "📦 Pack completo",
        "tab_tiktok": "🎵 TikTok / Reels",
        "tab_shorts": "▶️ YouTube Shorts",
        "tab_linkedin": "💼 LinkedIn",
        "tab_x": "🧵 Thread no X",
        "tab_news": "📧 Newsletter",
        "h_hook": "Hook (primeiros 3 segundos)",
        "h_script": "Roteiro (30–45 s)",
        "h_cues": "Dicas de edição / visuais",
        "h_shorts": "Títulos e descrição para Shorts",
        "h_li": "Post no LinkedIn",
        "h_x": "Thread no X / Twitter",
        "h_news": "Rascunho de newsletter",
    },
}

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


if "ui_lang" not in st.session_state:
    st.session_state.ui_lang = "hu"
if "history" not in st.session_state:
    st.session_state.history = []
if "active_item" not in st.session_state:
    st.session_state.active_item = None
if "show_advanced" not in st.session_state:
    st.session_state.show_advanced = False
if "manual_text_value" not in st.session_state:
    st.session_state.manual_text_value = ""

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
        [data-testid="stSidebar"] [data-testid="stAlert"] {
            background-color: #1e293b !important;
            border: 1px solid rgba(148, 163, 184, 0.45) !important;
            color: #f8fafc !important;
        }
        [data-testid="stSidebar"] [data-testid="stAlert"] * {
            color: #f8fafc !important;
        }
        [data-testid="stSidebar"] [data-baseweb="select"] > div {
            background-color: #1e293b !important;
            color: #f8fafc !important;
            border-color: rgba(148, 163, 184, 0.4) !important;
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
            background: rgba(255, 255, 255, 0.88) !important;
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
        button[data-baseweb="tab"] {
            font-weight: 650 !important;
            border-radius: 10px 10px 0 0 !important;
            padding: 0.6rem 1rem !important;
        }
    </style>
    """,
    unsafe_allow_html=True,
)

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

st.markdown(
    f"""
    <div class="rc-hero">
        <div class="rc-kicker">{t["kicker"]}</div>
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

with st.container(border=True):
    st.markdown(f"### {t['step1_title']}")
    url_input = st.text_input(
        t["url_label"],
        placeholder=t["url_placeholder"],
    )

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

    with st.expander(t["adv_title"], expanded=st.session_state.show_advanced):
        st.markdown(t["byok_guide"])
        if st.button(t["sample_btn"]):
            st.session_state.manual_text_value = SAMPLE_TRANSCRIPT
            st.rerun()

        manual_text = st.text_area(
            t["manual_label"],
            value=st.session_state.manual_text_value,
            height=150,
            placeholder=t["manual_placeholder"],
        )
        st.session_state.manual_text_value = manual_text

        custom_api_key = st.text_input(
            t["api_key_label"],
            type="password",
        )

    st.markdown("")
    run_clicked = st.button(t["run_btn"], type="primary")

if run_clicked:
    has_manual = bool(manual_text.strip())
    has_url = bool(url_input.strip())
    if not has_manual and not has_url:
        st.warning(t["warn_missing_input"])
    else:
        try:
            with st.spinner(t["spinner"]):
                if has_manual:
                    source_id = extract_video_id(url_input) if has_url else "demo_or_manual"
                    transcript = manual_text.strip()
                else:
                    source_id = extract_video_id(url_input)
                    transcript = get_transcript(source_id)

                if not transcript.strip():
                    raise ValueError(t["warn_empty_text"])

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
            st.warning(str(ve))
        except Exception as exc:
            err_msg = str(exc)
            if "blocking requests from your IP" in err_msg or "cloud provider" in err_msg or "Could not retrieve a transcript" in err_msg:
                st.session_state.show_advanced = True
                st.warning(t["warn_yt_block"])
            else:
                st.error(t["err_general"].format(err=err_msg))

st.sidebar.markdown(f"### {t['hist_title']}")
if st.session_state.history:
    labels = [item["label"] for item in st.session_state.history]
    selected_idx = st.sidebar.selectbox(
        t["hist_select"],
        options=range(len(labels)),
        format_func=lambda idx: labels[idx],
    )
    if st.sidebar.button(t["hist_load_btn"], use_container_width=True):
        st.session_state.active_item = st.session_state.history[selected_idx]
        st.rerun()
else:
    st.sidebar.info(t["hist_empty"])

st.sidebar.divider()
st.sidebar.markdown(f"### {t['api_box_title']}")
if custom_api_key.strip():
    st.sidebar.success(t["byok_active"])
else:
    st.sidebar.caption(t["default_key_active"])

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
        tab_all, tab_tiktok, tab_shorts, tab_linkedin, tab_x, tab_news = st.tabs([
            t["tab_all"],
            t["tab_tiktok"],
            t["tab_shorts"],
            t["tab_linkedin"],
            t["tab_x"],
            t["tab_news"],
        ])

        with tab_all:
            st.caption(t["copy_hint"])
            st.code(active["markdown"], language="markdown")

        with tab_tiktok:
            st.markdown(f"#### {t['h_hook']}")
            st.code(res.short_video_hook, language="text")
            st.markdown(f"#### {t['h_script']}")
            st.code(res.short_video_script, language="text")
            st.markdown(f"#### {t['h_cues']}")
            cues_text = "\n".join(f"• {cue}" for cue in res.visual_cues)
            st.code(cues_text, language="text")

        with tab_shorts:
            st.markdown(f"#### {t['h_shorts']}")
            st.code(res.youtube_shorts_pack, language="text")

        with tab_linkedin:
            st.markdown(f"#### {t['h_li']}")
            st.code(res.linkedin_post, language="text")

        with tab_x:
            st.markdown(f"#### {t['h_x']}")
            thread_text = "\n\n".join(f"{i + 1}. {item}" for i, item in enumerate(res.x_thread))
            st.code(thread_text, language="text")

        with tab_news:
            st.markdown(f"#### {t['h_news']}")
            st.code(res.newsletter_draft, language="text")