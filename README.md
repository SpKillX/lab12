## Лабораторная работа №12

- ФИО: Лобанов Дмитрий Михайлович

- Группа: 220032-11

- Вариант: 11

- Номер лабораторной: 12

- Сложность: средняя

# Warehouse Management API

Полнофункциональное FastAPI приложение для управления товарами на складе с CRUD операциями и интеграцией с PostgreSQL.

## Возможности

✅ **CRUD операции**: Create, Read, Update, Delete.
✅ **База данных**: Интеграция с PostgreSQL через SQLAlchemy.
✅ **Контейнеризация**: Полная поддержка Docker и Docker Compose.
✅ **Валидация данных**: Использование Pydantic для строгой типизации и валидации.
✅ **Тестирование**: Набор асинхронных тестов с использованием pytest.
✅ **Документация**: Автоматическая Swagger/OpenAPI документация.

## Переменные окружения

Для конфигурации приложения используются следующие переменные (можно задать в `.env` файле):

| Переменная | Описание | Значение по умолчанию |
| :--- | :--- | :--- |
| `DATABASE_URL` | URL подключения к основной БД PostgreSQL | `postgresql://postgres:postgres@localhost:5432/warehouse` |
| `DATABASE_URL_TEST` | URL подключения к тестовой БД PostgreSQL | `postgresql://postgres:postgres@localhost:5432/warehouse_test` |
| `POSTGRES_USER` | Имя пользователя PostgreSQL (для Docker) | `postgres` |
| `POSTGRES_PASSWORD` | Пароль пользователя PostgreSQL (для Docker) | `postgres` |
| `POSTGRES_DB` | Название основной базы данных (для Docker) | `warehouse` |

## Установка и запуск

### С использованием Docker (Рекомендуется)

Это самый простой способ запустить всё окружение (приложение + базу данных) одной командой:

```bash
docker-compose up --build
```
Приложение будет доступно по адресу `http://localhost:8000`.

### Локальный запуск

1. **Установка зависимостей:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Настройка базы данных:**
   Убедитесь, что PostgreSQL запущен, и выполните скрипт инициализации тестовой базы:
   ```bash
   python setup_test_db.py
   ```

3. **Запуск приложения:**
   ```bash
   python app/main.py
   ```

## Тестирование

Для запуска тестов используется `pytest`. Тесты требуют наличия базы данных, указанной в `DATABASE_URL_TEST`.

```bash
pytest
```

## Описание API эндпоинтов

### Товары (`/items`)

#### 1. Получить все товары
`GET /items`

**Пример ответа (200 OK):**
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
    "created_at": "2026-05-15T10:30:00Z",
    "updated_at": "2026-05-15T10:30:00Z"
  }
]
```

#### 2. Создать новый товар
`POST /items`

**Пример запроса:**
```json
{
  "name": "Монитор Samsung",
  "sku": "SAM-24-UHD",
  "category": "Электроника",
  "quantity": 25,
  "location": "B-205",
  "reserved_quantity": 5
}
```

**Пример ответа (201 Created):**
```json
{
  "id": 2,
  "name": "Монитор Samsung",
  "sku": "SAM-24-UHD",
  "category": "Электроника",
  "quantity": 25,
  "location": "B-205",
  "reserved_quantity": 5,
  "created_at": "2026-05-15T12:00:00Z",
  "updated_at": "2026-05-15T12:00:00Z"
}
```

#### 3. Обновить товар
`PUT /items/{item_id}`

**Пример запроса:**
```json
{
  "quantity": 30,
  "reserved_quantity": 10
}
```

#### 4. Удалить товар
`DELETE /items/{item_id}`
Возвращает `24 No Content` при успешном удалении.

### Служебные эндпоинты

#### Проверка здоровья
`GET /health`
Возвращает статус приложения и общее количество товаров в БД.

## Интерактивная документация

- **Swagger UI**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)

## Структура проекта

```
lab12/
├── app/
│   ├── database.py          # Настройка подключения к БД
│   └── main.py              # Эндпоинты и бизнес-логика
├── test_main.py             # Интеграционные тесты
├── setup_test_db.py         # Скрипт инициализации тестовой БД
├── docker-compose.yml       # Конфигурация Docker сервисов
├── Dockerfile               # Инструкции по сборке образа
├── requirements.txt         # Зависимости Python
└── README.md               # Данная документация
```
