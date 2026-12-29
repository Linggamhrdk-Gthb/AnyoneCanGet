"""
Textbook 0D FFSC cycle + 1D isentropic de Laval nozzle.
All pressures, temperatures, mixture, and pressure drops are *inputs*
(or derived from those inputs). This is not engine design, CAD, or hardware.
"""
from __future__ import annotations
import argparse
from dataclasses import dataclass
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
# ---------------------------------------------------------------------------
# Inputs (placeholders you can change — not a firing design)
# ---------------------------------------------------------------------------
GAMMA = 1.4
R_SPEC = 287.0  # J/(kg·K), placeholder gas constant for the nozzle gas
CP = GAMMA * R_SPEC / (GAMMA - 1.0)
RHO_FUEL = 422.0  # kg/m^3, textbook liquid methane density
RHO_OX = 1141.0  # kg/m^3, textbook liquid oxygen density
MDOT_FUEL = 80.0  # kg/s
MDOT_OX = 280.0  # kg/s
OX_TO_FUEL_PB = 0.08  # fraction of ox mass into the fuel-rich preburner
FUEL_TO_OX_PB = 0.04  # fraction of fuel mass into the ox-rich preburner
P_FUEL_TANK = 0.4e6  # Pa
T_FUEL_TANK = 111.0  # K
P_OX_TANK = 0.4e6
T_OX_TANK = 90.0
P_PUMP_FUEL = 35e6  # Pa, pump discharge (input)
P_PUMP_OX = 35e6
ETA_PUMP = 0.75
ETA_TURB = 0.80
T_FUEL_PB = 900.0  # K, user-set preburner temperature
T_OX_PB = 700.0
T_MCC = 3300.0  # K, user-set main-chamber temperature
P_MCC = 25e6  # Pa, user-set chamber pressure (nozzle stagnation)
DP_INJECTOR = 2.0e6  # Pa, lumped injector pressure drop
Q_COOLING = 2.0e6  # W, lumped regen heat pickup (energy only)
# Nozzle geometry for the 1D area ratio only
L_NOZZLE = 1.6  # m
X_THROAT = 0.35  # m
R_CHAMBER = 0.18  # m
R_THROAT = 0.08  # m
EXPANSION_RATIO = 40.0  # Ae / At
OUT_DIR = Path(__file__).resolve().parent
@dataclass
class Station:
    name: str
    fluid: str
    mdot: float
    p: float
    T: float
    notes: str = ""
def _pump_temperature_rise(dp: float, rho: float, eta: float, cp: float, t_in: float) -> float:
    """Incompressible pump: dissipation (1/eta - 1) * dp/rho raises enthalpy."""
    if rho <= 0 or eta <= 0:
        return t_in
    dt = ((1.0 / eta) - 1.0) * dp / (rho * cp)
    return t_in + max(dt, 0.0)
def _pump_power(mdot: float, dp: float, rho: float, eta: float) -> float:
    return mdot * dp / (rho * eta)
def _turbine_pressure_ratio(power: float, mdot: float, t_in: float, eta: float, gamma: float, cp: float) -> float:
    """Isentropic-efficiency turbine: power = mdot * cp * T * eta * (1 - pi**((g-1)/g))."""
    denom = mdot * cp * t_in * eta
    if denom <= 0 or power <= 0:
        return 1.0
    frac = 1.0 - power / denom
    frac = min(max(frac, 1e-6), 0.99)
    exponent = gamma / (gamma - 1.0)
    return frac ** (-exponent)
def run_cycle() -> list[Station]:
    stations: list[Station] = []
    m_ox_pb_fuel = MDOT_FUEL * FUEL_TO_OX_PB
    m_fuel_pb_fuel = MDOT_FUEL - m_ox_pb_fuel
    m_fuel_pb_ox = MDOT_OX * OX_TO_FUEL_PB
    m_ox_pb_ox = MDOT_OX - m_fuel_pb_ox
    stations.append(Station("FuelTank", "fuel", MDOT_FUEL, P_FUEL_TANK, T_FUEL_TANK, "boundary"))
    stations.append(Station("OxTank", "ox", MDOT_OX, P_OX_TANK, T_OX_TANK, "boundary"))
    t_fuel_pump = _pump_temperature_rise(
        P_PUMP_FUEL - P_FUEL_TANK, RHO_FUEL, ETA_PUMP, CP, T_FUEL_TANK
    )
    t_ox_pump = _pump_temperature_rise(
        P_PUMP_OX - P_OX_TANK, RHO_OX, ETA_PUMP, CP, T_OX_TANK
    )
    stations.append(
        Station("FuelPump", "fuel", MDOT_FUEL, P_PUMP_FUEL, t_fuel_pump, f"eta={ETA_PUMP}")
    )
    stations.append(
        Station("OxPump", "ox", MDOT_OX, P_PUMP_OX, t_ox_pump, f"eta={ETA_PUMP}")
    )
    m_fuel_pb = m_fuel_pb_fuel + m_fuel_pb_ox
    m_ox_pb = m_ox_pb_ox + m_ox_pb_fuel
    stations.append(
        Station(
            "FuelRichPreburner",
            "fuel-rich gas",
            m_fuel_pb,
            P_PUMP_FUEL,
            T_FUEL_PB,
            "T is a user input",
        )
    )
    stations.append(
        Station(
            "OxRichPreburner",
            "ox-rich gas",
            m_ox_pb,
            P_PUMP_OX,
            T_OX_PB,
            "T is a user input",
        )
    )
    p_fuel_pump = _pump_power(MDOT_FUEL, P_PUMP_FUEL - P_FUEL_TANK, RHO_FUEL, ETA_PUMP)
    p_ox_pump = _pump_power(MDOT_OX, P_PUMP_OX - P_OX_TANK, RHO_OX, ETA_PUMP)
    pr_fuel = _turbine_pressure_ratio(p_fuel_pump, m_fuel_pb, T_FUEL_PB, ETA_TURB, GAMMA, CP)
    pr_ox = _turbine_pressure_ratio(p_ox_pump, m_ox_pb, T_OX_PB, ETA_TURB, GAMMA, CP)
    p_fuel_turb = P_PUMP_FUEL / pr_fuel
    p_ox_turb = P_PUMP_OX / pr_ox
    # Turbine exit T from eta definition
    t_fuel_turb = T_FUEL_PB * (1.0 - ETA_TURB * (1.0 - pr_fuel ** ((1.0 - GAMMA) / GAMMA)))
    t_ox_turb = T_OX_PB * (1.0 - ETA_TURB * (1.0 - pr_ox ** ((1.0 - GAMMA) / GAMMA)))
    stations.append(
        Station(
            "FuelTurbine",
            "fuel-rich gas",
            m_fuel_pb,
            p_fuel_turb,
            t_fuel_turb,
            f"matches FuelPump power {p_fuel_pump/1e6:.2f} MW",
        )
    )
    stations.append(
        Station(
            "OxTurbine",
            "ox-rich gas",
            m_ox_pb,
            p_ox_turb,
            t_ox_turb,
            f"matches OxPump power {p_ox_pump/1e6:.2f} MW",
        )
    )
