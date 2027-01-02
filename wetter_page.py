import os, re
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
os.makedirs("site", exist_ok=True)

netatmo_html = ""
raw_n = ""
if os.path.exists("site/.netatmo_dr_cache.html"):
    raw_n = open("site/.netatmo_dr_cache.html", "r", encoding="utf-8").read()
elif os.path.exists("site/index.html"):
    idx_txt = open("site/index.html", "r", encoding="utf-8").read()
    m_dr = re.search(r"<a\b[^>]*href=['\"]netatmo_historie_driedorf\.html['\"][^>]*>(.*?)</a>", idx_txt, flags=re.S | re.I)
    if m_dr:
        raw_n = m_dr.group(1)

if raw_n.strip():
    raw_n = re.sub(r"<a\b[^>]*>.*?</a>", "", raw_n, flags=re.S | re.I)
    raw_n = re.sub(r"<button\b[^>]*>.*?</button>", "", raw_n, flags=re.S | re.I)
    raw_n = re.sub(r"\s+(?:onclick|href|style)\s*=\s*(['\"]).*?\1", "", raw_n, flags=re.S | re.I)
    raw_n = re.sub(r"\bStatistik\b|\bHistorie\b|\bVerlauf\b", "", raw_n, flags=re.I)
    netatmo_html = raw_n.strip()
else:
    netatmo_html = "<div>Aktuelle Messwerte werden beim n&auml;chsten Lauf geladen...</div>"

forecast_html = ""
if os.path.exists("site/text_driedorf.html"):
    raw_t = open("site/text_driedorf.html", "r", encoding="utf-8").read()
    m_body = re.search(r"<body[^>]*>(.*)</body>", raw_t, flags=re.S | re.I)
    body = m_body.group(1) if m_body else raw_t
    body = re.sub(r"<a\b[^>]*>.*?</a>", "", body, flags=re.S | re.I)
    body = re.sub(r"<h[12][^>]*>.*?</h[12]>", "", body, flags=re.S | re.I)
    body = re.sub(r"<div[^>]*border-left\s*:\s*5px[^>]*>.*?</div>(?:\s*</div>)?", "", body, flags=re.S | re.I)
    body = re.sub(r"<details\b[^>]*>.*?</details>", "", body, flags=re.S | re.I)
    body = re.sub(r"\s+style\s*=\s*(['\"]).*?\1", "", body, flags=re.S | re.I)
    forecast_html = body.strip()
else:
    forecast_html = "<p>48-Stunden-Vorhersage wird beim n&auml;chsten Lauf geladen...</p>"

now_s = datetime.now(TZ).strftime("%d.%m.%Y %H:%M")

page = f"""<!doctype html>
<html lang="de">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta http-equiv="refresh" content="900">
  <title>Wetter Driedorf</title>
  <style>
    body {{
      font-family: Segoe UI, Arial, sans-serif;
      background: #f1f5f9;
      color: #0f172a;
      margin: 0;
      padding: 16px;
      font-size: 19px;
      line-height: 1.55;
    }}
    .wrap {{
      max-width: 820px;
      margin: 0 auto;
    }}
    .hdr {{
      display: flex;
      justify-content: space-between;
      align-items: baseline;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 14px;
    }}
    .hdr h1 {{
      margin: 0;
      font-size: 26px;
      color: #1e3a8a;
    }}
    .hdr .ts {{
      font-size: 15px;
      color: #475569;
    }}
    .card {{
      background: #ffffff;
      border: 1px solid #cbd5e1;
      border-radius: 14px;
      padding: 18px 20px;
      margin-bottom: 16px;
      box-shadow: 0 1px 3px rgba(15, 23, 42, 0.06);
      pointer-events: none;
      user-select: none;
    }}
    .card h2 {{
      margin: 0 0 12px 0;
      font-size: 21px;
      color: #0f766e;
      border-bottom: 2px solid #e2e8f0;
      padding-bottom: 6px;
    }}
    .netatmo-big {{
      font-size: 21px;
      line-height: 1.65;
    }}
    .netatmo-big b {{
      font-size: 23px;
      color: #0f172a;
    }}
    .fc-big {{
      font-size: 18.5px;
      line-height: 1.65;
    }}
    .fc-big p, .fc-big div {{
      margin: 0 0 12px 0;
    }}
    .fc-big p:last-child, .fc-big div:last-child {{
      margin-bottom: 0;
    }}
  </style>
</head>
<body>
  <div class="wrap">
    <div class="hdr">
      <h1>Wetter Driedorf</h1>
      <div class="ts">Stand: {now_s} Uhr</div>
    </div>
    <div class="card">
      <h2>Aktuelle Messwerte (Driedorf)</h2>
      <div class="netatmo-big">{netatmo_html}</div>
    </div>
    <div class="card">
      <h2>48-Stunden-Vorhersage</h2>
      <div class="fc-big">{forecast_html}</div>
    </div>
  </div>
</body>
</html>
"""

open("site/wetter.html", "w", encoding="utf-8").write(page)
print("WETTER-SEITE (site/wetter.html) OK.")