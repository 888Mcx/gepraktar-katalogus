"""Admin felület: itt kezeled a kategóriákat és a termékeket (/admin)."""
from django.contrib import admin
from django.db.models import Count
from django.utils.html import format_html

from .models import Kategoria, Termek, TermekKep

admin.site.site_header = "Gépraktár – katalógus kezelése"
admin.site.site_title = "Gépraktár admin"
admin.site.index_title = "Tartalomkezelés"


@admin.register(Kategoria)
class KategoriaAdmin(admin.ModelAdmin):
    list_display = ("nev", "slug", "sorrend", "termek_darab")
    list_editable = ("sorrend",)
    search_fields = ("nev", "slug")
    prepopulated_fields = {"slug": ("nev",)}  # a slug automatikusan kitöltődik a névből

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_termek_darab=Count("termekek")).order_by("sorrend", "nev")

    @admin.display(description="Termékek száma", ordering="_termek_darab")
    def termek_darab(self, obj):
        return obj._termek_darab


class TermekKepInline(admin.TabularInline):
    """További képek a termék szerkesztő oldalán (legfeljebb 4)."""

    model = TermekKep
    extra = 4
    max_num = 4
    fields = ("elonezet", "kep", "sorrend")
    readonly_fields = ("elonezet",)
    verbose_name = "további kép"
    verbose_name_plural = (
        "További képek – összesen 5 kép lehet termékenként: a főkép + 4 további kép. "
        "A termékoldalon a látogatók csúsztatva nézhetik meg őket (először a főkép, utána ezek sorrendben)."
    )

    @admin.display(description="Előnézet")
    def elonezet(self, obj):
        if obj.pk and obj.kep:
            return format_html(
                '<img src="{}" alt="" style="width:80px;height:80px;object-fit:cover;border-radius:6px;">',
                obj.kep.url,
            )
        return "–"


@admin.register(Termek)
class TermekAdmin(admin.ModelAdmin):
    list_display = ("miniatura", "nev", "kategoria", "allapot", "ar", "keszlet", "aktiv", "sorrend")
    list_display_links = ("miniatura", "nev")
    # Ezeket közvetlenül a listában is át lehet írni, a lap alján a „Mentés” gombbal.
    list_editable = ("ar", "keszlet", "aktiv", "sorrend")
    list_filter = ("kategoria", "allapot", "aktiv")
    search_fields = ("nev", "leiras", "slug")
    prepopulated_fields = {"slug": ("nev",)}
    list_per_page = 100
    readonly_fields = ("kep_elonezet", "letrehozva")
    actions = ["elfogyottnak_jelol", "aktival", "inaktival"]
    inlines = [TermekKepInline]
    fieldsets = (
        ("Alapadatok", {"fields": ("nev", "slug", "kategoria", "allapot", "leiras")}),
        ("Ár és készlet", {"fields": ("ar", "keszlet")}),
        ("Főkép", {"fields": ("kep", "kep_elonezet")}),
        ("Megjelenés", {"fields": ("aktiv", "sorrend", "letrehozva")}),
    )

    @admin.display(description="Kép")
    def miniatura(self, obj):
        if obj.kep:
            return format_html(
                '<img src="{}" alt="" style="width:56px;height:56px;object-fit:cover;border-radius:6px;">',
                obj.kep.url,
            )
        return "–"

    @admin.display(description="Előnézet")
    def kep_elonezet(self, obj):
        if obj.pk and obj.kep:
            return format_html(
                '<img src="{}" alt="" style="max-width:320px;max-height:240px;border-radius:8px;">',
                obj.kep.url,
            )
        return "Mentés után itt látszik a feltöltött kép."

    @admin.action(description="Kijelölt termékek jelölése: Elfogyott (készlet 0)")
    def elfogyottnak_jelol(self, request, queryset):
        db = queryset.update(keszlet=0)
        self.message_user(request, f"{db} termék készlete 0-ra állítva.")

    @admin.action(description="Kijelölt termékek aktiválása (látszanak az oldalon)")
    def aktival(self, request, queryset):
        db = queryset.update(aktiv=True)
        self.message_user(request, f"{db} termék aktiválva.")

    @admin.action(description="Kijelölt termékek elrejtése az oldalról")
    def inaktival(self, request, queryset):
        db = queryset.update(aktiv=False)
        self.message_user(request, f"{db} termék elrejtve.")
