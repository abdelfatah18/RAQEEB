from django.urls import path

from .views import CheckoutView, MockConfirmView, PaymobWebhookView, PlansView, SubscriptionView

urlpatterns = [
    path("plans/", PlansView.as_view()),
    path("subscription/", SubscriptionView.as_view()),
    path("checkout/", CheckoutView.as_view()),
    path("mock-confirm/", MockConfirmView.as_view()),
    path("paymob/webhook/", PaymobWebhookView.as_view()),
]
