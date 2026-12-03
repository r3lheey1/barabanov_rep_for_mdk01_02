"""Маршруты приложения cars.

Подключается в корневом urls.py без префикса, поэтому адреса совпадают
с таблицей маршрутов варианта № 2.
"""
from django.urls import path

from .views import CarDetailView, CarListView, SaleCreateView

app_name = 'cars'

urlpatterns = [
    path('cars/', CarListView.as_view(), name='car_list'),
    path('cars/<int:pk>/', CarDetailView.as_view(), name='car_detail'),
    path('sales/create/', SaleCreateView.as_view(), name='sale_create'),
]
