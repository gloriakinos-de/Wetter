# Wetter-Cockpit (Driedorf & Bayerisch Gmain)

Automatisches Wetter- & Smart-Home-Cockpit auf GitHub Pages mit DWD-Vorhersagen, amtlichen DWD-Unwetterwarnungen, 16-Tage-Modellvergleich sowie Live-Daten von Netatmo und E3/DC S10.

---

## Hauptfunktionen

* **Cockpit-Startseite (`make_index.ps1` -> `site/index.html`):**
  * Ãœbersichtskarten fÃ¼r **Driedorf** und **Bayerisch Gmain** mit laufenden Stand-Angaben
  * Rotes Ausrufezeichen (`!`) hinter dem Ortsnamen, sobald eine amtliche DWD-Wetterwarnung aktiv ist
  * **3 Schnellstart-Buttons:** `â†» MOSMIX_S (35 Sek.)`, `â†» Netatmo & E3DC` und `â†» Komplett-Lauf`
  * Automatischer Seiten-Reload alle **15 Minuten** (mit Live-Countdown)
* **DWD MOSMIX Detail & Kompakt (`Mosmix_*.ps1`):**
  * 48h-Stundenverlauf + 10-Tage-Prognose fÃ¼r **Driedorf (`L409`)** und **Bayerisch Gmain (`P991`)**
  * Integrierte **amtliche DWD-Wetterwarnungen** (OpenData CAP `COMMUNEUNION_DWD_STAT`) getrennt nach Warnzellen (`806532004` Driedorf / `809172115` Bayerisch Gmain)
* **StÃ¼ndlicher DWD MOSMIX_S & 48h-Textbericht (`mosmix_s.py`):**
  * StÃ¼ndlich aktualisierte Grafiken (`mosmix_s_*.html`) sowie kompakte, grafikfreie **48h-Textberichte** (`text_*.html`) fÃ¼r unterwegs
* **16-Tage-Trendvergleich (`langfrist_Driedorf.ps1`, `Langfrist_Gmain.ps1`, `mosmix_12d.py`):**
  * Vergleich der Globalmodelle **NOAA GFS (16 Tage)**, **ECMWF IFS (15 Tage)** und **ECMWF AIFS KI (15 Tage)**
  * **DWD MOSMIX** als eigene violette Vergleichslinie fÃ¼r die ersten bis zu **12 Tage** in allen Grafiken
* **Netatmo Wetterstationen & Raumklima (`netatmo.py`):**
  * Live-Werte & 24h-Verlaufsgrafik (1260 px Breite) + 14-Tage-Historie fÃ¼r **Driedorf** und **Bayerisch Gmain**
  * Raumtemperaturen (Ist/Soll, Ventilstellung, Tages-Min/Max) fÃ¼r alle **5 RÃ¤ume** inkl. Zwischenspeicher gegen API-Aussetzer sowie Sollwert-Steuerung (`thermostat_steuerung.html`)
* **E3/DC S10 Hauskraftwerk (`e3dc_sync.py`):**
  * Live-Leistung (PV, Hausverbrauch, Netzbezug/Einspeisung, Speicher-SOC) sowie Tages- & 30-Tage-Bilanz (`e3dc_vergleich.html`)
* **RÃ¼ckblick-Vergleiche (`rueckblick_04_*.html`, `rueckblick_10_*.html`):**
  * Automatische Sicherung der 04-Uhr- und 10-Uhr-PrognoselÃ¤ufe zum spÃ¤teren Soll/Ist-Vergleich
* **Zugriffsschutz (`protect_site.py`):**
  * Passwortschutz + Suchmaschinen-Sperre (`noindex`) fÃ¼r alle generierten HTML-Seiten

---

## Automatisierte Cron-Job-Aktionen (GitHub Actions)

Alle Aktualisierungen laufen vollautomatisch Ã¼ber drei Workflows in `.github/workflows/`:

| Workflow-Datei | Name in GitHub Actions | Cron-Zeitplan (UTC) | AusfÃ¼hrungszeiten (MEZ / Winterzeit) | Enthaltene Aktionen & Skripte |
| :--- | :--- | :--- | :--- | :--- |
| **`update.yml`** | **Wetter Update** | `25 4,7,10,13,16,19,22 * * *` | **05:25, 08:25, 11:25, 14:25, 17:25, 20:25, 23:25 Uhr** (alle 3 Std.) | LÃ¤dt DWD MOSMIX Detail & Kompakt (inkl. DWD-Warnungen), 16-Tage-Trend (inkl. 12d-MOSMIX), 04h/10h-RÃ¼ckblicke, Startseite (`make_index.ps1`), Netatmo-Daten & Pages-Deploy |
| **`update_hourly.yml`** | **Wetter Stuendlich** | `15 * * * *` | **Jede Stunde um :15** (00:15 â€“ 23:15 Uhr) | LÃ¤dt stÃ¼ndliches DWD `MOSMIX_S`, baut die 48h-Textberichte (`mosmix_s.py`), aktualisiert Startseite & Netatmo und verÃ¶ffentlicht auf GitHub Pages |
| **`update_netatmo.yml`** | **Netatmo & E3DC Live** | `*/15 * * * *` | **Alle 15 Minuten** (`:00`, `:15`, `:30`, `:45`) | Fragt Live-Messwerte von Netatmo (Stationen + 5 RÃ¤ume) und E3/DC S10 ab, aktualisiert Verlaufs- & Vergleichstabellen und verÃ¶ffentlicht auf GitHub Pages |

*(Hinweis: In der Sommerzeit MESZ verschieben sich die UTC-Cron-Zeiten jeweils um +1 Stunde; zusÃ¤tzlich lassen sich alle drei Workflows jederzeit manuell Ã¼ber GitHub Actions oder direkt Ã¼ber die Buttons auf der Cockpit-Startseite auslÃ¶sen.)*

---

## Projektstruktur im Hauptverzeichnis

* `make_index.ps1` â€“ Erzeugt die Cockpit-Startseite (`site/index.html`) inkl. Warn-Badges & Steuerbuttons
* `Mosmix_Driedorf.ps1` / `Mosmix_Gmain.ps1` â€“ DWD MOSMIX Detailseiten (48h + 10 Tage + DWD-Warnungen)
* `Mosmix_Driedorf_kurz.ps1` / `Mosmix_Gmain_kurz.ps1` â€“ DWD MOSMIX Kompaktseiten + DWD-Warnungen
* `mosmix_s.py` â€“ StÃ¼ndliches MOSMIX_S & 48h-Textberichte
* `langfrist_Driedorf.ps1` / `Langfrist_Gmain.ps1` â€“ 16-Tage-Trendvergleich (GFS / IFS / AIFS + MOSMIX)
* `mosmix_12d.py` â€“ DWD-MOSMIX-Extraktor (bis 12 Tage) fÃ¼r die 16-Tage-Grafiken
* `netatmo.py` â€“ Netatmo-Stationen, 24h-Grafik, 14-Tage-Historie, 5-RÃ¤ume-Klima & Thermostat-Steuerung
* `e3dc_sync.py` â€“ E3/DC S10 Live-Abruf & PV-/Netz-Tagesvergleich
* `protect_site.py` â€“ Passwortschutz & `noindex`-Absicherung vor dem Pages-Deploy