from pandas import (
    Series,
    Timedelta,
    concat,
)

from smart_grid_lab.core.forecasting import (
    LoadForecastModel,
    ForecastRequest,
    ForecastResult,
)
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
        at = forecast_request.start
        horizon = forecast_request.horizon_timedelta

        f_load = self.openstef_adapter.forecast(history, at, horizon, q=0.5)

        f_len_dif = forecast_request.horizon_steps - len(f_load)

        if f_len_dif != 0:  # TODO handle fallback and debug, not hardcode

            print("Forecast length mismatch.")
            print(f"Requested length = {forecast_request.horizon_steps}")
            print(f"Returned length = {len(f_load)}")
            print(f"{f_load=}")
            print()

            for _ in range(f_len_dif):
                f_load = concat(
                    [
                        f_load,
                        Series(
                            [-1],
                            index=[
                                f_load.index[-1]
                                + forecast_request.step_timedelta
                            ],
                        ),
                    ]
                ).sort_index()

        result = ForecastResult(f_load, self.mdoel_id, "success")

        return result
