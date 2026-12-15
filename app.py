import json
import os
import re
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from google import genai
from google.genai import errors as genai_errors
from youtube_transcript_api import YouTubeTranscriptApi


TONE_MAP = {
    "1": ("humor", "ironikus, szórakoztató, csípős humorral és poénokkal"),
    "2": ("szakmai", "lényegretörő, szakmai, megbízható és értékadó"),
    "3": ("porgos", "lendületes, közvetlen, rövid mondatos, pörgős"),
}

LANG_MAP = {
    "1": ("hu", "magyar"),
    "2": ("en", "angol"),
    "3": ("de", "német"),
    "4": ("es", "spanyol"),
    "5": ("fr", "francia"),
}

PRIMARY_MODEL = "gemini-3.5-flash-lite"
FALLBACK_MODEL = "gemini-3.5-flash-lite"


class SocialOutputs(BaseModel):
    short_video_hook: str = Field(description="Figyelemfelkeltő első 3 másodperces mondat TikTok/Reels videóhoz")
    short_video_script: str = Field(description="Pörgős, 30-45 másodperces rövid videószkript")
    visual_cues: list[str] = Field(description="3-5 konkrét vágási, képi vagy B-roll tipp a rövid videóhoz")
    youtube_shorts_pack: str = Field(description="Rövid videós címötletek és tömör leírás hashtagekkel")
    linkedin_post: str = Field(description="Szakmai, strukturált LinkedIn poszt releváns hashtagekkel")
    facebook_post: str = Field(description="Közvetlen, sztorizós vagy közösségépítő Facebook poszt beszélgetésindító kérdéssel, mértékletes hashtagekkel")
    ai_video_prompts: list[str] = Field(description="3-5 konkrét, angol nyelvű AI videógenerátor prompt (kamera mozgás, fényelés, téma, jelenet) a vágási tippek és a szkript alapján")
    x_thread: list[str] = Field(description="3-5 rövid, ütős bejegyzésből álló X/Twitter szál")
    newsletter_draft: str = Field(description="Rövid, értékadó hírlevél-vázlat tárgysorral és fő tanulságokkal")


def extract_video_id(url_or_id: str) -> str:
    cleaned = url_or_id.strip()
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", cleaned):
        return cleaned
    parsed = urlparse(cleaned)
    if parsed.hostname in ("youtu.be", "www.youtu.be"):
        return parsed.path.lstrip("/")
    if parsed.hostname and "youtube.com" in parsed.hostname:
        if parsed.path.startswith("/shorts/"):
            return parsed.path.split("/shorts/")[1].split("/")[0]
        qs = parse_qs(parsed.query)
        if "v" in qs:
            return qs["v"][0]
    raise ValueError(f"Nem sikerült kinyerni a YouTube video ID-t ebből: {url_or_id}")


def get_transcript(video_id: str) -> str:
    ytt = YouTubeTranscriptApi()
    transcript = ytt.fetch(video_id, languages=["hu", "en", "de", "es", "fr"])
    return " ".join(snippet.text for snippet in transcript)


def _call_model(client: genai.Client, model_name: str, prompt: str) -> SocialOutputs:
    response = client.models.generate_content(
        model=model_name,
        contents=prompt,
        config={
            "response_mime_type": "application/json",
            "response_schema": SocialOutputs,
        },
    )
    return SocialOutputs.model_validate_json(response.text)


def generate_social_content(
    transcript_text: str,
    tone_desc: str,
    lang_name: str,
    custom_note: str = "",
    api_key: str = "",
) -> SocialOutputs:
    resolved_key = api_key.strip() or os.getenv("GEMINI_API_KEY", "").strip()
    client = genai.Client(api_key=resolved_key) if resolved_key else genai.Client()

    extra_block = f"\nTovábbi célközönség / stílus instrukció: {custom_note.strip()}" if custom_note.strip() else ""
    prompt = f"""
    Az alábbi forrásszöveg (videóleirat vagy tartalmi kivonat) alapján készíts {lang_name} nyelvű tartalomcsomagot.
    Minden mező kizárólag {lang_name} nyelven íródjon.
    Stílus és hangnem: {tone_desc}.{extra_block}
    Tartsd meg a lényegi tanulságokat, legyél tömör és természetes.

    FORRÁSSZÖVEG:
    {transcript_text[:15000]}
    """

    models_to_try = [PRIMARY_MODEL, FALLBACK_MODEL]
    last_error: Exception | None = None

    for model_name in models_to_try:
        for attempt in range(5):
            try:
                return _call_model(client, model_name, prompt)
            except genai_errors.APIError as err:
                last_error = err
                if err.code in (429, 500, 503, 504):
                    time.sleep(2.5 * (attempt + 1))
                    continue
                raise
            except Exception as err:
                last_error = err
                raise

    raise RuntimeError(f"A modell jelenleg nem érhető el ({last_error})")


def save_outputs(source_id: str, tone_slug: str, lang_slug: str, result: SocialOutputs) -> tuple[Path, Path]:
    out_dir = Path("outputs")
    out_dir.mkdir(exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_id = re.sub(r"[^A-Za-z0-9_-]", "_", source_id)[:24] or "custom_text"
    base_name = f"{safe_id}_{tone_slug}_{lang_slug}_{stamp}"

    json_path = out_dir / f"{base_name}.json"
    md_path = out_dir / f"{base_name}.md"

    json_path.write_text(
        json.dumps(result.model_dump(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    cues_md = "\n".join(f"- {cue}" for cue in result.visual_cues)
    thread_md = "\n".join(f"{i + 1}. {item}" for i, item in enumerate(result.x_thread))
    md_content = (
        f"# ReelCraft kimenet – `{safe_id}` ({tone_slug}, {lang_slug})\n\n"
        f"## TikTok / Reels Hook\n{result.short_video_hook}\n\n"
        f"## TikTok / Reels Szkript\n{result.short_video_script}\n\n"
        f"## Vágási / vizuális tippek\n{cues_md}\n\n"
        f"## Rövid videós cím és leírás\n{result.youtube_shorts_pack}\n\n"
        f"## LinkedIn Poszt\n{result.linkedin_post}\n\n"        f"## Facebook Poszt\n{result.facebook_post}\n\n"        f"## AI Videópromptok\n" + "\n".join(f"- {p}" for p in result.ai_video_prompts) + "\n\n"
        f"## X Thread\n{thread_md}\n\n"
        f"## Hírlevél-vázlat\n{result.newsletter_draft}\n"
    )
    md_path.write_text(md_content, encoding="utf-8")
    return json_path, md_path


if __name__ == "__main__":
    load_dotenv()
    video_input = input("Add meg a YouTube videó URL-jét vagy ID-ját: ").strip()
    print("Válassz hangnemet: [1] Humor/Irónia  [2] Szakmai  [3] Pörgős (alap: 3)")
    tone_choice = input("Hangnem száma: ").strip() or "3"
    tone_slug, tone_desc = TONE_MAP.get(tone_choice, TONE_MAP["3"])

    print("Válassz nyelvet: [1] Magyar  [2] Angol  [3] Német  [4] Spanyol  [5] Francia (alap: 1)")
    lang_choice = input("Nyelv száma: ").strip() or "1"
    lang_slug, lang_name = LANG_MAP.get(lang_choice, LANG_MAP["1"])

    custom_note = input("Opcionális célközönség / stílus kiegészítés (Enter = nincs): ").strip()

    vid = extract_video_id(video_input)
    print("Felirat lekérése...")
    text = get_transcript(vid)
    print("Tartalom generálása...")
    result = generate_social_content(text, tone_desc, lang_name, custom_note)
    json_file, md_file = save_outputs(vid, tone_slug, lang_slug, result)

    print(f"\nMentve: {json_file} és {md_file}")