# Cockpit â€“ Wetter, Energie, Smart-Home & Depot (Driedorf & Bayerisch Gmain)

Vollautomatisches, passwortgeschÃ¼tztes Informations- und Steuerungs-Cockpit fÃ¼r die Standorte **Driedorf (Westerwald)** und **Bayerisch Gmain (Berchtesgadener Land)** auf Basis von **GitHub Actions** und **GitHub Pages**.

---

## 1. Architektur & Ablauf

1. **Datenerfassung (Python & PowerShell):** Zeitgesteuerte sowie manuell per Button auslÃ¶sbare Workflows rufen Wetterdaten (DWD OpenData, Open-Meteo), Smart-Home-Schnittstellen (Netatmo, E3/DC, FRITZ!Box, Nuki, Vera Edge, KERBL, OBI, RIKA, Ring), Gmail-IMAP (Reolink 4G) sowie Depotkurse ab.
2. **HTML-Generierung (`site/`):** Alle Ãœbersichts-, Diagramm- und Steuerungsseiten werden als statische, mobiloptimierte HTML/SVG-Seiten im Ordner `site/` erzeugt und Ã¼ber den GitHub-Actions-Cache zwischen den LÃ¤ufen zusammengefÃ¼hrt.
3. **Clientseitiger Passwortschutz (`protect_site.py`):** SÃ¤mtliche HTML-Dateien unter `site/` werden vor dem Deployment mit **AES-256-GCM** (PBKDF2) verschlÃ¼sselt. Im Browser genÃ¼gt eine einmalige Eingabe des Zugangspassworts (`localStorage`).
4. **VerÃ¶ffentlichung:** Ãœber `actions/deploy-pages` wird `site/` automatisch auf GitHub Pages bereitgestellt.

---

## 2. Funktionsbereiche im Detail

### A. DWD-Wetterberichte, 10-Tage-Grafiken & Amtliche Warnungen
* **DWD MOSMIX-L (`Mosmix_Driedorf.ps1`, `Mosmix_Gmain.ps1`, `Mosmix_Driedorf_kurz.ps1`, `Mosmix_Gmain_kurz.ps1`):**
  * 10-Tage-Wettervorhersage fÃ¼r Driedorf (`L409`) und Bayerisch Gmain (`10751`) als Kurz- und Detailansicht (`mosmix_driedorf.html`, `mosmix_gmain.html`, `mosmix_driedorf_kurz.html`, `mosmix_gmain_kurz.html`).
  * EnthÃ¤lt Temperaturverlauf (inkl. Unsicherheitsbereich `E_TTT`), Niederschlag, Schneedecke, WindbÃ¶en mit Richtungspfeilen, Luftdruck, BewÃ¶lkung (hoch/mittel/tief), Sonnenscheindauer und PV-Ertragsprognose (`13,75 kWp` in Driedorf).
* **DWD MOSMIX-S (`mosmix_s.py`):**
  * StÃ¼ndliche 240h-Prognose (`MOSMIX_S_LATEST_240.kmz`) fÃ¼r Driedorf (`L409`) und Bayerisch Gmain (`P991`).
  * Erzeugt die interaktive Stundengrafik (72h) sowie die 5-teilige **10-Tage-Grafik (alle 240 Stunden)** inkl. Wolken-Panel (`mosmix_s_driedorf.html`, `mosmix_s_gmain.html`) und separaten Einzelansichten fÃ¼r neue Fenster (`grafik10_driedorf.html`, `grafik10_gmain.html`).
  * Erzeugt zusÃ¤tzlich die 48h-Textberichte (`text_driedorf.html`, `text_gmain.html`) sowie die kompakten Startseiten-Boxen.
* **Niederschlags-Zugrichtung (700 hPa):**
  * Bei vorhergesagtem Regen oder Schnee wird Ã¼ber Open-Meteo (`wind_direction_700hPa`, ca. 3.000 m HÃ¶henstrÃ¶mung) automatisch die Zugrichtung ergÃ¤nzt (*z. B. â€žaus SÃ¼dwesten heranziehendâ€œ*).
* **Amtliche DWD-Wetterwarnungen (`dwd_mail.py` & `mosmix_s.py`):**
  * Auswertung des offiziellen DWD-CAP-Warnfeeds (`COMMUNEUNION_DWD_STAT`).
  * Aktive Warnungen erscheinen mit rotem Warnpunkt direkt auf der Cockpit-Startseite unter dem jeweiligen Ort sowie auf den Text- und Detailseiten.

### B. Wetterstationen & Energie (Netatmo, E3/DC, OBI, RIKA)
* **Netatmo (`netatmo.py`):**
  * Live-AuÃŸentemperatur, Luftfeuchtigkeit, Luftdruck, Regen (1h / 24h), Wind/BÃ¶en und Innenraumwerte fÃ¼r Driedorf und Bayerisch Gmain.
  * Interaktive Tages- (im einheitlichen 5-Minuten-Raster) und 14-Tage-Verlaufsgrafiken (`netatmo_historie_driedorf.html`, `netatmo_historie_gmain.html`).
* **E3/DC Hauskraftwerk (`e3dc_sync.py`):**
  * Live-Leistungswerte fÃ¼r PV-Erzeugung, Hausverbrauch, Batterieladestand (`%`) und Netzbezug/-einspeisung inkl. Tagesverlaufsgrafik (`e3dc_historie.html`).
* **OBI Energy Tracker (`obi_gmain.py`):**
  * Aktuelle Leistungsaufnahme und Tagesverbrauch in Bayerisch Gmain.
* **RIKA Pelletofen (`rika_sync.py` & `rika_set.py`):**
  * Status, Raum- und Solltemperatur sowie Fernsteuerung (`rika_steuerung.html`, `set_rika.yml`).

### C. Smart-Home, Weidezaun & Kameras
* **Nuki Smart Locks (`nuki_sync.py` & `nuki_set.py`):**
  * Live-Sync (`POST /smartlock/{id}/sync`) und Statusanzeige (`Abgeschlossen` / `Aufgeschlossen`) fÃ¼r **Oben**, **Unten** (Driedorf) und **Gmain** inkl. Zeitstempel des letzten Schaltvorgangs (`seit TT.MM. HH:MM`), Batteriestand, Offline-Erkennung (`serverState`) und Fernsteuerung (`nuki_steuerung.html`, `set_nuki.yml`).
* **Vera Edge Z-Wave (`vera_sync.py` & `vera_scene.py`):**
  * StÃ¼ndliche sowie manuelle PrÃ¼fung von Erreichbarkeit, Luup-Dienst (`sdata`) und Garagentormelder (ID 34) inkl. PrÃ¼f-Zeitstempel (`OK (Check: TT.MM. HH:MM Uhr)`), Absturz-/Timeout-Warnung und Szenensteuerung (`vera_steuerung.html`, `run_vera_scene.yml`).
* **FRITZ!Box Gmain (`fb_gmain.py`):**
  * Verbindungsstatus und Smart-Home-Schaltsteckdosen/-Sensoren in Bayerisch Gmain.
* **KERBL smart Weidezaun (`kerbl_sync.py`):**
  * Aktuelle Zaunspannung (`kV`), Batteriestatus und Verlaufsgrafik (`kerbl_historie.html`).
* **Ring Kamera (`ring_sync.py`):**
  * Akkustand der Ring-Kamera.
* **Reolink 4G Ziegen-Kameras (`reolink_sync.py`):**
  * Ãœberwachung der 5 Kameras (*Ziegen unten 2*, *Ziegen oben*, *Ziegen Mitte*, *Ziegen Eingang*, *Ziegen unten*) per IMAP (`readonly`) Ã¼ber das Gmail-Label `Reolink`.
  * Zeigt pro Kamera `OK` oder `Akku schwach!` sowie einen eigenen **`âœ“ Reset`**-Button (`update_reolink.yml`), der den jeweiligen Kamera-Zeitstempel dauerhaft in `site/.reolink_reset.json` speichert.

### D. Musterdepot
* **Depot-Synchronisation (`depot_sync.py`):**
  * Aktueller Gesamtwert, TagesverÃ¤nderung, Gesamtgewinn/-verlust und DetailÃ¼bersicht (`depot_statistik.html`).

---

## 3. GitHub-Actions-Workflows (`.github/workflows/`)

| Workflow | AuslÃ¶ser | Beschreibung |
| :--- | :--- | :--- |
| `update.yml` | Alle 3 Stunden + Button `â†» Komplett-Lauf` | VollstÃ¤ndiges Update aller Wetterberichte, Sensoren, Smart-Home-GerÃ¤te und Depotdaten |
| `update_hourly.yml` | StÃ¼ndlich + Button `â†» MOSMIX_S (35 Sek.)` | Schnelles Update von MOSMIX-S, 10-Tage-Grafik, DWD-Warnungen und Vera-Edge-Check |
| `update_netatmo.yml` | Button `â†» Netatmo & E3DC` | Live-Abruf von Netatmo, E3/DC, Smart-Home, Reolink und Musterdepot |
| `refresh_home.yml` | Button `â†» RIKA / Nuki / Vera` | Schneller Einzel-Abruf fÃ¼r RIKA, Nuki und Vera Edge |
| `update_depot.yml` | Button `â†» Depot` | Isoliertes Blitz-Update nur fÃ¼r das Musterdepot (~20 Sek.) |
| `update_reolink.yml` | Buttons `âœ“ Reset` (je Kamera) | Setzt den Akku-Warnstatus der ausgewÃ¤hlten Reolink-4G-Kamera zurÃ¼ck |
| `set_nuki.yml` / `set_rika.yml` / `run_vera_scene.yml` | Steuerungsseiten (`*_steuerung.html`) | FÃ¼hrt Schaltbefehle fÃ¼r Nuki, RIKA oder Vera-Edge-Szenen aus |

---

## 4. Ãœbersicht der GitHub Secrets

Alle Zugangsdaten liegen verschlÃ¼sselt unter **Settings â†’ Secrets and variables â†’ Actions**:

* **Seitenschutz:** `SITE_PASSWORD`
* **Netatmo:** `NETATMO_CLIENT_ID`, `NETATMO_CLIENT_SECRET`, `NETATMO_REFRESH_TOKEN`
* **E3/DC:** `E3DC_USER`, `E3DC_PASS`, `E3DC_SERIAL`
* **FRITZ!Box / OBI / RIKA:** `FB_GMAIN_URL`, `FB_GMAIN_USER`, `FB_GMAIN_PASS`, `OBI_REFRESH_TOKEN`, `RIKA_EMAIL`, `RIKA_PASSWORD`
* **Nuki & Vera Edge:** `NUKI_TOKEN` / `NUKI_API_TOKEN`, `VERA_URL`
* **KERBL & Gmail (Reolink / DWD-Mail):** `KERBL_EMAIL`, `KERBL_PASSWORD`, `GMAIL_USER`, `GMAIL_APP_PASSWORD`