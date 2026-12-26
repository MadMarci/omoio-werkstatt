# Was möglich ist und was wir dafür brauchen

Stand: 26.12.2026. Überblick für neue Sitzungen. Einzelheiten: `SPIELDATEIEN.md`
(Dateien), `HAUPTPROGRAMM.md` (Programmcode), `ONLINE-LOBBY.md` (Online).

**Nichts hiervon ist beauftragt.** Vor dem Bauen den Nutzer fragen, womit es losgeht.

- **bestätigt**: vom Nutzer im Spiel gesehen
- **geprüft**: in Dateien, Code oder Quelle gesehen
- **wahrscheinlich**: Bausteine sind da, nicht ausprobiert
- **Vermutung**: plausibel, ohne Beleg

## Vorgaben des Nutzers
- Gespielt wird **immer online**, nie zu viert an einem PC. Online hat Priorität.
- Ziel: Lobby für vier mit Beitritt per Link, Partyleader startet, Turnier auf einer
  umgebauten Arena.
- Fehlen Werkzeuge, dürfen sie installiert werden.

## Arenen
| Vorhaben | Möglich | Aufwand | Was wir brauchen | Sicherheit |
|---|---|---|---|---|
| Hindernisse und Fallen versetzen | ja | klein | nichts | bestätigt |
| Gesperrte Arenen öffnen | ja | klein | nichts | bestätigt |
| Sprungfelder und Teleporter versetzen, Kraft ändern | ja | klein | Test | wahrscheinlich |
| Boni: Ort, Abstand, Dauer | ja | klein | Test | wahrscheinlich |
| Survival-Wellen: Anzahl, Tempo | ja | mittel | Test | wahrscheinlich |
| Zusätzliche Objekte, Modell liegt schon in der Arena | ja | mittel | Test, ob das Spiel neue Einträge annimmt | wahrscheinlich |
| Bausteine aus anderen Arenen | teilweise | mittel | Dateien ins Archiv und in die Paketliste | Vermutung |
| Arena mit Plattformen vergrößern | teilweise | mittel | Kamera, Todeszonen, Laufwege anpassen | Vermutung |
| Arena als zusätzlicher Eintrag statt Ersatz | offen | mittel | Versuch mit `zoneinfo`, `maplisting`, `arena_selection.igz` | Vermutung |
| Story-Level als Arena | offen | groß | zwei Startplätze und Kampf-Bausteine einbauen | Vermutung |
| Komplett neue Map | derzeit nein | groß | Schreibwerkzeug für Modelle (`.igz`) und Kollision (`.hkx`, Havok 2012.1) | geprüft |

## Regeln
| Vorhaben | Möglich | Aufwand | Was wir brauchen | Sicherheit |
|---|---|---|---|---|
| Leben 1, 3, 5, 7, 9, Essen, Boni, Fairer Kampf | steht im Spielmenü | keiner | nichts | geprüft |
| Lebenspunkte im Kampf (85, 100, 115 je Klasse) | ja | klein | Test | wahrscheinlich |
| Rückstoß bei Ring Out | ja | klein | Test | wahrscheinlich |
| Rundenzeit | teilweise | mittel | Timer mit Todeszone oder Patch | Vermutung |
| Eigene Siegregeln | offen | groß | Patch im Hauptprogramm | Vermutung |

## Mehr Spieler und Online
| Vorhaben | Möglich | Aufwand | Was wir brauchen | Sicherheit |
|---|---|---|---|---|
| 3 oder 4 eigene Kämpfer gleichzeitig | lohnt sich nicht | sehr groß | siehe `HAUPTPROGRAMM.md` | Aufbau geprüft |
| 4 Leute steuern 2 Skylander | ja | mittel | Omoio legt zwei Controller zusammen | wahrscheinlich |
| Einladung per Link statt Code | ja | mittel | eigener Server, Seite zum Öffnen | wahrscheinlich |
| Lobby für vier mit Turnierbaum | ja | groß | Räume auf dem Server | wahrscheinlich |
| Alle vier dauerhaft verbunden | ja | groß | Umbau von Verbindung, Bild, Controller | wahrscheinlich |
| Zwei Gäste gegeneinander | ja | mittel bis groß | auch Spieler 1 aus der Ferne steuern | wahrscheinlich |
| Zuschauen über Discord | ja | keiner | nichts | nicht ausprobiert |
| Duell auf der PS3 | ja | klein bis mittel | eine Zeile in `core/coop/shown.rs`, dann Leihfiguren auf RPCS3 testen | geprüft, dass es aus ist |
| Sieger automatisch erkennen | offen | groß | Bild oder Speicher auslesen | Vermutung |

Turnier mit 4 Spielern: K.-o. 3 Kämpfe, mit Platz 3 sind es 4, jeder gegen jeden 6.
Mit 10 Spielern: 9, zwei Gruppen mit Halbfinale und Finale 23, jeder gegen jeden 45.

## Andere Teile
Spyro's Adventure, Giants und SWAP Force: Kämpfe zu zweit. Trap Team: kein Kampf
gegeneinander. SuperChargers und Imaginators: Rennen, zu zweit am Bildschirm. Ein
Turnier über mehrere Teile geht, wenn die Turnierseite steht.

## Vorgeschlagene Reihenfolge
1. Link statt Code für einen Freund
2. Lobby für vier mit Namen, „Bereit“ und Turnierbaum
3. Alle vier gleichzeitig verbinden, zwei Gäste gegeneinander
4. Turnier-Arena aus einer vorhandenen Arena. Die Mod braucht nur der Gastgeber

## Was der Nutzer beisteuern muss
- Ein Cloudflare-Konto für den eigenen Server
- Den Upload des Gastgebers messen
- Tests im Spiel, für Battle mit zweitem Spieler
