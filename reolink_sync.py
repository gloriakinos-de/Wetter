import os, re, json, socket, threading, subprocess, time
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

mqtt_msgs = []

def run_mini_mqtt(stop_evt):
    srv = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", 1883))
    srv.listen(5)
    srv.settimeout(1.0)
    def handle(conn):
        conn.settimeout(2.0)
        try:
            while not stop_evt.is_set():
                b1 = conn.recv(1)
                if not b1:
                    break
                ptype = b1[0] >> 4
                mult, rem = 1, 0
                while True:
                    bc = conn.recv(1)
                    if not bc:
                        return
                    rem += (bc[0] & 127) * mult
                    mult *= 128
                    if (bc[0] & 128) == 0:
                        break
                body = b""
                while len(body) < rem:
                    ch = conn.recv(rem - len(body))
                    if not ch:
                        break
                    body += ch
                if ptype == 1:
                    conn.sendall(b"\x20\x02\x00\x00")
                elif ptype == 8 and len(body) >= 2:
                    conn.sendall(b"\x90\x03" + body[:2] + b"\x00")
                elif ptype == 3 and len(body) >= 2:
                    tlen = (body[0] << 8) | body[1]
                    topic = body[2:2+tlen].decode("utf-8", "ignore")
                    pos = 2 + tlen + (2 if (b1[0] & 6) else 0)
                    payload = body[pos:].decode("utf-8", "ignore")
                    mqtt_msgs.append((topic, payload))
        except Exception:
            pass
        finally:
            conn.close()
    while not stop_evt.is_set():
        try:
            c, _ = srv.accept()
            threading.Thread(target=handle, args=(c,), daemon=True).start()
        except Exception:
            pass
    srv.close()

try:
    cams = json.loads(raw_cams)
    toml_lines = ['[mqtt]', 'broker_addr = "127.0.0.1:1883"', '']
    cam_names = []
    for c in cams:
        nm = str(c.get("name") or "4G Kamera").strip()
        uid = str(c.get("uid") or "").strip()
        usr = str(c.get("user") or "admin").strip()
        pwd = str(c.get("pass") or "").strip()
        if not uid:
            continue
        cam_names.append(nm)
        toml_lines.append(
            f'[[cameras]]\nname = {json.dumps(nm)}\nuid = {json.dumps(uid)}\nusername = {json.dumps(usr)}\npassword = {json.dumps(pwd)}\n'
        )

    cfg_path = "/tmp/neolink.toml"
    open(cfg_path, "w", encoding="utf-8").write("\n".join(toml_lines))

    stop_evt = threading.Event()
    threading.Thread(target=run_mini_mqtt, args=(stop_evt,), daemon=True).start()

    neo_bin = "/tmp/neolink" if os.path.exists("/tmp/neolink") else "neolink"
    env = os.environ.copy()
    env["RUST_LOG"] = "neolink=trace,yaserde=debug"
    proc = subprocess.Popen(
        [neo_bin, "rtsp", "--config", cfg_path],
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        env=env
    )
    time.sleep(22)
    proc.terminate()
    try:
        out, _ = proc.communicate(timeout=3)
    except Exception:
        proc.kill()
        out, _ = proc.communicate()
    stop_evt.set()

    print("NEOLINK-MQTT:", [(t, p[:120]) for t, p in mqtt_msgs[:15]])
    bat_l = [l.strip() for l in (out or "").splitlines() if "battery" in l.lower() or "mqtt" in l.lower() or "error" in l.lower()]
    print("NEOLINK-BAT-LINES:", bat_l[:15]); print("NEOLINK-RAW:", (out or "")[:500].replace("\n", " | "))

    bat_map = {}
    for topic, payload in mqtt_msgs:
        for nm in cam_names:
            slug = re.sub(r'[^a-z0-9]+', '_', nm.lower()).strip('_')
            if nm.lower() in topic.lower() or (slug and slug in topic.lower()):
                m_b = re.search(r'"?(?:battery|batteryPercent|battery_level|charge)"?\s*[:=]\s*(\d{1,3})\b', payload, re.I)
                if not m_b and "battery" in topic.lower() and payload.strip().isdigit():
                    m_b = re.match(r'^(\d{1,3})$', payload.strip())
                if m_b:
                    val = int(m_b.group(1))
                    if 0 <= val <= 100:
                        bat_map[nm] = val

    parts = []
    for nm in cam_names:
        if nm in bat_map:
            b_val = bat_map[nm]
            if b_val >= 40:
                bg, col = "#dcfce7", "#15803d"
            elif b_val >= 20:
                bg, col = "#fef3c7", "#b45309"
            else:
                bg, col = "#fee2e2", "#b91c1c"
            parts.append(f"<b>{nm}:</b> <span style='padding:1px 6px;border-radius:4px;background:{bg};color:{col};font-weight:700'>{b_val} %</span>")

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