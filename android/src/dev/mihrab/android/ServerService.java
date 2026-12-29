package dev.mihrab.android;

import android.app.*;
import android.content.*;
import android.content.pm.ServiceInfo;
import android.os.*;
import android.system.Os;
import android.util.Log;
import java.io.*;
import java.util.*;
import java.lang.Process;

/** Runs Mihrab's own server (Node) as a child process of the app and keeps it alive. */
public class ServerService extends Service {
    static final String TAG = "Mihrab";
    static final int PORT = Flavor.PORT; // written by build_apk.py: the preview and the published app run side by side
    private static final String STARTING = "يبدأ محراب…",
        STOPPED = "توقف خادم محراب. أعد المحاولة، فإن تكرر ذلك فأعد تشغيل الهاتف.";
    static volatile String status = STARTING;
    static volatile boolean ready, failed;
    /** New for every run of the server. The page keeps a copy in its cookie, but an old one opens nothing: whoever takes the port after a crash learns nothing useful. */
    static volatile String token;
    private static Process proc;
    private static Thread worker;
    private volatile boolean stopped;
    private int startId;

    /** Starts the server, or tries again after a failure. The window calls it before it begins to wait. */
    static void start(Context c) {
        if (failed) { status = STARTING; failed = false; }
        c.startForegroundService(new Intent(c, ServerService.class));
    }
    static File projects(Context c) { return new File(c.getFilesDir(), "home/projects"); }

    @Override public IBinder onBind(Intent i) { return null; }

    @Override public int onStartCommand(Intent i, int f, int id) {
        startId = id;
        getSystemService(NotificationManager.class).createNotificationChannel(new NotificationChannel("server", "خادم محراب", NotificationManager.IMPORTANCE_LOW));
        Notification n = notification();
        if (Build.VERSION.SDK_INT >= 34) startForeground(1, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE); else startForeground(1, n);
        synchronized (ServerService.class) {
            if (worker == null) { worker = new Thread(this::run, "mihrab-server"); worker.start(); }
        }
        return START_NOT_STICKY; // A server without its window serves no one; opening the app starts both.
    }

    private Notification notification() {
        PendingIntent open = PendingIntent.getActivity(this, 0, new Intent(this, MainActivity.class), PendingIntent.FLAG_IMMUTABLE);
        return new Notification.Builder(this, "server").setSmallIcon(R.drawable.ic_notification)
            .setContentTitle(ready ? "محراب يعمل" : STARTING).setContentIntent(open).setOngoing(true).build();
    }
    private void setReady(boolean now) { ready = now; getSystemService(NotificationManager.class).notify(1, notification()); }

    @Override public void onDestroy() {
        stopped = true;
        synchronized (ServerService.class) { worker = null; ready = false; if (proc != null) proc.destroy(); }
        super.onDestroy();
    }

    private void run() {
        String why = "تعذر تجهيز محراب. تأكد من وجود مساحة فارغة في الهاتف، ثم أعد المحاولة.";
        try {
            File root = getFilesDir();
            install(root);
            why = STOPPED;
            for (int attempt = 0; attempt < 4 && !stopped; attempt++) {
                long t0 = SystemClock.elapsedRealtime();
                boolean busy = serve(root);
                if (stopped) return;
                boolean worked = ready, long_ = SystemClock.elapsedRealtime() - t0 > 60000;
                setReady(false);
                why = busy ? "المنفذ " + PORT + " الذي يعمل عليه محراب يشغله تطبيق آخر. أغلق التطبيقات الأخرى، ثم أعد المحاولة." : STOPPED;
                if (long_ && !worked) break;
                if (long_) attempt = 0;
                if (attempt < 3) Thread.sleep(1000L << attempt);
            }
        } catch (Throwable e) { Log.e(TAG, "server", e); }
        if (stopped) return;
        synchronized (ServerService.class) { worker = null; }
        status = why; failed = true;
        // On the main thread, after any new start: a retry that got there first keeps the service.
        new Handler(Looper.getMainLooper()).post(() -> { if (failed) { stopForeground(true); stopSelf(startId); } });
    }

    private void install(File root) throws Exception {
        long stamp = getPackageManager().getPackageInfo(getPackageName(), 0).lastUpdateTime;
        File mark = new File(root, "installed-" + stamp);
        if (!mark.exists()) {
            long t0 = SystemClock.elapsedRealtime();
            File[] before = root.listFiles((d, n) -> n.startsWith("installed-"));
            status = before.length == 0 ? "يُجهَّز محراب لأول مرة، وقد يستغرق ذلك قليلًا…" : "يُجهَّز محراب بعد التحديث، وقد يستغرق ذلك قليلًا…";
            for (File old : before) old.delete();
            // Only the app's own trees are replaced; home/ holds the user's projects and settings.
            exec("/system/bin/rm", "-rf", root + "/mihrab", root + "/usr");
            Process p = new ProcessBuilder("/system/bin/tar", "-xf", "-", "-C", root.getPath()).redirectErrorStream(true)
                .redirectOutput(ProcessBuilder.Redirect.appendTo(new File(root, "server.log"))).start();
            try (InputStream in = getAssets().open("payload.tar"); OutputStream out = p.getOutputStream()) {
                byte[] b = new byte[1 << 16]; for (int r; (r = in.read(b)) > 0; ) out.write(b, 0, r);
            }
            if (p.waitFor() != 0) throw new IOException("tar");
            mark.createNewFile();
            Log.i(TAG, "installed in " + (SystemClock.elapsedRealtime() - t0) + " ms");
        }
        // Programs may only be executed from the package's native library directory; it moves on every update.
        String lib = getApplicationInfo().nativeLibraryDir;
        new File(root, "usr/bin").mkdirs(); projects(this).mkdirs(); new File(root, "tmp").mkdirs();
        link(lib + "/libnode.so", new File(root, "usr/bin/node"));
        link(lib + "/libbash.so", new File(root, "usr/bin/bash"));
        link(lib + "/libripgrep.so", new File(root, "usr/bin/rg"));
        link(lib + "/libgit.so", new File(root, "usr/bin/git"));
        for (String n : new String[]{"git-upload-pack", "git-receive-pack"}) link(lib + "/libgit.so", new File(root, "usr/libexec/git-core/" + n)); // the other side, when it is a folder on the phone
        for (String n : new String[]{"git-remote-http", "git-remote-https"}) link(lib + "/libgit-remote-http.so", new File(root, "usr/libexec/git-core/" + n));
        for (String a : new String[]{"linux-x64", "linux-arm64"}) {
            File d = new File(root, "mihrab/node_modules/@vscode/ripgrep-universal/bin/" + a); d.mkdirs();
            link(lib + "/libripgrep.so", new File(d, "rg"));
        }
        // Node trusts what the phone trusts: the system's certificates, joined into the one file OpenSSL reads.
        File cas = new File("/apex/com.android.conscrypt/cacerts"); if (cas.list() == null) cas = new File("/system/etc/security/cacerts");
        try (OutputStream o = new FileOutputStream(new File(root, "usr/cacert.pem"))) {
            for (File c : cas.listFiles()) { java.nio.file.Files.copy(c.toPath(), o); o.write('\n'); }
        }
        File rc = new File(root, "home/.bashrc");
        if (!rc.exists()) try (Writer w = new FileWriter(rc)) { w.write("PS1='\\W$ '\n"); }
    }

    private static void link(String target, File at) throws Exception { at.delete(); Os.symlink(target, at.getPath()); }
    private static void exec(String... c) throws Exception { new ProcessBuilder(c).start().waitFor(); }

    /** Runs the server until it ends. ⇒ whether another program holds its port. */
    private boolean serve(File root) throws Exception {
        status = STARTING;
        long t0 = SystemClock.elapsedRealtime();
        String lib = getApplicationInfo().nativeLibraryDir, secret = UUID.randomUUID().toString().replace("-", "");
        ProcessBuilder b = new ProcessBuilder(lib + "/libnode.so", "-r", root + "/mihrab/android-pre.js", root + "/mihrab/out/server-main.js",
            "--host", "127.0.0.1", "--port", "" + PORT, "--connection-token", secret, "--accept-server-license-terms",
            "--telemetry-level", "off", "--reconnection-grace-time", "300", "--server-data-dir", root + "/home/.mihrab-server");
        Map<String, String> e = b.environment();
        e.put("LD_LIBRARY_PATH", root + "/usr/lib"); e.put("HOME", root + "/home"); e.put("TMPDIR", root + "/tmp");
        e.put("SHELL", root + "/usr/bin/bash"); e.put("PATH", root + "/home/.local/bin:" + root + "/usr/bin:/system/bin"); e.put("LANG", "C.UTF-8");
        e.put("SSL_CERT_FILE", root + "/usr/cacert.pem");
        e.put("TERMINFO", root + "/usr/share/terminfo");
        e.put("MIHRAB_USR", root + "/usr"); e.put("LD_PRELOAD", lib + "/libmihrab-exec.so"); // native/exec.c
        e.put("GIT_EXEC_PATH", root + "/usr/libexec/git-core"); e.put("GIT_TEMPLATE_DIR", root + "/usr/share/git-core/templates");
        e.put("GIT_SSL_CAINFO", root + "/usr/cacert.pem"); e.put("GIT_PAGER", "cat"); e.put("GIT_CONFIG_SYSTEM", root + "/usr/etc/gitconfig");
        e.put("npm_config_prefix", root + "/home/.local"); // "npm install -g" goes beside the projects: usr/ is replaced on every update.
        b.directory(new File(root, "home")).redirectErrorStream(true);
        final Process p;
        synchronized (ServerService.class) { if (stopped) return false; p = proc = b.start(); }
        Handler main = new Handler(Looper.getMainLooper());
        Runnable late = p::destroyForcibly; // It neither listened nor ended.
        main.postDelayed(late, 120000);
        boolean busy = false;
        File log = new File(root, "server.log");
        if (log.length() > 1 << 20) log.delete();
        try (BufferedReader out = new BufferedReader(new InputStreamReader(p.getInputStream(), "UTF-8")); PrintWriter w = new PrintWriter(new FileWriter(log, true), true)) {
            w.println("── " + new Date());
            for (String l; (l = out.readLine()) != null; ) {
                w.println(l.replace(secret, "…"));
                // Only our own server's word for it: an answer on the port may be another app's, and the window sends it the token.
                if (l.equals("Extension host agent listening on " + PORT)) {
                    main.removeCallbacks(late);
                    token = secret; setReady(true);
                    Log.i(TAG, "server ready in " + (SystemClock.elapsedRealtime() - t0) + " ms");
                } else if (!ready && l.contains("EADDRINUSE")) { busy = true; p.destroyForcibly(); } // It would stay, and never listen.
            }
        } catch (IOException ignored) { } // The pipe closes with the process.
        main.removeCallbacks(late);
        p.destroy();
        Log.e(TAG, "server exited " + p.waitFor());
        return busy;
    }
}
