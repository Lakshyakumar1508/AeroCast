import logging

from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from forecast.models import Observation
from forecast.services.exceptions import AeroCastServiceError
from forecast.services.geocoding_service import geocode
from forecast.services.weather_service import fetch_live_reading

logger = logging.getLogger(__name__)


class Command(BaseCommand):
    help = "Collect one real OpenWeather observation for each user location."

    def handle(self, *args, **options):
        created_count = 0
        for user in get_user_model().objects.exclude(location="").iterator():
            try:
                coordinates = geocode(user.location)
                reading = fetch_live_reading(coordinates.latitude, coordinates.longitude)
                _, created = Observation.objects.update_or_create(
                    user=user,
                    latitude=coordinates.latitude,
                    longitude=coordinates.longitude,
                    timestamp=reading.timestamp,
                    defaults={
                        "location": user.location,
                        "temperature": reading.temperature,
                        "humidity": reading.humidity,
                        "wind_speed": reading.wind_speed,
                        "wind_direction": reading.wind_direction,
                        "o3": reading.o3,
                        "no2": reading.no2,
                    },
                )
                created_count += int(created)
            except AeroCastServiceError:
                logger.warning("observation_collection_failed", extra={"user_id": user.pk}, exc_info=True)
        self.stdout.write(self.style.SUCCESS(f"Created {created_count} observations."))
