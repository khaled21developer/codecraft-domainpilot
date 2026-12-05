"""
إعدادات مشروع CodeCraft DomainPilot
كل القيم الحساسة تُقرأ من متغيرات البيئة (ملف .env) وليس من الكود.
"""
import os
from pathlib import Path

# مسار جذر المشروع
BASE_DIR = Path(__file__).resolve().parent.parent


# قراءة ملف .env يدوياً (بدون أي مكتبة إضافية)
def _load_env_file(path):
    # إذا الملف غير موجود نتجاهله
    if not path.exists():
        return
    # قراءة كل سطر بصيغة KEY=VALUE
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        # تجاهل الأسطر الفارغة والتعليقات
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        # متغيرات النظام لها الأولوية على الملف
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file(BASE_DIR / ".env")


# دوال مساعدة لقراءة القيم بأنواعها
def env(key, default=None):
    return os.environ.get(key, default)


def env_bool(key, default=False):
    return str(os.environ.get(key, default)).lower() in ("1", "true", "yes", "on")


def env_list(key, default=""):
    return [x.strip() for x in os.environ.get(key, default).split(",") if x.strip()]


# ===== الأمان الأساسي =====
DEBUG = env_bool("DJANGO_DEBUG", False)
SECRET_KEY = env("DJANGO_SECRET_KEY", "dev-only-insecure-key-change-me")
if not DEBUG and SECRET_KEY.startswith("dev-only"):
    raise RuntimeError("DJANGO_SECRET_KEY غير مضبوط. أضفه في ملف .env قبل التشغيل على السيرفر.")

ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1")
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_CSRF_TRUSTED_ORIGINS", "")

# ===== هوية المنتج =====
PRODUCT_NAME = env("PRODUCT_NAME", "CodeCraft DomainPilot")
PRODUCT_TAGLINE = env("PRODUCT_TAGLINE", "منصة إدارة الدومينات والمواقع للشركات")
COMPANY_NAME = env("COMPANY_NAME", "CodeCraft")
SUPPORT_PHONE = env("SUPPORT_PHONE", "0597085030")
SUPPORT_EMAIL = env("SUPPORT_EMAIL", "")

# ===== التطبيقات =====
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.humanize",
    # تطبيقات المشروع
    "accounts",
    "domains",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "core.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                # يمرر اسم المنتج وبيانات الشركة لكل القوالب
                "core.context_processors.branding",
            ],
        },
    },
]

WSGI_APPLICATION = "core.wsgi.application"
ASGI_APPLICATION = "core.asgi.application"

# ===== قاعدة البيانات =====
# إذا تم ضبط POSTGRES_DB نستخدم PostgreSQL، وإلا SQLite للتجربة المحلية
if env("POSTGRES_DB"):
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": env("POSTGRES_DB"),
            "USER": env("POSTGRES_USER", "postgres"),
            "PASSWORD": env("POSTGRES_PASSWORD", ""),
            "HOST": env("POSTGRES_HOST", "localhost"),
            "PORT": env("POSTGRES_PORT", "5432"),
            "CONN_MAX_AGE": 60,
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "db.sqlite3",
        }
    }

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# ===== اللغة والتوقيت =====
LANGUAGE_CODE = "ar"
TIME_ZONE = env("TIME_ZONE", "Asia/Gaza")
USE_I18N = True
USE_TZ = True
FORMAT_MODULE_PATH = ["core.formats"]

# ===== الملفات الثابتة =====
STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

# ===== تسجيل الدخول =====
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "login"

# السماح بالتسجيل الذاتي أو إغلاقه (للشركات غالباً يكون مغلقاً)
ALLOW_SIGNUP = env_bool("ALLOW_SIGNUP", True)

# ===== تنبيهات الانتهاء =====
EXPIRY_WARNING_DAYS = int(env("EXPIRY_WARNING_DAYS", "30"))
EXPIRY_CRITICAL_DAYS = int(env("EXPIRY_CRITICAL_DAYS", "7"))

# ===== البريد الإلكتروني (للتنبيهات) =====
EMAIL_BACKEND = env("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", "")
EMAIL_PORT = int(env("EMAIL_PORT", "587"))
EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env_bool("EMAIL_USE_TLS", True)
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "DomainPilot <no-reply@localhost>")

# ===== إعدادات الإنتاج =====
if not DEBUG:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env_bool("SECURE_SSL_REDIRECT", True)
    SESSION_COOKIE_SECURE = SECURE_SSL_REDIRECT
    CSRF_COOKIE_SECURE = SECURE_SSL_REDIRECT
    SECURE_HSTS_SECONDS = int(env("SECURE_HSTS_SECONDS", "0"))
    SECURE_CONTENT_TYPE_NOSNIFF = True
    X_FRAME_OPTIONS = "DENY"

# ===== السجلات =====
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": env("LOG_LEVEL", "INFO")},
}
