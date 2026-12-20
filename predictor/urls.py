from django.urls import path

from . import views, views_extra

app_name = "predictor"
urlpatterns = [
    path("", views.predict_view, name="predict"),
    path("batch/", views.batch_view, name="batch"),
    path("batch/template.csv", views.template_csv, name="template_csv"),
    path("batch/<int:pk>/", views.batch_detail, name="batch_detail"),
    path("batch/<int:pk>/download/", views.batch_download, name="batch_download"),
    path("history/", views.history_view, name="history"),
    path("live/", views_extra.live_predict, name="live"),
    path("model-card/", views_extra.model_card, name="model_card"),
]
