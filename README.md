# Кросс — Currency Exchange API

![Python](https://img.shields.io/badge/Python-3.13%20%7C%203.15-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-17-4169E1?logo=postgresql&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.x-D71F00)
![Docker](https://img.shields.io/badge/Docker-2496ED?logo=docker&logoColor=white)
![Pytest](https://img.shields.io/badge/Pytest-0A9EDC?logo=pytest&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?logo=javascript&logoColor=black)

Веб-приложение для конвертации валют, сравнения условий обмена
с учётом комиссий и сохранения истории расчётов.

Проект разработан для практического изучения backend-разработки,
REST API, реляционных баз данных и автоматизации тестирования.

[Возможности](#возможности) ·
[Архитектура](#архитектура) ·
[Запуск](#запуск) ·
[API](#api) ·
[Тестирование](#тестирование)

---

## Возможности

- Конвертация валют по сохранённым курсам.
- Расчёт кросс-курсов через USD.
- Сравнение предложений с учётом фиксированных и процентных комиссий.
- Получение курсов из внешнего API.
- Хранение исторических котировок.
- Регистрация и JWT-аутентификация.
- Персональная история конвертаций.
- Защита от повторного сохранения операций.
- Валидация входных данных.
- Логирование HTTP-запросов.
- Адаптивный веб-интерфейс.
- Интерактивная документация Swagger UI.

Приложение предназначено для расчётов и не выполняет реальные
денежные переводы.

## Пример использования

Пользователь планирует обменять 100 USD на российские рубли.

| Предложение | Курс USD/RUB | Комиссия | Итоговая сумма |
|---|---:|---:|---:|
| Обменник A | 92.00 | 300 RUB | 8 900 RUB |
| Обменник B | 90.00 | 0 RUB | **9 000 RUB** |

Несмотря на более высокий курс первого обменника, второе предложение
позволяет получить на 100 рублей больше.

Пользователь самостоятельно вводит условия обмена.
Сервис рассчитывает итоговые суммы и сортирует предложения по выгоде.

### Формула расчёта

```text
Gross = Amount × Rate

PercentFee = Gross × FeePercent / 100

Net = Gross − PercentFee − FixedFee
```

Для денежных вычислений используется Decimal.
Результат округляется до двух знаков после запятой
с применением ROUND_HALF_UP.

---

## Технологии

| Компонент | Технологии |
|---|---|
| Backend | Python, FastAPI |
| Frontend | HTML5, CSS3, JavaScript |
| Database | PostgreSQL 17 |
| ORM | SQLAlchemy |
| Миграции | Alembic |
| Валидация | Pydantic |
| Аутентификация | JWT, PyJWT |
| Хеширование паролей | Argon2, pwdlib |
| HTTP-клиент | HTTPX |
| Автотесты | Pytest, FastAPI TestClient |
| Контейнеризация | Docker, Docker Compose |
| CI | GitHub Actions |
| Статический анализ | Ruff |
| Документация | OpenAPI, Swagger UI, ReDoc |

---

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

## Структура проекта

```text
currency-exchange-api/
├── app/
│   ├── api/v1/          # REST API
│   ├── core/            # Настройки и безопасность
│   ├── db/              # Подключение к PostgreSQL
│   ├── models/          # ORM-модели
│   ├── schemas/         # Pydantic-схемы
│   ├── services/        # Бизнес-логика
│   ├── index.html       # Веб-интерфейс
│   └── main.py          # Точка входа
├── alembic/
│   └── versions/        # Миграции БД
├── scripts/             # Загрузка и обновление данных
├── tests/               # Автоматизированные тесты
├── docs/                # Документация
├── .github/workflows/   # GitHub Actions
├── docker-compose.yaml
├── Dockerfile
├── alembic.ini
├── pyproject.toml
└── README.md
```

---

## Запуск

### Быстрый старт с Docker

Установите Docker Desktop или Docker Engine с плагином Compose v2 и запустите Docker.
Для первой сборки нужен интернет. Отдельно устанавливать Python и PostgreSQL или
создавать `.env` не требуется. Скачайте и распакуйте ZIP с GitHub или клонируйте проект.

```bash
git clone https://github.com/Artemartem345/fastapi-cur_changer-app.git currency-exchange-api

cd currency-exchange-api
```

Из корня проекта выполните одну команду.

```bash
docker compose up --build -d --wait
```

Откройте [Кросс](http://127.0.0.1:8001/) или [Swagger UI](http://127.0.0.1:8001/docs).
Для проверки выберите USD → RUB и введите 100. Для сохранения расчёта войдите или
зарегистрируйтесь. Если порт занят, укажите `KROSS_PORT=8080` в файле `.env`,
повторите команду и откройте http://127.0.0.1:8080/.

Compose запускает PostgreSQL 17 и приложение на Python 3.13. После готовности
базы приложение применяет миграции Alembic. При пустой таблице курсов оно
запрашивает котировки USD у [ExchangeRate-API](https://www.exchangerate-api.com/).
Если источник недоступен или ответ некорректен, используются шесть архивных
котировок от 23.12.2026. Дата показана в интерфейсе. Автообновления по расписанию нет.
Чтобы получить свежие курсы, выполните команду обновления ниже.

| Действие | Команда |
|---|---|
| Статус | `docker compose ps` |
| Логи | `docker compose logs --tail 100 app db` |
| Обновить курсы | `docker compose exec app python -m scripts.update_rates` |
| Проверить миграции | `docker compose exec app python -m alembic current --check-heads` |
| Остановить с сохранением данных | `docker compose down` |
| Запустить повторно | `docker compose up -d --wait` |

Данные хранятся в томе `pgdata`, автоматически созданный ключ JWT — в `state`.
Заданный в окружении `JWT_SECRET` имеет приоритет, кроме пустого значения и
`change-me`. Используйте случайный секрет длиной от 32 байт.
**Команда `docker compose down -v` удаляет оба тома.**
При обновлении существующей установки сохраните имя проекта Compose и сделайте
резервную копию БД до миграции.

Конфигурация рассчитана на локальную демонстрацию. Приложение слушает
только loopback на хосте. У PostgreSQL стандартные локальные реквизиты,
порт БД на хосте закрыт. Версии зависимостей Docker зафиксированы в
[requirements-docker.txt](requirements-docker.txt). При изменении зависимостей
обновите файл командой `uv pip compile pyproject.toml --python-version 3.13 --no-annotate --no-header -o requirements-docker.txt`.

### Локальная разработка без контейнера приложения

Для запуска из IDE понадобятся Python 3.13+ и PostgreSQL 17.
Если репозиторий уже скачан, начните с шага 2.

### 1. Клонирование репозитория

```bash
git clone https://github.com/Artemartem345/fastapi-cur_changer-app.git currency-exchange-api

cd currency-exchange-api
```

### 2. Виртуальное окружение

```bash
python3 -m venv .venv

source .venv/bin/activate

python -m pip install --upgrade pip

python -m pip install -e '.[dev]'
```

### 3. Настройка переменных окружения

```bash
cp -n .env.example .env
```

Необходимо настроить параметры подключения к PostgreSQL
и указать собственный JWT_SECRET.

Генерация случайного секрета для локального окружения:

```bash
python -c 'import secrets; print(secrets.token_hex(32))'
```

Файл `.env` необходимо хранить локально.

### 4. Запуск PostgreSQL

Для запуска базы данных через Docker Compose:

```bash
docker compose -f docker-compose.yaml -f compose.dev.yaml up -d --wait db
```

Если используется существующая PostgreSQL,
укажите соответствующий DATABASE_URL в `.env`
и пропустите запуск контейнера.

### 5. Применение миграций

```bash
python -m alembic upgrade head

python -m alembic current --check-heads
```

### 6. Загрузка валютных курсов

```bash
python -m scripts.seed_sample

python -m scripts.update_rates
```

Для загрузки актуальных котировок требуется подключение к интернету.

При наличии сохранённых курсов конвертация доступна
без обращения к внешнему сервису.

Источник курсов — [ExchangeRate-API](https://www.exchangerate-api.com/).

### 7. Запуск приложения

```bash
python -m uvicorn app.main:app \
    --host 127.0.0.1 \
    --port 8001 \
    --reload
```

### Адреса приложения

| Назначение | URL |
|---|---|
| Web Interface | http://127.0.0.1:8001/ |
| Swagger UI | http://127.0.0.1:8001/docs |
| ReDoc | http://127.0.0.1:8001/redoc |
| Health Check | http://127.0.0.1:8001/health |
| OpenAPI Schema | http://127.0.0.1:8001/openapi.json |

---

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

- [Реализация](app/api/v1/conversions.py)
- [Автотесты](tests/test_conversions_api.py)

---

## Тестирование

Проект содержит автоматизированные проверки API,
бизнес-логики и взаимодействия с PostgreSQL.

### Тесты целиком в Docker

```bash
docker compose -f compose.test.yaml up --build --exit-code-from tests
docker compose -f compose.test.yaml down
```

Первая команда возвращает код завершения pytest. Вторая убирает тестовые
контейнеры. Тестовая PostgreSQL использует временную файловую систему
и запускается отдельно от базы приложения. Ручная подготовка БД для этого
варианта не нужна.

### Покрываемые сценарии

- Позитивные и негативные проверки REST API.
- Проверка граничных значений.
- Валидация валютных кодов и входных данных.
- Проверка точности денежных вычислений.
- Регрессионные проверки округления.
- Проверка расчёта комиссий.
- Проверка JWT-аутентификации.
- Проверка идемпотентности.
- Проверка изоляции пользовательских данных.
- Проверка обработки ошибок внешнего API.
- Проверка корректности импорта котировок.
- Проверка логирования HTTP-запросов.
- Smoke-тестирование доступности веб-интерфейса.

### Изоляция тестовых данных

Для запуска автотестов используется отдельная база `currency_test`.

В тестовых фикстурах реализованы:

- Проверка фактического имени базы данных.
- Создание отдельной схемы для каждого теста.
- Использование транзакций и SAVEPOINT.
- Откат изменений после завершения теста.
- Подмена зависимости подключения к БД в FastAPI.

[Реализация тестовых фикстур](tests/conftest.py)

### Подготовка тестовой БД для pytest на хосте

Сначала запустите БД из шага 4 локальной разработки. Для нового тома один раз выполните команду.

```bash
docker compose exec db createdb -U currency currency_test
```

### Полный прогон

```bash
python -m pytest -v --tb=short --durations=10
```

### Проверка конвертации

```bash
python -m pytest -v \
    tests/test_convert.py \
    tests/test_convert_api.py \
    tests/test_conversion_regression.py
```

### Проверка истории операций

```bash
python -m pytest -v tests/test_conversions_api.py
```

### Статический анализ

```bash
python -m ruff check .
```

### Результат прогона в Docker

| Показатель | Результат |
|---|---:|
| Passed | 89 |
| Failed | 0 |
| Warnings | 1 |

Прогон от 23.12.2026 на Python 3.13.18 и PostgreSQL 17.12.
Число тестов меняется по мере развития проекта.

Предупреждение связано с устаревающим способом
использования HTTPX в Starlette TestClient.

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

[Конфигурация GitHub Actions](.github/workflows/ci.yml)

---

## Roadmap

- [x] REST API для конвертации валют
- [x] Интеграция с внешним API
- [x] PostgreSQL и миграции Alembic
- [x] JWT-аутентификация
- [x] Сравнение предложений обмена
- [x] История конвертаций
- [x] Идемпотентность сохранения
- [x] Изоляция тестовой БД
- [x] Backend-автотесты
- [x] Веб-интерфейс
- [ ] Автоматическое обновление котировок
- [ ] Поддержка нескольких источников курсов
- [ ] Графики изменения валютных курсов
- [ ] UI-автотесты на Playwright
- [ ] Интеграция Allure Report
- [ ] Нагрузочное тестирование
- [ ] Публичная демонстрационная версия

---

## Автор

**Артём Попов — QA Engineer**

[GitHub](https://github.com/Artemartem345)
