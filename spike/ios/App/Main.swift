// تجربة T376: محراب المتصفح داخل WKWebView من عنوان خاص بالتطبيق، بلا شبكة.
import UIKit
import WebKit

let appScheme = "mihrab-app"
/// بدء العملية من النظام، لا أول سطر في السجل.
let launchedAt: Double = {
    var i = kinfo_proc(), n = MemoryLayout<kinfo_proc>.stride, mib = [CTL_KERN, KERN_PROC, KERN_PROC_PID, getpid()]
    guard sysctl(&mib, 4, &i, &n, nil, 0) == 0 else { return Date().timeIntervalSince1970 * 1000 }
    let t = i.kp_proc.p_starttime
    return Double(t.tv_sec) * 1000 + Double(t.tv_usec) / 1000
}()
let stage = UserDefaults.standard.string(forKey: "stage") ?? ""
let documents = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]

enum Log {
    static let url = documents.appendingPathComponent("log.txt")
    static func line(_ text: String) {
        let ms = Int(Date().timeIntervalSince1970 * 1000 - launchedAt)
        let data = Data("[\(stage)] \(ms) \(text)\n".utf8)
        // O_APPEND: أكثر من خيط يكتب، فلا يدوس سطر سطرًا
        let fd = open(url.path, O_WRONLY | O_CREAT | O_APPEND, 0o644); guard fd >= 0 else { return }
        _ = data.withUnsafeBytes { write(fd, $0.baseAddress, $0.count) }; close(fd)
    }
}

/// يبقى التطبيق حيًا حتى تنتهي العملية ولو انتقل إلى الخلفية. والعملية نفسها لا تُلغى: تتوقف مع التطبيق وتكمل حين يعود.
/// النظام ينبه بعد نحو 28 ثانية، ثم يغلق التطبيق (0x2182BAD2) إن لم ننه المهمة في ثوان. وقع ذلك مرتين في 20 لأن الجهاز توقف عندها.
/// لذلك ننهيها نحن بعد 10 ثوان، من طابور مستقل: خيط رئيسي مشغول لا يؤخرها.
/// والحد مبكر عمدًا: قيس على محاكي مثقل أن الطلب قد يتأخر 11 ثانية، وأن النظام قد يستغرق 10 حتى ينهي المهمة.
enum Background {
    private static let lock = NSLock(), limit = 10.0, queue = DispatchQueue(label: "background", qos: .userInteractive)
    /// open: كل عملية لم تنته. tasks: ما له منها مهمة عند النظام الآن.
    private static var open: [UUID: String] = [:], tasks: [UUID: (id: UIBackgroundTaskIdentifier, name: String)] = [:], since: ContinuousClock.Instant?, timer: DispatchSourceTimer?
    private static var over: Bool { since.map { ContinuousClock.now - $0 >= .seconds(limit) } ?? false } // تحت القفل
    @MainActor static func watch() {
        let n = NotificationCenter.default
        n.addObserver(forName: UIApplication.didEnterBackgroundNotification, object: nil, queue: .main) { _ in
            let t = DispatchSource.makeTimerSource(queue: queue); t.schedule(deadline: .now() + 0.5, repeating: 0.5)
            t.setEventHandler { lock.withLock { over ? tasks.map { ($0.key, $0.value.id) } : [] }.forEach { key, id in DispatchQueue.global(qos: .userInteractive).async { finish(key, "background time over", only: id) } } }
            lock.withLock { timer?.cancel(); since = ContinuousClock.now; timer = t }; t.resume(); Log.line("app in the background")
        }
        n.addObserver(forName: UIApplication.willEnterForegroundNotification, object: nil, queue: .main) { _ in
            lock.withLock { timer?.cancel(); timer = nil; since = nil }; Log.line("app back in front")
        }
        // لا نجدد قبل أن ينشط التطبيق: قيس أن مهمة طُلبت قبله وقعت في المهلة القديمة، فأنهاها النظام فورًا
        n.addObserver(forName: UIApplication.didBecomeActiveNotification, object: nil, queue: .main) { _ in
            // عملية أُنهيت مهمتها ولم تنته هي: لها مهمة جديدة، فقد يخرج المستخدم مرة أخرى قبل أن تكتمل
            let rest = lock.withLock { open.filter { tasks[$0.key] == nil } }
            MainActor.assumeIsolated { for (key, name) in rest { Log.line((begin(key, name) ? "background time renewed: " : "background time refused: ") + name) } }
        }
    }
    /// يعيد ما ينهي المهمة. يُنادى من أي خيط، ومرة ثانية بلا أثر.
    @MainActor static func keep(_ name: String) -> () -> Void {
        let key = UUID(), late = lock.withLock { open[key] = name; return over }
        if !late { begin(key, name) } // انتهت المدة: لا مهمة جديدة حتى يعود المستخدم
        return { lock.withLock { open[key] = nil }; finish(key, nil) }
    }
    @MainActor @discardableResult private static func begin(_ key: UUID, _ name: String) -> Bool {
        let id = UIApplication.shared.beginBackgroundTask(withName: name) { finish(key, "background time over late") }
        guard id != .invalid else { return false }
        let ended = lock.withLock { tasks[key] = (id, name); return open[key] == nil }
        if ended { finish(key, nil) }; return true // انتهت العملية أثناء ذلك
    }
    /// only: طلب تأخر في الطابور إلى ما بعد العودة لا ينهي المهمة المجددة.
    private static func finish(_ key: UUID, _ why: String?, only: UIBackgroundTaskIdentifier? = nil) {
        let (t, from) = lock.withLock { (only == nil || tasks[key]?.id == only ? tasks.removeValue(forKey: key) : nil, since) }; guard let t else { return }
        let asked = ContinuousClock.now; UIApplication.shared.endBackgroundTask(t.id); guard let why else { return }
        Log.line("\(why): \(t.name)" + (from.map { ", asked after \(asked - $0), the system took \(ContinuousClock.now - asked)" } ?? ""))
    }
}

/// هل توقف الجهاز كله؟ نبضة أصلية لا علاقة لها بالصفحة: إن تأخرت هي أيضًا فالتوقف ليس من الورشة. للفحص وحده.
enum Pulse {
    private static let timer = DispatchSource.makeTimerSource(queue: DispatchQueue(label: "pulse"))
    static func start() {
        var last = ContinuousClock.now
        timer.schedule(deadline: .now() + 0.25, repeating: 0.25)
        timer.setEventHandler { let now = ContinuousClock.now, gap = Int((now - last) / .milliseconds(1)); last = now; if gap > 1000 { Log.line("device paused \(gap) ms") } }
        timer.resume()
    }
}

/// نافذة الاختبار، في المحاكي وحده: أول لمسة بعد الفتح تصل أحيانًا ملغاة من النظام نفسه (6 من 54)، قبل WebKit وقبلنا.
/// نقول ذلك للسجل ولأداة الاختبار، فلا تعيد لمسة إلا إن ألغاها النظام.
#if targetEnvironment(simulator)
final class TestWindow: UIWindow {
    private var began = 0.0, count = 0
    override func sendEvent(_ e: UIEvent) {
        // قبل أن تمر اللمسة على كودنا وعلى WebKit: ما كان ملغى هنا فلم يلغه أحد منا
        let cancelled = (e.allTouches ?? []).filter { t in if t.phase == .began { began = t.timestamp; count += 1 }; return t.phase == .cancelled }
        super.sendEvent(e)
        for t in cancelled {
            Log.line("system cancelled a touch: number \(count) in this launch, after \(Int((t.timestamp - began) * 1000)) ms")
            CFNotificationCenterPostNotification(CFNotificationCenterGetDarwinNotifyCenter(), CFNotificationName("dev.mihrab.spike.touch-cancelled" as CFString), nil, nil, true)
        }
    }
}
#endif

@main final class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?
    func application(_ a: UIApplication, didFinishLaunchingWithOptions o: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        window = UIWindow(frame: UIScreen.main.bounds)
        #if targetEnvironment(simulator)
        if !stage.isEmpty { window = TestWindow(frame: UIScreen.main.bounds) }
        #endif
        window?.rootViewController = EditorController()
        window?.makeKeyAndVisible()
        return true
    }
}

final class EditorController: UIViewController, WKNavigationDelegate, WKScriptMessageHandler {
    private var web: WKWebView!
    private let files = FileBridge()
    private var zoom: PinchZoom?

    override func viewDidLoad() {
        super.viewDidLoad()
        for n in [UIApplication.willResignActiveNotification, UIApplication.didEnterBackgroundNotification] { NotificationCenter.default.addObserver(self, selector: #selector(saveState), name: n, object: nil) }
        view.backgroundColor = UIColor(red: 0.05, green: 0.09, blue: 0.11, alpha: 1)
        Log.line("start iOS \(UIDevice.current.systemVersion)")
        Background.watch(); if !stage.isEmpty { Pulse.start() }
        let c = WKWebViewConfiguration()
        // الورشة تعرف سفاري من هذا الاسم، وتشغل به معالجات خاصة به
        c.applicationNameForUserAgent = "Version/\(ProcessInfo.processInfo.operatingSystemVersion.majorVersion).0 Mobile/15E148 Safari/604.1"
        // يسمح لـPinchZoom أن يكبر. والصفحة نفسها تمنع التكبير، فلا يكبرها النظام وحده عند لمس حقل صغير
        c.ignoresViewportScaleLimits = true
        c.setURLSchemeHandler(BundleSchemeHandler(files: files), forURLScheme: appScheme)
        files.presenter = self; files.reload = { [weak self] in self?.web.reload() }
        c.userContentController.addScriptMessageHandler(files, contentWorld: .page, name: "mihrabNative")
        // قراءة ما يظهر داخل كل إطار، من عالم معزول لا تصل إليه الصفحة
        c.userContentController.add(self, contentWorld: .defaultClient, name: "probe")
        c.userContentController.addUserScript(WKUserScript(source: """
        for (const t of [4000, 9000, 15000]) setTimeout(() => {
          if (window === top) return;
          const ext = performance.getEntriesByType('resource').map(e => e.name).filter(n => /^https?:/.test(n));
          webkit.messageHandlers.probe.postMessage(JSON.stringify({ at: t, url: location.href.slice(0, 90), text: (document.body?.innerText || '').slice(0, 160), dir: document.body ? getComputedStyle(document.body).direction : '', size: innerWidth + "x" + innerHeight, ext }));
        }, t);
        """, injectionTime: .atDocumentStart, forMainFrameOnly: false, in: .defaultClient))
        let start = { [self] in
            web = WKWebView(frame: .zero, configuration: c)
            web.isInspectable = true
            web.navigationDelegate = self
            web.scrollView.bounces = false
            web.scrollView.contentInsetAdjustmentBehavior = .never
            web.translatesAutoresizingMaskIntoConstraints = false
            view.insertSubview(web, at: 0)
            NSLayoutConstraint.activate([
                web.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
                // في الوضع العرضي: لا شيء تحت الكاميرا
                web.leadingAnchor.constraint(equalTo: view.safeAreaLayoutGuide.leadingAnchor), web.trailingAnchor.constraint(equalTo: view.safeAreaLayoutGuide.trailingAnchor),
                web.bottomAnchor.constraint(equalTo: view.keyboardLayoutGuide.topAnchor)])
            zoom = PinchZoom(web, on: view); files.caretMoved = { [weak self] in self?.zoom?.follow() }; files.caretCheck = { [weak self] in self?.zoom?.checkCaret("typing") }
            web.load(URLRequest(url: URL(string: "\(appScheme)://app/index.html")!))
        }
        // بلا مرحلة: المستخدم فتح التطبيق بيده، فالشبكة متاحة
        if stage == "store" || stage.isEmpty { start(); return }
        // بلا شبكة: كل http وhttps وws محجوب في كل الإطارات
        let block = #"[{"trigger":{"url-filter":"^https?://"},"action":{"type":"block"}},{"trigger":{"url-filter":"^wss?://"},"action":{"type":"block"}}]"#
        WKContentRuleListStore.default().compileContentRuleList(forIdentifier: "offline", encodedContentRuleList: block) { list, error in
            guard let list else { Log.line("FATAL no offline rules \(String(describing: error))"); return }
            c.userContentController.add(list); Log.line("offline rules on"); start()
        }
    }

    /// ضابط اختبار الكتابة: حقل أصلي من النظام. إن ظهرت فيه اللوحة ولم تظهر في المحرر فالعيب في المحرر.
    override func viewDidAppear(_ animated: Bool) {
        super.viewDidAppear(animated)
        NotificationCenter.default.addObserver(forName: UIResponder.keyboardDidShowNotification, object: nil, queue: .main) { n in Log.line("keyboard shown height=\((n.userInfo?[UIResponder.keyboardFrameEndUserInfoKey] as? CGRect)?.height ?? 0) language=\(UITextInputMode.activeInputModes.map { $0.primaryLanguage ?? "?" })") }
        // الصفحة لا تعرف هل اللوحة ظاهرة، وارتفاع النافذة يتغير بالتدوير أيضًا. شريط اللوحة الخارجية قصير، فلا يُحسب لوحة
        for (n, up) in [(UIResponder.keyboardDidShowNotification, true), (UIResponder.keyboardDidHideNotification, false)] {
            NotificationCenter.default.addObserver(forName: n, object: nil, queue: .main) { [weak self] n in
                let h = (n.userInfo?[UIResponder.keyboardFrameEndUserInfoKey] as? CGRect)?.height ?? 0
                self?.web?.evaluateJavaScript("globalThis.__mihrabKeyboard = \(up && h > 120); 0")
                self?.zoom?.follow(); if up { DispatchQueue.main.asyncAfter(deadline: .now() + 1) { self?.zoom?.checkCaret("keyboard") } }
            }
        }
        guard stage == "typing" else { return }
        // ليس تنبيهًا، لأن XCTest يغلق التنبيهات من نفسه
        let box = UIView(frame: view.bounds), field = UITextField(frame: CGRect(x: 20, y: 90, width: 220, height: 44)), done = UIButton(type: .system)
        box.backgroundColor = .systemBackground; field.borderStyle = .roundedRect; field.accessibilityIdentifier = "native-field"
        done.setTitle("تم", for: .normal); done.frame = CGRect(x: 260, y: 90, width: 80, height: 44)
        done.addAction(UIAction { _ in Log.line("native field text=\(field.text ?? "")"); field.resignFirstResponder(); box.removeFromSuperview() }, for: .touchUpInside)
        box.addSubview(field); box.addSubview(done); view.addSubview(box); box.layer.zPosition = 10; field.becomeFirstResponder()
    }

    func userContentController(_ u: WKUserContentController, didReceive m: WKScriptMessage) {
        Log.line("frame \(m.body)")
        if let t = m.body as? String, t.contains("مرحبا بك في محراب"), t.contains(#""at":9000"#) { measurePreview() }
    }
    /// هل رسمت المعاينة فعلًا؟ يعد البكسلات التي تخالف الخلفية في منطقة المحرر، لأن النص قد يوجد في الصفحة ولا يظهر.
    private func measurePreview() {
        web.evaluateJavaScript("(()=>{const r=document.querySelector('.part.editor .editor-group-container.active .editor-container')?.getBoundingClientRect();return r?[r.x,r.y,r.width,r.height]:[]})()") { [self] r, _ in
            guard let q = r as? [Double], q.count == 4, q[2] > 40, q[3] > 40 else { Log.line("PREVIEW drawn=0 no editor area"); return }
            let c = WKSnapshotConfiguration(); c.rect = CGRect(x: q[0] + 12, y: q[1] + 8, width: q[2] - 24, height: q[3] - 24)
            web.takeSnapshot(with: c) { image, error in
                guard let g = image?.cgImage else { Log.line("PREVIEW drawn=0 \(String(describing: error))"); return }
                // خارج الخيط الرئيسي: العد طويل، ولو وافق حركة إصبعين لوصلت لمساتها مضغوطة وضاع التكبير
                DispatchQueue.global().async { let w = g.width, h = g.height; var px = [UInt8](repeating: 0, count: w * h)
                px.withUnsafeMutableBytes { CGContext(data: $0.baseAddress, width: w, height: h, bitsPerComponent: 8, bytesPerRow: w, space: CGColorSpaceCreateDeviceGray(), bitmapInfo: CGImageAlphaInfo.none.rawValue)?.draw(g, in: CGRect(x: 0, y: 0, width: w, height: h)) }
                Log.line("PREVIEW drawn=\(px.filter { abs(Int($0) - Int(px[0])) > 60 }.count) of \(px.count)") }
            }
        }
    }
    /// يحفظ ما هو مفتوح قبل الخلفية، لأن الورشة لا تحفظ عندها.
    @objc private func saveState() {
        let end = Background.keep("state")
        web?.evaluateJavaScript("globalThis.__mihrabSave?.(); 0")
        DispatchQueue.main.asyncAfter(deadline: .now() + 4) { end() }
    }
    /// النافذة لا تغادر صفحة الورشة مهما طلبت صفحة أو إضافة. والبريد والهاتف يفتحهما النظام.
    func webView(_ w: WKWebView, decidePolicyFor a: WKNavigationAction) async -> WKNavigationActionPolicy {
        if a.shouldPerformDownload { Log.line("download refused"); return .cancel }
        if let t = a.targetFrame, !t.isMainFrame { return .allow }
        guard let u = a.request.url, let s = u.scheme?.lowercased() else { return .cancel }
        if s == appScheme, u.host() == "app", u.path() == "/index.html", a.targetFrame != nil { return .allow }
        // قد يكون الطلب من إضافة لا من المستخدم، والورشة لا تسأل إلا عن روابط الويب. فنسأل نحن
        if ["mailto", "tel"].contains(s), a.sourceFrame.isMainFrame {
            let to = String((u.absoluteString.dropFirst(s.count + 1).split(separator: "?").first.map(String.init) ?? "").removingPercentEncoding?.prefix(100) ?? "")
            files.askAboutLink(s == "tel" ? "الاتصال بهذا الرقم؟" : "كتابة رسالة إلى هذا العنوان؟", to, s == "tel" ? "اتصال" : "فتح البريد", question: true) { [files] in
                UIApplication.shared.open(u) { ok in Log.line("\(s) opened=\(ok)"); if !ok { files.askAboutLink(s == "tel" ? "تعذّر الاتصال" : "تعذّر فتح البريد", s == "tel" ? "لا يستطيع هذا الجهاز الاتصال بهذا الرقم." : "لم يجد النظام تطبيق بريد.", s == "tel" ? "نسخ الرقم" : "نسخ العنوان") { UIPasteboard.general.string = to } } }
            }
        }
        Log.line("navigation refused \(s) \(u.host() ?? "")"); return .cancel
    }
    func webView(_ w: WKWebView, didCommit n: WKNavigation!) { zoom?.reset() }
    func webView(_ w: WKWebView, didFail n: WKNavigation!, withError e: Error) { Log.line("nav fail \(e)") }
    func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) { Log.line("nav fail \(e)") }
    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { Log.line("web process died"); w.reload() }
}

/// التكبير بإصبعين لضعيف البصر، والتحريك بإصبعين. الورشة تلغي كل لمسة عند النظام، فلا يكبر WebKit بنفسه،
/// ولو تركناها له لوصلت النقرة إلى المحرر مرتين. فنلتقط الحركة هنا، فوق كل ما في النافذة، والمعاينات منه.
final class PinchZoom: NSObject, UIGestureRecognizerDelegate {
    private let scroll: UIScrollView
    private weak var web: WKWebView?
    /// ما اختاره المستخدم: التكبير والموضع. WebKit يعيد الصفحة إلى حجمها كلما تغير حجم النافذة، كظهور لوحة المفاتيح، فنعيد اختياره.
    private var wanted = 1.0, spot = CGPoint.zero, middle: CGPoint?, mine = false, pinching = false, tries = 0, settling = 0, watch: NSKeyValueObservation?
    init(_ w: WKWebView, on v: UIView) {
        web = w; scroll = w.scrollView; super.init()
        watch = scroll.observe(\.zoomScale) { [weak self] s, _ in
            guard let self, !mine, wanted > 1, abs(s.zoomScale - wanted) > 0.01 else { return }
            DispatchQueue.main.async { self.restore() }
        }
        let pan = UIPanGestureRecognizer(target: self, action: #selector(move)); pan.minimumNumberOfTouches = 2; pan.maximumNumberOfTouches = 2
        scroll.panGestureRecognizer.addTarget(self, action: #selector(scrolled))
        for g in [UIPinchGestureRecognizer(target: self, action: #selector(pinch)), pan] { g.delegate = self; g.cancelsTouchesInView = false; v.addGestureRecognizer(g) }
    }
    /// صفحة جديدة تبدأ بحجمها.
    func reset() { wanted = 1; spot = .zero; pinching = false; tries = 0; settling += 1 }
    func gestureRecognizer(_ g: UIGestureRecognizer, shouldRecognizeSimultaneouslyWith o: UIGestureRecognizer) -> Bool { true }
    /// داخل المعاينات يحرك WebKit الصفحة المكبرة بنفسه: موضعها الجديد هو ما يعود إليه المستخدم.
    @objc private func scrolled() { if wanted > 1, !pinching, abs(scroll.zoomScale - wanted) < 0.01 { spot = scroll.contentOffset } }
    @objc private func pinch(_ g: UIPinchGestureRecognizer) {
        // داخل المعاينات لا تحجب الورشة اللمس، فمكبر WebKit يعمل مع مكبرنا. نوقفه في كل مرة لأن WebKit قد يعيده
        if g.state == .began { pinching = true; middle = nil; tries = 0; scroll.pinchGestureRecognizer?.isEnabled = false }
        // رفع إصبع قبل الآخر ينقل الوسط فجأة، فلا نتبعه
        if g.state == .began || g.state == .changed, g.numberOfTouches == 2 { let p = g.location(in: scroll.superview); middle = p; set(scroll.zoomScale * g.scale, around: p); g.scale = 1 }
        // إن انشغل الهاتف وصل آخر الحركة مع رفع الإصبعين
        if g.state == .ended, let p = middle, g.scale.isFinite, abs(g.scale - 1) > 0.01 { set(scroll.zoomScale * g.scale, around: p) }
        if [.ended, .cancelled, .failed].contains(g.state) {
            pinching = false; if scroll.zoomScale < 1.08 { set(1, around: .zero) } else { hint() }; settle()
            Log.line("pinch ended zoom=\(String(format: "%.2f", scroll.zoomScale)) at=\(Int(scroll.contentOffset.x)),\(Int(scroll.contentOffset.y))")
        }
    }
    @objc private func move(_ g: UIPanGestureRecognizer) {
        let t = g.translation(in: scroll.superview); g.setTranslation(.zero, in: scroll.superview)
        // تمرير WebKit نفسه يعمل داخل المعاينات، فلا نحرك معه مرتين
        guard g.numberOfTouches == 2, scroll.zoomScale > 1, ![.began, .changed].contains(scroll.panGestureRecognizer.state) else { return }
        place(CGPoint(x: scroll.contentOffset.x - t.x, y: scroll.contentOffset.y - t.y))
    }
    /// النقطة التي بين الإصبعين تبقى بينهما.
    private func set(_ s: CGFloat, around p: CGPoint) {
        let at = CGPoint(x: p.x - scroll.frame.minX, y: p.y - scroll.frame.minY), old = scroll.zoomScale, was = scroll.contentOffset
        scale(s); let new = scroll.zoomScale
        place(CGPoint(x: (was.x + at.x) / old * new - at.x, y: (was.y + at.y) / old * new - at.y))
    }
    /// WebKit قد يضيق الحد، فاختيار المستخدم هو ما وقع فعلًا.
    private func scale(_ s: CGFloat) { mine = true; scroll.zoomScale = min(max(s, 1), 4); mine = false; wanted = scroll.zoomScale }
    private func place(_ o: CGPoint) {
        spot = CGPoint(x: min(max(o.x, 0), max(0, scroll.contentSize.width - scroll.bounds.width)), y: min(max(o.y, 0), max(0, scroll.contentSize.height - scroll.bounds.height)))
        scroll.contentOffset = spot
    }
    /// يعود إلى ما كان المستخدم يراه. وخمس مرات على الأكثر بلا حركة منه أو ثبات ثانيتين، فلا نتنازع مع WebKit بلا نهاية.
    private func restore() {
        guard !pinching, wanted > 1, abs(scroll.zoomScale - wanted) > 0.01 else { return }
        tries += 1; let mark = tries; guard tries <= 5 else { Log.line("zoom given up"); reset(); return }
        DispatchQueue.main.asyncAfter(deadline: .now() + 2) { [weak self] in if self?.tries == mark { self?.tries = 0 } }
        let to = spot; scale(wanted); place(to); Log.line("zoom restored \(String(format: "%.2f", wanted))"); follow(); settle()
    }
    /// موضع الكتابة يبقى ظاهرًا كله، سطرًا كاملًا وحوله هامش: بعد ظهور لوحة المفاتيح، ومع كل حرف، وحين ينتقل التركيز إلى حقل أو زر.
    func follow() {
        guard wanted > 1, !pinching else { return }
        web?.evaluateJavaScript("globalThis.__mihrabCaret?.() ?? []") { [weak self] r, _ in
            guard let self, wanted > 1, !pinching, let q = r as? [Double], q.count == 5 else { return }
            let z = scroll.zoomScale, b = scroll.bounds.size, r = CGRect(x: q[0] * z, y: q[1] * z, width: q[2] * z, height: q[3] * z); var o = scroll.contentOffset
            // ما هو أعرض من الشاشة يظهر من أوله
            if r.width + 48 > b.width { o.x = q[4] == 1 ? r.maxX + 24 - b.width : r.minX - 24 } else { o.x = max(min(o.x, r.minX - 24), r.maxX + 24 - b.width) }
            o.y = r.height + 24 > b.height ? r.minY - 12 : max(min(o.y, r.minY - 12), r.maxY + 12 - b.height)
            if abs(o.x - scroll.contentOffset.x) + abs(o.y - scroll.contentOffset.y) > 1 { place(o); settle() }
        }
    }
    /// للاختبار: هل السطر الذي يُكتب فيه ظاهر كله؟ يُسأل بعد السكون، ولا يحرك شيئًا.
    func checkCaret(_ why: String) {
        guard !stage.isEmpty, wanted > 1 else { return }
        web?.evaluateJavaScript("globalThis.__mihrabCaret?.() ?? []") { [weak self] r, _ in
            guard let self, let q = r as? [Double], q.count == 5 else { return }; let z = scroll.zoomScale, r = CGRect(x: q[0] * z, y: q[1] * z, width: q[2] * z, height: q[3] * z)
            Log.line("caret \(why) whole=\(scroll.bounds.contains(r)) line=\(Int(r.height)) at=\(Int(r.minX - scroll.contentOffset.x)),\(Int(r.minY - scroll.contentOffset.y)) of \(Int(scroll.bounds.width))x\(Int(scroll.bounds.height))")
        }
    }
    /// WebKit يؤجل إخبار الصفحة بآخر تكبير حتى حركة تالية. فنحرك نقطة ونعيدها حتى تعرف الصفحة الحجم، وإلا بقيت تظن أنها مكبرة. وطلب جديد يلغي السابق.
    private func settle(_ left: Int = 6, _ of: Int? = nil) {
        if of == nil { settling += 1 }; let turn = settling
        DispatchQueue.main.asyncAfter(deadline: .now() + 0.2) { [weak self] in
            guard let self, turn == settling, !pinching else { return }; let at = scroll.contentOffset; scroll.contentOffset.y += 1
            DispatchQueue.main.asyncAfter(deadline: .now() + 0.05) { [weak self] in
                guard let self else { return }; if !pinching, abs(scroll.contentOffset.y - at.y - 1) < 0.5 { scroll.contentOffset = at }
                web?.evaluateJavaScript("document.documentElement.clientWidth / innerWidth") { [weak self] r, _ in
                    guard let self, turn == settling, let page = r as? Double, abs(page - scroll.zoomScale) > 0.03 else { return }
                    left > 0 ? settle(left - 1, turn) : Log.line("FAIL page thinks zoom=\(page), it is \(scroll.zoomScale)")
                }
            }
        }
    }
    /// مرة واحدة، عند أول تكبير: التحريك بإصبعين لا يُعرف وحده، لأن إصبعًا واحدًا يمرر المحرر.
    private func hint() {
        let seen = UserDefaults.standard; guard !seen.bool(forKey: "zoomHint"), let v = scroll.superview?.superview ?? scroll.superview else { return }; seen.set(true, forKey: "zoomHint")
        let text = "للتحرّك في النافذة المكبّرة استعمل إصبعين. وللعودة إلى الحجم الأصلي قرّب بينهما.", l = UILabel(), box = UIView()
        l.text = text; l.numberOfLines = 0; l.textAlignment = .right; l.semanticContentAttribute = .forceRightToLeft; l.font = .preferredFont(forTextStyle: .callout); l.adjustsFontForContentSizeCategory = true; l.textColor = .white
        box.backgroundColor = UIColor(white: 0.12, alpha: 0.96); box.layer.cornerRadius = 12; box.isUserInteractionEnabled = false; box.addSubview(l); v.addSubview(box)
        for x in [l, box] { x.translatesAutoresizingMaskIntoConstraints = false }
        NSLayoutConstraint.activate([l.topAnchor.constraint(equalTo: box.topAnchor, constant: 12), l.bottomAnchor.constraint(equalTo: box.bottomAnchor, constant: -12), l.leadingAnchor.constraint(equalTo: box.leadingAnchor, constant: 16), l.trailingAnchor.constraint(equalTo: box.trailingAnchor, constant: -16),
            box.leadingAnchor.constraint(equalTo: v.safeAreaLayoutGuide.leadingAnchor, constant: 16), box.trailingAnchor.constraint(equalTo: v.safeAreaLayoutGuide.trailingAnchor, constant: -16), box.bottomAnchor.constraint(equalTo: v.keyboardLayoutGuide.topAnchor, constant: -16)])
        UIAccessibility.post(notification: .announcement, argument: text); Log.line("zoom hint shown")
        DispatchQueue.main.asyncAfter(deadline: .now() + 8) { UIView.animate(withDuration: 0.3) { box.alpha = 0 } completion: { _ in box.removeFromSuperview() } }
    }
}

/// يخدم الورشة، وإطارات webview، ومواردها من الحزمة. وموارد المجلد المفتوح للقراءة فقط.
final class BundleSchemeHandler: NSObject, WKURLSchemeHandler {
    private let root = Bundle.main.resourceURL!.appendingPathComponent("web").standardizedFileURL
    private lazy var policy = (try? String(contentsOf: root.appendingPathComponent("csp.txt"), encoding: .utf8)) ?? "default-src 'none'"
    private let files: FileBridge
    private var live = Set<ObjectIdentifier>()
    private let queue = DispatchQueue(label: "scheme", attributes: .concurrent)
    init(files: FileBridge) { self.files = files }
    static let types = ["html": "text/html", "js": "text/javascript", "mjs": "text/javascript", "css": "text/css", "json": "application/json", "svg": "image/svg+xml",
        "png": "image/png", "ico": "image/x-icon", "ttf": "font/ttf", "woff2": "font/woff2", "woff": "font/woff", "wasm": "application/wasm", "md": "text/markdown"]

    func webView(_ w: WKWebView, start task: WKURLSchemeTask) {
        let id = ObjectIdentifier(task); live.insert(id)
        let url = task.request.url!, host = url.host(percentEncoded: false) ?? ""
        guard host.contains("mihrab-file+") else { answer(task, id, url) { [self] in locate(url).flatMap { try? Data(contentsOf: $0, options: .mappedIfSafe) } }; return }
        // ملف من المجلد المفتوح: <معرف webview>.mihrab-file+<معرف المجلد>. لا يخدم إلا داخل الجذور التي تقولها الورشة الآن.
        // الشكل مقيد لأن القيمتين تدخلان في نص الشيفرة. والدالة القديمة لأن الحديثة تطلب libswiftWebKit، وهي غائبة في iOS 18.5
        guard let m = host.wholeMatch(of: #/([0-9a-fA-F-]{36})\.mihrab-file\+([0-9a-z]+)\.vscode-resource\.vscode-cdn\.net/#), let g = files.folder, g.id == m.2 else { answer(task, id, url) { nil }; return }
        w.evaluateJavaScript("(globalThis.__mihrabWebviews?.get('\(m.1)')?.contentOptions?.localResourceRoots ?? []).filter(r => r.scheme === 'mihrab-file' && r.authority === '\(m.2)').map(r => r.path)") { [self] r, _ in
            let roots = r as? [String] ?? []
            answer(task, id, url) { (try? g.target(url.path(percentEncoded: false), within: roots)).flatMap { try? PathGuard.read($0) } }
        }
    }
    private func answer(_ task: WKURLSchemeTask, _ id: ObjectIdentifier, _ url: URL, _ load: @escaping () -> Data?) {
        queue.async { [self] in
            let data = load()
            DispatchQueue.main.async { [self] in
                guard live.remove(id) != nil else { return }
                if url.host() == "app", ["index.html", "boot.js", "workbench.web.main.internal.js"].contains(url.lastPathComponent) { Log.line("served \(url.lastPathComponent)") }
                if data == nil { Log.line("404 \(url.absoluteString.prefix(200))") }
                let type = Self.types[url.pathExtension.lowercased()] ?? "application/octet-stream"
                var head = ["Content-Type": type.hasPrefix("text") || type.hasSuffix("json") ? type + "; charset=utf-8" : type,
                            "Content-Length": "\(data?.count ?? 0)", "Access-Control-Allow-Origin": "*", "Cache-Control": "no-cache"]
                if url.host() == "app", type == "text/html" { head["Content-Security-Policy"] = policy }
                task.didReceive(HTTPURLResponse(url: url, statusCode: data == nil ? 404 : 200, httpVersion: "HTTP/1.1", headerFields: head)!)
                task.didReceive(data ?? Data()); task.didFinish()
            }
        }
    }
    func webView(_ w: WKWebView, stop task: WKURLSchemeTask) { live.remove(ObjectIdentifier(task)) }

    private func locate(_ url: URL) -> URL? {
        let host = url.host(percentEncoded: false) ?? "", path = url.path(percentEncoded: false)
        if host.hasSuffix(".vscode-resource.vscode-cdn.net") {
            // موارد الحزمة: من الإضافات بمعرف الـwebview، ومن صفحات المحرر نفسه بلا معرف
            guard host.wholeMatch(of: #/([0-9a-fA-F-]{36}\.)?mihrab-app\+app\.vscode-resource\.vscode-cdn\.net/#) != nil else { return nil }
        } else if host.hasSuffix(".webview") {
            guard path.hasPrefix("/out/vs/workbench/contrib/webview/browser/pre/") else { return nil }
        } else if host.hasSuffix(".host") {
            guard path == "/out/vs/workbench/services/extensions/worker/webWorkerExtensionHostIframe.html" else { return nil }
        } else if host != "app" { return nil }
        let f = root.appendingPathComponent(path).standardizedFileURL
        // صفحات webview والإضافات لا تعمل في أصل الورشة. والفحص بعد تسوية المسار، فلا تتجاوزه شرطة زائدة في آخره
        if host == "app", f.pathExtension.lowercased() == "html", f.path != root.path + "/index.html" { return nil }
        return f.path.hasPrefix(root.path + "/") ? f : nil
    }
}
