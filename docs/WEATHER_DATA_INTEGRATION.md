# Historical weather ingestion for cold-chain simulation

## What this adds

The `weather_driven_simulation.py` module fetches hourly `temperature_2m` from the Open-Meteo Historical Weather API, stores a content-hashed provenance snapshot, and passes the observed/reanalysis ambient-temperature series into the existing thermal simulator at a one-hour time step.

## API and data

- Endpoint: `https://archive-api.open-meteo.com/v1/archive`
- Variables: hourly `temperature_2m` (°C), timestamps, API model/location/time metadata.
- Coverage: historical reanalysis products; the API documentation describes data from 1940 onward depending on model/product.
- Authentication: no key for the free non-commercial endpoint; commercial use and higher-volume service require the appropriate Open-Meteo plan/permission.
- Data license: CC BY 4.0; attribute Open-Meteo and indicate modifications.
- Documentation: https://open-meteo.com/en/docs/historical-weather-api
- Terms/pricing: https://open-meteo.com/en/pricing
- Data source notes: https://github.com/open-meteo/open-meteo

## Run

```bash
python weather_driven_simulation.py --latitude 13.0827 --longitude 80.2707 --start-date 2025-01-01 --end-date 2025-01-02
python -m unittest discover -s tests -v
```

## Research and engineering boundary

This is a real external environmental-data input, not a real refrigerated-container telemetry integration. Open-Meteo provides gridded reanalysis/estimated weather, not the temperature inside a particular cargo unit. The existing first-order thermal model remains illustrative and uncalibrated. Do not report the simulation as observed cargo excursion, validated cold-chain performance, food/pharma compliance, or a field digital twin. A physically defensible study still needs instrumented container/cargo temperature traces, sensor calibration, packaging/load configuration, thermal parameters, and independent validation.

The free endpoint is for non-commercial use; a commercial EXIM product must obtain the appropriate commercial service or self-host/otherwise secure lawful data access before production use.
