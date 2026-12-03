"""Представления приложения cars.

Итоговая версия — на CBV (ListView / DetailView / CreateView):
  * CarListView   — каталог с фильтрацией (GET) и пагинацией;
  * CarDetailView — карточка автомобиля;
  * SaleCreateView — оформление продажи (POST) с валидацией формы.
"""
from datetime import date

from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponseRedirect
from django.urls import reverse
from django.views.generic import CreateView, DetailView, ListView

from .forms import SaleForm
from .models import Brand, Car, Sale


class CarListView(ListView):
    """Каталог автомобилей: поиск, фильтр по марке и статусу, пагинация."""

    model = Car
    template_name = 'cars/car_list.html'
    context_object_name = 'cars'
    paginate_by = 9

    def get_queryset(self):
        queryset = (
            super().get_queryset()
            .select_related('brand')
            .prefetch_related('sale')
        )
        self.search_query = self.request.GET.get('q', '').strip()
        self.selected_brand = self.request.GET.get('brand', '').strip()
        self.selected_status = self.request.GET.get('status', '').strip()

        if self.search_query:
            queryset = queryset.filter(
                Q(model__icontains=self.search_query)
                | Q(brand__name__icontains=self.search_query)
                | Q(vin__icontains=self.search_query)
            )
        if self.selected_brand.isdigit():
            queryset = queryset.filter(brand_id=int(self.selected_brand))
        if self.selected_status in Car.Status.values:
            queryset = queryset.filter(status=self.selected_status)
        return queryset

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['brands'] = Brand.objects.all()
        context['search_query'] = self.search_query
        context['selected_brand'] = self.selected_brand
        context['selected_status'] = self.selected_status
        context['total_found'] = context['paginator'].count if context.get('paginator') else len(context['cars'])
        params = self.request.GET.copy()
        params.pop('page', None)
        context['querystring'] = params.urlencode()
        context['has_filters'] = bool(
            self.search_query or self.selected_brand or self.selected_status
        )
        return context


class CarDetailView(DetailView):
    """Карточка автомобиля с характеристиками и сведениями о продаже."""

    model = Car
    template_name = 'cars/car_detail.html'
    context_object_name = 'car'

    def get_queryset(self):
        return (
            Car.objects.select_related('brand')
            .select_related('sale__customer')
        )

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        car = self.object
        context['similar_cars'] = (
            Car.objects.filter(
                brand=car.brand, status=Car.Status.IN_STOCK,
            )
            .exclude(pk=car.pk)
            .select_related('brand')[:3]
        )
        context['sale'] = getattr(car, 'sale', None)
        return context


class SaleCreateView(CreateView):
    """Оформление продажи: GET — пустая форма, POST — проверка и сохранение."""

    model = Sale
    form_class = SaleForm
    template_name = 'cars/sale_form.html'

    def get_initial(self):
        initial = super().get_initial()
        car_id = self.request.GET.get('car', '')
        if car_id.isdigit():
            car = Car.objects.filter(
                pk=int(car_id), status=Car.Status.IN_STOCK,
            ).first()
            if car:
                initial['car'] = car
                initial['amount'] = car.price
        initial.setdefault('date', date.today())
        return initial

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['car_prices'] = {
            str(car.pk): str(car.price)
            for car in Car.objects.filter(status=Car.Status.IN_STOCK)
        }
        return context

    def form_valid(self, form):
        # Продажа и смена статуса автомобиля — одна транзакция:
        # либо сохраняется и то, и другое, либо ничего.
        with transaction.atomic():
            self.object = form.save()
            car = self.object.car
            car.status = Car.Status.SOLD
            car.save(update_fields=['status'])
        amount_text = f'{self.object.amount:,.0f}'.replace(',', ' ')
        messages.success(
            self.request,
            f'Продажа оформлена: {car.full_name} — {amount_text} ₽. '
            f'Клиент: {self.object.customer.full_name}.',
        )
        return HttpResponseRedirect(self.get_success_url())

    def get_success_url(self):
        return reverse('cars:car_detail', kwargs={'pk': self.object.car_id})
