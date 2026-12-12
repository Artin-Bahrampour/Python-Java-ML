from typing import Any
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from .core import LoanApplication, load_registered, score, drift_report

app = FastAPI(title="Loan Portfolio Drift Operations", version="1.0.0")

class Loan(BaseModel):
    loan_amount: float = Field(gt=0); annual_income: float = Field(gt=0); debt_ratio: float = Field(ge=0, le=1)
    credit_history_years: float = Field(gt=0, le=60); late_payments_12m: int = Field(ge=0, le=50)
    utilization: float = Field(ge=0, le=1); employment_months: int = Field(gt=0, le=600)
    product: str = Field(min_length=2); region: str = Field(min_length=2)

class DriftBatch(BaseModel):
    records: list[dict[str, Any]] = Field(min_length=20, max_length=10000)

@app.get("/health")
def health():
    _, metadata = load_registered()
    return {"status": "ok", "model_version": metadata["model_version"]}

@app.get("/metrics")
def metrics():
    _, metadata = load_registered()
    return metadata["metrics"]

@app.post("/v1/score")
def scoring(loan: Loan):
    return score(LoanApplication(**loan.model_dump()))

@app.post("/v1/monitor/drift")
def monitor(batch: DriftBatch):
    try: return drift_report(batch.records)
    except ValueError as exc: raise HTTPException(status_code=422, detail=str(exc)) from exc
