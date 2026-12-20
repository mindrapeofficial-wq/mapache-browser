"""Prueba real de actualizacion, sin ventanas: una copia «vieja» se actualiza desde un servidor local.
  python probar_actualizacion.py <carpeta de Mapache> <windows.mar> <update.xml> <carpeta temporal> [rechazo]
Con «rechazo» el MAR debe estar mal firmado y la prueba pasa solo si Mapache NO lo instala. Licencia MPL 2.0."""
import functools, hashlib, http.server, json, os, re, shutil, socket, subprocess, sys, threading, time
from pathlib import Path

app, mar, xml, tmp = map(Path, sys.argv[1:5]); reject = "rechazo" in sys.argv[5:]
web, old, prof = tmp / "web", tmp / "vieja", tmp / "perfil"
for d in (web, old, prof): shutil.rmtree(d, ignore_errors=True)
web.mkdir(parents=True); prof.mkdir(); shutil.copytree(app, old); shutil.copy(mar, web / "windows.mar")
srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(web)))
srv.RequestHandlerClass = type("H", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None, "__init__": lambda s, *a, **k: http.server.SimpleHTTPRequestHandler.__init__(s, *a, directory=str(web), **k)})
base = f"http://127.0.0.1:{srv.server_port}"; threading.Thread(target=srv.serve_forever, daemon=True).start()
raw = mar.read_bytes(); t = xml.read_text("utf8")
t = re.sub(r'URL="[^"]*"', f'URL="{base}/windows.mar"', t); t = re.sub(r'buildID="\d+"', 'buildID="20990101000000"', t)  # mas nueva que la instalada
t = re.sub(r'hashValue="[^"]*"', f'hashValue="{hashlib.sha512(raw).hexdigest()}"', t); t = re.sub(r' size="\d+"', f' size="{len(raw)}"', t)
(web / "update.xml").write_text(t, "utf8")
# la copia vieja: un archivo cambiado que la actualizacion tiene que reponer
mark = old / "browser/confused_fox.pdf"; good = mark.read_bytes(); mark.unlink()  # la actualizacion tiene que devolverlo
pol = old / "distribution/policies.json"; pol.parent.mkdir(exist_ok=True)
pol.write_text(json.dumps({"policies": {"AppUpdateURL": base + "/update.xml"}}))  # solo en esta copia de prueba
with socket.socket() as s: s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]
(prof / "user.js").write_text(f'user_pref("marionette.port",{port});user_pref("remote.prefs.recommended",false);user_pref("app.update.disabledForTesting",false);'
    'user_pref("app.update.log",true);user_pref("app.update.staging.enabled",true);user_pref("browser.shell.checkDefaultBrowser",false);\n')


def start():
    env = dict(os.environ, MOZ_REMOTE_ALLOW_SYSTEM_ACCESS="1")
    proc = subprocess.Popen([str(old / "mapache.exe"), "-headless", "-marionette", "-no-remote", "-profile", str(prof)], env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    end = time.time() + 120
    while time.time() < end:
        try: s = socket.create_connection(("127.0.0.1", port), 1); break
        except OSError: time.sleep(.1)
    else: raise SystemExit("sin conexion con Mapache")
    s.settimeout(400); f = s.makefile("rb"); n = [0]
    def read():
        b = b""
        while (c := f.read(1)) != b":":
            if not c: raise EOFError
            b += c
        return json.loads(f.read(int(b)))
    read()
    def cmd(name, a={}):
        n[0] += 1; m = json.dumps([0, n[0], name, a]).encode(); s.sendall(str(len(m)).encode() + b":" + m); r = read()
        if r[2]: raise SystemExit(f"{name}: {json.dumps(r[2])[:600]}")
        return r[3]
    cmd("WebDriver:NewSession", {"capabilities": {"alwaysMatch": {}}}); cmd("Marionette:SetContext", {"value": "chrome"}); cmd("WebDriver:SetTimeouts", {"script": 360000})
    return proc, cmd


proc = None
try:
    proc, cmd = start()
    r = cmd("WebDriver:ExecuteAsyncScript", {"args": [], "script": """const done=arguments[arguments.length-1];
      const {AppUpdater}=ChromeUtils.importESModule('resource://gre/modules/AppUpdater.sys.mjs'); const u=new AppUpdater(), seen=[];
      const name=s=>Object.keys(AppUpdater.STATUS).find(k=>AppUpdater.STATUS[k]===s);
      const end=new Set(['READY_FOR_RESTART','NO_UPDATES_FOUND','DOWNLOAD_FAILED','CHECKING_FAILED','UPDATE_DISABLED_BY_POLICY','NO_UPDATER','OTHER_INSTANCE_HANDLING_UPDATES','MANUAL_UPDATE','UNSUPPORTED_SYSTEM','INTERNAL_ERROR','NEVER_CHECKED']);
      const f=s=>{const k=name(s); if(seen.at(-1)!==k)seen.push(k); if(k==='DOWNLOAD_AND_INSTALL')u.allowUpdateDownload(); if(end.has(k)&&k!=='NEVER_CHECKED')done({seen,build:Services.appinfo.appBuildID,url:Services.appinfo.updateURL})};
      u.addListener(f); u.check();"""})["value"]
    print("busqueda:", r["seen"]); print("direccion dentro del programa:", r["url"])
    cmd("Marionette:Quit", {"flags": ["eForceQuit"]}); proc.wait(60)
    proc, cmd = start()  # al volver a abrir se coloca la version nueva
    info = cmd("WebDriver:ExecuteScript", {"args": [], "script": """const m=Cc['@mozilla.org/updates/update-manager;1'].getService(Ci.nsIUpdateManager);
      return (async()=>{let h=[];try{h=await m.getHistory()}catch(e){h=[String(e)]}return h.slice(0,2).map(x=>x.state?[x.state,x.errorCode,x.statusText]:x)})()"""})["value"]
    print("historial:", info); cmd("Marionette:Quit", {"flags": ["eForceQuit"]}); proc.wait(60)
    updated = mark.exists() and mark.read_bytes() == good
    print("archivo repuesto por la actualizacion:", updated)
    ok = updated != reject
    print("PRUEBA", "SUPERADA" if ok else "FALLIDA", "(se esperaba rechazo)" if reject else ""); sys.exit(0 if ok else 1)
finally:
    if proc and proc.poll() is None: proc.kill()
    srv.shutdown()
