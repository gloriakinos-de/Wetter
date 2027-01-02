import os, json, re, subprocess, time, urllib.request

raw = os.environ.get("REOLINK_CAMS", "").strip()
if not raw:
    print("REOLINK_CAMS Secret ist leer!")
    raise SystemExit(1)

cams = []
try:
    data = json.loads(raw)
    if isinstance(data, dict):
        for k, v in data.items():
            if isinstance(v, dict):
                cams.append({"name": v.get("name", k), "uid": v.get("uid", k), "user": v.get("user", "admin"), "pass": v.get("password") or v.get("pass", "")})
            else:
                cams.append({"name": k, "uid": k, "user": "admin", "pass": str(v)})
    elif isinstance(data, list):
        for v in data:
            cams.append({"name": v.get("name", v.get("uid", "?")), "uid": v.get("uid", ""), "user": v.get("user", "admin"), "pass": v.get("password") or v.get("pass", "")})
except Exception:
    for line in raw.splitlines():
        parts = [p.strip() for p in re.split(r"[;|,]", line) if p.strip()]
        if len(parts) >= 3:
            cams.append({"name": parts[0], "uid": parts[1], "user": "admin", "pass": parts[2]})
        elif len(parts) == 2:
            cams.append({"name": parts[0], "uid": parts[0], "user": "admin", "pass": parts[1]})

print(f"Gefundene Kameras in REOLINK_CAMS: {len(cams)}")

subprocess.run(["sudo", "apt-get", "update", "-qq"], check=False)
subprocess.run(["sudo", "apt-get", "install", "-y", "-qq", "libgstrtspserver-1.0-0", "gstreamer1.0-plugins-base", "mosquitto", "mosquitto-clients"], check=False)
subprocess.run(["mosquitto", "-d", "-p", "1883"], check=False)
time.sleep(1)

import shutil
os.makedirs("site", exist_ok=True)
nl_bin = ""
if os.path.exists("site/.neolink_bin") and os.path.getsize("site/.neolink_bin") > 1000000:
    shutil.copy2("site/.neolink_bin", "/tmp/neolink")
    os.chmod("/tmp/neolink", 0o755)
    nl_bin = "/tmp/neolink"
gh_api = "https://" + ".".join(("api", "github", "com"))
for repo in ["QuantumEntangledAndy/neolink", "thirtythreeforty/neolink"]:
    if nl_bin:
        break
    try:
        req = urllib.request.Request(f"{gh_api}/repos/{repo}/releases", headers={"User-Agent": "Mozilla/5.0"})
        rels = json.loads(urllib.request.urlopen(req, timeout=15).read().decode("utf-8"))
        for rel in rels[:4]:
            for asset in rel.get("assets", []):
                aname = asset.get("name", "").lower()
                aurl = asset.get("browser_download_url", "")
                if ("x86_64" in aname or "amd64" in aname) and "arm" not in aname and "aarch" not in aname and not aname.endswith((".deb", ".sha256", ".sig")):
                    print(f"Lade {repo} -> {asset['name']} ...")
                    dl = "/tmp/nl_dl"
                    subprocess.run(["curl", "-fsSL", "-L", aurl, "-o", dl], check=True)
                    if aname.endswith((".tar.gz", ".tgz")):
                        subprocess.run(["tar", "-xzf", dl, "-C", "/tmp"], check=True)
                    elif aname.endswith(".zip"):
                        subprocess.run(["unzip", "-o", dl, "-d", "/tmp"], check=True)
                    else:
                        os.replace(dl, "/tmp/neolink")
                    for root, _, files in os.walk("/tmp"):
                        for fn in files:
                            if fn == "neolink":
                                fp = os.path.join(root, fn)
                                if os.path.getsize(fp) > 1000000:
                                    os.chmod(fp, 0o755)
                                    nl_bin = fp
                                    break
                    if nl_bin:
                        break
            if nl_bin:
                break
    except Exception as ex:
        print(f"Hinweis {repo}: {ex}")

if not nl_bin:
    print("Konnte kein x86_64-Release finden.")
    raise SystemExit(1)

if not os.path.exists("site/.neolink_bin"): shutil.copy2(nl_bin, "site/.neolink_bin")
print("Neolink bereit:", nl_bin)
cfg_lines = ['bind = "127.0.0.1"', 'bind_port = 8554', '[mqtt]', 'broker_addr = "127.0.0.1"', 'port = 1883', '']
for c in cams:
    cfg_lines += [
        '[[cameras]]',
        f'name = "{c["name"]}"',
        f'username = "{c["user"]}"',
        f'password = "{c["pass"]}"',
        f'uid = "{c["uid"]}"',
        'discovery = "Relay"',
        'push_notifications = false',
        'pause_on_disconnect = false',
        '[cameras.mqtt]',
        'enable_battery = true',
        'battery_update = 500',
        'enable_preview = false',
        'enable_motion = false',
        'enable_light = false',
        'enable_floodlight = false',
        ''
    ]

cfg_path = "/tmp/neolink_test.toml"
open(cfg_path, "w", encoding="utf-8").write("\n".join(cfg_lines))

mq = subprocess.Popen(["mosquitto_sub", "-h", "127.0.0.1", "-t", "neolink/#", "-v"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
proc = subprocess.Popen([nl_bin, "mqtt", "--config", cfg_path], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
t_end = time.time() + 20
while time.time() < t_end:
    line = proc.stdout.readline()
    if not line:
        if proc.poll() is not None:
            break
        time.sleep(0.2)
        continue
    pass

proc.terminate()
mq.terminate()
out_mq, _ = mq.communicate(timeout=2)
print("=== MQTT-ERGEBNISSE ===")
print("\n".join(ln for ln in sorted(set(out_mq.splitlines())) if "battery" in ln or "status" in ln))