"""Automatikus tesztek. Futtatás: python manage.py test"""
import shutil
import tempfile
from io import BytesIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import NoReverseMatch, reverse
from PIL import Image

from .models import Kategoria, Termek


class KatalogusTesztek(TestCase):
    def setUp(self):
        self.kat = Kategoria.objects.create(nev="Mosógépek", slug="mosogepek")
        self.masik = Kategoria.objects.create(nev="Hűtők", slug="hutok")
        self.termek = Termek.objects.create(
            nev="Teszt mosógép", slug="teszt-mosogep", kategoria=self.kat, ar=100000, keszlet=3,
            leiras="Szép gép",
        )
        self.huto = Termek.objects.create(
            nev="Teszt hűtő", slug="teszt-huto", kategoria=self.masik, ar=50000, keszlet=0,
            allapot="hasznalt",
        )

    def test_lista_mutatja_a_termekeket_arral(self):
        valasz = self.client.get(reverse("termek_lista"))
        self.assertEqual(valasz.status_code, 200)
        self.assertContains(valasz, "Teszt mosógép")
        self.assertContains(valasz, "Teszt hűtő")
        self.assertContains(valasz, "100\u00a0000\u00a0Ft")

    def test_kategoria_szuro(self):
        valasz = self.client.get(reverse("termek_lista"), {"kategoria": "hutok"})
        self.assertContains(valasz, "Teszt hűtő")
        self.assertNotContains(valasz, "Teszt mosógép")

    def test_allapot_szuro(self):
        valasz = self.client.get(reverse("termek_lista"), {"allapot": "hasznalt"})
        self.assertContains(valasz, "Teszt hűtő")
        self.assertNotContains(valasz, "Teszt mosógép")

    def test_ismeretlen_kategoria_ures_lista(self):
        valasz = self.client.get(reverse("termek_lista"), {"kategoria": "nincs-ilyen"})
        self.assertEqual(valasz.status_code, 200)
        self.assertContains(valasz, "nincs megjeleníthető termék")

    def test_kategoria_sorrend_a_szuroben(self):
        self.kat.sorrend = 20
        self.kat.save()
        self.masik.sorrend = 10
        self.masik.save()
        kategoriak = list(self.client.get(reverse("termek_lista")).context["kategoriak"])
        self.assertEqual([k.slug for k in kategoriak], ["hutok", "mosogepek"])

    def test_reszletek_oldal(self):
        valasz = self.client.get(self.termek.get_absolute_url())
        self.assertEqual(valasz.status_code, 200)
        self.assertContains(valasz, "Teszt mosógép")
        self.assertContains(valasz, "Szép gép")

    def test_keszlet_megjelenik_a_listaban_es_a_reszletekben(self):
        lista = self.client.get(reverse("termek_lista"))
        self.assertContains(lista, "Raktáron: 3 db")
        self.assertContains(lista, "Elfogyott")
        reszlet = self.client.get(self.termek.get_absolute_url())
        self.assertContains(reszlet, "Raktáron: 3 db")
        elfogyott = self.client.get(self.huto.get_absolute_url())
        self.assertContains(elfogyott, "Elfogyott")
        self.assertNotContains(elfogyott, "Raktáron:")

    def test_keszlet_valtozas_azonnal_latszik(self):
        self.termek.keszlet = 7
        self.termek.save()
        self.assertContains(self.client.get(reverse("termek_lista")), "Raktáron: 7 db")

    def test_inaktiv_termek_rejtett(self):
        self.termek.aktiv = False
        self.termek.save()
        self.assertNotContains(self.client.get(reverse("termek_lista")), "Teszt mosógép")
        self.assertEqual(self.client.get(self.termek.get_absolute_url()).status_code, 404)

    def test_sorrend_mezo_szerinti_rendezes(self):
        self.huto.sorrend = 1
        self.huto.save()
        valasz = self.client.get(reverse("termek_lista"))
        szoveg = valasz.content.decode()
        self.assertLess(szoveg.index("Teszt hűtő"), szoveg.index("Teszt mosógép"))

    def test_nincs_kosar_belepes_regisztracio_rendeles(self):
        for nev in ("kosar", "kosarba", "penztar", "bejelentkezes", "kijelentkezes",
                    "regisztracio", "rendeleseim", "rendeles_kesz"):
            with self.assertRaises(NoReverseMatch, msg=nev):
                reverse(nev)
        for utvonal in ("/kosar/", "/penztar/", "/bejelentkezes/", "/regisztracio/",
                        "/rendeleseim/", "/accounts/login/"):
            self.assertEqual(self.client.get(utvonal).status_code, 404, utvonal)

    def test_oldalon_nincs_kosar_vagy_belepes_link(self):
        for url in (reverse("termek_lista"), self.termek.get_absolute_url()):
            html = self.client.get(url).content.decode().lower()
            for tiltott in ("kosár", "belépés", "regisztráció", "kosarba", "pénztár", "rendelés"):
                self.assertNotIn(tiltott, html, f"{tiltott} a(z) {url} oldalon")

    def test_nincs_rendeles_modell(self):
        from . import models
        self.assertFalse(hasattr(models, "Rendeles"))
        self.assertFalse(hasattr(models, "RendelesTetel"))


class SeedTesztek(TestCase):
    def test_seed_betolti_a_mintat_es_idempotens(self):
        call_command("seed", verbosity=0)
        self.assertEqual(Kategoria.objects.count(), 6)
        self.assertEqual(Termek.objects.count(), 12)
        Termek.objects.filter(slug="philips-airfryer-xxl").delete()
        call_command("seed", verbosity=0)  # van adat, nem pótol
        self.assertEqual(Termek.objects.count(), 11)
        call_command("seed", "--force", verbosity=0)
        self.assertEqual(Termek.objects.count(), 12)


class AdminTesztek(TestCase):
    def setUp(self):
        call_command("seed", verbosity=0)
        self.admin = User.objects.create_superuser("admin", "a@example.com", "Nagyon-Eros-Jelszo-77")

    def test_admin_belepes_nelkul_atiranyit(self):
        valasz = self.client.get("/admin/shop/termek/")
        self.assertEqual(valasz.status_code, 302)
        self.assertIn("/admin/login/", valasz["Location"])

    def test_admin_lista_es_szerkeszto(self):
        self.client.force_login(self.admin)
        valasz = self.client.get("/admin/shop/termek/")
        self.assertContains(valasz, "Bosch Serie 6")
        self.assertContains(valasz, "Ár (Ft)")
        self.assertContains(valasz, "Készlet (db)")
        self.assertEqual(self.client.get("/admin/shop/kategoria/").status_code, 200)
        t = Termek.objects.first()
        self.assertEqual(self.client.get(f"/admin/shop/termek/{t.pk}/change/").status_code, 200)

    def test_admin_keszlet_szerkesztese_a_listaban(self):
        self.client.force_login(self.admin)
        termekek = list(Termek.objects.all())
        adat = {
            "form-TOTAL_FORMS": str(len(termekek)), "form-INITIAL_FORMS": str(len(termekek)),
            "form-MIN_NUM_FORMS": "0", "form-MAX_NUM_FORMS": "1000", "_save": "Mentés",
        }
        for i, t in enumerate(termekek):
            adat[f"form-{i}-id"] = str(t.pk)
            adat[f"form-{i}-ar"] = str(t.ar)
            adat[f"form-{i}-keszlet"] = "42" if i == 0 else str(t.keszlet)
            adat[f"form-{i}-sorrend"] = str(t.sorrend)
            if t.aktiv:
                adat[f"form-{i}-aktiv"] = "on"
        valasz = self.client.post("/admin/shop/termek/", adat)
        self.assertEqual(valasz.status_code, 302)
        termekek[0].refresh_from_db()
        self.assertEqual(termekek[0].keszlet, 42)

    def test_admin_elfogyott_akcio(self):
        self.client.force_login(self.admin)
        t = Termek.objects.filter(keszlet__gt=0).first()
        self.client.post("/admin/shop/termek/", {
            "action": "elfogyottnak_jelol", "_selected_action": [t.pk],
        })
        t.refresh_from_db()
        self.assertEqual(t.keszlet, 0)


class KepFeltoltesTeszt(TestCase):
    def test_nagy_kep_kicsinyitve_mentodik(self):
        media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, media, ignore_errors=True)
        with override_settings(MEDIA_ROOT=media):
            kat = Kategoria.objects.create(nev="K", slug="k")
            puffer = BytesIO()
            Image.new("RGB", (3000, 2000), "red").save(puffer, "JPEG")
            t = Termek(nev="Képes", slug="kepes", kategoria=kat, ar=1000)
            t.kep = SimpleUploadedFile("nagy.jpg", puffer.getvalue(), content_type="image/jpeg")
            t.save()
            t.refresh_from_db()
            kep = Image.open(t.kep.path)
            self.assertEqual(max(kep.size), 1600)
            self.assertTrue(t.kep.url.startswith("/media/termekek/"))
