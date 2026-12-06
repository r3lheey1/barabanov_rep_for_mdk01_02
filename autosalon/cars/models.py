"""Модели предметной области «Автосалон» (вариант № 2).

Сущности и связи:
    Марка     1:N  Автомобиль   (у марки много автомобилей);
    Клиент    1:N  Продажа      (у клиента может быть несколько покупок);
    Автомобиль 1:1 Продажа      (конкретный автомобиль продаётся один раз).

Связь «Автомобиль — Продажа» реализована через OneToOneField: в БД это
FOREIGN KEY с ограничением UNIQUE, поэтому повторно продать тот же
автомобиль нельзя на уровне схемы.
"""
from datetime import date
from decimal import Decimal

from django.core.validators import (
    MaxValueValidator,
    MinValueValidator,
    RegexValidator,
)
from django.db import models

vin_validator = RegexValidator(
    regex=r'^[A-HJ-NPR-Z0-9]{17}$',
    message='VIN состоит из 17 символов: цифры и латинские буквы (без I, O, Q).',
)

passport_validator = RegexValidator(
    regex=r'^\d{4}\s?\d{6}$',
    message='Паспорт указывается в формате «1234 567890».',
)


class Brand(models.Model):
    """Марка автомобиля."""

    name = models.CharField('Название', max_length=100, unique=True)
    country = models.CharField('Страна', max_length=60)
    founded_year = models.PositiveSmallIntegerField(
        'Год основания', null=True, blank=True,
        validators=[MinValueValidator(1800), MaxValueValidator(2100)],
    )
    description = models.TextField('Описание', blank=True, default='')

    class Meta:
        verbose_name = 'Марка'
        verbose_name_plural = 'Марки'
        ordering = ['name']

    def __str__(self):
        return self.name


class Car(models.Model):
    """Автомобиль в каталоге автосалона."""

    class Status(models.TextChoices):
        IN_STOCK = 'in_stock', 'В наличии'
        SOLD = 'sold', 'Продан'

    brand = models.ForeignKey(
        Brand,
        on_delete=models.PROTECT,          # нельзя удалить марку, пока есть авто
        related_name='cars',
        verbose_name='Марка',
    )
    model = models.CharField('Модель', max_length=120)
    year = models.PositiveSmallIntegerField(
        'Год выпуска',
        validators=[MinValueValidator(1950), MaxValueValidator(2100)],
    )
    color = models.CharField('Цвет', max_length=40)
    price = models.DecimalField(
        'Цена, ₽', max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    vin = models.CharField(
        'VIN', max_length=17, unique=True, validators=[vin_validator],
    )
    mileage = models.PositiveIntegerField('Пробег, км', default=0)
    status = models.CharField(
        'Статус', max_length=10,
        choices=Status.choices, default=Status.IN_STOCK,
    )
    description = models.TextField('Описание', blank=True, default='')
    created_at = models.DateTimeField('Дата добавления', auto_now_add=True)

    class Meta:
        verbose_name = 'Автомобиль'
        verbose_name_plural = 'Автомобили'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['status']),
            models.Index(fields=['brand', 'model']),
        ]

    def __str__(self):
        return f'{self.brand.name} {self.model} ({self.year})'

    @property
    def is_available(self):
        """Можно ли оформить продажу: авто в наличии и ещё не продано."""
        return self.status == self.Status.IN_STOCK and not hasattr(self, 'sale')

    @property
    def full_name(self):
        return f'{self.brand.name} {self.model}'


class Customer(models.Model):
    """Клиент автосалона."""

    full_name = models.CharField('ФИО', max_length=150)
    passport = models.CharField(
        'Паспорт', max_length=11, unique=True, validators=[passport_validator],
    )
    phone = models.CharField('Телефон', max_length=20)
    email = models.EmailField('E-mail', blank=True, default='')
    created_at = models.DateTimeField('Дата регистрации', auto_now_add=True)

    class Meta:
        verbose_name = 'Клиент'
        verbose_name_plural = 'Клиенты'
        ordering = ['full_name']

    def __str__(self):
        return self.full_name


class Sale(models.Model):
    """Продажа автомобиля клиенту."""

    car = models.OneToOneField(
        Car,
        on_delete=models.PROTECT,          # история продаж не должна теряться
        related_name='sale',
        verbose_name='Автомобиль',
    )
    customer = models.ForeignKey(
        Customer,
        on_delete=models.PROTECT,
        related_name='sales',
        verbose_name='Клиент',
    )
    date = models.DateField('Дата продажи', default=date.today)
    amount = models.DecimalField(
        'Сумма, ₽', max_digits=12, decimal_places=2,
        validators=[MinValueValidator(Decimal('0.01'))],
    )
    manager = models.CharField('Менеджер', max_length=120)
    created_at = models.DateTimeField('Дата оформления', auto_now_add=True)

    class Meta:
        verbose_name = 'Продажа'
        verbose_name_plural = 'Продажи'
        ordering = ['-date', '-id']

    def __str__(self):
        return f'{self.car} → {self.customer} ({self.date:%d.%m.%Y})'
