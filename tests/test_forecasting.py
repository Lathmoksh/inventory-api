"""Unit tests for forecasting module."""
import pytest
from datetime import datetime, timedelta
from app.forecasting.engine import ForecastingEngine
from app.forecasting.anomaly import AnomalyDetector

@pytest.mark.asyncio
async def test_forecast_basic():
    engine = ForecastingEngine()

    # Generate mock historical data
    historical = []
    base_date = datetime.now() - timedelta(days=30)
    for i in range(30):
        historical.append({
            "ds": (base_date + timedelta(days=i)).isoformat(),
            "y": 100 + i * 2
        })

    result = await engine.forecast("SKU-TEST", historical, horizon_days=7)
    assert result["sku"] == "SKU-TEST"
    assert len(result["forecast"]) == 7
    assert result["model_used"] in ["prophet", "exponential_smoothing", "simple_average"]

@pytest.mark.asyncio
async def test_forecast_empty_data():
    engine = ForecastingEngine()
    result = await engine.forecast("SKU-EMPTY", [], horizon_days=7)
    assert all(f == 0.0 for f in result["forecast"])
    assert "No historical data" in result["anomaly_flags"][0]

def test_anomaly_detector_zscore():
    detector = AnomalyDetector()
    values = [10, 12, 11, 13, 10, 100, 12, 11]  # 100 is anomaly
    anomalies = detector.detect_zscore(values)
    assert len(anomalies) > 0
    assert any(a["value"] == 100 for a in anomalies)

def test_anomaly_detector_demand_drop():
    detector = AnomalyDetector()
    historical = [100, 110, 105, 115, 108]
    forecast = [20, 22, 21, 19, 20]  # 80% drop
    flags = detector.detect_demand_anomaly(historical, forecast)
    assert len(flags) > 0
    assert any("drop" in f for f in flags)
