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
import re
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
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
):
    try:
        got, err = load(data)
    except Exception as e:  # انهيارٌ غيرُ UrlsError: يُعَدّ فشلًا لا يُسقط الجدول
        got, err = None, type(e).__name__ + ": " + str(e)
    report(got is None and err is not None and needle in err, label, f"{got!r} {err!r}")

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
need = {"site", "app", "release_notes", "download_page", "downloads", "releases_manifest",
        "tunnel_server", "repo", "mirror"}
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

# ‏[URL-02] ملاحظاتُ الإصدار: **ما يُرفَع** (‏`FILES` في publish_release_notes.sh بـ`--stage`) مُصيَّرٌ —
# لا سطرُ التصيير في الشيفرة، فنسخُ الخامِ فوق المُصيَّر بعده يُرى هنا. لكلّ ملاحظةٍ تحمل رمزًا.
_notes = sorted(n for n in os.listdir(os.path.join(ROOT, "release-notes"))
                if n.startswith("v") and n.endswith(".md")
                and "@@" in open(os.path.join(ROOT, "release-notes", n), encoding="utf-8").read())
if BASH and _notes:
    with tempfile.TemporaryDirectory() as _st:
        _vers = [n[1:-3].replace("_", ".") for n in _notes]
        r = subprocess.run([BASH, os.path.join(ROOT, "build", "publish_release_notes.sh"),
                            "--stage", _st.replace(os.sep, "/")] + _vers,
                           env={k: v for k, v in os.environ.items()
                                if k not in ("MIHRAB_NOTES_HOST", "MIHRAB_SITE_HOST")},
                           capture_output=True, text=True, encoding="utf-8", timeout=120)
        staged = [ln[len("STAGED "):] for ln in r.stdout.splitlines() if ln.startswith("STAGED ")]
        probs = []
        for p in staged:
            # مسارٌ بصيغة MSYS (‏`/c/…`) حين يُرفَع المصدرُ من `$HERE`: يُترجَم لبايثون ويندوز.
            if os.name == "nt" and p.startswith("/"):
                p = subprocess.run([BASH, "-c", 'cygpath -w "$1"', "_", p], capture_output=True,
                                   text=True, encoding="utf-8").stdout.strip()
            t = open(p, encoding="utf-8").read()
            m = u.LOOSE.search(t)
            if m or real["site"] not in t:
                probs.append(os.path.basename(p) + (": «" + m.group(0) + "»" if m else ": بلا عنوانِ الموقع"))
        report(r.returncode == 0 and len(staged) == len(_notes) and not probs,
               "ملاحظاتُ الإصدار: ما يُرفَع مُصيَّرٌ لا رمزَ عنوانٍ فيه",
               "رمزُ عنوانٍ في ما يُرفَع: " + " ؛ ".join(probs) if probs else
               repr((r.returncode, staged, r.stderr[-300:])))
else:
    report(False, "ملاحظاتُ الإصدار: ما يُرفَع مُصيَّر", "لا bash أو لا ملاحظاتٍ تحمل رمزًا")

# ‏[URL-04] كلُّ مرقِّعٍ يُنسَخ إلى شجرة المنبع ويستورد urls — يُجمَع من build.sh لا يُكتَب هنا — يُشغَّل
# من نسخته `.mihrab-patch-*.py` في مجلّدٍ بلا build/lib: مع `MIHRAB_URLS_LIB` يستورد ولا يترك
# ‏`__pycache__`، وبلاه يسقط برسالته. ‏`run_name` غيرُ `__main__` فلا يُرقِّع شيئًا.
import re as _re
_bsh = open(os.path.join(ROOT, "build", "build.sh"), encoding="utf-8").read()
_copied = _re.findall(r'cp -f "\$ROOT/build/(patch_\w+\.py)" "\$UP/', _bsh)
readers = [f for f in _copied if _re.search(r"^\s*(?:import|from)\s+urls\b",
                                            open(os.path.join(ROOT, "build", f), encoding="utf-8").read(), _re.M)]
with_env, without_env = [], []
with tempfile.TemporaryDirectory() as tmp:
    lib = os.path.join(tmp, "r", "build", "lib")
    os.makedirs(lib)
    _sh.copy(LOADER, lib)
    _sh.copy(os.path.join(ROOT, "urls.json"), os.path.join(tmp, "r"))
    up = os.path.join(tmp, "up")
    os.makedirs(up)
    env0 = {k: v for k, v in os.environ.items()
            if k not in ("MIHRAB_URLS_LIB", "PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")}
    for f in readers:
        copy = os.path.join(up, ".mihrab-" + f.replace("_", "-"))
        _sh.copy(os.path.join(ROOT, "build", f), copy)
        probe = "import runpy, sys; runpy.run_path(sys.argv[1], run_name='_probe')"
        a = subprocess.run([sys.executable, "-c", probe, copy], env=dict(env0, MIHRAB_URLS_LIB=lib),
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        leak = os.path.isdir(os.path.join(lib, "__pycache__"))
        if a.returncode != 0 or leak:
            with_env.append(f + ": خرج " + str(a.returncode) + (" وترك __pycache__" if leak else "")
                            + " " + a.stderr.strip()[-160:])
        b = subprocess.run([sys.executable, "-c", probe, copy], env=env0,
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        if b.returncode == 0 or "MIHRAB_URLS_LIB" not in b.stderr:
            without_env.append(f + ": خرج " + str(b.returncode))
need = {"patch_policy_links.py", "patch_win_metadata.py"} - set(readers)
report(not with_env and not need,
       "المرقِّعاتُ المنسوخة: تستورد urls من MIHRAB_URLS_LIB ولا تترك __pycache__",
       " ؛ ".join(with_env) + (" ؛ لم تُجمَع: " + " ".join(sorted(need)) if need else ""))
report(not without_env and bool(readers),
       "المرقِّعاتُ المنسوخة بلا MIHRAB_URLS_LIB: تسقط برسالتها", " ؛ ".join(without_env) or "لا مرقِّع")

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

# بوّابةُ التاريخ في `publish_release_notes.sh` يتخطّاها `--stage`: تُستخرَج وتُشغَّل على كلّ ملاحظات
# كأنّها نُشرت. شهرٌ بحرفٍ آخر (‏«دیسمبر» بالياء الفارسيّة) أو سطرٌ بلا تاريخ يحمرّ هنا لا يومَ النشر.
# والمستقبلُ وحده مقبول: ملاحظاتٌ تُجهَّز قبل يومها.
_sh = open(os.path.join(ROOT, "build", "publish_release_notes.sh"), encoding="utf-8").read()
_gate = _sh.split("<<'PYDATE' || exit 1\n", 1)[1].split("\nPYDATE\n", 1)[0]
_gate_bad = []
_notes = sorted(n for n in os.listdir(os.path.join(ROOT, "release-notes")) if re.fullmatch(r"v[\d_]+\.md", n))
for _n in _notes:
    _g = subprocess.run([sys.executable, "-c", _gate, os.path.join(ROOT, "release-notes", _n), _n, "yes"],
                        capture_output=True, text=True, encoding="utf-8", timeout=60)
    if _g.returncode != 0 and "في المستقبل" not in _g.stderr:
        _gate_bad.append(_n + ": " + _g.stderr.strip()[:160])
report(len(_notes) >= 2 and "AR = [" in _gate and not _gate_bad,
       "بوّابةُ التاريخ تقبل سطرَ كلِّ ملاحظاتِ إصدار", " ؛ ".join(_gate_bad) or "لم تُستخرَج البوّابة")

TOTAL = 34
if ran != TOTAL:
    print(f"  ❌ شُغِّلت {ran} حالةً لا {TOTAL} — حالةٌ سقطت من الجدول")
    bad += 1
print(f"─── {ran - bad}/{TOTAL} ───")
sys.exit(1 if bad else 0)
