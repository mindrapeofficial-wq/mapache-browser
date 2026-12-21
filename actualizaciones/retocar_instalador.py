"""Pone el icono de Mapache y su nombre al instalador ya compilado.
  python retocar_instalador.py <instalador.exe> <salida.exe>
El instalador de Firefox es un autoextraible 7-Zip comprimido con UPX (con el icono de la caja de Mozilla),
una cabecera con el titulo y el archivo 7z. Como el autoextraible va comprimido, no se puede reescribir con
las herramientas de recursos: los iconos se sustituyen en su sitio, con el mismo tamano. El 7z no se toca.
Licencia MPL 2.0."""
import io, struct, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from PIL import Image
from aplicar import on_canvas  # el mismo logo que lleva el navegador


def sections(d):
    pe = struct.unpack_from("<I", d, 0x3C)[0]
    n, opt = struct.unpack_from("<H", d, pe + 6)[0], struct.unpack_from("<H", d, pe + 20)[0]
    return [struct.unpack_from("<8sIIII", d, pe + 24 + opt + 40 * i) for i in range(n)]


def resources(d):
    """{(tipo, id): (posicion de la entrada de datos, posicion de los datos, tamano)}"""
    secs = sections(d)
    rs = next(s for s in secs if s[0].startswith(b".rsrc"))
    base = rs[4]
    def off(va):
        for _, vs, va0, rsz, ro in secs:
            if rsz and va0 <= va < va0 + max(vs, rsz): return ro + va - va0
    out = {}
    def walk(o, path):
        nn, ni = struct.unpack_from("<HH", d, base + o + 12)
        for i in range(nn + ni):
            name, ent = struct.unpack_from("<II", d, base + o + 16 + 8 * i)
            if ent & 0x80000000: walk(ent & 0x7FFFFFFF, path + [name])
            else:
                va, size = struct.unpack_from("<II", d, base + ent)
                out[(path[0], path[1])] = (base + ent, off(va), size)
    walk(0, [])
    return out


def dib(n, size):
    im = on_canvas(n, n, n).transpose(Image.FLIP_TOP_BOTTOM)
    r, g, b, a = im.split()
    px = Image.merge("RGBA", (b, g, r, a)).tobytes()
    head = struct.pack("<IiiHHIIiiII", 40, n, 2 * n, 1, 32, 0, size - 40, 0, 0, 0, 0)
    return (head + px).ljust(size, b"\0")  # mascara AND a cero: manda el canal alfa


def png(n, limit):
    for colors in (None, 256, 128, 64):
        im = on_canvas(n, n, n)
        if colors: im = im.quantize(colors, method=Image.FASTOCTREE)
        b = io.BytesIO(); im.save(b, "PNG", optimize=True)
        if len(b.getvalue()) <= limit: return b.getvalue()
    raise SystemExit("el icono grande no cabe")


def main(src, out):
    d = bytearray(Path(src).read_bytes())
    a, b = d.find(b";!@Install@!UTF-8!"), d.find(b";!@InstallEnd@!")
    if a < 0 or b < a: raise SystemExit("no parece un instalador de Firefox")
    sfx = d[:a]
    res = resources(bytes(sfx))
    grp_entry, grp_off, grp_size = res[(14, 1)]
    count = struct.unpack_from("<H", sfx, grp_off + 4)[0]
    for i in range(count):
        e = grp_off + 6 + 14 * i
        w, rid = sfx[e] or 256, struct.unpack_from("<H", sfx, e + 12)[0]
        entry, pos, size = res[(3, rid)]
        if sfx[pos:pos + 4] == b"\x89PNG":
            data = png(w, size)
            struct.pack_into("<I", sfx, entry + 4, len(data))  # tamano en el recurso
            struct.pack_into("<I", sfx, e + 8, len(data))      # y en el grupo de iconos
            sfx[pos:pos + size] = data.ljust(size, b"\0")
        else:
            sfx[pos:pos + size] = dib(w, size)
        print(f"icono {w}x{w}: cambiado")
    tag = d[a:b + len(";!@InstallEnd@!")].decode("utf8")
    tag = "\n".join('Title="Mapache"' if l.startswith("Title=") else l for l in tag.split("\n"))
    Path(out).write_bytes(bytes(sfx) + tag.encode("utf8") + bytes(d[b + len(";!@InstallEnd@!"):]))
    print("listo:", out)


if __name__ == "__main__":
    main(*sys.argv[1:3])
