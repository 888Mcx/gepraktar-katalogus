"""A katalógus nézetei (csak olvasás, nincs kosár, belépés vagy rendelés)."""
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, render

from .models import Kategoria, Termek


def termek_lista(request):
    """Főoldal: aktív termékek rácsban, szűrés ?kategoria=...&allapot=... paraméterekkel."""
    termekek = Termek.objects.filter(aktiv=True).select_related("kategoria")

    kategoria_slug = request.GET.get("kategoria", "")
    allapot = request.GET.get("allapot", "")

    if kategoria_slug:
        termekek = termekek.filter(kategoria__slug=kategoria_slug)
    # Csak érvényes állapot értéket fogadunk el (uj / hasznalt)
    if allapot in Termek.Allapot.values:
        termekek = termekek.filter(allapot=allapot)
    else:
        allapot = ""

    # (az annotate mellett a Meta.ordering nem érvényesül, ezért kell az order_by)
    kategoriak = Kategoria.objects.annotate(
        darab=Count("termekek", filter=Q(termekek__aktiv=True))
    ).order_by("sorrend", "nev")

    return render(
        request,
        "shop/termek_lista.html",
        {
            "termekek": termekek,
            "kategoriak": kategoriak,
            "aktiv_kategoria": kategoria_slug,
            "aktiv_allapot": allapot,
            "allapotok": Termek.Allapot.choices,
        },
    )


def termek_reszletek(request, slug):
    """Egy termék oldala (az inaktív termék 404-et ad)."""
    termek = get_object_or_404(
        Termek.objects.select_related("kategoria").prefetch_related("kepek"), slug=slug, aktiv=True
    )
    return render(
        request, "shop/termek_reszletek.html", {"termek": termek, "galeria": termek.galeria()}
    )
