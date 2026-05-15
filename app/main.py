from fastapi import FastAPI, HTTPException, status, Depends
from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import Column, Integer, String, DateTime, func

from .database import Base, engine, get_db

# ============================================================================
# SQLAlchemy Models
# ============================================================================

class WarehouseItemDB(Base):
    """SQLAlchemy модель товара на складе"""
    __tablename__ = "items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False)
    sku = Column(String, unique=True, index=True, nullable=False)
    category = Column(String, nullable=False)
    quantity = Column(Integer, default=0, nullable=False)
    location = Column(String, nullable=False)
    reserved_quantity = Column(Integer, default=0, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())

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
    """Модель товара на складе (для ответов API)"""
    id: int
    name: str
    sku: str
    category: str
    quantity: int
    location: str
    reserved_quantity: int
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


from contextlib import asynccontextmanager

# ============================================================================
# Lifespan
# ============================================================================

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Создание таблиц в базе данных при запуске
    Base.metadata.create_all(bind=engine)
    yield

# ============================================================================
# FastAPI Application
# ============================================================================

app = FastAPI(
    title="Warehouse Management API",
    description="API для управления товарами на складе",
    version="1.0.0",
    lifespan=lifespan
)

# ============================================================================
# API Endpoints - CRUD операции
# ============================================================================

@app.get("/items", response_model=List[WarehouseItem], tags=["Items"])
async def get_all_items(db: Session = Depends(get_db)) -> List[WarehouseItemDB]:
    """Получить список всех товаров на складе"""
    return db.query(WarehouseItemDB).all()


@app.post(
    "/items",
    response_model=WarehouseItem,
    status_code=status.HTTP_201_CREATED,
    tags=["Items"]
)
async def create_item(item: WarehouseItemCreate, db: Session = Depends(get_db)) -> WarehouseItemDB:
    """Создать новый товар на складе"""
    
    # Проверка уникальности SKU
    db_item = db.query(WarehouseItemDB).filter(WarehouseItemDB.sku == item.sku).first()
    if db_item:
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
    
    new_item = WarehouseItemDB(**item.model_dump())
    db.add(new_item)
    db.commit()
    db.refresh(new_item)
    
    return new_item


@app.get("/items/{item_id}", response_model=WarehouseItem, tags=["Items"])
async def get_item(item_id: int, db: Session = Depends(get_db)) -> WarehouseItemDB:
    """Получить товар по ID"""
    db_item = db.query(WarehouseItemDB).filter(WarehouseItemDB.id == item_id).first()
    if not db_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Товар с ID {item_id} не найден"
        )
    return db_item


@app.put("/items/{item_id}", response_model=WarehouseItem, tags=["Items"])
async def update_item(item_id: int, item: WarehouseItemUpdate, db: Session = Depends(get_db)) -> WarehouseItemDB:
    """Обновить товар на складе"""
    db_item = db.query(WarehouseItemDB).filter(WarehouseItemDB.id == item_id).first()
    if not db_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Товар с ID {item_id} не найден"
        )
    
    update_data = item.model_dump(exclude_unset=True)
    
    # Проверка уникальности SKU при изменении
    if "sku" in update_data and update_data["sku"] != db_item.sku:
        sku_exists = db.query(WarehouseItemDB).filter(WarehouseItemDB.sku == update_data["sku"]).first()
        if sku_exists:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Товар с артикулом '{update_data['sku']}' уже существует"
            )
    
    # Проверка валидации при обновлении quantity/reserved_quantity
    new_quantity = update_data.get("quantity", db_item.quantity)
    new_reserved = update_data.get("reserved_quantity", db_item.reserved_quantity)
    
    if new_reserved > new_quantity:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Зарезервированное количество не может превышать общее количество"
        )
    
    # Применить обновления
    for field, value in update_data.items():
        setattr(db_item, field, value)
    
    db.commit()
    db.refresh(db_item)
    
    return db_item


@app.delete("/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT, tags=["Items"])
async def delete_item(item_id: int, db: Session = Depends(get_db)) -> None:
    """Удалить товар со склада"""
    db_item = db.query(WarehouseItemDB).filter(WarehouseItemDB.id == item_id).first()
    if not db_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Товар с ID {item_id} не найден"
        )
    db.delete(db_item)
    db.commit()


# ============================================================================
# Health Check
# ============================================================================

@app.get("/health", tags=["Health"])
async def health_check(db: Session = Depends(get_db)) -> dict:
    """Проверка здоровья приложения"""
    items_count = db.query(WarehouseItemDB).count()
    return {
        "status": "healthy",
        "items_count": items_count
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
