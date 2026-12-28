# Wetter- & Smart-Home-Cockpit (Driedorf & Bayerisch Gmain)

Vollautomatisches Wetter-, Energie- und Smart-Home-Cockpit auf GitHub Pages mit DWD-Vorhersagen, amtlichen DWD-Unwetterwarnungen (inkl. E-Mail-Alarm), 16-Tage-Modellvergleich sowie Live-Daten und Steuerung fÃ¼r RIKA Firenet, Netatmo, E3/DC S10, FRITZ!Box und OBI Energy Tracker.

---

## Hauptfunktionen

* **Cockpit-Startseite (`make_index.ps1` -> `site/index.html`):**
  * Ãœbersichtskarten fÃ¼r **Driedorf** und **Bayerisch Gmain** mit laufenden Zeitstempeln und Warn-Badges (`!`) bei aktiven DWD-Unwetterwarnungen
  * **3 Schnellstart-Buttons:** `â†» MOSMIX_S (35 Sek.)`, `â†» Netatmo & E3DC` und `â†» Komplett-Lauf`
  * Automatischer Seiten-Reload alle **15 Minuten** (mit Live-Countdown)
* **DWD MOSMIX Detail & Kompakt (`Mosmix_*.ps1`):**
  * 48h-Stundenverlauf + 10-Tage-Prognose fÃ¼r **Driedorf (`L409`)** und **Bayerisch Gmain (`P991`)**
  * Integrierte **amtliche DWD-Wetterwarnungen** (OpenData CAP `COMMUNEUNION_DWD_STAT`) getrennt nach Gemeindecodes (`806532004` Driedorf / `809172115` Bayerisch Gmain)
* **DWD-Unwetterwarnungen per E-Mail (`dwd_mail.py`):**
  * StÃ¼ndliche PrÃ¼fung auf neue amtliche DWD-Warnungen fÃ¼r **Driedorf** und **Bayerisch Gmain**
  * Versand genau **einer** E-Mail pro neuer Warn-ID Ã¼ber Gmail SMTP (Doppelversand-Sperre Ã¼ber `site/.dwd_mail_sent.json`, solange die Warnung aktiv bleibt)
* **StÃ¼ndlicher DWD MOSMIX_S & 48h-Textbericht (`mosmix_s.py`):**
  * StÃ¼ndlich aktualisierte Grafiken (`mosmix_s_*.html`) sowie kompakte, grafikfreie **48h-Textberichte** (`text_*.html`)
* **16-Tage-Trendvergleich (`langfrist_Driedorf.ps1`, `Langfrist_Gmain.ps1`, `mosmix_12d.py`):**
  * Modellvergleich zwischen **NOAA GFS (16d)**, **ECMWF IFS (15d)**, **ECMWF AIFS KI (15d)** und **DWD MOSMIX (bis 12d, Violett)**
* **Musterdepot (`depot.json`, `depot_sync.py`, `depot_statistik.html`):**
  * Aktueller Gesamtwert &amp; Tagesver&auml;nderung in EUR oberhalb von Driedorf sowie eigene Statistikseite (`depot_statistik.html`)
  * Positionen &amp; St&uuml;ckzahlen sind jederzeit direkt auf GitHub in `depot.json` editierbar
* **Vera Edge Z-Wave (`vera_sync.py`, `vera_scene.py`, `vera_steuerung.html`):**
  * Garagentor-Status (`Geschlossen` / `Offen`) unter Driedorf &amp; Szenen-Ausl&ouml;sung (*Garage &ouml;ffnen / schlie&szlig;en*)
* **Nuki T&uuml;rschl&ouml;sser (`nuki_sync.py`, `nuki_set.py`, `nuki_steuerung.html`):**
  * StÃ¼ndliche Status- & Batterieanzeige (%) fÃ¼r **Oben** & **Unten** (Driedorf) sowie **Gmain** (Bayerisch Gmain)
  * Steuerung fÃ¼r Driedorf (**AbschlieÃŸen**, **AufschlieÃŸen**, **TÃ¼r Ã¶ffnen**) Ã¼ber den lokalen GerÃ¤te-Token
* **RIKA Firenet PelletÃ¶fen Driedorf (`rika_sync.py`, `rika_set.py`):**
  * Live-Status fÃ¼r **Como** und **mein Ofen (Induo)** inkl. Erkennung von **Externe Anforderung**, **Scheitholz / Pellets**, Heizleistung (%), Raumtemperatur und Pelletverbrauch
  * Steuerungsseite (`rika_steuerung.html`) zum Verstellen der **Heizleistung (30 % â€“ 100 %)** und **Ein-/Ausschalten**
* **Netatmo Wetterstationen & Raumklima (`netatmo.py`, `netatmo_set.py`):**
  * AuÃŸenstationen Driedorf & Bayerisch Gmain, 24h-Verlaufsgrafik (1260 px Breite) & 14-Tage-Historie
  * Raumtemperaturen & Thermostate fÃ¼r alle **5 RÃ¤ume** inkl. Zwischenspeicher und Sollwert-Steuerung (`thermostat_steuerung.html`)
* **E3/DC S10 Hauskraftwerk (`e3dc_sync.py`):**
  * Live-Leistung (PV, Hausverbrauch, Netz, Speicher-SOC) sowie Tages- & 30-Tage-Bilanz (`e3dc_vergleich.html`)
* **FRITZ!Box & OBI Energy Tracker Bayerisch Gmain (`fb_gmain.py`, `fb_gmain_set.py`, `obi_gmain.py`):**
  * Live-Status und Sollwert-Steuerung (`gmain_thermostat.html`) der 4 HeizkÃ¶rper-Thermostate sowie StromzÃ¤hler-Auswertung
* **RÃ¼ckblicke & Zugriffsschutz (`rueckblick_*.html`, `protect_site.py`):**
  * Automatische Sicherung der 04-Uhr- und 10-Uhr-LÃ¤ufe sowie Passwortschutz + `noindex`-Sperre

---

## Automatisierte Cron-Jobs & Steuer-Workflows (`.github/workflows/`)

| Workflow-Datei | Name in GitHub Actions | Zeitplan (UTC) | AusfÃ¼hrungszeiten (MEZ / Winterzeit) | Aufgabe |
| :--- | :--- | :--- | :--- | :--- |
| **`update.yml`** | **Wetter Update** | `25 4,7,10,13,16,19,22 * * *` | **05:25, 08:25, 11:25, 14:25, 17:25, 20:25, 23:25 Uhr** (alle 3 Std.) | DWD MOSMIX Detail & Kompakt (inkl. Warnungen), 16d-Trend (+12d MOSMIX), 04h/10h-RÃ¼ckblicke, Startseite, Netatmo & Pages-Deploy |
| **`update_hourly.yml`** | **Wetter Stuendlich** | `15 * * * *` | **Jede Stunde um :15** (00:15 â€“ 23:15 Uhr) | StÃ¼ndliches `MOSMIX_S`, 48h-Textberichte, **DWD-Warnmail-PrÃ¼fung (`dwd_mail.py`)**, Startseite, Netatmo & Pages-Deploy |
| **`update_netatmo.yml`** | **Netatmo & E3DC Live** | `*/15 * * * *` | **Alle 15 Minuten** (`:00`, `:15`, `:30`, `:45`) | Live-Abruf fÃ¼r **Netatmo**, **E3/DC S10**, **FRITZ!Box Gmain**, **OBI Energy Tracker** und **RIKA PelletÃ¶fen** + Pages-Deploy |
| **`refresh_home.yml`** | **RIKA, Nuki &amp; Vera Schnell-Update** | *Manuell / Cockpit-Button* | Bei Klick auf **&#8635; RIKA / Nuki / Vera** | Aktualisiert gezielt &Ouml;fen, Schl&ouml;sser &amp; Garage |
| **`run_vera_scene.yml`** | **Vera Edge Szene starten** | *Manuell / Cockpit-Button* | Bei Klick auf **Szenen** (`vera_steuerung.html`) | L&ouml;st Garagen-Szenen in Driedorf aus |
| **`set_nuki.yml`** | **Nuki Driedorf steuern** | *Manuell / Cockpit-Button* | Bei Klick auf **Steuern** (`nuki_steuerung.html`) | SchlieÃŸt oder Ã¶ffnet **Oben** / **Unten** in Driedorf |
| **`set_rika.yml`** | **RIKA Ofen steuern** | *Manuell / Cockpit-Button* | Bei Klick auf **Steuern** (`rika_steuerung.html`) | Setzt Heizleistung (30â€“100 %) oder Ein/Aus fÃ¼r *Como* / *mein Ofen* und aktualisiert sofort das Cockpit |
| **`set_thermostat.yml`** | **Heizung Sollwert setzen** | *Manuell / Cockpit-Button* | Bei Klick auf **Sollwert Ã¤ndern** (Driedorf) | Stellt Soll-Temperatur oder Zeitplan fÃ¼r Netatmo-Thermostate ein |
| **`set_gmain_thermostat.yml`** | **Gmain Thermostat setzen** | *Manuell / Cockpit-Button* | Bei Klick auf **Sollwert Ã¤ndern** (Gmain) | Stellt Soll-Temperatur fÃ¼r die FRITZ!Box-Thermostate in Bayerisch Gmain ein |

---

## Erforderliche GitHub Secrets

* **Zugriffsschutz:** `SITE_PASS`
* **Netatmo:** `NETATMO_CLIENT_ID`, `NETATMO_CLIENT_SECRET`, `NETATMO_REFRESH_TOKEN`
* **E3/DC S10:** `E3DC_USER`, `E3DC_PASS`, `E3DC_SERIAL`
* **Musterdepot (`depot.json`, `depot_sync.py`, `depot_statistik.html`):**
  * Aktueller Gesamtwert &amp; Tagesver&auml;nderung in EUR oberhalb von Driedorf sowie eigene Statistikseite (`depot_statistik.html`)
  * Positionen &amp; St&uuml;ckzahlen sind jederzeit direkt auf GitHub in `depot.json` editierbar
* **Vera Edge Z-Wave (`vera_sync.py`, `vera_scene.py`, `vera_steuerung.html`):**
  * Garagentor-Status (`Geschlossen` / `Offen`) unter Driedorf &amp; Szenen-Ausl&ouml;sung (*Garage &ouml;ffnen / schlie&szlig;en*)
* **Nuki T&uuml;rschl&ouml;sser (`nuki_sync.py`, `nuki_set.py`, `nuki_steuerung.html`):**
  * StÃ¼ndliche Status- & Batterieanzeige (%) fÃ¼r **Oben** & **Unten** (Driedorf) sowie **Gmain** (Bayerisch Gmain)
  * Steuerung fÃ¼r Driedorf (**AbschlieÃŸen**, **AufschlieÃŸen**, **TÃ¼r Ã¶ffnen**) Ã¼ber den lokalen GerÃ¤te-Token
* **RIKA Firenet:** `RIKA_EMAIL`, `RIKA_PASSWORD`
* **Nuki Web API:** `NUKI_API_TOKEN`
* **Vera Edge (lokal / MyFRITZ!):** `VERA_URL`
* **FRITZ!Box & OBI (Gmain):** `FB_GMAIN_URL`, `FB_GMAIN_USER`, `FB_GMAIN_PASS`, `OBI_REFRESH_TOKEN`
* **DWD-Warnmail (Gmail SMTP):** `SMTP_HOST` (`https://gmail.com`), `SMTP_PORT` (`587`), `SMTP_USER`, `SMTP_PASS` (Google App-Passwort), `MAIL_TO`