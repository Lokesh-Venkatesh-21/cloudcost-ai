"""
Generate AWS Cost & Usage Report (CUR) compatible sample dataset.
Mirrors the schema of real AWS CUR exports so models can be trained
without needing access to a paid AWS account.

Outputs: data/samples/aws_cur_sample.csv
"""
import os
import random
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

random.seed(42)
np.random.seed(42)

SERVICES = [
    ("AmazonEC2", "Amazon Elastic Compute Cloud", "BoxUsage:m5.large", 0.096, 1.9),
    ("AmazonEC2", "Amazon Elastic Compute Cloud", "BoxUsage:t3.medium", 0.0416, 1.8),
    ("AmazonS3", "Amazon Simple Storage Service", "TimedStorage-ByteHrs", 0.023, 2.5),
    ("AmazonRDS", "Amazon Relational Database Service", "InstanceUsage:db.t3.medium", 0.068, 2.0),
    ("AWSLambda", "AWS Lambda", "Request", 0.0000002, 3.0),
    ("AmazonCloudFront", "Amazon CloudFront", "DataTransfer-Out-Bytes", 0.085, 2.2),
    ("AmazonEKS", "Amazon Elastic Kubernetes Service", "AmazonEKS-Hours", 0.10, 1.7),
    ("AmazonDynamoDB", "Amazon DynamoDB", "ReadCapacityUnit-Hrs", 0.00013, 2.4),
    ("AmazonSageMaker", "Amazon SageMaker", "ml.m5.large", 0.115, 2.6),
    ("AmazonRedshift", "Amazon Redshift", "Node:dc2.large", 0.25, 1.95),
]

REGIONS = ["us-east-1", "us-west-2", "eu-west-1", "ap-southeast-1"]
ACCOUNTS = ["111122223333", "444455556666", "777788889999"]
ENV_TAGS = ["production", "staging", "development", "qa"]
TEAM_TAGS = ["platform", "data", "ml", "web", "mobile"]


def generate_cur(days: int = 730, hourly: bool = False) -> pd.DataFrame:
    """Generate AWS CUR-compatible sample data with realistic patterns."""
    end_date = datetime(2026, 5, 31)
    start_date = end_date - timedelta(days=days)
    rows = []

    # Generate per-service daily usage with seasonality + growth + anomalies
    current = start_date
    day_idx = 0
    while current <= end_date:
        # Weekly seasonality (lower on weekends)
        weekday_factor = 0.7 if current.weekday() >= 5 else 1.0
        # Monthly seasonality (end-of-month batch jobs)
        month_factor = 1.2 if current.day >= 25 else 1.0
        # Linear growth (1% per month)
        growth_factor = 1.0 + (day_idx / 30.0) * 0.01

        for svc_code, svc_name, usage_type, base_price, revenue_multiplier in SERVICES:
            for region in REGIONS:
                for account in ACCOUNTS:
                    # Not every combo exists every day
                    if random.random() < 0.4:
                        continue

                    # Base usage with noise
                    base_usage = np.random.uniform(50, 5000)
                    usage = (
                        base_usage
                        * weekday_factor
                        * month_factor
                        * growth_factor
                        * np.random.uniform(0.85, 1.15)
                    )

                    # Inject anomalies (~2% of rows)
                    if random.random() < 0.02:
                        usage *= np.random.uniform(3, 8)

                    on_demand_cost = usage * base_price * np.random.uniform(0.95, 1.05)
                    reserved_effective_cost = on_demand_cost * np.random.uniform(0.62, 0.78)
                    savings_plan_effective_cost = on_demand_cost * np.random.uniform(0.70, 0.84)
                    reserved_coverage = np.random.beta(2.2, 3.2)
                    savings_plan_coverage = np.random.beta(1.8, 4.0)
                    spot_eligible = svc_code in {"AmazonEC2", "AmazonEKS", "AmazonSageMaker"}
                    spot_mix = np.random.uniform(0.0, 0.18) if spot_eligible else 0.0
                    blended_discount = (
                        reserved_coverage * 0.32
                        + savings_plan_coverage * 0.22
                        + spot_mix * 0.55
                    )
                    cost = on_demand_cost * max(0.45, 1 - blended_discount)
                    utilization_pct = float(np.clip(np.random.normal(0.68, 0.16), 0.18, 0.98))
                    provisioned_units = usage / utilization_pct
                    revenue = cost * revenue_multiplier * np.random.uniform(0.88, 1.18)
                    gross_margin = revenue - cost
                    budget_amount = cost * np.random.uniform(1.05, 1.35)

                    rows.append(
                        {
                            "identity/LineItemId": f"li-{day_idx}-{len(rows)}",
                            "identity/TimeInterval": (
                                f"{current.isoformat()}Z/"
                                f"{(current + timedelta(days=1)).isoformat()}Z"
                            ),
                            "bill/BillingPeriodStartDate": current.replace(day=1).strftime(
                                "%Y-%m-%d"
                            ),
                            "bill/PayerAccountId": "111122223333",
                            "lineItem/UsageAccountId": account,
                            "lineItem/UsageStartDate": current.strftime("%Y-%m-%d"),
                            "lineItem/UsageEndDate": (
                                current + timedelta(days=1)
                            ).strftime("%Y-%m-%d"),
                            "lineItem/ProductCode": svc_code,
                            "lineItem/UsageType": usage_type,
                            "lineItem/Operation": (
                                "RunInstances" if "EC2" in svc_code else "Standard"
                            ),
                            "lineItem/AvailabilityZone": f"{region}a",
                            "lineItem/UsageAmount": round(usage, 4),
                            "lineItem/CurrencyCode": "USD",
                            "lineItem/UnblendedRate": round(base_price, 8),
                            "lineItem/UnblendedCost": round(cost, 4),
                            "pricing/OnDemandCost": round(on_demand_cost, 4),
                            "pricing/ReservedEffectiveCost": round(
                                reserved_effective_cost, 4
                            ),
                            "pricing/SavingsPlanEffectiveCost": round(
                                savings_plan_effective_cost, 4
                            ),
                            "pricing/ReservedCoveragePct": round(reserved_coverage, 4),
                            "pricing/SavingsPlanCoveragePct": round(
                                savings_plan_coverage, 4
                            ),
                            "pricing/SpotMixPct": round(spot_mix, 4),
                            "capacity/ProvisionedUnits": round(provisioned_units, 4),
                            "capacity/UtilizedUnits": round(usage, 4),
                            "capacity/UtilizationPct": round(utilization_pct, 4),
                            "business/EstimatedRevenue": round(revenue, 4),
                            "business/GrossMargin": round(gross_margin, 4),
                            "business/BudgetAmount": round(budget_amount, 4),
                            "product/ProductName": svc_name,
                            "product/region": region,
                            "product/servicecode": svc_code,
                            "resourceTags/user:Environment": random.choice(ENV_TAGS),
                            "resourceTags/user:Team": random.choice(TEAM_TAGS),
                        }
                    )
        current += timedelta(days=1)
        day_idx += 1

    return pd.DataFrame(rows)


def main() -> None:
    out_dir = os.path.join(os.path.dirname(__file__), "..", "data", "samples")
    os.makedirs(out_dir, exist_ok=True)
    df = generate_cur(days=730)
    out_path = os.path.join(out_dir, "aws_cur_sample.csv")
    df.to_csv(out_path, index=False)
    print(f"Wrote {len(df):,} rows to {out_path}")
    min_date = df["lineItem/UsageStartDate"].min()
    max_date = df["lineItem/UsageStartDate"].max()
    print(f"Date range: {min_date} -> {max_date}")
    print(f"Total cost: ${df['lineItem/UnblendedCost'].sum():,.2f}")


if __name__ == "__main__":
    main()
