"""
A katalógus adatmodelljei (adatbázis-táblák).

Három tábla van: Kategoria, Termek és TermekKep (további termékképek). Minden tartalmat az admin felületen
(/admin) lehet kezelni.
"""
from io import BytesIO
from pathlib import Path

from django.core.files.base import ContentFile
from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse

# A feltöltött képeket ennél nagyobbra nem tároljuk (a telefonos fotók gyakran
# 4000 pixel szélesek, az az oldalt lassúvá teszi).
KEP_MAX_MERET = 1600


class Kategoria(models.Model):
    """Termékkategória, pl. mosógép, hűtő."""

    nev = models.CharField("Név", max_length=100, unique=True)
    # A slug az URL-ben használt, ékezetmentes név (pl. "mosogepek")
    slug = models.SlugField("Slug (URL-azonosító)", max_length=120, unique=True)
    sorrend = models.PositiveIntegerField(
        "Sorrend", default=100, help_text="Kisebb szám = előrébb jelenik meg a szűrősorban."
    )

    class Meta:
        verbose_name = "Kategória"
        verbose_name_plural = "Kategóriák"
        ordering = ["sorrend", "nev"]

    def __str__(self):
        return self.nev


def kep_kicsinyites(mezo):
    """A túl nagy feltöltött képet KEP_MAX_MERET pixelesre kicsinyíti.

    A `mezo` egy ImageFieldFile (pl. termek.kep). Ha bármi gond van, az
    eredeti feltöltést tartjuk meg.
    """
    from PIL import Image, ImageOps

    try:
        mezo.file.seek(0)
        kep = Image.open(mezo.file)
        kep = ImageOps.exif_transpose(kep)  # a telefonos fotók forgatása
        atlatszo = kep.mode in ("RGBA", "LA") or (kep.mode == "P" and "transparency" in kep.info)
        if max(kep.size) <= KEP_MAX_MERET and kep.format in ("JPEG", "PNG", "WEBP"):
            mezo.file.seek(0)
            return  # nem kell átméretezni
        kep.thumbnail((KEP_MAX_MERET, KEP_MAX_MERET))
        puffer = BytesIO()
        if atlatszo:
            kep.convert("RGBA").save(puffer, "PNG", optimize=True)
            kiterjesztes = ".png"
        else:
            kep.convert("RGB").save(puffer, "JPEG", quality=85, optimize=True)
            kiterjesztes = ".jpg"
        nev = Path(mezo.name).stem + kiterjesztes
        mezo.save(nev, ContentFile(puffer.getvalue()), save=False)
    except Exception:
        try:
            mezo.file.seek(0)
        except Exception:
            pass


def _uj_feltoltes(mezo):
    """Igaz, ha a mezőben most feltöltött (még nem mentett) fájl van."""
    return bool(mezo) and not getattr(mezo, "_committed", True)


class Termek(models.Model):
    """Egy katalógusban szereplő termék (új vagy használt)."""

    class Allapot(models.TextChoices):
        UJ = "uj", "Új"
        HASZNALT = "hasznalt", "Használt"

    nev = models.CharField("Név", max_length=200)
    slug = models.SlugField("Slug (URL-azonosító)", max_length=220, unique=True)
    kategoria = models.ForeignKey(
        Kategoria, verbose_name="Kategória", on_delete=models.PROTECT, related_name="termekek"
    )
    allapot = models.CharField("Állapot", max_length=10, choices=Allapot.choices, default=Allapot.UJ)
    ar = models.PositiveIntegerField("Ár (Ft)", validators=[MinValueValidator(1)])  # egész forint
    leiras = models.TextField("Leírás", blank=True)
    kep = models.ImageField(
        "Főkép", upload_to="termekek/", blank=True, null=True,
        help_text="Ez látszik a termékcsempén. További képeket lent, a „További képek” résznél tölthetsz fel.",
    )
    keszlet = models.PositiveIntegerField("Készlet (db)", default=1)
    aktiv = models.BooleanField(
        "Aktív", default=True, help_text="Ha nincs bepipálva, a termék nem látszik az oldalon."
    )
    sorrend = models.PositiveIntegerField(
        "Sorrend", default=100, help_text="Kisebb szám = előrébb jelenik meg a listában."
    )
    letrehozva = models.DateTimeField("Létrehozva", auto_now_add=True)

    class Meta:
        verbose_name = "Termék"
        verbose_name_plural = "Termékek"
        ordering = ["sorrend", "nev", "id"]

    def __str__(self):
        return self.nev

    def get_absolute_url(self):
        return reverse("termek_reszletek", args=[self.slug])

    @property
    def raktaron(self):
        """Igaz, ha van belőle készleten."""
        return self.keszlet > 0

    def save(self, *args, **kwargs):
        # Csak az újonnan feltöltött képet kicsinyítjük (a már mentettet nem).
        if _uj_feltoltes(self.kep):
            kep_kicsinyites(self.kep)
        super().save(*args, **kwargs)

    def galeria(self):
        """A termékoldali képváltó képei: először a főkép, utána a további képek
        sorrend szerint (az üres főképet kihagyja)."""
        kepek = []
        if self.kep:
            kepek.append(self.kep)
        for tovabbi in self.kepek.all():
            if tovabbi.kep:
                kepek.append(tovabbi.kep)
        return kepek


class TermekKep(models.Model):
    """További kép egy termékhez. A főkép a Termek.kep mezőben van, ehhez
    legfeljebb 4 további kép tartozhat: összesen 5 kép termékenként."""

    termek = models.ForeignKey(
        Termek, verbose_name="Termék", on_delete=models.CASCADE, related_name="kepek"
    )
    kep = models.ImageField("Kép", upload_to="termekek/")
    sorrend = models.PositiveIntegerField(
        "Sorrend", default=100, help_text="Kisebb szám = előrébb jelenik meg."
    )

    class Meta:
        verbose_name = "További kép"
        verbose_name_plural = "További képek"
        ordering = ["sorrend", "id"]

    def __str__(self):
        return f"{self.termek.nev} – kép #{self.pk}"

    def save(self, *args, **kwargs):
        if _uj_feltoltes(self.kep):
            kep_kicsinyites(self.kep)
        super().save(*args, **kwargs)


# --- Fájlok törlése, ha a termék / kép törlődik ----------------------------------
# A Django az ImageField fájlját nem törli automatikusan a lemezről.
from django.db.models.signals import post_delete  # noqa: E402
from django.dispatch import receiver  # noqa: E402


def _fajl_torles(mezo):
    if mezo and mezo.name:
        try:
            mezo.storage.delete(mezo.name)
        except Exception:
            pass  # ha nem sikerül, nem állítjuk meg a törlést


@receiver(post_delete, sender=Termek)
def _termek_kep_torlese(sender, instance, **kwargs):
    _fajl_torles(instance.kep)


@receiver(post_delete, sender=TermekKep)
def _tovabbi_kep_torlese(sender, instance, **kwargs):
    _fajl_torles(instance.kep)
