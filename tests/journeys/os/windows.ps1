# يدُ المستخدم وعينُه على ويندوز [UXJ-01]: تصويرٌ ونقرٌ وكتابةٌ من النظام، وتشغيلٌ بمستخدمٍ عاديّ. يناديه desktop.mjs.
param([string]$verb, [string]$a, [string]$b)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
$work = 'C:\ux'; $user = 'uxuser'; $h = "C:\Users\$user"; $cred = "$env:RUNNER_TEMP\uxuser.xml"
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
# يُصرَّف مرّةً: الأفعالُ عشرات، والتصريفُ ثانيتان في كلٍّ منها.
$dll = "$env:RUNNER_TEMP\mihrab-ux.dll"
if (-not (Test-Path $dll)) { Add-Type -Path "$PSScriptRoot\windows.cs" -OutputAssembly $dll }
Add-Type -Path $dll
[void][W]::SetProcessDPIAware()

# أسماءٌ لا يحجبها وسيطُ دالّة: PowerShell لا يفرّق بين $mod و$MOD.
$keyCodes = @{ escape = 27; enter = 13; f4 = 115 }; $modCodes = @{ ctrl = 17; alt = 18 }
function Press($mod, $key) {
  $vk = $keyCodes[$key] ?? [int][char]$key.ToUpper()
  if ($mod) { [W]::Key($modCodes[$mod], 0, 0) }; [W]::Key($vk, 0, 0); [W]::Key($vk, 0, 2); if ($mod) { [W]::Key($modCodes[$mod], 0, 2) }
}
function Shot($file) {
  $r = [System.Windows.Forms.SystemInformation]::VirtualScreen
  $bmp = New-Object System.Drawing.Bitmap $r.Width, $r.Height
  [System.Drawing.Graphics]::FromImage($bmp).CopyFromScreen($r.Location, [System.Drawing.Point]::Empty, $r.Size)
  $bmp.Save($file); "$($r.Width)x$($r.Height)"
}
function Click($x, $y) {
  if (-not [W]::SetCursorPos([int]$x, [int]$y)) { throw 'SetCursorPos' }
  Start-Sleep -Milliseconds 150; [W]::mouse_event(2, 0, 0, 0, [IntPtr]::Zero); Start-Sleep -Milliseconds 60; [W]::mouse_event(4, 0, 0, 0, [IntPtr]::Zero)
}
# البيئةُ تُورَث من حساب المدير مع ‏-Credential، فتُضبط مساراتُ المستخدم في غلاف. وبلا مستخدمٍ عاديٍّ يكتب محرابٌ «مدير» في عنوانه ويطفئ محدِّثَه.
function Start-User($file, $arguments) {
  @('@echo off', 'chcp 65001 >nul', "set USERPROFILE=$h", "set USERNAME=$user", "set HOMEPATH=\Users\$user", "set APPDATA=$h\AppData\Roaming", "set LOCALAPPDATA=$h\AppData\Local",
    "set TEMP=$h\AppData\Local\Temp", "set TMP=$h\AppData\Local\Temp", "cd /d $work", "start `"`" `"$file`" $arguments") | Set-Content "$work\run.cmd" -Encoding utf8NoBOM
  Start-Process cmd.exe "/c $work\run.cmd" -Credential (Import-Clixml $cred) -LoadUserProfile -WorkingDirectory $work -WindowStyle Hidden
}

# العدّاءُ يفتح أحيانًا رسالةَ «ملفّ الترحيل مؤقّت» بعد دقائقَ من إقلاعه، فتأخذ المفاتيحَ وتغطّي الصورة. ليست من محراب ولا من جهاز المستخدم.
Get-Process SystemPropertiesPerformance -ErrorAction SilentlyContinue | Stop-Process -Force

switch ($verb) {
  'shot' { Shot $a }
  'click' { Click $a $b }
  'type' { [W]::Type($a) }
  'key' { Press $a $b }
  'windows' { [W]::List() }
  'controls' { $p = @(Get-Process | Where-Object ProcessName -like "$a*"); if ($p) { [W]::Controls($p.Id -join ',') } }
  # الوسائطُ تصل وأوّلُها فراغ: ما يبدأ بشرطةٍ يقرؤه PowerShell اسمَ وسيطٍ له.
  'run' { Start-User $a $b }
  'close-folders' { (New-Object -ComObject Shell.Application).Windows() | ForEach-Object { $_.Quit() } }
  # نقرةٌ في فراغ شريط الحالة: نافذةٌ فتحها مستخدمٌ آخر قد لا تأخذ تركيزَ ويندوز، فتذهب المفاتيحُ إلى سطح المكتب.
  # وتُفشل إن بقيت غيرَ أماميّة: ‏Alt+F4 على سطح المكتب يفتح نافذةَ إطفاء ويندوز فوق ما بعدها.
  'focus' {
    $p = @(Get-Process $a -ErrorAction SilentlyContinue | Where-Object MainWindowHandle -ne 0)[0]
    if (-not $p) { throw "لا نافذةَ لـ$a" }
    $r = New-Object W+R; [void][W]::GetWindowRect($p.MainWindowHandle, [ref]$r); Click ([int](($r.l + $r.r) / 2)) ($r.b - 20)
    Start-Sleep -Milliseconds 400
    if ([W]::GetForegroundWindow() -ne $p.MainWindowHandle) { throw "النقرةُ لم تجعل نافذةَ $a أماميّة" }
  }
  # ‏Zone.Identifier كما يكتبه المتصفّح على ملفٍّ نزّله، ثمّ «استخراج الكلّ» بالمستكشف نفسِه فتنتقل العلامةُ إلى كلّ ملفّ.
  'unzip-downloaded' {
    Set-Content -LiteralPath $a -Stream Zone.Identifier -Value "[ZoneTransfer]`r`nZoneId=3`r`nHostUrl=https://github.com/" -Encoding ascii
    New-Item -ItemType Directory -Force $b | Out-Null
    $sh = New-Object -ComObject Shell.Application; $sh.NameSpace($b).CopyHere($sh.NameSpace($a).Items(), 16 + 4)
    "zone: $((Get-Content -LiteralPath "$b\Mihrab.exe" -Stream Zone.Identifier -ErrorAction SilentlyContinue) -join ' ')"
  }
  'running' { @(Get-Process $a -ErrorAction SilentlyContinue).Count }
  'stop' { Get-Process $a -ErrorAction SilentlyContinue | Where-Object { $_.Path -like "$h\*" } | Stop-Process -Force }
  'prepare' {
    # عدّاءُ ويندوز 11 (‏windows-11-arm) يُبقي شاشةَ «إعدادات الخصوصيّة» لأوّل دخولٍ فوق سطح المكتب كلِّه، فتأخذ النقرات. ليست من محراب.
    reg add 'HKLM\SOFTWARE\Policies\Microsoft\Windows\OOBE' /v DisablePrivacyExperience /t REG_DWORD /d 1 /f | Out-Null
    Get-Process WWAHost, UserOOBEBroker -ErrorAction SilentlyContinue | ForEach-Object { "closed: $($_.ProcessName)"; Stop-Process $_ -Force }
    # جدارُ الحماية يسأل عن Node الذي يشغّل الرحلات، فتأخذ نافذتُه المفاتيح. ولا يُطفأ السؤالُ كلُّه: سؤالٌ عن محراب يجب أن يُرى.
    New-NetFirewallRule -DisplayName mihrab-ux-node -Direction Inbound -Action Allow -Program $b | Out-Null
    # وبرنامجُ العدّاء نفسُه يشغّل wsl.exe كلَّ نصف دقيقة، فيفتح ويندوز 11 نافذةَ «اضغط أيّ مفتاح لتثبيت WSL»، وتأخذ التركيزَ فتُغلق
    # قوائمُ محراب. يُمنع تشغيلُه عن المديرين وحسابات النظام وحدَها: محرابٌ يعمل بحساب ‎$user‎ العاديّ، ونافذتُه تُفشل `opened` في desktop.mjs.
    if ($env:PROCESSOR_ARCHITECTURE -eq 'ARM64') {
      takeown /f "$env:SystemRoot\System32\wsl.exe" /a | Out-Null
      icacls "$env:SystemRoot\System32\wsl.exe" /deny '*S-1-5-32-544:(X)' '*S-1-5-18:(X)' '*S-1-5-19:(X)' '*S-1-5-20:(X)' | Out-Null
      if ($LASTEXITCODE) { throw 'لم يُمنع wsl.exe عن حسابات العدّاء' }; "wsl: denied"
      Get-Process wsl -ErrorAction SilentlyContinue | Stop-Process -Force
    }
    if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { "explorer: started"; Start-Process explorer.exe; Start-Sleep 8 }
    "resolution: $([W]::Resize(1920, 1080))"
    (New-Object -ComObject Shell.Application).MinimizeAll(); Start-Sleep 1
    if (Get-Process StartMenuExperienceHost -ErrorAction SilentlyContinue) { Press '' 'escape' }
    # كلمةُ مروره عشوائيّةٌ لا تُطبع، وتُحفظ معمّاةً لهذا الحساب على هذا العدّاء.
    $pw = ConvertTo-SecureString ([guid]::NewGuid().ToString('N') + 'aA1!') -AsPlainText -Force
    New-LocalUser $user -Password $pw | Out-Null; Add-LocalGroupMember -SID S-1-5-32-545 -Member $user -ErrorAction SilentlyContinue
    [pscredential]::new($user, $pw) | Export-Clixml $cred
    New-Item -ItemType Directory -Force $work | Out-Null; icacls $work /grant "${user}:(OI)(CI)F" | Out-Null
    Copy-Item $a "$work\setup.exe"
    Start-Process cmd.exe '/c exit' -Credential (Import-Clixml $cred) -LoadUserProfile -WorkingDirectory $work -Wait
    "home: $(Test-Path $h)"
  }
  default { throw "فعلٌ مجهول: $verb" }
}
