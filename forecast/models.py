from django.conf import settings
from django.db import models


class Observation(models.Model):
    """A timestamped OpenWeather observation and its optional model result."""

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    location = models.CharField(max_length=255)
    latitude = models.DecimalField(max_digits=9, decimal_places=6)
    longitude = models.DecimalField(max_digits=9, decimal_places=6)
    timestamp = models.DateTimeField()
    temperature = models.FloatField(help_text="Degrees Celsius")
    humidity = models.FloatField(help_text="Relative humidity, fraction 0-1")
    wind_speed = models.FloatField(help_text="Metres per second")
    wind_direction = models.FloatField(null=True, blank=True, help_text="Degrees")
    o3 = models.FloatField(help_text="Micrograms per cubic metre")
    no2 = models.FloatField(help_text="Micrograms per cubic metre")
    prediction_timestamp = models.DateTimeField(null=True, blank=True)
    predicted_o3 = models.FloatField(null=True, blank=True)
    predicted_no2 = models.FloatField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-timestamp",)
        constraints = [
            models.UniqueConstraint(
                fields=("user", "latitude", "longitude", "timestamp"),
                name="unique_user_location_observation",
            )
        ]
        indexes = [
            models.Index(fields=("latitude", "longitude", "timestamp"), name="obs_location_time_idx"),
            models.Index(fields=("user", "timestamp"), name="obs_user_time_idx"),
        ]


class PollutionAlert(models.Model):
    """Audit record for attempted pollution-alert deliveries."""

    class DeliveryStatus(models.TextChoices):
        PENDING = "pending", "Pending"
        SENT = "sent", "Sent"
        FAILED = "failed", "Failed"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    location = models.CharField(max_length=255)
    pollutant = models.CharField(max_length=10)
    predicted_value = models.FloatField()
    pollution_level = models.CharField(max_length=20)
    sent_timestamp = models.DateTimeField(null=True, blank=True)
    forecast_horizon = models.DurationField()
    email_delivery_status = models.CharField(
        max_length=10, choices=DeliveryStatus.choices, default=DeliveryStatus.PENDING
    )
    error_message = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        indexes = [
            models.Index(
                fields=("user", "location", "pollutant", "created_at"),
                name="alert_dedupe_idx",
            )
        ]
