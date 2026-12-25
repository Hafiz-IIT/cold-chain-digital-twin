# Evaluation

## Question
How can a transparent first-order thermal simulator quantify temperature excursions and cooling-control trade-offs under varying ambient profiles?

## Metrics
- Maximum temperature
- Excursion duration, linearly interpolated within each discrete step
- Cooling-energy proxy (not measured electrical energy)
- Temperature trajectory
- Sensitivity to ambient regime and timestep

## Model assumptions and limitations
- The state update is an explicit-Euler approximation of a first-order lumped thermal model.
- The thermal-rate and cooling parameters are user-supplied; they are not calibrated against a physical shipment or logger dataset.
- Linear interpolation estimates threshold-crossing time within each timestep; accuracy still depends on timestep size and the assumed linear trajectory.
- The cooling-energy value is a proxy, not a compressor power or battery-energy model.

## Falsification
- Cooling increases temperature under identical conditions.
- Excursion time is counted for an interval entirely below threshold.
- A threshold crossing is charged as a full timestep when only part of the step is above threshold.
- State time fails to advance consistently.


## Thermal parameter sensitivity

`run_thermal_sensitivity.py` evaluates a deterministic 27-condition grid over initial temperature, cooling rate and thermal response rate using a synthetic 48-step ambient profile. The simulation now exposes `thermal_rate` as a validated parameter and enforces the explicit-Euler monotonicity condition `thermal_rate * dt_hours <= 1`. CI executes and archives all condition-level maximum temperatures and threshold-excursion hours. The ambient profile and thermal parameters are illustrative, not measured or calibrated to a real container.


## Executed 27-condition sensitivity result

CI run `51773378456` completed all 27 combinations of initial temperature, cooling rate and thermal response rate. Under the synthetic 48-step ambient profile, 21/27 conditions exceeded the 8°C threshold; mean excursion was 8.5107 hours and maximum excursion was 11.8571 hours. These values are model outputs for the declared synthetic profile and uncalibrated parameters, not cold-chain compliance evidence for a real shipment.
