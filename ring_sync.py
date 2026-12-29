import os, re, json, urllib.request, urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
os.makedirs("site", exist_ok=True)
TOK_CACHE = "site/.ring_token.json"
BOX_CACHE = "site/.ring_box.html"

def inject_ring(h):
    if not h or not os.path.exists("site/index.html"):
        return
    idx = re.sub(r"<div class='ring-box'.*?</div>\s*<!-- /RING_BOX -->\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
    if "<!-- /KERBL_BOX -->" in idx:
        idx = idx.replace("<!-- /KERBL_BOX -->", "<!-- /KERBL_BOX -->\n      " + h, 1)
    elif "<h2>Driedorf" in idx:
        idx = re.sub(r"(<h2>Driedorf.*?</h2>)", r"\1\n      " + h, idx, count=1, flags=re.S)
    open("site/index.html", "w", encoding="utf-8").write(idx)

tok_data = None
if os.path.exists(TOK_CACHE):
    try:
        tok_data = json.load(open(TOK_CACHE, "r", encoding="utf-8"))
    except Exception:
        tok_data = None

env_raw = os.environ.get("RING_TOKEN", "").strip()
if env_raw:
    try:
        env_obj = json.loads(env_raw)
        if not tok_data or not tok_data.get("refresh_token"):
            tok_data = env_obj
    except Exception:
        pass

if not tok_data or not tok_data.get("refresh_token"):
    if os.path.exists(BOX_CACHE):
        inject_ring(open(BOX_CACHE, "r", encoding="utf-8").read())
    raise SystemExit(0)

def refresh_ring(td):
    oa = "https://" + ".".join(("oauth", "ring", "com")) + "/oauth/token"
    hw = str(td.get("hardware_id") or "00000000-0000-0000-0000-000000000000")
    payload = json.dumps({
        "client_id": "ring_official_android",
        "grant_type": "refresh_token",
        "refresh_token": td["refresh_token"],
        "scope": "client",
        "hardware_id": hw
    }).encode("utf-8")
    req = urllib.request.Request(oa, data=payload, method="POST", headers={
        "Content-Type": "application/json",
        "2fa-support": "true",
        "hardware_id": hw,
        "User-Agent": "android:com.ringapp"
    })
    res = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore"))
    td["access_token"] = res["access_token"]
    if res.get("refresh_token"):
        td["refresh_token"] = res["refresh_token"]
    td["hardware_id"] = hw
    json.dump(td, open(TOK_CACHE, "w", encoding="utf-8"))
    return td

try:
    tok_data = refresh_ring(tok_data)
    api_u = "https://" + ".".join(("api", "ring", "com")) + "/clients_api/ring_devices"
    req_d = urllib.request.Request(api_u, headers={
        "Authorization": f"Bearer {tok_data['access_token']}",
        "User-Agent": "android:com.ringapp"
    })
    devs = json.loads(urllib.request.urlopen(req_d, timeout=20).read().decode("utf-8", "ignore"))

    parts = []
    for k in ("doorbots", "authorized_doorbots", "stickup_cams"):
        for d in devs.get(k) or []:
            name = str(d.get("description") or "Ring Kamera").strip()
            print("RING-DEV:", name);
            if not any(w in name.lower() for w in ("oben", "unten", "haust", "klingel", "eingang")):
                continue
            bat = d.get("battery_life")
            bat2 = d.get("battery_life_2")
            hlth = d.get("health") or {}
            volt = hlth.get("battery_voltage") or d.get("battery_voltage")
            if bat is None and volt is None:
                continue
            b_val = float(bat) if bat is not None else 50.0
            if b_val >= 40:
                bg, col = "#dcfce7", "#15803d"
            elif b_val >= 20:
                bg, col = "#fef3c7", "#b45309"
            else:
                bg, col = "#fee2e2", "#b91c1c"
            txt = f"{int(round(float(bat)))} %" if bat is not None else ""
            if bat2 is not None:
                txt += f" / {int(round(float(bat2)))} %"
            if volt is not None:
                v_num = float(volt)
                v_s = f"{v_num / 1000.0:.2f} V".replace(".", ",") if v_num > 50 else f"{v_num:.2f} V".replace(".", ",")
                txt = f"{txt} ({v_s})" if txt else v_s
            parts.append(f"<b>{name}:</b> <span style='padding:1px 6px;border-radius:4px;background:{bg};color:{col};font-weight:700'>{txt}</span>")

    if parts:
        now_s = datetime.now(TZ).strftime("%d.%m. %H:%M")
        box = (
            "<div class='ring-box' style='background:#f0f9ff;border:1px solid #bae6fd;border-radius:7px;padding:7px 11px;margin-bottom:10px;font-size:12.5px;color:#0c4a6e;display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px'>"
            f"<span><b>Ring Kameras</b> &bull; {' &nbsp;|&nbsp; '.join(parts)}</span>"
            f"<span style='font-size:11px;color:#475569'>({now_s} Uhr)</span>"
            "</div><!-- /RING_BOX -->"
        )
        open(BOX_CACHE, "w", encoding="utf-8").write(box)
        inject_ring(box)
        print("RING OK:", len(parts), "Kameras")
    elif os.path.exists(BOX_CACHE):
        inject_ring(open(BOX_CACHE, "r", encoding="utf-8").read())
except Exception as ex:
    if os.path.exists(BOX_CACHE):
        inject_ring(open(BOX_CACHE, "r", encoding="utf-8").read())
    print("RING Hinweis:", ex)