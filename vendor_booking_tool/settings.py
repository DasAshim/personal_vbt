
import os
import datetime
from pathlib import Path

from decouple import config

import sys
# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent

# Quick-start development settings - unsuitable for production
# See https://docs.djangoproject.com/en/5.2/howto/deployment/checklist/

# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = 'django-insecure-&918!byhesa^2jessdx-%5%%ju6dfquuo(e_y+@hss&sk2z-5-'

TESTING = any('test' in arg or 'pytest' in arg for arg in sys.argv)
RUNNING_IN_DOCKER = os.path.exists("/.dockerenv")
RUNNING_IN_GCP = os.getenv("K_SERVICE") or os.getenv("GAE_ENV")

USING_CLOUD_SQL = (
    os.getenv("CLOUDSQL_DB_HOST") and
    os.getenv("CLOUDSQL_DB_USER") and
    os.getenv("CLOUDSQL_DB_PASSWORD") and
    os.getenv("CLOUDSQL_DB_NAME")
)

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ['*']
CORS_ALLOW_ALL_ORIGINS = True

# Application definition

INSTALLED_APPS = [
    # 'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',

    'requests',

    'corsheaders',
    'rest_framework',
    'drf_yasg',
    'drf_spectacular',
    'drf_spectacular_sidecar',

    'acl',
    'user_management',
    'master_data_management',
    'shipment_management',

    'logger',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'corsheaders.middleware.CorsMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',

    # Custom middlewares for logger
    'logger.middleware.access_logger.AccessLoggerMiddleware',
    'logger.middleware.error_logger.ErrorLoggerMiddleware'
]

if USING_CLOUD_SQL or RUNNING_IN_DOCKER or RUNNING_IN_GCP:
    MIDDLEWARE.insert(2, 'opencensus.ext.django.middleware.OpencensusMiddleware')

ROOT_URLCONF = 'vendor_booking_tool.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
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

WSGI_APPLICATION = 'vendor_booking_tool.wsgi.application'

# Database
# https://docs.djangoproject.com/en/5.2/ref/settings/#databases

# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.sqlite3',
#         'NAME': BASE_DIR / 'db.sqlite3',
#     }
# }

DATABASE_ROUTERS = ['vendor_booking_tool.db_routers.DatabaseRouter']

CONN_HEALTH_CHECKS = True
HOST = "localhost"
if os.path.exists("/.dockerenv"):
    HOST = "db"
if TESTING:
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.sqlite3',
            'NAME': BASE_DIR / 'testdb.sqlite3'
        }
        # 'contenttypes_session_db': {
        #     'ENGINE': 'django.db.backends.sqlite3',
        #     'NAME': BASE_DIR / 'contenttypes_database.sqlite3',
        # },
        # 'client_test_db': {
        #     'ENGINE': 'django.db.backends.sqlite3',
        #     'NAME': BASE_DIR / 'client_test_db.sqlite3'
        # }
    }
elif USING_CLOUD_SQL:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.getenv("CLOUDSQL_DB_NAME"),
            "USER": os.getenv("CLOUDSQL_DB_USER"),
            "PASSWORD": os.getenv("CLOUDSQL_DB_PASSWORD"),
            "HOST": os.getenv("CLOUDSQL_DB_HOST"),
            "PORT": os.getenv("DB_PORT", "5432"),
        }
    }

elif RUNNING_IN_DOCKER:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": config("DATABASE_NAME"),
            "USER": config("DATABASE_USER"),
            "PASSWORD": config("DATABASE_PASSWORD"),
            "HOST": "db",   # Docker service name
            "PORT": config("DATABASE_PORT"),
        }
    }
else:
    DATABASES = {
        "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": config("DATABASE_NAME"),
        "USER": config("DATABASE_USER"),
        "PASSWORD": config("DATABASE_PASSWORD"),
        "HOST": HOST,  # must match docker-compose service name
        "PORT": config("DATABASE_PORT")
    },
        }

# DATABASES = {
#     'default': {
#         'ENGINE': 'django.db.backends.postgresql',
#         'NAME': 'vendor_booking_dev',
#         'USER': 'postgres',
#         'PASSWORD': '1501',
#         'HOST': 'localhost',
#         'PORT': '5432',
#     }
# }

# Password validation
# https://docs.djangoproject.com/en/5.2/ref/settings/#auth-password-validators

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

SWAGGER_SETTINGS = {
    'SECURITY_DEFINITIONS': {
        'Bearer': {
            'type': 'apiKey',
            'scheme': 'bearer',
            'name': 'Authorization',
            'in': 'header',
            'description': 'Enter your Auth0 JWT token'
        },
        'ApiKeyAuth': {
            'type': 'apiKey',
            'name': 'X-API-KEY',
            'in': 'header'
        }
    },
    'USE_SESSION_AUTH': False,  # Disable session authentication in Swagger UI
    'DOC_EXPANSION': "none"
}
SPECTACULAR_SETTINGS = {
    'TITLE': 'Vendor Booking Tool',
    'DESCRIPTION': 'Vendor Booking Application',
    'VERSION': '1.0.0',
    'SERVE_INCLUDE_SCHEMA': True,
    'SERVE_PUBLIC': True,
    'SECURITY': [
        {'Bearer': []},
        {'ApiKeyAuth': []}
    ],
    'COMPONENT_SPLIT_REQUEST': True,  # split request/response components
    'SWAGGER_UI_SETTINGS': {
        'docExpansion': 'none',  # Controls the default expansion setting for the Swagger UI.
    },
    'APPEND_COMPONENTS': {
        "securitySchemes": {
            'Bearer': {
                'type': 'apiKey',
                'name': 'Authorization',
                'in': 'header',
            },
            "ApiKeyAuth": {
                "type": "apiKey",
                "name": "X-API-KEY",
                "in": "header"
            }
        }
    }
}

AUTH_USER_MODEL = 'user_management.User'

# Internationalization
# https://docs.djangoproject.com/en/5.2/topics/i18n/

LANGUAGE_CODE = 'en-us'

TIME_ZONE = 'UTC'

USE_I18N = True

USE_TZ = True

# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.2/howto/static-files/

STATIC_URL = 'static/'
STATICFILES_DIRS = [
    BASE_DIR / 'static',
]

STATIC_ROOT = BASE_DIR / 'staticfiles'

MEDIA_ROOT = BASE_DIR / 'media'
MEDIA_URL = "/media/"

# Default primary key field type
# https://docs.djangoproject.com/en/5.2/ref/settings/#default-auto-field

DEFAULT_AUTO_FIELD = 'django.db.models.BigAutoField'

REST_FRAMEWORK = {
    'DEFAULT_AUTHENTICATION_CLASSES': [
        # 'rest_framework_simplejwt.authentication.JWTAuthentication',
        'vendor_booking_tool.custom_authentication.Auth0JWTAuthenticationBackend'
        # 'vendor_booking_tool.custom_authentication.AzureJWTAuthenticationBackend',
        # 'vendor_booking_tool.custom_authentication.MultiProviderJWTAuthenticationBackend',
    ],
    'DEFAULT_SCHEMA_CLASS': 'drf_spectacular.openapi.AutoSchema',
    'DEFAULT_PAGINATION_CLASS': 'vendor_booking_tool.utility.CustomPagination',
    'PAGE_SIZE': config('PAGE_SIZE', 50),
    'EXCEPTION_HANDLER': 'vendor_booking_tool.custom_exception_handler.error_handler',

}

SIMPLE_JWT = {
    'USER_ID_FIELD': 'email',
    'UPDATE_LAST_LOGIN': True,
    'ACCESS_TOKEN_LIFETIME': datetime.timedelta(minutes=int(config('TOKEN_TTL', '600'))),
}

GOOGLE_TOKEN_VALIDATION_TIMEOUT = 1800

LOGGING = {
    'version': 1,
    'disable_existing_loggers': False,

    # Formatters control how logs look in console or files
    'formatters': {
        'verbose': {
            'format': '[{asctime}] {levelname} {name} — {message}',
            'style': '{',
        },
        'simple': {
            'format': '{levelname} {message}',
            'style': '{',
        },
    },

    # Handlers control *where* logs go (console, file, etc.)
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'verbose',
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': os.path.join(BASE_DIR, 'logs', 'access.log'),
            'formatter': 'verbose',
        },
        'error_file': {
            'class': 'logging.FileHandler',
            'filename': os.path.join(BASE_DIR, 'logs', 'errors.log'),
            'formatter': 'verbose',
        },
        'app_file': {
            'class': 'logging.FileHandler',
            'filename': os.path.join(BASE_DIR, 'logs', 'application.log'),
            'formatter': 'verbose'
        },
    },

    # Loggers control *what* gets logged
    'loggers': {
        'django': {
            'handlers': ['console', 'file'],
            'level': 'INFO',
            'propagate': True,
        },
        'django.request': {
            'handlers': ['error_file'],
            'level': 'ERROR',
            'propagate': False,
        },
        # Optional custom app logger
        'logger': {
            'handlers': ['console', 'file'],
            'level': 'DEBUG',
            'propagate': False,
        },
        'application': {
            'handlers': ['console', 'app_file'],
            'level': 'DEBUG' if DEBUG else 'INFO',
            'propagate': False,
        },
    },
}

# CORS_ALLOW_CREDENTIALS = True
# ALLOWED_URL = config("ALLOWED_URL")
#
# CORS_ALLOWED_ORIGINS = [ALLOWED_URL]
# CSRF_TRUSTED_ORIGINS = [ALLOWED_URL]
#
# ALLOWED_URL = config("ALLOWED_URL")