from dataclasses import dataclass
from functools import lru_cache
import logging
from pathlib import Path

from django.conf import settings
import joblib
from tensorflow.keras.models import load_model

from .exceptions import ModelArtifactError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ModelBundle:
    model: object
    scaler_x: object
    scaler_y: object
    feature_names: tuple[str, ...]


@lru_cache(maxsize=1)
def get_model_bundle() -> ModelBundle:
    """Load and validate the legacy artifacts once per process."""
    directory = Path(settings.BASE_DIR) / "ml_models"
    paths = (directory / "lstm_model.h5", directory / "scaler_X.pkl", directory / "scaler_y.pkl")
    if any(not path.is_file() for path in paths):
        raise ModelArtifactError("The forecasting model is not available.")
    try:
        model = load_model(paths[0], compile=False)
        scaler_x = joblib.load(paths[1])
        scaler_y = joblib.load(paths[2])
    except (OSError, ValueError, TypeError, ImportError) as exc:
        logger.exception("model_artifact_load_failed")
        raise ModelArtifactError("The forecasting model could not be loaded.") from exc
    names = tuple(getattr(scaler_x, "feature_names_in_", ()))
    if model.input_shape[-2:] != (6, 28) or model.output_shape[-1] != 2 or len(names) != 28:
        raise ModelArtifactError("The deployed model artifacts are incompatible.")
    return ModelBundle(model, scaler_x, scaler_y, names)
