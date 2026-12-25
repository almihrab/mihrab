// جسر الملفات: رسائل من الإطار الرئيسي وحده، ولا عنوان له تناديه إضافة.
import UIKit
import WebKit
import UniformTypeIdentifiers

struct BridgeError: Error { let code: String }

final class FileBridge: NSObject, WKScriptMessageHandlerWithReply, UIDocumentPickerDelegate {
    weak var presenter: UIViewController?
    private(set) var root: URL?
    private(set) var rootSource = "none"
    private var picking: ((Any?, String?) -> Void)?
    private let fm = FileManager.default
    private let queue = DispatchQueue(label: "files")
    var rootName: String? { root?.lastPathComponent }

    override init() {
        super.init()
        if let data = UserDefaults.standard.data(forKey: "folder") {
            var stale = false
            do {
                let u = try URL(resolvingBookmarkData: data, bookmarkDataIsStale: &stale)
                let ok = u.startAccessingSecurityScopedResource()
                root = u; rootSource = "bookmark scoped=\(ok) stale=\(stale)"
            } catch { rootSource = "bookmark failed \(error.localizedDescription)" }
        } else if stage == "files" {
            let u = documents.appendingPathComponent("مشروع"); try? fm.createDirectory(at: u, withIntermediateDirectories: true)
            root = u; rootSource = "container"
        }
    }

    /// المسار يبدأ باسم المجلد المفتوح. يرفض ‎..‎ والروابط الرمزية التي تخرج منه.
    func resolve(_ path: String) throws -> URL {
        guard let root else { throw BridgeError(code: "NoFolder") }
        let parts = path.split(separator: "/").map(String.init)
        guard parts.first == root.lastPathComponent, !parts.contains(".."), !parts.contains(".") else { throw BridgeError(code: "NoPermissions") }
        let base = root.resolvingSymlinksInPath().path
        let plain = parts.dropFirst().reduce(root) { $0.appendingPathComponent($1) }
        let real = (fm.fileExists(atPath: plain.path) ? plain.resolvingSymlinksInPath().path
            : plain.deletingLastPathComponent().resolvingSymlinksInPath().appendingPathComponent(plain.lastPathComponent).path)
        guard real == base || real.hasPrefix(base + "/") else { throw BridgeError(code: "NoPermissions") }
        return plain
    }
    /// ملف لـwebview: داخل المجلد، وداخل أحد الجذور المسموحة له، بعد حل الروابط الرمزية.
    func resolve(_ path: String, within roots: [String]) throws -> URL {
        let real = try resolve(path).resolvingSymlinksInPath().path
        for r in roots { if let base = try? resolve(r).resolvingSymlinksInPath().path, real.hasPrefix(base + "/") { return URL(fileURLWithPath: real) } }
        throw BridgeError(code: "NoPermissions")
    }

    func userContentController(_ u: WKUserContentController, didReceive m: WKScriptMessage, replyHandler reply: @escaping (Any?, String?) -> Void) {
        guard m.frameInfo.isMainFrame, m.frameInfo.securityOrigin.protocol == appScheme, m.frameInfo.securityOrigin.host == "app",
              let a = m.body as? [String: Any], let op = a["op"] as? String else {
            Log.line("bridge REFUSED frame main=\(m.frameInfo.isMainFrame) host=\(m.frameInfo.securityOrigin.host)"); reply(nil, "NoPermissions"); return
        }
        switch op {
        case "log": Log.line(a["text"] as? String ?? ""); reply(true, nil)
        case "info": reply(["stage": stage, "launched": launchedAt, "folder": rootName as Any? ?? NSNull()], nil)
        case "pick": pick(reply)
        default:
            queue.async { [self] in
                do { let r = try run(op, a); DispatchQueue.main.async { reply(r, nil) } }
                catch { let c = Self.code(error); DispatchQueue.main.async { reply(nil, c) } }
            }
        }
    }

    private static func code(_ e: Error) -> String {
        if let b = e as? BridgeError { return b.code }
        let n = e as NSError
        if [NSFileNoSuchFileError, NSFileReadNoSuchFileError].contains(n.code) { return "FileNotFound" }
        if n.code == NSFileWriteFileExistsError { return "FileExists" }
        if [NSFileReadNoPermissionError, NSFileWriteNoPermissionError].contains(n.code) { return "NoPermissions" }
        return "Unavailable: \(n.domain) \(n.code)"
    }

    private func run(_ op: String, _ a: [String: Any]) throws -> Any {
        guard let path = a["path"] as? String else { throw BridgeError(code: "Unavailable") }
        let url = try resolve(path)
        let c = NSFileCoordinator(); var ce: NSError?; var result: Result<Any, Error> = .failure(BridgeError(code: "Unavailable"))
        let write = !["stat", "list", "read"].contains(op)
        let body: (URL) -> Void = { [fm] u in
            result = Result {
                switch op {
                case "stat":
                    let v = try fm.attributesOfItem(atPath: u.path)
                    return ["dir": (v[.type] as? FileAttributeType) == .typeDirectory, "size": v[.size] as? Int ?? 0,
                            "mtime": ((v[.modificationDate] as? Date)?.timeIntervalSince1970 ?? 0) * 1000, "ctime": ((v[.creationDate] as? Date)?.timeIntervalSince1970 ?? 0) * 1000]
                case "list":
                    return try fm.contentsOfDirectory(at: u, includingPropertiesForKeys: [.isDirectoryKey]).map { [$0.lastPathComponent, (try? $0.resourceValues(forKeys: [.isDirectoryKey]).isDirectory) ?? false] as [Any] }
                case "read": return try Data(contentsOf: u).base64EncodedString()
                case "write":
                    guard let d = Data(base64Encoded: a["data"] as? String ?? "") else { throw BridgeError(code: "Unavailable") }
                    try d.write(to: u); return true
                case "mkdir": try fm.createDirectory(at: u, withIntermediateDirectories: false); return true
                case "delete": try fm.removeItem(at: u); return true
                case "rename":
                    let to = try self.resolve(a["to"] as? String ?? "")
                    if fm.fileExists(atPath: to.path) { guard a["overwrite"] as? Bool == true else { throw BridgeError(code: "FileExists") }; try fm.removeItem(at: to) }
                    try fm.moveItem(at: u, to: to); return true
                default: throw BridgeError(code: "Unavailable")
                }
            }
        }
        if write { c.coordinate(writingItemAt: url, options: op == "delete" ? .forDeleting : op == "rename" ? .forMoving : [], error: &ce, byAccessor: body) }
        else { c.coordinate(readingItemAt: url, options: [], error: &ce, byAccessor: body) }
        if let ce { throw ce }
        return try result.get()
    }

    private func pick(_ reply: @escaping (Any?, String?) -> Void) {
        picking = reply
        let p = UIDocumentPickerViewController(forOpeningContentTypes: [.folder]); p.delegate = self
        presenter?.present(p, animated: true); Log.line("picker shown")
    }
    func documentPickerWasCancelled(_ c: UIDocumentPickerViewController) { picking?(NSNull(), nil); picking = nil }
    func documentPicker(_ c: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
        let u = urls[0], ok = u.startAccessingSecurityScopedResource()
        do {
            UserDefaults.standard.set(try u.bookmarkData(), forKey: "folder")
            root = u; rootSource = "picker scoped=\(ok)"
            Log.line("picked \(u.lastPathComponent) scoped=\(ok) outside=\(!u.path.hasPrefix(NSHomeDirectory()))")
            picking?(u.lastPathComponent, nil)
        } catch { picking?(nil, "Unavailable: \(error)") }
        picking = nil
    }
}
