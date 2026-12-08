"""Automatikus tesztek. Futtatás: python manage.py test"""
import os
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


class FejlecLablecTesztek(TestCase):
    def setUp(self):
        self.kat = Kategoria.objects.create(nev="Mosógépek", slug="mosogepek")
        self.termek = Termek.objects.create(
            nev="Teszt mosógép", slug="teszt-mosogep", kategoria=self.kat, ar=100000, keszlet=3
        )

    def test_fejlec_ket_sorban_es_nincs_termekek_rolunk_ful(self):
        for url in (reverse("termek_lista"), self.termek.get_absolute_url()):
            html = self.client.get(url).content.decode()
            self.assertIn('<span class="logo-nev">Gépraktár</span>', html)
            self.assertIn('<span class="logo-alcim">katalógus</span>', html)
            self.assertNotIn("#rolunk", html)
            self.assertNotIn("Rólunk", html)
            self.assertNotIn('id="rolunk"', html)

        nav = self.client.get(reverse("termek_lista")).content.decode()
        nav = nav[nav.index("<nav>"):nav.index("</nav>")]
        self.assertNotIn("Termékek", nav)
        self.assertIn("Kapcsolat", nav)

    def test_facebook_link_a_lablecben(self):
        html = self.client.get(reverse("termek_lista")).content.decode()
        foot = html[html.index("<footer"):html.index("</footer>")]
        self.assertIn(
            '<a href="https://www.facebook.com/groups/3445227545529946/?ref=share" '
            'target="_blank" rel="noopener">Facebook csoportunk</a>',
            foot,
        )
        # a link a lábléc alján van (a telefonos sor után)
        self.assertGreater(foot.index("Facebook csoportunk"), foot.index("Telefon:"))

    def test_oldalcim_tartalmazza_a_katalogus_szot(self):
        self.assertContains(self.client.get(reverse("termek_lista")), "<title>Gépraktár katalógus")


from django.core.files.uploadedfile import SimpleUploadedFile  # noqa: E402

from .models import TermekKep  # noqa: E402


def _kep_fajl(nev, meret=(300, 200), szin="blue"):
    puffer = BytesIO()
    Image.new("RGB", meret, szin).save(puffer, "JPEG")
    return SimpleUploadedFile(nev, puffer.getvalue(), content_type="image/jpeg")


class GaleriaTesztek(TestCase):
    def setUp(self):
        self.media = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.media, ignore_errors=True)
        self.felulir = override_settings(MEDIA_ROOT=self.media)
        self.felulir.enable()
        self.addCleanup(self.felulir.disable)
        self.kat = Kategoria.objects.create(nev="Mosógépek", slug="mosogepek")
        self.termek = Termek(nev="Galériás mosógép", slug="galerias", kategoria=self.kat, ar=100000)
        self.termek.kep = _kep_fajl("fokep.jpg", szin="red")
        self.termek.save()

    def _tovabbi(self, nev, sorrend, szin="green"):
        k = TermekKep(termek=self.termek, sorrend=sorrend)
        k.kep = _kep_fajl(nev, szin=szin)
        k.save()
        return k

    def test_tovabbi_kepek_kapcsolat_es_sorrend(self):
        masodik = self._tovabbi("b.jpg", 20)
        elso = self._tovabbi("a.jpg", 10)
        self.assertEqual(list(self.termek.kepek.all()), [elso, masodik])
        self.assertEqual(TermekKep._meta.verbose_name, "További kép")
        self.assertEqual(Termek._meta.get_field("kep").verbose_name, "Főkép")

    def test_galeria_sorrend_fokep_elso_majd_tovabbiak(self):
        self._tovabbi("b.jpg", 20)
        self._tovabbi("a.jpg", 10)
        nevek = [k.name for k in self.termek.galeria()]
        self.assertEqual(len(nevek), 3)
        self.assertIn("fokep", nevek[0])
        self.assertIn("/a", nevek[1])
        self.assertIn("/b", nevek[2])

    def test_galeria_fokep_nelkul_csak_tovabbiak(self):
        self.termek.kep = None
        self.termek.save()
        self._tovabbi("a.jpg", 10)
        self.assertEqual(len(self.termek.galeria()), 1)

    def test_termekoldal_minden_kepet_sorrendben_mutat_vezerlokkel(self):
        self._tovabbi("b.jpg", 20)
        self._tovabbi("a.jpg", 10)
        html = self.client.get(self.termek.get_absolute_url()).content.decode()
        self.assertEqual(html.count("data-galeria-dia"), 3)
        self.assertEqual(html.count("data-galeria-pont="), 3)
        self.assertIn("data-galeria-elozo", html)
        self.assertIn("data-galeria-kovetkezo", html)
        self.assertIn("galeria.js", html)
        urls = [k.url for k in self.termek.galeria()]
        i_fokep, i_a, i_b = (html.index(u) for u in urls)
        self.assertLess(i_fokep, i_a)
        self.assertLess(i_a, i_b)
        # a képre kattintva új lapon nyílik meg
        self.assertIn('target="_blank" rel="noopener"', html)

    def test_egyetlen_kep_eseten_nincsenek_vezerlok(self):
        html = self.client.get(self.termek.get_absolute_url()).content.decode()
        self.assertEqual(html.count("data-galeria-dia"), 1)
        self.assertNotIn("data-galeria-nyil", html)
        self.assertNotIn("data-galeria-elozo", html)
        self.assertNotIn("data-galeria-pontok", html)
        self.assertNotIn("galeria.js", html)

    def test_kep_nelkul_foto_hamarosan(self):
        self.termek.kep = None
        self.termek.save()
        html = self.client.get(self.termek.get_absolute_url()).content.decode()
        self.assertIn("Fotó hamarosan", html)
        self.assertNotIn("data-galeria-dia", html)

    def test_csempen_csak_a_fokep_latszik(self):
        self._tovabbi("a.jpg", 10)
        html = self.client.get(reverse("termek_lista")).content.decode()
        self.assertIn("fokep", html)
        self.assertNotIn("/a.jpg", html)

    def test_tovabbi_kep_nagy_kep_kicsinyitve(self):
        k = TermekKep(termek=self.termek)
        k.kep = _kep_fajl("nagy.jpg", meret=(3000, 2000))
        k.save()
        self.assertEqual(max(Image.open(k.kep.path).size), 1600)

    def test_termek_torlesekor_a_tovabbi_kepek_es_fajlok_torlodnek(self):
        k = self._tovabbi("a.jpg", 10)
        utak = [self.termek.kep.path, k.kep.path]
        for u in utak:
            self.assertTrue(os.path.exists(u))
        self.termek.delete()
        self.assertEqual(TermekKep.objects.count(), 0)
        for u in utak:
            self.assertFalse(os.path.exists(u))


class GaleriaAdminTesztek(TestCase):
    def setUp(self):
        self.kat = Kategoria.objects.create(nev="Mosógépek", slug="mosogepek")
        self.termek = Termek.objects.create(nev="T", slug="t", kategoria=self.kat, ar=1000)
        self.admin = User.objects.create_superuser("admin", "a@example.com", "Nagyon-Eros-Jelszo-77")
        self.client.force_login(self.admin)

    def test_inline_jelen_van_a_szerkesztoben(self):
        html = self.client.get(f"/admin/shop/termek/{self.termek.pk}/change/").content.decode()
        self.assertIn("kepek-TOTAL_FORMS", html)
        self.assertIn("összesen 5 kép lehet", html)

    def test_inline_legfeljebb_4_tovabbi_kep(self):
        from django.contrib.admin.sites import site
        from django.test import RequestFactory
        from .admin import TermekKepInline
        inline = TermekKepInline(Termek, site)
        keres = RequestFactory().get("/")
        keres.user = self.admin
        self.assertEqual(inline.get_max_num(keres, self.termek), 4)
        self.assertEqual(inline.get_extra(keres, self.termek), 4)
