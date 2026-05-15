# Prompt Log

## Задание М1: Генерация CRUD-приложения.

### Промпт 1

**Инструмент:** Claude

**Промпт:** Ты - senior Python разработчик. Напиши FastAPI CRUD приложение для управления товарами на складе.
Модель данных WarehouseItem (Pydantic) должна содержать: id (int), name (str), sku (str, уникальный артикул), category (str), quantity (int), location (str, например 'A-101'), reserved_quantity (int).
Реализуй эндпоинты: GET /items, POST /items, GET /items/{id}, PUT /items/{id}, DELETE /items/{id}.
Добавь валидацию (quantity >= 0), type hints и базовую обработку ошибок (404).

**Результат:** Получил полнофункциональное FastAPI приложение для управления товарами на складе. Так же сгенерирован README.md и requirements.txt

### Итого

- Количество промптов: 1

- Что пришлось исправлять вручную: Ничего.

- Время: 10 мин

---
