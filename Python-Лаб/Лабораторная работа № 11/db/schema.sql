-- Схема базы данных автосервиса (лабораторная №11, вариант 7 - Автосервис, Car)
-- Приложение: PostgreSQL

-- Таблица клиентов
CREATE TABLE IF NOT EXISTS clients (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    phone VARCHAR(30) UNIQUE NOT NULL,
    email VARCHAR(200)
);

-- Таблица автомобилей (основная сущность)
CREATE TABLE IF NOT EXISTS cars (
    id SERIAL PRIMARY KEY,
    brand VARCHAR(100) NOT NULL,
    model VARCHAR(100) NOT NULL,
    year INT CHECK (year >= 1886),
    owner_id INT NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
    mileage INT NOT NULL CHECK (mileage >= 0) DEFAULT 0,
    status VARCHAR(50) NOT NULL DEFAULT 'готов',
    UNIQUE (brand, model, owner_id)
);

-- Таблица деталей (запчасти)
CREATE TABLE IF NOT EXISTS parts (
    id SERIAL PRIMARY KEY,
    name VARCHAR(200) NOT NULL,
    price NUMERIC(10,2) NOT NULL CHECK (price >= 0),
    quantity INT NOT NULL CHECK (quantity >= 0) DEFAULT 0
);

-- Таблица ремонтных заказов (связь с автомобилем N:1)
CREATE TABLE IF NOT EXISTS repair_orders (
    id SERIAL PRIMARY KEY,
    car_id INT NOT NULL REFERENCES cars(id) ON DELETE CASCADE,
    description TEXT,
    status VARCHAR(50) NOT NULL DEFAULT 'открыт',
    created_at TIMESTAMP DEFAULT NOW()
);

-- Промежуточная таблица заказ <-> детали (связь N:M)
CREATE TABLE IF NOT EXISTS order_parts (
    order_id INT NOT NULL REFERENCES repair_orders(id) ON DELETE CASCADE,
    part_id INT NOT NULL REFERENCES parts(id) ON DELETE CASCADE,
    quantity INT NOT NULL CHECK (quantity > 0),
    PRIMARY KEY (order_id, part_id)
);

-- Индексы
CREATE INDEX IF NOT EXISTS idx_cars_brand ON cars(brand);
CREATE INDEX IF NOT EXISTS idx_orders_status ON repair_orders(status);
CREATE INDEX IF NOT EXISTS idx_cars_owner ON cars(owner_id);