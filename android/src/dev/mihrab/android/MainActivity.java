package dev.mihrab.android;

import android.app.*;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.res.ColorStateList;
import android.content.res.Configuration;
import android.graphics.*;
import android.net.Uri;
import android.os.*;
import android.view.*;
import android.webkit.*;
import android.widget.*;
import android.window.OnBackInvokedDispatcher;
import android.window.SystemOnBackInvokedCallbacks;
import java.io.File;
import java.util.List;

/** One window: Mihrab's own interface, served by the server inside this app. */
public class MainActivity extends Activity {
    private final Handler ui = new Handler(Looper.getMainLooper());
    private FrameLayout root; private LinearLayout wait; private ProgressBar spinner; private TextView text; private Button retry;
    private WebView web, link; private Shell shell; private boolean asked, up, stuck; private long loading, bare, patience = 15000;
    private static final String STUCK = "لم يظهر المحرر. أعد المحاولة، فإن تكرر ذلك فحدّث تطبيق Android System WebView من متجر التطبيقات.";
    private static final int FILES = 3; // beside Shell.EXPORT
    private ValueCallback<Uri[]> files;
    /** The server the page was opened on, by its token; and where to open it again. */
    private String shown, address;
    /** The keyboard is open. */
    private boolean typing;

    @Override protected void onCreate(Bundle s) {
        super.onCreate(s);
        root = new FrameLayout(this); root.setBackgroundColor(0xff0d1f1c);
        root.setOnApplyWindowInsetsListener((v, in) -> {
            if (Build.VERSION.SDK_INT >= 30) {
                Insets i = in.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.ime() | WindowInsets.Type.displayCutout());
                v.setPadding(i.left, i.top, i.right, i.bottom);
                if (shell != null) shell.setKeyboard(in.isVisible(WindowInsets.Type.ime()));
                typing = in.isVisible(WindowInsets.Type.ime());
            } else {
                v.setPadding(in.getSystemWindowInsetLeft(), in.getSystemWindowInsetTop(), in.getSystemWindowInsetRight(), in.getSystemWindowInsetBottom());
                if (shell != null) shell.setKeyboard(in.getSystemWindowInsetBottom() > in.getStableInsetBottom());
            }
            // The padding above is their room: a newer WebView handed them again adds it a second time, as safe-area-inset-bottom under every bottom sheet.
            return Build.VERSION.SDK_INT >= 30 ? WindowInsets.CONSUMED : in.consumeSystemWindowInsets().consumeDisplayCutout();
        });
        // A swipe that turns a page of the key row may begin at the edge of the screen: the system would take it for Back and close the keyboard. Only the row's own strip, above the keyboard, and only while it is open.
        root.addOnLayoutChangeListener((v, l, t, r, b, ol, ot, or, ob) -> {
            if (Build.VERSION.SDK_INT < 30) return;
            int end = b - t - v.getPaddingBottom(), row = Math.round(57 * getResources().getDisplayMetrics().density); // KEY_ROW_HEIGHT
            v.setSystemGestureExclusionRects(typing ? List.of(new Rect(0, end - row, r - l, end)) : List.of());
        });
        text = new TextView(this); text.setTextColor(0xffd7e4e0); text.setTextSize(18); text.setGravity(Gravity.CENTER); text.setTextDirection(View.TEXT_DIRECTION_RTL);
        text.setAccessibilityLiveRegion(View.ACCESSIBILITY_LIVE_REGION_POLITE);
        spinner = new ProgressBar(this);
        retry = new Button(this); retry.setText("أعد المحاولة"); retry.setOnClickListener(v -> { if (stuck) { shown = null; patience = 30000; } start(); });
        retry.setBackgroundTintList(ColorStateList.valueOf(0xff31a796)); retry.setTextColor(0xff062420); // The dark theme's button colours.
        int gap = Math.round(24 * getResources().getDisplayMetrics().density);
        wait = new LinearLayout(this); wait.setOrientation(LinearLayout.VERTICAL); wait.setGravity(Gravity.CENTER); wait.setPadding(gap, gap, gap, gap);
        wait.setBackgroundColor(0xff0d1f1c); wait.setClickable(true);
        for (View v : new View[]{spinner, text, retry}) {
            LinearLayout.LayoutParams at = new LinearLayout.LayoutParams(-2, -2); at.setMargins(0, gap / 2, 0, gap / 2); wait.addView(v, at);
        }
        root.addView(wait, new FrameLayout.LayoutParams(-1, -1)); setContentView(root);
        // From Android 16 on Back would finish the window, and the page with it; this keeps both, as leaving with Home does. Shell's callback comes after it, so before it.
        if (Build.VERSION.SDK_INT >= 36) getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, SystemOnBackInvokedCallbacks.moveTaskToBackCallback(this));
        start();
    }

    private void start() { ServerService.start(this); watch(); }

    /** Follows the server while the window is on screen: opens the page, opens it again on a server that replaced a fallen one, or says what went wrong. */
    private void watch() {
        ui.removeCallbacksAndMessages(null);
        boolean failed = ServerService.failed;
        String token = ServerService.token;
        if (ServerService.ready && !token.equals(shown)) { shown = token; open(); }
        if (failed || !up) wait.setVisibility(View.VISIBLE);
        // A screen reader hears the wait, not the page behind it.
        if (web != null) web.setImportantForAccessibility(failed || !up ? View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS : View.IMPORTANT_FOR_ACCESSIBILITY_AUTO);
        boolean ask = failed || stuck; String say = stuck && !failed ? STUCK : ServerService.status;
        if (!say.contentEquals(text.getText())) text.setText(say);
        spinner.setVisibility(ask ? View.GONE : View.VISIBLE); retry.setVisibility(ask ? View.VISIBLE : View.GONE);
        if (!failed) ui.postDelayed(this::watch, up ? 1000 : 200);
        if (!failed && web != null && !up) look(web);
    }

    /** The wait ends when the editor is there, not when its page is: a page may finish and its editor never start. Then the page is opened again, once; after that the user is told, and a page that is only slow may still end the wait. A page that is still loading is left alone: the first time takes long on a slow phone. */
    private void look(WebView page) {
        page.evaluateJavascript("(w=>!w?document.readyState:/-(json|tmTheme)( |$)/.test(w.className)?'up':'bare')(document.querySelector('.monaco-workbench'))", state -> {
            if (page != web || up || ServerService.failed) return; // The reason and the retry button stay.
            // Before its theme arrives (seconds, the first time on a slow phone) the editor is in the light colours of another product. A theme that never comes does not hold it.
            if ("\"bare\"".equals(state)) {
                if (bare == 0) bare = SystemClock.uptimeMillis();
                if (SystemClock.uptimeMillis() - bare < 10000) return;
            } else if (!"\"up\"".equals(state)) {
                if (!"\"complete\"".equals(state)) loading = SystemClock.uptimeMillis();
                else if (!stuck && SystemClock.uptimeMillis() - loading > patience) { if (patience > 15000) stuck = true; else shown = null; patience *= 2; }
                return;
            }
            // In the page is not yet on the screen: a slow phone shows neither the wait nor the editor in between.
            page.postVisualStateCallback(0, new WebView.VisualStateCallback() { @Override public void onComplete(long id) { drawn(page); } });
        });
    }

    private void drawn(WebView page) {
        if (page != web || up || ServerService.failed) return;
        up = true; stuck = false; patience = 15000; wait.setVisibility(View.GONE);
        // Asked over the editor, not over the wait; without it the server works and its notification is hidden.
        if (!asked && Build.VERSION.SDK_INT >= 33) requestPermissions(new String[]{"android.permission.POST_NOTIFICATIONS"}, 1);
        asked = true;
    }

    private static String base() { return "http://127.0.0.1:" + ServerService.PORT + "/"; }

    /** The folder that is open, for the next page, and for the next start: the system ends an app it needs the memory of. The server moves the token from the address into a cookie; a page that never got that far still has it. */
    private void keep(String at) {
        if (at == null || !at.startsWith(base() + "?")) return;
        address = at.replaceAll("&tkn=[^&]*$", "");
        getPreferences(MODE_PRIVATE).edit().putString("address", address).apply();
    }

    /** Where the last page was, unless its folder is gone since. */
    private String kept() {
        String at = getPreferences(MODE_PRIVATE).getString("address", ""), folder = Uri.parse(at).getQueryParameter("folder");
        return at.startsWith(base() + "?") && (folder == null || new File(folder).isDirectory()) ? at : base() + "?folder=" + Uri.encode(ServerService.projects(this).getPath(), "/");
    }

    private void outside(String u) {
        if (u.startsWith("https:") || u.startsWith("http:") || u.startsWith("mailto:"))
            try { startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(u))); } catch (Exception ignored) { }
    }

    /** The window of a link: never shown and never loaded, it only learns the address. One of the editor's own, such as another folder, opens in the page. */
    private WebView link() {
        final WebView w = new WebView(this);
        w.getSettings().setBlockNetworkLoads(true);
        w.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                String u = r.getUrl().toString();
                ui.post(() -> { if (v == link) closeLink(); });
                if (!u.startsWith(base())) outside(u); else if (web != null) web.loadUrl(u);
                return true;
            }
            @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) { if (v == link) closeLink(); return true; }
        });
        return w;
    }

    private void closeLink() { if (link != null) link.destroy(); link = null; }

    private void closePage() {
        closeLink();
        if (web == null) return;
        keep(web.getUrl());
        chosen(null);
        shell.pageEnded(); root.removeView(web); web.destroy(); shell = null; web = null; up = stuck = false; bare = 0;
    }

    // Out of sight nothing is opened again: the system may have taken the page to give its memory to another app.
    @Override protected void onStart() { super.onStart(); loading = SystemClock.uptimeMillis(); if (shell != null) shell.setVisible(true); watch(); }
    @Override protected void onStop() { ui.removeCallbacksAndMessages(null); if (shell != null) shell.setVisible(false); super.onStop(); }
    // The notification that was posted before the permission is not shown by itself.
    @Override public void onRequestPermissionsResult(int code, String[] names, int[] results) { start(); }

    /** The page waits for an answer, even when nothing was chosen: without one it never asks again. */
    private void chosen(Uri[] uris) { ValueCallback<Uri[]> to = files; files = null; if (to != null) to.onReceiveValue(uris); }

    private static Uri[] uris(Intent data) {
        ClipData many = data.getClipData();
        if (many == null) return data.getData() == null ? null : new Uri[]{data.getData()};
        Uri[] all = new Uri[many.getItemCount()];
        for (int i = 0; i < all.length; i++) all[i] = many.getItemAt(i).getUri();
        return all;
    }

    @Override protected void onActivityResult(int code, int result, Intent data) {
        if (code == FILES) chosen(result == RESULT_OK && data != null ? uris(data) : null);
        if (code == Shell.EXPORT && shell != null) shell.exportTo(result == RESULT_OK && data != null ? data.getData() : null);
    }

    @Override protected void onDestroy() { ui.removeCallbacksAndMessages(null); closePage(); super.onDestroy(); }

    private void open() {
        closePage();
        if (address == null) address = kept();
        WebView.setWebContentsDebuggingEnabled((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0); // The published app is closed to adb.
        web = new WebView(this); web.setBackgroundColor(0xff0d1f1c);
        WebSettings w = web.getSettings(); w.setJavaScriptEnabled(true); w.setDomStorageEnabled(true); w.setTextZoom(100); w.setSupportMultipleWindows(true);
        final Shell page = shell = new Shell(this, web, base());
        // "Upload…" in the explorer. The system's own screen gives the files that were chosen and no others, so the app needs no permission to the rest.
        web.setWebChromeClient(new WebChromeClient() {
            // Android asks this in its own words, and in the phone's language. The page asks only when something it holds is not kept yet.
            @Override public boolean onJsBeforeUnload(WebView v, String u, String m, JsResult r) {
                new AlertDialog.Builder(MainActivity.this).setMessage("قد لا يكون كل ما كتبته محفوظًا. أتترك هذه الصفحة؟")
                    .setPositiveButton("ابق فيها", (d, w) -> r.cancel()).setNegativeButton("اتركها", (d, w) -> r.confirm()).setOnCancelListener(d -> r.cancel()).show();
                return true;
            }
            @Override public boolean onShowFileChooser(WebView v, ValueCallback<Uri[]> answer, FileChooserParams p) {
                chosen(null);
                files = answer;
                Intent ask = new Intent(Intent.ACTION_OPEN_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).setType("*/*")
                    .putExtra(Intent.EXTRA_ALLOW_MULTIPLE, p.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE);
                try { startActivityForResult(ask, FILES); } catch (ActivityNotFoundException e) { chosen(null); }
                return true;
            }
            // A link is a window.open(). Without a window to give it, the WebView hands the page itself, and the editor ends as if it were left.
            @Override public boolean onCreateWindow(WebView v, boolean dialog, boolean touched, Message to) {
                closeLink();
                ((WebView.WebViewTransport) to.obj).setWebView(link = link());
                to.sendToTarget();
                return true;
            }
        });
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
                String u = r.getUrl().toString();
                if (!r.isForMainFrame() || u.startsWith(base())) return false;
                outside(u);
                return true;
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
                WebResourceResponse key = Secrets.answer(r, base());
                return key != null ? key : Pages.answer(r, getFilesDir());
            }
            @Override public void onPageStarted(WebView v, String u, Bitmap icon) { page.pageEnded(); }
            @Override public void onPageFinished(WebView v, String u) { page.pageFinished(); keep(u); }
            // The system took the page's memory. Unhandled, it would end the app, and the server and terminals with it.
            @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
                if (v == web) { closePage(); shown = null; }
                return true;
            }
        });
        root.addView(web, 0, new FrameLayout.LayoutParams(-1, -1));
        Secrets.offer(base());
        Pages.offer(getFilesDir());
        web.loadUrl(Uri.parse(address).buildUpon().appendQueryParameter("tkn", ServerService.token).toString());
        web.requestFocus(); loading = SystemClock.uptimeMillis();
    }

    @Override public void onConfigurationChanged(Configuration c) { super.onConfigurationChanged(c); if (shell != null) shell.setFontScale(c.fontScale); }

    // Before Android 16. From 16 on the system asks the registered callbacks; 13 to 15 would do so only with enableOnBackInvokedCallback in the manifest.
    @Override public void onBackPressed() { if (shell == null || !shell.back()) moveTaskToBack(true); }
}
