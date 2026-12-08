
from rest_framework.permissions import BasePermission


class IsWorkshopStaff(BasePermission):
    message = "You do not have permission to access the workshop portal."

    def has_permission(self, request, view):
        user = request.user

        if not user or not user.is_authenticated:
            return False

        return (
            user.is_superuser
            or user.groups.filter(name="Workshop Staff").exists()
        )
