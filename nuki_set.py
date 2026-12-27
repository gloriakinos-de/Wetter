import os, sys, time, json, urllib.request

TOK = os.environ.get("NUKI_API_TOKEN", "").strip()
TARGET = os.environ.get("NUKI_SCHLOSS", "").strip().lower()
ACTION = os.environ.get("NUKI_AKTION", "").strip().lower()
ACT_MAP = {"unlock": 1, "lock": 2, "unlatch": 3}

if not (TOK and TARGET and ACTION in ACT_MAP):
    print("Nuki-Parameter unvollstaendig."); sys.exit(1)

api_base = "https://" + ".".join(("api", "nuki", "io")) + "/smartlock"
hdrs = {"Authorization": f"Bearer {TOK}", "Accept": "application/json", "Content-Type": "application/json", "User-Agent": "Mozilla/5.0"}
locks = json.loads(urllib.request.urlopen(urllib.request.Request(api_base, headers=hdrs), timeout=20).read().decode("utf-8", "ignore"))

sid, sname = None, ""
for lk in locks:
    nm = str(lk.get("name", "")).strip()
    if "gmain" not in nm.lower() and TARGET in nm.lower():
        sid, sname = lk.get("smartlockId"), nm
        break

if not sid:
    print(f"Driedorf-Schloss '{TARGET}' nicht gefunden."); sys.exit(1)

req = urllib.request.Request(f"{api_base}/{sid}/action", data=json.dumps({"action": ACT_MAP[ACTION]}).encode("utf-8"), headers=hdrs, method="POST")
with urllib.request.urlopen(req, timeout=20) as r:
    print(f"NUKI Aktion '{ACTION}' ({ACT_MAP[ACTION]}) an '{sname}' gesendet (HTTP {r.status}).")

for _ in range(8):
    time.sleep(2)
    try:
        st_now = json.loads(urllib.request.urlopen(urllib.request.Request(f"{api_base}/{sid}", headers=hdrs), timeout=15).read().decode("utf-8", "ignore"))
        cur_s = int(st_now.get("state", dict()).get("state", 0) or 0)
        if cur_s not in (2, 4, 7):
            print(f"NUKI Endzustand erreicht (state={cur_s}).")
            break
    except Exception:
        pass