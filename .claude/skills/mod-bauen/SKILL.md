---
name: mod-bauen
description: Baut, prüft, liefert und entfernt Mods für Skylanders SWAP Force in der Omoio Werkstatt. Verwenden bei Wünschen wie Angriffszeiten, Schaden, Leben, Tempo, Texte oder Farben einer Figur ändern.
---

# Mod bauen

Bestätigt am 26.12.2026 mit „Rotes Hauptmenü“ (Textur) und „Schneller Eruptor“
(Zeiten in einer XML-Datei). Skriptwerte in `.vvl` („Super Chop Chop“) sind an
Kopien geprüft, im Spiel aber nicht bestätigt.

## Ablauf
1. **Datei holen.** Auf dem PC liegen alle Archive ausgepackt unter
   `C:\Users\marce\Documents\Games\Emulator\Mods\Spiel\SWAP Force\PS3_GAME\USRDIR\archives`.
   Zu einer Figur gehören `<figur>.pak` und `<figur>_abilityupgrades.pak`. Ist gerade
   eine Mod aktiv, liegt das Original unter `Mods\Spiel\Originale`.
2. **Lesen.** `python3 werkstatt/werkzeuge/archiv_lesen.py datei.pak zielordner`.
   Skripte: `python3 werkstatt/werkzeuge/skripte_lesen.py datei.vvl [Suchwort]`.
   Aufbau der Dateien: `werkstatt/doku/SPIELDATEIEN.md`.
3. **Stelle finden.** Zuerst im lesbaren XML suchen (`_combat.igx`,
   `_characterdata.igx`), erst danach im Skript. Prüfen, ob ein Upgrade den Wert
   schon ändert, sonst sieht man beim Test keinen Unterschied.
4. **`mod.json` schreiben.** Ordnername ohne Umlaute, mit Nummer davor. Muster unten.
5. **Prüfen.** `python3 werkstatt/werkzeuge/mod_pruefen.py <Mod-Ordner> datei.pak`.
   Nur die gewollten Stellen dürfen sich ändern.
6. **Liefern** nach `Mods\Eigene Mods\<Mod>` auf dem PC. Dem Nutzer sagen: Seite
   „Werkstatt“ neu öffnen, Mod einschalten, SWAP Force starten, woran er es erkennt.
7. **Bestätigung abwarten.** Vorher nie sagen, dass es im Spiel klappt.
8. **Aufräumen.** War die Mod nur zum Testen, kommt sie nach dem erfolgreichen Test
   wieder weg. Nicht erneut nachfragen, sondern gleich anleiten:
   1. Auf der Seite „Werkstatt“ nur diese Mod ausschalten. Andere Mods bleiben an.
   2. Erst dann den Ordner unter `Eigene Mods` löschen. Andersherum bleibt das
      Spiel verändert, bis man etwas umschaltet oder „Spiel zurücksetzen“ klickt.

   Löschen kann nur der Nutzer, außer die Sitzung hat ein Werkzeug dafür.
9. **Wissen festhalten.** Was die Mod gezeigt hat, nach `SPIELDATEIEN.md`, den Stand
   nach `STAND.md` und ins Projektdokument `claude/START-HIER.md`. Mods, die bleiben,
   nach `werkstatt/mods`. Testmods höchstens nach `werkstatt/testmods`, die gehen
   nicht ins Paket.

## Muster
```json
{
  "name": "Schneller Eruptor",
  "beschreibung": "Lava-Ausbruch zündet nach 0,1 statt 0,45 Sekunden.",
  "aenderungen": [{
    "archiv": "eruptor.pak",
    "datei": "behavior_events\\skylanders\\eruptor\\eruptor_combat.igx",
    "art": "text",
    "suche": "<eindeutiger Ausschnitt mit altem Wert>",
    "ersetze": "<derselbe Ausschnitt mit neuem Wert>"
  }]
}
```
- `text`: `suche` muss genau einmal vorkommen. Darum den Namen des Objekts mit
  hineinnehmen. Zeilenenden in `.igx` sind oft `\r\n`.
- `bytes`: `stelle`, `alt`, `neu` als Hex, gleich lang. Zahlen in `.vvl` sind Big
  Endian. Der Wert steht ein Byte hinter dem Befehl `ldc.r4`.
- `umfaerben`: `ab`, `gruen`, nur für DXT5-Texturen.
- Ohne `archiv` gilt die Änderung in jedem Archiv, in dem die Datei liegt.
- Ganze Dateien: Ordner `archive\<name>.pak\<Weg>` oder `dateien\PS3_GAME\...`. Nur
  mit eigenen Inhalten, nie mit Dateien aus dem Spiel im Repo.
- Fertige Beispiele: `werkstatt/mods` und `werkstatt/testmods`.
