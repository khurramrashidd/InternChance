import os
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
for k in list(os.environ):
    if k.endswith("_API_KEY") or k.startswith(("GEMINI", "FIREBASE", "INTERNCHANCE", "CLOUDFLARE")) or k in ("RENDER", "SECRET_KEY"):
        os.environ.pop(k)
os.environ["INTERNCHANCE_AI_OFFLINE"] = "1"
os.environ["INTERNCHANCE_NET_OFFLINE"] = "1"

PROFILE = {"stream": "tech", "cgpa": "8.4", "dsa_solved": "220", "projects": "3", "events": "2", "certs": "2", "internships": "1"}


class FakeSnap:
    def __init__(self, i, d):
        self.id, self._d, self.exists = i, d, d is not None

    def to_dict(self):
        return dict(self._d) if self._d is not None else None


class FakeRef:
    """Just enough of google.cloud.firestore: collections and documents share one dict."""

    def __init__(self, db, path=()):
        self.db, self.path = db, path

    def collection(self, name):
        return FakeRef(self.db, (*self.path, name))

    document = collection

    def get(self):
        return FakeSnap(self.path[-1], self.db.get(self.path))

    def set(self, d):
        self.db[self.path] = dict(d)

    def delete(self):
        self.db.pop(self.path, None)

    def stream(self):
        n = len(self.path)
        return [FakeSnap(p[-1], d) for p, d in list(self.db.items()) if len(p) == n + 1 and p[:n] == self.path]


@pytest.fixture()
def store(tmp_path):
    from internchance.store import SQLiteBackend, Store

    return Store(SQLiteBackend(str(tmp_path / "t.db")))


@pytest.fixture()
def app(store):
    from internchance import create_app

    return create_app({"TESTING": True, "STORE": store})


class Browser:
    def __init__(self, app):
        self.c = app.test_client()
        self.refresh()

    def refresh(self):
        self.csrf = re.search(r'csrf:"([^"]+)"', self.c.get("/score").get_data(as_text=True)).group(1)

    def do(self, tool, lang="en", **data):
        return self.c.post(f"/do/{tool}?lang={lang}", data=data, headers={"X-CSRF": self.csrf})

    def post(self, url, **data):
        return self.c.post(url, data={"csrf": self.csrf, **data})

    def text(self, url):
        r = self.c.get(url)
        assert r.status_code == 200, (url, r.status_code)
        return r.get_data(as_text=True)


@pytest.fixture()
def web(app):
    return Browser(app)


@pytest.fixture()
def login(app, store):
    """A signed-in browser; admin=True uses an admin address."""
    from internchance import config
    from internchance import services as sv

    def go(uid="g1", name="Asha Verma", admin=False):
        b = Browser(app)
        u = sv.sign_in(store, uid, name, "khurramrashid0786@gmail.com" if admin else "asha@example.com", True, config.admin_emails())
        with b.c.session_transaction() as s:
            s["uid"] = u["id"]
        b.uid = u["id"]
        return b
    return go
