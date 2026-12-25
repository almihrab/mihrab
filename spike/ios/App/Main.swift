// تجربة T376: محراب المتصفح داخل WKWebView من عنوان خاص بالتطبيق، بلا شبكة.
import UIKit
import WebKit

let appScheme = "mihrab-app"
let launchedAt = Date().timeIntervalSince1970 * 1000
let stage = UserDefaults.standard.string(forKey: "stage") ?? ""
let documents = FileManager.default.urls(for: .documentDirectory, in: .userDomainMask)[0]

enum Log {
    static let url = documents.appendingPathComponent("log.txt")
    static func line(_ text: String) {
        let ms = Int(Date().timeIntervalSince1970 * 1000 - launchedAt)
        let data = Data("[\(stage)] \(ms) \(text)\n".utf8)
        if let h = try? FileHandle(forWritingTo: url) { h.seekToEndOfFile(); h.write(data); try? h.close() } else { try? data.write(to: url) }
    }
}

@main final class AppDelegate: UIResponder, UIApplicationDelegate {
    var window: UIWindow?
    func application(_ a: UIApplication, didFinishLaunchingWithOptions o: [UIApplication.LaunchOptionsKey: Any]?) -> Bool {
        window = UIWindow(frame: UIScreen.main.bounds)
        window?.rootViewController = EditorController()
        window?.makeKeyAndVisible()
        return true
    }
}

final class EditorController: UIViewController, WKNavigationDelegate, WKScriptMessageHandler {
    private var web: WKWebView!
    private let files = FileBridge()

    override func viewDidLoad() {
        super.viewDidLoad()
        view.backgroundColor = UIColor(red: 0.05, green: 0.09, blue: 0.11, alpha: 1)
        Log.line("start iOS \(UIDevice.current.systemVersion) root=\(files.rootName ?? "-") source=\(files.rootSource)")
        let c = WKWebViewConfiguration()
        c.setURLSchemeHandler(BundleSchemeHandler(files: files), forURLScheme: appScheme)
        files.presenter = self
        c.userContentController.addScriptMessageHandler(files, contentWorld: .page, name: "mihrabNative")
        // قراءة ما يظهر داخل كل إطار، من عالم معزول لا تصل إليه الصفحة
        c.userContentController.add(self, contentWorld: .defaultClient, name: "probe")
        c.userContentController.addUserScript(WKUserScript(source: """
        for (const t of [4000, 9000, 15000]) setTimeout(() => {
          if (window === top) return;
          const ext = performance.getEntriesByType('resource').map(e => e.name).filter(n => /^https?:/.test(n));
          webkit.messageHandlers.probe.postMessage(JSON.stringify({ at: t, url: location.href.slice(0, 90), text: (document.body?.innerText || '').slice(0, 160), dir: document.body ? getComputedStyle(document.body).direction : '', css: document.styleSheets.length, js: performance.getEntriesByType('resource').map(e => e.name).filter(n => /\\.js/.test(n)).map(n => n.split('/').pop().slice(0, 30)), ext }));
        }, t);
        """, injectionTime: .atDocumentStart, forMainFrameOnly: false, in: .defaultClient))
        let start = { [self] in
            web = WKWebView(frame: .zero, configuration: c)
            web.isInspectable = true
            web.navigationDelegate = self
            web.scrollView.bounces = false
            web.scrollView.contentInsetAdjustmentBehavior = .never
            web.translatesAutoresizingMaskIntoConstraints = false
            view.addSubview(web)
            NSLayoutConstraint.activate([
                web.topAnchor.constraint(equalTo: view.safeAreaLayoutGuide.topAnchor),
                web.leadingAnchor.constraint(equalTo: view.leadingAnchor), web.trailingAnchor.constraint(equalTo: view.trailingAnchor),
                web.bottomAnchor.constraint(equalTo: view.keyboardLayoutGuide.topAnchor)])
            web.load(URLRequest(url: URL(string: "\(appScheme)://app/index.html")!))
        }
        if stage == "store" { start(); return }
        // بلا شبكة: كل http وhttps وws محجوب في كل الإطارات
        let block = #"[{"trigger":{"url-filter":"^https?://"},"action":{"type":"block"}},{"trigger":{"url-filter":"^wss?://"},"action":{"type":"block"}}]"#
        WKContentRuleListStore.default().compileContentRuleList(forIdentifier: "offline", encodedContentRuleList: block) { list, error in
            guard let list else { Log.line("FATAL no offline rules \(String(describing: error))"); return }
            c.userContentController.add(list); Log.line("offline rules on"); start()
        }
    }

    func userContentController(_ u: WKUserContentController, didReceive m: WKScriptMessage) { Log.line("frame \(m.body)") }
    func webView(_ w: WKWebView, didFail n: WKNavigation!, withError e: Error) { Log.line("nav fail \(e)") }
    func webView(_ w: WKWebView, didFailProvisionalNavigation n: WKNavigation!, withError e: Error) { Log.line("nav fail \(e)") }
    func webViewWebContentProcessDidTerminate(_ w: WKWebView) { Log.line("web process died"); w.reload() }
}

/// يخدم الورشة، وإطارات webview، ومواردها من الحزمة. وموارد المجلد المفتوح للقراءة فقط.
final class BundleSchemeHandler: NSObject, WKURLSchemeHandler {
    private let root = Bundle.main.resourceURL!.appendingPathComponent("web").standardizedFileURL
    private let files: FileBridge
    private var live = Set<ObjectIdentifier>()
    private let queue = DispatchQueue(label: "scheme", attributes: .concurrent)
    init(files: FileBridge) { self.files = files }
    static let types = ["html": "text/html", "js": "text/javascript", "mjs": "text/javascript", "css": "text/css", "json": "application/json", "svg": "image/svg+xml",
        "png": "image/png", "ico": "image/x-icon", "ttf": "font/ttf", "woff2": "font/woff2", "woff": "font/woff", "wasm": "application/wasm", "md": "text/markdown"]

    func webView(_ w: WKWebView, start task: WKURLSchemeTask) {
        let id = ObjectIdentifier(task); live.insert(id)
        let url = task.request.url!, host = url.host(percentEncoded: false) ?? ""
        // ملف من المجلد المفتوح: لا يخدم إلا لـwebview معروف، وداخل جذوره التي تقولها الورشة الآن
        if host.contains("mihrab-file+") {
            let mark = ".mihrab-file+.vscode-resource.vscode-cdn.net"
            let handle = host.hasSuffix(mark) ? String(host.dropLast(mark.count)) : ""
            // معرف سليم الشكل فقط، لأنه يدخل في نص الشيفرة. والدالة القديمة لأن الحديثة تطلب libswiftWebKit، وهي غائبة في iOS 18.5
            guard UUID(uuidString: handle) != nil else { answer(task, id, url) { nil }; return }
            w.evaluateJavaScript("(globalThis.__mihrabWebviews?.get('\(handle)')?.contentOptions?.localResourceRoots ?? []).filter(r => r.scheme === 'mihrab-file').map(r => r.path)") { [self] r, _ in
                let roots = r as? [String] ?? []
                answer(task, id, url) { [files] in try? files.resolve(url.path(percentEncoded: false), within: roots) }
            }
        } else { answer(task, id, url) { [self] in locate(url) } }
    }
    private func answer(_ task: WKURLSchemeTask, _ id: ObjectIdentifier, _ url: URL, _ find: @escaping () -> URL?) {
        queue.async { [self] in
            let file = find()
            let data = file.flatMap { try? Data(contentsOf: $0, options: .mappedIfSafe) }
            DispatchQueue.main.async { [self] in
                guard live.remove(id) != nil else { return }
                if url.host() == "app", ["index.html", "boot.js", "workbench.web.main.internal.js"].contains(url.lastPathComponent) { Log.line("served \(url.lastPathComponent)") }
                if data == nil { Log.line("404 \(url.absoluteString.prefix(200))") }
                let type = Self.types[url.pathExtension.lowercased()] ?? "application/octet-stream"
                let head = ["Content-Type": type.hasPrefix("text") || type.hasSuffix("json") ? type + "; charset=utf-8" : type,
                            "Content-Length": "\(data?.count ?? 0)", "Access-Control-Allow-Origin": "*", "Cache-Control": "no-cache"]
                task.didReceive(HTTPURLResponse(url: url, statusCode: data == nil ? 404 : 200, httpVersion: "HTTP/1.1", headerFields: head)!)
                task.didReceive(data ?? Data()); task.didFinish()
            }
        }
    }
    func webView(_ w: WKWebView, stop task: WKURLSchemeTask) { live.remove(ObjectIdentifier(task)) }

    private func locate(_ url: URL) -> URL? {
        let host = url.host(percentEncoded: false) ?? "", path = url.path(percentEncoded: false)
        if host.hasSuffix(".vscode-resource.vscode-cdn.net") {
            guard host.hasPrefix(appScheme + "+app.") else { return nil }
        } else if host.hasSuffix(".webview") {
            guard path.hasPrefix("/out/vs/workbench/contrib/webview/browser/pre/") else { return nil }
        } else if host != "app" { return nil }
        let f = root.appendingPathComponent(path).standardizedFileURL
        return f.path.hasPrefix(root.path + "/") ? f : nil
    }
}
