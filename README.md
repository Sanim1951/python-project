# Chattogram AQI Predictor (CSE 466 project)

A Django website that predicts **tomorrow's AQI category** for Chattogram from today's pollution and weather
readings, and tells the story of the data with interactive charts.

Author: Iftekhar Saimum Sanim (ID 233008512), solo project.

## Quick start (about 10 minutes)

The data and the trained model are already in the repository, so you do not need to download or train anything.

```bash
python -m venv venv
venv\Scripts\activate            # Windows cmd.  Git Bash: source venv/Scripts/activate.  Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
copy .env.example .env           # Git Bash / Mac / Linux: cp .env.example .env
python manage.py migrate
python manage.py load_data       # loads chattogram_daily_clean.csv into the database
python manage.py createsuperuser
python manage.py runserver
```

Open http://127.0.0.1:8000

Run the tests with `python manage.py test` (6 tests).

## Optional: rebuild the data and the model

```bash
python fetch_data.py             # downloads data from Open-Meteo (needs internet, a few minutes)
python eda.py                    # cleans the data, prints the EDA answers, makes charts in charts/
python train_model.py            # tunes models, saves aqi_model.joblib and model_meta.json
```

Package versions are pinned in `requirements.txt` because the saved model only loads with the same scikit-learn
version. If you see a version error, run `python train_model.py` to rebuild the model.

## Pages

| URL | What it shows |
|---|---|
| `/analysis/` | Data Story: 7 charts (3 with a year filter) and my interpretation |
| `/predict/` | Prediction form with validation (login needed) |
| `/predict/batch/` | CSV batch prediction with a downloadable result. Try `fresh_demo.csv` |
| `/predict/history/` | Prediction history with search and filters |
| `/predict/live/` | Live prediction from the latest Open-Meteo data |
| `/predict/model-card/` | What the model does, test and fresh-data results, limitations |
| `/admin/` | Admin panel (use the superuser) |

## Roles

Register users at `/accounts/register/`. Everyone starts as a normal user, who sees only their own predictions.
In `/admin/` open **User profiles** and set a user's role to **analyst** to let them see all predictions.

## Apps

- `accounts`: registration, login, roles (user / analyst)
- `analysis`: Data Story page, chart data endpoints, `load_data` command
- `predictor`: prediction form, CSV batch, history, model card, live prediction, tests, `ml/` model code

## Results (see the Model Card page and results.txt)

| | Test set (297 days) | Fresh data (34 days) |
|---|---|---|
| Random Forest (accuracy / macro-F1) | 0.795 / 0.741 | 0.559 / 0.390 |
| Baseline "tomorrow = today" | 0.771 / 0.743 | 0.588 / 0.572 |

The model is not clearly better than the simple baseline, because PM2.5 changes little from one day to the next.

## Documentation

- `DATA_CARD.md`: data source, columns, cleaning, limitations
- Model Card page in the website

## Data note

Air-quality values are **modelled** (CAMS via Open-Meteo, about 45 km grid), not ground-sensor readings.
Weather data by Open-Meteo.com (CC BY 4.0). Air quality: Copernicus Atmosphere Monitoring Service (CAMS).

## Credits and AI use

Starter code and drafts (scripts, Django apps, templates, text drafts) were produced with AI help (Claude).
I reviewed, ran, tested and adapted them, and I can explain them. Every AI chat is listed in the AI Usage Log.
Other sources: Open-Meteo documentation, Django and scikit-learn documentation.