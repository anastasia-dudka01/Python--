-- 15 примеров SQL-запросов к базе данных автосервиса (лабораторная №11)

-- 1. SELECT - все автомобили
SELECT * FROM cars;

-- 2. WHERE - фильтрация по статусу
SELECT * FROM cars WHERE status = 'в ремонте';

-- 3. ORDER BY - сортировка по пробегу
SELECT * FROM cars ORDER BY mileage DESC;

-- 4. JOIN - автомобили с именами владельцев
SELECT c.brand, c.model, cl.name AS owner
FROM cars c
JOIN clients cl ON cl.id = c.owner_id;

-- 5. LEFT JOIN - все клиенты и их автомобили (включая без авто не найдутся)
SELECT cl.name, c.brand, c.model
FROM clients cl
LEFT JOIN cars c ON c.owner_id = cl.id;

-- 6. GROUP BY - количество автомобилей по брендам
SELECT brand, COUNT(*) AS cnt FROM cars GROUP BY brand;

-- 7. HAVING - бренды с более чем одним автомобилем
SELECT brand, COUNT(*) AS cnt
FROM cars
GROUP BY brand
HAVING COUNT(*) > 1;

-- 8. COUNT - количество заказов по статусам
SELECT status, COUNT(*) FROM repair_orders GROUP BY status;

-- 9. AVG / SUM - средний и суммарный пробег
SELECT AVG(mileage) AS avg_mileage, SUM(mileage) AS total_mileage FROM cars;

-- 10. INSERT - добавить автомобиль
INSERT INTO cars (brand, model, year, owner_id, mileage, status)
VALUES ('Mazda', 'CX-5', 2022, 1, 15000, 'готов');

-- 11. UPDATE - изменить статус заказа
UPDATE repair_orders SET status = 'выполнен' WHERE id = 2;

-- 12. DELETE - удалить запчасть с нулевым остатком
DELETE FROM parts WHERE quantity = 0;

-- 13. Подзапрос - автомобили с пробегом больше среднего
SELECT brand, model, mileage FROM cars
WHERE mileage > (SELECT AVG(mileage) FROM cars);

-- 14. Несколько условий - автомобили после 2020 года со статусом готов
SELECT * FROM cars
WHERE year > 2020 AND status = 'готов' AND mileage < 40000;

-- 15. Связь нескольких таблиц - заказы с деталями и их стоимость
SELECT ro.id AS order_id, c.brand, p.name AS part,
       op.quantity, p.price, op.quantity * p.price AS cost
FROM repair_orders ro
JOIN cars c ON c.id = ro.car_id
JOIN order_parts op ON op.order_id = ro.id
JOIN parts p ON p.id = op.part_id;