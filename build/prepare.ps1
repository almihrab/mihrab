#!/usr/bin/env pwsh
# تحضير بناء محراب (م0) — نظير ويندوز لـprepare.sh.
# يستنسخ المنبع المثبَّت في upstream.json. لا يبني.
$ErrorActionPreference = 'Stop'

$Root = Split-Path -Parent $PSScriptRoot
$UpstreamJson = Join-Path $Root 'upstream.json'
$Work = Join-Path $Root '.upstream'

$pin = Get-Content $UpstreamJson -Raw | ConvertFrom-Json
$repo = $pin.vscodium.repo
$tag  = $pin.vscodium.tag
# [PIN-01] الوسمُ اسمٌ يمكن نقلُه والإيداعُ لا — راجع prepare.sh.
$commit = $pin.vscodium.commit

if (-not $repo -or -not $tag) {
    Write-Error "تعذّر قراءة تثبيت المنبع من $UpstreamJson"
}
# ‏`\z` لا `$`: في .NET يطابق `$` قبل سطرٍ جديدٍ أخير، فتمرّ قيمةٌ بذيلٍ لا يراه القارئ.
function Assert-PinFormat([string]$Commit) {
    if ($Commit -cnotmatch '^[0-9a-f]{40}\z') {
        throw "[PIN-01] vscodium.commit في upstream.json ليس إيداعًا كاملًا (40 حرفًا من 0-9 وa-f): '$Commit'"
    }
}
Assert-PinFormat $commit

Write-Host "▶ المنبع المثبَّت: $repo @ $tag ($commit)"

# [NET-01] GitHub يردّ أحيانًا بـ429 أو 504، وجلبٌ واحدٌ بلا إعادةٍ يُسقط التحضير. أربعُ محاولاتٍ
# بانتظارٍ يطول، والأخيرةُ فشلٌ. وأمرُ git لا يرمي في PowerShell، فرمزُ خروجه يُسأل صراحةً.
function Invoke-NetRetry([scriptblock]$Step, [string]$What) {
    $tries = 4; $wait = 30
    for ($n = 1; ; $n++) {
        & $Step
        if ($LASTEXITCODE -eq 0) { return }
        if ($n -ge $tries) { throw "[NET-01] فشل بعد $tries محاولات: $What" }
        Write-Warning "[NET-01] فشلت المحاولة $n — إعادةٌ بعد $($n * $wait) ثانية"
        Start-Sleep -Seconds ($n * $wait)
    }
}

if (Test-Path (Join-Path $Work '.git')) {
    Write-Host "▶ تحديث شجرة المنبع الموجودة إلى $tag"
    Invoke-NetRetry { git -C $Work fetch --depth 1 origin "+refs/tags/${tag}:refs/tags/${tag}" } "git fetch $tag"
    git -C $Work checkout -f $tag
    if ($LASTEXITCODE -ne 0) { throw "فشل git checkout $tag" }
} else {
    Write-Host "▶ استنساخ المنبع (depth=1) عند $tag"
    Invoke-NetRetry {
        if (Test-Path $Work) { Remove-Item -Recurse -Force $Work }
        git clone --depth 1 --branch $tag $repo $Work
    } "git clone $repo"
}

# [PIN-01] الشجرةُ على الإيداع المثبَّت، وإلّا فلا بناء: وسمٌ نُقل يرمي هنا لا يمرّ صامتًا.
# ‏`rev-parse HEAD` لا غيرُه: `rev-parse <إيداعٍ كامل>` يعيد الإيداعَ كما هو ولو غاب عن الشجرة.
function Assert-PinnedCommit([string]$Dir, [string]$Tag, [string]$Commit) {
    $head = git -C $Dir rev-parse HEAD
    if ($LASTEXITCODE -ne 0) { throw "[PIN-01] تعذّر قراءة إيداع الشجرة في $Dir" }
    if ("$head".Trim() -cne $Commit) {
        throw "[PIN-01] شجرةُ المنبع على $head (الوسم $Tag)، والمثبَّتُ في upstream.json هو $Commit. إن كانت ترقيةً مقصودة فراجع فرقَ المنبع وحدّث vscodium.commit في طلبِ دمجٍ مستقلّ."
    }
}
Assert-PinnedCommit $Work $tag $commit

# لا رُقَع هنا: رُقَع الطبقة الثالثة تعدّل مصدر vscode، وتلك الشجرة يستنسخها build.sh
# في VSCodium ويُعيد ضبطها (reset) لاحقًا — فيطبّقها حقنُ build/patch_bundle_extensions.py بعد
# الـreset، لا هذا السكربت (الذي يرى شجرة VSCodium وحدها). راجع patches/README.md.

Write-Host "✅ شجرة المنبع جاهزة في: $Work"
Write-Host "   التالي: اتبع توثيق بناء المنبع (راجع build/README.md)."
