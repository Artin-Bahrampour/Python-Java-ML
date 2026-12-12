from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import json

import joblib
import numpy as np
import pandas as pd
from sklearn.calibration import CalibratedClassifierCV
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 2026
ROOT = Path(__file__).resolve().parents[2]
REGISTRY = ROOT / "model_registry"
MODEL = REGISTRY / "champion.joblib"
METADATA = REGISTRY / "metadata.json"
NUMERIC = ["loan_amount", "annual_income", "debt_ratio", "credit_history_years", "late_payments_12m", "utilization", "employment_months"]
CATEGORICAL = ["product", "region"]
FEATURES = NUMERIC + CATEGORICAL

@dataclass(frozen=True)
class LoanApplication:
    loan_amount: float
    annual_income: float
    debt_ratio: float
    credit_history_years: float
    late_payments_12m: int
    utilization: float
    employment_months: int
    product: str
    region: str


def make_portfolio(rows: int = 2400, shifted: bool = False) -> tuple[pd.DataFrame, np.ndarray]:
    rng = np.random.default_rng(SEED + int(shifted))
    income = rng.lognormal(11.15, .55, rows)
    utilization = rng.beta(2.2 if not shifted else 3.6, 3.5, rows)
    debt_ratio = rng.beta(2.0 if not shifted else 2.8, 4.0, rows)
    frame = pd.DataFrame({
        "loan_amount": rng.lognormal(10.5, .7, rows).clip(2500, 150000),
        "annual_income": income,
        "debt_ratio": debt_ratio,
        "credit_history_years": rng.gamma(2.2, 3.8, rows).clip(.2, 40),
        "late_payments_12m": rng.poisson(0.65 if not shifted else 1.1, rows).clip(0, 10),
        "utilization": utilization,
        "employment_months": rng.gamma(2.8, 21, rows).clip(1, 360),
        "product": rng.choice(["term", "revolving", "equipment"], rows, p=[.52, .31, .17] if not shifted else [.38, .46, .16]),
        "region": rng.choice(["north", "south", "east", "west"], rows),
    })
    logit = (-3.1 + 2.8 * frame.utilization + 2.0 * frame.debt_ratio + .42 * frame.late_payments_12m
             - .06 * frame.credit_history_years - .005 * frame.employment_months
             + (frame.product == "revolving") * .28)
    target = rng.binomial(1, 1 / (1 + np.exp(-logit)))
    return frame, target


def enrich(frame: pd.DataFrame) -> pd.DataFrame:
    enriched = frame.copy()
    enriched["loan_to_income"] = enriched.loan_amount / enriched.annual_income.clip(lower=1)
    enriched["repayment_pressure"] = enriched.debt_ratio * enriched.utilization
    return enriched


def build_pipeline(classifier: Any) -> Pipeline:
    numeric = NUMERIC + ["loan_to_income", "repayment_pressure"]
    pre = ColumnTransformer([
        ("numeric", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), numeric),
        ("category", Pipeline([("impute", SimpleImputer(strategy="most_frequent")), ("encode", OneHotEncoder(handle_unknown="ignore", sparse_output=False))]), CATEGORICAL),
    ])
    return Pipeline([("preprocess", pre), ("classifier", classifier)])


def select_threshold(y: np.ndarray, p: np.ndarray, review_cost: float = 80, loss_cost: float = 3500) -> tuple[float, float]:
    candidates = np.arange(.05, .91, .01)
    costs = [np.mean(np.where(p >= t, review_cost, y * loss_cost)) for t in candidates]
    index = int(np.argmin(costs))
    return round(float(candidates[index]), 2), round(float(costs[index]), 2)


def histogram(values: pd.Series, bins: int = 10) -> list[float]:
    counts, _ = np.histogram(values.astype(float), bins=bins, range=(float(values.min()), float(values.max()) + 1e-9))
    return (counts / max(counts.sum(), 1)).round(6).tolist()


def psi(expected: list[float], actual: list[float]) -> float:
    e, a = np.clip(np.array(expected), 1e-6, None), np.clip(np.array(actual), 1e-6, None)
    return round(float(np.sum((a - e) * np.log(a / e))), 4)


def train_and_register() -> dict[str, Any]:
    raw, y = make_portfolio()
    x = enrich(raw)
    train_x, valid_x, train_y, valid_y = x.iloc[:1800], x.iloc[1800:], y[:1800], y[1800:]
    baseline = build_pipeline(LogisticRegression(max_iter=1200, class_weight="balanced", random_state=SEED))
    champion = build_pipeline(CalibratedClassifierCV(HistGradientBoostingClassifier(max_iter=170, learning_rate=.07, max_leaf_nodes=15, random_state=SEED), method="sigmoid", cv=4))
    baseline.fit(train_x, train_y)
    champion.fit(train_x, train_y)
    bp, cp = baseline.predict_proba(valid_x)[:, 1], champion.predict_proba(valid_x)[:, 1]
    threshold, cost = select_threshold(valid_y, cp)
    decision = cp >= threshold
    baseline_pr = average_precision_score(valid_y, bp)
    metrics = {
        "baseline_pr_auc": round(float(baseline_pr), 4), "champion_pr_auc": round(float(average_precision_score(valid_y, cp)), 4),
        "champion_roc_auc": round(float(roc_auc_score(valid_y, cp)), 4), "champion_brier": round(float(brier_score_loss(valid_y, cp)), 4),
        "threshold": threshold, "review_precision": round(float(precision_score(valid_y, decision, zero_division=0)), 4),
        "review_recall": round(float(recall_score(valid_y, decision, zero_division=0)), 4), "expected_cost_per_loan": cost,
    }
    REGISTRY.mkdir(exist_ok=True)
    joblib.dump(champion, MODEL)
    profile = {f: histogram(train_x[f]) for f in NUMERIC}
    metadata = {"model_version": "portfolio-pd-1.0.0", "trained_at": datetime.now(timezone.utc).isoformat(), "seed": SEED,
                "metrics": metrics, "features": FEATURES, "reference_profile": profile, "approval_gate": "champion PR-AUC must exceed baseline and Brier must remain below 0.20"}
    METADATA.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def load_registered() -> tuple[Pipeline, dict[str, Any]]:
    if not MODEL.exists() or not METADATA.exists():
        train_and_register()
    return joblib.load(MODEL), json.loads(METADATA.read_text(encoding="utf-8"))


def score(application: LoanApplication) -> dict[str, Any]:
    model, metadata = load_registered()
    row = enrich(pd.DataFrame([asdict(application)]))
    probability = float(model.predict_proba(row)[0, 1])
    threshold = metadata["metrics"]["threshold"]
    return {"model_version": metadata["model_version"], "pd": round(probability, 5), "threshold": threshold,
            "decision": "REVIEW" if probability >= threshold else "APPROVE"}


def drift_report(records: list[dict[str, Any]]) -> dict[str, Any]:
    _, metadata = load_registered()
    frame = pd.DataFrame(records)
    missing = [f for f in FEATURES if f not in frame]
    if missing: raise ValueError(f"missing features: {', '.join(missing)}")
    scores = {f: psi(metadata["reference_profile"][f], histogram(frame[f])) for f in NUMERIC}
    alerts = [f for f, value in scores.items() if value >= .20]
    return {"model_version": metadata["model_version"], "records": len(frame), "psi": scores, "alerts": alerts,
            "status": "ALERT" if alerts else "STABLE"}
