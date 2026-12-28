# -*- coding: utf-8 -*-
"""[URL-01] محمِّلُ عناوين المشروع `build/lib/urls.py` على ما يجب أن يقبله ويرفضه.

كلُّ عنوانٍ في المشروع يمرّ منه بعد الطلبات 1ب و1ج، فخطؤه يصير خطأً في كلّ رابطٍ مشحون:
اشتقاقٌ يحلّ خطأً، أو مرشّحٌ يقصّ أكثرَ ممّا ينبغي، أو رمزٌ مجهولٌ يمرّ نصًّا حرفيًّا إلى
المحرّر. فيُقاس هنا على ملفّاتٍ مصنوعة، ثمّ على `urls.json` الحقيقيّ.

    python tests/static/test_urls.py
"""
import importlib.util
import json
import os
import pathlib
import re
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
LOADER = os.path.join(ROOT, "build", "lib", "urls.py")
spec = importlib.util.spec_from_file_location("_urls", LOADER)
u = importlib.util.module_from_spec(spec)
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # لا `__pycache__` في build/lib
try:
    spec.loader.exec_module(u)
finally:
    sys.dont_write_bytecode = _dwb

BASE = {
    "site": "https://site.example/",
    "app": "https://app.example",
    "release_notes": "@@app@@/notes",
    "download_page": "@@site@@download/",
    "downloads": "https://files.example/dl/",
    "releases_manifest": "@@downloads@@releases.json",
    "repo": "https://git.example/org/repo",
}

bad = ran = 0


def report(ok, label, detail=""):
    global bad, ran
    ran += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok else " — " + detail))
    bad += not ok


def load(data):
    """⇒ (القيم أو None، رسالةُ الخطأ أو None)."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "urls.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f)
        try:
            return u.load(p), None
        except (u.UrlsError, RecursionError) as e:   # انهيارٌ بلا كشف الدائرة يُقرأ سببًا لا يُخفيه
            return None, type(e).__name__ + ": " + str(e)


got, err = load(dict(BASE, _comment="تعليقٌ لا يُقرأ قيمة"))
report(err is None and got["release_notes"] == "https://app.example/notes"
       and got["download_page"] == "https://site.example/download/"
       and got["releases_manifest"] == "https://files.example/dl/releases.json"
       and "_comment" not in got,
       "الاشتقاقُ يُحَلّ، والتعليقُ ليس قيمة", f"{got!r} {err!r}")

for label, data, needle in (
    ("مفتاحٌ مجهولٌ في الاشتقاق يُفشِل", dict(BASE, download_page="@@nowhere@@download/"), "مفتاحٌ مجهول"),
    ("دائرةٌ في الاشتقاق تُفشِل", dict(BASE, site="@@download_page@@"), "دائرة"),
    ("عنوانٌ بلا https يُفشِل", dict(BASE, app="http://app.example"), "https"),
    ("‏`site` بلا شرطةٍ أخيرة يُفشِل", dict(BASE, site="https://site.example"), "ينتهي بـ`/`"),
    ("‏`app` بشرطةٍ أخيرة يُفشِل", dict(BASE, app="https://app.example/"), "بلا شرطةٍ أخيرة"),
    ("مرشّحٌ مجهولٌ في قيمة يُفشِل", dict(BASE, repo="@@app|host@@/r"), "ليس عنوانَ https محلولًا"),
    ("رمزٌ مشوَّهٌ داخل قيمة https يُفشِل", dict(BASE, repo="https://git.example/@@app|host@@"),
     "ليس عنوانَ https محلولًا"),
    ("مفتاحٌ بحروفٍ كبيرة يُفشِل", dict(BASE, Site="https://x.example/"), "مدخلٌ غيرُ صالح"),
    ("مفتاحٌ بلا قاعدةِ شرطة يُفشِل", dict(BASE, issues="https://x.example/y"), "بلا قاعدةِ شرطة"),
    ("مفتاحُ ملفٍّ بشرطةٍ أخيرة يُفشِل", dict(BASE, releases_manifest="https://files.example/dl/x/"),
     "بلا شرطةٍ أخيرة"),
    ("مرشّحٌ على قيمةٍ ليست https يُفشِل بـUrlsError لا بانهيار",
     dict(BASE, app="http://app.example", repo="@@app|origin@@/r"), "ليست https"),
    # ‏[WEB-13] نطاقُ الإطارات مستقلٌّ عن الورشة: لا فرعٌ من نطاقها ولا نطاقُها نفسُه ولا مسار.
    ("‏`webview` فرعٌ من نطاق `site` يُفشِل (لا عزل)", dict(BASE, webview="https://wv.site.example"), "يشارك `site`"),
    ("‏`webview` هو نطاقُ `app` نفسُه يُفشِل", dict(BASE, webview="https://app.example"), "يشارك `app`"),
    ("‏`webview` بمسارٍ يُفشِل (يُسبَق باسم الإطار)", dict(BASE, webview="https://cdn.example/pre"), "أصلٌ مجرّد"),
):
    try:
        got, err = load(data)
    except Exception as e:  # انهيارٌ غيرُ UrlsError: يُعَدّ فشلًا لا يُسقط الجدول
        got, err = None, type(e).__name__ + ": " + str(e)
    report(got is None and err is not None and needle in err, label, f"{got!r} {err!r}")

got, err = load(dict(BASE, webview="https://frames.example"))
report(err is None and got["webview"] == "https://frames.example",
       "‏`webview` في نطاقٍ مستقلٍّ يُقبَل [WEB-13]", f"{got!r} {err!r}")

urls, _e = load(BASE)
report(u.render("@@app|origin@@ @@app|bare@@ @@site|bare@@ @@download_page@@ "
                "@@release_notes|origin@@ @@download_page|origin@@", urls)
       == "https://app.example app.example site.example https://site.example/download/ "
          "https://app.example https://site.example",
       "المرشّحان: ‏origin يُبقي المخطّطَ والمضيف، وbare يحذف المخطّطَ والشرطةَ الأخيرة",
       repr(u.render("@@app|origin@@ @@app|bare@@ @@site|bare@@", urls)))

for label, text, needle in (
    ("رمزٌ بمفتاحٍ مجهول في نصٍّ يُفشِل لا يمرّ حرفيًّا", "انظر @@nowhere@@", "مفتاحٍ مجهول"),
    ("رمزٌ بمرشّحٍ مجهول في نصٍّ يُفشِل", "انظر @@site|host@@", "لا يُقرأ"),
    ("رمزٌ بحروفٍ كبيرة يُفشِل", "انظر @@SITE@@", "لا يُقرأ"),
):
    try:
        out, err = u.render(text, urls), None
    except u.UrlsError as e:
        out, err = None, str(e)
    report(out is None and err is not None and needle in err, label, f"{out!r} {err!r}")

src = "سطرٌ\r\n[دليل](@@site@@docs/)\r\nآخِر\n"
report(u.render(src, urls) == "سطرٌ\r\n[دليل](https://site.example/docs/)\r\nآخِر\n",
       "الاستبدالُ لا يمسّ ما خارجَ الرمز: نهاياتُ CRLF وLF كما هي", repr(u.render(src, urls)))

# الملفُّ الحقيقيّ: يُحمَّل، ومفاتيحُه التي سيقرؤها المشحونُ حاضرة.
real = u.load()
need = {"site", "app", "webview", "release_notes", "download_page", "downloads", "releases_manifest",
        "tunnel_server", "repo"}
report(need <= set(real), "‏urls.json الحقيقيّ يُحمَّل وفيه مفاتيحُ المشحون كلُّها",
       "ناقص: " + ", ".join(sorted(need - set(real))))

r = subprocess.run([sys.executable, LOADER, "get", "release_notes"], capture_output=True)
# ‏stdoutُ ويندوز (‏newline="\r\n") مُحاكًى على كلّ منصّة: فلا ينجو المُصابُ urls-get-crlf على لينكس.
r_win = subprocess.run([sys.executable, "-c",
                        "import io, runpy, sys; "
                        "sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', newline='\\r\\n'); "
                        "sys.argv = [sys.argv[1], 'get', 'release_notes']; "
                        "runpy.run_path(sys.argv[0], run_name='__main__')", LOADER], capture_output=True)
r2 = subprocess.run([sys.executable, LOADER, "get", "nowhere"], capture_output=True, text=True,
                    encoding="utf-8")
want = (real["release_notes"] + "\n").encode("utf-8")
report(r.returncode == 0 and r.stdout == want and r_win.returncode == 0 and r_win.stdout == want
       and r2.returncode == 1,
       "سطرُ الأوامر: ‏get يطبع القيمةَ المحلولة بـ\\n وحده (لا \\r على ويندوز)، ومفتاحٌ مجهولٌ يخرج بـ1",
       f"{r.returncode} {r.stdout!r} / win {r_win.returncode} {r_win.stdout!r} {r_win.stderr[-200:]!r} / {r2.returncode} {r2.stderr!r}")

# سطرُ الأوامر `render`: يعتمد عليه الطلبُ 1ب في bash.
with tempfile.TemporaryDirectory() as d:
    src_p, out_p = os.path.join(d, "in.txt"), os.path.join(d, "out.txt")
    with open(src_p, "wb") as f:
        f.write("أ\r\n@@repo@@\n".encode("utf-8"))
    r = subprocess.run([sys.executable, LOADER, "render", src_p, out_p], capture_output=True)
    with open(out_p, "rb") as f:
        out = f.read()
    report(r.returncode == 0 and out == ("أ\r\n" + real["repo"] + "\n").encode("utf-8"),
           "سطرُ الأوامر: ‏render يكتب الخرجَ بايتًا ببايت (CRLF كما هو)", repr((r.returncode, out)))
    with open(src_p, "wb") as f:
        f.write(b"@@nowhere@@")
    with open(out_p, "wb") as f:
        f.write(b"OLD")
    r = subprocess.run([sys.executable, LOADER, "render", src_p, out_p], capture_output=True)
    with open(out_p, "rb") as f:
        kept = f.read()
    report(r.returncode == 1 and kept == b"OLD" and not os.path.exists(out_p + ".tmp"),
           "سطرُ الأوامر: ‏render فاشلٌ يخرج بـ1 ولا يمسّ الهدف", repr((r.returncode, kept)))

# ‏[URL-02] قرّاءُ الملفّات المُصيَّرة: ‏`load_json` و`product()` و`write-ext`.
with tempfile.TemporaryDirectory() as d:
    up = os.path.join(d, "urls.json")
    with open(up, "w", encoding="utf-8") as f:
        json.dump(BASE, f)
    small = u.load(up)
    jp = os.path.join(d, "p.json")
    with open(jp, "w", encoding="utf-8") as f:
        f.write('{"a": "@@download_page@@", "b": ["@@app|origin@@"], "n": null}')
    got = u.load_json(jp, small)
    report(got == {"a": "https://site.example/download/", "b": ["https://app.example"], "n": None},
           "‏load_json يصيّر ثمّ يحلّل (نصوصٌ ومصفوفات، وnull كما هي)", repr(got))
    with open(jp, "w", encoding="utf-8") as f:
        f.write('{"a": "@@download_pag@@"}')
    try:
        u.load_json(jp, small)
        report(False, "‏load_json يرفض مفتاحًا مكتوبًا خطأً", "لم يرفض")
    except u.UrlsError as e:
        report("download_pag" in str(e), "‏load_json يرفض مفتاحًا مكتوبًا خطأً", str(e))
    out = json.loads(u.ext_data(small))
    report(out == small and u.ext_data(small) == u.ext_data(dict(reversed(list(small.items())))),
           "‏ext_data: القيمُ المحلولةُ كلُّها، وخرجُه لا يتبع ترتيبَ المفاتيح", repr(out)[:120])

# على الملفّات الحقيقيّة: هويّةُ المنتج مُصيَّرةٌ كاملةً، وسطرُ الأوامر `write-ext` و`product`.
prod = u.product()
left = [k for k, v in prod.items() if isinstance(v, str) and "@@" in v]
report(prod.get("nameLong") == "محراب" and not left and not any(k.startswith("_comment") for k in prod)
       and prod.get("downloadUrl") == real["download_page"],
       "‏product(): هويّةُ المنتج بلا رمزٍ باقٍ ولا تعليق، وdownloadUrl = download_page", repr(left))
with tempfile.TemporaryDirectory() as d:
    r = subprocess.run([sys.executable, LOADER, "write-ext", d], capture_output=True)
    with open(os.path.join(d, "data", "urls.json"), "rb") as f:
        wrote = f.read()
    r2 = subprocess.run([sys.executable, LOADER, "write-ext", os.path.join(d, "nowhere")],
                        capture_output=True)
    report(r.returncode == 0 and wrote == u.ext_data().encode("utf-8") and r2.returncode == 1,
           "سطرُ الأوامر: ‏write-ext يكتب data/urls.json بايتًا ببايت، ومجلّدٌ غائبٌ يخرج بـ1",
           repr((r.returncode, r2.returncode, r2.stderr[-120:])))
r = subprocess.run([sys.executable, LOADER, "product", "releaseNotesBaseUrl"], capture_output=True)
r2 = subprocess.run([sys.executable, LOADER, "product", "updateUrl"], capture_output=True)
report(r.returncode == 0 and r.stdout == (real["release_notes"] + "\n").encode("utf-8")
       and r2.returncode == 1 and "لا مفتاحَ نصّيًّا".encode("utf-8") in r2.stderr,
       "سطرُ الأوامر: ‏product يطبع المفتاحَ مُصيَّرًا، ومفتاحٌ ليس نصًّا يخرج بـ1",
       repr((r.returncode, r.stdout, r2.returncode)))

# ‏`url_get` لسكربتات bash [URL-04]: القيمةُ نفسُها، والإخفاقُ يصل `|| exit` لا قيمةً فارغة.
import shutil as _sh


def _bash():
    """bash الذي يشغّل السكربتات: على ويندوز bash ‏Git لا ‏WSL (‏System32 يسبقه في PATH من PowerShell)."""
    found = _sh.which("bash")
    if os.name != "nt" or (found and "system32" not in found.lower()):
        return found
    git = _sh.which("git")
    for rel in ((os.pardir, "bin", "bash.exe"), (os.pardir, os.pardir, "bin", "bash.exe")):
        c = os.path.normpath(os.path.join(os.path.dirname(git or ""), *rel))
        if git and os.path.isfile(c):
            return c
    return None


BASH = _bash()
SH = os.path.join(ROOT, "build", "lib", "urls.sh")
if BASH:
    ok = subprocess.run([BASH, "-c", 'set -euo pipefail; PY_BIN="$1"; . "$2"; x="$(url_get site)" || exit 7; printf %s "$x"',
                         "_", sys.executable, SH], capture_output=True)
    report(ok.returncode == 0 and ok.stdout == real["site"].encode("utf-8"),
           "bash: ‏url_get يطبع القيمةَ المحلولة", repr((ok.returncode, ok.stdout, ok.stderr[-200:])))
    f1 = subprocess.run([BASH, "-c", 'set -euo pipefail; PY_BIN=false; . "$1"; x="$(url_get site)" || exit 7; echo "$x"',
                         "_", SH], capture_output=True)
    f2 = subprocess.run([BASH, "-c", 'set -eo pipefail; unset PY_BIN; . "$1"; x="$(url_get site)" || exit 7; echo "$x"',
                         "_", SH], capture_output=True)
    report(f1.returncode == 7 and f2.returncode == 7 and "resolve_py_bin".encode() in f2.stderr,
           "bash: مفسّرٌ يُخفق أو غائبٌ يصل `|| exit` برسالته",
           repr((f1.returncode, f2.returncode, f2.stderr[-200:])))
else:
    report(False, "bash: ‏url_get", "لا bash في PATH")
    report(False, "bash: ‏url_get يُخفق", "لا bash في PATH")

# ‏[URL-04 · L3-03] كلُّ مرقِّعٍ في build/ يستورد urls يقرؤه من build/lib بجواره وحده: المنفِّذُ يشغّله من مكانه.
# يُجمَع من build/ لا يُكتَب هنا. من build/ في جذرٍ مؤقّت يستورد ولا يترك ‏`__pycache__` (ولو سُمح بالبايتكود)؛
# ونسخةٌ خارجَه تسقط برسالتها. ‏`run_name` غيرُ `__main__` فلا يُرقِّع شيئًا.
import re as _re
readers = sorted(f for f in os.listdir(os.path.join(ROOT, "build"))
                 if f.startswith("patch_") and f.endswith(".py")
                 and _re.search(r"^\s*(?:import|from)\s+urls\b",
                                open(os.path.join(ROOT, "build", f), encoding="utf-8").read(), _re.M))
# ‏وحالةُ «خارجَ build/» لمرقِّعات الخطّة وحدها: هي ما كان يُنسَخ إلى شجرة المنبع. مرقِّعاتُ ناتج البناء
# (‏patch_web_host.py) يشغّلها build.sh من build/ دائمًا.
sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
_dwb_m, sys.dont_write_bytecode = sys.dont_write_bytecode, True
import manifests  # noqa: E402
sys.dont_write_bytecode = _dwb_m
_man = manifests.patches(ROOT)
planned = {os.path.basename(path) for kind, path, _arg in _man.APPLY_STEPS if kind == "patcher"}
in_repo_bad, stray_bad = [], []
with tempfile.TemporaryDirectory() as tmp:
    r_build = os.path.join(tmp, "r", "build")
    lib = os.path.join(r_build, "lib")
    os.makedirs(lib)
    # ‏build/lib كلُّها لا urls.py وحده: مرقِّعٌ يستورد معه وحدةً أخرى منها (‏licensing في patch_win_metadata
    # [LIC-01]) كان سيسقط هنا بـModuleNotFoundError لا بعطبٍ في قراءة العناوين.
    for _m in os.listdir(os.path.dirname(LOADER)):
        if _m.endswith(".py"):
            _sh.copy(os.path.join(os.path.dirname(LOADER), _m), lib)
    _sh.copy(os.path.join(ROOT, "urls.json"), os.path.join(tmp, "r"))
    # النسخةُ في <جذر>/.upstream (‏../build/lib موجود) ومع MIHRAB_URLS_LIB: لو عاد أيُّ البحثين لعملت.
    stray_dir = os.path.join(tmp, "r", ".upstream")
    os.makedirs(stray_dir)
    env0 = {k: v for k, v in os.environ.items() if k not in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")}
    probe = "import runpy, sys; runpy.run_path(sys.argv[1], run_name='_probe')"
    for f in readers:
        here = os.path.join(r_build, f)
        _sh.copy(os.path.join(ROOT, "build", f), here)
        _sh.rmtree(os.path.join(lib, "__pycache__"), ignore_errors=True)   # يُنسَب الأثرُ لمرقِّعه وحده
        a = subprocess.run([sys.executable, "-c", probe, here], env=env0,
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        leak = os.path.isdir(os.path.join(lib, "__pycache__"))
        if a.returncode != 0 or leak:
            in_repo_bad.append(f + ": خرج " + str(a.returncode) + (" وترك __pycache__" if leak else "")
                               + " " + a.stderr.strip()[-160:])
        if f not in planned:
            continue
        away = os.path.join(stray_dir, f)
        _sh.copy(here, away)
        b = subprocess.run([sys.executable, "-c", probe, away], env=dict(env0, MIHRAB_URLS_LIB=lib),
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        if b.returncode == 0 or "build/lib/urls.py" not in b.stderr:
            stray_bad.append(f + ": خرج " + str(b.returncode) + " " + b.stderr.strip()[-160:])
need = {"patch_policy_links.py", "patch_win_metadata.py"} - set(readers)
report(not in_repo_bad and not need,
       "مرقِّعاتُ build/ التي تستورد urls: من build/lib بجوارها، بلا __pycache__",
       " ؛ ".join(in_repo_bad) + (" ؛ لم تُجمَع: " + " ".join(sorted(need)) if need else ""))
report(not stray_bad and not need,
       "مرقِّعاتُ الخطّة التي تستورد urls، خارجَ build/: تسقط برسالتها", " ؛ ".join(stray_bad))

# ‏[URL-02] مزامنةُ التطوير تصيّر `package.json` فعلًا: تُشغَّل على شجرةٍ مؤقّتة ويُقرأ ما كتبته.
# إبرةُ lint تقيس النصّ؛ وسطرُ `urls.render` يرد في الملفّ مرّتين، فحذفُ أحدهما يبقيهما معًا.
import importlib.util as _ilu
import io as _io
import contextlib as _ctx
_ds = _ilu.spec_from_file_location("_dev_sync", os.path.join(ROOT, "build", "dev_sync.py"))
_dsm = _ilu.module_from_spec(_ds)
_ds.loader.exec_module(_dsm)
_repo = u.load()["repo"]
_ds_bad = []
_ds_read = 0
_ds_own = {"mihrab-icons", "mihrab-shell", "mihrab-themes", "mihrab-welcome"}
with tempfile.TemporaryDirectory() as _up:
    with _ctx.redirect_stdout(_io.StringIO()):
        _dsm.sync_extensions(_up)
    for _e in _dsm.BUNDLED_EXTENSIONS:
        for _rel in ("package.json", os.path.join("translations", "main.i18n.json")):
            _p = os.path.join(_up, "extensions", _e, _rel)
            if not os.path.isfile(_p):
                continue
            _t = open(_p, encoding="utf-8").read()
            if u.LOOSE.search(_t):
                _ds_bad.append(_e + "/" + _rel + ": " + u.LOOSE.search(_t).group(0))
        _pj = os.path.join(_up, "extensions", _e, "package.json")
        _r = (json.load(open(_pj, encoding="utf-8")).get("repository") or {}).get("url")
        _ds_read += _e in _ds_own
        if _e.startswith("mihrab-") and _r != _repo + ".git":
            _ds_bad.append(_e + ": repository.url " + repr(_r))
# شاهدٌ موجب: قائمةٌ نقصت أو مجلّدٌ لم يُكتَب يخرج أخضرَ بلا قياس.
if not _ds_own <= set(_dsm.BUNDLED_EXTENSIONS) or _ds_read < len(_ds_own):
    _ds_bad.append("لم يُقرأ إلّا " + str(_ds_read) + " من امتدادات الدار الأربعة — المزامنةُ لم تُقَس")
report(not _ds_bad, "مزامنةُ التطوير تكتب `package.json` مُصيَّرًا تحت `repo`، بلا رمزٍ باقٍ",
       "يُشحَن خامًا: " + " ؛ ".join(_ds_bad))

# ‏[RN-01] ملاحظاتُ الإصدار يبنيها مولِّدُ الموقع (‏`site/sitegen/notes.py`): بوّاباتُه تُقاس على كلّ ملاحظاتٍ
# حقيقيّة (تمرّ ومُصيَّرةً بلا رمز) وعلى عيّناتٍ تحمرّ — شهرٌ بحرفٍ آخر (‏«دیسمبر» بالياء الفارسيّة)،
# وسطرٌ بلا تاريخ، وتاريخٌ في المستقبل، ونصٌّ لا يبدأ بـ«# »، واسمٌ لا يطلبه المحرِّر.
_dwb_n, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # لا `__pycache__` في site/ [GEN-01]
sys.path.insert(0, os.path.join(ROOT, "site"))
try:
    from sitegen import notes as _nt
finally:
    sys.dont_write_bytecode = _dwb_n
try:
    _built = _nt.build_notes()
    _nb = [n + ": «" + u.LOOSE.search(t).group(0) + "»" for n, t in _built.items() if u.LOOSE.search(t)]
    report(len(_built) >= 2 and not _nb and any(real["site"] in t for t in _built.values()),
           "ملاحظاتُ الإصدار الحقيقيّة تمرّ بوّاباتِ المولِّد مُصيَّرةً بلا رمز", " ؛ ".join(_nb) or repr(sorted(_built)))
except _nt.NotesError as e:
    report(False, "ملاحظاتُ الإصدار الحقيقيّة تمرّ بوّاباتِ المولِّد مُصيَّرةً بلا رمز", str(e))
import datetime as _dtn
# يومان مقبولان: المحلّيُّ والعالَميّ — جهازٌ شرقَ غرينتش بعد منتصف الليل يرى يومًا وCI يرى غيرَه.
_today = max(_dtn.date.today(), _dtn.datetime.now(_dtn.timezone.utc).date())
_fut = []
for _n in sorted(os.listdir(os.path.join(ROOT, "release-notes"))):
    if _n.startswith("v") and _n.endswith(".md"):
        _fut += _nt.note_problems(_n, open(os.path.join(ROOT, "release-notes", _n), encoding="utf-8").read(), _today)
report(not _fut, "ملاحظاتُ الإصدار الحقيقيّة: لا تاريخَ في المستقبل (يُدمَج النصُّ يومَ إصداره)", " ؛ ".join(_fut))
_day = _dtn.date(2026, 12, 3)
_ok = "# محراب\n\nتاريخ الإصدار: 2 ديسمبر 2026\n"
for _what, _name, _text, _expect, *_at in (
        ("سليمٌ يمرّ", "v1_150.md", _ok, None),
        ("شهرٌ بالياء الفارسيّة", "v1_150.md", _ok.replace("ديسمبر", "دیسمبر"), "شهرٌ غيرُ معروف"),
        ("بلا سطر تاريخ", "v1_150.md", "# محراب\n", "بلا سطر"),
        ("تاريخٌ في المستقبل", "v1_150.md", _ok.replace("2 ديسمبر", "4 ديسمبر"), "في المستقبل"),
        ("تاريخٌ لا وجودَ له", "v1_150.md", _ok.replace("2 ديسمبر", "31 نوفمبر"), "لا وجودَ له"),
        ("لا يبدأ بـ«# »", "v1_150.md", "محراب\n" + _ok, "لا يبدأ"),
        ("اسمٌ لا يطلبه المحرِّر", "v1_150_0.md", _ok, "لا يطلبه المحرِّر"),
        # الحدُّ نفسه: يُدمَج النصُّ يومَ إصداره كما يطلب release-notes/README.md.
        ("اليومُ نفسُه يمرّ", "v1_150.md", _ok.replace("2 ديسمبر", "3 ديسمبر"), None),
        # يومٌ ثابتٌ بعد ‎2028-03-01‎ لا ‎_day‎: وإلّا حمرّ «في المستقبل» قبل أن تُسأل الكبيسة.
        ("29 فبراير في سنةٍ كبيسة يمرّ", "v1_150.md", _ok.replace("2 ديسمبر 2026", "29 فبراير 2028"), None,
         (2028, 3, 1)),
        ("29 فبراير في سنةٍ غيرِ كبيسة", "v1_150.md", _ok.replace("2 ديسمبر 2026", "29 فبراير 2027"),
         "لا وجودَ له", (2028, 3, 1))):
    _p = _nt.note_problems(_name, _text, _at[0] if _at else _day)
    report((not _p) if _expect is None else any(_expect in x for x in _p),
           "بوّابةُ الملاحظات: " + _what, repr(_p))

# ‏[REL-01] ‏`publish_release.sh` على `gh` مزيَّفٍ أوّلَ PATH (‏tests/static/fake_gh.py): لا شبكة.
# ما يُقاس هو ما لا يراه قارئُ الشيفرة بسهولة: الترتيبُ (مسودّةٌ ← رفعٌ ← قراءةُ ما وصل ← نشر)،
# وأنّ ما في المانيفست هو ما وصل، وأنّ المدخلَ المرفوضَ لا يبلغ الشبكة، وأنّ الملفَّ المتعقَّب لا يُمسّ.
_REL = os.path.join(ROOT, "build", "publish_release.sh")
_TRACKED = os.path.join(ROOT, "site", "data", "releases.json")
_SHA = "a" * 40


def _rel(tmp, argv, keep=False, **env):
    """⇒ (النتيجة، النداءات، المانيفست أو None). ‏`keep` يُبقي `r.json` القائمَ (مانيفستٌ حاليّ)."""
    if not keep and os.path.exists(os.path.join(tmp, "r.json")):
        os.remove(os.path.join(tmp, "r.json"))
    gd = os.path.join(tmp, "gh")
    os.makedirs(gd, exist_ok=True)
    for n in ("state.json", "log.jsonl"):
        if os.path.exists(os.path.join(gd, n)):
            os.remove(os.path.join(gd, n))
    with open(os.path.join(gd, "gh"), "w", encoding="utf-8", newline="\n") as f:
        f.write('#!/usr/bin/env bash\nexec "$FAKE_GH_PY" "$FAKE_GH_SCRIPT" "$@"\n')
    os.chmod(os.path.join(gd, "gh"), 0o755)
    # ترميزُ ويندوز (‏cp1252) على كلّ جهاز: السكربتُ يفرض UTF-8 على بايثونه، فلا يخضرّ هنا ويسقط هناك.
    e = dict(os.environ, PYTHONIOENCODING="cp1252", PYTHONUTF8="0", FAKE_GH_DIR=gd, FAKE_GH_PY=sys.executable,
             FAKE_GH_SCRIPT=os.path.join(HERE, "fake_gh.py"), PATH=gd + os.pathsep + os.environ["PATH"], **env)
    r = subprocess.run([BASH, _REL] + argv, env=e, capture_output=True, text=True, encoding="utf-8",
                       errors="replace", timeout=120)
    lp = os.path.join(gd, "log.jsonl")
    calls = [json.loads(ln) for ln in open(lp, encoding="utf-8")] if os.path.exists(lp) else []
    out = os.path.join(tmp, "r.json")
    return r, calls, (json.load(open(out, encoding="utf-8")) if os.path.exists(out) else None)


def _idx(calls, pred):
    return next((i for i, c in enumerate(calls) if pred(c)), -1)


if BASH:
    with tempfile.TemporaryDirectory() as _rt:
        import hashlib as _hl
        _files = {}
        for _id, _n, _body in (("win-x64-zip", "Mihrab-9.9.9-win-x64-zip.zip", b"mihrab-9.9.9\n" * 1000),
                               ("linux-x64-tar", "Mihrab-9.9.9-linux-x64-tar.tar.gz", b"tar-9.9.9\n" * 700)):
            _p = os.path.join(_rt, _n)
            with open(_p, "wb") as f:
                f.write(_body)
            _files[_id] = (_p.replace(os.sep, "/"), _n, len(_body), _hl.sha256(_body).hexdigest())
        _zip = _files["win-x64-zip"][0]
        # ‏[VER-01] الإصدارُ في اسم الأصل: حالتا «أقدم» و‏--force بملفّاتٍ باسم 0.1، فيُرفض كلٌّ لسببه.
        _old = {}
        for _id, (_pth, _n, _sz, _sh) in _files.items():
            _q = os.path.join(_rt, _n.replace("9.9.9", "0.1.0"))
            with open(_q, "wb") as f:
                f.write(open(_pth, "rb").read())
            _old[_id] = _q.replace(os.sep, "/")
        # ‏[WEB-11] نسخةُ الويب في كلّ نشرٍ إلّا بـ--no-web.
        _wb = b"web-9.9.9\n" * 300
        _wp = os.path.join(_rt, "Mihrab-9.9.9-web.tar.gz")
        with open(_wp, "wb") as f:
            f.write(_wb)
        _web = "web:" + _wp.replace(os.sep, "/")
        _out = os.path.join(_rt, "r.json").replace(os.sep, "/")
        _ok = ["--target", _SHA, "--out", _out, "9.9.9"] + ["%s:%s" % (i, v[0]) for i, v in _files.items()] + [_web]
        _want = sorted((i, v[1], v[2], v[3]) for i, v in _files.items())
        _before = open(_TRACKED, "rb").read()

        def _got(man):
            return sorted((x.get("id"), x.get("file"), x.get("size"), x.get("sha256")) for x in (man or {}).get("assets") or [])

        def _did(calls, verb):
            return _idx(calls, lambda c: c[:2] == ["release", verb]) > -1

        def _order(calls):
            """⇒ (إنشاء، رفع، قراءةُ ما وصل، نشر) بمواضعها في السجلّ."""
            return (_idx(calls, lambda c: c[:2] == ["release", "create"] and "--draft" in c and "--target" in c
                         and c[c.index("--target") + 1:c.index("--target") + 2] == [_SHA]),
                    _idx(calls, lambda c: c[:2] == ["release", "upload"]),
                    _idx(calls, lambda c: c[0] == "api" and any(x.endswith("/assets") for x in c)),
                    _idx(calls, lambda c: c[:2] == ["release", "edit"] and "--draft=false" in c))

        # منطقةٌ زمنيّةٌ بإزاحةٍ ثابتةٍ عن UTC (‏POSIX: ‏`AST-3` = ‏UTC+3، يقرؤها glibc وCRT ويندوز): وقتٌ
        # محلّيٌّ يُوسَم `Z` يظهر هنا ولا يظهر على CI الذي يعمل على UTC أصلًا.
        import datetime as _dt
        _t0 = _dt.datetime.now(_dt.timezone.utc).replace(microsecond=0)
        r, calls, man = _rel(_rt, _ok, TZ="AST-3")
        _t1 = _dt.datetime.now(_dt.timezone.utc)
        report(r.returncode == 0 and man and man.get("origin") == real["downloads"] and man.get("base") == "v9.9.9/"
               and man.get("version") == "9.9.9" and str(man.get("notes_url", "")).startswith(real["repo"]),
               "[REL-01] المانيفست: أصلُه downloads وقاعدتُه وسمُ الإصدار",
               repr((r.returncode, man and {k: man.get(k) for k in ("origin", "base", "version", "notes_url")},
                     r.stderr[-300:])))
        # ‏[UPD-01] يكتب الناشرُ حقلَين يقرؤهما مولِّدُ التغذية: إيداعٌ هو --target (للتتبّع، والتغذيةُ تحمل
        # معرّفَ البناء)، ووقتُ نشرٍ UTC بالثانية —
        # وتغذيةٌ بلا وقتٍ يُسقطها المحدِّثُ صامتًا، فلا يحدّث أحد.
        try:
            _pub = _dt.datetime.strptime(str((man or {}).get("published")), "%Y-%m-%dT%H:%M:%SZ").replace(
                tzinfo=_dt.timezone.utc)
        except ValueError:
            _pub = None
        report(bool(man) and man.get("commit") == _SHA and _pub is not None and _t0 <= _pub <= _t1
               and str(man.get("published", ""))[:10] == man.get("date"),
               "[UPD-01] المانيفست: ‏commit هو --target، وpublished وقتُ التشغيل UTC يومُه date",
               repr((man and {k: man.get(k) for k in ("commit", "published", "date")}, str(_t0), str(_t1))))
        # أصلان لا واحد: حلقةُ الأصول تُقاس، فما في المانيفست = ما رُفع، بلا زيادةٍ ولا نقص.
        report(_got(man) == _want and (man or {}).get("_comment") == json.load(open(_TRACKED, encoding="utf-8"))["_comment"],
               "[REL-01] المانيفست: البصمةُ والحجمُ ممّا وصل، والتعليقُ كما هو", repr((_got(man), _want)))
        _latest = [c for c in calls if c[:2] == ["release", "edit"]]
        _c, _u, _g, _p = _order(calls)
        report(-1 < _c < _u < _g < _p, "[REL-01] الترتيب: مسودّةٌ على --target ثمّ رفعٌ ثمّ قراءةُ ما وصل ثمّ نشر",
               repr((_c, _u, _g, _p, calls)))

        r, calls, man = _rel(_rt, _ok, FAKE_GH_DRAFT=_SHA)
        _c, _u, _g, _p = _order(calls)
        report(r.returncode == 0 and _c == -1 and -1 < _u < _g < _p and _got(man) == _want,
               "[REL-01] مسودّةٌ قائمةٌ على الإيداع نفسه تُستأنف", repr((r.returncode, _c, _u, _g, _p, r.stderr[-300:])))

        # ‏[REL-03] القائمةُ تتأخّر عن الإنشاء (قِيس في نشر 1.143): تُسأل ثانيةً حتّى تظهر المسودّة، ثمّ يمضي كلُّ شيء.
        def _lists(calls):
            return sum(1 for c in calls if c[0] == "api" and any(x.endswith("/releases") for x in c))

        r, calls, man = _rel(_rt, _ok, FAKE_GH_LIST_LAG="2", MIHRAB_DRAFT_TRIES="3", MIHRAB_DRAFT_WAIT="0")
        _c, _u, _g, _p = _order(calls)
        report(r.returncode == 0 and -1 < _c < _u < _g < _p and _got(man) == _want and _lists(calls) == 4
               and "(2/3)" in r.stdout,
               "[REL-03] مسودّةٌ تتأخّر في القائمة مرّتين ⇒ تُسأل حتّى تظهر، ثمّ رفعٌ ونشر",
               repr((r.returncode, _c, _u, _g, _p, _lists(calls), r.stdout[-300:], r.stderr[-300:])))
        r, calls, man = _rel(_rt, _ok, FAKE_GH_LIST_LAG="3", MIHRAB_DRAFT_TRIES="3", MIHRAB_DRAFT_WAIT="0")
        report(r.returncode != 0 and man is None and not _did(calls, "upload") and _lists(calls) == 4
               and "أعد التشغيلَ نفسَه" in r.stderr,
               "[REL-03] تأخّرٌ أطولُ من الصبر ⇒ لا رفع ولا مانيفست، والرسالةُ تقول: أعد التشغيل",
               repr((r.returncode, _lists(calls), r.stderr[-300:])))
        _bad = []
        for _k, _v in (("MIHRAB_DRAFT_TRIES", "3x"), ("MIHRAB_DRAFT_TRIES", "0"), ("MIHRAB_DRAFT_WAIT", "x")):
            r, calls, man = _rel(_rt, _ok, **{_k: _v})
            if r.returncode != 2 or calls or _k not in r.stderr:
                _bad.append("%s=%s ⇒ %s %d نداء" % (_k, _v, r.returncode, len(calls)))
        report(not _bad, "[REL-03] صبرٌ غيرُ عدديّ مرفوضٌ باسمه قبل أيّ شبكة", " ؛ ".join(_bad))

        # ما يوقف كلَّ شيءٍ بعد الرفع: لا مانيفستَ ولا نشر، وسببٌ مسموع.
        _stop = []
        for name, env, said in (("رفعٌ فاسد", {"FAKE_GH_TAMPER": "1"}, "وصل غيرُ ما غادر"),
                                ("وصولٌ لم يكتمل", {"FAKE_GH_STATE": "starter"}, "لم يكتمل وصولُه"),
                                ("أصلٌ دخيلٌ أثناء الرفع", {"FAKE_GH_SNEAK": "1"}, "Mihrab-sneak.zip")):
            r, calls, man = _rel(_rt, _ok, **env)
            if r.returncode == 0 or man is not None or _did(calls, "edit") or said not in r.stderr:
                _stop.append("%s: خروج %s، مانيفست %s، نشر %s — %s" % (name, r.returncode, man is not None,
                                                                    _did(calls, "edit"), r.stderr[-200:]))
        report(not _stop, "[REL-01] رفعٌ فاسد: لا مانيفستَ ولا نشر", " ؛ ".join(_stop))

        # ما يوقف كلَّ شيءٍ قبل الرفع (أو قبل الإنشاء): الوسمُ لا يُنشأ إلّا على `--target`، ولا يُرفع
        # إلى إصدارٍ ملتبس، ولا تُرفع مئاتُ الميغابايتات إلى مسودّةٍ سترفضها.
        _pre = []
        for name, env, verb, said in (
                ("إصدارٌ منشور", {"FAKE_GH_PUBLISHED": "1"}, "upload", "منشورٌ"),
                ("مسودّةٌ على إيداعٍ آخر", {"FAKE_GH_DRAFT": "b" * 40}, "upload", "لا على"),
                ("أصلٌ من تشغيلٍ سابق", {"FAKE_GH_DRAFT": _SHA, "FAKE_GH_STALE": "1"}, "upload", "Mihrab-old.zip"),
                ("مسودّتان بالوسم نفسه", {"FAKE_GH_DUP_DRAFT": "1"}, "upload", "إصداراتٍ بالوسم"),
                ("وسمٌ على إيداعٍ آخر", {"FAKE_GH_TAG": "b" * 40}, "create", "على غير"),
                ("وسمٌ مشروح", {"FAKE_GH_TAG": _SHA, "FAKE_GH_TAG_ANNOTATED": "1"}, "create", "مشروح")):
            r, calls, man = _rel(_rt, _ok, **env)
            if r.returncode == 0 or _did(calls, verb) or man is not None or said not in r.stderr:
                _pre.append("%s: خروج %s، %s %s — %s" % (name, r.returncode, verb, _did(calls, verb), r.stderr[-200:]))
        report(not _pre, "[REL-01] إصدارٌ منشورٌ لا يُرفع فوقه، ولا وسمٌ على غير --target", " ؛ ".join(_pre))

        r, calls, man = _rel(_rt, _ok, FAKE_GH_EDIT_FAIL="1")
        report(r.returncode != 0 and "لا تودعه" in r.stderr, "[REL-01] نشرٌ فاشلٌ بعد المانيفست يقول: لا تودعه",
               repr((r.returncode, r.stderr[-300:])))

        # حالةُ الفراغ المعلَنة (ق-03) ليست «أحدث» من شيء: أوّلُ إصدارٍ بعدها يُنشر.
        with open(os.path.join(_rt, "r.json"), "w", encoding="utf-8") as f:
            f.write('{"version": null, "assets": []}\n')
        r, calls, man = _rel(_rt, _ok, keep=True)
        report(r.returncode == 0 and (man or {}).get("version") == "9.9.9",
               "[REL-01] مانيفستٌ فارغ (‏version: null) يُنشر بعده", repr((r.returncode, r.stderr[-300:])))

        _tr = open(_TRACKED, encoding="utf-8").read()
        with open(os.path.join(_rt, "r.json"), "w", encoding="utf-8") as f:
            f.write(_tr)
        r, calls, man = _rel(_rt, ["--force", "--no-web", "--target", _SHA, "--out", _out, "0.1.0"]
                             + ["%s:%s" % (i, q) for i, q in _old.items()], keep=True)
        _ed = [c for c in calls if c[:2] == ["release", "edit"]]
        report(r.returncode == 0 and (man or {}).get("version") == "0.1.0" and _ed and "--latest=false" in _ed[-1]
               and _latest and "--latest=false" not in _latest[-1],
               "[REL-01] ‏--force: التراجعُ لا يصير الأحدث", repr((r.returncode, _ed, _latest, r.stderr[-200:])))

        # مرفوضٌ قبل أيّ شبكة: معرّفٌ مجهول، وبلا --target، وإصدارٌ أقدمُ من المانيفست بلا --force،
        # واسمُ ملفٍّ واحدٌ لمعرّفين (يكتب ثانيهما فوق أوّلهما في الإصدار).
        import shutil as _shu
        _shu.copy(_TRACKED, os.path.join(_rt, "r.json"))
        _rej = []
        # ‏--no-web في كلّ حالةٍ لا تخصّ نسخةَ الويب، ويُشترط أن تذكر الرسالةُ سببَ الحالة: فحصٌ لاحقٌ (‏[VER-01]
        # لاسم الأصل) يرفض بعضَها إن زال فحصُها، فتخضرّ وهي لا تقيسه.
        for name, why, argv in (("معرّفٌ مجهول", "معرّفُ منصّةٍ مجهول", ["--no-web", "--target", _SHA, "--out", _out, "9.9.9", "nowhere:" + _zip]),
                                ("بلا --target", "--target إلزاميّ", ["--no-web", "--out", _out, "9.9.9", "win-x64-zip:" + _zip]),
                                ("إصدارٌ أقدم", "أقدمُ من المانيفست", ["--no-web", "--target", _SHA, "--out", _out, "0.1.0", "win-x64-zip:" + _old["win-x64-zip"]]),
                                ("اسمٌ مكرَّر", "اسمُ الملفّ %s مكرَّر" % os.path.basename(_zip), ["--no-web", "--target", _SHA, "--out", _out, "9.9.9", "win-x64-zip:" + _zip,
                                               "win-x64-setup:" + _zip]),
                                ("نسخةُ ويبٍ بغير اسمها", "نسخةُ الويب اسمُها", ["--target", _SHA, "--out", _out, "9.9.9", "web:" + _zip]),
                                ("بلا نسخة ويبٍ ولا --no-web", "لا نسخةَ ويب", ["--target", _SHA, "--out", _out, "9.9.9",
                                                              "win-x64-zip:" + _zip])):
            r, calls, _m = _rel(_rt, argv, keep=True)
            if r.returncode == 0 or calls or why not in r.stderr:
                _rej.append("%s: خروج %s و%d نداء، والمنتظَرُ في الرسالة «%s»: %r"
                            % (name, r.returncode, len(calls), why, r.stderr[-160:]))
        report(not _rej, "[REL-01] مدخلٌ مرفوضٌ قبل أيّ شبكة", " ؛ ".join(_rej))
        # ‏[UPD-01] إصدارٌ ليس X.Y.Z يُرفض قبل أيّ شبكة — وأصلُه باسمه هو (‏9.9.9.9)، وإلّا رفضه [VER-01]
        # لاختلاف الرقم فتمرّ الحالةُ وهي لا تقيس شيئًا؛ ولذلك يُشترط أن تذكر الرسالةُ X.Y.Z.
        _rej = []
        for _v in ("9.9.9.9", "9.9"):
            _q = os.path.join(_rt, _files["win-x64-zip"][1].replace("9.9.9", _v))
            _shu.copy(_zip, _q)
            r, calls, _m = _rel(_rt, ["--no-web", "--target", _SHA, "--out", _out, _v,
                                      "win-x64-zip:" + _q.replace(os.sep, "/")], keep=True)
            if r.returncode == 0 or calls or "X.Y.Z" not in r.stderr:
                _rej.append("%s: خروج %s و%d نداء و%r" % (_v, r.returncode, len(calls), r.stderr[-160:]))
        report(not _rej, "[UPD-01] الناشرُ يرفض إصدارًا غيرَ X.Y.Z قبل أيّ شبكة", " ؛ ".join(_rej))
        # ‏[VER-01] أصلٌ بُني برقمٍ آخر (اسمُه يحمل غيرَ الإصدار) يوقف كلَّ شيءٍ قبل أيّ شبكة.
        r, calls, _m = _rel(_rt, ["--target", _SHA, "--out", _out, "9.9.9", "win-x64-zip:" + _zip,
                                  "linux-x64-tar:" + _old["linux-x64-tar"], _web], keep=True)
        report(r.returncode != 0 and not calls and "[VER-01]" in r.stderr,
               "[REL-01][VER-01] أصلٌ برقم إصدارٍ آخر مرفوضٌ قبل أيّ شبكة",
               repr((r.returncode, len(calls), r.stderr[-300:])))
        report(open(_TRACKED, "rb").read() == _before, "[REL-01] ‏--out لا يمسّ المانيفستَ المتعقَّب",
               "site/data/releases.json تغيّر")

        # ‏[WEB-11] نسخةُ الويب تُرفع مع الإصدار وتُكتب في مفتاح `web` لا في `assets`: لا صفَّ لها في
        # جدول التنزيل، ونشرُ المحرِّر يقرؤها من هناك.
        r, calls, man = _rel(_rt, _ok)
        report(r.returncode == 0 and (man or {}).get("web") == {"file": "Mihrab-9.9.9-web.tar.gz", "size": len(_wb),
                                                                "sha256": _hl.sha256(_wb).hexdigest()}
               and _got(man) == _want,
               "[REL-01][WEB-11] نسخةُ الويب في مفتاح web ببصمةِ ما وصل، وأصولُ الجدول كما هي",
               repr((r.returncode, (man or {}).get("web"), _got(man), r.stderr[-300:])))
else:
    for _l in ("أصلُه downloads", "ممّا وصل", "الترتيب", "تُستأنف", "رفعٌ فاسد", "منشورٌ", "لا تودعه", "فارغ", "--force",
               "قبل أيّ شبكة", "المتعقَّب", "نسخةُ الويب", "برقم إصدارٍ آخر"):
        report(False, "[REL-01] " + _l, "لا bash في PATH")

# ولا خادمَ ولا git في السكربت: الإصدارُ في GitHub، والمانيفستُ يودعه إنسانٌ في طلب دمج.
_rel_code = "\n".join(ln.split(" #")[0] for ln in open(_REL, encoding="utf-8").read().splitlines()
                      if not ln.lstrip().startswith("#"))
_rel_bad = sorted(set(re.findall(r"\b(?:scp|ssh|rsync|MIHRAB_SITE_HOST|git\s+(?:-C\s+\S+\s+)?(?:add|commit|push|tag))\b",
                                 _rel_code)))
report(not _rel_bad, "[REL-01] لا خادمَ ولا git في السكربت", ", ".join(_rel_bad))

# ‏[RN-03] رابطُ صفحة الخصوصيّة في ملاحظات أحدث إصدار: التحديثُ التلقائيّ لا يعرض صفحةَ المثبِّت، فالملاحظاتُ
# طريقُ من وصله محرابٌ بالتحديث إليها. ولا دعوى اكتمال: صفحةُ الخصوصيّة تقول إنّها ما نعرفه ونقيسه (‏[PRIV-03]).
_RN3_HARAKAT = re.compile(r"[\u064B-\u0652\u0640\u200C-\u200F]")
_RN3_CLAIMS = re.compile(r"كل الاتصالات|جميع الاتصالات|كل اتصال يجريه|كل ما يتصل به|تسرد كل اتصال(?! نعرفه)")


def privacy_note_problems(notes):
    """⇒ مخالفاتُ [RN-03] في {اسمُ الملفّ: نصُّه}: أحدثُها بلا رابط الخصوصيّة، أو دعوى اكتمالٍ في أيٍّ منها."""
    out = []
    if not notes:
        return ["لا ملاحظاتِ إصدار"]
    latest = max(notes, key=lambda n: tuple(int(x) for x in re.findall(r"\d+", n)))
    if "@@site@@privacy/" not in notes[latest]:
        out.append("%s (أحدثُ ملاحظات) بلا رابط @@site@@privacy/" % latest)
    for name, text in sorted(notes.items()):
        m = _RN3_CLAIMS.search(_RN3_HARAKAT.sub("", text))
        if m:
            out.append("%s: دعوى اكتمال «%s» — صفحةُ الخصوصيّة ما نعرفه لا كلُّ شيء" % (name, m.group(0)))
    return out


_rn3_real = {n: open(os.path.join(ROOT, "release-notes", n), encoding="utf-8").read()
             for n in os.listdir(os.path.join(ROOT, "release-notes")) if re.fullmatch(r"v\d+_\d+\.md", n)}
_p = privacy_note_problems(_rn3_real)
report(not _p, "[RN-03] ملاحظاتُ أحدث إصدارٍ تربط إلى صفحة الخصوصيّة، ولا دعوى اكتمالٍ في أيّ ملاحظات", " ؛ ".join(_p))
_p = privacy_note_problems({"v1_9.md": "@@site@@privacy/", "v1_10.md": "# محراب\n"})
report(any(g.startswith("v1_10.md (أحدثُ") for g in _p), "[RN-03] الأحدثُ بالرقم لا بالحروف (1_10 بعد 1_9) وبلا رابط ⇒ يحمرّ", repr(_p))
_p = privacy_note_problems({"v1_10.md": "@@site@@privacy/ صفحةٌ تسرد كلَّ اتّصال: إلى أين"})
report(any("تسرد كل اتصال" in g for g in _p), "[RN-03] «تسرد كلَّ اتّصال» بحركاتها ⇒ دعوى اكتمال", repr(_p))
_p = privacy_note_problems({"v1_10.md": "@@site@@privacy/ تسرد كلَّ اتّصالٍ نعرفه، وكلُّ اتّصالٍ يكشف عنوانَ IP"})
report(_p == [], "[RN-03] «كلَّ اتّصالٍ نعرفه» و«كلُّ اتّصالٍ يكشف» تمرّان", repr(_p))

TOTAL = 71
if ran != TOTAL:
    print(f"  ❌ شُغِّلت {ran} حالةً لا {TOTAL} — حالةٌ سقطت من الجدول")
    bad += 1
print(f"─── {ran - bad}/{TOTAL} ───")
sys.exit(1 if bad else 0)
