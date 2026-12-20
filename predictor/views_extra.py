from datetime import date, timedelta

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from analysis.models import AirQualityRecord

from .ml.live import LiveDataError, fetch_recent_daily
from .ml.predictor import AQIPredictor, InputError, ModelNotReady
from .models import Prediction


def model_card(request):
    try:
        meta = AQIPredictor.meta()
    except ModelNotReady as exc:
        messages.error(request, str(exc))
        meta = {}
    return render(request, "predictor/model_card.html", {
        "meta": meta, "records": AirQualityRecord.objects.count(),
        "tests": meta.get("test_results", {})})


@login_required
def live_predict(request):
    """Fetch the latest real data and predict the day after the last complete day."""
    result = None
    if request.method == "POST":
        try:
            daily = fetch_recent_daily()
            table, _ = AQIPredictor.predict_dataframe(daily)
        except (LiveDataError, InputError, ModelNotReady) as exc:
            messages.error(request, str(exc))
        else:
            last = table.iloc[-1]
            based_on = last["date"]
            for_date = (date.fromisoformat(based_on) + timedelta(days=1)).isoformat()
            result = {"based_on": based_on, "for_date": for_date,
                      "category": last["predicted_next_day_category"],
                      "confidence": float(last["confidence"]), "pm25": float(last["pm25"])}
            Prediction.objects.create(
                user=request.user, source="live",
                input_data={c: last[c] for c in table.columns[:10]},
                predicted_category=result["category"], confidence=result["confidence"],
                model_version=AQIPredictor.version())
    return render(request, "predictor/live.html", {"result": result})
