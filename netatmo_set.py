import os, json, time, urllib.request, urllib.parse

CID = os.environ.get("NETATMO_CLIENT_ID", "").strip()
CSEC = os.environ.get("NETATMO_CLIENT_SECRET", "").strip()
ENV_RTOK = os.environ.get("NETATMO_REFRESH_TOKEN", "").strip()
RTOK = ENV_RTOK

TOKEN_CACHE = "site/.netatmo_token.json"
if os.path.exists(TOKEN_CACHE):
    try:
        c = json.load(open(TOKEN_CACHE, "r", encoding="utf-8"))
        if c.get("refresh_token") and c.get("orig_rtok") == ENV_RTOK:
            RTOK = c["refresh_token"].strip()
    except Exception:
        pass

TARGET_ROOM = os.environ.get("TARGET_ROOM", "").strip()
TARGET_TEMP = os.environ.get("TARGET_TEMP", "").strip()
DURATION_H = int((os.environ.get("TARGET_HOURS") or os.environ.get("DURATION_H") or "3") or "3")

ROOMS = {
    "Bad unten": ("59784d50f96b1164688b5802", "3032196856"),
    "B\u00fcro": ("59784eacee261c53488b5831", "1726121740"),
    "Bad oben": ("597851a6e6da23627e8b587a", "237826614"),
    "Wohnzi": ("5d94962b52aa5f001a5ca174", "3273349144")
}

TARGET_SCHED = os.environ.get("TARGET_SCHEDULE_ID", "").strip()
if TARGET_SCHED:
    if TARGET_ROOM not in ROOMS:
        raise SystemExit(f"Unbekannter Raum: {TARGET_ROOM}")
    host = "api." + "netatmo" + ".com"
    body = urllib.parse.urlencode({"grant_type": "refresh_token", "refresh_token": RTOK, "client_id": CID, "client_secret": CSEC}).encode("utf-8")
    with urllib.request.urlopen(urllib.request.Request(f"https://{host}/oauth2/token", data=body, headers={"Content-Type": "application/x-www-form-urlencoded"}), timeout=20) as r:
        tok = json.loads(r.read().decode("utf-8"))
    ACCESS_TOKEN = tok["access_token"]
    if tok.get("refresh_token"):
        os.makedirs("site", exist_ok=True)
        json.dump({"refresh_token": tok["refresh_token"], "orig_rtok": ENV_RTOK}, open(TOKEN_CACHE, "w", encoding="utf-8"))
    home_id, _ = ROOMS[TARGET_ROOM]
    sw_req = urllib.request.Request(
        f"https://{host}/api/switchhomeschedule",
        data=urllib.parse.urlencode({"home_id": home_id, "schedule_id": TARGET_SCHED}).encode("utf-8"),
        headers={"Authorization": f"Bearer {ACCESS_TOKEN}", "Content-Type": "application/x-www-form-urlencoded"}
    )
    with urllib.request.urlopen(sw_req, timeout=20) as r:
        res = json.loads(r.read().decode("utf-8"))
    print(f"Heizprogramm umgeschaltet ({TARGET_ROOM} -> {TARGET_SCHED}):", res.get("status"))
    raise SystemExit(0)

if TARGET_ROOM not in ROOMS:
    raise SystemExit(f"Unbekannter Raum: {TARGET_ROOM}")

host = "api." + "netatmo" + ".com"
body = urllib.parse.urlencode({
    "grant_type": "refresh_token", "refresh_token": RTOK,
    "client_id": CID, "client_secret": CSEC
}).encode("utf-8")
req = urllib.request.Request(f"https://{host}/oauth2/token", data=body, headers={"Content-Type": "application/x-www-form-urlencoded"})
with urllib.request.urlopen(req, timeout=20) as r:
    tok = json.loads(r.read().decode("utf-8"))

ACCESS_TOKEN = tok["access_token"]
if tok.get("refresh_token"):
    os.makedirs("site", exist_ok=True)
    json.dump({"refresh_token": tok["refresh_token"], "orig_rtok": ENV_RTOK}, open(TOKEN_CACHE, "w", encoding="utf-8"))

home_id, room_id = ROOMS[TARGET_ROOM]
params = {"home_id": home_id, "room_id": room_id}
if TARGET_TEMP.lower().startswith("zeitplan"):
    params["mode"] = "home"
else:
    params["mode"] = "manual"
    params["temp"] = str(float(TARGET_TEMP.replace(",", ".")))
    params["endtime"] = str(int(time.time()) + DURATION_H * 3600)

set_req = urllib.request.Request(
    f"https://{host}/api/setroomthermpoint",
    data=urllib.parse.urlencode(params).encode("utf-8"),
    headers={"Authorization": f"Bearer {ACCESS_TOKEN}", "Content-Type": "application/x-www-form-urlencoded"}
)
with urllib.request.urlopen(set_req, timeout=20) as r:
    res = json.loads(r.read().decode("utf-8"))
print(f"Sollwert gesetzt ({TARGET_ROOM} -> {TARGET_TEMP}):", res.get("status"))