-- Самостоятельный расчёт в PostgreSQL. Таблицы приложения не нужны.
WITH amounts(amount) AS (
    VALUES (100.00), (150.00), (200.00)
), offers(name, rate, fee_percent, fixed_fee) AS (
    VALUES ('A', 92.00, 0.00, 300.00),
           ('B', 90.00, 0.00,   0.00)
), payouts AS (
    SELECT amount, name,
           round(amount * rate * (1 - fee_percent / 100) - fixed_fee, 2) AS received
    FROM amounts CROSS JOIN offers
)
SELECT amount, name, received,
       max(received) OVER (PARTITION BY amount) - received AS gap
FROM payouts
ORDER BY amount, received DESC, name;
