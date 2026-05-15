# Тесты FastAPI приложения Warehouse Management API

Полный набор модульных тестов для FastAPI CRUD приложения с использованием `pytest` и `httpx.AsyncClient`.

## Структура тестов

Тесты разделены на следующие категории:

### 1. **Тесты эндпоинта POST /items** (создание товара)
- ✅ Успешное создание товара
- ✅ Создание нескольких товаров с автоинкрементом ID
- ✅ Валидация: отрицательное количество (`quantity < 0`)
- ✅ Валидация: отрицательное зарезервированное количество
- ✅ Валидация: зарезервированное количество превышает доступное
- ✅ Валидация: дублирование SKU (уникальность)
- ✅ Валидация: отсутствие обязательных полей

### 2. **Тесты эндпоинта GET /items** (получение списка)
- ✅ Получение пустого списка
- ✅ Получение списка с данными

### 3. **Тесты эндпоинта GET /items/{id}** (получение одного товара)
- ✅ Успешное получение товара по ID
- ✅ Ошибка 404 при запросе несуществующего ID
- ✅ Обработка невалидного типа ID

### 4. **Тесты эндпоинта PUT /items/{id}** (обновление товара)
- ✅ Успешное полное обновление
- ✅ Частичное обновление (только некоторые поля)
- ✅ Ошибка 404 при обновлении несуществующего товара
- ✅ Валидация: отрицательное количество при обновлении
- ✅ Валидация: зарезервированное > доступного при обновлении
- ✅ Валидация: попытка установить существующий SKU
- ✅ Разрешение на обновление товара со своим же SKU

### 5. **Тесты эндпоинта DELETE /items/{id}** (удаление товара)
- ✅ Успешное удаление товара
- ✅ Ошибка 404 при удалении несуществующего товара
- ✅ Проверка, что удаленный товар не в списке

### 6. **Интеграционные тесты**
- ✅ Полный цикл CRUD операций
- ✅ Конкурентные операции (создание нескольких товаров)

## Установка зависимостей

```bash
pip install -r requirements.txt
```

Это установит все необходимые пакеты:
- `pytest` - фреймворк тестирования
- `pytest-asyncio` - поддержка асинхронных тестов
- `httpx` - асинхронный HTTP клиент

## Запуск тестов

### Запуск всех тестов
```bash
pytest
```

### Запуск с подробным выводом
```bash
pytest -v
```

### Запуск с выводом покрытия кода (требует pytest-cov)
```bash
pip install pytest-cov
pytest --cov=app --cov-report=html
```

### Запуск конкретного теста
```bash
pytest test_main.py::test_create_item_success
```

### Запуск тестов по названию
```bash
pytest -k "create"  # Запуск всех тестов с "create" в названии
```

### Запуск с остановкой на первой ошибке
```bash
pytest -x
```

### Запуск с отображением вывода print
```bash
pytest -s
```

## Примеры основных тестов

### Тест успешного создания товара
```python
@pytest.mark.asyncio
async def test_create_item_success(async_client: AsyncClient):
    """Успешное создание товара"""
    item_data = {
        "name": "Ноутбук Dell",
        "sku": "DELL-XPS-13",
        "category": "Электроника",
        "quantity": 15,
        "location": "A-101",
        "reserved_quantity": 3
    }
    
    response = await async_client.post("/items", json=item_data)
    
    assert response.status_code == 201
    data = response.json()
    assert data["id"] == 1
    assert data["name"] == "Ноутбук Dell"
```

### Тест валидации на отрицательное количество
```python
@pytest.mark.asyncio
async def test_create_item_negative_quantity(async_client: AsyncClient):
    """Валидация: отрицательное количество должно быть отклонено"""
    item_data = {
        "name": "Товар с отрицательным количеством",
        "sku": "NEGATIVE-SKU",
        "category": "Тест",
        "quantity": -5,  # Отрицательное значение
        "location": "A-101",
        "reserved_quantity": 0
    }
    
    response = await async_client.post("/items", json=item_data)
    
    assert response.status_code == 422  # Validation error
```

### Тест ошибки 404
```python
@pytest.mark.asyncio
async def test_get_item_not_found(async_client: AsyncClient):
    """Ошибка 404 при запросе несуществующего товара"""
    response = await async_client.get("/items/999")
    
    assert response.status_code == 404
    assert "не найден" in response.json()["detail"].lower()
```

## Фиксчуры pytest

### `async_client`
Создает асинхронный HTTP клиент для тестирования API:
```python
@pytest.fixture
async def async_client():
    async with AsyncClient(app=app, base_url="http://test") as client:
        yield client
```

### `clear_database`
Автоматически очищает базу данных перед каждым тестом:
```python
@pytest.fixture(autouse=True)
async def clear_database():
    from app.main import warehouse_items_db
    warehouse_items_db.clear()
    # Сбросить счетчик ID
    import app.main
    app.main.next_id = 1
    yield
```

## Вывод тестирования

При запуске `pytest -v` вы увидите:

```
test_main.py::test_health_check PASSED
test_main.py::test_create_item_success PASSED
test_main.py::test_create_multiple_items PASSED
test_main.py::test_create_item_negative_quantity PASSED
test_main.py::test_create_item_negative_reserved_quantity PASSED
test_main.py::test_create_item_reserved_exceeds_quantity PASSED
test_main.py::test_create_item_duplicate_sku PASSED
test_main.py::test_create_item_missing_required_field PASSED
test_main.py::test_get_all_items_empty PASSED
test_main.py::test_get_all_items_with_data PASSED
test_main.py::test_get_item_by_id_success PASSED
test_main.py::test_get_item_not_found PASSED
test_main.py::test_get_item_invalid_id_type PASSED
test_main.py::test_update_item_success PASSED
test_main.py::test_update_item_partial_update PASSED
test_main.py::test_update_item_not_found PASSED
test_main.py::test_update_item_negative_quantity PASSED
test_main.py::test_update_item_reserved_exceeds_quantity PASSED
test_main.py::test_update_item_duplicate_sku PASSED
test_main.py::test_update_item_same_sku_allowed PASSED
test_main.py::test_delete_item_success PASSED
test_main.py::test_delete_item_not_found PASSED
test_main.py::test_delete_item_affects_list PASSED
test_main.py::test_full_crud_cycle PASSED
test_main.py::test_concurrent_operations PASSED

======================== 25 passed in 1.23s ========================
```

## Ключевые особенности тестов

### 1. **Асинхронные тесты**
Все тесты используют `@pytest.mark.asyncio` для поддержки асинхронного кода:
```python
@pytest.mark.asyncio
async def test_example(async_client: AsyncClient):
    response = await async_client.get("/items")
```

### 2. **Изоляция тестов**
Каждый тест работает с чистой базой данных благодаря фиксчуре `clear_database`:
```python
@pytest.fixture(autouse=True)
async def clear_database():
    warehouse_items_db.clear()
```

### 3. **Полная проверка валидации**
Тесты проверяют:
- Границы значений (`quantity >= 0`)
- Уникальность полей (`SKU`)
- Логические ограничения (`reserved_quantity <= quantity`)
- Обязательные поля

### 4. **HTTP статус коды**
Тесты проверяют корректные статус коды:
- `200 OK` - успешное получение/обновление
- `201 Created` - успешное создание
- `204 No Content` - успешное удаление
- `400 Bad Request` - ошибка валидации бизнес-логики
- `404 Not Found` - товар не найден
- `422 Unprocessable Entity` - ошибка валидации данных Pydantic

## Интеграция с CI/CD

Для добавления тестов в CI/CD pipeline (GitHub Actions):

```yaml
# .github/workflows/tests.yml
name: Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    
    steps:
    - uses: actions/checkout@v2
    - uses: actions/setup-python@v2
      with:
        python-version: '3.11'
    
    - name: Install dependencies
      run: pip install -r requirements.txt
    
    - name: Run tests
      run: pytest
```

## Расширение тестов

Для добавления новых тестов:

1. Добавьте функцию с префиксом `test_`
2. Используйте декоратор `@pytest.mark.asyncio`
3. Используйте параметр `async_client` для доступа к API
4. Проверяйте HTTP статус коды и данные ответа

Пример:
```python
@pytest.mark.asyncio
async def test_my_feature(async_client: AsyncClient):
    """Описание теста"""
    # Arrange - подготовка
    item_data = {...}
    
    # Act - выполнение
    response = await async_client.post("/items", json=item_data)
    
    # Assert - проверка
    assert response.status_code == 201
    assert response.json()["name"] == item_data["name"]
```

## Troubleshooting

### Ошибка: "RuntimeError: asyncio.run() cannot be called from a running event loop"
**Решение:** Убедитесь, что используется `pytest-asyncio` версии 0.21.0 или выше

```bash
pip install pytest-asyncio>=0.21.0
```

### Ошибка: "ModuleNotFoundError: No module named 'app'"
**Решение:** Убедитесь, что тесты запускаются из корневой директории проекта:

```bash
cd /path/to/lab12
pytest
```

### Тесты работают медленно
**Решение:** Используйте опцию `-n` для параллельного запуска (требует pytest-xdist):

```bash
pip install pytest-xdist
pytest -n auto
```

## Лучшие практики

1. ✅ Один тест = один сценарий
2. ✅ Понятные названия тестов
3. ✅ Полная проверка граничных случаев
4. ✅ Изолированные тесты (без зависимостей друг от друга)
5. ✅ Быстрое выполнение (in-memory база данных)
6. ✅ Высокое покрытие кода
