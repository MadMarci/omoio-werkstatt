import "../styles/werkstatt.css";
import {
  onWerkstattFortschritt,
  werkstattAbgleichen,
  werkstattEinrichten,
  werkstattMod,
  werkstattOrdner,
  werkstattStand,
  werkstattVerknuepfung,
  werkstattZuruecksetzen,
  werkstattZurueckschreiben,
  type WerkstattStand,
} from "../api";
import { icon } from "../components/icons";
import { asksFirst, button, confirming, row, section, toggle } from "../components/settingRow";
import { store } from "../state";
import type { View } from "./view";

/// Was gerade läuft und was zuletzt gesagt wurde. Bleibt hier, weil die
/// Seite währenddessen verlassen und neu gezeichnet werden kann.
let laeuft = false;
let gesagt = "";
let fehler = false;
/// Figuren und Stände, an denen auf beiden Seiten gespielt wurde.
let beide: string[] = [];
let zeile: ((text: string) => void) | null = null;

void onWerkstattFortschritt(({ was, fertig, gesamt }) => {
  const teil = gesamt > 0 ? ` ${Math.min(100, Math.round((fertig / gesamt) * 100))} %` : "";
  gesagt = `${was} …${teil}`;
  zeile?.(gesagt);
});

function neu(): void {
  if (store.get().view === "werkstatt") store.redraw();
}

/// `arbeit` sagt selbst, was am Ende dasteht.
async function tun(anfang: string, arbeit: () => Promise<string>): Promise<void> {
  if (laeuft) return;
  laeuft = true;
  fehler = false;
  beide = [];
  gesagt = anfang;
  neu();
  try {
    gesagt = await arbeit();
  } catch (err) {
    fehler = true;
    gesagt = typeof err === "string" ? err : "Das hat nicht geklappt.";
  }
  laeuft = false;
  neu();
}

const zwei = (n: number) => String(n).padStart(2, "0");

/// Die Zeit am Ort, so wie sie in einem Ordnernamen stehen kann.
function zeit(): string {
  const d = new Date();
  return `${d.getFullYear()}-${zwei(d.getMonth() + 1)}-${zwei(d.getDate())} ${zwei(d.getHours())}-${zwei(d.getMinutes())}`;
}

const wann = (sekunden: number | null) =>
  sekunden ? new Date(sekunden * 1000).toLocaleString("de-DE", { dateStyle: "short", timeStyle: "short" }) : "noch nie";

/// Die Namen, die das Spiel seinen Ständen gibt, sagen niemandem etwas.
function lesbar(name: string): string {
  if (/^BLES01860.*OPTIONS$/.test(name)) return "SWAP Force: Optionen";
  if (name.startsWith("BLES01860")) return "SWAP Force: Spielstand";
  if (name.startsWith("BLES01272")) return "Spyro's Adventure: Spielstand";
  return name;
}

const aufgezaehlt = (namen: string[]) => {
  const alle = [...new Set(namen.map(lesbar))];
  return alle.length > 6 ? `${alle.slice(0, 6).join(", ")} und ${alle.length - 6} weitere` : alle.join(", ");
};

function zurueckschreiben(wie: "fragen" | "lassen" | "ersetzen"): Promise<void> {
  return tun("Vergleicht die Stände …", async () => {
    const { geschrieben, beide: doppelt } = await werkstattZurueckschreiben(zeit(), wie);
    if (wie === "fragen" && doppelt.length) {
      beide = doppelt;
      return "";
    }
    if (!geschrieben.length) return "Es gibt nichts Neues zum Zurückschreiben.";
    return `In deinem Omoio aktualisiert: ${aufgezaehlt(geschrieben)}.`;
  });
}

function grosserKnopf(richtung: "holen" | "zurueck", titel: string, text: string): HTMLButtonElement {
  const b = document.createElement("button");
  b.className = `wk-knopf ${richtung}`;
  b.innerHTML = `<span class="wk-pfeil">${icon("arrow-left")}</span><span class="wk-text"><span class="wk-titel"></span><span class="wk-unter"></span></span>`;
  b.querySelector(".wk-titel")!.textContent = titel;
  b.querySelector(".wk-unter")!.textContent = text;
  b.disabled = laeuft;
  return b;
}

function seite(art: "omoio" | "werkstatt", name: string, text: string): HTMLElement {
  const el = document.createElement("div");
  el.className = `wk-seite ${art}`;
  el.innerHTML = `<span class="wk-bild">${icon(art === "omoio" ? "gamepad-2" : "hammer")}</span><b></b><span class="wk-unter"></span>`;
  el.querySelector("b")!.textContent = name;
  el.querySelector(".wk-unter")!.textContent = text;
  return el;
}

function spielstaende(stand: WerkstattStand): HTMLElement {
  const feld = document.createElement("div");
  feld.className = "wk-tausch";

  const holen = grosserKnopf("holen", "Spielstände holen", "Omoio → Werkstatt");
  const holText = holen.querySelector<HTMLElement>(".wk-titel")!;
  let sicher = 0;
  holen.onclick = () => {
    // Was hier neuer ist, würde ersetzt. Dann fragt der Knopf erst nach.
    if (stand.offen > 0 && !sicher) {
      holText.textContent = "Fortschritt hier ersetzen?";
      holen.classList.add("armed");
      sicher = window.setTimeout(() => {
        sicher = 0;
        holText.textContent = "Spielstände holen";
        holen.classList.remove("armed");
      }, 4000);
      return;
    }
    clearTimeout(sicher);
    void tun("Holt die Spielstände …", async () => {
      await werkstattAbgleichen(zeit());
      return "Spielstände und Figuren sind da.";
    });
  };
  const zurueck = grosserKnopf("zurueck", "Zurückschreiben", "Werkstatt → Omoio");
  zurueck.onclick = () => zurueckschreiben("fragen");

  const mitte = document.createElement("div");
  mitte.className = "wk-mitte";
  mitte.append(holen, zurueck);
  const neues = stand.offen === 1 ? "1 neuer Stand" : `${stand.offen} neue Stände`;
  feld.append(
    seite("omoio", "Dein Omoio", `Zurückgeschrieben: ${wann(stand.zurueck)}`),
    mitte,
    seite("werkstatt", "Werkstatt", stand.offen ? `${neues} seit dem Abgleich` : `Alles abgeglichen`)
  );
  return feld;
}

function frage(): HTMLElement {
  const el = document.createElement("div");
  el.className = "wk-frage";
  el.setAttribute("role", "alert");
  const text = document.createElement("div");
  const kopf = document.createElement("b");
  kopf.textContent = "Hier wurde auf beiden Seiten gespielt";
  const was = document.createElement("p");
  was.textContent = `${aufgezaehlt(beide)}. Bisher wurde nichts geschrieben. Welcher Stand soll in deinem Omoio gelten?`;
  text.append(kopf, was);
  const knoepfe = document.createElement("div");
  knoepfe.className = "wk-frage-knoepfe";
  const ersetzen = button("Werkstatt gilt", () => {});
  asksFirst(ersetzen, "Wirklich ersetzen?", "Schreibt …", () => zurueckschreiben("ersetzen"));
  knoepfe.append(
    button("Omoio behalten, Rest schreiben", () => zurueckschreiben("lassen")),
    ersetzen,
    button("Abbrechen", () => {
      beide = [];
      neu();
    })
  );
  el.append(text, knoepfe);
  return el;
}

export async function renderWerkstatt(): Promise<View> {
  const stand = await werkstattStand();
  const content = document.createElement("div");
  content.className = "hw";

  const melden = document.createElement("p");
  melden.className = "wk-meldung";
  melden.setAttribute("role", "status");
  melden.classList.toggle("bad", fehler);
  melden.textContent = gesagt;
  zeile = (text) => (melden.textContent = text);

  if (!stand.eingerichtet) {
    const los = row(
      "Einrichten",
      stand.omoio_da
        ? "Kopiert Emulator, Einstellungen, Figuren und Spielstände aus deinem Omoio und packt SWAP Force aus. Braucht etwa 15 GB und ein paar Minuten. Dein Omoio wird dabei nur gelesen."
        : "Auf diesem Computer wurde kein Omoio gefunden."
    );
    const knopf = button(laeuft ? "Läuft …" : "Jetzt einrichten", () =>
      tun("Es geht los …", async () => {
        await werkstattEinrichten();
        return "Fertig! Du findest SWAP Force jetzt in der Bibliothek.";
      })
    );
    knopf.disabled = laeuft || !stand.omoio_da;
    los.right.append(knopf);
    content.append(melden, section("Erster Start", los.row));
    return { title: "Werkstatt", subtitle: "Deine Spielwiese neben dem richtigen Omoio", content };
  }

  const mods = stand.mods.map((mod) => {
    const eine = row(mod.name, mod.beschreibung);
    if (mod.fehler) {
      eine.say(mod.fehler, eine.right);
      return eine.row;
    }
    const schalter = toggle(mod.an, (an) =>
      tun(`${mod.name} wird ${an ? "eingeschaltet" : "ausgeschaltet"} …`, async () => {
        await werkstattMod(mod.id, an);
        return `${mod.name} ist ${an ? "an" : "aus"}.`;
      })
    );
    schalter.disabled = laeuft;
    eine.right.append(schalter);
    return eine.row;
  });
  const ordner = row("Mods-Ordner", "Jeder Mod ist ein eigener Ordner. Neue erscheinen, wenn du diese Seite neu öffnest.");
  ordner.right.append(button("Öffnen", () => werkstattOrdner()));

  const zurueck = row("Spiel zurücksetzen", "Schaltet alle Mods aus und stellt das Originalspiel wieder her. Spielstände bleiben.");
  const zurueckKnopf = confirming("Zurücksetzen", "Alle Mods ausschalten?", "Setzt zurück …", () =>
    tun("Setzt zurück …", async () => {
      await werkstattZuruecksetzen();
      return "Das Spiel ist wieder original.";
    })
  );
  zurueckKnopf.disabled = laeuft;
  zurueck.right.append(zurueckKnopf);

  const link = row("Desktop-Verknüpfung", "Legt „Omoio Werkstatt“ auf den Desktop. Das Programm selbst bleibt in seinem Ordner.");
  link.right.append(
    button("Anlegen", () =>
      werkstattVerknuepfung().then(
        () => link.say("Liegt jetzt auf dem Desktop."),
        (err) => link.say(typeof err === "string" ? err : "Das hat nicht geklappt.", link.right)
      )
    )
  );

  const h = document.createElement("h2");
  h.className = "wk-h";
  h.textContent = "Spielstände";
  const hinweis = document.createElement("p");
  hinweis.className = "wk-hinweis";
  hinweis.textContent = "Vor jedem Kopieren wird der Stand, der ersetzt wird, unter „Sicherungen“ aufgehoben.";
  content.append(h, spielstaende(stand), melden, ...(beide.length ? [frage()] : []), hinweis);
  content.append(section("Mods für SWAP Force", ...mods, ordner.row, zurueck.row), section("Programm", link.row));
  return { title: "Werkstatt", subtitle: "Deine Spielwiese neben dem richtigen Omoio", content };
}
