# SME Credit Risk Platform

Production-oriented credit-risk decision service for small-business lending. The Python service trains a calibrated gradient-boosting champion against a class-weighted logistic-regression baseline. A Java 17 client demonstrates the HTTP integration.

## ML design

- Deterministic synthetic portfolio generator with an explicit default mechanism and seed 42.
- Data-quality protection: API ranges, model imputation, categorical unknown handling.
- Feature engineering: debt-service pressure and log revenue per operating year.
- Chronological holdout, PR-AUC / ROC-AUC / Brier score, calibrated probabilities, and an expected-cost review threshold.
- Persisted model and JSON metadata with training timestamp, model version, seed, features and evaluation metrics.

## Run locally

    cd python
    python3 -m venv .venv && source .venv/bin/activate
    pip install -r requirements.txt
    python -m app.train
    uvicorn app.api:app --reload

In another terminal:

    curl http://localhost:8000/health
    curl -X POST http://localhost:8000/v1/score -H 'Content-Type: application/json' -d '{"annual_revenue":800000,"revenue_growth":-0.2,"debt_to_ebitda":7,"cash_months":1,"payment_delay_days":70,"years_trading":2,"industry":"retail","region":"north"}'

Compile and run the Java integration after starting the API:

    javac java/src/main/java/com/example/credit/CreditRiskClient.java
    java -cp java/src/main/java com.example.credit.CreditRiskClient

## Test and container

    cd python && pytest -q
    docker build -t sme-credit-risk .
    docker run -p 8000:8000 sme-credit-risk

The `repo-workflows` directory holds a workflow designed to be copied to the root repository `.github/workflows/` when this project is added to a monorepo.
