"""Представления приложения cars.

Итоговая версия (ПЗ № 7-8 + ПЗ № 9-10) на CBV:
  * CarListView    — каталог: фильтрация через FilterForm, Q-объекты,
                     пагинация с сохранением параметров фильтра;
  * CarDetailView  — карточка автомобиля;
  * CarUpdateView  — редактирование автомобиля (UpdateView);
  * CarDeleteView  — удаление с подтверждением (DeleteView, только POST);
  * SaleCreateView — оформление продажи (POST) с валидацией формы.
"""
from datetime import date

from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.http import HttpResponseRedirect
from django.shortcuts import redirect
from django.urls import reverse, reverse_lazy
from django.views.generic import (
    CreateView,
    DeleteView,
    DetailView,
    ListView,
    UpdateView,
)

from .forms import CarForm, FilterForm, SaleForm
from .models import Car, Sale


def querystring_without_page(request):
    """Параметры строки запроса без номера страницы.

    Используется в ссылках пагинации: иначе переход на вторую страницу
    сбрасывал бы установленный фильтр.
    """
    params = request.GET.copy()
    params.pop('page', None)
    return params.urlencode()


class CarListView(ListView):
    """Каталог автомобилей: расширенная фильтрация, поиск и пагинация."""

    model = Car
    template_name = 'cars/car_list.html'
    context_object_name = 'cars'
    paginate_by = 9

    def get_queryset(self):
        # Форма валидирует GET-параметры: типы дат, существование марки,
        # допустимость статуса и корректность диапазона.
        self.filter_form = FilterForm(self.request.GET or None)
        queryset = (
            Car.objects.select_related('brand')
            .prefetch_related('sale')
        )

        if not self.filter_form.is_valid():
            # Некорректные параметры не применяем — показываем весь каталог
            # и сообщение об ошибке рядом с формой.
            return queryset

        data = self.filter_form.cleaned_data

        # Условия собираются в один Q-объект: части соединяются по «И»,
        # а варианты поиска внутри — по «ИЛИ».
        conditions = Q()
        if data.get('q'):
            search = data['q']
            conditions &= (
                Q(model__icontains=search)
                | Q(brand__name__icontains=search)
                | Q(vin__icontains=search)
            )
        if data.get('brand'):
            conditions &= Q(brand=data['brand'])
        if data.get('status'):
            conditions &= Q(status=data['status'])
        if data.get('only_available'):
            conditions &= Q(status=Car.Status.IN_STOCK) & Q(sale__isnull=True)
        if data.get('date_from'):
            conditions &= Q(created_at__date__gte=data['date_from'])
        if data.get('date_to'):
            conditions &= Q(created_at__date__lte=data['date_to'])

        return queryset.filter(conditions)

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context['filter_form'] = self.filter_form
        context['querystring'] = querystring_without_page(self.request)
        context['has_filters'] = any(
            self.request.GET.get(name) for name in self.filter_form.fields
        )
        context['total_found'] = (
            context['paginator'].count
            if context.get('paginator')
            else len(context['cars'])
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


class CarUpdateView(UpdateView):
    """Редактирование автомобиля с кросс-полевой валидацией CarForm."""

    model = Car
    form_class = CarForm
    template_name = 'cars/car_form.html'
    context_object_name = 'car'

    def get_success_url(self):
        return reverse('cars:car_detail', kwargs={'pk': self.object.pk})

    def form_valid(self, form):
        response = super().form_valid(form)
        messages.success(
            self.request,
            f'Изменения сохранены: {self.object.full_name} '
            f'({self.object.year}, {self.object.color}).',
        )
        return response

    def form_invalid(self, form):
        messages.error(
            self.request,
            'Изменения не сохранены: исправьте ошибки, отмеченные в форме.',
        )
        return super().form_invalid(form)


class CarDeleteView(DeleteView):
    """Удаление автомобиля: подтверждение по GET, удаление только по POST."""

    model = Car
    template_name = 'cars/car_confirm_delete.html'
    context_object_name = 'car'
    success_url = reverse_lazy('cars:car_list')

    def form_valid(self, form):
        """Запрещаем удаление автомобиля, по которому есть продажа."""
        self.object = self.get_object()
        if hasattr(self.object, 'sale'):
            messages.error(
                self.request,
                f'Автомобиль «{self.object.full_name}» уже продан: '
                f'удаление запрещено, чтобы не потерять историю продаж.',
            )
            return redirect('cars:car_detail', pk=self.object.pk)

        name = self.object.full_name
        success_url = self.get_success_url()
        self.object.delete()
        messages.success(
            self.request,
            f'Автомобиль «{name}» удалён из каталога.',
        )
        return HttpResponseRedirect(success_url)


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

    def form_invalid(self, form):
        messages.error(
            self.request,
            'Продажа не оформлена: проверьте заполнение формы.',
        )
        return super().form_invalid(form)

    def get_success_url(self):
        return reverse('cars:car_detail', kwargs={'pk': self.object.car_id})
