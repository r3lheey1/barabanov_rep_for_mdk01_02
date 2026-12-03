"""Демонстрационные данные для автосалона.

Запуск:
    python manage.py seed_demo

Команда идемпотентна: повторный запуск не создаёт дублей (ключи —
название марки, VIN автомобиля, паспорт клиента).
"""
from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from cars.models import Brand, Car, Customer, Sale

BRANDS = [
    ('Toyota', 'Япония', 1937),
    ('Volkswagen', 'Германия', 1937),
    ('BMW', 'Германия', 1916),
    ('Kia', 'Южная Корея', 1944),
    ('Lada', 'Россия', 1966),
    ('Mercedes-Benz', 'Германия', 1926),
    ('Hyundai', 'Южная Корея', 1967),
    ('Audi', 'Германия', 1909),
]

# (марка, модель, год, цвет, цена, VIN, пробег, статус, описание)
CARS = [
    ('Toyota', 'Camry 2.5', 2023, 'Белый жемчуг', 3250000, 'JTDBR32E720123456', 18000,
     Car.Status.IN_STOCK, 'Один владелец, полный сервис у официального дилера.'),
    ('Toyota', 'RAV4 2.0', 2022, 'Серебристый', 3690000, 'JTMBFREV30J123457', 35000,
     Car.Status.IN_STOCK, 'Полный привод, зимняя резина в комплекте.'),
    ('Volkswagen', 'Tiguan 2.0 TSI', 2023, 'Синий', 3890000, 'WVGZZZ5NZ3W123458', 12000,
     Car.Status.IN_STOCK, 'Панорамная крыша, электронная приборная панель.'),
    ('Volkswagen', 'Polo 1.6', 2021, 'Красный', 1790000, 'WVWZZZ6RZBY123459', 54000,
     Car.Status.IN_STOCK, 'Экономичный городской автомобиль.'),
    ('BMW', '3 series 320i', 2022, 'Чёрный', 5450000, 'WBA5R1C50LF123460', 28000,
     Car.Status.IN_STOCK, 'Пакет M-Sport, кожаный салон.'),
    ('BMW', 'X5 xDrive40i', 2021, 'Серый', 7900000, '5UXCR6C0XL9123461', 41000,
     Car.Status.SOLD, 'Продан в октябре 2026, обслуживался у дилера.'),
    ('Kia', 'Sportage 2.0', 2023, 'Оранжевый', 3150000, 'KNAPM81ABM7123462', 9000,
     Car.Status.IN_STOCK, 'Практически новый, на гарантии производителя.'),
    ('Kia', 'Rio 1.6', 2020, 'Белый', 1290000, 'Z94CB41AALR123463', 78000,
     Car.Status.IN_STOCK, 'Надёжный автомобиль для ежедневных поездок.'),
    ('Lada', 'Vesta 1.8', 2022, 'Серо-бежевый', 1450000, 'XTAGFL110M1234641', 31000,
     Car.Status.IN_STOCK, 'Вариатор, просторный салон, один владелец.'),
    ('Lada', 'Niva Legend', 2021, 'Зелёный', 1050000, 'XTAG2123001234650', 62000,
     Car.Status.IN_STOCK, 'Отличный вариант для охоты и рыбалки.'),
    ('Mercedes-Benz', 'E 200', 2021, 'Чёрный', 6200000, 'WDD2130421A123466', 37000,
     Car.Status.SOLD, 'Продан в ноябре 2026, полная история обслуживания.'),
    ('Hyundai', 'Solaris 1.6', 2022, 'Синий', 1680000, 'Z94K241BBMR123467', 22000,
     Car.Status.IN_STOCK, 'Первый владелец, без ДТП.'),
    ('Audi', 'A4 40 TFSI', 2022, 'Белый', 5100000, 'WAUZZZF40MA123468', 19000,
     Car.Status.IN_STOCK, 'Кватро, матричные фары.'),
    ('Audi', 'Q7 3.0 TDI', 2020, 'Серый', 7300000, 'WAUZZZ4M9LD123469', 66000,
     Car.Status.SOLD, 'Продан в сентябре 2026, семь мест.'),
]

CUSTOMERS = [
    ('Иванов Иван Иванович', '2415 123456', '+7 (913) 000-11-22', 'ivanov@example.com'),
    ('Петрова Анна Сергеевна', '2416 654321', '+7 (902) 111-33-44', 'petrova@example.com'),
    ('Смирнов Дмитрий Олегович', '2417 777888', '+7 (923) 222-55-66', 'smirnov@example.com'),
    ('Кузнецов Артём Павлович', '2418 123123', '+7 (950) 333-77-88', 'kuznetsov@example.com'),
    ('Соколова Мария Игоревна', '2419 456456', '+7 (960) 444-99-00', 'sokolova@example.com'),
]

# (VIN, паспорт клиента, дата, сумма, менеджер)
SALES = [
    ('5UXCR6C0XL9123461', '2415 123456', 41, 7900000, 'Иванов И. И.'),
    ('WDD2130421A123466', '2416 654321', 24, 6200000, 'Смирнов Д. О.'),
    ('WAUZZZ4M9LD123469', '2417 777888', 72, 7300000, 'Иванов И. И.'),
]


class Command(BaseCommand):
    help = 'Заполняет базу демонстрационными данными автосалона'

    @transaction.atomic
    def handle(self, *args, **options):
        brands = {}
        for name, country, founded in BRANDS:
            brand, _ = Brand.objects.update_or_create(
                name=name,
                defaults={'country': country, 'founded_year': founded},
            )
            brands[name] = brand

        now = timezone.now()
        cars = {}
        for index, (brand, model, year, color, price, vin, mileage, status, description) in enumerate(CARS):
            car, _ = Car.objects.update_or_create(
                vin=vin,
                defaults={
                    'brand': brands[brand],
                    'model': model,
                    'year': year,
                    'color': color,
                    'price': Decimal(price),
                    'mileage': mileage,
                    'status': status,
                    'description': description,
                },
            )
            # разнесём даты добавления, чтобы работала сортировка «новинки»
            Car.objects.filter(pk=car.pk).update(created_at=now - timedelta(days=index * 3))
            cars[vin] = car

        customers = {}
        for full_name, passport, phone, email in CUSTOMERS:
            customer, _ = Customer.objects.update_or_create(
                passport=passport,
                defaults={'full_name': full_name, 'phone': phone, 'email': email},
            )
            customers[passport] = customer

        for vin, passport, days_ago, amount, manager in SALES:
            Sale.objects.update_or_create(
                car=cars[vin],
                defaults={
                    'customer': customers[passport],
                    'date': (timezone.localdate() - timedelta(days=days_ago)),
                    'amount': Decimal(amount),
                    'manager': manager,
                },
            )

        self.stdout.write(self.style.SUCCESS(
            'Готово: {} марок, {} автомобилей, {} клиентов, {} продаж.'.format(
                Brand.objects.count(), Car.objects.count(),
                Customer.objects.count(), Sale.objects.count(),
            )
        ))
