"""Public profile lookups: GitHub (official API) and Codeforces (official API). LeetCode has no public
API, so students type that number themselves. Results are kept in memory for an hour and never stored."""

from __future__ import annotations

import re
import threading
import time
from datetime import UTC, datetime

from . import config
from .net import client

GITHUB = "https://api.github.com"
CODEFORCES = "https://codeforces.com/api"
TTL = 3600
_cache: dict[tuple, tuple[float, object]] = {}
_lock = threading.Lock()


class LookupFailed(Exception):
    """key: not_found, busy, offline, bad_name, unavailable."""

    def __init__(self, key: str):
        super().__init__(key)
        self.key = key


def _cached(key: tuple, fn):
    with _lock:
        hit = _cache.get(key)
        if hit and time.time() - hit[0] < TTL:
            return hit[1]
    value = fn()
    with _lock:
        if len(_cache) > 500:
            _cache.clear()
        _cache[key] = (time.time(), value)
    return value


def handle(text: str, site: str = "") -> str:
    """Accepts a name or a profile link."""
    s = (text or "").strip().rstrip("/")
    if "/" in s:
        s = s.split("/")[-1]
    s = s.lstrip("@")
    if not re.fullmatch(r"[A-Za-z0-9_.-]{1,40}", s):
        raise LookupFailed("bad_name")
    return s


def _get(url: str, params: dict | None = None, headers: dict | None = None, transport=None):
    if config.net_offline() and transport is None:
        raise LookupFailed("offline")
    try:
        with client(transport) as c:
            r = c.get(url, params=params, headers=headers)
    except Exception as exc:  # noqa: BLE001 - network trouble
        raise LookupFailed("unavailable") from exc
    if r.status_code == 404:
        raise LookupFailed("not_found")
    if r.status_code in (403, 429):
        raise LookupFailed("busy")
    if r.status_code >= 400 and "codeforces" not in url:
        raise LookupFailed("unavailable")
    try:
        return r.json()
    except ValueError as exc:
        raise LookupFailed("unavailable") from exc


def _gh() -> dict:
    h = {"Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"}
    if config.github_token():
        h["Authorization"] = f"Bearer {config.github_token()}"
    return h


def github(name: str, transport=None) -> dict:
    u = handle(name)

    def run():
        user = _get(f"{GITHUB}/users/{u}", headers=_gh(), transport=transport)
        repos = _get(f"{GITHUB}/users/{u}/repos", {"per_page": 100, "sort": "pushed"}, _gh(), transport)
        return grade_github(user, repos if isinstance(repos, list) else [])
    return run() if transport else _cached(("gh", u.lower()), run)


def grade_github(user: dict, repos: list[dict], now: datetime | None = None) -> dict:
    now = now or datetime.now(UTC)
    own = [r for r in repos if not r.get("fork")]
    langs: dict[str, int] = {}
    for r in own:
        if r.get("language"):
            langs[r["language"]] = langs.get(r["language"], 0) + 1

    def days(r) -> int:
        try:
            return (now - datetime.fromisoformat(r["pushed_at"].replace("Z", "+00:00"))).days
        except (KeyError, ValueError, AttributeError):
            return 9999
    recent = [r for r in own if days(r) <= 90]
    described = [r for r in own if (r.get("description") or "").strip()]
    live = [r for r in own if (r.get("homepage") or "").strip()]
    licensed = [r for r in own if r.get("license")]
    share = lambda part: len(part) / len(own) if own else 0  # noqa: E731
    checks = [("bio", bool((user.get("bio") or "").strip()), 10), ("repos", len(own) >= 5, 15), ("recent", bool(recent), 20), ("described", share(described) >= 0.7, 20),
              ("live", len(live) >= 1, 15), ("licence", share(licensed) >= 0.3, 5), ("langs", len(langs) >= 2, 5), ("stars", sum(r.get("stargazers_count", 0) for r in own) >= 3, 10)]
    points = sum(w for _, ok, w in checks if ok)
    top = sorted(own, key=lambda r: (r.get("stargazers_count", 0), bool(r.get("homepage")), -days(r)), reverse=True)[:5]
    return {"login": user.get("login", ""), "name": user.get("name") or user.get("login", ""), "followers": user.get("followers", 0), "own": len(own), "recent": len(recent),
            "langs": sorted(langs.items(), key=lambda kv: -kv[1])[:6], "checks": [{"key": k, "ok": ok} for k, ok, _ in checks], "score": points,
            "level": 2 if points >= 70 else 1 if points >= 30 else 0,
            "top": [{"name": r["name"], "url": r.get("html_url", ""), "about": r.get("description") or "", "stars": r.get("stargazers_count", 0), "lang": r.get("language") or ""} for r in top]}


def codeforces(name: str, transport=None) -> dict:
    u = handle(name)

    def run():
        info = _get(f"{CODEFORCES}/user.info", {"handles": u}, transport=transport)
        if info.get("status") != "OK":
            raise LookupFailed("not_found" if "not found" in str(info.get("comment", "")).lower() else "unavailable")
        subs = _get(f"{CODEFORCES}/user.status", {"handle": u, "from": 1, "count": 5000}, transport=transport)
        solved = {(s["problem"].get("contestId"), s["problem"].get("index")) for s in subs.get("result", []) if s.get("verdict") == "OK"}
        me = info["result"][0]
        return {"site": "Codeforces", "user": me.get("handle", u), "solved": len(solved), "rating": me.get("rating"), "rank": me.get("rank"), "url": f"https://codeforces.com/profile/{me.get('handle', u)}"}
    return run() if transport else _cached(("cf", u.lower()), run)


def typed_count(value: str) -> dict:
    """LeetCode's solved count as typed by the student."""
    m = re.fullmatch(r"\s*(\d{1,4})\s*", value or "")
    if not m or int(m[1]) > 5000:
        raise LookupFailed("bad_name")
    return {"site": "LeetCode", "user": "", "solved": int(m[1]), "url": "", "typed": True}


def first_issues(language: str, topic: str = "", transport=None) -> list[dict]:
    lang = re.sub(r"[^A-Za-z0-9+#. -]", "", language or "")[:30].strip()
    words = re.sub(r"[^\w -]", "", topic or "")[:40].strip()
    q = f'label:"good first issue" state:open is:issue no:assignee archived:false {words}' + (f' language:"{lang}"' if lang else "")

    def run():
        data = _get(f"{GITHUB}/search/issues", {"q": q, "sort": "created", "order": "desc", "per_page": 15}, _gh(), transport)
        return [{"title": i["title"], "url": i["html_url"], "repo": "/".join(i.get("repository_url", "").split("/")[-2:]), "comments": i.get("comments", 0), "created": i.get("created_at", "")[:10]}
                for i in data.get("items", [])]
    return run() if transport else _cached(("gfi", q.lower()), run)
