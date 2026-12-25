"""Run a deterministic cold-chain thermal parameter sensitivity grid."""
from __future__ import annotations

import json
import math
from pathlib import Path
from statistics import mean

from cold_chain_digital_twin import simulate


def run_sensitivity():
    ambient = [27.0 + 4.0 * math.sin(2 * math.pi * hour / 24) for hour in range(48)]
    initial_values = (3.0, 5.0, 7.0)
    cooling_values = (1.0, 2.0, 3.0)
    thermal_rates = (0.1, 0.2, 0.4)
    rows = []
    for initial in initial_values:
        for cooling in cooling_values:
            for rate in thermal_rates:
                result = simulate(
                    initial, ambient, cooling_c_per_hour=cooling,
                    max_allowed_c=8.0, dt_hours=0.25, thermal_rate=rate,
                )
                rows.append({
                    "initial_temperature_c": initial,
                    "cooling_c_per_hour": cooling,
                    "thermal_rate_per_hour": rate,
                    "max_temperature_c": result.max_temperature_c,
                    "excursion_hours": result.excursion_hours,
                    "duration_hours": len(ambient) * 0.25,
                })
    return {
        "protocol": {
            "ambient_profile": "synthetic 48-step sinusoidal profile; 27C mean, 4C amplitude",
            "initial_temperature_c": list(initial_values),
            "cooling_c_per_hour": list(cooling_values),
            "thermal_rate_per_hour": list(thermal_rates),
            "threshold_c": 8.0,
            "dt_hours": 0.25,
        },
        "summary": {
            "conditions": len(rows),
            "mean_excursion_hours": mean(row["excursion_hours"] for row in rows),
            "maximum_excursion_hours": max(row["excursion_hours"] for row in rows),
            "conditions_with_excursion": sum(row["excursion_hours"] > 0 for row in rows),
        },
        "conditions": rows,
        "limitations": [
            "synthetic ambient profile, not measured weather",
            "single-compartment lumped thermal model",
            "thermal_rate and cooling parameters are not calibrated to a physical container",
            "no door openings, solar load, product respiration or sensor uncertainty",
        ],
    }


if __name__ == "__main__":
    result = run_sensitivity()
    output = Path("results/thermal_parameter_sensitivity.json")
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    print(json.dumps(result["summary"], indent=2, sort_keys=True))
