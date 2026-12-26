# Omoio Werkstatt: für neue Sitzungen

Zuerst lesen: `werkstatt/doku/STAND.md`. Was möglich ist und was
dafür fehlt: `werkstatt/doku/MACHBARKEIT.md`. Mit dem Nutzer auf Deutsch und ohne
unnötigen Fachjargon sprechen.

## Worum es geht
Skylanders SWAP Force (PS3, BLES01860) erweitern: Arenen, Regeln, Skins und
später eigene Skylander. Das richtige Omoio bleibt der Standard mit den echten
Spielständen. Gebastelt wird in der Omoio Werkstatt.

## Regeln
- Auf dem PC des Nutzers liegt alles zum Projekt **nur** unter
  `C:\Users\marce\Documents\Games\Emulator\Mods`, sauber in Unterordnern.
- Ins richtige Omoio (`%APPDATA%\Omoio`, `%LOCALAPPDATA%\Omoio`) schreibt nur der
  Knopf „Zurückschreiben“, nie eine Sitzung von Hand.
- Nichts aus dem Spiel ins Repo oder ins Projekt: keine `.pak`, `.igz`, `.vvl`,
  `.sky`, keine entpackten Texte, keine Firmware.
- Mods an Kopien prüfen, bevor sie zum Nutzer gehen. Nur sagen, dass etwas im
  Spiel klappt, wenn er es bestätigt hat.
- NefariousTechSupport/igRewrite8 ist eine gute Quelle zum Format, lehnt aber
  Beiträge von KI ab: dort nichts einreichen.
- **Testmods wieder entfernen:** Sobald der Nutzer einen Test als erfolgreich meldet,
  kommt die Mod weg: erst in der Werkstatt ausschalten, dann den Ordner unter `Eigene Mods`
  löschen. Das Gelernte bleibt in der Doku.
- Jede größere Erweiterung (z. B. ein neuer Skylander) bekommt einen eigenen Chat im
  selben Projekt.
- Mods nach `.claude/skills/mod-bauen/SKILL.md` bauen.
- Bestätigte Abläufe als Skill unter `.claude/skills` festhalten, Plan in `STAND.md`.
- Nach jedem Abschnitt `werkstatt/doku/STAND.md` nachführen.

## Code
- `src-tauri/src/werkstatt.rs`: Einrichten, Holen, Zurückschreiben, Mods, mit Test
- `src-tauri/src/werkstatt_kern.rs`: Archive, Disc-Abbild, Mods. Ohne Tauri
- `src-tauri/src/ort.rs`: alle Daten neben der exe in `Daten`
- `src/views/werkstatt.ts`, `src/styles/werkstatt.css`: die Seite
- Neue Befehle müssen in `lib.rs` **und** `src-tauri/permissions/main.toml`
- Portal-Menü (Favoriten, Leerräumen, Tasten): `werkstatt/doku/PORTAL.md`. Neue Befehle
  dafür auch in `src-tauri/permissions/portal.toml`
- Bauen und testen: `werkstatt/bauen.sh testen`
- Setup für Freunde: `werkstatt/setup`, Quellen fürs Einrichten: `src-tauri/src/werkstatt_quellen.rs`,
  Regeln dazu in `werkstatt/doku/SETUP.md`
- Knöpfe im Spiel (Xbox, Nintendo): `werkstatt/knoepfe/bauen.py`, `src/components/modSettingsSheet.ts`,
  Test mit `WERKSTATT_KNOEPFE` in `werkstatt.rs`
- Eigene Figuren: `werkstatt/figuren/<name>` mit README, Mod, Modell und Bildern
- Portal-Menü ohne Spiel ansehen und prüfen: `python3 test/portal/ansehen.py bilder`

## Dateien auf den PC bringen
Über die Claude-Desktop-App, Ordner `Emulator` verbinden. Die exe ist größer als
25 MB, darum erst an den Nutzer senden und dann mit der `file_uuid` ablegen. Die
Werkstatt muss dafür geschlossen sein. Löschen geht von hier aus nicht.
