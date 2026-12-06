"""Маршруты приложения core."""
from django.urls import path

from .views import HomeView, StatsView

app_name = 'core'

urlpatterns = [
    path('', HomeView.as_view(), name='home'),
    path('stats/', StatsView.as_view(), name='stats'),
]
