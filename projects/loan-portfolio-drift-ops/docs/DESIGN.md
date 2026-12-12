# Design

The training pipeline writes an immutable joblib artifact and JSON registry metadata. Promotion is gated by PR-AUC exceeding the logistic baseline and a Brier score under 0.20. The inference API always returns the registry model version, enabling decisions to be traced to a specific artifact.

The business policy selects a review threshold by minimizing expected loss across a temporal holdout: review cost is 80 units and missed-default cost is 3,500 units. The drift endpoint compares current numeric feature distributions to stored reference histograms using PSI; scores at or above 0.20 require investigation.

Java is deliberately a thin integration client. Its contract is JSON over HTTP: `POST /v1/score` returns PD, decision, threshold and model version. This keeps ML dependencies isolated in the Python service.
