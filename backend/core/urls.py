from django.contrib import admin
from django.urls import include, path
from rest_framework_simplejwt.views import TokenRefreshView

from users.views import LoginView

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/auth/", include("users.urls")),
    path("api/leads/", include("leads.urls")),
    path("api/", include("crm.urls")),
    path("api/", include("dataio.urls")),
    path("api/ai/", include("ai.urls")),
    path("api/billing/", include("billing.urls")),
    path("api/dashboard/", include("dashboard.urls")),
    path("api/token/", LoginView.as_view()),
    path("api/token/refresh/", TokenRefreshView.as_view()),
]
