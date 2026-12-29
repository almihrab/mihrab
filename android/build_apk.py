# -*- coding: utf-8 -*-
"""يبني تطبيقَ محراب على أندرويد (APK) من خادم الويب المبنيّ [PHN-01 · T393].

    python android/build_apk.py --server <vscode-reh-web-…> [--abi arm64-v8a] [--sdk <مسار>] [--out dist]
    python android/build_apk.py --unsigned …       # يبني ولا يوقّع
    python android/build_apk.py --sign <…-unsigned.apk> [--out dist]
    python android/build_apk.py --update-lock      # يكتب runtime.lock.json بأحدث حزم Termux

التطبيقُ نافذةُ WebView واحدةٌ أمام خادم محراب نفسِه، يعمل داخله على 127.0.0.1. فالواجهةُ والإضافاتُ هي المبنيّةُ في
المستودع بلا تعديل، وما يُستبدل ثلاثةٌ لا تعمل على أندرويد:

- **الثنائيّات** (‏Node وbash وripgrep ومكتباتُها): من حزم Termux المقفَلة ببصماتها في runtime.lock.json، ونسخةٌ منها في إصدارنا. لينكس المكتبيُّ
  يحتاج glibc وليست في أندرويد.
- **‏node-pty و‎@parcel/watcher‎**: تُصرَّف هنا بـNDK من مصدر npm نفسِه وبالإصدار الذي في الخادم.
- **‏‎@vscode/spdlog‎ و‎@vscode/native-watchdog‎**: ملفّا server/ مكانَهما (سجلٌّ يكتب ملفًّا، ومراقبٌ لا يفعل شيئًا).

ولا يُنفَّذ برنامجٌ من مجلّد بيانات التطبيق منذ أندرويد 10: فالبرامجُ الثلاثةُ تُحزَم باسم مكتبات (‏lib/<abi>/lib*.so).

يلزم: ‏SDK فيه build-tools وplatforms/android-<TARGET>، وNDK، وJDK 17 فأحدث. واسمُ الحزمة ينتهي بـ‎.preview‎: نسخةُ
تجربةٍ لا نسخةُ نشر. ولا مفتاحَ توقيعٍ في المستودع: ‏signing_key.
"""
import argparse
import base64
import email.utils
import glob
import hashlib
import http.client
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
import time
import urllib.parse
import urllib.request
import zipfile

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "build", "lib"))
import urls  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
LOCK = os.path.join(HERE, "runtime.lock.json")
TERMUX = "https://packages.termux.dev/apt/termux-main/"
# مفتاحُ مستودعها العلنيّ (من حزمة termux-keyring، لم يتبدّل منذ 2019)، وبصمتُه. وتبديلُهما قرارُ إنسانٍ بعد التحقّق من إعلان Termux.
TERMUX_KEYRING = os.path.join(HERE, "termux-autobuilds.gpg")
TERMUX_KEY = "CC72CF8BA7DBFA0182877D045A897D96E57CF20C"
TERMUX_REPO = "termux-main stable"   # ومستودعاتُ Termux الأخرى موقَّعةٌ بالمفتاح نفسِه
TERMUX_AGE = 14 * 86400   # يصدر الفهرسُ كلَّ يوم؛ وأقدمُ من هذا فهرسٌ قديمٌ يُعاد عرضُه ليُرجعنا إلى حزمٍ فيها ثغرات
# إصدارٌ عندنا فيه كلُّ حزمةٍ أُقفلت: ‏Termux يحذف القديم. يملؤه termux_mirror.py [T817].
MIRROR_TAG = "termux-packages"
TERMUX_PREFIX = "./data/data/com.termux/files/usr/"
ABIS = {"arm64-v8a": "aarch64", "x86_64": "x86_64"}
MIN_SDK, TARGET_SDK = 29, 36
UNSIGNED = re.compile(r"-unsigned(?=\.(?:apk|aab)$)")
# نسخةُ النشر (‏--release): اسمُ حزمتها لا يتغيّر بعد أوّل نشر، فهو في موضعٍ واحد. وتعيش بجانب النسخة التجريبيّة على الهاتف نفسِه.
PREVIEW = [('package="dev.mihrab.android.preview"', 'package="dev.mihrab.ide"'), ('android:label="محراب التجريبي"', 'android:label="محراب"'), (' android:debuggable="true"', "")]
# منفذُ خادم كلٍّ منهما: بمنفذٍ واحدٍ لا تُفتح إحداهما والأخرى تعمل. وتغييرُ منفذ نسخةٍ يُفقد أصحابَها ما حفظته صفحتُها: تخزينُها بعنوانها.
PORTS = {False: 48627, True: 48628}
# أداةُ غوغل التي تجعل الحزمةَ بصيغة المتجر (‏AAB). وبلا هذا الإعداد لا يستخرج الهاتفُ lib/ من حزمة المتجر، ومنها تُشغَّل Node وGit وbash.
BUNDLETOOL = ("https://github.com/google/bundletool/releases/download/1.18.3/bundletool-all-1.18.3.jar", "sha256:a099cfa1543f55593bc2ed16a70a7c67fe54b1747bb7301f37fdfd6d91028e29")
BUNDLE_CONFIG = {"optimizations": {"uncompressNativeLibraries": {"enabled": False}}}
# مفتاحُ البناء المحلّيّ: يُولَّد أوّلَ مرّة، ويبقى فيُثبَّت البناءُ التالي فوق السابق.
LOCAL_KEY = os.path.join(os.path.expanduser("~"), ".android", "mihrab-debug.jks")
# برامجُ الحزمة ⇐ اسمُها مكتبةً. ولا يستخرج أندرويدُ من lib/ إلّا ما كان lib*.so.
PROGRAMS = {"bin/node": "libnode.so", "bin/bash": "libbash.so", "bin/rg": "libripgrep.so", "bin/git": "libgit.so",
            "libexec/git-core/git-remote-http": "libgit-remote-http.so"}
PACKAGES = ["bash", "c-ares", "git", "libandroid-posix-semaphore", "libandroid-support", "libbz2", "libc++", "libcurl", "libexpat", "libffi",
            "libiconv", "libicu", "liblzma", "libnghttp2", "libnghttp3", "libngtcp2", "libsqlite", "libssh2", "ncurses", "nodejs-lts",
            "npm", "openssl", "openssl3", "pcre2", "python", "python-ensurepip-wheels", "readline", "ripgrep", "termux-licenses", "zlib", "zstd"]
SHARED = re.compile(r"lib/[^/]+\.so[^/]*$")
NOT_NEEDED = re.compile(r"icu(?:test|tu)")
# بايثون في مجلّد التطبيق لا مكتبةً (يشغّله native/exec.c): يعرف مكتبتَه وبيئاتِ ‏venv من موضعه. بلا اختباراته وواجهاته الرسوميّة.
PYTHON = re.compile(r"bin/python(?:3(?:\.\d+)?)?$|lib/python3\.\d+/(?!(?:config-|idlelib|pydoc_data|test|tkinter|turtledemo)|.*__pycache__|lib-dynload/_(?:curses_panel|dbm|gdbm)\.).+")
NPM = re.compile(r"bin/np[mx]$|lib/node_modules/npm/(?!(?:docs|man)/).+")
# من سكربتات Git ما تحتاجه الوحداتُ الفرعيّة.
GIT = re.compile(r"(?:share/git-core/templates/(?:description|info/.+)|libexec/git-core/git-(?:submodule|sh-setup|sh-i18n))$")
TERMINFO = re.compile(r"share/terminfo/(?:x/xterm|x/xterm-256color|d/dumb|l/linux|v/vt100)$")
# نصُّ رخصة الحزمة داخلها، أو رابطٌ إلى نصٍّ مشتركٍ في حزمة termux-licenses. ونصُّ libicu فيها «404: Not Found» (خطأٌ في
# Termux)، ورخصةُ ICU نفسُها ضمن نصّ Node.
LICENSE_TEXT = re.compile(r"share/doc/([^/]+)/(?:copyright|COPYING|LICEN[CS]E)[^/]*$")
SHARED_LICENSE = re.compile(r"share/LICENSES/([^/]+)$")
LICENSE_IN = {"libicu": "nodejs-lts"}
# ورخصةُ pip ورخصُ ما ضمنه داخل حزمته نفسِها، ولا نصَّ لها في حزمة Termux.
WHEEL = re.compile(r"/ensurepip/_bundled/pip-[^/]+\.whl$")
WHEEL_LICENSE = re.compile(r"^[^/]+\.dist-info/licenses/.*(?:COPYING|LICEN[CS]E)[^/]*$")
RECIPES = "https://github.com/termux/termux-packages/tree/master/packages/"
WATCHER = {"sources": ["src/binding.cc", "src/Watcher.cc", "src/Backend.cc", "src/DirTree.cc", "src/Glob.cc", "src/Debounce.cc",
                       "src/watchman/BSER.cc", "src/watchman/WatchmanBackend.cc", "src/shared/BruteForceBackend.cc",
                       "src/linux/InotifyBackend.cc", "src/unix/legacy.cc"],
           "defines": ["NAPI_DISABLE_CPP_EXCEPTIONS", "WATCHMAN", "INOTIFY", "BRUTE_FORCE"]}
PTY = {"sources": ["src/unix/pty.cc"], "defines": ["NAPI_CPP_EXCEPTIONS"]}
# في الخادم ⇐ ما يحلّ محلَّه.
REPLACED = {
    "node_modules/@vscode/spdlog/index.js": "server/spdlog.js",
    "node_modules/@vscode/native-watchdog/index.js": "server/native-watchdog.js",
}
BUILT = {
    "node_modules/node-pty/build/Release/pty.node": "pty.node",
    "node_modules/@parcel/watcher/build/Release/watcher.node": "watcher.node",
}


def die(msg):
    sys.exit("❌ " + msg)


def run(cmd, **kw):
    r = subprocess.run([str(c) for c in cmd], capture_output=True, text=True, encoding="utf-8", errors="replace", **kw)
    if r.returncode:
        die(f"{os.path.basename(str(cmd[0]))} خرج بـ{r.returncode}:\n{(r.stdout + r.stderr)[-3000:]}")
    return r.stdout


# ── التنزيل ببصمة ──

def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "android-build"}), timeout=120) as r:
        return r.read()


def digest_ok(data, want):
    """‏`sha256:<hex>`، أو ‎`sha512-<base64>`‎ كما يكتبها npm."""
    if want.startswith("sha256:"):
        return hashlib.sha256(data).hexdigest() == want[7:]
    if want.startswith("sha512-"):
        return base64.b64encode(hashlib.sha512(data).digest()).decode() == want[7:]
    return False


def mirror_url(e):
    """رابطُ الحزمة في إصدارنا. الاسمُ يبدأ ببصمتها، وما قد يبدّله GitHub من حروفه (كـ‎`+`‎) يصير شرطةً سفلى."""
    return f"{urls.get('downloads')}{MIRROR_TAG}/{e['digest'][7:19]}-{re.sub(r'[^A-Za-z0-9._-]', '_', os.path.basename(e['file']))}"


def fetch_deb(e, cache):
    """الحزمةُ من إصدارنا، فإن لم تُرفع بعدُ أو تعطّل GitHub فمن Termux. والبصمةُ هي المقفَلةُ في الحالتين."""
    try:
        return fetch(mirror_url(e), e["digest"], cache, skip=(404, *range(500, 600)))
    except (OSError, http.client.HTTPException):   # ليست فيه، أو انقطع الاتّصال
        return fetch(TERMUX + urllib.parse.quote(e["file"]), e["digest"], cache)


def fetch(url, want, cache, skip=()):
    """⇒ محتوى الملفّ مطابقًا لبصمته، من المخبأ أو من الشبكة. ولا يُكتَب في المخبأ ما لم يُطابَق. و`skip` أخطاءُ HTTP لا توقف البناء: FileNotFoundError."""
    path = os.path.join(cache, hashlib.sha256((url + want).encode()).hexdigest()[:24])
    if os.path.isfile(path):
        data = pathlib.Path(path).read_bytes()
        if digest_ok(data, want):
            return data
    try:
        data = get(url)
    except urllib.error.HTTPError as e:
        if e.code in skip:
            raise FileNotFoundError(url) from None
        hint = " — ليست في إصدارنا، وتحذف Termux الإصدارَ القديمَ حين يصدر أحدث: شغّل ‎`python android/build_apk.py --update-lock`‎ وجرّب التطبيق" if e.code == 404 and url.startswith(TERMUX) else ""
        die(f"{url}: ‏HTTP {e.code}{hint}")
    if not digest_ok(data, want):
        die(f"{url}: البصمةُ غيرُ المقفَلة")
    os.makedirs(cache, exist_ok=True)
    tmp = path + f".{os.getpid()}.part"
    pathlib.Path(tmp).write_bytes(data)
    os.replace(tmp, path)
    return data


def parse_index(text):
    """فهرسُ حزم Termux ⇒ {الاسم: {file, digest}}."""
    out = {}
    for block in text.split("\n\n"):
        f = dict(re.findall(r"(?m)^(Package|Filename|SHA256): (.+)$", block))
        if len(f) == 3:
            out[f["Package"]] = {"file": f["Filename"], "digest": "sha256:" + f["SHA256"]}
    return out


def signed_release(data, now=None):
    """‏InRelease ⇒ ما وقّعه مفتاحُ Termux منه: {مسارُ الملفّ: sha256}. ويقف إن وقّعه غيرُه، أو بُدّل فيه حرف، أو قَدُم."""
    if not shutil.which("gpgv"):
        die("يلزم gpgv للتحقّق من توقيع Termux (في لينكس حزمةُ gpgv، وعلى ويندوز مع Git: شغّله من Git Bash)")
    with tempfile.TemporaryDirectory() as tmp:
        pathlib.Path(tmp, "InRelease").write_bytes(data)
        shutil.copy(TERMUX_KEYRING, os.path.join(tmp, "key.gpg"))   # ‏gpgv على ويندوز يقرأ ‎`D:/…`‎ رابطًا
        r = subprocess.run(["gpgv", "--status-fd", "1", "--keyring", "./key.gpg", "--output", "signed", "InRelease"],
                           cwd=tmp, capture_output=True, text=True, encoding="utf-8", errors="replace")
        signers = [line.split()[-1] for line in r.stdout.splitlines() if line.startswith("[GNUPG:] VALIDSIG ")]
        if r.returncode or signers != [TERMUX_KEY]:
            die(f"InRelease: توقيعُه ليس توقيعَ Termux المثبَّت، فلا يُحدَّث القفل. أعد المحاولة، فإن تكرّر فلا تبدّل المفتاحَ حتّى تجد إعلانَ Termux بتبديله (‏android/README.md)\n{r.stderr.strip()}")
        text = pathlib.Path(tmp, "signed").read_text(encoding="utf-8")   # ما داخل التوقيع وحدَه: ما قبله وما بعده لم يوقّعه أحد
    head = dict(re.findall(r"(?m)^(Origin|Date): (.+)$", text))
    if head.get("Origin") != TERMUX_REPO or "Date" not in head:
        die(f"InRelease: موقَّعٌ وليس فهرسَ «{TERMUX_REPO}»، فلا يُحدَّث القفل. راجع عنوانَه TERMUX في build_apk.py")
    dated = email.utils.parsedate_to_datetime(head["Date"])
    age = (now or time.time()) - dated.timestamp()
    if age < -86400:
        die(f"InRelease: فهرسٌ تاريخُه في المستقبل ({dated:%Y-%m-%d})، فلا يُحدَّث القفل. راجع ساعةَ الجهاز")
    if age > TERMUX_AGE:
        die(f"InRelease: فهرسٌ موقَّعٌ قديم، تاريخُه {dated:%Y-%m-%d} وعمرُه فوق {TERMUX_AGE // 86400} يومًا، فلا يُحدَّث القفل. راجع ساعةَ الجهاز، أو أعد المحاولةَ لاحقًا. والبناءُ بالقفل القائم لا يتأثّر")
    return {path: "sha256:" + d for d, path in re.findall(r"(?m)^ ([0-9a-f]{64}) +\d+ (\S+)$", text)}


def update_lock():
    lock = load_lock()
    dist = f"{TERMUX}dists/stable/"
    signed = signed_release(get(dist + "InRelease"))
    for arch in ABIS.values():
        path = f"main/binary-{arch}/Packages"
        data = get(dist + path)
        if not digest_ok(data, signed.get(path, "")):
            die(f"{path}: بصمتُه غيرُ التي في InRelease الموقَّع، فلا يُحدَّث القفل. وقد يصدر فهرسٌ أثناء التنزيل: أعد المحاولة")
        index = parse_index(data.decode("utf-8"))
        lock["termux"][arch] = {p: index[p] for p in PACKAGES}
    with open(LOCK, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(lock, ensure_ascii=False, indent=2) + "\n")
    print("✅ كُتب runtime.lock.json — ابنِ التطبيقَ وجرّبه قبل إيداعه")


def load_lock():
    with open(LOCK, encoding="utf-8") as f:
        return json.load(f)


# ── حزم Termux ──

def deb_members(data):
    """⇒ أرشيفُ الملفّات داخل حزمة ‎.deb‎ (وعاؤها ar)."""
    if data[:8] != b"!<arch>\n":
        die("ليست حزمةَ deb")
    i = 8
    while i < len(data):
        name, size = data[i:i + 16].decode().strip().rstrip("/"), int(data[i + 48:i + 58])
        if name.startswith("data.tar"):
            return tarfile.open(fileobj=io.BytesIO(data[i + 60:i + 60 + size]))
        i += 60 + size + (size & 1)
    die("حزمةُ deb بلا data.tar")


def is_runtime(rel):
    return bool(SHARED.match(rel) and not NOT_NEEDED.search(rel) or TERMINFO.match(rel) or PYTHON.match(rel) or NPM.match(rel) or GIT.match(rel))


class Payload:
    """الأرشيفُ الذي يفكّه التطبيقُ عند أوّل تشغيل: ‏usr/ وmihrab/."""

    def __init__(self, path):
        self.tar, self.folders = tarfile.open(path, "w", format=tarfile.GNU_FORMAT), set()

    def _folders(self, name):
        """مجلّداتُ الملفّ قبله: ‏tar في أندرويد لا يُنشئ بعضَ المجلّدات المتداخلة إن لم تُذكر (‏gyp/pylib/gyp في npm)."""
        parts = name.split("/")
        for path in ("/".join(parts[:i]) for i in range(1, len(parts))):
            if path not in self.folders:
                self.folders.add(path)
                m = tarfile.TarInfo(path)
                m.type, m.mode = tarfile.DIRTYPE, 0o755
                self.tar.addfile(m)

    def add(self, name, data, mode=0o644):
        self._folders(name)
        m = tarfile.TarInfo(name)
        m.size, m.mode = len(data), mode
        self.tar.addfile(m, io.BytesIO(data))

    def link(self, name, target):
        self._folders(name)
        m = tarfile.TarInfo(name)
        m.type, m.linkname = tarfile.SYMTYPE, target
        self.tar.addfile(m)

    def close(self):
        self.tar.close()


def add_runtime(payload, licenses, lock, arch, cache, work):
    """المكتباتُ إلى الحمولة، والبرامجُ إلى jni/، وترويساتُ Node إلى مجلّد العمل ⇒ {البرنامج: مسارُه}."""
    headers, programs = os.path.join(work, "node-include"), {}
    jni = os.path.join(work, "jni")
    os.makedirs(jni, exist_ok=True)
    for name, e in sorted(lock["termux"][arch].items()):
        with deb_members(fetch_deb(e, cache)) as t:
            for m in t:
                if not m.name.startswith(TERMUX_PREFIX):
                    continue
                rel = m.name[len(TERMUX_PREFIX):]
                licenses.see(rel, m, t)
                if rel in PROGRAMS and m.isreg():
                    programs[rel] = os.path.join(jni, PROGRAMS[rel])
                    pathlib.Path(programs[rel]).write_bytes(t.extractfile(m).read())
                elif rel.startswith("include/node/") and m.isreg():
                    dest = os.path.join(headers, rel[len("include/node/"):])
                    os.makedirs(os.path.dirname(dest), exist_ok=True)
                    pathlib.Path(dest).write_bytes(t.extractfile(m).read())
                elif is_runtime(rel):
                    if m.issym():
                        payload.link("usr/" + rel, m.linkname)
                    elif m.isreg():
                        payload.add("usr/" + rel, t.extractfile(m).read(), 0o755 if m.mode & 0o100 else 0o644)
    missing = set(PROGRAMS) - set(programs)
    if missing or not os.path.isfile(os.path.join(headers, "node_api.h")):
        die(f"حزمُ Termux ينقصها: {', '.join(sorted(missing)) or 'ترويساتُ Node'}")
    return headers


# ── الرخص ──

class Licenses:
    """نصوصُ رخص ما يُحزَم، ملفٌّ لكلٍّ في ‎usr/share/licenses‎، وفيه من أين هو ومصدرُ شيفرته: يشترطهما GPL (‏bash وreadline)."""

    def __init__(self):
        self.shared, self.texts = {}, {}

    def see(self, rel, member, archive):
        """ملفٌّ من حزمة Termux: إن كان نصَّ رخصةٍ حُفظ، أو رابطًا إليه حُفظ اسمُه."""
        m = SHARED_LICENSE.match(rel)
        if m and member.isreg():
            self.shared[m[1]] = archive.extractfile(member).read()
        m = LICENSE_TEXT.match(rel)
        if m and (member.isreg() or member.issym()):
            text = os.path.basename(member.linkname) if member.issym() else archive.extractfile(member).read()
            if text != b"404: Not Found" and text not in self.texts.setdefault(m[1], []):
                self.texts[m[1]].append(text)
        if WHEEL.search(rel):
            with zipfile.ZipFile(io.BytesIO(archive.extractfile(member).read())) as wheel:
                self.texts["python-ensurepip-wheels"] = [wheel.read(n) for n in wheel.namelist() if WHEEL_LICENSE.match(n)]

    def write(self, payload, sources):
        """‏`sources`: اسمُ المحزوم ⇐ أسطرُ مصدره. وما لا نصَّ له يوقف البناء."""
        for name, source in sorted(sources.items()):
            texts = [self.shared.get(t) if isinstance(t, str) else t for t in self.texts.get(LICENSE_IN.get(name, name), [])]
            if not texts or None in texts:
                die(f"لا نصَّ رخصةٍ لـ{name}")
            payload.add(f"usr/share/licenses/{name.replace('/', '+')}.txt", b"\n\n".join(["\n".join(source).encode(), *texts]))


# ── الوحداتُ المصرَّفة ──

def npm_source(lock, name, cache, work):
    e = lock["npm"][name]
    dest = os.path.join(work, "npm", name.replace("/", "+"))
    if not os.path.isdir(dest):
        with tarfile.open(fileobj=io.BytesIO(fetch(e["url"], e["integrity"], cache))) as t:
            t.extractall(dest, filter="data")
    return os.path.join(dest, "package")


def module_version(server, name):
    with open(os.path.join(server, "node_modules", *name.split("/"), "package.json"), encoding="utf-8") as f:
        return json.load(f)["version"]


def compile_modules(lock, server, arch, ndk, headers, cache, work):
    """‏node-pty و‎@parcel/watcher‎ بـNDK ⇒ {اسمُ الملفّ: مسارُه}. وإصدارُ المصدر إصدارُ ما في الخادم."""
    host = {"win32": "windows-x86_64", "darwin": "darwin-x86_64"}.get(sys.platform, "linux-x86_64")
    clang = os.path.join(ndk, "toolchains", "llvm", "prebuilt", host, "bin", "clang++" + (".exe" if os.name == "nt" else ""))
    if not os.path.isfile(clang):
        die(f"لا مصرِّفَ في NDK: {clang}")
    addon_api = npm_source(lock, "node-addon-api", cache, work)
    out = {}
    for name, spec, file in (("node-pty", PTY, "pty.node"), ("@parcel/watcher", WATCHER, "watcher.node")):
        if module_version(server, name) != lock["npm"][name]["version"]:
            die(f"{name} في الخادم {module_version(server, name)} وفي runtime.lock.json {lock['npm'][name]['version']} — حدِّث القفل")
        src = npm_source(lock, name, cache, work)
        out[file] = os.path.join(work, file)
        # ‏-Bsymbolic: في الوحدة نسختُها من مكتبة C++، وفي Node نسخةٌ أخرى فيها أسماءٌ مثلُها (عُقَدُ std::regex). وبغيره تأخذ
        # الوحدةُ من نسخة Node بعضَها، فتتلف الذاكرةُ وينهار مراقبُ الملفّات (SIGABRT).
        # ‏16 ك.ب: هواتفُ أندرويد 15 فأحدث قد تكون صفحاتُ ذاكرتها كذلك، ولا تُحمَّل فيها مكتبةٌ محاذاتُها 4.
        run([clang, f"--target={arch}-linux-android{MIN_SDK}", "-shared", "-fPIC", "-O2", "-std=c++20", "-fexceptions", "-static-libstdc++",
             "-Wl,-Bsymbolic", "-Wl,-z,max-page-size=16384", "-Wl,--strip-all", "-I", headers, "-I", addon_api, "-I", os.path.join(src, "src"),
             *(f"-D{d}" for d in spec["defines"]), *(os.path.join(src, s) for s in spec["sources"]), "-llog", "-o", out[file]])
    # يُشغّل ما في مجلّد التطبيق من سكربتاتٍ وبرامج: native/exec.c. وهو في كلّ برنامج، فلا يطلب مكتبةً ليست في النظام: clang++ يربط
    # libc++_shared.so ولو كانت الشيفرةُ C، فيسقط برنامجٌ شُغّل ببيئةٍ بلا LD_LIBRARY_PATH.
    run([clang, "-x", "c", "-nostdlib++", f"--target={arch}-linux-android{MIN_SDK}", "-shared", "-fPIC", "-O2", "-Wall", "-Werror", "-fvisibility=hidden",
         "-Wl,-z,max-page-size=16384", "-Wl,--strip-all", os.path.join(HERE, "native", "exec.c"), "-ldl", "-o", os.path.join(work, "jni", "libmihrab-exec.so")])
    return out


def license_sources(lock, arch):
    """⇒ {المحزوم: [اسمُه، ما نُزّل، مصدرُ شيفرته]}. وحزمةُ الرخص نفسُها ليست ممّا يُحزَم."""
    out = {n: [n, f"Binary: {mirror_url(e)}", f"Source and build recipe: {RECIPES}{n}"] for n, e in lock["termux"][arch].items() if n != "termux-licenses"}
    return {**out, **{n: [n, f"Source: {e['url']}"] for n, e in lock["npm"].items()}}


# ── الخادم ──

def native_binary(rel):
    """ثنائيٌّ من نظام الخادم المبنيّ: لا يعمل على أندرويد فلا يُحمَل. وثنائيّاتُ ويندوز لمن يبني من خادمه المحلّيّ."""
    return rel == "node" or rel.endswith((".node", ".exe", ".dll", ".pdb")) or re.search(r"(?:^|/)(?:rg|tgrep)$", rel) is not None


def server_files(server):
    root = os.path.realpath(server)
    for d, dirs, files in os.walk(server):
        dirs.sort()
        for f in sorted(files):
            if not os.path.realpath(os.path.join(d, f)).startswith(root + os.sep):
                die(f"وصلةٌ في الخادم إلى ما هو خارجه، فيُحزَم ملفٌّ من هذا الجهاز: {os.path.join(d, f)}")
            yield os.path.relpath(os.path.join(d, f), server).replace(os.sep, "/")


def add_server(payload, server, built):
    dropped, replaced = [], set()
    for rel in server_files(server):
        if rel in REPLACED:
            payload.add("mihrab/" + rel, pathlib.Path(HERE, REPLACED[rel]).read_bytes())
            replaced.add(rel)
        elif native_binary(rel):
            dropped.append(rel)
        elif not rel.endswith(".map"):
            # وإذنُ التشغيل كما في بناء المنبع: Git يطلب الدخولَ إلى GitHub بسكربت (askpass.sh).
            payload.add("mihrab/" + rel, pathlib.Path(server, rel).read_bytes(), 0o755 if rel.endswith(".sh") else 0o644)
    if set(REPLACED) - replaced:
        die(f"تغيّر الخادم، ولا موضعَ لما يُستبدل: {', '.join(sorted(set(REPLACED) - replaced))}")
    for rel, file in BUILT.items():
        payload.add("mihrab/" + rel, pathlib.Path(built[file]).read_bytes())
    payload.add("mihrab/android-pre.js", pathlib.Path(HERE, "server", "android-pre.js").read_bytes())
    payload.add("usr/etc/gitconfig", pathlib.Path(HERE, "server", "gitconfig").read_bytes())
    return dropped


# ── الحزمة ──

def version_code(version):
    """رقمُ الإصدار ⇒ عددٌ يزيد معه: 1.143.18627 ⇒ 114318627."""
    m = re.fullmatch(r"(\d+)\.(\d{1,3})\.(\d{1,5})", version)
    if not m:
        die(f"رقمُ إصدارٍ لا يُقرأ: {version}")
    return int(m[1]) * 100_000_000 + int(m[2]) * 100_000 + int(m[3])


def newest(pattern, what):
    """أحدثُ ما يطابق النمط برقمه لا بترتيب حروفه (‏9.0 قبل 10.0)."""
    found = sorted(glob.glob(pattern), key=lambda p: [int(x) for x in re.findall(r"\d+", os.path.basename(p))])
    return found[-1] if found else die(f"لا {what} في {pattern}")


def signing_key(keytool, release=False):
    """⇒ ملفُّ مفتاح التوقيع والبيئةُ التي فيها كلمتُه. من يملك المفتاحَ يوقّع به تطبيقًا يقبله الهاتفُ تحديثًا لتطبيقنا ويبلغ به
    المشاريع: فلا يُودَع. يأتي من MIHRAB_ANDROID_KEY وMIHRAB_ANDROID_KEY_PASS (‏android.yml)، وإلّا فمفتاحٌ محلّيٌّ لهذا الجهاز."""
    key, password = os.environ.get("MIHRAB_ANDROID_KEY"), os.environ.get("MIHRAB_ANDROID_KEY_PASS")
    if key or password:
        if not (key and password and os.path.isfile(key)):
            die("مفتاحُ التوقيع ناقص: يلزم MIHRAB_ANDROID_KEY (ملفٌّ موجود) وMIHRAB_ANDROID_KEY_PASS معًا، أو اترك الاثنين")
        return key, dict(os.environ)
    if release:
        die("نسخةُ النشر لا تُوقَّع بمفتاح هذا الجهاز: لا يقبل الهاتفُ بعدها تحديثًا بمفتاحنا. اضبط MIHRAB_ANDROID_KEY وMIHRAB_ANDROID_KEY_PASS، أو ابنِ بـ‎--unsigned‎")
    env = {**os.environ, "MIHRAB_ANDROID_KEY_PASS": "android"}
    if not os.path.isfile(LOCAL_KEY):
        os.makedirs(os.path.dirname(LOCAL_KEY), exist_ok=True)
        run([keytool, "-genkeypair", "-keystore", LOCAL_KEY, "-storepass:env", "MIHRAB_ANDROID_KEY_PASS", "-alias", "mihrab", "-dname", "CN=Mihrab local build",
             "-keyalg", "RSA", "-keysize", "4096", "-validity", "10000"], env=env)
    return LOCAL_KEY, env


def java_tools():
    """⇒ برامجُ JDK: من JAVA_HOME، وإلّا فممّا في PATH."""
    home, exe = os.environ.get("JAVA_HOME"), ".exe" if os.name == "nt" else ""
    return [os.path.join(home, "bin", x + exe) if home else x for x in ("java", "javac", "keytool")]


def release_manifest(text):
    """بيانُ النسخة التجريبيّة ⇒ بيانُ نسخة النشر: باسمها، وغيرُ مفتوحةٍ للتنقيح."""
    for old, new in PREVIEW:
        if text.count(old) != 1:
            die(f"تغيّر AndroidManifest.xml، فلا تُعرف منه نسخةُ النشر: {old} — حدِّث PREVIEW في build_apk.py")
        text = text.replace(old, new)
    return text


def sign(sdk, unsigned, out):
    """يوقّع حزمةً بُنيت من قبل. وفي CI خطوةٌ وحدَها: فلا ترى أدواتُ البناء ولا ما نُزّل المفتاحَ وكلمتَه."""
    java, _, keytool = java_tools()
    key, env = signing_key(keytool, "-release-" in os.path.basename(unsigned))
    os.makedirs(out, exist_ok=True)
    apk = os.path.join(out, UNSIGNED.sub("", os.path.basename(unsigned)))
    if apk.endswith(".aab"):
        run([os.path.join(os.path.dirname(keytool), "jarsigner" + os.path.splitext(keytool)[1]), "-keystore", key, "-storepass:env", "MIHRAB_ANDROID_KEY_PASS", "-signedjar", apk, unsigned, "mihrab"], env=env)
        return apk
    run([java, "-jar", os.path.join(newest(os.path.join(sdk, "build-tools", "*"), "build-tools"), "lib", "apksigner.jar"), "sign",
         "--ks", key, "--ks-pass", "env:MIHRAB_ANDROID_KEY_PASS", "--v4-signing-enabled", "false", "--out", apk, unsigned], env=env)
    return apk


def bundle(work, java, abi, aab, cache):
    """حزمةُ المتجر من الأجزاء نفسِها: يصنع منها المتجرُ ملفَّ APK لكلّ هاتف."""
    p = lambda *x: os.path.join(work, *x)  # noqa: E731
    with zipfile.ZipFile(p("proto.apk")) as linked, zipfile.ZipFile(p("base.zip"), "w", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        for name in linked.namelist():
            z.writestr("manifest/" + name if name == "AndroidManifest.xml" else name, linked.read(name))
        z.write(p("dex", "classes.dex"), "dex/classes.dex")
        z.write(p("payload.tar"), "assets/payload.tar")
        for f in sorted(os.listdir(p("jni"))):
            z.write(p("jni", f), f"lib/{abi}/{f}")
    pathlib.Path(p("bundletool.jar")).write_bytes(fetch(*BUNDLETOOL, cache))
    pathlib.Path(p("bundle.json")).write_text(json.dumps(BUNDLE_CONFIG), encoding="utf-8")
    run([java, "-jar", p("bundletool.jar"), "build-bundle", "--overwrite", f"--modules={p('base.zip')}", f"--config={p('bundle.json')}", f"--output={aab}"])


def package(work, sdk, abi, version, cache, release=False):
    """⇒ ما بُني بلا توقيع: ملفُّ APK، ومعه في نسخة النشر حزمةُ المتجر."""
    tools, platform = newest(os.path.join(sdk, "build-tools", "*"), "build-tools"), os.path.join(sdk, "platforms", f"android-{TARGET_SDK}", "android.jar")
    if not os.path.isfile(platform):
        die(f"لا منصّةَ android-{TARGET_SDK} في {sdk}")
    exe = ".exe" if os.name == "nt" else ""
    java, javac, _ = java_tools()
    p = lambda *x: os.path.join(work, *x)  # noqa: E731
    for d in ("classes", "dex", "gen"):
        shutil.rmtree(p(d), ignore_errors=True)
        os.makedirs(p(d))
    run([os.path.join(tools, "aapt2" + exe), "compile", "--dir", os.path.join(HERE, "res"), "-o", p("res.zip")])
    manifest, stem = os.path.join(HERE, "AndroidManifest.xml"), f"Mihrab-{version}-android-{'release-' if release else ''}{abi}-unsigned"
    if release:
        text = release_manifest(pathlib.Path(manifest).read_text(encoding="utf-8"))
        manifest = p("AndroidManifest.xml")
        pathlib.Path(manifest).write_text(text, encoding="utf-8")
    link = [os.path.join(tools, "aapt2" + exe), "link", "-I", platform, "--manifest", manifest,
         "--min-sdk-version", MIN_SDK, "--target-sdk-version", TARGET_SDK, "--version-code", version_code(version), "--version-name", version,
         "--custom-package", "dev.mihrab.android"]
    run([*link, "--java", p("gen"), "-o", p("app.apk"), p("res.zip")])
    pathlib.Path(p("gen", "Flavor.java")).write_text(f"package dev.mihrab.android;\nfinal class Flavor {{ static final int PORT = {PORTS[release]}; }}\n", encoding="utf-8")
    run([javac, "-encoding", "UTF-8", "--release", "11", "-nowarn", "-cp", platform, "-d", p("classes"),
         *glob.glob(os.path.join(HERE, "src", "**", "*.java"), recursive=True), *glob.glob(p("gen", "**", "*.java"), recursive=True)])
    run([java, "-cp", os.path.join(tools, "lib", "d8.jar"), "com.android.tools.r8.D8", "--min-api", MIN_SDK, "--lib", platform, "--output", p("dex"),
         *glob.glob(p("classes", "**", "*.class"), recursive=True)])
    with zipfile.ZipFile(p("app.apk"), "a", zipfile.ZIP_DEFLATED, compresslevel=6) as z:
        z.write(p("dex", "classes.dex"), "classes.dex")
        z.write(p("payload.tar"), "assets/payload.tar")
        for f in sorted(os.listdir(p("jni"))):
            z.write(p("jni", f), f"lib/{abi}/{f}")
    run([os.path.join(tools, "zipalign" + exe), "-f", "-P", "16", "4", p("app.apk"), p(stem + ".apk")])
    if not release:
        return [p(stem + ".apk")]
    run([*link, "--proto-format", "-o", p("proto.apk"), p("res.zip")])
    bundle(work, java, abi, p(stem + ".aab"), cache)
    return [p(stem + ".apk"), p(stem + ".aab")]


def main(argv):
    a = argparse.ArgumentParser(description="يبني تطبيقَ محراب على أندرويد")
    a.add_argument("--server", help="مجلّدُ خادم الويب المبنيّ (‏.upstream/vscode-reh-web-…)")
    a.add_argument("--abi", choices=sorted(ABIS), default="arm64-v8a")
    a.add_argument("--sdk", default=os.environ.get("ANDROID_HOME") or os.environ.get("ANDROID_SDK_ROOT"))
    a.add_argument("--ndk", default=os.environ.get("ANDROID_NDK_HOME"))
    a.add_argument("--work", default=os.path.join(HERE, ".build"))
    a.add_argument("--out", default="dist")
    a.add_argument("--release", action="store_true", help="نسخةُ النشر: باسم محراب، ومعها حزمةُ المتجر (‏.aab)")
    a.add_argument("--unsigned", action="store_true", help="يبني ولا يوقّع")
    a.add_argument("--sign", metavar="FILE", help="يوقّع حزمةً بُنيت بـ‎--unsigned‎ (‏.apk أو ‎.aab‎)")
    a.add_argument("--update-lock", action="store_true")
    o = a.parse_args(argv)
    if o.update_lock:
        return update_lock()
    if not o.sdk or not os.path.isdir(o.sdk):
        die("لا SDK لأندرويد — مرِّر ‎--sdk‎ أو اضبط ANDROID_HOME")
    if o.sign:
        if not UNSIGNED.search(o.sign) or not os.path.isfile(o.sign):
            die(f"مرِّر ‎--sign‎ إلى حزمةٍ بُنيت بـ‎--unsigned‎ (‏…-unsigned.apk أو ‎.aab‎)")
        return print(f"✅ {sign(o.sdk, o.sign, o.out)}")
    if not o.server or not os.path.isfile(os.path.join(o.server, "out", "server-main.js")):
        die("مرِّر ‎--server‎ إلى خادم ويبٍ مبنيّ (فيه out/server-main.js)")
    if o.release and not o.unsigned:
        signing_key(java_tools()[2], True)  # يقف الآن لا بعد البناء
    ndk = o.ndk or newest(os.path.join(o.sdk, "ndk", "*"), "NDK")
    with open(os.path.join(o.server, "product.json"), encoding="utf-8") as f:
        version = json.load(f)["version"]
    lock, arch, cache = load_lock(), ABIS[o.abi], os.path.join(o.work, "cache")
    work = os.path.join(o.work, o.abi)
    shutil.rmtree(work, ignore_errors=True)
    os.makedirs(work)
    payload = Payload(os.path.join(work, "payload.tar"))
    licenses = Licenses()
    headers = add_runtime(payload, licenses, lock, arch, cache, work)
    built = compile_modules(lock, o.server, arch, ndk, headers, cache, work)
    for name in lock["npm"]:
        licenses.texts[name] = [p.read_bytes() for p in sorted(pathlib.Path(npm_source(lock, name, cache, work)).glob("LICENSE*"))]
    licenses.write(payload, license_sources(lock, arch))
    dropped = add_server(payload, o.server, built)
    payload.close()
    for made in package(work, o.sdk, o.abi, version, cache, o.release):
        if o.unsigned:
            os.makedirs(o.out, exist_ok=True)
            made = shutil.copy(made, o.out)
        else:
            made = sign(o.sdk, made, o.out)
        print(f"✅ {made} · {os.path.getsize(made) >> 20} م.ب · الثنائيّاتُ المتروكة: {len(dropped)}")


if __name__ == "__main__":
    main(sys.argv[1:])
