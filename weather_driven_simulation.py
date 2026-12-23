"""Fetch historical ambient temperatures and run the cold-chain simulator.

Weather reanalysis is an environmental input, not a measured cargo/container
temperature trace. The thermal model still requires physical calibration.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import time
from dataclasses import asdict
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from cold_chain_digital_twin import simulate


ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"


def _valid_coordinate(value: float, minimum: float, maximum: float, name: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not minimum <= value <= maximum:
        raise ValueError(f"{name} must be between {minimum} and {maximum}")
    return float(value)


def fetch_hourly_temperature(
    *,
    latitude: float,
    longitude: float,
    start_date: str,
    end_date: str,
    opener: Callable[..., Any] = urlopen,
    sleeper: Callable[[float], None] = time.sleep,
    timeout: float = 30.0,
    retries: int = 3,
) -> dict[str, Any]:
    latitude = _valid_coordinate(latitude, -90, 90, "latitude")
    longitude = _valid_coordinate(longitude, -180, 180, "longitude")
    try:
        start = date.fromisoformat(start_date)
        end = date.fromisoformat(end_date)
    except ValueError as exc:
        raise ValueError("dates must use YYYY-MM-DD") from exc
    if end < start:
        raise ValueError("end_date must be on or after start_date")
    if (end - start).days > 365:
        raise ValueError("limit each request to at most 366 calendar days")
    if timeout <= 0 or retries < 0:
        raise ValueError("timeout must be positive and retries non-negative")

    params = urlencode({
        "latitude": latitude,
        "longitude": longitude,
        "start_date": start.isoformat(),
        "end_date": end.isoformat(),
        "hourly": "temperature_2m",
        "timezone": "UTC",
    })
    url = f"{ARCHIVE_URL}?{params}"
    request = Request(url, headers={"Accept": "application/json", "User-Agent": "cold-chain-digital-twin/0.2"})
    payload = None
    for attempt in range(retries + 1):
        try:
            with opener(request, timeout=timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
            break
        except HTTPError as exc:
            retryable = exc.code == 429 or 500 <= exc.code < 600
            if not retryable or attempt >= retries:
                raise
            retry_after = exc.headers.get("Retry-After") if exc.headers else None
            delay = float(retry_after) if retry_after and retry_after.isdigit() else min(2 ** attempt, 8)
            sleeper(delay)
        except (URLError, TimeoutError, json.JSONDecodeError):
            if attempt >= retries:
                raise
            sleeper(min(2 ** attempt, 8))

    hourly = payload.get("hourly") if isinstance(payload, dict) else None
    times = hourly.get("time") if isinstance(hourly, dict) else None
    temperatures = hourly.get("temperature_2m") if isinstance(hourly, dict) else None
    if not isinstance(times, list) or not isinstance(temperatures, list) or len(times) != len(temperatures) or not times:
        raise ValueError("Open-Meteo response must contain aligned non-empty hourly time and temperature_2m arrays")
    if any(not isinstance(t, str) for t in times):
        raise ValueError("Open-Meteo timestamps must be strings")
    if any(v is None or isinstance(v, bool) or not isinstance(v, (int, float)) for v in temperatures):
        raise ValueError("Open-Meteo temperature series contains missing or non-numeric values")
    if any(temperatures[i] < -90 or temperatures[i] > 65 for i in range(len(temperatures))):
        raise ValueError("Open-Meteo temperature outside plausible validation bounds")
    canonical = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return {
        "source": "Open-Meteo Historical Weather API",
        "source_url": url,
        "retrieved_at_utc": datetime.now(timezone.utc).isoformat(),
        "sha256": hashlib.sha256(canonical).hexdigest(),
        "latitude": latitude,
        "longitude": longitude,
        "timezone": payload.get("timezone", "UTC"),
        "hourly": {"time": times, "temperature_2m_c": [float(v) for v in temperatures]},
        "units": payload.get("hourly_units", {}),
        "model_metadata": {k: v for k, v in payload.items() if k not in {"hourly"}},
        "license": "CC BY 4.0; attribute Open-Meteo and indicate modifications",
    }


def run_weather_driven_simulation(
    weather: dict[str, Any],
    *,
    initial_c: float,
    cooling_c_per_hour: float,
    max_allowed_c: float,
) -> dict[str, Any]:
    temperatures = weather["hourly"]["temperature_2m_c"]
    result = simulate(
        initial_c,
        temperatures,
        cooling_c_per_hour=cooling_c_per_hour,
        max_allowed_c=max_allowed_c,
        dt_hours=1.0,
    )
    return {
        "weather_snapshot_sha256": weather["sha256"],
        "ambient_source": weather["source"],
        "time_step_hours": 1.0,
        "simulation": {
            "max_temperature_c": result.max_temperature_c,
            "excursion_hours": result.excursion_hours,
            "states": [asdict(state) for state in result.states],
        },
        "interpretation": "Ambient weather input only; not measured cargo temperature or a physically calibrated container model.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--latitude", type=float, required=True)
    parser.add_argument("--longitude", type=float, required=True)
    parser.add_argument("--start-date", required=True)
    parser.add_argument("--end-date", required=True)
    parser.add_argument("--initial-c", type=float, default=4.0)
    parser.add_argument("--cooling-c-per-hour", type=float, default=3.0)
    parser.add_argument("--max-allowed-c", type=float, default=8.0)
    parser.add_argument("--output", default="data/weather_driven_simulation.json")
    args = parser.parse_args()
    weather = fetch_hourly_temperature(
        latitude=args.latitude,
        longitude=args.longitude,
        start_date=args.start_date,
        end_date=args.end_date,
    )
    report = run_weather_driven_simulation(
        weather,
        initial_c=args.initial_c,
        cooling_c_per_hour=args.cooling_c_per_hour,
        max_allowed_c=args.max_allowed_c,
    )
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps({"weather": weather, "report": report}, indent=2) + "\n", encoding="utf-8")
    print(f"Saved {len(weather['hourly']['time'])} hourly weather observations to {output}")
    print(json.dumps(report["simulation"], indent=2))


if __name__ == "__main__":
    main()
