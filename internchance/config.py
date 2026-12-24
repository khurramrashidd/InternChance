"""Settings, all from environment variables (Render: Environment tab). Every variable is
optional. With none set, InternChance runs on SQLite, the AI starts with a free no-key
service, and sign-in is off.

GEMINI_API_KEY, GEMINI_API_KEY_2 and GEMINI_API_KEY_3 from the first version still work:
the Gemini step tries them one after another."""

from __future__ import annotations

import base64
import json
import os

from . import ROOT


def get_secret(name: str, default: str = "") -> str:
    return os.environ.get(name, "").strip() or default


def _int(name: str, default: int) -> int:
    try:
        return int(get_secret(name, str(default)))
    except ValueError:
        return default


def _flag(name: str) -> bool:
    return get_secret(name).lower() in ("1", "true", "yes", "on")


def ai_offline() -> bool:
    """INTERNCHANCE_AI_OFFLINE=1 skips every AI service (built-in answers only). The tests set it."""
    return _flag("INTERNCHANCE_AI_OFFLINE")


def net_offline() -> bool:
    """INTERNCHANCE_NET_OFFLINE=1 skips GitHub and Codeforces lookups. The tests set it."""
    return _flag("INTERNCHANCE_NET_OFFLINE")


def dev_login() -> bool:
    """INTERNCHANCE_DEV_LOGIN=1 allows a test sign-in on your own computer. Ignored on Render."""
    return _flag("INTERNCHANCE_DEV_LOGIN") and not get_secret("RENDER")


# ------------------------------------------------------------------ AI keys (all optional, free tiers)
def pollinations_key() -> str:
    return get_secret("POLLINATIONS_API_KEY")


def cloudflare() -> tuple[str, str]:
    return get_secret("CLOUDFLARE_ACCOUNT_ID"), get_secret("CLOUDFLARE_API_TOKEN")


def groq_key() -> str:
    return get_secret("GROQ_API_KEY")


def gemini_keys() -> list[str]:
    keys = [get_secret(n) for n in ("GEMINI_API_KEY", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3")]
    return list(dict.fromkeys(k for k in keys if k))


def openrouter_key() -> str:
    return get_secret("OPENROUTER_API_KEY")


def github_token() -> str:
    """Optional: raises GitHub's limit from 60 to 5,000 lookups an hour. No scopes needed."""
    return get_secret("GITHUB_TOKEN")


GEMINI_MODEL = lambda: get_secret("GEMINI_MODEL", "gemini-3.6-flash")  # noqa: E731
GROQ_MODEL = lambda: get_secret("GROQ_MODEL", "openai/gpt-oss-20b")  # noqa: E731
CF_TEXT_MODEL = lambda: get_secret("CLOUDFLARE_TEXT_MODEL", "@cf/meta/llama-3.1-8b-instruct-fp8")  # noqa: E731
POLLINATIONS_MODEL = lambda: get_secret("POLLINATIONS_TEXT_MODEL", "openai")  # noqa: E731
OPENROUTER_MODEL = lambda: get_secret("OPENROUTER_MODEL", "openrouter/free")  # noqa: E731
POLLINATIONS_GAP_KEYLESS = 15.5
POLLINATIONS_GAP_KEY = 1.0
POLLINATIONS_MAX_WAIT = _int("INTERNCHANCE_POLLINATIONS_MAX_WAIT", 20)

# ------------------------------------------------------------------ limits per visitor per hour
LIMITS = {
    "ai": _int("INTERNCHANCE_AI_PER_HOUR", 30),
    "pdf": _int("INTERNCHANCE_PDF_PER_HOUR", 30),
    "login": _int("INTERNCHANCE_LOGIN_PER_HOUR", 20),
    "post": _int("INTERNCHANCE_POSTS_PER_HOUR", 20),  # outcomes and feedback
    "data": _int("INTERNCHANCE_DATA_PER_HOUR", 40),  # GitHub and Codeforces lookups
    "sync": _int("INTERNCHANCE_SYNC_PER_HOUR", 240),
    "calc": _int("INTERNCHANCE_CALC_PER_HOUR", 1500),  # scores, checks and practice (no outside service)
}
CLOUD_TEXT_PER_DAY = _int("INTERNCHANCE_CLOUD_TEXT_PER_DAY", 600)
WORKSPACE_MAX_KB = 96

# ------------------------------------------------------------------ model and storage
RETRAIN_MIN = 200  # real outcome reports needed before a retrain is allowed
RETRAIN_MIN_CLASS = 30  # and at least this many of each result
BENCHMARK_MIN = 50  # scores needed in a stream before the peer benchmark shows
DB_PATH = get_secret("INTERNCHANCE_DB", str(ROOT / "instance" / "internchance.db"))
FIRESTORE_APP = get_secret("INTERNCHANCE_FIRESTORE_APP", "internchance")  # folder inside apps/


def _json_env(name: str) -> dict | None:
    raw = get_secret(name)
    if not raw:
        return None
    try:
        if not raw.lstrip().startswith("{"):
            raw = base64.b64decode(raw).decode("utf-8")
        return json.loads(raw)
    except (ValueError, UnicodeDecodeError):
        return None


def firebase_service_account() -> dict | None:
    data = _json_env("FIREBASE_SERVICE_ACCOUNT")
    return data if data and data.get("type") == "service_account" else None


def firebase_web_config() -> dict | None:
    data = _json_env("FIREBASE_WEB_CONFIG")
    return data if data and data.get("apiKey") and data.get("projectId") else None


def admin_emails() -> set[str]:
    raw = get_secret("INTERNCHANCE_ADMIN_EMAILS", "khurramrashid0786@gmail.com")
    return {e.strip().lower() for e in raw.split(",") if e.strip()}


def secret_key_env() -> str:
    return get_secret("SECRET_KEY")
