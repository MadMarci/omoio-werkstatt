//! Die Werkstatt: ein zweites Omoio zum Basteln, neben dem richtigen. Es hat
//! eigene Daten und einen eigenen Emulator. Ins richtige Omoio schreibt nur
//! `zurueckschreiben`, auf Knopfdruck, und sichert dort vorher alles.
//!
//! Die exe und ihre Daten liegen in `Programm`. Daneben liegen `Eigene Mods`,
//! `Spiel` (das entpackte SWAP Force und unter `Originale` jede von einem Mod
//! geänderte Datei, wie sie war) und `Sicherungen` (Spielstände der
//! Werkstatt, bevor neue geholt wurden).

use crate::backends::{processes, rpcs3};
use crate::core::library::{Game, Library};
use crate::core::{console::Console, files};
use crate::session::Session;
use crate::werkstatt_kern::{self as kern, Ergebnis, Spiel};
use crate::werkstatt_quellen::{self as quellen, Art, Quelle, Wahl};
use serde::{Deserialize, Serialize};
use sha2::{Digest, Sha256};
use std::collections::BTreeMap;
use std::fs;
use std::path::{Path, PathBuf};
use std::sync::Mutex;
use std::time::{Instant, SystemTime, UNIX_EPOCH};
use tauri::{AppHandle, Emitter, Manager};

pub(crate) const SPIEL: &str = "BLES01860";
const FERTIG: &str = "spiel-fertig.txt";
/// Was nach dem Auspacken frei bleiben soll.
const LUFT: u64 = 2 << 30;

/// Es läuft immer nur eine Arbeit.
static ARBEIT: Mutex<()> = Mutex::new(());

pub(crate) struct Orte {
    /// Das richtige Omoio, nur zum Lesen: sein Emulator, dessen Spielstände,
    /// die Figuren und der Ordner mit der Bibliothek. Die ersten drei kann
    /// man vor dem Einrichten selbst wählen (`werkstatt_quellen`).
    pub(crate) ihr_rpcs3: PathBuf,
    pub(crate) ihre_saves: PathBuf,
    pub(crate) ihre_figuren: PathBuf,
    pub(crate) ihr_daten: PathBuf,
    lokal: PathBuf,
    pub(crate) daten: PathBuf,
    pub(crate) basis: PathBuf,
    /// Das selbst gewählte Spiel. Sonst gilt das aus der Bibliothek.
    pub(crate) ihr_spiel: Option<PathBuf>,
}

impl Orte {
    fn neu(app: &AppHandle) -> Ergebnis<Self> {
        let lokal = app.path().local_data_dir().map_err(|e| e.to_string())?;
        let daten = app.path().data_dir().map_err(|e| e.to_string())?;
        let programm = crate::ort::basis().map_err(|e| e.to_string())?;
        let basis = programm.parent().ok_or("Der Ordner der Werkstatt fehlt.")?.to_path_buf();
        Ok(Self::aus(&lokal.join("Omoio"), daten.join("Omoio"), programm.join(crate::ort::DATEN), basis))
    }

    /// Mit dem, was selbst gewählt wurde, und sonst dem Üblichen.
    fn aus(ihr_lokal: &Path, ihr_daten: PathBuf, daten: PathBuf, basis: PathBuf) -> Self {
        let wahl = Wahl::lesen(&daten);
        let ihr_rpcs3 = wahl.emulator.unwrap_or_else(|| ihr_lokal.join("rpcs3"));
        Self {
            ihre_saves: wahl.spielstaende.unwrap_or_else(|| saves(&ihr_rpcs3)),
            ihre_figuren: wahl.figuren.unwrap_or_else(|| ihr_daten.join("figures")),
            ihr_spiel: wahl.spiel,
            ihr_rpcs3,
            ihr_daten,
            lokal: daten.clone(),
            daten,
            basis,
        }
    }

    fn unsere_saves(&self) -> PathBuf {
        saves(&self.lokal.join("rpcs3"))
    }

    fn spielordner(&self) -> PathBuf {
        self.basis.join("Spiel").join("SWAP Force")
    }

    fn spiel(&self) -> Spiel {
        Spiel { ordner: self.spielordner(), originale: self.basis.join("Spiel").join("Originale") }
    }

    fn mods(&self) -> PathBuf {
        self.basis.join("Eigene Mods")
    }

    fn merkzettel(&self) -> PathBuf {
        self.daten.join("werkstatt.json")
    }

    pub(crate) fn eingerichtet(&self) -> bool {
        self.lokal.join("rpcs3").join("rpcs3.exe").is_file() && self.basis.join("Spiel").join(FERTIG).is_file()
    }
}

/// Welche Knöpfe SWAP Force im Spiel zeigt. Nur die Bilder, nicht die Belegung.
#[derive(Debug, Default, Clone, Copy, PartialEq, Eq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Knoepfe {
    /// Wie auf der Disc.
    #[default]
    Playstation,
    Xbox,
    Nintendo,
}

impl Knoepfe {
    /// Was dafür ins Spiel kommt, gebaut von `werkstatt/knoepfe/bauen.py`.
    fn packung(self) -> Option<&'static [u8]> {
        match self {
            Knoepfe::Playstation => None,
            Knoepfe::Xbox => Some(include_bytes!("knoepfe/xbox.bin")),
            Knoepfe::Nintendo => Some(include_bytes!("knoepfe/nintendo.bin")),
        }
    }
}

#[derive(Debug, Default, Serialize, Deserialize)]
#[serde(default)]
struct Merkzettel {
    aktiv: Vec<String>,
    knoepfe: Knoepfe,
    abgleich: Option<u64>,
    zurueck: Option<u64>,
    /// Der Abdruck jedes Spielstands und jeder Figur, als beide Seiten
    /// zuletzt gleich waren.
    gemeinsam: BTreeMap<String, String>,
}

impl Merkzettel {
    fn lesen(orte: &Orte) -> Self {
        fs::read_to_string(orte.merkzettel()).ok().and_then(|t| serde_json::from_str(&t).ok()).unwrap_or_default()
    }

    fn schreiben(&self, orte: &Orte) -> Ergebnis<()> {
        fs::create_dir_all(&orte.daten).map_err(|e| e.to_string())?;
        let text = serde_json::to_string_pretty(self).map_err(|e| e.to_string())?;
        files::replace(&orte.merkzettel(), text).map_err(|e| e.to_string())
    }
}

#[derive(Debug, Serialize)]
pub struct ModStand {
    id: String,
    name: String,
    beschreibung: String,
    an: bool,
    fehler: Option<String>,
}

#[derive(Debug, Serialize)]
pub struct Stand {
    eingerichtet: bool,
    omoio_da: bool,
    abgleich: Option<u64>,
    zurueck: Option<u64>,
    /// Wie viel in der Werkstatt neuer ist als im richtigen Omoio.
    offen: usize,
    ordner: String,
    /// Woher das Einrichten alles nimmt. Danach leer.
    quellen: Vec<Quelle>,
    knoepfe: Knoepfe,
    mods: Vec<ModStand>,
}

fn stand(orte: &Orte) -> Stand {
    let zettel = Merkzettel::lesen(orte);
    let mut mods: Vec<ModStand> = fs::read_dir(orte.mods())
        .into_iter()
        .flatten()
        .flatten()
        .filter(|e| e.path().is_dir())
        .map(|e| {
            let id = e.file_name().to_string_lossy().into_owned();
            let an = zettel.aktiv.contains(&id);
            match kern::mod_lesen(&e.path()) {
                Ok(m) => ModStand { an, id, name: m.name, beschreibung: m.beschreibung, fehler: None },
                Err(fehler) => ModStand { an, name: id.clone(), id, beschreibung: String::new(), fehler: Some(fehler) },
            }
        })
        .collect();
    mods.sort_by(|a, b| a.id.cmp(&b.id));
    Stand {
        eingerichtet: orte.eingerichtet(),
        omoio_da: orte.ihr_daten.join("library.json").is_file(),
        abgleich: zettel.abgleich,
        zurueck: zettel.zurueck,
        offen: if orte.eingerichtet() { vergleichen(orte, &zettel).iter().filter(|s| s.wir_neu).count() } else { 0 },
        ordner: orte.basis.to_string_lossy().into_owned(),
        quellen: if orte.eingerichtet() { Vec::new() } else { quellen::zeigen(orte) },
        knoepfe: zettel.knoepfe,
        mods,
    }
}

fn jetzt() -> u64 {
    SystemTime::now().duration_since(UNIX_EPOCH).map_or(0, |d| d.as_secs())
}

/// Eigene und fremde Emulatoren müssen zu sein: ein laufendes Spiel schreibt
/// gerade an dem, was kopiert würde.
fn nichts_laeuft(app: &AppHandle, orte: &Orte) -> Ergebnis<()> {
    if app.state::<Session>().playing().is_some() || processes::running(&orte.lokal.join("rpcs3").join("rpcs3.exe")) {
        return Err("Beende erst das Spiel in der Werkstatt.".into());
    }
    if processes::running(&orte.ihr_rpcs3.join("rpcs3.exe")) {
        return Err("Beende erst das Spiel im richtigen Omoio.".into());
    }
    Ok(())
}

type Sagen<'a> = &'a dyn Fn(serde_json::Value);

struct Melder<'a> {
    sagen: Sagen<'a>,
    was: &'static str,
    fertig: u64,
    gesamt: u64,
    zuletzt: Instant,
}

impl<'a> Melder<'a> {
    fn neu(sagen: Sagen<'a>, was: &'static str, gesamt: u64) -> Self {
        let m = Self { sagen, was, fertig: 0, gesamt, zuletzt: Instant::now() };
        m.senden();
        m
    }

    fn senden(&self) {
        (self.sagen)(serde_json::json!({ "was": self.was, "fertig": self.fertig, "gesamt": self.gesamt }));
    }

    fn dazu(&mut self, n: u64) {
        self.fertig += n;
        if self.zuletzt.elapsed().as_millis() > 200 {
            self.zuletzt = Instant::now();
            self.senden();
        }
    }
}

/// Ein Spielstand (ein Ordner) oder eine Figur (eine Datei) auf beiden Seiten.
struct Stueck {
    /// `save/<Ordner>` oder `figur/<Datei>`.
    id: String,
    ihres: PathBuf,
    unseres: PathBuf,
    ihr_abdruck: Option<String>,
    unser_abdruck: Option<String>,
    /// Seit beide gleich waren, hat sich hier etwas getan.
    wir_neu: bool,
    ihr_neu: bool,
}

impl Stueck {
    fn name(&self) -> String {
        let name = self.id.split_once('/').map_or(self.id.as_str(), |(_, n)| n);
        name.strip_suffix(".sky").unwrap_or(name).to_string()
    }

    fn ist_save(&self) -> bool {
        self.id.starts_with("save/")
    }
}

pub(crate) fn saves(rpcs3: &Path) -> PathBuf {
    rpcs3.join("dev_hdd0").join("home").join("00000001").join("savedata")
}

/// Der Abdruck einer Datei oder eines ganzen Ordners, und wann zuletzt etwas
/// darin geändert wurde.
fn abdruck_von(pfad: &Path) -> Option<(String, u64)> {
    let wege = if pfad.is_dir() { kern::dateien(pfad) } else { vec![PathBuf::new()] };
    let (mut summe, mut zuletzt) = (Sha256::new(), 0);
    for weg in wege {
        let datei = if weg.as_os_str().is_empty() { pfad.to_path_buf() } else { pfad.join(&weg) };
        let inhalt = fs::read(&datei).ok()?;
        summe.update(weg.to_string_lossy().to_lowercase().as_bytes());
        summe.update((inhalt.len() as u64).to_le_bytes());
        summe.update(&inhalt);
        let wann = fs::metadata(&datei).ok()?.modified().ok()?;
        zuletzt = zuletzt.max(wann.duration_since(UNIX_EPOCH).map_or(0, |d| d.as_secs()));
    }
    Some((summe.finalize().iter().map(|b| format!("{b:02x}")).collect(), zuletzt))
}

fn vergleichen(orte: &Orte, zettel: &Merkzettel) -> Vec<Stueck> {
    let mut alle: BTreeMap<String, (PathBuf, PathBuf)> = BTreeMap::new();
    let (unsere_saves, unsere_figuren) = (orte.unsere_saves(), orte.daten.join("figures"));
    let seiten = [(&orte.ihre_saves, &orte.ihre_figuren), (&unsere_saves, &unsere_figuren)];
    for (spielstaende, figuren) in seiten {
        for (art, ordner) in [("save", spielstaende), ("figur", figuren)] {
            for e in fs::read_dir(ordner).into_iter().flatten().flatten() {
                let name = e.file_name().to_string_lossy().into_owned();
                let passt = if art == "save" { e.path().is_dir() } else { name.to_lowercase().ends_with(".sky") && e.path().is_file() };
                if passt {
                    let paar = if art == "save" {
                        (orte.ihre_saves.join(&name), unsere_saves.join(&name))
                    } else {
                        (orte.ihre_figuren.join(&name), unsere_figuren.join(&name))
                    };
                    alle.insert(format!("{art}/{name}"), paar);
                }
            }
        }
    }
    alle.into_iter()
        .map(|(id, (ihres, unseres))| {
            let (ihr, wir) = (abdruck_von(&ihres), abdruck_von(&unseres));
            let gleich = ihr.is_some() && ihr.as_ref().map(|i| &i.0) == wir.as_ref().map(|w| &w.0);
            // Ohne gemerkten Abdruck, wie nach der ersten Fassung der
            // Werkstatt, sagt die Zeit, was seit dem Holen geändert wurde.
            // Was es nur auf einer Seite gibt und nie gemeinsam war, ist neu.
            let neu = |seite: &Option<(String, u64)>, andere: &Option<(String, u64)>| match (seite, zettel.gemeinsam.get(&id)) {
                (Some((abdruck, _)), Some(damals)) => abdruck != damals,
                (Some((_, wann)), None) => andere.is_none() || zettel.abgleich.is_none_or(|a| *wann >= a),
                (None, _) => false,
            };
            let (wir_neu, ihr_neu) = (!gleich && neu(&wir, &ihr), !gleich && neu(&ihr, &wir));
            Stueck { ihr_abdruck: ihr.map(|i| i.0), unser_abdruck: wir.map(|w| w.0), wir_neu, ihr_neu, id, ihres, unseres }
        })
        .collect()
}

/// Ein Ordner unter `Sicherungen`, den es noch nicht gibt. `zeit` kommt von
/// der Oberfläche, die die Uhrzeit am Ort kennt.
fn sicherungsordner(orte: &Orte, zeit: &str, was: &str) -> PathBuf {
    let zeit: String = zeit.chars().filter(|c| c.is_ascii_alphanumeric() || matches!(c, '-' | ' ' | '_')).take(30).collect();
    let zeit = if zeit.trim().is_empty() { jetzt().to_string() } else { zeit.trim().to_string() };
    let oben = orte.basis.join("Sicherungen");
    (1..).map(|n| oben.join(if n == 1 { format!("{zeit} {was}") } else { format!("{zeit} {was} ({n})") })).find(|o| !o.exists()).unwrap_or(oben)
}

fn sichern(savedata: &Path, figuren: &Path, daten: &Path, nach: &Path) -> Ergebnis<()> {
    if savedata.is_dir() {
        kern::ordner_kopieren(savedata, &nach.join("savedata"), &|_| false, &mut |_| {})?;
    }
    if figuren.is_dir() {
        kern::ordner_kopieren(figuren, &nach.join("figures"), &|w| w.starts_with("backups"), &mut |_| {})?;
    }
    for liste in LISTEN {
        if daten.join(liste).is_file() {
            kern::datei_kopieren(&daten.join(liste), &nach.join(liste))?;
        }
    }
    Ok(())
}

/// Was Omoio zu den Figuren aufschreibt, nach ihrem Dateinamen.
const LISTEN: [&str; 2] = ["figure-games.json", "made-figures.json"];

/// Die Favoriten und Swapper-Paare. Sie gehören dem, der an diesem PC spielt:
/// Beim Einrichten kommen sie mit, danach rührt das Holen sie nicht mehr an.
const FAVORITEN: &str = "menu-figures.json";

/// Holt die PS3-Spielstände und die Figuren aus dem richtigen Omoio. Was die
/// Werkstatt vorher hatte, kommt nach `Sicherungen`.
fn abgleichen(sagen: Sagen, orte: &Orte, zeit: &str) -> Ergebnis<()> {
    let mut zettel = Merkzettel::lesen(orte);
    let stuecke = vergleichen(orte, &zettel);
    let mut m = Melder::neu(sagen, "Spielstände holen", kern::ordner_groesse(&orte.ihre_saves) + kern::ordner_groesse(&orte.ihre_figuren));
    if stuecke.iter().any(|s| s.unser_abdruck.is_some()) {
        sichern(&orte.unsere_saves(), &orte.daten.join("figures"), &orte.daten, &sicherungsordner(orte, zeit, "Werkstatt vor dem Holen"))?;
    }
    for s in &stuecke {
        let Some(abdruck) = &s.ihr_abdruck else { continue };
        if s.unser_abdruck.as_ref() != Some(abdruck) {
            if s.ist_save() {
                kern::ordner_tauschen(&s.ihres, &s.unseres, &mut |n| m.dazu(n))?;
            } else {
                kern::datei_kopieren(&s.ihres, &s.unseres)?;
            }
        }
        zettel.gemeinsam.insert(s.id.clone(), abdruck.clone());
    }
    for liste in LISTEN.into_iter().chain([FAVORITEN]) {
        let (von, nach) = (orte.ihr_daten.join(liste), orte.daten.join(liste));
        if von.is_file() && !(liste == FAVORITEN && nach.exists()) {
            kern::datei_kopieren(&von, &nach)?;
        }
    }
    zettel.abgleich = Some(jetzt());
    zettel.schreiben(orte)
}

/// Was mit einem Stück geschieht, an dem auf beiden Seiten gespielt wurde.
#[derive(Debug, Clone, Copy, PartialEq, Eq, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Beide {
    /// Nichts schreiben und erst sagen, welche es sind.
    Fragen,
    /// Diese im richtigen Omoio lassen, wie sie sind.
    Lassen,
    /// Auch diese mit dem Stand der Werkstatt ersetzen.
    Ersetzen,
}

#[derive(Debug, Default, Serialize)]
pub struct Zurueck {
    geschrieben: Vec<String>,
    /// Beide Seiten neuer. Bei `Fragen` heißt das: nichts wurde geschrieben.
    beide: Vec<String>,
}

/// Nimmt aus unserer Liste die Einträge zu `figuren` in ihre auf.
fn liste_ergaenzen(orte: &Orte, liste: &str, figuren: &[String]) -> Ergebnis<()> {
    type Liste = serde_json::Map<String, serde_json::Value>;
    let lesen = |pfad: &Path| -> Ergebnis<Liste> {
        match fs::read_to_string(pfad) {
            Ok(text) => serde_json::from_str(&text).map_err(|e| format!("{}: {e}", pfad.display())),
            Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(Liste::new()),
            Err(e) => Err(format!("{}: {e}", pfad.display())),
        }
    };
    let (unsere, ziel) = (lesen(&orte.daten.join(liste))?, orte.ihr_daten.join(liste));
    let mut ihre = lesen(&ziel)?;
    let vorher = ihre.clone();
    for name in figuren {
        if let Some(wert) = unsere.get(name) {
            ihre.insert(name.clone(), wert.clone());
        }
    }
    if ihre == vorher {
        return Ok(());
    }
    files::replace(&ziel, serde_json::to_string(&ihre).map_err(|e| e.to_string())?).map_err(|e| format!("{}: {e}", ziel.display()))
}

/// Schreibt, was in der Werkstatt neuer ist, ins richtige Omoio. Dessen
/// Stand kommt vorher ganz nach `Sicherungen`. Gelöscht wird dort nie etwas.
fn zurueckschreiben(sagen: Sagen, orte: &Orte, zeit: &str, beide: Beide) -> Ergebnis<Zurueck> {
    if !orte.eingerichtet() || !orte.ihr_daten.is_dir() {
        return Err("Das richtige Omoio wurde nicht gefunden.".into());
    }
    let mut zettel = Merkzettel::lesen(orte);
    let alle = vergleichen(orte, &zettel);
    for s in alle.iter().filter(|s| s.ihr_abdruck.is_some() && s.ihr_abdruck == s.unser_abdruck) {
        zettel.gemeinsam.insert(s.id.clone(), s.unser_abdruck.clone().unwrap_or_default());
    }
    let neue: Vec<Stueck> = alle.into_iter().filter(|s| s.wir_neu).collect();
    let mut ergebnis = Zurueck { beide: neue.iter().filter(|s| s.ihr_neu).map(Stueck::name).collect(), ..Default::default() };
    if beide == Beide::Fragen && !ergebnis.beide.is_empty() {
        return Ok(ergebnis);
    }
    let schreiben: Vec<&Stueck> = neue.iter().filter(|s| !s.ihr_neu || beide == Beide::Ersetzen).collect();
    if schreiben.is_empty() {
        return Ok(ergebnis);
    }
    let mut m = Melder::neu(sagen, "Spielstände zurückschreiben", schreiben.len() as u64);
    sichern(&orte.ihre_saves, &orte.ihre_figuren, &orte.ihr_daten, &sicherungsordner(orte, zeit, "Omoio vor dem Zurueckschreiben"))?;
    let mut figuren = Vec::new();
    for s in schreiben {
        if s.ist_save() {
            kern::ordner_tauschen(&s.unseres, &s.ihres, &mut |_| {})?;
        } else {
            kern::datei_kopieren(&s.unseres, &s.ihres)?;
            figuren.extend(s.unseres.file_name().map(|n| n.to_string_lossy().into_owned()));
        }
        if let Some(abdruck) = &s.unser_abdruck {
            zettel.gemeinsam.insert(s.id.clone(), abdruck.clone());
        }
        // Nach jedem Stück, damit nach einem Fehler stimmt, was schon drüben ist.
        zettel.schreiben(orte)?;
        ergebnis.geschrieben.push(s.name());
        m.dazu(1);
    }
    for liste in LISTEN {
        liste_ergaenzen(orte, liste, &figuren)?;
    }
    zettel.zurueck = Some(jetzt());
    zettel.schreiben(orte)?;
    Ok(ergebnis)
}

fn einrichten(sagen: Sagen, orte: &Orte) -> Ergebnis<()> {
    let ihre = Library::load(&orte.ihr_daten.join("library.json"));
    let quelle = quellen::spiel(orte)?;
    let ist_bild = quelle.path.is_file();
    quellen::emulator_geht(&orte.ihr_rpcs3)?;
    let ihr_rpcs3 = orte.ihr_rpcs3.clone();
    let fertig = orte.basis.join("Spiel").join(FERTIG);
    let spiel_groesse = if ist_bild { fs::metadata(&quelle.path).map_or(0, |m| m.len()) } else { kern::ordner_groesse(&quelle.path) };
    let platz = |ort: &Path, noetig: u64| -> Ergebnis<()> {
        fs::create_dir_all(ort).map_err(|e| format!("{}: {e}", ort.display()))?;
        match files::free_space(ort) {
            Some(frei) if frei < noetig => {
                Err(format!("Auf dem Laufwerk von {} fehlt Platz: {} GB werden gebraucht, {} GB sind frei.", ort.display(), noetig.div_ceil(1 << 30), frei >> 30))
            }
            _ => Ok(()),
        }
    };
    if !fertig.is_file() {
        platz(&orte.basis, spiel_groesse + LUFT)?;
    }

    // Der Emulator, mit Firmware, aber ohne das, was er sich selbst wieder holt.
    // In vfs.yml kann ein fester Ordner für die Spielstände stehen: mit ihr
    // schriebe die Werkstatt in die echten.
    let rpcs3_lassen = |w: &str| matches!(w, "dev_hdd1" | "log" | "rpcs3.buf" | "captures" | "savestates" | "config/games.yml" | "config/vfs.yml" | "vfs.yml");
    let mut m = Melder::neu(sagen, "Emulator kopieren", kern::ordner_groesse(&ihr_rpcs3));
    platz(&orte.lokal, m.gesamt + LUFT)?;
    kern::ordner_kopieren(&ihr_rpcs3, &orte.lokal.join("rpcs3"), &rpcs3_lassen, &mut |n| m.dazu(n))?;

    // Einstellungen, Bilder und Listen, aber nicht Spielzeiten, Logs und Kopien.
    let daten_lassen = |w: &str| {
        matches!(w, "logs" | "saves" | "saves-owed.json" | "library.json" | "playtime.json" | "away" | "visitors" | "runs" | "werkstatt.json" | "moving-saves.json" | "unpacking.txt" | quellen::DATEI)
            || w.starts_with("figures/backups")
    };
    kern::ordner_kopieren(&orte.ihr_daten, &orte.daten, &daten_lassen, &mut |_| {})?;

    let ordner = orte.spielordner();
    if !fertig.is_file() {
        if ordner.exists() {
            fs::remove_dir_all(&ordner).map_err(|e| format!("{}: {e}", ordner.display()))?;
        }
        // Originale eines früheren Spielordners gelten für diesen nicht mehr.
        let _ = fs::remove_dir_all(orte.basis.join("Spiel").join("Originale"));
        let mut m = Melder::neu(sagen, "SWAP Force auspacken", spiel_groesse);
        if ist_bild {
            kern::auspacken(&quelle.path, &ordner, &mut |n| m.dazu(n))?;
        } else {
            kern::ordner_kopieren(&quelle.path, &ordner, &|_| false, &mut |n| m.dazu(n))?;
        }
        if !ordner.join("PS3_GAME").join("USRDIR").join("archives").is_dir() {
            return Err("Nach dem Auspacken fehlen die Archive des Spiels.".into());
        }
        files::replace(&fertig, "SWAP Force ist vollständig ausgepackt.\r\n").map_err(|e| e.to_string())?;
    }

    // Die anderen PS3-Spiele laufen von dort, wo sie liegen.
    Library::edit(&orte.daten.join("library.json"), |unsere| {
        for g in ihre.games().iter().filter(|g| g.console == Console::Ps3 && g.title_id != SPIEL) {
            unsere.upsert(g.clone());
        }
        unsere.upsert(Game { path: ordner.clone(), size_bytes: spiel_groesse, ..quelle.clone() });
        Ok(())
    })?;
    abgleichen(sagen, orte, "")
}

/// Spielt die Knöpfe und die Mods in `aktiv` ein. SWAP Force legt sich Kopien seiner
/// Archive in den Zwischenspeicher; der wird geleert, sonst liefe die alte.
fn mods_setzen(orte: &Orte, knoepfe: Knoepfe, aktiv: Vec<String>) -> Ergebnis<()> {
    if !orte.eingerichtet() {
        return Err("Richte die Werkstatt zuerst ein.".into());
    }
    let ergebnis = orte.spiel().anwenden(knoepfe.packung(), &orte.mods(), &aktiv);
    let zwischen = orte.lokal.join("rpcs3").join("dev_hdd1").join("caches");
    for e in fs::read_dir(&zwischen).into_iter().flatten().flatten() {
        if e.file_name().to_string_lossy().starts_with(SPIEL) {
            fs::remove_dir_all(e.path()).map_err(|f| format!("Der Zwischenspeicher ließ sich nicht leeren: {f}"))?;
        }
    }
    let mut zettel = Merkzettel::lesen(orte);
    // Nach einem Fehler ist das Spiel original.
    (zettel.knoepfe, zettel.aktiv) = if ergebnis.is_ok() { (knoepfe, aktiv) } else { Default::default() };
    zettel.schreiben(orte)?;
    ergebnis
}

async fn arbeiten<T: Send + 'static>(app: AppHandle, tun: impl FnOnce(Sagen, &Orte) -> Ergebnis<T> + Send + 'static) -> Ergebnis<(T, Stand)> {
    tauri::async_runtime::spawn_blocking(move || {
        let _allein = ARBEIT.try_lock().map_err(|_| "Die Werkstatt ist noch beschäftigt.")?;
        let orte = Orte::neu(&app)?;
        nichts_laeuft(&app, &orte)?;
        let ergebnis = tun(
            &|stand| {
                let _ = app.emit("werkstatt-fortschritt", stand);
            },
            &orte,
        );
        if let Err(fehler) = &ergebnis {
            crate::omoio_log::line(&format!("Werkstatt: {fehler}"));
        }
        ergebnis.map(|t| (t, stand(&orte)))
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn werkstatt_stand(app: AppHandle) -> Ergebnis<Stand> {
    Ok(stand(&Orte::neu(&app)?))
}

#[tauri::command]
pub async fn werkstatt_einrichten(app: AppHandle) -> Ergebnis<Stand> {
    let (_, stand) = arbeiten(app.clone(), einrichten).await?;
    let _ = app.emit("library-changed", ());
    Ok(stand)
}

/// Merkt sich vor dem Einrichten, wo etwas liegt, oder nimmt mit `None`
/// wieder das Übliche.
#[tauri::command]
pub async fn werkstatt_quelle(app: AppHandle, art: Art, pfad: Option<PathBuf>) -> Ergebnis<Stand> {
    tauri::async_runtime::spawn_blocking(move || {
        let _allein = ARBEIT.try_lock().map_err(|_| "Die Werkstatt ist noch beschäftigt.")?;
        quellen::waehlen(&Orte::neu(&app)?, art, pfad)?;
        Ok(stand(&Orte::neu(&app)?))
    })
    .await
    .map_err(|e| e.to_string())?
}

#[tauri::command]
pub async fn werkstatt_abgleichen(app: AppHandle, zeit: String) -> Ergebnis<Stand> {
    arbeiten(app, move |sagen, orte| abgleichen(sagen, orte, &zeit)).await.map(|(_, stand)| stand)
}

#[tauri::command]
pub async fn werkstatt_zurueckschreiben(app: AppHandle, zeit: String, beide: Beide) -> Ergebnis<Zurueck> {
    let schreiben = move |sagen: Sagen, orte: &Orte| {
        // Ein offenes Omoio kann selbst gerade an seinen Listen schreiben.
        if quellen::omoio_laeuft() {
            return Err("Schließe erst dein richtiges Omoio, dann klick noch einmal.".to_string());
        }
        zurueckschreiben(sagen, orte, &zeit, beide)
    };
    arbeiten(app, schreiben).await.map(|(ergebnis, _)| ergebnis)
}

/// Legt eine Verknüpfung zur Werkstatt auf den Desktop.
#[tauri::command]
pub async fn werkstatt_verknuepfung(app: AppHandle) -> Ergebnis<()> {
    let desktop = app.path().desktop_dir().map_err(|e| e.to_string())?;
    crate::start_game::werkstatt_verknuepfen(&desktop.join("Omoio Werkstatt.lnk"))
}

#[tauri::command]
pub async fn werkstatt_mod(app: AppHandle, id: String, an: bool) -> Ergebnis<Stand> {
    arbeiten(app, move |_, orte| {
        let Merkzettel { mut aktiv, knoepfe, .. } = Merkzettel::lesen(orte);
        aktiv.retain(|a| *a != id && orte.mods().join(a).is_dir());
        if an {
            aktiv.push(id);
        }
        aktiv.sort();
        mods_setzen(orte, knoepfe, aktiv)
    })
    .await
    .map(|(_, stand)| stand)
}

/// Wechselt die Knöpfe im Spiel. Eingeschaltete Mods bleiben an.
#[tauri::command]
pub async fn werkstatt_knoepfe(app: AppHandle, art: Knoepfe) -> Ergebnis<Stand> {
    arbeiten(app, move |_, orte| {
        let mut aktiv = Merkzettel::lesen(orte).aktiv;
        aktiv.retain(|a| orte.mods().join(a).is_dir());
        mods_setzen(orte, art, aktiv)
    })
    .await
    .map(|(_, stand)| stand)
}

#[tauri::command]
pub async fn werkstatt_zuruecksetzen(app: AppHandle) -> Ergebnis<Stand> {
    arbeiten(app, |_, orte| mods_setzen(orte, Knoepfe::default(), Vec::new())).await.map(|(_, stand)| stand)
}

#[tauri::command]
pub fn werkstatt_ordner(app: AppHandle) -> Ergebnis<()> {
    rpcs3::open_in_explorer(&Orte::neu(&app)?.mods())
}

#[cfg(test)]
mod tests {
    use super::*;

    fn abdruck(ordner: &Path) -> Vec<(PathBuf, Vec<u8>)> {
        let mut alle = Vec::new();
        let mut offen = vec![ordner.to_path_buf()];
        while let Some(o) = offen.pop() {
            for e in fs::read_dir(&o).unwrap().flatten() {
                if e.path().is_dir() {
                    offen.push(e.path());
                } else {
                    alle.push((e.path(), fs::read(e.path()).unwrap()));
                }
            }
        }
        alle.sort();
        alle
    }

    /// Mit einem Abbild aus `WERKSTATT_ISO` und Mods aus `WERKSTATT_MODS`.
    #[test]
    fn werkstatt_von_vorne_bis_hinten() {
        let (Some(iso), Some(mods)) = (std::env::var_os("WERKSTATT_ISO"), std::env::var_os("WERKSTATT_MODS")) else { return };
        let t = std::env::temp_dir().join(format!("werkstatt-{}", std::process::id()));
        let ihr_lokal = t.join("L/Omoio");
        let o = Orte::aus(&ihr_lokal, t.join("R/Omoio"), t.join("Mods/Programm/Daten"), t.join("Mods"));
        let schreibe = |p: PathBuf, b: &[u8]| {
            fs::create_dir_all(p.parent().unwrap()).unwrap();
            fs::write(p, b).unwrap();
        };
        let save = "rpcs3/dev_hdd0/home/00000001/savedata/BLES01860_SWAPFORCE_0/SYS-DATA";
        schreibe(ihr_lokal.join("rpcs3/rpcs3.exe"), b"exe");
        schreibe(ihr_lokal.join("rpcs3/dev_flash/vsh/etc/version.txt"), b"release:04.9300:");
        schreibe(ihr_lokal.join("rpcs3/config/vfs.yml"), b"fremd");
        schreibe(ihr_lokal.join("rpcs3/dev_hdd1/caches/BLES01860_X/data.1"), b"alt");
        schreibe(ihr_lokal.join("rpcs3/config/games.yml"), b"alt");
        schreibe(ihr_lokal.join(save), b"stand 1");
        schreibe(o.ihr_daten.join("figures/Chop Chop.sky"), b"figur 1");
        schreibe(o.ihr_daten.join("figures/Backups/x.sky"), b"alt");
        schreibe(o.ihr_daten.join("menu-figures.json"), br#"{"favourites":["Chop Chop.sky"],"pairs":[]}"#);
        schreibe(o.ihr_daten.join("settings.json"), b"{}");
        let bild = t.join("SF.iso");
        fs::copy(iso, &bild).unwrap();
        let g = Game { console: Console::Ps3, title_id: SPIEL.into(), title: "Skylanders SWAP Force".into(), version: None, update_version: None, path: bild.clone(), size_bytes: 1 };
        Library::edit(&o.ihr_daten.join("library.json"), |l| {
            l.upsert(g.clone());
            Ok(())
        })
        .unwrap();
        kern::ordner_kopieren(Path::new(&mods), &o.mods(), &|_| false, &mut |_| {}).unwrap();
        let vorher = (abdruck(&ihr_lokal), abdruck(&o.ihr_daten));

        einrichten(&|_| {}, &o).unwrap();
        assert!(o.eingerichtet());
        assert!(!o.lokal.join("rpcs3/dev_hdd1").exists() && !o.lokal.join("rpcs3/config/games.yml").exists());
        assert!(!o.lokal.join("rpcs3/config/vfs.yml").exists(), "sonst schriebe die Werkstatt vielleicht in die echten Spielstände");
        assert!(!o.daten.join("figures/Backups").exists());
        assert_eq!(Library::load(&o.daten.join("library.json")).find(SPIEL).unwrap().path, o.spielordner());
        assert_eq!(fs::read(o.lokal.join(save)).unwrap(), b"stand 1");

        // Die Werkstatt spielt weiter, dann wird geholt.
        fs::write(o.lokal.join(save), b"bastelei").unwrap();
        let favoriten = o.daten.join(FAVORITEN);
        assert!(fs::read_to_string(&favoriten).unwrap().contains("Chop Chop.sky"), "beim Einrichten kommen die Favoriten mit");
        fs::write(&favoriten, br#"{"favourites":["Eigene.sky"],"pairs":[]}"#).unwrap();
        abgleichen(&|_| {}, &o, "2026-12-26 15-30").unwrap();
        assert_eq!(fs::read(o.lokal.join(save)).unwrap(), b"stand 1");
        assert!(abdruck(&o.basis.join("Sicherungen")).iter().any(|(_, b)| b == b"bastelei"));

        assert!(o.basis.join("Sicherungen/2026-12-26 15-30 Werkstatt vor dem Holen").is_dir());
        assert!(fs::read_to_string(&favoriten).unwrap().contains("Eigene.sky"), "das Holen lässt die Favoriten in Ruhe");
        fs::remove_file(&favoriten).unwrap();
        abgleichen(&|_| {}, &o, "noch einmal").unwrap();
        assert!(fs::read_to_string(&favoriten).unwrap().contains("Chop Chop.sky"), "ohne eigene Liste kommt die andere");
        assert_eq!((abdruck(&ihr_lokal), abdruck(&o.ihr_daten)), vorher, "Holen lässt das richtige Omoio in Ruhe");

        // Zurückschreiben: nichts Neues, dann Neues hier, dann auf beiden Seiten.
        let zurueck = |beide| zurueckschreiben(&|_| {}, &o, "z", beide).unwrap();
        let figur = "figures/Chop Chop.sky";
        assert!(zurueck(Beide::Fragen).geschrieben.is_empty());
        assert_eq!((abdruck(&ihr_lokal), abdruck(&o.ihr_daten)), vorher);
        schreibe(o.ihr_daten.join("made-figures.json"), br#"{"Alt.sky":[1,0]}"#);
        fs::write(o.lokal.join(save), b"stand 2").unwrap();
        fs::write(o.daten.join(figur), b"figur 2").unwrap();
        fs::write(o.daten.join("figures/Neu.sky"), b"neu").unwrap();
        fs::write(o.daten.join("made-figures.json"), br#"{"Neu.sky":[7,0]}"#).unwrap();
        assert_eq!(stand(&o).offen, 3);
        assert_eq!(zurueck(Beide::Fragen).geschrieben.len(), 3);
        assert_eq!(fs::read(ihr_lokal.join(save)).unwrap(), b"stand 2");
        assert_eq!(fs::read(o.ihr_daten.join(figur)).unwrap(), b"figur 2");
        assert_eq!(fs::read(o.ihr_daten.join("figures/Neu.sky")).unwrap(), b"neu");
        let liste = fs::read_to_string(o.ihr_daten.join("made-figures.json")).unwrap();
        assert!(liste.contains("Alt.sky") && liste.contains("Neu.sky"));
        assert_eq!(fs::read(o.basis.join("Sicherungen/z Omoio vor dem Zurueckschreiben").join(figur)).unwrap(), b"figur 1");
        assert_eq!(stand(&o).offen, 0);

        fs::write(o.daten.join(figur), b"figur 3 hier").unwrap();
        fs::write(o.ihr_daten.join(figur), b"figur 3 dort").unwrap();
        fs::write(o.lokal.join(save), b"stand 3").unwrap();
        let r = zurueck(Beide::Fragen);
        assert_eq!((r.geschrieben.len(), r.beide), (0, vec!["Chop Chop".to_string()]));
        assert_eq!(fs::read(ihr_lokal.join(save)).unwrap(), b"stand 2", "erst fragen, dann schreiben");
        assert_eq!(zurueck(Beide::Lassen).geschrieben, ["BLES01860_SWAPFORCE_0"]);
        assert_eq!(fs::read(o.ihr_daten.join(figur)).unwrap(), b"figur 3 dort");
        assert_eq!(zurueck(Beide::Ersetzen).geschrieben, ["Chop Chop"]);
        assert_eq!(fs::read(o.ihr_daten.join(figur)).unwrap(), b"figur 3 hier");

        // Nur im richtigen Omoio gespielt: das bleibt dort.
        fs::write(ihr_lokal.join(save), b"stand 4 dort").unwrap();
        assert!(zurueck(Beide::Ersetzen).geschrieben.is_empty());
        assert_eq!(fs::read(ihr_lokal.join(save)).unwrap(), b"stand 4 dort");

        // Eine Werkstatt der ersten Fassung hat keine Abdrücke, nur die Zeit.
        let ohne = Merkzettel { abgleich: Some(jetzt() - 1000), ..Default::default() };
        let vor = SystemTime::now() - std::time::Duration::from_secs(2000);
        fs::File::options().write(true).open(ihr_lokal.join(save)).unwrap().set_modified(vor).unwrap();
        let s = vergleichen(&o, &ohne).into_iter().find(|s| s.ist_save()).unwrap();
        assert!(s.wir_neu && !s.ihr_neu);
        let vorher = (abdruck(&ihr_lokal), abdruck(&o.ihr_daten));

        let spiel = abdruck(&o.spielordner());
        schreibe(o.lokal.join("rpcs3/dev_hdd1/caches/BLES01860_X/data.1"), b"alt");
        let ids: Vec<String> = stand(&o).mods.into_iter().map(|m| m.id).collect();
        assert!(!ids.is_empty());
        mods_setzen(&o, Knoepfe::default(), ids).unwrap();
        assert!(!o.lokal.join("rpcs3/dev_hdd1/caches/BLES01860_X").exists());
        assert!(stand(&o).mods.iter().all(|m| m.an && m.fehler.is_none()));
        assert_ne!(abdruck(&o.spielordner()), spiel);
        mods_setzen(&o, Knoepfe::default(), Vec::new()).unwrap();
        assert_eq!(abdruck(&o.spielordner()), spiel);

        // Die erfundene Disc hat keine Knöpfe: Fehler, und das Spiel bleibt original.
        assert!(mods_setzen(&o, Knoepfe::Xbox, Vec::new()).is_err());
        assert_eq!(stand(&o).knoepfe, Knoepfe::Playstation);
        assert_eq!(abdruck(&o.spielordner()), spiel);

        assert_eq!((abdruck(&ihr_lokal), abdruck(&o.ihr_daten)), vorher, "das richtige Omoio blieb unberührt");
        fs::remove_dir_all(&t).unwrap();
    }

    /// Wer noch nie gespielt hat, hat weder Spielstände noch Figuren noch
    /// Favoriten. Die Werkstatt fängt dann leer an und schreibt später nur Neues.
    #[test]
    fn werkstatt_ganz_ohne_spielstaende() {
        let Some(iso) = std::env::var_os("WERKSTATT_ISO") else { return };
        let t = std::env::temp_dir().join(format!("werkstatt-leer-{}", std::process::id()));
        let ihr_lokal = t.join("L/Omoio");
        let o = Orte::aus(&ihr_lokal, t.join("R/Omoio"), t.join("W/Programm/Daten"), t.join("W"));
        let schreibe = |p: PathBuf, b: &[u8]| {
            fs::create_dir_all(p.parent().unwrap()).unwrap();
            fs::write(p, b).unwrap();
        };
        schreibe(ihr_lokal.join("rpcs3/rpcs3.exe"), b"exe");
        schreibe(ihr_lokal.join("rpcs3/dev_flash/vsh/etc/version.txt"), b"release:04.9300:");
        schreibe(o.ihr_daten.join("settings.json"), b"{}");
        let bild = t.join("SF.iso");
        fs::copy(iso, &bild).unwrap();
        let g = Game { console: Console::Ps3, title_id: SPIEL.into(), title: "Skylanders SWAP Force".into(), version: None, update_version: None, path: bild, size_bytes: 1 };
        Library::edit(&o.ihr_daten.join("library.json"), |l| {
            l.upsert(g.clone());
            Ok(())
        })
        .unwrap();
        let vorher = (abdruck(&ihr_lokal), abdruck(&o.ihr_daten));

        assert!(serde_json::to_value(stand(&o)).unwrap()["quellen"].as_array().unwrap().iter().all(|q| q["gut"] == true), "nichts davon hält auf");
        einrichten(&|_| {}, &o).unwrap();
        assert!(o.eingerichtet());
        assert_eq!(stand(&o).offen, 0);
        abgleichen(&|_| {}, &o, "z").unwrap();
        assert!(zurueckschreiben(&|_| {}, &o, "z", Beide::Fragen).unwrap().geschrieben.is_empty());
        assert_eq!((abdruck(&ihr_lokal), abdruck(&o.ihr_daten)), vorher);

        // Der erste eigene Spielstand und die erste Figur.
        let save = "home/00000001/savedata/BLES01860_SWAPFORCE_0/SYS-DATA";
        schreibe(o.lokal.join("rpcs3/dev_hdd0").join(save), b"neu");
        schreibe(o.daten.join("figures/Neu.sky"), b"neu");
        assert_eq!(stand(&o).offen, 2);
        assert_eq!(zurueckschreiben(&|_| {}, &o, "z", Beide::Fragen).unwrap().geschrieben.len(), 2);
        assert_eq!(fs::read(ihr_lokal.join("rpcs3/dev_hdd0").join(save)).unwrap(), b"neu");
        assert_eq!(fs::read(o.ihr_daten.join("figures/Neu.sky")).unwrap(), b"neu");
        fs::remove_dir_all(&t).unwrap();
    }

    /// An Kopien der echten Archive. `WERKSTATT_KNOEPFE` nennt den Ordner mit
    /// `essentialui.pak` und `permanent_ps3.pak`, `WERKSTATT_KNOEPFE_SOLL` den
    /// mit den Dateien, die `bauen.py` als Vorschau schreibt.
    #[test]
    fn knoepfe_an_echten_archiven() {
        let (Some(paks), Some(soll)) = (std::env::var_os("WERKSTATT_KNOEPFE"), std::env::var_os("WERKSTATT_KNOEPFE_SOLL")) else { return };
        let t = std::env::temp_dir().join(format!("knoepfe-{}", std::process::id()));
        let spiel = Spiel { ordner: t.join("Spiel"), originale: t.join("Originale") };
        let archive = spiel.ordner.join("PS3_GAME/USRDIR/archives");
        fs::create_dir_all(&archive).unwrap();
        for pak in ["essentialui.pak", "permanent_ps3.pak"] {
            fs::write(archive.join(pak), fs::read(Path::new(&paks).join(pak)).unwrap()).unwrap();
        }
        let vorher = abdruck(&archive);
        for (art, name) in [(Knoepfe::Xbox, "xbox"), (Knoepfe::Nintendo, "nintendo")] {
            spiel.anwenden(art.packung(), &t, &[]).unwrap();
            let mut dateien = 0;
            for pak in ["essentialui.pak", "permanent_ps3.pak"] {
                for e in kern::inhalt(&archive.join(pak)).unwrap().0 {
                    let gleich = Path::new(&soll).join(name).join(e.name.replace('\\', "/"));
                    let original = kern::lesen(&Path::new(&paks).join(pak), &e.name).unwrap();
                    let ist = kern::lesen(&archive.join(pak), &e.name).unwrap();
                    if gleich.is_file() {
                        dateien += 1;
                        assert_eq!(ist, fs::read(gleich).unwrap(), "{}", e.name);
                        assert_ne!(ist, original, "{}", e.name);
                    } else {
                        assert_eq!(ist, original, "{}", e.name);
                    }
                }
            }
            assert_eq!(dateien, 14);
        }
        spiel.anwenden(None, &t, &[]).unwrap();
        assert_eq!(abdruck(&archive), vorher);
        fs::remove_dir_all(&t).unwrap();
    }
}
