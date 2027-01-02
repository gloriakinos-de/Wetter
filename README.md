# Cockpit -- Wetter, Energie, Smart-Home & Depot (Driedorf & Bayerisch Gmain)

Vollautomatisches, passwortgeschuetztes Informations-, Analyse- und Steuerungs-Cockpit fuer die Standorte **Driedorf (Westerwald, Hessen)** und **Bayerisch Gmain (Berchtesgadener Land, Bayern)** auf Basis von **GitHub Actions** und **GitHub Pages**.

---

## 1. Systemarchitektur & Datenfluss

1. **Datenerfassung (Python 3 & PowerShell 7):** Zeitgesteuerte Cron-Jobs sowie manuelle Buttons im Cockpit starten GitHub-Actions-Workflows auf Ubuntu-Runnern (DWD MOSMIX_L/S, DWD-CAP-Warnungen, Open-Meteo 700 hPa, Netatmo, E3/DC, OBI, RIKA, FRITZ!Box, Nuki, Vera Edge, KERBL, Ring, Reolink 4G P2P (Neolink) sowie Depot).
2. **HTML- & SVG-Generierung (`site/`):** `make_index.ps1` baut das Grundgeruest der Startseite (`site/index.html` und `site/.index_raw.html`). Die Sync-Skripte injizieren ihre Live-Boxen und erzeugen Detail- und Diagrammseiten unter `site/`.
3. **Cache-Persistenz (`actions/cache`):** Jeder Lauf sichert den gesamten Ordner `site/` inklusive Zwischenspeichern (`site/.*.html`, `site/.*.json`) unter `wetter-site-cache-<run_id>`, damit schnelle Einzel-Workflows alle bestehenden Teilbereiche beibehalten.
4. **Clientseitiger Passwortschutz (`protect_site.py`):** Vor dem Deployment verschluesselt `protect_site.py` saemtliche HTML-Dateien unter `site/` mit **AES-256-GCM** (PBKDF2 aus `SITE_PASSWORD`). Im Browser genuegt eine einmalige Eingabe (`localStorage`).
5. **Veroeffentlichung (GitHub Pages):** Ueber `actions/deploy-pages` (Concurrency-Gruppe `pages-deploy`, `cancel-in-progress: false`) wird `site/` veroeffentlicht.

---

## 2. Repository-Struktur & Skripte

* **`.github/workflows/update.yml`:** 3-Stunden-Hauptlauf (alle Datenquellen + MOSMIX_L + MOSMIX_S)
* **`.github/workflows/update_hourly.yml`:** Stuendlicher Lauf (MOSMIX_S, 10-Tage-Grafik, DWD-Warnungen, Vera-Check)
* **`.github/workflows/update_netatmo.yml`:** Live-Abruf (Netatmo, E3/DC, Smart-Home, Reolink, Depot)
* **`.github/workflows/refresh_home.yml`:** Schneller Einzel-Abruf (RIKA, Nuki, Vera Edge)
* **`.github/workflows/update_depot.yml`:** Isoliertes Blitz-Update nur fuer das Musterdepot (~20 Sek.)
* **`.github/workflows/update_reolink.yml`:** Einzel-Reset pro Reolink-4G-Kamera
* **`.github/workflows/set_nuki.yml` / `set_rika.yml` / `run_vera_scene.yml`:** Schaltbefehle fuer Nuki, RIKA & Vera-Szenen
* **`make_index.ps1`:** Baut das Grundgeruest der Startseite (Titel: `Cockpit`)
* **`Mosmix_Driedorf.ps1` / `Mosmix_Gmain.ps1` & `*_kurz.ps1`:** DWD MOSMIX_L Detail- und Kurzansichten (`L409` / `10751`)
* **`mosmix_s.py`:** DWD MOSMIX_S (240h), 72h- & 10-Tage-Grafiken, 48h-Textberichte, DWD-Warnungen & 700-hPa-Zugrichtung
* **`dwd_mail.py`:** E-Mail-Benachrichtigung bei neuen amtlichen DWD-Wetterwarnungen
* **`netatmo.py`:** Netatmo Live-Werte & 5-Minuten-Verlaufsgrafiken (Driedorf & Gmain)
* **`e3dc_sync.py` / `obi_gmain.py` / `rika_sync.py` / `fb_gmain.py`:** Energie, Pelletofen & FRITZ!Box
* **`nuki_sync.py` / `vera_sync.py` / `kerbl_sync.py` / `ring_sync.py` / `reolink_sync.py` / `reolink_p2p_test.py`:** Sicherheit, Weidezaun & Kameras (inkl. P2P-Akku)
* **`wetter_page.py` / `langfrist_Driedorf.ps1` / `Langfrist_Gmain.ps1`:** Vereinfachte Wetterseite (`wetter.html`) & 16-Tage-Trend
* **`depot_sync.py` / `protect_site.py`:** Musterdepot & AES-256-GCM-Seitenschutz
## 3. Erzeugte Seiten im Web-Cockpit (`site/`)

* **`wetter.html` (`Wetter Driedorf`):** Vereinfachte, unklickbare Grossansicht mit aktuellen Netatmo-Messwerten (Driedorf) und 48h-Vorhersagetext ohne Warnboxen (stuendliches Update + 15-Min.-Auto-Reload).
* **`index.html` (`Cockpit`):** Zentrale Startseite mit Steuerungs-Buttons, DWD-Warnhinweisen, Wetter-Kompaktboxen sowie Live-Statusleisten fuer Driedorf und Bayerisch Gmain.
* **`mosmix_s_driedorf.html` / `mosmix_s_gmain.html`:** Stuendliche DWD-MOSMIX-S-Vorhersage mit interaktiver 72h-Grafik, 5-teiliger 10-Tage-Grafik (alle 240 Stunden inkl. Wolken-Panel), 10-Tage-Tabelle und 72h-Stundentabelle.
* **`grafik10_driedorf.html` / `grafik10_gmain.html`:** Eigenstaendige Vollbild-Ansicht der 10-Tage-Grafik (ueber Button `In neuem Fenster oeffnen`).
* **`text_driedorf.html` / `text_gmain.html`:** Ausfuehrliche 48h-Wetterberichte in Klartext inkl. amtlicher DWD-Warnungen und Niederschlags-Zugrichtung (`700 hPa`).
* **`mosmix_driedorf.html` / `mosmix_gmain.html` & `*_kurz.html`:** DWD-MOSMIX-L-Vorhersagen inkl. Temperatur-Unsicherheitsbereich (`E_TTT`) und Wolkenstockwerken (`hoch / mittel / tief`).
* **`netatmo_historie_driedorf.html` / `netatmo_historie_gmain.html`:** Tagesverlauf im einheitlichen 5-Minuten-Raster sowie 14-Tage-Rueckblick.
* **`e3dc_historie.html` / `kerbl_historie.html` / `depot_statistik.html`:** Detailverlaeufe fuer Solar/Batterie, Weidezaunspannung und Musterdepot.
* **`nuki_steuerung.html` / `vera_steuerung.html` / `rika_steuerung.html`:** Mobiloptimierte Steuerungsseiten zur Ausloesung von Schaltbefehlen ueber GitHub-Workflow-Dispatches.

---

## 4. Funktionsdetails & Besonderheiten

* **Niederschlags-Zugrichtung (`700 hPa`):** Bei prognostiziertem Regen oder Schnee fragt `mosmix_s.py` ueber Open-Meteo die Windrichtung auf `700 hPa` (ca. 3.000 m Hoehe) ab und ergaenzt die Herkunftsrichtung (*z. B. "aus Suedwesten heranziehend"*).
* **Amtliche DWD-Warnungen:** `mosmix_s.py` wertet die DWD-CAP-ZIP (`COMMUNEUNION_DWD_STAT`) ueber die Gemeindekennzahlen (`806532004` Driedorf, `809172115` Bayerisch Gmain) aus und blendet aktive Warnungen mit rotem Punkt auf der Startseite und den Textseiten ein.
* **Nuki Smart Locks (`nuki_sync.py`):** Loest vor dem Abruf einen Live-Sync (`POST /smartlock/{id}/sync`) aus und zeigt neben `Abgeschlossen` / `Aufgeschlossen` den Zeitstempel der letzten Schaltung `(seit TT.MM. HH:MM)`, den Batteriestand sowie bei Verbindungsabbruch ein rotes Offline-Badge (`serverState != 0`).
* **Vera Edge Z-Wave (`vera_sync.py`):** Prueft stuendlich sowie manuell Erreichbarkeit und Luup-Dienst (`data_request?id=sdata`) samt Garagentormelder (`ID 34`) und zeigt `OK (Check: TT.MM. HH:MM Uhr)` bzw. bei Timeout/Absturz rot `Nicht erreichbar / abgestuerzt!`.
* **Reolink 4G Ziegen-Kameras (`reolink_sync.py` & `reolink_p2p_test.py`):** Fragt alle 5 Kameras (*Ziegen unten 2*, *Ziegen oben*, *Ziegen Mitte*, *Ziegen Eingang*, *Ziegen unten*) akkuschonend im **8-Stunden-Takt** (`28.500 s`) direkt ueber Reolinks P2P-Relay (`Neolink` + `REOLINK_CAMS`) ab und zeigt den exakten Akkustand in **`%`** samt Trend-Pfeil (`â†—` / `â†˜`, Cache `site/.reolink_p2p.json` & `site/.neolink_bin`).

---

## 5. GitHub Secrets & Wartung

* **Seitenschutz:** `SITE_PASSWORD`
* **Netatmo & E3/DC:** `NETATMO_CLIENT_ID`, `NETATMO_CLIENT_SECRET`, `NETATMO_REFRESH_TOKEN`, `E3DC_USER`, `E3DC_PASS`, `E3DC_SERIAL`
* **FRITZ!Box / OBI / RIKA:** `FB_GMAIN_URL`, `FB_GMAIN_USER`, `FB_GMAIN_PASS`, `OBI_REFRESH_TOKEN`, `RIKA_EMAIL`, `RIKA_PASSWORD`
* **Nuki & Vera Edge:** `NUKI_TOKEN`, `NUKI_API_TOKEN`, `VERA_URL`
* **KERBL, Reolink 4G & Mail:** `KERBL_EMAIL`, `KERBL_PASSWORD`, `REOLINK_CAMS`, `GMAIL_USER`, `GMAIL_APP_PASSWORD`
* **Browser-Token (`gh_wetter_pat`):** Einmalig im Browser gespeicherter GitHub Fine-Grained Personal Access Token (`Actions: Read and write`) zum Ausloesen der Cockpit-Buttons.
* **Cache neu aufbauen:** Ein Klick auf `Komplett-Lauf` (`update.yml`) baut saemtliche Seiten und Caches vollstaendig neu auf.
---

## 6. Neueste Erweiterungen (Auto-Heilung, Heizprogramme & Grafiken)

* **Automatischer Nuki-Bridge-Neustart (`nuki_sync.py` & `vera_scene.py`):**
  * Erkennt ueber `POST /smartlock/{id}/sync` und das Feld `updateDate` (> 15 Min. alt), wenn Schloss **Unten** nicht erreichbar ist (`Nicht erreichbar!`).
  * Schaltet in diesem Fall automatisch ueber die Vera Edge (`id=lu_action`) Geraet **`42` (`Steckdose Nukibridge`)** fuer **10 Sekunden AUS und wieder EIN** (mit 2-Stunden-Schutzsperre in `site/.nuki_bridge_reboot.json`).
  * Zusaetzlich steht unter **Vera Edge Z-Wave -> Szenen** jederzeit der manuelle Punkt **`bridge42`** (`Nuki-Bridge neu starten`) bereit.
* **Netatmo Heizprogramme je Raum (`netatmo.py`, `netatmo_set.py`, `set_schedule.yml`):**
  * Zeigt hinter jedem Raum (`Buero`, `Bad oben`, `Wohnzi`, `Bad unten`) das aktuell aktive Heizprogramm an und ermoeglicht auf `thermostat_steuerung.html` das direkte Umschalten aller hinterlegten Programme (`switchhomeschedule`).
* **10-Tage-Grafiken in neuem Fenster & Schnee-Balken (`mosmix_s.py`, `Mosmix_*.ps1`):**
  * Eigene Vollbild-Seiten fuer `MOSMIX_S` (`grafik10_driedorf.html`, `grafik10_gmain.html`) und `MOSMIX_L` (`grafik10_l_driedorf.html`, `grafik10_l_gmain.html`).
  * In der 48h-Stundengrafik wird Schnee (eisblau, unten) getrennt vom Regen (dunkelblau, darueber) dargestellt.
* **Zuverlaessiger 15-Minuten-Auto-Reload (`make_index.ps1`):**
  * Getrennte Anzeige von **Datenstand** (Serverlauf) und **Browser-Reload** (lokale Ladezeit) sowie sofortiges Nachladen des Hauptfensters (`window.top`) nach 15 Minuten und beim Wieder-Oeffnen aus Hintergrund-Tabs (`visibilitychange` / `focus`).
---

## 7. Weitere Erweiterungen (Reolink 4G P2P, PV-Schnee, Hoehenstufen & `wetter.html`)

* **Reolink 4G Live-Akkustand per P2P (`reolink_sync.py` & `reolink_p2p_test.py`):**
  * Direkte Abfrage der 5 Mobilfunk-Kameras ueber ihre P2P-UID (`Neolink` im Relay-Modus ohne Vorschaubilder) mit farbiger Prozentanzeige (`>= 35 %` gruen, `20-34 %` gelb, `< 20 %` rot) und Trend-Pfeil (`â†—` / `â†˜`) im 8-Stunden-Takt.
* **PV-Ertragsprognose mit & ohne Schneedecke (`mosmix_s.py`, `Mosmix_*.ps1`):**
  * Beruecksichtigt bei Schneedecke (`>= 0,8 cm`) die Modulabdeckung und zeigt ab `0,3 kWh` Differenz zusaetzlich den theoretischen Ertrag `(ohne Schnee: ... kWh) â„`.
* **DWD-Wetterwarnungen mit Hoehenstufen (`warnungen_sync.py`, `mosmix_s.py`, `Mosmix_*.ps1`):**
  * Liest Hoehenbereiche aus DWD-CAP (`<altitude>` / `<ceiling>`) sowie aus dem Warntext (`ab ... m`, `bis ... m`, `alle Hoehen`) und zeigt sie direkt in der Warnueberschrift an.
* **RIKA Induo Feinerkennung (`rika_sync.py`):**
  * Erkennt neben `ms = 11 / 13` auch `ms = 14` zuverlaessig als `Scheitholzcheck` und unterdrueckt Fehlalarme fuer eine offene Feuerraumtuer waehrend Zuendung und Heizbetrieb.
* **Eigenstaendige Wetterseite (`wetter.html` via `wetter_page.py`):**
  * Puristische, grosse Ansicht fuer Driedorf (Netatmo Live-Werte + 48h-Textbericht ohne Klicks, Statistik oder Warnungen) ohne Eingriff in das Haupt-Cockpit.