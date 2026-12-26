# Portal-Menü

Das Menü über dem laufenden Spiel. Beschriftung englisch, wie im Original.

## Was wir geändert haben
| Was | Stand |
|---|---|
| Register „Favourites“ neben „Saved“, mit Hinweis, solange es leer ist | im Spiel bestätigt am 26.12.2026 |
| Stern mit View am Controller, F oder F2 am Rechner | im Spiel bestätigt am 26.12.2026 |
| Swapper als Favorit, gemischte Paare und ganze | im Spiel bestätigt am 26.12.2026 |
| Öffnen räumt das Portal leer, LT holt den letzten Skylander zurück | im Spiel bestätigt am 26.12.2026 |
| „Spielstände holen“ lässt die Favoriten in Ruhe | Test grün, exe liegt auf dem PC, vom Nutzer noch nicht bestätigt |

## Wo es steht
- `src/portal.ts`: `buildTabs()` baut die Register, `turnFavourite()`, `favourite()` und
  `favouriteSwapper()` setzen den Stern, `startEmpty()` räumt beim Öffnen leer,
  `renderFoot()` zeichnet die Tastenhilfe
- `src/menu/input.ts`: Tasten. `FAVOURITE` ist View (`Back`). Öffnet View selbst das
  Menü, übernimmt der Druck auf den rechten Stick (`RS`)
- `src-tauri/src/core/figure_notes.rs`: Format von `menu-figures.json`, dazu
  `src-tauri/src/figure_notes.rs` mit den Befehlen
- `src-tauri/src/werkstatt.rs`: `abgleichen()` ist „Spielstände holen“, `FAVORITEN` die
  Ausnahme darin

## Gut zu wissen
- **Belegte Tasten:** A, B, X, Y, LB, RB, LT, RT, Menu, Steuerkreuz und linker Stick.
  Frei bleibt nur der Druck auf den rechten Stick, und auf den linken, wenn nicht Menu
  das Menü öffnet.
- **Neuer Befehl:** in `lib.rs` und in `permissions/main.toml`, fürs Portal-Menü auch in
  `permissions/portal.toml`. Der Test `window_commands` prüft das.
- **Favoriten:** `favourites` nennt Dateien, `favourite_pairs` Nummern `[id, variant]`
  je Hälfte. Das richtige Omoio kennt `favourite_pairs` nicht und wirft es weg, sobald
  es die Datei selbst schreibt.
- **`pairs`** hält nur die zehn neuesten Mischungen. Favoriten sind davon unabhängig.
- **Leerräumen:** nicht in „Game modes“, nicht die Figuren von Online-Freunden. Swapper-
  Hälften gehen direkt nacheinander und zuletzt, sonst holt LT nur eine zurück. Bei zwei
  Spielern am selben PC gehen beide herunter, LT holt nur den letzten.
- **Zu zweit:** Jeder PC hat seine eigene Liste in `Daten`. Zum Weitergeben nur die exe,
  nie `Daten`. Im Online-Koop wählt der Mitspieler im Fenster `visit` aus eigenen
  Figuren, dort gibt es noch keine Favoriten.

## Ansehen und prüfen
- `python3 test/portal/ansehen.py bilder` zeigt das Menü ohne Spiel und Windows, prüft
  das Wichtigste und legt Bilder ab. `FEHLT coop_state` ist dabei normal.
- `werkstatt/bauen.sh testen` lässt nur die Tests mit `werkstatt` im Namen laufen. Für
  die Favoriten die Test-exe (Pfad steht in der Ausgabe) unter Wine mit `figure_notes`
  und `window_commands` starten. `a_renamed_figure_takes_everything_along` schlägt unter
  Wine fehl, weil es Groß- und Kleinschreibung anders behandelt als Windows.

## Ideen
- Favoriten in der Figurenauswahl des Online-Koop zuerst zeigen
- Eigene Listen für zwei Spieler am selben PC
- Beim Öffnen nur einen Skylander herunternehmen, falls es zu zweit stört
