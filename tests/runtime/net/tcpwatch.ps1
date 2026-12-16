# مراقبُ اتّصالات شجرة عمليّات محراب المقيس [NET-PROBE]: عيّنةٌ كلَّ دورة (نصفُ ثانيةٍ نومًا، وزمنُ الاستعلام فوقها؛
# يُكتب أطولُها مع END) لكلّ اتّصالِ TCP قائمٍ من عمليّات الحزمة أو نسلها (npm وtsserver وأخواتهما). ما بدأ وانتهى بين
# عيّنتين لا يُرى، ولا UDP (‏DNS وQUIC)، ولا ما تحمله خدماتُ النظام خارجَ الشجرة.
#
# يبدأ **قبل** التطبيق ويكتب READY، فلا تفوته ثواني الإقلاع. العمليّاتُ: ما وُلد بعد بدئه ومسارُه تحت AppDir، ونسلُها.
# والعضويّةُ لاصقة (رقمٌ + وقتُ ولادة): ابنٌ مات أبوه الوسيط (‏cmd /c لـnpm) يبقى مراقَبًا. وعند ملفّ الإيقاف يقتل ما بقي
# حيًّا منها — ‏taskkill /T لا يبلغ اليتامى — ثمّ يكتب END. فمحرابٌ تفتحه بيدك من مجلّد الحزمة نفسِه أثناء التشغيلة يُغلق معه.
# الخرج: ‏READY · ‏PROC<tab>pid<tab>name cmd · ‏TCP<tab>pid<tab>remote<tab>port<tab>name<tab>local · ‏LISTEN<tab>pid<tab>port<tab>name ·
# ‏WARN<tab>رسالةُ دورةٍ فشلت · ‏END<tab>أطولُ دورةٍ بالميلّي ثانية.
param([string]$AppDir, [string]$Out, [string]$StopFile, [int]$Seconds = 900)
$ErrorActionPreference = 'Continue'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
function Emit([string]$line) { Add-Content -LiteralPath $Out -Encoding UTF8 -Value $line }
$app = (Resolve-Path -LiteralPath $AppDir).Path.TrimEnd('\').ToLower() + '\'
$t0 = Get-Date
$seen = @{}
$members = @{}   # pid ⇐ وقتُ الولادة: لاصقة
$cycleMax = 0
Emit "READY"
while (((Get-Date) - $t0).TotalSeconds -lt $Seconds -and -not (Test-Path -LiteralPath $StopFile)) {
  $c0 = Get-Date
  try {
    $all = @(Get-CimInstance Win32_Process -ErrorAction Stop)
    $byPid = @{}
    foreach ($p in $all) { $byPid[[int]$p.ProcessId] = $p }
    # عضوٌ أُعيد رقمُه لعمليّةٍ أخرى يخرج: الرقمُ وحده لا يكفي. أمّا العضوُ الميّت فيبقى أبًا: ‏cmd /c وسيطٌ عاش بين عيّنتين
    # وولد ابنًا لا يُرى ابنُه إلّا به. وحدُّه: رقمٌ أُعيد بين عيّنتين (نصفُ ثانيةٍ إلى ثانيتين) قد يُلحق غريبًا بالشجرة
    # (فشلٌ كاذب، لا تسرّبٌ خفيّ)، أو يُخرج أبًا قبل أن يُرى ابنُه الذي ليس من مجلّد الحزمة.
    foreach ($id in @($members.Keys)) { if ($byPid.ContainsKey($id) -and $byPid[$id].CreationDate -ne $members[$id]) { $members.Remove($id) } }
    do { $grew = $false
      foreach ($p in $all) {
        $id = [int]$p.ProcessId
        if ($members.ContainsKey($id) -or $p.CreationDate -lt $t0) { continue }
        $pp = [int]$p.ParentProcessId
        $own = $p.ExecutablePath -and $p.ExecutablePath.ToLower().StartsWith($app)
        # ابنٌ بعد أبيه وحده: ويندوز يعيد أرقامَ العمليّات، فرقمُ أبٍ مات قد يحمله عضو.
        $child = $members.ContainsKey($pp) -and $p.CreationDate -ge $members[$pp]
        if ($own -or $child) { $members[$id] = $p.CreationDate; $grew = $true
          $cl = "$($p.CommandLine)"; Emit ("PROC`t{0}`t{1} {2}" -f $id, $p.Name, $cl.Substring(0, [Math]::Min(160, $cl.Length))) }
      }
    } while ($grew)
    if ($members.Count) {
      # ‏Stop داخلَ try: استعلامٌ فشل يُكتب WARN ويُحكم عليه، لا يُقرأ «لا اتّصالات».
      foreach ($c in @(Get-NetTCPConnection -ErrorAction Stop | Where-Object { $members.ContainsKey([int]$_.OwningProcess) })) {
        $name = if ($byPid.ContainsKey([int]$c.OwningProcess)) { $byPid[[int]$c.OwningProcess].Name } else { '?' }
        if ($c.State -eq 'Listen') { $key = "L|$($c.OwningProcess)|$($c.LocalPort)"
          if (-not $seen.ContainsKey($key)) { $seen[$key] = 1; Emit ("LISTEN`t{0}`t{1}`t{2}" -f $c.OwningProcess, $c.LocalPort, $name) } }
        else { $key = "T|$($c.OwningProcess)|$($c.RemoteAddress)|$($c.RemotePort)"
          if (-not $seen.ContainsKey($key)) { $seen[$key] = 1; Emit ("TCP`t{0}`t{1}`t{2}`t{3}`t{4}" -f $c.OwningProcess, $c.RemoteAddress, $c.RemotePort, $name, $c.LocalPort) } }
      }
    }
  } catch { Emit ("WARN`t" + $_.Exception.Message) }
  $ms = [int]((Get-Date) - $c0).TotalMilliseconds
  if ($ms -gt $cycleMax) { $cycleMax = $ms }
  Start-Sleep -Milliseconds 500
}
foreach ($id in @($members.Keys)) {
  $p = Get-CimInstance Win32_Process -Filter "ProcessId=$id" -ErrorAction SilentlyContinue
  if ($p -and $p.CreationDate -eq $members[$id]) { Stop-Process -Id $id -Force -ErrorAction SilentlyContinue }
}
Emit ("END`t{0}" -f ($cycleMax + 500))
