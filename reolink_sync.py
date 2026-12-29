import os, re, json, signal, subprocess, time
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
os.makedirs("site", exist_ok=True)
BOX_CACHE = "site/.reolink_box.html"
HIST_CACHE = "site/.reolink_hist.json"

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

try:
    cams = json.loads(raw_cams)
    hist = json.load(open(HIST_CACHE, "r", encoding="utf-8")) if os.path.exists(HIST_CACHE) else {}
    toml_lines = []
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
    log_path = "/tmp/neo.log"
    open(cfg_path, "w", encoding="utf-8").write("\n".join(toml_lines))

    neo_bin = "/tmp/neolink" if os.path.exists("/tmp/neolink") else "neolink"
    env = os.environ.copy()
    env["RUST_LOG"] = "neolink=debug,yaserde=debug"
    with open(log_path, "w", encoding="utf-8") as lf:
        proc = subprocess.Popen(
            [neo_bin, "rtsp", "--config", cfg_path],
            stdout=lf,
            stderr=subprocess.STDOUT,
            start_new_session=True,
            env=env
        )
        time.sleep(15)
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except Exception:
            proc.kill()
        proc.wait(timeout=3)

    out = open(log_path, "r", encoding="utf-8", errors="ignore").read() if os.path.exists(log_path) else ""
    els = re.findall(r'(?:StartElement\(([^,\)]+)|Characters\(([^\)]+)\))', out)
    print("NEOLINK-ELEMENTS:", [a or b for a, b in els][:60])
    now_s = datetime.now(TZ).strftime("%d.%m. %H:%M")

    cur_cam = None
    in_bat_tag = False
    for line in out.splitlines():
        for nm in cam_names:
            if nm in line:
                cur_cam = nm
        if re.search(r'StartElement\((?:battery(?:Percent|_level)?|charge)\b', line, re.I):
            in_bat_tag = True
            continue
        if in_bat_tag:
            m_c = re.search(r'Characters\((\d{1,3})\)', line)
            if m_c and cur_cam:
                val = int(m_c.group(1))
                if 0 <= val <= 100:
                    hist[cur_cam] = {"bat": val, "ts": now_s}
            in_bat_tag = False
        m_b = re.search(r'(?:battery(?:Percent|_level)?|charge)[^0-9]{0,12}(\d{1,3})\b', line, re.I)
        if m_b and cur_cam:
            val = int(m_b.group(1))
            if 0 <= val <= 100:
                hist[cur_cam] = {"bat": val, "ts": now_s}

    json.dump(hist, open(HIST_CACHE, "w", encoding="utf-8"))

    parts = []
    for nm in cam_names:
        if nm in hist:
            b_val = int(hist[nm]["bat"])
            b_ts = hist[nm].get("ts", "")
            if b_val >= 40:
                bg, col = "#dcfce7", "#15803d"
            elif b_val >= 20:
                bg, col = "#fef3c7", "#b45309"
            else:
                bg, col = "#fee2e2", "#b91c1c"
            parts.append(f"<b>{nm}:</b> <span style='padding:1px 6px;border-radius:4px;background:{bg};color:{col};font-weight:700'>{b_val} %</span> <span style='font-size:11px;color:#64748b'>({b_ts})</span>")
        else:
            parts.append(f"<b>{nm}:</b> <span style='padding:1px 6px;border-radius:4px;background:#e2e8f0;color:#475569;font-weight:600'>Schlafmodus</span>")

    if parts:
        box = (
            "<div class='reolink-box' style='background:#f8fafc;border:1px solid #cbd5e1;border-radius:7px;padding:7px 11px;margin-bottom:10px;font-size:12.5px;color:#0f172a;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px'>"
            f"<span><b>Reolink 4G</b> &bull; {' &nbsp;|&nbsp; '.join(parts)}</span>"
            f"<span style='font-size:11px;color:#475569'>({now_s} Uhr)</span>"
            "</div><!-- /REOLINK_BOX -->"
        )
        open(BOX_CACHE, "w", encoding="utf-8").write(box)
        inject_reolink(box)
        print("REOLINK OK:", len(parts), "Kameras angezeigt")
except Exception as ex:
    if os.path.exists(BOX_CACHE):
        inject_reolink(open(BOX_CACHE, "r", encoding="utf-8").read())
    print("REOLINK Hinweis:", ex)