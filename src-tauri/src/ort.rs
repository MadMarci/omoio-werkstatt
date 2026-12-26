//! Wo die Werkstatt alles hinlegt: neben ihrer exe, in `Daten`. Nichts davon
//! kommt nach %APPDATA% oder %LOCALAPPDATA%.

use std::path::PathBuf;

/// Der Name des Datenordners neben der exe.
pub const DATEN: &str = "Daten";

/// Der Ordner, in dem die exe liegt.
pub fn basis() -> tauri::Result<PathBuf> {
    let exe = std::env::current_exe()?;
    let ordner = exe.parent().ok_or_else(|| std::io::Error::from(std::io::ErrorKind::NotFound))?;
    Ok(ordner.to_path_buf())
}

/// Auch der Browser, der das Fenster zeichnet, hält seine Daten hier. Die
/// Variable geht jedem Ordner vor, den ein Programm selbst angibt.
pub fn fenster_hierher() {
    if let Ok(basis) = basis() {
        std::env::set_var("WEBVIEW2_USER_DATA_FOLDER", basis.join(DATEN).join("Fenster"));
    }
}
