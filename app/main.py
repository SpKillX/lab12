from fastapi import FastAPI, HTTPException, status
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from datetime import datetime

# ============================================================================
# Pydantic Models
# ============================================================================

class WarehouseItemCreate(BaseModel):
    """Модель для создания товара"""
    name: str = Field(..., min_length=1, description="Название товара")
    sku: str = Field(..., min_length=1, description="Уникальный артикул")
    category: str = Field(..., min_length=1, description="Категория товара")
    quantity: int = Field(..., ge=0, description="Количество товара на складе")
    location: str = Field(..., min_length=1, description="Местоположение на складе (например, A-101)")
    reserved_quantity: int = Field(default=0, ge=0, description="Зарезервированное количество")


class WarehouseItemUpdate(BaseModel):
    """Модель для обновления товара"""
    name: Optional[str] = Field(None, min_length=1, description="Название товара")
    sku: Optional[str] = Field(None, min_length=1, description="Уникальный артикул")
    category: Optional[str] = Field(None, min_length=1, description="Категория товара")
    quantity: Optional[int] = Field(None, ge=0, description="Количество товара на складе")
    location: Optional[str] = Field(None, min_length=1, description="Местоположение на складе")
    reserved_quantity: Optional[int] = Field(None, ge=0, description="Зарезервированное количество")


class WarehouseItem(BaseModel):
    """Модель товара на складе"""
    id: int = Field(..., description="Уникальный идентификатор")
    name: str = Field(..., description="Название товара")
    sku: str = Field(..., description="Уникальный артикул")
    category: str = Field(..., description="Категория товара")
    quantity: int = Field(..., ge=0, description="Количество товара на складе")
    location: str = Field(..., description="Местоположение на складе")
    reserved_quantity: int = Field(..., ge=0, description="Зарезервированное количество")
    created_at: datetime = Field(..., description="Дата создания")
    updated_at: datetime = Field(..., description="Дата обновления")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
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
        }
    )


# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(
    title="Warehouse Management API",
    description="API для управления товарами на складе",
    version="1.0.0"
)

# ============================================================================
# Database (In-Memory Storage)
# ============================================================================

# Хранилище товаров
warehouse_items_db: List[dict] = []
next_id: int = 1


def get_item_or_404(item_id: int) -> dict:
    """Получить товар по ID или выбросить исключение 404"""
    for item in warehouse_items_db:
        if item["id"] == item_id:
            return item
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Товар с ID {item_id} не найден"
    )


def check_sku_unique(sku: str, exclude_id: Optional[int] = None) -> bool:
    """Проверить уникальность артикула (SKU)"""
    for item in warehouse_items_db:
        if item["sku"] == sku and (exclude_id is None or item["id"] != exclude_id):
            return False
    return True


# ============================================================================
# API Endpoints - CRUD операции
# ============================================================================

@app.get("/items", response_model=List[WarehouseItem], tags=["Items"])
async def get_all_items() -> List[WarehouseItem]:
    """
    Получить список всех товаров на складе
    
    Returns:
        List[WarehouseItem]: Список всех товаров
    """
    return warehouse_items_db


@app.post(
    "/items",
    response_model=WarehouseItem,
    status_code=status.HTTP_201_CREATED,
    tags=["Items"]
)
async def create_item(item: WarehouseItemCreate) -> WarehouseItem:
    """
    Создать новый товар на складе
    
    Args:
        item (WarehouseItemCreate): Данные товара
        
    Returns:
        WarehouseItem: Созданный товар с ID
        
    Raises:
        HTTPException: Если SKU уже существует
    """
    global next_id
    
    # Проверка уникальности SKU
    if not check_sku_unique(item.sku):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Товар с артикулом '{item.sku}' уже существует"
        )
    
    # Проверка валидации: зарезервированное количество не должно превышать доступное
    if item.reserved_quantity > item.quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Зарезервированное количество не может превышать общее количество"
        )
    
    now = datetime.now()
    new_item = {
        "id": next_id,
        "name": item.name,
        "sku": item.sku,
        "category": item.category,
        "quantity": item.quantity,
        "location": item.location,
        "reserved_quantity": item.reserved_quantity,
        "created_at": now,
        "updated_at": now
    }
    
    warehouse_items_db.append(new_item)
    next_id += 1
    
    return new_item


@app.get("/items/{item_id}", response_model=WarehouseItem, tags=["Items"])
async def get_item(item_id: int) -> WarehouseItem:
    """
    Получить товар по ID
    
    Args:
        item_id (int): ID товара
        
    Returns:
        WarehouseItem: Данные товара
        
    Raises:
        HTTPException: Если товар не найден (404)
    """
    item = get_item_or_404(item_id)
    return item


@app.put("/items/{item_id}", response_model=WarehouseItem, tags=["Items"])
async def update_item(item_id: int, item: WarehouseItemUpdate) -> WarehouseItem:
    """
    Обновить товар на складе
    
    Args:
        item_id (int): ID товара
        item (WarehouseItemUpdate): Новые данные товара (опциональные поля)
        
    Returns:
        WarehouseItem: Обновленные данные товара
        
    Raises:
        HTTPException: Если товар не найден (404) или SKU уже существует
    """
    # Получить существующий товар или выбросить исключение 404
    existing_item = get_item_or_404(item_id)
    
    # Получить только установленные поля для частичного обновления
    update_data = item.model_dump(exclude_unset=True)
    
    # Проверка уникальности SKU при изменении
    if item.sku and item.sku != existing_item["sku"] and not check_sku_unique(item.sku, exclude_id=item_id):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Товар с артикулом '{item.sku}' уже существует"
        )
    
    # Проверка валидации при обновлении quantity/reserved_quantity
    new_quantity = update_data.get("quantity", existing_item["quantity"])
    new_reserved = update_data.get("reserved_quantity", existing_item["reserved_quantity"])
    
    if new_reserved > new_quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Зарезервированное количество не может превышать общее количество"
        )
    
    # Применить обновления
    for field, value in update_data.items():
        existing_item[field] = value
    
    existing_item["updated_at"] = datetime.now()
    
    return existing_item


@app.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Items"])
async def delete_item(item_id: int) -> None:
    """
    Удалить товар со склада
    
    Args:
        item_id (int): ID товара
        
    Raises:
        HTTPException: Если товар не найден (404)
    """
    item = get_item_or_404(item_id)
    warehouse_items_db.remove(item)


# ============================================================================
# Health Check
# ============================================================================

@app.get("/health", tags=["Health"])
async def health_check() -> dict:
    """
    Проверка здоровья приложения
    
    Returns:
        dict: Статус приложения
    """
    return {
        "status": "healthy",
        "items_count": len(warehouse_items_db)
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
