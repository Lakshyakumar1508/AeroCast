# AeroCast model deployment notes

The saved LSTM accepts `(batch, 6, 28)` and returns `(batch, 2)`. The two scaler
targets are `O3_target` and `NO2_target`, so this is a single-horizon O₃/NO₂
model, not a 24/48-hour multi-output model.

The artifacts do not record the target horizon, target-unit provenance,
training data version, model version, or official evaluation report. Their
target scaler range is consistent with concentration-like values but does not
prove units. OpenWeather pollution components are stored and displayed without
conversion in µg/m³, as documented by that API.

Live prediction remains intentionally disabled because:

- `AEROCAST_FORECAST_HORIZON_HOURS` is unknown;
- the scaler requires `w_forecast` (vertical wind), unavailable from the live API;
- training target unit equivalence has not been proven;
- the scaler was serialized by scikit-learn 1.6.1 while runtime requirements
  currently select 1.7.2.

Retrain using only production-available inputs, persist a versioned metadata
manifest (features, units, cadence, horizon, data sources and metrics), and
export all artifacts from a pinned environment. Do not enable the horizon
setting until these checks pass.

Schedule collection outside web requests, for example hourly:

```console
python manage.py collect_observations
```
