-- Учебный запрос. Подставь id пользователя из своей локальной базы вместо 1.
-- В приложении этот параметр должен приходить из авторизованной сессии.
SELECT h.id, h.created_at, src.code AS from_currency, h.amount,
       dst.code AS to_currency, h.rate, h.converted_amount
FROM conversion_history AS h
JOIN currencies AS src ON src.id = h.from_currency_id
JOIN currencies AS dst ON dst.id = h.to_currency_id
WHERE h.user_id = 1 AND h.deleted_at IS NULL
ORDER BY h.created_at DESC, h.id DESC
LIMIT 20;
