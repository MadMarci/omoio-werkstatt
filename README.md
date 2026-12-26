# Omoio Werkstatt

Ein zweites Omoio zum Basteln an Skylanders SWAP Force (PS3). Es läuft neben
dem richtigen Omoio, hat eigene Spielstände, einen eigenen Emulator und kann
Mods an- und ausschalten.

Abgeleitet von [Omoio](https://github.com/Bertrram/omoio) 0.5.1 von Bertram
Bech (MIT-Lizenz, siehe `LICENSE`). Das ist kein offizielles Omoio. Fehler hier
bitte nicht dort melden. Die ursprüngliche Beschreibung steht in
`README-OMOIO.md`.

**In diesem Repo liegt nichts aus dem Spiel** und das soll so bleiben: keine
Archive, Texturen, Modelle, Skripte, Figuren oder Firmware. Mods beschreiben nur,
was geändert wird.

## Wo steht was

| Wo | Was |
|---|---|
| [`CLAUDE.md`](CLAUDE.md) | Kurzfassung und Regeln für jede neue Claude-Sitzung |
| [`werkstatt/doku/STAND.md`](werkstatt/doku/STAND.md) | Was fertig ist, was als Nächstes kommt |
| [`werkstatt/doku/SPIELDATEIEN.md`](werkstatt/doku/SPIELDATEIEN.md) | Wie SWAP Force aufgebaut ist |
| [`werkstatt/doku/UMZUG.md`](werkstatt/doku/UMZUG.md) | Umzug auf einen anderen PC oder in eine andere Cloud |
| `werkstatt/doku/Eigene Mods bauen.txt` | Aufbau einer Mod |
| `.claude/skills/` | Bestätigte Abläufe, Schritt für Schritt |
| `werkstatt/mods/` | Unsere Mods |
| `werkstatt/testmods/` | Mods nur für den Gesamttest und als Beispiel, nicht im Paket |
| `werkstatt/werkzeuge/` | Python-Skripte zum Lesen der Spieldateien |
| `werkstatt/bauen.sh` | Baut das Programm unter Linux für Windows |

## Bauen

```
werkstatt/bauen.sh          # Paket in werkstatt/paket, Setup in werkstatt/paket-setup
werkstatt/bauen.sh testen   # dazu der Gesamttest unter Wine
```
