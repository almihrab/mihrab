# -*- coding: utf-8 -*-
"""إطارُ L0 بعد تقسيمه إلى lint_checks/ [TST-04]: ‏`patched()`، وكاشفُ الإسناد المباشر، وتسجيلُ الفحص.

‏`patched(ROOT=…)` هو الطريقُ الوحيد لاختبارٍ يبدّل اسمًا مشتركًا: الاسمُ نسخةٌ في كلّ وحدة، فالإسنادُ
المباشر يترك الدالّةَ المنقولة على الجذر الحقيقيّ ويخضرّ الاختبار بلا قياس. فيُقاس هنا:

  - يبدّل في نقطة الدخول و`_framework` ووحدةِ الموضوع معًا، وثابتًا تُعرِّفه وحدةُ موضوع، ويُفرغ ذاكرةَ urls.py؛
  - ويعيد كلَّ شيء: بعد الكتلة، وبعد استثناء، وفي وحدةٍ استُوردت داخلها، وما بُدِّل قبل اسمٍ مرفوض؛
  - بالمصدر لا بالهويّة: وحدةٌ تُعرِّف الاسمَ نفسَه أو تحمل `False` نفسَه لنفسها لا تُمسّ؛
  - ويرفض اسمًا لا وجود له، ونسخةً انجرفت عن مُعرِّفها (أُسنِدت مباشرةً).

ومعه كاشفُ `_patch_assignments` على صيغ الإسناد كلّها وعلى أيّ اسمٍ للوحدة، وأنّ تحميلًا ثانيًا
لنقطة الدخول في العمليّة نفسها يحمرّ بدلَ أن يشغّل فحوصَها مرّتين. وشجرةُ `lint_checks/` مرآةُ المستودع
بأيّ عمق (‏`_lint_tree` على شجرةٍ ومستودعٍ مؤقّتين)، وأسلوبُ الاستيراد (‏`_import_problems`)، واكتشافُ
الوحدات (‏`_discover`)، وموضعُ الفحص في سطر ‎❌‎ وفي `--where` (على مستودعٍ مؤقّت).

و`--jobs` بعمليّاتٍ حقيقيّةٍ ومزيَّفة: عمليّةٌ تموت قبل أن تستلم فحصَها، وموتُ الأب، وCtrl+C. ومعها عقدُ
التشغيل المتوازي داخل الفحص الواحد (‏`_in_parallel`) [TST-06].

    python tests/static/test_lint_framework.py
"""
import ast
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import random
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import types
from unittest import mock

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ENTRY = os.path.join(HERE, "lint_patchers.py")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lp = load("_lint_patchers", ENTRY)
_framework, product = sys.modules["lint_checks._framework"], sys.modules["lint_checks.product_overrides.product_json"]
# ‏يُحسب قبل أيّ تبديل: حالةٌ لا تُعيد `ROOT` لا تُسقط ما بعدها بمسارٍ غائب.
ANCHORS = os.path.join(lp.ROOT, "tests", "meta", "mutant_anchors.py")
SPEC_PY = os.path.join(lp.ROOT, "tests", "meta", "mutants_spec.py")
MIGRATE_PY = os.path.join(lp.ROOT, "tests", "meta", "migrate_mutants.py")
_in_parallel, _l0_jobs = (getattr(sys.modules["lint_checks._parallel"], n) for n in ("_in_parallel", "_l0_jobs"))
SPEC_MJS = os.path.join(lp.ROOT, "tests", "meta", "mutants_spec.mjs")


def _in_parallel_contract():
    """عقدُ `lint_checks/_parallel.py` [TST-06]: هنا لا في L0، فتُقاس طفراتُه بهذا الاختبار وحده."""
    # الأبطأُ أوّلًا: لو جُمعت النتائجُ بترتيب الانتهاء لانقلبت.
    calls = [lambda i=i: (time.sleep(0.05 * (3 - i)), i, threading.get_ident())[1:] for i in range(4)]
    for jobs, threads in (("4", True), ("1", False)):
        with mock.patch.dict(os.environ, {"MIHRAB_L0_JOBS": jobs}):
            out = _in_parallel(calls)
        assert [i for i, _t in out] == [0, 1, 2, 3], f"MIHRAB_L0_JOBS={jobs}: النتائجُ بغير ترتيب النداءات: {out}"
        on_main = {t for _i, t in out} == {threading.get_ident()}
        assert on_main != threads, f"MIHRAB_L0_JOBS={jobs}: {'لم يُوزَّع على خيوط' if threads else 'لم يبقَ متتاليًا'}"
    # ‏وتجري **معًا** لا على خيطٍ عاملٍ واحدٍ بعد الآخر: أربعةٌ ينتظرون حاجزًا لا يُعبَر إلّا بهم جميعًا.
    gate = threading.Barrier(4, timeout=10)
    with mock.patch.dict(os.environ, {"MIHRAB_L0_JOBS": "4"}):
        try:
            _in_parallel([gate.wait] * 4)
        except threading.BrokenBarrierError:
            raise AssertionError("MIHRAB_L0_JOBS=4: النداءاتُ لم تجرِ معًا — التوازي معطَّلٌ بصمت")

    def boom():
        raise AssertionError("خطأُ الخيط")
    for jobs in ("4", "1"):  # من خيطٍ عاملٍ عبر result()، ومن المسار المتتالي
        with mock.patch.dict(os.environ, {"MIHRAB_L0_JOBS": jobs}):
            try:
                _in_parallel([lambda: 1, boom])
                raise RuntimeError(f"MIHRAB_L0_JOBS={jobs}: _in_parallel ابتلع استثناءَ خيط")
            except AssertionError as e:
                assert "خطأُ الخيط" in str(e), f"MIHRAB_L0_JOBS={jobs}: _in_parallel غيّر استثناءَ الخيط: {e}"
    for bad in ("0", "x", "-2", "²"):
        with mock.patch.dict(os.environ, {"MIHRAB_L0_JOBS": bad}):
            try:
                _l0_jobs()
                raise RuntimeError(f"MIHRAB_L0_JOBS={bad!r} قُبل")
            except AssertionError as e:
                assert "يُنتظَر عددٌ موجب" in str(e), e
    with mock.patch.dict(os.environ, {"MIHRAB_L0_JOBS": ""}):
        assert 1 <= _l0_jobs() <= 4, "الافتراضُ خارج 1..4"


# ‏فحوصٌ مصطنعةٌ في ملفٍّ يُشغَّل بـ`--jobs`: كلُّ عمليّةٍ تستورده من جديد (‏spawn) فتراها كلُّها. ‏`لقاء` فحصان ينتظر كلٌّ
# منهما ملفَّ الآخر: لا ينجحان إلّا معًا. والاسمُ الأوّلُ في السطر يختار المجموعة [TST-04].
JOBS_FX = '''
import os, sys, time
sys.path.insert(0, {static!r})
import lint_patchers as lp
here = os.path.dirname(os.path.abspath(__file__))
lp.WITNESS_ROOTS.append(here)
lp._checks[:] = []
lp._upstream_skips[:] = []
lp.ASSERT_FREE_WAIVERS.clear()


def meet(mine, other):
    open(os.path.join(here, mine), "w").close()
    end = time.monotonic() + 60
    while not os.path.exists(os.path.join(here, other)) and time.monotonic() < end:
        time.sleep(0.02)
    assert os.path.exists(os.path.join(here, other)), "وحدَه"


def slow_silent():
    end = time.monotonic() + 60
    while not os.path.exists(os.path.join(here, "z")) and time.monotonic() < end:
        time.sleep(0.02)
    time.sleep(2)   # ‏لتسبقه خلاصةُ العمليّة الأخرى ولو على جهازٍ مزدحم


def good():
    print("طُبع في الفحص")
    assert True


def bad():
    assert False, "سببُ الفشل"


def skip():
    lp._upstream_skips.append("ملفٌّ في المنبع")
    assert True


kind = os.environ["FX_JOBS"]
fx = {{"mix": [("لقاء أ", lambda: meet("a", "b")), ("لقاء ب", lambda: meet("b", "a")), ("سليم", good), ("فاشل", bad),
              ("صامت", lambda: 1), ("متخطٍّ", skip), ("معفًى مشهود", good)],
      "die": [("يموت", lambda: os._exit(3)), ("سليم ١", good), ("سليم ٢", good)],
      "alldie": [("يموت ١", lambda: os._exit(3)), ("يموت ٢", lambda: os._exit(3)), ("لا يُبلَغ", good)],
      "late": [("سليم ١", good), ("سليم ٢", good)],
      "order": [("صامت ١", slow_silent), ("صامت ٢", lambda: open(os.path.join(here, "z"), "w").close())]}}[kind]
if kind == "late":   # ‏تموت بعد فحوصها وقبل أن تردّ خلاصتَها
    real = lp._execute
    lp._execute = lambda order: (real(order), os._exit(3))
if kind == "mix":
    lp.ASSERT_FREE_WAIVERS["معفًى مشهود"] = "سبب"
for name, fn in fx:
    lp.check(name)(fn)
if __name__ == "__main__":
    sys.exit(lp._run(sys.argv[1:]))
'''


def jobs_runs(runs):
    """يشغّل `JOBS_FX` لكلّ (مجموعة، وسائط) معًا، كلٌّ في مجلّده ⇒ ‏[(رمزُ الخروج، ما طُبع)] بترتيبها."""
    with tempfile.TemporaryDirectory() as tmp:
        procs = []
        for i, (kind, argv) in enumerate(runs):
            d = os.path.join(tmp, str(i))
            os.makedirs(d)
            script = os.path.join(d, "fx_jobs.py")
            with open(script, "w", encoding="utf-8") as f:
                f.write(JOBS_FX.format(static=HERE))
            procs.append(subprocess.Popen([sys.executable, script, *argv], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                          env={**os.environ, "FX_JOBS": kind, "PYTHONIOENCODING": "utf-8"}))
        try:
            return [(p.returncode, out.decode("utf-8").replace("\r\n", "\n")) for p, (out, _e) in [(p, p.communicate(timeout=180)) for p in procs]]
        finally:
            for p in procs:
                p.kill()


class DeadConn:
    """طرفُ أنبوبٍ ماتت العمليّةُ التي على طرفه الآخر: الإرسالُ إليه والاستقبالُ منه يرميان ما أُعطي."""

    def __init__(self, err, heard=None):
        self.err, self.heard = err, heard or err

    def send(self, _x):
        raise self.err

    def recv(self):
        raise self.heard

    def close(self):
        pass


def dead_before_give(heard):
    """‏`_execute_jobs` بعمليّةٍ ماتت قبل الإرسال إليها، والاستقبالُ منها يرمي `heard` (يختلف بالمنصّة) ⇒ (عددُ الفاشل،
    أيُسمّى كلٌّ بسببه؟). مزيَّفةٌ: التوقيتُ الحقيقيّ لا يُضمَن."""
    ctx = mock.Mock()
    ctx.Pipe.side_effect = lambda: (DeadConn(BrokenPipeError(), heard), DeadConn(EOFError()))
    out, names = io.StringIO(), [n for n, _ in lp._checks[:2]]
    with mock.patch.object(lp.multiprocessing, "get_context", return_value=ctx), \
            mock.patch.object(lp.connection, "wait", side_effect=list), contextlib.redirect_stdout(out):
        try:
            failed = lp._execute_jobs([(n, None) for n in names], 1)[0]
        except (EOFError, OSError) as e:
            return type(e).__name__, False
    text = out.getvalue()
    return failed, (0 <= text.find(names[0]) < text.find("ماتت عمليّتُه") < text.find(names[1]) < text.find("لم يُشغَّل"))


def worker_escapes(err):
    """أيخرج من العمليّة العاملة ما رماه الأنبوب؟ خروجُه أثرُ مكدّسٍ يُطبع لكلّ عمليّةٍ فوق ما يقرؤه المطوّر."""
    try:
        lp._worker(DeadConn(err))
    except BaseException:  # noqa: BLE001  (‏KeyboardInterrupt ليس Exception)
        return True
    return False


class Cases(list):
    """كلُّ حالةٍ تُطبع حين تُقاس: انهيارٌ بعدها لا يُخفي ما سبقه من ❌."""

    def append(self, item):
        what, ok = item
        print(("  ✅ " if ok else "  ❌ ") + what, flush=True)
        super().append(item)


def raises(fn, needle):
    try:
        fn()
    except AssertionError as e:
        return needle in str(e)
    return False


def fake_module(tmp, name, source):
    """وحدةٌ في `lint_checks.*` من ملفٍّ مؤقّت (‏`patched` يقرأ مصدرَها ليعرف ما تستورده)."""
    path = os.path.join(tmp, name.rsplit(".", 1)[1] + ".py")
    with open(path, "w", encoding="utf-8") as f:
        f.write(source)
    mod = load(name, path)
    sys.modules[name] = mod
    return mod


def main():
    real, real_req, real_must = _framework.ROOT, _framework.REQUIRE_UPSTREAM, product.MUST_DECLARE_URLS
    cases = Cases()
    with tempfile.TemporaryDirectory() as tmp:
        fresh = os.path.join(tmp, "جذر")  # ‏جذرٌ لا `.upstream` فيه ولا urls.py
        os.makedirs(fresh)
        own = fake_module(tmp, "lint_checks._own_case", "ROOT = 'لي'\nREQUIRE_UPSTREAM = False\n")
        _framework._urls_mod()  # ‏مخزونٌ قبل الكتلة: يجب أن يُفرَغ فيها ويعود بعدها
        cached = _framework._URLS_MOD
        try:
            with lp.patched(ROOT=fresh, REQUIRE_UPSTREAM=True):
                cases.append(("يبدّل ROOT في نقطة الدخول والإطار ووحدةِ الموضوع معًا",
                              lp.ROOT == _framework.ROOT == product.ROOT == fresh))
                cases.append(("ودالّةُ الإطار تقرأ المبدَّل (‏`_upstream` تحت الجذر المؤقّت)",
                              raises(lambda: _framework._upstream("patches", "x"), "والمنبعُ مطلوب")))
                cases.append(("ويُفرغ ذاكرةَ urls.py فتُقرأ من الجذر المبدَّل", _framework._URLS_MOD is None))
                cases.append(("لا يمسّ وحدةً تُعرِّف ROOT وتحمل False لنفسها (المصدرُ لا الهويّة)",
                              own.ROOT == "لي" and own.REQUIRE_UPSTREAM is False))
                late = fake_module(tmp, "lint_checks._late_case", "from lint_checks._framework import ROOT\n")
                cases.append(("وحدةٌ تُستورَد داخل الكتلة تأخذ المبدَّل", late.ROOT == fresh))
        finally:
            del sys.modules["lint_checks._own_case"]
        cases.append(("يعيد الأسماءَ بعد الكتلة إلى أصلها",
                      lp.ROOT == _framework.ROOT == product.ROOT == real
                      and _framework.REQUIRE_UPSTREAM is lp.REQUIRE_UPSTREAM is real_req))
        cases.append(("ويعيد ذاكرةَ urls.py كما كانت", _framework._URLS_MOD is cached))
        cases.append(("ويعيد الوحدةَ التي استُوردت داخل الكتلة", late.ROOT == real))
        cases.append(("ولا يمسّ الوحدةَ التي تُعرِّف ROOT لنفسها بعد الكتلة", own.ROOT == "لي"))
        del sys.modules["lint_checks._late_case"]

        try:
            with lp.patched(ROOT=fresh):
                raise KeyError("x")
        except KeyError:
            pass
        cases.append(("ويعيدها ولو رُمي استثناءٌ داخل الكتلة", _framework.ROOT == product.ROOT == real))

        with lp.patched(MUST_DECLARE_URLS={}):
            in_product = product.MUST_DECLARE_URLS == {}
        cases.append(("يبدّل ثابتًا تُعرِّفه وحدةُ موضوع، ويعيده",
                      in_product and product.MUST_DECLARE_URLS is real_must))

        cases.append(("يرفض اسمًا لا وجود له (لا تبديلَ لا يفعل شيئًا)",
                      raises(lambda: lp.patched(ROOT=fresh, R00T=fresh).__enter__(), "R00T")))
        cases.append(("وما بُدِّل قبل الاسم المرفوض يعود", _framework.ROOT == product.ROOT == lp.ROOT == real))

        product.ROOT = "".join(list(real))  # ‏مساوٍ لا هو: نسخةٌ أُسنِدت مباشرةً
        try:
            cases.append(("نسخةٌ انجرفت عن مُعرِّفها تحمرّ (لا يُعرَف أيُّها يُقاس)",
                          raises(lambda: lp.patched(ROOT=fresh).__enter__(), "انجرفت")))
        finally:
            product.ROOT = real

    shared = lp._shared_names()
    forms = {
        "lp.ROOT = t": 1, "_framework.ROOT = t": 1, "L.ROOT = t": 1, "lp._framework.ROOT = t": 1,
        "(lp.ROOT, lp.BUILD) = a": 2, "lp.ROOT, x = a": 1, "[lp.ROOT] = a": 1, "lp.ROOT: str = t": 1,
        "lp.BUILD //= t": 1, "lp.ROOT **= t": 1, "vars(lp)['ROOT'] = t": 1, "lp.__dict__['ROOT'] = t": 1,
        "setattr(lp, 'ROOT', t)": 1, "setattr(lp, name, t)": 1, "del lp.ROOT": 1,
        "product.MUST_DECLARE_URLS = {}": 1, "p = '''lp.ROOT = %r\\n'''": 1,
        "mock.patch.object(lp, 'ROOT', t)": 1, "object.__setattr__(lp, 'ROOT', t)": 1,
        "lp.__setattr__('ROOT', t)": 1, "vars(lp).update(ROOT=t)": 1, "mock.patch.dict(vars(lp), ROOT=t)": 1,
        "lp._checks[:] = a": 0, "lp.patched(ROOT=t)": 0, "x = lp.ROOT": 0, "# lp.ROOT = t": 0,
        "if lp.ROOT == t: pass": 0, "lp.open = deny": 0,
        # ‏ما لا يُسنِد قيمةً مشتركة: كلمةٌ مفتاحيّةٌ في نداءٍ داخل نصّ، ودالّةٌ أو اسمٌ شائع، وسلسلةُ توثيق.
        "p = 'lp._json_valid(root=t)'": 0, "p = 'f(lp.ROOT, root=t)'": 0, "cfg.check = 1": 0,
        "env = dict(os.environ, BUILD='1')": 0,
        # ‏قالبٌ لا يُعرَب (فيه `%r`) يُقرأ أسطرًا: الكلمةُ المفتاحيّةُ في نداءٍ ليست هدفَ إسناد.
        "p = 'f(lp.ROOT, root=%r'": 0, "p = 'lp._json_valid(root=%r'": 0,
        # ‏دالّةٌ خاصّةٌ تُستبدل، ونصٌّ يُعرَب شيفرةً، ومسارٌ نصّيٌّ إلى اسمٍ مشترك.
        "lp._json_valid = f": 1, "lp._product = f": 1, "p = 'x=1; lp.ROOT = 2'": 1,
        "p = 'if 1: lp.ROOT = 2'": 1, "p = '(lp.ROOT, lp.BUILD) = 1, 2'": 2,
        "mock.patch('lint_checks._framework.ROOT', v)": 1,
        "for lp.ROOT in a: pass": 1, "with c() as lp.ROOT: pass": 1, "with c() as (x, lp.BUILD): pass": 1,
        "for x in a: pass": 0, "with c() as x: pass": 0,
        "x = [0 for lp.ROOT in a]": 1, "x = {y for y in a}": 0,
        'def f():\n    """lp.ROOT = t"""': 0,
    }
    miss = [src for src, n in forms.items() if len(lp._patch_assignments(src, shared)) != n]
    cases.append((f"كاشفُ الإسناد على {len(forms)} صيغة (أيُّ اسمٍ للوحدة، والصفوف، والنصوص، لا التعليق)",
                  not miss))

    # ‏`tests/meta/mutant_anchors.py` على سجلٍّ مصنوع: وسمٌ مفرد يمرّ، والغائبُ والمكرَّرُ والملفُّ الغائبُ تُعدّ.
    anchors_mod = load("_mutant_anchors", ANCHORS)

    def write_spec(root, muts):
        """سجلٌّ مصنوعٌ بشكله [TST-05]: ‏`_meta.json` وملفُّ حارسٍ واحد (‏`g.py`) إن وُجدت مُصابات."""
        d = os.path.join(root, "tests", "meta", "mutants")
        os.makedirs(d)
        with open(os.path.join(d, "_meta.json"), "w", encoding="utf-8") as f:
            f.write("{}")
        if muts:
            with open(os.path.join(d, "g.py.json"), "w", encoding="utf-8") as f:
                f.write(json.dumps(sorted(muts, key=lambda m: (m["file"], m["id"]))))

    def anchors(entries):
        with tempfile.TemporaryDirectory() as root:
            write_spec(root, [dict(id=i, guardFile="g.py", file=fl, old=o) for i, fl, o in entries])
            with open(os.path.join(root, "a.txt"), "w", encoding="utf-8") as f:
                f.write("مرّة\nمكرَّر مكرَّر\n")
            bad, seen, _ = anchors_mod.problems(root)
            return " ".join(bad), seen
    ok_one = anchors([("m-ok", "a.txt", "مرّة"), ("m-up", ".upstream/x.txt", "x")])
    bad, seen = anchors([("m-ok", "a.txt", "مرّة"), ("m-gone", "a.txt", "زال"),
                         ("m-twice", "a.txt", "مكرَّر"), ("m-nofile", "b.txt", "x")])
    cases.append(("سجلُّ الطفرات: وسمٌ مفردٌ يمرّ، والغائبُ والمكرَّرُ والملفُّ الغائبُ تُعدّ بأسمائها",
                  ok_one == ("", 1) and seen == 4 and "m-ok" not in bad
                  and all(i in bad for i in ("m-gone", "m-twice", "m-nofile"))))
    with tempfile.TemporaryDirectory() as root:
        write_spec(root, [])
        anchors_mod.ROOT = root
        with contextlib.redirect_stdout(io.StringIO()):
            empty_rc = anchors_mod.main()
    cases.append(("وسجلٌّ لا طفرةَ فيه يُفشِل السكربتَ (لا يُقرأ كما يُظنّ)", empty_rc == 1))

    # ‏سجلُّ المُصابات [TST-05]: كلُّ رفضٍ حالةٌ باسمه، في المحمِّلَين (بايثون وnode) — فالمُصابُ على سطرٍ
    # بعينه يحمرّ باسمه لا تحت حالةٍ تجمع خمسة شروط.
    spec_mod = load("_mutants_spec_case", SPEC_PY)
    m = lambda i, g="g.py", fl="a.txt": dict(id=i, guardFile=g, file=fl)
    js = lambda *ms: json.dumps(list(ms))

    def make_tree(root, files, meta="{}", extra=None):
        """‏`files` تحت `tests/meta/mutants/`، و`extra` ‏{مسارٌ من الجذر: نصّ} خارجه."""
        d = os.path.join(root, "tests", "meta", "mutants")
        os.makedirs(d, exist_ok=True)
        inside = {os.path.join(d, rel): t for rel, t in
                  (({} if meta is None else {"_meta.json": meta}) | files).items()}
        outside = {os.path.join(root, *r.split("/")): t for r, t in (extra or {}).items()}
        for full, text in (inside | outside).items():
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8") as f:
                f.write(text)
        return d

    def tree_files(d):
        """⇒ الملفّاتُ تحت `d`، والمجلّداتُ الفارغةُ بـ`/` في آخرها (بقايا لا يراها git)."""
        return sorted([os.path.relpath(os.path.join(b, n), d).replace(os.sep, "/")
                       for b, _, ns in os.walk(d) for n in ns]
                      + [os.path.relpath(b, d).replace(os.sep, "/") + "/"
                         for b, ds, ns in os.walk(d) if b != d and not ds and not ns])

    def py_load(files, meta="{}", extra=None):
        """⇒ (نصُّ الرفض أو ""، [المعرّفات])."""
        with tempfile.TemporaryDirectory() as root:
            make_tree(root, files, meta, extra)
            try:
                return "", [x["id"] for x in spec_mod.load(root)["mutants"]]
            except spec_mod.SpecError as e:
                return str(e), []

    node = shutil.which("node")

    def node_load(files, meta="{}", extra=None):
        with tempfile.TemporaryDirectory() as root:
            make_tree(root, files, meta, extra)
            code = ("import(process.argv[1]).then(m => { try { console.log(JSON.stringify({ok: "
                    "m.loadSpec(process.argv[2]).mutants.map(x => x.id)})); } catch (e) { "
                    "console.log(JSON.stringify({err: e.message})); } })")
            r = subprocess.run([node, "-e", code, pathlib.Path(SPEC_MJS).as_uri(), root],
                               capture_output=True, encoding="utf-8")
            out = json.loads(r.stdout or '{"err": "node: لا خرج — ' + r.stderr[-200:].replace('"', "'") + '"}')
            return out.get("err", ""), out.get("ok", [])

    good = {"g.py.json": js(m("a"), m("b") | {"platform": "linux"}), "t/h.py.json": js(m("a2", "t/h.py"))}
    legacy = {"tests/meta/mutants.json": '{"mutants": []}'}
    plan = {"tests/meta/.mutants-fixing/plan.json": '{"write": [], "remove": []}'}
    rejects = [  # (الاسم، الملفّات، _meta، ملفّاتٌ خارجه، نصٌّ في الرفض، أيقيسه node)
        ("المكرَّر", {"g.py.json": js(m("a")), "t/h.py.json": js(m("a", "t/h.py"))}, "{}", None, "مكرَّر", True),
        ("المكانَ الخطأ", {"g.py.json": js(m("a"), m("b", "t/h.py"))}, "{}", None, "مكانُه", True),
        ("غيرَ المرتَّب", {"g.py.json": js(m("b"), m("a"))}, "{}", None, "غيرُ مرتَّب", False),
        ("الفارغ", {"g.py.json": "[]"}, "{}", None, "غيرَ فارغة", True),
        ("ما ليس ‎.json‎", {"g.py.json": js(m("a")), "g.py.json.orig": "x"}, "{}", None, "بقايا تعارض", True),
        ("`mutants` في _meta.json", {"g.py.json": js(m("a"))}, '{"mutants": []}', None, "`mutants`", True),
        ("غيابَ _meta.json", {"g.py.json": js(m("a"))}, None, None, "لا tests/meta/mutants/_meta.json", True),
        ("JSON التالف باسم ملفّه", {"g.py.json": "[{"}, "{}", None, "g.py.json: لا يُقرأ JSON", True),
        ("‏NaN (ليس JSON)", {"g.py.json": '[{"id": NaN, "guardFile": "g.py", "file": "a"}]'}, "{}", None,
         "g.py.json: لا يُقرأ JSON", True),
        ("مُصابًا بلا `id`", {"g.py.json": json.dumps([{"guardFile": "g.py", "file": "a"}])}, "{}", None,
         "بلا `id`", True),
        ("الملفَّ القديمَ ويسمّي الترحيل", {"g.py.json": js(m("a"))}, "{}", legacy, "migrate_mutants.py --branch", True),
        ("خطّةَ `--fix` لم تتمّ", {"g.py.json": js(m("a"))}, "{}", plan, "انقطع وهو ينقل", True),
        ("مفتاحًا مجهولًا (‏platfrom)", {"g.py.json": js(m("a") | {"platfrom": "linux"})}, "{}", None,
         "مفتاحٌ مجهول platfrom", True),
        ("مُصابًا لا يغيّر شيئًا [T926]", {"g.py.json": js(m("a") | {"old": "x", "new": "x"})}, "{}", None, "لا يزرع شيئًا", True),
        ("منصّةً غيرَ linux", {"g.py.json": js(m("a") | {"platform": "win32"})}, "{}", None,
         "لا يُقبَل إلّا linux", True),
        ("منصّةً قائمةً لا نصًّا", {"g.py.json": js(m("a") | {"platform": ["linux"]})}, "{}", None,
         "لا يُقبَل إلّا linux", True),
    ]
    py_ok = py_load(good)
    # والمفاتيحُ والمنصّاتُ نفسُها في المحمِّلَين [T196]: مفتاحٌ يُضاف لأحدهما يرفضه الآخر.
    mjs_text = open(SPEC_MJS, encoding="utf-8").read()
    mjs_set = lambda name: set(re.findall(r'"([^"]+)"', (re.search(rf"export const {name} = new Set\(\[([^\]]*)\]\)", mjs_text) or [None, ""])[1]))
    cases.append(("‏KEYS وPLATFORMS واحدةٌ في المحمِّلَين [T196]",
                  mjs_set("KEYS") == spec_mod.KEYS and mjs_set("PLATFORMS") == spec_mod.PLATFORMS))
    cases.append(("محمِّلُ بايثون يقبل السجلَّ السليم", py_ok == ("", ["a", "b", "a2"])))
    for name, files, meta, extra, needle, _n in rejects:
        err, _ids = py_load(files, meta, extra)
        cases.append((f"محمِّلُ بايثون يرفض {name}", needle in err))
    if node:
        cases.append(("محمِّلُ node يقبل السليمَ بمعرّفات بايثون وترتيبها", node_load(good) == py_ok))
        for name, files, meta, extra, needle, measured in rejects:
            if measured:
                err, _ids = node_load(files, meta, extra)
                cases.append((f"محمِّلُ node يرفض {name}", needle in err))
    else:
        cases.append(("محمِّلُ node يُقاس (‏node مفقود في PATH)", False))

    # ‏`--fix`: ينقل ويرتّب؛ يحذف ما أفرغه النقلُ ومجلّداتِه؛ ويرفض ما لا يفهمه بلا لمس.
    def fix_run(files, interrupt_at=None):
        """⇒ (نصُّ الرفض، الملفّاتُ بعده، المعرّفاتُ بعد الإتمام، رفضُ المحمِّل بعده، رفضُه بين الانقطاع
        والإتمام). ‏`interrupt_at`: رقمُ نداء `os.replace` الذي ينقطع عنده `fix` (انقطاعٌ مُحاكًى)، ثمّ يُعاد."""
        with tempfile.TemporaryDirectory() as root:
            d = make_tree(root, files)
            err, real, calls = "", os.replace, [0]

            def flaky(a, b):
                calls[0] += 1
                if calls[0] == interrupt_at:
                    raise OSError("انقطاعٌ مُحاكًى")
                real(a, b)
            try:
                with mock.patch.object(spec_mod.os, "replace", flaky):
                    spec_mod.fix(root)
            except (spec_mod.SpecError, OSError) as e:
                err = str(e)
            mid = ""
            if interrupt_at:
                try:
                    spec_mod.load(root)
                except spec_mod.SpecError as e:
                    mid = str(e)
            after, ids = "", set()
            try:
                if interrupt_at:
                    spec_mod.fix(root)
                ids = {x["id"] for x in spec_mod.load(root)["mutants"]}
            except spec_mod.SpecError as e:
                after = str(e)
            return err, tree_files(d), ids, after, mid
    err, left, _ids, after, _m = fix_run({"g.py.json": js(m("b"), m("a"), m("c", "t/h.py"))})
    cases.append(("‏`--fix` ينقل المُصابَ إلى ملفّ حارسه ويرتّب",
                  err == "" and after == "" and left == ["_meta.json", "g.py.json", "t/h.py.json"]))
    err, left, _ids, after, _m = fix_run({"x/y/z.py.json": js(m("a"))})
    cases.append(("‏`--fix` يحذف ملفًّا أفرغه النقلُ ومجلّداتِه الفارغة",
                  err == "" and after == "" and left == ["_meta.json", "g.py.json"]))
    err, left, _ids, _a, _m = fix_run({"g.py.json": '{"mutants": []}', "h.py.json": js(m("a", "h.py"))})
    cases.append(("‏`--fix` يرفض ملفًّا ليس مصفوفةً ولا يحذفه",
                  "ليس مصفوفةَ مُصابات" in err and left == ["_meta.json", "g.py.json", "h.py.json"]))
    err, left, _ids, _a, _m = fix_run({"g.py.json": js(m("a", os.pardir + "/x.py"))})
    cases.append(("‏`--fix` يرفض `guardFile` يخرج من المجلّد ولا يكتب شيئًا",
                  "غيرِ صالح" in err and left == ["_meta.json", "g.py.json"]))
    err, _l, _ids, _a, _m = fix_run({"g.py.json": js(m("a"), dict(m("b"), guardFile="G.py"))})
    cases.append(("‏`--fix` يرفض حارسَين يختلفان بحالة الأحرف وحدها (ملفٌّ واحدٌ على ويندوز)", "حالة الأحرف" in err))
    err, _l, _ids, _a, _m = fix_run({"g.py.json": js(m("a")), "h.py.json": js(dict(m("a"), file="b.txt"))})
    cases.append(("‏`--fix` يرفض معرّفًا مكرَّرًا بمحتويين مختلفين ولا يختار بينهما", "بمحتويين مختلفين" in err))
    for label, g in (("بفاصل ويندوز", "a\\b.py"), ("بحرف قرص", "c:/x.py"), ("بجزءٍ هو `.`", "./x.py"),
                     ("بجزءٍ فارغ", "a//b.py"), ("اسمُه `_meta`", "_meta")):
        cases.append((f"‏`--fix` يرفض `guardFile` {label}",
                      "غيرِ صالح" in fix_run({"g.py.json": js(m("a", g))})[0]))
    err, left, _ids, _a, _m = fix_run({"g.py.json": js(m("a", "G.py"))})
    cases.append(("‏`--fix` يرفض حارسًا يختلف عن ملفّه القائم بحالة الأحرف وحدها ولا يلمسه (ويندوز: يحذفه)",
                  "حالة الأحرف" in err and left == ["_meta.json", "g.py.json"]))
    # تبادلُ مُصابَين بين ملفّين قائمين: لا ترتيبَ للاستبدال يحفظهما، فالخطّةُ تُتمّ ما انقطع. ‏3 نداءات:
    # الخطّة، ثمّ الملفّان.
    swap = {"a.py.json": js(m("x", "b.py")), "b.py.json": js(m("y", "a.py"))}
    runs = [fix_run(swap, interrupt_at=k) for k in (1, 2, 3)]
    cases.append(("انقطاعُ `--fix` في أيّ نداءٍ لا يُفقد مُصابًا، والتشغيلُ التالي يُتمّه",
                  all("انقطاعٌ مُحاكًى" in r[0] and r[2] == {"x", "y"} and r[3] == ""
                      and r[1] == ["_meta.json", "a.py.json", "b.py.json"] for r in runs)))
    # خطّةٌ باقيةٌ وملفٌّ تغيّر بعد الانقطاع (تعديلٌ، أو فرعٌ آخر): إتمامُها يمحوه، فيُرفض.
    with tempfile.TemporaryDirectory() as root:
        d = make_tree(root, swap)
        real, calls = os.replace, [0]

        def cut(a, b):
            calls[0] += 1
            if calls[0] == 2:
                raise OSError("انقطاعٌ مُحاكًى")
            real(a, b)
        try:
            with mock.patch.object(spec_mod.os, "replace", cut):
                spec_mod.fix(root)
        except OSError:
            pass
        edited = js(m("y", "a.py"), m("z", "a.py"))
        with open(os.path.join(d, "b.py.json"), "w", encoding="utf-8") as f:
            f.write(edited)
        try:
            spec_mod.fix(root)
            stale_err = ""
        except spec_mod.SpecError as e:
            stale_err = str(e)
        with open(os.path.join(d, "b.py.json"), encoding="utf-8") as f:
            kept = f.read() == edited
    cases.append(("وخطّةٌ باقيةٌ لا تُتَمّ فوق ملفٍّ تغيّر بعد الانقطاع، وتسمّيه",
                  "تغيّر بعده" in stale_err and "b.py.json" in stale_err and kept))
    cases.append(("والمحمِّلُ يرفض السجلَّ بين الانقطاع بعد الخطّة والإتمام",
                  "انقطع وهو ينقل" not in runs[0][4] and all("انقطع وهو ينقل" in r[4] for r in runs[1:])))

    # ‏`migrate_mutants.three_way`: ما غيّره الفرعُ وحده يُطبَّق؛ ما لم يلمسه يبقى كما في main (فلا يعود
    # ما حذفه main ولا يُلغى ما عدّله)؛ وما غيّره الطرفان بقيمتين مختلفتين تعارضٌ يبقى على قيمة main.
    mig = load("_migrate_mutants_case", MIGRATE_PY)
    base = {"keep": 1, "br-edit": 1, "br-del": 1, "main-del": 1, "main-edit": 1, "both": 1, "same": 1,
            "del-vs-edit": 1}
    branch = {"keep": 1, "br-edit": 2, "main-del": 1, "main-edit": 1, "both": 2, "same": 2,
              "del-vs-edit": 2, "new": 1, "new2": 1, "add-both": 1}
    main_now = {"keep": 1, "br-edit": 1, "br-del": 1, "main-edit": 9, "both": 3, "same": 2, "add-both": 7}
    out, conflicts, n = mig.three_way(base, branch, main_now)
    cases.append(("الترحيلُ الثلاثيّ: يطبّق إضافةَ الفرع وتعديلَه وحذفَه، ولا يُحيي ما حذفه main ولا يُلغي تعديلَه",
                  out == {"keep": 1, "br-edit": 2, "main-edit": 9, "both": 3, "same": 2, "new": 1, "new2": 1,
                          "add-both": 7}
                  and n == {"+": 2, "~": 1, "-": 1}))
    cases.append(("الترحيلُ الثلاثيّ يسمّي تعارضًا ما غيّره الطرفان، وتعديلَ ما حذفه main، وإضافتين مختلفتين",
                  conflicts == ["add-both", "both", "del-vs-edit"]))
    cases.append(("وما لم يغيّره الفرعُ ليس تعارضًا، ولو عدّله main أو حذفه",
                  not {"keep", "main-del", "main-edit"} & set(conflicts)))
    cases.append(("والتغييرُ المتطابقُ من الطرفين ليس تعارضًا", "same" not in conflicts and out.get("same") == 2))
    # قوائمُ `_meta.json` بالعنصر: بندٌ أضافه كلُّ طرفٍ في `uncovered*` ليس تعارضًا.
    out, conflicts, n = mig.merge_meta({"d": "x", "u": [1, 2]}, {"d": "x", "u": [2, 3], "new": 1},
                                       {"d": "y", "u": [1, 2, 4]})
    cases.append(("وقوائمُ _meta.json تُدمج بالعنصر: يُضاف ما أضافه الفرعُ ويُحذف ما حذفه ويبقى ما أضافه main",
                  out == {"d": "y", "u": [2, 4, 3], "new": 1} and list(out) == ["d", "u", "new"]
                  and conflicts == [] and n == {"+": 1, "~": 1, "-": 0}))
    g = lambda why, gf="g": {"guardFile": gf, "why": why}  # noqa: E731
    out1, c1, _n = mig.merge_meta({"u": [g("a"), g("k", "h")]}, {"u": [g("b"), g("k", "h")]},
                                  {"u": [g("a"), g("k", "h")]})
    out2, c2, _n = mig.merge_meta({"u": [g("a")]}, {"u": [g("b")]}, {"u": [g("c")]})
    cases.append(("وبنودُها بهويّتها لا بنصّها: تعديلُ الفرع يحلّ محلَّ البند، وتعديلُ الطرفين تعارضٌ تبقى فيه قيمةُ main",
                  out1["u"] == [g("b"), g("k", "h")] and c1 == []
                  and out2["u"] == [g("c")] and len(c2) == 1 and c2[0][1] == g("b")))

    # ‏`migrate_mutants.py` من أوّله إلى آخره في مستودعٍ مؤقّت: ‏`--split` ثمّ `--branch` عبر git merge-base.
    git_exe = shutil.which("git")
    # بلا `GIT_*` الموروثة: من خطّافِ git تشير `GIT_DIR`/`GIT_INDEX_FILE` إلى المستودع الحقيقيّ لا المؤقّت.
    git_env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}

    def git(root, *a):
        return subprocess.run([git_exe, "-c", "user.name=t", "-c", "user.email=t@example.invalid",
                               "-c", "commit.gpgsign=false", "-c", "core.autocrlf=false", *a],
                              cwd=root, env=git_env, capture_output=True, encoding="utf-8", check=True).stdout

    def migrate(root, *a):
        r = subprocess.run([sys.executable, os.path.join(root, "tests", "meta", "migrate_mutants.py"), *a],
                           cwd=root, env=git_env, capture_output=True, encoding="utf-8")
        return r.returncode, r.stdout + r.stderr

    def e2e(branch_edits_c):
        with tempfile.TemporaryDirectory() as root:
            meta_dir = os.path.join(root, "tests", "meta")
            os.makedirs(meta_dir)
            open(os.path.join(root, "upstream.json"), "w").write("{}")
            for src in (SPEC_PY, MIGRATE_PY):
                shutil.copy(src, meta_dir)
            legacy = os.path.join(meta_dir, "mutants.json")

            def put(muts):
                with open(legacy, "w", encoding="utf-8") as f:
                    f.write(json.dumps({"_description": "d", "mutants": muts}))
            A, B, C = m("A"), m("B", "t/h.py"), m("C")
            put([A, B, C])
            git(root, "init", "-q", "-b", "main")
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "base")
            git(root, "checkout", "-q", "-b", "feat")
            put([A, dict(B, file="b2"), dict(C, file="c-br") if branch_edits_c else C, m("D")])
            git(root, "commit", "-q", "-am", "feat")
            git(root, "checkout", "-q", "main")
            rc_split, out_split = migrate(root, "--split", "HEAD")
            g = os.path.join(meta_dir, "mutants", "g.py.json")
            arr = json.load(open(g, encoding="utf-8"))
            with open(g, "w", encoding="utf-8") as f:
                f.write(json.dumps([dict(x, file="c-main") if x["id"] == "C" else x for x in arr]))
            spec_mod.fix(root)
            git(root, "add", "-A")
            git(root, "commit", "-q", "-m", "split")
            git(root, "update-ref", "refs/remotes/origin/main", "main")
            git(root, "checkout", "-q", "-b", "feat-rebased")
            rc, out = migrate(root, "--branch", "feat")
            try:
                got = {x["id"]: x["file"] for x in spec_mod.load(root)["mutants"]}
            except spec_mod.SpecError as e:
                got = str(e)
            return rc_split, out_split, rc, out, got
    if git_exe:
        rc_split, out_split, rc, out, got = e2e(False)
        cases.append(("الترحيلُ في مستودعٍ مؤقّت: ‏`--split` يطابق المصدر، و`--branch` يأتي بما غيّره الفرعُ منذ "
                      "نقطة تفرّعه ويُبقي تعديلَ main",
                      rc_split == 0 and "مطابقةً للمصدر" in out_split and rc == 0 and "+1 ~1 −0" in out
                      and got == {"A": "a.txt", "B": "b2", "C": "c-main", "D": "a.txt"}))
        _rs, _os, rc, out, got = e2e(True)
        cases.append(("وتعديلُ الطرفين للمُصاب نفسه يبقى على قيمة main ويُطبَع بقيمة الفرع، ويُكتب ما سواه",
                      rc == 1 and "`C`" in out and '"c-br"' in out
                      and got == {"A": "a.txt", "B": "b2", "C": "c-main", "D": "a.txt"}))
    else:
        cases.append(("الترحيلُ يُقاس في مستودعٍ مؤقّت (‏git مفقود في PATH)", False))

    with tempfile.TemporaryDirectory() as tmp:
        # ‏متغيّرُ حلقةٍ في المستوى الأعلى تعريفٌ: `patched` يبدّله في وحدته.
        loop = fake_module(tmp, "lint_checks._loop_case", "for LOOPV in [1]:\n    pass\n")
        try:
            with lp.patched(LOOPV=2):
                in_loop = loop.LOOPV == 2
            cases.append(("متغيّرُ حلقةٍ في وحدةٍ يُبدَّل ويعود", in_loop and loop.LOOPV == 1))
        finally:
            del sys.modules["lint_checks._loop_case"]

        # ‏مساعدٌ (`_*.py`) يسجّل فحصًا: يحمرّ الفحصُ الموصول.
        fake_module(tmp, "lint_checks._helper_case",
                    "from lint_checks._framework import check\n\n\n@check('فحصُ مساعد')\ndef f():\n    pass\n")
        try:
            cases.append(("مساعدٌ يسجّل فحصًا يحمرّ (لا يكتشفه `_discover`)",
                          raises(lp._lint_checks_wired, "يسجّل فحوصًا")))
        finally:
            del sys.modules["lint_checks._helper_case"]
            lp._checks[:] = [c for c in lp._checks if c[0] != "فحصُ مساعد"]
            _framework._REGISTERED_AT.pop("فحصُ مساعد", None)

        # ‏مالكٌ في مجلّدٍ فرعيّ يستورده غيرُه بمساره المنقَّط: `patched` يبدّل الاثنين.
        nest = os.path.join(tmp, "nest")
        os.makedirs(nest)
        owner = fake_module(nest, "lint_checks.build._nest_owner", "NESTV = 1\n")
        user = fake_module(tmp, "lint_checks._nest_user", "from lint_checks.build._nest_owner import NESTV\n")
        try:
            with lp.patched(NESTV=2):
                both = (owner.NESTV, user.NESTV) == (2, 2)
            cases.append(("‏`patched` يبدّل اسمًا مالكُه في مجلّدٍ فرعيّ، وفي مستوردِه بالمسار المنقَّط، ثمّ يعيده",
                          both and (owner.NESTV, user.NESTV) == (1, 1)))
        finally:
            del sys.modules["lint_checks.build._nest_owner"], sys.modules["lint_checks._nest_user"]

    cases.append(("‏`_LINT_PATH` يلتقط الاسمَ من مسارٍ نصّيٍّ بأيّ عمق، لا جزءًا من وسطه",
                  lp._LINT_PATH.findall("'lint_checks.build.patch_x.ROOT' 'lint_checks._framework.ROOT'") == ["ROOT", "ROOT"]
                  and bool(lp._patch_assignments("mock.patch('lint_checks.extensions.mihrab_icons.icon_theme.ROOT', 1)\n",
                                                 {"ROOT"}))))

    # ‏شجرةُ lint_checks مرآةٌ للمستودع بأيّ عمق (‏`_lint_tree`)، على شجرةٍ ومستودعٍ مؤقّتين.
    doc = '"""وثيقة."""\n'
    base = {"__init__.py": doc, "_framework.py": "", "a.py": "", "_h.py": "",
            "build/__init__.py": doc, "build/patch_x.py": "", "build/_local.py": "",
            "extensions/__init__.py": doc, "extensions/mihrab_icons/__init__.py": doc,
            "extensions/mihrab_icons/icon_theme.py": "", "extensions/mihrab_icons/core.py": "",
            "github/__init__.py": doc, "github/workflows.py": "",
            "site/__init__.py": doc, "site/patch_x.py": "",
            "patches/__init__.py": doc, "patches/core/__init__.py": doc, "patches/core/feature.py": "",
            "_lib/__init__.py": doc, "_lib/shared.py": "", "_lib/deep/__init__.py": doc, "_lib/deep/x.py": ""}
    repo_dirs = ["build", "extensions/mihrab-icons", ".github", "site", "patches/core"]
    repo_files = ["build/patch_x.py", "build/sup.json", "build/twin.json", "build/twin-json", "build/.npmrc",
                  "build/patch-y.v2.py", "site/a.json", "site/a-json"]

    def tree(change, drop=(), extra_dirs=(), link=None, no_repo=()):
        files = {k: v for k, v in {**base, **change}.items() if k not in drop}
        with tempfile.TemporaryDirectory() as t:
            root, pkg = os.path.join(t, "repo"), os.path.join(t, "lint_checks")
            for d in [d for d in repo_dirs if d not in no_repo] + list(extra_dirs):
                os.makedirs(os.path.join(root, *d.split("/")), exist_ok=True)
            for rel in repo_files:
                if rel.split("/")[0] not in no_repo:
                    open(os.path.join(root, *rel.split("/")), "w").close()
            for rel, body in files.items():
                p = os.path.join(pkg, *rel.split("/"))
                os.makedirs(os.path.dirname(p), exist_ok=True)
                with open(p, "w", encoding="utf-8") as f:
                    f.write(body)
            if link:
                os.symlink(os.path.join(pkg, *link[0].split("/")), os.path.join(pkg, *link[1].split("/")),
                           target_is_directory=True)
            topics, helpers, _p, _f, problems = lp._lint_tree(pkg, root)
            return topics, helpers, " ؛ ".join(problems)

    topics, helpers, probs = tree({})
    cases.append(("شجرةٌ سليمة بأيّ عمق: لا مشكلة، والاسمُ نفسُه في مجلّدين وحدتان، و`core` المتداخلُ، ملفًّا كان أو مجلّدًا، موضوعٌ، "
                  "و`_lib/` بما تحته و`_local.py` مساعدات",
                  probs == "" and {"lint_checks.build.patch_x", "lint_checks.site.patch_x",
                                   "lint_checks.extensions.mihrab_icons.icon_theme",
                                   "lint_checks.extensions.mihrab_icons.core", "lint_checks.patches.core.feature",
                                   "lint_checks.github.workflows"} <= set(topics)
                  and helpers == ["lint_checks._framework", "lint_checks._h", "lint_checks._lib.deep.x", "lint_checks._lib.shared",
                                  "lint_checks.build._local"]
                  and "lint_checks._framework" not in topics))
    cases.append(("مجلّدُ القواعد ‏`rules/` في الجذر لا مقابلَ له في المستودع فلا يحمرّ، ووحداتُه تُكتشَف كسائر الوحدات",
                  tree({"rules/__init__.py": doc, "rules/r.py": ""})[2] == ""
                  and "lint_checks.rules.r" in tree({"rules/__init__.py": doc, "rules/r.py": ""})[0]))
    cases.append(("مساعدٌ تحت ‏`rules/` (‏`rules/_lib/`) لا يحمرّ: القواعدُ مسطّحةٌ إلّا مساعدَها",
                  tree({"rules/__init__.py": doc, "rules/r.py": "", "rules/_lib/__init__.py": doc,
                        "rules/_lib/x.py": ""})[2] == ""))
    cases.append(("وحدةٌ في build/ تقابل ملفًّا بامتدادٍ آخر باسمه (‏`sup.json` ⇒ `sup_json.py`) فلا تحمرّ",
                  tree({"build/sup_json.py": ""})[2] == ""))
    cases.append(("وحدةٌ في build/ تقابل ملفًّا يبدأ بنقطة (‏`.npmrc` ⇒ `npmrc.py`) فلا تحمرّ",
                  tree({"build/npmrc.py": ""})[2] == ""))
    cases.append(("وحدةٌ في build/ تقابل ملفَّ ‎.py‎ بشرطةٍ ونقطة (‏`patch-y.v2.py` ⇒ `patch_y_v2.py`) فلا تحمرّ",
                  tree({"build/patch_y_v2.py": ""})[2] == ""))
    cases.append(("ملفّان يتّحد اسمُهما خارج build/ (‏`site/a.json` و`site/a-json`) لا يُلبِسان `site/a_json.py`: "
                  "قاعدةُ الاسم في build/ وحده",
                  tree({"site/a_json.py": ""})[2] == ""))
    cases.append(("BOM في أوّل `__init__.py` لا يجعله شيفرة",
                  tree({"build/__init__.py": "\ufeff" + doc})[2] == ""))
    cases.append(("مجلّدٌ يبدأ بنقطة (‏`.mypy_cache/`) يُتجاهَل", tree({".mypy_cache/x.py": ""})[2] == ""))
    cases.append(("مجلّدٌ يبدأ بنقطةٍ بلا ‎.py‎ (‏`.vscode/`) لا يحمرّ", tree({".vscode/settings.json": ""})[2] == ""))
    cases.append(("مساعدٌ فيه `check(...)` وحده (يعيد المزخرِف ولا يسجّل) لا يحمرّ", tree({"_bare.py": "X = check('x')\ncheck('y')\n"})[2] == ""))
    cases.append(("مساعدٌ فيه مصنعٌ يسجّل داخل دالّة لا يحمرّ", tree({"_fac.py": "def make(n):\n    @check(n)\n    def f():\n        pass\n"})[2] == ""))
    with tempfile.TemporaryDirectory() as t:
        inner = os.path.join(t, "tests", "static", "lint_checks")
        os.makedirs(os.path.join(inner, "docs"))
        for rel in ("__init__.py", "docs/__init__.py"):
            with open(os.path.join(inner, *rel.split("/")), "w", encoding="utf-8") as f:
                f.write(doc)
        open(os.path.join(inner, "docs", "x.py"), "w").close()
        probs_in = lp._lint_tree(inner, t)[4]
    with tempfile.TemporaryDirectory() as t2:
        sib = os.path.join(t2, "repo_x", "lint_checks")
        os.makedirs(os.path.join(sib, "docs"))
        os.makedirs(os.path.join(t2, "repo"))
        for rel in ("__init__.py", "docs/__init__.py"):
            with open(os.path.join(sib, *rel.split("/")), "w", encoding="utf-8") as f:
                f.write(doc)
        open(os.path.join(sib, "docs", "x.py"), "w").close()
        probs_sib = lp._lint_tree(sib, os.path.join(t2, "repo"))[4]
    cases.append(("مجلّدٌ شقيقٌ يبدأ اسمُه باسم الجذر (‏`repo_x/`) ليس داخل المستودع",
                  any(p.startswith("lint_checks/docs/ لا يقابله") for p in probs_sib)))
    cases.append(("مسارُ المشكلة من جذر المستودع حين تكون الشجرةُ فيه، فيُنقَر",
                  any(p.startswith("tests/static/lint_checks/docs/ لا يقابله") for p in probs_in)))
    for what, change, drop, extra, needle in (
            ("مجلّدٌ لا يقابله مجلّدٌ في المستودع", {"docs/__init__.py": doc, "docs/x.py": ""}, (), (),
             "lint_checks/docs/ لا يقابله مجلّدٌ"),
            ("مجلّدٌ تحت مجلّدٍ بلا مقابل: رسالةٌ واحدة لا انهيار", {"docs/__init__.py": doc,
                                                                  "docs/sub/__init__.py": doc, "docs/sub/x.py": ""},
             (), (), "lint_checks/docs/ لا يقابله مجلّدٌ"),
            ("مجلّدٌ يقابله مجلّدان", {}, (), ("extensions/mihrab_icons",), "lint_checks/extensions/mihrab_icons/ ملتبس"),
            ("مجلّدٌ بلا __init__.py", {"build/deep/x.py": ""}, (), ("build/deep",), "lint_checks/build/deep/ بلا __init__.py"),
            ("الجذرُ بلا __init__.py", {}, ("__init__.py",), (), "lint_checks/ بلا __init__.py"),
            ("‏__init__.py فيه شيفرة", {"build/__init__.py": doc + "X = 1\n"}, (), (), "ليس سلسلةَ توثيقٍ وحدها"),
            ("‏__init__.py الجذرِ فيه شيفرة", {"__init__.py": doc + "X = 1\n"}, (), (),
             "lint_checks/__init__.py ليس سلسلةَ توثيقٍ"),
            ("‏__init__.py فيه ثابتٌ غيرُ نصّ", {"build/__init__.py": "1\n"}, (), (), "ليس سلسلةَ توثيقٍ وحدها"),
            ("اسمُ مجلّدٍ بشرطة", {"extensions/mihrab-icons/__init__.py": doc, "extensions/mihrab-icons/y.py": ""},
             (), (), "اسمُ مجلّدٍ ليس معرِّفًا"),
            ("اسمُ مجلّدٍ كلمةٌ محجوزة", {"class/__init__.py": doc, "class/x.py": ""}, (), ("class",),
             "اسمُ مجلّدٍ ليس معرِّفًا"),
            ("اسمُ وحدةٍ ليس معرِّفًا", {"build/patch-y.py": ""}, (), (), "اسمُ وحدةٍ ليس معرِّفًا"),
            ("اسمُ وحدةٍ كلمةٌ محجوزة", {"site/import.py": ""}, (), (), "اسمُ وحدةٍ ليس معرِّفًا"),
            ("وحدةٌ وحزمةٌ بالاسم نفسه", {"site.py": ""}, (), (), "بالاسم نفسه"),
            ("فحصُ مُرقِّعٍ لا مُرقِّعَ باسمه", {"build/patch_gone.py": ""}, (), (),
             "build/patch_gone.py لا يقابله ملفٌّ في build/: لا patch_gone.py ولا ملفٌّ يصير اسمُه"),
            ("فحصُ ملفٍّ بامتدادٍ آخر لا ملفَّ باسمه", {"build/gone_json.py": ""}, (), (),
             "build/gone_json.py لا يقابله ملفٌّ في build/: لا gone_json.py ولا ملفٌّ يصير اسمُه gone_json.py"),
            ("فحصٌ يقابله مجلّدٌ باسمه لا ملفّ", {"build/box_json.py": ""}, (), ("build/box.json",),
             "(build/box.json مجلّدٌ لا ملفّ)"),
            ("فحصٌ يقابله ملفّان", {"build/twin_json.py": ""}, (), (),
             "build/twin_json.py ملتبس: يقابله في المستودع build/twin-json، build/twin.json"),
            ("مجلّدٌ يبدأ بنقطةٍ تحته وحدة", {".my-dir/__init__.py": doc, ".my-dir/x.py": ""}, (), (),
             "lint_checks/.my-dir/ يبدأ بنقطة فلا يُكتشَف ما تحته — سمِّه my_dir/"),
            ("مجلّدٌ يبدأ بنقطةٍ تحته ‎.PY‎ وحده", {".h/x.PY": ""}, (), (), "lint_checks/.h/ يبدأ بنقطة"),
            ("ملفٌّ بامتداد ‎.PY‎", {"build/patch_y.PY": ""}, (), (), "فلا يُكتشَف — سمِّه patch_y.py"),
            ("مساعدٌ في أعلاه ‎@check‎", {"_reg.py": "from lint_checks._framework import check\n\n\n"
                                                              "@check('x')\ndef f():\n    pass\n"}, (), (),
             "lint_checks/_reg.py مساعدٌ (اسمُه أو اسمُ مجلّده يبدأ بـ_) يسجّل فحوصًا"),
            ("مساعدٌ يسجّل بـ`check(...)(دالّة)`", {"_call.py": "check('x')(print)\n"}, (), (), "lint_checks/_call.py مساعدٌ (اسمُه أو اسمُ مجلّده يبدأ بـ_) يسجّل فحوصًا"),
            ("مساعدٌ يسجّل داخل `if` في أعلاه", {"_cond.py": "if True:\n    @check('x')\n    def f():\n        pass\n"},
             (), (), "lint_checks/_cond.py مساعدٌ (اسمُه أو اسمُ مجلّده يبدأ بـ_) يسجّل فحوصًا"),
            ("مساعدٌ يسجّل وفي أوّله BOM", {"_bom.py": "\ufeff@check('x')\ndef f():\n    pass\n"}, (), (),
             "lint_checks/_bom.py مساعدٌ (اسمُه أو اسمُ مجلّده يبدأ بـ_) يسجّل فحوصًا"),
            ("مجلّدٌ تحته مساعدٌ وحده", {"site/_only.py": ""}, ("site/patch_x.py",), (),
             "lint_checks/site/ بلا وحدةِ موضوعٍ"),
            ("مجلّدٌ تحت ‏`rules/`", {"rules/__init__.py": doc, "rules/sub/__init__.py": doc, "rules/sub/x.py": ""},
             (), (), "lint_checks/rules/sub/ مجلّدٌ تحت lint_checks/rules/ — القواعدُ مسطّحة"),
            ("‏`rules/` في غير الجذر مرآةٌ كسائر المجلّدات", {"build/rules/__init__.py": doc, "build/rules/x.py": ""},
             (), (), "lint_checks/build/rules/ لا يقابله مجلّدٌ")):
        try:
            got = tree(change, drop, extra)[2]
        except Exception as e:  # noqa: BLE001 — انهيارٌ يحمّر حالتَه باسمها لا الاختبارَ كلَّه
            got = f"انهار: {type(e).__name__}: {e}"
        ok = needle in got and (not what.startswith("مجلّدٌ تحت مجلّدٍ") or got.count("لا يقابله") == 1)
        cases.append((f"الشجرةُ تحمرّ: {what}", ok))
    try:
        no_build = tree({}, no_repo=("build",))[2]
    except Exception as e:  # noqa: BLE001
        no_build = f"انهار: {type(e).__name__}: {e}"
    cases.append(("الشجرةُ تحمرّ: ‏`build/` بلا مقابلٍ في المستودع — رسالتُه لا انهيارُ مرآة الملفّات",
                  "lint_checks/build/ لا يقابله" in no_build and "انهار" not in no_build))
    try:
        linked = tree({}, link=("site", "build/linked"))[2]
    except OSError:  # ‏ويندوز بلا صلاحيّة الروابط الرمزيّة
        print("  ⏭️  الشجرةُ تحمرّ: رابطٌ رمزيّ — لا صلاحيّةَ لإنشائه هنا (يُقاس في CI على لينكس)")
    else:
        cases.append(("الشجرةُ تحمرّ: رابطٌ رمزيّ", "رابطٌ رمزيّ" in linked))

    # ‏أسلوبُ الاستيراد (‏`_import_problems`) في نقطة الدخول وفي الوحدة.
    pkgs = ["lint_checks", "lint_checks.build"]

    def imports(src, entry=True):
        return lp._import_problems(ast.parse(src), pkgs, entry)
    cases.append(("نقطةُ الدخول تستورد الإطارَ وأسماءً من الوحدات والمساعدات: لا مشكلة",
                  imports("from lint_checks import _framework\nfrom lint_checks.build.patch_x import NAME\n"
                          "from lint_checks._h import H\n") == []))
    for what, src, entry, needle in (
            ("سطرُ `import` لوحدةٍ في نقطة الدخول", "import lint_checks.build.patch_x\n", True, "تُكتشَف وحدَها"),
            ("‏`import lint_checks` مجرَّدًا", "import lint_checks\n", True, "حزمةٌ لا وحدة: احذفه"),
            ("‏`import` لحزمةٍ فرعيّة يقول «احذفه» واستيرادَ الأسماء من وحداتها", "import lint_checks.build\n", True,
             "حزمةٌ لا وحدة: احذفه، واستورد الأسماءَ من وحداتها"),
            ("‏`import lint_checks._framework` يقول ما يُستورَد منه", "import lint_checks._framework\n", True,
             "الإطارُ لا يُكتشَف: استورد منه ما تستعمله"),
            ("‏`from <حزمة> import <وحدة>` في نقطة الدخول يقول إنّ الوحداتِ تُكتشَف", "from lint_checks.build import patch_x\n", True,
             "ولتسجيل فحوصها احذفه: تُكتشَف وحدَها"),
            ("‏`import` لمساعدٍ في نقطة الدخول يقول ما يُستورَد منه لا «فاحذفه»", "import lint_checks._h\n", True,
             "مساعدٌ لا يُكتشَف: استورد منه ما تستعمله (‏`from lint_checks._h import NAME`)"),
            ("‏`import` داخل دالّةٍ في نقطة الدخول", "def f():\n    import lint_checks.a\n", True, "تُكتشَف وحدَها"),
            ("نقطةُ الدخول تستورد وحدةً بـ`from <حزمة> import <وحدة>`", "from lint_checks.build import patch_x\n", True,
             "‏`from lint_checks.build.patch_x import NAME`"),
            ("‏`from lint_checks import <وحدة>` غيرِ الإطار", "from lint_checks import a\n", True, "لا هي"),
            ("وحدةٌ تستورد وحدةً بـ`import`", "import lint_checks.a\n", False,
             "استورد من الوحدة أسماءها (‏`from lint_checks.a import NAME`) لا هي"),
            ("وحدةٌ تستورد وحدةً من حزمة", "from lint_checks.build import patch_x\n", False, "لا هي")):
        cases.append((f"الاستيرادُ يحمرّ: {what}", any(needle in p for p in imports(src, entry))))
    cases.append(("وحدةٌ تستورد اسمًا من وحدةٍ في مجلّدٍ فرعيّ لا تحمرّ",
                  imports("from lint_checks.build.patch_x import NAME\n", False) == []))
    cases.append(("وحدةٌ تستورد وحدةً من حزمة، ونقطةُ الدخول مساعدًا: لا «ولتسجيل فحوصها احذفه»",
                  not any("ولتسجيل" in p for p in imports("from lint_checks.build import patch_x\n", False)
                          + imports("from lint_checks import _h\n"))
                  and imports("from lint_checks import _h\n") != []))
    cases.append(("‏`from <حزمة> import <حزمةٍ فرعيّة>` يقول «حزمةٌ لا وحدة»، لا «ولتسجيل فحوصها»",
                  any("حزمةٌ لا وحدة: احذفه" in p for p in imports("from lint_checks import build\n"))
                  and not any("ولتسجيل" in p or "لا هي" in p for p in imports("from lint_checks import build\n"))))

    # ‏‎_discover‎: يستورد وحداتِ الموضوع بترتيب أسمائها، لا المساعدَ ولا الإطارَ `_framework` ولا ما ليس اسمُه معرِّفًا.
    with tempfile.TemporaryDirectory() as t:
        pkg = os.path.join(t, "lint_checks")
        for rel, body in {"__init__.py": doc, "_framework.py": "", "z.py": "", "b.py": "", "a.py": "", "_h.py": "",
                          "build/__init__.py": doc, "build/patch_x.py": "", "x-y.py": "", "class.py": "",
                          "a.b.py": ""}.items():
            p = os.path.join(pkg, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(body)
        seen = []
        with mock.patch.object(lp.importlib, "import_module", seen.append):
            got = lp._discover(pkg)
    cases.append(("‏`_discover` يستورد وحداتِ الموضوع وحدها بترتيب أسمائها المنقَّطة، ويترك ما ليس معرِّفًا للحارس",
                  seen == ["lint_checks.a", "lint_checks.b", "lint_checks.build.patch_x", "lint_checks.z"]
                  and {"lint_checks.x-y", "lint_checks.class", "lint_checks.a.b"} <= set(got)
                  and "lint_checks._h" not in got))
    cases.append(("‏`_discover()` يُنادى في نقطة الدخول: فحوصُ كلِّ وحدةٍ في الشجرة مسجَّلة",
                  {_framework._REGISTERED_AT[n][0] for n, _ in lp._checks} >= set(lp._lint_tree(
                      os.path.join(lp.HERE, "lint_checks"), lp.ROOT)[0])))

    # ‏موضعُ الفحص في سطر ‎❌‎ وفي `--where`: ملفُّ تسجيله بأيّ عمق، لا نقطةُ الدخول.
    icon = next(n for n, _ in lp._checks
                if _framework._REGISTERED_AT[n][0] == "lint_checks.extensions.mihrab_icons.icon_theme")
    icon_at = "tests/static/lint_checks/extensions/mihrab_icons/icon_theme.py:"
    entry_check = next(n for n, _ in lp._checks if _framework._REGISTERED_AT[n][0] == lp.__name__)
    cases.append(("موضعُ الفحص ملفُّ تسجيله من الجذر بشرطةٍ مائلة: وحدةٌ متداخلة، ونقطةُ الدخول",
                  lp._check_at(icon).startswith(icon_at)
                  and lp._check_at(entry_check).startswith("tests/static/lint_patchers.py:")))
    with mock.patch.dict(_framework._DECLARED, {icon: ("ext/a.json", ("ext/b.json", "ext/icons"), None)}):
        fail = lp._fail_lines(icon, AssertionError("سبب")).split("\n")
    with mock.patch.dict(_framework._DECLARED, {icon: (None, ("x/r.json",), "site/*.md")}):
        fail_pat = lp._fail_lines(icon, AssertionError("سبب")).split("\n")
    cases.append(("سطرُ ‎❌‎: الاسمُ، ثمّ الموضعُ وحدَه على سطره، ثمّ ما صرّح سطرًا لكلّ دورٍ يبدأ بالمسار، ثمّ الخطأ",
                  len(fail) == 5 and fail[0] == f"  ❌ {icon}" and fail[1].strip().startswith("← " + icon_at)
                  and fail[2].strip() == "ext/a.json  (الموضوع)" and fail[3].strip() == "ext/b.json  ·  ext/icons  (المراجع)"
                  and fail[4].strip() == "AssertionError: سبب"
                  and len(fail_pat) == 5 and fail_pat[2].strip() == "x/r.json  (المراجع)"
                  and fail_pat[3].strip() == "site/*.md  (النمط)"))
    # ‏فحصٌ في نقطة الدخول بلا تصريح: أوّلُ فحوصها قد يصرّح بنمطه، فيُختار أوّلُ ما لم يصرّح [TST-04].
    bare = next((n for n, _ in lp._checks
                 if _framework._REGISTERED_AT[n][0] == lp.__name__ and n not in _framework._DECLARED), None)
    assert bare, "لا فحصَ بلا تصريح في نقطة الدخول؛ اختر لهذه الحالة فحصًا مصطنعًا [TST-04]"
    plain = lp._fail_lines(bare, AssertionError("سبب")).split("\n")
    cases.append(("وفحصٌ لم يصرّح بما يحرسه: ثلاثةُ سطور، بلا سطرِ تصريحٍ فارغ",
                  len(plain) == 3 and plain[2].strip() == "AssertionError: سبب"))

    def where(needle, root=None):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = lp._where(needle, root)
        return rc, out.getvalue().splitlines(), err.getvalue()
    # فحصٌ في ملفٍّ آخر قد يقرأ ملفًّا من الإضافة (‏`reads`)، فيُسرَد «مرجعًا»؛ وما سواه من وحدتها وحدَها.
    rc_path, lines_path, _e = where("extensions/mihrab-icons")
    rc_name, lines_name, _e = where(icon[:14])
    rc_none, _l, err_none = where("لا-فحصَ-بهذا-الاسم")
    cases.append(("‏`--where` يجد بمسار المستودع (بالشرطة) وبجزءٍ من الاسم، ويخرج بـ0؛ ولا مطابقَ ⇒ ‎1‎",
                  rc_path == 0 and any(icon_at in x for x in lines_path)
                  and all("extensions/mihrab_icons/" in x for x in lines_path if "[مرجع]" not in x)
                  and rc_name == 0 and any(icon in x for x in lines_name)
                  and rc_none == 1 and "لا فحصَ" in err_none and "يسكن" not in err_none
                  and "لا موضعَ" not in err_none))
    # ‏‎--where‎ بما صرّحت به الفحوص، على فحوصٍ مصطنعةٍ مسجَّلةٍ في نقطة الدخول بالأسطر ‎1، 2، …‎ — فلا تتغيّر
    # الحالاتُ كلّما صرّح فحصٌ حقيقيّ.
    fx = {"فحصُ المرجع أوّلًا": ("build/x_other.py", ("build/sup.json", "assets/icons"), None),
          "فحصُ الملحق": ("build/sup.json", ("build/bake_nls_arabic.py",), None),
          "فحصُ المسرد": (None, ("site/data/g.json", "site/content/terms.json"), "site/content/*.md"),
          "فحصُ حزمة اللغة": ("extensions/language-pack-ar/package.json", (), None),
          "فحصُ سير العمل": (None, (), ".github/workflows/*"),
          "فحصُ الشجرة": (None, (), "zzfx/**/*.md"),
          "فحصُ build العامّ": None,
          "فحصُ bake_nls_arabic القديم": None,
          "فحصٌ بلا تصريح zq": None}

    # ‏ومستودعٌ مؤقّتٌ لما يُقرأ من القرص (ملفّاتُ النمط، والمجلّدُ تحت `**`، وموضعُ الفحص الجديد).
    fx_tmp = tempfile.TemporaryDirectory()
    fx_root = fx_tmp.name
    for rel in ("build/sup.json", "build/x_other.py", "build/bake_nls_arabic.py", "assets/icons/a.svg",
                "site/content/git.md", "site/content/a.md", "site/data/g.json", "extensions/language-pack-ar/package.json",
                ".github/workflows/ci.yml", ".github/workflows/b.yml", "zzfx/a/b/c.md", "zzfx/a/x.py"):
        os.makedirs(os.path.join(fx_root, *rel.split("/")[:-1]), exist_ok=True)
        open(os.path.join(fx_root, *rel.split("/")), "w").close()

    def where_fx(needle, decl=None, other=None):
        decl, other = decl or fx, other or {}
        saved = list(lp._checks)
        lp._checks[:] = [(n, None) for n in decl]
        try:
            with mock.patch.dict(_framework._DECLARED, {n: d for n, d in decl.items() if d}, clear=True), \
                    mock.patch.dict(_framework._REGISTERED_AT,
                                    {n: (other.get(n, lp.__name__), i) for i, n in enumerate(decl, 1)}):
                return where(needle, fx_root)
        finally:
            lp._checks[:] = saved

    def row(n, role=None, path=None):
        at = f"tests/static/lint_patchers.py:{list(fx).index(n) + 1}"
        return f"{at}  [{role}: {path}]  {n}" if path else f"{at}  [{role}]  {n}" if role else f"{at}  {n}"
    rc_supp, lines_supp, err_supp = where_fx("build/sup.json")
    cases.append(("‏`--where` يجد الفحوصَ بما صرّحت به: ‏`الموضع  [الدور]  الاسم`، الموضوعُ قبل المرجع ولو سُجّل بعده، "
                  "ويخرج بـ0 بلا اقتراحِ موضعٍ جديد",
                  rc_supp == 0 and lines_supp == [row("فحصُ الملحق", "موضوع"), row("فحصُ المرجع أوّلًا", "مرجع")]
                  and "يسكن" not in err_supp))
    cases.append(("‏`--where` يقرأ المسارَ بـ‎./‎ في أوّله كما يقرؤه بدونه",
                  where_fx("./build/sup.json")[1] == lines_supp))
    cases.append(("‏`--where` يقرأ المسارَ المطلقَ تحت الجذر كما يقرأ النسبيّ",
                  where_fx(os.path.join(fx_root, "build", "sup.json"))[1] == lines_supp))
    # ‏نقطةُ الدخول: فحوصُ الإطار تسكنها، فلا مرآةَ تُقترح لها تحت lint_checks/، وتُعَدّ فحوصُها وحدها [TST-04].
    # ‏الملفُّ موجودٌ في المستودع المؤقّت، فلولا فرعُ نقطة الدخول لاقترح له `_where_home` مرآة؛ وفحصٌ في وحدةٍ أخرى لا يُعَدّ.
    fx_tests = os.path.join(fx_root, "tests")
    assert not os.path.exists(fx_tests), "حالةٌ سابقةٌ أنشأت tests/ في المستودع المؤقّت: هذه الحالة تحذفه كلَّه"
    os.makedirs(os.path.join(fx_tests, "static"))
    open(os.path.join(fx_tests, "static", "lint_patchers.py"), "w").close()
    other = {"فحصُ الملحق": "lint_checks.rules.ci_workflows"}
    try:
        rc_entry, _l, err_entry = where_fx("tests/static/lint_patchers.py", other=other)
        err_short = [where_fx(n, other=other)[2] for n in ("lint_patchers", "lint-patchers.py", "static/lint_patchers.py")]
        err_tail = where_fx("patchers.py")[2]
        err_inside = where_fx("tests/static/lint_checks/_framework.py")[2]
        err_dir, err_abbr, err_bare = (where_fx(n)[2] for n in ("tests/static/lint_checks", "lint_checks/_framework.py", "lint_checks"))
        err_none = where_fx("lint_checks/zz_nothing.txt")[2]
        # ‏مساعدٌ (‏`_`) تحت tests/static/ خارج lint_checks/ ليس منه: يفرّق الجزءَ الثالث من المسار.
        err_outside = [where_fx(n)[2] for n in ("tests/static/run.sh", "tests/static/patchers/_lib.py",
                                                "tests/static/lint_checks/build/x.py")]
    finally:
        shutil.rmtree(fx_tests)
    cases.append(("‏`--where` نقطةِ الدخول يقول إنّ فحوصَ الإطار تسكنها، ويعدّ فحوصَها وحدها، ولا يقترح لها مرآةً تحت lint_checks/",
                  rc_entry == 0 and "نقطةُ الدخول" in err_entry and f"(\u200e{len(fx) - len(other)}\u200e)" in err_entry
                  and "يسكن:" not in err_entry and "lint_checks/tests/" not in err_entry))
    cases.append(("‏`--where` باسم نقطة الدخول وحده، أو بذيلٍ من مسارها، يقول الشيءَ نفسَه، وجزءٌ من اسمها لا",
                  all("نقطةُ الدخول" in e for e in err_short) and "نقطةُ الدخول" not in err_tail))
    framework_line = "فحوصُ الإطار في tests/static/lint_patchers.py"
    cases.append(("‏`--where` بمسار إطار lint_checks/ يدلّ على فحوص الإطار واختبارِه بأمرَي تشغيلهما، لا على نقطة الدخول "
                  "وحدها؛ وغيرُه تحت tests/static/ ووحدةُ المرآة لا",
                  framework_line in err_inside and "  python tests/static/test_lint_framework.py" in err_inside
                  and "  python tests/static/lint_patchers.py" in err_inside and "نقطةُ الدخول،" not in err_inside
                  and not any(framework_line in e for e in err_outside)))
    cases.append(("‏`--where` بمجلّد lint_checks/ كلِّه، وبمسارٍ يبدأ به بلا ‏tests/static/، يدلّ على فحوص الإطار كذلك",
                  framework_line in err_dir and framework_line in err_abbr and framework_line in err_bare))
    cases.append(("‏`--where` بمسارٍ مختصرٍ غائبٍ تحت lint_checks/ يقول إنّه داخلها، لا إنّ «lint_checks» غيرُ موجود",
                  "لا موضعَ يُقترح" in err_none and "«lint_checks» غيرُ موجود" not in err_none))
    sup = "build/sup.json"
    cases.append(("‏`--where` باسمِ ملفٍّ وحده، بامتداده أو بدونه، يجد ما صرّح بمسارٍ آخرُه هو، ويطبع المسارَ الذي قابله",
                  where_fx("sup.json")[1] == [row("فحصُ الملحق", "موضوع", sup), row("فحصُ المرجع أوّلًا", "مرجع", sup)]
                  and where_fx("x_other")[1] == [row("فحصُ المرجع أوّلًا", "موضوع", "build/x_other.py")]))
    wfp, scp = ".github/workflows/*", "site/content/*.md"
    cases.append(("‏`--where` باسمٍ وحده يجد النمطَ: مجلّدًا في جزئه الثابت، أو ملفًّا موجودًا يطابقه",
                  where_fx("ci.yml")[1] == [row("فحصُ سير العمل", "نمط", wfp)]
                  and where_fx("workflows")[1] == [row("فحصُ سير العمل", "نمط", wfp)]
                  and where_fx("git.md")[1] == [row("فحصُ المسرد", "نمط", scp)]))
    _r, lines_build, _e = where_fx("build")
    _r, lines_zq, _e = where_fx("zq")
    cases.append(("‏`--where`: ما يطابق بالاسم وحده يُوسَم ‏`[بالاسم]` بعد ما صرّح، وبلا تصريحٍ يُطبَع بلا وسم",
                  lines_build == [row("فحصُ المرجع أوّلًا", "موضوع", "build/x_other.py"),
                                  row("فحصُ الملحق", "موضوع", sup), row("فحصُ build العامّ", "بالاسم")]
                  and lines_zq == [row("فحصٌ بلا تصريح zq")]))
    pat = [row("فحصُ المسرد", "نمط")]
    cases.append(("‏`--where`: ملفٌّ يطابقه نمطُ قاعدةٍ ⇒ «نمط»، والمجلّدُ الثابتُ في النمط وما فوقه كذلك، والنمطُ يسبق "
                  "المرجعَ في الفحص نفسِه، وما يقرؤه وحده ⇒ «مرجع»",
                  where_fx("site/content/index.md")[1] == pat and where_fx("site/content")[1] == pat
                  and where_fx("site")[1] == [row("فحصُ المسرد", "نمط", scp)]
                  and where_fx("site/data/g.json")[1] == [row("فحصُ المسرد", "مرجع")]))
    cases.append(("‏`--where`: مجلّدٌ تحت الجزء الثابت من نمطٍ فيه ‏`**` ⇒ «نمط»، وملفٌّ لا يطابقه ليس منه",
                  where_fx("zzfx/a/b")[1] == [row("فحصُ الشجرة", "نمط")] and where_fx("zzfx/a/x.py")[1] == []))
    os.makedirs(os.path.join(fx_root, ".upstream", "u"), exist_ok=True)
    star = {"فحصُ كلّ md": (None, (), "**/*.md")}
    cases.append(("‏`--where`: نمطٌ يبدأ بـ‏`**` لا يقابل مجلّدًا خارج المستودع ولا ما لا يمشيه المطابِق",
                  where_fx(os.path.dirname(fx_root), star)[1] == [] and where_fx(".upstream/u", star)[1] == []))
    cases.append(("‏`--where`: نمطٌ يبدأ بـ‏`**` يجد المجلّدَ باسمه وبمساره",
                  where_fx("site", {"فحصُ كلّ md": (None, (), "**/*.md")})[1]
                  == ["tests/static/lint_patchers.py:1  [نمط: **/*.md]  فحصُ كلّ md"]
                  and where_fx("site/content", {"فحصُ كلّ md": (None, (), "**/*.md")})[1]
                  == ["tests/static/lint_patchers.py:1  [نمط]  فحصُ كلّ md"]
                  and where_fx("site/content/", {"فحصُ كلّ md": (None, (), "**/*.md")})[1]
                  == ["tests/static/lint_patchers.py:1  [نمط]  فحصُ كلّ md"]))
    two = {"فحصُ نمطين": (None, (), ("build/*.py", "zzfx/**/*.md"))}
    at_two = "tests/static/lint_patchers.py:1  "
    cases.append(("‏`--where` يجد القاعدةَ بأيٍّ من أنماطها، ويطبع النمطَ الذي قابله لا أوّلَها",
                  where_fx("build/x_other.py", two)[1] == [at_two + "[نمط]  فحصُ نمطين"]
                  and where_fx("zzfx/a/b/c.md", two)[1] == [at_two + "[نمط]  فحصُ نمطين"]
                  and where_fx("zzfx", two)[1] == [at_two + "[نمط: zzfx/**/*.md]  فحصُ نمطين"]))
    diff37 = "patches/core/037-window-hover.patch"
    numbered = {"فحصُ رقعة": (diff37, (), None)}
    cases.append(("‏`--where` برقم الرقعة وحده يجد فحصَها، وبجزءٍ من الرقم لا",
                  where_fx("037", numbered)[1] == [f"{at_two}[موضوع: {diff37}]  فحصُ رقعة"]
                  and where_fx("03", numbered)[1] == [] and where_fx("37", numbered)[1] == []))
    _r, _l, err_wf = where_fx(".github/workflows/ci.yml")
    cases.append(("‏`--where` بملفٍّ يطابقه نمطٌ ولا فحصَ موضوعُه: يدلّ على فحص النمط قبل اقتراح ملفٍّ جديدٍ باسمه",
                  "أضِفه إلى فحص [نمط] أعلاه" in err_wf
                  and err_wf.index("فحص [نمط]") < err_wf.index("فحصٌ جديدٌ للمسار")
                  and "tests/static/lint_checks/github/workflows/ci_yml.py" in err_wf
                  and "<الميزة>" not in err_wf))
    cases.append(("‏`--where`: المجلّدُ فوق الموضوع ⇒ «موضوع»، والملفُّ تحت مجلّدٍ مرجعٍ ⇒ «مرجع»، وقاعدةٌ بنمطٍ وحده",
                  where_fx("extensions/language-pack-ar")[1] == [row("فحصُ حزمة اللغة", "موضوع")]
                  and where_fx("assets/icons/a.svg")[1] == [row("فحصُ المرجع أوّلًا", "مرجع")]
                  and where_fx(".github/workflows/ci.yml")[1] == [row("فحصُ سير العمل", "نمط")]))
    rc_cont, lines_cont, _e = where_fx("site/cont")
    cases.append(("‏`--where`: مسارٌ يشارك المصرَّحَ بادئةَ اسمٍ لا مجلّدًا (‏site/cont) لا يُعَدّ تصريحًا",
                  rc_cont == 1 and lines_cont == []))
    _r, lines_ref, err_ref = where_fx("build/bake_nls_arabic.py")
    cases.append(("‏`--where` بمسارٍ يقرؤه فحصٌ ولا فحصَ موضوعُه: يطبع القارئَ، ثمّ أين يسكن فحصُه الجديد",
                  lines_ref == [row("فحصُ الملحق", "مرجع")]
                  and "يسكن:\n  tests/static/lint_checks/build/bake_nls_arabic.py\nويكتشفه L0 وحدَه" in err_ref
                  and "import lint_checks" not in err_ref))
    cases.append(("‏`--where` بمسارٍ لا فحصَ موضوعُه يعرض الفحوصَ القريبةَ ولو قرأه فحصٌ مصرِّح",
                  "فحوصٌ قريبةٌ تذكر «bake_nls_arabic»" in err_ref
                  and "  tests/static/lint_patchers.py:8  فحصُ bake_nls_arabic القديم" in err_ref
                  and "ضع الاسمَ" not in err_ref))
    cases.append(("‏`--where` باسمِ مجلّدٍ وحده يجد ما صرّح بمسارٍ هو جزءٌ منه",
                  where_fx("assets")[1] == [row("فحصُ المرجع أوّلًا", "مرجع", "assets/icons")]
                  and where_fx("data")[1] == [row("فحصُ المسرد", "مرجع", "site/data/g.json")]))
    cases.append(("‏`--where` باسمٍ وحده يطبع من المراجع ما قابله مجلّدًا قبل ما قابله اسمَ ملفّ",
                  where_fx("build", {"فحصُ القارئ": ("x/a.py", ("site/build.py", "build/lib/u.py"), None)})[1]
                  == ["tests/static/lint_patchers.py:1  [مرجع: build/lib/u.py]  فحصُ القارئ"]))
    # ‏مسارٌ لا فحصَ له، وفحوصٌ قريبةٌ تذكر اسمَ ملفّه: كلُّها مزروعةٌ في المستودع المؤقّت، فلا تتغيّر الحالاتُ حين يصير
    # ‏للملفّ الحقيقيّ فحص. وستّةٌ خارج مجلّد المسار مسجَّلةٌ قبل اثنين فيه، فلا يضعهما أوّلًا إلّا الفرز.
    for rel in ("build/lib/urls.py", "extensions/mihrab-icons/icons/ab.svg", "extensions/mihrab-welcome/media/a.js"):
        os.makedirs(os.path.join(fx_root, *rel.split("/")[:-1]), exist_ok=True)
        open(os.path.join(fx_root, *rel.split("/")), "w").close()
    far = {f"فحصُ العناوين ab {i}": "lint_checks.urls_json" for i in range(1, 7)}
    by_dir = {f"فحصُ صدفة العناوين {i}": "lint_checks.build.lib.urls_sh" for i in (1, 2)}
    planted = {**far, **by_dir}

    def where_near(needle):
        return where_fx(needle, dict.fromkeys(planted), planted)
    rc_new, _l, err_new = where_near("Extensions/mihrab-welcome/media")
    rc_near, _l, err_near = where_near("build/lib/urls.py")
    cases.append(("‏`--where` بمسارٍ لا فحصَ له يعرض أوّلًا فحوصًا تذكر اسمَ ملفّه",
                  rc_near == 1 and "فحوصٌ قريبةٌ تذكر «urls»" in err_near
                  and "tests/static/lint_checks/urls_json.py:" in err_near
                  and err_near.index("فحوصٌ قريبة") < err_near.index("يسكن")))
    shown = [x for x in err_near.splitlines() if x.startswith("  tests/static/") and ".py:" in x]
    cases.append(("‏`--where`: الفحوصُ القريبة خمسةٌ وحدها، وما يذكر مجلّدَ المسار أوّلًا، والباقي بعددِه",
                  len(shown) == lp.NEAR_SHOWN == 5 and "و\u200e3\u200e غيرُها: --where urls" in err_near
                  and [("build/lib/urls_sh.py:" in x) for x in shown] == [True, True, False, False, False]))
    # ‏مرفوضٌ (داخل lint_checks/) واسمُه «urls»، وقد أثبتت الحالةُ قبله أنّ لهذا الاسم فحوصًا قريبة. وباسمٍ لا يذكره فحصٌ
    # ‏لا تُطبع فحوصٌ قريبةٌ أصلًا، فتمرّ الحالةُ ولو حُذف فرعُ الرفض. و«ab» في أسماء الستّة، وأقصرُ من الحدّ.
    _r, _l, err_in = where_near("tests/static/lint_checks/zz/urls.py")
    _r, _l, err_short = where_near("extensions/mihrab-icons/icons/ab.svg")
    cases.append(("‏`--where`: لا فحوصَ قريبةً لمسارٍ مرفوض، ولا لاسمٍ أقصرَ من ثلاثة أحرف، ولا موضعَ يُقترح للمرفوض",
                  "فحوصٌ قريبة" not in err_in and "لا موضعَ يُقترح" in err_in and "يسكن" not in err_in
                  and "فحوصٌ قريبة" not in err_short and "يسكن" in err_short))
    cases.append(("‏`--where` بمسارٍ لا فحصَ له يدلّ على موضع الفحص الجديد، بلا سطرِ استيراد",
                  rc_new == 1 and "tests/static/lint_checks/extensions/mihrab_welcome/<الميزة>.py" in err_new
                  and "فحصٌ جديدٌ للمسار extensions/mihrab-welcome/media يسكن (ضع الاسمَ مكان <الميزة>):" in err_new
                  and "ويكتشفه L0 وحدَه بلا سطرِ استيراد" in err_new and "import lint_checks" not in err_new))
    fx_tmp.cleanup()
    stored, saved = None, list(lp._checks)
    try:
        with mock.patch.dict(_framework._DECLARED, clear=True), mock.patch.dict(_framework._REGISTERED_AT):
            _framework.check("قاعدةٌ بنمطٍ وحده", pattern="a/*.md")(lambda: None)
            stored = _framework._DECLARED.get("قاعدةٌ بنمطٍ وحده")
    finally:
        lp._checks[:] = saved
    cases.append(("تصريحٌ بنمطٍ وحده، بلا موضوعٍ ولا مراجع، يُحفَظ عند التسجيل", stored == (None, (), "a/*.md")))
    with mock.patch.dict(_framework._DECLARED, {"فحصُ نمطين": (None, (), ("a/*.md", "b/*.md"))}, clear=True), \
            mock.patch.dict(_framework._REGISTERED_AT, {"فحصُ نمطين": ("lint_checks.rules.fx_two", 1)}, clear=True):
        cases.append(("قاعدةٌ بأنماطٍ عدّة: سطرُ ‎❌‎ يطبعها كلَّها، والوحدةُ تُسرد بأوّلها",
                      lp._declared_lines("فحصُ نمطين") == ["a/*.md  ·  b/*.md  (النمط)"]
                      and lp._module_subject("rules.fx_two") == "a/*.md"))
    rc_nohome, _l, err_nohome = where("zz_nothing.py")
    rc_bs, _l, err_bs = where("zz\\nothing")
    cases.append(("‏`--where` بمسارٍ (‏`.py` أو بشرطةٍ عكسيّة) لا موضعَ له يقول لماذا",
                  rc_nohome == 1 and "لا موضعَ يُقترح: «zz_nothing.py» غيرُ موجود" in err_nohome
                  and rc_bs == 1 and "لا موضعَ يُقترح" in err_bs))
    rc_bare, lines_bare, _e = where("وحدات lint_checks مرآة")
    cases.append(("‏`--where` بلا تشكيل يجد الاسمَ المشكول («وحدات lint_checks مرآة»)",
                  rc_bare == 0 and any("lint_patchers.py:" in x for x in lines_bare)))
    cases.append(("مفتاحُ `--where`: حروفٌ لاتينيّةٌ صغيرة، والشرطةُ سفليّة، والنقطةُ في أوّل الجزء تُسقَط، والعكسيّةُ مائلة",
                  lp._where_key("LINT-Checks") == "lint_checks" and lp._where_key("a/.b") == "a/b"
                  and lp._where_key("وحـدات\u200f\u200e") == "وحدات"
                  and lp._where_key(".github\\workflows/" + "." * 2) == "github/workflows/" + "." * 2))
    def where_bare(needle):
        """‏`--where` كأنّ فحصًا لم يصرّح بشيء: ما يبقى حين لا يطابق المسارَ تصريح."""
        with mock.patch.dict(_framework._DECLARED, clear=True):
            return where(needle)
    rc_mirror, lines_mirror, _e = where_bare("extensions/mihrab-icons")
    cases.append(("‏`--where` بمسارٍ فيه شرطةٌ قصيرة (‏`mihrab-icons`) يجد فحوصَ مجلّد المرآة (‏mihrab_icons) بلا تصريح",
                  rc_mirror == 0 and lines_mirror and all("extensions/mihrab_icons/" in x for x in lines_mirror)))
    with tempfile.TemporaryDirectory() as t:
        for rel in ("build/patch_x.py", "build/build.sh", "build/lib/urls.py", "extensions/mihrab-icons/icons/x.svg",
                    ".github/workflows/ci.yml", "site/index.html", "tests/static/lint_checks/_framework.py",
                    "docs/اقتراحات المصدر/README.md", "dup/a-b/x", "dup/a_b/x", "build/patch-y.v2.py",
                    "build/class.py", "class/x.txt", "build/media/x.png", ".gitignore", "build/7z.sh",
                    "build/twin.json", "build/twin-json", "site/_meta.json", "build/lib/__init__.py",
                    "build/filetypes/x.icns"):
            os.makedirs(os.path.join(t, *rel.split("/")[:-1]), exist_ok=True)
            open(os.path.join(t, *rel.split("/")), "w").close()
        home = {p: lp._where_home(p, t) for p in (
            "build/patch_x.py", "build\\patch_x.py", "BUILD/patch_x.py", "build/build.sh", "build", "build/lib/urls.py",
            "extensions/mihrab-icons/icons/x.svg", ".GITHUB/workflows", "site/index.html",
            "bulid/x.py", "build/patch_x.py/y", "tests/static/lint_checks/_framework.py", "///",
            "tests/static/lint-checks/_framework.py", "docs/اقتراحات المصدر/README.md", "dup/a_b",
            "build/nope.py", "./build/patch_x.py", "build/class.py", "build/patch-y.v2.py",
            "class/x.txt", "build/media/x.png", "build/" + "." * 2 + "/build/patch_x.py", ".gitignore",
            "build/7z.sh", "build/twin.json", "site/_meta.json", "build/lib/__init__.py", "build/filetypes/x.icns")}
        home_abs = lp._where_home(os.path.join(t, "build", "patch_x.py"), t)
        home_out = lp._where_home(os.path.join(os.path.dirname(t), "x.py"), t)
        home_up = lp._where_home("build/" + "." * 2 + "/" + "." * 2 + "/x.py", t)
        home_sib = lp._where_home(t + "_x/x.py", t)
        home_slash = lp._where_home("/build/patch_x.py", t)
        home_top = lp._where_home(t, t)
    L = "tests/static/lint_checks/"
    for what, path, want in (
            ("مُرقِّعٌ في build/ باسمه", "build/patch_x.py", (L + "build/patch_x.py", None)),
            ("وبشرطةٍ عكسيّة", "build\\patch_x.py", (L + "build/patch_x.py", None)),
            ("وبحالة أحرفٍ أخرى", "BUILD/patch_x.py", (L + "build/patch_x.py", None)),
            ("ملفٌّ غيرُ ‎.py‎ في build/ باسمه وامتداده", "build/build.sh", (L + "build/build_sh.py", None)),
            ("وبنقطةٍ في أوّله", "./build/patch_x.py", (L + "build/patch_x.py", None)),
            ("اسمُ ملفٍّ بشرطةٍ ونقطة يصير معرِّفًا", "build/patch-y.v2.py",
             (L + "build/patch_y_v2.py", None)),
            ("اسمُ ملفٍّ كلمةٌ محجوزة في build/ ⇒ الميزةُ في المجلّد الأعلى", "build/class.py",
             (L + "<الميزة>.py", None)),
            ("اسمُ ملفٍّ لا يصير معرِّفًا في build/ ⇒ الميزةُ في المجلّد الأعلى", "build/7z.sh",
             (L + "<الميزة>.py", None)),
            ("ملفٌّ يبدأ بنقطة باسمه بلا نقطته (لا `_gitignore.py` مساعدًا)", ".gitignore",
             (L + "gitignore.py", None)),
            ("ملفٌّ يبدأ بـ_ ⇒ باسم الميزة (لا `_meta_json.py` مساعدًا)", "site/_meta.json",
             (L + "site/<الميزة>.py", None)),
            ("‏`__init__.py` ⇒ باسم الميزة (لا فحصَ في سلسلة التوثيق)", "build/lib/__init__.py",
             (L + "build/lib/<الميزة>.py", None)),
            ("ويصعد ثمّ يعود فيبقى في المستودع", "build/" + "." * 2 + "/build/patch_x.py",
             (L + "build/patch_x.py", None)),
            ("مجلّدٌ اسمُه كلمةٌ محجوزة لا يُعكَس", "class/x.txt",
             (L + "<الميزة>.py", None)),
            ("مجلّدُ أيقونات الأنواع (‏filetypes) لا يُعكَس", "build/filetypes/x.icns",
             (L + "<الميزة>.py", None)),
            ("مجلّدُ بياناتٍ تحت build/ يسكن الأعلى", "build/media/x.png",
             (L + "<الميزة>.py", None)),
            ("مجلّدُ build/ نفسُه", "build", (L + "build/<اسمُ الملفّ المحروس>.py", None)),
            ("ملفُّ ‎.py‎ خارج build/ باسمه", "build/lib/urls.py", (L + "build/lib/urls.py", None)),
            ("مجلّدُ بياناتٍ لا يُعكَس", "extensions/mihrab-icons/icons/x.svg",
             (L + "extensions/mihrab_icons/<الميزة>.py", None)),
            ("‏.github بحالة أحرفٍ أخرى", ".GITHUB/workflows", (L + "github/workflows/<الميزة>.py", None)),
            ("مجلّدٌ لا يصير اسمُه معرِّفًا يسكن فحصُه الأعلى", "docs/اقتراحات المصدر/README.md",
             (L + "docs/<الميزة>.py", None)),
            ("ملفٌّ غيرُ ‎.py‎ يسكن مجلّدَه باسمه وامتداده", "site/index.html", (L + "site/index_html.py", None))):
        cases.append((f"موضعُ الفحص الجديد: {what}", home[path][:2] == want))
    cases.append(("موضعُ الفحص الجديد: ملفٌّ في build/ يشاركه غيرُه اسمَ الفحص يُرفَض ملتبسًا",
                  home["build/twin.json"][0] is None
                  and "«twin.json» ملتبس: يقابل فحصَه twin_json.py ومعه twin-json" in home["build/twin.json"][1]))
    cases.append(("موضعُ الفحص الجديد: لا يُقترح لمسارٍ غيرِ موجود، ولا تحت ملفّ، ولا داخل lint_checks/، ولا لنصٍّ فارغ",
                  home["bulid/x.py"][0] is None and "غيرُ موجودٍ في المستودع" in home["bulid/x.py"][1]
                  and home["build/patch_x.py/y"][0] is None and home["tests/static/lint_checks/_framework.py"][0] is None
                  and "داخل lint_checks/" in home["tests/static/lint_checks/_framework.py"][1]
                  and home["tests/static/lint-checks/_framework.py"][0] is None
                  and home["dup/a_b"][0] is None and "ملتبس" in home["dup/a_b"][1]
                  and home["build/nope.py"][1] == "«nope.py» غيرُ موجودٍ في المستودع تحت build/"
                  and home["///"] == (None, "مسارٌ فارغ", None)))
    cases.append(("موضعُ الفحص الجديد: المسارُ كما في المستودع، ومطلقٌ تحت الجذر يُقرأ منه، وخارجَه وبالنقاط يُرفَض، "
                  "والخطأُ الإملائيّ يُقترح له الأقرب",
                  home["BUILD/patch_x.py"][2] == "build/patch_x.py"
                  and home["extensions/mihrab-icons/icons/x.svg"][2] == "extensions/mihrab-icons/icons/x.svg"
                  and home_abs[:2] == home["build/patch_x.py"][:2]
                  and home_out[0] is None and "خارج المستودع" in home_out[1]
                  and home_sib[0] is None and "خارج المستودع" in home_sib[1]
                  and home_slash[:2] == home["build/patch_x.py"][:2] and home_top[0] is not None
                  and home_up[0] is None and "يصعد بالنقاط" in home_up[1]
                  and "هل تقصد «build»؟" in home["bulid/x.py"][1]))

    # ‏التصريحُ بما يحرسه الفحص: ‏`_declaration_problems` على مستودعٍ مؤقّت.
    with tempfile.TemporaryDirectory() as t:
        for rel in ("build/a.py", "build/b.py", "build/lib/c.py", "site/content/x.md", "Docs/y.md",
                    ".upstream/u.md", "node_modules/n.md"):
            os.makedirs(os.path.join(t, *rel.split("/")[:-1]), exist_ok=True)
            open(os.path.join(t, *rel.split("/")), "w").close()

        def probs(subject=None, reads=(), pattern=None):
            return lp._declaration_problems({"ف": (subject, tuple(reads), pattern)}, t)
        good = (probs("build/a.py", ["build/lib", "site/content/x.md"]) == []
                and probs(pattern="build/*.py", reads=["site/content"]) == []
                and probs(pattern="build/**/*.py") == [] and probs(pattern="build/?.py") == []
                and probs(pattern="build/**") == [] and probs(pattern=("build/*.py", "build/**/*.py")) == [])
        for what, kw, needle in (
                ("موضوعٌ ونمطٌ معًا", dict(subject="build/a.py", pattern="build/*.py"), ("معًا",)),
                ("مراجعُ بلا موضوعٍ ولا نمط", dict(reads=["build/a.py"]), ("بلا موضوعٍ ولا نمط",)),
                ("مسارٌ بشرطةٍ عكسيّة", dict(subject="build\\a.py"), ("شرطةٌ عكسيّة",)),
                ("مسارٌ مطلق", dict(subject="/build/a.py"), ("مطلق",)),
                ("مسارٌ بحرفِ قرص", dict(subject="C:/build/a.py"), ("مطلق",)),
                ("مسارٌ يصعد بالنقاط", dict(subject="build/" + "." * 2 + "/build/a.py"), ("فيه جزءٌ «.»",)),
                ("مسارٌ بنقطةٍ جزءًا", dict(subject="build/./a.py"), ("فيه جزءٌ «.»",)),
                ("مسارٌ بمسافةٍ حوله", dict(subject=" build/a.py"), ("مسافةٌ في أوّله أو آخره",)),
                ("مرجعٌ ليس نصًّا", dict(subject="build/a.py", reads=[None]), ("ليس نصًّا",)),
                ("نمطٌ فيه ‏`**` داخل جزء", dict(pattern="build/**.py"), ("جزءٌ كاملٌ وحده",)),
                ("نمطٌ مجلّدُه ملفّ", dict(pattern="build/a.py/*"), ("مجلّدُه «build/a.py» ملفٌّ لا مجلّد",)),
                ("مسارٌ بشرطةٍ مائلةٍ في آخره", dict(reads=["build/"], subject="build/a.py"), ("ينتهي بشرطةٍ مائلة",)),
                ("مسارٌ بشرطتين متتاليتين", dict(subject="build//a.py"), ("شرطتان متتاليتان",)),
                ("مسارٌ تحت ‎.upstream‎", dict(subject="build/a.py", reads=[".upstream/vscode/x.ts"]), ("الغائبِ في CI",)),
                ("نمطٌ بلا حرفِ بدل", dict(pattern="build/a.py"), ("بلا حرفِ بدل",)),
                ("نمطٌ بأقواس", dict(pattern="build/[ab].py"), ("فيه أقواس",)),
                ("نمطٌ يطابق ملفًّا واحدًا", dict(pattern="site/content/*.md"),
                 ("يطابق ملفًّا واحدًا", 'subject="site/content/x.md"')),
                ("نمطٌ لا يطابق ملفًّا", dict(pattern="build/*.txt"), ("لا يطابق ملفًّا",)),
                ("نمطٌ مجلّدُه بحالة أحرفٍ أخرى", dict(pattern="docs/*.md"), ("مجلّدُه «docs» موجودٌ باسم «Docs»",)),
                ("نمطٌ مجلّدُه غائب", dict(pattern="zz/*.md"), ("مجلّدُه «zz» غيرُ موجود",)),
                ("ثاني الأنماط مجلّدُه غائب", dict(pattern=("build/*.py", "zz/*.md")), ("مجلّدُه «zz» غيرُ موجود",)),
                ("حرفُ بدلٍ في مرجع", dict(subject="build/a.py", reads=["build/*.py"]), ("فيه حرفُ بدل",)),
                ("مسارٌ غائب", dict(subject="build/zz.py"), ("غيرُ موجودٍ في المستودع",)),
                ("حالةُ أحرفٍ أخرى (لينكس يميّزها)", dict(subject="docs/y.md"),
                 ("موجودٌ باسم «Docs/y.md»", "حالةُ الأحرف")),
                ("موضوعٌ مجلّد", dict(subject="build/lib"), ("مجلّد — الموضوعُ ملفّ",))):
            cases.append((f"التصريحُ يحمرّ: {what}", any(all(x in p for x in needle) for p in probs(**kw))))
        at_line = lp._declaration_problems({icon: ("build/zz.py", (), None)}, t)
        walked = lp._pattern_files(t, "**/*.md")
    cases.append(("مطابِقُ النمط لا يمشي ‏`.upstream` ولا ‏`node_modules`",
                  walked == (["Docs/y.md", "site/content/x.md"], None)))
    cases.append(("التصريحُ السليم لا يحمرّ: موضوعٌ ومراجعُ (ملفٌّ ومجلّد)، ونمطٌ بمراجع، و‏`**/` و‏`?` و‏`**`", good))
    cases.append(("سطرُ مشكلةِ التصريح يبدأ بموضع تسجيل الفحص فيُنقَر إليه",
                  len(at_line) == 1 and at_line[0].startswith(icon_at)))
    cases.append(("التصريحُ الحقيقيّ سليم، وفيه تصريحُ كلِّ فحصٍ في وحدات lint_checks",
                  lp._declaration_problems(_framework._DECLARED, lp.ROOT) == []
                  and {n for n, (m, _l) in _framework._REGISTERED_AT.items() if str(m).startswith("lint_checks.")}
                  <= set(_framework._DECLARED)))

    # ‏موضعُ الفحص بتصريحه (‏`_placement_problems`): ‏subject= في المرآة، وpattern= في rules/ وحدَها.
    def placed(mod, subject=None, reads=(), pattern=None):
        decl = {"ف": (subject, tuple(reads), pattern)} if subject or reads or pattern else {}
        return " ؛ ".join(lp._placement_problems({"ف": (mod, 7)}, decl))
    cases.append(("الموضعُ السليم لا يحمرّ: وحدةٌ بموضوع، وقاعدةٌ بنمط، ونقطةُ الدخول بلا تصريح",
                  placed("lint_checks.build.patch_x", "build/a.py", ["site"]) == ""
                  and placed("lint_checks.rules.r", pattern="build/*.py", reads=["site"]) == ""
                  and placed("lint_patchers") == "" and placed("__main__") == ""))
    for what, args, needle in (
            ("وحدةٌ بلا تصريح", ("lint_checks.zz",), "لا يصرّح بالملفّ الذي يحرسه"),
            ("وحدةٌ بمراجعَ بلا موضوع", ("lint_checks.zz", None, ["build/a.py"]), "لا يصرّح بالملفّ الذي يحرسه"),
            ("نمطٌ خارج rules/", ("lint_checks.patches.manifest", None, (), "site/content/*.md"), "pattern= خارج tests/static/lint_checks/rules/"),
            ("قاعدةٌ بلا تصريح", ("lint_checks.rules.r",), "في tests/static/lint_checks/rules/ بلا pattern="),
            ("قاعدةٌ بموضوعٍ لا نمط", ("lint_checks.rules.r", "build/a.py"), "في tests/static/lint_checks/rules/ بلا pattern="),
            ("سطرُ فحصٍ لم يسجّله check يبدأ بالوحدة والسطر", ("lint_checks.x",), "lint_checks.x:7  «ف»")):
        got = placed(*args)
        cases.append((f"الموضعُ يحمرّ: {what}", got.startswith(needle) if needle.endswith("«ف»") else needle in got))
    # ‏والموضعُ مرآةُ الموضوع (‏`_mirror_problem`)، على ملفّاتٍ حقيقيّةٍ في المستودع: المجلّدُ في كلّ مكان، والاسمُ في build/.
    lang = "extensions/language-pack-ar/translations/main.i18n.json"
    # ‏كلُّ موضوعٍ هنا يُثبَت موضعُه أوّلًا: ملفٌّ اختفى يعيد `_where_home` له None فيمرّ الأخضرُ بلا قياس.
    homes = {"build/build.sh": "build/build_sh.py",
             "extensions/mihrab-icons/mihrab-icon-theme.json": "extensions/mihrab_icons/mihrab_icon_theme_json.py",
             lang: "extensions/language_pack_ar/<الميزة>.py",
             "docs/اقتراحات تعديلات المصدر/README.md": "docs/<الميزة>.py",
             "network.json": "network_json.py"}
    cases.append(("الموضعُ في المرآة لا يحمرّ: اسمُ الملفّ في build/، والميزةُ خارجها، ومجلّدُ البيانات والاسمُ غيرُ المعرِّف للأعلى",
                  all(lp._where_home(sub)[0] == "tests/static/lint_checks/" + h for sub, h in homes.items())
                  and placed("lint_checks.build.build_sh", "build/build.sh") == ""
                  and placed("lint_checks.extensions.mihrab_icons.icon_theme", "extensions/mihrab-icons/mihrab-icon-theme.json") == ""
                  and placed("lint_checks.extensions.language_pack_ar.main_i18n_json", lang) == ""
                  and placed("lint_checks.docs.upstream_report", "docs/اقتراحات تعديلات المصدر/README.md") == ""
                  and placed("lint_checks.network_json", "network.json") == ""))
    for what, args, needle in (
            ("مجلّدٌ غيرُ المرآة", ("lint_checks.patches.zz", "build/build.sh"),
             "يحرس subject=«build/build.sh» ومرآتُه tests/static/lint_checks/build/ لا tests/static/lint_checks/patches/"),
            ("مجلّدُ بياناتٍ معكوس", ("lint_checks.extensions.language_pack_ar.translations.main_i18n_json", lang),
             "ومرآتُه tests/static/lint_checks/extensions/language_pack_ar/ لا"),
            ("مجلّدٌ أعلى من المرآة", ("lint_checks.zz", "build/build.sh"), "ومرآتُه tests/static/lint_checks/build/ لا tests/static/lint_checks/"),
            ("اسمٌ غيرُ اسم الملفّ في build/", ("lint_checks.build.zz", "build/build.sh"),
             "تُسمّى الوحدةُ باسم ملفّها: انقل الفحصَ إلى tests/static/lint_checks/build/build_sh.py، ومُصاباتِه معه"),
            ("مجلّدٌ غيرُ المرآة يسمّي الملفَّ الهدفَ والمُصابات", ("lint_checks.patches.zz", "build/build.sh"),
             "انقل الفحصَ إلى tests/static/lint_checks/build/build_sh.py، أو إلى وحدةٍ قائمةٍ هناك"),
            ("مجلّدُ بياناتٍ معكوسٌ يقول إنّ الاسمَ اسمُ الميزة", ("lint_checks.extensions.language_pack_ar.translations.main_i18n_json", lang),
             "انقل الفحصَ إلى tests/static/lint_checks/extensions/language_pack_ar/<الميزة>.py (ضع اسمَ الميزة مكانَ <الميزة>)"),
            ("موضوعٌ داخل lint_checks/ نفسِها", ("lint_checks.zz", "tests/static/lint_checks/_framework.py"),
             "subject=«tests/static/lint_checks/_framework.py» داخل tests/static/lint_checks/ نفسِها")):
        cases.append((f"الموضعُ يحمرّ: {what}", needle in placed(*args)))
    cases.append(("موضوعٌ لا موضعَ له (غيرُ موجود) لا يحمرّ هنا: يقوله `_declaration_problems`",
                  placed("lint_checks.patches.zz", "build/no_such_file.py") == ""))
    # ‏الأسماءُ القديمة (‏`OLD_MODULES`): ‏`--module <قديم>` يسرد الوحداتِ الجديدة ولا يشغّل غيرَ ما قُصد.
    fake_old = {"zz_gone": ("fx.a", "fx.b"), "fx.deep.zz_moved": ("fx.c",), "fx_tail": ("fx.a",), "zz_fw": ("_fw",),
                "fx.old.fx_c": ("fx.c",)}
    fake_short = ["fx.a", "fx.b", "fx.c", "fx.x.fx_tail", "fx.y.fx_c"]
    with mock.patch.object(lp, "OLD_MODULES", fake_old):
        om = {t: lp._old_module(t, fake_short) for t in ("zz_gone", "fx.deep.zz_moved", "zz_moved", "deep.zz_moved", "fx_tail", "zz_fw",
                                                         "fx_c", "nothing")}
    one = {"patches.zz_gone": ("patches.manifest",)}
    with mock.patch.object(lp, "OLD_MODULES", one):
        om_one = lp._old_module("zz_gone", ["patches.manifest"])
        om_seed = lp._old_module("zz_gone", ["patches.manifest"], " --shuffle 5")
    with mock.patch.dict(lp.OLD_MODULES, {"patches.manifest": ("patches.apply",)}):
        exact_first = lp._module_of("patches.manifest")
    cases.append(("الاسمُ القديم يسرد وحداتِه الجديدة، بالاسم كاملًا أو بآخر جزءٍ منه، ويقول الاسمَ الكاملَ إن اختلف",
                  om["zz_gone"] is not None and "«zz_gone» اسمٌ قديم لوحدة فحوص، نُقلت فحوصُها في TST-04 إلى:\n  fx.a\n  fx.b" in om["zz_gone"]
                  and "شغّل إحداها بـ--module" in om["zz_gone"]
                  and om["zz_moved"] is not None and "«zz_moved» اسمٌ قديم لوحدة فحوص (fx.deep.zz_moved)،" in om["zz_moved"]
                  and om["fx.deep.zz_moved"] is not None and "(fx.deep.zz_moved)" not in om["fx.deep.zz_moved"]))
    cases.append(("الاسمُ القديمُ بجزأين من آخره يُعرف كما يُعرف بآخر جزءٍ منه",
                  om["deep.zz_moved"] is not None and "(fx.deep.zz_moved)" in om["deep.zz_moved"]))
    cases.append(("أمرُ الوحدة الواحدة يحمل بذرةَ ‏`--shuffle` التي طُلبت، ولا يحملها إن لم تُطلب",
                  om_seed is not None and om_seed.rstrip().endswith("--module patches.manifest --shuffle 5")
                  and "--shuffle" not in om_one))
    # ‏وحدةٌ ومجلّدٌ بالاسم نفسِه، ومجلّدٌ متداخلٌ بآخر جزءٍ من مساره [TST-04].
    amb = {"لبس ١": ("lint_checks.fx_top.fx_amb", 1), "لبس ٢": ("lint_checks.fx_amb.fx_in", 1),
           "لبس ٣": ("lint_checks.fx_top.fx_nest.fx_leaf", 1)}
    with mock.patch.object(lp, "_checks", [(n, None) for n in amb]), mock.patch.dict(_framework._REGISTERED_AT, amb, clear=True):
        amb_mod, amb_why = lp._module_of("fx_amb")
        amb_seed = lp._module_of("fx_amb", shuffle=" --shuffle 7")[1]
        nest_mod, nest_why = lp._module_of("fx_nest")
    cases.append(("‏`--module`: اسمُ وحدةٍ ومجلّدٍ معًا لا يُشغَّل: يعطي أمرَ الوحدة ببذرته ويسرد وحداتِ المجلّد",
                  amb_mod is None and "ملتبس" in amb_why and "--module fx_top.fx_amb\n" in amb_why
                  and "\n  fx_amb.fx_in" in amb_why and "--module fx_top.fx_amb --shuffle 7\n" in amb_seed))
    cases.append(("‏`--module`: مجلّدٌ متداخلٌ بآخر جزءٍ من مساره يسرد ما تحته",
                  nest_mod is None and "مجلّدُ وحدات" in nest_why and "\n  fx_top.fx_nest.fx_leaf" in nest_why))
    err_run, err_free = io.StringIO(), io.StringIO()
    with mock.patch.dict(lp.OLD_MODULES, {"zz_gone": ("patches.manifest",)}), contextlib.redirect_stderr(err_run), \
            contextlib.redirect_stdout(io.StringIO()):
        rc_run = lp._run(["--module", "zz_gone", "--shuffle", "9"])
        with contextlib.redirect_stderr(err_free):
            lp._run(["--module", "zz_gone", "--shuffle"])
    cases.append(("‏`--module <قديم> --shuffle 9` من سطر الأوامر: الأمرُ المقترحُ يحمل البذرة",
                  rc_run != 0 and "--module patches.manifest --shuffle 9" in err_run.getvalue()))
    cases.append(("‏`--module <قديم> --shuffle` بلا بذرة: الأمرُ المقترحُ بلا بذرةٍ لم يكتبها المستخدم",
                  "--module patches.manifest --shuffle\n" in err_free.getvalue()))
    cases.append(("الاسمُ القديمُ كاملًا يُرفض ولو طابق ذيلَ وحدةٍ اليوم، ويسردها معه",
                  om["fx_tail"] is not None and "وآخرُ جزءٍ من وحدةٍ اليوم يطابقه أيضًا (‏fx.x.fx_tail)" in om["fx_tail"]))
    cases.append(("آخرُ جزءٍ من اسمٍ قديمٍ هو آخرُ جزءٍ من وحدةٍ اليوم يُترك للذيل، وما لا يُعرف لا يُمسّ",
                  om["fx_c"] is None and om["nothing"] is None))
    cases.append(("اسمُ وحدةٍ اليوم يُشغَّل ولو كان في OLD_MODULES: المطابقةُ التامّة تسبق التنبيه",
                  exact_first == ("lint_checks.patches.manifest", None)))
    cases.append(("وحدةٌ واحدةٌ تُعطى أمرَها كاملًا، وكلُّ وحدةٍ تُسرد بما تحرسه",
                  om_one is not None and "شغّلها:\n  python tests/static/lint_patchers.py --module patches.manifest" in om_one
                  and "patches.manifest  (patches/manifest.py)" in om_one and "شغّل إحداها" not in om_one))
    cases.append(("اسمٌ قديمٌ هدفُه مساعدٌ وحده يقول إنّ L0 كلَّه يقيسه، لا «شغّل إحداها»",
                  om["zz_fw"] is not None and "«zz_fw» اسمٌ قديم: صار _fw في TST-04 — إطارٌ أو مساعد" in om["zz_fw"]
                  and "ما يحرسه يُقاس بـL0 كلِّه" in om["zz_fw"] and "شغّل" not in om["zz_fw"]))
    real_of = {t: lp._module_of(t) for t in ("css_layer", "manifest", "release_notice", "main_i18n_json", "patches.manifest")}
    cases.append(("على الشجرة الحقيقيّة: ‏css_layer وmanifest وrelease_notice تُسرد، وmain_i18n_json وpatches.manifest تُشغَّل",
                  real_of["css_layer"][0] is None and "tests.apply.snapshot.SNAPSHOT_TAG_txt" in real_of["css_layer"][1]
                  and real_of["manifest"][0] is None and "docs.upstream_report" in real_of["manifest"][1]
                  and "(‏assets.branding.manifest، patches.manifest)" in real_of["manifest"][1]
                  and real_of["release_notice"][0] is None and "release_notice_js" in real_of["release_notice"][1]
                  and real_of["main_i18n_json"] == ("lint_checks.extensions.language_pack_ar.main_i18n_json", None)
                  and real_of["patches.manifest"] == ("lint_checks.patches.manifest", None)))
    with tempfile.TemporaryDirectory() as old_root:
        os.makedirs(os.path.join(old_root, "tests", "static", "lint_checks"))
        open(os.path.join(old_root, "tests", "static", "lint_checks", "_fw.py"), "w").close()
        os.makedirs(os.path.join(old_root, "tests", "static", "lint_checks", "zz_dir"))
        open(os.path.join(old_root, "tests", "static", "lint_checks", "zz_file.py"), "w").close()
        old_probs = " ؛ ".join(lp._old_module_problems(
            {"fx.a": ("fx.b",), "zz_none": (), "zz_bad": ("fx.missing",), "zz_fw": ("_fw",), "zz_nofw": ("_nofw",),
             "zz_ok": ("fx.a", "fx.b"), "a.zz_dup": ("fx.a",), "b.zz_dup": ("fx.b",), "zz_dir": ("fx.a",),
             "zz_file": ("fx.a",)}, {"fx.a", "fx.b"}, old_root))
    cases.append(("‏`_old_module_problems`: اسمُ وحدةٍ اليوم، وبلا هدف، وهدفٌ غيرُ مسجَّل، ومساعدٌ غائب، وآخرُ جزءٍ مكرَّر، ومجلّدٌ أو ملفٌّ اليوم — ويقبل مساعدًا موجودًا",
                  "«fx.a» اسمُ وحدةٍ اليوم لا اسمٌ قديم" in old_probs and "«zz_none» بلا وحدةٍ تحمل فحوصَه" in old_probs
                  and "«zz_bad» ⇒ «fx.missing»: لا وحدةَ" in old_probs and "«zz_nofw» ⇒ «_nofw»" in old_probs
                  and "«zz_dup» آخرُ جزءٍ من اسمين قديمين (a.zz_dup، b.zz_dup)" in old_probs
                  and "«zz_dir» مجلّدٌ أو ملفٌّ في lint_checks/ اليوم" in old_probs
                  and "«zz_file» مجلّدٌ أو ملفٌّ في lint_checks/ اليوم" in old_probs
                  and "zz_fw" not in old_probs and "zz_ok" not in old_probs))
    with mock.patch.dict(lp.OLD_MODULES, {"zz_gone": ("fx.missing",)}):
        red_old = raises(lp._old_modules_valid, "«zz_gone» ⇒ «fx.missing»")
    cases.append(("‏OLD_MODULES الحقيقيّ يقابل الشجرة، و`_old_modules_valid` يحمرّ بهدفٍ زائل",
                  lp._old_module_problems(lp.OLD_MODULES, {m.removeprefix("lint_checks.") for m, _l in _framework._REGISTERED_AT.values()
                                                          if str(m).startswith("lint_checks.")}) == []
                  and red_old))
    # ‏الفحصُ نفسُه (‏`_checks_declared`) يحمرّ بما يقوله `_placement_problems`، وبشاهدَيه.
    with mock.patch.dict(_framework._REGISTERED_AT, {"فحصٌ بلا تصريح": ("lint_checks.zz", 3)}):
        red_undeclared = raises(lp._checks_declared, "lint_checks.zz:3  «فحصٌ بلا تصريح»: لا يصرّح بالملفّ")
    no_rules = {n: ("lint_checks.zz", 1) for n, (m, _l) in _framework._REGISTERED_AT.items()
                if str(m).startswith("lint_checks.rules.")}
    with mock.patch.dict(_framework._REGISTERED_AT, no_rules), mock.patch.dict(_framework._DECLARED, {n: ("build/a.py", (), None)
                                                                                         for n in no_rules}):
        red_no_rules = raises(lp._checks_declared, "لا قاعدةَ في tests/static/lint_checks/rules/")
    # ‏وشاهدُ العدد: فحوصُ كلِّ الوحدات إلّا قاعدةً واحدةً تُنسَب إلى نقطة الدخول، فتبقى وحدةٌ واحدة.
    keep = next((m for m, _l in _framework._REGISTERED_AT.values() if str(m).startswith("lint_checks.rules.")), None)
    few = {n: ("lint_patchers", 1) for n, (m, _l) in _framework._REGISTERED_AT.items()
           if str(m).startswith("lint_checks.") and m != keep}
    with mock.patch.dict(_framework._REGISTERED_AT, few):
        red_few = keep is not None and raises(lp._checks_declared, "وحداتٍ فقط تسجّل فحوصًا")
    cases.append(("‏`_checks_declared` يحمرّ على فحصٍ بلا تصريح، وبلا قاعدةٍ في rules/، وبوحداتٍ قليلة (شاهداه)",
                  red_undeclared and red_no_rules and red_few))
    cases.append(("كلُّ فحصٍ حقيقيٍّ في وحدات lint_checks مصرَّحٌ في موضعه، وفي rules/ قاعدةٌ واحدةٌ على الأقلّ",
                  lp._placement_problems(_framework._REGISTERED_AT, _framework._DECLARED) == []
                  and any(str(m).startswith("lint_checks.rules.") for m, _l in _framework._REGISTERED_AT.values())))
    cases.append(("‏`reads` نصٌّ واحدٌ أو None لا قائمة يحمرّ عند التسجيل",
                  raises(lambda: _framework.check("فحصُ نصٍّ واحد", subject="build/a.py", reads="build/b.py"), "قائمةُ مسارات")
                  and raises(lambda: _framework.check("فحصُ مراجعَ بلا قائمة", subject="build/a.py", reads=None),
                             "قائمةُ مسارات")
                  and raises(lambda: _framework.check("فحصُ مرجعٍ ليس نصًّا", subject="build/a.py", reads=[None]),
                             "قائمةُ مساراتٍ نصّيّة")))
    cases.append(("موضوعٌ أو نمطٌ ليس نصًّا، أو نصٌّ فارغ، يحمرّ عند التسجيل لا يسقط بصمت",
                  raises(lambda: _framework.check("فحصُ موضوعٍ قائمة", subject=["build/a.py"]), "مسارٌ واحدٌ نصّيّ")
                  and raises(lambda: _framework.check("فحصُ موضوعٍ فارغ", subject=""), "مسارٌ واحدٌ نصّيّ")
                  and raises(lambda: _framework.check("فحصُ نمطٍ فارغ", pattern=""), "نمطٌ واحدٌ نصّيّ")))
    cases.append(("أنماطٌ فارغةٌ، أو فيها ما ليس نصًّا أو نصٌّ فارغ، تحمرّ عند التسجيل",
                  all(raises(lambda v=v: _framework.check("فحصُ أنماطٍ فاسدة", pattern=v), "أو أنماطٌ نصّيّة")
                      for v in ((), ("a/*.md", ""), ("a/*.md", None)))))
    g1, g2, gq, gt = (lp._glob_re(x) for x in ("build/*.py", "build/**/*.py", "a?b", "build/**"))
    cases.append(("نمطُ ‏`pattern=`: ‏`*` و‏`?` لا يعبران `/`، و‏`**/` صفرُ مجلّداتٍ أو أكثر، و‏`**` في آخره ما تحته كلُّه",
                  g1.fullmatch("build/a.py") and not g1.fullmatch("build/lib/c.py")
                  and g2.fullmatch("build/a.py") and g2.fullmatch("build/lib/c.py") and not g2.fullmatch("site/a.py")
                  and gq.fullmatch("axb") and not gq.fullmatch("a/b") and gt.fullmatch("build/lib/c.py")))
    wf = "\n".join([
        "      - run: python tests/static/lint_patchers.py --shuffle",
        "        run: python3 tests/static/lint_patchers.py --require-upstream --shuffle",
        "        run: |",
        "          python tests/static/lint_patchers.py",
        "          python tests/static/lint_patchers.py --shuffle 7",
        "          # python tests/static/lint_patchers.py",
        "          python tests/static/lint_patchers.py --shuffle --require-upstream",
        "      - run: cd tests/static && python lint_patchers.py",
        "        run: py tests/static/lint_patchers.py --shuffle  # خلط",
        "        run: python tests/static/lint_patchers.py  # --shuffle",
        "        run: python tests/static/lint_patchers.py --where build",
        "        run: python -X utf8 tests/static/lint_patchers.py",
        "        run: python3.12 tests/static/lint_patchers.py --shuffle",
        "        run: python tests/static/lint_patchers.py -h || python tests/static/lint_patchers.py",
        "        run: python tests/static/lint_patchers.py --shuffle && python tests/static/lint_patchers.py",
        "        run: cat build/x.py tests/static/lint_patchers.py",
        "        run: python -m pytest tests/static/lint_patchers.py",
        '        run: echo "#x"; python tests/static/lint_patchers.py',
        "        run: MIHRAB_REQUIRE_UPSTREAM=1 python tests/static/lint_patchers.py",
        "        run: .venv/Scripts/python.exe tests/static/lint_patchers.py --shuffle",
        "        run: python -X utf8 -m pytest tests/static/lint_patchers.py",
        '        run: bash -c "python tests/static/lint_patchers.py"',
        "        run: python -mpytest tests/static/lint_patchers.py",
        '        run: bash -c "python tests/static/lint_patchers.py --shuffle"',
        "        run: bash -c 'python tests/static/lint_patchers.py --shuffle 5'"])
    runs, unshuffled = sys.modules["lint_checks.rules.ci_workflows"]._l0_unshuffled({".github/workflows/w.yml": wf})
    cases.append(("حارسُ خلط L0 في CI: يرى ‏`run:` على سطره وداخل كتلة ‏`run: |` وبعد ‏`cd`، بأيّ نسخةٍ لبايثون وأيّ رايةٍ "
                  "قبل الملفّ إلّا ‏`-m` في أيّ موضع (ولو ملتصقًا)، والمفسّرُ بعد بادئة (‏`VAR=1`) أو بمساره أو بين علامتَي اقتباس (وتُنزع العلاماتُ والأقواسُ حول الوسائط) لا ‏`.py` ملفٍّ قبله، ويحكم على كلّ أمرٍ بين ‏`&&` و‏`||` وحده، "
                  "ويتخطّى التعليقَ (لا ‏`#` بين علامتَي اقتباس) و‏`--where`، ويقبل رايةً بعد "
                  "‏`--shuffle`، ويرفض غيابَه (ولو في تعليق) والبذرةَ الثابتة، ويكتب الملفَّ والسطر",
                  runs == [f".github/workflows/w.yml:{i}" for i in (1, 2, 4, 5, 7, 8, 9, 10, 12, 13, 14, 15, 15, 18, 19, 20, 22, 24, 25)]
                  and [x.split()[0] for x in unshuffled]
                  == [f".github/workflows/w.yml:{i}" for i in (4, 5, 8, 10, 12, 14, 15, 18, 19, 22, 25)]
                  and "ببذرةٍ ثابتة" in unshuffled[1]))

    # ‏‎--shuffle‎: الترتيبُ تحدّده البذرة، وقائمةُ التسجيل لا تُمسّ.
    saved = list(lp._checks)
    ran, outs = [], {}

    def rec(n):
        def f():
            ran.append(n)
            assert n
        return f
    names = [f"خلط{i}" for i in range(8)]
    lp._checks[:] = [(n, rec(n)) for n in names]
    try:
        with mock.patch.object(lp, "REQUIRE_UPSTREAM", False):
            for s in (5, 0):
                ran.clear()
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    lp.main(s)
                outs[s] = (list(ran), out.getvalue())
            replay = lp._replay(5)
        after = [n for n, _ in lp._checks]
        with mock.patch.object(lp, "REQUIRE_UPSTREAM", True):
            replay_up = lp._replay(7)
    finally:
        lp._checks[:] = saved

    def shuffled(s):
        want = list(names)
        random.Random(s).shuffle(want)
        return want
    ran5, text5 = outs[5]
    cases.append(("‏`--shuffle 5`: الترتيبُ ترتيبُ البذرة، وقائمةُ التسجيل كما هي",
                  ran5 == shuffled(5) and ran5 != names and after == names))
    cases.append(("‏`--shuffle 5`: البذرةُ في الرأس وفي الخلاصة، كلٌّ مع سطرِ أمرٍ يعيدها",
                  "ترتيبٌ مخلوطٌ ببذرة 5 — أعِده بـ" in text5 and replay == "python tests/static/lint_patchers.py --shuffle 5"
                  and text5.count("\n       " + replay + "\n") == 2 and text5.index("نجحت") < text5.rindex(replay)))
    cases.append(("‏`--shuffle 0`: البذرةُ صفرٌ تخلط أيضًا", outs[0][0] == shuffled(0) and outs[0][0] != names))
    cases.append(("سطرُ إعادة الترتيب يحمل ‎--require-upstream‎ حين يُشغَّل به",
                  replay_up == "python tests/static/lint_patchers.py --require-upstream --shuffle 7"))

    def usage(argv, *needles):
        r = lp._cli(argv)
        return r[0] == "usage" and all(x in r[1] for x in needles)
    seeds = {lp._cli(["--shuffle"])[1] for _ in range(5)}
    cases.append(("الوسائط: ‏`--shuffle` بلا بذرةٍ يختار بذرةً عشوائيّة، وببذرةٍ يأخذها، والصفرُ بذرة",
                  all(isinstance(s, int) for s in seeds) and len(seeds) > 1
                  and lp._cli(["--shuffle", "12"]) == ("main", 12) and lp._cli(["--shuffle", "0"]) == ("main", 0)
                  and lp._cli(["--require-upstream", "--shuffle", "3"]) == ("main", 3)))
    cases.append(("الوسائط: بذرةٌ غيرُ صحيحةٍ توقف بسببها — غيرُ رقم، وأرقامٌ غيرُ لاتينيّة، ووسيطٌ زائد، ومع ‎--where‎",
                  usage(["--shuffle", "x"], "غيرُ سالب", "«x»") and usage(["--shuffle", "-3"], "غيرُ سالب")
                  and usage(["--shuffle", "٣"], "بأرقامٍ لاتينيّة")
                  and usage(["--shuffle", "²"], "بأرقامٍ لاتينيّة") and usage(["--shuffle", "1", "2"], "زائد", "2")
                  and usage(["--shuffle", "--where", "x"], "لا يجتمع") and usage(["--where", "x", "--shuffle"], "لا يجتمع")))
    cases.append(("الوسائط: علامتا الاتّجاه المنسوختان مع نصٍّ من رسالةٍ عربيّة تُنزعان",
                  lp._cli(["--shuffle", "3\u200e"]) == ("main", 3) and lp._cli(["\u200f--shuffle", "4"]) == ("main", 4)))
    cases.append(("‏`--require-upstream` بعلامة اتّجاهٍ يقرؤه الإطارُ كما يقبله ‏`_cli`، وتقرؤه البيئةُ وحدها",
                  _framework._require_upstream(["\u200e--require-upstream"], {}) is True
                  and _framework._require_upstream([], {"MIHRAB_REQUIRE_UPSTREAM": "1"}) is True
                  and _framework._require_upstream(["--shuffle"], {}) is False))

    # ‏‎--module‎: فحوصُ وحدةٍ واحدة بترتيبها أو مخلوطةً، والخلاصةُ عددُها، ولا حكمَ على إعفاءٍ عن فحصٍ لم يُشغَّل.
    saved = list(lp._checks)
    mod_a, mod_b, mod_c = ["وحدةُ أ ١", "وحدةُ أ ٢", "وحدةُ أ ٣"], ["وحدةُ ب ١"], ["وحدةُ ج ١"]
    mod_d = ["وحدةُ د ١", "وحدةُ د ٢"]   # ‏‎fx_d‎ آخرُ جزءٍ لوحدتين
    lp._checks[:] = [(n, rec(n)) for n in mod_a[:2] + mod_b + mod_a[2:] + mod_c + mod_d]
    reg = {**{n: ("lint_checks.fx_a", i) for i, n in enumerate(mod_a, 1)}, mod_b[0]: ("lint_checks.fx_b", 9),
           mod_c[0]: ("lint_checks.fx_sub.fx_c", 1), mod_d[0]: ("lint_checks.fx_sub.fx_d", 1),
           mod_d[1]: ("lint_checks.fx_other.fx_d", 1)}
    mod_runs = {}
    with tempfile.TemporaryDirectory() as mod_root:
        os.makedirs(os.path.join(mod_root, "tests", "static", "lint_checks"))
        open(os.path.join(mod_root, "tests", "static", "lint_checks", "class.py"), "w").close()
        open(os.path.join(mod_root, "tests", "static", "lint_checks", "_fx_util.py"), "w").close()
        open(os.path.join(mod_root, "tests", "static", "lint_checks", "fx_new.py"), "w").close()
        for rel in ("fx_dead.py", "my-check.py", ".hidden/x.py", "fx.dot.py"):
            p = os.path.join(mod_root, "tests", "static", "lint_checks", *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            open(p, "w").close()
        os.makedirs(os.path.join(mod_root, "tests", "static", "lint_checks", "fx_empty"))
        open(os.path.join(mod_root, "tests", "static", "lint_checks", "fx_empty", "__init__.py"), "w").close()
        real_isfile, real_isdir = os.path.isfile, os.path.isdir

        def ci_isfile(p):  # ‏نظامُ ملفّاتٍ لا يفرّق حالةَ الأحرف (ويندوز، macOS) على أيّ منصّة
            d, n = os.path.split(p)
            return real_isdir(d) and any(e.lower() == n.lower() and real_isfile(os.path.join(d, e))
                                         for e in os.listdir(d))

        def ci_isdir(p):
            d, n = os.path.split(p)
            return real_isdir(p) or (real_isdir(d) and any(e.lower() == n.lower() and real_isdir(os.path.join(d, e))
                                                           for e in os.listdir(d)))
        try:
            with mock.patch.dict(_framework._REGISTERED_AT, reg), mock.patch.object(lp, "REQUIRE_UPSTREAM", False), \
                    mock.patch.dict(lp.ASSERT_FREE_WAIVERS, {"فحصٌ زائلٌ معفًى": "x"}), \
                    mock.patch.object(lp, "_upstream_skips", ["تخطٍّ سُجّل في الاستيراد"]):
                for key, args in (("a", (None, "lint_checks.fx_a")), ("a3", (3, "lint_checks.fx_a")), ("full", (None, None))):
                    ran.clear()
                    out = io.StringIO()
                    with contextlib.redirect_stdout(out):
                        lp.main(*args)
                    mod_runs[key] = (list(ran), out.getvalue())
                replay_mod = lp._replay(3, "lint_checks.fx_a")
                of = {t: lp._module_of(t) for t in (
                    "fx_a", "lint_checks.fx_a", "tests/static/lint_checks/fx_a.py", "tests/static/lint_checks/fx_a.py:16",
                    "tests\\static\\lint_checks\\fx_a.py", "./tests/static/lint_checks/fx_a.py",
                    os.path.join(lp.ROOT, "tests", "static", "lint_checks", "fx_a.py"), "fx-a", "fx_b",
                    "fx_c", "tests/static/lint_checks/fx_sub/fx_c.py", "fx_sub", "fxa", "D:/x/y.py",
                    "_framework", "lint_patchers", "", "   ", "fx_d", "lint_checks", "tests/static/lint_checks",
                    "tests/static/lint_checks/")}
                of_new = lp._module_of("class", mod_root)
                of_util = lp._module_of("_fx_util", mod_root)
                of_plain = lp._module_of("fx_new", mod_root)
                with mock.patch.dict(sys.modules, {"lint_checks.fx_empty": types.ModuleType("lint_checks.fx_empty")}):
                    of_dir = lp._module_of("fx_empty", mod_root)
                of_hy = lp._module_of("my-check", mod_root)
                of_dot = lp._module_of("fx.dot", mod_root)
                of_hid = lp._module_of("tests/static/lint_checks/.hidden/x.py", mod_root)
                with mock.patch("os.path.isdir", ci_isdir):
                    of_dircase = lp._module_of("Fx_empty", mod_root)
                of_zz = lp._module_of("_zz_missing", mod_root)
                with mock.patch("os.path.isfile", ci_isfile):
                    of_case = lp._module_of("Class", mod_root)
                with mock.patch.dict(sys.modules, {"lint_checks.fx_dead": types.ModuleType("lint_checks.fx_dead")}):
                    of_dead = lp._module_of("fx_dead", mod_root)
                runs = {}
                for argv in (["--module", "fx_a"], ["--module", "لا_يوجد"], ["--module=fx_a"], ["--module", "fx_a", "--shuffle", "3"]):
                    ran.clear()
                    out, err = io.StringIO(), io.StringIO()
                    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
                        rc = lp._run(argv)
                    runs[" ".join(argv)] = (rc, list(ran), out.getvalue(), err.getvalue())
        finally:
            lp._checks[:] = saved
    ran_a, text_a = mod_runs["a"]
    cases.append(("‏`--module`: فحوصُ الوحدة وحدها بترتيب تسجيلها، والرأسُ مسارُ ملفّها، والخلاصةُ عددُها، ولا إعفاءَ زائلًا يُحكَم عليه",
                  ran_a == mod_a and "─── 3/3 نجحت ───" in text_a
                  and "📦 وحدةٌ واحدة: tests/static/lint_checks/fx_a.py — 3 من 7" in text_a
                  and "إعفاءٌ عن فحصٍ زائل" not in text_a and "إعفاءٌ عن فحصٍ زائل" in mod_runs["full"][1]))
    cases.append(("‏`--module`: عدّادُ ما لم يُقَس لغياب المنبع يعدّ ما تخطّته فحوصُ الوحدة، لا ما سُجّل قبلها في الاستيراد",
                  "لم يُقَس لغياب `.upstream`" not in text_a and "لم يُقَس لغياب `.upstream`: 1" in mod_runs["full"][1]))
    want3 = list(mod_a)
    random.Random(3).shuffle(want3)
    cases.append(("‏`--module` مع ‏`--shuffle 3`: الوحدةُ مخلوطةً، وسطرُ الإعادة يحمل الوحدة",
                  mod_runs["a3"][0] == want3
                  and replay_mod == "python tests/static/lint_patchers.py --module fx_a --shuffle 3"
                  and mod_runs["a3"][1].count(replay_mod) == 2))
    a_ok = ("lint_checks.fx_a", None)
    cases.append(("‏`--module`: الاسمُ المنقَّط ومسارُ الملفّ سواء — بسطره، وبشرطةٍ عكسيّة، وبـ`./`، ومطلقًا تحت الجذر، "
                  "وبشرطةٍ قصيرة",
                  all(of[t] == a_ok for t in (
                      "fx_a", "lint_checks.fx_a", "tests/static/lint_checks/fx_a.py", "tests/static/lint_checks/fx_a.py:16",
                      "tests\\static\\lint_checks\\fx_a.py", "./tests/static/lint_checks/fx_a.py",
                      os.path.join(lp.ROOT, "tests", "static", "lint_checks", "fx_a.py"), "fx-a"))
                  and of["fx_b"] == ("lint_checks.fx_b", None)))
    cases.append(("‏`--module`: آخرُ جزءٍ وحده لوحدةٍ متداخلة، ومجلّدُ وحداتٍ يسرد ما تحته",
                  of["fx_c"] == ("lint_checks.fx_sub.fx_c", None)
                  and of["tests/static/lint_checks/fx_sub/fx_c.py"] == ("lint_checks.fx_sub.fx_c", None)
                  and of["fx_sub"][0] is None and "مجلّدُ وحدات" in of["fx_sub"][1] and "  fx_sub.fx_c" in of["fx_sub"][1]))
    cases.append(("‏`--module`: وحدةٌ مجهولةٌ تقترح الأقربَ بنصّ المستخدم وتسرد الوحدات، والإطارُ بلا فحوص، ونقطةُ الدخول بلا ‏`--module`",
                  of["fxa"][0] is None and "أتقصد: fx_a" in of["fxa"][1] and "  fx_b" in of["fxa"][1]
                  and of["D:/x/y.py"][0] is None and "«D:/x/y.py»" in of["D:/x/y.py"][1]
                  and of["_framework"][0] is None and "لا يسجّل فحوصًا" in of["_framework"][1]
                  and of["lint_patchers"][0] is None and "بلا --module" in of["lint_patchers"][1]))
    cases.append(("‏`--module`: آخرُ جزءٍ لوحداتٍ عدّة يسردها ليُكتب مسارُها، لا «لا وحدة»",
                  of["fx_d"][0] is None and "وحداتٍ عدّة" in of["fx_d"][1] and "  fx_sub.fx_d" in of["fx_d"][1]
                  and "  fx_other.fx_d" in of["fx_d"][1] and "لا وحدةَ" not in of["fx_d"][1]))
    cases.append(("‏`--module`: وحدةٌ فارغة (‏`--module \"$MOD\"`) كأنّها بلا وحدة، لا «نقطةُ الدخول»",
                  all(of[t][0] is None and "بلا وحدة" in of[t][1] and "نقطة الدخول" not in of[t][1]
                      for t in ("", "   "))))
    cases.append(("‏`--module`: مجلّدُ الوحدات كلِّها يُقال عنه ذلك، بشرطةٍ في آخره أو بدونها",
                  all(of[t][0] is None and "مجلّدُ الوحدات كلِّها" in of[t][1]
                      and "\n  python tests/static/lint_patchers.py" in of[t][1]
                      for t in ("lint_checks", "tests/static/lint_checks", "tests/static/lint_checks/"))))
    cases.append(("‏`--module`: ملفٌّ في lint_checks/ لا يكتشفه L0 (اسمُه محجوز) يُقال عنه ذلك، لا «لا وحدة»",
                  of_new[0] is None and "لا يكتشفه L0" in of_new[1] and "كلمةٌ محجوزة" in of_new[1]
                  and "\n  python tests/static/lint_patchers.py" in of_new[1] and "import lint_checks" not in of_new[1]))
    cases.append(("‏`--module`: وحدةُ موضوعٍ محمَّلةٌ لم تسجّل فحصًا يُقال لها @check، لا «إطارٌ أو مساعد»",
                  of_dead[0] is None and "لم تسجّل فحصًا: أضِف إليها @check" in of_dead[1]
                  and "إطارٌ أو مساعد" not in of_dead[1] and "\n  python tests/static/lint_patchers.py" in of_dead[1]))
    cases.append(("‏`--module _framework`: «إطارٌ أو مساعد»، لا «أضِف @check»",
                  of["_framework"][0] is None and "إطارٌ أو مساعد" in of["_framework"][1] and "أضِف" not in of["_framework"][1]))
    cases.append(("‏`--module`: مجلّدٌ لا وحدةَ تحته سجّلت فحصًا يُقال عنه ذلك، لا «لم تسجّل فحصًا: أضِف @check»",
                  of_dir[0] is None and "مجلّدٌ في lint_checks/ لا وحدةَ تحته" in of_dir[1]
                  and "@check" not in of_dir[1] and "\n  python tests/static/lint_patchers.py" in of_dir[1]))
    cases.append(("‏`--module`: ملفٌّ اسمُه سليمٌ ولا يُكتشَف لا يُقال إنّ اسمَه محجوز",
                  of_plain[0] is None and "لا يكتشفه L0" in of_plain[1] and "محجوزة" not in of_plain[1]
                  and "\n  python tests/static/lint_patchers.py" in of_plain[1]))
    cases.append(("‏`--module`: الاسمُ بحالة أحرفٍ أخرى «لا وحدة»، ولو كان نظامُ الملفّات لا يفرّق الحالة",
                  of_case[0] is None and "لا وحدةَ فحوصٍ" in of_case[1] and "لا يكتشفه" not in of_case[1]))
    cases.append(("‏`--module`: مساعدٌ لا ملفَّ له «لا وحدة»، لا «إطارٌ أو مساعد»",
                  of_zz[0] is None and "لا وحدةَ فحوصٍ" in of_zz[1] and "إطارٌ أو مساعد" not in of_zz[1]))
    cases.append(("‏`--module`: ملفٌّ بشرطةٍ أو في مجلّدٍ يبدأ بنقطة يُقال إنّه لا يُكتشَف وأيُّ جزءٍ به، لا «لا وحدة»",
                  of_hy[0] is None and "لا يكتشفه L0" in of_hy[1] and "«my-check»" in of_hy[1]
                  and of_hid[0] is None and "لا يكتشفه L0" in of_hid[1] and "«.hidden»" in of_hid[1]
                  and of_dot[0] is None and "لا يكتشفه L0" in of_dot[1] and "«fx.dot»" in of_dot[1]))
    cases.append(("‏`--module`: مجلّدٌ بحالة أحرفٍ أخرى «لا وحدة»، ولو كان نظامُ الملفّات لا يفرّق الحالة",
                  of_dircase[0] is None and "لا وحدةَ فحوصٍ" in of_dircase[1] and "مجلّدٌ" not in of_dircase[1]))
    cases.append(("‏`--module`: مساعدٌ لم يستورده أحدٌ بعد «إطارٌ أو مساعد»، لا «لا يكتشفه L0»",
                  of_util[0] is None and "إطارٌ أو مساعد" in of_util[1] and "لا يكتشفه" not in of_util[1]))
    r_ok, r_bad, r_eq, r_sh = (runs[k] for k in ("--module fx_a", "--module لا_يوجد", "--module=fx_a",
                                                 "--module fx_a --shuffle 3"))
    cases.append(("‏`_run`: سطرُ الأوامر يصل `main` بالوحدة والبذرة، ووحدةٌ مجهولةٌ تخرج بـ2 بلا الاستعمال كلِّه",
                  r_ok[1] == mod_a and "📦 وحدةٌ واحدة: tests/static/lint_checks/fx_a.py" in r_ok[2]
                  and r_sh[1] == want3
                  and r_bad[0] == 2 and r_bad[1] == [] and "لا وحدةَ فحوصٍ باسم «لا_يوجد»" in r_bad[3]
                  and "الاستعمال:" not in r_bad[3] and "\n  python tests/static/lint_patchers.py --help" in r_bad[3]
                  and r_eq[0] == 2 and "\n  python tests/static/lint_patchers.py --module fx_a" in r_eq[3]
                  and "الاستعمال:" not in r_eq[3] and "\n  python tests/static/lint_patchers.py --help" in r_eq[3]))
    cases.append(("الوسائط: ‏`--module <وحدة>` في أيّ موضع ومع ‏`--shuffle` قبله أو بعده",
                  lp._cli(["--module", "build.patch_config_folder"]) == ("module", ("build.patch_config_folder", None))
                  and lp._cli(["--module", "build.patch_config_folder", "--shuffle", "3"]) == ("module", ("build.patch_config_folder", 3))
                  and lp._cli(["--shuffle", "3", "--module", "build.patch_config_folder"]) == ("module", ("build.patch_config_folder", 3))
                  and lp._cli(["--require-upstream", "--module", "x"]) == ("module", ("x", None))
                  and usage(["--module", "a", "--shuffle", "x"], "غيرُ سالب")))
    cases.append(("الوسائط: ‏`--module` بلا وحدةٍ يوقف بمثال، و‏`--module -h` مساعدة، و‏`--module=x` يُصحَّح بأمرٍ يُنسخ",
                  usage(["--module"], "بلا وحدة") and usage(["--module", "--shuffle"], "بلا وحدة")
                  and lp._cli(["--module", "-h"]) == ("help", None) and lp._cli(["--module", "--help"]) == ("help", None)
                  and lp._cli(["--module=build.patch_config_folder"])[0] == "hint" and "--module build.patch_config_folder" in lp._cli(["--module=build.patch_config_folder"])[1]
                  and lp._cli(["--module="]) == ("hint", lp._NO_MODULE)))
    glued_full = lp._cli(["--require-upstream", "--module=build.patch_config_folder", "--shuffle", "5"])
    cases.append(("الوسائط: ‏`--module=x` يقترح الأمرَ كلَّه بوسائطه الأخرى في مواضعها، إلّا أن يبقى فيه خطأ فيُقال",
                  glued_full[0] == "hint" and glued_full[1].endswith(
                      "\n  python tests/static/lint_patchers.py --require-upstream --module build.patch_config_folder --shuffle 5")
                  and lp._cli(["--module=a", "--where", "x"]) == ("hint", "لا يجتمع --module مع --where")
                  and lp._cli(["--module=a", "--module=b"]) == ("hint", "--module مرّتين: وحدةٌ واحدةٌ لكلّ تشغيل")))
    cases.append(("الوسائط: ‏`--module` مرّتين يوقف: وحدةٌ واحدةٌ لكلّ تشغيل",
                  usage(["--module", "a", "--module", "b"], "مرّتين")))
    cases.append(("الوسائط: ‏`--module` لا يجتمع مع ‏`--where` ولا ‏`--help`",
                  usage(["--module", "a", "--where", "x"], "لا يجتمع --module مع --where")
                  and usage(["--module", "a", "-h"], "لا يجتمع --module مع --help")))
    # ‏والطريقُ كلُّه في عمليّةٍ منفصلة: ‏`--module build.patch_config_folder` الحقيقيّ يشغّل بعضَ الفحوص لا كلَّها (ثانيتان).
    env = {**os.environ, "PYTHONIOENCODING": "utf-8", "MIHRAB_REQUIRE_UPSTREAM": ""}
    sub_ok = subprocess.run([sys.executable, ENTRY, "--module", "build.patch_config_folder"], capture_output=True, text=True,
                            encoding="utf-8", env=env, timeout=300)
    sub_bad = subprocess.run([sys.executable, ENTRY, "--module", "لا_يوجد"], capture_output=True, text=True,
                             encoding="utf-8", env=env, timeout=300)
    summary = re.search(r"─── (\d+)/(\d+) نجحت ───", sub_ok.stdout)
    cases.append(("‏`--module build.patch_config_folder` في عمليّةٍ منفصلة: رأسُ الوحدة، وفحوصُها وحدها لا L0 كلُّه، ومجهولٌ ⇒ ‎2‎",
                  sub_ok.returncode == 0 and "📦 وحدةٌ واحدة: tests/static/lint_checks/build/patch_config_folder.py" in sub_ok.stdout
                  and summary is not None and 0 < int(summary.group(2)) < len(lp._checks)
                  and sub_bad.returncode == 2 and "لا وحدةَ فحوصٍ باسم" in sub_bad.stderr))

    # ‏و`main()` نفسُه يطبع الموضعَ: فحصٌ فاشل، وفحصٌ صامت (بلا توكيد) في قائمة شاهد التفعيل.
    saved = list(lp._checks)

    def boom():
        raise AssertionError("سبب")
    lp._checks[:] = [(icon, boom), (entry_check, lambda: None)]
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out):
            rc_main = lp.main()
    finally:
        lp._checks[:] = saved
    text = out.getvalue()
    cases.append(("‏`main()`: سطرُ ‎❌‎ وقائمةُ شاهد التفعيل يطبعان موضعَ الفحص على سطرٍ وحده",
                  rc_main == 1 and lp._fail_lines(icon, AssertionError("سبب")) in text
                  and lp._silent_lines(entry_check) in text and "\n         ← tests/static/lint_patchers.py:" in text))
    try:
        unregistered = lp._fail_lines("لا-مسجَّلَ-بهذا-الاسم", AssertionError("x"))
    except Exception as e:  # noqa: BLE001
        unregistered = f"انهار: {type(e).__name__}"
    cases.append(("فحصٌ أُضيف إلى `_checks` بلا `check(...)` يُطبَع بلا موضعٍ لا بانهيار",
                  "غيرُ مسجَّل" in unregistered))
    try:
        with mock.patch.object(lp.os.path, "relpath", side_effect=ValueError("path is on mount 'C:', start on mount 'D:'")):
            far = lp._check_at(entry_check)
    except ValueError:
        far = "انهار"
    cases.append(("موضعُ فحصٍ على قرصٍ غيرِ قرص المستودع مسارُه كاملًا، لا انهيار",
                  far.startswith(lp.__file__.replace(os.sep, "/") + ":")))
    cases.append(("الوسائط: ‏`--require-upstream` يُقبَل، والكلماتُ بعد `--where` نصٌّ واحد، ‏`--help` مساعدة، "
                  "والمجهولُ يوقف",
                  lp._cli([]) == ("main", None) and lp._cli(["--require-upstream"]) == ("main", None)
                  and lp._cli(["--where"]) == ("where", "") and lp._cli(["--where", "رقعة", "منبع"]) == ("where", "رقعة منبع")
                  and lp._cli(["--require-upstream", "--where", "x"]) == ("where", "x")
                  and lp._cli(["-h"]) == ("help", None) and lp._cli(["--help"]) == ("help", None)
                  and lp._cli(["--where", "-h"]) == ("help", None)
                  and usage(["--help", "x"], "زائد", "x")
                  and usage(["--wher"], "غيرُ مفهوم", "--wher") and usage(["x", "--where"], "غيرُ مفهوم: x")))

    # ‏‎--jobs‎: الفحوصُ على عمليّاتٍ حقيقيّة، والحكمُ حكمُ التشغيل المتتالي [TST-04].
    cases.append(("الوسائط: ‏`--jobs` بعددٍ أو بلا عدد، قبل ‏`--shuffle` أو بعده، ويحمل بذرتَه",
                  lp._cli(["--jobs"]) == ("jobs", (lp.JOBS, None)) and lp._cli(["--jobs", "2"]) == ("jobs", (2, None))
                  and lp._cli(["--jobs", "--shuffle", "5"]) == ("jobs", (lp.JOBS, 5))
                  and lp._cli(["--shuffle", "5", "--jobs", "3"]) == ("jobs", (3, 5))
                  and lp._cli(["--require-upstream", "--jobs", "2"]) == ("jobs", (2, None))
                  and lp._cli(["--jobs", "--help"]) == ("help", None)))
    cases.append(("الوسائط: ‏`--jobs` بعددٍ خارجَ المدى أو غيرِ لاتينيّ، أو مرّتين، أو مع ‏`--module` و‏`--where` يوقف بسببه",
                  usage(["--jobs", "0"], "من 1 إلى 61", "«0»") and usage(["--jobs", "-1"], "«-1»") and usage(["--jobs", "٤"], "لاتينيّة")
                  and usage(["--jobs", "2", "--jobs", "3"], "مرّتين")
                  and usage(["--jobs", "62"], "«62»") and lp._cli(["--jobs", "61"]) == ("jobs", (61, None))
                  and usage(["--module", "x", "--jobs"], "مع --module") and usage(["--jobs", "--where", "x"], "مع --where")))
    (rc_mix, mix), (rc_die, die), (rc_all, alldie), (rc_late, late), (_rc, ordered) = jobs_runs(
        [("mix", ["--jobs", "2", "--shuffle", "0"]), *((k, ["--jobs", "2"]) for k in ("die", "alldie", "late", "order"))])
    cases.append(("‏`--jobs 2`: فحصان ينتظر كلٌّ منهما الآخر ينجحان معًا، وسطرُ كلِّ فحصٍ يُطبع مرّةً بما طبعه قبله",
                  mix.count("✅ لقاء أ") == 1 and mix.count("✅ لقاء ب") == 1 and mix.count("طُبع في الفحص\n  ✅ سليم\n") == 1
                  and mix.count("طُبع في الفحص") == 2 and "على 2 من العمليّات معًا" in mix and "ببذرة 0 — أعِده متتاليًا بـ" in mix))
    cases.append(("‏`--jobs 2`: الفاشلُ والصامتُ والمتخطّى والإعفاءُ الزائدُ يقولها كما يقولها المتتالي، والخروجُ 1",
                  rc_mix == 1 and "❌ فاشل" in mix and "سببُ الفشل" in mix and "─── 6/7 نجحت ───" in mix
                  and "شاهدُ التفعيل: 1 فحصًا" in mix and "لم يُقَس لغياب `.upstream`: 1" in mix
                  and "إعفاءٌ عن فحصٍ مشهود: «معفًى مشهود»" in mix and "--module <المسار>" in mix
                  and re.search(r"❌ فاشل\n       ← .*fx_jobs\.py:\d+\n", mix) is not None))
    cases.append(("‏`--jobs 2`: عمليّةٌ ماتت يفشل بها فحصُها باسمه، وتُتمّ الأخرى ما بقي",
                  rc_die == 1 and "❌ يموت" in die and "ماتت عمليّتُه" in die and "─── 2/3 نجحت ───" in die
                  and "✅ سليم ١" in die and "✅ سليم ٢" in die))
    cases.append(("‏`--jobs 2`: ماتت العمليّاتُ كلُّها ⇒ ما لم يُشغَّل يفشل باسمه، لا خضرةَ به",
                  rc_all == 1 and "❌ لا يُبلَغ" in alldie and "لم يُشغَّل" in alldie and "─── 0/3 نجحت ───" in alldie))
    cases.append(("‏`--jobs 2`: عمليّةٌ ماتت قبل أن تردّ خلاصتَها ⇒ تقولها الخلاصةُ بعد «نجحت» والخروجُ 1",
                  rc_late == 1 and "─── 2/2 نجحت ───" in late
                  and "❌ 2 من العمليّات ماتت قبل أن تردّ خلاصتَها" in late.split("─── 2/2 نجحت ───")[-1]))
    cases.append(("‏`--jobs 2`: الصامتةُ بترتيب الفحوص لا بترتيب انتهاء العمليّات",
                  0 < ordered.rfind("       صامت ١\n") < ordered.rfind("       صامت ٢\n")))

    got = [dead_before_give(e) for e in (EOFError(), BrokenPipeError())]
    cases.append(("‏`--jobs`: عمليّةٌ ماتت قبل أن تستلم فحصَها يفشل بها فحصُها باسمه، وما بعده لم يُشغَّل باسمه"
                  + ("" if got == [(2, True)] * 2 else f" — رأى: {got}"), got == [(2, True)] * 2))
    loud = [type(e).__name__ for e in (EOFError(), KeyboardInterrupt(), BrokenPipeError()) if worker_escapes(e)]
    cases.append(("العمليّةُ العاملة في `--jobs` تنتهي بصمتٍ عند موت الأب وCtrl+C" + (f" — خرج منها: {loud}" if loud else ""),
                  not loud))
    try:
        why = _in_parallel_contract() or ""
    except (AssertionError, RuntimeError) as e:
        why = f" — {e}"
    cases.append((f"تشغيلاتُ bash المتوازية تعود بترتيب نداءاتها كلِّها، واستثناؤها يصعد، و‏MIHRAB_L0_JOBS يُقرأ أو يحمرّ [TST-06]{why}",
                  not why))

    name = lp._checks[0][0]
    cases.append(("فحصٌ باسمٍ مسجَّلٍ يحمرّ ولو بكائنِ نصٍّ آخر",
                  raises(lambda: lp.check("".join(list(name))), "مسجَّلٌ مرّتين")))
    cases.append(("تحميلٌ ثانٍ لنقطة الدخول في العمليّة نفسها يحمرّ",
                  raises(lambda: load("_lint_patchers_again", ENTRY), "محمَّلةٌ مرّتين")))
    # ‏ويبقى الأوّلُ مسجَّلًا: ‏`patched` المستدعى من وحدة موضوع يبدّل في فضاء نقطة الدخول التي تجري فحوصُها.
    cases.append(("بعد التحميل الثاني تبقى نقطةُ الدخول الأولى ما يراه `patched`",
                  [s is vars(lp) for m, s, _ in _framework._lint_spaces() if m == "lint_patchers"] == [True]))

    bad = sum(not ok for _, ok in cases)
    if miss:
        print("     صيغٌ أخطأها الكاشف: " + " | ".join(miss))
    print(f"─── {len(cases) - bad}/{len(cases)} ───")
    return 1 if bad else 0


if __name__ == "__main__":
    # ‏انهيارٌ داخل حالةٍ (دفاعٌ آخرُ في patched رفع خطأَه) سطرُ فشلٍ يُقرأ، لا أثرٌ يضيع في المكدّس.
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001
        print(f"  ❌ انهار الاختبار: {type(e).__name__}: {e}")
        sys.exit(1)
