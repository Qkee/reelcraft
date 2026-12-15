import hashlib
import hmac
import json
import os
import secrets
import urllib.error
import urllib.parse
import urllib.request
import streamlit as st


def _get_supabase_config() -> tuple[str, str]:
    url = ""
    key = ""
    try:
        if "SUPABASE_URL" in st.secrets:
            url = str(st.secrets["SUPABASE_URL"]).strip().rstrip("/")
        if "SUPABASE_KEY" in st.secrets:
            key = str(st.secrets["SUPABASE_KEY"]).strip()
    except Exception:
        pass
    if not url:
        url = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    if not key:
        key = os.getenv("SUPABASE_KEY", "").strip()
    return url, key


def is_db_configured() -> bool:
    url, key = _get_supabase_config()
    return bool(url and key)


def _hash_password(password: str, salt: str | None = None) -> str:
    salt_val = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt_val.encode("utf-8"),
        120_000,
    ).hex()
    return f"{salt_val}${digest}"


def _verify_password(password: str, stored_hash: str) -> bool:
    if "$" not in stored_hash:
        return False
    salt_val, _ = stored_hash.split("$", 1)
    candidate = _hash_password(password, salt=salt_val)
    return hmac.compare_digest(candidate, stored_hash)


def _supabase_request(
    method: str,
    path: str,
    payload: dict | None = None,
    extra_headers: dict | None = None,
) -> list[dict]:
    url, key = _get_supabase_config()
    if not url or not key:
        raise RuntimeError("A Supabase kapcsolat nincs beállítva a Secrets-ben.")

    full_url = f"{url}/rest/v1/{path}"
    headers = {
        "apikey": key,
        "Authorization": f"Bearer {key}",
        "Content-Type": "application/json",
    }
    if extra_headers:
        headers.update(extra_headers)

    data_bytes = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(full_url, data=data_bytes, headers=headers, method=method)

    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            raw = resp.read().decode("utf-8").strip()
            return json.loads(raw) if raw else []
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="ignore")
        raise RuntimeError(f"Adatbázis hiba ({err.code}): {detail}") from err


def get_user_by_email(email: str) -> dict | None:
    clean_email = email.strip().lower()
    encoded = urllib.parse.quote(clean_email, safe="")
    rows = _supabase_request("GET", f"users?email=eq.{encoded}&select=*")
    return rows[0] if rows else None


def register_user(email: str, password: str) -> dict:
    clean_email = email.strip().lower()
    if "@" not in clean_email or "." not in clean_email.split("@")[-1]:
        raise ValueError("Adj meg egy érvényes e-mail címet.")
    if len(password) < 6:
        raise ValueError("A jelszó legyen legalább 6 karakter hosszú.")

    existing = get_user_by_email(clean_email)
    if existing:
        raise ValueError("Ezzel az e-mail címmel már létezik fiók.")

    rows = _supabase_request(
        "POST",
        "users",
        payload={
            "email": clean_email,
            "password_hash": _hash_password(password),
            "plan": "free",
            "free_uses": 0,
        },
        extra_headers={"Prefer": "return=representation"},
    )
    if not rows:
        raise RuntimeError("Nem sikerült létrehozni a felhasználói fiókot.")
    return rows[0]


def login_user(email: str, password: str) -> dict:
    clean_email = email.strip().lower()
    user = get_user_by_email(clean_email)
    if not user or not _verify_password(password, user.get("password_hash", "")):
        raise ValueError("Hibás e-mail cím vagy jelszó.")
    return user


def increment_free_uses(email: str, current_uses: int) -> dict | None:
    clean_email = email.strip().lower()
    encoded = urllib.parse.quote(clean_email, safe="")
    rows = _supabase_request(
        "PATCH",
        f"users?email=eq.{encoded}",
        payload={"free_uses": current_uses + 1},
        extra_headers={"Prefer": "return=representation"},
    )
    return rows[0] if rows else None


def upgrade_user_to_pro(email: str) -> dict | None:
    clean_email = email.strip().lower()
    encoded = urllib.parse.quote(clean_email, safe="")
    rows = _supabase_request(
        "PATCH",
        f"users?email=eq.{encoded}",
        payload={"plan": "pro"},
        extra_headers={"Prefer": "return=representation"},
    )
    return rows[0] if rows else None


def update_user_brand_profile(email: str, brand_profile: str) -> dict | None:
    clean_email = email.strip().lower()
    encoded = urllib.parse.quote(clean_email, safe="")
    rows = _supabase_request(
        "PATCH",
        f"users?email=eq.{encoded}",
        payload={"brand_profile": brand_profile.strip()},
        extra_headers={"Prefer": "return=representation"},
    )
    return rows[0] if rows else None


def save_generation(
    email: str,
    label: str,
    md_name: str,
    json_name: str,
    markdown_text: str,
    json_text: str,
) -> dict | None:
    clean_email = email.strip().lower()
    rows = _supabase_request(
        "POST",
        "generations",
        payload={
            "user_email": clean_email,
            "label": label,
            "md_name": md_name,
            "json_name": json_name,
            "markdown_text": markdown_text,
            "json_text": json_text,
        },
        extra_headers={"Prefer": "return=representation"},
    )
    return rows[0] if rows else None


def get_user_generations(email: str, limit: int = 25) -> list[dict]:
    clean_email = email.strip().lower()
    encoded = urllib.parse.quote(clean_email, safe="")
    safe_limit = max(1, min(int(limit), 100))
    return _supabase_request(
        "GET",
        f"generations?user_email=eq.{encoded}&select=id,label,md_name,json_name,markdown_text,json_text,created_at&order=created_at.desc&limit={safe_limit}",
    )