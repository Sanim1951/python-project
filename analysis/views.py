import calendar

from django.db.models import Avg, Count, Q
from django.http import Http404, JsonResponse
from django.shortcuts import render

from predictor.ml.features import CATEGORIES

from .models import AirQualityRecord

SEASON_ORDER = ["Winter", "Pre-monsoon", "Monsoon", "Post-monsoon"]
WHO_DAILY_GUIDELINE = 15  # µg/m³ PM2.5, 24-hour


def _records(request):
    """All records, or one year if ?year=YYYY is given (invalid values are ignored)."""
    qs = AirQualityRecord.objects.all()
    year = request.GET.get("year", "")
    if year.isdigit():
        qs = qs.filter(year=int(year))
    return qs


def story(request):
    qs = AirQualityRecord.objects.all()
    total = qs.count()
    ctx = {
        "years": list(qs.values_list("year", flat=True).distinct().order_by("year")),
        "total": total,
        "avg": qs.aggregate(a=Avg("pm25"))["a"] if total else None,
        "above_who": round(100 * qs.filter(pm25__gt=WHO_DAILY_GUIDELINE).count() / total, 1) if total else None,
    }
    return render(request, "analysis/story.html", ctx)


def api_yearly(request):
    rows = AirQualityRecord.objects.values("year").annotate(avg=Avg("pm25")).order_by("year")
    x = [r["year"] for r in rows]
    y = [round(r["avg"], 1) for r in rows]
    if not y:
        raise Http404
    hi = x[y.index(max(y))]
    return JsonResponse({"x": x, "y": y, "insight": f"{hi} had the highest average PM2.5 ({max(y)} µg/m³)"})


def api_monthly(request):
    rows = _records(request).values("month").annotate(avg=Avg("pm25")).order_by("month")
    x = [calendar.month_abbr[r["month"]] for r in rows]
    y = [round(r["avg"], 1) for r in rows]
    if not y:
        raise Http404
    return JsonResponse({"x": x, "y": y, "insight":
                         f"PM2.5 peaks in {x[y.index(max(y))]} ({max(y)}) and is lowest in {x[y.index(min(y))]} ({min(y)})"})


def api_season(request):
    data = {r["season"]: round(r["avg"], 1) for r in
            _records(request).values("season").annotate(avg=Avg("pm25"))}
    x = [s for s in SEASON_ORDER if s in data]
    y = [data[s] for s in x]
    if not y:
        raise Http404
    ratio = f"{data['Winter'] / data['Monsoon']:.1f}" if "Winter" in data and data.get("Monsoon") else "?"
    return JsonResponse({"x": x, "y": y, "insight": f"Winter air is about {ratio}x more polluted than monsoon air"})


def api_category(request):
    qs = _records(request)
    total = qs.count()
    if not total:
        raise Http404
    counts = {r["category"]: r["n"] for r in qs.values("category").annotate(n=Count("id"))}
    x = [c for c in CATEGORIES if c in counts]
    y = [round(100 * counts[c] / total, 1) for c in x]
    top = x[y.index(max(y))]
    return JsonResponse({"x": x, "y": y, "insight": f"{top} is the most common category ({max(y)}% of days)"})


def api_wind(request):
    qs = _records(request).order_by("?")[:600]   # random sample keeps the scatter light
    pts = list(qs.values_list("wind", "pm25"))
    if len(pts) < 3:
        raise Http404
    n = len(pts)
    mx = sum(p[0] for p in pts) / n
    my = sum(p[1] for p in pts) / n
    cov = sum((p[0] - mx) * (p[1] - my) for p in pts)
    vx = sum((p[0] - mx) ** 2 for p in pts)
    vy = sum((p[1] - my) ** 2 for p in pts)
    r = cov / (vx * vy) ** 0.5 if vx and vy else 0
    direction = "lower" if r < 0 else "higher"
    return JsonResponse({"x": [p[0] for p in pts], "y": [p[1] for p in pts],
                         "insight": f"Windier days tend to have {direction} PM2.5 (correlation {r:.2f})"})


def api_rain(request):
    agg = _records(request).aggregate(
        rainy=Avg("pm25", filter=Q(rain__gt=1)), dry=Avg("pm25", filter=Q(rain__lte=1)))
    if agg["rainy"] is None or agg["dry"] is None:
        raise Http404
    rainy, dry = round(agg["rainy"], 1), round(agg["dry"], 1)
    word = "cuts" if rainy < dry else "does not cut"
    return JsonResponse({"x": ["Dry day (≤1 mm)", "Rainy day (>1 mm)"], "y": [dry, rainy],
                         "insight": f"Rain {word} PM2.5: {rainy} on rainy days vs {dry} on dry days"})


def api_timeseries(request):
    rows = list(_records(request).values_list("date", "pm25"))
    if not rows:
        raise Http404
    return JsonResponse({"x": [d.isoformat() for d, _ in rows], "y": [round(v, 1) for _, v in rows],
                         "who": WHO_DAILY_GUIDELINE,
                         "insight": f"Daily PM2.5, {len(rows)} days (dashed line = WHO guideline {WHO_DAILY_GUIDELINE})"})
