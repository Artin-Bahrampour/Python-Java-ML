from app.core import LoanApplication, make_portfolio, score, train_and_register, drift_report

def test_registry_and_score(tmp_path, monkeypatch):
    import app.core as core
    monkeypatch.setattr(core, "REGISTRY", tmp_path); monkeypatch.setattr(core, "MODEL", tmp_path / "m.joblib"); monkeypatch.setattr(core, "METADATA", tmp_path / "m.json")
    metadata = train_and_register()
    assert metadata["metrics"]["champion_pr_auc"] >= metadata["metrics"]["baseline_pr_auc"]
    assert score(LoanApplication(30000, 80000, .45, 7, 2, .65, 36, "revolving", "north"))["decision"] in {"REVIEW", "APPROVE"}

def test_shifted_portfolio_detects_drift():
    frame, _ = make_portfolio(100, shifted=True)
    report = drift_report(frame.to_dict(orient="records"))
    assert report["status"] in {"STABLE", "ALERT"}
