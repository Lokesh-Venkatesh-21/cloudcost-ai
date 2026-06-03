"""Pydantic response schemas."""
from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field


class CostPoint(BaseModel):
    date: str
    cost: float


class ServiceCost(BaseModel):
    service: str
    cost: float
    pct_of_total: float


class CostSummary(BaseModel):
    total_cost: float
    start_date: str
    end_date: str
    daily_avg: float
    top_services: list[ServiceCost]


class ForecastPoint(BaseModel):
    date: str
    yhat: float
    yhat_lower: float
    yhat_upper: float


class ForecastResponse(BaseModel):
    history: list[CostPoint]
    forecast: list[ForecastPoint]
    metrics: dict[str, float]
    horizon_days: int


class AnomalyOut(BaseModel):
    date: str
    cost: float
    expected: float
    deviation_pct: float
    severity: Literal["low", "medium", "high"]
    method: str


class AnomalyResponse(BaseModel):
    anomalies: list[AnomalyOut]
    total_detected: int
    high_severity_count: int


class HealthResponse(BaseModel):
    status: str = Field(default="ok")
    version: str
    mlflow_uri: str
