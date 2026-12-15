"""Feature engineering shared by the website. MUST match the FEATURE ENGINEERING block in train_model.py (v1.1)."""
import numpy as np
import pandas as pd

CATEGORIES = ["Good", "Moderate", "Unhealthy for Sensitive", "Unhealthy",
              "Very Unhealthy", "Hazardous"]

BASE_COLUMNS = ["date", "pm25", "pm10", "no2", "o3",
                "temp", "humidity", "wind", "rain", "pressure"]

FEATURES = ["pm25", "pm10", "no2", "o3", "temp", "humidity", "wind", "rain", "pressure",
            "pm25_lag1", "pm25_lag2", "pm25_roll3", "pm25_roll7",
            "pm25_diff1", "pm25_vs_avg7", "pm10_ratio", "doy_sin", "doy_cos"]

ADVICE = {
    "Good": "Air quality is good. Normal outdoor activity is fine.",
    "Moderate": "Acceptable for most people. Very sensitive people should limit long outdoor exertion.",
    "Unhealthy for Sensitive": "Children, older adults and people with asthma or heart disease should reduce outdoor activity.",
    "Unhealthy": "Everyone may feel effects. Limit outdoor exertion and consider a mask outdoors.",
    "Very Unhealthy": "Health alert. Avoid outdoor activity and keep windows closed.",
    "Hazardous": "Emergency conditions. Stay indoors and follow official guidance.",
}


def pm25_category(v):
    """US EPA PM2.5 breakpoints (24h)."""
    if v <= 9.0: return "Good"
    if v <= 35.4: return "Moderate"
    if v <= 55.4: return "Unhealthy for Sensitive"
    if v <= 125.4: return "Unhealthy"
    if v <= 225.4: return "Very Unhealthy"
    return "Hazardous"


def add_derived(df):
    """Features that can be computed from the website form inputs.
    Needs columns: date, pm25, pm10, pm25_lag1, pm25_roll7."""
    df = df.copy()
    df["pm25_diff1"] = df["pm25"] - df["pm25_lag1"]        # rising or falling today?
    df["pm25_vs_avg7"] = df["pm25"] - df["pm25_roll7"]     # above or below the weekly level?
    df["pm10_ratio"] = df["pm25"] / (df["pm10"] + 1.0)     # fine share of dust/smoke
    doy = df["date"].dt.dayofyear
    df["doy_sin"] = np.sin(2 * np.pi * doy / 365.25)       # season as a smooth cycle
    df["doy_cos"] = np.cos(2 * np.pi * doy / 365.25)
    return df


def build_features(df):
    """Input: daily rows with BASE_COLUMNS (date as datetime). Adds model features + targets."""
    df = df.sort_values("date").reset_index(drop=True).copy()
    df["pm25_lag1"] = df.pm25.shift(1)
    df["pm25_lag2"] = df.pm25.shift(2)
    df["pm25_roll3"] = df.pm25.rolling(3).mean()
    df["pm25_roll7"] = df.pm25.rolling(7).mean()
    df = add_derived(df)
    df["today_cat"] = df.pm25.apply(pm25_category)
    df["target_pm25"] = df.pm25.shift(-1)
    df["target"] = df.target_pm25.apply(lambda v: pm25_category(v) if pd.notna(v) else None)
    return df
