## Лабораторная работа №12

- ФИО: Лобанов Дмитрий Михайлович

- Группа: 220032-11

- Вариант: 11

- Номер лабораторной: 12

- Сложность: средняя

# Warehouse Management API

Полнофункциональное FastAPI приложение для управления товарами на складе с CRUD операциями.

## Возможности

✅ **CRUD операции**: Create, Read, Update, Delete
✅ **Валидация данных**: Pydantic с type hints
✅ **Обработка ошибок**: HTTP 404, 400 статусы
✅ **Уникальность SKU**: Проверка при создании и обновлении
✅ **Бизнес-логика**: Валидация зарезервированного количества
✅ **Документация**: Автоматическая Swagger/OpenAPI документация

## Установка

```bash
# Установка зависимостей
pip install -r requirements.txt
```

## Запуск приложения

```bash
# Запуск на localhost:8000
python -m uvicorn app.main:app --reload

# Или напрямую
python app/main.py
```

## Доступные эндпоинты

### 1. Получить все товары
```http
GET /items
```

**Ответ (200 OK):**
```json
[
  {
    "id": 1,
    "name": "Ноутбук Dell",
    "sku": "DELL-XPS-13",
    "category": "Электроника",
    "quantity": 15,
    "location": "A-101",
    "reserved_quantity": 3,
    "created_at": "2026-05-15T10:30:00",
    "updated_at": "2026-05-15T10:30:00"
  }
]
```

### 2. Создать новый товар
```http
POST /items
Content-Type: application/json

{
  "name": "Монитор Samsung",
  "sku": "SAMSUNG-24-UHD",
  "category": "Электроника",
  "quantity": 25,
  "location": "B-205",
  "reserved_quantity": 5
}
```

**Ответ (201 Created):**
```json
{
  "id": 1,
  "name": "Монитор Samsung",
  "sku": "SAMSUNG-24-UHD",
  "category": "Электроника",
  "quantity": 25,
  "location": "B-205",
  "reserved_quantity": 5,
  "created_at": "2026-05-15T10:35:22.123456",
  "updated_at": "2026-05-15T10:35:22.123456"
}
```

### 3. Получить товар по ID
```http
GET /items/1
```

**Ответ (200 OK):**
```json
{
  "id": 1,
  "name": "Монитор Samsung",
  "sku": "SAMSUNG-24-UHD",
  "category": "Электроника",
  "quantity": 25,
  "location": "B-205",
  "reserved_quantity": 5,
  "created_at": "2026-05-15T10:35:22.123456",
  "updated_at": "2026-05-15T10:35:22.123456"
}
```

**Ошибка (404 Not Found):**
```json
{
  "detail": "Товар с ID 999 не найден"
}
```

### 4. Обновить товар
```http
PUT /items/1
Content-Type: application/json

{
  "quantity": 20,
  "location": "B-206",
  "reserved_quantity": 2
}
```

**Ответ (200 OK):**
```json
{
  "id": 1,
  "name": "Монитор Samsung",
  "sku": "SAMSUNG-24-UHD",
  "category": "Электроника",
  "quantity": 20,
  "location": "B-206",
  "reserved_quantity": 2,
  "created_at": "2026-05-15T10:35:22.123456",
  "updated_at": "2026-05-15T10:40:15.654321"
}
```

### 5. Удалить товар
```http
DELETE /items/1
```

**Ответ (204 No Content)** - нет тела ответа

## Примеры cURL

```bash
# Получить все товары
curl http://localhost:8000/items

# Создать товар
curl -X POST http://localhost:8000/items \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Клавиатура Logitech",
    "sku": "LOGITECH-MX-KEYS",
    "category": "Периферия",
    "quantity": 50,
    "location": "C-110",
    "reserved_quantity": 10
  }'

# Получить товар с ID 1
curl http://localhost:8000/items/1

# Обновить товар
curl -X PUT http://localhost:8000/items/1 \
  -H "Content-Type: application/json" \
  -d '{
    "quantity": 45
  }'

# Удалить товар
curl -X DELETE http://localhost:8000/items/1
```

## Валидация

### Валидация при создании/обновлении:

1. **quantity >= 0** - количество не может быть отрицательным
2. **reserved_quantity >= 0** - зарезервированное количество не может быть отрицательным
3. **reserved_quantity <= quantity** - зарезервированное количество не может превышать общее
4. **SKU уникален** - артикул должен быть уникальным в системе
5. **Поля обязательны** - name, sku, category, location должны быть непустыми

### Примеры ошибок валидации:

```json
// Отрицательное количество
{
  "detail": [
    {
      "type": "greater_than_equal",
      "loc": ["body", "quantity"],
      "msg": "Input should be greater than or equal to 0"
    }
  ]
}

// SKU уже существует
{
  "detail": "Товар с артикулом 'DUPLICATE-SKU' уже существует"
}

// Зарезервированное количество больше доступного
{
  "detail": "Зарезервированное количество не может превышать общее количество"
}
```

## Интерактивная документация

После запуска приложения откройте в браузере:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc
- **OpenAPI JSON**: http://localhost:8000/openapi.json

## Проверка здоровья приложения

```http
GET /health
```

**Ответ:**
```json
{
  "status": "healthy",
  "items_count": 5
}
```

## Структура проекта

```
lab12/
├── app/
│   └── main.py              # Основное приложение с CRUD эндпоинтами
├── requirements.txt         # Зависимости проекта
└── README.md               # Документация
```

## Используемые технологии

- **FastAPI** - современный веб-фреймворк для Python
- **Pydantic** - валидация данных и type hints
- **Uvicorn** - ASGI сервер
- **Python 3.8+** - язык программирования

## Возможные расширения

- 📊 Добавить хранилище в базу данных (SQLAlchemy, PostgreSQL)
- 🔐 Добавить аутентификацию и авторизацию (JWT)
- 📝 Добавить логирование операций
- 🧪 Добавить unit-тесты (pytest)
- 📈 Добавить пагинацию и фильтрацию
- 🔔 Добавить уведомления при низком запасе
- 🗂️ Добавить отчеты и аналитику

## Автор

Senior Python Developer

## Лицензия

MIT
