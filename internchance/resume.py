"""Resume tools that need no AI: read a PDF, fill the profile, check it like an ATS filter does,
and show what a recruiter sees first. Files are read in memory and never stored."""

from __future__ import annotations

import re

from . import content, pdfium

MAX_BYTES = 5 * 1024 * 1024
MAX_PAGES = 8
SECTIONS = {
    "education": r"education|academics?|qualifications?", "skills": r"(?:technical |key |core )?skills|technologies|tech stack",
    "projects": r"(?:academic |personal |key )?projects?|portfolio", "experience": r"(?:work |professional |internship )?experience|internships?|employment",
    "certs": r"certifications?|certificates?|courses|training", "events": r"hackathons?|achievements?|awards?|activities|extracurriculars?|competitions?",
    "summary": r"summary|objective|profile|about me",
}
_HEAD = {k: re.compile(rf"^\W*(?:{v})\b[^a-z]{{0,3}}(?:(?:&|and|/)\s*[\w ]+)?\W*$", re.I) for k, v in SECTIONS.items()}
VERBS = ("achieved analysed analyzed automated built created cut delivered deployed designed developed drafted edited engineered founded handled improved implemented "
         "increased integrated launched led managed mentored migrated optimised optimized organised organized planned presented produced published raised reduced "
         "researched resolved shipped solved streamlined taught tested trained wrote won").split()
WEAK = ("responsible for", "worked on", "helped", "participated in", "hard working", "hardworking", "team player", "familiar with", "basic knowledge", "duties included")
STOP = set("a an and are as at be by for from has have in is it its of on or our that the their this to we will with you your must should can able who all any etc using use used role "
           "work working team company candidate candidates job intern internship experience skills skill years year good strong knowledge understanding ability requirements responsibilities "
           "preferred plus join looking required including related field degree student students other more new within based across help about not into also such least one two month months "
           "stipend apply position opportunity environment excellent basic".split())


class ResumeError(Exception):
    """key is one of: too_big, not_pdf, no_text, locked."""


def read_pdf(data: bytes) -> str:
    if len(data) > MAX_BYTES:
        raise ResumeError("too_big")
    if not data.lstrip()[:5].startswith(b"%PDF"):
        raise ResumeError("not_pdf")
    try:
        pages, links = pdfium.text_and_links(data, MAX_PAGES)
    except PermissionError as exc:
        raise ResumeError("locked") from exc
    except Exception as exc:  # noqa: BLE001 - a broken file
        raise ResumeError("not_pdf") from exc
    text = "\n".join(pages).strip()
    if len(text) < 80:
        raise ResumeError("no_text")
    extra = [u for u in dict.fromkeys(links) if u.startswith("http") and u not in text]
    return (text + ("\n" + "\n".join(extra) if extra else ""))[:40000]


def split_sections(text: str) -> dict[str, list[str]]:
    out: dict[str, list[str]] = {"top": []}
    cur = "top"
    for raw in text.splitlines():
        line = raw.strip()
        if not line:
            continue
        hit = next((k for k, rx in _HEAD.items() if len(line) < 45 and rx.match(line)), None)
        if hit:
            cur = hit
            out.setdefault(cur, [])
        else:
            out[cur].append(line)
    return out


def _word(term: str) -> re.Pattern:
    return re.compile(rf"(?<![\w+#.]){re.escape(term.lower())}(?![\w+#])")


_SKILL_RX = {s: [_word(s)] + [_word(a) for a in content.ALIASES.get(s, [])] for s in content.all_skills()}


def find_skills(text: str) -> list[str]:
    low = re.sub(r"\s+", " ", text.lower())
    return [s for s, rxs in _SKILL_RX.items() if any(rx.search(low) for rx in rxs)]


_BULLET = re.compile(r"^\s*(?:[•●▪◦‣·*\-–]|\d+[.)])\s+")


def _entries(lines: list[str]) -> int:
    """Rough count of items in a section: title lines that are not bullets, else the bullets."""
    titles = [ln for ln in lines if not _BULLET.match(ln) and len(ln) < 110 and (re.search(r"\b(?:19|20)\d\d\b|[|–—]| - |github|http", ln, re.I))]
    bullets = [ln for ln in lines if _BULLET.match(ln)]
    plain = [ln for ln in lines if not _BULLET.match(ln) and len(ln) < 70]
    return len(titles) or (len(plain) if bullets and plain else len(bullets) or len(plain))


def parse(text: str) -> dict:
    """What can be read with rules. Every value is a guess that the person can correct."""
    secs = split_sections(text)
    out: dict = {"skills": find_skills(text)}
    m = re.search(r"\b(?:CGPA|GPA|CPI|SGPA)\b\D{0,12}(\d{1,2}(?:\.\d{1,2})?)", text, re.I) or re.search(r"(\d\.\d{1,2})\s*/\s*10\b", text)
    if m and 0 < float(m.group(1)) <= 10:
        out["cgpa"] = float(m.group(1))
    for key, sec, top in (("projects", "projects", 6), ("internships", "experience", 3), ("certs", "certs", 5)):
        if secs.get(sec):
            out[key] = min(_entries(secs[sec]), top)
    n = len(re.findall(r"hackathon|robocon|moot court|case competition|contest", text, re.I))
    if n:
        out["events"] = min(n, 4)
    m = re.search(r"(?:solved|completed)\s+(?:over\s+|more than\s+)?(\d{2,4})\s*\+?\s*(?:dsa|leetcode|coding|problems|questions)", text, re.I) or \
        re.search(r"(\d{2,4})\s*\+?\s*(?:dsa |leetcode |coding )?(?:problems|questions)", text, re.I)
    if m:
        out["dsa_solved"] = min(int(m.group(1)), 5000)
    for key, rx in (("github", r"github\.com/([A-Za-z0-9-]{1,39})"), ("leetcode", r"leetcode\.com/(?:u/)?([A-Za-z0-9_-]{2,30})"),
                    ("codeforces", r"codeforces\.com/profile/([A-Za-z0-9_.-]{3,24})")):
        m = re.search(rx, text, re.I)
        if m:
            out[key] = m.group(1)
    if out.get("github") or re.search(r"behance\.net|dribbble\.com|portfolio", text, re.I):
        out["portfolio"] = 1
    return out


def job_terms(jd: str) -> tuple[list[str], list[str]]:
    """(known skills, other repeated words) in a job description."""
    skills = find_skills(jd)
    known = " ".join(skills).lower()
    counts: dict[str, int] = {}
    for w in re.findall(r"[a-zA-Z][a-zA-Z+#]{3,}", jd.lower()):
        if w not in STOP and w not in known:
            counts[w] = counts.get(w, 0) + 1
    return skills, [w for w, n in sorted(counts.items(), key=lambda kv: -kv[1]) if n >= 2][:10]


def ats(text: str, jd: str = "") -> dict:
    """0-100 from five plain checks. Real ATS software differs from company to company."""
    low = text.lower()
    secs = split_sections(text)
    words = len(re.findall(r"\w+", text))
    # Course lists and skill lists are not achievements, so only the other sections are judged.
    bullets = [ln for k, rows in secs.items() if k not in ("certs", "skills", "education") for ln in rows if _BULLET.match(ln)]
    verbs = [ln for ln in bullets if (re.findall(r"[a-z]+", ln.lower()) or [""])[0] in VERBS]
    numbers = [ln for ln in bullets if re.search(r"\d", _BULLET.sub("", ln))]
    weak = [w for w in WEAK if w in low]
    issues: list[tuple[str, str]] = []  # (key, detail)
    have = {k: bool(secs.get(k)) for k in ("education", "skills", "projects", "experience")}
    sections = 20 * (have["education"] + have["skills"] + (have["projects"] or have["experience"])) / 3
    for k in ("education", "skills"):
        if not have[k]:
            issues.append(("section", k))
    if not (have["projects"] or have["experience"]):
        issues.append(("section", "projects"))
    email = bool(re.search(r"[\w.+-]+@[\w-]+\.\w+", text))
    phone = bool(re.search(r"(?:\+?\d[\s-]?){10,13}", text))
    link = bool(re.search(r"linkedin\.com|github\.com|behance|dribbble|https?://", low))
    contact = 5 * email + 5 * phone + 5 * link
    for ok, key in ((email, "email"), (phone, "phone"), (link, "link")):
        if not ok:
            issues.append((key, ""))
    share = lambda part: len(part) / len(bullets) if bullets else 0  # noqa: E731
    writing = 15 * min(1, share(verbs) / 0.6) + 10 * min(1, share(numbers) / 0.4)
    if not bullets:
        issues.append(("bullets", ""))
    else:
        if share(verbs) < 0.6:
            issues.append(("verbs", f"{len(verbs)}/{len(bullets)}"))
        if share(numbers) < 0.4:
            issues.append(("numbers", f"{len(numbers)}/{len(bullets)}"))
    if weak:
        issues.append(("weak", ", ".join(weak[:4])))
    length = 10 if 180 <= words <= 800 else 5 if 100 <= words <= 1200 else 0
    if length < 10:
        issues.append(("short" if words < 180 else "long", str(words)))
    mine = find_skills(text)
    out = {"words": words, "bullets": len(bullets), "skills": mine, "has_jd": bool(jd.strip())}
    base = sections + contact + writing + length  # out of 70
    if out["has_jd"]:
        need, other = job_terms(jd)
        found = [s for s in need if s in mine]
        o_found = [w for w in other if re.search(rf"\b{re.escape(w)}", low)]
        got, total = 2 * len(found) + len(o_found), 2 * len(need) + len(other)
        cover = got / total if total else 0
        out |= {"found": found, "missing": [s for s in need if s not in mine], "words_missing": [w for w in other if w not in o_found], "match": round(100 * cover)}
        base += 30 * cover
        if out["missing"]:
            issues.append(("missing", ", ".join(out["missing"][:8])))
    else:
        base = base * 100 / 70
    out |= {"score": round(max(0, min(100, base))), "issues": issues, "weak_lines": [ln for ln in bullets if ln not in verbs or ln not in numbers][:6]}
    return out


def six_seconds(text: str) -> dict:
    """The first things an eye lands on: the top lines, the first headings, and what is hidden lower down."""
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    top = lines[:6]
    order = []
    for ln in lines:
        hit = next((k for k, rx in _HEAD.items() if len(ln) < 45 and rx.match(ln)), None)
        if hit and hit not in order:
            order.append(hit)
    third = max(8, len(lines) // 3)
    early, late = "\n".join(lines[:third]), "\n".join(lines[third:])
    seen, hidden = find_skills(early), [s for s in find_skills(late) if s not in find_skills(early)]
    proof = [_BULLET.sub("", ln) for ln in lines[third:] if _BULLET.match(ln) and re.search(r"\d+\s*%|\d{2,}\+?|₹|won|rank|first", ln, re.I)][:3]
    return {"top": top, "order": order, "seen": seen[:8], "hidden": hidden[:8], "proof": proof,
            "link_early": bool(re.search(r"github|linkedin|http|behance", early, re.I))}


# ------------------------------------------------------------------ resume builder input
def lines_of(text: str, n: int = 12, width: int = 220) -> list[str]:
    return [_BULLET.sub("", ln).strip()[:width] for ln in (text or "").splitlines() if ln.strip()][:n]


def blocks(text: str, n: int = 6) -> list[dict]:
    """'Title | date' followed by bullet lines; an empty line starts the next item."""
    out: list[dict] = []
    for chunk in re.split(r"\n\s*\n", (text or "").strip())[:n]:
        rows = lines_of(chunk, 8)
        if rows:
            head, _, right = rows[0].partition("|")
            out.append({"title": head.strip(), "right": right.strip(), "points": rows[1:]})
    return out
