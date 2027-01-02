import os, re, json, imaplib, email
from email.header import decode_header
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
os.makedirs("site", exist_ok=True)
BOX_CACHE, RESET_FILE = "site/.reolink_box.html", "site/.reolink_reset.json"
CAMS = [("Ziegen unten 2", ["unten 2", "unten2"]), ("Ziegen oben", ["oben"]), ("Ziegen Mitte", ["mitte"]), ("Ziegen Eingang", ["eingang"]), ("Ziegen unten", ["unten"])]

def dec(v):
    return "".join(p.decode(e or "utf-8", "ignore") if isinstance(p, bytes) else str(p) for p, e in decode_header(v or ""))

def body_txt(msg):
    out = []
    for p in (msg.walk() if msg.is_multipart() else [msg]):
        if p.get_content_type() in ("text/plain", "text/html"):
            b = p.get_payload(decode=True)
            if b: out.append(b.decode(p.get_content_charset() or "utf-8", "ignore"))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", " ".join(out))).lower()

def inject(h):
    if not h or not os.path.exists("site/index.html"): return
    idx = re.sub(r"<div class='reolink-box'.*?</div>\s*<!-- /REOLINK_BOX -->\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
    idx = idx.replace("<!-- /RING_BOX -->", "<!-- /RING_BOX -->\n      " + h, 1) if "<!-- /RING_BOX -->" in idx else re.sub(r"(<h2>Driedorf.*?</h2>)", r"\1\n      " + h, idx, count=1, flags=re.S)
    open("site/index.html", "w", encoding="utf-8").write(idx)

p2p_cache = "site/.reolink_p2p.json"
p2p = json.load(open(p2p_cache, "r", encoding="utf-8")) if os.path.exists(p2p_cache) else {}
now_u = int(datetime.now(timezone.utc).timestamp())
if os.environ.get("REOLINK_CAMS") and (now_u - int(p2p.get("_ts", 0)) >= 10800 or len(p2p) < 5):
    try:
        import subprocess
        out = subprocess.run(["python3", "reolink_p2p_test.py"], capture_output=True, text=True, timeout=65).stdout
        for ln in out.splitlines():
            m = re.match(r"^neolink/([^/]+)/status/battery_level\s+(\d+)", ln.strip())
            if m:
                k = m.group(1).lower().replace("unten2", "unten 2")
                p2p[k] = int(m.group(2))
        if len(p2p) > 1:
            p2p["_ts"] = now_u
            json.dump(p2p, open(p2p_cache, "w", encoding="utf-8"))
    except Exception as ex:
        print("REOLINK P2P:", ex)
resets = json.load(open(RESET_FILE, "r", encoding="utf-8")) if os.path.exists(RESET_FILE) else {}
rc = os.environ.get("RESET_CAM", "").strip()
if rc:
    resets[rc] = int(datetime.now(timezone.utc).timestamp())
    json.dump(resets, open(RESET_FILE, "w", encoding="utf-8"))

gu, gp = os.environ.get("GMAIL_USER", "").strip(), os.environ.get("GMAIL_APP_PASSWORD", "").strip().replace(" ", "")
alerts = {}
if gu and gp:
    try:
        M = imaplib.IMAP4_SSL("imap." + "gmail.com", 993)
        M.login(gu, gp)
        if M.select("Reolink", readonly=True)[0] == "OK":
            for mid in (M.search(None, "ALL")[1][0] or b"").split()[-40:]:
                _, md = M.fetch(mid, "(RFC822)")
                if not md or not md[0]: continue
                msg = email.message_from_bytes(md[0][1])
                full = (dec(msg.get("Subject", "")) + " " + body_txt(msg)).lower()
                if "successfully setup" in full or not any(k in full for k in ("battery", "batterie", "akku", "low", "schwach")): continue
                try:
                    dt_m = parsedate_to_datetime(msg.get("Date", ""))
                    m_ts = int((dt_m if dt_m.tzinfo else dt_m.replace(tzinfo=timezone.utc)).timestamp())
                except Exception:
                    m_ts = int(datetime.now(timezone.utc).timestamp())
                for nm, als in CAMS:
                    if any(a in full for a in als):
                        if m_ts > int(resets.get(nm, 0)) and m_ts > int(alerts.get(nm, 0)): alerts[nm] = m_ts
                        break
        M.logout()
    except Exception as ex: print("REOLINK Hinweis:", ex)
elif os.path.exists(BOX_CACHE) and not rc:
    inject(open(BOX_CACHE, "r", encoding="utf-8").read())
    raise SystemExit(0)

items = []
for nm, _ in CAMS:
    pct = p2p.get(nm.replace("Ziegen ", "").lower())
    sn = nm.replace("Ziegen ", "")
    if pct is not None:
        c_bg, c_fg = ("#fee2e2","#b91c1c") if pct < 20 else (("#fef3c7","#b45309") if pct < 35 else ("#dcfce7","#15803d"))
        items.append(f"<span style='display:inline-flex;align-items:center;gap:4px'><b>{sn}:</b> <span style='padding:1px 6px;border-radius:4px;background:{c_bg};color:{c_fg};font-weight:700'>{pct} %</span></span>")
    elif nm in alerts:
        ds = datetime.fromtimestamp(alerts[nm], TZ).strftime("%d.%m. %H:%M")
        items.append(f"<span style='display:inline-flex;align-items:center;gap:4px'><b>{sn}:</b> <span style='padding:1px 6px;border-radius:4px;background:#fee2e2;color:#b91c1c;font-weight:700'>Akku schwach! ({ds})</span><button type='button' onclick=\"resetReolink('{nm}',this)\" style='background:#15803d;color:#fff;border:none;border-radius:4px;padding:1px 6px;font-size:11px;font-weight:700;cursor:pointer'>&#10003; Reset</button></span>")
    else:
        items.append(f"<span style='display:inline-flex;align-items:center;gap:4px'><b>{sn}:</b> <span style='padding:1px 6px;border-radius:4px;background:#dcfce7;color:#15803d;font-weight:700'>OK</span><button type='button' onclick=\"resetReolink('{nm}',this)\" style='background:#64748b;color:#fff;border:none;border-radius:4px;padding:1px 6px;font-size:11px;font-weight:600;cursor:pointer'>&#10003; Reset</button></span>")

now_s = datetime.now(TZ).strftime("%d.%m. %H:%M")
box = f"<div class='reolink-box' style='background:#f8fafc;border:1px solid #cbd5e1;border-radius:7px;padding:7px 11px;margin-bottom:10px;font-size:12.5px;color:#0f172a;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px'><span style='display:flex;flex-wrap:wrap;align-items:center;gap:8px'><b>Reolink 4G (Ziegen)</b> &bull; {' &nbsp;|&nbsp; '.join(items)}</span><span style='font-size:11px;color:#475569'>({now_s} Uhr)</span></div><!-- /REOLINK_BOX -->"
open(BOX_CACHE, "w", encoding="utf-8").write(box)
inject(box)