"""
A katalógus adatmodelljei (adatbázis-táblák).

Két tábla van: Kategoria és Termek. Minden tartalmat az admin felületen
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
    kep = models.ImageField("Kép", upload_to="termekek/", blank=True, null=True)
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
        if self.kep and not getattr(self.kep, "_committed", True):
            self._kep_kicsinyites()
        super().save(*args, **kwargs)

    def _kep_kicsinyites(self):
        """A túl nagy feltöltött képet KEP_MAX_MERET pixelesre kicsinyíti."""
        from PIL import Image, ImageOps

        try:
            self.kep.file.seek(0)
            kep = Image.open(self.kep.file)
            kep = ImageOps.exif_transpose(kep)  # a telefonos fotók forgatása
            atlatszo = kep.mode in ("RGBA", "LA") or (kep.mode == "P" and "transparency" in kep.info)
            if max(kep.size) <= KEP_MAX_MERET and kep.format in ("JPEG", "PNG", "WEBP"):
                self.kep.file.seek(0)
                return  # nem kell átméretezni
            kep.thumbnail((KEP_MAX_MERET, KEP_MAX_MERET))
            puffer = BytesIO()
            if atlatszo:
                kep.convert("RGBA").save(puffer, "PNG", optimize=True)
                kiterjesztes = ".png"
            else:
                kep.convert("RGB").save(puffer, "JPEG", quality=85, optimize=True)
                kiterjesztes = ".jpg"
            nev = Path(self.kep.name).stem + kiterjesztes
            self.kep.save(nev, ContentFile(puffer.getvalue()), save=False)
        except Exception:
            # Ha bármi gond van, megtartjuk az eredeti feltöltést.
            try:
                self.kep.file.seek(0)
            except Exception:
                pass
