"""Baut eine erfundene Disc für den Gesamttest, ohne Dateien aus dem Spiel.

Sie hat genau das, was die Mods unter werkstatt/mods ändern wollen.
Aufruf: python testdaten.py <Zielordner>"""
import json, os, struct, sys, zlib


def pak(dateien):
    """Ein Archiv der Version 10: [(name, inhalt, gepackt)]."""
    n = len(dateien)
    kopf, daten, tabelle = 0x38 + 20 * n, b"", []
    anfang = (kopf + 0x7FF) // 0x800 * 0x800
    for name, inhalt, gepackt in dateien:
        stelle = anfang + len(daten)
        if gepackt:
            for i in range(0, len(inhalt), 0x8000):
                z = zlib.compressobj(9, zlib.DEFLATED, -15)
                stueck = z.compress(inhalt[i : i + 0x8000]) + z.flush()
                daten += struct.pack("<H", len(stueck)) + stueck
                daten += b"\0" * (-len(daten) % 0x800)
        else:
            daten += inhalt + b"\0" * (-len(inhalt) % 0x800)
        tabelle.append((0, stelle, len(inhalt), 0x10000000 if gepackt else 0xFFFFFFFF))
    namen, texte = b"", b""
    for name, *_ in dateien:
        namen += struct.pack(">I", 4 * n + len(texte))
        texte += name.encode() + b"\0" + b"\0" * 4
    b = bytearray(0x38)
    struct.pack_into(">5I", b, 0, 0x1A414749, 10, 20 * n, n, 0x800)
    struct.pack_into(">2I", b, 0x2C, anfang + len(daten), len(namen + texte))
    b += b"\0" * (4 * n) + b"".join(struct.pack(">4I", *t) for t in tabelle)
    return bytes(b) + b"\0" * (anfang - len(b)) + daten + namen + texte


def main(ziel):
    archive = os.path.join(ziel, "PS3_GAME", "USRDIR", "archives")
    os.makedirs(archive)
    mods = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mods")
    inhalte = {}
    for mod in sorted(os.listdir(mods)):
        with open(os.path.join(mods, mod, "mod.json"), encoding="utf-8-sig") as f:
            for a in json.load(f).get("aenderungen", []):
                b = inhalte.setdefault((a.get("archiv", "allgemein.pak"), a["datei"]), bytearray())
                if a["art"] == "bytes":
                    alt = bytes.fromhex(a["alt"])
                    b.extend(b"\0" * (a["stelle"] + len(alt) + 64 - len(b)))
                    b[a["stelle"] : a["stelle"] + len(alt)] = alt
                elif a["art"] == "umfaerben":
                    b.extend(b"\0" * (a["ab"] - len(b)) + bytes(range(256)) * 512)
                elif a["art"] == "text":
                    b.extend(a["suche"].encode() + b"\n")
    nach_archiv = {}
    for (archiv, datei), b in inhalte.items():
        nach_archiv.setdefault(archiv, []).append((datei, bytes(b), True))
    for archiv, dateien in nach_archiv.items():
        dateien.append(("models\\anderes.igz", b"IGZ\1" + bytes(5000), False))
        with open(os.path.join(archive, archiv), "wb") as f:
            f.write(pak(dateien))
    # Ein langer Name prüft, dass das lange Verzeichnis der Disc gelesen wird.
    with open(os.path.join(archive, "ein_langer_name_wie_champ_l11_triggerhappy_bank_lv_en.pak"), "wb") as f:
        f.write(pak([("a.igz", b"IGZ\1" * 9000, True)]))
    with open(os.path.join(ziel, "PS3_DISC.SFB"), "wb") as f:
        f.write(b".SFB")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
