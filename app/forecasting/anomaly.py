"""Anomaly detection for demand forecasting."""
import numpy as np
from typing import List, Dict, Any
from app.core.config import get_settings
from app.core.logging import logger

class AnomalyDetector:
    """Detects anomalies in time series data using statistical methods."""

    def __init__(self):
        self.settings = get_settings()
        self.z_threshold = self.settings.ANOMALY_Z_THRESHOLD

    def detect_zscore(self, values: List[float]) -> List[Dict[str, Any]]:
        """Detect anomalies using Z-score method."""
        if len(values) < 7:
            return []

        mean = np.mean(values)
        std = np.std(values)

        if std == 0:
            return []

        anomalies = []
        for i, val in enumerate(values):
            z_score = (val - mean) / std
            if abs(z_score) > self.z_threshold:
                anomalies.append({
                    "index": i,
                    "value": val,
                    "z_score": round(z_score, 2),
                    "mean": round(mean, 2),
                    "threshold": self.z_threshold,
                    "type": "spike" if z_score > 0 else "drop"
                })

        return anomalies

    def detect_iqr(self, values: List[float]) -> List[Dict[str, Any]]:
        """Detect anomalies using IQR method."""
        if len(values) < 4:
            return []

        q1 = np.percentile(values, 25)
        q3 = np.percentile(values, 75)
        iqr = q3 - q1
        lower_bound = q1 - 1.5 * iqr
        upper_bound = q3 + 1.5 * iqr

        anomalies = []
        for i, val in enumerate(values):
            if val < lower_bound or val > upper_bound:
                anomalies.append({
                    "index": i,
                    "value": val,
                    "bounds": [round(lower_bound, 2), round(upper_bound, 2)],
                    "type": "below_lower" if val < lower_bound else "above_upper"
                })

        return anomalies

    def detect_demand_anomaly(self, historical: List[float], forecast: List[float]) -> List[str]:
        """Detect significant demand changes between historical and forecast."""
        if not historical or not forecast:
            return []

        flags = []

        # Compare last historical avg with first forecast avg
        hist_avg = np.mean(historical[-7:]) if len(historical) >= 7 else np.mean(historical)
        forecast_avg = np.mean(forecast[:3])

        if hist_avg > 0:
            change = (forecast_avg - hist_avg) / hist_avg

            if change < -0.5:
                flags.append(f"Demand projected to drop {abs(change)*100:.0f}% next week")
            elif change > 0.5:
                flags.append(f"Demand projected to spike {change*100:.0f}% next week")

            # Check for zero forecast
            if all(f == 0 for f in forecast):
                flags.append("Zero demand forecasted - verify data quality")

        # Check forecast volatility
        forecast_std = np.std(forecast)
        forecast_mean = np.mean(forecast)
        if forecast_mean > 0 and forecast_std / forecast_mean > 0.5:
            flags.append("High volatility in forecast - confidence is low")

        return flags
