"""Mete los complementos de complementos/ en un Mapache ya compilado, sin recompilar.
  python anadir_complementos.py <mapache-windows.zip> <mapache-instalador.exe> <carpeta de salida>
Van a distribution/extensions, de donde el navegador los instala al abrirse. El contenido original no se
toca: en el instalador se anade un bloque al 7z. No vale para el .mar: una actualizacion necesita un BuildID
nuevo, que va dentro del programa, y por tanto una compilacion. Necesita py7zr. Licencia MPL 2.0."""
import shutil, sys, tempfile, zipfile
from pathlib import Path
import py7zr

XPIS = sorted((Path(__file__).resolve().parent.parent / "complementos").glob("*.xpi"))
DEST = "distribution/extensions/"


def main(src_zip, src_exe, out):
    if not XPIS: raise SystemExit("no hay complementos")
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    new_zip = out / "mapache-windows.zip"; shutil.copyfile(src_zip, new_zip)
    with zipfile.ZipFile(new_zip, "a", zipfile.ZIP_STORED) as z:
        for x in XPIS:
            if f"mapache/{DEST}{x.name}" in z.namelist(): raise SystemExit("ya lo lleva")
            z.write(x, f"mapache/{DEST}{x.name}")
    d = Path(src_exe).read_bytes()
    i = d.index(b"7z\xbc\xaf\x27\x1c", d.index(b";!@InstallEnd@!"))
    with tempfile.TemporaryDirectory(dir=out) as t:
        app = Path(t) / "app.7z"; app.write_bytes(d[i:])
        # LZMA clasico: es lo que entiende el autoextraible de Mozilla
        with py7zr.SevenZipFile(app, "a", filters=[{"id": py7zr.FILTER_LZMA, "preset": 1}]) as z:
            for x in XPIS: z.write(x, f"core/{DEST}{x.name}")
        (out / "mapache-instalador.exe").write_bytes(d[:i] + app.read_bytes())
    print("incluidos:", ", ".join(x.name for x in XPIS))


if __name__ == "__main__":
    main(*sys.argv[1:4])
