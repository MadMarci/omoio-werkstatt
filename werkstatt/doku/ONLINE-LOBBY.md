# Online-Lobby mit Link

Stand: 26.12.2026. Wunsch und Plan, **noch nichts gebaut**.

## Wunsch
Raum erstellen, Link in Discord schicken, alle treten bei und drücken „Bereit“. Der
Partyleader startet. Omoio lost aus, zwei kämpfen, die anderen schauen zu.

## Heute (am Code geprüft)
- Eine Sitzung verbindet Gastgeber und **einen** Freund (`src-tauri/src/coop/mod.rs`,
  `host.rs`). Auch `Owner` und `Side` kennen nur diese zwei.
- Ein kurzer Code gilt für einen Freund, 8 Minuten zum Beitreten (`meet/`).
- „Copy code“ gibt es (`src/coop/screen.ts`). Der Nutzer hat den Knopf nicht gefunden.
- Einen Link oder ein eigenes Adress-Schema gibt es nicht. `single-instance` reicht
  Startargumente schon an die laufende Werkstatt weiter, darauf lässt sich aufbauen.
- Der Server `omoio-meet` gehört zum richtigen Omoio. Nicht für unsere Räume verwenden.
- Der Platz von Spieler 2 bleibt belegt, bis das Spiel endet. Laut Code kann deshalb ein
  anderer Freund ohne Neustart einsteigen, mit neuem Code. Nicht ausprobiert.
- Bild geht von PC zu PC, 540p oder 720p, 2 bis 12 Mbit/s je Freund.
- PS3: Der Gastgeber stellt die Figuren für beide auf. Das Duell ist nur auf der Wii U an.

## Schritte
1. **Link für einen Freund.** Eigener Server aus `meet/`. Eine `https`-Seite öffnet die
   Werkstatt, weil Discord eigene Schemata vermutlich nicht anklickbar macht. Der geheime
   Teil des Codes darf den Server nicht erreichen, also hinter `#` in den Link.
2. **Raum für vier.** Namen, „Bereit“, Partyleader, Auslosung, Ergebnis eintragen.
3. **Drei Verbindungen.** Bild einmal erzeugen und verteilen, Controller nur vom
   aktiven Spieler annehmen.
4. **Zwei Gäste gegeneinander.** Auch Spieler 1 aus der Ferne steuern.

## Was wir brauchen
- Cloudflare-Konto des Nutzers. Ob das kostenlose reicht, ist wahrscheinlich
- Upload beim Gastgeber: grob 6 bis 36 Mbit/s für drei Gäste. Wert noch unbekannt
- Dieselbe Fassung der Werkstatt bei allen. Das Spiel braucht nur der Gastgeber
- Einen Umweg-Server für Heimnetze ohne direkte Verbindung. Kann Geld kosten
