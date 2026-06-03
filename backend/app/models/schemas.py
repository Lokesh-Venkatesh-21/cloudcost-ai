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


class UnitEconomicsRow(BaseModel):
    service: str
    cost: float
    usage_amount: float
    cost_per_unit: float
    revenue: float
    margin: float
    margin_pct: float
    pct_of_total: float


class UnitEconomicsResponse(BaseModel):
    total_cost: float
    total_usage: float
    avg_cost_per_unit: float
    total_revenue: float
    gross_margin: float
    gross_margin_pct: float
    by_service: list[UnitEconomicsRow]


class PricingOpportunity(BaseModel):
    service: str
    current_cost: float
    optimized_cost: float
    estimated_savings: float
    savings_pct: float
    commitment_gap_pct: float
    recommendation: str


class PricingOptimizationResponse(BaseModel):
    target_commitment_pct: float
    total_current_cost: float
    total_estimated_savings: float
    opportunities: list[PricingOpportunity]


class CapacityPlanRow(BaseModel):
    service: str
    avg_daily_usage: float
    peak_daily_usage: float
    forecast_daily_usage: float
    current_capacity: float
    required_capacity: float
    current_utilization_pct: float
    headroom_pct: float
    risk: Literal["low", "medium", "high"]


class CapacityPlanResponse(BaseModel):
    forecast_growth_pct: float
    target_utilization_pct: float
    plans: list[CapacityPlanRow]
    high_risk_count: int


class RevenueServiceRow(BaseModel):
    service: str
    cost: float
    revenue: float
    margin: float
    margin_pct: float
    budget_variance: float


class RevenueOptimizationResponse(BaseModel):
    total_revenue: float
    total_cost: float
    gross_margin: float
    gross_margin_pct: float
    revenue_at_risk: float
    services: list[RevenueServiceRow]


class WhatIfResponse(BaseModel):
    service: str
    current_cost: float
    projected_cost: float
    current_usage: float
    projected_usage: float
    current_revenue: float
    projected_revenue: float
    projected_margin: float
    projected_margin_pct: float
    estimated_savings_vs_no_commit: float
