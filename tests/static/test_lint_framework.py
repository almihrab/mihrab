# -*- coding: utf-8 -*-
"""إطارُ L0 بعد تقسيمه إلى lint_checks/ [TST-04]: ‏`patched()`، وكاشفُ الإسناد المباشر، وتسجيلُ الفحص.

‏`patched(ROOT=…)` هو الطريقُ الوحيد لاختبارٍ يبدّل اسمًا مشتركًا: الاسمُ نسخةٌ في كلّ وحدة، فالإسنادُ
المباشر يترك الدالّةَ المنقولة على الجذر الحقيقيّ ويخضرّ الاختبار بلا قياس. فيُقاس هنا:

  - يبدّل في نقطة الدخول و`core` ووحدةِ الموضوع معًا، وثابتًا تُعرِّفه وحدةُ موضوع، ويُفرغ ذاكرةَ urls.py؛
  - ويعيد كلَّ شيء: بعد الكتلة، وبعد استثناء، وفي وحدةٍ استُوردت داخلها، وما بُدِّل قبل اسمٍ مرفوض؛
  - بالمصدر لا بالهويّة: وحدةٌ تُعرِّف الاسمَ نفسَه أو تحمل `False` نفسَه لنفسها لا تُمسّ؛
  - ويرفض اسمًا لا وجود له، ونسخةً انجرفت عن مُعرِّفها (أُسنِدت مباشرةً).

ومعه كاشفُ `_patch_assignments` على صيغ الإسناد كلّها وعلى أيّ اسمٍ للوحدة، وأنّ تحميلًا ثانيًا
لنقطة الدخول في العمليّة نفسها يحمرّ بدلَ أن يشغّل فحوصَها مرّتين. وشجرةُ `lint_checks/` مرآةُ المستودع
بأيّ عمق (‏`_lint_tree` على شجرةٍ ومستودعٍ مؤقّتين)، وأسلوبُ الاستيراد (‏`_import_problems`)، وموضعُ الفحص
في سطر ‎❌‎ وفي `--where`.

    python tests/static/test_lint_framework.py
"""
import ast
import contextlib
import importlib.util
import io
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile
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
core, product = sys.modules["lint_checks.core"], sys.modules["lint_checks.product"]
# ‏يُحسب قبل أيّ تبديل: حالةٌ لا تُعيد `ROOT` لا تُسقط ما بعدها بمسارٍ غائب.
ANCHORS = os.path.join(lp.ROOT, "tests", "meta", "mutant_anchors.py")
SPEC_PY = os.path.join(lp.ROOT, "tests", "meta", "mutants_spec.py")
MIGRATE_PY = os.path.join(lp.ROOT, "tests", "meta", "migrate_mutants.py")
SPEC_MJS = os.path.join(lp.ROOT, "tests", "meta", "mutants_spec.mjs")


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

    def write_spec(root, muts):
        """سجلٌّ مصنوعٌ بشكله [TST-05]: ‏`_meta.json` وملفُّ حارسٍ واحد (‏`g.py`) إن وُجدت مُصابات."""
        d = os.path.join(root, "tests", "meta", "mutants")
        os.makedirs(d)
        with open(os.path.join(d, "_meta.json"), "w", encoding="utf-8") as f:
            f.write("{}")
        if muts:
            with open(os.path.join(d, "g.py.json"), "w", encoding="utf-8") as f:
                f.write(lp.json.dumps(sorted(muts, key=lambda m: (m["file"], m["id"]))))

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
    js = lambda *ms: lp.json.dumps(list(ms))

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
            out = lp.json.loads(r.stdout or '{"err": "node: لا خرج — ' + r.stderr[-200:].replace('"', "'") + '"}')
            return out.get("err", ""), out.get("ok", [])

    good = {"g.py.json": js(m("a"), m("b")), "t/h.py.json": js(m("a2", "t/h.py"))}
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
        ("مُصابًا بلا `id`", {"g.py.json": lp.json.dumps([{"guardFile": "g.py", "file": "a"}])}, "{}", None,
         "بلا `id`", True),
        ("الملفَّ القديمَ ويسمّي الترحيل", {"g.py.json": js(m("a"))}, "{}", legacy, "migrate_mutants.py --branch", True),
        ("خطّةَ `--fix` لم تتمّ", {"g.py.json": js(m("a"))}, "{}", plan, "انقطع وهو ينقل", True),
    ]
    py_ok = py_load(good)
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
                    f.write(lp.json.dumps({"_description": "d", "mutants": muts}))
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
            arr = lp.json.load(open(g, encoding="utf-8"))
            with open(g, "w", encoding="utf-8") as f:
                f.write(lp.json.dumps([dict(x, file="c-main") if x["id"] == "C" else x for x in arr]))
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
                    "from lint_checks.core import check\n\n\n@check('فحصُ مساعد')\ndef f():\n    pass\n")
        try:
            cases.append(("مساعدٌ يسجّل فحصًا يحمرّ (لا موضعَ له في الترتيب)",
                          raises(lp._lint_checks_wired, "يسجّل فحوصًا")))
        finally:
            del sys.modules["lint_checks._helper_case"]
            lp._checks[:] = [c for c in lp._checks if c[0] != "فحصُ مساعد"]
            core._REGISTERED_AT.pop("فحصُ مساعد", None)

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
                  lp._LINT_PATH.findall("'lint_checks.build.patch_x.ROOT' 'lint_checks.core.ROOT'") == ["ROOT", "ROOT"]
                  and bool(lp._patch_assignments("mock.patch('lint_checks.extensions.mihrab_icons.icon_theme.ROOT', 1)\n",
                                                 {"ROOT"}))))

    # ‏شجرةُ lint_checks مرآةٌ للمستودع بأيّ عمق (‏`_lint_tree`)، على شجرةٍ ومستودعٍ مؤقّتين.
    doc = '"""وثيقة."""\n'
    base = {"__init__.py": doc, "core.py": "", "a.py": "", "_h.py": "",
            "build/__init__.py": doc, "build/patch_x.py": "", "build/_local.py": "",
            "extensions/__init__.py": doc, "extensions/mihrab_icons/__init__.py": doc,
            "extensions/mihrab_icons/icon_theme.py": "", "extensions/mihrab_icons/core.py": "",
            "github/__init__.py": doc, "github/workflows.py": "",
            "site/__init__.py": doc, "site/patch_x.py": "",
            "_lib/__init__.py": doc, "_lib/shared.py": "", "_lib/deep/__init__.py": doc, "_lib/deep/x.py": ""}
    repo_dirs = ["build", "extensions/mihrab-icons", ".github", "site"]
    repo_files = ["build/patch_x.py"]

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
    cases.append(("شجرةٌ سليمة بأيّ عمق: لا مشكلة، والاسمُ نفسُه في مجلّدين وحدتان، و`core` متداخلٌ وحدةُ موضوع، "
                  "و`_lib/` بما تحته و`_local.py` مساعدات",
                  probs == "" and {"lint_checks.build.patch_x", "lint_checks.site.patch_x",
                                   "lint_checks.extensions.mihrab_icons.icon_theme",
                                   "lint_checks.extensions.mihrab_icons.core",
                                   "lint_checks.github.workflows"} <= set(topics)
                  and helpers == ["lint_checks._h", "lint_checks._lib.deep.x", "lint_checks._lib.shared",
                                  "lint_checks.build._local"]
                  and "lint_checks.core" not in topics))
    cases.append(("BOM في أوّل `__init__.py` لا يجعله شيفرة",
                  tree({"build/__init__.py": "\ufeff" + doc})[2] == ""))
    cases.append(("مجلّدٌ يبدأ بنقطة (‏`.mypy_cache/`) يُتجاهَل", tree({".mypy_cache/x.py": ""})[2] == ""))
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
            ("فحصُ مُرقِّعٍ لا مُرقِّعَ باسمه", {"build/patch_gone.py": ""}, (), (), "ولا ملفَّ بهذا الاسم"),
            ("مجلّدٌ تحته مساعدٌ وحده", {"site/_only.py": ""}, ("site/patch_x.py",), (),
             "lint_checks/site/ بلا وحدةِ موضوعٍ")):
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
    at, odd = imports("from lint_checks import core\nimport lint_checks.a\nimport lint_checks.build.patch_x\n"
                      "from lint_checks.build.patch_x import NAME\nfrom lint_checks._h import H\n")
    cases.append(("نقطةُ الدخول تستورد الوحداتِ بمساراتها المنقَّطة: تُعرَف مواضعُها ولا مشكلة",
                  odd == [] and at == {"lint_checks.a": 2, "lint_checks.build.patch_x": 3}))
    for what, src, entry, needle in (
            ("‏`from <حزمة> import <وحدة>` في نقطة الدخول", "from lint_checks.build import patch_x\n", True,
             "اكتب `import lint_checks.build.patch_x`"),
            ("‏`from lint_checks import <وحدة>` غيرِ core", "from lint_checks import a\n", True, "import lint_checks.a"),
            ("‏`import` لحزمة", "import lint_checks.build\n", True, "حزمةٌ أو مساعد"),
            ("‏`import lint_checks` مجرَّدًا", "import lint_checks\n", True, "حزمةٌ أو مساعد"),
            ("‏`import` لمساعد", "import lint_checks._h\n", True, "حزمةٌ أو مساعد"),
            ("‏`import` للإطار", "import lint_checks.core\n", True, "الإطار"),
            ("سطرُ استيرادٍ مكرَّر", "import lint_checks.a\nimport lint_checks.a\n", True, "مكرَّر"),
            ("استيرادٌ داخل دالّة", "def f():\n    import lint_checks.a\n", True, "ليس في المستوى الأعلى"),
            ("وحدةٌ تستورد وحدةً بـ`import`", "import lint_checks.a\n", False, "في وحدة"),
            ("وحدةٌ تستورد وحدةً من حزمة", "from lint_checks.build import patch_x\n", False, "لا وحدةً من حزمة")):
        cases.append((f"الاستيرادُ يحمرّ: {what}", any(needle in p for p in imports(src, entry)[1])))
    cases.append(("وحدةٌ تستورد اسمًا من وحدةٍ في مجلّدٍ فرعيّ لا تحمرّ",
                  imports("from lint_checks.build.patch_x import NAME\n", False)[1] == []))

    # ‏موضعُ الفحص في سطر ‎❌‎ وفي `--where`: ملفُّ تسجيله بأيّ عمق، لا نقطةُ الدخول.
    icon = next(n for n, _ in lp._checks
                if core._REGISTERED_AT[n][0] == "lint_checks.extensions.mihrab_icons.icon_theme")
    icon_at = "tests/static/lint_checks/extensions/mihrab_icons/icon_theme.py:"
    entry_check = next(n for n, _ in lp._checks if core._REGISTERED_AT[n][0] == lp.__name__)
    cases.append(("موضعُ الفحص ملفُّ تسجيله من الجذر بشرطةٍ مائلة: وحدةٌ متداخلة، ونقطةُ الدخول",
                  lp._check_at(icon).startswith(icon_at)
                  and lp._check_at(entry_check).startswith("tests/static/lint_patchers.py:")))
    fail = lp._fail_lines(icon, AssertionError("سبب")).split("\n")
    cases.append(("سطرُ ‎❌‎: الاسمُ، ثمّ الموضعُ وحدَه على سطره، ثمّ الخطأ",
                  len(fail) == 3 and fail[0] == f"  ❌ {icon}" and fail[1].strip().startswith("← " + icon_at)
                  and fail[2].strip() == "AssertionError: سبب"))

    def where(needle):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            rc = lp._where(needle)
        return rc, out.getvalue().splitlines(), err.getvalue()
    rc_path, lines_path, _e = where("extensions/mihrab-icons")
    rc_name, lines_name, _e = where(icon[:14])
    rc_none, _l, err_none = where("لا-فحصَ-بهذا-الاسم")
    cases.append(("‏`--where` يجد بمسار المستودع (بالشرطة) وبجزءٍ من الاسم، ويخرج بـ0؛ ولا مطابقَ ⇒ ‎1‎",
                  rc_path == 0 and any(icon_at in x for x in lines_path)
                  and all("extensions/mihrab_icons/" in x for x in lines_path)
                  and rc_name == 0 and any(icon in x for x in lines_name)
                  and rc_none == 1 and "لا فحصَ" in err_none and "يسكن" not in err_none
                  and "لا موضعَ" not in err_none))
    rc_nohome, _l, err_nohome = where("zz_nothing.py")
    rc_bs, _l, err_bs = where("zz\\nothing")
    cases.append(("‏`--where` بمسارٍ (‏`.py` أو بشرطةٍ عكسيّة) لا موضعَ له يقول لماذا",
                  rc_nohome == 1 and "لا موضعَ يُقترح: «zz_nothing.py» غيرُ موجود" in err_nohome
                  and rc_bs == 1 and "لا موضعَ يُقترح" in err_bs))
    rc_bare, lines_bare, _e = where("وحدات lint_checks موصولة")
    cases.append(("‏`--where` بلا تشكيل يجد الاسمَ المشكول («وحدات lint_checks موصولة»)",
                  rc_bare == 0 and any("lint_patchers.py:" in x for x in lines_bare)))
    cases.append(("مفتاحُ `--where`: حروفٌ لاتينيّةٌ صغيرة، والشرطةُ سفليّة، والنقطةُ في أوّل الجزء تُسقَط، والعكسيّةُ مائلة",
                  lp._where_key("LINT-Checks") == "lint_checks" and lp._where_key("a/.b") == "a/b"
                  and lp._where_key("وحـدات\u200f\u200e") == "وحدات"
                  and lp._where_key(".github\\workflows/" + "." * 2) == "github/workflows/" + "." * 2))
    rc_new, _l, err_new = where("Extensions/mihrab-themes/tokens")
    rc_near, _l, err_near = where("patches/manifest.py")
    cases.append(("‏`--where` بمسارٍ لا فحصَ له يعرض أوّلًا فحوصًا تذكر اسمَ ملفّه",
                  rc_near == 1 and "فحوصٌ قريبةٌ تذكر «manifest»" in err_near
                  and "tests/static/lint_checks/manifest.py:" in err_near
                  and err_near.index("فحوصٌ قريبة") < err_near.index("يسكن")))
    shown = [x for x in err_near.splitlines() if x.startswith("  tests/static/")]
    cases.append(("‏`--where`: الفحوصُ القريبة خمسةٌ وحدها، وما يذكر مجلّدَ المسار أوّلًا، والباقي بعددِه",
                  len(shown) == lp.NEAR_SHOWN and "غيرُها: --where manifest" in err_near
                  and "patches" in lp._where_key(shown[0])))
    _r, _l, err_in = where("tests/static/lint_checks/core.py")
    _r, _l, err_short = where("extensions/mihrab-icons/icons/ab.svg")
    cases.append(("‏`--where`: لا فحوصَ قريبةً لمسارٍ مرفوض، ولا لاسمٍ أقصرَ من ثلاثة أحرف",
                  "فحوصٌ قريبة" not in err_in and "لا موضعَ يُقترح" in err_in
                  and "فحوصٌ قريبة" not in err_short and "يسكن" in err_short))
    cases.append(("‏`--where` بمسارٍ لا فحصَ له يدلّ على موضع الفحص الجديد وسطرِ استيراده",
                  rc_new == 1 and "tests/static/lint_checks/extensions/mihrab_themes/<الميزة>.py" in err_new
                  and "فحصٌ جديدٌ لـextensions/mihrab-themes/tokens يسكن" in err_new
                  and "import lint_checks.extensions.mihrab_themes.<الميزة>  # noqa: E402,F401" in err_new))
    with tempfile.TemporaryDirectory() as t:
        for rel in ("build/patch_x.py", "build/build.sh", "build/lib/urls.py", "extensions/mihrab-icons/icons/x.svg",
                    ".github/workflows/ci.yml", "site/index.html", "tests/static/lint_checks/core.py",
                    "docs/اقتراحات المصدر/README.md", "dup/a-b/x", "dup/a_b/x", "build/patch-y.v2.py",
                    "build/class.py", "class/x.txt", "build/media/x.png"):
            os.makedirs(os.path.join(t, *rel.split("/")[:-1]), exist_ok=True)
            open(os.path.join(t, *rel.split("/")), "w").close()
        home = {p: lp._where_home(p, t) for p in (
            "build/patch_x.py", "build\\patch_x.py", "BUILD/patch_x.py", "build/build.sh", "build", "build/lib/urls.py",
            "extensions/mihrab-icons/icons/x.svg", ".GITHUB/workflows", "site/index.html",
            "bulid/x.py", "build/patch_x.py/y", "tests/static/lint_checks/core.py", "///",
            "tests/static/lint-checks/core.py", "docs/اقتراحات المصدر/README.md", "dup/a_b",
            "build/nope.py", "./build/patch_x.py", "build/class.py", "build/patch-y.v2.py",
            "class/x.txt", "build/media/x.png", "build/" + "." * 2 + "/build/patch_x.py")}
        home_abs = lp._where_home(os.path.join(t, "build", "patch_x.py"), t)
        home_out = lp._where_home(os.path.join(os.path.dirname(t), "x.py"), t)
        home_up = lp._where_home("build/" + "." * 2 + "/" + "." * 2 + "/x.py", t)
        home_sib = lp._where_home(t + "_x/x.py", t)
        home_slash = lp._where_home("/build/patch_x.py", t)
        home_top = lp._where_home(t, t)
    L = "tests/static/lint_checks/"
    for what, path, want in (
            ("مُرقِّعٌ في build/ باسمه", "build/patch_x.py", (L + "build/patch_x.py",
                                                            "import lint_checks.build.patch_x  # noqa: E402,F401")),
            ("وبشرطةٍ عكسيّة", "build\\patch_x.py", (L + "build/patch_x.py",
                                                    "import lint_checks.build.patch_x  # noqa: E402,F401")),
            ("وبحالة أحرفٍ أخرى", "BUILD/patch_x.py", (L + "build/patch_x.py",
                                                     "import lint_checks.build.patch_x  # noqa: E402,F401")),
            ("ملفٌّ غيرُ ‎.py‎ في build/ يسكن الأعلى", "build/build.sh", (L + "<الميزة>.py",
                                                                    "import lint_checks.<الميزة>  # noqa: E402,F401")),
            ("وبنقطةٍ في أوّله", "./build/patch_x.py", (L + "build/patch_x.py",
                                                    "import lint_checks.build.patch_x  # noqa: E402,F401")),
            ("اسمُ ملفٍّ بشرطةٍ ونقطة يصير معرِّفًا", "build/patch-y.v2.py",
             (L + "build/patch_y_v2.py", "import lint_checks.build.patch_y_v2  # noqa: E402,F401")),
            ("اسمُ ملفٍّ كلمةٌ محجوزة ⇒ باسم الميزة", "build/class.py",
             (L + "build/<الميزة>.py", "import lint_checks.build.<الميزة>  # noqa: E402,F401")),
            ("ويصعد ثمّ يعود فيبقى في المستودع", "build/" + "." * 2 + "/build/patch_x.py",
             (L + "build/patch_x.py", "import lint_checks.build.patch_x  # noqa: E402,F401")),
            ("مجلّدٌ اسمُه كلمةٌ محجوزة لا يُعكَس", "class/x.txt",
             (L + "<الميزة>.py", "import lint_checks.<الميزة>  # noqa: E402,F401")),
            ("مجلّدُ بياناتٍ تحت build/ يسكن الأعلى", "build/media/x.png",
             (L + "<الميزة>.py", "import lint_checks.<الميزة>  # noqa: E402,F401")),
            ("مجلّدُ build/ نفسُه", "build", (L + "build/<اسمُ الملفّ المحروس>.py",
                                            "import lint_checks.build.<اسمُ الملفّ المحروس>  # noqa: E402,F401")),
            ("ملفُّ ‎.py‎ خارج build/ باسمه", "build/lib/urls.py", (L + "build/lib/urls.py",
                                                                "import lint_checks.build.lib.urls  # noqa: E402,F401")),
            ("مجلّدُ بياناتٍ لا يُعكَس", "extensions/mihrab-icons/icons/x.svg",
             (L + "extensions/mihrab_icons/<الميزة>.py", "import lint_checks.extensions.mihrab_icons.<الميزة>  # noqa: E402,F401")),
            ("‏.github بحالة أحرفٍ أخرى", ".GITHUB/workflows", (L + "github/workflows/<الميزة>.py",
                                                               "import lint_checks.github.workflows.<الميزة>  # noqa: E402,F401")),
            ("مجلّدٌ لا يصير اسمُه معرِّفًا يسكن فحصُه الأعلى", "docs/اقتراحات المصدر/README.md",
             (L + "docs/<الميزة>.py", "import lint_checks.docs.<الميزة>  # noqa: E402,F401")),
            ("ملفٌّ غيرُ ‎.py‎ يسكن مجلّدَه", "site/index.html", (L + "site/<الميزة>.py",
                                                              "import lint_checks.site.<الميزة>  # noqa: E402,F401"))):
        cases.append((f"موضعُ الفحص الجديد: {what}", home[path][:2] == want))
    cases.append(("موضعُ الفحص الجديد: لا يُقترح لمسارٍ غيرِ موجود، ولا تحت ملفّ، ولا داخل lint_checks/، ولا لنصٍّ فارغ",
                  home["bulid/x.py"][0] is None and "غيرُ موجودٍ في المستودع" in home["bulid/x.py"][1]
                  and home["build/patch_x.py/y"][0] is None and home["tests/static/lint_checks/core.py"][0] is None
                  and "داخل lint_checks/" in home["tests/static/lint_checks/core.py"][1]
                  and home["tests/static/lint-checks/core.py"][0] is None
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
    cases.append(("الوسائط: ‏`--require-upstream` يُقبَل، والكلماتُ بعد `--where` نصٌّ واحد، ‏`--help` مساعدة، "
                  "والمجهولُ يوقف",
                  lp._cli([]) == ("main", None) and lp._cli(["--require-upstream"]) == ("main", None)
                  and lp._cli(["--where"]) == ("where", "") and lp._cli(["--where", "رقعة", "منبع"]) == ("where", "رقعة منبع")
                  and lp._cli(["--require-upstream", "--where", "x"]) == ("where", "x")
                  and lp._cli(["-h"]) == ("help", None) and lp._cli(["--help"]) == ("help", None)
                  and lp._cli(["--help", "x"]) == ("usage", "--help")
                  and lp._cli(["--wher"]) == ("usage", "--wher") and lp._cli(["x", "--where"]) == ("usage", "x")))

    name = lp._checks[0][0]
    cases.append(("فحصٌ باسمٍ مسجَّلٍ يحمرّ ولو بكائنِ نصٍّ آخر",
                  raises(lambda: lp.check("".join(list(name))), "مسجَّلٌ مرّتين")))
    cases.append(("تحميلٌ ثانٍ لنقطة الدخول في العمليّة نفسها يحمرّ",
                  raises(lambda: load("_lint_patchers_again", ENTRY), "محمَّلةٌ مرّتين")))
    # ‏ويبقى الأوّلُ مسجَّلًا: ‏`patched` المستدعى من وحدة موضوع يبدّل في فضاء نقطة الدخول التي تجري فحوصُها.
    cases.append(("بعد التحميل الثاني تبقى نقطةُ الدخول الأولى ما يراه `patched`",
                  [s is vars(lp) for m, s, _ in core._lint_spaces() if m == "lint_patchers"] == [True]))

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
