#!/usr/bin/env bash
# Prüft das Setup unter Wine: Installieren, Aktualisieren und Entfernen. Ein
# nachgemachtes echtes Omoio muss dabei Byte für Byte gleich bleiben.
# Aufruf: werkstatt/setup/testen.sh <Omoio-Werkstatt-Setup.exe> [ältere Setup-Datei]
# Mit einer älteren Datei wird erst sie installiert und dann aktualisiert.
set -euo pipefail
SETUP=$(realpath "$1")
T=$(mktemp -d)
aufraeumen() { "${W[@]}" wineserver -k 2>/dev/null || true; rm -rf "$T"; }
W=(env -i HOME="$T" USER=test PATH=/usr/bin:/bin WINEDEBUG=-all WINEDLLOVERRIDES=mscoree,mshtml= DISPLAY="${DISPLAY:-}")
trap aufraeumen EXIT
wine_() { "${W[@]}" wine "$@"; }
sagen() { printf '  ok  %s\n' "$*"; }
schlecht() { printf 'FEHLER: %s\n' "$*" >&2; exit 1; }
muss() { [ -e "$1" ] || schlecht "fehlt: $1"; }
weg() { [ ! -e "$1" ] || schlecht "noch da: $1"; }

wine_ wineboot -i >/dev/null 2>&1; "${W[@]}" wineserver -w
C="$T/.wine/drive_c"; NUTZER="$C/users/test"
LOKAL="$NUTZER/AppData/Local"; ROAMING="$NUTZER/AppData/Roaming"
muss "$LOKAL"

# Das echte Omoio
mkdir -p "$LOKAL/Omoio/rpcs3/dev_hdd0/home/00000001/savedata/BLES01860_X" "$ROAMING/Omoio/figures" "$LOKAL/Omoio/leer"
echo echt > "$LOKAL/Omoio/omoio.exe"; echo emu > "$LOKAL/Omoio/rpcs3/rpcs3.exe"
echo stand > "$LOKAL/Omoio/rpcs3/dev_hdd0/home/00000001/savedata/BLES01860_X/SYS-DATA"
echo figur > "$ROAMING/Omoio/figures/Chop Chop.sky"; echo '{}' > "$ROAMING/Omoio/library.json"
abdruck() { (cd "$NUTZER/AppData" && find Local/Omoio Roaming/Omoio -printf '%p %T@\n' | sort; find Local/Omoio Roaming/Omoio -type f -exec sha256sum {} + | sort) | sha256sum; }
VORHER=$(abdruck)

# /D= darf nicht in Anführungszeichen stehen, auch nicht bei Leerzeichen.
# Das gelingt nur aus einer Batchdatei.
cp "${2:-$SETUP}" "$C/setup.exe"
installiere() {
  printf 'start /wait C:\\setup.exe /S /D=%s\r\nexit %%errorlevel%%\r\n' "$1" > "$C/los.bat"
  local e=0; wine_ cmd /c 'C:\los.bat' >/dev/null || e=$?; "${W[@]}" wineserver -w; return $e
}
# Das Entfernen läuft als Kopie weiter. Mit _?= wartet der Aufruf, dafür
# bleibt Entfernen.exe selbst liegen.
entferne() { local o=$1; shift; wine_ "$o\\Programm\\Entfernen.exe" /S "$@" || true; "${W[@]}" wineserver -w; }

Z='C:\Test\Omoio Werkstatt'; O="$C/Test/Omoio Werkstatt"
installiere "$Z"
muss "$O/Programm/Omoio-Werkstatt.exe"; muss "$O/Programm/WebView2Loader.dll"; muss "$O/Eigene Mods/01 Rotes Hauptmenue/mod.json"
muss "$O/LIESMICH.txt"; muss "$O/Programm/Lizenz-Omoio.txt"
DESKTOP=$(find "$NUTZER" -name 'Omoio Werkstatt.lnk' | grep -i desktop || true); [ -n "$DESKTOP" ] || schlecht "keine Verknüpfung auf dem Desktop"
strings -el "$DESKTOP" | grep -q 'Omoio-Werkstatt.exe' || strings "$DESKTOP" | grep -q 'Omoio-Werkstatt.exe' || schlecht "Verknüpfung zeigt woandershin"
sagen "installiert, Verknüpfung liegt auf dem Desktop"

mkdir -p "$O/Programm/Daten/figures" "$O/Programm/Daten/rpcs3" "$O/Spiel/SWAP Force" "$O/Spiel/Originale" "$O/Sicherungen/a" "$O/Eigene Mods/99 Meine"
for f in "Programm/Daten/figures/A.sky" "Programm/Daten/rpcs3/rpcs3.exe" "Spiel/SWAP Force/x" "Spiel/Originale/x" "Spiel/spiel-fertig.txt" "Sicherungen/a/x" "Eigene Mods/99 Meine/mod.json" "Programm/Daten/werkstatt.json" "Programm/Daten/menu-figures.json" "Programm/Daten/quellen.json" "Programm/Daten/settings.json"; do echo mein > "$O/$f"; done
INNEN=$(cd "$O" && find Programm/Daten Spiel Sicherungen "Eigene Mods/99 Meine" -type f -exec sha256sum {} + | sort)
echo alt > "$O/Programm/WebView2Loader.dll"
cp "$O/Programm/Omoio-Werkstatt.exe" "$T/alt.exe"
cp "$SETUP" "$C/setup.exe"

# Läuft die Werkstatt noch, darf nichts ersetzt werden. Ein Programm, das
# auf Eingaben wartet, steht hier für sie.
cp "$C/windows/system32/cmd.exe" "$O/Programm/Omoio-Werkstatt.exe"
sleep 25 | wine_ "$Z\\Programm\\Omoio-Werkstatt.exe" /k >/dev/null 2>&1 &
sleep 3
if wine_ cmd /c 'C:\los.bat' >/dev/null; then schlecht "hat eine laufende Werkstatt ersetzt"; fi
cmp -s "$C/windows/system32/cmd.exe" "$O/Programm/Omoio-Werkstatt.exe" || schlecht "eine laufende Werkstatt wurde angefasst"
[ "$(cat "$O/Programm/WebView2Loader.dll")" = alt ] || schlecht "bei laufender Werkstatt halb ersetzt"
"${W[@]}" wineserver -k || true; wait || true
sagen "eine laufende Werkstatt wird nicht angetastet"

installiere "$Z"
[ "$INNEN" = "$(cd "$O" && find Programm/Daten Spiel Sicherungen "Eigene Mods/99 Meine" -type f -exec sha256sum {} + | sort)" ] || schlecht "beim Aktualisieren wurde etwas Eigenes verändert"
if [ -n "${2:-}" ]; then ! cmp -s "$T/alt.exe" "$O/Programm/Omoio-Werkstatt.exe" || schlecht "das Programm ist noch das alte"; fi
! cmp -s <(echo alt) "$O/Programm/WebView2Loader.dll" || schlecht "nicht aktualisiert"
for f in "Programm/Daten/figures/A.sky" "Spiel/SWAP Force/x" "Spiel/spiel-fertig.txt" "Sicherungen/a/x" "Eigene Mods/99 Meine/mod.json"; do [ "$(cat "$O/$f")" = mein ] || schlecht "beim Aktualisieren geändert: $f"; done
sagen "Aktualisieren lässt Spielstände, Spiel und eigene Mods stehen"

for schlimm in "C:\\users\\test\\AppData\\Local\\Omoio" "C:\\users\\test\\AppData\\Roaming\\Omoio\\figures" "C:\\USERS\\test\\appdata\\local\\OMOIO\\neu"; do
  if installiere "$schlimm"; then schlecht "ließ sich nach $schlimm installieren"; fi
done
mkdir -p "$C/Voll"; echo x > "$C/Voll/wichtig.txt"
if installiere 'C:\Voll'; then schlecht "ließ sich in einen vollen Ordner installieren"; fi
[ "$(ls "$C/Voll")" = wichtig.txt ] || schlecht "voller Ordner wurde verändert"
sagen "der Ordner des echten Omoio und volle Ordner werden abgelehnt"

entferne "$Z"
weg "$O/Programm/Omoio-Werkstatt.exe"; weg "$DESKTOP"
for f in "Programm/Daten/figures/A.sky" "Spiel/SWAP Force/x" "Sicherungen/a/x" "Eigene Mods/99 Meine/mod.json"; do muss "$O/$f"; done
sagen "Entfernen ohne Haken behält Spielstände, Sicherungen, Spiel und eigene Mods"

installiere "$Z"; entferne "$Z" /SPIEL /DATEN
weg "$O/Spiel"; weg "$O/Programm"; weg "$O/Sicherungen"; muss "$O/Eigene Mods/99 Meine/mod.json"
sagen "Entfernen mit beiden Haken löscht nur die Werkstatt"

[ "$VORHER" = "$(abdruck)" ] || schlecht "das echte Omoio wurde verändert"
sagen "das echte Omoio ist Byte für Byte gleich"
