#!/usr/bin/env bash
# Baut Omoio-Werkstatt.exe unter Linux (Ubuntu/Debian) und legt das fertige
# Paket nach werkstatt/paket und das Setup für Freunde nach
# werkstatt/paket-setup. Aufruf:
#   werkstatt/bauen.sh          bauen
#   werkstatt/bauen.sh testen   zusätzlich den Gesamttest unter Wine
# Braucht: Rust (rustup), Node 20+, CMake und root oder sudo für apt.
# Die Quellen kommen nur von crates.io, npm, GitHub und den Paketquellen.
set -euo pipefail
cd "$(dirname "$0")/.."
WURZEL=$PWD
sagen() { printf '\n== %s\n' "$*"; }

sagen "Pakete"
fehlt=()
command -v x86_64-w64-mingw32-gcc-posix >/dev/null || fehlt+=(mingw-w64)
command -v nasm >/dev/null || fehlt+=(nasm)
command -v cmake >/dev/null || fehlt+=(cmake)
command -v makensis >/dev/null || fehlt+=(nsis)
if [ "${1:-}" = testen ]; then
  command -v wine >/dev/null || fehlt+=(wine64 wine)
  command -v genisoimage >/dev/null || fehlt+=(genisoimage)
  # Das Setup ist ein 32-Bit-Programm, wie jedes von NSIS.
  if ! dpkg -s wine32:i386 >/dev/null 2>&1; then
    $([ "$(id -u)" = 0 ] || echo sudo) dpkg --add-architecture i386
    fehlt+=(wine32:i386)
  fi
fi
if [ ${#fehlt[@]} -gt 0 ]; then
  SUDO=$([ "$(id -u)" = 0 ] || echo sudo)
  $SUDO apt-get update -q
  $SUDO env DEBIAN_FRONTEND=noninteractive apt-get install -y -q "${fehlt[@]}"
fi

sagen "Rust-Bibliothek für Windows"
# Ohne static.rust-lang.org gibt es das Windows-Ziel nicht fertig. Darum wird
# die Standardbibliothek aus dem Quellcode derselben Version gebaut.
RUST=$(rustc -V | cut -d' ' -f2)
ZIEL=$(rustc --print sysroot)/lib/rustlib/src/rust
if [ ! -f "$ZIEL/library/std/Cargo.toml" ] || [ ! -f "$ZIEL/library/backtrace/Cargo.toml" ]; then
  TMP=$(mktemp -d)
  git clone -q --depth 1 --branch "$RUST" https://github.com/rust-lang/rust.git "$TMP/rust"
  git -C "$TMP/rust" submodule update --init --depth 1 library/backtrace
  mkdir -p "$ZIEL"
  cp -r "$TMP/rust/library" "$ZIEL/"
  rm -rf "$TMP"
fi

sagen "Oberfläche"
[ -d node_modules ] || npm ci --no-audit --no-fund
npx tauri icon werkstatt/symbol/werkstatt-1024.png >/dev/null
npm run build

sagen "Programm (beim ersten Mal etwa 10 bis 30 Minuten)"
export RUSTC_BOOTSTRAP=1
cd src-tauri
# tauri-build sucht hier nach einem Ordner, den neue Cargo-Fassungen nicht
# mehr anlegen, und bricht sonst ab.
AUS=target/x86_64-pc-windows-gnu/release
mkdir -p "$AUS/build/build" target/x86_64-pc-windows-gnu/debug/build/build
cargo build --release --features tauri/custom-protocol
LADER=$(find "${CARGO_HOME:-$HOME/.cargo}/registry/src" -path '*webview2-com-sys*/x64/WebView2Loader.dll' | sort | tail -1)

if [ "${1:-}" = testen ]; then
  sagen "Gesamttest"
  T=$(mktemp -d)
  # Unsere Mods und die Testmods. Ins Paket kommen nur unsere Mods.
  mkdir "$T/mods"
  cp -r "$WURZEL/werkstatt/mods/." "$WURZEL/werkstatt/testmods/." "$T/mods/"
  python3 "$WURZEL/werkstatt/testdaten.py" "$T/disc" "$T/mods"
  genisoimage -quiet -J -joliet-long -r -o "$T/t.iso" "$T/disc"
  cargo test --release --features tauri/custom-protocol --lib --no-run 2>&1 | tee "$T/bau.log"
  EXE=$(grep -oE 'target/[^)]*\.exe' "$T/bau.log" | tail -1)
  cp "$LADER" "$(dirname "$EXE")/"
  # Eine leere Umgebung, weil manche Variablen Wine abstürzen lassen.
  (cd "$(dirname "$EXE")" && env -i HOME="$T" PATH=/usr/bin:/bin WINEDEBUG=-all WINEDLLOVERRIDES=mscoree,mshtml= \
    WERKSTATT_ISO="Z:$T/t.iso" WERKSTATT_MODS="Z:$T/mods" \
    wine "./$(basename "$EXE")" werkstatt --test-threads=1 --nocapture)
  env -i HOME="$T" PATH=/usr/bin:/bin wineserver -w || true
  rm -rf "$T"
fi

sagen "Paket"
P="$WURZEL/werkstatt/paket"
rm -rf "$P"
mkdir -p "$P/Programm" "$P/Eigene Mods"
cp "$AUS/omoio.exe" "$P/Programm/Omoio-Werkstatt.exe"
cp "$LADER" "$P/Programm/"
cp "$WURZEL/LICENSE" "$P/Programm/Lizenz-Omoio.txt"
cp "$WURZEL/werkstatt/paket-LIESMICH.txt" "$P/LIESMICH.txt"
cp -r "$WURZEL/werkstatt/mods/." "$P/Eigene Mods/"
cp -r "$WURZEL/werkstatt/werkzeuge" "$P/Werkzeuge"
cp -r "$WURZEL/werkstatt/doku" "$P/Doku"
du -sh "$P"

sagen "Setup"
S="$WURZEL/werkstatt/paket-setup"
rm -rf "$S"
mkdir -p "$S"
(cd "$WURZEL/werkstatt/setup" && makensis -V2 -INPUTCHARSET UTF8 "-DPAKET=$P" "-DFASSUNG=$(cat FASSUNG)" \
  "-DSYMBOL=$WURZEL/src-tauri/icons/icon.ico" "-DAUS=$S/Omoio-Werkstatt-Setup.exe" setup.nsi)
if [ "${1:-}" = testen ]; then "$WURZEL/werkstatt/setup/testen.sh" "$S/Omoio-Werkstatt-Setup.exe"; fi
echo "Fertig: $P und $S"
