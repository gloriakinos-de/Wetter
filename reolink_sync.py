import os, re, json, asyncio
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

async def query_all(cams, hist, now_s):
    from reolink_aio.api import Host
    for c in cams:
        nm = str(c.get("name") or "4G Kamera").strip()
        uid = str(c.get("uid") or "").strip()
        usr = str(c.get("user") or "admin").strip()
        pwd = str(c.get("pass") or "").strip()
        if not uid:
            continue
        host = None
        try:
            host = Host("", usr, pwd, uid=uid, timeout=10)
            await asyncio.wait_for(host.get_host_data(), timeout=12)
            bat = host.battery_percent(0)
            print(f"REOLINK-AIO {nm} ({uid}): battery={bat}")
            if bat is not None:
                hist[nm] = {"bat": int(round(float(bat))), "ts": now_s}
        except Exception as ex:
            print(f"REOLINK-AIO {nm} ({uid}): err={type(ex).__name__}: {ex}")
        finally:
            if host:
                try:
                    await host.logout()
                except Exception:
                    pass

try:
    cams = json.loads(raw_cams)
    hist = json.load(open(HIST_CACHE, "r", encoding="utf-8")) if os.path.exists(HIST_CACHE) else {}
    now_s = datetime.now(TZ).strftime("%d.%m. %H:%M")
    asyncio.run(query_all(cams, hist, now_s))
    json.dump(hist, open(HIST_CACHE, "w", encoding="utf-8"))

    parts = []
    for c in cams:
        nm = str(c.get("name") or "4G Kamera").strip()
        if not c.get("uid"):
            continue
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
except Exception as ex:
    if os.path.exists(BOX_CACHE):
        inject_reolink(open(BOX_CACHE, "r", encoding="utf-8").read())
    print("REOLINK Hinweis:", ex)