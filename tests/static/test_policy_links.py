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
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
spec = importlib.util.spec_from_file_location("_policy_links", os.path.join(ROOT, "build", "patch_policy_links.py"))
pl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pl)

JSONC, TS = pl.FILES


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
done = {rel: body(pl.LINK, pl.COUNT[rel]) for rel in pl.FILES}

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

partial = dict(done, **{TS: body(pl.LINK, pl.COUNT[TS] - 1)})
code, out, err = run(partial)
report(code == 1 and out[TS] == partial[TS] and "وقع 0 مرّةً" in err,
       "رابطُ محراب بأقلَّ من عدده ولا رابطَ منبع: يُفشِل لا يُتخطّى", f"خرج {code}، والرسالة {err!r}")

# ‏[GEN-01] حارسُ الرابط في lint_patchers.py يستورد `sitegen`، واستيرادٌ يكتب `__pycache__` في
# `site/sitegen` يُحمِّر حارسَ الموقع الذي يليه في الفحص السريع على ويندوز. وحزامُ المُصابات
# يشغّل الحرّاسَ بلا بايتكود أصلًا، فلا يرى ذلك: يُقاس هنا في عمليّةٍ ببيئةٍ نظيفةٍ منه، على
# نسخةٍ مؤقّتةٍ لما يقرؤه الحارس، فلا تُمَسّ شجرةُ الموقع.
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
        "lp.ROOT, lp.BUILD = %r, os.path.join(%r, 'build')\n"
        "lp._policy_link_points_to_site_page()\n"
    ) % (os.path.join(HERE, "lint_patchers.py"), tmp, tmp)
    try:
        r = subprocess.run([sys.executable, "-c", probe], env=env, capture_output=True, text=True,
                           encoding="utf-8", timeout=120)
    except subprocess.TimeoutExpired:
        r = subprocess.CompletedProcess(probe, 124, "", "انقضت المهلة (120 ث)")
    cache = os.path.isdir(os.path.join(tmp, "site", "sitegen", "__pycache__"))
report(r.returncode == 0 and not cache,
       "حارسُ الرابط لا يكتب __pycache__ في site/sitegen ولو سُمح بالبايتكود",
       f"خرج {r.returncode}، و__pycache__ {'موجود' if cache else 'غائب'}، {r.stderr.strip()[-300:]!r}")

TOTAL = 8
if ran != TOTAL:
    print(f"  ❌ شُغِّلت {ran} حالةً لا {TOTAL} — حالةٌ سقطت من الجدول")
    bad += 1
print(f"─── {ran - bad}/{TOTAL} ───")
sys.exit(1 if bad else 0)
