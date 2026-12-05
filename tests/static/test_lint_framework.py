# -*- coding: utf-8 -*-
"""إطارُ L0 بعد تقسيمه إلى lint_checks/ [TST-04]: ‏`patched()`، وكاشفُ الإسناد المباشر، وتسجيلُ الفحص.

‏`patched(ROOT=…)` هو الطريقُ الوحيد لاختبارٍ يبدّل اسمًا مشتركًا: الاسمُ نسخةٌ في كلّ وحدة، فالإسنادُ
المباشر يترك الدالّةَ المنقولة على الجذر الحقيقيّ ويخضرّ الاختبار بلا قياس. فيُقاس هنا:

  - يبدّل في نقطة الدخول و`core` ووحدةِ الموضوع معًا، وثابتًا تُعرِّفه وحدةُ موضوع، ويُفرغ ذاكرةَ urls.py؛
  - ويعيد كلَّ شيء: بعد الكتلة، وبعد استثناء، وفي وحدةٍ استُوردت داخلها، وما بُدِّل قبل اسمٍ مرفوض؛
  - بالمصدر لا بالهويّة: وحدةٌ تُعرِّف الاسمَ نفسَه أو تحمل `False` نفسَه لنفسها لا تُمسّ؛
  - ويرفض اسمًا لا وجود له، ونسخةً انجرفت عن مُعرِّفها (أُسنِدت مباشرةً).

ومعه كاشفُ `_patch_assignments` على صيغ الإسناد كلّها وعلى أيّ اسمٍ للوحدة، وأنّ تحميلًا ثانيًا
لنقطة الدخول في العمليّة نفسها يحمرّ بدلَ أن يشغّل فحوصَها مرّتين.

    python tests/static/test_lint_framework.py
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
ENTRY = os.path.join(HERE, "lint_patchers.py")


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


lp = load("_lint_patchers", ENTRY)
core, product = sys.modules["lint_checks.core"], sys.modules["lint_checks.product"]
# ‏يُحسب قبل أيّ تبديل: حالةٌ لا تُعيد `ROOT` لا تُسقط ما بعدها بمسارٍ غائب.
ANCHORS = os.path.join(lp.ROOT, "tests", "meta", "mutant_anchors.py")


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
    real, real_req, real_must = core.ROOT, core.REQUIRE_UPSTREAM, product.MUST_DECLARE_URLS
    cases = Cases()
    with tempfile.TemporaryDirectory() as tmp:
        fresh = os.path.join(tmp, "جذر")  # ‏جذرٌ لا `.upstream` فيه ولا urls.py
        os.makedirs(fresh)
        own = fake_module(tmp, "lint_checks._own_case", "ROOT = 'لي'\nREQUIRE_UPSTREAM = False\n")
        core._urls_mod()  # ‏مخزونٌ قبل الكتلة: يجب أن يُفرَغ فيها ويعود بعدها
        cached = core._URLS_MOD
        try:
            with lp.patched(ROOT=fresh, REQUIRE_UPSTREAM=True):
                cases.append(("يبدّل ROOT في نقطة الدخول وcore ووحدةِ الموضوع معًا",
                              lp.ROOT == core.ROOT == product.ROOT == fresh))
                cases.append(("ودالّةُ core تقرأ المبدَّل (‏`_upstream` تحت الجذر المؤقّت)",
                              raises(lambda: core._upstream("patches", "x"), "والمنبعُ مطلوب")))
                cases.append(("ويُفرغ ذاكرةَ urls.py فتُقرأ من الجذر المبدَّل", core._URLS_MOD is None))
                cases.append(("لا يمسّ وحدةً تُعرِّف ROOT وتحمل False لنفسها (المصدرُ لا الهويّة)",
                              own.ROOT == "لي" and own.REQUIRE_UPSTREAM is False))
                late = fake_module(tmp, "lint_checks._late_case", "from lint_checks.core import ROOT\n")
                cases.append(("وحدةٌ تُستورَد داخل الكتلة تأخذ المبدَّل", late.ROOT == fresh))
        finally:
            del sys.modules["lint_checks._own_case"]
        cases.append(("يعيد الأسماءَ بعد الكتلة إلى أصلها",
                      lp.ROOT == core.ROOT == product.ROOT == real
                      and core.REQUIRE_UPSTREAM is lp.REQUIRE_UPSTREAM is real_req))
        cases.append(("ويعيد ذاكرةَ urls.py كما كانت", core._URLS_MOD is cached))
        cases.append(("ويعيد الوحدةَ التي استُوردت داخل الكتلة", late.ROOT == real))
        cases.append(("ولا يمسّ الوحدةَ التي تُعرِّف ROOT لنفسها بعد الكتلة", own.ROOT == "لي"))
        del sys.modules["lint_checks._late_case"]

        try:
            with lp.patched(ROOT=fresh):
                raise KeyError("x")
        except KeyError:
            pass
        cases.append(("ويعيدها ولو رُمي استثناءٌ داخل الكتلة", core.ROOT == product.ROOT == real))

        with lp.patched(MUST_DECLARE_URLS={}):
            in_product = product.MUST_DECLARE_URLS == {}
        cases.append(("يبدّل ثابتًا تُعرِّفه وحدةُ موضوع، ويعيده",
                      in_product and product.MUST_DECLARE_URLS is real_must))

        cases.append(("يرفض اسمًا لا وجود له (لا تبديلَ لا يفعل شيئًا)",
                      raises(lambda: lp.patched(ROOT=fresh, R00T=fresh).__enter__(), "R00T")))
        cases.append(("وما بُدِّل قبل الاسم المرفوض يعود", core.ROOT == product.ROOT == lp.ROOT == real))

        product.ROOT = "".join(list(real))  # ‏مساوٍ لا هو: نسخةٌ أُسنِدت مباشرةً
        try:
            cases.append(("نسخةٌ انجرفت عن مُعرِّفها تحمرّ (لا يُعرَف أيُّها يُقاس)",
                          raises(lambda: lp.patched(ROOT=fresh).__enter__(), "انجرفت")))
        finally:
            product.ROOT = real

    shared = lp._shared_names()
    forms = {
        "lp.ROOT = t": 1, "core.ROOT = t": 1, "L.ROOT = t": 1, "lp.core.ROOT = t": 1,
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
        "mock.patch('lint_checks.core.ROOT', v)": 1,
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

    def anchors(entries):
        with tempfile.TemporaryDirectory() as root:
            os.makedirs(os.path.join(root, "tests", "meta"))
            with open(os.path.join(root, "a.txt"), "w", encoding="utf-8") as f:
                f.write("مرّة\nمكرَّر مكرَّر\n")
            with open(os.path.join(root, "tests", "meta", "mutants.json"), "w", encoding="utf-8") as f:
                f.write(lp.json.dumps({"mutants": [dict(id=i, file=fl, old=o) for i, fl, o in entries]}))
            bad, seen, _ = anchors_mod.problems(root)
            return " ".join(bad), seen
    ok_one = anchors([("m-ok", "a.txt", "مرّة"), ("m-up", ".upstream/x.txt", "x")])
    bad, seen = anchors([("m-ok", "a.txt", "مرّة"), ("m-gone", "a.txt", "زال"),
                         ("m-twice", "a.txt", "مكرَّر"), ("m-nofile", "b.txt", "x")])
    cases.append(("سجلُّ الطفرات: وسمٌ مفردٌ يمرّ، والغائبُ والمكرَّرُ والملفُّ الغائبُ تُعدّ بأسمائها",
                  ok_one == ("", 1) and seen == 4 and "m-ok" not in bad
                  and all(i in bad for i in ("m-gone", "m-twice", "m-nofile"))))
    with tempfile.TemporaryDirectory() as root:
        os.makedirs(os.path.join(root, "tests", "meta"))
        with open(os.path.join(root, "tests", "meta", "mutants.json"), "w", encoding="utf-8") as f:
            f.write('{"mutants": []}')
        anchors_mod.ROOT = root
        with contextlib.redirect_stdout(io.StringIO()):
            empty_rc = anchors_mod.main()
    cases.append(("وسجلٌّ لا طفرةَ فيه يُفشِل السكربتَ (لا يُقرأ كما يُظنّ)", empty_rc == 1))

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
                    "from lint_checks.core import check\n\n\n@check('فحصُ مساعد')\ndef f():\n    pass\n")
        try:
            cases.append(("مساعدٌ يسجّل فحصًا يحمرّ (لا موضعَ له في الترتيب)",
                          raises(lp._lint_checks_wired, "يسجّل فحوصًا")))
        finally:
            del sys.modules["lint_checks._helper_case"]
            lp._checks[:] = [c for c in lp._checks if c[0] != "فحصُ مساعد"]
            core._REGISTERED_AT.pop("فحصُ مساعد", None)

    name = lp._checks[0][0]
    cases.append(("فحصٌ باسمٍ مسجَّلٍ يحمرّ ولو بكائنِ نصٍّ آخر",
                  raises(lambda: lp.check("".join(list(name))), "مسجَّلٌ مرّتين")))
    cases.append(("تحميلٌ ثانٍ لنقطة الدخول في العمليّة نفسها يحمرّ",
                  raises(lambda: load("_lint_patchers_again", ENTRY), "مسجَّلٌ مرّتين")))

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
