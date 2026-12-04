from dataclasses import dataclass
from pandas import Timedelta


@dataclass
class ForecastingConfig:
    step_minutes: int = 15
    history_steps: int = 7 * 24 * 4
    horizon_steps: int = 24 * 4

    @property
    def step_timedelta(self):
        return Timedelta(self.step_minutes, "min")

    @property
    def history_timedelta(self):
        return self.history_steps * self.step_timedelta

    @property
    def horizon_timedelta(self):
        return self.horizon_steps * self.step_timedelta
