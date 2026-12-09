# [AC-05] مِجَسُّ نافذة محراب على ويندوز لـL3 (tests/runtime/glass.live.mjs): ما لا تراه الصفحةُ عن نافذتها.
#
#   -Op info      مستطيلُ النافذة (بكسلاتٌ فعليّة)، ونمطُها (إطارٌ يُسحَب للتحجيم؟)، ومستطيلُ العمل في شاشتها، وأمكبَّرةٌ هي،
#                 ومادّةُ النظام خلفها (‏Acrylic في «مموَّهة»)
#   -Op hittest   ما تقوله النافذةُ عن نقاطٍ على حوافّها (‏WM_NCHITTEST): أيُحجَّم منها — بلا تحريك الفأرة؛ ومع ‏-Points عن تلك النقاط
#   -Op maximize  تكبيرٌ، و‏-Op restore إرجاع (‏ShowWindow) — ويعيدان info بعدهما
#   -Op behind    **يُظهر محرابَ فوق كلّ النوافذ** ثمّ يضع خلفه مباشرةً نافذةً بلونٍ مُصمَتٍ بمستطيله، ويلتقط من الشاشة نقاطًا داخل
#                 محراب وحدها، ثمّ يغلقها. الفرقُ بين لقطتين بلونين خلفها ÷ فرقِ اللونين = شفافيّةُ النافذة المركَّبة عند النقطة،
#                 أيًّا كان ما ترسمه فوقها. **يظهر فوق عمل المستخدم** — فلا يُستدعى إلّا بـ‏--foreground في L3 وبإذنه.
#                 (‏PrintWindow لا يصلح: يملأ ما شفّ من النافذة بما لا علاقةَ له بما خلفها — قِيس.)
#
# النافذةُ: أكبرُ نافذةٍ ظاهرةٍ من نوافذ العمليّة — لا ‏MainWindowHandle (يتبدّل إلى نافذةٍ صغيرةٍ بعد التكبير؛ قِيس).
# كلُّ الإحداثيّات بكسلاتٌ فعليّة (العمليّةُ تعلن وعيَها بالكثافة). المُخرَجُ سطرُ JSON واحد.
param(
	[Parameter(Mandatory = $true)][int]$ProcessId,
	[Parameter(Mandatory = $true)][ValidateSet("info", "hittest", "maximize", "restore", "behind")][string]$Op,
	[string]$Color = "#FF00FF",
	[string]$Points = ""   # "x,y;x,y" بكسلاتٌ فعليّةٌ نسبةً إلى ركن النافذة
)
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @"
using System;
using System.Collections.Generic;
using System.Runtime.InteropServices;
public static class MihrabWin {
	public delegate bool EnumProc(IntPtr h, IntPtr l);
	[DllImport("user32.dll")] public static extern bool EnumWindows(EnumProc f, IntPtr l);
	[DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
	[DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
	[DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
	[DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr c);
	[DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out RECT r);
	[DllImport("user32.dll")] public static extern int GetWindowLong(IntPtr h, int i);
	[DllImport("user32.dll")] public static extern bool IsZoomed(IntPtr h);
	[DllImport("user32.dll")] public static extern bool ShowWindow(IntPtr h, int c);
	[DllImport("user32.dll")] public static extern IntPtr SendMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
	[DllImport("user32.dll")] public static extern IntPtr MonitorFromWindow(IntPtr h, uint f);
	[DllImport("user32.dll")] public static extern bool GetMonitorInfo(IntPtr m, ref MONITORINFO i);
	[DllImport("user32.dll")] public static extern bool SetWindowPos(IntPtr h, IntPtr after, int x, int y, int cx, int cy, uint f);
	[DllImport("dwmapi.dll")] public static extern int DwmGetWindowAttribute(IntPtr h, int a, out int v, int size);
	[StructLayout(LayoutKind.Sequential)] public struct RECT { public int L, T, R, B; }
	[StructLayout(LayoutKind.Sequential)] public struct MONITORINFO { public int Size; public RECT Monitor; public RECT Work; public int Flags; }
	public static IntPtr Largest(uint pid) {
		IntPtr best = IntPtr.Zero; long area = 0;
		EnumWindows((h, l) => {
			uint p; GetWindowThreadProcessId(h, out p);
			if (p == pid && IsWindowVisible(h)) {
				RECT r; GetWindowRect(h, out r);
				long a = (long)(r.R - r.L) * (r.B - r.T);
				if (a > area) { area = a; best = h; }
			}
			return true;
		}, IntPtr.Zero);
		return best;
	}
}
"@
# وعيٌ بكثافة كلّ شاشة (‏PER_MONITOR_AWARE_V2 = -4): بوعي النظام وحده يُمسَخ المستطيلُ واللقطةُ على شاشةٍ ثانيةٍ بكثافةٍ أخرى.
if (-not [MihrabWin]::SetProcessDpiAwarenessContext([IntPtr](-4))) { [void][MihrabWin]::SetProcessDPIAware() }

$deadline = (Get-Date).AddSeconds(30)
do { $h = [MihrabWin]::Largest([uint32]$ProcessId); if ($h -eq [IntPtr]::Zero) { Start-Sleep -Milliseconds 300 } } while ($h -eq [IntPtr]::Zero -and (Get-Date) -lt $deadline)
if ($h -eq [IntPtr]::Zero) { throw "لا نافذةَ ظاهرةً للعمليّة $ProcessId" }

function Get-Info {
	$r = New-Object MihrabWin+RECT
	[void][MihrabWin]::GetWindowRect($h, [ref]$r)
	$mi = New-Object MihrabWin+MONITORINFO
	$mi.Size = [Runtime.InteropServices.Marshal]::SizeOf($mi)
	[void][MihrabWin]::GetMonitorInfo([MihrabWin]::MonitorFromWindow($h, 2), [ref]$mi)
	$style = [MihrabWin]::GetWindowLong($h, -16)
	$bdt = 0
	[ordered]@{
		rect = @($r.L, $r.T, $r.R, $r.B)
		work = @($mi.Work.L, $mi.Work.T, $mi.Work.R, $mi.Work.B)
		thickFrame = [bool]($style -band 0x00040000)
		maximizeBox = [bool]($style -band 0x00010000)
		zoomed = [MihrabWin]::IsZoomed($h)
		# مادّةُ النظام خلف النافذة (‏DWMWA_SYSTEMBACKDROP_TYPE ‏38): ‏0 تلقائيّ · ‏1 بلا · ‏2 ‏Mica · ‏3 ‏Acrylic · ‏4 مبوَّبة.
		backdrop = $(if ([MihrabWin]::DwmGetWindowAttribute($h, 38, [ref]$bdt, 4) -eq 0) { $bdt } else { -1 })
	}
}

function Get-HitTest([int]$x, [int]$y) {
	$l = [IntPtr](($y -shl 16) -bor ($x -band 0xFFFF))
	[int][MihrabWin]::SendMessage($h, 0x0084, [IntPtr]::Zero, $l)
}

switch ($Op) {
	"info" { $out = Get-Info }
	"hittest" {
		$i = Get-Info; $L, $T, $R, $B = $i.rect; $my = [int](($T + $B) / 2); $mx = [int](($L + $R) / 2)
		# داخلَ الحافّة بنقطتين: اليمنى واليسرى ونصفُ الارتفاع، والسفلى ونصفُ العرض، والركنُ السفليُّ الأيمن.
		$out = [ordered]@{ right = Get-HitTest ($R - 2) $my; left = Get-HitTest ($L + 1) $my; bottom = Get-HitTest $mx ($B - 2); corner = Get-HitTest ($R - 2) ($B - 2) }
		# ونقاطٌ يسمّيها المُستدعي (‏-Points، نسبةً إلى ركن النافذة) — زاويةُ الإغلاق في المكبَّرة مثلًا.
		if ($Points) { $out.points = @($Points.Split(";") | ForEach-Object { $p = $_.Split(","); Get-HitTest ($L + [int]$p[0]) ($T + [int]$p[1]) }) }
	}
	"maximize" { [void][MihrabWin]::ShowWindow($h, 3); Start-Sleep -Milliseconds 1500; $out = Get-Info }
	"restore" { [void][MihrabWin]::ShowWindow($h, 9); Start-Sleep -Milliseconds 1500; $out = Get-Info }
	"behind" {
		$i = Get-Info; $L, $T, $R, $B = $i.rect
		# محرابُ فوق الكلّ ثمّ يعود عاديًّا (‏HWND_TOPMOST ثمّ ‏HWND_NOTOPMOST، بلا تحريكٍ ولا تحجيم).
		[void][MihrabWin]::SetWindowPos($h, [IntPtr](-1), 0, 0, 0, 0, 0x0043)
		[void][MihrabWin]::SetWindowPos($h, [IntPtr](-2), 0, 0, 0, 0, 0x0043)
		# بلا تنشيط: يُقاس به ‏clear وحده (شفافيّتُها لا تتبع التنشيط)، و‏blur تُسأل عن مادّتها (‏info). فلا يُرسَل مفتاحٌ إلى نافذة
		# المستخدم الأماميّة (مراجعةُ الاختبارات).
		$f = New-Object System.Windows.Forms.Form
		$f.FormBorderStyle = "None"; $f.ShowInTaskbar = $false; $f.StartPosition = "Manual"
		$f.BackColor = [System.Drawing.ColorTranslator]::FromHtml($Color)
		$f.Bounds = New-Object System.Drawing.Rectangle($L, $T, ($R - $L), ($B - $T))
		$f.Show()
		# خلف محراب مباشرةً: ‏SetWindowPos(النافذة الجديدة، بعد محراب)، بلا تنشيط.
		[void][MihrabWin]::SetWindowPos($f.Handle, $h, $L, $T, ($R - $L), ($B - $T), 0x0010)
		[System.Windows.Forms.Application]::DoEvents()
		Start-Sleep -Milliseconds 900
		$bmp = New-Object System.Drawing.Bitmap(($R - $L), ($B - $T))
		$g = [System.Drawing.Graphics]::FromImage($bmp)
		$g.CopyFromScreen($L, $T, 0, 0, $bmp.Size)
		$px = @()
		foreach ($pt in ($Points -split ";" | Where-Object { $_ })) {
			$x, $y = $pt -split ","
			$c = $bmp.GetPixel([int]$x, [int]$y)
			$px += , @($c.R, $c.G, $c.B)
		}
		# لا يُحفَظ من الشاشة إلّا هذه البكسلات.
		$g.Dispose(); $bmp.Dispose(); $f.Close(); $f.Dispose()
		$out = [ordered]@{ rect = @($L, $T, $R, $B); pixels = $px }
	}
}
$out | ConvertTo-Json -Compress -Depth 4
