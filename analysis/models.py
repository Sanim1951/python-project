from django.db import models


class AirQualityRecord(models.Model):
    """One day of cleaned data (loaded from chattogram_daily_clean.csv)."""
    date = models.DateField(unique=True)
    pm25 = models.FloatField()
    pm10 = models.FloatField()
    no2 = models.FloatField()
    o3 = models.FloatField()
    temp = models.FloatField()
    humidity = models.FloatField()
    wind = models.FloatField()
    rain = models.FloatField()
    pressure = models.FloatField()
    category = models.CharField(max_length=40, db_index=True)
    year = models.PositiveSmallIntegerField(db_index=True)
    month = models.PositiveSmallIntegerField()
    season = models.CharField(max_length=20)

    class Meta:
        ordering = ["date"]

    def __str__(self):
        return f"{self.date}: PM2.5 {self.pm25:.1f} ({self.category})"
