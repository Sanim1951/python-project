# Data Card: Chattogram Daily Air Quality and Weather

Project: Chattogram Air Quality Predictor (CSE 466, East Delta University, Fall 2026)
Author: Iftekhar Saimum Sanim (ID 233008512)
Last downloaded: 8 December 2026

## 1. Summary

Daily weather and air-quality values for Chattogram, Bangladesh, built from hourly data. The data is used to
predict **tomorrow's AQI category** from today's readings. It is also used for the Data Story pages of the website.

| Item | Value |
|---|---|
| Location | Chattogram (22.3569 N, 91.7832 E), timezone Asia/Dhaka |
| Main dataset | 1,543 daily rows, 2022-08-01 to 2026-10-24 |
| Fresh dataset | 35 daily rows, 2026-10-25 to 2026-11-28 (34 usable, because the last day has no "tomorrow") |
| Columns | 10 |
| Files | `chattogram_daily_main.csv`, `chattogram_daily_fresh.csv`, `chattogram_daily_clean.csv` |

## 2. Source

Both parts come from Open-Meteo (https://open-meteo.com), downloaded with `fetch_data.py` (no API key needed):

- Weather: Historical Weather API, `archive-api.open-meteo.com/v1/archive`
  (temperature_2m, relative_humidity_2m, wind_speed_10m, precipitation, surface_pressure)
- Air quality: Air Quality API, `air-quality-api.open-meteo.com/v1/air-quality`
  (pm2_5, pm10, nitrogen_dioxide, ozone)

**Important:** the air-quality values are **modelled** values, not readings from ground sensors in
Chattogram. They come from the Open-Meteo Air Quality API, which for Bangladesh uses the global CAMS
(Copernicus Atmosphere Monitoring Service) atmospheric composition model on a grid of about 45 km.
One grid cell covers a large area around Chattogram, and past values are archived model forecasts.

Licence and attribution: Open-Meteo API data is offered under CC BY 4.0. The free API is for
non-commercial use (this is a university course project). Attribution: "Weather data by
Open-Meteo.com" with a link to https://open-meteo.com/.
Air-quality attribution: Copernicus Atmosphere Monitoring Service (CAMS), via Open-Meteo.
Citation: Zippenfenig, P. (2023). Open-Meteo.com Weather API [Computer software]. Zenodo.
https://doi.org/10.5281/ZENODO.7970649


## 3. How the data was built

1. `fetch_data.py` downloads hourly data in 3-month chunks and joins weather and air quality on the hour.
   It retries on timeouts.
2. Hourly rows are turned into one row per day: **mean** for temperature, humidity, wind, pressure, PM2.5, PM10, NO2
   and ozone; **sum** for rain (total daily rainfall is the meaningful quantity).
3. Days with missing values are dropped.
4. The **fresh** set was downloaded separately, for a period after the main set. It is never used for training,
   tuning or EDA. It is only used for the Fresh-Data Test.

## 4. Columns

| Column | Meaning | Unit |
|---|---|---|
| date | Day | YYYY-MM-DD |
| temp | Mean air temperature at 2 m | °C |
| humidity | Mean relative humidity | % |
| wind | Mean wind speed at 10 m | km/h |
| rain | Total precipitation of the day | mm |
| pressure | Mean surface pressure | hPa |
| pm25 | Mean PM2.5 (particles up to 2.5 micrometres) | µg/m³ |
| pm10 | Mean PM10 (particles up to 10 micrometres) | µg/m³ |
| no2 | Mean nitrogen dioxide | µg/m³ |
| o3 | Mean ozone | µg/m³ |

`eda.py` writes `chattogram_daily_clean.csv` with these extra columns: `category`, `year`, `month`, `dow`
(day name) and `season`.

## 5. Cleaning (done in `eda.py`)

- Duplicate dates would be removed and rows sorted by date. No duplicates were found.
- Rows with negative PM2.5 or humidity outside 0 to 100 would be removed. None were found.
- No missing values in any column. Raw rows: 1,543 (10 columns). Rows after cleaning: 1,543.
- The cleaned file has 15 columns: the 10 original columns plus category, year, month, dow and season.

## 6. Target: AQI category

The category is computed from the day's PM2.5 using these breakpoints (US EPA 24-hour PM2.5, as used in the code;
they match the 2024 EPA update, but verify before citing):

| Category | PM2.5 (µg/m³) |
|---|---|
| Good | up to 9.0 |
| Moderate | above 9.0 to 35.4 |
| Unhealthy for Sensitive | above 35.4 to 55.4 |
| Unhealthy | above 55.4 to 125.4 |
| Very Unhealthy | above 125.4 to 225.4 |
| Hazardous | above 225.4 |

The model predicts the category of the **next day** (`shift(-1)` of PM2.5).

## 7. Splits used for modelling

| Split | Period | Rows |
|---|---|---|
| Train | up to 2025-12-31 | 1,240 |
| Test | 2026-01-01 onward (main set) | 297 |
| Fresh | 2026-10-25 to 2026-11-28 | 34 |

The split is by **time**, not random, because neighbouring days are very similar and a random split would leak
information into the test set.

Test-set category counts: Good 61, Moderate 143, Unhealthy for Sensitive 48, Unhealthy 45.
Moderate is about half of the test days (class imbalance), so macro-F1 is used next to accuracy.

## 8. Known limitations

- **Modelled, not measured:** values may differ from real sensors in Chattogram.
- **One city, daily resolution only.** Results should not be assumed to hold for other cities or for single hours.
- **Rare categories:** only 4 of the 6 categories appear in the 2026 test period. Very Unhealthy and Hazardous are
  not evaluated.
- **Short fresh set:** 34 days. One wrong day changes accuracy by about 3 percentage points.
- **Season shift:** the fresh period is October to November (post-monsoon turning to winter), which can differ from
  the training mix.
- **Coarse resolution:** the air-quality grid is about 45 km, so local differences inside Chattogram
  (near roads or factories) are not captured.
- Open-Meteo may update its model data, so re-running `fetch_data.py` later can give slightly different values.

## 9. Ethical notes

- No personal data is used.
- Predictions and the health advice on the website are general information, not medical advice.
- A wrong "lower" prediction (for example "Moderate" on a day that was Unhealthy for Sensitive groups) can give false
  reassurance. This is discussed on the Model Card page.

## 10. How to reproduce

```
python fetch_data.py
python eda.py
python train_model.py
```
