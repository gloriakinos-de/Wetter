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
            f"<span style='font-size:11px;color:#475569'>({now_s} Uhr)</span>"
            "</div><!-- /KERBL_BOX -->"
        )
        open(CACHE_KERBL, "w", encoding="utf-8").write(box)
        inject_kerbl(box)
        print(f"KERBL OK: {kv_s} kV")
    elif os.path.exists(CACHE_KERBL):
        inject_kerbl(open(CACHE_KERBL, "r", encoding="utf-8").read())
except Exception as ex:
    if os.path.exists(CACHE_KERBL):
        inject_kerbl(open(CACHE_KERBL, "r", encoding="utf-8").read())
    print("KERBL Hinweis:", ex)