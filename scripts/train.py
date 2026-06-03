"""
End-to-end training script.

Run:
  python scripts/train.py --cur data/samples/aws_cur_sample.csv --horizon 60
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "backend"))

from app.ml.forecaster import ProphetXGBForecaster  # noqa: E402
from app.services.data_loader import CURLoader  # noqa: E402


def parse_args():
    p = argparse.ArgumentParser()
    p.add_argument("--cur", required=True, help="Path to AWS CUR CSV")
    p.add_argument("--horizon", type=int, default=30, help="Forecast horizon in days")
    p.add_argument("--out", default="backend/app/ml/artifacts/forecaster.joblib")
    p.add_argument("--no-mlflow", action="store_true")
    return p.parse_args()


def main():
    args = parse_args()
    print(f"Loading CUR data from {args.cur}")
    loader = CURLoader(args.cur)
    daily = loader.daily_totals()
    daily = daily.rename(columns={"usage_date": "ds", "cost": "y"})
    print(f"Loaded {len(daily)} days of history")

    forecaster = ProphetXGBForecaster(
        horizon_days=args.horizon,
        mlflow_tracking=not args.no_mlflow,
    )
    forecaster.fit(daily)
    result = forecaster.predict(daily)

    print("\nForecast metrics:")
    for k, v in result.metrics.items():
        print(f"  {k}: {v:.4f}")

    out_path = ROOT / args.out
    forecaster.save(out_path)
    print(f"\nSaved model to {out_path}")

    fc_path = ROOT / "data" / "processed" / "forecast.csv"
    fc_path.parent.mkdir(parents=True, exist_ok=True)
    result.forecast.to_csv(fc_path, index=False)
    print(f"Saved forecast to {fc_path}")


if __name__ == "__main__":
    main()
