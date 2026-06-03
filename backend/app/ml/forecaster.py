"""
Prophet + XGBoost ensemble forecaster for cloud cost prediction.

Prophet captures trend and seasonality.
XGBoost models the residuals using engineered calendar + lag features.
Final forecast = Prophet baseline + XGBoost residual correction.

All training runs are tracked via MLflow.
"""
from __future__ import annotations

import logging
import os
from dataclasses import dataclass
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

logger = logging.getLogger(__name__)


@dataclass
class ForecastResult:
    history: pd.DataFrame  # columns: ds, y
    forecast: pd.DataFrame  # columns: ds, yhat, yhat_lower, yhat_upper
    metrics: dict[str, float]


class SeasonalTrendBaseline:
    """Prophet-like fallback for environments without a working Stan backend."""

    def __init__(self, interval_width: float = 0.95):
        self.interval_width = interval_width
        self.start_: pd.Timestamp | None = None
        self.end_: pd.Timestamp | None = None
        self.slope_: float = 0.0
        self.intercept_: float = 0.0
        self.dow_effect_: dict[int, float] = {}
        self.month_effect_: dict[int, float] = {}
        self.resid_std_: float = 0.0
        self.history_len_: int = 0

    def fit(self, df: pd.DataFrame) -> "SeasonalTrendBaseline":
        data = df[["ds", "y"]].sort_values("ds").reset_index(drop=True).copy()
        self.start_ = data["ds"].min()
        self.end_ = data["ds"].max()
        self.history_len_ = len(data)
        day_num = (data["ds"] - self.start_).dt.days.to_numpy()
        self.slope_, self.intercept_ = np.polyfit(day_num, data["y"].to_numpy(), deg=1)

        trend = self.intercept_ + self.slope_ * day_num
        residual = data["y"] - trend
        self.dow_effect_ = residual.groupby(data["ds"].dt.dayofweek).mean().to_dict()
        residual_after_dow = residual - data["ds"].dt.dayofweek.map(self.dow_effect_).fillna(0)
        self.month_effect_ = residual_after_dow.groupby(data["ds"].dt.month).mean().to_dict()
        final_residual = residual_after_dow - data["ds"].dt.month.map(self.month_effect_).fillna(0)
        self.resid_std_ = float(final_residual.std(ddof=0) or 0.0)
        return self

    def make_future_dataframe(self, periods: int, freq: str = "D") -> pd.DataFrame:
        if self.start_ is None or self.end_ is None:
            raise RuntimeError("Model not fitted. Call fit() first.")

        dates = pd.date_range(self.start_, self.end_ + pd.Timedelta(days=periods), freq=freq)
        return pd.DataFrame({"ds": dates})

    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        if self.start_ is None:
            raise RuntimeError("Model not fitted. Call fit() first.")

        out = df[["ds"]].copy()
        day_num = (out["ds"] - self.start_).dt.days.to_numpy()
        dow = out["ds"].dt.dayofweek.map(self.dow_effect_).fillna(0).to_numpy()
        month = out["ds"].dt.month.map(self.month_effect_).fillna(0).to_numpy()
        out["yhat"] = self.intercept_ + self.slope_ * day_num + dow + month
        interval = 1.96 * self.resid_std_
        out["yhat_lower"] = out["yhat"] - interval
        out["yhat_upper"] = out["yhat"] + interval
        return out


def _build_features(df: pd.DataFrame) -> pd.DataFrame:
    """Engineer calendar + lag features from a (ds, y) frame."""
    out = df.copy()
    out["dow"] = out["ds"].dt.dayofweek
    out["day"] = out["ds"].dt.day
    out["month"] = out["ds"].dt.month
    out["quarter"] = out["ds"].dt.quarter
    out["is_weekend"] = (out["dow"] >= 5).astype(int)
    out["is_month_end"] = (out["day"] >= 25).astype(int)
    for lag in (1, 7, 14, 30):
        out[f"lag_{lag}"] = out["y"].shift(lag)
    out["rolling_7"] = out["y"].rolling(7, min_periods=1).mean()
    out["rolling_30"] = out["y"].rolling(30, min_periods=1).mean()
    return out


class ProphetXGBForecaster:
    """Hybrid Prophet + XGBoost forecaster."""

    def __init__(self, horizon_days: int = 30, mlflow_tracking: bool = True):
        self.horizon_days = horizon_days
        self.mlflow_tracking = mlflow_tracking
        self.prophet_model = None
        self.xgb_model = None
        self.feature_cols: list[str] = []

    def _train_prophet(self, df: pd.DataFrame):
        try:
            from prophet import Prophet

            model = Prophet(
                yearly_seasonality=True,
                weekly_seasonality=True,
                daily_seasonality=False,
                changepoint_prior_scale=0.05,
                seasonality_prior_scale=10.0,
                interval_width=0.95,
            )
            model.fit(df)
            return model
        except Exception as exc:
            logger.warning("Prophet backend unavailable, using fallback baseline: %s", exc)
            return SeasonalTrendBaseline(interval_width=0.95).fit(df)

    def _train_xgb(self, residuals: pd.DataFrame):
        from xgboost import XGBRegressor
        feats = _build_features(residuals).dropna()
        self.feature_cols = [c for c in feats.columns if c not in ("ds", "y", "residual")]
        X = feats[self.feature_cols]
        y = feats["residual"]
        model = XGBRegressor(
            n_estimators=300,
            max_depth=5,
            learning_rate=0.05,
            subsample=0.85,
            colsample_bytree=0.85,
            random_state=42,
            n_jobs=-1,
            tree_method="hist",
        )
        model.fit(X, y)
        return model

    def fit(self, df: pd.DataFrame) -> "ProphetXGBForecaster":
        """Fit on a (ds, y) DataFrame."""
        if {"ds", "y"} - set(df.columns):
            raise ValueError("DataFrame must have columns 'ds' and 'y'")

        df = df[["ds", "y"]].sort_values("ds").reset_index(drop=True)

        # 1) Prophet baseline
        self.prophet_model = self._train_prophet(df)
        in_sample = self.prophet_model.predict(df[["ds"]])
        residuals = df.copy()
        residuals["residual"] = df["y"].values - in_sample["yhat"].values

        # 2) XGBoost on residuals
        self.xgb_model = self._train_xgb(residuals)

        # 3) MLflow logging
        if self.mlflow_tracking:
            self._log_mlflow(df, in_sample)

        return self

    def predict(self, history: pd.DataFrame) -> ForecastResult:
        """Forecast `horizon_days` into the future. `history` must have ds, y."""
        if self.prophet_model is None or self.xgb_model is None:
            raise RuntimeError("Model not fitted. Call fit() first.")

        future = self.prophet_model.make_future_dataframe(
            periods=self.horizon_days, freq="D"
        )
        prophet_fc = self.prophet_model.predict(future)

        # Build residual features over the full ds range using history y where available
        merged = future.merge(history[["ds", "y"]], on="ds", how="left")
        feats = _build_features(merged)
        # Forward-fill missing y so lag features compute even on future rows
        for col in feats.columns:
            if col.startswith(("lag_", "rolling_")):
                feats[col] = feats[col].ffill().fillna(history["y"].mean())

        X_future = feats[self.feature_cols].fillna(0)
        residual_pred = self.xgb_model.predict(X_future)

        prophet_fc["yhat"] = prophet_fc["yhat"] + residual_pred
        prophet_fc["yhat_lower"] = prophet_fc["yhat_lower"] + residual_pred
        prophet_fc["yhat_upper"] = prophet_fc["yhat_upper"] + residual_pred

        in_sample = prophet_fc[prophet_fc["ds"].isin(history["ds"])]
        metrics = self._evaluate(history, in_sample)

        forecast = prophet_fc.tail(self.horizon_days)[
            ["ds", "yhat", "yhat_lower", "yhat_upper"]
        ].reset_index(drop=True)

        return ForecastResult(history=history, forecast=forecast, metrics=metrics)

    @staticmethod
    def _evaluate(history: pd.DataFrame, in_sample: pd.DataFrame) -> dict[str, float]:
        merged = history.merge(in_sample[["ds", "yhat"]], on="ds", how="inner")
        if merged.empty:
            return {"mae": float("nan"), "mape": float("nan"), "rmse": float("nan")}
        err = merged["y"] - merged["yhat"]
        mae = float(np.mean(np.abs(err)))
        rmse = float(np.sqrt(np.mean(err ** 2)))
        mape = float(np.mean(np.abs(err / merged["y"].replace(0, np.nan))) * 100)
        return {"mae": mae, "rmse": rmse, "mape": mape}

    def _log_mlflow(self, df: pd.DataFrame, in_sample: pd.DataFrame) -> None:
        try:
            import mlflow

            mlflow.set_tracking_uri(os.getenv("MLFLOW_TRACKING_URI", "file:./mlflow"))
            mlflow.set_experiment("cloudcost-forecast")
            with mlflow.start_run():
                mlflow.log_param("horizon_days", self.horizon_days)
                mlflow.log_param("model", "prophet+xgboost")
                mlflow.log_param("n_train_rows", len(df))
                metrics = self._evaluate(df.rename(columns={"y": "y"}), in_sample)
                for k, v in metrics.items():
                    if not np.isnan(v):
                        mlflow.log_metric(k, v)
        except Exception as e:  # MLflow optional
            logger.warning(f"MLflow logging skipped: {e}")

    def save(self, path: str | Path) -> None:
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(
            {
                "prophet": self.prophet_model,
                "xgb": self.xgb_model,
                "feature_cols": self.feature_cols,
                "horizon_days": self.horizon_days,
            },
            path,
        )

    @classmethod
    def load(cls, path: str | Path) -> "ProphetXGBForecaster":
        bundle = joblib.load(path)
        inst = cls(horizon_days=bundle["horizon_days"], mlflow_tracking=False)
        inst.prophet_model = bundle["prophet"]
        inst.xgb_model = bundle["xgb"]
        inst.feature_cols = bundle["feature_cols"]
        return inst
