#!/usr/bin/env bash
# NEXODUM TV - Comprobación de compatibilidad para Mac/Linux (SOLO LECTURA)
cd "$(dirname "$0")"
OUT=informe-compatibilidad.txt; F=0; W=0
r() { echo "[$1] $2: $3" | tee -a "$OUT"; [ "$1" = FALLA ] && F=$((F+1)); [ "$1" = AVISO ] && W=$((W+1)); return 0; }
: > "$OUT"
if [ "$(uname)" = Darwin ]; then
  CORES=$(sysctl -n hw.physicalcpu); RAM=$(( $(sysctl -n hw.memsize) / 1073741824 )); OSV=$(sw_vers -productVersion)
  [ "${OSV%%.*}" -ge 12 ] && r OK macOS "$OSV" || r FALLA macOS "$OSV (se necesita 12 o más nuevo)"
else
  CORES=$(nproc); RAM=$(( $(grep MemTotal /proc/meminfo | awk '{print $2}') / 1048576 )); r OK Linux "$(uname -sr)"
fi
[ "$CORES" -ge 4 ] && r OK Procesador "$CORES núcleos" || r AVISO Procesador "$CORES núcleos (justo)"
[ "$RAM" -ge 8 ] && r OK Memoria "$RAM GB" || r AVISO Memoria "$RAM GB (8 GB recomendado)"
FREE=$(df -Pk . | awk 'NR==2{print int($4/1048576)}'); [ "$FREE" -ge 25 ] && r OK "Disco libre" "$FREE GB" || r FALLA "Disco libre" "$FREE GB"
command -v docker >/dev/null && r OK Docker "$(docker --version)" || r INFO Docker "no instalado todavía"
PANEL=$(grep '^NEXODUM_API=' .env 2>/dev/null | sed -E 's#^NEXODUM_API=https?://##; s#/.*##'); PANEL=${PANEL:-nexodumnoticias.com}
for H in a.rtmps.youtube.com "$PANEL" registry-1.docker.io; do
  curl -s -o /dev/null --connect-timeout 6 "https://$H" 2>/dev/null; RC=$?; [ "$RC" -ne 6 ] && [ "$RC" -ne 7 ] && [ "$RC" -ne 28 ] && r OK Red "$H:443 accesible" || r FALLA Red "$H:443 bloqueado"
done
echo "RESULTADO: $([ $F -gt 0 ] && echo "NO COMPATIBLE TODAVÍA ($F fallas)" || echo "COMPATIBLE ($W avisos)")" | tee -a "$OUT"
echo "Medí la subida en https://fast.com (6 Mbps o más). No se modificó nada." | tee -a "$OUT"
