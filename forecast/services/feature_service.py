import math

from django.db.models import QuerySet
import numpy as np
import pandas as pd

from forecast.models import Observation
from .exceptions import FeaturePipelineError, InsufficientHistoryError

SEQUENCE_LENGTH = 6
LAG_COUNT = 3


def latest_valid_observations(queryset: QuerySet[Observation]) -> list[Observation]:
    """Return six unique, complete observations in chronological order."""
    rows = list(queryset.order_by("-timestamp")[: SEQUENCE_LENGTH + LAG_COUNT])
    if len(rows) < SEQUENCE_LENGTH:
        raise InsufficientHistoryError(
            "Insufficient historical observations. AeroCast needs nine valid readings to build six model steps with three real lag readings."
        )
    rows.reverse()
    if len({row.timestamp for row in rows}) != len(rows):
        raise InsufficientHistoryError("Historical observations contain duplicate timestamps.")
    required = ("temperature", "humidity", "wind_speed", "o3", "no2")
    if any(not all(math.isfinite(getattr(row, field)) for field in required) for row in rows):
        raise InsufficientHistoryError("Historical observations contain incomplete readings.")
    if len(rows) < SEQUENCE_LENGTH + LAG_COUNT:
        raise InsufficientHistoryError(
            "AeroCast needs nine valid readings to build six model steps with three real lag readings."
        )
    return rows


def build_feature_frame(rows: list[Observation], expected_features: tuple[str, ...]) -> pd.DataFrame:
    """Create real chronological features, failing on unavailable training inputs."""
    if "w_forecast" in expected_features:
        raise FeaturePipelineError(
            "Live forecasting is disabled: the saved model requires vertical wind (w_forecast), "
            "which OpenWeather does not provide. Retrain with production-available features."
        )
    records: list[dict[str, float]] = []
    o3_values = [row.o3 for row in rows]
    no2_values = [row.no2 for row in rows]
    for index, row in enumerate(rows):
        if index < LAG_COUNT:
            continue
        timestamp = row.timestamp
        direction = row.wind_direction
        if direction is None:
            raise FeaturePipelineError("Wind direction is required by the deployed feature pipeline.")
        radians = math.radians(direction)
        u_wind = -row.wind_speed * math.sin(radians)
        v_wind = -row.wind_speed * math.cos(radians)
        o3_lags = o3_values[index - 3:index][::-1]
        no2_lags = no2_values[index - 3:index][::-1]
        record = {
            "hour": timestamp.hour, "month": timestamp.month, "day": timestamp.day,
            "T_forecast": row.temperature + 273.15, "q_forecast": row.humidity,
            "u_forecast": u_wind, "v_forecast": v_wind,
            "O3_target_lag1": o3_lags[0], "O3_target_lag2": o3_lags[1], "O3_target_lag3": o3_lags[2],
            "NO2_target_lag1": no2_lags[0], "NO2_target_lag2": no2_lags[1], "NO2_target_lag3": no2_lags[2],
            "O3_target_roll_mean3": float(np.mean(o3_lags)), "O3_target_roll_std3": float(np.std(o3_lags)),
            "NO2_target_roll_mean3": float(np.mean(no2_lags)), "NO2_target_roll_std3": float(np.std(no2_lags)),
            "hour_sin": math.sin(2 * math.pi * timestamp.hour / 24), "hour_cos": math.cos(2 * math.pi * timestamp.hour / 24),
            "month_sin": math.sin(2 * math.pi * timestamp.month / 12), "month_cos": math.cos(2 * math.pi * timestamp.month / 12),
            "is_weekend": int(timestamp.weekday() >= 5),
            "temp_humidity_ratio": (row.temperature + 273.15) / (row.humidity + 1e-5),
            "wind_speed": row.wind_speed, "wind_direction": direction,
            "O3_NO2_ratio": row.o3 / (row.no2 + 1e-5), "O3_NO2_diff": row.o3 - row.no2,
        }
        records.append(record)
    missing = set(expected_features) - set(records[-1])
    unexpected = set(records[-1]) - set(expected_features)
    if missing or unexpected:
        raise FeaturePipelineError(f"Feature pipeline mismatch; missing={sorted(missing)}, unexpected={sorted(unexpected)}")
    return pd.DataFrame(records, columns=expected_features)
