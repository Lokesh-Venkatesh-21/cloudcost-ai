"""Tests for CUR data loader."""
import pandas as pd
import pytest
from app.services.data_loader import CURLoader


def _write_sample_cur(tmp_path):
    rows = []
    for i in range(10):
        rows.append({
            "lineItem/UsageStartDate": f"2026-01-{i+1:02d}",
            "lineItem/UsageAccountId": "111122223333",
            "lineItem/ProductCode": "AmazonEC2",
            "lineItem/UsageType": "BoxUsage:m5.large",
            "lineItem/UsageAmount": 100 + i,
            "lineItem/UnblendedCost": 9.6 + i,
            "lineItem/UnblendedRate": 0.096,
            "product/region": "us-east-1",
            "resourceTags/user:Environment": "production",
            "resourceTags/user:Team": "platform",
        })
    path = tmp_path / "cur.csv"
    pd.DataFrame(rows).to_csv(path, index=False)
    return path


def test_load(tmp_path):
    path = _write_sample_cur(tmp_path)
    loader = CURLoader(path)
    df = loader.load()
    assert len(df) == 10
    assert "cost" in df.columns
    assert df["cost"].sum() > 0


def test_daily_totals(tmp_path):
    path = _write_sample_cur(tmp_path)
    loader = CURLoader(path)
    daily = loader.daily_totals()
    assert len(daily) == 10
    assert (daily["cost"] > 0).all()


def test_missing_file():
    with pytest.raises(FileNotFoundError):
        CURLoader("/nonexistent/path.csv").load()


def test_kaggle_cloud_budget_normalizer(tmp_path):
    from scripts.normalize_kaggle_cloud_budget import normalize_cloud_budget

    path = tmp_path / "cloud_budget.csv"
    pd.DataFrame(
        [
            {
                "date": "2026-01-01",
                "cloud_provider": "AWS",
                "account_id": "acct-001",
                "service": "Compute",
                "resource_type": "VM",
                "usage_quantity": 10,
                "net_cost": 25.5,
                "region": "us-east-1",
                "environment": "prod",
                "department": "DataPlatform",
            },
            {
                "date": "2026-01-01",
                "cloud_provider": "Azure",
                "account_id": "acct-002",
                "service": "Storage",
                "resource_type": "Blob",
                "usage_quantity": 20,
                "net_cost": 5,
            },
        ]
    ).to_csv(path, index=False)

    normalized = normalize_cloud_budget(path, provider="AWS")

    assert len(normalized) == 1
    assert normalized.iloc[0]["lineItem/ProductCode"] == "Compute"
    assert normalized.iloc[0]["lineItem/UnblendedCost"] == 25.5
