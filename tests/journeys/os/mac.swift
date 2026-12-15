// يدُ المستخدم وعينُه على ماك [UXJ-01]: تصويرٌ ونقرٌ وكتابةٌ من النظام. يُصرَّف مرّةً ويناديه desktop.mjs.
import Cocoa

let a = CommandLine.arguments
func die(_ s: String) -> Never { FileHandle.standardError.write(s.data(using: .utf8)!); exit(1) }
let src = CGEventSource(stateID: .hidSystemState)

switch a.count > 1 ? a[1] : "" {
case "shot":
  let p = Process()
  p.launchPath = "/usr/sbin/screencapture"; p.arguments = ["-x", a[2]]; p.launch(); p.waitUntilExit()
  guard let i = NSImage(contentsOfFile: a[2])?.representations.first else { die("no image") }
  print("\(i.pixelsWide)x\(i.pixelsHigh)")
case "resize":
  // شاشةُ عدّاء arm64 ‏1024×768، ولا مستخدمَ لماك عليها: يُؤخذ أقربُ ما تقبله إلى المطلوب.
  let all = (CGDisplayCopyAllDisplayModes(CGMainDisplayID(), nil) as? [CGDisplayMode] ?? []).filter { $0.width <= Int(a[2])! && $0.height <= Int(a[3])! }
  guard let best = all.max(by: { $0.width * $0.height < $1.width * $1.height }) else { die("no display modes") }
  // ‏CGDisplaySetDisplayMode يزول أثرُه بانتهاء هذه العمليّة، فيُثبَّت للجلسة كلِّها.
  var c: CGDisplayConfigRef?
  CGBeginDisplayConfiguration(&c); CGConfigureDisplayWithDisplayMode(c, CGMainDisplayID(), best, nil)
  let rc = CGCompleteDisplayConfiguration(c, .forSession)
  print("rc=\(rc.rawValue) \(best.width)x\(best.height) of " + Set(all.map { "\($0.width)x\($0.height)" }).sorted().joined(separator: ","))
case "click":
  let p = CGPoint(x: Double(a[2])!, y: Double(a[3])!)
  for t in [CGEventType.mouseMoved, .leftMouseDown, .leftMouseUp] {
    CGEvent(mouseEventSource: src, mouseType: t, mouseCursorPosition: p, mouseButton: .left)!.post(tap: .cghidEventTap); usleep(120000)
  }
case "type":
  for c in a[2].utf16 {
    for d in [true, false] {
      let e = CGEvent(keyboardEventSource: nil, virtualKey: 49, keyDown: d)!
      e.flags = []; var u = c
      e.keyboardSetUnicodeString(stringLength: 1, unicodeString: &u); e.post(tap: .cghidEventTap); usleep(25000)
    }
  }
case "key":
  let codes: [String: CGKeyCode] = ["escape": 53, "enter": 36, "a": 0, "q": 12]
  guard let c = codes[a[3]] else { die("no key \(a[3])") }
  for d in [true, false] {
    let e = CGEvent(keyboardEventSource: src, virtualKey: c, keyDown: d)!
    e.flags = a[2] == "cmd" ? .maskCommand : []; e.post(tap: .cghidEventTap); usleep(30000)
  }
case "windows":
  let w = CGWindowListCopyWindowInfo([.optionOnScreenOnly], kCGNullWindowID) as! [[String: Any]]
  print(w.map { "\($0["kCGWindowOwnerName"] ?? ""):\($0["kCGWindowName"] ?? "")" }.joined(separator: "\n"))
default: die("unknown verb")
}
