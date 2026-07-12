from __future__ import annotations

from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from .models import Observation
from .services.alert_service import deliver_alert
from .services.exceptions import (
    AeroCastServiceError,
    ConfigurationError,
    FeaturePipelineError,
    InsufficientHistoryError,
    ModelArtifactError,
)
from .services.geocoding_service import Coordinates, geocode
from .services.pollution_service import get_pollution_level
from .services.prediction_service import predict
from .services.weather_service import fetch_live_reading


def home(request):
    return render(request, "forecast/home.html")


def precaution(request):
    return render(request, "forecast/precaution.html")


def _coordinates(request, location: str) -> Coordinates:
    if "lat" in request.GET and "lon" in request.GET:
        try:
            latitude, longitude = float(request.GET["lat"]), float(request.GET["lon"])
        except (TypeError, ValueError) as exc:
            raise AeroCastServiceError("The supplied coordinates are invalid.") from exc
        if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
            raise AeroCastServiceError("The supplied coordinates are outside valid ranges.")
        return Coordinates(latitude, longitude)
    return geocode(location)


@login_required
def dashboard_view(request):
    """Collect one observation and render only technically supported output."""
    user = request.user
    location = (request.GET.get("location") or getattr(user, "location", "") or "Roorkee").strip()
    context = {"location": location}
    try:
        coordinates = _coordinates(request, location)
        reading = fetch_live_reading(coordinates.latitude, coordinates.longitude)
        Observation.objects.update_or_create(
            user=user,
            latitude=coordinates.latitude,
            longitude=coordinates.longitude,
            timestamp=reading.timestamp,
            defaults={
                "location": location,
                "temperature": reading.temperature,
                "humidity": reading.humidity,
                "wind_speed": reading.wind_speed,
                "wind_direction": reading.wind_direction,
                "o3": reading.o3,
                "no2": reading.no2,
            },
        )
        context.update(
            {"live_o3": reading.o3, "live_no2": reading.no2, "observed_at": reading.timestamp}
        )
        observations = Observation.objects.filter(
            user=user, latitude=coordinates.latitude, longitude=coordinates.longitude
        )
        forecast = predict(observations)
        o3_level, _ = get_pollution_level(forecast.o3, "o3")
        no2_level, _ = get_pollution_level(forecast.no2, "no2")
        context.update(
            {
                "o3_forecast": round(forecast.o3, 2),
                "no2_forecast": round(forecast.no2, 2),
                "o3_level": o3_level,
                "no2_level": no2_level,
                "generated_at": forecast.generated_at,
                "forecast_target_at": forecast.target_at,
                "forecast_horizon": forecast.horizon,
                "model_version": forecast.model_version,
            }
        )
        for pollutant, value, level in (
            ("o3", forecast.o3, o3_level),
            ("no2", forecast.no2, no2_level),
        ):
            deliver_alert(
                user=user,
                location=location,
                pollutant=pollutant,
                value=value,
                level=level,
                horizon=forecast.horizon,
            )
    except (ConfigurationError, FeaturePipelineError, InsufficientHistoryError, ModelArtifactError):
        # Model readiness is operational detail; the dashboard can still show live readings.
        pass
    except AeroCastServiceError as exc:
        context["forecast_unavailable"] = str(exc)
    return render(request, "forecast/dashboard.html", context)
