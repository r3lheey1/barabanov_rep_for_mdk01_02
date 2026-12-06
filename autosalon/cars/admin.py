"""Настройка админ-панели автосалона (ПЗ № 9-10).

Для каждой модели заданы списки, фильтры и поиск; для главной модели
«Автомобиль» дополнительно настроены группировка полей (fieldsets),
поле только для чтения (readonly_fields) и пользовательские действия
(@admin.action) с уведомлением через messages.
"""
from django.contrib import admin, messages
from django.db.models import Count
from django.utils.html import format_html

from .models import Brand, Car, Customer, Sale


@admin.register(Brand)
class BrandAdmin(admin.ModelAdmin):
    """Марки автомобилей."""

    list_display = ('name', 'country', 'founded_year', 'cars_count')
    list_display_links = ('name',)
    list_filter = ('country',)
    search_fields = ('name', 'country', 'description')
    ordering = ('name',)
    list_per_page = 20

    def get_queryset(self, request):
        # Аннотация вместо отдельного запроса на каждую строку (проблема N+1).
        return super().get_queryset(request).annotate(cars_total=Count('cars'))

    @admin.display(description='Автомобилей', ordering='cars_total')
    def cars_count(self, obj):
        return obj.cars_total


@admin.register(Car)
class CarAdmin(admin.ModelAdmin):
    """Автомобили каталога — главная модель с расширенной настройкой."""

    # Колонки списка: поля связанных моделей указываются через «__».
    list_display = (
        'id', 'brand', 'model', 'brand__country', 'year',
        'price_display', 'status', 'sale_customer', 'created_at',
    )
    list_display_links = ('id', 'model')
    # Минимум два фильтра: статус, марка (FK) и дата добавления.
    list_filter = ('status', 'brand', 'created_at')
    search_fields = ('model', 'vin', 'description', 'brand__name')
    ordering = ('-created_at',)
    date_hierarchy = 'created_at'
    list_select_related = ('brand',)
    list_per_page = 15
    autocomplete_fields = ('brand',)
    # Поле заполняется автоматически, поэтому только для чтения.
    readonly_fields = ('created_at',)
    actions = ('mark_in_stock', 'archive_cars')

    fieldsets = (
        ('Основные сведения', {
            'fields': ('brand', 'model', 'year', 'color'),
        }),
        ('Учётные данные', {
            'fields': ('vin', 'mileage', 'price', 'status'),
        }),
        ('Описание', {
            'fields': ('description',),
            'classes': ('wide',),
        }),
        ('Служебная информация', {
            'fields': ('created_at',),
            'classes': ('collapse',),
            'description': 'Заполняется автоматически при создании записи.',
        }),
    )

    @admin.display(description='Цена, ₽', ordering='price')
    def price_display(self, obj):
        price = f'{obj.price:,.0f}'.replace(',', ' ')
        return format_html('<b>{}</b>', price)

    @admin.display(description='Клиент', ordering='sale__customer__full_name')
    def sale_customer(self, obj):
        sale = getattr(obj, 'sale', None)
        return sale.customer.full_name if sale else '—'

    @admin.action(description='Вернуть выбранные автомобили в наличие')
    def mark_in_stock(self, request, queryset):
        updated = queryset.update(status=Car.Status.IN_STOCK)
        self.message_user(
            request,
            f'Возвращено в наличие: {updated} автомобилей.',
            messages.SUCCESS,
        )

    @admin.action(description='Архивировать: отметить как проданные')
    def archive_cars(self, request, queryset):
        updated = queryset.update(status=Car.Status.SOLD)
        self.message_user(
            request,
            f'Отмечено как проданные: {updated} автомобилей.',
            messages.SUCCESS,
        )


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    """Клиенты автосалона."""

    list_display = ('full_name', 'passport', 'phone', 'email', 'sales_count')
    list_filter = ('created_at',)
    search_fields = ('full_name', 'passport', 'phone', 'email')
    ordering = ('full_name',)
    readonly_fields = ('created_at',)
    fieldsets = (
        ('Контактные данные', {
            'fields': ('full_name', 'passport', 'phone', 'email'),
        }),
        ('Служебная информация', {
            'fields': ('created_at',),
            'classes': ('collapse',),
        }),
    )

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(sales_total=Count('sales'))

    @admin.display(description='Покупок', ordering='sales_total')
    def sales_count(self, obj):
        return obj.sales_total


@admin.register(Sale)
class SaleAdmin(admin.ModelAdmin):
    """Продажи автомобилей."""

    list_display = (
        'id', 'car', 'car__brand__country', 'customer',
        'date', 'colored_amount', 'manager',
    )
    list_filter = ('date', 'manager', 'car__brand')
    search_fields = ('car__model', 'car__vin', 'customer__full_name', 'manager')
    ordering = ('-date', '-id')
    date_hierarchy = 'date'
    list_select_related = ('car__brand', 'customer')
    autocomplete_fields = ('car', 'customer')
    readonly_fields = ('created_at',)
    fieldsets = (
        ('Оформление', {
            'fields': ('car', 'customer', 'manager', 'date', 'amount'),
        }),
        ('Служебная информация', {
            'fields': ('created_at',),
            'classes': ('collapse',),
        }),
    )

    @admin.display(description='Сумма', ordering='amount')
    def colored_amount(self, obj):
        amount = f'{obj.amount:,.0f}'.replace(',', ' ')
        return format_html('<b style="color:#198754">{} ₽</b>', amount)
