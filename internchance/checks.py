"""Rule-based helpers: fake offer check, PM Internship Scheme check, roadmap, offer comparison,
calendar files and class scoring. No AI and no storage."""

from __future__ import annotations

import csv
import hashlib
import io
import re
from datetime import UTC, date, datetime, timedelta

from . import APP_URL, content, model

# ------------------------------------------------------------------ fake internship check
_NO = r"(?:no|not|never|without|zero|free of|nil|don't|do not|does not|won't|neither|isn't|n't)"
FLAGS = [
    ("fee", 45, r"(?:registration|processing|security|refundable|training|application|enrol?lment|joining|onboarding|document|verification|laptop|kit|certificate|placement)\s*(?:fees?|charges?|deposit|amount|payment)|\bpay\b[^.\n]{0,25}(?:₹|rs\.?|inr)\s*[\d,]+|(?:₹|rs\.?|inr)\s*[\d,]+[^.\n]{0,30}\b(?:fees?|deposit|refundable)\b"),
    ("bank", 40, r"\botp\b|\bcvv\b|\batm pin\b|\bupi pin\b|net ?banking password|(?:share|send)[^.\n]{0,30}(?:aadhaa?r|pan card|bank details|account number)"),
    ("guarantee", 20, r"guaranteed (?:job|placement|selection|internship|income)|100 ?% (?:job|placement|selection)|sure shot"),
    ("no_interview", 15, r"(?:no|without(?: any)?) interview|direct(?:ly)? (?:selection|selected|joining)|selected without"),
    ("chat_only", 15, r"\b(?:whats ?app|telegram)\b[^.\n]{0,40}(?:only|group|contact|message|join|hr\b|number)|(?:contact|message|join|text)[^.\n]{0,30}\b(?:whats ?app|telegram)\b"),
    ("free_mail", 12, r"[\w.+-]+@(?:gmail|yahoo|hotmail|outlook|rediffmail)\.\w+"),
    ("hurry", 12, r"only \d+ (?:seats|slots)|last (?:few )?(?:seats|slots|chance)|within (?:\d+|one|two) hours?|urgent(?:ly)? (?:reply|respond|confirm|pay)|offer expires today"),
    ("tasks", 45, r"(?:like|rate|review)[^.\n]{0,25}(?:youtube|videos?|hotels?|products?)[^.\n]{0,30}(?:earn|paid|₹|rs)|prepaid task|earn[^.\n]{0,20}(?:₹|rs\.?)\s*[\d,]+\s*(?:per day|daily|a day)"),
    ("sell", 12, r"(?:sell|refer|recruit|enrol?l)[^.\n]{0,25}(?:\d+ )?(?:students|friends|people|courses)[^.\n]{0,40}(?:stipend|certificate|target)|target based stipend"),
    ("short_link", 8, r"\b(?:bit\.ly|tinyurl\.com|t\.ly|cutt\.ly|rb\.gy)/"),
]
FLAG_TEXT = {
    "fee": ("It asks for money. Real internships pay you or cost nothing; they never charge a fee or deposit.", "यह पैसे माँगता है। असली इंटर्नशिप कभी फ़ीस या डिपॉज़िट नहीं लेती।", "یہ پیسے مانگتا ہے۔ اصل انٹرنشپ کبھی فیس یا ڈپازٹ نہیں لیتی۔"),
    "bank": ("It asks for secret or identity details (OTP, PIN, Aadhaar, bank). Never send these to get selected.", "यह गुप्त या पहचान की जानकारी माँगता है (OTP, PIN, आधार, बैंक)। चयन के लिए कभी न भेजें।", "یہ خفیہ یا شناختی معلومات مانگتا ہے (OTP، PIN، آدھار، بینک)۔ انتخاب کے لیے کبھی نہ بھیجیں۔"),
    "guarantee": ("It promises a guaranteed job or selection. Nobody honest can promise that.", "यह पक्की नौकरी या चयन का वादा करता है। ईमानदार व्यक्ति ऐसा वादा नहीं कर सकता।", "یہ پکی نوکری یا انتخاب کا وعدہ کرتا ہے۔ کوئی ایماندار ایسا وعدہ نہیں کر سکتا۔"),
    "no_interview": ("Selection without any interview or test is unusual.", "बिना इंटरव्यू या टेस्ट के चयन असामान्य है।", "بغیر انٹرویو یا ٹیسٹ کے انتخاب غیر معمولی ہے۔"),
    "chat_only": ("Contact is only on WhatsApp or Telegram. Ask for an official email and check the company's site.", "संपर्क सिर्फ़ WhatsApp या Telegram पर है। आधिकारिक ईमेल माँगें और कंपनी की साइट देखें।", "رابطہ صرف WhatsApp یا Telegram پر ہے۔ سرکاری ای میل مانگیں اور کمپنی کی سائٹ دیکھیں۔"),
    "free_mail": ("The email is a free address, not the company's own domain. Small firms do this too, so check further.", "ईमेल मुफ़्त पते से है, कंपनी के डोमेन से नहीं। छोटी कंपनियाँ भी ऐसा करती हैं, इसलिए और जाँचें।", "ای میل مفت پتے سے ہے، کمپنی کے ڈومین سے نہیں۔ چھوٹی کمپنیاں بھی ایسا کرتی ہیں، اس لیے مزید جانچیں۔"),
    "hurry": ("It pushes you to hurry. Pressure is a common trick.", "यह जल्दी करने का दबाव डालता है। यह आम चाल है।", "یہ جلدی کرنے کا دباؤ ڈالتا ہے۔ یہ عام چال ہے۔"),
    "tasks": ("'Like videos and earn' or prepaid tasks are a known fraud pattern.", "'वीडियो लाइक करो, पैसे कमाओ' या प्रीपेड टास्क जानी-पहचानी ठगी है।", "'ویڈیو لائک کرو، پیسے کماؤ' یا پری پیڈ ٹاسک جانا پہچانا فراڈ ہے۔"),
    "sell": ("The stipend depends on selling or recruiting others.", "स्टाइपेंड बेचने या दूसरों को जोड़ने पर निर्भर है।", "وظیفہ بیچنے یا دوسروں کو جوڑنے پر منحصر ہے۔"),
    "short_link": ("It hides the real web address behind a short link.", "यह असली वेब पता छोटे लिंक में छिपाता है।", "یہ اصل ویب پتہ مختصر لنک میں چھپاتا ہے۔"),
    "stipend": ("The stipend looks very high for a beginner internship with no skill test.", "बिना स्किल टेस्ट वाली शुरुआती इंटर्नशिप के लिए स्टाइपेंड बहुत ज़्यादा लगता है।", "بغیر مہارت ٹیسٹ والی ابتدائی انٹرنشپ کے لیے وظیفہ بہت زیادہ لگتا ہے۔"),
}
OFFER_LEVEL = {
    "high": ("High risk: do not pay or share details", "ज़्यादा ख़तरा: पैसे या जानकारी न दें", "زیادہ خطرہ: پیسے یا معلومات نہ دیں"),
    "medium": ("Be careful: check before you reply", "सावधान: जवाब से पहले जाँचें", "احتیاط: جواب سے پہلے جانچیں"),
    "low": ("No common warning signs found", "कोई आम चेतावनी संकेत नहीं मिला", "کوئی عام خطرے کی علامت نہیں ملی"),
}
OFFER_NEXT = [
    ("Find the company's own website yourself and look for the same opening on its careers page.", "कंपनी की वेबसाइट ख़ुद खोजें और वही जगह careers पेज पर देखें।", "کمپنی کی ویب سائٹ خود تلاش کریں اور وہی جگہ careers صفحے پر دیکھیں۔"),
    ("Check the company on the MCA portal (mca.gov.in) and ask your placement cell.", "कंपनी को MCA पोर्टल (mca.gov.in) पर जाँचें और प्लेसमेंट सेल से पूछें।", "کمپنی کو MCA پورٹل (mca.gov.in) پر جانچیں اور پلیسمنٹ سیل سے پوچھیں۔"),
    ("Already paid? Call 1930 at once and report at cybercrime.gov.in. Quick reports have the best chance of stopping the money.", "पैसे दे चुके हैं? तुरंत 1930 पर कॉल करें और cybercrime.gov.in पर शिकायत करें। जल्दी शिकायत से पैसा रुकने की संभावना ज़्यादा है।",
     "پیسے دے چکے ہیں؟ فوراً 1930 پر کال کریں اور cybercrime.gov.in پر شکایت کریں۔ جلدی شکایت سے پیسہ رکنے کا امکان زیادہ ہے۔"),
]


def check_offer(text: str) -> dict:
    low = " " + re.sub(r"[ \t]+", " ", (text or "").lower()) + " "
    found, points = [], 0
    for key, weight, rx in FLAGS:
        for m in re.finditer(rx, low):
            before = low[max(0, m.start() - 45): m.start()]
            if key in ("fee", "bank", "sell") and re.search(rf"\b{_NO}\b(?:\s+[\w-]+){{0,4}}\s*$", before):
                continue
            found.append({"key": key, "quote": m.group().strip()[:80]})
            points += weight
            break
    pay = [int(x.replace(",", "")) for x in re.findall(r"(?:₹|rs\.?|inr)\s*([\d,]{4,9})\s*(?:/|per|a)?\s*-?\s*(?:month|monthly|pm\b)", low) if x.replace(",", "").isdigit()]
    if pay and max(pay) >= 60000 and not re.search(r"test|assessment|interview|coding round", low):
        found.append({"key": "stipend", "quote": f"₹{max(pay):,}"})
        points += 15
    level = "high" if points >= 40 else "medium" if points >= 12 else "low"
    return {"level": level, "points": min(points, 100), "flags": found}


# ------------------------------------------------------------------ PM Internship Scheme
def pmis(age, study: str, job: bool, premier: bool, prof: bool, scheme: bool, income: bool, govt: bool, indian: bool = True) -> dict:
    """study: none (not studying), distance, final (final-year full-time), full (other full-time), school (has not passed Class 10)."""
    n = model.number(age)
    no, ask = [], []
    if n is None or not 18 <= n <= 25:
        no.append(("Age must be 18 to 25 on the day you apply.", "आवेदन के दिन उम्र 18 से 25 होनी चाहिए।", "درخواست کے دن عمر 18 سے 25 ہونی چاہیے۔"))
    if not indian:
        no.append(("The scheme is for Indian citizens.", "योजना भारतीय नागरिकों के लिए है।", "اسکیم بھارتی شہریوں کے لیے ہے۔"))
    if study == "school":
        no.append(("You need to have passed at least Class 10.", "कम से कम कक्षा 10 पास होना ज़रूरी है।", "کم از کم کلاس 10 پاس ہونا ضروری ہے۔"))
    if study == "full":
        no.append(("Full-time students can apply only in their final year.", "फ़ुल-टाइम छात्र सिर्फ़ अंतिम वर्ष में आवेदन कर सकते हैं।", "کل وقتی طلبہ صرف آخری سال میں درخواست دے سکتے ہیں۔"))
    if study == "final":
        ask.append(("Final-year students need a no-objection certificate (NOC) from their college.", "अंतिम वर्ष के छात्रों को कॉलेज से NOC चाहिए।", "آخری سال کے طلبہ کو کالج سے NOC چاہیے۔"))
    if job:
        no.append(("You must not be in a full-time job.", "आप फ़ुल-टाइम नौकरी में नहीं होने चाहिए।", "آپ کل وقتی نوکری میں نہیں ہونے چاہئیں۔"))
    if premier:
        no.append(("Graduates of IITs, IIMs, NLUs, IISERs, NIDs, IIITs and IISc are excluded.", "IIT, IIM, NLU, IISER, NID, IIIT और IISc के स्नातक शामिल नहीं हैं।", "IIT، IIM، NLU، IISER، NID، IIIT اور IISc کے گریجویٹ شامل نہیں ہیں۔"))
    if prof:
        no.append(("Holders of CA, CMA, CS, MBBS, BDS, MBA, MPhil, PhD or similar are excluded.", "CA, CMA, CS, MBBS, BDS, MBA, MPhil, PhD जैसी डिग्री वाले शामिल नहीं हैं।", "CA، CMA، CS، MBBS، BDS، MBA، MPhil، PhD جیسی ڈگری والے شامل نہیں ہیں۔"))
    if scheme:
        no.append(("People in another government skill or internship scheme, or who finished NATS or NAPS, are excluded.", "किसी और सरकारी स्किल या इंटर्नशिप योजना में, या NATS/NAPS पूरा कर चुके लोग शामिल नहीं हैं।", "کسی اور سرکاری مہارت یا انٹرنشپ اسکیم میں، یا NATS/NAPS مکمل کر چکے لوگ شامل نہیں ہیں۔"))
    if income:
        no.append(("Family income above Rs 12 lakh in the last financial year is excluded.", "पिछले वित्त वर्ष में ₹12 लाख से ज़्यादा पारिवारिक आय वाले शामिल नहीं हैं।", "پچھلے مالی سال میں ₹12 لاکھ سے زیادہ خاندانی آمدنی والے شامل نہیں ہیں۔"))
    if govt:
        no.append(("A parent, spouse or you being a permanent government employee is excluded (contract staff are not counted).", "माता-पिता, पति/पत्नी या आप स्थायी सरकारी कर्मचारी हों तो शामिल नहीं (संविदा कर्मचारी नहीं गिने जाते)।", "والدین، شریک حیات یا آپ مستقل سرکاری ملازم ہوں تو شامل نہیں (کنٹریکٹ عملہ شمار نہیں ہوتا)۔"))
    return {"ok": not no, "no": no, "ask": ask}


# ------------------------------------------------------------------ skill gap and roadmap
def gap(role: str, mine: list[str]) -> dict:
    r = content.ROLES[role]
    have = {m.strip().lower() for m in mine if m.strip()}

    def got(skill: str) -> bool:
        return any(n in have for n in [skill.lower(), *content.ALIASES.get(skill, [])])

    found = [s for s in r["skills"] if got(s)]
    n = len(r["skills"])
    weight = {s: n - i + 2 for i, s in enumerate(r["skills"])}  # earlier in the list = asked more often
    return {"role": role, "found": found, "missing": [s for s in r["skills"] if s not in found],
            "match": round(100 * sum(weight[s] for s in found) / sum(weight.values()))}


def roadmap(role: str, mine: list[str], weeks: int = 8, hours: int = 8) -> dict:
    g = gap(role, mine)
    weeks, hours = max(2, min(16, int(weeks))), max(2, min(40, int(hours)))
    r = content.ROLES[role]
    learn_weeks = max(1, weeks - max(2, weeks // 4))
    todo = (g["missing"] or r["skills"][-3:])[: learn_weeks * 2 if hours >= 6 else learn_weeks]
    plan = []
    for w in range(1, weeks + 1):
        if w <= learn_weeks:
            lo, hi = (w - 1) * len(todo) // learn_weeks, w * len(todo) // learn_weeks
            now = todo[lo:hi] or todo[-1:]
            plan.append({"week": w, "kind": "learn", "skills": [{"name": s, "url": content.youtube(f"{s} tutorial for beginners")} for s in now], "hours": hours})
        else:
            plan.append({"week": w, "kind": "project" if w < weeks else "apply", "skills": [], "hours": hours})
    return g | {"plan": plan, "courses": [content.COURSES[c] for c in r["courses"]], "weeks": weeks, "hours": hours}


# ------------------------------------------------------------------ offers side by side
OFFER_PARTS = {"learning": 30, "money": 25, "ppo": 20, "brand": 10, "balance": 15}


def compare_offers(offers: list[dict]) -> list[dict]:
    """Money counts after living costs. Ratings are 1-5. Weights are fixed and shown on the page."""
    rows = []
    for o in offers:
        if not str(o.get("name", "")).strip():
            continue
        num = lambda k, d=0.0: max(0.0, model.number(o.get(k), d) or 0.0)  # noqa: B023, E731
        rows.append({"name": str(o["name"]).strip()[:60], "stipend": num("stipend"), "cost": num("cost"), "months": min(24, num("months", 2) or 2),
                     "left": num("stipend") - num("cost"), **{k: min(5, max(1, num(k, 3) or 3)) for k in ("learning", "ppo", "brand", "balance")}})
    if not rows:
        return []
    lefts = [r["left"] for r in rows]
    lo, hi = min(0, *lefts), max(1, *lefts)
    for r in rows:
        r["money"] = 1 + 4 * (r["left"] - lo) / (hi - lo)
        r["score"] = round(sum(w * (r[k] - 1) / 4 for k, w in OFFER_PARTS.items()))
        r["total"] = r["left"] * r["months"]
    return sorted(rows, key=lambda r: -r["score"])


# ------------------------------------------------------------------ calendar
def _ics_text(s: str) -> str:
    return s.replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", "\\n")


def _fold(line: str) -> str:
    raw, out = line.encode(), []
    while len(raw) > 73:
        cut = 73
        while raw[cut] & 0xC0 == 0x80:
            cut -= 1
        out.append(raw[:cut].decode())
        raw = b" " + raw[cut:]
    return "\r\n".join([*out, raw.decode()])


def ics(events: list[dict]) -> str:
    """events: title, date (date), url, note. All-day entries with a reminder one day before."""
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    lines = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Ibtidaa Tech//InternChance//EN", "CALSCALE:GREGORIAN"]
    for i, e in enumerate(events):
        d: date = e["date"]
        lines += ["BEGIN:VEVENT", f"UID:{d:%Y%m%d}-{i}-{hashlib.sha1(e['title'].encode()).hexdigest()[:10]}@internchance", f"DTSTAMP:{stamp}", f"DTSTART;VALUE=DATE:{d:%Y%m%d}",
                  f"DTEND;VALUE=DATE:{d + timedelta(days=1):%Y%m%d}", f"SUMMARY:{_ics_text(e['title'])}", f"DESCRIPTION:{_ics_text(e.get('note', ''))}",
                  f"URL:{e.get('url') or APP_URL}", "BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{_ics_text(e['title'])}", "TRIGGER:-P1D", "END:VALARM", "END:VEVENT"]
    return "\r\n".join(_fold(ln) for ln in [*lines, "END:VCALENDAR"]) + "\r\n"


# ------------------------------------------------------------------ a whole class at once (placement cell)
CSV_COLUMNS = ["name", "stream", "cgpa", "dsa_solved", "level", "projects", "events", "certs", "internships", "communication"]
CSV_MAX = 500


def safe_cell(v) -> str:
    """Spreadsheet programs run cells that start with these signs as formulas."""
    s = str(v)
    return "'" + s if s[:1] in "=+-@\t\r" and not re.fullmatch(r"[+-]?\d+(\.\d+)?", s) else s


def class_scores(data: bytes, weights: model.Weights) -> dict:
    try:
        text = data.decode("utf-8-sig")
    except UnicodeDecodeError:
        text = data.decode("latin-1")
    reader = csv.DictReader(io.StringIO(text))
    names = {(h or "").strip().lower().replace(" ", "_"): h for h in reader.fieldnames or []}
    if "name" not in names or "cgpa" not in names:
        raise ValueError("columns")
    rows, skipped = [], 0
    for raw in reader:
        if len(rows) >= CSV_MAX:
            break
        rec = {k: (raw.get(h) or "").strip() for k, h in names.items() if isinstance(raw.get(h), str)}
        vals = model.clean(rec)
        if not rec.get("name") or "cgpa" not in vals:
            skipped += 1
            continue
        s = model.score(rec, weights)
        stream = rec.get("stream", "").lower()
        rows.append({"name": rec["name"][:80], "stream": stream if stream in content.STREAMS else "tech", "chance": s.chance, "band": s.band,
                     "next": [x["name"] for x in s.steps if x["name"] not in ("referral", "cgpa")][:2], "values": vals})
    rows.sort(key=lambda r: r["chance"])
    bands = {b: sum(r["band"] == b for r in rows) for b in content.BANDS}
    gaps: dict[str, int] = {}
    for r in rows:
        for n in r["next"]:
            gaps[n] = gaps.get(n, 0) + 1
    return {"rows": rows, "skipped": skipped, "bands": bands, "gaps": sorted(gaps.items(), key=lambda kv: -kv[1])[:4],
            "average": round(sum(r["chance"] for r in rows) / len(rows), 1) if rows else 0}


def class_csv(result: dict) -> str:
    out = io.StringIO()
    w = csv.writer(out)
    w.writerow(["name", "stream", "calculated_chance_percent", "stage", "work_on_first", "work_on_next", "note"])
    for r in result["rows"]:
        nxt = (r["next"] + ["", ""])[:2]
        w.writerow([safe_cell(r["name"]), r["stream"], r["chance"], content.BANDS[r["band"]][0], *nxt, content.NOT_A_GUARANTEE[0]])
    return out.getvalue()
