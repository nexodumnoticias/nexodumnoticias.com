#!/bin/bash
# Prueba integral del motor de emisión (simula OBS y YouTube localmente)
FF=/tmp/ffm/imageio_ffmpeg/binaries/ffmpeg-linux-aarch64-v9.0.2
A=http://localhost:8001/api; T=$(cat /tmp/T)
st() { curl -s "$A/admin/tv/playout/status" -H "Authorization: Bearer $T" | python3 -c "import sys,json;d=json.load(sys.stdin);h=d['heartbeat'];print('  online=',d['online'],'mode=',h['mode'],'title=',h['title'],'live_ready=',h['live_input_ready'],'restarts=',h['output_restarts'])"; }
paths() { curl -s localhost:9997/v3/paths/list | python3 -c "import sys,json;print('  ', [(i['name'],i['ready']) for i in json.load(sys.stdin)['items']])"; }
echo "1) Estado inicial"; st
echo "2) OBS publica SIN autorización del admin (debe seguir grabado)"
timeout 100 $FF -hide_banner -loglevel error -re -f lavfi -i "testsrc2=s=1280x720:r=30" -f lavfi -i "sine=frequency=880" -c:v libx264 -preset ultrafast -b:v 2000k -g 60 -c:a aac -f flv "rtmp://127.0.0.1:1935/live/studio?user=obs&pass=obsTestPass123" > /tmp/obs.log 2>&1 &
OBS=$!
sleep 20; paths; st
echo "3) OBS con clave incorrecta (debe ser rechazado)"
timeout 6 $FF -hide_banner -loglevel error -re -f lavfi -i "testsrc2=s=640x360:r=30" -c:v libx264 -preset ultrafast -f flv "rtmp://127.0.0.1:1935/live/studio?user=obs&pass=mala" > /tmp/obsbad.log 2>&1; echo "  rc=$? $(tail -1 /tmp/obsbad.log)"
echo "4) Admin autoriza salida al aire (fuente: servidor de emisión)"
curl -s -o /dev/null -w "  start=%{http_code}\n" -X POST $A/admin/tv/live/start -H "Authorization: Bearer $T" -H "Content-Type: application/json" -d '{"source_type":"playout","title":"Prueba en directo desde OBS"}'
sleep 25; st
echo "5) OBS se corta (debe volver a la programación grabada)"
kill $OBS; sleep 20; st
echo "6) Falla del enlace a YouTube (se mata el proceso; debe reconectar)"
pkill -f "live2|/yt" ; pkill -f "1935/program -c copy"; sleep 25; st
echo "7) Finalizar directo"
curl -s -o /dev/null -w "  stop=%{http_code}\n" -X POST $A/admin/tv/live/stop -H "Authorization: Bearer $T"
sleep 3; tail -15 /tmp/engine.log
