#!/usr/bin/env bash
# NEXODUM TV — servidor de emisión 24/7 en una computadora Mac o Linux
set -euo pipefail
cd "$(dirname "$0")"
echo; echo "=== NEXODUM TV - Servidor de emisión 24/7 ==="; echo
command -v docker >/dev/null || { echo "Falta Docker Desktop: https://www.docker.com/products/docker-desktop/"; exit 1; }
docker info >/dev/null 2>&1 || { echo "Abrí Docker Desktop y volvé a ejecutar."; exit 1; }

if ! grep -q '^OUTPUT_URL=rtmps://' .env; then
  read -r -s -p "Pegá la CLAVE DE TRANSMISIÓN de YouTube Studio (no se muestra): " KEY; echo
  [[ "$KEY" =~ ^[A-Za-z0-9_-]{8,}$ ]] || { echo "La clave no parece válida."; exit 1; }
  sed -i.bak "s|^OUTPUT_URL=.*|OUTPUT_URL=rtmps://a.rtmps.youtube.com:443/live2/$KEY|" .env && rm -f .env.bak
fi
if ! grep -q '^OBS_PASSWORD=.\{12,\}' .env; then
  PW=$(LC_ALL=C tr -dc 'A-Za-z0-9' </dev/urandom | head -c 20)
  sed -i.bak "s|^OBS_PASSWORD=.*|OBS_PASSWORD=$PW|" .env && rm -f .env.bak
fi
chmod 600 .env
PW=$(grep '^OBS_PASSWORD=' .env | cut -d= -f2-)
HASH=$(printf %s "$PW" | openssl dgst -binary -sha256 | openssl base64)
sed "s|__OBS_PASSWORD_SHA256__|$HASH|" mediamtx.yml.template > mediamtx.yml

docker compose up -d --build
echo; echo "LISTO: NEXODUM TV está emitiendo hacia YouTube Live (estado en el panel: Emisión 24/7)."
echo "OBS en esta computadora -> Servidor: rtmp://127.0.0.1:1935/live  Clave: studio?user=obs&pass=$PW"
echo "Desactivá la suspensión automática de la computadora mientras emite."
