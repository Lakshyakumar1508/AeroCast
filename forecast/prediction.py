"""Backward-compatible import for the production prediction service."""

from .services.prediction_service import Forecast, predict

__all__ = ("Forecast", "predict")
