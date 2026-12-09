# Design

The Python service owns training, artifact persistence and online inference. The Java client is an integration boundary only: it calls POST `/v1/score` with JSON and receives probability, threshold, decision and model version.

The review threshold minimizes expected portfolio cost over a chronological holdout: each reviewed application costs 120 units and a missed default costs 4,000 units. This makes the decision policy auditable rather than using an arbitrary 0.5 cutoff.

Operationally, deploy one immutable container per model build; expose `/health` for readiness and `/metrics` for the last validation metrics. Retraining should be gated by PR-AUC, Brier score and segment-level review-rate checks before replacing the model artifact.
