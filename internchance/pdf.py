"""PDFs and the share picture: career report, ATS-friendly resume and the score card (PNG).
fpdf2 with HarfBuzz shaping and Noto fonts, so Hindi and right-to-left Urdu print correctly."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from fpdf import FPDF

from . import APP_NAME, APP_URL, COMPANY, FONTS, STATIC, content, pdfium
from .content import tr

NAVY, AMBER, INK, MUTED, GREEN, RED, SOFT = (15, 71, 132), (242, 169, 59), (20, 35, 31), (91, 107, 122), (31, 138, 76), (179, 38, 30), (238, 243, 250)
FONT_FILES = {"Latin": ("NotoSans-Regular.ttf", "NotoSans-Bold.ttf"), "Deva": ("NotoSansDevanagari-Regular.ttf", "NotoSansDevanagari-Bold.ttf"),
              "Arab": ("NotoNaskhArabic-Regular.ttf", "NotoNaskhArabic-Bold.ttf")}
IST = timezone(timedelta(hours=5, minutes=30))


def has_arabic(text: str) -> bool:
    return any("\u0600" <= ch <= "\u06ff" or "\ufb50" <= ch <= "\ufeff" for ch in text or "")


def family(text: str) -> str:
    return "Arab" if has_arabic(text) else "Deva" if any("\u0900" <= ch <= "\u097f" for ch in text or "") else "Latin"


class Doc(FPDF):
    def __init__(self, fmt="A4", margin: float = 16, orientation: str = "P"):
        super().__init__(orientation=orientation, unit="mm", format=fmt)
        for fam, (reg, bold) in FONT_FILES.items():
            self.add_font(fam, "", str(FONTS / reg))
            self.add_font(fam, "B", str(FONTS / bold))
        self.set_fallback_fonts(["Latin", "Deva", "Arab"], exact_match=False)
        self.set_auto_page_break(True, margin=margin)
        self.set_margins(margin, margin, margin)

    def line_of(self, text: str, size: float = 11, bold: bool = False, color=INK, align: str = "L", h: float | None = None, x: float | None = None, w: float | None = None):
        rtl = has_arabic(text)
        self.set_text_shaping(True, direction="rtl" if rtl else "ltr")
        self.set_font(family(text), "B" if bold else "", size)
        self.set_text_color(*color)
        if x is not None:
            self.set_x(x)
        self.multi_cell(w or self.epw, h or size * 0.52, text, align="R" if rtl and align == "L" else align, new_x="LMARGIN", new_y="NEXT")


def _logo(pdf: Doc, x: float, y: float, w: float) -> None:
    logo = STATIC / "img" / "icon-192.png"
    if logo.exists():
        pdf.image(str(logo), x=x, y=y, w=w, h=w)


def report(name: str, stream: str, s, labels: dict[str, str], kind_note: str, lang: str = "en", plan: list[dict] | None = None, role: str = "", ats: str = "") -> bytes:
    pdf = Doc()
    pdf.add_page()
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, pdf.w, 24, "F")
    pdf.set_fill_color(*AMBER)
    pdf.rect(0, 24, pdf.w, 1.4, "F")
    _logo(pdf, 16, 5, 14)
    pdf.set_y(6)
    pdf.line_of(APP_NAME, 16, True, (255, 255, 255), x=34)
    pdf.line_of(f"by {COMPANY['name']}", 9.5, False, (220, 232, 247), x=34)
    pdf.set_y(32)
    t = lambda en, hi, ur: tr((en, hi, ur), lang)  # noqa: E731
    pdf.line_of(t("Career report", "करियर रिपोर्ट", "کیریئر رپورٹ"), 18, True, NAVY)
    who = " · ".join(x for x in (name, tr(content.STREAMS[stream]["name"], lang), datetime.now(IST).strftime("%d %b %Y")) if x)
    pdf.line_of(who, 10.5, False, MUTED)
    pdf.ln(4)
    y = pdf.get_y()
    pdf.set_fill_color(*SOFT)
    pdf.rect(16, y, pdf.epw, 34, "F")
    pdf.set_y(y + 4)
    pdf.line_of(t("Calculated shortlist chance", "गणना की गई शॉर्टलिस्ट संभावना", "حساب شدہ شارٹ لسٹ امکان"), 10.5, False, MUTED, "C")
    pdf.line_of(f"{s.chance:g}%  ·  {tr(content.BANDS[s.band], lang)}", 22, True, NAVY, "C", 11)
    pdf.line_of(tr(content.NOT_A_GUARANTEE, lang), 10, True, RED, "C")
    pdf.set_y(y + 38)
    pdf.line_of(kind_note, 9.5, False, MUTED)
    pdf.ln(4)

    def head(text: str) -> None:
        if pdf.get_y() > pdf.h - 45:
            pdf.add_page()
        pdf.line_of(text, 13, True, NAVY)
        pdf.set_draw_color(*AMBER)
        pdf.line(16, pdf.get_y() + 0.6, pdf.w - 16, pdf.get_y() + 0.6)
        pdf.ln(3)

    head(t("What moved the score", "स्कोर किससे बदला", "اسکور کس سے بدلا"))
    pdf.line_of(t("Points compared with a typical student in the practice data.", "अभ्यास डेटा के सामान्य छात्र की तुलना में अंक।", "مشقی ڈیٹا کے عام طالب علم کے مقابلے میں پوائنٹس۔"), 9.5, False, MUTED)
    pdf.ln(1)
    for p in s.parts:
        up = p["points"] >= 0
        pdf.line_of(f"{labels[p['name']]}: {content.show(stream, p['name'], p['value'], lang)}   ({'+' if up else ''}{p['points']:g})", 11, False, GREEN if p["points"] > 0.4 else RED if p["points"] < -0.4 else INK)
    pdf.ln(3)
    head(t("What helps most next", "आगे सबसे ज़्यादा क्या मदद करेगा", "آگے سب سے زیادہ کیا مدد کرے گا"))
    for x in s.steps:
        pdf.line_of(f"{labels[x['name']]}: {content.show(stream, x['name'], x['from'], lang)}  >  {content.show(stream, x['name'], x['to'], lang)}  (+{x['gain']:g})", 11, True)
        pdf.line_of(tr(content.STEP_TIPS[x["name"]], lang), 10.5, False, MUTED)
        pdf.ln(1)
    if ats:
        pdf.ln(2)
        head(t("Resume check", "रिज़्यूमे जाँच", "ریزیومے جانچ"))
        pdf.line_of(t(f"ATS-style score: {ats}/100. Real company software differs.", f"ATS जैसा स्कोर: {ats}/100। कंपनियों का असली सॉफ़्टवेयर अलग होता है।", f"ATS جیسا اسکور: {ats}/100۔ کمپنیوں کا اصل سافٹ ویئر مختلف ہوتا ہے۔"), 11)
    if plan:
        pdf.ln(2)
        head(t("Roadmap", "रोडमैप", "روڈ میپ") + (f": {role}" if role else ""))
        for w in plan:
            what = ", ".join(k["name"] for k in w["skills"]) if w["kind"] == "learn" else t("Build one project", "एक प्रोजेक्ट बनाइए", "ایک پروجیکٹ بنائیں") if w["kind"] == "project" else t("Polish, publish and apply", "सुधारिए, प्रकाशित कीजिए, आवेदन कीजिए", "بہتر کریں، شائع کریں، درخواست دیں")
            pdf.line_of(f"{t('Week', 'हफ़्ता', 'ہفتہ')} {w['week']}: {what}", 11)
    pdf.ln(5)
    pdf.line_of(tr(content.NOT_A_GUARANTEE, lang), 9.5, True, RED, "C")
    pdf.line_of(f"{APP_URL} · SDG 8 · SDG 4 · {COMPANY['name']}", 8.5, False, MUTED, "C")
    return bytes(pdf.output())


def resume(d: dict) -> bytes:
    """One column, standard headings, real text: the layout resume software reads most reliably."""
    pdf = Doc(margin=15)
    pdf.add_page()
    pdf.line_of(d["name"], 20, True, INK, "C", 9)
    contact = " | ".join(x for x in (d["phone"], d["email"], d["place"], d["linkedin"], d["github"]) if x)
    if contact:
        pdf.line_of(contact, 9.5, False, MUTED, "C")
    pdf.ln(2)

    def head(text: str) -> None:
        pdf.ln(1.5)
        pdf.line_of(text.upper(), 11, True, NAVY)
        pdf.set_draw_color(*NAVY)
        pdf.set_line_width(0.25)
        pdf.line(15, pdf.get_y() + 0.3, pdf.w - 15, pdf.get_y() + 0.3)
        pdf.ln(1.6)

    def item(b: dict) -> None:
        y, right = pdf.get_y(), b.get("right", "")
        pdf.line_of(b["title"], 10.5, True, w=pdf.epw - (42 if right else 0))
        end = pdf.get_y()
        if right:
            pdf.set_y(y)
            pdf.line_of(right, 9.5, False, MUTED, "R")
            pdf.set_y(max(end, pdf.get_y()))
        for p in b["points"]:
            pdf.line_of(f"•  {p}", 10.2, x=18, w=pdf.epw - 3, h=5)
        pdf.ln(1)

    if d["summary"]:
        head("Summary")
        pdf.line_of(d["summary"], 10.2, h=5)
    if d["skills"]:
        head("Skills")
        pdf.line_of(d["skills"], 10.2, h=5)
    for title, key in (("Education", "education"), ("Experience", "experience"), ("Projects", "projects")):
        if d[key]:
            head(title)
            for b in d[key]:
                item(b)
    for title, key in (("Certifications", "certs"), ("Achievements", "extra")):
        if d[key]:
            head(title)
            for p in d[key]:
                pdf.line_of(f"•  {p}", 10.2, x=18, w=pdf.epw - 3, h=5)
    pdf.set_title(f"{d['name']} - Resume")
    pdf.set_author(d["name"])
    return bytes(pdf.output())


def card(chance: float, band: str, stream: str, lang: str = "en", name: str = "") -> bytes:
    """1200 x 630 picture for WhatsApp, LinkedIn and Instagram."""
    pdf = Doc(fmt=(90, 171.43), margin=8, orientation="L")
    pdf.set_auto_page_break(False)
    pdf.add_page()
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, pdf.w, pdf.h, "F")
    pdf.set_fill_color(10, 51, 97)
    pdf.ellipse(pdf.w - 62, -30, 100, 100, "F")
    pdf.set_fill_color(*AMBER)
    pdf.rect(0, pdf.h - 2.4, pdf.w, 2.4, "F")
    _logo(pdf, 8, 7, 12)
    pdf.set_y(8)
    pdf.line_of(APP_NAME, 15, True, (255, 255, 255), x=23)
    pdf.line_of(f"by {COMPANY['name']}", 8, False, (205, 221, 242), x=23)
    pdf.set_y(25)
    title = tr(("My internship readiness", "मेरी इंटर्नशिप तैयारी", "میری انٹرنشپ تیاری"), lang)
    pdf.line_of(f"{name}: {title}" if name else title, 13, False, (220, 232, 247), "L")
    pdf.line_of(f"{chance:g}%", 48, True, AMBER, "L" if lang != "ur" else "R", 20)
    pdf.line_of(f"{tr(content.BANDS[band], lang)} · {tr(content.STREAMS[stream]['name'], lang)}", 14, True, (255, 255, 255))
    pdf.set_y(pdf.h - 19)
    pdf.line_of(tr(content.NOT_A_GUARANTEE, lang), 9.5, True, (255, 226, 176))
    pdf.line_of(APP_URL.replace("https://", ""), 9, False, (205, 221, 242))
    return pdfium.first_page_png(bytes(pdf.output()), 1200)
