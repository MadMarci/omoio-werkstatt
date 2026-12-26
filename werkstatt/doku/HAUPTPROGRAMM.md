# Hauptprogramm von SWAP Force (`EBOOT.BIN`)

Vorstudie vom 26.12.2026. Nur gelesen, nichts geändert, kein Patch gebaut.

## Datei
Der Nutzer hat eine Kopie in RPCS3 über Utilities > Decrypt PS3 Binaries entschlüsselt:
`Mods\Spiel\Hauptprogramm\EBOOT.elf`. Sie bleibt auf seinem PC, nie ins Repo.

## Ergebnis
- **3 oder 4 Spieler lohnen sich nicht.** Die Spielverwaltung hat genau zwei Plätze
  (Versatz 0x94 und 0x98), dazu Schalter ab 0x488. 366 Schleifen in 263 Funktionen des
  Spielteils zählen fest bis zwei. Nicht jede meint Spieler. Einzeln angesprochene
  Spieler sind nicht mitgezählt.
- **Einzelne Regeln zu ändern ist aussichtsreich**, aber noch nicht versucht. Der Weg
  wäre ein Eintrag im RPCS3-Patchsystem (`patch.yml`).

## So liest man sie
- PowerPC 64 Bit, Big Endian. Code: Adresse = Dateistelle + 0x10000. Daten: 0x13A0000
  liegt bei Dateistelle 0x1390000. TOC: 0x1400218.
- Funktionsanfänge: Paare aus Adresse und TOC, dazu die Ziele aller `bl`. Zusammen rund
  53.500.
- Adressen entstehen meist aus `lis` plus `addic` oder `lwz`, nicht über das TOC.
  Schleifen zählen mit `addic` und vergleichen mit `cmpwi`.
- 3.369 Klassennamen sind erhalten. Weg: Name, Typinformation, Funktionstabelle,
  Funktion. So sind etwa 8.750 Funktionen einem Bauteil zugeordnet.
- Es reicht Python mit `capstone`. Ghidra ließ sich aus der Cloud nicht laden.

## Gefundene Stellen
| Was | Wo |
|---|---|
| Spielverwaltung holen | Funktion 0x262E40 |
| Spielmodus lesen, setzen | 0x273EA0, 0x27B840, Feld 0x49C |
| Figur auf einen Spielerplatz setzen | 0x272930 |
| Spielerliste: niemand -1, EINS 0, ZWEI 1, Ende 2 | 0xF985D0 |

8 ist wahrscheinlich Battle, 16 wahrscheinlich Ring Out.
