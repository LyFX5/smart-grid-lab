from typing import Any, Dict

from pandas import Series, DataFrame, concat

from .time import Time

from .components import Component

from .forecasting import (
    PVForecastModel,
    LoadForecastModel,
    ForecastRequest,
    ForecastingConfig,
)


class Microgrid:
    """
    Coordinates component stepping for one microgrid timestep.

    Known components are stepped in a fixed order so power devices and the
    hydrogen balance stay consistent. ``hydrogen_tank`` is fed from
    ``electrolyser`` production over the step (not via the action dict).
    """

    _ORDER_FIRST = ("pv", "load", "battery", "electrolyser")

    def __init__(
        self,
        time: Time,
        components: Dict[str, Component],
    ):
        self.time = time
        self.timestamp = time.start
        self.step_timedelta = time.step
        self.components = components
        self.remaining_power = 0

    def set_forecasting_models(
        self,
        forecasting_config: ForecastingConfig,
        perfect_foresight: bool | None = None,
        pv_model: PVForecastModel | None = None,
        load_model: LoadForecastModel | None = None,
    ):
        self.forecasting_config = forecasting_config

        assert perfect_foresight or (
            isinstance(pv_model, PVForecastModel)
            and isinstance(load_model, LoadForecastModel)
        ), "Set forecasting models or use perfect forecast."
        self.perfect_foresight = perfect_foresight

        self.pv_model = pv_model
        self.load_model = load_model

    def set_tarif_model(self, tarif_model: DataFrame):
        self.tarif_model = tarif_model

    def state(self) -> Dict[str, Any]:
        state: Dict[str, Any] = {"timestamp": self.timestamp}
        for name, component in self.components.items():
            comp_state = component.state()
            for param_name, param in comp_state.items():
                key = f"{name}_{param_name}"
                """
                if not isinstance(param, float):
                    print(param)
                    raise TypeError("point type must be float")
                """
                state[key] = float(param)
        state["remaining_power"] = self.remaining_power
        if getattr(self, "tarif_model", None) is not None:
            state["import_price_ct_per_kwh"] = self.tarif_model[
                "import_price_ct_per_kwh"
            ][self.timestamp]
            state["export_price_ct_per_kwh"] = self.tarif_model[
                "export_price_ct_per_kwh"
            ][self.timestamp]
        return state

    def history(self) -> Dict[str, Series]:
        start = (
            self.timestamp
            - self.forecasting_config.history_timedelta
            + self.step_timedelta
        )
        end = self.timestamp
        pv_history = self.components["pv"].profile[start:end]
        load_history = self.components["load"].profile[start:end]
        return {"pv": pv_history, "load": load_history}

    def forecast(self) -> Dict[str, Series]:

        start = self.timestamp + self.step_timedelta
        end = (
            self.timestamp
            + self.forecasting_config.horizon_timedelta
            - self.step_timedelta
        )

        if self.perfect_foresight:
            pv_forecast = self.components["pv"].profile[start:end]
            load_forecast = self.components["load"].profile[start:end]

            if len(pv_forecast) != (
                self.forecasting_config.horizon_steps - 1
            ) or len(load_forecast) != (
                self.forecasting_config.horizon_steps - 1
            ):

                print(f"{pv_forecast=}")
                print(f"{load_forecast=}")
                print(f"{start=}")
                print(f"{end=}")

                pv_forecast = concat(
                    [pv_forecast, Series([-1], index=[end])]
                ).sort_index()

                load_forecast = concat(
                    [load_forecast, Series([-1], index=[end])]
                ).sort_index()

        else:
            history = self.history()

            pv_forecast_request = ForecastRequest(
                start,
                self.forecasting_config.horizon_steps - 1,
                self.forecasting_config.step_minutes,
                history["pv"],
            )
            load_forecast_request = ForecastRequest(
                start,
                self.forecasting_config.horizon_steps - 1,
                self.forecasting_config.step_minutes,
                history["load"],
            )

            pv_forecast = self.pv_model.forecast_pv_kW(pv_forecast_request)
            load_forecast = self.load_model.forecast_load_kW(
                load_forecast_request
            )

        return {
            "pv": pv_forecast,
            "load": load_forecast,
        }

    def prices(self) -> Dict[str, Series]:

        start = self.timestamp + self.step_timedelta
        end = (
            self.timestamp
            + self.forecasting_config.horizon_timedelta
            - self.step_timedelta
        )

        grid_import_price = self.tarif_model["import_price_ct_per_kwh"][
            start:end
        ]
        grid_export_price = self.tarif_model["export_price_ct_per_kwh"][
            start:end
        ]

        return {
            "import": grid_import_price,
            "export": grid_export_price,
        }

    def _power_balance(self):
        p_pv = self.components["pv"].state()["power"]
        p_load = self.components["load"].state()["power"]
        p_battery = (
            self.components["battery"].state()["discharge_power"]
            - self.components["battery"].state()["charge_power"]
        )
        """
        p_pv = self.state()["pv_power"]
        p_load = self.state()["load_power"]
        p_battery = (
            self.state()["battery_discharge_power"]
            - self.state()["battery_charge_power"]
        )
        """
        return p_pv + p_battery - p_load

    def step(self, action: Dict[str, float]) -> None:

        dt = self.step_timedelta
        components = self.components

        self.remaining_power = self._power_balance()

        if "grid" in components:
            grid = self.components["grid"]
            grid.step(self.remaining_power)

        p_grid = (
            self.components["grid"].state()["export_power"]
            - self.components["grid"].state()["import_power"]
        )

        self.remaining_power -= p_grid

        for name in self._ORDER_FIRST:
            if name not in components:
                continue
            c = components[name]
            if name in ("pv", "load"):
                c.step(dt)
            elif name == "battery":
                c.step(float(action.get("battery", 0.0)), dt)
            elif name == "electrolyser":
                c.step(float(action.get("electrolyser", 0.0)), dt)

        if (
            "hydrogen_tank" in components and "electrolyser" in components
        ):  # TODO maintaine multi electrolysers (electrolyser_ ...)
            ely = components["electrolyser"]
            tank = components["hydrogen_tank"]
            dt_h = dt.total_seconds() / 3600.0
            mass_kg = ely.hydrogen_production() * dt_h
            tank.step(mass_kg, dt)

        """
        handled = set(self._ORDER_FIRST) | {"hydrogen_tank"}
        for name, component in components.items():
            if name in handled:
                continue
            if not hasattr(component, "step"):
                continue
            if name in action:
                component.step(action[name], dt)
            else:
                component.step(dt)
        """

        self.timestamp += dt
