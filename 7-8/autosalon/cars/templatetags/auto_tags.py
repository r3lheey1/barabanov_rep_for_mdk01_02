"""Пользовательские теги и фильтры шаблонов (ПЗ № 7-8, часть 2).

Содержит обязательный набор:
  * simple_tag   total_cars / total_sales  — возвращают число;
  * inclusion_tag show_popular_cars        — рендерит отдельный шаблон;
  * filter        currency / mileage_label — преобразуют значение.

Используются минимум в двух шаблонах: cars/car_list.html, cars/car_detail.html,
core/home.html, core/stats.html.
"""
from django import template
from django.db.models import Count

from cars.models import Brand, Car, Sale

register = template.Library()


@register.simple_tag
def total_cars():
    """Общее количество автомобилей в каталоге."""
    return Car.objects.count()


@register.simple_tag
def total_sales():
    """Количество оформленных продаж."""
    return Sale.objects.count()


@register.simple_tag
def total_brands():
    """Количество марок в каталоге."""
    return Brand.objects.annotate(cars_count=Count('cars')).filter(
        cars_count__gt=0
    ).count()


@register.inclusion_tag('cars/_popular_cars.html')
def show_popular_cars(limit=4):
    """Боковая панель «Топ по цене» (inclusion tag)."""
    cars = (
        Car.objects.filter(status=Car.Status.IN_STOCK)
        .select_related('brand')
        .order_by('-price')[:limit]
    )
    return {'popular_cars': cars}


@register.filter
def currency(value):
    """Форматирование суммы: 1250000 → «1 250 000 ₽»."""
    if value is None or value == '':
        return '—'
    try:
        number = float(value)
    except (TypeError, ValueError):
        return value
    return f'{number:,.0f}'.replace(',', ' ') + ' ₽'


@register.filter
def mileage_label(value):
    """Пробег: 0 → «Новый», 45000 → «45 000 км»."""
    if not value:
        return 'Новый'
    return f'{int(value):,}'.replace(',', ' ') + ' км'


@register.filter
def status_class(value):
    """CSS-класс бейджа под статус автомобиля."""
    return 'success' if value == Car.Status.IN_STOCK else 'secondary'
