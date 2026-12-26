# Master Debater

Eigener, frei erfundener Skylander für SWAP Force. Stand: 26.12.2026.

![Hauptbild](bilder/hauptbild.jpg)

## Steckbrief
| | |
|---|---|
| Name | Master Debater |
| Element | Untod, hat die Vorlage schon |
| Vorlage, wird ersetzt | Grim Creeper (intern `reaper`), nur in der Werkstatt |
| Idee | Geist eines antiken Redners in zerbrochenem Marmor, der seine letzte Debatte verloren hat |
| Aussehen | dreckiger Marmor mit türkisen Rissen, Buzzcut mit Übergang auf null, verkohlter Heiligenschein, violettes Tuch mit Goldrand, bronzene Armschienen, Wirbelsäule vor einem Energiewirbel |
| Waffe | rostiges Funkmikrofon. **Ohne Kabel**, das wollte der Nutzer ausdrücklich nicht |
| Stimmung | düster, dreckig, klar untot |

Das Aussehen hat der Nutzer am 26.12.2026 abgenommen.

## Angriffe
| Grim Creeper | Master Debater |
|---|---|
| Sensenschwung | schlägt mit dem Mikrofon zu |
| Geisterform | der Geist verlässt den Marmor, danach krachen die Steinbrocken in die Gegner |
| Poltergeist-Sense | wirbelt Gegner in die Luft |

Vorschläge für Stufe 2, noch nicht abgenommen: „Scharfe Zunge“, „Gegenargument“, „Schlusswort“.

## Stufen
| Stufe | Stand |
|---|---|
| 1. Farben, Tempo, Angriffszeiten | gebaut, an einer Kopie geprüft, liegt auf dem PC. **Im Spiel noch nicht bestätigt** |
| 2. Name und Texte | offen |
| 3. Animationen | offen |
| 4. Eigenes Modell | Vorlage fertig, siehe `modell/`. Ob das Spiel es annimmt, ist offen |
| 5. Eigene Nummer | offen |

## `mod/`: Stufe 1
- Tempo 50 statt 43, zweiter und dritter Hieb folgen schneller, früheres Weiterlaufen
- Marmor in `colormap_grimm_c_11`, Türkis statt Blau in Augen, Schwaden und Porträt
- Die Legendary-Figur hat eigene Texturen und bleibt unverändert
- Teile des Geistes können blau bleiben, ihre Farbe steckt vermutlich in den Materialien

Die Texturen entstehen aus dem eigenen `reaper.pak` und gehören nicht ins Repo:

```
pip install numpy pillow
python werkstatt/figuren/master-debater/mod/bauen.py reaper.pak "10 Master Debater"
python werkstatt/werkzeuge/mod_pruefen.py "10 Master Debater" reaper.pak
```

`mod_pruefen.py` prüft nur `mod.json`, nicht die Texturen. Der fertige Ordner kommt nach
`Mods\Eigene Mods`. Die Mod liegt nicht unter `werkstatt/mods`, weil sie dort ohne
Texturen ins Paket käme.

## `modell/`: 3D-Modell in hoher Auflösung
Der Körper steht als Formeln in `sdf.c`, `netz.py` macht daraus Netze, `szene.py` baut Haare,
Energie, Mikrofon, Material und Licht in Blender. Gebaut mit Python 3.13 und bpy 5.3.1:

```
pip install bpy==5.3.1 numpy scipy scikit-image opencv-python
gcc -O3 -march=native -ffast-math -fopenmp -shared -fPIC sdf.c -o sdf.so -lm
python netz.py 1.0
python szene.py held 1600 48
python post.py r_held.png hauptbild.png
```

Das Hauptbild braucht auf zwei Kernen etwa 13 Minuten. Zum Ausprobieren `netz.py 1.5` und
`szene.py held 640 16`.

Die Szene hat über 4 Millionen Dreiecke und ist so nicht für das Spiel gedacht. Für Stufe 4
braucht es eine einfache Fassung, die Details kommen in die Texturen.

## `bilder/`
Abgenommene Ansichten. Unter `entwuerfe/` der Weg dorthin, nur zur Erinnerung.
