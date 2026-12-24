import json
import random
from datetime import date

import httpx
import pytest

from internchance import ai, checks, config, content, llm, lookups, md, model, pdf, practice
from internchance import resume as rs

RESUME = """ASHA VERMA
Pune | asha@example.com | +91 98765 43210 | github.com/ashav
EDUCATION
B.Tech Computer Science, ABC College 2023 - 2027 CGPA: 8.4/10
SKILLS
Python, SQL, Flask, HTML, CSS, React.js, Git
PROJECTS
Campus Bus Tracker | 2025
• Built a live bus map with Flask and React used by 300 students
• Worked on the database
EXPERIENCE
Web Intern, XYZ Labs | May 2025 - Jul 2025
• Reduced page load time by 40% by caching queries
CERTIFICATIONS
• NPTEL Python
ACHIEVEMENTS
• Won 2nd place in Smart India Hackathon 2025, solved 250+ DSA problems
"""


# ------------------------------------------------------------------ model
def test_dataset_label_is_the_documented_formula():
    rows = (config.ROOT / "data" / "internship_data.csv").read_text().splitlines()[1:]
    assert len(rows) == 5000
    for r in rows:
        g, d, p, h, c, y = map(float, r.split(","))
        assert (0.30 * g + 0.25 * d + 0.20 * p + 0.15 * h + 0.10 * c > 5.0) == bool(y)


def test_score_is_explained_and_never_certain():
    s = model.score({"cgpa": 10, "dsa_solved": 5000, "projects": 60, "events": 9, "certs": 9, "internships": 9, "resume": 100, "match": 100, "referral": 1})
    assert s.chance == 99.0
    assert model.score({"cgpa": 0, "level": 1, "projects": 0, "events": 0, "certs": 0}).chance >= 1
    s = model.score({"cgpa": 8.4, "dsa_solved": 220, "projects": 3})
    assert s.values == {"level": 3.0, "cgpa": 8.4, "projects": 3.0}
    assert {p["name"] for p in s.parts} == set(s.values)
    assert s.steps == sorted(s.steps, key=lambda x: -x["gain"]) and all(x["gain"] > 0 for x in s.steps)


def test_better_inputs_never_lower_the_score_and_empty_extras_are_neutral():
    base = {"cgpa": 7.5, "level": 3, "projects": 2, "events": 1, "certs": 1}
    b = model.chance(model.clean(base), model.base_weights())
    for name in model.FEATURES:
        lo, hi = model.RANGES[name]
        assert model.score({**base, name: hi}).chance >= model.score({**base, name: lo}).chance
    assert model.chance(model.clean({**base, "resume": "", "tier1": "", "referral": None}), model.base_weights()) == b
    assert model.score({**base, "tier1": 0}).chance == model.score(base).chance  # no penalty for other colleges


def test_dsa_count_is_mapped_to_the_training_scale_and_percent_cgpa_is_read():
    assert [model.dsa_level(n) for n in (0, 49, 50, 150, 300, 500, 9999)] == [1, 1, 2, 3, 4, 5, 5]
    assert model.clean({"cgpa": "84"})["cgpa"] == 8.4
    assert model.clean({"cgpa": "nan", "projects": "x"}) == {}


def fake_reports(n, seed=1):
    r = random.Random(seed)
    rows = []
    for i in range(n):
        v = {"cgpa": r.uniform(6, 9.8), "level": r.randint(1, 5), "projects": r.randint(0, 6), "events": r.randint(0, 4), "certs": r.randint(0, 5), "internships": r.randint(0, 3)}
        rows.append({"id": f"r{i}", "values": v, "shortlisted": r.random() < model.sigmoid(1.5 * (v["internships"] - 1.4) + 0.5 * (v["cgpa"] - 8))})
    return rows


def test_retraining_learns_from_reports_but_keeps_unseen_weights():
    base, rows = model.base_weights(), fake_reports(500)
    new = model.fit(rows, base)
    test = fake_reports(400, seed=2)
    assert model.evaluate(test, new)["brier"] < model.evaluate(test, base)["brier"]
    assert new.w["internships"] > base.w["internships"] and abs(new.w["portfolio"] - base.w["portfolio"]) < 1e-6
    assert not model.can_retrain(rows[:100]) and model.can_retrain(rows)
    assert not model.can_retrain([{**r, "shortlisted": True} for r in rows])


# ------------------------------------------------------------------ resume
def test_resume_parse_and_ats():
    p = rs.parse(RESUME)
    assert p["cgpa"] == 8.4 and p["dsa_solved"] == 250 and p["internships"] == 1 and p["github"] == "ashav"
    assert {"Python", "SQL", "React", "Flask"} <= set(p["skills"]) and "Java" not in p["skills"]
    a = rs.ats(RESUME, "Python backend intern with Django, PostgreSQL, Docker and Git. Backend services.")
    assert a["found"] == ["Python", "Git", "SQL"] and {"Docker", "Django"} <= set(a["missing"])
    assert a["score"] > rs.ats("hello " * 30, "Python Django Docker")["score"]
    assert a["weak_lines"] and all("NPTEL" not in x for x in a["weak_lines"])
    six = rs.six_seconds(RESUME)
    assert six["top"][0] == "ASHA VERMA" and six["link_early"]


def test_java_is_not_javascript():
    assert rs.find_skills("I know JavaScript") == ["JavaScript"]
    assert "Java" in rs.find_skills("Java, C++ and SQL") and "C++" in rs.find_skills("Java, C++ and SQL")


def test_pdf_reading_round_trip_and_bad_files():
    d = {k: "" for k in ("phone", "email", "place", "linkedin", "github", "summary")} | {"name": "Asha Verma", "skills": "Python, SQL, Flask", "certs": ["NPTEL Python"], "extra": []}
    d |= {"education": rs.blocks("B.Tech CSE, ABC College | 2023 - 2027\nCGPA 8.4/10"), "experience": [], "projects": rs.blocks("Bus Tracker | 2026\nBuilt a live map used by 300 students\n\nNotes App | 2025\nDeveloped search")}
    text = rs.read_pdf(pdf.resume(d))
    p = rs.parse(text)
    assert "Asha Verma" in text and p["cgpa"] == 8.4 and p["projects"] == 2 and "Flask" in p["skills"]
    for bad, key in ((b"hello", "not_pdf"), (b"%PDF-1.4 broken", "not_pdf"), (b"%PDF" + b"0" * (rs.MAX_BYTES + 1), "too_big")):
        with pytest.raises(rs.ResumeError, match=key):
            rs.read_pdf(bad)


# ------------------------------------------------------------------ checks
@pytest.mark.parametrize("text,level,flag", [
    ("Congratulations! Pay registration fee Rs 999 (refundable) to confirm.", "high", "fee"),
    ("You are selected without interview! Pay registration fee Rs 999.", "high", "fee"),
    ("Selected without any interview, pay the training fee Rs 500 today", "high", "fee"),
    ("We do not charge any kind of registration fee. Two rounds of interview.", "low", None),
    ("Send your Aadhaar and OTP to confirm the seat.", "high", "bank"),
    ("Like YouTube videos and earn Rs 3000 per day from home.", "high", "tasks"),
    ("Contact HR on WhatsApp only. Limited time.", "medium", "chat_only"),
    ("Python intern, Rs 15,000 per month, two interview rounds. There is no registration fee. careers@acme.com", "low", None),
    ("We never ask for any security deposit from interns. Apply on our website.", "low", None),
])
def test_offer_check(text, level, flag):
    r = checks.check_offer(text)
    assert r["level"] == level, r
    assert flag is None or flag in {f["key"] for f in r["flags"]}


def test_pmis_rules():
    ok = checks.pmis(21, "none", False, False, False, False, False, False)
    assert ok["ok"] and not ok["ask"]
    assert checks.pmis(20, "final", False, False, False, False, False, False)["ask"]
    for args in ((17, "none"), (26, "none"), (20, "full"), (20, "school"), ("", "none")):
        assert not checks.pmis(*args, False, False, False, False, False, False)["ok"]
    for i in range(6):
        assert not checks.pmis(21, "none", *[j == i for j in range(6)])["ok"]


def test_roadmap_covers_weeks_and_uses_aliases():
    for role in content.ROLES:
        r = checks.roadmap(role, [], 8, 8)
        assert len(r["plan"]) == 8 and r["match"] == 0 and r["plan"][-1]["kind"] == "apply" and r["plan"][-2]["kind"] == "project"
    r = checks.roadmap("software", ["mysql", "GitHub"], 2, 2)
    assert {"SQL", "Git"} <= set(r["found"]) and r["match"] > 0
    assert checks.roadmap("web", content.ROLES["web"]["skills"], 8, 8)["match"] == 100


def test_compare_offers_counts_living_costs():
    rows = checks.compare_offers([{"name": "City", "stipend": "20000", "cost": "18000"}, {"name": "Home", "stipend": "8000", "cost": "0"}, {"name": ""}])
    assert [r["name"] for r in rows] == ["Home", "City"] and rows[1]["left"] == 2000


def test_calendar_file():
    s = checks.ics([{"title": "Apply; now, " + "आवेदन " * 20, "date": date(2027, 3, 30), "url": "https://x.org"}])
    assert "DTSTART;VALUE=DATE:20270330" in s and "DTEND;VALUE=DATE:20270331" in s and "Apply\\; now\\," in s
    assert all(len(ln.encode()) <= 75 for ln in s.split("\r\n"))


def test_class_scores_and_safe_csv():
    r = checks.class_scores(b"Name,CGPA,DSA solved,projects\n=HYPERLINK(1),8.2,200,3\nBilal,7.1,20,1\nNo Mark,,3,3\n", model.base_weights())
    assert len(r["rows"]) == 2 and r["skipped"] == 1 and "'=HYPERLINK(1)" in checks.class_csv(r)
    assert content.NOT_A_GUARANTEE[0] in checks.class_csv(r)
    with pytest.raises(ValueError):
        checks.class_scores(b"a,b\n1,2\n", model.base_weights())


# ------------------------------------------------------------------ practice
def test_generated_questions_are_valid():
    for kind in practice.KINDS:
        for seed in range(1, 400):
            q = practice.question(f"a:{kind}:{seed}")
            assert len(set(q["opts"])) == 4 and 0 <= q["ans"] < 4, q
            assert not any("-" in o for o in q["opts"]), q


def test_bank_ids_are_checked_and_daily_is_stable():
    d = date(2026, 12, 23)
    assert practice.daily(d) == practice.daily(d) != practice.daily(date(2026, 12, 24)) and len(set(practice.daily(d))) == 5
    for bad in ("", "a:none:1", "b:999", "x:1", "a:percent:abc"):
        assert practice.question(bad) is None
    ids = practice.daily(d)
    right = {i: str(practice.question(i)["ans"]) for i in ids}
    assert practice.grade(ids, right)["percent"] == 100 and practice.grade(ids, {})["right"] == 0
    assert "ans" not in practice.public(practice.question(ids[0]))


# ------------------------------------------------------------------ content in three languages
def walk(x, path=""):
    if isinstance(x, tuple) and len(x) == 3 and all(isinstance(i, str) for i in x):
        yield path, x
    elif isinstance(x, dict):
        for k, v in x.items():
            yield from walk(v, f"{path}.{k}")
    elif isinstance(x, list | tuple):
        for i, v in enumerate(x):
            yield from walk(v, f"{path}[{i}]")


def test_every_text_has_hindi_and_urdu():
    from internchance import web

    n = 0
    for mod in (content, checks, ai, web):
        for name, val in vars(mod).items():
            if name.isupper() and name not in ("IDEAS", "COURSES", "LANGS", "SECTIONS"):
                for path, (en, hi, ur) in walk(val, name):
                    n += 1
                    assert en and hi and ur, path
                    if len(en) > 12 and "CAD" not in en:
                        assert any("\u0900" <= c <= "\u097f" for c in hi), path
                        assert any("\u0600" <= c <= "\u06ff" for c in ur), path
    assert n > 250


# ------------------------------------------------------------------ AI chain and built-in answers
def test_builtin_answers_and_crisis():
    s = model.score({"cgpa": 8, "projects": 1})
    for lang in ("en", "hi", "ur"):
        assert len(ai.analyse("tech", s, lang).text) > 60
        a = ai.chat("I got rejected again and I want to die", None, lang)
        assert a.crisis and "14416" in a.text and "112" in a.text
        assert "14416" in ai.rewrite(["no reason to live"], "x", lang).text
    for q in ("मैं जीना नहीं चाहता", "خودکشی کرنا چاہتا ہوں", "main marna chahta hu"):
        assert ai.chat(q).crisis
    assert not ai.chat("This deadline is killing me, help with my resume").crisis
    assert "[" in ai.letter("cover", {}).text and "Subject:" in ai.letter("cold", {"role": "Data"}).text


def test_marks_reward_structure():
    weak = ai.mark_answer("I am a hard worker basically and I like basically everything you know like a lot")
    good = ai.mark_answer("Last year during our college fest the ticket queue was very long. I built a small web page with Flask so people could book from their phones. I tested it with ten friends and fixed two bugs. "
                          "As a result 400 students booked online and the queue became short. I learnt to test early.", 30)
    assert good["score"] >= 90 > 50 > weak["score"] and good["wpm"] > 100


def test_ai_order_and_gemini_key_rotation(monkeypatch):
    monkeypatch.setattr(config, "ai_offline", lambda: False)
    monkeypatch.setenv("GEMINI_API_KEY", "k1")
    monkeypatch.setenv("GEMINI_API_KEY_2", "k2")
    monkeypatch.setitem(llm._gemini_model, "id", "gemini-test")
    llm._gemini_next[0] = 0
    seen = []

    def handler(req):
        seen.append(req.headers["x-goog-api-key"])
        return httpx.Response(429, json={"error": {"message": "quota"}}) if seen[-1] == "k1" else httpx.Response(200, json={"candidates": [{"content": {"parts": [{"text": "hello from gemini"}]}}]})
    assert llm.gemini_chat("s", "u", 50, httpx.MockTransport(handler)) == "hello from gemini" and seen == ["k1", "k2"]
    llm.gemini_chat("s", "u", 50, httpx.MockTransport(handler))
    assert seen[-1] == "k2" and len(seen) == 3  # stays on the key that works

    calls = []

    def maker(name, reply):
        def fn(system, user, n, transport=None):
            calls.append(name)
            if isinstance(reply, Exception):
                raise reply
            return reply
        return fn
    long = "This is a useful answer for the student with enough words."
    for name, reply in (("pollinations", RuntimeError("down")), ("cloudflare", llm.Skip("no key")), ("groq", llm.Skip("no key")), ("gemini", "short"), ("openrouter", long)):
        monkeypatch.setitem(llm.PROVIDERS, name, maker(name, reply))
    a = ai.ask("t", "d", "fallback")
    assert a.provider == "openrouter" and a.text == long and calls == llm.ORDER
    monkeypatch.setitem(llm.PROVIDERS, "openrouter", maker("openrouter", RuntimeError("down")))
    assert ai.ask("t", "d", "fallback").text == "fallback"
    calls.clear()
    assert ai.ask("t", "d", "fallback", use_ai=False).text == "fallback" and not calls


def test_wrong_language_reply_is_refused():
    assert not ai.lang_ok("This is English only", "hi") and ai.lang_ok("यह हिंदी में है", "hi") and ai.lang_ok("یہ اردو ہے", "ur")


def test_markdown_is_safe():
    h = str(md.render("**Hi** <script>x</script>\n- a\n- b\n\n# T\n1. c"))
    assert "<script>" not in h and "<b>Hi</b>" in h and "<ul><li>a</li><li>b</li></ul>" in h


# ------------------------------------------------------------------ public profile lookups (recorded shapes)
def test_github_grade():
    def handler(req):
        if req.url.path.endswith("/repos"):
            return httpx.Response(200, json=[{"name": f"r{i}", "fork": i == 5, "language": ["Python", "Dart"][i % 2], "pushed_at": "2099-01-01T00:00:00Z", "description": "x", "homepage": "https://x.org" if i == 0 else "",
                                              "stargazers_count": 1, "html_url": "https://github.com/a/r"} for i in range(6)])
        return httpx.Response(200, json={"login": "a", "name": "A", "bio": "hi", "followers": 2})
    r = lookups.github("https://github.com/a/", httpx.MockTransport(handler))
    assert r["own"] == 5 and r["score"] == 95 and r["level"] == 2 and r["langs"][0] == ("Python", 3)
    for code, key in ((404, "not_found"), (403, "busy"), (500, "unavailable")):
        with pytest.raises(lookups.LookupFailed, match=key):
            lookups.github("a", httpx.MockTransport(lambda _, c=code: httpx.Response(c, json={})))
    with pytest.raises(lookups.LookupFailed, match="bad_name"):
        lookups.github("a b/../c?d")


def test_codeforces_and_leetcode():
    def cf(req):
        if "user.info" in req.url.path:
            return httpx.Response(200, json={"status": "OK", "result": [{"handle": "tourist", "rating": 3500, "rank": "legendary"}]})
        sub = lambda c, i, v: {"verdict": v, "problem": {"contestId": c, "index": i}}  # noqa: E731
        return httpx.Response(200, json={"status": "OK", "result": [sub(1, "A", "OK"), sub(1, "A", "OK"), sub(2, "B", "OK"), sub(3, "C", "WRONG_ANSWER")]})
    assert lookups.codeforces("tourist", httpx.MockTransport(cf))["solved"] == 2
    with pytest.raises(lookups.LookupFailed, match="not_found"):
        lookups.codeforces("zz", httpx.MockTransport(lambda _: httpx.Response(400, json={"status": "FAILED", "comment": "handles: User with handle zz not found"})))
    assert lookups.typed_count(" 210 ")["solved"] == 210
    for bad in ("abc", "", "99999", "-4"):
        with pytest.raises(lookups.LookupFailed, match="bad_name"):
            lookups.typed_count(bad)


def test_first_issues():
    seen = {}

    def handler(req):
        seen["q"] = req.url.params["q"]
        return httpx.Response(200, json={"items": [{"title": "Fix docs", "html_url": "https://github.com/o/r/issues/1", "repository_url": "https://api.github.com/repos/o/r", "comments": 0, "created_at": "2026-12-01T00:00:00Z"}]})
    assert lookups.first_issues("C++", 'docs" x', httpx.MockTransport(handler))[0]["repo"] == "o/r"
    assert 'language:"C++"' in seen["q"] and seen["q"].count('"') == 4


# ------------------------------------------------------------------ files
def test_pdf_and_picture_in_three_languages():
    s = model.score({"cgpa": 8, "dsa_solved": 200, "projects": 2, "communication": 4, "resume": 70})
    plan = checks.roadmap("data", ["sql"], 8, 8)["plan"]
    for lang in ("en", "hi", "ur"):
        b = pdf.report("Asha", "tech", s, ai.field_labels("tech", lang), "note", lang, plan, "Data", "70")
        assert b.startswith(b"%PDF")
        assert pdf.card(s.chance, s.band, "tech", lang).startswith(b"\x89PNG")
    text = rs.read_pdf(pdf.report("Asha", "tech", s, ai.field_labels("tech", "en"), "note", "en"))
    assert text.count("only a calculation, not a guarantee") == 2 and "150+" in text


def test_model_file_is_honest():
    b = json.loads((config.ROOT / "data" / "model.json").read_text())
    assert "synthetic" in b["trained_on"] and b["label_formula_match"] == 1.0 and len(b["metrics"]) == 3
