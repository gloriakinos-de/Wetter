# Wetter- & Status-Cockpit (Driedorf & Bayerisch Gmain)

Automatisch aktualisiertes, passwortgeschÃ¼tztes Wetter-, Energie-, Smart-Home- und Depot-Cockpit auf Basis von GitHub Actions und GitHub Pages.

---

## Funktionen im Ãœberblick

### 1. DWD-Wetterberichte & Amtliche Warnungen
* **MOSMIX-L (10-Tage-Trend & Detailseiten):** `Mosmix_Driedorf.ps1`, `Mosmix_Gmain.ps1`, `Mosmix_Driedorf_kurz.ps1`, `Mosmix_Gmain_kurz.ps1`
* **MOSMIX-S (StÃ¼ndliche 48h-/72h-Prognose & Textberichte):** `mosmix_s.py` erzeugt die Stundengrafiken (`mosmix_s_driedorf.html`, `mosmix_s_gmain.html`), die ausfÃ¼hrlichen 48h-Textberichte (`text_driedorf.html`, `text_gmain.html`) sowie die Kompakt-Boxen auf der Startseite.
* **Niederschlags-Zugrichtung (700 hPa):** Bei vorhergesagtem Niederschlag wird Ã¼ber Open-Meteo (`wind_direction_700hPa`, ~3.000 m HÃ¶henstrÃ¶mung) automatisch die Zugrichtung ergÃ¤nzt (*z. B. â€žaus SÃ¼dwesten heranziehendâ€œ*).
* **Amtliche DWD-Wetterwarnungen:** Auswertung des DWD-CAP-Warnfeeds direkt auf der Cockpit-Startseite sowie auf den Text- und Detailseiten.

### 2. Live-Wetterstationen & Energie (Netatmo, E3/DC, OBI, RIKA)
* **Netatmo (`netatmo.py`):** Live-Messwerte sowie interaktive Tages- und 14-Tage-Verlaufsgrafiken im einheitlichen 5-Minuten-Raster (`netatmo_historie_driedorf.html`, `netatmo_historie_gmain.html`).
* **E3/DC (`e3dc_sync.py`):** Live-Leistung (PV, Batterie, Netz, Hausverbrauch) sowie Tagesverlauf (`e3dc_historie.html`).
* **OBI Energy Tracker (`obi_gmain.py`) & RIKA Pelletofen (`rika_sync.py`):** Verbrauch, Raumtemperatur und Ofenstatus fÃ¼r Bayerisch Gmain.

### 3. Smart-Home, Weidezaun & Kameras
* **FRITZ!Box Gmain (`fb_gmain.py`):** Verbindungsstatus und Smart-Home-GerÃ¤te.
* **Nuki (`nuki_sync.py`) & Vera Edge (`vera_sync.py`):** TÃ¼rschloss- und Z-Wave-Sensoren.
* **KERBL smart (`kerbl_sync.py`):** Weidezaun-Spannung und Verlaufsgrafik (`kerbl_historie.html`).
* **Ring (`ring_sync.py`):** Akkustand der Ring-Kamera.
* **Reolink 4G Ziegen-Kameras (`reolink_sync.py`):** Ãœberwachung der 5 Kameras (*Ziegen unten 2*, *Ziegen oben*, *Ziegen Mitte*, *Ziegen Eingang*, *Ziegen unten*) Ã¼ber das Gmail-Label `Reolink` samt individuellem **`âœ“ Reset`**-Button pro Kamera.

### 4. Musterdepot
* **Musterdepot (`depot_sync.py`):** Aktueller Gesamtwert, Tages-/Gesamtdifferenz und Detailstatistik (`depot_statistik.html`).

### 5. Passwortschutz
* **AES-256-GCM-VerschlÃ¼sselung (`protect_site.py`):** Alle erzeugten HTML-Seiten unter `site/` werden vor dem Deployment verschlÃ¼sselt und im Browser nach einmaliger Passworteingabe entschlÃ¼sselt.

---

## GitHub-Actions-Workflows (`.github/workflows/`)

| Workflow-Datei | AuslÃ¶ser | Aufgabe |
| :--- | :--- | :--- |
| `update.yml` | Alle 3 Stunden + Button `â†» Komplett-Lauf` | Komplett-Update (MOSMIX-L, MOSMIX-S, Netatmo, E3/DC, Smart-Home, Depot) |
| `update_hourly.yml` | StÃ¼ndlich + Button `â†» MOSMIX_S (35 Sek.)` | Schnelles Update von MOSMIX-S & DWD-Warnungen (~35 Sek.) |
| `update_netatmo.yml` | Button `â†» Netatmo & E3DC` | Live-Abruf von Netatmo, E3/DC, Smart-Home, Reolink & Depot (~45 Sek.) |
| `update_depot.yml` | Button `â†» Depot` | Isoliertes Blitz-Update nur fÃ¼r das Musterdepot (~20 Sek.) |
| `update_reolink.yml` | Buttons `âœ“ Reset` (je Kamera) | Setzt den Warnstatus der jeweiligen Reolink-4G-Kamera zurÃ¼ck |

---

## BenÃ¶tigte GitHub Secrets (`Settings â†’ Secrets and variables â†’ Actions`)

* **Seitenschutz:** `SITE_PASSWORD`
* **Netatmo:** `NETATMO_CLIENT_ID`, `NETATMO_CLIENT_SECRET`, `NETATMO_REFRESH_TOKEN`
* **E3/DC:** `E3DC_USER`, `E3DC_PASS`, `E3DC_SERIAL`
* **FRITZ!Box / OBI / RIKA / Vera:** `FB_GMAIN_URL`, `FB_GMAIN_USER`, `FB_GMAIN_PASS`, `OBI_REFRESH_TOKEN`, `RIKA_EMAIL`, `RIKA_PASSWORD`, `VERA_URL`
* **KERBL & Reolink (Gmail-IMAP):** `KERBL_EMAIL`, `KERBL_PASSWORD`, `GMAIL_USER`, `GMAIL_APP_PASSWORD`