import csv
import io
from datetime import date, timedelta

import pandas as pd
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.files.base import ContentFile
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import FileResponse, Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.dateparse import parse_date

from accounts.permissions import is_analyst

from .forms import BatchUploadForm, PredictionForm
from .ml.features import BASE_COLUMNS, CATEGORIES
from .ml.predictor import AQIPredictor, InputError, ModelNotReady
from .models import BatchJob, Prediction


@login_required
def predict_view(request):
    result = None
    form = PredictionForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        data = form.cleaned_data
        try:
            result = AQIPredictor.predict_one(data)
        except (InputError, ModelNotReady) as exc:
            form.add_error(None, str(exc))
        else:
            saved = {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in data.items()}
            Prediction.objects.create(
                user=request.user, source="form", input_data=saved,
                predicted_category=result["category"], confidence=result["confidence"],
                model_version=AQIPredictor.version())
    return render(request, "predictor/predict.html", {"form": form, "result": result})


@login_required
def batch_view(request):
    form = BatchUploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        upload = form.cleaned_data["file"]
        try:
            df = pd.read_csv(upload)
        except ValueError:      # ParserError, EmptyDataError, UnicodeDecodeError are all ValueErrors
            form.add_error("file", "Could not read this file as a CSV.")
        else:
            try:
                table, accuracy = AQIPredictor.predict_dataframe(df)
            except (InputError, ModelNotReady) as exc:
                form.add_error("file", str(exc))
            else:
                version = AQIPredictor.version()
                job = BatchJob(user=request.user, original_name=upload.name[:255],
                               row_count=len(table), accuracy=accuracy, model_version=version)
                fname = f"result_{request.user.id}_{timezone.now():%Y%m%d_%H%M%S}.csv"
                job.result_file.save(fname, ContentFile(table.to_csv(index=False, lineterminator="\n").encode("utf-8")), save=True)
                Prediction.objects.bulk_create([
                    Prediction(user=request.user, batch=job, source="batch",
                               input_data={c: r[c] for c in BASE_COLUMNS},
                               predicted_category=r["predicted_next_day_category"],
                               confidence=float(r["confidence"]), model_version=version)
                    for r in table.to_dict("records")])
                messages.success(request, f"Predicted {len(table)} rows.")
                return redirect("predictor:batch_detail", pk=job.pk)
    jobs = BatchJob.objects.filter(user=request.user)[:10]
    return render(request, "predictor/batch.html", {"form": form, "jobs": jobs, "columns": BASE_COLUMNS})


def _get_job(request, pk):
    job = get_object_or_404(BatchJob, pk=pk)
    if job.user_id != request.user.id and not is_analyst(request.user):
        raise Http404("No such batch")   # hide other people's jobs
    return job


@login_required
def batch_detail(request, pk):
    job = _get_job(request, pk)
    return render(request, "predictor/batch_detail.html",
                  {"job": job, "preds": job.predictions.order_by("id")[:200]})


@login_required
def batch_download(request, pk):
    job = _get_job(request, pk)
    return FileResponse(job.result_file.open("rb"), as_attachment=True,
                        filename=f"aqi_predictions_{job.pk}.csv")


@login_required
def template_csv(request):
    """A ready-to-fill example file with 8 consecutive days."""
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(BASE_COLUMNS)
    start = date(2026, 11, 1)
    for i in range(8):
        w.writerow([(start + timedelta(days=i)).isoformat(), 30 + i, 55 + i, 20, 60,
                    26, 70, 8, 0, 1008])
    resp = HttpResponse(buf.getvalue(), content_type="text/csv")
    resp["Content-Disposition"] = 'attachment; filename="aqi_template.csv"'
    return resp


@login_required
def history_view(request):
    analyst = is_analyst(request.user)
    qs = Prediction.objects.select_related("user", "batch")
    if not analyst:
        qs = qs.filter(user=request.user)       # normal users only ever see their own

    q = request.GET.get("q", "").strip()
    cat = request.GET.get("category", "")
    source = request.GET.get("source", "")
    d_from = parse_date(request.GET.get("from", "") or "")
    d_to = parse_date(request.GET.get("to", "") or "")
    if q:
        qs = qs.filter(Q(predicted_category__icontains=q) | Q(model_version__icontains=q)
                       | Q(user__username__icontains=q))
    if cat in CATEGORIES:
        qs = qs.filter(predicted_category=cat)
    if source in dict(Prediction.SOURCE_CHOICES):
        qs = qs.filter(source=source)
    if d_from:
        qs = qs.filter(created_at__date__gte=d_from)
    if d_to:
        qs = qs.filter(created_at__date__lte=d_to)

    page = Paginator(qs, 20).get_page(request.GET.get("page"))
    params = request.GET.copy()
    params.pop("page", None)
    return render(request, "predictor/history.html", {
        "page": page, "categories": CATEGORIES, "sources": Prediction.SOURCE_CHOICES,
        "analyst": analyst, "querystring": params.urlencode(), "get": request.GET})
