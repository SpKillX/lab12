import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app as fastapi_app


# ============================================================================
# Тестовые данные и фиксчуры
# ============================================================================

@pytest_asyncio.fixture
async def async_client():
    """Фиксчура для создания асинхронного HTTP клиента"""
    # Очищаем базу данных перед тестом
    from app.main import warehouse_items_db
    warehouse_items_db.clear()
    import app.main
    app.main.next_id = 1
    
    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
    
    # Очищаем базу данных после теста
    warehouse_items_db.clear()
    app.main.next_id = 1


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
    assert data["id"] == 1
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
    """Создание нескольких товаров с автоинкрементом ID"""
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
    
    for idx, item in enumerate(items, 1):
        response = await async_client.post("/items", json=item)
        assert response.status_code == 201
        data = response.json()
        assert data["id"] == idx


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
    error_data = response.json()
    assert "detail" in error_data
    assert any("greater_than_equal" in str(error) for error in error_data["detail"])


@pytest.mark.asyncio
async def test_create_item_negative_reserved_quantity(async_client: AsyncClient):
    """Валидация: отрицательное зарезервированное количество"""
    item_data = {
        "name": "Товар",
        "sku": "TEST-SKU",
        "category": "Тест",
        "quantity": 10,
        "location": "A-101",
        "reserved_quantity": -2  # Отрицательное значение
    }
    
    response = await async_client.post("/items", json=item_data)
    
    assert response.status_code == 422  # Validation error


@pytest.mark.asyncio
async def test_create_item_reserved_exceeds_quantity(async_client: AsyncClient):
    """Валидация: зарезервированное количество превышает доступное"""
    item_data = {
        "name": "Товар",
        "sku": "TEST-SKU",
        "category": "Тест",
        "quantity": 10,
        "location": "A-101",
        "reserved_quantity": 15  # Больше, чем доступно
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
    response1 = await async_client.post("/items", json=item_data)
    assert response1.status_code == 201
    
    # Пытаемся создать товар с тем же SKU
    response2 = await async_client.post("/items", json=item_data)
    
    assert response2.status_code == 400
    assert "артикулом" in response2.json()["detail"].lower()


@pytest.mark.asyncio
async def test_create_item_missing_required_field(async_client: AsyncClient):
    """Валидация: обязательные поля не должны быть пропущены"""
    item_data = {
        "name": "Товар",
        "sku": "TEST-SKU",
        # Отсутствует category
        "quantity": 10,
        "location": "A-101"
    }
    
    response = await async_client.post("/items", json=item_data)
    
    assert response.status_code == 422
    assert "detail" in response.json()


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
    # Создаем несколько товаров
    items_to_create = [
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
    
    for item in items_to_create:
        await async_client.post("/items", json=item)
    
    # Получаем список
    response = await async_client.get("/items")
    
    assert response.status_code == 200
    items = response.json()
    assert len(items) == 2
    assert items[0]["name"] == "Товар 1"
    assert items[1]["name"] == "Товар 2"


# ============================================================================
# Тесты для эндпоинта GET /items/{item_id} (получение одного товара)
# ============================================================================

@pytest.mark.asyncio
async def test_get_item_by_id_success(async_client: AsyncClient):
    """Успешное получение товара по ID"""
    # Создаем товар
    item_data = {
        "name": "Тестовый товар",
        "sku": "TEST-SKU",
        "category": "Тест",
        "quantity": 25,
        "location": "C-200",
        "reserved_quantity": 5
    }
    
    create_response = await async_client.post("/items", json=item_data)
    item_id = create_response.json()["id"]
    
    # Получаем товар
    response = await async_client.get(f"/items/{item_id}")
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == item_id
    assert data["name"] == "Тестовый товар"
    assert data["sku"] == "TEST-SKU"


@pytest.mark.asyncio
async def test_get_item_not_found(async_client: AsyncClient):
    """Ошибка 404 при запросе несуществующего товара"""
    response = await async_client.get("/items/999")
    
    assert response.status_code == 404
    assert "не найден" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_get_item_invalid_id_type(async_client: AsyncClient):
    """Обработка невалидного типа ID"""
    response = await async_client.get("/items/invalid")
    
    assert response.status_code == 422


# ============================================================================
# Тесты для эндпоинта PUT /items/{item_id} (обновление товара)
# ============================================================================

@pytest.mark.asyncio
async def test_update_item_success(async_client: AsyncClient):
    """Успешное обновление товара"""
    # Создаем товар
    item_data = {
        "name": "Исходное имя",
        "sku": "TEST-SKU",
        "category": "Тест",
        "quantity": 10,
        "location": "A-101",
        "reserved_quantity": 2
    }
    
    create_response = await async_client.post("/items", json=item_data)
    item_id = create_response.json()["id"]
    
    # Обновляем товар
    update_data = {
        "name": "Новое имя",
        "quantity": 20,
        "location": "A-102"
    }
    
    response = await async_client.put(f"/items/{item_id}", json=update_data)
    
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == item_id
    assert data["name"] == "Новое имя"
    assert data["quantity"] == 20
    assert data["location"] == "A-102"
    assert data["sku"] == "TEST-SKU"  # Не изменилось


@pytest.mark.asyncio
async def test_update_item_partial_update(async_client: AsyncClient):
    """Частичное обновление товара (только некоторые поля)"""
    # Создаем товар
    item_data = {
        "name": "Товар",
        "sku": "TEST-SKU",
        "category": "Тест",
        "quantity": 10,
        "location": "A-101",
        "reserved_quantity": 0
    }
    
    create_response = await async_client.post("/items", json=item_data)
    item_id = create_response.json()["id"]
    
    # Обновляем только количество
    response = await async_client.put(f"/items/{item_id}", json={"quantity": 50})
    
    assert response.status_code == 200
    data = response.json()
    assert data["quantity"] == 50
    assert data["name"] == "Товар"  # Не изменилось


@pytest.mark.asyncio
async def test_update_item_not_found(async_client: AsyncClient):
    """Ошибка 404 при обновлении несуществующего товара"""
    response = await async_client.put("/items/999", json={"quantity": 10})
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_item_negative_quantity(async_client: AsyncClient):
    """Валидация при обновлении: отрицательное количество"""
    # Создаем товар
    item_data = {
        "name": "Товар",
        "sku": "TEST-SKU",
        "category": "Тест",
        "quantity": 10,
        "location": "A-101",
        "reserved_quantity": 0
    }
    
    create_response = await async_client.post("/items", json=item_data)
    item_id = create_response.json()["id"]
    
    # Пытаемся обновить с отрицательным количеством
    response = await async_client.put(f"/items/{item_id}", json={"quantity": -5})
    
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_update_item_reserved_exceeds_quantity(async_client: AsyncClient):
    """Валидация при обновлении: зарезервированное > доступного"""
    # Создаем товар
    item_data = {
        "name": "Товар",
        "sku": "TEST-SKU",
        "category": "Тест",
        "quantity": 10,
        "location": "A-101",
        "reserved_quantity": 2
    }
    
    create_response = await async_client.post("/items", json=item_data)
    item_id = create_response.json()["id"]
    
    # Пытаемся обновить с зарезервированным > доступного
    response = await async_client.put(
        f"/items/{item_id}",
        json={"quantity": 5, "reserved_quantity": 10}
    )
    
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_update_item_duplicate_sku(async_client: AsyncClient):
    """Валидация при обновлении: попытка установить существующий SKU"""
    # Создаем два товара
    item1_data = {
        "name": "Товар 1",
        "sku": "SKU-001",
        "category": "Тест",
        "quantity": 10,
        "location": "A-101",
        "reserved_quantity": 0
    }
    
    item2_data = {
        "name": "Товар 2",
        "sku": "SKU-002",
        "category": "Тест",
        "quantity": 10,
        "location": "A-102",
        "reserved_quantity": 0
    }
    
    response1 = await async_client.post("/items", json=item1_data)
    response2 = await async_client.post("/items", json=item2_data)
    
    item2_id = response2.json()["id"]
    
    # Пытаемся изменить SKU товара 2 на SKU товара 1
    response = await async_client.put(f"/items/{item2_id}", json={"sku": "SKU-001"})
    
    assert response.status_code == 400
    assert "артикулом" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_update_item_same_sku_allowed(async_client: AsyncClient):
    """Обновление товара со своим же SKU должно быть разрешено"""
    # Создаем товар
    item_data = {
        "name": "Товар",
        "sku": "TEST-SKU",
        "category": "Тест",
        "quantity": 10,
        "location": "A-101",
        "reserved_quantity": 0
    }
    
    create_response = await async_client.post("/items", json=item_data)
    item_id = create_response.json()["id"]
    
    # Обновляем товар, указав тот же SKU
    response = await async_client.put(
        f"/items/{item_id}",
        json={"sku": "TEST-SKU", "quantity": 20}
    )
    
    assert response.status_code == 200
    assert response.json()["quantity"] == 20


# ============================================================================
# Тесты для эндпоинта DELETE /items/{item_id} (удаление товара)
# ============================================================================

@pytest.mark.asyncio
async def test_delete_item_success(async_client: AsyncClient):
    """Успешное удаление товара"""
    # Создаем товар
    item_data = {
        "name": "Товар для удаления",
        "sku": "DELETE-SKU",
        "category": "Тест",
        "quantity": 10,
        "location": "A-101",
        "reserved_quantity": 0
    }
    
    create_response = await async_client.post("/items", json=item_data)
    item_id = create_response.json()["id"]
    
    # Удаляем товар
    response = await async_client.delete(f"/items/{item_id}")
    
    assert response.status_code == 204
    assert response.content == b""
    
    # Проверяем, что товар действительно удален
    get_response = await async_client.get(f"/items/{item_id}")
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_delete_item_not_found(async_client: AsyncClient):
    """Ошибка 404 при удалении несуществующего товара"""
    response = await async_client.delete("/items/999")
    
    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_item_affects_list(async_client: AsyncClient):
    """Проверка, что удаленный товар не появляется в списке"""
    # Создаем два товара
    for i in range(2):
        item_data = {
            "name": f"Товар {i+1}",
            "sku": f"SKU-{i+1}",
            "category": "Тест",
            "quantity": 10,
            "location": f"A-10{i+1}",
            "reserved_quantity": 0
        }
        await async_client.post("/items", json=item_data)
    
    # Получаем первый товар и удаляем его
    items = (await async_client.get("/items")).json()
    first_item_id = items[0]["id"]
    
    await async_client.delete(f"/items/{first_item_id}")
    
    # Проверяем, что остался только один товар
    remaining_items = (await async_client.get("/items")).json()
    assert len(remaining_items) == 1
    assert remaining_items[0]["id"] != first_item_id


# ============================================================================
# Интеграционные тесты (полный цикл)
# ============================================================================

@pytest.mark.asyncio
async def test_full_crud_cycle(async_client: AsyncClient):
    """Полный цикл CRUD операций"""
    # CREATE
    item_data = {
        "name": "Монитор LG",
        "sku": "LG-27-UHD",
        "category": "Мониторы",
        "quantity": 30,
        "location": "B-300",
        "reserved_quantity": 5
    }
    
    create_response = await async_client.post("/items", json=item_data)
    assert create_response.status_code == 201
    item_id = create_response.json()["id"]
    
    # READ (single)
    get_response = await async_client.get(f"/items/{item_id}")
    assert get_response.status_code == 200
    assert get_response.json()["name"] == "Монитор LG"
    
    # READ (list)
    list_response = await async_client.get("/items")
    assert list_response.status_code == 200
    assert len(list_response.json()) == 1
    
    # UPDATE
    update_data = {
        "quantity": 25,
        "reserved_quantity": 10
    }
    update_response = await async_client.put(f"/items/{item_id}", json=update_data)
    assert update_response.status_code == 200
    assert update_response.json()["quantity"] == 25
    
    # DELETE
    delete_response = await async_client.delete(f"/items/{item_id}")
    assert delete_response.status_code == 204
    
    # Verify deletion
    final_list = (await async_client.get("/items")).json()
    assert len(final_list) == 0


@pytest.mark.asyncio
async def test_concurrent_operations(async_client: AsyncClient):
    """Тест создания нескольких товаров и проверки консистентности"""
    items_to_create = [
        {
            "name": f"Товар {i}",
            "sku": f"SKU-{i:03d}",
            "category": "Тест",
            "quantity": 10 * i + 10,
            "location": f"A-{i:03d}",
            "reserved_quantity": i
        }
        for i in range(1, 6)
    ]
    
    # Создаем товары
    created_ids = []
    for item in items_to_create:
        response = await async_client.post("/items", json=item)
        assert response.status_code == 201
        created_ids.append(response.json()["id"])
    
    # Проверяем, что все товары в списке
    all_items = (await async_client.get("/items")).json()
    assert len(all_items) == 5
    
    # Проверяем каждый товар
    for i, item_id in enumerate(created_ids, 1):
        response = await async_client.get(f"/items/{item_id}")
        assert response.status_code == 200
        assert response.json()["name"] == f"Товар {i}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
