# Wie SWAP Force aufgebaut ist

PS3, BLES01860, Version 01.00, Alchemy-Engine von Vicarious Visions. Geprüft an
38 Archiven. „Vermutet“ steht dabei, wo etwas nicht geprüft ist.

## Archive (`PS3_GAME/USRDIR/archives/*.pak`)
Big Endian, außer wo anders angegeben.

| Stelle | Inhalt |
|---|---|
| 0x00 | `1A 41 47 49` |
| 0x04 | Version, hier 10 |
| 0x0C | Anzahl der Dateien `n` |
| 0x10 | Ausrichtung, hier 0x800 |
| 0x2C, 0x30 | Anfang und Länge der Namenstabelle |
| 0x38 | `n` Prüfzahlen der Namen (je 4 Byte) |
| danach | `n` Einträge zu 16 Byte: unbekannt, Anfang, Größe, Modus |

Modus `FFFFFFFF` heißt ungepackt. Oberstes Byte `10` heißt Deflate ohne Kopf, in
Stücken von 0x8000 Byte. Vor jedem Stück steht seine gepackte Länge als
**Little Endian** in 2 Byte, jedes Stück beginnt an der nächsten Ausrichtung. Ein
Stück, das sich nicht packen ließ, liegt roh da.

**Ändern:** Die neue Datei kommt ungepackt ans Ende, der Eintrag zeigt dorthin. Das
klappt im Spiel. Es kopiert seine Archive nach `rpcs3/dev_hdd1/caches/BLES01860_*`.
Dieser Ordner muss nach jeder Änderung weg, sonst lädt es die alten.

## Dateiarten
| Endung | Inhalt |
|---|---|
| `.mua`, `.igx` | Lesbarer Text (XML): Objekte, `_position`, `_orient`, Spawner, Trigger |
| `.igz` | Modelle, Texturen, Materialien. Große Bilder sind DXT5 |
| `.hkx`, `.hka`, `.hkb`, `.hkc`, `.hkp` | Havok: Kollision, Animation, Verhalten |
| `.vvl` | Skripte, .NET-Befehle in eigener Verpackung |
| `.pkgb` | Paketliste. Neue Dateien müssen wohl hinein (vermutet) |

## Skripte (`.vvl`)
Kopf 0x28 Byte, danach Texte, Methodenverweise, Felder und eine Typtabelle (0x50 Byte
Kopf) mit den Befehlen. Methoden-Token: untere 16 Bit sind `Index << 1 | extern`, obere
16 Bit der Typ bei allgemeinen Methoden. `werkzeuge/skripte_lesen.py` liest 878 von 878
geprüften Methoden. Zahlen lassen sich an derselben Stelle ändern (Mod-Art `bytes`).

## Figuren im Spiel
Zu jeder Figur gehören Archive wie `chopchop.pak` und `chopchop_abilityupgrades.pak`.
Darin liegen Modell (`models\characters\skylanders`), Verhalten (`behaviors\skylanders`),
Daten (`characters\skylanders`), Effekte (`vfx\characters\skylanders`) und das Skript.
Bei Wechselfiguren gibt es Archive für Oberteile (`body_*`).

## Figuren auf dem Portal (`.sky`, 1024 Byte)
64 Blöcke zu 16 Byte. Nummer an 0x10, Variante an 0x1C. Ab Block 8 mit AES-128
verschlüsselt, außer dem letzten Block jedes Sektors. Fortschritt steht doppelt, ab Block
8 und 36. Alles dazu in `src-tauri/src/core/figure_data.rs`.

## Arenen
Archive `pvp_*`, `ringout_*` und `survival_*`, dazu `*_shared` und `*_characters`.

- Battle: `pvp_barrens`, `pvp_frostguard`, `pvp_mulcan_forge`, `pvp_sandcastle`, `pvp_wildwood_01`
- Ring Out: `ringout_barrens`, `ringout_mulcan_forge`, `ringout_toweroftime`, `ringout_verdant`, `ringout_wildwoods`
- Survival: `barrens`, `sandcastle`, `sheepwreck`, `wildwoods` und `sv_frostguard`, je vier Fassungen

**Objekte versetzen (im Spiel bestätigt am 26.12.2026):** In `<arena>_ld.mua` oder `_ld2.mua`
`_position` und `_orient` eines `CPhysicalEntity` ändern. Kollision und Wirkung wandern mit.
Ein Kaktus stößt um 120 Einheiten zurück, ein Schadenswert ist bei ihm nicht gesetzt.

**Sperre aufheben (im Spiel bestätigt am 26.12.2026):** `ui\arena_selection.igz` in
`juicedomain_permanent.pak`. Jede Arena ist ein `CArenaItemInfo` (36 Byte): +0x08 Arena,
+0x0C und +0x10 empfohlene Stufe, +0x18 nötiges Story-Level, +0x1C nötige Arena, +0x20
nötiges Spielzeug. Die Verweise zeigen in die Liste `EXID`, ihr Name ist FNV-1a der
klein geschriebenen `zoneinfo`-Datei. Zum Aufheben das Feld auf 0 setzen **und** seine
Stelle aus der Liste `RHND` streichen, bei gleicher Länge.

Das Menü dazu steht in `maps/town/town_state1/town_state1_npcs.mua`
(`CJuiceBehaviorBattleMenuOption`). Feste Modi: `eGM_Battle`, `eGM_Ringout`,
`eGM_Survival_Solo`, `eGM_Survival_Coop`, `eGM_Survival_Rival`.

Bausteine aus anderen Leveln: `SpawnerComponentData`, `TimerComponentData`,
`TeleporterComponentData`, `BouncePadComponentData`, `LaunchPathComponentData`,
`HazardTriggerVolumeComponentData`, `DamageMultiplierBuffComponentData`.

## Texturen (`textures\*.igz`)
Geprüft an Eruptor, Chop Chop, Drill Sergeant und Grim Creeper. Big Endian, nur die
Bilddaten selbst sind Little Endian wie am PC.

- Ab 0x18 stehen vier Abschnitte zu 16 Byte: Anfang, Größe, Ausrichtung, Anzahl.
- Die Bilddaten beginnen 0x80 Byte hinter dem Anfang des vierten Abschnitts.
- Der dritte Abschnitt nennt Breite, Höhe, 1 und Zahl der Größenstufen, je 2 Byte.
- `colormap_*` der Figuren sind DXT1 (1024 x 1024, 6 Stufen), Porträts
  `juicestandard_*` DXT5 (256 x 128). Porträts liegen gedreht.
- `composite3_*` sind Masken für Glanz und Ähnliches, keine sichtbaren Farben (vermutet).

`werkzeuge/textur.py` liest beides und schreibt DXT1. Die Mod-Art `umfaerben` kann nur
DXT5. Für Figuren kommt die neue Textur darum als ganze Datei unter `archive` in die Mod.
Einspielen und Zurücksetzen ist an einer Kopie geprüft, im Spiel noch nicht bestätigt.

## Knöpfe im Spiel
Es gibt keine fertigen Xbox-Bilder in der PS3-Fassung. Die Symbole liegen an drei Stellen:

| Wo | Was |
|---|---|
| `essentialui.pak`, `fonts\proximanova-body.igz` | Tasten in Texten und Menüs: ein Bild 256 x 129, ARGB ungepackt, ab 0x31600 |
| `permanent_ps3.pak`, `models\ui\buttonprompt\ps3\*.igz` | Tasten in der Spielwelt als 3D-Modell, die Farbe kommt aus `colormap_*` (4 x 4) |
| `permanent_ps3.pak`, `juicestandard_turbo_cross_10.igz` | Kreuz der Turbo-Anzeige, DXT5, steht auf dem Kopf |

In der Schrift sind Zeichen mit Tasten belegt: `ʘ` Kreuz, `^` Kreis, `` ` `` Dreieck, `~` Quadrat,
`[` L1, `]` R1, `<` L2, `>` R2, `{` linker Stick, `}` rechter Stick.

**Modelle:** Jedes hat Teile (`igPS3EdgeGeometrySegment`), ein Teil ist das Zeichen, die
anderen Knopf und Rand. Zeiger: obere 5 Bit plus 1 ist der Abschnitt, untere 27 Bit die Stelle
darin. Punkte sind 3 x float, dazu je 16 Byte Normale, Tangente, UV (half) und Farbe. Die
Dreiecke sind gepackt, Lesen und Schreiben steht in `werkstatt/knoepfe/knopfmodell.py`. Neue
Daten kommen ans Ende des Abschnitts, Größen und Zeiger werden angepasst.

**Einbau:** `werkstatt/knoepfe/bauen.py` zeichnet die Symbole und schreibt
`src-tauri/src/knoepfe/xbox.bin` und `nintendo.bin`. Darin stehen nur eigene Bytes und welche
Stellen des Originals bleiben, dazu Prüfsummen. Die Werkstatt setzt die Dateien auf dem PC
zusammen, vor allen Mods. Passt eine Prüfsumme nicht, bleibt das Spiel original.
Zuordnung nach der Lage: Kreuz ist A (Xbox) oder B (Nintendo), Kreis B oder A, Quadrat X oder
Y, Dreieck Y oder X. Unverändert: START in Texten und die Stick-Symbole.
Geprüft an Kopien, im Spiel noch nicht bestätigt.

## Andere Versionen und Werkzeuge
- Spyro's Adventure auf der PS3 (BLES01272) ist eine andere Umsetzung mit eigenen
  Formaten (`.lxb`, `.str`, `.apk`). Die Wii-Fassung läuft laut Omoio besser.
- [igArchiveExtractor](https://github.com/NefariousTechSupport/igArchiveExtractor):
  Archive und Texturen, wird nicht mehr weiterentwickelt
- [igRewrite8](https://github.com/NefariousTechSupport/igRewrite8): Beschreibung der
  Skripte und Formate, nur für neuere Spiele gedacht

## Angriffe einer Figur ändern
Am Beispiel `eruptor.pak`, alles lesbares XML. Geänderte Zeiten in `_combat.igx`
wirken im Spiel, das ist bestätigt. Die übrigen Werte sind noch nicht ausprobiert:

- `behavior_events\skylanders\<figur>\<figur>_combat.igx`: Zeitablauf jedes Angriffs.
  `_time` ist der Zeitpunkt in Sekunden. `CCEAttackSpawn` erzeugt ein Geschoss,
  `CCEBehaviorEvent` löst den nächsten Abschnitt aus.
- `characters\skylanders\<figur>\<figur>_characterdata.igx`: Leben, Tempo, Schaden,
  Verbesserungen. `..._characterdata_de.igx`: deutsche Namen und Beschreibungen.
- Eruptors Ausbruch: Aufladen `Blast` 0,45 s, mit „Schnelle Eruption“ `QuickBlast`
  0,1 s. Danach folgt `clip_eruption_blast` mit Lava ab etwa 0,04 s.
- Lavaklumpen fliegen schon nach 0,085 s los, dort gibt es nichts zu verkürzen.
- Grundwerte stehen in `_characterdata.igx` unter `BaseAttributes`: `_maximumHealth`,
  `_baseResistance`, `_speed`, `_criticalHitChance`. Beispiele für Leben und Tempo:
  Eruptor 290/35, Chop Chop 300/50, Drill Sergeant 290/43, Hex 270/43, Ghost Roaster
  280/43, Grim Creeper (`reaper`) 250/43.
- Kombos: `CCEBeginAttackTransitionWindow` bestimmt, ab wann der nächste Hieb folgen darf,
  `CCEBeginRunTransitionWindow`, ab wann man weiterlaufen kann. `CCEAtkRegion` ist der
  Treffer selbst mit `_time` und `_duration`. Das Fenster nicht vor sein Ende legen.
- Welche Taste welchen Angriff auslöst, ist noch nicht nachgesehen.
