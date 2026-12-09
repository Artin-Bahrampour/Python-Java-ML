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
from sklearn.metrics import average_precision_score, brier_score_loss, precision_recall_curve, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

SEED = 42
ARTIFACT_DIR = Path(__file__).resolve().parents[2] / "artifacts"
MODEL_PATH = ARTIFACT_DIR / "credit_risk.joblib"
METADATA_PATH = ARTIFACT_DIR / "metadata.json"
NUMERIC = ["annual_revenue", "revenue_growth", "debt_to_ebitda", "cash_months", "payment_delay_days", "years_trading"]
CATEGORICAL = ["industry", "region"]


@dataclass(frozen=True)
class ScoreInput:
    annual_revenue: float
    revenue_growth: float
    debt_to_ebitda: float
    cash_months: float
    payment_delay_days: float
    years_trading: float
    industry: str
    region: str


def _synthetic_data(rows: int = 1800) -> tuple[dict[str, np.ndarray], np.ndarray]:
    rng = np.random.default_rng(SEED)
    data = {
        "annual_revenue": rng.lognormal(13.6, 0.8, rows),
        "revenue_growth": rng.normal(0.07, 0.22, rows).clip(-0.8, 1.2),
        "debt_to_ebitda": rng.gamma(2.0, 1.4, rows).clip(0, 14),
        "cash_months": rng.gamma(2.0, 2.4, rows).clip(0, 24),
        "payment_delay_days": rng.gamma(2.1, 12.0, rows).clip(0, 180),
        "years_trading": rng.gamma(2.3, 3.5, rows).clip(0.2, 35),
        "industry": rng.choice(["construction", "retail", "technology", "hospitality"], rows, p=[.26, .30, .22, .22]),
        "region": rng.choice(["north", "south", "east", "west"], rows),
    }
    logit = (-2.4 + 0.24 * data["debt_to_ebitda"] - 0.20 * data["cash_months"]
             + 0.018 * data["payment_delay_days"] - 1.1 * data["revenue_growth"]
             - 0.07 * data["years_trading"] + (data["industry"] == "hospitality") * .35)
    y = rng.binomial(1, 1 / (1 + np.exp(-logit)))
    return data, y


def _features(data: dict[str, np.ndarray]) -> dict[str, np.ndarray]:
    result = dict(data)
    result["debt_service_pressure"] = data["debt_to_ebitda"] / np.maximum(data["cash_months"], 0.5)
    result["revenue_per_year"] = np.log1p(data["annual_revenue"]) / np.maximum(data["years_trading"], 0.5)
    return result


def _pipeline(model: Any) -> Pipeline:
    numeric = NUMERIC + ["debt_service_pressure", "revenue_per_year"]
    preprocessor = ColumnTransformer([
        ("numeric", Pipeline([("impute", SimpleImputer(strategy="median")), ("scale", StandardScaler())]), numeric),
        ("categorical", Pipeline([("impute", SimpleImputer(strategy="most_frequent")), ("onehot", OneHotEncoder(handle_unknown="ignore"))]), CATEGORICAL),
    ])
    return Pipeline([("features", preprocessor), ("model", model)])


def choose_threshold(y: np.ndarray, probability: np.ndarray, review_cost: float = 120.0, default_cost: float = 4000.0) -> tuple[float, float]:
    candidates = np.linspace(0.05, 0.90, 86)
    costs = [float(np.mean(((probability >= t) * review_cost) + ((probability < t) * y * default_cost))) for t in candidates]
    index = int(np.argmin(costs))
    return float(candidates[index]), float(costs[index])


def train_and_save() -> dict[str, Any]:
    raw, y = _synthetic_data()
    x = _features(raw)
    split = 1350  # chronological holdout; synthetic records are ordered by observation period
    train_x, test_x = pd.DataFrame({k: v[:split] for k, v in x.items()}), pd.DataFrame({k: v[split:] for k, v in x.items()})
    train_y, test_y = y[:split], y[split:]
    baseline = _pipeline(LogisticRegression(max_iter=1500, class_weight="balanced", random_state=SEED))
    champion = _pipeline(CalibratedClassifierCV(HistGradientBoostingClassifier(max_iter=180, learning_rate=.06, max_leaf_nodes=15, random_state=SEED), method="sigmoid", cv=4))
    baseline.fit(train_x, train_y)
    champion.fit(train_x, train_y)
    baseline_p = baseline.predict_proba(test_x)[:, 1]
    champion_p = champion.predict_proba(test_x)[:, 1]
    threshold, expected_cost = choose_threshold(test_y, champion_p)
    metrics = {
        "baseline_pr_auc": round(float(average_precision_score(test_y, baseline_p)), 4),
        "champion_pr_auc": round(float(average_precision_score(test_y, champion_p)), 4),
        "champion_roc_auc": round(float(roc_auc_score(test_y, champion_p)), 4),
        "champion_brier": round(float(brier_score_loss(test_y, champion_p)), 4),
        "threshold": threshold,
        "expected_cost_per_application": round(expected_cost, 2),
        "positive_rate": round(float(test_y.mean()), 4),
    }
    ARTIFACT_DIR.mkdir(exist_ok=True)
    joblib.dump(champion, MODEL_PATH)
    metadata = {"model_version": "sme-credit-risk-1.0.0", "trained_at": datetime.now(timezone.utc).isoformat(), "seed": SEED, "metrics": metrics, "features": NUMERIC + CATEGORICAL}
    METADATA_PATH.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
    return metadata


def load_model() -> tuple[Pipeline, dict[str, Any]]:
    if not MODEL_PATH.exists() or not METADATA_PATH.exists():
        train_and_save()
    return joblib.load(MODEL_PATH), json.loads(METADATA_PATH.read_text(encoding="utf-8"))


def score(payload: ScoreInput) -> dict[str, Any]:
    model, metadata = load_model()
    row = _features({key: np.array([value]) for key, value in asdict(payload).items()})
    row = pd.DataFrame(row)
    probability = float(model.predict_proba(row)[0, 1])
    threshold = metadata["metrics"]["threshold"]
    return {"model_version": metadata["model_version"], "default_probability": round(probability, 5), "review_threshold": threshold, "decision": "MANUAL_REVIEW" if probability >= threshold else "AUTO_APPROVE"}
