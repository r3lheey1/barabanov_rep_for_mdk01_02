"""Маршруты приложения cars.

Подключается в корневом urls.py без префикса, поэтому адреса совпадают
с таблицей маршрутов варианта № 2.
"""
from django.urls import path

from .views import (
    CarDeleteView,
    CarDetailView,
    CarListView,
    CarUpdateView,
    SaleCreateView,
)

app_name = 'cars'

urlpatterns = [
    path('cars/', CarListView.as_view(), name='car_list'),
    path('cars/<int:pk>/', CarDetailView.as_view(), name='car_detail'),
    path('cars/<int:pk>/edit/', CarUpdateView.as_view(), name='car_update'),
    path('cars/<int:pk>/delete/', CarDeleteView.as_view(), name='car_delete'),
    path('sales/create/', SaleCreateView.as_view(), name='sale_create'),
]
