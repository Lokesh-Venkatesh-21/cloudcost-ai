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


class CURLoader:
    """Load and normalize AWS Cost and Usage Reports."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    def load(self) -> pd.DataFrame:
        if not self.path.exists():
            raise FileNotFoundError(f"CUR file not found at {self.path}")

        df = pd.read_csv(self.path)
        df = df.rename(columns=CUR_COLUMN_MAP)
        df["usage_date"] = pd.to_datetime(df["usage_date"])
        df["cost"] = pd.to_numeric(df["cost"], errors="coerce").fillna(0)
        df["usage_amount"] = pd.to_numeric(df["usage_amount"], errors="coerce").fillna(0)
        return df[list(CUR_COLUMN_MAP.values())]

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
