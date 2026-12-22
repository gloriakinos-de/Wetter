import os, json, urllib.request, urllib.parse
from playwright.sync_api import sync_playwright

USER = os.environ.get("E3DC_USER", "").strip()
PASS = os.environ.get("E3DC_PASS", "").strip()
SERIAL = os.environ.get("E3DC_SERIAL", "702027010257").replace("S10-", "").strip()

if not (USER and PASS):
    print("E3DC_USER oder E3DC_PASS fehlt.")
    raise SystemExit(0)

h_web = "my." + "e3dc." + "com"
h_api = "e3dc." + "e3dc." + "com"
jwt_token = None
captured = {}

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(locale="de-DE")
    page = ctx.new_page()

    def on_response(resp):
        u = resp.url
        if h_api in u and resp.status == 200:
            try:
                if "json" in resp.headers.get("content-type", ""):
                    captured[u] = resp.json()
            except Exception:
                pass

    page.on("response", on_response)
    page.goto(f"https://{h_web}", wait_until="networkidle", timeout=45000)

    page.wait_for_selector("input[type='password']", timeout=20000)
    user_inputs = page.locator("input[type='email'], input[type='text'], input[name*='user'], input[name*='mail']")
    if user_inputs.count() > 0:
        user_inputs.first.fill(USER)
    page.locator("input[type='password']").first.fill(PASS)
    page.locator("button[type='submit'], input[type='submit']").first.click()

    # Warten bis SAML-Redirect die URL mit token= erreicht
    for _ in range(25):
        if "token=" in page.url:
            qs = urllib.parse.parse_qs(urllib.parse.urlparse(page.url).query)
            if qs.get("token"):
                jwt_token = qs["token"][0]
                break
        page.wait_for_timeout(1000)

    # Kurz warten, damit die SPA selbst auch noch API-Requests abfeuert
    page.wait_for_timeout(6000)
    browser.close()

print("Token aus SAML-URL gefunden:", bool(jwt_token))
print("SPA-Endpunkte:", list(captured.keys()))

if jwt_token:
    for ep in [
        f"https://{h_api}/storages/{SERIAL}/status",
        f"https://{h_api}/storages/{SERIAL}",
        f"https://{h_api}/storages/{SERIAL}/statistics",
        f"https://{h_api}/storages/{SERIAL}/energy"
    ]:
        try:
            req = urllib.request.Request(ep, headers={"Authorization": f"Bearer {jwt_token}", "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=15) as r:
                print("TREFFER", ep, "->", r.read().decode("utf-8")[:500])
        except Exception as ex:
            print("Test", ep, "->", ex)