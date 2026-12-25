// يختبر PathGuard على الحاسوب: swiftc App/PathGuard.swift GuardTests/main.swift
import Foundation
let fm = FileManager.default
let top = try PathGuard.real(NSTemporaryDirectory()) + "/guard-" + UUID().uuidString
let root = top + "/مشروع", out = top + "/مشروع-خارج"
for d in [root + "/مجلد/داخل", root + "/موارد", root + "/فارغ", out] { try fm.createDirectory(atPath: d, withIntermediateDirectories: true) }
func put(_ p: String, _ t: String) { try! Data(t.utf8).write(to: URL(fileURLWithPath: p)) }
func get(_ p: String) -> String? { fm.contents(atPath: p).map { String(decoding: $0, as: UTF8.self) } }
func link(_ to: String, _ at: String) { precondition(symlink(to, at) == 0) }
put(root + "/أ.txt", "واحد"); put(root + "/مجلد/ب.txt", "اثنان"); put(root + "/موارد/ص.txt", "صورة"); put(out + "/سر.txt", "سر")
link(out, root + "/للخارج"); link(out + "/جديد.txt", root + "/مكسور"); link(root + "/مجلد", root + "/للداخل"); link(root, root + "/موارد/للمجلد"); link(out + "/سر.txt", root + "/ملف-خارج")
let g = try PathGuard(id: "a1", folder: root)
var failed = 0, count = 0
func ok(_ n: String, _ f: () throws -> Bool) { count += 1; do { if try !f() { failed += 1; print("FAIL \(n)") } } catch { failed += 1; print("FAIL \(n): \(error)") } }
func no(_ n: String, _ code: String = "NoPermissions", _ f: () throws -> Void) { count += 1; do { try f(); failed += 1; print("FAIL \(n): allowed") } catch let e as BridgeError where e.code == code {} catch { failed += 1; print("FAIL \(n): wrong refusal \(error)") } }
let P = "/مشروع/"
ok("read") { String(decoding: try g.read(P + "أ.txt"), as: UTF8.self) == "واحد" }
ok("read through inner link") { String(decoding: try g.read(P + "للداخل/ب.txt"), as: UTF8.self) == "اثنان" }
no("read other folder") { _ = try g.read("/مشروع-خارج/سر.txt") }
no("read parent") { _ = try g.read(P + "../مشروع-خارج/سر.txt") }
no("read dot") { _ = try g.read(P + "./أ.txt") }
no("read through outer link") { _ = try g.read(P + "للخارج/سر.txt") }
no("read outer file link") { _ = try g.read(P + "ملف-خارج") }
no("write through outer link") { try g.write(P + "للخارج/كتب.txt", Data("x".utf8)) }
no("write outer file link") { try g.write(P + "ملف-خارج", Data("x".utf8)) }
no("write through broken link") { try g.write(P + "مكسور", Data("x".utf8)) }
no("mkdir through broken link") { try g.mkdir(P + "مكسور") }
no("mkdir outside") { try g.mkdir(P + "للخارج/مجلد") }
no("delete outside") { try g.delete(P + "للخارج/سر.txt", recursive: true) }
no("rename to outside") { try g.rename(P + "أ.txt", to: P + "للخارج/أ.txt", overwrite: true) }
no("rename to other folder") { try g.rename(P + "أ.txt", to: "/مشروع-خارج/أ.txt", overwrite: true) }
no("rename from outside") { try g.rename(P + "للخارج/سر.txt", to: P + "سر.txt", overwrite: true) }
no("list outside") { _ = try g.list(P + "للخارج") }
no("delete root") { try g.delete("/مشروع", recursive: true) }
no("rename root") { try g.rename("/مشروع", to: P + "س", overwrite: true) }
no("delete full folder", "NotEmpty") { try g.delete(P + "مجلد", recursive: false) }
ok("full folder intact") { get(root + "/مجلد/ب.txt") == "اثنان" }
ok("delete empty folder") { try g.delete(P + "فارغ", recursive: false); return !fm.fileExists(atPath: root + "/فارغ") }
ok("outside untouched") { try fm.contentsOfDirectory(atPath: out) == ["سر.txt"] && get(out + "/سر.txt") == "سر" }
ok("list kinds") { let l = Dictionary(uniqueKeysWithValues: try g.list("/مشروع").map { ($0.name, ($0.dir, $0.link)) }); return l["مجلد"]! == (true, false) && l["للداخل"]! == (true, true) && l["للخارج"]! == (false, true) && l["أ.txt"]! == (false, false) }
// جذور webview
let R = [P + "موارد"]
ok("webview inside root") { try g.target(P + "موارد/ص.txt", within: R).hasSuffix("/موارد/ص.txt") }
no("webview outside root") { _ = try g.target(P + "أ.txt", within: R) }
no("webview link to folder") { _ = try g.target(P + "موارد/للمجلد/أ.txt", within: R) }
no("webview no roots") { _ = try g.target(P + "أ.txt", within: []) }
no("webview sibling prefix") { try g.mkdir(P + "موارد-2"); try g.write(P + "موارد-2/س", Data()); _ = try g.target(P + "موارد-2/س", within: R) }
// الكتابة
ok("write keeps mode") { chmod(root + "/أ.txt", 0o600); try g.write(P + "أ.txt", Data("جديد".utf8)); return get(root + "/أ.txt") == "جديد" && PathGuard.info(root + "/أ.txt")!.st_mode & 0o777 == 0o600 }
ok("write replaces, never truncates") { let i = PathGuard.info(root + "/أ.txt")!.st_ino; try g.write(P + "أ.txt", Data("آخر".utf8)); return PathGuard.info(root + "/أ.txt")!.st_ino != i }
ok("no leftovers") { try !fm.contentsOfDirectory(atPath: root).contains { $0.hasPrefix(".mihrab-tmp-") } }
ok("name bytes kept") { let n = "\u{0623}-\u{0627}\u{0654}.txt"; try g.write(P + n, Data()); return try g.list("/مشروع").contains { Array($0.name.utf8) == Array(n.utf8) } }
// التسمية
no("rename without overwrite", "FileExists") { try g.rename(P + "أ.txt", to: P + "مجلد/ب.txt", overwrite: false) }
ok("rename hamza forms keeps file") { try g.write(P + "\u{0623}س.txt", Data("هنا".utf8)); try g.rename(P + "\u{0623}س.txt", to: P + "\u{0627}\u{0654}س.txt", overwrite: false); return try g.read(P + "\u{0627}\u{0654}س.txt") == Data("هنا".utf8) }
no("rename over own parent") { try g.rename(P + "مجلد/ب.txt", to: P + "مجلد", overwrite: true) }
ok("parent intact") { get(root + "/مجلد/ب.txt") == "اثنان" }
ok("rename over folder") { try g.mkdir(P + "ج"); try g.write(P + "ج/١", Data("١".utf8)); try g.mkdir(P + "د"); try g.write(P + "د/٢", Data()); try g.rename(P + "ج", to: P + "د", overwrite: true); return get(root + "/د/١") == "١" && !fm.fileExists(atPath: root + "/د/٢") }
ok("delete link, not target") { try g.delete(P + "للخارج", recursive: true); return get(out + "/سر.txt") == "سر" && PathGuard.info(root + "/للخارج") == nil }
// رابط يظهر بين الفحص والقراءة
no("link swapped after check") { let r = try g.target(P + "مجلد/ب.txt"); precondition(Darwin.rename(root + "/مجلد", root + "/مجلد-قديم") == 0); put(out + "/ب.txt", "مسروق"); link(out, root + "/مجلد"); _ = try PathGuard.read(r) }
try fm.removeItem(atPath: top)
print("guard tests: \(count - failed)/\(count)"); exit(failed == 0 ? 0 : 1)
