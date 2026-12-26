import "../styles/werkstatt.css";
import { werkstattKnoepfe, werkstattStand, type Knoepfe } from "../api";
import { segmented } from "./place";
import { row } from "./settingRow";
import { openSheet } from "./sheet";

/// Das Spiel, für das die Werkstatt eigene Einstellungen hat: SWAP Force, PS3.
export const WERKSTATT_SPIEL = "BLES01860";

export const KNOEPFE: [Knoepfe, string][] = [
  ["playstation", "PlayStation"],
  ["xbox", "Xbox"],
  ["nintendo", "Nintendo"],
];

export const knoepfeName = (art: Knoepfe) => KNOEPFE.find(([wert]) => wert === art)![1];

const ZEIGT: Record<Knoepfe, string> = {
  playstation: "Kreuz, Kreis, Quadrat, Dreieck, L1, R1, L2 und R2, wie auf der Disc.",
  xbox: "A, B, X, Y, LB, RB, LT und RT.",
  nintendo: "B, A, Y, X, L, R, ZL und ZR, nach der Lage auf einem Nintendo-Controller.",
};

/// Die Einstellungen der Werkstatt für SWAP Force. Jede gilt sofort, das
/// Spiel muss dafür zu sein.
export async function openModSettings(onChanged: () => void): Promise<void> {
  const stand = await werkstattStand();
  let arbeitet = false;
  // Mitten im Umbau der Spieldateien bleibt das Fenster offen, damit man
  // sieht, wie es ausging.
  const { sheet, close } = openSheet("Mod Settings", () => {
    if (!arbeitet) close();
  }, "wide");
  sheet.innerHTML = `
    <div class="sheet-h">Mod Settings</div>
    <div class="sheet-p">Nur für SWAP Force in der Werkstatt. Gilt ab dem nächsten Start des Spiels.</div>
  `;
  const knoepfe = row("Knöpfe im Spiel", "");
  knoepfe.row.classList.add("wk-wahl");
  const hinweis = knoepfe.row.querySelector<HTMLElement>(".setting-hint")!;
  const fertig = document.createElement("button");
  fertig.className = "btn solid";
  fertig.textContent = "Fertig";
  fertig.onclick = close;

  let jetzt = stand.knoepfe;
  const zeigen = () => {
    hinweis.textContent = `${ZEIGT[jetzt]} Ändert nur die Bilder, nicht die Belegung.`;
    const wahl = segmented("Knöpfe im Spiel", KNOEPFE, jetzt, (art) => void waehlen(art));
    for (const knopf of wahl.querySelectorAll("button")) knopf.disabled = arbeitet || !stand.eingerichtet;
    fertig.disabled = arbeitet;
    knoepfe.right.replaceChildren(wahl);
  };
  async function waehlen(art: Knoepfe): Promise<void> {
    if (arbeitet || art === jetzt) return;
    const vorher = jetzt;
    arbeitet = true;
    jetzt = art;
    zeigen();
    knoepfe.say("Wird eingebaut …");
    let sagen: [string, HTMLElement?];
    try {
      jetzt = (await werkstattKnoepfe(art)).knoepfe;
      sagen = [`${knoepfeName(jetzt)} ist eingestellt.`];
    } catch (err) {
      jetzt = await werkstattStand().then((s) => s.knoepfe, () => vorher);
      sagen = [typeof err === "string" ? err : "Das hat nicht geklappt.", knoepfe.right];
    }
    arbeitet = false;
    zeigen();
    knoepfe.say(...sagen);
    onChanged();
    knoepfe.right.querySelector<HTMLElement>('[aria-pressed="true"]')?.focus();
  }
  zeigen();
  if (!stand.eingerichtet) knoepfe.say("Richte zuerst die Werkstatt ein, auf der Seite „Werkstatt“.");

  const fuss = document.createElement("div");
  fuss.className = "sheet-foot";
  const knoepfeUnten = document.createElement("div");
  knoepfeUnten.className = "sheet-actions";
  knoepfeUnten.append(fertig);
  fuss.append(document.createElement("span"), knoepfeUnten);
  sheet.append(knoepfe.row, fuss);
}
