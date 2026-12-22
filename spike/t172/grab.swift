// خطٌّ زمنيٌّ للون نقاطٍ من الشاشة [T175]: swift grab.swift <ثوانٍ> x,y ... ← سطرٌ لكلّ تغيّر: الزمنُ (مللي) والألوان.
import Foundation
import ScreenCaptureKit
import CoreMedia
import CoreVideo
let secs = Double(CommandLine.arguments[1])!
let pts = CommandLine.arguments.dropFirst(2).map { $0.split(separator: ",").map { Int($0)! } }
let t0 = Date()
class Out: NSObject, SCStreamOutput {
	var last = ""; var n = 0
	func stream(_ s: SCStream, didOutputSampleBuffer b: CMSampleBuffer, of type: SCStreamOutputType) {
		guard let px = CMSampleBufferGetImageBuffer(b) else { return }
		n += 1
		CVPixelBufferLockBaseAddress(px, .readOnly); defer { CVPixelBufferUnlockBaseAddress(px, .readOnly) }
		let base = CVPixelBufferGetBaseAddress(px)!.assumingMemoryBound(to: UInt8.self), row = CVPixelBufferGetBytesPerRow(px)
		let line = pts.map { p in let o = p[1] * row + p[0] * 4; return "\(base[o + 2]),\(base[o + 1]),\(base[o])" }.joined(separator: " ")
		if line != last { last = line; print(Int(Date().timeIntervalSince(t0) * 1000), line); fflush(stdout) }
	}
}
let out = Out()
let c = try await SCShareableContent.excludingDesktopWindows(false, onScreenWindowsOnly: false)
let d = c.displays[0]
let cfg = SCStreamConfiguration()
cfg.width = d.width; cfg.height = d.height; cfg.pixelFormat = kCVPixelFormatType_32BGRA
cfg.minimumFrameInterval = CMTime(value: 1, timescale: 60); cfg.showsCursor = false
let st = SCStream(filter: SCContentFilter(display: d, excludingWindows: []), configuration: cfg, delegate: nil)
try st.addStreamOutput(out, type: .screen, sampleHandlerQueue: DispatchQueue(label: "g"))
try await st.startCapture()
try await Task.sleep(nanoseconds: UInt64(secs * 1e9))
try await st.stopCapture()
print("frames", out.n)
