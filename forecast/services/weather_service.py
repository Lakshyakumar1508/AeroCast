from dataclasses import dataclass
from datetime import datetime, timezone as datetime_timezone
import logging

from django.conf import settings
import requests

from .exceptions import ConfigurationError, ExternalServiceError

logger = logging.getLogger(__name__)
BASE_URL = "https://api.openweathermap.org/data/2.5"


@dataclass(frozen=True)
class LiveReading:
    timestamp: datetime
    temperature: float
    humidity: float
    wind_speed: float
    wind_direction: float | None
    o3: float
    no2: float


def _required_number(container: dict, field: str) -> float:
    value = container.get(field)
    if not isinstance(value, (int, float)):
        raise ExternalServiceError("The weather provider returned incomplete data.")
    return float(value)


def fetch_live_reading(latitude: float, longitude: float) -> LiveReading:
    """Fetch validated OpenWeather values in documented API units."""
    api_key = settings.OPENWEATHER_API_KEY
    if not api_key:
        raise ConfigurationError(
            "OpenWeather is not configured. Set OPENWEATHER_API_KEY in the project's .env file, then restart Django."
        )
    params = {"lat": latitude, "lon": longitude, "appid": api_key}
    timeout = settings.OPENWEATHER_TIMEOUT_SECONDS
    try:
        weather_response = requests.get(f"{BASE_URL}/weather", params={**params, "units": "metric"}, timeout=timeout)
        weather_response.raise_for_status()
        air_response = requests.get(f"{BASE_URL}/air_pollution", params=params, timeout=timeout)
        air_response.raise_for_status()
        weather = weather_response.json()
        air = air_response.json()
    except (requests.RequestException, ValueError) as exc:
        logger.warning("openweather_request_failed", exc_info=True)
        raise ExternalServiceError("Live environmental data is temporarily unavailable.") from exc
    try:
        main = weather["main"]
        wind = weather["wind"]
        item = air["list"][0]
        components = item["components"]
        timestamp = datetime.fromtimestamp(item["dt"], tz=datetime_timezone.utc)
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise ExternalServiceError("The weather provider returned incomplete data.") from exc
    return LiveReading(
        timestamp=timestamp,
        temperature=_required_number(main, "temp"),
        humidity=_required_number(main, "humidity") / 100.0,
        wind_speed=_required_number(wind, "speed"),
        wind_direction=float(wind["deg"]) if isinstance(wind.get("deg"), (int, float)) else None,
        o3=_required_number(components, "o3"),
        no2=_required_number(components, "no2"),
    )
