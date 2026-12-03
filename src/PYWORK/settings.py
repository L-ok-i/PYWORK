from pathlib import Path
from datetime import timedelta
import environ
import os
from celery.schedules import crontab


# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent
ENV = environ.Env(DEBUG=(bool, False))
environ.Env.read_env(BASE_DIR.parent / ".env")

# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/6.1/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = ENV("SECRET_KEY")

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = ENV("DEBUG")

ALLOWED_HOSTS = ENV.list("ALLOWED_HOSTS", cast=str)


# Application definition

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'rest_framework',
    'rest_framework_simplejwt',
    'django_extensions',
    'django_celery_beat',
    'account.apps.AccountConfig',
    'vacancy.apps.VacancyConfig',
    'scraper.apps.ScraperConfig'
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'account.middleware.ContentSecurityPolicyMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'account.middleware.RoleSelectionMiddleware',
]

ROOT_URLCONF = 'PYWORK.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [BASE_DIR / 'templates'],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
            ],
        },
    },
]

WSGI_APPLICATION = 'PYWORK.wsgi.application'


# Database
# https://docs.djangoproject.com/en/6.1/ref/settings/#databases

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.postgresql',
        'NAME': ENV("POSTGRES_NAME"),
        'USER': ENV("POSTGRES_USER_NAME"),
        'PASSWORD': ENV("POSTGRES_PASSWORD"),
        'HOST': ENV("POSTGRES_HOST"),
        'PORT': ENV("POSTGRES_PORT"),
    }
}


# Password validation
# https://docs.djangoproject.com/en/6.1/ref/settings/#auth-password-validators

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# Custom user model
AUTH_USER_MODEL = 'account.User'

# Authentication backends
AUTHENTICATION_BACKENDS = [
    'account.backends.CodeAuthBackend',
    'django.contrib.auth.backends.ModelBackend',
]

# Internationalization
# https://docs.djangoproject.com/en/6.1/topics/i18n/

LANGUAGE_CODE = 'ru'

TIME_ZONE = 'Europe/Moscow'

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/6.1/howto/static-files/

STATIC_URL = '/static/'

STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_ROOT = os.path.join(BASE_DIR, 'media')
MEDIA_URL = '/media/'

# Auth redirects
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'profile'
LOGOUT_REDIRECT_URL = 'login'

# DRF + SimpleJWT
REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': (
        'rest_framework_simplejwt.authentication.JWTAuthentication',
    ),
    'DEFAULT_PERMISSION_CLASSES': (
        'rest_framework.permissions.IsAuthenticated',
    ),
}

SIMPLE_JWT = {
    'ACCESS_TOKEN_LIFETIME': timedelta(minutes=60),
    'REFRESH_TOKEN_LIFETIME': timedelta(days=7),
}

SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_AGE = 604800
SESSION_EXPIRE_AT_BROWSER_CLOSE = False
SESSION_COOKIE_SAMESITE = 'Lax'



# Email
EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
EMAIL_HOST = ENV("EMAIL_HOST")
EMAIL_PORT = ENV.int("EMAIL_PORT")
EMAIL_HOST_USER = ENV("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = ENV("EMAIL_HOST_PASSWORD")
EMAIL_USE_SSL = ENV.bool("EMAIL_USE_SSL")
EMAIL_USE_TLS = ENV.bool("EMAIL_USE_TLS")
DEFAULT_FROM_EMAIL = ENV("DEFAULT_FROM_EMAIL")

SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin-allow-popups'
TELEGRAM_BOT_TOKEN = ENV("TELEGRAM_BOT_TOKEN")
TELEGRAM_BOT_USERNAME = ENV("TELEGRAM_BOT_USERNAME")
TELEGRAM_LOGIN_REQUIRED_HOST = ENV("TELEGRAM_LOGIN_REQUIRED_HOST")

CACHES = {
    "default": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": ENV("REDIS_HOST"),
        "OPTIONS": {
            "CLIENT_CLASS": "django_redis.client.DefaultClient",
        }
    },
    "ratelimit": {
        "BACKEND": "django_redis.cache.RedisCache",
        "LOCATION": ENV("REDIS_HOST_RATELIMIT"),
        "OPTIONS": {"CLIENT_CLASS": "django_redis.client.DefaultClient"},
    },
}

SESSION_ENGINE = "django.contrib.sessions.backends.cache"
SESSION_CACHE_ALIAS = "default"
RATELIMIT_USE_CACHE = "ratelimit"
RATELIMIT_FAIL_OPEN = False

CELERY_BROKER_URL = ENV("CELERY_BROKER_URL")
CELERY_RESULT_BACKEND = ENV("CELERY_RESULT_BACKEND")
CELERY_TIMEZONE = 'Europe/Moscow'
DJANGO_CELERY_BEAT_TZ_AWARE = False

VACANCY_ARCHIVE_AFTER_DAYS = 30

CELERY_BEAT_SCHEDULE = {
    'hh-parser-hourly': {
        'task': 'scraper.tasks.run_hh_parser_task',
        'schedule': 3600.0,
        'kwargs': {'new': True},
    },
    'archive-stale-vacancies-daily': {
        'task': 'vacancy.tasks.archive_stale_vacancies_task',
        'schedule': crontab(hour=3, minute=0),
    },
}

# SESSION_COOKIE_SECURE = not DEBUG
# CSRF_COOKIE_SECURE = not DEBUG
# SECURE_HSTS_SECONDS = 31536000 if not DEBUG else 0
# SECURE_SSL_REDIRECT = not DEBUG
# SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https") if not DEBUG else None
# SECURE_REFERRER_POLICY = "same-origin"
# X_FRAME_OPTIONS = "DENY"
