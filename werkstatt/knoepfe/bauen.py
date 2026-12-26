"""Baut die Xbox- und Nintendo-Symbole für SWAP Force (PS3).
Zeichnet alles selbst und schreibt nur die eigenen Teile nach
src-tauri/src/knoepfe/<art>.bin. Vom Spiel steht darin nur, welche Stellen
seiner Dateien stehen bleiben, und deren Prüfsumme.
Braucht: pip install numpy pillow shapely mapbox_earcut
Aufruf: python bauen.py <Ordner mit essentialui.pak und permanent_ps3.pak> [Ordner für Vorschaubilder]"""
import hashlib, io, json, os, struct, sys, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from shapely import affinity, set_precision
from shapely.geometry import LineString, Point, box
from shapely.ops import unary_union
HIER = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HIER, "..", "werkzeuge"))
from archiv_lesen import load
import knopfmodell as km

# Nach der Lage auf dem Controller: Kreuz unten, Kreis rechts, Quadrat links, Dreieck oben.
GRUEN, ROT, BLAU, GELB, WEISS = (96, 200, 64), (232, 64, 56), (56, 136, 240), (248, 196, 40), (236, 240, 244)
ARTEN = {
    "xbox": dict(kreuz=("A", GRUEN), kreis=("B", ROT), quadrat=("X", BLAU), dreieck=("Y", GELB), l1="LB", r1="RB", l2="LT", r2="RT"),
    "nintendo": dict(kreuz=("B", WEISS), kreis=("A", WEISS), quadrat=("Y", WEISS), dreieck=("X", WEISS), l1="L", r1="R", l2="ZL", r2="ZR"),
}

# ---- Buchstaben, 1 hoch, aus Strichen ----
D = 0.23  # Strichstärke
def strich(*p, d=D, ecke=2): return LineString(p).buffer(d / 2, cap_style=2, join_style=ecke, mitre_limit=8)
def bogen(x, u, o, w):
    """Halbrunder Bauch von der Höhe u bis o, rechts bis w"""
    r = (o - u) / 2; voll = box(x, u, w - r, o).union(Point(w - r, u + r).buffer(r, quad_segs=5).intersection(box(w - r, u, w, o)))
    i = r - D; innen = box(x + D, u + D, w - r, o - D).union(Point(w - r, u + r).buffer(i, quad_segs=5).intersection(box(w - r, u, w, o)))
    return voll.difference(innen)
def buchstabe(z):
    h = D / 2; rahmen = lambda f, w: f.intersection(box(0, 0, w, 1))
    if z == "A": return rahmen(unary_union([strich((0.03, -0.2), (0.45, 1.06), (0.87, -0.2)), box(0.2, 0.2, 0.7, 0.4)]).difference(box(-1, -1, 0, 2)), 0.9)
    if z == "B": return unary_union([bogen(0, 0, 0.58, 0.76), bogen(0, 0.42, 1, 0.71)])
    if z == "X": return rahmen(strich((0.05, -0.1), (0.79, 1.1), d=0.25).union(strich((0.79, -0.1), (0.05, 1.1), d=0.25)), 0.84)
    if z == "Y": return rahmen(unary_union([strich((0.03, 1.1), (0.42, 0.45), d=0.25), strich((0.81, 1.1), (0.42, 0.45), d=0.25), box(0.42 - h, 0, 0.42 + h, 0.5)]), 0.84)
    if z == "L": return box(0, 0, D, 1).union(box(0, 0, 0.62, D))
    if z == "T": return box(0, 1 - D, 0.74, 1).union(box(0.37 - h, 0, 0.37 + h, 1))
    if z == "Z": return rahmen(unary_union([box(0, 1 - D, 0.72, 1), box(0, 0, 0.72, D), strich((0.05, 0), (0.67, 1), d=0.25)]), 0.72)
    if z == "R": return unary_union([box(0, 0, D, 1), bogen(0, 0.36, 1, 0.74), strich((0.36, 0.5), (0.66, -0.1), d=0.25).intersection(box(0, 0, 0.8, 0.5))])
    raise ValueError(z)
def wort(t, luecke=0.13):
    teile, x = [], 0
    for z in t:
        f = buchstabe(z); teile.append(affinity.translate(f, x - f.bounds[0], 0)); x += f.bounds[2] - f.bounds[0] + luecke
    f = set_precision(unary_union(teile).simplify(0.006), 0.001); return affinity.translate(f, -f.bounds[2] / 2, -0.5)
def stuecke(f): return list(getattr(f, "geoms", [f]))

# ---- Bilder ----
G = 8  # so viel größer zeichnen, dann verkleinern
def fuellen(groesse, form):
    m = Image.new("L", groesse, 0); d = ImageDraw.Draw(m)
    for p in stuecke(form):
        d.polygon(list(p.exterior.coords), fill=255)
        for i in p.interiors: d.polygon(list(i.coords), fill=0)
    return m
def verlauf(groesse, oben, unten):
    t = np.linspace(0, 1, groesse[1])[:, None, None]; a = np.array(oben) * (1 - t) + np.array(unten) * t
    return Image.fromarray(np.repeat(a, groesse[0], 1).astype(np.uint8), "RGB")
def heller(f, k): return tuple(min(255, round(c + (255 - c) * k)) for c in f)
def dunkler(f, k): return tuple(round(c * k) for c in f)
def taste(w, h, text, farbe, rund, hoehe, hell=False):
    """Eine Taste, w x h groß. rund: Eckradius, hoehe: Höhe der Schrift"""
    W, H = w * G, h * G; g = (W, H); aus = Image.new("RGBA", g)
    def ecke(ab, r): return box(ab + r, ab + r, W - ab - r, H - ab - r).buffer(r) if min(W, H) > 2 * (ab + r) else Point(W / 2, H / 2).buffer(min(W, H) / 2 - ab, quad_segs=48)
    rand, innen = ((90, 96, 108), (214, 222, 230)) if hell else ((84, 84, 88), (34, 34, 38))
    r = rund * G
    aus.paste(verlauf(g, heller(rand, .25), dunkler(rand, .7)), (0, 0), fuellen(g, ecke(G * .5, r)))
    aus.paste(verlauf(g, heller(innen, .5 if hell else .14), dunkler(innen, .86 if hell else .6)), (0, 0), fuellen(g, ecke(G * 2, max(1, r - 1.5 * G))))
    f = wort(text); s = hoehe * G; f = affinity.translate(affinity.scale(f, s, -s, origin=(0, 0)), W / 2, H / 2)
    schatten = fuellen(g, affinity.translate(f, 0, G * .8)).filter(ImageFilter.GaussianBlur(G * .8)).point(lambda v: v * (.35 if hell else .8))
    aus.paste((0, 0, 0), (0, 0), schatten); aus.paste(verlauf(g, heller(farbe, .3), dunkler(farbe, .88)), (0, 0), fuellen(g, f))
    klein = aus.resize((w, h), Image.LANCZOS); a = np.asarray(klein).copy(); a[a[..., 3] == 0] = (20, 20, 24, 0); return Image.fromarray(a, "RGBA")

def schriftbild(art):
    """Die Zeilen 0 bis 82 des Tastenbildes in der Schrift (256 breit)"""
    b = Image.new("RGBA", (256, 83), (20, 20, 24, 0))
    for wo, x in (("kreuz", 5), ("kreis", 48), ("dreieck", 94), ("quadrat", 137)):
        z, farbe = art[wo]; b.paste(taste(37, 37, z, farbe, 99, 20), (x, 1))
    for wo, x, y, h, r in (("l1", 183, 3, 26, 7), ("l2", 5, 44, 37, 8), ("r2", 80, 44, 37, 8), ("r1", 153, 44, 26, 7)):
        b.paste(taste(62, h, art[wo], WEISS, r, 15), (x, y))
    return b
def dxt5(bild):
    p = io.BytesIO(); bild.save(p, "DDS", pixel_format="DXT5"); return p.getvalue()[128:]

# ---- Zusammensetzen ----
def einfarbig(b, farbe):
    """Alle Stufen einer 4x4-Textur (DXT1) in einer Farbe"""
    an = km.abschnitte(b)[-1][0] + 0x80; f = struct.pack("<H", farbe[0] >> 3 << 11 | farbe[1] >> 2 << 5 | farbe[2] >> 3)
    return b[:an] + (f + f + b"\0" * 4) * 3 + b[an + 24 :]
def teile(alt, neu, mindest=24):
    """Beschreibt neu als Folge von [Anfang, Länge] im Original und eigenen Bytes (Hex)"""
    aus, roh, i, versatz = [], bytearray(), 0, 0
    def raus():
        if roh: aus.append(bytes(roh).hex()); roh.clear()
    wo = {}
    for j in range(0, len(alt) - mindest + 1, 4): wo.setdefault(alt[j : j + mindest], j)
    while i < len(neu):
        j = i + versatz if alt[i + versatz : i + versatz + mindest] == neu[i : i + mindest] and i + mindest <= len(neu) and i + versatz >= 0 else wo.get(neu[i : i + mindest], -1)
        if j < 0 or len(set(neu[i : i + mindest])) == 1: roh.append(neu[i]); i += 1; continue
        n = mindest
        while i + n < len(neu) and j + n < len(alt) and alt[j + n] == neu[i + n]: n += 1
        raus(); aus.append([j, n]); i += n; versatz = j + n - i
    raus(); return aus
def zusammen(alt, t): return b"".join(bytes.fromhex(x) if isinstance(x, str) else alt[x[0] : x[0] + x[1]] for x in t)

SCHRIFT = r"fonts\proximanova-body.igz"
MODELL = r"models\ui\buttonprompt\ps3\%s_ps3.igz"
def neue_dateien(art, schrift, ps3):
    neu = {}
    b = schrift[SCHRIFT]; an = 0x3200 + 0x2E400
    if len(b) != an + 256 * 129 * 4: raise ValueError("andere Schrift")
    argb = np.asarray(schriftbild(art))[..., [3, 0, 1, 2]].tobytes(); neu["essentialui.pak", SCHRIFT] = b[:an] + argb + b[an + len(argb) :]
    def dazu(name, inhalt): neu["permanent_ps3.pak", name] = inhalt
    for wo, t in (("kreuz", "blue_x_ps3"), ("kreis", "red_circle"), ("quadrat", "pink_square"), ("dreieck", "green_triangle")):
        n = rf"textures\colormap_{t}_11.igz"; dazu(n, einfarbig(ps3[n], art[wo][1]))
    n = r"textures\colormap_blue_letters_11.igz"; dazu(n, einfarbig(ps3[n], WEISS))
    n = r"textures\juicestandard_turbo_cross_10.igz"; b = ps3[n]; z, farbe = art["kreuz"]
    if len(b) != 2724 + 128 * 128: raise ValueError("anderes Turbobild")
    bild = Image.new("RGBA", (128, 128), (20, 20, 24, 0)); bild.paste(taste(116, 116, z, (52, 58, 70) if farbe == WEISS else dunkler(farbe, .85), 999, 62, hell=True), (6, 6))
    dazu(n, b[:2724] + dxt5(bild.transpose(Image.FLIP_TOP_BOTTOM)))
    for modell, nr, wo in (("x", 0, "kreuz"), ("circle", 0, "kreis"), ("circle_hold", 0, "kreis"), ("triangle", 0, "dreieck"), ("square", 1, "quadrat"), ("l2", 1, "l2"), ("r2", 0, "r2")):
        n = MODELL % modell; text = art[wo] if len(wo) == 2 else art[wo][0]
        dazu(n, km.tauschen(ps3[n], nr, wort(text), rund=len(wo) != 2))
    return neu

def main(ordner, vorschau=None):
    lesen = lambda p: {n.lower(): i for n, i, ok, _ in load(os.path.join(ordner, p)) if ok}
    schrift, ps3 = lesen("essentialui.pak"), lesen("permanent_ps3.pak"); alt = {"essentialui.pak": schrift, "permanent_ps3.pak": ps3}
    for name, art in ARTEN.items():
        dateien = []
        for (archiv, datei), neu in neue_dateien(art, schrift, ps3).items():
            vorher = alt[archiv][datei]; t = teile(vorher, neu)
            if zusammen(vorher, t) != neu: raise ValueError(datei)
            dateien.append(dict(archiv=archiv, datei=datei, vorher=hashlib.sha256(vorher).hexdigest(), nachher=hashlib.sha256(neu).hexdigest(), teile=t))
            print(name, datei, len(vorher), "->", len(neu), "eigene Bytes", sum(len(x) // 2 for x in t if isinstance(x, str)))
            if vorschau:
                z = os.path.join(vorschau, name, *datei.split("\\")); os.makedirs(os.path.dirname(z), exist_ok=True); open(z, "wb").write(neu)
        if vorschau: schriftbild(art).save(os.path.join(vorschau, name, "schrift.png"))
        ziel = os.path.join(HIER, "..", "..", "src-tauri", "src", "knoepfe", name + ".bin")
        with open(ziel, "wb") as f:
            c = zlib.compressobj(9, zlib.DEFLATED, -15); f.write(c.compress(json.dumps(dateien, separators=(",", ":")).encode()) + c.flush())
        print(name, os.path.getsize(ziel), "Byte")

if __name__ == "__main__":
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(*sys.argv[1:3])
