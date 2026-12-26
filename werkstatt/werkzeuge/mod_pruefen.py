"""Prüft eine Mod an Kopien der Archive, ohne etwas zu schreiben.
Zeigt, was sich ändert, und meldet dieselben Fehler wie die Werkstatt.
Aufruf: python mod_pruefen.py <Mod-Ordner> <datei.pak> [weitere.pak]"""
import difflib, json, os, sys, xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from archiv_lesen import load

def anwenden(a, b):
    if a["art"] == "text":
        s = a["suche"].encode()
        if not s or b.count(s) != 1: raise ValueError(f"Text kommt {b.count(s) if s else 0} Mal vor statt einmal")
        return b.replace(s, a["ersetze"].encode())
    if a["art"] == "bytes":
        alt, neu, i = bytes.fromhex(a["alt"]), bytes.fromhex(a["neu"]), a["stelle"]
        if len(alt) != len(neu): raise ValueError("alt und neu sind nicht gleich lang")
        if b[i : i + len(alt)] != alt: raise ValueError(f"an Stelle {i} steht {b[i:i+len(alt)].hex()} statt {alt.hex()}")
        return b[:i] + neu + b[i + len(alt) :]
    if a["art"] == "umfaerben":
        if a["ab"] >= len(b) or (len(b) - a["ab"]) % 16: raise ValueError("keine Textur ab dieser Stelle")
        return b
    raise ValueError("unbekannte Art " + a["art"])

def main(ordner, paks):
    with open(os.path.join(ordner, "mod.json"), encoding="utf-8-sig") as f: mod = json.load(f)
    archive = {os.path.basename(p).lower(): {n.lower(): (n, o, ok) for n, o, ok, _ in load(p)} for p in paks}
    vorher, nachher, fehler = {}, {}, 0
    for nr, a in enumerate(mod.get("aenderungen", []), 1):
        wo = [p for p, d in archive.items() if a["datei"].lower() in d and a.get("archiv", p).lower() == p]
        if not wo: print(f"FEHLER {nr}: {a['datei']} liegt in keinem der angegebenen Archive"); fehler += 1
        for p in wo:
            k = (p, a["datei"].lower()); name, inhalt, ok = archive[p][k[1]]
            try:
                if not ok: raise ValueError("Datei lässt sich nicht vollständig lesen")
                vorher[k] = inhalt; nachher[k] = anwenden(a, nachher.get(k, inhalt)); print(f"ok {nr}: {p} > {name} ({a['art']})")
            except ValueError as e: print(f"FEHLER {nr}: {p} > {name}: {e}"); fehler += 1
    for k, neu in nachher.items():
        if k[1].endswith((".igx", ".mua")):
            try: ET.fromstring(neu)
            except ET.ParseError as e: print(f"FEHLER: {k[1]} ist danach kein gültiges XML: {e}"); fehler += 1
            for z in difflib.unified_diff(vorher[k].decode("utf8", "replace").splitlines(), neu.decode("utf8", "replace").splitlines(), "vorher", "nachher", lineterm="", n=1): print("  ", z)
    print("Alles passt." if not fehler else f"{fehler} Fehler."); return 1 if fehler else 0

if __name__ == "__main__":
    if len(sys.argv) < 3: sys.exit(__doc__)
    sys.exit(main(sys.argv[1], sys.argv[2:]))
