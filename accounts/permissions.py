from .models import UserProfile


def is_analyst(user):
    """Analysts (and superusers) can see all users' predictions."""
    if not user.is_authenticated:
        return False
    if user.is_superuser:
        return True
    profile = getattr(user, "profile", None)
    return bool(profile and profile.role == UserProfile.ROLE_ANALYST)
