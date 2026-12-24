"""Trains the InternChance base model and writes data/model.json (weights + honest metrics).

    pip install -r requirements-train.txt
    python train_model.py

data/internship_data.csv is SYNTHETIC. Its label follows one formula exactly:
    0.30*cgpa + 0.25*dsa + 0.20*projects + 0.15*hackathons + 0.10*certs > 5.0
So the scores below only show how well a model copies that formula. They say nothing about how
often real students get shortlisted. The web app states this next to every number."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, brier_score_loss, f1_score, roc_auc_score
from sklearn.model_selection import train_test_split

ROOT = Path(__file__).resolve().parent
FEATURES = ["cgpa", "dsa", "projects", "hackathons", "certs"]
WEIGHTS = {"cgpa": 0.30, "dsa": 0.25, "projects": 0.20, "hackathons": 0.15, "certs": 0.10}


def main() -> None:
    df = pd.read_csv(ROOT / "data" / "internship_data.csv")
    x, y = df[FEATURES], df["shortlisted"]
    formula = (sum(df[k] * w for k, w in WEIGHTS.items()) > 5.0).astype(int)
    x_tr, x_te, y_tr, y_te = train_test_split(x, y, test_size=0.2, random_state=42, stratify=y)
    # Strong regularisation on purpose: the label is a hard cut-off, and an unregularised model would
    # answer 0% or 100% for almost everyone. A softer curve is more honest and easier to act on.
    chosen = LogisticRegression(C=0.001, max_iter=5000)
    models = {
        "Always 'not shortlisted' (baseline)": DummyClassifier(strategy="most_frequent"),
        "Random Forest (the first version)": RandomForestClassifier(n_estimators=100, random_state=42),
        "Logistic regression (used now)": chosen,
    }
    rows = []
    for name, m in models.items():
        m.fit(x_tr, y_tr)
        p = m.predict_proba(x_te)[:, 1]
        pred = (p >= 0.5).astype(int)
        rows.append({"model": name, "accuracy": round(accuracy_score(y_te, pred), 3), "f1": round(f1_score(y_te, pred, zero_division=0), 3),
                     "roc_auc": round(roc_auc_score(y_te, p), 3), "brier": round(brier_score_loss(y_te, p), 3)})
    out = {
        "kind": "synthetic-base", "trained_on": "data/internship_data.csv (synthetic, 5,000 rows)",
        "rows": len(df), "test_rows": len(x_te), "positive_rate": round(float(y.mean()), 3),
        "label_formula": "0.30*cgpa + 0.25*dsa + 0.20*projects + 0.15*hackathons + 0.10*certs > 5.0",
        "label_formula_match": round(float((formula == y).mean()), 4),
        "intercept": round(float(chosen.intercept_[0]), 5),
        "weights": {k: round(float(c), 5) for k, c in zip(FEATURES, chosen.coef_[0], strict=True)},
        "means": {k: round(float(x[k].mean()), 3) for k in FEATURES},
        "metrics": rows,
    }
    (ROOT / "data" / "model.json").write_text(json.dumps(out, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
