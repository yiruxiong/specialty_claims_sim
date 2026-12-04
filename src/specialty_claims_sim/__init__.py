"""Illustrative synthetic insurance data; not actual Markel characteristics."""

from .config import Line, Scenario
from .diagnostics import diagnostics, validate
from .engine import Simulation, simulate

__all__ = ["Line", "Scenario", "Simulation", "diagnostics", "simulate", "validate"]
