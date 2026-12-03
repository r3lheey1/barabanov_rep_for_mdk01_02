"""Настройка админ-панели для моделей автосалона.

Полная кастомизация админки относится к ПЗ № 9-10; здесь выполнена
базовая регистрация моделей с удобными списками и фильтрами.
"""
from django.contrib import admin
from django.utils.html import format_html

from .models import Brand, Car, Customer, Sale


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    list_display = ('name', 'country', 'founded_year', 'cars_count')
    search_fields = ('name', 'country')
    list_filter = ('country',)
    ordering = ('name',)

    @admin.display(description='Автомобилей')
    def cars_count(self, obj):
        return obj.cars.count()


@admin.register(Car)
class CarAdmin(admin.ModelAdmin):
    list_display = ('brand', 'model', 'year', 'color', 'price', 'status', 'vin')
    list_filter = ('status', 'brand', 'year')
    search_fields = ('model', 'vin', 'brand__name')
    list_select_related = ('brand',)
    list_per_page = 20
    autocomplete_fields = ('brand',)
    fieldsets = (
        ('Основное', {'fields': ('brand', 'model', 'year', 'color')}),
        ('Учёт', {'fields': ('vin', 'mileage', 'price', 'status')}),
        ('Описание', {'fields': ('description',)}),
    )


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ('full_name', 'passport', 'phone', 'email', 'sales_count')
    search_fields = ('full_name', 'passport', 'phone')
    ordering = ('full_name',)

    @admin.display(description='Покупок')
    def sales_count(self, obj):
        return obj.sales.count()


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    list_display = ('car', 'customer', 'date', 'amount', 'manager', 'colored_amount')
    list_filter = ('date', 'manager')
    search_fields = ('car__model', 'customer__full_name', 'manager')
    list_select_related = ('car__brand', 'customer')
    autocomplete_fields = ('car', 'customer')
    date_hierarchy = 'date'

    @admin.display(description='Сумма')
    def colored_amount(self, obj):
        return format_html('<b style="color:#198754">{}</b>', f'{obj.amount:,.0f} ₽')
