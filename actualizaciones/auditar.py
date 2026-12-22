"""Revisa un Mapache compilado y avisa de cualquier rastro de Zen que vea o use la gente.
  python auditar.py <carpeta de Mapache (la de mapache.exe)>
Mira: textos de la interfaz en todos los idiomas, enlaces y servidores de Zen, y el instalador.
No cuenta lo que nadie ve: nombres internos del codigo (zen.*, ZenSpaces...), comentarios con
numeros de incidencia la pagina de licencias y about:buildconfig, que dicen de que codigo sale.
Sale con error si encuentra algo. Licencia MPL 2.0."""
import re, sys, zipfile
from pathlib import Path

app = Path(sys.argv[1])
WEB_ZEN = re.compile(rb"https?://(?:[a-z0-9-]+\.)*(?:zen-browser\.(?:app|github\.io)|github\.com/zen-browser/[a-z-]+)[^\s\"'`<>)]*", re.I)
CODE_REF = re.compile(rb"github\.com/zen-browser/desktop/(?:issues|pull|commit)/[0-9a-f]+")  # comentarios del codigo
TEXT = re.compile(r"(?<![A-Za-z0-9_\-.])Zen(?![A-Za-z0-9_\-])")
problems = []

for omni in (app / "omni.ja", app / "browser/omni.ja"):
    with zipfile.ZipFile(omni) as z:
        for name in z.namelist():
            # licencias y about:buildconfig: dicen de que codigo exacto sale Mapache, como pide la licencia MPL
            if name.endswith("/") or "license" in name.lower() or name.endswith("buildconfig.html"): continue
            data = z.read(name)
            for m in WEB_ZEN.finditer(data):
                if CODE_REF.search(m.group()): continue
                problems.append(f"{omni.parent.name}/{name}: enlace {m.group().decode(errors='replace')}")
            if name.endswith((".ftl", ".properties", ".dtd")):
                for i, line in enumerate(data.decode("utf8", "replace").splitlines(), 1):
                    if line.lstrip().startswith("#"): continue
                    if TEXT.search(line.split("=", 1)[-1]) and not re.match(r"\s*-?zen-", line.split("=", 1)[-1].strip()):
                        problems.append(f"{name}:{i}: texto «{line.strip()[:100]}»")

if not (app / "distribution/extensions/uBlock0@raymondhill.net.xpi").exists(): problems.append("falta el bloqueador de anuncios (uBlock Origin)")

ini = (app / "application.ini").read_text("utf8", "replace")
for key in ("Name", "RemotingName", "Profile"):
    v = re.search(rf"(?m)^{key}=(.*)$", ini)
    if v and "zen" in v.group(1).lower(): problems.append(f"application.ini: {key}={v.group(1)}")
if re.search(r"(?m)^URL=.*zen", ini): problems.append("application.ini: actualizaciones de Zen")

for p in problems[:200]: print(p)
print(f"\n{len(problems)} problemas" if problems else "Sin rastros de Zen a la vista")
sys.exit(1 if problems else 0)
