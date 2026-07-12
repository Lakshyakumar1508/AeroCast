from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from .services.exceptions import AeroCastServiceError
from .services.geocoding_service import geocode
from .models import Observation
from .services.pollution_service import get_pollution_level
from .services.prediction_service import predict


class ForecastAPIView(APIView):
    """Return only a verified single-horizon forecast from stored observations."""

    permission_classes = (IsAuthenticated,)

    def get(self, request, *args, **kwargs):
        location = request.user.location
        try:
            coordinates = geocode(location)
            forecast = predict(
                Observation.objects.filter(
                    user=request.user,
                    latitude=coordinates.latitude,
                    longitude=coordinates.longitude,
                )
            )
        except AeroCastServiceError as exc:
            return Response({"error": str(exc)}, status=503)
        return Response(
            {
                "o3_forecast": round(forecast.o3, 2),
                "no2_forecast": round(forecast.no2, 2),
                "o3_level": get_pollution_level(forecast.o3, "o3")[0],
                "no2_level": get_pollution_level(forecast.no2, "no2")[0],
                "location": location,
                "generated_at": forecast.generated_at,
                "forecast_target_at": forecast.target_at,
                "forecast_horizon_seconds": forecast.horizon.total_seconds(),
                "model_version": forecast.model_version,
                "data_source": "OpenWeather stored observations",
            }
        )
