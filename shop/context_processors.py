"""Context processor: a bolt adatai minden sablonban elérhetők."""
from django.conf import settings


def bolt(request):
    return {
        "BOLT_NEV": settings.BOLT_NEV,
        "BOLT_EMAIL": settings.BOLT_EMAIL,
        "BOLT_TELEFON": settings.BOLT_TELEFON,
        # A tel: link számára szóközök és kötőjelek nélkül
        "BOLT_TELEFON_LINK": settings.BOLT_TELEFON.replace("-", "").replace(" ", ""),
    }
