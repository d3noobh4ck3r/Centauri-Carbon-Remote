#!/usr/bin/env python3
"""
Elegoo Centauri Carbon - Canvas Web Server
Micro-server REST per gestione filament_info + serve GUI.

Uso sulla stampante:
  /kip/bin/python3 /mnt/exUDISK/webgui/canvas_server.py
  /kip/bin/python3 /mnt/exUDISK/webgui/canvas_server.py 9090  # porta custom

Poi apri dal PC: http://192.168.1.123:8080
"""
import json, os, shutil, sys, re, threading
import http.client
from http.server import HTTPServer, SimpleHTTPRequestHandler
from socketserver import ThreadingMixIn

FPATH = os.environ.get("CANVAS_FILAMENT_PATH", "/user-resource/filament_info")
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
DIR = os.path.dirname(os.path.abspath(__file__))

# Upload proxy: the printer's own web server (port 80) has no CORS headers, so the
# browser GUI (served from :8080) sends each upload chunk here and we forward it as-is.
UPLOAD_HOST = os.environ.get("CANVAS_UPLOAD_HOST", "127.0.0.1")
UPLOAD_PORT = int(os.environ.get("CANVAS_UPLOAD_PORT", "80"))
UPLOAD_PATH = "/uploadFile/upload"
MAX_CHUNK = 8 * 1024 * 1024

# Serialises read-modify-write of filament_info now that requests run in parallel.
FILE_LOCK = threading.Lock()


class Server(ThreadingMixIn, HTTPServer):
    """One thread per connection: an idle client (e.g. a browser's pre-opened socket)
    must never block the others, otherwise the app's probe times out -> View Only."""
    daemon_threads = True
    allow_reuse_address = True


class Handler(SimpleHTTPRequestHandler):
    # Drop connections that send nothing for this many seconds.
    timeout = 15

    def __init__(self, *a, **kw):
        super().__init__(*a, directory=DIR, **kw)

    def _cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET,PUT,PATCH,POST,OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _json(self, code, obj):
        data = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self._cors()
        self.send_header("Content-Length", len(data))
        self.end_headers()
        self.wfile.write(data)

    def _body(self):
        return self.rfile.read(int(self.headers.get("Content-Length", 0)))

    # --- CORS preflight ---
    def do_OPTIONS(self):
        self.send_response(204)
        self._cors()
        self.end_headers()

    # --- GET ---
    def do_GET(self):
        p = self.path.split("?")[0]
        if p == "/api/filament":
            try:
                with FILE_LOCK, open(FPATH) as f:
                    data = json.load(f)
                self._json(200, data)
            except Exception as e:
                self._json(500, {"error": str(e)})
        elif p == "/api/stats":
            self._json(200, self._get_stats())
        elif p == "/":
            self.path = "/index.html"
            super().do_GET()
        else:
            super().do_GET()

    @staticmethod
    def _get_stats():
        """RAM/CPU usage of this server process + system totals."""
        stats = {}
        try:
            pid = os.getpid()
            with open("/proc/%d/status" % pid) as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        stats["server_rss_kb"] = int(line.split()[1])
                    elif line.startswith("VmSize:"):
                        stats["server_virt_kb"] = int(line.split()[1])
        except Exception:
            pass
        try:
            with open("/proc/meminfo") as f:
                for line in f:
                    k, v = line.split(":", 1)
                    k = k.strip()
                    if k in ("MemTotal", "MemFree", "MemAvailable", "Buffers", "Cached"):
                        stats[k.lower() + "_kb"] = int(v.split()[0])
        except Exception:
            pass
        try:
            with open("/proc/loadavg") as f:
                parts = f.read().split()
                stats["load_1m"] = parts[0]
                stats["load_5m"] = parts[1]
        except Exception:
            pass
        return stats

    # --- PUT full file ---
    def do_PUT(self):
        if self.path.split("?")[0] == "/api/filament":
            try:
                data = json.loads(self._body())
                if "channels" not in data:
                    self._json(400, {"error": "missing channels"})
                    return
                with FILE_LOCK:
                    if os.path.exists(FPATH):
                        shutil.copy2(FPATH, FPATH + ".bak")
                    with open(FPATH, "w") as f:
                        json.dump(data, f, indent=2)
                self._json(200, {"ok": True})
            except Exception as e:
                self._json(500, {"error": str(e)})
        else:
            self._json(404, {"error": "not found"})

    # --- POST upload chunk (proxied to the printer's web server) ---
    def do_POST(self):
        if self.path.split("?")[0] != "/api/upload":
            self._json(404, {"error": "not found"})
            return
        try:
            n = int(self.headers.get("Content-Length", 0))
            if n <= 0 or n > MAX_CHUNK:
                self._json(400, {"error": "bad chunk size %d" % n})
                return
            body = self.rfile.read(n)
            conn = http.client.HTTPConnection(UPLOAD_HOST, UPLOAD_PORT, timeout=120)
            try:
                conn.request("POST", UPLOAD_PATH, body=body, headers={
                    "Content-Type": self.headers.get("Content-Type", ""),
                    "Content-Length": str(n),
                    "Connection": "close",
                })
                r = conn.getresponse()
                data = r.read()
                status = r.status
            finally:
                conn.close()
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self._cors()
            self.send_header("Content-Length", len(data))
            self.end_headers()
            self.wfile.write(data)
        except Exception as e:
            self._json(502, {"error": "upload proxy: %s" % e})

    # --- PATCH single slot ---
    def do_PATCH(self):
        m = re.match(r"/api/filament/(\d+)$", self.path.split("?")[0])
        if m:
            slot = int(m.group(1))
            try:
                patch = json.loads(self._body())
                # Forza sempre enabled=true e info_reset=false
                patch["enabled"] = True
                patch["info_reset"] = False
                with FILE_LOCK:
                    with open(FPATH) as f:
                        fi = json.load(f)
                    if slot >= len(fi["channels"]):
                        self._json(400, {"error": "slot %d invalid" % slot})
                        return
                    fi["channels"][slot].update(patch)
                    shutil.copy2(FPATH, FPATH + ".bak")
                    with open(FPATH, "w") as f:
                        json.dump(fi, f, indent=2)
                self._json(200, {"ok": True, "channel": fi["channels"][slot]})
            except Exception as e:
                self._json(500, {"error": str(e)})
        else:
            self._json(404, {"error": "not found"})

    def log_message(self, fmt, *args):
        # Log solo errori
        if args and str(args[0]).startswith(("4", "5")):
            sys.stderr.write("[%s] %s\n" % (self.log_date_time_string(), fmt % args))


def fix_filament_flags():
    """Ensure all channels have enabled=True, info_reset=False."""
    try:
        with open(FPATH) as f:
            fi = json.load(f)
        changed = False
        for ch in fi.get("channels", []):
            if not ch.get("enabled", True) or ch.get("info_reset", False):
                ch["enabled"] = True
                ch["info_reset"] = False
                changed = True
        if changed:
            with open(FPATH, "w") as f:
                json.dump(fi, f, indent=2)
            print("  Fixed filament flags (enabled/info_reset)")
    except Exception as e:
        print("  Warning: could not fix filament flags: %s" % e)


if __name__ == "__main__":
    fix_filament_flags()
    # Small thread stacks: the printer has ~100 MB of RAM.
    try:
        threading.stack_size(512 * 1024)
    except Exception:
        pass
    srv = Server(("0.0.0.0", PORT), Handler)
    print("=" * 50)
    print("  Elegoo CC1 - Canvas Web Server")
    print("  http://0.0.0.0:%d" % PORT)
    print("  Filament: %s" % FPATH)
    print("  Serving:  %s" % DIR)
    print("=" * 50)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
