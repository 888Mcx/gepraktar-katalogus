# Gépraktár katalógus telepítése Oracle szerverre (kezdőknek, Windowsról)

Az útmutató végén a katalógus a szervered IP-címén fut (`http://A.SZERVER.IP/`), és az admin felületen (`http://A.SZERVER.IP/admin/`) kezeled a kategóriákat és a termékeket.

Amit feltételezünk: megvan az ingyenes Oracle Ubuntu szervered, be tudsz lépni SSH-val (`ssh -i ... ubuntu@IP`), és a 80-as port meg van nyitva a felhőben (Security List) és a szerveren (iptables) is.

Sorrend:
1. [Helyi kipróbálás (nem kötelező)](#1-helyi-kipróbálás-nem-kötelező)
2. [A kód feltöltése GitHubra](#2-a-kód-feltöltése-githubra)
3. [Telepítés a szerveren](#3-telepítés-a-szerveren)
4. [Admin felhasználó és az oldal megnyitása](#4-admin-felhasználó-és-az-oldal-megnyitása)
5. [Használat: termékek kezelése](#5-használat-termékek-kezelése-az-adminban)
6. [Frissítés később](#6-frissítés-később)
7. [Hibakeresés](#7-hibakeresés)
8. [HTTPS később, domainnel](#8-https-később-domainnel)
9. [Mentés](#9-mentés-adatbázis-és-képek)

---

## 1. Helyi kipróbálás (nem kötelező)

Szükséges: [Python 3.11+](https://www.python.org/downloads/) (telepítéskor pipáld be: *Add python.exe to PATH*).

Csomagold ki a projektet ide: `C:\Users\saube\Documents\dev\webshop\gepraktar-katalogus` (itt van a `manage.py`). PowerShellben:

```powershell
cd C:\Users\saube\Documents\dev\webshop\gepraktar-katalogus

# virtuális környezet
python -m venv venv
venv\Scripts\Activate.ps1
# Ha a PowerShell tiltja: Set-ExecutionPolicy -Scope CurrentUser RemoteSigned   (majd újra az előző sor)

pip install -r requirements.txt
copy .env.example .env      # a minta helyi használatra kész (DEBUG=True)
python manage.py migrate
python manage.py seed       # 6 kategória + 12 mintatermék
python manage.py createsuperuser
python manage.py runserver
```

Megnyitás: <http://127.0.0.1:8000/> és <http://127.0.0.1:8000/admin/>. Leállítás: `Ctrl+C`.

---

## 2. A kód feltöltése GitHubra

A szerver a GitHubról tölti le a kódot, ezért először oda kell feltölteni.

**a) Git telepítése** (ha még nincs): <https://git-scm.com/download/win>, minden alapértelmezett beállítással. Utána nyiss új PowerShellt, és egyszer add meg a neved:

```powershell
git config --global user.name "Neved"
git config --global user.email "a-github-email-cimed@példa.hu"
```

**b) Új repo a GitHubon:** lépj be a <https://github.com> oldalra, jobb felül **+ → New repository**.
- Repository name: `gepraktar-katalogus`
- Legyen **Public** (így a szerver jelszó nélkül le tudja tölteni; titok nincs a kódban, a `.env` nincs benne)
- **Ne** pipálj be semmit (se README, se .gitignore), hagyd üresen.
- **Create repository**. A következő oldalon megkapod a címet: `https://github.com/FELHASZNALONEVED/gepraktar-katalogus.git`

**c) Feltöltés PowerShellből:**

```powershell
cd C:\Users\saube\Documents\dev\webshop\gepraktar-katalogus
git init -b main
git add .
git status
```

A `git status` listájában **nem** szerepelhet `.env`, `db.sqlite3`, `venv` és `media` (a `.gitignore` kizárja őket). Ha mégis, állj meg és szólj. Ha rendben:

```powershell
git commit -m "Gepraktar katalogus"
git remote add origin https://github.com/FELHASZNALONEVED/gepraktar-katalogus.git
git push -u origin main
```

Az első `git push`-nál felugrik egy böngészős GitHub-bejelentkezés, azt hagyd jóvá. (Az `LF will be replaced by CRLF` figyelmeztetés ártalmatlan.)

---

## 3. Telepítés a szerveren

**a) Belépés** PowerShellből (a kulcsfájl neve és az IP legyen a tiéd):

```powershell
ssh -i "$env:USERPROFILE\Downloads\ssh-key-....key" ubuntu@A.SZERVER.IP
```

**b) A kód letöltése és a telepítő script futtatása** (már a szerveren, az `ubuntu@...` sorban; a GitHub-címet cseréld a sajátodra):

```bash
git clone https://github.com/FELHASZNALONEVED/gepraktar-katalogus.git /home/ubuntu/gepraktar
bash /home/ubuntu/gepraktar/deploy/telepites.sh https://github.com/FELHASZNALONEVED/gepraktar-katalogus.git
```

A script kb. 3-6 percig fut. Mit csinál:
- megkeresi a szerver nyilvános IP-címét (vagy megadhatod a végén: `... .git 123.45.67.89`),
- létrehoz 1 GB swapet (az 1 GB RAM-os gépnek jót tesz),
- telepíti a szükséges csomagokat, létrehozza a Python környezetet,
- létrehozza a `.env` fájlt egyedi, véletlen `SECRET_KEY`-jel, az IP-címeddel (`ALLOWED_HOSTS`, `CSRF_TRUSTED_ORIGINS`), `DEBUG=False` és `HTTPS=False` beállítással,
- lefuttatja a `migrate`, `collectstatic` és `seed` parancsokat (a 6 mintakategória és 12 mintatermék betöltődik),
- beállítja a jogosultságokat, a gunicorn szolgáltatást és az nginx-et, és újraindítja őket.

A végén kiírja: `KÉSZ! Az oldal működik (HTTP 200)`. A script újrafuttatható, nem írja felül a `.env`-et.

---

## 4. Admin felhasználó és az oldal megnyitása

Még a szerveren:

```bash
cd /home/ubuntu/gepraktar
source venv/bin/activate
python manage.py createsuperuser
```

Megkérdezi a felhasználónevet, az emailt (üresen hagyható) és kétszer a jelszót (gépelés közben nem látszik, ez normális). Válassz hosszú, egyedi jelszót.

Ezután böngészőben:
- **Katalógus:** `http://A.SZERVER.IP/`
- **Admin:** `http://A.SZERVER.IP/admin/`

(HTTP-n, nem HTTPS-en! Domain nélkül nincs tanúsítvány, ezért a böngésző „Nem biztonságos” jelzést mutat, ez most normális.)

---

## 5. Használat: termékek kezelése az adminban

- **Shop → Kategóriák:** új kategória felvétele (a „Slug” magától kitöltődik), sorrend módosítása (kisebb szám = előrébb).
- **Shop → Termékek:** a lista táblázatában közvetlenül átírhatod az **árat, a készletet, az aktív jelölést és a sorrendet**, majd a lap alján **Mentés**. Keresés névre, szűrés kategóriára / állapotra / aktívra.
- **Új termék:** jobb felül „Új termék”: név, kategória, állapot, leírás, ár, készlet, kép feltöltése (egyszerre összesen max. 50 MB, a nagy képeket a program automatikusan 1600 pixelre kicsinyíti).
- **Elfogyott termék:** állítsd a készletet 0-ra (vagy jelöld ki a listában, és a „Művelet” menüből: „Jelölés: Elfogyott”). Az oldalon „Elfogyott” jelenik meg.
- **Elrejtés:** vedd ki az „Aktív” pipát, a termék eltűnik az oldalról, de megmarad az adminban.
- A mintatermékeket nyugodtan átírhatod vagy törölheted. Kategóriát csak akkor lehet törölni, ha nincs benne termék.

---

## 6. Frissítés később

Ha módosítottál a kódon (a gépeden, `C:\Users\saube\Documents\dev\webshop\gepraktar-katalogus`):

```powershell
git add .
git commit -m "Mit módosítottál"
git push
```

Majd a szerveren (SSH-ban):

```bash
bash /home/ubuntu/gepraktar/deploy/frissites.sh
```

A frissítés a termékeket, a képeket és a `.env`-et nem érinti, mert azok a szerveren vannak, nem a gitben. Fontos: a termékek és képek az admin felületen keletkeznek, ezeket a `git push` nem viszi fel, és nem is kell.

---

## 7. Hibakeresés

**Az oldal nem jön be (időtúllépés):** a 80-as portot a felhőben is meg kell nyitni: Oracle konzol → a gép alhálózata → Security List → Add Ingress Rules → Source CIDR `0.0.0.0/0`, TCP, port `80` (és `443`). A szerveren: `sudo iptables -L INPUT -n | grep -E "dpt:(80|443)"` mutasson két sort.

**502 Bad Gateway** (az nginx él, de a Django nem válaszol):

```bash
sudo systemctl status gepraktar --no-pager
sudo journalctl -u gepraktar -n 50 --no-pager
```

Gyakori okok: hibás `.env` (pl. hiányzó `SECRET_KEY`), nem futott le a `migrate`, vagy a szolgáltatás nem indult el. Javítás után: `sudo systemctl restart gepraktar`.

**403 Forbidden vagy hiányzó CSS/képek** (az oldal csupasz, vagy a képek nem látszanak): jogosultsági gond, hogy az nginx nem éri el a fájlokat.

```bash
chmod o+x /home/ubuntu
chmod -R o+rX /home/ubuntu/gepraktar/staticfiles /home/ubuntu/gepraktar/media
sudo tail -n 20 /var/log/nginx/error.log
```

(A `Permission denied` sor az `error.log`-ban ezt jelzi.) Ha a CSS hiányzik, futtasd még: `cd /home/ubuntu/gepraktar && venv/bin/python manage.py collectstatic --noinput`.

**„Bad Request (400)”:** a böngészőben beírt cím nincs az `ALLOWED_HOSTS`-ban. Nézd meg: `nano /home/ubuntu/gepraktar/.env`, majd `sudo systemctl restart gepraktar`. Ez akkor is előfordul, ha az Oracle más IP-címet adott a gépnek (újraindítás/újralétrehozás után). Írd át az IP-t az `ALLOWED_HOSTS` és a `CSRF_TRUSTED_ORIGINS` sorban.

**Admin belépés: „CSRF verification failed”:** a `CSRF_TRUSTED_ORIGINS` legyen pontosan `http://A.SZERVER.IP` (http, port nélkül), és a `.env`-ben `HTTPS=False`. Módosítás után: `sudo systemctl restart gepraktar`.

**Admin belépés: átirányít, de nem lépsz be:** a `.env`-ben `HTTPS=True` van, de még nincs tanúsítvány. Állítsd `False`-ra, és indítsd újra a szolgáltatást.

**Képfeltöltésnél „413 Request Entity Too Large”:** a feltöltött képek együtt nagyobbak 50 MB-nál. Kicsinyítsd (a telefonos fotók általában belefér).

**Az nginx nem indul:** `sudo nginx -t` kiírja a hibás sort.

**A telepítő script hibával áll meg:** olvasd el az utolsó sort, javítsd, és futtasd újra, nyugodtan újrafuttatható. Ha a `git clone` privát repo miatt kér jelszót, tedd a repót Publicra (GitHub → Settings → Danger Zone → Change visibility).

**Hasznos parancsok:**

```bash
sudo systemctl restart gepraktar      # a Django újraindítása
sudo systemctl restart nginx          # az nginx újraindítása
sudo journalctl -u gepraktar -f       # a napló élőben (kilépés: Ctrl+C)
free -m                               # memória és swap
```

---

## 8. HTTPS később, domainnel

Ha lesz domained:

1. A domain DNS-beállításában hozz létre egy **A rekordot** a szerver IP-címére (és `www`-ra is, ha kell). Várd meg, amíg terjed (perc-óra).
2. A szerveren: nginx `server_name` átírása:
   ```bash
   sudo nano /etc/nginx/sites-available/gepraktar
   ```
   A `server_name _;` sor helyett: `server_name pelda.hu www.pelda.hu;` (a sajátoddal). Mentés: `Ctrl+O`, `Enter`, kilépés: `Ctrl+X`. Majd `sudo nginx -t && sudo systemctl reload nginx`.
3. Certbot telepítése és tanúsítvány kérése (a 443-as port is legyen nyitva a felhőben és az iptablesben):
   ```bash
   sudo apt install -y certbot python3-certbot-nginx
   sudo certbot --nginx -d pelda.hu -d www.pelda.hu
   ```
   Az átirányítást kérd be, amikor rákérdez. A tanúsítvány magától megújul.
4. A `.env` átírása:
   ```bash
   nano /home/ubuntu/gepraktar/.env
   ```
   ```
   ALLOWED_HOSTS=pelda.hu,www.pelda.hu,A.SZERVER.IP,localhost,127.0.0.1
   CSRF_TRUSTED_ORIGINS=https://pelda.hu,https://www.pelda.hu
   HTTPS=True
   ```
5. `sudo systemctl restart gepraktar`, és nyisd meg: `https://pelda.hu/admin/`.

A certbot módosítja az nginx beállítást a szerveren. A `frissites.sh` ezt nem írja felül (az nginx beállítást csak a `telepites.sh` másolja, ezért a telepítőt domain beállítása után **ne** futtasd újra).

---

## 9. Mentés (adatbázis és képek)

Az adatok a szerveren vannak: `db.sqlite3` (termékek, adminok) és a `media/` mappa (képek). Rendszeresen mentsd a gépedre, PowerShellből (kulcsfájl és IP a tiéd):

```powershell
scp -i "$env:USERPROFILE\Downloads\ssh-key-....key" ubuntu@A.SZERVER.IP:/home/ubuntu/gepraktar/db.sqlite3 .
scp -r -i "$env:USERPROFILE\Downloads\ssh-key-....key" ubuntu@A.SZERVER.IP:/home/ubuntu/gepraktar/media .
```
