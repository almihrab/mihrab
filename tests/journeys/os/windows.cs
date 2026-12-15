// نداءاتُ ويندوز التي يحتاجها windows.ps1 [UXJ-01]: إدخالٌ من النظام، ودقّةُ الشاشة، وقراءةُ عناصر المثبّت (لا تراها UI Automation).
using System; using System.Text; using System.Collections.Generic; using System.Runtime.InteropServices;
public static class W {
  [StructLayout(LayoutKind.Sequential)] public struct KI { public ushort vk, scan; public uint flags, time; public IntPtr extra; }
  [StructLayout(LayoutKind.Explicit, Size=40)] public struct IN { [FieldOffset(0)] public uint type; [FieldOffset(8)] public KI ki; }
  [DllImport("user32.dll", SetLastError=true)] public static extern uint SendInput(uint n, IN[] i, int cb);
  [StructLayout(LayoutKind.Sequential, CharSet=CharSet.Unicode)] public struct DM { [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string n; public ushort sv, dv, size, extra; public uint fields; public int px, py; public uint orient, fixedOut; public short color, duplex, yres, tt, collate; [MarshalAs(UnmanagedType.ByValTStr, SizeConst=32)] public string form; public ushort log; public uint bpp, w, h, flags, freq, a, b, c, d, e, f, g, i; }
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern bool EnumDisplaySettings(string d, int m, ref DM x);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int ChangeDisplaySettings(ref DM x, uint f);
  public static string Resize(uint w, uint h) { var x = new DM(); x.size = (ushort)Marshal.SizeOf(typeof(DM)); var l = new List<string>(); for (int m = 0; EnumDisplaySettings(null, m, ref x); m++) { var s = x.w + "x" + x.h; if (!l.Contains(s)) l.Add(s); } EnumDisplaySettings(null, -1, ref x); x.w = w; x.h = h; x.fields = 0x180000; return "rc=" + ChangeDisplaySettings(ref x, 0) + " modes " + string.Join(",", l); }
  [DllImport("user32.dll")] public static extern bool SetProcessDPIAware();
  [DllImport("user32.dll", SetLastError=true)] public static extern bool SetCursorPos(int x, int y);
  [DllImport("user32.dll")] public static extern void mouse_event(uint f, int x, int y, uint d, IntPtr e);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr LoadKeyboardLayout(string id, uint f);
  [DllImport("user32.dll")] public static extern IntPtr GetForegroundWindow();
  [DllImport("user32.dll")] public static extern bool PostMessage(IntPtr h, uint m, IntPtr w, IntPtr l);
  [DllImport("user32.dll")] public static extern ushort MapVirtualKeyEx(uint c, uint t, IntPtr l);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr h);
  public delegate bool EP(IntPtr h, IntPtr l);
  [DllImport("user32.dll")] public static extern bool EnumWindows(EP p, IntPtr l);
  public static void Key(ushort vk, ushort scan, uint flags) {
    var i = new IN[1]; i[0].type = 1; i[0].ki.vk = vk; i[0].ki.scan = scan; i[0].ki.flags = flags;
    if (SendInput(1, i, 40) != 1) throw new Exception("SendInput " + Marshal.GetLastWin32Error());
    System.Threading.Thread.Sleep(25);
  }
  public static void Type(string s) { foreach (char c in s) { Key(0, c, 4); Key(0, c, 6); } }
  [StructLayout(LayoutKind.Sequential)] public struct R { public int l, t, r, b; }
  [DllImport("user32.dll")] public static extern bool EnumChildWindows(IntPtr h, EP p, IntPtr l);
  [DllImport("user32.dll")] public static extern bool GetWindowRect(IntPtr h, out R r);
  [DllImport("user32.dll")] public static extern bool IsWindowEnabled(IntPtr h);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern int GetClassName(IntPtr h, StringBuilder s, int n);
  [DllImport("user32.dll", CharSet=CharSet.Unicode)] public static extern IntPtr SendMessage(IntPtr h, uint m, IntPtr w, StringBuilder l);
  [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr h, out uint p);
  public static string Controls(string pids) {
    var want = new HashSet<string>(pids.Split(',')); var o = new List<string>();
    EP leaf = (h, l) => { if (!IsWindowVisible(h)) return true; var c = new StringBuilder(99); GetClassName(h, c, 99); var s = new StringBuilder(400); SendMessage(h, 13, (IntPtr)400, s); R r; GetWindowRect(h, out r);
      o.Add(string.Join("\t", c, s.ToString().Replace("\r", " ").Replace("\n", " ").Replace("\t", " "), (r.l + r.r) / 2, (r.t + r.b) / 2, IsWindowEnabled(h) ? 1 : 0)); return true; };
    EnumWindows((h, l) => { uint p; GetWindowThreadProcessId(h, out p); if (want.Contains(p.ToString()) && IsWindowVisible(h)) { leaf(h, l); EnumChildWindows(h, leaf, IntPtr.Zero); } return true; }, IntPtr.Zero);
    return string.Join("\n", o); }
  public static string List() { var r = new List<string>(); EnumWindows((h, l) => { var s = new StringBuilder(256); GetWindowText(h, s, 256); if (IsWindowVisible(h) && s.Length > 0) r.Add(s.ToString()); return true; }, IntPtr.Zero); return string.Join("\n", r); }
}
