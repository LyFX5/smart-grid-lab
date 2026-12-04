from pandas import (
    Series,
    Timedelta,
)

from smart_grid_lab.core.forecasting import LoadForecastModel, ForecastRequest
from .openstef_adapter import OpenSTEFAdapter


class OpenSTEFGBLinearLoadForecastAdapter(LoadForecastModel):
    """Adapter for Load forecasting."""

    def __init__(self) -> None:

        self.model_id = "load_gblinear"
        self.target_column_name = "load"
        self.openstef_adapter = OpenSTEFAdapter(
            model_id=self.model_id,
            target_column_name=self.target_column_name,
            sample_interval=Timedelta(15, "min"),
        )

    def forecast_load_kW(self, forecast_request: ForecastRequest) -> Series:
        history = forecast_request.history
        at = forecast_request.t_from
        horizon = (
            forecast_request.horizon_steps * forecast_request.step_minutes
        )
        f_load = self.openstef_adapter.forecast(history, at, horizon, q=0.5)
        print(f"{len(f_load)=}")
        return f_load
