from datetime import timedelta
import logging

from django.conf import settings
from django.core.mail import send_mail
from django.utils import timezone

from forecast.models import PollutionAlert

logger = logging.getLogger(__name__)


def should_send_alert(*, user, location: str, pollutant: str, level: str) -> bool:
    if level not in settings.POLLUTION_ALERT_LEVELS or not user.email:
        return False
    cutoff = timezone.now() - timedelta(hours=settings.POLLUTION_ALERT_COOLDOWN_HOURS)
    recent = PollutionAlert.objects.filter(
        user=user, location=location, pollutant=pollutant,
        email_delivery_status=PollutionAlert.DeliveryStatus.SENT,
        created_at__gte=cutoff,
    ).first()
    return recent is None or recent.pollution_level != level


def deliver_alert(*, user, location: str, pollutant: str, value: float, level: str, horizon: timedelta) -> PollutionAlert | None:
    """Persist and synchronously deliver an alert through a Celery-ready boundary."""
    if not should_send_alert(user=user, location=location, pollutant=pollutant, level=level):
        return None
    alert = PollutionAlert.objects.create(
        user=user, location=location, pollutant=pollutant, predicted_value=value,
        pollution_level=level, forecast_horizon=horizon,
    )
    try:
        send_mail(
            f"AeroCast {level} {pollutant.upper()} alert",
            f"Forecast for {location}: {pollutant.upper()} {value:.2f} µg/m³ ({level}).",
            settings.DEFAULT_FROM_EMAIL, [user.email], fail_silently=False,
        )
    except Exception as exc:  # Email backends expose no stable common exception type.
        logger.exception("pollution_alert_delivery_failed", extra={"alert_id": alert.pk})
        alert.email_delivery_status = PollutionAlert.DeliveryStatus.FAILED
        alert.error_message = str(exc)[:255]
    else:
        alert.email_delivery_status = PollutionAlert.DeliveryStatus.SENT
        alert.sent_timestamp = timezone.now()
        logger.info("pollution_alert_sent", extra={"alert_id": alert.pk})
    alert.save(update_fields=("email_delivery_status", "error_message", "sent_timestamp"))
    return alert
