import os, sys, json, re, urllib.request, zipfile, io, smtplib
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import xml.etree.ElementTree as ET

SMTP_HOST = re.sub(r"^https?://", "", os.environ.get("SMTP_HOST", "").strip()).rstrip("/"); SMTP_HOST = ("smtp." + SMTP_HOST) if SMTP_HOST.lower() == "gmail.com" else SMTP_HOST
SMTP_PORT = int(os.environ.get("SMTP_PORT", "587") or "587")
SMTP_USER = os.environ.get("SMTP_USER", "").strip()
SMTP_PASS = os.environ.get("SMTP_PASS", "").strip()
MAIL_TO   = os.environ.get("MAIL_TO", "").strip()
if not (SMTP_HOST and SMTP_USER and SMTP_PASS and MAIL_TO):
    print("DWD-Mail: SMTP-Secrets fehlen."); raise SystemExit(0)

os.makedirs("site", exist_ok=True)
SENT_FILE = "site/.dwd_mail_sent.json"
sent = json.load(open(SENT_FILE, "r", encoding="utf-8")) if os.path.exists(SENT_FILE) else dict()
now_utc = datetime.now(timezone.utc)
sent = {k: v for k, v in sent.items() if datetime.fromisoformat(v) > now_utc}

alerts = list()
if "--test" in sys.argv:
    alerts.append(("Driedorf & Bayerisch Gmain", {"headline": "Test-Benachrichtigung: DWD-Warnmail funktioniert!", "description": "Dies ist eine einmalige Test-Mail aus deinem Wetter-Cockpit. Kuenftig erhaeltst du nur noch bei neuen amtlichen DWD-Warnungen genau eine E-Mail.", "instruction": "Keine Aktion erforderlich."}))
else:
    u = "https://" + ".".join(("opendata", "dwd", "de")) + "/" + "/".join(("weather", "alerts", "cap", "COMMUNEUNION_DWD_STAT", "Z_CAP_C_EDZW_LATEST_PVW_STATUS_PREMIUMDWD_COMMUNEUNION_DE.zip"))
    z = zipfile.ZipFile(io.BytesIO(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=15).read()))
    targets = (("Driedorf", r"806532004|06532004|106532000|06532000|Lahn-Dill|Driedorf"), ("Bayerisch Gmain", r"809172115|09172115|109172000|09172000|Berchtesgadener|Bayerisch Gmain"))
    for name in z.namelist():
        xml_s = z.read(name).decode("utf-8", "ignore")
        for place, pat in targets:
            if re.search(pat, xml_s):
                root = ET.fromstring(xml_s)
                ident = next((el.text.strip() for el in root if el.tag.endswith("identifier") and el.text), "")
                key = f"{place}::{ident}"
                for inf in root.iter():
                    if inf.tag.endswith("info"):
                        langs = list((c.text or "").strip().lower() for c in inf if c.tag.endswith("language"))
                        if langs and not any(l.startswith("de") for l in langs): continue
                        f = {t.tag.split("}").pop(): (t.text or "").strip() for t in inf}
                        exp = datetime.fromisoformat(f.get("expires")) if f.get("expires") else None
                        if exp and exp <= now_utc: continue
                        if ident and key not in sent:
                            sent[key] = exp.isoformat() if exp else now_utc.isoformat()
                            alerts.append((place, f))

json.dump(sent, open(SENT_FILE, "w", encoding="utf-8"))
if not alerts:
    print(f"DWD-Mail: Keine neuen Warnungen (gespeichert: {len(sent)})."); raise SystemExit(0)

tz_de = ZoneInfo("Europe/Berlin")
places = ", ".join(sorted(set(p for p, _ in alerts)))
url_c = "https://" + ".".join(("gloriakinos-de", "github", "io")) + "/Wetter/"
html_p, txt_p = list(), list()
for place, f in alerts:
    hl = f.get("headline", "Wetterwarnung")
    von = datetime.fromisoformat(f.get("onset")).astimezone(tz_de).strftime("%d.%m. %H:%M") if f.get("onset") else ""
    bis = datetime.fromisoformat(f.get("expires")).astimezone(tz_de).strftime("%d.%m. %H:%M") if f.get("expires") else "auf Weiteres"
    desc, inst = f.get("description", ""), f.get("instruction", "")
    html_p.append(f"<div style='border-left:5px solid #dc2626;background:#fff7ed;padding:10px 14px;margin-bottom:10px'><b>&#9888; {hl} ({place})</b><br><small>G&uuml;ltig: {von} &ndash; {bis} Uhr</small><p>{desc}</p><i>{inst}</i></div>")
    txt_p.append(f"{hl} ({place}) | {von} - {bis} Uhr\n{desc}\n{inst}")

msg = MIMEMultipart("alternative")
msg["Subject"] = f"DWD-Wetterwarnung ({places})"
msg["From"], msg["To"] = SMTP_USER, MAIL_TO
msg.attach(MIMEText("\n---\n".join(txt_p) + f"\nCockpit: {url_c}", "plain", "utf-8"))
msg.attach(MIMEText(f"<html><body><h3>Neue DWD-Warnung</h3>{''.join(html_p)}<a href='{url_c}'>Wetter-Cockpit &ouml;ffnen</a></body></html>", "html", "utf-8"))

try:
    if SMTP_PORT == 465:
        with smtplib.SMTP_SSL(SMTP_HOST, 465, timeout=15) as s:
            s.login(SMTP_USER, SMTP_PASS); s.sendmail(SMTP_USER, MAIL_TO, msg.as_string())
    else:
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=12) as s:
            s.starttls(); s.login(SMTP_USER, SMTP_PASS); s.sendmail(SMTP_USER, MAIL_TO, msg.as_string())
except Exception:
    with smtplib.SMTP_SSL(SMTP_HOST, 465, timeout=15) as s:
        s.login(SMTP_USER, SMTP_PASS); s.sendmail(SMTP_USER, MAIL_TO, msg.as_string())
print(f"DWD-Mail verschickt ({len(alerts)} neue Warnung(en)).")