import os, re, json, urllib.request
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
TOK = os.environ.get("NUKI_API_TOKEN", "").strip()
os.makedirs("site", exist_ok=True)
CACHE_DR, CACHE_GM = "site/.nuki_dr_box.html", "site/.nuki_gm_box.html"

def inject_nuki(h_dr, h_gm):
    if not os.path.exists("site/index.html"): return
    idx = open("site/index.html", "r", encoding="utf-8").read()
    idx = re.sub(r"<div class='nuki-box'.*?</div>\s*<!-- /NUKI_BOX -->\s*", "", idx, flags=re.S)
    if h_dr and "<h2>Driedorf</h2>" in idx:
        idx = idx.replace("<h2>Driedorf</h2>", "<h2>Driedorf</h2>\n      " + h_dr, 1)
    if h_gm and "<h2>Bayerisch Gmain</h2>" in idx:
        idx = idx.replace("<h2>Bayerisch Gmain</h2>", "<h2>Bayerisch Gmain</h2>\n      " + h_gm, 1)
    open("site/index.html", "w", encoding="utf-8").write(idx)

if not TOK:
    inject_nuki(open(CACHE_DR, "r", encoding="utf-8").read() if os.path.exists(CACHE_DR) else "", open(CACHE_GM, "r", encoding="utf-8").read() if os.path.exists(CACHE_GM) else "")
    raise SystemExit(0)

STATE_MAP = {
    0: ("Unkalibriert", "#f1f5f9", "#475569"),
    1: ("Abgeschlossen", "#dcfce7", "#15803d"),
    2: ("Schlie&szlig;t auf...", "#fef3c7", "#b45309"),
    3: ("Aufgeschlossen", "#fef3c7", "#b45309"),
    4: ("Schlie&szlig;t ab...", "#fef3c7", "#b45309"),
    5: ("T&uuml;r ge&ouml;ffnet", "#ffedd5", "#c2410c"),
    6: ("Aufgeschlossen (Lock'n'Go)", "#fef3c7", "#b45309"),
    7: ("&Ouml;ffnet T&uuml;r...", "#ffedd5", "#c2410c"),
    254: ("Motor blockiert", "#fee2e2", "#b91c1c"),
}

try:
    api_url = "https://" + ".".join(("api", "nuki", "io")) + "/smartlock"
    req = urllib.request.Request(api_url, headers={"Authorization": f"Bearer {TOK}", "Accept": "application/json", "User-Agent": "Mozilla/5.0"})
    locks = json.loads(urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore"))
    now_s = datetime.now(TZ).strftime("%d.%m. %H:%M")

    dr_rows, gm_rows = list(), list()
    for lk in locks:
        nm = str(lk.get("name", "Schloss")).strip()
        st = lk.get("state", dict())
        lbl, bg, fg = STATE_MAP.get(int(st.get("state", 255) or 255), ("Unbekannt", "#f1f5f9", "#475569"))
        door_tag = " <span style='padding:1px 6px;border-radius:4px;background:#fee2e2;color:#b91c1c;font-weight:700'>&#9888; T&uuml;r offen</span>" if int(st.get("doorState", 0) or 0) == 3 else ""
        bat_pct = st.get("batteryCharge") if st.get("batteryCharge") is not None else st.get("batteryChargeState")
        bat_crit = bool(st.get("batteryCritical"))
        if bat_pct is not None:
            bcol = "#b91c1c" if (bat_crit or int(bat_pct) <= 20) else "#475569"
            bat_txt = f" &bull; Batterie: <b style='color:{bcol}'>{int(bat_pct)} %</b>"
        else:
            bat_txt = " &bull; <b style='color:#b91c1c'>&#9888; Batterie schwach</b>" if bat_crit else " &bull; Batterie: <b style='color:#15803d'>OK</b>"
        if st.get("keypadBatteryCritical"):
            bat_txt += " &bull; <b style='color:#b91c1c'>&#9888; Keypad schwach</b>"
        if st.get("doorsensorBatteryCritical"):
            bat_txt += " &bull; <b style='color:#b91c1c'>&#9888; T&uuml;rsensor schwach</b>"
        row = f"<div style='margin-top:4px;padding-top:4px;border-top:1px dashed #cbd5e1'><b>{nm}:</b> <span style='padding:1px 7px;border-radius:4px;background:{bg};color:{fg};font-weight:700'>{lbl}</span>{door_tag}{bat_txt}</div>"
        if "gmain" in nm.lower():
            gm_rows.append((nm, row))
        else:
            dr_rows.append((nm, row))

    dr_rows.sort(key=lambda x: 0 if "oben" in x.__str__().lower() else 1)
    h_dr = f"<div class='nuki-box' style='background:#f8fafc;border:1px solid #cbd5e1;border-radius:7px;padding:8px 11px;margin-bottom:10px;font-size:12.5px;color:#1e293b'><div><b>Nuki T&uuml;rschl&ouml;sser</b> <span style='font-size:11px;color:#64748b'>({now_s} Uhr)</span></div>{''.join(r for _, r in dr_rows)}</div><!-- /NUKI_BOX -->" if dr_rows else ""
    h_gm = f"<div class='nuki-box' style='background:#f8fafc;border:1px solid #cbd5e1;border-radius:7px;padding:8px 11px;margin-bottom:10px;font-size:12.5px;color:#1e293b'><div><b>Nuki T&uuml;rschloss</b> <span style='font-size:11px;color:#64748b'>({now_s} Uhr)</span></div>{''.join(r for _, r in gm_rows)}</div><!-- /NUKI_BOX -->" if gm_rows else ""
    open(CACHE_DR, "w", encoding="utf-8").write(h_dr)
    open(CACHE_GM, "w", encoding="utf-8").write(h_gm)
    inject_nuki(h_dr, h_gm)
    print(f"NUKI OK ({len(dr_rows)} Driedorf, {len(gm_rows)} Gmain).")
except Exception as ex:
    inject_nuki(open(CACHE_DR, "r", encoding="utf-8").read() if os.path.exists(CACHE_DR) else "", open(CACHE_GM, "r", encoding="utf-8").read() if os.path.exists(CACHE_GM) else "")
    print("NUKI Fehler:", ex)