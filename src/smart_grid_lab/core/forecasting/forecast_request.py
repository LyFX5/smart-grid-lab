from dataclasses import dataclass
from pandas import Timestamp, Series, Timedelta


@dataclass
class ForecastRequest:
    start: Timestamp
    horizon_steps: int
    step_minutes: int
    history: Series | None  # observations_available_at_t

    @property
    def step_timedelta(self):
        return Timedelta(self.step_minutes, "min")

    @property
    def horizon_timedelta(self):
        return self.horizon_steps * self.step_timedelta
