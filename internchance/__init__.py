"""InternChance - internship readiness for every student: an explained score, resume and
interview help, practice, planning tools and safety checks, in English, Hindi and Urdu.
By Ibtidaa Tech."""

import os
from pathlib import Path

APP_NAME = "InternChance"
APP_VERSION = "1.0.0"
REPO_URL = "https://github.com/khurramrashidd/InternChance"
DEFAULT_URL = "https://internchance.onrender.com"


def _app_url() -> str:
    """The public address. Render sets RENDER_EXTERNAL_URL for every service."""
    url = os.environ.get("INTERNCHANCE_APP_URL", "").strip() or os.environ.get("RENDER_EXTERNAL_URL", "").strip()
    return (url or DEFAULT_URL).rstrip("/")


APP_URL = _app_url()
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
FONTS = ROOT / "assets" / "fonts"
STATIC = ROOT / "static"
CHECKED = "23 December 2026"  # the day the programme dates and scheme rules were last checked

COMPANY = {
    "name": "Ibtidaa Tech",
    "tagline": "From Beginning to Impact",
    "website": "https://ibtidaatech.com",
    "email": "ibtidaatech@gmail.com",
    "linkedin": "https://www.linkedin.com/company/ibtidaatech/",
    "youtube": "https://www.youtube.com/@IbtidaaTech",
}
AUTHOR = {
    "name": "Khurram Rashid",
    "github": "https://github.com/khurramrashidd",
    "linkedin": "https://www.linkedin.com/in/khurramrashidd",
}
SISTER_APPS = {
    "PadhaiDost": "https://four-learningversity.onrender.com",
    "JobGarden": "https://jobgarden.streamlit.app",
    "SubsidySaathi": "https://one-subsidy-awareness-app.onrender.com",
    "Hausla": "https://hausla.streamlit.app",
}


def create_app(test_config: dict | None = None):
    from .web import create_app as _create

    return _create(test_config)
