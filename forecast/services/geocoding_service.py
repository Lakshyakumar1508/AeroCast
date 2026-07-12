from dataclasses import dataclass
import logging

from django.core.cache import cache
from geopy.exc import GeocoderServiceError, GeocoderTimedOut, GeocoderUnavailable
from geopy.geocoders import Nominatim

from .exceptions import ExternalServiceError

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Coordinates:
    latitude: float
    longitude: float


def geocode(location: str) -> Coordinates:
    """Resolve and cache a location without exposing provider errors."""
    normalized = location.strip()
    cache_key = f"aerocast:geocode:{normalized.casefold()}"
    cached = cache.get(cache_key)
    if cached:
        return Coordinates(*cached)
    try:
        result = Nominatim(user_agent="aerocast/1.0", timeout=8).geocode(normalized)
    except (GeocoderTimedOut, GeocoderUnavailable, GeocoderServiceError) as exc:
        logger.warning("geocoding_failed", extra={"location": normalized}, exc_info=True)
        raise ExternalServiceError("The location service is temporarily unavailable.") from exc
    if result is None:
        raise ExternalServiceError(f"Could not find coordinates for '{normalized}'.")
    coordinates = Coordinates(float(result.latitude), float(result.longitude))
    cache.set(cache_key, (coordinates.latitude, coordinates.longitude), 86400)
    return coordinates
