# Test Backlog (TODO после MVP)

## /convert — негатив и границы
- [ ] amount = 0 / -0.0 → 422
- [ ] amount = "abc" → 422
- [ ] amount = true → 422 (bool не должен проходить в Decimal)
- [ ] from_currency: "US" (короткий) → 422
- [ ] from_currency: "USDD" (длинный) → 422
- [ ] from_currency: "usd" (нижний регистр) → 200 (нормализация)
- [ ] from_currency: "XXX" (неизвестный) → 404
- [ ] USD → USD (тождество) → rate=1
- [ ] float amount (10.5) → проверить точность округления
- [ ] пустое тело / нет поля → 422
- [ ] невалидный JSON → 422

## /rates и /rates/history — после реализации
- [ ] список курсов, фильтр по паре, история по времени

## Auth — после реализации
- [ ] register / login / refresh / me
- [ ] защищённые эндпоинты без токена → 401
- [ ] просроченный токен → 401
- [ ] роли: user не может /admin

## Инфраструктура
- [ ] CI: pytest + ruff на каждый push
- [ ] README: как поднять, env, curl-примеры, коды ошибок


## Auth — безопасность (Maintenance)
- [ ] Rate limiting на /auth/login (например 5/min по IP/email)
- [ ] Account lockout после N неверных попыток
- [ ] Логирование попыток входа (успешные/неуспешные)
- [ ] Инвалидация refresh-токенов (blacklist/rotations)
- [ ] ОТП-верификация по почте (см. выше)