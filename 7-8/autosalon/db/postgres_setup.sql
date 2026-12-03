-- Создание базы и пользователя для проекта «Автосалон».
-- Выполнять в DBeaver (подключение к серверу PostgreSQL, база postgres)
-- или в psql от имени суперпользователя postgres.

-- 1. Пользователь приложения
CREATE USER autosalon_user WITH PASSWORD 'autosalon_pass';

-- 2. База данных
CREATE DATABASE autosalon WITH OWNER autosalon_user ENCODING 'UTF8';

-- 3. Права на схему public (PostgreSQL 15+ по умолчанию закрывает её)
\connect autosalon
GRANT ALL ON SCHEMA public TO autosalon_user;
ALTER SCHEMA public OWNER TO autosalon_user;

-- Проверка
SELECT current_database(), current_user;
