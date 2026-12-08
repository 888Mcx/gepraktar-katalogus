"""
Mintaadatok betöltése: 6 kategória és 12 példatermék (képek nélkül).

Használat:  python manage.py seed
Ha már van kategória vagy termék az adatbázisban, nem csinál semmit
(így a telepítő script újrafuttatása nem hozza vissza a törölt mintatermékeket).
Kényszerített betöltés (a hiányzó mintákat pótolja): python manage.py seed --force
"""
from django.core.management.base import BaseCommand

from shop.models import Kategoria, Termek

HASZNALT_LEIRAS = "Használt, kipróbált, 6 hó garancia"

KATEGORIAK = [
    ("Mosógépek", "mosogepek"),
    ("Szárítógépek", "szaritogepek"),
    ("Sütők", "sutok"),
    ("Hűtők", "hutok"),
    ("Vegyes elektronika", "vegyes-elektronika"),
    ("Egyéb", "egyeb"),
]

# (név, slug, kategória-slug, állapot, ár Ft, leírás, készlet)
TERMEKEK = [
    ("Bosch Serie 6 elöltöltős mosógép", "bosch-serie-6-eloltoltos-mosogep", "mosogepek", "uj", 189990,
     "9 kg, A energiaosztály, inverter motor", 5),
    ("Beko 7 kg elöltöltős mosógép", "beko-7-kg-eloltoltos-mosogep", "mosogepek", "hasznalt", 79900,
     HASZNALT_LEIRAS, 1),
    ("Samsung hőszivattyús szárítógép", "samsung-hoszivattyus-szaritogep", "szaritogepek", "uj", 229990,
     "8 kg, A++ energiaosztály", 3),
    ("Whirlpool kondenzációs szárítógép", "whirlpool-kondenzacios-szaritogep", "szaritogepek", "hasznalt", 89900,
     HASZNALT_LEIRAS + ". 7 kg", 1),
    ("Electrolux beépíthető sütő", "electrolux-beepitheto-suto", "sutok", "uj", 149990,
     "Multifunkciós, pirolitikus tisztítás", 4),
    ("Zanussi elektromos sütő", "zanussi-elektromos-suto", "sutok", "hasznalt", 64900,
     HASZNALT_LEIRAS, 0),
    ("Liebherr alulfagyasztós hűtő", "liebherr-alulfagyasztos-huto", "hutok", "uj", 269990,
     "NoFrost, A energiaosztály", 2),
    ("Indesit kombinált hűtő", "indesit-kombinalt-huto", "hutok", "hasznalt", 84900,
     HASZNALT_LEIRAS, 1),
    ("Philips Airfryer XXL", "philips-airfryer-xxl", "vegyes-elektronika", "uj", 54990,
     "6,2 liter, gyorslevegős sütés", 8),
    ("Bosch porzsákos porszívó", "bosch-porzsakos-porszivo", "vegyes-elektronika", "hasznalt", 24900,
     HASZNALT_LEIRAS, 1),
    ("Candy asztali mosogatógép", "candy-asztali-mosogatogep", "egyeb", "uj", 99990,
     "6 teríték, kompakt méret", 0),
    ("Tefal gőzölős vasalóállomás", "tefal-gozolos-vasaloallomas", "egyeb", "hasznalt", 19900,
     HASZNALT_LEIRAS, 1),
]


class Command(BaseCommand):
    help = "Betölti a 6 mintakategóriát és a 12 példatermék (ha az adatbázis még üres)."

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Akkor is betölt, ha már van adat.")

    def handle(self, *args, **opciok):
        if not opciok["force"] and (Kategoria.objects.exists() or Termek.objects.exists()):
            self.stdout.write("Már van adat az adatbázisban, a mintaadatok betöltése kihagyva.")
            return

        kategoriak = {}
        for sorszam, (nev, slug) in enumerate(KATEGORIAK, start=1):
            kategoriak[slug], _ = Kategoria.objects.get_or_create(
                slug=slug, defaults={"nev": nev, "sorrend": sorszam * 10}
            )

        uj = 0
        for sorszam, (nev, slug, kat_slug, allapot, ar, leiras, keszlet) in enumerate(TERMEKEK, start=1):
            _, letrejott = Termek.objects.get_or_create(
                slug=slug,
                defaults={
                    "nev": nev, "kategoria": kategoriak[kat_slug], "allapot": allapot,
                    "ar": ar, "leiras": leiras, "keszlet": keszlet, "aktiv": True,
                    "sorrend": sorszam * 10,
                },
            )
            uj += letrejott
        self.stdout.write(self.style.SUCCESS(
            f"Kész: {len(kategoriak)} kategória, {uj} új termék betöltve."
        ))
