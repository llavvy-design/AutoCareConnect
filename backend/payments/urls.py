from django.urls import path

from .views import (
    CustomerPaymentDetailView,
    CustomerPaymentListView,
    CustomerPaymentStatusView,
    MpesaCallbackView,
    StartSTKPushView,
    WorkshopPaymentListView,
    SandboxPaymentDemoView,
)

urlpatterns = [
    path("", CustomerPaymentListView.as_view(), name="customer-payment-list"),
    path("stk-push/", StartSTKPushView.as_view(), name="stk-push"),
    path("callback/", MpesaCallbackView.as_view(), name="mpesa-callback"),
    path("workshop/", WorkshopPaymentListView.as_view(), name="workshop-payment-list"),
    path("<int:pk>/status/", CustomerPaymentStatusView.as_view(), name="customer-payment-status"),
    path("<int:pk>/", CustomerPaymentDetailView.as_view(), name="customer-payment-detail"),
    path("demo-callback/", SandboxPaymentDemoView.as_view(), name="mpesa-demo-callback"),
]
