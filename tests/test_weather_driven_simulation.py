import json
import unittest

from weather_driven_simulation import fetch_hourly_temperature, run_weather_driven_simulation


class FakeResponse:
    def __init__(self, payload):
        self.payload = json.dumps(payload).encode()

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self):
        return self.payload


class WeatherDrivenSimulationTests(unittest.TestCase):
    def test_fetches_and_hashes_hourly_weather(self):
        payload = {
            "latitude": 13.0,
            "longitude": 80.0,
            "timezone": "GMT",
            "hourly_units": {"temperature_2m": "°C"},
            "hourly": {"time": ["2025-01-01T00:00", "2025-01-01T01:00"], "temperature_2m": [29.0, 28.5]},
        }
        def opener(request, timeout):
            self.assertIn("archive-api.open-meteo.com", request.full_url)
            self.assertIn("hourly=temperature_2m", request.full_url)
            return FakeResponse(payload)
        result = fetch_hourly_temperature(latitude=13, longitude=80, start_date="2025-01-01", end_date="2025-01-01", opener=opener)
        self.assertEqual(result["hourly"]["temperature_2m_c"], [29.0, 28.5])
        self.assertEqual(len(result["sha256"]), 64)

    def test_weather_series_runs_through_existing_model(self):
        weather = {
            "sha256": "a" * 64,
            "source": "Open-Meteo Historical Weather API",
            "hourly": {"temperature_2m_c": [30.0, 31.0, 29.0]},
        }
        result = run_weather_driven_simulation(weather, initial_c=4.0, cooling_c_per_hour=3.0, max_allowed_c=8.0)
        self.assertEqual(result["time_step_hours"], 1.0)
        self.assertEqual(len(result["simulation"]["states"]), 4)
        self.assertIn("not measured cargo temperature", result["interpretation"])

    def test_rejects_invalid_coordinates_dates_and_missing_values(self):
        with self.assertRaisesRegex(ValueError, "latitude"):
            fetch_hourly_temperature(latitude=91, longitude=0, start_date="2025-01-01", end_date="2025-01-01")
        with self.assertRaisesRegex(ValueError, "on or after"):
            fetch_hourly_temperature(latitude=0, longitude=0, start_date="2025-02-01", end_date="2025-01-01")
        payload = {"hourly": {"time": ["2025-01-01T00:00"], "temperature_2m": [None]}}
        with self.assertRaisesRegex(ValueError, "missing"):
            fetch_hourly_temperature(latitude=0, longitude=0, start_date="2025-01-01", end_date="2025-01-01", opener=lambda *a, **k: FakeResponse(payload))

    def test_rejects_unaligned_time_and_value_arrays(self):
        payload = {"hourly": {"time": ["2025-01-01T00:00", "2025-01-01T01:00"], "temperature_2m": [25.0]}}
        with self.assertRaisesRegex(ValueError, "aligned"):
            fetch_hourly_temperature(latitude=0, longitude=0, start_date="2025-01-01", end_date="2025-01-01", opener=lambda *a, **k: FakeResponse(payload))


if __name__ == "__main__":
    unittest.main()
