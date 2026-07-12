from dataclasses import dataclass
from datetime import timedelta

from django.conf import settings
from django.utils import timezone
import numpy as np

from forecast.models import Observation
from .exceptions import ConfigurationError, ModelArtifactError
from .feature_service import build_feature_frame, latest_valid_observations
from .model_service import get_model_bundle


@dataclass(frozen=True)
class Forecast:
    o3: float
    no2: float
    generated_at: object
    target_at: object
    horizon: timedelta
    model_version: str


def predict(queryset) -> Forecast:
    """Run the single-output-horizon model only when its horizon is configured."""
    horizon_setting = settings.AEROCAST_FORECAST_HORIZON_HOURS
    if not horizon_setting:
        raise ConfigurationError(
            "Live forecasting is disabled because the saved model does not contain verified forecast-horizon metadata."
        )
    rows = latest_valid_observations(queryset)
    bundle = get_model_bundle()
    frame = build_feature_frame(rows, bundle.feature_names)
    if frame.shape != (6, 28):
        raise ModelArtifactError("The model input sequence has an invalid shape.")
    scaled = bundle.scaler_x.transform(frame).reshape(1, 6, 28)
    prediction = np.asarray(bundle.model.predict(scaled, verbose=0))
    if prediction.shape != (1, 2):
        raise ModelArtifactError("The model returned an unsupported output shape.")
    actual = bundle.scaler_y.inverse_transform(prediction)[0]
    generated_at = timezone.now()
    horizon = timedelta(hours=float(horizon_setting))
    return Forecast(float(actual[0]), float(actual[1]), generated_at, generated_at + horizon, horizon, settings.AEROCAST_MODEL_VERSION)
