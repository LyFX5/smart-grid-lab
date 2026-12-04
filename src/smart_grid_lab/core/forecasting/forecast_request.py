from dataclasses import dataclass
from pandas import Timestamp, Series


@dataclass
class ForecastRequest:
    start: Timestamp
    horizon_steps: int
    step_minutes: int
    history: Series | None  # observations_available_at_t
