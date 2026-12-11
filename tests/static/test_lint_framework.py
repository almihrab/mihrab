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
