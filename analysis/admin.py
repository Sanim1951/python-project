from django.contrib import admin

from .models import AirQualityRecord


@admin.register(AirQualityRecord)
class AirQualityRecordAdmin(admin.ModelAdmin):
    list_display = ("date", "pm25", "pm10", "category", "season", "temp", "humidity", "wind", "rain")
    list_filter = ("category", "season", "year", "month")
    search_fields = ("date", "category")
    date_hierarchy = "date"
