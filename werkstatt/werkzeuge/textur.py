"""Liest und schreibt Farbtexturen (.igz) von SWAP Force, DXT1 und DXT5.
Aufbau: Die Tabelle ab 0x10 nennt je Abschnitt Anfang, Größe, Ausrichtung und
Anzahl. Die Bilddaten stehen im letzten Abschnitt, 0x80 Byte hinter dessen
Anfang. Breite, Höhe und Zahl der Verkleinerungen stehen im Abschnitt davor.
Braucht: pip install numpy pillow
Aufruf: python textur.py datei.igz bild.png   (nur ansehen)"""
import io, struct, sys
import numpy as np
from PIL import Image

def aufbau(b):
    """Anfang der Bilddaten, Breite, Höhe, Stufen, Byte je Block (8 = DXT1)"""
    teile = [struct.unpack_from(">4I", b, 0x18 + 16 * i) for i in range(4)]
    an, lang = teile[3][:2]
    if an + lang != len(b): raise ValueError("unbekannter Aufbau")
    for i in range(teile[2][0], an, 4):
        w, h, tiefe, stufen = struct.unpack_from(">4H", b, i)
        if w < 4 or h < 4 or tiefe != 1 or not 1 <= stufen <= 12: continue
        n = sum(((max(4, w >> s) + 3) // 4) * ((max(4, h >> s) + 3) // 4) for s in range(stufen))
        for je in (8, 16):
            if n * je == lang - 0x80: return an + 0x80, w, h, stufen, je
    raise ValueError("Größe der Textur nicht gefunden")

def lesen(b):
    an, w, h, _, je = aufbau(b); n = (w // 4) * (h // 4) * je
    kopf = struct.pack("<4s7I44x2I4s5I5I", b"DDS ", 124, 0x81007, h, w, n, 0, 1, 32, 4, b"DXT1" if je == 8 else b"DXT5", 0, 0, 0, 0, 0, 0x1000, 0, 0, 0, 0)
    return Image.open(io.BytesIO(kopf + b[an : an + n])).convert("RGBA")

def dxt1(bild):
    a = np.asarray(bild.convert("RGB"), np.float32); h, w, _ = a.shape
    k = a.reshape(h // 4, 4, w // 4, 4, 3).swapaxes(1, 2).reshape(-1, 16, 3)
    m = k.mean(1, keepdims=True); d = k - m; v = d[np.arange(len(k)), np.abs(d).sum(2).argmax(1)][:, None]
    for _ in range(6):  # Hauptrichtung der Farben im Block
        v = ((d * v).sum(2, keepdims=True) * d).sum(1, keepdims=True); v /= np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 1e-6)
    t = (d * v).sum(2); enden = [m[:, 0] + v[:, 0] * x[:, None] for x in (t.max(1), t.min(1))]
    def packen(c):
        c = np.clip(c, 0, 255); q = lambda i, s: np.rint(c[:, i] * s / 255).astype(np.uint32)
        return q(0, 31) << 11 | q(1, 63) << 5 | q(2, 31)
    c0, c1 = map(packen, enden); c0, c1 = np.maximum(c0, c1), np.minimum(c0, c1)
    def farbe(c): return np.stack([(c >> 11) * 255 / 31, (c >> 5 & 63) * 255 / 63, (c & 31) * 255 / 31], 1)
    f0, f1 = farbe(c0), farbe(c1); p = np.stack([f0, f1, (2 * f0 + f1) / 3, (f0 + 2 * f1) / 3], 1)
    i = ((k[:, :, None] - p[:, None]) ** 2).sum(3).argmin(2).astype(np.uint32); i[c0 == c1] = 0
    bits = (i << (2 * np.arange(16, dtype=np.uint32))).sum(1, dtype=np.uint32)
    aus = np.empty(len(k), np.dtype([("a", "<u2"), ("b", "<u2"), ("i", "<u4")])); aus["a"], aus["b"], aus["i"] = c0, c1, bits
    return aus.tobytes()

def schreiben(b, bild):
    """Neues Bild in gleicher Größe, nur DXT1"""
    an, w, h, stufen, je = aufbau(b)
    if je != 8 or bild.size != (w, h): raise ValueError("nur DXT1 in gleicher Größe")
    return b[:an] + b"".join(dxt1(bild.convert("RGB").resize((max(4, w >> s), max(4, h >> s)), Image.LANCZOS) if s else bild) for s in range(stufen))

def endfarben(b, regel):
    """Wendet regel(rgb 0..1) auf die Endfarben jedes Blocks an, ohne neu zu packen"""
    an, _, _, _, je = aufbau(b); a = np.frombuffer(b[an:], np.uint8).reshape(-1, je).copy()
    c = a[:, je - 8 : je - 4].copy().view("<u2").astype(np.uint32)
    rgb = np.stack([(c >> 11) / 31, (c >> 5 & 63) / 63, (c & 31) / 31], 2); neu = np.clip(regel(rgb), 0, 1)
    n = (np.rint(neu[..., 0] * 31).astype(np.uint32) << 11 | np.rint(neu[..., 1] * 63).astype(np.uint32) << 5 | np.rint(neu[..., 2] * 31).astype(np.uint32))
    if je == 8:  # Reihenfolge der Endfarben bestimmt die Betriebsart, also erhalten
        vier = c[:, 0] > c[:, 1]; dreh = np.where(vier, n[:, 0] < n[:, 1], n[:, 0] > n[:, 1])
        i = a[:, 4:8].copy().view("<u4")[:, 0]
        x4 = i ^ 0x55555555; lo, hi = i & 0x55555555, i >> 1 & 0x55555555; x3 = (lo ^ (~hi & 0x55555555)) | hi << 1
        i = np.where(dreh, np.where(vier, x4, x3), i); gleich = vier & (n[:, 0] == n[:, 1]); i = np.where(gleich, 0, i)
        n[dreh] = n[dreh][:, ::-1]; a[:, 4:8] = i.astype("<u4")[:, None].copy().view(np.uint8)
    a[:, je - 8 : je - 4] = n.astype("<u2").view(np.uint8)
    return b[:an] + a.tobytes()

if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    b = open(sys.argv[1], "rb").read(); print(aufbau(b)); lesen(b).save(sys.argv[2])
