# Runbook

1. Read `GET /health`. If it fails, roll back to the previous container image and registry artifact.
2. Check `GET /metrics` after deployment. Do not promote if PR-AUC is below the baseline or Brier score exceeds the release gate.
3. Send a daily representative batch to `POST /v1/monitor/drift`. PSI >= 0.20 means pause automated policy changes, inspect source data and compare review rates by product and region.
4. Retrain only from versioned data. Record candidate metrics, approve the artifact, then deploy it as a new immutable image.
