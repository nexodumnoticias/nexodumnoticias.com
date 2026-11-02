#!/usr/bin/env bash
# Instalación en un VPS Ubuntu 22.04/24.04 limpio. Ejecutar como root: bash install.sh
set -euo pipefail
apt-get update
apt-get install -y ca-certificates curl ufw
if ! command -v docker >/dev/null; then curl -fsSL https://get.docker.com | sh; fi
ufw allow OpenSSH
ufw allow 1935/tcp    # OBS (RTMP)
ufw allow 8890/udp    # OBS (SRT)
ufw allow 8888/tcp    # HLS de monitoreo (opcional, cerrar si no se usa)
ufw --force enable
[ -f .env ] || { cp .env.example .env; echo "Completá .env y volvé a ejecutar."; exit 1; }
grep -q '^PLAYOUT_TOKEN=.\+' .env || { echo "Falta PLAYOUT_TOKEN en .env"; exit 1; }
grep -q '^OBS_PASSWORD=.\{12,\}' .env || { echo "OBS_PASSWORD debe tener al menos 12 caracteres"; exit 1; }
chmod 600 .env
OBS_PASSWORD=$(grep '^OBS_PASSWORD=' .env | cut -d= -f2-)
HASH=$(printf %s "$OBS_PASSWORD" | openssl dgst -binary -sha256 | openssl base64)
sed "s|__OBS_PASSWORD_SHA256__|$HASH|" mediamtx.yml.template > mediamtx.yml
chmod 600 mediamtx.yml
docker compose up -d --build
docker compose ps
echo "Listo. Ver registros: docker compose logs -f engine"
