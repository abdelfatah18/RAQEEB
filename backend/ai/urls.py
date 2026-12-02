from django.urls import path

from .views import DraftView, NextStepView, ScoreLeadView, StatusView, SummarizeView

urlpatterns = [
    path("status/", StatusView.as_view()),
    path("score-lead/", ScoreLeadView.as_view()),
    path("summarize/", SummarizeView.as_view()),
    path("next-step/", NextStepView.as_view()),
    path("draft/", DraftView.as_view()),
]
