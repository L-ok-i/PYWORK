# PyWork — Агрегатор Python-вакансий

[![Python Version](https://img.shields.io/badge/Python-3.12+-blue.svg?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![Django Version](https://img.shields.io/badge/Django-5.0+-092e20.svg?style=flat-square&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![FastAPI](https://img.shields.io/badge/Powered_by-Async-009688.svg?style=flat-square&logo=fastapi&logoColor=white)]()
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-15+-336791.svg?style=flat-square&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![Redis](https://img.shields.io/badge/Redis-7.0+-DC382D.svg?style=flat-square&logo=redis&logoColor=white)](https://redis.io/)
[![Celery](https://img.shields.io/badge/Celery-5.0+-37814A.svg?style=flat-square&logo=celery&logoColor=white)](https://docs.celeryq.dev/)

**PyWork** — это платформа для поиска IT-вакансий. Проект включает в себя систему личных кабинетов, умную фильтрацию, авторизацию через Telegram, а также асинхронный парсер вакансий, который автоматически обновляет базу данных каждый час.

---

## Основные возможности

### Для соискателей
- **Умный поиск и фильтрация**: Фильтры по городу, зарплате, опыту, формату работы и навыкам.
- **Личный кабинет**: Редактирование профиля, добавление резюме, опыта работы, образования и навыков.
- **Безопасная авторизация**: Вход по Email-коду и через Telegram OAuth.

---

## Технологический стек

**Backend:**
- Python 3.12+
- Django 5.0
- PostgreSQL
- Redis
- Celery + Celery Beat
- Playwright

**Frontend:**
- Django Templates
- Vanilla JavaScript
- Custom CSS

**Инфраструктура:**
- Docker / Docker Compose

---

## Архитектура проекта

Проект разделен на приложения:
- `account` — Управление пользователями, профилями (соискатели/работодатели), авторизация.
- `vacancie` — Ядро проекта: модели вакансий, навыков, фильтрация, поиск.
- `scraper` — Изолированное приложение для парсинга. Содержит парсеры, Celery-задачи.

---

## Установка и запуск

### 1. Клонирование репозитория
```bash
git clone https://github.com/L-ok-i/PYWORK.git
cd PYWORK
```

### 2. Настройка виртуального окружения ([uv](https://github.com/astral-sh/uv))
```bash
uv sync
```

### 3. Настройка переменных окружения
Создайте файл `.env` в корне проекта и заполните его по примеру:
```env
# Django
SECRET_KEY=your_secret_key_here
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost

# База данных (PostgreSQL)
POSTGRES_NAME=pywork_db
POSTGRES_USER_NAME=postgres
POSTGRES_PASSWORD=postgres
POSTGRES_HOST=127.0.0.1
POSTGRES_PORT=5432

# Redis (1 - кэш/сессии, 2 - Rate Limit, 3 - Celery Broker, 4 - Celery Backend)
REDIS_HOST=redis://127.0.0.1:6379/1
REDIS_HOST_RATELIMIT=redis://127.0.0.1:6379/2
REDIS_CELERY_BROKER=redis://127.0.0.1:6379/3
REDIS_CELERY_BACKEND=redis://127.0.0.1:6379/4

# Telegram OAuth
TELEGRAM_BOT_TOKEN=your_bot_token
TELEGRAM_BOT_USERNAME=your_bot_username
TELEGRAM_LOGIN_REQUIRED_HOST=127.0.0.1

# Email (для отправки кодов)
EMAIL_HOST=smtp.gmail.com
EMAIL_PORT=587
EMAIL_HOST_USER=your_email@gmail.com
EMAIL_HOST_PASSWORD=your_app_password
EMAIL_USE_TLS=True
DEFAULT_FROM_EMAIL=PyWork <your_email@gmail.com>
```

### 4. Установка браузера для Playwright
```bash
uv run playwright install chromium
```

### 5. Миграции и создание суперпользователя
```bash
uv run manage.py migrate
uv run manage.py createsuperuser
```

### 6. Запуск

**Терминал 1: Django-сервер**
```bash
uv run manage.py runserver 127.0.0.1:80
```

**Терминал 2: Celery Worker**
> На Windows обязателен флаг `--pool=solo`
```bash
uv run celery -A PYWORK worker -l info --pool=solo
```

**Терминал 3: Celery Beat**
```bash
uv run celery -A PYWORK beat -l info
```

