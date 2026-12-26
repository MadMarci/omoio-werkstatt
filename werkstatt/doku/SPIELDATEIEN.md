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
- Welche Taste welchen Angriff auslöst, ist noch nicht nachgesehen.
