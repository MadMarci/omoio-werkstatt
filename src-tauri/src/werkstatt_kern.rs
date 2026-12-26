//! Der Teil der Werkstatt, der nur Dateien anfasst: Archive des Spiels,
//! Disc-Abbilder, Kopien und Mods. Kennt weder Tauri noch den Rest von Omoio,
//! damit er für sich geprüft werden kann.

use serde::Deserialize;
use sha2::{Digest, Sha256};
use std::fs;
use std::io::{self, Read, Seek, SeekFrom, Write};
use std::path::{Component, Path, PathBuf};

pub type Ergebnis<T> = Result<T, String>;

fn bei(pfad: &Path) -> impl Fn(io::Error) -> String + '_ {
    move |fehler| format!("{}: {fehler}", pfad.display())
}

// ---- Archive (.pak, Version 10, Big Endian) ----

const KOPF: usize = 0x38;
const UNGEPACKT: u32 = 0xFFFF_FFFF;
const STUECK: usize = 0x8000;

fn u32_be(b: &[u8], an: usize) -> Ergebnis<u32> {
    let teil = b.get(an..an + 4).ok_or("Das Archiv ist abgeschnitten.")?;
    Ok(u32::from_be_bytes([teil[0], teil[1], teil[2], teil[3]]))
}

#[derive(Debug, Clone)]
pub struct Eintrag {
    pub name: String,
    pub offset: u32,
    pub groesse: u32,
    pub modus: u32,
    /// Wo im Kopf der Eintrag steht.
    stelle: usize,
}

/// Was in einem Archiv liegt. Liest nur Kopf und Namen.
pub fn inhalt(pfad: &Path) -> Ergebnis<(Vec<Eintrag>, u32)> {
    let mut datei = fs::File::open(pfad).map_err(bei(pfad))?;
    let laenge = datei.metadata().map_err(bei(pfad))?.len();
    let mut kopf = vec![0u8; KOPF];
    datei.read_exact(&mut kopf).map_err(bei(pfad))?;
    if &kopf[..4] != b"\x1AAGI" || u32_be(&kopf, 4)? != 10 {
        return Err(format!("{} ist kein Archiv, das die Werkstatt kennt.", pfad.display()));
    }
    let anzahl = u32_be(&kopf, 12)? as usize;
    let ausrichtung = u32_be(&kopf, 16)?;
    let (namen_an, namen_lang) = (u32_be(&kopf, 0x2C)?, u32_be(&kopf, 0x30)?);
    if anzahl > 200_000 || !ausrichtung.is_power_of_two() || u64::from(namen_an) + u64::from(namen_lang) > laenge {
        return Err(format!("{} ist beschädigt.", pfad.display()));
    }
    let mut tabelle = vec![0u8; anzahl * 20];
    datei.read_exact(&mut tabelle).map_err(bei(pfad))?;
    let mut namen = vec![0u8; namen_lang as usize];
    datei.seek(SeekFrom::Start(namen_an.into())).map_err(bei(pfad))?;
    datei.read_exact(&mut namen).map_err(bei(pfad))?;
    let mut alle = Vec::with_capacity(anzahl);
    for i in 0..anzahl {
        let an = u32_be(&namen, i * 4)? as usize;
        let rest = namen.get(an..).ok_or("Ein Name liegt außerhalb des Archivs.")?;
        let ende = rest.iter().position(|&b| b == 0).unwrap_or(rest.len());
        let e = anzahl * 4 + i * 16;
        alle.push(Eintrag {
            name: String::from_utf8_lossy(&rest[..ende]).into_owned(),
            offset: u32_be(&tabelle, e + 4)?,
            groesse: u32_be(&tabelle, e + 8)?,
            modus: u32_be(&tabelle, e + 12)?,
            stelle: KOPF + e,
        });
    }
    Ok((alle, ausrichtung))
}

fn gleich(a: &str, b: &str) -> bool {
    a.replace('/', "\\").eq_ignore_ascii_case(&b.replace('/', "\\"))
}

/// Die entpackte Datei `name` aus dem Archiv.
pub fn lesen(pfad: &Path, name: &str) -> Ergebnis<Vec<u8>> {
    let (alle, ausrichtung) = inhalt(pfad)?;
    let e = alle.iter().find(|e| gleich(&e.name, name)).ok_or_else(|| format!("{name} ist nicht in {}.", pfad.display()))?;
    let mut datei = fs::File::open(pfad).map_err(bei(pfad))?;
    datei.seek(SeekFrom::Start(e.offset.into())).map_err(bei(pfad))?;
    let groesse = e.groesse as usize;
    if e.modus == UNGEPACKT {
        let mut roh = vec![0u8; groesse];
        datei.read_exact(&mut roh).map_err(bei(pfad))?;
        return Ok(roh);
    }
    if e.modus >> 24 != 0x10 {
        return Err(format!("{name} ist auf eine Art gepackt, die die Werkstatt noch nicht kennt."));
    }
    let mut aus = Vec::with_capacity(groesse);
    let mut an = u64::from(e.offset);
    let schritt = u64::from(ausrichtung);
    while aus.len() < groesse {
        let soll = STUECK.min(groesse - aus.len());
        datei.seek(SeekFrom::Start(an)).map_err(bei(pfad))?;
        let mut puffer = Vec::new();
        (&mut datei).take((STUECK + 0x1000) as u64).read_to_end(&mut puffer).map_err(bei(pfad))?;
        let gepackt = puffer.get(..2).map(|b| usize::from(u16::from_le_bytes([b[0], b[1]]))).unwrap_or(0);
        let mut stueck = Vec::with_capacity(soll);
        let ging = puffer.get(2..2 + gepackt).is_some_and(|b| {
            flate2::read::DeflateDecoder::new(b).take(STUECK as u64 + 1).read_to_end(&mut stueck).is_ok() && stueck.len() == soll
        });
        let gelesen = if ging {
            2 + gepackt
        } else {
            // Ein Stück, das gepackt nicht kleiner wurde, liegt so da.
            stueck = puffer.get(..soll).ok_or("Das Archiv ist abgeschnitten.")?.to_vec();
            soll
        };
        aus.extend_from_slice(&stueck);
        an = (an + gelesen as u64).div_ceil(schritt) * schritt;
    }
    Ok(aus)
}

/// Legt `neu` als Datei `name` ins Archiv: ungepackt ans Ende, wie das Spiel
/// selbst einen Teil seiner Dateien ablegt, und der Eintrag zeigt dorthin.
pub fn ersetzen(pfad: &Path, name: &str, neu: &[u8]) -> Ergebnis<()> {
    let (alle, ausrichtung) = inhalt(pfad)?;
    let e = alle.iter().find(|e| gleich(&e.name, name)).ok_or_else(|| format!("{name} ist nicht in {}.", pfad.display()))?;
    let mut datei = fs::OpenOptions::new().read(true).write(true).open(pfad).map_err(bei(pfad))?;
    let ende = datei.seek(SeekFrom::End(0)).map_err(bei(pfad))?;
    let schritt = u64::from(ausrichtung);
    let an = ende.div_ceil(schritt) * schritt;
    let offset = u32::try_from(an).map_err(|_| "Das Archiv würde zu groß.")?;
    let groesse = u32::try_from(neu.len()).map_err(|_| "Die neue Datei ist zu groß.")?;
    datei.write_all(&vec![0u8; (an - ende) as usize]).map_err(bei(pfad))?;
    datei.write_all(neu).map_err(bei(pfad))?;
    let rest = (neu.len() as u64).div_ceil(schritt) * schritt - neu.len() as u64;
    datei.write_all(&vec![0u8; rest as usize]).map_err(bei(pfad))?;
    datei.seek(SeekFrom::Start(e.stelle as u64 + 4)).map_err(bei(pfad))?;
    for wert in [offset, groesse, UNGEPACKT] {
        datei.write_all(&wert.to_be_bytes()).map_err(bei(pfad))?;
    }
    datei.sync_all().map_err(bei(pfad))
}

// ---- Disc-Abbild auspacken ----

const SEKTOR: u64 = 2048;

struct Fund {
    name: String,
    ordner: bool,
    /// Anfang und Länge jedes Stücks; große Dateien haben mehrere.
    stuecke: Vec<(u64, u64)>,
}

fn u32_le(b: &[u8]) -> u64 {
    u64::from(u32::from_le_bytes([b[0], b[1], b[2], b[3]]))
}

fn sauber(name: &str) -> bool {
    !name.is_empty() && name != "." && name != ".." && !name.contains(['/', '\\', ':', '\0'])
}

fn ordner_lesen(bild: &mut fs::File, an: u64, lang: u64, block: u64, joliet: bool) -> Ergebnis<Vec<Fund>> {
    if lang > 16 << 20 {
        return Err("Ein Ordner im Abbild ist beschädigt.".into());
    }
    let mut b = vec![0u8; lang as usize];
    bild.seek(SeekFrom::Start(an)).map_err(|e| e.to_string())?;
    bild.read_exact(&mut b).map_err(|e| e.to_string())?;
    let mut funde: Vec<Fund> = Vec::new();
    let mut weiter = false;
    let mut i = 0;
    while i < b.len() {
        let n = usize::from(b[i]);
        if n == 0 {
            i = (i / SEKTOR as usize + 1) * SEKTOR as usize;
            continue;
        }
        let satz = b.get(i..i + n).filter(|s| s.len() > 33).ok_or("Ein Ordner im Abbild ist beschädigt.")?;
        i += n;
        let roh = satz.get(33..33 + usize::from(satz[32])).ok_or("Ein Ordner im Abbild ist beschädigt.")?;
        if roh.len() == 1 && roh[0] <= 1 {
            continue;
        }
        let voll = if joliet {
            String::from_utf16_lossy(&roh.chunks_exact(2).map(|z| u16::from_be_bytes([z[0], z[1]])).collect::<Vec<_>>())
        } else {
            String::from_utf8_lossy(roh).into_owned()
        };
        let name = voll.split(';').next().unwrap_or_default();
        let name = name.strip_suffix('.').unwrap_or(name).to_string();
        if !sauber(&name) {
            return Err("Im Abbild steht ein Name, der kein Dateiname ist.".into());
        }
        let stueck = (u32_le(&satz[2..6]) * block, u32_le(&satz[10..14]));
        match funde.last_mut().filter(|f| weiter && f.name == name) {
            Some(f) => f.stuecke.push(stueck),
            None => funde.push(Fund { name, ordner: satz[25] & 2 != 0, stuecke: vec![stueck] }),
        }
        weiter = satz[25] & 0x80 != 0;
    }
    Ok(funde)
}

/// Packt ein unverschlüsseltes PS3-Abbild nach `ziel` aus und sagt, wie viele
/// Dateien es waren.
pub fn auspacken(abbild: &Path, ziel: &Path, melden: &mut dyn FnMut(u64)) -> Ergebnis<usize> {
    let mut bild = fs::File::open(abbild).map_err(bei(abbild))?;
    // Lange Namen stehen in der zweiten Fassung des Verzeichnisses (Joliet),
    // wenn die Disc eine hat.
    let mut wurzel: Option<(u64, u64, u64, bool)> = None;
    for nr in 16..48u64 {
        let mut d = vec![0u8; SEKTOR as usize];
        bild.seek(SeekFrom::Start(nr * SEKTOR)).map_err(bei(abbild))?;
        bild.read_exact(&mut d).map_err(bei(abbild))?;
        if &d[1..6] != b"CD001" || d[0] == 255 {
            break;
        }
        let joliet = d[0] == 2 && matches!(&d[88..91], b"%/@" | b"%/C" | b"%/E");
        if d[0] == 1 || joliet {
            let block = u64::from(u16::from_le_bytes([d[128], d[129]])).max(512);
            if joliet || wurzel.is_none() {
                wurzel = Some((u32_le(&d[158..162]) * block, u32_le(&d[166..170]), block, joliet));
            }
        }
    }
    let (an, lang, block, joliet) = wurzel.ok_or("Das ist kein Disc-Abbild, das sich auspacken lässt.")?;
    let mut offen = vec![(an, lang, ziel.to_path_buf(), 0)];
    let mut puffer = vec![0u8; 4 << 20];
    let mut anzahl = 0;
    while let Some((an, lang, ort, tiefe)) = offen.pop() {
        if tiefe > 32 {
            return Err("Die Ordner im Abbild sind zu tief verschachtelt.".into());
        }
        fs::create_dir_all(&ort).map_err(bei(&ort))?;
        for fund in ordner_lesen(&mut bild, an, lang, block, joliet)? {
            let pfad = ort.join(&fund.name);
            if fund.ordner {
                let (an, lang) = fund.stuecke[0];
                offen.push((an, lang, pfad, tiefe + 1));
                continue;
            }
            let mut aus = fs::File::create(&pfad).map_err(bei(&pfad))?;
            for (an, mut lang) in fund.stuecke {
                bild.seek(SeekFrom::Start(an)).map_err(bei(abbild))?;
                while lang > 0 {
                    let n = lang.min(puffer.len() as u64) as usize;
                    bild.read_exact(&mut puffer[..n]).map_err(bei(abbild))?;
                    aus.write_all(&puffer[..n]).map_err(bei(&pfad))?;
                    lang -= n as u64;
                    melden(n as u64);
                }
            }
            anzahl += 1;
        }
    }
    Ok(anzahl)
}

// ---- Kopieren ----

/// Kopiert einen Ordner. `lassen` bekommt den Weg unterhalb von `von`, mit `/`
/// getrennt und klein geschrieben, und sagt, was liegen bleibt. Verknüpfungen
/// werden nicht verfolgt.
pub fn ordner_kopieren(von: &Path, nach: &Path, lassen: &dyn Fn(&str) -> bool, melden: &mut dyn FnMut(u64)) -> Ergebnis<()> {
    fn hinein(von: &Path, nach: &Path, weg: &str, lassen: &dyn Fn(&str) -> bool, melden: &mut dyn FnMut(u64)) -> Ergebnis<()> {
        fs::create_dir_all(nach).map_err(bei(nach))?;
        for eintrag in fs::read_dir(von).map_err(bei(von))? {
            let eintrag = eintrag.map_err(bei(von))?;
            let art = eintrag.file_type().map_err(bei(von))?;
            let name = eintrag.file_name();
            let unter = format!("{weg}{}", name.to_string_lossy().to_lowercase());
            if lassen(&unter) || art.is_symlink() {
                continue;
            }
            let (quelle, ziel) = (eintrag.path(), nach.join(&name));
            if art.is_dir() {
                hinein(&quelle, &ziel, &format!("{unter}/"), lassen, melden)?;
            } else {
                melden(fs::copy(&quelle, &ziel).map_err(bei(&quelle))?);
            }
        }
        Ok(())
    }
    hinein(von, nach, "", lassen, melden)
}

pub fn ordner_groesse(von: &Path) -> u64 {
    let Ok(liste) = fs::read_dir(von) else { return 0 };
    liste
        .flatten()
        .map(|e| match e.file_type() {
            Ok(art) if art.is_dir() => ordner_groesse(&e.path()),
            Ok(art) if art.is_file() => e.metadata().map_or(0, |m| m.len()),
            _ => 0,
        })
        .sum()
}

/// Kopiert eine Datei so, dass am Ziel nie eine halbe liegt.
pub fn datei_kopieren(von: &Path, nach: &Path) -> Ergebnis<()> {
    if let Some(ordner) = nach.parent() {
        fs::create_dir_all(ordner).map_err(bei(ordner))?;
    }
    let halb = nach.with_file_name(format!("{}.teil", nach.file_name().unwrap_or_default().to_string_lossy()));
    fs::copy(von, &halb).map_err(bei(von))?;
    fs::rename(&halb, nach).map_err(bei(nach))
}

/// Legt den Ordner `von` an die Stelle von `nach`. Der alte bleibt daneben,
/// bis der neue ganz da ist, und kommt zurück, wenn etwas schiefgeht.
pub fn ordner_tauschen(von: &Path, nach: &Path, melden: &mut dyn FnMut(u64)) -> Ergebnis<()> {
    let oben = nach.parent().ok_or("Der Zielordner fehlt.")?;
    fs::create_dir_all(oben).map_err(bei(oben))?;
    // Neben dem Ordner der Spielstände, damit kein Emulator sie für einen hält.
    let neben = oben.with_file_name("werkstatt-tausch");
    let (neu, alt) = (neben.join("neu"), neben.join("alt"));
    let _ = fs::remove_dir_all(&neben);
    ordner_kopieren(von, &neu, &|_| false, melden)?;
    let war_da = nach.exists();
    if war_da {
        fs::rename(nach, &alt).map_err(bei(nach))?;
    }
    if let Err(fehler) = fs::rename(&neu, nach) {
        if war_da {
            fs::rename(&alt, nach).map_err(bei(nach))?;
        }
        return Err(format!("{}: {fehler}", nach.display()));
    }
    let _ = fs::remove_dir_all(&neben);
    Ok(())
}

// ---- Mods ----

#[derive(Debug, Clone, Deserialize)]
pub struct ModDatei {
    pub name: String,
    #[serde(default)]
    pub beschreibung: String,
    #[serde(default)]
    pub aenderungen: Vec<Aenderung>,
}

/// Eine Änderung an einer Datei in einem Archiv. Ohne `archiv` gilt sie in
/// jedem Archiv, in dem die Datei liegt.
#[derive(Debug, Clone, Deserialize)]
pub struct Aenderung {
    #[serde(default)]
    pub archiv: Option<String>,
    pub datei: String,
    #[serde(flatten)]
    pub was: Was,
}

#[derive(Debug, Clone, Deserialize)]
#[serde(tag = "art", rename_all = "snake_case")]
pub enum Was {
    /// Bytes an einer Stelle, als Hex. `alt` muss dort stehen.
    Bytes { stelle: usize, alt: String, neu: String },
    /// Text, der genau einmal vorkommt.
    Text { suche: String, ersetze: String },
    /// Tauscht Rot und Blau einer DXT5-Textur, die bei `ab` beginnt und bis
    /// zum Ende geht, und schwächt Grün auf `gruen` (0 bis 1).
    Umfaerben { ab: usize, gruen: f32 },
}

fn hex(text: &str) -> Ergebnis<Vec<u8>> {
    let z: Vec<u8> = text.bytes().filter(|b| !b.is_ascii_whitespace()).collect();
    if z.len() % 2 != 0 {
        return Err(format!("\"{text}\" ist kein Hex."));
    }
    z.chunks(2)
        .map(|p| std::str::from_utf8(p).ok().and_then(|p| u8::from_str_radix(p, 16).ok()).ok_or_else(|| format!("\"{text}\" ist kein Hex.")))
        .collect()
}

impl Was {
    fn anwenden(&self, b: &mut Vec<u8>, datei: &str) -> Ergebnis<()> {
        match self {
            Was::Bytes { stelle, alt, neu } => {
                let (alt, neu) = (hex(alt)?, hex(neu)?);
                if alt.len() != neu.len() {
                    return Err(format!("{datei}: \"alt\" und \"neu\" sind nicht gleich lang."));
                }
                let teil = stelle.checked_add(alt.len()).and_then(|ende| b.get_mut(*stelle..ende));
                let teil = teil.filter(|t| **t == *alt).ok_or_else(|| format!("{datei}: an Stelle {stelle} steht etwas anderes als erwartet."))?;
                teil.copy_from_slice(&neu);
            }
            Was::Text { suche, ersetze } => {
                let such = suche.as_bytes();
                let an: Vec<usize> = if such.is_empty() {
                    Vec::new()
                } else {
                    b.windows(such.len()).enumerate().filter(|(_, w)| *w == such).map(|(i, _)| i).collect()
                };
                let [an] = an[..] else {
                    return Err(format!("{datei}: der gesuchte Text kommt {} Mal vor statt einmal.", an.len()));
                };
                b.splice(an..an + such.len(), ersetze.bytes());
            }
            Was::Umfaerben { ab, gruen } => {
                let gruen = gruen.clamp(0.0, 1.0);
                let bild = b.get_mut(*ab..).filter(|t| !t.is_empty() && t.len() % 16 == 0);
                let bild = bild.ok_or_else(|| format!("{datei}: ab Stelle {ab} liegt keine Textur."))?;
                for block in bild.chunks_exact_mut(16) {
                    for farbe in block[8..12].chunks_exact_mut(2) {
                        let f = u16::from_le_bytes([farbe[0], farbe[1]]);
                        let (r, g, bl) = (f >> 11, f >> 5 & 63, f & 31);
                        let g = (f32::from(g) * gruen) as u16;
                        farbe.copy_from_slice(&(bl << 11 | g << 5 | r).to_le_bytes());
                    }
                }
            }
        }
        Ok(())
    }
}

pub fn mod_lesen(ordner: &Path) -> Ergebnis<ModDatei> {
    let datei = ordner.join("mod.json");
    let text = fs::read_to_string(&datei).map_err(|_| "Die Datei mod.json fehlt.".to_string())?;
    serde_json::from_str(text.trim_start_matches('\u{feff}')).map_err(|e| format!("mod.json lässt sich nicht lesen: {e}"))
}

/// Alle Dateien unter `ordner`, als Weg darunter.
pub fn dateien(ordner: &Path) -> Vec<PathBuf> {
    fn hinein(ordner: &Path, weg: &Path, alle: &mut Vec<PathBuf>) {
        let mut liste: Vec<_> = fs::read_dir(ordner).into_iter().flatten().flatten().collect();
        liste.sort_by_key(|e| e.file_name());
        for e in liste {
            let weg = weg.join(e.file_name());
            match e.file_type() {
                Ok(art) if art.is_dir() => hinein(&e.path(), &weg, alle),
                Ok(art) if art.is_file() => alle.push(weg),
                _ => {}
            }
        }
    }
    let mut alle = Vec::new();
    hinein(ordner, Path::new(""), &mut alle);
    alle
}

// ---- Eigene Fassungen von Dateien des Spiels ----

/// Eine Datei des Spiels, neu zusammengesetzt aus Stücken des Originals und
/// eigenen Bytes. So steht im Programm nichts, was aus dem Spiel stammt.
/// Gebaut von `werkstatt/knoepfe/bauen.py`.
#[derive(Debug, Deserialize)]
struct Fassung {
    archiv: String,
    datei: String,
    /// SHA-256 des Originals und des Ergebnisses.
    vorher: String,
    nachher: String,
    teile: Vec<Teil>,
}

#[derive(Debug, Deserialize)]
#[serde(untagged)]
enum Teil {
    /// Anfang und Länge im Original.
    Original(usize, usize),
    /// Eigene Bytes als Hex.
    Eigen(String),
}

fn pruefsumme(b: &[u8]) -> String {
    Sha256::digest(b).iter().map(|b| format!("{b:02x}")).collect()
}

impl Fassung {
    fn bauen(&self, original: &[u8]) -> Ergebnis<Vec<u8>> {
        if pruefsumme(original) != self.vorher {
            return Err(format!("{} sieht in deinem Spiel anders aus als erwartet.", self.datei));
        }
        let mut neu = Vec::with_capacity(original.len());
        for teil in &self.teile {
            match teil {
                Teil::Original(an, lang) => {
                    let ende = an.checked_add(*lang);
                    neu.extend_from_slice(ende.and_then(|ende| original.get(*an..ende)).ok_or("Eine Fassung ist beschädigt.")?);
                }
                Teil::Eigen(text) => neu.extend(hex(text)?),
            }
        }
        if pruefsumme(&neu) != self.nachher {
            return Err(format!("{} ließ sich nicht richtig zusammensetzen.", self.datei));
        }
        Ok(neu)
    }
}

const NEUE: &str = "_neue_dateien.txt";

/// Das entpackte Spiel und der Ordner, in dem die Originale jeder Datei
/// liegen, die je ein Mod geändert hat.
pub struct Spiel {
    pub ordner: PathBuf,
    pub originale: PathBuf,
}

impl Spiel {
    fn usrdir(&self) -> PathBuf {
        self.ordner.join("PS3_GAME").join("USRDIR")
    }

    fn neue(&self) -> Vec<String> {
        fs::read_to_string(self.originale.join(NEUE)).unwrap_or_default().lines().map(str::to_string).collect()
    }

    /// Bringt das Spiel auf den Stand der Disc.
    pub fn zuruecksetzen(&self) -> Ergebnis<()> {
        for weg in dateien(&self.originale) {
            if weg.as_os_str() == NEUE || weg.extension().is_some_and(|e| e == "teil") {
                continue;
            }
            datei_kopieren(&self.originale.join(&weg), &self.ordner.join(&weg))?;
        }
        for weg in self.neue() {
            let weg = Path::new(&weg);
            if weg.components().all(|c| matches!(c, Component::Normal(_))) {
                let _ = fs::remove_file(self.ordner.join(weg));
            }
        }
        let _ = fs::remove_file(self.originale.join(NEUE));
        Ok(())
    }

    /// Hebt das Original auf, bevor eine Datei zum ersten Mal geändert wird.
    /// Gilt nur direkt nach `zuruecksetzen`, wenn alles Original ist.
    fn sichern(&self, weg: &Path) -> Ergebnis<()> {
        let (hier, dort) = (self.ordner.join(weg), self.originale.join(weg));
        if dort.exists() {
            return Ok(());
        }
        if hier.exists() {
            return datei_kopieren(&hier, &dort);
        }
        let mut neue = self.neue();
        neue.push(weg.to_string_lossy().into_owned());
        neue.dedup();
        fs::create_dir_all(&self.originale).map_err(bei(&self.originale))?;
        let liste = self.originale.join(NEUE);
        fs::write(&liste, neue.join("\n")).map_err(bei(&liste))
    }

    fn archive_mit(&self, a: &Aenderung) -> Ergebnis<Vec<PathBuf>> {
        let ordner = self.usrdir().join("archives");
        if let Some(name) = &a.archiv {
            if !sauber(name) {
                return Err(format!("\"{name}\" ist kein Archivname."));
            }
            return Ok(vec![ordner.join(name)]);
        }
        let mut gefunden = Vec::new();
        for e in fs::read_dir(&ordner).map_err(bei(&ordner))?.flatten() {
            let pfad = e.path();
            if pfad.extension().is_some_and(|x| x.eq_ignore_ascii_case("pak"))
                && inhalt(&pfad).is_ok_and(|(alle, _)| alle.iter().any(|e| gleich(&e.name, &a.datei)))
            {
                gefunden.push(pfad);
            }
        }
        gefunden.sort();
        if gefunden.is_empty() {
            return Err(format!("{} liegt in keinem Archiv des Spiels.", a.datei));
        }
        Ok(gefunden)
    }

    fn einen(&self, ordner: &Path) -> Ergebnis<()> {
        let m = mod_lesen(ordner)?;
        // Ganze Dateien, dann ganze Dateien in Archiven, dann einzelne Werte.
        let ganze = ordner.join("dateien");
        for weg in dateien(&ganze) {
            self.sichern(&weg)?;
            datei_kopieren(&ganze.join(&weg), &self.ordner.join(&weg))?;
        }
        let archive = ordner.join("archive");
        for weg in dateien(&archive) {
            let mut teile = weg.components();
            let pak = teile.next().map(|c| c.as_os_str().to_string_lossy().into_owned()).unwrap_or_default();
            let innen = teile.as_path().to_string_lossy().into_owned();
            let im_spiel = Path::new("PS3_GAME").join("USRDIR").join("archives").join(&pak);
            self.sichern(&im_spiel)?;
            let neu = archive.join(&weg);
            ersetzen(&self.ordner.join(&im_spiel), &innen, &fs::read(&neu).map_err(bei(&neu))?)?;
        }
        for a in &m.aenderungen {
            for pak in self.archive_mit(a)? {
                let mut b = lesen(&pak, &a.datei)?;
                a.was.anwenden(&mut b, &a.datei)?;
                let weg = pak.strip_prefix(&self.ordner).map_err(|e| e.to_string())?.to_path_buf();
                self.sichern(&weg)?;
                ersetzen(&pak, &a.datei, &b)?;
            }
        }
        Ok(())
    }

    /// Spielt eine Packung eigener Fassungen ein (JSON, mit Deflate gepackt).
    fn fassungen(&self, packung: &[u8]) -> Ergebnis<()> {
        let alle: Vec<Fassung> = serde_json::from_reader(flate2::read::DeflateDecoder::new(packung)).map_err(|e| e.to_string())?;
        for f in &alle {
            let im_spiel = Path::new("PS3_GAME").join("USRDIR").join("archives").join(&f.archiv);
            let pak = self.ordner.join(&im_spiel);
            let neu = f.bauen(&lesen(&pak, &f.datei)?)?;
            self.sichern(&im_spiel)?;
            ersetzen(&pak, &f.datei, &neu)?;
        }
        Ok(())
    }

    /// Setzt zurück, spielt die `packung` der Werkstatt ein und dann die Mods
    /// in `aktiv` der Reihe nach. Geht etwas schief, ist das Spiel wieder
    /// original, und der Fehler nennt den Mod.
    pub fn anwenden(&self, packung: Option<&[u8]>, mods: &Path, aktiv: &[String]) -> Ergebnis<()> {
        self.zuruecksetzen()?;
        if let Some(Err(fehler)) = packung.map(|p| self.fassungen(p)) {
            self.zuruecksetzen()?;
            return Err(format!("Knöpfe im Spiel: {fehler}"));
        }
        for id in aktiv {
            if !sauber(id) {
                continue;
            }
            if let Err(fehler) = self.einen(&mods.join(id)) {
                self.zuruecksetzen()?;
                return Err(format!("{id}: {fehler}"));
            }
        }
        Ok(())
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    fn fassung(vorher: &[u8], nachher: &[u8]) -> Fassung {
        Fassung {
            archiv: "a.pak".into(),
            datei: "x".into(),
            vorher: pruefsumme(vorher),
            nachher: pruefsumme(nachher),
            teile: vec![Teil::Original(0, 2), Teil::Eigen("5859".into()), Teil::Original(4, 1)],
        }
    }

    #[test]
    fn fassung_aus_original_und_eigenem() {
        assert_eq!(fassung(b"abcde", b"abXYe").bauen(b"abcde").unwrap(), b"abXYe");
        assert!(fassung(b"abcde", b"abXYe").bauen(b"abcdE").is_err(), "ein anderes Original bleibt, wie es ist");
        assert!(fassung(b"abcde", b"falsch").bauen(b"abcde").is_err());
        assert!(fassung(b"abcd", b"abXYe").bauen(b"abcd").is_err(), "ein Stück hinter dem Ende");
    }
}
