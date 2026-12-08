"""
A Gépraktár katalógus Django beállításai.

Minden érzékeny vagy környezetfüggő érték (titkos kulcs, adatbázis, email)
környezeti változóból jön, helyben a .env fájlból. Titkot SOHA nem írunk a kódba!
"""
import os
import sys
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

# A projekt gyökérmappája (ahol a manage.py van)
BASE_DIR = Path(__file__).resolve().parent.parent

# A .env fájl változóinak beolvasása (ha létezik)
load_dotenv(BASE_DIR / ".env")


def env_bool(nev, alapertek=False):
    """Igaz/hamis környezeti változó beolvasása ('1', 'true', 'yes', 'on' = igaz)."""
    ertek = os.environ.get(nev)
    if ertek is None:
        return alapertek
    return ertek.strip().lower() in ("1", "true", "yes", "on")


def env_lista(nev, alapertek=""):
    """Vesszővel elválasztott környezeti változó listává alakítása."""
    return [elem.strip() for elem in os.environ.get(nev, alapertek).split(",") if elem.strip()]


# --- Alap biztonsági beállítások -------------------------------------------

DEBUG = env_bool("DEBUG", False)  # élesben MINDIG False!

SECRET_KEY = os.environ.get("SECRET_KEY", "")
if not SECRET_KEY:
    if DEBUG:
        # Csak fejlesztéshez: ideiglenes kulcs, hogy induljon a projekt
        SECRET_KEY = "fejlesztesi-kulcs-ne-hasznald-elesben"
    else:
        from django.core.exceptions import ImproperlyConfigured
        raise ImproperlyConfigured("Hiányzik a SECRET_KEY környezeti változó! Lásd: .env.example")

ALLOWED_HOSTS = env_lista("ALLOWED_HOSTS", "localhost,127.0.0.1" if DEBUG else "")
# Az űrlapok (pl. az admin belépés) ellenőrzéséhez kell. Teljes cím, séma nélkül nem jó:
#   IP-n, HTTP-n:   CSRF_TRUSTED_ORIGINS=http://1.2.3.4
#   Domainnel:      CSRF_TRUSTED_ORIGINS=https://pelda.hu,https://www.pelda.hu
CSRF_TRUSTED_ORIGINS = env_lista("CSRF_TRUSTED_ORIGINS")

# --- HTTPS beállítások ------------------------------------------------------
# Amíg nincs domain és tanúsítvány (csak IP-n, sima HTTP-n fut az oldal),
# a HTTPS marad False, különben az admin belépés nem működne.
# Ha a domain és a certbot kész, állítsd True-ra a .env-ben (lásd TELEPITES_ORACLE.md).
HTTPS = env_bool("HTTPS", False)
if HTTPS:
    SECURE_SSL_REDIRECT = True                  # http -> https átirányítás
    SESSION_COOKIE_SECURE = True                # a süti csak HTTPS-en megy
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = 31536000              # a böngésző 1 évig csak HTTPS-t használ
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    # A Nginx jelzi, hogy az eredeti kérés HTTPS volt (X-Forwarded-Proto fejléc)
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")

SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "DENY"

# --- Alkalmazások -----------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "shop",  # a katalógus saját alkalmazása
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # statikus fájlok kiszolgálása
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "gepraktar_site.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],  # a közös sablonok (base.html stb.)
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "shop.context_processors.bolt",  # bolt adatok minden oldalon
            ],
        },
    },
]

WSGI_APPLICATION = "gepraktar_site.wsgi.application"

# --- Adatbázis --------------------------------------------------------------
# Alapból SQLite. PostgreSQL-hez állítsd be a DATABASE_URL-t, pl.:
# DATABASE_URL=postgres://felhasznalo:jelszo@localhost:5432/gepraktar
DATABASES = {
    "default": dj_database_url.parse(
        os.environ.get("DATABASE_URL") or f"sqlite:///{BASE_DIR / 'db.sqlite3'}",
        conn_max_age=600,
    )
}

# --- Jelszó-ellenőrzés ------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# --- Nyelv és idő -----------------------------------------------------------

LANGUAGE_CODE = "hu"
TIME_ZONE = "Europe/Budapest"
USE_I18N = True
USE_TZ = True

# --- Statikus és feltöltött fájlok ------------------------------------------

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]       # a fejlesztés közbeni statikus fájlok
STATIC_ROOT = BASE_DIR / "staticfiles"         # ide gyűjti a collectstatic (élesben)

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"                # ide kerülnek a termékképek (feltöltés)

# Teszteléskor nincs collectstatic, ezért egyszerű statikus tároló kell.
TESTING = "test" in sys.argv

STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    # Élesben tömörített, verziózott statikus fájlok (gyorsabb oldal)
    "staticfiles": {
        "BACKEND": (
            "django.contrib.staticfiles.storage.StaticFilesStorage"
            if (DEBUG or TESTING)
            else "whitenoise.storage.CompressedManifestStaticFilesStorage"
        )
    },
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- A bolt adatai (a sablonokban és emailekben használjuk) -------------------

BOLT_NEV = "Gépraktár"
BOLT_EMAIL = os.environ.get("BOLT_EMAIL", "gepraktareu81@gmail.com")
BOLT_TELEFON = os.environ.get("BOLT_TELEFON", "+36-20-327-1383")


# --- Naplózás (a gunicorn/systemd journalba kerül) -----------------------------

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {"console": {"class": "logging.StreamHandler"}},
    "root": {"handlers": ["console"], "level": os.environ.get("LOG_LEVEL", "INFO")},
}
