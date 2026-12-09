from app.core import ScoreInput, score, train_and_save

def test_training_metadata_contains_business_metrics(tmp_path, monkeypatch):
    import app.core as core
    monkeypatch.setattr(core, "ARTIFACT_DIR", tmp_path)
    monkeypatch.setattr(core, "MODEL_PATH", tmp_path / "credit_risk.joblib")
    monkeypatch.setattr(core, "METADATA_PATH", tmp_path / "metadata.json")
    metadata = train_and_save()
    assert metadata["metrics"]["champion_pr_auc"] >= 0
    assert 0 < metadata["metrics"]["threshold"] < 1

def test_score_returns_actionable_decision():
    result = score(ScoreInput(annual_revenue=800000, revenue_growth=-.2, debt_to_ebitda=7, cash_months=1, payment_delay_days=70, years_trading=2, industry="retail", region="north"))
    assert result["decision"] in {"MANUAL_REVIEW", "AUTO_APPROVE"}
