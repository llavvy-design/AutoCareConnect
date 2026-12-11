
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path


def api_home(request):
    return JsonResponse({
        "success": True,
        "message": "Welcome to AutoCare Connect API!",
        "project": "AutoCare Connect",
        "status": "Backend is running",
        "version": "1.0.0"
    })


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", api_home, name="api-home"),
    path("api/accounts/", include("accounts.urls")),
    path("api/vehicles/", include("vehicles.urls")),
    path("api/services/", include("services.urls")),
    path("api/bookings/", include("bookings.urls")),
    path("api/payments/", include("payments.urls")),
    path("api/contact/", include("contact.urls")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
