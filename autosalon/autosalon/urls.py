"""Корневая конфигурация URL проекта «Автосалон».

Маршруты распределяются между приложениями:
  * core  — главная страница и статистика;
  * cars  — каталог автомобилей и оформление продажи.

Итоговые адреса (вариант № 2):
  /                    — главная;
  /stats/              — статистика;
  /cars/               — каталог (фильтр по марке через ?brand=);
  /cars/<int:pk>/      — карточка автомобиля;
  /sales/create/       — оформление продажи (POST).
"""
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

urlpatterns = [
    path('admin/', admin.site.urls),
    path('', include('core.urls')),
    path('', include('cars.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
