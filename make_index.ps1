New-Item -ItemType Directory -Path 'site' -Force | Out-Null
$tz = [TimeZoneInfo]::FindSystemTimeZoneById('W. Europe Standard Time')
$now = [TimeZoneInfo]::ConvertTimeFromUtc([datetime]::UtcNow, $tz).ToString('dd.MM.yyyy HH:mm')
$uLdk = 'https://' + 'kachelmannwetter' + '.com/de/regenradar/lahn-dill-kreis'
<a class="btn radar" href="$uNet" target="_blank">Netatmo Wetterstation &ndash; Driedorf <span class="tag">Login &nearr;</span></a>
$uBgl = 'https://' + 'kachelmannwetter' + '.com/de/regenradar/berchtesgadener-land'
$uNet = 'https://' + 'home.netatmo' + '.com/control/dashboard'


$html = @"
<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Wetter-Cockpit &ndash; Driedorf &amp; Bayerisch Gmain</title>
<style>
  body { font-family: 'Segoe UI', Arial, sans-serif; background: #f1f5f9; color: #0f172a; margin: 16px; }
  .wrap { max-width: 960px; margin: 0 auto; }
  h1 { font-size: 22px; color: #1e3a8a; margin: 0 0 4px; }
  .sub { font-size: 13px; color: #475569; margin-bottom: 18px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }
  .card { background: #fff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 16px; box-shadow: 0 1px 4px rgba(0,0,0,0.06); }
  .card h2 { margin: 0 0 12px; font-size: 17px; color: #1e40af; border-bottom: 2px solid #e2e8f0; padding-bottom: 6px; }
  .btns { display: flex; flex-direction: column; gap: 8px; }
  a.btn { display: flex; justify-content: space-between; align-items: center; padding: 11px 14px; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 7px; text-decoration: none; color: #0f172a; font-weight: 600; font-size: 14px; }
  a.btn:hover { background: #eff6ff; border-color: #3b82f6; color: #1d4ed8; }
  a.radar { background: #f0fdf4; border-color: #86efac; color: #166534; }
  span.tag { font-size: 11px; font-weight: 500; color: #64748b; }
</style>
</head>
<body>
<div class="wrap">
  <h1>Wetter-Cockpit</h1>
  <div class="sub">Automatisch aktualisiert: <b>$now Uhr (MEZ/MESZ)</b></div>
  <div class="grid">
    <div class="card">
      <h2>Driedorf (Westerwald &bull; 482 m)</h2>
      <div class="btns">
        <a class="btn" href="mosmix_driedorf.html" target="_blank">DWD MOSMIX Detail (48h + 10d) <span class="tag">Lokal</span></a>
        <a class="btn" href="mosmix_driedorf_kurz.html" target="_blank">DWD MOSMIX Kompakt (10d) <span class="tag">Lokal</span></a>
        <a class="btn" href="trend16_driedorf.html" target="_blank">16-Tage-Trend (GFS / IFS / AIFS) <span class="tag">Langfrist</span></a>
        <a class="btn radar" href="$uLdk" target="_blank">Kachelmannwetter Radar &ndash; Lahn-Dill <span class="tag">Live &nearr;</span></a>
      </div>
    </div>
    <div class="card">
      <h2>Bayerisch Gmain (BGL)</h2>
      <div class="btns">
        <a class="btn" href="mosmix_gmain.html" target="_blank">DWD MOSMIX Detail (48h + 10d) <span class="tag">Lokal</span></a>
        <a class="btn" href="mosmix_gmain_kurz.html" target="_blank">DWD MOSMIX Kompakt (10d) <span class="tag">Lokal</span></a>
        <a class="btn" href="trend16_gmain.html" target="_blank">16-Tage-Trend (GFS / IFS / AIFS) <span class="tag">Langfrist</span></a>
        <a class="btn radar" href="$uBgl" target="_blank">Kachelmannwetter Radar &ndash; BGL <span class="tag">Live &nearr;</span></a>
      </div>
    </div>
  </div>
</div>
</body>
</html>
"@
[IO.File]::WriteAllText('site\index.html', $html, [Text.UTF8Encoding]::new($false))
