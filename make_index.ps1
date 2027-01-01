function Get-MosmixTag($f, $fallback) {
    $fp = Join-Path 'site' $f
    if (Test-Path $fp) {
        $c = [IO.File]::ReadAllText($fp, [Text.UTF8Encoding]::new($false))
        if ($c -match '(?:Lauf|Stand|Ausgabe|Rechenlauf)[^0-9]{0,25}(\d{2}:\d{2})\s*Uhr') {
            return "Lauf von $($Matches[1]) Uhr"
        }
        if ($c -match '\d{2}\.\d{2}\.\d{4}\s+(\d{2}:\d{2})\s*Uhr') {
            return "Lauf von $($Matches[1]) Uhr"
        }
    }
    return $fallback
}
$tagM_Dr  = Get-MosmixTag 'mosmix_driedorf.html' 'Lokal'
$tagMS_Dr = Get-MosmixTag 'mosmix_s_driedorf.html' '1h-Update'
$tagM_Gm  = Get-MosmixTag 'mosmix_gmain.html' 'Lokal'
$tagMS_Gm = Get-MosmixTag 'mosmix_s_gmain.html' '1h-Update'
function Get-WarnBadge($f, $href) {
    $fp = Join-Path 'site' $f
    if (Test-Path $fp) {
        $txt = [IO.File]::ReadAllText($fp, [Text.UTF8Encoding]::new($false))
        if ($txt -match '&#9888;|\u26A0') {
            return " <a href='$href' target='_blank' title='Amtliche DWD-Wetterwarnung aktiv!' style='display:inline-block;background:#dc2626;color:#fff;font-weight:900;border-radius:50%;width:19px;height:19px;line-height:19px;text-align:center;font-size:13px;text-decoration:none;margin-left:6px;vertical-align:middle'>!</a>"
        }
    }
    return ''
}
$wb_Dr = ''
$wb_Gm = ''
$bDr = ''
if ((Test-Path 'site/.warn_dr.html') -and ([IO.File]::ReadAllText('site/.warn_dr.html',[Text.Encoding]::UTF8) -match '&#9888;|âš ')) {
    $bDr = "`r`n      <div class='warn-banner-dr' style='background:#fee2e2;border:1px solid #fca5a5;border-left:5px solid #dc2626;border-radius:7px;padding:7px 11px;margin-bottom:8px;font-size:12.5px;color:#7f1d1d'><a href='text_driedorf.html' target='_blank' style='color:#7f1d1d;font-weight:700;text-decoration:none'>&#9888; Aktive Wetterwarnung (DWD / Wind&amp;Wetter) f&uuml;r Driedorf &rarr; Details &ouml;ffnen</a></div><!-- /WARN_BANNER -->"
}
$bGm = ''
if ((Test-Path 'site/.warn_gm.html') -and ([IO.File]::ReadAllText('site/.warn_gm.html',[Text.Encoding]::UTF8) -match '&#9888;|âš ')) {
    $bGm = "`r`n      <div class='warn-banner-gm' style='background:#ffedd5;border:1px solid #fdba74;border-left:5px solid #ea580c;border-radius:7px;padding:7px 11px;margin-bottom:8px;font-size:12.5px;color:#7c2d12'><a href='text_gmain.html' target='_blank' style='color:#7c2d12;font-weight:700;text-decoration:none'>&#9888; Aktive Wetterwarnung (DWD / UBIMET) f&uuml;r Bayerisch Gmain &rarr; Details &ouml;ffnen</a></div><!-- /WARN_BANNER -->"
}
New-Item -ItemType Directory -Path 'site' -Force | Out-Null
$tz = [TimeZoneInfo]::FindSystemTimeZoneById('Europe/Berlin')
$now = [TimeZoneInfo]::ConvertTimeFromUtc([datetime]::UtcNow, $tz).ToString('dd.MM.yyyy HH:mm')
$p = 'https://'
$uLdk = $p + 'kachelmannwetter' + '.com/de/regenradar/lahn-dill-kreis'
$uBgl = $p + 'kachelmannwetter' + '.com/de/regenradar/berchtesgadener-land'

$html = @"
<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cockpit</title>
<style>
  body { font-family: Segoe UI, Arial, sans-serif; background: #f1f5f9; color: #0f172a; margin: 16px; }
  .wrap { max-width: 960px; margin: 0 auto; }
  h1 { font-size: 22px; color: #1e3a8a; margin: 0 0 4px; }
  .sub { font-size: 13px; color: #475569; margin-bottom: 18px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }
  .card { background: #fff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 16px; }
  .hdr { border-bottom: 2px solid #e2e8f0; padding-bottom: 6px; margin: 0 0 12px; } .hdr h2 { display: inline; margin: 0; padding: 0; border: none; font-size: 17px; color: #1e40af; }
  .btns { display: flex; flex-direction: column; gap: 8px; }
  a.btn { display: flex; justify-content: space-between; align-items: center; padding: 11px 14px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 7px; text-decoration: none; color: #0f172a; font-weight: 600; font-size: 14px; }
  a.btn:hover { background: #eff6ff; border-color: #3b82f6; color: #1d4ed8; }
  a.radar { background: #f0fdf4; border-color: #86efac; color: #166534; }
  a.rev { background: #fefce8; border-color: #fde047; color: #854d0e; }
  a.txt { background: #f0f9ff; border-color: #bae6fd; color: #0369a1; }
  span.tag { font-size: 11px; font-weight: 500; color: #64748b; }
</style>
</head>
<body>
<div class="wrap">
  <h1>Cockpit</h1>
  <div class="sub">Datenstand: <b>$now Uhr</b> &bull; Browser-Reload: <b id="brRel">--:--</b> <span id="cdRel" style="color:#64748b;font-size:11.5px">(n&auml;chster um --:-- Uhr)</span> &nbsp;<button id="btnFast" onclick="runWf('hourly')" style="background:#0f766e;color:#fff;border:none;border-radius:5px;padding:3px 9px;font-size:12px;font-weight:600;cursor:pointer">&#8635; MOSMIX_S (35 Sek.)</button> <button id="btnLive" onclick="runWf('live')" style="background:#b45309;color:#fff;border:none;border-radius:5px;padding:3px 9px;font-size:12px;font-weight:600;cursor:pointer">&#8635; Netatmo &amp; E3DC</button> <button id="btnDepot" onclick="runWf('depot')" style="background:#15803d;color:#fff;border:none;border-radius:5px;padding:3px 9px;font-size:12px;font-weight:600;cursor:pointer">&#8635; Depot</button> <button id="btnFull" onclick="runWf('full')" style="background:#1e3a8a;color:#fff;border:none;border-radius:5px;padding:3px 9px;font-size:12px;font-weight:600;cursor:pointer">&#8635; Komplett-Lauf</button><div id="runMsg" style="margin-top:4px;font-size:12px;font-weight:600"></div></div>
<script>
  async function resetReolink(cam, btn){
    let pat=(localStorage.getItem('gh_wetter_pat')||'').trim();
    if(!pat){ pat=(prompt('GitHub Token eingeben:')||'').trim(); if(!pat) return; localStorage.setItem('gh_wetter_pat',pat); }
    btn.disabled=true; btn.textContent='...';
    const base=window.location.protocol+'//'+['api','github','com'].join('.')+'/repos/gloriakinos-de/Wetter/actions/workflows';
    const wfs=(await (await fetch(base,{headers:{'Authorization':'Bearer '+pat,'Accept':'application/vnd.github+json'}})).json()).workflows||[];
    const wf=wfs.find(w=>/update_reolink\.yml$/i.test(w.path));
    if(wf){
      const r=await fetch(base+'/'+wf.id+'/dispatches',{method:'POST',headers:{'Authorization':'Bearer '+pat,'Accept':'application/vnd.github+json','Content-Type':'application/json'},body:JSON.stringify({ref:'main',inputs:{reset_cam:cam}})});
      if(r.ok && btn.parentElement){ btn.parentElement.innerHTML='<b>'+cam.replace('Ziegen ','')+':</b> <span style="padding:1px 6px;border-radius:4px;background:#dcfce7;color:#15803d;font-weight:700">OK</span>'; return; }
    }
    btn.disabled=false; btn.textContent='âœ“ Reset';
  }
async function runWf(mode){
  let pat = (localStorage.getItem('gh_wetter_pat')||'').trim();
  if(!pat){
    pat = (prompt('Bitte einmalig deinen Geraete-Token (github_pat_...) eingeben:')||'').trim();
    if(!pat) return;
    localStorage.setItem('gh_wetter_pat', pat);
  }
  const b1 = document.getElementById('btnFast'), b2 = document.getElementById('btnFull'), b3 = document.getElementById('btnLive'), msg = document.getElementById('runMsg');
  const u = window.location.hostname.split('.')[0], rp = window.location.pathname.split('/')[1] || 'Wetter';
  const baseApi = window.location.protocol + '//' + ['api','github','com'].join('.') + ['','repos',u,rp,'actions','workflows'].join('/');
  b1.disabled = b2.disabled = b3.disabled = true; msg.style.color = '#0369a1';
  msg.textContent = mode === 'depot' ? 'Starte Musterdepot-Update...' : (mode === 'hourly' ? 'Starte schnellen MOSMIX_S-Lauf...' : (mode === 'live' ? 'Starte Netatmo & E3DC Live-Abruf...' : 'Starte Komplett-Lauf (inkl. 16d-Trend)...'));
  try {
    const lr = await fetch(baseApi, {headers:{'Authorization':'Bearer '+pat,'Accept':'application/vnd.github+json'}});
    if(!lr.ok){ throw new Error('Workflow-Liste ('+lr.status+')'); }
    const wfs = (await lr.json()).workflows || [];
    const wf = mode === 'depot' ? (wfs.find(w => /update_depot\.yml$/i.test(w.path)) || wfs.find(w => /musterdepot/i.test(w.name))) : (mode === 'hourly'
      ? (wfs.find(w => /update_hourly\.yml$/i.test(w.path)) || wfs.find(w => /stuendlich/i.test(w.name)))
      : (mode === 'live' ? (wfs.find(w => /update_netatmo\.yml$/i.test(w.path)) || wfs.find(w => /netatmo/i.test(w.name))) : (wfs.find(w => /update\.yml$/i.test(w.path)) || wfs.find(w => /wetter update/i.test(w.name)))));
    if(!wf){ throw new Error('Workflow nicht gefunden'); }
    const dr = await fetch(baseApi + '/' + wf.id + '/dispatches', {
      method:'POST',
      headers:{'Authorization':'Bearer '+pat,'Accept':'application/vnd.github+json','Content-Type':'application/json'},
      body: JSON.stringify({ref:'main'})
    });
    if(dr.status === 204){
      const waitSec = mode === 'depot' ? 20 : (mode === 'hourly' ? 35 : (mode === 'live' ? 45 : 90));
      msg.style.color = '#15803d';
      msg.textContent = (mode === 'depot' ? 'Musterdepot-Update gestartet!' : (mode === 'hourly' ? 'MOSMIX_S-Lauf gestartet!' : (mode === 'live' ? 'Netatmo & E3DC Live gestartet!' : 'Komplett-Lauf gestartet!'))) + ' Seite aktualisiert sich in ' + waitSec + ' Sekunden...';
      setTimeout(()=>{ try { window.top.location.replace(window.top.location.origin + window.top.location.pathname + '?t=' + Date.now()); } catch(e) { window.top.location.reload(); } }, waitSec * 1000);
    } else {
      throw new Error('Status ' + dr.status);
    }
  } catch(e) {
    msg.style.color = '#b91c1c';
    msg.textContent = 'Fehler beim Starten: ' + e.message;
    b1.disabled = b2.disabled = b3.disabled = false;
  }
}
if(!window.__bgReloadSet){
  window.__bgReloadSet = true;
  const _t0 = Date.now();
  const _doRel = () => { try { window.top.location.replace(window.top.location.origin + window.top.location.pathname + '?t=' + Date.now()); } catch(e) { window.top.location.reload(); } };
  setInterval(() => { if(Date.now() - _t0 >= 900000) _doRel(); }, 15000);
  document.addEventListener('visibilitychange', () => { if(!document.hidden && Date.now() - _t0 >= 900000) _doRel(); });
  window.addEventListener('focus', () => { if(Date.now() - _t0 >= 900000) _doRel(); });
  window.addEventListener('pageshow', () => { if(Date.now() - _t0 >= 900000) _doRel(); });
}
if(!window.__cdStarted){
  window.__cdStarted = true;
  const _tStart = Date.now(), _dur = 900000; const _brEl=document.getElementById('brRel'); if(_brEl) _brEl.textContent=new Date().toLocaleTimeString('de-DE',{hour:'2-digit',minute:'2-digit'})+' Uhr';
  const _tick = () => {
    const rem = Math.max(0, _dur - (Date.now() - _tStart));
    const el = document.getElementById('cdRel');
    if(el){
      const m = String(Math.floor(rem/60000)).padStart(2,'0');
      const s = String(Math.floor((rem%60000)/1000)).padStart(2,'0');
      el.textContent = '(n\u00e4chster um ' + new Date(_tStart + _dur).toLocaleTimeString('de-DE',{hour:'2-digit',minute:'2-digit'}) + ' Uhr)';
    }
    if(rem <= 0){
      window.top.location.replace(window.top.location.origin + window.top.location.pathname + '?t=' + Date.now());
    }
  };
  setInterval(_tick, 1000);
  document.addEventListener('visibilitychange', () => { if(!document.hidden) _tick(); });
}
</script>
  <div class="grid">
    <div class="card">
      <div class='hdr'><h2>Driedorf</h2>$wb_Dr</div>
      <!-- WARN_SLOT_DR -->$bDr
      <!-- NETATMO_DRIEDORF -->
      <div class="btns">
        <a class="btn" href="mosmix_driedorf.html" target="_blank">DWD MOSMIX Detail (48h + 10d) <span class="tag">$tagM_Dr</span></a>
        <a class="btn" href="mosmix_s_driedorf.html" target="_blank">DWD MOSMIX_S (St&uuml;ndlich) <span class="tag">$tagMS_Dr</span></a>
        <a class="btn txt" href="text_driedorf.html" target="_blank">48h-Textbericht (ohne Grafiken) <span class="tag">Mobil</span></a>
        <a class="btn" href="mosmix_driedorf_kurz.html" target="_blank">DWD MOSMIX Kompakt (10d) <span class="tag">Lokal</span></a>
        <a class="btn" href="trend16_driedorf.html" target="_blank">16-Tage-Trend (GFS / IFS / AIFS) <span class="tag">Langfrist</span></a>
        <a class="btn radar" href="$uLdk" target="_blank">Regenradar Lahn-Dill <span class="tag">Live</span></a>
        <a class="btn rev" href="rueckblick_04_driedorf.html" target="_blank">R&uuml;ckblick 04-Uhr-Lauf <span class="tag">Vergleich</span></a>
        <a class="btn rev" href="rueckblick_10_driedorf.html" target="_blank">R&uuml;ckblick 10-Uhr-Lauf <span class="tag">Vergleich</span></a>
      </div>
    </div>
    <div class="card">
      <div class='hdr'><h2>Bayerisch Gmain</h2>$wb_Gm</div>
      <!-- WARN_SLOT_GM -->$bGm
      <!-- NETATMO_GMAIN -->
      <div class="btns">
        <a class="btn" href="mosmix_gmain.html" target="_blank">DWD MOSMIX Detail (48h + 10d) <span class="tag">$tagM_Gm</span></a>
        <a class="btn" href="mosmix_s_gmain.html" target="_blank">DWD MOSMIX_S (St&uuml;ndlich) <span class="tag">$tagMS_Gm</span></a>
        <a class="btn txt" href="text_gmain.html" target="_blank">48h-Textbericht (ohne Grafiken) <span class="tag">Mobil</span></a>
        <a class="btn" href="mosmix_gmain_kurz.html" target="_blank">DWD MOSMIX Kompakt (10d) <span class="tag">Lokal</span></a>
        <a class="btn" href="trend16_gmain.html" target="_blank">16-Tage-Trend (GFS / IFS / AIFS) <span class="tag">Langfrist</span></a>
        <a class="btn radar" href="$uBgl" target="_blank">Regenradar BGL <span class="tag">Live</span></a>
        <a class="btn rev" href="rueckblick_04_gmain.html" target="_blank">R&uuml;ckblick 04-Uhr-Lauf <span class="tag">Vergleich</span></a>
        <a class="btn rev" href="rueckblick_10_gmain.html" target="_blank">R&uuml;ckblick 10-Uhr-Lauf <span class="tag">Vergleich</span></a>
      </div>
    </div>
  </div>
</div>
</body>
</html>
"@
[IO.File]::WriteAllText('site/index.html', $html, [Text.UTF8Encoding]::new($false))
