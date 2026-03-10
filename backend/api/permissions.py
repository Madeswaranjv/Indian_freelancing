#permissions.py
from rest_framework.permissions import BasePermission, SAFE_METHODS

def is_client_user(user):
    profile = getattr(user, "profile", None)
    return bool(profile and profile.is_client)

def is_freelancer_user(user):
    profile = getattr(user, "profile", None)
    return bool(profile and profile.is_freelancer)


class IsClientUser(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and is_client_user(request.user))


class IsFreelancerUser(BasePermission):
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and is_freelancer_user(request.user))


class IsOwnerOrReadOnly(BasePermission):
    def has_object_permission(self, request, view, obj):
        from rest_framework.permissions import SAFE_METHODS
        if request.method in SAFE_METHODS:
            return True
        # obj expected to have .client attribute (jobs)
        return getattr(obj, "client", None) == request.user


class IsParticipant(BasePermission):
    def has_object_permission(self, request, view, obj):
        if hasattr(obj, "participants"):
            conv = obj
        else:
            conv = getattr(obj, "conversation", None)
        if conv is None:
            return False
        return request.user in conv.participants.all()
