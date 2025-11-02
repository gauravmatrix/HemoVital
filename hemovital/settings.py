"""
Django settings for hemovital project.
"""

from pathlib import Path
import os
from django.contrib.messages import constants as messages
import environ

# Initialize environment variables
env = environ.Env()
environ.Env.read_env()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = env('SECRET_KEY', default='django-insecure-development-key-change-in-production')

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = env.bool('DEBUG', default=True)

ALLOWED_HOSTS = env.list('ALLOWED_HOSTS', default=['localhost', '127.0.0.1'])

# ============================================================================ #
# APPLICATION DEFINITION
# ============================================================================ #

INSTALLED_APPS = [
    # Django Core Apps
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    
    # Third Party Apps
    'django.contrib.humanize',  # For human-readable formatting
    
    # Local Apps
    'core.apps.CoreConfig',  # Main HemoVital application
]

# ============================================================================ #
# MIDDLEWARE
# ============================================================================ #

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

# ============================================================================ #
# URL CONFIGURATION
# ============================================================================ #

ROOT_URLCONF = 'hemovital.urls'

# ============================================================================ #
# TEMPLATES CONFIGURATION
# ============================================================================ #

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [
            BASE_DIR / 'templates',
        ],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.debug',
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.context_processors.global_settings',  # Custom context processor
            ],
        },
    },
]

# ============================================================================ #
# WSGI CONFIGURATION
# ============================================================================ #

WSGI_APPLICATION = 'hemovital.wsgi.application'

# ============================================================================ #
# DATABASE CONFIGURATION
# ============================================================================ #

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

# PostgreSQL configuration for production (uncomment when deploying)
# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.postgresql',
#         'NAME': env('DB_NAME', default='hemovital_db'),
#         'USER': env('DB_USER', default='hemovital_user'),
#         'PASSWORD': env('DB_PASSWORD', default=''),
#         'HOST': env('DB_HOST', default='localhost'),
#         'PORT': env('DB_PORT', default='5432'),
#     }
# }

# ============================================================================ #
# PASSWORD VALIDATION
# ============================================================================ #

AUTH_PASSWORD_VALIDATORS = [
    {
        'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator',
        'OPTIONS': {
            'min_length': 8,
        }
    },
    {
        'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator',
    },
    {
        'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator',
    },
]

# ============================================================================ #
# INTERNATIONALIZATION
# ============================================================================ #

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'Asia/Kolkata'  # Changed to IST for Indian users

USE_I18N = True

USE_TZ = True

# ============================================================================ #
# STATIC FILES CONFIGURATION
# ============================================================================ #

STATIC_URL = '/static/'

STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

STATIC_ROOT = BASE_DIR / 'staticfiles'

# ============================================================================ #
# MEDIA FILES CONFIGURATION
# ============================================================================ #

MEDIA_URL = '/media/'

MEDIA_ROOT = BASE_DIR / 'media'

# ============================================================================ #
# DEFAULT AUTO FIELD
# ============================================================================ #

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

# ============================================================================ #
# CUSTOM USER MODEL
# ============================================================================ #

AUTH_USER_MODEL = 'core.CustomUser'

# ============================================================================ #
# AUTHENTICATION CONFIGURATION
# ============================================================================ #

LOGIN_URL = 'core:login'
LOGIN_REDIRECT_URL = 'core:dashboard_redirect'
LOGOUT_REDIRECT_URL = '/'

# Session configuration
SESSION_COOKIE_AGE = 1209600  # 2 weeks in seconds
SESSION_SAVE_EVERY_REQUEST = True

# ============================================================================ #
# EMAIL CONFIGURATION
# ============================================================================ #

# Email backend for development
if DEBUG:
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'
else:
    # Production email configuration
    EMAIL_BACKEND = 'django.core.mail.backends.smtp.EmailBackend'
    EMAIL_HOST = env('EMAIL_HOST', default='smtp.gmail.com')
    EMAIL_PORT = env.int('EMAIL_PORT', default=587)
    EMAIL_USE_TLS = env.bool('EMAIL_USE_TLS', default=True)
    EMAIL_HOST_USER = env('EMAIL_HOST_USER', default='')
    EMAIL_HOST_PASSWORD = env('EMAIL_HOST_PASSWORD', default='')
    DEFAULT_FROM_EMAIL = env('DEFAULT_FROM_EMAIL', default='HemoVital <noreply@hemovital.com>')

# ============================================================================ #
# SECURITY CONFIGURATION
# ============================================================================ #

# Security settings for production
if not DEBUG:
    SECURE_BROWSER_XSS_FILTER = True
    SECURE_CONTENT_TYPE_NOSNIFF = True
    SECURE_HSTS_SECONDS = 31536000  # 1 year
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = True
    SECURE_SSL_REDIRECT = True
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')

# ============================================================================ #
# MESSAGE CONFIGURATION
# ============================================================================ #

MESSAGE_TAGS = {
    messages.DEBUG: 'secondary',
    messages.INFO: 'info',
    messages.SUCCESS: 'success',
    messages.WARNING: 'warning',
    messages.ERROR: 'danger',
}

# ============================================================================ #
# CUSTOM CONFIGURATION
# ============================================================================ #

# OpenAI Configuration
GEMINI_API_KEY = env('GEMINI_API_KEY', default='sk-xxxxxxxxxxxxxxxxxxxxxxxxxxxx')

# File upload restrictions
DATA_UPLOAD_MAX_MEMORY_SIZE = 10485760  # 10MB
FILE_UPLOAD_MAX_MEMORY_SIZE = 10485760  # 10MB

# Cache configuration (for production)
CACHES = {
    'default': {
        'BACKEND': 'django.core.cache.backends.locmem.LocMemCache',
        'LOCATION': 'unique-snowflake',
    }
}

# For production Redis cache (uncomment when needed)
# CACHES = {
#     'default': {
#         'BACKEND': 'django_redis.cache.RedisCache',
#         'LOCATION': env('REDIS_URL', default='redis://127.0.0.1:6379/1'),
#         'OPTIONS': {
#             'CLIENT_CLASS': 'django_redis.client.DefaultClient',
#         }
#     }
# }

# Logging configuration
LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'verbose': {
            'format': '{levelname} {asctime} {module} {process:d} {thread:d} {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },
    'handlers': {
        'file': {
            'level': 'INFO',
            'class': 'logging.FileHandler',
            'filename': BASE_DIR / 'hemovital.log',
            'formatter': 'verbose',
        },
        'console': {
            'level': 'DEBUG',
            'class': 'logging.StreamHandler',
            'formatter': 'simple',
        },
    },
    'root': {
        'handlers': ['console'],
        'level': 'INFO',
    },
    'loggers': {
        'django': {
            'handlers': ['file', 'console'],
            'level': 'INFO',
            'propagate': False,
        },
        'core': {
            'handlers': ['file', 'console'],
            'level': 'DEBUG',
            'propagate': False,
        },
    },
}

# ============================================================================ #
# CUSTOM APPLICATION SETTINGS
# ============================================================================ #

# HemoVital specific settings
HEMOVITAL_SETTINGS = {
    'MAX_REQUESTS_PER_DAY': 10,
    'DONATION_GAP_DAYS': 90,
    'DEFAULT_SEARCH_RADIUS_KM': 25,
    'EMERGENCY_CONTACT': '+91-9876543210',
    'SUPPORT_EMAIL': 'support@hemovital.com',
    'MAX_FILE_UPLOAD_SIZE': 5,  # in MB
}

# ============================================================================ #
# ENVIRONMENT SPECIFIC SETTINGS
# ============================================================================ #

# Development specific settings
if DEBUG:
    # Add debug toolbar if installed
    try:
        import debug_toolbar
        INSTALLED_APPS += ['debug_toolbar']
        MIDDLEWARE += ['debug_toolbar.middleware.DebugToolbarMiddleware']
        INTERNAL_IPS = ['127.0.0.1']
    except ImportError:
        pass
    
    # Development email configuration
    EMAIL_BACKEND = 'django.core.mail.backends.console.EmailBackend'

# Production specific settings
else:
    # Add security middleware
    MIDDLEWARE.insert(1, 'django.middleware.security.SecurityMiddleware')
    
    # Add whitenoise for static files
    MIDDLEWARE.insert(2, 'whitenoise.middleware.WhiteNoiseMiddleware')
    
    # Compress static files
    STATICFILES_STORAGE = 'whitenoise.storage.CompressedManifestStaticFilesStorage'