# -*- coding: utf-8 -*-
"""إطارُ فحوص L0 المشترك: تسجيلُ الفحص، وجذرُ المستودع، والقراءة، وغيابُ المنبع المُعلَن.

‏كلُّ وحدةِ موضوعٍ تستورد منه بالاسم (‏`from lint_checks._framework import ROOT, check, …`)، فالاسمُ
نسخةٌ في كلّ وحدة: اختبارٌ أو فحصٌ يبدّل `ROOT` أو غيرَه يبدّله بـ`patched(...)` (هنا، وتُعيد نقطةُ
الدخول تصديرَه) الذي يبدّله حيث وُجد، لا بإسنادٍ مباشرٍ على وحدةٍ واحدة يبقى أثرُه حيث لا يُستدعى شيء.
"""
import ast
import contextlib
import os
import pathlib
import sys

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
BUILD = os.path.join(ROOT, "build")

sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # لا `__pycache__` في build/lib
import manifests  # noqa: E402
sys.dont_write_bytecode = _dwb
M = manifests.patches(ROOT)
B = manifests.branding(ROOT)

_checks = []
# ‏اسمُ الفحص ⇒ (الوحدةُ التي نادت `check(...)`، سطرُ النداء): موضعُ تسجيله لا موضعُ تعريف دالّته —
# يطبعه ❌ و`--where`، ويختار به `--module` فحوصَ وحدته، ويعرف به `_lint_checks_wired` الوحدةَ التي لا تسجّل شيئًا؛
# وفحصٌ يُسجَّل بدالّةٍ من مصنعٍ أو مساعد يُنسَب إلى تسجيله.
_REGISTERED_AT = {}
# ‏اسمُ الفحص ⇒ (الموضوع، (المراجع…)، النمط): ما صرّح أنّه يحرسه، مساراتٌ من جذر المستودع بشرطةٍ مائلة؛ وفحصٌ
# لم يصرّح بشيءٍ ليس فيه. يقرؤه `--where` فيجد الفحصَ بالملفّ الذي يحرسه أو يقرؤه لا باسمه وحده، ويطبعه سطرُ ❌
# تحت موضع الفحص؛ ويتحقّق منه الفحصُ `_declarations_valid` في lint_patchers.py.
_DECLARED = {}


def _patterns_of(pattern):
    """‏`pattern=` كما كُتب ⇒ أنماطُه: نمطٌ واحدٌ نصٌّ، وأنماطٌ عدّةٌ قائمة، وغيابُه لا شيء."""
    return tuple(pattern) if isinstance(pattern, (list, tuple)) else (pattern,) if pattern is not None else ()


def check(name, *, subject=None, reads=(), pattern=None):
    """يسجّل الفحص. ‏`subject`: الملفُّ الذي يحكم عليه الفحص، وهو ما تطلب رسالةُ فشله تعديلَه؛ ‏`reads`: قائمةُ ما
    يقرؤه مرجعًا (ملفّاتٌ أو مجلّدات)؛ ‏`pattern`: نمطُ ملفّاتٍ (‏`*` و`?`، و`**` جزءًا كاملًا) يطبّق الفحصُ
    على كلٍّ منها الشرطَ نفسَه، بدل الموضوع؛ أو ‏`(نمط، نمط)` لما يمشي أكثرَ من موضع. والمساراتُ من جذر المستودع بشرطةٍ مائلة. وفي وحدات `lint_checks/`
    التصريحُ لازم: ‏`subject=` خارج `rules/`، و`pattern=` في `rules/` وحدَها (‏`_checks_declared` في lint_patchers.py؛
    ونقطةُ الدخول خارجُ هذا: فحوصُ الإطار فيها بلا مرآة)."""
    # ‏اسمٌ مكرَّر = تحميلٌ ثانٍ لـlint_patchers.py في العمليّة نفسها: وحداتُ الفحوص لا تُنفَّذ مرّتين
    # فقائمتُها المشتركة تحمل فحوصَ نقطة الدخول مكرّرةً — يحمرّ هنا بدلَ أن يُشغَّل الفحصُ مرّتين.
    assert all(n != name for n, _ in _checks), f"فحصٌ مسجَّلٌ مرّتين: «{name}» [TST-04]"
    # ‏نصٌّ واحدٌ في `reads` كان سيُقرأ حروفًا، و`None` ينهار عند `tuple(...)` بلا اسمِ الفحص؛ و`subject` قائمةً ينهار
    # به `--where`، ونصٌّ فارغٌ يُسقط التصريحَ بصمت.
    assert isinstance(reads, (list, tuple)) and all(isinstance(r, str) and r for r in reads), (
        f"«{name}»: ‏reads قائمةُ مساراتٍ نصّيّة — ‏reads=[\"…\"] لا {reads!r} [TST-04]")
    assert subject is None or isinstance(subject, str) and subject, (
        f"«{name}»: ‏subject مسارٌ واحدٌ نصّيّ أو لا شيء — لا {subject!r} [TST-04]")
    assert pattern is None or _patterns_of(pattern) and all(isinstance(p, str) and p for p in _patterns_of(pattern)), (
        f"«{name}»: ‏pattern نمطٌ واحدٌ نصّيّ، أو أنماطٌ نصّيّة ‏(\"…\", \"…\")، أو لا شيء — لا {pattern!r} [TST-04]")
    caller = sys._getframe(1)
    at = (caller.f_globals.get("__name__"), caller.f_lineno)

    def deco(fn):
        _checks.append((name, fn))
        _REGISTERED_AT[name] = at
        if subject or reads or pattern:
            _DECLARED[name] = (subject, tuple(reads), pattern)
        return fn
    return deco


def _read(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


_URLS_MOD = None


def _urls_mod():
    """‏`build/lib/urls.py` يُحمَّل مرّةً، بلا `__pycache__` يكتبه في المستودع."""
    global _URLS_MOD
    if _URLS_MOD is None:
        import importlib.util as _ilu
        _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
        try:
            spec = _ilu.spec_from_file_location(
                "_mihrab_urls", os.path.join(ROOT, "build", "lib", "urls.py"))
            mod = _ilu.module_from_spec(spec)
            spec.loader.exec_module(mod)
        finally:
            sys.dont_write_bytecode = _dwb
        _URLS_MOD = mod
    return _URLS_MOD


def _product():
    """هويّةُ المنتج **مُصيَّرةً** — ما يُشحَن فعلًا [URL-02]. الخامُ يحمل رمزَ الموقع (‏`urls.TOKEN`)
    لا عنوانًا: فحصٌ يقرؤه خامًا يتخطّى ما «لا يبدأ بـhttp» أخضرَ، أو يحمرّ على ما ليس عطبًا."""
    return _urls_mod().product()


# ── غيابُ المنبع: تخطٍّ مُعلَنٌ لا صامت ──
# بعضُ الفحوص تقيس `.upstream` (امتداداتِ المنبع، ورُقَعَ VSCodium، وملفّاتِه)، وهي غائبةٌ
# غيابًا مشروعًا في نسخة عملٍ نظيفةٍ وفي فحص CI السريع. كان كلٌّ منها يكتب
# ‏`if os.path.isdir(...):` فيتخطّى جزءَه **صامتًا** والفحصُ أخضر — فما قاسه CI قطّ،
# ولا عرف أحدٌ أنّه لم يُقَس. وشاهدُ التفعيل لا يمسكه: الفحصُ نفّذ توكيداتٍ أخرى قبله.
# فكلُّ جزءٍ يقرأ المنبعَ يمرّ من هنا: غيابُه يُطبَع في الملخّص، وتحت
# ‏`MIHRAB_REQUIRE_UPSTREAM=1` (أو `--require-upstream`) يحمرّ — وذلك في وظيفة البناء بعد
# ‏`build.sh`، حيث المنبعُ حاضرٌ فغيابُه عطب.
def _require_upstream(argv, env):
    """الرايةُ من البيئة أو من الوسائط، وعلامتا الاتّجاه منزوعتان كما ينزعهما `_cli`: ‏`--require-upstream` منسوخًا
    من رسالةٍ عربيّة يقبله `_cli`، فإن لم يُقرأ هنا شُغِّل L0 بلا إلزامٍ بالمنبع وبلا كلمة."""
    return (env.get("MIHRAB_REQUIRE_UPSTREAM", "").strip() == "1"
            or "--require-upstream" in [a.replace("\u200e", "").replace("\u200f", "") for a in argv])


REQUIRE_UPSTREAM = _require_upstream(sys.argv[1:], os.environ)
_upstream_skips = []


def _upstream(rel, what):
    """مسارٌ تحت `.upstream` إن وُجد، وإلّا None وسُجِّل التخطّي (أو حمِر إن طُلب المنبع)."""
    p = os.path.join(ROOT, ".upstream", *rel.split("/"))
    if os.path.exists(p):
        return p
    assert not REQUIRE_UPSTREAM, (
        f"‏.upstream/{rel} غائب والمنبعُ مطلوب — لا يُقاس: {what}")
    _upstream_skips.append(f"{what} (‏.upstream/{rel})")
    return None


def _bash():
    """‏bash لتشغيل كتل الصدفة: على ويندوز Git Bash (لا bash‏ WSL في System32 الذي لا يفهم مسارات C:/)."""
    import shutil
    if os.name == "nt":
        cands = [r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe"]
        git = shutil.which("git")
        if git:  # ‏<Git>/cmd/git.exe أو <Git>/bin/git.exe (‏scoop، قرصٌ آخر) ⇒ <Git>/bin/bash.exe
            base = os.path.dirname(os.path.dirname(os.path.realpath(git)))
            cands += [os.path.join(base, "bin", "bash.exe"), os.path.join(base, "usr", "bin", "bash.exe")]
        for c in cands:
            if os.path.isfile(c):
                return c
    b = shutil.which("bash")
    return None if b and os.name == "nt" and "system32" in b.lower() else b


_TOP_CACHE = {}


def _top_names(path):
    """⇒ (ما يُعرِّفه الملفُّ في مستواه الأعلى، {اسم: وحدةُ lint_checks التي يستورده منها}).

    المُعرَّفُ: اسمٌ **مجرّد** هدفُ إسناد أو عنصرُ صفٍّ منه (لا `REG["k"] = …` ولا `os.environ[…] = …`)،
    ودالّةٌ وصنف، وما يُستورد من خارج الحزمة (‏مانيفستا `M` و`B` من `build/lib/manifests.py`) — في المستوى الأعلى وما تحته
    من `if`/`try`/`with`/`for`، لا داخل دالّة. والمستوردُ من الحزمة مطلقٌ بلا اسمٍ مستعار (يفرضه
    ‏`_lint_checks_wired`)، فمفتاحُه اسمُه نفسُه. يُخزَّن بالمسار وختمِ التعديل والحجم: ‏`patched` يسأل لكلّ اسم."""
    st = os.stat(path)
    key = (os.path.normcase(os.path.abspath(path)), st.st_mtime_ns, st.st_size)
    if key in _TOP_CACHE:
        return _TOP_CACHE[key]
    defined, imported = set(), {}

    def bare(t):
        if isinstance(t, ast.Name):
            defined.add(t.id)
        elif isinstance(t, (ast.Tuple, ast.List)):
            for e in t.elts:
                bare(e)
        elif isinstance(t, ast.Starred):
            bare(t.value)

    def walk(body):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                defined.add(node.name)
            elif isinstance(node, ast.Assign):
                for t in node.targets:
                    bare(t)
            elif isinstance(node, (ast.AnnAssign, ast.AugAssign)):
                bare(node.target)
            elif isinstance(node, ast.ImportFrom) and (node.module or "").split(".")[0] == "lint_checks":
                for a in node.names:
                    imported[a.asname or a.name] = node.module
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                defined.update((a.asname or a.name).split(".")[0] for a in node.names if a.name != "*")
            else:
                # ‏متغيّرُ الحلقة و`with … as` يُعرَّفان في المستوى الأعلى كالإسناد.
                if isinstance(node, (ast.For, ast.AsyncFor)):
                    bare(node.target)
                elif isinstance(node, (ast.With, ast.AsyncWith)):
                    for item in node.items:
                        if item.optional_vars is not None:
                            bare(item.optional_vars)
                for field in ("body", "orelse", "finalbody", "handlers"):
                    sub = getattr(node, field, None)
                    if isinstance(sub, list):
                        walk(sub)

    walk(ast.parse(_read(path)).body)
    _TOP_CACHE[key] = (defined, imported)
    return defined, imported


# ‏نقطةُ الدخول تسجّل فضاءَ أسمائها هنا عند تحميلها (‏`_register_entry`)، فيراها `patched` حين يُستدعى من
# وحدة موضوع أيضًا — لا تستورد وحدةٌ نقطةَ الدخول (تستوردها هي: أسماءً من المساعدات أثناءَ تحميلها، ووحداتِ الموضوع آخرَه).
_ENTRY = []


def _register_entry(space, path):
    # ‏تحميلٌ ثانٍ يحمرّ هنا قبل أن يحلّ محلَّ الأوّل: لو سُجِّل لبدّل `patched` نسختَه نصفِ المحمَّلة
    # وبقيت فحوصُ الأولى على القيمة الحقيقيّة.
    # ‏`raise` لا `assert`: تحت ‎-O‎ كان سيُسجَّل النصفُ المحمَّل قبل أن يحمرّ الفحصُ المكرَّر.
    if _ENTRY and _ENTRY[0][1] is not space:
        raise AssertionError(f"نقطةُ الدخول محمَّلةٌ مرّتين في العمليّة نفسها ({path}) — `patched` كان سيبدّل "
                             "في نسخةٍ وتقرأ الفحوصُ الأخرى [TST-04]")
    _ENTRY[:] = [("lint_patchers", space, path)]


def _lint_spaces():
    """⇒ [(اسمُ الوحدة، فضاءُ أسمائها، مسارُها)]: نقطةُ الدخول (إن حُمِّلت) وكلُّ وحدةٍ محمَّلة من lint_checks."""
    return list(_ENTRY) + [
        (n, vars(m), m.__file__) for n, m in list(sys.modules.items())
        if n.startswith("lint_checks.") and getattr(m, "__file__", None)]


def _sharers(name):
    """⇒ (القيمةُ المشتركة، [فضاءاتُ الأسماء التي تحمل نسختَها]) — **بالمصدر لا بالهويّة**: مُعرِّفُ
    الاسم (‏الإطارُ إن عرَّفه، وإلّا وحدةُ الموضوع الوحيدة التي تُعرِّفه، وإلّا نقطةُ الدخول) ومَن يستورده
    منه بـ`from lint_checks.<المسار المنقَّط> import`. فـ`False` في وحدتين لا يصير اسمًا مشتركًا، ووحدةٌ تُعرِّف
    ‏`ROOT` بنفسها لا تُمسّ. ونسخةٌ عند مستوردٍ لا تطابق المُعرِّف (أُسنِدت مباشرةً) تحمرّ: تبديلُها
    وتركُها كلاهما يقيس غيرَ المقصود."""
    spaces = _lint_spaces()
    tops = {mod: _top_names(path) for mod, _, path in spaces}
    pkg = [mod for mod, _, _ in spaces if mod != "lint_patchers" and name in tops[mod][0]]
    if "lint_checks._framework" in pkg:
        owner = "lint_checks._framework"
    else:
        assert len(pkg) <= 1, f"patched: ‏{name} تُعرِّفه وحداتٌ عدّة ({'، '.join(pkg)}) — أيُّها المقصود؟"
        # ‏ونقطةُ الدخول قد لا تكون مسجَّلة (أداةٌ تستورد الإطارَ وحدَه): فيبلغ الاسمُ المجهول رسالتَه لا `KeyError`.
        owner = pkg[0] if pkg else ("lint_patchers" if "lint_patchers" in tops and name in tops["lint_patchers"][0]
                                    else None)
    assert owner, f"patched: ‏{name} غير معرَّفٍ في lint_patchers ولا في lint_checks"
    ns = dict((mod, space) for mod, space, _ in spaces)
    ref = ns[owner][name]
    holders = [ns[owner]] + [space for mod, space, _ in spaces
                             if mod != owner and tops[mod][1].get(name) == owner and name in space]
    drift = [mod for mod, space, _ in spaces if any(space is h for h in holders) and space[name] is not ref]
    assert not drift, (f"patched: نسخةُ {name} في {'، '.join(drift)} انجرفت عن {owner} (إسنادٌ مباشر؟) "
                       "— لا يُعرَف أيُّها يُقاس [TST-04]")
    return owner, ref, holders


@contextlib.contextmanager
def patched(**values):
    """يبدّل اسمًا مشتركًا (‏`ROOT`، `BUILD`، `REQUIRE_UPSTREAM`، أو ثابتًا في وحدة موضوع) في **كلّ** وحدةٍ
    تحمل نسختَه (‏`_sharers`)، ثمّ يعيده — ولو رُمي استثناء، وفي وحدةٍ استُوردت داخل الكتلة أيضًا.

    الإسنادُ المباشر (‏`lp.ROOT = …`) يبدّل نسخةً واحدة ويترك الدالّةَ المنقولة على الجذر الحقيقيّ،
    فيخضرّ الاختبارُ بلا قياس؛ ولذا يمنعه `_lint_checks_wired` في الاختبارات.

    وتبديلُ `ROOT` يُفرغ ذاكرةَ `_URLS_MOD` (‏`_urls_mod` يقرأ `ROOT` وحده): ‏`_product()` يقرأ urls.py من الجذر المبدَّل
    لا ما حُمِّل قبله، ولا يبقى المؤقّتُ مخزونًا بعده. أمّا القيمُ المشتقّة عند التحميل (‏`BUILD` من
    ‏`ROOT`، و`WITNESS_ROOTS`، و`_POLICY_LINKS_PY`…) فلا تُعاد حسابًا: مرِّرها صراحةً إن قاسها الفحص."""
    if "ROOT" in values and "_URLS_MOD" not in values:
        values = dict(values, _URLS_MOD=None)
    saved = []
    try:
        for name, value in values.items():
            owner, ref, holders = _sharers(name)
            saved.append((name, owner, ref))
            for ns in holders:
                ns[name] = value
        yield
    finally:
        for name, owner, ref in saved:
            # ‏يُعاد في المُعرِّف وكلِّ مستوردٍ منه محمَّلٍ **الآن** — بالمصدر لا بالهويّة: وحدةٌ استُوردت داخل
            # الكتلة أخذت المبدَّلَ نسخةً ولم تكن عند الدخول، ووحدةٌ تحمل `True` نفسَه لنفسها لا تُمسّ.
            for mod, ns, path in _lint_spaces():
                if name in ns and (mod == owner or _top_names(path)[1].get(name) == owner):
                    ns[name] = ref
