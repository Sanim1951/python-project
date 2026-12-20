from django.urls import path

from . import views

app_name = "analysis"
urlpatterns = [
    path("", views.story, name="story"),
    path("api/yearly/", views.api_yearly, name="api_yearly"),
    path("api/monthly/", views.api_monthly, name="api_monthly"),
    path("api/season/", views.api_season, name="api_season"),
    path("api/category/", views.api_category, name="api_category"),
    path("api/wind/", views.api_wind, name="api_wind"),
    path("api/rain/", views.api_rain, name="api_rain"),
    path("api/timeseries/", views.api_timeseries, name="api_timeseries"),
]
