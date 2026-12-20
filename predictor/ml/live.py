"""Bonus: fetch the last days of weather + air quality from Open-Meteo (no API key)."""
import pandas as pd
import requests
from django.utils import timezone

from .features import BASE_COLUMNS

LAT, LON, TZ = 22.3569, 91.7832, "Asia/Dhaka"
WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"
WEATHER_VARS = ["temperature_2m", "relative_humidity_2m", "wind_speed_10m", "precipitation", "surface_pressure"]
AIR_VARS = ["pm2_5", "pm10", "nitrogen_dioxide", "ozone"]


class LiveDataError(RuntimeError):
    pass


def _hourly(url, variables, past_days):
    params = {"latitude": LAT, "longitude": LON, "hourly": ",".join(variables),
              "past_days": past_days, "forecast_days": 1, "timezone": TZ}
    try:
        r = requests.get(url, params=params, timeout=(10, 30))
        r.raise_for_status()
        df = pd.DataFrame(r.json()["hourly"])
    except (requests.RequestException, KeyError, ValueError) as exc:
        raise LiveDataError("Could not get live data from Open-Meteo. Try again later.") from exc
    df["time"] = pd.to_datetime(df["time"])
    return df


def fetch_recent_daily(past_days=12):
    """Daily rows (BASE_COLUMNS) for the last COMPLETE days; today's partial day is dropped."""
    h = _hourly(WEATHER_URL, WEATHER_VARS, past_days).merge(
        _hourly(AIR_URL, AIR_VARS, past_days), on="time", how="inner").set_index("time")
    daily = h.resample("D").agg({
        "pm2_5": "mean", "pm10": "mean", "nitrogen_dioxide": "mean", "ozone": "mean",
        "temperature_2m": "mean", "relative_humidity_2m": "mean", "wind_speed_10m": "mean",
        "precipitation": "sum", "surface_pressure": "mean"}).dropna()
    daily.columns = ["pm25", "pm10", "no2", "o3", "temp", "humidity", "wind", "rain", "pressure"]
    daily = daily.reset_index().rename(columns={"time": "date"})
    today = pd.Timestamp(timezone.localdate())
    daily = daily[daily["date"] < today]
    return daily[BASE_COLUMNS]
