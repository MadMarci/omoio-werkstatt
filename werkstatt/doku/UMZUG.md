# Umzug

## Was wo liegt
| Was | Wo | Woher es wiederkommt |
|---|---|---|
| Quellcode, Doku, Mods, Werkzeuge | dieses Repo: https://github.com/MadMarci/omoio-werkstatt (privat) | `git clone` |
| Programm und Spielstände der Werkstatt | PC: `Emulator\Mods\Programm` | bauen, dann einrichten |
| Ausgepacktes SWAP Force | PC: `Emulator\Mods\Spiel` | „Jetzt einrichten“ |
| Alte Spielstände | PC: `Emulator\Mods\Sicherungen` | nur dort, selbst sichern |
| Echte Spielstände und Figuren | PC: `%LOCALAPPDATA%\Omoio\rpcs3\dev_hdd0`, `%APPDATA%\Omoio\figures` | nur dort, selbst sichern |
| Spiel und PS3-Firmware | PC: `Emulator\PS3`, `Emulator\GameSaves` | eigene Kopie |
| Notizen | Claude-Projekt, Ordner `claude/` | dieselben Inhalte stehen hier |

## Neue Cloud-Umgebung oder neues Claude-Projekt
1. GitHub verbinden und dieses Repo öffnen oder klonen.
2. `CLAUDE.md` und `werkstatt/doku/STAND.md` lesen lassen.
3. `werkstatt/bauen.sh testen` ausführen. Das Skript holt alles Nötige selbst.
   Erreichbar sein müssen: github.com, crates.io, registry.npmjs.org und die
   Ubuntu-Paketquellen.
4. Für Dateien auf dem PC in der Claude-Desktop-App den Ordner `Emulator` verbinden.

## Neuer PC
1. Das richtige Omoio installieren, Spiel importieren, Spielstände und Figuren
   aus der Tabelle oben zurücklegen, SWAP Force einmal starten.
2. Das gebaute Paket aus `werkstatt/paket` nach `Emulator\Mods` legen.
3. `Programm\Omoio-Werkstatt.exe` starten und „Jetzt einrichten“ klicken.

Einen eingerichteten Ordner `Mods` nicht einfach verschieben. Die Werkstatt merkt
sich den vollen Weg zum Spiel.
