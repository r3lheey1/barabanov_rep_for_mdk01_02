"""Представления приложения core.

Главная страница и статистика построены на CBV TemplateView: собственной
модели у приложения нет, данные берутся из приложения cars.
"""
from django.db.models import Avg, Count, Q, Sum
from django.views.generic import TemplateView

from cars.models import Brand, Car, Sale


class HomeView(TemplateView):
    """Главная страница автосалона: витрина и ключевые показатели."""

    template_name = 'core/home.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        cars = Car.objects.select_related('brand')
        context['latest_cars'] = (
            cars.filter(status=Car.Status.IN_STOCK).order_by('-created_at')[:3]
        )
        context['brands'] = (
            Brand.objects.annotate(cars_count=Count('cars'))
            .filter(cars_count__gt=0)
            .order_by('-cars_count', 'name')[:6]
        )
        context['kpi'] = {
            'total': cars.count(),
            'in_stock': cars.filter(status=Car.Status.IN_STOCK).count(),
            'sold': cars.filter(status=Car.Status.SOLD).count(),
            'brands': Brand.objects.count(),
        }
        return context


class StatsView(TemplateView):
    """Сводная статистика: парк, продажи, разрезы по маркам."""

    template_name = 'core/stats.html'

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        in_stock = Car.objects.filter(status=Car.Status.IN_STOCK)
        context['total_cars'] = Car.objects.count()
        context['in_stock_count'] = in_stock.count()
        context['sold_count'] = Car.objects.filter(status=Car.Status.SOLD).count()
        context['avg_price'] = in_stock.aggregate(value=Avg('price'))['value'] or 0
        context['revenue'] = Sale.objects.aggregate(value=Sum('amount'))['value'] or 0
        context['brand_rows'] = (
            Brand.objects.annotate(
                cars_count=Count('cars'),
                in_stock_count=Count('cars', filter=Q(cars__status=Car.Status.IN_STOCK)),
                avg_price=Avg('cars__price'),
            )
            .filter(cars_count__gt=0)
            .order_by('-cars_count', 'name')
        )
        context['recent_sales'] = (
            Sale.objects.select_related('car__brand', 'customer')
            .order_by('-date', '-id')[:5]
        )
        return context
