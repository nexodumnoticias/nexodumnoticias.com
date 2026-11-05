@echo off
cd /d "%~dp0"
echo Deteniendo NEXODUM TV en esta computadora...
docker compose down
echo Listo. La emision desde esta computadora quedo detenida.
pause
