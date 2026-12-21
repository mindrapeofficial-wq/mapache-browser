"""Dibuja las imagenes del instalador de Windows (necesita las fuentes Segoe UI de Windows).
  python marca/dibujar_instalador.py   -> marca/instalador-lateral.bmp y marca/instalador-cabecera.bmp
Licencia MPL 2.0."""
import math, random, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from aplicar import LOGO, NAME

M = Path(__file__).resolve().parent
F = Path("C:/Windows/Fonts")
S = 3  # se dibuja a triple tamano y se reduce, para que quede suave


def font(name, size): return ImageFont.truetype(str(F / name), size * S)


def aurora(w, h, seed=7):
    im = Image.new("RGB", (w, h), (24, 4, 44))
    top, bottom = (58, 6, 92), (14, 2, 30)
    px = im.load()
    for y in range(h):
        t = y / (h - 1)
        c = tuple(round(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        for x in range(w): px[x, y] = c
    glow = Image.new("RGB", (w, h), (0, 0, 0))
    g = ImageDraw.Draw(glow)
    for cx, cy, r, col in ((0.15, 0.18, 0.55, (122, 18, 252)), (0.95, 0.42, 0.5, (206, 117, 251)), (0.35, 0.95, 0.6, (90, 20, 200))):
        g.ellipse([(cx - r) * w, cy * h - r * w, (cx + r) * w, cy * h + r * w], fill=col)
    glow = glow.filter(ImageFilter.GaussianBlur(w * 0.22))
    im = Image.blend(im, Image.eval(glow, lambda v: v), 0.55)
    st = ImageDraw.Draw(im)
    rnd = random.Random(seed)
    for _ in range(int(w * h / 2600)):  # estrellas
        x, y, s = rnd.random() * w, rnd.random() * h * 0.55, rnd.choice((1, 1, 1, 2)) * S * 0.6
        b = rnd.randint(150, 255)
        st.ellipse([x - s, y - s, x + s, y + s], fill=(b, b, min(255, b + 20)))
    return im


def lateral():
    w, h = 164 * S, 314 * S
    im = aurora(w, h).convert("RGBA")
    d = ImageDraw.Draw(im)
    # halo detras del mapache
    halo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(halo).ellipse([w * 0.12, h * 0.17, w * 0.88, h * 0.17 + w * 0.76], fill=(170, 90, 255, 120))
    im.alpha_composite(halo.filter(ImageFilter.GaussianBlur(14 * S)))
    size = int(w * 0.64)
    im.alpha_composite(LOGO.resize((size, size), Image.LANCZOS), ((w - size) // 2, int(h * 0.20)))
    f = font("segoeuib.ttf", 25)
    tw = d.textlength(NAME, font=f)
    d.text(((w - tw) / 2, h * 0.585), NAME, font=f, fill=(255, 255, 255))
    f2 = font("seguisb.ttf", 11)
    line = "Navega a tu manera"
    tw = d.textlength(line, font=f2)
    d.text(((w - tw) / 2, h * 0.69), line, font=f2, fill=(226, 204, 255))
    # linea de luz inferior
    y = int(h * 0.9)
    for x in range(w):
        a = int(200 * math.sin(math.pi * x / w) ** 2)
        d.line([(x, y), (x, y + S)], fill=(206, 117, 251, a))
    return im.convert("RGB").resize((164, 314), Image.LANCZOS)


def cabecera():
    w, h = 150 * S, 57 * S
    im = Image.new("RGBA", (w, h), (255, 255, 255, 255))
    d = ImageDraw.Draw(im)
    size = int(h * 0.78)
    x0 = w - size - 6 * S
    blob = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ImageDraw.Draw(blob).ellipse([x0 - 4 * S, (h - size) / 2 - 4 * S, x0 + size + 4 * S, (h + size) / 2 + 4 * S], fill=(122, 18, 252, 60))
    im.alpha_composite(blob.filter(ImageFilter.GaussianBlur(6 * S)))
    im.alpha_composite(LOGO.resize((size, size), Image.LANCZOS), (x0, (h - size) // 2))
    return im.convert("RGB").resize((150, 57), Image.LANCZOS)


if __name__ == "__main__":
    lateral().save(M / "instalador-lateral.bmp")
    cabecera().save(M / "instalador-cabecera.bmp")
    print("dibujado")
