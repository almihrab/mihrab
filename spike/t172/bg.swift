// خلفيّةٌ بلونٍ معلومٍ تملأ الشاشة تحت نافذة محراب [T172]: swift bg.swift <r> <g> <b>
import AppKit
let a = CommandLine.arguments.dropFirst().compactMap { Double($0) }
let app = NSApplication.shared
app.setActivationPolicy(.accessory)
let f = NSScreen.main!.frame
let w = NSWindow(contentRect: f, styleMask: .borderless, backing: .buffered, defer: false)
w.backgroundColor = NSColor(srgbRed: a[0] / 255, green: a[1] / 255, blue: a[2] / 255, alpha: 1)
w.level = NSWindow.Level(rawValue: NSWindow.Level.normal.rawValue - 1)
w.orderFrontRegardless()
app.run()
