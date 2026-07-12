from datetime import timedelta
from unittest.mock import Mock, patch

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone
import requests

from forecast.models import Observation, PollutionAlert
from forecast.services.alert_service import deliver_alert, should_send_alert
from forecast.services.exceptions import (
    ConfigurationError,
    ExternalServiceError,
    FeaturePipelineError,
    InsufficientHistoryError,
)
from forecast.services.feature_service import build_feature_frame, latest_valid_observations
from forecast.services.pollution_service import get_pollution_level
from forecast.services.prediction_service import predict
from forecast.services.weather_service import fetch_live_reading


class ServiceTests(TestCase):
    def setUp(self):
        self.user = get_user_model().objects.create_user(
            username="test", email="test@example.com", password="secret", location="Delhi"
        )

    def add_observations(self, count: int):
        start = timezone.now() - timedelta(hours=count)
        for index in range(count):
            Observation.objects.create(
                user=self.user, location="Delhi", latitude=28.6, longitude=77.2,
                timestamp=start + timedelta(hours=index), temperature=25 + index,
                humidity=0.5, wind_speed=2, wind_direction=180, o3=20 + index, no2=10 + index,
            )

    def test_pollution_categories_use_configured_boundaries(self):
        self.assertEqual(get_pollution_level(59.9, "o3")[0], "Good")
        self.assertEqual(get_pollution_level(60, "o3")[0], "Moderate")
        self.assertEqual(get_pollution_level(120, "o3")[0], "High")

    def test_insufficient_history_is_rejected_without_repetition(self):
        self.add_observations(5)
        with self.assertRaisesRegex(InsufficientHistoryError, "nine valid readings"):
            latest_valid_observations(Observation.objects.all())

    @override_settings(AEROCAST_FORECAST_HORIZON_HOURS="")
    def test_missing_horizon_is_reported_before_history(self):
        with self.assertRaisesRegex(ConfigurationError, "forecast-horizon metadata"):
            predict(Observation.objects.all())

    def test_nine_real_rows_produce_six_chronological_feature_rows(self):
        self.add_observations(9)
        rows = latest_valid_observations(Observation.objects.all())
        features = (
            "hour", "month", "day", "T_forecast", "q_forecast", "u_forecast", "v_forecast",
            "O3_target_lag1", "O3_target_lag2", "O3_target_lag3", "NO2_target_lag1",
            "NO2_target_lag2", "NO2_target_lag3", "O3_target_roll_mean3",
            "O3_target_roll_std3", "NO2_target_roll_mean3", "NO2_target_roll_std3",
            "hour_sin", "hour_cos", "month_sin", "month_cos", "is_weekend",
            "temp_humidity_ratio", "wind_speed", "wind_direction", "O3_NO2_ratio", "O3_NO2_diff",
        )
        frame = build_feature_frame(rows, features)
        self.assertEqual(frame.shape, (6, 27))
        self.assertEqual(tuple(frame.columns), features)
        self.assertEqual(frame.iloc[0]["O3_target_lag1"], 22)

    def test_unavailable_vertical_wind_disables_pipeline(self):
        self.add_observations(9)
        with self.assertRaisesRegex(FeaturePipelineError, "vertical wind"):
            build_feature_frame(latest_valid_observations(Observation.objects.all()), ("w_forecast",))

    @override_settings(OPENWEATHER_API_KEY="")
    def test_missing_api_key(self):
        with self.assertRaises(ConfigurationError):
            fetch_live_reading(1, 2)

    @override_settings(OPENWEATHER_API_KEY="key", OPENWEATHER_TIMEOUT_SECONDS=2)
    @patch("forecast.services.weather_service.requests.get")
    def test_openweather_units_and_response_parsing(self, get):
        weather = Mock()
        weather.raise_for_status.return_value = None
        weather.json.return_value = {"main": {"temp": 21, "humidity": 50}, "wind": {"speed": 3, "deg": 90}}
        air = Mock()
        air.raise_for_status.return_value = None
        air.json.return_value = {"list": [{"dt": 1_700_000_000, "components": {"o3": 40, "no2": 20}}]}
        get.side_effect = [weather, air]
        result = fetch_live_reading(1, 2)
        self.assertEqual((result.o3, result.no2, result.humidity), (40, 20, 0.5))

    @override_settings(OPENWEATHER_API_KEY="key", OPENWEATHER_TIMEOUT_SECONDS=2)
    @patch("forecast.services.weather_service.requests.get", side_effect=requests.Timeout)
    def test_openweather_failure_is_safe(self, _get):
        with self.assertRaisesRegex(ExternalServiceError, "temporarily unavailable"):
            fetch_live_reading(1, 2)

    @override_settings(POLLUTION_ALERT_LEVELS=("High",), POLLUTION_ALERT_COOLDOWN_HOURS=24)
    def test_alert_cooldown_prevents_duplicate(self):
        deliver_alert(user=self.user, location="Delhi", pollutant="o3", value=130, level="High", horizon=timedelta(hours=1))
        self.assertFalse(should_send_alert(user=self.user, location="Delhi", pollutant="o3", level="High"))
        self.assertEqual(len(mail.outbox), 1)

    @override_settings(POLLUTION_ALERT_LEVELS=("High",))
    @patch("forecast.services.alert_service.send_mail", side_effect=RuntimeError("SMTP down"))
    def test_email_failure_is_recorded(self, _send):
        alert = deliver_alert(user=self.user, location="Delhi", pollutant="no2", value=110, level="High", horizon=timedelta(hours=1))
        self.assertEqual(alert.email_delivery_status, PollutionAlert.DeliveryStatus.FAILED)
