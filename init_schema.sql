-- Скрипт создания таблиц для системы учета поставок

-- 1. Таблица поставок (Supplies)
-- Одна поставка может содержать много товаров
CREATE TABLE IF NOT EXISTS supplies (
    id SERIAL PRIMARY KEY,
    supply_number VARCHAR(50) UNIQUE NOT NULL, -- Номер накладной/поставки
    supplier_name VARCHAR(255) NOT NULL,      -- Название поставщика
    status VARCHAR(50) DEFAULT 'pending',     -- Статус: pending, received, cancelled
    arrival_date TIMESTAMP WITH TIME ZONE,    -- Ожидаемая или фактическая дата прибытия
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. Таблица товаров (Products)
-- Каждый товар связан с конкретной поставкой
CREATE TABLE IF NOT EXISTS products (
    id SERIAL PRIMARY KEY,
    supply_id INTEGER REFERENCES supplies(id) ON DELETE CASCADE, -- Внешний ключ на поставку
    name VARCHAR(255) NOT NULL,
    sku VARCHAR(100) UNIQUE NOT NULL,      -- Артикул (уникальный)
    category VARCHAR(100) NOT NULL,        -- Категория товара
    quantity INTEGER DEFAULT 0 CHECK (quantity >= 0),
    price DECIMAL(10, 2) DEFAULT 0.00,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 3. Создание индексов для оптимизации поиска
-- Индекс на SKU необходим для быстрого поиска конкретного товара
CREATE INDEX IF NOT EXISTS idx_products_sku ON products(sku);

-- Индекс на категорию полезен для фильтрации товаров по группам
CREATE INDEX IF NOT EXISTS idx_products_category ON products(category);

-- Индекс на внешний ключ также рекомендуется для ускорения JOIN-запросов
CREATE INDEX IF NOT EXISTS idx_products_supply_id ON products(supply_id);

-- Комментарий к таблицам
COMMENT ON TABLE supplies IS 'Таблица учета входящих поставок';
COMMENT ON TABLE products IS 'Таблица товаров, привязанных к поставкам';
