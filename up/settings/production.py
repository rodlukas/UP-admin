"""
Produkční konfigurace Django projektu.
Používá se pro nasazené aplikace, případně pro simulaci nasazené aplikace na lokálu (MANUAL_PRODUCTION).
Rozšiřuje základní konfiguraci ze souboru base.py.
"""

import logging
import sentry_sdk
from sentry_sdk.integrations.django import DjangoIntegration
from sentry_sdk.integrations.logging import LoggingIntegration, ignore_logger_for_events
import os

from up.sentry_scrubbing import before_send

from .base import *

ALLOWED_HOSTS = [
    "uspesnyprvnacek.fly.dev",
    "uspesnyprvnacek-test.fly.dev",
]

if SENTRY_DSN:
    sentry_sdk.init(
        environment=ENVIRONMENT,
        integrations=[
            DjangoIntegration(),
            # sentry-sdk 3 logging integraci sam nezapina a udalosti z logu ve vychozim
            # stavu nevytvari - tohle drzi chovani ze sentry-sdk 2: ERROR a vys jako
            # udalost, INFO a vys jako breadcrumb, zadne Sentry Logs
            LoggingIntegration(
                level=None, event_level=logging.ERROR, breadcrumb_level=logging.INFO
            ),
        ],
        release="%GIT_COMMIT",
        # sentry-sdk 3 ve vychozim stavu sbira vic nez drivejsi send_default_pii=False
        # (identitu uzivatele, tela HTTP pozadavku...) - tohle je nastaveni z migracniho
        # pruvodce sentry-sdk, ktere odpovida send_default_pii=False
        data_collection={
            "user_info": False,
            "http_bodies": [],
            "graphql": {"document": False, "variables": False},
            "gen_ai": {"inputs": False, "outputs": False},
            "mcp": {"inputs": False, "outputs": False},
            "database_query_data": False,
            "queues": False,
            "http_headers": {
                "request": {
                    "mode": "denylist",
                    "terms": ["forwarded", "-ip", "remote-", "via", "-user"],
                },
            },
            "cookies": {
                "mode": "denylist",
                "terms": ["forwarded", "-ip", "remote-", "via", "-user"],
            },
            "url_query_params": {
                "mode": "denylist",
                "terms": ["forwarded", "-ip", "remote-", "via", "-user"],
            },
        },
        # rekurzivni mazani citlivych klicu (Fio token v `url_secret`, heslo vnorene
        # v `attrs`), viz up/sentry_scrubbing.py
        before_send=before_send,
    )
    # gunicorn propaguje access log do rootu, odkud ho SDK bere jako breadcrumbs - radky
    # o stahovani statiky by pri stropu 100 breadcrumbu vytlacily to, co uzivatel delal
    ignore_logger_for_events("gunicorn.access")

# staticfiles backend musi zustat manifest-based, jinak by {% static %} generoval
# nehashovane URL bez cache bustingu (manifest vznika pri collectstatic,
# viz scripts/shell/release_tasks.sh)
STORAGES = {
    # "default" zachovava vychozi Django file storage (base.py zadne STORAGES nedefinuje)
    "default": {
        "BACKEND": "django.core.files.storage.FileSystemStorage",
    },
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage",
    },
}

# LocMemCache z base.py je per-proces - se 2 gunicorn workery (viz Dockerfile) tak
# kazdy drzi vlastni cache pro FIO_CACHE_KEY (api/services.py), takze se Fio API
# dotazuje az 2x castji, nez FIO_CACHE_TIMEOUT_SECONDS predpoklada, a snadno narazi
# na vlastni limit intervalu dotazovani (409). DatabaseCache je sdileny mezi procesy.
# Tabulka se zaklada pres `manage.py createcachetable`
# (scripts/shell/release_tasks.sh, release_command ve fly*.toml).
CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.db.DatabaseCache",
        "LOCATION": "django_cache",
    }
}

# Django konstanty pro bezpecnost
SESSION_COOKIE_SECURE = True
CSRF_COOKIE_SECURE = True

SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_SSL_REDIRECT = True

SECURE_HSTS_SECONDS = 63072000  # 2 roky
SECURE_HSTS_PRELOAD = True
SECURE_HSTS_INCLUDE_SUBDOMAINS = True

# pravidla pro manualni produkci (pro jeji simulaci na lokalu/build a fungovani CI)
if MANUAL_PRODUCTION:
    # jen na CI (zde se pak slozka smaze) / manualni produkci
    STATICFILES_DIRS = [os.path.join(BASE_DIR, "frontend", "build")]
    DEBUG = False
    ALLOWED_HOSTS.append("localhost")
    SECURE_SSL_REDIRECT = False
    os.environ["SENTRY_DSN"] = SENTRY_DSN  # pro JS
