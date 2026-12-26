"""Öffnet das Portal-Menü mit nachgestellten Figuren in Chrome, prüft das
Wichtigste mit einem gedachten Controller und macht Bilder davon. Braucht kein
Spiel und kein Windows.

  python3 test/portal/ansehen.py [Ordner für die Bilder]

Braucht: npm ci, pip install playwright, Google Chrome. Die Antworten des
Programms stehen in nachbau.js. Ein neuer Befehl muss auch dort hinein, sonst
steht "FEHLT <Befehl>" in der Ausgabe.
"""
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

from playwright.sync_api import sync_playwright

HIER = Path(__file__).parent
SEITE = "http://localhost:1420/portal.html"
BILDER = Path(sys.argv[1] if len(sys.argv) > 1 else tempfile.mkdtemp(prefix="portal-"))
BILDER.mkdir(parents=True, exist_ok=True)
nachbau = (HIER / "nachbau.js").read_text(encoding="utf-8")
fehler = 0


def pruefe(stimmt, was):
    global fehler
    fehler += not stimmt
    print(("ok      " if stimmt else "FEHLER  ") + was)


class Menue:
    """Das Menü, offen mit dem, was `vorher` auf das Portal stellt."""

    def __init__(self, browser, vorher=""):
        self.s = browser.new_page(viewport={"width": 1600, "height": 900})
        self.s.on("pageerror", lambda e: pruefe(False, f"Seitenfehler: {e}"))
        self.s.on("console", lambda m: print("  ", m.text) if m.text.startswith("FEHLT") else None)
        self.s.add_init_script(vorher + ";" + nachbau)
        self.laden()

    def laden(self):
        self.s.goto(SEITE)
        self.s.wait_for_selector(".portal-tab")
        self.s.wait_for_timeout(900)

    def druecke(self, taste):
        self.s.evaluate("k => window.__held = [k]", taste)
        self.s.wait_for_timeout(130)
        self.s.evaluate("window.__held = []")
        self.s.wait_for_timeout(250)

    def text(self, wo):
        stelle = self.s.locator(wo)
        return stelle.first.inner_text().replace("\n", " ").strip() if stelle.count() else ""

    def figuren(self):
        return self.s.locator(".portal-item .portal-name").all_inner_texts()

    def zu(self, figur):
        for _ in range(4):
            self.druecke("Up")
        reihe = self.figuren()
        ziel = reihe.index(figur)
        while reihe.index(self.text(".portal-item.sel .portal-name")) % 5:
            self.druecke("Left")
        for _ in range(ziel // 5):
            self.druecke("Down")
        for _ in range(ziel % 5):
            self.druecke("Right")

    def bild(self, name):
        self.s.screenshot(path=str(BILDER / f"{name}.png"))


def favoriten(browser):
    m = Menue(browser)
    alle = set(m.figuren())
    m.druecke("RB")
    pruefe(m.text(".portal-tab.sel") == "Favourites" and "No favourites yet" in m.text(".portal-body"), "Favourites neben Saved, leer mit Hinweis")
    m.bild("favourites-leer")
    m.druecke("LB")
    for figur in ("Series 2 Stealth Elf", "Boom Shift"):
        m.zu(figur)
        m.druecke("Back")
        pruefe(m.text(".portal-notice").startswith(f"{figur} is a favourite now"), f"View markiert {figur}")
    pruefe(set(m.figuren()) == alle, "Saved bleibt vollständig")
    m.druecke("RB")
    pruefe(m.figuren() == ["Series 2 Stealth Elf", "Boom Shift"], "Beide stehen in Favourites")
    m.bild("favourites")
    m.laden()
    m.druecke("RB")
    pruefe(len(m.figuren()) == 2, "Nach dem Neuladen noch da")
    m.druecke("Back")
    m.druecke("Back")
    pruefe(m.figuren() == [], "View nimmt sie wieder heraus")
    m.s.close()


def leerraeumen(browser):
    weg = "window.__calls.filter(c => c[0] == 'portal_clear').map(c => c[1].slot)"
    m = Menue(browser, "window.__paar = 1; window.__start = ['Boom Jet (Top)', 'Anvil Rain', 'Night Shift (Bottom)']")
    pruefe(m.s.evaluate(weg) == [1, 0, 2], "Öffnen räumt ab, Swapper-Hälften zuletzt und nacheinander")
    m.druecke("LT")
    m.s.wait_for_timeout(500)
    pruefe("Boom Jet (Top)" in m.text(".portal-head") and "Night Shift (Bottom)" in m.text(".portal-head"), "LT holt beide Hälften zurück")
    m.s.close()
    m = Menue(browser, "window.__start = ['Eruptor', 'Spyro']; window.__gast = [{ slot: 1, id: 16, variant: 0 }]")
    pruefe(m.s.evaluate(weg) == [0], "Die Figur eines Freundes bleibt")
    m.s.close()


server = subprocess.Popen(["node", "node_modules/vite/bin/vite.js", "--host", "localhost"], cwd=HIER.parent.parent, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
try:
    for _ in range(60):
        try:
            urllib.request.urlopen(SEITE, timeout=2)
            break
        except OSError:
            time.sleep(0.5)
    with sync_playwright() as p:
        browser = p.chromium.launch(channel="chrome", args=["--no-sandbox"])
        favoriten(browser)
        leerraeumen(browser)
        browser.close()
finally:
    server.terminate()
print(f"Bilder: {BILDER}")
sys.exit(1 if fehler else 0)
