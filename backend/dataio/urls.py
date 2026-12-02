from django.urls import path

from .views import ExportView, ImportView, TemplateView

urlpatterns = [
    path("import/<str:resource>/", ImportView.as_view()),
    path("import/<str:resource>/template/", TemplateView.as_view()),
    path("export/<str:resource>/", ExportView.as_view()),
]
