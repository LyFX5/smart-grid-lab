from pandas import Series, Timestamp
from .power_profile import PowerProfile


class Load(PowerProfile):

    def __init__(self, power_profile: Series, init_timestamp: Timestamp):
        super().__init__(power_profile, init_timestamp)
