# -*- coding: utf-8 -*-
"""[BR-05] ‏`patch_policy_links.py` على ما لا يقيسه L1: المرساةُ مرّتين، وغيابُها.

L1 (‏check_anchors.py) يقيس المسارَ السعيد على لقطة المنبع: يُطبَّق مرّةً، والثانيةُ لا تغيّر،
والنهاياتُ تبقى. أمّا الفرعان اللذان يمنعان ترقيعَ موضعٍ لم يُقرأ فلا يبلغهما: مرساةٌ تقع
مرّتين (لو أضاف المنبعُ الجملةَ إلى وصفٍ ثانٍ) يجب أن تُفشِل، وملفٌّ بلا مرساةٍ ولا أثرِ
ترقيعٍ يجب أن يُفشِل — لا أن يُتخطّى «مُرقَّعًا مسبقًا».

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

HEAD = ('"value": "Specify a list of extensions that are allowed to use. This helps maintain a secure '
        'and consistent development environment by restricting the use of unauthorized extensions.')
LINE = HEAD + pl.ANCHOR[:-1] + '"\n'          # كما في policyData.jsonc
DONE_LINE = HEAD + '"\n'

bad = ran = 0


def run(text):
    """⇒ (رمزُ الخروج، الناتج، stderr)."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "policyData.jsonc")
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        err = io.StringIO()
        old = sys.argv
        sys.argv = ["patch_policy_links.py", p]
        try:
            with contextlib.redirect_stderr(err), contextlib.redirect_stdout(io.StringIO()):
                code = pl.main()
        finally:
            sys.argv = old
        with open(p, encoding="utf-8", newline="") as f:
            return code, f.read(), err.getvalue()


def report(ok, label, detail):
    global bad, ran
    ran += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok else " — " + detail))
    bad += not ok


code, out, err = run("{\n" + LINE + "}\n")
report(code == 0 and out == "{\n" + DONE_LINE + "}\n", "المرساةُ مرّةً: تُحذَف الجملةُ وحدها",
       f"خرج {code}، والناتج {out!r}")

code, out, err = run("{\n" + DONE_LINE + "}\n")
report(code == 0 and out == "{\n" + DONE_LINE + "}\n", "مُرقَّعٌ سلفًا: يُتخطّى ولا يتغيّر",
       f"خرج {code}، والناتج {out!r}")

src = "{\n" + LINE + LINE + "}\n"
code, out, err = run(src)
report(code == 1 and out == src and "2 مرّةً" in err,
       "المرساةُ مرّتين: يُفشِل ولا يُرقَّع موضعٌ لم يُقرأ", f"خرج {code}، والرسالة {err!r}")

src = '{\n"value": "Something else entirely."\n}\n'
code, out, err = run(src)
report(code == 1 and out == src and "0 مرّةً" in err,
       "لا مرساةَ ولا أثرَ ترقيع: يُفشِل لا يُتخطّى", f"خرج {code}، والرسالة {err!r}")

TOTAL = 4
if ran != TOTAL:
    print(f"  ❌ شُغِّلت {ran} حالةً لا {TOTAL} — حالةٌ سقطت من الجدول")
    bad += 1
print(f"─── {ran - bad}/{TOTAL} ───")
sys.exit(1 if bad else 0)
