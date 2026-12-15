"""Model loading, validation and prediction. Views call this; views contain no ML code."""
import json

import joblib
import pandas as pd
from django.conf import settings

from .features import BASE_COLUMNS, FEATURES, ADVICE, add_derived, build_features

# Allowed ranges for every numeric input (used by the form AND the CSV check)
RANGES = {
    "pm25": (0, 1000), "pm10": (0, 2000), "no2": (0, 1000), "o3": (0, 1000),
    "temp": (-10, 55), "humidity": (0, 100), "wind": (0, 200),
    "rain": (0, 1000), "pressure": (800, 1100),
    "pm25_lag1": (0, 1000), "pm25_lag2": (0, 1000), "pm25_avg7": (0, 1000),
}

MIN_BATCH_ROWS = 8


class InputError(ValueError):
    """User-fixable input problem (shown to the user)."""


class ModelNotReady(RuntimeError):
    """Model file missing, so run train_model.py first."""


class AQIPredictor:
    _pipe = None
    _meta = None

    # ---------- loading ----------
    @classmethod
    def load(cls):
        if cls._pipe is None:
            try:
                cls._pipe = joblib.load(settings.MODEL_PATH)
                with open(settings.META_PATH, encoding="utf-8") as f:
                    cls._meta = json.load(f)
            except FileNotFoundError as exc:
                raise ModelNotReady("Model files not found. Run train_model.py and place "
                                    "aqi_model.joblib and model_meta.json in the project root.") from exc
        return cls._pipe

    @classmethod
    def meta(cls):
        cls.load()
        return cls._meta

    @classmethod
    def version(cls):
        return cls.meta().get("version", "unknown")

    # ---------- single prediction (form) ----------
    @classmethod
    def predict_one(cls, data):
        """data: dict with date (date object) and the numeric form fields."""
        problems = []
        for name, (lo, hi) in RANGES.items():
            try:
                v = float(data[name])
            except (KeyError, TypeError, ValueError):
                problems.append(f"{name} is missing or not a number")
                continue
            if not lo <= v <= hi:
                problems.append(f"{name} must be between {lo} and {hi}")
        if problems:
            raise InputError("; ".join(problems))

        d = data["date"]
        row = {k: float(data[k]) for k in ["pm25", "pm10", "no2", "o3", "temp", "humidity",
                                            "wind", "rain", "pressure", "pm25_lag1", "pm25_lag2"]}
        row["pm25_roll3"] = (row["pm25"] + row["pm25_lag1"] + row["pm25_lag2"]) / 3
        row["pm25_roll7"] = float(data["pm25_avg7"])

        pipe = cls.load()
        frame = pd.DataFrame([row])
        frame["date"] = pd.Timestamp(d)
        X = add_derived(frame)[FEATURES]
        proba = pipe.predict_proba(X)[0]
        i = int(proba.argmax())
        cat = str(pipe.classes_[i])
        return {
            "category": cat,
            "confidence": float(proba[i]),
            "probabilities": {str(c): round(float(p), 4) for c, p in zip(pipe.classes_, proba)},
            "advice": ADVICE.get(cat, ""),
        }

    # ---------- batch prediction (CSV) ----------
    @classmethod
    def predict_dataframe(cls, df):
        """df: consecutive DAILY rows with BASE_COLUMNS. Returns (result_df, accuracy|None)."""
        missing = [c for c in BASE_COLUMNS if c not in df.columns]
        if missing:
            raise InputError(f"Missing column(s): {', '.join(missing)}. "
                             f"Required: {', '.join(BASE_COLUMNS)}")
        df = df[BASE_COLUMNS].copy()

        problems = []
        df["date"] = pd.to_datetime(df["date"], errors="coerce")
        if df["date"].isna().any():
            problems.append("some dates could not be read (use YYYY-MM-DD)")
        for col in BASE_COLUMNS[1:]:
            lo, hi = RANGES[col]
            s = pd.to_numeric(df[col], errors="coerce")
            bad = s.isna() | (s < lo) | (s > hi)
            if bad.any():
                lines = (df.index[bad] + 2).tolist()[:5]   # +2 = header line + 1-based
                problems.append(f"column '{col}': {int(bad.sum())} invalid value(s), "
                                f"allowed {lo}-{hi} (CSV lines {lines})")
            df[col] = s
        if problems:
            raise InputError("; ".join(problems))

        df = df.sort_values("date").reset_index(drop=True)
        if len(df) < MIN_BATCH_ROWS:
            raise InputError(f"Upload at least {MIN_BATCH_ROWS} consecutive daily rows "
                             "(the model needs the previous 7 days).")
        gaps = df["date"].diff().dropna().dt.days
        if not (gaps == 1).all():
            raise InputError("Dates must be consecutive days with no gaps or duplicates.")

        feat = build_features(df)
        ready = feat.dropna(subset=FEATURES).reset_index(drop=True)
        if ready.empty:
            raise InputError("Not enough rows to compute the 7-day features.")

        pipe = cls.load()
        proba = pipe.predict_proba(ready[FEATURES])
        out = ready[BASE_COLUMNS].copy()
        out["date"] = out["date"].dt.strftime("%Y-%m-%d")
        out["predicted_next_day_category"] = [str(pipe.classes_[i]) for i in proba.argmax(axis=1)]
        out["confidence"] = proba.max(axis=1).round(4)
        out["actual_next_day_category"] = ready["target"].astype(object).where(ready["target"].notna(), None)

        known = out.dropna(subset=["actual_next_day_category"])
        acc = None
        if len(known):
            acc = float((known["predicted_next_day_category"] == known["actual_next_day_category"]).mean())
        return out, acc
