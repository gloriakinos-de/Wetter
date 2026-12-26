$lat=50.63; $lon=8.18; $name='Driedorf'; $out='site/trend16_driedorf.html'
try {
 $ErrorActionPreference='Stop'
 [Net.ServicePointManager]::SecurityProtocol='Tls12'
 $de=[Globalization.CultureInfo]::GetCultureInfo('de-DE')
 $hostName='api.'+'open-meteo'+'.com'
 $u="https://$hostName/v1/forecast?latitude=$lat&longitude=$lon"+
  '&models=gfs_seamless,ecmwf_ifs025,ecmwf_aifs025_single&forecast_days=16'+
  '&daily=temperature_2m_max,temperature_2m_min,precipitation_sum,snowfall_sum,wind_speed_10m_max,cloud_cover_mean,sunshine_duration,precipitation_probability_max,wind_direction_10m_dominant,shortwave_radiation_sum&hourly=snow_depth'
 $j=(curl -4 -sS --retry 1 --retry-delay 2 --max-time 25 $u | ConvertFrom-Json)
 function GetRun($m){ try { $mj=Invoke-RestMethod -Uri "https://$hostName/data/$m/static/meta.json" -TimeoutSec 5; ([datetimeoffset]::FromUnixTimeSeconds($mj.last_run_initialisation_time)).ToLocalTime().ToString('dd.MM. HH:mm') } catch { '?' } }
 $rGfs=GetRun 'ncep_gfs025'; $rIfs=GetRun 'ecmwf_ifs025'; $rAifs=GetRun 'ecmwf_aifs025_single'
 $d=$j.daily; $ds=@($d.time)
 function F($v,$d=1){if($null -eq $v){''}else{([math]::Round([double]$v,$d)).ToString($de)}}
 function Arr($prop){$p=$d.PSObject.Properties[$prop];if($p){return @($p.Value)}else{return @()}}
 function At($a,$i){if($i -lt $a.Count){return $a.GetValue($i)}else{return $null}}
 $tx0=Arr 'temperature_2m_max_gfs_seamless';$tx1=Arr 'temperature_2m_max_ecmwf_ifs025';$tx2=Arr 'temperature_2m_max_ecmwf_aifs025_single'
 $tn0=Arr 'temperature_2m_min_gfs_seamless';$tn1=Arr 'temperature_2m_min_ecmwf_ifs025';$tn2=Arr 'temperature_2m_min_ecmwf_aifs025_single'
 $r0=Arr 'precipitation_sum_gfs_seamless';$r1=Arr 'precipitation_sum_ecmwf_ifs025';$r2=Arr 'precipitation_sum_ecmwf_aifs025_single'
 $s0=Arr 'snowfall_sum_gfs_seamless';$s1=Arr 'snowfall_sum_ecmwf_ifs025';$s2=Arr 'snowfall_sum_ecmwf_aifs025_single'; for($i=0;$i -lt $ds.Count;$i++){ if(($null -eq $s0[$i] -or $s0[$i] -le 0) -and $null -ne $r0[$i] -and $r0[$i] -gt 0.2 -and $null -ne $tx0[$i] -and $null -ne $tn0[$i] -and (($tx0[$i]+$tn0[$i])/2.0 -le 0.5 -or $tx0[$i] -le 1.2)){ $s0[$i]=[math]::Round($r0[$i],1) } }
 $b0=Arr 'wind_speed_10m_max_gfs_seamless';$b1=Arr 'wind_speed_10m_max_ecmwf_ifs025';$b2=Arr 'wind_speed_10m_max_ecmwf_aifs025_single'
 $c0=Arr 'cloud_cover_mean_gfs_seamless';$c1=Arr 'cloud_cover_mean_ecmwf_ifs025';$c2=Arr 'cloud_cover_mean_ecmwf_aifs025_single'
 $so0=Arr 'sunshine_duration_gfs_seamless';$so1=Arr 'sunshine_duration_ecmwf_ifs025';$so2=Arr 'sunshine_duration_ecmwf_aifs025_single'
 $pp0=Arr 'precipitation_probability_max_gfs_seamless';$pp1=Arr 'precipitation_probability_max_ecmwf_ifs025';$pp2=Arr 'precipitation_probability_max_ecmwf_aifs025_single'
 $wc0=Arr 'weather_code_gfs_seamless';$wc1=Arr 'weather_code_ecmwf_ifs025';$wc2=Arr 'weather_code_ecmwf_aifs025_single'
 $wd0=Arr 'wind_direction_10m_dominant_gfs_seamless';$wd1=Arr 'wind_direction_10m_dominant_ecmwf_ifs025';$wd2=Arr 'wind_direction_10m_dominant_ecmwf_aifs025_single'
 $sw0=Arr 'shortwave_radiation_sum_gfs_seamless';$sw1=Arr 'shortwave_radiation_sum_ecmwf_ifs025';$sw2=Arr 'shortwave_radiation_sum_ecmwf_aifs025_single'
 $dirs='N','NNO','NO','ONO','O','OSO','SO','SSO','S','SSW','SW','WSW','W','WNW','NW','NNW'
 function Wmo($c){ if($null -eq $c){return '-'}; switch([int]$c){ 0{'Klar'} 1{'Heiter'} 2{'Wolkig'} 3{'Bedeckt'} {$_ -in 45,48}{'Nebel'} {$_ -in 51,53,55,56,57}{'Spr&uuml;hregen'} {$_ -in 61,63,65,66,67,80,81,82}{'Regen'} {$_ -in 71,73,75,77,85,86}{'Schnee'} {$_ -ge 95}{'Gewitter'} default{"Code $c"} } }



 function SmoothPath($ptsStr){
  $raw = $ptsStr.Trim() -split '\s+' | Where-Object { $_ -match ',' }
  if($raw.Count -lt 2){ return '' }
  $p = foreach($item in $raw){ $xy = $item -split ','; ,@([double]$xy[0], [double]$xy[1]) }
  if($p.Count -eq 2){ return "M $($p[0][0]),$($p[0][1]) L $($p[1][0]),$($p[1][1])" }
  $sbP = [Text.StringBuilder]::new("M $($p[0][0]),$($p[0][1])")
  for($k=0; $k -lt ($p.Count - 1); $k++){
   $p0 = if($k -gt 0){ $p[$k-1] }else{ $p[0] }
   $p1 = $p[$k]; $p2 = $p[$k+1]
   $p3 = if(($k+2) -lt $p.Count){ $p[$k+2] }else{ $p[$p.Count-1] }
   $c1x = [math]::Round($p1[0] + ($p2[0]-$p0[0])/6.0, 1)
   $c1y = [math]::Round($p1[1] + ($p2[1]-$p0[1])/6.0, 1)
   $c2x = [math]::Round($p2[0] - ($p3[0]-$p1[0])/6.0, 1)
   $c2y = [math]::Round($p2[1] - ($p3[1]-$p1[1])/6.0, 1)
   [void]$sbP.Append(" C $c1x,$c1y $c2x,$c2y $($p2[0]),$($p2[1])")
  }
  return $sbP.ToString()
 }
 $hObj = $j.hourly; $hTimes = @($hObj.time)
 function HArr($prop){ $p=$hObj.PSObject.Properties[$prop]; if($p){return @($p.Value)}else{return @()} }
 $hsd0 = HArr 'snow_depth_gfs_seamless'; $hsd1 = HArr 'snow_depth_ecmwf_ifs025'
 $sd0 = New-Object object[] $ds.Count; $sd1 = New-Object object[] $ds.Count
 for($di=0; $di -lt $ds.Count; $di++){
  $dayStr = [string]$ds.GetValue($di); $m0 = $null; $m1 = $null
  for($hi=0; $hi -lt $hTimes.Count; $hi++){
   if(([string]$hTimes[$hi]).StartsWith($dayStr)){
    if($hi -lt $hsd0.Count -and $null -ne $hsd0[$hi]){ $v0=[math]::Round([double]$hsd0[$hi]*100.0,1); if($null -eq $m0 -or $v0 -gt $m0){$m0=$v0} }
    if($hi -lt $hsd1.Count -and $null -ne $hsd1[$hi]){ $v1=[math]::Round([double]$hsd1[$hi]*100.0,1); if($null -eq $m1 -or $v1 -gt $m1){$m1=$v1} }
   }
  }
  $sd0[$di] = $m0; $sd1[$di] = $m1
 }
 $W=1120;$H=175;$L=42;$R=42;$T=14;$B=28;$pw=$W-$L-$R;$ph=$H-$T-$B
 $cnt=[math]::Max(1,($ds.Count-1));$hw=[math]::Max(10,[math]::Round($pw/$cnt,1))
 $tAll=@($tx0+$tx1+$tx2+$tn0+$tn1+$tn2)|?{$null -ne $_}
 $tMin=[math]::Floor((($tAll|measure -Min).Minimum)/2)*2
 $tMax=[math]::Ceiling((($tAll|measure -Max).Maximum)/2)*2
 if($tMax -le $tMin){$tMax=$tMin+2}
 $rAll=@($r0+$r1+$r2)|?{$null -ne $_};$rMax=[math]::Max(10,[math]::Ceiling((($rAll|measure -Max).Maximum)/5)*5)
 $sAll=@($s0+$s1+$s2+$sd0+$sd1)|?{$null -ne $_};$sMax=[math]::Max(5,[math]::Ceiling((($sAll|measure -Max).Maximum)/2)*2)
 $gT=[Text.StringBuilder]::new();$gR=[Text.StringBuilder]::new();$gS=[Text.StringBuilder]::new();$gB=[Text.StringBuilder]::new();$gC=[Text.StringBuilder]::new();$gSo=[Text.StringBuilder]::new()
 $sSvg="<svg viewBox='0 0 $W $H' style='width:100%;max-width:${W}px;background:#fff;border:1px solid #dce3ec'>"
 [void]$gT.Append($sSvg);[void]$gR.Append($sSvg);[void]$gS.Append($sSvg);[void]$gB.Append($sSvg);[void]$gC.Append($sSvg);[void]$gSo.Append($sSvg)
 for($v=$tMin;$v -le $tMax;$v+=2){$y=[math]::Round($T+$ph-(($v-$tMin)/($tMax-$tMin)*$ph),1);$st=if($v -eq 0){"stroke='#2b6cb0' stroke-dasharray='4,3'"}else{"stroke='#edf2f7'"};[void]$gT.Append("<line x1='$L' y1='$y' x2='$($W-$R)' y2='$y' $st/><text x='$($L-4)' y='$($y+3)' font-size='10' text-anchor='end'>$v&deg;</text>")}
 for($v=0;$v -le $rMax;$v+=5){$y=[math]::Round($T+$ph-($v/$rMax*$ph),1);[void]$gR.Append("<line x1='$L' y1='$y' x2='$($W-$R)' y2='$y' stroke='#edf2f7'/><text x='$($L-4)' y='$($y+3)' font-size='10' text-anchor='end'>$v mm</text>")}; foreach($v in 0,50,100){$y=[math]::Round($T+$ph-($v/100*$ph),1);[void]$gR.Append("<text x='$($W-$R+4)' y='$($y+3)' font-size='9.5' fill='#7c3aed'>$v%</text>")}
 $sStep=[math]::Max(1,[math]::Ceiling($sMax/4))
 for($v=0;$v -le $sMax;$v+=$sStep){$y=[math]::Round($T+$ph-($v/$sMax*$ph),1);[void]$gS.Append("<line x1='$L' y1='$y' x2='$($W-$R)' y2='$y' stroke='#edf2f7'/><text x='$($L-4)' y='$($y+3)' font-size='10' text-anchor='end'>$v cm</text>")}
 foreach($v in 0,10,20,30,40,50){$y=[math]::Round($T+$ph-($v/50*$ph),1);[void]$gB.Append("<line x1='$L' y1='$y' x2='$($W-$R)' y2='$y' stroke='#edf2f7'/><text x='$($L-4)' y='$($y+3)' font-size='10' text-anchor='end'>$v km/h</text>")}
 foreach($v in 0,25,50,75,100){$y=[math]::Round($T+$ph-($v/100*$ph),1);[void]$gC.Append("<line x1='$L' y1='$y' x2='$($W-$R)' y2='$y' stroke='#edf2f7'/><text x='$($L-4)' y='$($y+3)' font-size='10' text-anchor='end'>$v%</text>")}; foreach($v in 0,1,2,3,4,5){$y=[math]::Round($T+$ph-($v/5*$ph),1);[void]$gSo.Append("<line x1='$L' y1='$y' x2='$($W-$R)' y2='$y' stroke='#edf2f7'/><text x='$($L-4)' y='$($y+3)' font-size='10' text-anchor='end'>$v</text>")}
$mosMap=@{}; try { $mJ=(& python3 mosmix_12d.py 'L409'); if($mJ){ $mosObj=$mJ|ConvertFrom-Json; foreach($pr in $mosObj.PSObject.Properties){ $mosMap[$pr.Name]=$pr.Value } } } catch {}
 $px0='';$pxM='';$pnM='';$prM='';$pbM='';$pcM='';$psoM='';$px1='';$px2='';$pn0='';$pn1='';$pn2='';$pr0='';$pr1='';$pr2='';$pppAvg='';$ps0='';$ps1='';$ps2='';$psd0='';$psd1='';$pb0='';$pb1='';$pb2='';$pc0='';$pc1='';$pc2='';$pso0='';$pso1='';$pso2='';$txHi='';$txLo='';$tnHi='';$tnLo='';$ptxAvg='';$ptnAvg=''
 $hvT=[Text.StringBuilder]::new();$hvR=[Text.StringBuilder]::new();$hvS=[Text.StringBuilder]::new();$hvB=[Text.StringBuilder]::new();$hvC=[Text.StringBuilder]::new();$hvSo=[Text.StringBuilder]::new()
 for($i=0;$i -lt $ds.Count;$i++){
  $dt=[datetime]::Parse($ds.GetValue($i))
  $rL=@((At $r0 $i),(At $r1 $i),(At $r2 $i))|?{$null -ne $_}; $rM=if($rL.Count -gt 0){($rL|measure -Average).Average}else{0}
  $sL=@((At $s0 $i),(At $s1 $i),(At $s2 $i))|?{$null -ne $_}; $sM=if($sL.Count -gt 0){($sL|measure -Average).Average}else{0}
  $bL=@((At $b0 $i),(At $b1 $i),(At $b2 $i))|?{$null -ne $_}; $bM=if($bL.Count -gt 0){($bL|measure -Average).Average}else{0}
  $cL=@((At $c0 $i),(At $c1 $i),(At $c2 $i))|?{$null -ne $_}; $cM=if($cL.Count -gt 0){($cL|measure -Average).Average}else{50}
  $wTxt = if($sM -ge 1.5){'Schneefall'} elseif($sM -ge 0.3 -and $rM -ge 1.0){'Schneeregen'} elseif($sM -ge 0.3){'Leichter Schnee'} elseif($rM -ge 5.0){'Kr&auml;ftiger Regen'} elseif($rM -ge 1.0){'Regen'} elseif($rM -ge 0.3){'Leichter Regen'} elseif($bM -ge 65){'St&uuml;rmisch'} elseif($cM -lt 20){'Sonnig'} elseif($cM -lt 50){'Heiter'} elseif($cM -lt 80){'Wolkig'} else{'Bedeckt'}
  $wdVals=@((At $wd0 $i),(At $wd1 $i),(At $wd2 $i))|?{$null -ne $_}
  $wdTxt=if($wdVals.Count -gt 0){$avgDeg=($wdVals|measure -Average).Average; $dirs[[int][math]::Floor((($avgDeg+11.25)%360)/22.5)]}else{'-'}
  $swVals=@((At $sw0 $i),(At $sw1 $i),(At $sw2 $i))|?{$null -ne $_}
  $sunPart = [math]::Max(0.15, (1.0 - $cM/100.0)); $winBoost = 0.5 + 0.5 * [math]::Cos(2 * [math]::PI * ($dt.DayOfYear - 355) / 365); $tiltFak = 1.15 + ($sunPart * (0.20 + 0.65 * $winBoost)); $pvTxt=if($swVals.Count -gt 0){F ((($swVals|measure -Average).Average / 3.6) * 10.42 * $tiltFak)}else{'-'};$gx=[math]::Round($L+($i/$cnt*$pw),1)
  $isWe=($dt.DayOfWeek -eq 'Saturday' -or $dt.DayOfWeek -eq 'Sunday'); $weBg=if($isWe){"<rect x='$([math]::Round($gx-$hw/2,1))' y='$T' width='$hw' height='$ph' fill='#f1f5f9' opacity='0.85'/>"}else{""}; $grid="$weBg<line x1='$gx' y1='$T' x2='$gx' y2='$($H-$B)' stroke='#e2e8f0'/><text x='$gx' y='$($H-15)' font-size='9' font-weight='700' text-anchor='middle' fill='$(if($isWe){'#b91c1c'}else{'#475569'})'>$($dt.ToString('ddd',$de))</text><text x='$gx' y='$($H-4)' font-size='9' text-anchor='middle' fill='#334155'>$($dt.ToString('dd.MM.',$de))</text>"
  [void]$gT.Append($grid);[void]$gR.Append($grid);[void]$gS.Append($grid);[void]$gB.Append($grid);[void]$gC.Append($grid);[void]$gSo.Append($grid)
  $vx0=At $tx0 $i;$vx1=At $tx1 $i;$vx2=At $tx2 $i;$vn0=At $tn0 $i;$vn1=At $tn1 $i;$vn2=At $tn2 $i
  $vr0=At $r0 $i;$vr1=At $r1 $i;$vr2=At $r2 $i;$vs0=At $s0 $i;$vs1=At $s1 $i;$vs2=At $s2 $i;$vb0=At $b0 $i;$vb1=At $b1 $i;$vb2=At $b2 $i
  $wdA=@((At $wd0 $i),(At $wd1 $i),(At $wd2 $i))|?{$null -ne $_}; if($wdA.Count -gt 0){$deg=[math]::Round((($wdA|measure -Average).Average+180)%360,0); [void]$gB.Append('<g transform=''translate('+$gx+','+($T+11)+') rotate('+$deg+')''><path d=''M0,-5 L0,5 M-2.5,2 L0,5 L2.5,2'' stroke=''#0f172a'' stroke-width=''1.3'' fill=''none''/></g>')}; $vc0=At $c0 $i;$vc1=At $c1 $i;$vc2=At $c2 $i
  $vso0=if($null -ne (At $sw0 $i)){[math]::Round((At $sw0 $i)/3.6,2)}else{$null}
  $vso1=if($null -ne (At $sw1 $i)){[math]::Round((At $sw1 $i)/3.6,2)}else{$null}
  $vso2=if($null -ne (At $sw2 $i)){[math]::Round((At $sw2 $i)/3.6,2)}else{$null}
  $txVals=@($vx0,$vx1,$vx2)|?{$null -ne $_}; if($txVals.Count -gt 0){$mHi=($txVals|measure -Max).Maximum;$mLo=($txVals|measure -Min).Minimum;$txHi+="$gx,$([math]::Round($T+$ph-(($mHi-$tMin)/($tMax-$tMin)*$ph),1)) ";$txLo="$gx,$([math]::Round($T+$ph-(($mLo-$tMin)/($tMax-$tMin)*$ph),1)) "+$txLo}
  $tnVals=@($vn0,$vn1,$vn2)|?{$null -ne $_}; if($tnVals.Count -gt 0){$mHi=($tnVals|measure -Max).Maximum;$mLo=($tnVals|measure -Min).Minimum;$tnHi+="$gx,$([math]::Round($T+$ph-(($mHi-$tMin)/($tMax-$tMin)*$ph),1)) ";$tnLo="$gx,$([math]::Round($T+$ph-(($mLo-$tMin)/($tMax-$tMin)*$ph),1)) "+$tnLo}
  $rVals=@($vr0,$vr1,$vr2)|?{$null -ne $_}; if($rVals.Count -gt 0){$rAvg=($rVals|measure -Average).Average; if($rAvg -gt 0){$bhR=[math]::Min($ph,[math]::Round($rAvg/$rMax*$ph,1));$bwR=[math]::Max(12,[math]::Round($hw*0.55,1));[void]$gR.Append("<rect x='$([math]::Round($gx-$bwR/2,1))' y='$([math]::Round($T+$ph-$bhR,1))' width='$bwR' height='$bhR' fill='#93c5fd' opacity='0.45'/>");if($rAvg -ge 0.5){[void]$gR.Append("<text x='$gx' y='$([math]::Max($T+10,[math]::Round($T+$ph-$bhR-2,1)))' font-size='8.5' font-weight='700' text-anchor='middle' fill='#1e40af'>$(F $rAvg)</text>")}}}
  $sVals=@($vs0,$vs1,$vs2)|?{$null -ne $_}; if($sVals.Count -gt 0){$sAvg=($sVals|measure -Average).Average; if($sAvg -gt 0){$bhS=[math]::Min($ph,[math]::Round($sAvg/$sMax*$ph,1));$bwS=[math]::Max(12,[math]::Round($hw*0.55,1));[void]$gS.Append("<rect x='$([math]::Round($gx-$bwS/2,1))' y='$([math]::Round($T+$ph-$bhS,1))' width='$bwS' height='$bhS' fill='#d8b4fe' opacity='0.5'/>");if($sAvg -ge 0.5){[void]$gS.Append("<text x='$gx' y='$([math]::Max($T+10,[math]::Round($T+$ph-$bhS-2,1)))' font-size='8.5' font-weight='700' text-anchor='middle' fill='#6b21a8'>$(F $sAvg)</text>")}}}
  if($txVals.Count -gt 0){$txAvg=($txVals|measure -Average).Average; $ptxAvg+="$gx,$([math]::Round($T+$ph-(($txAvg-$tMin)/($tMax-$tMin)*$ph),1)) "}
  if($tnVals.Count -gt 0){$tnAvg=($tnVals|measure -Average).Average; $ptnAvg+="$gx,$([math]::Round($T+$ph-(($tnAvg-$tMin)/($tMax-$tMin)*$ph),1)) "}
  $bVals=@($vb0,$vb1,$vb2)|?{$null -ne $_}; if($bVals.Count -gt 0){$bAvg=($bVals|measure -Average).Average; if($bAvg -gt 0){$bhB=[math]::Min($ph,[math]::Round([math]::Min(50,$bAvg)/50*$ph,1));$bwB=[math]::Max(12,[math]::Round($hw*0.55,1));[void]$gB.Append("<rect x='$([math]::Round($gx-$bwB/2,1))' y='$([math]::Round($T+$ph-$bhB,1))' width='$bwB' height='$bhB' fill='#fdba74' opacity='0.45'/><text x='$gx' y='$([math]::Max($T+10,[math]::Round($T+$ph-$bhB-2,1)))' font-size='8.5' font-weight='700' text-anchor='middle' fill='#9a3412'>$(F $bAvg 0)</text>")}}
  $soVals=@($vso0,$vso1,$vso2)|?{$null -ne $_}; if($soVals.Count -gt 0){$soAvg=($soVals|measure -Average).Average; if($soAvg -gt 0){$bhSo=[math]::Min($ph,[math]::Round([math]::Min(5,$soAvg)/5*$ph,1));$bwSo=[math]::Max(12,[math]::Round($hw*0.55,1));[void]$gSo.Append("<rect x='$([math]::Round($gx-$bwSo/2,1))' y='$([math]::Round($T+$ph-$bhSo,1))' width='$bwSo' height='$bhSo' fill='#fde047' opacity='0.55'/>");if($soAvg -ge 0.2){[void]$gSo.Append("<text x='$gx' y='$([math]::Max($T+10,[math]::Round($T+$ph-$bhSo-2,1)))' font-size='8.5' font-weight='700' text-anchor='middle' fill='#854d0e'>$(F $soAvg)</text>")}}}
  $cVals=@($vc0,$vc1,$vc2)|?{$null -ne $_}; if($cVals.Count -gt 0){$cAvg=($cVals|measure -Average).Average; if($cAvg -gt 0){$bhC=[math]::Min($ph,[math]::Round([math]::Min(100,$cAvg)/100*$ph,1));$bwC=[math]::Max(12,[math]::Round($hw*0.55,1));[void]$gC.Append("<rect x='$([math]::Round($gx-$bwC/2,1))' y='$([math]::Round($T+$ph-$bhC,1))' width='$bwC' height='$bhC' fill='#cbd5e1' opacity='0.5'/><text x='$gx' y='$([math]::Max($T+10,[math]::Round($T+$ph-$bhC-2,1)))' font-size='8.5' font-weight='700' text-anchor='middle' fill='#334155'>$(F $cAvg 0)</text>")}}
  if($null -ne $vx0){$px0+="$gx,$([math]::Round($T+$ph-(($vx0-$tMin)/($tMax-$tMin)*$ph),1)) "}
  $dkM=$dt.ToString('yyyy-MM-dd'); if($i -lt 12 -and $mosMap.ContainsKey($dkM)){
   $mv=$mosMap[$dkM]
   $pxM+="$gx,$([math]::Round($T+$ph-(($mv.Tx-$tMin)/($tMax-$tMin)*$ph),1)) "
   $pnM+="$gx,$([math]::Round($T+$ph-(($mv.Tn-$tMin)/($tMax-$tMin)*$ph),1)) "
   $prM+="$gx,$([math]::Round($T+$ph-([math]::Min($rMax,$mv.Rr)/$rMax*$ph),1)) "
   $pbM+="$gx,$([math]::Round($T+$ph-([math]::Min(50,$mv.Fx)/50*$ph),1)) "
   $pcM+="$gx,$([math]::Round($T+$ph-([math]::Min(100,$mv.N)/100*$ph),1)) "
   $psoM+="$gx,$([math]::Round($T+$ph-([math]::Min(5,$mv.Rad)/5*$ph),1)) "
  }
  if($null -ne $vx1){$px1+="$gx,$([math]::Round($T+$ph-(($vx1-$tMin)/($tMax-$tMin)*$ph),1)) "}
  if($null -ne $vx2){$px2+="$gx,$([math]::Round($T+$ph-(($vx2-$tMin)/($tMax-$tMin)*$ph),1)) "}
  if($null -ne $vn0){$pn0+="$gx,$([math]::Round($T+$ph-(($vn0-$tMin)/($tMax-$tMin)*$ph),1)) "}
  if($null -ne $vn1){$pn1+="$gx,$([math]::Round($T+$ph-(($vn1-$tMin)/($tMax-$tMin)*$ph),1)) "}
  if($null -ne $vn2){$pn2+="$gx,$([math]::Round($T+$ph-(($vn2-$tMin)/($tMax-$tMin)*$ph),1)) "}
  if($null -ne $vr0){$pr0+="$gx,$([math]::Round($T+$ph-([math]::Min($rMax,$vr0)/$rMax*$ph),1)) "}
  if($null -ne $vr1){$pr1+="$gx,$([math]::Round($T+$ph-([math]::Min($rMax,$vr1)/$rMax*$ph),1)) "}
  if($null -ne $vr2){$pr2+="$gx,$([math]::Round($T+$ph-([math]::Min($rMax,$vr2)/$rMax*$ph),1)) "}
  if($null -ne $vs0){$ps0+="$gx,$([math]::Round($T+$ph-([math]::Min($sMax,$vs0)/$sMax*$ph),1)) "}
  if($null -ne $vs1){$ps1+="$gx,$([math]::Round($T+$ph-([math]::Min($sMax,$vs1)/$sMax*$ph),1)) "}
  if($null -ne $vs2){$ps2+="$gx,$([math]::Round($T+$ph-([math]::Min($sMax,$vs2)/$sMax*$ph),1)) "}
  $vsd0=At $sd0 $i; $vsd1=At $sd1 $i; if($null -ne $vsd0){$psd0+="$gx,$([math]::Round($T+$ph-([math]::Min($sMax,$vsd0)/$sMax*$ph),1)) "}; if($null -ne $vsd1){$psd1+="$gx,$([math]::Round($T+$ph-([math]::Min($sMax,$vsd1)/$sMax*$ph),1)) "}
  if($null -ne $vb0){$pb0+="$gx,$([math]::Round($T+$ph-([math]::Min(50,$vb0)/50*$ph),1)) "}
  if($null -ne $vb1){$pb1+="$gx,$([math]::Round($T+$ph-([math]::Min(50,$vb1)/50*$ph),1)) "}
  if($null -ne $vb2){$pb2+="$gx,$([math]::Round($T+$ph-([math]::Min(50,$vb2)/50*$ph),1)) "}
  if($null -ne $vc0){$pc0+="$gx,$([math]::Round($T+$ph-([math]::Min(100,$vc0)/100*$ph),1)) "}
  if($null -ne $vc1){$pc1+="$gx,$([math]::Round($T+$ph-([math]::Min(100,$vc1)/100*$ph),1)) "}
  if($null -ne $vc2){$pc2+="$gx,$([math]::Round($T+$ph-([math]::Min(100,$vc2)/100*$ph),1)) "}; if($null -ne $vso0){$pso0+="$gx,$([math]::Round($T+$ph-([math]::Min(5,$vso0)/5*$ph),1)) "}; if($null -ne $vso1){$pso1+="$gx,$([math]::Round($T+$ph-([math]::Min(5,$vso1)/5*$ph),1)) "}; if($null -ne $vso2){$pso2+="$gx,$([math]::Round($T+$ph-([math]::Min(5,$vso2)/5*$ph),1)) "}
  $ppVals=@((At $pp0 $i),(At $pp1 $i),(At $pp2 $i))|?{$null -ne $_}; $ppM=if($ppVals.Count -gt 0){[math]::Round(($ppVals|measure -Average).Average,0)}else{$null}
  if($null -ne $ppM){$pppAvg+="$gx,$([math]::Round($T+$ph-([math]::Min(100,$ppM)/100*$ph),1)) "}
  $ppTxt=if($null -ne $ppM){"$ppM%"}else{"-"}
  $tip="$($dt.ToString('ddd dd.MM.',$de)) | Max: $(F $vx0)/$(F $vx1)/$(F $vx2)° | Min: $(F $vn0)/$(F $vn1)/$(F $vn2)° | Regen: $(F $vr0)/$(F $vr1)/$(F $vr2)mm | Schnee: $(F $vs0)/$(F $vs1)/$(F $vs2)cm (Decke $(F $vsd0)/$(F $vsd1)cm) | Regen-%: $ppTxt | Strahlung: $(F $vso0)/$(F $vso1)/$(F $vso2) kWh/m2 | Wolken: $(F $vc0 0)/$(F $vc1 0)/$(F $vc2 0)%"
  $js="showTip16($gx,'$tip',$W)"
  $rect="<rect x='$([math]::Round($gx-$hw/2,1))' y='$T' width='$hw' height='$ph' fill='transparent' pointer-events='all' onmouseover=`"$js`"/>"
  [void]$hvT.Append($rect);[void]$hvR.Append($rect);[void]$hvS.Append($rect);[void]$hvB.Append($rect);[void]$hvC.Append($rect);[void]$hvSo.Append($rect)
 }


 $cl="<line class='cl' x1='0' y1='$T' x2='0' y2='$($H-$B)' stroke='#0f172a' stroke-dasharray='3,2' style='display:none;pointer-events:none'/>"
 [void]$gT.Append("<polygon fill='#fca5a5' opacity='.25' points='$txHi$txLo'/><polygon fill='#93c5fd' opacity='.28' points='$tnHi$tnLo'/><path fill='none' stroke='#16a34a' stroke-width='2' d='$(SmoothPath $px2)'/><path fill='none' stroke='#2563eb' stroke-width='2' d='$(SmoothPath $px1)'/><path fill='none' stroke='#dc2626' stroke-width='2' d='$(SmoothPath $px0)'/><path fill='none' stroke='#9333ea' stroke-width='2.3' d='$(SmoothPath $pxM)'/><path fill='none' stroke='#16a34a' stroke-width='1.5' stroke-dasharray='4,2' d='$(SmoothPath $pn2)'/><path fill='none' stroke='#2563eb' stroke-width='1.5' stroke-dasharray='4,2' d='$(SmoothPath $pn1)'/><path fill='none' stroke='#dc2626' stroke-width='1.5' stroke-dasharray='4,2' d='$(SmoothPath $pn0)'/><path fill='none' stroke='#9333ea' stroke-width='1.8' stroke-dasharray='4,2' d='$(SmoothPath $pnM)'/><path fill='none' stroke='#7f1d1d' stroke-width='2.2' d='$(SmoothPath $ptxAvg)'/><path fill='none' stroke='#1e3a8a' stroke-width='2.2' stroke-dasharray='4,2' d='$(SmoothPath $ptnAvg)'/>$cl<g class='tt16' style='display:none;pointer-events:none'><rect x='0' y='16' width='235' height='116' rx='6' fill='#ffffff' fill-opacity='0.94' stroke='#1e3a8a' stroke-width='1.2'/><text class='tt16_0' x='8' y='33' font-size='11.5' font-weight='700' fill='#1e3a8a'></text><text class='tt16_1' x='8' y='49' font-size='10.5' fill='#0f172a'></text><text class='tt16_2' x='8' y='64' font-size='10.5' fill='#0f172a'></text><text class='tt16_3' x='8' y='79' font-size='10.5' fill='#0f172a'></text><text class='tt16_4' x='8' y='94' font-size='10.5' fill='#0f172a'></text><text class='tt16_5' x='8' y='109' font-size='10.5' fill='#0f172a'></text><text class='tt16_6' x='8' y='124' font-size='10.5' fill='#0f172a'></text></g>$($hvT.ToString())</svg>")
 [void]$gR.Append("<path fill='none' stroke='#16a34a' stroke-width='2' d='$(SmoothPath $pr2)'/><path fill='none' stroke='#2563eb' stroke-width='2' d='$(SmoothPath $pr1)'/><path fill='none' stroke='#dc2626' stroke-width='2' d='$(SmoothPath $pr0)'/><path fill='none' stroke='#9333ea' stroke-width='2.3' d='$(SmoothPath $prM)'/><path fill='none' stroke='#7c3aed' stroke-width='1.8' stroke-dasharray='4,2' d='$(SmoothPath $pppAvg)'/>$cl<g class='tt16' style='display:none;pointer-events:none'><rect x='0' y='16' width='235' height='116' rx='6' fill='#ffffff' fill-opacity='0.94' stroke='#1e3a8a' stroke-width='1.2'/><text class='tt16_0' x='8' y='33' font-size='11.5' font-weight='700' fill='#1e3a8a'></text><text class='tt16_1' x='8' y='49' font-size='10.5' fill='#0f172a'></text><text class='tt16_2' x='8' y='64' font-size='10.5' fill='#0f172a'></text><text class='tt16_3' x='8' y='79' font-size='10.5' fill='#0f172a'></text><text class='tt16_4' x='8' y='94' font-size='10.5' fill='#0f172a'></text><text class='tt16_5' x='8' y='109' font-size='10.5' fill='#0f172a'></text><text class='tt16_6' x='8' y='124' font-size='10.5' fill='#0f172a'></text></g>$($hvR.ToString())</svg>")
 [void]$gS.Append("<path fill='none' stroke='#16a34a' stroke-width='2' d='$(SmoothPath $ps2)'/><path fill='none' stroke='#2563eb' stroke-width='2' d='$(SmoothPath $ps1)'/><path fill='none' stroke='#dc2626' stroke-width='2' d='$(SmoothPath $ps0)'/><path fill='none' stroke='#2563eb' stroke-width='1.6' stroke-dasharray='4,3' d='$(SmoothPath $psd1)'/><path fill='none' stroke='#dc2626' stroke-width='1.6' stroke-dasharray='4,3' d='$(SmoothPath $psd0)'/>$cl<g class='tt16' style='display:none;pointer-events:none'><rect x='0' y='16' width='235' height='116' rx='6' fill='#ffffff' fill-opacity='0.94' stroke='#1e3a8a' stroke-width='1.2'/><text class='tt16_0' x='8' y='33' font-size='11.5' font-weight='700' fill='#1e3a8a'></text><text class='tt16_1' x='8' y='49' font-size='10.5' fill='#0f172a'></text><text class='tt16_2' x='8' y='64' font-size='10.5' fill='#0f172a'></text><text class='tt16_3' x='8' y='79' font-size='10.5' fill='#0f172a'></text><text class='tt16_4' x='8' y='94' font-size='10.5' fill='#0f172a'></text><text class='tt16_5' x='8' y='109' font-size='10.5' fill='#0f172a'></text><text class='tt16_6' x='8' y='124' font-size='10.5' fill='#0f172a'></text></g>$($hvS.ToString())</svg>")
 [void]$gB.Append("<path fill='none' stroke='#16a34a' stroke-width='2' d='$(SmoothPath $pb2)'/><path fill='none' stroke='#2563eb' stroke-width='2' d='$(SmoothPath $pb1)'/><path fill='none' stroke='#dc2626' stroke-width='2' d='$(SmoothPath $pb0)'/><path fill='none' stroke='#9333ea' stroke-width='2.3' d='$(SmoothPath $pbM)'/>$cl<g class='tt16' style='display:none;pointer-events:none'><rect x='0' y='16' width='235' height='116' rx='6' fill='#ffffff' fill-opacity='0.94' stroke='#1e3a8a' stroke-width='1.2'/><text class='tt16_0' x='8' y='33' font-size='11.5' font-weight='700' fill='#1e3a8a'></text><text class='tt16_1' x='8' y='49' font-size='10.5' fill='#0f172a'></text><text class='tt16_2' x='8' y='64' font-size='10.5' fill='#0f172a'></text><text class='tt16_3' x='8' y='79' font-size='10.5' fill='#0f172a'></text><text class='tt16_4' x='8' y='94' font-size='10.5' fill='#0f172a'></text><text class='tt16_5' x='8' y='109' font-size='10.5' fill='#0f172a'></text><text class='tt16_6' x='8' y='124' font-size='10.5' fill='#0f172a'></text></g>$($hvB.ToString())</svg>")
 [void]$gC.Append("<path fill='none' stroke='#16a34a' stroke-width='2' d='$(SmoothPath $pc2)'/><path fill='none' stroke='#2563eb' stroke-width='2' d='$(SmoothPath $pc1)'/><path fill='none' stroke='#dc2626' stroke-width='2' d='$(SmoothPath $pc0)'/><path fill='none' stroke='#9333ea' stroke-width='2.3' d='$(SmoothPath $pcM)'/>$cl<g class='tt16' style='display:none;pointer-events:none'><rect x='0' y='16' width='235' height='116' rx='6' fill='#ffffff' fill-opacity='0.94' stroke='#1e3a8a' stroke-width='1.2'/><text class='tt16_0' x='8' y='33' font-size='11.5' font-weight='700' fill='#1e3a8a'></text><text class='tt16_1' x='8' y='49' font-size='10.5' fill='#0f172a'></text><text class='tt16_2' x='8' y='64' font-size='10.5' fill='#0f172a'></text><text class='tt16_3' x='8' y='79' font-size='10.5' fill='#0f172a'></text><text class='tt16_4' x='8' y='94' font-size='10.5' fill='#0f172a'></text><text class='tt16_5' x='8' y='109' font-size='10.5' fill='#0f172a'></text><text class='tt16_6' x='8' y='124' font-size='10.5' fill='#0f172a'></text></g>$($hvC.ToString())</svg>"); [void]$gSo.Append("<path fill='none' stroke='#16a34a' stroke-width='2' d='$(SmoothPath $pso2)'/><path fill='none' stroke='#2563eb' stroke-width='2' d='$(SmoothPath $pso1)'/><path fill='none' stroke='#dc2626' stroke-width='2' d='$(SmoothPath $pso0)'/><path fill='none' stroke='#9333ea' stroke-width='2.3' d='$(SmoothPath $psoM)'/>$cl<g class='tt16' style='display:none;pointer-events:none'><rect x='0' y='16' width='235' height='116' rx='6' fill='#ffffff' fill-opacity='0.94' stroke='#1e3a8a' stroke-width='1.2'/><text class='tt16_0' x='8' y='33' font-size='11.5' font-weight='700' fill='#1e3a8a'></text><text class='tt16_1' x='8' y='49' font-size='10.5' fill='#0f172a'></text><text class='tt16_2' x='8' y='64' font-size='10.5' fill='#0f172a'></text><text class='tt16_3' x='8' y='79' font-size='10.5' fill='#0f172a'></text><text class='tt16_4' x='8' y='94' font-size='10.5' fill='#0f172a'></text><text class='tt16_5' x='8' y='109' font-size='10.5' fill='#0f172a'></text><text class='tt16_6' x='8' y='124' font-size='10.5' fill='#0f172a'></text></g>$($hvSo.ToString())</svg>")
 $sb=[Text.StringBuilder]::new();$now=(Get-Date).ToString('dd.MM.yyyy HH:mm')
 $css='body{font-family:Segoe UI,Arial;margin:16px;background:#f4f6f9}h3{margin:10px 0 4px;color:#1e3a8a}'+
  'table{border-collapse:collapse;background:#fff;font-size:12.5px;margin-top:8px}'+
  'th{background:#1e4e8c;color:#fff;padding:6px 8px;text-align:right;border-left:1px solid #3b6cb0}'+
  'th:first-child,td.t{text-align:left;border-left:none}td{padding:5px 8px;text-align:right;border-bottom:1px solid #e5e9f0;border-left:1px solid #f1f5f9}'+
  'td.t{font-weight:600;white-space:nowrap}tr:nth-child(even){background:#f9fbfd}'+
  '.ch{color:#b91c1c;font-weight:600}.d2{color:#1d4ed8;font-weight:600}.ec{color:#15803d;font-weight:600}'
 [void]$sb.AppendLine("<!DOCTYPE html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width, initial-scale=1'><style>@media(max-width:950px){body{margin:8px;font-size:14px}h2{font-size:18px}h3,h4{font-size:15px}svg{min-width:960px!important;max-width:none!important}.scr{overflow-x:auto;-webkit-overflow-scrolling:touch;border:1px solid #cbd5e1;margin-bottom:8px}.scr svg{border:none!important}table{font-size:13px!important;display:block;overflow-x:auto;white-space:nowrap}#hv,#hv36{font-size:13.5px!important;padding:8px!important}}</style><style>$css</style></head><body>"+
  "<h2>16-Tage-Trendvergleich $name</h2><p>Abgerufen: $now Uhr (MEZ) &nbsp;|&nbsp; <b>L&auml;ufe:</b> GFS $rGfs &bull; IFS $rIfs &bull; AIFS $rAifs Uhr &nbsp;|&nbsp; "+
  "<b style='color:#dc2626'>&#9473; NOAA GFS (16 Tage)</b> &nbsp; "+
  "<b style='color:#2563eb'>&#9473; ECMWF IFS (15 Tage)</b> &nbsp; "+
  "<b style='color:#16a34a'>&#9473; ECMWF AIFS KI (15 Tage)</b> &nbsp; <b style='color:#9333ea'>&#9473; DWD MOSMIX (bis 12 Tage)</b> &nbsp; (gestrichelt = Min-Temp. &bull; Balken / dunkle Linie = 3-Modelle-Mittel)</p>"+
  "<div style='margin:4px 0 4px'><button type='button' onclick='togBox16(this)' style='margin-right:10px;padding:3px 9px;border:1px solid #93c5fd;background:#fff;color:#1e3a8a;border-radius:5px;font-weight:700;font-size:12px;cursor:pointer'>K&auml;stchen: AN</button></div><div id='hv' style='position:sticky;left:0;white-space:normal;position:sticky;top:0;left:0;z-index:10;white-space:normal;font-size:12.5px;font-weight:600;color:#1e3a8a;background:#eff6ff;padding:6px 10px;border:1px solid #bfdbfe;margin-bottom:6px;max-width:1100px'>Maus &uuml;ber eine Grafik bewegen (Reihenfolge: GFS / IFS / AIFS)...</div>"+
  "<h3>Tages-Max &amp; Min (&deg;C)</h3>$($gT.ToString())"+
  "<h3>Tagessumme Niederschlag inkl. Schnee (mm) &amp; Wahrscheinlichkeit (%)</h3>$($gR.ToString())"+
  "<h3>Neuschnee &amp; Gesamtschneedecke (cm, gestrichelt = Schneedecke inkl. Abtauen)</h3>$($gS.ToString())"+
  "<h3>Max. Mittelwind (km/h)</h3>$($gB.ToString())"+
  "<h3>Globalstrahlung (kWh/m&sup2; pro Tag)</h3>$($gSo.ToString())"+ "<h3>Bew&ouml;lkung Tagesmittel (% &bull; 0% = sonnig, 100% = bedeckt)</h3>$($gC.ToString())"+
  "<h3>16-Tage-Tabelle im Vergleich</h3><table><thead>"+
  "<tr><th rowspan='2'>Tag</th><th rowspan='2' style='text-align:left'>Wetter</th><th rowspan='2'>Wind</th><th colspan='3'>Min (&deg;C)</th><th colspan='3'>Max (&deg;C)</th><th colspan='3'>Niederschlag (mm)</th><th colspan='3'>Neuschnee (cm)</th><th colspan='2'>Schneedecke (cm)</th><th colspan='3'>Max Wind (km/h)</th><th colspan='3'>Sonne (h)</th><th colspan='3'>Wolken (%)</th><th rowspan='2'>PV (kWh)</th></tr><tr><th>GFS</th><th>IFS</th><th>AI</th><th>GFS</th><th>IFS</th><th>AI</th><th>GFS</th><th>IFS</th><th>AI</th><th>GFS</th><th>IFS</th><th>AI</th><th>GFS</th><th>IFS</th><th>GFS</th><th>IFS</th><th>AI</th><th>GFS</th><th>IFS</th><th>AI</th><th>GFS</th><th>IFS</th><th>AI</th></tr></thead><tbody>")
 for($i=0;$i -lt $ds.Count;$i++){
  $dt=[datetime]::Parse($ds.GetValue($i))
  $rL=@((At $r0 $i),(At $r1 $i),(At $r2 $i))|?{$null -ne $_}; $rM=if($rL.Count -gt 0){($rL|measure -Average).Average}else{0}
  $sL=@((At $s0 $i),(At $s1 $i),(At $s2 $i))|?{$null -ne $_}; $sM=if($sL.Count -gt 0){($sL|measure -Average).Average}else{0}
  $bL=@((At $b0 $i),(At $b1 $i),(At $b2 $i))|?{$null -ne $_}; $bM=if($bL.Count -gt 0){($bL|measure -Average).Average}else{0}
  $cL=@((At $c0 $i),(At $c1 $i),(At $c2 $i))|?{$null -ne $_}; $cM=if($cL.Count -gt 0){($cL|measure -Average).Average}else{50}
  $wTxt = if($sM -ge 1.5){'Schneefall'} elseif($sM -ge 0.3 -and $rM -ge 1.0){'Schneeregen'} elseif($sM -ge 0.3){'Leichter Schnee'} elseif($rM -ge 5.0){'Kr&auml;ftiger Regen'} elseif($rM -ge 1.0){'Regen'} elseif($rM -ge 0.3){'Leichter Regen'} elseif($bM -ge 65){'St&uuml;rmisch'} elseif($cM -lt 20){'Sonnig'} elseif($cM -lt 50){'Heiter'} elseif($cM -lt 80){'Wolkig'} else{'Bedeckt'}
  $wdVals=@((At $wd0 $i),(At $wd1 $i),(At $wd2 $i))|?{$null -ne $_}
  $wdTxt=if($wdVals.Count -gt 0){$avgDeg=($wdVals|measure -Average).Average; $dirs[[int][math]::Floor((($avgDeg+11.25)%360)/22.5)]}else{'-'}
  $swVals=@((At $sw0 $i),(At $sw1 $i),(At $sw2 $i))|?{$null -ne $_}
  $sunPart = [math]::Max(0.15, (1.0 - $cM/100.0)); $winBoost = 0.5 + 0.5 * [math]::Cos(2 * [math]::PI * ($dt.DayOfYear - 355) / 365); $tiltFak = 1.15 + ($sunPart * (0.20 + 0.65 * $winBoost)); $pvTxt=if($swVals.Count -gt 0){F ((($swVals|measure -Average).Average / 3.6) * 10.42 * $tiltFak)}else{'-'}
  [void]$sb.AppendLine("<tr><td class='t'>$($dt.ToString('ddd dd.MM.',$de))</td><td style='text-align:left;white-space:nowrap'>$wTxt</td><td style='font-weight:600;color:#475569'>$wdTxt</td>"+
   "<td class='ch'>$(F (At $tn0 $i))</td><td class='d2'>$(F (At $tn1 $i))</td><td class='ec'>$(F (At $tn2 $i))</td>"+
   "<td class='ch'>$(F (At $tx0 $i))</td><td class='d2'>$(F (At $tx1 $i))</td><td class='ec'>$(F (At $tx2 $i))</td>"+
   "<td class='ch'>$(F (At $r0 $i))</td><td class='d2'>$(F (At $r1 $i))</td><td class='ec'>$(F (At $r2 $i))</td>"+
   "<td class='ch'>$(F (At $s0 $i))</td><td class='d2'>$(F (At $s1 $i))</td><td class='ec'>$(F (At $s2 $i))</td><td class='ch' style='background:#f8fafc'>$(F (At $sd0 $i))</td><td class='d2' style='background:#f8fafc'>$(F (At $sd1 $i))</td>"+
   "<td class='ch'>$(F (At $b0 $i) 0)</td><td class='d2'>$(F (At $b1 $i) 0)</td><td class='ec'>$(F (At $b2 $i) 0)</td>"+
   "<td class='ch'>$(if($null -ne (At $so0 $i)){F ((At $so0 $i)/3600)}else{''})</td><td class='d2'>$(if($null -ne (At $so1 $i)){F ((At $so1 $i)/3600)}else{''})</td><td class='ec'>$(if($null -ne (At $so2 $i)){F ((At $so2 $i)/3600)}else{''})</td>"+ "<td class='ch'>$(F (At $c0 $i) 0)</td><td class='d2'>$(F (At $c1 $i) 0)</td><td class='ec'>$(F (At $c2 $i) 0)</td><td style='font-weight:700;color:#b45309'>$pvTxt</td></tr>")
 }
 [void]$sb.AppendLine("</tbody></table><script>var showBox16=true;function togBox16(b){showBox16=!showBox16;b.textContent=showBox16?'K\u00e4stchen: AN':'K\u00e4stchen: AUS';if(!showBox16)document.querySelectorAll('.tt16').forEach(function(g){g.style.display='none';});}function showTip16(gx,txt,maxW){var d=document.createElement('textarea');d.innerHTML=txt;var cl=d.value;document.getElementById('hv').textContent=cl;document.querySelectorAll('.cl').forEach(function(e){e.setAttribute('x1',gx);e.setAttribute('x2',gx);e.style.display='inline'});var p=cl.split(' | '),bx=(gx>(maxW-305)?gx-295:gx+50);document.querySelectorAll('.tt16').forEach(function(g){g.setAttribute('transform','translate('+bx+',0)');g.style.display=showBox16?'inline':'none';for(var k=0;k<7;k++){var el=g.querySelector('.tt16_'+k);if(el)el.textContent=p[k]||'';}});}</script></body></html>")
 [IO.File]::WriteAllText($out,$sb.ToString(),[Text.Encoding]::UTF8);# no-browser
} catch { Write-Host "FEHLER: $_" -ForegroundColor Red; exit 1 }
