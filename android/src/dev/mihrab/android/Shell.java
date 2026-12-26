package dev.mihrab.android;

import android.app.Activity;
import android.content.*;
import android.net.Uri;
import android.os.*;
import android.provider.DocumentsContract;
import android.provider.OpenableColumns;
import android.database.Cursor;
import android.view.HapticFeedbackConstants;
import android.webkit.*;
import android.window.OnBackInvokedCallback;
import android.window.OnBackInvokedDispatcher;
import java.io.*;
import java.util.*;
import org.json.JSONArray;
import org.json.JSONException;
import org.json.JSONObject;

/**
 * What the page cannot see for itself, and what it cannot do. The other end is patches/core/mihrabPhoneShell.ts.
 * To the page: {type:'state', keyboard, fontScale}, {type:'back'}, {type:'clipboard', id, text}
 * and {type:'exported', id, result, name, files, skipped}.
 * From it: {type:'ready'}, {type:'back', any}, {type:'tap'}, {type:'paste', id}
 * and {type:'export', id, paths, zip, name}.
 * A message port reaches the main page only; a JavaScript interface would be visible to every frame, extension pages included.
 */
final class Shell {
    private static final int RETRY_MS = 250, LATER_MS = 5000, MINUTE = 60000 / RETRY_MS;
    static final int EXPORT = 2;
    private final Activity activity; private final WebView web; private final Uri origin;
    private final Handler ui = new Handler(Looper.getMainLooper());
    private WebMessagePort port; private boolean loaded, visible = true, ready, keyboard, any; private int page, greetings; private float fontScale;
    private static JSONObject export; // waits for the user to choose where; the system may take the page meanwhile, and the copy is still wanted
    private final Runnable greeting = this::greet;
    private Object callback; // OnBackInvokedCallback, absent before Android 13

    Shell(Activity activity, WebView web, String origin) {
        this.activity = activity; this.web = web; this.origin = Uri.parse(origin);
        fontScale = activity.getResources().getConfiguration().fontScale;
    }

    /** Another page is loading, or the window closes this one: its port goes with it, and Back is the system's again. */
    void pageEnded() { page++; loaded = ready = false; port = null; setAny(false); }

    /** The page listens once the workbench runs, some time after it has loaded; the greeting is repeated until it answers, however long that takes, or until the page goes. A page that takes itself for a computer never answers: after a minute it is asked seldom, and never while out of sight. */
    void pageFinished() { loaded = true; greetings = 0; greet(); }
    void setVisible(boolean now) { visible = now; greet(); }

    private void greet() {
        ui.removeCallbacks(greeting);
        if (!loaded || !visible || ready) return;
        final int forPage = page;
        if (port != null) port.close();
        WebMessagePort[] pair = web.createWebMessageChannel();
        port = pair[0];
        port.setWebMessageCallback(new WebMessagePort.WebMessageCallback() {
            @Override public void onMessage(WebMessagePort p, WebMessage m) { if (forPage == page) receive(m.getData()); }
        });
        web.postWebMessage(new WebMessage("mihrab-shell", new WebMessagePort[]{pair[1]}), origin);
        ui.postDelayed(greeting, ++greetings < MINUTE ? RETRY_MS : LATER_MS);
    }

    private void receive(String data) {
        try {
            JSONObject m = new JSONObject(data);
            switch (m.getString("type")) {
                case "ready": ready = true; sendState(); break;
                case "back": setAny(m.getBoolean("any")); break;
                case "paste": send(new JSONObject().put("type", "clipboard").put("id", m.getInt("id")).put("text", clipboard())); break;
                case "export": askWhere(m); break;
                case "tap": web.performHapticFeedback(HapticFeedbackConstants.KEYBOARD_TAP); break; // silent when the user turned touch feedback off
            }
        } catch (JSONException ignored) { }
    }

    /** A WebView refuses the page the clipboard and never asks the user; an app in front may read it. */
    private String clipboard() {
        ClipData clip = activity.getSystemService(ClipboardManager.class).getPrimaryClip();
        CharSequence text = clip == null || clip.getItemCount() == 0 ? null : clip.getItemAt(0).getText();
        return text == null ? "" : text.toString();
    }

    /** The system's own screen asks where the copy goes, so the app needs no permission to the phone's files. */
    private void askWhere(JSONObject m) throws JSONException {
        if (export != null) exported(export, "cancelled", null, null);
        export = m;
        Intent ask = new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE).putExtra(Intent.EXTRA_TITLE, m.getString("name"))
            .setType(m.getBoolean("zip") ? "application/zip" : "application/octet-stream");
        try { activity.startActivityForResult(ask, EXPORT); } catch (ActivityNotFoundException e) { export = null; exported(m, "failed", null, null); }
    }

    /** Null when the user turned back. */
    void exportTo(Uri to) {
        JSONObject m = export; export = null;
        if (m == null) { if (to != null) delete(to); return; } // the system took the app meanwhile, and has made an empty file
        if (to == null) { exported(m, "cancelled", null, null); return; }
        new Thread(() -> {
            Export e = null; String result = "failed";
            try {
                e = new Export(new File(activity.getFilesDir(), "home"));
                List<File> from = new ArrayList<>(); JSONArray paths = m.getJSONArray("paths");
                for (int i = 0; i < paths.length(); i++) from.add(new File(paths.getString(i)));
                OutputStream out = activity.getContentResolver().openOutputStream(to, "wt");
                if (out == null) throw new IOException("nowhere to write");
                e.write(from, m.getBoolean("zip"), out);
                result = "done";
            } catch (IOException | JSONException | RuntimeException x) {
                android.util.Log.w("Mihrab", "export", x);
                // Half a ZIP looks like a whole one until the day it is needed.
                delete(to);
            }
            String r = result, name = r.equals("done") ? nameOf(to) : null; Export done = e;
            ui.post(() -> exported(m, r, name, done));
        }, "export").start();
    }

    private void delete(Uri to) {
        try { DocumentsContract.deleteDocument(activity.getContentResolver(), to); } catch (Exception ignored) { }
    }

    private String nameOf(Uri to) {
        try (Cursor c = activity.getContentResolver().query(to, new String[]{OpenableColumns.DISPLAY_NAME}, null, null, null)) {
            return c != null && c.moveToFirst() ? c.getString(0) : null;
        } catch (RuntimeException e) { return null; }
    }

    private void exported(JSONObject m, String result, String name, Export e) {
        try {
            send(new JSONObject().put("type", "exported").put("id", m.getInt("id")).put("result", result).put("name", name == null ? m.getString("name") : name)
                .put("files", e == null ? 0 : e.files).put("skipped", e == null ? 0 : e.skipped));
        } catch (JSONException ignored) { }
    }

    void setKeyboard(boolean open) { if (open != keyboard) { keyboard = open; sendState(); } }
    void setFontScale(float scale) { if (scale != fontScale) { fontScale = scale; sendState(); } }

    private void sendState() {
        try { send(new JSONObject().put("type", "state").put("keyboard", keyboard).put("fontScale", (double) fontScale)); } catch (JSONException ignored) { }
    }
    private void send(JSONObject m) { if (ready && port != null) port.postMessage(new WebMessage(m.toString())); }

    /** Back closes what the page has open. With nothing open MainActivity's callback leaves the app, and the system previews that. */
    private void setAny(boolean now) {
        if (now == any) return;
        any = now;
        if (Build.VERSION.SDK_INT < 33) return;
        OnBackInvokedDispatcher d = activity.getOnBackInvokedDispatcher();
        if (callback == null) callback = (OnBackInvokedCallback) this::back;
        if (any) d.registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, (OnBackInvokedCallback) callback);
        else d.unregisterOnBackInvokedCallback((OnBackInvokedCallback) callback);
    }

    /** False when there was nothing to close. */
    boolean back() {
        if (any) try { send(new JSONObject().put("type", "back")); } catch (JSONException ignored) { }
        return any;
    }
}
