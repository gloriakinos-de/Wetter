$id='L409'; $name='Driedorf'; $out='site/mosmix_driedorf.html'; $tmp="$env:TEMP\m_L409.kmz"
$pvKwp=13.75; $pvBatt=18.0
try {
 $ErrorActionPreference='Stop'
 Add-Type -AssemblyName System.IO.Compression,System.IO.Compression.FileSystem
 [Net.ServicePointManager]::SecurityProtocol='Tls12'
 $inv=[Globalization.CultureInfo]::InvariantCulture
 $de=[Globalization.CultureInfo]::GetCultureInfo('de-DE')
 $dirs='N','NNO','NO','ONO','O','OSO','SO','SSO','S','SSW','SW','WSW','W','WNW','NW','NNW'
 $ps='TTT','T5cm','Td','DD','FF','FX1','FX3','FXh','PPPP','Rad1h','SunD1','SunD','RR1c','RR3c','RR6c','RR12c','RRS1c','RRS3c','wwP','wwP3','wwPh','wwS','wwS3','wwSh','wwT','wwT3','wwTh','wwZ','wwZ3','wwZh','wwM','wwM6','wwMh','VV','N','Nl','Nm','Nh','E_TTT','ww'
 & curl -s -S -L -o $tmp ('https://'+'opendata.dwd.de'+"/weather/local_forecasts/mos/MOSMIX_L/single_stations/$id/kml/MOSMIX_L_LATEST_$id.kmz")
 $z=[IO.Compression.ZipFile]::OpenRead($tmp)
 $e=$z.Entries|? Name -like '*.kml'|select -First 1
 $r=[IO.StreamReader]::new($e.Open(),[Text.Encoding]::UTF8)
 [xml]$x=$r.ReadToEnd(); $r.Close(); $z.Dispose()
 $itNode=$x.SelectSingleNode("//*[local-name()='IssueTime']")
 $lauf=if($itNode){([datetimeoffset]::Parse($itNode.InnerText.Trim())).ToLocalTime().ToString('dd.MM.yyyy HH:mm')}else{'unbekannt'}
 $ts=$x.SelectNodes("//*[local-name()='TimeStep']")|%{$_.InnerText.Trim()}
 $d=@{}
 foreach($p in $ps){$n=$x.SelectSingleNode("//*[local-name()='Forecast' and @*[local-name()='elementName']='$p']/*[local-name()='value']");$d[$p]=if($n){@($n.InnerText.Trim() -split '\s+')}else{@()}}
 function V($raw,$t){if([string]::IsNullOrWhiteSpace($raw) -or $raw -eq '-'){return $null};$v=[double]::Parse($raw,$inv);switch($t){'C'{[math]::Round($v-273.15,1)}'W'{[math]::Round($v*3.6,1)}'P'{[math]::Round($v/100,1)}'K'{[math]::Round($v/1000,1)}'M'{[math]::Round($v/60,0)}'H'{[math]::Round($v/3600,1)}'I'{[math]::Round($v,0)}default{[math]::Round($v,1)}}}
 function F($v){if($null -eq $v){''}else{$v.ToString($de)}}
 function At($k,$i,$t){$a=$d[$k];if(!$a -or $i -ge $a.Count){$null}else{V $a[$i] $t}}
 function Fb($ks,$i,$t){for($j=0;$j -lt $ks.Count;$j++){$v=At $ks[$j] $i $t;if($null -ne $v){return @{V=$v;F=($j -gt 0)}}};@{V=$null;F=$false}}
 function IsNight($tObj){if($null -eq $tObj){return $false};$latDeg=50.63;$lon=8.17;if($id -ne 'L409'){$latDeg=47.72;$lon=12.90};$lat=$latDeg*[math]::PI/180;$utc=$tObj.ToUniversalTime();$doy=$utc.DayOfYear;$hUtc=$utc.Hour+$utc.Minute/60.0;$decl=23.44*[math]::Sin((2*[math]::PI/365)*($doy-81))*[math]::PI/180;$ha=(($hUtc+$lon/15.0)-12.0)*15.0*[math]::PI/180;$sinEl=[math]::Sin($lat)*[math]::Sin($decl)+[math]::Cos($lat)*[math]::Cos($decl)*[math]::Cos($ha);return ($sinEl -le 0)}
 function WwDwd($c){if($null -eq $c){return @{P=0;T=''}};$w=[int]$c;$nt=IsNight $dt;$c0=if($nt){'Klar'}else{'Wolkenlos'};$c1=if($nt){'Gering bew&ouml;lkt'}else{'Heiter'};$m=@{0=$c0;1=$c1;2='Wolkig';3='Bedeckt';10='Feuchter Dunst';11='Bodennebel (schwaden)';12='Bodennebel (fl&auml;chig)';17='Trockenes Gewitter';18='Sturmb&ouml;en';20='Spr&uuml;hregen (abklingend)';21='Regen (abklingend)';22='Schnee (abklingend)';23='Schneeregen (abklingend)';24='Glatteis (abklingend)';25='Regenschauer (abklingend)';26='Schneeschauer (abklingend)';27='Graupel (abklingend)';28='Nebel (aufl&ouml;send)';29='Gewitter (abklingend)';40='Nebel (in Ferne)';41='Nebelschwaden';42='Nebel (d&uuml;nner werdend)';43='Nebel (Himmel unsichtbar)';44='Nebel (gleichbleibend)';45='Dichter Nebel';46='Nebel (verdichtend)';47='Dichter Nebel (verdichtend)';48='Reifnebel';49='Dichter Reifnebel';51='Leichter Spr&uuml;hregen';53='M&auml;&szlig;iger Spr&uuml;hregen';55='Starker Spr&uuml;hregen';56='Leichtes Glatteis (Spr&uuml;hregen)';57='Starkes Glatteis (Spr&uuml;hregen)';61='Leichter Regen';63='M&auml;&szlig;iger Regen';65='Starkregen';66='Leichtes Glatteis (Regen)';67='Starkes Glatteis (Regen)';68='Leichter Schneeregen';69='Starker Schneeregen';70='Sehr leichter Schnee';71='Leichter Schnee';72='M&auml;&szlig;iger Schnee';73='M&auml;&szlig;iger Schnee';74='Starker Schnee';75='Starker Schnee';76='Eisnadeln';77='Schneegriesel';78='Schneekristalle';79='Eisk&ouml;rner';80='Leichter Regenschauer';81='M&auml;&szlig;iger Regenschauer';82='Starkregenschauer';83='Leichter Schneeregensch.';84='Starker Schneeregensch.';85='Leichter Schneeschauer';86='Starker Schneeschauer';87='Leichter Graupelschauer';88='Starker Graupelschauer';89='Leichter Hagelschauer';90='Starker Hagelschauer';95='Gewitter (Regen/Schnee)';96='Gewitter mit Hagel';97='Starkes Gewitter';99='Schweres Gewitter/Hagel'};$txt=if($m.ContainsKey($w)){$m[$w]}else{"ww $w"};@{P=$w;T=$txt}}
 $days=[ordered]@{}
 for($i=0;$i -lt $ts.Count;$i++){
  $dt=([datetimeoffset]::Parse($ts[$i])).ToLocalTime();$d0=$dt.AddMinutes(-1).Date;$k=$d0.ToString('yyyy-MM-dd')
   $sdMap = @{}
 try {
  $omHost = 'api.' + 'open-meteo' + '.com'
  $sdLat = if($id -eq 'L409'){'50.63'}else{'47.72'}
  $sdLon = if($id -eq 'L409'){'8.17'}else{'12.90'}
  $sdUrl = "https://$omHost/v1/forecast?latitude=$sdLat&longitude=$sdLon&models=ecmwf_ifs025,gfs_seamless&hourly=snow_depth&forecast_days=11&timezone=Europe%2FBerlin"
  $sdJson = (curl -4 -sS --max-time 15 $sdUrl | ConvertFrom-Json)
  $hT = @($sdJson.hourly.time); $hIfs = @($sdJson.hourly.snow_depth_ecmwf_ifs025); $hGfs = @($sdJson.hourly.snow_depth_gfs_seamless)
  for($hi=0; $hi -lt $hT.Count; $hi++){
   $vs = @()
   if($hi -lt $hIfs.Count -and $null -ne $hIfs[$hi]){ $vs += ([double]$hIfs[$hi] * 100.0) }
   if($hi -lt $hGfs.Count -and $null -ne $hGfs[$hi]){ $vs += ([double]$hGfs[$hi] * 100.0) }
   if($vs.Count -gt 0){ $sdMap[([string]$hT[$hi]).Substring(0,13)] = [math]::Round((($vs | Measure-Object -Average).Average), 1) }
  }
 } catch {}
   if(!$days.Contains($k)){$days[$k]=@{L=$d0.ToString('ddd dd.MM.',$de);R=0.0;S=0.0;So=0.0;Pv=0.0;Min=$null;Max=$null;Boe=$null;Wp=$null;Seen=@();WwT='';H=$false;Sd=$null}}
  $st=$days[$k];$t=At 'TTT' $i 'C';if($null -ne $t){if($null -eq $st.Min -or $t -lt $st.Min){$st.Min=$t};if($null -eq $st.Max -or $t -gt $st.Max){$st.Max=$t}}
  $b=(Fb @('FX1','FX3','FXh') $i 'W').V;if($null -ne $b -and ($null -eq $st.Boe -or $b -gt $st.Boe)){$st.Boe=$b}
  $wp=(Fb @('wwP','wwP3','wwPh') $i 'I').V;if($null -ne $wp -and ($null -eq $st.Wp -or $wp -gt $st.Wp)){$st.Wp=$wp}
  $w=WwDwd(At 'ww' $i 'I');if($w.T -ne '' -and !$st.Seen.Contains($w.T)){$st.Seen+=$w.T;$st.WwT=if($st.WwT){"$($st.WwT) &rarr; $($w.T)"}else{$w.T}}
  $r1=At 'RR1c' $i '';$r3=At 'RR3c' $i '';if($null -ne $r1){$st.H=$true;$st.R+=$r1}elseif($null -ne $r3){$st.R+=$r3}
  $s1=At 'RRS1c' $i '';$s3=At 'RRS3c' $i '';if($null -ne $s1){$st.S+=$s1}elseif($null -ne $s3){$st.S+=$s3}
  $so1=At 'SunD1' $i 'H';if($null -ne $so1){$st.So+=$so1};$soD=At 'SunD' $i 'H'
  if($null -ne $soD -and $dt.Hour -ge 5 -and $dt.Hour -le 8){$pk=$dt.Date.AddDays(-1).ToString('yyyy-MM-dd');if($days.Contains($pk) -and !$days[$pk].H){$days[$pk].So=$soD}}
 }
 $pvH = New-Object double[] $ts.Count
 if($pvKwp -gt 0){
  $latRad = 50.63 * [math]::PI / 180; $tiltRad = 35.0 * [math]::PI / 180
  $schneeDeck = 0.0
  for($i=0;$i -lt $ts.Count;$i++){
   $dt=([datetimeoffset]::Parse($ts[$i])).ToLocalTime(); $d0=$dt.AddMinutes(-1).Date; $k=$d0.ToString('yyyy-MM-dd')
   $sn=(Fb @('RRS1c','RRS3c') $i '').V; $t2=At 'TTT' $i 'C'
   if($sn -gt 0){$schneeDeck+=$sn}elseif($t2 -gt 1.5){$schneeDeck=[math]::Max(0,($schneeDeck - ($t2*0.35)))}
   $radKj=At 'Rad1h' $i ''
   if($null -ne $radKj -and $radKj -gt 0){
    $ghiW = $radKj / 3.6
    $doy = $dt.DayOfYear; $hMid = ($dt.Hour - 0.5)
    if($hMid -lt 0){$hMid+=24}
    $decl = 23.44 * [math]::Sin((2*[math]::PI/365)*($doy - 81)) * [math]::PI / 180
    $ha = ($hMid - 12.0) * 15.0 * [math]::PI / 180
    $sinEl = [math]::Sin($latRad)*[math]::Sin($decl) + [math]::Cos($latRad)*[math]::Cos($decl)*[math]::Cos($ha)
    $el = [math]::Asin([math]::Max(0.05,$sinEl))
    $cosInc = [math]::Sin($el)*[math]::Cos($tiltRad) + [math]::Cos($el)*[math]::Sin($tiltRad)*[math]::Cos($ha)
    $ratio = [math]::Min(3.15,[math]::Max(0.85,($cosInc / [math]::Max(0.12,[math]::Sin($el)))))
    $wo = At 'N' $i 'I'; $rr = (Fb @('RR1c','RR3c') $i '').V
    $wmPv = (Fb @('wwM','wwM6','wwMh') $i 'I').V; $wwPv = At 'ww' $i 'I'
    $isFogPv = (($null -ne $wmPv -and $wmPv -ge 30) -or ($null -ne $wwPv -and $wwPv -ge 40 -and $wwPv -le 49))
    $diffAnteil = if($null -ne $wo){[math]::Min(0.82,[math]::Max(0.10,[math]::Pow(($wo/100.0),1.60)))}else{0.45}
    $diffFak = if($rr -gt 0.1){1.25}elseif($isFogPv){1.85}else{1.55}
    $gtiW = $ghiW * ((1 - $diffAnteil)*$ratio + $diffAnteil*$diffFak)
    $tMod = if($null -ne $t2){$t2 + ($gtiW/800.0)*25.0}else{15.0}
    $tempFak = [math]::Min(1.10, (1.0 - 0.0038 * ($tMod - 25.0)))
    $snowFak = if($schneeDeck -ge 3.0){0.15}elseif($schneeDeck -gt 0.5){0.55}else{1.0}
    $kw = [math]::Round([math]::Min($pvKwp, ($pvKwp * ($gtiW/1000.0) * 0.82 * $tempFak * $snowFak)), 2)
    $pvH[$i] = $kw
    if($days.Contains($k)){$days[$k].Pv += $kw}
   }
  }
 }




   $warnHtml=''
 try {
  $wTmp="$env:TEMP\dwd_warn.json"
  & curl -s -S -L --max-time 15 -o $wTmp ('https://'+'www.dwd.de'+'/DWD/warnungen/warnapp/json/warnings.json')
  if(Test-Path $wTmp){
   $wRaw=[IO.File]::ReadAllText($wTmp,[Text.Encoding]::UTF8)
   Remove-Item $wTmp -Force -ErrorAction SilentlyContinue
   $wJson=$wRaw -replace '^\s*warnWetter\.loadWarnings\(','' -replace '\);\s*$',''
   $wObj=$wJson | ConvertFrom-Json
   $cellId=if($id -eq 'L409'){'106532000'}else{'109172000'}
   $nowMs=[datetimeoffset]::UtcNow.ToUnixTimeMilliseconds()
   $hits=@()
   foreach($grp in @($wObj.warnings,$wObj.vorabInformation)){
    if($grp -and $grp.PSObject.Properties[$cellId]){
     foreach($wItem in @($grp.PSObject.Properties[$cellId].Value)){
      if(!$wItem.end -or [long]$wItem.end -gt $nowMs){$hits+=$wItem}
     }
    }
   }
   if($hits.Count -gt 0){
    $hits=$hits | Sort-Object {[long]$_.start}
    $sbW=[Text.StringBuilder]::new()
    foreach($wItem in $hits){
     $bg=switch([int]$wItem.level){1{'#fef9c3;border-color:#eab308;color:#713f12'}2{'#ffedd5;border-color:#f97316;color:#7c2d12'}3{'#fee2e2;border-color:#dc2626;color:#7f1d1d'}4{'#f3e8ff;border-color:#9333ea;color:#581c87'}default{'#fef9c3;border-color:#eab308;color:#713f12'}}
     $von=if($wItem.start){([datetimeoffset]::FromUnixTimeMilliseconds([long]$wItem.start)).ToLocalTime().ToString('ddd dd.MM. HH:mm',$de)}else{''}
     $bis=if($wItem.end){([datetimeoffset]::FromUnixTimeMilliseconds([long]$wItem.end)).ToLocalTime().ToString('ddd dd.MM. HH:mm',$de)}else{'auf Weiteres'}
     $hTag=''
     if($wItem.description -match '((?:oberhalb|unterhalb)\s+\d+\s*m)'){
      $hTxt=$matches[1]
      $hTag=" <span style='background:rgba(255,255,255,0.65);padding:1px 6px;border-radius:3px;font-size:11.5px'>$hTxt</span>"
     }
     $desc=($wItem.description -replace "`r?`n",'<br>')
     $inst=if($wItem.instruction){"<div style='margin-top:6px;font-style:italic'>$($wItem.instruction -replace "`r?`n",'<br>')</div>"}else{''}
     [void]$sbW.Append("<div style='background:$bg;border-left:5px solid;padding:8px 12px;margin:8px 0;max-width:1100px;border-radius:4px;font-size:13px'>"+
      "<div><b style='font-size:15px'>&#9888; $($wItem.headline)</b> ($name)$hTag &nbsp;&bull;&nbsp; <b>G&uuml;ltig: $von &ndash; $bis Uhr</b></div>"+
      "<details style='margin-top:4px;cursor:pointer'><summary style='font-weight:600'>Offiziellen Warntext &amp; Hinweise anzeigen</summary>"+
      "<div style='margin-top:6px;line-height:1.45;cursor:text'>$desc$inst</div></details></div>")
    }
    $warnHtml=$sbW.ToString()
   } else {
    $warnHtml="<div style='background:#f0fdf4;border-left:5px solid #22c55e;color:#166534;padding:6px 12px;margin:8px 0;max-width:1100px;border-radius:4px;font-size:13px;font-weight:600'>&#10003; Keine amtlichen DWD-Wetterwarnungen f&uuml;r $name</div>"
   }
  }
 } catch {}



 $berichtHtml=''
 try {
  $ks=@($days.Keys)
  if($ks.Count -ge 2){
   function DayText($dk,$label,$isToday){
    $st=$days[$dk]; $wMorning=''; $wAfternoon=''; $wdCnt=@{}; $maxBoe=0; $maxRrH=0.0; $rTypes=@()
    $nMorn=@(); $nAft=@(); $nebPhases=@(); $rrPhases=@(); $jetztH=(Get-Date).Hour
    for($i=0;$i -lt $ts.Count;$i++){
     $dt=([datetimeoffset]::Parse($ts[$i])).ToLocalTime()
     if($dt.AddMinutes(-1).ToString('yyyy-MM-dd') -eq $dk){
      $h=$dt.Hour; $ww=(WwDwd(At 'ww' $i 'I')).T; $nVal=At 'N' $i 'I'
      if($null -ne $nVal){if($h -ge 6 -and $h -le 12){$nMorn+=$nVal};if($h -ge 13 -and $h -le 19){$nAft+=$nVal}}
      $ph=if($h -lt 6){'fr&uuml;h'}elseif($h -lt 12){'vormittags'}elseif($h -lt 18){'nachmittags'}else{'abends/nachts'}
      $wmVal=(Fb @('wwM','wwM6','wwMh') $i 'I').V
      $fut=(!$isToday -or $dt -ge (Get-Date)); if($fut -and ($ww -match 'Nebel' -or ($null -ne $wmVal -and $wmVal -ge 40)) -and !$nebPhases.Contains($ph)){$nebPhases+=$ph}
      $rr1=(Fb @('RR1c','RR3c') $i '').V; $sn1=(Fb @('RRS1c','RRS3c') $i '').V
      if($null -ne $rr1 -and $rr1 -gt $maxRrH){$maxRrH=$rr1}
      if($fut -and (($null -ne $rr1 -and $rr1 -gt 0.05) -or ($null -ne $sn1 -and $sn1 -gt 0.05)) -and !$rrPhases.Contains($ph)){$rrPhases+=$ph}
      if($ww){
       if($h -ge 6 -and $h -le 12 -and !$wMorning){$wMorning=$ww.ToLower()}
       if($h -ge 13 -and $h -le 18 -and !$wAfternoon){$wAfternoon=$ww.ToLower()}
       if($ww -match 'Spr&uuml;hregen|Regen|Starkregen|Regenschauer|Starkschauer|Schneeregen|Glatteis|Gewitter' -and !$rTypes.Contains($ww)){$rTypes+=$ww}
      }
      $ddA=if($d['DD'] -and $i -lt $d['DD'].Count){$d['DD'][$i]}else{''}
      if(![string]::IsNullOrWhiteSpace($ddA) -and $ddA -ne '-'){
       $wd=$dirs[[int][math]::Floor((([double]::Parse($ddA,$inv)+11.25)%360)/22.5)]; $wdCnt[$wd]=[int]$wdCnt[$wd]+1
      }
      $b=(Fb @('FX1','FX3','FXh') $i 'W').V; if($null -ne $b -and $b -gt $maxBoe){$maxBoe=$b}
     }
    }
    $avgM=if($nMorn.Count -gt 0){($nMorn | Measure-Object -Average).Average}else{$null}
    $avgA=if($nAft.Count -gt 0){($nAft | Measure-Object -Average).Average}else{$null}
    $wTrend=''
    if($null -ne $avgM -and $null -ne $avgA){
     if(($avgA - $avgM) -ge 25){$wTrend='zunehmende Bew&ouml;lkung'}elseif(($avgM - $avgA) -ge 25){$wTrend='zunehmende Auflockerung'}
    }
    $topWd=if($wdCnt.Count -gt 0){($wdCnt.GetEnumerator() | Sort-Object Value -Descending | Select-Object -First 1).Key}else{''}
    $ausWd=if($topWd){" aus $topWd"}else{""}; $wAll=($st.WwT -replace '&rarr;','später').ToLower()
    $useSplit=(!$isToday -or $jetztH -lt 13)
    $verlauf=if($useSplit -and $wMorning -and $wAfternoon -and $wTrend -and $wMorning -notmatch 'nebel' -and $wAfternoon -notmatch 'nebel'){"vormittags $wMorning, nachmittags $wTrend ($wAfternoon)"}elseif($useSplit -and $wMorning -and $wAfternoon -and $wMorning -ne $wAfternoon){"vormittags $wMorning, nachmittags $wAfternoon"}elseif($useSplit -and $wMorning -and $wAfternoon){"ganzt&auml;gig $wMorning"}elseif($useSplit -and $wMorning){"überwiegend $wMorning"}elseif($wTrend){"im weiteren Verlauf $wTrend ($wAll)"}else{"im weiteren Verlauf $wAll"}
    if($nebPhases.Count -gt 0 -and $verlauf -notmatch 'nebel'){$verlauf+=", $($nebPhases -join ' und ') neblig"}
    $wannRr=if($rrPhases.Count -gt 0 -and $rrPhases.Count -lt 4){"vor allem $($rrPhases -join ' und ') "}elseif($rrPhases.Count -eq 4){"ganzt&auml;gig "}else{"zeitweise "}
    $rSum=[math]::Round($st.R,1); $sSum=[math]::Round($st.S,1); $rJoined=($rTypes -join '/')
    $nStr=if($rJoined -match 'Glatteis'){"Vorsicht: Es fällt $wannRr gefrierender Regen mit Glatteisgefahr ($(F $rSum) mm, Risiko $($st.Wp)%)."}
          elseif($st.R -gt 0 -and $st.S -gt 0){"Es fällt $wannRr teils Schneeregen, teils Schnee ($(F $rSum) mm Regen, $(F $sSum) mm Schnee)."}
          elseif($st.S -gt 0){"Es fällt $wannRr etwas Schnee ($(F $sSum) mm)."}
          elseif($st.R -gt 0){
           if($rJoined -match 'Starkregen|Starkschauer' -or $maxRrH -ge 5.0){"Es fällt $wannRr kräftiger Regen bzw. Starkregen ($(F $rSum) mm, Risiko $($st.Wp)%)."}
           elseif($rJoined -match 'Gewitter'){"Es ziehen $wannRr einzelne Gewitter mit kräftigen Schauern durch ($(F $rSum) mm, Risiko $($st.Wp)%)."}
           elseif($rJoined -match 'Regenschauer'){"Es ziehen $wannRr einzelne Regenschauer durch ($(F $rSum) mm, Risiko $($st.Wp)%)."}
           elseif($rJoined -match 'Spr&uuml;hregen' -and $rSum -lt 1.5){"Es fällt $wannRr leichter Sprühregen ($(F $rSum) mm, Risiko $($st.Wp)%)."}
           elseif($rSum -lt 0.6){"Vereinzelt fällt $wannRr etwas leichter Regen bzw. Nieselregen ($(F $rSum) mm, Risiko $($st.Wp)%)."}
           elseif($rSum -ge 8.0){"Es fällt $wannRr länger anhaltender, ergiebiger Regen ($(F $rSum) mm, Risiko $($st.Wp)%)."}
           else{"Es fällt $wannRr leichter bis mäßiger Regen ($(F $rSum) mm, Risiko $($st.Wp)%)."}
          }elseif($st.Wp -ge 20 -and ($d['Nl'] | Where-Object { $_ -ne '-' -and [double]$_ -ge 80 })){"Es bleibt weitgehend trocken, aus dichten tiefen Wolken ist aber lokal leichter Spr&uuml;h-/Nieselregen m&ouml;glich (Risiko $($st.Wp)%)."}else{"Es bleibt weitgehend trocken."}
    $soStr=if($st.So -ge 0.5){" Die Sonne scheint rund $(F ([math]::Round($st.So,1))) Stunden."}else{""}
    $wStr=if($maxBoe -ge 60){"stürmischem Wind$ausWd (Böen bis $(F $maxBoe) km/h)"}elseif($maxBoe -ge 40){"frischem bis starkem Wind$ausWd (Böen bis $(F $maxBoe) km/h)"}else{"schwachem bis mäßigem Wind$ausWd (Böen bis $(F $maxBoe) km/h)"}
    $tStr=if($isToday -and $jetztH -ge 15){"Die Temperaturen gehen bis zur Nacht auf $(F $st.Min) &deg;C zurück."}else{"Höchstwerte um $(F $st.Max) &deg;C, nachts Tiefstwerte um $(F $st.Min) &deg;C."}
    return "<b>$label ($($st.L)):</b> $verlauf. $tStr $nStr Dazu weht es mit $wStr.$soStr"
   }



 $W=1120;$L=46;$R=44;$pw36=$W-$L-$R
 $n36=[math]::Min(49,$ts.Count);$c36=[math]::Max(1,($n36-1));$hw36=[math]::Max(16,[math]::Round($pw36/$c36,1))
 $ya=20;$ha=105;$yb=$ya+$ha+14;$hb=100;$yc=$yb+$hb+14;$hc=95;$yd=$yc+$hc+14;$hd=105;$H36=$yd+$hd+22
 $taMin=99.0;$taMax=-99.0;$paMin=1100.0;$paMax=900.0;$bm36=40.0;$rm36=5.0
 for($i=0;$i -lt $n36;$i++){
  $t2=At 'TTT' $i 'C';$t5=At 'T5cm' $i 'C'
  foreach($tv in @($t2,$t5)){if($null -ne $tv){if($tv -lt $taMin){$taMin=$tv};if($tv -gt $taMax){$taMax=$tv}}}
  $prH=At 'PPPP' $i 'P';if($null -ne $prH){if($prH -lt $paMin){$paMin=$prH};if($prH -gt $paMax){$paMax=$prH}}
  $bo=(Fb @('FX1','FX3','FXh') $i 'W').V;if($null -ne $bo -and $bo -gt $bm36){$bm36=$bo}
  $sdV36=$sdMap[$dt.ToString('yyyy-MM-ddTHH')]; if($null -ne $sdV36 -and $sdV36 -gt $maxSd36){$maxSd36=$sdV36}; $rrH=(Fb @('RR1c','RR3c') $i '').V;if($null -ne $rrH -and $rrH -gt $rm36){$rm36=$rrH}
  $snH=(Fb @('RRS1c','RRS3c') $i '').V;if($null -ne $snH -and $snH -gt $rm36){$rm36=$snH}
 }
 $ta0=[math]::Floor(($taMin-1)/5)*5;$ta1=[math]::Ceiling(($taMax+1)/5)*5;if($ta1 -le $ta0){$ta1=$ta0+5}
 $pa0=if($paMin -lt $paMax){[math]::Floor(($paMin-2)/5)*5}else{995};$pa1=if($paMin -lt $paMax){[math]::Ceiling(($paMax+2)/5)*5}else{1030}
 $bm36=[math]::Ceiling($bm36/20)*20;$rm36=[math]::Ceiling($rm36/5)*5
 $pvMax36=if($pvKwp -gt 0){[math]::Max(4.0,[math]::Ceiling($pvKwp*0.85))}else{10.0}
 $g36=[Text.StringBuilder]::new()
 `n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<svg viewBox='0 0 $W $H36' style='width:100%;max-width:${W}px;height:auto;background:#fff;border:1px solid #cbd5e1;border-top:none;display:block'>")
 foreach($by in @(@($ya,$ha),@($yb,$hb),@($yc,$hc),@($yd,$hd))){
  `n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<rect x='$L' y='$($by[0])' width='$pw36' height='$($by[1])' fill='#fcfdff' stroke='#cbd5e1'/>")
 }
 for($tv=$ta0;$tv -le $ta1;$tv+=5){
  $ty=[math]::Round($ya+$ha-(($tv-$ta0)/($ta1-$ta0)*$ha),1)
  $col=if($tv -eq 0){'#2563eb'}else{'#e2e8f0'};$swT=if($tv -eq 0){'1.2'}else{'1'}
  `n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<line x1='$L' y1='$ty' x2='$($W-$R)' y2='$ty' stroke='$col' stroke-width='$swT'/><text x='$($L-4)' y='$($ty+3)' font-size='9' text-anchor='end' fill='#334155'>$tv&deg;</text>")
 }
 `n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<text x='$($L-4)' y='$($yb+10)' font-size='9' text-anchor='end' fill='#1d4ed8'>${rm36}mm</text><text x='$($L-4)' y='$($yb+$hb)' font-size='9' text-anchor='end' fill='#1d4ed8'>0</text>")
 `n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<text x='$($W-$R+4)' y='$($yb+10)' font-size='9' fill='#15803d'>$pa1</text><text x='$($W-$R+4)' y='$($yb+$hb)' font-size='9' fill='#15803d'>$pa0</text>")
 `n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<text x='$($L-4)' y='$($yc+10)' font-size='9' text-anchor='end' fill='#ea580c'>${bm36}km/h</text><text x='$($L-4)' y='$($yc+$hc)' font-size='9' text-anchor='end' fill='#ea580c'>0</text>")
 `n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<text x='$($L-4)' y='$($yd+10)' font-size='9' text-anchor='end' fill='#475569'>100%</text><text x='$($L-4)' y='$($yd+$hd)' font-size='9' text-anchor='end' fill='#475569'>0%</text>")


   $k0=$ks.GetValue(0); $k1=$ks.GetValue(1); $sHeute=DayText $k0 'Heute / Nacht' $true; $sMorgen=DayText $k1 'Morgen' $false
   $gefahren=@(); $jetzt=[datetimeoffset]::Now; $bis36=$jetzt.AddHours(36)
   $minBoden=99.0; $minLuft=99.0; $maxGlatt=0; $glattVon=''; $glattBis=''; $maxGew=0; $gewZeit=''; $maxNeb=0; $nebZeit=''; $maxBoe36=0; $boeZeit=''; $boeWd36=''; $kaminVon=''; $kaminBis=''; $kaminGrund=''
   for($i=0;$i -lt $ts.Count;$i++){
    $dt=([datetimeoffset]::Parse($ts[$i])).ToLocalTime(); if($dt -lt $jetzt){continue}; if($dt -gt $bis36){break}
    $hh=$dt.ToString('ddd HH:mm',$de); $t2=At 'TTT' $i 'C'; if($null -ne $t2 -and $t2 -lt $minLuft){$minLuft=$t2}
    $t5=At 'T5cm' $i 'C'; if($null -ne $t5 -and $t5 -lt $minBoden){$minBoden=$t5}
    $td2=At 'Td' $i 'C'; $ff2=At 'FF' $i 'W'; $pr2=At 'PPPP' $i 'P'; $ww2=At 'ww' $i 'I'
    $wz=(Fb @('wwZ','wwZ3','wwZh') $i 'I').V; if($null -ne $wz -and $wz -ge 25 -and (($null -ne $t2 -and $t2 -le 2.0) -or ($null -ne $t5 -and $t5 -le 0.5))){if($wz -gt $maxGlatt){$maxGlatt=$wz};if(!$glattVon){$glattVon=$hh};$glattBis=$hh}
    $wt=(Fb @('wwT','wwT3','wwTh') $i 'I').V; if($null -ne $wt -and $wt -ge 20 -and $wt -gt $maxGew){$maxGew=$wt;$gewZeit=$hh}
    $wm=(Fb @('wwM','wwM6','wwMh') $i 'I').V; if($null -ne $wm -and $wm -ge 30 -and $wm -gt $maxNeb){$maxNeb=$wm;$nebZeit=$hh}
    $bo=(Fb @('FX1','FX3','FXh') $i 'W').V
    if($null -ne $bo -and $bo -ge 50 -and $bo -gt $maxBoe36){
     $maxBoe36=$bo;$boeZeit=$hh; $ddB=if($d['DD'] -and $i -lt $d['DD'].Count){$d['DD'][$i]}else{''}
     $boeWd36=if([string]::IsNullOrWhiteSpace($ddB) -or $ddB -eq '-'){''}else{" aus $($dirs[[int][math]::Floor((([double]::Parse($ddB,$inv)+11.25)%360)/22.5)])"}
    }
    if($id -eq 'L409' -and $null -ne $t2 -and $null -ne $ff2){
     $isInv=($null -ne $pr2 -and $pr2 -ge 1030 -and $ff2 -le 11 -and (($null -ne $td2 -and ($t2 - $td2) -le 1.8) -or ($null -ne $wm -and $wm -ge 30) -or ($null -ne $ww2 -and $ww2 -ge 40 -and $ww2 -le 49)))
     $isWarm=($t2 -ge 10.0 -and $ff2 -le 12)
     if($isInv -or $isWarm){if(!$kaminVon){$kaminVon=$hh;$kaminGrund=if($isInv){'Hochdruck-Inversion / Nebel &amp; schwacher Wind'}else{'milde Luft &amp; schwacher Wind'}};$kaminBis=$hh}
    }
   }
   if($maxGlatt -ge 25){$gefahren+="<b style='color:#b91c1c'>Glätte-/Glatteisgefahr (bis $maxGlatt %)</b> zwischen $glattVon und $glattBis Uhr"}
   if($minLuft -le 0){$gefahren+="<b style='color:#1d4ed8'>Luftfrost bis $(F $minLuft) &deg;C</b> (am Erdboden bis $(F $minBoden) &deg;C)"}elseif($minBoden -le 0){$gefahren+="<b style='color:#1d4ed8'>Bodenfrost bis $(F $minBoden) &deg;C</b>"}
   if($maxBoe36 -ge 50){$gefahren+="<b style='color:#c2410c'>Starke bis stürmische Böen bis $(F $maxBoe36) km/h$boeWd36</b> (Spitze um $boeZeit Uhr)"}
   if($maxGew -ge 20){$gefahren+="<b style='color:#b45309'>Gewitterrisiko bis $maxGew %</b> (Schwerpunkt um $gewZeit Uhr)"}
   if($maxNeb -ge 30){$gefahren+="<b style='color:#475569'>Nebelgefahr bis $maxNeb %</b> (Schwerpunkt um $nebZeit Uhr)"}
   $sGef=if($gefahren.Count -gt 0){"<b>Gefahren-Check (nächste 36 Std.):</b> " + ($gefahren -join ' &bull; ') + "."}else{"<b>Gefahren-Check (nächste 36 Std.):</b> Keine besonderen Wettergefahren (kein Frost, Sturm oder Glatteis) in Sicht."}
   $sKamin=if($kaminVon){"<div style='margin-top:4px;color:#7c2d12'><b>Kaminzug-Check:</b> Lockfeuer im Edelstahlschornstein empfohlen ($kaminVon &ndash; $kaminBis Uhr, $kaminGrund).</div>"}else{''}
   $sPv=''
   if($pvKwp -gt 0){
    $pvHeute=[math]::Round($days[$k0].Pv,1); $pvMorgen=[math]::Round($days[$k1].Pv,1); $batPct=[math]::Min(100,[math]::Round(($pvMorgen/$pvBatt)*100,0))
    $sPv="<div style='margin-top:5px;color:#15803d'><b>PV-Prognose:</b> Heute ca. <b>$(F $pvHeute) kWh</b>, morgen ca. <b>$(F $pvMorgen) kWh</b> (~<b>$batPct %</b> Speicherladung).</div>"
   }
   $ausTeile=@()
   for($dIdx=2;$dIdx -le [math]::Min(4,$ks.Count-1);$dIdx++){
    $dx=$days[$ks.GetValue($dIdx)]; $wx=($dx.WwT -replace '&rarr;','/').ToLower()
    $rx=if(($dx.R+$dx.S) -gt 0){", $(F ([math]::Round($dx.R+$dx.S,1))) mm"}else{", trocken"}
    $px=if($pvKwp -gt 0){", PV ~$(F ([math]::Round($dx.Pv,1))) kWh"}else{""}
    $ausTeile+="<b>$($dx.L):</b> $wx ($(F $dx.Min) bis $(F $dx.Max) &deg;C$rx$px)"
   }
   $sAus=if($ausTeile.Count -gt 0){"<b>Weitere Aussichten:</b> " + ($ausTeile -join ' &bull; ') + "."}else{''}
   $berichtHtml="<div style='background:#fff;border:1px solid #cbd5e1;border-left:5px solid #1e4e8c;padding:10px 14px;margin:8px 0 12px;max-width:1100px;border-radius:4px;font-size:13px;line-height:1.6'><div>$sHeute</div><div style='margin-top:4px'>$sMorgen</div><div style='margin-top:5px'>$sGef</div>$sKamin$sPv<div style='margin-top:5px;color:#334155'>$sAus</div></div>"
  }
 } catch {}

 
 $qT='';$q5='';$eHi36='';$eLo36='';$qN48='';$wlk48=[Text.StringBuilder]::new();$qPr='';$qB="$L,$($yc+$hc) ";$qF='';$qP='';$qZ='';$qW='';$qC='';$qM='';$qPv=''
 $pSd36=''; $maxSd36=0.0;$hv36=[Text.StringBuilder]::new();$ar36=[Text.StringBuilder]::new();$lb36=[Text.StringBuilder]::new();$soD36=[ordered]@{}
 for($i=0;$i -lt $n36;$i++){
  $dt=([datetimeoffset]::Parse($ts[$i])).ToLocalTime();$gx=[math]::Round($L+($i/$c36*$pw36),1)
  $dk36=$dt.AddMinutes(-1).ToString('yyyy-MM-dd')
  if(!$soD36.Contains($dk36)){$soD36[$dk36]=@{I0=$i;I1=$i;M=0.0;Pv=0.0}}
  $soD36[$dk36].I1=$i
  if($dt.Hour -eq 0){
   `n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<line x1='$gx' y1='$ya' x2='$gx' y2='$($yd+$hd)' stroke='#64748b' stroke-width='1.1'/><text x='$($gx+3)' y='11' font-size='11' font-weight='700' fill='#0f172a'>$($dt.ToString('ddd dd.MM.',$de))</text><text x='$gx' y='$($H36-6)' font-size='10' font-weight='700' text-anchor='middle' fill='#0f172a'>00</text>")
  }elseif($dt.Hour % 3 -eq 0){
   `n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<line x1='$gx' y1='$ya' x2='$gx' y2='$($yd+$hd)' stroke='#e2e8f0' stroke-dasharray='2,2'/><text x='$gx' y='$($H36-6)' font-size='9.5' text-anchor='middle' fill='#475569'>$($dt.ToString('HH'))</text>")
  }else{
   `n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<line x1='$gx' y1='$ya' x2='$gx' y2='$($yd+$hd)' stroke='#f8fafc'/>")
  }
  $ddA=if($d['DD'] -and $i -lt $d['DD'].Count){$d['DD'][$i]}else{''}
  if(![string]::IsNullOrWhiteSpace($ddA) -and $ddA -ne '-'){
   $rot=[math]::Round(([double]::Parse($ddA,$inv)+180)%360,0)
   [void]$ar36.Append("<g transform='translate($gx,$($yc+23)) rotate($rot)'><polygon points='0,-6.5 4,3.8 0,1.4 -4,3.8' fill='#0f172a' stroke='#fff' stroke-width='0.6'/></g>")
  }
  $n48=At 'N' $i 'I'; if($null -ne $n48){$qN48+="$gx,$([math]::Round(122-($n48/100*68),1)) "}
  $lv48=@((At 'Nh' $i ''),(At 'Nm' $i ''),(At 'Nl' $i ''))
  for($k=0;$k -lt 3;$k++){if($null -ne $lv48[$k]){$ok=[math]::Round($lv48[$k]/100*8);$gr=245-$ok*21;$tc=if($ok -ge 6){"#fff"}else{"#1e293b"};[void]$wlk48.Append("<rect x='$([math]::Round($gx-9,1))' y='$(0+$k*16)' width='18' height='16' fill='rgb($gr,$gr,$gr)' stroke='#cbd5e1' stroke-width='0.4'/><text x='$gx' y='$(0+$k*16+12)' font-size='10' font-weight='600' text-anchor='middle' fill='$tc'>$ok</text>")}}
  if($dt.Hour -eq 0){[void]$wlk48.Append("<line x1='$gx' y1='0' x2='$gx' y2='122' stroke='#64748b'/><text x='$($gx+3)' y='11' font-size='10' font-weight='700' fill='#0f172a'>$($dt.ToString('ddd dd.MM.',$de))</text>")}
  $t2=At 'TTT' $i 'C'; $et36=At 'E_TTT' $i ''; if($null -ne $t2 -and $null -ne $et36){$eHi36+="$gx,$([math]::Round($ya+$ha-(($t2+$et36-$ta0)/($ta1-$ta0)*$ha),1)) ";$eLo36="$gx,$([math]::Round($ya+$ha-(($t2-$et36-$ta0)/($ta1-$ta0)*$ha),1)) "+$eLo36}; if($null -ne $t2){$ty=[math]::Round($ya+$ha-(($t2-$ta0)/($ta1-$ta0)*$ha),1);$qT+="$gx,$ty ";if($dt.Hour % 3 -eq 0){`n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<text x='$gx' y='$([math]::Max($ya+11,$ty-5))' font-size='9.5' font-weight='700' text-anchor='middle' fill='#dc2626'>$(F $t2)</text>")}}
  $t5=At 'T5cm' $i 'C';if($null -ne $t5){$q5+="$gx,$([math]::Round($ya+$ha-(($t5-$ta0)/($ta1-$ta0)*$ha),1)) "}
  $prH=At 'PPPP' $i 'P';if($null -ne $prH){$qPr+="$gx,$([math]::Round($yb+$hb-(($prH-$pa0)/($pa1-$pa0)*$hb),1)) "}
  $sdV36=$sdMap[$dt.ToString('yyyy-MM-ddTHH')]; if($null -ne $sdV36 -and $sdV36 -gt $maxSd36){$maxSd36=$sdV36}; $rrH=(Fb @('RR1c','RR3c') $i '').V;$snH=(Fb @('RRS1c','RRS3c') $i '').V;$bw36=[math]::Max(12,[math]::Round($hw36*0.76,1))
  if($rrH -gt 0){$bhR=[math]::Min($hb,[math]::Round($rrH/$rm36*$hb,1));`n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<rect x='$([math]::Round($gx-$bw36/2,1))' y='$([math]::Round($yb+$hb-$bhR,1))' width='$bw36' height='$bhR' fill='#3b82f6' opacity='0.78'/><text x='$gx' y='$([math]::Max($yb+10,[math]::Round($yb+$hb-$bhR-2,1)))' font-size='9' font-weight='700' text-anchor='middle' fill='#1d4ed8'>$(F $rrH)</text>")}
  if($snH -gt 0){$bhS=[math]::Min($hb,[math]::Round($snH/$rm36*$hb,1));`n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<rect x='$([math]::Round($gx-$bw36/2,1))' y='$([math]::Round($yb+$hb-$bhS,1))' width='$bw36' height='$bhS' fill='#9333ea' opacity='0.82'/><text x='$gx' y='$([math]::Max($yb+10,[math]::Round($yb+$hb-$bhS-2,1)))' font-size='9' font-weight='700' text-anchor='middle' fill='#7e22ce'>$(F $snH)</text>")}
  $wpH=(Fb @('wwP','wwP3','wwPh') $i 'I').V;if($null -ne $wpH){$qP+="$gx,$([math]::Round($yb+$hb-($wpH/100*$hb),1)) "}
  $wzH=(Fb @('wwZ','wwZ3','wwZh') $i 'I').V
  if($null -ne $wzH){
   $zy=[math]::Round($yb+$hb-($wzH/100*$hb),1);$qZ+="$gx,$zy "
   if($wzH -ge 25 -and $dt.Hour % 3 -eq 0){[void]$lb36.Append("<text x='$gx' y='$([math]::Max($yb+12,$zy-4))' font-size='8.5' font-weight='700' text-anchor='middle' fill='#dc2626'>Glatteis $wzH%</text>")}
  }
  $wtH=(Fb @('wwT','wwT3','wwTh') $i 'I').V
  if($null -ne $wtH){
   $wy=[math]::Round($yb+$hb-($wtH/100*$hb),1);$qW+="$gx,$wy "
   if($wtH -ge 20 -and $dt.Hour % 3 -eq 0){[void]$lb36.Append("<text x='$gx' y='$([math]::Max($yb+12,$wy-4))' font-size='8.5' font-weight='700' text-anchor='middle' fill='#d97706'>Gewitter $wtH%</text>")}
  }
  $bo=(Fb @('FX1','FX3','FXh') $i 'W').V;if($null -ne $bo){$qB+="$gx,$([math]::Round($yc+$hc-([math]::Min($bm36,$bo)/$bm36*$hc),1)) "}
  $ff=At 'FF' $i 'W';if($null -ne $ff){$qF+="$gx,$([math]::Round($yc+$hc-([math]::Min($bm36,$ff)/$bm36*$hc),1)) "}
  $soM=At 'SunD1' $i 'M'
  if($null -ne $soM -and $soM -gt 0){
   $soD36[$dk36].M+=$soM;$sh=[math]::Min($hd,[math]::Round($soM*2.5/60*$hd,1));$sy=[math]::Round($yd+$hd-$sh,1)
   `n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<rect x='$([math]::Round($gx-$bw36/2,1))' y='$sy' width='$bw36' height='$sh' fill='#f59e0b' opacity='0.6'/>")
   [void]$lb36.Append("<text x='$gx' y='$([math]::Max($yd+35,$sy-2))' font-size='8.5' font-weight='700' text-anchor='middle' fill='#92400e'>${soM}m</text>")
  }
  if($pvKwp -gt 0){
   $kw=$pvH[$i]; $soD36[$dk36].Pv+=$kw
   $pvy=[math]::Round($yd+$hd-($kw/$pvMax36*$hd),1); $qPv+="$gx,$pvy "
   if($kw -ge 0.5 -and $dt.Hour % 2 -eq 0){[void]$lb36.Append("<text x='$gx' y='$([math]::Max($yd+30,$pvy-5))' font-size='11' font-weight='700' text-anchor='middle' fill='#15803d'>$(F $kw) kW</text>")}
  }
  $woP=At 'N' $i 'I';if($null -ne $woP){$qC+="$gx,$([math]::Round($yd+$hd-($woP/100*$hd),1)) "}
  $wmP=(Fb @('wwM','wwM6','wwMh') $i 'I').V
  if($null -ne $wmP){
   $my=[math]::Round($yd+$hd-($wmP/100*$hd),1);$qM+="$gx,$my "
   if($wmP -ge 30 -and $dt.Hour % 3 -eq 0){[void]$lb36.Append("<text x='$gx' y='$([math]::Max($yd+28,$my-4))' font-size='8.5' font-weight='700' text-anchor='middle' fill='#0284c7'>Nebel $wmP%</text>")}
  }
  $wwTxt=(WwDwd(At 'ww' $i 'I')).T
  $wdH=if([string]::IsNullOrWhiteSpace($ddA) -or $ddA -eq '-'){''}else{$dirs[[int][math]::Floor((([double]::Parse($ddA,$inv)+11.25)%360)/22.5)]}
  $pvTip=if($pvKwp -gt 0){" | PV: $(F $pvH[$i]) kW"}else{""}
  $tip="$($dt.ToString('ddd dd.MM. HH:mm',$de)) | $wwTxt | Temp: $(F $t2)° (Boden: $(F $t5)°) | Druck: $(F $prH) hPa | Wind: $wdH $(F $ff)/$(F $bo) km/h | Regen: $(F $rrH)mm ($(F $wpH)%) | Sonne: $(F $soM)m$pvTip | Nebel: $(F $wmP)%"
  $js="var c=document.getElementById('cl36');c.setAttribute('x1','$gx');c.setAttribute('x2','$gx');c.style.display='inline';showTip('36',$gx,'$tip',$W)"
  [void]$hv36.Append("<rect x='$([math]::Round($gx-$hw36/2,1))' y='$ya' width='$hw36' height='$($yd+$hd-$ya)' fill='transparent' pointer-events='all' onmouseover=`"$js`"/>")
 }
 foreach($dk in $soD36.Keys){
  $sp=$soD36[$dk];$sx0=$L+($sp.I0/$c36*$pw36);$sx1=$L+($sp.I1/$c36*$pw36)
  if(($sp.M -gt 0 -or $sp.Pv -gt 0) -and ($sx1-$sx0) -ge 80){
   $soH=[math]::Round($sp.M/60,1); $pvSum=[math]::Round($sp.Pv,1)
   $dLbl=if($pvKwp -gt 0){"&#9728; $(F $soH)h / &#9889; $(F $pvSum) kWh"}else{"&#9728; $(F $soH)h"}
   [void]$lb36.Append("<text x='$([math]::Round(($sx0+$sx1)/2,1))' y='$($yd+16)' font-size='11.5' font-weight='700' text-anchor='middle' fill='#15803d'>$dLbl</text>")
  }
 }
 $qB+="$($W-$R),$($yc+$hc)"
 $pvPoly=if($pvKwp -gt 0){"<polyline fill='none' stroke='#16a34a' stroke-width='2.3' points='$qPv'/>"}else{""}
 `n if($maxSd36 -gt 0){ $sdMaxS=[math]::Max(5,[math]::Ceiling($maxSd36)); $pSd36=''; for($k=0;$k -lt $c36;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$c36*$pw36),1); $gyS=[math]::Round($yb+$hb-([math]::Min($sdMaxS,$vS)/$sdMaxS*$hb),1); $pSd36+="$gxS,$gyS " } }; if($pSd36){ [void]$lb36.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd36'/><text x='$($W-$R-4)' y='$($yb+11)' font-size='9' font-weight='700' text-anchor='end' fill='#7c3aed'>Decke bis $(F $maxSd36) cm</text>") } }; 
 [void]$g36.Append("<polygon fill='#fdba74' opacity='0.5' points='$qB'/><polyline fill='none' stroke='#ea580c' stroke-width='1.5' points='$($qB.Substring($qB.IndexOf(' ')+1,$qB.LastIndexOf(' ')-$qB.IndexOf(' ')-1))'/>"+
  "<polyline fill='none' stroke='#7c2d12' stroke-width='1.6' points='$qF'/>$($ar36.ToString())"+
  "<polyline fill='none' stroke='#64748b' stroke-width='1.3' stroke-dasharray='3,2' points='$qP'/>"+
  "<polyline fill='none' stroke='#d97706' stroke-width='1.6' points='$qW'/>"+
  "<polyline fill='none' stroke='#dc2626' stroke-width='1.8' stroke-dasharray='4,2' points='$qZ'/>"+
  "<polyline fill='none' stroke='#15803d' stroke-width='1.8' points='$qPr'/>"+
  "<polyline fill='none' stroke='#64748b' stroke-width='1.5' points='$qC'/>"+
  "<polyline fill='none' stroke='#0284c7' stroke-width='1.4' stroke-dasharray='3,2' points='$qM'/>$pvPoly"+
  "<polyline fill='none' stroke='#2563eb' stroke-width='1.5' stroke-dasharray='4,2' points='$q5'/>"+
  "<polygon fill='#94a3b8' opacity='.28' points='$eHi36$eLo36'/><polyline fill='none' stroke='#dc2626' stroke-width='2.3' points='$qT'/>"+
  "$($lb36.ToString())<line id='cl36' x1='0' y1='$ya' x2='0' y2='$($yd+$hd)' stroke='#0f172a' stroke-dasharray='3,2' style='display:none;pointer-events:none'/><g id='tt36' style='display:none;pointer-events:none'><rect x='0' y='38' width='235' height='108' rx='6' fill='#ffffff' fill-opacity='0.94' stroke='#1e3a8a' stroke-width='1.2'/><text id='tt36_0' x='8' y='56' font-size='11.5' font-weight='700' fill='#1e3a8a'></text><text id='tt36_1' x='8' y='73' font-size='11' fill='#0f172a'></text><text id='tt36_2' x='8' y='89' font-size='11' fill='#0f172a'></text><text id='tt36_3' x='8' y='105' font-size='11' fill='#0f172a'></text><text id='tt36_4' x='8' y='121' font-size='11' fill='#0f172a'></text><text id='tt36_5' x='8' y='137' font-size='11' font-weight='700' fill='#15803d'></text></g>$($hv36.ToString())</svg>"+
  "<svg viewBox='0 0 $W 137' style='width:100%;max-width:${W}px;height:auto;background:#fff;border:1px solid #cbd5e1;border-top:none;display:block'><rect x='$L' y='0' width='$pw36' height='122' fill='#fcfdff' stroke='#cbd5e1'/>$($wlk48.ToString())<polygon fill='#cbd5e1' opacity='.45' points='$L,122 $qN48$($W-$R),122'/><polyline fill='none' stroke='#475569' stroke-width='1.6' points='$qN48'/><text x='$($W-$R+4)' y='11' font-size='9.5'>hoch (8/8)</text><text x='$($W-$R+4)' y='27' font-size='9.5'>mittel (8/8)</text><text x='$($W-$R+4)' y='43' font-size='9.5'>tief (8/8)</text><text x='$($L-4)' y='54' font-size='9' text-anchor='end' fill='#475569'>100%</text><text x='$($L-4)' y='122' font-size='9' text-anchor='end' fill='#475569'>0%</text></svg></div><div id='hv36' style='position:sticky;left:0;white-space:normal;font-size:12.5px;font-weight:600;color:#1e3a8a;background:#eff6ff;padding:5px 10px;border:1px solid #bfdbfe;margin:4px 0 14px;max-width:1100px'>Maus &uuml;ber 48h-Grafik bewegen f&uuml;r alle Stundenwerte...</div>")
   $W=1120;$L=46;$R=44;$pw=$W-$L-$R;$cnt=[math]::Max(1,($ts.Count-1));$hw=[math]::Max(2,[math]::Round($pw/$cnt,1))
 $y1=20;$h1=115;$y2=$y1+$h1+14;$h2=105;$y3=$y2+$h2+14;$h3=100;$y4=$y3+$h3+14;$h4=135;$H=$y4+$h4+22
 $tMin=99.0;$tMax=-99.0;$pMin=1100.0;$pMax=900.0;$bMax=40.0;$dSpan=[ordered]@{}
 for($i=0;$i -lt $ts.Count;$i++){
  $dt=([datetimeoffset]::Parse($ts[$i])).ToLocalTime();$dk=$dt.AddMinutes(-1).ToString('yyyy-MM-dd')
  if(!$dSpan.Contains($dk)){$dSpan[$dk]=@{I0=$i;I1=$i;Min=$null;Max=$null;MinI=$i;MaxI=$i}}
  $sp=$dSpan[$dk];$sp.I1=$i
  $t2=At 'TTT' $i 'C';$t5=At 'T5cm' $i 'C'
  foreach($tv in @($t2,$t5)){if($null -ne $tv){if($tv -lt $tMin){$tMin=$tv};if($tv -gt $tMax){$tMax=$tv}}}
  if($null -ne $t2){
   if($null -eq $sp.Min -or $t2 -lt $sp.Min){$sp.Min=$t2;$sp.MinI=$i}
   if($null -eq $sp.Max -or $t2 -gt $sp.Max){$sp.Max=$t2;$sp.MaxI=$i}
  }
  $prH=At 'PPPP' $i 'P';if($null -ne $prH){if($prH -lt $pMin){$pMin=$prH};if($prH -gt $pMax){$pMax=$prH}}
  $bo=(Fb @('FX1','FX3','FXh') $i 'W').V;if($null -ne $bo -and $bo -gt $bMax){$bMax=$bo}
 }
 $t0=[math]::Floor(($tMin-1)/5)*5;$t1=[math]::Ceiling(($tMax+1)/5)*5;if($t1 -le $t0){$t1=$t0+5}
 $p0=if($pMin -lt $pMax){[math]::Floor(($pMin-2)/5)*5}else{995};$p1=if($pMin -lt $pMax){[math]::Ceiling(($pMax+2)/5)*5}else{1030}
 $bMax=[math]::Ceiling($bMax/20)*20
 $bins=[ordered]@{}
 for($i=0;$i -lt $ts.Count;$i++){
  $dt=([datetimeoffset]::Parse($ts[$i])).ToLocalTime();$bk="$($dt.ToString('yyyy-MM-dd'))_$([math]::Floor($dt.Hour/6))"
  if(!$bins.Contains($bk)){$bins[$bk]=@{I0=$i;I1=$i;R=0.0;S=0.0}}
  $bn=$bins[$bk];$bn.I1=$i
  $r1=At 'RR1c' $i '';$r3=At 'RR3c' $i '';if($null -ne $r1){$bn.R+=$r1}elseif($null -ne $r3){$bn.R+=$r3}
  $s1=At 'RRS1c' $i '';$s3=At 'RRS3c' $i '';if($null -ne $s1){$bn.S+=$s1}elseif($null -ne $s3){$bn.S+=$s3}
 }
 $rMax=5.0;foreach($bn in $bins.Values){$m=[math]::Max($bn.R,$bn.S);if($m -gt $rMax){$rMax=$m}}
 $rMax=[math]::Ceiling($rMax/5)*5
 $pvMax10=if($pvKwp -gt 0){[math]::Max(4.0,[math]::Ceiling($pvKwp*0.85))}else{10.0}
 $g=[Text.StringBuilder]::new()
 [void]$g.Append("<svg viewBox='0 0 $W $H' style='width:100%;max-width:${W}px;height:auto;background:#fff;border:1px solid #cbd5e1;border-top:none;display:block'>")
 foreach($by in @(@($y1,$h1),@($y2,$h2),@($y3,$h3),@($y4,$h4))){
  [void]$g.Append("<rect x='$L' y='$($by[0])' width='$pw' height='$($by[1])' fill='#fcfdff' stroke='#cbd5e1'/>")
 }
 for($tv=$t0;$tv -le $t1;$tv+=5){
  $ty=[math]::Round($y1+$h1-(($tv-$t0)/($t1-$t0)*$h1),1)
  $col=if($tv -eq 0){'#2563eb'}else{'#e2e8f0'};$swT=if($tv -eq 0){'1.2'}else{'1'}
  [void]$g.Append("<line x1='$L' y1='$ty' x2='$($W-$R)' y2='$ty' stroke='$col' stroke-width='$swT'/><text x='$($L-4)' y='$($ty+3)' font-size='9' text-anchor='end' fill='#334155'>$tv&deg;</text>")
 }
 [void]$g.Append("<text x='$($L-4)' y='$($y2+10)' font-size='9' text-anchor='end' fill='#1d4ed8'>${rMax}mm</text><text x='$($L-4)' y='$($y2+$h2)' font-size='9' text-anchor='end' fill='#1d4ed8'>0</text>")
 [void]$g.Append("<text x='$($W-$R+4)' y='$($y4+10)' font-size='9' fill='#15803d'>$p1</text><text x='$($W-$R+4)' y='$($y4+$h4)' font-size='9' fill='#15803d'>$p0</text>")
 [void]$g.Append("<text x='$($L-4)' y='$($y3+10)' font-size='9' text-anchor='end' fill='#ea580c'>${bMax}km/h</text><text x='$($L-4)' y='$($y3+$h3)' font-size='9' text-anchor='end' fill='#ea580c'>0</text>")
 [void]$g.Append("<text x='$($L-4)' y='$($y4+10)' font-size='9' text-anchor='end' fill='#475569'>100%</text><text x='$($L-4)' y='$($y4+$h4)' font-size='9' text-anchor='end' fill='#475569'>0%</text>")




  foreach($dk in $dSpan.Keys){
  $sp=$dSpan[$dk];$sx0=[math]::Round($L+($sp.I0/$cnt*$pw),1);$sx1=[math]::Round($L+($sp.I1/$cnt*$pw),1);$sw=$sx1-$sx0
  if($days.Contains($dk) -and $sw -ge 34){
   $soV=[math]::Round($days[$dk].So,1); $pvV=[math]::Round($days[$dk].Pv,1)
   $cxD=[math]::Round($sx0+$sw/2,1)
   if($pvKwp -gt 0){
    if($pvV -gt 0){[void]$g.Append("<text x='$cxD' y='$($y4+28)' font-size='10.5' font-weight='700' text-anchor='middle' fill='#15803d'>&#9889;$(F $pvV)kWh</text>")}
    if($soV -gt 0){[void]$g.Append("<text x='$cxD' y='$($y4+41)' font-size='9.5' font-weight='700' text-anchor='middle' fill='#b45309'>&#9728; $(F $soV)h</text>")}
   }elseif($soV -gt 0){
    [void]$g.Append("<text x='$cxD' y='$($y4+26)' font-size='9.5' font-weight='700' text-anchor='middle' fill='#b45309'>&#9728; $(F $soV)h</text>")
   }
  }
  if($null -ne $sp.Max){
   $mxX=[math]::Round($L+($sp.MaxI/$cnt*$pw),1);$mxY=[math]::Max($y1+10,[math]::Round($y1+$h1-(($sp.Max-$t0)/($t1-$t0)*$h1)-4,1))
   [void]$g.Append("<text x='$mxX' y='$mxY' font-size='9.5' font-weight='700' text-anchor='middle' fill='#b91c1c'>$(F $sp.Max)</text>")
  }
  if($null -ne $sp.Min){
   $mnX=[math]::Round($L+($sp.MinI/$cnt*$pw),1);$mnY=[math]::Min($y1+$h1-2,[math]::Round($y1+$h1-(($sp.Min-$t0)/($t1-$t0)*$h1)+11,1))
   [void]$g.Append("<text x='$mnX' y='$mnY' font-size='9.5' font-weight='700' text-anchor='middle' fill='#1e40af'>$(F $sp.Min)</text>")
  }
 }
 foreach($bk in $bins.Keys){
  $bn=$bins[$bk];$rnS=[math]::Round($bn.R,1);$snS=[math]::Round($bn.S,1);$tot=[math]::Max($rnS,$snS)
  if($tot -gt 0){
   $x0=$L+($bn.I0/$cnt*$pw);$x1=$L+($bn.I1/$cnt*$pw);$bw=[math]::Max(8,[math]::Round($x1-$x0,1))
   $bx=[math]::Round(($x0+$x1)/2-$bw/2,1);$cx=[math]::Round($bx+$bw/2,1)
   $bhTot=[math]::Min($h2,[math]::Round($tot/$rMax*$h2,1));$ryTop=[math]::Round($y2+$h2-$bhTot,1)
   if($rnS -gt 0){$bhR=[math]::Min($h2,[math]::Round($rnS/$rMax*$h2,1));[void]$g.Append("<rect x='$bx' y='$([math]::Round($y2+$h2-$bhR,1))' width='$bw' height='$bhR' fill='#3b82f6' opacity='0.75'/>")}
   if($snS -gt 0){$bhS=[math]::Min($h2,[math]::Round($snS/$rMax*$h2,1));[void]$g.Append("<rect x='$bx' y='$([math]::Round($y2+$h2-$bhS,1))' width='$bw' height='$bhS' fill='#9333ea' opacity='0.8'/>")}
   if($snS -gt 0 -and $rnS -gt $snS){
    [void]$g.Append("<text x='$cx' y='$([math]::Max($y2+9,$ryTop-10))' font-size='8.5' font-weight='700' text-anchor='middle' fill='#1d4ed8'>$(F $rnS)</text><text x='$cx' y='$([math]::Max($y2+18,$ryTop-1))' font-size='8.5' font-weight='700' text-anchor='middle' fill='#7e22ce'>$(F $snS)</text>")
   }else{
    $tc=if($snS -gt 0){'#7e22ce'}else{'#1d4ed8'}
    [void]$g.Append("<text x='$cx' y='$([math]::Max($y2+10,$ryTop-2))' font-size='9' font-weight='700' text-anchor='middle' fill='$tc'>$(F $tot)</text>")
   }
  }
 }
 $rrArr=New-Object double[] $ts.Count; $rrRun=0.0
 for($i=0;$i -lt $ts.Count;$i++){
  $sdV10=$sdMap[$dt.ToString('yyyy-MM-ddTHH')]; if($null -ne $sdV10 -and $sdV10 -gt $maxSd10){$maxSd10=$sdV10}; $rStep=(Fb @('RR1c','RR3c') $i '').V; $sStep=(Fb @('RRS1c','RRS3c') $i '').V
  $addStep=[math]::Max($(if($null -ne $rStep){$rStep}else{0.0}),$(if($null -ne $sStep){$sStep}else{0.0}))
  $rrRun+=$addStep; $rrArr[$i]=[math]::Round($rrRun,1)
 }
 $rrCumMax=[math]::Max(10.0,[math]::Ceiling($rrRun/10.0)*10.0)
 $pT='';$eHi10='';$eLo10='';$pWp10='';$pN10='';$wlkSvg=[Text.StringBuilder]::new();$p5='';$pPr='';$pB="$L,$($y3+$h3) ";$pC='';$pPv10='';$pCum='';$lastSlot=-1;$hv=[Text.StringBuilder]::new();$wAr=[Text.StringBuilder]::new();$cumLb=[Text.StringBuilder]::new()
 for($i=0;$i -lt $ts.Count;$i++){
  $dt=([datetimeoffset]::Parse($ts[$i])).ToLocalTime();$gx=[math]::Round($L+($i/$cnt*$pw),1);$slot=[math]::Floor($dt.Hour/6)
  if($slot -ne $lastSlot){
   $lastSlot=$slot;$hh=$dt.ToString('HH')
   if($slot -eq 0){
    [void]$g.Append("<line x1='$gx' y1='$y1' x2='$gx' y2='$($y4+$h4)' stroke='#64748b' stroke-width='1'/><text x='$($gx+2)' y='12' font-size='10.5' font-weight='700' fill='#0f172a'>$($dt.ToString('ddd dd.MM.',$de))</text><text x='$($gx+2)' y='$($H-6)' font-size='9' fill='#334155'>$hh</text>")
   }else{
    [void]$g.Append("<line x1='$gx' y1='$y1' x2='$gx' y2='$($y4+$h4)' stroke='#e2e8f0' stroke-dasharray='2,2'/><text x='$gx' y='$($H-6)' font-size='9' text-anchor='middle' fill='#64748b'>$hh</text>")
   }
   $ddA=if($d['DD'] -and $i -lt $d['DD'].Count){$d['DD'][$i]}else{''}
   if(![string]::IsNullOrWhiteSpace($ddA) -and $ddA -ne '-'){
    $rot=[math]::Round(([double]::Parse($ddA,$inv)+180)%360,0)
    $ay=$y3+23
    [void]$wAr.Append("<g transform='translate($gx,$ay) rotate($rot)'><polygon points='0,-7 4.2,4 0,1.5 -4.2,4' fill='#0f172a' stroke='#fff' stroke-width='0.7'/></g>")
   }
  }
  $t2=At 'TTT' $i 'C'; $et10=At 'E_TTT' $i ''; if($null -ne $t2 -and $null -ne $et10){$eHi10+="$gx,$([math]::Round($y1+$h1-(($t2+$et10-$t0)/($t1-$t0)*$h1),1)) ";$eLo10="$gx,$([math]::Round($y1+$h1-(($t2-$et10-$t0)/($t1-$t0)*$h1),1)) "+$eLo10}; $wp10=(Fb @('wwP','wwP3','wwPh') $i 'I').V; if($null -ne $wp10){$pWp10+="$gx,$([math]::Round($y2+$h2-($wp10/100*$h2),1)) "}; $nVal=At 'N' $i 'I'; if($null -ne $nVal){$pN10+="$gx,$([math]::Round(122-($nVal/100*68),1)) "}; if($dt.Hour % 3 -eq 0){$lv=@((At 'Nh' $i ''),(At 'Nm' $i ''),(At 'Nl' $i '')); for($k=0;$k -lt 3;$k++){if($null -ne $lv[$k]){$ok=[math]::Round($lv[$k]/100*8);$gr=245-$ok*21;$tc=if($ok -ge 6){"#fff"}else{"#1e293b"};[void]$wlkSvg.Append("<rect x='$([math]::Round($gx-7.5,1))' y='$(0+$k*16)' width='15' height='16' fill='rgb($gr,$gr,$gr)' stroke='#cbd5e1' stroke-width='0.4'/><text x='$gx' y='$(0+$k*16+12)' font-size='10' font-weight='600' text-anchor='middle' fill='$tc'>$ok</text>")}}}; if($dt.Hour -eq 0){[void]$wlkSvg.Append("<line x1='$gx' y1='18' x2='$gx' y2='140' stroke='#64748b'/><text x='$($gx+3)' y='11' font-size='10' font-weight='700' fill='#0f172a'>$($dt.ToString('ddd dd.MM.',$de))</text>")}; if($null -ne $t2){$pT+="$gx,$([math]::Round($y1+$h1-(($t2-$t0)/($t1-$t0)*$h1),1)) "}
  $t5=At 'T5cm' $i 'C';if($null -ne $t5){$p5+="$gx,$([math]::Round($y1+$h1-(($t5-$t0)/($t1-$t0)*$h1),1)) "}
  $prH=At 'PPPP' $i 'P';if($null -ne $prH){$pPr+="$gx,$([math]::Round($y4+$h4-(($prH-$p0)/($p1-$p0)*$h4),1)) "}
  $bo=(Fb @('FX1','FX3','FXh') $i 'W').V;if($null -ne $bo){$pB+="$gx,$([math]::Round($y3+$h3-([math]::Min($bMax,$bo)/$bMax*$h3),1)) "}
  $soM=At 'SunD1' $i 'M';if($null -ne $soM -and $soM -gt 0){$sh=[math]::Round($soM/60*$h4,1);[void]$g.Append("<rect x='$([math]::Round($gx-$hw/2,1))' y='$([math]::Round($y4+$h4-$sh,1))' width='$hw' height='$sh' fill='#f59e0b' opacity='0.65'/>")}
  if($pvKwp -gt 0){$pPv10+="$gx,$([math]::Round($y4+$h4-($pvH[$i]/$pvMax10*$h4),1)) "}
  $woP=At 'N' $i 'I';if($null -ne $woP){$pC+="$gx,$([math]::Round($y4+$h4-($woP/100*$h4),1)) "}
  $cy=[math]::Round($y2+$h2-($rrArr[$i]/$rrCumMax*$h2),1); $pCum+="$gx,$cy "
  if($dt.Hour -eq 6 -and $rrArr[$i] -ge 1.0){[void]$cumLb.Append("<text x='$gx' y='$([math]::Max($y2+12,$cy-4))' font-size='9' font-weight='700' text-anchor='middle' fill='#1d4ed8'>$([math]::Round($rrArr[$i],0))</text>")}
  $rrH=(Fb @('RR1c','RR3c','RR6c','RR12c') $i '').V
  $ddH=if($d['DD'] -and $i -lt $d['DD'].Count){$d['DD'][$i]}else{''}
  $wdH=if([string]::IsNullOrWhiteSpace($ddH) -or $ddH -eq '-'){''}else{$dirs[[int][math]::Floor((([double]::Parse($ddH,$inv)+11.25)%360)/22.5)]}
  $pvTip10=if($pvKwp -gt 0){" | PV: $(F $pvH[$i]) kW"}else{""}
  $tip="$($dt.ToString('ddd dd.MM. HH:mm',$de)) | Temp: $(F $t2)°C | Boden: $(F $t5)°C | Druck: $(F $prH) hPa | Wind: $wdH $(F $bo) km/h | Regen: $(F $rrH) mm | Sum: $(F $rrArr[$i]) mm$pvTip10 | Wolken: $(F $woP)%"
  $js="var c=document.getElementById('cl');c.setAttribute('x1','$gx');c.setAttribute('x2','$gx');c.style.display='inline';showTip('10',$gx,'$tip',$W)"
  [void]$hv.Append("<rect x='$([math]::Round($gx-$hw/2,1))' y='$y1' width='$hw' height='$($y4+$h4-$y1)' fill='transparent' pointer-events='all' onmouseover=`"$js`"/>")
 }
 $pSd10=''; $maxSd10=0.0;if($maxSd10 -gt 0){ $sdMax10=[math]::Max(5,[math]::Ceiling($maxSd10)); $pSd10=''; for($k=0;$k -lt $ts.Count;$k++){ $dtS=([datetimeoffset]::Parse($ts[$k])).ToLocalTime(); $vS=$sdMap[$dtS.ToString('yyyy-MM-ddTHH')]; if($null -ne $vS){ $gxS=[math]::Round($L+($k/$cnt*$pw),1); $gyS=[math]::Round($y2+$h2-([math]::Min($sdMax10,$vS)/$sdMax10*$h2),1); $pSd10+="$gxS,$gyS " } }; if($pSd10){ [void]$cumLb.Append("<polyline fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,3' points='$pSd10'/><text x='$($L+4)' y='$($y2+11)' font-size='9' font-weight='700' fill='#7c3aed'>Decke bis $(F $maxSd10) cm</text>") } }; $rxAx=$W-$R+4
 [void]$cumLb.Append("<text x='$rxAx' y='$($y2+10)' font-size='9' font-weight='700' fill='#1d4ed8'>$([math]::Round($rrCumMax,0))mm</text><text x='$rxAx' y='$([math]::Round($y2+$h2/2+3,1))' font-size='9' fill='#1d4ed8'>$([math]::Round($rrCumMax/2,0))</text><text x='$rxAx' y='$($y2+$h2)' font-size='9' fill='#1d4ed8'>0</text>")
 $pB+="$($W-$R),$($y3+$h3)"
 $pvPoly10=if($pvKwp -gt 0){"<polyline fill='none' stroke='#16a34a' stroke-width='2.0' points='$pPv10'/>"}else{""}
 [void]$g.Append("<polygon fill='#fdba74' opacity='0.55' points='$pB'/><polyline fill='none' stroke='#ea580c' stroke-width='1.5' points='$($pB.Substring($pB.IndexOf(' ')+1,$pB.LastIndexOf(' ')-$pB.IndexOf(' ')-1))'/>"+
  "$($wAr.ToString())<polyline fill='none' stroke='#15803d' stroke-width='1.7' points='$pPr'/>"+
  "<polyline fill='none' stroke='#64748b' stroke-width='1.4' points='$pC'/>$pvPoly10"+
  "<polyline fill='none' stroke='#1d4ed8' stroke-width='2.1' points='$pCum'/>$($cumLb.ToString())"+
  "<polyline fill='none' stroke='#2563eb' stroke-width='1.5' stroke-dasharray='4,2' points='$p5'/>"+
  "<polygon fill='#94a3b8' opacity='.28' points='$eHi10$eLo10'/><polyline fill='none' stroke='#7c3aed' stroke-width='1.5' points='$pWp10'/><polyline fill='none' stroke='#dc2626' stroke-width='2.2' points='$pT'/>"+
  "<line id='cl' x1='0' y1='$y1' x2='0' y2='$($y4+$h4)' stroke='#0f172a' stroke-dasharray='3,2' style='display:none;pointer-events:none'/><g id='tt10' style='display:none;pointer-events:none'><rect x='0' y='38' width='235' height='108' rx='6' fill='#ffffff' fill-opacity='0.94' stroke='#1e3a8a' stroke-width='1.2'/><text id='tt10_0' x='8' y='56' font-size='11.5' font-weight='700' fill='#1e3a8a'></text><text id='tt10_1' x='8' y='73' font-size='11' fill='#0f172a'></text><text id='tt10_2' x='8' y='89' font-size='11' fill='#0f172a'></text><text id='tt10_3' x='8' y='105' font-size='11' fill='#0f172a'></text><text id='tt10_4' x='8' y='121' font-size='11' fill='#0f172a'></text><text id='tt10_5' x='8' y='137' font-size='11' font-weight='700' fill='#15803d'></text></g>$($hv.ToString())</svg>"+
  "<svg viewBox='0 0 $W 137' style='width:100%;max-width:${W}px;height:auto;background:#fff;border:1px solid #cbd5e1;border-top:none;display:block'><rect x='$L' y='0' width='$pw' height='122' fill='#fcfdff' stroke='#cbd5e1'/>$($wlkSvg.ToString())<polygon fill='#cbd5e1' opacity='.45' points='$L,122 $pN10$($W-$R),122'/><polyline fill='none' stroke='#475569' stroke-width='1.6' points='$pN10'/><text x='$($W-$R+4)' y='11' font-size='9.5'>hoch (8/8)</text><text x='$($W-$R+4)' y='27' font-size='9.5'>mittel (8/8)</text><text x='$($W-$R+4)' y='43' font-size='9.5'>tief (8/8)</text><text x='$($L-4)' y='54' font-size='9' text-anchor='end' fill='#2563eb'>100%</text><text x='$($L-4)' y='122' font-size='9' text-anchor='end' fill='#2563eb'>0%</text></svg></div><div id='hv' style='position:sticky;left:0;white-space:normal;font-size:12.5px;font-weight:600;color:#1e3a8a;background:#eff6ff;padding:5px 10px;border:1px solid #bfdbfe;margin-top:4px;max-width:1100px'>Maus &uuml;ber Grafik bewegen f&uuml;r Stundenwerte...</div><script>function showTip(id,gx,txt,maxW){var d=document.createElement('textarea');d.innerHTML=txt;var cl=d.value;document.getElementById(id==='36'?'hv36':'hv').textContent=cl;var p=cl.split(' | '),g=document.getElementById('tt'+id),bx=(gx>(maxW-305)?gx-295:gx+50);g.setAttribute('transform','translate('+bx+',0)');g.style.display='inline';var l=[p[0]||'',(p[1]||'')+' | '+(p[2]||''),(p[3]||'')+' | '+(p[4]||''),p[5]||'',p[6]||'',(p[7]||'')+' | '+(p[8]||'')];for(var k=0;k<6;k++){var el=document.getElementById('tt'+id+'_'+k);if(el)el.textContent=l[k]||'';}}</script>")
 $sb=[Text.StringBuilder]::new()
 $now=(Get-Date).ToString('dd.MM.yyyy HH:mm')
 $css='body{font-family:Segoe UI,Arial;margin:16px;background:#f4f6f9}'+
  'table{border-collapse:collapse;width:100%;background:#fff;'+
  'font-size:12.5px;margin-bottom:16px}table.s{width:auto}'+
  'th{position:sticky;top:0;background:#1e4e8c;color:#fff;'+
  'padding:6px;text-align:right}table.s th{position:static}'+
  'th:first-child,td.t{text-align:left}th.c,td.c{text-align:center}'+
  'td{padding:5px 6px;text-align:right;border-bottom:1px solid #e5e9f0}'+
  'td.t,td.c{font-weight:600;white-space:nowrap}'+
  'tr:nth-child(even){background:#f9fbfd}'+
  'tr.nd td{border-top:2px solid #1e4e8c}.fb{font-style:italic;color:#555}'
 $sZ="style='color:#b91c1c;font-weight:700'"
 $sT="style='color:#b45309;font-weight:700'"
 $sS="style='color:#0369a1;font-weight:700'"
 $sM="style='color:#475569;font-weight:700'"
 function HlWw($txt){
  if([string]::IsNullOrWhiteSpace($txt)){return ''}
  $r=$txt -replace '((?:Starker )?Schnee(?:regen(?:sch\.)?|schauer|griesel)?)',"<span $sS>`$1</span>"
  $r=$r -replace '(Nebel(?: \(Reif\))?)',"<span $sM>`$1</span>"
  $r=$r -replace '(Glatteis)',"<span $sZ>`$1</span>"
  $r=$r -replace '(Gewitter(?:/Hagel)?)',"<span $sT>`$1</span>"
  return $r
 }
 $dWz=@{};$dWt=@{};$dWs=@{}
 for($i=0;$i -lt $ts.Count;$i++){
  $dk=(([datetimeoffset]::Parse($ts[$i])).ToLocalTime()).AddMinutes(-1).ToString('yyyy-MM-dd')
  $zV=(Fb @('wwZ','wwZ3','wwZh') $i 'I').V
  $tV=(Fb @('wwT','wwT3','wwTh') $i 'I').V
  $sV=(Fb @('wwS','wwS3','wwSh') $i 'I').V
  if($null -ne $zV -and $zV -gt [double]$dWz[$dk]){$dWz[$dk]=$zV}
  if($null -ne $tV -and $tV -gt [double]$dWt[$dk]){$dWt[$dk]=$tV}
  if($null -ne $sV -and $sV -gt [double]$dWs[$dk]){$dWs[$dk]=$sV}
 }
 $pvLeg=if($pvKwp -gt 0){" &nbsp; <b style='color:#16a34a'>&#9473; PV-Leistung (kW)</b>"}else{""}
 $pvTh=if($pvKwp -gt 0){"<th>PV (kWh)</th>"}else{""}
 [void]$sb.AppendLine("<!DOCTYPE html><html><head><meta charset='utf-8'>"+
  "<meta name='viewport' content='width=device-width, initial-scale=1'><style>@media(max-width:950px){body{margin:8px;font-size:14px}h2{font-size:18px}h3,h4{font-size:15px}svg{min-width:960px!important;max-width:none!important}.scr{overflow-x:auto;-webkit-overflow-scrolling:touch;border:1px solid #cbd5e1;margin-bottom:8px}.scr svg{border:none!important}table{font-size:13px!important;display:block;overflow-x:auto;white-space:nowrap}#hv,#hv36{font-size:13.5px!important;padding:8px!important}}</style><style>$css</style></head><body><h2>$name (MOSMIX $id)</h2>"+
  "<p>DWD-MOSMIX-Lauf: <b>$lauf Uhr MEZ</b> &bull; Abgerufen: $now Uhr</p>$warnHtml$berichtHtml"+
  "<h3>Kurzfrist-Detail (n&auml;chste 48 Stunden)</h3>$($g36.ToString())"+
  "<div style='font-size:12px;line-height:1.6;margin:-8px 0 14px'>"+
  "<b style='color:#dc2626'>&#9473; Temp. 2m</b> &nbsp; "+
  "<b style='color:#2563eb'>&#9476; Boden 5cm</b> &nbsp;|&nbsp; "+
  "<b style='color:#2563eb'>&#9608; Regen (mm)</b> &nbsp; "+
  "<b style='color:#9333ea'>&#9608; Schnee (mm)</b> &nbsp; "+
  "<b style='color:#15803d'>&#9473; Luftdruck (hPa)</b> &nbsp; "+
  "<b style='color:#64748b'>&#9476; Regen-%</b> &nbsp; "+
  "<b style='color:#dc2626'>&#9476; Glatteis-%</b> &nbsp; "+
  "<b style='color:#d97706'>&#9473; Gewitter-%</b><br>"+
  "<b style='color:#ea580c'>&#9608; Windb&ouml;en</b> &nbsp; "+
  "<b style='color:#7c2d12'>&#9473; Mittelwind</b> &nbsp;|&nbsp; "+
  "<b style='color:#f59e0b'>&#9608; Sonne (Min/h)</b> &nbsp; "+
  "<b style='color:#64748b'>&#9473; Wolken-%</b> &nbsp; "+
  "<b style='color:#0284c7'>&#9476; Nebel-%</b>$pvLeg</div>"+
  "<h3>Verlauf (10 Tage)</h3>$($g.ToString())"+
  "<div style='font-size:12px;margin:4px 0 12px'>"+
  "<b style='color:#dc2626'>&#9473; Temp. 2m</b> &nbsp; "+
  "<b style='color:#3b82f6'>&#9476; Boden 5cm</b> &nbsp; "+
  "<b style='color:#b45309'>&#9728; Sonne (Tagessumme Std.)</b> &nbsp; "+
  "<b style='color:#2563eb'>&#9608; Regen 6h (mm)</b> &nbsp; "+
  "<b style='color:#9333ea'>&#9608; Schnee 6h (mm)</b> &nbsp; "+
  "<b style='color:#15803d'>&#9473; Luftdruck (hPa)</b> &nbsp; "+
  "<b style='color:#ea580c'>&#9608; Windb&ouml;en (km/h)</b></div><h3>Tageswerte</h3>"+
  "<table class='s'><thead><tr><th>Tag</th><th class='c'>Wetter (ww)</th>"+
  "<th>Min (&deg;C)</th><th>Max (&deg;C)</th><th>Max B&ouml;e (km/h)</th>"+
  "<th>Regen (%)</th><th>Regen (mm)</th><th>Schnee (mm)</th><th>Decke (cm)</th>"+
  "<th>Sonne (Std.)</th>$pvTh</tr></thead><tbody>")
 foreach($k in $days.Keys){
  $st=$days[$k];$rS=[math]::Round($st.R,1);$sS2=[math]::Round($st.S,1)
  $oS=[math]::Round($st.So,1);$wDay=HlWw $st.WwT
  if($dWz[$k] -ge 25 -and $wDay -notlike '*Glatteis*'){
   $wDay+=" <span $sZ>[Glatteis $($dWz[$k])%]</span>"}
  if($dWt[$k] -ge 25 -and $wDay -notlike '*Gewitter*'){
   $wDay+=" <span $sT>[Gewitter $($dWt[$k])%]</span>"}
  if($dWs[$k] -ge 25 -and $wDay -notlike '*Schnee*'){
   $wDay+=" <span $sS>[Schnee $($dWs[$k])%]</span>"}
  $pvTd=if($pvKwp -gt 0){"<td style='color:#15803d;font-weight:700'>$(F ([math]::Round($st.Pv,1)))</td>"}else{""}
  [void]$sb.AppendLine("<tr><td class='t'>$($st.L)</td>"+
   "<td class='c'>$wDay</td><td>$(F $st.Min)</td>"+
   "<td>$(F $st.Max)</td><td>$(F $st.Boe)</td><td>$(F $st.Wp)</td>"+
   "<td>$(F $rS)</td><td>$(F $sS2)</td><td>$(F $st.Sd)</td><td>$(F $oS)</td>$pvTd</tr>")
 }


 [void]$sb.AppendLine("</tbody></table><h3>Detailverlauf</h3><table>"+
  "<thead><tr><th>Datum / Uhrzeit</th><th class='c'>Wetter (ww)</th>"+
  "<th>Temp.<br>(&deg;C)</th><th>Boden<br>(&deg;C)</th>"+
  "<th class='c'>Wind</th><th>B&ouml;en<br>(km/h)</th>"+
  "<th>Druck<br>(hPa)</th><th>Sonne<br>(Min)</th><th>Regen<br>(mm)</th>"+
  "<th>Schnee<br>(mm)</th><th>Decke<br>(cm)</th><th>Regen<br>(%)</th><th>Schnee<br>(%)</th>"+
  "<th>Gewitter<br>(%)</th><th>Glatteis<br>(%)</th>"+
  "<th>Nebel<br>(%)</th><th>Sicht<br>(km)</th><th>Wolken<br>(%)</th>"+
  "</tr></thead><tbody>")
 for($i=0;$i -lt $ts.Count;$i++){
  $dt=([datetimeoffset]::Parse($ts[$i])).ToLocalTime()
  $wwH=HlWw (WwDwd(At 'ww' $i 'I')).T
  $t2=At 'TTT' $i 'C';$t5=At 'T5cm' $i 'C'
  $bo=Fb @('FX1','FX3','FXh') $i 'W';$dr=At 'PPPP' $i 'P'
  $so=At 'SunD1' $i 'M';$rr=Fb @('RR1c','RR3c','RR6c','RR12c') $i ''
  $sn=Fb @('RRS1c','RRS3c') $i '';$wp=Fb @('wwP','wwP3','wwPh') $i 'I'
  $ws=Fb @('wwS','wwS3','wwSh') $i 'I';$wt=Fb @('wwT','wwT3','wwTh') $i 'I'
  $wz=Fb @('wwZ','wwZ3','wwZh') $i 'I';$wm=Fb @('wwM','wwM6','wwMh') $i 'I'
  $si=At 'VV' $i 'K';$wo=At 'N' $i 'I'
  if($wz.V -ge 25 -and $wwH -notlike '*Glatteis*'){
   $wwH=($wwH+" <span $sZ>[Glatteis $($wz.V)%]</span>").Trim()}
  if($wt.V -ge 25 -and $wwH -notlike '*Gewitter*'){
   $wwH=($wwH+" <span $sT>[Gewitter $($wt.V)%]</span>").Trim()}
  if($ws.V -ge 25 -and $wwH -notlike '*Schnee*'){
   $wwH=($wwH+" <span $sS>[Schnee $($ws.V)%]</span>").Trim()}
  $dd=if($d['DD'] -and $i -lt $d['DD'].Count){$d['DD'][$i]}else{''}
  $wd=if([string]::IsNullOrWhiteSpace($dd) -or $dd -eq '-'){''}else{
   $dirs[[int][math]::Floor((([double]::Parse($dd,$inv)+11.25)%360)/22.5)]}
  $tr=if($dt.Hour -eq 0){" class='nd'"}else{''}
  $c1=if($null -ne $t2 -and $t2 -le 0){" style='color:#05c;font-weight:700'"}else{''}
  $c2=if($bo.V -ge 50){" style='color:#b00;font-weight:700'"}elseif($bo.F){" class='fb'"}else{''}
  $c3=if($rr.V -gt 0){" style='background:#e6f3ff;font-weight:700'"}elseif($rr.F){" class='fb'"}else{''}
  $c4=if($sn.V -gt 0){" style='background:#eef6ff;color:#04a;font-weight:700'"}elseif($sn.F){" class='fb'"}else{''}
  $c5=if($wt.V -ge 25){" style='background:#fff3cd;font-weight:700'"}elseif($wt.F){" class='fb'"}else{''}
  $c6=if($wz.V -ge 25){" style='background:#f8d7da;font-weight:700'"}elseif($wz.F){" class='fb'"}else{''}
  $c7=if($wm.V -ge 30){" style='background:#e2e8f0;font-weight:700'"}elseif($wm.F){" class='fb'"}else{''}
  [void]$sb.AppendLine("<tr$tr><td class='t'>"+
   "$($dt.ToString('ddd dd.MM.yyyy HH:mm',$de))</td>"+
   "<td class='c'>$wwH</td><td$c1>$(F $t2)</td><td>$(F $t5)</td>"+
   "<td class='c'>$wd</td><td$c2>$(F $bo.V)</td><td>$(F $dr)</td>"+
   "<td>$(F $so)</td><td$c3>$(F $rr.V)</td><td$c4>$(F $sn.V)</td>"+
   "<td>$(F $wp.V)</td><td>$(F $ws.V)</td><td$c5>$(F $wt.V)</td>"+
   "<td$c6>$(F $wz.V)</td><td$c7>$(F $wm.V)</td>"+
   "<td>$(F $si)</td><td>$(F $wo)</td></tr>")
 }
 [void]$sb.AppendLine("</tbody></table><a href='#' title='Nach oben' style='position:fixed;bottom:18px;right:18px;background:#1e4e8c;color:#fff;text-decoration:none;font-size:18px;font-weight:700;width:38px;height:38px;line-height:38px;text-align:center;border-radius:50%;box-shadow:0 2px 6px rgba(0,0,0,0.25)'>&uarr;</a></body></html>")
 [IO.File]::WriteAllText($out,$sb.ToString(),[Text.Encoding]::UTF8)
 # no-browser
} catch { Write-Host "FEHLER: $_" -ForegroundColor Red; exit 1 }
finally { Remove-Item $tmp -Force -ErrorAction SilentlyContinue }
