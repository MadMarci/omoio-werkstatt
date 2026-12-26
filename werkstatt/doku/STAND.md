# Stand

Zuletzt nachgeführt: 26.12.2026

## Fertig
- [x] Zweites Omoio mit eigenem Namen, eigenen Daten und Portal-Menü
- [x] Einrichten: Emulator kopieren, SWAP Force auspacken. Vom Nutzer bestätigt
- [x] Spielstände und Figuren holen. Vom Nutzer bestätigt
- [x] Mods an und aus, Zurücksetzen. „Rotes Hauptmenü“ im Spiel bestätigt
- [x] Zurückschreiben mit Sicherung und Nachfrage. Unter Wine getestet, auf dem
      PC noch nicht bestätigt
- [x] Desktop-Verknüpfung. Auf dem PC noch nicht bestätigt
- [x] „Schneller Eruptor“ (Zeiten in `eruptor_combat.igx`): im Spiel bestätigt am
      26.12.2026. Testmod, danach entfernt
- [x] Portal-Menü: Register „Favourites“ neben „Saved“, Stern mit View am Controller
      (F am Rechner), auch Swapper-Paare als Favorit. Im Spiel bestätigt am 26.12.2026.
      Code in `src/portal.ts`, `src/menu/input.ts`, `core/figure_notes.rs`
      (`favourite_pairs` in `menu-figures.json`)
- [x] Portal-Menü leert beim Öffnen das Portal (`startEmpty` in `src/portal.ts`), nicht
      in Spielmodi und nicht die Figuren von Freunden. LT holt den letzten Skylander
      zurück. Im Spiel bestätigt am 26.12.2026
- [x] Arenen ändern: Objekte in der `.mua` versetzen (Kollision und Rückstoß wandern
      mit) und die Sperre einer Arena in `arena_selection.igz` aufheben. Im Spiel
      bestätigt am 26.12.2026 mit dem Testmod „Arena-Test Sand-Fallgrube“
- [ ] Eigener Skylander „Master Debater“, Stufe 1 auf Basis von Grim Creeper: Farben, Tempo,
      Angriffszeiten. An einer Kopie geprüft, im Spiel noch nicht bestätigt. Das Aussehen
      ist abgenommen. Alles dazu in `werkstatt/figuren/master-debater`
- [ ] Knöpfe im Spiel: PlayStation, Xbox oder Nintendo. Beim Spiel unter „This game“, „Mod
      Settings“. An Kopien der echten Archive geprüft, im Spiel noch nicht bestätigt. Nur
      Bilder, keine Belegung. Wie es geht: `SPIELDATEIEN.md`, „Knöpfe im Spiel“
- [ ] Werte in einem Skript (`.vvl`): nur an Kopien geprüft. Der Testmod „Super
      Chop Chop“ wird entfernt, ohne dass ein Ergebnis aus dem Spiel vorliegt

- [ ] Setup für Freunde: eine Exe (`werkstatt/setup`), Ordnerwahl, Desktop-Verknüpfung,
      Entfernen ohne das richtige Omoio anzurühren. Beim ersten Start zeigt die Seite
      Spiel, Emulator, Spielstände und Figuren und lässt sie ändern. Setzt das normale
      Omoio voraus. Unter Wine geprüft, auf einem Windows-PC noch nicht bestätigt.
      Mehr in `SETUP.md`

## Überblick
Was möglich ist und was dafür fehlt, steht in `MACHBARKEIT.md`, dazu `ONLINE-LOBBY.md` und
`HAUPTPROGRAMM.md`. Der Nutzer will derzeit nur die Dokumentation, gebaut wird erst auf
seine Ansage. Seine Priorität ist Online: Lobby für vier mit Link und Turnier.

## Als Nächstes
1. **Spiel offenlegen:** alles Lesbare (Level, Texte, Skripte, Dateilisten) in
   `Mods\Spiel` als durchsuchbare Dateien ausgeben
2. **Neue Skylander mit bestimmtem Element.** Reihenfolge vom Leichten zum Schweren:
   1. vorhandene Figur umfärben und Werte ändern
   2. Element, Name und Texte einer vorhandenen Figur ändern
   3. eigenes 3D-Modell auf ein vorhandenes Skelett setzen
   4. ganz neue Figur mit eigener Nummer
3. **Arenen umbauen:** Verschieben klappt. Als Nächstes Sprungfelder und Teleporter,
   zuletzt die Fläche vergrößern
4. **Skripte schreiben:** Rückweg von C# nach `.vvl`

## Skills
Ist ein Ablauf im Spiel bestätigt, wird er als Skill festgehalten, damit jede neue
Sitzung ihn ohne Erklärung kann. Ablage im Repo: `.claude/skills/<name>/SKILL.md`,
dazu als Vorschlag für das Konto des Nutzers. Vorher keinen Skill anlegen.

| Skill | Bereit, wenn |
|---|---|
| `skylander-anlegen` | eine eigene Figur im Spiel steht (Schema: Name, Element, Vorlage, Farben, Werte, Modell) |
| `mod-bauen` | fertig, liegt unter `.claude/skills/mod-bauen` |
| `arena-umbauen` | die erste umgebaute Arena spielbar ist |
| `werkstatt-veroeffentlichen` | eine neue Fassung ohne Hilfe gebaut und abgelegt wurde |

## Favoriten
Die Liste (`menu-figures.json` in `Daten`) gehört dem, der an diesem PC spielt. Jede
Werkstatt hat ihre eigene, unabhängig vom Spielstand. Sie nennt nur die Figuren, das
Level steckt in der Figur selbst. Beim Einrichten kommt sie aus dem richtigen Omoio,
danach lässt „Spielstände holen“ sie in Ruhe (vom Nutzer
bestätigt am 26.12.2026). „Zurückschreiben“ gibt sie nicht zurück. Mehr in `PORTAL.md`

## Offene Fragen
- Wo SWAP Force Element und Nummer einer Figur festlegt
- Wie `.igz`-Modelle (Netz, Skelett, Gewichte) aufgebaut sind
- Ob das Spiel zusätzliche Figuren annimmt oder nur Ersatz für vorhandene
- Welche Arena zuerst dran ist (Vorschlag: `pvp_barrens`, ohne Freischaltung)
- Ob das Spiel zusätzliche Objekte und Arenen annimmt
- Wie viel Upload der Gastgeber hat
