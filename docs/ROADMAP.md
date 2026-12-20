# Roadmap (post-MVP)

## v0.2 — Multi-source rates
- [ ] Таблица `rate_sources` (id, name, url, priority, is_active)
- [ ] Колонка `source_id` в `exchange_rates` (миграция)
- [ ] 2–3 источника (open.er-api.com, cbrf.ru, ECB)
- [ ] `/rates?source=...`, группировка по источнику
- [ ] TTL курса, алерт на «источник отстал»
- [ ] Тесты: расхождения между источниками, свежесть, сбой одного из источников

## v0.3 — Best rate per country
- [ ] Таблица `providers` (bank, country, currency, rate_buy, rate_sell, fee)
- [ ] Сид 5–10 провайдеров одной страны
- [ ] `/rates/best?from=USD&to=RUB&country=RU`
- [ ] Тесты: сортировка, ничья, нет данных, комиссии

## v0.4 — Global (отдельный проект)
- [ ] много стран, юридические ограничения, реальные комиссии