import time

from rest_framework.permissions import BasePermission, SAFE_METHODS

from shop.models import Profile


def is_manager(user):
    if not user or not user.is_authenticated or user.is_superuser:
        return False
    profile = getattr(user, 'profile', None)
    return bool(profile and profile.role == Profile.Role.manager)


class IsAdminOrManager(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return bool(request.user.is_superuser or is_manager(request.user))


class AdminWrites(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        return bool(request.user.is_superuser)


class CatalogManagerWrites(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        if request.method in SAFE_METHODS:
            return True
        if request.method == 'DELETE':
            return bool(request.user.is_superuser)
        return bool(request.user.is_superuser or is_manager(request.user))


class OrderEditor(BasePermission):
    def has_permission(self, request, view):
        if not request.user or not request.user.is_authenticated:
            return False
        return bool(request.user.is_superuser or is_manager(request.user))

    def has_object_permission(self, request, view, obj):
        if request.user.is_superuser:
            return True
        return is_manager(request.user) and obj.manager_id == request.user.id


class TotpRequired(BasePermission):
    message = 'Вы не прошли двойную аутентификацию или её время истекло.'

    def has_permission(self, request, view):
        if request.method not in ('PUT', 'PATCH'):
            return True
        if not request.user or not request.user.is_authenticated:
            return False
        totp_timeout = request.session.get('totp_timeout', 0)
        return bool(request.session.get('totp_activated', False) and totp_timeout > time.time())
