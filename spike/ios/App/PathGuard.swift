// حدود المجلد المفتوح. بلا UIKit، لتختبره GuardTests على الحاسوب.
// كل مسار يحل إلى موضعه الحقيقي أولًا، ثم تعمل العملية على ذلك الموضع لا على الاسم الذي طلب.
import Foundation

struct BridgeError: Error, Equatable {
    let code: String
    static func posix(_ e: Int32 = errno) -> BridgeError {
        switch e {
        case ENOENT, ENOTDIR: return .init(code: "FileNotFound")
        case EACCES, EPERM, ELOOP: return .init(code: "NoPermissions")
        case EEXIST: return .init(code: "FileExists")
        case ENOTEMPTY: return .init(code: "NotEmpty")
        case EISDIR: return .init(code: "FileIsADirectory")
        default: return .init(code: "Unavailable: posix \(e)")
        }
    }
}

private final class Answer<T> { let lock = NSLock(), done = DispatchSemaphore(value: 0); var value: T?, over = false }
/// ينتظر جواب خدمة قد لا تجيب أبدًا، كمجلد سحابي معلق، ثم يمضي. والجواب المتأخر يذهب إلى late، ليترك ما أخذه.
func within<T>(_ seconds: Double, late: @escaping (T) -> Void = { _ in }, _ work: @escaping () -> T) -> T? {
    let b = Answer<T>()
    DispatchQueue.global(qos: .userInitiated).async {
        let v = work()
        let tooLate = b.lock.withLock { () -> Bool in if !b.over { b.value = v }; return b.over }
        if tooLate { late(v) } else { b.done.signal() }
    }
    _ = b.done.wait(timeout: .now() + seconds)
    return b.lock.withLock { () -> T? in b.over = b.value == nil; return b.value }
}

/// عملية بتنسيق النظام مع التطبيقات الأخرى وخدمات السحابة. إن لم يأت الدور في المهلة ألغينا الانتظار، ولا تبدأ العملية بعدها،
/// فلا يقع حفظ قديم فوق حفظ أحدث. وما بدأ منها يكمل.
func coordinated(_ url: URL, write: NSFileCoordinator.WritingOptions?, limit: Double, _ work: @escaping () throws -> Any) throws -> Any {
    let c = NSFileCoordinator(); var ce: NSError?, result: Result<Any, Error>?
    let stop = DispatchWorkItem { c.cancel() }
    DispatchQueue.global(qos: .userInitiated).asyncAfter(deadline: .now() + limit, execute: stop); defer { stop.cancel() }
    let body: (URL) -> Void = { _ in result = Result(catching: work) }
    if let write { c.coordinate(writingItemAt: url, options: write, error: &ce, byAccessor: body) } else { c.coordinate(readingItemAt: url, options: [], error: &ce, byAccessor: body) }
    if let result { return try result.get() }
    if let ce, !(ce.domain == NSCocoaErrorDomain && ce.code == NSUserCancelledError) { throw ce }
    throw BridgeError(code: "Unavailable: no answer")
}

struct PathGuard {
    let id: String, name: String, base: String
    init(id: String, folder: String) throws { self.id = id; base = try Self.real(folder); name = Self.cut(base).name }
    /// المجلد بشرطته، ثم الاسم. بالبايتات: شرطة تليها علامة مركبة حرف واحد عند Swift، فلا يراها فاصلًا.
    private static func cut(_ p: String) -> (dir: String, name: String) { let u = p.utf8, i = u.index(after: u.lastIndex(of: 0x2F)!); return (String(decoding: u[..<i], as: UTF8.self), String(decoding: u[i...], as: UTF8.self)) }

    static func real(_ p: String) throws -> String {
        // من ملف مفتوح لا بـrealpath: تلك تقرأ كل مجلد فوقه، وقد لا يسمح الجهاز بذلك فوق مجلد مختار
        let fd = open(p, O_EVTONLY | O_NONBLOCK | O_CLOEXEC)
        guard fd >= 0 else { throw BridgeError.posix() }
        defer { close(fd) }
        var b = [CChar](repeating: 0, count: Int(MAXPATHLEN))
        guard fcntl(fd, F_GETPATH, &b) == 0 else { throw BridgeError.posix() }
        return String(cString: b)
    }
    static func info(_ p: String) -> stat? { var s = stat(); return lstat(p, &s) == 0 ? s : nil }
    static func kind(_ s: stat) -> mode_t { s.st_mode & S_IFMT }

    /// المقارنة بالبايتات: حرف مركب بعد الشرطة لا يخفيها.
    static func under(_ p: String, _ dir: String) -> Bool { p.utf8.starts(with: (dir + "/").utf8) }
    private func contained(_ p: String) throws -> String {
        guard p == base || Self.under(p, base) else { throw BridgeError(code: "NoPermissions") }
        return p
    }
    /// أجزاء المسار بعد اسم المجلد.
    private func parts(_ path: String) throws -> [String] {
        let p = path.utf8.split(separator: 0x2F).map { String(decoding: $0, as: UTF8.self) }
        guard p.first == name, !p.contains(where: { Array($0.utf8) == [0x2E] || Array($0.utf8) == [0x2E, 0x2E] || $0.utf8.contains(0) }) else { throw BridgeError(code: "NoPermissions") }
        return Array(p.dropFirst())
    }
    /// الاسم نفسه، ولو كان رابطًا: للحذف والتسمية. وجذر المجلد لا يحذف ولا يسمى.
    func entry(_ path: String) throws -> String {
        let p = try parts(path)
        guard let last = p.last else { throw BridgeError(code: "NoPermissions") }
        return try contained(Self.real(([base] + p.dropLast()).joined(separator: "/"))) + "/" + last
    }
    /// ما يشير إليه الاسم: للقراءة والكتابة. والرابط المكسور مرفوض، لأن الكتابة عبره تنشئ ملفًا حيث يشير.
    func target(_ path: String) throws -> String {
        if try parts(path).isEmpty { return base }
        let e = try entry(path)
        guard let s = Self.info(e), Self.kind(s) == S_IFLNK else { return e }
        guard let r = try? Self.real(e) else { throw BridgeError(code: "NoPermissions") }
        return try contained(r)
    }
    /// ملف لـwebview: داخل أحد جذوره.
    func target(_ path: String, within roots: [String]) throws -> String {
        let r = try Self.real(target(path))
        for root in roots { if let b = try? Self.real(target(root)), Self.under(r, b) { return r } }
        throw BridgeError(code: "NoPermissions")
    }

    // MARK: العمليات
    func attributes(_ path: String) throws -> (dir: Bool, link: Bool, size: Int, mtime: Double, ctime: Double, readonly: Bool) {
        let link = (try? entry(path)).flatMap(Self.info).map { Self.kind($0) == S_IFLNK } ?? false
        let at = try target(path)
        guard let s = Self.info(at) else { throw BridgeError.posix() }
        func ms(_ t: timespec) -> Double { Double(t.tv_sec) * 1000 + (Double(t.tv_nsec) / 1e6).rounded(.down) }
        return (Self.kind(s) == S_IFDIR, link, Int(s.st_size), ms(s.st_mtimespec), ms(s.st_birthtimespec), Self.kind(s) == S_IFREG && access(at, W_OK) != 0)
    }
    func list(_ path: String) throws -> [(name: String, dir: Bool, link: Bool)] {
        let d = try target(path)
        guard let h = opendir(d) else { throw BridgeError.posix() }
        var out: [(name: String, dir: Bool, link: Bool)] = [], left: [String] = []
        defer { closedir(h); left.forEach { Self.sweep(d + "/" + $0) } } // بعد السرد: الحذف في وسطه قد يخفي أسماء أخرى
        while let e = readdir(h) {
            let n = withUnsafePointer(to: &e.pointee.d_name) { $0.withMemoryRebound(to: CChar.self, capacity: Int(e.pointee.d_namlen) + 1) { String(cString: $0) } }
            if n == "." || n == ".." { continue }
            if Self.ours(n) { left.append(n); continue }
            guard let s = Self.info(d + "/" + n) else { continue }
            let link = Self.kind(s) == S_IFLNK
            let to = link ? (try? target(path + "/" + n)).flatMap(Self.info) : s
            out.append((n, to.map { Self.kind($0) == S_IFDIR } ?? false, link))
        }
        return out
    }
    /// يفتح الموضع الذي فحص. إن صار أي جزء منه رابطًا بعد الفحص فالفتح يفشل.
    static func read(_ real: String) throws -> Data {
        let fd = open(real, O_RDONLY | O_NOFOLLOW_ANY | O_CLOEXEC)
        guard fd >= 0 else { throw BridgeError.posix() }
        let h = FileHandle(fileDescriptor: fd, closeOnDealloc: true)
        var s = Darwin.stat()
        guard fstat(fd, &s) == 0, kind(s) != S_IFDIR else { throw BridgeError(code: "FileIsADirectory") }
        return try h.readToEnd() ?? Data()
    }
    func read(_ path: String) throws -> Data { try Self.read(target(path)) }

    /// يكتب ملفًا جانبيًا ثم يبدله، فإن أغلق التطبيق في الوسط بقي القديم كاملًا.
    func write(_ path: String, _ data: Data, beforeSwap: () -> Void = {}) throws {
        let to = try target(path), old = Self.info(to)
        if let old, Self.kind(old) == S_IFDIR { throw BridgeError(code: "FileIsADirectory") }
        // التبديل لا يسأل عن إذن الملف نفسه، فنسأل نحن: ملف للقراءة فقط لا يُستبدل
        if old != nil, access(to, W_OK) != 0 { throw BridgeError.posix() }
        let tmp = Self.aside(to)
        let fd = open(tmp, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW_ANY | O_CLOEXEC, 0o644)
        guard fd >= 0 else { throw BridgeError.posix() }
        let h = FileHandle(fileDescriptor: fd, closeOnDealloc: false)
        do {
            if let old { fchmod(fd, old.st_mode & 0o7777); copyfile(to, tmp, nil, copyfile_flags_t(COPYFILE_XATTR)) }
            try h.write(contentsOf: data); try h.synchronize(); try h.close(); beforeSwap()
            guard Darwin.rename(tmp, to) == 0 else { throw BridgeError.posix() }
        } catch { try? h.close(); unlink(tmp); throw error }
    }
    /// ملف جديد في مجلد اختاره المستخدم، باسمه كما هو. والاسم المأخوذ لا يُستبدل: يصير «اسم 2». يعيد الاسم الذي كُتب.
    /// يُكتب جانبًا ثم يأخذ اسمه كاملًا، فإن أغلق التطبيق في الوسط لم يبق نصف ملف باسم يبدو تامًا.
    static func addNew(_ data: Data, as wanted: String, in dir: String, beforeName: () -> Void = {}) throws -> String {
        // القسمة بالبايتات: شرطة تليها علامة مركبة حرف واحد عند Swift، فلا يراها فاصلًا
        let last = wanted.utf8.split(separator: 0x2F).last.map { String(decoding: $0, as: UTF8.self) } ?? "", name = ["", ".", ".."].contains(last) ? "ملف" : last
        let dot = name.lastIndex(of: ".").flatMap { $0 > name.startIndex ? $0 : nil } ?? name.endIndex
        let tmp = Self.aside(dir + "/"), fd = open(tmp, O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC, 0o644)
        guard fd >= 0 else { throw BridgeError.posix() }
        let h = FileHandle(fileDescriptor: fd, closeOnDealloc: false)
        do {
            try h.write(contentsOf: data); try h.synchronize(); try h.close(); beforeName()
            for n in 1..<1000 {
                let at = n == 1 ? name : "\(name[..<dot]) \(n)\(name[dot...])", to = dir + "/" + at
                if renamex_np(tmp, to, UInt32(RENAME_EXCL)) == 0 { return at }
                if errno == EEXIST { continue }
                // قرص لا يعرف هذا الطلب، كذاكرة خارجية: نسأل ثم نسمي
                guard errno == ENOTSUP || errno == EINVAL else { throw BridgeError.posix() }
                if Self.info(to) != nil { continue }
                guard Darwin.rename(tmp, to) == 0 else { throw BridgeError.posix() }
                return at
            }
            throw BridgeError(code: "FileExists")
        } catch { try? h.close(); unlink(tmp); throw error }
    }
    func mkdir(_ path: String) throws { guard Darwin.mkdir(try target(path), 0o755) == 0 else { throw BridgeError.posix() } }

    func delete(_ path: String, recursive: Bool) throws {
        let e = try entry(path)
        guard let s = Self.info(e) else { throw BridgeError.posix() }
        if Self.kind(s) != S_IFDIR { guard unlink(e) == 0 else { throw BridgeError.posix() } }
        else if recursive { try FileManager.default.removeItem(atPath: e) }
        else { guard rmdir(e) == 0 else { throw BridgeError.posix() } }
    }
    func rename(_ path: String, to other: String, overwrite: Bool) throws {
        let a = try entry(path), b = try entry(other)
        guard let sa = Self.info(a) else { throw BridgeError.posix() }
        func move(_ x: String, _ y: String) throws { guard Darwin.rename(x, y) == 0 else { throw BridgeError.posix() } }
        // اسمان لملف واحد (همزة بصورتين، أو حالة أحرف): تسمية لا استبدال
        guard let sb = Self.info(b), !(sa.st_ino == sb.st_ino && sa.st_dev == sb.st_dev) else { return try move(a, b) }
        guard overwrite else { throw BridgeError(code: "FileExists") }
        guard !Self.under(a, b), !Self.under(b, a) else { throw BridgeError(code: "NoPermissions") }
        if Self.kind(sa) != S_IFDIR, Self.kind(sb) != S_IFDIR { return try move(a, b) }
        // مجلد مكان مجلد: يتبادلان الاسم في خطوة واحدة، فلو أُغلق التطبيق في الوسط لم يضع أي منهما
        guard renamex_np(a, b, UInt32(RENAME_SWAP)) == 0 else { throw BridgeError.posix() }
        // القديم صار باسم المصدر. نبعده باسم جانبي ثم نحذفه: لو بقي باسم المصدر لأعادته محاولة ثانية وحذفت الجديد
        let old = Self.aside(a)
        // إن لم يمكن إبعاده أعدنا الاسمين كما كانا، فالخطأ يعني أن شيئًا لم يتغير
        do { try move(a, old) } catch { _ = renamex_np(a, b, UInt32(RENAME_SWAP)); throw error }
        try? FileManager.default.removeItem(atPath: old)
    }
    private static let mark = ".mihrab-tmp-"
    private static func aside(_ p: String) -> String { cut(p).dir + mark + UUID().uuidString }
    static func ours(_ name: String) -> Bool { name.hasPrefix(mark) && UUID(uuidString: String(name.dropFirst(mark.count))) != nil }
    /// حفظ انقطع في وسطه يترك ملفًا جانبيًا، والملف الأصلي كامل. واستبدال انقطع يترك مجلدًا قديمًا طلب المستخدم استبداله. نحذف ما مضى عليه يوم: الأحدث قد يكون حفظًا جاريًا من جهاز آخر في مجلد سحابي.
    private static func sweep(_ p: String) {
        guard let s = info(p), time(nil) - s.st_ctimespec.tv_sec > day else { return }
        try? FileManager.default.removeItem(atPath: p)
    }
    /// العمر من آخر تغيير للاسم أو المحتوى (ctime)، لا من تاريخ يحمله الملف معه. متغير لتختبره GuardTests.
    static var day = 86400
}
