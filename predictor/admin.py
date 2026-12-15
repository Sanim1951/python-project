from django.contrib import admin

from .models import BatchJob, Prediction


@admin.register(Prediction)
class PredictionAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "predicted_category", "confidence", "source",
                    "model_version", "created_at")
    list_filter = ("predicted_category", "source", "model_version", "created_at")
    search_fields = ("user__username", "predicted_category", "model_version")
    date_hierarchy = "created_at"
    readonly_fields = ("created_at",)
    list_select_related = ("user",)


@admin.register(BatchJob)
class BatchJobAdmin(admin.ModelAdmin):
    list_display = ("id", "user", "original_name", "row_count", "accuracy", "model_version", "created_at")
    list_filter = ("model_version", "created_at")
    search_fields = ("user__username", "original_name")
