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
ok("rename over folder leaves nothing beside") { try !fm.contentsOfDirectory(atPath: root).contains { $0 == "ج" || $0.hasPrefix(".mihrab-tmp-") } }
ok("rename file over folder") { try g.write(P + "ملف", Data("م".utf8)); try g.mkdir(P + "هـ"); try g.write(P + "هـ/٣", Data()); try g.rename(P + "ملف", to: P + "هـ", overwrite: true); return get(root + "/هـ") == "م" && PathGuard.info(root + "/ملف") == nil }
// الاسم الجانبي أطول من حد النظام هنا، فيفشل إبعاد القديم بعد التبديل: خطأ، والمجلدان كما كانا
do {
    var rel = "طويل"; while (root + "/" + rel).utf8.count < 800 { rel += "/" + String(repeating: "x", count: 150) }
    rel += "/" + String(repeating: "x", count: 999 - (root + "/" + rel).utf8.count); let at = root + "/" + rel
    for (d, f) in [("ج", "جديد"), ("د", "قديم")] { try fm.createDirectory(atPath: at + "/" + d, withIntermediateDirectories: true); put(at + "/" + d + "/١", f) }
    no("replacement that cannot finish", "Unavailable: posix 63") { try g.rename(P + rel + "/ج", to: P + rel + "/د", overwrite: true) }
    ok("both folders as they were") { get(at + "/ج/١") == "جديد" && get(at + "/د/١") == "قديم" }
}
// للقراءة فقط
no("write over read-only file") { put(root + "/ثابت", "ث"); chmod(root + "/ثابت", 0o444); try g.write(P + "ثابت", Data("x".utf8)) }
ok("read-only file intact and known") { try get(root + "/ثابت") == "ث" && g.attributes(P + "ثابت").readonly && !g.attributes(P + "أ.txt").readonly && !g.attributes(P + "مجلد").readonly }
// بقايا حفظ انقطع
func leftover(_ n: String, days: Double, dir: Bool = false) { let p = root + "/" + n; if dir { try! fm.createDirectory(atPath: p, withIntermediateDirectories: true) } else { put(p, "ب") }; try! fm.setAttributes([.modificationDate: Date(timeIntervalSinceNow: -days * 86400)], ofItemAtPath: p) }
let T1 = ".mihrab-tmp-" + UUID().uuidString, T2 = ".mihrab-tmp-" + UUID().uuidString, T3 = ".mihrab-tmp-" + UUID().uuidString, T4 = ".mihrab-tmp-ملاحظات"
// تاريخ التعديل قديم والملف وصل الآن: ليس بقية قديمة. ثم نقصر اليوم إلى ثانية وننتظر
leftover(T1, days: 2); leftover(T3, days: 2, dir: true); put(root + "/" + T3 + "/داخل", "ق"); leftover(T4, days: 2)
_ = try g.list("/مشروع"); ok("fresh leftover kept") { PathGuard.info(root + "/" + T1) != nil && PathGuard.info(root + "/" + T3) != nil }
PathGuard.day = 1; sleep(3); leftover(T2, days: 2)
let shown = try g.list("/مشروع").map(\.name)
PathGuard.day = 86400
ok("old leftover removed") { PathGuard.info(root + "/" + T1) == nil && PathGuard.info(root + "/" + T3) == nil }
ok("the newer one kept") { PathGuard.info(root + "/" + T2) != nil }
ok("file of the user kept and shown") { PathGuard.info(root + "/" + T4) != nil && shown.contains(T4) }
ok("leftovers hidden") { !shown.contains(T1) && !shown.contains(T2) }
// ملف يمسكه تطبيق آخر: لا ننتظر بلا نهاية، ولا تقع الكتابة بعد أن قلنا إنها لم تقع
do {
    let u = URL(fileURLWithPath: root + "/مشغول"); put(u.path, "أصل"); let held = DispatchSemaphore(value: 0), free = DispatchSemaphore(value: 0)
    DispatchQueue.global().async { NSFileCoordinator().coordinate(writingItemAt: u, options: [], error: nil) { _ in held.signal(); free.wait() } }
    held.wait(); DispatchQueue.global().asyncAfter(deadline: .now() + 8) { free.signal() }; let t = Date()
    no("busy file", "Unavailable: no answer") { _ = try coordinated(u, write: [], limit: 1) { put(u.path, "متأخر"); return true } }
    ok("busy file: given up in time") { -t.timeIntervalSinceNow < 4 }
    sleep(8); ok("busy file: no late write") { get(u.path) == "أصل" }
    ok("free file: work done") { try coordinated(u, write: [], limit: 5) { put(u.path, "جديد"); return true } as? Bool == true && get(u.path) == "جديد" }
    no("work refused: its own reason") { _ = try coordinated(u, write: nil, limit: 5) { throw BridgeError(code: "NoPermissions") } }
}
// انتظار محدود
ok("answer in time") { within(5) { 7 } == 7 }
ok("no answer: goes on, and the late answer is let go") {
    let late = DispatchSemaphore(value: 0), t = Date(); var got = 0
    let r: Int? = within(0.3, late: { got = $0; late.signal() }) { Thread.sleep(forTimeInterval: 1.5); return 7 }
    return r == nil && -t.timeIntervalSinceNow < 1.2 && late.wait(timeout: .now() + 5) == .success && got == 7 }
// ملف ينزله المستخدم في مجلد يختاره
do {
    let d = top + "/تنزيل"; try fm.createDirectory(atPath: d, withIntermediateDirectories: true); let hamza = "\u{0623}\u{0633}.md"
    func add(_ n: String, _ t: String) throws -> String { try PathGuard.addNew(Data(t.utf8), as: n, in: d) }
    ok("download: name kept byte by byte") { _ = try add(hamza, "١"); return try fm.contentsOfDirectory(atPath: d).map { Array($0.utf8) } == [Array(hamza.utf8)] }
    ok("download: a taken name is not replaced") { try add(hamza, "٢") == "\u{0623}\u{0633} 2.md" && add(hamza, "٣") == "\u{0623}\u{0633} 3.md" && get(d + "/" + hamza) == "١" }
    ok("download: a link is not followed") { link(out + "/نزل.txt", d + "/نزل.txt"); return try add("نزل.txt", "س") == "نزل 2.txt" && PathGuard.info(out + "/نزل.txt") == nil }
    ok("download: stays in the folder") { try add("../هارب.txt", "س") == "هارب.txt" && add("..", "س") == "ملف" && add(".gitignore", "س") == ".gitignore" && add(".gitignore", "س") == ".gitignore 2" }
    // شرطة تليها علامة مركبة: حرف واحد عند Swift
    ok("download: a mark after the slash does not hide it") { try add("../\u{0301}مخفي.txt", "س") == "\u{0301}مخفي.txt" && !fm.contentsOfDirectory(atPath: top).contains { $0.contains("مخفي") } }
    ok("download: no half file under the full name") {
        var before = false, side = false
        _ = try PathGuard.addNew(Data("كامل".utf8), as: "تام.txt", in: d) { before = PathGuard.info(d + "/تام.txt") != nil; side = ((try? fm.contentsOfDirectory(atPath: d)) ?? []).contains { PathGuard.ours($0) } }
        return try !before && side && get(d + "/تام.txt") == "كامل" && !fm.contentsOfDirectory(atPath: d).contains { PathGuard.ours($0) } }
}
// اسم يبدأ بعلامة مركبة: الملف الجانبي يبقى داخل المجلد المختار، والمجلد نفسه يُعرف باسمه
ok("save beside a name that starts with a mark") {
    var inside = false, above = true; let n = "\u{0301}علامة.txt"; func side(_ d: String) -> Bool { ((try? fm.contentsOfDirectory(atPath: d)) ?? []).contains { PathGuard.ours($0) } }
    try g.write(P + n, Data("س".utf8)) { inside = side(root); above = side(top) }
    return inside && !above && get(root + "/" + n) == "س"
}
ok("a folder whose name starts with a mark") { let d = top + "/\u{0301}مجلد"; try fm.createDirectory(atPath: d, withIntermediateDirectories: true); put(d + "/أ.txt", "س"); return String(decoding: try PathGuard(id: "a2", folder: d).read("/\u{0301}مجلد/أ.txt"), as: UTF8.self) == "س" }
// رابط يظهر بين الفحص والقراءة
no("link swapped after check") { let r = try g.target(P + "مجلد/ب.txt"); precondition(Darwin.rename(root + "/مجلد", root + "/مجلد-قديم") == 0); put(out + "/ب.txt", "مسروق"); link(out, root + "/مجلد"); _ = try PathGuard.read(r) }
try fm.removeItem(atPath: top)
print("guard tests: \(count - failed)/\(count)"); exit(failed == 0 ? 0 : 1)
