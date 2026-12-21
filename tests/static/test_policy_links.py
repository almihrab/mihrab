# -*- coding: utf-8 -*-
"""[BR-05] ‏`patch_policy_links.py` على ما لا يقيسه L1: العددُ الزائد والناقص، والغيابُ بلا أثر.

L1 (‏check_anchors.py) يقيس المسارَ السعيد على لقطة المنبع: يُطبَّق مرّةً، والثانيةُ لا تغيّر،
والنهاياتُ تبقى. أمّا الفروعُ التي تمنع ترقيعَ موضعٍ لم يُقرأ فلا يبلغها: رابطٌ يقع أكثرَ أو أقلَّ
من عدده المنتظَر في ملفّه (أضاف المنبعُ الجملةَ إلى وصفٍ ثالث، أو حذفها من أحدهما) يجب أن
يُفشِل، وملفٌّ بلا رابطٍ ولا أثرِ ترقيعٍ يجب أن يُفشِل — لا أن يُتخطّى «مُرقَّعًا مسبقًا».

    python tests/static/test_policy_links.py
"""
import contextlib
import importlib.util
import io
import os
import pathlib
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
spec = importlib.util.spec_from_file_location("_policy_links", os.path.join(ROOT, "build", "patch_policy_links.py"))
pl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pl)

JSONC, TS = pl.FILES

# المتوقَّعُ **مستقلٌّ عن المُختبَر**: من urls.json مباشرةً لا من `pl.LINK`. فرابطٌ لا يُصيَّر أو
# يُقرأ من مفتاحٍ آخر يحمرّ هنا، لا يُقارَن بنفسه.
_us = importlib.util.spec_from_file_location("_urls_t", os.path.join(ROOT, "build", "lib", "urls.py"))
_ut = importlib.util.module_from_spec(_us)
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
try:
    _us.loader.exec_module(_ut)
finally:
    sys.dont_write_bytecode = _dwb
LINK = _ut.load()["site"] + "policies/#الامتدادات-المسموحة"


def body(url, n):
    """نصٌّ فيه الرابطُ `n` مرّة، كلٌّ في سطرٍ كما في المصدر."""
    return "".join('    "v%d": "… More information: %s"\n' % (i, url) for i in range(n))


def run(texts):
    """⇒ (رمزُ الخروج، {الملفّ: الناتج}، stderr)."""
    with tempfile.TemporaryDirectory() as root:
        for rel, text in texts.items():
            p = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write(text)
        err = io.StringIO()
        old = sys.argv
        sys.argv = ["patch_policy_links.py", root]
        try:
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                code = pl.main()
        finally:
            sys.argv = old
        out = {}
        for rel in texts:
            with open(os.path.join(root, *rel.split("/")), encoding="utf-8", newline="") as f:
                out[rel] = f.read()
        return code, out, err.getvalue()


bad = ran = 0


def report(ok, label, detail):
    global bad, ran
    ran += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok else " — " + detail))
    bad += not ok


clean = {rel: body(pl.OLD, pl.COUNT[rel]) for rel in pl.FILES}
done = {rel: body(LINK, pl.COUNT[rel]) for rel in pl.FILES}
report(pl.LINK == LINK, "الرابطُ = `site` من urls.json + صفحةُ السياسات", f"{pl.LINK!r} لا {LINK!r}")

code, out, err = run(clean)
report(code == 0 and out == done, "الرابطُ بعدده في الملفّين: يصير رابطَ صفحة محراب",
       f"خرج {code}، والناتج {out!r}")

code, out, err = run(done)
report(code == 0 and out == done, "مُرقَّعٌ سلفًا: يُتخطّى ولا يتغيّر", f"خرج {code}، والناتج {out!r}")

crlf = {rel: t.replace("\n", "\r\n") for rel, t in clean.items()}
code, out, err = run(crlf)
report(code == 0 and out == {rel: t.replace("\n", "\r\n") for rel, t in done.items()},
       "ملفّا CRLF: تبقى النهاياتُ كما هي", f"خرج {code}")

extra = dict(clean, **{JSONC: body(pl.OLD, pl.COUNT[JSONC] + 1)})
code, out, err = run(extra)
report(code == 1 and out[JSONC] == extra[JSONC] and "والمنتظَرُ" in err,
       "عددٌ زائدٌ في ملفّ: يُفشِل ولا يُرقَّع موضعٌ لم يُقرأ", f"خرج {code}، والرسالة {err!r}")

fewer = dict(clean, **{TS: body(pl.OLD, pl.COUNT[TS] - 1)})
code, out, err = run(fewer)
report(code == 1 and out[TS] == fewer[TS] and "والمنتظَرُ" in err,
       "عددٌ ناقصٌ في ملفّ: يُفشِل", f"خرج {code}، والرسالة {err!r}")

gone = dict(clean, **{JSONC: '    "v0": "Something else entirely."\n'})
code, out, err = run(gone)
report(code == 1 and out[JSONC] == gone[JSONC] and "وقع 0 مرّةً" in err,
       "لا رابطَ ولا أثرَ ترقيع: يُفشِل لا يتخطّى", f"خرج {code}، والرسالة {err!r}")

partial = dict(done, **{TS: body(LINK, pl.COUNT[TS] - 1)})
code, out, err = run(partial)
report(code == 1 and out[TS] == partial[TS] and "وقع 0 مرّةً" in err,
       "رابطُ محراب بأقلَّ من عدده ولا رابطَ منبع: يُفشِل لا يُتخطّى", f"خرج {code}، والرسالة {err!r}")

# ‏[GEN-01] حارسُ الرابط في lint_patchers.py يستورد `sitegen`، واستيرادٌ يكتب `__pycache__` في
# `site/sitegen` يُحمِّر حارسَ الموقع الذي يليه في الفحص السريع على ويندوز. وحزامُ المُصابات
# يشغّل الحرّاسَ بلا بايتكود أصلًا، فلا يرى ذلك: يُقاس هنا في عمليّةٍ ببيئةٍ نظيفةٍ منه، على
# نسخةٍ مؤقّتةٍ لما يقرؤه الحارس، فلا تُمَسّ شجرةُ الموقع.
# ونقطةُ الدخول نفسُها تمنع البايتكودَ في العمليّة كلِّها حين تُحمَّل (‏`sys.dont_write_bytecode = True`)، فيُعاد
# السماحُ به بعد تحميلها: بلا ذلك يمرّ حارسٌ فقد حزامَه أخضر [TST-04].
import shutil
import subprocess

with tempfile.TemporaryDirectory() as tmp:
    # ‏`urls.json` ومحمِّلُه: الحارسُ يقرأ الترجمةَ مُصيَّرةً كما تُشحَن [URL-02].
    for rel in ("build/patch_policy_links.py", "site/data", "site/sitegen", "site/content",
                "extensions/language-pack-ar/translations/main.i18n.json",
                "urls.json", "build/lib/urls.py"):
        src, dst = os.path.join(ROOT, *rel.split("/")), os.path.join(tmp, *rel.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        if os.path.isdir(src):
            shutil.copytree(src, dst, ignore=shutil.ignore_patterns("__pycache__"))
        else:
            shutil.copy(src, dst)
    env = {k: v for k, v in os.environ.items()
           if k not in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")}
    probe = (
        "import importlib.util, os, sys\n"
        "spec = importlib.util.spec_from_file_location('lp', %r)\n"
        "lp = importlib.util.module_from_spec(spec); spec.loader.exec_module(lp)\n"
        "from lint_checks.build import patch_policy_links as m\n"
        "sys.dont_write_bytecode = False\n"
        "with lp.patched(ROOT=%r, BUILD=os.path.join(%r, 'build')):\n"
        "    m._policy_link_points_to_site_page()\n"
    ) % (os.path.join(HERE, "lint_patchers.py"), tmp, tmp)
    try:
        r = subprocess.run([sys.executable, "-c", probe], env=env, capture_output=True, text=True,
                           encoding="utf-8", timeout=120)
    except subprocess.TimeoutExpired:
        r = subprocess.CompletedProcess(probe, 124, "", "انقضت المهلة (120 ث)")
    cache = any(os.path.isdir(os.path.join(tmp, *d, "__pycache__"))
                for d in (("site", "sitegen"), ("build", "lib")))
report(r.returncode == 0 and not cache,
       "حارسُ الرابط لا يكتب __pycache__ في site/sitegen ولا build/lib ولو سُمح بالبايتكود",
       f"خرج {r.returncode}، و__pycache__ {'موجود' if cache else 'غائب'}، {r.stderr.strip()[-300:]!r}")

# ‏[URL-04 · L3-03] المرقِّعُ يقرأ urls.py من build/lib بجواره وحده: المنفِّذُ يشغّله من مكانه في المستودع.
# من build/ يُرقِّع ولا يترك ‏`__pycache__` في build/lib ولو سُمح بالبايتكود؛ ونسخةٌ خارجَه تسقط برسالتها
# ولا تمسّ ملفًّا — لا بحثَ في متغيّرٍ أو مجلّدٍ أبٍ يجعلها تعمل بعنوانٍ من غير مكانه. فالنسخةُ في
# ‏`<جذر>/.upstream` (‏`../build/lib` موجود) ومع `MIHRAB_URLS_LIB` مضبوطًا: لو عاد أيُّ البحثين لعملت.
with tempfile.TemporaryDirectory() as tmp:
    r_root = os.path.join(tmp, "r")
    lib = os.path.join(r_root, "build", "lib")
    os.makedirs(lib)
    shutil.copy(os.path.join(ROOT, "build", "lib", "urls.py"), lib)
    shutil.copy(os.path.join(ROOT, "urls.json"), r_root)
    in_repo = os.path.join(r_root, "build", "patch_policy_links.py")
    shutil.copy(os.path.join(ROOT, "build", "patch_policy_links.py"), in_repo)
    stray = os.path.join(r_root, ".upstream", "patch_policy_links.py")
    os.makedirs(os.path.dirname(stray))
    shutil.copy(in_repo, stray)

    def run_from(script, **extra):
        src = os.path.join(tmp, "src")
        shutil.rmtree(src, ignore_errors=True)
        for rel, text in clean.items():
            p = os.path.join(src, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write(text)
        # ولا راياتِ بايتكودٍ موروثة: حزامُ المُصابات يشغّل بلا بايتكود فيُخفي ما يُقاس هنا.
        env = {k: v for k, v in os.environ.items() if k not in ("PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX")}
        env.update(extra)
        rr = subprocess.run([sys.executable, script, src], env=env, capture_output=True, text=True,
                            encoding="utf-8", timeout=60)
        got = {}
        for rel in clean:
            with open(os.path.join(src, *rel.split("/")), encoding="utf-8", newline="") as f:
                got[rel] = f.read()
        return rr, got

    r1, got1 = run_from(in_repo)
    leak = os.path.isdir(os.path.join(lib, "__pycache__"))
    r2, got2 = run_from(stray, MIHRAB_URLS_LIB=lib)
report(r1.returncode == 0 and got1 == done and not leak,
       "من build/ في المستودع: تقرأ urls.json عبر build/lib بجوارها وتُرقِّع بالرابط، بلا __pycache__",
       f"خرج {r1.returncode}، و__pycache__ {'موجود' if leak else 'غائب'}، {r1.stderr.strip()[-200:]!r}")
report(r2.returncode != 0 and got2 == clean and "build/lib/urls.py" in r2.stderr,
       "نسخةٌ خارجَ build/ (في .upstream، ومع MIHRAB_URLS_LIB): تسقط برسالتها ولا تمسّ ملفًّا",
       f"خرج {r2.returncode}، {r2.stderr.strip()[-200:]!r}")

TOTAL = 11
if ran != TOTAL:
    print(f"  ❌ شُغِّلت {ran} حالةً لا {TOTAL} — حالةٌ سقطت من الجدول")
    bad += 1
print(f"─── {ran - bad}/{TOTAL} ───")
sys.exit(1 if bad else 0)
