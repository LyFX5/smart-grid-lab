from __future__ import annotations

from abc import ABC, abstractmethod

import pandas as pd

from .forecast_request import ForecastRequest


class LoadForecastModel(ABC):

    @abstractmethod
    def forecast_load_kW(self, request: ForecastRequest) -> pd.Series: ...
