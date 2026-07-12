from django.conf import settings


def get_pollution_level(value: float, pollutant: str) -> tuple[str, str]:
    """Apply configured project alert bands (not regulatory AQI)."""
    bands = settings.POLLUTION_THRESHOLDS.get(pollutant.lower())
    if bands is None:
        return "Unknown", "bg-secondary"
    if value < bands["moderate"]:
        return "Good", "bg-success"
    if value < bands["high"]:
        return "Moderate", "bg-warning"
    return "High", "bg-danger"
