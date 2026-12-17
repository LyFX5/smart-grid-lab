import pandas as pd
import numpy as np
from .forecast import ForecastModel, ForecastRequest, ForecastResult


class LastValue(ForecastModel):

    def forecast_kW(self, request: ForecastRequest) -> ForecastResult:

        horizon = request.horizon_steps
        history = request.history.to_numpy()

        if horizon <= 0:
            raise ValueError("Horizon must be positive")

        if len(history) == 0:
            raise ValueError("History cannot be empty")

        last_value = float(history[-1])

        if not np.isfinite(last_value):
            raise ValueError("Latest observation must be finite")

        forecast_np = np.full(horizon, last_value, dtype=float)
        index = pd.date_range(
            start=request.start,
            end=request.start + horizon - request.step_timedelta,
            freq=request.step_timedelta,
            name="timestamp",
        )
        forecast = pd.Series(
            forecast_np, index=index, name=request.history.name
        )
        result = ForecastResult(forecast, "last_value_baseline")
        return result


class Seasonal(ForecastModel): ...
