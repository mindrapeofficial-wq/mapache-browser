"""Aplica Mapache sobre el codigo fuente de Zen Browser.
  python aplicar.py fuente <carpeta de Zen>   antes de «npm run import»
  python aplicar.py motor  <carpeta de Zen>   despues de «npm run import» (toca engine/)
Si Zen cambia algo de lo que tocamos, se para y dice que es. Licencia MPL 2.0."""
import base64, io, json, re, shutil, struct, sys
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent
NAME, VENDOR, BIN = "Mapache", "Phaedra", "mapache"
DARK, ACCENT = "#390348", "#7A12FC"
REPO = "mindrapeofficial-wq/mapache-browser"
WEB = f"https://github.com/{REPO}"
UPDATES = "mapache.fluxplayable.com"  # va dentro del programa: no cambiar una vez repartido


def edit(path, *pairs, count=1):
    raw = path.read_bytes().replace(b"\r\n", b"\n")
    for a, b in pairs:
        a, b = a.encode(), b.encode()
        if raw.count(a) != count:
            raise SystemExit(f"Zen ha cambiado en {path}: se esperaba {count} y sale {raw.count(a)}: {a[:90]!r}")
        raw = raw.replace(a, b)
    path.write_bytes(raw)


def sub(path, pattern, repl, minimum=1):
    raw, n = re.subn(pattern, repl, path.read_text("utf8"))
    if n < minimum:
        raise SystemExit(f"Zen ha cambiado en {path}: no aparece {pattern}")
    path.write_text(raw, "utf8", newline="\n")


# ---------- dibujos ----------
def load_logo():
    logo = Image.open(ROOT / "marca/mapache-logo.png").convert("RGBA")
    logo.putalpha(logo.getchannel("A").point(lambda a: 0 if a < 24 else a))
    logo = logo.crop(logo.getchannel("A").getbbox())
    side = int(max(logo.size) * 1.03)
    sq = Image.new("RGBA", (side, side), (0, 0, 0, 0))
    sq.paste(logo, ((side - logo.width) // 2, (side - logo.height) // 2))
    return sq


LOGO = load_logo()


def on_canvas(w, h, size, bg=(0, 0, 0, 0)):
    im = Image.new("RGBA", (w, h), bg)
    im.alpha_composite(LOGO.resize((size, size), Image.LANCZOS), ((w - size) // 2, (h - size) // 2))
    return im


def png(n, pad=0.0):
    b = io.BytesIO()
    on_canvas(n, n, round(n * (1 - pad))).save(b, "PNG", optimize=True)
    return b.getvalue()


def ico():
    sizes = [16, 20, 24, 32, 40, 48, 64, 128, 256]
    data = [png(n) for n in sizes]
    off, head, body = 6 + 16 * len(sizes), struct.pack("<HHH", 0, 1, len(sizes)), b""
    for n, d in zip(sizes, data):
        head += struct.pack("<BBBBHHII", n % 256, n % 256, 0, 0, 1, 32, len(d), off + len(body))
        body += d
    return head + body


def svg_image(data, n):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {n} {n}" width="{n}" height="{n}"><image width="{n}" height="{n}" '
            f'href="data:image/png;base64,{base64.b64encode(data).decode()}"/></svg>').encode()


def wordmark(fill):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 260 56"><text x="2" y="43" font-family="Segoe UI Variable Display,Segoe UI,sans-serif" '
            f'font-weight="700" font-size="44" fill="{fill}">{NAME}</text></svg>').encode()


def app_icon(name):
    b = io.BytesIO()
    Image.open(ROOT / "marca" / name).convert("RGBA").resize((128, 128), Image.LANCZOS).save(b, "PNG", optimize=True)
    return svg_image(b.getvalue(), 128)


def branding(d):
    for f in d.glob("logo*.png"):
        f.write_bytes(png(Image.open(f).width))
    icon = ico()
    for f in d.glob("*.ico"):
        f.write_bytes(icon)
    for f in [*d.glob("VisualElements_*.png"), *d.glob("PrivateBrowsing_*.png")]:
        f.write_bytes(png(Image.open(f).width, 0.3))
    on_canvas(1024, 1024, 1024).save(d / "firefox.icns")
    for f in ("Assets.car", "MacOSInstaller.svg"):  # solo macOS, llevan la marca de Zen
        (d / f).unlink(missing_ok=True)
    shutil.copy(ROOT / "marca/instalador-lateral.bmp", d / "wizWatermark.bmp")
    for f in ("wizHeader.bmp", "wizHeaderRTL.bmp"):
        shutil.copy(ROOT / "marca/instalador-cabecera.bmp", d / f)
    c = d / "content"
    for f, n in (("about-logo.png", 512), ("about-logo@2x.png", 1024), ("about-logo-private.png", 192), ("about-logo-private@2x.png", 384)):
        (c / f).write_bytes(png(n))
    on_canvas(300, 236, 220).save(c / "about.png")
    for f in ("about-logo.svg", "about-logo-private.svg"):
        (c / f).write_bytes(svg_image(png(512), 512))
    (c / "about-wordmark.svg").write_bytes(wordmark(DARK))
    (c / "firefox-wordmark.svg").write_bytes(wordmark(f"context-fill {DARK}"))
    shutil.copy(ROOT / "diseno/aboutDialog.css", c / "aboutDialog.css")


# ---------- textos ----------
def texts(locales):
    changed = 0
    for f in locales.rglob("*.ftl"):
        lang = f.relative_to(locales).parts[0]
        old = f.read_bytes().decode("utf8").replace("\r\n", "\n")
        new = "\n".join(l if l.startswith("#") else re.sub(r"(?<![A-Za-z0-9_])Zen(?: Browser|ist|is|in|ie|i)?(?![A-Za-z0-9_])", NAME, l) for l in old.split("\n"))
        if f.name == "zen-about.ftl":
            txt = ("Código abierto y gratuito, basado en Mozilla Firefox. <a data-l10n-name=\"github-link\">Ver el código</a>" if lang.startswith("es")
                   else "Free and open source, based on Mozilla Firefox. <a data-l10n-name=\"github-link\">View the source</a>")
            txt = "zen-about-community = " + txt
            new, n = re.subn(r"(?m)^zen-about-community\s*=.*(?:\n[ \t]+.*)*", lambda m: txt, new)
            if n != 1: raise SystemExit(f"Zen ha cambiado: falta zen-about-community en {f}")
        if f.name == "zen-welcome.ftl":
            new, n = re.subn(r"(?m)^zen-welcome-title-line2 = .*$", "zen-welcome-title-line2 = { -brand-short-name }", new)
            if n != 1: raise SystemExit(f"Zen ha cambiado: falta zen-welcome-title-line2 en {f}")
            hi = {"es": "Hola, soy", "en": "Hi, I’m"}.get(lang[:2])
            if hi: new = re.sub(r"(?m)^zen-welcome-title-line1 = .*$", lambda m: f"zen-welcome-title-line1 = {hi}", new)
        if new != old:
            f.write_bytes(new.encode("utf8"))
            changed += 1
    print(f"textos: {changed} archivos")


# Degradado con el que nacen los espacios nuevos (las ventanas privadas siguen oscuras)
THEME = """nsZenThemePicker.getTheme(this.isPrivateWindow ? [] : [
        { c: [66, 8, 128], isCustom: false, algorithm: "floating", isPrimary: true, lightness: 50, position: { x: 171, y: 160 }, type: "explicit-lightness" },
        { c: [122, 18, 252], isCustom: false, algorithm: "floating", isPrimary: false, lightness: 99, position: { x: 171, y: 158 }, type: "explicit-lightness" },
      ], 0.9)"""


def fuente(zen):
    # nombres y datos de compilacion
    cfg = json.loads((zen / "surfer.json").read_text("utf8"))
    cfg.update(name=NAME, vendor=VENDOR, appId=BIN, binaryName=BIN, updateHostname=UPDATES)
    rel = cfg["brands"]["release"]
    rel.update(backgroundColor=DARK, brandShorterName=NAME, brandShortName=NAME, brandFullName=NAME)
    rel["release"]["github"]["repo"] = REPO
    del cfg["brands"]["twilight"]
    (zen / "surfer.json").write_text(json.dumps(cfg, indent=2), "utf8")
    shutil.rmtree(zen / "configs/branding/twilight")
    branding(zen / "configs/branding/release")
    edit(zen / "configs/common/mozconfig", ("--with-app-basename=Zen\n", f"--with-app-basename={NAME}\n"), ("MOZ_APP_BASENAME=Zen\n", f"MOZ_APP_BASENAME={NAME}\n"),
         ("--with-distribution-id=app.zen-browser", "--with-distribution-id=es.phaedra.mapache"))
    edit(zen / "src/toolkit/moz-configure.patch", ('+    default="Zen Team",', f'+    default="{VENDOR}",'), ('+    default="zen",', f'+    default="{BIN}",'),
         ('+    default="app.zen-browser",', '+    default="es.phaedra.mapache",'), ('+        return "zen"', f'+        return "{BIN}"'))
    edit(zen / "src/browser/installer/windows/nsis/uninstaller-nsi.patch", ("https://links.zen-browser.app/uninstall-feedback?osversion=", f"{WEB}?osversion="))
    # actualizaciones: solo se aceptan las firmadas con nuestra clave. Sin el servicio de mantenimiento,
    # que es comun con Firefox y exige ejecutables firmados
    shutil.copy(ROOT / "actualizaciones/clave-publica.der", zen / "build/signing/public_key.der")
    with open(zen / "configs/common/mozconfig", "a", encoding="utf8", newline="\n") as f:
        f.write("\nac_add_options --disable-maintenance-service\nac_add_options --disable-default-browser-agent\n")
    edit(zen / "src/build/moz-build.patch", ('"updates.zen-browser.app"', f'"{UPDATES}"'))  # Zen fija aqui su servidor
    # ajustes por defecto
    edit(zen / "prefs/zen/theme.yaml", ('- name: zen.theme.accent-color\n  value: "AccentColor"', f'- name: zen.theme.accent-color\n  value: "{ACCENT}"'))
    edit(zen / "prefs/zen/view.yaml", ("- name: zen.view.window.scheme\n  value: 2", "- name: zen.view.window.scheme\n  value: 0"))
    edit(zen / "prefs/zen/updates.yaml", ("- name: zen.updates.show-update-notification\n  value: true", "- name: zen.updates.show-update-notification\n  value: false"))
    # diseno
    src = zen / "src/zen"
    css = '<link rel="stylesheet" type="text/css" href="chrome://browser/content/zen-styles/zen-download-box-animation.css" />\n'
    js = '<script type="text/javascript" src="chrome://browser/content/ZenPreloadedScripts.js"></script>\n'
    edit(zen / "src/browser/base/content/zen-assets.inc.xhtml", (css, css + '<link rel="stylesheet" type="text/css" href="chrome://browser/content/mapache/mapache.css" />\n'),
         (js, js + '<script type="text/javascript" src="chrome://browser/content/mapache/inicio.js"></script>\n'))
    (src / "mapache").mkdir(exist_ok=True)
    for f in ("mapache.css", "inicio.js"):
        shutil.copy(ROOT / "diseno" / f, src / "mapache" / f)
    for n in ("flux", "tuttifrutti"):
        (src / f"images/favicons/{n}.svg").write_bytes(app_icon(f"{n}.png"))
    line = "        content/browser/zen-images/favicons/trello.svg                          (../../zen/images/favicons/trello.svg)"
    edit(src / "images/jar.inc.mn", (line, line + "".join(f"\n        content/browser/zen-images/favicons/{n}.svg  (../../zen/images/favicons/{n}.svg)" for n in ("flux", "tuttifrutti"))))
    edit(src / "welcome/jar.inc.mn", ("        content/browser/zen-videos/welcome-background.mp4                       (../../zen/welcome/welcome-background.mp4)",
         "        content/browser/mapache/mapache.css  (../../zen/mapache/mapache.css)\n        content/browser/mapache/inicio.js  (../../zen/mapache/inicio.js)"))
    (src / "welcome/welcome-background.mp4").unlink()
    edit(src / "spaces/ZenSpaceManager.mjs", ("nsZenThemePicker.getTheme([])", THEME), ('[this.#createWorkspaceData("Space", undefined)]',
         '[this.#createWorkspaceData(Services.locale.appLocaleAsBCP47.startsWith("es") ? "Inicio" : "Home", undefined)]'))
    w = src / "welcome/ZenWelcome.mjs"
    sub(w, r'<html:video id="zen-welcome-video"[\s\S]*?</html:video>', '<html:div id="zen-welcome-video" class="mapache-aurora"></html:div>')
    edit(w, ("    video.play().catch(() => {});\n", ""), ("        video.pause();\n", ""),
         ('<html:h1 id="zen-welcome-title">', '<html:img id="mapache-bienvenida-logo" alt="" src="chrome://branding/content/about-logo.svg" />\n          <html:h1 id="zen-welcome-title">'),
         ('"#zen-welcome-title .zen-welcome-char, #zen-welcome-start-button"', '"#mapache-bienvenida-logo, #zen-welcome-title .zen-welcome-char, #zen-welcome-start-button"'),
         ("const kEssentialApps = [\n", 'const kEssentialApps = [\n    { url: "https://fluxplayable.com/app", icon: "flux", color: "#7a12fc" },\n    { url: "https://tuttifrutti.app/", icon: "tuttifrutti", color: "#ce75fb" },\n'),
         ("essentials: new Set(),", 'essentials: new Set(["https://fluxplayable.com/app", "https://tuttifrutti.app/"]),'),
         ("gZenFolders.createFolder(tabsToGroup", "tabsToGroup.length && gZenFolders.createFolder(tabsToGroup"), ('label: "zen basics"', f'label: "{NAME}"'))
    with open(src / "about/zen-about.css", "ab") as f:
        f.write(b"\n" + (ROOT / "diseno/zen-about.css").read_bytes())
    sin_zen(zen)
    texts(zen / "locales")
    print("fuente: listo")


def sin_zen(zen):
    """Ningun enlace ni servicio de Zen: donaciones, tienda de mods, compartir, documentacion, Acerca de."""
    src, nada = zen / "src/zen", f"https://{UPDATES}"
    edit(src / "about/zen-about.inc.xhtml", ('href="https://github.com/zen-browser/desktop"/>', f'href="{WEB}"/>'),
         ('          <html:a id="zen-about-donate" href="https://www.zen-browser.app/donate" data-l10n-id="zen-about-donate"/>\n', ""),
         ('href="https://github.com/zen-browser/desktop/issues"', f'href="{WEB}/issues"'),
         ('          <html:a href="https://www.zen-browser.app/privacy-policy/" data-l10n-id="zen-about-privacy"/>\n', ""))
    edit(src / "common/modules/ZenUpdates.mjs", ('      {\n        url: "https://www.zen-browser.app/donate",\n        l10nId: "zen-sidebar-notification-donate",\n'
         '        icon: "chrome://browser/skin/zen-icons/heart-circle-fill.svg",\n      },\n', ""))
    edit(src / "library/ZenLibrary.mjs", ('      {\n        image: "chrome://browser/skin/zen-icons/heart-circle-fill.svg",\n        l10nId: "library-footer-donate-button",\n'
         '        command: () => {\n          window.openTrustedLinkIn("https://www.zen-browser.app/donate", "tab");\n          ZenLibrary.animateProgress(0);\n        },\n      },\n', ""))
    edit(src / "settings/sidebar.inc.xhtml", ('        <html:button class="zen-settings-category" data-action="open-donate">\n          <html:img src="chrome://browser/skin/zen-icons/heart.svg" alt=""/>\n'
         '          <html:span data-l10n-id="zen-settings-window-link-donate"/>\n        </html:button>\n', ""))
    edit(src / "settings/ZenSettingsWindow.mjs", ('"https://www.zen-browser.app/donate"', f'"{WEB}"'))
    sub(zen / "src/browser/components/preferences/zenMarketplace.inc.xhtml", r'\s*<html:a id="zenThemeMarketplaceLink"[^>]*/>', "")
    edit(zen / "src/docshell/base/nsAboutRedirector-cpp.patch", ('"https://zen-browser.app/about/"', f'"{WEB}"'))
    edit(src / "common/sys/ZenUIMigration.sys.mjs", ('"https://docs.zen-browser.app/user-manual/window-sync"', f'"{WEB}"'))
    edit(src / "integrations/ZenIntegrationsUI.sys.mjs", ('"https://links.zen-browser.app/integration-feedback"', f'"{WEB}/issues"'))
    edit(src / "library/sections/ZenLibrarySpaceRoutingSection.mjs", ('? "zen-browser\\\\.app"', '? "fluxplayable\\\\.com"'), (': "zen-browser.app"', ': "fluxplayable.com"'))
    edit(src / "mods/ZenMods.mjs", ("https://zen-browser.github.io/theme-store/themes/", f"{nada}/mods/"))
    edit(zen / "prefs/zen/mods.yaml", ('value: "https://zen-browser.app/*"', f'value: "{nada}/mods/*"'))  # la web de Zen no instala mods
    edit(zen / "prefs/zen/share.yaml", ('value: "https://share.zen-browser.app"', f'value: "{nada}/share"'))  # nada se sube a Zen


def motor(zen):
    e = zen / "engine"
    b = e / "browser/branding/release"
    note = f"{NAME} is based on Mozilla Firefox (MPL 2.0 license). It is not affiliated with or endorsed by Mozilla."
    edit(e / "browser/installer/windows/app.tag", ('Title="Mozilla Firefox"', f'Title="{NAME}"'))
    sub(b / "locales/en-US/brand.ftl", r"(?m)^trademarkInfo = .*$", f"trademarkInfo = {note}")
    sub(b / "pref/firefox-branding.js", r'"https://(?:www\.)?zen-browser\.app/[^"]*"', '""', 5)
    sub(b / "branding.nsi", r'"https://(?:zen-browser\.app|github\.com/zen-browser/desktop)[^"]*"', f'"{WEB}"', 4)
    sub(b / "firefox.VisualElementsManifest.xml", r"BackgroundColor='[^']*'", f"BackgroundColor='{DARK}'")
    for ftl in ("brand.ftl", "brand.properties"):
        t = (b / "locales/en-US" / ftl).read_text("utf8")
        if NAME not in t or re.search(r"(?m)=\s*Zen", t): raise SystemExit(f"marca incorrecta en {ftl}")
    print("motor: listo")


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("fuente", "motor"):
        raise SystemExit(__doc__)
    {"fuente": fuente, "motor": motor}[sys.argv[1]](Path(sys.argv[2]).resolve())
