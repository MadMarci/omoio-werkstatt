"""Baut die Mod „Master Debater“, Stufe 1, aus dem eigenen reaper.pak.
Die Texturen entstehen dabei neu und gehören nicht ins Repo.
Aufruf: python bauen.py reaper.pak Zielordner"""
import json, os, re, sys
import numpy as np
from PIL import Image, ImageFilter
hier = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(hier, "..", "..", "..", "werkzeuge"))
import textur
from archiv_lesen import load

def rauschen(z, n, w):  # weiches, nahtloses Rauschen 0..1
    g = z.random((n, n), np.float32); g = np.pad(g, 2, mode="wrap")
    p = round(w / n); return np.clip(np.asarray(Image.fromarray(g).resize((p * (n + 4),) * 2, Image.BICUBIC))[2 * p : 2 * p + w, 2 * p : 2 * p + w], 0, 1)

def risse(z, w, n):  # Abstand zur nächsten Grenze zwischen Zellen
    g = w / n; p = (np.stack(np.meshgrid(range(n), range(n)), -1).reshape(-1, 2) + .5 + .62 * (z.random((n * n, 2)) - .5)) * g; y, x = np.mgrid[0:w, 0:w].astype(np.float32); a = np.full((w, w), 1e9, np.float32); b = a.copy()
    x, y = x + 14 * (rauschen(z, 32, w) - .5), y + 14 * (rauschen(z, 32, w) - .5)
    for px, py in p:
        d = np.hypot(x - px, y - py); b = np.minimum(b, np.maximum(a, d)); a = np.minimum(a, d)
    return b - a

def marmor(bild):
    a = np.asarray(bild.convert("RGB"), np.float32) / 255; w = a.shape[0]; z = np.random.default_rng(7)
    hell = a.mean(2); f = lambda c: np.array(c, np.float32); s = np.ones_like(hell)[..., None]
    glatt = np.asarray(Image.fromarray((hell * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9)), np.float32) / 255
    metall = np.clip((glatt - .30) / .10, 0, 1)[..., None]
    x = np.arange(w)[None, :, None] / w; stiel = (x < .078).astype(np.float32) * s
    r1, r2, r3 = rauschen(z, 8, w), rauschen(z, 32, w), .5 * rauschen(z, 64, w) + .5 * rauschen(z, 512, w); r = .5 * r1 + .3 * r2 + .2 * r3
    schmutz = np.clip((r - .42) / .25, 0, 1)[..., None]
    detail = np.clip(hell / np.maximum(glatt, .05), .5, 1.6)[..., None] ** 2.2
    stein = np.clip((hell[..., None] - .45) * 1.3 + .33, 0, 1) * detail * f([.98, 1.02, .96]) * (.75 + .4 * r3[..., None]) * (1 - .6 * schmutz)
    moos = np.clip((r2 * .7 + r1 * .5 - .72) / .2, 0, 1)[..., None]; stein = stein * (1 - .55 * moos) + f([.10, .17, .09]) * .55 * moos
    stoff = hell[..., None] * f([.55, .92, .88]) * (.75 + .5 * r3[..., None])
    neu = stein * metall + stoff * (1 - metall)
    k = risse(z, w, 9); da = np.clip((rauschen(z, 8, w) - .35) / .15, 0, 1)
    kern, rand = (np.clip(1 - k / 3.0, 0, 1) * da)[..., None], (np.clip(1 - k / 11, 0, 1) ** 2 * da)[..., None]
    neu = neu * (1 - .75 * rand) + f([.02, .30, .28]) * .75 * rand; neu = neu * (1 - kern) + f([.25, 1.0, .85]) * kern
    blau = np.clip((a[..., 2:3] - a[..., 0:1]) * 3, 0, 1); gummi = hell[..., None] * .35 * f([.9, 1, 1.05])
    fleck = np.clip((r2 - .62) / .06, 0, 1)[..., None]; gummi = gummi * (1 - fleck) + f([.15, .9, .75]) * fleck
    neu = neu * (1 - stiel) + (gummi * (1 - blau) + f([.12, .95, .78]) * blau) * stiel
    return Image.fromarray((np.clip(neu, 0, 1) * 255).astype(np.uint8))

def tuerkis(c):  # Blau wird Türkis, Weiß und Grau bleiben
    r, g, b = c[..., 0], c[..., 1], c[..., 2]; t = np.clip((b - r) * 2.5, 0, 1)
    return np.stack([r, g + t * (np.maximum(g, .95 * b) - g), b * (1 - .2 * t)], -1)

def main(pak, ziel):
    d = {n.lower(): i for n, i, ok, _ in load(pak) if ok}
    neu = {"colormap_grimm_c_11": lambda b: textur.schreiben(b, marmor(textur.lesen(b)))}
    for n in ("colormap_grimmeye_c_11", "colormap_fx_bluewisps01_c_11", "juicestandard_reaper_10"): neu[n] = lambda b: textur.endfarben(b, tuerkis)
    for n, regel in neu.items():
        alt = d[f"textures\\{n}.igz"]; b = regel(alt); assert len(b) == len(alt) and b != alt
        p = os.path.join(ziel, "archive", "reaper.pak", "textures", n + ".igz"); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(b)
    with open(os.path.join(hier, "mod.json"), encoding="utf-8") as f: mod = f.read()
    json.loads(mod); open(os.path.join(ziel, "mod.json"), "w", encoding="utf-8", newline="\n").write(mod)

if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    main(*sys.argv[1:3])
