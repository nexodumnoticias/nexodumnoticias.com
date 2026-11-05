#!/usr/bin/env python3
"""NEXODUM TV — servidor de emisión 24/7 (playout).

Arquitectura:
  [alimentador ffmpeg] --MPEG-TS/UDP local--> [salida ffmpeg persistente] --RTMPS--> YouTube Live
El alimentador cambia (video programado / directo OBS / placa) sin cortar la conexión con YouTube:
cada alimentador continúa la línea de tiempo con -output_ts_offset y la salida copia sin recodificar.
"""
import hashlib
import json
import logging
import os
import shutil
import signal
import subprocess
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

VERSION = "1.0.1"
UA = f"NEXODUM-TV-Playout/{VERSION} (+https://nexodumnoticias.com)"
API = os.environ["NEXODUM_API"].rstrip("/")            # ej. https://nexodumnoticias.com/api
TOKEN = os.environ["PLAYOUT_TOKEN"]
FFMPEG = os.environ.get("FFMPEG_BIN", "ffmpeg")
CACHE = os.environ.get("CACHE_DIR", "/var/lib/nexodum/cache")
CACHE_MAX_GB = float(os.environ.get("CACHE_MAX_GB", "15"))
OUTPUT_URL = os.environ.get("OUTPUT_URL", "")          # si se define, reemplaza a la URL+clave del panel
PROGRAM_URL = os.environ.get("PROGRAM_URL", "rtmp://mediamtx:1935/program")  # señal de programa (monitor/HLS)
LIVE_INPUT = os.environ.get("LIVE_INPUT_URL", "rtmp://mediamtx:1935/live/studio")
MEDIAMTX_API = os.environ.get("MEDIAMTX_API", "http://mediamtx:9997")
LIVE_PATH = os.environ.get("LIVE_PATH", "live/studio")
FONT = os.environ.get("FONT_FILE", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf")
VBITRATE = os.environ.get("VIDEO_BITRATE", "3000k")
PRESET = os.environ.get("X264_PRESET", "veryfast")
BUS = "udp://127.0.0.1:12000?pkt_size=1316"
BUS_OUT = BUS + "&localport=12001"
FAIL_TTL = 600

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("playout")

ENCODE = ["-vf", "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2,fps=30,format=yuv420p",
          "-c:v", "libx264", "-preset", PRESET, "-profile:v", "high", "-b:v", VBITRATE, "-maxrate", VBITRATE,
          "-bufsize", "6000k", "-g", "60", "-keyint_min", "60", "-sc_threshold", "0", "-bf", "0",
          "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", "-af", "aresample=async=1000"]


def now_utc():
    return datetime.now(timezone.utc)


def api(method, path, body=None, timeout=10):
    req = urllib.request.Request(f"{API}{path}", method=method, headers={"X-Playout-Token": TOKEN, "Content-Type": "application/json", "User-Agent": UA},
                                 data=json.dumps(body).encode() if body is not None else None)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def has_audio(path):
    p = subprocess.run([FFMPEG, "-hide_banner", "-i", path], capture_output=True, text=True)
    return "Audio:" in p.stderr


class Cache:
    """Descarga y conserva localmente los videos para no depender de la red durante la emisión."""

    def __init__(self):
        os.makedirs(CACHE, exist_ok=True)
        self.lock = threading.Lock()
        self.busy = set()

    def path_for(self, url):
        return os.path.join(CACHE, hashlib.sha1(url.encode()).hexdigest() + os.path.splitext(url)[1][:5])

    def ready(self, url):
        p = self.path_for(url)
        return p if os.path.exists(p) else None

    def fetch(self, url):
        p = self.path_for(url)
        with self.lock:
            if os.path.exists(p) or url in self.busy:
                return
            self.busy.add(url)
        try:
            full = url if url.startswith("http") else API.rsplit("/api", 1)[0] + url
            tmp = p + ".part"
            req = urllib.request.Request(full, headers={"User-Agent": UA})
            with urllib.request.urlopen(req, timeout=60) as r, open(tmp, "wb") as f:
                shutil.copyfileobj(r, f, 1024 * 1024)
            os.replace(tmp, p)
            log.info("Cache: descargado %s", url)
        except Exception as e:  # noqa: BLE001
            log.warning("Cache: no se pudo descargar %s: %s", url, e)
        finally:
            self.busy.discard(url)
        self.trim()

    def prefetch(self, videos):
        for v in videos:
            if v.get("url") and not self.ready(v["url"]):
                threading.Thread(target=self.fetch, args=(v["url"],), daemon=True).start()

    def trim(self):
        files = sorted((os.path.join(CACHE, f) for f in os.listdir(CACHE) if not f.endswith(".part")), key=os.path.getatime)
        total = sum(os.path.getsize(f) for f in files)
        while files and total > CACHE_MAX_GB * 1024 ** 3:
            f = files.pop(0)
            total -= os.path.getsize(f)
            os.remove(f)

    def count(self):
        return len([f for f in os.listdir(CACHE) if not f.endswith(".part")])


class Relay:
    """Proceso ffmpeg supervisado; se reinicia solo con espera progresiva si se cae o se congela."""

    def __init__(self, name, build):
        self.name, self.build = name, build
        self.proc, self.url = None, ""
        self.seen = False
        self.restarts = 0
        self.last_progress = time.monotonic()
        self.backoff = 2
        self.next_try = 0

    def start(self):
        self.proc = subprocess.Popen([FFMPEG, "-hide_banner", "-loglevel", "error", "-nostats", "-progress", "pipe:1"] + self.build(self.url),
                                     stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.last_progress = time.monotonic()
        self.seen = False
        threading.Thread(target=self._read, args=(self.proc,), daemon=True).start()
        log.info("%s iniciada (reinicios: %d)", self.name, self.restarts)

    def _read(self, proc):
        for line in proc.stdout:
            if line.startswith("out_time_us=") and line.strip() != "out_time_us=N/A":
                self.last_progress = time.monotonic()
                self.seen = True

    def ok(self):
        return bool(self.proc and self.proc.poll() is None and time.monotonic() - self.last_progress < 25)

    def flowing(self):
        return self.ok() and self.seen

    def check(self, url):
        if url != self.url:
            self.url = url
            self.stop()
        if not url:
            return
        if self.ok():
            if time.monotonic() - self.last_progress < 5:
                self.backoff = 2
            return
        if time.monotonic() < self.next_try:
            return
        if self.proc:
            log.warning("%s caída o congelada: reconectando (espera %ss)", self.name, self.backoff)
            self.stop()
            self.restarts += 1
        self.next_try = time.monotonic() + self.backoff
        self.backoff = min(self.backoff * 2, 60)
        self.start()

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(5)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc = None


def program_cmd(url):
    # Bus local (UDP) -> señal de programa en MediaMTX, sin recodificar
    return ["-fflags", "+genpts+discardcorrupt", "-i", BUS + "&fifo_size=2000000&overrun_nonfatal=1",
            "-map", "0:v:0", "-map", "0:a:0", "-c", "copy", "-tag:v", "7", "-tag:a", "10", "-bsf:a", "aac_adtstoasc",
            "-f", "flv", "-flvflags", "no_duration_filesize", url]


def uplink_cmd(url):
    # Programa -> YouTube Live (RTMPS), sin recodificar
    return ["-rw_timeout", "10000000", "-i", PROGRAM_URL, "-c", "copy", "-f", "flv", "-flvflags", "no_duration_filesize", url]


class Feeder:
    """Un único alimentador activo: video programado, directo o placa."""

    def __init__(self):
        self.proc = None
        self.key = None
        self.info = {}
        self.started = 0
        self.t0 = time.monotonic()

    def _launch(self, inputs, key, info):
        self.stop()
        offset = f"{time.monotonic() - self.t0 + 0.5:.3f}"
        cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-nostats"] + inputs + ENCODE + [
            "-output_ts_offset", offset, "-muxdelay", "0", "-f", "mpegts", BUS_OUT]
        self.proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        self.key, self.info, self.started = key, info, time.monotonic()
        log.info("Al aire: %s (%s)", info.get("title"), info.get("mode"))

    def play_file(self, path, seek, key, info):
        inputs = ["-re", "-ss", str(max(0, int(seek))), "-i", path]
        if not has_audio(path):
            inputs += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo", "-map", "0:v:0", "-map", "1:a:0", "-shortest"]
        else:
            inputs += ["-map", "0:v:0", "-map", "0:a:0"]
        self._launch(inputs, key, info)

    def play_live(self, url, key, info):
        self._launch(["-rw_timeout", "8000000", "-i", url, "-map", "0:v:0", "-map", "0:a:0?"], key, info)

    def play_slate(self, text):
        safe = text.replace(":", " ").replace("'", " ")[:60]
        vf = (f"drawtext=fontfile={FONT}:text='NEXODUM TV':fontcolor=white:fontsize=80:x=(w-text_w)/2:y=260,"
              f"drawtext=fontfile={FONT}:text='{safe}':fontcolor=0xFF6B35:fontsize=34:x=(w-text_w)/2:y=380")
        inputs = ["-re", "-f", "lavfi", "-i", "color=c=0x0A0F1D:s=1280x720:r=30", "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                  "-map", "0:v:0", "-map", "1:a:0"]
        enc = list(ENCODE)
        enc[1] = enc[1] + "," + vf
        self.stop()
        offset = f"{time.monotonic() - self.t0 + 0.5:.3f}"
        cmd = [FFMPEG, "-hide_banner", "-loglevel", "error", "-nostats"] + inputs + enc + [
            "-output_ts_offset", offset, "-muxdelay", "0", "-f", "mpegts", BUS_OUT]
        self.proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
        self.key, self.info, self.started = "slate", {"mode": "slate", "title": text}, time.monotonic()
        log.info("Placa al aire: %s", text)

    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def stop(self):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(3)
            except subprocess.TimeoutExpired:
                self.proc.kill()
        self.proc, self.key = None, None


def same(a, b):
    """Mismo elemento al aire (para videos: mismo id e inicio con menos de 10 s de diferencia)."""
    if not a or not b or a[0] != b[0]:
        return False
    if a[0] == "file":
        return a[1] == b[1] and abs(a[2] - b[2]) < 10
    return a == b


def live_input_ready():
    try:
        with urllib.request.urlopen(f"{MEDIAMTX_API}/v3/paths/get/{LIVE_PATH}", timeout=3) as r:
            return bool(json.loads(r.read().decode()).get("ready"))
    except Exception:  # noqa: BLE001
        return False


def local_continuity(plan):
    """Si la API no responde, se sigue la misma continuidad sincronizada con la copia local."""
    items = [v for v in plan.get("continuity", []) if v.get("duration_sec")]
    if not items:
        return None
    anchor = datetime.fromisoformat(plan["continuity_anchor"])
    pos = int((now_utc() - anchor).total_seconds()) % sum(v["duration_sec"] for v in items)
    for v in items:
        if pos < v["duration_sec"]:
            return {"state": "recorded", "video": v, "offset_sec": pos, "continuity": True}
        pos -= v["duration_sec"]
    return None


class Engine:
    def __init__(self):
        self.cache, self.feed = Cache(), Feeder()
        self.program = Relay("Señal de programa", program_cmd)
        self.uplink = Relay("Enlace a YouTube", uplink_cmd)
        self.plan, self.plan_at, self.plan_fetched, self.api_ok = {}, 0, 0, False
        self.failed = {}
        self.last_error = ""
        self.since = now_utc().isoformat()
        self.boot = time.monotonic()
        self.stop_flag = False
        self.revoked = False

    def failed_ids(self):
        t = time.monotonic()
        self.failed = {k: v for k, v in self.failed.items() if v > t}
        return list(self.failed)

    def refresh(self, force=False):
        if not force and time.monotonic() - self.plan_at < 15:
            return
        try:
            q = urllib.parse.urlencode({"exclude": ",".join(self.failed_ids())})
            self.plan = api("GET", f"/tv/playout/plan?{q}")
            self.plan_fetched = time.monotonic()
            self.api_ok = True
            self.revoked = False
            if self.last_error.startswith("API:"):
                self.last_error = ""
            self.cache.prefetch(self.plan.get("prefetch", []))
        except urllib.error.HTTPError as e:
            self.api_ok = False
            if e.code == 401:
                # Token anulado: esta instalación fue reemplazada (p. ej. migración a otra computadora)
                if not self.revoked:
                    log.error("Token anulado desde el panel: se detiene la emisión de esta computadora")
                self.revoked = True
            else:
                self.last_error = f"API: HTTP {e.code}"
                log.warning("No se pudo leer la programación: HTTP %s", e.code)
        except Exception as e:  # noqa: BLE001
            self.api_ok = False
            self.last_error = f"API: {e}"
            log.warning("No se pudo leer la programación: %s", e)
        self.plan_at = time.monotonic()

    def output_url(self):
        if OUTPUT_URL:
            return OUTPUT_URL
        o = self.plan.get("output") or {}
        if o.get("rtmp_url") and o.get("stream_key"):
            return o["rtmp_url"].rstrip("/") + "/" + o["stream_key"]
        return ""

    def desired(self):
        now = self.plan.get("now") if self.api_ok else local_continuity(self.plan)
        now = now or {}
        ref = self.plan_fetched if self.api_ok else time.monotonic()
        live_ready = live_input_ready()
        if now.get("state") in ("live", "breaking"):
            sig = now.get("signal") or {}
            info = {"mode": now["state"], "title": sig.get("title") or "En directo", "origin": sig.get("origin", "")}
            if sig.get("source_type") == "playout" and live_ready:
                return ("live", LIVE_INPUT, now["state"], sig.get("title")), info, None
            if sig.get("source_type") == "hls" and sig.get("url"):
                return ("live", sig["url"], now["state"], sig.get("title")), info, None
            alt = local_continuity(self.plan)
            if alt:
                now, ref = alt, time.monotonic()
        if now.get("state") == "recorded" and now.get("video"):
            v = now["video"]
            path = self.cache.ready(v["url"])
            if not path:
                self.cache.prefetch([v])
                return ("slate", "Preparando la programación"), {"mode": "slate"}, None
            started_at = ref - now.get("offset_sec", 0)
            return ("file", v["id"], started_at), {"mode": "recorded", "title": v.get("title"), "video_id": v["id"], "origin": v.get("origin", "")}, (path, started_at)
        nxt = (self.plan.get("now") or {}).get("next") or {}
        return ("slate", f"Próximo: {nxt.get('title')}" if nxt else "Volvemos enseguida"), {"mode": "slate"}, None

    def tick(self):
        self.refresh()
        if self.revoked:
            self.feed.stop()
            self.uplink.check("")
            self.program.check("")
            return
        self.program.check(PROGRAM_URL)
        if self.program.flowing():
            self.uplink.check(self.output_url())
        key, info, extra = self.desired()
        if same(self.feed.key, key):
            key = self.feed.key
        if self.feed.running() and self.feed.key == key:
            return
        if self.feed.key == key and not self.feed.running():
            # El alimentador terminó: fin normal del video o falla
            ran = time.monotonic() - self.feed.started
            err = (self.feed.proc.stderr.read() if self.feed.proc and self.feed.proc.stderr else "") if self.feed.proc else ""
            if key[0] == "file" and (self.feed.proc and self.feed.proc.returncode not in (0, None) or ran < 3):
                self.failed[key[1]] = time.monotonic() + FAIL_TTL
                self.last_error = f"Falla al reproducir {info.get('title')}: {err.strip()[-200:]}"
                log.error(self.last_error)
                self.refresh(force=True)
                key, info, extra = self.desired()
            elif key[0] == "file":
                self.refresh(force=True)
                key, info, extra = self.desired()
                if same(self.feed.key, key):
                    return  # La API aún no avanzó al siguiente elemento
        if key[0] == "file":
            path, started_at = extra
            self.feed.play_file(path, time.monotonic() - started_at, key, info)
        elif key[0] == "live":
            self.feed.play_live(key[1], key, info)
        else:
            self.feed.play_slate(key[1])
            self.feed.key = key
        self.since = now_utc().isoformat()

    def heartbeat(self):
        while not self.stop_flag:
            if self.revoked:
                time.sleep(15)
                continue
            info = self.feed.info or {}
            body = {"mode": info.get("mode", "slate"), "title": info.get("title"), "video_id": info.get("video_id"),
                    "origin": info.get("origin", ""), "since": self.since, "output_ok": self.program.ok() and (self.uplink.ok() or not self.uplink.url),
                    "uplink_ok": self.uplink.ok(), "uplink_configured": bool(self.uplink.url),
                    "output_restarts": self.program.restarts + self.uplink.restarts, "live_input_ready": live_input_ready(),
                    "failed_ids": self.failed_ids(), "uptime_sec": int(time.monotonic() - self.boot),
                    "version": VERSION, "cache_files": self.cache.count(), "api_ok": self.api_ok, "last_error": self.last_error}
            try:
                api("POST", "/tv/playout/heartbeat", body)
            except Exception as e:  # noqa: BLE001
                log.warning("Latido no enviado: %s", e)
            time.sleep(15)

    def run(self):
        signal.signal(signal.SIGTERM, lambda *_: setattr(self, "stop_flag", True))
        self.refresh(force=True)
        threading.Thread(target=self.heartbeat, daemon=True).start()
        log.info("NEXODUM TV playout %s iniciado", VERSION)
        while not self.stop_flag:
            try:
                self.tick()
            except Exception as e:  # noqa: BLE001
                self.last_error = str(e)
                log.exception("Error en el ciclo principal")
            time.sleep(1)
        self.feed.stop()
        self.uplink.stop()
        self.program.stop()


if __name__ == "__main__":
    Engine().run()
