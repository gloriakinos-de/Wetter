import os, re, json, subprocess
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
os.makedirs("site", exist_ok=True)
BOX_CACHE = "site/.reolink_box.html"
P2P_CACHE = "site/.reolink_p2p.json"

CAMS = [
    ("Ziegen unten 2", "unten 2"),
    ("Ziegen oben", "oben"),
    ("Ziegen Mitte", "mitte"),
    ("Ziegen Eingang", "eingang"),
    ("Ziegen unten", "unten"),
]

def inject(h):
    if not h or not os.path.exists("site/index.html"):
        return
    idx = re.sub(r"<div class='reolink-box'.*?</div>\s*<!-- /REOLINK_BOX -->\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
    idx = idx.replace("<!-- /RING_BOX -->", "<!-- /RING_BOX -->\n      " + h, 1) if "<!-- /RING_BOX -->" in idx else re.sub(r"(<h2>Driedorf.*?</h2>)", r"\1\n      " + h, idx, count=1, flags=re.S)
    open("site/index.html", "w", encoding="utf-8").write(idx)

p2p = json.load(open(P2P_CACHE, "r", encoding="utf-8")) if os.path.exists(P2P_CACHE) else {}
now_u = int(datetime.now(timezone.utc).timestamp())

if os.environ.get("REOLINK_CAMS") and (now_u - int(p2p.get("_ts", 0)) >= 10800 or len([k for k in p2p if k != "_ts"]) < 5):
    try:
        out = subprocess.run(["python3", "reolink_p2p_test.py"], capture_output=True, text=True, timeout=65).stdout
        for ln in out.splitlines():
            m = re.match(r"^neolink/([^/]+)/status/battery_level\s+(\d+)", ln.strip())
            if m:
                k = m.group(1).lower().replace("unten2", "unten 2")
                p2p[k] = int(m.group(2))
        if len([k for k in p2p if k != "_ts"]) > 0:
            p2p["_ts"] = now_u
            json.dump(p2p, open(P2P_CACHE, "w", encoding="utf-8"))
    except Exception as ex:
        print("REOLINK P2P:", ex)

items = []
for nm, key in CAMS:
    sn = nm.replace("Ziegen ", "")
    pct = p2p.get(key)
    if pct is not None:
        bg, fg = ("#fee2e2", "#b91c1c") if pct < 20 else (("#fef3c7", "#b45309") if pct < 35 else ("#dcfce7", "#15803d"))
        items.append(f"<span style='display:inline-flex;align-items:center;gap:4px'><b>{sn}:</b> <span style='padding:1px 6px;border-radius:4px;background:{bg};color:{fg};font-weight:700'>{pct} %</span></span>")
    else:
        items.append(f"<span style='display:inline-flex;align-items:center;gap:4px'><b>{sn}:</b> <span style='padding:1px 6px;border-radius:4px;background:#e2e8f0;color:#475569;font-weight:600'>-- %</span></span>")

ts_u = int(p2p.get("_ts", 0))
ts_disp = datetime.fromtimestamp(ts_u, TZ).strftime("%d.%m. %H:%M") if ts_u > 0 else datetime.now(TZ).strftime("%d.%m. %H:%M")
box = f"<div class='reolink-box' style='background:#f8fafc;border:1px solid #cbd5e1;border-radius:7px;padding:7px 11px;margin-bottom:10px;font-size:12.5px;color:#0f172a;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px'><span style='display:flex;flex-wrap:wrap;align-items:center;gap:8px'><b>Reolink 4G (Ziegen)</b> &bull; {' &nbsp;|&nbsp; '.join(items)}</span><span style='font-size:11px;color:#475569'>({ts_disp} Uhr)</span></div><!-- /REOLINK_BOX -->"
open(BOX_CACHE, "w", encoding="utf-8").write(box)
inject(box)
print("REOLINK P2P OK:", {k: v for k, v in p2p.items() if k != "_ts"})