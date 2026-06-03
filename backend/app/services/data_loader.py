"""AWS CUR data loading and preprocessing."""
from __future__ import annotations

from pathlib import Path
from typing import Optional

import pandas as pd

# Canonical column mapping from raw CUR -> internal schema
CUR_COLUMN_MAP = {
    "lineItem/UsageStartDate": "usage_date",
    "lineItem/UsageAccountId": "account_id",
    "lineItem/ProductCode": "service",
    "lineItem/UsageType": "usage_type",
    "lineItem/UsageAmount": "usage_amount",
    "lineItem/UnblendedCost": "cost",
    "lineItem/UnblendedRate": "rate",
    "product/region": "region",
    "resourceTags/user:Environment": "environment",
    "resourceTags/user:Team": "team",
}

OPTIONAL_COLUMN_MAP = {
    "pricing/OnDemandCost": "on_demand_cost",
    "pricing/ReservedEffectiveCost": "reserved_effective_cost",
    "pricing/SavingsPlanEffectiveCost": "savings_plan_effective_cost",
    "pricing/ReservedCoveragePct": "reserved_coverage_pct",
    "pricing/SavingsPlanCoveragePct": "savings_plan_coverage_pct",
    "pricing/SpotMixPct": "spot_mix_pct",
    "capacity/ProvisionedUnits": "provisioned_units",
    "capacity/UtilizedUnits": "utilized_units",
    "capacity/UtilizationPct": "utilization_pct",
    "business/EstimatedRevenue": "estimated_revenue",
    "business/GrossMargin": "gross_margin",
    "business/BudgetAmount": "budget_amount",
}


class CURLoader:
    """Load and normalize AWS Cost and Usage Reports."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> pd.DataFrame:
        if not self.path.exists():
            raise FileNotFoundError(f"CUR file not found at {self.path}")

        df = pd.read_csv(self.path)
        df = df.rename(columns={**CUR_COLUMN_MAP, **OPTIONAL_COLUMN_MAP})
        df["usage_date"] = pd.to_datetime(df["usage_date"])
        df["cost"] = pd.to_numeric(df["cost"], errors="coerce").fillna(0)
        df["usage_amount"] = pd.to_numeric(df["usage_amount"], errors="coerce").fillna(0)
        self._add_optional_defaults(df)
        return df[list(CUR_COLUMN_MAP.values()) + list(OPTIONAL_COLUMN_MAP.values())]

    @staticmethod
    def _add_optional_defaults(df: pd.DataFrame) -> None:
        """Backfill DS portfolio fields when an input CUR lacks them."""
        numeric_defaults = {
            "on_demand_cost": df["cost"],
            "reserved_effective_cost": df["cost"] * 0.72,
            "savings_plan_effective_cost": df["cost"] * 0.80,
            "reserved_coverage_pct": 0.35,
            "savings_plan_coverage_pct": 0.20,
            "spot_mix_pct": 0.04,
            "provisioned_units": df["usage_amount"] / 0.70,
            "utilized_units": df["usage_amount"],
            "utilization_pct": 0.70,
            "estimated_revenue": df["cost"] * 1.85,
            "gross_margin": df["cost"] * 0.85,
            "budget_amount": df["cost"] * 1.20,
        }
        for col, default in numeric_defaults.items():
            if col not in df.columns:
                df[col] = default
            df[col] = pd.to_numeric(df[col], errors="coerce")
            df[col] = df[col].fillna(default if not hasattr(default, "fillna") else 0)

    def daily_totals(self, df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        if df is None:
            df = self.load()
        return (
            df.groupby("usage_date", as_index=False)["cost"]
            .sum()
            .sort_values("usage_date")
            .reset_index(drop=True)
        )

    def by_service(self, df: Optional[pd.DataFrame] = None) -> pd.DataFrame:
        if df is None:
            df = self.load()
        return (
            df.groupby(["usage_date", "service"], as_index=False)["cost"]
            .sum()
            .sort_values(["usage_date", "service"])
            .reset_index(drop=True)
        )

    def by_dimension(
        self, dimension: str, df: Optional[pd.DataFrame] = None
    ) -> pd.DataFrame:
        if df is None:
            df = self.load()
        if dimension not in df.columns:
            raise ValueError(f"Unknown dimension: {dimension}")
        return (
            df.groupby(["usage_date", dimension], as_index=False)["cost"]
            .sum()
            .sort_values(["usage_date", dimension])
            .reset_index(drop=True)
        )
