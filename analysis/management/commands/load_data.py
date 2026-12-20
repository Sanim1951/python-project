import pandas as pd
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from analysis.models import AirQualityRecord
from predictor.ml.features import pm25_category

SEASONS = {12: "Winter", 1: "Winter", 2: "Winter", 3: "Pre-monsoon", 4: "Pre-monsoon",
           5: "Pre-monsoon", 6: "Monsoon", 7: "Monsoon", 8: "Monsoon", 9: "Monsoon",
           10: "Post-monsoon", 11: "Post-monsoon"}


class Command(BaseCommand):
    help = "Load chattogram_daily_clean.csv (made by eda.py) into the database."

    def handle(self, *args, **options):
        try:
            df = pd.read_csv(settings.CLEAN_CSV, parse_dates=["date"])
        except FileNotFoundError as exc:
            raise CommandError("Run eda.py first: chattogram_daily_clean.csv not found.") from exc

        df["category"] = df["pm25"].apply(pm25_category)
        records = [AirQualityRecord(
            date=r.date.date(), pm25=r.pm25, pm10=r.pm10, no2=r.no2, o3=r.o3, temp=r.temp,
            humidity=r.humidity, wind=r.wind, rain=r.rain, pressure=r.pressure,
            category=r.category, year=r.date.year, month=r.date.month,
            season=SEASONS[r.date.month]) for r in df.itertuples()]
        AirQualityRecord.objects.all().delete()
        AirQualityRecord.objects.bulk_create(records, batch_size=500)
        self.stdout.write(self.style.SUCCESS(f"Loaded {len(records)} daily records."))
