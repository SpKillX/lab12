import pytest
import pytest_asyncio
import os
from httpx import AsyncClient, ASGITransport
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app as fastapi_app

# ============================================================================
# Настройка тестовой базы данных
# ============================================================================

# Для тестов используем PostgreSQL.
# URL берется из переменной окружения DATABASE_URL_TEST или используется значение по умолчанию.
SQLALCHEMY_DATABASE_URL = os.getenv(
    "DATABASE_URL_TEST", 
    "postgresql://postgres:postgres@localhost:5432/warehouse_test"
)

engine = create_engine(SQLALCHEMY_DATABASE_URL)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


# ============================================================================
# Тестовые данные и фиксчуры
# ============================================================================

@pytest_asyncio.fixture
async def async_client():
    """Фиксчура для создания асинхронного HTTP клиента с чистой БД"""
    # Создаем таблицы в тестовой БД
    Base.metadata.create_all(bind=engine)
    
    # Переопределяем зависимость get_db
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()
    
    fastapi_app.dependency_overrides[get_db] = override_get_db
    
    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    
    # Очищаем таблицы после теста
    Base.metadata.drop_all(bind=engine)
    fastapi_app.dependency_overrides.clear()


# ============================================================================
# Тесты для эндпоинта GET /health
# ============================================================================

@pytest.mark.asyncio
async def test_health_check(async_client: AsyncClient):
    """Проверка эндпоинта здоровья приложения"""
    response = await async_client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
    assert response.json()["items_count"] == 0


# ============================================================================
# Тесты для эндпоинта POST /items (создание товара)
# ============================================================================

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
    assert data["id"] is not None
    assert data["name"] == "Ноутбук Dell"
    assert data["sku"] == "DELL-XPS-13"
    assert data["category"] == "Электроника"
    assert data["quantity"] == 15
    assert data["location"] == "A-101"
    assert data["reserved_quantity"] == 3
    assert "created_at" in data
    assert "updated_at" in data


@pytest.mark.asyncio
async def test_create_multiple_items(async_client: AsyncClient):
    """Создание нескольких товаров с проверкой уникальности ID"""
    items = [
        {
            "name": "Товар 1",
            "sku": "SKU-001",
            "category": "Категория 1",
            "quantity": 10,
            "location": "A-100",
            "reserved_quantity": 0
        },
        {
            "name": "Товар 2",
            "sku": "SKU-002",
            "category": "Категория 2",
            "quantity": 20,
            "location": "B-100",
            "reserved_quantity": 5
        }
    ]
    
    ids = []
    for item in items:
        response = await async_client.post("/items", json=item)
        assert response.status_code == 201
        ids.append(response.json()["id"])
    
    assert len(set(ids)) == 2  # ID должны быть уникальными


@pytest.mark.asyncio
async def test_create_item_negative_quantity(async_client: AsyncClient):
    """Валидация: отрицательное количество должно быть отклонено"""
    item_data = {
        "name": "Товар с отрицательным количеством",
        "sku": "NEGATIVE-SKU",
        "category": "Тест",
        "quantity": -5,
        "location": "A-101",
        "reserved_quantity": 0
    }
    
    response = await async_client.post("/items", json=item_data)
    
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_item_reserved_exceeds_quantity(async_client: AsyncClient):
    """Валидация: зарезервированное количество превышает доступное"""
    item_data = {
        "name": "Товар",
        "sku": "TEST-SKU",
        "category": "Тест",
        "quantity": 10,
        "location": "A-101",
        "reserved_quantity": 15
    }
    
    response = await async_client.post("/items", json=item_data)
    
    assert response.status_code == 400
    assert "зарезервированное количество не может превышать" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_create_item_duplicate_sku(async_client: AsyncClient):
    """Валидация: SKU должен быть уникальным"""
    item_data = {
        "name": "Первый товар",
        "sku": "UNIQUE-SKU",
        "category": "Тест",
        "quantity": 10,
        "location": "A-101",
        "reserved_quantity": 0
    }
    
    # Создаем первый товар
    await async_client.post("/items", json=item_data)
    
    # Пытаемся создать товар с тем же SKU
    response = await async_client.post("/items", json=item_data)
    
    assert response.status_code == 400
    assert "артикулом" in response.json()["detail"].lower()


# ============================================================================
# Тесты для эндпоинта GET /items (получение списка товаров)
# ============================================================================

@pytest.mark.asyncio
async def test_get_all_items_empty(async_client: AsyncClient):
    """Получение пустого списка товаров"""
    response = await async_client.get("/items")
    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_get_all_items_with_data(async_client: AsyncClient):
    """Получение списка товаров с данными"""
    items_to_create = [
        {"name": "Товар 1", "sku": "SKU-001", "category": "C1", "quantity": 10, "location": "L1", "reserved_quantity": 0},
        {"name": "Товар 2", "sku": "SKU-002", "category": "C2", "quantity": 20, "location": "L2", "reserved_quantity": 5}
    ]
    
    for item in items_to_create:
        await async_client.post("/items", json=item)
    
    response = await async_client.get("/items")
    assert response.status_code == 200
    items = response.json()
    assert len(items) == 2


# ============================================================================
# Тесты для эндпоинта GET /items/{item_id} (получение одного товара)
# ============================================================================

@pytest.mark.asyncio
async def test_get_item_by_id_success(async_client: AsyncClient):
    """Успешное получение товара по ID"""
    item_data = {"name": "T1", "sku": "S1", "category": "C1", "quantity": 10, "location": "L1", "reserved_quantity": 0}
    create_response = await async_client.post("/items", json=item_data)
    item_id = create_response.json()["id"]
    
    response = await async_client.get(f"/items/{item_id}")
    assert response.status_code == 200
    assert response.json()["sku"] == "S1"


@pytest.mark.asyncio
async def test_get_item_not_found(async_client: AsyncClient):
    """Ошибка 404 при запросе несуществующего товара"""
    response = await async_client.get("/items/999")
    assert response.status_code == 404


# ============================================================================
# Тесты для эндпоинта PUT /items/{item_id} (обновление товара)
# ============================================================================

@pytest.mark.asyncio
async def test_update_item_success(async_client: AsyncClient):
    """Успешное обновление товара"""
    item_data = {"name": "Old", "sku": "S1", "category": "C1", "quantity": 10, "location": "L1", "reserved_quantity": 0}
    create_response = await async_client.post("/items", json=item_data)
    item_id = create_response.json()["id"]
    
    response = await async_client.put(f"/items/{item_id}", json={"name": "New", "quantity": 20})
    assert response.status_code == 200
    assert response.json()["name"] == "New"
    assert response.json()["quantity"] == 20


# ============================================================================
# Тесты для эндпоинта DELETE /items/{item_id} (удаление товара)
# ============================================================================

@pytest.mark.asyncio
async def test_delete_item_success(async_client: AsyncClient):
    """Успешное удаление товара"""
    item_data = {"name": "D1", "sku": "DS1", "category": "C1", "quantity": 10, "location": "L1", "reserved_quantity": 0}
    create_response = await async_client.post("/items", json=item_data)
    item_id = create_response.json()["id"]
    
    response = await async_client.delete(f"/items/{item_id}")
    assert response.status_code == 204
    
    get_response = await async_client.get(f"/items/{item_id}")
    assert get_response.status_code == 404


# ============================================================================
# Интеграционные тесты (полный цикл)
# ============================================================================

@pytest.mark.asyncio
async def test_full_crud_cycle(async_client: AsyncClient):
    """Полный цикл CRUD операций"""
    # CREATE
    item_data = {"name": "M1", "sku": "SKU1", "category": "C1", "quantity": 30, "location": "L1", "reserved_quantity": 5}
    create_res = await async_client.post("/items", json=item_data)
    item_id = create_res.json()["id"]
    
    # READ
    get_res = await async_client.get(f"/items/{item_id}")
    assert get_res.json()["name"] == "M1"
    
    # UPDATE
    await async_client.put(f"/items/{item_id}", json={"quantity": 25})
    
    # DELETE
    await async_client.delete(f"/items/{item_id}")
    
    # VERIFY
    list_res = await async_client.get("/items")
    assert len(list_res.json()) == 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
