"""Rules for accounts, saved work, result reports, the peer benchmark, public pages and admin.
A Problem carries a message key; web.py shows it in the person's language."""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import threading
from datetime import UTC, date, datetime

from . import config, content, model
from .store import Store


class Problem(Exception):
    def __init__(self, key: str, **params):
        super().__init__(key)
        self.key, self.params = key, params


PHONE = re.compile(r"(?:\+?\d[\s().-]?){9,13}\d")
LINK = re.compile(r"https?://|www\.|\b[\w-]+\.(?:com|in|org|net|io|me|ly|xyz)\b", re.I)
HANDLE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{1,28})[a-z0-9]$")
RESERVED = {"admin", "internchance", "ibtidaa", "ibtidaatech", "official", "support", "help", "api"}
MAX_OUTCOMES = 20


def now() -> str:
    return datetime.now(UTC).isoformat(timespec="seconds")


def clean(text, n: int = 200) -> str:
    return re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", str(text or "")).strip()[:n]


def safe_url(url: str) -> str:
    u = clean(url, 200)
    if u and not re.match(r"^https?://", u, re.I):
        u = "https://" + u
    return u if re.fullmatch(r"https?://[\w.-]+\.[a-z]{2,}(?:[/?#][^\s<>\"']*)?", u, re.I) else ""


# ------------------------------------------------------------------ accounts (Google sign-in only; the email is not stored)
def user_id(google_uid: str) -> str:
    return hashlib.sha256(f"internchance:{google_uid}".encode()).hexdigest()[:24]


def sign_in(st: Store, google_uid: str, name: str, email: str, verified: bool, admins: set[str]) -> dict:
    uid = user_id(google_uid)
    admin = bool(verified and email.lower() in admins)
    cur = st.get("users", uid)
    if cur and cur.get("blocked"):
        raise Problem("err_blocked")
    if cur:
        return st.update("users", uid, admin=admin, seen=now()) or cur
    st.insert("users", {"name": clean(name, 60) or "Student", "admin": admin, "created": now(), "seen": now()}, uid)
    return st.get("users", uid)


def rename(st: Store, uid: str, name: str) -> None:
    n = clean(name, 60)
    if len(n) < 2 or LINK.search(n) or PHONE.search(n):
        raise Problem("err_name")
    st.update("users", uid, name=n)


def delete_account(st: Store, uid: str) -> None:
    for o in st.where("outcomes", uid=uid):
        st.delete("outcomes", o["id"])
    for f in st.where("feedback", uid=uid):
        st.delete("feedback", f["id"])
    st.delete("workspaces", uid)
    st.delete("users", uid)


def export(st: Store, uid: str) -> dict:
    hide = {"uid", "id"}
    return {"account": {k: v for k, v in (st.get("users", uid) or {}).items() if k not in hide}, "saved_work": workspace(st, uid),
            "reported_results": [{k: v for k, v in o.items() if k not in hide} for o in st.where("outcomes", uid=uid)],
            "feedback": [{k: v for k, v in f.items() if k not in hide} for f in st.where("feedback", uid=uid)]}


# ------------------------------------------------------------------ saved work (tracker, goals, log, deadlines, scores, last profile)
SHAPES = {
    "apps": (200, ("id", "company", "role", "status", "date", "next", "url", "note")),
    "goals": (50, ("id", "text", "target", "done", "week")),
    "log": (400, ("id", "date", "kind", "count", "note")),
    "deadlines": (60, ("id", "title", "date", "url")),
    "scores": (120, ("date", "chance", "stream")),
    "days": (400, ("date", "right", "total")),
}
STATUSES = ("wish", "applied", "test", "interview", "offer", "rejected")


def clean_workspace(raw) -> dict:
    if not isinstance(raw, dict):
        raise Problem("err_form")
    out: dict = {}
    for key, (n, fields) in SHAPES.items():
        rows = raw.get(key)
        good = []
        for r in rows[-n:] if isinstance(rows, list) else []:
            if not isinstance(r, dict):
                continue
            row = {}
            for f in fields:
                v = r.get(f)
                if isinstance(v, bool | int | float):
                    row[f] = v
                elif isinstance(v, str) and v:
                    row[f] = safe_url(v) if f == "url" else clean(v, 300)
            if row:
                good.append(row)
        out[key] = good
    p = raw.get("profile")
    if isinstance(p, dict):
        out["profile"] = {k: clean(v, 60) for k, v in p.items() if k in {*model.FEATURES, "stream", "dsa_solved", "role", "skills"} and v not in (None, "")}
        out["profile"]["skills"] = clean(p.get("skills"), 600)
    out["updated"] = clean(raw.get("updated"), 40) or now()
    if len(json.dumps(out, ensure_ascii=False).encode()) > config.WORKSPACE_MAX_KB * 1024:
        raise Problem("err_big")
    return out


def workspace(st: Store, uid: str) -> dict:
    return st.get("workspaces", uid) or {}


def save_workspace(st: Store, uid: str, raw) -> dict:
    ws = clean_workspace(raw)
    st.insert("workspaces", ws, uid)
    return ws


# ------------------------------------------------------------------ weights in use, result reports and retraining
def weights(st: Store) -> model.Weights:
    return model.weights_from(st.get("meta", "weights"))


def report_outcome(st: Store, uid: str, stream: str, raw: dict, shortlisted, consent: bool) -> str:
    if not consent:
        raise Problem("err_consent")
    if shortlisted not in ("yes", "no"):
        raise Problem("err_form")
    values = model.clean(raw)
    if "cgpa" not in values or len(values) < 4:
        raise Problem("err_profile_first")
    if len(st.where("outcomes", uid=uid)) >= MAX_OUTCOMES:
        raise Problem("err_max_outcomes", n=MAX_OUTCOMES)
    stream = stream if stream in content.STREAMS else "other"
    return st.insert("outcomes", {"uid": uid, "stream": stream, "values": values, "shortlisted": shortlisted == "yes", "score": round(model.chance(values, weights(st)), 1), "created": now()})


def delete_outcome(st: Store, uid: str, oid: str) -> None:
    o = st.get("outcomes", oid)
    if not o or o["uid"] != uid:
        raise Problem("err_missing")
    st.delete("outcomes", oid)


def _held_out(row: dict) -> bool:
    return int(hashlib.sha1(row["id"].encode()).hexdigest(), 16) % 5 == 0


def retrain(st: Store) -> dict:
    """Learns on 80% of the reports and is used only if it does at least as well on the other 20%."""
    rows = st.all("outcomes")
    if not model.can_retrain(rows):
        raise Problem("err_few_reports", n=len(rows), need=config.RETRAIN_MIN)
    old = weights(st)
    test = [r for r in rows if _held_out(r)]
    trial = model.fit([r for r in rows if not _held_out(r)], old)
    before, after = model.evaluate(test, old), model.evaluate(test, trial)
    better = after["brier"] <= before["brier"]
    if better:
        new = model.fit(rows, old)
        new.trained = now()
        prev = st.get("meta", "weights")
        if prev:
            st.insert("meta", {k: v for k, v in prev.items() if k != "id"}, "weights_previous")
        st.insert("meta", new.as_dict() | {"before": before, "after": after}, "weights")
    return {"used": better, "before": before, "after": after}


def reset_weights(st: Store) -> None:
    st.delete("meta", "weights")


# ------------------------------------------------------------------ peer benchmark: only counts per stream, never a person
_bench_lock = threading.Lock()
_pending: dict[int, dict[str, int]] = {}
FLUSH = 5


def add_to_benchmark(st: Store, stream: str, chance: float) -> None:
    with _bench_lock:
        doc = st.get("meta", f"bench_{stream}") or {"n": 0, "bins": [0] * 20}
        doc = {"n": doc["n"] + 1, "bins": doc["bins"][:]}
        doc["bins"][min(19, int(chance // 5))] += 1
        pend = _pending.setdefault(id(st), {})
        pend[stream] = pend.get(stream, 0) + 1
        if pend[stream] >= FLUSH or doc["n"] <= FLUSH:
            st.insert("meta", doc, f"bench_{stream}")
            pend[stream] = 0
        else:  # memory now, database with the next flush: saves free-tier writes
            st._cache["meta"][f"bench_{stream}"] = doc


def benchmark(st: Store, stream: str, chance: float) -> dict:
    doc = st.get("meta", f"bench_{stream}")
    n = doc["n"] if doc else 0
    if n < config.BENCHMARK_MIN:
        return {"ready": False, "n": n, "need": config.BENCHMARK_MIN}
    i = min(19, int(chance // 5))
    below = sum(doc["bins"][:i]) + doc["bins"][i] / 2
    return {"ready": True, "n": n, "percentile": max(1, min(99, round(100 * below / n)))}


# ------------------------------------------------------------------ public page and mentor link (both off until switched on)
def _projects(text: str) -> list[dict]:
    out = []
    for ln in (text or "").splitlines()[:6]:
        parts = [p.strip() for p in ln.split("|")]
        if parts[0]:
            out.append({"title": clean(parts[0], 80), "about": clean(parts[1] if len(parts) > 1 else "", 200), "url": safe_url(parts[2]) if len(parts) > 2 else ""})
    return out


def save_public(st: Store, uid: str, f: dict) -> dict:
    u = st.get("users", uid)
    on = f.get("on") == "1"
    handle = clean(f.get("handle"), 30).lower()
    if on:
        if f.get("adult") != "1":
            raise Problem("err_adult")
        if not HANDLE.match(handle) or handle in RESERVED:
            raise Problem("err_handle")
        if any(x["id"] != uid and (x.get("public") or {}).get("handle") == handle for x in st.all("users")):
            raise Problem("err_handle_taken")
    headline, about = clean(f.get("headline"), 120), clean(f.get("about"), 600)
    if PHONE.search(headline + " " + about + " " + clean(f.get("projects"), 2000)):
        raise Problem("err_phone")
    ws = workspace(st, uid)
    last = (ws.get("scores") or [None])[-1] if f.get("show_score") == "1" else None
    pub = {"on": on, "handle": handle, "headline": headline, "about": about, "skills": [s for s in (clean(x, 40) for x in clean(f.get("skills"), 600).split(",")) if s][:20],
           "projects": _projects(clean(f.get("projects"), 2400)), "github": safe_url(f.get("github", "")), "linkedin": safe_url(f.get("linkedin", "")),
           "show_score": f.get("show_score") == "1", "score": last, "hidden": bool((u.get("public") or {}).get("hidden")), "updated": now()}
    st.update("users", uid, public=pub)
    return pub


def public_page(st: Store, handle: str) -> dict | None:
    for u in st.all("users"):
        p = u.get("public") or {}
        if p.get("handle") == handle.lower() and p.get("on") and not p.get("hidden") and not u.get("blocked"):
            return p | {"name": u["name"]}
    return None


def set_mentor(st: Store, uid: str, on: bool) -> str:
    token = secrets.token_urlsafe(18) if on else ""
    st.update("users", uid, mentor=token)
    return token


def mentor_view(st: Store, token: str) -> dict | None:
    if len(token) < 20:
        return None
    u = next((x for x in st.all("users") if x.get("mentor") and secrets.compare_digest(x["mentor"], token) and not x.get("blocked")), None)
    return {"name": u["name"], "ws": workspace(st, u["id"])} if u else None


# ------------------------------------------------------------------ feedback and admin
def add_feedback(st: Store, uid: str, text: str, rating, lang: str) -> None:
    t = clean(text, 1000)
    if len(t) < 5:
        raise Problem("err_short")
    r = int(rating) if str(rating).isdigit() and 1 <= int(rating) <= 5 else 0
    st.insert("feedback", {"uid": uid, "text": t, "rating": r, "lang": lang, "created": now(), "open": True})


def admin_view(st: Store) -> dict:
    rows = st.all("outcomes")
    w = weights(st)
    by_stream = {s: (st.get("meta", f"bench_{s}") or {}).get("n", 0) for s in content.STREAMS}
    return {"users": st.count("users"), "outcomes": len(rows), "weights": w, "eval": model.evaluate(rows, w), "can": model.can_retrain(rows), "need": config.RETRAIN_MIN,
            "need_class": config.RETRAIN_MIN_CLASS, "by_stream": by_stream, "feedback": sorted((f for f in st.all("feedback") if f.get("open")), key=lambda f: f["created"], reverse=True)[:50],
            "public": [{"id": u["id"], "name": u["name"], **u["public"]} for u in st.all("users") if (u.get("public") or {}).get("on")], "last": st.get("meta", "weights")}


def hide_public(st: Store, uid: str, hidden: bool) -> None:
    u = st.get("users", uid)
    if not u or not u.get("public"):
        raise Problem("err_missing")
    st.update("users", uid, public=u["public"] | {"hidden": hidden})


def streak(days: list[str], today: date) -> int:
    have = set(days)
    d, n = today, 0
    if d.isoformat() not in have:
        d = date.fromordinal(d.toordinal() - 1)
    while d.isoformat() in have:
        n += 1
        d = date.fromordinal(d.toordinal() - 1)
    return n
