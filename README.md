# Chattogram AQI Predictor (CSE 466 project)

Predicts **tomorrow's AQI category** for Chattogram from today's pollution and weather readings,
and tells the story of the data in a Django website.

## Run in under 15 minutes
```bash
python -m venv venv
venv\Scripts\activate            # Windows  (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env           # Mac/Linux: cp .env.example .env
python fetch_data.py             # downloads data (needs internet)
python eda.py                    # cleans data, makes charts
python train_model.py            # trains and saves aqi_model.joblib
python manage.py migrate
python manage.py load_data       # loads the clean CSV into the database
python manage.py createsuperuser
python manage.py runserver
```
Open http://127.0.0.1:8000

## Apps
- `accounts`: registration, login, roles (user / analyst)
- `analysis`: Data Story pages and chart APIs
- `predictor`: prediction form, CSV batch, history, model card, `ml/` model code

## Data note
Air-quality values come from Open-Meteo (CAMS atmospheric model), not ground sensors.

## Credits / AI use
List every borrowed source here and every AI chat in the AI Usage Log.
