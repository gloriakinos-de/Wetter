import os, shutil
if os.path.exists('site/index.html'): shutil.copyfile('site/index.html', 'site/.index_raw.html')
import os, base64, subprocess

SITE_PASS = os.environ.get("SITE_PASS", "").strip()
os.makedirs("site", exist_ok=True)

# 1. Suchmaschinen komplett aussperren (robots.txt)
open("site/robots.txt", "w", encoding="utf-8").write("User-agent: *\nDisallow: /\n")

if not SITE_PASS:
    print("SITE_PASS nicht gesetzt - nur robots.txt geschrieben.")
    raise SystemExit(0)

LOCK_TPL = """<!doctype html><html lang='de'><head><meta charset='utf-8'>
<meta name='viewport' content='width=device-width,initial-scale=1'>
<meta name='robots' content='noindex,nofollow'>
<title>Geschuetztes Cockpit</title>
<style>body{font-family:Segoe UI,Arial,sans-serif;background:#f4f6f9;color:#0f172a;display:flex;align-items:center;justify-content:center;min-height:92vh;margin:0;padding:16px}
.box{background:#fff;border:1px solid #cbd5e1;border-radius:10px;padding:22px;max-width:360px;width:100%;box-shadow:0 4px 16px rgba(15,23,42,.08)}
h2{margin:0 0 8px 0;color:#1e3a8a;font-size:19px}p{margin:0 0 14px 0;font-size:13.5px;color:#475569}
input{width:100%;padding:10px;border:1px solid #94a3b8;border-radius:6px;font-size:15px;box-sizing:border-box}
button{width:100%;margin-top:12px;padding:10px;background:#1e3a8a;color:#fff;border:none;border-radius:6px;font-size:15px;font-weight:700;cursor:pointer}
#err{color:#b91c1c;font-size:13px;font-weight:600;margin-top:8px}</style></head><body>
<div class='box' id='gate' style='display:none'><h2>Wetter- &amp; Energie-Cockpit</h2>
<p>Bitte Passwort eingeben (wird einmalig in diesem Browser gespeichert):</p>
<input type='password' id='pw' placeholder='Passwort' onkeydown="if(event.key==='Enter')unlock()">
<button onclick='unlock()'>Oeffnen</button><div id='err'></div></div>
<script>
const ENC="__PAYLOAD__";
async function dec(pass){
  const raw=Uint8Array.from(atob(ENC),c=>c.charCodeAt(0));
  const salt=raw.slice(8,16),data=raw.slice(16);
  const km=await crypto.subtle.importKey('raw',new TextEncoder().encode(pass),'PBKDF2',false,['deriveBits']);
  const bits=await crypto.subtle.deriveBits({name:'PBKDF2',salt:salt,iterations:100000,hash:'SHA-256'},km,384);
  const kb=new Uint8Array(bits);
  const key=await crypto.subtle.importKey('raw',kb.slice(0,32),{name:'AES-CBC'},false,['decrypt']);
  const pt=await crypto.subtle.decrypt({name:'AES-CBC',iv:kb.slice(32,48)},key,data);
  return new TextDecoder().decode(pt);
}
async function unlock(autoPass){
  const p=(autoPass!==undefined?autoPass:document.getElementById('pw').value).trim();
  if(!p){document.getElementById('gate').style.display='block';return;}
  try{
    const html=await dec(p);
    localStorage.setItem('cockpit_pass',p);
    document.open();document.write(html);document.close();
  }catch(e){
    localStorage.removeItem('cockpit_pass');
    document.getElementById('gate').style.display='block';
    if(autoPass===undefined)document.getElementById('err').textContent='Falsches Passwort.';
  }
}
__RELOAD_JS__
if(location.pathname.endsWith('/')||location.pathname.endsWith('index.html')){const _t0=Date.now();setInterval(()=>{if(Date.now()-_t0>=900000)location.replace(location.pathname+'?t='+Date.now());},15000);document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-_t0>=900000)location.replace(location.pathname+'?t='+Date.now());});}/*__OUTER_REL__*/
unlock(localStorage.getItem('cockpit_pass')||'');
</script></body></html>"""

cnt = 0
for fn in os.listdir("site"):
    if not fn.endswith(".html"):
        continue
    fp = os.path.join("site", fn)
    raw_html = open(fp, "rb").read()
    if fn == "index.html" and b"__t0" not in raw_html:
        _rel = b"<script>window.__t0=Date.now();setInterval(function(){if(Date.now()-window.__t0>=900000)location.replace(location.pathname+'?t='+Date.now());},15000);document.addEventListener('visibilitychange',function(){if(!document.hidden&&Date.now()-window.__t0>=900000)location.replace(location.pathname+'?t='+Date.now());});</script></body>"
        raw_html = raw_html.replace(b"</body>", _rel)
    if b"__PAYLOAD__" in raw_html or b"Geschuetztes Cockpit" in raw_html:
        continue
    res = subprocess.run(
        ["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-iter", "100000", "-md", "sha256", "-pass", "env:SITE_PASS", "-base64", "-A"],
        input=raw_html, stdout=subprocess.PIPE, check=True
    )
    b64 = res.stdout.decode("ascii").strip()
    r_js = "const _t0=Date.now();setInterval(()=>{if(Date.now()-_t0>=900000)location.reload();},15000);document.addEventListener('visibilitychange',()=>{if(!document.hidden&&Date.now()-_t0>=900000)location.reload();});" if fn == "index.html" else ""
    open(fp, "w", encoding="utf-8").write(LOCK_TPL.replace("__PAYLOAD__", b64).replace("__RELOAD_JS__", r_js))
    cnt += 1

print(f"OK: robots.txt + {cnt} HTML-Seiten mit AES-256 geschuetzt.")