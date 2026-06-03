"""Tests for anomaly detector."""
import numpy as np
import pandas as pd
from app.ml.anomaly import AnomalyDetector


def _series_with_spike(n: int = 120, spike_idx: int = 100, spike_x: float = 5.0):
    rng = np.random.default_rng(0)
    base = 1000 + rng.normal(0, 30, n)
    base[spike_idx] = base[spike_idx] * spike_x
    return pd.DataFrame({
        "ds": pd.date_range("2025-01-01", periods=n, freq="D"),
        "y": base,
    })


def test_detects_obvious_spike():
    df = _series_with_spike()
    detector = AnomalyDetector(contamination=0.05, z_threshold=3.0)
    anomalies = detector.detect(df)
    assert len(anomalies) >= 1
    spike_date = df.iloc[100]["ds"].strftime("%Y-%m-%d")
    assert any(a.date == spike_date for a in anomalies)


def test_no_anomalies_in_flat_series():
    rng = np.random.default_rng(0)
    df = pd.DataFrame({
        "ds": pd.date_range("2025-01-01", periods=120, freq="D"),
        "y": 1000 + rng.normal(0, 5, 120),
    })
    detector = AnomalyDetector(contamination=0.01, z_threshold=4.0)
    anomalies = detector.detect(df)
    # Tight flat noise should produce very few or zero anomalies
    assert len(anomalies) <= 5


def test_severity_assignment():
    df = _series_with_spike(spike_x=10.0)
    detector = AnomalyDetector(contamination=0.05, z_threshold=2.0)
    anomalies = detector.detect(df)
    severities = {a.severity for a in anomalies}
    assert "high" in severities
