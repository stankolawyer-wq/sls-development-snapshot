from functools import wraps

from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied


def user_can_use_ai(user) -> bool:
    if not getattr(user, "is_authenticated", False):
        return False
    if getattr(user, "is_superuser", False):
        return True
    permission = getattr(settings, "SLS_AI_USE_PERMISSION", "sls_ai_core.use_ai_core")
    return user.has_perm(permission) or getattr(user, "is_staff", False)


def user_can_admin_ai(user) -> bool:
    if not getattr(user, "is_authenticated", False):
        return False
    return getattr(user, "is_superuser", False) or user.has_perm(
        "sls_ai_core.change_aiproviderprofile"
    )


def ai_user_required(view_func):
    @login_required
    @wraps(view_func)
    def wrapper(request, *args, **kwargs):
        if not user_can_use_ai(request.user):
            raise PermissionDenied("Немає доступу до SLS AI Core.")
        return view_func(request, *args, **kwargs)
    return wrapper
