from __future__ import annotations

from dataclasses import dataclass
from math import isfinite

from cold_chain_digital_twin import ColdChainState, step


@dataclass(frozen=True)
class ControlledResult:
    states: tuple[ColdChainState, ...]
    cooling_history: tuple[float, ...]
    cooling_energy_proxy: float
    excursion_hours: float


def thermostat_cooling(
    temperature_c: float,
    *,
    target_c: float,
    max_cooling_c_per_hour: float,
    deadband_c: float = 0.5,
) -> float:
    for name, value in (("temperature_c", temperature_c), ("target_c", target_c),
                        ("max_cooling_c_per_hour", max_cooling_c_per_hour), ("deadband_c", deadband_c)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
            raise ValueError(f"{name} must be finite")
    if max_cooling_c_per_hour < 0 or deadband_c < 0:
        raise ValueError("cooling rate and deadband must be non-negative")
    return max_cooling_c_per_hour if temperature_c > target_c + deadband_c else 0.0


def simulate_controlled(
    initial_c: float,
    ambient_profile: list[float],
    *,
    target_c: float,
    max_allowed_c: float,
    max_cooling_c_per_hour: float,
    dt_hours: float = 0.25,
) -> ControlledResult:
    for name, value in (("initial_c", initial_c), ("target_c", target_c),
                        ("max_allowed_c", max_allowed_c), ("max_cooling_c_per_hour", max_cooling_c_per_hour),
                        ("dt_hours", dt_hours)):
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value):
            raise ValueError(f"{name} must be finite")
    if dt_hours <= 0 or max_cooling_c_per_hour < 0:
        raise ValueError("dt_hours must be positive and cooling rate non-negative")
    if any(isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) for value in ambient_profile):
        raise ValueError("ambient_profile values must be finite numbers")
    state = ColdChainState(initial_c)
    states = [state]
    cooling_history: list[float] = []
    energy = 0.0
    excursion = 0.0

    for ambient in ambient_profile:
        cooling = thermostat_cooling(
            state.temperature_c,
            target_c=target_c,
            max_cooling_c_per_hour=max_cooling_c_per_hour,
        )
        state = step(
            state,
            ambient_c=ambient,
            cooling_c_per_hour=cooling,
            dt_hours=dt_hours,
        )
        cooling_history.append(cooling)
        states.append(state)
        energy += cooling * dt_hours
        if state.temperature_c > max_allowed_c:
            excursion += dt_hours

    return ControlledResult(
        states=tuple(states),
        cooling_history=tuple(cooling_history),
        cooling_energy_proxy=energy,
        excursion_hours=excursion,
    )
