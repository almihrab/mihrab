# Runs a program, reads every window it opens through UI Automation, takes a picture of it, and presses buttons.
# Started by hidden_desktop.py on a desktop of its own, so nothing shows on the screen of whoever runs it.
# '[X]' in 'press' closes the window as its close button does; any other entry is the name of a button.
# ASCII only: Windows PowerShell reads a script without a BOM in the ANSI code page. Arguments come in a JSON file.
param([Parameter(Mandatory)][string]$Job)
$ErrorActionPreference = 'Stop'
$j = Get-Content -Raw -Encoding UTF8 $Job | ConvertFrom-Json
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes, System.Drawing
Add-Type @'
using System; using System.Collections.Generic; using System.Runtime.InteropServices;
public static class W {
  delegate bool Cb(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] static extern bool EnumWindows(Cb cb, IntPtr l);
  [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
  [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
  [DllImport("user32.dll")] public static extern int GetWindowLong(IntPtr h, int i);
  [DllImport("user32.dll")] public static extern bool PrintWindow(IntPtr h, IntPtr dc, uint f);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  public struct R { public int L, T, Rt, B; }
  public static IntPtr[] Of(uint pid) {
    var o = new List<IntPtr>();
    EnumWindows((h, l) => { uint p; GetWindowThreadProcessId(h, out p); if (p == pid && IsWindowVisible(h) && (GetWindowLong(h, -16) & 0xC00000) == 0xC00000) o.Add(h); return true; }, IntPtr.Zero);
    return o.ToArray();
  }
}
'@
[void][W]::SetProcessDPIAware()
$out = @{ windows = @(); exit = $null; error = $null }
$p = $null; $lock = $null
try {
  # Holds a file of the job open, as a program that still uses it would, until the button named in 'unlock' is pressed
  if ($j.lock) { $lock = [IO.File]::Open($j.lock, 'Open', 'Read', 'None') }
  $si = New-Object Diagnostics.ProcessStartInfo $j.exe, $j.args
  $si.UseShellExecute = $false
  $p = [Diagnostics.Process]::Start($si)
  $press = [Collections.Queue]@($j.press)
  $seen = @{}
  $posted = @{}
  $end = (Get-Date).AddSeconds($j.timeout)
  while (-not $p.HasExited -and (Get-Date) -lt $end) {
    foreach ($h in [W]::Of($p.Id)) {
      if ($seen["$h"]) {
        # A click posted while a slow machine was busy can get lost: post it again as long as the window is there
        $c = $posted["$h"]
        if ($c -and ((Get-Date) - $c.at).TotalSeconds -gt 2) { $c.at = Get-Date; [void][W]::PostMessage($c.to, $c.message, 0, 0) }
        continue
      }
      Start-Sleep -Milliseconds 700   # let it finish drawing
      try {
      $r = New-Object W+R
      if (-not [W]::GetWindowRect($h, [ref]$r) -or $r.Rt -le $r.L) { continue }
      $seen["$h"] = $true
      $e = [Windows.Automation.AutomationElement]::FromHandle($h)
      $all = $e.FindAll('Descendants', [Windows.Automation.Condition]::TrueCondition)
      $items = @($all | ForEach-Object { $c = $_.Current; @{ type = $c.ControlType.ProgrammaticName; name = $c.Name } })
      $shot = "$($j.shots)-$($out.windows.Count + 1).png"
      $bmp = New-Object Drawing.Bitmap ($r.Rt - $r.L), ($r.B - $r.T)
      $g = [Drawing.Graphics]::FromImage($bmp); $dc = $g.GetHdc()
      [void][W]::PrintWindow($h, $dc, 2); $g.ReleaseHdc($dc)
      $ex = [W]::GetWindowLong($h, -20)
      if ($ex -band 0x400000) { $bmp.RotateFlip('RotateNoneFlipX') }   # a right-to-left window prints mirrored
      $bmp.Save($shot); $g.Dispose(); $bmp.Dispose()
      $w = @{ title = $e.Current.Name; items = $items; rtl = [bool]($ex -band 0x400000); topmost = [bool]($ex -band 8); shot = $shot; pressed = $null }
      if ($press.Count -and $press.Peek() -eq '[X]' -and ($all | Where-Object { $_.Current.ClassName -eq 'Button' })) {
        $w.pressed = $press.Dequeue()
        $posted["$h"] = @{ to = $h; message = 0x10; at = Get-Date }   # WM_CLOSE
        [void][W]::PostMessage($h, 0x10, 0, 0)
      }
      $btn = @($all | Where-Object { $_.Current.NativeWindowHandle -and $press.Count -and $_.Current.Name -eq $press.Peek() })
      if ($btn.Count -and -not $w.pressed) {
        $w.pressed = $press.Dequeue()
        if ($lock -and $w.pressed -eq $j.unlock) { $lock.Dispose(); $lock = $null }
        $posted["$h"] = @{ to = [IntPtr]$btn[0].Current.NativeWindowHandle; message = 0xF5; at = Get-Date }   # BM_CLICK
        [void][W]::PostMessage($posted["$h"].to, 0xF5, 0, 0)
      }
      $out.windows += $w
      } catch { if ([W]::GetWindowRect($h, [ref]$r)) { throw } }   # closed while it was being read
    }
    Start-Sleep -Milliseconds 150
  }
  if ($p.HasExited) { $out.exit = $p.ExitCode }
} catch { $out.error = "$_ @ $($_.InvocationInfo.ScriptLineNumber)" }
finally { if ($lock) { $lock.Dispose() }; if ($p -and -not $p.HasExited) { $p.Kill() } }
[IO.File]::WriteAllText($j.out, ($out | ConvertTo-Json -Depth 6), (New-Object Text.UTF8Encoding $false))
