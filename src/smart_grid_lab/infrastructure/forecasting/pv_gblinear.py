from pandas import (
    Series,
    Timedelta,
    concat,
)

from smart_grid_lab.core.forecasting import (
    PVForecastModel,
    ForecastRequest,
    ForecastResult,
)
from .openstef_adapter import OpenSTEFAdapter


class OpenSTEFGBLinearPVForecastAdapter(PVForecastModel):
    """Adapter for PV forecasting."""

    def __init__(self) -> None:

        self.model_id = "pv_gblinear"
        self.target_column_name = "pv"
        self.openstef_adapter = OpenSTEFAdapter(
            model_id=self.model_id,
            target_column_name=self.target_column_name,
            sample_interval=Timedelta(15, "min"),
        )

    def forecast_kW(self, forecast_request: ForecastRequest) -> ForecastResult:

        history = forecast_request.history
        at = forecast_request.start
        horizon = forecast_request.horizon_timedelta

        f_pv = self.openstef_adapter.forecast(history, at, horizon, q=0.5)

        f_len_dif = forecast_request.horizon_steps - len(f_pv)

        if f_len_dif != 0:  # TODO handle fallback and debug, not hardcode

            print("Forecast length mismatch.")
            print(f"Requested length = {forecast_request.horizon_steps}")
            print(f"Returned length = {len(f_pv)}")
            print(f"{f_pv=}")
            print()

            for _ in range(f_len_dif):
                f_pv = concat(
                    [
                        f_pv,
                        Series(
                            [-1],
                            index=[
                                f_pv.index[-1]
                                + forecast_request.step_timedelta
                            ],
                        ),
                    ]
                ).sort_index()

        result = ForecastResult(f_pv, self.mdoel_id, "success")

        return result
