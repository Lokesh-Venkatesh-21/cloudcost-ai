"""
Cost anomaly detection.

Two complementary detectors:
  1. Isolation Forest on engineered features (multivariate, unsupervised).
  2. Rolling-window z-score (interpretable, fast).

A spend point is flagged if either detector fires above its threshold.
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

import numpy as np
import pandas as pd
from sklearn.ensemble import IsolationForest


@dataclass
class Anomaly:
    date: str
    cost: float
    expected: float
    deviation_pct: float
    severity: Literal["low", "medium", "high"]
    method: str


class AnomalyDetector:
    """Hybrid anomaly detector for daily cost series."""

    def __init__(self, contamination: float = 0.03, z_threshold: float = 3.0):
        self.contamination = contamination
        self.z_threshold = z_threshold
        self.iso_forest = IsolationForest(
            contamination=contamination,
            random_state=42,
            n_estimators=200,
        )

    @staticmethod
    def _build_features(s: pd.Series) -> pd.DataFrame:
        f = pd.DataFrame({"y": s.values})
        f["rolling_mean_7"] = s.rolling(7, min_periods=1).mean().values
        f["rolling_std_7"] = s.rolling(7, min_periods=1).std().fillna(0).values
        f["rolling_mean_30"] = s.rolling(30, min_periods=1).mean().values
        f["pct_change_1"] = s.pct_change(1).fillna(0).replace([np.inf, -np.inf], 0).values
        f["pct_change_7"] = s.pct_change(7).fillna(0).replace([np.inf, -np.inf], 0).values
        return f

    def detect(self, df: pd.DataFrame) -> list[Anomaly]:
        """Detect anomalies in a (ds, y) DataFrame."""
        if {"ds", "y"} - set(df.columns):
            raise ValueError("DataFrame must have columns 'ds' and 'y'")
        df = df.sort_values("ds").reset_index(drop=True)
        s = df["y"]

        feats = self._build_features(s)
        self.iso_forest.fit(feats)
        iso_pred = self.iso_forest.predict(feats)  # -1 anomaly, 1 normal

        rolling_mean = s.rolling(30, min_periods=7).mean()
        rolling_std = s.rolling(30, min_periods=7).std()
        z = ((s - rolling_mean) / rolling_std.replace(0, np.nan)).fillna(0)

        anomalies: list[Anomaly] = []
        for i, row in df.iterrows():
            is_iso = iso_pred[i] == -1
            is_z = abs(z.iloc[i]) > self.z_threshold
            if not (is_iso or is_z):
                continue

            if np.isnan(rolling_mean.iloc[i]):
                expected = float(s.mean())
            else:
                expected = float(rolling_mean.iloc[i])
            dev_pct = ((row["y"] - expected) / expected * 100) if expected else 0.0
            severity = self._severity(abs(dev_pct), abs(z.iloc[i]))
            if is_iso and is_z:
                method = "isolation_forest+zscore"
            elif is_iso:
                method = "isolation_forest"
            else:
                method = "zscore"

            anomalies.append(
                Anomaly(
                    date=pd.Timestamp(row["ds"]).strftime("%Y-%m-%d"),
                    cost=float(row["y"]),
                    expected=expected,
                    deviation_pct=float(dev_pct),
                    severity=severity,
                    method=method,
                )
            )
        return anomalies

    @staticmethod
    def _severity(dev_pct: float, z_abs: float) -> Literal["low", "medium", "high"]:
        if dev_pct > 100 or z_abs > 5:
            return "high"
        if dev_pct > 50 or z_abs > 3.5:
            return "medium"
        return "low"
