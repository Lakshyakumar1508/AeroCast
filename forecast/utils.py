"""Backward-compatible utility imports."""

from .services.model_service import get_model_bundle
from .services.pollution_service import get_pollution_level

__all__ = ("get_model_bundle", "get_pollution_level")
