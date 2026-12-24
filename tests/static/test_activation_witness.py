# -*- coding: utf-8 -*-
"""شاهدُ التفعيل في lint_patchers.py يتتبّع **الوحدات** لا ملفَّه وحده [TST-03].

‏`main()` يعدّ الفحصَ «صامتًا» إن نجح ولم يُنفّذ توكيدًا واحدًا. كان يتتبّع `__file__` وحده، فلو
نُقل فحصٌ إلى وحدةٍ أخرى (تقسيمُ الملفّ حسب الموضوع، شرطٌ في tests/README.md) لأُعلن صامتًا زورًا،
ولدفع ذلك إلى إعفاءٍ يُعمي الشاهد. فيُقاس هنا بفحوصٍ معرَّفةٍ في وحداتٍ مؤقّتة، كلٌّ بحالته:
مشهودٌ ما نفّذ توكيدًا في ملفٍّ متتبَّع (مباشرةً، أو عبر مساعدٍ أو مولِّدٍ أو نداءٍ راجعٍ من المكتبة
القياسيّة، أو في وحدةٍ حُذفت بعد تنفيذها، أو بمسارٍ نسبيّ أو بحالة أحرفٍ أخرى على ويندوز)، وصامتٌ
ما سواه (بلا توكيد، أو خارج الجذور ولو في مجلّدٍ شقيقٍ يشاركها البادئة، أو في مصدرٍ ليس ‎.py).

    python tests/static/test_activation_witness.py
"""
import contextlib
import importlib.util
import io
import os
import sys
import tempfile
import threading
from pathlib import Path

sys.dont_write_bytecode = True  # ‏لا ‎__pycache__ لـlint_patchers.py من هذا الاختبار
for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("_lint_patchers", os.path.join(HERE, "lint_patchers.py"))
lp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lp)

CHECKS_PY = '''
def with_assert():
    seen = [1]
    assert seen, "وُجد ما يُفحص"


def without_assert():
    return 1
'''
# ‏توكيدُ `must` على السطر نفسِه الذي يُنفّذه `without_assert` (‏`return 1`): لو رجع الشاهدُ إلى رقم
# السطر وحده بلا ملفّه، لشهد `w-none` (يمرّ بالملفّين) بتوكيد المساعد. يتوكّد `main()` هنا هذا التصادمَ قبل القياس.
HELPER_PY = '''
def key_must(v):
    assert v, "النداءُ الراجعُ يشهد"
    return v


def must(v):
    assert v, "المساعدُ يشهد"


def gen():
    yield 1
    assert True, "المولِّدُ يشهد"


def multi(v):
    assert (
        v
    ), "التوكيدُ المكسورُ على أسطرٍ يشهد"


def paren(v):
    assert(v)


def plain():
    return 0
'''
VANISH_PY = '''
def must():
    assert True, "وحدةٌ تُحذف بعد تنفيذها تشهد"
'''


def load(path, name, text=None, as_path=None):
    if text is not None:
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
    s = importlib.util.spec_from_file_location(name, as_path or path)
    m = importlib.util.module_from_spec(s)
    s.loader.exec_module(m)
    return m


def lines_of(path, needle):
    with open(path, encoding="utf-8") as f:
        return {i + 1 for i, ln in enumerate(f) if needle in ln}


def silent_of(out):
    """أسماءُ الفحوص تحت سطر «شاهدُ التفعيل» في خرج main()."""
    names, inside = set(), False
    for ln in out.splitlines():
        if "شاهدُ التفعيل" in ln:
            inside = True
            continue
        if inside:
            if not ln.startswith("       "):
                break
            names.add(ln.strip())
    return names


def main():
    saved = list(lp._checks), list(lp.WITNESS_ROOTS), dict(lp.ASSERT_FREE_WAIVERS)
    assert_lines = lp._assert_lines  # ‏قبل try: يستعيده finally ولو فشل ما قبل تبديله
    tests_root = os.path.normcase(os.path.join(lp.ROOT, "tests"))
    default_roots = {os.path.normcase(r) for r in lp.WITNESS_ROOTS}
    cwd = os.getcwd()
    with tempfile.TemporaryDirectory() as tmp:
        tracked, sibling = os.path.join(tmp, "tracked"), os.path.join(tmp, "tracked_far")
        os.makedirs(tracked)
        os.makedirs(sibling)
        checks = load(os.path.join(tracked, "checks_mod.py"), "_w_checks", CHECKS_PY)
        helper_path = os.path.join(tracked, "helper_mod.py")
        helper = load(helper_path, "_w_helper", HELPER_PY)
        far = load(os.path.join(sibling, "far_mod.py"), "_w_far", CHECKS_PY)
        txt = os.path.join(tracked, "fake_src.txt")
        with open(txt, "w", encoding="utf-8") as f:
            f.write("assert True\n")
        # ‏حالةُ الأحرف: ويندوز لا يفرّق بينها، فالمسارُ نفسُه بأحرفٍ كبيرة ملفٌّ متتبَّع.
        upper = load(os.path.join(tracked, "case_mod.py"), "_w_case", VANISH_PY,
                     as_path=os.path.join(tracked.upper(), "case_mod.py") if os.name == "nt" else None)
        os.chdir(tracked)  # ‏`<string>` يصير تحته بـabspath، والمسارُ النسبيُّ ينحلّ منه
        try:
            rel = load("rel_mod.py", "_w_rel", VANISH_PY)

            def in_thread():
                t = threading.Thread(target=helper.must, args=(True,))
                t.start()
                t.join()

            def vanish():
                p = os.path.join(tracked, "vanish_mod.py")
                load(p, "_w_vanish", VANISH_PY).must()
                os.remove(p)

            lp._checks[:] = [
                ("w-assert", checks.with_assert),
                ("w-helper", lambda: helper.must(True)),
                # ‏يمرّ بملفَّي التصادم كليهما (‏`plain` بلا توكيد): رقمُ سطرٍ بلا ملفّه يُشهده زورًا.
                ("w-none", lambda: (checks.without_assert(), helper.plain())),
                ("w-sibling", far.with_assert),
                ("w-gen", lambda: list(helper.gen())),
                ("w-callback", lambda: sorted([2, 1], key=helper.key_must)),
                ("w-multi", lambda: helper.multi(True)),
                ("w-paren", lambda: helper.paren(True)),
                ("w-vanish", vanish),
                ("w-rel", rel.must),
                ("w-case", upper.must),
                ("w-txt", lambda: exec(compile(Path(txt).read_text(encoding="utf-8"), txt, "exec"), {})),
                ("w-string", lambda: exec(compile("assert True", "<string>", "exec"), {})),
                ("w-waived", checks.with_assert),
                # ‏التوكيدُ نفسُه الذي شهد لـ`w-helper`: الموضعُ الذي أُطفئ بعد أوّل حدثٍ يُعاد قبل كلّ فحص.
                ("w-helper-again", lambda: helper.must(True)),
                ("w-thread", in_thread),
            ]
            n = len(lp._checks)
            lp.WITNESS_ROOTS.append(tracked)
            lp.ASSERT_FREE_WAIVERS["w-waived"] = "إعفاءٌ لفحصٍ صار مشهودًا"
            # ‏أسطرُ حلقة التشغيل (‏_execute) نفسِها تُعَدّ توكيداتٍ هنا: لو سجّلها الشاهدُ (يرى الإطارَ الجاري) لشهد ‏`w-none` بها.
            main_code = lp._execute.__code__
            main_lines = {ln for _s, _e, ln in main_code.co_lines() if ln}
            lp_file = os.path.normcase(main_code.co_filename)
            lp._assert_lines = lambda f: assert_lines(f) | (main_lines if os.path.normcase(f) == lp_file else set())
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                rc = lp.main()
        finally:
            lp._assert_lines = assert_lines
            os.chdir(cwd)
            lp._checks[:], lp.WITNESS_ROOTS[:] = saved[0], saved[1]
            lp.ASSERT_FREE_WAIVERS.clear()
            lp.ASSERT_FREE_WAIVERS.update(saved[2])
        collide = lines_of(helper_path, "assert v, \"المساعدُ") & lines_of(
            os.path.join(tracked, "checks_mod.py"), "return 1")
    # ‏ما تركه main() على المُعرِّفات الستّة: أحداثُها، ونداءُ السطر (يُعيده ‏register_callback القديمَ، ثمّ يُعاد كما كان).
    monitor_left = []
    for i in range(6):
        if sys.monitoring.get_tool(i) is not None:  # ‏محجوزٌ لأداةٍ أخرى (مُغطٍّ): نداؤها لها لا لنا
            monitor_left.append((0, None))
            continue
        prev = sys.monitoring.register_callback(i, sys.monitoring.events.LINE, None)
        sys.monitoring.register_callback(i, sys.monitoring.events.LINE, prev)
        monitor_left.append((sys.monitoring.get_events(i), prev))
    out = buf.getvalue()
    got = silent_of(out)
    cases = [
        ("الجذرُ الافتراضيّ ‏tests/ كلُّه لا ‏tests/static وحده", tests_root in default_roots),
        ("المجلّدُ المؤقّت خارج ‏tests/ (وإلّا انقلبت حالةُ «خارج الجذور»)",
         not os.path.normcase(tmp).startswith(tests_root + os.sep)),
        ("توكيدُ المساعد وسطرُ ‏`return 1` على رقمٍ واحد (المفتاحُ ملفٌّ وسطر)", bool(collide)),
        ("فحصٌ في وحدةٍ متتبَّعة يُنفّذ توكيدًا ⇒ مشهود", "w-assert" not in got),
        ("توكيدٌ في مساعدٍ بوحدةٍ ثانية ⇒ مشهود", "w-helper" not in got),
        ("فحصٌ بلا توكيد ⇒ صامت، ولو شارك رقمُ سطره توكيدًا في ملفٍّ آخر", "w-none" in got),
        ("أسطرُ حلقة التشغيل نفسِها لا تشهد لفحص (تُعَدّ هنا توكيدات)", "w-none" in got and bool(main_lines)),
        ("مجلّدٌ شقيقٌ يشارك الجذرَ بادئتَه ⇒ صامت", "w-sibling" in got),
        ("توكيدٌ في مولِّد ⇒ مشهود", "w-gen" not in got),
        ("توكيدٌ في نداءٍ راجعٍ من المكتبة القياسيّة ⇒ مشهود", "w-callback" not in got),
        ("توكيدٌ مكسورٌ على أسطر ⇒ مشهود", "w-multi" not in got),
        ("‏`assert(v)` بلا مسافة ⇒ مشهود", "w-paren" not in got),
        ("وحدةٌ حُذفت بعد تنفيذها ⇒ مشهودة بلا ❌ زائف", "w-vanish" not in got and "❌ w-vanish" not in out),
        ("وحدةٌ بمسارٍ نسبيّ ⇒ مشهودة", "w-rel" not in got),
        ("وحدةٌ بحالة أحرفٍ أخرى ⇒ مشهودة", "w-case" not in got),
        ("مصدرٌ ليس ‎.py تحت الجذر ⇒ صامت", "w-txt" in got),
        ("‏`<string>` تحت المجلّد الحاليّ ⇒ صامتٌ بلا انهيار", "w-string" in got),
        ("توكيدٌ مرّ به فحصٌ سابق ⇒ مشهودٌ لهذا الفحص أيضًا", "w-helper-again" not in got),
        ("توكيدٌ في خيطٍ يُنتظَر داخل الفحص ⇒ مشهود", "w-thread" not in got),
        ("main() يُعيد مُعرِّفَ أداة المراقبة", all(sys.monitoring.get_tool(i) != lp.WITNESS_TOOL for i in range(6))),
        ("main() يُطفئ أحداثَ المراقبة ويفكّ نداءَ السطر", monitor_left == [(0, None)] * 6),
        ("إعفاءٌ عن فحصٍ مشهود ⇒ يُعلَن", "إعفاءٌ عن فحصٍ مشهود: «w-waived»" in out),
        ("main() يُفشِل حين يوجد صامت", rc == 1),
        ("الفحوصُ كلُّها نجحت (الصمتُ لا الفشل هو المقيس)", f"{n}/{n} نجحت" in out),
    ]
    bad = 0
    for what, ok in cases:
        print(("  ✅ " if ok else "  ❌ ") + what)
        bad += not ok
    if bad:
        print("     الصامتُ المقيس: %s\n%s" % (sorted(got), out))
    print(f"─── {len(cases) - bad}/{len(cases)} ───")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
