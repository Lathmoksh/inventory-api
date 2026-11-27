"""Demand forecasting engine using Prophet and statistical models."""
import warnings
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import pandas as pd
import numpy as np
from app.core.config import get_settings
from app.core.logging import logger
from app.forecasting.anomaly import AnomalyDetector

# Suppress Prophet warnings
warnings.filterwarnings("ignore", category=FutureWarning)

class ForecastingEngine:
    """Engine for SKU-level demand forecasting."""

    def __init__(self):
        self.settings = get_settings()
        self.anomaly_detector = AnomalyDetector()
        self._models: Dict[str, Any] = {}  # Cache trained models
        self._last_trained: Dict[str, datetime] = {}
        self._prophet_ready: Optional[bool] = None

    @property
    def is_prophet_available(self) -> bool:
        """Check if Prophet and its Stan compiler backend are available."""
        if self._prophet_ready is None:
            try:
                from prophet import Prophet
                m = Prophet()
                self._prophet_ready = hasattr(m, 'stan_backend') and m.stan_backend is not None
            except Exception:
                self._prophet_ready = False
                logger.info("Prophet Stan backend not configured in current environment; using statistical exponential smoothing")
        return self._prophet_ready

    async def forecast(
        self,
        sku: str,
        historical_data: List[Dict[str, Any]],
        horizon_days: int = None,
        include_intervals: bool = True
    ) -> Dict[str, Any]:
        """Generate demand forecast for a single SKU."""
        horizon = horizon_days or self.settings.FORECAST_HORIZON_DAYS

        if not historical_data:
            return self._empty_forecast(sku, horizon)

        # Prepare data
        df = self._prepare_data(historical_data)

        if len(df) < 14:
            # Not enough data, use simple moving average
            return self._simple_forecast(sku, df, horizon, include_intervals)

        if self.is_prophet_available:
            try:
                # Try Prophet first
                return await self._prophet_forecast(sku, df, horizon, include_intervals)
            except Exception as e:
                logger.warning(f"Prophet failed for {sku}, falling back to exponential smoothing: {e}")

        return self._exponential_smoothing_forecast(sku, df, horizon, include_intervals)

    def _prepare_data(self, historical_data: List[Dict[str, Any]]) -> pd.DataFrame:
        """Prepare time series data for forecasting."""
        df = pd.DataFrame(historical_data)
        df['ds'] = pd.to_datetime(df['ds'])
        df = df.sort_values('ds')

        # Aggregate by day
        daily = df.groupby('ds')['y'].sum().reset_index()

        # Fill missing dates
        date_range = pd.date_range(start=daily['ds'].min(), end=daily['ds'].max(), freq='D')
        daily = daily.set_index('ds').reindex(date_range, fill_value=0).reset_index()
        daily.columns = ['ds', 'y']

        return daily

    async def _prophet_forecast(
        self,
        sku: str,
        df: pd.DataFrame,
        horizon: int,
        include_intervals: bool
    ) -> Dict[str, Any]:
        """Generate forecast using Facebook Prophet."""
        from prophet import Prophet

        # Configure model
        model = Prophet(
            daily_seasonality=False,
            weekly_seasonality=True,
            yearly_seasonality=False,
            interval_width=self.settings.FORECAST_CONFIDENCE_LEVEL,
            changepoint_prior_scale=0.05
        )

        # Add custom seasonality if enough data
        if len(df) >= 30:
            model.add_seasonality(name='monthly', period=30.5, fourier_order=5)

        # Fit model
        model.fit(df)

        # Generate future dates
        future = model.make_future_dataframe(periods=horizon)
        forecast = model.predict(future)

        # Extract forecast values
        forecast_values = forecast['yhat'].tail(horizon).tolist()

        # Ensure non-negative
        forecast_values = [max(0, v) for v in forecast_values]

        result = {
            "sku": sku,
            "forecast": [round(v, 1) for v in forecast_values],
            "model_used": "prophet",
            "last_trained": datetime.now(),
            "anomaly_flags": []
        }

        if include_intervals:
            lower = forecast['yhat_lower'].tail(horizon).tolist()
            upper = forecast['yhat_upper'].tail(horizon).tolist()
            result["confidence_interval"] = {
                "lower": [round(max(0, v), 1) for v in lower],
                "upper": [round(v, 1) for v in upper]
            }

        # Detect anomalies
        historical_values = df['y'].tolist()
        result["anomaly_flags"] = self.anomaly_detector.detect_demand_anomaly(
            historical_values, forecast_values
        )

        # Cache model
        self._models[sku] = model
        self._last_trained[sku] = datetime.now()

        return result

    def _exponential_smoothing_forecast(
        self,
        sku: str,
        df: pd.DataFrame,
        horizon: int,
        include_intervals: bool
    ) -> Dict[str, Any]:
        """Fallback forecast using exponential smoothing."""
        values = df['y'].tolist()

        # Simple exponential smoothing
        alpha = 0.3
        smoothed = [values[0]]
        for val in values[1:]:
            smoothed.append(alpha * val + (1 - alpha) * smoothed[-1])

        # Forecast is last smoothed value
        last_smoothed = smoothed[-1]

        # Add slight weekly seasonality pattern
        if len(values) >= 7:
            weekly_pattern = []
            for i in range(7):
                day_values = [values[j] for j in range(i, len(values), 7)]
                weekly_pattern.append(np.mean(day_values) if day_values else last_smoothed)

            # Normalize pattern
            pattern_mean = np.mean(weekly_pattern)
            if pattern_mean > 0:
                weekly_pattern = [p / pattern_mean for p in weekly_pattern]
            else:
                weekly_pattern = [1.0] * 7

            # Apply pattern
            forecast_values = []
            last_day = df['ds'].iloc[-1].weekday()
            for i in range(horizon):
                day_idx = (last_day + i + 1) % 7
                forecast_values.append(last_smoothed * weekly_pattern[day_idx])
        else:
            forecast_values = [last_smoothed] * horizon

        forecast_values = [max(0, v) for v in forecast_values]

        result = {
            "sku": sku,
            "forecast": [round(v, 1) for v in forecast_values],
            "model_used": "exponential_smoothing",
            "last_trained": datetime.now(),
            "anomaly_flags": []
        }

        if include_intervals:
            std = np.std(values) if len(values) > 1 else 0
            result["confidence_interval"] = {
                "lower": [round(max(0, v - 1.96 * std), 1) for v in forecast_values],
                "upper": [round(v + 1.96 * std, 1) for v in forecast_values]
            }

        historical_values = df['y'].tolist()
        result["anomaly_flags"] = self.anomaly_detector.detect_demand_anomaly(
            historical_values, forecast_values
        )

        return result

    def _simple_forecast(
        self,
        sku: str,
        df: pd.DataFrame,
        horizon: int,
        include_intervals: bool
    ) -> Dict[str, Any]:
        """Very simple forecast for insufficient data."""
        values = df['y'].tolist()
        avg = np.mean(values) if values else 0

        forecast_values = [avg] * horizon

        result = {
            "sku": sku,
            "forecast": [round(v, 1) for v in forecast_values],
            "model_used": "simple_average",
            "last_trained": datetime.now(),
            "anomaly_flags": ["Insufficient historical data - using simple average"]
        }

        if include_intervals:
            result["confidence_interval"] = {
                "lower": [round(max(0, avg * 0.5), 1)] * horizon,
                "upper": [round(avg * 1.5, 1)] * horizon
            }

        return result

    def _empty_forecast(self, sku: str, horizon: int) -> Dict[str, Any]:
        """Return empty forecast when no data available."""
        return {
            "sku": sku,
            "forecast": [0.0] * horizon,
            "model_used": "none",
            "last_trained": datetime.now(),
            "anomaly_flags": ["No historical data available for this SKU"]
        }

    async def batch_forecast(
        self,
        skus: List[str],
        historical_data_map: Dict[str, List[Dict]],
        horizon_days: int = None,
        include_intervals: bool = True
    ) -> List[Dict[str, Any]]:
        """Generate forecasts for multiple SKUs."""
        results = []
        for sku in skus:
            data = historical_data_map.get(sku, [])
            forecast = await self.forecast(sku, data, horizon_days, include_intervals)
            results.append(forecast)
        return results
