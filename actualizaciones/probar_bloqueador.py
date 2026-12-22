"""Comprueba sin ventanas que el bloqueador viene puesto y bloquea anuncios.
  python probar_bloqueador.py <mapache.exe> <perfil (se crea si no existe)>
Licencia MPL 2.0."""
import http.server, json, os, socket, subprocess, sys, threading, time
from pathlib import Path

exe, prof = str(Path(sys.argv[1]).resolve()), Path(sys.argv[2]).resolve(); prof.mkdir(parents=True, exist_ok=True)
ADS = ["https://static.criteo.net/js/ld/publishertag.js", "https://ads.pubmatic.com/AdServer/js/pwt.js", "https://cdn.taboola.com/libtrc/loader.js", "https://widgets.outbrain.com/outbrain.js"]
OK = ["https://www.wikipedia.org/portal/wikipedia.org/assets/img/Wikipedia-logo-v2.png", "https://www.mozilla.org/robots.txt"]


class H(http.server.BaseHTTPRequestHandler):
    def do_GET(self): self.send_response(200); self.send_header("Content-Type", "text/html"); self.end_headers(); self.wfile.write(b"<!doctype html><title>prueba</title>hola")
    def log_message(self, *a): pass


srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
with socket.socket() as s: s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
(prof / "user.js").write_text(f'user_pref("marionette.port",{port});\n')
p = subprocess.Popen([exe, "-headless", "-marionette", "-no-remote", "-profile", str(prof)], env=dict(os.environ, MOZ_REMOTE_ALLOW_SYSTEM_ACCESS="1"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    end = time.time() + 90
    while True:
        try: s = socket.create_connection(("127.0.0.1", port), 1); break
        except OSError:
            if time.time() > end or p.poll() is not None: raise SystemExit("sin conexion")
            time.sleep(.2)
    s.settimeout(150); f = s.makefile("rb"); n = 0
    def read():
        b = b""
        while (c := f.read(1)) != b":": b += c
        return json.loads(f.read(int(b)))
    read()
    def cmd(name, a={}):
        global n; n += 1; m = json.dumps([0, n, name, a]).encode(); s.sendall(str(len(m)).encode() + b":" + m); r = read()
        if r[2]: raise SystemExit(f"{name}: {json.dumps(r[2])[:400]}")
        return r[3]
    cmd("WebDriver:NewSession", {"capabilities": {"alwaysMatch": {}}}); cmd("WebDriver:SetTimeouts", {"script": 120000}); cmd("Marionette:SetContext", {"value": "chrome"})
    info = cmd("WebDriver:ExecuteAsyncScript", {"args": [], "script": """const d=arguments[0];(async()=>{const {AddonManager}=ChromeUtils.importESModule('resource://gre/modules/AddonManager.sys.mjs');
      const a=await AddonManager.getAddonByID('uBlock0@raymondhill.net'); d(a&&{nombre:a.name,version:a.version,activo:a.isActive,firma:a.signedState,seActualiza:AddonManager.shouldAutoUpdate(a),sePuedeQuitar:!!(a.permissions&AddonManager.PERM_CAN_UNINSTALL),
      privadas:WebExtensionPolicy.getByID(a.id)?.privateBrowsingAllowed})})().catch(e=>d(String(e)))"""})["value"]
    print("bloqueador:", info)
    cmd("Marionette:SetContext", {"value": "content"}); cmd("WebDriver:Navigate", {"url": f"http://127.0.0.1:{srv.server_port}/"})
    end = time.time() + (30 if info else 0)  # la primera vez tarda unos segundos en cargar sus listas
    while True:
        r = cmd("WebDriver:ExecuteAsyncScript", {"args": [ADS + OK], "script": """const d=arguments[1];Promise.all(arguments[0].map(u=>fetch(u,{mode:'no-cors',cache:'no-store'}).then(()=>'pasa',()=>'BLOQUEADO').then(x=>[new URL(u).host,x]))).then(d)"""})["value"]
        if time.time() >= end or all(x == "BLOQUEADO" for _, x in r[:len(ADS)]): break
        time.sleep(1)
    for h, x in r: print(f"  {h}: {x}")
    cmd("Marionette:SetContext", {"value": "chrome"}); cmd("Marionette:Quit", {"flags": ["eForceQuit"]}); p.wait(60)
    got = [x for _, x in r]; good = bool(info) and got == ["BLOQUEADO"] * len(ADS) + ["pasa"] * len(OK)
    print("PRUEBA SUPERADA" if good else "SIN BLOQUEADOR O FALLA"); sys.exit(0 if good else 1)
finally:
    if p.poll() is None: p.kill()
