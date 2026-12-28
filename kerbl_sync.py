import os, re, json
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
EMAIL = os.environ.get("KERBL_EMAIL", "").strip()
PASSW = os.environ.get("KERBL_PASSWORD", "").strip()
os.makedirs("site", exist_ok=True)
CACHE_KERBL = "site/.kerbl_box.html"

def inject_kerbl(h):
    if not h or not os.path.exists("site/index.html"):
        return
    idx = re.sub(r"<div class='kerbl-box'.*?</div>\s*<!-- /KERBL_BOX -->\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
    if "<!-- /VERA_BOX -->" in idx:
        idx = idx.replace("<!-- /VERA_BOX -->", "<!-- /VERA_BOX -->\n      " + h, 1)
    elif "<h2>Driedorf" in idx:
        idx = re.sub(r"(<h2>Driedorf.*?</h2>)", r"\1\n      " + h, idx, count=1, flags=re.S)
    open("site/index.html", "w", encoding="utf-8").write(idx)

if not (EMAIL and PASSW):
    if os.path.exists(CACHE_KERBL):
        inject_kerbl(open(CACHE_KERBL, "r", encoding="utf-8").read())
    raise SystemExit(0)

try:
    from playwright.sync_api import sync_playwright
    dom_lines = []
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(viewport={"width": 1280, "height": 900})
        page = ctx.new_page()
        page.goto("https://app.kerbl-iot.com/dashboard", wait_until="domcontentloaded", timeout=35000)
        page.wait_for_timeout(3000)

        for sel in ("button:has-text('Alle akzeptieren')", "button:has-text('Akzeptieren')", "button:has-text('Accept')"):
            try:
                if page.locator(sel).count() > 0:
                    page.locator(sel).first.click()
                    page.wait_for_timeout(800)
            except Exception:
                pass

        pw_loc = page.locator("input[type='password']")
        if pw_loc.count() > 0:
            em_loc = page.locator("input[type='email'], input[name*='mail' i], input[name*='user' i], input[type='text']")
            if em_loc.count() > 0:
                em_loc.first.fill(EMAIL)
            pw_loc.first.fill(PASSW)
            btn = page.locator("button[type='submit'], button:has-text('Anmelden'), button:has-text('Login'), button:has-text('Sign in')")
            if btn.count() > 0:
                btn.first.click()
            else:
                pw_loc.first.press("Enter")
            page.wait_for_timeout(7000)

        try:
            page.wait_for_load_state("networkidle", timeout=12000)
        except Exception:
            pass
        page.wait_for_timeout(2500)
        dom_lines = [l.strip() for l in page.inner_text("body").splitlines() if l.strip()]
        browser.close()

    full_txt = " | ".join(dom_lines)
    print("KERBL-DOM:", full_txt[:900])

    kv_val = None
    m_kv = re.search(r"(\d+(?:[.,]\d+)?)\s*kV\b", full_txt, re.I)
    if m_kv:
        kv_val = float(m_kv.group(1).replace(",", "."))
    else:
        m_v = re.search(r"\b(\d{3,5})\s*V\b", full_txt)
        if m_v:
            kv_val = round(float(m_v.group(1)) / 1000.0, 2)

    now_s = datetime.now(TZ).strftime("%d.%m. %H:%M")
    if kv_val is not None:
        kv_s = f"{kv_val:.1f}".replace(".", ",")
        if kv_val >= 4.0:
            bg, col = "#dcfce7", "#15803d"
        elif kv_val >= 2.5:
            bg, col = "#fef3c7", "#b45309"
        else:
            bg, col = "#fee2e2", "#b91c1c"
        badge = f"<span style='padding:1px 7px;border-radius:4px;background:{bg};color:{col};font-weight:700'>{kv_s} kV</span>"
        box = (
            "<div class='kerbl-box' style='background:#f0fdf4;border:1px solid #86efac;border-radius:7px;padding:7px 11px;margin-bottom:10px;font-size:12.5px;color:#14532d;display:flex;justify-content:space-between;align-items:center'>"
            f"<span><b>KERBL smart</b> &bull; Weidezaun (Ziegen): {badge}</span>"
            f"<span style='display:flex;align-items:center;gap:8px'><span style='font-size:11px;color:#475569'>({now_s} Uhr)</span>"
            f"<a href='kerbl_statistik.html' target='_blank' rel='noopener' style='background:#15803d;color:#fff;text-decoration:none;padding:2px 8px;border-radius:4px;font-size:11.5px;font-weight:700'>Statistik</a></span>"
            "</div><!-- /KERBL_BOX -->"
        )
        open(CACHE_KERBL, "w", encoding="utf-8").write(box)
        inject_kerbl(box)

        hk_f = "site/.kerbl_hist.json"
        hk = json.load(open(hk_f, "r", encoding="utf-8")) if os.path.exists(hk_f) else {}
        now_dt = datetime.now(TZ)
        tk = now_dt.strftime("%Y-%m-%d")
        rc = hk.setdefault(tk, {})
        rc["val"] = round(kv_val, 2)
        rc["min"] = round(min(float(rc.get("min", kv_val)), kv_val), 2)
        rc["max"] = round(max(float(rc.get("max", kv_val)), kv_val), 2)
        pts = rc.setdefault("pts", [])
        hh_m = now_dt.strftime("%H:%M")
        if not pts or pts[-1][0] != hh_m:
            pts.append([hh_m, round(kv_val, 2)])
        for ko in list(sorted(hk.keys()))[:-30]:
            hk.pop(ko, None)
        json.dump(hk, open(hk_f, "w", encoding="utf-8"))

        d_keys = sorted(hk.keys())
        c_pts = [(datetime.strptime(k, "%Y-%m-%d").strftime("%d.%m."), float(hk[k]["max"])) for k in d_keys] if len(d_keys) >= 2 else [(p[0], float(p[1])) for p in pts]
        svg_k = ""
        if len(c_pts) >= 2:
            W_k, H_k, L_k, R_k, T_k, B_k = 820, 210, 62, 22, 18, 30
            pw_k, ph_k = W_k - L_k - R_k, H_k - T_k - B_k
            vs = [p[1] for p in c_pts]
            vmin, vmax = 0.0, max(6.0, max(vs) + 1.0)
            poly, xl, yl = [], [], []
            for i_c, (lb, vl) in enumerate(c_pts):
                gx = L_k + (i_c / max(1, len(c_pts) - 1)) * pw_k
                gy = T_k + ph_k - ((vl - vmin) / max(1.0, vmax - vmin)) * ph_k
                poly.append(f"{gx:.1f},{gy:.1f}")
                if i_c == 0 or i_c == len(c_pts) - 1 or i_c % max(1, len(c_pts) // 5) == 0:
                    xl.append(f"<text x='{gx:.1f}' y='{H_k - 8}' font-size='11' text-anchor='middle' fill='#475569'>{lb}</text>")
            for st_i in range(4):
                yv = vmin + (vmax - vmin) * (st_i / 3.0)
                gy_l = T_k + ph_k - (st_i / 3.0) * ph_k
                yl.append(f"<line x1='{L_k}' y1='{gy_l:.1f}' x2='{W_k - R_k}' y2='{gy_l:.1f}' stroke='#e2e8f0'/><text x='{L_k - 6}' y='{gy_l + 4:.1f}' font-size='11' text-anchor='end' fill='#475569'>{yv:.1f} kV</text>".replace(".", ","))
            area = f"{L_k},{T_k + ph_k} " + " ".join(poly) + f" {L_k + pw_k},{T_k + ph_k}"
            svg_k = f"<div class='card'><svg viewBox='0 0 {W_k} {H_k}' style='width:100%;height:auto;display:block'>{''.join(yl)}<polygon points='{area}' fill='#15803d' opacity='0.12'/><polyline points='{' '.join(poly)}' fill='none' stroke='#15803d' stroke-width='2.5'/>{''.join(xl)}</svg></div>"
        trs = "".join(f"<tr><td><b>{datetime.strptime(k,'%Y-%m-%d').strftime('%d.%m.%Y')}</b></td><td style='text-align:right'>{float(hk[k].get('min',hk[k]['val'])):.1f} kV</td><td style='text-align:right'>{float(hk[k].get('max',hk[k]['val'])):.1f} kV</td><td style='text-align:right'><b>{float(hk[k]['val']):.1f} kV</b></td></tr>".replace(".", ",") for k in sorted(hk.keys(), reverse=True))
        open("site/kerbl_statistik.html", "w", encoding="utf-8").write(f"<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>KERBL Weidezaun Statistik</title><style>body{{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:13.5px;max-width:860px}}.card{{background:#fff;border:1px solid #cbd5e1;border-radius:8px;padding:12px 14px;margin-bottom:14px}}h2{{color:#15803d;margin:0 0 8px 0;font-size:18px}}table{{width:100%;border-collapse:collapse;font-size:12.5px}}th,td{{padding:7px 8px;border-bottom:1px solid #e2e8f0}}th{{background:#f8fafc;text-align:left}}</style></head><body><div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div><div class='card'><h2>KERBL smart &ndash; Weidezaun (Ziegen) ({now_s} Uhr)</h2><div>Aktuelle Zaunspannung: {badge}</div></div>{svg_k}<div class='card'><table><thead><tr><th>Datum</th><th style='text-align:right'>Tages-Min</th><th style='text-align:right'>Tages-Max</th><th style='text-align:right'>Letzter Wert</th></tr></thead><tbody>{trs}</tbody></table></div></body></html>")
        print(f"KERBL OK: {kv_s} kV")
    elif os.path.exists(CACHE_KERBL):
        inject_kerbl(open(CACHE_KERBL, "r", encoding="utf-8").read())
except Exception as ex:
    if os.path.exists(CACHE_KERBL):
        inject_kerbl(open(CACHE_KERBL, "r", encoding="utf-8").read())
    print("KERBL Hinweis:", ex)