# Loan Portfolio Drift Operations

An MLOps-oriented probability-of-default service for consumer-loan portfolios. Python owns model training, registry, inference and drift analysis; the Java 17 client demonstrates the REST contract.

## ML and operational capabilities

- Deterministic, realistic synthetic loan portfolio; reproducible seed and chronological validation.
- Feature engineering for loan-to-income and repayment pressure.
- Class-weighted logistic baseline versus calibrated histogram gradient-boosting champion.
- PR-AUC, ROC-AUC, Brier calibration score, precision/recall at a cost-optimized review threshold.
- JSON model registry with artifact version, metrics, feature inventory and reference distribution profile.
- Population Stability Index (PSI) drift monitor; alerts at PSI 0.20 or higher.
- API health and metrics endpoints, validation, error responses, unit tests, Docker and a root-monorepo CI template.

## Run

    cd python
    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    python -m app.train
    uvicorn app.api:app --reload

Then call `GET /health`, `GET /metrics`, or send a JSON loan to `POST /v1/score`. Compile the Java client after the API is running:

    javac java/src/main/java/com/example/portfolio/PortfolioMonitorClient.java
    java -cp java/src/main/java com.example.portfolio.PortfolioMonitorClient

## Monitoring and deployment

Use `POST /v1/monitor/drift` with at least 20 current applications. `docs/RUNBOOK.md` describes alert triage and rollback. Build a container with `docker build -t loan-portfolio-drift-ops .`.

The repository-level CI template is in `repo-workflows/`; copy it to the monorepo root `.github/workflows/` so GitHub Actions can run it.
