"""Формы приложения cars.

SaleForm   — оформление продажи (ModelForm) с кросс-полевой проверкой
             «сумма не ниже цены автомобиля» в методе clean();
CarForm    — редактирование автомобиля (UpdateView), кросс-полевые
             проверки года выпуска и статуса в методе clean();
FilterForm — фильтрация каталога (обычная forms.Form, НЕ ModelForm).
"""
from datetime import date

from django import forms
from django.core.exceptions import ValidationError

from .models import Brand, Car, Sale

INPUT = {'class': 'form-control'}
SELECT = {'class': 'form-select'}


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

    def clean(self):
        """Кросс-полевая проверка: сумма продажи и цена автомобиля."""
        cleaned = super().clean()
        car = cleaned.get('car')
        amount = cleaned.get('amount')
        if car and amount and amount < car.price:
            price = f'{car.price:,.2f}'.replace(',', ' ').replace('.', ',')
            self.add_error(
                'amount',
                f'Сумма не может быть ниже цены автомобиля ({price} ₽).',
            )
        return cleaned


class CarForm(forms.ModelForm):
    """Редактирование автомобиля в каталоге (UpdateView).

    Кросс-полевые проверки выполняются в clean(): год выпуска не может быть
    меньше года основания марки, а статус «продан» должен подтверждаться
    оформленной записью о продаже.
    """

    class Meta:
        model = Car
        fields = [
            'brand', 'model', 'year', 'color', 'price',
            'vin', 'mileage', 'status', 'description',
        ]
        widgets = {
            'brand': forms.Select(attrs=SELECT),
            'model': forms.TextInput(attrs={**INPUT, 'placeholder': 'Например, Camry 2.5'}),
            'year': forms.NumberInput(attrs={**INPUT, 'min': '1950', 'max': '2100'}),
            'color': forms.TextInput(attrs={**INPUT, 'placeholder': 'Например, Белый жемчуг'}),
            'price': forms.NumberInput(attrs={**INPUT, 'step': '0.01', 'min': '0'}),
            'vin': forms.TextInput(attrs={
                **INPUT,
                'maxlength': '17',
                'placeholder': '17 символов: цифры и латинские буквы',
                'style': 'text-transform: uppercase',
            }),
            'mileage': forms.NumberInput(attrs={**INPUT, 'min': '0', 'step': '1000'}),
            'status': forms.Select(attrs=SELECT),
            'description': forms.Textarea(attrs={**INPUT, 'rows': '4'}),
        }
        labels = {
            'brand': 'Марка',
            'model': 'Модель',
            'year': 'Год выпуска',
            'color': 'Цвет',
            'price': 'Цена, ₽',
            'vin': 'VIN',
            'mileage': 'Пробег, км',
            'status': 'Статус',
            'description': 'Описание',
        }
        help_texts = {
            'vin': '17 символов, без букв I, O и Q.',
            'mileage': 'Для нового автомобиля укажите 0.',
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['brand'].queryset = Brand.objects.order_by('name')

    def clean(self):
        cleaned = super().clean()
        brand = cleaned.get('brand')
        year = cleaned.get('year')
        status = cleaned.get('status')

        if brand and year and brand.founded_year and year < brand.founded_year:
            self.add_error(
                'year',
                f'Год выпуска не может быть меньше года основания марки '
                f'«{brand.name}» ({brand.founded_year}).',
            )

        sale_exists = bool(self.instance.pk) and hasattr(self.instance, 'sale')
        if status == Car.Status.SOLD and not sale_exists:
            self.add_error(
                'status',
                'Статус «Продан» устанавливается автоматически при оформлении '
                'продажи — сначала создайте запись о продаже.',
            )
        if status == Car.Status.IN_STOCK and sale_exists:
            self.add_error(
                'status',
                'Нельзя вернуть в наличие автомобиль, по которому уже есть продажа.',
            )
        return cleaned


class FilterForm(forms.Form):
    """Форма фильтрации каталога (обычная Form, не связанная с моделью).

    Значения приходят из строки запроса (GET) и проверяются теми же
    правилами, что и любая форма Django: типы дат, существование марки,
    допустимость статуса.
    """

    q = forms.CharField(
        label='Поиск',
        required=False,
        max_length=100,
        widget=forms.TextInput(attrs={
            **INPUT,
            'type': 'search',
            'placeholder': 'Модель, марка или VIN',
        }),
    )
    brand = forms.ModelChoiceField(
        label='Марка',
        queryset=Brand.objects.order_by('name'),
        required=False,
        empty_label='Все марки',
        widget=forms.Select(attrs=SELECT),
    )
    date_from = forms.DateField(
        label='Добавлен с',
        required=False,
        widget=forms.DateInput(attrs={**INPUT, 'type': 'date'}, format='%Y-%m-%d'),
    )
    date_to = forms.DateField(
        label='Добавлен по',
        required=False,
        widget=forms.DateInput(attrs={**INPUT, 'type': 'date'}, format='%Y-%m-%d'),
    )
    status = forms.ChoiceField(
        label='Статус',
        required=False,
        choices=[
            ('', 'Любой'),
            (Car.Status.IN_STOCK, 'В наличии'),
            (Car.Status.SOLD, 'Продан'),
        ],
        widget=forms.Select(attrs=SELECT),
    )
    only_available = forms.BooleanField(
        label='Только в наличии и без продажи',
        required=False,
        widget=forms.CheckboxInput(attrs={'class': 'form-check-input'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['date_from'].input_formats = ['%Y-%m-%d']
        self.fields['date_to'].input_formats = ['%Y-%m-%d']

    def clean(self):
        """Кросс-полевая проверка диапазона дат."""
        cleaned = super().clean()
        date_from = cleaned.get('date_from')
        date_to = cleaned.get('date_to')
        if date_from and date_to and date_from > date_to:
            raise ValidationError(
                'Дата начала диапазона не может быть позже даты окончания.',
                code='invalid_range',
            )
        return cleaned
