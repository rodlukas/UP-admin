"""
Čištění citlivých dat v událostech pro Sentry.

sentry-sdk 3 odstranil `EventScrubber` (a s ním volbu `event_scrubber`), takže rekurzivní
mazání citlivých klíčů dělá `before_send` tady. Seznam klíčů je výchozí seznam
`EventScrubber` ze sentry-sdk 2 (včetně PII) rozšířený o `url_secret` - tím se chování
proti verzi 2 nemění.

Proč rekurzivně: SDK posílá u chyb i lokální proměnné rámců. `url_secret`
(api/services.py) nese Fio token v URL a heslo z přihlášení leží vnořené v `attrs`
(api/tokens.py) - obojí se má smazat už tady, ne až serverovým scrubbingem v Sentry.
"""

from typing import Any

from sentry_sdk.types import Event, Hint

SENSITIVE_DATA_SUBSTITUTE = "[Filtered]"

# porovnava se cely klic bez ohledu na velikost pismen (jako EventScrubber v sentry-sdk 2)
DENYLIST = frozenset(
    key.lower()
    for key in (
        # vychozi DEFAULT_DENYLIST ze sentry-sdk 2
        "password",
        "passwd",
        "secret",
        "api_key",
        "apikey",
        "auth",
        "credentials",
        "mysql_pwd",
        "privatekey",
        "private_key",
        "token",
        "session",
        "csrftoken",
        "sessionid",
        "x_csrftoken",
        "x_forwarded_for",
        "set_cookie",
        "cookie",
        "authorization",
        "proxy-authorization",
        "x_api_key",
        "aiohttp_session",
        "connect.sid",
        "csrf_token",
        "csrf",
        "_csrf",
        "_csrf_token",
        "PHPSESSID",
        "_session",
        "symfony",
        "user_session",
        "_xsrf",
        "XSRF-TOKEN",
        # DEFAULT_PII_DENYLIST ze sentry-sdk 2
        "x_real_ip",
        "ip_address",
        "remote_addr",
        # vlastni
        "url_secret",
    )
)


def _scrub(value: Any) -> Any:
    if isinstance(value, dict):
        return {
            key: (
                SENSITIVE_DATA_SUBSTITUTE
                if isinstance(key, str) and key.lower() in DENYLIST
                else _scrub(item)
            )
            for key, item in value.items()
        }
    if isinstance(value, list):
        return [_scrub(item) for item in value]
    return value


def before_send(event: Event, hint: Hint) -> Event:
    """Nahradí hodnoty citlivých klíčů kdekoli v události (proměnné rámců, request, extra…)."""
    scrubbed: Event = _scrub(event)
    return scrubbed
