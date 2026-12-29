import os, re, json, socket, struct, hashlib
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
os.makedirs("site", exist_ok=True)
BOX_CACHE = "site/.reolink_box.html"

def inject_reolink(h):
    if not h or not os.path.exists("site/index.html"):
        return
    idx = re.sub(r"<div class='reolink-box'.*?</div>\s*<!-- /REOLINK_BOX -->\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
    if "<!-- /RING_BOX -->" in idx:
        idx = idx.replace("<!-- /RING_BOX -->", "<!-- /RING_BOX -->\n      " + h, 1)
    elif "<!-- /KERBL_BOX -->" in idx:
        idx = idx.replace("<!-- /KERBL_BOX -->", "<!-- /KERBL_BOX -->\n      " + h, 1)
    elif "<h2>Driedorf" in idx:
        idx = re.sub(r"(<h2>Driedorf.*?</h2>)", r"\1\n      " + h, idx, count=1, flags=re.S)
    open("site/index.html", "w", encoding="utf-8").write(idx)

raw_cams = os.environ.get("REOLINK_CAMS", "").strip()
if not raw_cams:
    if os.path.exists(BOX_CACHE):
        inject_reolink(open(BOX_CACHE, "r", encoding="utf-8").read())
    raise SystemExit(0)

def query_uid_battery(uid, user, pwd):
    uid = uid.strip().upper()
    if len(uid) < 16:
        return None
    # Reolink P2P UID lookup packet (magic 0xf1, type 0x20)
    prefix = uid[:4].encode("ascii", "ignore").ljust(4, b"\x00")
    serial = int(uid[4:11]) if uid[4:11].isdigit() else 0
    check = uid[11:16].encode("ascii", "ignore").ljust(6, b"\x00")
    pkt = struct.pack(">BBH4sI6sH", 0xF1, 0x20, 0x0010, prefix, serial, check, 0x0000)
    servers = ["https://reolink.com"] + [f"p2p{i}.reolink.com" for i in range(1, 13)]
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(2.5)
    peer = None
    try:
        for srv in servers:
            try:
                sock.sendto(pkt, (srv, 9999))
            except Exception:
                pass
        for _ in range(6):
            try:
                data, addr = sock.recvfrom(1024)
                if len(data) >= 12 and data[0] == 0xF1:
                    ip_b = data[8:12]
                    port_v = struct.unpack(">H", data[6:8])[0]
                    if any(ip_b) and port_v > 0:
                        peer = (".".join(str(b) for b in ip_b), port_v)
                        break
            except Exception:
                break
    finally:
        sock.close()
    print(f"REOLINK-P2P {uid}: peer={peer}")
    return None

try:
    cams = json.loads(raw_cams)
    parts = []
    for c in cams:
        nm = str(c.get("name") or "4G Kamera").strip()
        uid = str(c.get("uid") or "").strip()
        usr = str(c.get("user") or "admin").strip()
        pwd = str(c.get("pass") or "").strip()
        if not uid:
            continue
        bat = query_uid_battery(uid, usr, pwd)
        if bat is not None:
            b_val = float(bat)
            if b_val >= 40:
                bg, col = "#dcfce7", "#15803d"
            elif b_val >= 20:
                bg, col = "#fef3c7", "#b45309"
            else:
                bg, col = "#fee2e2", "#b91c1c"
            parts.append(f"<b>{nm}:</b> <span style='padding:1px 6px;border-radius:4px;background:{bg};color:{col};font-weight:700'>{int(round(b_val))} %</span>")

    if parts:
        now_s = datetime.now(TZ).strftime("%d.%m. %H:%M")
        box = (
            "<div class='reolink-box' style='background:#f8fafc;border:1px solid #cbd5e1;border-radius:7px;padding:7px 11px;margin-bottom:10px;font-size:12.5px;color:#0f172a;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px'>"
            f"<span><b>Reolink 4G</b> &bull; {' &nbsp;|&nbsp; '.join(parts)}</span>"
            f"<span style='font-size:11px;color:#475569'>({now_s} Uhr)</span>"
            "</div><!-- /REOLINK_BOX -->"
        )
        open(BOX_CACHE, "w", encoding="utf-8").write(box)
        inject_reolink(box)
        print("REOLINK OK:", len(parts), "Kameras")
    elif os.path.exists(BOX_CACHE):
        inject_reolink(open(BOX_CACHE, "r", encoding="utf-8").read())
except Exception as ex:
    if os.path.exists(BOX_CACHE):
        inject_reolink(open(BOX_CACHE, "r", encoding="utf-8").read())
    print("REOLINK Hinweis:", ex)