"""
Omezení počtu požadavků (throttling) pro API.
"""

import ipaddress
import os

from rest_framework.exceptions import Throttled
from rest_framework.request import Request
from rest_framework.throttling import ScopedRateThrottle

FLY_CLIENT_IP_HEADER = "HTTP_FLY_CLIENT_IP"
# nejmensi rozsah, ktery dostava jedna IPv6 pripojka
IPV6_CLIENT_PREFIX = 64


def client_network(ip: str) -> str:
    """
    Vrátí, co z IP adresy určuje klienta: u IPv4 celá adresa, u IPv6 její prefix /64.

    IPv6 přípojka má celý rozsah /64 a adresy v něm může libovolně střídat, takže počítadlo
    na přesnou adresu by limit neudrželo. Adresy ::ffff:a.b.c.d jsou IPv4 zapsané jako IPv6
    a leží všechny v jedné /64, proto se berou jako IPv4.
    """
    try:
        address = ipaddress.ip_address(ip)
    except ValueError:
        return ip
    if isinstance(address, ipaddress.IPv4Address):
        return str(address)
    if address.ipv4_mapped is not None:
        return str(address.ipv4_mapped)
    return str(ipaddress.IPv6Network((int(address), IPV6_CLIENT_PREFIX), strict=False))


class LoginThrottled(Throttled):
    """
    Odmítnutí přihlášení kvůli limitu pokusů - celé česky.

    Česká lokalizace DRF má přeloženou jen první větu výchozí hlášky, dovětek s počtem
    sekund zůstává anglicky. Sekundy jako „s“ obchází české skloňování, na které
    `ngettext` se dvěma tvary nestačí.
    """

    default_detail = "Příliš mnoho pokusů o přihlášení."
    extra_detail_singular = "Zkuste to znovu za {wait} s."
    extra_detail_plural = "Zkuste to znovu za {wait} s."


class ClientIpScopedRateThrottle(ScopedRateThrottle):
    """
    `ScopedRateThrottle`, který klienta pozná podle IP adresy, jak ji vidí Fly Proxy.

    Na Fly.io je `REMOTE_ADDR` adresa proxy a pravá (poslední) položka `X-Forwarded-For`
    je adresa aplikace, takže výchozí `get_ident` DRF by všechny klienty slil do jednoho
    počítadla. Fly Proxy posílá adresu klienta v hlavičce `Fly-Client-IP`
    (https://docs.fly.io/networking/request-headers), IPv6 klienti se počítají po /64
    (viz `client_network`).

    Hlavičku si ale může poslat kdokoli sám, takže se jí věří jen tam, kde požadavek
    určitě prošel Fly Proxy - na Fly Machine, kterou pozná podle `FLY_APP_NAME` (Fly ji
    nastavuje každé Machine). Jinde (lokálně, docker-compose) platí výchozí `get_ident`.
    """

    def get_ident(self, request: Request) -> str:
        if os.environ.get("FLY_APP_NAME"):
            fly_client_ip = request.META.get(FLY_CLIENT_IP_HEADER, "").strip()
            if fly_client_ip:
                return client_network(fly_client_ip)
        return super().get_ident(request)
