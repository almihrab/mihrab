package dev.mihrab.android;

import android.webkit.ServiceWorkerClient;
import android.webkit.ServiceWorkerController;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * The frame that shows what an editor page holds: the welcome page, a Markdown preview, an extension's page. The workbench opens it at an address of its own, on
 * Microsoft's vscode-cdn.net, to keep it apart from the editor. Its three files are in the app, so they are given from there: the pages open without a network,
 * and nothing is ever asked of that host.
 */
final class Pages {
    private static final String HOST = ".vscode-cdn.net", AT = "/out/vs/workbench/contrib/webview/browser/pre/";
    private static final List<String> FILES = Arrays.asList("index.html", "fake.html", "service-worker.js");

    private Pages() { }

    /** The frame's service worker makes requests of its own, and the page's client is not asked about them. */
    static void offer(File root) {
        ServiceWorkerController.getInstance().setServiceWorkerClient(new ServiceWorkerClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebResourceRequest r) { return answer(r, root); }
        });
    }

    /** The answer to a request of that host, whatever it asks for, or null for any other host. */
    static WebResourceResponse answer(WebResourceRequest r, File root) {
        String host = r.getUrl().getHost(), path = r.getUrl().getPath();
        if (host == null || !host.toLowerCase(java.util.Locale.ROOT).endsWith(HOST)) return null;
        String name = path == null ? "" : path.substring(path.lastIndexOf('/') + 1);
        byte[] body = null;
        if (path != null && path.endsWith(AT + name) && FILES.contains(name))
            try { body = Files.readAllBytes(new File(root, "mihrab" + AT + name).toPath()); } catch (IOException missing) { }
        Map<String, String> headers = new HashMap<>();
        headers.put("Cache-Control", "no-store"); headers.put("X-Mihrab", "app"); // the second is what tests/android/smoke.mjs reads
        return new WebResourceResponse(name.endsWith(".js") ? "text/javascript" : "text/html", "utf-8", body == null ? 404 : 200, body == null ? "Not Found" : "OK",
            headers, new ByteArrayInputStream(body == null ? new byte[0] : body));
    }
}
