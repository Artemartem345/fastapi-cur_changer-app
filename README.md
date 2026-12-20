# Currency Exchange API

Бэкенд-сервис для курсов валют и конвертации: список всех фиатных валют мира,
актуальные курсы, история курсов, точечная конвертация (Decimal), JWT-аутентификация.

## Стек

- **Python 3.15**, **FastAPI**
- **SQLAlchemy 2.0** + **PostgreSQL 17**
- **Alembic** (миграции)
- **Pydantic v2** + pydantic-settings
- **JWT** (PyJWT, access + refresh), **argon2** (pwdlib)
- **Docker** / docker-compose

## Как запустить

### 1. Подготовка

```bash
git clone <repo>
cd currency-exchange-api
cp .env.example .env