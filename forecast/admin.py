from django.contrib import admin
from .models import Observation, PollutionAlert


@admin.register(Observation)
class ObservationAdmin(admin.ModelAdmin):
    list_display = ("location", "user", "timestamp", "o3", "no2")
    list_filter = ("location",)
    search_fields = ("location", "user__email")


@admin.register(PollutionAlert)
class PollutionAlertAdmin(admin.ModelAdmin):
    list_display = ("pollutant", "pollution_level", "user", "email_delivery_status", "created_at")
    list_filter = ("pollutant", "pollution_level", "email_delivery_status")
