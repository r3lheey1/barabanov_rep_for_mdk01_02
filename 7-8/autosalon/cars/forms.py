"""Формы приложения cars.

SaleForm — форма оформления продажи: валидирует автомобиль (должен быть
в наличии и ещё не продан), сумму и дату, а также проставляет
Bootstrap-классы элементам управления.
"""
from datetime import date

from django import forms
from django.core.exceptions import ValidationError

from .models import Car, Sale


class SaleForm(forms.ModelForm):
    """Оформление продажи автомобиля."""

    class Meta:
        model = Sale
        fields = ['car', 'customer', 'manager', 'date', 'amount']
        widgets = {
            'car': forms.Select(attrs={'class': 'form-select', 'id': 'id_car'}),
            'customer': forms.Select(attrs={'class': 'form-select'}),
            'manager': forms.TextInput(attrs={
                'class': 'form-control',
                'placeholder': 'Например, Иванов И. И.',
            }),
            'date': forms.DateInput(
                attrs={'class': 'form-control', 'type': 'date'},
                format='%Y-%m-%d',
            ),
            'amount': forms.NumberInput(attrs={
                'class': 'form-control',
                'step': '0.01',
                'min': '0',
                'placeholder': '0.00',
            }),
        }
        labels = {
            'car': 'Автомобиль',
            'customer': 'Клиент',
            'manager': 'Менеджер',
            'date': 'Дата продажи',
            'amount': 'Сумма, ₽',
        }
        help_texts = {
            'amount': 'Подставляется из цены автомобиля, при необходимости скорректируйте.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['date'].input_formats = ['%Y-%m-%d']
        self.fields['car'].queryset = (
            Car.objects.filter(status=Car.Status.IN_STOCK)
            .select_related('brand')
            .order_by('brand__name', 'model')
        )
        self.fields['car'].empty_label = '— выберите автомобиль —'
        self.fields['customer'].empty_label = '— выберите клиента —'

    def clean_car(self):
        car = self.cleaned_data['car']
        if car.status == Car.Status.SOLD or Sale.objects.filter(car=car).exists():
            raise ValidationError('Этот автомобиль уже продан — выберите другой.')
        return car

    def clean_amount(self):
        amount = self.cleaned_data['amount']
        if amount is not None and amount <= 0:
            raise ValidationError('Сумма продажи должна быть больше нуля.')
        return amount

    def clean_date(self):
        value = self.cleaned_data['date']
        if value and value > date.today():
            raise ValidationError('Дата продажи не может быть в будущем.')
        return value
