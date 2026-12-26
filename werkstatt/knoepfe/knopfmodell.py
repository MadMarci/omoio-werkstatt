"""Tauscht das Zeichen auf einem Knopfmodell (.igz, PS3) gegen eigene Buchstaben.
Ein Modell besteht aus Teilen im Format der PS3-Bibliothek „Edge“. Knopf und Rand
bleiben, nur das Netz des Zeichens wird neu gebaut und hinten angehängt."""
import struct
import mapbox_earcut, numpy as np
from shapely import affinity
from shapely.geometry.polygon import orient

def abschnitte(b):
    aus, o = [], 0x18
    while True:
        a = struct.unpack_from(">4I", b, o)
        if not a[1]: return aus
        aus.append(a); o += 16
def nr(v): return (v >> 27) + 1
def stelle(S, v): return S[nr(v)][0] + (v & 0x7FFFFFF)

def bits(d, n, w):
    v = int.from_bytes(d, "big"); t = len(d) * 8; return [v >> (t - w * (i + 1)) & ((1 << w) - 1) for i in range(n)]
def bytes_aus(werte, w):
    v = 0
    for x in werte: v = v << w | x
    n = len(werte) * w; l = (n + 7) // 8; return (v << (l * 8 - n)).to_bytes(l, "big")

def entpacken(d, zahl):
    """Gepackte Dreiecksliste lesen"""
    nn, base, b1, w = struct.unpack_from(">HhHB", d, 0); p = 8
    eins = bits(d[p : p + b1], b1 * 8, 1); p += b1; l = (zahl // 3 * 2 + 7) // 8
    wie = bits(d[p : p + l], zahl // 3, 2); p += l; v = [x - base for x in bits(d[p : p + (nn * w + 7) // 8], nn, w)]
    for i in range(8, nn): v[i] = v[i] + v[i - 8] & 0xFFFF
    folge, k, s = [], 0, 0
    for e in eins:
        if e:
            if k == nn: break
            folge.append(v[k]); k += 1
        else: folge.append(s); s += 1
    aus, q, t = [], 0, None
    for c in wie:
        if c == 3: t = folge[q : q + 3]; q += 3
        else: n = folge[q]; q += 1; t = {0: [t[0], t[2], n], 1: [t[2], t[1], n], 2: [t[1], t[0], n]}[c]
        aus.append(t)
    return np.array(aus)

def packen(T):
    """Dasselbe schreiben: jedes Dreieck einzeln, schon benutzte Punkte im zweiten Strom"""
    eins, v, s = [], [], 0
    for i in np.asarray(T).ravel().tolist():
        if i == s: eins.append(0); s += 1
        else: eins.append(1); v.append(i)
    d = [x - (v[i - 8] if i >= 8 else 0) for i, x in enumerate(v)]; base = max(0, -min(d, default=0)); d = [x + base for x in d]
    w = max(d, default=0).bit_length()
    aus = struct.pack(">HhHBB", len(v), base, (len(eins) + 7) // 8, w, 0) + bytes_aus(eins, 1) + bytes_aus([3] * len(T), 2) + bytes_aus(d, w)
    if entpacken(aus, len(T) * 3).tolist() != np.asarray(T).tolist(): raise ValueError("Dreiecke falsch gepackt")
    return aus

class Teil:
    def __init__(s, b, S, o):
        W = struct.unpack_from(">24I", b, o); s.o, s.W = o, W; c = stelle(S, W[3]); s.kopf = c
        s.punkte, s.zahl = struct.unpack_from(">2H", b, c + 8)
        i = stelle(S, W[5]); s.T = entpacken(b[i : i + (W[6] >> 16)], s.zahl)
        s.P = np.frombuffer(b, ">f4", s.punkte * 3, stelle(S, W[8])).reshape(-1, 3).astype(float)
        s.farben = np.frombuffer(b, np.uint8, s.punkte * 16, stelle(S, W[15])).reshape(-1, 16)[:, 12:]
def lesen(b):
    S = abschnitte(b); aus = []
    for o in range(S[1][0], S[1][0] + S[1][1] - 96, 4):
        w = struct.unpack_from(">4I", b, o)
        if 0 < w[0] < 32 and w[1] == 1 and w[2] == 0x90000010: aus.append(Teil(b, S, o))
    return S, aus

def richtung(n):
    """Normale in 11, 11 und 10 Bit"""
    x, y, z = (round(float(np.clip(c, -1, 1)) * m) for c, m in zip(n, (1023, 1023, 511))); return (z & 0x3FF) << 22 | (y & 0x7FF) << 11 | x & 0x7FF

def netz(form, knopf, P, T):
    """Setzt die Buchstaben dorthin, wo das alte Zeichen (P, T) war. knopf: Punkte
    des ganzen runden Knopfes, auf dem ein einzelner Buchstabe mittig sitzt"""
    rund = knopf is not None
    k = np.cross(P[T[:, 1]] - P[T[:, 0]], P[T[:, 2]] - P[T[:, 0]]); k /= np.maximum(np.linalg.norm(k, axis=1, keepdims=True), 1e-9)
    vorn = P[np.unique(T[k[:, 2] > 0.8])]
    # Die Tasten L2 und R2 sind gewölbt, die Vorderseite folgt der alten Schrift.
    m = vorn[:, :2].mean(0); A = lambda q: np.c_[np.ones(len(q)), q - m, (q[:, 0] - m[0]) ** 2][:, : 1 if rund else 4]
    s = np.linalg.lstsq(A(vorn[:, :2]), vorn[:, 2], rcond=None)[0]; ebene = lambda q: A(q) @ s
    q = knopf if rund else P; lo, hi = q[:, :2].min(0), q[:, :2].max(0); mitte = (lo + hi) / 2; hoch = hi[1] - lo[1]
    if rund: hoch *= 0.56; tief = np.ptp(P[:, 2])
    else: hoch *= 0.98; tief = 2.4
    x0, y0, x1, y1 = form.bounds; form = affinity.translate(affinity.scale(form, hoch, hoch, origin=((x0 + x1) / 2, (y0 + y1) / 2)), *(mitte - np.array([(x0 + x1) / 2, (y0 + y1) / 2])))
    schraege = hoch * 0.022; V, N, F, D = [], [], [], []; unten, oben = form.bounds[1], form.bounds[3]
    def punkt(x, y, z, n, f): V.append((x, y, z)); N.append(n); F.append(f); return len(V) - 1
    hell = lambda y: 205 + 50 * (y - unten) / (oben - unten)
    for p in getattr(form, "geoms", [form]):
        p = orient(p); ringe = [np.array(r.coords)[:-1] for r in (p.exterior, *p.interiors)]; innen = []
        for r in ringe:
            a, c = r - np.roll(r, 1, 0), np.roll(r, -1, 0) - r; na, nc = (np.c_[q[:, 1], -q[:, 0]] / np.linalg.norm(q, axis=1, keepdims=True) for q in (a, c))
            g = na + nc; g /= np.maximum((g * na).sum(1, keepdims=True), 0.3); innen.append(r - g * schraege)
        alle = np.concatenate(innen); zv = ebene(alle); erste = len(V)
        for (x, y), z in zip(alle, zv): h = hell(y); punkt(x, y, z, (0, 0, 1), (h, h, min(255, h + 4)))
        d = mapbox_earcut.triangulate_float64(alle, np.cumsum([len(r) for r in ringe]).astype(np.uint32)).reshape(-1, 3).astype(int)
        for t in d:
            a, c, e = alle[t]; D.append(t + erste if (c[0] - a[0]) * (e[1] - a[1]) > (c[1] - a[1]) * (e[0] - a[0]) else t[::-1] + erste)
        for r, i in zip(ringe, innen):
            zr, zi = ebene(r) - tief, ebene(i)
            for j in range(len(r)):
                l = (j + 1) % len(r); q = r[l] - r[j]; n = np.array([q[1], -q[0]]) / np.linalg.norm(q); h = 95 + 70 * n[1]; f = (h, h, h + 45); nn = (n[0] * 0.97, n[1] * 0.97, 0.24)
                a, c, e, g = (punkt(*u, z, nn, f) for u, z in ((r[j], zr[j]), (r[l], zr[l]), (i[l], zi[l]), (i[j], zi[j]))); D += [(a, c, e), (a, e, g)]
    # Punkte nach ihrem ersten Gebrauch ordnen, dann kosten sie beim Packen fast nichts.
    D = np.array(D); reihe = list(dict.fromkeys(D.ravel().tolist())); neu = np.zeros(len(V), int); neu[reihe] = range(len(reihe))
    V, N, F = (np.array(x, float)[reihe] for x in (V, N, F)); return V, N, np.clip(F, 0, 255), neu[D]

def tauschen(b, welches, form, rund):
    S, alle = lesen(b); t = alle[welches]; V, N, F, D = netz(form, np.concatenate([x.P for x in alle]) if rund else None, t.P, t.T); n, zahl = len(V), len(D) * 3
    if n > 392 or zahl > 609: raise ValueError(f"zu viele Punkte: {n}, {zahl}")
    auf = lambda d, g=16: d + b"\0" * (-len(d) % g)
    dreiecke = auf(packen(D)); punkte = auf(V.astype(">f4").tobytes())
    rest = b"".join(struct.pack(">2I2e4B", richtung(q), 0x400, 0.5, 0.5, *(round(c) for c in f), 255) for q, f in zip(N, F))
    teile = [bytearray(b[s[0] : s[0] + s[1]]) for s in S]; kopf = bytearray(b[: S[0][0]])
    def anhaengen(zeiger, daten):
        a = teile[nr(zeiger)]; a += b"\0" * (-len(a) % 16); wo = len(a); a += daten; return zeiger & ~0x7FFFFFF | wo
    o = t.o - S[1][0]; W = list(t.W)
    W[5] = anhaengen(W[5], dreiecke); W[8] = anhaengen(W[8], punkte); W[15] = anhaengen(W[15], rest)
    marke = lambda alt, lang: alt & ~0x7FFFFFF | lang
    W[4] = marke(W[4], len(dreiecke)); W[6] = len(dreiecke) << 16; W[7] = marke(W[7], len(punkte)); W[11] = len(punkte) << 16
    W[14] = marke(W[14], len(rest)); W[16] = len(rest)
    # Arbeitsspeicher, den die PS3 für diesen Teil bereitstellt, nach oben gerundet wie bei den Originalen.
    W[22] = (len(punkte) + (zahl * 2 + 15) // 16 * 16 + 512 + 127) // 128 * 128; W[23] = (n + 7) // 8 * 16
    struct.pack_into(">24I", teile[1], o, *W); struct.pack_into(">2H", teile[1], t.kopf - S[1][0] + 8, n, zahl)
    an = S[0][0]
    for i, (s, d) in enumerate(zip(S, teile)):
        if s[0] != sum(x[1] for x in S[:i]) + S[0][0]: raise ValueError("Abschnitte liegen nicht hintereinander")
        struct.pack_into(">2I", kopf, 0x18 + 16 * i, an, len(d)); an += len(d)
    neu = bytes(kopf) + b"".join(teile)
    _, probe = lesen(neu)
    if len(probe) != len(alle) or not np.array_equal(probe[welches].T, D) or not np.allclose(probe[welches].P, V, atol=1e-3): raise ValueError("Modell falsch geschrieben")
    return neu
