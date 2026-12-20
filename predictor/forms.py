from django import forms

from .ml.predictor import RANGES

LABELS = {
    "pm25": "PM2.5 today (µg/m³, daily mean)",
    "pm10": "PM10 today (µg/m³)",
    "no2": "Nitrogen dioxide today (µg/m³)",
    "o3": "Ozone today (µg/m³)",
    "temp": "Temperature today (°C)",
    "humidity": "Relative humidity today (%)",
    "wind": "Wind speed today (km/h)",
    "rain": "Total rain today (mm)",
    "pressure": "Surface pressure today (hPa)",
    "pm25_lag1": "PM2.5 yesterday (µg/m³)",
    "pm25_lag2": "PM2.5 two days ago (µg/m³)",
    "pm25_avg7": "Average PM2.5 of the last 7 days incl. today (µg/m³)",
}


class PredictionForm(forms.Form):
    date = forms.DateField(label="Today's date", widget=forms.DateInput(attrs={"type": "date"}))

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for name, label in LABELS.items():
            lo, hi = RANGES[name]
            self.fields[name] = forms.FloatField(label=label, min_value=lo, max_value=hi,
                                                 help_text=f"Allowed range: {lo} to {hi}")


class BatchUploadForm(forms.Form):
    file = forms.FileField(label="Daily data CSV")

    def clean_file(self):
        f = self.cleaned_data["file"]
        if not f.name.lower().endswith(".csv"):
            raise forms.ValidationError("Please upload a .csv file.")
        if f.size > 2 * 1024 * 1024:
            raise forms.ValidationError("File is too large (max 2 MB).")
        return f
