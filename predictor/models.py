from django.conf import settings
from django.db import models


class BatchJob(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="batch_jobs")
    original_name = models.CharField(max_length=255)
    result_file = models.FileField(upload_to="batch_results/")
    row_count = models.PositiveIntegerField(default=0)
    accuracy = models.FloatField(null=True, blank=True)   # only when the file contains the "next day"
    model_version = models.CharField(max_length=30)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"Batch {self.pk} by {self.user} ({self.row_count} rows)"


class Prediction(models.Model):
    SOURCE_CHOICES = [("form", "Form"), ("batch", "CSV batch"), ("live", "Live API")]

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="predictions")
    batch = models.ForeignKey(BatchJob, null=True, blank=True, on_delete=models.CASCADE,
                              related_name="predictions")
    source = models.CharField(max_length=10, choices=SOURCE_CHOICES, default="form")
    input_data = models.JSONField()
    predicted_category = models.CharField(max_length=40)
    confidence = models.FloatField()
    model_version = models.CharField(max_length=30)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at", "-id"]

    def __str__(self):
        return f"{self.predicted_category} ({self.confidence:.0%}) by {self.user}"
