#!/usr/bin/env bash
# Frissítés a szerveren: új kód letöltése GitHubról és újraindítás.
# Használat:  bash /home/ubuntu/gepraktar/deploy/frissites.sh
# A feltöltött képeket (media/), az adatbázist (db.sqlite3) és a .env fájlt nem érinti.
set -euo pipefail

APP_DIR="/home/ubuntu/gepraktar"
cd "$APP_DIR"

echo "==> Kód frissítése (git pull)"
git pull --ff-only

echo "==> Függőségek"
venv/bin/pip install -r requirements.txt

echo "==> Adatbázis migráció"
venv/bin/python manage.py migrate --noinput

echo "==> Statikus fájlok"
venv/bin/python manage.py collectstatic --noinput

echo "==> Jogosultságok"
chmod -R o+rX "$APP_DIR/staticfiles" "$APP_DIR/media" 2>/dev/null || true

echo "==> Újraindítás"
sudo systemctl restart gepraktar

sleep 2
echo "Kész. Állapot: $(systemctl is-active gepraktar)"
