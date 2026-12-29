// جسر الملفات: رسائل من الإطار الرئيسي وحده، ولا عنوان له تناديه إضافة. الحدود في PathGuard.
import UIKit
import WebKit
import UniformTypeIdentifiers
import FileProvider

/// يختار المستخدم مجلدًا لما نزّله. لا نستعمل نافذة الحفظ من آبل: قيس أنها تضع علامات اتجاه داخل الاسم العربي على القرص.
final class Export: NSObject, UIDocumentPickerDelegate {
    typealias File = (data: Data, name: String)
    private(set) var files: [File]
    private let end: (URL?, [File]) -> Void, lost: ([File]) -> Void
    private var asked: Date?, shown = false, closed = 0, done = false
    @MainActor private static var dropped = false
    weak var question: UIAlertController?
    private weak var picker: UIDocumentPickerViewController?
    init(_ files: [File], _ end: @escaping (URL?, [File]) -> Void, lost: @escaping ([File]) -> Void) { self.files = files; self.end = end; self.lost = lost }
    var title: String { files.count == 1 ? "أين تحفظ «\(files[0].name)»؟" : "أين تحفظ الملفات؟ عددها \(files.count)" }
    /// ملف وصل والسؤال ظاهر لم يُجب بعد: ينضم إليه، فلا يُسأل المستخدم مرتين.
    func join(_ f: File) -> Bool { guard asked == nil else { return false }; files.append(f); question?.title = title; return true }
    func show(on top: UIViewController) {
        asked = Date(); let p = UIDocumentPickerViewController(forOpeningContentTypes: [.folder]); p.delegate = self; picker = p; watch()
        top.present(p, animated: true) { self.shown = true; Log.line("export shown \(self.files.count)") }
    }
    /// منتق أُغلق ومضت ثلاث ثوان بلا جواب، أو لم يعرضه النظام في ثلاثين: نسأل من جديد، فلا تضيع الملفات بصمت.
    private func watch() {
        DispatchQueue.main.asyncAfter(deadline: .now() + 1) { [weak self] in
            guard let self else { return }; guard !self.done, let asked = self.asked else { return }
            closed = shown && picker?.presentingViewController == nil ? closed + 1 : 0
            guard closed > 3 || !shown && -asked.timeIntervalSinceNow > 30 else { watch(); return }
            done = true; picker?.dismiss(animated: false); Log.line("export asked again \(files.count)"); lost(files)
        }
    }
    private func close(_ u: URL?) { guard !done else { Log.line("late export answer ignored"); return }; done = true; end(u, files) }
    func documentPicker(_ c: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
        if files.count == 1, !Self.dropped, FileBridge.fake("lost") { Self.dropped = true; Log.line("export answer dropped"); return }
        close(urls.first)
    }
    func documentPickerWasCancelled(_ c: UIDocumentPickerViewController) { Log.line("export cancelled"); close(nil) }
}

final class FileBridge: NSObject, WKScriptMessageHandlerWithReply, UIDocumentPickerDelegate {
    weak var presenter: UIViewController?
    private var picking: (picker: UIDocumentPickerViewController, reply: (Any?, String?) -> Void, asked: Date?, shown: Bool)?
    private let queue = DispatchQueue(label: "files")
    private let lock = NSLock()
    private var opened: PathGuard?, scoped: URL?, refused = false
    /// المجلد المفتوح في هذه الصفحة. لا يتبدل إلا مع صفحة جديدة، فلا يقع حفظ متأخر في مجلد آخر.
    var folder: PathGuard? { lock.withLock { opened } }

    // MARK: المجلدات المعروفة: لكل منها معرف ثابت، فمجلدان بالاسم نفسه لا يختلطان
    private struct Known: Codable { var id: String; var bookmark: Data }
    private let store = UserDefaults.standard
    private var known: [Known] {
        get { store.data(forKey: "folders").flatMap { try? JSONDecoder().decode([Known].self, from: $0) } ?? [] }
        set { store.set(try? JSONEncoder().encode(newValue), forKey: "folders") }
    }
    /// موضع مجلد معروف. الإذن نأخذه ونتركه هنا، ولا نترك للنظام أن يبدأه من نفسه فيتراكم.
    private static func place(_ k: Known) -> String? {
        var stale = false; guard let u = try? URL(resolvingBookmarkData: k.bookmark, options: .withoutImplicitStartAccessing, bookmarkDataIsStale: &stale) else { return nil }
        let ok = u.startAccessingSecurityScopedResource(); defer { if ok { u.stopAccessingSecurityScopedResource() } }
        return try? PathGuard.real(u.path)
    }
    /// يقرأ القائمة ويكتبها معًا: خيطان لا يمحو أحدهما ما كتبه الآخر.
    private let listLock = NSLock()
    private func remember(_ id: String, _ mark: Data) { listLock.withLock { var all = known; if let i = all.firstIndex(where: { $0.id == id }) { all[i].bookmark = mark } else { all.append(Known(id: id, bookmark: mark)) }; known = all } }

    /// صفحة جديدة بدأت: يفتح المجلد المختار، ويترك إذن السابق.
    private func activate() {
        scoped?.stopAccessingSecurityScopedResource(); scoped = nil
        lock.withLock { opened = nil } // الرسالة والموارد لا ترى المجلد السابق
        var next: PathGuard?, source = "none", miss = Miss.other
        if stage == "files" {
            // فحوص تكتب وتحذف: مجلد التطبيق الداخلي دائمًا، لا مجلد فتحه المستخدم من قبل
            let u = documents.appendingPathComponent("مشروع"); try? FileManager.default.createDirectory(at: u, withIntermediateDirectories: true)
            #if !targetEnvironment(simulator)
            Self.plant(u.path)
            #endif
            next = try? PathGuard(id: "container", folder: u.path); source = "container"
        } else if let id = store.string(forKey: "current"), let k = known.first(where: { $0.id == id }) {
            source = "bookmark failed"
            let again = retried
            // المهلة لكل المحاولات معًا: مجلد سحابي معلق لا يحبس النافذة. وإن فُتح بعدها تركنا إذنه
            let got = within(10, late: { (r: Resolved) in if r.ok { r.url?.stopAccessingSecurityScopedResource() }; Log.line("late folder released scoped=\(r.ok)") }) { Self.resolve(k, again) }
            if let got {
                miss = got.miss
                if let g = got.guarded {
                    next = g; source = "bookmark scoped=\(got.ok) readable=true"; if got.ok { scoped = got.url }
                    if let mark = got.renewed { remember(id, mark); Log.line("bookmark renewed") }
                }
            } else { Log.line("bookmark: no answer in 10 s") }
            count(refused: next == nil ? miss == .refused && processRefused() : Self.fake("refuseall"))
            if next == nil { tellNotOpened(miss, URL.resourceValues(forKeys: [.nameKey], fromBookmarkData: k.bookmark)?.name) }
        }
        lock.withLock { opened = next; refused = next == nil && miss == .refused }
        if let l = try? FileManager.default.contentsOfDirectory(atPath: documents.path + "/مشروع-خارج") { Log.line("outside contains \(l.sorted().joined(separator: ","))") }
        Log.line("folder root=\(next?.name ?? "-") id=\(next?.id ?? "-") source=\(source)")
    }

    private struct Resolved { var guarded: PathGuard?, url: URL?, ok = false, renewed: Data?, miss = Miss.other }
    /// خدمة ملفات آبل قد لا تكون جاهزة لحظة الإطلاق (خطأ 4101)، فنحاول أربع مرات ثم نخبر المستخدم. ولا ننتظر حيث لا ينفع الانتظار.
    private static func resolve(_ k: Known, _ again: Bool) -> Resolved {
        var r = Resolved()
        if fake("hang"), !again { Thread.sleep(forTimeInterval: 25) }
        for n in 0..<4 {
            if n > 0 { Thread.sleep(forTimeInterval: 0.5) }
            do {
                var stale = false
                if fake("refuse") { throw NSError(domain: NSCocoaErrorDomain, code: NSFileReadNoPermissionError) }
                if fake("busy"), !again { throw NSError(domain: NSCocoaErrorDomain, code: 4101) }
                let u = try URL(resolvingBookmarkData: k.bookmark, options: .withoutImplicitStartAccessing, bookmarkDataIsStale: &stale), ok = u.startAccessingSecurityScopedResource()
                do { r.guarded = try PathGuard(id: k.id, folder: u.path) } catch { if ok { u.stopAccessingSecurityScopedResource() }; throw error }
                r.url = u; r.ok = ok; if stale { r.renewed = try? u.bookmarkData() }
                return r
            } catch { Log.line("bookmark error try=\(n) \(error as NSError)"); r.miss = Miss(error as NSError); if r.miss != .other { break } }
        }
        return r
    }

    /// لماذا لم يفتح المجلد المحفوظ؟
    private enum Miss: String {
        /// رفضت خدمة ملفات آبل هذه العملية كلها، ويحدث ذلك بعد تثبيت جديد. لا تنفع إعادة المحاولة (45 ثانية)، ولا الخلفية والعودة.
        /// ينفع إغلاق التطبيق وفتحه، وقد يلزم مرتين.
        case refused
        /// أغلق المستخدم المنتقي في عملية مرفوضة. المنتقي فيها يبدو سليمًا، وزر «فتح» لا يفعل شيئًا.
        case unanswered
        /// اختار المستخدم مجلدًا ولم يصل جوابه في المهلة. لم يُحفظ بعد، فإعادة تحميل الصفحة تفتح المجلد السابق لا هذا.
        case late
        case gone, other
        init(_ e: NSError) {
            switch (e.domain, e.code) {
            case (NSCocoaErrorDomain, NSFileReadNoPermissionError): self = .refused
            case (NSFileProviderErrorDomain, -1005), (NSCocoaErrorDomain, NSFileNoSuchFileError), (NSCocoaErrorDomain, NSFileReadNoSuchFileError): self = .gone
            default: self = .other
            }
        }
    }
    /// عطل نصنعه في المحاكي وحده، لنفحص الرسالة في كل جولة ولا ننتظر أن يقع من نفسه.
    static func fake(_ name: String) -> Bool {
        #if targetEnvironment(simulator)
        return UserDefaults.standard.bool(forKey: name)
        #else
        return false
        #endif
    }

    private var retried = false
    var reload: () -> Void = {}
    /// لا تظهر نافذة فارغة بلا سبب: المستخدم يعرف أن مجلده لم يفتح، وماذا يفعل.
    private func tellNotOpened(_ why: Miss, _ name: String?) {
        let it = name.map { "«\($0)»" } ?? "المجلد"
        let title: String, text: String
        switch why {
        case .refused: (title, text) = ("أعد فتح محراب", "لم يسمح النظام بفتح \(it) هذه المرة. أغلق محراب من مبدّل التطبيقات، ثم افتحه من جديد. وإن عادت الرسالة بعد مرتين، فاختر المجلد من جديد. لم يغيّر محراب شيئًا في مجلدك.")
        case .unanswered: (title, text) = ("أعد فتح محراب", "لم يصل إلى محراب أي مجلد. إن ضغطت «فتح» ولم يحدث شيء، فأغلق محراب من مبدّل التطبيقات، ثم افتحه واختر المجلد من جديد.")
        case .gone: (title, text) = ("المجلد غير موجود", "نُقل \(it) أو حُذف. يمكنك أن تتابع، ثم تفتح مجلدًا آخر.")
        case .late: (title, text) = ("تأخر المجلد", "لم يصل \(it) إلى محراب خلال عشرين ثانية، ولم يُفتح. قد يكون في خدمة سحابية بطيئة. اختره من جديد بعد قليل.")
        case .other: (title, text) = ("تعذّر فتح المجلد", "لم يُفتح \(it). قد يكون مكانه غير متاح الآن.")
        }
        DispatchQueue.main.async { [self] in
            let a = UIAlertController(title: title, message: text, preferredStyle: .alert)
            if why == .other { a.addAction(UIAlertAction(title: "أعد المحاولة", style: .default) { _ in self.queue.async { self.retried = true }; self.reload() }) }
            a.addAction(UIAlertAction(title: folder == nil ? "تابع بلا مجلد" : "حسنًا", style: .cancel))
            showFolderAlert(a, "folder alert shown kind=\(why.rawValue) name=\(name ?? "")")
        }
    }
    private weak var folderAlert: UIAlertController?
    /// فوق أي نافذة مفتوحة، كمنتقي الملفات. ورسالة مجلد ظاهرة تكفي، أما سؤال آخر (تنزيل أو بريد) فننتظر جوابه.
    private func showFolderAlert(_ a: UIAlertController, _ line: String) {
        // نافذة تُفتح أو تُغلق الآن: النظام يرفض العرض فوقها ولا يخبرنا، فننتظر أن تستقر
        var moving = false, t = presenter; while let next = t?.presentedViewController { moving = moving || next.isBeingDismissed || next.isBeingPresented; t = next }
        if !moving, let top {
            if top === a { folderAlert = a; return } // قبل النظام العرض متأخرا: هي نفسها
            if top === folderAlert { Log.line("folder alert already up"); return }
            if !(top is UIAlertController) {
                top.present(a, animated: true) { Log.line(line) }
                if a.presentingViewController != nil { folderAlert = a; return }
                Log.line("folder alert refused by the system, trying again")
            }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { [weak self] in self?.showFolderAlert(a, line) }
    }

    /// ما يصنعه run.sh على المحاكي: روابط تخرج من المجلد، ومجلد بجانبه يجب ألا يتغير.
    private static func plant(_ d: String) {
        let out = d + "-خارج", fm = FileManager.default
        for x in [d + "/موارد", out] { try? fm.createDirectory(atPath: x, withIntermediateDirectories: true) }
        try? Data("سر".utf8).write(to: URL(fileURLWithPath: out + "/سر.txt"))
        if !fm.fileExists(atPath: d + "/للقراءة.txt") { fm.createFile(atPath: d + "/للقراءة.txt", contents: Data("ثابت".utf8), attributes: [.posixPermissions: 0o444]) }
        for (at, to) in [("/رابط-للخارج", out), ("/رابط-للحذف", out), ("/رابط-مكسور", out + "/جديد.txt"), ("/موارد/رابط-للمجلد", d), ("/موارد/رابط-للخارج", out)] { unlink(d + at); symlink(to, d + at) }
    }

    func userContentController(_ u: WKUserContentController, didReceive m: WKScriptMessage, replyHandler reply: @escaping (Any?, String?) -> Void) {
        guard m.frameInfo.isMainFrame, m.frameInfo.securityOrigin.protocol == appScheme, m.frameInfo.securityOrigin.host == "app",
              let a = m.body as? [String: Any], let op = a["op"] as? String else {
            Log.line("bridge REFUSED frame main=\(m.frameInfo.isMainFrame) host=\(m.frameInfo.securityOrigin.host)"); reply(nil, "NoPermissions"); return
        }
        switch op {
        case "log": Log.line(a["text"] as? String ?? ""); reply(true, nil)
        case "info":
            queue.async { [self] in
                activate(); let f = folder.map { ["id": $0.id, "name": $0.name] }
                DispatchQueue.main.async { reply(["stage": stage, "launched": launchedAt, "folder": f as Any? ?? NSNull()], nil) }
            }
        case "open":
            guard let id = a["folder"] as? String, known.contains(where: { $0.id == id }) else { reply(nil, "FileNotFound"); return }
            store.set(id, forKey: "current"); reply(true, nil)
        case "pick": pick(reply)
        case "caret": reply(true, nil); caretMoved(); if a["check"] as? Bool == true { caretCheck() }
        case "external":
            // بعد سؤال الورشة عن النطاق. وغير هذه العناوين قد يشغل تطبيقًا آخر بطلب من إضافة
            guard let u = (a["url"] as? String).flatMap({ URL(string: $0) }), let s = u.scheme?.lowercased(), ["https", "http", "mihrab"].contains(s) else { Log.line("external refused"); reply(false, nil); return }
            // الجواب «نعم» في كل حال: التطبيق يخبر المستخدم بنفسه، وإلا قالت الورشة إن المتصفح منع النافذة، أو إن محراب فُتح على الحاسوب.
            // وحد ذلك: إضافة تسأل هل فُتح الرابط يصلها «نعم» وإن لم يُفتح
            if s == "mihrab" { reply(true, nil); askAboutLink("رابط لمحراب على الحاسوب", "لا يفتح محراب على آيفون الروابط التي تبدأ بكلمة mihrab. افتح هذا الرابط على حاسوبك.", nil, question: true) {}; return }
            let answer = { [weak self] (ok: Bool) in
                Log.line("external opened=\(ok) \(s) \(u.host() ?? "")"); reply(true, nil)
                if !ok { self?.askAboutLink("تعذّر فتح الرابط", "لم يفتح النظام رابطًا إلى \(u.host() ?? ""). يمكنك نسخه وفتحه في المتصفّح.", "نسخ الرابط") { UIPasteboard.general.url = u; Log.line("link copied") } }
            }
            if Self.fake("noopen") { answer(false) } else { UIApplication.shared.open(u, completionHandler: answer) }
        case "export":
            let name = a["name"] as? String ?? ""; reply(true, nil)
            // بلا محتوى: الورشة لا تقرأ ما زاد على 32 ميغابايت، بل تعطي عنوانه
            guard let d = (a["data"] as? String).flatMap({ Data(base64Encoded: $0) }) else { notSaved(name, "لا يستطيع محراب تنزيل ملف بهذا الحجم. تجده في مجلده في تطبيق «الملفات»."); return }
            if let export, export.join((d, name)) { Log.line("export joins \(name)"); Log.line("question shown: \(export.title)"); return }
            exports.append((d, name)); if export != nil { Log.line("export waits \(name)") }; nextExport()
        default:
            let end = Background.keep(op)
            queue.async { [self] in
                let r = Result { try run(op, a) }
                DispatchQueue.main.async {
                    switch r { case .success(let v): reply(v, nil); case .failure(let e): reply(nil, Self.code(e)) }
                    end()
                }
            }
        }
    }

    private static func code(_ e: Error) -> String {
        if let b = e as? BridgeError { return b.code }
        let n = e as NSError
        if n.domain == NSPOSIXErrorDomain { return BridgeError.posix(Int32(n.code)).code }
        if [NSFileNoSuchFileError, NSFileReadNoSuchFileError].contains(n.code) { return "FileNotFound" }
        if [NSFileReadNoPermissionError, NSFileWriteNoPermissionError].contains(n.code) { return "NoPermissions" }
        return "Unavailable: \(n.domain) \(n.code)"
    }

    private func run(_ op: String, _ a: [String: Any]) throws -> Any {
        guard let g = folder, a["folder"] as? String == g.id else { throw BridgeError(code: "FileNotFound") }
        guard let path = a["path"] as? String else { throw BridgeError(code: "Unavailable") }
        let write = !["stat", "list", "read"].contains(op), own = ["delete", "rename"].contains(op)
        // حل المسار يفتح المجلدات التي فوقه، وقد يعلق في مجلد سحابي، فله مهلة كذلك
        guard let at = try within(60, { Result { try own ? g.entry(path) : g.target(path) } })?.get() else { throw BridgeError(code: "Unavailable: no answer") }
        let url = URL(fileURLWithPath: at)
        // العملية تحل المسار مرة أخرى داخل التنسيق، فلا تعتمد على فحص سابق. ولها دقيقة: ملف سحابي معلق لا يوقف كل ما بعده
        let how: NSFileCoordinator.WritingOptions? = !write ? nil : op == "delete" ? .forDeleting : op == "rename" ? .forMoving : []
        return try coordinated(url, write: how, limit: 60) {
            switch op {
            case "stat": let s = try g.attributes(path); return ["dir": s.dir, "link": s.link, "size": s.size, "mtime": s.mtime, "ctime": s.ctime, "readonly": s.readonly]
            case "list": return try g.list(path).map { [$0.name, $0.dir, $0.link] as [Any] }
            case "read": return try g.read(path).base64EncodedString()
            case "write":
                // طويل: توقف قبل الكتابة. قطع: توقف بعد كتابة الملف الجانبي وقبل أن يحل محل القديم، وهناك يُغلق التطبيق
                let stall = { (name: String) in if path.hasSuffix(name), Self.fake("stall") { Log.line("stall: saving"); Thread.sleep(forTimeInterval: 130) } }
                stall("/طويل.txt")
                guard let d = Data(base64Encoded: a["data"] as? String ?? "") else { throw BridgeError(code: "Unavailable") }
                try g.write(path, d) { stall("/قطع.txt") }; if Self.fake("stall") { Log.line("stall: written") }; return true
            case "mkdir": try g.mkdir(path); return true
            case "delete": try g.delete(path, recursive: a["recursive"] as? Bool ?? false); return true
            case "rename": try g.rename(path, to: a["to"] as? String ?? "", overwrite: a["overwrite"] as? Bool ?? false); return true
            default: throw BridgeError(code: "Unavailable")
            }
        }
    }

    /// ملفات طلب المستخدم تنزيلها. ما طُلب معًا له سؤال واحد، وما يأتي بعد جوابه ينتظر سؤالًا بعده.
    private var exports: [(data: Data, name: String)] = [], waiting = false
    private func nextExport() {
        guard !exports.isEmpty, !waiting else { return }
        waiting = true; DispatchQueue.main.asyncAfter(deadline: .now() + 0.8) { [self] in waiting = false; askWhere() }
    }
    private func askWhere() {
        guard export == nil, picking == nil, let presenter, presenter.presentedViewController == nil else { nextExport(); return }
        let e = Export(exports) { [weak self] u, files in self?.export = nil; if let u { self?.save(files, in: u) }; self?.nextExport() }
            lost: { [weak self] files in self?.export = nil; self?.exports.insert(contentsOf: files, at: 0); self?.nextExport() }
        exports = []; export = e
        e.question = ask(e.title, "اختر مجلدًا، ثم اضغط «فتح». لا يُستبدل ملف موجود بالاسم نفسه.", "اختيار مجلد", { e.show(on: presenter) }, no: { [weak self] in Log.line("export declined"); self?.export = nil; self?.nextExport() })
    }
    /// محراب يكتب الملف بنفسه، فيبقى اسمه ببايتاته كما هو.
    private func save(_ files: [(data: Data, name: String)], in u: URL) {
        let end = Background.keep("export")
        DispatchQueue.global(qos: .userInitiated).async { [weak self] in
            let ok = u.startAccessingSecurityScopedResource(); var failed: [String] = []
            for f in files {
                do { let n = try coordinated(u, write: [], limit: 60) { try PathGuard.addNew(f.data, as: f.name, in: u.path) }; Log.line("exported \(n) bytes=\(f.data.count)") }
                catch { Log.line("export failed \(error)"); failed.append(f.name) }
            }
            if ok { u.stopAccessingSecurityScopedResource() }
            DispatchQueue.main.async { end(); if !failed.isEmpty { self?.notSaved(failed.joined(separator: "» و«"), "لم يستطع محراب الكتابة في هذا المجلد. الملف الأصلي كما هو. جرب مجلدًا آخر.") } }
        }
    }
    /// رسالة لا يجوز أن تضيع: تنتظر حتى تُغلق النافذة التي أمامها.
    private func notSaved(_ name: String, _ why: String) {
        guard let presenter, presenter.presentedViewController == nil else { DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { [weak self] in self?.notSaved(name, why) }; return }
        ask("لم يُنزَّل «\(name)»", why, nil) {}
    }
    /// رسالة من التطبيق نفسه. واحدة في كل مرة: ما يأتي وهي ظاهرة يُترك، فلا تغرق إضافة المستخدم بالأسئلة.
    @discardableResult func ask(_ title: String, _ text: String, _ yes: String?, closing cancel: String = "إلغاء", _ then: @escaping () -> Void, no: @escaping () -> Void = {}) -> UIAlertController? {
        guard let top, !(top is UIAlertController) else { Log.line("question dropped: \(title)"); no(); return nil }
        let a = UIAlertController(title: title, message: text, preferredStyle: .alert)
        if let yes { a.addAction(UIAlertAction(title: yes, style: .default) { _ in then() }) }
        a.addAction(UIAlertAction(title: yes == nil ? "حسنًا" : cancel, style: .cancel) { _ in no() })
        top.present(a, animated: true) { Log.line("question shown: \(a.title ?? title)") }; return a
    }

    var caretMoved: () -> Void = {}, caretCheck: () -> Void = {}
    private weak var linkAlert: UIAlertController?
    private var linkWaits = Set<String>(), linkAsked: [Date] = []
    /// ما يخص رابطًا: ينتظر إغلاق النافذة التي أمامه، فلا يضيع. وينتظر واحد من كل عنوان، والظاهر لا يتكرر.
    /// والأسئلة (لا رسائل الفشل) ثلاثة في الدقيقة على الأكثر، فلا تغرق إضافة المستخدم بها.
    func askAboutLink(_ title: String, _ text: String, _ yes: String?, question: Bool = false, _ then: @escaping () -> Void) {
        linkAsked.removeAll { $0.timeIntervalSinceNow < -60 }
        if linkWaits.contains(title) || (linkAlert?.title == title && linkAlert?.presentingViewController != nil) || question && linkAsked.count >= 3 { Log.line("question dropped: \(title)"); return }
        if question { linkAsked.append(Date()) }; linkWaits.insert(title); showLink(title, text, yes, question ? "إلغاء" : "إغلاق", then)
    }
    private func showLink(_ title: String, _ text: String, _ yes: String?, _ no: String, _ then: @escaping () -> Void) {
        guard let presenter, presenter.presentedViewController == nil else { DispatchQueue.main.asyncAfter(deadline: .now() + 0.5) { [weak self] in self?.showLink(title, text, yes, no, then) }; return }
        linkWaits.remove(title); linkAlert = ask(title, text, yes, closing: no, then)
    }

    private var top: UIViewController? { var t = presenter; while let next = t?.presentedViewController, !next.isBeingDismissed { t = next }; return t }
    /// منتق واحد في كل مرة، وكل طلب يجاب مرة واحدة.
    private func pick(_ reply: @escaping (Any?, String?) -> Void) {
        // منتق أُغلق ولم يخبرنا، أو طُلب ولم يعرضه النظام: لا يحجز ما بعده. وعرضه يتم بعد ثوان (قيس حتى 11)، فلا نحكم قبل ثلاثين
        if let old = picking, old.picker.presentingViewController == nil, old.shown || (old.asked.map { -$0.timeIntervalSinceNow > 30 } ?? false) { finish(old.picker, NSNull()) }
        guard picking == nil, !(top is UIAlertController) else { Log.line("picker skipped: \(picking == nil ? "a message is open" : "one is open")"); reply(NSNull(), nil); return }
        let p = UIDocumentPickerViewController(forOpeningContentTypes: [.folder]); p.delegate = self
        picking = (p, reply, nil, false)
        // السؤال في مسار مستقل عن الملفات، وله ثانيتان: مجلد سحابي معلق، أو خدمة لا تجيب، لا يمنعان المنتقي
        let show = { [self] (blocked: Bool) in
            guard let now = picking, now.picker === p, now.asked == nil else { return }
            if blocked { Log.line("picker skipped: refused"); tellNotOpened(.refused, nil); finish(p, NSNull()); return }
            guard let top, !(top is UIAlertController) else { finish(p, NSNull()); return }
            picking?.asked = Date(); top.present(p, animated: true) { Log.line("picker shown"); if self.picking?.picker === p { self.picking?.shown = true } }
        }
        DispatchQueue.global(qos: .userInitiated).async { [self] in
            if Self.fake("slow") { Thread.sleep(forTimeInterval: 20) }
            let no = processRefused(); let blocked = count(refused: no) <= 2 && no
            DispatchQueue.main.async { show(blocked) }
        }
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { [self] in
            if let now = picking, now.picker === p, now.asked == nil { Log.line("picker: no answer in 2 s, shown anyway"); show(false) }
        }
    }
    /// هل العملية مرفوضة؟ نسأل خدمة آبل عن مجلد التطبيق نفسه، فلا يؤثر فيها مجلد واحد ضاع إذنه.
    /// قيس على المحاكي: كشف 10 من 11 مرفوضة، و0 إنذار كاذب في 19 سليمة. ومرة واحدة لم يجب زر «فتح» والمجلد المحفوظ مفتوح، ولا نعرف سببها.
    private func processRefused() -> Bool {
        if Self.fake("refuseall") { return true }
        guard let mark = try? documents.bookmarkData() else { return false }
        var stale = false
        do { _ = try URL(resolvingBookmarkData: mark, options: .withoutImplicitStartAccessing, bookmarkDataIsStale: &stale); return false } catch { return Miss(error as NSError) == .refused }
    }
    /// كم تشغيلًا متتاليًا رُفض، ومنها هذا. رسالة إعادة الفتح تحل محل المنتقي في اثنين على الأكثر،
    /// وبعدهما نعرض المنتقي مهما كان الجواب، فلا يُحبس أحد خارج مجلداته.
    @discardableResult private func count(refused: Bool) -> Int {
        lock.withLock {
            if !refused { store.set(0, forKey: "refusals") } else if !counted { counted = true; store.set(store.integer(forKey: "refusals") + 1, forKey: "refusals") }
            return store.integer(forKey: "refusals")
        }
    }
    private var counted = false, held = false, export: Export?
    /// الرد مربوط بمنتقيه: جواب منتق قديم لا يصل إلى طلب جديد.
    private func finish(_ c: UIDocumentPickerViewController, _ value: Any?, _ error: String? = nil) {
        guard let now = picking, now.picker === c else { return }
        picking = nil; now.reply(value, error)
    }
    func documentPickerWasCancelled(_ c: UIDocumentPickerViewController) {
        Log.line("picker cancelled"); finish(c, NSNull())
        DispatchQueue.global(qos: .userInitiated).async { [self] in if lock.withLock({ refused }) || processRefused() { tellNotOpened(.unanswered, nil) } }
    }
    func documentPicker(_ c: UIDocumentPickerViewController, didPickDocumentsAt urls: [URL]) {
        guard picking?.picker === c else { Log.line("late picker answer ignored"); return }
        // الجواب في الطريق: طلب جديد لا يأخذ مكانه
        picking?.shown = false; picking?.asked = Date()
        let u = urls[0], ok = u.startAccessingSecurityScopedResource()
        DispatchQueue.main.asyncAfter(deadline: .now() + 20) { [self] in
            if picking?.picker === c { Log.line("picked folder: no answer in 20 s"); finish(c, NSNull()); tellNotOpened(.late, u.lastPathComponent) }
        }
        let hold = Self.fake("late") && !held; held = true
        // ليس على الخيط الرئيسي: مجلد سحابي قد يتأخر، والشاشة لا تتجمد
        DispatchQueue.global(qos: .userInitiated).async { [self] in
            defer { if ok { u.stopAccessingSecurityScopedResource() } }
            if hold { Thread.sleep(forTimeInterval: 25) }
            do {
                let real = try PathGuard.real(u.path), mark = try u.bookmarkData(), all = known
                // المجلد نفسه يعود بمعرفه السابق. ومجلد معروف لا يجيب لا يؤخر الاختيار: أسوأ ما يقع أن يأخذ المجلد معرفًا جديدًا
                let i: Int? = within(3) { all.firstIndex { Self.place($0) == real } } ?? nil
                let id = i.map { all[$0].id } ?? String(UUID().uuidString.lowercased().filter { $0 != "-" }.prefix(16))
                let name = (real as NSString).lastPathComponent
                DispatchQueue.main.async { [self] in
                    guard picking?.picker === c else { Log.line("late picker answer ignored"); return }
                    remember(id, mark); store.set(id, forKey: "current")
                    Log.line("picked \(u.lastPathComponent) id=\(id) scoped=\(ok) outside=\(!u.path.hasPrefix(NSHomeDirectory()))")
                    finish(c, ["id": id, "name": name])
                }
            } catch { let why = Self.code(error); DispatchQueue.main.async { [self] in finish(c, nil, why) } }
        }
    }
}
