# Разработка и API

## Архитектура

```mermaid
flowchart TD
    A[Пользователь] --> B[Web Interface]
    B -->|HTTP / JSON| C[FastAPI]
    C --> D[Pydantic]
    D --> E[Service Layer]
    E --> F[SQLAlchemy]
    F --> G[(PostgreSQL)]
    H[External Exchange Rate API] --> I[HTTPX]
    I --> J[Rate Validation]
    J --> F
    C --> K[Request Logging]
```

### Обработка запроса конвертации

```mermaid
sequenceDiagram
    participant U as Пользователь
    participant F as Frontend
    participant A as FastAPI
    participant S as Service
    participant D as PostgreSQL

    U->>F: Ввод суммы и выбор валют
    F->>A: POST /convert
    A->>A: Валидация данных
    A->>S: Передача параметров
    S->>D: Получение курсов валют
    D-->>S: Котировки
    S->>S: Расчёт через Decimal
    S-->>A: Результат
    A-->>F: 200 OK + JSON
    F-->>U: Отображение суммы
```

## API

### Валюты и конвертация

| Method | Endpoint | Описание |
|---|---|---|
| GET | `/health` | Проверка доступности API |
| GET | `/currencies` | Получение списка валют |
| GET | `/rates` | Получение последних курсов |
| GET | `/rates/history` | История котировок |
| POST | `/convert` | Конвертация валют |
| POST | `/offers/compare` | Сравнение предложений |

### Аутентификация

| Method | Endpoint | Описание |
|---|---|---|
| POST | `/auth/register` | Регистрация |
| POST | `/auth/login` | Аутентификация |
| POST | `/auth/refresh` | Обновление токена |
| GET | `/auth/me` | Информация о пользователе |

### Избранное

Пользователя определяет Bearer-токен. Для PUT и DELETE тело запроса не требуется.

| Метод | Путь | Результат |
|---|---|---|
| GET | `/favorites` | Валюты и пары текущего пользователя |
| PUT | `/favorites/currencies/{code}` | Сохранить валюту |
| DELETE | `/favorites/currencies/{code}` | Удалить валюту из избранного |
| PUT | `/favorites/pairs/{from_currency}/{to_currency}` | Сохранить направление обмена |
| DELETE | `/favorites/pairs/{from_currency}/{to_currency}` | Удалить направление |

Пример ответа на `GET /favorites` после добавления EUR и пары USD → RUB

```json
{
  "currencies": ["EUR"],
  "pairs": [{"from_currency": "USD", "to_currency": "RUB"}]
}
```

Успешные PUT и DELETE возвращают `204`, в том числе при повторе. Валюты и пары хранятся независимо.
Коды приводятся к верхнему регистру. При добавлении неизвестной валюты API возвращает `404`, при неверном формате кода или одинаковых валютах в паре — `422`.

При запуске через Compose миграции применяются автоматически. Для локального запуска выполните `python -m alembic upgrade head` на базе приложения.

### История конвертаций

| Method | Endpoint | Описание |
|---|---|---|
| GET | `/conversions` | Получение истории |
| GET | `/conversions/{id}` | Получение конкретного расчёта |
| POST | `/conversions` | Расчёт и сохранение |
| DELETE | `/conversions/{id}` | Скрытие записи из истории |

Для работы с персональной историей требуется Bearer-токен.

### Пример запроса

```http
POST /convert
Content-Type: application/json
```

```json
{
  "from_currency": "USD",
  "to_currency": "RUB",
  "amount": "100.00"
}
```

### Пример ответа при курсе 83.05

```http
HTTP/1.1 200 OK
```

```json
{
  "from_currency": "USD",
  "to_currency": "RUB",
  "amount": "100.00",
  "rate": "83.05",
  "converted_amount": "8305.00"
}
```

---

## Идемпотентность

При сохранении расчёта клиент передаёт уникальный
идентификатор операции в заголовке `Idempotency-Key`.

На уровне PostgreSQL реализовано составное
ограничение уникальности.

```sql
UNIQUE (user_id, idempotency_key)
```

| Сценарий | Ожидаемый HTTP-статус |
|---|---|
| Первое сохранение | 201 Created |
| Повтор идентичного запроса с тем же ключом | 200 OK |
| Изменение данных при повторном использовании ключа | 409 Conflict |
| Отсутствие обязательного ключа | 422 Unprocessable Entity |

Повторный идентичный запрос возвращает ранее сохранённый результат.

- [Реализация](../app/api/v1/conversions.py)
- [Автотесты](../tests/test_conversions_api.py)

---

## Логирование

Для каждого HTTP-запроса формируется уникальный Request ID.

В логах фиксируются:

- Идентификатор запроса.
- HTTP-метод.
- Маршрут.
- HTTP-статус.
- Время обработки запроса.

Идентификатор возвращается клиенту в заголовке `X-Request-ID`,
что позволяет сопоставить ответ API с записью в логах сервера.

---

## Continuous Integration

В репозитории настроен GitHub Actions.

В конфигурацию CI входят:

- Подготовка Python-окружения.
- Запуск PostgreSQL.
- Установка зависимостей.
- Статический анализ Ruff.
- Запуск Pytest.

[Конфигурация GitHub Actions](../.github/workflows/ci.yml)

---
