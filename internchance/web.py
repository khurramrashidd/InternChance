"""Flask app for InternChance: pages, tools and the JSON API.

Tools work the same way everywhere: a form posts to /do/<tool> and gets back a small piece of
HTML in the person's language. The first version's addresses still answer: / (dashboard),
/predict, /analyze and /chat with the same JSON. /find_jobs is retired, because its listings
were invented by an AI."""

from __future__ import annotations

import hashlib
import json
import random
import re
import secrets
from datetime import date, datetime, timedelta
from functools import wraps
from urllib.parse import quote

from flask import Blueprint, Flask, Response, abort, current_app, flash, g, jsonify, redirect, render_template, request, send_from_directory, session, url_for
from itsdangerous import BadSignature, URLSafeSerializer

from . import APP_NAME, APP_URL, APP_VERSION, AUTHOR, CHECKED, COMPANY, REPO_URL, ROOT, SISTER_APPS, STATIC, ai, checks, config, content, lookups, md, model, pdf, practice
from . import resume as rs
from . import services as sv
from .content import tr
from .guard import UsageGuard
from .pdf import IST
from .store import SQLiteBackend, Store, firestore_from_service_account

web = Blueprint("web", __name__)
api = Blueprint("api", __name__, url_prefix="/api")
LANGS = {"en": "English", "hi": "हिन्दी", "ur": "اردو"}
SPEECH = {"en": "en-IN", "hi": "hi-IN", "ur": "ur-IN"}
CSRF_FREE = {"/predict", "/analyze", "/chat", "/find_jobs"}  # JSON addresses of the first version, rate-limited
MOCK_SECTIONS = {"aptitude": 8, "dsa": 4, "cs": 3}
MOCK_MINUTES = 15

ERRORS = {
    "err_login": ("Sign-in did not work. Please try again.", "साइन-इन नहीं हुआ। दोबारा कोशिश कीजिए।", "سائن اِن نہیں ہوا۔ دوبارہ کوشش کریں۔"),
    "err_blocked": ("This account is blocked. Write to ibtidaatech@gmail.com.", "यह खाता बंद है। ibtidaatech@gmail.com पर लिखिए।", "یہ اکاؤنٹ بند ہے۔ ibtidaatech@gmail.com پر لکھیں۔"),
    "err_name": ("Enter a name without links or phone numbers.", "बिना लिंक या फ़ोन नंबर का नाम लिखिए।", "بغیر لنک یا فون نمبر کا نام لکھیں۔"),
    "err_form": ("Something in the form is missing.", "फ़ॉर्म में कुछ छूट गया है।", "فارم میں کچھ رہ گیا ہے۔"),
    "err_big": ("That is too much data to save. Delete some old entries.", "डेटा बहुत ज़्यादा है। कुछ पुरानी चीज़ें हटाइए।", "ڈیٹا بہت زیادہ ہے۔ کچھ پرانی چیزیں ہٹائیں۔"),
    "err_consent": ("Tick the consent box to share a result.", "नतीजा साझा करने के लिए सहमति पर टिक कीजिए।", "نتیجہ شیئر کرنے کے لیے رضامندی پر نشان لگائیں۔"),
    "err_profile_first": ("Fill in the score form first, so your result has a profile next to it.", "पहले स्कोर फ़ॉर्म भरिए, ताकि नतीजे के साथ प्रोफ़ाइल हो।", "پہلے اسکور فارم بھریں، تاکہ نتیجے کے ساتھ پروفائل ہو۔"),
    "err_max_outcomes": ("You can report at most {n} results.", "आप ज़्यादा से ज़्यादा {n} नतीजे बता सकते हैं।", "آپ زیادہ سے زیادہ {n} نتائج بتا سکتے ہیں۔"),
    "err_missing": ("That item was not found.", "वह चीज़ नहीं मिली।", "وہ چیز نہیں ملی۔"),
    "err_few_reports": ("Only {n} reports so far. Retraining needs {need}, with at least 30 of each result.", "अभी सिर्फ़ {n} रिपोर्ट हैं। दोबारा सिखाने के लिए {need} चाहिए, हर नतीजे की कम से कम 30।", "ابھی صرف {n} رپورٹ ہیں۔ دوبارہ سکھانے کے لیے {need} چاہئیں، ہر نتیجے کی کم از کم 30۔"),
    "err_adult": ("A public page is only for people aged 18 or older. Tick the box to confirm.", "सार्वजनिक पेज सिर्फ़ 18 या उससे ज़्यादा उम्र वालों के लिए है। पुष्टि के लिए टिक कीजिए।", "عوامی صفحہ صرف 18 یا زیادہ عمر والوں کے لیے ہے۔ تصدیق کے لیے نشان لگائیں۔"),
    "err_handle": ("Choose a page name of 3 to 30 small letters, digits or hyphens.", "पेज का नाम 3 से 30 छोटे अक्षर, अंक या हाइफ़न का रखिए।", "صفحے کا نام 3 سے 30 چھوٹے حروف، ہندسے یا ہائفن کا رکھیں۔"),
    "err_handle_taken": ("That page name is taken.", "यह नाम लिया जा चुका है।", "یہ نام لیا جا چکا ہے۔"),
    "err_phone": ("Remove the phone number: public pages must not show one.", "फ़ोन नंबर हटाइए: सार्वजनिक पेज पर नंबर नहीं दिखना चाहिए।", "فون نمبر ہٹائیں: عوامی صفحے پر نمبر نہیں دکھنا چاہیے۔"),
    "err_short": ("Write a little more.", "थोड़ा और लिखिए।", "تھوڑا اور لکھیں۔"),
    "too_big": ("The file is over 5 MB.", "फ़ाइल 5 MB से बड़ी है।", "فائل 5 MB سے بڑی ہے۔"),
    "not_pdf": ("That is not a readable PDF.", "यह पढ़ने लायक PDF नहीं है।", "یہ پڑھنے کے قابل PDF نہیں ہے۔"),
    "no_text": ("No text found. It may be a scan or picture, which resume software cannot read either.", "कोई टेक्स्ट नहीं मिला। शायद यह स्कैन है, जिसे रिज़्यूमे सॉफ़्टवेयर भी नहीं पढ़ सकता।", "کوئی متن نہیں ملا۔ شاید یہ اسکین ہے، جسے ریزیومے سافٹ ویئر بھی نہیں پڑھ سکتا۔"),
    "locked": ("The PDF has a password. Save a copy without one.", "PDF में पासवर्ड है। बिना पासवर्ड की कॉपी बनाइए।", "PDF میں پاس ورڈ ہے۔ بغیر پاس ورڈ کی کاپی بنائیں۔"),
    "not_found": ("No public profile with that name.", "इस नाम की कोई सार्वजनिक प्रोफ़ाइल नहीं।", "اس نام کی کوئی عوامی پروفائل نہیں۔"),
    "busy": ("The site is limiting lookups right now. Try again in a while.", "साइट अभी खोज सीमित कर रही है। थोड़ी देर बाद कोशिश कीजिए।", "سائٹ ابھی تلاش محدود کر رہی ہے۔ تھوڑی دیر بعد کوشش کریں۔"),
    "offline": ("Live lookups are off on this copy of the app.", "ऐप की इस कॉपी में लाइव खोज बंद है।", "ایپ کی اس کاپی میں لائیو تلاش بند ہے۔"),
    "bad_name": ("Enter a user name or a profile link.", "यूज़र नेम या प्रोफ़ाइल लिंक लिखिए।", "یوزر نیم یا پروفائل لنک لکھیں۔"),
    "unavailable": ("That site did not answer. Type your number by hand for now.", "साइट ने जवाब नहीं दिया। अभी संख्या ख़ुद लिख दीजिए।", "سائٹ نے جواب نہیں دیا۔ ابھی تعداد خود لکھ دیں۔"),
    "limit": ("Too many tries. Please wait about {m} minutes.", "बहुत ज़्यादा कोशिशें। लगभग {m} मिनट रुकिए।", "بہت زیادہ کوششیں۔ تقریباً {m} منٹ رکیں۔"),
    "columns": ("The file needs at least the columns name and cgpa. Use the sample file.", "फ़ाइल में कम से कम name और cgpa कॉलम चाहिए। नमूना फ़ाइल लीजिए।", "فائل میں کم از کم name اور cgpa کالم چاہئیں۔ نمونہ فائل لیں۔"),
    "need_login": ("Please sign in first.", "पहले साइन-इन कीजिए।", "پہلے سائن اِن کریں۔"),
}


# ------------------------------------------------------------------ helpers
def lang() -> str:
    return getattr(g, "lang", "en")


def L(en: str, hi: str, ur: str) -> str:  # noqa: N802
    return tr((en, hi, ur), lang())


def store() -> Store:
    return current_app.extensions["ic_store"]


def guard() -> UsageGuard:
    return current_app.extensions["ic_guard"]


def visitor() -> str:
    """Render's proxy appends the real address, so the last entry is the one a visitor cannot fake."""
    fwd = [x.strip() for x in request.headers.get("X-Forwarded-For", "").split(",") if x.strip()]
    if fwd and config.get_secret("RENDER"):
        return request.headers.get("CF-Connecting-IP", "").strip() or fwd[0]
    return request.remote_addr or "unknown"


def err(key: str, **p) -> str:
    return tr(ERRORS.get(key, ERRORS["err_form"]), lang()).format(**p)


class Limited(Exception):
    pass


def use(action: str) -> None:
    if not guard().try_use(visitor(), action):
        raise Limited(action)


def ai_ok() -> bool:
    """True while this visitor still has AI uses this hour; after that the built-in answer is used."""
    return guard().try_use(visitor(), "ai")


def cloud() -> bool:
    return guard().allow_daily("cloud_text")


def current_user() -> dict | None:
    u = store().get("users", session.get("uid"))
    if u and u.get("blocked"):
        session.clear()
        return None
    return u


def login_required(fn):
    @wraps(fn)
    def inner(*a, **kw):
        if not g.user:
            if request.is_json or request.path.startswith("/me/"):
                return jsonify(ok=False, error=err("need_login")), 401
            flash(err("need_login"), "info")
            return redirect(url_for("web.login", next=request.path))
        return fn(*a, **kw)
    return inner


def admin_required(fn):
    @wraps(fn)
    def inner(*a, **kw):
        if not g.user or not g.user.get("admin"):
            abort(403)
        return fn(*a, **kw)
    return inner


def csrf_token() -> str:
    if "csrf" not in session:
        session["csrf"] = secrets.token_urlsafe(24)
    return session["csrf"]


def safe_next(target: str | None, default: str = "/account") -> str:
    if target and target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return default


def lang_url(code: str) -> str:
    args = {k: v for k, v in request.args.items() if k != "lang"} | {"lang": code}
    return request.path + "?" + "&".join(f"{quote(k)}={quote(str(v))}" for k, v in args.items())


def today() -> date:
    return datetime.now(IST).date()


def signer() -> URLSafeSerializer:
    return URLSafeSerializer(current_app.secret_key, salt="score-card")


def kind_note(w: model.Weights) -> str:
    return tr(content.WHY_NOT if w.kind == "synthetic-base" else content.WHY_NOT_REAL, lang())


def show(stream: str, name: str, v: float) -> str:
    return content.show(stream, name, v, lang())


# ------------------------------------------------------------------ app
def _make_store(app: Flask) -> Store:
    if app.config.get("STORE") is not None:
        return app.config["STORE"]
    info = config.firebase_service_account()
    if info:
        try:
            return Store(firestore_from_service_account(info, config.FIRESTORE_APP))
        except Exception as exc:  # noqa: BLE001 - a bad key must not take the site down
            app.logger.error("Firestore unavailable, using SQLite: %s", exc)
    return Store(SQLiteBackend(config.DB_PATH))


def _secret_key(st: Store) -> str:
    if config.secret_key_env():
        return config.secret_key_env()
    meta = st.get("meta", "secret")
    if meta and meta.get("key"):
        return meta["key"]
    key = secrets.token_hex(32)
    st.insert("meta", {"key": key}, "secret")
    return key


def _asset_version() -> str:
    h = hashlib.sha1()
    for path in (STATIC / "css" / "app.css", STATIC / "css" / "ic.css", STATIC / "js" / "app.js", STATIC / "js" / "ic.js", STATIC / "js" / "sw.js"):
        h.update(path.read_bytes())
    return h.hexdigest()[:10]


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(APP_NAME, root_path=str(ROOT), static_folder="static", template_folder="templates")
    app.config.update(MAX_CONTENT_LENGTH=6 * 1024 * 1024, MAX_FORM_MEMORY_SIZE=1024 * 1024, SEND_FILE_MAX_AGE_DEFAULT=86400, SESSION_COOKIE_SAMESITE="Lax", SESSION_COOKIE_HTTPONLY=True,
                      PERMANENT_SESSION_LIFETIME=timedelta(days=30))
    if test_config:
        app.config.update(test_config)
    app.json.ensure_ascii = False
    app.json.sort_keys = False
    st = _make_store(app)
    app.extensions["ic_store"] = st
    app.extensions["ic_guard"] = app.config.get("GUARD") or UsageGuard()
    app.extensions["ic_asset"] = _asset_version()
    app.secret_key = _secret_key(st)
    app.config["SESSION_COOKIE_SECURE"] = bool(config.get_secret("RENDER")) and not app.config.get("TESTING")
    app.jinja_env.filters["md"] = md.render

    @app.before_request
    def _before():
        chosen = request.args.get("lang", "")
        if chosen not in LANGS:
            chosen = request.cookies.get("lang", "")
        if chosen not in LANGS:
            chosen = request.accept_languages.best_match(list(LANGS)) or "en"
        g.lang = chosen
        if request.path.startswith("/static/"):
            return
        g.user = current_user()
        if request.method == "POST" and not request.path.startswith("/api/") and request.path not in CSRF_FREE:
            sent = request.headers.get("X-CSRF") or request.form.get("csrf") or ""
            if not secrets.compare_digest(sent.encode(), session.get("csrf", "-").encode()) or not session.get("csrf"):
                abort(400)

    @app.after_request
    def _after(resp: Response):
        if request.args.get("lang") in LANGS:
            resp.set_cookie("lang", request.args["lang"], max_age=60 * 60 * 24 * 365, samesite="Lax")
        resp.headers.setdefault("X-Content-Type-Options", "nosniff")
        resp.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        resp.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        resp.headers.setdefault("Permissions-Policy", "microphone=(self), camera=(), geolocation=()")
        if request.path.startswith("/api/"):
            resp.headers["Access-Control-Allow-Origin"] = "*"
            resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
        elif not request.path.startswith("/static/") and (g.get("user") or request.method == "POST"):
            resp.headers["Cache-Control"] = "private, no-store"
        return resp

    @app.context_processor
    def _ctx():
        lg = lang()
        return {"L": L, "tr": lambda x: tr(x, lg), "lang": lg, "dir": "rtl" if lg == "ur" else "ltr", "LANGS": LANGS, "speech_lang": SPEECH[lg], "APP_NAME": APP_NAME, "APP_VERSION": APP_VERSION,
                "APP_URL": APP_URL, "REPO_URL": REPO_URL, "COMPANY": COMPANY, "AUTHOR": AUTHOR, "SISTER_APPS": SISTER_APPS, "CHECKED": CHECKED, "C": content, "user": g.get("user"), "csrf": csrf_token(),
                "lang_url": lang_url, "store_kind": store().kind, "ASSET_V": app.extensions["ic_asset"], "NOT_A_GUARANTEE": tr(content.NOT_A_GUARANTEE, lg), "show": show,
                "google_config": config.firebase_web_config() if config.firebase_service_account() else None, "dev_login": config.dev_login(), "whatsapp": lambda t: f"https://wa.me/?text={quote(t)}"}

    pages = {400: (L_("That page has expired", "यह पेज पुराना हो गया", "یہ صفحہ پرانا ہو گیا"), L_("Go back, reload the page and try again.", "पीछे जाकर पेज दोबारा खोलिए।", "پیچھے جا کر صفحہ دوبارہ کھولیں۔")),
             403: (L_("Not allowed", "अनुमति नहीं", "اجازت نہیں"), L_("This page is for the admin.", "यह पेज एडमिन के लिए है।", "یہ صفحہ ایڈمن کے لیے ہے۔")),
             404: (L_("Page not found", "पेज नहीं मिला", "صفحہ نہیں ملا"), L_("The link may be old, or the owner switched it off.", "लिंक पुराना हो सकता है, या मालिक ने बंद कर दिया।", "لنک پرانا ہو سکتا ہے، یا مالک نے بند کر دیا۔")),
             413: (L_("File too large", "फ़ाइल बहुत बड़ी", "فائل بہت بڑی"), L_("Use a file under 5 MB.", "5 MB से छोटी फ़ाइल लीजिए।", "5 MB سے چھوٹی فائل لیں۔")),
             500: (L_("Something broke", "कुछ गड़बड़ हो गई", "کچھ خرابی ہو گئی"), L_("Please try again in a minute.", "एक मिनट बाद कोशिश कीजिए।", "ایک منٹ بعد کوشش کریں۔"))}

    def make(code):
        def handler(e):
            title, text = (tr(x, lang()) for x in pages[code])
            if request.path.startswith(("/api/", "/me/", "/do/")) or request.is_json:
                return jsonify(ok=False, error=f"{title}. {text}"), code
            return render_template("error.html", code=code, title=title, text=text), code
        return handler

    for code in pages:
        app.register_error_handler(code, make(code))

    @app.errorhandler(Limited)
    def _limited(e):
        msg = err("limit", m=guard().minutes_until_free(visitor(), str(e)))
        if request.path.startswith(("/api/", "/me/", "/do/", "/predict", "/analyze", "/chat")):
            return jsonify(ok=False, error=msg), 429
        return render_template("error.html", code=429, title=msg, text=""), 429

    @app.errorhandler(sv.Problem)
    def _problem(e):
        msg = err(e.key, **e.params)
        if request.path.startswith(("/me/", "/do/")) and not request.form.get("back"):
            return jsonify(ok=False, error=msg), 400
        flash(msg, "error")
        return redirect(safe_next(request.form.get("back"), "/account"))

    app.register_blueprint(web)
    app.register_blueprint(api)
    return app


def L_(*x):  # noqa: N802 - a three-language text chosen later
    return x


# ================================================================== pages
@web.get("/")
def home():
    n = today().toordinal()
    return render_template("home.html", tip=tr(content.MOTIVATION[n % len(content.MOTIVATION)], lang()))


@web.get("/score")
def score_page():
    return render_template("score.html")


@web.get("/resume")
def resume_page():
    return render_template("resume.html")


@web.get("/resume/builder")
def builder():
    return render_template("builder.html")


@web.get("/interview")
def interview():
    return render_template("interview.html")


@web.get("/practice")
def practice_page():
    qs = [practice.public(practice.question(i, lang())) for i in practice.daily(today())]
    return render_template("practice.html", qs=qs, day=today().isoformat())


@web.get("/practice/mock")
def mock():
    seed = re.sub(r"\W", "", request.args.get("seed", ""))[:16]
    if not seed:
        return redirect(url_for("web.mock", seed=secrets.token_hex(4)))
    qs = [practice.public(practice.question(i, lang())) for s, n in MOCK_SECTIONS.items() for i in practice.pick(s, n, seed)]
    return render_template("mock.html", qs=qs, minutes=MOCK_MINUTES)


@web.get("/roadmap")
def roadmap():
    return render_template("roadmap.html")


@web.get("/tracker")
def tracker():
    return render_template("tracker.html", statuses=STATUS_NAMES)


STATUS_NAMES = {"wish": ("Want to apply", "आवेदन करना है", "درخواست دینی ہے"), "applied": ("Applied", "आवेदन किया", "درخواست دی"), "test": ("Test", "टेस्ट", "ٹیسٹ"),
                "interview": ("Interview", "इंटरव्यू", "انٹرویو"), "offer": ("Offer", "ऑफ़र", "آفر"), "rejected": ("Not this time", "इस बार नहीं", "اس بار نہیں")}


@web.get("/profile-tools")
def profile_tools():
    return render_template("profile_tools.html")


@web.get("/letters")
def letters():
    return render_template("letters.html")


@web.get("/offers")
def offers():
    return render_template("offers.html")


@web.get("/programs")
def programs():
    now = today()
    rows = [p | {"left": (p["close"] - now).days if p["close"] else None} for p in content.PROGRAMS]
    rows.sort(key=lambda p: (p["left"] is None, p["left"] is not None and p["left"] < 0, p["left"] or 0))
    return render_template("programs.html", rows=rows)


@web.get("/programs.ics")
def programs_ics():
    ev = []
    for p in content.PROGRAMS:
        note = f"{tr(content.STATUS[p['status']], lang())}. {L('Confirm on the official page before you rely on it.', 'भरोसा करने से पहले आधिकारिक पेज पर पक्का कीजिए।', 'بھروسہ کرنے سے پہلے سرکاری صفحے پر تصدیق کریں۔')}"
        if p["open"]:
            ev.append({"title": f"{p['name']}: {L('applications open', 'आवेदन शुरू', 'درخواستیں شروع')}", "date": p["open"], "url": p["url"], "note": note})
        if p["close"]:
            ev.append({"title": f"{p['name']}: {L('last date', 'आख़िरी तारीख़', 'آخری تاریخ')}", "date": p["close"], "url": p["url"], "note": note})
    return _file(checks.ics(ev), "text/calendar", "InternChance-programmes.ics")


@web.get("/coach")
def coach():
    return render_template("coach.html")


@web.get("/campus")
def campus():
    return render_template("campus.html", columns=checks.CSV_COLUMNS)


@web.get("/campus/sample.csv")
def campus_sample():
    rows = [",".join(checks.CSV_COLUMNS), "Sample Student A,tech,8.4,220,,3,2,2,1,4", "Sample Student B,commerce,7.6,,3,2,1,1,0,3", "Sample Student C,core,6.9,,2,1,0,1,0,3"]
    return _file("\n".join(rows) + "\n", "text/csv", "InternChance-class-sample.csv")


@web.get("/about")
def about():
    return render_template("about.html", base=model.BASE, weights=sv.weights(store()), extra=model.EXTRA)


@web.get("/developers")
def developers():
    return render_template("developers.html")


@web.route("/feedback", methods=["GET", "POST"])
def feedback():
    if request.method == "POST":
        use("post")
        sv.add_feedback(store(), g.user["id"] if g.user else "guest", request.form.get("text"), request.form.get("rating"), lang())
        flash(L("Thank you. We read every note.", "धन्यवाद। हम हर संदेश पढ़ते हैं।", "شکریہ۔ ہم ہر پیغام پڑھتے ہیں۔"), "success")
        return redirect(url_for("web.feedback"))
    return render_template("feedback.html")


@web.get("/offline")
def offline():
    return render_template("error.html", code="", title=L("You are offline", "आप ऑफ़लाइन हैं", "آپ آف لائن ہیں"), text=L("The tracker and today's practice open again when you are back online.", "इंटरनेट आने पर ट्रैकर और अभ्यास फिर खुलेंगे।", "انٹرنیٹ آنے پر ٹریکر اور مشق پھر کھلیں گے۔"))


# ================================================================== tools (HTML pieces)
def form() -> dict:
    return {k: v for k, v in request.form.items() if k != "csrf"}


def piece(kind: str, extra: dict | None = None, **ctx):
    return jsonify(ok=True, html=render_template("out.html", kind=kind, **ctx), **(extra or {}))


def fail(key: str, code: int = 400, **p):
    return jsonify(ok=False, error=err(key, **p)), code


def answer_piece(a: ai.Answer, copy: bool = True, note: str = ""):
    return piece("answer", a=a, copy=copy and not a.crisis, note="" if a.crisis else note)


def stream_of(f: dict) -> str:
    return f.get("stream") if f.get("stream") in content.STREAMS else "tech"


def _score(f: dict) -> tuple[str, model.Score, model.Weights]:
    w = sv.weights(store())
    return stream_of(f), model.score(f, w), w


@web.post("/do/score")
def do_score():
    use("calc")
    f = form()
    stream, s, w = _score(f)
    if "cgpa" not in s.values:
        return fail("err_form")
    if session.get("bench") != stream:  # one count per visitor and stream, numbers only
        sv.add_to_benchmark(store(), stream, s.chance)
        session["bench"] = stream
    token = signer().dumps([round(s.chance, 1), s.band, stream])
    share = {"url": f"{APP_URL}/s/{token}", "image": f"/s/{token}.png?lang={lang()}"}
    return piece("score", {"chance": s.chance, "stream": stream}, s=s, stream=stream, labels=ai.field_labels(stream, lang()), bench=sv.benchmark(store(), stream, s.chance), note=kind_note(w), share=share,
                 ranges=model.RANGES, typical=model.TYPICAL)


@web.post("/do/whatif")
def do_whatif():
    use("calc")
    _, s, _ = _score(form())
    return jsonify(ok=True, chance=s.chance, band=tr(content.BANDS[s.band], lang()))


@web.post("/do/analyse")
def do_analyse():
    use("calc")
    stream, s, _ = _score(form())
    return answer_piece(ai.analyse(stream, s, lang(), cloud, ai_ok()))


@web.post("/report.pdf")
def report_pdf():
    use("pdf")
    f = form()
    stream, s, w = _score(f)
    role = f.get("role") if f.get("role") in content.ROLES else ""
    plan = checks.roadmap(role, (f.get("skills") or "").split(","), 8, 8)["plan"] if role else None
    data = pdf.report(sv.clean(f.get("name"), 60), stream, s, ai.field_labels(stream, lang()), kind_note(w), lang(), plan, tr(content.ROLES[role]["name"], lang()) if role else "",
                      f"{s.values['resume']:g}" if "resume" in s.values else "")
    return _file(data, "application/pdf", "InternChance-report.pdf")


def _resume_text() -> str:
    up = request.files.get("file")
    if up and up.filename:
        return rs.read_pdf(up.stream.read(rs.MAX_BYTES + 1))
    text = (request.form.get("text") or "").strip()[:40000]
    if len(text) < 80:
        raise rs.ResumeError("no_text")
    return text


@web.post("/do/resume")
def do_resume():
    use("calc")
    try:
        text = _resume_text()
    except rs.ResumeError as e:
        return fail(str(e))
    jd = (request.form.get("jd") or "")[:12000]
    found, a = rs.parse(text), rs.ats(text, jd)
    fields = {k: v for k, v in found.items() if k not in ("skills", "github", "leetcode", "codeforces")} | {"resume": a["score"]}
    if a["has_jd"]:
        fields["match"] = a["match"]
    return piece("resume", {"profile": fields | {"skills": ", ".join(found["skills"])}, "text": text}, found=found, a=a, six=rs.six_seconds(text), fields=fields, labels=ai.field_labels("tech", lang()) | {
        "dsa_solved": tr(content.STREAMS["tech"]["level"], lang())}, issues=ISSUES, sections=SECTION_NAMES)


SECTION_NAMES = {"education": ("Education", "शिक्षा", "تعلیم"), "skills": ("Skills", "स्किल", "مہارتیں"), "projects": ("Projects or experience", "प्रोजेक्ट या अनुभव", "پروجیکٹ یا تجربہ"),
                 "experience": ("Experience", "अनुभव", "تجربہ"), "certs": ("Certificates", "सर्टिफ़िकेट", "سرٹیفکیٹ"), "events": ("Achievements", "उपलब्धियाँ", "کامیابیاں"), "summary": ("Summary", "सार", "خلاصہ")}
ISSUES = {
    "section": ("Add a clear heading: {d}", "साफ़ शीर्षक जोड़िए: {d}", "واضح عنوان شامل کریں: {d}"),
    "email": ("No email address found.", "ईमेल पता नहीं मिला।", "ای میل پتہ نہیں ملا۔"), "phone": ("No phone number found.", "फ़ोन नंबर नहीं मिला।", "فون نمبر نہیں ملا۔"),
    "link": ("Add a LinkedIn, GitHub or portfolio link.", "LinkedIn, GitHub या पोर्टफ़ोलियो लिंक जोड़िए।", "LinkedIn، GitHub یا پورٹ فولیو لنک شامل کریں۔"),
    "bullets": ("Use bullet points for projects and experience.", "प्रोजेक्ट और अनुभव के लिए बिंदु लगाइए।", "پروجیکٹ اور تجربے کے لیے نکات لگائیں۔"),
    "verbs": ("Only {d} points start with a strong verb (built, led, improved).", "सिर्फ़ {d} बिंदु मज़बूत क्रिया से शुरू होते हैं (built, led, improved)।", "صرف {d} نکات مضبوط فعل سے شروع ہوتے ہیں (built, led, improved)۔"),
    "numbers": ("Only {d} points have a number. Add true ones.", "सिर्फ़ {d} बिंदुओं में आँकड़ा है। सच्चे आँकड़े जोड़िए।", "صرف {d} نکات میں عدد ہے۔ سچے اعداد شامل کریں۔"),
    "weak": ("Weak phrases: {d}", "कमज़ोर शब्द: {d}", "کمزور الفاظ: {d}"), "short": ("Only {d} words. Aim for 300 to 600.", "सिर्फ़ {d} शब्द। 300 से 600 रखिए।", "صرف {d} الفاظ۔ 300 سے 600 رکھیں۔"),
    "long": ("{d} words is long. One page is enough for a student.", "{d} शब्द ज़्यादा हैं। छात्र के लिए एक पेज काफ़ी है।", "{d} الفاظ زیادہ ہیں۔ طالب علم کے لیے ایک صفحہ کافی ہے۔"),
    "missing": ("The job asks for these, your resume does not show them: {d}. Add only what you really know.", "जॉब यह माँगती है, रिज़्यूमे में नहीं है: {d}। वही जोड़िए जो सच में आता हो।", "جاب یہ مانگتی ہے، ریزیومے میں نہیں ہے: {d}۔ وہی شامل کریں جو واقعی آتا ہو۔"),
}


@web.post("/do/rewrite")
def do_rewrite():
    use("calc")
    f = form()
    lines = rs.lines_of(f.get("lines", ""), 8, 260)
    if not lines:
        return fail("err_short")
    return answer_piece(ai.rewrite(lines, sv.clean(f.get("role"), 60) or "student", lang(), cloud, ai_ok()))


@web.post("/resume/builder.pdf")
def builder_pdf():
    use("pdf")
    f = form()
    d = {k: sv.clean(f.get(k), n) for k, n in (("name", 60), ("phone", 20), ("email", 80), ("place", 60), ("linkedin", 90), ("github", 90), ("summary", 500), ("skills", 500))}
    d |= {k: rs.blocks(f.get(k, "")) for k in ("education", "experience", "projects")} | {k: rs.lines_of(f.get(k, ""), 8, 160) for k in ("certs", "extra")}
    if len(d["name"]) < 2:
        flash(err("err_form"), "error")
        return redirect(url_for("web.builder"))
    return _file(pdf.resume(d), "application/pdf", re.sub(r"[^\w-]+", "-", d["name"], flags=re.A).strip("-") + "-Resume.pdf")


@web.post("/do/letter")
def do_letter():
    use("calc")
    f = form()
    return answer_piece(ai.letter(f.get("kind", "cover"), f, lang(), cloud, ai_ok()), note=L("Replace every [blank] with a true fact before sending.", "भेजने से पहले हर [blank] में सच्ची बात भरिए।", "بھیجنے سے پہلے ہر [blank] میں سچی بات بھریں۔"))


@web.post("/do/linkedin")
def do_linkedin():
    use("calc")
    return answer_piece(ai.linkedin(form(), lang(), cloud, ai_ok()))


@web.post("/do/intro")
def do_intro():
    use("calc")
    return answer_piece(ai.self_intro(form(), lang(), cloud, ai_ok()))


@web.post("/do/brief")
def do_brief():
    use("calc")
    f = form()
    if not sv.clean(f.get("company"), 80):
        return fail("err_form")
    return answer_piece(ai.company_brief(f["company"], sv.clean(f.get("role"), 80) or "intern", lang(), cloud, ai_ok()),
                        note=L("AI summary: verify everything on the company's own site before you use it.", "AI सार: इस्तेमाल से पहले हर बात कंपनी की साइट पर जाँचिए।", "AI خلاصہ: استعمال سے پہلے ہر بات کمپنی کی سائٹ پر جانچیں۔"))


@web.post("/do/interview")
def do_interview():
    use("calc")
    stream = stream_of(form())
    r = random.Random()
    rows = [{"q": q, "tip": "", "lang": "en"} for q in r.sample(content.ROLE_QUESTIONS[stream], 2)]
    rows += [{"q": tr(q, lang()), "tip": tr(t, lang()), "lang": lang()} for q, t in r.sample(content.HR, 3)]
    r.shuffle(rows)
    return piece("interview", rows=rows)


@web.post("/do/mark")
def do_mark():
    use("calc")
    f = form()
    text = sv.clean(f.get("answer"), 4000)
    if len(ai.words_of(text)) < 5:
        return fail("err_short")
    m = ai.mark_answer(text, model.number(f.get("seconds"), 0) or 0)
    a = ai.coach_answer(sv.clean(f.get("question"), 300), text, m, lang(), cloud, ai_ok())
    if a.crisis:
        return answer_piece(a)
    return piece("mark", {"score": m["score"]}, m=m, a=a)


@web.post("/do/grade")
def do_grade():
    use("calc")
    f = request.form
    g_ = practice.grade(f.getlist("ids"), {k[2:]: v for k, v in f.items() if k.startswith("a_")}, lang())
    if not g_["total"]:
        return fail("err_form")
    return piece("grade", {"right": g_["right"], "total": g_["total"]}, g_=g_, sections=practice.SECTIONS)


@web.post("/do/more")
def do_more():
    use("calc")
    section = form().get("section")
    section = section if section in practice.SECTIONS else "aptitude"
    qs = [practice.public(practice.question(i, lang())) for i in practice.pick(section, 5, secrets.token_hex(4))]
    return piece("questions", qs=qs)


@web.post("/do/roadmap")
def do_roadmap():
    use("calc")
    f = form()
    role = f.get("role") if f.get("role") in content.ROLES else "software"
    r = checks.roadmap(role, (f.get("skills") or "")[:1000].split(","), int(model.number(f.get("weeks"), 8)), int(model.number(f.get("hours"), 8)))
    return piece("roadmap", {"profile": {"match": r["match"]}}, r=r, role=content.ROLES[role])


@web.post("/do/github")
def do_github():
    use("data")
    try:
        r = lookups.github(form().get("user", ""))
    except lookups.LookupFailed as e:
        return fail(e.key)
    return piece("github", {"profile": {"portfolio": r["level"]}}, r=r, checks=GH_CHECKS)


GH_CHECKS = {
    "bio": ("Profile has a short bio", "प्रोफ़ाइल में छोटा परिचय है", "پروفائل میں مختصر تعارف ہے"), "repos": ("At least 5 repositories of your own", "अपने कम से कम 5 रिपॉज़िटरी", "اپنی کم از کم 5 ریپوزٹری"),
    "recent": ("Work in the last 90 days", "पिछले 90 दिनों में काम", "پچھلے 90 دنوں میں کام"), "described": ("Most repositories have a description", "ज़्यादातर रिपॉज़िटरी में विवरण है", "زیادہ تر ریپوزٹری میں تفصیل ہے"),
    "live": ("At least one live demo link", "कम से कम एक लाइव डेमो लिंक", "کم از کم ایک لائیو ڈیمو لنک"), "licence": ("Licences on some repositories", "कुछ रिपॉज़िटरी में लाइसेंस", "کچھ ریپوزٹری میں لائسنس"),
    "langs": ("Two or more languages", "दो या ज़्यादा भाषाएँ", "دو یا زیادہ زبانیں"), "stars": ("3 or more stars in total", "कुल 3 या ज़्यादा स्टार", "کل 3 یا زیادہ ستارے"),
}


@web.post("/do/coding")
def do_coding():
    use("data")
    f = form()
    rows, errors = [], []
    for site, fn in (("codeforces", lookups.codeforces), ("leetcode", lookups.typed_count)):
        if f.get(site, "").strip():
            try:
                rows.append(fn(f[site]))
            except lookups.LookupFailed as e:
                errors.append(f"{site.title()}: {err(e.key)}")
    if not rows and not errors:
        return fail("bad_name")
    total = sum(r["solved"] for r in rows)
    return piece("coding", {"profile": {"dsa_solved": total} if rows else {}}, rows=rows, errors=errors, total=total)


@web.post("/do/issues")
def do_issues():
    use("data")
    f = form()
    try:
        rows = lookups.first_issues(f.get("language", ""), f.get("topic", ""))
    except lookups.LookupFailed as e:
        return fail(e.key)
    return piece("issues", rows=rows)


@web.post("/do/ideas")
def do_ideas():
    use("calc")
    f = form()
    stream = stream_of(f)
    rows = [i for i in content.IDEAS[stream] if f.get("level") in ("", None, i[0])]
    return piece("ideas", rows=rows or content.IDEAS[stream])


@web.post("/do/offer")
def do_offer():
    use("calc")
    text = (form().get("text") or "")[:8000]
    if len(text.strip()) < 20:
        return fail("err_short")
    return piece("offer", r=checks.check_offer(text), K=checks)


@web.post("/do/compare")
def do_compare():
    use("calc")
    f = form()
    rows = checks.compare_offers([{k: f.get(f"{k}_{i}") for k in ("name", "stipend", "cost", "months", "learning", "ppo", "brand", "balance")} for i in range(1, 4)])
    return piece("compare", rows=rows, parts=checks.OFFER_PARTS) if rows else fail("err_form")


@web.post("/do/pmis")
def do_pmis():
    use("calc")
    f = form()
    yes = lambda k: f.get(k) == "1"  # noqa: E731
    return piece("pmis", r=checks.pmis(f.get("age"), f.get("study", "none"), yes("job"), yes("premier"), yes("prof"), yes("scheme"), yes("income"), yes("govt"), not yes("foreign")))


@web.post("/do/campus")
def do_campus():
    use("calc")
    up = request.files.get("file")
    if not up or not up.filename:
        return fail("err_form")
    try:
        r = checks.class_scores(up.stream.read(1024 * 1024), sv.weights(store()))
    except (ValueError, UnicodeError):
        return fail("columns")
    if not r["rows"]:
        return fail("columns")
    return piece("campus", {"csv": checks.class_csv(r)}, r=r, labels={k: ai.field_labels("other", lang())[k] for k in model.FEATURES})


@web.post("/do/chat")
def do_chat():
    use("calc")
    body = request.get_json(silent=True) or {}
    msg = sv.clean(body.get("message"), 1500)
    if not msg:
        return fail("err_short")
    past = [h for h in body.get("history") or [] if isinstance(h, dict)][-6:] if isinstance(body.get("history"), list) else []
    a = ai.chat(msg, past, lang(), cloud, ai_ok())
    return jsonify(ok=True, html=str(md.render(a.text)), text=a.text, by=ai.llm.PROVIDER_LABELS[a.provider], crisis=a.crisis)


@web.post("/deadlines.ics")
def deadlines_ics():
    use("pdf")
    try:
        rows = json.loads(request.form.get("rows", "[]"))
    except ValueError:
        abort(400)
    ev = []
    for r in rows[:60] if isinstance(rows, list) else []:
        try:
            ev.append({"title": sv.clean(r["title"], 120), "date": date.fromisoformat(r["date"]), "url": sv.safe_url(r.get("url", ""))})
        except (KeyError, TypeError, ValueError):
            continue
    return _file(checks.ics(ev), "text/calendar", "InternChance-deadlines.ics")


def _file(data, mime: str, name: str) -> Response:
    return Response(data, mimetype=mime, headers={"Content-Disposition": f'attachment; filename="{name}"', "Cache-Control": "private, no-store"})


# ================================================================== shared score card (nothing is stored: the link itself holds the numbers)
def _card(token: str) -> tuple[float, str, str]:
    try:
        c, b, s = signer().loads(token)
        if b in content.BANDS and s in content.STREAMS:
            return float(c), b, s
    except (BadSignature, ValueError, TypeError):
        pass
    abort(404)


@web.get("/s/<token>.png")
def card_png(token: str):
    c, b, s = _card(token)
    use("pdf")
    return Response(pdf.card(c, b, s, lang()), mimetype="image/png", headers={"Cache-Control": "public, max-age=86400"})


@web.get("/s/<token>")
def card_page(token: str):
    c, b, s = _card(token)
    return render_template("card.html", chance=c, band=b, stream=s, token=token)


# ================================================================== accounts
@web.get("/login")
def login():
    return render_template("login.html") if not g.user else redirect(url_for("web.account"))


def _start(u: dict) -> None:
    session.clear()
    session.permanent = True
    session.update(uid=u["id"], csrf=secrets.token_urlsafe(24))


@web.post("/auth/google")
def auth_google():
    if not config.firebase_service_account():
        return fail("err_login")
    use("login")
    body = request.get_json(silent=True) or {}
    try:
        info = verify_google_token(str(body.get("token", "")))
    except Exception:  # noqa: BLE001 - any bad token
        return fail("err_login", 401)
    _start(sv.sign_in(store(), info["uid"], info.get("name", ""), info.get("email", ""), bool(info.get("email_verified")), config.admin_emails()))
    return jsonify(ok=True, next=safe_next(body.get("next")))


def verify_google_token(token: str) -> dict:
    """Checks a Firebase ID token (tests replace this)."""
    import firebase_admin
    from firebase_admin import auth, credentials

    try:
        firebase_admin.get_app()
    except ValueError:
        info = config.firebase_service_account()
        firebase_admin.initialize_app(credentials.Certificate(info), {"projectId": info.get("project_id")})
    return auth.verify_id_token(token, clock_skew_seconds=10)


@web.post("/auth/dev")
def auth_dev():
    if not config.dev_login():
        abort(404)
    admin = request.form.get("as") == "admin"
    email = next(iter(config.admin_emails())) if admin else "student@example.com"
    _start(sv.sign_in(store(), "dev-admin" if admin else "dev-student", "Test Admin" if admin else "Test Student", email, True, config.admin_emails()))
    return redirect("/admin" if admin else "/account")


@web.post("/logout")
def logout():
    session.clear()
    return redirect(url_for("web.home"))


@web.get("/account")
@login_required
def account():
    return render_template("account.html", outcomes=sorted(store().where("outcomes", uid=g.user["id"]), key=lambda o: o["created"], reverse=True), pub=g.user.get("public") or {}, max_outcomes=sv.MAX_OUTCOMES,
                           mentor_url=f"{APP_URL}/m/{g.user['mentor']}" if g.user.get("mentor") else "", need=config.RETRAIN_MIN)


@web.post("/account/<what>")
@login_required
def account_do(what: str):
    uid, f, st = g.user["id"], form(), store()
    if what == "name":
        sv.rename(st, uid, f.get("name"))
    elif what == "public":
        sv.save_public(st, uid, f)
    elif what == "mentor":
        sv.set_mentor(st, uid, f.get("on") == "1")
    elif what == "outcome":
        use("post")
        sv.report_outcome(st, uid, f.get("stream", ""), f, f.get("shortlisted"), f.get("consent") == "1")
    elif what == "outcome-delete":
        sv.delete_outcome(st, uid, f.get("id", ""))
    elif what == "delete":
        sv.delete_account(st, uid)
        session.clear()
        return redirect(url_for("web.home"))
    else:
        abort(404)
    flash(L("Saved.", "सहेजा गया।", "محفوظ ہو گیا۔"), "success")
    return redirect(url_for("web.account"))


@web.get("/me/export.json")
@login_required
def me_export():
    return _file(json.dumps(sv.export(store(), g.user["id"]), ensure_ascii=False, indent=2), "application/json", "InternChance-my-data.json")


@web.get("/me/workspace")
@login_required
def me_workspace():
    return jsonify(ok=True, ws=sv.workspace(store(), g.user["id"]))


@web.post("/me/workspace")
@login_required
def me_workspace_save():
    use("sync")
    ws = sv.save_workspace(store(), g.user["id"], request.get_json(silent=True))
    return jsonify(ok=True, updated=ws["updated"])


@web.get("/u/<handle>")
def public_page(handle: str):
    p = sv.public_page(store(), handle)
    return render_template("public.html", p=p) if p else abort(404)


@web.get("/m/<token>")
def mentor(token: str):
    v = sv.mentor_view(store(), token)
    if not v:
        abort(404)
    prof = v["ws"].get("profile") or {}
    stream, s, w = _score(prof)
    apps = v["ws"].get("apps") or []
    counts = {k: sum(a.get("status") == k for a in apps) for k in STATUS_NAMES}
    return render_template("mentor.html", v=v, s=s if "cgpa" in s.values else None, stream=stream, labels=ai.field_labels(stream, lang()), note=kind_note(w), counts=counts, statuses=STATUS_NAMES,
                           days=sv.streak([d.get("date", "") for d in v["ws"].get("days") or []], today()))


# ================================================================== admin
@web.get("/admin")
@admin_required
def admin():
    return render_template("admin.html", a=sv.admin_view(store()), base=model.base_weights())


@web.post("/admin/<what>")
@admin_required
def admin_do(what: str):
    st, f = store(), form()
    if what == "retrain":
        r = sv.retrain(st)
        flash(f"Held-out Brier score: {r['before']['brier']} before, {r['after']['brier']} after. " + ("New weights are in use." if r["used"] else "Not better, so the old weights stay."), "success" if r["used"] else "info")
    elif what == "reset":
        sv.reset_weights(st)
        flash("Back to the base weights.", "success")
    elif what == "feedback":
        st.update("feedback", f.get("id", ""), open=False)
    elif what == "hide":
        sv.hide_public(st, f.get("id", ""), f.get("hidden") == "1")
    else:
        abort(404)
    return redirect(url_for("web.admin"))


# ================================================================== addresses of the first version
def _old_values(d: dict) -> tuple[str, dict]:
    stream = d.get("stream") if d.get("stream") in content.STREAMS else "tech"
    vals = {"cgpa": d.get("cgpa"), "projects": d.get("field2"), "events": d.get("field3"), "certs": d.get("field4")}
    return stream, vals | ({"dsa_solved": d.get("field1")} if stream == "tech" else {"level": d.get("field1")})


@web.post("/predict")
def old_predict():
    use("calc")
    d = request.get_json(silent=True)
    if not isinstance(d, dict) or model.number(d.get("cgpa")) is None:
        return jsonify(error="cgpa is required"), 400
    _, vals = _old_values(d)
    s = model.score(vals, sv.weights(store()))
    return jsonify(shortlisted=int(s.chance >= 50), probability=s.chance, note=content.NOT_A_GUARANTEE[0])


@web.post("/analyze")
def old_analyze():
    use("calc")
    stream, vals = _old_values(request.get_json(silent=True) or {})
    a = ai.analyse(stream, model.score(vals, sv.weights(store())), lang(), cloud, ai_ok())
    return jsonify(analysis=str(md.render(a.text)))


@web.post("/chat")
def old_chat():
    use("calc")
    msg = sv.clean((request.get_json(silent=True) or {}).get("message"), 1500)
    return jsonify(response=ai.chat(msg, None, lang(), cloud, ai_ok()).text if msg else "")


@web.post("/find_jobs")
def old_jobs():
    return jsonify(jobs=[], error="Job search was removed: its listings were invented by an AI. Try pminternship.mca.gov.in, internship.aicte-india.org or ncs.gov.in."), 410


# ================================================================== PWA, crawlers, health
@web.get("/manifest.webmanifest")
def manifest():
    icon = [{"src": "/static/img/icon-192.png", "sizes": "192x192"}]
    body = {"name": f"{APP_NAME} by {COMPANY['name']}", "short_name": APP_NAME, "start_url": "/?source=pwa", "scope": "/", "display": "standalone", "background_color": "#F6F8FC", "theme_color": "#0F4784", "lang": "en-IN",
            "description": "Internship readiness: an explained score, resume and interview help, practice and planning.", "categories": ["education", "productivity"],
            "icons": [{"src": "/static/img/icon-192.png", "sizes": "192x192", "type": "image/png"}, {"src": "/static/img/icon-512.png", "sizes": "512x512", "type": "image/png"},
                      {"src": "/static/img/icon-maskable-512.png", "sizes": "512x512", "type": "image/png", "purpose": "maskable"}],
            "shortcuts": [{"name": "My score", "url": "/score", "icons": icon}, {"name": "Daily practice", "url": "/practice", "icons": icon}, {"name": "Tracker", "url": "/tracker", "icons": icon}]}
    return Response(json.dumps(body, ensure_ascii=False), mimetype="application/manifest+json")


OFFLINE_PAGES = ["/", "/offline", "/tracker", "/interview"]


@web.get("/sw.js")
def service_worker():
    body = (STATIC / "js" / "sw.js").read_text(encoding="utf-8").replace("__ASSET__", current_app.extensions["ic_asset"]).replace("__PAGES__", json.dumps(OFFLINE_PAGES))
    return Response(body, mimetype="application/javascript", headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"})


@web.get("/favicon.ico")
def favicon():
    return send_from_directory(STATIC / "img", "favicon.ico", mimetype="image/x-icon")


@web.get("/robots.txt")
def robots():
    return Response(f"User-agent: *\nAllow: /\nDisallow: /api/\nDisallow: /admin\nDisallow: /me/\nDisallow: /m/\nDisallow: /s/\nSitemap: {APP_URL}/sitemap.xml\n", mimetype="text/plain")


PUBLIC_PAGES = ["/", "/score", "/resume", "/resume/builder", "/interview", "/practice", "/roadmap", "/tracker", "/profile-tools", "/letters", "/offers", "/programs", "/coach", "/campus", "/about", "/developers", "/feedback"]


@web.get("/sitemap.xml")
def sitemap():
    body = "".join(f"<url><loc>{APP_URL}{u}</loc></url>" for u in PUBLIC_PAGES)
    return Response(f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{body}</urlset>', mimetype="application/xml")


@web.get("/healthz")
def healthz():
    return jsonify(ok=True, app=APP_NAME, version=APP_VERSION, storage=store().kind, model=sv.weights(store()).kind)


# ================================================================== JSON API (public, no AI, nothing stored)
def _body() -> dict:
    d = request.get_json(silent=True)
    return d if isinstance(d, dict) else {}


@api.post("/score")
def api_score():
    use("calc")
    d = _body()
    stream, s, w = _score(d)
    if "cgpa" not in s.values:
        return jsonify(ok=False, error="cgpa is required"), 400
    return jsonify(ok=True, stream=stream, chance_percent=s.chance, stage=content.BANDS[s.band][0], used=s.values, contributions=s.parts, next_steps=s.steps, model=w.kind, note=content.NOT_A_GUARANTEE[0])


@api.post("/ats")
def api_ats():
    use("calc")
    d = _body()
    text = str(d.get("resume", ""))[:40000]
    if len(text) < 80:
        return jsonify(ok=False, error="resume text of at least 80 characters is required"), 400
    a = rs.ats(text, str(d.get("job", ""))[:12000])
    a["issues"] = [tr(ISSUES[k], "en").format(d=v) for k, v in a["issues"]]
    return jsonify(ok=True, **a, note="An ATS-style check. Real company software differs.")


@api.post("/offer-check")
def api_offer():
    use("calc")
    r = checks.check_offer(str(_body().get("text", ""))[:8000])
    return jsonify(ok=True, level=r["level"], reasons=[{"flag": x["key"], "why": checks.FLAG_TEXT[x["key"]][0], "found": x["quote"]} for x in r["flags"]], note="Finding no signs does not prove an offer is genuine.")


@api.get("/programs")
def api_programs():
    return jsonify(ok=True, checked=CHECKED, programs=[{"name": p["name"], "for": p["for"][0], "opens": p["open"].isoformat() if p["open"] else None, "closes": p["close"].isoformat() if p["close"] else None,
                                                       "status": content.STATUS[p["status"]][0], "usual_time": p.get("window", ("",))[0], "url": p["url"]} for p in content.PROGRAMS])


@api.get("/practice")
def api_practice():
    use("calc")
    section = request.args.get("section") if request.args.get("section") in practice.SECTIONS else "aptitude"
    lg = request.args.get("lang", "en")
    return jsonify(ok=True, questions=[{k: q[k] for k in ("id", "section", "q", "opts", "ans", "exp")} for q in (practice.question(i, lg) for i in practice.pick(section, 5, secrets.token_hex(4)))])


@api.get("/health")
def api_health():
    return jsonify(ok=True, app=APP_NAME, version=APP_VERSION, by=COMPANY["name"], docs=f"{APP_URL}/developers")
