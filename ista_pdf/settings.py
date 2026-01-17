"""
Django settings for ista_pdf_site project.
"""
import os
from pathlib import Path
from dotenv import load_dotenv

import mimetypes

mimetypes.add_type("application/vnd.android.package-archive", ".apk", True)

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.getenv('SECRET_KEY', 'django-insecure-default-key-change-in-production')

DEBUG = os.getenv('DEBUG', 'True') == 'True'

BASE_ALLOWED_HOSTS = [
    'monecole.com',
    '.monecole.com',
    '.trae.dev',
    'localhost',
    '127.0.0.1',
]

if DEBUG:
    ALLOWED_HOSTS = ['*']
else:
    env_allowed_hosts = os.getenv('ALLOWED_HOSTS')
    if env_allowed_hosts:
        ALLOWED_HOSTS = [h.strip() for h in env_allowed_hosts.split(',') if h.strip()]
    else:
        ALLOWED_HOSTS = BASE_ALLOWED_HOSTS

CSRF_TRUSTED_ORIGINS = [
    'https://monecole.com',
    'https://www.monecole.com',
    'https://*.monecole.com',
    'https://*.trae.dev',
]

CORS_ALLOW_ALL_ORIGINS = True

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # Third party apps
    'corsheaders',
    'crispy_forms',
    'crispy_tailwind',
    'django_filters',
    'django_cleanup',
    'django_extensions',
    'django_htmx',
    
    # Local apps
    'documents.apps.DocumentsConfig',
    'school',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
    'django_htmx.middleware.HtmxMiddleware',
]

ROOT_URLCONF = 'ista_pdf.urls'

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
                'documents.context_processors.site_info',
                'school.context_processors.notifications',
            ],
        },
    },
]

WSGI_APPLICATION = 'ista_pdf.wsgi.application'

# Database
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
        'OPTIONS': {
            'timeout': 20,
        },
    }
}

# Use DATABASE_URL if provided (handle sqlite/postgres appropriately)
db_url = os.getenv('DATABASE_URL')
if db_url:
    import dj_database_url
    DATABASES['default'] = dj_database_url.parse(
        db_url,
        conn_max_age=600,
        ssl_require=('postgres' in db_url or 'postgresql' in db_url)
    )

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

LANGUAGE_CODE = 'fr-fr'
TIME_ZONE = 'Africa/Casablanca'
USE_I18N = True
USE_TZ = True

# Chemin URL des fichiers statiques (cohérent avec la config PythonAnywhere)
STATIC_URL = '/static/'
STATIC_ROOT = BASE_DIR / 'staticfiles'
# En environnement sans collectstatic (quota), éviter ManifestStaticFilesStorage
STATICFILES_STORAGE = 'whitenoise.storage.CompressedStaticFilesStorage'

MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

CRISPY_ALLOWED_TEMPLATE_PACKS = "tailwind"
CRISPY_TEMPLATE_PACK = "tailwind"

# Authentication settings
LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'school:home'
LOGOUT_REDIRECT_URL = 'login'

# File upload settings
MAX_UPLOAD_SIZE = int(os.getenv('MAX_UPLOAD_SIZE', 20971520))  # 20MB by default
FILE_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_SIZE
DATA_UPLOAD_MAX_MEMORY_SIZE = MAX_UPLOAD_SIZE

# Security settings for production
if not DEBUG:
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True

# Allow iframes for PDF viewing
# X_FRAME_OPTIONS = 'SAMEORIGIN'
X_FRAME_OPTIONS = 'ALLOWALL'

# Google Cloud Storage Configuration
gs_bucket_name = os.getenv('GS_BUCKET_NAME')
if gs_bucket_name:
    DEFAULT_FILE_STORAGE = 'storages.backends.gcloud.GoogleCloudStorage'
    GS_BUCKET_NAME = gs_bucket_name
    GS_PROJECT_ID = os.getenv('GS_PROJECT_ID')
    MEDIA_URL = f'https://storage.googleapis.com/{GS_BUCKET_NAME}/'
    # STATICFILES_STORAGE = 'storages.backends.gcloud.GoogleCloudStorage' # Optional: serve static from GCS too
