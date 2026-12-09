from socket import gaierror, getaddrinfo

from django.conf import settings


def show_toolbar(request):
    if request.path in ("/bench/", "/sample.html"):
        return False
    if not settings.DEBUG:
        return False
    address = request.META.get("REMOTE_ADDR")
    if address in settings.INTERNAL_IPS:
        return True

    proxy = settings.DEBUG_TOOLBAR_PROXY_HOST
    if not proxy or not address:
        return False
    try:
        proxy_addresses = {info[4][0] for info in getaddrinfo(proxy, None)}
    except gaierror:
        return False
    return address in proxy_addresses
