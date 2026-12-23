# أفعالُ ويندوز الحقيقيّة: فأرة، نافذةُ لونٍ، مقياسُ العرض، لقطة. قياسٌ لا يُدمج.
param([string]$Op, [int]$X, [int]$Y, [int]$W, [int]$H, [string]$Color, [int]$Percent, [string]$Path, [int]$ProcessId)
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
Add-Type @"
using System; using System.Runtime.InteropServices;
public static class U {
 [DllImport("user32.dll")] public static extern bool SetProcessDpiAwarenessContext(IntPtr c);
 [DllImport("user32.dll")] public static extern bool SetCursorPos(int x, int y);
 [DllImport("user32.dll")] public static extern void mouse_event(uint f, int x, int y, uint d, IntPtr e);
 [DllImport("user32.dll")] public static extern int GetDisplayConfigBufferSizes(uint f, out uint p, out uint m);
 [DllImport("user32.dll")] public static extern int QueryDisplayConfig(uint f, ref uint p, byte[] pa, ref uint m, byte[] ma, IntPtr t);
 [DllImport("user32.dll")] public static extern int DisplayConfigGetDeviceInfo(byte[] b);
 [DllImport("user32.dll")] public static extern int DisplayConfigSetDeviceInfo(byte[] b);
 [DllImport("user32.dll", CharSet=CharSet.Ansi)] public static extern int EnumDisplaySettingsA(string d, int n, byte[] m);
 [DllImport("user32.dll", CharSet=CharSet.Ansi)] public static extern int ChangeDisplaySettingsA(byte[] m, uint f);
 public static string Scale(int percent) {
  uint p, m; GetDisplayConfigBufferSizes(2, out p, out m); var pa = new byte[72*p]; var ma = new byte[64*m];
  int r = QueryDisplayConfig(2, ref p, pa, ref m, ma, IntPtr.Zero); if (r != 0 || p == 0) return "query " + r + " paths " + p;
  var g = new byte[32]; BitConverter.GetBytes(-3).CopyTo(g,0); BitConverter.GetBytes(32).CopyTo(g,4); Array.Copy(pa,0,g,8,12);
  r = DisplayConfigGetDeviceInfo(g); int min = BitConverter.ToInt32(g,20), cur = BitConverter.ToInt32(g,24), max = BitConverter.ToInt32(g,28);
  int[] v = {100,125,150,175,200,225,250,300,350}; int rel = Array.IndexOf(v, percent) + min;
  string s = "get " + r + " min " + min + " cur " + cur + " max " + max + " want " + rel;
  if (r != 0 || rel > max) return s + " unsupported";
  var q = new byte[24]; BitConverter.GetBytes(-4).CopyTo(q,0); BitConverter.GetBytes(24).CopyTo(q,4); Array.Copy(pa,0,q,8,12); BitConverter.GetBytes(rel).CopyTo(q,20);
  return s + " set " + DisplayConfigSetDeviceInfo(q);
 }
 public static string Res(int w, int h) { // DEVMODEA: size 156, pelsWidth 108, pelsHeight 112
  var d = new byte[156]; BitConverter.GetBytes((ushort)156).CopyTo(d,36); string all = "";
  for (int i = 0; EnumDisplaySettingsA(null, i, d) != 0; i++) { int a = BitConverter.ToInt32(d,108), b = BitConverter.ToInt32(d,112); string t = a + "x" + b + " "; if (!all.Contains(t)) all += t; if (a == w && b == h) return "res " + ChangeDisplaySettingsA(d, 0); }
  return "none of " + all; }
}
"@
[void][U]::SetProcessDpiAwarenessContext([IntPtr]-4)
switch ($Op) {
 "move" { [void][U]::SetCursorPos($X - 3, $Y); Start-Sleep -m 60; [void][U]::SetCursorPos($X, $Y); [U]::mouse_event(1, 1, 0, 0, [IntPtr]::Zero); "ok" }
 "click" { [void][U]::SetCursorPos($X - 3, $Y); Start-Sleep -m 80; [U]::mouse_event(1, 3, 0, 0, [IntPtr]::Zero); Start-Sleep -m 250; [void][U]::SetCursorPos($X, $Y); Start-Sleep -m 250; [U]::mouse_event(2, 0, 0, 0, [IntPtr]::Zero); Start-Sleep -m 80; [U]::mouse_event(4, 0, 0, 0, [IntPtr]::Zero); "ok" }
 "res" { [U]::Res($W, $H) }
 "scale" { [U]::Scale($Percent) }
 "shot" { $s = [Windows.Forms.Screen]::PrimaryScreen.Bounds; if (-not $W) { $W = $s.Width; $H = $s.Height }; $b = New-Object Drawing.Bitmap $W, $H; [Drawing.Graphics]::FromImage($b).CopyFromScreen($X, $Y, 0, 0, $b.Size); $b.Save($Path); "$($s.Width)x$($s.Height)" }
 "form" { $f = New-Object Windows.Forms.Form; $f.FormBorderStyle = "None"; $f.StartPosition = "Manual"; $f.ShowInTaskbar = $false; $f.BackColor = [Drawing.ColorTranslator]::FromHtml($Color); $f.Bounds = New-Object Drawing.Rectangle $X, $Y, $W, $H; $f.TopMost = ($Percent -eq 1); if ($Percent -ne 1) { $t = New-Object Windows.Forms.Timer; $t.Interval = 400; $t.Add_Tick({ $f.SendToBack() }); $t.Start() }; [Windows.Forms.Application]::Run($f) }
}
