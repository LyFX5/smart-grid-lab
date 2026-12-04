#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Created on Mon Nov  9 12:35:09 2026

@author: eduard
"""

from typing import Dict

from numpy import ndarray

import pandas as pd

import cvxpy as cp

from .forecasts_informed import ForecastsInformed


class MPC(ForecastsInformed):

    def __init__(self, battery_config, forecasting_config):
        self.forecasting_config = forecasting_config
        self.battery_config = battery_config
        self.battery_power = 0

    def action(self) -> Dict[str, float]:
        return {
            "battery": self.battery_power,
        }

    def step(
        self,
        microgrid_state: Dict[str, float],
        forecasts: Dict[str, pd.Series],
    ):
        # get current actual values
        timestamp = microgrid_state["timestamp"]
        pv_power = microgrid_state["pv_power"]
        load_power = microgrid_state["load_power"]
        soc_current = microgrid_state["battery_soc"]

        import_price_at_timestamp = microgrid_state["import_price_ct_per_kwh"]
        export_price_at_timestamp = microgrid_state["export_price_ct_per_kwh"]

        # get future forecasts
        pv_forecast = forecasts["pv_forecast"]
        load_forecast = forecasts["load_forecast"]

        grid_import_price_forecast = forecasts["grid_import_price"]
        grid_export_price_forecast = forecasts["grid_export_price"]

        # combine profiles
        pv_profile = pd.concat(
            [pd.Series([pv_power], index=[timestamp]), pv_forecast]
        ).sort_index()

        load_profile = pd.concat(
            [pd.Series([load_power], index=[timestamp]), load_forecast]
        ).sort_index()

        grid_import_price_profile = pd.concat(
            [
                pd.Series([import_price_at_timestamp], index=[timestamp]),
                grid_import_price_forecast,
            ]
        ).sort_index()

        grid_export_price_profile = pd.concat(
            [
                pd.Series([export_price_at_timestamp], index=[timestamp]),
                grid_export_price_forecast,
            ]
        ).sort_index()

        H = self.forecasting_config.horizon_steps
        dt = self.forecasting_config.step_timedelta.total_seconds() / 3600

        assert (
            H == 96
            and len(pv_profile) == 96
            and len(load_profile) == 96
            and len(grid_import_price_profile) == 96
            and len(grid_export_price_profile) == 96
        ), (
            f"{H=} "
            + f"{len(pv_profile)=} "
            + f"{len(load_profile)=} "
            + f"{len(grid_import_price_profile)=} "
            + f"{len(grid_export_price_profile)=} "
            + f"{pv_profile.index[0]=} "
            + f"{load_profile.index[0]=} "
            + f"{grid_import_price_profile.index[0]=} "
            + f"{grid_export_price_profile.index[0]=} "
            + f"{pv_profile.index[-1]=} "
            + f"{load_profile.index[-1]=} "
            + f"{grid_import_price_profile.index[-1]=} "
            + f"{grid_export_price_profile.index[-1]=} "
        )

        self.battery_power = self.optimize(
            H,
            dt,
            soc_current,
            self.battery_config.max_charge_efficiency,
            self.battery_config.max_discharge_efficiency,
            self.battery_config.capacity_kwh,
            self.battery_config.soc_min,
            self.battery_config.soc_max,
            self.battery_config.max_charge_kw,
            self.battery_config.max_discharge_kw,
            pv_profile.to_numpy(),
            load_profile.to_numpy(),
            grid_import_price_profile.to_numpy(),
            grid_export_price_profile.to_numpy(),
        )

    def optimize(
        self,
        H: int,
        dt: float,
        soc_current: float,
        eta_ch: float,
        eta_dis: float,
        E_bat: float,
        soc_min: float,
        soc_max: float,
        p_ch_max: float,
        p_dis_max: float,
        pv_profile: ndarray,
        load_profile: ndarray,
        grid_import_price_profile: ndarray,
        grid_export_price_profile: ndarray,
    ):
        """
        print(f"{H=}")
        print(f"{len(pv_forecast)=}")
        print(f"{len(load_forecast)=}")
        print(f"{len(grid_import_price_forecasts)=}")
        print(f"{len(grid_export_price_forecasts)=}")
        """

        p_ch = cp.Variable(H, nonneg=True)
        p_dis = cp.Variable(H, nonneg=True)
        soc = cp.Variable(H + 1)
        p_grid_import = cp.Variable(H, nonneg=True)
        p_grid_export = cp.Variable(H, nonneg=True)

        constraints = [
            soc[0] == soc_current,
            soc[1:]
            == (
                soc[:-1]
                + eta_ch * p_ch * dt / E_bat
                - eta_dis * p_dis * dt / E_bat
            ),
            soc >= soc_min,
            soc <= soc_max,
            p_ch >= 0,
            p_ch <= p_ch_max,
            p_dis >= 0,
            p_dis <= p_dis_max,
            p_grid_import - p_grid_export + pv_profile + p_dis - p_ch
            == load_profile,
        ]

        import_cost = cp.sum(
            cp.multiply(grid_import_price_profile, p_grid_import * dt)
        )
        export_cost = cp.sum(
            cp.multiply(grid_export_price_profile, p_grid_export * dt)
        )
        cost = import_cost - export_cost

        problem = cp.Problem(cp.Minimize(cost), constraints)

        problem.solve(solver=cp.OSQP)

        return p_ch.value[0] - p_dis.value[0]

    def __str__(self):
        return "MPC"
