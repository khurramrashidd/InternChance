"""All fixed content. Every text is a (English, Hindi, Urdu) tuple; tr() picks one.
Programme dates and the PM Internship Scheme rules were checked on the day in CHECKED."""

from __future__ import annotations

from datetime import date
from urllib.parse import quote_plus

LANGS = ("en", "hi", "ur")


def tr(text, lang: str = "en") -> str:
    if isinstance(text, str):
        return text
    return text[LANGS.index(lang) if lang in LANGS else 0]


def youtube(query: str) -> str:
    return "https://www.youtube.com/results?search_query=" + quote_plus(query)


# The one sentence that must sit next to every result.
NOT_A_GUARANTEE = (
    "This is only a calculation, not a guarantee of selection or rejection.",
    "यह सिर्फ़ एक गणना है, चयन या अस्वीकृति की गारंटी नहीं।",
    "یہ صرف ایک حساب ہے، انتخاب یا رد ہونے کی ضمانت نہیں۔")
WHY_NOT = (
    "It comes from a simple formula trained on made-up (synthetic) data. Real companies look at many things it cannot see.",
    "यह बनावटी (synthetic) डेटा पर सीखे एक आसान फ़ॉर्मूले से आती है। असली कंपनियाँ बहुत कुछ ऐसा देखती हैं जो यह नहीं देख सकता।",
    "یہ مصنوعی (synthetic) ڈیٹا پر سیکھے گئے ایک سادہ فارمولے سے آتی ہے۔ اصل کمپنیاں بہت کچھ دیکھتی ہیں جو یہ نہیں دیکھ سکتا۔")
WHY_NOT_REAL = (
    "It comes from a simple formula adjusted with results that users reported. Real companies look at many things it cannot see.",
    "यह एक आसान फ़ॉर्मूले से आती है जिसे उपयोगकर्ताओं के बताए नतीजों से सुधारा गया है। असली कंपनियाँ बहुत कुछ और भी देखती हैं।",
    "یہ ایک سادہ فارمولے سے آتی ہے جسے صارفین کے بتائے نتائج سے بہتر کیا گیا ہے۔ اصل کمپنیاں اور بھی بہت کچھ دیکھتی ہیں۔")

BANDS = {
    "low": ("Early stage", "शुरुआती चरण", "ابتدائی مرحلہ"),
    "building": ("Building up", "आगे बढ़ रहे हैं", "آگے بڑھ رہے ہیں"),
    "good": ("Good", "अच्छा", "اچھا"),
    "strong": ("Strong", "मज़बूत", "مضبوط"),
}

# ------------------------------------------------------------------ streams: name + what each box means
_CERT = ("Certifications", "सर्टिफ़िकेट", "سرٹیفکیٹ")
_SKILL = ("Core skill level (1-5)", "मुख्य स्किल का स्तर (1-5)", "بنیادی مہارت کی سطح (1-5)")
STREAMS = {
    "tech": {"name": ("Computer Science / Tech", "कंप्यूटर साइंस / टेक", "کمپیوٹر سائنس / ٹیک"),
             "level": ("DSA problems solved", "हल किए DSA सवाल", "حل کیے گئے DSA سوال"),
             "projects": ("Projects", "प्रोजेक्ट", "پروجیکٹ"), "events": ("Hackathons", "हैकाथॉन", "ہیکاتھون"), "certs": _CERT},
    "core": {"name": ("Core engineering", "कोर इंजीनियरिंग", "کور انجینئرنگ"),
             "level": ("CAD and core subject skill (1-5)", "CAD और कोर विषय की स्किल (1-5)", "CAD اور کور مضمون کی مہارت (1-5)"),
             "projects": ("Projects", "प्रोजेक्ट", "پروجیکٹ"),
             "events": ("Competitions (SAE, Robocon...)", "प्रतियोगिताएँ (SAE, Robocon...)", "مقابلے (SAE, Robocon...)"), "certs": _CERT},
    "science": {"name": ("Science / Research", "विज्ञान / रिसर्च", "سائنس / تحقیق"),
                "level": ("Lab and data skill (1-5)", "लैब और डेटा स्किल (1-5)", "لیب اور ڈیٹا مہارت (1-5)"),
                "projects": ("Research projects", "रिसर्च प्रोजेक्ट", "تحقیقی پروجیکٹ"),
                "events": ("Seminars and conferences", "सेमिनार और सम्मेलन", "سیمینار اور کانفرنس"), "certs": _CERT},
    "bio": {"name": ("Biotech / Medical", "बायोटेक / मेडिकल", "بایوٹیک / میڈیکل"),
            "level": ("Lab skill (1-5)", "लैब स्किल (1-5)", "لیب مہارت (1-5)"),
            "projects": ("Research projects or papers", "रिसर्च प्रोजेक्ट या पेपर", "تحقیقی پروجیکٹ یا مقالے"),
            "events": ("Conferences", "सम्मेलन", "کانفرنسیں"), "certs": _CERT},
    "commerce": {"name": ("Commerce / Finance", "कॉमर्स / फ़ाइनेंस", "کامرس / فنانس"),
                 "level": ("Finance and Excel skill (1-5)", "फ़ाइनेंस और एक्सेल स्किल (1-5)", "فنانس اور ایکسل مہارت (1-5)"),
                 "projects": ("Case studies", "केस स्टडी", "کیس اسٹڈی"), "events": ("Competitions", "प्रतियोगिताएँ", "مقابلے"), "certs": _CERT},
    "management": {"name": ("Management / Marketing", "मैनेजमेंट / मार्केटिंग", "مینجمنٹ / مارکیٹنگ"),
                   "level": ("Analysis and communication tools (1-5)", "विश्लेषण और टूल की स्किल (1-5)", "تجزیہ اور ٹولز کی مہارت (1-5)"),
                   "projects": ("Live projects or campaigns", "लाइव प्रोजेक्ट या कैंपेन", "لائیو پروجیکٹ یا مہم"),
                   "events": ("Case competitions", "केस प्रतियोगिताएँ", "کیس مقابلے"), "certs": _CERT},
    "design": {"name": ("Design / UI-UX", "डिज़ाइन / UI-UX", "ڈیزائن / UI-UX"),
               "level": ("Design tool skill (1-5)", "डिज़ाइन टूल की स्किल (1-5)", "ڈیزائن ٹول کی مہارت (1-5)"),
               "projects": ("Portfolio pieces", "पोर्टफ़ोलियो के काम", "پورٹ فولیو کے کام"),
               "events": ("Design challenges", "डिज़ाइन चैलेंज", "ڈیزائن چیلنج"), "certs": _CERT},
    "law": {"name": ("Law (LLB / LLM)", "क़ानून (LLB / LLM)", "قانون (LLB / LLM)"),
            "level": ("Legal research skill (1-5)", "क़ानूनी रिसर्च स्किल (1-5)", "قانونی تحقیق کی مہارت (1-5)"),
            "projects": ("Case briefs or papers", "केस ब्रीफ़ या पेपर", "کیس بریف یا مقالے"),
            "events": ("Moot courts", "मूट कोर्ट", "موٹ کورٹ"), "certs": _CERT},
    "arts": {"name": ("Arts / Humanities", "कला / मानविकी", "آرٹس / ہیومینٹیز"),
             "level": ("Writing or craft skill (1-5)", "लेखन या कला स्किल (1-5)", "تحریر یا فن کی مہارت (1-5)"),
             "projects": ("Published work or projects", "प्रकाशित काम या प्रोजेक्ट", "شائع شدہ کام یا پروجیکٹ"),
             "events": ("Exhibitions or events", "प्रदर्शनी या कार्यक्रम", "نمائش یا پروگرام"),
             "certs": ("Awards and certificates", "पुरस्कार और सर्टिफ़िकेट", "انعام اور سرٹیفکیٹ")},
    "other": {"name": ("Other", "अन्य", "دیگر"), "level": _SKILL, "projects": ("Projects", "प्रोजेक्ट", "پروجیکٹ"),
              "events": ("Extracurriculars", "अन्य गतिविधियाँ", "دیگر سرگرمیاں"), "certs": _CERT},
}
FIELD_NAMES = {
    "cgpa": ("CGPA (out of 10)", "CGPA (10 में से)", "CGPA (10 میں سے)"),
    "internships": ("Past internships", "पिछली इंटर्नशिप", "پچھلی انٹرنشپ"),
    "portfolio": ("GitHub or portfolio", "GitHub या पोर्टफ़ोलियो", "GitHub یا پورٹ فولیو"),
    "referral": ("Referral", "रेफ़रल", "ریفرل"),
    "tier1": ("Tier-1 college", "टियर-1 कॉलेज", "ٹیئر-1 کالج"),
    "communication": ("Communication (1-5)", "बातचीत की स्किल (1-5)", "بات چیت کی مہارت (1-5)"),
    "resume": ("Resume score (0-100)", "रिज़्यूमे स्कोर (0-100)", "ریزیومے اسکور (0-100)"),
    "match": ("Skill match with the role (%)", "रोल से स्किल का मेल (%)", "رول سے مہارت کا میل (%)"),
}
STEP_TIPS = {
    "level": ("Raise your core skill one level: a fixed daily slot works better than long weekends.",
              "अपनी मुख्य स्किल एक स्तर बढ़ाएँ: रोज़ का तय समय लंबे वीकेंड से बेहतर है।", "اپنی بنیادی مہارت ایک سطح بڑھائیں: روز کا مقررہ وقت لمبے ویک اینڈ سے بہتر ہے۔"),
    "projects": ("Finish one real project with a live link and a clear README.", "लाइव लिंक और साफ़ README के साथ एक असली प्रोजेक्ट पूरा करें।",
                 "لائیو لنک اور واضح README کے ساتھ ایک حقیقی پروجیکٹ مکمل کریں۔"),
    "events": ("Join one hackathon, contest or event this month, even as a beginner.", "इस महीने एक हैकाथॉन, प्रतियोगिता या कार्यक्रम में भाग लें।",
               "اس مہینے ایک ہیکاتھون، مقابلے یا پروگرام میں حصہ لیں۔"),
    "certs": ("Complete one free, recognised course (NPTEL, freeCodeCamp, Kaggle).", "एक मुफ़्त, मान्य कोर्स पूरा करें (NPTEL, freeCodeCamp, Kaggle)।",
              "ایک مفت، تسلیم شدہ کورس مکمل کریں (NPTEL, freeCodeCamp, Kaggle)۔"),
    "internships": ("One small internship, campus role or open-source programme counts as experience.",
                    "एक छोटी इंटर्नशिप, कैंपस रोल या ओपन-सोर्स कार्यक्रम भी अनुभव है।", "ایک چھوٹی انٹرنشپ، کیمپس رول یا اوپن سورس پروگرام بھی تجربہ ہے۔"),
    "portfolio": ("Put your best 3 works on GitHub or a portfolio page and link it on the resume.",
                  "अपने 3 सबसे अच्छे काम GitHub या पोर्टफ़ोलियो पर डालें और रिज़्यूमे में लिंक दें।", "اپنے 3 بہترین کام GitHub یا پورٹ فولیو پر ڈالیں اور ریزیومے میں لنک دیں۔"),
    "referral": ("Ask a senior or alumnus politely for a referral.", "किसी सीनियर या पूर्व छात्र से विनम्रता से रेफ़रल माँगें।", "کسی سینئر یا سابق طالب علم سے شائستگی سے ریفرل مانگیں۔"),
    "communication": ("Practise two answers aloud every day with the mock interview.", "मॉक इंटरव्यू से रोज़ दो जवाब बोलकर अभ्यास करें।",
                      "موک انٹرویو سے روز دو جواب بول کر مشق کریں۔"),
    "resume": ("Fix the resume points the ATS check lists.", "ATS जाँच में बताई रिज़्यूमे की कमियाँ ठीक करें।", "ATS جانچ میں بتائی گئی ریزیومے کی کمیاں درست کریں۔"),
    "match": ("Learn the two most-asked missing skills for your role.", "अपने रोल की सबसे ज़रूरी दो छूटी स्किल सीखें।", "اپنے رول کی دو سب سے ضروری چھوٹی مہارتیں سیکھیں۔"),
    "cgpa": ("Lift the CGPA a little: aim at one weak subject this semester.", "CGPA थोड़ा बढ़ाएँ: इस सेमेस्टर एक कमज़ोर विषय पर ध्यान दें।",
             "CGPA تھوڑا بڑھائیں: اس سمسٹر ایک کمزور مضمون پر توجہ دیں۔"),
}

# ------------------------------------------------------------------ roles, skills (most asked first) and free courses
COURSES = {
    "fcc": ("freeCodeCamp", "https://www.freecodecamp.org/learn"),
    "cs50": ("CS50x (Harvard)", "https://cs50.harvard.edu/x/"),
    "kaggle": ("Kaggle Learn", "https://www.kaggle.com/learn"),
    "swayam": ("SWAYAM / NPTEL", "https://swayam.gov.in"),
    "mdn": ("MDN Learn Web", "https://developer.mozilla.org/en-US/docs/Learn_web_development"),
    "android": ("Android Developers courses", "https://developer.android.com/courses"),
    "fastai": ("fast.ai", "https://course.fast.ai"),
    "portswigger": ("Web Security Academy", "https://portswigger.net/web-security"),
    "mslearn": ("Microsoft Learn", "https://learn.microsoft.com/training/"),
    "aws": ("AWS Skill Builder", "https://skillbuilder.aws"),
    "sqlbolt": ("SQLBolt", "https://sqlbolt.com"),
    "git": ("Learn Git Branching", "https://learngitbranching.js.org"),
    "hubspot": ("HubSpot Academy", "https://academy.hubspot.com"),
    "skillshop": ("Google Skillshop", "https://skillshop.withgoogle.com"),
    "khan": ("Khan Academy", "https://www.khanacademy.org"),
    "figma": ("Figma Help Center", "https://help.figma.com"),
    "ebi": ("EMBL-EBI Training", "https://www.ebi.ac.uk/training/"),
    "sidh": ("Skill India Digital Hub", "https://www.skillindiadigital.gov.in"),
    "kanoon": ("Indian Kanoon", "https://indiankanoon.org"),
}
ROLES = {
    "software": {"name": ("Software developer", "सॉफ़्टवेयर डेवलपर", "سافٹ ویئر ڈویلپر"), "stream": "tech", "courses": ["cs50", "swayam", "git"],
                 "skills": ["Data structures", "Algorithms", "Java", "Python", "Git", "SQL", "OOP", "Operating systems", "Computer networks", "REST API", "Testing", "Linux"]},
    "web": {"name": ("Web developer", "वेब डेवलपर", "ویب ڈویلپر"), "stream": "tech", "courses": ["fcc", "mdn", "git"],
            "skills": ["HTML", "CSS", "JavaScript", "React", "Node.js", "Git", "REST API", "SQL", "TypeScript", "MongoDB", "Testing", "Responsive design"]},
    "data": {"name": ("Data analyst", "डेटा एनालिस्ट", "ڈیٹا اینالسٹ"), "stream": "tech", "courses": ["kaggle", "sqlbolt", "khan"],
             "skills": ["SQL", "Excel", "Python", "Statistics", "Pandas", "Power BI", "Tableau", "Data visualization", "Data cleaning", "A/B testing"]},
    "ml": {"name": ("ML / AI engineer", "ML / AI इंजीनियर", "ML / AI انجینئر"), "stream": "tech", "courses": ["kaggle", "fastai", "swayam"],
           "skills": ["Python", "Machine learning", "Statistics", "scikit-learn", "Pandas", "Deep learning", "PyTorch", "SQL", "Git", "NLP", "Computer vision", "Docker"]},
    "mobile": {"name": ("Mobile app developer", "मोबाइल ऐप डेवलपर", "موبائل ایپ ڈویلپر"), "stream": "tech", "courses": ["android", "git", "swayam"],
               "skills": ["Kotlin", "Flutter", "Dart", "Android", "REST API", "Git", "Firebase", "SQL", "UI design", "Testing"]},
    "cloud": {"name": ("Cloud / DevOps", "क्लाउड / DevOps", "کلاؤڈ / DevOps"), "stream": "tech", "courses": ["aws", "mslearn", "git"],
              "skills": ["Linux", "Git", "Docker", "AWS", "Computer networks", "Kubernetes", "CI/CD", "Terraform", "Python", "Monitoring"]},
    "security": {"name": ("Cybersecurity", "साइबर सुरक्षा", "سائبر سکیورٹی"), "stream": "tech", "courses": ["portswigger", "mslearn", "swayam"],
                 "skills": ["Computer networks", "Linux", "Python", "Web security", "Cryptography", "Wireshark", "Burp Suite", "SIEM", "Risk assessment"]},
    "uiux": {"name": ("UI / UX designer", "UI / UX डिज़ाइनर", "UI / UX ڈیزائنر"), "stream": "design", "courses": ["figma", "fcc", "swayam"],
             "skills": ["Figma", "Wireframing", "Prototyping", "User research", "Visual design", "Design systems", "Accessibility", "Usability testing"]},
    "marketing": {"name": ("Digital marketing", "डिजिटल मार्केटिंग", "ڈیجیٹل مارکیٹنگ"), "stream": "management", "courses": ["skillshop", "hubspot", "swayam"],
                  "skills": ["SEO", "Google Analytics", "Content writing", "Social media", "Google Ads", "Email marketing", "Canva", "Excel", "Copywriting"]},
    "business": {"name": ("Business analyst / Management", "बिज़नेस एनालिस्ट / मैनेजमेंट", "بزنس اینالسٹ / مینجمنٹ"), "stream": "management", "courses": ["khan", "mslearn", "swayam"],
                 "skills": ["Excel", "PowerPoint", "SQL", "Market research", "Communication", "Power BI", "Project management", "Problem solving"]},
    "finance": {"name": ("Finance / Accounts", "फ़ाइनेंस / अकाउंट्स", "فنانس / اکاؤنٹس"), "stream": "commerce", "courses": ["khan", "swayam", "sidh"],
                "skills": ["Excel", "Accounting", "Financial modeling", "Tally", "GST", "Valuation", "PowerPoint", "Financial analysis", "Taxation"]},
    "hr": {"name": ("Human resources", "ह्यूमन रिसोर्स", "ہیومن ریسورس"), "stream": "management", "courses": ["swayam", "hubspot", "sidh"],
           "skills": ["Communication", "Recruitment", "Excel", "Onboarding", "Labour law", "Payroll", "Employee engagement"]},
    "mechanical": {"name": ("Mechanical / Civil / Electrical", "मैकेनिकल / सिविल / इलेक्ट्रिकल", "مکینیکل / سول / الیکٹریکل"), "stream": "core", "courses": ["swayam", "sidh", "khan"],
                   "skills": ["AutoCAD", "SolidWorks", "MATLAB", "Excel", "Engineering drawing", "ANSYS", "Quality control", "PLC", "Project management"]},
    "bio": {"name": ("Biotech / Life sciences", "बायोटेक / जीव विज्ञान", "بایوٹیک / لائف سائنس"), "stream": "bio", "courses": ["ebi", "swayam", "khan"],
            "skills": ["PCR", "Cell culture", "Bioinformatics", "Data analysis", "Lab safety", "Scientific writing", "Statistics", "Microscopy", "GLP"]},
    "legal": {"name": ("Legal intern", "लीगल इंटर्न", "لیگل انٹرن"), "stream": "law", "courses": ["kanoon", "swayam", "khan"],
              "skills": ["Legal research", "Legal drafting", "Contract review", "Case briefs", "SCC Online", "Constitutional law", "Communication"]},
    "content": {"name": ("Content / Journalism", "कंटेंट / पत्रकारिता", "کنٹینٹ / صحافت"), "stream": "arts", "courses": ["hubspot", "swayam", "skillshop"],
                "skills": ["Content writing", "Copywriting", "Editing", "SEO", "Research", "Social media", "Canva", "Video editing"]},
}
# Other spellings the resume and job-description checks should count as the same skill.
ALIASES = {
    "Data structures": ["dsa", "data structure"], "Algorithms": ["algorithm"], "Java": [], "Python": [], "Git": ["github", "gitlab"],
    "SQL": ["mysql", "postgresql", "postgres", "sqlite"], "OOP": ["object oriented", "object-oriented", "oops"], "Operating systems": ["operating system"],
    "Computer networks": ["networking", "computer network", "tcp/ip"], "REST API": ["rest apis", "restful", "api development"], "Testing": ["unit test", "junit", "pytest", "selenium"],
    "JavaScript": ["js", "es6"], "React": ["react.js", "reactjs"], "Node.js": ["nodejs", "node js", "express"], "TypeScript": [], "MongoDB": ["mongo"],
    "HTML": ["html5"], "CSS": ["css3", "tailwind", "bootstrap"], "Responsive design": ["responsive"], "Excel": ["ms excel", "spreadsheets"], "Statistics": ["statistical"],
    "Power BI": ["powerbi"], "Data visualization": ["data visualisation", "matplotlib", "seaborn"], "Data cleaning": ["data wrangling", "data preprocessing"],
    "Machine learning": ["ml models"], "scikit-learn": ["sklearn", "scikit learn"], "Deep learning": ["neural network", "tensorflow", "keras"], "PyTorch": ["torch"],
    "NLP": ["natural language processing", "llm"], "Computer vision": ["opencv", "image processing"], "Docker": ["containers"], "Kubernetes": ["k8s"], "CI/CD": ["github actions", "jenkins"],
    "AWS": ["amazon web services", "gcp", "google cloud", "azure"], "Android": ["jetpack compose"], "UI design": ["ui/ux"], "Web security": ["owasp"], "Wireframing": ["wireframes", "wireframe"],
    "Prototyping": ["prototype", "prototypes"], "Visual design": ["graphic design"], "Google Analytics": ["ga4"], "Google Ads": ["adwords", "ppc"], "Content writing": ["blog writing"],
    "Social media": ["instagram", "social media marketing"], "Email marketing": ["mailchimp"], "Accounting": ["bookkeeping"], "Financial modeling": ["financial modelling"],
    "Recruitment": ["talent acquisition", "hiring"], "Labour law": ["labor law"], "PowerPoint": ["presentations", "ms powerpoint"], "Problem solving": ["problem-solving"],
    "Communication": ["communication skills"], "Project management": ["jira", "agile", "scrum"], "Legal drafting": ["drafting"], "Quality control": ["quality assurance", "six sigma"],
    "Bioinformatics": ["blast"], "Monitoring": ["grafana", "prometheus"],
}
EXTRA_SKILLS = ["C++", "C#", "PHP", "Django", "Flask", "Spring Boot", "Angular", "Vue", "Next.js", "Redis", "GraphQL", "Figma", "Photoshop", "Illustrator", "MATLAB", "Arduino", "IoT",
                "Embedded systems", "Verilog", "Hadoop", "Spark", "Leadership", "Teamwork", "Public speaking"]


def all_skills() -> list[str]:
    seen = dict.fromkeys(s for r in ROLES.values() for s in r["skills"])
    return list(seen | dict.fromkeys(EXTRA_SKILLS))


# ------------------------------------------------------------------ programmes (dates only where an official or dated notice was found)
PROGRAMS = [
    {"id": "mlh", "name": "MLH Fellowship, Spring 2027", "for": ("Software, remote, 12 weeks", "सॉफ़्टवेयर, रिमोट, 12 हफ़्ते", "سافٹ ویئر، ریموٹ، 12 ہفتے"),
     "open": None, "close": date(2027, 1, 4), "url": "https://fellowship.mlh.com", "status": "dated"},
    {"id": "jncasr", "name": "JNCASR Summer Research Fellowship 2027", "for": ("Science and engineering research", "विज्ञान और इंजीनियरिंग रिसर्च", "سائنس اور انجینئرنگ تحقیق"),
     "open": None, "close": date(2027, 1, 15), "url": "https://www.jncasr.ac.in", "status": "dated"},
    {"id": "lfx", "name": "LFX Mentorship (CNCF), Term 1 2027", "for": ("Open source and cloud, remote", "ओपन सोर्स और क्लाउड, रिमोट", "اوپن سورس اور کلاؤڈ، ریموٹ"),
     "open": date(2027, 2, 3), "close": date(2027, 2, 16), "url": "https://mentorship.lfx.linuxfoundation.org", "status": "planned"},
    {"id": "outreachy", "name": "Outreachy, May 2027 cohort", "for": ("Paid open source, remote, for under-represented groups", "वंचित समूहों के लिए पेड ओपन सोर्स, रिमोट", "محروم گروہوں کے لیے ادائیگی والا اوپن سورس، ریموٹ"),
     "open": None, "close": None, "window": ("Usually early February", "आम तौर पर फ़रवरी की शुरुआत", "عموماً فروری کے شروع میں"), "url": "https://www.outreachy.org", "status": "expected"},
    {"id": "gsoc", "name": "Google Summer of Code 2027", "for": ("Open source, remote, 18+", "ओपन सोर्स, रिमोट, 18+", "اوپن سورس، ریموٹ، 18+"),
     "open": date(2027, 3, 15), "close": date(2027, 3, 30), "url": "https://summerofcode.withgoogle.com", "status": "dated"},
    {"id": "iitbbs", "name": "IIT Bhubaneswar summer internship 2027", "for": ("Research with IIT faculty", "IIT शिक्षकों के साथ रिसर्च", "IIT اساتذہ کے ساتھ تحقیق"),
     "open": date(2027, 3, 12), "close": date(2027, 4, 15), "url": "https://www.iitbbs.ac.in", "status": "dated"},
    {"id": "sih", "name": "Smart India Hackathon", "for": ("College teams of 6, at least one woman", "6 की कॉलेज टीम, कम से कम एक महिला", "6 افراد کی کالج ٹیم، کم از کم ایک خاتون"),
     "open": None, "close": None, "window": ("Usually August to September", "आम तौर पर अगस्त से सितंबर", "عموماً اگست سے ستمبر"), "url": "https://sih.gov.in", "status": "expected"},
    {"id": "srfp", "name": "Science Academies' Summer Research Fellowship", "for": ("Research, two months, with travel fare", "रिसर्च, दो महीने, किराया सहित", "تحقیق، دو ماہ، کرایہ سمیت"),
     "open": None, "close": None, "window": ("2027 round closed on 30 Nov 2026; next one usually opens in autumn", "2027 का दौर 30 नवंबर 2026 को बंद; अगला आम तौर पर शरद में", "2027 کا دور 30 نومبر 2026 کو بند؛ اگلا عموماً خزاں میں"),
     "url": "https://www.ias.ac.in", "status": "expected"},
    {"id": "aicte", "name": "AICTE Internship Portal", "for": ("All streams, all year", "सभी स्ट्रीम, पूरे साल", "تمام اسٹریم، سارا سال"),
     "open": None, "close": None, "window": ("All year", "पूरे साल", "سارا سال"), "url": "https://internship.aicte-india.org", "status": "open"},
    {"id": "ncs", "name": "National Career Service", "for": ("Government job and internship portal", "सरकारी नौकरी और इंटर्नशिप पोर्टल", "سرکاری نوکری اور انٹرنشپ پورٹل"),
     "open": None, "close": None, "window": ("All year", "पूरे साल", "سارا سال"), "url": "https://www.ncs.gov.in", "status": "open"},
]
STATUS = {"dated": ("Dates announced", "तारीख़ें घोषित", "تاریخیں اعلان شدہ"), "planned": ("Planned dates", "नियोजित तारीख़ें", "منصوبہ شدہ تاریخیں"),
          "expected": ("Expected, not announced", "अनुमानित, घोषित नहीं", "متوقع، اعلان نہیں ہوا"), "open": ("Open all year", "पूरे साल खुला", "سارا سال کھلا")}

# ------------------------------------------------------------------ PM Internship Scheme (MCA guidelines of 12 March 2026)
PMIS = {
    "url": "https://pminternship.mca.gov.in", "helpline": "1800 11 6090", "email": "pminternship@mca.gov.in",
    "facts": [
        ("Rs 9,000 a month: Rs 8,100 from the Government and Rs 900 from the company", "₹9,000 महीना: ₹8,100 सरकार से और ₹900 कंपनी से", "₹9,000 ماہانہ: ₹8,100 حکومت سے اور ₹900 کمپنی سے"),
        ("A one-time grant of Rs 6,000 in two parts", "₹6,000 का एक बार का अनुदान, दो हिस्सों में", "₹6,000 کی یک وقتی گرانٹ، دو حصوں میں"),
        ("6 or 9 months, with insurance cover", "6 या 9 महीने, बीमा सहित", "6 یا 9 ماہ، بیمہ سمیت"),
    ],
    "status": ("This pilot round was extended until December 2026. What comes after it had not been announced when we checked, so look at the official portal first.",
               "यह पायलट दौर दिसंबर 2026 तक बढ़ाया गया था। हमारी जाँच तक आगे की घोषणा नहीं हुई थी, इसलिए पहले सरकारी पोर्टल देखें।",
               "یہ پائلٹ دور دسمبر 2026 تک بڑھایا گیا تھا۔ ہماری جانچ تک آگے کا اعلان نہیں ہوا تھا، اس لیے پہلے سرکاری پورٹل دیکھیں۔"),
}

# ------------------------------------------------------------------ HR and group discussion bank: question + how to answer
HR = [
    (("Tell me about yourself.", "अपने बारे में बताइए।", "اپنے بارے میں بتائیے۔"),
     ("Present, past, future: what you study, one proof of skill, why this role. Keep it under 90 seconds.", "वर्तमान, अतीत, भविष्य: क्या पढ़ते हैं, स्किल का एक सबूत, यह रोल क्यों। 90 सेकंड से कम।", "حال، ماضی، مستقبل: کیا پڑھتے ہیں، مہارت کا ایک ثبوت، یہ رول کیوں۔ 90 سیکنڈ سے کم۔")),
    (("Why do you want this internship?", "आप यह इंटर्नशिप क्यों चाहते हैं?", "آپ یہ انٹرنشپ کیوں چاہتے ہیں؟"),
     ("Name one thing the company does and connect it to one thing you have built or learnt.", "कंपनी का एक काम बताइए और उसे अपने किसी काम या सीख से जोड़िए।", "کمپنی کا ایک کام بتائیں اور اسے اپنے کسی کام یا سیکھ سے جوڑیں۔")),
    (("What is your biggest strength?", "आपकी सबसे बड़ी ताक़त क्या है?", "آپ کی سب سے بڑی طاقت کیا ہے؟"),
     ("Pick one strength that the role needs and prove it with a short story.", "एक ताक़त चुनिए जो रोल को चाहिए और छोटी कहानी से साबित कीजिए।", "ایک طاقت چنیں جو رول کو چاہیے اور مختصر کہانی سے ثابت کریں۔")),
    (("What is a weakness you are working on?", "आप अपनी किस कमज़ोरी पर काम कर रहे हैं?", "آپ اپنی کس کمزوری پر کام کر رہے ہیں؟"),
     ("Give a real one, then say what you changed and what improved. Avoid 'I work too hard'.", "सच्ची कमी बताइए, फिर क्या बदला और क्या सुधरा। 'मैं बहुत मेहनत करता हूँ' न कहें।", "سچی کمی بتائیں، پھر کیا بدلا اور کیا بہتر ہوا۔ 'میں بہت محنت کرتا ہوں' نہ کہیں۔")),
    (("Tell me about a time you failed.", "किसी असफलता के बारे में बताइए।", "کسی ناکامی کے بارے میں بتائیے۔"),
     ("Use STAR: situation, task, action, result. Spend most of the time on what you learnt.", "STAR अपनाइए: स्थिति, काम, क़दम, नतीजा। ज़्यादा समय सीख पर दीजिए।", "STAR اپنائیں: صورتحال، کام، قدم، نتیجہ۔ زیادہ وقت سیکھ پر دیں۔")),
    (("Describe a conflict in a team and how you handled it.", "टीम में किसी मतभेद को आपने कैसे सुलझाया?", "ٹیم میں کسی اختلاف کو آپ نے کیسے سلجھایا؟"),
     ("Stay fair to the other person. Show listening, one decision and the result.", "दूसरे के साथ न्याय कीजिए। सुनना, एक फ़ैसला और नतीजा दिखाइए।", "دوسرے کے ساتھ انصاف کریں۔ سننا، ایک فیصلہ اور نتیجہ دکھائیں۔")),
    (("Walk me through your best project.", "अपने सबसे अच्छे प्रोजेक्ट को समझाइए।", "اپنے بہترین پروجیکٹ کو سمجھائیے۔"),
     ("Problem, your own part, one hard decision, a number that shows the result.", "समस्या, आपका अपना हिस्सा, एक मुश्किल फ़ैसला, नतीजे का एक आँकड़ा।", "مسئلہ، آپ کا اپنا حصہ، ایک مشکل فیصلہ، نتیجے کا ایک عدد۔")),
    (("How do you learn something new quickly?", "आप नई चीज़ जल्दी कैसे सीखते हैं?", "آپ نئی چیز جلدی کیسے سیکھتے ہیں؟"),
     ("Give a real example with the time it took and what you made with it.", "असली उदाहरण दीजिए: कितना समय लगा और उससे क्या बनाया।", "حقیقی مثال دیں: کتنا وقت لگا اور اس سے کیا بنایا۔")),
    (("Your CGPA is low. Why?", "आपका CGPA कम है। क्यों?", "آپ کا CGPA کم ہے۔ کیوں؟"),
     ("One honest line, no blame, then show recent improvement or work that proves your skill.", "एक ईमानदार पंक्ति, दोष नहीं, फिर हाल का सुधार या काम दिखाइए।", "ایک دیانت دار سطر، الزام نہیں، پھر حالیہ بہتری یا کام دکھائیں۔")),
    (("Do you have any questions for us?", "क्या आपका कोई सवाल है?", "کیا آپ کا کوئی سوال ہے؟"),
     ("Always ask: what would a good first month look like, or how interns get feedback.", "ज़रूर पूछिए: पहला अच्छा महीना कैसा होगा, या इंटर्न को फ़ीडबैक कैसे मिलता है।", "ضرور پوچھیں: پہلا اچھا مہینہ کیسا ہوگا، یا انٹرن کو فیڈبیک کیسے ملتا ہے۔")),
]
GD = [
    (("Is AI taking away entry-level jobs?", "क्या AI शुरुआती नौकरियाँ छीन रहा है?", "کیا AI ابتدائی نوکریاں چھین رہا ہے؟"),
     ("Give both sides, one example for each, then say what a student should do.", "दोनों पक्ष, हर एक का उदाहरण, फिर छात्र क्या करे।", "دونوں پہلو، ہر ایک کی مثال، پھر طالب علم کیا کرے۔")),
    (("Unpaid internships: useful or unfair?", "बिना वेतन की इंटर्नशिप: उपयोगी या अनुचित?", "بغیر تنخواہ انٹرنشپ: مفید یا ناانصافی؟"),
     ("Talk about learning, cost of living and who gets left out.", "सीख, रहने का ख़र्च और कौन छूट जाता है, इस पर बात कीजिए।", "سیکھ، رہنے کا خرچ اور کون رہ جاتا ہے، اس پر بات کریں۔")),
    (("Work from office or work from home?", "ऑफ़िस से काम या घर से?", "دفتر سے کام یا گھر سے؟"),
     ("Compare by type of work, not by personal liking.", "पसंद से नहीं, काम के प्रकार से तुलना कीजिए।", "پسند سے نہیں، کام کی قسم سے موازنہ کریں۔")),
    (("Marks or skills: what should companies look at?", "अंक या स्किल: कंपनियाँ क्या देखें?", "نمبر یا مہارت: کمپنیاں کیا دیکھیں؟"),
     ("Say what each one can and cannot show. Invite a quiet member to speak.", "हर एक क्या दिखा सकता है और क्या नहीं, बताइए। चुप साथी को बोलने दीजिए।", "ہر ایک کیا دکھا سکتا ہے اور کیا نہیں، بتائیں۔ خاموش ساتھی کو موقع دیں۔")),
    (("Startups or large companies for a first internship?", "पहली इंटर्नशिप: स्टार्टअप या बड़ी कंपनी?", "پہلی انٹرنشپ: اسٹارٹ اپ یا بڑی کمپنی؟"),
     ("Use learning, mentorship, stability and money as your four points.", "सीख, मार्गदर्शन, स्थिरता और पैसा: ये चार बिंदु लीजिए।", "سیکھ، رہنمائی، استحکام اور پیسہ: یہ چار نکات لیں۔")),
    (("Is social media good or bad for students?", "सोशल मीडिया छात्रों के लिए अच्छा है या बुरा?", "سوشل میڈیا طلبہ کے لیے اچھا ہے یا برا؟"),
     ("Open with a clear structure and close by summing up the group.", "साफ़ ढाँचे से शुरू कीजिए और समूह का सार देकर ख़त्म कीजिए।", "واضح ڈھانچے سے شروع کریں اور گروپ کا خلاصہ دے کر ختم کریں۔")),
]
ROLE_QUESTIONS = {
    "tech": ["Explain the difference between an array and a linked list, and when you would use each.", "How would you find a bug that only happens sometimes?",
             "What happens when you type a web address and press Enter?", "How do you make sure your code is easy for others to read?"],
    "core": ["Explain a design choice in one of your projects and its trade-off.", "How would you check that a part is safe before using it?",
             "Describe a time a measurement or test surprised you.", "How do you read an engineering drawing you have never seen?"],
    "science": ["Explain your research project to someone from another field.", "How do you know a result is not just chance?", "What do you do when an experiment fails twice?",
                "How do you keep your lab or data records?"],
    "bio": ["Describe a lab method you have used and its main source of error.", "How do you prevent contamination?", "What do you do when a result does not repeat?",
            "Explain a recent paper you read in simple words."],
    "commerce": ["Explain the three main financial statements in simple words.", "How would you check whether a small business is healthy?", "What is the difference between profit and cash flow?",
                 "How have you used Excel to answer a real question?"],
    "management": ["How would you find out why sales dropped last month?", "Describe a campaign you liked and why it worked.", "How would you prioritise five urgent tasks?",
                   "How do you measure whether an event was a success?"],
    "design": ["Walk me through a design from problem to final screen.", "How do you handle feedback you disagree with?", "How do you test whether a design is easy to use?",
               "What makes a form easy to fill in?"],
    "law": ["Summarise a recent judgment you read and why it matters.", "How do you start research on an unfamiliar legal question?", "How do you check that a case is still good law?",
            "Explain a legal idea to a client with no legal background."],
    "arts": ["Tell me about a piece of work you are proud of and how you made it.", "How do you check facts before publishing?", "How do you handle a tight deadline?", "How do you adapt your work for a new audience?"],
    "other": ["Describe a problem you solved that nobody asked you to solve.", "How do you plan a week with exams and project work together?", "Tell me about a time you learnt from feedback.",
              "What would you like to be better at in six months?"],
}

# ------------------------------------------------------------------ project ideas by stream and level
IDEAS = {
    "tech": [("easy", "Expense tracker with charts", "CSV import, monthly chart, tests for the totals"), ("easy", "Personal notes app with search", "Tags, full-text search, keyboard shortcuts"),
             ("medium", "College timetable and room finder", "Conflict check, free-room search, admin login"), ("medium", "Local bus or metro route planner", "Shortest path on real open data, map view"),
             ("hard", "Code review helper", "Reads a pull request, runs linters, comments with reasons"), ("hard", "Offline-first field survey app", "Sync queue, conflict handling, export")],
    "core": [("easy", "Low-cost water level alarm", "Sensor, buzzer, test log with photos"), ("medium", "Solar dryer for vegetables", "CAD model, build, temperature readings"), ("hard", "Vibration-based fault detector for motors", "Sensor data, threshold study, report")],
    "science": [("easy", "Air or water quality survey of your campus", "Method, map, limits of the data"), ("medium", "Repeat a published small study", "Same method, compare results, write-up"), ("hard", "Open dataset with a data paper", "Collection plan, checks, licence")],
    "bio": [("easy", "Campus biodiversity photo survey", "Species list, map, identification notes"), ("medium", "Compare public gene sequences", "BLAST, alignment, short report"), ("hard", "Review of a local health question", "Search method, table of studies, gaps")],
    "commerce": [("easy", "Budget model for a small shop", "Excel sheet, three scenarios"), ("medium", "Compare three companies from annual reports", "Ratios, charts, one-page view"), ("hard", "Cash-flow forecast tool", "Inputs, sensitivity table, user guide")],
    "management": [("easy", "Survey and plan for a campus event", "20 responses, budget, timeline"), ("medium", "Run a real social media campaign for a local shop", "Goal, posts, results"), ("hard", "Process study at a small business", "Map, measure, suggest, measure again")],
    "design": [("easy", "Redesign one screen of a public service site", "Before, after, reasons"), ("medium", "App design for a campus problem", "5 interviews, prototype, usability test"), ("hard", "Small design system", "Components, contrast checks, documentation")],
    "law": [("easy", "Plain-language guide to a common right", "Sources, simple words, checked by a teacher"), ("medium", "Compare High Court views on one question", "Table of cases, analysis"), ("hard", "Contract checklist for student freelancers", "Risks, sample clauses, sources")],
    "arts": [("easy", "Photo story of a local craft", "Consent, captions, context"), ("medium", "Podcast or video series of 4 episodes", "Script, edit, publish"), ("hard", "Oral history archive", "Interviews, transcripts, catalogue")],
    "other": [("easy", "Solve one problem in your hostel or home", "Before, after, cost"), ("medium", "Teach a short course to juniors", "Plan, notes, feedback"), ("hard", "Start a student club project", "Team, goal, results after 8 weeks")],
}
LEVELS = {"easy": ("Easy", "आसान", "آسان"), "medium": ("Medium", "मध्यम", "درمیانہ"), "hard": ("Hard", "कठिन", "مشکل")}

# ------------------------------------------------------------------ after a rejection
REJECTION = [
    ("A rejection is about one opening on one day. It is not a mark on you.", "अस्वीकृति एक दिन की एक जगह के बारे में है। यह आप पर कोई अंक नहीं है।", "انکار ایک دن کی ایک جگہ کے بارے میں ہے۔ یہ آپ پر کوئی نمبر نہیں ہے۔"),
    ("Take the evening off. Tell one person you trust.", "आज शाम आराम कीजिए। किसी एक भरोसेमंद को बताइए।", "آج شام آرام کریں۔ کسی ایک بھروسے والے کو بتائیں۔"),
    ("Tomorrow, write down one thing that went well and one thing to change.", "कल एक अच्छी बात और एक बदलने वाली बात लिखिए।", "کل ایک اچھی بات اور ایک بدلنے والی بات لکھیں۔"),
    ("Reply politely and ask for one line of feedback. Some people do answer.", "विनम्र जवाब दीजिए और एक पंक्ति का फ़ीडबैक माँगिए। कुछ लोग जवाब देते हैं।", "شائستہ جواب دیں اور ایک سطر کا فیڈبیک مانگیں۔ کچھ لوگ جواب دیتے ہیں۔"),
    ("Send two new applications this week, so one answer never carries all the weight.", "इस हफ़्ते दो नए आवेदन भेजिए, ताकि एक जवाब पर सब कुछ न टिका रहे।", "اس ہفتے دو نئی درخواستیں بھیجیں، تاکہ ایک جواب پر سب کچھ نہ ٹکا رہے۔"),
]
MOTIVATION = [
    ("One honest hour today beats a perfect plan for tomorrow.", "आज का एक सच्चा घंटा कल की पक्की योजना से बेहतर है।", "آج کا ایک سچا گھنٹہ کل کے کامل منصوبے سے بہتر ہے۔"),
    ("Finish something small. Finished work can be shown.", "कुछ छोटा पूरा कीजिए। पूरा काम दिखाया जा सकता है।", "کچھ چھوٹا مکمل کریں۔ مکمل کام دکھایا جا سکتا ہے۔"),
    ("Ask one question today that you were shy to ask yesterday.", "आज वह सवाल पूछिए जो कल पूछने में झिझक थी।", "آج وہ سوال پوچھیں جو کل پوچھنے میں جھجک تھی۔"),
    ("Your first draft is allowed to be bad. Your third will not be.", "पहला ड्राफ़्ट ख़राब हो सकता है। तीसरा नहीं होगा।", "پہلا مسودہ خراب ہو سکتا ہے۔ تیسرا نہیں ہوگا۔"),
    ("Compare yourself with last month's you.", "अपनी तुलना पिछले महीने के ख़ुद से कीजिए।", "اپنا موازنہ پچھلے مہینے کے خود سے کریں۔"),
    ("Apply even if you match 60 percent. They decide the rest.", "60 प्रतिशत मेल हो तब भी आवेदन कीजिए। बाक़ी उन्हें तय करने दीजिए।", "60 فیصد میل ہو تب بھی درخواست دیں۔ باقی انہیں طے کرنے دیں۔"),
    ("Rest is part of the plan, not a break from it.", "आराम योजना का हिस्सा है, उससे छुट्टी नहीं।", "آرام منصوبے کا حصہ ہے، اس سے چھٹی نہیں۔"),
]


# ------------------------------------------------------------------ how a stored number is shown to people
DSA_SHOWN = {1: "0-49", 2: "50+", 3: "150+", 4: "300+", 5: "500+"}
_YES, _NO = ("yes", "हाँ", "ہاں"), ("no", "नहीं", "نہیں")
_PORT = {0: ("none", "नहीं", "نہیں"), 1: ("some work", "कुछ काम", "کچھ کام"), 2: ("strong", "मज़बूत", "مضبوط")}


def show(stream: str, name: str, value: float, lang: str = "en") -> str:
    if name == "level" and stream == "tech":
        return DSA_SHOWN.get(round(value), f"{value:g}")
    if name in ("referral", "tier1"):
        return tr(_YES if value else _NO, lang)
    if name == "portfolio":
        return tr(_PORT.get(round(value), _PORT[0]), lang)
    return f"{value:g}"
