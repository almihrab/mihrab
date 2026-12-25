# -*- coding: utf-8 -*-
"""[T393] تطبيقُ أندرويد: ما يُحكم عليه من بانيه وملفّاته بلا شبكةٍ ولا SDK. وتشغيلُه نفسُه في android.yml على محاكٍ.

  ‏(١) التنزيل: ما خالفت بصمتُه المقفَلة لا يُستعمل ولا يبقى في المخبأ، و404 من Termux يقول كيف يُحدَّث القفل.
  ‏(٢) القفل: كلُّ حزمةٍ في المعماريّتين ببصمة، وإصداراتُ npm في روابطها.
  ‏(٣) الخادم: ثنائيّاتُ نظام البناء لا تُحمَل، والوحداتُ الأربع تُستبدل، وغيابُ ما يُستبدل يوقف البناء.
      والوحدتان المصرَّفتان مستقلّتان بمكتبة C++ عن Node.
      والرخص: لكلّ محزومٍ نصُّ رخصته ومصدرُ شيفرته في التطبيق، وما لا نصَّ له يوقف البناء.
  ‏(٤) رقمُ الإصدار يزيد بزيادة النسخة: أندرويد يرفض تثبيتَ الأقدم.
  ‏(٥) التوقيع: مفتاحُ CI من أسراره، ومفتاحُ الجهاز يُولَّد مرّةً خارج المستودع.
  ‏(٦) العقد: اسمُ الحزمة تجريبيّ، والخادمُ على 127.0.0.1 برمزٍ عشوائيّ، ولا يُفتح غيرُه
      بلا تشفير، والخدمةُ لا يناديها تطبيقٌ آخر، والأذوناتُ هذه لا غيرُها، والمُجرِّبُ يقصد التطبيقَ نفسَه.

    python tests/static/test_android_app.py
"""
import hashlib
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import urllib.error
from xml.etree import ElementTree

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
APP = os.path.join(ROOT, "android")
sys.path.insert(0, APP)
import build_apk as B  # noqa: E402

ran = bad = 0


def report(ok, label, detail=""):
    global ran, bad
    ran += 1
    if not ok:
        bad += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok or not detail else " — " + str(detail)))


def read(*rel):
    return pathlib.Path(APP, *rel).read_text(encoding="utf-8")


def stops(fn):
    """⇒ نصُّ الخطأ الذي أوقف الباني، أو "" إن لم يقف."""
    try:
        fn()
    except SystemExit as e:
        return str(e.code)
    return ""


tmp = tempfile.mkdtemp(prefix="mihrab-android-")

# ── (١) التنزيل ──
sha = lambda d: "sha256:" + hashlib.sha256(d).hexdigest()  # noqa: E731
served, calls = {"https://x/a": b"good"}, []


def fake_get(url):
    calls.append(url)
    if url not in served:
        raise urllib.error.HTTPError(url, 404, "Not Found", None, None)
    return served[url]


B.get = fake_get
cache = os.path.join(tmp, "cache")
report(B.fetch("https://x/a", sha(b"good"), cache) == b"good" and B.fetch("https://x/a", sha(b"good"), cache) == b"good" and len(calls) == 1,
       "المطابقُ يُنزَّل مرّةً ثمّ يُقرأ من المخبأ", calls)
before = sorted(os.listdir(cache))
msg = stops(lambda: B.fetch("https://x/a", sha(b"other"), cache))
report("البصمةُ غيرُ المقفَلة" in msg and sorted(os.listdir(cache)) == before, "ما خالف بصمتَه يوقف البناء ولا يبقى في المخبأ", msg)
[pathlib.Path(cache, f).write_bytes(b"tampered") for f in before]
report(B.fetch("https://x/a", sha(b"good"), cache) == b"good", "مخبأٌ عُدِّل لا يُؤخذ منه: يُنزَّل من جديد")
report(not B.digest_ok(b"good", "md5:" + hashlib.md5(b"good").hexdigest()) and not B.digest_ok(b"good", ""), "بصمةٌ بنوعٍ آخر أو فارغةٌ لا تُقبل")
report("--update-lock" in stops(lambda: B.fetch(B.TERMUX + "pool/x.deb", sha(b""), cache)), "‏404 من Termux يقول كيف يُحدَّث القفل")

# ── (٢) القفل ──
lock = B.load_lock()
report(sorted(lock["termux"]) == sorted(B.ABIS.values()) and all(sorted(v) == sorted(B.PACKAGES) for v in lock["termux"].values()),
       "القفلُ فيه حزمُ المعماريّتين كلُّها، ولا زيادة")
report(all(re.fullmatch(r"sha256:[0-9a-f]{64}", e["digest"]) and e["file"].endswith((f"_{a}.deb", "_all.deb"))
           for a, v in lock["termux"].items() for e in v.values()), "كلُّ حزمةٍ ببصمتها وبمعماريّتها")
report(set(lock["npm"]) == {"node-pty", "@parcel/watcher", "node-addon-api"}
       and all(e["integrity"].startswith("sha512-") and e["url"].endswith(f"-{e['version']}.tgz") for e in lock["npm"].values()),
       "مصادرُ npm الثلاثة ببصمةٍ وإصدارٍ يطابق رابطَه")
report(B.parse_index("Package: a\nVersion: 1\nFilename: pool/a.deb\nSHA256: ab\n\nPackage: b\nFilename: pool/b.deb\n") == {"a": {"file": "pool/a.deb", "digest": "sha256:ab"}},
       "فهرسُ Termux: حزمةٌ بلا بصمةٍ لا تدخل القفل")

# ── (٣) الخادم ──
server = os.path.join(tmp, "server")
FILES = ["out/server-main.js", "out/server-main.js.map", "node", "node.exe", "node_modules/x/build/Release/x.node", "node_modules/@vscode/ripgrep/bin/rg",
         "node_modules/rgb/rgb.js", "node_modules/node-pty/build/Release/pty.node", "node_modules/node-pty/conpty.dll", *B.REPLACED]
for rel in FILES:
    p = pathlib.Path(server, rel)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"from server")
built = {}
for f in B.BUILT.values():
    built[f] = os.path.join(tmp, f)
    pathlib.Path(built[f]).write_bytes(b"from ndk")


def pack(name):
    payload = B.Payload(os.path.join(tmp, name))
    try:
        dropped = B.add_server(payload, server, built)
    finally:
        payload.close()
    with tarfile.open(os.path.join(tmp, name)) as t:
        return dropped, {m.name: t.extractfile(m).read() for m in t}


dropped, got = pack("a.tar")
report(sorted(got) == sorted("mihrab/" + r for r in ["out/server-main.js", "node_modules/rgb/rgb.js", "android-pre.js", *B.REPLACED, *B.BUILT]),
       "من الخادم ما ليس ثنائيًّا ولا خريطةَ مصدر، ومعه الوحداتُ الأربع", sorted(got))
report(sorted(dropped) == sorted(["node", "node.exe", "node_modules/x/build/Release/x.node", "node_modules/@vscode/ripgrep/bin/rg",
                                  "node_modules/node-pty/build/Release/pty.node", "node_modules/node-pty/conpty.dll"]), "ثنائيّاتُ نظام البناء كلُّها متروكة", dropped)
report(all(got["mihrab/" + r] == pathlib.Path(APP, f).read_bytes() for r, f in B.REPLACED.items()) and all(got["mihrab/" + r] == b"from ndk" for r in B.BUILT),
       "المستبدَلُ من ملفّاتنا وممّا صُرِّف، لا من الخادم")
real, linked = os.path.realpath, os.path.join(server, "out", "server-main.js")
os.path.realpath = lambda f, **kw: "/etc/passwd" if f == linked else real(f, **kw)  # وصلةٌ رمزيّة: لا تُنشأ على ويندوز بلا إذن
report("وصلةٌ في الخادم" in stops(lambda: pack("s.tar")), "وصلةٌ إلى خارج الخادم توقف البناء: لا يُحزَم ملفٌّ من جهاز البناء")
os.path.realpath = real
gone = next(iter(B.REPLACED))
os.remove(os.path.join(server, gone))
report(gone in stops(lambda: pack("b.tar")), "وحدةٌ تُستبدل غابت عن الخادم توقف البناء باسمها")


def deb(files):
    """⇒ أرشيفُ حزمةٍ وهميّة: نصٌّ، أو `->` ورابط."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for name, body in files.items():
            m = tarfile.TarInfo(name)
            if body.startswith("->"):
                m.type, m.linkname = tarfile.SYMTYPE, body[2:]
            m.size = 0 if body.startswith("->") else len(body)
            t.addfile(m, None if m.issym() else io.BytesIO(body.encode()))
    return tarfile.open(fileobj=io.BytesIO(buf.getvalue()))


def licensed(files, sources, name):
    lic, payload = B.Licenses(), B.Payload(os.path.join(tmp, name))
    with deb(files) as t:
        for m in t:
            lic.see(m.name, m, t)
    try:
        lic.write(payload, sources)
    finally:
        payload.close()
    with tarfile.open(os.path.join(tmp, name)) as t:
        return {m.name: t.extractfile(m).read().decode() for m in t}


DOCS = {"share/doc/bash/copyright": "->../../LICENSES/GPL-3.0.txt", "share/LICENSES/GPL-3.0.txt": "GPL!", "share/doc/libicu/LICENSE": "404: Not Found",
        "share/doc/nodejs-lts/copyright": "node and ICU", "share/doc/zlib/readme": "not a license"}
sources = B.license_sources(lock, "aarch64")
report(set(sources) == {*B.PACKAGES, *lock["npm"]} - {"termux-licenses"} and all(any("Source" in l and "https://" in l for l in v) for v in sources.values()),
       "كلُّ ما يُحزَم يُذكر مصدرُ شيفرته", sources)
got = licensed(DOCS, {n: sources[n] for n in ("bash", "libicu")}, "l.tar")
report("GPL!" in got["usr/share/licenses/bash.txt"] and B.RECIPES + "bash" in got["usr/share/licenses/bash.txt"] and "node and ICU" in got["usr/share/licenses/libicu.txt"],
       "نصُّ الرخصة المشتركُ يُؤخذ من رابطه، ونصُّ libicu من Node", got)
report("zlib" in stops(lambda: licensed(DOCS, {"zlib": sources["zlib"]}, "m.tar")), "محزومٌ بلا نصّ رخصةٍ يوقف البناء باسمه")

built, tools = [], os.path.join(tmp, "ndk")
clang = pathlib.Path(tools, "toolchains", "llvm", "prebuilt", {"win32": "windows-x86_64", "darwin": "darwin-x86_64"}.get(sys.platform, "linux-x86_64"),
                     "bin", "clang++" + (".exe" if os.name == "nt" else ""))
clang.parent.mkdir(parents=True)
clang.write_bytes(b"")
real = B.run, B.npm_source, B.module_version
B.run, B.npm_source, B.module_version = built.append, lambda lock, name, cache, work: os.path.join(tmp, name), lambda server, name: lock["npm"][name]["version"]
B.compile_modules(lock, tmp, "x86_64", tools, tmp, tmp, tmp)
B.run, B.npm_source, B.module_version = real
report(len(built) == 2 and all("-static-libstdc++" in c and "-Wl,-Bsymbolic" in c for c in built),
       "الوحدتان المصرَّفتان لا تأخذان من مكتبة C++ التي في Node: خلطُهما يُتلف الذاكرة", built)

# ── (٤) الإصدار ──
order = ["1.99.99999", "1.143.18627", "1.143.18628", "1.144.1", "2.0.0", "20.999.99999"]
codes = [B.version_code(v) for v in order]
report(codes == sorted(set(codes)) and codes[-1] < 2_100_000_000, "رقمُ الإصدار يزيد بزيادة النسخة، وتحت سقف أندرويد", codes)
report("رقمُ إصدارٍ لا يُقرأ" in stops(lambda: B.version_code("1.143")), "نسخةٌ لا تُقرأ توقف البناء")

# ── (٥) التوقيع ──
ran_tools = []
B.run = lambda cmd, env=None: ran_tools.append((cmd, env)) or pathlib.Path(cmd[cmd.index("-keystore") + 1]).write_bytes(b"k")
report(not pathlib.Path(B.LOCAL_KEY).is_relative_to(ROOT), "المفتاحُ المحلّيُّ خارج المستودع", B.LOCAL_KEY)
B.LOCAL_KEY = os.path.join(tmp, "home", "k.jks")
for name in ("MIHRAB_ANDROID_KEY", "MIHRAB_ANDROID_KEY_PASS"):
    os.environ.pop(name, None)
twice = [B.signing_key("keytool") for _ in range(2)]
report(len(ran_tools) == 1 and all(key == B.LOCAL_KEY for key, _ in twice), "مفتاحُ الجهاز يُولَّد مرّةً ويبقى: وإلّا لم يُثبَّت بناءٌ فوق سابقه", ran_tools)
os.environ["MIHRAB_ANDROID_KEY_PASS"] = "s3cret"
report("مفتاحُ التوقيع ناقص" in stops(lambda: B.signing_key("keytool")), "كلمةٌ بلا مفتاحٍ توقف البناء، ولا يُوقَّع بمفتاحٍ آخر")
os.environ["MIHRAB_ANDROID_KEY"] = os.path.join(tmp, "none.jks")
report("مفتاحُ التوقيع ناقص" in stops(lambda: B.signing_key("keytool")), "مفتاحٌ لا ملفَّ له يوقف البناء")
os.environ["MIHRAB_ANDROID_KEY"] = B.LOCAL_KEY
key, env = B.signing_key("keytool")
report(key == B.LOCAL_KEY and env["MIHRAB_ANDROID_KEY_PASS"] == "s3cret" and len(ran_tools) == 1, "المفتاحُ المُعطى يُستعمل بكلمته")
builder = read("build_apk.py")
report('"--ks-pass", "env:MIHRAB_ANDROID_KEY_PASS"' in builder and "pass:" not in builder.replace("-storepass:env", ""), "كلمةُ المفتاح لا تُكتب في أمرٍ يراه غيرُه")
flow = pathlib.Path(ROOT, ".github", "workflows", "android.yml").read_text(encoding="utf-8")
steps = [s for s in flow.split("\n      - ") if "secrets." in s]
report(len(steps) == 1 and "android/build_apk.py --sign" in steps[0] and re.search(r'\[\[ -n "\$KEY" && -n "\$MIHRAB_ANDROID_KEY_PASS" \]\] \|\| \{ echo "[^"]+"; exit 1; \}', steps[0])
       and "trap 'rm -f \"$MIHRAB_ANDROID_KEY\"' EXIT" in steps[0], "المفتاحُ في خطوة التوقيع وحدَها، وغيابُه يوقفها، ويُحذف بعدها", steps)
report(flow.count("build_apk.py") == 2 and "build_apk.py --server server --abi ${{ matrix.abi }} --unsigned" in flow, "أدواتُ البناء تعمل قبل أن يحضر المفتاح")
refuse = re.search(r'from="\$\(gh api "repos/\$GITHUB_REPOSITORY/actions/runs/\$RUN_ID" --jq \.head_repository\.full_name\)"\s+'
                   r'\[\[ "\$from" == "\$GITHUB_REPOSITORY" \]\] \|\| \{ echo "[^"]+"; exit 1; \}', flow)
report(refuse and refuse.end() < flow.index("gh run download"), "لا يُوقَّع بمفتاحنا خادمٌ بُني في نسخةٍ متفرّعة")

# ── (٦) العقد ──
manifest, service, activity = read("AndroidManifest.xml"), read("src/dev/mihrab/android/ServerService.java"), read("src/dev/mihrab/android/MainActivity.java")
package = re.search(r'<manifest [^>]*package="([^"]+)"', manifest)[1]
report(package.endswith(".preview"), "اسمُ الحزمة تجريبيّ: لم يُنشر التطبيقُ بعد", package)
asked = sorted(e.get("{http://schemas.android.com/apk/res/android}name", "").removeprefix("android.permission.") for e in ElementTree.fromstring(manifest) if e.tag.startswith("uses-permission"))
report(asked == ["FOREGROUND_SERVICE", "FOREGROUND_SERVICE_SPECIAL_USE", "INTERNET", "POST_NOTIFICATIONS"], "الأذوناتُ هذه لا غيرُها: زيادتُها قرارٌ يراه المستخدم")
report(re.search(r'<service android:name="dev\.mihrab\.android\.ServerService" android:exported="false"', manifest) and 'android:allowBackup="false"' in manifest,
       "الخدمةُ لا يناديها تطبيقٌ آخر، ولا يُنسخ رمزُ الخادم احتياطيًّا")
net = read("res/xml/net.xml")
report(net.count('cleartextTrafficPermitted="true"') == 1 and re.findall(r"<domain [^>]*>([^<]+)<", net) == ["127.0.0.1"] and "base-config" not in net
       and 'android:networkSecurityConfig="@xml/net"' in manifest, "بلا تشفيرٍ إلى 127.0.0.1 وحدَه")
report('"--host", "127.0.0.1"' in service and '"--connection-token", secret,' in service and 'secret = UUID.randomUUID().toString()' in service and "--without-connection-token" not in service,
       "الخادمُ على 127.0.0.1 برمزٍ عشوائيّ: لا يدخله تطبيقٌ آخر على الهاتف")
listening = re.search(r'if \(l\.equals\("Extension host agent listening on " \+ PORT\)\) \{[^}]*token = secret; setReady\(true\);', service)
report(listening and service.count("setReady(true)") == 1 and not re.search(r"\bready = true", service) and "HttpURLConnection" not in service,
       "الصفحةُ لا تُفتح برمزها إلّا بعد أن يقول خادمُنا إنّه يستمع: المنفذُ قد يسبقه إليه تطبيقٌ آخر")
report(re.findall(r'exec\("/system/bin/rm", "-rf", (.+?)\);', service) == ['root + "/mihrab", root + "/usr"'] and service.count('"-rf"') == 1, "التحديثُ يمحو ملفّاتِ التطبيق وحدَها، لا المشاريع")
report('retry.setOnClickListener(v -> start());' in activity and "if (failed) { status = STARTING; failed = false; }" in service
       and re.search(r"private void start\(\) \{ ServerService\.start\(this\); watch\(\); \}", activity), "من فشل عنده الخادمُ يعيد المحاولةَ فتبدأ من جديد")
report("@Override protected void onDestroy() { ui.removeCallbacksAndMessages(null); closePage(); super.onDestroy(); }" in activity
       and re.search(r"onRenderProcessGone\([^)]*\) \{\s*if \(v == web\) \{ closePage\(\); shown = null; \}\s*return true;", activity),
       "النافذةُ إن أُغلقت أُغلقت صفحتُها، والصفحةُ إن أسقطها النظامُ لا تُسقط التطبيق")
report("if (!failed) ui.postDelayed(this::watch, up ? 1000 : 200);" in activity, "النافذةُ تتابع الخادمَ والمحرّرُ ظاهر: من سقط خادمُه عاد وحدَه")
report("onPageFinished(WebView v, String u) { page.pageFinished(); }" in activity and '''"document.querySelector('.monaco-workbench')?'up':document.readyState", state''' in activity and activity.count("wait.setVisibility(View.GONE)") == 1 and "if (failed || !up) wait.setVisibility(View.VISIBLE);" in activity
       and "web = null; up = false;" in activity and re.search(r'\.monaco-workbench.*?if \(page != web \|\| up \|\| ServerService\.failed\) return;[^\n]*\s*if \(!"\\"up\\""\.equals\(state\)\) \{.*?up = true; patience = 15000; wait\.setVisibility\(View\.GONE\);', activity, re.S),
       "شاشةُ الانتظار تذهب حين يظهر المحرّر، لا حين تنتهي صفحتُه: قد تنتهي ولا يبدأ")
report(re.search(r"if \(!failed && web != null && !up\) look\(web\);", activity) and "|| up || ServerService.failed) return;" in activity,
       "خادمٌ وقف نهائيًّا يبقى سببُه وزرُّ «أعد المحاولة»، ولو ظهر المحرّرُ بعده")
report("if (!failed && web != null && !up) look(web);" in activity and "else if (SystemClock.uptimeMillis() - loading > patience) { patience *= 2; shown = null; }" in activity
       and "web.requestFocus(); loading = SystemClock.uptimeMillis();" in activity and "private long loading, patience = 15000;" in activity
       and "super.onStart(); loading = SystemClock.uptimeMillis(); watch();" in activity, "صفحةٌ لم يبدأ محرّرُها تُفتح من جديد، وتطول المهلةُ كلَّ مرّة")
report('if (!"\\"complete\\"".equals(state)) loading = SystemClock.uptimeMillis();' in activity, "وما دامت تُحمَّل فلا تُقاطَع: أوّلُ فتحٍ على هاتفٍ بطيءٍ يطول")
report('.appendQueryParameter("tkn", ServerService.token)' in activity and re.search(r"if \(!r\.isForMainFrame\(\) \|\| u\.startsWith\(base\(\)\)\) return false;", activity),
       "النافذةُ تفتح الخادمَ برمزه، وما عداه يُفتح في متصفّح الهاتف")
report(sorted(re.findall(r'lib \+ "/(lib\w+\.so)"\)?, new File\(root, "usr/bin/', service)) == sorted(B.PROGRAMS.values()), "ما يربطه التطبيقُ في usr/bin هو ما يحزمه الباني")
# [T394] الصفحةُ لا تعرف من هذا شيئًا إلّا إن أخبرها التطبيق. ويقيسه المُجرِّبُ حيًّا، وهذا يقوله قبل المحاكي.
shell = read("src/dev/mihrab/android/Shell.java")
report(all(n in activity for n in ("shell.setKeyboard(in.isVisible(WindowInsets.Type.ime()));", "shell.setKeyboard(in.getSystemWindowInsetBottom() > in.getStableInsetBottom());",
                                   "if (shell != null) shell.setFontScale(c.fontScale);")), "التطبيقُ يخبر الصفحةَ بلوحة المفاتيح وخطّ النظام")
report("onPageStarted(WebView v, String u, Bitmap icon) { page.pageEnded(); }" in activity and re.search(r"onPageFinished\([^)]*\) \{[^}]*page\.pageFinished\(\);", activity)
       and 'case "ready": ready = true; sendState(); break;' in shell, "التطبيقُ يحيّي كلَّ صفحةٍ حتّى تجيب، ثمّ يخبرها بالحال")
report("        if (ready || forPage != page) return;" in shell and "ui.postDelayed(() -> greet(forPage), RETRY_MS);" in shell,
       "والتحيّةُ تُعاد حتّى تجيب الصفحةُ ولو طال: محرّرٌ يظهر متأخّرًا لا يبقى بلا قناة")
report("void pageEnded() { page++; ready = false; port = null; setAny(false); }" in shell and "        shell.pageEnded(); root.removeView(web);" in activity,
       "صفحةٌ ذهبت تذهب معها قناتُها وتحيّتُها وحقُّها في زرّ الرجوع")
report("if (shell == null || !shell.back()) moveTaskToBack(true);" in activity and "if (any) d.registerOnBackInvokedCallback(" in shell and "else d.unregisterOnBackInvokedCallback(" in shell,
       "الرجوعُ يغلق ما في الصفحة قبل أن يخرج، في إصدارات أندرويد كلّها")
report("SDK_INT >= 36) getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, SystemOnBackInvokedCallbacks.moveTaskToBackCallback(this));" in activity,
       "الخروجُ بزرّ الرجوع يُبقي النافذةَ وصفحتَها: من عاد وجد ما ترك")
report('case "paste": send(new JSONObject().put("type", "clipboard").put("id", m.getInt("id")).put("text", clipboard())); break;' in shell
       and "getItemAt(0).getText();" in shell, "الحافظةُ تُقرأ حين تُسأل عنها الصفحةُ وحدَه، ونصًّا لا ملفًّا")
report("clip == null || clip.getItemCount() == 0 ? null : clip.getItemAt(0).getText();" in shell and 'return text == null ? "" : text.toString();' in shell,
       "الحافظةُ الفارغةُ نصٌّ فارغٌ لا انهيار، وما فيها يصل الصفحة")
smoke = pathlib.Path(ROOT, "tests", "android", "smoke.mjs").read_text(encoding="utf-8")
# لا يعمل المُجرِّبُ في الطلبات بل يدويًّا (android.yml)، فاسمٌ يتكرّر بعد ربطٍ يمرّ أخضر.
if shutil.which("node"):
    parsed = subprocess.run([shutil.which("node"), "--check", os.path.join(ROOT, "tests", "android", "smoke.mjs")], capture_output=True, text=True, encoding="utf-8")
    report(parsed.returncode == 0, "المُجرِّبُ يُقرأ: لا اسمَ مكرّرًا فيه ولا خطأَ صياغة [T365]", parsed.stderr[:300])
else:
    print("⏭️  لم تُقَس صياغةُ المُجرِّب: لا node")
report("await w.subscribe(dir, f, o); await w.unsubscribe(dir, f, o);" in smoke and re.search(r"ok\([^\n]*watched 400", smoke), "والمُجرِّبُ يشغّل مراقبَ الملفّات 400 مرّة: به يُعرف اختلاطُ مكتبتي C++")
port = re.search(r"int PORT = (\d+);", service)[1]
report(f'const APP = "{package}"' in smoke and f"PORT = {port};" in smoke, "المُجرِّبُ يقصد التطبيقَ نفسَه ومنفذَه", (package, port))
emulator = pathlib.Path(ROOT, "tests", "android", "emulator.sh").read_text(encoding="utf-8")
cut = emulator.find("airplane-mode enable")
report("ok(after.every(other)," in smoke and "const same = (v, i) => Math.abs(v - before[i]) < 0.5;" in smoke and "ok((await read(same)).every(same)," in smoke,
       "المُجرِّبُ يقيس تغيّرَ الخطّ وعودةَ الخطّ")
report("const closed = !shown();" in smoke and re.search(r"ok\(closed && await happens\([^\n]*ولمسةٌ على الطرفيّة", smoke), "لمسةُ الطرفيّة تُقاس ولوحةُ المفاتيح مغلقةٌ قبلها")
report("ok(written && await backCloses()," in smoke and re.search(r"return open && await happens\([^\n]*!await commands\(\)\) && front\(\);", smoke),
       "وزرَّ الرجوع في الصفحة التي تُفتح بعد سقوط الخادم: لا يعمل فيها إلّا بالقناة")
report("const answered = question && await happens(" in smoke and "async () => !await asks());" in smoke and "ok(answered && front()," in smoke, "وزرَّ الرجوع ونافذةُ السؤال مفتوحة: يلغيها ولا يخرج")
report("ok(stays && await happens(" in smoke and "const stays = typing && shown() && await field();" in smoke and "list.height * 0.8" in smoke, "وإعادةَ تسمية ملفٍّ في أسفل المستكشف: تبقى لوحةُ المفاتيح والمؤشّرُ فيه")
report("!await commands(), 5000);\n      await sleep(1500);" in smoke, "المُجرِّبُ ينتظر لوحةَ المفاتيح بعد فتح الملفّ، فلا يخرج بـ«رجوع» من التطبيق")
report("for (let was; was !== (was = shown());) await sleep(500);" in smoke, "ثمّ حتّى تستقرّ، فلا يتحرّك زرُّ التشغيل من تحت الإصبع")
report('android:windowSoftInputMode="stateUnchanged|adjustResize"' in manifest and "ok(same && !shown()," in smoke,
       "من أغلق لوحةَ المفاتيح وخرج يعود وهي مغلقة: بلا stateUnchanged يفتحها النظام")
report('[true, ".terminal-wrapper.active .xterm-rows"]' in smoke and 'touch(".terminal-wrapper.active .xterm-screen")' in smoke
       and all(".terminal-wrapper.active " in s for s in re.findall(r'touch\("([^"]*\.xterm[^"]*)"', smoke)),
       "المُجرِّبُ يقيس الطرفيّةَ الظاهرة: على جهازٍ بطيءٍ يفتح اثنتين")
report("const runs = button && await happens(\"التشغيل\", async () => await doing() === \"يعمل\" && alive());" in smoke and "ok(runs && !shown()," in smoke,
       "المُجرِّبُ يقيس أنّ الزرَّ يشغّل برنامجًا يعمل حقًّا، ولوحةُ المفاتيح مغلقة")
report("ok(out && await below() && !shown() && alive()," in smoke and "await below() && !await doing()) && front() && alive()," in smoke,
       "وأنّ الرجوعَ لا يوقفه، ومن خرج وعاد يجد شريطَه")
report('const over = open && await happens("الإيقاف", async () => await doing() === "أوقفته" && !alive());' in smoke and "ok(over," in smoke,
       "وأنّ «أوقف» لا يترك منه عمليّة")
report("const card = other && await happens(" in smoke and "ariaLabel === 'اذهب إلى الخطأ: missing is not defined، ${broken}، السطر 3'`));\n    ok(card," in smoke
       and 'if (card) await touch(".mihrab-run-output button.error");\n    const marked = card && await happens(' in smoke
       and "return !document.querySelector('.mihrab-run-output') && number?.innerText === '3' && !!line && getComputedStyle(line).backgroundColor !== 'rgba(0, 0, 0, 0)';" in smoke
       and "ok(marked && !shown()," in smoke, "المُجرِّبُ يقيس بطاقةَ الخطأ، ولمستَها إلى السطر نفسِه ملوَّنًا، ولوحةُ المفاتيح مغلقة")
report("return node && /enabled=\"true\"/.test(node) &&" in smoke and "const out = zips().filter(z => !had.includes(z));" in smoke
       and 'ok(told && packed.includes("missing(a);"),' in smoke, "المُجرِّبُ يقيس أنّ التصدير كتب في ملفّات الهاتف ZIP فيه المشروع")
report("await cdp.evaluate(FEEL);\n      adb([\"shell\", \"input\", \"swipe\"," in smoke and "if (hold < 500 && ms >= 500) {" in smoke and "if (again) await touch(selector, hold, root, up, false);" in smoke,
       "ولمسةٌ أطالها الجهازُ تُعاد مرّةً واحدةً ويُقال، وما لم يصل لا يُعاد")
report("if (s.phone && !kept) ok(!await chat()," in smoke, "المُجرِّبُ يقيس أنّ المحادثةَ مغلقةٌ أوّلَ فتحٍ على الهاتف")
report("""ok(await happens("حالةُ الامتداد", async () => (await cdp.evaluate(state)).includes('"mihrab.sessions"')),""" in smoke, "المُجرِّبُ يقيس أنّ إضافةَ محراب تعمل بمدخل الخادم [T651]")
report("now.length === 1 && now[0].id === left" in smoke and "const left = at;" in smoke, "العودةُ إلى التطبيق تُقاس بصفحةٍ واحدةٍ هي التي تُركت")
report("|| echo --again)" in emulator and 'ARGV.includes("--again")) ok(false' in smoke, "التجربةُ الثانيةُ في CI تفشل إن لم تجد ما ثبّتته الأولى")
report(0 < cut < emulator.find("Active default network: none") < emulator.find("/smoke.mjs\""), "التجربةُ في CI بلا شبكة: التطبيقُ يعمل من نفسه")
wf = {n: pathlib.Path(ROOT, ".github", "workflows", n).read_text(encoding="utf-8") for n in ("android.yml", "build-matrix.yml")}
report("name: server-web-linux-${{ matrix.arch }}" in wf["build-matrix.yml"] and "/server.tar.zst" in wf["build-matrix.yml"]
       and "          path: ${{ runner.temp }}/server.tar.zst\n" in wf["build-matrix.yml"]
       and "-n server-web-linux-x64 " in wf["android.yml"] and "server-files/server.tar.zst" in wf["android.yml"], "أثرُ الخادم في البناء هو ما ينزّله سيرُ أندرويد")
report(wf["build-matrix.yml"].count("        if: runner.os == 'Linux' && matrix.native\n        continue-on-error: true\n") == 2, "أثرُ أندرويد لا يُسقط بناءَ لينكس")
uses = {n: set(re.findall(r"uses: (\S+)", t)) for n, t in wf.items()}
report(uses["android.yml"] <= uses["build-matrix.yml"] and all(re.search(r"@[0-9a-f]{40}$", u) for u in uses["android.yml"]), "إجراءاتُ سير أندرويد بإيداعات سير البناء نفسِها",
       uses["android.yml"] - uses["build-matrix.yml"])

shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{ran - bad}/{ran} " + ("✅" if not bad else "❌"))
sys.exit(1 if bad else 0)
