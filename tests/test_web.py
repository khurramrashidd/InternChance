import io
import json
import re

import pytest
from conftest import PROFILE, FakeRef

from internchance import config, content, model
from internchance import services as sv
from internchance.guard import UsageGuard
from internchance.store import FirestoreBackend, Store
from internchance.web import PUBLIC_PAGES

NOTE = {k: v for k, v in zip(("en", "hi", "ur"), content.NOT_A_GUARANTEE, strict=True)}


@pytest.mark.parametrize("lang", ["en", "hi", "ur"])
def test_every_page(web, lang):
    for p in PUBLIC_PAGES + ["/login", "/practice/mock?seed=abc", "/offline"]:
        html = web.text(p + ("&" if "?" in p else "?") + "lang=" + lang)
        assert f'<html lang="{lang}" dir="{"rtl" if lang == "ur" else "ltr"}">' in html
        assert NOTE[lang] in html, p  # the notice is on every page
        assert "Undefined" not in html and "{{" not in html
        assert len(re.findall(r"<h1", html)) == 1, p


@pytest.mark.parametrize("lang", ["en", "hi", "ur"])
def test_score_tool(web, lang):
    j = web.do("score", lang, **PROFILE).get_json()
    assert j["ok"] and 1 <= j["chance"] <= 99 and j["html"].count(NOTE[lang]) >= 2
    token = re.search(r"/s/([\w.-]+?)\.png", j["html"]).group(1)
    page = web.text(f"/s/{token}?lang={lang}")
    assert NOTE[lang] in page and "noindex" in page
    r = web.c.get(f"/s/{token}.png?lang={lang}")
    assert r.mimetype == "image/png" and len(r.data) > 5000
    assert web.c.get(f"/s/{token}x").status_code == 404
    w = web.do("whatif", lang, **{**PROFILE, "projects": "6"}).get_json()
    assert w["chance"] > j["chance"]
    r = web.post(f"/report.pdf?lang={lang}", **PROFILE, role="software", skills="python")
    assert r.mimetype == "application/pdf" and r.data.startswith(b"%PDF")


def test_score_needs_cgpa_and_csrf(web):
    assert web.do("score", stream="tech").status_code == 400
    assert web.c.post("/do/score", data=PROFILE).status_code == 400
    assert web.c.post("/do/score", data={**PROFILE, "csrf": "-"}).status_code == 400


@pytest.mark.parametrize("lang", ["en", "hi", "ur"])
def test_every_tool(web, lang):
    letter = {"name": "Asha", "company": "Acme", "role": "Data", "study": "B.Sc", "proof": "a survey"}
    calls = {
        "analyse": PROFILE, "rewrite": {"lines": "Worked on a website\nHelped the team", "role": "Web"}, "linkedin": letter, "intro": letter, "brief": {"company": "Acme", "role": "Data"},
        "interview": {"stream": "law"}, "mark": {"question": "Q", "answer": "I built a small tool last year and it helped people", "seconds": "9"}, "more": {"section": "cs"}, "roadmap": {"role": "bio", "skills": "PCR", "weeks": "5", "hours": "4"},
        "ideas": {"stream": "design", "level": "hard"}, "offer": {"text": "Pay registration fee Rs 500 on WhatsApp now please"}, "compare": {"name_1": "A", "stipend_1": "9000", "name_2": "B"}, "pmis": {"age": "21", "study": "final"},
    }
    for k in ("cover", "cold", "referral", "alumni", "followup", "thanks"):
        assert web.do("letter", lang, kind=k, **letter).get_json()["ok"]
    for tool, data in calls.items():
        r = web.do(tool, lang, **data)
        assert r.status_code == 200 and r.get_json()["ok"] and len(r.get_json()["html"]) > 80, (tool, r.get_data(as_text=True)[:200])
        assert "{{" not in r.get_json()["html"]


def test_lookups_offline_say_so(web):
    for tool, data in (("github", {"user": "octocat"}), ("issues", {"language": "Python"})):
        r = web.do(tool, **data)
        assert r.status_code == 400 and "off" in r.get_json()["error"]
    assert web.do("coding", codeforces="tourist").get_json()["ok"]
    assert web.do("coding").status_code == 400


def test_resume_upload(web):
    from internchance import pdf
    from internchance import resume as rs

    d = dict.fromkeys(("phone", "place", "linkedin", "github", "summary"), "") | {"name": "Asha <b>", "email": "a@b.com", "skills": "Python, SQL", "certs": [], "extra": [], "education": rs.blocks("B.Tech | 2027\nCGPA 8.1/10"), "experience": [],
                                                                                    "projects": rs.blocks("Bus map | 2026\nBuilt a map used by 300 students")}
    r = web.do("resume", file=(io.BytesIO(pdf.resume(d)), "cv.pdf"), jd="Python Docker")
    j = r.get_json()
    assert j["profile"]["cgpa"] == 8.1 and "Python" in j["profile"]["skills"] and "match" in j["profile"] and "<b>" not in re.findall(r"Asha[^<]{0,3}(<b>)?", j["html"])[0]
    assert web.do("resume", file=(io.BytesIO(b"nope"), "cv.pdf")).status_code == 400
    assert web.do("resume", text="short").status_code == 400
    r = web.post("/resume/builder.pdf", name="आशा वर्मा", skills="Python", projects="X | 2026\nBuilt Y")
    assert r.data.startswith(b"%PDF") and r.headers["Content-Disposition"].endswith('Resume.pdf"')


def test_campus_file_is_scored_not_stored(web, store):
    csv = web.c.get("/campus/sample.csv").data
    j = web.do("campus", file=(io.BytesIO(csv), "c.csv")).get_json()
    assert j["ok"] and "Sample Student A" in j["csv"] and "only a calculation" in j["csv"]
    assert "Sample Student" not in json.dumps({c: store.all(c) for c in ("users", "outcomes", "feedback", "meta")})
    assert web.do("campus", file=(io.BytesIO(b"x,y\n1,2"), "c.csv")).status_code == 400


def test_practice_grading(web):
    html = web.text("/practice")
    ids = re.findall(r'name="ids" value="([^"]+)"', html)
    assert len(ids) == 5 and '"ans"' not in html
    r = web.c.post("/do/grade", data={"ids": ids, **{f"a_{i}": "0" for i in ids}}, headers={"X-CSRF": web.csrf}).get_json()
    assert r["total"] == 5 and 0 <= r["right"] <= 5
    assert len(re.findall(r'name="ids"', web.text("/practice/mock?seed=z1"))) == 15
    assert web.c.get("/practice/mock").status_code == 302


def test_chat_and_crisis(web):
    post = lambda m: web.c.post("/do/chat", json={"message": m, "history": [{"who": "you", "text": "hi"}, "bad"]}, headers={"X-CSRF": web.csrf}).get_json()  # noqa: E731
    assert "ATS" in post("How do I improve my resume?")["html"]
    j = post("I want to end my life")
    assert j["crisis"] and "14416" in j["html"]
    assert not post("")["ok"]


def test_calendar_downloads(web):
    assert b"GSoC" in web.c.get("/programs.ics").data or b"Summer of Code" in web.c.get("/programs.ics").data
    r = web.post("/deadlines.ics", rows=json.dumps([{"title": "Acme", "date": "2027-02-01", "url": "javascript:alert(1)"}, {"title": "bad", "date": "x"}, 5]))
    assert b"SUMMARY:Acme" in r.data and b"javascript" not in r.data and r.data.count(b"BEGIN:VEVENT") == 1


# ------------------------------------------------------------------ addresses of the first version
def test_first_version_addresses(web):
    old = {"stream": "tech", "cgpa": "8.5", "field1": "300", "field2": "4", "field3": "2", "field4": "3"}
    j = web.c.post("/predict", json=old).get_json()
    assert set(j) >= {"shortlisted", "probability"} and "not a guarantee" in j["note"]
    assert j["probability"] > web.c.post("/predict", json={**old, "field1": "10"}).get_json()["probability"]
    assert web.c.post("/predict", json={}).status_code == 400
    assert "<ul>" in web.c.post("/analyze", json=old).get_json()["analysis"]
    assert web.c.post("/chat", json={"message": "resume help"}).get_json()["response"]
    r = web.c.post("/find_jobs", json={"query": "x"})
    assert r.status_code == 410 and r.get_json()["jobs"] == []


def test_json_api(web):
    j = web.c.post("/api/score", json={"cgpa": 8, "projects": 2}).get_json()
    assert j["ok"] and j["note"] == NOTE["en"]
    assert web.c.post("/api/score", json=[1]).status_code == 400
    assert web.c.post("/api/ats", json={"resume": "Python developer " * 10, "job": "Python"}).get_json()["ok"]
    assert web.c.post("/api/offer-check", json={"text": "pay a security deposit of Rs 2000"}).get_json()["level"] == "high"
    assert len(web.c.get("/api/programs").get_json()["programs"]) == len(content.PROGRAMS)
    assert len(web.c.get("/api/practice?section=dsa").get_json()["questions"]) == 5
    assert web.c.get("/api/health").headers["Access-Control-Allow-Origin"] == "*"


def test_limits(store):
    from conftest import Browser

    from internchance import create_app

    app = create_app({"TESTING": True, "STORE": store, "GUARD": UsageGuard(limits={"data": 1, "calc": 3})})
    b = Browser(app)
    assert b.do("github", user="a").status_code == 400 and b.do("github", user="a").status_code == 429
    codes = [b.do("offer", text="a normal looking message here").status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]


# ------------------------------------------------------------------ accounts
def test_sign_in_is_off_without_firebase(web, monkeypatch):
    assert "not switched on" in web.text("/login")
    assert web.c.post("/auth/google", json={"token": "x"}, headers={"X-CSRF": web.csrf}).status_code == 400
    assert web.post("/auth/dev", **{"as": "admin"}).status_code == 404
    monkeypatch.setenv("INTERNCHANCE_DEV_LOGIN", "1")
    monkeypatch.setenv("RENDER", "true")
    assert web.post("/auth/dev", **{"as": "admin"}).status_code == 404  # never on Render
    monkeypatch.delenv("RENDER")
    assert web.post("/auth/dev", **{"as": "admin"}).headers["Location"] == "/admin"


def test_google_sign_in_stores_no_email(web, store, monkeypatch):
    from internchance import web as w

    monkeypatch.setattr(config, "firebase_service_account", lambda: {"type": "service_account"})
    monkeypatch.setattr(w, "verify_google_token", lambda t: {"uid": "G", "name": "Asha", "email": "asha@example.com", "email_verified": True})
    j = web.c.post("/auth/google", json={"token": "ok", "next": "//evil.com"}, headers={"X-CSRF": web.csrf}).get_json()
    assert j == {"ok": True, "next": "/account"}
    assert "asha@example.com" not in json.dumps(store.all("users")) and not store.all("users")[0]["admin"]
    assert web.c.get("/account").status_code == 200


def test_workspace_is_cleaned_and_private(login, web):
    b = login()
    ws = {"apps": [{"id": "1", "company": "Acme", "status": "applied", "url": "javascript:x", "evil": 1}, "bad"], "profile": {**PROFILE, "x": "y"}, "scores": [{"date": "2026-12-23", "chance": 31.5, "stream": "tech"}], "junk": [1], "updated": "2026-12-23T10:00:00Z"}
    assert b.c.post("/me/workspace", json=ws, headers={"X-CSRF": b.csrf}).get_json()["ok"]
    got = b.c.get("/me/workspace").get_json()["ws"]
    assert got["apps"] == [{"id": "1", "company": "Acme", "status": "applied", "url": ""}] and "junk" not in got and "x" not in got["profile"]
    assert web.c.get("/me/workspace").status_code == 401
    assert b.c.post("/me/workspace", json=ws).status_code == 400  # no CSRF header
    big = {"log": [{"id": str(i), "note": "x" * 300} for i in range(400)]}
    assert b.c.post("/me/workspace", json=big, headers={"X-CSRF": b.csrf}).status_code == 400
    assert web.c.get("/account").status_code == 302


def test_mentor_link_hides_companies(login, web):
    b = login()
    b.c.post("/me/workspace", json={"apps": [{"id": "1", "company": "SecretCo", "status": "applied", "note": "private"}], "goals": [{"id": "g", "text": "Solve ten", "target": 10, "done": 4}], "profile": PROFILE}, headers={"X-CSRF": b.csrf})
    b.post("/account/mentor", on="1")
    url = re.search(r"/m/[\w-]+", b.text("/account")).group()
    page = web.text(url)
    assert "SecretCo" not in page and "private" not in page and "Solve ten: 4/10" in page and NOTE["en"] in page and "noindex" in page
    b.post("/account/mentor", on="0")
    assert web.c.get(url).status_code == 404 and web.c.get("/m/x").status_code == 404


def test_public_page_rules(login, web, store):
    b = login()
    data = {"handle": "asha-verma", "headline": "Builds web apps", "about": "Hi", "skills": "Python, SQL", "projects": "Bus map | Live map | example.org/x\nBad | x | javascript:alert(1)", "github": "github.com/asha", "on": "1"}
    b.post("/account/public", **data)
    assert web.c.get("/u/asha-verma").status_code == 404  # age box not ticked
    b.post("/account/public", **data, adult="1", show_score="1")
    page = web.text("/u/asha-verma")
    assert 'href="https://example.org/x"' in page and "javascript" not in page and "Python" in page
    b.post("/account/public", **{**data, "about": "Call 98765 43210"}, adult="1")
    assert "98765" not in web.text("/u/asha-verma")
    c = login("g2", "Other")
    c.post("/account/public", **data, adult="1")
    assert not (store.get("users", c.uid).get("public") or {}).get("on")
    a = login("boss", "Boss", admin=True)
    a.post("/admin/hide", id=b.uid, hidden="1")
    assert web.c.get("/u/asha-verma").status_code == 404
    b.post("/account/public", **data, adult="1")
    assert web.c.get("/u/asha-verma").status_code == 404  # saving again does not undo the admin


def test_outcomes_need_consent_and_can_be_deleted(login, store):
    b = login()
    b.post("/account/outcome", **PROFILE, shortlisted="yes")
    assert store.count("outcomes") == 0
    b.post("/account/outcome", **PROFILE, shortlisted="yes", consent="1")
    o = store.all("outcomes")[0]
    assert o["shortlisted"] is True and o["values"]["level"] == 3.0
    login("g2").post("/account/outcome-delete", id=o["id"])
    assert store.count("outcomes") == 1  # not yours
    assert "reported_results" in b.c.get("/me/export.json").get_json()
    b.post("/account/delete")
    assert store.count("outcomes") == 0 and store.get("users", b.uid) is None and b.c.get("/account").status_code == 302


def test_admin_retrain(login, store):
    from test_core import fake_reports

    assert login("g9").c.get("/admin").status_code == 403
    a = login("boss", "Boss", admin=True)
    assert "Needs 200 reports" in a.text("/admin")
    with pytest.raises(sv.Problem, match="err_few_reports"):
        sv.retrain(store)
    for r in fake_reports(260):
        store.insert("outcomes", {"uid": "u", "stream": "tech", "values": r["values"], "shortlisted": r["shortlisted"], "score": 1, "created": "2026-12-23"}, r["id"])
    before = sv.weights(store).kind
    r = a.post("/admin/retrain")
    assert r.status_code == 302 and before == "synthetic-base" and sv.weights(store).kind == "real-outcomes"
    assert "real-outcomes" in a.text("/admin") and content.WHY_NOT_REAL[0] in a.do("score", **PROFILE).get_json()["html"]
    a.post("/admin/reset")
    assert sv.weights(store).kind == "synthetic-base"


def test_benchmark_waits_for_enough_scores(web, store):
    assert not sv.benchmark(store, "tech", 50)["ready"]
    for i in range(60):
        sv.add_to_benchmark(store, "tech", i % 40)
    b = sv.benchmark(store, "tech", 95)
    assert b["ready"] and b["n"] == 60 and b["percentile"] == 99
    n = store.get("meta", "bench_tech")["n"]
    web.do("score", **PROFILE)
    web.do("score", **PROFILE)
    assert store.get("meta", "bench_tech")["n"] == n + 1  # one count per visitor


def test_feedback(web, login, store):
    web.post("/feedback", text="Great tool", rating="5", back="/feedback")
    a = login("boss", "Boss", admin=True)
    assert "Great tool" in a.text("/admin")
    a.post("/admin/feedback", id=store.all("feedback")[0]["id"])
    assert "Great tool" not in a.text("/admin")


def test_firestore_layout():
    db = {}
    st = Store(FirestoreBackend(FakeRef(db), "internchance"))
    u = sv.sign_in(st, "g", "A", "a@b.c", True, set())
    sv.save_workspace(st, u["id"], {"profile": {"cgpa": "8"}})
    assert all(k[:2] == ("apps", "internchance") for k in db)
    again = Store(FirestoreBackend(FakeRef(db), "internchance"))
    assert again.get("users", u["id"])["name"] == "A" and sv.workspace(again, u["id"])["profile"]["cgpa"] == "8"
    sv.delete_account(again, u["id"])
    assert not db


def test_security_headers_and_pwa(web, login):
    r = web.c.get("/")
    assert r.headers["X-Content-Type-Options"] == "nosniff" and "microphone=(self)" in r.headers["Permissions-Policy"]
    assert "no-store" in login().c.get("/").headers["Cache-Control"]
    assert web.c.get("/manifest.webmanifest").get_json(force=True)["short_name"] == "InternChance"
    assert "__" not in re.sub(r"__proto__", "", web.c.get("/sw.js").get_data(as_text=True))
    assert web.c.get("/nope").status_code == 404
    assert model.BASE["label_formula"].replace(">", "&gt;") in web.text("/about")
