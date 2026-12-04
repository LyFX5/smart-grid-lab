from typing import Dict
import pandas as pd
from .component import Component


class PowerProfile(Component):

    def __init__(self, power_profile: pd.Series, init_timestamp: pd.Timestamp):
        self.profile = power_profile
        self.init_timestamp = init_timestamp
        self.timestamp = self.init_timestamp

    def power(self) -> float:
        return self.profile[self.timestamp]

    def state(self) -> Dict[str, float]:
        return {"power": self.power()}

    def step(self, step_timedelta: pd.Timedelta):
        self.timestamp += step_timedelta

    '''
    def history(
        self,
        # period: pd.Timedelta,
        end: pd.Timestamp,
        length: int,
    ):
        # return self.profile[self.timestamp - period : self.timestamp]
        """
        return self.profile[
            (self.profile.index > self.timestamp - period)
            & (self.profile.index <= self.timestamp)
        ]
        """
        end_i = self.profile.index.searchsorted(end, side="left")
        return self.profile.iloc[end_i - length : end_i]

    def future(
        self,
        # period: pd.Timedelta,
        start: pd.Timestamp,
        length: int,
    ) -> pd.Series:
        # return self.profile[self.timestamp : self.timestamp + period]
        """
        return self.profile[
            (self.profile.index > self.timestamp)
            & (self.profile.index < self.timestamp + period)
        ]
        """
        start_i = self.profile.index.searchsorted(start, side="left")
        return self.profile.iloc[start_i : start_i + length]
    '''
