# Gépraktár katalógus (Django)

Új és használt háztartási gépek **katalógusa**: a látogatók rácsban látják a termékeket, szűrhetnek kategóriára és állapotra, megnyithatják a termékoldalt, és mindenhol látják az aktuális készletet („Raktáron: N db” / „Elfogyott”) és az árat. **Nincs** regisztráció, belépés, kosár vagy rendelés. Az egész tartalmat az admin felületen (`/admin`) lehet kezelni: kategóriák, termékek (név, leírás, ár, készlet, kép, aktív/rejtett, sorrend).

Django 4.2 LTS, SQLite (alapból), a feltöltött képek a szerver lemezén (`media/`) vannak. Éles futtatás: Oracle Cloud ingyenes Ubuntu szerver, gunicorn + nginx.

**Telepítés a szerverre és helyi futtatás lépésről lépésre: [TELEPITES_ORACLE.md](TELEPITES_ORACLE.md)**

## Gyors helyi indítás (Windows PowerShell)

```powershell
python -m venv venv
venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python manage.py migrate
python manage.py seed
python manage.py createsuperuser
python manage.py runserver
```

Megnyitás: <http://127.0.0.1:8000/> és <http://127.0.0.1:8000/admin/>. Tesztek: `python manage.py test`.

## Mit hol találsz?

```
manage.py                  Django parancssori eszköz
requirements.txt           a szükséges Python csomagok
.env.example               minta a beállításokhoz (másold .env néven)
TELEPITES_ORACLE.md        telepítési útmutató (magyarul, kezdőknek)
gepraktar_site/            a projekt beállításai (settings.py), URL-térkép
shop/                      a katalógus alkalmazás
  models.py                Kategoria, Termek
  admin.py                 az admin felület beállításai
  views.py, urls.py        a lista és a termékoldal
  management/commands/seed.py   mintaadatok (6 kategória, 12 termék)
  tests.py                 automatikus tesztek
templates/                 HTML sablonok (base.html, shop/...)
static/                    CSS, logó, hero kép
deploy/
  telepites.sh             egyparancsos telepítő az Oracle szerverre
  frissites.sh             frissítés GitHubról
  gepraktar.service        gunicorn systemd szolgáltatás
  gepraktar.nginx.conf     nginx beállítás (static + media + proxy)
```

## Beállítások (.env)

| Változó | Jelentés |
|---|---|
| `SECRET_KEY` | titkos kulcs (élesen kötelező; a telepítő script generálja) |
| `DEBUG` | helyben `True`, élesen `False` |
| `ALLOWED_HOSTS` | az engedélyezett címek, vesszővel (IP, domain) |
| `CSRF_TRUSTED_ORIGINS` | teljes cím sémával, pl. `http://1.2.3.4` vagy `https://pelda.hu` |
| `HTTPS` | `False` (alap): sima HTTP, IP-n működik az admin. `True`: HTTPS-átirányítás és biztonságos sütik (domain + tanúsítvány után) |
| `DATABASE_URL` | nem kötelező; üresen SQLite (`db.sqlite3`) |
| `BOLT_EMAIL`, `BOLT_TELEFON` | a láblécben és a termékoldalon megjelenő elérhetőség |
