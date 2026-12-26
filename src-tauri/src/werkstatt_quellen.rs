//! Woher das Einrichten alles nimmt: das Spiel, den Emulator, die
//! Spielstände und die Figuren. Meist liegt das dort, wo Omoio es hinlegt.
//! Sonst wählt man es vor dem Einrichten selbst, und `Daten/quellen.json`
//! merkt es sich, auch für das spätere Holen und Zurückschreiben.

use crate::core::library::{Game, Library};
use crate::core::{files, ps3_image};
use crate::werkstatt::{saves, Orte, SPIEL};
use crate::werkstatt_kern::Ergebnis;
use serde::{Deserialize, Serialize};
use std::fs;
use std::path::{Path, PathBuf};

pub const DATEI: &str = "quellen.json";

#[derive(Debug, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Art {
    Spiel,
    Emulator,
    Spielstaende,
    Figuren,
}

/// Was selbst gewählt wurde.
#[derive(Debug, Default, Serialize, Deserialize)]
#[serde(default)]
pub struct Wahl {
    pub spiel: Option<PathBuf>,
    pub emulator: Option<PathBuf>,
    pub spielstaende: Option<PathBuf>,
    pub figuren: Option<PathBuf>,
}

impl Wahl {
    pub fn lesen(daten: &Path) -> Self {
        fs::read_to_string(daten.join(DATEI)).ok().and_then(|t| serde_json::from_str(&t).ok()).unwrap_or_default()
    }

    fn feld(&mut self, art: Art) -> &mut Option<PathBuf> {
        match art {
            Art::Spiel => &mut self.spiel,
            Art::Emulator => &mut self.emulator,
            Art::Spielstaende => &mut self.spielstaende,
            Art::Figuren => &mut self.figuren,
        }
    }
}

/// Eine Zeile auf der Seite „Werkstatt“.
#[derive(Debug, Serialize)]
pub struct Quelle {
    art: Art,
    pfad: Option<String>,
    /// Reicht das zum Einrichten?
    gut: bool,
    gewaehlt: bool,
    sagt: String,
}

/// Prüft das Spiel, ohne es ganz zu lesen.
fn spiel_geht(spiel: &Game) -> Ergebnis<()> {
    if spiel.title_id != SPIEL {
        return Err(format!("Das ist „{}“ ({}). Die Werkstatt braucht SWAP Force für die PS3 in der europäischen Fassung ({SPIEL}).", spiel.title, spiel.title_id));
    }
    if spiel.path.is_file() {
        let mut bild = fs::File::open(&spiel.path).map_err(|e| format!("Das Disc-Abbild lässt sich nicht öffnen: {e}"))?;
        if ps3_image::encrypted(&mut bild) || ps3_image::encrypted_by_3k3y(&mut bild) {
            return Err("Dieses Disc-Abbild ist verschlüsselt. Die Werkstatt braucht ein unverschlüsseltes oder den Ordner des Spiels.".into());
        }
    } else if !spiel.path.is_dir() {
        return Err(format!("Das Spiel liegt nicht mehr unter {}.", spiel.path.display()));
    }
    Ok(())
}

fn erkennen(pfad: &Path) -> Ergebnis<Game> {
    let spiel = crate::backends::identify(pfad).map_err(|_| "Hier liegt kein Spiel, das die Werkstatt erkennt. Wähle das Disc-Abbild (.iso) oder den Ordner, in dem PS3_GAME liegt.")?;
    spiel_geht(&spiel)?;
    Ok(spiel)
}

/// Das gewählte Spiel, sonst das aus der Bibliothek des richtigen Omoio.
pub fn spiel(orte: &Orte) -> Ergebnis<Game> {
    if let Some(pfad) = &orte.ihr_spiel {
        return erkennen(pfad);
    }
    let spiel = Library::load(&orte.ihr_daten.join("library.json"))
        .find(SPIEL)
        .map_err(|_| format!("In deinem Omoio ist kein SWAP Force für die PS3 ({SPIEL}). Wähle es hier aus."))?;
    spiel_geht(&spiel)?;
    Ok(spiel)
}

/// Der Emulator muss schon laufen können: mit der Firmware, die Omoio ihm gibt.
pub fn emulator_geht(rpcs3: &Path) -> Ergebnis<()> {
    if !rpcs3.join("rpcs3.exe").is_file() {
        return Err("Der PS3-Emulator (RPCS3) fehlt. Installiere ihn in deinem Omoio oder wähle seinen Ordner.".into());
    }
    if !rpcs3.join("dev_flash").join("vsh").join("etc").join("version.txt").is_file() {
        return Err("Dem PS3-Emulator fehlt die Firmware. Installiere sie in deinem Omoio und such dann noch einmal.".into());
    }
    Ok(())
}

fn ordner_in(ordner: &Path) -> impl Iterator<Item = PathBuf> {
    fs::read_dir(ordner).into_iter().flatten().flatten().map(|e| e.path())
}

fn figuren_in(ordner: &Path) -> usize {
    ordner_in(ordner).filter(|p| p.is_file() && p.extension().is_some_and(|x| x.eq_ignore_ascii_case("sky"))).count()
}

/// Ob hier Spielstände von SWAP Force liegen.
fn staende_da(ordner: &Path) -> bool {
    ordner_in(ordner).any(|p| p.is_dir() && p.file_name().is_some_and(|n| n.to_string_lossy().starts_with(SPIEL)))
}

/// Der Ordner `savedata` zu dem, was gewählt wurde: er selbst, einer der
/// Spielstände darin oder ein Ordner darüber bis hinauf zum Emulator.
fn staende_finden(gewaehlt: &Path) -> Ergebnis<PathBuf> {
    let heisst = |p: &Path, name: &str| p.file_name().is_some_and(|n| n.eq_ignore_ascii_case(name));
    let mut wege = vec![gewaehlt.to_path_buf()];
    if gewaehlt.parent().is_some_and(|p| heisst(p, "savedata")) {
        wege.extend(gewaehlt.parent().map(Path::to_path_buf));
    }
    wege.push(gewaehlt.join("savedata"));
    wege.push(gewaehlt.join("00000001").join("savedata"));
    wege.push(gewaehlt.join("home").join("00000001").join("savedata"));
    wege.push(saves(gewaehlt));
    wege.push(saves(&gewaehlt.join("rpcs3")));
    let da = |p: &&PathBuf| staende_da(p) || (p.is_dir() && heisst(p, "savedata"));
    wege.iter().find(da).cloned().ok_or_else(|| "Hier liegen keine Spielstände von SWAP Force. Wähle den Ordner „savedata“ oder den Ordner des Emulators.".into())
}

/// Prüft die Wahl und rückt sie zurecht, wenn der Ordner daneben gemeint war.
fn pruefen(orte: &Orte, art: Art, pfad: &Path) -> Ergebnis<PathBuf> {
    // Aus dem eigenen Ordner zu holen hieße, sich selbst zu kopieren.
    if crate::commands::is_inside(pfad, &orte.basis) {
        return Err("Das liegt in der Werkstatt selbst. Wähle das Original.".into());
    }
    match art {
        Art::Spiel => erkennen(pfad).map(|spiel| spiel.path),
        Art::Emulator => {
            let innen = pfad.join("rpcs3");
            let rpcs3 = if !pfad.join("rpcs3.exe").is_file() && innen.join("rpcs3.exe").is_file() { innen } else { pfad.to_path_buf() };
            emulator_geht(&rpcs3)?;
            Ok(rpcs3)
        }
        Art::Spielstaende => staende_finden(pfad),
        Art::Figuren => {
            let innen = pfad.join("figures");
            match (figuren_in(pfad), figuren_in(&innen)) {
                (0, 0) => Err("In diesem Ordner liegen keine Figuren (.sky).".into()),
                (0, _) => Ok(innen),
                _ => Ok(pfad.to_path_buf()),
            }
        }
    }
}

pub fn waehlen(orte: &Orte, art: Art, pfad: Option<PathBuf>) -> Ergebnis<()> {
    if orte.eingerichtet() {
        return Err("Die Werkstatt ist schon eingerichtet.".into());
    }
    let pfad = pfad.map(|p| pruefen(orte, art, &p)).transpose()?;
    let mut wahl = Wahl::lesen(&orte.daten);
    *wahl.feld(art) = pfad;
    fs::create_dir_all(&orte.daten).map_err(|e| e.to_string())?;
    let text = serde_json::to_string_pretty(&wahl).map_err(|e| e.to_string())?;
    files::replace(&orte.daten.join(DATEI), text).map_err(|e| e.to_string())
}

pub fn zeigen(orte: &Orte) -> Vec<Quelle> {
    let mut wahl = Wahl::lesen(&orte.daten);
    let mut zeile = |art, pfad: Option<&Path>, geht: Ergebnis<String>| Quelle {
        art,
        pfad: pfad.map(|p| p.to_string_lossy().into_owned()),
        gut: geht.is_ok(),
        gewaehlt: wahl.feld(art).is_some(),
        sagt: geht.unwrap_or_else(|fehler| fehler),
    };
    let gefunden = spiel(orte);
    let spielpfad = gefunden.as_ref().ok().map(|s| s.path.clone()).or_else(|| orte.ihr_spiel.clone());
    let figuren = figuren_in(&orte.ihre_figuren);
    vec![
        zeile(Art::Spiel, spielpfad.as_deref(), gefunden.map(|_| "Gefunden".into())),
        zeile(Art::Emulator, orte.ihr_rpcs3.is_dir().then_some(&orte.ihr_rpcs3), emulator_geht(&orte.ihr_rpcs3).map(|()| "Gefunden".into())),
        // Ohne Spielstände und Figuren fängt man einfach neu an.
        zeile(
            Art::Spielstaende,
            orte.ihre_saves.is_dir().then_some(&orte.ihre_saves),
            Ok(if staende_da(&orte.ihre_saves) { "Gefunden" } else { "Keine von SWAP Force gefunden. Du fängst dann neu an." }.into()),
        ),
        zeile(
            Art::Figuren,
            orte.ihre_figuren.is_dir().then_some(&orte.ihre_figuren),
            Ok(match figuren {
                0 => "Keine gefunden. Du kannst später welche anlegen.".into(),
                1 => "1 Figur gefunden".into(),
                n => format!("{n} Figuren gefunden"),
            }),
        ),
    ]
}

/// Ob das richtige Omoio offen ist, wo auch immer es installiert wurde. Die
/// Werkstatt selbst heißt anders.
pub fn omoio_laeuft() -> bool {
    use sysinfo::{ProcessRefreshKind, ProcessesToUpdate, System};
    let mut system = System::new();
    system.refresh_processes_specifics(ProcessesToUpdate::All, true, ProcessRefreshKind::nothing());
    let laeuft = system.processes().values().any(|p| p.name().eq_ignore_ascii_case("omoio.exe"));
    laeuft
}

#[cfg(test)]
mod tests {
    use super::*;

    fn lege(p: PathBuf, b: &[u8]) {
        fs::create_dir_all(p.parent().unwrap()).unwrap();
        fs::write(p, b).unwrap();
    }

    #[test]
    fn findet_was_gemeint_war() {
        let t = std::env::temp_dir().join(format!("werkstatt-quellen-{}", std::process::id()));
        let staende = saves(&t.join("emu"));
        lege(staende.join("BLES01860_X").join("SYS-DATA"), b"x");
        for wahl in ["emu", "emu/dev_hdd0", "emu/dev_hdd0/home", "emu/dev_hdd0/home/00000001", "emu/dev_hdd0/home/00000001/savedata", "emu/dev_hdd0/home/00000001/savedata/BLES01860_X"] {
            assert_eq!(staende_finden(&t.join(wahl)).unwrap(), t.join(wahl).ancestors().find(|a| a.ends_with("savedata")).map_or(staende.clone(), Path::to_path_buf), "{wahl}");
        }
        lege(t.join("anderes/x.txt"), b"x");
        assert!(staende_finden(&t.join("anderes")).is_err());

        lege(t.join("emu/rpcs3.exe"), b"x");
        assert!(emulator_geht(&t.join("emu")).unwrap_err().contains("Firmware"));
        lege(t.join("emu/dev_flash/vsh/etc/version.txt"), b"x");
        assert!(emulator_geht(&t.join("emu")).is_ok());
        fs::remove_dir_all(&t).unwrap();
    }
}
