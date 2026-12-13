"""Step 3 (v1.1): predict TOMORROW's AQI category.

What is new compared with v1.0:
  * extra features (trend, ratio, smooth seasonal cycle)
  * hyper-parameter tuning with time-aware cross-validation (TimeSeriesSplit)
  * the best model is chosen by cross-validation on the TRAINING period only
    (not by looking at the test set)
  * regression check: predict tomorrow's PM2.5 number, compare MAE with the baseline
  * a bootstrap interval, so you can see if a difference to the baseline is real or just noise

Run:  python train_model.py > results.txt
Needs: pip install pandas numpy scikit-learn joblib
"""
import json
import warnings

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import (GradientBoostingClassifier, RandomForestClassifier,
                              RandomForestRegressor)
from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.metrics import (accuracy_score, classification_report, confusion_matrix,
                             f1_score, mean_absolute_error)
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

warnings.filterwarnings("ignore", category=FutureWarning)

MODEL_VERSION = "v1.1"
TRAIN_END = pd.Timestamp("2025-12-31")   # train up to here, test after


# ====================================================================
# FEATURE ENGINEERING. Keep this block IDENTICAL to predictor/ml/features.py
# ====================================================================
def pm25_category(v):
    """US EPA PM2.5 breakpoints (24h)."""
    if v <= 9.0: return "Good"
    if v <= 35.4: return "Moderate"
    if v <= 55.4: return "Unhealthy for Sensitive"
    if v <= 125.4: return "Unhealthy"
    if v <= 225.4: return "Very Unhealthy"
    return "Hazardous"


FEATURES = ["pm25", "pm10", "no2", "o3", "temp", "humidity", "wind", "rain", "pressure",
            "pm25_lag1", "pm25_lag2", "pm25_roll3", "pm25_roll7",
            "pm25_diff1", "pm25_vs_avg7", "pm10_ratio", "doy_sin", "doy_cos"]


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
    df = df.sort_values("date").reset_index(drop=True).copy()
    df["pm25_lag1"] = df.pm25.shift(1)
    df["pm25_lag2"] = df.pm25.shift(2)
    df["pm25_roll3"] = df.pm25.rolling(3).mean()
    df["pm25_roll7"] = df.pm25.rolling(7).mean()
    df = add_derived(df)
    df["today_cat"] = df.pm25.apply(pm25_category)
    df["target_pm25"] = df.pm25.shift(-1)                  # tomorrow's number
    df["target"] = df.target_pm25.apply(lambda v: pm25_category(v) if pd.notna(v) else None)
    return df
# ====================================================================


def macro_f1(y, p):
    return f1_score(y, p, average="macro", zero_division=0)


def bootstrap_f1_diff(y, p_model, p_base, n=1000, seed=0):
    """95% interval of (model macro-F1 minus baseline macro-F1) from resampled test days.
    If the interval contains 0, the model is NOT clearly better than the baseline.
    (Optimistic: it treats days as independent.)"""
    rng = np.random.default_rng(seed)
    y, a, b = np.asarray(y), np.asarray(p_model), np.asarray(p_base)
    diffs = []
    for _ in range(n):
        i = rng.integers(0, len(y), len(y))
        diffs.append(macro_f1(y[i], a[i]) - macro_f1(y[i], b[i]))
    return np.percentile(diffs, [2.5, 97.5])


# ---------- load and split ----------
main = pd.read_csv("chattogram_daily_main.csv", parse_dates=["date"])
fresh = pd.read_csv("chattogram_daily_fresh.csv", parse_dates=["date"])

allx = build_features(pd.concat([main, fresh]))     # concat so fresh rows get proper lags
fresh_start = fresh.date.min()
needed = FEATURES + ["target", "target_pm25"]
main_df = allx[allx.date < fresh_start].dropna(subset=needed)
fresh_df = allx[allx.date >= fresh_start].dropna(subset=needed)

train = main_df[main_df.date <= TRAIN_END]
test = main_df[main_df.date > TRAIN_END]
print(f"Train {len(train)} | Test {len(test)} | Fresh {len(fresh_df)}")

Xtr, ytr = train[FEATURES], train.target
Xte, yte = test[FEATURES], test.target
Xfr, yfr = fresh_df[FEATURES], fresh_df.target

# ---------- baselines ----------
print("\n== Baselines (test set) ==")
base_pred = test.today_cat
base_f1, base_acc = macro_f1(yte, base_pred), accuracy_score(yte, base_pred)
base_mae = mean_absolute_error(test.target_pm25, test.pm25)
print(f"Persistence (tomorrow = today): macro-F1={base_f1:.3f} acc={base_acc:.3f} MAE={base_mae:.2f} ug/m3")
major = ytr.mode()[0]
print(f"Majority class ('{major}' always): macro-F1={macro_f1(yte, [major] * len(yte)):.3f}")

# ---------- classification: tune with time-aware CV ----------
tscv = TimeSeriesSplit(n_splits=4)    # each fold trains on the past, validates on the next block

searches = {
    "LogisticRegression": (LogisticRegression(max_iter=3000),
                           {"C": [0.01, 0.1, 1, 10], "class_weight": [None, "balanced"]}),
    "RandomForest": (RandomForestClassifier(random_state=42),
                     {"n_estimators": [200, 400], "max_depth": [None, 6, 12],
                      "min_samples_leaf": [1, 5]}),
    "GradientBoosting": (GradientBoostingClassifier(random_state=42),
                         {"n_estimators": [100, 200], "max_depth": [2, 3],
                          "learning_rate": [0.05, 0.1]}),
}

fitted, results, cv_info = {}, {}, {}
print("\n== Classification models (tuned with TimeSeriesSplit on the training period) ==")
for name, (est, grid) in searches.items():
    pipe = Pipeline([("scale", StandardScaler()), ("clf", est)])
    gs = GridSearchCV(pipe, {f"clf__{k}": v for k, v in grid.items()},
                      cv=tscv, scoring="f1_macro", n_jobs=-1)
    gs.fit(Xtr, ytr)
    pred = gs.predict(Xte)
    fitted[name] = gs.best_estimator_
    results[name] = {"macro_f1": round(macro_f1(yte, pred), 3),
                     "accuracy": round(accuracy_score(yte, pred), 3)}
    cv_info[name] = {"cv_macro_f1": round(float(gs.best_score_), 3),
                     "best_params": {k.replace("clf__", ""): v for k, v in gs.best_params_.items()}}
    print(f"{name}: CV macro-F1={gs.best_score_:.3f} | TEST macro-F1={results[name]['macro_f1']} "
          f"acc={results[name]['accuracy']} | best params {cv_info[name]['best_params']}")

# Choose by cross-validation score (training period only), NOT by the test score
best_name = max(cv_info, key=lambda n: cv_info[n]["cv_macro_f1"])
best_pipe = fitted[best_name]
print(f"\nBest model by cross-validation: {best_name}")

pred = best_pipe.predict(Xte)
print(classification_report(yte, pred, zero_division=0))
labels = sorted(set(yte) | set(pred))
print("Confusion matrix (rows=true, cols=pred), labels:", labels)
print(confusion_matrix(yte, pred, labels=labels))

lo, hi = bootstrap_f1_diff(yte, pred, base_pred)
print(f"\nModel minus persistence baseline, macro-F1 difference: 95% interval [{lo:+.3f}, {hi:+.3f}]")
print("-> contains 0: NOT clearly better than the baseline" if lo <= 0 <= hi
      else "-> does not contain 0: clearly different from the baseline")

# ---------- feature importance / explanation ----------
clf = best_pipe.named_steps["clf"]
if hasattr(clf, "feature_importances_"):
    imp = pd.Series(clf.feature_importances_, index=FEATURES)
    print("\nFeature importance (tree model):")
elif hasattr(clf, "coef_"):
    # features are standardised, so coefficient sizes are comparable
    imp = pd.DataFrame(clf.coef_, index=clf.classes_, columns=FEATURES).abs().mean()
    print("\nFeature importance (mean absolute coefficient):")
print(imp.sort_values(ascending=False).round(3).to_string())

# ---------- regression check: predict tomorrow's PM2.5 number ----------
print("\n== Regression check: tomorrow's PM2.5 (MAE, lower is better) ==")
reg_searches = {
    "Ridge": (Ridge(), {"alpha": [0.1, 1, 10, 100]}),
    "RandomForestRegressor": (RandomForestRegressor(random_state=42),
                              {"n_estimators": [200, 400], "max_depth": [None, 8],
                               "min_samples_leaf": [1, 5]}),
}
reg_fitted, reg_results = {}, {}
print(f"Persistence baseline MAE on test: {base_mae:.2f}")
for name, (est, grid) in reg_searches.items():
    pipe = Pipeline([("scale", StandardScaler()), ("reg", est)])
    gs = GridSearchCV(pipe, {f"reg__{k}": v for k, v in grid.items()}, cv=tscv,
                      scoring="neg_mean_absolute_error", n_jobs=-1)
    gs.fit(Xtr, train.target_pm25)
    p = gs.predict(Xte)
    cats = [pm25_category(max(v, 0)) for v in p]
    reg_fitted[name] = gs.best_estimator_
    reg_results[name] = {"cv_mae": round(float(-gs.best_score_), 2),
                         "test_mae": round(mean_absolute_error(test.target_pm25, p), 2),
                         "test_macro_f1_as_category": round(macro_f1(yte, cats), 3),
                         "test_accuracy_as_category": round(accuracy_score(yte, cats), 3)}
    print(f"{name}: CV MAE={reg_results[name]['cv_mae']} | TEST MAE={reg_results[name]['test_mae']} | "
          f"as categories: macro-F1={reg_results[name]['test_macro_f1_as_category']} "
          f"acc={reg_results[name]['test_accuracy_as_category']}")
best_reg = min(reg_results, key=lambda n: reg_results[n]["cv_mae"])

# ---------- fresh-data test (look at this ONCE, do not tune on it) ----------
print("\n== Fresh-data test ==")
fpred = best_pipe.predict(Xfr)
ff1, facc = macro_f1(yfr, fpred), accuracy_score(yfr, fpred)
print(f"Fresh samples: {len(yfr)} | classifier ({best_name}): macro-F1={ff1:.3f} acc={facc:.3f}")
print(f"Persistence baseline on fresh: macro-F1={macro_f1(yfr, fresh_df.today_cat):.3f} "
      f"acc={accuracy_score(yfr, fresh_df.today_cat):.3f} "
      f"MAE={mean_absolute_error(fresh_df.target_pm25, fresh_df.pm25):.2f}")
fp = reg_fitted[best_reg].predict(Xfr)
fcats = [pm25_category(max(v, 0)) for v in fp]
fresh_reg = {"mae": round(mean_absolute_error(fresh_df.target_pm25, fp), 2),
             "macro_f1_as_category": round(macro_f1(yfr, fcats), 3),
             "accuracy_as_category": round(accuracy_score(yfr, fcats), 3)}
print(f"Regression ({best_reg}) on fresh: MAE={fresh_reg['mae']} | "
      f"as categories: macro-F1={fresh_reg['macro_f1_as_category']} acc={fresh_reg['accuracy_as_category']}")
print("Note: with only", len(yfr), "fresh days, one wrong day changes accuracy by",
      f"{100 / len(yfr):.1f} percentage points.")

# ---------- save ----------
joblib.dump(best_pipe, "aqi_model.joblib")            # used by the Django website
joblib.dump(reg_fitted[best_reg], "aqi_regressor.joblib")   # optional, for later use
meta = {
    "version": MODEL_VERSION, "model": best_name, "features": FEATURES,
    "train_end": str(TRAIN_END.date()),
    "test_results": results, "cv_results": cv_info,
    "baseline_persistence": {"macro_f1": round(base_f1, 3), "accuracy": round(base_acc, 3),
                             "mae": round(base_mae, 2)},
    "bootstrap_f1_diff_95": [round(float(lo), 3), round(float(hi), 3)],
    "regression_results": reg_results, "best_regressor": best_reg, "fresh_regression": fresh_reg,
    "fresh_macro_f1": round(ff1, 3), "fresh_accuracy": round(facc, 3),
}
with open("model_meta.json", "w", encoding="utf-8") as f:
    json.dump(meta, f, indent=2)
print("\nSaved aqi_model.joblib, aqi_regressor.joblib and model_meta.json")