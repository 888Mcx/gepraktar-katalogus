#!/usr/bin/env bash
# Gépraktár katalógus telepítése Oracle Ubuntu szerverre (ubuntu felhasználó).
#
# Használat (a szerveren, SSH-ban):
#   git clone https://github.com/FELHASZNALO/REPO.git /home/ubuntu/gepraktar
#   bash /home/ubuntu/gepraktar/deploy/telepites.sh https://github.com/FELHASZNALO/REPO.git [SZERVER_IP]
#
# - Az első paraméter a GitHub repo címe (kötelező). A repo legyen publikus.
# - A második paraméter a szerver nyilvános IP-címe. Ha kihagyod, a script megkeresi
#   (curl ifconfig.me).
# - A script újrafuttatható: a meglévő .env-et (és a SECRET_KEY-t) nem írja felül.
set -euo pipefail

REPO_URL="${1:-}"
IP="${2:-}"
APP_DIR="/home/ubuntu/gepraktar"
SWAP_FILE="/swapfile"

if [ -z "$REPO_URL" ]; then
    echo "Hiányzik a GitHub repo címe."
    echo "Használat: bash deploy/telepites.sh https://github.com/FELHASZNALO/REPO.git [SZERVER_IP]"
    exit 1
fi
if [ "$(id -u)" -eq 0 ]; then
    echo "Ne rootként (sudo-val) indítsd, hanem az ubuntu felhasználóval: bash telepites.sh ..."
    exit 1
fi
if [ "$HOME" != "/home/ubuntu" ]; then
    echo "Ez a script az ubuntu felhasználóra készült (HOME=/home/ubuntu), most: $HOME"
    exit 1
fi

lepes() { echo; echo "==> $*"; }

# --- 1) Nyilvános IP-cím ----------------------------------------------------
lepes "1/9 A szerver nyilvános IP-címe"
if [ -z "$IP" ]; then
    for cim in https://ifconfig.me https://api.ipify.org https://checkip.amazonaws.com; do
        IP="$(curl -fsS -4 --max-time 10 "$cim" 2>/dev/null | tr -d '[:space:]' || true)"
        if [[ "$IP" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then break; fi
        IP=""
    done
fi
if ! [[ "$IP" =~ ^[0-9]+\.[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
    echo "Nem sikerült megállapítani az IP-címet. Add meg kézzel második paraméterként:"
    echo "  bash $APP_DIR/deploy/telepites.sh $REPO_URL 123.45.67.89"
    exit 1
fi
echo "IP-cím: $IP"

# --- 2) Swap (1 GB RAM-os gépen a pip és a gunicorn miatt hasznos) ----------
lepes "2/9 Swapfile (1 GB)"
if [ -n "$(swapon --show --noheadings)" ]; then
    echo "Már van aktív swap, kihagyom."
else
    if [ ! -f "$SWAP_FILE" ]; then
        sudo fallocate -l 1G "$SWAP_FILE" || sudo dd if=/dev/zero of="$SWAP_FILE" bs=1M count=1024
        sudo chmod 600 "$SWAP_FILE"
        sudo mkswap "$SWAP_FILE"
    fi
    sudo swapon "$SWAP_FILE"
    if ! grep -qs "^$SWAP_FILE " /etc/fstab; then
        echo "$SWAP_FILE none swap sw 0 0" | sudo tee -a /etc/fstab >/dev/null
    fi
    echo "Swap bekapcsolva."
fi

# --- 3) Csomagok -------------------------------------------------------------
lepes "3/9 Szükséges csomagok"
sudo apt-get update -y
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y python3-venv python3-pip nginx git curl

# --- 4) Kód letöltése --------------------------------------------------------
lepes "4/9 Kód letöltése a GitHubról"
if [ -d "$APP_DIR/.git" ]; then
    git -C "$APP_DIR" pull --ff-only
elif [ -e "$APP_DIR" ]; then
    echo "A $APP_DIR már létezik, de nem git repo. Töröld vagy nevezd át, majd futtasd újra."
    exit 1
else
    git clone "$REPO_URL" "$APP_DIR"
fi
cd "$APP_DIR"

# --- 5) Virtuális környezet és csomagok --------------------------------------
lepes "5/9 Python környezet és függőségek"
[ -d venv ] || python3 -m venv venv
venv/bin/pip install --upgrade pip
venv/bin/pip install -r requirements.txt

# --- 6) .env létrehozása -----------------------------------------------------
lepes "6/9 Beállítófájl (.env)"
if [ -f .env ]; then
    echo "A .env már létezik, nem írom felül."
else
    SECRET_KEY="$(venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(50))')"
    umask 077
    cat > .env <<ENV
# A deploy/telepites.sh hozta létre. Ezt a fájlt SOHA ne tedd fel gitre.
SECRET_KEY=$SECRET_KEY
DEBUG=False
ALLOWED_HOSTS=$IP,localhost,127.0.0.1
CSRF_TRUSTED_ORIGINS=http://$IP
# Amíg nincs domain és HTTPS, maradjon False (különben nem működik az admin belépés)
HTTPS=False
BOLT_EMAIL=gepraktareu81@gmail.com
BOLT_TELEFON=+36-20-327-1383
LOG_LEVEL=INFO
ENV
    umask 022
    chmod 600 .env
    echo ".env elkészült (egyedi SECRET_KEY-vel)."
fi

# --- 7) Adatbázis, statikus fájlok, mintaadatok ------------------------------
lepes "7/9 Adatbázis, statikus fájlok, mintaadatok"
mkdir -p media
venv/bin/python manage.py migrate --noinput
venv/bin/python manage.py collectstatic --noinput
venv/bin/python manage.py seed

# --- 8) Jogosultságok (hogy a nginx olvashassa a statikus fájlokat és képeket)
lepes "8/9 Jogosultságok"
chmod o+x /home/ubuntu                       # a nginx (www-data) átmehet a home mappán
chmod 755 "$APP_DIR"
chmod 755 "$APP_DIR/media"
chmod -R o+rX "$APP_DIR/staticfiles" "$APP_DIR/media"
chmod 600 "$APP_DIR/.env"
[ -f "$APP_DIR/db.sqlite3" ] && chmod 664 "$APP_DIR/db.sqlite3" || true

# --- 9) systemd + nginx ------------------------------------------------------
lepes "9/9 Szolgáltatás és nginx"
sudo cp "$APP_DIR/deploy/gepraktar.service" /etc/systemd/system/gepraktar.service
sudo cp "$APP_DIR/deploy/gepraktar.nginx.conf" /etc/nginx/sites-available/gepraktar
sudo ln -sf /etc/nginx/sites-available/gepraktar /etc/nginx/sites-enabled/gepraktar
sudo rm -f /etc/nginx/sites-enabled/default
sudo systemctl daemon-reload
sudo systemctl enable gepraktar >/dev/null
sudo systemctl restart gepraktar
sudo nginx -t
sudo systemctl enable nginx >/dev/null
sudo systemctl restart nginx

# Rövid önellenőrzés
sleep 2
KOD="$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1/ || true)"

echo
if [ "$KOD" = "200" ]; then
    echo "KÉSZ! Az oldal működik (HTTP $KOD)."
else
    echo "FIGYELEM: a helyi próba HTTP kódja: $KOD (200-at vártunk)."
    echo "Nézd meg: sudo journalctl -u gepraktar -n 50 --no-pager"
fi
echo
echo "Következő lépés: admin felhasználó létrehozása:"
echo "  cd $APP_DIR && source venv/bin/activate && python manage.py createsuperuser"
echo
echo "Utána:  http://$IP/        (a katalógus)"
echo "        http://$IP/admin/  (az admin felület)"
