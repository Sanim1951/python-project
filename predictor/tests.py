import datetime

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from accounts.models import UserProfile
from .ml.predictor import AQIPredictor, InputError, ModelNotReady
from .models import Prediction

VALID = dict(date="2026-11-05", pm25=45, pm10=70, no2=20, o3=50, temp=26, humidity=70, wind=8,
             rain=0, pressure=1010, pm25_lag1=40, pm25_lag2=38, pm25_avg7=42)


def model_available():
    try:
        AQIPredictor.load()
        return True
    except ModelNotReady:
        return False


class AccessTests(TestCase):
    def test_predict_page_requires_login(self):
        resp = self.client.get(reverse("predictor:predict"))
        self.assertEqual(resp.status_code, 302)
        self.assertIn("/accounts/login/", resp["Location"])

    def test_profile_created_for_new_user(self):
        u = User.objects.create_user("ali", password="pw12345678")
        self.assertEqual(u.profile.role, UserProfile.ROLE_USER)

    def test_user_cannot_see_others_predictions(self):
        a = User.objects.create_user("a", password="pw12345678")
        b = User.objects.create_user("b", password="pw12345678")
        Prediction.objects.create(user=b, input_data={}, predicted_category="Good",
                                  confidence=0.9, model_version="t")
        self.client.login(username="a", password="pw12345678")
        resp = self.client.get(reverse("predictor:history"))
        self.assertEqual(len(resp.context["page"]), 0)


class ValidationTests(TestCase):
    def test_negative_pm25_rejected(self):
        data = dict(VALID, pm25=-5, date=datetime.date(2026, 11, 5))
        with self.assertRaises(InputError):
            AQIPredictor.predict_one(data)

    def test_prediction_saved_through_form(self):
        if not model_available():
            self.skipTest("model files not present")
        User.objects.create_user("u", password="pw12345678")
        self.client.login(username="u", password="pw12345678")
        resp = self.client.post(reverse("predictor:predict"), VALID)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(Prediction.objects.count(), 1)

    def test_bad_form_value_not_saved(self):
        User.objects.create_user("u", password="pw12345678")
        self.client.login(username="u", password="pw12345678")
        self.client.post(reverse("predictor:predict"), dict(VALID, humidity=150))
        self.assertEqual(Prediction.objects.count(), 0)
