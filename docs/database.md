# Структура базы данных

В системе используются следующие таблицы:

## admin_users
- id (PK)
- username
- password_hash

## providers
- id (PK)
- name
- type
- is_active

## services
- id (PK)
- provider_id (FK)
- category
- title
- price
- currency
- is_active

## Связи

- providers → services: один-ко-многим
