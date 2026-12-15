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

# ======================== ADMIN & PROMO MŰVELETEK ========================

def admin_list_users(limit: int = 500) -> list[dict]:
    rows = _supabase_request(
        "GET",
        f"users?select=email,plan,free_uses,brand_profile,created_at&order=created_at.desc&limit={int(limit)}",
    )
    return rows or []


def admin_set_user_plan(email: str, plan: str) -> dict | None:
    clean_email = email.strip().lower()
    encoded = urllib.parse.quote(clean_email, safe="")
    rows = _supabase_request(
        "PATCH",
        f"users?email=eq.{encoded}",
        payload={"plan": plan},
        extra_headers={"Prefer": "return=representation"},
    )
    return rows[0] if rows else None


def admin_reset_free_uses(email: str, new_count: int = 0) -> dict | None:
    clean_email = email.strip().lower()
    encoded = urllib.parse.quote(clean_email, safe="")
    rows = _supabase_request(
        "PATCH",
        f"users?email=eq.{encoded}",
        payload={"free_uses": int(new_count)},
        extra_headers={"Prefer": "return=representation"},
    )
    return rows[0] if rows else None


def admin_delete_user(email: str) -> None:
    clean_email = email.strip().lower()
    encoded = urllib.parse.quote(clean_email, safe="")
    _supabase_request("DELETE", f"generations?user_email=eq.{encoded}")
    _supabase_request("DELETE", f"users?email=eq.{encoded}")


def admin_list_all_generations(limit: int = 100) -> list[dict]:
    rows = _supabase_request(
        "GET",
        f"generations?select=id,user_email,label,md_name,json_name,markdown_text,json_text,created_at&order=created_at.desc&limit={int(limit)}",
    )
    return rows or []


def admin_delete_generation(gen_id: str) -> None:
    encoded = urllib.parse.quote(str(gen_id), safe="")
    _supabase_request("DELETE", f"generations?id=eq.{encoded}")


def list_promo_codes() -> list[dict]:
    try:
        rows = _supabase_request(
            "GET",
            "promo_codes?select=code,note,max_uses,used_count,is_active,created_at&order=created_at.desc",
        )
        return rows or []
    except Exception:
        return []


def create_promo_code(code: str, note: str = "", max_uses: int = 1) -> dict | None:
    clean_code = code.strip().upper()
    if not clean_code:
        raise ValueError("A kuponkód nem lehet üres.")
    rows = _supabase_request(
        "POST",
        "promo_codes",
        payload={
            "code": clean_code,
            "note": note.strip(),
            "max_uses": int(max_uses),
            "used_count": 0,
            "is_active": True,
        },
        extra_headers={"Prefer": "return=representation"},
    )
    return rows[0] if rows else None


def toggle_promo_code(code: str, is_active: bool) -> None:
    encoded = urllib.parse.quote(code.strip().upper(), safe="")
    _supabase_request(
        "PATCH",
        f"promo_codes?code=eq.{encoded}",
        payload={"is_active": bool(is_active)},
    )


def delete_promo_code(code: str) -> None:
    encoded = urllib.parse.quote(code.strip().upper(), safe="")
    _supabase_request("DELETE", f"promo_codes?code=eq.{encoded}")


def redeem_promo_code(code: str) -> bool:
    clean_code = code.strip().upper()
    if not clean_code:
        return False
    try:
        encoded = urllib.parse.quote(clean_code, safe="")
        rows = _supabase_request(
            "GET",
            f"promo_codes?code=eq.{encoded}&select=code,max_uses,used_count,is_active&limit=1",
        )
        if not rows:
            return False
        rec = rows[0]
        if not rec.get("is_active", False):
            return False
        used = int(rec.get("used_count", 0))
        max_u = int(rec.get("max_uses", 1))
        if used >= max_u:
            return False
        _supabase_request(
            "PATCH",
            f"promo_codes?code=eq.{encoded}",
            payload={"used_count": used + 1},
        )
        return True
    except Exception:
        return False

def rename_user_generation(email: str, label_or_md_name: str, new_label: str) -> None:
    clean_email = email.strip().lower()
    clean_label = new_label.strip()
    if not clean_label:
        raise ValueError("Az új név nem lehet üres.")
    enc_email = urllib.parse.quote(clean_email, safe="")
    enc_md = urllib.parse.quote(label_or_md_name.strip(), safe="")
    _supabase_request(
        "PATCH",
        f"generations?user_email=eq.{enc_email}&md_name=eq.{enc_md}",
        payload={"label": clean_label},
    )


def delete_user_generation(email: str, md_name: str) -> None:
    clean_email = email.strip().lower()
    enc_email = urllib.parse.quote(clean_email, safe="")
    enc_md = urllib.parse.quote(md_name.strip(), safe="")
    _supabase_request(
        "DELETE",
        f"generations?user_email=eq.{enc_email}&md_name=eq.{enc_md}",
    )