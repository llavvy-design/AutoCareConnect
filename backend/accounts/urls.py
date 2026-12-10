
from django.urls import path

from .views import (
    CurrentCustomerView,
    LoginView,
    RefreshTokenView,
    RegisterView,
    WorkshopLoginView,
)
from .profile_views import (
    CustomerChangePasswordView,
    CustomerProfilePhotoView,
    CustomerProfileView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="customer-register"),
    path("login/", LoginView.as_view(), name="customer-login"),
    path("workshop/login/", WorkshopLoginView.as_view(), name="workshop-login"),
    path("token/refresh/", RefreshTokenView.as_view(), name="token-refresh"),
    path("me/", CurrentCustomerView.as_view(), name="current-customer"),
    path("profile/", CustomerProfileView.as_view(), name="customer-profile"),
    path("profile/photo/", CustomerProfilePhotoView.as_view(), name="customer-profile-photo"),
    path("profile/password/", CustomerChangePasswordView.as_view(), name="customer-change-password"),
]
