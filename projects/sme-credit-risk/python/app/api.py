from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field
from .core import ScoreInput, load_model, score

app = FastAPI(title="SME Credit Risk API", version="1.0.0")

class Application(BaseModel):
    annual_revenue: float = Field(gt=0)
    revenue_growth: float = Field(ge=-1, le=3)
    debt_to_ebitda: float = Field(ge=0, le=30)
    cash_months: float = Field(ge=0, le=60)
    payment_delay_days: float = Field(ge=0, le=365)
    years_trading: float = Field(gt=0, le=100)
    industry: str = Field(min_length=2, max_length=40)
    region: str = Field(min_length=2, max_length=30)

@app.get("/health")
def health():
    _, metadata = load_model()
    return {"status": "ok", "model_version": metadata["model_version"]}

@app.get("/metrics")
def metrics():
    _, metadata = load_model()
    return metadata["metrics"]

@app.post("/v1/score")
def scoring(application: Application):
    try:
        return score(ScoreInput(**application.model_dump()))
    except Exception as exc:
        raise HTTPException(status_code=503, detail="model unavailable") from exc
