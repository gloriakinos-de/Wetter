import os, json, re, time
from datetime import datetime
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Berlin")
USER = os.environ.get("E3DC_USER", "").strip()
PASS = os.environ.get("E3DC_PASS", "").strip()
SERIAL = os.environ.get("E3DC_SERIAL", "702027010257").replace("S10-", "").strip()

if not (USER and PASS):
    print("E3DC_USER oder E3DC_PASS fehlt.")
    raise SystemExit(0)

try:
    from playwright.sync_api import sync_playwright
except Exception as ex:
    print("Playwright nicht installiert:", ex)
    raise SystemExit(0)

captured = {}

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(locale="de-DE")
    page = ctx.new_page()

    def on_response(resp):
        u = resp.url
        if "e3dc.e3dc.com" in u and resp.status == 200:
            try:
                ct = resp.headers.get("content-type", "")
                if "json" in ct:
                    captured[u] = resp.json()
            except Exception:
                pass

    page.on("response", on_response)
    h_web = "my." + "e3dc." + "com"
    page.goto(f"https://{h_web}", wait_until="networkidle", timeout=45000)

    # Login-Felder ausfuellen (E-Mail + Passwort)
    try:
        page.wait_for_selector("input[type='password']", timeout=20000)
        user_inputs = page.locator("input[type='email'], input[type='text'], input[name*='user'], input[name*='mail']")
        if user_inputs.count() > 0:
            user_inputs.first.fill(USER)
        page.locator("input[type='password']").first.fill(PASS)
        page.locator("button[type='submit'], input[type='submit']").first.click()
        page.wait_for_timeout(8000)
        print('URL nach Login:', page.url, 'Titel:', page.title())
        page.goto(f'https://{h_web}/storages/{SERIAL}', wait_until='networkidle', timeout=30000)
        page.wait_for_timeout(8000)
    except Exception as ex:
        print("Login-Schritt Hinweis:", ex)

    browser.close()

print("Abgefangene E3/DC API-Endpunkte:", list(captured.keys()))
for k, v in captured.items():
    print("DATEN", k, "->", json.dumps(v)[:450])