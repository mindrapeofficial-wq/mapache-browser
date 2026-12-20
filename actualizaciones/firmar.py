"""Firma una actualizacion de Mapache y crea el aviso que leen los navegadores instalados.
  python firmar.py <output.mar> <clave.pem> <application.ini> <url del .mar> <carpeta de salida>
La clave privada nunca sale de este PC. Usa openssl. Formato MAR de Mozilla: firma RSA-SHA384 de todo
el archivo salvo el hueco de la propia firma. Licencia MPL 2.0."""
import configparser, hashlib, struct, subprocess, sys
from pathlib import Path
from xml.sax.saxutils import quoteattr

CERT = Path(__file__).resolve().parent / "clave-publica.der"
TARGETS = ("WINNT_x86_64-msvc", "WINNT_x86_64-msvc-x64")


def openssl(*args, data=None):
    r = subprocess.run(["openssl", *args], input=data, capture_output=True)
    if r.returncode: raise SystemExit("openssl: " + r.stderr.decode(errors="replace"))
    return r.stdout


def parse(d):
    if d[:4] != b"MAR1": raise SystemExit("no es un archivo MAR")
    index, size, count = struct.unpack(">IQI", d[4:20])
    if size != len(d): raise SystemExit("el tamano del MAR no cuadra")
    return index, count


def sign(d, key):
    index, count = parse(d)
    if count: raise SystemExit("este MAR ya esta firmado")
    n = len(openssl("rsa", "-in", str(key), "-noout", "-modulus").decode().split("=")[1].strip()) // 2
    grow = 8 + n
    length, = struct.unpack(">I", d[index:index + 4])
    entries, p = bytearray(d[index + 4:]), 0
    if len(entries) != length: raise SystemExit("el indice del MAR no cuadra")
    while p < length:  # el contenido se desplaza lo que ocupa la firma
        struct.pack_into(">I", entries, p, struct.unpack_from(">I", entries, p)[0] + grow)
        p = entries.index(0, p + 12) + 1
    head = b"MAR1" + struct.pack(">IQI", index + grow, len(d) + grow, 1) + struct.pack(">II", 2, n)
    rest = d[20:index + 4] + bytes(entries)
    sig = openssl("dgst", "-sha384", "-sign", str(key), data=head + rest)
    if len(sig) != n: raise SystemExit("firma de tamano inesperado")
    return head + sig + rest


def verify(d, cert=CERT):
    """Comprueba la firma con la misma clave publica que lleva dentro el navegador."""
    _, count = parse(d)
    alg, n = struct.unpack(">II", d[20:28])
    if (count, alg) != (1, 2): return False
    pub = openssl("x509", "-inform", "DER", "-in", str(cert), "-noout", "-pubkey")
    import tempfile
    with tempfile.TemporaryDirectory() as t:
        (Path(t) / "p.pem").write_bytes(pub); (Path(t) / "s.bin").write_bytes(d[28:28 + n])
        r = subprocess.run(["openssl", "dgst", "-sha384", "-verify", t + "/p.pem", "-signature", t + "/s.bin"], input=d[:28] + d[28 + n:], capture_output=True)
    return r.returncode == 0


def update_xml(mar, ini, url):
    c = configparser.ConfigParser(); c.optionxform = str; c.read_string(ini)
    a = c["App"]; q = quoteattr
    return (f'<?xml version="1.0"?>\n<updates>\n  <update type="minor" displayVersion={q(a["Version"])} appVersion={q(a["Version"])} '
            f'platformVersion={q(c["Gecko"]["MaxVersion"])} buildID={q(a["BuildID"])}>\n    <patch type="complete" URL={q(url)} hashFunction="sha512" '
            f'hashValue="{hashlib.sha512(mar).hexdigest()}" size="{len(mar)}"/>\n  </update>\n</updates>\n')


if __name__ == "__main__":
    if len(sys.argv) != 6: raise SystemExit(__doc__)
    src, key, ini, url, out = sys.argv[1:]
    mar = sign(Path(src).read_bytes(), key)
    if not verify(mar): raise SystemExit("la firma no coincide con la clave publica de Mapache")
    out = Path(out); out.mkdir(parents=True, exist_ok=True); (out / "windows.mar").write_bytes(mar)
    xml = update_xml(mar, Path(ini).read_text("utf8"), url)
    for t in TARGETS:
        f = out / "web/updates/browser" / t / "release/update.xml"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(xml, "utf8", newline="\n")
    print(f"firmado: {len(mar)} bytes"); print(xml)
