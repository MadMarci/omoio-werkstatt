# Setup für Freunde

`werkstatt/bauen.sh` baut `werkstatt/paket-setup/Omoio-Werkstatt-Setup.exe`, eine Datei von
etwa 10 MB. Die Nummer der Fassung steht in `werkstatt/setup/FASSUNG`, vor jeder neuen
Weitergabe erhöhen. Die Seite „Werkstatt“ zeigt sie neben dem Titel.

## Was es tut
1. Ordner wählen, Vorschlag `%LOCALAPPDATA%\Programs\Omoio Werkstatt`. Abgelehnt werden die
   Ordner des richtigen Omoio, volle fremde Ordner und solche ohne Schreibrecht.
2. Programm, Lizenz und unsere Mods ablegen, Verknüpfung auf Desktop und Startmenü.
3. Die Werkstatt zeigt beim ersten Start, wo sie Spiel, Emulator, Spielstände und Figuren
   gefunden hat. Jede Zeile lässt sich ändern (`Daten/quellen.json`). Dann „Jetzt einrichten“.

Voraussetzung ist das normale Omoio mit Emulator und Firmware. Fehlt es, zeigt die Seite
den Link dorthin. Die Seite steht oben in der Leiste
und unter Settings; „Spielstände holen“ und „Zurückschreiben“ erscheinen erst nach dem
Einrichten. Ohne Omoio zu laufen ist auf später verschoben (Marcel, 26.12.2026).

## Regeln
- Das Setup schreibt und löscht nie in `%LOCALAPPDATA%\Omoio` oder `%APPDATA%\Omoio`.
  `werkstatt/setup/testen.sh` prüft das Byte für Byte und muss vor jeder Weitergabe laufen.
- `src-tauri/installer-hooks.nsh` gehört zum richtigen Omoio: dessen Entfernen räumt genau
  dort auf. **Nie für die Werkstatt benutzen**, also nie `tauri build` mit Installer.
- Aktualisieren heißt: neues Setup über das alte, nichts vorher löschen. `Daten`, `Spiel`,
  `Sicherungen` und fremde Mods bleiben. Läuft die Werkstatt, wartet das Setup. Mit der vorigen
  Setup-Datei als zweiter Angabe prüft `testen.sh` genau diesen Weg.
- Entfernen löscht nur das Programm. Spielkopie und Spielstände der Werkstatt nur mit Haken.
- Die Werkstatt nutzt den Server von Omoio für kurze Codes nicht mehr
  (`SERVER` in `coop/meeting.rs`). Zusammen spielen geht mit den langen Codes.
- `vfs.yml` des Emulators wird nicht mitkopiert: darin kann ein fester Ordner stehen, und die
  Werkstatt schriebe dann in die echten Spielstände.

## Offen
- Die Exe ist nicht signiert, Windows warnt beim ersten Start („Weitere Informationen“,
  „Trotzdem ausführen“).
- WebView2 wird geholt, wenn es fehlt. Der Weg ist noch auf keinem PC erprobt.
