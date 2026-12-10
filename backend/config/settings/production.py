import os

from config.static import immutable_file_test

from .base import *

DEBUG = False

SECRET_KEY = os.environ["SECRET_KEY"]

ALLOWED_HOSTS = [
    h.strip() for h in os.environ.get("ALLOWED_HOSTS", "").split(",") if h.strip()
]

CORS_ALLOWED_ORIGINS = [
    o.strip()
    for o in os.environ.get("CORS_ALLOWED_ORIGINS", "").split(",")
    if o.strip()
]

CSRF_TRUSTED_ORIGINS = [
    o.strip()
    for o in os.environ.get("CSRF_TRUSTED_ORIGINS", "").split(",")
    if o.strip()
]

STATIC_ROOT = BASE_DIR / "staticfiles"

# The Docker build puts the Vite output here. index.html is kept apart so it is
# only ever served rendered.
FRONTEND_INDEX = BASE_DIR / "frontend_templates" / "index.html"
WHITENOISE_ROOT = BASE_DIR / "frontend_dist"
WHITENOISE_MAX_AGE = 60 * 60 * 24
WHITENOISE_IMMUTABLE_FILE_TEST = immutable_file_test

# Hashed filenames let WhiteNoise serve static files as immutable.
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

# JSON only, so a cached response can never be the browsable-API HTML page.
REST_FRAMEWORK = {
    **REST_FRAMEWORK,
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
}

db_option = os.environ.get("DATABASE", "sqlite").lower()
if db_option == "postgres":
    required = {
        "SQL_DATABASE": None,
        "SQL_HOST": None,
        "SQL_USER": None,
        "SQL_PASSWORD": None,
    }
    for var in required:
        if not os.environ.get(var):
            raise ValueError(f"{var} environment variable not set.")
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ["SQL_DATABASE"],
            "HOST": os.environ["SQL_HOST"],
            "PORT": os.environ.get("SQL_PORT", "5432"),
            "USER": os.environ["SQL_USER"],
            "PASSWORD": os.environ["SQL_PASSWORD"],
        }
    }
elif db_option != "sqlite":
    raise ValueError(
        f"Invalid DATABASE value '{db_option}'. Must be 'sqlite' or 'postgres'."
    )
