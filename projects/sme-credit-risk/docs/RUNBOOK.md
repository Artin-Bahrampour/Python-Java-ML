# Runbook

1. Check `GET /health`; a non-200 response means the artifact cannot be loaded.
2. Check `GET /metrics` after each model deployment. Investigate PR-AUC degradation or Brier score increase before promoting a new artifact.
3. Alert if manual-review volume changes materially by industry or region. Compare incoming category distributions with the training metadata; unseen categories are accepted but require drift review.
4. Roll back by deploying the previous image/artifact version; never edit a live joblib file in place.
