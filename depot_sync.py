import os, re, json, urllib.request, urllib.parse
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
os.makedirs("site", exist_ok=True)
CACHE_DEPOT = "site/.depot_box.html"

def fmt_eur(v):
    s = f"{v:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return s + " &euro;"

def fetch_quote(sym):
    u = "https://" + ".".join(("query1", "finance", "yahoo", "com")) + f"/v8/finance/chart/{urllib.parse.quote(sym)}?interval=1d&range=2d"
    req = urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0", "Accept": "application/json"})
    data = json.loads(urllib.request.urlopen(req, timeout=12).read().decode("utf-8", "ignore"))
    res = (data.get("chart") or {}).get("result") or []
    if not res:
        return None
    meta = res[0].get("meta") or {}
    px = meta.get("regularMarketPrice")
    prev = meta.get("chartPreviousClose") or meta.get("previousClose") or px
    cur = str(meta.get("currency") or "EUR").upper()
    if px is None:
        return None
    return float(px), float(prev), cur

def inject_depot(h):
    if not h or not os.path.exists("site/index.html"):
        return
    idx = re.sub(r"<div class='depot-box'.*?</div>\s*<!-- /DEPOT_BOX -->\s*", "", open("site/index.html", "r", encoding="utf-8").read(), flags=re.S)
    if "<h2>Driedorf</h2>" in idx:
        idx = idx.replace("<h2>Driedorf</h2>", h + "\n      <h2>Driedorf</h2>", 1)
    open("site/index.html", "w", encoding="utf-8").write(idx)

if not os.path.exists("depot.json"):
    raise SystemExit(0)

try:
    items = json.load(open("depot.json", "r", encoding="utf-8"))
    eurusd = None
    total_val, total_prev, total_buy = 0.0, 0.0, 0.0
    rows_html = []

    for it in items:
        qty = float(it.get("qty", 0) or 0)
        buy = float(it.get("buy_eur", 0) or 0)
        total_buy += buy
        q = None
        for sym in it.get("symbols") or []:
            try:
                q = fetch_quote(sym)
                if q:
                    break
            except Exception:
                pass
        if not q:
            continue
        px, prev, cur = q
        if cur == "USD":
            if eurusd is None:
                fx = fetch_quote("EURUSD=X")
                eurusd = fx[0] if fx else 1.08
            px /= eurusd
            prev /= eurusd
        val = px * qty
        pval = prev * qty
        total_val += val
        total_prev += pval
        diff_b = val - buy
        pct_b = (diff_b / buy * 100.0) if buy > 0 else 0.0
        col_b = "#15803d" if diff_b >= 0 else "#b91c1c"
        sgn = "+" if diff_b >= 0 else ""
        rows_html.append(
            f"<div style='display:flex;justify-content:space-between;gap:8px;padding:4px 0;border-top:1px dashed #cbd5e1;font-size:12px'>"
            f"<span><b>{it.get('name')}</b> ({int(qty) if qty.is_integer() else qty} Stk. &times; {fmt_eur(px)})</span>"
            f"<span style='white-space:nowrap'><b>{fmt_eur(val)}</b></span>"
            f"</div>"
        )

    if rows_html:
        day_diff = total_val - total_prev
        day_pct = (day_diff / total_prev * 100.0) if total_prev > 0 else 0.0
        tot_diff = total_val - total_buy
        tot_pct = (tot_diff / total_buy * 100.0) if total_buy > 0 else 0.0
        c_day = "#15803d" if day_diff >= 0 else "#b91c1c"
        c_tot = "#15803d" if tot_diff >= 0 else "#b91c1c"
        now_s = datetime.now(TZ).strftime("%d.%m. %H:%M")
        box = (
            "<div class='depot-box' style='background:#f8fafc;border:1px solid #94a3b8;border-left:5px solid #1e3a8a;border-radius:7px;padding:8px 12px;margin-bottom:12px;font-size:13px;color:#0f172a'>"
            f"<div style='display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:6px'>"
            f"<span><b>Musterdepot:</b> <b style='font-size:15px;color:#1e3a8a'>{fmt_eur(total_val)}</b> "
            f"<span style='font-size:12px;color:{c_day};font-weight:700'>({'+' if day_diff >= 0 else ''}{fmt_eur(day_diff)} / {'+' if day_pct >= 0 else ''}{day_pct:.2f} % heute)</span> "
            f"</span>"
            f"<span style='display:flex;align-items:center;gap:8px'><span style='font-size:11px;color:#64748b'>Stand: {now_s} Uhr</span><a href='depot_statistik.html' style='background:#1e3a8a;color:#fff;text-decoration:none;padding:2px 8px;border-radius:4px;font-size:11.5px;font-weight:700'>Statistik</a></span>"
            f"</div>"
            f"<details style='margin-top:5px'><summary style='cursor:pointer;font-size:11.5px;color:#1e3a8a;font-weight:600'>Einzelpositionen ({len(rows_html)}) anzeigen</summary><div style='margin-top:4px'>{''.join(rows_html)}</div></details>"
            "</div><!-- /DEPOT_BOX -->"
        )
        open(CACHE_DEPOT, "w", encoding="utf-8").write(box)
        inject_depot(box)
        hd = json.load(open("site/.depot_hist.json", "r", encoding="utf-8")) if os.path.exists("site/.depot_hist.json") else {}
        tk = datetime.now(TZ).strftime("%Y-%m-%d")
        rc = hd.setdefault(tk, {}); rc["val"] = round(total_val, 2)
        rc["min"] = round(min(float(rc.get("min", total_val)), total_val), 2); rc["max"] = round(max(float(rc.get("max", total_val)), total_val), 2)
        for ko in list(sorted(hd.keys()))[:-30]: hd.pop(ko, None)
        json.dump(hd, open("site/.depot_hist.json", "w", encoding="utf-8"))
        htrs = "".join(f"<tr><td><b>{datetime.strptime(k,'%Y-%m-%d').strftime('%d.%m.%Y')}</b></td><td style='text-align:right'>{fmt_eur(float(hd[k].get('min',hd[k]['val'])))}</td><td style='text-align:right'>{fmt_eur(float(hd[k].get('max',hd[k]['val'])))}</td><td style='text-align:right'><b>{fmt_eur(float(hd[k]['val']))}</b></td></tr>" for k in sorted(hd.keys(), reverse=True))
        open("site/depot_statistik.html", "w", encoding="utf-8").write(f"<!doctype html><html lang='de'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>Musterdepot Statistik</title><style>body{{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;margin:14px;font-size:13.5px;max-width:860px}}.card{{background:#fff;border:1px solid #cbd5e1;border-radius:8px;padding:12px 14px;margin-bottom:14px}}h2{{color:#1e3a8a;margin:0 0 8px 0;font-size:18px}}table{{width:100%;border-collapse:collapse;font-size:12.5px}}th,td{{padding:7px 8px;border-bottom:1px solid #e2e8f0}}th{{background:#f8fafc;text-align:left}}</style></head><body><div style='margin-bottom:10px'><a href='index.html' style='display:inline-block;padding:6px 11px;background:#e2e8f0;color:#1e3a8a;text-decoration:none;border-radius:5px;font-weight:600'>&larr; Wetter-Cockpit</a></div><div class='card'><h2>Musterdepot &ndash; Statistik ({now_s} Uhr)</h2><div>Aktueller Gesamtwert: <b style='font-size:16px;color:#1e3a8a'>{fmt_eur(total_val)}</b></div></div><div class='card'><table><thead><tr><th>Position</th><th style='text-align:right'>Wert</th></tr></thead><tbody>{''.join(rows_html).replace('div style=','tr><td colspan=2 style=')}</tbody></table></div><div class='card'><table><thead><tr><th>Datum</th><th style='text-align:right'>Tages-Tief</th><th style='text-align:right'>Tages-Hoch</th><th style='text-align:right'>Depotwert</th></tr></thead><tbody>{htrs}</tbody></table></div></body></html>")
        print(f"DEPOT OK ({len(rows_html)} Positionen, Summe {total_val:.2f} EUR).")
    elif os.path.exists(CACHE_DEPOT):
        inject_depot(open(CACHE_DEPOT, "r", encoding="utf-8").read())
except Exception as ex:
    if os.path.exists(CACHE_DEPOT):
        inject_depot(open(CACHE_DEPOT, "r", encoding="utf-8").read())
    print("DEPOT Hinweis:", ex)