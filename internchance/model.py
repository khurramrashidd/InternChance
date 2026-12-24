"""The score. One small, readable formula instead of a black box.

chance = sigmoid(intercept + sum(weight * value))

* cgpa, level, projects, events and certs: weights learned by train_model.py from a SYNTHETIC
  dataset (data/model.json explains it).
* everything in EXTRA: weights chosen by the author, because no data exists for them yet. They
  are centred, so leaving a box empty never changes the score.

When enough signed-in users have reported real results, retrain() moves these weights towards the
real data, starting from the current ones. The result is always a calculation, never a promise."""

from __future__ import annotations

import json
import math
from dataclasses import dataclass, field

from . import DATA, config

BASE = json.loads((DATA / "model.json").read_text(encoding="utf-8"))
_NAMES = {"cgpa": "cgpa", "dsa": "level", "projects": "projects", "hackathons": "events", "certs": "certs"}
CORE = tuple(_NAMES.values())
# name -> (weight, neutral value). A missing value counts as the neutral one.
EXTRA = {
    "internships": (0.60, 0.0),
    "portfolio": (0.30, 0.0),
    "referral": (0.50, 0.0),
    "tier1": (0.30, 0.0),
    "communication": (0.30, 3.0),
    "resume": (0.015, 60.0),
    "match": (0.015, 50.0),
}
FEATURES = CORE + tuple(EXTRA)
RANGES = {"cgpa": (0, 10), "level": (1, 5), "projects": (0, 6), "events": (0, 4), "certs": (0, 5), "internships": (0, 3),
          "portfolio": (0, 2), "referral": (0, 1), "tier1": (0, 1), "communication": (1, 5), "resume": (0, 100), "match": (0, 100)}
# One realistic step per item for the "what helps most" list (college tier and CGPA jumps are not advice).
STEPS = {"level": 1, "projects": 1, "events": 1, "certs": 1, "internships": 1, "portfolio": 1, "referral": 1,
         "communication": 1, "resume": 15, "match": 20, "cgpa": 0.3}
DSA_BANDS = ((500, 5), (300, 4), (150, 3), (50, 2))


@dataclass
class Weights:
    intercept: float
    w: dict[str, float]
    kind: str = "synthetic-base"  # or "real-outcomes"
    rows: int = 0
    trained: str = ""

    def as_dict(self) -> dict:
        return {"intercept": self.intercept, "w": self.w, "kind": self.kind, "rows": self.rows, "trained": self.trained}


@dataclass
class Score:
    chance: float  # 0-100, one decimal
    band: str  # low / building / good / strong
    values: dict[str, float]
    parts: list[dict] = field(default_factory=list)  # name, value, points (percentage points vs a typical profile)
    steps: list[dict] = field(default_factory=list)  # name, to, gain
    kind: str = "synthetic-base"


def base_weights() -> Weights:
    w = {_NAMES[k]: v for k, v in BASE["weights"].items()} | {k: v[0] for k, v in EXTRA.items()}
    return Weights(BASE["intercept"], w)


TYPICAL = {_NAMES[k]: v for k, v in BASE["means"].items()} | {k: v[1] for k, v in EXTRA.items()}


def weights_from(doc: dict | None) -> Weights:
    if not doc or set(doc.get("w", {})) != set(FEATURES):
        return base_weights()
    return Weights(float(doc["intercept"]), {k: float(v) for k, v in doc["w"].items()}, doc.get("kind", "real-outcomes"),
                   int(doc.get("rows", 0)), doc.get("trained", ""))


def dsa_level(solved: float) -> int:
    """Problems solved -> the 1-5 scale the model uses."""
    return next((lvl for need, lvl in DSA_BANDS if solved >= need), 1)


def number(value, default: float | None = None) -> float | None:
    try:
        x = float(str(value).strip())
    except (TypeError, ValueError):
        return default
    return x if math.isfinite(x) else default


def clean(raw: dict) -> dict[str, float]:
    """Only known names, inside their range. Percentages typed as CGPA (over 10) are divided by 10."""
    out: dict[str, float] = {}
    solved = number(raw.get("dsa_solved"))
    if solved is not None and raw.get("level") in (None, ""):
        out["level"] = float(dsa_level(solved))
    for name in FEATURES:
        v = number(raw.get(name))
        if v is None:
            continue
        if name == "cgpa" and 10 < v <= 100:
            v = v / 10
        lo, hi = RANGES[name]
        out[name] = min(max(v, lo), hi)
    return out


def _z(values: dict[str, float], w: Weights) -> float:
    z = w.intercept
    for name in FEATURES:
        v = values.get(name)
        if name in EXTRA:
            z += w.w[name] * ((v if v is not None else EXTRA[name][1]) - EXTRA[name][1])
        else:
            z += w.w[name] * (v if v is not None else TYPICAL[name])
    return z


def sigmoid(z: float) -> float:
    return 1 / (1 + math.exp(-z)) if z >= 0 else math.exp(z) / (1 + math.exp(z))


def chance(values: dict[str, float], w: Weights) -> float:
    """Percent, kept between 1 and 99: a calculation can never be certain."""
    return min(99.0, max(1.0, 100 * sigmoid(_z(values, w))))


def band(pct: float) -> str:
    return "strong" if pct >= 70 else "good" if pct >= 40 else "building" if pct >= 15 else "low"


def score(raw: dict, w: Weights | None = None) -> Score:
    w = w or base_weights()
    values = clean(raw)
    pct = chance(values, w)
    parts = []
    for name, v in values.items():
        # Change in the chance if only this item went back to a typical student's value.
        diff = pct - chance({**values, name: TYPICAL[name]}, w)
        parts.append({"name": name, "value": v, "points": round(diff, 1)})
    parts.sort(key=lambda p: -abs(p["points"]))
    steps = []
    for name, step in STEPS.items():
        cur = values.get(name, TYPICAL[name] if name in CORE else EXTRA[name][1])
        hi = RANGES[name][1]
        if cur >= hi:
            continue
        new = min(hi, cur + step)
        gain = chance({**values, name: new}, w) - pct
        if gain >= 0.1:
            steps.append({"name": name, "from": round(cur, 1), "to": round(new, 1), "gain": round(gain, 1)})
    steps.sort(key=lambda s: -s["gain"])
    return Score(round(pct, 1), band(pct), values, parts, steps[:5], w.kind)


# ------------------------------------------------------------------ learning from real, reported results
def _solve(a: list[list[float]], b: list[float]) -> list[float]:
    n = len(b)
    m = [row[:] + [b[i]] for i, row in enumerate(a)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        m[i], m[p] = m[p], m[i]
        for r in range(i + 1, n):
            f = m[r][i] / m[i][i]
            for c in range(i, n + 1):
                m[r][c] -= f * m[i][c]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (m[i][n] - sum(m[i][c] * x[c] for c in range(i + 1, n))) / m[i][i]
    return x


def _row(values: dict[str, float]) -> list[float]:
    """Standardised around a typical student so every weight is pulled equally hard to its old value."""
    out = [1.0]
    for name in FEATURES:
        lo, hi = RANGES[name]
        v = values.get(name)
        out.append(((v if v is not None else TYPICAL[name]) - TYPICAL[name]) / (hi - lo))
    return out


def fit(rows: list[dict], start: Weights, pull: float = 5.0) -> Weights:
    """Logistic regression by Newton's method that starts at `start` and is pulled back to it, so a few
    hundred reports adjust the weights instead of replacing them."""
    x = [_row(clean(r["values"])) for r in rows]
    y = [1.0 if r["shortlisted"] else 0.0 for r in rows]
    spans = [RANGES[n][1] - RANGES[n][0] for n in FEATURES]
    prior = [_z({}, start)] + [start.w[n] * s for n, s in zip(FEATURES, spans, strict=True)]
    theta = prior[:]
    n = len(theta)
    ridge = [0.01] + [pull / 10] * (n - 1)
    for _ in range(50):
        grad = [ridge[j] * (prior[j] - theta[j]) for j in range(n)]
        hess = [[ridge[i] if i == j else 0.0 for j in range(n)] for i in range(n)]
        for row, target in zip(x, y, strict=True):
            p = sigmoid(sum(t * v for t, v in zip(theta, row, strict=True)))
            s = max(p * (1 - p), 1e-6)
            for i in range(n):
                grad[i] += (target - p) * row[i]
                for j in range(n):
                    hess[i][j] += s * row[i] * row[j]
        step = _solve(hess, grad)
        size = max(abs(d) for d in step)
        scale = min(1.0, 2.0 / size) if size else 1.0
        theta = [t + scale * d for t, d in zip(theta, step, strict=True)]
        if size < 1e-7:
            break
    w = {n_: t / s for n_, t, s in zip(FEATURES, theta[1:], spans, strict=True)}
    intercept = theta[0] - sum(w[n_] * TYPICAL[n_] for n_ in CORE)
    return Weights(intercept, w, "real-outcomes", len(rows))


def evaluate(rows: list[dict], w: Weights) -> dict:
    """How the score did against real results: accuracy, AUC, Brier score and a calibration table."""
    if not rows:
        return {"n": 0}
    ps = [chance(clean(r["values"]), w) / 100 for r in rows]
    ys = [1 if r["shortlisted"] else 0 for r in rows]
    n, pos = len(ys), sum(ys)
    out = {"n": n, "positives": pos, "mean_score": round(100 * sum(ps) / n, 1), "real_rate": round(100 * pos / n, 1),
           "accuracy": round(sum((p >= 0.5) == bool(y) for p, y in zip(ps, ys, strict=True)) / n, 3),
           "brier": round(sum((p - y) ** 2 for p, y in zip(ps, ys, strict=True)) / n, 3), "auc": None}
    if 0 < pos < n:
        good = [p for p, y in zip(ps, ys, strict=True) if y]
        bad = [p for p, y in zip(ps, ys, strict=True) if not y]
        wins = sum((g > b) + 0.5 * (g == b) for g in good for b in bad)
        out["auc"] = round(wins / (len(good) * len(bad)), 3)
    bins = []
    for lo in range(0, 100, 20):
        idx = [i for i, p in enumerate(ps) if lo <= 100 * p < lo + 20 or (lo == 80 and p >= 1)]
        if idx:
            bins.append({"from": lo, "to": lo + 20, "n": len(idx), "score": round(100 * sum(ps[i] for i in idx) / len(idx), 1),
                         "real": round(100 * sum(ys[i] for i in idx) / len(idx), 1)})
    out["bins"] = bins
    out["drift"] = round(out["real_rate"] - out["mean_score"], 1)
    return out


def can_retrain(rows: list[dict]) -> bool:
    pos = sum(1 for r in rows if r["shortlisted"])
    return len(rows) >= config.RETRAIN_MIN and min(pos, len(rows) - pos) >= config.RETRAIN_MIN_CLASS
