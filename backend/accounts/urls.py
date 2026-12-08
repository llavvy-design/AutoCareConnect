
from django.urls import path

from .views import (
    CurrentCustomerView,
    LoginView,
    RefreshTokenView,
    RegisterView,
    WorkshopLoginView,
)

urlpatterns = [
    path("register/", RegisterView.as_view(), name="customer-register"),
    path("login/", LoginView.as_view(), name="customer-login"),
    path("workshop/login/", WorkshopLoginView.as_view(), name="workshop-login"),
    path("token/refresh/", RefreshTokenView.as_view(), name="token-refresh"),
    path("me/", CurrentCustomerView.as_view(), name="current-customer"),
]
