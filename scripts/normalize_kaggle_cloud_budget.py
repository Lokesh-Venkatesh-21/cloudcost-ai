"""
Normalize Kaggle's Cloud Budget Dataset into AWS CUR-compatible columns.

Recommended source:
https://www.kaggle.com/datasets/rasikaekanayakadevlk/cloud-budget-dataset

The app and model train on a compact AWS CUR-like schema. This script lets a
downloaded Kaggle CSV feed the same pipeline without changing backend code.
"""
from __future__ import annotations

import argparse
from pathlib import Path

import pandas as pd

CUR_COLUMNS = [
    "lineItem/UsageStartDate",
    "lineItem/UsageAccountId",
    "lineItem/ProductCode",
    "lineItem/UsageType",
    "lineItem/UsageAmount",
    "lineItem/UnblendedCost",
    "lineItem/UnblendedRate",
    "product/region",
    "resourceTags/user:Environment",
    "resourceTags/user:Team",
]


def _first_available(row: pd.Series, names: list[str], default):
    for name in names:
        if name in row and pd.notna(row[name]):
            return row[name]
    return default


def normalize_cloud_budget(input_path: str | Path, provider: str = "AWS") -> pd.DataFrame:
    df = pd.read_csv(input_path)
    if "cloud_provider" in df.columns and provider:
        df = df[df["cloud_provider"].astype(str).str.upper() == provider.upper()]

    if df.empty:
        raise ValueError("No rows left after filtering the Kaggle dataset")

    rows = []
    for _, row in df.iterrows():
        date = _first_available(row, ["date", "UsageDate", "usage_date"], None)
        service = _first_available(row, ["service", "ServiceName", "resource_type"], "CloudService")
        account = _first_available(row, ["account_id", "project_id"], "acct-unknown")
        usage = float(_first_available(row, ["usage_quantity", "usage_amount"], 1.0) or 1.0)
        cost = float(
            _first_available(
                row,
                ["amortized_cost", "net_cost", "CostUSD", "cost", "list_cost"],
                0.0,
            )
            or 0.0
        )
        region = _first_available(row, ["region"], "us-east-1")
        environment = _first_available(row, ["environment"], "production")
        team = _first_available(row, ["department", "business_unit", "cost_center"], "finops")

        rows.append(
            {
                "lineItem/UsageStartDate": pd.Timestamp(date).strftime("%Y-%m-%d"),
                "lineItem/UsageAccountId": account,
                "lineItem/ProductCode": service,
                "lineItem/UsageType": _first_available(
                    row,
                    ["resource_type", "usage_unit"],
                    "KaggleUsage",
                ),
                "lineItem/UsageAmount": usage,
                "lineItem/UnblendedCost": cost,
                "lineItem/UnblendedRate": cost / usage if usage else 0.0,
                "product/region": region,
                "resourceTags/user:Environment": environment,
                "resourceTags/user:Team": team,
            }
        )

    out = pd.DataFrame(rows, columns=CUR_COLUMNS)
    out["lineItem/UsageStartDate"] = pd.to_datetime(out["lineItem/UsageStartDate"])
    return out.sort_values("lineItem/UsageStartDate").reset_index(drop=True)


def parse_args():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, help="Path to downloaded Kaggle CSV")
    parser.add_argument(
        "--output",
        default="data/samples/aws_cur_sample.csv",
        help="Destination AWS CUR-compatible CSV",
    )
    parser.add_argument(
        "--provider",
        default="AWS",
        help="Cloud provider filter when the source has a cloud_provider column",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    normalized = normalize_cloud_budget(args.input, provider=args.provider)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    normalized.to_csv(output, index=False)
    total_cost = normalized["lineItem/UnblendedCost"].sum()
    print(f"Wrote {len(normalized):,} rows to {output}")
    min_date = normalized["lineItem/UsageStartDate"].min()
    max_date = normalized["lineItem/UsageStartDate"].max()
    print(f"Date range: {min_date} -> {max_date}")
    print(f"Total cost: ${total_cost:,.2f}")


if __name__ == "__main__":
    main()
