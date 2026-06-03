"""FinOps analytics for pricing, capacity, and revenue decisions."""
from __future__ import annotations

import numpy as np
import pandas as pd


def _safe_div(num: float, den: float) -> float:
    return float(num / den) if den else 0.0


def unit_economics(df: pd.DataFrame) -> dict:
    total_cost = float(df["cost"].sum())
    total_usage = float(df["usage_amount"].sum())
    total_revenue = float(df["estimated_revenue"].sum())
    margin = float(df["gross_margin"].sum())

    by_service = []
    grouped = df.groupby("service", as_index=False).agg(
        cost=("cost", "sum"),
        usage_amount=("usage_amount", "sum"),
        revenue=("estimated_revenue", "sum"),
        margin=("gross_margin", "sum"),
    )
    grouped = grouped.sort_values("cost", ascending=False)
    for _, row in grouped.iterrows():
        by_service.append(
            {
                "service": row["service"],
                "cost": float(row["cost"]),
                "usage_amount": float(row["usage_amount"]),
                "cost_per_unit": _safe_div(float(row["cost"]), float(row["usage_amount"])),
                "revenue": float(row["revenue"]),
                "margin": float(row["margin"]),
                "margin_pct": _safe_div(float(row["margin"]), float(row["revenue"])) * 100,
                "pct_of_total": _safe_div(float(row["cost"]), total_cost) * 100,
            }
        )

    return {
        "total_cost": total_cost,
        "total_usage": total_usage,
        "avg_cost_per_unit": _safe_div(total_cost, total_usage),
        "total_revenue": total_revenue,
        "gross_margin": margin,
        "gross_margin_pct": _safe_div(margin, total_revenue) * 100,
        "by_service": by_service,
    }


def pricing_optimization(df: pd.DataFrame, target_commitment_pct: float = 0.85) -> dict:
    opportunities = []
    grouped = df.groupby("service", as_index=False).agg(
        current_cost=("cost", "sum"),
        on_demand_cost=("on_demand_cost", "sum"),
        reserved_effective_cost=("reserved_effective_cost", "sum"),
        savings_plan_effective_cost=("savings_plan_effective_cost", "sum"),
        reserved_coverage_pct=("reserved_coverage_pct", "mean"),
        savings_plan_coverage_pct=("savings_plan_coverage_pct", "mean"),
    )

    for _, row in grouped.iterrows():
        commitment_gap = max(
            0.0,
            target_commitment_pct
            - float(row["reserved_coverage_pct"])
            - float(row["savings_plan_coverage_pct"]),
        )
        best_committed = min(
            float(row["reserved_effective_cost"]),
            float(row["savings_plan_effective_cost"]),
        )
        optimized_cost = (
            float(row["current_cost"]) * (1 - commitment_gap)
            + best_committed * commitment_gap
        )
        savings = max(0.0, float(row["current_cost"]) - optimized_cost)
        if float(row["reserved_effective_cost"]) < float(row["savings_plan_effective_cost"]):
            recommendation = "Increase reserved instance coverage"
        else:
            recommendation = "Increase savings plan coverage"

        opportunities.append(
            {
                "service": row["service"],
                "current_cost": float(row["current_cost"]),
                "optimized_cost": float(optimized_cost),
                "estimated_savings": float(savings),
                "savings_pct": _safe_div(savings, float(row["current_cost"])) * 100,
                "commitment_gap_pct": commitment_gap * 100,
                "recommendation": recommendation,
            }
        )

    opportunities = sorted(opportunities, key=lambda x: x["estimated_savings"], reverse=True)
    return {
        "target_commitment_pct": target_commitment_pct * 100,
        "total_current_cost": float(df["cost"].sum()),
        "total_estimated_savings": float(sum(x["estimated_savings"] for x in opportunities)),
        "opportunities": opportunities,
    }


def capacity_plan(
    df: pd.DataFrame,
    forecast_growth_pct: float = 0.45,
    target_utilization_pct: float = 0.72,
) -> dict:
    plans = []
    last_date = df["usage_date"].max()
    recent = df[df["usage_date"] >= last_date - pd.Timedelta(days=30)]
    grouped = recent.groupby("service", as_index=False).agg(
        avg_daily_usage=("utilized_units", "mean"),
        peak_daily_usage=("utilized_units", "max"),
        provisioned_units=("provisioned_units", "mean"),
        current_utilization_pct=("utilization_pct", "mean"),
    )

    for _, row in grouped.iterrows():
        forecast_usage = float(row["avg_daily_usage"]) * (1 + forecast_growth_pct)
        required_capacity = forecast_usage / max(target_utilization_pct, 0.01)
        current_capacity = float(row["provisioned_units"])
        headroom_pct = _safe_div(current_capacity - forecast_usage, current_capacity) * 100
        if headroom_pct < 5:
            risk = "high"
        elif headroom_pct < 18:
            risk = "medium"
        else:
            risk = "low"
        plans.append(
            {
                "service": row["service"],
                "avg_daily_usage": float(row["avg_daily_usage"]),
                "peak_daily_usage": float(row["peak_daily_usage"]),
                "forecast_daily_usage": forecast_usage,
                "current_capacity": current_capacity,
                "required_capacity": float(required_capacity),
                "current_utilization_pct": float(row["current_utilization_pct"]) * 100,
                "headroom_pct": float(headroom_pct),
                "risk": risk,
            }
        )

    plans = sorted(plans, key=lambda x: {"high": 0, "medium": 1, "low": 2}[x["risk"]])
    return {
        "forecast_growth_pct": forecast_growth_pct * 100,
        "target_utilization_pct": target_utilization_pct * 100,
        "plans": plans,
        "high_risk_count": sum(1 for x in plans if x["risk"] == "high"),
    }


def revenue_optimization(df: pd.DataFrame) -> dict:
    grouped = df.groupby("service", as_index=False).agg(
        cost=("cost", "sum"),
        revenue=("estimated_revenue", "sum"),
        margin=("gross_margin", "sum"),
        budget=("budget_amount", "sum"),
    )
    grouped["margin_pct"] = np.where(
        grouped["revenue"] > 0,
        grouped["margin"] / grouped["revenue"] * 100,
        0,
    )
    grouped["budget_variance"] = grouped["budget"] - grouped["cost"]
    grouped = grouped.sort_values("margin", ascending=False)

    services = [
        {
            "service": row["service"],
            "cost": float(row["cost"]),
            "revenue": float(row["revenue"]),
            "margin": float(row["margin"]),
            "margin_pct": float(row["margin_pct"]),
            "budget_variance": float(row["budget_variance"]),
        }
        for _, row in grouped.iterrows()
    ]
    total_revenue = float(grouped["revenue"].sum())
    total_cost = float(grouped["cost"].sum())
    total_margin = float(grouped["margin"].sum())
    low_margin = [x for x in services if x["margin_pct"] < 45]

    return {
        "total_revenue": total_revenue,
        "total_cost": total_cost,
        "gross_margin": total_margin,
        "gross_margin_pct": _safe_div(total_margin, total_revenue) * 100,
        "revenue_at_risk": float(sum(x["revenue"] for x in low_margin)),
        "services": services,
    }


def what_if(
    df: pd.DataFrame,
    service: str,
    usage_growth_pct: float = 0.20,
    price_change_pct: float = 0.0,
    commitment_coverage_pct: float = 0.60,
) -> dict:
    scoped = df[df["service"] == service]
    if scoped.empty:
        raise ValueError(f"Unknown service: {service}")

    current_cost = float(scoped["cost"].sum())
    current_usage = float(scoped["usage_amount"].sum())
    current_revenue = float(scoped["estimated_revenue"].sum())
    growth_factor = 1 + usage_growth_pct
    price_factor = 1 + price_change_pct
    discount_factor = 1 - max(0.0, min(commitment_coverage_pct, 1.0)) * 0.28
    projected_cost = current_cost * growth_factor * price_factor * discount_factor
    projected_revenue = current_revenue * growth_factor
    projected_margin = projected_revenue - projected_cost

    return {
        "service": service,
        "current_cost": current_cost,
        "projected_cost": float(projected_cost),
        "current_usage": current_usage,
        "projected_usage": float(current_usage * growth_factor),
        "current_revenue": current_revenue,
        "projected_revenue": float(projected_revenue),
        "projected_margin": float(projected_margin),
        "projected_margin_pct": _safe_div(float(projected_margin), float(projected_revenue)) * 100,
        "estimated_savings_vs_no_commit": float(
            current_cost * growth_factor * price_factor - projected_cost
        ),
    }
