"""Step 1: download hourly weather + air quality for Chattogram from Open-Meteo
(free, no API key), aggregate to daily rows, and save CSVs.

Run:  python fetch_data.py
Needs internet.  pip install requests pandas
"""
import time
import requests
import pandas as pd

LAT, LON = 22.3569, 91.7832  # Chattogram
TZ = "Asia/Dhaka"

WEATHER_URL = "https://archive-api.open-meteo.com/v1/archive"
AIR_URL = "https://air-quality-api.open-meteo.com/v1/air-quality"

WEATHER_VARS = ["temperature_2m", "relative_humidity_2m", "wind_speed_10m",
                "precipitation", "surface_pressure"]
AIR_VARS = ["pm2_5", "pm10", "nitrogen_dioxide", "ozone"]


def _get(url, params):
    for attempt in range(3):
        r = requests.get(url, params=params, timeout=60)
        if r.status_code == 200:
            return r.json()
        print("Retrying...", r.status_code, r.text[:150])
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"Failed: {url}")


def fetch_hourly(url, variables, start, end):
    params = {"latitude": LAT, "longitude": LON, "start_date": start,
              "end_date": end, "hourly": ",".join(variables), "timezone": TZ}
    data = _get(url, params)["hourly"]
    df = pd.DataFrame(data)
    df["time"] = pd.to_datetime(df["time"])
    return df


def fetch_range(start, end):
    """Fetch in ~1-year chunks to stay under API limits."""
    chunks = []
    for s in pd.date_range(start, end, freq="YS-JAN").union([pd.Timestamp(start)]):
        pass  # (simple approach below)
    periods = pd.period_range(start, end, freq="Q")  # quarterly chunks
    for p in periods:
        s = max(p.start_time, pd.Timestamp(start)).strftime("%Y-%m-%d")
        e = min(p.end_time.normalize(), pd.Timestamp(end)).strftime("%Y-%m-%d")
        print("Fetching", s, "->", e)
        w = fetch_hourly(WEATHER_URL, WEATHER_VARS, s, e)
        a = fetch_hourly(AIR_URL, AIR_VARS, s, e)
        chunks.append(w.merge(a, on="time", how="inner"))
        time.sleep(1)
    hourly = pd.concat(chunks).drop_duplicates("time").sort_values("time")
    return hourly


def to_daily(h):
    h = h.set_index("time")
    daily = h.resample("D").agg({
        "temperature_2m": "mean", "relative_humidity_2m": "mean",
        "wind_speed_10m": "mean", "precipitation": "sum",
        "surface_pressure": "mean", "pm2_5": "mean", "pm10": "mean",
        "nitrogen_dioxide": "mean", "ozone": "mean",
    })
    daily.columns = ["temp", "humidity", "wind", "rain", "pressure",
                     "pm25", "pm10", "no2", "o3"]
    return daily.dropna().reset_index().rename(columns={"time": "date"})


if __name__ == "__main__":
    # Air-quality history on Open-Meteo starts around 2022-08.
    main = to_daily(fetch_range("2022-08-01", "2026-10-24"))
    main.to_csv("chattogram_daily_main.csv", index=False)
    print("Main dataset rows:", len(main))

    # Fresh-data set: later period, never used for training/EDA.
    # (Archive API lags a couple of days, so stop before today.)
    fresh = to_daily(fetch_range("2026-10-25", "2026-11-28"))
    fresh.to_csv("chattogram_daily_fresh.csv", index=False)
    print("Fresh dataset rows:", len(fresh))
