New-Item -ItemType Directory -Path 'site' -Force | Out-Null
$tz = [TimeZoneInfo]::FindSystemTimeZoneById('Europe/Berlin')
$now = [TimeZoneInfo]::ConvertTimeFromUtc([datetime]::UtcNow, $tz).ToString('dd.MM.yyyy HH:mm')
$p = 'https://'
$uLdk = $p + 'kachelmannwetter' + '.com/de/regenradar/lahn-dill-kreis'
$uBgl = $p + 'kachelmannwetter' + '.com/de/regenradar/berchtesgadener-land'
$uNetD = $p + 'weathermap.netatmo' + '.com/?zoom=14.9&type=temp&param=Filter&stationid=70%3Aee%3A50%3A65%3A7c%3A40&maplayer=Map&lang=de'
$uNetG = $p + 'weathermap.netatmo' + '.com/?zoom=14&type=temp&param=Filter&stationid=70%3Aee%3A50%3A20%3A84%3Af8&maplayer=Map&lang=de'
$uNetHome = $p + 'home.netatmo' + '.com/control/dashboard'

function Get-PreviewBox($htmlFile, $hasPv) {
  if (!(Test-Path $htmlFile)) { return "" }
  $raw = [IO.File]::ReadAllText($htmlFile, [Text.UTF8Encoding]::new($false))
  $line1 = ""
  $mRow = [regex]::Match($raw, '<h3>Stundenverlauf \(72h\)</h3>.*?<tbody><tr[^>]*><td>[^<]+</td><td>([^<]+)</td><td><b>([^<]+)</b></td><td>[^<]+</td><td>([^<]+)</td>')
  if ($mRow.Success) {
    $wTxt = $mRow.Groups[1].Value
    $tTxt = $mRow.Groups[2].Value
    $wdTxt = $mRow.Groups[3].Value
    $pvStr = ""
    if ($hasPv) {
      $mPv = [regex]::Match($raw, 'Heute ca\. <b>([^<]+)</b>')
      if ($mPv.Success) { $pvStr = " &bull; Heute ca. <b>$($mPv.Groups[1].Value) PV</b>" }
    }
    $line1 = "<b>$tTxt</b> &bull; $wTxt &bull; Wind $wdTxt$pvStr"
  }
  $alerts = @()
  $mDays = [regex]::Matches($raw, '<h3>10-Tage-&Uuml;bersicht</h3>.*?<tbody>(.*?)</tbody>')
  if ($mDays.Success) {
    $rows = [regex]::Matches($mDays.Groups[1].Value, '<tr><td>([^<]+)</td><td>([^<]+)</td><td>([^<]+)</td><td>([^<]+)</td><td>([^<]+)</td><td>([^<]+)</td><td>([^<]+)</td>')
    $idx = 0
    foreach ($r in $rows) {
      if ($idx -ge 3) { break }
      $lbl = if ($idx -eq 0) { "Heute" } elseif ($idx -eq 1) { "Morgen" } else { "&Uuml;bermorgen" }
      $wDay = $r.Groups[2].Value
      $tMin = [double]($r.Groups[3].Value -replace '[^\d\.,-]','' -replace ',','.')
      $fxMax = [double]($r.Groups[5].Value -replace '[^\d\.,]','' -replace ',','.')
      $rrSum = [double]($r.Groups[6].Value -replace '[^\d\.,]','' -replace ',','.')
      $snSum = [double]($r.Groups[7].Value -replace '[^\d\.,]','' -replace ',','.')
      if ($wDay -match 'Glatteis') { $alerts += @{P=1; T="&#9888; $lbl Gefahr durch gefrierenden Regen / Glatteis!"} }
      if ($snSum -ge 5.0) { $alerts += @{P=2; T="&#9888; $lbl Gefahr durch starken Schneefall ($($r.Groups[7].Value) mm)!"} }
      elseif ($snSum -ge 1.5) { $alerts += @{P=4; T="&#10052; $lbl Schneefall ($($r.Groups[7].Value) mm)"} }
      if ($fxMax -ge 65) { $alerts += @{P=2; T="&#9888; $lbl Sturmgefahr (B&ouml;en bis $($r.Groups[5].Value) km/h)!"} }
      elseif ($fxMax -ge 50) { $alerts += @{P=4; T="&#128168; $lbl st&uuml;rmische B&ouml;en bis $($r.Groups[5].Value) km/h"} }
      if ($wDay -match 'Gewitter') { $alerts += @{P=3; T="&#9889; $lbl Gewittergefahr!"} }
      if ($rrSum -ge 20.0) { $alerts += @{P=3; T="&#127783; $lbl Dauerregen ($($r.Groups[6].Value) mm)"} }
      if ($tMin -le -5.0) { $alerts += @{P=4; T="&#10052; $lbl m&auml;&szlig;iger Frost bis $($r.Groups[3].Value) &deg;C"} }
      elseif ($tMin -le 0.0) { $alerts += @{P=5; T="&#10052; $lbl leichter Frost bis $($r.Groups[3].Value) &deg;C"} }
      $idx++
    }
  }
  $line2 = if ($alerts.Count -gt 0) {
    $top = $alerts | Sort-Object { $_.P } | Select-Object -First 1
    $st = if ($top.P -le 3) { "background:#fef2f2;border-color:#fca5a5;color:#991b1b" } else { "background:#fffbeb;border-color:#fcd34d;color:#92400e" }
    "<div style='margin-top:5px;padding:4px 8px;border-radius:5px;border:1px solid;$st;font-weight:700;font-size:12.5px'>$($top.T)</div>"
  } else {
    "<div style='margin-top:5px;padding:4px 8px;border-radius:5px;background:#f0fdf4;border:1px solid #bbf7d0;color:#166534;font-size:12px'>N&auml;chste 72h: Keine besonderen Wettergefahren</div>"
  }
  if (!$line1 -and !$line2) { return "" }
  return "<div style='background:#f8fafc;border:1px solid #e2e8f0;border-radius:7px;padding:8px 10px;margin-bottom:10px;font-size:13px'>$line1$line2</div>"
}

$boxD = Get-PreviewBox 'site/mosmix_s_driedorf.html' $true
$boxG = Get-PreviewBox 'site/mosmix_s_gmain.html' $false

$html = @"
<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Wetter-Cockpit</title>
<style>
  body { font-family: Segoe UI, Arial, sans-serif; background: #f1f5f9; color: #0f172a; margin: 16px; }
  .wrap { max-width: 960px; margin: 0 auto; }
  h1 { font-size: 22px; color: #1e3a8a; margin: 0 0 4px; }
  .sub { font-size: 13px; color: #475569; margin-bottom: 18px; }
  .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); gap: 16px; }
  .card { background: #fff; border: 1px solid #cbd5e1; border-radius: 10px; padding: 16px; }
  .card h2 { margin: 0 0 12px; font-size: 17px; color: #1e40af; border-bottom: 2px solid #e2e8f0; padding-bottom: 6px; }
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
  <h1>Wetter-Cockpit</h1>
  <div class="sub">Aktualisiert: <b>$now Uhr</b></div>
  <div class="grid">
    <div class="card">
      <h2>Driedorf</h2>
      $boxD
      <div class="btns">
        <a class="btn" href="mosmix_driedorf.html" target="_blank">DWD MOSMIX Detail (48h + 10d) <span class="tag">Lokal</span></a>
        <a class="btn" href="mosmix_s_driedorf.html" target="_blank">DWD MOSMIX_S (St&uuml;ndlich) <span class="tag">1h-Update</span></a>
        <a class="btn txt" href="text_driedorf.html" target="_blank">48h-Textbericht (ohne Grafiken) <span class="tag">Mobil</span></a>
        <a class="btn" href="mosmix_driedorf_kurz.html" target="_blank">DWD MOSMIX Kompakt (10d) <span class="tag">Lokal</span></a>
        <a class="btn" href="trend16_driedorf.html" target="_blank">16-Tage-Trend (GFS / IFS / AIFS) <span class="tag">Langfrist</span></a>
        <a class="btn radar" href="$uLdk" target="_blank">Regenradar Lahn-Dill <span class="tag">Live</span></a>
        <a class="btn radar" href="$uNetD" target="_blank">Netatmo Weathermap <span class="tag">Live</span></a>
        <a class="btn radar" href="$uNetHome" target="_blank">Netatmo Dashboard <span class="tag">Login</span></a>
        <a class="btn rev" href="rueckblick_04_driedorf.html" target="_blank">R&uuml;ckblick 04-Uhr-Lauf <span class="tag">Vergleich</span></a>
        <a class="btn rev" href="rueckblick_10_driedorf.html" target="_blank">R&uuml;ckblick 10-Uhr-Lauf <span class="tag">Vergleich</span></a>
        <a class="btn radar" href="netatmo_historie.html" target="_blank">Netatmo Historie (14 Tage) <span class="tag">Archiv</span></a>
      </div>
    </div>
    <div class="card">
      <h2>Bayerisch Gmain</h2>
      $boxG
      <div class="btns">
        <a class="btn" href="mosmix_gmain.html" target="_blank">DWD MOSMIX Detail (48h + 10d) <span class="tag">Lokal</span></a>
        <a class="btn" href="mosmix_s_gmain.html" target="_blank">DWD MOSMIX_S (St&uuml;ndlich) <span class="tag">1h-Update</span></a>
        <a class="btn txt" href="text_gmain.html" target="_blank">48h-Textbericht (ohne Grafiken) <span class="tag">Mobil</span></a>
        <a class="btn" href="mosmix_gmain_kurz.html" target="_blank">DWD MOSMIX Kompakt (10d) <span class="tag">Lokal</span></a>
        <a class="btn" href="trend16_gmain.html" target="_blank">16-Tage-Trend (GFS / IFS / AIFS) <span class="tag">Langfrist</span></a>
        <a class="btn radar" href="$uBgl" target="_blank">Regenradar BGL <span class="tag">Live</span></a>
        <a class="btn radar" href="$uNetG" target="_blank">Netatmo Weathermap <span class="tag">Live</span></a>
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
