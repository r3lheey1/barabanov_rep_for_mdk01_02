# Автосалон «Драйв Моторс» — учебный проект Django

Практические занятия № 5-10, **вариант № 2 «Автосалон»**.

Проект реализует ER-модель предметной области, модели Django с миграциями,
модульную структуру, маршрутизацию, представления на CBV, шаблоны с
наследованием, пользовательские template tags, вёрстку на Bootstrap 5,
настроенную админ-панель, расширенную фильтрацию и полный набор
CRUD-операций.

## Быстрый старт

```bash
cd autosalon
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py seed_demo          # демонстрационные данные
python manage.py createsuperuser    # по желанию, для /admin/
python manage.py runserver
```

Сайт: <http://127.0.0.1:8000/> · админка: <http://127.0.0.1:8000/admin/>

## Переход на PostgreSQL (необязательно)

По умолчанию проект работает на SQLite. Переключение выполняется без изменения
кода — через переменные окружения (блок `DATABASES` в `settings.py` уже
поддерживает оба варианта).

Готовый скрипт создания базы и пользователя: [`db/postgres_setup.sql`](db/postgres_setup.sql)
(база `autosalon`, пользователь `autosalon_user`, пароль `autosalon_pass`).

1. Установите PostgreSQL и создайте базу и пользователя (в `psql` от имени
   `postgres`):

   ```sql
   CREATE DATABASE autosalon;
   CREATE USER autosalon_user WITH PASSWORD 'ваш_пароль';
   GRANT ALL PRIVILEGES ON DATABASE autosalon TO autosalon_user;
   \c autosalon
   GRANT ALL ON SCHEMA public TO autosalon_user;
   ```

2. Установите драйвер в тот же venv:

   ```bash
   pip install "psycopg[binary]"
   ```

3. Задайте переменные окружения (PowerShell):

   ```powershell
   $env:DB_ENGINE="postgres"
   $env:DB_NAME="autosalon"
   $env:DB_USER="autosalon_user"
   $env:DB_PASSWORD="ваш_пароль"
   $env:DB_HOST="127.0.0.1"
   $env:DB_PORT="5432"
   ```

   В PyCharm их удобнее прописать в Run Configuration → Environment variables.

4. Создайте таблицы и наполните базу:

   ```bash
   python manage.py migrate
   python manage.py seed_demo
   ```

5. Перенос существующих данных из SQLite (если нужны):

   ```bash
   # на старой базе
   python manage.py dumpdata --natural-foreign --natural-primary ^
       -e contenttypes -e auth.Permission > data.json
   # после переключения на PostgreSQL
   python manage.py loaddata data.json
   ```

## Маршруты (вариант № 2)

| URL | Представление | Метод | Назначение |
|---|---|---|---|
| `/` | `core.views.HomeView` | GET | Главная страница (витрина) |
| `/stats/` | `core.views.StatsView` | GET | Сводная статистика |
| `/cars/` | `cars.views.CarListView` | GET | Каталог автомобилей |
| `/cars/?brand=<id>` | `cars.views.CarListView` | GET | Фильтр по марке |
| `/cars/?q=...` | `cars.views.CarListView` | GET | Поиск по модели/марке/VIN |
| `/cars/<int:pk>/` | `cars.views.CarDetailView` | GET | Карточка автомобиля |
| `/cars/<int:pk>/edit/` | `cars.views.CarUpdateView` | GET, POST | Редактирование автомобиля |
| `/cars/<int:pk>/delete/` | `cars.views.CarDeleteView` | GET, POST | Подтверждение и удаление |
| `/sales/create/` | `cars.views.SaleCreateView` | GET, POST | Оформление продажи |
| `/admin/` | django.contrib.admin | GET | Админ-панель |

## Структура проекта

```
autosalon/
├── manage.py
├── requirements.txt
├── autosalon/              # конфигурация проекта
│   ├── settings.py
│   ├── urls.py
│   ├── wsgi.py
│   └── asgi.py
├── core/                   # главная страница и статистика
│   ├── views.py
│   ├── urls.py
│   └── templates/core/
│       ├── home.html
│       └── stats.html
├── cars/                   # каталог автомобилей и продажи
│   ├── models.py
│   ├── forms.py
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   ├── migrations/
│   ├── management/commands/seed_demo.py
│   ├── templatetags/auto_tags.py
│   └── templates/cars/
│       ├── car_list.html
│       ├── car_detail.html
│       ├── car_form.html
│       ├── car_confirm_delete.html
│       ├── sale_form.html
│       └── _popular_cars.html
├── templates/base.html     # общий каркас (наследование)
└── static/
    ├── css/site.css
    └── vendor/             # локальные Bootstrap 5 и Bootstrap Icons
```

## Модели и связи

| Сущность | Поля |
|---|---|
| `Brand` (Марка) | название, страна, год основания |
| `Car` (Автомобиль) | марка, модель, год, цвет, цена, VIN, пробег, статус |
| `Customer` (Клиент) | ФИО, паспорт, телефон, e-mail |
| `Sale` (Продажа) | автомобиль (1:1), клиент, дата, сумма, менеджер |

* `Brand 1:N Car` — `ForeignKey(..., on_delete=PROTECT, related_name='cars')`
* `Customer 1:N Sale` — `ForeignKey(..., on_delete=PROTECT, related_name='sales')`
* `Car 1:1 Sale` — `OneToOneField(..., on_delete=PROTECT, related_name='sale')`

## Пользовательские теги (`cars/templatetags/auto_tags.py`)

* `{% total_cars %}`, `{% total_sales %}`, `{% total_brands %}` — простые теги;
* `{% show_popular_cars 4 %}` — inclusion tag (шаблон `cars/_popular_cars.html`);
* `|currency`, `|mileage_label`, `|status_class` — фильтры.

## Админ-панель и CRUD (ПЗ № 9-10)

* `cars/admin.py` — все модели зарегистрированы; для `Car` настроены
  `list_display` (в том числе поля связанных моделей через `__`),
  три фильтра (`status`, `brand`, `created_at`), поиск, `ordering`,
  `fieldsets`, `readonly_fields = ('created_at',)` и два действия
  (`mark_in_stock`, `archive_cars`) с уведомлением через `messages`.
* `cars/forms.py` — `FilterForm` (обычная `forms.Form`) с полями `q`,
  `brand`, `date_from`, `date_to`, `status`, `only_available`; `CarForm`
  с кросс-полевыми проверками в `clean()`.
* `cars/views.py` — `CarListView` фильтрует через `Q`-объекты и передаёт
  `querystring` без параметра `page`; `CarUpdateView` и `CarDeleteView`
  реализуют редактирование и удаление (удаление — только по POST).
* Сообщения об успехе и об ошибке выводятся через
  `django.contrib.messages` в `templates/base.html`.

## Что проверяет преподаватель

1. ER-диаграмму и соответствие моделей ей.
2. Разбиение на приложения `core` и `cars`.
3. Таблицу маршрутов и работу `include()` / `app_name`.
4. GET-фильтрацию (`?brand=`, `?q=`), `select_related`, `get_object_or_404`.
5. POST-форму с валидацией, `transaction.atomic()` и редиректом (PRG).
6. CBV: `ListView`, `DetailView`, `CreateView`, пагинацию.
7. Bootstrap-вёрстку, `base.html` и наследование шаблонов.
8. Настройку админ-панели: `list_display`, `list_filter`, `search_fields`,
   `fieldsets`, `readonly_fields`, `@admin.action`.
9. `FilterForm` и фильтрацию через `Q`-объекты, сохранение параметров
   в пагинации.
10. `UpdateView`, `DeleteView`, кросс-полевую валидацию и `messages`.
