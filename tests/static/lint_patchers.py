#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L0 — فحص ساكن لطبقة رقعة محراب (ثوانٍ، بلا بناء، بلا منبع، صالح لـCI).

يمسك: مرقِّع معطوب نحويًّا، وسم مكرّر/عدّ خاطئ في FILES، JSON غير صالح، **انجراف مانيفست
حزمة اللغة عن الملفّات**، قواعد CSS غير مقصورة على RTL، ومانيفست الرُقَع غير متّسق.

الاستعمال: python tests/static/lint_patchers.py   (خرج 0 = نجاح، 1 = فشل)
لا يعتمد pytest (أسرار CI صفريّة) — إطار فحص بسيط داخليّ.
"""
import ast
import contextlib
import glob
import inspect
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import types
import urllib.parse

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
# ‏لا ‎__pycache__ لحزمة الفحوص: نقطةُ الدخول تُشغَّل سكربتًا فلا تُخزَّن، أمّا وحداتُ lint_checks فتُخزَّن
# بختم الثانية والحجم — وطفرةٌ بالحجم نفسِه تُزرَع وتُزال في الثانية نفسِها كانت ستبقى بايتكودًا قديمًا.
sys.dont_write_bytecode = True
sys.path.insert(0, HERE)
# ‏إطارُ الفحص المشترك في وحدته [TST-04]. الأسماءُ هنا نسخٌ منه: يبدّلها اختبارٌ بـ`patched(...)` لا بإسناد.
from lint_checks import core  # noqa: E402,F401
from lint_checks.core import (  # noqa: E402
    BUILD, B, M, REQUIRE_UPSTREAM, ROOT, _bash, _checks, _product, _read, _upstream, _upstream_skips, _urls_mod,
    check)

# ‏الحزمةُ تُخزَّن في العمليّة باسمها (‏`sys.modules["lint_checks.core"]`): نقطةُ دخولٍ من نسخة عملٍ أخرى
# تُحمَّل في العمليّة نفسِها كانت ستقيس بإطار الأولى وجذرِها بلا كلمة.
if os.path.normcase(os.path.dirname(os.path.abspath(core.__file__))) != os.path.normcase(
        os.path.join(HERE, "lint_checks")):
    raise ImportError(f"lint_checks محمَّلةٌ من {os.path.dirname(core.__file__)} لا من {HERE} — "
                      "نسختا عملٍ في عمليّةٍ واحدة [TST-04]")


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


def _lint_spaces():
    """⇒ [(اسمُ الوحدة، فضاءُ أسمائها، مسارُها)]: نقطةُ الدخول وكلُّ وحدةٍ محمَّلة من lint_checks."""
    # ‏بلا إسنادٍ من `__file__`: ‏[TST-02] يعدّ المُسنَدَ منه أصلَ مسار، و`out` اسمٌ يتكرّر في الملفّ.
    return [("lint_patchers", globals(), __file__)] + [
        (n, vars(m), m.__file__) for n, m in list(sys.modules.items())
        if n.startswith("lint_checks.") and getattr(m, "__file__", None)]


def _sharers(name):
    """⇒ (القيمةُ المشتركة، [فضاءاتُ الأسماء التي تحمل نسختَها]) — **بالمصدر لا بالهويّة**: مُعرِّفُ
    الاسم (‏core إن عرَّفه، وإلّا وحدةُ الموضوع الوحيدة التي تُعرِّفه، وإلّا نقطةُ الدخول) ومَن يستورده
    منه بـ`from lint_checks.<وحدة> import`. فـ`False` في وحدتين لا يصير اسمًا مشتركًا، ووحدةٌ تُعرِّف
    ‏`ROOT` بنفسها لا تُمسّ. ونسخةٌ عند مستوردٍ لا تطابق المُعرِّف (أُسنِدت مباشرةً) تحمرّ: تبديلُها
    وتركُها كلاهما يقيس غيرَ المقصود."""
    spaces = _lint_spaces()
    tops = {mod: _top_names(path) for mod, _, path in spaces}
    pkg = [mod for mod, _, _ in spaces if mod != "lint_patchers" and name in tops[mod][0]]
    if "lint_checks.core" in pkg:
        owner = "lint_checks.core"
    else:
        assert len(pkg) <= 1, f"patched: ‏{name} تُعرِّفه وحداتٌ عدّة ({'، '.join(pkg)}) — أيُّها المقصود؟"
        owner = pkg[0] if pkg else ("lint_patchers" if name in tops["lint_patchers"][0] else None)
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

    وتبديلُ `ROOT` يُفرغ ذاكرةَ `core._URLS_MOD` (‏`_urls_mod` يقرأ `ROOT` وحده): ‏`_product()` يقرأ urls.py من الجذر المبدَّل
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


# أوامرُ المنبع المسموحُ استدعاؤها من روابط `command:` في خطوات الجولة. تُسرَد بالاسم
# لا بقاعدةٍ عامّة: `workbench.*` كان سيُمرِّر خطأً مطبعيًّا في اسمٍ لا نملكه.
UPSTREAM_CMDS_IN_WALKTHROUGH = (
    "workbench.action.openSettings",
    # [WEB-06] فتحُ مجلّدٍ في المتصفّح: `addRootFolder` لا `openFolder` — الأخيرُ يرمي
    # رسالةً إنجليزيّةً في بناء الويب (قِيس)، وهو نفسُ التمييز الذي يفرضه
    # `patch_welcome_web_entries.py` على بند لوح الترحيب. المعرّفُ متحقَّقٌ منه في
    # المنبع المثبَّت: `workspaceActions.ts` ⇐ `AddRootFolderAction.ID`.
    "workbench.action.addRootFolder",
)
# أصنافُ الهويّة المحقونة — من المانيفست لا نسخةً محلّيّة [VA-05].
IDENTITY_CLASSES = M.IDENTITY_CLASSES


# ── ملفّاتُ السياسة المؤسّسيّة في شجرةٍ مبنيّة [BR-05] ──
# يولّدها `policyGenerator.ts` في `.build/policies/<منصّة>` وتنسخها gulp إلى `policies/` تحت
# جذر التطبيق: ‏`<شجرة>/policies/*.admx|adml` على ويندوز، و`resources/app/policies/policy.json`
# على لينكس، و`*.app/Contents/Resources/app/policies/*.mobileconfig|<لغة>/*.plist` على ماك.
# فمجلّدُ السياسة هو `policies` **في جذر الشجرة أو تحت `app`** لا أيُّ مجلّدٍ بهذا الاسم: حزمةٌ في
# ‏`node_modules/*/policies/` (كـ@azure) ليست ملفَّ سياسة. ويُلتقَط خارجَه `.plist|.mobileconfig`
# يحمل `pfm_` أو `PayloadType` إن نقلته gulp يومًا؛ أمّا Info.plist وأخواتُه فلا يحملانهما.
def _policy_dir(parts):
    return any(p == "policies" and (i == 0 or parts[i - 1] == "app") for i, p in enumerate(parts))


def _policy_files(tree):
    """⇒ [(مسارٌ نسبيٌّ للشجرة، محتوًى، أفي مجلّد السياسة)] لكلّ ملفّ سياسةٍ مشحونٍ فيها.

    ويُقرأ بالبادئة `\\\\?\\` على ويندوز احتياطًا لجذرٍ طويل: مساراتُ الشجرة تتجاوز MAX_PATH حين
    يطول جذرُ نسخة العمل (قِيس على المسح القديم الذي فتح كلَّ `.js`؛ ملفّاتُ السياسة اليومَ قصيرة).
    وكان يُبتلَع `OSError` لذلك، فملفُّ سياسةٍ لا يُقرأ يمرّ أخضرَ بلا قياس. صار كلُّ خطأِ قراءةٍ أو
    مسحٍ فشلًا.
    """
    top = os.path.abspath(tree)
    if os.name == "nt" and not top.startswith("\\\\?\\"):
        top = "\\\\?\\" + top

    def _fail(e):
        raise AssertionError(f"تعذّر مسحُ {e.filename} — لا يُقاس ملفُّ السياسة [BR-05]: {e}")

    out = []
    for base, _dirs, files in os.walk(top, onerror=_fail):
        rel = os.path.relpath(base, top)
        parts = [] if rel == os.curdir else rel.split(os.sep)
        in_dir = _policy_dir(parts)
        for fn in sorted(files):
            if not (in_dir or fn.endswith((".plist", ".mobileconfig"))):
                continue
            try:
                with open(os.path.join(base, fn), "rb") as f:
                    body = f.read()
            except OSError as e:
                _fail(e)
            if in_dir or b"pfm_" in body or b"PayloadType" in body:
                out.append(("/".join(parts + [fn]), body, in_dir))
    return out


# هويّةُ المنبع التي لا تُكتَب في ملفّ سياسةٍ مشحون. والأولى **اسمُه كلُّه** لا وجهتُه وحدها:
# كانت `VSCodium/vscodium` (رقعةٌ كتبتها في `pfm_app_url`)، فمرّ تحتها `!!ORG_NAME!!` بـ`VSCodium`
# في مفتاح السجلّ `Software\Policies\VSCodium\Mihrab` و`PayloadOrganization` — والاسمُ يشمل
# الوجهة. و`aka.ms` مختصرُ روابطِ مايكروسوفت: وصفُ `AllowedExtensions` كان يحيل إليه
# (‏`patch_policy_links.py`). تُقاس في test_upstream_flag.py إبرةً إبرة.
_POLICY_UPSTREAM = (b"VSCodium", b"code.visualstudio.com", b"aka.ms")


import functools


# رابطُ صفحة محراب كما يكتبه `patch_policy_links.py` — شاهدٌ إيجابيٌّ في ملفّات السياسة المشحونة.
# ويُحمَّل حين يُطلَب لا عند استيراد هذه الوحدة: مرقِّعٌ معطوبٌ كان يُسقط الفحوصَ كلَّها عند
# الاستيراد لا فحصَ [BR-05] وحده (قِيس).
# ‏المسارُ يُثبَّت عند الاستيراد: الاختباراتُ تبدّل `ROOT` إلى مستودعٍ مُختلَقٍ بلا `build/`، والرابطُ
# يُقرأ دائمًا من مرقِّع المستودع الحقيقيّ.
_POLICY_LINKS_PY = os.path.join(ROOT, "build", "patch_policy_links.py")


@functools.lru_cache(maxsize=None)
def _policy_link():
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location("_policy_link_const", _POLICY_LINKS_PY)
    _m = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_m)
    return _m.LINK.encode("utf-8")


# سجلُّ المُصابات مجلّدٌ لا ملفّ [TST-05]: ملفٌّ لكلّ حارس، فيُستثنى ويُعَدّ **بالبادئة** وحدةً واحدة —
# مُصابٌ ينتقل بين ملفّاته لا يمسّ استثناءً ولا عددًا. والمحمِّلُ وحده يقرؤه (‏`tests/meta/mutants_spec.py`).
# ‏المسارُ يُثبَّت عند الاستيراد كـ`_POLICY_LINKS_PY`: الاختباراتُ تبدّل `ROOT`.
_MUTANTS_DIR = "tests/meta/mutants"
_MUTANTS_SPEC_PY = os.path.join(ROOT, "tests", "meta", "mutants_spec.py")


def _in_mutants(rel):
    return rel.startswith(_MUTANTS_DIR + "/")


@functools.lru_cache(maxsize=None)
def _mutants_spec():
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location("_mutants_spec", _MUTANTS_SPEC_PY)
    _m = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_m)
    return _m


def _policy_leaks(found):
    """⇒ [(مسارٌ نسبيّ، الوجهة)] لكلّ وجهةِ منبعٍ في ملفّات `_policy_files`."""
    return [(rel, n.decode()) for rel, body, _d in found for n in _POLICY_UPSTREAM if n in body]


def _policy_tree_problems(up):
    """⇒ (مشكلات، أقِيست شجرةُ سطح مكتب) لكلّ `VSCode-*` تحت `up`، ولـ`vscode-web` إن وُجد.

    والاسمُ يُطابَق بحالة حروفه: `glob` على ويندوز لا يميّزها، فكان `VSCode-*` يلتقط
    ‏`vscode-web` و`vscode-reh-*` شجرةَ سطح مكتب (قِيس) — والخادمُ لا يشحن ملفَّ سياسة.
    ومرسًى موجب على كلّ شجرةِ سطح مكتب: مسحٌ لا يجد `policies/` يخضرّ بلا قياس.
    والشجرةُ الثابتة تُمسَح **بلا مرسى**: لا يشحن المتصفّحُ ملفَّ سياسةٍ (قِيس: صفرٌ فيها)، فلا
    يُطلَب فيها ولا يحمرّ غيابُه. ويبقى مسحُها حارسًا على أن تبلغها gulp يومًا.
    """
    import glob as _glob
    trees = sorted(p for p in _glob.glob(os.path.join(up, "VSCode-*"))
                   if os.path.isdir(p) and os.path.basename(p).startswith("VSCode-"))
    web = os.path.join(up, "vscode-web")
    out = []
    for tree in trees + ([web] if os.path.isdir(web) else []):
        name = os.path.basename(tree)
        found = _policy_files(tree)
        # وشاهدٌ إيجابيّ: الرقعةُ بلغت المولِّد. ‏`policy.json` لينكس قيمٌ بلا أوصاف، فالشاهدُ على
        # ملفّات ADML وplist وحدها؛ ومرقِّعٌ يحذف الرابطَ أو ترميزٌ يُفسد مرساتَه يمرّ من الغياب.
        described = [b for r, b, _d in found if r.endswith((".adml", ".plist"))]
        if described and not any(_policy_link() in b for b in described):
            out.append("لا ملفَّ سياسةٍ في " + name + " يحمل رابطَ صفحة محراب (" + _policy_link().decode()
                       + ") — الرقعةُ لم تبلغ المولِّد، أو أفسد الترميزُ المرساة [BR-05]")
        # وشجرتا ويندوز وماك تحملان الوصفَ حتمًا (ADML وplist بلغة كلٍّ منهما)، فخلوُّهما منه يعني أنّ
        # الشاهدَ أعمى لا أنّ الرابطَ سليم — والمرسى أدناه يرضيه ملفُّ ADMX وحده.
        if not described and ("-win32-" in name or "-darwin-" in name):
            out.append("لا ملفَّ ADML أو plist في " + name + " — الشاهدُ على رابط صفحة محراب لا يقيس "
                       "شيئًا؛ تغيّرت أسماءُ ملفّات السياسة؟ [BR-05]")
        if tree != web and not any(d for _r, _b, d in found):
            out.append("لا ملفَّ سياسةٍ في " + name + " (لا `policies/` في جذر الشجرة ولا تحت "
                       "`app`) — نُقلت؟ حدِّث `_policy_files`، فالمسحُ لا يقيس شيئًا [BR-05]")
        out += ["ملفُّ سياسةٍ مشحونٌ يحمل هويّةَ المنبع (" + u + "): " + name + "/" + rel + " [BR-05]"
                for rel, u in _policy_leaks(found)]
    return out, bool(trees)


# ───────────────────────── L0-1: صياغة المرقِّعات ← lint_checks/syntax.py (يُستورَد هنا ليبقى ترتيبُ الفحوص) ─────────────────────────
from lint_checks import syntax  # noqa: E402,F401

# ‏مُجرِّدُ التعليقات يقرأ به L0-7 وL0-15 أيضًا فيسكن مساعدًا [TST-04].
from lint_checks._source import _code  # noqa: E402


# ───────────────────── L0-2، L0-2ب: سلامةُ رُقَع المنبع (diff) وبنيةُ FILES في مرقِّعات الجذر ← lint_checks/patch_shape.py (يُستورَد هنا ليبقى ترتيبُ الفحوص) ─────────────
from lint_checks import patch_shape  # noqa: E402,F401


# ───────── L0-فجوة: ما يكتبه مُرقِّعُ فجوة البطاقات، لا أين تقع مراسيه ← lint_checks/gap.py (يُستورَد هنا ليبقى ترتيبُ الفحوص) ─────────
from lint_checks import gap  # noqa: E402,F401


# ───────── L0-بطاقة/قوائم: ما يكتبه مُرقِّعا القسم 3 ─────────
def _load_build_module(fname, modname):
    import importlib.util
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(modname, os.path.join(ROOT, "build", fname))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = _dwb
    return mod


def _diff_lines(before, after):
    import difflib
    diff = list(difflib.unified_diff(before.splitlines(), after.splitlines(), n=0, lineterm=""))
    return ([d[1:] for d in diff if d.startswith("-") and not d.startswith("---")],
            [d[1:] for d in diff if d.startswith("+") and not d.startswith("+++")])


@check("بطاقةُ شريط الأنشطة: المُرقِّعُ (بعد رقعة الفجوة) يبوّب الالتصاقَ بسمتَي محراب في المواضع الثمانية ولا يمسّ غيرها")
def _activitybar_card_output():
    """يُشغَّل مُرقِّعُ الفجوة ثمّ مُرقِّعُ البطاقة على نسخةٍ من اللقطة — كما في البناء — ويُقرأ ما كتبه الثاني سطرًا سطرًا
    مقابلَ التصميم المكتوب هنا: شرطُ «مضغوطةٌ أو غيرُ محراب» في موضعَي الالتصاق في الشيفرة، وشرطُ «الشريطُ الجانبيّ
    غائبٌ أو سمةُ محراب» في فجوة الشريط الأيمن، والأصنافُ نفسُها في الورقة. ويُرفَض بلا رقعة الفجوة قبله.
    """
    import shutil
    import tempfile
    card = _load_build_module("patch_activitybar_card.py", "_mihrab_card")
    gap = _load_build_module("patch_floating_gap.py", "_mihrab_gap_for_card")
    # البطاقةُ تتبدّل مع الشرط نفسِه الذي يغيّر الفجوة، وإعادةُ الرسم عند تبديل السمة تُطلقها تغيّرُ الفجوة: لو تساوت
    # فجوتا محراب والمنبع لتبدّلت البطاقةُ بلا إعادة رسم (مراجعةُ الشيفرة).
    assert gap.GAP_PX != gap.UPSTREAM_GAP_PX, "GAP_PX = UPSTREAM_GAP_PX: البطاقةُ تتبدّل مع السمة بلا إعادة رسم"
    classes = sorted(_glass_theme_classes().values())
    rels = [rel for rel, _m, _e in card.FILES]
    assert sorted(r.rsplit("/", 1)[1] for r in rels) == ["activitybarPart.ts", "floatingPanels.css", "layoutService.ts"], rels
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    union = sorted(set(rels) | {rel for rel, _m, _e in gap.FILES})

    def tree(apply_gap):
        tmp = tempfile.mkdtemp(prefix="mihrab-card-")
        for rel in union:
            dst = os.path.join(tmp, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(snap, *rel.split("/")), dst)
        if apply_gap:
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_floating_gap.py"), tmp],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            assert r.returncode == 0, f"رقعةُ الفجوة خرجت {r.returncode}: {r.stderr.strip()[:200]}"
        return tmp

    # بلا رقعة الفجوة: رفضٌ صريح (‏isMihrabFloatingGap غائبة فلا تُصرَّف الشيفرة).
    tmp = tree(False)
    try:
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_activitybar_card.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode != 0 and "patch_floating_gap" in (r.stderr + r.stdout), (
            "مُرقِّعُ البطاقة طبّق بلا رقعة الفجوة — يستعمل isMihrabFloatingGap فلا تُصرَّف الشيفرة")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    tmp = tree(True)
    try:
        before = {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel in rels}
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_activitybar_card.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"مُرقِّعُ البطاقة خرج {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}"
        after = {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel in rels}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    mihrab = ", ".join("." + c for c in classes)
    joined = ":is(.modern-ui-compact, :not(:is(" + mihrab + ")))"
    cardsel = ":is(.nosidebar, " + mihrab + ")"
    cond = "\t\t&& (layoutService.isModernUICompact() || !isMihrabFloatingGap(layoutService))"
    imp = "isFloatingTopEdgeExposed{} }} from '../../../services/layout/browser/layoutService.js';"
    expect = {
        "layoutService.ts": ([], [cond, cond]),
        "activitybarPart.ts": (
            ["\t\t\t&& !this.layoutService.isVisible(Parts.SIDEBAR_PART);"],
            ["\t\t\t&& (!this.layoutService.isVisible(Parts.SIDEBAR_PART) || isMihrabFloatingGap(this.layoutService));"]),
        "floatingPanels.css": (
            [".monaco-workbench.floating-panels:not(.noactivitybar) .part.sidebar.left {",
             ".monaco-workbench.floating-panels:not(.noactivitybar) .part.sidebar.right {",
             ".monaco-workbench.floating-panels:not(.nosidebar):is(.panel-alignment-justify, .panel-alignment-right) .part.panel:is(.top, .bottom):not(.floating-part-outer-right) {",
             ".monaco-workbench.floating-panels:not(.modern-ui-compact).nosidebar .part.activitybar {",
             ".monaco-workbench.floating-panels:not(.modern-ui-compact).nosidebar .part.activitybar.right {"],
            [".monaco-workbench.floating-panels:not(.noactivitybar)" + joined + " .part.sidebar.left {",
             ".monaco-workbench.floating-panels:not(.noactivitybar)" + joined + " .part.sidebar.right {",
             ".monaco-workbench.floating-panels:not(.nosidebar)" + joined + ":is(.panel-alignment-justify, .panel-alignment-right) .part.panel:is(.top, .bottom):not(.floating-part-outer-right) {",
             ".monaco-workbench.floating-panels:not(.modern-ui-compact)" + cardsel + " .part.activitybar {",
             ".monaco-workbench.floating-panels:not(.modern-ui-compact)" + cardsel + " .part.activitybar.right {"]),
    }
    for rel in rels:
        dels, adds = _diff_lines(before[rel], after[rel])
        code = [re.sub(r"\s*// " + re.escape(card.MARK) + r".*$", "", a) for a in adds
                if not a.strip().startswith(("//", "/*"))]
        name = rel.rsplit("/", 1)[1]
        want_del, want_add = expect[name]
        if name == "activitybarPart.ts":
            # سطرُ الاستيراد يُضاف إليه isMihrabFloatingGap (قد يُحاذى معه سطرُ المرساة فيُعَدّ محذوفًا ومضافًا).
            want_del = [d for d in dels if d.endswith(imp.format(""))] + want_del
            want_add = [a for a in code if a.endswith(imp.format(", isMihrabFloatingGap"))] + want_add
            assert any(a.endswith(imp.format(", isMihrabFloatingGap")) for a in code), f"{rel}: لا استيرادَ لـisMihrabFloatingGap"
        assert sorted(dels) == sorted(want_del), f"{rel}: حُذف {dels} لا {want_del}"
        assert sorted(code) == sorted(want_add), f"{rel}: أُضيف {code} لا {want_add}"
        bad = [a for a in adds if not a.isascii()]
        assert not bad, f"{rel}: سطرٌ مُضافٌ غيرُ ASCII (يُسقط hygiene المنبع): {bad[0][:80]!r}"


@check("شريطا العنوان والحالة: المُرقِّعُ (بعد رقعة الفجوة) يطيلهما للشريط الرئيسيّ وحدَه مع سمتَي محراب ويضع صنفَيهما ويُبلغ الشبكة")
def _titlebar_card_output():
    """يُشغَّل مُرقِّعُ الفجوة ثمّ مُرقِّعُ شريط العنوان على نسخةٍ من اللقطة — كما في البناء — ويُقرأ ما كتبه الثاني سطرًا سطرًا
    مقابلَ التصميم المكتوب هنا: الارتفاعُ ‏`2 × فجوة + 28` بشرط الواجهة الحديثة بغير المضغوطة وسمةِ محراب، للشريط الرئيسيّ
    وحده (لا النوافذ المساعدة، ولا مستمعاتٍ فيها)، والشبكةُ تُبلَّغ مع السمة **والإعدادات**، والصنفُ الذي تتعلّق به الورقة؛
    وشريطُ الحالة حبّةً بارتفاع حبّة العنوان وفجوةٍ تحتها. ولا كتلةَ لإشارات المرور (المنبعُ يتوسّطها — مراجعةُ الشيفرة).
    ويُرفَض بلا رقعة الفجوة قبله."""
    import shutil
    import tempfile
    tb = _load_build_module("patch_titlebar_card.py", "_mihrab_titlebar")
    gap = _load_build_module("patch_floating_gap.py", "_mihrab_gap_for_titlebar")
    assert tb.CARD_PX == 28, f"ارتفاعُ الحبّة {tb.CARD_PX} لا 28 (ارتفاعُ حبّة شريط الحالة — L3 يقيس الاثنين)"
    assert (tb.TITLEBAR_CLASS, tb.STATUSBAR_CLASS) == ("mihrab-titlebar-card", "mihrab-statusbar-card"), (
        "صنفا الحبّتين في المُرقِّع غيرُ ما تتعلّق به الورقة")
    rels = [rel for rel, _m, _e in tb.FILES]
    assert sorted(rels) == sorted([tb.LAYOUT_REL, tb.BROWSER_REL, tb.NATIVE_REL, tb.STATUSBAR_REL]), rels
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    union = sorted(set(rels) | {rel for rel, _m, _e in gap.FILES})

    def tree(apply_gap):
        tmp = tempfile.mkdtemp(prefix="mihrab-titlebar-")
        for rel in union:
            dst = os.path.join(tmp, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(snap, *rel.split("/")), dst)
        if apply_gap:
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_floating_gap.py"), tmp],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            assert r.returncode == 0, f"رقعةُ الفجوة خرجت {r.returncode}: {r.stderr.strip()[:200]}"
        return tmp

    tmp = tree(False)
    try:
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_titlebar_card.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode != 0 and "patch_floating_gap" in (r.stderr + r.stdout), (
            "مُرقِّعُ شريط العنوان طبّق بلا رقعة الفجوة — يستعمل isMihrabFloatingGap فلا تُصرَّف الشيفرة")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    tmp = tree(True)
    try:
        before = {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel in rels}
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_titlebar_card.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"مُرقِّعُ شريط العنوان خرج {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}"
        after = {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel in rels}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    imp = ("import { Parts, IWorkbenchLayoutService, ActivityBarPosition, LayoutSettings, EditorActionsLocation, "
           "EditorTabsMode@@ } from '../../../services/layout/browser/layoutService.js';")
    sb_imp = "import { Parts, IWorkbenchLayoutService, LayoutSettings@@ } from '../../../services/layout/browser/layoutService.js';"
    mac_ret = ("\t\treturn @@ / (this.preventZoom ? getZoomFactor(getWindow(this.element)) : 1);")
    expect = {
        tb.LAYOUT_REL: ([], [
            "export const MIHRAB_TITLEBAR_CARD_HEIGHT = 28;",
            "export function getMihrabTitlebarHeight(layoutService: IWorkbenchLayoutService): number | undefined {",
            "\treturn layoutService.isFloatingPanelsEnabled() && !layoutService.isModernUICompact() && isMihrabFloatingGap(layoutService)",
            "\t\t? 2 * MIHRAB_FLOATING_PANEL_MARGIN + MIHRAB_TITLEBAR_CARD_HEIGHT",
            "\t\t: undefined;",
            "}", ""]),
        tb.BROWSER_REL: ([imp.replace("@@", "")], [
            imp.replace("@@", ", getMihrabTitlebarHeight"),
            "\t\tvalue = Math.max(value, this.mihrabTitlebarHeight ?? 0);",
            "", "\tprotected get mihrabTitlebarHeight(): number | undefined {",
            "\t\treturn this.isAuxiliary ? undefined : getMihrabTitlebarHeight(this.layoutService);",
            "\t}",
            "", "\t\tif (!this.isAuxiliary) {",
            "\t\t\tlet mihrabTitlebarHeight = this.mihrabTitlebarHeight;",
            "\t\t\tconst onMihrabTitlebarHeight = () => {",
            "\t\t\t\tconst height = this.mihrabTitlebarHeight;",
            "\t\t\t\tthis.element?.classList.toggle('mihrab-titlebar-card', height !== undefined);",
            "\t\t\t\tif (height !== mihrabTitlebarHeight) {",
            "\t\t\t\t\tmihrabTitlebarHeight = height;",
            "\t\t\t\t\tthis._onDidChange.fire(undefined);",
            "\t\t\t\t}",
            "\t\t\t};",
            "\t\t\tthis._register(this.themeService.onDidColorThemeChange(onMihrabTitlebarHeight));",
            "\t\t\tthis._register(this.configurationService.onDidChangeConfiguration(onMihrabTitlebarHeight));",
            "\t\t}",
            "\t\t\tthis.element.classList.toggle('mihrab-titlebar-card', this.mihrabTitlebarHeight !== undefined);"]),
        tb.NATIVE_REL: ([mac_ret.replace("@@", "(this.isCommandCenterVisible ? DEFAULT_CUSTOM_TITLEBAR_HEIGHT : this.macTitlebarSize)")], [
            mac_ret.replace("@@", "Math.max(this.isCommandCenterVisible ? DEFAULT_CUSTOM_TITLEBAR_HEIGHT : this.macTitlebarSize, this.mihrabTitlebarHeight ?? 0)")]),
        tb.STATUSBAR_REL: ([sb_imp.replace("@@", "")], [
            sb_imp.replace("@@", ", getMihrabTitlebarHeight, MIHRAB_TITLEBAR_CARD_HEIGHT, MIHRAB_FLOATING_PANEL_MARGIN"),
            "\tprivate get mihrabStatusbarCard(): boolean {",
            "\t\treturn this.getId() === Parts.STATUSBAR_PART && getMihrabTitlebarHeight(this.layoutService) !== undefined;",
            "\t}",
            "",
            "\t\tif (this.mihrabStatusbarCard) {",
            "\t\t\treturn Math.max(MIHRAB_TITLEBAR_CARD_HEIGHT - StatusbarPart.HEIGHT, 0) + MIHRAB_FLOATING_PANEL_MARGIN;",
            "\t\t}",
            "",
            "\t\tif (this.getId() === Parts.STATUSBAR_PART) {",
            "\t\t\tlet mihrabStatusbarCard = this.mihrabStatusbarCard;",
            # المستمعان كلاهما يحدّثان الحالةَ المحفوظة — بالسمة وحدها كان تغييرُ الكثافة يتركها قديمةً (مراجعةُ الاختبارات).
            "\t\t\tconst onMihrabStatusbarCard = () => {",
            "\t\t\t\tconst card = this.mihrabStatusbarCard;",
            "\t\t\t\tthis.element?.classList.toggle('mihrab-statusbar-card', card);",
            "\t\t\t\tif (card !== mihrabStatusbarCard) {",
            "\t\t\t\t\tmihrabStatusbarCard = card;",
            "\t\t\t\t\tthis._onDidChange.fire(undefined);",
            "\t\t\t\t}",
            "\t\t\t};",
            "\t\t\tthis._register(this.themeService.onDidColorThemeChange(onMihrabStatusbarCard));",
            "\t\t\tthis._register(this.configurationService.onDidChangeConfiguration(onMihrabStatusbarCard));",
            "\t\t}",
            "\t\tcontainer.classList.toggle('mihrab-statusbar-card', this.mihrabStatusbarCard);"]),
    }
    for rel in rels:
        dels, adds = _diff_lines(before[rel], after[rel])
        code = [re.sub(r"\s*// " + re.escape(tb.MARK) + r".*$", "", a) for a in adds
                if not a.strip().startswith(("//", "/*"))]
        want_del, want_add = expect[rel]
        assert sorted(dels) == sorted(want_del), f"{rel}: حُذف {dels} لا {want_del}"
        assert sorted(code) == sorted(want_add), (
            f"{rel}: الفرقُ عمّا يجب أن يُضاف: زائدٌ {sorted(set(code) - set(want_add))[:3]} · ناقصٌ {sorted(set(want_add) - set(code))[:3]}")
        bad = [a for a in adds if not a.isascii()]
        assert not bad, f"{rel}: سطرٌ مُضافٌ غيرُ ASCII (يُسقط hygiene المنبع): {bad[0][:80]!r}"


# بوّابةُ السمتين كما في الورقة — ما بعدها من المحدِّد يُقارَن بعينه.
_GLASS_GATE = (".monaco-workbench.floating-panels.modern-ui-frosted-glass:is(.mihrab-mihrab-themes-themes-mihrab-dark-color-theme-json, "
               ".mihrab-mihrab-themes-themes-mihrab-light-color-theme-json)")


def _gated_rules(body):
    """قواعدُ الورقة المبوَّبة بالسمتين: ‏[(ذيلُ المحدِّد بعد البوّابة، التصريحات)] لكلّ محدِّدٍ في القائمة."""
    out = []
    for sel, decls in _css_rules_any_depth(body):
        for part in _split_selector_list(sel):
            part = " ".join(part.split())
            if part.startswith(_GLASS_GATE):
                out.append((part[len(_GLASS_GATE):], dict(_css_decls(decls))))
    return out


def _window_controls_patched():
    """يُطبَّق مُرقِّعُ أزرار النافذة على نسخةٍ من اللقطة، ويعاد (الوحدة، {المسار: النصّ المرقَّع})."""
    import shutil
    import tempfile
    wc = _load_build_module("patch_glass_window_controls.py", "_mihrab_window_controls")
    want = sorted([wc.WINDOW_REL, wc.RELAUNCHER_REL, wc.DESKTOP_REL, wc.TITLEBAR_REL, wc.SESSIONS_TITLEBAR_REL])
    have = sorted(rel for rel, _m, _e in wc.FILES)
    assert have == want, (f"مُرقِّعُ أزرار النافذة يمسّ {have} لا {want} — نافذةُ الوكلاء تبني الأزرارَ نفسَها، "
                          "والافتراضُ المعلَن والقرارُ وطلبُ إعادة التشغيل ملفّاتٌ لا تفترق")
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    tmp = tempfile.mkdtemp(prefix="mihrab-wco-")
    try:
        for rel, _m, _e in wc.FILES:
            dst = os.path.join(tmp, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(snap, *rel.split("/")), dst)
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_glass_window_controls.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"مُرقِّعُ أزرار النافذة خرج {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}"
        return wc, {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel, _m, _e in wc.FILES}
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("أزرارُ النافذة: ‏getWindowControlsStyle المرقَّعةُ تُشغَّل بجدول حالات — custom ما لم يضبطها المستخدم، بقرارٍ واحدٍ في العمليّة الرئيسيّة والمحرّر، وطلبُ إعادة التشغيل يتبع النمطَ الفعليّ")
def _glass_window_controls_output():
    """يُشغَّل المُرقِّعُ على نسخةٍ من اللقطة، ثمّ **تُنفَّذ** الدالّةُ المرقَّعة نفسُها في node (بعد نزع أنواعها) بإعداداتٍ
    مزيّفةٍ بطبقاتٍ (افتراض/تطبيق/مستخدم) يُشتقّ منها ‏`getValue` و‏`inspect` معًا: فالحارسُ يقيس السلوكَ لا نصًّا يُقرأ.

    والقرارُ يُقرأ في طرفين يجب ألّا يفترقا (وإلّا رُسمت الأزرارُ مرّتين أو لم تُرسم): العمليّةُ الرئيسيّة ترى
    ‏`settings.json` الافتراضيَّ طبقةَ مستخدم، والمحرّرُ في ملفٍّ شخصيٍّ غيرِ افتراضيّ يرى الملفَّ نفسَه طبقةَ تطبيق
    (‏`window.controlsStyle` بنطاق APPLICATION). فكلُّ قيمةٍ في الملفّ تُجرَّب بالرؤيتين وتُطلب منهما نتيجةٌ واحدة — وبقيمٍ
    مختلفةٍ لـ‏`workbench.experimental.modernUI` التي لا تراها العمليّةُ الرئيسيّة (افتراضُها في المحرّر وحده)."""
    import shutil
    wc, patched = _window_controls_patched()
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    win, rel_src = patched[wc.WINDOW_REL], patched[wc.RELAUNCHER_REL]
    for rel, text in patched.items():
        before = set(_read(os.path.join(snap, *rel.split("/"))).splitlines())
        added = [ln for ln in text.splitlines() if ln not in before]  # كلُّ سطرٍ مُضاف، لا ما فيه الوسمُ وحده
        assert added, f"{rel}: لم يُضِف المُرقِّعُ سطرًا"
        bad = [ln for ln in added if not ln.isascii()]
        assert not bad, f"{rel}: سطرٌ مُضافٌ غيرُ ASCII (يُسقط hygiene المنبع): {bad[0][:80]!r}"
    # القرارُ يقرأ طبقتين من ‏IConfigurationValue: اسمٌ يتغيّر في المنبع لا يُصرَّف — يُكتشَف هنا لا بعد ساعاتٍ من البناء.
    cfg = _read(os.path.join(snap, "src", "vs", "platform", "configuration", "common", "configuration.ts"))
    iface = re.search(r"export interface IConfigurationValue<T> \{(.*?)\n\}", cfg.replace("\r\n", "\n"), re.S)
    assert iface, "IConfigurationValue غيرُ موجودةٍ في configuration.ts (اللقطة)"
    for field in ("userValue", "applicationValue"):
        assert re.search(rf"\breadonly {field}\?: T;", iface.group(1)), (
            f"IConfigurationValue بلا {field}: الرقعةُ تقرؤها ولا تُصرَّف")

    m = re.search(r"export function getWindowControlsStyle\(configurationService: IConfigurationService\): WindowControlsStyle \{\n(.*?)\n\}\n",
                  win.replace("\r\n", "\n"), re.S)
    assert m, "لم تُعثَر getWindowControlsStyle في window.ts المرقَّع"
    assert wc.MARK in m.group(1), "getWindowControlsStyle المستخرَجةُ بلا وسم الرقعة — يُختبَر جسمُ المنبع لا المرقَّع"
    body = re.sub(r"\b(getValue|inspect)<[^>()]*>\(", r"\1(", m.group(1))
    assert "<" not in re.sub(r"//.*", "", body), f"بقي نوعٌ لم يُنزَع من الدالّة: {body[:200]}"
    script = r"""
const [body, cases, defExpr] = [process.argv[1], JSON.parse(process.argv[2]), process.argv[3]];
const WindowControlsStyle = { NATIVE: 'native', CUSTOM: 'custom', HIDDEN: 'hidden' };
const TitlebarStyle = { NATIVE: 'native', CUSTOM: 'custom' };
const KEY = 'window.controlsStyle';
// the registered default (desktop.contribution) exists in the workbench only: the main process has no registry entry
const registered = mac => new Function('isMacintosh', 'return (' + defExpr + ');')(mac);
const out = cases.map(c => {
  // layers of window.controlsStyle: application (non-default profile), user; default only in the workbench
  const dflt = c.renderer ? registered(!!c.mac) : (c.mainDefault ?? undefined);  // main: no registry, or a default it may gain
  const layers = { defaultValue: dflt, applicationValue: c.application ?? undefined, userValue: c.user ?? undefined };  // JSON null = not set
  const value = c.user ?? c.application ?? dflt;
  const svc = {
    getValue: k => k === 'window' ? { controlsStyle: value } : k === KEY ? value : (k in c.settings ? c.settings[k] : undefined),
    inspect: k => k === KEY ? { ...layers, value } : { value: k in c.settings ? c.settings[k] : undefined },
  };
  const f = new Function('configurationService', 'isWeb', 'isMacintosh', 'getTitleBarStyle', 'WindowControlsStyle', 'TitlebarStyle', body);
  return f(svc, !!c.web, !!c.mac, () => c.titleBar ?? TitlebarStyle.CUSTOM, WindowControlsStyle, TitlebarStyle);
});
console.log(JSON.stringify({ out, declared: [registered(false), registered(true)] }));
"""
    # الافتراضُ المعلَن في محرّر الإعدادات (‏desktop.contribution) — يراه المحرّرُ وحده.
    desk = patched[wc.DESKTOP_REL].replace("\r\n", "\n")
    blk = re.search(r"'window\.controlsStyle': \{\n(.*?)\n\t\t\t\},", desk, re.S)
    assert blk, "لم تُعثَر كتلةُ window.controlsStyle في desktop.contribution المرقَّع"
    dm = re.search(r"^\t+'default': (.+?),(?:\s*//.*)?$", blk.group(1), re.M)
    assert dm, "كتلةُ window.controlsStyle بلا 'default'"
    MUI = "workbench.experimental.modernUI"
    cases = []  # (الوصف، الحالة، المتوقَّع)
    for in_file, want in ((None, "custom"), ("native", "native"), ("custom", "custom"), ("hidden", "hidden")):
        for mui in (None, True, False):  # الرئيسيّةُ لا ترى افتراضَ المحرّر؛ والتجاربُ تغيّره فيه
            st = {} if mui is None else {MUI: mui}
            label = f"الملفّ {in_file or 'بلا قيمة'}، الواجهةُ الحديثة {mui}"
            cases.append((f"{label} — كما تراه العمليّةُ الرئيسيّة", {"settings": st, "user": in_file}, want))
            # ولا يرتبط الحارسُ بأنّ الرئيسيّة بلا افتراض: لو عرفت افتراضَ المنبع ‏native لبقي القرارُ واحدًا.
            cases.append((f"{label} — كما تراها الرئيسيّةُ بافتراض native", {"settings": st, "user": in_file, "mainDefault": "native"}, want))
            cases.append((f"{label} — كما يراه المحرّر", {"settings": st, "user": in_file, "renderer": True}, want))
            cases.append((f"{label} — كما يراه محرّرُ ملفٍّ شخصيٍّ آخر",
                          {"settings": st, "application": in_file, "renderer": True}, want))
    cases += [
        ("macOS بلا قيمة", {"settings": {}, "mac": True}, "native"),
        ("macOS بلا قيمة في المحرّر", {"settings": {}, "mac": True, "renderer": True}, "native"),
        ("الويب بلا قيمة", {"settings": {}, "web": True}, "native"),
        ("شريطُ عنوان النظام بلا قيمة", {"settings": {}, "titleBar": "native"}, "native"),
    ]
    node = shutil.which("node")
    assert node, "node غيرُ موجود — الحارسُ يُنفِّذ الدالّةَ المرقَّعة ولا يكتفي بقراءتها"
    res = subprocess.run([node, "-e", script, body, json.dumps([c for _d, c, _w in cases]), dm.group(1)],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert res.returncode == 0, f"تنفيذُ getWindowControlsStyle فشل: {res.stderr.strip()[:300]}"
    result = json.loads(res.stdout)
    wrong = [f"{d}: {g} لا {w}" for (d, _c, w), g in zip(cases, result["out"]) if g != w]
    assert not wrong, "getWindowControlsStyle المرقَّعة: " + " · ".join(wrong[:4])
    # الافتراضُ المعلَن = ما تعيده الدالّةُ بلا قيمة. وإلّا فاختيارُ native في محرّر الإعدادات «يُعاد إلى الافتراض»
    # (‏settingsEditor2: القيمةُ المساوية للافتراض تُحذف) فلا يُكتب، وتبقى الأزرارُ مرسومةً والواجهةُ تقول native.
    assert result["declared"] == ["custom", "native"], (
        f"الافتراضُ المعلَن لـwindow.controlsStyle ‏{dm.group(1)} يعطي {result['declared']} (ويندوز/لينكس، macOS) "
        "لا [custom, native]: محرّرُ الإعدادات يكذب، واختيارُ native منه لا يُكتب")
    # والرجوعُ موثَّقٌ حيث يقرؤه المستخدم ما دام الافتراضُ custom: ملاحظاتُ الإصدار تُكتب يومَ صدوره، فقسمُ الموقع هو
    # ما يبقى قابلًا للفحص (مراجعةُ التجربة).
    ui = _read(os.path.join(ROOT, "site", "content", "interface.md"))
    sec = re.search(r"^## أزرار النافذة[^\n]*\n(.*?)(?=^## |\Z)", ui, re.M | re.S)
    assert sec and "`window.controlsStyle`" in sec.group(1) and "`native`" in sec.group(1), (
        "site/content/interface.md بلا قسم «أزرار النافذة» يقول كيف يعود المستخدمُ إلى أزرار النظام (‏window.controlsStyle ← native)")

    rl = rel_src.replace("\r\n", "\n")
    imp = re.search(r"import \{([^}]*)\} from '\.\./\.\./\.\./\.\./platform/window/common/window\.js';", rl)
    assert imp and re.search(r"\bgetWindowControlsStyle\b", imp.group(1)), (
        "relauncher يستدعي getWindowControlsStyle ولا يستوردها — لا يُصرَّف (يُكتشَف بعد ساعاتٍ من البناء)")
    settings = re.search(r"private static SETTINGS = \[(.*?)\];", rl, re.S)
    assert settings and "'window.controlsStyle'" in settings.group(1), "لم تُعثَر SETTINGS في relauncher"
    assert "modernUI" not in settings.group(1), (
        "طلبُ إعادة التشغيل يُصغي إلى الواجهة الحديثة: تبديلُها يسأل عن إعادة تشغيلٍ لا تغيّر الأزرار")
    obs = re.findall(r"this\.controlsStyle\.handleChange\(([^;]*)\)\);", rl)
    assert obs == ["getWindowControlsStyle(this.configurationService)"], (
        f"طلبُ إعادة التشغيل يراقب {obs} لا النمطَ الفعليّ (‏getWindowControlsStyle): كتابةُ custom وهو الفعليُّ تسأل بلا داعٍ")


@check("أسماءُ أزرار النافذة: تلميحٌ واسمٌ لقارئ الشاشة لكلّ زرٍّ في نافذتَي المحرّر والوكلاء، يتبع التكبيرَ، وعربيّتُه في حزمة اللغة")
def _window_controls_labels():
    """الأزرارُ المرسومة يبنيها المنبعُ ‏`div` بلا اسم، وأزرارُ النظام كانت مسمّاة: فقدُ الاسم تراجعٌ في الإتاحة لكلّ
    مستخدم. يُقاس في الملفّين المرقَّعين: كلُّ زرٍّ له ‏title و‏role و‏aria-label مترجَمة، و‏onDidChangeWindowMaximized
    **تُنفَّذ** فيُطلب «استعادة» مكبَّرةً و«تكبير» غيرَ مكبَّرة. والعربيّةُ في الملفّ التكميليّ بنصّ الإنجليزيّة، ومفاتيحُنا
    غائبةٌ عن حزمة اللغة (المفتاحُ يفوز على النصّ)، ووصفُ الإعداد العربيّ يذكر الافتراضَ وطريقَ الرجوع."""
    import shutil
    wc, patched = _window_controls_patched()
    node = shutil.which("node")
    assert node, "node غيرُ موجود — الحارسُ يُنفِّذ onDidChangeWindowMaximized المرقَّعة"
    script = r"""
const body = process.argv[1];
const el = () => { const a = {}; return { classList: { add() {}, remove() {} }, title: '', setAttribute(k, v) { a[k] = v; }, attrs: a }; };
const ThemeIcon = { asClassNameArray: () => [] };
const Codicon = { chromeMaximize: 1, chromeRestore: 2 };
const localize = (key, msg) => key + '|' + msg;
const run = (self, maximized, calls) => new Function('maximized', 'ThemeIcon', 'Codicon', 'localize', 'hide', 'show', body)
  .call(self, maximized, ThemeIcon, Codicon, localize, () => calls.push('hide'), () => calls.push('show'));
// one element through the real sequence: restored, maximized, restored again
const self = { maxRestoreControl: el(), resizer: undefined };
const seq = [false, true, false].map(m => { run(self, m, []); return { title: self.maxRestoreControl.title, aria: self.maxRestoreControl.attrs['aria-label'] }; });
// a window whose controls are not drawn (native title bar, macOS): no control, a resizer may still exist
const calls = []; let threw = null;
try { run({ maxRestoreControl: undefined, resizer: {} }, true, calls); } catch (e) { threw = String(e); }
console.log(JSON.stringify({ seq, threw, calls }));
"""
    line = lambda t, text: re.search(r"^\t+" + re.escape(text), t, re.M)  # سطرٌ حيّ، لا داخل تعليق
    lab = lambda key: f"{key}|{wc.LABELS[key][0]}"
    for rel in (wc.TITLEBAR_REL, wc.SESSIONS_TITLEBAR_REL):
        t = patched[rel].replace("\r\n", "\n")
        assert re.search(r"^import \{[^}]*\blocalize\b[^}]*\} from '[./]+nls\.js';", t, re.M), (
            f"{rel}: يستدعي localize ولا يستوردها — لا يُصرَّف (يُكتشَف بعد ساعاتٍ من البناء)")
        for var, key in (("minimizeIcon", wc.KEY_MINIMIZE), ("closeIcon", wc.KEY_CLOSE), ("this.maxRestoreControl", wc.KEY_MAXIMIZE)):
            named = (f"{var}.title = localize('{key}', \"{wc.LABELS[key][0]}\"); {var}.setAttribute('role', 'button'); "
                     f"{var}.setAttribute('aria-label', {var}.title);")
            # وزرُّ التكبير اسمُه الابتدائيّ عند الإنشاء: لا يتّكل على أنّ المنبعَ يستدعي المعالجَ أوّلَ مرّة.
            assert line(t, named), f"{rel}: الزرُّ {var} بلا اسمٍ كامل عند إنشائه (title وrole وaria-label بـ{key})، أو السطرُ معطَّلٌ بتعليق"
        m = re.search(r"\n\tprivate onDidChangeWindowMaximized\(maximized: boolean\): void \{\n(.*?)\n\t\}\n", t, re.S)
        assert m, f"{rel}: لم تُعثَر onDidChangeWindowMaximized"
        r = subprocess.run([node, "-e", script, m.group(1)], capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"{rel}: تنفيذُ onDidChangeWindowMaximized فشل: {r.stderr.strip()[:300]}"
        got = json.loads(r.stdout)
        mx, rs = lab(wc.KEY_MAXIMIZE), lab(wc.KEY_RESTORE)
        want = [{"title": mx, "aria": mx}, {"title": rs, "aria": rs}, {"title": mx, "aria": mx}]
        assert got["seq"] == want, f"{rel}: اسمُ زرّ التكبير لا يتبع الحال: {got['seq']} لا {want} (مستعادةً ثمّ مكبَّرةً ثمّ مستعادة)"
        # الاسمُ داخل حارس الزرّ: نافذةٌ أزرارُها من النظام بلا maxRestoreControl، والمعالجُ يجري لها أيضًا (والمقبضُ معه).
        assert got["threw"] is None and got["calls"] == ["hide"], (
            f"{rel}: onDidChangeWindowMaximized بلا زرٍّ مرسوم {got['threw'] or got['calls']} — الاسمُ خارج حارس maxRestoreControl "
            "يرمي في كلّ نافذةٍ بأزرار النظام ويُسقط معه المقبض")
    # العربيّة: مفاتيحُنا ليست في حزمة اللغة، فالخَبزُ يأخذها من الملفّ التكميليّ بنصّ الإنجليزيّة حرفًا [NLS-01].
    supplement = json.loads(_read(os.path.join(ROOT, "build", "mihrab_ar_supplement.json")))
    pack = json.loads(_read(os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json")))["contents"]
    pack_keys = {k for d in pack.values() if isinstance(d, dict) for k in d}
    strings = [(key, en, ar) for key, (en, ar) in wc.LABELS.items()]
    strings.append((wc.KEY_CONTROLS_STYLE, wc.CONTROLS_STYLE_TEXT, wc.CONTROLS_STYLE_AR))
    strings += list(wc.CONTROLS_STYLE_ENUM)
    desk = patched[wc.DESKTOP_REL].replace("\r\n", "\n")
    blk = re.search(r"'window\.controlsStyle': \{\n(.*?)\n\t\t\t\},", desk, re.S)
    assert blk, "لم تُعثَر كتلةُ window.controlsStyle في desktop.contribution المرقَّع"
    assert line(blk.group(1), f"'description': localize('{wc.KEY_CONTROLS_STYLE}', \"{wc.CONTROLS_STYLE_TEXT}\")"), (
        "وصفُ window.controlsStyle المرقَّع ليس النصَّ ذا المفتاح الجديد")
    enum = re.search(r"^\t+'enum': \[(.*?)\],", blk.group(1), re.M)
    descs = re.search(r"^\t+'enumDescriptions': \[[^\n]*\n(.*?)\n\t+\],", blk.group(1), re.M | re.S)
    assert enum and descs, "كتلةُ window.controlsStyle بلا enum أو enumDescriptions حيّة"
    # مفتاحُ شروحٍ واحد: لو أضافها المنبعُ يومًا لألحقت رقعتُنا ثانيًا باسمه — خطأُ تصريف (TS1117) لا يراه regex الأوّل.
    dup = re.findall(r"'(?:markdownE|e)numDescriptions':", blk.group(1))
    assert len(dup) == 1, f"كتلةُ window.controlsStyle فيها {len(dup)} مفتاحَ شروح — المنبعُ أضاف شروحَه فتكرّر المفتاح"
    values = re.findall(r"'([a-z]+)'", enum.group(1))
    got_desc = re.findall(r"^\t+localize\('([^']+)', \"([^\"]+)\"\),$", descs.group(1), re.M)
    want_desc = [(k, en) for k, en, _ar in wc.CONTROLS_STYLE_ENUM]
    assert got_desc == want_desc and [k.rsplit(".", 1)[1] for k, _en in got_desc] == values, (
        f"شروحُ القيم {[k for k, _ in got_desc]} لا تقابل enum {values} بترتيبه — يُشرح native بشرح custom")
    for key, en, ar in strings:
        # مفتاحٌ موجودٌ في الحزمة يفوز على النصّ (‏bake_nls_arabic): فيورّث ترجمةً لمعنًى آخر.
        assert key not in pack_keys, f"المفتاحُ {key} في حزمة اللغة: يفوز على الملفّ التكميليّ فيُترجَم بغير «{ar}»"
        assert supplement.get(en) == ar, (
            f"build/mihrab_ar_supplement.json: «{en[:50]}» ← {supplement.get(en)!r} لا «{ar[:40]}» — يظهر بالإنجليزيّة أو بمعنًى آخر")
    for must in ("«native»", "لتعود", "افتراضيًّا", "ويندوز 11"):
        assert must in wc.CONTROLS_STYLE_AR, f"وصفُ window.controlsStyle العربيّ لا يذكر «{must}» — لا يعرف المستخدمُ الافتراضَ ولا طريقَ الرجوع"


@check("أزرارُ النافذة المرسومة بإطارٍ منقَّطٍ عند المرور في التباين العالي وحده [HC-01]")
def _window_controls_hc_outline():
    """مرورُ المنبع على أزرار النافذة خلفيّةٌ ‎10%‎ (بيضاءُ، وسوداءُ في الفاتحة) لا تكاد تُرى في التباين العالي، وكلُّ شريط
    أدواتٍ غيرُها يُرسَم بإطارٍ منقَّط. فرقعةُ ‎037‎ تضيف الإطارَ نفسَه بلون ‏`toolbar.hoverOutline`: غيرُ معرَّفٍ في السمات العاديّة
    (عقدُ L1) فيبطل التصريحُ وقتَ الحساب ولا إطار، ولونُ حدّ التباين في العالية. يُقاس هنا:
    - الرقعةُ في الخطّة، ملفٌّ واحدٌ وكتلةٌ واحدة (كتلةٌ ثانيةٌ تلغي الإطارَ في قاعدةٍ أخرى كانت تمرّ — مراجعتا الشيفرة
      والاختبارات)، تضيف الإطارَ بذلك اللون إلى قاعدة المرور على أزرار النافذة وحدها ولا تحذف شيئًا؛
    - سمتا محراب العاديّتان لا تعطيان ‏`toolbar.hoverOutline` لونًا — وإلّا رُسم الإطارُ فوق حبّة الزجاج؛
    - سمتا التباين العالي (من ‏`uiTheme` في حزمة السمات): أوّلُ لونٍ معرَّفٍ في سلسلة الإطار (‏`toolbar.hoverOutline` ثمّ
      ‏`contrastActiveBorder` ثمّ ‏`focusBorder` كما يرث المنبع) غيرُ شفّاف — لونٌ شفّافٌ يخفي الإطارَ ولا يمسّه فحصٌ آخر؛
    - ولا قاعدةَ في أوراقنا الثلاث تمسّ ‏`outline` الأزرار (تُحمَّل بعد المنبع فتغلبه)."""
    rel = "patches/core/037-window-controls-hover-outline.patch"
    assert ("diff", rel, None) in M.APPLY_STEPS, f"{rel} ليست في APPLY_STEPS — لا تُطبَّق في البناء"
    patch = _read(os.path.join(ROOT, rel))
    assert patch.count("diff --git ") == 1 and len(re.findall(r"^@@ ", patch, re.M)) == 1, (
        f"{rel} ليست ملفًّا واحدًا بكتلةٍ واحدة — ما زاد عليها لا يقيسه هذا الفحص")
    body = patch[re.search(r"^@@[^\n]*\n", patch, re.M).end():]
    lines = body.splitlines()
    added = [l[1:].strip() for l in lines if l.startswith("+")]
    assert added == ["outline: 1px dashed var(--vscode-toolbar-hoverOutline);", "outline-offset: -1px;"], (
        f"{rel} لا تضيف الإطارَ المنقَّط بلون toolbar.hoverOutline وحده: {added}")
    assert not [l for l in lines if l.startswith("-")], f"{rel} تحذف من المنبع ما لا يلزم"
    first = next(i for i, l in enumerate(lines) if l.startswith("+"))
    sel = [l[1:].strip() for l in lines[:first] if l[1:].strip().endswith("{")]
    assert sel and sel[-1] == ".monaco-workbench .part.titlebar .window-controls-container > .window-icon:hover {", (
        f"{rel}: الإطارُ في قاعدة «{sel[-1] if sel else None}» لا قاعدةِ المرور على أزرار النافذة")
    ext = os.path.join(ROOT, "extensions", "mihrab-themes")
    for fn in M.GLASS_THEME_FILES:
        td = json.load(open(os.path.join(ext, "themes", fn), encoding="utf-8"))
        assert "toolbar.hoverOutline" not in td.get("colors", {}), (
            f"{fn} تعطي toolbar.hoverOutline لونًا — يُرسَم إطارٌ منقَّطٌ فوق حبّة أزرار النافذة الزجاجيّة")
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    hc = [t["path"] for t in pkg["contributes"]["themes"] if t.get("uiTheme") in ("hc-black", "hc-light")]
    assert hc, "لا سمةَ تباينٍ عالٍ في حزمة سمات محراب"
    def clear(v):  # شفّافٌ: ‏transparent، أو ‏#rgba/#rrggbbaa بألفا صفر
        v = v.strip().lower()
        return v == "transparent" or (re.fullmatch(r"#[0-9a-f]{4}", v) and v[4] == "0") or (re.fullmatch(r"#[0-9a-f]{8}", v) and v[7:] == "00")
    for p in hc:
        c = json.load(open(os.path.join(ext, p), encoding="utf-8")).get("colors", {})
        key = next((k for k in ("toolbar.hoverOutline", "contrastActiveBorder", "focusBorder") if c.get(k)), None)
        assert key and not clear(c[key]), (
            f"{p}: لونُ إطار المرور ({key}={c.get(key) if key else None}) غائبٌ أو شفّاف — لا يُرى الإطارُ في التباين العالي")
    sheets = {M.GLASS_CSS: _glass_body(), M.CSS_PATCH: _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH))),
              M.IDENTITY_CSS: _strip_css_comments(_read(os.path.join(ROOT, M.IDENTITY_CSS)))}
    touch = [(n, sel[-60:]) for n, body in sheets.items() for sel, d in _css_rules_any_depth(body)
             if "window-icon" in sel and re.search(r"(^|;)\s*outline", d)]
    assert not touch, f"قاعدةٌ في أوراقنا تمسّ إطارَ أزرار النافذة (تُحمَّل بعد المنبع فتغلبه): {touch[:1]}"


@check("حبّتا شريط العنوان وشريط الحالة: بحوافّ البطاقات، خارجَ المضغوطة، وجهةُ أزرار النافذة في ورقة الاتّجاه")
def _titlebar_statusbar_pills():
    """القسم ٧ و٨، كلُّ قاعدةٍ بمحدِّدها **كاملًا** (مُصابٌ يغيّر صنفًا في المحدِّد فيُميت القاعدة لا يمرّ — مراجعةُ الاختبارات):
    - الحبّةُ متماثلةٌ في ورقة الزجاج (فجوةٌ فوقها وتحتها، والهامشُ الخارجيّ من الجهتين)، كبسولةٌ مموَّهة، لا تلتقط الفأرة.
    - وحدتُها ‎1‎، و‏`--zoom-factor` في الحاوية «مضادّة التكبير» وحدَها — دائمًا كانت تضاعف التكبير (مراجعةُ الشيفرة).
    - عرضُ أزرار النافذة لكلّ منصّةٍ من المنبع (‎138‎ ويندوز، و‏env على لينكس، و‎70‎ macOS)، ولا حجزَ في الشاشة الكاملة؛
      والأزرارُ المرسومة حبّةٌ ‎112‎ (القسم ٧أ) حجزُها عرضُها والهامش، وأزرارُها كبسولات، والإغلاقُ أحمر.
    - المناطقُ الثلاث مموضَعةٌ بلا ‏z-index (عنوانُ النافذة النصّيُّ فوق الطبقة)، ومركزُ الأوامر كبسولة.
    - شريطُ الحالة حدٌّ شفّافٌ على الطرفين **والأسفل** (فجوةُ الحافّة)، كبسولةٌ بحشوةٍ تتوسّط بها البنود، ولا قاعدةَ غيرُها
      تمسّ حدوده.
    - كلُّها بالصنف الذي تضعه الشيفرة (لا النوافذ المساعدة) وخارجَ الكثافة المضغوطة.
    - وفي ورقة الاتّجاه: جهةُ الحبّة قبل الأزرار (القاعدة 40)، وحشوةُ المحتوى عن طرفيها (القاعدة 41)، والإغلاقُ يبلغ زاويةَ
      الشاشة في المكبَّرة (القاعدة 47)، وهامشُ حبّة الأزرار الخارجيّ (القاعدة 48)."""
    body = _glass_body()
    flat = lambda x: " ".join(x.split())
    rules = _gated_rules(body)
    TB = ":not(.modern-ui-compact) .part.titlebar.mihrab-titlebar-card > .titlebar-container"
    SB = ":not(.modern-ui-compact) .part.statusbar.mihrab-statusbar-card"
    has_ctl = ":has(> .titlebar-right > .window-controls-container)"
    has_icons = ":has(> .titlebar-right > .window-controls-container > .window-icon)"
    want_vars = {
        TB: {"--mihrab-titlebar-unit": "1", "--mihrab-titlebar-controls": "0px"},
        TB + ".counter-zoom": {"--mihrab-titlebar-unit": "var(--zoom-factor, 1)"},
        # الأزرارُ المرسومة ‎138‎ على ويندوز ولينكس، وطبقةُ النظام ‏.wco-enabled على لينكس من البيئة — كالمنبع بشروطه؛ كانت
        # ‏env للينكس كلّه فيصير الحجزُ ‎0‎ بأزرارٍ مرسومة (مراجعتا الشيفرة والاختبارات).
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)") + has_ctl:
            {"--mihrab-titlebar-controls": "calc(138px / var(--zoom-factor, 1))"},
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)") + ".counter-zoom" + has_ctl:
            {"--mihrab-titlebar-controls": "138px"},
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen).linux:not(.web)")
        + ":has(> .titlebar-right > .window-controls-container.wco-enabled)":
            {"--mihrab-titlebar-controls": "calc(100vw - env(titlebar-area-width, 100vw) - env(titlebar-area-x, 0px))"},
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen).mac:not(.web)") + ":has(.window-controls-container)":
            {"--mihrab-titlebar-controls": "70px"},
        # ‏٧أ: الأزرارُ المرسومة حبّةٌ ‎112px‎ بهامشٍ خارجيّ — الحجزُ عرضُها والهامش؛ ومع أزرار النظام (الحاويةُ فارغة) ‎138‎ كالمنبع.
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)") + has_icons:
            {"--mihrab-titlebar-controls": "calc(112px / var(--zoom-factor, 1) + var(--modern-ui-floating-card-outer-margin) * var(--mihrab-titlebar-unit))"},
        TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)") + ".counter-zoom" + has_icons:
            {"--mihrab-titlebar-controls": "calc(112px + var(--modern-ui-floating-card-outer-margin) * var(--mihrab-titlebar-unit))"},
    }
    got_vars = {}
    for tail, d in rules:
        v = {k: flat(x) for k, x in d.items() if k in ("--mihrab-titlebar-unit", "--mihrab-titlebar-controls")}
        if v:
            got_vars.setdefault(tail, {}).update(v)
    assert got_vars == want_vars, (
        "وحدةُ الحبّة وعرضُ أزرار النافذة (بمحدِّداتها كاملةً): "
        f"زائدٌ {[(k[-70:], got_vars[k]) for k in got_vars if got_vars[k] != want_vars.get(k)][:2]} · "
        f"ناقصٌ {[(k[-70:], want_vars[k]) for k in want_vars if got_vars.get(k) != want_vars[k]][:2]}")
    # كلُّ قاعدةٍ تمسّ الشريطَ أو شريطَ الحالة في الورقة بالصنف وخارجَ المضغوطة — بلا الصنف تُرسم في النوافذ المساعدة.
    for sel, _d in _css_rules_any_depth(body):
        for part in _split_selector_list(sel):
            part = flat(part)
            if (".part.titlebar" in part and ".titlebar-container" in part and "mihrab-glass" not in part) or ".part.statusbar" in part:
                if ".part.titlebar.inactive" in part or "workbench.parts.statusbar" in part:
                    continue
                assert ":not(.modern-ui-compact)" in part, f"حبّةٌ تبلغ الكثافةَ المضغوطة: «{part[-90:]}»"
                assert ".mihrab-titlebar-card" in part or ".mihrab-statusbar-card" in part, (
                    f"قاعدةُ حبّةٍ بلا الصنف الذي تضعه الشيفرة — تُرسم في النوافذ المساعدة: «{part[-90:]}»")
    layer = [d for tail, d in rules if tail == TB + "::before"]
    assert len(layer) == 1, f"{len(layer)} طبقةً لحبّة شريط العنوان"
    L = {k: flat(x) for k, x in layer[0].items()}
    want = ("calc(var(--modern-ui-floating-card-margin) * var(--mihrab-titlebar-unit)) "
            "calc(var(--modern-ui-floating-card-outer-margin) * var(--mihrab-titlebar-unit))")
    assert L.get("inset") == want, f"حبّةُ شريط العنوان ليست بحوافّ البطاقات: inset {L.get('inset')}"
    assert L.get("border-radius") == "999px", "حبّةُ شريط العنوان ليست كبسولة"
    assert L.get("backdrop-filter") == "blur(var(--mihrab-glass-blur)) saturate(var(--mihrab-glass-saturate))", (
        f"حبّةُ شريط العنوان بلا تمويه الزجاج: backdrop-filter {L.get('backdrop-filter')}")
    assert L.get("pointer-events") == "none" and L.get("position") == "absolute" and L.get("content") in ("''", '""'), (
        f"طبقةُ الحبّة ليست زخرفةً مطلقةً لا تلتقط الفأرة: {L}")
    regions = [d for tail, d in rules if tail == TB + " > :is(.titlebar-left, .titlebar-center, .titlebar-right)"]
    assert len(regions) == 1 and flat(regions[0].get("position", "")) == "relative" and "z-index" not in regions[0], (
        "المناطقُ الثلاث ليست مموضَعةً بلا z-index — عنوانُ النافذة النصّيُّ (مركزُ الأوامر مطفأ) يقع تحت طبقة الحبّة")
    # ‏٧أ: حبّةُ الأزرار المرسومة — كلُّ قاعدةٍ بتصريحاتها كلِّها (تصريحٌ زائدٌ كـ‏margin يغلب هامشَ القاعدة 41؛ مراجعةُ الشيفرة).
    WP = TB.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):is(.windows, .linux):not(.web)")
    WC = WP + " > .titlebar-right > .window-controls-container"
    one = lambda tail: [{k: flat(x) for k, x in d.items()} for t, d in rules if t == tail]
    pill = one(WC + ":has(> .window-icon)")
    want_pill = {"box-sizing": "border-box", "width": "calc(112px / var(--zoom-factor, 1))",
                 "height": "calc(100% - 2 * var(--modern-ui-floating-card-margin) * var(--mihrab-titlebar-unit))",
                 "padding": "0 calc(2px / var(--zoom-factor, 1))",
                 "position": "relative", "align-self": "center", "align-items": "center"}
    assert pill == [want_pill], f"حبّةُ الأزرار المرسومة ليست ‎112‎ بحوافّ حبّة الشريط: {pill}"
    assert one(WC.replace(".titlebar-container >", ".titlebar-container.counter-zoom >", 1)
               + ":has(> .window-icon)") == [{"width": "112px", "padding": "0 2px"}], "حبّةُ الأزرار في الحاوية المضادّة للتكبير ليست ‎112px‎"
    glass = one(WC + ":has(> .window-icon)::before")
    assert len(glass) == 1 and glass[0].get("backdrop-filter") == L.get("backdrop-filter") and glass[0].get("background") == L.get("background") and glass[0].get("inset") == "0" and glass[0].get("border-radius") == "999px" and glass[0].get("pointer-events") == "none", (
        f"حبّةُ الأزرار ليست طبقةَ زجاجٍ كحبّة الشريط: {glass}")
    assert one(WC + " > .window-icon") == [{"position": "relative", "width": "36px", "height": "24px", "border-radius": "999px"}], (
        "الأزرارُ ليست كبسولاتٍ ‎36×24‎ مموضَعةً فوق طبقة الزجاج")
    assert one(WC + " > .window-icon:hover") == [{"background-color": "color-mix(in srgb, currentColor 14%, transparent)"}], (
        "مرورُ الفأرة على زرٍّ لا يتبع لونَ النصّ في السمة")
    assert one(WC + " > .window-icon.window-close:hover") == [{"background-color": "#c42b1c", "color": "#fff"}], (
        "الإغلاقُ ليس أحمرَ ويندوز بعلامةٍ بيضاء عند مرور الفأرة")
    assert one(WC + " > .window-icon:active") == [{"background-color": "color-mix(in srgb, currentColor 22%, transparent)"}] \
        and one(WC + " > .window-icon.window-close:active") == [{"background-color": "color-mix(in srgb, #c42b1c 85%, transparent)"}], (
        "لا حالةَ ضغطٍ للأزرار (‎22%‎، والإغلاقُ أخفُّ حمرة)")
    # في المكبَّرة (حالُ هذه النافذة من زرّها، لا ‏.maximized على القشرة) تبلغ الأزرارُ أعلى الشاشة: ‎200px‎ تُقصّ بلا وحدات تكبير.
    corner = one(WC + ":has(> .window-max-restore.codicon-chrome-restore) > .window-icon::after")
    assert corner == [{"content": "''", "position": "absolute", "-webkit-app-region": "no-drag", "inset": "-200px 0 0"}], (
        f"الأزرارُ في المكبَّرة لا تبلغ أعلى الشاشة (طبقةٌ بلا رسمٍ ‎200px‎ لا تُسحَب، بحال هذه النافذة): {corner}")
    assert not [t for t, _d in rules if ".maximized" in t], "قاعدةٌ بـ‏.maximized على القشرة — يتبع آخرَ نافذةٍ كُبِّرت لا هذه"
    cc = [d for tail, d in rules
          if tail == TB + " > .titlebar-center > .window-title > .command-center .action-item.command-center-center"]
    assert len(cc) == 1 and cc[0].get("border-radius") == "999px", "مركزُ الأوامر ليس كبسولةً داخل الكبسولة"
    # خارج بوّابة الزجاج (ارتفاعُه من الشيفرة يقوم بلا زجاج — مراجعةُ الشيفرة)، وتحت «لا ألوانَ مفروضة» وحدها.
    # قائمةٌ لا قاموس، وقاعدةٌ واحدةٌ بالضبط لكلّ ذيل: نسخةٌ بالمحدِّد نفسِه **قبل** الأصليّة (لونُ حدٍّ، زوايا ‎0‎) كانت تُطوى
    # فيبقى الأخيرُ وحده (مراجعةُ الاختبارات).
    shape = [(" ".join(part.split())[len(_SHAPE_GATE):], d, at) for sel, d, at in _css_rules_in_context(body)
             for part in _split_selector_list(sel) if " ".join(part.split()).startswith(_SHAPE_GATE)]
    dup = [t for t in set(t for t, _d, _a in shape) if sum(1 for x, _d, _a in shape if x == t) != 1]
    assert not dup, f"قاعدةُ شكلٍ خارج البوّابة مكرَّرةٌ بمحدِّدها: {dup}"
    ctx = {(_SHAPE_GATE, t): (d, at) for t, d, at in shape}
    sbr = ctx.get((_SHAPE_GATE, " .part.statusbar.mihrab-statusbar-card"))
    assert sbr, "حبّةُ شريط الحالة ليست خارج بوّابة الزجاج بمحدِّدها — بلا زجاجٍ تصير كتلةً ‎38px‎ بنودُها في أعلاها"
    assert sbr[1] == ["@media (forced-colors: none)"], (
        f"حبّةُ شريط الحالة داخل {sbr[1]} لا «@media (forced-colors: none)» وحدها — داخل بوّابة الزجاج تسقط بلا زجاج")
    # ولا قاعدةَ داخل البوّابة على الحبّة أو ما فيها (هامشٌ على البنود يُزيحها عن الوسط — مراجعةُ الاختبارات).
    inside = [t[-70:] for t, _d in rules if "mihrab-statusbar-card" in t]
    assert not inside, f"قاعدةٌ لحبّة شريط الحالة أو ما فيها داخل بوّابة الزجاج: {inside[:2]}"
    # ولا ‏bottom على الإشعارات في الورقة إلّا قاعدتا الشكل (‏.visible داخل البوّابة كان يعيدها فوق الحبّة).
    nb = [flat(sel)[-70:] for sel, d in _css_rules_any_depth(body) if "notifications-" in sel and re.search(r"(^|;)\s*bottom\s*:", d)
          and not all(_is_shape_rule(x) for x in _split_selector_list(sel))]
    assert not nb, f"قاعدةٌ أخرى تُزيح الإشعاراتِ رأسيًّا: {nb[:2]}"
    sb = {k: flat(x) for k, x in _css_decls(sbr[0])}
    FS = "var(--vscode-workbench-statusbar-font-size, 12px)"
    RR = "var(--mihrab-statusbar-r)"
    want_sb = {"border-style": "solid", "border-color": "transparent",
               "border-width": "0 var(--modern-ui-floating-card-outer-margin) var(--modern-ui-floating-card-margin)",
               "background-clip": "padding-box",
               # نصفُ قطر الحبّة من ارتفاعها كما في الشيفرة: ‏max(28, HEIGHT) و‏HEIGHT = خطُّ الشريط × ‎22/12‎.
               "--mihrab-statusbar-r": f"calc(max(28px, {FS} * 11 / 6) / 2)",
               # إهليلجيٌّ يعوّض الحدَّ لكلّ محور: ‏999px كان يرسم زوايا ‎9×19‎ أعلى و‎9×9‎ أسفل (مراجعةُ الاختبارات).
               "border-radius": f"calc(var(--modern-ui-floating-card-outer-margin) + {RR}) / {RR} {RR} "
                                f"calc(var(--modern-ui-floating-card-margin) + {RR}) calc(var(--modern-ui-floating-card-margin) + {RR})",
               # البنودُ ‏HEIGHT تتوسّط الحبّة: ‏(حبّة − HEIGHT) / 2 — بخطٍّ أكبر لا تُضغط (مراجعةُ الشيفرة).
               "padding": f"calc({RR} - {FS} * 11 / 12) 10px",
               # ظلُّ المنبع المكتوبُ على العنصر يتبع الحافّةَ المقوَّسة فيُرسم قوسًا خارج الحبّة (مراجعةُ التجربة).
               "box-shadow": "none !important"}
    # المفاتيحُ كلُّها بعينها لا احتواؤها: تصريحٌ زائدٌ (‏border-top-width، ‏padding-bottom) يكسر الحبّة (مراجعةُ الاختبارات).
    assert sb == want_sb, (
        f"حبّةُ شريط الحالة ليست كبسولةً بحدٍّ شفّافٍ على الطرفين والأسفل وحشوةٍ تتوسّط بها البنود: "
        f"{ {k: v for k, v in sb.items() if want_sb.get(k) != v} } · ناقص {[k for k in want_sb if k not in sb]}")
    # الإشعاراتُ فوقها بفجوة البطاقات: ‏38 + 10 للمركز، والمنبثقاتُ أدنى بـ4 كالمنبع — كانت تغطّي الحبّة (مراجعةُ الشيفرة).
    for tail, val in ((_SHAPE_TAILS[1], "44px"), (_SHAPE_TAILS[2], "48px")):
        r = ctx.get((_SHAPE_GATE, tail))
        assert r and r[1] == [] and {k: flat(x) for k, x in _css_decls(r[0])} == {"bottom": val}, (
            f"إزاحةُ «{tail[-40:]}» فوق حبّة شريط الحالة: {r and (r[1], r[0].strip())} لا bottom {val} في أعلى الورقة")
    assert {t for (g, t) in ctx} == set(_SHAPE_TAILS), f"قواعدُ شكلٍ خارج البوّابة غيرُ المكتوبة: {sorted(ctx)}"
    r = ctx.get((_SHAPE_GATE, _SHAPE_TAILS[3]))
    assert r and r[1] == [] and {k: flat(x) for k, x in _css_decls(r[0])} == {"display": "none"}, (
        f"منقارُ بند الحالة فوق الحبّة: {r and (r[1], r[0].strip())} لا display none في أعلى الورقة")
    # ولا قاعدةَ أخرى في الورقة تمسّ حدودَ شريط الحالة أو قصَّ خلفيّته (قاعدةٌ لاحقةٌ تُلغي الحبّة — مراجعةُ الاختبارات).
    others = [(flat(sel)[-60:], k) for sel, d in _css_rules_any_depth(body) for k, _x in _css_decls(d)
              if ".part.statusbar" in sel and not flat(sel).endswith(SB) and re.match(r"border|background-clip|padding", k)]
    assert not others, f"قاعدةٌ أخرى تمسّ حدودَ حبّة شريط الحالة: {others[:2]}"
    rtl = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    pre = 'html[dir="rtl"] .monaco-workbench[dir="rtl"].floating-panels.modern-ui-frosted-glass' + TB
    R47 = (pre.replace(":not(.modern-ui-compact)", ":not(.modern-ui-compact):not(.fullscreen):not(.web)")
           + " > .titlebar-right > .window-controls-container:has(> .window-max-restore.codicon-chrome-restore)"
           + " > .window-icon.window-close.codicon-chrome-close::after")
    want_rtl = {
        pre + "::before": ("left", "calc(var(--mihrab-titlebar-controls, 0px) + var(--modern-ui-floating-card-margin) * var(--mihrab-titlebar-unit, 1))"),
        pre + " > .titlebar-left": ("padding-right", "calc((var(--modern-ui-floating-card-outer-margin) + 6px) * var(--mihrab-titlebar-unit, 1))"),
        pre + " > .titlebar-right > .window-controls-container": ("margin-right", "calc((var(--modern-ui-floating-card-margin) + 6px) * var(--mihrab-titlebar-unit, 1))"),
        # القاعدة 43: في الشاشة الكاملة لا أزرارَ ولا هامشَها — حشوةٌ بقدره وإلّا وقع شريطُ الأدوات خارج الحبّة.
        pre.replace('[dir="rtl"].floating-panels', '[dir="rtl"].fullscreen.floating-panels') + " > .titlebar-right":
            ("padding-left", "calc((var(--modern-ui-floating-card-margin) + 6px) * var(--mihrab-titlebar-unit, 1))"),
        # القاعدة 47: في المكبَّرة يبلغ الإغلاقُ حافّةَ النافذة (يسارًا في القشرة اليمينيّة)، والقاعدة 48: هامشُ حبّة الأزرار الخارجيّ.
        R47: ("left", "-200px"),
        pre + " > .titlebar-right > .window-controls-container:has(> .window-icon)":
            ("margin-left", "calc(var(--modern-ui-floating-card-outer-margin) * var(--mihrab-titlebar-unit, 1))"),
    }
    # كلُّ تصريحات المحدِّد لا آخرُها: ‏right:0 قبل ‏left، أو هامشٌ سالبٌ قبل الحشوة، كان ينجو (مراجعةُ الاختبارات).
    rtl_rules = [(flat(sel), [(k, flat(x)) for k, x in _css_decls(decls)]) for sel, decls in re.findall(r"([^{}]*)\{([^{}]*)\}", rtl)]
    # وقاعدةٌ واحدةٌ لكلّ محدِّد: كتلةٌ ثانيةٌ قبلها بالمحدِّد نفسِه (هامشٌ سالب) كانت تُطوى في القاموس (مراجعةُ الاختبارات).
    mine = lambda sel: ".part.titlebar" in sel or sel.endswith(".part.activitybar > .content") or "mihrab-statusbar-card" in sel
    many = [sel[-60:] for sel in set(s for s, _d in rtl_rules if mine(s)) if sum(1 for x, _d in rtl_rules if x == sel) != 1]
    assert not many, f"ورقةُ الاتّجاه: محدِّدٌ في أكثرَ من قاعدة: {many[:2]}"
    r47 = [ds for sel, ds in rtl_rules if sel.endswith(".window-close.codicon-chrome-close::after")]
    assert r47 == [[("left", "-200px")]], (
        f"القاعدة 47: الإغلاقُ في المكبَّرة لا يبلغ حافّةَ النافذة (‏left: -200px بمحدِّدٍ يغلب طبقةَ الزجاج): {r47}")
    got_rtl = {}
    for sel, ds in rtl_rules:
        if ".titlebar-container" in sel and "mihrab-titlebar" in sel:
            got_rtl[sel] = ds[0] if len(ds) == 1 else tuple(ds)
    assert got_rtl == want_rtl, (
        f"ورقةُ الاتّجاه (القواعد 40 و41 و47 و48): جهةُ الحبّة قبل أزرار النافذة وحشوةُ المحتوى عن طرفيها والإغلاقُ إلى الحافّة وهامشُ الحبّة — "
        f"{[(k[-60:], v) for k, v in got_rtl.items() if want_rtl.get(k) != v][:2] or 'ناقصة'}")
    # القاعدة 42: هوامشُ ‏.titlebar-right التلقائيّة معكوسة — وإلّا دُفع شريطُ أدوات التخطيط بعيدًا عن أزرار النافذة (فراغٌ بعرضها).
    tr = ".monaco-workbench[dir=\"rtl\"] .part.titlebar > .titlebar-container > .titlebar-right > "
    want_42 = {tr + ".center-adjacent-toolbar-container": {"margin-right": "0", "margin-left": "auto"},
               tr + ".update-toolbar-container": {"margin-left": "var(--vscode-spacing-size40)", "margin-right": "auto"},
               tr + ".action-toolbar-container": {"margin-left": "0", "margin-right": "auto"},
               # وقاعدتا الأخوّة معكوستين: يظهر شريطُ التحديث فلا يقتسم هامشان تلقائيّان الفراغ (مراجعةُ الشيفرة).
               tr + ".center-adjacent-toolbar-container:not(.has-no-actions):not(.overflowing) + .update-toolbar-container":
                   {"margin-right": "0", "margin-left": "var(--vscode-spacing-size40)"},
               tr + ".update-toolbar-container:not(.has-no-actions):not(.overflowing) + .action-toolbar-container":
                   {"margin-right": "0", "margin-left": "0"}}
    got_42 = {sel: dict(ds) for sel, ds in rtl_rules if sel in want_42}
    assert got_42 == want_42, f"القاعدة 42 (هوامشُ ‏.titlebar-right التلقائيّة معكوسة): {got_42}"
    # القاعدة 44: توسيطُ محتوى شريط الأنشطة معكوس — بإزاحة المنبع اليسرى يخرج من الشريط فتُقصّ الأزرارُ وإطارُ التركيز.
    s44 = '.monaco-workbench[dir="rtl"].floating-panels .part.activitybar > .content'
    # ولا قاعدةَ أخرى تمسّ جهةَ محتوى الشريط (أخصُّ منها تعيد إزاحةَ المنبع — مراجعةُ الاختبارات).
    other44 = [sel[-70:] for sel, ds in rtl_rules if sel.endswith(".part.activitybar > .content") and sel != s44
               and any(re.match(r"left|right|inset|margin", k) for k, _x in ds)]
    assert not other44, f"قاعدةٌ أخرى تمسّ جهةَ محتوى شريط الأنشطة: {other44}"
    got_44 = [dict(ds) for sel, ds in rtl_rules if sel == s44]
    assert got_44 == [{"left": "auto", "right": "calc((var(--modern-ui-activitybar-lane) - 2px) / 2)"}], (
        f"القاعدة 44 (توسيطُ محتوى شريط الأنشطة معكوس): {got_44}")
    # القاعدة 45: الإشعاراتُ فوق الحبّة بحافّة البطاقات (كان المركزُ يبرز ‎3px‎ عنها).
    n45 = '.monaco-workbench[dir="rtl"]:not(.nostatusbar):has(.part.statusbar.mihrab-statusbar-card) > '
    want_45 = {n45 + ".notifications-center:not(.bottom-left):not(.top-right)": {"left": "var(--modern-ui-floating-card-outer-margin)"},
               n45 + ".notifications-toasts:not(.bottom-left):not(.top-right)": {"left": "calc(var(--modern-ui-floating-card-outer-margin) - 4px)"}}
    got_45 = {sel: dict(ds) for sel, ds in rtl_rules if sel in want_45}
    assert got_45 == want_45, f"القاعدة 45 (الإشعاراتُ بحافّة البطاقات): {got_45}"
    # القاعدة 46: حشوةُ رأس المركز معكوسة — وإلّا التصق العنوانُ بانحناء الزاوية (مراجعةُ التجربة).
    h46 = '.monaco-workbench[dir="rtl"] > .notifications-center > .notifications-center-header'
    # وبزجاج محراب بقدر زاوية المركز (متغيّرُه لا يُعرَّف إلّا بسمتَي محراب خلف البوّابة، وإلّا ‎8px‎ المنبع).
    pr = "var(--mihrab-glass-menu-radius, 8px)"
    want_46 = {h46: {"padding-left": "5px", "padding-right": pr},
               ".modern-ui-notifications-dialogs" + h46: {"padding-left": "var(--vscode-spacing-size20)", "padding-right": pr}}
    got_46 = [(sel, dict(ds)) for sel, ds in rtl_rules if sel.endswith(".notifications-center-header")]
    assert sorted(got_46) == sorted(want_46.items()), f"القاعدة 46 (حشوةُ رأس مركز الإشعارات معكوسة): {got_46}"
    # وهوامشُ أزرار الرأس والبنود معكوسة — وإلّا وقع آخرُ زرٍّ على ‎2.8px‎ من الحافّة تحت الانحناء (مراجعةُ الشيفرة).
    t46 = ('.monaco-workbench[dir="rtl"] .notifications-list-container .notification-list-item .notification-list-item-toolbar-container .action-item{0}, '
           '.monaco-workbench[dir="rtl"] > .notifications-center > .notifications-center-header > .notifications-center-header-toolbar .action-item{0}')
    want_46b = [(t46.format(""), {"margin-right": "0", "margin-left": "4px"}),
                (t46.format(":first-child"), {"margin-right": "4px", "margin-left": "4px"})]
    got_46b = [(sel, dict(ds)) for sel, ds in rtl_rules if "toolbar .action-item" in sel and "notifications-center-header" in sel]
    assert got_46b == want_46b, f"القاعدة 46 (هوامشُ أزرار الإشعارات معكوسة): {got_46b}"


@check("mihrab-glass.css: شريطُ الأنشطة والصفوف ولوحةُ الأوامر والإشعارات (القسمان ٩ و١٠) بقيمها، والإشعاراتُ تُحسم على القشرة")
def _glass_activity_popups():
    """القسمان ٩ و١٠ كانا بلا حارس (مراجعةُ الاختبارات). والإشعاراتُ: المنبعُ يُصفّر ‏`--vscode-notifications-background` على
    العنصر نفسِه، فمتغيّرُ زجاجها يُعرَّف على القشرة **وحدها** — على العنصر كان شفّافًا كلَّه (مراجعتا الشيفرة والاختبارات)."""
    body = _glass_body()
    flat = lambda x: " ".join(x.split())
    for var, val in (("--mihrab-glass-item-radius", "12px"), ("--mihrab-glass-row-radius", "8px"), ("--mihrab-glass-menu-radius", "14px")):
        got = re.findall(re.escape(var) + r"\s*:\s*([^;]+);", body)
        assert [flat(g) for g in got] == [val], f"{var} = {got} لا [{val}]"
    rules, seen = {}, {}
    for tail, d in _gated_rules(body):
        rules.setdefault(tail, {}).update({k: flat(x) for k, x in d.items()})
        seen[tail] = seen.get(tail, 0) + 1
    AB = " .part.activitybar .action-item"
    want = {
        AB + " :is(.action-label, .active-item-indicator)": {"border-radius": "var(--mihrab-glass-item-radius)"},
        AB + ".checked .active-item-indicator": {"box-shadow": "inset 0 0 0 1px var(--mihrab-glass-accent-edge)"},
        # النشطُ تحت التركيز: الإطارُ وحده — حافّتُه بلونه نفسِه تحته (مراجعتا الشيفرة والتجربة).
        AB + ".checked:focus-visible .active-item-indicator": {"box-shadow": "none"},
        AB + ":focus-visible .action-label": {"outline": "2px solid var(--vscode-focusBorder) !important",
                                              "outline-offset": "-2px !important", "border-radius": "var(--mihrab-glass-item-radius)"},
        " .part:is(.sidebar, .auxiliarybar, .panel) .monaco-list-row": {"border-radius": "var(--mihrab-glass-row-radius)"},
        " .quick-input-widget .monaco-list-row": {"border-radius": "var(--mihrab-glass-row-radius)"},
        " .quick-input-widget:not(.quick-input-widget-overlay)": {
            "--modern-ui-glass-quick-input-background": "color-mix(in srgb, var(--modern-ui-solid-quick-input-background) calc(var(--modern-ui-glass-opacity, 80%) - 10%), transparent)",
            "border-radius": "var(--mihrab-glass-menu-radius)",
            "box-shadow": "0 0 0 1px var(--vscode-menu-border, var(--mihrab-glass-accent-edge)), 0 18px 48px var(--vscode-widget-shadow)"},
        " :is(.notification-toast, .notifications-center)": {
            "border-radius": "var(--mihrab-glass-menu-radius)",
            "box-shadow": "0 0 0 1px color-mix(in srgb, var(--vscode-focusBorder) 40%, transparent), 0 18px 48px var(--vscode-widget-shadow)"},
    }
    # بالمساواة الكاملة وقاعدةٍ واحدةٍ لكلّ ذيل: ‏outline-color: transparent في قاعدة التركيز نفسِها كان ينجو فيصير الإطارُ
    # غيرَ مرئيّ (مراجعةُ الاختبارات).
    for tail, decls in want.items():
        got = rules.get(tail, {})
        assert seen.get(tail) == 1 and got == decls, (
            f"«{tail.strip()[:60]}» ({seen.get(tail, 0)} قاعدة): {got} لا {decls}")
    # ولا قاعدةَ أخرى (بذيلٍ غير المكتوب) تمسّ زوايا هذه العناصر أو إطارَها أو متغيّرَ زجاجها — قاعدةٌ لاحقةٌ بذيلٍ آخر كانت
    # تُلغيها ولا تُرى (مراجعةُ الاختبارات).
    stray = [(tail.strip()[-60:], k) for tail, d in _gated_rules(body) if tail not in want and tail != ""
             and re.search(r"\.part\.activitybar \.action-item|\.quick-input-widget|notification", tail)
             for k in d if re.match(r"border-radius|outline|padding|--modern-ui-glass-", k)]
    assert not stray, f"قاعدةٌ أخرى تمسّ قيمَ القسمين ٩ و١٠: {stray[:3]}"
    notif = "color-mix(in srgb, var(--vscode-notifications-background) calc(var(--modern-ui-glass-opacity, 80%) - 10%), transparent)"
    assert rules.get("", {}).get("--modern-ui-glass-notifications-background") == notif, (
        "متغيّرُ زجاج الإشعارات ليس على القشرة بصيغته (لون الإشعارات بكثافة الإعداد ناقصَ عشر)")
    where = [flat(sel)[-60:] for sel, d in _css_rules_any_depth(body)
             if "--modern-ui-glass-notifications-background" in d and re.search(r"notification", sel)]
    assert not where, f"متغيّرُ زجاج الإشعارات معرَّفٌ على العنصر حيث يصفّر المنبعُ لونَه — شفّافٌ كلُّه: {where}"


@check("متغيّراتُ القوائم: المُرقِّعُ يبدّل الأرقامَ الأربعة في menu.ts بمتغيّراتٍ قيمتُها الافتراضيّةُ قيمةُ المنبع")
def _menu_tokens_output():
    """بلا ورقة الزجاج لا يتغيّر بكسل: ‏`24px` في موضعَي ارتفاع البند و`blur(12px)` يصيران متغيّراتٍ **افتراضُها هو
    نفسُه** — فلا أثرَ للرقعة في أيّ سمة. حارسٌ يقرأ ما كتبه المرقِّعُ لا أين وقعت مراسيه (درسُ القسم 2)."""
    import shutil
    import tempfile
    rel = "src/vs/base/browser/ui/menu/menu.ts"
    tmp = tempfile.mkdtemp(prefix="mihrab-menu-")
    try:
        dst = os.path.join(tmp, "menu.ts")
        shutil.copyfile(os.path.join(ROOT, "tests", "apply", "snapshot", *rel.split("/")), dst)
        before = _read(dst)
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_menu_tokens.py"), dst],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"المُرقِّعُ خرج {r.returncode}: {(r.stderr or r.stdout).strip()[:200]}"
        after = _read(dst)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    dels, adds = _diff_lines(before, after)
    code = [re.sub(r"\s*/\* mihrab-menu-tokens \*/", "", a) for a in adds]
    assert sorted(dels) == sorted(["\theight: 24px;", "\theight: 24px;", "\t\t\tbackdrop-filter: blur(12px);",
                                   "\topacity: 0.7;"]), f"حُذف {dels}"
    assert sorted(code) == sorted(["\theight: var(--mihrab-menu-item-height, 24px);", "\theight: var(--mihrab-menu-item-height, 24px);",
                                   "\t\t\tbackdrop-filter: blur(var(--mihrab-menu-blur, 12px));",
                                   "\topacity: var(--mihrab-menu-keybinding-opacity, 0.7);"]), f"أُضيف {code}"
    assert all(a.isascii() for a in adds), "سطرٌ مُضافٌ غيرُ ASCII"


# ترتيبُ المرقِّعات بعد متطلَّباتها (‏PATCHER_PREREQUISITES) يقيسه `_apply_plan_shape` على APPLY_STEPS — وهي ما
# يطبّقه البناءُ والتشغيلُ الحيّ وL1 معًا، فلا نسخةَ ثانيةً للترتيب تُقاس هنا.


# ───────── L0-2أ، L0-2ب (الجولات): وسمُ إصدار الرُقَع في كتلة الحقن وقائمةُ الجولات المُسقَطة ← lint_checks/inject.py (يُستورَد هنا ليبقى ترتيبُ الفحوص) ─────────────
from lint_checks import inject  # noqa: E402,F401


# ───────────────────── L0-3: اتّساق مانيفست الرُقَع ← lint_checks/manifest.py (يُستورَد هنا ليبقى ترتيبُ الفحوص) ─────────────
from lint_checks import manifest  # noqa: E402,F401


# ───────── L0-3ب: خطّةُ التطبيق (APPLY_STEPS) ومنفِّذُها ← lint_checks/apply_plan.py (يُستورَد هنا ليبقى ترتيبُ الفحوص) ─────────
from lint_checks import apply_plan  # noqa: E402,F401


# ───────── L0-4، L0-4ب: هويّةُ المنتج ← lint_checks/product.py (يُستورَد هنا ليبقى ترتيبُ الفحوص) ─────────
from lint_checks import product  # noqa: E402,F401


# ───────────── L0-5: مانيفست حزمة اللغة ↔ الملفّات ← lint_checks/langpack.py (يُستورَد هنا ليبقى ترتيبُ الفحوص) ─────────────
from lint_checks import langpack  # noqa: E402,F401


# ───────────────────── L0-6: lint طبقة CSS ─────────────────────
# ‏قراءةُ CSS ومحدِّداتُ الزجاج مشتركةٌ مع فجوة وبطاقة وL0-8 فتسكن مساعدًا [TST-04]؛ يبقى هنا ما يخصّ هذا القسم.
from lint_checks._css import (  # noqa: E402
    _SHAPE_GATE, _SHAPE_TAILS, _css_decls, _css_rules_any_depth, _css_rules_in_context, _glass_theme_classes,
    _is_shape_rule, _split_selector_list, _strip_css_comments)


@check("لقطة L1 مواكِبة لوسم المنبع المثبَّت (upstream.json)")
def _snapshot_matches_upstream():
    # يُغلق حلقيّة L1-في-CI: لو رُقِّي المنبع دون refresh_snapshot، يصير الفحص على لقطة
    # قديمة بلا معنى. نُلزِم أنّ وسم اللقطة = وسم upstream.json (وإلّا: حدِّث اللقطة).
    tag_file = os.path.join(ROOT, "tests", "apply", "snapshot", "SNAPSHOT_TAG.txt")
    up_file = os.path.join(ROOT, "upstream.json")
    # ‏اللقطةُ متتبَّعة، فغيابُها مسارٌ خاطئ لا «فرعٌ بلا لقطة»: نقلُ `apply/` دون تحديث هذا السطر
    # كان سيُحوِّل الفحصَ إلى نجاحٍ صامت [TST-02].
    assert os.path.isfile(tag_file), "لا %s — هل نُقلت اللقطة؟" % os.path.relpath(tag_file, ROOT)
    assert os.path.isfile(up_file), "لا upstream.json في الجذر %s" % ROOT
    up_tag = json.load(open(up_file, encoding="utf-8")).get("vscodium", {}).get("tag", "")
    snap_tag = ""
    for line in open(tag_file, encoding="utf-8"):
        if "tag:" in line:
            snap_tag = line.split("tag:", 1)[1].strip()
            break
    assert snap_tag == up_tag, (
        f"لقطة L1 ({snap_tag}) ≠ وسم المنبع ({up_tag}) — شغّل refresh_snapshot.py بعد ترقية المنبع")


@check("mihrab-rtl.css: أقواس متوازنة وكلّ قاعدة مقصورة على [dir=rtl]")
def _css_lint():
    css_path = os.path.join(ROOT, M.CSS_PATCH)
    text = _read(css_path)
    assert text.count("{") == text.count("}"), "أقواس CSS غير متوازنة"
    body = _strip_css_comments(text)
    # استخرج المحدّدات على المستوى الأعلى (قبل كلّ '{' بعمق 0)
    selectors, depth, buf = [], 0, []
    for ch in body:
        if ch == "{":
            if depth == 0:
                selectors.append("".join(buf).strip())
                buf = []
            depth += 1
        elif ch == "}":
            depth -= 1
            buf = []
        elif depth == 0:
            buf.append(ch)
    selectors = [s for s in selectors if s]
    assert len(selectors) >= 15, f"عدد قواعد CSS منخفض بشكل مريب: {len(selectors)}"
    for sel in selectors:
        # تخطَّ القواعد الشرطيّة (@media/@supports…) — محدّداتها الداخليّة تُفحَص بذاتها.
        if sel.lstrip().startswith("@"):
            continue
        # افحص **كلّ جزء بفاصلة** لا السلسلة كاملةً: «.foo, [dir=rtl] .bar» يحوي [dir=rtl]
        # لكنّ .foo عالميّ متسرّب — الفحص على المجموع يمرّره خطأً (نجاح كاذب).
        for part in sel.split(","):
            part = part.strip()
            if not part:
                continue
            # **لا استثناءَ بعد اليوم** [VA-05]: كان هنا إعفاءٌ لأصناف الهويّة، وقد نُقِلت
            # قواعدُها إلى `patches/mihrab-identity.css`. فصارت هذه الورقةُ **اتّجاهًا خالصًا**
            # وصار الشرطُ مطلقًا. وقاعدةُ هويّةٍ تُكتَب هنا سهوًا تسقط هنا صراحةً.
            assert '[dir="rtl"]' in part, (
                f"جزء محدّد غير مقصور على RTL (تسرّب عالميّ): «{part[:60]}» ضمن «{sel[:40]}…» — "
                f"إن كانت قاعدةَ هويّةٍ لا اتّجاه فمكانُها {M.IDENTITY_CSS} [VA-05]")
    # وحارسٌ معاكس: الأصنافُ نفسُها لا تعود إلى هنا من الباب الآخر.
    for idc in IDENTITY_CLASSES:
        assert idc not in body, (
            f"صنفُ هويّةٍ «{idc}» عاد إلى {M.CSS_PATCH} — مكانُه {M.IDENTITY_CSS} [VA-05]")


@check("محرّرُ الدمج [SC-02]: انعكاسُ اللوحات مقبولٌ عن قياس — فلا قاعدةَ تردُّه بيدٍ")
def _merge_editor_not_flipped_back():
    """يحرس القرارَ التاسع في `docs/rtl/typography-decisions.md` **ساكنًا**.

    القرارُ بالقبول قرارُ **إبقاءٍ**، وأخطرُ ما يصيبه أن يُنقَض ضمنًا بيدٍ حسنةِ النيّة:
    يقرأ أحدُهم القاعدةَ 3 (لوحا الفرق يُثبَّتان LTR) فيقيس عليها محرّرَ الدمج ويضيف
    قاعدةً «تُصلِح» الانعكاس — فيُلغى قرارٌ مبنيٌّ على قياسٍ حيٍّ بسطرٍ لا قياسَ خلفه.

    والقلبُ هنا **مشتقٌّ من `dir=rtl` على الجذر وحدَه**؛ فما يُمنَع هو **ردُّه يدويًّا**:
    ‏`direction` أو `flex-direction: row-reverse` أو `order` على حاويات اللوحات.
    والمنعُ على `mihrab-rtl.css` — الورقةُ الوحيدةُ التي تملك سطحَ العناصر المنبعيّة.
    """
    body = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    import re as _re
    # ‏**شاهدُ تفعيلٍ موجَبٌ قبل التأكيد السالب.** حكمُ هذا الفحص كلُّه «لا قاعدةَ تفعل
    # كذا»، والصوابُ **ألّا توجد** كتلةُ `.merge-editor` أصلًا — فالقرارُ قرارُ إبقاء.
    # فلا يصلح وجودُ الكتلة شاهدًا، ويصلح **أنّ المِسطرة ترى الورقة**: بلا كتلةٍ واحدةٍ
    # مُحلَّلةٍ يمرّ الفحصُ أخضرَ سواءٌ أكانت الورقةُ نظيفةً أم كان المحلِّلُ أعمى (انتقلت
    # الورقةُ، أو كُتبت بصياغةٍ متداخلةٍ لا يفهمها التعبيرُ النمطيّ). وهما حالان لا
    # يفرّق بينهما إلّا هذا التوكيد.
    blocks = [(m.group(1), m.group(2)) for m in _re.finditer(r"([^{}]*)\{([^{}]*)\}", body)]
    assert len(blocks) >= 20, (
        f"‏{len(blocks)} كتلةً فقط حُلِّلت من {M.CSS_PATCH} — المِسطرةُ لا ترى الورقة، "
        "وكلُّ تأكيدات هذا الفحص السالبةِ بعدها تمرّ على العمى لا على النظافة [SC-02].")
    touching = [b for b in blocks if "merge-editor" in b[0]]
    # كلُّ كتلةٍ محدِّدُها يمسّ `.merge-editor`: يُفحَص متنُها لا اسمُها.
    for sel, decls in touching:
        for prop, bad in (("direction", None),
                          ("flex-direction", "row-reverse"),
                          ("order", None)):
            hit = _re.search(r"(?<![\w-])" + prop + r"\s*:\s*([^;]+)", decls)
            if not hit:
                continue
            val = hit.group(1).strip()
            if bad is not None and bad not in val:
                continue
            raise AssertionError(
                f"قاعدةٌ تردُّ انعكاسَ محرّر الدمج يدويًّا: «{sel.strip()[:60]}» ⇐ {prop}: {val} — "
                "القرارُ التاسع [SC-02] قبِل الانعكاسَ عن قياسٍ حيّ (كلُّ لوحةٍ تحمل اسمَها ظاهرًا، "
                "فالموضعُ زائدٌ عن الاسم). إن كان معك قياسٌ ينقضه فانقض القرارَ في الوثيقة أوّلًا.")


@check("mihrab-identity.css [VA-05]: هويّةٌ خالصةٌ — أصنافُنا وحدَها وبلا خاصّيّةٍ اتّجاهيّة")
def _identity_css_lint():
    """يحرس **الحدَّين** اللذين يجعلان فصلَ الورقتين صادقًا لا محاسبيًّا.

    الفصلُ بلا حارسٍ يصير بابًا خلفيًّا: قاعدةُ اتّجاهٍ تُكتَب هنا فتنجو من قصر `[dir="rtl"]`
    المفروضِ على الورقة الأخرى — أي أنّ التنظيمَ نفسَه يصير ثغرة. فالشرطان:

      ‏(١) **كلُّ محدّدٍ يستهدف صنفًا نملكه.** فلا قاعدةَ عالميّةٌ تمسّ عنصرًا منبعيًّا. وهذا
          هو ما يُبرّر غيابَ `[dir="rtl"]` أصلًا: لا سطحَ للتسرّب.
      ‏(٢) **لا خاصّيّةَ اتّجاهيّةً واحدة.** `direction`/`text-align`/`float`/`clear`، والحوافُّ
          والحشواتُ والإزاحاتُ **الفيزيائيّةُ الجانبيّة** (`left`/`right`). أمّا `margin: 0 auto`
          فمتماثلٌ حول المحور ⇒ لا اتّجاه فيه، ويُقبَل.
    """
    import re
    path = os.path.join(ROOT, M.IDENTITY_CSS)
    text = _read(path)
    assert text.count("{") == text.count("}"), "أقواس CSS غير متوازنة في ورقة الهويّة"
    # الاستثناءُ المنبعيُّ ضيّقٌ ومحروس: كلُّ صنفٍ فيه مثبَّتٌ بعقد L1 (وإلّا صارت قاعدتُه خاملةً بصمت إن أعاد
    # المنبعُ تسميتَه)، ولا يدخله صنفٌ نملكه.
    _IDENTITY_UPSTREAM = [t for t, _w, _d in getattr(M, "IDENTITY_UPSTREAM_TARGETS", ())]
    def _pinned(t, contracts=M.UPSTREAM_CONTRACTS):
        # بحدود الصنف: إبرةٌ فيها «codicon-vscode-insiders» لا تثبّت «codicon-vscode».
        bound = re.compile(r"(?<![\w-])" + re.escape(t) + r"(?![\w-])")
        if any(bound.search(n) for _r, n, _w in contracts):
            return True

        def has(rel, sub):
            return any(r == rel and sub in n for r, n, _w in contracts)
        # صنفُ رمزٍ (‏codicon-<المعرّف>) لا يَرِد حرفيًّا: يُشتقّ من سطر تسجيله بقالب iconsStyleSheet.ts وباني الأصناف
        # في themables.ts — فالثلاثةُ معًا، كلٌّ في ملفّه، تثبّته.
        ident = t[len("codicon-"):]
        return (t.startswith("codicon-") and has("src/vs/base/common/codiconsLibrary.ts", f"register('{ident}', ")
                and has("src/vs/platform/theme/browser/iconsStyleSheet.ts",
                        ".codicon-${css.className(contribution.id)}:before {")
                and has("src/vs/base/common/themables.ts", "'codicon-' + id"))
    _derived = [("src/vs/platform/theme/browser/iconsStyleSheet.ts", ".codicon-${css.className(contribution.id)}:before {", ""),
                ("src/vs/base/common/themables.ts", "'codicon-' + id", "")]
    assert not _pinned("codicon-vscode", [("a.ts", "'codicon-vscode-insiders'", "")]), (
        "_pinned يثبّت صنفًا بجزءٍ من صنفٍ أطول — «codicon-vscode» من «codicon-vscode-insiders» [VA-05]")
    assert not _pinned("codicon-vscode", [("src/other.ts", "register('vscode', 0x1)", "")] + _derived), (
        "_pinned يقبل سطرَ تسجيلٍ من ملفٍّ آخر غير codiconsLibrary.ts [VA-05]")
    assert _pinned("codicon-vscode", [("src/vs/base/common/codiconsLibrary.ts", "register('vscode', 0x1)", "")] + _derived)
    for t in _IDENTITY_UPSTREAM:
        assert _pinned(t), (
            f"الصنفُ المنبعيّ «{t}» في IDENTITY_UPSTREAM_TARGETS بلا عقدٍ في UPSTREAM_CONTRACTS — قاعدتُه في "
            f"{M.IDENTITY_CSS} تخمد بصمت إن أعاد المنبعُ تسميتَه؛ أضِف عقدًا [VA-05]")
        assert t not in IDENTITY_CLASSES, f"«{t}» مملوكٌ ومنبعيٌّ معًا — احذفه من أحد الجدولين [VA-05]"
    def _upstream_part_ok(part):
        # صنفٌ منبعيٌّ معلَنٌ في محدِّدٍ مركّبٍ واحد. و‏predefined-file-icon يعمّ رموزَ كلّ المحرّرات (تبويبُ الطرفيّة
        # وغيرُه)، فلا يكفي وحده: يُقبل مقرونًا في المركّب نفسه بصنفٍ منبعيٍّ آخر (رمزِ VS Code).
        for comp in re.split(r"[\s>+~]+", part):
            hits = [t for t in _IDENTITY_UPSTREAM if re.search(r"\." + re.escape(t) + r"(?![\w-])", comp)]
            if any(t != "predefined-file-icon" for t in hits):
                return True
        return False
    assert not _upstream_part_ok(".predefined-file-icon::before"), (
        "VA-05 يقبل «.predefined-file-icon» وحده — قاعدةٌ تُفرغ رموزَ كلّ المحرّرات تمرّ [VA-05]")
    assert _upstream_part_ok(".predefined-file-icon.codicon-vscode::before") or "codicon-vscode" not in _IDENTITY_UPSTREAM
    body = _strip_css_comments(text)
    # القواعدُ في **كلّ عمق**: قراءةُ المستوى الأعلى وحده كانت تُعفي ما تحت ‏@media من الشرطَين كليهما
    # (محدِّدًا وخاصّيّاتٍ). ولا يُقبل من قواعد @ إلّا الشرطيّة (‏@media و‏@supports)؛ أمّا ‏@font-face و‏@keyframes
    # و‏@import فلا تستهدف صنفًا، فتفلت من الشرط الأوّل.
    rules = _css_rules_in_context(body)
    selectors = [s for s, _d, _a in rules if s]
    decls = [d for _s, d, _a in rules]
    # ولا تداخلَ أصليًّا (‏`.a { margin-left: 4px; & .b {…} }`): الإعلانُ قبل القاعدة الداخليّة يصير جزءًا من نصّ
    # محدِّدها فيفلت من فحص الخاصّيّات (مراجعةُ الاختبارات). الورقةُ مسطّحة، والشرطُ يُكتَب بـ@media.
    nested = [" ".join(s.split())[:60] for s in selectors if ";" in s or "&" in s]
    assert not nested, (
        f"تداخلُ CSS في {M.IDENTITY_CSS}: «{nested[0]}» — اكتب القاعدةَ الداخليّة مسطّحةً بمحدِّدها الكامل، "
        "فالإعلانُ قبلها يفلت من فحص الخاصّيّات الاتّجاهيّة [VA-05]")
    at_rules = sorted(set(re.findall(r"@[\w-]+", body)) - {"@media", "@supports"})
    assert not at_rules, (
        f"قاعدةُ @ غيرُ شرطيّةٍ في {M.IDENTITY_CSS}: {', '.join(at_rules)} — الورقةُ لا تحمل إلّا قواعدَ "
        "على أصنافٍ معلَنة، مغلَّفةً بـ@media/@supports عند الحاجة [VA-05]")
    assert selectors, f"{M.IDENTITY_CSS} بلا قواعد — الفصلُ بلا محتوًى فصلٌ صوريّ"
    for sel in selectors:
        for part in sel.split(","):
            part = part.strip()
            if not part:
                continue
            assert any(idc in part for idc in IDENTITY_CLASSES) or _upstream_part_ok(part), (
                f"محدّدٌ في {M.IDENTITY_CSS} لا يستهدف صنفَ هويّةٍ مملوكًا: «{part[:60]}» — "
                f"أصنافُ الهويّة المعلَنة: {', '.join(IDENTITY_CLASSES)}، والمنبعيّةُ المعلَنة: "
                f"{', '.join(_IDENTITY_UPSTREAM) or '—'} (‏IDENTITY_UPSTREAM_TARGETS)")
            assert "[dir=" not in part, (
                f"محدّدٌ مقصورٌ على اتّجاهٍ في ورقة الهويّة: «{part[:60]}» — مكانُه {M.CSS_PATCH}")
    # الخاصّيّاتُ الاتّجاهيّة المحظورة. `margin`/`padding` تُفحَص بالاختصار الجانبيّ وحدَه:
    # `margin: 0 auto` و`margin-bottom` غيرُ اتّجاهيّتَين، و`margin-left` اتّجاهيّة.
    # ‏`transform:` في القائمة **عن قصدٍ لا احتياطًا**: `scaleX(-1)` هو أداةُ القلب الأولى
    # في هذا المستودع (القاعدتان ٨ و٢٢ في ورقة الاتّجاه) — فقاعدةُ هويّةٍ تقلب رمزًا به
    # كانت تمرّ من الباب الخلفيّ نفسِه الذي بُني هذا الحارسُ لسدّه.
    BANNED = ("direction:", "text-align:", "float:", "clear:", "unicode-bidi:",
              "writing-mode:", "text-indent:", "flex-direction:", "order:", "transform:",
              "margin-left:", "margin-right:", "padding-left:", "padding-right:",
              "border-left:", "border-right:", "left:", "right:", "inset:", "inset-inline",
              "margin-inline", "padding-inline")
    for d in decls:
        flat = "".join(d.split()).lower()
        for prop in BANNED:
            assert prop not in flat, (
                f"خاصّيّةٌ اتّجاهيّةٌ «{prop.rstrip(':')}» في {M.IDENTITY_CSS} — "
                f"ورقةُ الهويّة لا تحمل اتّجاهًا؛ مكانُها {M.CSS_PATCH} [VA-05]")


_SESSIONS_WB = "src/vs/sessions/browser/workbench.ts"
_SESSIONS_PATCHER = "build/patch_sessions_identity.py"


def _sessions_identity_errors(patched, base):
    """أخطاءُ استيراد ورقة الهويّة في workbench.ts لنافذة الوكلاء بعد الترقيع: سطرٌ واحد، يشير إلى نسخة media/
    التي تنسخها `shell_assets` (‏apply.py: ‏MEDIA)، وبعد كلّ أوراق النافذة نفسِها كي تفوز عند تساوي الخصوصيّة."""
    import posixpath
    errs = []
    lines = patched.replace("\r\n", "\n").split("\n")
    ours = [i for i, ln in enumerate(lines) if re.match(r"import '[^']*/" + re.escape(base) + r"';", ln)]
    if len(ours) != 1:
        return [f"استيرادُ «{base}» في {_SESSIONS_WB} وقع {len(ours)} مرّةً لا مرّةً واحدة"]
    spec = re.match(r"import '([^']+)'", lines[ours[0]]).group(1)
    media = re.search(r'^MEDIA = "([^"]+)"', _read(os.path.join(ROOT, "patches", "apply.py")), re.M).group(1)
    target = posixpath.normpath(posixpath.join(posixpath.dirname(_SESSIONS_WB), spec))
    if target != f"{media}/{base}":
        errs.append(f"الاستيرادُ يشير إلى {target} لا إلى {media}/{base} حيث تنسخها shell_assets — esbuild "
                    "لن يجدها")
    own = [i for i, ln in enumerate(lines) if re.match(r"import '\./media/[^']+\.css';", ln)]
    if not own or ours[0] < max(own):
        errs.append("استيرادُ ورقة الهويّة ليس بعد أوراق نافذة الوكلاء — لا تفوز عند تساوي الخصوصيّة")
    return errs


def _sessions_identity_wired(base, inj):
    """ورقةُ الهويّة تبلغ نافذةَ الوكلاء [VA-05 · BR-07]: حزمتُها مستقلّةٌ لا تستورد workbench.ts المحرّر.
    خطوةٌ في الخطّة بعد `shell_assets` (ينفّذها `patches/apply.py` في البناء) ← سلوكُه على اللقطة
    (‏مكانُ الاستيراد ومسارُه، وidempotent) ← وشاهدُ L2 على ‏sessions.desktop.main.css."""
    import tempfile
    step = ("patcher", _SESSIONS_PATCHER, _SESSIONS_WB)
    steps = list(M.APPLY_STEPS)
    assert step in steps, f"لا خطوةَ {step} في APPLY_STEPS — ورقةُ الهويّة لا تبلغ نافذةَ الوكلاء [VA-05]"
    assert steps.index(("shell", "shell_assets", None)) < steps.index(step), (
        "خطوةُ نافذة الوكلاء قبل shell_assets — الاستيرادُ يشير إلى ورقةٍ لم تُنسَخ بعد [VA-05]")
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_SESSIONS_WB.split("/")))
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "workbench.ts")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(snap)
        runs = [subprocess.run([sys.executable, "-B", os.path.join(ROOT, _SESSIONS_PATCHER), path],
                               capture_output=True) for _ in range(2)]
        patched = _read(path)
    assert all(r.returncode == 0 for r in runs), (
        f"{_SESSIONS_PATCHER} فشل على اللقطة: {runs[0].stderr.decode('utf-8', 'replace')[:200]}")
    errs = _sessions_identity_errors(patched, base)
    assert not errs, "؛ ".join(errs) + " [VA-05]"
    # الحارسُ يعضّ: استيرادٌ قبل أوراق النافذة، ومسارٌ لا تنسخ إليه shell_assets، واستيرادٌ مكرَّر.
    good = re.search(r"\nimport '[^']*/" + re.escape(base) + r"';[^\n]*", patched.replace("\r\n", "\n")).group(0)
    clean = patched.replace("\r\n", "\n").replace(good, "", 1)
    first = clean.index("\nimport './media/")
    for label, bad, frag in (
            ("قبل أوراق النافذة", clean[:first] + good + clean[first:], "ليس بعد أوراق"),
            ("مسارٌ آخر", patched.replace("/workbench/browser/media/", "/sessions/browser/media/"), "لا إلى"),
            ("مكرَّر", patched.replace(good, good + good), "مرّةً لا مرّةً واحدة")):
        assert any(frag in e for e in _sessions_identity_errors(bad, base)), (
            f"_sessions_identity_errors لا يعضّ على «{label}»")
    for probe in ("def _sessions_identity_css", "sheet.count(witness) >= _IDENTITY_SRC.count(witness)",
                  "assert cls in sheet"):
        assert probe in inj, (
            f"شاهدُ L2 على ورقة نافذة الوكلاء («{probe}») سقط من check_injected.py — لا دليلَ على وصولها [VA-05]")


@check("ورقة الهويّة [VA-05]: محقونةٌ في مسار البناء كلِّه — لا ملفًّا يتيمًا")
def _identity_css_wired():
    """ملفٌّ مُنشأٌ ولا يُنسَخ ولا يُستورَد **أسوأُ من عدمه**: يُقرأ في المستودع كأنّه يعمل.

    فالفصلُ لا يكتمل بإنشاء ملفّ، بل بأن يبلغ الحزمةَ. والمسارُ كلُّه: خطوةُ `shell_assets` في APPLY_STEPS
    (يطبّقها المنفِّذ في البناء والتشغيل الحيّ) ← المنفِّذُ ينسخ ‏`M.IDENTITY_CSS` إلى media/ (بايتاتُه يقيسها
    `_apply_shell_assets`) ← الاستيراد (‏`patch_workbench_rtl.py`).
    """
    base = os.path.basename(M.IDENTITY_CSS)
    assert ("shell", "shell_assets", None) in [tuple(x) for x in M.APPLY_STEPS], (
        "لا خطوةَ shell_assets في APPLY_STEPS — لا تُنسَخ الأوراقُ إلى media/ فورقةُ الهويّة يتيمة [VA-05]")
    wiring = [
        ("patches/apply.py", "m.IDENTITY_CSS", "نسخُها إلى media/ في المنفِّذ"),
        ("build/patch_workbench_rtl.py", "media/" + base, "استيرادُها في workbench.ts"),
    ]
    for rel, needle, what in wiring:
        text = _read(os.path.join(ROOT, rel))
        assert needle in text, f"{what}: لا ذكرَ لـ«{needle}» في {rel} — ورقةُ الهويّة يتيمة [VA-05]"
    # **وترتيبُ الاستيراد جزءٌ من العقد لا تفصيل**: ورقةُ الهويّة تأتي ثانيةً كي تفوز عند
    # تساوي الخصوصيّة. وعكسُ السطرين تغييرٌ صامتٌ لا يُسقِط بناءً ولا مِجَسًّا.
    wb = _read(os.path.join(ROOT, "build/patch_workbench_rtl.py"))
    i_rtl = wb.find("media/" + os.path.basename(M.CSS_PATCH))
    i_id = wb.find("media/" + base)
    assert 0 <= i_rtl < i_id, (
        "ترتيبُ استيراد الورقتين معكوسٌ في patch_workbench_rtl.py — الهويّةُ يجب أن تأتي "
        "بعد الاتّجاه كي تفوز عند تساوي الخصوصيّة [VA-05]")
    # **والوسمُ لا يكفي وحدَه للـidempotency بعد نموّ الرُقعة**: شجرةٌ رُقِّعت قبل VA-05
    # تحمل الوسمَ وتنقصها ورقةُ الهويّة، فالتخطّي بالوسم كان يترك الشعارَ غائبًا بلا خطأ.
    assert "IDENTITY_IMPORT in text" in wb, (
        "patch_workbench_rtl.py يتخطّى بالوسم وحدَه — شجرةٌ مُرقَّعةٌ بنسخةٍ أقدم لن تُكمَل، "
        "فتخرج ترويسةُ الترحيب بلا شعارٍ ولا رسالةَ خطأ [VA-05]")
    # **والمِجَسُّ الخامس**: مِجَسّات L2 هي دليلُ الوصول الوحيد بعد التحزيم — سقوطُها من
    # `check_injected.py` يترك الاستيرادَ بلا شاهد.
    inj = _read(os.path.join(ROOT, "tests/bundle/check_injected.py"))
    for cls in IDENTITY_CLASSES:
        assert cls in inj, (
            f"مِجَسُّ «{cls}» سقط من توكيدات L2 — لا دليلَ على وصول ورقة الهويّة [VA-05]")
    # كلُّ مِجَسٍّ باسمه لا الجدولُ وحده: الجدولُ يُذكَر في مِجَسَّي سطح المكتب والويب معًا، فسقوطُ أحدهما يخفى.
    for probe, where in (('CSS, witness, _IDENTITY_SRC.count(witness))', "حزمة سطح المكتب"),
                         ("css.count(witness) >= _IDENTITY_SRC.count(witness)", "ورقة الويب الثابتة")):
        assert probe in inj, (
            f"شواهدُ قواعد الهويّة على أصنافٍ منبعيّة سقطت من توكيدات L2 في {where} — لا دليلَ على وصولها [VA-05]")
    _sessions_identity_wired(base, inj)
    ident = _read(os.path.join(ROOT, M.IDENTITY_CSS))
    for cls, witness, what in M.IDENTITY_UPSTREAM_TARGETS:
        assert witness in ident, (
            f"شاهدُ L2 «{witness}» ({what}) ليس في {M.IDENTITY_CSS} — مِجَسٌّ يبحث عمّا لا نشحنه [VA-05]")


BACKDROP_QUERY = "@container style(--mihrab-window-backdrop: clear) or style(--mihrab-window-backdrop: blur)"


def _glass_backdrop_split():
    """ورقةُ الزجاج بلا تعليقاتٍ قسمين [AC-05]: النافذةُ المُصمَتة (كلُّ شيءٍ إلّا كتلةَ ‏`@container style(--mihrab-window-backdrop…)`)،
    وجسمُ تلك الكتلة. حرّاسُ التباين تقيس المُصمَتةَ كما كانت، وحارسُ النافذة الشفّافة (‏_glass_window_backdrop) يقيس
    الكتلةَ بأرضيّاتها فوق الأسود والأبيض — وإلّا عدّت الحرّاسُ تعريفَي الكثافة اثنين فلم تدرِ أيَّهما تقيس."""
    body = _strip_css_comments(_read(os.path.join(ROOT, M.GLASS_CSS)))
    i = body.find(BACKDROP_QUERY)
    if i < 0:
        return body, None
    assert body.count(BACKDROP_QUERY) == 1, f"كتلةُ النافذة الشفّافة مكرَّرة في {M.GLASS_CSS}"
    open_ = body.index("{", i)
    depth, j = 0, open_
    while True:
        depth += {"{": 1, "}": -1}.get(body[j], 0)
        if depth == 0:
            break
        j += 1
    return body[:i] + body[j + 1:], body[open_ + 1:j]


def _glass_body():
    """ورقةُ الزجاج بلا تعليقاتٍ كما تُرسَم في نافذةٍ مُصمَتة (بلا كتلة النافذة الشفّافة)."""
    return _glass_backdrop_split()[0]


def _backdrop_patch_texts():
    """ما تكتبه ‏build/patch_window_backdrop.py في كلّ ملفّ (نصوصُها الجديدة موصولة) — من الوحدة نفسِها لا من مصدرها نصًّا."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_mihrab_patch_window_backdrop", os.path.join(ROOT, "build", "patch_window_backdrop.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {rel.rsplit("/", 1)[1]: "\n".join(new for _old, new, _n in edits) for rel, _mark, edits in mod.FILES}


BACKDROP_RELEASES = ("10.0.19045", "10.0.22000", "10.0.22621", "10.0.26300")
BACKDROP_VALUES = ("none", "clear", "blur", None, "acrylic")


def _backdrop_expected(win, native, value, rel):
    """النوعُ الذي يجب أن تعيده ‏mihrabWindowBackdrop: ويندوز بشريطٍ مخصَّص وحده؛ ‏none مُصمَتة؛ ‏clear بطلبه؛ وما سواهما
    (الغيابُ وقيمةٌ غريبة) زجاجُ النظام على ويندوز ١١ ‏22H2 (البناء ‎22621‎) فأحدث، وقبله مُصمَتة."""
    if not win or native or value == "none":
        return None
    if value == "clear":
        return "clear"
    return "blur" if int(rel.split(".")[2]) >= 22621 else None


_BACKDROP_TABLE = []


def _backdrop_table():
    """يُشغِّل ‏mihrabWindowBackdrop كما تكتبها الرقعةُ (بلا أنواعها) بـnode على كلّ (ويندوز، أصليّ، القيمة، الإصدار) — مرّةً واحدة."""
    if _BACKDROP_TABLE:
        return _BACKDROP_TABLE[0]
    wt = _backdrop_patch_texts()["windows.ts"]
    i = wt.index("export function mihrabWindowBackdrop(")
    fn = wt[i:wt.index("\n}\n", i) + 2]
    js = re.sub(r"^export function mihrabWindowBackdrop\(configurationService: IConfigurationService\): [^{]+\{",
                "function mihrabWindowBackdrop(configurationService) {", fn)
    js = js.replace("getValue<unknown>(", "getValue(")
    assert js.startswith("function mihrabWindowBackdrop(configurationService) {") and "<" not in js, (
        f"توقيعُ mihrabWindowBackdrop تغيّر فلا يُشغَّل: {fn[:120]}")
    cases = [[w, n, v, r] for w in (True, False) for n in (False, True) for v in BACKDROP_VALUES for r in BACKDROP_RELEASES]
    script = ("const C=JSON.parse(process.argv[1]);const out={};for(const [w,n,v,r] of C){"
              "const isWindows=w;const hasNativeTitlebar=()=>n;const release=()=>r;"
              "const configurationService={getValue:k=>k==='mihrab.appearance.windowBackdrop'?(v??undefined):undefined};"
              "const f=eval('('+process.argv[2]+')');const x=f(configurationService);"
              "out[JSON.stringify([w,n,v,r])]=x===undefined?null:x;}console.log(JSON.stringify(out));")
    try:
        res = subprocess.run(["node", "-e", script, json.dumps(cases), js], capture_output=True, text=True, encoding="utf-8", timeout=120)
    except FileNotFoundError:
        raise AssertionError("لا node — جدولُ mihrabWindowBackdrop لا يُشغَّل")
    assert res.returncode == 0, f"تعذّر تشغيلُ mihrabWindowBackdrop: {res.stderr[-300:]}"
    _BACKDROP_TABLE.append(json.loads(res.stdout))
    return _BACKDROP_TABLE[0]


def _strip_not(selector):
    """يحذف `:not(…)` بما فيها: صنفٌ داخلها **نفيٌ** لا شرط — `.x:not(.gate)` خارج البوّابة."""
    out, i = [], 0
    while i < len(selector):
        if selector.startswith(":not(", i):
            depth, i = 1, i + 5
            while i < len(selector) and depth:
                depth += {"(": 1, ")": -1}.get(selector[i], 0)
                i += 1
            continue
        out.append(selector[i])
        i += 1
    return "".join(out)


def _has_class(selector, cls):
    """الصنفُ نفسُه لا بادئتُه: `.modern-ui-frosted-glass-x` ليس `.modern-ui-frosted-glass`."""
    return re.search(r"\." + re.escape(cls) + r"(?![\w-])", selector) is not None


# ‏الخصائصُ الاتّجاهيّة: أسماءٌ بعينها، وكلُّ خاصّيّةٍ ينتهي اسمُها أو مقطعٌ منه بجهةٍ فيزيائيّة أو منطقيّة.
_DIRECTIONAL_PROPS = ("direction", "text-align", "float", "clear", "unicode-bidi", "writing-mode",
                      "text-indent", "flex-direction", "order", "transform", "translate", "left", "right")
_DIRECTIONAL_RE = re.compile(r"-(left|right)(-|$)|-inline(-|$)|(^|-)(start|end)-(start|end)")


def _split_css_values(value):
    """يقسم قيمةَ CSS على المسافات **خارج** الأقواس: ‏`calc(a + b) 0` قيمتان لا أربع."""
    out, depth, cur = [], 0, ""
    for ch in value:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == " " and depth == 0:
            if cur:
                out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


def _css_calls(text, name):
    """متونُ كلِّ استدعاءٍ `name(…)` في النصّ بأقواسٍ متوازنة (‏`radial-gradient(… color-mix(…) …)` كاملًا)."""
    out, i = [], 0
    while True:
        i = text.find(name + "(", i)
        if i < 0:
            return out
        j, depth = i + len(name) + 1, 1
        while j < len(text) and depth:
            depth += {"(": 1, ")": -1}.get(text[j], 0)
            j += 1
        out.append(text[i + len(name) + 1:j - 1])
        i = j


def _horizontally_centred(value):
    """‏`background-position` متماثلٌ حول المحور العموديّ: المحورُ الأفقيُّ ‏center/50% وحده — ‏`0` أو `10%`
    أوّلَ القيمة جهةٌ (يسار)، وكلمةٌ عموديّةٌ أوّلًا (‏`top 10%`) تجعل الثانيةَ هي الأفقيّة (مراجعةُ الاختبارات)."""
    centre = ("center", "50%")
    vals = _split_css_values(value)
    if len(vals) == 1:
        return vals[0] in centre + ("top", "bottom")
    if len(vals) == 2:
        first, second = vals
        if first in ("top", "bottom"):
            return second in centre
        return first in centre
    return False


def _directional_violation(prop, value):
    """سببٌ نصّيٌّ إن كانت الخاصّيّةُ أو قيمتُها تعرف الاتّجاه، وإلّا None."""
    if prop in _DIRECTIONAL_PROPS or _DIRECTIONAL_RE.search(prop):
        return prop
    if prop == "scale":
        # تكبيرٌ متساوٍ موجبٌ متماثلٌ حول المحور؛ قيمةٌ سالبةٌ أو محوران مختلفان يقلبان أو يميلان جهة.
        vals = _split_css_values(value)
        if not (all(re.fullmatch(r"[\d.]+%?", v) for v in vals) and len(set(vals)) == 1):
            return "scale: " + value
    if prop == "background":
        # موضعٌ قبل الصورة أو بعدها (‏`0 0 url(x)` · `url(x) 0 0`) — مراجعةُ الاختبارات S11. ما عدا الصورَ والتكرارَ
        # والألوانَ والدوالَّ من الكلمات قيمةُ موضعٍ (وما بعد `/` حجم).
        for layer in _split_selector_list(value):
            words = [w for w in _split_css_values(layer.strip())
                     if "(" not in w and not w.startswith("#") and w not in (
                         "no-repeat", "repeat", "repeat-x", "repeat-y", "round", "space", "transparent",
                         "fixed", "scroll", "local", "border-box", "padding-box", "content-box", "text")]
            if "/" in words:
                words = words[:words.index("/")]
            pos = [w for w in words if re.match(r"^(-?[\d.]+(%|px|em|rem)?|left|right|center|top|bottom)$", w)]
            if pos and not _horizontally_centred(" ".join(pos[:2])):
                return "background بموضعٍ أفقيّ: " + layer.strip()[:60]
    if prop.startswith("background-position") and not _horizontally_centred(value):
        return prop + ": " + value
    if prop == "box-shadow":
        for layer in _split_selector_list(value):  # الفاصلةُ في المستوى الأعلى وحده
            vals = [v for v in _split_css_values(layer.strip()) if v != "inset"]
            if not vals:
                continue
            x = vals[0]
            num = re.match(r"^-?[\d.]+", x)
            if (num and float(num.group()) != 0) or x.startswith(("var(", "calc(")):
                return "box-shadow بإزاحةٍ أفقيّةٍ أو غيرِ معروفة: " + layer.strip()
    if prop == "inset":
        vals = _split_css_values(value)
        if not (len(vals) in (1, 2, 3) or (len(vals) == 4 and vals[1] == vals[3])):
            return "inset غيرُ متماثل: " + value
    return None


@check("mihrab-glass.css: كلُّ قاعدةٍ خلف بوّابة الزجاج المنبعيّة وسمتَي محراب، وبلا اتّجاه")
def _glass_css_lint():
    """يحرس ما يجعل الزجاجَ آمنًا: أنّه **لا يظهر إلّا حيث قرّر المنبعُ أنّ الزجاجَ ممكن**.

    ‏(١) كلُّ محدّدٍ يحمل صنفَ البوّابة `modern-ui-frosted-glass` **شرطًا** — لا داخل `:not()` ولا بادئةً
        لصنفٍ آخر (مراجعةُ الاختبارات: كانت مطابقةَ سلسلةٍ جزئيّة فمرّ `:not(.modern-ui-frosted-glass)`).
    ‏(٢) وكلُّ محدّدٍ يحمل صنفَ سمةِ زجاجٍ واحدًا على الأقلّ مشتقًّا من package.json (قاعدةٌ تخصّ
        الداكنةَ وحدها مشروعة)، ولا صنفَ سمةٍ غيرُها في الورقة.
    ‏(٣) لا خاصّيّةَ اتّجاهيّة: كلُّ ما يسمّي جهةً فيزيائيّةً أو منطقيّة (‏`-left/-right` و`-inline`
        و`start-start`…)، و`translate`، و`background-position` بجهة، وظلٌّ بإزاحةٍ أفقيّة، و`inset`
        غيرُ متماثل حول المحور العموديّ.
    ‏(٤) القيمُ التي يقرؤها حارسُ التباين معرَّفةٌ **مرّةً واحدة** ومستعملةٌ فعلًا: الأسطحُ الثلاثة من
        `var(--mihrab-glass-tint)` والتوهّجان من لونَي السمة — وإلّا قاس الحارسُ شيئًا لا يُرسَم.
    """
    text = _read(os.path.join(ROOT, M.GLASS_CSS))
    assert text.count("{") == text.count("}"), "أقواس CSS غير متوازنة في ورقة الزجاج"
    body = _strip_css_comments(text)
    rules = _css_rules_any_depth(body)
    assert len(rules) >= 5, f"{len(rules)} قاعدةً فقط حُلِّلت من {M.GLASS_CSS} — المِسطرةُ لا ترى الورقة"
    classes = _glass_theme_classes()
    for sel, _decls in rules:
        for part in _split_selector_list(sel):
            positive = _strip_not(part)
            if _is_shape_rule(part):
                assert any(_has_class(positive, c) for c in classes.values()), part[:70]
                continue
            assert _has_class(positive, M.GLASS_GATE_CLASS), (
                f"محدّدٌ في {M.GLASS_CSS} خارج بوّابة الزجاج: «{part[:70]}» — يرسم زجاجًا مع "
                "التباين العالي أو تقليل الشفافيّة أو بلا معالجٍ رسوميّ")
            assert any(_has_class(positive, c) for c in classes.values()), (
                f"محدّدٌ في {M.GLASS_CSS} لا يحمل صنفَ سمةٍ من سمتَي محراب: «{part[:70]}»")
    found = set(re.findall(r"mihrab-mihrab-themes-[A-Za-z0-9_-]+", body))
    stray = found - set(classes.values())
    assert not stray, (
        f"صنفُ سمةٍ في {M.GLASS_CSS} لا تشتقّه package.json: {sorted(stray)} — "
        "إمّا انجرف عن اسم ملفّ السمة (فلا يطابق شيئًا) وإمّا سمةٌ خارج الزجاج")
    for sel, decls in rules:
        for prop, value in _css_decls(decls):
            if prop.startswith("--"):
                continue
            why = _directional_violation(prop, value)
            assert why is None, (
                f"خاصّيّةٌ اتّجاهيّةٌ «{why}» في {M.GLASS_CSS} («{sel[:50]}») — "
                f"الزجاجُ متماثلٌ حول المحور؛ ما يخصّ الاتّجاه مكانُه {M.CSS_PATCH}")
    # (٤) التعريفُ الواحد والاستعمالُ الفعليّ.
    # التوهّجان يُعرَّفان مرّتين عن قصد: القيمةُ المقيسة، وخفوتُها في النافذة غير النشطة — بشرط أن يكون الخفوتُ
    # أدنى (والحارسُ يقيس الأعلى). وما سواهما مرّةً واحدة.
    for var in ("--mihrab-glow-teal", "--mihrab-glow-bottom"):
        vals = [float(x) for x in re.findall(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", body)]
        assert len(vals) == 2 and vals[1] < vals[0], (
            f"{var}: المتوقَّعُ تعريفٌ مقيسٌ ثمّ خفوتٌ أدنى للنافذة غير النشطة، والموجود {vals}")
        inactive = [d for s_, d in _css_rules_any_depth(body) if ".part.titlebar.inactive" in s_ and var in d]
        assert len(inactive) == 1, f"{var}: خفوتُه ليس في قاعدة النافذة غير النشطة وحدَها"
    # التعريفُ الواحد في النافذة المُصمَتة؛ وكتلةُ النافذة الشفّافة تعيد تعريفَ الكثافة بأرضيّتها ويقيسها حارسُها.
    body = _glass_body()
    defs = re.findall(r"(--mihrab-[\w-]+)\s*:", body)
    for var in ("--mihrab-glass-tint-base", "--mihrab-glass-tint",
                "--mihrab-glass-header-tint", "--mihrab-glass-sidebar", "--mihrab-glass-panel",
                "--mihrab-glass-activitybar", "--mihrab-glass-header"):
        assert defs.count(var) == 1, (
            f"{var} معرَّفٌ {defs.count(var)} مرّة في {M.GLASS_CSS} — حارسُ التباين يقرأ تعريفًا واحدًا")
    for var in ("--mihrab-glass-sidebar", "--mihrab-glass-panel", "--mihrab-glass-activitybar"):
        val = re.search(re.escape(var) + r"\s*:\s*([^;]+);", body).group(1)
        assert "var(--mihrab-glass-tint)" in val, (
            f"{var} لا يستعمل var(--mihrab-glass-tint) — كثافةٌ حرفيّةٌ لا يقيسها حارسُ التباين: {val}")
    assert "var(--mihrab-glass-header-tint)" in re.search(r"--mihrab-glass-header\s*:\s*([^;]+);", body).group(1)
    # ‏(٤ب) التوهّجاتُ متناظرةٌ حول المحور العموديّ (الورقةُ تعلّل ذلك: شريطٌ جانبيٌّ يمينًا في RTL ويسارًا
    #     لمن قلب الاتّجاه): لكلّ توهّجٍ في ‎100%‎ نظيرُه في ‎0%‎ بالحجم واللون نفسَيهما. ورأسُ القسم يُرسَم
    #     من متغيّره المقيس (مراجعةُ الاختبارات، الجولة 3).
    # المتنُ كلُّه يُقارَن (الحجمُ واللونُ ونقاطُ الإيقاف) بعد حذف الموضع — لا ما قبل أوّل قوس (مراجعةُ الاختبارات R5)؛
    # وكلُّ ‏radial-gradient توهّجٌ مقيسٌ من ‏color-mix بمتغيّرَي التوهّج — لا لونٌ حرفيٌّ يفلت من التناظر
    # ومن نموذج التباين معًا (R6).
    by_pos = {}
    for g in _css_calls(body, "radial-gradient"):
        m = re.match(r"\s*([^,]*?)\s+at\s+(\d+%)\s+(\d+%)\s*,(.*)$", g, re.S)
        assert m, f"توهّجٌ بلا موضعٍ صريح في {M.GLASS_CSS}: {g[:60]}"
        size, x, y, rest = m.groups()
        assert re.match(r"\s*color-mix\(in srgb, var\(--mihrab-glow-color\) "
                        r"var\(--mihrab-glow-(teal|bottom)\), transparent\)", rest), (
            f"توهّجٌ ليس من لون التمييز بنسبتَي التوهّج المقيستين: {g[:80]} — يُرسَم ما لا يُقاس")
        by_pos[(x, y)] = " ".join((size + "|" + rest).split())
    assert by_pos, f"لا توهّجاتٍ في {M.GLASS_CSS}"
    for (x, y), val in by_pos.items():
        mirror = ({"0%": "100%", "100%": "0%"}.get(x, x), y)
        assert by_pos.get(mirror) == val, f"التوهّجُ عند {x} {y} بلا نظيرٍ متماثلٍ عند {mirror[0]} {y}: {val} ≠ {by_pos.get(mirror)}"
    # ولا تدرّجٌ مخروطيٌّ أو متكرّر: لا يمرّ بفحص التناظر ولا بنموذج التباين (مراجعةُ الاختبارات S10).
    for kind in ("conic-gradient", "repeating-linear-gradient", "repeating-radial-gradient", "repeating-conic-gradient"):
        assert kind + "(" not in body, f"‏{kind} في {M.GLASS_CSS} — خارجَ فحص التناظر والتباين"
    # والتدرّجاتُ الخطّيّةُ رأسيّةٌ (‏0/180deg أو to top/bottom): ‏160deg كان ضوءًا من اليسار في الاتّجاهين
    # يناقض توهّجَ الجهة الأخرى (مراجعةُ التجربة).
    for g in _css_calls(body, "linear-gradient"):
        first = g.split(",", 1)[0].strip()
        if re.match(r"(-?[\d.]+(deg|turn|rad)|to\s)", first):
            assert re.fullmatch(r"(0|180)deg|0turn|0\.5turn|to (top|bottom)", first), (
                f"تدرّجٌ خطّيٌّ مائل «{first}» في {M.GLASS_CSS} — يعرف جهةً فلا يتماثل حول المحور")
    assert re.search(r"--vscode-sideBarSectionHeader-background\s*:\s*var\(--mihrab-glass-header\)", body), (
        "رأسُ القسم لا يُرسَم من --mihrab-glass-header — الحارسُ يقيس كثافةً غيرَ المرسومة")
    # ‏(٥) والمقيسُ هو المرسوم (مراجعةُ الاختبارات، الجولة الثانية): معادلةُ الكثافة بنصّها (‏`min` أو إشارةٌ مقلوبة
    #     كانا ينزلان بها إلى ‎15%‎ والحارسُ يقرأ الأساسَ وحده)، واللمعةُ من متغيّرَيها لا أبيضَ حرفيًّا، وكلُّ
    #     طبقةٍ زخرفيّةٍ على بطاقةٍ ترسم متغيّرَ سطحها لا كثافةً مكتوبة.
    # [AC-04] الكثافةُ تتبع إعدادَ المنبع نقطةً بنقطة، وتنزل عن الأساس حتّى ‎15%‎ — فيقيسها حارسُ «المظهر» عند كلّ
    # كثافةٍ بتوهّجٍ يخفّفه الامتداد (‏_accent_look)، بهذه المعادلة نفسِها (‏glassFor).
    tint = " ".join(re.search(r"--mihrab-glass-tint\s*:\s*([^;]+);", body).group(1).split())
    assert tint == "calc(var(--mihrab-glass-tint-base) + var(--modern-ui-glass-opacity, 80%) - 80%)", (
        f"معادلةُ --mihrab-glass-tint تغيّرت: «{tint}» — حارسُ المظهر يقيس الكثافةَ بهذه المعادلة وحدَها")
    # ولونُ التوهّج: اللونُ الذي يكتبه الامتداد (شفافيّتُه قوّةُ التوهّج)، وإلّا لونُ التمييز كاملًا — كافتراض
    # المساهَم في ‏package.json، فالامتدادُ الغائبُ والامتدادُ الذي لم يكتب شيئًا يرسمان الشيءَ نفسَه.
    # واحتياطُه لمن عطّل الامتداد: لونُ التمييز يخفّ نقطتين لكلّ نقطةٍ تشفّ تحت الافتراض — يقيسه ‏_accent_look عند كلّ كثافة.
    gc = " ".join(re.search(r"--mihrab-glow-color\s*:\s*([^;]+);", body).group(1).split())
    assert gc == ("var(--vscode-mihrab-glassGlow, color-mix(in srgb, var(--vscode-focusBorder) calc(100% - max(0%, 80% - "
                  "var(--modern-ui-glass-opacity, 80%)) * 2), transparent))"), f"--mihrab-glow-color ليس بالصيغة المقيسة: «{gc}»"
    # ولا تضبط الورقةُ لونَ التوهّج نفسَه: قيمةٌ فيها تغلب ما يكتبه الامتدادُ فيُرسَم ما لم يُقَس (مراجعةُ الاختبارات).
    assert not re.search(r"--vscode-mihrab-glassGlow\s*:", body), "الورقةُ تضبط ‏--vscode-mihrab-glassGlow — تغلب ما يكتبه الامتداد"
    assert defs.count("--mihrab-glow-color") == 1, "--mihrab-glow-color معرَّفٌ أكثرَ من مرّة"
    pkg = json.load(open(os.path.join(ROOT, "extensions", "mihrab-welcome", "package.json"), encoding="utf-8"))
    glow_c = [c for c in pkg.get("contributes", {}).get("colors", []) if c.get("id") == "mihrab.glassGlow"]
    assert len(glow_c) == 1 and set(glow_c[0]["defaults"].values()) == {"focusBorder"} and len(glow_c[0]["defaults"]) == 4, (
        f"‏mihrab.glassGlow غيرُ مساهَمٍ بافتراض ‏focusBorder في الأنواع الأربعة: {glow_c}")
    sheen_val = re.search(r"--mihrab-glass-sheen\s*:\s*([^;]+);", body).group(1)
    assert "var(--mihrab-glass-sheen-top)" in sheen_val and "var(--mihrab-glass-sheen-bottom)" in sheen_val, (
        "اللمعةُ لا تُرسَم من --mihrab-glass-sheen-top/-bottom — الحارسُ يقيس غيرَ ما يُرسَم")
    assert not re.search(r"white\s+\d", sheen_val), f"نسبةُ أبيضَ حرفيّةٌ في اللمعة: {sheen_val}"
    for sel, decls in rules:
        if "::before" not in sel or ".part" not in sel:
            continue
        for prop, value in _css_decls(decls):
            if prop == "background":
                assert re.fullmatch(r"var\(--mihrab-glass-sheen\),\s*var\(--mihrab-glass-(sidebar|panel|activitybar|titlebar)\)", value), (
                    f"طبقةُ بطاقةٍ ترسم غيرَ متغيّرَي اللمعة والسطح: «{sel[-60:]}» ← {value}")
    for var, color in (("--mihrab-glow-teal", "--mihrab-glow-color"), ("--mihrab-glow-bottom", "--mihrab-glow-color")):
        # **كلُّ** استعمالٍ للنسبة من اللون نفسِه — لا أحدُها: توهّجٌ واحدٌ بلونٍ آخر يكفي ليُرسَم ما لا يُقاس.
        uses = re.findall(r"color-mix\(\s*in\s+srgb\s*,\s*([^,]+?)\s+var\(" + re.escape(var) + r"\)", body)
        assert uses and all(u.strip() == f"var({color})" for u in uses), (
            f"التوهّجُ {var} يُمزَج بغير {color}: {uses} — الحارسُ يقيس لونًا لا يُرسَم")


def _glow_inactive(body):
    """توهّجُ النافذة غير النشطة: ما تضبطه قاعدةُ ‏`:has(.part.titlebar.inactive)` (أخفضُ من النشط — يحرسه فحصُ الورقة)."""
    for sel, decls in _css_rules_any_depth(body):
        if ".part.titlebar.inactive" in sel and "--mihrab-glow-teal" in decls:
            pct = lambda var: float(re.search(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", decls).group(1)) / 100
            return {"teal_inactive": pct("--mihrab-glow-teal"), "bottom_inactive": pct("--mihrab-glow-bottom")}
    raise AssertionError("لا قاعدةَ لتوهّج النافذة غير النشطة في الورقة — الحارسُ لا يدري ما يقيس")


def _glass_values():
    """القيمُ التي يقيسها حارسُ التباين، مقروءةً من الورقة: الكثافةُ الدنيا، والتوهّجان، وكثافةُ الرأس،
    واللمعةُ لكلّ سمة (تعريفُها العامّ، وما تتجاوزه قاعدةٌ تخصّ سمةً بعينها)."""
    body = _glass_body()

    def pct(var, text=body):
        return float(re.search(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", text).group(1)) / 100

    classes = _glass_theme_classes()
    sheen = {}
    for fn, cls in classes.items():
        # القواعدُ التي تعرّف اللمعةَ متساويةُ التخصيص (‏`:is()` يأخذ تخصيصَ أخصِّ أعضائه = صنفٌ واحد)،
        # فيغلب **آخرُها في المصدر** كما في المتصفّح — لا «الخاصّةُ بالسمة» أينما كانت (مراجعةُ الاختبارات: نقلُ
        # قاعدة الداكنة قبل العامّة كان يمرّ والمرسومُ ‎16%‎). وتُقاس ذروتا اللمعة معًا: العلويّةُ والسفليّة.
        vals = {}
        for sel, decls in _css_rules_any_depth(body):
            positive = _strip_not(sel)
            if not _has_class(positive, cls):
                continue
            # على القشرة نفسِها وحدَها: هناك يُحسَب المتغيّرُ المرسومُ ويُورَث، وتعريفٌ على عنصرٍ سليلٍ لا
            # يغيّره (مراجعةُ الاختبارات: قاعدةٌ على ‏`.part` كانت تُقرَأ قيمةً للسمة).
            if re.search(r"[\s>+~]", re.sub(r"\([^()]*\)", "", positive).strip()):
                continue
            for edge in ("top", "bottom"):
                var = "--mihrab-glass-sheen-" + edge
                if var in decls:
                    vals[edge] = pct(var, decls)
        assert set(vals) == {"top", "bottom"}, f"لا لمعةَ كاملةً معرَّفةً لـ{fn} في {M.GLASS_CSS}: {vals}"
        sheen[fn] = max(vals.values())
    # التشبيعُ لكلّ سمة (أخفُّ في الفاتحة — مراجعةُ التجربة)، من متغيّره، وكلُّ ‏backdrop-filter يشبّع به وحده.
    sat = {}
    for fn, cls in classes.items():
        for sel, decls in _css_rules_any_depth(body):
            positive = _strip_not(sel)
            if _has_class(positive, cls) and not re.search(r"[\s>+~]", re.sub(r"\([^()]*\)", "", positive).strip()) \
                    and "--mihrab-glass-saturate" in decls:
                sat[fn] = pct("--mihrab-glass-saturate", decls)
        assert fn in sat, f"لا ‏--mihrab-glass-saturate لـ{fn} في {M.GLASS_CSS}"
    # والفاتحةُ لا تتشبّع أكثرَ من الداكنة: التشبيعُ فوق قشرةٍ فاتحةٍ يلوّن البطاقةَ أضعافَ ما يفعل فوق داكنة،
    # فتصير شجرةُ الملفّات لوحةً ملوّنةً بجوار الكود والسمتان لا تبدوان عائلةً واحدة (مراجعةُ التجربة).
    # (التباينُ وحدَه لا يمسك هذا: النصُّ الداكنُ يبقى مقروءًا فوق زجاجٍ أشدَّ لونًا.)
    light = [fn for fn in sat if "light" in fn]
    dark = [fn for fn in sat if "dark" in fn]
    assert all(sat[l] <= min(sat[d] for d in dark) for l in light), (
        f"تشبيعُ الفاتحة أشدُّ من الداكنة في {M.GLASS_CSS}: {sat}")
    for f in re.findall(r"backdrop-filter\s*:([^;]+);", body):
        assert "saturate(" not in f or "saturate(var(--mihrab-glass-saturate))" in f, (
            f"تمويهٌ يشبّع بغير --mihrab-glass-saturate: {f.strip()} — حارسُ التباين يقيس المتغيّرَ وحده")
    # وطبقاتُ البطاقات تموِّه بمتغيّرها وحدَه، وهو ‎≥20px‎: نموذجُ التباين «متشائمٌ» على افتراض أنّ التمويهَ يمحو
    # تفاصيلَ ما خلف البطاقة (حدودَ التوهّج وما يُرسَم خلفها)، وتمويهٌ ضعيفٌ (‏2px) أو صفريٌّ لا يكشفه حارسٌ ولا بكسلُ الفاتحة الخافت
    # (مراجعةُ الاختبارات Lh/Lg).
    blur = re.search(r"--mihrab-glass-blur\s*:\s*(\d+(?:\.\d+)?)px", body)
    assert blur and float(blur.group(1)) >= 20, f"--mihrab-glass-blur دون ‎20px‎ أو غيرُ معرَّف: {blur and blur.group(0)}"
    for sel, decls in _css_rules_any_depth(body):
        if ".part" in sel and "::before" in sel:
            for prop, value in _css_decls(decls):
                if prop == "backdrop-filter":
                    assert value == "blur(var(--mihrab-glass-blur)) saturate(var(--mihrab-glass-saturate))", (
                        f"طبقةُ بطاقةٍ تموِّه بغير متغيّرَي الورقة («{sel[-50:]}»): {value}")
    # وحبّةُ شريط العنوان (القسم ٧) أخفُّ من البطاقات بنسبةٍ مكتوبة: معادلتُها بنصّها، ويُقاس نصُّ الشريط فوقها.
    tb = " ".join(re.search(r"--mihrab-glass-titlebar\s*:\s*([^;]+);", body).group(1).split())
    assert tb == "color-mix(in srgb, var(--vscode-sideBar-background) var(--mihrab-glass-titlebar-tint), transparent)", (
        f"--mihrab-glass-titlebar ليس بالصيغة المقيسة: «{tb}»")
    tb_tint = re.fullmatch(r"calc\(var\(--mihrab-glass-tint\) - (\d+(?:\.\d+)?)%\)",
                           " ".join(re.search(r"--mihrab-glass-titlebar-tint\s*:\s*([^;]+);", body).group(1).split()))
    assert tb_tint, "--mihrab-glass-titlebar-tint ليس «كثافةَ البطاقات ناقصَ نسبة» — الحارسُ لا يدري ما يقيس"
    return {"tint": pct("--mihrab-glass-tint-base"), "teal": pct("--mihrab-glow-teal"),
            "titlebar_off": float(tb_tint.group(1)) / 100, **_glow_inactive(body),
            "bottom": pct("--mihrab-glow-bottom"), "header": pct("--mihrab-glass-header-tint"), "sheen": sheen,
            "saturate": sat}


def _mix_hex(a, b, t):
    """`color-mix(in srgb, a t, b)` على قناة sRGB نفسِها كما يفعل المتصفّح."""
    ca, cb = _parse_hex(a), _parse_hex(b)
    return "#" + "".join(f"{round(x * t + y * (1 - t)):02X}" for x, y in zip(ca, cb))


AA_NON_TEXT = 3.0


def _saturate(hexc, amount, linear):
    """‏`saturate()` بمصفوفة Filter Effects، في sRGB أو في الخطّيّ (‏color-interpolation-filters).
    لا نعرف أيَّ الفضاءين يطبّقه Chromium على ‏backdrop-filter دون قياسٍ حيّ — فيُحسَب الاثنان ويغلب الأسوأ."""
    s = amount
    m = ((0.213 + 0.787 * s, 0.715 - 0.715 * s, 0.072 - 0.072 * s),
         (0.213 - 0.213 * s, 0.715 + 0.285 * s, 0.072 - 0.072 * s),
         (0.213 - 0.213 * s, 0.715 - 0.715 * s, 0.072 + 0.928 * s))
    c = [x / 255 for x in _parse_hex(hexc)]
    if linear:
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    out = [min(1.0, max(0.0, sum(m[i][j] * c[j] for j in range(3)))) for i in range(3)]
    if linear:
        out = [12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055 for x in out]
    return "#" + "".join(f"{round(x * 255):02X}" for x in out)


def _split_top_commas(value):
    """يقسم قائمةَ طبقاتٍ على الفواصل **خارج** الأقواس."""
    out, depth, cur = [], 0, ""
    for ch in value:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    return out + [cur.strip()] if cur.strip() else out


@check("mihrab-glass.css: القشرةُ توهّجاتٌ وحدَها — لا بلاطةَ زخرفةٍ تقطعها الفجواتُ أسهمًا")
def _glass_shell_no_tile():
    """فجوةُ ‎10px‎ (القسم 2) أضيقُ من أيّ بلاطةٍ تُرسَم على القشرة: لا يظهر منها في الفجوة إلّا طرفٌ مقصوص.
    كانت زخرفةٌ نجميّةٌ ‎48px‎ تبدو أسهمًا ومقابضَ سحب، ثمّ حُصرت في إطار النافذة فانتقلت الأسهمُ إلى حافّتَيها
    (مراجعتا التجربة والشيفرة)؛ فحُذفت بقرار المالك. وهذا الحارسُ يمنع عودتَها أو بلاطةً غيرَها إلى القشرة:
    كلُّ طبقاتها تدرّجاتٌ بمقاس النافذة، بلا صورةٍ ولا مقاسِ بلاطة.
    """
    body = _glass_body()
    rules = [d for sel, d in _css_rules_any_depth(body) if sel.rstrip().endswith("> .monaco-grid-view")]
    assert len(rules) == 1, f"قاعدةُ القشرة وُجدت {len(rules)} مرّة"
    decls = dict(_css_decls(rules[0]))
    image = decls.get("background-image")
    assert image, "لا background-image في قاعدة القشرة — أين التوهّجات؟"
    layers = _split_top_commas(image)
    tiles = [x[:60] for x in layers if not x.startswith(("radial-gradient(", "linear-gradient("))]
    assert not tiles, f"طبقةٌ غيرُ تدرّجٍ على القشرة (بلاطة؟): {tiles}"
    # وما يُدخل بلاطةً من بابٍ آخر في الورقة كلِّها: الاختصارُ `background:` على القشرة، ومقاسُ خلفيّةٍ في أيّ قاعدةٍ
    # تستهدف القشرة، وطبقةٌ زائفةٌ عليها (مراجعةُ الشيفرة م-٤).
    for sel, d in _css_rules_any_depth(body):
        if ".monaco-grid-view" not in sel or ".monaco-grid-view " in sel:
            continue
        dd = dict(_css_decls(d))
        assert "background" not in dd, f"الاختصارُ background على القشرة («{sel[:60]}») يتجاوز هذا الحارس"
        # ‏`::before` والصيغةُ القديمةُ `:before`/`:after` سواء (مراجعةُ الاختبارات T7).
        assert not re.search(r"::?(before|after)\b", sel), (
            f"طبقةٌ زائفةٌ على القشرة («{sel[:60]}») — بلاطةٌ لا يراها الحارس")
        # وكلُّ قاعدةٍ على القشرة — لا الرئيسةُ وحدَها — تدرّجاتٌ فقط (نسخةُ حالةٍ كـ`:not(.x)` — T8).
        extra = [x[:60] for x in _split_top_commas(dd.get("background-image", ""))
                 if x and not x.startswith(("radial-gradient(", "linear-gradient("))]
        assert not extra, f"طبقةٌ غيرُ تدرّجٍ على القشرة في «{sel[:60]}» (بلاطة؟): {extra}"
        size = dd.get("background-size")
        assert size is None or all(v == "100% 100%" for v in _split_top_commas(size)), (
            f"background-size = {size} — مقاسُ بلاطةٍ على القشرة تقطعه الفجواتُ")


# ألوانُ القائمة الافتراضيّة في المنبع حين لا تكتبها السمة (‏colors/menuColors.ts ← inputColors.ts):
# ‏menu.background ← dropdown.background، و‏menu.foreground ← dropdown.foreground (‏#F0F0F0 داكنًا، و`foreground` فاتحًا).
_MENU_FG_DEFAULT = {"vs-dark": "#F0F0F0"}


@check("mihrab-glass.css: قاعدةُ القوائم على حاوياتها الأربع، ومضيفُ الظلّ مجرّدًا بلا :has() ولا :host")
def _glass_menu_hosts():
    """متغيّراتُ القوائم تعبر حدَّ الظلّ بالوراثة من المضيف — فالمضيفُ يُطابَق **مجرّدًا**: القائمةُ داخل ظلّه لا في
    ذرّيّته، و`:has(.monaco-menu-container)` لا يرى داخل الظلّ فلا يطابق أبدًا (سقط بها زجاجُ قائمة سياق المحرّر
    كلُّه، ولم يمسكه إلّا L3 — مراجعتا الشيفرة والاختبارات). ويُمسَك هنا ثابتًا بلا بناء."""
    body = _glass_body()
    m = re.search(r"([^{}]+)\{[^{}]*--mihrab-menu-item-height\s*:\s*var\(--mihrab-glass-menu-item-height\)", body)
    assert m, "لا قاعدةَ تضبط --mihrab-menu-item-height من --mihrab-glass-menu-item-height"
    sels = [" ".join(s.split()) for s in _split_top_commas(m.group(1).strip())]
    host = [s for s in sels if ".shadow-root-host" in s]
    assert all(not re.search(r":has\(|:host", s) for s in host), (
        f"مضيفُ الظلّ بشرطٍ لا يرى داخل الظلّ: {host} — ‏:has()/:host لا يبلغان القائمة فيسقط زجاجُ قائمة المحرّر")
    tails = [s.rsplit(") ", 1)[-1] for s in sels]
    want = [".context-view.monaco-menu-container", ".shadow-root-host", ".menubar-menu-items-holder", ".action-widget"]
    assert sorted(tails) == sorted(want), f"حاوياتُ القائمة {tails} لا {want}"
    # بنودُ ‏.action-widget صفوفُ قائمةٍ تأخذ ‏cornerRadius-small من قاعدة ‏.modern-ui في المنبع (‎4px‎) لا ‏medium:
    # فيأخذ الصفُّ نفسُه زاويةَ البند (قِيس على البناء: ‎4px‎ ⇐ ‎8px‎ — مراجعةُ التجربة)، لا ‏small كلُّه في القائمة (مراجعةُ الشيفرة).
    aw = [x for x in re.finditer(r"([^{}]+)\{([^{}]*)\}", body)
          if [" ".join(s.split()).rsplit(") ", 1)[-1] for s in _split_top_commas(x.group(1).strip())]
          == [".action-widget .monaco-list .monaco-list-row:not(.separator)"]
          and re.search(r"(?<![-\w])border-radius\s*:\s*var\(--mihrab-glass-menu-item-radius\)", x.group(2))]
    # ‏cornerRadius-small على أيّ قاعدةٍ في ‏.action-widget لا على ‏`.action-widget {` وحدها (مراجعةُ الاختبارات).
    assert not [x for x in re.finditer(r"([^{}]+)\{([^{}]*)\}", body)
                if ".action-widget" in x.group(1) and re.search(r"--vscode-cornerRadius-small\s*:", x.group(2))], (
        "‏cornerRadius-small مضبوطٌ على ‏.action-widget كلِّها — يبلغ منزلقَ التمرير وحقلَ البحث وأزرارَ الرأس")
    assert aw, "بنودُ القوائم الحديثة (‏.action-widget) بزاوية ‏cornerRadius-small المنبع (‎4px‎) لا زاويةِ بند القائمة"
    # الحافّةُ للوحة المفاتيح لا للفأرة: البندُ المركَّزُ **تحت المؤشّر** وحده بلا حافّة، في القائمتين اللتين في الصفحة
    # (قِيس: ‏:focus-visible يطابق عند المرور فلا تعمل قاعدةُ المنبع — مراجعةُ التجربة). بلا ‏:hover تسقط حافّةُ لوحة المفاتيح كلُّها.
    # درجاتُ النافذة القصيرة (مراجعتا الشيفرة والاختبارات): ‏‎≤848/804/756px‎ ⇐ ‏‎28/26/24px‎ **بهذا الترتيب** في المصدر — الأضيقُ
    # بعد الأوسع فيغلبه لتساوي الخصوصيّة — وكلٌّ خلف بوّابة السمتين. البندُ ‏h يحتاج نافذةً ‏‎≥ 23h + 154‎ (حدُّ القائمة ‏vh − 70
    # مقيسًا، و«ملف» بندًا ‏22 وهامشُ بند): فكلُّ درجةٍ يجب أن تبدأ فوق حدّ ما بعدها **بهامش ‎3px‎ على الأقلّ** — الحدُّ مقيسٌ
    # تقريبًا (‏~70)، وبهامش ‎1px‎ يكفي بكسلٌ ليختفي «خروج» (مراجعتا التجربة والاختبارات).
    tiers = re.findall(r"@media\s*\(max-height:\s*(\d+)px\)\s*\{\s*([^{}]+?)\s*\{\s*--mihrab-glass-menu-item-height\s*:\s*(\d+)px\s*;\s*\}\s*\}", body)
    got = [(int(h), int(v)) for h, _s, v in tiers]
    assert got == [(848, 28), (804, 26), (756, 24)], (
        f"درجاتُ النافذة القصيرة {got} لا [(848, 28), (804, 26), (756, 24)] بهذا الترتيب — الأضيقُ يجب أن يأتي بعد الأوسع")
    for _h, sel, _v in tiers:
        assert re.search(r"floating-panels\.modern-ui-frosted-glass:is\(\.mihrab-[^)]*dark[^)]*,\s*\.mihrab-[^)]*light[^)]*\)\s*$", " ".join(sel.split())), (
            f"درجةُ النافذة القصيرة ليست خلف بوّابة سمتَي محراب: {sel[:90]}")
    base_h = float(re.search(r"--mihrab-glass-menu-item-height\s*:\s*(\d+)px", body).group(1))
    bounds = [(10**9, base_h)] + [(h, v) for h, v in got]
    # الدرجةُ الصغرى تمتدّ إلى ما دون حدّها، فلا شرطَ عليها (‏‎125%‎ على ‎1366×768‎ حدٌّ معروف).
    for (upper, v), (lower, _v2) in zip(bounds, bounds[1:]):
        need = 23 * v + 154
        assert lower + 1 - need >= 3, (
            f"البندُ {v:g}px يبدأ من نافذةٍ {lower + 1}px وهو يحتاج {need}px لتتّسع «ملف» بهامشِ بند — والهامشُ دون ‎3px‎")
    hv = [x for x in re.finditer(r"([^{}]+)\{([^{}]*)\}", body)
          if re.search(r"outline\s*:\s*none\s*!important", x.group(2))
          and ".action-menu-item" in x.group(1)]
    hv_tails = sorted(" ".join(s.split()).rsplit(") ", 1)[-1] for x in hv for s in _split_top_commas(x.group(1).strip()))
    assert hv_tails == sorted([".context-view.monaco-menu-container .monaco-menu .action-item.focused:hover > .action-menu-item",
                               ".menubar-menu-items-holder .monaco-menu .action-item.focused:hover > .action-menu-item"]), (
        f"حافّةُ البند تحت الفأرة: {hv_tails} — يجب أن تُخفى عن البند الذي تحت المؤشّر وحده (‏.focused:hover) في القائمتين")


@check("mihrab-glass.css: نصُّ القوائم الزجاجيّة واختصاراتُها ‎≥4.5:1‎، وحافّةُ التحديد ‎≥3:1‎، فوق المحرّر والقشرة والتوهّج حتّى أدنى شفافيّة")
def _glass_menu_contrast(over=None, floor=None):
    """القائمةُ (القسم ٦) زجاجٌ مصبوغٌ بلون التمييز بكثافة «إعدادِ المستخدم ناقصَ عشر نقاط» — فوق ما يقع خلفها:
    المحرّرُ غالبًا، والقشرةُ وذروةُ توهّجها أحيانًا (قائمةُ شريط القوائم، وقائمةُ السياق قرب الحافّة). والإعدادُ
    ينزل إلى ‎50%‎ (‏ModernUIFrostedGlassOpacity.Minimum)، فالقائمةُ إلى ‎40%‎: يُقاس النصُّ عند الافتراضيّ وعند الأدنى،
    على خلفيّة القائمة وعلى البند المحدَّد (‏list.hoverBackground بلون التمييز). والتمويهُ لا يُحسَب (متشائم).
    """
    body = _glass_body()
    num = lambda var: float(re.search(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", body).group(1)) / 100
    tint, selection = num("--mihrab-glass-menu-tint"), num("--mihrab-glass-menu-selection")
    m = re.search(r"--modern-ui-glass-menu-background:\s*color-mix\(in srgb,\s*color-mix\(in srgb,\s*var\(--vscode-focusBorder\)\s*"
                  r"var\(--mihrab-glass-menu-tint\),\s*var\(--modern-ui-solid-menu-background\)\)\s*"
                  r"calc\(var\(--modern-ui-glass-opacity, 80%\) - (\d+)%\),\s*transparent\)", body)
    assert m, "صيغةُ خلفيّة القائمة ليست المقيسة: مزجُ لون التمييز بلون القائمة، بكثافة الإعداد ناقصَ نسبة"
    off = float(m.group(1)) / 100
    v = _glass_values()
    theme_cls = _glass_theme_classes()

    # افتراضُ شفافيّة الاختصار من المُرقِّع نفسِه (قيمةُ المنبع) لا منسوخًا (مراجعةُ الشيفرة).
    kb_default = re.search(r'KB_OPACITY = "var\(--mihrab-menu-keybinding-opacity, ([\d.]+)\)"',
                           _read(os.path.join(ROOT, "build", "patch_menu_tokens.py")))
    assert kb_default, "KB_OPACITY في patch_menu_tokens.py ليس بالصيغة المقيسة"
    kb_default = float(kb_default.group(1))
    kb_rules = {fn: re.search(r"\." + re.escape(theme_cls[fn]) + r"\s*\{[^}]*--mihrab-menu-keybinding-opacity\s*:\s*([\d.]+)\s*;", body)
                for fn in M.GLASS_THEME_FILES}
    # كلُّ ضبطٍ للمتغيّر في الورقة يجب أن يُنسَب إلى قاعدة سمةٍ بعينها هنا — وإلّا قِيس الافتراضُ وهو غيرُ ما يُرسَم
    # (قاعدةٌ عامّةٌ للسمتين، أو ‏:is()، أو قيمةُ ‏var()) — فيفشل الحارسُ لا يتفاءل (مراجعةُ الشيفرة).
    seen = len(re.findall(r"--mihrab-menu-keybinding-opacity\s*:", body))
    assert seen == sum(1 for x in kb_rules.values() if x), (
        f"--mihrab-menu-keybinding-opacity يُضبط {seen} مرّةً ولا يُنسب منها إلى قاعدة سمةٍ إلّا "
        f"{sum(1 for x in kb_rules.values() if x)} — لا يدري الحارسُ أيَّ شفافيّةٍ يقيس")

    def kb_opacity(fn):
        """شفافيّةُ الاختصار: افتراضُ المُرقِّع، أو ما تضبطه الورقةُ في قاعدةٍ تخصّ هذه السمةَ وحدها."""
        return float(kb_rules[fn].group(1)) if kb_rules[fn] else kb_default
    edges = []
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    worst = []
    for fn in M.GLASS_THEME_FILES:
        # [AC-04] قيمُ السمة: لكلّ سمةٍ توهّجُها حين يقيس حارسُ المظهر (‏_accent_look)، وإلّا قيمُ الورقة.
        vf = {**v, **(v.get("per") or {}).get(fn, {})}
        td = json.load(open(os.path.join(ext, fn), encoding="utf-8"))
        c = colors_of(td)
        if over:
            c = {**c, **over[fn]}
        kind = td.get("type", "dark")
        menu_bg = c.get("menu.background") or c.get("dropdown.background")
        assert menu_bg, f"[{fn}] لا menu.background ولا dropdown.background"
        fg = c.get("menu.foreground") or c.get("dropdown.foreground") or _MENU_FG_DEFAULT.get(
            "vs-dark" if kind == "dark" else "vs", None) or c.get("foreground")
        inner = _mix_hex(c["focusBorder"], menu_bg, tint)
        grounds = [("المحرّر", c["editor.background"])]
        for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground"):
            if k in c:
                grounds.append((k, c[k]))
                grounds += [(f"توهّج {name}/{k}", _mix_hex(c[key], c[k], a))
                            for name, key, a in (("الفيروزيّ", "focusBorder", vf["teal"]), ("السفليّ", "focusBorder", vf["bottom"]))]
        for opacity in (0.80, 0.50):
            alpha = max(floor, opacity - off) if floor is not None else opacity - off
            for where, back in grounds:
                bg = _mix_hex(inner, back, alpha)
                sel = _mix_hex(c["focusBorder"], bg, selection)
                # والاختصارُ (‏.keybinding) بلون النصّ نفسِه وشفافيّة ‏--mihrab-menu-keybinding-opacity (‏0.7 افتراضًا، ‏0.85 في الفاتحة)، تُرفَع على
                # البند المحدَّد (‏opacity: unset) — نصٌّ يُقرأ ليُتعلَّم (مراجعةُ التجربة: ‎4.3:1‎ في الفاتحة).
                for state, ground, text in (("القائمة", bg, fg), ("البند المحدَّد", sel, fg), ("الاختصار", bg, _mix_hex(fg, bg, kb_opacity(fn)))):
                    r = _contrast(text, ground)
                    worst.append((r, f"[{td.get('name', fn)}] {state} فوق {where} بشفافيّة {round(opacity * 100)}%: {text} على {ground} = {r:.2f}"))
                # حافّةُ البند المحدَّد لِتنقُّل لوحة المفاتيح (‏menu.selectionBorder): مؤشّرُ حالةٍ غيرُ نصّيّ ‎≥3:1‎ مع خلفيّة القائمة
                # ومع صبغة التحديد معًا (مراجعةُ التجربة: الصبغةُ وحدها ‎1.6:1‎) — بحدّها هي، ‎3‎ (‏WCAG 1.4.11).
                edge = c.get("menu.selectionBorder")
                assert edge, f"[{fn}] لا menu.selectionBorder — التنقّلُ بلوحة المفاتيح بلا مؤشّرٍ ‎≥3:1‎"
                for ground in (bg, sel):
                    r = _contrast(edge, ground)
                    edges.append((r, f"[{td.get('name', fn)}] حافّةُ التحديد فوق {where} بشفافيّة {round(opacity * 100)}%: {edge} على {ground} = {r:.2f}"))
    worst.sort()
    bad = [w for r, w in worst if r < AA_MIN]
    assert not bad, f"{len(bad)} حالة دون ‎4.5:1‎ — أدناها: " + " · ".join(bad[:3])
    edges.sort()
    bad = [w for r, w in edges if r < AA_NON_TEXT]
    assert not bad, f"{len(bad)} حالة لحافّة التحديد دون ‎3:1‎ — أدناها: " + " · ".join(bad[:3])


@check("mihrab-glass.css: نصُّ لوحة الأوامر والإشعارات ‎≥4.5:1‎ فوق المحرّر والقشرة والتوهّج حتّى أدنى شفافيّة")
def _glass_popup_contrast(over=None, floor=None):
    """لوحةُ الأوامر والإشعاراتُ (القسم ١٠) بكثافة «إعدادِ المستخدم ناقصَ عشر نقاط»: الإعدادُ ينزل إلى ‎50%‎ فهي إلى ‎40%‎
    (مراجعةُ الاختبارات: لم يكن يقيسها حارس). ألوانُها كما يشتقّها المنبع: ‏quickInput.*/notifications.* ← ‏editorWidget.* ← ‏foreground."""
    body = _glass_body()
    offs = [float(x) / 100 for x in re.findall(r"--modern-ui-glass-(?:quick-input|notifications)-background\s*:\s*color-mix\([^;]*?"
                                               r"calc\(var\(--modern-ui-glass-opacity, 80%\) - (\d+)%\)", body)]
    assert len(offs) == 2, f"صيغتا زجاج لوحة الأوامر والإشعارات: وُجد {len(offs)}"
    v = _glass_values()
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    worst = []
    for fn in M.GLASS_THEME_FILES:
        # [AC-04] قيمُ السمة: لكلّ سمةٍ توهّجُها حين يقيس حارسُ المظهر (‏_accent_look)، وإلّا قيمُ الورقة.
        vf = {**v, **(v.get("per") or {}).get(fn, {})}
        td = json.load(open(os.path.join(ext, fn), encoding="utf-8"))
        c = colors_of(td)
        if over:
            c = {**c, **over[fn]}
        widget_bg = c.get("editorWidget.background")
        widget_fg = c.get("editorWidget.foreground") or c["foreground"]
        surfaces = [("لوحة الأوامر", c.get("quickInput.background") or widget_bg, c.get("quickInput.foreground") or widget_fg),
                    ("الإشعار", c.get("notifications.background") or widget_bg, c.get("notifications.foreground") or widget_fg)]
        grounds = [("المحرّر", c["editor.background"])]
        for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground"):
            if k in c:
                grounds.append((k, c[k]))
                grounds += [(f"توهّج {name}/{k}", _mix_hex(c[key], c[k], a))
                            for name, key, a in (("الفيروزيّ", "focusBorder", vf["teal"]), ("السفليّ", "focusBorder", vf["bottom"]))]
        for (name, bg, fg), off in zip(surfaces, offs):
            assert bg, f"[{fn}] لا لونَ لخلفيّة {name}"
            for opacity in (0.80, 0.50):
                for where, back in grounds:
                    ground = _mix_hex(bg, back, max(floor, opacity - off) if floor is not None else opacity - off)
                    r = _contrast(fg, ground)
                    worst.append((r, f"[{td.get('name', fn)}] {name} فوق {where} بشفافيّة {round(opacity * 100)}%: {fg} على {ground} = {r:.2f}"))
    worst.sort()
    bad = [w for r, w in worst if r < AA_MIN]
    assert not bad, f"{len(bad)} حالة دون ‎4.5:1‎ — أدناها: " + " · ".join(bad[:3])


@check("mihrab-glass.css: تباين AA للنصّ فوق الزجاج عند ذروة التوهّج — لا فوق القشرة الهادئة")
def _glass_contrast(over=None):
    """يحسب ما يراه القارئ فعلًا، طبقةً فوق طبقة كما يرسمها المتصفّح:

      القشرةُ (النشطةُ وغيرُ النشطة) ← التوهّجُ بكامل شدّته عند ذروته ← تعبئةُ البطاقة بكثافتها
      الدنيا ← **اللمعةُ البيضاءُ** بنسبة سمتها ← (رأسُ القسم بكثافته فوق ذلك كلِّه) ← النصّ.

    والنموذجُ متشائمٌ: لا تمويهَ يخفّف التوهّج، واللمعةُ بذروتها (أعلى البطاقة، حيث العنوانُ وذروةُ
    التوهّج معًا) **وبلا لمعةٍ** معًا (فهي في الفاتحة ترفع التباين). وكان يغفل اللمعةَ فأخضرَّ وعنوانُ
    الشريط في الداكنة ‎3.5:1‎ (مراجعتا الشيفرة والاختبارات)، ويغفل سطحَ شريط الأنشطة وأيقوناتِه غيرَ النشطة
    (‎2.2:1‎؛ وحدُّها ‎3:1‎ لأنّها عناصرُ غيرُ نصّيّة — WCAG 1.4.11).
    """
    v = _glass_values()
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    TEXT = ("foreground", "sideBar.foreground", "sideBarTitle.foreground",
            "panelTitle.activeForeground", "activityBar.foreground", "sideBarSectionHeader.foreground")
    for fn in M.GLASS_THEME_FILES:
        # [AC-04] قيمُ السمة: لكلّ سمةٍ توهّجُها حين يقيس حارسُ المظهر (‏_accent_look)، وإلّا قيمُ الورقة.
        vf = {**v, **(v.get("per") or {}).get(fn, {})}
        td = json.load(open(os.path.join(ext, fn), encoding="utf-8"))
        c = colors_of(td)
        if over:
            c = {**c, **over[fn]}
        label = td.get("name", fn)
        shells = [c[k] for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground") if k in c]
        assert shells, f"[{label}] لا لونَ قشرة"
        # ما خلف البطاقة يُشبَّع قبل أن تُركَّب عليه التعبئة (‏backdrop-filter): ‏saturate يزيد التوهّجَ حدّةً.
        peaks = [(f"{name}/{shell}/{space}", _saturate(_mix_hex(c[key], shell, a), vf["saturate"][fn], space == "خطّيّ"))
                 for shell in shells
                 for name, key, a in (("الفيروزيّ", "focusBorder", vf["teal"]),
                                      ("السفليّ", "focusBorder", vf["bottom"]))
                 for space in ("sRGB", "خطّيّ")]
        surfaces = ("sideBar.background", "panel.background",
                    "modernActivityBar.background" if "modernActivityBar.background" in c else "activityBar.background")
        # حبّةُ شريط العنوان (القسم ٧): لونُ الشريط الجانبيّ بكثافة البطاقات ناقصَ نسبتها، ونصُّ الشريط فوقها نشطًا وغيرَ
        # نشط — فوق ذروة التوهّج أعلى النافذة حيث هي.
        # والنافذةُ غيرُ النشطة بقشرتها وتوهّجها الخافت (‏`:has(.part.titlebar.inactive)`)، لا بذروة النشطة.
        states = [("titleBar.activeForeground", "modernUI.shellBackground", vf["teal"], vf["bottom"]),
                  ("titleBar.inactiveForeground", "modernUI.inactiveShellBackground", vf["teal_inactive"], vf["bottom_inactive"])]
        for k, shell_key, teal, bottom in states:
            shell = c.get(shell_key) or c["modernUI.shellBackground"]
            for glow, backdrop in [(f"{name}/{shell}/{space}", _saturate(_mix_hex(c[key], shell, a), vf["saturate"][fn], space == "خطّيّ"))
                                   for name, key, a in (("الفيروزيّ", "focusBorder", teal), ("السفليّ", "focusBorder", bottom))
                                   for space in ("sRGB", "خطّيّ")]:
                for sheen in (0.0, vf["sheen"][fn]):
                    glass = _mix_hex("#FFFFFF", _mix_hex(c["sideBar.background"], backdrop, vf["tint"] - vf["titlebar_off"]), sheen)
                    r = _contrast(c[k], glass)
                    assert r >= AA_MIN, (
                        f"[{label}] {k} = {c[k]} فوق حبّة شريط العنوان عند ذروة التوهّج {glow} ولمعةٍ {sheen:.0%} "
                        f"({glass}) تباينه {r:.2f}:1 < {AA_MIN}:1 — خفّف نقصانَ --mihrab-glass-titlebar-tint في {M.GLASS_CSS}")
        for surface_key in surfaces:
            for glow, backdrop in peaks:
                for sheen in (0.0, vf["sheen"][fn]):
                    glass = _mix_hex("#FFFFFF", _mix_hex(c[surface_key], backdrop, vf["tint"]), sheen)
                    grounds = [("البطاقة", glass)]
                    if surface_key == "sideBar.background" and "sideBarSectionHeader.background" in c:
                        grounds.append(("رأس القسم", _mix_hex(c["sideBarSectionHeader.background"], glass, vf["header"])))
                    for where, ground in grounds:
                        checks = [(k, AA_MIN) for k in TEXT if k in c]
                        if "activityBar" in surface_key:
                            checks.append(("activityBar.inactiveForeground", AA_NON_TEXT))
                        for k, need in checks:
                            if k not in c:
                                continue
                            r = _contrast(c[k], ground)
                            assert r >= need, (
                                f"[{label}] {k} = {c[k]} فوق {where} ({surface_key}) عند ذروة التوهّج {glow} "
                                f"ولمعةٍ {sheen:.0%} ({ground}) تباينه {r:.2f}:1 < {need}:1 — أغمِق/فتِّح اللون في "
                                f"gen_themes.py أو خفّف اللمعةَ أو ارفع --mihrab-glass-tint-base في {M.GLASS_CSS}")


@check("[AC-05] نافذةٌ يُرى ما خلفها: القشرةُ وحدها تشفّ، والبطاقاتُ والقوائمُ ولوحةُ الأوامر تُقرأ ‎≥4.5:1‎ فوق الأسود والأبيض")
def _glass_window_backdrop():
    """على ويندوز تُنشأ النافذةُ شفّافة (‏build/patch_window_backdrop.py) فيقع خلف القشرة ما لا نعرفه: صورةٌ، أو مستندٌ أبيض،
    أو نافذةٌ أخرى. فتشفّ القشرةُ وحدها بقدر ‏--mihrab-window-shell، وتُحمى الأسطحُ بكثافةٍ دنيا. وهنا: ‏(١) الرقعةُ تُعلِم
    الصفحةَ بالنوعين اللذين تسألهما الورقةُ بأعيانهما، ‏(٢) الكتلةُ بصيغها المقيسة — أرضيّاتٌ فوق صيغ النافذة المُصمَتة نفسِها
    لا مكانَها، والقشرةُ على العنصر والشبكةُ شفّافة، ‏(٣) **حرّاسُ التباين الأربعة أنفسُهم** بالقشرة كما تصير فوق الأسود وفوق
    الأبيض (وكلُّ ما خلفها بينهما)، وبكثافة البطاقات الدنيا، وبأرضيّتَي القوائم ولوحة الأوامر — عند كلّ قوّة توهّجٍ من ‏0
    إلى الكاملة (التباينُ ليس رتيبًا فيها). والتمويهُ لا يبلغ ما خلف النافذة فلا يُحسَب."""
    solid, block = _glass_backdrop_split()
    assert block, f"لا كتلةَ نافذةٍ شفّافة في {M.GLASS_CSS} («{BACKDROP_QUERY}»)"
    patcher = _read(os.path.join(ROOT, "build", "patch_window_backdrop.py"))
    assert "--mihrab-window-backdrop: ${mode};" in patcher, "الرقعةُ لا تُعلِم الصفحةَ بـ--mihrab-window-backdrop"
    wrong = {k: v for k, v in _backdrop_table().items() if v != _backdrop_expected(*json.loads(k))}
    assert not wrong, ("‏mihrabWindowBackdrop: خارج ويندوز وبشريط العنوان الأصليّ لا شيء؛ و‏none مُصمَتة، و‏clear بطلبه، وما سواهما "
                       "(والغيابُ) زجاجُ النظام بشرط ويندوز ١١ ‏22H2 — خالف الجدولَ في (ويندوز، أصليّ، القيمة، الإصدار): "
                       + "؛ ".join(f"{k} ⇐ {v}" for k, v in list(wrong.items())[:4]))
    # ما تُعلِم به الرقعةُ يُستنتج من سلوك ‏mihrabWindowBackdrop نفسِها (جدولٌ يُشغَّل بـnode) لا من تعليق النوع.
    sent = {r for r in _backdrop_table().values() if r is not None}
    asked = set(re.findall(r"style\(--mihrab-window-backdrop: (\w+)\)", BACKDROP_QUERY))
    assert sent == asked, f"الرقعةُ تُعلِم بـ{sorted(sent)} والورقةُ تسأل {sorted(asked)} — نوعٌ لا تشفّ معه القشرة أو لا يُحمى"
    # الإعدادُ: قيمُه ما تفهمه الرقعة، وافتراضُه ما تفعله حين يغيب المفتاح — والعمليّةُ الرئيسةُ لا تعرف افتراضاتِ الامتداد،
    # فالغيابُ عندها هو الافتراض (قرارُ المستخدم: ‏blur، و‏clear اختيار).
    pkg = json.load(open(os.path.join(ROOT, "extensions", "mihrab-welcome", "package.json"), encoding="utf-8"))
    setting = pkg["contributes"]["configuration"]["properties"]["mihrab.appearance.windowBackdrop"]
    assert set(setting["enum"]) == sent | {"none"} and setting["default"] == "blur", (
        f"الإعداد: القيم {setting['enum']} والافتراض {setting['default']} — والرقعةُ تفهم {sorted(sent | {'none'})} وافتراضُها blur")
    # والنافذةُ تُنشأ بما يقوله النوعُ، وتُسجَّل فيتخطّاها حفظُ الألوان، وتُعلَم صفحتُها بعد كلّ تحميل — والصفحةُ شفّافةُ الخلفيّة.
    texts = _backdrop_patch_texts()
    wi, wt = texts["windowImpl.ts"], texts["windows.ts"]
    shape = {
        "تُسأل للنافذة الرئيسة بشريطٍ مخصَّص وحدها": r"const mihrabBackdrop = !config\.isSessionsWindow && options\.frame === false \? "
                                                      r"mihrabWindowBackdrop\(configurationService\) : undefined;",
        "‏acrylic لـblur وtransparent لـclear": r"if \(mihrabBackdrop === 'blur'\) \{\s*options\.backgroundMaterial = 'acrylic';\s*"
                                               r"options\.backgroundColor = '#00000000';\s*\} else if \(mihrabBackdrop === 'clear'\) \{\s*"
                                               r"options\.transparent = true;\s*options\.backgroundColor = '#00000000';\s*\}",
        "تُضاف النافذةُ إلى mihrabBackdropWindows": r"new electron\.BrowserWindow\(options\);[^}]*?if \(mihrabBackdrop\) \{\s*"
                                                     r"const win = this\._win;\s*mihrabBackdropWindows\.add\(win\);",
        "تُعلَم الصفحةُ بعد كلّ تحميل": r"win\.webContents\.on\('dom-ready', \(\) => \{ void win\.webContents\.insertCSS\("
                                        r"mihrabBackdropCss\(mihrabBackdrop\)\); \}\);",
    }
    missing = [k for k, pat in shape.items() if not re.search(pat, wi)]
    assert not missing, f"إنشاءُ النافذة: ليس {'، ولا '.join(missing)}"
    assert ("return `:root { --mihrab-window-backdrop: ${mode}; } html, body { background: transparent !important; }`;" in wt), (
        "‏mihrabBackdropCss: الصفحةُ تبقى مُصمَتةً (بلا html, body شفّافين) أو لا تُعلَم بالنوع")
    # ما قيس على البناء ويُصلَح في الرقعة نفسِها: (أ) حفظُ الألوان لا يعيد النافذةَ مُصمَتة، (ب) الشاشةُ الكاملةُ في ‏clear —
    # Electron يحاكيها فيقول ‏isFullScreen() ‏false فكان F11 يدخل ولا يخرج: الحالُ تُبدَأ عند الإنشاء، وتُحفَظ عند طلبها، وتُقرأ منها.
    assert "if (!mihrabBackdropWindows.has(window)) {" in patcher, "حفظُ الألوان (updateBackgroundColor) يعيد النافذةَ الشفّافةَ مُصمَتة"
    fs_parts = {"تُبدَأ عند إنشاء نافذة clear": r"if \(mihrabBackdrop === 'clear'\) \{\\n\"\s*\"\t+this\.mihrabEmulatedFullScreen = false;",
                "تُحفَظ عند طلبها": r"if \(typeof this\.mihrabEmulatedFullScreen === 'boolean'\) \{\\n\"\s*\"\t+this\.mihrabEmulatedFullScreen = fullscreen;",
                "تُقرأ منها": r"if \(typeof this\.mihrabEmulatedFullScreen === 'boolean'\) \{\\n\"\s*\"\t+return this\.mihrabEmulatedFullScreen;"}
    missing = [k for k, pat in fs_parts.items() if not re.search(pat, patcher)]
    assert not missing, f"حالُ الشاشة الكاملة لنافذة clear لا {'، ولا '.join(missing)} — F11 يدخل ولا يخرج"
    # وما يدخلها أو يخرجها من غير ‏setFullScreen (فيديو في صفحة، أو النظام) يُحفَظ من حدثَي Electron — وإلّا كذبت الحالُ عكسًا.
    for ev, val in (("enter-full-screen", "true"), ("leave-full-screen", "false")):
        assert re.search(r"win\.on\('" + ev + r"', \(\) => \{ this\.mihrabEmulatedFullScreen = " + val + r"; \}\);", patcher), (
            f"حالُ الشاشة الكاملة لنافذة clear لا تُحفَظ من «{ev}» — شاشةٌ كاملةٌ من غير F11 تُبقيها قديمةً فيحتاج F11 ضغطتين")
    # (ج) مراجعةُ الشيفرة: افتراضُ ‏window.systemColorTheme يتغيّر على ويندوز وحده (ماك ولينكس كالمنبع)، وفي الموضعين معًا.
    assert patcher.count("isWindows ? 'auto' : 'default'") == 2 and "'auto'); //" not in patcher and "default: 'auto'," not in patcher, (
        "افتراضُ window.systemColorTheme ‏auto خارج ويندوز أيضًا، أو في موضعٍ دون الآخر — حواراتُ ماك تتبع السمةَ لا النظام")
    # (د) مراجعةُ التجربة: تغييرُ النوع يسأل أن يُعاد التشغيل (relauncher)، وغيابُه افتراضُه — وإلّا غيّره المستخدمُ فلم يرَ شيئًا.
    rl = {"في قائمة المراقَبة": "'mihrab.appearance.windowBackdrop', // ",
          "بمراقِبٍ نصّيّ": "private readonly mihrabWindowBackdrop = new ChangeObserver('string');",
          "يُسأل عند تغيّره بافتراضه": "this.mihrabWindowBackdrop.handleChange(this.configurationService.getValue<string>('mihrab.appearance.windowBackdrop') ?? '"
                                     + setting["default"] + "')"}
    missing = [k for k, s in rl.items() if s not in patcher]
    assert not missing, f"تغييرُ نوع النافذة لا يسأل إعادةَ التشغيل: ليس {'، ولا '.join(missing)}"
    # والإعدادُ يُوجَد بالبحث بلا تشكيل — هو طريقُ العودة من «صافية».
    kws = setting.get("keywords", [])
    assert {"شفافية", "transparent"} <= set(kws), f"الإعدادُ بلا كلماتٍ يُبحَث بها عنه (شفافية، transparent): {kws}"

    G = r"\.monaco-workbench\.floating-panels\.modern-ui-frosted-glass:is\([^)]*\)"
    rules = _css_rules_any_depth(block)
    # الكتلةُ محصورةٌ في قواعدها الأربع وخواصّها بأعيانها: حرّاسُ البنية (سياقُ التكديس، ترتيبُ الطبقات، البلاط) تقرأ الورقةَ بلا
    # الكتلة (‏_glass_body)، فما يُزاد فيها لا يراه غيرُ هذا الحارس (مراجعةُ الاختبارات: ‏z-index وصورةُ خلفيّةٍ نجتا).
    allowed = {"": {"--mihrab-window-shell", "--mihrab-glass-tint", "--modern-ui-glass-notifications-background", "background-color"},
               " > .monaco-grid-view": {"background-color"},
               " .context-view.monaco-menu-container": {"--modern-ui-glass-menu-background"},
               " .shadow-root-host": {"--modern-ui-glass-menu-background"},
               " .menubar-menu-items-holder": {"--modern-ui-glass-menu-background"},
               " .action-widget": {"--modern-ui-glass-menu-background"},
               " .quick-input-widget:not(.quick-input-widget-overlay)": {"--modern-ui-glass-quick-input-background"}}
    seen_tails = []
    for sel, decls in rules:
        props = {k for k, _ in _css_decls(decls)}
        for part in _split_selector_list(sel):
            part = " ".join(part.split())
            m = re.match(G, part)
            tail = part[m.end():] if m else None
            assert tail in allowed, f"قاعدةٌ في كتلة النافذة الشفّافة خارج ما يُقاس: «{part[-80:]}»"
            assert props <= allowed[tail], (
                f"خاصّيّةٌ في كتلة النافذة الشفّافة لا يراها حارسٌ غيرُ هذا: {sorted(props - allowed[tail])} على «{tail or 'القشرة'}»")
            seen_tails.append(tail)
    assert sorted(seen_tails) == sorted(allowed), f"قواعدُ كتلة النافذة الشفّافة: {seen_tails}"
    shell_rule = [d for sel, d in rules if re.fullmatch(G, sel.strip())]
    assert len(shell_rule) == 1, f"قاعدةُ القشرة في كتلة النافذة الشفّافة: {len(shell_rule)}"
    d = shell_rule[0]
    shell = re.search(r"--mihrab-window-shell\s*:\s*(\d+(?:\.\d+)?)%", d)
    assert shell, "لا --mihrab-window-shell بنسبةٍ حرفيّة"
    shell = float(shell.group(1)) / 100
    assert 0 < shell < 1, f"كثافةُ القشرة {shell:.0%} — لا تشفّ أو لا تُرى"
    assert re.search(r"background-color\s*:\s*color-mix\(in srgb, var\(--modern-ui-shell-background\) var\(--mihrab-window-shell\), transparent\)", d), (
        "القشرةُ لا تُرسَم بكثافة --mihrab-window-shell من لونها")
    assert any(re.fullmatch(G + r"\s*>\s*\.monaco-grid-view", sel.strip()) and re.search(r"background-color\s*:\s*transparent", dd)
               for sel, dd in rules), "الشبكةُ ترسم القشرةَ ثانيةً — طبقتان شفّافتان تكثفان"
    OP = r"calc\(var\(--modern-ui-glass-opacity, 80%\) - (\d+)%\)"
    tint = re.search(r"--mihrab-glass-tint\s*:\s*max\((\d+)%, calc\(var\(--mihrab-glass-tint-base\) \+ var\(--modern-ui-glass-opacity, 80%\) - 80%\)\)", d)
    assert tint, "كثافةُ البطاقات في النافذة الشفّافة ليست أرضيّةً فوق صيغة المُصمَتة"
    tint = float(tint.group(1)) / 100
    floors = {}
    for name, pat in (("القوائم", r"--modern-ui-glass-menu-background\s*:\s*color-mix\(in srgb, color-mix\(in srgb, var\(--vscode-focusBorder\) "
                                    r"var\(--mihrab-glass-menu-tint\), var\(--modern-ui-solid-menu-background\)\) max\((\d+)%, " + OP + r"\), transparent\)"),
                      ("لوحة الأوامر", r"--modern-ui-glass-quick-input-background\s*:\s*color-mix\(in srgb, var\(--modern-ui-solid-quick-input-background\) "
                                         r"max\((\d+)%, " + OP + r"\), transparent\)"),
                      ("الإشعارات", r"--modern-ui-glass-notifications-background\s*:\s*color-mix\(in srgb, var\(--vscode-notifications-background\) "
                                      r"max\((\d+)%, " + OP + r"\), transparent\)")):
        m = re.search(pat, block)
        assert m, f"كثافةُ {name} في النافذة الشفّافة ليست أرضيّةً فوق صيغة المُصمَتة"
        floors[name] = (float(m.group(1)) / 100, m.group(2))
    # الأرضيّةُ فوق الصيغة **نفسِها**: نقصانُ الإعداد كما في المُصمَتة، وإلّا تباعدتا.
    for name, var in (("القوائم", "--modern-ui-glass-menu-background"), ("لوحة الأوامر", "--modern-ui-glass-quick-input-background"),
                      ("الإشعارات", "--modern-ui-glass-notifications-background")):
        off = re.search(re.escape(var) + r"\s*:\s*color-mix\([^;]*?" + OP, solid)
        assert off and off.group(1) == floors[name][1], f"نقصانُ {name} في النافذة الشفّافة غيرُ نقصانها في المُصمَتة"
    assert floors["لوحة الأوامر"][0] == floors["الإشعارات"][0], "لوحةُ الأوامر والإشعاراتُ بأرضيّتين — حارسُهما يقيس واحدة"

    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    cols = {fn: colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8"))) for fn in M.GLASS_THEME_FILES}
    g = globals()
    base_values = g["_glass_values"]
    base = base_values()
    for desk, desk_name in (("#000000", "الأسود"), ("#FFFFFF", "الأبيض")):
        over = {fn: {k: _mix_hex(c[k], desk, shell) for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground") if k in c}
                for fn, c in cols.items()}
        for k10 in range(0, 11):
            k = k10 / 10
            v = {**base, "tint": tint, "teal": base["teal"] * k, "bottom": base["bottom"] * k,
                 "teal_inactive": base["teal_inactive"] * k, "bottom_inactive": base["bottom_inactive"] * k}
            g["_glass_values"] = lambda: v
            try:
                for fn_, kw in ((_glass_contrast, {}), (_glass_tabs_readable, {}),
                                (_glass_menu_contrast, {"floor": floors["القوائم"][0]}),
                                (_glass_popup_contrast, {"floor": floors["لوحة الأوامر"][0]})):
                    try:
                        fn_(over=over, **kw)
                    except AssertionError as e:
                        raise AssertionError(f"نافذةٌ شفّافةٌ ‎{1 - shell:.0%}‎ فوق {desk_name}، توهّجٌ ‎{k:.0%}‎، بطاقاتٌ ‎{tint:.0%}‎، "
                                             f"قوائمُ ‎{floors['القوائم'][0]:.0%}‎، لوحةُ الأوامر ‎{floors['لوحة الأوامر'][0]:.0%}‎: {e}") from None
            finally:
                g["_glass_values"] = base_values


@check("[AC-01] لونُ التطبيق: نموذجُ الامتداد نموذجُ حرّاس الزجاج بقيمه، وألوانُه السبعة تجتازها بالنموذجين معًا")
def _accent_model():
    """لونُ التطبيق يكتب ‏focusBorder، ومنه يُشتقّ التوهّجُ وصبغةُ القوائم وحبّةُ التبويب — فكلُّ لونٍ يعرضه يجب أن يجتاز
    حرّاسَ الزجاج الثلاثة كما يجتازها الفيروزيّ. والامتدادُ يقرّب اللونَ المخصَّص بنموذجٍ منقولٍ عنها (‏MODEL في
    accent-color.js)؛ فهنا: ‏(١) قيمُ النموذج هي ما تقرؤه الحرّاسُ من السمتين والورقة، ‏(٢) الألوانُ السبعةُ تجتاز
    الحرّاسَ أنفسَهم (والتبويبات) بالسمة وفوقها ما يكتبه الامتدادُ فعلًا (‏customizationsFor) — ومعها عيّناتُ اللون المخصَّص
    بعد تقريبها، ‏(٣) أدنى تباينٍ في نموذج الامتداد (يُشغَّل بـnode) هو أدناه هنا بعينه
    — وإلّا قرّب الامتدادُ لونًا مخصَّصًا بنموذجٍ غيرِ ما يُرسَم. (كان النموذجُ قد بقي على صيغة القسم 1 فرسبت ستّةٌ
    من السبعة لمّا اتّسعت الحرّاسُ.)"""
    rel = os.path.join("extensions", "mihrab-welcome", "accent-color.js")
    src = _read(os.path.join(ROOT, rel))
    m = re.search(r"// MODEL-BEGIN\nconst MODEL = (\{.*?\});\n// MODEL-END", src, re.S)
    assert m, f"لا كتلةَ MODEL بين علامتيها في {rel}"
    model = json.loads(m.group(1))
    body = _glass_body()
    v = _glass_values()
    num = lambda var: float(re.search(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", body).group(1)) / 100
    off = lambda var: float(re.search(re.escape(var) + r"\s*:\s*color-mix\([^;]*?calc\(var\(--modern-ui-glass-opacity, 80%\) - (\d+)%\)",
                                      body).group(1)) / 100
    want = {"tint": v["tint"], "teal": v["teal"], "bottom": v["bottom"], "tealInactive": v["teal_inactive"],
            "bottomInactive": v["bottom_inactive"], "titlebarOff": v["titlebar_off"], "header": v["header"],
            "menuTint": num("--mihrab-glass-menu-tint"), "menuSelection": num("--mihrab-glass-menu-selection"),
            "menuOff": off("--modern-ui-glass-menu-background"), "quickInputOff": off("--modern-ui-glass-quick-input-background"),
            "notificationsOff": off("--modern-ui-glass-notifications-background")}
    got = model["glass"]
    assert set(got) == set(want) and all(abs(got[k] - want[k]) < 1e-9 for k in want), (
        f"نسبُ الزجاج في {rel} غيرُ نسب الورقة: " + str({k: (got.get(k), want[k]) for k in want if got.get(k) != want[k]}))
    kb_default = float(re.search(r'KB_OPACITY = "var\(--mihrab-menu-keybinding-opacity, ([\d.]+)\)"',
                                 _read(os.path.join(ROOT, "build", "patch_menu_tokens.py"))).group(1))
    theme_cls = _glass_theme_classes()
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    TEXT = ("foreground", "sideBar.foreground", "sideBarTitle.foreground", "panelTitle.activeForeground",
            "activityBar.foreground", "sideBarSectionHeader.foreground")
    files = {"dark": "mihrab-dark-color-theme.json", "light": "mihrab-light-color-theme.json"}
    assert set(files.values()) == set(M.GLASS_THEME_FILES), f"سمتا الزجاج تغيّرتا: {M.GLASS_THEME_FILES}"
    for name, fn in files.items():
        td = json.load(open(os.path.join(ext, fn), encoding="utf-8"))
        c = colors_of(td)
        kind = td.get("type", "dark")
        kb = re.search(r"\." + re.escape(theme_cls[fn]) + r"\s*\{[^}]*--mihrab-menu-keybinding-opacity\s*:\s*([\d.]+)\s*;", body)
        widget_bg, widget_fg = c.get("editorWidget.background"), c.get("editorWidget.foreground") or c["foreground"]
        want_t = {"sheen": v["sheen"][fn], "saturate": v["saturate"][fn], "keybindingOpacity": float(kb.group(1)) if kb else kb_default,
                  "colors": {
                      "editor": c["editor.background"], "sideBar": c["sideBar.background"], "panel": c["panel.background"],
                      "activityBar": c.get("modernActivityBar.background") or c["activityBar.background"],
                      "shell": c["modernUI.shellBackground"],
                      "inactiveShell": c.get("modernUI.inactiveShellBackground") or c["modernUI.shellBackground"],
                      "sectionHeader": c.get("sideBarSectionHeader.background"),
                      "text": [c[k] for k in TEXT if k in c], "activityInactive": c["activityBar.inactiveForeground"],
                      "titleActive": c["titleBar.activeForeground"], "titleInactive": c["titleBar.inactiveForeground"],
                      "menuBackground": c.get("menu.background") or c.get("dropdown.background"),
                      "menuForeground": c.get("menu.foreground") or c.get("dropdown.foreground") or _MENU_FG_DEFAULT.get(
                          "vs-dark" if kind == "dark" else "vs", None) or c.get("foreground"),
                      "menuEdge": c["menu.selectionBorder"],
                      "quickInputBackground": c.get("quickInput.background") or widget_bg,
                      "quickInputForeground": c.get("quickInput.foreground") or widget_fg,
                      "notificationsBackground": c.get("notifications.background") or widget_bg,
                      "notificationsForeground": c.get("notifications.foreground") or widget_fg}}
        assert model.get(name) == want_t, (
            f"نموذجُ «{name}» في {rel} غيرُ ما تقرؤه الحرّاسُ: " +
            str({k: (model.get(name, {}).get("colors", {}).get(k), x) for k, x in want_t["colors"].items()
                 if model.get(name, {}).get("colors", {}).get(k) != x} or
                {k: (model.get(name, {}).get(k), want_t[k]) for k in ("sheen", "saturate", "keybindingOpacity")}))
    # ما يكتبه الامتدادُ لكلّ لونٍ في كلّ سمة، وكلُّ تباينٍ يقيسه نموذجُه — من node: الألوانُ السبعةُ كما في ACCENTS،
    # و**عيّناتٌ من اللون المخصَّص بعد تقريبها** (‏resolveAccent): ‏violations حَكَمٌ على ‏fitAccent في الامتداد، فهنا
    # حَكَمٌ مستقلٌّ عنه — حرّاسُ Python — يقيس ما يُطبَّق لمن كتب لونًا فاقعًا (مراجعةُ الاختبارات).
    # و‏node شرطٌ لا يُتخطّى: البناءُ نفسُه يحتاجه، ووظيفتا CI اللتان تشغّلان L0 تشغّلان ‏node --test في الخطوة نفسِها
    # — فغيابُه عطبٌ في البيئة لا نسخةُ عملٍ نظيفة (خلافًا لـ‏.upstream الذي يُتخطّى بإعلان).
    samples = ["#FF0000", "#FFFF00", "#00FF00", "#0000FF", "#FFFFFF", "#000000", "#808080", "#CC1122"]
    script = ("const A=require(process.argv[1]);const S=JSON.parse(process.argv[2]);"
              "const items=A.ACCENTS.map(a=>({id:a.id,dark:a.dark,light:a.light}));"
              "for(const h of S){const r=A.resolveAccent(A.CUSTOM_ID,h);if(!r)throw new Error('لا يُقرَّب '+h);"
              "items.push({id:'custom'+h,dark:r.dark,light:r.light});}"
              "for(const it of items){const r={},w={},v={};for(const t of ['dark','light']){w[t]=A.customizationsFor(it[t],A.THEMES[t]);"
              "const c=A.glassChecks(it[t],A.THEMES[t]);for(const k in c.raw){r[k]=Math.min(r[k]??Infinity,c.raw[k]);"
              "(v[k]??=[]).push(...c.seen[k].map(x=>x.toFixed(9)));}}Object.assign(it,{raw:r,seen:v,write:w});}"
              "console.log(JSON.stringify(items));")
    try:
        out = subprocess.run(["node", "-e", script, os.path.join(ROOT, rel), json.dumps(samples)], capture_output=True, text=True,
                             encoding="utf-8", timeout=300)
    except FileNotFoundError:
        raise AssertionError("لا node — نموذجُ لون التطبيق في الامتداد لا يُطابَق بحرّاس الزجاج")
    assert out.returncode == 0, f"تعذّر تشغيلُ نموذج الامتداد: {out.stderr[-300:]}"
    js = {it["id"]: it for it in json.loads(out.stdout)}
    presets = [(i, it["dark"], it["light"]) for i, it in js.items()]
    assert presets[0][0] == "teal" and len(presets) == 7 + len(samples), (
        f"ألوانُ التطبيق في {rel}: {[p[0] for p in presets]}")
    # (٢) كلُّ لونٍ يجتاز الحرّاسَ بما يكتبه الامتدادُ فوق السمة — ويُسجَّل أدنى تباينٍ في كلٍّ من الثلاثة.
    g = globals()
    orig = g["_contrast"]
    py = {}
    for pid, dark, light in presets:
        over = {files[t]: js[pid]["write"][t] for t in files}
        assert over[files["dark"]]["focusBorder"] == dark and over[files["light"]]["focusBorder"] == light, (
            f"«{pid}»: الامتدادُ لا يكتب لونَه نفسَه في ‏focusBorder")
        for group, fn_ in (("glass", _glass_contrast), ("menu", _glass_menu_contrast), ("popup", _glass_popup_contrast),
                           ("tabs", _glass_tabs_readable)):
            seen = []
            g["_contrast"] = lambda a, b: seen.append(orig(a, b)) or seen[-1]
            try:
                fn_(over=over)
            except AssertionError as e:
                raise AssertionError(f"لونُ التطبيق «{pid}» ({dark} · {light}) يرسب في حارس {group}: {str(e)[:300]}")
            finally:
                g["_contrast"] = orig
            py[(pid, group)] = (min(seen), {f"{x:.9f}" for x in seen})
    # (٣) نموذجُ الامتداد يقيس الحالاتِ نفسَها ويحسب الأدنى نفسَه — مجموعةُ التباينات كلُّها لا الأدنى وحدَه: نموذجٌ
    # أسقط التوهّجَ السفليَّ من القوائم بقي أدناه أدنى L0 في الألوان السبعة (مُصابٌ نجا) وهو يقبل لونًا مخصَّصًا يرسب.
    # (والتبويباتُ يقيسها ‏violations() في الامتداد بقيودها، لا هنا.)
    bad = []
    for (pid, group), (low, cases) in py.items():
        if group == "tabs":
            continue
        theirs = set(js[pid]["seen"][group])
        if abs(js[pid]["raw"][group] - low) > 1e-9 or theirs != cases:
            bad.append((pid, group, round(js[pid]["raw"][group], 3), round(low, 3),
                        f"في L0 وحده: {sorted(cases - theirs)[:2]}", f"في الامتداد وحده: {sorted(theirs - cases)[:2]}"))
    assert not bad, f"نموذجُ الامتداد يقيس غيرَ ما تقيسه الحرّاس (لون، حارس، أدنى الامتداد، أدنى L0، …): {bad[:3]}"


@check("[AC-03] إطارُ البطاقة يُميّزها ‎≥1.3:1‎ عن القشرة وعن نفسِها في السمتين عند كلّ كثافة — لا تذوب بلا توهّج")
def _glass_card_ring():
    """بلا توهّجٍ (‏glowStrength ‏0) أو بزجاجٍ أشفّ لا يُميّز البطاقةَ عن القشرة إلّا إطارُها: البطاقةُ عن قشرتها ‎1.02–1.07:1‎.
    يُقرأ الإطارُ من الورقة لكلّ سمة (لونُ سمةٍ بنسبة: التعريفُ العامّ، وما تتجاوزه قاعدةُ السمة — آخرُها يغلب كما في
    المتصفّح)، ويُركَّب فوق البطاقة بكثافتها الدنيا والافتراضيّة والعليا (‎15/45/65%‎) فوق القشرتين، ويُقاس ‎≥1.3:1‎ مع
    القشرة خارجه ومع البطاقة داخله."""
    body = _glass_body()
    cls = _glass_theme_classes()
    pat = r"--mihrab-glass-ring\s*:\s*color-mix\(in srgb, var\(--vscode-([\w-]+)\) (\d+(?:\.\d+)?)%, transparent\)"
    assert re.search(r"inset 0 0 0 1px var\(--mihrab-glass-ring\)", body), "الإطارُ معرَّفٌ ولا يُرسَم على طبقة البطاقة"
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    v = _glass_values()
    for fn in M.GLASS_THEME_FILES:
        m = None
        for sel, decls in _css_rules_any_depth(body):
            positive = _strip_not(sel)
            if _has_class(positive, cls[fn]) and not re.search(r"[\s>+~]", re.sub(r"\([^()]*\)", "", positive).strip()):
                m = re.search(pat, decls) or m
        assert m, f"لا إطارَ للبطاقة في {fn} ({M.GLASS_CSS}): ‏--mihrab-glass-ring بلون سمةٍ بنسبة"
        c = colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8")))
        key = m.group(1).replace("-", ".", 1)
        shells = [c[k] for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground") if k in c]
        for shell in shells:
            for tint in (v["tint"] - 0.30, v["tint"], v["tint"] + 0.20):
                card = _mix_hex(c["sideBar.background"], shell, tint)
                ring = _mix_hex(c[key], card, float(m.group(2)) / 100)
                for other, where in ((shell, "القشرة"), (card, "البطاقة")):
                    r = _contrast(ring, other)
                    assert r >= 1.3, (f"[{fn}] إطارُ البطاقة ({c[key]} بـ{m.group(2)}%) عن {where} {other} بكثافة {tint:.2f}: "
                                      f"{r:.2f}:1 < 1.3 — تذوب البطاقةُ بلا توهّج")


@check("[AC-03/04] مظهرُ الزجاج: عند كلّ كثافةٍ وقوّة توهّج، التوهّجُ الذي يكتبه الامتدادُ يجتاز الحرّاسَ وأقوى منه يرسب")
def _accent_look():
    """كثافةُ الزجاج تنزل حتّى ‎15%‎ (‏modernUIFrostedGlassOpacity ‏50)، فيظهر التوهّجُ من خلف البطاقات. الامتدادُ يكتب لكلّ
    لونٍ وسمةٍ أقوى توهّجٍ لا يرسب ما دونه (نسبةٌ ‏‎0–100‎ — المنبعُ يرسم الشفافيّةَ بمنزلتين، فهي المستوياتُ المرسومة) في
    ‏mihrab.glassGlow (‏glowFor). هنا حَكَمٌ مستقلّ — حرّاسُ Python بقيم الورقة وقد طُبِّقت عليها الكثافةُ والتوهّجُ **بالشفافيّة
    المرسومة** — يقيس: ‏(١) ما يكتبه الامتدادُ يجتاز الحرّاسَ الثلاثة، وما دونه (الصفرُ ونصفُه)، ‏(٢) ونسبةٌ أقوى ترسب إن
    خُفِّف — أوّلُ رسوبٍ بالتعريف، فلا يُخفَّف بلا داع، ‏(٣) والبايتُ المكتوبُ يُرسَم بالنسبة نفسِها، ‏(٤) والفيروزيُّ
    بالمظهر الافتراضيّ لا يكتب شيئًا، ‏(٥) **واحتياطُ الورقة** لمن عطّل الامتداد يجتاز بالألوان السبعة عند كلّ كثافة."""
    rel = os.path.join("extensions", "mihrab-welcome", "accent-color.js")
    samples = ["#FF0000", "#FFFF00", "#FFFFFF", "#000000"]
    looks = [(50, 100), (65, 100), (64.6, 100), (100, 100), (50, 40), (80, 60)]
    script = ("const A=require(process.argv[1]);const S=JSON.parse(process.argv[2]),L=JSON.parse(process.argv[3]);"
              "const items=A.ACCENTS.map(a=>({id:a.id,dark:a.dark,light:a.light}));"
              "for(const h of S){const r=A.resolveAccent(A.CUSTOM_ID,h);items.push({id:'custom'+h,dark:r.dark,light:r.light});}"
              "const out=[];for(const it of items)for(const [op,g] of L){const look=A.lookOf(true,op,g);"
              "const w={};for(const t of ['dark','light'])w[t]={a:A.glowFor(it[t],A.THEMES[t],look),"
              "write:A.customizationsFor(it[t],A.THEMES[t])};"
              "out.push({id:it.id,dark:it.dark,light:it.light,op,g,w,blocks:A.desiredBlocks(it.id==='teal'?'teal':(A.ACCENTS.some(a=>a.id===it.id)?it.id:'custom'),"
              "it.id.startsWith('custom')?it.id.slice(6):'',look)});}"
              "console.log(JSON.stringify({out,teal:A.desiredBlocks('teal','',A.DEFAULT_LOOK),labels:{dark:A.THEMES.dark.label,light:A.THEMES.light.label}}));")
    try:
        res = subprocess.run(["node", "-e", script, os.path.join(ROOT, rel), json.dumps(samples), json.dumps(looks)],
                             capture_output=True, text=True, encoding="utf-8", timeout=300)
    except FileNotFoundError:
        raise AssertionError("لا node — مظهرُ الزجاج في الامتداد لا يُطابَق بحرّاس الزجاج")
    assert res.returncode == 0, f"تعذّر تشغيلُ نموذج الامتداد: {res.stderr[-300:]}"
    js = json.loads(res.stdout)
    assert js["teal"] == {}, f"الفيروزيُّ بالمظهر الافتراضيّ يكتب: {js['teal']}"
    files = {"dark": "mihrab-dark-color-theme.json", "light": "mihrab-light-color-theme.json"}
    g = globals()
    base_values = g["_glass_values"]
    base = base_values()

    def scaled(op, pct):
        k = pct / 100
        return {"tint": base["tint"] + (op - 80) / 100, "teal": base["teal"] * k, "bottom": base["bottom"] * k,
                "teal_inactive": base["teal_inactive"] * k, "bottom_inactive": base["bottom_inactive"] * k}

    def passes(over, op, alphas):
        v = {**base, "per": {files[t]: scaled(op, a) for t, a in alphas.items()}}
        g["_glass_values"] = lambda: v
        try:
            for fn_ in (_glass_contrast, _glass_menu_contrast, _glass_popup_contrast):
                fn_(over=over)
            return True
        except AssertionError:
            return False
        finally:
            g["_glass_values"] = base_values

    for it in js["out"]:
        want = it["g"]
        over = {fn: it["w"][t]["write"] for t, fn in files.items()}
        alphas = {t: it["w"][t]["a"] for t in files}
        tag0 = f"«{it['id']}» كثافة {it['op']} توهّج {it['g']}%"
        assert passes(over, it["op"], alphas), f"{tag0}: التوهّجُ الذي يكتبه الامتداد {alphas}% يرسب في حرّاس الزجاج"
        for lower in (0, 0.5):
            low = {t: int(a * lower) for t, a in alphas.items()}
            assert passes(over, it["op"], low), f"{tag0}: ما دون ما يكتبه الامتداد ({low}%) يرسب — ليس أوّلَ رسوب"
        for t, fn in files.items():
            a = alphas[t]
            tag = f"«{it['id']}» {t} كثافة {it['op']} توهّج {it['g']}%"
            assert isinstance(a, int) and 0 <= a <= want, f"{tag}: توهّجٌ {a} ليس نسبةً صحيحةً في ‎0–{want}‎"
            if a < want:
                assert not passes(over, it["op"], {**alphas, t: a + 1}), (
                    f"{tag}: خُفِّف التوهّجُ إلى {a}% و{a + 1}% يجتاز — تخفيفٌ بلا داع")
            byte = int(a * 2.55 + 0.5)
            assert round(byte / 255, 2) == a / 100, f"{tag}: البايتُ {byte} يُرسَم {byte / 255:.2f} لا {a / 100}"
            block = it["blocks"].get(f"[{js['labels'][t]}]", {})
            got = block.get("mihrab.glassGlow")
            exp = None if (a == 100 and it["op"] >= 80) else (it[t] + f"{byte:02X}")
            assert got == exp, f"{tag}: يكتب ‏mihrab.glassGlow = {got}، والمنتظَر {exp}"
    # (٥) احتياطُ الورقة (لا امتداد: لا لونَ مساهَم، والتوهّجُ ‏focusBorder مخفَّفًا بالكثافة) — للألوان السبعة، عند كلّ كثافةٍ
    # صحيحةٍ تحت الافتراض وكسريّة. معادلتُه بنصّها يحرسها فحصُ الورقة؛ وهنا أنّها تحت ما يُقرأ.
    presets = [it for it in js["out"] if not it["id"].startswith("custom") and it["op"] == 50 and it["g"] == 100]
    assert len(presets) == 7, [it["id"] for it in presets]
    for op in [x for x in range(50, 80)] + [64.6]:
        k = 100 - max(0, 80 - op) * 2
        for it in presets:
            over = {fn: it["w"][t]["write"] for t, fn in files.items()}
            assert passes(over, op, {t: k for t in files}), (
                f"احتياطُ الورقة بلا امتداد: «{it['id']}» عند كثافة {op} وتوهّجٍ {k}% يرسب — اخفض معامل --mihrab-glow-color")


@check("mihrab-glass.css: لا سياقَ تكديسٍ على اللوحات ولا فيها — ما يطفو منها لا يُحبَس خلف المحرّر")
def _glass_no_stacking_context():
    """سياقُ تكديسٍ على اللوحة **أو على أيّ سليلٍ لها** يحبس ما يطفو منه (قائمةُ الإكمال في صندوق الالتزام،
    والقوائمُ المنسدلة) فيظهر **خلف** المحرّر — حدث فعلًا مع `isolation: isolate`. فلا خاصّيّةَ تُنشئ سياقًا
    في أيّ قاعدةٍ تمسّ لوحةً أو ما فيها (مراجعةُ الاختبارات: كان يفحص ذيلَ `.part` وحده فمرّ `z-index` على الأبناء
    و`isolation` على المحتوى و`scale` على اللوحة). المستثنى: الطبقاتُ الزخرفيّة (‏`::before` بلا أبناء)،
    والرأسُ اللاصق (‏`.monaco-tree-sticky-container`: يموّه ما يمرّ تحته، ولا يطفو منه شيء)."""
    body = _glass_body()
    STACKING = {"isolation", "z-index", "transform", "translate", "rotate", "scale", "filter", "backdrop-filter",
                "opacity", "will-change", "contain", "mix-blend-mode", "perspective", "clip-path", "mask",
                "mask-image", "container-type", "content-visibility"}
    for sel, decls in _css_rules_any_depth(body):
        for part in _split_selector_list(sel):
            if ".part" not in part or "::" in part:
                continue
            for prop, value in _css_decls(decls):
                if prop == "backdrop-filter" and part.rstrip().endswith(".monaco-tree-sticky-container"):
                    continue
                stacking = prop in STACKING or (prop == "position" and value in ("fixed", "sticky"))
                assert not stacking, (
                    f"«{prop}: {value}» في {M.GLASS_CSS} على لوحةٍ أو سليلٍ لها («{part[-60:]}») — "
                    "يُنشئ سياقَ تكديسٍ يحبس ما يطفو منه خلف المحرّر")


@check("mihrab-glass.css: طبقةُ الزجاج تحت المحتوى بترتيب الرسم — تموِّه بلا سياق تكديس")
def _glass_layer_paint_order():
    """بلا سياق تكديسٍ على اللوحة، طبقةٌ بـ`z-index` سالبٍ تسقط إلى سياق الشبكة فلا يموّه Chromium ما خلفها
    (قِيس: الزخرفةُ حادّةٌ خلف اللوحة). فالطبقةُ ‏`z-index: auto` وأبناءُ اللوحة المباشرون مموضَعون نسبيًّا."""
    body = _glass_body()
    for sel, decls in _css_rules_any_depth(body):
        if ".part" in sel and "::before" in sel:
            for prop, value in _css_decls(decls):
                # سالبٌ لا يموِّه بلا سياق تكديس، وموجبٌ يرسم الزجاجَ **فوق** النصّ (مراجعةُ الاختبارات S3).
                assert not (prop == "z-index" and value.strip() != "auto"), (
                    f"طبقةُ زجاجٍ بـz-index {value} («{sel[-50:]}») — تُرسَم تحت المحتوى بترتيب الرسم وحدَه")
    # المُموضَعون: عنوانُ البطاقة وأبناءُ المحتوى — **لا المحتوى نفسُه**: شريطُ التقدّم ابنُه المطلق وكتلةُ
    # احتوائه البطاقةُ في المنبع (‏part.css)، وتموضعُ المحتوى كان ينزل به داخل القائمة (مراجعةُ الشيفرة).
    parts = r"\.part:is\(\.sidebar, \.auxiliarybar, \.panel, \.activitybar\)"
    positioned = [sel for sel, decls in _css_rules_any_depth(body)
                  if ("position", "relative") in _css_decls(decls)]
    flat = " | ".join(" ".join(p.split()) for sel in positioned for p in _split_selector_list(sel))
    assert re.search(parts + r" > :not\(\.content\)", flat) and re.search(
        parts + r" > \.content > :not\(\.monaco-progress-container\)", flat), (
        "عنوانُ البطاقة وأبناءُ المحتوى غيرُ مموضَعين — تُرسَم طبقةُ الزجاج فوق المحتوى")
    for sel in positioned:
        for p in _split_selector_list(sel):
            assert not re.search(parts + r" > (\*|\.content)\s*$", " ".join(p.split())), (
                f"المحتوى نفسُه مموضَعٌ («{p[-60:]}») — ينزل شريطُ التقدّم داخل القائمة")


@check("سمتا الزجاج: التبويبُ النشطُ حبّةٌ تُرى ونصُّ التبويبات مقروء")
def _glass_tabs_readable(over=None):
    """الحبّةُ النشطةُ بلون المحرّر حرفًا كانت نصًّا عائمًا لا زرًّا في الداكنة (مراجعةُ التجربة): تتميّز عن شريط
    التبويبات ‎≥1.3:1‎ ولها حافّةٌ بلون التمييز في الورقة، ونصُّها ونصُّ غيرِ النشطة ‎≥4.5:1‎."""
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    for fn in M.GLASS_THEME_FILES:
        c = colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8")))
        if over:
            c = {**c, **over[fn]}
        strip = c["editor.background"]
        active = c["modernEditorTab.activeBackground"]
        assert _contrast(active, strip) >= 1.3, f"{fn}: الحبّةُ النشطة {active} لا تتميّز عن {strip}"
        for fg, bg in (("modernEditorTab.activeForeground", active), ("tab.inactiveForeground", strip)):
            r = _contrast(c[fg], bg)
            assert r >= AA_MIN, f"{fn}: {fg} = {c[fg]} فوق {bg} تباينه {r:.2f}:1 < {AA_MIN}:1"
    body = _glass_body()
    assert re.search(r"\.tab\.active\s*\{[^}]*box-shadow\s*:\s*inset 0 0 0 1px var\(--mihrab-glass-accent-edge\)", body), (
        "الحبّةُ النشطةُ بلا حافّةٍ بلون التمييز في الورقة")
    # والحافّةُ مؤشّرُ حالةٍ غيرُ نصّيّ: ‎≥3:1‎ مع الحبّة ومع الصفّ المحدَّد (WCAG 1.4.11 — مراجعةُ الاختبارات).
    edge = re.search(r"--mihrab-glass-accent-edge\s*:\s*([^;]+);", body).group(1).strip()
    m = re.fullmatch(r"color-mix\(in srgb, var\(--vscode-focusBorder\) (\d+)%, transparent\)", edge)
    assert edge == "var(--vscode-focusBorder)" or m, f"حافّةُ الحالة ليست من لون التمييز: {edge}"
    alpha = 1.0 if not m else int(m.group(1)) / 100
    for fn in M.GLASS_THEME_FILES:
        c = colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8")))
        if over:
            c = {**c, **over[fn]}
        for under in ("modernEditorTab.activeBackground", "list.inactiveSelectionBackground"):
            r = _contrast(_mix_hex(c["focusBorder"], c[under], alpha), c[under])
            assert r >= AA_NON_TEXT, f"{fn}: حافّةُ الحالة فوق {under} تباينها {r:.2f}:1 < {AA_NON_TEXT}:1"


@check("سمتا الزجاج: شريطُ العنوان بلون القشرة نفسِه ونصُّه مقروء — لا شريطٌ بلونين حين يغيب الزجاج")
def _titlebar_matches_shell():
    """المنبعُ يلوّن عنصرَ الشريط بـ`titleBar.*Background` والقشرةَ بلونٍ منفصل (‏titlebarPart.ts)، وأزرارُ
    النافذة الأصليّة تأخذ لونَ الشريط. فإن اختلفا رأى من أطفأ الزجاجَ شريطًا بلونين وكتلةً تحت الأزرار
    (مراجعةُ الشيفرة)."""
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    for fn in M.GLASS_THEME_FILES:
        c = colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8")))
        for bar, shell in (("titleBar.activeBackground", "modernUI.shellBackground"),
                           ("titleBar.inactiveBackground", "modernUI.inactiveShellBackground")):
            assert c.get(bar, "").upper() == c.get(shell, "").upper(), (
                f"{fn}: {bar} = {c.get(bar)} ≠ {shell} = {c.get(shell)} — عدِّلهما معًا في gen_themes.py")
        # ونصُّ الشريط ‎≥4.5:1‎ فوقه نشطًا وغيرَ نشط: تعميقُ الشريط إلى لون القشرة أنزل نصَّ النافذة غيرِ النشطة
        # في الفاتحة إلى ‎3.05:1‎ (مراجعةُ الشيفرة) — والقرارُ ألّا يُستثنى غيرُ النشط.
        for fg, bg in (("titleBar.activeForeground", "titleBar.activeBackground"),
                       ("titleBar.inactiveForeground", "titleBar.inactiveBackground")):
            r = _contrast(c[fg], c[bg])
            assert r >= AA_MIN, f"{fn}: {fg} = {c[fg]} فوق {c[bg]} تباينه {r:.2f}:1 < {AA_MIN}:1"


def _patch_workbench_tree(tmp, text):
    """يشغّل مرقِّعَ الاتّجاه (كودَ الإنتاج) على نسخةٍ من workbench.ts ويُرجع (رمز الخروج، النصّ)."""
    path = os.path.join(tmp, "workbench.ts")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_workbench_rtl.py"), path],
                       capture_output=True)
    return r.returncode, _read(path)


@check("ورقة الزجاج: محقونةٌ في مسار البناء كلِّه وبعد ورقة الهويّة — لا ملفًّا يتيمًا")
def _glass_css_wired():
    """الترتيبُ جزءٌ من العقد: الزجاجُ **أخيرًا** لأنّه يُصفِّر متغيّراتِ ألوان اللوحات، فقاعدةٌ بعده قد
    تعيد اللونَ المُصمَت. ويُقاس **سلوكًا** لا بحثًا عن اسم (مراجعةُ الاختبارات: حذفُ الورقة من الحقن، وقلبُ
    الترتيب، وتعطيلُ إكمالِ شجرةٍ قديمة — كلُّها كانت تمرّ لأنّ الاسمَ باقٍ في تعريف الثابت):
    يُشغَّل المرقِّعُ على workbench.ts نظيفةً، ومرقَّعةً قبل ورقة الهويّة، وقبل الزجاج، ثمّ مرّةً ثانية.
    """
    import tempfile
    base = os.path.basename(M.GLASS_CSS)
    order = ["media/" + os.path.basename(x) for x in (M.CSS_PATCH, M.IDENTITY_CSS, M.GLASS_CSS)]
    snap = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "workbench", "browser", "workbench.ts")
    pristine = _read(snap)

    def assert_order(text, label):
        pos = [text.find(n) for n in order]
        assert all(p >= 0 for p in pos) and pos == sorted(pos), (
            f"{label}: الأوراقُ الثلاث ليست مستوردةً كلُّها بترتيب rtl ← identity ← glass: {dict(zip(order, pos))}")
        assert all(text.count(n) == 1 for n in order), f"{label}: ورقةٌ مستوردةٌ أكثرَ من مرّة"

    with tempfile.TemporaryDirectory() as tmp:
        rc, fresh = _patch_workbench_tree(tmp, pristine)
        assert rc == 0, "مرقِّعُ الاتّجاه فشل على workbench.ts نظيفة"
        assert_order(fresh, "شجرةٌ نظيفة")
        rc, again = _patch_workbench_tree(tmp, fresh)
        assert rc == 0 and again == fresh, "مرقِّعُ الاتّجاه ليس idempotent"
        glass_line = next(l for l in fresh.splitlines() if order[2] in l)
        ident_line = next(l for l in fresh.splitlines() if order[1] in l)
        for label, old in (("مرقَّعةٌ قبل الزجاج", fresh.replace("\n" + glass_line, "", 1)),
                           ("مرقَّعةٌ قبل ورقة الهويّة", fresh.replace("\n" + glass_line, "", 1).replace("\n" + ident_line, "", 1))):
            assert order[2] not in old
            rc, done = _patch_workbench_tree(tmp, old)
            assert rc == 0, f"{label}: فشل الإكمال"
            assert_order(done, label)
    # والنسخُ: المنفِّذُ يدور على الأوراق الثلاث بثوابت المانيفست في خطوة shell_assets (بايتاتُها يقيسها
    # ‏`_apply_shell_assets`)، والبناءُ والتشغيلُ الحيّ يطبّقانها منه. فيُقاس أنّ الحلقةَ تذكر ثابتَ الزجاج.
    loops = re.findall(r"for rel in \(([^)]*)\):", _read(os.path.join(ROOT, "patches", "apply.py")))
    assert loops and all("m.GLASS_CSS" in l for l in loops), (
        f"patches/apply.py: حلقةُ نسخ الأوراق لا تنسخ ورقةَ الزجاج ({base}): {loops}")
    assert "--mihrab-glass-tint" in _read(os.path.join(ROOT, "tests/bundle/check_injected.py")), (
        "مِجَسُّ ورقة الزجاج سقط من توكيدات L2 — لا دليلَ على وصولها إلى الحزمة")


@check("إبراز يونيكود [AR-04]: إطفاء nonBasicASCII للنصوص العربيّة — مقصورًا على اللغة لا عالميًّا")
def _unicode_highlight_scoped():
    """‏`editor.unicodeHighlight.nonBasicASCII` افتراضُه `inUntrustedWorkspace`: في مساحةِ عملٍ
    غير موثوقة — وهي حالُ أيّ مشروعٍ مُنزَّل — يُبرِز **كلَّ** محرفٍ خارج ‎U+0020–U+007E‎، فيغرق
    ملفُّ README عربيٌّ كلُّه في مستطيلاتٍ صفراء.

    **ولماذا مقصورًا على نطاقات اللغة:** خيارات المحرّر `LANGUAGE_OVERRIDABLE`
    (‏editorConfigurationSchema.ts:19)، فالإطفاءُ ينحصر في اللغات التي غير-ASCII هو متنُها.
    إسقاطه عالميًّا يُطفئ حمايةً حقيقيّة في كلّ لغةٍ أخرى — ولذا يمنعه هذا الفحص صراحةً.

    ولا إعفاءَ بالاسم (`allowedCharacters`) في أيّ نطاق: `shouldHighlightNonBasicASCII` يفحص
    `allowedCodePoints` **أوّلًا ويعود None** (unicodeTextModelHighlighter.ts:190) — أي قبل
    الملتبِس والخفيّ معًا — فكلُّ محرفٍ يُعفى يفقد حمايتَه كاملةً في نطاقه. كان الإعفاءُ قائمًا
    لِلُغةٍ واحدةٍ معرّفاتُها عربيّة، وأُزيل معها؛ والنثرُ العربيّ لا يُبرَز بالملتبِس أصلًا.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    assert os.path.isfile(shell), "لا mihrab-shell/package.json — لا شيءَ يُقاس [AR-04]"
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    KEY = "editor.unicodeHighlight.nonBasicASCII"
    # ‏`markdown`/`plaintext`: توثيقُ محرابٍ ونصوصُه عربيّة. و`git-commit`/`git-rebase`: رسالةُ
    # الالتزام تُحرَّر **داخل** المحرّر، ورسائلُ هذا المشروع نفسِه عربيّةٌ مخلوطةٌ بلاتينيّ ملتصق
    # (`macOS`، أسماءُ ملفّات). واللغتان مشحونتان في `git-base`.
    SCOPES = ("markdown", "plaintext", "git-commit", "git-rebase")
    scoped_all = {sc: defaults.get(f"[{sc}]", {}) for sc in SCOPES}
    for sc, sv in scoped_all.items():
        assert sv.get(KEY) is False, (
            f"لا إطفاء `{KEY}: false` داخل `[{sc}]` في mihrab-shell — فتحُ مجلّدٍ "
            f"غير موثوق يُبرِز كلَّ حرفٍ عربيٍّ كتحذير يونيكود [AR-04]")
    assert KEY not in defaults, (
        f"‏`{KEY}` مضبوط **عالميًّا** — هذا يُطفئ حماية التماثل البصريّ في كلّ لغة. "
        f"احصره في نطاقات اللغة [AR-04]")
    # مجموعةٌ **مغلقة**: نطاقٌ لغويٌّ جديدٌ يحمل مفاتيحَ إبراز يونيكود يجب أن يُخفق حتّى
    # يُقرَّر عمدًا. بلا هذا كان يمرّ `"[yaml]": {nonBasicASCII: false}` أخضرَ — أي توسّعٌ
    # صامتٌ في إسقاط الحماية بلا قرارٍ ولا حيثيّة. (رصدَته مراجعةٌ هندسيّة بطفرةٍ مرّت.)
    PREFIX = "editor.unicodeHighlight."
    stray = sorted(k for k, v in defaults.items()
                   if k.startswith("[") and k not in {f"[{sc}]" for sc in SCOPES}
                   and isinstance(v, dict) and any(x.startswith(PREFIX) for x in v))
    assert not stray, (
        "نطاقاتٌ لغويّةٌ تضبط إبرازَ يونيكود خارج المجموعة المقرَّرة — كلُّ نطاقٍ إسقاطُ "
        "حمايةٍ يحتاج حيثيّة: " + " ".join(stray) + " [AR-04]")
    # حارسُ التعافي (`unicode-guard.js`) يفحص النطاقاتِ بالاسم كي يكشف ما يُظلِّلها. نطاقٌ
    # يُضاف هنا ولا يُضاف هناك يبقى بلا تشخيصٍ ولا إصلاح: يرى المستخدمُ الإطاراتِ ويقول له
    # الأمرُ «لم أجد شيئًا». فالقائمتان مصدرٌ واحدٌ يُفحَص تطابقُه.
    guard_js = os.path.join(ROOT, "extensions", "mihrab-welcome", "unicode-guard.js")
    assert os.path.isfile(guard_js), "لا unicode-guard.js — حارسُ التعافي غائب [AR-04]"
    m = re.search(r"const LANGS = \[([^\]]*)\]", _read(guard_js))
    assert m, "لا `LANGS` في unicode-guard.js — انجرف شكلُها فعمِيَ فحصُ التطابق [AR-04]"
    guard_langs = set(re.findall(r'"([^"]+)"', m.group(1)))
    assert guard_langs == set(SCOPES), (
        "نطاقاتُ القشرة ≠ نطاقاتُ حارس التعافي — نطاقٌ بلا تشخيص: "
        f"{sorted(set(SCOPES) ^ guard_langs)} [AR-04]")

    # الحمايةُ التي نُبقيها عمدًا: لا نُطفئ الملتبِس ولا الخفيّ، ولا نُعفي محرفًا بالاسم —
    # لا عالميًّا ولا في نطاق.
    for keep in ("editor.unicodeHighlight.ambiguousCharacters",
                 "editor.unicodeHighlight.invisibleCharacters",
                 "editor.unicodeHighlight.allowedCharacters"):
        assert keep not in defaults, (
            f"‏`{keep}` مضبوطٌ عالميًّا — يُسقِط حماية التماثل البصريّ/المحارف الخفيّة [AR-04]")
        for sc, sv in scoped_all.items():
            assert keep not in sv, (
                f"‏`{keep}` مضبوطٌ في `[{sc}]` — يُسقِط حماية التماثل البصريّ/المحارف "
                f"الخفيّة في نطاقه [AR-04]")


@check("وصلُ الخطّ بملفٍّ مجاور بعد البناء: ورقةٌ بلا قاعدة Kawkab تُفشِله لا تُتخطّى [AR-02]")
def _workbench_font_missing_rule_fatal():
    """‏patch_workbench_font.py يعمل على ناتج البناء: ورقةٌ محزومةٌ بلا قاعدة @font-face تعني أنّ خطوةَ
    shell_assets في المنفِّذ لم تحقنها. كان هذا «سقوطًا رشيقًا» يمرّ بخروجٍ صفر، فيُشحَن محرّرٌ بلا خطٍّ عربيّ
    أحاديّ العرض صامتًا (تنكسر المسطراتُ والتحديدُ الكتليّ). يُشغَّل المرقِّعُ على شجرةٍ مؤقّتةٍ بالحالتين."""
    import tempfile
    script = os.path.join(BUILD, "patch_workbench_font.py")
    sheet = os.path.join("out", "vs", "workbench", "workbench.desktop.main.css")
    with tempfile.TemporaryDirectory() as tmp:
        css = os.path.join(tmp, sheet)
        os.makedirs(os.path.dirname(css))
        with open(css, "w", encoding="utf-8") as f:
            f.write(".monaco-workbench{color:red}\n")
        r = subprocess.run([sys.executable, "-B", script, tmp], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        assert r.returncode != 0 and "Kawkab Mono" in r.stderr and "shell_assets" in r.stderr, (
            f"ورقةٌ بلا قاعدة الخطّ لم توقف patch_workbench_font.py برسالةٍ تسمّي shell_assets "
            f"(rc={r.returncode}): {(r.stdout + r.stderr)[-300:]}")
        with open(css, encoding="utf-8") as f:
            assert f.read() == ".monaco-workbench{color:red}\n", "الورقةُ تغيّرت مع أنّ المرقِّع فشل"
        # ولا ورقةَ أصلًا: الرسالةُ الأخرى، لا خروجٌ صفر.
        os.remove(css)
        r = subprocess.run([sys.executable, "-B", script, tmp], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        assert r.returncode != 0 and "لا ورقةَ أنماطٍ محزومة" in r.stderr, (
            f"شجرةٌ بلا ورقةٍ محزومة لم توقف المرقِّع برسالتها (rc={r.returncode}): {r.stderr[-300:]}")


@check("الخطّ العربيّ المحزوم [AR-02]: config ↔ حقن data:URI ↔ لا url() كاسر للبناء")
def _arabic_font():
    # قيم متوقَّعة (بيانات فحص تطابق مصدر الإعداد؛ استثناء literal مقبول للاختبارات).
    BUNDLED_FONT_FAMILY = "Kawkab Mono"  # الخطّ المحزوم (OFL)، أوّل المكدّس
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return  # لا قشرة في هذا الفرع — تخطٍّ
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    ff = defaults.get("editor.fontFamily")
    assert ff, "لا editor.fontFamily افتراضيّ في mihrab-shell [AR-02]"
    # الخطّ المحزوم أوّل المكدّس (وإلّا لا يُفضَّل عند توفّره)، والمكدّس ينتهي بـmonospace،
    # وفيه احتياطيّ عربيّ لأنظمةٍ بلا الخطّ المحزوم (وإلّا عربيّة رديئة في السقوط الرشيق).
    first = ff.split(",")[0].strip().strip("'\"")
    assert first == BUNDLED_FONT_FAMILY, \
        f"«{BUNDLED_FONT_FAMILY}» ليس أوّل مكدّس editor.fontFamily (لن يُفضَّل عند توفّره): «{first}» [AR-02]"
    assert ff.rstrip().endswith("monospace"), "مكدّس editor.fontFamily لا ينتهي بـmonospace [AR-02]"
    assert ("Segoe UI" in ff) or ("Noto Sans Arabic" in ff), \
        "مكدّس editor.fontFamily بلا احتياطيّ عربيّ (Segoe UI/Noto Sans Arabic) — عربيّة رديئة بلا الخطّ المحزوم [AR-02]"
    assert defaults.get("terminal.integrated.fontFamily") == ff, \
        "terminal.integrated.fontFamily لا يطابق editor.fontFamily (اتّساق أسطح الخطّ) [AR-02]"

    # **حارس الانحدار الحرِج:** الورقة الساكنة يجب ألّا تحوي url() نسبيًّا لـ.woff2 — esbuild
    # (optimize.ts) يحلّ url() في الـCSS المحزوم زمن البناء، و.woff2 بلا loader ⇒ يفشل البناء
    # («No loader…») وغيابُ الملفّ يفشله («Could not resolve»). الحقن الآمن data: URI فقط.
    css_body = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    assert "woff2" not in css_body, \
        f"مرجع woff2 عاد إلى {M.CSS_PATCH} الساكنة — url() نسبيّ يكسر بناء esbuild؛ استعمل حقن data:URI [AR-02]"

    # وصل البناء: المنفِّذُ (‏patches/apply.py، خطوةُ shell_assets) يحقن @font-face بمصدر data: URI (base64)
    # من ARABIC_FONT أو MIHRAB_ARABIC_FONT — لا loader ولا رُقعة نواة (يتركه esbuild حرفيًّا). بايتاتُه يقيسها
    # ‏`_apply_shell_assets`، وتصديرُ build.sh للخطّ البديل `_build_sh_prepares_executor`؛ وهنا أنّ الصيغةَ data:.
    build_sh = _read(os.path.join(ROOT, "build", "build.sh"))
    apply_py = _read(os.path.join(ROOT, "patches", "apply.py"))
    for needle in ("@font-face", BUNDLED_FONT_FAMILY, "data:font/woff2", "base64"):
        assert needle in apply_py, \
            f"المنفِّذ لا يحقن @font-face بـdata:URI base64 (ينقص «{needle}») — قد يعود url() الكاسر [AR-02]"

    # [PR-01↔AR-02] التصديرُ للطباعة يُضمِّن الخطّ المحزوم data:URI من media/ ليطبع به عينه
    # لا بخطٍّ نظاميّ: build.sh ينسخه إلى welcome/media، وprint-command.js يقرؤه ويبنيه.
    welcome = os.path.join(ROOT, "extensions", "mihrab-welcome")
    assert os.path.isdir(welcome), "‏extensions/mihrab-welcome مفقود — لا يُقاس نسخُ خطّ الطباعة [PR-01↔AR-02]"
    # نفحص أمر cp **الفعليّ** لا مجرّد ظهور «media/kawkab-mono.woff2» نصًّا (يظهر في سطر
    # log أيضًا) كي لا يمرّ الحارس أخضر لو حُذف النسخ وبقي التسجيل — نجاح كاذب (أسوة بحرّاس
    # أصول الهوية التي تجرّد غير-الكود وتفحص سطر cp حقيقيًّا).
    bsh_code = [ln for ln in build_sh.splitlines() if not ln.lstrip().startswith("#")]
    assert 'WELCOME_MEDIA="$STAGE_EXT/mihrab-welcome/media"' in "\n".join(bsh_code), \
        "build.sh لا يعرّف WELCOME_MEDIA لمجلّد media لوحة الترحيب [PR-01↔AR-02]"
    assert any("cp -f" in ln and "WELCOME_MEDIA/kawkab-mono.woff2" in ln for ln in bsh_code), \
        "build.sh لا ينسخ الخطّ فعلًا إلى media/ لوحة الترحيب (سطر cp لا سطر log) [PR-01↔AR-02]"
    # السلسلةُ من حلقتين: أمرُ الطباعة يفوّض، والوحدةُ المشتركةُ تبني الـURI.
    # ويُفحَص **الطرفان** لا أحدُهما: فحصُ الأمر وحدَه يمرّ أخضرَ لو صار التفويضُ إلى
    # دالّةٍ لا تبني شيئًا، وفحصُ الوحدة وحدَها يمرّ أخضرَ لو كفّ الأمرُ عن ندائها.
    print_js = _read(os.path.join(welcome, "print-command.js"))
    font_js = _read(os.path.join(welcome, "bundled-font.js"))
    assert "loadFontDataUri" in print_js, \
        "print-command.js لا ينادي مُحمِّلَ الخطّ المشترك [PR-01↔AR-02]"
    assert "data:font/woff2" in font_js and "base64" in font_js, \
        "bundled-font.js لا يبني data:URI للخطّ المحزوم [PR-01↔AR-02]"
    # وبصمةُ الصيغة: `readFileSync` ينجح على ملفٍّ مقتطعٍ وعلى كعبٍ فارغ، و«الحمولةُ
    # موجودة» تأكيدٌ ينجح عليهما معًا — فالحارسُ يشترط أن يبقى فحصُ البصمة قائمًا.
    assert "wOF2" in font_js, \
        "bundled-font.js لا يفحص بصمةَ WOFF2 — «قُرئ الملفّ» ليس «الملفُّ خطّ» [AR-02]"
    # و[PR-01] يشترط أن يبقى للتصدير مسارُ فشلٍ صريح: ملفٌّ يُطبَع بخطٍّ ساقطٍ عند غير
    # مُصدِّره أسوأُ من فشلٍ يُصلَح، لأنّ الانحرافَ الصامتَ يُوقَّع عليه. والمُحمِّلُ لا
    # مستهلكَ له غيرُ التصدير (كانت له سياسةٌ «اختياريّة» للوحةٍ أُزيلت في 2026-11-22)،
    # فيُشترَط أن يرمي في الحالتين — الغيابِ والبصمةِ المغايرة — وألّا يُرجِع `null` قطّ.
    _font_code = "\n".join(ln for ln in font_js.splitlines()
                           if not ln.lstrip().startswith(("*", "//", "/*")))
    for _why in ("COPY.missing", "COPY.corrupt"):
        assert f"throw new Error({_why}" in _font_code, \
            f"bundled-font.js لا يرمي على {_why} — تصديرُ الطباعة يسقط رشيقًا فيكذب [PR-01]"
    assert "return null" not in _font_code, \
        "bundled-font.js عاد يُرجِع null — سقوطٌ رشيقٌ لا مستهلكَ يقبله، والتصديرُ يكذب [PR-01]"
    # الخطّ ثنائيّ يُحقَن وقت البناء (كـbin/) ويُقرأ من extensionPath/media؛ يجب تجاهله في git
    # كي لا يُودَع لو أسقطه مطوّر في media/ (المتعقَّب لوسائط الجولة) للتجربة المحلّيّة.
    gitignore = _read(os.path.join(ROOT, ".gitignore"))
    assert "extensions/mihrab-welcome/media/kawkab-mono.woff2" in gitignore, \
        ".gitignore لا يتجاهل خطّ media المحقون (extensions/mihrab-welcome/media/kawkab-mono.woff2) — خطر إيداعه [AR-01↔AR-02]"


@check("صندوق رسالة الالتزام [SC-01]: المفتاحان اللذان تقبلهما قائمةُ السماح مضبوطان")
def _scm_input_defaults():
    """
    ‏[SC-01] صندوقُ الرسالة في جزء المصادر **لا يقرأ خدمةَ الإعدادات**: `isSimpleWidget: true`
    (‏`scmInput.ts:613`) ⇒ `editorConfiguration.ts:73-88` تبني الخياراتِ من كائنٍ مُمرَّرٍ بلا
    حقن `IConfigurationService`. فما يبلغ الصندوقَ هو ما يقرؤه `SCMInputWidget` بيده في
    **قائمةِ سماحٍ مغلقة** (‏`scmInput.ts:310`). ومن مفاتيحنا الخمسة لا يبلغه إلّا اثنان،
    وبطريقٍ غير مباشر: `scm.inputFontFamily: "editor"` (يُحيل إلى `editor.fontFamily`،
    ‏`scmInput.ts:315-317`) و`scm.inputFontSize`.

    وهذا الحارسُ يمنع **انحدارًا صامتًا** بعينه: إسقاطُ أحد المفتاحين لا يكسر شيئًا ولا
    يُظهِر خطأً — يعود الصندوقُ إلى خطّ القشرة وحجمِ ‎13‎، فيكتب المستخدمُ أطولَ نصٍّ عربيٍّ
    في يومه بوجهٍ لم يُقَس وحجمٍ دون المقيس، ولا حارسَ في الطبقتين الأخريَين يبلغه
    (‏`.view-line` وحدَها ما تفحصه الحرّاسُ الحيّة، والصندوقُ ليس منها).

    ويُقاس التساوي مع `editor.fontSize` لا رقمٌ مكتوبٌ بيده: القياسُ في VA-04 خاصّيّةُ
    **وجهٍ** لا خاصّيّةُ سطح، فانجرافُ أحد الرقمين وحده يكسر الحجّةَ التي بُني عليها.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    fam = defaults.get("scm.inputFontFamily")
    assert isinstance(fam, str) and fam.strip().lower() == "editor", (
        "‏`scm.inputFontFamily` ليس `editor` في mihrab-shell — صندوقُ رسالة الالتزام "
        "يعود إلى خطّ القشرة (افتراضُ المنبع `default`) بدل الوجه المحزوم [SC-01]")
    size = defaults.get("scm.inputFontSize")
    editor_size = defaults.get("editor.fontSize")
    assert size == editor_size, (
        f"‏`scm.inputFontSize`={size} لا يساوي `editor.fontSize`={editor_size} — "
        f"القياسُ في VA-04 خاصّيّةُ وجهٍ لا خاصّيّةُ سطح، فلا يجوز أن ينجرف أحدُهما [SC-01]")


@check("وحدةُ التصحيح [DG-01]: المفاتيحُ الثلاثةُ مضبوطةٌ ومشدودةٌ إلى قياس المحرّر")
def _debug_console_defaults():
    """
    ‏[DG-01] وحدةُ التصحيح **نسخةٌ ثانيةٌ من عطب SC-01**: ‏`repl.ts:750` ينشئ حقلَ الإدخال
    بـ`getSimpleCodeEditorWidgetOptions()` و`simpleEditorOptions.ts:61` يمرّر
    ‏`isSimpleWidget: true`. والفرقُ أنّها **لا تقرأ `editor.*` إطلاقًا** بل ثلاثةَ مفاتيحَ
    خاصّةٍ بها — وهي **مفتوحةٌ لنا كلُّها**، فالبندُ يُغلَق من الطبقة الأولى بلا رقعةٍ ولا
    قاعدة. المقيسُ حيًّا قبلَها: ‏14px · ‏1.429em · ‏Consolas.

    والحارسُ يمنع **انحدارًا صامتًا**: إسقاطُ مفتاحٍ منها لا يرمي خطأً ولا يكسر بناءً —
    تعود وحدةُ التصحيح إلى خطٍّ لاتينيٍّ وارتفاعِ سطرٍ يقصّ التشكيل، في السطح الذي يقرأ
    فيه المستخدمُ **نتيجةَ برنامجه ورسالةَ خطئه**. ولا حارسَ حيٌّ يبلغه في المسار العاديّ
    (‏`debug_panes.live.mjs` يحتاج جلسةَ تنقيحٍ يبنيها بنفسه).

    والأرقامُ **مشدودةٌ إلى قياسِ المحرّر لا مكتوبةٌ بيد**: الحجمُ يساوي `editor.fontSize`
    (‏VA-04)، وارتفاعُ السطر يُقرأ بالبكسل هنا لا بالمضاعِف (‏`debug.console.lineHeight`
    بكسلات، و‎0‎ تعني «احسبه بمعامِل ‎1.4‎») فيجب أن يبلغ حاصلَ الحجم × مضاعِف **النثر** —
    كتلةِ `[plaintext]` لا جذرِ الكود [TY-02]: الوحدةُ تعرض مخرَجًا ورسائلَ قد تُشكَّل —
    وإلّا انجرف أحدُهما وحدَه وسقطت الحجّةُ التي بُني عليها الآخر.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    fam = defaults.get("debug.console.fontFamily")
    editor_fam = defaults.get("editor.fontFamily")
    assert fam == editor_fam, (
        "‏`debug.console.fontFamily` لا يطابق `editor.fontFamily` — وحدةُ التصحيح تعود "
        "إلى خطٍّ لاتينيٍّ (المقيسُ حيًّا: Consolas) في السطح الذي يقرأ فيه المستخدمُ "
        "مخرَجَ برنامجه [DG-01]")
    size = defaults.get("debug.console.fontSize")
    editor_size = defaults.get("editor.fontSize")
    assert size == editor_size, (
        f"‏`debug.console.fontSize`={size} لا يساوي `editor.fontSize`={editor_size} — "
        f"قياسُ VA-04 خاصّيّةُ وجهٍ لا خاصّيّةُ سطح [DG-01]")
    lh_px = defaults.get("debug.console.lineHeight")
    # يتبع **النثرَ** لا جذرَ الكود [TY-02]: الوحدةُ تعرض مخرَجًا ورسائلَ قد تُشكَّل كالطرفيّة.
    lh_em = (defaults.get("[plaintext]") or {}).get("editor.lineHeight")
    assert isinstance(lh_px, (int, float)) and lh_px > 0, (
        "‏`debug.console.lineHeight` غائبٌ أو صفر — والصفرُ يعني في المنبع «احسبه بمعامِل "
        "‎1.4‎»، وهو دون أرضيّة الحبر المقيسة ‎2.683em‎ فيُقصّ التشكيل [DG-01 · TY-02]")
    assert isinstance(lh_em, (int, float)), (
        "لا `editor.lineHeight` في كتلة `[plaintext]` — ووحدةُ التصحيح تُشتقّ منها، فلا يُتخطّى "
        "التطابقُ صامتًا [DG-01 · TY-02]")
    if isinstance(size, (int, float)):
        want = _upstream_round(size * lh_em)
        assert abs(lh_px - want) <= 1, (
            f"‏`debug.console.lineHeight`={lh_px}px لا يطابق قياسَ النثر "
            f"({size} × {lh_em} ≈ {want}px) — الرقمُ يُشتقّ ولا يُكتَب بيد [DG-01 · TY-02]")


@check("حدودُ الكلمة [IN-01]: الفواصلُ بادئتُها المنبعُ حرفًا، وزيادتُها ترقيمٌ لا فاصلُ عدد")
def _word_separators_prefix():
    """
    ‏[IN-01] ‏`editor.wordSeparators` سُلَّميّةٌ من نوع `string`: تجاوزُها **يستبدل**
    الافتراضَ ولا يُضيف إليه (‏`editorOptions.ts:6763` يسجّلها `EditorStringOption`
    بافتراضٍ هو `USUAL_WORD_SEPARATORS`، و`WordCharacterClassifier` يتلو السلسلةَ
    المُمرَّرةَ وحدَها حرفًا حرفًا). فنحن مضطرّون إلى **نسخ ثابتٍ منبعيٍّ** إلى ملفّنا كي
    نزيد عليه اثنَي عشرَ محرفَ ترقيمٍ عربيّ.

    وهذا يفتح بابَ انحدارٍ صامتٍ من جهتين، والحارسُ يسدّهما:

      (أ) **نقصٌ في البادئة.** لو كُتبت الزيادةُ وحدَها («،؛؟») سقط الواحدُ والثلاثون
          محرفًا اللاتينيّة، فصارت `()` و`[]` و`.` جزءًا من الكلمة والتقط النقرُ المزدوجُ
          على `اطبع(نص)` السطرَ كلَّه. عطبٌ فادحٌ لا يرمي خطأً ولا يكسر بناءً.
      (ب) **انجرافُ المنبع.** لو زاد المنبعُ محرفًا إلى `USUAL_WORD_SEPARATORS` بقيت
          نسختُنا ناقصةً بلا إشعار. ولذلك تُقرأ البادئةُ **من ملفّ المنبع نفسِه** — أو من
          لقطة L1 المُلتزَمة (‏`REFERENCE_FILES`) لأنّ `.upstream/` مُتجاهَلٌ في git وبلا
          الارتداد يكون لُبُّ الفحص معطَّلًا في CI صامتًا. الصنفُ نفسُه الذي يحرسه AR-04.

    والشرطُ الثالثُ ليس شكليًّا: **«٫» U+066B و«٬» U+066C ممنوعتان**. هما فاصلا *عدد*
    عربيَّان لا علامتا ترقيم، وإضافتُهما تشقّ ‎٣٫١٤‎ إلى ‎٣‎ — أي تُدخِل انحدارًا في
    أرقام المستخدم ثمنًا لمكسبٍ لا وجودَ له، إذ لا تردان في النثر أصلًا. قِيست الزيادةُ
    محرفًا محرفًا قبل الشحن، وهذان وحدَهما سقطا في القياس.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    ours = defaults.get("editor.wordSeparators")
    assert isinstance(ours, str) and ours, (
        "‏`editor.wordSeparators` غائبٌ من mihrab-shell — يعود حدُّ الكلمة إلى المِسطرة "
        "اللاتينيّة، فيلتقط النقرُ المزدوجُ الفاصلةَ العربيّةَ مع الكلمة [IN-01]")

    REL = os.path.join("src", "vs", "editor", "common", "core", "wordHelper.ts")
    src_path = os.path.join(ROOT, ".upstream", "vscode", REL)
    if not os.path.isfile(src_path):
        src_path = os.path.join(ROOT, "tests", "apply", "snapshot", REL)
    assert os.path.isfile(src_path), (
        "لا `wordHelper.ts` — لا في المنبع المثبَّت ولا في لقطة L1. شغّل "
        "`python tests/apply/refresh_snapshot.py` والتزِم اللقطة [IN-01]")
    m = re.search(r"USUAL_WORD_SEPARATORS\s*=\s*'((?:\\.|[^'\\])*)'",
                  open(src_path, encoding="utf-8").read())
    assert m, "تعذّر إيجاد `USUAL_WORD_SEPARATORS` في المنبع — تغيّر شكلُه؟ [IN-01]"
    upstream = m.group(1).replace("\\\\", "\\").replace("\\'", "'")
    # تحقّقٌ من أنّنا أمسكنا الثابتَ الصحيح لا سلسلةً أخرى بالاسم نفسِه.
    assert "(" in upstream and "." in upstream and len(upstream) >= 20, (
        f"الثابتُ المُلتقَط لا يشبه قائمةَ فواصل ({upstream!r}) — مرساةٌ أمسكت غيرَه [IN-01]")

    assert ours.startswith(upstream), (
        f"‏`editor.wordSeparators` لا يبدأ بالافتراض المنبعيِّ حرفًا. المنبع: {upstream!r}\n"
        f"وقيمتُنا: {ours!r}\n"
        "والقيمةُ **تستبدل** ولا تضيف — فالنقصُ هنا يجعل الأقواسَ والنقطةَ جزءًا من "
        "الكلمة، وهو عطبٌ لا يرمي خطأً [IN-01]")

    extra = ours[len(upstream):]
    assert extra, (
        "‏`editor.wordSeparators` يساوي الافتراضَ المنبعيَّ بلا زيادة — نسخٌ بلا سبب. "
        "إمّا أن يُزاد الترقيمُ العربيُّ وإمّا أن يُحذَف المفتاحُ كلُّه [IN-01]")
    for ch in ("٫", "٬"):
        assert ch not in extra, (
            f"‏{ch!r} فاصلُ **عدد** عربيٌّ لا علامةُ ترقيم — إضافتُه تشقّ ‎٣٫١٤‎ إلى ‎٣‎ "
            f"بلا مكسبٍ في النثر [IN-01]")
    for ch in "،؛؟":
        assert ch in extra, (
            f"‏{ch!r} غائبٌ عن الزيادة — وهو أكثرُ الترقيم العربيّ ورودًا، والعطبُ الذي "
            f"فُتح البندُ لأجله [IN-01]")


# ───────────── L0-8: سمتا محراب ─────────────
@check("سمتا محراب: JSON صالح، مُسهَمتان وافتراضيّة")
def _themes():
    ext = os.path.join(ROOT, "extensions", "mihrab-themes")
    if not os.path.isdir(ext):
        return  # لا إضافة سمات في هذا الفرع — تخطٍّ
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    contrib = pkg.get("contributes", {})
    themes = contrib.get("themes", [])
    assert len(themes) >= 2, f"متوقّع سمتان (داكنة/فاتحة)، وُجد {len(themes)}"
    # الافتراضيّة يجب أن تساوي أحد الـlabels فعلًا (خطأ مطبعيّ ⇒ VS Code يسقط للأساس صامتًا).
    default = contrib.get("configurationDefaults", {}).get("workbench.colorTheme")
    labels = {t.get("label") for t in themes}
    assert default in labels, f"السمة الافتراضيّة «{default}» ليست من labels السمات {labels}"
    # ── السمات المفضَّلة لكلّ وضع نظام — **الوصلة التي بدونها تصير سمتا التباين العالي حبرًا
    # على ورق.** ‏`window.autoDetectHighContrast` مفعَّل افتراضًا؛ فحين يكون نظام التشغيل في
    # وضع التباين العالي، يبدّل VS Code إلى `workbench.preferredHighContrastColorTheme`
    # لا إلى `workbench.colorTheme`. وافتراض ذلك المفتاح هو ثابت المنبع
    # ‏`ThemeSettingDefaults.COLOR_THEME_HC_DARK = 'Default High Contrast'`. أي أنّ **أحوج
    # المستخدمين إلى تصميم مقصود كان يُنقَل تلقائيًّا خارج سمات محراب** — وهو عين الفجوة
    # التي بُنيت سمتا hcDark/hcLight لسدّها. والأمر نفسه لـautoDetectColorScheme (داكن/فاتح).
    # كلّ قيمة تُطابَق بالـlabel: خطأ مطبعيّ ⇒ VS Code يسقط للأساس **صامتًا** بلا خطأ.
    UI_THEME_OF = {"vs-dark": "workbench.preferredDarkColorTheme",
                   "vs": "workbench.preferredLightColorTheme",
                   "hc-black": "workbench.preferredHighContrastColorTheme",
                   "hc-light": "workbench.preferredHighContrastLightColorTheme"}
    defaults = contrib.get("configurationDefaults", {})
    for t in themes:
        key = UI_THEME_OF.get(t.get("uiTheme"))
        if not key:
            continue
        assert defaults.get(key) == t["label"], (
            f"‏`{key}` = «{defaults.get(key)}» لا «{t['label']}» — عند تبديل النظام إلى هذا "
            f"الوضع يخرج المستخدم من سمات محراب إلى سمة المنبع العامّة")
    for t in themes:
        assert t.get("label") and t.get("uiTheme") and t.get("path"), f"عقد سمة ناقص: {t}"
        tp = os.path.join(ext, *t["path"].lstrip("./").split("/"))
        assert os.path.isfile(tp), f"ملفّ سمة مفقود: {t['path']}"
        td = json.load(open(tp, encoding="utf-8"))
        assert td.get("name"), f"سمة بلا name: {t['path']}"
        # أنواع سمات VS Code الأربعة (dark/light + نظيراهما عاليا التباين).
        assert td.get("type") in ("dark", "light", "hcDark", "hcLight"),             f"type غير صالح في {t['path']}"
        assert td.get("colors") and td.get("tokenColors"), f"بلا colors/tokenColors: {t['path']}"


@check("طباعة القشرة العربيّة [AR-03]: مكدّس :lang(ar) للمنصّات الثلاث + وحدة الوجه الأحاديّ")
def _arabic_chrome_typography():
    """يحرس القاعدة 20 في mihrab-rtl.css — سدُّ ثغرة `:lang(ar)` الغائبة عن المنبع.

    المنبع (style.css:12-29) يخصّص `--monaco-font` لـzh/ja/ko × (mac/windows/linux) ولا يخصّصه
    للعربيّة. أخطر أثر على **لينكس**: مكدّسه `Ubuntu`/`Droid Sans` بلا محارف عربيّة ⇒ الاختيار
    يؤول إلى fontconfig (غير حتميّ). هذا الفحص يمنع سقوط القاعدة أو نقصان منصّة منها.
    """
    BUNDLED_FONT_FAMILY = "Kawkab Mono"  # يطابق [AR-02] — الوجه المحزوم نفسه
    # المنصّات الثلاث التي يعرّف لها المنبع مكدّسًا؛ نقص أيٍّ منها = منصّة بلا عربيّة حتميّة.
    PLATFORMS = ("windows", "mac", "linux")
    # الوجه العربيّ الصريح المتوقَّع لكلّ منصّة (السند الذي يجعل الناتج حتميًّا لا ضمنيًّا).
    ARABIC_FACE = {"windows": "Tahoma", "mac": "SF Arabic", "linux": "Noto Sans Arabic"}
    css = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))

    for plat in PLATFORMS:
        sel = f'.monaco-workbench[dir="rtl"].{plat}:lang(ar)'
        assert sel in css, (
            f"لا قاعدة `{sel}` في {M.CSS_PATCH} — منصّة {plat} تسقط لمكدّس المنبع "
            f"اللاتينيّ بلا عربيّة معلَنة [AR-03]")
        # جسم كلّ قاعدة تخصّ هذه المنصّة (قاعدتان: المتناسب والأحاديّ).
        bodies = [css[css.index(sel, p) + len(sel):][:css[css.index(sel, p) + len(sel):].index("}")]
                  for p in _all_positions(css, sel)]
        prop = "".join(bodies)
        assert "--monaco-font:" in prop, f"قاعدة {plat}:lang(ar) بلا `--monaco-font` [AR-03]"
        assert "--monaco-monospace-font:" in prop, \
            (f"قاعدة {plat}:lang(ar) بلا `--monaco-monospace-font` — الشيفرة العربيّة داخل "
             f"القشرة (تلميحات/اختصارات/فتات) ستُعرَض بوجه مغاير للمحرّر [AR-03]")
        assert ARABIC_FACE[plat] in prop, (
            f"مكدّس {plat}:lang(ar) بلا الوجه العربيّ الصريح «{ARABIC_FACE[plat]}» — "
            f"التغطية تعود ضمنيّة/غير حتميّة [AR-03]")

    # وحدة الوجه: الأحاديّ في القشرة يبدأ بالخطّ المحزوم نفسه الذي يبدأ به editor.fontFamily
    # (‏[AR-02]) — وإلّا اختلف وجه المعرّف العربيّ بين المحرّر والتلميح.
    for m in _all_positions(css, "--monaco-monospace-font:"):
        stack = css[m + len("--monaco-monospace-font:"):]
        stack = stack[:stack.index(";")]
        first = stack.split(",")[0].strip().strip("'\"")
        assert first == BUNDLED_FONT_FAMILY, (
            f"«{BUNDLED_FONT_FAMILY}» ليس أوّل مكدّس --monaco-monospace-font (وُجد «{first}») — "
            f"وجه الشيفرة في القشرة يخالف المحرّر [AR-03]")
        assert stack.rstrip().endswith("monospace"), \
            "مكدّس --monaco-monospace-font لا ينتهي بـmonospace [AR-03]"


@check("حشوات تسمية الأيقونة [القاعدة 23]: شارة التزيين والأيقونة والوصف + استثناء التبويب")
def _icon_label_margins():
    """يحرس القاعدة 23 — قيمٌ فيزيائيّة في أكثر ودجةٍ حضورًا في المحرّر.

    ‏`monaco-icon-label` تحمل أسماء الملفّات في المستكشف والتبويبات والفتات والبحث وGit
    ولوحة الأوامر. وثلاث قيمٍ فيها فيزيائيّة تنقلب دلالتها مع القشرة — **رُصدت أوّلًا في
    لقطة البناء المشحون**: شارة «‎+9‎» ملتصقة باسم العيّنة السابقة، ثمّ أُكِّدت من
    ‏`iconlabel.css:105`: `margin: auto 16px 0 5px` ⇒ في RTL ‎16px‎ تفصل الشارة عن الاسم
    و‎5px‎ عن الحافّة، أي عكس المقصود تمامًا.

    **والاستثناء جزءٌ من الحارس لا زينة:** المنبع يُصفِّر `margin-right` في التبويبات/الفتات
    بأولويّة ‎(0,6,1)‎، وهي تغلب قاعدتنا العامّة ‎(0,3,1)‎ وتُلغي فجوة الاسم في RTL. قِسنا
    ذلك حيًّا بعد تطبيق الإصلاح الأوّل (`0 0 0 5px` ⇒ `0 0 0 16px` — ما زالت ملتصقة)، فلزم
    استثناءٌ صريح. سقوطُه يُعيد العطب في التبويبات وحدها بينما يبدو المستكشف سليمًا.
    """
    css = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    RTL = '.monaco-workbench[dir="rtl"]'
    assert f"{RTL} .monaco-icon-label::after" in css, \
        "شارة تزيين تسمية الأيقونة بلا عكس في RTL — تلتصق بالحافّة وتنفصل عن الاسم [القاعدة 23]"
    assert "margin-inline: 5px 16px" in css, (
        "قيمتا شارة التزيين ليستا معكوستين (متوقَّع `margin-inline: 5px 16px` — الداخليّة "
        "أوّلًا) [القاعدة 23]")
    assert f"{RTL} .monaco-icon-label-iconpath" in css, \
        "فجوة أيقونة التسمية (`margin-right: 6px`) بلا عكس في RTL [القاعدة 23]"
    assert ".label-description" in css and "margin-inline-start: 0.5em" in css, \
        "فجوة الوصف الخافت (`margin-left: 0.5em`) بلا عكس في RTL [القاعدة 23]"
    # الاستثناء: يجب أن تُصفَّر الجهة **اليسرى** في التبويبات/الفتات وتُعاد اليمنى.
    assert f"{RTL} .part.editor > .content .editor-group-container > .title.tabs .monaco-icon-label::after" in css, (
        "لا استثناء للتبويبات — تصفيرُ المنبع لـ`margin-right` بأولويّة أعلى يُلغي فجوة "
        "الشارة عن الاسم في RTL (مقيس) [القاعدة 23]")


@check("الرموز الاتّجاهيّة [القاعدة 22]: مثلّث الشجرة + أدلّتها + الأسهم المعكوسة — بلا قلبٍ جملة")
def _directional_glyphs():
    """يحرس القاعدة 22 — الأسهم التي لا يمسّها `dir=rtl` لأنّها مرسومة بـ`transform`.

    كلّ بند هنا **مقيس بـCDP حيًّا** قبل كتابته (لا مستنتَج من قراءة المصدر):
      • مثلّث الشجرة: قِسنا صندوق الرمز ‎[1133‥1149]‎ في العمقين ٠ و١ ⇒ لا يتدرّج مع العمق
        (‏`paddingLeft` فيزيائيّة والحافّة اليمنى مثبَّتة). و`scaleX(-1)` على الحاوية يُصلح
        التدرّج **واتّجاه الرمز معًا**؛ قِسنا بعده ‎[1125‥1141]‎ ثمّ ‎[1117‥1133]‎ (خطوة ‎8px‎).
      • أدلّة التشجير: كانت عند ‎x=868‎ بينما صفوف الشجرة عند ‎1155‎ — الحافّة المقابلة.
      • الأسهم: `view-pane-container-collapsed` قِسناه `none` ⇒ صار `matrix(-1,0,0,1,0,0)`.

    ويمنع الفحص **القلب الجملة**: `.codicon-chevron-right` صنفٌ عامّ يخدم استعمالات غير
    اتّجاهيّة، فقلبه يكسر ما لم يكن مكسورًا.
    """
    css = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    RTL = '.monaco-workbench[dir="rtl"]'
    # (أ) المثلّث: قلبٌ على الحاوية لا دورانٌ على ::before — الأوّل يُصلح التدرّج أيضًا.
    tw = f"{RTL} .monaco-tl-twistie"
    assert tw in css, "لا قاعدة لمثلّث الشجرة في RTL [القاعدة 22]"
    body = css[css.index(tw) + len(tw):]
    body = body[:body.index("}")]
    assert "scaleX(-1)" in body, (
        "قلب مثلّث الشجرة `scaleX(-1)` غائب — الرمز يشير عكس اتّجاه التوسّع **ولا يتدرّج مع "
        "العمق** (حشوة `paddingLeft` فيزيائيّة تُثبِّت الرمز) [القاعدة 22]")
    assert "translateX(-3px)" in body, (
        "إزاحة المنبع `translateX(3px)` لم تُعكَس إلى `-3px` — قلبُ الحاوية بلا عكس الإزاحة "
        "يزحزح الرمز ‎6px‎ عن محلّه [القاعدة 22]")
    # (ب) أدلّة التشجير: إرساءٌ مقلوب + حدٌّ على الحافّة المقابلة.
    ind = f"{RTL} .monaco-tl-indent"
    assert ind in css, "لا إعادة إرساء لأدلّة التشجير في RTL [القاعدة 22]"
    ind_body = css[css.index(ind) + len(ind):]
    ind_body = ind_body[:ind_body.index("}")]
    assert "left: auto" in ind_body and "right:" in ind_body, (
        "أدلّة التشجير ما زالت مرساةً بـ`left` — تُرسَم على الحافّة المقابلة للشجرة "
        "(قِسنا فارق ‎≈230px‎) [القاعدة 22]")
    assert "border-right:" in css, \
        "حدّ دليل التشجير لم يُنقَل إلى الحافّة المقابلة (border-right) [القاعدة 22]"
    # (ج) الأسهم المخصَّصة للاتّجاه — أصنافٌ سجّلها المنبع لهذا الغرض وحده.
    for icon in ("codicon-breadcrumb-separator", "codicon-view-pane-container-collapsed",
                 "codicon-search-hide-replace", "codicon-suggest-more-info"):
        assert f"{RTL} .{icon}::before" in css, \
            f"السهم الاتّجاهيّ `{icon}` غير معكوس في RTL [القاعدة 22]"
    # زرّ «رجوع» في الجولة: صنفه (`chevron-left`) عامٌّ فيُحصَر بحاويته. كان **آخر سهمٍ بلا
    # عكس في القشرة المشحونة** — أثبته مسحٌ حيّ لكلّ `codicon-chevron/arrow/triangle` الظاهرة
    # (‏3 نتائج: سهما مركز الأوامر معكوسان بالقاعدة 8، وهذا `transform: none`).
    assert f"{RTL} .gettingStartedContainer .prev-button > .codicon-chevron-left::before" in css, \
        "سهم «رجوع» في الجولة غير معكوس — يشير عكس جهة السابق في RTL [القاعدة 22]"
    # (د) لا قلب جملة: الصنف العامّ يخدم استعمالات غير اتّجاهيّة.
    assert ".codicon-chevron-right" not in css, (
        "قلبٌ جملة لـ`.codicon-chevron-right` — الصنف عامّ (زخارف «مزيد»، مؤشّرات فتح) "
        "فقلبه يكسر ما لم يكن مكسورًا؛ اقصِر القلب على الأصناف المخصَّصة [القاعدة 22]")


@check("مسرَد المصطلحات مصدرُ حقيقةٍ للمنتج لا للموقع وحدَه [VA-06]")
def _glossary_governs_product():
    """يحرس VA-06 — ولمحرابٍ مسؤوليّةٌ خاصّةٌ هنا.

    نحن نكتب نصوصَ ثلاثةِ مصادرَ في آن: إضافاتُنا (عربيّةٌ مصنوعة)، وحزمةُ `language-pack-ar`
    (**مورَّدةٌ من طرفٍ ثالث**)، ومعجمُ الإعدادات المشتقّ. فمن الطبيعيِّ أن يظهر المفهومُ
    الواحدُ بثلاثة ألفاظٍ في ثلاث نوافذَ من التطبيق نفسِه. وهذا يضرب **الثقةَ قبل الجمال**:
    المستخدمُ الذي يقرأ «ملحق» و«امتداد» و«إضافة» في مكانٍ واحدٍ يظنّها أشياءَ مختلفة.

    وكان المسرَدُ يحكم **التوثيقَ وحدَه**. هذا الحارسُ يمدّه إلى **نصوص المنتج**: مانيفستات
    إضافاتنا وسلاسلُ `COPY` فيها. ويفحص البدائلَ الممنوعةَ صراحةً — لا يخترع حكمًا.
    """
    gpath = os.path.join(ROOT, "site", "data", "glossary.json")
    if not os.path.isfile(gpath):
        return
    terms = json.load(open(gpath, encoding="utf-8")).get("terms", [])
    assert terms, "المسرَدُ فارغ — عمِيَ الحارس [VA-06]"

    # الأسطحُ المفحوصة: كلُّ نصٍّ **نكتبه نحن** ويراه المستخدم. حزمةُ `language-pack-ar`
    # مستثناةٌ صراحةً: مورَّدةٌ من طرفٍ ثالثٍ ولا نملك صياغتَها — وتوحيدُها بندٌ آخر.
    # **مشيٌ متكرّرٌ لا مستوًى واحد.** الصيغةُ الأولى مشت على المستوى الأوّل وقبلت
    # `package.json` و`*.js` وحدَهما — فعمِيَت عن `media/*.md`، وهو **محتوى الجولة الذي
    # يقرؤه المبتدئ حرفًا حرفًا**. وفاتها انجرافٌ حقيقيٌّ فيه أحدثته الموجةُ نفسُها.
    SKIP_DIRS = {"node_modules", "bin", "data", ".vscode", "__pycache__"}
    targets = []
    ext_root = os.path.join(ROOT, "extensions")
    for name in sorted(os.listdir(ext_root)) if os.path.isdir(ext_root) else []:
        if name == "language-pack-ar":   # مورَّدةٌ من طرفٍ ثالث — لا نملك صياغتَها
            continue
        base = os.path.join(ext_root, name)
        if not os.path.isdir(base):
            continue
        for root, dirs, files in os.walk(base):
            dirs[:] = [d for d in dirs if d not in SKIP_DIRS]
            for f in sorted(files):
                if f.endswith(".test.js") or f == "README.md":
                    continue
                if f == "package.json" or f.endswith(".js") or f.endswith(".md"):
                    targets.append(os.path.join(root, f))
    assert targets, "لا أسطحَ نصٍّ لفحصها — عمِيَ الحارس [VA-06]"

    def _ui_text_only(path):
        """يعيد النصَّ **الذي يراه المستخدم** وحدَه — لا التعليقات.

        فحصُ التعليقات يُنتج ضجيجًا: «الخيارات» في شرحِ خياراتِ `Intl` ليست مصطلحَ واجهة،
        و«التصحيح» في تعليقٍ عن تصحيح خطأٍ برمجيّ ليست `Debug`. وحارسٌ يُنذِر على ما لا
        يراه المستخدمُ يُعلَّم تجاهُلُه — وهو العطبُ نفسُه الذي بُني `BS-01` كلُّه لتفاديه.
        """
        raw = _read(path)
        if path.endswith(".md"):
            return raw     # ماركداون الجولة نصٌّ يراه المستخدم كلُّه
        if path.endswith(".json"):
            # في المانيفست: القيمُ التي تُعرَض وحدَها (لا مفاتيحُ التعليق `_comment*`).
            try:
                data = json.loads(raw)
            except Exception:
                return raw
            shown, UI_KEYS = [], ("title", "shortTitle", "description",
                                  "markdownDescription", "displayName", "detail")
            def walk(node, key=None):
                if isinstance(node, dict):
                    for k, v in node.items():
                        if not str(k).startswith("_comment"):
                            walk(v, k)
                elif isinstance(node, list):
                    for v in node:
                        walk(v, key)
                elif isinstance(node, str) and key in UI_KEYS:
                    shown.append(node)
            walk(data)
            return "\n".join(shown)
        # في JS: تُجرَّد التعليقاتُ السطريّةُ والكتليّة، ويبقى ما بين علامات الاقتباس.
        no_block = re.sub(r"/\*.*?\*/", "\n", raw, flags=re.S)
        return "\n".join(re.sub(r"(^|[^:\"'\\])//.*$", r"\1", ln) for ln in no_block.splitlines())

    hits = []
    for path in targets:
        text = _ui_text_only(path)
        for t in terms:
            for bad in t.get("forbidden", []):
                # نبحث عن اللفظ الممنوع **محاطًا بحدود كلمة عربيّة**: «الإضافة» ممنوعةٌ
                # لـExtension، لكنّ «الإضافات» في سياقٍ آخرَ قد تكون كلمةً عاديّة. فنطلب
                # تطابقًا تامًّا للمقطع بين فواصلَ غيرِ حرفيّة.
                # حدُّ الكلمة: حرفٌ عربيٌّ أو لاتينيٌّ أو رقم. و**علاماتُ الترقيم العربيّة
                # مستثناة** (‏، ؛ ؟ …) رغم وقوعها في كتلة العربيّة — كانت تُقرأ حرفًا فيمرّ
                # لفظٌ ممنوعٌ يليه فاصلة: ثغرةٌ صامتةٌ في الحارس نفسِه.
                for m in re.finditer(re.escape(bad), text):
                    before = text[m.start() - 1] if m.start() else " "
                    after = text[m.end()] if m.end() < len(text) else " "
                    WORD = r"[\w\u0620-\u065F\u0660-\u0669\u066E-\u06D3\u06FA-\u06FF]"
                    if re.match(WORD, before) or re.match(WORD, after):
                        continue
                    line = text[:m.start()].count("\n") + 1
                    hits.append(f"{os.path.relpath(path, ROOT)}:{line} «{bad}» ⇐ المعتمَد «{t['ar']}»")
    assert not hits, (
        "ألفاظٌ ممنوعةٌ في نصوص المنتج (المسرَدُ يحكمها): \n       " + "\n       ".join(hits[:12])
        + ("\n       …" if len(hits) > 12 else "") + " [VA-06]")


@check("كتالوج الأيقونات الاتّجاهيّة [DR-06]: الكتالوج ↔ الورقة في الاتّجاهين")
def _directional_icon_catalog():
    """يحرس DR-06 — نقلُ قاعدةِ القلب من الأذهان إلى الشيفرة.

    كانت القواعدُ ٨ و٢٢ تقلب أيقوناتٍ مسمّاةً واحدةً واحدة، والقرارُ «تُقلَب / لا تُقلَب» موزَّعٌ
    في محدِّدات CSS — فكلُّ أيقونةٍ جديدةٍ رهنُ انتباهِ مَن كتبها. والحارسُ **ثنائيُّ الاتّجاه**
    عمدًا، لأنّ الخطأ ممكنٌ في الجهتين: أيقونةٌ اتّجاهيّةٌ تُنسى فلا تُقلَب، أو أخرى تُقلَب بلا
    مبرّر فيقلب `scaleX(-1)` معها أيَّ نصٍّ أو تدرُّجٍ داخلها.
    """
    cat_path = os.path.join(ROOT, "patches", "directional-icons.json")
    assert os.path.isfile(cat_path), (
        "كتالوجُ الأيقونات الاتّجاهيّة مفقود (patches/directional-icons.json) — تعود القاعدةُ "
        "إلى الأذهان [DR-06]")
    cat = json.load(open(cat_path, encoding="utf-8"))
    css = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))

    # كلُّ قواعد القلب في الورقة: (المحدِّدات، جسمُ القاعدة). القلبُ هو ما يعنينا هنا — لا
    # وجودُ الصنف: صنفٌ في `keep` قد تكون له قاعدةُ لونٍ أو حشوةٍ مشروعةٌ تمامًا.
    FLIP_PROPS = ("scalex(-1)", "matrix(-1", "rotate(180deg)", "rotatey(180deg)",
                  "scale(-1", "scalex( -1")
    flip_rules = []
    for m in re.finditer(r"\{([^{}]*)\}", css):
        body = m.group(1).lower().replace(" ", " ")
        if not any(p in body.replace(" ", "") for p in
                   (x.replace(" ", "") for x in FLIP_PROPS)):
            continue
        start = css.rfind("}", 0, m.start()) + 1
        flip_rules.append(css[start:m.start()])

    # (١) كلُّ ما في الكتالوج **مقلوبٌ فعلًا** — والحكمُ من قواعد القلب لا من ورودِ الصنف
    #     في أيّ مكان. الصيغةُ الأولى بنت `needle` ولم تستعمله، وفحصت أنّ الصنفَ يرد في
    #     الورقة والنطاقَ يرد فيها **منفصلَين** — فمدخلٌ لصنفٍ له قاعدةُ لونٍ فقط كان يمرّ.
    for e in cat.get("flip", []):
        cls, scope = e["class"], e.get("scope")
        assert e.get("why"), f"مدخلٌ بلا مبرّرٍ مكتوب: {cls} [DR-06]"
        cls_re = re.compile(r"\." + re.escape(cls) + r"(?![\w-])")
        assert any(cls_re.search(s_) and (not scope or scope in s_) for s_ in flip_rules), (
            f"‏«{cls}» في الكتالوج ولا **قاعدةَ قلبٍ** له في {M.CSS_PATCH}"
            + (f" بنطاق «{scope}»" if scope else "") +
            " — أيقونةٌ اتّجاهيّةٌ تشير عكسَ اتّجاه القراءة [DR-06]")

    # (٢) وكلُّ ما في `keep` **لا يُقلَب**: قلبُ صنفٍ عامٍّ يكسر ما لم يكن مكسورًا.
    for e in cat.get("keep", []):
        cls = e["class"]
        assert e.get("why"), f"مدخلُ استثناءٍ بلا مبرّرٍ مكتوب: {cls} [DR-06]"
        cls_re = re.compile(r"\." + re.escape(cls) + r"(?![\w-])")
        hit = next((s_ for s_ in flip_rules if cls_re.search(s_)), None)
        assert hit is None, (
            f"‏«{cls}» مُدرَجٌ في `keep` (لا يُقلَب) ومع ذلك يقع في قاعدة قلبٍ: "
            + hit.strip().replace("\n", " ")[:120] +
            " — إمّا انتقل قرارُه فيُنقَل في الكتالوج، وإمّا قلبٌ بلا مبرّر [DR-06]")

    # (٣) **الاتّجاهُ المعاكس:** كلُّ قاعدةِ قلبٍ في الورقة يذكرها الكتالوج. بلا هذا يبقى
    #     الكتالوجُ توثيقًا يتقادم بدل أن يكون مصدرَ حقيقة.
    known = {e["class"] for e in cat.get("flip", [])}
    for selectors in flip_rules:
        classes = set(re.findall(r"\.([a-zA-Z][\w-]*)", selectors))
        # أصنافُ النطاق (`monaco-workbench`، `command-center`) ليست أيقونات؛ يكفي أن يكون
        # **أحدُ** أصناف القاعدة مذكورًا في الكتالوج.
        assert classes & known, (
            "قاعدةُ قلبٍ بلا مدخلٍ في الكتالوج: "
            + selectors.strip().replace("\n", " ")[:120] + " [DR-06]")


@check("اتّجاه التسميات المحايدة [القاعدة 21]: تغطية الأهداف المرصودة + حصر أزرار الأيقونة")
def _bidi_neutrals():
    """يحرس القاعدة 21 — و**انحدارًا رصدناه حيًّا مرّة فلا يعود**.

    الخلاصة المُكلِفة: `unicode-bidi: plaintext` على `.button-link` نفسه (لا على ورقة نصّه)
    يجعل فقرة الزرّ كلَّها LTR فتنقلب الأيقونة من الحافّة القائدة إلى التابعة — أصلحنا النصّ
    وكسرنا التخطيط. فالقاعدة هنا شرطيّة لا مجرّد وجود:

      • الزرّ **ذو الأيقونة** يُستهدَف عبر ابنه النصّيّ فقط: `.button-link > span`.
      • الزرّ **بلا أيقونة** (نصُّه عقدةُ نصّ مباشرة، كـ«‎More...‎») يُستهدَف مباشرةً، لكن
        **مشروطًا بـ`:not(:has(.codicon))`** — فيسقط ذاتيًّا إن اكتسب أيقونة لاحقًا.

    ويمنع الفحص استهداف `.button-link` عاريًا (بلا `>` ولا `:not(`) — وهو الشكل المكسور نفسه.
    """
    css = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    # الأهداف التي رُصد عطبها بالقياس الحيّ — سقوط أيٍّ منها انحدارٌ مُثبَت لا احتمال.
    REQUIRED = (
        ".monaco-icon-label .label-name",          # أسماء الملفّات (وتبويبات المحرّر: tab-label
                                                   #  صنفٌ إضافيّ على ResourceLabel ⇒ يرثها)
        ".monaco-icon-label .label-description",   # المسار بجانب الاسم
        ".gettingStartedContainer .button-link > span",
        ".gettingStartedContainer .button-link:not(:has(.codicon))",
        ".part.statusbar .statusbar-item-label",    # اسم فرع Git واللواحق المحايدة
        ".activitybar .badge-content",             # شارة العدد «3K+» — رصدها المسح الشامل
        ".gettingStartedContainer .path.detail",   # مسارات «المفتوحة مؤخّرًا»
    )
    # جسم القاعدة الحاوية لـplaintext (نتحقّق أنّ الأهداف داخلها لا في مكان آخر من الورقة).
    idx = css.find("unicode-bidi: plaintext")
    assert idx >= 0, f"لا `unicode-bidi: plaintext` في {M.CSS_PATCH} — القاعدة 21 سقطت"
    for sel in REQUIRED:
        assert sel in css, (
            f"القاعدة 21 بلا الهدف «{sel}» — نصٌّ رُصد عطبه حيًّا يعود لوراثة اتّجاه الفقرة "
            f"RTL فتقفز محايداته الطرفيّة")

    # حصر أزرار الأيقونة: أيّ `.button-link` يتلقّى plaintext يجب أن يكون إمّا ورقةَ نصّ
    # (`> span`) وإمّا مشروطًا بغياب الأيقونة. الشكل العاري = الانحدار المرصود.
    for m in _all_positions(css, ".button-link"):
        tail = css[m + len(".button-link"):]
        nxt = tail[:2].strip()
        assert nxt.startswith(">") or nxt.startswith(":"), (
            "‏`.button-link` مستهدَف عاريًا في القاعدة 21 — هذا يقلب الأيقونة من الحافّة "
            "القائدة إلى التابعة (انحدار مرصود بلقطة). استعمل `> span` أو "
            "`:not(:has(.codicon))`")


@check("محايدات bidi في اللوحات والقوائم [24+25]: تغطية الأسطح + نطاق حقل الاقتراح")
def _bidi_panels():
    """يحرس القاعدة 24 — أسطحُ اللوحات التي لم تكن مقيسةً حين كُتبت القاعدة 21.

    مسحٌ عامّ حيّ (‏`bidiPanels` في الحزام) أعاد خمسة أسطح، وكلّ هدفٍ هنا مقيسٌ لا مُفترَض:
    اسمُ الامتداد `‎.ipynb Support‎` كان يُعرَض `‎ipynb Support.‎`؛ ووصفُه اللاتينيّ كان
    يُقَصّ من **بدايته**؛ ورسالةُ البحث كانت `‎results in 194 files … 9838‎` والعدد في آخرها.

    وفحصٌ ثانٍ يحرس **نطاق** حقل الاقتراح: `plaintext` على `.view-line` نفسها لا يغلب
    سمة `dir="rtl"` التي يبصمها Monaco (‏`viewLine.ts:181`) — قِسناه: تُحسَب ولا تفعل شيئًا.
    فالهدف الصحيح هو `<span>` الداخليّة. واستهدافُ `.view-line` عاريًا خطأٌ مزدوج: قاعدةٌ
    ميّتة، **و**اتّساعٌ يبتلع محرّر الشيفرة الرئيس (شأنُ `patch_editor_rtl.py`).
    """
    css = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    REQUIRED = (
        ".extension-list-item .name",                    # «.ipynb Support» ⇒ «ipynb Support.»
        ".extension-list-item .description",             # قُصَّ من بدايته لا نهايته
        ".suggest-input-container .view-line > span",    # «@builtin» ⇒ «builtin@»
        ".markers-panel .marker-message",                # «error [SYN001]: <source>:19:1»
        ".markers-panel .marker-line",                   # «[Ln 1, Col 1]»
        ".search-view .monaco-list-row a.match",         # سطر المطابقة المقتطَع من الطرفين
        ".search-view .messages .message",               # «329 results…» والعدد يقفز للآخر
        ".pane-header > .title",                         # عناوين الأجزاء مختلطة اللغة
        ".monaco-count-badge",                           # «83 Results» والعدد يقفز للآخر
        ".settings-editor .setting-item-category",       # «Editor:» والنقطتان تقفزان
        ".settings-editor .setting-item-description",    # وصفٌ لاتينيّ يُقَصّ من بدايته
        ".keybindings-editor .when-label",               # تعبير when: && و== وفواصل عليا
        ".keybindings-editor .when-label *",             # النصّ في ابنٍ يعزل بنفسه (مقيس)
        ".keybindings-editor .command-label",            # «Auto Fix...»
        ".pane-body .message-container > .message",      # «No extensions found.»
        # القاعدة 25 — قوائم السياق. أربعةُ بنودٍ من ثلاثة عشر انقلبت وتسعةٌ لم تتحرّك:
        # النقاطُ الثلاث في ذيل نصٍّ لاتينيّ تقفز إلى مقدّمته «‎New File...‎» ⇒ «‎...New File‎».
        ".monaco-menu .action-label",
        ".monaco-menu .action-label *",                  # النصّ في ابنٍ يعزل بنفسه
        ".monaco-menu .keybinding",                      # «Shift+Alt+R» في الصفّ نفسه
        # القاعدة 26 — الإشعارات (المركز والفقاعات معًا). شاهدٌ موجب مقيس: ذيلُ
        # «‎ESLint: unable to resolve configuration...‎» عند ‎198‎ ورأسُه عند ‎207‎ ⇒ النقاط
        # تسبق الرأس بصريًّا؛ وبعد الإصلاح ‎315‎ مقابل ‎95‎ ⇒ تتبعه.
        ".notification-list-item-message",
        ".notification-list-item-message *",             # الرسالة تُصيَّر Markdown في span
        ".notification-list-item-source",                # اسم الامتداد — لاتينيٌّ في صفٍّ عربيّ
        # القاعدة 27 — تلميح التبويب. مقيس: رأسُ المسار ‎C‎ عند ‎732‎ وذيلُه عند ‎685‎ ⇒
        # المسار **مقلوبٌ كلَّه**؛ وبعد الإصلاح ‎522‎ مقابل ‎1007‎.
        ".monaco-hover .hover-contents",
        ".monaco-hover .hover-contents *",
        # القاعدة 28 — رسالة الحالة الفارغة. مقيس: رأسُ الجملة عند 800 والنقطةُ عند 797
        # ⇒ النقطة في مقدّمة الجملة بصريًّا؛ وبعد الإصلاح 320 مقابل 612.
        ".message-box-container",
        ".message-box-container *",
        # القاعدة 29 — شريط العنوان: تسميةٌ محتواها اسمُ مساحة عمل أو **عنوانُ النافذة
        # كاملًا** أو **اسمُ الملفّ** (‏commandCenterControl.ts:216-234). قِسنا
        # اسمَ العيّنة السابقة (بامتدادٍ عربيّ): بلا القاعدة ينفصل الامتدادُ ويقفز قبل الجذع (899 مقابل 918).
        ".search-label",
        ".window-title",
        # القاعدة 30 — العطبُ المعاكس: نصٌّ **عربيّ** في حاوية **LTR** (ودجات المحرّر).
        # «‏3 من 146» تُقرأ «‏3 146 من» لأنّ الرقم بعد حرفٍ عربيّ يصير `AN` فيلتحق بمقطعه.
        ".find-widget .matchesCount",
        # القاعدة 31 — بقيّةُ ودجات الحاوية LTR، وقد فُتحت أخيرًا بمحفّزاتٍ مقيسة
        # (`Ctrl+.` و`F8`). عنوانُ إجراء الكود تنقلب جملتُه كاملةً فتُرمى التسميةُ
        # العربيّة إلى أقصى اليسار؛ وترويسةُ النظرة «‏1 مشكلة من 10» قاعدةُ W2 نفسها؛
        # ومتنُ المُشخِّص عليه `isolate` من المنبع — تعزل ولا تشتقّ اتّجاهًا.
        ".action-widget .monaco-list-row .title",
        ".zone-widget .peekview-title .dirname",
        ".zone-widget .descriptioncontainer .message div",
    )
    assert "unicode-bidi: plaintext" in css, (
        f"لا `unicode-bidi: plaintext` في {M.CSS_PATCH} — القاعدة 24 سقطت")
    # ⚠️ **الاحتواءُ النصّيُّ وحده حارسٌ كاذب.** كشفه اختبارُ نفيٍ للقاعدة 29: غيّرنا
    # ‏`.search-label` إلى `.search-labelXX` — وهو **صنفٌ غير موجود إطلاقًا** فالقاعدة
    # ميّتة — ومع ذلك أعاد الفحص ‎30/30‎، لأنّ الاسم المكسور يحوي الاسمَ الصحيح جزءًا منه.
    # نشترط أن يلي المُحدِّدَ **فاصلُ مُحدِّدات** (فاصلة أو مسافة أو `{`) لا حرفَ اسم.
    for sel in REQUIRED:
        ok = any(css[p + len(sel):p + len(sel) + 1] in (",", " ", "{", "\n", "\t", ":", ">")
                 for p in _all_positions(css, sel))
        assert ok, (
            f"القاعدة 24 بلا الهدف «{sel}» — سطحٌ رُصد عطبه حيًّا يعود لوراثة اتّجاه "
            f"الفقرة RTL فتقفز محايداته أو يُقَصّ نصُّه من الطرف الخطأ")

    # حصر النطاق: كلّ `.view-line` في الورقة يجب أن يكون داخل حقل الاقتراح **وبـ`> span`**.
    for m in _all_positions(css, ".view-line"):
        # **حدُّ النظر إلى الوراء هو المُحدِّد نفسه لا نافذةٌ بعدد أحرف.** كتبناه أوّلًا
        # بنافذة ‎90‎ حرفًا فسقط الفحص في اختبار النفي: مُحدِّدٌ عارٍ مضافٌ **بعد** الصحيح
        # يرى `.suggest-input-container` في **سطر جاره** فيمرّ. المُحدِّد يبدأ بعد آخر
        # فاصلة/قوس/سطر — فهذا هو المدى الصحيح.
        head = css[max((css.rfind(c, 0, m) for c in ",{}\n"), default=-1) + 1:m]
        tail = css[m + len(".view-line"):m + len(".view-line") + 8].strip()
        # **نطاقان مسموحان لا واحد — والثاني أُضيف بقياسٍ لا بتوسيعِ استثناء.**
        # ‏[SC-01] صندوقُ رسالة الالتزام محرّرُ Monaco **آخر** (‏`.scm-editor-container`)، وليس
        # محرّرَ الشيفرة الرئيس الذي جاء هذا الحصرُ ليحميه. وهو السطحُ الوحيدُ الذي لا تبلغه
        # إعداداتُنا (قائمةُ سماحٍ مغلقة، `scmInput.ts:310`)، فورقةُ الأنماط هي مخرجُه الوحيد
        # في طبقاتنا. وقِيس حيًّا (‏`tests/runtime/scm_input.live.mjs`) أنّ حقن
        # ‏`font-feature-settings` على `.view-line` **يغيّر القيمةَ المحسوبة فعلًا** — فليست
        # قاعدةً ميّتة، بخلاف حالة `plaintext` التي رُصدت في حقل الاقتراح.
        SCM_SCOPE = ".scm-editor-container" in head
        assert ".suggest-input-container" in head or SCM_SCOPE, (
            "‏`.view-line` مستهدَف خارج `.suggest-input-container` و`.scm-editor-container` — "
            "هذا يبتلع محرّر الشيفرة الرئيس، واتّجاه أسطره شأنُ رقعة المنبع [القاعدة 24]")
        # شرطُ `> span` **خاصٌّ بحالة الاتّجاه** لا قاعدةٌ عامّة: سببُه أنّ `plaintext` على
        # ‏`.view-line` لا تغلب سمةَ `dir="rtl"` التي يبصمها Monaco. والوراثةُ الطباعيّة
        # (‏`font-feature-settings`) تسري من العنصر إلى ذرّيّته بلا معارِض — فاشتراطُه هنا
        # كان سيمنع القاعدةَ الوحيدةَ التي **قِيس** أثرُها.
        assert SCM_SCOPE or tail.startswith(">"), (
            "‏`.view-line` مستهدَف عاريًا — عليها سمة `dir=\"rtl\"` من Monaco فلا تفعل "
            "`plaintext` شيئًا (مقيس). الهدف هو `> span` الداخليّة [القاعدة 24]")


def _all_positions(hay, needle):
    """كلّ مواضع `needle` في `hay` (لا أوّلها فقط) — القاعدة مكرّرة لكلّ منصّة."""
    out, i = [], hay.find(needle)
    while i != -1:
        out.append(i)
        i = hay.find(needle, i + 1)
    return out


# ───────── L0-8ب: تباين السمتين وتمايز لوحتهما (أرقام لا ذوق) ─────────
# عتبتان تحرسان قرارَي تصميمٍ سبق أن انكسرا صامتين، فصارا مُلزَمَين عدديًّا:
#   AA_MIN  — في lint_checks/_contrast.py مع حساب التباين، لأنّ L0-6 يقيس بهما أيضًا.
#   DE_MIN  — أدنى فارق ΔE76 مقبول بين فئتين دلاليّتين. اللوحة السابقة جعلت «مفتاح» و«رقم»
#             على بُعد 9.4 فقط (ذهبان متطابقان عمليًّا) و«نصّ» و«دالّة» على بُعد 11.6؛ عتبة 25
#             هي أدنى فارق يبقى مُدرَكًا على شاشة مكتبيّة مع تفاوت المعايرة.
DE_MIN = 25.0
# سمتا التباين العالي تُلزَمان بعتبة **AAA (‏1.4.6)** لا AA: من يختارهما يختارهما لحاجة بصريّة،
# فالوفاء بالحدّ الأدنى العامّ فيهما يُفرِغهما من معناهما. تُشتقّ العتبة من `type` في ملفّ السمة.
AAA_MIN = 7.0
HC_TYPES = ("hcDark", "hcLight")
# الفئات الدلاليّة الخمس التي يجب أن تتمايز. الرماديّات (تعليق/عامل/متغيّر) مستثناة عمدًا:
# هدوؤها مقصود، وتمايزها بالوظيفة والمَيْل (italic) لا باللون.
SEMANTIC_KINDS = ("keyword", "type", "function", "string", "number")


# ‏حسابُ التباين مشتركٌ مع L0-6 فيسكن مساعدًا [TST-04]؛ يبقى هنا ما يخصّ هذا القسم.
from lint_checks._contrast import AA_MIN, _contrast, _parse_hex, _srgb_to_lin, colors_of  # noqa: E402


def _lab(h):
    r, g, b = (_srgb_to_lin(c) for c in _parse_hex(h))
    # sRGB → XYZ (D65) → CIELAB، بمرجع أبيض D65.
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def _delta_e(c1, c2):
    """ΔE76 (إقليديّ في CIELAB) — كافٍ لحارس «هل اللونان متمايزان؟»؛ لا نحتاج دقّة CIEDE2000."""
    return sum((a - b) ** 2 for a, b in zip(_lab(c1), _lab(c2))) ** 0.5


def _upstream_round(x):
    """تقريبُ المنبع `Math.round` (‏fontInfo.ts:43): النصفُ إلى أعلى. و`round()` في بايثون
    تقريبٌ مصرفيٌّ إلى الزوجيّ: ‏‎1.9×15 = 28.5‎ يصير ‎28‎ هنا و‎29px‎ في المحرّر."""
    return int(x + 0.5)


@check("طباعة السطر [TY-02 · DR-05]: سطرُ الكود يتّسع للهمزة وسطرُ النثر للتشكيل + قفل مسار GPU")
def _line_height_and_gpu():
    """يحرس رقمين لكلٍّ منهما اشتقاقٌ مكتوب، لا ذوقٌ ولا نسخٌ يدويّ.

    **‏`editor.lineHeight`** مشتقٌّ من مدى الحبر العربيّ المقيس، ويُقرأ من المصدر
    الواحد `tests/dx/arabic_ink.measured.json` لا من رقمٍ منسوخٍ هنا. والرقمُ السابق
    ‎1.798em‎ كان خطأً في الأساس: قِيس من كونتورات الرسوم منفردةً (‏«أ» U+0623 عند
    ‎+1.265‎ وتنوينُ الكسر U+064D عند ‎−0.533‎) فلم يركّب علامةً على قاعدةٍ قطّ، وGPOS
    يرفعها فوق ذلك. والمقيسُ حيًّا ‎2.683em‎. وافتراضُ المنبع ‎1.35‎ (ويندوز/لينكس) دونه
    بمرّتين. فالحدُّ **محسوبٌ لا مختار**.

    **وله أرضيّتان لسطحين** (‏`_two_floors` في ملفّ القياس): الجذرُ للكود، وأرضيّتُه
    العربيّةُ بلا تشكيل (‏`plainInkEm` ‏‎1.867em‎: قمّةُ «أ» وذيلُ «ع»)؛ وكتلُ اللغات التي
    تمنح `rtl` للنثر، وأرضيّتُها التشكيلُ المركَّب. كان ‎2.8‎ للجذر كلِّه، فصار سطرُ الكود
    ‎42px‎ وعمودُ الأرقام يتّسع معه، لحالةٍ نادرةٍ في الكود.

    والحارسُ **ذو حدّين**: أرضيّةٌ تمنع القصّ، وسقفٌ يمنع الاتّجاهَ الآخر. حارسٌ أُحاديٌّ
    يدفع الرقمَ صعودًا بلا ثمنٍ مرئيّ، وكلُّ زيادةٍ فوق الحاجة أسطرٌ تخرج من الشاشة.

    **‏`experimentalGpuAcceleration`** يُقفَل على `off`: طبقةُ GPU المنبعيّة بلا أيّ معالجة
    اتّجاه، والحمايةُ اليومَ ظرفيّةٌ («مطفأٌ افتراضيًّا في المنبع») لا بنيويّة. ويومَ يقلب
    المنبعُ الافتراضَ يسقط اتّجاهُ المحرّر **في مزامنةٍ روتينيّةٍ بلا سطر خطأٍ واحد**.
    """
    ink = json.load(open(os.path.join(ROOT, "tests", "dx", "arabic_ink.measured.json"),
                        encoding="utf-8"))
    MIN_LINE_HEIGHT = ink["composedInkEm"]   # أرضيّةُ النثر المقيسة — تحتها اقتطاعٌ للتشكيل
    MIN_CODE_LINE_HEIGHT = ink["plainInkEm"]  # أرضيّةُ الكود: عربيّةٌ بلا تشكيل، بهمزاتها
    MAX_INK_HEADROOM = 1.10  # السقف: ‎10٪‎ فوق الحاجة المقيسة، فلا يُشترى الأمانُ بأسطر
    # التقريبُ تقريبُ المنبع لا تقريبُ بايثون — والحالتان اللتان يفترقان عندهما:
    assert (_upstream_round(28.5), _upstream_round(20.5)) == (29, 21), (
        "‏`_upstream_round` لا يقرّب النصفَ إلى أعلى كـ`Math.round` (‏fontInfo.ts:43) — فيحكم "
        "الحارسُ على ‎1.9×15‎ بـ‎28px‎ والمحرّرُ يرسم ‎29px‎ [TY-02]")
    # والأرضيّتان مقيستان بالبكسل: الـem المكتوبُ يطابق حاصلَ القياس لا يُعدَّل باليد.
    for em_key, px, size, where in (
            ("plainInkEm", ink["_plain_measurement"]["plainInkPx"],
             ink["_plain_measurement"]["atFontSizePx"], "_plain_measurement"),
            ("composedInkEm", ink["_measurement"]["composedInkPx"],
             ink["_measurement"]["atFontSizePx"], "_measurement")):
        assert round(px / size, 3) == ink[em_key], (
            f"‏`{em_key}` = {ink[em_key]} لا يطابق قياسَه في `{where}`: {px}px ÷ {size} = "
            f"{round(px / size, 3)} — الأرضيّةُ تُقاس ولا تُكتب باليد [TY-02]")
    MAX_EM_VALUE = 8         # المنبع يقرأ ما دونها مضاعِفَ em (fontInfo.ts:37)
    FONT_SIZES = range(10, 21)  # مدى أحجام الخطّ العمليّ الذي يجب أن تصمد فيه القيمة
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get(
        "configurationDefaults", {})

    def bounded(lh, floor, where):
        """قيمةٌ واحدةٌ بين أرضيّتها وسقفها في كلّ حجمٍ عمليّ، **بعد** تقريب المنبع."""
        assert isinstance(lh, (int, float)), (
            f"لا `editor.lineHeight` في {where} — يُورَث افتراضُ المنبع ‎1.35‎ (ويندوز/لينكس) "
            f"فتتداخل قمّةُ الهمزة نفسُها مع السطر فوقها [TY-02]")
        assert lh < MAX_EM_VALUE, (
            f"‏`editor.lineHeight` = {lh} في {where} ‏≥ {MAX_EM_VALUE} فيُقرأ **بكسلات** لا "
            f"مضاعِفَ em (fontInfo.ts:37) — فلا يتبع حجمَ خطّ المستخدم [TY-02]")
        # **الفحصُ بعد التقريب لا قبله.** المنبع يفعل `Math.round(lineHeight)` (fontInfo.ts:43)،
        # فقيمةٌ تساوي الأرضيّةَ بالضبط تنكسر عند أحجامٍ بعينها. والمطلوبُ قيمةٌ تصمد **في كلّ
        # حجمٍ عمليّ** — وهذا سببُ ‎2.8‎ للنثر و‎2.0‎ للكود دون الأرضيّتين نفسَيهما.
        broken = [s for s in FONT_SIZES if _upstream_round(lh * s) / s < floor]
        assert not broken, (
            f"‏`editor.lineHeight` = {lh} في {where} ينكسر بعد تقريب المنبع عند أحجام {broken} "
            f"— ‏`Math.round(lh×size)/size` ينزل دون الأرضيّة المشتقّة {floor} فيتداخل الحبرُ "
            f"مع السطر المجاور (أعلاه ‎+1.265em‎ عند «أ») [TY-02]")
        over = [s for s in FONT_SIZES if _upstream_round(lh * s) / s > floor * MAX_INK_HEADROOM]
        assert not over, (
            f"‏`editor.lineHeight` = {lh} في {where} يتجاوز الحاجةَ المقيسة {floor}em بأكثرَ من "
            f"‏{round((MAX_INK_HEADROOM - 1) * 100)}٪ عند أحجام {over} — الأمانُ من التداخل يُشترى "
            f"هنا بأسطرٍ تخرج من الشاشة. الحارسُ ذو حدّين قصدًا: لولا السقفُ لَما مَنَعَ شيئًا "
            f"إلّا في اتّجاهٍ واحد [TY-02]")

    # **الجذرُ للكود**، وأرضيّتُه العربيّةُ بلا تشكيل: كان ‎2.8‎ للجذر كلِّه فدُفع ثمنُ
    # التشكيل المتطرّف (‏«أٌإٍ») في كلّ سطرٍ من كلّ ملفّ: 42px للسطر، ضعفُ افتراض المنبع.
    lh = defaults.get("editor.lineHeight")
    bounded(lh, MIN_CODE_LINE_HEIGHT, "الجذر (الكود)")
    # **والنثرُ مشتقٌّ لا مسرود**: كلُّ كتلة لغةٍ تمنح `rtl` [DR-02] مضمونُها عربيٌّ بطبعه،
    # فتحمل أرضيّةَ التشكيل المركَّب. كتلةٌ جديدةٌ بـ`rtl` بلا ارتفاعٍ ترث الجذرَ فيُرسِبها هذا.
    prose = {k: v for k, v in defaults.items()
             if k.startswith("[") and isinstance(v, dict) and v.get("editor.textDirection") == "rtl"}
    assert prose, "لا كتلةَ لغةٍ بـ`rtl` — فلا سطحَ نثرٍ يحمل أرضيّةَ التشكيل [TY-02 · DR-02]"
    for lang, block in prose.items():
        bounded(block.get("editor.lineHeight"), MIN_LINE_HEIGHT, f"{lang} (نثر)")
    # **وكتلةُ لغةِ كودٍ تضبط ارتفاعَها** تحمل أرضيّةَ الكود على الأقلّ: تخفيفُ كثافة لغةٍ
    # في الافتراضات انحدارٌ صامتٌ لا يمرّ على الجذر. بلا سقف: كودٌ مشكولٌ بطبعه (لغةٌ
    # عربيّةُ المفردات مثلًا) قد يُعطى قيمةَ النثر عمدًا.
    for lang, block in defaults.items():
        if (lang.startswith("[") and isinstance(block, dict) and lang not in prose
                and "editor.lineHeight" in block):
            clh = block["editor.lineHeight"]
            low = [s for s in FONT_SIZES
                   if not isinstance(clh, (int, float)) or clh >= MAX_EM_VALUE
                   or _upstream_round(clh * s) / s < MIN_CODE_LINE_HEIGHT]
            assert not low, (
                f"‏`editor.lineHeight` = {clh!r} في {lang} (كود) ينكسر عند أحجام {low} — دون "
                f"أرضيّة الكود المقيسة {MIN_CODE_LINE_HEIGHT} فتتداخل قمّةُ الهمزة مع السطر فوقها [TY-02]")
    # الاشتقاقُ موثَّقٌ **بجانب القيمة وبمحتواه** لا بذكرِ رمزٍ: رقمٌ بلا سندٍ يصير ذوقًا
    # بعد ستّة أشهر، وتوكيدٌ يقنع بورودِ «TY-02» في أيّ مكانٍ لا يفحص شيئًا.
    note = str(defaults.get("_comment_line_height", ""))
    prose_lh = {str(b.get("editor.lineHeight")) for b in prose.values()}
    missing_note = [t for t in ("TY-02", str(MIN_LINE_HEIGHT), str(MIN_CODE_LINE_HEIGHT), str(lh),
                                *sorted(prose_lh), "1.265", "1.35")
                    if t not in note]
    assert not missing_note, (
        "‏`_comment_line_height` لا يحمل الاشتقاقَ كاملًا (ينقصه: " + " · ".join(missing_note) +
        ") — الرقمُ بلا سندِه يصير ذوقًا [TY-02]")

    # **الاشتقاقُ يسري على كلّ سطحٍ يعرض عربيّةً بالوجه نفسِه، لا على المحرّر وحدَه.**
    # الطرفيّةُ افتراضُها المنبعيّ ‎1‎ (نصفُ ما يحتاجه الحبر) — فسطرٌ ضيّقٌ فيها يقصّ
    # العربيّةَ في مخرجات البرامج.
    tlh = defaults.get("terminal.integrated.lineHeight")
    assert isinstance(tlh, (int, float)) and tlh >= MIN_LINE_HEIGHT, (
        f"‏`terminal.integrated.lineHeight` = {tlh!r} دون الأرضيّة المشتقّة {MIN_LINE_HEIGHT} "
        f"— يُقصّ التشكيلُ في مخرجات الطرفيّة [TY-02]")

    gpu = defaults.get("editor.experimentalGpuAcceleration")
    assert gpu == "off", (
        f"‏`editor.experimentalGpuAcceleration` = {gpu!r} (متوقَّع 'off') — طبقةُ GPU "
        f"المنبعيّة بلا معالجة اتّجاه، ويومَ يقلب المنبعُ الافتراضَ يسقط الاتّجاهُ صامتًا [DR-05]")
    # واسمُ المفتاح مُتحقَّقٌ منه في **اللقطة المتعقَّبة** لا في `.upstream/` — تلك مُتجاهَلةٌ
    # في git وغائبةٌ عن CI، فالتحقّقُ عبرها كان يُتخطّى صامتًا حيث يلزم أكثرَ ما يلزم.
    snap = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "editor", "common",
                        "config", "editorOptions.ts")
    assert os.path.isfile(snap), (
        "لقطةُ `editorOptions.ts` مفقودة — لا سبيلَ للتحقّق من اسم مفتاح GPU [DR-05]")
    assert "experimentalGpuAcceleration" in _read(snap), (
        "‏`experimentalGpuAcceleration` غيرُ موجودٍ في لقطة `editorOptions.ts` — أُعيدت "
        "تسميتُه في المنبع، فإعدادُنا صار بلا أثر [DR-05]")


@check("حجم الخطّ [VA-04]: مربوطٌ بحصيلة قياسٍ ملتزَمة، لا برقمٍ منسوخٍ في تعليق")
def _font_size_measured():
    """يحرس `editor.fontSize` — **وقد كان آخرَ رقمٍ في الطباعة بلا قياس**.

    ## الحارسُ يقرأ القياسَ، لا يصدّق التعليق
    ‏`tests/dx/arabic_legibility.measured.json` حصيلةٌ **مولَّدةٌ** من كونتورات الوجه
    (‏`arabic_legibility.py --json`). والحارسُ يشتقّ منها حدودَه. ونسخةٌ أولى منه كانت
    تطابق سلاسلَ نصّيّةً في التعليق (`"0.135"`) — أي **ترضى بنسخِ الرقم لا بصحّته**.

    ## والحدُّ الأدنى ليس أرضيّةَ الوضوح
    أرضيّةُ الوضوح المقيسة ‎12px‎، و**افتراضُ المنبع ‎14‎ يعلوها** — فحدٌّ عندها لا يمنع
    شيئًا، ويجعل الرجوعَ إلى ‎14‎ (وهو الانحدارُ الوحيدُ المحتمَل) يمرّ بلا اعتراض. فالحدُّ
    الأدنى هنا **‎15‎**: القرارُ المتّخَذُ بعد القياس. ومن أراد خفضَه يغيّر الحارسَ معه —
    وهذا هو المقصود: أن يكون التغييرُ قرارًا لا انزلاقًا.

    ## والحدُّ الأعلى مقيس
    ‏`14 ÷ bandRatio` = معادلةُ ارتفاع الحبر اللاتينيّ الكاملة. وفوقها كلفةُ أعمدةٍ بلا
    مقابلٍ بصريّ — وتقدُّمُ الوجه ‎0.70em‎ يجعل كلَّ بكسلٍ أغلى ممّا يبدو.
    """
    UPSTREAM_DEFAULT = 14      # افتراضُ المنبع على ويندوز/لينكس — نقطةُ الانطلاق لا الهدف
    DECIDED_SIZE = 15          # القرارُ بعد القياس (‏[قرارات الطباعة §٤])
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return
    measured_path = os.path.join(ROOT, "tests", "dx", "arabic_legibility.measured.json")
    assert os.path.isfile(measured_path), (
        "حصيلةُ القياس `tests/dx/arabic_legibility.measured.json` مفقودة — "
        "والقرارُ يستند إليها [VA-04]")
    m = json.load(open(measured_path, encoding="utf-8"))
    for key in ("solidEm", "bandRatio", "floorLegiblePx", "sha256", "unitsPerEm"):
        assert key in m, f"حصيلةُ القياس بلا «{key}» — أُنتِجت بنسخةٍ أقدم من الأداة [VA-04]"

    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get(
        "configurationDefaults", {})
    size = defaults.get("editor.fontSize")
    assert isinstance(size, (int, float)), (
        "لا `editor.fontSize` افتراضيّ — يُورَث افتراضُ المنبع ‎14‎ الموضوعُ لِـ`x-height` "
        f"لاتينيّ، ونطاقُ الجسم العربيّ في الوجه المحزوم أقصرُ منه (النسبة {m['bandRatio']}) [VA-04]")
    max_size = round(UPSTREAM_DEFAULT / m["bandRatio"])
    assert DECIDED_SIZE <= size <= max_size, (
        f"‏`editor.fontSize` = {size} خارج النطاق [{DECIDED_SIZE}, {max_size}] — الحدُّ "
        f"الأدنى هو القرارُ المتّخَذ بعد القياس (والرجوعُ دونه رجوعٌ إلى افتراض المنبع "
        f"{UPSTREAM_DEFAULT} الذي قِيس عجزُه)، والأعلى `{UPSTREAM_DEFAULT} ÷ "
        f"{m['bandRatio']}` = معادلةُ ارتفاع الحبر اللاتينيّ الكاملة [VA-04]")
    # وأرضيّةُ الوضوح المقيسة لا تُخرَق مهما تغيّر القرار.
    assert size >= m["floorLegiblePx"], (
        f"‏`editor.fontSize` = {size} دون أرضيّة الوضوح المقيسة {m['floorLegiblePx']}px — "
        f"الفارقُ المميِّزُ ({m['solidEm']}em) ينزل تحت ‎1.5px‎ فتلتبس عائلاتُ الرسم [VA-04]")
    # وارتفاعُ السطر يجب أن يصمد **عند هذا الحجم بالذات** بعد تقريب المنبع.
    ink = json.load(open(os.path.join(ROOT, "tests", "dx", "arabic_ink.measured.json"),
                         encoding="utf-8"))
    for lh, floor, where in ((defaults.get("editor.lineHeight"), ink["plainInkEm"], "الكود"),
                             ((defaults.get("[plaintext]") or {}).get("editor.lineHeight"),
                              ink["composedInkEm"], "النثر")):
        assert isinstance(lh, (int, float)), (
            f"لا `editor.lineHeight` لِـ{where} — فلا يُفحص صمودُه عند هذا الحجم [TY-02]")
        assert _upstream_round(lh * size) / size >= floor, (
            f"‏`lineHeight`={lh} ({where}) مع `fontSize`={size} يعطي "
            f"{_upstream_round(lh * size) / size:.3f}em بعد تقريب المنبع — دون الأرضيّة {floor} [TY-02]")
    # **الطرفيّةُ تتبع**: حجّةُ VA-04 خاصّيّةُ **وجهٍ** لا خاصّيّةُ محرّر، والوجهُ نفسُه
    # مضبوطٌ للطرفيّة. فتركُها على ‎14‎ يجعل المخرجاتِ العربيّةَ أصغرَ ممّا قِيس أنّه كافٍ.
    tsize = defaults.get("terminal.integrated.fontSize")
    assert tsize == size, (
        f"‏`terminal.integrated.fontSize` = {tsize!r} ≠ `editor.fontSize` = {size} — "
        f"عجزُ ارتفاع الحبر خاصّيّةُ وجهٍ لا خاصّيّةُ محرّر، والوجهُ واحدٌ في السطحين [VA-04]")
    # والسندُ **مربوطٌ بالحصيلة لا منسوخًا**: أرقامُ التعليق تُقارَن بالمقيس.
    note = str(defaults.get("_comment_font_size", ""))
    for key in ("solidEm", "bandRatio"):
        val = str(m[key])
        assert val in note, (
            f"‏`_comment_font_size` لا يذكر «{key}» = {val} كما قِيس — "
            f"السندُ الذي يخالف حصيلتَه سندٌ يكذب [VA-04]")
    assert "VA-04" in note and "arabic_legibility" in note, (
        "‏`_comment_font_size` بلا إحالةٍ إلى البند والأداة [VA-04]")
    # والقياسُ نفسُه موجودٌ وقابلٌ لإعادة التشغيل، **وحصيلتُه منسوبةٌ إلى وجهٍ بعينه**.
    assert os.path.isfile(os.path.join(ROOT, "tests", "dx", "arabic_legibility.py")), (
        "‏`tests/dx/arabic_legibility.py` مفقود — والسندُ يحيل إليه [VA-04]")
    assert len(m["sha256"]) == 64, (
        "بصمةُ الوجه المقيس ناقصة — رقمٌ بلا وجهٍ يُنسَب إليه رقمٌ معلَّق [VA-04]")


@check("اتّجاه المحرّر [DR-02]: الافتراضُ ltr ⇐ rtl تُمنَح صراحةً للغات المضمون العربيّ")
def _editor_direction_defaults_to_ltr():
    """يحرس **شكلَ** الإعداد لا محتواه: الافتراضُ يفشل نحو الأمان لا نحو الخطأ.

    كان هذا الحارسُ نفسُه يفحص قائمةَ استثناءٍ من فرضٍ عالميٍّ `rtl` — ‏سبعةَ أسماءٍ من
    ثمانيةَ عشر — و**كان أخضرَ فوق ‎٥٣‎ لغةً مشحونةً تُصيَّر يمينًا بلا حرفٍ عربيٍّ واحد**
    (‏rust · go · java · csharp · sql · lua · ruby · php · swift · dart · ini · diff · latex
    وسائرُها). وكان فيه أخضرانِ كاذبانِ فوق ذلك: `!= "rtl": return` يجعل **حذفَ المفتاح**
    يُخضِره فراغًا، ويجعل `"auto"` تمرّ صامتة — و`auto` تحت واجهةٍ عربيّةٍ **هي rtl حرفًا**
    (‏`editorOptions.ts`: `isRtlLanguage(platform.language)`)، أي أنّ أخطرَ قيمةٍ ممكنةٍ كانت
    تُنتج العطبَ نفسَه بلا صوت. والمشروعُ يعرف ذلك ومكتوبٌ عنده: `scm_input.live.mjs` يستثني
    تجربةَ `rtl ⇄ auto` لهذا السبب بالذات.

    فالحارسُ اليوم **توكيدٌ لا شرط**: لا `return` مبكرًا إلّا شاهدُ تفعيلٍ موجَب (وجودُ
    القشرة)، وخمسةُ توكيداتٍ تمسك الشكلَ كلَّه — لا أسماءً في قائمةٍ تطول.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    assert os.path.isfile(shell), (
        "قشرةُ محراب مفقودة — ولا حارسَ بلا محروس [DR-02]")
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get(
        "configurationDefaults", {})

    # (١) المفتاحُ موجودٌ في الجذر. غيابُه ليس «لا رأيَ لنا» بل تسليمٌ لافتراض المنبع —
    #     وهو ما كان الحارسُ القديم يقبله صامتًا.
    assert "editor.textDirection" in defaults, (
        "‏`editor.textDirection` غائبٌ عن جذر `configurationDefaults` — "
        "والصمتُ هنا تسليمٌ لافتراضِ المنبع لا حيادٌ [DR-02]")

    # (٢) وقيمتُه `ltr` **توكيدًا**. و`auto` مرفوضةٌ بالاسم: منطقُها المكتوب يتبع لغةَ
    #     الواجهة لا المستند، فتردّ rtl في محرابٍ عربيٍّ أيًّا كان الملفّ.
    root = defaults["editor.textDirection"]
    assert root == "ltr", (
        f"‏جذرُ `editor.textDirection` = {root!r} والمطلوب 'ltr'. "
        "و'auto' ليست مَخرجًا: هي تتبع لغةَ الواجهة (isRtlLanguage(platform.language)) "
        "فتساوي 'rtl' في واجهةٍ عربيّة — وهي أخطرُ من rtl لأنّها تبدو حيادًا [DR-02]")

    # (٣) و`rtl` تُمنَح صراحةً — قائمةٌ **مغلقةٌ** لسطوحِ المضمون العربيّ في هذا المشروع.
    RTL_CONTENT = ("markdown", "plaintext", "git-commit", "git-rebase", "scminput")
    missing = [lang for lang in RTL_CONTENT
               if (defaults.get(f"[{lang}]") or {}).get("editor.textDirection") != "rtl"]
    assert not missing, (
        "لغاتُ المضمون العربيّ بلا `rtl` بنطاق لغة: " + " · ".join(missing) +
        " — قلبُ الافتراض بلا منحٍ صريحٍ يسلب العربيّةَ اتّجاهَها [DR-02]")

    # (٤) ولا يعود الاتّجاهُ الجانبيُّ ينمو استثناءاتٍ من جديد: كلُّ كتلةٍ تحمل
    #     `editor.textDirection` يجب أن تكون من القائمة المغلقة وبقيمة `rtl`.
    strays = sorted(
        k[1:-1] for k, v in defaults.items()
        if k.startswith("[") and k.endswith("]") and isinstance(v, dict)
        and "editor.textDirection" in v
        and (k[1:-1] not in RTL_CONTENT or v["editor.textDirection"] != "rtl"))
    assert not strays, (
        "كتلُ اتّجاهٍ خارج القائمة المغلقة: " + " · ".join(strays) +
        " — القائمةُ لا تطول باسمٍ بعد اسم، وذاك هو العطبُ الذي قُلِب الافتراضُ لأجله [DR-02]")

    # (٥) وكلُّ اسمٍ في القائمة **معرِّفُ لغةٍ مشحونٌ فعلًا** — فالكتلةُ المطبعيّةُ ميّتةٌ
    #     بلا أثرٍ ومَن يكتبها يصدّق أنّها تعمل. يُقرأ المشحونُ من امتدادات المنبع،
    #     ويُضاف المضمَّنان في النواة بعد إثباتِ وجودِهما في المصدر لا بالثقة.
    up = os.path.join(ROOT, ".upstream", "vscode")
    ext_dir = _upstream("vscode/extensions", "معرِّفاتُ اللغات المشحونة لقائمة rtl [DR-02](٥)")
    if ext_dir:
        shipped = set()
        # **ومن مصدرَين لا مصدرٍ واحد.** كان المسحُ يقرأ امتداداتِ المنبع وحدَها، ولغةُ
        # امتدادٍ من امتداداتنا نحن لا تظهر هناك إلّا بعد أن ينسخه البناء إلى
        # شجرة المنبع. فالحارسُ كان يقيس **حالةَ بناءٍ سابق** لا حقيقةَ الشحن: يحمرّ على
        # شجرةٍ نظيفةٍ أو أثناء بناءٍ يجري، ويخضرّ لأنّ بناءً قديمًا خلّف نسخةً — والاثنان
        # لا علاقةَ لهما بصحّة القائمة. وامتداداتُ محرابٍ **مشحونةٌ بالتعريف**: تُقرأ من
        # مصدرها في المستودع. (رُصد عند ترقية المنبع إلى 1.126، على شجرةٍ أُعيد ضبطُها.)
        for base in (ext_dir, os.path.join(ROOT, "extensions")):
            if not os.path.isdir(base):
                continue
            for name in os.listdir(base):
                pkg = os.path.join(base, name, "package.json")
                if not os.path.isfile(pkg):
                    continue
                try:
                    data = json.load(open(pkg, encoding="utf-8"))
                except (ValueError, OSError):
                    continue
                for lang in (data.get("contributes") or {}).get("languages") or []:
                    if lang.get("id"):
                        shipped.add(lang["id"])
        builtins = {
            "plaintext": os.path.join(
                up, "src", "vs", "editor", "common", "languages", "modesRegistry.ts"),
            "scminput": os.path.join(
                up, "src", "vs", "workbench", "contrib", "scm", "browser", "scmInput.ts"),
        }
        for lang, src in builtins.items():
            if os.path.isfile(src) and f"'{lang}'" in open(src, encoding="utf-8").read():
                shipped.add(lang)
        assert shipped, "لم يُقرأ معرِّفُ لغةٍ واحدٍ من المنبع — الفحصُ نفسُه معطوب [DR-02]"
        ghosts = [lang for lang in RTL_CONTENT if lang not in shipped]
        assert not ghosts, (
            "أسماءٌ في قائمة rtl ليست معرِّفاتِ لغةٍ مشحونة: " + " · ".join(ghosts) +
            " — كتلةٌ ميّتةٌ تُقرأ عاملةً [DR-02]")

    # (٦) والاقترانُ الذي بدونه يصير القلبُ انحدارًا: الصناديقُ البسيطة «ودجاتٌ» تقرأ
    #     الجذرَ مباشرةً، فلولا `overrideIdentifier` لسلبها قلبُ الجذرِ اتّجاهَها —
    #     صندوقُ الالتزام أوّلَها [SC-01]. الشاهدُ في الرقعة نفسِها.
    patch = os.path.join(ROOT, "patches", "core", "030-simple-editor-rtl-input.patch")
    assert os.path.isfile(patch), "رقعةُ ٠٣٠ مفقودة — قلبُ الافتراض بلا `overrideIdentifier` يسلب صندوقَ الالتزام اتّجاهَه [SC-01 · DR-02]"
    body = open(patch, encoding="utf-8").read()
    reads = [ln for ln in body.splitlines()
             if ln.startswith("+") and "'editor.textDirection'" in ln]
    assert reads, (
        "رقعةُ ٠٣٠ لا تقرأ `editor.textDirection` للصناديق البسيطة [SC-01 · DR-02]")
    assert all("overrideIdentifier" in ln for ln in reads), (
        "‏`getSimpleEditorOptions` يقرأ `editor.textDirection` بلا `overrideIdentifier` — "
        "فيسري الجذرُ (ltr) وتُهمَل تجاوزاتُ اللغة، ويصير قلبُ الافتراض سَلبًا "
        "لصندوق الالتزام ولحقل الدردشة [SC-01 · DR-02]")
    # وارتفاعُ السطر يُقرأ بالمعرِّف نفسِه [TY-02]: الجذرُ ‎2.0‎ للكود وكتلةُ `[scminput]` ‎2.8‎،
    # فقراءةٌ بلا معرِّفٍ (رقعةٌ أُعيد توليدُها عند مزامنة المنبع) تُنزل الصندوقَ إلى قيمة الكود.
    lh_reads = [ln for ln in body.splitlines()
                if ln.startswith("+") and "getValue<number>('editor.lineHeight'" in ln]
    assert lh_reads and all("overrideIdentifier: 'scminput'" in ln for ln in lh_reads), (
        "رقعةُ ٠٣٠ تقرأ `editor.lineHeight` لصندوق الالتزام بلا `overrideIdentifier: 'scminput'` — "
        "فيأخذ الصندوقُ قيمةَ الكود ‎2.0‎ لا قيمةَ النثر ‎2.8‎ ويتداخل تشكيلُ رسالة الالتزام [SC-01 · TY-02]")
    assert "getSimpleEditorOptions(this.configurationService, 'scminput')" in body, (
        "صندوقُ الالتزام لا يمرّر معرِّفَه — فكتلةُ `[scminput]` ميّتةٌ بلا أثر "
        "[SC-01 · DR-02]")


@check("روابط لوح الحالة [DR-01]: كلّ رابط نسبيّ في milestones.md يحلّ إلى ملفٍّ موجود")
def _milestones_links_resolve():
    """لوحُ الحالة الوحيدُ لا يجوز أن يحيل إلى معدوم.

    وحّدنا المصادرَ في `milestones.md` ثمّ صار أوّلَ ما يقرؤه القادمُ الجديد — فرابطٌ ميّتٌ
    فيه أسوأُ من تناقضٍ في ثلاثة ملفّات: التناقضُ يُكتشَف، والرابطُ الميّتُ يُقرأ إهمالًا.
    """
    path = os.path.join(ROOT, "docs", "milestones.md")
    if not os.path.isfile(path):
        return
    base = os.path.dirname(path)
    dead = []
    for target in re.findall(r"\]\(([^)#]+?)(?:#[^)]*)?\)", _read(path)):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        resolved = os.path.normpath(os.path.join(base, urllib.parse.unquote(target)))
        if not os.path.exists(resolved):
            dead.append(target)
    assert not dead, (
        "روابطُ نسبيّةٌ ميّتةٌ في لوح الحالة الوحيد: " + " · ".join(dead) + " [DR-01]")


@check("جردُ الاتّجاه: كلُّ مرقِّع `patch_*_rtl.py` مذكورٌ فيه — لا مرقِّعَ بلا سطرٍ يبرّره")
def _rtl_inventory_names_every_patcher():
    """‏**اتّجاهٌ واحدٌ عمدًا**: مرقِّعٌ موجودٌ وغيرُ مذكور ⇒ فشل.

    والعكسُ لا يُفرَض: الجردُ **يذكر ما زال** أيضًا (‏`editor_rtl` صار رقعةَ نواةٍ
    `.patch`)، وذكرُ التاريخِ صدقٌ لا انجراف. فما يُمسَك هنا هو الصمتُ لا الزيادة.

    والعطبُ المقيسُ الذي وُلد منه هذا الفحص: جدولُ المقاييس كان يسرد سبعةَ أسماءٍ فيها
    `editor_rtl` (‏**غيرُ موجود**) وليس فيها `welcome_rtl` (‏**موجود**) — فالمجموعُ يصادف
    أن يبقى ‎7‎ والقائمةُ خاطئةٌ في عنصرين. مجموعٌ صحيحٌ فوق قائمةٍ كاذبة.
    """
    inv = os.path.join(ROOT, "docs", "rtl", "rtl-inventory.md")
    if not os.path.isfile(inv):
        return
    text = _read(inv)
    names = sorted(f[len("patch_"):-len(".py")] for f in os.listdir(BUILD)
                   if f.startswith("patch_") and f.endswith("_rtl.py"))
    assert names, "لا مرقِّعَ اتّجاهٍ واحدًا في build/ — الفحصُ يحرس العدم."
    # الاستشهادُ بالشولتين المائلتين لا بالورود الحرّ: «welcome_rtl_شيء» يحوي الاسمَ
    # حرفيًّا ولا يستشهد به، فمطابقةُ المتنِ الحرّ تمرّ على تسميةٍ منجرفة.
    missing = [n for n in names if ("`" + n + "`") not in text]
    assert not missing, (
        "مرقِّعاتُ اتّجاهٍ مشحونةٌ ولا يذكرها جردُ الاتّجاه: " + " · ".join(missing)
        + " — والجردُ هو دليلُ إغلاق م٣، فما لا يُذكَر فيه لا يُراجَع عند الدمج.")


@check("سجلُّ المُصابات ملفٌّ لكلّ حارس، مرتَّبٌ بلا تكرار، ولا ملفَّ قديمًا [TST-05]")
def _mutants_registry_contract():
    """‏`tests/meta/mutants/`: عقدُه كاملًا في `tests/meta/mutants_spec.py`. يُقاس هنا باسمه لا في فحصٍ
    آخرَ يقرأ السجلّ: ملفٌّ غيرُ مرتَّبٍ كان يحمرّ تحت «صدق لوح الحالة» فيُضلّ من يقرأ الخرج."""
    try:
        spec = _mutants_spec().load(ROOT)
    except _mutants_spec().SpecError as e:
        raise AssertionError(str(e)) from None
    assert len(spec["mutants"]) >= 1000, (
        f"سجلُّ المُصابات {len(spec['mutants'])} مُصابًا وحسب — يُقرأ غيرُ ما يُظنّ [TST-05]")


@check("صدقُ لوح الحالة [DR-01]: معرّفُ مُصابٍ يُذكَر موجود · وحكمٌ سلبيٌّ مذكورٌ يقرؤه حارس")
def _milestones_claims_are_anchored():
    """‏**لا يقرأ هذا الفحصُ نثرًا ولا يحكم على 🟡 و⏳.**

    الحالاتُ نفسُها (🟢/🟡/⏳/⛔) حكمٌ بشريٌّ لا يُقاس، وفحصٌ يحاول تكذيبَها بتحليل
    جملٍ عربيّةٍ يبطل عند أوّل إعادة صياغة — وتنفيذُه الرخيصُ يقتضي **قائمةً ثانيةً
    مكتوبةً بيدنا**، أي لوحَ حالةٍ ثانيًا ينجرف. وذاك عينُ ما يمنعه [DR-01].

    فيُحرَس **ما يقبل الإرساء** وحدَه — رابطان ثنائيّا الاتّجاه:

      ‏(١) كلُّ معرّفِ مُصابٍ يذكره اللوحُ موجودٌ في سجلّ المُصابات (‏`tests/meta/mutants/`). اللوحُ يسمّي
          حرّاسًا «شُوهدوا وهم يحمرّون»؛ ومعرّفٌ يُعاد تسميتُه أو يُحذَف يُبقي على اللوح
          **دعوى مشاهدةٍ لا شاهدَ لها**.
      ‏(٢) كلُّ ملفِّ حكمٍ **سلبيٍّ** في `docs/` يُذكَر في اللوح، **ويقرؤه حارسٌ حيٌّ** في
          `tests/`. الإغلاقُ السلبيُّ قرارُ «لا يُشحَن هذا»، وقرارٌ بلا حارسٍ يُنقَض
          بيدٍ حسنةِ النيّة بعد ستّة أشهر ولا شيءَ يصرخ. والنموذجُ: حارسٌ في `tests/`
          يقرأ وجودَ ملفّ الحكم، فرفعُ الحكم يبدأ بحذفه.

    وشاهدُ التفعيل قبل التأكيدات: **وُجِد ما يُفحَص أصلًا**.
    """
    board_path = os.path.join(ROOT, "docs", "milestones.md")
    board = _read(board_path)
    try:
        known = {m["id"] for m in _mutants_spec().load(ROOT, check_order=False)["mutants"]}
    except _mutants_spec().SpecError:
        raise AssertionError("سجلُّ المُصابات لا يُقرأ — سببُه في فحص [TST-05] أعلاه") from None

    # ‏(١) معرّفاتُ المُصابات — تُلتقَط من الشولات المائلة، فلا نصَّ حرًّا يُخمَّن.
    quoted = set(re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+){2,})`", board))
    cited = {q for q in quoted if q in known or q.replace("-", "_") in known}
    # مرشَّحٌ يشبه معرّفَ مُصابٍ ولا يوجد: إمّا مُصابٌ أُعيدت تسميتُه، وإمّا **اسمُ ملفّ**
    # (بادئةُ ملفِّ حكمٍ مثلًا). فيُستثنى ما يقابله أو يُبادِئ اسمَ ملفٍّ في الشجرة.
    SKIP = {".git", "node_modules", ".upstream", "__pycache__", ".toolchain", "public"}
    stems = set()
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]  # التقليمُ في المكان: بلا هذا يُمسَح `.upstream`
        stems.update(os.path.splitext(f)[0] for f in files)
    ghosts = sorted(q for q in quoted - cited
                    if "." not in q
                    and not any(st == q or st.startswith(q) for st in stems)
                    and any(q.startswith(pre) for pre in {i.split("-")[0] for i in known}))
    assert not ghosts, (
        "معرّفاتُ مُصاباتٍ يذكرها لوحُ الحالة ولا وجودَ لها في سجلّ المُصابات: "
        + " · ".join(ghosts) + " — دعوى «شوهد وهو يحمرّ» بلا شاهد [DR-01].")
    assert cited, (
        "لا معرّفَ مُصابٍ واحدًا في لوح الحالة — إمّا زال جدولُ الحرّاس، وإمّا تغيّرت "
        "صياغتُه فصار هذا التأكيدُ أخضرَ على العدم.")

    # ‏(٢) أحكامُ الإغلاق السلبيّ: تُعرَف من عنوان الملفّ نفسِه لا من قائمةٍ عندنا.
    judgments = []
    for name in sorted(os.listdir(os.path.join(ROOT, "docs"))):
        if not name.endswith(".md"):
            continue
        head = _read(os.path.join(ROOT, "docs", name)).splitlines()[0]
        if re.search(r"مُغلَق\S*\s+سلب", head):
            judgments.append(name)
    # لا حدَّ أدنى لعددها: الحكمان اللذان كانا هنا خصّا اللغةَ المدمجةَ وأُزيلا معها
    # (2026-11-22). وشاهدُ التفعيل في (١) أعلاه، فالفحصُ لا يقيس العدمَ بغيابهما.
    unlinked = [n for n in judgments if n not in board and urllib.parse.quote(n) not in board]
    assert not unlinked, (
        "أحكامٌ سلبيّةٌ لا يذكرها لوحُ الحالة الوحيد: " + " · ".join(unlinked)
        + " — قرارُ «لا يُشحَن» غيرُ مرئيٍّ لمن يقرأ اللوح [DR-01].")
    unguarded = []
    for n in judgments:
        seen = False
        for base, _dirs, files in os.walk(os.path.join(ROOT, "tests")):
            if "node_modules" in base or "__pycache__" in base:
                continue
            for f in files:
                if f.endswith((".py", ".mjs", ".js", ".json", ".sh")) and n in _read(os.path.join(base, f)):
                    seen = True
                    break
            if seen:
                break
        if not seen:
            unguarded.append(n)
    assert not unguarded, (
        "أحكامٌ سلبيّةٌ **لا يقرؤها حارسٌ واحد**: " + " · ".join(unguarded)
        + " — «لا يُشحَن هذا» بلا حارسٍ يُنقَض بيدٍ حسنةِ النيّة ولا شيءَ يصرخ. "
        "اكتب حارسًا في tests/ يذكر اسمَ ملفّ الحكم ويفشل حين يُشحَن ما مُنِع.")


@check("سمتا محراب: تباين AA لكلّ رمز + تمايز اللوحة (ΔE) + اشتقاق القشرة من اللوحة")
def _theme_contrast():
    ext = os.path.join(ROOT, "extensions", "mihrab-themes")
    if not os.path.isdir(ext):
        return  # لا إضافة سمات في هذا الفرع — تخطٍّ
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    for t in pkg.get("contributes", {}).get("themes", []):
        tp = os.path.join(ext, *t["path"].lstrip("./").split("/"))
        td = json.load(open(tp, encoding="utf-8"))
        label = td.get("name", t["path"])
        bg = td["colors"]["editor.background"]
        # العتبة تتبع نوع السمة: AAA لعاليتَي التباين، AA لغيرهما.
        is_hc = td.get("type") in HC_TYPES
        thr, thr_name = (AAA_MIN, "WCAG AAA") if is_hc else (AA_MIN, "WCAG AA")

        # (1) تباين — كلّ لون رمزٍ نحويّ ودلاليّ على خلفيّة محرّره الفعليّة.
        def _assert_aa(color, what, thr=thr, thr_name=thr_name):
            ratio = _contrast(color, bg)
            assert ratio >= thr, (
                f"[{label}] {what} = {color} على {bg} تباينه {ratio:.2f}:1 < {thr}:1 "
                f"({thr_name}) — أغمِق/فتِّح اللون في gen_themes.py")

        for rule in td["tokenColors"]:
            fg = rule.get("settings", {}).get("foreground")
            if fg:
                _assert_aa(fg, f"نطاق نحويّ «{rule.get('name')}»")
        for kind, val in td.get("semanticTokenColors", {}).items():
            fg = val.get("foreground") if isinstance(val, dict) else val
            if fg:
                _assert_aa(fg, f"رمز دلاليّ «{kind}»")

        # (2) تمايز اللوحة — الفئات الخمس الدلاليّة متباعدة ΔE76 ≥ DE_MIN، وإلّا انهارت
        #     اللوحة إلى كتل متشابهة وضاع معنى التلوين (الانحدار الذي أوقعته لوحة سابقة).
        sem = td.get("semanticTokenColors", {})
        present = {k: sem[k] for k in SEMANTIC_KINDS if isinstance(sem.get(k), str)}
        assert len(present) == len(SEMANTIC_KINDS), (
            f"[{label}] فئات دلاليّة مفقودة من semanticTokenColors: "
            f"{sorted(set(SEMANTIC_KINDS) - set(present))}")
        kinds = sorted(present)
        for i, a in enumerate(kinds):
            for b in kinds[i + 1:]:
                d = _delta_e(present[a], present[b])
                assert d >= DE_MIN, (
                    f"[{label}] «{a}» ({present[a]}) و«{b}» ({present[b]}) متقاربان: "
                    f"ΔE76={d:.1f} < {DE_MIN} — لونان لا يُميَّزان أثناء القراءة؛ "
                    f"باعِد بينهما في gen_themes.py")

        # (3) اشتقاق القشرة من اللوحة — الذهب/الأزرق في عناصر بيئة العمل يجب أن يساويا
        #     نبرتَي «مفتاح»/«نوع» حرفيًّا. تُمسَك بذلك القشرةُ التي تتخلّف عن إعادة تلوين
        #     اللوحة (انجراف حدث فعلًا: بقي #785006/#0B626E من لوحة سابقة بعد تبديلها).
        colors = td["colors"]
        # (2ب) سمة تباين عالٍ بلا `contrastBorder` ليست عالية التباين فعلًا: VS Code يرسم
        #      الحدود حول العناصر انطلاقًا منه؛ بدونه تعود القشرة تعتمد فروق خلفيّة خافتة.
        if is_hc:
            for req in ("contrastBorder", "contrastActiveBorder"):
                assert colors_of(td).get(req), (
                    f"[{label}] سمة عالية التباين بلا «{req}» — لن تُرسَم الحدود "
                    f"فتفقد السمة سبب وجودها")

        for ui_key, kind in (("list.highlightForeground", "keyword"),
                             ("progressBar.background", "keyword"),
                             ("textLink.foreground", "type")):
            if ui_key in colors and kind in present:
                assert colors[ui_key].lower() == present[kind].lower(), (
                    f"[{label}] {ui_key} = {colors[ui_key]} ≠ لون «{kind}» ({present[kind]}) — "
                    f"القشرة منجرفة عن اللوحة؛ اشتقّها في gen_themes.py")


# ───────────── L0-9: سمة أيقونات محراب ← lint_checks/icon_theme.py (يُستورَد هنا ليبقى ترتيبُ الفحوص) ─────────────
from lint_checks import icon_theme  # noqa: E402,F401


# ───────────── L0-7: أصول الهوية البصريّة (أيقونة التطبيق) ─────────────
# قراءةٌ بنيويّةٌ للأصول النقطيّة **بلا Pillow**: L0 يعمل في CI بلا اعتماديّات. ومطابقةُ البكسلات
# لناتج المولِّد في tests/brand/check_icons.py (يحتاج Pillow).
def _ico_frames(path):
    """[(المقاس، 'png'|'bmp')] من دليل ICO، بعد التحقّق من أنّ كلّ إطارٍ داخل حدود الملفّ
    (ملفٌّ مبتورٌ ترويستُه سليمة كان يمرّ بفحص «00 00 01 00 وأكبر من 2000 بايت»)."""
    import struct
    with open(path, "rb") as f:
        data = f.read()
    assert data[:4] == b"\x00\x00\x01\x00", f"ترويسة ICO غير صالحة: {path}"
    n = struct.unpack("<H", data[4:6])[0]
    out = []
    name = os.path.basename(path)
    for i in range(n):
        e = data[6 + 16 * i:22 + 16 * i]
        w = e[0] or 256
        planes, dir_bpp, size, off = struct.unpack("<HHII", e[4:16])
        assert planes == 1 and dir_bpp == 32, f"{name}: دليلُ الإطار {w} يقول planes={planes} bpp={dir_bpp}"
        assert off + size <= len(data), f"{name}: إطار {w} خارج حدود الملفّ (مبتور؟)"
        blob = data[off:off + size]
        if blob[:8] == b"\x89PNG\r\n\x1a\n":
            out.append((w, "png"))
            continue
        hw, hh, bpp = struct.unpack("<iiH", blob[4:12] + blob[14:16])[:3] if len(blob) >= 16 else (0, 0, 0)
        assert hw == w and hh == 2 * w and bpp == 32, f"{name}: إطار {w} ليس BMP بعمق 32 (‏{hw}×{hh}@{bpp})"
        # الصورةُ ثمّ قناعُ AND (سطرٌ محشوٌّ إلى 4 بايتات لكلّ صفّ)، وبتُّ القناع 1 حيث الشفافيّةُ تامّة
        # فقط — قناعٌ غائبٌ أو معكوس يرسم الإطارَ مربّعًا أسود عند من يقرأ القناعَ لا الألفا.
        stride = ((w + 31) // 32) * 4
        assert size == 40 + w * w * 4 + stride * w, \
            f"{name}: إطار {w} بحجم {size} والمتوقَّع {40 + w * w * 4 + stride * w} (صورة + قناع AND)"
        pix, mask = blob[40:40 + w * w * 4], blob[40 + w * w * 4:]
        for y in range(w):
            for x in range(w):
                transparent = pix[(y * w + x) * 4 + 3] == 0
                bit = (mask[y * stride + x // 8] >> (7 - x % 8)) & 1
                assert bit == transparent, f"{name}: قناعُ AND في الإطار {w} لا يطابق الألفا عند ({x},{w - 1 - y})"
        out.append((w, "bmp"))
    return out


def _check_ico(path):
    """إطاراتُ ICO كلُّها بمقاساتها، وبصيغة المنبع: الـ256 بـPNG وما دونه BMP."""
    frames = _ico_frames(path)
    got = sorted(w for w, _f in frames)
    assert got == sorted(B.BRANDING_ICO_SIZES), \
        f"{os.path.basename(path)}: إطارات {got} والمتوقَّع {list(B.BRANDING_ICO_SIZES)}"
    for w, fmt in frames:
        assert fmt == ("png" if w == 256 else "bmp"), \
            f"{os.path.basename(path)}: إطار {w} بصيغة {fmt} (المنبع: 256 PNG وما دونه BMP)"


def _icns_blocks(data):
    """[(النوع، العرض، الارتفاع)] من كتل PNG في ‎.icns‎ — بلا Pillow (CI لا يثبّتها لـL0)."""
    import struct
    assert data[:4] == b"icns", "ليست ‎.icns‎ (لا توقيع icns)"
    assert struct.unpack(">I", data[4:8])[0] == len(data), "طولُ ‎.icns‎ في ترويسته لا يطابق الملفّ"
    out, i = [], 8
    while i < len(data):
        typ, n = data[i:i + 4].decode("latin1"), struct.unpack(">I", data[i + 4:i + 8])[0]
        assert n >= 8 and i + n <= len(data), f"كتلةُ {typ} خارج حدود الملفّ (مبتور؟)"
        png = data[i + 8:i + n]
        assert png[:8] == b"\x89PNG\r\n\x1a\n" and png[12:16] == b"IHDR", f"كتلةُ {typ} ليست PNG"
        out.append((typ,) + struct.unpack(">II", png[16:24]))
        i += n
    return out


def _icns_errors(data, types=None):
    """كتلُ ‎.icns‎ = ‏types (افتراضًا BRANDING_ICNS_TYPES): كلُّ نوعٍ مرّةً بمقاسه المربّع، ولا نوعَ غيرها."""
    import struct
    try:
        got = _icns_blocks(data)
    except (AssertionError, struct.error) as e:    # ‏struct.error: بقيّةٌ أقصر من ترويسة كتلة
        return [str(e) or type(e).__name__]
    want = dict(types or B.BRANDING_ICNS_TYPES)
    errs = [f"كتلةُ {t} بمقاس {w}×{h} والمطلوب {want[t]}×{want[t]}" for t, w, h in got
            if t in want and (w, h) != (want[t], want[t])]
    types = [t for t, _w, _h in got]
    if sorted(types) != sorted(want):
        errs.append(f"الكتل {sorted(types)} والمطلوب {sorted(want)} (BRANDING_ICNS_TYPES/DOC_TYPES)")
    return errs


def _png_size(path):
    import struct
    with open(path, "rb") as f:
        head = f.read(24)
    assert head[:8] == b"\x89PNG\r\n\x1a\n" and head[12:16] == b"IHDR", f"{path} ليست PNG"
    return struct.unpack(">II", head[16:24])


def _check_xpm(path):
    """بنيةُ XPM كاملة: الترويسة (عرض، ارتفاع، ألوان، رموز لكلّ بكسل)، وجدولُ ألوانٍ بعددها
    ورموزٍ فريدة، وصفوفٌ بعدد الارتفاع وطولُ كلٍّ منها العرضُ × الرموز، ولا رمزَ مجهول."""
    import re
    rows = re.findall(r'"([^"]*)"', _read(path))
    w, h, nc, cpp = map(int, rows[0].split())
    table = rows[1:1 + nc]
    assert len(table) == nc, f"{path}: جدول الألوان {len(table)} والترويسة تقول {nc}"
    codes = [r[:cpp] for r in table]
    assert len(set(codes)) == nc, f"{path}: رموز ألوانٍ مكرّرة"
    pix = rows[1 + nc:]
    assert len(pix) == h, f"{path}: {len(pix)} صفًّا والترويسة تقول {h}"
    known = set(codes)
    for y, r in enumerate(pix):
        assert len(r) == w * cpp, f"{path}: الصفّ {y} بطول {len(r)} والمتوقَّع {w * cpp}"
        assert {r[i:i + cpp] for i in range(0, len(r), cpp)} <= known, f"{path}: رمزٌ مجهول في الصفّ {y}"
    return w, h


@check("أصول resources/win32 (أيقونة التطبيق والمستند وبلاطات ابدأ) موجودة وسليمة البنية")
def _branding_assets():
    # كلّ أصل معلَن موجود وسليمُ البنية (دليلُ ICO كاملًا، ومقاسُ PNG) — دون اعتماد PIL في CI.
    for src in {s for s, _t in B.BRANDING_ASSETS}:
        p = os.path.join(ROOT, src)
        assert os.path.isfile(p), f"أصل هوية مفقود: {src} (شغّل assets/branding/gen_ico.py)"
        if src.endswith(".ico"):
            _check_ico(p)
        elif src.endswith(".png"):
            assert src in B.BRANDING_PNG_SIZES, f"{src}: أضِف مقاسَه إلى BRANDING_PNG_SIZES (assets/branding/manifest.py)"
            px = B.BRANDING_PNG_SIZES[src]
            assert _png_size(p) == (px, px), f"{src}: مقاسه {_png_size(p)} لا {px}×{px}"
    # وربطُها بالحقن سطرًا سطرًا: _branding_inject_table.


@check("أصول SVG للأسطح (رأس التطبيق + خلفية المحرّر): موجودة وسليمة وتحمل مِجَسّ محراب")
def _branding_svg_assets():
    import xml.dom.minidom
    q = chr(34)
    for src, dest in B.BRANDING_SVG_ASSETS:
        ap = os.path.join(ROOT, src)
        assert os.path.isfile(ap), f"أصل SVG مفقود: {src}"
        body = _read(ap)
        xml.dom.minidom.parseString(body.encode("utf-8"))  # يرفع عند XML غير سليم
        # مِجَسّ ASCII في **مصدر** الأصل يميّز شعار محراب عن أصل VSCodium. (svgo يجرّده في الحزمة ⇒
        # تحقّق المخرَج بتوقيع لونيّ في L2 _surface_svgs لا بهذا المِجَسّ.)
        assert ("id=" + q + "mihrab-arch" + q) in body, f"{src} لا يحمل مِجَسّ mihrab-arch (ليس شعار محراب؟)"
    # وربطُها بالحقن سطرًا سطرًا: _branding_inject_table.


@check("أصول مساحة sessions: موجودة وسليمة وتحمل قوسَ محراب")
def _branding_sessions_assets():
    import xml.dom.minidom
    q = chr(34)
    for src, _dest in B.BRANDING_SESSIONS_ASSETS:
        ap = os.path.join(ROOT, src)
        assert os.path.isfile(ap), f"أصل sessions مفقود: {src}"
        body = _read(ap)
        if src.endswith(".svg"):
            xml.dom.minidom.parseString(body.encode("utf-8"))
            assert ("id=" + q + "mihrab-arch" + q) in body, f"{src} بلا مِجَسّ mihrab-arch"
        else:  # vscodeLogoPath.ts: مسار محراب المطموس لا مسار VSCodium
            assert "M14 88" in body, f"{src} لا يحمل مسار قوس محراب (M14 88)"
            assert "M65.566" not in body, f"{src} ما زال يحمل مسار شعار VSCodium (M65.566)"
    # وربطُها بالحقن سطرًا سطرًا (وقاتلًا): _branding_inject_table.


@check("مزامنةُ التطوير (‏dev_sync.py) تكتب كلَّ وجهةٍ يحقنها البناء ببايتات مصدرها (فحصٌ سلوكيّ على شجرةٍ وهميّة)")
def _dev_sync_assets():
    # المعاينةُ الحيّة تكتب ما يحقنه البناء، فلا تفترق عنه. المتوقَّعُ هنا من BRANDING_INJECT وBRANDING_STAGE
    # مباشرةً، لا من ‏asset_pairs، فتحويرُ الدالّة أو استبدالُها في sync_assets يُرى.
    import importlib.util
    import io
    import contextlib
    import tempfile
    saved_path, saved_dwb = list(sys.path), sys.dont_write_bytecode
    sys.dont_write_bytecode = True
    try:
        spec = importlib.util.spec_from_file_location("_mihrab_dev_sync", os.path.join(BUILD, "dev_sync.py"))
        DS = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(DS)
    finally:
        sys.path[:] = saved_path
        sys.dont_write_bytecode = saved_dwb
    src_of = {}
    for src, name in B.BRANDING_STAGE:
        src_of.setdefault(name, src)
    want = {d: src_of[n] for n, d, _f in B.BRANDING_INJECT}
    tmp = tempfile.mkdtemp()
    try:
        for d in want:
            p = os.path.join(tmp, *d.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(b"UPSTREAM-VSCODIUM")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            DS.sync_assets(tmp)
        bad = []
        for d, src in sorted(want.items()):
            with open(os.path.join(ROOT, *src.split("/")), "rb") as f1, open(os.path.join(tmp, *d.split("/")), "rb") as f2:
                if f1.read() != f2.read():
                    bad.append(d)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    assert not bad, (f"dev_sync.py لا يكتب {len(bad)} من {len(want)} وجهةً يحقنها البناء: {bad[:6]} — "
                     "المعاينةُ تعرض أصلَ المنبع (‏sync_assets ← asset_pairs ← BRANDING_INJECT)")


# مَن يقرأ وجهاتِ الحقن في المنبع: (وجهةُ الحقن، ملفٌّ تحت ‎.upstream/vscode‎، أنماطٌ يجب أن تبقى فيه). وجهةٌ لا
# يقرؤها أحدٌ بعد ترقية ⇒ الحقنُ أخضرُ والشعارُ الظاهرُ آتٍ من مكانٍ آخر (كصفحة Microsoft: ‏media/ فيها لا يُقرأ).
# ولكلّ وجهةٍ في جدولَي sessions والمصادقة صفٌّ هنا أو سببٌ في _INJECT_NO_READER (يفرضه _inject_reader_errors).
_SM = "src/vs/sessions/browser/media/"
_GH = "extensions/github-authentication/media/"
_INJECT_CONSUMERS = (
    (_SM + "sessions-logo-light.svg", "src/vs/sessions/browser/parts/mobile/mobileChatShell.css",
     (r"url\('\.\./\.\./media/sessions-logo-light\.svg'\)",)),
    (_SM + "sessions-logo-dark.svg", "src/vs/sessions/browser/parts/mobile/mobileChatShell.css",
     (r"url\('\.\./\.\./media/sessions-logo-dark\.svg'\)",)),
    (_SM + "sessions-logo-light.svg", "src/vs/sessions/contrib/policyBlocked/browser/media/sessionsPolicyBlocked.css",
     (r"url\('(\.\./)+browser/media/sessions-logo-light\.svg'\)",)),
    (_SM + "sessions-logo-dark.svg", "src/vs/sessions/contrib/policyBlocked/browser/media/sessionsPolicyBlocked.css",
     (r"url\('(\.\./)+browser/media/sessions-logo-dark\.svg'\)",)),
    # نافذةُ الوكلاء الصوتيّة (‏agentsVoiceWindowService.ts) تطلبه بمساره في المصدر، والحزمةُ لا تشحنه هناك (عطبُ
    # منبع: صورتُها مكسورةٌ في الحزمة)، فلا تُعدّ قارئًا هنا ولا يقيسها L2.
    (_SM + "sessions-icon.svg", "src/vs/workbench/contrib/chat/electron-browser/agentSessions/media/openInAgents.css",
     (r"url\('(\.\./)+sessions/browser/media/sessions-icon\.svg'\)",)),
    (_SM + "vscode-icon.svg", "src/vs/sessions/browser/media/openInVSCode.css", (r"url\('\./vscode-icon\.svg'\)",)),
    ("src/vs/sessions/contrib/aquarium/browser/vscodeLogoPath.ts", "src/vs/sessions/contrib/aquarium/browser/fish.ts",
     (r"import \{ VSCODE_LOGO_PATH \} from '\./vscodeLogoPath\.js';",)),
    (_GH + "code-icon.svg", "extensions/github-authentication/media/index.html", (r'<img src="code-icon\.svg"',)),
    # ‏flows يخدم ‎media/‎ بخادم الحلقة، و‏authServer يخدم ما تحته بمساره (فيصل ‎/favicon.ico‎ الذي يطلبه المتصفّح
    # من تلقاء نفسه، و‎code-icon.svg‎ الذي تطلبه الصفحة).
    (_GH + "favicon.ico", "extensions/github-authentication/src/flows.ts",
     (r"new LoopbackAuthServer\(path\.join\(__dirname, '\.\./media'\)",)),
    (_GH + "favicon.ico", "extensions/github-authentication/src/node/authServer.ts",
     (r"sendFile\(res, path\.join\(serveRoot, reqUrl\.pathname\.substring\(1\)\)\)",)),
    (_GH + "code-icon.svg", "extensions/github-authentication/src/node/authServer.ts",
     (r"sendFile\(res, path\.join\(serveRoot, reqUrl\.pathname\.substring\(1\)\)\)",)),
)
# وجهاتٌ تُحقن ولا قارئَ لها في المنبع، بسببها. (‏build/next/resources.ts يشحن ‎contrib/chat/browser/media/*.svg‎،
# ولا يذكرهما CSS ولا شيفرة: نحقنهما كي لا يُشحن أصلٌ بعلامة VS Code إن عاد إليهما قارئ.)
_INJECT_NO_READER = {
    "src/vs/sessions/contrib/chat/browser/media/letterpress-sessions-dark.svg": "يُشحن ولا يقرؤه شيءٌ في المنبع",
    "src/vs/sessions/contrib/chat/browser/media/letterpress-sessions-light.svg": "يُشحن ولا يقرؤه شيءٌ في المنبع",
}


def _inject_reader_errors(dests, consumers, no_reader):
    """كلُّ وجهةٍ في ‎`dests`‎ لها قارئٌ في ‎`consumers`‎ أو سببٌ في ‎`no_reader`‎، لا الاثنان، ولا صفَّ لوجهةٍ لا تُحقن.
    جداولُ لا M، فتُختبر ذاتيًّا. (‏L0 بلا ‎.upstream‎: وجهةٌ جديدةٌ بلا قارئٍ مسجَّل تُرى في الفحص السريع.)"""
    have = {d for d, _r, _p in consumers}
    errs = []
    none_ = sorted(set(dests) - have - set(no_reader))
    if none_:
        errs.append(f"وجهاتُ حقنٍ بلا قارئٍ في _INJECT_CONSUMERS ولا سببٍ في _INJECT_NO_READER: {none_} — أضِف "
                    "الملفَّ الذي يقرؤها في المنبع ونمطَه (tests/static/lint_patchers.py)")
    both = sorted(have & set(no_reader))
    if both:
        errs.append(f"وجهاتٌ لها قارئٌ وسببُ «لا قارئ» معًا: {both} — احذف أحدَهما: صفَّ القارئ من _INJECT_CONSUMERS "
                    "أو السببَ من _INJECT_NO_READER")
    stray = sorted((have | set(no_reader)) - set(dests))
    if stray:
        errs.append(f"صفوفُ قارئٍ لوجهاتٍ لا تُحقن: {stray} — أُزيلت من BRANDING_INJECT؟ فاحذف صفَّها هنا")
    return errs


def _reader_dests():
    return [d for _s, d in list(B.BRANDING_SESSIONS_ASSETS) + list(B.BRANDING_AUTH_ASSETS)]


@check("لكلّ وجهة حقنٍ في sessions والمصادقة قارئٌ مسجَّلٌ في المنبع (أو سببٌ معلَن)، والمساعدُ يعضّ")
def _inject_readers_declared():
    errs = _inject_reader_errors(_reader_dests(), _INJECT_CONSUMERS, _INJECT_NO_READER)
    assert not errs, " · ".join(errs)
    d0 = _INJECT_CONSUMERS[0][0]
    for label, cons, nr, frag in (
            ("وجهةٌ بلا قارئ", [c for c in _INJECT_CONSUMERS if c[0] != d0], _INJECT_NO_READER, "بلا قارئٍ"),
            ("قارئٌ وسببٌ معًا", _INJECT_CONSUMERS, {**_INJECT_NO_READER, d0: "x"}, "معًا"),
            ("صفٌّ لوجهةٍ لا تُحقن", list(_INJECT_CONSUMERS) + [(_SM + "x.svg", "a.css", ("x",))],
             _INJECT_NO_READER, "لا تُحقن")):
        e = _inject_reader_errors(_reader_dests(), cons, nr)
        assert any(frag in x for x in e), f"_inject_reader_errors لا يعضّ على «{label}» ({e[:2]})"


def _upstream_head(vs):
    """(مجموعةُ ملفّات HEAD، قارئُ نصِّ ملفٍّ من HEAD) في ‎.upstream/vscode‎ — **من المنبع لا من القرص**: L0 في CI
    يجري بعد build.sh، و‏`cp -f` الحقنِ يُنشئ الوجهةَ إن بقي مجلّدُها ولو حذفها المنبع. ومستودعٌ بلا git ⇒ القرص."""
    import subprocess
    r = subprocess.run(["git", "-C", vs, "ls-tree", "-r", "--name-only", "HEAD"], capture_output=True)
    if r.returncode != 0:
        files = {os.path.relpath(os.path.join(dp, f), vs).replace(os.sep, "/")
                 for dp, _d, fs in os.walk(vs) for f in fs} if os.path.isdir(vs) else set()
        return files, (lambda rel: _read(os.path.join(vs, *rel.split("/"))))
    files = set(r.stdout.decode("utf-8", "replace").splitlines())

    def show(rel):
        return subprocess.run(["git", "-C", vs, "show", "HEAD:" + rel], capture_output=True,
                              check=True).stdout.decode("utf-8", "replace")
    return files, show


def _filetype_created_dests():
    """وجهاتُ حقنٍ يُنشئها البناءُ لا يستبدلها: أيقوناتُ الأنواع التي يضيفها build/patch_filetype_icons.py إلى قائمة
    التحزيم (ويندوز) وإلى Info.plist (macOS) — ما في لقطة المنبع المُرقَّعة وليس في الخام. مشتقّةٌ من المرقِّع لا مكتوبة."""
    snap = os.path.join(ROOT, "tests", "apply", "snapshot", "build")
    patched = _filetype_patched_snapshot()
    w0, m0 = _upstream_filetypes(_read(os.path.join(snap, "gulpfile.vscode.ts")), _read(os.path.join(snap, "lib", "electron.ts")))
    w1, m1 = _upstream_filetypes(patched["build/gulpfile.vscode.ts"], patched["build/lib/electron.ts"])
    return {f"resources/win32/{i}.ico" for i in w1 - w0} | {f"resources/darwin/{i}.icns" for i in m1 - m0}


@check("وجهاتُ حقن الهويّة في المنبع (‏HEAD)، ومَن يقرأ وجهاتِ sessions والمصادقة ما زال يقرؤها، و‎`set -e`‎ قائم")
def _branding_inject_upstream():
    import re
    vs = _upstream("vscode", "وجهاتُ حقن الهويّة ومَن يقرؤها في المنبع")
    if vs is None:
        return
    files, show = _upstream_head(vs)
    # أيقوناتُ الأنواع التي يضيفها patch_filetype_icons.py لا يشحنها المنبع: الحقنُ يُنشئها ولا يستبدلها.
    created = _filetype_created_dests()
    missing = [d for _n, d, _f in B.BRANDING_INJECT if d not in files and d not in created]
    assert not missing, (f"وجهاتُ حقنٍ غائبةٌ عن المنبع (‏HEAD في ‎.upstream/vscode‎): {missing} — نقلها المنبع؟ "
                         "حدِّث BRANDING_INJECT وكتلةَ الحقن وجدولَ وجهتها")
    for _d, rel, pats in _INJECT_CONSUMERS:
        assert rel in files, (f"‏.upstream/vscode/{rel} غائب — ابحث عن اسم الوجهة في ‎.upstream/vscode‎ وحدِّث "
                              "_INJECT_CONSUMERS (tests/static/lint_patchers.py)")
        body = show(rel)
        for pat in pats:
            assert re.search(pat, body), (
                f"‏.upstream/vscode/{rel} لم يعد فيه /{pat}/ — إن نُقلت الوجهة فحدِّث BRANDING_INJECT وكتلةَ الحقن "
                "وBRANDING_SESSIONS_ASSETS/BRANDING_AUTH_ASSETS؛ وإن تغيّرت الصياغةُ وحدها فحدِّث النمطَ في _INJECT_CONSUMERS")
    # ‏`before=` في _inject_table_errors قائمٌ على ‎`set -e`‎ في build.sh المنبع (حيث يُحقن القالب).
    bsh = _upstream("build.sh", "‎`set -e`‎ في build.sh المنبع الذي يُحقن فيه قالبُ الحقن")
    if bsh is not None:
        text = _read(bsh)
        on = re.search(r"(?m)^set -[a-zA-Z]*e", text)
        assert on, ("build.sh المنبع بلا سطر ‎`set -e`‎ — فشلُ نسخ أصلٍ في الحقن يصير صامتًا، وتمييزُ ما قبل كتلة "
                    "الهويّة (‏before= في _inject_table_errors) يفقد أساسَه")
        import importlib.util
        spec = importlib.util.spec_from_file_location("_mihrab_pbe_anchor", os.path.join(BUILD, "patch_bundle_extensions.py"))
        PB = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(PB)
        at = text.find(PB.ANCHOR)
        assert at > on.start(), "مرساةُ الحقن (‏ANCHOR في patch_bundle_extensions.py) غائبةٌ عن build.sh المنبع أو قبل ‎`set -e`‎"
        off = re.search(r"(?m)^\s*set\b[^\n#]*\s(?:\+[a-zA-Z]*e|\+o\s+errexit)", text[on.end():at])
        assert not off, (f"build.sh المنبع يطفئ ‎`set -e`‎ قبل مرساة الحقن ({off.group(0).strip()}) — فشلُ نسخ أصلٍ "
                         "في الحقن يصير صامتًا")


def _tile_errors(xml_text, name_long):
    """أخطاءُ بلاطة قائمة ابدأ (‏VisualElementsManifest.xml). نصٌّ لا ملفّ، فتُختبر ذاتيًّا.
    اسمُ محراب تحت البلاطة، وأرضيّةٌ غيرُ رماديّ VSCodium (البلاطتان شفّافتان في نحو 80% منهما، فالأرضيّةُ أكثرُ ما
    يُرى)، ومسارا البلاطتين بـ‎`@@VERSIONFOLDER@@`‎ كما في المنبع (يصيّره gulpfile؛ نسخةُ VSCodium أسقطته)."""
    import re
    import xml.dom.minidom
    try:
        doc = xml.dom.minidom.parseString(xml_text.encode("utf-8"))
    except Exception as e:  # noqa: BLE001
        return [f"البلاطة ليست XML سليمًا: {e}"]
    els = doc.getElementsByTagName("VisualElements")
    if len(els) != 1:
        return [f"البلاطة فيها {len(els)} عنصر VisualElements والمطلوب واحد"]
    v = els[0]
    errs = []
    if v.getAttribute("ShortDisplayName") != name_long:
        errs.append(f"اسمُ البلاطة {v.getAttribute('ShortDisplayName')!r} لا {name_long!r} (‏nameLong في product-overrides)")
    bg = v.getAttribute("BackgroundColor")
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", bg):
        errs.append(f"أرضيّةُ البلاطة {bg!r} ليست بصيغة ‎#RRGGBB‎")
    elif bg.upper() == "#2D2D30":
        errs.append("أرضيّةُ البلاطة رماديُّ VSCodium (‏#2D2D30) — ضع لونَ محراب (تباينُ القوس عليها يقيسه check_icons.py)")
    else:
        # ‏ForegroundText لونُ الاسم تحت البلاطة: يوافق الأرضيّة (‏≥4.5:1 للنصّ).
        def lum(h):
            def ch(c):
                c /= 255
                return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
            r, g, b = (int(h[i:i + 2], 16) for i in (1, 3, 5))
            return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)
        fg = {"light": 1.0, "dark": 0.0}.get(v.getAttribute("ForegroundText"))
        if fg is not None:
            hi, lo = sorted((fg, lum(bg)), reverse=True)
            if (hi + 0.05) / (lo + 0.05) < 4.5:
                errs.append(f"ForegroundText={v.getAttribute('ForegroundText')!r} على {bg}: تباينُ الاسم "
                            f"{(hi + 0.05) / (lo + 0.05):.1f}:1 دون 4.5:1 — اسمُ محراب تحت البلاطة لا يُقرأ")
    for attr, png in (("Square150x150Logo", "code_150x150.png"), ("Square70x70Logo", "code_70x70.png")):
        want = "@@VERSIONFOLDER@@resources\\app\\resources\\win32\\" + png
        if v.getAttribute(attr) != want:
            errs.append(f"{attr} = {v.getAttribute(attr)!r} لا {want!r}")
    if v.getAttribute("ShowNameOnSquare150x150Logo") != "on":
        errs.append("ShowNameOnSquare150x150Logo ليس on: لا يظهر اسمُ محراب تحت البلاطة")
    if v.getAttribute("ForegroundText") not in ("light", "dark"):
        errs.append(f"ForegroundText = {v.getAttribute('ForegroundText')!r} لا light/dark")
    return errs


@check("صورُ المُثبِّت: أسماؤها = قائمتا code.iss في اللقطة = BRANDING_INSTALLER_FILES، وL2 يقيسها في البوّابة إلزامًا")
def _branding_installer_names():
    import re
    iss = _read(os.path.join(ROOT, "tests", "apply", "snapshot", "build", "win32", "code.iss"))
    names = []
    for key in ("WizardImageFile", "WizardSmallImageFile"):
        m = re.search(r'(?m)^' + key + r'="([^"]+)"', iss)
        assert m, f"لا {key} في لقطة code.iss (تغيّر المنبع؟)"
        names += [p.rsplit("\\", 1)[-1][:-len(".bmp")] for p in m.group(1).split(",")]
    tree = sorted(t[:-len(".bmp")] for _s, t in B.BRANDING_WIN32_TREE if t.endswith(".bmp"))
    files = sorted(os.path.basename(f)[:-len(".bmp")] for f in B.BRANDING_INSTALLER_FILES)
    assert sorted(names) == sorted(B.BRANDING_INNO) == tree == files, (
        f"صورُ المُثبِّت تفترق: code.iss {sorted(names)} · BRANDING_INNO {sorted(B.BRANDING_INNO)} · "
        f"BRANDING_WIN32_TREE {tree} · BRANDING_INSTALLER_FILES {files} — مقياسٌ ساقط يُشحن مكانَه صورةُ VSCodium")
    wf = _read(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml"))
    step = wf[wf.index("run: python tests/bundle/check_injected.py"):]
    step = step[:step.index("\n      - ")] if "\n      - " in step else step
    for need in ("MIHRAB_TREE_ROOT:", "MIHRAB_REQUIRE_TREE: '1'"):
        assert need in step, f"خطوةُ L2 في build-matrix.yml بلا {need} — مِجسُّ صور المُثبِّت يتخطّى نفسَه في البوّابة"


@check("بلاطةُ قائمة ابدأ (‏VisualElementsManifest.xml): اسمُ محراب، وأرضيّتُه، ومسارا البلاطتين بمجلّد الإصدار")
def _branding_tile():
    with open(os.path.join(ROOT, "product-overrides", "product.json"), encoding="utf-8") as f:
        name = json.load(f)["nameLong"]
    src = next(s_ for s_, t in B.BRANDING_WIN32_TREE if t == "VisualElementsManifest.xml")
    errs = _tile_errors(_read(os.path.join(ROOT, src)), name)
    assert not errs, " · ".join(errs) + f" ({src})"


def _sh_block(text, start, end):
    """أسطرُ كتلة صدفةٍ بين علامتين، بلا أسطر التعليق، وأسطرُ الاستمرار (‎\\‎) مضمومة."""
    assert start in text, f"علامةُ بداية الكتلة «{start}» غائبة — تغيّر السطر؟ حدِّثها في tests/static/lint_patchers.py"
    a = text.index(start)
    assert end in text[a:], f"علامةُ نهاية الكتلة «{end}» غائبة بعد «{start}» — تغيّر السطر؟ حدِّثها في tests/static/lint_patchers.py"
    raw = text[a:text.index(end, a)].replace("\\\n", " ")
    return [ln for ln in raw.splitlines() if not ln.lstrip().startswith("#")]


def _sh_loops(lines):
    """{متغيّر الحلقة: قيمُها} من أسطر ‎`for x in a b c; do`‎."""
    import re
    out = {}
    for ln in lines:
        m = re.match(r"\s*for (\w+) in ([\w. -]+?);\s*do\b", ln)
        if m:
            out[m.group(1)] = m.group(2).split()
    return out


def _sh_expand(loops, *parts):
    """يوسّع متغيّرَ الحلقة نفسَه في الأجزاء معًا (المصدرُ والوجهةُ من التكرار نفسِه)."""
    import re
    joined = "\x00".join(parts)
    m = re.search(r"\$\{?(\w+)\}?", joined)
    if not m:
        return [tuple(parts)]
    var = m.group(1)
    assert var in loops, f"المتغيّر ${var} في {parts} بلا حلقة for معروفة"
    pat = re.compile(r"\$\{?" + var + r"\}?(?!\w)")
    return [x for v in loops[var] for x in _sh_expand(loops, *pat.sub(v, joined).split("\x00"))]


def _sh_opens(t):
    """هل يفتح السطرُ كتلة؟ بنهايته لا ببدايته (‏`… | while read x; do` حلقةٌ)."""
    import re
    return bool(re.search(r"(^|[;|&\s])(then|do)\s*$", t) or re.match(r"case\b.*\bin\s*$", t))


def _sh_closes(t):
    import re
    return bool(re.match(r"(fi|done|esac)\b", t))


# مجلّدُ التجهيز قاتلٌ قبل كتلة الهويّة: ‏cd في أيّ فرعٍ قبلها (‏if/for/دالّة/{ }) يُكذِب شرطَها فتُتخطّى كلُّها
# بصمت؛ والقائمةُ السوداء للأشكال لا تنتهي، أمّا هذا السطرُ فيُفشِل البناءَ مهما كان سببُ الغياب.
_STAGE_DIR_FATAL = re.compile(r'^\s*\[ -d \.\./\.mihrab-branding \] \|\| \{ echo "[^"]*" >&2; exit 1; \}\s*$')


def _inject_module_errors(tpl, inject, mark, body):
    """ما يكتبه المرقِّعُ فعلًا (‏INJECT بوسمه) = القالبُ المقروءُ من المصدر؛ تعديلُه في بايثون بعد التعريف
    (‏`INJECT = INJECT.replace(…)`) لا يُرى في نصّ المصدر. وسائطُ لا وحدةٌ مستوردة، فتُختبر ذاتيًّا."""
    want = _inject_template(body)
    if tpl != want or inject != want.replace("{MARK}", mark):
        return ["build/patch_bundle_extensions.py يغيّر _INJECT_TEMPLATE أو INJECT بعد تعريفه — ما يُحقَن غيرُ ما يُفحص"]
    return []


def _inject_template(body):
    """قيمةُ `_INJECT_TEMPLATE` كما تصل إلى bash (بعد تفسير هروب بايثون)، لا نصُّها في المصدر:
    ‏`\\\\` في المصدر شرطةٌ واحدة في القالب، و`\\"` علامةُ اقتباس — فمحلّلُ الصدفة على نصّ المصدر يضلّ."""
    import ast
    tree = ast.parse(body)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "_INJECT_TEMPLATE" for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError("لا `_INJECT_TEMPLATE` في build/patch_bundle_extensions.py (تغيّر اسمُ القالب؟)")


def _inject_parts(body, with_prefix=False, split=False):
    """(أسطرُ كتلة الهويّة داخل شرطها، وبقيّةُ قالب الحقن) — بلا أسطر التعليق. نهايةُ الكتلة الـ`fi`
    المطابقُ لشرط ‎`-d`‎ (بالعمق)، فسطرٌ بعده خارجها ولو سبق شرطَ locale. و‎`split`‎ يفصل البقيّةَ:
    (الكتلة، ما بعدها، ما قبلها) — لـ‎`_inject_table_errors(…, before=)`‎. و«ما قبلها» ما يُنفَّذ قبلها:
    جسمُ دالّةٍ معرَّفةٍ قبلها في «ما بعدها» (قد تُستدعى بعدها)."""
    import re
    head = "if [ -d ../.mihrab-branding ]; then"
    where = " (build/patch_bundle_extensions.py، ‎_INJECT_TEMPLATE‎)"
    # الشرطُ حرفيًّا (خطأٌ في اسمه يتخطّى الهويّةَ كلَّها والبناءُ أخضر)، وعلى سطره وحده.
    assert re.search(r"(?m)^  if \[ -d \.\./\.mihrab-branding \]; then$", body), \
        f"كتلةُ الهويّة ليست تحت `if [ -d ../.mihrab-branding ]; then` حرفيًّا{where}"
    key = '_INJECT_TEMPLATE = """'
    assert key in body, f"لا `{key}` في build/patch_bundle_extensions.py (تغيّر اسمُ القالب؟)"
    tpl = _inject_template(body).replace("\\\n", " ")
    tl = tpl.splitlines()
    a = next((i for i, ln in enumerate(tl) if ln.strip() == head), None)
    assert a is not None, f"كتلةُ الهويّة ليست في القالب نفسه{where}"
    code = [(i, ln.strip()) for i, ln in enumerate(tl) if ln.strip() and not ln.lstrip().startswith("#")]
    # ولا شيءَ يلفّها في القالب: شرط، ‏`cond && {`، دالّةٌ لا تُستدعى، heredoc — كلُّها تتخطّاها بصمت.
    # ‏_sh_block_info محلّلُ الصدفة في هذا الملفّ نفسِه (يعرف المجموعاتِ والدوالَّ وheredoc).
    _end, depths, _neg, owners = _sh_block_info("\n".join(tl))
    assert depths[a] == 0, (f"كتلةُ الهويّة ليست على عمق صفرٍ في قالب الحقن (عمقُها {depths[a]}: شرطٌ أو "
                            f"مجموعةٌ أو دالّةٌ أو heredoc يلفّها فيتخطّاها بصمت){where}")
    # ولا تغييرَ لسياقها في القالب كلِّه: ‏cd/pushd/popd على العمق صفر (فيكذب ‎`[ -d ../.mihrab-branding ]`‎)،
    # و‏alias وexpand_aliases و‏`enable -n`، ودالّةٌ تظلّل أمرًا تستعمله الكتلة (‏cp، [، test، echo، exit).
    shadow = []
    for i, ln in enumerate(tl):
        t = ln.strip()
        if not t or t.startswith("#"):
            continue
        # في موضع الأمر وفي أيّ عمق. و‏cd لا يُمنع هنا: السطرُ القاتل على مجلّد التجهيز قبل الكتلة يُفشِل
        # البناءَ إن تغيّر المجلّد بأيّ شكل، و‎`( cd x && … )`‎ في قشرةٍ فرعيّة إعادةُ هيكلةٍ سليمة.
        cmd = r"(?:^|[;&|(]\s*|\b(?:then|do|else)\s+)"
        if re.search(cmd + r"(alias\b|shopt\s+-s\s+expand_aliases\b|enable\s+-n\b|hash\s+-p\b)", t) or \
                re.search(cmd + r"(?:function\s+(?:cp|test|echo|exit|\[)\b|(?:cp|test|echo|exit|\[)\s*\(\s*\))", t) or \
                re.search(r"(?:^|[;&|\s])(?:export\s+)?PATH\+?=", t):
            shadow.append(t)
    assert not shadow, (f"قالبُ الحقن يغيّر سياقَ كتلة الهويّة (‏alias، أو hash -p، أو PATH=، أو "
                        f"دالّةٌ تظلّل cp/test/echo/exit): {shadow[0]} — لُفَّ الانتقالَ في قشرةٍ فرعيّة "
                        f"‎`( cd …; … )`‎ أو انقله بعد كتلة الهويّة{where}")
    # والتمييزُ بين ما قبل الكتلة وما بعدها (‏`split`) قائمٌ على ‎`set -e`‎ في build.sh المنبع: وجهةٌ مجلّدُها
    # ممحوٌّ قبل الكتلة تُفشِل ‏cp بعدها البناءَ. ‏`set +e` في القالب يجعل ذلك الفشلَ صامتًا.
    errexit_off = [ln.strip() for ln in tl if not ln.lstrip().startswith("#")
                   and re.search(r"(?:^|[;&|({]\s*|\b(?:then|do|else)\s+)set\b[^;&|\n]*?\s"
                                 r"(?:\+[a-zA-Z]*e[a-zA-Z]*|\+o\s+errexit)\b", ln.strip())]
    assert not errexit_off, (f"قالبُ الحقن يطفئ ‎`set -e`‎ ({errexit_off[0]}): فشلُ نسخ أصلٍ يصير صامتًا "
                             f"والبناءُ يُشحن بأصل VSCodium{where}")
    # ولا خروجَ قبلها على العمق صفر (‏`return 0` يتخطّى ما بعده كلَّه؛ ‏`exit 1` في فرع خطأٍ عمقُه > 0).
    early = [tl[i].strip() for i in range(a) if depths[i] == 0 and not tl[i].lstrip().startswith("#")
             and re.search(r"\b(?:return\b|exit\b(?!\s+[1-9]))", tl[i])]
    assert not early, f"خروجٌ في قالب الحقن قبل كتلة الهويّة يتخطّاها: {early[0]}{where}"
    fat = [i for i in range(a) if _STAGE_DIR_FATAL.match(tl[i])]
    assert fat, ("لا فحصَ قاتلًا لمجلّد التجهيز قبل كتلة الهويّة — المطلوب ‎`[ -d ../.mihrab-branding ] || "
                 f"{{ echo \"…\" >&2; exit 1; }}`‎ قبلها مباشرةً (بدونه يتخطّى ‏cd أو تجهيزٌ لم يجرِ الكتلةَ كلَّها بصمت){where}")
    between = [tl[i].strip() for i in range(fat[-1] + 1, a)
               if tl[i].strip() and not tl[i].lstrip().startswith("#") and not re.match(r'echo (?:"[^"$`]*"|\'[^\']*\')$', tl[i].strip())]
    assert not between, (f"السطرُ «{between[0]}» يفصل الفحصَ القاتل لمجلّد التجهيز عن كتلة الهويّة — انقله قبل "
                         f"الفحص أو بعد الكتلة (‏echo \"…\" وحده مقبولٌ بينهما){where}")
    d, b = 0, None
    for i, t in code:
        if i < a:
            continue
        d += 1 if _sh_opens(t) else -1 if _sh_closes(t) else 0
        if d == 0:
            b = i
            break
    assert b is not None, f"كتلةُ الهويّة بلا `fi` يغلقها{where}"
    inner = [ln for ln in tl[a + 1:b] if not ln.lstrip().startswith("#")]
    outside = [ln for ln in tl[:a] + tl[b + 1:] if not ln.lstrip().startswith("#")]
    if split:
        # «قبل الكتلة» زمنُ التنفيذ لا موضعُ السطر: جسمُ دالّةٍ معرَّفةٍ قبلها قد يُستدعى بعدها، فيُقاس
        # كما بعدها. والحكمُ **مغلق**: لا يُعدّ السطرُ قبلها إلّا إن كان كلُّ
        # مالكٍ في سلسلته بنيةَ تحكّمٍ (‏for/while/until/if/case) ولم يكن هو تعريفَ دالّة — فدالّةُ السطر الواحد،
        # و‎`{`‎ على سطرٍ تالٍ، وجسمُ القشرة الفرعيّة، كلُّها «بعدها».
        ctl_re = re.compile(r"^\s*(?:for|while|until|if|elif|else|case)\b")
        fn_re = re.compile(r"(?:^\s*|[;&|]\s*)(?:function\s+[\w-]+|[\w-]+\s*\(\s*\))")

        def runs_before(i):
            if fn_re.search(tl[i]):
                return False
            j, seen = owners[i], set()
            while j is not None:
                if j in seen or not ctl_re.match(tl[j]):
                    return False
                seen.add(j)
                j = owners[j]
            return True
        code_ = [i for i in range(a) if not tl[i].lstrip().startswith("#")]
        after = [tl[i] for i in code_ if not runs_before(i)] + \
            [ln for ln in tl[b + 1:] if not ln.lstrip().startswith("#")]
        return inner, after, [tl[i] for i in code_ if runs_before(i)]
    if with_prefix:
        # الكتلةُ نفسُها بشرطها وfi‌ها (ما يلفّها يرفضه فحصُ العمق أعلاه؛ وما قبلها في القالب يحتاج شجرةً حقيقيّة).
        return inner, outside, "\n".join(tl[a:b + 1])
    return inner, outside


_INJECT_WHERE = " (الكتلة: build/patch_bundle_extensions.py · الجدول: assets/branding/manifest.py)"


_TABLES_WHERE = " (الجدول: assets/branding/manifest.py)"
_STAGE_WHERE = " (الكتلة: build/build.sh · الجدول: assets/branding/manifest.py BRANDING_STAGE)"


def _diff_msg(head, parts, where=None):
    """«رأس: وصفٌ [عناصر] · وصفٌ [عناصر]» بالأجزاء غير الفارغة وحدها، وأين يُصلَح."""
    body = " · ".join(f"{label}: {sorted(items)}" for label, items in parts if items)
    return f"{head} — {body}{_INJECT_WHERE if where is None else where}"


def _inject_table_errors(lines, table, outside=(), before=()):
    """أخطاءُ كتلة حقن الهويّة مقابل BRANDING_INJECT (قائمةٌ فارغة = سليمة). أسطرٌ لا ملفّ، فتُختبر ذاتيًّا.

    ‏`lines` أسطرُ الكتلة **داخل** ‎`if [ -d ../.mihrab-branding ]`‎ (بلا سطره)، و`outside` بقيّةُ قالب الحقن.
    سطرُ النسخ يُطابَق **كاملًا** (‏`cp -f ../.mihrab-branding/<اسم> <وجهة>` ولا شيءَ قبله أو بعده)، فلا
    يمرّ سطرٌ معطَّل (‏`: # cp …`، ‏`echo cp …`). ويُتتبَّع التداخلُ (‏for…done، ‏if…fi): متغيّرُ الحلقة
    يُوسَّع في حلقته وحدها، والقاتلُ لا يقع تحت أيّ شرط، والمشروطُ تحت شرطٍ واحدٍ باسمه هو. ولا خروجَ
    مبكّرٌ في الكتلة، ولا سطرَ في القالب يمسّ وجهةً غيرَ سطر نسخها.

    و‎`before`‎ أسطرُ القالب **قبل** الكتلة: لا تُقاس على الوجهات، فالكتلةُ بعدها تكتب كلَّ وجهةٍ بـ‎`cp -f`‎
    (والقالبُ تحت ‎`set -ex`‎ في build.sh المنبع: وجهةٌ مجلّدُها ممحوٌّ تُفشِل البناء لا تُشحن بأصل VSCodium).
    كحلقة الإضافات المدمجة: ‎`rm -rf "extensions/${_mname}"`‎ ثمّ ‎`cp -r`‎. ويبقى عليها ما يخصّ مجلّدَ التجهيز
    نفسَه (ذكرُه، أو أمرٌ هدّامٌ عليه)، فمحوُه قبل الكتلة يُسقطها كلَّها."""
    import re
    errs = []
    cp_re = re.compile(r'^\s*cp -f "?\.\./\.mihrab-branding/([^"\s]+)"?\s+"?([^"\s]+)"?\s*$')
    for_re = re.compile(r"^\s*for (\w+) in ([\w. -]+?);\s*do\s*$")
    if_re = re.compile(r"^\s*if (.+?);\s*then\s*$")
    if_f = re.compile(r'^\[ -f "?\.\./\.mihrab-branding/([^"\s]+)"? \]$')
    # ‏`${_x}` وحده، أو بسابقةٍ ولاحقةٍ حرفيّتين (‏`ft-${_ft}.ico`): الاسمُ القاتلُ = السابقة + القيمة + اللاحقة.
    fatal_re = re.compile(r'^\s*\[ -f "\.\./\.mihrab-branding/([\w.-]*)\$\{(\w+)\}([\w.-]*)" \] \|\| '
                          r'\{ echo "[^"]*" >&2; exit 1; \}\s*$')
    stack = []          # [("for", المتغيّر, القيم) | ("if", اسمُ الأصل أو None)]
    got, guards, fatal = set(), {}, set()
    # ‏echo بلا استبدال أمر: ‎`echo "$(rm -rf …)"`‎ أمرٌ مخبوء. ‏${متغيّر} وحده مقبول.
    echo_re = re.compile(r'''^\s*echo (?:"(?:[^"$`\\]|\$\{\w+\})*"|'[^']*')\s*$''')
    # **قائمةٌ بيضاء**: كلُّ سطرٍ في الكتلة واحدٌ من أشكالٍ معروفة، وما عداها خطأ. فلا يُحصى ما قد
    # يتخطّى النسخ (‏`cond && {`، دالّةٌ لا تُستدعى، heredoc، ‏break/continue، alias، case، else…).
    for ln in lines:
        # تنسيقٌ بريء: تعليقٌ ذيليّ على سطر cp (خارج الاقتباس) و‎`fi;`‎/‎`done;`‎. ولا يُجرَّد إلّا من سطرٍ
        # يبدأ بـcp: ‎`: # cp …`‎ سطرٌ معطَّل لا تعليقٌ ذيليّ.
        if ln.lstrip().startswith("cp "):
            ln = re.sub(r"""\s+#[^"'`]*$""", "", ln)
        t = ln.strip()
        if t in ("fi;", "done;"):
            t = t[:-1]
            ln = t
        if not t:
            continue
        m = for_re.match(ln)
        if m:
            if not m.group(2).split():
                errs.append(f"حلقةٌ بلا قيم لا تدور (ما تحتها لا يُنفَّذ): {t}")
            stack.append(("for", m.group(1), m.group(2).split()))
            continue
        m = if_re.match(ln)
        if m:
            g = if_f.match(m.group(1).strip())
            if not g:
                errs.append(f"شرطٌ غيرُ ‎`[ -f ../.mihrab-branding/<أصل> ]`‎ في كتلة الهويّة: {t}")
            stack.append(("if", g.group(1) if g else None))
            continue
        if t in ("done", "fi"):
            if stack and stack[-1][0] == ("for" if t == "done" else "if"):
                stack.pop()
            else:
                errs.append(f"«{t}» بلا ما يغلقه (تداخلٌ مكسور في الكتلة)")
            continue
        m = fatal_re.match(ln)
        if m:
            loop = next((f for f in reversed(stack) if f[0] == "for" and f[1] == m.group(2)), None)
            if loop is None:
                errs.append(f"فحصٌ قاتل بـ${m.group(2)} خارج حلقته: {t}")
            elif any(f[0] == "if" for f in stack):
                errs.append(f"قائمةُ ${m.group(2)} القاتلة تحت شرط — قد لا تُفحص: {t}")
            else:
                fatal.update(m.group(1) + v + m.group(3) for v in loop[2])
            continue
        m = cp_re.match(ln)
        if m:
            loops = {f[1]: f[2] for f in stack if f[0] == "for"}
            try:
                pairs = _sh_expand(loops, m.group(1), m.group(2))
            except AssertionError:
                errs.append(f"سطرُ نسخٍ بمتغيّرٍ خارج حلقته: {t}")
                continue
            ifs = [f[1] for f in stack if f[0] == "if"]
            for name, dest in pairs:
                got.add((name, dest))
                guards[(name, dest)] = ifs
            continue
        if echo_re.match(ln):
            continue
        if re.match(r'\[ -f "?\.\./\.mihrab-branding/[^$"\s]+"? \] \|\|', t):
            errs.append(f"فحصٌ قاتلٌ باسمٍ حرفيّ خارج قوائم ‎`for _…asset`‎ القاتلة (‏_masset/_sasset/_wasset) — انقل الاسمَ إلى إحداها: {t}")
        elif re.search(r"\b(exit|return)\b", t):
            errs.append(f"خروجٌ في كتلة الهويّة يتخطّى ما بعده: {t}")
        elif re.search(r"\[ -f[^\n]*\.mihrab-branding/\$\{?\w+", t):
            errs.append(f"قائمةٌ تفحص ولا تُفشِل البناء (‏`exit 1` غائب؟): {t}")
        elif re.search(r"\bcp\b[^\n]*\.mihrab-branding/", t):
            errs.append(f"سطرُ نسخٍ بشكلٍ غير معروف (معطَّل أو مركَّب؟) — المطلوب ‎`cp -f ../.mihrab-branding/<اسم> "
                        f"<وجهة>`‎ وحده على سطره: {t}")
        else:
            errs.append(f"سطرٌ خارج الأشكال المعروفة في كتلة الهويّة (for · if [ -f ] · cp · فحصٌ قاتل · "
                        f"echo \"…\") — ما ليس نسخَ أصلٍ (‏mkdir وغيرُه) مكانُه خارجَ الكتلة: {t}{_INJECT_WHERE}")
    if stack:
        errs.append(f"كتلةٌ لم تُغلق: {[f[0] for f in stack]}")
    want = {(n, d) for n, d, _f in table}
    if got != want:
        errs.append(_diff_msg("الحقنُ ≠ BRANDING_INJECT", [
            ("في BRANDING_INJECT ولا سطرَ cp له في الحقن", want - got),
            ("سطرُ cp في الحقن بلا صفٍّ في BRANDING_INJECT", got - want)]))
    want_fatal = {n for n, _d, f in table if f}
    if fatal != want_fatal:
        errs.append(_diff_msg("القوائمُ القاتلة (‏for _masset/_sasset/_wasset) ≠ صفوفُ BRANDING_INJECT القاتلة", [
            ("قاتلٌ في الجدول وغائبٌ عن قائمةٍ قاتلة", want_fatal - fatal),
            ("في قائمةٍ قاتلة وليس قاتلًا في الجدول", fatal - want_fatal)]))
    for n, d, f in table:
        if (n, d) not in guards:
            continue
        ifs = guards[(n, d)]
        if f and ifs:
            errs.append(f"{n} ← {d}: قاتلٌ في الجدول ونسخُه تحت شرط ({ifs}) — انقله خارج الشرط، أو اجعل "
                        f"الصفَّ غيرَ قاتل{_INJECT_WHERE}")
        if not f and ifs != [n]:
            errs.append(f"{n} ← {d}: شروطُه {ifs} لا شرطٌ واحدٌ باسمه (خطأٌ في الشرط يتخطّاه بصمت) — اجعله "
                        f"تحت ‎`if [ -f ../.mihrab-branding/{n} ]; then`‎ وحده{_INJECT_WHERE}")
    # ولا سطرَ آخر في القالب يمسّ وجهةً محقونة (‏rm، أو نسخٌ من مصدرٍ آخر فوقها، أو checkout).
    # ولا أمرٌ هدّامٌ على مجلّد وجهة (‏`git checkout -- resources/win32` يعيد أصولَ VSCodium كلَّها).
    dests = {d for _n, d, _f in table}
    # كلُّ مجلّدٍ أمٍّ لوجهة (‏resources، src/vs، …) والجذرُ نفسُه: ‎`cp -rp ../src/stable/* .`‎ يعيد كلَّ شيء.
    ancestors = {"."}
    for d in dests:
        parts = d.split("/")[:-1]
        ancestors.update("/".join(parts[:i]) for i in range(1, len(parts) + 1))
    import fnmatch
    wreck = re.compile(r"\b(rm|mv|ln|cp|install|rsync|tar|unzip|find|cd|pushd|git\s+(checkout|restore|reset|stash|clean))\b"
                       r"|\bsed\s+-i\b")

    VAR = "\x00"

    def toks_of(t):
        # رموزُ المسار مطبَّعة: بلا اقتباس ولا ‎;()‎، و‎{a,b}‎ موسَّعة، و‎${…}‎ علامةُ متغيّر (‏VAR) تصير
        # نمطًا (‏*) في مسارٍ فيه / وحده — فلا يُخلَط ‎`"${x}"`‎ بـ‎`*`‎ حرفيّةٍ.
        out = set()
        for x in re.split(r"[\s;()|&<>]+", t):
            x = re.sub(r"\$\{?\w+\}?", VAR, x.replace('"', "").replace("'", ""))
            if not x or x.startswith("-"):
                continue
            m = re.search(r"\{([^{}]*,[^{}]*)\}", x)
            alts = [x[:m.start()] + p + x[m.end():] for p in m.group(1).split(",")] if m else [x]
            for y in alts:
                y = re.sub(r"^\./", "", y).rstrip("/") or "."
                out.add(y)
        return out

    def stage_tok(tok):
        last = tok.rsplit("/", 1)[-1]
        return last.startswith(".m") and fnmatch.fnmatchcase(".mihrab-branding", last.replace(VAR, "*"))

    def touches(tok):
        if stage_tok(tok):
            return True  # ‏`../.mihrab-*` أو ‎`../.mihrab-${x}`‎: قد يكون مجلّدَ التجهيز فيُرفض احتياطًا  # ‏`rm -rf ../.mihrab-*`: مجلّدُ التجهيز يُمحى فيكذب شرطُ ‎-d‎ ويُتخطّى الحقنُ كلُّه
        if tok in ancestors:
            return True
        if "/" not in tok:
            # نمطٌ حرفيّ بلا مسار (‏`rm -rf *`، ‏`re*`، ‏`resource?`) يُقارَن بالمقطع الأوّل من كلّ مجلّدٍ أمّ؛
            # واسمٌ بلا مسار فيه متغيّر، أو بلا نمط، لا يُحكم عليه (قيمتُه لا تُعرف ساكنًا).
            if VAR in tok or not re.search(r"[*?\[]", tok):
                return False
            return any(fnmatch.fnmatchcase(a_.split("/")[0], tok) for a_ in ancestors if a_ != ".")
        tok = tok.replace(VAR, "*")
        return any(fnmatch.fnmatchcase(d, tok) for d in dests) or \
            any(fnmatch.fnmatchcase(a_, tok) for a_ in ancestors)
    pre = set(range(len(lines) + len(outside), len(lines) + len(outside) + len(before)))
    for k, (ln, inside) in enumerate([(x, True) for x in lines] + [(x, False) for x in outside]
                                     + [(x, False) for x in before]):
        t = ln.strip()
        if not t:
            continue
        if _STAGE_DIR_FATAL.match(ln):
            continue  # السطرُ القاتل على مجلّد التجهيز: شكلُه محروسٌ حرفيًّا، ونصُّ رسالته ليس أوامر
        if not inside and ".mihrab-branding" in t:
            errs.append(f"سطرٌ خارج كتلة الهويّة يذكر مجلّدَها — نسخُ أصول الهويّة مكانُه داخل كتلة ‎`-d`‎ "
                        f"(فيطابقها BRANDING_INJECT ويجري عليها القاتلُ والشرط)؛ وإن لم يكن نسخًا فأزِل ذكرَ المجلّد، "
                        f"وأيقونةُ مضيف الويب مكانُها `ICONS` في build/patch_web_host.py: {t}")
            continue
        if inside and (cp_re.match(ln) or ".mihrab-branding/" in t):
            continue  # سطرُ نسخٍ من مجلّد الهويّة داخل الكتلة: قاعدتُه في الحلقة أعلاه (لا يُوصف مرّتين)
        if k not in pre and any(d in t for d in dests):
            errs.append(f"سطرٌ يمسّ وجهةً محقونة غيرَ سطر نسخها: {t}")
            continue
        if not wreck.search(t):
            continue
        hit = sorted(x for x in toks_of(t) if touches(x) and (k not in pre or stage_tok(x)))
        if hit:
            errs.append(f"أمرٌ هدّامٌ على مجلّدٍ فيه وجهاتٌ محقونة ({hit}): {t}")
    return [e if "(الكتلة:" in e or "(الجدول:" in e else e + _INJECT_WHERE for e in errs]


def _branding_consistency_errors(stage, inject, assets, svg, sessions, lm_src):
    """اتّساقُ جداول المانيفست (قائمةٌ فارغة = سليمة). جداولُ لا M، فتُختبر ذاتيًّا بجداول فاسدة:
    أسماءُ التجهيز = أسماءُ الحقن، وكلُّ مصدرٍ معلَنٍ مجهَّز، وجداولُ الوجهات مشتقّةٌ من الحقن."""
    errs = []
    src_of = {}
    names = [n for _s, n in stage]
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        errs.append(f"اسمُ تجهيزٍ مكرَّرٌ في BRANDING_STAGE (مصدرٌ يكتب فوق آخر): {dup}")
    for src, name in stage:
        src_of.setdefault(name, src)
    sn, inn = set(src_of), {n for n, _d, _f in inject}
    if sn != inn:
        errs.append(_diff_msg("أسماءُ BRANDING_STAGE ≠ أسماءُ BRANDING_INJECT", [
            ("يُجهَّز ولا يُحقَن", sn - inn), ("يُحقَن ولا يُجهَّز (ممّ يُجهَّز؟)", inn - sn)], _TABLES_WHERE))
    staged = {s for s, _n in stage}
    declared = {s for s, _d in list(assets) + list(svg) + list(sessions)} | set(lm_src.values())
    if declared - staged:
        errs.append(f"مصادرُ معلَنةٌ لا يجهّزها build.sh (غائبةٌ عن BRANDING_STAGE): {sorted(declared - staged)}")
    win = {(src_of[n], d[len("resources/win32/"):]) for n, d, _f in inject
           if d.startswith("resources/win32/") and n in src_of}
    have = set(assets)
    if have != win:
        errs.append(_diff_msg("BRANDING_ASSETS + BRANDING_WIN32_TREE ≠ ما يحقنه الحقنُ في resources/win32", [
            ("يُحقَن ولا صفَّ له في BRANDING_ASSETS أو BRANDING_WIN32_TREE (فلا يقيسه L2)", win - have),
            ("في أحد الجدولين ولا يُحقَن", have - win)], _TABLES_WHERE))
    srcs = {(src_of[n], d) for n, d, _f in inject if d.startswith("src/") and n in src_of}
    have = set(svg) | set(sessions)
    if have != srcs:
        errs.append(_diff_msg("BRANDING_SVG_ASSETS + BRANDING_SESSIONS_ASSETS ≠ ما يحقنه الحقنُ في src/", [
            ("يُحقَن ولا صفَّ له في أحد الجدولين", srcs - have), ("في أحد الجدولين ولا يُحقَن", have - srcs)],
            _TABLES_WHERE))
    if set(svg) & set(sessions):
        errs.append(f"صفٌّ في جدولَي SVG وsessions معًا: {sorted(set(svg) & set(sessions))}")
    for name, want in sorted(lm_src.items()):  # ‏{code.png: BRANDING_LINUX_SOURCE، code.icns: BRANDING_MAC_SOURCE}
        if src_of.get(name) != want:
            errs.append(f"{name} يُجهَّز من {src_of.get(name)} لا من مصدره المعلَن ({want})")
    return errs


def _linux_tree_errors(stage, inject, tree):
    """وجهاتُ الحقن في resources/linux/rpm = BRANDING_LINUX_TREE (يقيسها L2 في الشجرة). جداولُ لا M."""
    src_of = {}
    for s_, n in stage:
        src_of.setdefault(n, s_)
    got = {(src_of.get(n), d[len("resources/linux/"):]) for n, d, _f in inject if d.startswith("resources/linux/rpm/")}
    if got != set(tree):
        return [_diff_msg("BRANDING_LINUX_TREE ≠ ما يحقنه الحقنُ في resources/linux/rpm", [
            ("يُحقَن ولا صفَّ له في BRANDING_LINUX_TREE (فلا يقيسه L2)", got - set(tree)),
            ("في BRANDING_LINUX_TREE ولا يُحقَن", set(tree) - got)], _TABLES_WHERE)]
    return []


# وجهاتُ الحقن ومَن يقيسها: كلُّ بادئةٍ لها جدولٌ يقيسه L2 (أو مصدرٌ معلَنٌ لأيقونتَي لينكس/macOS).
_INJECT_DEST_TABLES = (("resources/win32/", "BRANDING_ASSETS أو BRANDING_WIN32_TREE"), ("src/", "BRANDING_SVG_ASSETS أو BRANDING_SESSIONS_ASSETS"),
                       ("resources/linux/rpm/", "BRANDING_LINUX_TREE"), ("extensions/", "BRANDING_AUTH_ASSETS"),
                       ("resources/darwin/", "BRANDING_MAC_FILETYPES"))
_INJECT_DEST_LM = ("resources/linux/code.png", "resources/darwin/code.icns")


def _auth_tree_errors(stage, inject, auth):
    """وجهاتُ الحقن في extensions/ = BRANDING_AUTH_ASSETS (يقيسها L2 بايتيًّا في الحزمة)، ولا وجهةَ حقنٍ
    خارج بادئةٍ لها جدول (وجهةٌ جديدةٌ بلا جدولٍ لا يقيسها L2 فتنحدر بصمت). جداولُ لا M."""
    src_of = {}
    for s_, n in stage:
        src_of.setdefault(n, s_)
    errs = []
    got = {(src_of.get(n), d) for n, d, _f in inject if d.startswith("extensions/")}
    if got != set(auth):
        errs.append(_diff_msg("BRANDING_AUTH_ASSETS ≠ ما يحقنه الحقنُ في extensions/", [
            ("يُحقَن ولا صفَّ له في BRANDING_AUTH_ASSETS (فلا يقيسه L2)", got - set(auth)),
            ("في BRANDING_AUTH_ASSETS ولا يُحقَن", set(auth) - got)], _TABLES_WHERE))
    stray = sorted(d for _n, d, _f in inject
                   if d not in _INJECT_DEST_LM and not any(d.startswith(p) for p, _t in _INJECT_DEST_TABLES))
    if stray:
        errs.append(f"وجهاتُ حقنٍ بلا جدولٍ يقيسها L2: {stray} — البادئاتُ المعروفة: "
                    + " · ".join(f"{p} ← {t}" for p, t in _INJECT_DEST_TABLES) + _TABLES_WHERE)
    return errs


def _mac_tree_errors(stage, inject, mac):
    """وجهاتُ الحقن في resources/darwin/ (سوى code.icns، أيقونةِ التطبيق) = BRANDING_MAC_FILETYPES: (مصدرُ PNG،
    اسمٌ هناك) — يقيسها L2 في حزمة macOS بايتيًّا. جداولُ لا M، فتُختبر ذاتيًّا."""
    src_of = {}
    for s_, n in stage:
        src_of.setdefault(n, s_)
    p = "resources/darwin/"
    got = {(src_of.get(n), d[len(p):]) for n, d, _f in inject
           if d.startswith(p) and d not in _INJECT_DEST_LM}
    if got == set(mac):
        return []
    return [_diff_msg("BRANDING_MAC_FILETYPES ≠ ما يحقنه الحقنُ في resources/darwin/", [
        ("يُحقَن ولا صفَّ له في BRANDING_MAC_FILETYPES (فلا يقيسه L2)", got - set(mac)),
        ("في BRANDING_MAC_FILETYPES ولا يُحقَن", set(mac) - got)], _TABLES_WHERE)]


def _win32_partition_errors(assets, tree):
    """صفٌّ في الجدولين معًا لا يُعرف أيُقاس في التطبيق أم في الشجرة. جداولُ لا M، فتُختبر ذاتيًّا."""
    both = sorted(set(assets) & set(tree))
    return [f"صفٌّ في BRANDING_ASSETS وBRANDING_WIN32_TREE معًا (يُشحن في التطبيق أم يبقى في الشجرة؟): {both}"] if both else []


def _branding_tables_args():
    # وجهاتُ resources/win32 جدولان: ما يُشحن داخل التطبيق (‏BRANDING_ASSETS، يقيسه L2 في app/resources/win32)
    # وما يبقى في الشجرة (‏BRANDING_WIN32_TREE: صورُ المُثبِّت والبلاطة). مجموعُهما = ما يحقنه الحقن هناك.
    return (B.BRANDING_STAGE, B.BRANDING_INJECT, list(B.BRANDING_ASSETS) + list(B.BRANDING_WIN32_TREE),
            B.BRANDING_SVG_ASSETS, B.BRANDING_SESSIONS_ASSETS,
            {"code.png": B.BRANDING_LINUX_SOURCE, "code.icns": B.BRANDING_MAC_SOURCE})


@check("مِجَسّا L2 لويندوز (صورُ المُثبِّت في الشجرة، والبلاطةُ المشحونة) يعضّان على شجرةٍ وحزمةٍ وهميّتين")
def _l2_win32_selftest():
    import importlib.util
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_w", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    tmp = tempfile.mkdtemp()

    def verdict(fn):
        import contextlib
        import io
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                fn()
            return "pass"
        except L2._Skip:
            return "skip"
        except AssertionError:
            return "fail"
    try:
        # صورُ المُثبِّت في الشجرة: غائبةٌ ⇒ تخطٍّ؛ مطابقةٌ ⇒ نجاح؛ واحدةٌ أخرى أو غائبة ⇒ فشل.
        tree = os.path.join(tmp, "win32")
        L2.TREE_WIN32, L2.TREE_FOREIGN, L2.TREE_REQUIRED = tree, False, False
        assert verdict(L2._win32_tree_assets) == "skip", "مِجَسّ الشجرة لا يُعلن تخطّيًا حين لا شجرة"
        L2.TREE_REQUIRED = True
        assert verdict(L2._win32_tree_assets) == "fail", "مِجَسّ الشجرة يتخطّى والشجرةُ مطلوبة (‏MIHRAB_REQUIRE_TREE)"
        L2.TREE_FOREIGN = True
        assert verdict(L2._win32_tree_assets) == "fail", "مِجَسّ الشجرة يتخطّى شجرةً أجنبيّة والشجرةُ مطلوبة"
        L2.TREE_REQUIRED, L2.TREE_FOREIGN = False, False
        os.makedirs(tree)
        for src, target in B.BRANDING_WIN32_TREE:
            shutil.copy(os.path.join(ROOT, *src.split("/")), os.path.join(tree, target))
        assert verdict(L2._win32_tree_assets) == "pass", "مِجَسّ الشجرة يرفض الشجرةَ السليمة"
        # والشجرةُ الأجنبيّة (‏DIST مُجاوَزٌ بلا TREE) لا تُقاس **وهي موجودةٌ سليمة**: نتيجتُها لبناءٍ آخر.
        L2.TREE_FOREIGN, L2.TREE_REQUIRED = True, False
        assert verdict(L2._win32_tree_assets) == "skip", "مِجَسّ الشجرة يقيس شجرةً أجنبيّة (تُنسب إلى حزمةٍ أخرى)"
        L2.TREE_REQUIRED = True
        assert verdict(L2._win32_tree_assets) == "fail", "مِجَسّ الشجرة يقبل شجرةً أجنبيّة والشجرةُ مطلوبة"
        L2.TREE_FOREIGN, L2.TREE_REQUIRED = False, False
        first = os.path.join(tree, B.BRANDING_WIN32_TREE[0][1])
        with open(first, "r+b") as f:
            f.seek(100)
            b = f.read(1)
            f.seek(100)
            f.write(bytes([b[0] ^ 0xFF]))
        assert verdict(L2._win32_tree_assets) == "fail", "مِجَسّ الشجرة يقبل صورةً بمحتوًى آخر"
        os.remove(first)
        assert verdict(L2._win32_tree_assets) == "fail", "مِجَسّ الشجرة يقبل صورةً غائبة"
        # أيقونةُ RPM في الشجرة: غائبةٌ ⇒ تخطٍّ (أو فشلٌ إن طُلبت)؛ مطابقةٌ ⇒ نجاح؛ مختلفةٌ ⇒ فشل.
        lt = os.path.join(tmp, "linux")
        L2.TREE_LINUX = lt
        assert verdict(L2._linux_tree_assets) == "skip", "مِجَسّ RPM لا يُعلن تخطّيًا حين لا شجرة"
        L2.TREE_REQUIRED = True
        assert verdict(L2._linux_tree_assets) == "fail", "مِجَسّ RPM يتخطّى والشجرةُ مطلوبة"
        L2.TREE_REQUIRED = False
        for src, target in B.BRANDING_LINUX_TREE:
            os.makedirs(os.path.dirname(os.path.join(lt, *target.split("/"))), exist_ok=True)
            shutil.copy(os.path.join(ROOT, *src.split("/")), os.path.join(lt, *target.split("/")))
        assert verdict(L2._linux_tree_assets) == "pass", "مِجَسّ RPM يرفض الشجرةَ السليمة"
        L2.TREE_FOREIGN = True
        assert verdict(L2._linux_tree_assets) == "skip", "مِجَسّ RPM يقيس شجرةً أجنبيّة (تُنسب إلى حزمةٍ أخرى)"
        L2.TREE_REQUIRED = True
        assert verdict(L2._linux_tree_assets) == "fail", "مِجَسّ RPM يقبل شجرةً أجنبيّة والشجرةُ مطلوبة"
        L2.TREE_FOREIGN, L2.TREE_REQUIRED = False, False
        xp = os.path.join(lt, *B.BRANDING_LINUX_TREE[-1][1].split("/"))
        with open(xp, "a", encoding="ascii") as f:
            f.write("/* x */")
        assert verdict(L2._linux_tree_assets) == "fail", "مِجَسّ RPM يقبل أيقونةً بمحتوًى آخر"
        os.remove(xp)
        assert verdict(L2._linux_tree_assets) == "fail", "مِجَسّ RPM يقبل أيقونةً غائبةً والمجلّدُ موجود"
        # البلاطةُ المشحونة: اسمُها من nameShort، ومجلّدُ الإصدار مصيَّر.
        dist = os.path.join(tmp, "dist")
        os.makedirs(os.path.join(dist, "resources", "app"))
        with open(os.path.join(dist, "resources", "app", "product.json"), "w", encoding="utf-8") as f:
            json.dump({"nameShort": "اسمٌ-قصير"}, f)
        L2.DIST, L2.APP = dist, os.path.join(dist, "resources", "app")
        src_tile = _read(os.path.join(ROOT, next(s_ for s_, t in B.BRANDING_WIN32_TREE
                                                  if t == "VisualElementsManifest.xml")))
        shipped = os.path.join(dist, "اسمٌ-قصير.VisualElementsManifest.xml")
        for label, text, want in (("مصيَّرٌ فارغًا", src_tile.replace("@@VERSIONFOLDER@@", ""), "pass"),
                                  ("مصيَّرٌ بمجلّد إصدار", src_tile.replace("@@VERSIONFOLDER@@", "0123abcdef\\"), "pass"),
                                  ("مصيَّرٌ بلا فاصل", src_tile.replace("@@VERSIONFOLDER@@", "0123abcdef"), "fail"),
                                  ("غيرُ مصيَّر", src_tile, "fail"),
                                  ("بلاطةُ VSCodium", src_tile.replace("@@VERSIONFOLDER@@", "").replace(
                                      'ShortDisplayName="', 'ShortDisplayName="VSCodium').replace("#0D1F1C", "#2D2D30"),
                                   "fail")):
            with open(shipped, "w", encoding="utf-8") as f:
                f.write(text)
            assert verdict(L2._start_tile) == want, f"مِجَسّ البلاطة: «{label}» ⇒ {want} متوقَّعًا"
        os.remove(shipped)
        assert verdict(L2._start_tile) == "fail", "مِجَسّ البلاطة يقبل حزمةً بلا بلاطة"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _strip_ts_comments(electron):
    """نصُّ TS بلا تعليقات: أمثلةُ JSDoc في electron.ts (‏`darwinBundleDocumentTypes({…}, 'react')`) ليست استدعاءات."""
    import re
    electron = re.sub(r"(?m)^\s*//.*$", "", re.sub(r"/\*.*?\*/", "", electron, flags=re.S))
    return electron


def _upstream_filetypes(gulpfile, electron):
    """(أيقوناتُ ويندوز، أيقوناتُ macOS) التي يشحنها المنبع، من نصّ gulpfile.vscode.ts وelectron.ts: كلُّ
    ‎'resources/win32/<اسم>.ico'‎ في قائمة التحزيم سوى code وsessions (أيقونتا التطبيق ونافذة الوكلاء)، وكلُّ أيقونةٍ
    يمرّرها ‎darwinBundleDocumentType(s)‎ بحروفٍ صغيرة (‏electron.ts: ‏`icon.toLowerCase()`). نصٌّ لا ملفّ."""
    import re
    win = set(re.findall(r"'resources/win32/([\w-]+)\.ico'", gulpfile)) - {"code", "sessions"}
    electron = _strip_ts_comments(electron)
    mac = {m.lower() for m in re.findall(r"darwinBundleDocumentType\(\s*\[[^\]]*\]\s*,\s*'([^']+)'", electron)}
    mac |= {m.lower() for m in re.findall(r"darwinBundleDocumentTypes\(\s*\{.*?\}\s*,\s*'([^']+)'\s*\)", electron, re.S)}
    return win, mac


def _filetypes_upstream_errors(win, mac, iss=None):
    """أخطاءُ (أيقوناتِ ويندوز وmacOS في المنبع المُرقَّع) مقابلَ الجدولين؛ و‏iss (إن مُرِّر): أيقوناتُ سجلّ ويندوز
    في code.iss = المشحونةُ في قائمة التحزيم (سوى code.ico): أيقونةٌ يشير إليها ولا تُشحن ترسم الملفَّ بلا أيقونةٍ
    أصلًا، وأيقونةٌ تُشحن ولا يشير إليها ملفٌّ ميّتٌ في الحزمة (امتدادٌ أُعيد إلى default مثلًا)."""
    errs = []
    for label, got, want in (("ويندوز", win, set(B.BRANDING_FILETYPES_WIN)), ("macOS", mac, set(B.BRANDING_FILETYPES_MAC))):
        if got != want:
            errs.append(_diff_msg(f"أيقوناتُ أنواع الملفّات في {label}: المنبعُ المُرقَّع ≠ BRANDING_FILETYPES_{'WIN' if label == 'ويندوز' else 'MAC'}", [
                ("يشحنها المنبع ولا نستبدلها (تُشحن أيقونةُ VSCodium بجوار أيقوناتنا)", got - want),
                ("نستبدلها ولا يشحنها المنبع (حقنٌ ميّت أو وجهةٌ غائبة)", want - got)],
                " (اللقطة: tests/apply/snapshot/build/{gulpfile.vscode.ts,lib/electron.ts} بعد build/patch_filetype_icons.py"
                " · الجدول: assets/branding/manifest.py)"))
    if iss is not None and iss - win - {"code"}:
        errs.append("سجلُّ ويندوز (‏code.iss) يقرن امتداداتٍ بأيقوناتٍ لا تُشحن في قائمة التحزيم: "
                    + ", ".join(sorted(iss - win - {"code"})) + " — يظهر الملفُّ في المستكشف بلا أيقونة"
                    " (أضِفها إلى GULP_ICONS في build/patch_filetype_icons.py)")
    if iss is not None and win - iss:
        errs.append("أيقوناتٌ تُشحن في قائمة التحزيم ولا يقرنها سجلُّ ويندوز (‏code.iss) بامتداد: "
                    + ", ".join(sorted(win - iss)) + " — ملفٌّ ميّتٌ في الحزمة، وملفّاتُ لغتها بأيقونةٍ أخرى"
                    " — أضِف امتدادَها إلى WIN_ICONS في build/patch_filetype_icons.py، أو أزِلها من GULP_ICONS"
                    " وBRANDING_FILETYPES_WIN")
    return errs


_FT_PATCHED_CACHE = {}


def _filetype_patched_snapshot(patcher=None):
    """{المسار: النصّ} لملفّات FILES في build/patch_filetype_icons.py من لقطة المنبع بعد ترقيعها بالمرقِّع نفسِه
    (‏`_apply` على نسخةٍ مؤقّتة — كما في البناء). ‏patcher: وحدةٌ بديلة للاختبار الذاتيّ."""
    import importlib.util
    import io
    import shutil
    import tempfile
    if patcher is None and _FT_PATCHED_CACHE:
        return dict(_FT_PATCHED_CACHE)
    cache = patcher is None
    if patcher is None:
        spec = importlib.util.spec_from_file_location("_ft_icons", os.path.join(BUILD, "patch_filetype_icons.py"))
        patcher = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(patcher)
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    tmp = tempfile.mkdtemp(prefix="mihrab-ft-")
    try:
        for rel, _m, _e in patcher.FILES:
            dst = os.path.join(tmp, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(snap, *rel.split("/")), dst)
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            ok = all([patcher._apply(tmp, rel, mark, edits) for rel, mark, edits in patcher.FILES])
        assert ok, ("build/patch_filetype_icons.py لا ينطبق على لقطة المنبع: " + out.getvalue().strip()[-400:]
                    + " — حدِّث المرساةَ المذكورة في المرقِّع لتطابق اللقطة (tests/apply/snapshot/build/…)")
        got = {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel, _m, _e in patcher.FILES}
        if cache:
            _FT_PATCHED_CACHE.update(got)
        return got
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _iss_icons(iss):
    """أيقوناتُ ‎resources\\win32\\<اسم>.ico‎ التي يقرنها سجلُّ ويندوز (‏DefaultIcon) في code.iss. نصٌّ لا ملفّ."""
    import re
    return set(re.findall(r'resources\\win32\\([\w-]+)\.ico"; Tasks: associatewithfiles', iss))


@check("أنواعُ الملفّات التي نستبدل أيقوناتِها = ما يشحنه المنبعُ مُرقَّعًا بـpatch_filetype_icons.py (قائمةُ التحزيم في gulpfile، وأنواعُ Info.plist في electron.ts، وسجلُّ code.iss)")
def _filetypes_match_upstream():
    snap = os.path.join(ROOT, "tests", "apply", "snapshot", "build")
    gulp0 = _read(os.path.join(snap, "gulpfile.vscode.ts"))
    patched = _filetype_patched_snapshot()
    gulp, elec = patched["build/gulpfile.vscode.ts"], patched["build/lib/electron.ts"]
    iss = _iss_icons(patched["build/win32/code.iss"])
    win, mac = _upstream_filetypes(gulp, elec)
    assert win and mac and iss, "لا أيقونةَ نوعٍ في لقطة المنبع — تغيّر شكلُ gulpfile.vscode.ts أو electron.ts أو code.iss؟"
    errs = _filetypes_upstream_errors(win, mac, iss)
    assert not errs, " · ".join(errs)
    # اختبارٌ ذاتيّ: أيقونةٌ زائدةٌ في كلٍّ من اللقطتين، وصفٌّ ناقص، تُحمِّر.
    gulp2 = gulp.replace("'resources/win32/c.ico',", "'resources/win32/c.ico',\n\t\t\t\t'resources/win32/zig.ico',", 1)
    elec2 = elec.replace("darwinBundleDocumentType(['bat', 'cmd'], 'bat', 'Windows command script'),",
                         "darwinBundleDocumentType(['bat', 'cmd'], 'bat', 'Windows command script'),\n\t\tdarwinBundleDocumentType(['zig'], 'Zig', 'Zig source code'),", 1)
    assert gulp2 != gulp and elec2 != elec, "مرساتا الاختبار الذاتيّ تغيّرتا في اللقطة — حدِّثهما"
    w2, m2 = _upstream_filetypes(gulp2, elec2)
    assert "zig" in w2 and "zig" in m2, "المحلّلُ لا يرى أيقونةً مضافة"
    assert len(_filetypes_upstream_errors(w2, m2)) == 2, "أيقونةُ نوعٍ جديدةٌ في المنبع تمرّ بلا إنذار"
    assert _filetypes_upstream_errors(win - {"yaml"}, mac), "نوعٌ يسقط من قائمة المنبع يمرّ بلا إنذار"
    # والسجلُّ: امتدادٌ يشير إلى أيقونةٍ لم تُضمّ إلى قائمة التحزيم يُحمِّر — وهو ما تمنعه GULP_ICONS.
    assert _filetypes_upstream_errors(win - {"rust"}, mac, iss) and any(
        "code.iss" in e for e in _filetypes_upstream_errors(win - {"rust"}, mac, iss)), (
        "سجلُّ ويندوز يشير إلى أيقونةٍ لا تُشحن ويمرّ بلا إنذار")
    assert any("ميّت" in e for e in _filetypes_upstream_errors(win, mac, iss - {"rust"})), (
        "أيقونةٌ تُشحن ولا يقرنها السجلُّ بامتدادٍ تمرّ بلا إنذار")
    # والمرقِّعُ مقيسٌ لا مفترَض: لقطةٌ غيرُ مُرقَّعة تُحمِّر بأنواعها التي يرسمها المنبع بـdefault.
    w0, m0 = _upstream_filetypes(gulp0, _read(os.path.join(snap, "lib", "electron.ts")))
    assert _filetypes_upstream_errors(w0, m0), "الجدولان يطابقان المنبعَ غيرَ المُرقَّع — المرقِّعُ لا يُقاس"
    react = "darwinBundleDocumentType(['tsx', 'jsx'], 'React', 'source code'),"
    assert react in elec, "مرساةُ React في لقطة electron.ts تغيّرت — حدِّث الاختبارَ الذاتيّ"
    _w3, m3 = _upstream_filetypes(gulp, elec.replace(react, "", 1))
    assert "react" not in m3, "المحلّلُ يقرأ مثالَ JSDoc في electron.ts استدعاءً: نوعٌ يسقط من المنبع يمرّ بلا إنذار"
    created = _filetype_created_dests()
    import importlib.util
    spec = importlib.util.spec_from_file_location("_ft_icons_cd", os.path.join(BUILD, "patch_filetype_icons.py"))
    ft = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ft)
    want = {f"resources/win32/{i}.ico" for i in ft.GULP_ICONS} | {f"resources/darwin/{i}.icns" for i in mac - m0}
    assert created == want and len(created) == len(ft.GULP_ICONS) + len(mac - m0), (
        f"الوجهاتُ التي يُنشئها الحقنُ ≠ ما يضيفه المرقِّع: {sorted(created ^ want)[:6]}")
    dests = {d for _n, d, _f in B.BRANDING_INJECT}
    assert created <= dests, f"وجهاتٌ «يُنشئها» الحقنُ ولا يحقنها: {sorted(created - dests)[:6]}"
    print(f"  ↳ {len(win)} أيقونةً في ويندوز و{len(mac)} في macOS = الجدولان؛ {len(created)} وجهةً يُنشئها الحقن")


def _mac_ext_icons(electron):
    """{امتداد: {أيقونات}} من استدعاءات ‎darwinBundleDocumentType(s)‎ في electron.ts (بعد نزع التعليقات). نصٌّ لا ملفّ."""
    import re
    electron = _strip_ts_comments(electron)
    out = {}
    for exts, icon in re.findall(r"darwinBundleDocumentType\(\s*\[([^\]]*)\]\s*,\s*'([^']+)'", electron):
        for x in re.findall(r"'([^']+)'", exts):
            out.setdefault(x.lower(), set()).add(icon.lower())
    for body, icon in re.findall(r"darwinBundleDocumentTypes\(\s*\{(.*?)\}\s*,\s*'([^']+)'\s*\)", electron, re.S):
        for v in re.findall(r"'[^']+'\s*:\s*(\[[^\]]*\]|'[^']+')", body):
            for x in re.findall(r"'([^']+)'", v):
                out.setdefault(x.lower(), set()).add(icon.lower())
    return out


def _iss_ext_icons(iss):
    """{امتداد بلا نقطة: أيقونة} من أسطر DefaultIcon في code.iss. نصٌّ لا ملفّ."""
    import re
    return {e.lower(): i for e, i in re.findall(
        r'Software\\Classes\\\{#RegValueName\}\.([\w.+-]+)\\DefaultIcon"; ValueType: string; '
        r'ValueName: ""; ValueData: "[^"]*\\resources\\win32\\([\w-]+)\.ico"', iss)}


# فروقٌ من المنبع نفسِه بين المنصّتين، بزوجها بالضبط (أيُّ تغيّرٍ فيها يُحمِّر): ملفُّ مساحة العمل بشعار التطبيق في
# ويندوز، و‎.ipynb‎ بأيقونة Python في ويندوز لأنّ المنبعَ لا يشحن ipynb.ico (‏BRANDING_FILETYPES_MAC وحدَه فيه ipynb).
_EXT_ICON_PLATFORM_DIFF = {"code-workspace": ("code", "default"), "ipynb": ("python", "ipynb")}


def _ext_icon_errors(iss_map, mac_map, allow=_EXT_ICON_PLATFORM_DIFF):
    """امتدادٌ في نوعين على macOS (يختار LaunchServices أحدَهما اعتباطًا)، وامتدادٌ يقرنه ويندوز بأيقونةٍ وmacOS بأخرى
    (جدولان كُتبا مستقلَّين في build/patch_filetype_icons.py: ‏WIN_ICONS و_DARWIN_ADD — كلٌّ رقيبُ الآخر)."""
    errs = [f"‎.{e}‎ في macOS بأيقونتين: {'/'.join(sorted(i))}" for e, i in sorted(mac_map.items()) if len(i) > 1]
    errs += [f"‎.{e}‎ ⇐ ويندوز {w} وmacOS {next(iter(mac_map[e]))}" for e, w in sorted(iss_map.items())
             if len(mac_map.get(e, ())) == 1 and w not in mac_map[e] and allow.get(e) != (w, next(iter(mac_map[e])))]
    errs += [f"استثناءٌ لم يعد قائمًا: ‎.{e}‎ ⇐ ويندوز {iss_map.get(e)} وmacOS {'/'.join(sorted(mac_map.get(e, ())))} "
             f"(المتوقَّع {w}/{m}) — حدِّث _EXT_ICON_PLATFORM_DIFF" for e, (w, m) in sorted(allow.items())
             if (iss_map.get(e), mac_map.get(e)) != (w, {m})]
    return errs


@check("كلُّ امتدادٍ بأيقونةٍ واحدة: لا امتدادَ في نوعين على macOS، ولا امتدادَ يقرنه ويندوز بأيقونةٍ وmacOS بأخرى (اللقطة المُرقَّعة)")
def _filetype_ext_icons_agree():
    patched = _filetype_patched_snapshot()
    iss_map = _iss_ext_icons(patched["build/win32/code.iss"])
    mac_map = _mac_ext_icons(patched["build/lib/electron.ts"])
    shared = set(iss_map) & set(mac_map)
    assert len(shared) > 100, f"المحلّلان لا يريان إلّا {len(shared)} امتدادًا مشتركًا — تغيّر شكلُ code.iss أو electron.ts؟"
    errs = _ext_icon_errors(iss_map, mac_map)
    assert not errs, ("أيقونةُ امتدادٍ متناقضة: " + " · ".join(errs[:6])
                      + (f" …و{len(errs) - 6} غيرُها" if len(errs) > 6 else "")
                      + " — صحِّح WIN_ICONS أو _DARWIN_ADD أو تعديلاتِ مصفوفة default في build/patch_filetype_icons.py")
    # اختبارٌ ذاتيّ: أيقونةٌ مشحونةٌ لكنّها خطأ (‏.pm ⇐ php) تُحمِّر، وامتدادٌ بقي في مصفوفة default يُحمِّر.
    assert iss_map.get("pm") == "perl", "مرساةُ ‎.pm‎ في الاختبار الذاتيّ تغيّرت — حدِّثها"
    assert any(".pm" in e for e in _ext_icon_errors({**iss_map, "pm": "php"}, mac_map)), (
        "امتدادٌ بأيقونةٍ مشحونةٍ خاطئة (‏.pm ⇐ php) يمرّ بلا إنذار")
    dup = {**mac_map, "hbs": mac_map["hbs"] | {"default"}}
    assert any("بأيقونتين" in e for e in _ext_icon_errors(iss_map, dup)), "امتدادٌ في نوعين على macOS يمرّ بلا إنذار"
    raw = _read(os.path.join(ROOT, "tests", "apply", "snapshot", "build", "lib", "electron.ts"))
    before = set(_mac_ext_icons(raw))
    assert before == set(mac_map), (
        "امتداداتُ Info.plist بعد الترقيع غيرُ امتداداتِه قبله: أسقط " + (", ".join(sorted(before - set(mac_map))) or "—")
        + " · أضاف " + (", ".join(sorted(set(mac_map) - before)) or "—")
        + " — راجِع _DARWIN_MOVE و_DARWIN_ADD في build/patch_filetype_icons.py (خطأٌ إملائيٌّ في امتداد؟)")
    typo = _mac_ext_icons(patched["build/lib/electron.ts"].replace("['fsx', 'fsscript'], 'fsharp'", "['fsx', 'fscript'], 'fsharp'", 1))
    assert set(typo) != set(mac_map) and len(typo) == len(mac_map), (
        "مرساةُ F# script في الاختبار الذاتيّ تغيّرت — حدِّثها (امتدادٌ مُصحَّفٌ يُبقي العددَ ويُسقط اقترانًا)")
    print(f"  ↳ {len(shared)} امتدادًا مشتركًا بأيقونةٍ واحدة")


@check("مِجَسُّ L2 لسجلّ ويندوز (code.iss) يعضّ: لقطةٌ غيرُ مُرقَّعة · امتدادٌ يعود إلى default · أيقونةٌ لا تُشحن")
def _l2_iss_registry_selftest():
    import importlib.util
    import io
    spec = importlib.util.spec_from_file_location("_l2_ci_iss", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(L2)
    spec = importlib.util.spec_from_file_location("_ft_icons_l2", os.path.join(BUILD, "patch_filetype_icons.py"))
    ft = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ft)
    shipped = set(B.BRANDING_FILETYPES_WIN) | {"code"}
    iss = _filetype_patched_snapshot()["build/win32/code.iss"]
    assert not L2._iss_registry_errors(iss, ft.WIN_ICONS, shipped), (
        "مِجَسُّ L2 يرفض سجلَّ ويندوز في لقطة المنبع المُرقَّعة: " + " · ".join(L2._iss_registry_errors(iss, ft.WIN_ICONS, shipped)[:3]))
    raw = _read(os.path.join(ROOT, "tests", "apply", "snapshot", "build", "win32", "code.iss"))
    assert len(L2._iss_registry_errors(raw, ft.WIN_ICONS, shipped)) == len(ft.WIN_ICONS), (
        "مِجَسُّ L2 لا يرى كلَّ امتدادٍ في code.iss غيرِ المُرقَّع على default")
    rs = "}.rs\\DefaultIcon"
    k = iss.index(rs)
    back = iss[:k] + iss[k:].replace("\\win32\\rust.ico", "\\win32\\default.ico", 1)
    assert back != iss and L2._iss_registry_errors(back, ft.WIN_ICONS, shipped), "امتدادٌ عاد إلى default يمرّ في مِجَسّ L2"
    gone = L2._iss_registry_errors(iss, ft.WIN_ICONS, shipped - {"rust"})
    assert any("لا تُشحن" in e for e in gone), "سجلٌّ يشير إلى أيقونةٍ لا تُشحن يمرّ في مِجَسّ L2"
    print(f"  ↳ {len(ft.WIN_ICONS)} امتدادًا في اللقطة المُرقَّعة")


@check("مِجَسُّ L2 لأيقونات أنواع الملفّات في macOS يعضّ على حزمٍ وهميّة (سليمة · غيرُ مقروءة · VSCodium · أيقونةُ نوعٍ آخر · غياب)")
def _l2_mac_filetypes_selftest():
    import contextlib
    import importlib.util
    import io
    import plistlib
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    rows = list(B.BRANDING_MAC_FILETYPES)
    tmp = tempfile.mkdtemp()
    try:
        res = os.path.join(tmp, "Resources")
        os.makedirs(res)
        plist = os.path.join(tmp, "Info.plist")

        def write_plist(names):
            with open(plist, "wb") as f:
                plistlib.dump({"CFBundleDocumentTypes": [{"CFBundleTypeIconFile": n} for n in names]}, f)

        def good():
            write_plist([n for _s, n in rows])
            for s_, n in rows:
                shutil.copy(os.path.join(ROOT, *s_.split("/")), os.path.join(res, n))

        def ok():
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._mac_doc_icons(plist, res, rows)
                return True
            except AssertionError:
                return False
        good()
        assert ok(), "مِجَسّ L2 لأيقونات macOS يرفض الحزمةَ السليمة"
        for (s_, n), (other, _o) in ((rows[0], rows[-1]), (rows[-1], rows[0])):
            tp = os.path.join(res, n)
            for label, act in (
                    ("أيقونةً لا يقرؤها Info.plist", lambda: write_plist([x for _s, x in rows if x != n])),
                    ("أصلَ VSCodium", lambda: open(tp, "wb").write(b"icns\x00\x00\x00\x08")),
                    ("أيقونةَ نوعٍ آخر", lambda: shutil.copy(os.path.join(ROOT, *other.split("/")), tp)),
                    ("غيابَها", lambda: os.remove(tp))):
                good()
                act()
                assert not ok(), f"مِجَسّ L2 لأيقونات macOS يقبل في {n} {label}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لورقة الهويّة في نافذة الوكلاء يعضّ على حزمٍ وهميّة (ورقةٌ من جذرٍ آخر · حزمةٌ غائبة · بلا ورقة)")
def _l2_sessions_identity_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_sid", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    good_css = ".a{}" + L2._IDENTITY_SRC
    tmp = tempfile.mkdtemp()
    try:
        out, mout = os.path.join(tmp, "out"), os.path.join(tmp, "min")
        L2.OUT, L2.MIN_OUT, L2.JS, L2.TREE_REQUIRED = out, mout, os.path.join(out, "editor.js"), False

        def put(root, name, text="x"):
            p = os.path.join(root, *L2._SESSIONS_DIR, name) if name != "editor" else L2.JS
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)

        def ok():
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._sessions_identity_css()
                return True
            except AssertionError:
                return False
        e = L2._SESSIONS_ENTRY
        cases = (
            ("سليمة", True, [(out, e + ".js"), (out, e + ".css", good_css)]),
            ("بلا ورقة الهويّة", False, [(out, e + ".js"), (out, e + ".css", ".a{}")]),
            ("JS في الحزمة والورقةُ في ناتج التصغير وحدَه", False, [(out, e + ".js"), (mout, e + ".css", good_css)]),
            ("حزمةُ المحرّر بلا حزمة الوكلاء", False, [(out, "editor")]),
            ("لا حزمةَ أصلًا", True, []),
        )
        for label, want, files in cases:
            shutil.rmtree(out, ignore_errors=True)
            shutil.rmtree(mout, ignore_errors=True)
            for f in files:
                put(*f)
            assert ok() == want, f"مِجَسُّ L2 لورقة الهويّة في نافذة الوكلاء {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
        shutil.rmtree(out, ignore_errors=True)
        L2.TREE_REQUIRED = True
        assert not ok(), "مِجَسُّ L2 لورقة الهويّة في نافذة الوكلاء يتخطّى مع MIHRAB_REQUIRE_TREE=1"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


_MS_LOOPBACK_PATCHER = "build/patch_ms_loopback.py"
_MS_LOOPBACK_TARGET = "extensions/microsoft-authentication/src/node/loopbackTemplate.ts"
_MS_LOOPBACK_VSCODE_PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAJYAAACW"


def _ms_loopback_module():
    import importlib.util
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(
            "_mihrab_patch_ms_loopback", os.path.join(ROOT, *_MS_LOOPBACK_PATCHER.split("/")))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = _dwb
    return mod


def _ms_loopback_errors(patched):
    """أخطاءُ قالبٍ مرقَّع: شعارُ VS Code ورابطُه ونصُّه غائبة، وقوسُ محراب واسمُه وموقعُه حاضرةٌ مرّةً واحدة."""
    import base64
    errs = []
    with open(os.path.join(ROOT, *B.BRANDING_MS_LOOPBACK_LOGO.split("/")), "rb") as f:
        uri = "data:image/svg+xml;base64," + base64.b64encode(f.read()).decode("ascii")
    site, name, loc = _urls_mod().get("site"), _product()["nameLong"], _product()["defaultLocale"]
    for bad, what in ((_MS_LOOPBACK_VSCODE_PNG, "شعارُ VS Code (‏PNG المضمَّن)"),
                      ("code.visualstudio.com", "رابطُ code.visualstudio.com"),
                      ("Visual Studio Code", "نصُّ «Visual Studio Code»")):
        if bad in patched:
            errs.append(f"{what} باقٍ في القالب المرقَّع")
    for good, what in ((f"url('{uri}')", f"قوسُ محراب ({B.BRANDING_MS_LOOPBACK_LOGO}) خلفيّةً لرابط الرأس"),
                       (f'<a class="branding" href="{site}">', f"رابطُ الرأس إلى موقع محراب ({site})")):
        if patched.count(good) != 1:
            errs.append(f"{what}: وقع {patched.count(good)} مرّةً لا مرّةً واحدة")
    if not re.search(r'<a class="branding"[^>]*>\s*' + re.escape(f'<span lang="{loc}">{name}</span>') + r"\s*</a>",
                     patched):
        errs.append(f"نصُّ رابط الرأس ليس اسمَ المنتج («{name}») في ‎<span lang=\"{loc}\">‎")
    return errs


@check("صفحةُ دخول Microsoft [BR-08]: المرقِّعُ في الخطّة، ويبدّل في اللقطة شعارَ VS Code ونصَّه ورابطَه، ومرّتين كمرّة")
def _ms_loopback_wired():
    import tempfile
    step = ("patcher", _MS_LOOPBACK_PATCHER, _MS_LOOPBACK_TARGET)
    assert step in list(M.APPLY_STEPS), f"لا خطوةَ {step} في APPLY_STEPS — صفحةُ دخول Microsoft بهويّة VS Code [BR-08]"
    mod = _ms_loopback_module()
    # قوسٌ مملوءٌ لا خطّيّ: يُرسم ‎24px‎ على ‎#2C2C32‎، فخطٌّ ‎≈1.2px‎ يهبط بالتنعيم دون ‎3:1‎ [BR-08 · WCAG 1.4.11].
    logo = _read(os.path.join(ROOT, *B.BRANDING_MS_LOOPBACK_LOGO.split("/")))
    assert "stroke" not in logo and 'fill="#' in logo, (
        f"شعارُ صفحة Microsoft ({B.BRANDING_MS_LOOPBACK_LOGO}) خطّيٌّ أو بلا تعبئة — يُرسم ‎24px‎ على ‎#2C2C32‎ "
        "فيهبط خطُّه دون ‎3:1‎ [BR-08]")
    assert mod.logo() == B.BRANDING_MS_LOOPBACK_LOGO, f"المرقِّعُ لا يقرأ الشعارَ من BRANDING_MS_LOOPBACK_LOGO ({mod.logo()})"
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_MS_LOOPBACK_TARGET.split("/")))
    assert _ms_loopback_errors(snap), "اللقطةُ نفسُها تجتاز فحصَ القالب المرقَّع — الفحصُ لا يعضّ"
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "loopbackTemplate.ts")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(snap)
        texts = []
        for _ in range(2):
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, _MS_LOOPBACK_PATCHER), path],
                               capture_output=True)
            assert r.returncode == 0, (
                f"{_MS_LOOPBACK_PATCHER} فشل على اللقطة: {r.stderr.decode('utf-8', 'replace')[:200]}")
            texts.append(_read(path))
    errs = _ms_loopback_errors(texts[0])
    assert not errs, "قالبُ Microsoft المرقَّع [BR-08]: " + " · ".join(errs)
    assert texts[0] == texts[1], f"{_MS_LOOPBACK_PATCHER} غيّر القالبَ في تشغيله الثاني — ليس idempotent"
    # ما لم يُقرأ لا يُرقَّع: موضعٌ مكرّرٌ أو غائبٌ في قالبٍ تغيّر يُفشل المرقِّعَ لا يُرقَّع نصفُه.
    for label, broken in (("صورةٌ ثانية", snap.replace("background-size: 24px;",
                                                       "background-size: 24px;\nbackground: url('data:image/png;base64,AAAA');", 1)),
                          ("بلا رابط code.visualstudio.com", snap.replace('href="https://code.visualstudio.com/"', 'href="#"')),
                          ("نصٌّ آخرُ في الرابط", snap.replace("Visual Studio Code", "VS Code", 1))):
        assert broken != snap, f"حالةُ «{label}» لم تغيّر اللقطة — تغيّر القالبُ في المنبع؟"
        _t, err = mod.patch(broken)
        assert err, f"{_MS_LOOPBACK_PATCHER} يرقّع قالبًا فيه «{label}» بدل أن يفشل"
    # قيمةٌ تكسر القالب (نصَّ TS أو HTML) تُفشل المرقِّعَ لا الصفحةَ في المتصفّح بعد الدخول.
    for fn, value in (("name", "محراب`x"), ("name", "a${b}"), ("site", 'https://x/"><b>'), ("lang", "")):
        saved = getattr(mod, fn)
        setattr(mod, fn, lambda v=value: v)
        try:
            _t, err = mod.patch(snap)
        finally:
            setattr(mod, fn, saved)
        assert err, f"{_MS_LOOPBACK_PATCHER} يُدرج {fn}()=«{value}» في القالب بدل أن يفشل"
    inj = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    # ‏مسجَّلٌ بـ@check وبالاسم كاملًا — سلسلةٌ جزئيّة يرضيها ‎_ms_loopback_shipped_off‎ أيضًا.
    assert re.search(r"^@check\(.*\)\ndef _ms_loopback_shipped\(\):", inj, re.M), \
        "لا شاهدَ L2 لصفحة دخول Microsoft في check_injected.py [BR-08]"


@check("مِجَسُّ L2 لصفحة دخول Microsoft يعضّ على حزمٍ وهميّة (مرقَّعة · مهرَّبة · منبعيّة · رابطٌ آخر · غياب)")
def _l2_ms_loopback_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_msl", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_MS_LOOPBACK_TARGET.split("/")))
    patched, err = _ms_loopback_module().patch(snap)
    assert not err, err

    def esc(s):   # ‏esbuild بلا charset: غيرُ ASCII ‎\uXXXX‎
        return "".join(c if ord(c) < 128 else "\\u%04x" % ord(c) for c in s)

    def bundle(t):
        return "var a=1;const loopbackTemplate=`" + t + "`;module.exports={a};"
    tmp = tempfile.mkdtemp()
    try:
        L2.APP = tmp
        js = os.path.join(tmp, *L2._MS_LOOPBACK_BUNDLE.split("/"))

        def ok(text):
            shutil.rmtree(os.path.join(tmp, "extensions"), ignore_errors=True)
            if text is not None:
                os.makedirs(os.path.dirname(js), exist_ok=True)
                with open(js, "w", encoding="utf-8") as f:
                    f.write(text)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._ms_loopback_shipped()
                return True
            except AssertionError:
                return False
        site = _urls_mod().get("site")
        cases = (
            ("مرقَّعة مهرَّبة (كما يكتبها esbuild)", True, bundle(esc(patched))),
            ("مرقَّعة بعربيّةٍ حرفيّة", True, bundle(patched)),
            ("قالبُ المنبع", False, bundle(snap)),
            ("رابطُ الرأس إلى غير موقع محراب", False,
             bundle(esc(patched.replace(f'href="{site}"', 'href="https://example.org/"')))),
            ("الشعارُ مرّتين", False, bundle(esc(patched)) + bundle(esc(patched))),
            ("لا حزمة", False, None),
        )
        for label, want, text in cases:
            assert ok(text) == want, f"مِجَسُّ L2 لصفحة دخول Microsoft {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


_GITHUB_HALO_PATCHER = "build/patch_github_auth_halo.py"
_GITHUB_HALO_TARGET = "extensions/github-authentication/media/auth.css"
# لونا هالة المنبع بأيّ صيغة (‏rgba/rgb بفواصل أو مسافات، أو سداسيّ).
_GITHUB_HALO_VSCODE = re.compile(r"rgba?\(\s*0\s*[,\s]\s*122\s*[,\s]\s*204\b|rgba?\(\s*36\s*[,\s]\s*191\s*[,\s]\s*165\b"
                   r"|#007acc(?:[0-9a-f]{2})?\b|#24bfa5(?:[0-9a-f]{2})?\b", re.I)
_GITHUB_HALO_EXTRA = "\n.vscode-icon:hover {\n\tfilter: drop-shadow(0 8px 24px rgba(0,122,204,.4));\n}\n"


def _github_halo_module():
    import importlib.util
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(
            "_mihrab_patch_github_auth_halo", os.path.join(ROOT, *_GITHUB_HALO_PATCHER.split("/")))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = _dwb
    return mod


def _github_halo_errors(patched):
    """أخطاءُ ورقةٍ مرقَّعة: لونا هالة VS Code غائبان، والمتغيّراتُ الثمانية بتيل القوس، وقاعدةُ تقليل الحركة حاضرة."""
    errs = []
    css = re.sub(r"\s+", " ", patched)
    left = _GITHUB_HALO_VSCODE.search(css)
    if left:
        errs.append(f"لونُ هالة VS Code «{left.group(0)}» باقٍ")
    h = B.BRANDING_GITHUB_AUTH_HALO
    teal = ", ".join(str(int(h[i:i + 2], 16)) for i in (1, 3, 5))
    for p in ("", "insiders-"):
        for n in (0, 50, 70, 100):
            got = len(re.findall(rf"--vscode-{p}filter-{n}: drop-shadow\([^;()]*rgba\({re.escape(teal)},", css))
            if got != 1:
                errs.append(f"--vscode-{p}filter-{n} بتيل القوس ‏rgba({teal}, …): {got} لا 1")
    if not re.search(r"@media \(prefers-reduced-motion: reduce\) \{ \.vscode-icon \{ animation: none; "
                     r"filter: var\(--vscode-filter-100\); \} \}", css):
        errs.append("لا قاعدةَ prefers-reduced-motion تُوقف الحركةَ وتُبقي الهالةَ كاملة")
    return errs


@check("هالةُ صفحة دخول GitHub [BR-08]: المرقِّعُ في الخطّة، ويلوّن في اللقطة الهالةَ بتيل القوس ويضيف تقليلَ الحركة، ومرّتين كمرّة")
def _github_halo_wired():
    import tempfile
    step = ("patcher", _GITHUB_HALO_PATCHER, _GITHUB_HALO_TARGET)
    assert step in list(M.APPLY_STEPS), f"لا خطوةَ {step} في APPLY_STEPS — هالةُ صفحة GitHub بأزرق VS Code [BR-08]"
    mod = _github_halo_module()
    # الهالةُ امتدادُ القوس: لونُها لونُ خطِّ الشعار الذي تحيط به (‏code-icon.svg في الصفحة).
    logo_src = [s_ for s_, d in B.BRANDING_AUTH_ASSETS if d.endswith("/code-icon.svg")]
    assert len(logo_src) == 1, f"لا صفَّ code-icon.svg واحدًا في BRANDING_AUTH_ASSETS: {logo_src}"
    strokes = {c.upper() for c in re.findall(r'stroke="(#[0-9A-Fa-f]{6})"', _read(os.path.join(ROOT, *logo_src[0].split("/"))))}
    assert B.BRANDING_GITHUB_AUTH_HALO.upper() in strokes, (
        f"BRANDING_GITHUB_AUTH_HALO ({B.BRANDING_GITHUB_AUTH_HALO}) ليس لونَ خطِّ شعار الصفحة {logo_src[0]} "
        f"{sorted(strokes)} — هالةٌ بلونٍ ثانٍ حول القوس")
    assert mod.halo() == B.BRANDING_GITHUB_AUTH_HALO, f"المرقِّعُ لا يقرأ اللونَ من BRANDING_GITHUB_AUTH_HALO ({mod.halo()})"
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_GITHUB_HALO_TARGET.split("/")))
    assert _github_halo_errors(snap), "اللقطةُ نفسُها تجتاز فحصَ الورقة المرقَّعة — الفحصُ لا يعضّ"
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "auth.css")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(snap)
        texts = []
        for _ in range(2):
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, _GITHUB_HALO_PATCHER), path],
                               capture_output=True)
            assert r.returncode == 0, (
                f"{_GITHUB_HALO_PATCHER} فشل على اللقطة: {r.stderr.decode('utf-8', 'replace')[:200]}")
            texts.append(_read(path))
    errs = _github_halo_errors(texts[0])
    assert not errs, "ورقةُ GitHub المرقَّعة [BR-08]: " + " · ".join(errs)
    assert texts[0] == texts[1], f"{_GITHUB_HALO_PATCHER} غيّر الورقةَ في تشغيله الثاني — ليس idempotent"
    # ما لم يُقرأ لا يُرقَّع: متغيّرٌ غائبٌ أو مكرّر، أو قاعدةُ تقليل حركةٍ سلفًا، تُفشل المرقِّعَ لا تُرقِّع نصفَها.
    first = re.search(r"\t--vscode-filter-50:[^\n]*\n", snap).group(0)
    for label, broken in (("متغيّرٌ غائب", snap.replace(first, "", 1)),
                          ("متغيّرٌ مكرّر", snap.replace(first, first + first, 1)),
                          ("متغيّرٌ لا نعرفه", snap.replace(first, first + first.replace("filter-50", "filter-25"), 1)),
                          ("بلا .vscode-icon", snap.replace(".vscode-icon {", ".code-icon {", 1)),
                          ("تقليلُ حركةٍ سلفًا", snap + "\n@media (prefers-reduced-motion: reduce) {}\n"),
                          ("قاعدةٌ مضافة بأزرق VS Code", snap + _GITHUB_HALO_EXTRA)):
        assert broken != snap, f"حالةُ «{label}» لم تغيّر اللقطة — تغيّرت الورقةُ في المنبع؟"
        _t, err = mod.patch(broken)
        assert err, f"{_GITHUB_HALO_PATCHER} يرقّع ورقةً فيها «{label}» بدل أن يفشل"
    # اللونُ من halo() لا ثابتٌ في المرقِّع: لونٌ آخر صالحٌ يبلغ المتغيّراتِ الثمانية، ولونٌ ليس ‎#RRGGBB‎ يُفشله.
    saved = mod.halo
    try:
        mod.halo = lambda: "#123456"
        other, err = mod.patch(snap)
        mod.halo = lambda: "teal"
        _t, bad = mod.patch(snap)
    finally:
        mod.halo = saved
    assert not err and other.count("rgba(18, 52, 86,") == 8, (
        f"{_GITHUB_HALO_PATCHER} لا يقرأ اللونَ من halo(): ‎#123456‎ بلغ {other.count('rgba(18, 52, 86,')} متغيّرًا لا 8 ({err})")
    assert bad, f"{_GITHUB_HALO_PATCHER} يقبل لونًا ليس ‎#RRGGBB‎ بدل أن يفشل"
    inj = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    assert re.search(r"^@check\(.*\)\ndef _github_auth_halo_shipped\(\):", inj, re.M), \
        "لا شاهدَ L2 لهالة صفحة GitHub في check_injected.py [BR-08]"


@check("مِجَسُّ L2 لهالة صفحة GitHub يعضّ على حزمٍ وهميّة (مرقَّعة · CRLF · منبعيّة · بلا تقليل حركة · غياب)")
def _l2_github_halo_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_gh", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_GITHUB_HALO_TARGET.split("/")))
    patched, err = _github_halo_module().patch(snap)
    assert not err, err
    tmp = tempfile.mkdtemp()
    try:
        L2.APP = tmp
        css = os.path.join(tmp, *L2._GITHUB_AUTH_CSS.split("/"))

        def ok(text):
            shutil.rmtree(os.path.join(tmp, "extensions"), ignore_errors=True)
            if text is not None:
                os.makedirs(os.path.dirname(css), exist_ok=True)
                with open(css, "w", encoding="utf-8", newline="") as f:
                    f.write(text)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._github_auth_halo_shipped()
                return True
            except AssertionError:
                return False
        no_motion = patched[:patched.index("/* mihrab-github-halo */")] + "/* mihrab-github-halo */\n"
        cases = (
            ("مرقَّعة", True, patched),
            ("مرقَّعة بنهايات CRLF (‏Windows)", True, patched.replace("\n", "\r\n")),
            ("ورقةُ المنبع", False, snap),
            ("الوسمُ بلا قاعدة تقليل الحركة", False, no_motion),
            ("فرعُ insiders بلونه الأصليّ", False,
             re.sub(r"(--vscode-insiders-filter-100:[^;]*rgba\()[^,]+,[^,]+,[^,]+", r"\g<1>36, 191, 165", patched)),
            ("قاعدةٌ مضافة بأزرق VS Code (‏rgba بلا مسافات)", False, patched + _GITHUB_HALO_EXTRA),
            ("لا ورقة", False, None),
        )
        for label, want, text in cases:
            assert ok(text) == want, f"مِجَسُّ L2 لهالة صفحة GitHub {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # تعبيرُ لون VS Code مكتوبٌ في ثلاثة مواضع عمدًا (المرقِّعُ وL0 وL2 مستقلّة): توسيعُ واحدٍ يُلزم الباقيَين.
    forms = {"المرقِّع": _github_halo_module().VSCODE, "L0": _GITHUB_HALO_VSCODE, "L2": L2._GITHUB_HALO_VSCODE}
    drift = {k: (r.pattern, r.flags) for k, r in forms.items()}
    assert len(set(drift.values())) == 1, (
        "تعبيرُ لون VS Code يختلف بين المرقِّع وL0 وL2 — ما يرفضه المرقِّعُ غيرُ ما يقيسه الفحص: "
        + " · ".join(f"{k}: {v[0][:60]}…" for k, v in drift.items()))


@check("مِجَسّا L2 لأصول الوكلاء وصفحة GitHub يعضّان على حزمٍ وهميّة، صفًّا صفًّا (سليمة · أصلُ VSCodium · تبديل · غياب)")
def _l2_sessions_auth_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # أصلُ VSCodium: علامةٌ مملوءةٌ بأزرق VS Code (لا لونَ من ألوان قوسنا).
    upstream = b'<svg xmlns="http://www.w3.org/2000/svg"><path fill="#0065A9" d="M0 0h16v16z"/></svg>'
    rows = [(s_, d) for s_, d in B.BRANDING_SESSIONS_ASSETS
            if d.startswith(L2._SESSIONS_MEDIA) and d.rsplit("/", 1)[-1].startswith("sessions-")]
    tmp = tempfile.mkdtemp()
    try:
        app = os.path.join(tmp, "resources", "app")
        media = os.path.join(app, "out", "media")
        os.makedirs(media)
        L2.APP, L2.OUT_MEDIA = app, media

        def ok(fn):
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    fn()
                return True
            except AssertionError:
                return False

        def put(src, dest_path):
            os.makedirs(os.path.dirname(dest_path), exist_ok=True)
            shutil.copy(os.path.join(ROOT, *src.split("/")), dest_path)

        def sessions_good():
            for s_, d in rows:
                put(s_, os.path.join(media, d.rsplit("/", 1)[-1]))

        def auth_good():
            for s_, d in B.BRANDING_AUTH_ASSETS:
                put(s_, os.path.join(app, *d.split("/")))
        sessions_good()
        auth_good()
        assert ok(L2._sessions_media_svgs), "مِجَسّ L2 لأصول الوكلاء يرفض الحزمةَ السليمة"
        assert ok(L2._github_auth_media), "مِجَسّ L2 لصفحة GitHub يرفض الحزمةَ السليمة"
        srcs = [s_ for s_, _d in rows]
        for s_, d in rows:
            name = d.rsplit("/", 1)[-1]
            tp = os.path.join(media, name)
            other = next(x for x in srcs if L2._arch_colors(L2._readtext(os.path.join(ROOT, *x.split("/"))))
                         != L2._arch_colors(L2._readtext(os.path.join(ROOT, *s_.split("/")))))
            src_text = L2._readtext(os.path.join(ROOT, *s_.split("/")))
            c0 = sorted(L2._arch_colors(src_text))[0]
            # أصلٌ يشمل ألوانَ المصدر ويزيد (أيقونةُ التطبيق في خانة الزرّ)، والمصدرُ نفسُه بلونٍ واحدٍ مغيَّر.
            wider = src_text + '<path fill="#A87A22" d="M0 0"/>'
            recolored = src_text.replace(c0, "#123456").replace(c0.upper(), "#123456")
            for label, act in (("أصلَ VSCodium", lambda: open(tp, "wb").write(upstream)),
                               ("أصلًا آخر من أصولنا", lambda: put(other, tp)),
                               ("أصلًا تشمل ألوانُه ألوانَ المصدر", lambda: open(tp, "w", encoding="utf-8").write(wider)),
                               ("المصدرَ بلونٍ مغيَّر", lambda: open(tp, "w", encoding="utf-8").write(recolored)),
                               ("غيابَه", lambda: os.remove(tp))):
                sessions_good()
                act()
                assert not ok(L2._sessions_media_svgs), f"مِجَسّ L2 لأصول الوكلاء يقبل في {name} {label}"
        sessions_good()
        for s_, d in B.BRANDING_AUTH_ASSETS:
            tp = os.path.join(app, *d.split("/"))
            with open(os.path.join(ROOT, *s_.split("/")), "rb") as f:
                flip = bytearray(f.read())
            flip[len(flip) // 2] ^= 0xFF
            for label, act in (("بايتًا مغيَّرًا", lambda: open(tp, "wb").write(bytes(flip))),
                               ("غيابَه", lambda: os.remove(tp))):
                auth_good()
                act()
                assert not ok(L2._github_auth_media), f"مِجَسّ L2 لصفحة GitHub يقبل في {d} {label}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لأيقونة لينكس/macOS يعضّ على حزمٍ وهميّة (سليمة · شعارٌ آخر · غائبة)")
def _l2_linux_mac_icon_selftest():
    import importlib.util
    import platform
    import plistlib
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    good = os.path.join(ROOT, *B.BRANDING_LINUX_SOURCE.split("/"))
    good_icns = os.path.join(ROOT, *B.BRANDING_MAC_SOURCE.split("/"))
    other = os.path.join(ROOT, "assets", "branding", "logo", "mihrab-mark-dark-256.png")
    real_system, tmp = platform.system, tempfile.mkdtemp()
    try:
        def verdict(sysname, dist):
            import contextlib
            import io
            platform.system = lambda: sysname
            L2.DIST, L2.APP = dist, os.path.join(dist, "resources", "app")
            try:
                with contextlib.redirect_stdout(io.StringIO()):  # «↳ لينكس: …» قياسٌ وهميّ لا يُطبع
                    L2._linux_mac_icon()
                return "pass"
            except L2._Skip:
                return "skip"
            except AssertionError:
                return "fail"
        lin = os.path.join(tmp, "lin")
        png = os.path.join(lin, "resources", "app", "resources", "linux", "code.png")
        os.makedirs(os.path.dirname(png))
        shutil.copy(good, png)
        assert verdict("Linux", lin) == "pass", "مِجَسّ لينكس يرفض الحزمةَ السليمة"
        shutil.copy(other, png)
        assert verdict("Linux", lin) == "fail", "مِجَسّ لينكس يقبل شعارًا آخر"
        with open(good, "rb") as f:
            flip = bytearray(f.read())
        flip[len(flip) // 2] ^= 0xFF  # الطولُ نفسُه والبدايةُ نفسُها: المقارنةُ بالمحتوى كلِّه
        with open(png, "wb") as f:
            f.write(flip)
        assert verdict("Linux", lin) == "fail", "مِجَسّ لينكس يقبل ملفًّا بالطول نفسه ومحتوًى آخر"
        os.remove(png)
        assert verdict("Linux", lin) == "fail", "مِجَسّ لينكس يقبل غيابَ code.png"
        mac = os.path.join(tmp, "mac")
        os.makedirs(os.path.join(mac, "Resources"))
        with open(os.path.join(mac, "Info.plist"), "wb") as f:
            plistlib.dump({"CFBundleIconFile": "اسمٌ-من-plist.icns"}, f)
        icns = os.path.join(mac, "Resources", "اسمٌ-من-plist.icns")
        for src, want in ((good_icns, "pass"), (other, "fail")):
            shutil.copy(src, icns)
            assert verdict("Darwin", mac) == want, f"مِجَسّ macOS: {os.path.basename(src)} ⇒ {want} متوقَّعًا"
        with open(good_icns, "rb") as f:
            flip = bytearray(f.read())
        flip[len(flip) // 2] ^= 0xFF
        with open(icns, "wb") as g:
            g.write(flip)
        assert verdict("Darwin", mac) == "fail", "مِجَسّ macOS يقبل ‎.icns‎ بالطول نفسه ومحتوًى آخر"
        with open(icns, "r+b") as g:
            g.truncate(100)
        assert verdict("Darwin", mac) == "fail", "مِجَسّ macOS يقبل ‎.icns‎ مبتورًا"
        assert verdict("Windows", lin) == "skip", "مِجَسّ لينكس/macOS على ويندوز لا يُعلَن تخطّيًا"
    finally:
        platform.system = real_system
        shutil.rmtree(tmp, ignore_errors=True)


@check("كتلةُ حقن الهويّة = BRANDING_INJECT سطرًا سطرًا (الاسم · الوجهة · القاتل · الشرط)، وجداولُ الوجهات مشتقّةٌ منه")
def _branding_inject_table():
    body = _read(os.path.join(BUILD, "patch_bundle_extensions.py"))
    lines, outside, before = _inject_parts(body, split=True)
    errs = _inject_table_errors(lines, B.BRANDING_INJECT, outside, before)
    # والقالبُ الذي يكتبه المرقِّع هو المقروءُ هنا: تعديلُه في بايثون بعد تعريفه (‏replace…) لا يُرى في المصدر.
    import importlib.util
    spec = importlib.util.spec_from_file_location("_mihrab_pbe", os.path.join(BUILD, "patch_bundle_extensions.py"))
    PB = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(PB)
    errs += _inject_module_errors(PB._INJECT_TEMPLATE, PB.INJECT, PB.VERSION_MARK, body)
    errs += _branding_consistency_errors(*_branding_tables_args())
    errs += _win32_partition_errors(B.BRANDING_ASSETS, B.BRANDING_WIN32_TREE)
    errs += _linux_tree_errors(B.BRANDING_STAGE, B.BRANDING_INJECT, B.BRANDING_LINUX_TREE)
    errs += _auth_tree_errors(B.BRANDING_STAGE, B.BRANDING_INJECT, B.BRANDING_AUTH_ASSETS)
    errs += _mac_tree_errors(B.BRANDING_STAGE, B.BRANDING_INJECT, B.BRANDING_MAC_FILETYPES)
    assert not errs, " · ".join(errs)


_STAGE_FIXED = ('BRAND_SRC="$ROOT/assets/branding"', 'BRAND_STAGE="$UP/.mihrab-branding"',
                'rm -rf "$BRAND_STAGE"; mkdir -p "$BRAND_STAGE"')


def _stage_errors(lines):
    """(أخطاء، المفحوصُ بـ[[ -f ]]، أزواجُ (مصدر، اسم)) لكتلة التجهيز في build.sh. أسطرٌ لا ملفّ.

    كلُّ سطرٍ يذكر `$BRAND_SRC` أو `$BRAND_STAGE` يُطابَق **كاملًا** بأحد أشكالٍ معروفة، فلا يمرّ سطرٌ
    معطَّل (‏`: …`، ‏`echo cp …`) ولا `|| true`. ومجلّدُ التجهيز هو الذي يقرؤه الحقن
    (‏`.mihrab-branding`) ويُنشأ قبل النسخ. والمشروطُ تحت شرطٍ واحدٍ بمصدره هو."""
    import re
    errs, tested, pairs = [], set(), set()
    one = re.compile(r'^\[\[ -f "\$BRAND_SRC/([^"]+)" \]\] && cp -f "\$BRAND_SRC/([^"]+)" "\$BRAND_STAGE/([^"]+)"$')
    ifl = re.compile(r'^if \[\[ -f "\$BRAND_SRC/([^"]+)" \]\]; then$')
    cpl = re.compile(r'^cp -f "\$BRAND_SRC/([^"]+)" "\$BRAND_STAGE/([^"]+)"$')
    for_re = re.compile(r"^for (\w+) in ([\w. -]+?);\s*do$")
    stack, fixed, assigns, order = [], {f: 0 for f in _STAGE_FIXED}, [], []
    for ln in lines:
        t = ln.strip()
        if not t:
            continue
        if t.startswith("BRAND_STAGE="):
            assigns.append(t)
        if t in fixed:
            fixed[t] += 1
            order.append(t)
            if stack:
                errs.append(f"سطرُ مجلّد التجهيز داخل حلقةٍ أو شرط: {t}")
            continue
        m = for_re.match(t)
        if m:
            stack.append(("for", m.group(1), m.group(2).split()))
            continue
        m = ifl.match(t)
        if m:
            stack.append(("if", m.group(1)))
            continue
        if t in ("done", "fi"):
            if stack and stack[-1][0] == ("for" if t == "done" else "if"):
                stack.pop()
            else:
                errs.append(f"«{t}» بلا ما يغلقه في كتلة التجهيز")
            continue
        loops = {f[1]: f[2] for f in stack if f[0] == "for"}
        ifs = [f[1] for f in stack if f[0] == "if"]
        m = one.match(t)
        if m:
            if m.group(1) != m.group(2):
                errs.append(f"سطرُ تجهيزٍ يفحص {m.group(1)} وينسخ {m.group(2)}: {t}")
            if ifs:
                errs.append(f"سطرُ تجهيزٍ تحت شرطٍ آخر {ifs}: {t}")
            for x, _x2, y in _sh_expand(loops, m.group(1), m.group(2), m.group(3)):
                tested.add(x)
                pairs.add((x, y))
            continue
        m = cpl.match(t)
        if m:
            if ifs != [m.group(1)]:
                errs.append(f"نسخٌ من {m.group(1)} تحت الشروط {ifs} لا تحت ‎[[ -f ]]‎ مصدرِه وحده: {t}")
            for x, y in _sh_expand(loops, m.group(1), m.group(2)):
                tested.add(x)
                pairs.add((x, y))
            continue
        if re.match(r'^echo "[^"]*"$', t) or t.startswith("BRAND_STAGE="):
            continue  # ‏echo مقبول؛ وإسنادُ BRAND_STAGE غيرُ الحرفيّ له رسالتُه الدقيقة أدناه
        # قائمةٌ بيضاء: ما لم يكن شكلًا معروفًا فخطأ (مجموعةٌ مشروطة، إسنادٌ ثانٍ، rm، …).
        errs.append(f"سطرُ تجهيزٍ بشكلٍ غير معروف (معطَّل، أو `|| true`، أو مجلّدٌ آخر، أو شرطٌ يلفّه؟): {t}"
                    f"{_STAGE_WHERE}")
    if fixed[_STAGE_FIXED[1]] == 0:
        errs.append(f"BRAND_STAGE يجب أن يكون \"$UP/.mihrab-branding\" حرفيًّا (الحقنُ يقرأ ../.mihrab-branding)؛ "
                    f"وُجد: {assigns or 'لا إسنادَ له'}{_STAGE_WHERE}")
    for f, n in fixed.items():
        if n > 1 or (n == 0 and f != _STAGE_FIXED[1]):
            errs.append(f"«{f}» يرد {n} مرّة في كتلة التجهيز والمطلوب مرّةٌ واحدة{_STAGE_WHERE}")
    if all(fixed.values()) and order.index(_STAGE_FIXED[2]) < order.index(_STAGE_FIXED[1]):
        errs.append(f"«{_STAGE_FIXED[2]}» قبل إسناد BRAND_STAGE{_STAGE_WHERE}")
    if stack:
        errs.append(f"كتلةٌ لم تُغلق في التجهيز: {[f[0] for f in stack]}")
    errs = [e if "(الكتلة:" in e or "(الجدول:" in e else e + _STAGE_WHERE for e in errs]
    return errs, tested, pairs


_STAGE_START, _STAGE_END = 'BRAND_SRC="$ROOT/assets/branding"', 'BSH="$UP/build.sh"'


def _stage_lines():
    return _sh_block(_read(os.path.join(BUILD, "build.sh")), _STAGE_START, _STAGE_END)


def _stage_outside():
    """أسطرُ build.sh خارج كتلة التجهيز، بلا التعليق."""
    text = _read(os.path.join(BUILD, "build.sh"))
    _sh_block(text, _STAGE_START, _STAGE_END)  # يرفع برسالةٍ إن غابت علامة
    a = text.index(_STAGE_START)
    b = text.index(_STAGE_END, a)
    return [ln for ln in (text[:a] + text[b:]).splitlines() if not ln.lstrip().startswith("#")]


def _stage_all_errors(lines, outside=()):
    """كلُّ أخطاء التجهيز: الشكلُ السطريّ (‏_stage_errors)، ووجودُ المصادر، ومطابقةُ BRANDING_STAGE، وألّا
    يمسّ build.sh خارج الكتلة مجلّدَ التجهيز (‏`rm -rf "$UP"/.mihrab-b*` بعدها يمحوه قبل الحقن)."""
    import re
    errs, tested, pairs = _stage_errors(lines)
    for ln in outside:
        t = ln.strip()
        if re.search(r"\.mihrab-branding|\bBRAND_(SRC|STAGE)\b|\.m[\w-]*[*{]|\bgit\b.*\bclean\b", t) or (
                re.search(r"\bfind\b.*-(delete|exec)\b", t) and re.search(r'\$\{?UP\b|\.mihrab', t)):
            errs.append(f"سطرٌ خارج كتلة التجهيز يمسّ مجلّدَها أو متغيّراتها: {t} (build/build.sh خارج الكتلة "
                        f"من BRAND_SRC= إلى BSH=: انقله داخلها أو أزِل ذكرَ المجلّد)")
    if not pairs:
        errs.append("build.sh: لا سطر cp من $BRAND_SRC إلى $BRAND_STAGE (تغيّر شكلُ كتلة التجهيز؟)")
    for rel in sorted(tested | {s for s, _n in pairs}):
        if not os.path.isfile(os.path.join(ROOT, "assets", "branding", rel)):
            errs.append(f"build.sh يجهّز assets/branding/{rel} وهو غير موجود — يتخطّاه [[ -f ]] بصمت")
    want = {(s[len("assets/branding/"):], n) for s, n in B.BRANDING_STAGE}
    if pairs != want:
        errs.append(_diff_msg("build.sh ≠ BRANDING_STAGE", [
            ("في BRANDING_STAGE ولا سطرَ تجهيزٍ له", want - pairs),
            ("سطرُ تجهيزٍ بلا صفٍّ في BRANDING_STAGE", pairs - want)], _STAGE_WHERE))
    return errs


@check("build.sh يجهّز كلَّ أصلٍ معلَن (مصدر ← اسمُ التجهيز) سطرًا سطرًا من مسارٍ موجود، في المجلّد الذي يقرؤه الحقن")
def _branding_stage_sources():
    # كلُّ سطر تجهيز ‎[[ -f "$BRAND_SRC/<مسار>" ]] && cp‎ يتخطّى النسخَ **بصمت** إن أخطأ المسار أو
    # الاسم؛ وcode.png/code.icns يتخطّاهما الحقنُ أيضًا إن غابا، فيُشحن شعارُ VSCodium والفحوصُ خضراء.
    # واتّساقُ الجداول (أسماءُ التجهيز = أسماءُ الحقن …) في _branding_inject_table.
    errs = _stage_all_errors(_stage_lines(), _stage_outside())
    assert not errs, " · ".join(errs)


def _run_bash_snippet(text):
    """يشغّل مقطعًا في مجلّدٍ مؤقّت فيه ‎../.mihrab-branding‎ (فلا يفشل القاتلُ إلّا إن تغيّر المجلّد). ⇒ رمزُ الخروج."""
    import subprocess
    import tempfile
    import shutil
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, ".mihrab-branding"))
        os.makedirs(os.path.join(tmp, "vscode"))
        sp = os.path.join(tmp, "s.sh")
        with open(sp, "w", encoding="utf-8", newline="\n") as f:
            f.write('cd "$(dirname "$0")/vscode" || exit 97\n' + text + "\nexit 0\n")
        return subprocess.run([_bash(), sp.replace("\\", "/")], capture_output=True, timeout=60).returncode
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _branding_behavior_run(body, build_sh, drop=None):
    """يشغّل كتلةَ التجهيز من build.sh ثمّ كتلةَ الهويّة من الحقن في bash، على شجرة vscode وهميّة وجهاتُها
    كلُّها «أصلُ المنبع»، و‎ROOT‎ نسخةٌ مؤقّتة. ⇒ (رمزُ الخروج، {الوجهة: بايتاتها}، ذيلُ المخرَج، أسماءُ
    ما جُهِّز). ‏drop: اسمٌ يُحذف من مجلّد التجهيز قبل الحقن (لقياس القاتل)."""
    import subprocess
    import tempfile
    import shutil
    bash = _bash()
    assert bash, ("لا bash لتشغيل التجهيز والحقن — ثبّت Git for Windows (أو ضع bash.exe الخاصّ به في PATH)؛ "
                  "bash الخاصّ بـWSL في System32 مستبعَدٌ عمدًا: لا يفهم مسارات C:/")
    _inner, _outside, prefix = _inject_parts(body, with_prefix=True)
    stage_lines = _sh_block(build_sh, _STAGE_START, _STAGE_END)  # يرفع برسالةٍ إن غابت علامة
    serr = _stage_errors(stage_lines)[0]
    assert not serr, "التجهيزُ معطوبٌ شكلًا — لا يُنفَّذ (فيه `rm -rf \"$BRAND_STAGE\"`): " + serr[0]
    a = build_sh.index(_STAGE_START)
    stage = build_sh[a:build_sh.index(_STAGE_END, a)]
    tmp = tempfile.mkdtemp()

    def fwd(p):
        return p.replace("\\", "/")
    try:
        # ‏ROOT نسخةٌ مؤقّتة من الأصول والمولِّد: حتى لو أخطأ سطرٌ فمسح ما حوله، لا يمسّ الشجرةَ الحقيقيّة.
        root = os.path.join(tmp, "root")
        shutil.copytree(os.path.join(ROOT, "assets", "branding"), os.path.join(root, "assets", "branding"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        vs = os.path.join(tmp, "up", "vscode")
        for _n, d, _f in B.BRANDING_INJECT:
            p = os.path.join(vs, *d.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(b"UPSTREAM-VSCODIUM")
        # ما جُهِّز يُسجَّل قبل الحقن (ويُسجَّل قبل حذف drop) ليُعرف أين الخلل.
        script = "\n".join([
            f"ROOT='{fwd(root)}'", f"UP='{fwd(os.path.join(tmp, 'up'))}'", f"PY_BIN='{fwd(sys.executable)}'",
            stage, 'ls -1 "$UP/.mihrab-branding" > "$UP/.staged" 2>/dev/null',
            f'rm -f "$UP/.mihrab-branding/{drop}"' if drop else "",
            'cd "$UP/vscode" || exit 97', prefix, "exit 0", ""])
        sp = os.path.join(tmp, "run.sh")
        with open(sp, "w", encoding="utf-8", newline="\n") as f:
            f.write(script)
        r = subprocess.run([bash, fwd(sp)], capture_output=True, timeout=300)
        got = {}
        for _n, d, _f in B.BRANDING_INJECT:
            p = os.path.join(vs, *d.split("/"))
            got[d] = open(p, "rb").read() if os.path.isfile(p) else None
        lst = os.path.join(tmp, "up", ".staged")
        staged = set(open(lst, encoding="utf-8").read().split()) if os.path.isfile(lst) else set()
        tail = (r.stdout + r.stderr).decode("utf-8", "replace").strip().splitlines()[-3:]
        return r.returncode, got, " | ".join(tail), staged
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _branding_expected():
    """{اسمُ التجهيز: البايتاتُ المتوقَّعة}: نسخةُ المصدر (و‎.icns‎ أصولٌ ملتزَمةٌ يرسمها gen_ico.py). المصدرُ
    الغائب يُتخطّى هنا: يُبلغ عنه حارسُ التجهيز («غير موجود — شغّل gen_ico.py») لا خطأُ ملفٍّ خام."""
    out = {}
    for src, name in B.BRANDING_STAGE:
        p = os.path.join(ROOT, *src.split("/"))
        if name in out or not os.path.isfile(p):
            continue
        with open(p, "rb") as f:
            out[name] = f.read()
    return out


def _branding_behavior_errors(body=None, build_sh=None, fatal_check=True):
    """التجهيزُ والحقنُ **يعملان**: كلُّ وجهةٍ في BRANDING_INJECT تحمل بايتاتِ مصدرها بعد التشغيل، وغيابُ
    أصلٍ قاتلٍ يُفشِل الحقن. حكمٌ على الأثر لا على شكل الأسطر: لفٌّ أو تعطيلٌ أو محوٌ بأيّ صيغة يُرى هنا.
    والرسالةُ تقول أين الخلل: ما لم يُجهَّز (‏build.sh) غيرُ ما جُهِّز ولم يُحقَن (الحقن)."""
    body = _read(os.path.join(BUILD, "patch_bundle_extensions.py")) if body is None else body
    build_sh = _read(os.path.join(BUILD, "build.sh")) if build_sh is None else build_sh
    try:
        rc, got, tail, staged = _branding_behavior_run(body, build_sh)
    except (AssertionError, ValueError) as e:
        # لا يُعاد نصُّ الخطأ كاملًا: حارسُه الساكن يقوله مرّةً واحدة.
        stage_side = str(e).startswith("التجهيزُ معطوبٌ") or "build.sh" in str(e)
        which = "build.sh يجهّز كلَّ أصلٍ معلَن" if stage_side else "كتلةُ حقن الهويّة"
        return [f"متخطًّى: أصلِح أوّلًا ما يقوله حارسُ «{which}…» أعلاه"]
    names = sorted({n for n, _d, _f in B.BRANDING_INJECT})
    unstaged = [n for n in names if n not in staged]
    if unstaged:
        # التجهيزُ هو الخلل: مجلّدٌ غائب يتخطّى كتلةَ الحقن كلَّها، فتعدادُ الوجهات ضجيجٌ يدلّ على الملفّ الخطأ.
        return [f"بعد التجهيز لم يُجهَّز {unstaged} في ../.mihrab-branding — الحقنُ لم يُقَس (المخرَج: {tail})"
                f"{_STAGE_WHERE}"]
    want = _branding_expected()
    bad = []
    for n, d, _f in B.BRANDING_INJECT:
        if n in want and got.get(d) != want[n]:
            state = "لم يُمسّ (أصلُ المنبع)" if got.get(d) == b"UPSTREAM-VSCODIUM" else \
                "غائب" if got.get(d) is None else "بمحتوًى آخر"
            bad.append(f"{d} {state} لا {n}")
    if bad and len(bad) == len(B.BRANDING_INJECT):
        return [f"جُهِّز كلُّ شيءٍ ولم تصل أيُّ وجهة — كتلةُ الهويّة لم تُنفَّذ (المخرَج: {tail}){_INJECT_WHERE}"]
    errs = []
    if bad:
        errs.append("جُهِّز ولم يُحقَن كما ينبغي: " + " · ".join(bad) + _INJECT_WHERE)
    elif rc != 0:
        errs.append(f"التجهيزُ ثمّ الحقنُ خرجا بـ{rc} على شجرةٍ وهميّة سليمة: {tail}{_INJECT_WHERE}")
    fatal = next((n for n, _d, f in B.BRANDING_INJECT if f), None)
    if fatal and fatal_check and not errs:
        rc2, _g, tail2, _s = _branding_behavior_run(body, build_sh, drop=fatal)
        if rc2 == 0:
            errs.append(f"غيابُ {fatal} (قاتلٌ في BRANDING_INJECT) لا يُفشِل الحقن — يُشحن مكانَه أصلُ VSCodium{_INJECT_WHERE}")
        elif fatal not in tail2:
            errs.append(f"غيابُ {fatal} أفشل الحقنَ لسببٍ آخر لا لفحصه القاتل: {tail2}{_INJECT_WHERE}")
    return errs


def _l0_jobs():
    """عددُ الخيوط لتشغيلات bash المستقلّة داخل فحصٍ واحد: أربعةٌ أو عددُ المعالجات إن قلّ. ‏`MIHRAB_L0_JOBS=1`
    يعيدها متتاليةً (لتشخيص فحصٍ متقلّب)، وقيمةٌ غيرُ عددٍ موجبٍ تحمرّ لا تُتجاهَل."""
    v = os.environ.get("MIHRAB_L0_JOBS", "").strip()
    if v:
        assert v.isdecimal() and int(v) >= 1, f"MIHRAB_L0_JOBS={v!r}: يُنتظَر عددٌ موجب (1 = متتالية)"
        return int(v)
    return min(4, os.cpu_count() or 1)


def _in_parallel(calls):
    """⇒ نتائجُ `calls` (دوالُّ بلا وسائط) **بترتيبها**، على `_l0_jobs()` خيطًا. لكلّ تشغيلٍ مجلّدُه المؤقّت ولا
    يكتب مشتركًا، فالتوازي لا يغيّر النتيجة؛ وعلى ويندوز يوفّر انتظارَ Git Bash (‏~7–14 ث للتشغيل). وشاهدُ التفعيل
    يرى الخيوطَ كلَّها (‏sys.monitoring)، فتوكيدٌ في نداءٍ عاملٍ يشهد لفحصه؛ وإبقاءُ التوكيدات عند المنادي أوضحُ لا شرط.
    واستثناءُ خيطٍ يصعد من `result()` كما هو."""
    import concurrent.futures
    jobs = _l0_jobs()
    if jobs == 1:
        out = [c() for c in calls]
    else:
        with concurrent.futures.ThreadPoolExecutor(max_workers=jobs) as ex:
            out = [f.result() for f in [ex.submit(c) for c in calls]]
    assert len(out) == len(calls), f"_in_parallel أعاد {len(out)} نتيجةً لـ{len(calls)} نداءً — سقطت حالة"
    return out


@check("التجهيزُ والحقنُ يعملان في bash: كلُّ وجهةٍ تحمل بايتاتِ مصدرها، وغيابُ القاتل يُفشِل (فحصٌ سلوكيّ)")
def _branding_behavior():
    errs = _branding_behavior_errors()
    assert not errs, " · ".join(errs)


@check("تشغيلاتُ bash المتوازية تعود بترتيب نداءاتها كلِّها، واستثناؤها يصعد، و‏MIHRAB_L0_JOBS يُقرأ أو يحمرّ [TST-06]")
def _in_parallel_contract():
    import threading
    import time
    from unittest import mock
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


def _ci_steps(text):
    """خطواتُ ملفّ سير عمل (‏`      - ` في كلّ وظيفة) بعد حذف أسطر التعليق."""
    import re
    steps = []
    for ln in text.split("\n"):
        if ln.lstrip().startswith("#"):
            continue
        if re.match(r"^      - ", ln):
            steps.append([ln])
        elif steps and not re.match(r"^  \S|^    \S", ln):
            steps[-1].append(ln)
    return ["\n".join(x) for x in steps]


def _ci_icon_guard_errors(ci, ref):
    """أخطاءُ خطوة حارس الأيقونات في ci.yml (قائمةٌ فارغة = سليمة). نصٌّ لا ملفّ، فيُختبر ذاتيًّا."""
    import re
    errs = []
    # الإصدارُ في سطر pip الذي يسبق تشغيلَ الحارس مباشرةً، لا أيُّ ذكرٍ له في الملفّ؛ و**كلُّ** خطوة.
    pins = re.findall(r'pip install[^\n]*"Pillow==([0-9.]+)"[^\n]*\n\s*python tests/brand/check_icons\.py', ci)
    if not pins:
        errs.append("لا سطرَ pip يثبّت Pillow قبل تشغيل tests/brand/check_icons.py مباشرةً")
    elif set(pins) != {ref}:
        errs.append(f"Pillow=={sorted(set(pins))} لخطوات الحارس، وPILLOW_REF في gen_ico.py {ref}")
    upg = [ln.strip() for ln in ci.splitlines()
           if "pillow" in ln.lower() and re.search(r"(^|\s)(-U|--upgrade)(\s|$)", ln)]
    if upg:
        errs.append(f"يرقّي Pillow بعد تثبيته على PILLOW_REF: {upg[0]}")
    # كلُّ تشغيلٍ للحارس (بأيّ شكل) له كتلةُ env مطابَقة تطلب اختبارَ main بالسطر كاملًا.
    envs = re.findall(r'env:\n((?:\s+\w+: "?[^\n]*"?\n)+)\s+run: \|\n[^\n]*"Pillow==[^\n]*\n\s*python tests/brand/check_icons\.py', ci)
    runs = len(re.findall(r"(?m)^\s+(?:run:\s*)?python3? tests/brand/check_icons\.py\s*$", ci))
    if runs != len(envs):
        errs.append(f"{runs} تشغيلًا للحارس و{len(envs)} خطوةً منها بكتلة env مطابَقة")
    if not envs or not all(re.search(r'(?m)^\s+MIHRAB_TEST_GEN_MAIN: "1"$', e) for e in envs):
        errs.append("خطوةُ حارسٍ لا تضبط MIHRAB_TEST_GEN_MAIN: \"1\"")
    # ولا خطوةَ حارسٍ مشروطةٌ أو لا تُفشِل السير (القاعدةُ نفسُها لخطوة المنبع في [UP-01]).
    mine = [st for st in _ci_steps(ci) if "tests/brand/check_icons.py" in st]
    if not mine:
        errs.append("لا خطوةَ تشغّل tests/brand/check_icons.py")
    for st in mine:
        if re.search(r"""(?m)^\s+(?:-\s+)?["']?(continue-on-error|if|shell)["']?\s*:""", st):
            errs.append("خطوةُ الحارس مشروطةٌ أو لا تُفشِل السير أو بصدفةٍ أخرى (`if:`/`continue-on-error`/`shell:`)")
        # الحارسُ آخرُ أمرٍ في كتلة run: سطرٌ بعده (‏`true` مع ‏`bash {0}`، أو أيُّ أمر) يقرّر لونَ الخطوة.
        tail = st.split("tests/brand/check_icons.py", 1)[1].split("\n")[1:]
        if any(ln.strip() and len(ln) - len(ln.lstrip()) > 8 for ln in tail):
            errs.append("أمرٌ بعد tests/brand/check_icons.py في كتلة run الخطوة — يقرّر هو لونَها لا الحارس")
    return errs


def _branding_coverage_errors(files, tables):
    """ملفّاتُ assets/branding (مساراتٌ نسبيّة) التي لا يحرسها جدول: كلُّ امتدادٍ في جدولٍ يفحص بنيتَه.
    ‏tables: {اسم الجدول: مجموعةُ المسارات}؛ وسيطٌ لا M مباشرةً كي يُختبر ذاتيًّا."""
    want = {
        ".png": tables["PNG_SIZES"], ".bmp": tables["INSTALLER_FILES"], ".xpm": tables["LINUX_FILES"],
        ".ico": tables["ICO"],
        ".svg": tables["SVG"] | tables["SESSIONS"] | tables["LINUX_FILES"] | tables["REFERENCE"],
        ".ts": tables["SESSIONS"], ".py": tables["REFERENCE"], ".md": tables["REFERENCE"],
        ".xml": tables["WIN32_TREE"], ".icns": tables["MAC"],
    }
    errs = []
    for rel in sorted(files):
        src = "assets/branding/" + rel
        if rel.startswith("filetypes/"):
            stem, ext = os.path.splitext(rel[len("filetypes/"):])
            ok = (stem in tables["FILETYPES"] and ext in (".png", ".ico", ".icns")
                  and not (ext == ".ico" and stem in tables["MAC_ONLY"]))
        else:
            ok = src in want.get(os.path.splitext(rel)[1], set())
        if not ok:
            errs.append(src)
    return errs


def _branding_tables():
    return {
        "PNG_SIZES": set(B.BRANDING_PNG_SIZES), "INSTALLER_FILES": set(B.BRANDING_INSTALLER_FILES),
        "LINUX_FILES": set(B.BRANDING_LINUX_FILES),
        "ICO": {s for s, _t in B.BRANDING_ASSETS if s.endswith(".ico")},
        "SVG": {s for s, _d in B.BRANDING_SVG_ASSETS}, "SESSIONS": {s for s, _d in B.BRANDING_SESSIONS_ASSETS},
        "REFERENCE": set(B.BRANDING_REFERENCE_FILES),
        "FILETYPES": set(B.BRANDING_FILETYPES), "MAC_ONLY": set(B.BRANDING_FILETYPES_MAC_ONLY),
        "WIN32_TREE": {s for s, _t in B.BRANDING_WIN32_TREE},
        "MAC": {B.BRANDING_MAC_SOURCE},
    }


def _branding_files():
    base = os.path.join(ROOT, "assets", "branding")
    out = []
    for dp, dns, fns in os.walk(base):
        dns[:] = [d for d in dns if d != "__pycache__"]
        out += [os.path.relpath(os.path.join(dp, f), base).replace(os.sep, "/") for f in fns]
    return out


@check("أيقوناتُ مضيف الويب (ICONS في patch_web_host.py) = BRANDING_WEB_ICONS، موجودةٌ وبمقاسها وبنيتها")
def _branding_web_icons():
    import re
    body = _read(os.path.join(BUILD, "patch_web_host.py"))
    m = re.search(r"(?ms)^ICONS = \((.*?)^\)", body)
    assert m, "patch_web_host.py: لا جدولَ ICONS"
    got = [(name, "assets/branding/" + "/".join(re.findall(r'"([^"]+)"', parts)))
           for name, parts in re.findall(r'\(\s*"([^"]+)",\s*os\.path\.join\(BRAND,\s*([^)]*)\)\s*\)', m.group(1))]
    assert got == B.BRANDING_WEB_ICONS, f"ICONS في patch_web_host.py {got} ≠ BRANDING_WEB_ICONS {B.BRANDING_WEB_ICONS}"
    # والجدولُ كاملٌ لا متطابقٌ فقط: favicon وكلُّ أيقونةٍ يذكرها manifest (حذفُها من الجدولين معًا يُبقي أيقونةَ VSCodium).
    srcs = set(re.findall(r'\{"src": "([^"]+)"', body))
    assert srcs, "patch_web_host.py: لا أيقونات في MANIFEST"
    assert {n for n, _s in B.BRANDING_WEB_ICONS} == {"favicon.ico"} | srcs, \
        f"BRANDING_WEB_ICONS {sorted(n for n, _s in B.BRANDING_WEB_ICONS)} ≠ favicon.ico + أيقونات manifest {sorted(srcs)}"
    code = "\n".join(ln for ln in body.splitlines() if not ln.lstrip().startswith("#"))
    assert re.search(r"(?m)^\s+for name, src in ICONS:\s*$", code), \
        "patch_web_host.py: حلقةُ النسخ لا تمرّ على ICONS كلِّه (`for name, src in ICONS:`)"
    for name, src in B.BRANDING_WEB_ICONS:
        p = os.path.join(ROOT, src)
        assert os.path.isfile(p), f"أيقونةُ الويب {name}: مصدرُها {src} مفقود"
        if name.endswith(".ico"):
            _check_ico(p)
        else:
            px = int(re.fullmatch(r"code-(\d+)\.png", name).group(1))
            assert _png_size(p) == (px, px), f"{name} ← {src}: مقاسه {_png_size(p)} لا {px}×{px}"
            assert B.BRANDING_PNG_SIZES.get(src) == px, f"{src} غائبٌ عن BRANDING_PNG_SIZES بمقاس {px}"


def _web_host_mod():
    """‏`build/patch_web_host.py` محمَّلًا بلا أثرٍ باقٍ: هو يضبط `dont_write_bytecode` ويُدرج
    ‏`build/lib` في `sys.path` — فيُستعادان كما يفعل جيرانُه (نمط `_dwb`)."""
    import importlib.util
    _dwb, _path = sys.dont_write_bytecode, list(sys.path)
    sys.dont_write_bytecode = True     # لا `build/__pycache__` من فحص
    try:
        spec = importlib.util.spec_from_file_location("_web_host", os.path.join(BUILD, "patch_web_host.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = _dwb
        sys.path[:] = _path
    return mod


@check("خادمُ الويب (‏resources/server/): ‏REH_MANIFEST صحيح، والمنبعُ يشحن ما نكتبه، والبناءُ يكتبه ويفحصه قبل التحزيم")
def _web_server_identity():
    import re
    import tempfile
    import urllib.parse
    W = _web_host_mod()
    reh, st = W.REH_MANIFEST, W.MANIFEST
    # (1) المحتوى: ما يراه من يثبّت `serve-web`.
    assert "scope" not in reh, "REH_MANIFEST فيه scope — مطلقٌ يكسر المسارَ الأساسيّ، ونسبيٌّ يحصره في static/"
    for k in ("name", "short_name", "lang", "dir", "icons", "display", "background_color"):
        assert reh.get(k) == st.get(k), f"REH_MANIFEST.{k} = {reh.get(k)!r} ≠ MANIFEST.{k} = {st.get(k)!r}"
    assert reh.get("description") and reh["description"] != st["description"], \
        "وصفُ الخادم = وصفُ المضيف الثابت («داخل متصفّحك») — والخادمُ مثبَّتٌ على جهاز"
    for m, which in ((st, "MANIFEST"), (reh, "REH_MANIFEST")):
        assert "بلا تثبيت" not in m["description"], f"{which}.description يقول «بلا تثبيت» داخل نافذة «تثبيتُ التطبيق»"
        low = json.dumps(m, ensure_ascii=False).lower()
        assert not [x for x in W.LEAKS if x in low], f"{which} يذكر {[x for x in W.LEAKS if x in low]}"
    # ‏start_url يُحَلّ من عنوان المانيفست `{أساس}/{منتج}/static/resources/server/manifest.json` إلى `{أساس}/`،
    # بأساسٍ وبلا أساس (‏`--server-base-path` أو `X-Forwarded-Prefix`).
    for base in ("", "/mihrab", "/a/b"):
        url = f"https://h{base}/quality-commit/static/{W.REH_DIR}/manifest.json"
        got = urllib.parse.urljoin(url, reh["start_url"])
        assert got == f"https://h{base}/", f"start_url {reh['start_url']!r} من {url} ⇐ {got} لا https://h{base}/"
    # والنموذجُ أعلاه (‏`{أساس}/{منتج}/static/resources/server/`، والمنتجُ مقطعٌ واحد) يُقرأ من المنبع لا
    # يُفترَض: ترقيةٌ تغيّر عمقَه تُبقي الطبقاتِ خضراءَ والتطبيقُ المثبَّت يفتح مسارًا خاطئًا.
    # كلُّ حلقةٍ في السلسلة: المقطعُ مقطعٌ واحد ← `_productPath` هو `_serverProductPath` ← `staticRoute` =
    # أساسٌ+منتجٌ+`/static` ← `WORKBENCH_WEB_BASE_URL` هو `staticRoute` ← `href` المانيفست تحته ← والمحرّرُ على `/`.
    _depth = (
        ("vscode/src/vs/server/node/webClientServer.ts",
         (r"const STATIC_PATH = `/static`;", r"staticRoute = posix\.join\(basePath, this\._productPath, STATIC_PATH\)",
          r"WORKBENCH_WEB_BASE_URL: staticRoute,", r"if \(pathname === '/'\) \{\s*return this\._handleRoot\(")),
        ("vscode/src/vs/server/node/remoteExtensionHostAgentServer.ts",
         (r"_serverProductPath = `/\$\{getServerProductSegment\([^)]*\)\}`;",
          r"createInstance\(WebClientServer, [^,]+, serverBasePath \?\? '/', this\._serverProductPath\)")),
        ("vscode/src/vs/base/common/network.ts",
         (r"export function getServerProductSegment\([^)]*\)[^{]*\{\s*return `[^`/]*`;",)),
        ("vscode/src/vs/code/browser/workbench/workbench.html",
         (r'href="\{\{WORKBENCH_WEB_BASE_URL\}\}/' + re.escape(W.REH_DIR) + r'/manifest\.json"',)),
    )
    for rel, pats in _depth:
        p = _upstream(rel, "عمقُ عنوان مانيفست الخادم الذي يقوم عليه start_url")
        if p is None:
            continue
        body = _read(p)
        for pat in pats:
            assert re.search(pat, body), (f"‏.upstream/{rel} لم يعد فيه /{pat}/ — تغيّر عمقُ عنوان مانيفست الخادم؟ "
                                          f"راجِع REH_START_URL في build/patch_web_host.py")
    # (2) المنبعُ يشحن هذه الأربعةَ بأسمائها: ‏gulpfile.reh.ts يحزم `resources/server/<اسم>` لـreh-web.
    gulp = _read(os.path.join(ROOT, "tests", "apply", "snapshot", "build", "gulpfile.reh.ts"))
    shipped = set(re.findall(r"'" + re.escape(W.REH_DIR) + r"/([^'/]+)'", gulp))
    want = {n for n, _s in W.ICONS} | {"manifest.json"}
    assert shipped == want, (f"gulpfile.reh.ts يحزم من {W.REH_DIR}/ {sorted(shipped)} ونحن نكتب {sorted(want)} — "
                             "أصلٌ يحزمه المنبعُ ولا نكتبه يُشحَن بهويّته")
    # (3) البناءُ يكتبها ثمّ يفحصها، على شجرة الخادم، قبل تحزيم أثره.
    sh = "\n".join(ln for ln in _read(os.path.join(BUILD, "build.sh")).splitlines() if not ln.lstrip().startswith("#"))
    i_dir, i_tar = sh.find('WEB_DIR="${_REH_DIRS[0]}"'), sh.find('tar czf "$REH_TGZ"')
    assert i_dir != -1 and i_tar != -1, \
        'مرساةُ `WEB_DIR="${_REH_DIRS[0]}"` أو `tar czf "$REH_TGZ"` تغيّرت في build.sh — حدِّث هذا الحارس'
    for call in ('patch_web_host.py" --reh "$WEB_DIR" || {', 'patch_web_host.py" --verify --reh "$WEB_DIR" || {'):
        at = sh.find(call)
        assert at != -1, f"build.sh لا يستدعي `{call}` — خادمُ الويب يُشحَن بأيقونة VSCodium ومانيفستِه"
        assert i_dir < at < i_tar, f"`{call}` ليس بين تعيين WEB_DIR وتحزيمِ أثر الخادم"
    assert sh.find('--reh "$WEB_DIR"') < sh.find('--verify --reh "$WEB_DIR"'), \
        "build.sh يفحص هويّةَ الخادم قبل أن يكتبها — الكتابةُ (`--reh`) أوّلًا ثمّ `--verify --reh`"
    # (4) اختبارٌ ذاتيّ للبوّابة على شجرةٍ وهميّة.
    with tempfile.TemporaryDirectory() as t:
        assert any("ليست شجرةَ خادم" in e for e in W.reh_errors(t)), "reh_errors يقبل شجرةً بلا resources/server"
        d = os.path.join(t, *W.REH_DIR.split("/"))
        os.makedirs(d)
        assert len(W.reh_errors(t)) == 1 + len(W.ICONS), f"شجرةٌ فارغة: {W.reh_errors(t)}"
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            assert W.apply_reh(t) == 0
        assert W.reh_errors(t) == [], f"الشجرةُ بعد apply_reh مرفوضة: {W.reh_errors(t)}"
        mp, ip = os.path.join(d, "manifest.json"), os.path.join(d, W.ICONS[1][0])
        good_m, good_i = open(mp, "rb").read(), open(ip, "rb").read()
        open(ip, "wb").write(good_i[:-1] + bytes([good_i[-1] ^ 1]))
        assert any(W.ICONS[1][0] in e and "بايتيًّا" in e for e in W.reh_errors(t)), "بايتٌ مغيَّرٌ في أيقونةٍ يمرّ"
        open(ip, "wb").write(good_i)
        open(mp, "wb").write(W._manifest_bytes(dict(W.REH_MANIFEST, start_url="/")))
        assert any("start_url" in e for e in W.reh_errors(t)), "مانيفستٌ بـstart_url المنبع يمرّ"
        open(mp, "wb").write(b"{")
        assert any("ليس JSON" in e for e in W.reh_errors(t)), "مانيفستٌ ليس JSON يمرّ"
        os.remove(mp)
        assert any("manifest.json" in e for e in W.reh_errors(t)), "مانيفستٌ غائبٌ يمرّ"
        open(mp, "wb").write(good_m)
        assert W.reh_errors(t) == []
        # و`main` يوجّه `--reh` إلى شجرة الخادم: كتابةً، ثمّ فحصًا يرفض الفاسدة.
        _out = io.StringIO()
        with contextlib.redirect_stdout(_out), contextlib.redirect_stderr(_out):
            os.remove(mp)
            _rc = W.main(["--reh", t])
            _ok = _rc == 0 and W.reh_errors(t) == []
            open(ip, "wb").write(b"\x89PNG")
            _rc2 = W.main(["--verify", "--reh", t])
            open(ip, "wb").write(good_i)
        assert _ok, "main(--reh) لا يكتب هويّة الخادم: " + _out.getvalue()[-400:]
        assert _rc2 == 1, "main(--verify --reh) يقبل شجرةَ خادمٍ فاسدة: " + _out.getvalue()[-400:]
        # وأصلٌ غائبٌ في assets/branding يُبلَّغ عنه برسالة (‏L2 يستدعي البوّابةَ وحدَها، بلا كتابةٍ تسبقها).
        _icons = W.ICONS
        try:
            W.ICONS = ((W.ICONS[0][0], os.path.join(t, "لا-وجود.ico")),)
            assert any("أصلُ الأيقونة مفقود" in e for e in W.reh_errors(t)), "أصلٌ غائبٌ لا يُبلَّغ عنه برسالة"
        finally:
            W.ICONS = _icons
        # والشجرةُ الثابتة بالمقارنة نفسِها: كان فحصُها توقيعَ الملفّ وحدَه.
        with open(os.path.join(t, "favicon.ico"), "wb") as f:
            f.write(b"\x00\x00\x01\x00" + b"\x00" * 60)
        assert any("favicon.ico" in e and "بايتيًّا" in e for e in W._icon_errors(t, "")), \
            "_icon_errors يقبل ICO صالحَ التوقيع ليس أيقونتَنا"
        # ومانيفستُ الشجرة الثابتة يُطابَق كلُّه، لا اسمُه ولغتُه واتّجاهُه وحدَها.
        with open(os.path.join(t, "manifest.json"), "wb") as f:
            f.write(W._manifest_bytes(dict(W.MANIFEST, description="قديم")))
        _err = io.StringIO()
        with contextlib.redirect_stderr(_err):
            W.verify(t)
        assert "manifest.json ≠ MANIFEST في: description" in _err.getvalue(), "مانيفستٌ ثابتٌ قديمٌ يمرّ"
        assert "favicon.ico ≠" in _err.getvalue(), "verify الثابت لا يفحص أيقوناتِ الشجرة"


@check("كلُّ ملفٍّ في assets/branding يحرسه جدول (لا أصلَ يُشحن بلا فحص بنية)")
def _branding_coverage():
    errs = _branding_coverage_errors(_branding_files(), _branding_tables())
    assert not errs, f"ملفّاتٌ خارج جداول المانيفست (أضِفها إلى جدولها أو إلى BRANDING_REFERENCE_FILES): {errs}"


@check("مساعداتُ L0 للأصول ومنطقُ ci تعضّ على بياناتٍ فاسدة (اختبارٌ ذاتيّ)")
def _branding_helpers_selftest():
    import re
    import struct
    import tempfile

    def bites(fn, data, suffix):
        fd, p = tempfile.mkstemp(suffix=suffix)
        try:
            with os.fdopen(fd, "wb") as f:
                f.write(data)
            try:
                fn(p)
            except (AssertionError, ValueError, struct.error, IndexError):
                return True
            return False
        finally:
            os.remove(p)

    with open(os.path.join(ROOT, "assets", "branding", "windows", "mihrab.ico"), "rb") as f:
        ico = f.read()
    assert not bites(_check_ico, ico, ".ico"), "_check_ico يرفض الأصلَ السليم نفسَه"
    n = struct.unpack("<H", ico[4:6])[0]
    ents = {(ico[6 + 16 * i] or 256): i for i in range(n)}
    off16 = struct.unpack("<I", ico[6 + 16 * ents[16] + 12:6 + 16 * ents[16] + 16])[0]

    def at(data, pos, new):
        return data[:pos] + new + data[pos + len(new):]
    bad = {
        "مبتور": ico[:-100],
        "planes=0": at(ico, 6 + 4, b"\x00\x00"),
        "قناعٌ معكوس": at(ico, off16 + 40 + 16 * 16 * 4, bytes([ico[off16 + 40 + 16 * 16 * 4] ^ 0xFF])),
        "BMP بعمق 24": at(ico, off16 + 14, struct.pack("<H", 24)),
        "إطارٌ ناقص": at(ico, 4, struct.pack("<H", n - 1)),
    }
    for label, data in bad.items():
        assert bites(_check_ico, data, ".ico"), f"_check_ico لا يعضّ على ICO {label}"
    assert bites(_png_size, b"GIF89a" + b"\x00" * 30, ".png"), "_png_size يقبل ما ليس PNG"
    xpm = _read(os.path.join(ROOT, "assets", "branding", "linux", "mihrab.xpm"))
    assert not bites(_check_xpm, xpm.encode("utf-8"), ".xpm"), "_check_xpm يرفض الأصلَ السليم نفسَه"
    rows = re.findall(r'"[^"]*"', xpm)
    w, h, nc, cpp = map(int, rows[0].strip('"').split())
    pix0, col0, col1 = rows[1 + nc], rows[1], rows[2]
    xbad = {
        "صفٌّ ناقص": xpm.replace(pix0 + ",", "", 1),
        "صفٌّ قصير": xpm.replace(pix0, pix0[:-1 - cpp] + '"', 1),
        "رمزٌ مكرّر": xpm.replace(col1, col1[0] + col0[1:1 + cpp] + col1[1 + cpp:], 1),
        "رمزٌ مجهول": xpm.replace(pix0, '"' + "\x7f" * cpp + pix0[1 + cpp:], 1),
    }
    for label, text in xbad.items():
        assert text != xpm, f"اختبارُ XPM «{label}» لم يغيّر شيئًا"
        assert bites(_check_xpm, text.encode("utf-8"), ".xpm"), f"_check_xpm لا يعضّ على XPM {label}"
    # منطقُ ci: الأصلُ سليم، وكلُّ طفرةٍ تُحمِّر.
    ci = _read(os.path.join(ROOT, ".github", "workflows", "ci.yml"))
    ref = re.search(r'^PILLOW_REF = "([0-9.]+)"', _read(os.path.join(ROOT, "assets", "branding", "gen_ico.py")), re.M).group(1)
    assert not _ci_icon_guard_errors(ci, ref), "_ci_icon_guard_errors يرفض ci.yml السليم"
    step = "      - name: L0 — مولِّد الأيقونات وأصوله\n"
    run = "python tests/brand/check_icons.py\n"
    cbad = {
        ">=": ci.replace('"Pillow==', '"Pillow>=', 1),
        "إصدارٌ آخر": ci.replace(f'"Pillow=={ref}"', '"Pillow==0.0.1"', 1),
        "بلا GEN_MAIN": ci.replace('          MIHRAB_TEST_GEN_MAIN: "1"\n', "", 1),
        "|| true": ci.replace(run, run[:-1] + " || true\n", 1),
        "continue-on-error": ci.replace(step, step + "        continue-on-error: true\n", 1),
        "if: false": ci.replace(step, step + "        if: false\n", 1),
        '"if": false': ci.replace(step, step + '        "if": false\n', 1),
        "shell + true": ci.replace(run, run + "          true\n", 1).replace(step, step + "        shell: bash {0}\n", 1),
        "أمرٌ بعد الحارس": ci.replace(run, run + "          echo done\n", 1),
        "ترقية": ci.replace(run, run + "          python -m pip install -U pillow\n", 1),
        "خطوةٌ ثانية بلا env": ci + step + "        run: " + run,
    }
    for label, text in cbad.items():
        assert text != ci, f"طفرةُ ci «{label}» لم تغيّر شيئًا (تغيّر شكلُ ci.yml؟)"
        assert _ci_icon_guard_errors(text, ref), f"_ci_icon_guard_errors لا يعضّ على «{label}»"
    # حقنُ الهويّة: الأصلُ سليم، وكلُّ طفرةٍ في الكتلة تُحمِّر.
    body = _read(os.path.join(BUILD, "patch_bundle_extensions.py"))
    # الكتلةُ الحاليّة معطوبة ⇒ يُحمِّر «كتلةُ حقن الهويّة» بسببها؛ لا يُختبر المساعدُ عليها هنا (ولا يُكرَّر خطؤها).
    try:
        inj, outside, before = _inject_parts(body, split=True)
        inj_ok = not _inject_table_errors(inj, B.BRANDING_INJECT, outside, before)
    except AssertionError:
        inj, outside, before, inj_ok = [""], [], [], False

    def idx(target):
        k = next((i for i, ln in enumerate(inj) if target in ln), None)
        assert k is not None, f"لا سطرَ يحوي «{target}» في كتلة الحقن (تغيّر شكلُها؟)"
        return k

    def around(target, before, after):
        # يلفّ أوّلَ سطرٍ يحوي target بسطرين (أو يُدرج سطرًا قبله إن كان after فارغًا).
        i = idx(target)
        return inj[:i] + [before, inj[i]] + ([after] if after else []) + inj[i + 1:]

    def wrap(target, pre, post):
        i = idx(target)
        return inj[:i] + pre + [inj[i]] + post + inj[i + 1:]

    def first_for(fatal_loop):
        # أوّلُ حلقةٍ قاتلة (يليها فحصُ ‎[ -f … ] ||‎) أو أوّلُ حلقةِ نسخ (يليها cp).
        for k, ln in enumerate(inj):
            if re.match(r"\s*for \w+ in [^;]+;\s*do\s*$", ln):
                nxt = next((x for x in inj[k + 1:] if x.strip()), "")
                if ("[ -f" in nxt) == fatal_loop and (fatal_loop or nxt.strip().startswith("cp -f")):
                    return k
        raise AssertionError("لا حلقةَ " + ("قاتلة" if fatal_loop else "نسخ") + " في كتلة الحقن")

    def loop_end(k):
        j = next((i for i in range(k + 1, len(inj)) if inj[i].strip() == "done"), None)
        assert j is not None, "حلقةٌ بلا done في كتلة الحقن"
        return j

    def drop_loop_value():
        k = first_for(False)
        out = list(inj)
        out[k] = re.sub(r"\s+[\w.-]+(;\s*do\s*)$", r"\1", inj[k])
        assert out != inj, "حذفُ قيمةٍ من حلقة النسخ لم يغيّر شيئًا"
        return out

    def add_fatal():
        k = first_for(True)
        extra = next(n for n, _d, f in B.BRANDING_INJECT if not f)
        out = list(inj)
        out[k] = re.sub(r"(\bin )", r"\g<1>" + extra + " ", inj[k], count=1)
        return out

    def move_after_done(target):
        i = idx(target)
        j = loop_end(i - 1 if i else i)
        return inj[:i] + inj[i + 1:j + 1] + [inj[i]] + inj[j + 1:]

    def swap(old, new):
        out = [ln.replace(old, new, 1) if old in ln else ln for ln in inj]
        assert out != inj, f"طفرةُ الحقن «{old}» لم تغيّر شيئًا (تغيّر شكلُ الكتلة؟)"
        return out

    def drop_fatal():
        # أوّلُ اسمٍ قاتلٍ في الجدول يُحذف من قائمته (من الجدول لا من نصٍّ ثابت: إضافةُ أصلٍ لا تكسرها).
        name = next(n for n, _d, f in B.BRANDING_INJECT if f)
        pat = re.compile(r"(?<![\w.-])" + re.escape(name) + r"(?![\w.-]) ?")
        out = [pat.sub("", ln, 1) if re.match(r"\s*for \w+ in ", ln) and pat.search(ln) else ln for ln in inj]
        assert out != inj, f"الاسمُ القاتل {name} غائبٌ عن قوائم الحقن"
        return out

    def fatal_loop_under_if():
        k = first_for(True)
        j = loop_end(k)
        return inj[:k] + ["    if [ -f ../.mihrab-branding/code.png ]; then"] + inj[k:j + 1] + ["    fi"] + inj[j + 1:]

    def after_fatal_for(line):
        k = first_for(True)
        return inj[:k + 1] + [line] + inj[k + 1:]

    first_cp = next((ln.strip() for ln in inj if ln.strip().startswith("cp -f ../.mihrab-branding/")), "")

    def src_swap():
        # أوّلُ سطر cp لصفٍّ قاتلٍ ثابت (بلا متغيّر) يأخذ مصدرًا قاتلًا آخر — من الجدول لا من نصٍّ ثابت.
        fat = [n for n, _d, f in B.BRANDING_INJECT if f and "$" not in n]
        pat = re.compile(r'^(\s*cp -f "?\.\./\.mihrab-branding/)([^"\s$]+)("?\s+.*)$')
        for k, ln in enumerate(inj):
            m = pat.match(ln)
            if m and m.group(2) in fat:
                other = next(n for n in fat if n != m.group(2))
                return inj[:k] + [m.group(1) + other + m.group(3)] + inj[k + 1:]
        raise AssertionError("لا سطرَ cp ثابتٌ لصفٍّ قاتل في كتلة الحقن")
    NOFORM = "خارج الأشكال المعروفة"
    # (الأسطرُ المعطوبة، ونصٌّ يجب أن يرد في خطئها): «أيُّ خطأ» لا يكفي — حالةٌ متداخلة تحجب إضعافَ فرعٍ آخر.
    ibad = {} if not inj_ok else {
        "مصدرٌ آخر لوجهةٍ قاتلة": (src_swap(), "الحقنُ ≠ BRANDING_INJECT"),
        "سطرٌ معطَّل": (swap(first_cp, ": # " + first_cp), "سطرُ نسخٍ بشكلٍ غير معروف"),
        "echo": (swap(first_cp, "echo " + first_cp), "سطرُ نسخٍ بشكلٍ غير معروف"),
        "وجهةٌ أخرى": (swap("resources/darwin/code.icns", "resources/darwin/codeX.icns"), "الحقنُ ≠ BRANDING_INJECT"),
        "شرطٌ باسمٍ آخر": (swap("if [ -f ../.mihrab-branding/code.png ]", "if [ -f ../.mihrab-branding/code2.png ]"),
                           "خطأٌ في الشرط"),
        "قاتلٌ بلا exit": (swap("exit 1; }", "true; }"), "تفحص ولا تُفشِل البناء"),
        "اسمٌ ساقط من القائمة القاتلة": (drop_fatal(), "قاتلٌ في الجدول وغائبٌ عن قائمةٍ قاتلة"),
        "حلقةٌ ناقصة": (drop_loop_value(), "في BRANDING_INJECT ولا سطرَ cp له"),
        "نسخٌ خارج حلقته": (move_after_done("letterpress-${_lp}.svg"), "بمتغيّرٍ خارج حلقته"),
        "قاتلٌ تحت if false": (around(first_cp, "    if false; then", "    fi"), "ونسخُه تحت شرط"),
        "شرطٌ مزدوج": (around("if [ -f ../.mihrab-branding/code.png ]", "    if false; then", ""), "شروطُه"),
        "خروجٌ مبكّر": (around(first_cp, "    exit 0", ""), "خروجٌ في كتلة الهويّة"),
        "كتابةٌ فوق وجهة": (inj + ["    rm -f resources/win32/default.ico"], "يمسّ وجهةً محقونة"),
        "cp || true": (swap(first_cp, first_cp + " || true"), "سطرُ نسخٍ بشكلٍ غير معروف"),
        "-d بدل -f": (swap("if [ -f ../.mihrab-branding/code.png ]", "if [ -d ../.mihrab-branding/code.png ]"), "شروطُه"),
        "قاتلٌ تحت شرطِ اسمه": (wrap("cp -f ../.mihrab-branding/code-icon.svg",
                                     ["    if [ -f ../.mihrab-branding/code-icon.svg ]; then"], ["    fi"]),
                                "ونسخُه تحت شرط"),
        "نسخٌ ثانٍ فوق وجهة": (inj + ["    cp -f ../.mihrab-branding/code_70x70.png resources/win32/code.ico"],
                               "سطرُ cp في الحقن بلا صفٍّ"),
        "اسمٌ زائد في قائمةٍ قاتلة": (add_fatal(), "في قائمةٍ قاتلة وليس قاتلًا"),
        "قاتلٌ تحت شرط المنصّة": (wrap(first_cp, ['    if [ "$OS_NAME" = windows ]; then'], ["    fi"]),
                                  "ونسخُه تحت شرط"),
        "قائمةٌ قاتلة تحت شرط": (fatal_loop_under_if(), "القاتلة تحت شرط"),
        "قاتلٌ في case": (wrap(first_cp, ['    case "$OS_NAME" in', "    windows)"], ["    ;;", "    esac"]), NOFORM),
        "قاتلٌ في مجموعةٍ مشروطة": (wrap(first_cp, ["    false && {"], ["    }"]), NOFORM),
        "قاتلٌ تحت ‎[ … ] && {‎": (wrap(first_cp, ['    [ "${OS_NAME:-}" = windows ] && {'], ["    }"]), NOFORM),
        "قاتلٌ في دالّة": (wrap(first_cp, ["    _f() {"], ["    }"]), NOFORM),
        "قاتلٌ في heredoc": (wrap(first_cp, ["    : <<'OFF'"], ["OFF"]), NOFORM),
        "alias cp": ([inj[0], "    alias cp=true"] + inj[1:], NOFORM),
        "continue في الحلقة القاتلة": (after_fatal_for("      continue"), NOFORM),
        "else بعد شرط الاسم": (wrap("if [ -f ../.mihrab-branding/code.png ]", [], ["    else"]), NOFORM),
        "echo فيه استبدالُ أمر": (inj + ['    echo "$(rm -rf resources/win32)"'], NOFORM),
        "echo بعلامة `": (inj + ['    echo "`rm -rf src`"'], NOFORM),
        "حلقةٌ بلا قيم": (wrap(first_cp, ["    for _o in  ; do"], ["    done"]), "حلقةٌ بلا قيم"),
        "فحصٌ قاتلٌ حرفيّ": (inj + ['    [ -f ../.mihrab-branding/code.ico ] || { echo "x" >&2; exit 1; }'],
                             "خارج قوائم"),
    }
    for label, (lines, want) in (ibad.items() if inj_ok else ()):
        got_errs = _inject_table_errors(lines, B.BRANDING_INJECT, outside)
        assert any(want in e for e in got_errs), \
            f"_inject_table_errors لا يعضّ على «{label}» بخطئه المقصود «{want}» (أعاد: {got_errs[:2]})"
    if inj_ok:
        for extra in ("  cp -f x resources/win32/code.ico", "  git checkout -- resources/win32",
                      "  rm -rf resources/darwin/", "  cp -rf ../vscodium/resources/win32 resources/",
                      "  cp -rp ../src/stable/* .", "  find resources/win32 -name '*.ico' -delete",
                      "  rsync -a ../vscodium/src/ src/", "  cp -f ../vscodium/icons/*.ico resources/win32/",
                      "  cp ../stable/code.ico resources/win32", "  cp -f ../x/code-icon.svg src/vs/workbench/browser/media/",
                      "  rm -f resources/win32/*.ico", "  rm -rf resources/win*", "  rm -rf resources;",
                      '  rm -rf "resources"/win32', "  rm -rf resources/{win32,linux}",
                      "  tar xf x.tgz -C resources", "  unzip -o x.zip -d resources",
                      "  rm -rf resources/win32; true", '  rm -rf "resources/win32"/*', "  tar -C resources/win32 -xf x",
                      "  pushd resources/win32", "  cd resources/win32", "  mv x resources/win32/",
                      "  ln -sf x resources/win32/code.ico", "  git restore resources", "  git reset --hard -- src",
                      "  git stash -- resources", "  sed -i s/a/b/ resources/win32/code.ico", "  rm -rf ./resources/win32",
                      "  cp -f ../.mihrab-branding/code_70x70.png resources/win32/code.ico",
                      "  rm -rf resources/win32 ../.mihrab-branding/x",
                      "  cp -f ../vscodium/code.ico resources/win32/code.ico  # .mihrab-branding/",
                      "  rm -rf *", "  rm -rf re*", "  rm -rf resource?", "  rm -rf ../.mihrab-*",
                      '  rm -rf "../.mihrab-${x}"',
                      "  mv ../.mihrab-b* /tmp/"):
            assert any("يمسّ" in e or "هدّام" in e or "يذكر مجلّدَها" in e
                       for e in _inject_table_errors(inj, B.BRANDING_INJECT, outside + [extra])), \
                f"_inject_table_errors لا يرى سطرًا خارج الكتلة يمسّ وجهةً محقونة: {extra.strip()}"
        # الترتيب: ما **قبل** الكتلة لا يُقاس على الوجهات (تكتبها الكتلةُ بعده)، وما يمسّ مجلّدَ التجهيز
        # يُرفض قبلها وبعدها؛ والسطرُ نفسُه بعد الكتلة يُرفض.
        _reinstall = '  rm -rf "extensions/${_mname}"'
        assert not _inject_table_errors(inj, B.BRANDING_INJECT, outside, list(before) + [_reinstall]), \
            "_inject_table_errors يرفض إعادةَ تثبيت إضافةٍ قبل الكتلة (الكتلةُ تكتب وجهاتِها بعدها)"
        assert any("هدّام" in e for e in _inject_table_errors(inj, B.BRANDING_INJECT, outside + [_reinstall], before)), \
            "_inject_table_errors لا يرى محوَ مجلّد إضافةٍ فيها وجهةٌ محقونة بعد الكتلة"
        for extra in ("  rm -rf ../.mihrab-*", '  rm -rf "../.mihrab-${x}"', "  mv ../.mihrab-b* /tmp/",
                      "  cp -f ../.mihrab-branding/code.ico resources/win32/code.ico"):
            assert any("هدّام" in e or "يذكر مجلّدَها" in e
                       for e in _inject_table_errors(inj, B.BRANDING_INJECT, outside, list(before) + [extra])), \
                           f"_inject_table_errors لا يرى سطرًا قبل الكتلة يمسّ مجلّدَ التجهيز: {extra.strip()}"
        # وجسمُ دالّةٍ معرَّفةٍ قبل الكتلة ويُستدعى بعدها يُقاس كما بعدها، و‎`set +e`‎ في القالب مرفوض.
        _HEAD_LINE = "  if [ -d ../.mihrab-branding ]; then\n"
        _MEXT_LINE = "  for _mext in ../.mihrab-extensions/*/; do\n"
        for _fn in ("  _x() { git checkout -- resources/win32; }\n",
                    "  _x()\n  {\n    git checkout -- resources/win32\n  }\n",
                    "  _x() (\n    git checkout -- resources/win32\n  )\n"):
            _b = body.replace(_MEXT_LINE, _fn + _MEXT_LINE, 1)
            assert _b != body, "مرساةُ حلقة الإضافات المدمجة تغيّرت في الاختبار الذاتيّ — حدِّث _MEXT_LINE"
            _i, _o, _p = _inject_parts(_b, split=True)
            assert any("هدّام" in e for e in _inject_table_errors(_i, B.BRANDING_INJECT, _o, _p)), \
                f"_inject_parts يعدّ جسمَ دالّةٍ «قبل الكتلة»: {_fn.strip().splitlines()[0]}"
        for _off in ("  set +e", "  set +ex", "  set +o errexit", "  true; set +e", "  if true; then set +e; fi",
                     "  { set +e; }", "  set -x +e", "  set +o pipefail +o errexit"):
            _b = body.replace(_HEAD_LINE, _off + "\n" + _HEAD_LINE, 1)
            assert _b != body, "مرساةُ رأس كتلة الهويّة تغيّرت في الاختبار الذاتيّ"
            try:
                _inject_parts(_b, split=True)
                raise AssertionError(f"_inject_parts يقبل ‎`{_off.strip()}`‎ في القالب")
            except AssertionError as e:
                assert "يطفئ" in str(e), f"_inject_parts يقبل ‎`{_off.strip()}`‎ في القالب ({str(e)[:80]})"
        # والكتلةُ كلُّها تحت شرطٍ يلفّها، أو بشرطٍ محرَّف، أو سياقٌ يتغيّر قبلها: _inject_parts يرفضها بخطئه
        # المقصود. الأسطرُ تُدرَج **قبل** السطر القاتل على مجلّد التجهيز: بينه وبين الرأس يُسقطها شرطُ التلاصق
        # أوّلًا فيحجب إضعافَ فحص العمق أو السياق.
        head = "  if [ -d ../.mihrab-branding ]; then"
        tail = "  # محراب: الطبقةُ الثالثة — منفِّذُ"
        assert body.count(tail) == 1, "لا سطرَ واحدًا يلي كتلةَ الهويّة في القالب (تغيّر شكلُها؟)"
        F = next((x + "\n" for x in body.split("\n") if _STAGE_DIR_FATAL.match(x)), None)
        assert F, "لا سطرَ قاتلًا على مجلّد التجهيز في القالب (يقولها حارسُ «كتلةُ حقن الهويّة»)"

        def pre(text):
            return body.replace(F, text + "\n" + F, 1)

        def wrap_all(open_, close):
            return body.replace(F, open_ + "\n" + F, 1).replace(tail, close + "\n" + tail, 1)
        DEPTH, CTX, EXIT = "عمق صفر", "يغيّر سياقَ", "خروجٌ في قالب الحقن"
        for label, bad_body, want in (
                ("كتلةٌ تحت شرطٍ يلفّها", wrap_all('  if [ -n "${MIHRAB_BRAND:-}" ]; then', "  fi"), DEPTH),
                ("كتلةٌ تحت ‎false && {‎", wrap_all("  false && {", "  }"), DEPTH),
                ("كتلةٌ في دالّة", wrap_all("  _mb() {", "  }"), DEPTH),
                ("كتلةٌ في heredoc", wrap_all("  : <<'OFF'", "OFF"), DEPTH),
                ("كتلةٌ في case", wrap_all("  case x in\n  y)", "  ;;\n  esac"), DEPTH),
                ("كتلةٌ في subshell دالّة", wrap_all("  _mb() (", "  )"), DEPTH),
                ("شرطُ الكتلة محرَّف", body.replace(head, "  if [ -d ../.mihrab-brandng ]; then", 1), "حرفيًّا"),
                ("false && قبل الرأس", body.replace(head, "  false && \\\\\n" + head, 1), "ليست في القالب"),
                ("return قبل الكتلة", pre("  return 0 2>/dev/null"), EXIT),
                ("خروجٌ مشروط قبل الكتلة", pre("  [ -d x ] || exit 0"), EXIT),
                ("علمُ تخطٍّ بـreturn", pre('  [ -n "${SKIP_BRAND:-}" ] && return 0'), EXIT),
                ("علمُ تخطٍّ بـtest", pre('  test -n "${SKIP_BRAND:-}" && exit 0'), EXIT),
                ("if على سطرٍ واحد", pre('  if [ -n "${SKIP_BRAND:-}" ]; then exit 0; fi'), EXIT),
                ("دالّةٌ تظلّل cp", pre("  cp() { :; }"), CTX),
                ("alias cp", pre("  shopt -s expand_aliases\n  alias cp=:"), CTX),
                ("alias بعد ;", pre("  true; alias cp=true"), CTX),
                ("function cp بلا أقواس", pre("  function cp { :; }"), CTX),
                ("hash -p", pre("  hash -p /bin/true cp"), CTX),
                ("PATH=", pre('  PATH="$PWD/fake:$PATH"'), CTX),
                ("سطرٌ بين القاتل والرأس", body.replace(head, "  mkdir -p x\n" + head, 1), "يفصل الفحصَ القاتل"),
                ("لا قاتلَ لمجلّد التجهيز", body.replace(F, "", 1), "لا فحصَ قاتلًا")):
            assert bad_body != body, f"طفرةُ «{label}» لم تغيّر شيئًا"
            try:
                _inject_parts(bad_body)
            except (AssertionError, ValueError) as e:
                assert want in str(e), f"_inject_parts يعضّ على «{label}» بغير خطئه المقصود «{want}»: {e}"
                continue
            raise AssertionError(f"_inject_parts لا يعضّ على «{label}»")
        # وتنسيقٌ بريء لا يُحمِّر: سطرٌ فارغ داخل الحلقة القاتلة، واقتباسُ مسارَي cp، ومسافاتٌ بينهما.
        k = first_for(True)
        benign = {
            "سطرٌ فارغ في الحلقة القاتلة": inj[:k + 1] + [""] + inj[k + 1:],
            "مسارا cp مقتبَسان": [re.sub(r"^(\s*cp -f )(\S+) (\S+)$", r'\1"\2" "\3"', ln) if ln.strip() == first_cp else ln
                                  for ln in inj],
            "مسافاتٌ بين مسارَي cp": [ln.replace(" resources/", "    resources/", 1) if ln.strip() == first_cp else ln
                                      for ln in inj],
            "تعليقٌ ذيليّ على cp": [ln + "  # أيقونة التطبيق" if ln.strip() == first_cp else ln for ln in inj],
            "fi; وdone;": [ln.rstrip() + ";" if ln.strip() in ("fi", "done") else ln for ln in inj],
            "echo باقتباسٍ مفرد": inj + ["    echo 'محراب: تمّ'"],
        }
        for label, lines in benign.items():
            assert lines != inj, f"تنسيقُ «{label}» لم يغيّر شيئًا"
            e = _inject_table_errors(lines, B.BRANDING_INJECT, outside)
            assert not e, f"_inject_table_errors يرفض تنسيقًا بريئًا «{label}»: {e[:1]}"

    # الفحصُ السلوكيّ: يعضّ على مصدرٍ آخر لوجهة، وعلى التجهيز المعطَّل (لا يعرف الأشكالَ، يرى الأثر).
    if inj_ok and _bash() and not _branding_behavior_errors(fatal_check=False):
        bsh = _read(os.path.join(BUILD, "build.sh"))
        src_line = next(x for x in inj if x.strip().startswith("cp -f ../.mihrab-branding/"))
        m_ = re.match(r'^(\s*cp -f \.\./\.mihrab-branding/)(\S+)(\s.*)$', src_line)
        fat = [n for n, _d, f in B.BRANDING_INJECT if f and n != m_.group(2) and "$" not in n]
        staged_line = next(x for x in bsh.splitlines() if re.match(r'\[\[ -f "\$BRAND_SRC/[^"$]+" \]\] && cp', x))
        staged_name = re.search(r'"\$BRAND_STAGE/([^"]+)"', staged_line).group(1)
        # وفرعا رمز الخروج والقاتل (‏fatal_check=True): قاتلٌ لا يُفشِل، وخروجٌ برمزٍ آخر بعد آخر نسخ.
        last_cp = [x for x in inj if x.strip().startswith("cp -f ../.mihrab-branding/")][-1]
        beh = (  # (الطفرة، الحقن، build.sh، فحصُ القاتل، الخطأ المقصود)
            ("مصدرٌ آخر في الحقن", body.replace(src_line, m_.group(1) + fat[0] + m_.group(3), 1), bsh, False,
             "بمحتوًى آخر"),
            ("تجهيزٌ لا ينسخ", body, bsh.replace(f'"$BRAND_STAGE/{staged_name}"', '"$BRAND_STAGE/x.png"', 1), False,
             staged_name),
            ("قاتلٌ لا يُفشِل", re.sub(r'(\$\{_masset\}" >&2; )exit 1; \}', r"\1true; }", body, count=1), bsh, True,
             "لا يُفشِل الحقن"),
            ("خروجٌ بـ3 بعد آخر نسخ", body.replace(last_cp, last_cp + "\n    exit 3", 1), bsh, True, "خرجا بـ3"),
            ("القاتلُ يُفشِل بلا اسم الأصل", re.sub(r'(أصل هوية مفقود) \.\./\.mihrab-branding/\$\{_masset\}', r"\1",
                                                     body, count=1), bsh, True, "لسببٍ آخر"))
        for label, b_, s_, _fc, _w in beh:
            assert (b_, s_) != (body, bsh), f"طفرةُ السلوك «{label}» لم تغيّر شيئًا"
        # كلُّ طفرةٍ تشغيلٌ (أو اثنان) مستقلٌّ في bash: على التوازي، والحكمُ هنا بترتيبها.
        got = _in_parallel([lambda b_=b_, s_=s_, fc=fc: _branding_behavior_errors(b_, s_, fatal_check=fc)
                            for _l, b_, s_, fc, _w in beh])
        assert len(got) == len(beh), f"{len(got)} نتيجةً لـ{len(beh)} طفرةً سلوكيّة — سقطت طفرةٌ من التوزيع"
        for (label, _b, _s, _fc, want), e in zip(beh, got, strict=True):
            assert any(want in x for x in e), \
                f"_branding_behavior_errors لا يعضّ على «{label}» بخطئه المقصود «{want}» ({e[:2]})"
        fatal_dir = next((x for x in body.split("\n") if _STAGE_DIR_FATAL.match(x)), None)
        assert fatal_dir, "لا سطرَ قاتلًا على مجلّد التجهيز في القالب (يقولها حارسُ «كتلةُ حقن الهويّة»)"
        for label, b_ in (("( cd … ) قبل الكتلة", body.replace(fatal_dir, "  ( cd extensions && ls )\n" + fatal_dir, 1)),
                          ("cd بعد الكتلة", body.replace("  # محراب: الطبقةُ الثالثة — منفِّذُ",
                                                          "  cd .\n  # محراب: الطبقةُ الثالثة — منفِّذُ", 1))):
            assert b_ != body, f"تنسيقُ «{label}» لم يغيّر شيئًا"
            try:
                _inject_parts(b_)
            except AssertionError as e:
                raise AssertionError(f"_inject_parts يرفض شكلًا سليمًا «{label}»: {e}")
        # و‏cd في فرعٍ قبل الكتلة (‏if/for/{ }/دالّة، ‏&&، ‏||): لا يُرى شكلًا، لكنّ القاتلَ على مجلّد التجهيز يُفشِله.
        tpl_run = _inject_template(body)
        a_ = tpl_run.index(fatal_dir.strip())
        for label, pre in (("cd في if", "  if true; then cd /; fi\n"), ("cd في { }", "  { cd /; }\n"),
                           ("cd في for", "  for _z in a; do cd /; done\n"), ("cd في دالّة", "  _g() { cd /; }; _g\n"),
                           ("cd بعد &&", "  true && cd /\n"), ("pushd", "  pushd / >/dev/null\n")):
            sc = pre + tpl_run[a_:a_ + tpl_run[a_:].index("\n") + 1]
            rr = _run_bash_snippet(sc)
            assert rr != 0, f"القاتلُ على مجلّد التجهيز لا يُفشِل بعد «{label}»"

    # ‏resources/linux/rpm: الجدولُ يمرّ، وجدولٌ فارغٌ أو بمصدرٍ آخر يُحمِّر.
    assert not _linux_tree_errors(B.BRANDING_STAGE, B.BRANDING_INJECT, B.BRANDING_LINUX_TREE), "_linux_tree_errors يرفض الجدول"
    for label, tbl in (("جدولٌ فارغ", []), ("مصدرٌ آخر", [("assets/branding/linux/mihrab.svg", "rpm/code.xpm")])):
        assert _linux_tree_errors(B.BRANDING_STAGE, B.BRANDING_INJECT, tbl), f"_linux_tree_errors لا يعضّ على «{label}»"

    # ‏extensions/: الجدولُ يمرّ؛ وجدولٌ ناقص، أو بمصدرٍ آخر، أو وجهةُ حقنٍ بلا بادئةٍ معروفة تُحمِّر.
    assert not _auth_tree_errors(B.BRANDING_STAGE, B.BRANDING_INJECT, B.BRANDING_AUTH_ASSETS), "_auth_tree_errors يرفض الجدول"
    _ico_swap = [("assets/branding/web/mihrab-favicon.ico" if d.endswith("favicon.ico") else s_, d)
                 for s_, d in B.BRANDING_AUTH_ASSETS]
    for label, inj, tbl, frag in (
            ("جدولٌ ناقص", B.BRANDING_INJECT, B.BRANDING_AUTH_ASSETS[1:], "يُحقَن ولا صفَّ له في BRANDING_AUTH_ASSETS"),
            ("مصدرٌ آخر", B.BRANDING_INJECT, _ico_swap, "في BRANDING_AUTH_ASSETS ولا يُحقَن"),
            ("وجهةٌ بلا جدول", list(B.BRANDING_INJECT) + [("code.ico", "resources/server/favicon.ico", True)],
             B.BRANDING_AUTH_ASSETS, "وجهاتُ حقنٍ بلا جدولٍ يقيسها L2: ['resources/server/favicon.ico']")):
        e = _auth_tree_errors(B.BRANDING_STAGE, inj, tbl)
        assert any(frag in x for x in e), f"_auth_tree_errors لا يعضّ على «{label}» ({e[:2]})"

    # ‏resources/darwin/: الجدولُ يمرّ؛ وجدولٌ ناقص، أو بمصدرٍ آخر (‏‎.png‎ لا ‎.icns‎)، أو وجهةٌ زائدة تُحمِّر.
    assert not _mac_tree_errors(B.BRANDING_STAGE, B.BRANDING_INJECT, B.BRANDING_MAC_FILETYPES), "_mac_tree_errors يرفض الجدول"
    _mac_swap = [(s_.replace(".icns", ".png"), n) if n == "c.icns" else (s_, n) for s_, n in B.BRANDING_MAC_FILETYPES]
    for label, inj, tbl, frag in (
            ("جدولٌ ناقص", B.BRANDING_INJECT, B.BRANDING_MAC_FILETYPES[1:], "يُحقَن ولا صفَّ له في BRANDING_MAC_FILETYPES"),
            ("مصدرٌ آخر", B.BRANDING_INJECT, _mac_swap, "في BRANDING_MAC_FILETYPES ولا يُحقَن"),
            ("وجهةٌ زائدة", list(B.BRANDING_INJECT) + [("ft-c.icns", "resources/darwin/swift.icns", True)],
             B.BRANDING_MAC_FILETYPES, "يُحقَن ولا صفَّ له في BRANDING_MAC_FILETYPES")):
        e = _mac_tree_errors(B.BRANDING_STAGE, inj, tbl)
        assert any(frag in x for x in e), f"_mac_tree_errors لا يعضّ على «{label}» ({e[:2]})"

    # تقسيمُ resources/win32: الجدولان المنفصلان يمرّان، وصفٌّ فيهما معًا يُحمِّر.
    assert not _win32_partition_errors(B.BRANDING_ASSETS, B.BRANDING_WIN32_TREE), "_win32_partition_errors يرفض الجدولين"
    assert _win32_partition_errors(B.BRANDING_ASSETS, list(B.BRANDING_WIN32_TREE) + [B.BRANDING_ASSETS[0]]), \
        "_win32_partition_errors لا يعضّ على صفٍّ في الجدولين"

    # البلاطة: الأصلُ سليم، وكلُّ طفرةٍ تُحمِّر بخطئها.
    with open(os.path.join(ROOT, "product-overrides", "product.json"), encoding="utf-8") as f:
        name_long = json.load(f)["nameLong"]
    tile = _read(os.path.join(ROOT, next(s_ for s_, t in B.BRANDING_WIN32_TREE if t == "VisualElementsManifest.xml")))
    assert not _tile_errors(tile, name_long), "_tile_errors يرفض البلاطةَ السليمة"
    for label, bad, want in (
            ("اسمُ VSCodium", tile.replace(f'ShortDisplayName="{name_long}"', 'ShortDisplayName="VSCodium"'), "اسمُ البلاطة"),
            ("أرضيّةُ VSCodium", re.sub(r'BackgroundColor="#[0-9A-Fa-f]{6}"', 'BackgroundColor="#2D2D30"', tile),
             "رماديُّ VSCodium"),
            ("أرضيّةٌ بغير صيغة", re.sub(r'BackgroundColor="#[0-9A-Fa-f]{6}"', 'BackgroundColor="teal"', tile),
             "ليست بصيغة"),
            ("اسمٌ داكن على أرضيّةٍ داكنة", tile.replace('ForegroundText="light"', 'ForegroundText="dark"'),
             "لا يُقرأ"),
            ("بلا مجلّد الإصدار", tile.replace("@@VERSIONFOLDER@@", "", 1), "Square150x150Logo"),
            ("بلا اسم تحتها", tile.replace('ShowNameOnSquare150x150Logo="on"', 'ShowNameOnSquare150x150Logo="off"'),
             "ShowNameOnSquare150x150Logo"),
            ("XML مكسور", tile.replace("</Application>", ""), "XML"),
            ("ForegroundText مجهول", tile.replace('ForegroundText="light"', 'ForegroundText="x"'), "ForegroundText"),
            ("70×70 بلا مجلّد الإصدار", tile.replace('Square70x70Logo="@@VERSIONFOLDER@@', 'Square70x70Logo="', 1),
             "Square70x70Logo")):
        assert bad != tile, f"طفرةُ البلاطة «{label}» لم تغيّر شيئًا"
        e = _tile_errors(bad, name_long)
        assert any(want in x for x in e), f"_tile_errors لا يعضّ على «{label}» بخطئه «{want}» ({e[:1]})"

    # قالبُ الوحدة: المطابقُ يمرّ، وكلُّ افتراقٍ (القالب، أو INJECT بعد التعريف) يُحمِّر.
    tpl0 = _inject_template(body)
    assert not _inject_module_errors(tpl0, tpl0.replace("{MARK}", "M1"), "M1", body), "_inject_module_errors يرفض المطابق"
    for label, args in (("قالبٌ آخر", (tpl0 + "x", tpl0.replace("{MARK}", "M1"), "M1", body)),
                        ("INJECT مُعدَّل", (tpl0, tpl0.replace("{MARK}", "M1").replace("cp -f", ": cp -f", 1), "M1", body))):
        assert _inject_module_errors(*args), f"_inject_module_errors لا يعضّ على «{label}»"

    # التجهيزُ في build.sh: الأصلُ سليم، وكلُّ طفرةٍ تُحمِّر بخطئها المقصود.
    try:
        st = _stage_lines()
        st_ok = not _stage_all_errors(st, _stage_outside())
    except AssertionError:  # علامةٌ غائبة: يقولها حارسُ التجهيز مرّةً واحدة
        st, st_ok = [], False
    if st_ok:  # معطوب ⇒ يُحمِّر حارسُه؛ لا يُختبر المساعدُ عليه هنا
        def at(pred, label):
            k = next((i for i, ln in enumerate(st) if pred(ln.strip())), None)
            assert k is not None, f"لا سطرَ «{label}» في كتلة التجهيز (تغيّر شكلُها؟)"
            return k

        def edit_line(k, new):
            out = list(st)
            out[k] = new
            return out
        # فرعُ ‎`if [[ -f ]]; then … fi`‎ في المحلّل (لا يستعمله build.sh اليوم، وقد يعود):
        # يُركَّب في آخر الكتلة، فتُختبر به طفراتُه.
        st = st + ['if [[ -f "$BRAND_SRC/logo/mihrab-mark-color-256.png" ]]; then',
                   '  cp -f "$BRAND_SRC/logo/mihrab-mark-color-256.png" "$BRAND_STAGE/x.png"',
                   'fi']
        assert not _stage_errors(st)[0], "الكتلةُ الاصطناعيّة (‏if) مرفوضةٌ شكلًا"
        ones = [i for i, ln in enumerate(st)
                if re.match(r'\[\[ -f "\$BRAND_SRC/[^"$]+" \]\] && cp -f', ln.strip())]
        assert len(ones) >= 2, "أقلُّ من سطرَي تجهيزٍ ثابتَين في build.sh (تغيّر شكلُ الكتلة؟)"
        src2 = re.search(r'cp -f "\$BRAND_SRC/([^"]+)"', st[ones[1]]).group(1)
        k_cp = at(lambda t: t.startswith('cp -f "$BRAND_SRC/'), "cp تحت شرط")
        k_if = at(lambda t: t.startswith('if [[ -f "$BRAND_SRC/'), "if [[ -f ]]")
        k_dir = at(lambda t: t == _STAGE_FIXED[1], "BRAND_STAGE=")
        UNK = "سطرُ تجهيزٍ بشكلٍ غير معروف"
        sbad = {
            "نسخٌ معطَّل بـ:": (edit_line(ones[0], ": " + st[ones[0]].lstrip()), UNK),
            "echo cp": (edit_line(k_cp, "echo " + st[k_cp].lstrip()), UNK),
            "نسخٌ بـ|| true": (edit_line(k_cp, st[k_cp] + " || true"), UNK),
            "مجلّدٌ محرَّف": (edit_line(k_dir, 'BRAND_STAGE="$UP/.mihrab-brandng"'), "BRAND_STAGE يجب أن يكون"),
            "rm بعد التجهيز": (st + ['rm -rf "$BRAND_STAGE"'], UNK),
            "BRAND_SRC ثانٍ": (st + ['BRAND_SRC="$ROOT/assets/brandingX"'], UNK),
            "سطرُ rm/mkdir مكرَّر": (st + [_STAGE_FIXED[2]], "يرد 2 مرّة"),
            "rm/mkdir قبل الإسناد": ([x for x in st if x.strip() != _STAGE_FIXED[2]][:k_dir] + [_STAGE_FIXED[2]]
                                     + [x for x in st if x.strip() != _STAGE_FIXED[2]][k_dir:], "قبل إسناد"),
            "سطرٌ ثابت داخل شرط": (st[:k_if + 1] + [_STAGE_FIXED[2]] + st[k_if + 1:], "داخل حلقةٍ أو شرط"),
            "يفحص شيئًا وينسخ غيره": (edit_line(ones[0], re.sub(r'(cp -f "\$BRAND_SRC/)[^"]+"',
                                                                 r"\g<1>" + src2 + '"', st[ones[0]])), "وينسخ"),
            "نسخٌ تحت شرطٍ آخر": (edit_line(k_if, re.sub(r'(\$BRAND_SRC/[^"]+)"', r'\1x"', st[k_if], count=1)),
                                  "مصدرِه وحده"),
            "تجهيزٌ تحت ‎false && {‎": (st[:ones[0]] + ["false && {", st[ones[0]], "}"] + st[ones[0] + 1:], UNK),
            "سطرُ ‎[[ -f ]] && cp‎ داخل شرط": (st[:k_if + 1] + [st[ones[0]]] + st[k_if + 1:], "تحت شرطٍ آخر"),
        }
        for label, (lines, want) in sbad.items():
            assert lines != st, f"طفرةُ التجهيز «{label}» لم تغيّر شيئًا"
            e = _stage_errors(lines)[0]
            assert any(want in x for x in e), f"_stage_errors لا يعضّ على «{label}» بخطئه المقصود «{want}» ({e[:2]})"
        for extra in ('rm -rf "$UP/.mihrab-branding"', 'rm -rf "$UP"/.mihrab-b*', 'BRAND_STAGE="$UP/x"',
                      'rm -rf "$UP"/.mihrab*', 'rm -rf "$UP"/.m*', 'git -C "$UP" clean -fdx',
                      'find "$UP" -name ".mihrab*" -delete', 'rm -rf "$UP"/.mihrab-{branding,x}',
                      """find "$UP" -name '.mihrab*' -exec rm -rf {} +"""):
            e = _stage_all_errors(st, _stage_outside() + [extra])
            assert any("خارج كتلة التجهيز" in x for x in e), f"_stage_all_errors لا يرى خارجَ الكتلة: {extra}"
    # الاتّساق: الجداولُ السليمة تمرّ، وكلُّ فسادٍ يُحمِّر بخطئه المقصود.
    args = _branding_tables_args()
    if not _branding_consistency_errors(*args):
        stage, inject, assets, svg, sessions, lm = args

        def ren(rows, old, new):
            out = [tuple(new if x == old else x for x in r) for r in rows]
            assert out != list(rows), f"طفرةُ الجدول «{old}» لم تغيّر شيئًا"
            return out
        other_src = [(("assets/branding/workbench/other.svg" if n == "code-icon.svg" else s_), n) for s_, n in stage]
        cbad2 = {
            "code.icns أُعيدت تسميتُه في الحقن وحده": ((stage, ren(inject, "code.icns", "code2.icns"), assets, svg,
                                                         sessions, lm), "أسماءُ BRANDING_STAGE"),
            "وجهةُ SVG خاطئة": ((stage, inject, assets, [(a_, d_ + "x") for a_, d_ in svg], sessions, lm),
                                 "BRANDING_SVG_ASSETS + BRANDING_SESSIONS_ASSETS"),
            "صفٌّ ناقص في BRANDING_ASSETS": ((stage, inject, list(assets)[1:], svg, sessions, lm),
                                            "BRANDING_ASSETS + BRANDING_WIN32_TREE ≠"),
            "صفٌّ في الجدولين": ((stage, inject, assets, list(svg) + [list(sessions)[0]], sessions, lm),
                                 "في جدولَي SVG وsessions معًا"),
            "مصدرُ لينكس آخر": ((stage, inject, assets, svg, sessions,
                                  dict(lm, **{"code.png": "assets/branding/logo/mihrab-mark-dark-256.png"})),
                                 "لا من مصدره المعلَن"),
            "مصدرٌ معلَنٌ غيرُ مجهَّز": ((other_src, inject, assets, svg, sessions, lm), "مصادرُ معلَنةٌ لا يجهّزها"),
            "اسمُ تجهيزٍ مكرَّر": ((list(stage) + [("assets/branding/logo/mihrab-mark-dark-256.png", "code.png")],
                                   inject, assets, svg, sessions, lm), "اسمُ تجهيزٍ مكرَّر"),
            "مصدرُ code.icns وحده آخر": (([(("assets/branding/logo/mihrab-mark-dark-256.png" if n == "code.icns" else s_), n)
                                           for s_, n in stage], inject, assets, svg, sessions, lm),
                                         "code.icns يُجهَّز من"),
        }
        for label, (a6, want) in cbad2.items():
            e = _branding_consistency_errors(*a6)
            assert any(want in x for x in e), \
                f"_branding_consistency_errors لا يعضّ على «{label}» بخطئه المقصود «{want}» ({e[:2]})"

    # الاكتمال: ملفٌّ شارد، ونوعٌ مجهول، و‎.ico‎ لنوع macOS، وحذفُ مدخلٍ من كلّ جدول.
    files, tables = _branding_files(), _branding_tables()
    if _branding_coverage_errors(files, tables):
        return  # الشجرةُ خارج الجداول ⇒ يُحمِّر حارسُ الاكتمال بسببها؛ لا يُختبر المساعدُ عليها هنا
    for extra in ("windows/x.txt", "filetypes/zzz.png", "filetypes/bat.ico", "web/x.png", "logo/x.svg"):
        assert _branding_coverage_errors(files + [extra], tables), f"الاكتمال لا يعضّ على ملفٍّ شارد {extra}"
    for key in ("PNG_SIZES", "INSTALLER_FILES", "LINUX_FILES", "ICO", "SVG", "SESSIONS", "REFERENCE",
                "WIN32_TREE", "MAC"):
        # حذفُ مدخلٍ ما يُعرّي ملفَّه: لا الأوّلُ بالضرورة، فشعارُ التطبيق في SVG وSESSIONS معًا وحذفُه من أحدهما
        # لا يُعرّيه. فالشرطُ أن يحرس الجدولُ ملفًّا واحدًا على الأقلّ لا يحرسه غيرُه.
        bites = [x for x in sorted(tables[key])
                 if _branding_coverage_errors(files, {**tables, key: set(tables[key]) - {x}})]
        assert bites, f"الاكتمال لا يعضّ على حذف أيِّ مدخلٍ من {key}"


@check("أصولٌ مولَّدة (المُثبِّت · أنواع الملفّات · لينكس · PWA): موجودة وسليمةُ البنية، وPillow في CI ثابت")
def _branding_generated_assets():
    import struct
    import xml.dom.minidom
    # صور Inno: ‏BMP بلا ألفا (‎24‎ بت) وبمقاس صورة المنبع نفسِه — Inno يمطّ ما عداه فيُضبِّبه.
    # والحجمُ كاملٌ (ترويسة + صفوفٌ محشوّةٌ إلى 4 بايتات): ملفٌّ مبتورٌ ترويستُه سليمة لا يمرّ.
    for kind, table in B.BRANDING_INSTALLER_SIZES.items():
        assert sorted(table) == sorted(B.BRANDING_INSTALLER_SCALES), f"مقاييس inno-{kind} ناقصة"
    for src in B.BRANDING_INSTALLER_FILES:
        p = os.path.join(ROOT, src)
        assert os.path.isfile(p), f"صورة مُثبِّت مفقودة: {src} (شغّل assets/branding/gen_ico.py)"
        with open(p, "rb") as f:
            head = f.read(54)
        assert head[:2] == b"BM", f"{src} ليست BMP"
        w, h = struct.unpack("<ii", head[18:26])
        bpp = struct.unpack("<H", head[28:30])[0]
        assert bpp == 24, f"{src} ليست 24 بت (Inno يرفض الألفا)"
        kind, scale = os.path.basename(src)[len("inno-"):-len(".bmp")].split("-")
        assert (w, abs(h)) == B.BRANDING_INSTALLER_SIZES[kind][int(scale)], \
            f"{src}: مقاسه {w}×{abs(h)} والمنبع {B.BRANDING_INSTALLER_SIZES[kind][int(scale)]}"
        off = struct.unpack("<I", head[10:14])[0]
        need = off + ((w * 3 + 3) // 4 * 4) * abs(h)
        assert os.path.getsize(p) >= need, f"{src}: {os.path.getsize(p)} بايت والمطلوب {need} (مبتور؟)"
    # أنواع الملفّات: ‎.png‎ (256) و‎.icns‎ (كتلُ BRANDING_ICNS_DOC_TYPES بمقاساتها) لكلّ نوع، و‎.ico‎ لما له
    # اقترانٌ في ويندوز وحده — ‎.ico‎ لنوعٍ macOS وحده ملفٌّ ميّتٌ في الحزمة لا يشير إليه سجلّ.
    ftdir = os.path.join(ROOT, "assets", "branding", "filetypes")
    assert set(B.BRANDING_FILETYPES_MAC_ONLY) <= set(B.BRANDING_FILETYPES), "MAC_ONLY خارج BRANDING_FILETYPES"
    for ft in B.BRANDING_FILETYPES:
        png = os.path.join(ftdir, ft + ".png")
        assert os.path.isfile(png), f"أيقونة النوع «{ft}» ناقصة (png)"
        assert _png_size(png) == (256, 256), f"filetypes/{ft}.png ليست 256×256"
        icns = os.path.join(ftdir, ft + ".icns")
        assert os.path.isfile(icns), f"أيقونة النوع «{ft}» ناقصة (icns)"
        with open(icns, "rb") as f:
            ierr = _icns_errors(f.read(), B.BRANDING_ICNS_DOC_TYPES)
        assert not ierr, f"filetypes/{ft}.icns: " + "؛ ".join(ierr[:3])
        ico = os.path.join(ftdir, ft + ".ico")
        if ft in B.BRANDING_FILETYPES_MAC_ONLY:
            assert not os.path.exists(ico), f"filetypes/{ft}.ico يُشحن ولا اقترانَ له في ويندوز"
        else:
            assert os.path.isfile(ico), f"أيقونة النوع «{ft}» ناقصة (ico)"
            _check_ico(ico)
    stray = {f.rsplit(".", 1)[0] for f in os.listdir(ftdir)} - set(B.BRANDING_FILETYPES)
    assert not stray, f"أيقوناتُ أنواعٍ خارج BRANDING_FILETYPES (تُشحن بلا حارس): {sorted(stray)}"
    # البلاطات والشعار وPWA: مقاسُها من ترويسة PNG.
    for src, px in B.BRANDING_PNG_SIZES.items():
        p = os.path.join(ROOT, src)
        assert os.path.isfile(p), f"أصلٌ نقطيّ مفقود: {src}"
        assert _png_size(p) == (px, px), f"{src}: مقاسه {_png_size(p)} لا {px}×{px}"
    # أيقونةُ macOS: كتلُها = BRANDING_ICNS_TYPES (مواصفةُ Apple) — حذفُ كتلة 1024 أو قلبُ مقاسَي ‎@2x‎ في
    # المولِّد مع إعادة التوليد يمرّ من حارس «= ناتج المولِّد»، فيُقاس هنا من الملفّ نفسه.
    with open(os.path.join(ROOT, *B.BRANDING_MAC_SOURCE.split("/")), "rb") as f:
        _icns = f.read()
    errs = _icns_errors(_icns)
    assert not errs, f"{B.BRANDING_MAC_SOURCE}: " + " · ".join(errs) + " — أعِد توليده بـgen_ico.py"

    def _icns_of(blocks):
        body = b"".join(t.encode("ascii") + struct.pack(">I", 32) + b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR"
                        + struct.pack(">II", w, w) for t, w in blocks)
        return b"icns" + struct.pack(">I", len(body) + 8) + body

    good = list(B.BRANDING_ICNS_TYPES)
    assert not _icns_errors(_icns_of(good)), "_icns_errors يرفض الكتلَ السليمة"
    for label, blocks, frag in (
            ("بلا كتلة 1024", [b for b in good if b[1] != 1024], "والمطلوب"),
            ("ic13 بمقاس 512", [(t, 512 if t == "ic13" else w) for t, w in good], "كتلةُ ic13 بمقاس 512"),
            ("بكتلةٍ زائدة", good + [("TOC ", 16)], "والمطلوب")):
        errs = _icns_errors(_icns_of(blocks))
        assert any(frag in e for e in errs), f"_icns_errors يقبل ‎.icns‎ {label}: {errs}"
    assert any("ترويسته" in e for e in _icns_errors(_icns[:-40])), "_icns_errors يقبل ‎.icns‎ بطولٍ لا يطابق ترويسته"
    _cut = _icns[:-40]                                     # مبتورٌ وترويستُه مصحَّحة: يصل إلى فرع «خارج الحدود»
    _cut = _cut[:4] + struct.pack(">I", len(_cut)) + _cut[8:]
    assert any("خارج حدود" in e for e in _icns_errors(_cut)), "_icns_errors يقبل كتلةً مبتورةً خارج حدود الملفّ"
    assert any("توقيع" in e for e in _icns_errors(b"icnz" + _icns[4:])), "_icns_errors يقبل ملفًّا بلا توقيع icns"
    _np = b"ic07" + struct.pack(">I", 40) + b"\0" * 32
    assert any("ليست PNG" in e for e in _icns_errors(b"icns" + struct.pack(">I", 8 + len(_np)) + _np)), \
        "_icns_errors يقبل كتلةً ليست PNG"
    _tail = _icns + b"TOC "                                # بقيّةٌ أقصر من ترويسة كتلة (‏struct.error)
    _tail = _tail[:4] + struct.pack(">I", len(_tail)) + _tail[8:]
    assert _icns_errors(_tail), "_icns_errors يقبل بقيّةً أقصر من ترويسة كتلة"
    # إصدارُ Pillow في CI وشكلُ خطوة الحارس: ‏_ci_icon_guard_errors (مختبَرةٌ ذاتيًّا أدناه).
    import re as _re
    _gen = _read(os.path.join(ROOT, "assets", "branding", "gen_ico.py"))
    _ref = _re.search(r'^PILLOW_REF = "([0-9.]+)"', _gen, _re.M)
    assert _ref, "PILLOW_REF غير معرَّف في gen_ico.py"
    errs = _ci_icon_guard_errors(_read(os.path.join(ROOT, ".github", "workflows", "ci.yml")), _ref.group(1))
    assert not errs, "ci.yml: " + " · ".join(errs)
    # ‏run.sh يشغّل الحارسَ ويُحمِّر به (سياسةُ الخطّ على ويندوز في الحارس نفسِه: require_fonts).
    _run = _read(os.path.join(ROOT, "tests", "run.sh"))
    assert _re.search(r'(?m)^"\$PY" "\$HERE/brand/check_icons\.py" \|\| rc=1\s*$', _run), \
        "tests/run.sh لا يشغّل tests/brand/check_icons.py بـ`|| rc=1`"
    # ولا يُبطلها run.sh بإسنادٍ (‏`export MIHRAB_REQUIRE_FONTS=0` «إصلاحٌ» مغرٍ يعيد المقارنةَ مقنَّعةً بصمت)،
    # والحارسُ يستدعي الدالّةَ المختبَرة بالمنصّة الفعليّة (اختبارُها الذاتيّ لا يرى موضعَ الاستدعاء).
    _code = "\n".join(ln for ln in _run.splitlines() if not ln.lstrip().startswith("#"))
    assert not _re.search(r"MIHRAB_REQUIRE_FONTS\s*=", _code), \
        "tests/run.sh يضبط MIHRAB_REQUIRE_FONTS — السياسةُ في require_fonts (‏check_icons.py) والاستثناءُ لمن يشغّله"
    assert _re.search(r'(?m)^REQUIRE_FONTS = require_fonts\(os\.environ\.get\("MIHRAB_REQUIRE_FONTS"\), os\.name == "nt"\)\s*$',
                      _read(os.path.join(ROOT, "tests", "brand", "check_icons.py"))), \
        "check_icons.py لا يستدعي require_fonts بـ`os.name == \"nt\"` (أُبطلت سياسةُ الخطّ على ويندوز؟)"
    # لينكس: SVG سليمٌ يحمل المِجَسّ، وXPM سليمُ البنية. (وشعارا sessions في _branding_sessions_assets.)
    for src in B.BRANDING_LINUX_FILES:
        p = os.path.join(ROOT, src)
        assert os.path.isfile(p), f"أصلٌ مفقود: {src}"
        body = _read(p)
        if src.endswith(".svg"):
            xml.dom.minidom.parseString(body.encode("utf-8"))
            assert 'id="mihrab-arch"' in body, f"{src} بلا مِجَسّ mihrab-arch"
        else:
            assert body.startswith("/* XPM */"), f"{src} ليس XPM"
            _check_xpm(p)


@check("الملفّ التكميليّ للترجمة: JSON صالح، قيم نصّيّة غير فارغة، تكافؤ الحوامل، ووصل الخبز به")
def _ar_supplement():
    import re as _re
    supp_path = os.path.join(BUILD, "mihrab_ar_supplement.json")
    assert os.path.isfile(supp_path), "الملفّ التكميليّ mihrab_ar_supplement.json مفقود"
    data = json.load(open(supp_path, encoding="utf-8"))
    assert isinstance(data, dict), "الملفّ التكميليّ ليس كائن JSON"
    ph = _re.compile(r"\{\d+\}")
    mnem = _re.compile(r"&&(.)")
    # محارف تنسيق غير مرئيّة تلوّث النصّ العربيّ بصمت (لا مكان لها في هذه السلاسل):
    # واصلة ليّنة، مسافة/واصل/فاصل صفريّ العرض، واصل الكلمات، BOM. (ترميز صريح — لا محارف
    # غير مرئيّة في الكود نفسه.)
    INVISIBLE = {
        0x00AD: "SOFT-HYPHEN", 0x200B: "ZWSP", 0x200C: "ZWNJ",
        0x200D: "ZWJ", 0x2060: "WORD-JOINER", 0xFEFF: "BOM",
    }
    for en, ar in data.items():
        assert isinstance(en, str) and isinstance(ar, str) and ar, f"زوج غير نصّيّ/فارغ: {en!r}"
        for cp, nm in INVISIBLE.items():
            assert chr(cp) not in ar, f"محرف غير مرئيّ ({nm}) في الترجمة: {en!r}"
        # تكافؤ الحوامل {n} كـmultiset (لا set) — يمسك اختلال العدد المكرَّر ({0}...{0}).
        assert sorted(ph.findall(en)) == sorted(ph.findall(ar)), \
            f"اختلال حوامل بين الإنجليزيّة والعربيّة: {en!r}"
        # تكافؤ بنية الماركداون/المعرّفات الحرفيّة: رابط `](`، backtick، وبادئة الرابط http.
        for tok in ("](", "`", "http"):
            assert en.count(tok) == ar.count(tok), \
                f"اختلال بنية «{tok}» بين الإنجليزيّة والعربيّة: {en!r}"
        # علامة اختصار &&: يجب بقاء حرف الوصول اللاتينيّ نفسه (لا مجرّد وجود &&).
        assert {c.lower() for c in mnem.findall(en)} == {c.lower() for c in mnem.findall(ar)}, \
            f"اختلّ حرف اختصار && بين الإنجليزيّة والعربيّة: {en!r}"
    # الخبز يجب أن يشير إلى اسم الملفّ التكميليّ (وإلّا فالوصل مقطوع).
    bake_src = _read(os.path.join(BUILD, "bake_nls_arabic.py"))
    assert "mihrab_ar_supplement.json" in bake_src, "bake_nls_arabic.py لا يشير إلى الملفّ التكميليّ"


@check("تكميليّ بيانات الامتدادات: JSON صالح، قيم نصّيّة، تكافؤ الحوامل/البنية، ووصل الحقن به")
def _ext_nls_supplement():
    import re as _re
    supp_path = os.path.join(BUILD, "mihrab_ext_nls_ar.json")
    assert os.path.isfile(supp_path), "الملفّ التكميليّ mihrab_ext_nls_ar.json مفقود"

    # كشف المفاتيح المكرّرة عند المصدر: json.load يحتفظ بآخر قيمة صمتًا فيُسقِط ترجمةً
    # (نزاهة بيانات — 1139 زوجًا محرَّرًا يدويًّا). object_pairs_hook يمسكها قبل الابتلاع.
    def _no_dups(pairs):
        seen = {}
        for k, v in pairs:
            assert k not in seen, f"مفتاح مكرّر في تكميليّ الامتدادات: {k!r}"
            seen[k] = v
        return seen
    data = json.load(open(supp_path, encoding="utf-8"), object_pairs_hook=_no_dups)
    assert isinstance(data, dict), "تكميليّ الامتدادات ليس كائن JSON"
    # حوامل بأسلوبين: {0} و${name} (سلاسل package.nls تستعمل كليهما).
    ph = _re.compile(r"\{\d+\}|\$\{[^}]*\}")
    mnem = _re.compile(r"&&(.)")
    INVISIBLE = {
        0x00AD: "SOFT-HYPHEN", 0x200B: "ZWSP", 0x200C: "ZWNJ",
        0x200D: "ZWJ", 0x2060: "WORD-JOINER", 0xFEFF: "BOM",
    }
    for en, ar in data.items():
        if en.startswith("//"):  # تعليقات مسموحة، تُتخطّى في الحقن
            continue
        assert isinstance(en, str) and isinstance(ar, str) and ar, f"زوج غير نصّيّ/فارغ: {en!r}"
        for cp, nm in INVISIBLE.items():
            assert chr(cp) not in ar, f"محرف غير مرئيّ ({nm}) في الترجمة: {en!r}"
        # تكافؤ الحوامل كـmultiset (يمسك اختلال العدد المكرَّر).
        assert sorted(ph.findall(en)) == sorted(ph.findall(ar)), \
            f"اختلال حوامل بين الإنجليزيّة والعربيّة: {en!r}"
        # تكافؤ بنية الماركداون/المعرّفات الحرفيّة: رابط `](`، backtick، بادئة http،
        # ومرجع الأمر command: (روابط الإجراءات في أوصاف Git يجب ألّا تُترجَم بنيتها).
        for tok in ("](", "`", "http", "command:"):
            assert en.count(tok) == ar.count(tok), \
                f"اختلال بنية «{tok}» بين الإنجليزيّة والعربيّة: {en!r}"
        # تكافؤ حرف اختصار && (mnemonic) كما في حارس النواة _ar_supplement.
        assert {c.lower() for c in mnem.findall(en)} == {c.lower() for c in mnem.findall(ar)}, \
            f"اختلّ حرف اختصار && بين الإنجليزيّة والعربيّة: {en!r}"
    # الحقن يجب أن يشير إلى اسم الملفّ التكميليّ (وإلّا فالوصل مقطوع).
    inj_src = _read(os.path.join(BUILD, "patch_extension_nls.py"))
    assert "mihrab_ext_nls_ar.json" in inj_src, "patch_extension_nls.py لا يشير إلى الملفّ التكميليّ"


@check("تطبيع الهويّة: الوحدة موصولةٌ بكلّ مسارٍ يُكتَب فيه نصٌّ مُصيَّر، والمسارُ المقروء مقصود")
def _brand_wiring():
    assert os.path.isfile(os.path.join(BUILD, "mihrab_brand.py")), \
        "وحدة تطبيع الهويّة مفقودة: build/mihrab_brand.py"
    # النصُّ المُصيَّر يُكتَب في مسارين اثنين لا غير؛ كلاهما يجب أن يمرّ بالتطبيع، وإلّا
    # تسرّب اسمُ التوزيعة الأمّ من المسار المنسيّ — وهو بعينه ما وقع قبل [م1].
    for f in ("bake_nls_arabic.py", "patch_extension_nls.py"):
        src = _read(os.path.join(BUILD, f))
        assert "mihrab_brand" in src, f"{f} لا يستدعي تطبيع الهويّة (تسرّبُ اسمِ المنبع)"
        assert "rebrand" in src, f"{f} يستورد التطبيع ولا يستعمله"
    # **الملفّ المقروء**: حين لا حزمةَ لغةٍ مسجَّلة يقرأ المنبعُ package.nls.json وحدَه
    # (‏extensionsScannerService.ts). كتابةٌ في غيره وحدَه = صفرُ تعريبٍ بمقياسٍ يقول 100%.
    inj = _read(os.path.join(BUILD, "patch_extension_nls.py"))
    assert '_write_json_atomic(pnls, ar_map)' in inj, \
        "الحقن لا يكتب في package.nls.json — وهو الملفّ الوحيد الذي يُقرأ بلا حزمة لغة"
    # بوّابةٌ واحدةٌ يستدعيها البناءُ والاختبار: لا عتبتان تفترقان ولا grep يشهد لبايت.
    assert "def verify(" in inj, "المرقِّع بلا بوّابةِ حكمٍ على المشحون (verify)"
    sh = _read(os.path.join(BUILD, "build.sh"))
    assert "patch_extension_nls.py\" --verify" in sh, \
        "build.sh لا يستدعي بوّابةَ تعريب بيانات الامتدادات على المشحون"
    assert "vscodium" in sh and "تسرّبُ هويّة" in sh, \
        "build.sh بلا حرسٍ على تسرّب اسم التوزيعة الأمّ في المخبوز"
    # ‏`\|` امتدادُ GNU: grep البِسْديّ (macOS) يقرؤه حرفيًّا فيُفشِل بناءً سليمًا. مرّةً
    # وقعنا فيه في الحرس نفسِه الذي حذّر تعليقُه من فخّ PCRE — فليمسكه حارسٌ لا ذاكرة.
    for _ln in sh.splitlines():
        _code = _ln.split("#", 1)[0]           # التعليقاتُ تشرح الفخَّ ولا تقع فيه
        assert not ("grep" in _code and "\\|" in _code), \
            f"نمطُ grep يستعمل \\| (امتدادُ GNU) — يفشل على macOS: {_ln.strip()[:70]}"


# ───────────── L0-15: امتداد ترحيب محراب (الجولة + أوامر الإعداد الأوّل) ─────────────
@check("امتداد ترحيب محراب: JSON صالح، أوامر ↔ JS متطابقة، خطوات الجولة تشير لوسائط موجودة")
def _welcome_ext():
    ext = os.path.join(ROOT, "extensions", "mihrab-welcome")
    if not os.path.isdir(ext):
        return  # لا امتداد ترحيب في هذا الفرع — تخطٍّ
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    contrib = pkg.get("contributes", {})

    # (١) نقطة الدخول main موجودة فعلًا (وإلّا فالأوامر لن تُفعَّل).
    main_rel = pkg.get("main")
    assert main_rel, "لا حقل main في امتداد الترحيب (الأوامر تحتاج نقطة دخول JS)"
    main_path = os.path.join(ext, *main_rel.lstrip("./").split("/"))
    assert os.path.isfile(main_path), f"ملفّ main مفقود: {main_rel}"
    js = _read(main_path)
    # نقطة الدخول تصدّر activate (وإلّا لن يُفعَّل الامتداد إطلاقًا).
    assert "module.exports" in js and "function activate" in js, \
        "نقطة دخول الامتداد لا تصدّر activate (module.exports/function activate)"
    # صحّة نحو JS إن توفّر node (لا يُفشِل حين غيابه — L0 صالح لـCI بلا اعتماد).
    node = shutil.which("node")
    if node:
        r = subprocess.run([node, "--check", main_path], capture_output=True, text=True)
        assert r.returncode == 0, f"خطأ نحويّ في {main_rel}:\n{r.stderr.strip()}"

    # (١ب) الفتح التلقائيّ للجولة يعتمد على تنشيط عند اكتمال الإقلاع؛ بدونه لا تظهر لمستخدم عائد.
    assert "onStartupFinished" in pkg.get("activationEvents", []), \
        "activationEvents لا يحوي onStartupFinished — الجولة لن تُفتَح تلقائيًّا أوّل مرّة"
    assert "maybeShowWelcome" in js and "openWalkthrough" in js, \
        "لا منطق فتح تلقائيّ للجولة (maybeShowWelcome/openWalkthrough) في نقطة الدخول"

    import re as _re
    # (١ب٢) كلّ أمرٍ معلَنٍ مُسجَّل — أمرٌ يُعلَن في مانيفست
    #       الترحيب بلا `registerCommand` كان يمرّ أخضرَ ويظهر في لوحة الأوامر ثمّ يرمي
    #       «command not found» عند النقر. التسجيلُ قد يمرّ بثابتٍ مسمّى فنحلّه.
    _wcmds = {c.get("command") for c in (pkg.get("contributes", {}).get("commands") or [])}
    assert _wcmds, "لا أوامر معلَنة في امتداد الترحيب"
    # التسجيلُ قد يُنقَل إلى وحدةٍ مستقلّة («التسجيل الموزّع»)، فنمسح كلَّ ملفّات
    # JS لا نقطةَ الدخول وحدَها — وإلّا يُسقِط أوّلُ نقلٍ الفحصَ أحمرَ كاذبًا.
    #       والثوابتُ تُجمَع **عبر ملفّات الامتداد كلِّها** لا لكلّ ملفٍّ وحدَه، ويُحَلّ معها
    #       نمطُ الإسناد من وحدةٍ أخرى (`const A = mod.B;`): المستودعُ يضع معرّفَ الأمر في
    #       الوحدة التي تنفّذه ويسنده في نقطة الدخول (مصدرُ حقيقةٍ واحد)، فحصرُ الحلّ في
    #       الحرفيّة داخل الملفّ كان سيُجبِر على تكرار السلسلة — وهو ما يمنعه المستودعُ نفسُه.
    #       والثوابتُ **مفهرَسةٌ بالملفّ** لا مسطَّحةٌ عبره: التسطيحُ يجعل آخرَ ملفٍّ يفوز
    #       صامتًا، وفي الشجرة الحاليّة `STATE_KEY` مُعرَّفٌ بقيمتين مختلفتين في ملفّين.
    #       لا يضرّ اليومَ (ليس وسيطَ `registerCommand`)، لكنّ أوّلَ اسمٍ يتصادم ويكون وسيطًا
    #       يجعل الحارسَ يصادق على خريطةٍ خاطئة. الحلُّ: ابدأ من ملفّ الاستدعاء ثمّ اسقط.
    _wreg = set()
    _wfiles = sorted(f for f in os.listdir(ext) if f.endswith(".js"))
    _wconst = {}   # (ملفّ، اسم) ⇒ حرفيّة
    _walias = {}   # (ملفّ، اسم) ⇒ اسمٌ في وحدةٍ أخرى
    _wmods = {}    # (ملفّ، اسمُ الوحدة المستوردة) ⇒ ملفُّها
    for _jf in _wfiles:
        _js = _read(os.path.join(ext, _jf))
        for _n, _v in _re.findall(r'const\s+([A-Za-z_$][\w$]*)\s*=\s*"([^"]+)"', _js):
            _wconst[(_jf, _n)] = _v
        # إسنادٌ من وحدةٍ أخرى بصيغتَيه الشائعتين: `const A = mod.B;` و`const { B: A } = require(…)`.
        # الثانيةُ اصطلاحُ JS الغالبُ لإعادة التسمية عند التفكيك، وإغفالُها كان يجعل الحارسَ
        # يحمرّ كاذبًا على كودٍ سليم — وحارسٌ يكذب أحمرَ يُعلَّم تجاهُلُه كما يُعلَّم الأخضرُ الكاذب.
        # كلُّ إسنادٍ يحمل **ملفَّ مصدره** حين يُعرَف: بلا ذلك يُحَلّ `OPEN_CMD` من أوّل ملفٍّ
        # أبجديًّا لا من الوحدة المستورَدة — وفي هذه الشجرة يوجد `OPEN_CMD` بقيمتين مختلفتين
        # فعلًا (‏`vscode.open` في نقطة الدخول، و`mihrab.openHelp` في لوحة المساعدة).
        # ‏**ووحدةُ المصدر تُحَلّ من الـrequire لا تُترَك مجهولة**: كان هذا الفرعُ يسجّل
        # ‏`None` مصدرًا، فيسقط الحلُّ إلى «أوّلُ ملفٍّ فيه اسمٌ مطابق». ولمّا صار
        # ‏`SHOW_AGAIN_CMD` مُصدَّرًا من وحدتَي إشعارٍ (الطرفيّة والمقارنة) حَلّ الاسمُ
        # الواحدُ إلى قيمة الأخرى فاحمرّ الحارسُ على **الأمر القديم السليم** — والعطبُ
        # نفسُه الموصوف أعلاه لصيغة التفكيك، بصيغةٍ لم تُغطَّ.
        _wmod = dict(_re.findall(
            r'const\s+([A-Za-z_$][\w$]*)\s*=\s*require\(\s*["\']\./([^"\']+)["\']\s*\)', _js))
        for _n, _obj, _p in _re.findall(
                r'const\s+([A-Za-z_$][\w$]*)\s*=\s*([A-Za-z_$][\w$]*)\.([A-Za-z_$][\w$]*)\s*;', _js):
            _walias[(_jf, _n)] = (_p, _wmod.get(_obj))
        # ‏`const { B: A } = require("./mod.js")` — اصطلاحُ JS الغالبُ لإعادة التسمية عند
        # التفكيك. وإغفالُه كان يجعل الحارسَ يحمرّ كاذبًا على كودٍ سليم، وحارسٌ يكذب أحمرَ
        # يُعلَّم تجاهُلُه كما يُعلَّم الأخضرُ الكاذب.
        for _inner, _src in _re.findall(
                r'const\s*\{([^}]*)\}\s*=\s*require\(\s*["\']\./([^"\']+)["\']\s*\)', _js):
            for _p, _n in _re.findall(r'([A-Za-z_$][\w$]*)\s*:\s*([A-Za-z_$][\w$]*)', _inner):
                _walias[(_jf, _n)] = (_p, _src)

    def _resolve_const(name, home):
        """حرفيّةُ ثابتٍ: من ملفّه أوّلًا، ثمّ عبر الإسناد (بملفّ مصدره)، ثمّ من بقيّة الملفّات."""
        if (home, name) in _wconst:
            return _wconst[(home, name)]
        # ‏`registerCommand(mod.PROP, …)` — تعبيرُ عضوٍ **في موضع الوسيط مباشرةً** بلا ثابتٍ
        # وسيطٍ مسمًّى. كان الحارسُ يعمى عنه فيحمرّ على كودٍ سليم؛ وحارسٌ يكذب أحمرَ يُعلَّم
        # تجاهُلُه كما يُعلَّم الأخضرُ الكاذب. يُحَلّ **بملفّ الوحدة المستوردة أوّلًا**، لأنّ
        # السقوطَ إلى «أوّل اسمٍ مطابق» هو العطبُ الموصوفُ أعلاه بعينه.
        if "." in name:
            _obj, _, _prop = name.partition(".")
            _src = _wmods.get((home, _obj))
            if _src and (_src, _prop) in _wconst:
                return _wconst[(_src, _prop)]
            for (_f3, _n3), _v3 in _wconst.items():
                if _n3 == _prop:
                    return _v3
        alias = _walias.get((home, name))
        if alias:
            prop, src = alias
            # **ملفُّ المصدر أوّلًا** حين يُعرَف — وإلّا فُضّ الاشتباكُ بأوّل ملفٍّ أبجديًّا،
            # وهو خطأٌ صامتٌ حين يتصادم اسمُ ثابتٍ بين وحدتين (وقد تصادم فعلًا).
            if src and (src, prop) in _wconst:
                return _wconst[(src, prop)]
            for (_f, _n), _v in _wconst.items():
                if _n == prop and (not src or _f != home):
                    return _v
        for (_f, _n), _v in _wconst.items():
            if _n == name:
                return _v
        return None

    for _jf in _wfiles:
        _js = _read(os.path.join(ext, _jf))
        for _arg in _re.findall(r"registerCommand\(\s*([^,]+?)\s*,", _js):
            _arg = _arg.strip()
            _lit = _re.fullmatch(r"""["']([^"']+)["']""", _arg)
            _wreg.add(_lit.group(1) if _lit else (_resolve_const(_arg, _jf) or _arg))
    assert not (_wcmds - _wreg), (
        f"أوامرُ معلَنةٌ في مانيفست الترحيب بلا registerCommand: {sorted(_wcmds - _wreg)}")
    for _c in pkg.get("contributes", {}).get("commands", []):
        assert _c.get("title"), f"أمرُ ترحيبٍ بلا عنوان: {_c.get('command')}"
    # (١هـ) [BS-01] كاشفُ قلب الاتّجاه موصولٌ فعلًا: الوحدةُ مستهلَكة، والحارسُ **مُنشَأ** (لا
    #       مستورَدًا فقط — استيرادٌ بلا إنشاءٍ يمرّ `node --check` ولا يشخّص شيئًا: نجاحٌ كاذب)،
    #       ومزوّدُ الإجراءات مسجَّل كي يكون للتشخيص مخرَجُ إصلاحٍ لا مجرّدُ لومٍ أحمر.
    assert "bidi-guard" in js and _re.search(r"new\s+(?:[A-Za-z_$][\w$]*\.)?BidiGuard\(", js), \
        "كاشفُ قلب الاتّجاه غيرُ مُنشَأ في نقطة الدخول (new BidiGuard) — لا تشخيصَ لهجمات قلب الاتّجاه [BS-01]"
    assert "registerCodeActionsProvider" in js and "BidiCodeActionProvider" in js, \
        "لا مزوّدَ إجراءاتٍ لتشخيص الاتّجاه — تشخيصٌ بلا إصلاحٍ لومٌ بلا مخرَج [BS-01]"
    # ومُحدِّدُ المزوّد **مشتقٌّ من مخطّطات الحارس** لا مكتوبٌ بيده: `{scheme:"file"}` وحدَه
    # كان يترك ملفًّا غيرَ محفوظ (أوّلُ ما يُلصَق فيه من الشابكة) مُشخَّصًا بلا مصباحِ إصلاح.
    assert "SCANNED_SCHEMES" in js, (
        "مُحدِّدُ مزوّد الإجراءات لا يُشتَقّ من SCANNED_SCHEMES — تشخيصٌ في مخطّطٍ بلا إصلاحٍ فيه [BS-01]")

    # (١و) [DR-03] شارةُ الطرفيّة موصولة، ورسالتُها **تُسمّي القيدَ منبعيًّا**. الثانية ليست
    #      تدقيقَ صياغة: بدونها يستنتج المستخدمُ أنّ **برنامجَه** لا يُخرِج العربيّةَ صحيحة،
    #      والعطبُ في مكتبة طرفيّةٍ منبعيّةٍ لا في برنامجه.
    assert "activateTerminalNotice" in js, \
        "شارةُ الطرفيّة غيرُ موصولة (activateTerminalNotice) — الحدُّ المنبعيُّ يبقى صامتًا [DR-03]"
    _tn = _read(os.path.join(ext, "terminal-notice.js"))
    assert "xterm" in _tn and "لا في برنامجك" in _tn, \
        "رسالةُ الطرفيّة لا تُسمّي القيدَ منبعيًّا (xterm) ولا تُبرِّئ البرنامج — يُحمَّل وزرَ غيره [DR-03]"

    # (١ز) [BS-01] الكاشفُ **يميّز** ولا يبرز فقط. وهذا **فحصٌ سلوكيٌّ لا نصّيّ**: توكيدٌ
    #      نصّيٌّ على وجود `MARKS` كان يمرّ أخضرَ لو صارت `new Set()` وشُخِّصت كلُّ علامةٍ
    #      مفردة — أي على الانحدار الذي وُجد الحارسُ لمنعه بعينه. فنُشغِّل الوحدةَ ونسألها.
    #      (علاماتُ الاتّجاه المفردة شرعيّةٌ في نصٍّ عربيّ — ٣١٢ منها في نواة نهلة — وتشخيصُها
    #      ضجيجٌ يُدرِّب على العمى، فيصير التحذيرُ غطاءً للهجوم لا حاجزًا دونه.)
    if node:
        _probe = (
            'const s=require(process.argv[1]);'
            'const c=n=>String.fromCharCode(n);'
            'const A=[["RLM",s.scanBidi("x"+c(0x200F)+"y","python").length,0],'
            '["FSI..PDI",s.scanBidi(c(0x2068)+"a"+c(0x2069),"python").length,0],'
            '["PDF-يتيم",s.scanBidi("x"+c(0x202C),"python").length,0],'
            '["RLO-معلَّق",s.scanBidi("#"+c(0x202E)+"م","python").length,1],'
            '["تسرُّب",s.scanBidi("/* "+c(0x202E)+" */ x"+c(0x202C)+";","javascript").length,1]];'
            'const bad=A.filter(([,g,w])=>g!==w);'
            'if(bad.length){console.error(JSON.stringify(bad));process.exit(1)}'
        )
        _r = subprocess.run([node, "-e", _probe, os.path.join(ext, "bidi-scan.js")],
                            capture_output=True, text=True)
        assert _r.returncode == 0, (
            "كاشفُ الاتّجاه لا يميّز الشرعيَّ من المتسرّب — [اسم، ما ردّ، المتوقَّع]: "
            f"{_r.stderr.strip() or _r.stdout.strip()} [BS-01]")
    _bs = _read(os.path.join(ext, "bidi-scan.js"))
    assert "MARKS" in _bs and "OPENERS" in _bs and "CLOSERS" in _bs, \
        "كاشفُ الاتّجاه لا يفصل العلاماتِ عن القوالب (MARKS/OPENERS/CLOSERS) [BS-01]"
    # ولا محرفَ خفيًّا **داخل تعبيرٍ نمطيّ** في الوحدتين: صنفٌ نمطيٌّ فيه محرفٌ لا يُرى لا
    # يراه المراجعُ ولا يمسكه `diff` — وهو أوّلُ ما يجب أن يُرى في كاشفِ الخفيّ نفسِه.
    _INVISIBLE = set(range(0x202A, 0x202F)) | set(range(0x2066, 0x206A)) | {
        0x200B, 0x200C, 0x200D, 0x200E, 0x200F, 0x061C}
    for _mod in ("bidi-scan.js", "arabic-normalize.js"):
        for _m in _re.finditer(r"/\[[^\]\n]*\]/[gimsuy]*", _read(os.path.join(ext, _mod))):
            _bad = sorted({hex(ord(c)) for c in _m.group(0) if ord(c) in _INVISIBLE})
            assert not _bad, (
                f"{_mod}: محرفٌ خفيٌّ حرفيٌّ داخل تعبيرٍ نمطيّ ({_bad}) — استعمل ترميز \\u صريحًا")

    # (١ي) [TY-04] الأشكالُ السياقيّةُ مثبَّتةٌ صراحةً لا موروثة: إطفاءُ «الروابط» نصيحةٌ
    #      لاتينيّةٌ شائعةٌ **تفكّك الكلمةَ العربيّة** إلى حروفٍ منفصلة.
    _sh = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    assert os.path.isfile(_sh), "‏mihrab-shell/package.json مفقود — لا تُقاس الأشكالُ السياقيّة [TY-04]"
    _d = json.load(open(_sh, encoding="utf-8")).get("contributes", {}).get(
        "configurationDefaults", {})
    assert _d.get("editor.fontLigatures") is True, (
        "‏`editor.fontLigatures` غيرُ مضبوطٍ صراحةً — الأشكالُ السياقيّةُ في العربيّة "
        "شرطُ قراءةٍ لا زخرفة، وإطفاؤها يفكّك الكلمة [TY-04]")

    # (١ك) [BS-02] تسميةُ محارف الاتّجاه: موصولةٌ و**مطفأةٌ افتراضيًّا**. الإظهارُ الدائمُ
    #      يملأ نصَّ العربيّة السويَّ برقاقاتٍ على علاماتٍ مشروعة — عودةُ الضجيج بابٍ آخر.
    _bd = os.path.join(ext, "bidi-decorate.js")
    assert os.path.isfile(_bd), "وحدةُ تسمية محارف الاتّجاه مفقودة (bidi-decorate.js) [BS-02]"
    assert "BidiMarkerDecorator" in js and "TOGGLE_CMD" in _read(_bd), \
        "مبدِّلُ أسماء محارف الاتّجاه غيرُ موصول [BS-02]"
    assert _re.search(r"this\.enabled\s*=\s*false", _read(_bd)), \
        "تسميةُ محارف الاتّجاه ليست مطفأةً افتراضيًّا — ضجيجٌ يوميٌّ على علاماتٍ مشروعة [BS-02]"

    # (١ل) [BS-03] حارسُ الأسماء معمَّمٌ على الإنشاء وإعادة التسمية، ومنطقُه في **وحدةٍ
    #      نقيّةٍ مشتركة** لا مكرَّرًا: تكرارُه يعني تباعدَ حارسَين يحرسان الشيءَ نفسَه.
    _vn = os.path.join(ext, "validate-name.js")
    assert os.path.isfile(_vn), "وحدةُ تحقّق الأسماء المشتركة مفقودة (validate-name.js) [BS-03]"
    _ng = _read(os.path.join(ext, "name-guard.js"))
    assert "onDidCreateFiles" in _ng and "onDidRenameFiles" in _ng, \
        "حارسُ الأسماء لا يراقب الإنشاءَ وإعادةَ التسمية — محروسٌ في بابٍ ومفتوحٌ في أوسع [BS-03]"
    assert "activateNameGuard" in js, "حارسُ الأسماء غيرُ موصولٍ في نقطة الدخول [BS-03]"

    # (١م) [ON-03] المساعدةُ داخل المحرّر: بياناتُها **تُولَّد من `site/data/`** في كلّ حزم
    #      (‏build/lib/help_data.py) ولا تُحفَظ نسخةً ثانية — كانت تُحفَظ ويُقارَن تطابقُها، فتعديلُ
    #      الموقع وحدَه كان يُحمِّر CI بعد وقوعه. فيُقاس هنا أنّ الخطأ لا يقع أصلًا:
    _hp = os.path.join(ext, "help-panel.js")
    assert os.path.isfile(_hp), "لوحةُ المساعدة مفقودة (help-panel.js) [ON-03]"
    assert "openHelp" in js or "OPEN_HELP_CMD" in js, \
        "أمرُ المساعدة غيرُ موصولٍ في نقطة الدخول [ON-03]"
    sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        import help_data as _hd
    finally:
        sys.dont_write_bytecode = _dwb
    _hpsrc = _read(_hp)
    # (أ) ما يكتبه المولِّدُ هو ما تقرؤه اللوحة: الملفّاتُ ومجلّدُها.
    for _const, _val in (("GLOSSARY_FILE", _hd.FILES[0]), ("KEYBINDINGS_FILE", _hd.FILES[1]),
                         ("DATA_DIR", _hd.DATA_DIR)):
        assert re.search(r"\b%s\s*=\s*\"%s\"" % (_const, re.escape(_val)), _hpsrc), (
            f"‏help-panel.js لا يقرأ ‎{_const}‎ = «{_val}» الذي يكتبه help_data.py — اللوحةُ فارغة [ON-03]")
    for _df in _hd.FILES:
        assert os.path.isfile(os.path.join(ROOT, "site", "data", _df)), \
            f"بياناتُ المساعدة مفقودة في المصدر: site/data/{_df} [ON-03]"
    # (ب) لا نسخةَ محفوظة: ملفٌّ متعقَّبٌ في data/ يعود فيتباعد عن الموقع بلا حارس.
    _trk = subprocess.run(["git", "ls-files", "--", "extensions/mihrab-welcome/" + _hd.DATA_DIR],
                          cwd=ROOT, capture_output=True, text=True)
    assert _trk.returncode == 0, "‏git ls-files فشل — لا يُقاس أنّ بياناتِ المساعدة غيرُ محفوظة [ON-03]"
    assert not _trk.stdout.strip(), (
        f"بياناتُ المساعدة محفوظةٌ في الامتداد: {_trk.stdout.split()} — تُولَّد من site/data/ "
        f"(‏build/lib/help_data.py)، فاحذفها [ON-03]")
    assert re.search(r"^/%s/$" % _hd.DATA_DIR, _read(os.path.join(ext, ".gitignore")), re.M), \
        "‏extensions/mihrab-welcome/.gitignore لا يتجاهل /data/ — نسخةٌ مولَّدةٌ تُودَع خطأً [ON-03]"
    # (ج) كلُّ خطوةٍ تحزم الامتدادَ تولّدها: البناءُ (المكتبُ والمتصفّحُ من مجلّدٍ واحد)، والتطوير.
    # يُشغَّل فعلًا وعلى المجلّد الذي يُنسَخ إليه الامتداد: الشرطُ ثمّ بايثونُ البناء أوّلَ السطر —
    # لا ذكرُ المسار وحدَه (‏`true …` أو تعليقٌ يمرّان به)، ولا شرطٌ على مجلّدٍ آخرَ يتخطّاه بصمت.
    assert re.search(r'^if \[\[ -d "\$STAGE_EXT/mihrab-welcome" \]\]; then\n'
                     r'\s*"\$PY_BIN" "\$ROOT/build/lib/help_data\.py" "\$STAGE_EXT/mihrab-welcome"',
                     _read(os.path.join(ROOT, "build", "build.sh")), re.M), \
        "‏build.sh لا يولّد بياناتِ المساعدة في امتداد الترحيب المحزوم — اللوحةُ فارغةٌ في المنتَج [ON-03]"
    assert re.search(r'^(\s+)if ext == "mihrab-welcome":\n\1\s+help_data\.sync\(dst\)',
                     _read(os.path.join(ROOT, "build", "dev_sync.py")), re.M), \
        "‏dev_sync.py لا يولّد بياناتِ المساعدة — اللوحةُ فارغةٌ في شجرة التطوير [ON-03]"
    # ولوحةُ المساعدة **تُرشِّح بالتطبيع**: بلا ذلك يبحث المستخدمُ بما يكتبه فلا يجد.
    assert "normalizeArabic" in _read(_hp), \
        "لوحةُ المساعدة لا تستعمل تطبيعَ البحث العربيّ — «لوحه الاوامر» لن تجد «لوحة الأوامر» [ON-03·DX-01]"

    # (١ن) [ON-04] إخبارُ الإصدارات: **بإذنٍ صريح** — محرابٌ لا يمسّ الشبكةَ بلا سؤال.
    _rn = os.path.join(ext, "release-notice.js")
    assert os.path.isfile(_rn), "وحدةُ إخبار الإصدارات مفقودة (release-notice.js) [ON-04]"
    _rnsrc = _read(_rn)
    assert "CONSENT_KEY" in _rnsrc and "askNo" in _rnsrc, \
        "فحصُ الإصدارات بلا إذنٍ صريح — يناقض موقفَ محرابٍ من التتبّع [ON-04]"
    assert "checkForUpdate" in js, "فحصُ الإصدارات غيرُ موصولٍ في نقطة الدخول [ON-04]"

    # (١س) [DX-03] اختصاراتٌ **محايدةٌ للتخطيط**: حرفٌ لاتينيٌّ في اختصارٍ لا يوجد على
    #      لوحةٍ عربيّة — والاختصارُ الذي لا يُعثَر عليه اختصارٌ غيرُ موجود.
    _kbs = pkg.get("contributes", {}).get("keybindings", [])
    assert _kbs, "لا اختصاراتٍ في امتداد الترحيب — المساعدةُ بلا مفتاح [DX-03]"
    _bound = {k.get("command") for k in _kbs}
    assert "mihrab.openHelp" in _bound, "أمرُ المساعدة بلا اختصار [DX-03]"
    # **التمييزُ الدقيق، لا المنعُ الجملة.** المفتاحُ الحرفيُّ في تركيبةٍ (‏`Ctrl+Alt+C`)
    # **يعمل** على التخطيط العربيّ — VS Code يسقط إلى تخطيطٍ لاتينيٍّ للإرسال حين لا تُنتِج
    # لوحةُ المستخدم حرفًا لاتينيًّا. فالعطبُ فيه **اكتشافيٌّ لا وظيفيّ**. ولذلك يوجب الحارسُ:
    #   ‏(١) ألّا يوجد مفتاحٌ حرفيٌّ **بلا مُعدِّل** (ذاك يُكتَب في الملفّ فيُبتلَع الحرف).
    #   ‏(٢) أن يُسرَد اختصارُ المساعدة في خطوة الجولة، فيجده من لا يقرأ لوحتَه.
    _FUNCTION_KEY = _re.compile(r"^f\d{1,2}$")
    _MODIFIERS = {"ctrl", "shift", "alt", "cmd", "meta", "win"}
    _help_key = next((k.get("key", "") for k in _kbs if k.get("command") == "mihrab.openHelp"), "")
    for _k in _kbs:
        for _field in ("key", "mac", "linux", "win"):
            _combo = (_k.get(_field) or "").strip().lower()
            if not _combo:
                continue
            for _chord in _combo.split():
                _parts = [p for p in _chord.split("+") if p]
                if not _parts:
                    continue
                assert (len(_parts) > 1 or _FUNCTION_KEY.match(_parts[-1])
                        or _parts[-1] in _MODIFIERS), (
                    f"اختصارُ «{_k.get('command')}» يستعمل مفتاحًا حرفيًّا بلا مُعدِّل "
                    f"(«{_chord}») — يُبتلَع حرفًا في المحرّر بدل أن يُنفَّذ [DX-03]")
    _steps_md = " ".join(
        _read(os.path.join(ext, "media", m)) for m in os.listdir(os.path.join(ext, "media"))
        if m.endswith(".md"))
    assert _help_key and _help_key.upper() in _steps_md.upper(), (
        f"اختصارُ المساعدة «{_help_key}» غيرُ مسرودٍ في وسائط الجولة — الاختصارُ الذي لا "
        f"يُعثَر عليه اختصارٌ غيرُ موجود [DX-03]")

    # (٢) كلّ أمر معلَن في المانيفست مُسجَّل فعلًا (احتواء لا تطابق تامّ: يجوز أن يسجّل JS
    #     أمرًا داخليًّا غير معلَن، لكن كلّ معلَن يجب أن يُنفَّذ). يُعاد استعمال المسح الموزّع
    #     أعلاه (`_wreg`) بدل مسحٍ ثانٍ مقصورٍ على نقطة الدخول: كان الثاني أضيق من الأوّل،
    #     فيمرّ أمرٌ سجّلته وحدةٌ مستقلّةٌ في الأوّل ويسقط في الثاني — تناقضٌ في الحارس نفسِه.
    manifest_cmds = {c.get("command") for c in contrib.get("commands", [])}
    assert manifest_cmds, "لا أوامر معلَنة في امتداد الترحيب"
    missing = manifest_cmds - _wreg
    assert not missing, f"أوامر معلَنة في المانيفست بلا registerCommand في JS: {missing}"
    # كلّ أمر معلَن له عنوان غير فارغ (يظهر في لوحة الأوامر).
    for c in contrib.get("commands", []):
        assert c.get("title"), f"أمر بلا عنوان: {c.get('command')}"

    # (٣) الجولة: خطوات تشير لوسائط ماركداون موجودة، ومعرّفات فريدة، وactivationEvents مربوط.
    walks = contrib.get("walkthroughs", [])
    assert walks, "لا جولات (walkthroughs) في امتداد الترحيب"
    seen_step_ids = set()
    for w in walks:
        assert w.get("id") and w.get("title") and w.get("description"), f"عقد جولة ناقص: {w.get('id')}"
        # ملاحظة: onWalkthrough:<id> يولّده VS Code تلقائيًّا من contributes.walkthroughs (≥1.74)،
        # فلا نُلزِمه صراحةً في activationEvents (كان زائدًا يحذّر منه المحرّر). التنشيط مضمون بـ
        # onStartupFinished (يُفحَص أعلاه) + التوليد التلقائيّ. [تدقيق #6]
        steps = w.get("steps", [])
        assert steps, f"جولة بلا خطوات: {w['id']}"
        for st in steps:
            sid = st.get("id")
            assert sid and sid not in seen_step_ids, f"معرّف خطوة مفقود/مكرّر: {sid}"
            seen_step_ids.add(sid)
            assert st.get("title") and st.get("description"), f"خطوة ناقصة: {sid}"
            md = (st.get("media") or {}).get("markdown")
            assert md, f"خطوة بلا وسيط ماركداون: {sid}"
            mp = os.path.join(ext, *md.lstrip("./").split("/"))
            assert os.path.isfile(mp), f"وسيط جولة مفقود: {md} (للخطوة {sid})"
            # أيّ رابط command: في وصف الخطوة يجب أن يشير لأمر معلَن (لا رابط ميّت).
            # وأوامرُ المنبع المستدعاةُ من الجولة تُسرَد **بالاسم** لا بقاعدةٍ عامّة
            # (`workbench.*` مثلًا): قاعدةٌ عامّةٌ تُمرِّر خطأً مطبعيًّا في اسمٍ منبعيّ،
            # والقائمةُ الصريحةُ تُفشِله. وكلُّ اسمٍ هنا متحقَّقٌ منه في المنبع المثبَّت.
            for cmd in _re.findall(r"command:([A-Za-z0-9_.]+)", st["description"]):
                assert cmd in manifest_cmds or cmd in UPSTREAM_CMDS_IN_WALKTHROUGH, (
                    f"رابط أمر ميّت «{cmd}» في الخطوة {sid}")


@check("كلُّ مرقِّعٍ على القرص مسجَّلٌ في المانيفست [PM-01]")
def _every_patcher_registered():
    """المانيفستُ كان يُقرأ في اتّجاهٍ واحد: **مسجَّلٌ ⇐ موجودٌ على القرص**.

    والاتّجاهُ الآخرُ هو الذي يُؤذي: مُرقِّعٌ يُكتَب ويُوصَل بالبناء **ولا يُسجَّل** لا
    يدخل L1 إطلاقًا — لا مرساةَ تُفحَص، ولا idempotency، ولا نهاياتُ سطر. ولا رسالةَ
    تقول ذلك: القائمةُ تمرّ خضراءَ على ما فيها، والغائبُ غائبٌ عن العدّ أيضًا.

    وثمنُه قِيس: `patch_welcome_web_entries.py` بقي خارجَ القائمة، فمرّت مِرساتُه ذاتُ
    الـ`\n` الحرفيّ من كلّ طبقة، ونجح البناءُ على لينكس، **وسقط على ويندوز بعد `npm ci`
    وترقيعِ المنبع كلِّه**. خمسةُ مرقِّعاتٍ كانت خارج القائمة يومَ كُتِب هذا الحارس.

    والتصنيفُ إلزاميّ لا اختياريّ: إمّا `PATCHERS` (يُقاس على مصدر منبعٍ نظيف في L1)
    وإمّا `BUILD_PATCHERS` (لا مصدرَ منبعٍ له — ناتجُ بناءٍ أو سكربتُ VSCodium، وقاطعُه
    L2). و**لا ثالثَ**: ثالثٌ يعني بابًا يعود منه الصنفُ نفسُه.
    """
    import glob
    on_disk = sorted(os.path.basename(p) for p in
                     glob.glob(os.path.join(ROOT, "build", "patch_*.py")) +
                     glob.glob(os.path.join(ROOT, "build", "bake_*.py")))
    assert on_disk, "لا مرقِّعاتٍ في build/ — مسارٌ خاطئٌ في الحارس نفسِه"
    src = {p for p, _m, _t in M.PATCHERS}
    build = set(M.BUILD_PATCHERS)
    both = src & build
    assert not both, (
        "مرقِّعاتٌ في القائمتين معًا: " + "، ".join(sorted(both)) +
        " — والتصنيفُ يحدّد أيُّ طبقةٍ تقيسها، فالازدواجُ يعني قياسًا متناقضًا [PM-01]")
    missing = [p for p in on_disk if p not in src and p not in build]
    assert not missing, (
        "مرقِّعاتٌ على القرص خارجَ المانيفست: " + "، ".join(missing) +
        " — ومرقِّعٌ غيرُ مسجَّلٍ لا يدخل L1: لا مرساةَ تُفحَص ولا نهاياتُ سطرٍ تُجرَّب، "
        "ولا شيءَ يقول ذلك. سجّله في PATCHERS (له مصدرُ منبعٍ نظيف) أو في "
        "BUILD_PATCHERS (يعمل على ناتج بناءٍ أو سكربتِ VSCodium) [PM-01]")
    ghost = [p for p in sorted(src | build) if p not in on_disk]
    assert not ghost, (
        "مسجَّلٌ ولا وجودَ له على القرص: " + "، ".join(ghost) + " [PM-01]")


@check("مداخلُ المتصفّح موصولةٌ وخاليةٌ من العقدة [WEB-06]")
def _web_extension_entries():
    """‏`main` بلا `browser` ⇒ الامتدادُ **يسقط من بناء المتصفّح كلِّه**، لا ميزةٌ منه.

    والقاعدةُ منبعيّة: مضيفُ الويب لا يُحمِّل امتدادًا بلا `browser`، فلا تُقرأ حتّى
    مساهماتُه التصريحيّة. وأثرُها مقيسٌ لا مفترَض: بناءُ محرابٍ الثابتُ خرج بلا
    جولاتِ ترحيبه — غيابٌ من حقلٍ واحدٍ ناقص، وصامت (لا رسالةَ ولا سجلّ: امتدادٌ لا يُحمَّل لا يشكو).

    والحارسُ يقيس **أربعةَ مفاصلَ لا نيّة**:
      (أ) الحقلُ موجودٌ ويشير إلى ما يكتبه البناءُ فعلًا لا إلى مسارٍ مُخترَع؛
      (ب) المصدرُ موجودٌ على القرص — والمانيفستُ يَعِد به؛
      (ج) حلقةُ الحزم في `patch_bundle_extensions.py` تسمّي الامتدادَ بالاسم؛
      (د) **ولا وحدةَ عقدةٍ تبلغه عبر أيّ سلسلةِ استيراد**. والأخيرُ هو الانحدارُ
          الواقعيُّ: يكفي أن يستورد فرعٌ من الشجرة `fs` يومًا ليفشل الحزمُ في البناء
          — أو أسوأ، ليمرّ ويسقط التنشيطُ عند المستخدم. فتُمشى السلسلةُ هنا في
          أجزاء من الثانية، بلا esbuild وبلا بناء.
    """
    import re as _re
    NODE_BUILTINS = {
        "fs", "path", "os", "child_process", "crypto", "util", "url", "http", "https",
        "net", "tls", "stream", "zlib", "worker_threads", "module", "vm", "process",
        "buffer", "events", "assert", "readline", "tty", "dns", "cluster", "perf_hooks",
    }
    inject = _read(os.path.join(ROOT, "build", "patch_bundle_extensions.py"))
    reach = {}
    for name in ("mihrab-welcome",):
        base = os.path.join(ROOT, "extensions", name)
        assert os.path.isdir(base), f"امتدادٌ مفقود: extensions/{name} — لا يُقاس ما يبلغه في الويب [WEB-06]"
        pkg = json.load(open(os.path.join(base, "package.json"), encoding="utf-8"))
        if not pkg.get("main"):
            continue  # امتدادٌ تصريحيٌّ بحت: يعمل في الويب بلا مدخل
        browser = pkg.get("browser")
        assert browser == "./dist/web/extension.js", (
            "‏%s: `browser` = %r — وبلا هذا الحقل يسقط الامتدادُ من بناء المتصفّح "
            "كلِّه، لا مساهماتِه التصريحيّةَ حتّى [WEB-06]" % (name, browser))
        src = os.path.join(base, "extension.web.js")
        assert os.path.isfile(src), (
            "‏%s: المانيفستُ يَعِد بـ%s ولا `extension.web.js` يُحزَم منه [WEB-06]"
            % (name, browser))
        assert "for _wext in mihrab-welcome;" in inject, (
            "حلقةُ حزم مداخل المتصفّح غابت عن كتلة الحقن — المانيفستُ يَعِد والبناءُ "
            "لا يفي [WEB-06]")
        assert "dist/web/extension.js" in inject and "esbuild" in inject, (
            "كتلةُ الحقن لا تحزم إلى `dist/web/extension.js` بـesbuild [WEB-06]")

        # (د) مشيُ سلسلة الاستيراد. يُتتبَّع النسبيُّ وحدَه؛ والمُطلَقُ إمّا `vscode`
        #     (يحلّها المضيف) وإمّا مبنيٌّ في العقدة فيُرفَض باسم السلسلة التي أوصلته.
        seen = set()
        reach[name] = seen
        stack = [(os.path.abspath(src), ())]
        while stack:
            f, chain = stack.pop()
            if f in seen or not os.path.isfile(f):
                continue
            seen.add(f)
            here = chain + (os.path.relpath(f, base).replace(os.sep, "/"),)
            # ‏`_code` لا `_read`: توثيقُ هذه الوحدات يذكر `require("fs")` بحرفيّته
            # ليشرح الفخَّ — فقراءةُ الخامِ تُحصي الشرحَ استيرادًا وتُنذِر كاذبةً.
            for req in _re.findall(r'require\(\s*"([^"]+)"\s*\)', _code(_read(f))):
                if req == "vscode":
                    continue
                if not req.startswith("."):
                    bare = req[5:] if req.startswith("node:") else req
                    assert bare not in NODE_BUILTINS, (
                        "‏%s: وحدةُ العقدة «%s» تبلغ مدخلَ المتصفّح عبر %s — وesbuild "
                        "يحلّ `require` نصًّا، فحتّى داخلَ دالّةٍ لا تُستدعى هناك "
                        "يسقط الحزمُ [WEB-06]" % (name, req, " ⇐ ".join(here)))
                    continue
                nxt = os.path.normpath(os.path.join(os.path.dirname(f), req))
                if not nxt.endswith(".js"):
                    nxt += ".js"
                stack.append((nxt, here))

    # وكلُّ أمرٍ معلَنٍ في مانيفست الترحيب يجد مُسجِّلًا في **المدخلَين**: مدخلُ العقدة
    # يُفحَص في حارسٍ سابق، والمتصفّحُ يقرأ المانيفستَ نفسَه — فأمرٌ بلا مُسجِّلٍ هناك
    # يردّ «الأمرُ غيرُ معروف»، وهي رسالةُ عطبٍ يقرؤها المستخدمُ خللًا في جهازه لا
    # حدًّا معلَنًا في منتَج. (والحدُّ المعلَنُ يُعلَّم؛ العطبُ المزعومُ يُفقِد الثقة.)
    wbase = os.path.join(ROOT, "extensions", "mihrab-welcome")
    if "mihrab-welcome" in reach:
        # المعرّفُ قد يُذكَر حرفيًّا في المدخل أو يُستورَد ثابتًا من وحدته، فتُقرأ
        # **كلُّ وحدةٍ يبلغها المدخلُ فعلًا** — لا قائمةٌ مكتوبةٌ بيد. وقد كتبتُ القائمةَ
        # أوّلًا فسقط منها `help-panel` وحدَه، فأنذر الحارسُ بحقٍّ عن أمرٍ مُسجَّل:
        # قائمةُ يدٍ تُنتِج إنذارًا كاذبًا اليوم وصمتًا كاذبًا غدًا. والمجموعةُ محسوبةٌ
        # سلفًا في مشي السلسلة أعلاه، فلا قراءةَ ثانيةً للشجرة.
        blob = "\n".join(_read(f) for f in sorted(reach["mihrab-welcome"]))
        pkg = json.load(open(os.path.join(wbase, "package.json"), encoding="utf-8"))
        declared = [c["command"] for c in pkg["contributes"]["commands"]]
        missing = [c for c in declared if ('"%s"' % c) not in blob]
        assert not missing, (
            "أوامرُ معلَنةٌ بلا مُسجِّلٍ في مدخل المتصفّح: " + "، ".join(missing) +
            " — والمانيفستُ واحدٌ للمنصّتين، فتظهر في لوحة الأوامر هنا وتردّ «الأمرُ "
            "غيرُ معروف» بدل أن تقول ما الحدُّ وأين البديل [WEB-06]")


@check("معجم عناوين الإعدادات: موصول، بلا مفاتيح مكرّرة، وبلا نصفِ ترجمة")
def _settings_lexicon_sound():
    """يحرس رقعةَ تعريب عناوين لوحة الإعدادات — وأخطرُ ما فيها يقع صامتًا.

    **المفاتيح المكرّرة** هي العطبُ الأوّل: خريطتان تُبنيان من `Object.entries`، فمفتاحٌ
    مكرّرٌ لا يُخطئ وقتَ التشغيل — الأخيرُ يفوز والأوّلُ يختفي. وقع هذا فعلًا (ثمانيةُ
    مفاتيح) ولم يكشفه إلّا التصريفُ بـ‏`tsc` (‏TS1117). لكنّ التصريفَ يجري في بناءٍ
    كاملٍ يستغرق عشراتِ الدقائق، فالحارسُ هنا يزيحه إلى ثانيةٍ واحدة.

    **الوصل** هو العطبُ الثاني، وهو صامتٌ أيضًا: معجمٌ سليمٌ لا يُستدعى = واجهةٌ
    إنجليزيّةٌ وكلُّ الفحوص خضراء.

    **إملاء حرف الجرّ** ثالثًا: «بـالدفع» و«لـالمحرّر» خطأٌ صريحٌ يراه المستخدم في كلّ
    بندٍ تولّده القاعدة، فنمنع كتابةَ التطويل قبل «ال» في القوالب.
    """
    import importlib.util
    import re as _re

    patcher = os.path.join(BUILD, "patch_settings_labels.py")
    if not os.path.isfile(patcher):
        return  # لا رقعة في هذا الفرع — تخطٍّ

    lex_path = os.path.join(ROOT, "patches", "core", "mihrabSettingsLexicon.ts")
    assert os.path.isfile(lex_path), (
        "patches/core/mihrabSettingsLexicon.ts مفقود — الرقعة تستورده ولا تنسخه.")
    lex = _read(lex_path)

    # ── مفاتيح مكرّرة داخل كلّ خريطة على حدة ──
    for map_name in ("PHRASES", "WORDS", "ADJECTIVES"):
        i = lex.find(f"const {map_name} = new Map")
        assert i >= 0, f"{map_name} غير معرَّفة في المعجم."
        j = lex.find("}))", i)
        assert j > i, f"لم أجد نهاية {map_name}."
        keys = _re.findall(r"^\t'([^']+)':", lex[i:j], _re.M)
        dupes = sorted({k for k in keys if keys.count(k) > 1})
        assert not dupes, (
            f"{map_name}: مفاتيح مكرّرة {dupes} — الأخير يفوز صامتًا وقتَ التشغيل "
            f"(‏tsc يرفضها بـTS1117، لكنّ ذلك بعد بناءٍ كامل).")
        assert keys, f"{map_name} فارغة."
        # لا مفتاحَ بحروفٍ كبيرة: البحثُ يجري بـtoLowerCase فمفتاحٌ كبيرٌ ميّتٌ أبدًا.
        upper = [k for k in keys if k != k.lower()]
        assert not upper, (
            f"{map_name}: مفاتيح بحروفٍ كبيرة {upper[:5]} — المطابقة تجري بعد "
            f"toLowerCase فهي شيفرةٌ ميّتة.")

    # ── القيم عربيّة فعلًا (قيمةٌ لاتينيّة = ترجمةٌ منسيّة تمرّ صامتة) ──
    vals = _re.findall(r"^\t'[^']+': '([^']*)',", lex, _re.M)
    assert vals, "لم أستخرج أيّ قيمة من المعجم — تغيّر شكلُ الملفّ؟"
    non_ar = [v for v in vals if not _re.search(r"[؀-ۿ]", v)]
    assert not non_ar, f"قيمٌ بلا حرفٍ عربيّ: {non_ar[:5]}"

    # ── إملاء حرف الجرّ: لا تطويلَ قبل «ال» في أيّ قالب ──
    # محصورٌ في كتلة القواعد وحدها: التوثيقُ أعلاه يقتبس الخطأَ ليشرحه، فبحثٌ في
    # الملفّ كلّه كان سيصطاد شرحَ العطب بدل العطب.
    _ri = lex.find("const RULES")
    _rj = lex.find("\n];", _ri)
    rules_block = lex[_ri:_rj] if _ri >= 0 else ""
    assert rules_block, "لم أجد كتلة RULES في المعجم."
    bad = _re.findall(r"[بل]ـال", rules_block)
    assert not bad, (
        "قالبٌ يكتب «بـال/لـال» — الصواب «بال» و«لل» عبر joinPreposition.")
    assert "function joinPreposition" in lex, (
        "joinPreposition مفقودة — قواعدُ Allow/For ستُنتج «بـالدفع».")

    # ── الوصل: خطوةٌ في خطّة التطبيق (يطبّقها المنفِّذ في البناء والتشغيل الحيّ) ──
    assert ("patcher", "build/patch_settings_labels.py", ".") in [tuple(x) for x in M.APPLY_STEPS], (
        "رقعةُ عناوين الإعدادات ليست خطوةً («patcher»، «build/patch_settings_labels.py»، «.») في APPLY_STEPS — "
        "لا يطبّقها أحد: كلّ الفحوص خضراء وعناوينُ الإعدادات تبقى إنجليزيّة.")

    src = _read(patcher)
    assert "arabizeSettingText" in src and "wordifyKey" in src, (
        "المرقِّع لا يشير إلى wordifyKey/arabizeSettingText — انجرفت الرقعة عن هدفها.")

    # ── المرساة موجودة في المنبع **فعلًا** ──
    # الصيغةُ الأولى من هذا الفحص كانت تقرأ نصَّ المرقِّع وتزعم أنّها تفحص المنبع —
    # فحصٌ يُطمئن ولا يكشف شيئًا (رصدته المراجعة الهندسيّة). هنا نقرأ ملفَّ المنبع
    # نفسَه، فينكشف انجرافُ `wordifyKey` عند ترقية المنبع لا بعد ساعةِ بناءٍ ضائعة.
    # **وكلُّ مرساةٍ تُقاس في ملفِّها هي.** كانت هذه الحلقةُ تقرأ `preferences.ts` وحدَه
    # ثمّ تفحص فيه مراسيَ **كلِّ** ملفّات المرقِّع — ومنها مرساةٌ تخصّ
    # ‏`preferencesModels.ts`. فبقيت خضراءَ على 1.121 بمصادفةِ ورودِ النصّ في الملفّين،
    # واحمرّت عند الترقية إلى 1.126 على انجرافٍ **لم يقع**: المرساةُ في مكانها من ملفّها،
    # والمرقِّعُ يطبّق (L1 أخضر). وحارسٌ يسمّي عطبًا غيرَ واقعٍ يُرسِل القارئَ إلى إصلاح
    # ما ليس مكسورًا — وهو أسوأُ من صمته.
    spec = importlib.util.spec_from_file_location("_mihrab_settings_labels", patcher)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # **وتُقاس على لقطة L1 لا على شجرة المنبع.** كانت تقرأ `.upstream/vscode`، فتتخطّى في
    # الفحص السريع (لا منبع)، وتتخطّى بعد البناء أيضًا: الملفّان مرقَّعان سلفًا فيحملان
    # الوسمَ والمراسي مستهلكة. فما قيست مرساةٌ واحدةٌ في أيّ موضعٍ من CI — قِيس: مرساةٌ
    # محرَّفةٌ في المرقِّع بقيت 88/88 تحت `MIHRAB_REQUIRE_UPSTREAM=1`. واللقطةُ نظيفةٌ مودَعة،
    # ووسمُها محروسٌ بالمثبَّت، فالقياسُ واحدٌ في كلّ مكان.
    for _rel, _mark, edits in mod.FILES:
        clean = os.path.join(ROOT, "tests", "apply", "snapshot", *_rel.split("/"))
        assert os.path.isfile(clean), (
            f"لا {_rel} في لقطة المنبع — شغّل: python tests/apply/refresh_snapshot.py")
        text = _read(clean)
        for old, _new, count in edits:
            found = text.count(old.replace("\n", "\r\n")) + text.count(old)
            assert found >= count, (
                f"مرساةٌ مفقودة من منبع {_rel} (وُجدت {found}/{count}): "
                f"{old.splitlines()[0][:80]} — انجرف المنبع؟")


@check("رُقَعُ النواة: رأسُ كلّ جزءٍ يطابق عدَّ أسطره (‏@@‎ لا يُحسَب باليد)")
def _core_patch_hunk_headers_are_consistent():
    """‏`git apply` يرفض الرقعةَ كلَّها برسالة «corrupt patch at line N» إن كذب الرأس.

    وقد وقع: عُدِّل جزءٌ في `010-editor-text-direction.patch` وحُسِب الرأسُ باليد فزاد
    سطرًا، فمات البناءُ بعد ثلاث دقائق برسالةٍ تشير إلى **رقمِ سطرٍ في الرقعة** لا إلى
    الرأس الكاذب. والفحصُ هنا يمسكه في جزءٍ من ثانيةٍ ويسمّي الجزءَ والفرق.

    والعدُّ يتخطّى `\\ No newline at end of file` — سطرُ بيانٍ لا سطرُ محتوى.
    """
    core = os.path.join(ROOT, "patches", "core")
    patches = sorted(f for f in os.listdir(core) if f.endswith(".patch"))
    assert patches, "لا رُقَعَ نواةٍ في patches/core — الفحصُ يحرس العدم."
    hunks_seen = 0
    bad = []
    for name in patches:
        lines = _read(os.path.join(core, name)).split("\n")
        i = 0
        while i < len(lines):
            m = re.match(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", lines[i])
            if not m:
                i += 1
                continue
            hunks_seen += 1
            want_old = int(m.group(2) or 1)
            want_new = int(m.group(4) or 1)
            old = new = 0
            j = i + 1
            while j < len(lines):
                L = lines[j]
                if L[:2] == "@@" or L[:11] == "diff --git " or L[:6] == "index " \
                        or L[:4] == "--- " or L[:4] == "+++ ":
                    break
                if L[:1] == chr(92):        # ‏\ No newline at end of file
                    j += 1
                    continue
                if L[:1] == "-":
                    old += 1
                elif L[:1] == "+":
                    new += 1
                elif L[:1] == " ":
                    old += 1
                    new += 1
                else:
                    break               # سطرٌ فارغٌ في الذيل أو نصٌّ غريب: نهايةُ الجزء
                j += 1
            if (old, new) != (want_old, want_new):
                bad.append(name + " سطر " + str(i + 1) + ": الرأسُ يقول -"
                           + str(want_old) + " +" + str(want_new) + " والعدُّ -"
                           + str(old) + " +" + str(new))
            i = j
    assert hunks_seen >= 20, (
        str(hunks_seen) + " جزءًا فقط عُدَّ في " + str(len(patches)) + " رقعة — "
        "المِسطرةُ لا تقرأ الرُقَع، وكلُّ توكيدٍ بعدها يمرّ على العمى.")
    assert not bad, ("رؤوسُ أجزاءٍ لا تطابق عدَّ أسطرها ⇒ `git apply` يرفض الرقعةَ "
                     "كلَّها: " + " · ".join(bad))


@check("مسارُ رسم الطرفيّة `off` [DR-05/ب] — ‏WebGL يرسم خليّةً خليّةً فلا تتّصل العربيّة")
def _terminal_gpu_is_off():
    """‏`DR-05` أقفل مسارَ **المحرّر** الرسوميّ بحجّة «طبقةُ GPU بلا معالجة اتّجاه».

    والحجّةُ نفسُها لم تكن مطبَّقةً على الطرفيّة — وهي السطحُ الذي يقرأ فيه المستخدمُ
    مخرَجَ برنامجه. وافتراضُ المنبع `auto` ⇒ WebGL، وقِيس على المشحون: أربعُ لوحاتِ
    رسمٍ وصفرُ صفوفٍ في DOM. ومسارُ WebGL يرسم من **أطلسِ رسومٍ خليّةً خليّة**، فالوصلُ
    السياقيُّ العربيُّ مستحيلٌ بنيويًّا: «مرحبا» ستّةُ حروفٍ منفصلة. وبلّغ المستخدمُ عنه
    بالاسم: «الحروف مقطعة».

    والحارسُ يمنع سقوطَ المفتاح صامتًا: إسقاطُه لا يرمي خطأً ولا يكسر بناءً — تعود
    الطرفيّةُ إلى WebGL وتتقطّع الحروفُ من جديد، ولا حارسَ حيًّا يبلغ هذا السطح.

    ويُقاس مع `editor.experimentalGpuAcceleration`: الحجّةُ واحدةٌ، فانفرادُ أحدهما
    بالقفل يعني أنّ الآخرَ سقط بلا قرار.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    assert os.path.isfile(shell), "‏mihrab-shell/package.json مفقود — الفحصُ يحرس العدم."
    defaults = json.load(open(shell, encoding="utf-8")).get(
        "contributes", {}).get("configurationDefaults", {})
    assert len(defaults) >= 20, (
        "‏" + str(len(defaults)) + " مفتاحًا فقط في configurationDefaults — الجردُ لا يُقرأ، "
        "وكلُّ توكيدٍ بعده يمرّ على العمى.")
    term = defaults.get("terminal.integrated.gpuAcceleration")
    assert term == "off", (
        "‏`terminal.integrated.gpuAcceleration` = " + repr(term) + " لا `off` — الطرفيّةُ "
        "ترسم بـWebGL خليّةً خليّةً من أطلسِ رسوم، فتتقطّع الحروفُ العربيّة [DR-05/ب].")
    ed = defaults.get("editor.experimentalGpuAcceleration")
    assert ed == "off", (
        "‏`editor.experimentalGpuAcceleration` = " + repr(ed) + " لا `off` — الحجّةُ واحدةٌ "
        "للسطحين، وانفرادُ الطرفيّة بالقفل يعني أنّ المحرّرَ سقط بلا قرار [DR-05].")


_CHAT_PROGRESS_KEY, _CHAT_PROGRESS_VALUE = "chat.experimental.persistentProgress", "drawMonochromeNoIcon"


def _chat_progress_errors(defaults, constants_ts, config_ts, ext_point_ts):
    """أخطاءُ افتراض مؤشّر «يعمل…» في قشرة محراب مقابلَ المنبع: المفتاحُ مضبوطٌ على «بلا علامة»، والمفتاحُ والقيمةُ
    معرَّفان في constants.ts (‏ChatConfiguration.PersistentProgress وChatProgressAnimation)، وكتلةُ الإعداد في
    chatProgressConfiguration.ts يقبل المنبعُ افتراضَ امتدادٍ لها: نطاقُها (إن وُجد) من ‏allowedScopes في
    configurationExtensionPoint.ts، وبلا ‏disallowConfigurationDefault — وإلّا حذف المنبعُ افتراضَنا بتحذيرٍ في السجلّ
    وحده. نصٌّ لا ملفّ."""
    import re
    errs = []
    got = defaults.get(_CHAT_PROGRESS_KEY)
    if got != _CHAT_PROGRESS_VALUE:
        errs.append(f"`{_CHAT_PROGRESS_KEY}` = {got!r} لا {_CHAT_PROGRESS_VALUE!r} — يعود المؤشّرُ يرسم علامةَ VS Code "
                    "أسفل الردّ الجاري (extensions/mihrab-shell/package.json)")
    key = re.search(r"\bPersistentProgress = '([^']+)'", constants_ts)
    if not key or key.group(1) != _CHAT_PROGRESS_KEY:
        errs.append(f"المنبعُ سمّى المفتاحَ {repr(key.group(1)) if key else 'اسمًا آخر'} لا {_CHAT_PROGRESS_KEY!r} — "
                    "افتراضُ القشرة يقع على مفتاحٍ لا يقرؤه أحد؛ حدِّث المفتاحَ في extensions/mihrab-shell/package.json "
                    "و_CHAT_PROGRESS_KEY")
    enum = re.search(r"export enum ChatProgressAnimation \{(.*?)\}", constants_ts, re.S)
    values = set(re.findall(r"=\s*'([^']+)'", enum.group(1))) if enum else set()
    if _CHAT_PROGRESS_VALUE not in values:
        errs.append(f"{_CHAT_PROGRESS_VALUE!r} ليست من قيم ChatProgressAnimation في المنبع ({sorted(values)}) — "
                    "القارئُ يردّها إلى off أو يُنذر؛ اختر القيمةَ الجديدة التي تُخفي العلامة، وحدِّث القشرةَ "
                    "و_CHAT_PROGRESS_VALUE وعقودَ patches/manifest.py")
    allowed = re.search(r"const allowedScopes = \[(.*?)\];", ext_point_ts)
    allowed = set(re.findall(r"ConfigurationScope\.(\w+)", allowed.group(1))) if allowed else set()
    if not allowed:
        errs.append("لا ‏allowedScopes في configurationExtensionPoint.ts — تغيّر قبولُ افتراضات الامتدادات في المنبع؟ "
                    "اقرأه وحدِّث هذا الفحصَ وعقدَه")
    block = re.search(r"\[ChatConfiguration\.PersistentProgress\]: \{(.*?)\n\t\},", config_ts, re.S)
    if not block:
        errs.append("لا كتلةَ [ChatConfiguration.PersistentProgress] في chatProgressConfiguration.ts — نُقل الإعداد؟ "
                    "ابحث عن ChatConfiguration.PersistentProgress في المنبع وحدِّث مسارَ اللقطة وعقدَها")
    else:
        scope = re.search(r"['\"]?\bscope['\"]?\s*:\s*ConfigurationScope\.(\w+)", block.group(1))
        if scope and allowed and scope.group(1) not in allowed:
            errs.append(f"إعدادُ المؤشّر صار بنطاق {scope.group(1)} وافتراضاتُ الامتدادات لا تُقبل إلّا لـ{sorted(allowed)} — "
                        "يحذف المنبعُ افتراضَنا بتحذيرٍ في السجلّ، فتعود العلامة (الافتراضُ يحتاج رقعةً لا configurationDefaults)")
        if re.search(r"\bdisallowConfigurationDefault:\s*true", block.group(1)):
            errs.append("إعدادُ المؤشّر صار ‏disallowConfigurationDefault — يحذف المنبعُ افتراضَنا بتحذيرٍ في السجلّ، "
                        "فتعود العلامة (الافتراضُ يحتاج رقعةً لا configurationDefaults)")
    return errs


@check("مؤشّرُ «يعمل…» في المحادثة بلا علامة VS Code: افتراضُ القشرة = مفتاحُ المنبع وقيمتُه، ويقبله المنبعُ من امتداد [BR-07]")
def _chat_progress_default():
    """‏`chat.experimental.persistentProgress` افتراضُه في المنبع `draw`: علامةُ VS Code الملوّنة تُرسم متحرّكةً أسفل الردّ
    الجاري حتّى يكتمل. وقشرةُ محراب تضبطه `drawMonochromeNoIcon`. ولا مرقِّعَ يمسّه، فلو انجرف المنبعُ عادت العلامةُ
    بصمت: عقودُ L1 (‏patches/manifest.py) تقيس أنّ القيمةَ لا تُرسَم وتُخفي الخانة، وهنا يُقاس أنّ القشرةَ تقول القيمةَ
    التي يعرفها المنبع وأنّ المنبعَ يقبلها من امتداد."""
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    vs = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "workbench")
    snap = os.path.join(vs, "contrib", "chat")
    constants_ts = _read(os.path.join(snap, "common", "constants.ts")).replace("\r\n", "\n")
    config_ts = _read(os.path.join(snap, "browser", "chatProgressConfiguration.ts")).replace("\r\n", "\n")
    ext_point_ts = _read(os.path.join(vs, "api", "common", "configurationExtensionPoint.ts")).replace("\r\n", "\n")
    base = (defaults, constants_ts, config_ts, ext_point_ts)
    errs = _chat_progress_errors(*base)
    assert not errs, " · ".join(errs)
    # اختبارٌ ذاتيّ: كلُّ عطبٍ واقعيٍّ يُحمِّر.
    head = "\t\ttype: 'string',\n\t\tdefault: ChatProgressAnimation.Draw,"

    def with_line(line):
        return config_ts.replace(head, "\t\ttype: 'string',\n\t\t" + line + "\n\t\tdefault: ChatProgressAnimation.Draw,", 1)
    for label, args, frag in (
            ("افتراضُ المنبع draw", ({**defaults, _CHAT_PROGRESS_KEY: "draw"},) + base[1:], "يرسم علامةَ"),
            ("المفتاحُ محذوف", ({k: v for k, v in defaults.items() if k != _CHAT_PROGRESS_KEY},) + base[1:], "يرسم علامةَ"),
            ("المنبعُ أعاد تسمية المفتاح", (defaults, constants_ts.replace(
                "'chat.experimental.persistentProgress'", "'chat.progress.animation'", 1), config_ts, ext_point_ts),
             "سمّى المفتاحَ"),
            ("المنبعُ أسقط القيمة", (defaults, constants_ts.replace(
                "DrawMonochromeNoIcon = 'drawMonochromeNoIcon',", "", 1), config_ts, ext_point_ts), "ليست من قيم"),
            ("نطاقُ APPLICATION", (defaults, constants_ts, with_line("scope: ConfigurationScope.APPLICATION,"),
                                   ext_point_ts), "بنطاق APPLICATION"),
            ("نطاقُ APPLICATION_MACHINE", (defaults, constants_ts, with_line("scope: ConfigurationScope.APPLICATION_MACHINE,"),
                                           ext_point_ts), "بنطاق APPLICATION_MACHINE"),
            ("disallowConfigurationDefault", (defaults, constants_ts, with_line("disallowConfigurationDefault: true,"),
                                              ext_point_ts), "disallowConfigurationDefault"),
            ("المنبعُ غيّر قبولَ الافتراضات", (defaults, constants_ts, config_ts, ext_point_ts.replace(
                "const allowedScopes = [", "const permittedScopes = [", 1)), "allowedScopes")):
        assert args != base, f"مرساةُ الاختبار الذاتيّ «{label}» تغيّرت في اللقطة — حدِّثها"
        e = _chat_progress_errors(*args)
        assert any(frag in x for x in e), f"_chat_progress_errors لا يعضّ على «{label}» ({e[:2]})"
    # ونطاقٌ مسموحٌ لا يُحمِّر (القائمةُ مسموحةٌ لا محظورة).
    assert not _chat_progress_errors(defaults, constants_ts, with_line("scope: ConfigurationScope.WINDOW,"), ext_point_ts), (
        "_chat_progress_errors يرفض نطاقَ WINDOW المسموح")


_MODERN_UI_KEY = "workbench.experimental.modernUI"


def _modern_ui_errors(defaults, layout_service_ts, contrib_ts, ext_point_ts, themes_md):
    """أخطاءُ افتراض المظهر الزجاجيّ في قشرة محراب [GD-01]: ‏`workbench.experimental.modernUI` = true (رقعةُ VSCodium
    تجعل افتراضَ المنبع false)، والمفتاحُ هو ما يسمّيه المنبعُ ‏LayoutSettings.MODERN_UI، وكتلتُه في workbench.contribution.ts
    يقبل المنبعُ افتراضَ امتدادٍ لها (النطاق وdisallowConfigurationDefault)، وصفحةُ السمات على الموقع تقول طريقَ الرجوع إلى
    مظهر VS Code ما دام الزجاجُ افتراضًا. نصٌّ لا ملفّ."""
    import re
    errs = []
    got = defaults.get(_MODERN_UI_KEY)
    if got is not True:
        errs.append(f"`{_MODERN_UI_KEY}` = {got!r} لا true — رقعةُ VSCodium تطفئ الواجهةَ الحديثة، فتعود النافذةُ بلا "
                    "بطاقاتٍ ولا زجاج (extensions/mihrab-shell/package.json)")
    mkey = re.search(r"\bMODERN_UI = '([^']+)'", layout_service_ts)
    if not mkey or mkey.group(1) != _MODERN_UI_KEY:
        errs.append(f"المنبعُ سمّى المفتاحَ {repr(mkey.group(1)) if mkey else 'اسمًا آخر'} لا {_MODERN_UI_KEY!r} — "
                    "افتراضُ القشرة يقع على مفتاحٍ لا يقرؤه أحد؛ حدِّث المفتاحَ في extensions/mihrab-shell/package.json "
                    "و_MODERN_UI_KEY وصفحةَ السمات")
    scopes_ok = re.search(r"const allowedScopes = \[(.*?)\];", ext_point_ts)
    scopes_ok = set(re.findall(r"ConfigurationScope\.(\w+)", scopes_ok.group(1))) if scopes_ok else set()
    if not scopes_ok:
        errs.append("لا ‏allowedScopes في configurationExtensionPoint.ts — تغيّر قبولُ افتراضات الامتدادات في المنبع؟ "
                    "اقرأه وحدِّث هذا الفحصَ وعقدَه")
    setting = re.search(r"\[LayoutSettings\.MODERN_UI\]: \{(.*?)\n\t\t\t\},", contrib_ts, re.S)
    if not setting:
        errs.append("لا كتلةَ [LayoutSettings.MODERN_UI] في workbench.contribution.ts — نُقل الإعداد؟ ابحث عن "
                    "LayoutSettings.MODERN_UI في المنبع وحدِّث مسارَ اللقطة وعقدَها")
    else:
        mscope = re.search(r"['\"]?\bscope['\"]?\s*:\s*ConfigurationScope\.(\w+)", setting.group(1))
        if mscope and scopes_ok and mscope.group(1) not in scopes_ok:
            errs.append(f"الواجهةُ الحديثة صارت بنطاق {mscope.group(1)} وافتراضاتُ الامتدادات لا تُقبل إلّا لـ{sorted(scopes_ok)} — "
                        "يحذف المنبعُ افتراضَنا بتحذيرٍ في السجلّ فيعود مظهرُ VS Code (الافتراضُ يحتاج رقعةً لا configurationDefaults)")
        if re.search(r"\bdisallowConfigurationDefault['\"]?:\s*true", setting.group(1)):
            errs.append("الواجهةُ الحديثة صارت ‏disallowConfigurationDefault — يحذف المنبعُ افتراضَنا بتحذيرٍ في السجلّ "
                        "فيعود مظهرُ VS Code (الافتراضُ يحتاج رقعةً لا configurationDefaults)")
    sec = re.search(r"^## المظهر الزجاجيّ[^\n]*\n(.*?)(?=^## |\Z)", themes_md, re.M | re.S)
    if not sec:
        errs.append("لا قسمَ «## المظهر الزجاجيّ» في site/content/themes.md — الزجاجُ افتراضٌ ولا يجد المستخدمُ طريقَ الرجوع "
                    "إلى مظهر VS Code")
    else:
        # التشكيلُ يُنزع قبل المقارنة: «ألغِ» و«ألغ» تعليمةٌ واحدة.
        bare = re.sub("[\u064B-\u0652]", "", sec.group(1))
        own = re.escape(_MODERN_UI_KEY) + r"(?![\w.])"
        keyed = [p for p in bare.split("\n\n") if re.search(own, p)]
        back = [p for p in keyed if "VS Code" in p and ("ألغ تحديد" in p or "أزل العلامة" in p
                                                    or re.search(own + r"\"?:\s*false", p))]
        if not keyed:
            errs.append(f"قسمُ «المظهر الزجاجيّ» في صفحة السمات لا يذكر `{_MODERN_UI_KEY}` — البحثُ في الإعدادات عن غيره "
                        "لا يجد الإعدادَ الذي يعيد مظهرَ VS Code")
        elif not back:
            errs.append("قسمُ «المظهر الزجاجيّ» لا يقول طريقَ الرجوع إلى مظهر VS Code: لا فقرةَ فيها المفتاحُ و«VS Code» "
                        "و«ألغِ تحديد» (أو «أزل العلامة» أو «: false»)")
        fg = re.search(r"\bMODERN_UI_FROSTED_GLASS = '([^']+)'", layout_service_ts)
        # الاسمُ من داخل العلامتين لا ما بينهما كلُّه: ‏`@id:…` و`"…": false` صيغتان صحيحتان.
        named = {n for span in re.findall(r"`([^`]+)`", sec.group(1))
                 for n in re.findall(r"[\w.]*[Ff]rosted\w*", span)}
        # مفاتيحُ الزجاج كما يسمّيها المنبع (الأساسُ وكثافتُه…): يُقبل أيٌّ منها، ويُشترط الأساسُ.
        known = set(re.findall(r"\bMODERN_UI_FROSTED_GLASS\w* = '([^']+)'", layout_service_ts))
        if fg and (named - known or fg.group(1) not in named):
            errs.append(f"مفتاحُ الزجاج في صفحة السمات {sorted(named - known) or 'غائب'} لا {fg.group(1)!r} كما يسمّيه "
                        "المنبع — من يبحث عنه في الإعدادات لا يجده")
    return errs


@check("المظهرُ الزجاجيّ افتراضُ محراب: القشرةُ تشغّل الواجهةَ الحديثة بمفتاح المنبع، ويقبله المنبعُ من امتداد، والموقعُ يقول طريقَ الرجوع [GD-01]")
def _modern_ui_default():
    """‏`workbench.experimental.modernUI` افتراضُه true في المنبع وfalse بعد رقعة VSCodium، وبه وحدَه تظهر البطاقاتُ العائمة
    وورقةُ الزجاج (صنفُ floating-panels بوّابتُها). وقشرةُ محراب تضبطه true. ولا مرقِّعَ يمسّه، فلو انجرف المنبعُ عادت النافذةُ
    بلا زجاجٍ بصمت: عقودُ L1 (‏patches/manifest.py) تقيس المفتاحَ والكتلةَ والتطبيقَ الحيّ، وهنا يُقاس أنّ القشرةَ تقول المفتاحَ
    الذي يعرفه المنبع، وأنّ المنبعَ يقبله من امتداد، وأنّ الموقعَ يقول طريقَ الرجوع."""
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    vs = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "workbench")
    layout_service_ts = _read(os.path.join(vs, "services", "layout", "browser", "layoutService.ts")).replace("\r\n", "\n")
    contrib_ts = _read(os.path.join(vs, "browser", "workbench.contribution.ts")).replace("\r\n", "\n")
    ext_point_ts = _read(os.path.join(vs, "api", "common", "configurationExtensionPoint.ts")).replace("\r\n", "\n")
    themes_md = _read(os.path.join(ROOT, "site", "content", "themes.md")).replace("\r\n", "\n")
    base = (defaults, layout_service_ts, contrib_ts, ext_point_ts, themes_md)
    errs = _modern_ui_errors(*base)
    assert not errs, " · ".join(errs)
    # اختبارٌ ذاتيّ: كلُّ عطبٍ واقعيٍّ يُحمِّر.
    head = "[LayoutSettings.MODERN_UI]: {\n\t\t\t\t'type': 'boolean',"

    def with_line(line):
        return contrib_ts.replace(head, head + "\n\t\t\t\t" + line, 1)
    sec_start = themes_md.index("## المظهر الزجاجيّ")
    sec_end = themes_md.find("\n## ", sec_start)
    sec_end = len(themes_md) - 1 if sec_end < 0 else sec_end
    for label, args, frag in (
            ("افتراضُ VSCodium false", ({**defaults, _MODERN_UI_KEY: False},) + base[1:], "لا true"),
            ("السلسلةُ \"true\"", ({**defaults, _MODERN_UI_KEY: "true"},) + base[1:], "لا true"),
            ("المفتاحُ محذوف", ({k: v for k, v in defaults.items() if k != _MODERN_UI_KEY},) + base[1:], "لا true"),
            ("المنبعُ أعاد تسمية المفتاح", (defaults, layout_service_ts.replace(
                "'workbench.experimental.modernUI'", "'workbench.modernUI'", 1), contrib_ts, ext_point_ts, themes_md),
             "سمّى المفتاحَ"),
            ("الكتلةُ نُقلت", (defaults, layout_service_ts, contrib_ts.replace(head, "[LayoutSettings.MODERN_UI_V2]: {", 1),
                               ext_point_ts, themes_md), "لا كتلةَ"),
            ("نطاقُ APPLICATION", (defaults, layout_service_ts, with_line("scope: ConfigurationScope.APPLICATION,"),
                                   ext_point_ts, themes_md), "بنطاق APPLICATION"),
            ("disallowConfigurationDefault", (defaults, layout_service_ts, with_line("'disallowConfigurationDefault': true,"),
                                              ext_point_ts, themes_md), "disallowConfigurationDefault"),
            ("المنبعُ غيّر قبولَ الافتراضات", (defaults, layout_service_ts, contrib_ts, ext_point_ts.replace(
                "const allowedScopes = [", "const permittedScopes = [", 1), themes_md), "allowedScopes"),
            ("قسمُ الموقع محذوف", base[:4] + (themes_md[:sec_start] + themes_md[sec_end + 1:],), "لا قسمَ"),
            ("نطاقُ APPLICATION مقتبسًا", (defaults, layout_service_ts, with_line("'scope': ConfigurationScope.APPLICATION,"),
                                         ext_point_ts, themes_md), "بنطاق APPLICATION"),
            ("قسمُ الموقع بلا المفتاح", base[:4] + (themes_md.replace(_MODERN_UI_KEY, "الواجهة الحديثة"),), "لا يذكر"),
            ("قسمُ الموقع بلا VS Code", base[:4] + (themes_md.replace("VS Code", "المنبع"),), "طريقَ الرجوع"),
            ("قسمُ الموقع يقول الاتّجاهَ المعاكس", base[:4] + (themes_md.replace("ألغِ تحديدَ المربّع", "حدِّد المربّع")
                                                     .replace(": false`", ": true`"),), "طريقَ الرجوع"),
            ("قسمُ الموقع بمفتاحٍ أطول", base[:4] + (themes_md.replace(
                _MODERN_UI_KEY + "`", _MODERN_UI_KEY + "EditorTabStyle`").replace(
                _MODERN_UI_KEY + "\": false", _MODERN_UI_KEY + "EditorTabStyle\": false"),), "لا يذكر"),
            ("مفتاحُ الزجاج في الموقع قديم", base[:4] + (themes_md.replace(
                "`workbench.modernUIFrostedGlass`", "`workbench.experimental.modernUIFrostedGlass`"),), "مفتاحُ الزجاج"),
            ("مفتاحُ الزجاج في الموقع مختصر", base[:4] + (themes_md.replace(
                "`workbench.modernUIFrostedGlass`", "`workbench.frostedGlass`"),), "مفتاحُ الزجاج"),
            ("مفتاحُ الزجاج غائبٌ عن الموقع", base[:4] + (themes_md.replace(
                "`workbench.modernUIFrostedGlass`", "إعدادِ الزجاج"),), "مفتاحُ الزجاج")):
        assert args != base, f"مرساةُ الاختبار الذاتيّ «{label}» تغيّرت في اللقطة — حدِّثها"
        e = _modern_ui_errors(*args)
        assert any(frag in x for x in e), f"_modern_ui_errors لا يعضّ على «{label}» ({e[:2]})"
    assert not _modern_ui_errors(*base[:4], themes_md.replace("بالطريقة نفسها،", "بالطريقة نفسها (وكثافتُه `workbench.modernUIFrostedGlassOpacity`)،")), "_modern_ui_errors يرفض مفتاحَ كثافة الزجاج الحقيقيّ في المنبع"
    for form in ("`@id:workbench.modernUIFrostedGlass`", "`\"workbench.modernUIFrostedGlass\":false`"):
        assert not _modern_ui_errors(*base[:4], themes_md.replace("`workbench.modernUIFrostedGlass`", form)), \
            f"_modern_ui_errors يرفض مفتاحَ الزجاج بصيغة {form}"
    assert not _modern_ui_errors(*base[:4], themes_md.replace("ألغِ تحديدَ المربّع", "ألغ تحديد المربع")
                                 .replace(": false`", "`")), "_modern_ui_errors يرفض «ألغ تحديد» بلا تشكيل"
    assert not _modern_ui_errors(defaults, layout_service_ts, with_line("scope: ConfigurationScope.WINDOW,"),
                                 ext_point_ts, themes_md), "_modern_ui_errors يرفض نطاقَ WINDOW المسموح"


def _css_rules(css, nested=False):
    """[(المحدِّد، {خاصّيّة: قيمة})] للقواعد **العليا** في نصّ CSS (القيمُ مطبَّعةُ الفراغ). نصٌّ لا ملفّ.
    قاعدةٌ داخل ‏@media/‏@supports مشروطةٌ فلا تُعَدّ عليا (مراجعةُ الاختبارات)؛ ‏nested=True يُعيدها كلَّها."""
    import re
    out = []
    for sel, decls, ats in _css_rules_in_context(_strip_css_comments(css)):
        if ats and not nested:
            continue
        props = {}
        for decl in re.split(r";(?=(?:[^\"]*\"[^\"]*\")*[^\"]*$)", decls):
            if ":" in decl:
                k, v = decl.split(":", 1)
                props[k.strip()] = " ".join(v.split())
        out.append((" ".join(sel.split()), props))
    return out


_CHAT_ARCH_SLOT = ".chat-working-logo.chat-working-logo-no-icon"


def _arch_mask_errors(props, arch_subpaths, where="قاعدة القوس"):
    """أخطاءُ قناعَي القوس (‏mask و-webkit-mask) في خاصّيّات قاعدةٍ واحدة: رابطُ data: SVG مسارُه = ‏arch_subpaths."""
    import re
    import urllib.parse
    errs = []
    for prop in ("mask", "-webkit-mask"):
        m = re.search(r'url\("data:image/svg\+xml,([^"]+)"\)', props.get(prop, ""))
        d = re.search(r"\bd='([^']+)'", urllib.parse.unquote(m.group(1))) if m else None
        if not d:
            errs.append(f"لا قناعَ ‏{prop} بمسار SVG في {where} — انسخ مسارَ #mihrab-arch من الأصل")
        elif " ".join(d.group(1).split()) != " ".join(arch_subpaths):
            errs.append(f"مسارُ القوس في ‏{prop} ({where}) ≠ القوسِ المملوء في "
                        "assets/branding/sessions/mihrab-sessions-icon.svg كاملًا بعموده — حدِّث القاعدةَ من الأصل")
    return errs


_CODICON_ARCH_CLASSES = ("codicon-vscode", "codicon-vscode-insiders", "codicon-vscode-outline",
                         "codicon-vscode-insiders-outline")


def _codicon_alias_errors(lib_ts, named_ts=""):
    """كلُّ معرّفٍ يُسجَّل في codiconsLibrary.ts على حرفٍ من حروف VS Code (حروفُ أصناف _CODICON_ARCH_CLASSES) صنفُه
    بين أصنافنا: اسمٌ جديدٌ للحرف نفسه يُظهر علامةَ VS Code تحت صنفٍ لا قاعدةَ له."""
    import re
    regs = re.findall(r"register\('([\w-]+)',\s*(0x[0-9a-fA-F]+)\)", lib_ts)
    ours = {cp.lower() for i, cp in regs if f"codicon-{i}" in _CODICON_ARCH_CLASSES}
    errs = []
    if len(ours) != len(_CODICON_ARCH_CLASSES):
        errs.append(f"ليس لكلّ صنفٍ في _CODICON_ARCH_CLASSES سطرُ تسجيلٍ في codiconsLibrary.ts ({len(ours)} حروف) — "
                    "راجِع المعرّفات")
    # والحرفُ الصريحُ في codicons.ts أيضًا (‏register('export', 0xebac)): فيه يضيف المنبعُ الرموزَ المنفردة.
    all_regs = regs + re.findall(r"register\('([\w-]+)',\s*(0x[0-9a-fA-F]+)\)", named_ts)
    drawers = {i: cp for i, cp in all_regs if cp.lower() in ours}
    # والاسمُ المشتقّ بالاسم (‏codicons.ts: ‏register('dialog-error', 'error')) يرسم حرفَ الرمز الذي يسمّيه، ولو عبر
    # سلسلة (‏b ← a ← vscode): يُتتبَّع حتى الثبات.
    named = re.findall(r"register\('([\w-]+)',\s*'([\w-]+)'\)", lib_ts + "\n" + named_ts)
    grew = True
    while grew:
        grew = False
        for i, target in named:
            if target in drawers and i not in drawers:
                drawers[i] = f"اسمٌ لرمز «{target}»"
                grew = True
    for i, how in drawers.items():
        if f"codicon-{i}" not in _CODICON_ARCH_CLASSES:
            errs.append(f"المعرّفُ «{i}» يرسم حرفَ VS Code ({how}) ولا قاعدةَ له في القسم 35 — أضِف codicon-{i} إلى "
                        "_CODICON_ARCH_CLASSES وإلى القاعدتين")
    return errs


def _codicon_arch_errors(css, arch_subpaths):
    """أخطاءُ قوس محراب مكانَ رمز VS Code في خطّ الأيقونات (القسم 35). لكلّ صنفٍ قاعدتان في المستوى الأعلى:
    ‏`.codicon.<الصنف>::before` كتلةٌ بحجم الحرف في وسط صندوقه، و`.predefined-file-icon.<الصنف>::before` (التبويب)
    قناعٌ ‎13px‎ لا يمسّ صندوقَ التسمية. كلتاهما تُفرغ الحرفَ، بلون الموضع، وتصمد في الألوان القسريّة، ولا حركة."""
    errs = []
    rules = _css_rules(css)

    def rule_for(want):
        hits = [p for sel, p in rules if want in [s.strip() for s in _split_selector_list(sel)]]
        return hits[-1] if hits else None
    for cls in _CODICON_ARCH_CLASSES:
        for kind, want, where in (("codicon", f".codicon.{cls}::before", "في الأيقونات"),
                                  ("file", f".predefined-file-icon.{cls}::before", "في تبويب المحرّر ومنتقياته")):
            p = rule_for(want)
            if p is None:
                errs.append(f"لا قاعدةَ في المستوى الأعلى (لا داخل @media) على «{want}» — يبقى رمزُ VS Code {where}")
                continue
            if p.get("content") != '""':
                errs.append(f"المحتوى في «{want}» {p.get('content')!r} لا \"\" — حرفُ VS Code يبقى تحت القناع")
            if kind == "codicon":
                if (p.get("display"), p.get("width"), p.get("height"), p.get("margin")) != ("block", "1em", "1em", "0 auto"):
                    errs.append(f"مقاسُ «{want}» ليس كتلةً بحجم الحرف في وسط صندوقه (‏display: block؛ width/height: 1em؛ "
                                "margin: 0 auto) — القوسُ لا يحلّ محلَّ الرمز")
            else:
                if any(k in p for k in ("display", "width", "height", "padding", "margin")):
                    errs.append(f"«{want}» يمسّ مقاسَ صندوق التسمية — ‎16px‎ وحشوتُه من المنبع، والقناعُ وحده يُحجَّم")
                for prop in ("mask", "-webkit-mask"):
                    if "center / 13px no-repeat" not in p.get(prop, ""):
                        errs.append(f"قناعُ ‏{prop} في «{want}» ليس ‎13px‎ في الوسط — يمتدّ القوسُ على صندوق التسمية كلِّه")
            if p.get("background-color") != "currentColor":
                errs.append(f"لونُ «{want}» {p.get('background-color')!r} لا currentColor — القوسُ لا يتبع لونَ موضعه "
                            "(العنصرُ المحدَّد، والسمة)")
            if p.get("forced-color-adjust") != "preserve-parent-color":
                errs.append(f"‏forced-color-adjust في «{want}» {p.get('forced-color-adjust')!r} لا preserve-parent-color — "
                            "‏none تُعيد لونَ المؤلِّف في ألوان ويندوز القسريّة، وبلا قيمةٍ تصير الخلفيّةُ بلون اللوحة فيختفي القوس")
            errs += _arch_mask_errors(p, arch_subpaths, f"«{want}»")
    for sel, props in _css_rules(css, nested=True):
        if "codicon-vscode" in sel and any(k in props for k in ("animation", "animation-name", "transition")):
            errs.append(f"حركةٌ في «{sel}» — رمزُ القوس ساكنٌ كالحرف الذي يحلّ محلَّه")
    return errs


@check("رمزُ VS Code في خطّ الأيقونات قوسُ محراب: الحرفُ مُفرَغ، والقوسُ بمسار الأصل وحجمِ الحرف ولونِ موضعه [BR-07]")
def _codicon_arch_css():
    css = _read(os.path.join(ROOT, M.IDENTITY_CSS))
    snap = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "base", "common")
    lib = _read(os.path.join(snap, "codiconsLibrary.ts"))
    named = _read(os.path.join(snap, "codicons.ts"))
    arch = _mihrab_arch_subpaths()
    errs = _codicon_arch_errors(css, arch) + _codicon_alias_errors(lib, named)
    assert not errs, " · ".join(errs) + f" ({M.IDENTITY_CSS}، القسم 35)"
    # اختبارٌ ذاتيّ **في نصّ القسم 35 وحده**: تحويرٌ في قسمٍ سابقٍ لا يُحسب.
    i = css.index("/* ── 35.")
    head, sec = css[:i], css[i:]
    wrapped = sec.replace(".codicon.codicon-vscode::before,\n", "@media (max-width: 1px) {\n.codicon.codicon-vscode::before,\n", 1)
    wrapped = wrapped.replace("\n}\n\n.predefined-file-icon.codicon-vscode::before", "\n}\n}\n\n.predefined-file-icon.codicon-vscode::before", 1)
    pulse = "\n@media (min-width: 1px) {\n.codicon.codicon-vscode::before {\n\tanimation: mihrab-pulse 1.6s infinite;\n}\n}\n"
    for label, bad, frag in (
            ("Insiders ساقط", sec.replace(",\n.codicon.codicon-vscode-insiders::before", "", 1), "codicon-vscode-insiders"),
            ("الحرفُ باقٍ", sec.replace(".codicon.codicon-vscode-insiders-outline::before {\n\tcontent: \"\";",
                                       ".codicon.codicon-vscode-insiders-outline::before {", 1), "المحتوى"),
            ("مقاسٌ ثابت", sec.replace("\twidth: 1em;", "\twidth: 16px;", 1), "مقاسُ"),
            ("بلا توسيط", sec.replace("\tmargin: 0 auto;\n", "", 1), "مقاسُ"),
            ("لونٌ ثابت", sec.replace("background-color: currentColor;", "background-color: #1E8A79;", 1), "لونُ"),
            ("ألوانٌ قسريّةٌ بـnone", sec.replace("forced-color-adjust: preserve-parent-color;", "forced-color-adjust: none;", 1),
             "preserve-parent-color"),
            ("مسارٌ آخر", sec.replace("A40 40 0 0 1 48 30", "A40 40 0 0 1 48 31"), "مسارُ القوس"),
            ("تبويبٌ ساقط", sec.replace(",\n.predefined-file-icon.codicon-vscode-insiders::before", "", 1), "تبويب المحرّر"),
            ("تبويبٌ بمقاس", sec.replace(".predefined-file-icon.codicon-vscode-insiders-outline::before {\n\tcontent: \"\";",
                                        ".predefined-file-icon.codicon-vscode-insiders-outline::before {\n\tcontent: \"\";"
                                        "\n\twidth: 1em;", 1), "يمسّ مقاسَ"),
            ("تبويبٌ بقناعٍ ممتدّ", sec.replace("center / 13px no-repeat", "center / contain no-repeat", 1), "يمتدّ القوسُ"),
            ("القاعدةُ مشروطة", wrapped, "لا قاعدةَ في المستوى الأعلى"),
            ("نبضٌ تحت ‏@media", sec + pulse, "حركةٌ")):
        assert bad != sec, f"مرساةُ الاختبار الذاتيّ «{label}» تغيّرت في القسم 35 من {M.IDENTITY_CSS} — حدِّثها"
        e = _codicon_arch_errors(head + bad, arch)
        assert any(frag in x for x in e), f"_codicon_arch_errors لا يعضّ على «{label}» ({e[:2]})"
    alias = lib + "\n\tvscodeStable: register('vscode-stable', 0xec29),\n"
    assert any("vscode-stable" in x for x in _codicon_alias_errors(alias, named)), (
        "_codicon_alias_errors لا يعضّ على «اسمٌ آخر للحرف» (تسجيلٌ ثالثٌ لحرف VS Code)")
    by_name = named + "\n\tchatVscode: register('chat-vscode', 'vscode'),\n"
    assert any("chat-vscode" in x for x in _codicon_alias_errors(lib, by_name)), (
        "_codicon_alias_errors لا يعضّ على «اسمٌ مشتقٌّ بالاسم» (‏register('chat-vscode', 'vscode') في codicons.ts)")
    raw_cp = named + "\n\tvscodeMark: register('vscode-mark', 0xec29),\n"
    assert any("vscode-mark" in x for x in _codicon_alias_errors(lib, raw_cp)), (
        "_codicon_alias_errors لا يعضّ على «حرفٌ صريحٌ في codicons.ts» (‏register('vscode-mark', 0xec29))")
    # الفرعُ قبل أصله في الملفّ: مرورٌ واحدٌ لا يكفي.
    chain = named + "\n\tchatVscodeB: register('chat-vscode-b', 'chat-vscode'),\n\tchatVscode: register('chat-vscode', 'vscode'),\n"
    assert any("chat-vscode-b" in x for x in _codicon_alias_errors(lib, chain)), (
        "_codicon_alias_errors لا يعضّ على «سلسلةُ أسماء» (‏register('chat-vscode-b', 'chat-vscode'))")
    assert not _codicon_alias_errors(lib, named), "_codicon_alias_errors يحمّر على المنبع النظيف"


def _chat_arch_errors(css, arch_subpaths):
    """أخطاءُ قوس محراب في خانة مؤشّر «يعمل…» في ورقة الهويّة: الخانةُ ظاهرةٌ بلا مرشِّح، ووجهُ VS Code داخلها
    مخفيٌّ صراحةً، والقوسُ قناعٌ بلون descriptionForeground مسارُه = ‏arch_subpaths (من الأصل)، ولا حركةَ فيه."""
    rules = dict(_css_rules(css))
    errs = []
    slot = rules.get(_CHAT_ARCH_SLOT, {})
    if slot.get("visibility") != "visible":
        errs.append("الخانةُ لا تُظهَر (visibility: visible) — يبقى المنبعُ يخفيها فلا قوس")
    if slot.get("filter") != "none":
        errs.append("مرشِّحُ المنبع الرماديّ (filter: grayscale) باقٍ على الخانة — اكتب filter: none")
    face = rules.get(_CHAT_ARCH_SLOT + " > .chat-working-logo-face", {})
    if face.get("display") != "none":
        errs.append("وجهُ VS Code داخل الخانة لا يُخفى صراحةً (display: none) — إظهارُ الخانة يُظهر علامةَ VS Code")
    mark = rules.get(_CHAT_ARCH_SLOT + "::before", {})
    if mark.get("background-color") != "var(--vscode-descriptionForeground)":
        errs.append(f"لونُ القوس {mark.get('background-color')!r} لا var(--vscode-descriptionForeground) — لونٌ ثانويٌّ "
                    "يتبع السمة ويصمد في التباين العالي")
    errs += _arch_mask_errors(mark, arch_subpaths)
    forced = [dict(_css_decls(d)) for sel, d, ats in _css_rules_in_context(_strip_css_comments(css))
              if " ".join(sel.split()) == _CHAT_ARCH_SLOT + "::before" and "@media (forced-colors: active)" in ats]
    if not any(f.get("forced-color-adjust") == "none" and f.get("background-color", "").lower() == "canvastext"
               for f in forced):
        errs.append("لا قاعدةَ ‏@media (forced-colors: active) للقوس (‏forced-color-adjust: none؛ background-color: "
                    "CanvasText) — في ألوان ويندوز القسريّة يصير القوسُ بلون الخلفيّة فيختفي")
    # الحركةُ في أيّ عمق (‏@media أيضًا)، على القواعد التي تمسّ الخانةَ وحدها: ‏@keyframes بريئةٌ في قسمٍ آخر لا تُحمِّر.
    for sel, props in _css_rules(css, nested=True):
        if "chat-working-logo" in sel and any(k in props for k in ("animation", "animation-name", "transition")):
            errs.append(f"حركةٌ في «{sel}» — القوسُ ساكنٌ بقرار المالك (لمعانُ النصّ هو إشارةُ «يعمل»)")
    return errs


def _mihrab_arch_subpaths():
    """المساراتُ الفرعيّةُ للقوس المملوء (‏#mihrab-arch) في أصل sessions كلُّها: [خارجٌ، فتحة، عمود]."""
    import re
    svg = _read(os.path.join(ROOT, "assets", "branding", "sessions", "mihrab-sessions-icon.svg"))
    d = re.search(r'id="mihrab-arch"[^>]*\sd="([^"]+)"', svg).group(1)
    subs = ["M" + " ".join(x.split()) for x in d.split("M") if x.strip()]
    assert len(subs) == 3, f"القوسُ المملوء في الأصل ليس خارجًا وفتحةً وعمودًا ({len(subs)} مسارات) — راجِع الحارس"
    return subs


@check("قوسُ محراب في خانة مؤشّر «يعمل…»: ساكنٌ بمسار الأصل ولونِ السمة، ووجهُ VS Code مخفيٌّ صراحةً [BR-07]")
def _chat_arch_css():
    css = _read(os.path.join(ROOT, M.IDENTITY_CSS))
    arch = _mihrab_arch_subpaths()
    errs = _chat_arch_errors(css, arch)
    assert not errs, " · ".join(errs) + f" ({M.IDENTITY_CSS}، القسم 34)"
    # اختبارٌ ذاتيّ: كلُّ عطبٍ واقعيٍّ يُحمِّر.
    slot = _CHAT_ARCH_SLOT + " {\n\tvisibility: visible;\n\tfilter: none;\n}"
    for label, bad, frag in (
            ("الوجهُ غيرُ مخفيّ", css.replace(_CHAT_ARCH_SLOT + " > .chat-working-logo-face {", ".x-unused {", 1),
             "وجهُ VS Code"),
            ("الخانةُ مخفيّة", css.replace(slot, slot.replace("visibility: visible;", "visibility: hidden;"), 1),
             "لا تُظهَر"),
            ("المرشِّحُ الرماديّ", css.replace(slot, slot.replace("filter: none;", "filter: grayscale(1);"), 1), "مرشِّحُ"),
            ("لونٌ ثابت", css.replace("background-color: var(--vscode-descriptionForeground);\n\t-webkit-mask",
                                      "background-color: #1E8A79;\n\t-webkit-mask", 1), "لونُ القوس"),
            ("مسارٌ آخر", css.replace("A40 40 0 0 1 48 30", "A40 40 0 0 1 48 31"), "مسارُ القوس"),
            ("نبض", css.replace("\tbackground-color: var(--vscode-descriptionForeground);\n\t-webkit-mask",
                                "\tanimation: mihrab-pulse 1.6s infinite;\n\tbackground-color: var(--vscode-descriptionForeground);"
                                "\n\t-webkit-mask", 1), "حركةٌ"),
            ("الوجهُ مشروطٌ بـ‏@media", css.replace(_CHAT_ARCH_SLOT + " > .chat-working-logo-face {\n\tdisplay: none;\n}",
                                                  "@media (max-width: 1px) {\n" + _CHAT_ARCH_SLOT
                                                  + " > .chat-working-logo-face {\n\tdisplay: none;\n}\n}", 1),
             "وجهُ VS Code"),
            ("بلا ألوانٍ قسريّة", css.replace("forced-color-adjust: none;", "forced-color-adjust: auto;", 1),
             "forced-colors"),
            ("ألوانٌ قسريّةٌ معكوسة", css.replace("@media (forced-colors: active)",
                                                   "@media not (forced-colors: active)", 1), "forced-colors"),
            ("ألوانٌ قسريّةٌ مطفأة", css.replace("@media (forced-colors: active)", "@media (forced-colors: none)", 1),
             "forced-colors"),
            ("نبضٌ تحت ‏@media", css + "\n@media (min-width: 1px) {\n" + _CHAT_ARCH_SLOT
             + "::before {\n\tanimation: mihrab-pulse 1.6s infinite;\n}\n}\n", "حركةٌ")):
        assert bad != css, f"مرساةُ الاختبار الذاتيّ «{label}» تغيّرت في {M.IDENTITY_CSS} — حدِّثها"
        e = _chat_arch_errors(bad, arch)
        assert any(frag in x for x in e), f"_chat_arch_errors لا يعضّ على «{label}» ({e[:2]})"
    calm = "@keyframes mihrab-unrelated {\n\tfrom { opacity: 0; }\n\tto { opacity: 1; }\n}\n" + css
    assert not _chat_arch_errors(calm, arch), "_chat_arch_errors يُحمِّر على ‏@keyframes بريئةٍ في قسمٍ آخر"


@check("خلطُ الكتابتَين [AR-05]: الرقعةُ تُحاكى فتُقاس — لا يكفي وجودُها")
def _unicode_script_mixing_patch_behaves():
    """يشتقّ مُسنَدَ «هذا خلطُ كتابتَين» **من نصّ الرقعة** ثمّ يشغّله على عيّناتٍ مسمّاة.

    **لماذا محاكاةٌ لا تفتيشُ نصّ.** رقعةٌ تُطبَّق بنجاحٍ وشكلُها سليمٌ قد تكون قد قلبت
    المعنى: توسيعُ المُسنَد يُعفي الكلمةَ المختلطةَ حقًّا فيسقط كشفُ الانتحال — وهو **أخضرُ
    كاذبٌ** لا يمسكه إلّا عدُّ الاتّجاهين معًا. ولذلك التوكيداتُ هنا **من الطرفين**:
    ‏`حقل_اسم` يجب أن يصير صفرًا، و`exampاe` يجب أن **يبقى** واحدًا.

    والمُسنَدُ لا يُكتَب هنا بل يُنتزَع من الأسطر المضافة في الرقعة، فمُصابٌ يبدّل
    `isLowerAsciiLetter` بـ`isBasicASCII` يغيّر خرجَ المحاكاة لا شكلَها.

    وجدولُ الالتباس يُشتقّ من `strings.ts` في المنبع المثبَّت لا يُكتَب بالحدس: لو أضاف
    المنبعُ نقطةً عربيّةً جديدةً إلى `_common` تغيّرت الأرقامُ هنا صوتًا لا صمتًا.
    """
    patch = os.path.join(ROOT, "patches", "core",
                         "033-unicode-word-script-mixing.patch")
    if not os.path.isfile(patch):
        raise AssertionError(
            "لا رقعةَ `033-unicode-word-script-mixing.patch` — يعود المستطيلُ الأصفرُ حول "
            "كلّ ألفٍ وهاءٍ في المعرّفات العربيّة [AR-05]")
    body = _read(patch)

    # (أ) المِرساةُ المنبعيّة **وشرطُ عدم الإضعاف معًا**. كانت الرقعةُ تحذف عدّادَ المنبع
    #     `hasBasicASCIICharacters` حذفًا، وكان هذا التوكيدُ يشترط الحذف — أي أنّه كان
    #     يحرس تصميمًا **أضعف**: العدّادُ نفسُه يبوّب فحصَ المحارف الخفيّة (دفاعُ
    #     Trojan Source)، فحذفُه يُرخي البوّابتَين معًا وإحداهما ليست من شأن الشكوى.
    #
    #     وصُحّح في جولة microsoft/vscode: العدّادُ **يبقى** للمحارف الخفيّة، ويُضاف
    #     `hasBasicASCIILetters` وحدَه لفحص الالتباس. فالتوكيدُ اليومَ من طرفَين: السطرُ
    #     المنبعيُّ حاضرٌ **سياقًا** (فالرقعةُ ترسو على الموضع المقصود)، و**غيرُ محذوف**
    #     (فالدفاعُ الآخرُ لم يُمَسّ). ومُصابٌ يحذفه يسقط هنا صوتًا لا صمتًا.
    _UPSTREAM_COUNTER = ("				hasBasicASCIICharacters = "
                         "hasBasicASCIICharacters || isBasicASCII;")
    assert (" " + _UPSTREAM_COUNTER) in body, (
        "سطرُ `hasBasicASCIICharacters || isBasicASCII` ليس سياقًا في الرقعة — انجرف "
        "المنبعُ أو رُقِّع موضعٌ آخر، فما يلي من محاكاةٍ يقيس شيئًا لا يقع [AR-05]")
    assert ("-" + _UPSTREAM_COUNTER) not in body, (
        "الرقعةُ تحذف عدّادَ `hasBasicASCIICharacters` — وهو يبوّب فحصَ المحارف الخفيّة "
        "لا فحصَ الالتباس. حذفُه يُرخي دفاعَ Trojan Source بلا داعٍ: الشكوى في الالتباس "
        "وحدَه، وله عدّادُه `hasBasicASCIILetters` [AR-05]")

    # (ب) انتزاعُ المُسنَد من الأسطر المضافة — لا يُكتَب هنا فيُقاس نفسَه.
    m = re.search(r"\+\s*hasBasicASCIILetters = hasBasicASCIILetters(.*?);",
                  body, re.S)
    assert m, ("لا إسنادَ لـ`hasBasicASCIILetters` في الأسطر المضافة — تغيّر شكلُ الرقعة "
               "فعمِيَ الانتزاع، والمحاكاةُ بلا مُسنَدٍ منتزَعٍ حارسٌ يقيس نفسَه [AR-05]")
    expr = re.sub(r"[\r\n+\t ]", "", m.group(1))
    TOKENS = {
        "||strings.isLowerAsciiLetter(codePoint)": lambda c: "a" <= c <= "z",
        "||strings.isUpperAsciiLetter(codePoint)": lambda c: "A" <= c <= "Z",
        "||strings.isAsciiDigit(codePoint)": lambda c: "0" <= c <= "9",
        "||isBasicASCII": lambda c: ord(c) < 128,
        "||false": lambda c: False,
        "||true": lambda c: True,
    }
    preds, rest = [], expr
    while rest:
        for tok, fn in TOKENS.items():
            if rest.startswith(tok):
                preds.append(fn)
                rest = rest[len(tok):]
                break
        else:
            raise AssertionError(
                f"جزءٌ من مُسنَد خلط الكتابتَين لم يُقرأ: «{rest}» — لا يُحاكى ما لا يُفهَم، "
                "والفشلُ هنا أسلمُ من نجاحٍ يقيس غيرَ المشحون [AR-05]")
    assert preds, "مُسنَدٌ فارغ [AR-05]"

    def mixes(word):
        return any(p(c) for c in word for p in preds)

    # (ج) جدولُ الالتباس من مصدره — وشاهدُ تفعيلٍ موجَبٌ قبل أيّ توكيدٍ سالب.
    #     من لقطة المنبع المودَعة (‏tests/apply/snapshot، يقرؤها L1 أيضًا، ووسمُها محروسٌ بالمثبَّت)،
    #     وإلّا من شجرة المنبع. اللقطةُ أوّلًا: نتيجةٌ واحدةٌ محلّيًّا وفي CI ولو كانت `.upstream` على
    #     إصدارٍ آخر. وكان غيابُ `.upstream` يُنهي الفحصَ هنا أخضرَ — وCI بلا `.upstream`، فما قاس
    #     المحاكاةَ قطّ، ومُصابا `unicode-script-mixing-*` يمرّان فيه وفي كلّ نسخة عمل.
    _rel = ("src", "vs", "base", "common", "strings.ts")
    st = next((p for p in (os.path.join(ROOT, "tests", "apply", "snapshot", *_rel),
                           os.path.join(ROOT, ".upstream", "vscode", *_rel)) if os.path.isfile(p)), None)
    assert st, ("لا strings.ts في `.upstream/vscode` ولا في لقطة المنبع tests/apply/snapshot — "
                "جدولُ الالتباس غائب، فلا تُقاس المحاكاة [AR-05]")
    src = _read(st)
    i = src.find('\'{\\"_common\\"')
    j = src.find("]}'", i)
    assert i > 0 and j > i, "تعذّر انتزاعُ جدول الالتباس من strings.ts [AR-05]"
    data = json.loads(src[i + 1:j + 2].replace('\\"', '"'))
    amb = set()
    for key in ("_common", "_default"):
        arr = data[key]
        amb.update(chr(arr[k]) for k in range(0, len(arr), 2))
    assert "ا" in amb and "ه" in amb, (
        "الألفُ والهاءُ ليستا في جدول الالتباس المنبعيّ — إمّا أُصلح المنبعُ (فتسقط الرقعةُ "
        "كلُّها) أو عمِيَ الانتزاع. كلُّ توكيدٍ بعد هذا يمرّ على العمى [AR-05]")

    SEP = set("`~!@#$%^&*()-=+[{]}" + chr(92) + "|;:'\",.<>/?،؛؟٪۔؞؍٭«»﴿﴾") | set(" \t\r\n")

    def sim(text):
        """قاعدةُ المنبع كما هي، بمُسنَدِ الخلط المنتزَع من الرقعة."""
        n, w = 0, []
        for ch in list(text) + [" "]:
            if ch in SEP:
                if w:
                    word = "".join(w)
                    weird = any(ord(c) > 127 and c not in amb for c in word)
                    if not (not mixes(word) and weird):
                        n += sum(1 for c in word if ord(c) > 127 and c in amb)
                w = []
            else:
                w.append(ch)
        return n

    # (د) الطرفُ الأوّل: المعرّفاتُ العربيّةُ تُعفى. (العَرَضُ الذي بلّغ عنه مستخدم.)
    for word in ("حقل_اسم", "خط_مائل", "نصاب_الفضة", "40_تعابير", "اكتب_ذاكرة"):
        assert sim(word) == 0, (
            f"«{word}» ما زال يُبرَز — الشَرطةُ السفليّةُ والأرقامُ غِراءُ معرّفاتٍ لا خلطَ "
            "كتابتَين، والرقعةُ لم تُسقِط المستطيلَ الأصفر [AR-05]")

    # (هـ) الطرفُ الثاني — **وهو ما يمنع الأخضرَ الكاذب**: الخلطُ الحقيقيُّ يبقى مكشوفًا.
    for word, why in (("exampاe", "ألفٌ عربيّةٌ في معرّفٍ لاتينيّ"),
                      ("faiا", "الحيلةُ نفسُها أقصر"),
                      ("contro١", "رقمٌ عربيٌّ يشبه l"),
                      ("pаssword", "«а» سيريليّة"),
                      ("pcb_ديناميّ", "لاتينيٌّ وعربيٌّ في معرّفٍ واحد"),
                      ("صادx", "عربيٌّ ولاتينيٌّ ملتصقان")):
        assert sim(word) >= 1, (
            f"«{word}» لم يعد يُشخَّص ({why}) — وُسِّع المُسنَدُ فأُعفيت الكلمةُ المختلطةُ "
            "حقًّا. هذا **إسقاطُ حمايةٍ** لا إسكاتَ ضجيج [AR-05]")

    # (و) حدُّ الرقعة مكتوبٌ توكيدًا لا نثرًا: كلمةٌ كلُّها ملتبسٌ لا يطالها بندُ الهروب
    # بأيّ صياغة، فتبقى مُشخَّصةً. تثبيتُه هنا يمنع ادّعاءً أوسعَ من المُنجَز.
    assert sim("٥٥") == 2, (
        "تغيّر سلوكُ «٥٥» — حدُّ الرقعة المُعلَن أنّها لا تطال الأرقامَ العربيّةَ المفردة "
        "في النثر. تغيُّرُه يعني أنّ الوثيقةَ صارت تكذب [AR-05]")


@check("اتّجاهُ الطرفيّة [DR-08]: الورقةُ ورقعةُ xterm **معًا** — لا واحدةَ بلا أختها")
def _terminal_direction_sheet_and_patch_are_paired():
    """أخطرُ حالةٍ هنا ليست غيابَهما بل **وجودُ إحداهما وحدَها**.

    الورقةُ تقلب التخطيطَ، ورقعةُ `patch_xterm_bidi.py` تقلب حسابَ الأعمدة. فإن
    شُحنت الورقةُ بلا الرقعة رأى المستخدمُ نصًّا عربيًّا صحيحًا **وحدَّد غيرَه** عند
    النقر (قِيس قبل الرقعة: نقرةٌ عند x=975 ⇒ تحديدٌ عند x=166). وإن شُحنت الرقعةُ
    بلا الورقة فلا صفَّ يمينيًّا أصلًا، فتقيس شيئًا لا يقع.

    ولذلك الاقترانُ نفسُه هو المفحوص، لا كلٌّ على حدة.
    """
    sheet = _read(os.path.join(ROOT, M.CSS_PATCH))
    # شاهدُ تفعيلٍ موجَب: المِسطرةُ ترى الورقةَ أصلًا قبل أيّ تأكيدٍ عليها.
    assert sheet.count("monaco-workbench[dir=") >= 10, (
        "ورقةُ الاتّجاه لا تُقرأ كما يُتوقَّع — كلُّ توكيدٍ بعدها يمرّ على العمى.")

    parts = {
        "direction: rtl على الشاشة": ".monaco-workbench[dir=\"rtl\"] .xterm-screen,",
        "unicode-bidi: plaintext للصفّ": "unicode-bidi: plaintext;",
        "display: inline للعناصر": ".monaco-workbench[dir=\"rtl\"] .xterm-rows span {",
    }
    have_sheet = [k for k, v in parts.items() if v in sheet]
    assert "direction: ltr;" not in sheet.split(".xterm-screen,")[1][:200], (
        "ورقةُ الاتّجاه عادت تفرض `direction: ltr` على الطرفيّة — وهي الحجّةُ التي "
        "سقطت بعد ترقيع حساب الأعمدة [DR-08].")

    patcher = os.path.join(BUILD, "patch_xterm_bidi.py")
    have_patch = os.path.isfile(patcher)
    # موصولٌ لكلِّ شجرةِ خرجٍ تُشحَن — المكتبيُّ **والويب** — لا مرّةً واحدةً في أيِّهما.
    # ووجودُ الاسم في build.sh لم يعد يكفي: بعد أن صار النداءُ مرّتين، صار مُصابُ PF-03
    # (‏terminal-bidi-patch-unwired) يفصل نداءَ المكتبيّ والحارسُ يبقى أخضرَ على نداء
    # الويب — أي حارسٌ يقيس وجودَ اسمٍ لا وصلَ رقعة. فيُطلَب الوجهان بالاسم.
    _bsh = _read(os.path.join(BUILD, "build.sh"))
    _targets = ("$APP_DIR", "$WEB_DIR")
    _unwired = [t for t in _targets
                if 'patch_xterm_bidi.py" "' + t + '"' not in _bsh]
    wired = not _unwired

    if len(have_sheet) == 3 and have_patch and wired:
        # والرقعةُ مقيّدةٌ بإصدارٍ مثبَّت: المُصغِّرُ يبدّل الأسماءَ بين النسخ.
        body = _read(patcher)
        assert 'SUPPORTED_VERSION = "' in body, (
            "رقعةُ xterm بلا حارسِ إصدار — ترقيعُ نصٍّ مصغَّرٍ بلا تثبيتِ نسخةٍ مقامرة.")
        assert "لا مرّةً واحدة" in body, (
            "رقعةُ xterm لا تشترط وقوعَ كلّ مِرساةٍ مرّةً واحدة — قد تُرقّع موضعًا لم يُقرأ.")
        # ‏**ومنذ 1.143 يُحزَم xterm المكتبيُّ في node_modules.asar**، فلا يبلغه نداءُ
        # ‏"$APP_DIR" أعلاه (يبقى لشجرةٍ تشحنه مجلّدًا مفتوحًا). الطريقُ الحقيقيُّ قبل
        # التحزيم، وحلقتاه: خطوتُه في APPLY_STEPS (يطبّقها المنفِّذ من كتلة الحقن بعد npm ci، فينجو من reset)،
        # والشاهدُ داخل الأرشيف بعد البناء. سقوطُ الأولى يمرّ هنا أخضرَ ولا يحمرّ إلّا في (ط-0أ2) بعد بناءٍ
        # كامل — والحارسُ الرخيصُ يُمسكه قبل ذلك.
        def _code(txt):
            return "\n".join(ln for ln in txt.splitlines() if not ln.lstrip().startswith("#"))
        _bsh_code = _code(_bsh)
        _asar_missing = [what for what, ok in (
            ("خطوتُه («patcher»، «build/patch_xterm_bidi.py»، «.») في APPLY_STEPS قبل التحزيم",
             ("patcher", "build/patch_xterm_bidi.py", ".") in [tuple(x) for x in M.APPLY_STEPS]),
            ("الشاهدُ داخل الأرشيف (--verify-asar) في build.sh",
             'patch_xterm_bidi.py" --verify-asar "$APP_DIR"' in _bsh_code),
        ) if not ok]
        assert not _asar_missing, (
            "اقترانُ [DR-08] قبل التحزيم مكسور — xterm المكتبيُّ يُشحَن داخل node_modules.asar "
            "منذ 1.143، والناقص: " + " · ".join(_asar_missing))
        return

    missing = [k for k in parts if k not in have_sheet]
    raise AssertionError(
        "اقترانُ [DR-08] مكسور — والنصفُ أسوأُ من العدم: "
        + ("ناقصٌ من الورقة: " + " · ".join(missing) + ". " if missing else "")
        + ("والمُرقِّع `build/patch_xterm_bidi.py` مفقود. " if not have_patch else "")
        + ("وغيرُ موصولٍ بـbuild.sh لـ: " + " · ".join(_unwired) + ". " if _unwired else ""))


@check("رقعةُ الاتّجاه: جذرُ المحرّر مثبَّتٌ على ltr **بلا شرط** [DR-07]")
def _editor_root_direction_is_unconditional():
    """يمنع عودةَ عطبٍ شُوهد في المشحون: نصٌّ مُصيَّرٌ خارجَ الشاشة.

    النظامُ الإحداثيُّ الداخليُّ للمحرّر يساريٌّ ماديًّا — الأبناءُ المطلقون يوضَعون
    بإزاحات `left` داخل حاويةٍ عرضُها ‎16777216‎ بكسل. فجذرٌ يُحسَب `direction: rtl`
    يرسو بهم في أقصى يمين تلك الحاوية: قِيس `‎.view-lines` عند `x = 16776322`،
    فاختفى كلُّ محرفٍ وبقيت أرقامُ الأسطر وحدَها ظاهرة.

    وكانت القاعدةُ مقصورةً على `.text-direction-rtl`، فبقي المحرّرُ **اليساريّ** داخل
    مستندٍ يمينيّ (‏`<html dir="rtl">` — وهو حالُ محرابٍ دائمًا) يرث `rtl` ويقع في
    العطب نفسِه. ويصيب ذلك كلَّ لغةٍ يفرض عليها `mihrab-shell` اتّجاهًا يساريًّا
    [DR-02] — ‏`html` و`javascript` و`python` و`json`… أي أكثرَ ما يُفتَح.
    """
    p = os.path.join(ROOT, "patches", "core", "010-editor-text-direction.patch")
    assert os.path.isfile(p), "رقعةُ اتّجاه المحرّر مفقودة: " + p
    body = _read(p)
    # شاهدُ تفعيلٍ موجَب: المِسطرةُ ترى ورقةَ أنماط المحرّر داخل الرقعة أصلًا.
    assert "b/src/vs/editor/browser/widget/codeEditor/editor.css" in body, (
        "لا جزءَ لـeditor.css في رقعة الاتّجاه — التوكيدان بعده يمرّان على العمى.")
    # ‏**الأخصُّ أوّلًا**: عودةُ الصيغة المشروطة هي الانحدارُ المقصود، ولو سبقها توكيدٌ
    # عامٌّ لسقط هو أوّلًا برسالةٍ لا تسمّي السبب — ولَما قاس المُصابُ ما زُرع لأجله.
    assert "+.monaco-editor.text-direction-rtl {" not in body, (
        "التثبيتُ عاد مقصورًا على `.text-direction-rtl` — وهذا هو العطبُ بعينه: "
        "المحرّرُ **اليساريّ** داخل مستندٍ يمينيٍّ يبقى بلا تثبيت [DR-07].")
    assert "+.monaco-editor {" in body and "+	direction: ltr;" in body, (
        "جذرُ المحرّر غيرُ مثبَّتٍ على ltr في `editor.css` — النصُّ يُدفَع ‎16.7‎ مليون "
        "بكسل خارجَ الشاشة في كلّ محرّرٍ يساريٍّ داخل واجهةٍ عربيّة [DR-07].")


@check("سماتُ محراب مولَّدةٌ لا مكتوبةٌ بيد · وكلُّ لغةٍ تُلوَّن [TH-01]")
def _themes_are_generated_and_color_every_language():
    """كانت السماتُ الأربعُ تحمل سبعَ قواعد، ستٌّ منها للغةٍ واحدة.

    فكلُّ ملفٍّ غيرِها يُفتَح بلونٍ واحد — وقِيس على المشحون: ملفُّ HTML من ‎13‎ شظيّةً
    كلُّها اللونُ الافتراضيّ. والسمةُ **مفروضةٌ افتراضًا**، فلا يختارها المستخدم ليكتشف
    نقصَها. والفحصُ يرسو على **نطاقاتٍ بالاسم** لا على عددٍ وحدَه: عدٌّ يمرّ على سبعين
    قاعدةً كلُّها للغةٍ واحدة.
    """
    gen_dir = os.path.join(ROOT, "extensions", "mihrab-themes")
    sys.path.insert(0, gen_dir)
    import gen_themes as G  # noqa: E402  (لا أثرَ جانبيًّا: التنفيذُ تحت __main__)

    try:
        G.main(check=True)
    except SystemExit as e:
        raise AssertionError(str(e))

    # نطاقاتٌ عامّة: وجودُها هو الفرقُ بين سمةٍ للغةٍ واحدةٍ وسمةٍ لمحرِّر.
    NEEDED = ("markup.heading", "entity.name.tag", "keyword.control",
              "variable", "entity.name.function")
    seen = 0
    for fn, _name, _tt, pal, _wb, _variant in G.THEME_SET:
        rules = json.load(open(os.path.join(gen_dir, "themes", fn),
                               encoding="utf-8"))["tokenColors"]
        seen += 1
        blob = json.dumps([r.get("scope") for r in rules], ensure_ascii=False)
        missing = [n for n in NEEDED if n not in blob]
        assert not missing, (
            "‏" + fn + ": نطاقاتٌ غيرُ ملوَّنةٍ ⇒ لغاتٌ كاملةٌ بلا لون: "
            + " · ".join(missing) + " [TH-01]")
        # وقواعدُ محرابٍ **آخرًا** وإلّا غلبها الأساس، والغلبةُ صامتة. تُقارَن بما يُخرجه
        # المولِّدُ نفسُه لا بقائمةٍ مكتوبةٍ هنا تنجرف.
        ours = G.mihrab_token_colors(pal)
        assert ours and rules[-len(ours):] == ours, (
            "‏" + fn + ": آخرُ القواعد ليست قواعدَ محراب — الأساسُ يغلب قواعدَنا [TH-01].")
    assert seen == 4, "‏" + str(seen) + " سمةً فُحصت لا أربعًا — الجردُ ناقص."


# `assert`. صفرٌ ⇒ الفحصُ لم يُصدِر حكمًا واحدًا على هذه الشجرة.
#
# ‏**ولا يُحتسَب `raise AssertionError` شاهدًا** عمدًا: الفحصُ السالب («لا قاعدةَ تفعل
# كذا») يمرّ بصفر رفعاتٍ سواءٌ أكانت الشجرةُ نظيفةً أم كانت العيّنةُ فارغةً — وهما حالان
# لا يفرّق بينهما إلّا **شاهدُ تفعيلٍ موجَب**: توكيدٌ أنّ ما يُفحَص وُجِد أصلًا. وهي
# القاعدةُ نفسُها المكتوبةُ في `word_boundaries.live.mjs`.
#
# والإعفاءُ ممكنٌ **بسببٍ مكتوب** — بعقد `uncovered` و`known_absent` نفسِه: قائمةٌ تُقصَر
# ولا تطول إلّا بالتزامٍ مرئيّ. وإعفاءٌ عن فحصٍ زائلٍ يُفشِل كذلك.
# ‏وإعفاءُ فحصٍ يُنفّذ توكيدًا ❌ أيضًا (‏«إعفاءٌ عن فحصٍ مشهود»): فلا يُعفى فحصٌ لا يتوكّد إلّا بوجود
# ‏`.upstream`، وإلّا اخضرّ L0 السريعُ واحمرّ L0 في وظيفة البناء — أضِف له توكيدًا يعمل في الحالين.
ASSERT_FREE_WAIVERS = {
    # "اسمُ الفحص": "لماذا يصحّ أن يقيس صفرًا على شجرةٍ سليمة",
}


@check("لا نداءَ `python` مجرَّدًا في أيّ سكربت [PY-01]")
def _no_bare_python_invocation():
    """الصنفُ الذي كسر بناءَ لينكس **مرّتين في ساعة**، وبقي بعدهما في خمسة ملفّات.

    ‏`python` المجرَّد غائبٌ عن أوبونتو 24.04، وعلى توزيعاتٍ أقدمَ هو بايثون 2 —
    والثانيةُ أخبثُ لأنّ الأمرَ يوجد فيفشل المُرقِّعُ بخطأِ صياغةٍ في ملفٍّ سليم.
    وأُصلِح موضعان بالاسم، ثمّ كُتب في رسالة الإيداع «فلا يتكرّران» — وذلك صحيحٌ
    للموضعَين وخاطئٌ للصنف: بقي `python` في جالب الأدوات وجالبٍ آخرَ ونشرِ الموقع
    ونشرِ الإصدار، وكلُّها تعمل على لينكس في CI.

    والقاعدة: يُحلّ المفسّرُ بـ`resolve_py_bin` من `build/lib/pybin.sh` ثمّ يُنادى
    `$PY_BIN`. ويُستثنى شكلان: التعريفُ داخل `pybin.sh` نفسِه، ومسارُ ارتدادٍ محروسٌ
    بـ`command -v python` قبله مباشرةً.
    """
    import glob as _g
    roots = [os.path.join(ROOT, "build"), os.path.join(ROOT, "tests")]
    scripts = []
    for r in roots:
        for base, dirs, names in os.walk(r):
            # ‏`.toolchain` سلسلةُ أدواتٍ مُنزَّلة لا سكربتاتُنا (كما يستثنيها [PIPE-01]): سطرُ
            # ‏`python` مجرَّدٌ فيها كان سيُحمِّر وظيفةَ البناء وحدها، حيث تُنزَّل.
            dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "node_modules", ".toolchain")]
            scripts += [os.path.join(base, n) for n in sorted(names) if n.endswith(".sh")]
    assert scripts, "لا سكربتاتٍ تُقاس — الحارسُ يقيس الهواء"

    # الأمرُ `python` في موضع الفعل: بداية سطر، أو بعد `|` أو `&&` أو `$(` أو `;`.
    CALL = re.compile(r"(?:^|[|;&(]|&&|\|\|)\s*python(?![0-9A-Za-z_.-])")
    GUARD = re.compile(r"command -v python\b")
    offenders = []
    for f in scripts:
        rel = os.path.relpath(f, ROOT).replace(os.sep, "/")
        if rel.endswith("build/lib/pybin.sh"):
            continue  # هنا يُعرَّف الحلُّ نفسُه
        lines = _read(f).splitlines()
        for i, line in enumerate(lines):
            code = line.split("#", 1)[0]
            if not CALL.search(code):
                continue
            # ارتدادٌ محروس: `command -v python` في السطر نفسِه أو الذي قبله.
            window = "\n".join(lines[max(0, i - 1):i + 1])
            if GUARD.search(window):
                continue
            offenders.append(f"{rel}:{i + 1}: {line.strip()[:70]}")

    assert not offenders, (
        "نداءُ `python` مجرَّدًا في:\n       " + "\n       ".join(offenders)
        + "\n       استعمل: . \"$ROOT/build/lib/pybin.sh\" ثمّ resolve_py_bin ثمّ \"$PY_BIN\"")

    # مرسًى موجب: الحلُّ المشترك موجودٌ وموصولٌ ببناءٍ فعليّ. لو حُذف، صار الحارسُ
    # يمنع شيئًا بلا بديل — وذلك أسوأُ من غيابه.
    lib = os.path.join(BUILD, "lib", "pybin.sh")
    assert os.path.isfile(lib), "‏build/lib/pybin.sh مفقود — الحارسُ يمنع بلا بديل"
    assert "resolve_py_bin" in _read(os.path.join(BUILD, "build.sh")), \
        "‏build.sh لا يستدعي resolve_py_bin — الحلُّ موجودٌ وغيرُ موصول"


@check("المنبعُ مطلوبٌ في وظيفة البناء: ما يقرأ `.upstream` من L0 يُقاس في CI [UP-01]")
def _upstream_required_in_build():
    """الأجزاءُ التي تمرّ من `_upstream()` تُطبَع «لم يُقَس» حيث يغيب المنبع، ولا تحمرّ إلّا
    تحت `MIHRAB_REQUIRE_UPSTREAM=1`. فإن سقطت الرايةُ من وظيفة البناء — وهي الموضعُ الوحيدُ
    في CI الذي فيه المنبع — عادت هذه الأجزاءُ لا تُقاس أبدًا، والسيرُ أخضر. رايةٌ تُصنَع ولا
    تُرفَع هي العلّةُ نفسُها التي صُنعت لأجلها."""
    wf = _read(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml"))
    m = re.search(r"(?m)^  build:\n", wf)
    assert m, "لا وظيفةَ `build` في build-matrix.yml [UP-01]"
    body = wf[m.end():]
    nxt = re.search(r"(?m)^  [\w-]+:\n", body)
    body = body[:nxt.start()] if nxt else body
    # تُقطَّع الوظيفةُ خطواتٍ بعد حذف التعليقات: المطابقةُ النصّيّة كانت تقبل `build.sh` في
    # تعليقٍ شاهدًا على الترتيب، وتقبل خطوةً عُطِّلت بـ`if:` أو `continue-on-error`.
    steps = []
    for ln in body.split("\n"):
        if ln.lstrip().startswith("#"):
            continue
        if re.match(r"^      - ", ln):
            steps.append([ln])
        elif steps:
            steps[-1].append(ln)
    steps = ["\n".join(s) for s in steps]
    flag = re.compile(r"(?m)MIHRAB_REQUIRE_UPSTREAM:\s*['\"]?1['\"]?\s*(#.*)?$|--require-upstream")
    mine = [i for i, s in enumerate(steps) if "tests/static/lint_patchers.py" in s and flag.search(s)]
    assert mine, ("وظيفةُ البناء لا تشغّل lint_patchers.py بـMIHRAB_REQUIRE_UPSTREAM='1' — "
                  "ما يقرأ `.upstream` من L0 لا يُقاس في CI أبدًا [UP-01]")
    i = mine[0]
    assert not re.search(r"(?m)^\s+(continue-on-error|if):", steps[i]), (
        "خطوةُ المنبع المطلوب مشروطةٌ أو لا تُفشِل السيرَ (`if:` أو `continue-on-error`) — "
        "فاحمرارُها لا يُحمِّر شيئًا [UP-01]")
    built = [j for j, s in enumerate(steps) if re.search(r"(?m)^\s+run:\s*bash build/build\.sh\s*$", s)]
    assert built and built[0] < i, (
        "لا خطوةَ `bash build/build.sh` قبل خطوة المنبع المطلوب — المنبعُ لم يُحضَّر بعد، "
        "فتحمرّ بلا عطب [UP-01]")


@check("مُرقِّعاتُ التعريب موصولةٌ بالأشجار الثلاث [WEB-02]")
def _web_patchers_wired_for_both_trees():
    """حذفُ سطرٍ واحدٍ يعيد العطبَ الأصليّ: 1 سلسلة عربيّة من 21922.

    كان الدرسُ مُعمَّمًا على رقعة xterm وحدَها لأنّ مُصابَ PF-03 كشفها، والثلاثةُ
    الباقيةُ بلا حارس. وأخطرُها `bake_nls_arabic`: حذفُه من فرع الويب يعيد الواجهةَ
    إنجليزيّةً بالكامل، ولا يحمرّ شيءٌ في الطبقة الساكنة.
    """
    sh = _read(os.path.join(BUILD, "build.sh"))
    PATCHERS = ("patch_extension_nls.py", "patch_xterm_bidi.py",
                "patch_workbench_font.py", "bake_nls_arabic.py")
    missing = []
    # ثلاثٌ لا اثنتان: `vscode-web` الثابتةُ هي **ما يُنشَر فعلًا** بعد تقاعد النشر
    # بخادم، وكانت خارجَ الحلقة وخارجَ هذا الحارس معًا — فبقي أخضرَ على شجرةٍ تُنشَر
    # بواجهةٍ إنجليزيّةٍ كاملة.
    for target in ("$APP_DIR", "$WEB_DIR", "$_STATIC_DIR"):
        for pat in PATCHERS:
            needle = pat + '" "' + target + '"'
            if needle not in sh:
                missing.append(pat + " ⇐ " + target)
    assert not missing, (
        "مُرقِّعاتٌ غيرُ موصولةٍ في build.sh:\n       " + "\n       ".join(missing)
        + "\n       الشجرتان تُشحَنان معًا، فتُعرَّبان معًا.")

    # وإعادةُ فرض الهويّة كذلك: نجا `serverDownloadUrlTemplate` في الويب لأنّها
    # كانت مربوطةً بالمكتبيّ وحدَه — عطبٌ قِيس في المشحون لا استُنتج.
    #
    # والشجرةُ الثابتةُ **مستثناةٌ هنا بسببٍ لا بسهو**: لا `product.json` فيها إطلاقًا،
    # فالدالّتان تعودان صفرًا بلا عمل. هويّتُها تسكن صفحةَ المضيف، ويفرضها
    # `patch_web_host.py` — ويحرسه الشرطُ الذي يلي.
    for target in ('"$APP_DIR"', '"$WEB_DIR"'):
        assert ("reforce_identity " + target) in sh, \
            "‏reforce_identity غيرُ مُستدعاةٍ لـ" + target + " — الهويّةُ تسقط في شجرةٍ تُشحَن"
        assert ("assert_identity " + target) in sh, \
            "‏assert_identity غيرُ مُستدعاةٍ لـ" + target + " — شجرةٌ تُشحَن بلا بوّابة"

    # وهويّةُ الشجرة الثابتة: تُفرَض ثمّ **تُفحَص** في البناء نفسِه. والبوّابةُ لا
    # تُستدعى إلّا إن استُدعي المُرقِّع، فالشرطان معًا لا أحدُهما.
    assert 'patch_web_host.py" "$_STATIC_DIR"' in sh, \
        "‏patch_web_host.py غيرُ موصولٍ بالشجرة الثابتة — تُنشَر بأيقونة VSCodium ومانيفستِه"
    # والشجرةُ **تُبنى** لا تُفترَض: كان `vscode-web-min` اسمًا في تعليقٍ لا يُستدعى،
    # فبناءٌ نظيفٌ لا يُخرجها، وثلاثةُ حرّاسٍ كُتِبوا لها يبقون أخضرَ على غيابها.
    assert "vscode-web-min" in sh and "gulp.js vscode-web-min" in sh, \
        "‏build.sh لا يبني الشجرةَ الثابتة — الحرّاسُ يقيسون نصَّه لا ناتجَه"
    # ورايتُها **تُقرأ لا تُطابَق حرفيًّا**: `== "yes"` وحدَها تجعل `=1` أو `=true`
    # يتخطّى البناءَ **صامتًا ويطبع «عمدًا»** — والشجرةُ الثابتةُ هي ما يُنشَر.
    # ويُقاس **الفرعُ نفسُه** لا وجودُ `case` في مكانٍ ما: إبقاءُ التحليل ثمّ تفريعُ
    # البناء على المتغيّر الخام يترك الثقبَ مفتوحًا والحارسَ أخضر (قِيس بمُصاب).
    assert 'if [[ "$_BUILD_WEB" == "yes" ]]' in sh, (
        "فرعُ بناء الشجرة الثابتة لا يقرأ الرايةَ المُحلَّلة `$_BUILD_WEB` — "
        "المطابقةُ الخام تجعل `=1` أو `=true` يتخطّى البناءَ صامتًا.")
    assert re.search(r"case .*MIHRAB_BUILD_WEB", sh), (
        "رايةُ MIHRAB_BUILD_WEB تُطابَق حرفيًّا — `=1` أو `=true` يتخطّى بناءَ الشجرة "
        "المنشورة صامتًا. تُقرأ بـcase، والقيمةُ المجهولةُ تُرفَض لا تُهمَل.")
    # وطابعُ الطزاجة: شجرةٌ نجت من بناءٍ قديمٍ تُعرَّب وتُحزَم وتُنشَر بلا أن يعرف أحد.
    assert ".mihrab-built-at" in sh, \
        "لا طابعَ طزاجةٍ للشجرة الثابتة — بقيّةُ بناءٍ سابقٍ تُنشَر كأنّها جديدة"
    # ورايةٌ تُصنَع ولا تُرفَع هي العلّةُ نفسُها: `[WEB-03]` يتخطّى نفسَه بلا هذا.
    wf = os.path.join(ROOT, ".github", "workflows", "build-matrix.yml")
    assert os.path.isfile(wf), "‏build-matrix.yml مفقود — لا يُقاس أنّ CI يرفع MIHRAB_REQUIRE_STATIC [WEB-02]"
    assert "MIHRAB_REQUIRE_STATIC" in _read(wf), \
        "‏MIHRAB_REQUIRE_STATIC غيرُ مضبوطٍ في CI — [WEB-03] يتخطّى نفسَه في البوّابة"

    assert 'patch_web_host.py" --verify "$_STATIC_DIR"' in sh, \
        "‏--verify غيرُ مُستدعًى على الشجرة الثابتة — فرضٌ بلا بوّابة"


@check("لا وجهةَ منبعٍ مضروبةً في رُقَع البناء [BR-05]")
def _no_upstream_repo_in_generated_patches():
    """‏`!!GH_REPO_PATH!!` افتراضُه `VSCodium/vscodium`، ولم نضبطه فورثنا وجهتَه.

    والأثرُ ليس نظريًّا: لوحُ الترحيب كان يجلب `announcements-extra.json` من مستودع
    المنبع في كلّ فتحةٍ أولى — يُخبِره بكلّ زائرٍ جديد، ويعرض إعلاناتِه داخل لوحِنا
    لو نُشرت. قِيس حيًّا على الموقع المنشور عبر CDP.

    ولم تمسكه طبقةٌ واحدة: عنوانٌ مضروبٌ في الحزمة المصغَّرة لا مفتاحٌ في
    ‏`product.json` — وبوّاباتُنا تفحص `product.json` والنصَّ المخبوز.
    """
    sh = _read(os.path.join(BUILD, "build.sh"))
    # يُقاس الإسنادُ الوحيد: الأوّلُ وحده كان يُقرأ، فإسنادٌ ثانٍ بعده (بـ`export` أو بلا) يغيّر ما
    # يُضرَب في الرُّقَع ولا يُرى، وسطرٌ معلَّقٌ قبله يُطابَق مكانَه فيحجبه. فالتعليقُ يُفرَّغ أوّلًا.
    _sh_code = "\n".join("" if ln.lstrip().startswith("#") else ln for ln in sh.splitlines())
    # والبادئاتُ كلُّها كما في حارس هدف النفق: المتغيّرُ مُصدَّرٌ من قبل، فـ`readonly` و`declare -g` يغيّرانه أيضًا.
    _gh_sets = re.findall(r'^[ \t]*(?:(?:export|local|readonly|declare|typeset)(?:[ \t]+-\w+)*[ \t]+)?'
                          r'GH_REPO_PATH\+?=.*$',
                          _sh_code, re.M)
    assert len(_gh_sets) <= 1 and not re.search(r'\bunset[ \t]+(?:-v[ \t]+)?GH_REPO_PATH\b|\bprintf[ \t]+-v[ \t]*GH_REPO_PATH\b', _sh_code), (
        "‏GH_REPO_PATH يُعاد إسنادُه أو يُلغى في build.sh: " + " · ".join(s.strip() for s in _gh_sets)
        + " — الإسنادُ الوحيدُ يُقاس [BR-05]")
    m = re.search(r'^[ \t]*export[ \t]+GH_REPO_PATH="([^"]+)"[ \t]*$', _sh_code, re.M)
    assert m, ("‏build.sh لا يضبط GH_REPO_PATH — يُورَث `VSCodium/vscodium` "
               "فيجلب لوحُ الترحيب إعلاناتِ المنبع ويُخبِره بزائرِنا")
    val = m.group(1)
    # والمسارُ يُشتقّ من `repo` في urls.json [URL-01]: المشتقُّ يُقاس بقيمته المحلولة، والحرفيُّ بنصّه.
    # وصيغةٌ أخرى فيها `$` (‏`${_REPO#https://github.com}` بلا الشرطة) تُخرج `/<منظّمة>/<اسم>`
    # فتُضرَب في رُقَع المنبع والحارسُ يراها نصًّا بلا «vscodium» فيمرّ: فلا يُقبَل إلّا الصيغةُ المعروفة.
    _repo_path = _urls_mod().load()["repo"].replace("https://github.com/", "", 1)
    if val == "${_REPO#https://github.com/}":
        assert re.search(r'^_REPO="\$\(url_get repo\)" \|\| exit 1$', _sh_code[:m.start()], re.M), (
            "‏GH_REPO_PATH يُشتقّ من `$_REPO` و`_REPO` لا يُقرأ من urls.json قبله (‏`url_get repo`) [BR-05]")
        val = _repo_path
    assert "$" not in val, (
        "‏GH_REPO_PATH بصيغةِ اشتقاقٍ غيرِ معروفة: " + val + " — المقبولةُ `${_REPO#https://github.com/}` [BR-05]")
    assert "vscodium" not in val.lower() and "microsoft" not in val.lower(), \
        "‏GH_REPO_PATH يشير إلى المنبع: " + val
    assert re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", val) and val == _repo_path, (
        "‏GH_REPO_PATH ليس `<منظّمة>/<اسم>` من `repo` في urls.json: " + repr(val) + " لا " + repr(_repo_path)
        + " [BR-05]")

    # و`!!ORG_NAME!!` كذلك: افتراضُه `VSCodium`، فكان مفتاحُ سجلّ السياسات الذي يضبطه مديرُ
    # التقنية `Software\Policies\VSCodium\Mihrab`، وناشرُ `rcedit` في الثنائيّات المرافقة باسم
    # المنبع. وقيمتُه **الناشرُ نفسُه** في `patch_win_metadata.py`: اسمان لجهةٍ واحدة يتباعدان
    # صامتَين، فيقول التوقيعُ شيئًا والسجلُّ شيئًا. ويُصدَّر قبل `dev/build.sh` الذي يقرؤه.
    org = re.search(r'^export\s+ORG_NAME="([^"]+)"', sh, re.M)
    assert org, ("‏build.sh لا يضبط ORG_NAME — يُورَث `VSCodium` في مفتاح سجلّ السياسات "
                 "وفي ناشرِ الثنائيّات [BR-05]")
    company = re.search(r'^COMPANY = "([^"]+)"', _read(os.path.join(BUILD, "patch_win_metadata.py")), re.M)
    # وعنوانُ الناشر في المثبِّت هو `site` من urls.json — متوقَّعٌ لا يُقرأ من المرقِّع: قراءةُ مفتاحٍ
    # آخرَ (‏`app`) لا تضيف نطاقًا حرفيًّا فلا يراها [URL-01].
    import importlib.util as _ilu
    _ws = _ilu.spec_from_file_location("_win_metadata", os.path.join(BUILD, "patch_win_metadata.py"))
    _wm = _ilu.module_from_spec(_ws)
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        _ws.loader.exec_module(_wm)
    finally:
        sys.dont_write_bytecode = _dwb
    _want = "AppPublisherURL=" + _urls_mod().load()["site"]
    _pub = [r[1] for _f, _m, reps in _wm.FILES for r in reps if str(r[1]).startswith("AppPublisherURL=")]
    assert _pub == [_want], (
        "‏AppPublisherURL ليس `site` من urls.json: " + repr(_pub) + " لا " + repr(_want) + " [BR-05]")
    # ورابطا الدعم والتحديثات تحت `repo`: يُطبَعان في ثنائيٍّ موقَّعٍ لا يُستردّ.
    _repo = _urls_mod().load()["repo"]
    for _k, _tail in (("AppSupportURL=", "/issues"), ("AppUpdatesURL=", "/releases")):
        _got = [r[1] for _f, _m, reps in _wm.FILES for r in reps if str(r[1]).startswith(_k)]
        assert _got == [_k + _repo + _tail], (
            "‏" + _k[:-1] + " ليس تحت `repo` من urls.json: " + repr(_got) + " [BR-05]")
    assert company and org.group(1) == company.group(1), (
        "‏ORG_NAME في build.sh (" + org.group(1) + ") غيرُ `COMPANY` في patch_win_metadata.py ("
        + (company.group(1) if company else "؟") + ") — الناشرُ اسمان [BR-05]")
    # والأوّلُ وحده كان يُقرأ: تصديرٌ ثانٍ بقيمةٍ أخرى أو `unset` قبل النداء يمرّان.
    assert len(re.findall(r'^[ \t]*(?:export[ \t]+)?ORG_NAME=', sh, re.M)) == 1 \
        and not re.search(r'\bunset[ \t]+(?:-v[ \t]+)?ORG_NAME\b', sh), (
        "‏ORG_NAME يُسنَد في build.sh أكثرَ من مرّةٍ أو يُلغى — الأوّلُ وحده يُقاس [BR-05]")
    run_dev = sh.find('\nbash dev/build.sh ')
    # وغيابُ النداء غيرُ تأخّر التصدير: ‏`-1` كان يُقرأ «يُصدَّر بعده» فيدلّ على غير العطب.
    assert run_dev >= 0, "‏build.sh لا ينادي `bash dev/build.sh ` — تغيّرت نقطةُ الدخول؟ [BR-05]"
    assert org.start() < run_dev, "‏ORG_NAME يُصدَّر بعد `bash dev/build.sh` — لا يبلغ الرُقَع [BR-05]"
    # و`dev/build.sh` يدهسه بلا شرطٍ كما كان يدهس GH_REPO_PATH: المرقِّعُ يُعيد له الأدب.
    dev_env = _read(os.path.join(BUILD, "patch_dev_build_env.py"))
    vars_m = re.search(r'^VARS = \(([^)]*)\)', dev_env, re.M)
    assert vars_m and '"ORG_NAME"' in vars_m.group(1) and '"GH_REPO_PATH"' in vars_m.group(1), (
        "‏patch_dev_build_env.py لا يُعيد أدبَ `${VAR:-…}` إلى ORG_NAME وGH_REPO_PATH معًا — "
        "‏`dev/build.sh` يدهس ما صدّره build.sh [BR-05]")

    # مرسًى موجب: الرُقَعُ التي تستهلك العنصرَ النائبَ ما زالت موجودة. لو زالت، صار
    # الحارسُ يفرض متغيّرًا بلا أثر — وذلك يوهم بحمايةٍ لم تعد قائمة.
    pdir = _upstream("patches", "مرسى !!GH_REPO_PATH!! ووجهةُ المنبع الحرفيّة في رُقَعه [BR-05]")
    if pdir:
        users = [n for n in sorted(os.listdir(pdir))
                 if n.endswith(".patch") and "!!GH_REPO_PATH!!" in _read(os.path.join(pdir, n))]
        assert users, ("لا رقعةَ تستعمل !!GH_REPO_PATH!! — إمّا زالت الرُقَعُ فالمتغيّرُ "
                       "بلا أثر، وإمّا صارت تكتب وجهةً حرفيّةً فالحارسُ أعمى")
        # ومرسًى موجبٌ على **مفتاح السجلّ** لا على أيّ وقوعٍ للعنصر النائب: يرد في رقعة السياسة
        # ستَّ مرّات، فسطرٌ واحدٌ صار حرفيًّا يمرّ من «أيّ وقوع». والمفتاحُ هو ما يضبطه المدير.
        reg_key = "Software" + "\\" * 2 + "Policies" + "\\" * 2 + "!!ORG_NAME!!"
        assert any(reg_key in _read(os.path.join(pdir, n))
                   for n in os.listdir(pdir) if n.endswith(".patch")), (
            "مفتاحُ السجلّ في رقعة السياسة لا يُبنى من !!ORG_NAME!! — صار اسمًا حرفيًّا، فـORG_NAME "
            "لا يبلغه، ومسحُ ملفّات السياسة أدناه هو ما يبقى [BR-05]")
        # وسطرٌ مُضافٌ يكتب وجهةَ المنبع حرفيًّا يتجاوز العنصرَ النائبَ كلَّه. وكلُّ رقعةٍ
        # تُقاس: كان `21-policy-use-custom-lib` مستثنًى لأنّه كتب `github.com/VSCodium/vscodium`
        # حرفيًّا في `renderProfileManifest`، ثمّ صار يكتب `!!GH_REPO_PATH!!` فبطل سببُ الاستثناء
        # وبقي الاستثناءُ نفسُه — كشفه بناءُ ماك يومَ صار الشاهدُ يمسح كلَّ الأشجار.
        for n in sorted(os.listdir(pdir)):
            if not n.endswith(".patch"):
                continue
            for i, line in enumerate(_read(os.path.join(pdir, n)).splitlines(), 1):
                if line.startswith("+") and "VSCodium/vscodium" in line:
                    raise AssertionError(
                        "وجهةُ المنبع حرفيّةً في سطرٍ مُضافٍ — "
                        ".upstream/patches/" + n + ":" + str(i)
                        + " — `GH_REPO_PATH` لا يبلغها")

        # **وملفّاتُ السياسة المؤسّسيّة تُشحَن** — قِيس: ‏`policies/*.admx|adml` على ويندوز،
        # و`dev.mihrab.ide.plist` في تطبيق ماك (والبناءُ يولّدها للمنصّات الثلاث: انظر
        # ‏`_policy_files`). فالشاهدُ يقيس الضررَ نفسَه فيها: لا اسمَ للمنبع (`VSCodium`) ولا
        # ‏`code.visualstudio.com` ولا `aka.ms` في ما يقرؤه مديرُ تقنيةٍ يضبط محرابًا — ومنه مفتاحُ
        # السجلّ الذي يبنيه `!!ORG_NAME!!` (مضبوطًا أعلاه)، ووصفُ `AllowedExtensions` الذي كان يحيل
        # إلى توثيق مايكروسوفت (‏`patch_policy_links.py`).
        # **وعلى كلّ شجرةٍ مبنيّة** لا على `VSCode-win32-x64` حرفيًّا: كانت لينكس وماك
        # وويندوز arm64 لا تُقاس. والمسحُ على الشجرة كلِّها، فبنيةُ ماك ليست بنيةَ غيرها.
        problems, measured = _policy_tree_problems(os.path.join(ROOT, ".upstream"))
        if not measured:
            _upstream("VSCode-<منصّة>", "ملفّاتُ السياسة المشحونة في الشجرة المبنيّة [BR-05]")
        assert not problems, " ؛ ".join(problems)

    # وبوّابةُ الأثر في `build.sh`: المتغيّرُ نيّةٌ، والحزمةُ هي ما يُشحَن. ويُقاس
    # **جسمُ البوّابة** لا وسمُها: أوّلُ صياغةٍ قبلت `"[BR-05]" in sh`، والوسمُ يرد
    # في التعليق أعلاه — فحذفُ البوّابة كلِّها كان يمرّ. كشفه مُصابُ PF-03.
    assert 'grep -q "VSCodium/vscodium" "$_bundle"' in sh, \
        "لا بوّابةَ تقيس الحزمةَ المصغَّرة — ضبطُ المتغيّر وحدَه لا يُثبِت أنّه وصل الترقيع"
    for _t in ("$APP_DIR/out/vs/workbench/workbench.desktop.main.js",
               "$STATIC_DIR/out/vs/workbench/workbench.web.main.internal.js"):
        assert _t in sh, "بوّابةُ [BR-05] لا تشمل " + _t


@check("رابطُ «الامتدادات المسموحة» يشير إلى صفحةٍ قائمةٍ في الموقع [BR-05]")
def _policy_link_points_to_site_page():
    """‏`patch_policy_links.py` يضع في ملفّات السياسة ووصفِ الإعداد رابطًا إلى موقع محراب بدل aka.ms.

    ورابطٌ إلى صفحةٍ لا توجد شرٌّ من غيابه: مديرُ التقنية ينقره من محرّر نُهُج المجموعة فيصل
    404. فيُقاس الرابطُ على مصدر الموقع نفسِه: يبدأ بعنوانه الأساسيّ (‏`site` في urls.json)،
    وصفحتُه في `site/content/` وفي تنقّل الموقع (`NAV`)، ومرساتُه عنوانٌ فيها بالدالّة التي
    يشتقّ بها المولِّدُ مراسيه. والترجمةُ العربيّة للوصفين — وهي ما تعرضه الواجهة — تحمل
    الرابطَ نفسَه لا رابطَ المنبع.

    ‏**والصفحةُ تُنشَر قبل الإصدار**: هذا الحارسُ يقيس المصدر، والنشرُ خطوةٌ منفصلة
    (`site/dev/deploy.md`). فإصدارٌ يُشحَن قبل نشر الموقع يحمل رابطًا إلى صفحةٍ لم تُرفَع بعد.
    """
    import importlib.util as _ilu
    spec = _ilu.spec_from_file_location("_policy_links", os.path.join(BUILD, "patch_policy_links.py"))
    pl = _ilu.module_from_spec(spec)
    spec.loader.exec_module(pl)
    link = pl.LINK

    canonical = _urls_mod().load()["site"]
    assert link.startswith(canonical), (
        "رابطُ الامتدادات المسموحة (" + link + ") لا يبدأ بعنوان الموقع (" + canonical
        + ") — يشير إلى غير موقع محراب [BR-05]")
    m = re.fullmatch(r"([a-z0-9-]+)/#(.+)", link[len(canonical):])
    assert m, ("رابطُ الامتدادات المسموحة ليس `" + canonical + "<صفحة>/#<مرساة>`: " + link)
    slug, anchor = m.group(1), m.group(2)

    site_dir = os.path.join(ROOT, "site")
    # بلا بايتكود: `__pycache__` في `site/sitegen` يُحمِّر [GEN-01] في حارس الموقع بعدنا (قِيس).
    # والتوكيدُ بعده **تشخيصٌ لا شاهد**: يسمّي الاستيرادَ كاتبًا إن ظهر المجلّدُ بعده، ومجلّدٌ تركه
    # غيرُنا قبلنا لـ[GEN-01] لا لنا. والشاهدُ في test_policy_links.py: الحارسُ في عمليّةٍ ببيئةٍ نظيفة.
    _pyc = os.path.join(site_dir, "sitegen", "__pycache__")
    _had_pyc = os.path.isdir(_pyc)
    sys.path.insert(0, site_dir)
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        from sitegen import data as _sd, text as _st
    finally:
        sys.dont_write_bytecode = _dwb
        sys.path.remove(site_dir)
    assert _had_pyc or not os.path.isdir(_pyc), (
        "استيرادُ sitegen هنا كتب site/sitegen/__pycache__ — حارسُ الموقع يرفضه بعدنا [GEN-01]")
    page = os.path.join(site_dir, "content", slug + ".md")
    assert os.path.isfile(page), "صفحةُ الرابط غائبة: site/content/" + slug + ".md [BR-05]"
    assert slug in _sd.SLUG_TITLE, (
        "صفحةُ الرابط `" + slug + "` ليست في تنقّل الموقع (NAV في site/sitegen/data.py) [BR-05]")
    _meta, body = _st.parse_front_matter(_read(page), page)
    ids = [h[1] for h in _st.render_md(body, page)[1]]
    assert anchor in ids, (
        "مرساةُ الرابط `#" + anchor + "` ليست عنوانًا في site/content/" + slug + ".md — العناوين: "
        + " · ".join(ids) + " [BR-05]")

    # والترجمةُ العربيّة: ما تعرضه الواجهةُ فعلًا لوصف الإعداد ووصف السياسة.
    # مُصيَّرةً كما تُشحَن [URL-02]: الرابطُ في المصدر رمزٌ (‏`@@site@@policies/…`).
    ar_raw = _urls_mod().render(_read(os.path.join(
        ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json")))
    # ‏`json.loads` يطوي المفتاحَ المكرَّر إلى آخره، ومشيٌ يكتب فوق ما وجده كان يمرّر نسخةً برابط
    # المنبع قبل نسخة محراب (قِيس). فرابطُ المنبع ممنوعٌ في الملفّ كلِّه، وكلُّ وقوعٍ يُجمَع.
    assert pl.OLD not in ar_raw, (
        "رابطُ المنبع (" + pl.OLD + ") في language-pack-ar — الواجهةُ تعرضه [BR-05]")
    found = []

    def _pairs(pairs):
        found.extend((k, v) for k, v in pairs
                     if k in ("extensions.allowed", "extensions.allowed.policy") and isinstance(v, str))
        return dict(pairs)
    json.loads(ar_raw, object_pairs_hook=_pairs)
    keys = {k for k, _v in found}
    assert keys == {"extensions.allowed", "extensions.allowed.policy"}, (
        "ترجمتا وصف الإعداد ووصف السياسة غائبتان من language-pack-ar: " + ", ".join(sorted(keys)))
    for k, v in sorted(found):
        assert pl.OLD not in v and link in v, (
            "الترجمةُ العربيّة لـ`" + k + "` لا تحمل رابطَ صفحة محراب (" + link + ") — "
            "الواجهةُ تعرض رابطَ المنبع [BR-05]")


# ── نطاقاتُ المشروع من مصدرٍ واحد [URL-01] ──
# يُبنى النمطُ من أجزاءٍ كي لا يعدّ الحارسُ نصَّه هو. ويلتقط الصيغةَ المهرَّبة في تعبيرٍ نمطيّ
# (شرطةٌ مائلةٌ قبل النقطة) كما يلتقط النطاقَ المكتوب، وبلا حساسيّةٍ لحالة الحروف.
# والحدودُ لاتينيّةٌ لا `\w`: ‏`\w` يطابق الحرفَ العربيّ، فـ«وapp.…» الملتصقةُ بواو العطف تفلت.
# ومسارُ المستودع (‏`<منظّمة>/<اسم>`) عنوانٌ للمشروع كالنطاق: روابطُ «أبلغ عن مشكلة» و«الرخصة»
# وبياناتُ المثبِّت تتبعه، فيُعَدّ ويُقرأ من `repo` في urls.json.
_URL_DOMAIN = re.compile(r"(?<![A-Za-z0-9_.-])(?:[a-z0-9-]+\\?\.)*mihrab" + r"\\?\.dev(?![A-Za-z0-9_-])"
                         + r"|(?<![A-Za-z0-9_.-])almihrab" + r"\\?\.github\\?\.io(?![A-Za-z0-9_-])"
                         + r"|(?<![A-Za-z0-9_.-])almihrab" + r"/mihrab(?![A-Za-z0-9_-])",
                         re.I)
_URL_KINDS = {"owner", "record", "historical", "mirror", "fixture"}
# والقائمةُ نفسُها مجمَّدةٌ هنا لا في `url_allowlist.json` الذي يُحرَّر بيدٍ مع كلّ نقل: مدخلٌ جديدٌ،
# أو فئةٌ تتبدّل، أو عددٌ يزيد، يحمرّ — فلا يدخل نطاقٌ مكتوبٌ ملفًّا جديدًا بوسم `historical` أو
# `record` (وهما لا يُقاسان على محتوى) إلّا بتعديلٍ مرئيٍّ هنا. والعددُ بالمساواة: إنقاصٌ في الملفّ
# وحده يترك فرقًا يتّسع لنطاقٍ جديدٍ يُرفَع إليه العددُ لاحقًا بلا أثرٍ هنا — فالنقصانُ والحذفُ من الاثنين.
_URL_ALLOW_FROZEN = {
    "README.md": ("mirror", 4),
    "docs/سياسة-توقيع-الشيفرة.md": ("mirror", 2),
    "docs/architecture/لماذا-لا-خادم.md": ("historical", 2),
    "release-notes/v1_126.md": ("historical", 9),
    "site/data/releases.json": ("record", 2),
    "site/dev/decisions.md": ("historical", 2),
    "tests/meta/mutants/": ("fixture", 23),       # مجلّدٌ يُعَدّ جملةً: ‏`_url_allow_key`
    "urls.json": ("owner", 3),
}
# ما يُقرأ دائمًا: لو لم يُمسَح أحدُها فالمسحُ أعمى.
_URL_SENTINELS = ("urls.json", "product-overrides/product.json", "web/index.html",
                  "site/content/start.md", "extensions/mihrab-welcome/extension.js")


def _url_scan_files():
    """⇒ [مسارٌ نسبيّ] للملفّات المتتبَّعة وغيرِ المتجاهَلة، بلا اللقطة (منبعٌ خام) ولا الثنائيّات."""
    # ‏`git ls-files` وحده يعرف ما يُتتبَّع وما يُتجاهَل. وكان الفشلُ يرجع إلى مشيٍ على الشجرة لا
    # يقرأ `.gitignore`، فيعدّ تقاريرَ وسجلّاتٍ محلّيّة: على نسخة مطوّرٍ ‏4763 ملفًّا لا 663 (قِيس).
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files", "-co", "--exclude-standard",
                            "-z"], cwd=ROOT, capture_output=True)
    except OSError as e:
        raise AssertionError("[URL-01] يحتاج git ليعرف ما يُتتبَّع وما يُتجاهَل: " + str(e))
    assert r.returncode == 0, ("[URL-01] يحتاج git ليعرف ما يُتتبَّع وما يُتجاهَل: "
                               + r.stderr.decode("utf-8", "replace").strip())
    paths = [p for p in r.stdout.decode("utf-8").split("\0") if p]
    return [p for p in paths if not p.startswith("tests/apply/snapshot/")]


def _url_allow_key(rel):
    """⇒ مفتاحُ `rel` في url_allowlist.json: ملفّاتُ سجلّ المُصابات مفتاحٌ واحدٌ هو مجلّدها."""
    return _MUTANTS_DIR + "/" if _in_mutants(rel) else rel


@check("نطاقاتُ المشروع لا تُكتَب إلّا في urls.json وقائمةِ سماحٍ معدودة [URL-01]")
def _project_urls_single_source():
    """عناوينُ المشروع في `urls.json` وحده، فتغييرُ قيمةٍ فيه يغيّر وجهةَ ما يُبنى ويُنشَر.

    خادمُ `site` توقّف، فظهر أنّ النطاقَ مكتوبٌ في عشرات الملفّات: هويّةِ المنتج، وامتدادِ
    الترحيب، والمرقِّعات، وسكربتاتِ النشر، والموقع. فيُعَدّ كلُّ نطاقٍ للمشروع في المستودع،
    ويُقارَن عددُه في كلّ ملفٍّ بـ`tests/static/url_allowlist.json` **بالمساواة**: موضعٌ جديدٌ
    يحمرّ، وموضعٌ نُقل إلى الثوابت يحمرّ حتّى يُنقَص عددُه — فالقائمةُ لا تتّسع ولا تبلى صامتة.
    وفئةُ `mirror` (نصٌّ يُعرَض كما هو على GitHub) يُطلَب فيها أن يساوي كلُّ نطاقٍ قيمةً حاليّة.
    """
    urls_mod = _urls_mod()
    urls = urls_mod.load()          # يُفشِل على قيمةٍ مكسورة أو دائرةٍ أو مفتاحٍ مجهول

    # شاهدُ النمط نفسِه: ما يجب أن يُلتقَط وما يجب أن يُترَك.
    for s in ("https://" + "mihrab" + ".dev/x", "APP." + "MIHRAB" + ".DEV", "mihrab" + "\\.dev",
              "almihrab" + ".github.io/mihrab", "و" + "app." + "mihrab" + ".dev",
              "app\\." + "mihrab" + "\\.dev", "https://github.com/" + "almihrab" + "/mihrab.git",
              "(+" + "almihrab" + "/mihrab)"):
        assert _URL_DOMAIN.search(s), "النمطُ لا يلتقط " + repr(s) + " — الحارسُ أعمى [URL-01]"
    for s in ("mihrab" + ".devx", "not" + "mihrab" + ".dev", "mihrab-dev", "almihrab" + "/mihrabx",
              "not" + "almihrab" + "/mihrab"):
        assert not _URL_DOMAIN.search(s), "النمطُ يلتقط " + repr(s) + " وليس نطاقًا لنا [URL-01]"

    allow = json.loads(_read(os.path.join(HERE, "url_allowlist.json")))["files"]
    for p, e in allow.items():
        # ‏`pending` كانت فئةَ نقلٍ مؤقّتة (الطلبات 1ب و1ج) وأُغلقت بنقل آخرِ مواضعها: لا تُفتَح ثانيةً
        # بابًا خلفيًّا لعنوانٍ جديد بوعدِ «سننقله لاحقًا».
        assert e.get("kind") != "pending", (
            "‏`pending` في url_allowlist.json: " + p + " — الفئةُ أُغلقت مع 1ج؛ اقرأ العنوانَ من urls.json "
            "أو صنِّفه بفئةٍ تصفه [URL-01]")
        assert e.get("kind") in _URL_KINDS and isinstance(e.get("count"), int) and e["count"] > 0, (
            "مدخلٌ غيرُ صالح في url_allowlist.json: " + p)
        assert (os.path.isdir if p == _url_allow_key(_MUTANTS_DIR + "/x") else os.path.isfile)(
                os.path.join(ROOT, *p.split("/"))), (
            "url_allowlist.json يسمّي ملفًّا أو مجلّدًا غائبًا: " + p + " — احذف مدخلَه [URL-01]")
    stale = sorted(set(_URL_ALLOW_FROZEN) - set(allow))
    assert not stale, ("‏`_URL_ALLOW_FROZEN` يسمّي ما ليس في url_allowlist.json: " + " · ".join(stale)
                       + " — احذفه هنا أيضًا، وإلّا عاد الملفُّ بلا تعديلٍ مرئيّ [URL-01]")
    assert [p for p, e in allow.items() if e["kind"] == "owner"] == ["urls.json"], (
        "مالكُ العناوين في url_allowlist.json غيرُ urls.json وحده [URL-01]")
    for p, e in allow.items():
        fk = _URL_ALLOW_FROZEN.get(p)
        assert fk and e.get("kind") == fk[0] and isinstance(e.get("count"), int) and e["count"] == fk[1], (
            "مدخلُ url_allowlist.json ليس في القائمة المجمَّدة بفئته وعددِه: " + p + " " + repr(
                (e.get("kind"), e.get("count"))) + " والمجمَّدُ " + repr(fk)
            + " — نطاقٌ جديدٌ يُقرأ من urls.json؛ وإن كان سجلًّا حقًّا فأضِفه إلى `_URL_ALLOW_FROZEN` [URL-01]")
    files = _url_scan_files()
    missing = [s for s in _URL_SENTINELS if s not in files]
    assert len(files) >= 300 and not missing, (
        "مسحُ [URL-01] لم يقرأ إلّا " + str(len(files)) + " ملفًّا، وغابت عنه: " + ", ".join(missing))

    # النطاقان القديمان ليسا وجهةً حاليّة: لا يُكتبان في مرآة.
    hosts = {re.match(r"https://([^/]+)", v).group(1).lower() for k, v in urls.items()
             if not k.startswith("legacy_")}
    hosts.add("/".join(urls["repo"].split("/")[3:5]).lower())     # ‏`<منظّمة>/<اسم>` من `repo`
    found, bad = {}, []
    for p in files:
        try:
            with open(os.path.join(ROOT, *p.split("/")), "rb") as f:
                b = f.read()
        except OSError:
            continue
        if b"\0" in b:
            continue
        try:
            text = b.decode("utf-8")
        except UnicodeDecodeError:
            continue
        hits = _URL_DOMAIN.findall(text)
        if hits:
            p = _url_allow_key(p)
            found[p] = found.get(p, 0) + len(hits)
            if allow.get(p, {}).get("kind") == "mirror":
                bad += [p + ": " + h + " ليس قيمةً حاليّة في urls.json" for h in hits
                        if h.lower().replace("\\", "") not in hosts]
    try:
        r = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files", "-o", "--exclude-standard", "-z"],
                           cwd=ROOT, capture_output=True, check=True)
        untracked = set(p for p in r.stdout.decode("utf-8").split("\0") if p)
    except (OSError, subprocess.CalledProcessError):
        untracked = set()
    for p in sorted(set(found) | set(allow)):
        n, m = found.get(p, 0), allow.get(p, {}).get("count", 0)
        if n != m:
            bad.append(p + (" (غيرُ متتبَّع — محلّيٌّ لا في CI)" if p in untracked else "") + ": " + str(n) + " موضعًا لنطاق المشروع والمسموحُ " + str(m)
                       + (" — اقرأ العنوانَ من urls.json (‏build/lib/urls.py)" if n > m
                          else " — أنقِص العددَ في tests/static/url_allowlist.json"))
    assert not bad, " ؛ ".join(bad[:8]) + (" …" if len(bad) > 8 else "") + " [URL-01]"


# ‏[URL-02] الملفّاتُ التي تحمل رموزَ عناوين (‏`@@مفتاح@@`)، وما يصيّرها قبل أن تُشحَن. رمزٌ في
# ملفٍّ لا يصيّره أحدٌ يصل المستخدمَ نصًّا مكانَ رابط — والبناءُ أخضر.
# صفحاتُ المحتوى: رابطُ محرابِ المتصفّح في ترويسة القيود، يصيّره المولِّدُ قبل التحليل.
_URL_SITE_CONTENT = (
    ("site/build.py", 'raw = render_urls(open(os.path.join(content_dir, fn), encoding="utf-8").read())'),
    ("site/sitegen/data.py", "return _URLS_MOD.render(text, URLS)"),
)
_URL_RENDERED = {
    "site/content/debug.md": _URL_SITE_CONTENT,
    "site/content/extensions.md": _URL_SITE_CONTENT,
    "site/content/folders.md": _URL_SITE_CONTENT,
    "site/content/git.md": _URL_SITE_CONTENT,
    "site/content/intellisense.md": _URL_SITE_CONTENT,
    "site/content/policies.md": _URL_SITE_CONTENT,
    "site/content/start.md": _URL_SITE_CONTENT,
    "site/content/terminal.md": _URL_SITE_CONTENT,
    # ودليلُ المساهم (‏`site/dev/`) يمرّ بالدالّة نفسِها (‏`_collect` في `build.py`): روابطُه إلى ملفّات المستودع.
    "site/dev/start.md": _URL_SITE_CONTENT,
    "site/dev/authoring.md": _URL_SITE_CONTENT,
    "site/dev/checks.md": _URL_SITE_CONTENT,
    "site/dev/deploy.md": _URL_SITE_CONTENT,
    "site/dev/decisions.md": _URL_SITE_CONTENT,
    # ملاحظاتُ الإصدار يبنيها المولِّدُ مُصيَّرةً؛ و`v1_126` سجلٌّ تاريخيٌّ حرفيّ (‏url_allowlist.json).
    "release-notes/v1_143.md": (
        ("site/sitegen/notes.py", "out[name] = render_urls(text)"),
        ("site/build.py", 'write(os.path.join(OUT, "notes", _name), _text)'),
    ),
    "product-overrides/product.json": (
        ("build/lib/urls.py", 'PRODUCT = os.path.join(ROOT, "product-overrides", "product.json")'),
        ("build/build.sh", 'urls.py" render "$_OVERRIDES_SRC" "$OVERRIDES"'),
        # والدمجان (‏ز-2 و`reforce_identity`) يقرآن المُصيَّرَ لا الخام.
        ("build/build.sh", 'OVERRIDES="$UP/.mihrab-product-overrides.json"'),
        # وبوّابةُ `assert_identity` على الشجرتين: رمزٌ باقٍ في المشحون يُجهض البناء.
        ("build/build.sh", "if grep -qE '@@[^@[:space:]]{1,40}@@' \"$_dir/product.json\"; then"),
    ),
    "extensions/language-pack-ar/translations/main.i18n.json": (
        ("build/build.sh", 'urls.py" render "$_I18N_MAIN" "$_I18N_MAIN"'),
        # الإبرةُ تبدأ من مسار الترجمة: سطرُ التصيير وحده يتكرّر (‏package.json يُصيَّر أعلاه).
        ("build/dev_sync.py", 'i18n = os.path.join(dst, "translations", "main.i18n.json")\n'
         '            with open(i18n, encoding="utf-8", newline="") as f:\n'
         '                text = urls.render(f.read())'),
    ),
    # رابطُ المستودع (‏`repository.url`) في كلّ امتدادٍ للدار: يُصيَّر في المرحلة وفي مزامنة التطوير.
    **{"extensions/%s/package.json" % _e: (
        ("build/build.sh", 'urls.py" render "$_dst/package.json" "$_dst/package.json"'),
        ("build/dev_sync.py", 'pkg_json = os.path.join(dst, "package.json")\n        if os.path.isfile(pkg_json):\n            with open(pkg_json, encoding="utf-8", newline="") as f:\n                text = urls.render(f.read())'),
    ) for _e in ("mihrab-icons", "mihrab-shell", "mihrab-themes", "mihrab-welcome")},
    "web/index.html": (
        ("build/patch_web_host.py", "return urls.render(f.read()).encode(\"utf-8\")"),
        # و`apply` يكتب المُصيَّر: ‏`verify` وحده يستعمل `_page_bytes` فتبقى الإبرةُ الأولى لو نُسخ خامًا.
        ("build/patch_web_host.py", "_write_atomic(os.path.join(web, name), _page_bytes(name))"),
    ),
}
# ما يصف الرمزَ أو يختبره ولا يُشحَن: المصدرُ نفسُه ومحمِّلُه وحرّاسُه.
# شكلُ الرمز لا صيغتُه الصارمة (‏`urls.TOKEN`): ‏`@@site|host@@` أو `@@Site@@` لا يطابق الصارمة، فلا
# يمرّ على التصيير ولا يراه كنسٌ بها — ويُشحَن نصًّا.
_URL_TOKEN_SHAPE = re.compile(r"@@[A-Za-z_]+(?:\|[A-Za-z_]+)?@@")
# رموزُ تغليف المنبع نفسِه، لا رموزُ عناوين: يصيّرها gulpfile.vscode.ts لا build.sh (‏`@@VERSIONFOLDER@@` في
# بلاطة قائمة ابدأ ⇐ ‏`replace('@@VERSIONFOLDER@@', …)`). بالاسم وبالملفّ الذي يمرّ على gulp، فرمزُ عنوانٍ جديد
# لا يختبئ بينها، ولا يُشحن الرمزُ نصًّا من ملفٍّ لا يصيّره أحد.
_UPSTREAM_PLACEHOLDERS = {
    "assets/branding/windows/VisualElementsManifest.xml": frozenset({"@@VERSIONFOLDER@@"}),  # يصيّره gulpfile
    "assets/branding/README.md": frozenset({"@@VERSIONFOLDER@@"}),        # يصفه للمساهم
    "tests/bundle/check_injected.py": frozenset({"@@VERSIONFOLDER@@"}),   # يقارن ما بعده في البلاطة المشحونة
}
_URL_TOKEN_DESCRIBERS = ("urls.json", "build/lib/urls.py", "tests/static/test_urls.py",
                         "tests/static/lint_patchers.py")   # وسجلُّ المُصابات كلُّه: ‏`_in_mutants`


@check("رموزُ العناوين في ملفّاتٍ معدودةٍ يصيّرها البناء [URL-02]")
def _url_tokens_rendered():
    """‏[URL-02] الرمزُ (‏`@@site@@docs/`) وعدٌ بأن يصير عنوانًا قبل أن يراه أحد. ووعدٌ بلا موضعِ
    تصييرٍ يُشحَن كما هو: ملفٌّ جديدٌ يحمل رمزًا ولا خطوةَ تصيّره، أو خطوةٌ حُذفت.

    فيُقاس: (1) لا رمزَ إلّا في ملفٍّ مسجَّلٍ في `_URL_RENDERED` (أو ملفٍّ يصف الرمزَ نفسَه)؛
    (2) كلُّ مسجَّلٍ يحمل رمزًا (سجلٌّ لا يبلى)، ويُصيَّر بلا خطأ — فالمفتاحُ المكتوبُ خطأً
    يحمرّ هنا لا في بناءٍ بعد ساعة؛ (3) موضعُ تصييره موصولٌ في شيفرته.
    """
    urls_mod = _urls_mod()
    found = {}
    for rel in _url_scan_files():
        if rel in _URL_TOKEN_DESCRIBERS or _in_mutants(rel):
            continue
        try:
            text = _read(os.path.join(ROOT, *rel.split("/")))
        except (OSError, UnicodeDecodeError):
            continue
        n = len([t for t in _URL_TOKEN_SHAPE.findall(text) if t not in _UPSTREAM_PLACEHOLDERS.get(rel, ())])
        if n:
            found[rel] = n
    stray = sorted(set(found) - set(_URL_RENDERED))
    assert not stray, (
        "رمزُ عنوانٍ في ملفٍّ لا يصيّره البناء: " + " · ".join(stray)
        + " — يُشحَن `@@…@@` نصًّا. صيِّره وسجِّله في `_URL_RENDERED`، أو اقرأ القيمةَ "
        "من urls.py [URL-02]")
    for rel, sites in _URL_RENDERED.items():
        assert found.get(rel), (
            rel + " مسجَّلٌ في `_URL_RENDERED` ولا رمزَ فيه — سجلٌّ يبلى يُعفي ما لا يعرفه [URL-02]")
        try:
            urls_mod.render(_read(os.path.join(ROOT, *rel.split("/"))))
        except urls_mod.UrlsError as e:
            raise AssertionError(rel + ": " + str(e) + " [URL-02]")
        for src, needle in sites:
            assert needle in _read(os.path.join(ROOT, *src.split("/"))), (
                rel + " لا يُصيَّر في " + src + " (لا `" + needle + "`) — يُشحَن خامًا [URL-02]")


@check("روابطُ المستودع المُصيَّرةُ تحت `repo` من urls.json [URL-02]")
def _repo_links_resolve_to_repo():
    """‏`@@site@@` مكانَ `@@repo@@` مفتاحٌ صحيح: يُصيَّر بلا خطأ فلا يراه [URL-02]، ولا نطاقَ
    حرفيًّا فلا يعدّه [URL-01] — ويصل المستخدمَ رابطٌ إلى غير المستودع. فيُقاس المُصيَّرُ بقيمته."""
    urls_mod = _urls_mod()
    repo = urls_mod.load()["repo"]
    prod = _product()
    for k, tail in (("reportIssueUrl", "/issues/new"), ("requestFeatureUrl", "/issues/new"),
                    ("licenseUrl", "/blob/main/LICENSE"), ("releaseNotesUrl", "/releases")):
        assert prod.get(k) == repo + tail, (
            "‏`" + k + "` المُصيَّرُ ليس تحت `repo`: " + repr(prod.get(k)) + " لا " + repr(repo + tail) + " [URL-02]")
    web = urls_mod.render(_read(os.path.join(ROOT, "web", "index.html")))
    assert 'href="' + repo + '"' in web, (
        "رابطُ «المستودع» في web/index.html المُصيَّر ليس تحت `repo`: لا `href=\"" + repo + "\"` [URL-02]")
    for e in ("mihrab-icons", "mihrab-shell", "mihrab-themes", "mihrab-welcome"):
        got = json.loads(urls_mod.render(_read(os.path.join(ROOT, "extensions", e, "package.json"))))
        url = (got.get("repository") or {}).get("url")
        assert url == repo + ".git", (
            "‏`repository.url` في " + e + "/package.json المُصيَّر ليس تحت `repo`: " + repr(url) + " [URL-02]")


# ‏[URL-04] من يقرأ العنوانَ خارج بايثون المستودع: سكربتاتُ bash بـ`url_get`، والمرقِّعاتُ التي
# ينسخها build.sh إلى شجرة المنبع فتُشغَّل هناك بلا `build/lib` بجوارها.
_URL_GET_LINE = re.compile(
    r'^\s*[A-Za-z_]\w*="\$\((?:url_get [a-z_]+|"\$PY_BIN" "\$(?:ROOT|HERE)/build/lib/urls\.py" '
    r'(?:get|product) [A-Za-z_]+)\)" \|\| exit 1\s*$')
# ‏`url_get k`، أو المحمِّلُ مباشرةً (‏`urls.py get|product k`) داخل استبدال: الخطرُ نفسُه.
_URL_READ = re.compile(r'url_get [A-Za-z_]+|urls\.py"?\s+(?:get|product)\b')


@check("bash والمرقِّعاتُ تقرأ urls.json بصيغةٍ لا تُخفي الفشل [URL-04]")
def _url_get_readers():
    keys = set(_urls_mod().load())
    bad, users = [], set()
    # كلُّ ما يراه git — المتتبَّعُ وغيرُ المتتبَّع غيرُ المُهمَل، كما في [URL-01] — لا مجلّداتٌ مسمّاة:
    # سكربتٌ جديدٌ في الجذر أو في site/ يُرى قبل `git add`.
    tracked = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files", "-co", "--exclude-standard", "-z", "--", "*.sh", "*.yml"],
                             cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8")
    for rel in sorted(p for p in tracked.split("\0") if p):
        path = os.path.join(ROOT, *rel.split("/"))
        if rel == "build/lib/urls.sh" or not os.path.isfile(path):
            continue
        code = [ln for ln in _read(path).splitlines() if not ln.lstrip().startswith("#")]
        # كلُّ سطرٍ يقرأ لا ما في `$(…)` وحده: العلامةُ المائلةُ العكسيّة واستبدالٌ يمتدّ على أسطرٍ
        # يُخفيان الفشلَ كذلك، و`_URL_GET_LINE` يرفض كلَّ صيغةٍ غيرِ المعروفة.
        calls = [i for i, ln in enumerate(code) if _URL_READ.search(ln)]
        if not calls:
            continue
        users.add(rel)
        # المفسّرُ قبل أوّلِ قراءة، و`urls.sh` قبل أوّلِ `url_get`: ‏`PY_BIN` موروثٌ من البيئة
        # يُستعمل بلا تحقّق، و`url_get` بلا تعريفٍ «command not found» داخل الاستبدال.
        first = calls[0]
        rp = next((i for i, ln in enumerate(code) if re.match(r"\s*resolve_py_bin\b", ln)), None)
        if rp is None or rp > first:
            bad.append(rel + ": يقرأ عنوانًا قبل `resolve_py_bin`")
        ug = [i for i in calls if "url_get" in code[i]]
        if ug:
            sh = next((i for i, ln in enumerate(code)
                       if re.match(r'\s*\. "\$(?:ROOT|HERE)/build/lib/urls\.sh"\s*$', ln)), None)
            if sh is None:
                bad.append(rel + ": ينادي url_get ولا يستورد build/lib/urls.sh")
            elif sh > ug[0]:
                bad.append(rel + ": ينادي url_get قبل أن يستورد build/lib/urls.sh")
        for i in calls:
            ln = code[i]
            for k in re.findall(r"(?:url_get|urls\.py\" get) ([A-Za-z_]+)", ln):
                if k not in keys:
                    bad.append(rel + ": ‏url_get " + k + " — مفتاحٌ ليس في urls.json")
            if re.match(r"\s*(?:local|export|readonly|declare)\b", ln):
                bad.append(rel + ": «" + ln.strip() + "» — يُخفي فشلَ القراءة فتصير القيمةُ فارغة")
            elif not _URL_GET_LINE.match(ln):
                bad.append(rel + ": «" + ln.strip() + "» — اقرأه سطرًا وحدَه: ‏`X=\"$(url_get k)\" || exit 1`")
    # شاهدٌ موجَب: بلا قارئٍ معروفٍ يكون الكنسُ أخضرَ على العدم.
    for need in ("build/build.sh", "build/publish_server.sh", "build/publish_release.sh"):
        if need not in users:
            bad.append(need + ": لا يقرأ عنوانَه من urls.json — الكنسُ لا يراه")

    # والمرقِّعاتُ في خطّة التطبيق يشغّلها المنفِّذُ من مكانها في المستودع، فتجد build/lib بجوارها.
    readers = []
    for kind, path, _arg in M.APPLY_STEPS:
        if kind != "patcher":
            continue
        t = _read(os.path.join(ROOT, *path.split("/")))
        if re.search(r"^\s*(?:import|from)\s+urls\b", t, re.M):
            readers.append(path.rsplit("/", 1)[-1])
    for need in ("patch_policy_links.py", "patch_win_metadata.py"):
        if need not in readers:
            bad.append("build/" + need + ": لا يستورد urls — العنوانُ مكتوبٌ فيه")
    assert not bad, " ؛ ".join(bad) + " [URL-04]"


@check("موقعُ التوثيق **يُبنى** [SITE-01]")
def _site_actually_builds():
    """أخضرُ يقيس أسماءَ الملفّات لا يُثبِت أنّ الموقعَ يُبنى.

    الحارسُ الوحيدُ الذي كان يلمس `site/content` يقرأ **أسماءً**، فبقي أخضرَ على
    موقعٍ لا يُبنى إطلاقًا: أُدرِجت ترويسةٌ تحذيريّةٌ **فوق** كتلة `---` في أربع
    صفحات، و`site/build.py` يرفض ملفًّا بلا front-matter ⇒ خروجٌ بخطأ.

    وهذا من الصنف نفسِه الذي شُخِّص في الالتزام السابق («حارسٌ يحرس نيّةً لا أثرًا»)
    ثمّ وقعنا فيه في المجلّد المجاور. الدرسُ: **كلُّ ما يُبنى، يُبنى في الفحص** —
    وإلّا فالخضرةُ تقيس الهواء.
    """
    build = os.path.join(ROOT, "site", "build.py")
    if not os.path.isfile(build):
        return
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as out:
        env = dict(os.environ, MIHRAB_SITE_OUT=out, PYTHONIOENCODING="utf-8")
        r = subprocess.run([sys.executable, "-B", build], cwd=ROOT, env=env,
                           capture_output=True, text=True, errors="replace")
    assert r.returncode == 0, (
        "‏site/build.py يخرج بـ" + str(r.returncode) + " — الموقعُ لا يُبنى:\n       "
        + (r.stdout + r.stderr).strip().splitlines()[-1][:200])


@check("صفحةُ مضيفِ المتصفّح تفي بما تَعِد [WEB-04]")
def _web_host_page_contract():
    """أربعةُ عيوبٍ قِيست في `web/` وكلُّها كانت خارج كلّ طبقة — لأنّ الملفّين جديدان.

    الشجرةُ الثابتةُ بلا `product.json`، فصفحةُ المضيف هي الهويّةُ كلُّها **وسلوكُ
    الإقلاع كلُّه**. وخطأٌ حرفيٌّ واحدٌ فيها لا يُسقِط بناءً ولا يُحمِّر فحصًا: يُسقِط
    السمةَ، أو يحجب المحرِّرَ، أو يجلب إطارًا من شبكة المنبع — صامتًا.
    """
    web = os.path.join(ROOT, "web")
    boot = _code(_read(os.path.join(web, "boot.js")))
    # ‏[WEB-09] سلوكُ الإقلاع انتقل من كتلةٍ داخل الصفحة إلى `boot-early.js`. والحارسُ
    # يقرأ **الاثنين معًا** لا الصفحةَ وحدَها: أوّلُ صياغةٍ بعد النقل كانت ستمرّ خضراءَ
    # على صفحةٍ فارغةٍ من كلّ ما تفحصه — وهو أسوأُ ما يقع لحارس. والصفحةُ تبقى مقروءةً
    # لما هو فيها فعلًا (وسومٌ ووصلات)، والدمجُ لِما قد يسكن هنا أو هناك.
    early = _code(_read(os.path.join(web, "boot-early.js")))
    html_only = _code(_read(os.path.join(web, "index.html")), html_mode=True)
    html = html_only + "\n" + early

    # وربطُ الملفّ بالصفحة **مقيسٌ لا مفترَض**: ملفٌّ سليمٌ لا تصله الصفحةُ لا يعمل،
    # ووسمٌ بـ`type="module"` يُؤجَّل بعد الوحدات فيصل `_VSCODE_FILE_ROOT` متأخّرًا.
    assert '<script src="boot-early.js"></script>' in html_only, (
        "‏index.html لا تصل `boot-early.js` بوسمٍ كلاسيكيّ — إمّا لا تصله أصلًا "
        "(فلا يُضبَط `_VSCODE_FILE_ROOT`)، وإمّا وصلته وحدةً مؤجَّلةً بعد الوحدات "
        "التي تقرؤه [WEB-09]")
    assert html_only.find('src="boot-early.js"') < html_only.find('src="boot.js"'), (
        "‏boot-early.js بعد boot.js في الصفحة — الترتيبُ يقلب شرطَ الإقلاع [WEB-09]")

    # (أ) اسمُ السمة **حرفيّ**، وانحرافُه يعني ارتدادًا إلى Dark Modern — أي أنّ
    #     محرابَ المتصفّح يبدو VS Code. كان «محراب الداكن» والصوابُ «محراب الداكنة».
    m = re.search(r"'workbench\.colorTheme':\s*'([^']+)'", boot)
    assert m, "‏boot.js بلا سمةٍ افتراضيّة — الورشةُ ترتدّ إلى سمة المنبع"
    theme = m.group(1)
    pkg = json.loads(_read(os.path.join(ROOT, "extensions", "mihrab-themes", "package.json")))
    labels = [t.get("label") for t in pkg.get("contributes", {}).get("themes", [])]
    assert theme in labels, (
        "سمةُ boot.js «" + theme + "» ليست من سمات mihrab-themes " + str(labels)
        + " — الورشةُ سترتدّ إلى سمة المنبع بلا شكوى")

    # (ب) الهويّةُ تُقرأ ولا تُكتَب مرّتين. مفاتيحُ المنتَج الحرفيّةُ هنا تعني نسخةً
    #     ثانيةً من `product-overrides/product.json` تفترق عنها بصمت — وقد افترقت.
    assert "_MIHRAB_PRODUCT" in boot, \
        "‏boot.js لا يقرأ الهويّةَ المشتقّة — عاد يكتبها بنفسه؟"
    for key in ("nameLong", "extensionsGallery", "documentationUrl", "licenseUrl"):
        assert ('"' + key + '"') not in boot and ("'" + key + "'") not in boot \
            and (key + ":") not in boot, \
            "«" + key + "» مكتوبٌ حرفيًّا في boot.js — هويّةٌ ثانيةٌ تنحرف عن product-overrides"
    assert "product.web.js" in html, \
        "‏index.html لا يصل product.web.js — الصفحةُ تُقلِع بلا هويّة"

    # (ج) وجهةُ الـwebview: تركُها فارغةً **لا** يخدمها محلّيًّا — المنبعُ يرتدّ إلى
    #     ‏`{{uuid}}.vscode-cdn.net`. أي أنّ الصمتَ هنا يعني شبكةَ مايكروسوفت.
    # ‏`\b…:` لا `in`: أوّلُ صياغةٍ قبلت `_webviewEndpoint:` — أي أنّ تعطيلَ الحقل
    # بحرفٍ واحدٍ كان يمرّ من تحتها. كشفه مُصابُ PF-03 لا القراءة.
    assert re.search(r"\bwebviewEndpoint:", boot), (
        "لا `webviewEndpoint` في boot.js — والمنبعُ يرتدّ إلى vscode-cdn.net، "
        "فمعاينةُ Markdown تُرسل عنوانَ الزائر إلى شبكة المنبع ثمّ ترجع 404")
    assert "webviewContentExternalBaseUrlTemplate" not in boot, \
        "مفتاحان لوجهةٍ واحدة — `webviewEndpoint` يسبقه فيصير الثاني وهمًا"

    # (د) الاسمُ الصحيحُ للخيار: `workspaceTrustEnabled` ليس في الـAPI فيُتجاهَل صامتًا،
    #     والنتيجةُ كانت تتحقّق بالمصادفة لا بالقرار.
    assert "workspaceTrustEnabled:" not in boot, \
        "‏workspaceTrustEnabled ليس في IWorkbenchConstructionOptions — الاسمُ enableWorkspaceTrust"
    # ونفيُ الخطأ لا يُثبِت الصواب: حذفُ المفتاح كلِّه كان يمرّ، والنتيجةُ تعود
    # مصادفةً (`disableWorkspaceTrust = !options.enableWorkspaceTrust`) — وهو بعينه
    # ما يشكو منه التعليقُ في boot.js. فيُطلَب الاسمُ الصحيحُ صراحةً.
    assert re.search(r"\benableWorkspaceTrust:", boot), \
        "لا `enableWorkspaceTrust` في boot.js — القرارُ يتحقّق بالمصادفة لا بالقصد"

    # (هـ) الاستيرادُ ديناميّ: الساكنُ يُقيَّم قبل أن يُنفَّذ سطرٌ من الملفّ، فلا يبلّغ
    #      أحدٌ حين تفشل الحزمةُ نفسُها — وهو أرجحُ عطبِ نشرٍ ثابت.
    assert "await import(" in boot, \
        "استيرادٌ ساكنٌ في boot.js — فشلُ الحزمة يترك الزائرَ أمام شريطٍ يدور إلى الأبد"

    # (و) وشاشةُ الإقلاع لا تُرسَم فوق ورشةٍ تعمل. الشاشةُ inset:0;z-index:9999.
    assert "document.querySelector('.monaco-workbench')" in html, \
        "‏fail() في index.html بلا حارسِ «الورشةُ ظهرت» — شاشةُ فشلٍ تحجب محرِّرًا يعمل"
    # `html` مجرَّدٌ سلفًا في الأعلى — ولا يُجرَّد ثانيةً: تجريدان مختلفان في ملفٍّ
    # واحدٍ يعني أنّ الحارسَ يقيس نصَّين لا نصًّا.
    assert not re.search(r"once:\s*true", html), \
        "‏{ once: true } على مُلتقِط الأخطاء يحرقه على أوّل خطأٍ ثانويّ فيُعمينا عن الحاسم"

    # (ز) وثلاثةُ وعودٍ للمستخدم: لا منعَ تكبير (WCAG 1.4.4)، ولا فكَّ وصلٍ للعربيّة،
    #     ولا صمتَ أمام زائرٍ بلا جافاسكربت.
    # يُقاس **وسمُ viewport نفسُه** لا الملفُّ كلُّه: التعليقُ الذي يشرح لماذا حُذفا
    # يذكرهما بحكم موضوعه، ومنعُه يجعل الحارسَ يعاقب التوثيق.
    vp = re.search(r'<meta\s+name="viewport"[^>]*>', html)
    assert vp, "لا <meta viewport> — الصفحةُ تُعرَض بعرضِ سطحِ مكتبٍ على الهاتف"
    assert "user-scalable" not in vp.group(0) and "maximum-scale" not in vp.group(0), \
        "منعُ التكبير في <meta viewport> — مخالفةُ WCAG 1.4.4 (تغييرُ حجم النصّ)"
    # ويُقاس **كلُّ ما يورَث إلى الاسم** لا قاعدتُه وحدَها: `letter-spacing` على
    # `#mihrab-boot` أو على `body` يبلغ `.name` بالوراثة، فتنفصل الحروفُ كما لو
    # كُتِبت في قاعدته. والمسافةُ قبل `{` ليست مضمونةً كذلك.
    for _sel in (r"#mihrab-boot\s*\.name\s*\{", r"#mihrab-boot\s*\{", r"\bbody\s*\{"):
        for _m in re.finditer(_sel + r"[^}]*", html):
            assert "letter-spacing" not in _m.group(0), (
                "‏letter-spacing يبلغ «محراب» فيفكّ وصلَ حروفها — وهي أوّلُ كلمةٍ "
                "يراها الزائر، وهي العلامةُ نفسُها")
    assert "<noscript>" in html, "لا <noscript> — زائرٌ بلا جافاسكربت يرى مستطيلًا صامتًا"
    # و`aria-busy` على حاوية الإقلاع **تعكس نيّتَها**: تأمر قارئَ الشاشة بكتم
    # التحديثات الحيّة في شجرته، و`#mihrab-hint` بداخلها `aria-live` — فتُكتَم
    # المراحلُ الأربعُ ورسالةُ الفشل معًا. أُضيفت مرّةً بوصفها تحسينًا للوصول.
    assert "aria-busy" not in html, (
        "‏`aria-busy` في صفحة المضيف تكتم `aria-live` بداخلها — تحسينُ وصولٍ "
        "ينقلب صمتًا")

    # (ط) والالتقاطُ في طورِ **الالتقاط**: أخطاءُ الموارد (وسمُ script يرجع 404 أو
    #     نوعَ MIME خاطئًا) لا تصعد إلى `window`. ومستمِعٌ بلا `capture` لا يرى العطبَ
    #     الذي نُقلت آلةُ الحالة إلى الصفحة لأجله — قِيس أنّه لم يكن يراه، فبقي
    #     الزائرُ أمام شريطٍ يدور ١٢٠ ثانيةً على نشرٍ ناقص.
    #
    # ويُقاس **الاستدعاءُ نفسُه** لا جِوارُه: أوّلُ صياغةٍ كانت نافذةَ ١٤٠٠ محرفٍ تنتهي
    # بـ`, true)`. فبإسقاط `true` من مستمِع `error` وإضافةِ أيّ مستمِعٍ آخر بـ`, true)`
    # في المدى يبقى الحارسُ أخضر (قِيس: المسافةُ إلى `unhandledrejection` ٦٧٧ محرفًا)
    # — ونموُّ جسمِ المُعالِج فوق الحدّ يُحمِّره كذبًا. فيُقتطَع الاستدعاءُ بموازنة
    # الأقواس، ويُسأل عن وسيطه الثالث.
    _at = html.find("addEventListener('error'")
    if _at < 0:
        _at = html.find('addEventListener("error"')
    assert _at >= 0, "لا مستمِعَ `error` في index.html إطلاقًا"
    _depth, _end = 0, -1
    for _k in range(html.index("(", _at), len(html)):
        if html[_k] == "(":
            _depth += 1
        elif html[_k] == ")":
            _depth -= 1
            if _depth == 0:
                _end = _k
                break
    assert _end > 0, "استدعاءُ `addEventListener` غيرُ مغلق — بنيةٌ لم تُقرأ"
    _call = html[_at:_end + 1]
    assert re.search(r",\s*true\s*\)\s*$", _call), (
        "مستمِعُ `error` في index.html بلا `capture` — أخطاءُ الموارد لا تصعد إلى "
        "window، فيبقى الزائرُ أمام شريطٍ يدور حتّى المهلة")

    # (ط) [WEB-10] وسومُ التبكير: **الطرفُ الذي يُقرأ من الصفحة وحدها.**
    #     الوجودُ في الشجرة يفحصه `patch_web_host.py --verify` لأنّه وحده يرى
    #     المبنيَّ؛ وما يلي يُقرأ هنا لأنّه خطأٌ في الصفحة نفسِها، ولأنّ فحصَ
    #     البناء لا يجري إلّا في بناءٍ كامل.
    #
    #     و`crossorigin` على تبكير الخطّ **ليست زينةً**: الخطوطُ تُجلَب في وضع
    #     CORS مجهولٍ حتّى من أصلِها، فتبكيرٌ بلا الرّاية لا يطابق طلبَ
    #     `@font-face` **فيُنزَّل الخطُّ مرّتَين**. وهو عطبٌ **يبدو ناجحًا**:
    #     الخطُّ يظهر، والصفحةُ تعمل، والكلفةُ وحدها تضاعفت — أي أنّ التحسينَ
    #     صار ضررًا بلا أثرٍ مرئيّ. وهذا أخبثُ من تبكيرٍ مكسورٍ يُرى.
    _pre = re.findall(
        r'<link\s(?=[^>]*rel="(?:module)?preload")[^>]*\shref="([^"]+)"', html_only)
    assert _pre, (
        "‏لا وسمَ تبكيرٍ في `web/index.html` — والفحصُ يقيس صفرًا. إن أُسقِط "
        "التبكيرُ عمدًا فأسقِط هذا الفحصَ معه بسببٍ مكتوب [WEB-10]")
    for _h in _pre:
        assert "://" not in _h and not _h.startswith("//"), (
            "‏تبكيرٌ إلى أصلٍ خارجيّ: " + _h + " — والصفحةُ تخدم من أصلِها وحده، "
            "وسياسةُ الأمان تحجبه فتدفع رحلةً لا تقبض شيئًا [CSP-01][WEB-10]")
    for _m in re.finditer(r'<link\s[^>]*\sas="font"[^>]*>', html_only):
        assert "crossorigin" in _m.group(0), (
            "‏تبكيرُ خطٍّ بلا `crossorigin` — الخطوطُ تُجلَب في وضع CORS مجهولٍ "
            "حتّى من أصلِها، فالتبكيرُ لا يطابق طلبَ `@font-face` ويُنزَّل الخطُّ "
            "مرّتَين. تحسينٌ يضاعف الكلفةَ ومظهرُه سليم [WEB-10]")

    # (ح) ولوحُ الترحيب: موجودٌ ومعرَّبٌ في هذه الشجرة، و`'none'` كانت تُخفيه فتترك
    #     الزائرَ الأوّلَ أمام فراغٍ لا يشرح شيئًا.
    assert "'workbench.startupEditor': 'none'" not in boot, \
        "‏startupEditor='none' يُخفي لوحَ ترحيبٍ **مبنيًّا ومعرَّبًا** — فراغٌ بلا سبب"


@check("سطحُ النفق مطفأٌ ما دامت القناةُ مُجمَّدة [BR-07]")
def _tunnel_surface_matches_channel_state():
    """‏**لا يُعرَض زرٌّ لم يُقَس أنّه يعمل** — امتدادُ القاعدة التي تحكم البايتات.

    ‏(و-4ب) لا تصدّر عنوانًا لم يُقَس. وبين تلك المعرفةِ والمستخدمِ الذي يقرأ
    «تمكين الوصول إلى النفق البعيد…» في لوحه كانت فجوةٌ: الأوامرُ تُسجَّل حين
    يجتمع `tunnelApplicationConfig` و`tunnelApplicationName`
    (‏`remoteTunnel.contribution.ts:117`)، و`prepare_vscode.sh:124` يضبط الأولى
    **`{}`** — وهي **صادقةٌ في جافاسكربت**، فالشرطُ يمرّ والأوامرُ تظهر.

    وقِيست في المخرَج: `workbench.remoteTunnel.actions.turnOn` حاضرٌ في
    `workbench.desktop.main.js` و`sessions.desktop.main.js`. فالرحلةُ: عربيّةٌ
    نظيفةٌ ⇒ «تعذّر تمكين…» ⇒ سطرٌ إنجليزيٌّ في السجلّ. وجملةُ الفشل تصف
    **مستخدمًا فشل** لا منتَجًا لم يُنشَر، فيُعيد المحاولةَ ويشكّ في شبكته.

    فالسطران يُعادان معًا: `MIHRAB_TUNNEL=yes` في البناء، و`{}` هنا.
    """
    over = _product()
    b = _read(os.path.join(ROOT, "build", "build.sh"))
    frozen = 'MIHRAB_TUNNEL="${MIHRAB_TUNNEL-no}"' in b

    assert "tunnelApplicationConfig" in over, (
        "‏[BR-07] `tunnelApplicationConfig` غائبٌ عن التجاوزات — فيبقى `{}` الذي "
        "يضبطه `prepare_vscode.sh`، وتظهر أوامرُ نفقٍ لا خلفيّةَ لها. والمفتاحُ "
        "يجب أن يُذكَر صراحةً بقيمةٍ تطابق حالةَ القناة.")
    cfg = over["tunnelApplicationConfig"]

    if frozen:
        assert cfg is None, (
            "‏[BR-07] القناةُ مُجمَّدةٌ في `build.sh` (`MIHRAB_TUNNEL` افتراضُها `no`) "
            "و`tunnelApplicationConfig` = " + repr(cfg) + " — فتُسجَّل أوامرُ "
            "النفق ويقرأ المستخدمُ «تعذّر تمكين…» ثمّ `no update url` بالإنجليزيّة. "
            "‏`null` يُرجِع المُساهِمَ مبكّرًا فلا تُسجَّل أصلًا [BR-07]")
    else:
        assert cfg is not None, (
            "‏[BR-07] القناةُ مفعَّلةٌ في `build.sh` و`tunnelApplicationConfig` = null "
            "— فالميزةُ تعمل ولا سبيلَ إليها من الواجهة. أعِد `{}` معها [BR-07]")

    # واسمُ الثنائيّ يبقى في الحالتَين: عليه تقيس بوّابةُ [BR-05].
    assert over.get("tunnelApplicationName"), (
        "‏[BR-07] `tunnelApplicationName` زال — ومنه يُشتقّ اسمُ الثنائيّ، وبوّابةُ "
        "[BR-05] تشترط وجودَ الملفّ (غيابُه يُخفي الفحصَ لا يُرضيه).")


@check("نصوصُنا العربيّةُ لا تأمر بأمرٍ ليس أمرَنا [BR-06]")
def _our_arabic_text_names_our_own_binary():
    """‏رسالةٌ تعلّم المستخدمَ أمرًا **غيرَ موجودٍ على جهازه** — وكتبناها نحن.

    قِيست في `build/mihrab_ar_supplement.json` (وهو **من عندنا**، لا من المنبع):

        «لم يُعثَر على أنفاق تطوير… ابدأ نفقًا بـ'code tunnel' على جهاز آخر.»

    و`code` ليس ثنائيَّنا: ثنائيُّنا `mihrab` و`mihrab-tunnel`. فالمستخدمُ الذي
    يطيع الرسالةَ حرفيًّا يقرأ `command not found` **بالإنجليزيّة** — أي تُنفَق
    ثقتُه مرّتَين: في الفشل، وفي اكتشاف أنّ المنتَجَ لا يعرف اسمَ نفسِه.

    وهو المعيارُ عينُه الذي يطبّقه `publish_server.sh` على البايتات حين يرفض
    أرشيفَ `vscodium-…` («هذا ليس خادمَنا») — مطبَّقًا هناك وغائبًا عن النصّ.
    """
    import json as _json
    sup = os.path.join(ROOT, "build", "mihrab_ar_supplement.json")
    assert os.path.isfile(sup), (
        "‏[BR-06] `build/mihrab_ar_supplement.json` غائب — والفحصُ يقيس صفرًا")
    _d = _json.loads(_read(sup))
    _app = _product()["applicationName"]
    # أسماءُ ثنائيّاتِ المنبع التي قد تتسلّل إلى نصٍّ نكتبه نحن.
    _foreign = ("code tunnel", "code serve-web", "code-server", "codium tunnel",
                "codium serve-web", "code-tunnel")
    _bad = []
    for _k, _v in _d.items():
        if not isinstance(_v, str):
            continue
        for _f in _foreign:
            if _f in _v:
                _bad.append((_f, _v[:80]))
    assert not _bad, (
        "‏[BR-06] نصٌّ عربيٌّ من عندنا يأمر بأمرِ منبعٍ لا وجودَ له على جهاز "
        "المستخدم:\n   "
        + "\n   ".join("«" + f + "» في: " + v for f, v in _bad)
        + "\n   وثنائيُّنا «" + _app + "» — فالمستخدمُ الذي يطيع الرسالةَ يقرأ "
        "`command not found` بالإنجليزيّة، ويكتشف أنّ المنتَجَ لا يعرف اسمَ نفسِه.")


@check("فهرسُ أرشيفٍ يُكتَب ثمّ يُقرأ، ولا يُمرَّر لقارئٍ يخرج مبكِّرًا [PIPE-01]")
def _archive_listing_is_not_piped_to_early_reader():
    """‏حارسٌ يحمرّ **لحظةَ نجاحه** — وقد وقعت هذه مرّتَين في هذا المستودع.

    ‏`grep -q` يخرج عند أوّل تطابقٍ فيغلق الأنبوب، فيموت المُنتِجُ بـSIGPIPE
    (‏141). و`set -o pipefail` يعطي الأنبوبَ حالةَ المُنتِج، فيصير **التطابقُ
    فشلًا**. قِيس على أرشيفٍ سليمٍ بناه البناءُ نفسُه:

        tar tzf … | grep -q "^./bin/mihrab-server"
        PIPESTATUS = 141 0     ⇐ grep طابق · tar قُتِل · والحكمُ «لم يطابق»

    ورسالةُ الفشل حينها تصف الأرشيفَ بأنّه بلا نقطةِ دخولٍ وهي فيه — أي
    تشخيصٌ يقود إلى المكان الخاطئ. ولم يمسكها فحصٌ ساكنٌ ولا قياسٌ يدويّ
    (‏الطرفيّةُ التفاعليّةُ بلا `pipefail`)، بل **بناءٌ كاملٌ بعد أربعين دقيقة**.

    والنطاقُ مُعلَنٌ ولا يُوسَّع بلا قياس: **مُنتِجٌ بطيءٌ طويلُ المخرَج**
    (`tar t`) في أنبوبٍ إلى قارئٍ يخرج مبكِّرًا. أنابيبُ `ss -ltn | grep -q`
    وأمثالُها خارجَه: مخرَجُها يسع مخزنَ الأنبوب فلا يبلغ المُنتِجُ SIGPIPE
    أصلًا. وحارسٌ يوسّع دعواه فوق ما قاس يمنع صوابًا ويفقد ثقةَ قارئه.
    """
    _early = ("grep -q", "grep -m", "head -")
    _scripts = []
    for _d in ("build",):
        for _dp, _dn, _fn in os.walk(os.path.join(ROOT, _d)):
            _dn[:] = [x for x in _dn if x not in (".toolchain", "node_modules")]
            _scripts += [os.path.join(_dp, f) for f in _fn if f.endswith(".sh")]
    assert _scripts, "‏[PIPE-01] لا سكربتَ صَدَفةٍ في build/ — الفحصُ يقيس صفرًا"
    for _rel in sorted(_scripts):
        _txt = _read(_rel)
        if "pipefail" not in _txt:
            continue
        for _i, _line in enumerate(_txt.split("\n"), 1):
            _code = _line.split("#", 1)[0]
            if "tar t" not in _code or "|" not in _code:
                continue
            _rhs = _code.split("|", 1)[1]
            _hit = [w for w in _early if w in _rhs]
            assert not _hit, (
                "‏[PIPE-01] " + os.path.relpath(_rel, ROOT).replace(os.sep, "/")
                + ":" + str(_i) + " يمرّر فهرسَ أرشيفٍ إلى «" + _hit[0] + "» تحت "
                "`pipefail` — فالقارئُ يخرج عند أوّل تطابقٍ ويموت `tar` بـSIGPIPE، "
                "وحالةُ الأنبوب 141: **التطابقُ يصير فشلًا**. اكتب الفهرسَ إلى ملفٍّ "
                "ثمّ اقرأه:\n"
                "     _l=\"$(mktemp)\"; tar tzf \"$X\" > \"$_l\" || …\n"
                "     grep -q … \"$_l\" || …\n"
                "   وهذا أرخصُ كذلك: الفهرسُ يُقرأ مرّةً لا مرّتَين.")


@check("سلسلةُ خادمِ النفق: عنوانٌ واحدٌ وقالبٌ واحد [BR-05]")
def _tunnel_server_chain_is_one_url():
    """‏ثلاثةُ مواضعَ تصف الشيءَ نفسَه، ويكفي حرفٌ ليصير الأمرُ 404 عند المستخدم.

    ‏`mihrab-tunnel` لا يقرأ إعدادًا ولا `product.json`: العنوانُ **مخبوزٌ في
    بايتاته** وقتَ الترجمة. فمن يبنيه (‏`build.sh` و-4ب) ومن يحزم الأثر
    (‏`build.sh` ط-0د1) ومن يرفعه (‏`publish_server.sh`) يجب أن يتّفقوا حرفيًّا.
    واختلافُهم **لا يُسقِط بناءً ولا يُحمِّر فحصًا**: يُنشَر كلُّ شيءٍ بنجاح، ثمّ
    يُخفِق النفقُ على جهازٍ لا نراه برسالةٍ لا تدلّ على السبب.

    وهذا **بالضبط** ما وقع مرّةً: صُحِّح المضيفُ وبقي اسمُ الأثر `vscodium`،
    فصار العنوانُ صحيحَ المضيف خاطئَ الأثر — يبدو مُصلَحًا في القراءة ويردّ 404.
    """
    b = _read(os.path.join(ROOT, "build", "build.sh"))
    pub = os.path.join(ROOT, "build", "publish_server.sh")
    assert os.path.isfile(pub), (
        "‏`build/publish_server.sh` غائب — والبناءُ يُخرِج أثرَ خادمٍ لا ناشرَ له، "
        "فتعود وجهةُ النفق وعدًا بلا خلفيّة [BR-05]")
    p = _read(pub)

    # (أ) القاعدةُ نفسُها في الموضعَين: افتراضُ كلٍّ منهما مفتاحُ urls.json نفسُه، لا حرفيّان
    #     يتطابقان اليومَ ويفترقان يومَ يُعدَّل أحدُهما [URL-04].
    _lits = re.findall(r'MIHRAB_SERVER_BASE[:-]?-(https?://[^"}\s]+)', b + "\n" + p)
    assert not _lits, (
        "‏قاعدةُ خادمِ النفق مكتوبةٌ حرفيًّا: " + repr(sorted(set(_lits))) +
        " — تُقرأ من urls.json (‏`url_get tunnel_server`) [BR-05]")

    def _base_key(text, who):
        # التعبيرُ كاملًا بين علامتَي التنصيص: لاحقةٌ بعده (‏`…}s"`) تُفرِّق الطرفين والمفتاحُ واحد.
        m = re.search(r'^([A-Za-z_]\w*)="\$\{MIHRAB_SERVER_BASE-\$\{?([A-Za-z_]\w*)\}?\}"\s*$', text, re.M)
        assert m, "‏" + who + ": افتراضُ MIHRAB_SERVER_BASE ليس `X=\"${MIHRAB_SERVER_BASE-$متغيّر}\"` [BR-05]"
        k = re.search(r'^' + m.group(2) + r'="\$\(url_get ([a-z_]+)\)" \|\| exit 1$', text, re.M)
        assert k, "‏" + who + ": ‏`" + m.group(2) + "` لا يُقرأ بـ`url_get` [BR-05]"
        # والمتغيّران لا يُعاد إسنادُهما: إسنادٌ ثانٍ (‏`${_DEF%server}servers`، و`+=`، و`printf -v`،
        # و`read`) يُبقي المفتاحَ ويغيّر القيمة. فلا تُعدّ صيغُ الإسناد بل كلُّ ظهور: الوسيطُ يظهر في
        # سطرَين لا غير — قراءتُه وتعبيرُ الافتراض.
        code = [ln for ln in text.splitlines() if not ln.lstrip().startswith("#")]
        n = sum(1 for ln in code if re.search(r"\b" + m.group(2) + r"\b", ln))
        assert n == 2, "‏" + who + ": ‏`" + m.group(2) + "` يُعاد إسنادُه أو يُستعمل خارج سطرَيه (" + str(n) + " أسطر) [BR-05]"
        # والهدفُ يُستعمل كثيرًا، فيُمنَع أن يكون هدفَ إسنادٍ ثانٍ بأيّ صيغة.
        v = m.group(1)
        targets = [ln for ln in code if re.search(
            r"(?:^|[\s;&|(])(?:(?:export|local|readonly|declare|typeset)(?:\s+-\w+)*\s+)?" + v + r"\+?="
            r"|\bprintf\s+-v\s+" + v + r"\b|\bread\b[^\n;|&]*\b" + v + r"\b|\bunset\s+" + v + r"\b"
            r"|\bmapfile\b[^\n;|&]*\b" + v + r"\b", ln)]
        assert len(targets) == 1, "‏" + who + ": ‏`" + v + "` يُعاد إسنادُه: " + " · ".join(t.strip() for t in targets) + " [BR-05]"
        return k.group(1)
    _keys = {"build.sh": _base_key(b, "build.sh"), "publish_server.sh": _base_key(p, "publish_server.sh")}
    assert set(_keys.values()) == {"tunnel_server"}, (
        "‏قاعدةُ خادمِ النفق تختلف بين مواضعها: " + repr(_keys) +
        " — والعنوانُ مخبوزٌ في الثنائيّ، فالاختلافُ يُنشَر بنجاحٍ ويُخفِق عند "
        "المستخدم وحدَه [BR-05]")

    # (ب) والتحزيمُ يشتقّ الاسمَ ولا يكتبه: قِيس عطبٌ كتب `vscodium` حرفيًّا.
    assert 'require(process.argv[1]).applicationName' in b, (
        "‏اسمُ الأثر لا يُشتقّ من `product.json` في `build.sh` — وكتابتُه بيدٍ هي "
        "العطبُ الذي وقع فعلًا: مضيفٌ صحيحٌ وأثرٌ باسم المنبع [BR-05]")
    assert "-reh-web-" in b and "-reh-web-" in p, (
        "‏قالبُ اسم الأثر غائبٌ عن أحد الطرفَين — والقالبُ ليس اصطلاحًا عندنا بل "
        "ما يبنيه `update_service.rs` حرفيًّا [BR-05]")

    # (ج) **والوجهةُ لا تُصدَّر إلّا بعد قياسٍ حيّ.** أخطرُ انحدارٍ هنا أن يصير
    #     التصديرُ غيرَ مشروطٍ «لتبسيط السكربت» — فيعود ما أُغلِق: عنوانٌ مخبوزٌ
    #     بلا أثرٍ خلفه، يبدو مُصلَحًا ويردّ 404.
    _blk = b[b.find("(و-4ب)"):b.find("بدء dev/build.sh")]
    assert _blk, "‏كتلةُ (و-4ب) غائبةٌ عن build.sh — لا موضعَ يُقاس فيه العنوان [BR-05]"
    assert "_MAN_CODE" in _blk and "http_code" in _blk, (
        "‏(و-4ب) تصدّر وجهةً بلا قياسٍ حيّ (لا جلبَ مانيفستٍ ولا رمزَ حالةٍ للأثر) — "
        "وهذا عينُ ما أُغلِق: وعدٌ بلا خلفيّة [BR-05]")
    for _v in ("VSCODE_CLI_DOWNLOAD_ENDPOINT", "VSCODE_CLI_UPDATE_ENDPOINT"):
        assert _blk.count("export " + _v) == 1, (
            "‏" + _v + " يُصدَّر " + str(_blk.count("export " + _v)) + " مرّةً في "
            "(و-4ب) — والمنتظَر مرّةً واحدةً داخل فرع «قِيس أنّه يخدم» [BR-05]")

    # (د) **والوجهةُ الموروثةُ تُنزَع، ولا يُكتفى بألّا تُصدَّر.**
    #     `build_cli.sh` مُرقَّعٌ ليصدّر `${VAR:-}` **الموروثةَ من البيئة**. فمن
    #     ضبطها في CI أو في صَدَفته خبزها في الثنائيّ بينما السجلُّ يقول «لا
    #     تُخبَز وجهةُ النفق» — أي أنّ الكتلةَ المكتوبةَ لإغلاق التسريب كانت
    #     تتركه مفتوحًا من الباب الذي سمّته بنفسها.
    assert "unset VSCODE_CLI_DOWNLOAD_ENDPOINT" in _blk, (
        "‏(و-4ب) لا تنزع وجهةَ التنزيل الموروثةَ من البيئة — و`build_cli.sh` يصدّر "
        "ما يجده. فالسجلُّ يقول «لا تُخبَز» والثنائيُّ يحمل عنوانَ من شغّل البناء [BR-05]")

    # (هـ) **والمسارُ يُشتقّ من الشجرة المُرقَّعة لا يُكتَب بيد.**
    #     رقعةُ ويندوز `41-cli-fix-update-url.patch` تُقحِم `user/` في مسار
    #     المانيفست. ومسارٌ مكتوبٌ بيدٍ من رقعة REH وحدَها يقيس عنوانًا **لا
    #     يطلبه العميلُ على منصّتنا الأولى**: يُرفَع الأثرُ، ويقيس البناءُ عنوانًا
    #     يخدم، ويخبز وجهةً يردّ عليها الخادمُ 404 عند المستخدم وحدَه.
    assert "cli_url_shape.py" in _blk and "cli_url_shape.py" in p, (
        "‏مسارُ المانيفست لا يُشتقّ من `update_service.rs` في أحد الطرفَين — "
        "و`patches/windows/41-cli-fix-update-url.patch` تغيّره. عنوانٌ صحيحُ الشكل "
        "خاطئُ المسار يُنشَر بنجاحٍ ويُخفِق عند المستخدم وحدَه [BR-05]")
    for _lit in ("/latest.json", "stable/win32"):
        assert _lit not in p.replace("`", ""), (
            "‏`publish_server.sh` يكتب «" + _lit + "» حرفيًّا — والمسارُ يُشتقّ [BR-05]")

    # (و) **والبوّابةُ تقيس الحالتَين، ومضيفَنا لا `releases/download` وحدَه.**
    assert '${_CLI_ENDPOINT:-}' in b, (
        "‏بوّابةُ الثنائيّ لا تقرأ نتيجةَ (و-4ب) — فهي إمّا تمنع وجهةً صحيحةً وإمّا "
        "تُجيز غيابَ ما صُدِّر. حارسٌ يشهد لنيّةٍ لا لأثر [BR-05]")
    assert '"$MIHRAB_SERVER_BASE"' in b[b.find("_TUNNEL"):], (
        "‏الفرعُ السالبُ في البوّابة يفحص `releases/download` وحدَه — وتعليقُه يقول "
        "«ولا مضيفُنا». حارسٌ يدّعي في نصّه ما لا يفعله في شرطه [BR-05]")

    # (ز) **والسلسلةُ مُجمَّدةٌ افتراضًا — قرارٌ ملكيٌّ لا هندسيّ.**
    #     تفعيلُها لا رجعةَ فيه: العنوانُ يُخبَز في البايتات ولا مستودعَ نُسَخٍ
    #     للـCLI، فكلُّ ثنائيٍّ يُشحَن بعده يشير إلى ذلك المضيف أبدًا.
    assert 'MIHRAB_TUNNEL="${MIHRAB_TUNNEL-no}"' in b, (
        "‏سلسلةُ النفق لم تعد مُجمَّدةً افتراضًا — والتفعيلُ قرارٌ ملكيٌّ لا يُتّخذ "
        "بتعديل سطرٍ: 132 م.ب لكلّ بناء، واستضافةٌ بلا سياسةِ استبقاء، وقناةُ "
        "توزيعٍ ثانيةٌ غيرُ موصوفةٍ في سياسة التوقيع [BR-05]")


# ‏محلِّلُ عمق الكتل في bash يقرأ به L0-7 أيضًا، ويقيسه test_sh_blocks.py، فيسكن مساعدًا [TST-04].
from lint_checks._sh import _sh_blank, _sh_block_depths, _sh_block_info  # noqa: E402


@check("مرقِّعُ مصدرِ vscode يُطبَّق بعد الـreset [SRC-01]")
def _vscode_source_patchers_survive_reset():
    """‏[SRC-01] رُقعةٌ تُطبَّق قبل `dev/build.sh` تُمحى ولا يُقال.

    ‏`dev/build.sh` يُجري `git add . ; git reset --hard` داخل شجرة vscode، فكلُّ
    تعديلٍ على `src/**` أو `extensions/**` سبقه **يزول**. ولهذا يُطبِّق المنفِّذُ (‏patches/apply.py)
    الطبقةَ الثالثة من كتلة الحقن داخل `build.sh` المنبع **بعد** `cd vscode`.

    والعطبُ صامتٌ مضاعَف: المرقِّعُ يُنادى مبكّرًا، ويجد الملفَّ مُرقَّعًا من تجربةٍ
    يدويّةٍ سابقة، فيطبع «مُرقَّعٌ سلفًا» — **شهادةُ نجاحٍ لملفٍّ يُمحى بعد سطور**.
    وقع فعلًا في `patch_esbuild_fileurl.py`: السجلُّ يقول «مُرقَّعٌ سلفًا» في السطر 18،
    والملفُّ غيرُ مُرقَّعٍ في السطر 22، وسقط بناءُ الويب بالعطب نفسِه بعد 6.7 دقيقة.

    فالقاعدةُ بنيويّة: من كانت `FILES` له في شجرة vscode فطريقُه صفٌّ في APPLY_STEPS، ولا يُنادى من
    `build.sh` مباشرةً. ونداءُ المنفِّذ في القالب على عمقِ الصفر وفشلُه قاتل.
    """
    build_sh = _read(os.path.join(BUILD, "build.sh"))
    # وأهدافُ مرقِّعات «الملفّ المفرد» من المانيفست: لا `FILES` لها، فكانت كلُّها خارجَ هذا
    # الفحص — ومسارُها في شجرة vscode كلِّها لا في `src/` وحدها: `git reset --hard` يمحو `build/` و`cli/` كذلك.
    manifest_targets = {n: list(t) for n, m, t in M.PATCHERS if m == "file"}
    in_tree = ("src/", "extensions/", "build/", "cli/")
    steps = {p.rsplit("/", 1)[-1]: arg for k, p, arg in M.APPLY_STEPS if k == "patcher"}

    # والعمقُ في الكتل: سطرٌ داخلَ `if false; then … fi` أو دالّةٍ لا تُنادى نصُّه سليمٌ وأثرُه غائب
    # (قِيس: كان يمرّ أخضر). وشاهدُ المحلِّل أن ينتهيَ النصّان على صفرٍ لا يهبطان تحته.
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location("_src01_pbe", os.path.join(BUILD, "patch_bundle_extensions.py"))
    _pbe = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_pbe)
    for label, text in (("build.sh", build_sh), ("قالبُ الحقن INJECT", _pbe.INJECT)):
        end, _d, neg = _sh_block_depths(text)
        assert end == 0 and neg is None, (
            "‏[SRC-01] محلِّلُ الكتل أعمى على " + label + ": ينتهي على عمق " + str(end)
            + (" ويهبط تحت الصفر في السطر " + str(neg) if neg else "")
            + " — كتلُه غيرُ متوازنةٍ عنده، فلا يُقاس موضعُ نداء المنفِّذ.")
    inj_lines = _pbe.INJECT.split("\n")
    inj_depths = _sh_block_depths(_pbe.INJECT)[1]
    inj_seen = _sh_blank(_pbe.INJECT).split("\n")
    call = [i for i, l in enumerate(inj_lines)
            if re.match(r'^\s*"\$\{_MIHRAB_PY\}" "\$\{MIHRAB_ROOT\}/patches/apply\.py" --mode build --tree \. '
                        r'\|\| \{[^\n}]*exit 1; \}$', l)]
    assert len(call) == 1, (
        "‏[SRC-01] لا نداءَ واحدًا للمنفِّذ في قالب الحقن بصيغة "
        "`\"${_MIHRAB_PY}\" \"${MIHRAB_ROOT}/patches/apply.py\" --mode build --tree . || { …; exit 1; }` — "
        "نداءٌ يُبلَع فشلُه أو غائبٌ يترك الشجرةَ بلا ترقيع.")
    assert "|| {" in inj_seen[call[0]] and inj_depths[call[0]] == 0, (
        "‏[SRC-01] نداءُ المنفِّذ في القالب داخلَ كتلة (عمقُه " + str(inj_depths[call[0]]) + ") أو يراه المحلِّلُ "
        "نصًّا مقتبسًا — `if false` حولَه يُبقي النصَّ ويُغيِّب الترقيع.")

    wired = 0
    for name in sorted(os.listdir(BUILD)):
        if not (name.startswith("patch_") and name.endswith(".py")):
            continue
        # مرقِّعاتُ البناء ترقّع سكربتاتِ VSCodium أو المخرَج لا شجرةَ vscode. والفاصلُ تصنيفُ المانيفست لا
        # بادئةُ المسار: ‏`build/` اسمٌ لمجلّدين (‏`vscode/build` و`build/` في VSCodium نفسِه).
        if name in M.BUILD_PATCHERS:
            continue
        import importlib.util
        spec = importlib.util.spec_from_file_location("_src_" + name[:-3],
                                                      os.path.join(BUILD, name))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        files = getattr(mod, "FILES", None) or ()
        if isinstance(files, str):
            files = (files,)
        # ‏`FILES` في مرقِّعات الجداول ثلاثيّاتُ (مسار، وسم، تعديلات) لا مسارات.
        files = [f if isinstance(f, str) else f[0] for f in files
                 if isinstance(f, str) or (isinstance(f, (tuple, list)) and f)]
        targets = [f for f in files + manifest_targets.get(name, [])
                   if isinstance(f, str) and f.startswith(in_tree)]
        if not targets:
            continue
        wired += 1
        # ‏(أ) خطوةٌ في الخطّة — يطبّقها المنفِّذ بعد الـreset — بوسيطها: هدفُ المانيفست لمرقِّع الملفّ المفرد
        # (‏L1 يقيس ملفًّا والبناءُ يرقّع غيرَه إن افترقا)، و`.` لمن يرقّع قائمته FILES من جذر الشجرة.
        assert name in steps, (
            "‏[SRC-01] " + name + " يعدّل شجرةَ vscode (" + targets[0] + ") وليس خطوةً في APPLY_STEPS — "
            "لا يطبّقه أحدٌ بعد `git reset --hard`. أضِف صفَّه (patches/README.md «أضفتَ مرقِّعًا؟»).")
        if name in manifest_targets:
            assert (steps[name] or "").split() == manifest_targets[name], (
                "‏[SRC-01] " + name + " وسيطُه في APPLY_STEPS «" + str(steps[name]) + "» والمانيفستُ يقول «"
                + " ".join(manifest_targets[name]) + "» — L1 يقيس ملفًّا والبناءُ يرقّع غيرَه.")
        # ‏(ب) ولا يُنادى مباشرةً من build.sh: النداءُ المبكّر يطبع نجاحًا ثمّ يُمحى أثرُه.
        for i, line in enumerate(build_sh.splitlines(), 1):
            code = line.split("#", 1)[0]
            assert "build/" + name not in code, (
                "‏[SRC-01] " + name + " يُذكَر في شيفرة build.sh:" + str(i)
                + " — وهو يعدّل شجرةَ vscode، فنداؤه هنا يُمحى أثرُه بـ`git reset --hard` في "
                "`dev/build.sh` **بعد أن يطبع نجاحَه**، ونسخُه طريقٌ ثانٍ لا يقرؤه أحد. يطبّقه المنفِّذ من صفّه.")

    # والغرضُ ألّا يمرّ الفحصُ وهو يقيس صفرًا: كلُّ مرقِّعِ ملفٍّ مفردٍ في المانيفست يُقاس هنا
    # حتمًا (أهدافُه في شجرة vscode)، فأقلُّ من عددها يعني أنّ أحدَها سقط من الحلقة.
    assert wired >= len(manifest_targets), (
        "‏[SRC-01] لم يُقَس إلّا " + str(wired) + " مرقِّعًا لشجرة vscode، والمانيفستُ وحده فيه "
        + str(len(manifest_targets)) + " — الفحصُ أعمى.")


@check("رابطُ التنزيل واحدٌ في كلّ مواضعه [UX-02]")
def _download_url_single_value():
    """‏[UX-02] رابطُ التنزيل في ثلاثة مواضعَ لا يستورد أحدُها الآخر: مدخلا امتداد الترحيب
    (المكتب والمتصفّح، يُحزَم كلٌّ منهما وحدَه) وهويّةُ المنتَج. كان مكتوبًا حرفيًّا في كلٍّ منها
    ويُحرَس تطابقُ القيم؛ وصار مصدرُه واحدًا (‏`download_page` في `urls.json`) [URL-02]، فيُحرَس
    أنّ كلَّ موضعٍ **يقرأ** المصدرَ لا يكتب قيمةً تنجرف عنه يومَ يتغيّر النطاق.
    """
    import re as _re
    # ⚠️ **ويُقاس كلُّ موضعٍ يحمل العنوان.** حارسٌ يمنح طمأنينةً أوسعَ ممّا يقيس أسوأُ من
    #    غيابه، لأنّه يُقنع القارئَ بأنّ الفئةَ مغلقة. والغيابُ عطبٌ كالاختلاف: حذفُ الثابت
    #    أو إعادةُ تسميته أثناء إعادة صياغةٍ هو الفرعُ الأرجح.
    _from_urls = r'const URLS = require\("\./data/urls\.json"\);[\s\S]*?' \
                 r'const DOWNLOAD_URL = URLS\.download_page;'
    _url_sites = [
        ("extensions/mihrab-welcome/extension.web.js", _from_urls),
        ("extensions/mihrab-welcome/extension.js", _from_urls),
        ("product-overrides/product.json", r'"downloadUrl"\s*:\s*"@@download_page@@"'),
    ]
    for rel, pat in _url_sites:
        f = os.path.join(ROOT, *rel.split("/"))
        assert os.path.isfile(f), (
            "‏[UX-02] موضعُ رابطِ تنزيلٍ زال: " + rel + " — إن كان الحذفُ مقصودًا "
            "فأزِله من `_url_sites` بسببٍ مكتوب، وإلّا فالفحصُ صار يقيس أقلَّ ممّا يدّعي.")
        assert _re.search(pat, _read(f)), (
            "‏[UX-02] رابطُ التنزيل في " + rel + " لا يُقرأ من `download_page` في urls.json "
            "— قيمةٌ مكتوبةٌ هنا تنجرف عن البقيّة يومَ يتغيّر العنوان، أو زال المخرجُ الذي نعرضه.")
    # وكلُّ مفتاحٍ يقرؤه الامتدادُ موجود: ‏`URLS.release_manifest` يصير `undefined` صامتًا، و
    # ‏`fetch(undefined)` يُخفق داخل `try` فلا يرى أحدٌ شيئًا.
    keys = set()
    for rel in ("extensions/mihrab-welcome/extension.js", "extensions/mihrab-welcome/extension.web.js"):
        keys |= set(_re.findall(r"\bURLS\.([A-Za-z_]+)", _read(os.path.join(ROOT, *rel.split("/")))))
    unknown = sorted(keys - set(_urls_mod().load()))
    assert keys and not unknown, (
        "‏[UX-02] امتدادُ الترحيب يقرأ مفاتيحَ ليست في urls.json: " + " · ".join(unknown))
    # والمصدرُ نفسُه يصل الامتدادَ: ‏`data/urls.json` يكتبه البناءُ ونسخةُ التطوير.
    for rel, needle in (("build/build.sh", 'urls.py" write-ext "$STAGE_EXT/mihrab-welcome"'),
                        ("build/dev_sync.py", "urls.ext_data()")):
        assert needle in _read(os.path.join(ROOT, *rel.split("/"))), (
            "‏[UX-02] " + rel + " لا يكتب `data/urls.json` لامتداد الترحيب — فيسقط `require` "
            "ويسقط الامتدادُ كلُّه عند التفعيل.")


@check("مِرساةٌ لا تبتلع نهايةَ السطر [CRLF-02]")
def _patcher_anchors_do_not_eat_cr():
    """‏[CRLF-02] مِرساةٌ تستهلك نهايةَ السطر تُنتج ملفًّا مختلطَ النهايات.

    ‏`\\r?$` في مِرساةٍ تُستعمَل للاستبدال **يبتلع محرفَ الإرجاع**، والبديلُ لا
    يُعيده — فيخرج سطرٌ بـLF في ملفٍّ كلُّه CRLF. ولا يُسقِط بناءً ولا يُحمِّر نحوًا:
    يتعثّر فيه git والمحرِّراتُ لاحقًا، ويُنسَب العطبُ إلى غير سببه.

    ووقع مرّتين: في `patch_cli_endpoints.py` وهو يُكتَب، وفي `patch_dev_build_env.py`
    قبله — **وتعليقُ الأخير كان يدّعي أنّ L1 يجرّبه على النهايتَين**. وهو ادّعاءٌ
    كاذب: المرقِّعُ في `BUILD_PATCHERS` وL1 يتخطّاها بحكم تعريفه (لا مصدرَ منبعٍ
    نظيفًا لها). أي أنّ الفئةَ التي صار لها اسمٌ وحارسٌ [CRLF-01] بقيت بلا تغطيةٍ
    في نصفِ المرقِّعات، والتعليقُ سدَّ مكانَ الحارس.

    والقاعدةُ صياغةٌ لا اجتهاد: نهايةُ السطر تُرى ولا تُؤخَذ — `(?=\\r?$)`.
    """
    bad = []
    for name in sorted(os.listdir(BUILD)):
        if not (name.startswith("patch_") and name.endswith(".py")):
            continue
        for i, raw in enumerate(_read(os.path.join(BUILD, name)).splitlines(), 1):
            # ‏**التعليقُ ليس شيفرة.** أوّلُ صياغةٍ قرأت السطرَ خامًا فحمّرت نفسَها على
            # التعليق الذي يشرح القاعدة — وهو الفخُّ الذي وقع فيه [WEB-06] حرفيًّا.
            # و`_code` وحدَها لا تكفي هنا: مبنيّةٌ لتجريد تعليقات JS لا `#` بايثون.
            line = raw.split("#", 1)[0]
            if "r?$" not in line:
                continue
            # النظرةُ الأماميّةُ هي الصيغةُ المقبولة، وهي الوحيدة.
            if "(?=" in line and line.index("(?=") < line.index("r?$"):
                continue
            bad.append(name + ":" + str(i) + "  " + line.strip()[:80])
    assert not bad, (
        "‏[CRLF-02] مِرساةٌ تستهلك نهايةَ السطر — تبتلع محرفَ الإرجاع ولا تُعيده، "
        "فيخرج الملفُّ مختلطَ النهايات:\n   " + "\n   ".join(bad)
        + "\n   اجعلها نظرةً أماميّةً: (?=\\r?$)")


@check("مراجعُ المستودع كلُّها على المنظّمة الحاليّة [ORG-01]")
def _repo_references_are_current():
    """مراجعُ المستودع نُقلت آليًّا عبر الشجرة — ولا شيءَ يمنع بقاءَ واحد.

    ‏**ولا عددَ مكتوبًا هنا عمدًا.** كُتب أوّلًا «أربعةٌ وثلاثون مرجعًا في سبعةَ عشرَ
    ملفًّا»، فانحرف بعد ثلاثة إيداعاتٍ بلا أن يحمرّ شيء: رقمٌ في نثرٍ لا يحرسه
    حارسٌ يكذب في صمت. والعددُ المقيسُ هو `seen_new` أدناه، وحدُّه الأدنى مرسًى
    حقيقيّ.

    والمراجعُ ليست روابطَ توثيقٍ فقط: أربعةٌ منها في `product-overrides/product.json`
    تصل المستخدمَ في «أبلغ عن مشكلة» و«الترخيص»، واثنان في بيانات ملفّات ويندوز
    التي **تُطبَع في ثنائيّاتٍ موقَّعة**. ومرجعٌ بائتٌ واحدٌ يعمل اليومَ (‏GitHub
    يحوّل بعد النقل) ويسقط يومَ يُعاد استعمالُ الاسم القديم لشيءٍ آخر.

    والفحصُ يقيس **الشجرةَ المتعقَّبة** لا القرصَ: السجلّاتُ ومخرَجاتُ البناء تحوي
    نسخًا قديمةً بحكم كونها لقطاتٍ لما مضى.
    """
    import subprocess
    _repo = _urls_mod().load()["repo"]
    _canon = re.fullmatch(r"https://github\.com/([A-Za-z0-9_.-]+)/mihrab", _repo)
    assert _canon, "‏`repo` في urls.json ليس `https://github.com/<منظّمة>/mihrab`: " + _repo
    ORG = _canon.group(1)
    NEW = ORG + "/mihrab"
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=ROOT,
                             capture_output=True, timeout=60)
    except (OSError, subprocess.SubprocessError) as e:
        raise AssertionError(f"تعذّر سردُ الملفّات المتعقَّبة: {e}")
    assert out.returncode == 0, "‏git ls-files فشل — لا يمكن قياسُ الشجرة المتعقَّبة"
    tracked = [n.decode("utf-8") for n in out.stdout.split(b"\0") if n]
    assert tracked, "لا ملفّاتٍ متعقَّبة — الحارسُ يقيس الهواء"

    # **سجلُّ المُصابات مستثنًى ببادئته** (‏`_in_mutants`): هو بحكم وظيفته مخزنُ أعطابٍ مقصودة —
    # مُصابُ `org-reference-foreign` يحمل منظّمةً غريبةً عمدًا كي يُزرَع. ومسحُه يجعل
    # الحارسَ يبلّغ عن الأداة التي تحرسه. (أُوقِع فعلًا: احمرّ على شجرةٍ سليمةٍ
    # فأسقط ثمانيةَ مُصاباتٍ أخرى معه.)

    # ── ومنظّمةٌ **ثالثة** لا تمرّ ──
    # الفحصُ كان يعرف اسمين: السابقَ فيحمرّ عليه، والحاليَّ فيعدّه. ومرجعٌ إلى
    # منظّمةٍ ثالثةٍ — خطأُ طباعة، أو اسمٌ جُرِّب ثمّ تُرك — لا هو القديمُ ولا
    # الجديد، فكان يمرّ أخضر. قِيس فعلًا: مرجعٌ كاملٌ إلى `mihrab-org` (منظّمةٌ
    # **غيرُ مسجَّلةٍ** على GitHub، أي اسمٌ يستطيع أيُّ أحدٍ تسجيلَه) عاش في
    # تعليقٍ والحارسُ أخضر. فيُقاس **كلُّ** مرجعٍ على شكل «github.com/‹منظّمة›/mihrab»
    # و«‹منظّمة›.github.io/mihrab»، والمنظّمةُ المعتمَدةُ **تُقرأ من `repo` في urls.json
    # لا تُكتَب هنا** [URL-01]. وما يصل المستخدمَ في «أبلغ عن مشكلة» يُقاس مُصيَّرًا تحتها.
    _issue = _product().get("reportIssueUrl", "")
    assert _issue.startswith(_repo + "/"), (
        f"‏`reportIssueUrl` المُصيَّرُ ليس تحت `repo` من urls.json: {_issue}")
    _org_pats = (
        re.compile(r"github\.com/([A-Za-z0-9_.-]+)/mihrab(?![A-Za-z0-9_-])"),
        re.compile(r"(?<![A-Za-z0-9_.-])([A-Za-z0-9-]+)\.github\.io/mihrab(?![A-Za-z0-9_-])"),
    )
    foreign = []

    seen_new = 0
    for rel in tracked:
        if _in_mutants(rel):
            continue
        f = os.path.join(ROOT, rel.replace("/", os.sep))
        if not os.path.isfile(f):
            continue
        try:
            text = _read(f)
        except (UnicodeDecodeError, OSError):
            continue  # ثنائيّ
        seen_new += text.count(NEW)
        for _pat in _org_pats:
            for i, line in enumerate(text.splitlines(), 1):
                for _m in _pat.finditer(line):
                    if _m.group(1) != ORG:
                        foreign.append(f"{rel}:{i} ← {_m.group(1)}")

    assert not foreign, (
        "مرجعٌ إلى المستودع على منظّمةٍ **ليست** منظّمتَه (" + ORG + "):\n       "
        + "\n       ".join(foreign[:20])
        + "\n       اسمٌ غيرُ مسجَّلٍ يستطيع أيُّ أحدٍ تسجيلَه ثمّ رفعَ أرشيفٍ بالاسم "
        "المتوقَّع. بدِّله إلى " + NEW + " أو اكتبه مقطوعًا إن كان مثالًا.")
    # تفعيلٌ موجب: لو زالت المراجعُ كلُّها لمرّ الفحصُ أخضرَ بلا معنى. والمراجعُ الحرفيّةُ
    # قلّت إلى ما يعدّه [URL-01] (المصدرُ نفسُه، وسجلٌّ، ومرآة): ثلاثةٌ حدٌّ أدنى.
    assert seen_new >= 3, (
        f"لم يُرَ إلّا {seen_new} مرجعًا لـ{NEW} — إمّا أنّ الاسمَ تغيّر (فيُحدَّث "
        f"الحارس) أو أنّ المراجعَ زالت. لا يُترَك أخضرَ فارغًا.")



@check("فجوةُ المسرد مع حزمة اللغة مقيسةٌ ولا تتّسع [GLS-02]")
def _glossary_gap_with_langpack_measured():
    """المسردُ يمنع كلماتٍ تعرضها الشاشةُ — والحارسُ السابقُ يستثني الحزمةَ صراحةً.

    ‏`glossary.json` يقول في ديباجته إنّ التوثيقَ **يجب** أن يطابق `language-pack-ar`
    حرفًا بحرف، ثمّ يمنع «الإضافة» و«التصحيح» و«التحكّم بالمصدر» — وهي بالضبط ما
    تعرضه الحزمةُ المورَّدة من مايكروسوفت (‏«الإضافات» مئاتِ المرّات). فالتوثيقُ
    يقول «الامتداد» والشاشةُ تقول «الإضافة»، وهو ما وصفه المسردُ نفسُه بأنّه أسوأُ
    من توثيقٍ إنجليزيّ. و[VA-06] يستثني الحزمةَ عمدًا («مورَّدةٌ لا نملك صياغتَها»)،
    فبقي التعارضُ **غيرَ مقيس** — لا أخضرَ ولا أحمر — حتّى قرأه الكاتبُ التقنيّ.

    وقرارُ حلّه قرارُ منتج (توسيعُ الملحق `mihrab_ar_supplement.json` ليغطّي الحزمة،
    أو تبديلُ المسرد إلى ألفاظها). وما يملكه الحارسُ حتّى يُتَّخذ: **أن يُقاس ولا
    يتّسع** — عدُّ كلّ لفظٍ ممنوعٍ في الحزمة (كلماتٍ كاملةً) مقابلَ خطٍّ أساسٍ مثبَّتٍ
    هنا؛ فترقيةُ حزمةٍ تزيده تحمرّ، وملحقٌ يُنقِصه يُحدِّث الخطَّ نزولًا.
    """
    pack_path = os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json")
    if not os.path.isfile(pack_path):
        return
    pack = _read(pack_path)
    gpath = os.path.join(ROOT, "site", "data", "glossary.json")
    terms = json.load(open(gpath, encoding="utf-8")).get("terms", [])
    assert terms, "المسرَدُ فارغ — عمِيَ الحارس [GLS-02]"
    # الخطُّ الأساس: ما تعرضه الحزمةُ اليومَ من الألفاظ الممنوعة. يُحدَّث نزولًا فقط.
    BASELINE = {
            "التفضيلات": 10,
            "الخيارات": 29,
            "بيئة العمل": 8,
            "الإضافة": 785,
            "الملحق": 75,
            "التصحيح": 232
    }
    # **التصريفُ لا الكلمةُ الكاملة**: العدُّ الأوّل رأى «الإضافة» ‎468‎ وأغفل «الإضافات»
    # ‎318‎ التي تذكرها ديباجةُ الحارس نفسِه — أي ‎37–58%‎ من الفجوة (قياسُ المحلّل).
    # فيُقبَل حرفُ عطفٍ/جرٍّ سابق، و«ال»، وجمعٌ وضمائرُ لاحقة.
    def _infl(w):
        stem = w[2:] if w.startswith("ال") else w
        # «ال» تُشترَط إن كانت في اللفظ: بلا شرطها يُعدّ «إضافة» بمعنى add (‏~‎800‎ سلسلة)
        # فيتضخّم الرقمُ بما ليس مصطلحًا. و«بالإضافة إلى» (‏9) تبقى إيجابًا كاذبًا معلومًا.
        pre = r"(?<![\w؀-ۿ])[وفبلك]?" + (r"ال" if w.startswith("ال") else r"(?:ال)?")
        post = r"(?![\w\u0600-\u06FF])"
        if " " in stem:
            return pre + re.escape(stem) + post
        if stem.endswith("ة"):
            return pre + re.escape(stem[:-1]) + r"(?:ة|ات|ته|تها|تهم|تك|تي)" + post
        return pre + re.escape(stem) + r"(?:ات|ون|ين|ه|ها|هم|ك|ي)?" + post

    counts = {}
    for t in terms:
        for w in t.get("forbidden", []):
            c = len(re.findall(_infl(w), pack))
            if c:
                counts[w] = c
    assert counts, (
        "لا لفظَ ممنوعًا في الحزمة — إمّا زال التعارضُ (فيُحذَف الحارس بقرار) أو تغيّر "
        "مسارُ الحزمة [GLS-02]")
    grew = {w: (BASELINE.get(w, 0), c) for w, c in counts.items() if c > BASELINE.get(w, 0)}
    assert not grew, (
        "الفجوةُ بين المسرد وحزمة اللغة اتّسعت — ألفاظٌ ممنوعةٌ زادت في الحزمة:\n       "
        + "\n       ".join("«%s»: %d ← %d" % (w, a, b) for w, (a, b) in sorted(grew.items()))
        + "\n       إمّا أن يغطّيها الملحقُ `mihrab_ar_supplement.json` أو يُحدَّث `BASELINE` في "
        "`_glossary_gap_with_langpack_measured` بقرارٍ مكتوب [GLS-02]")
    shrank = {w: (a, counts.get(w, 0)) for w, a in BASELINE.items() if counts.get(w, 0) < a}
    assert not shrank, (
        "الفجوةُ ضاقت — حدِّث `BASELINE` في `_glossary_gap_with_langpack_measured` نزولًا "
        "كي يبقى الحارسُ صادقًا:\n       "
        + "\n       ".join("«%s»: %d ← %d" % (w, a, b) for w, (a, b) in sorted(shrank.items()))
        + " [GLS-02]")


# ‏[APPLY-01] رُقَعُ النواة تُطبَّق عاديًّا قبل --3way: يقيسه المنفِّذ سلوكًا في lint_checks/apply_plan.py (‏_core_patches_apply_plain_first).


@check("ملاحظاتُ الإصدار: العقدُ الخماسيّ [RN-01]")
def _release_notes_contract_holds():
    """عنوانٌ واحدٌ مكتوبٌ في خمسة ملفّاتٍ لا يعرف بعضُها بعضًا — ومن غيّر واحدًا صمت الباقي.

    المسارُ كاملًا: رقعةُ النواة ‎036‎ تجعل المحرِّرَ يطلب
    ‏`<releaseNotesBaseUrl>/v<كبير>_<صغير>.md`؛ والقاعدةُ في `product-overrides/product.json`؛
    و`release_notes` في urls.json تحتَ الموقع؛ ومولِّدُ الموقع (‏`site/sitegen/notes.py`) يكتب
    الملفَّ في `notes/` منه؛ والمصدرُ في `release-notes/`.

    **والفشلُ عند القارئ صامتٌ لا صاخب**: جلبٌ يعود ‎404‎ — أو نصٌّ لا يبدأ بـ«# » —
    يرتدّ بالقارئ إلى صفحةِ إصداراتٍ في المتصفّح، فيبدو كأنّ الميزةَ لم تُبنَ أصلًا.
    ولا طبقةَ أخرى تمسك هذا: البناءُ ينجح، والرقعةُ تُطبَّق، والاختبارُ الحيُّ لا يملك
    شبكة. فيُقاس الاتّساقُ هنا، والمخرَجُ في check_site.
    """
    import json as _json
    import re as _re

    prod = _product()
    base = prod.get("releaseNotesBaseUrl")
    assert base, ("لا `releaseNotesBaseUrl` في هوية محراب — بلا مفتاحٍ ترتدّ رقعةُ ‎036‎ إلى "
                  "المنبع ويقرأ المستخدمُ ملاحظاتِ إصدارِ Visual Studio Code")
    assert base.startswith("https://"), f"قاعدةُ الملاحظات ليست https: {base}"
    assert not base.endswith("/"), (
        f"قاعدةُ الملاحظات تنتهي بشرطة: {base} — والمحرِّرُ يضيف شرطةً بنفسه "
        "(`${baseUrl}/v…`) فيصير المسارُ مزدوجَ الشرطة")

    # والقاعدةُ مضيفٌ ومسار: الملاحظاتُ مجلّدٌ في الموقع لا جذرُه.
    assert _re.match(r"^https://[^/]+/.*$", base), (
        f"قاعدةُ الملاحظات بلا مسارٍ بعد النطاق: {base}")

    # **والرقعةُ داخل القياس لا خارجَه.** هي الضلعُ الوحيدُ الذي يقرأ المفتاح، فلو أُعيدت
    # تسميتُه فيها وحدَها لمرّ كلُّ شيء: الحارسُ أخضر، والرقعةُ تُطبَّق نظيفةً، والبناءُ
    # ينجح — ويقرأ المستخدِمُ ملاحظاتِ إصدارِ Visual Studio Code كما كان.
    patch = _read(os.path.join(ROOT, "patches", "core", "036-release-notes-source.patch"))
    assert patch.count("releaseNotesBaseUrl") >= 2, (
        "رقعةُ ‎036‎ لا تذكر `releaseNotesBaseUrl` في موضعَيه (حقلُ الهويّة وقراءتُه في المحرِّر) — "
        "المفتاحُ مكتوبٌ في الهويّة ولا أحدَ يقرؤه")
    assert "mainWindow" in patch or "ownerDocument" in patch, (
        "رقعةُ ‎036‎ لا تقرأ اتّجاهَ القشرة — مستندُ الـwebview مستقلٌّ ولا يرث `dir`، "
        "فالوثيقةُ العربيّةُ تُصيَّر يساريّة")

    site_root = _urls_mod().load()["site"]
    assert base == site_root + "notes", (
        f"قاعدةُ الملاحظات {base} ليست `notes` تحت الموقع {site_root} — المولِّدُ يكتبها هناك وحده")
    gen = _read(os.path.join(ROOT, "site", "build.py"))
    assert "build_notes()" in gen, "site/build.py لا يبني ملاحظاتِ الإصدار — لا طريقَ يضع الملفَّ في الموقع"

    # والمصدرُ نفسُه: اسمُ الملفّ هو ما يطلبه المحرِّر حرفًا بحرف، ومقدّمتُه هي ما
    # يتحقّق منه قبل العرض (`Invalid release notes` وإلّا).
    src = os.path.join(ROOT, "release-notes")
    assert os.path.isdir(src), "لا مجلّدَ `release-notes/` — لا مصدرَ للنصّ"
    # ‏`README.md` شرحُ المسار لا ملاحظاتُ إصدار — والتمييزُ بالبادئة `v` لا باستثناءِ
    # اسمٍ واحد: أيُّ ملفٍّ آخرَ يبدأ بـ`v` هو ادّعاءُ إصدارٍ ويجب أن يطابق الصيغة.
    notes = sorted(n for n in os.listdir(src) if n.endswith(".md") and n.startswith("v"))
    assert notes, "‏`release-notes/` فارغ — الرقعةُ مبنيّةٌ ولا نصَّ تعرضه"
    for name in notes:
        assert _re.match(r"^v\d+_\d+\.md$", name), (
            f"اسمُ ملفّ ملاحظاتٍ لا يطابق ما يطلبه المحرِّر: {name} (المتوقَّع v<كبير>_<صغير>.md)")
        text = _read(os.path.join(src, name))
        assert _re.match(r"^#\s", text), (
            f"{name} لا يبدأ بـ«# » — يرفضه المحرِّرُ بـInvalid release notes ويرتدّ بالقارئ "
            "إلى المتصفّح")

    # وإصدارُ المنبع المثبَّت لا بدّ أن يجد ملاحظاتِه: بلا هذا يُرقّى المنبعُ فيصمت
    # النظامُ كلُّه — الطلبُ يقصد نسخةً لم تُكتَب ملاحظاتُها بعد.
    pinned = _json.loads(_read(os.path.join(ROOT, "upstream.json")))["vscode"]["version"]
    # **بدلالة المحرِّر لا بدلالةٍ أخرى**: هو يشتقّ بـ`/^(\d+\.\d+)\./` فيأخذ الكبيرَ
    # والصغيرَ وحدَهما. ولو نُسِخ التثبيتُ «1.127.0» — وهي صيغةٌ مشروعةٌ في `upstream.json` —
    # لطلب اشتقاقٌ ساذجٌ ملفًّا اسمُه `v1_127_0.md` **ترفضه صيغةُ الاسم أعلاه**، فيحمرّ
    # الحارسُ بتشخيصٍ يقود إلى ملفٍّ يستحيل قبولُه.
    expected = "v%s.md" % "_".join(pinned.split(".")[:2])
    assert expected in notes, (
        f"لا ملاحظاتٍ للإصدار المثبَّت {pinned}: ينقص release-notes/{expected} — "
        f"الموجود: {', '.join(notes)}")



@check("نصُّ واجهةٍ تضيفه رقعةٌ يجد عربيّتَه [NLS-01]")
def _patch_added_ui_strings_have_arabic():
    """رقعةٌ تضيف `localize(...)` تضيف **نصًّا إنجليزيًّا يراه المستخدِم** — ولا شيءَ يذكّر بترجمته.

    وقع فعلًا في رقعة ‎036‎: أُضيف إشعارٌ وزرٌّ ووصفُ إعدادٍ بالإنجليزيّة، وأبلغ عنها
    المستخدِمُ قبل أن يمسكها حارس. فالترجمةُ في محرابٍ ليست تحسينًا بعديًّا: الواجهةُ
    عربيّةٌ أصلًا، ونصٌّ إنجليزيٌّ فيها عطبُ منتَجٍ لا نقصُ تهذيب.

    **والمفتاحُ يفوز على النصّ** (`bake_nls_arabic.py:147` يطابق `mod.get(key)` أوّلًا)،
    فرقعةٌ تغيّر نصَّ سلسلةٍ وتُبقي مفتاحَها تُورِث المعنى الجديدَ ترجمةَ المعنى القديم —
    وهو أسوأُ من الإنجليزيّة لأنّه يكذب بالعربيّة. ولذلك يُفحَص المفتاحُ كذلك: من غيّر
    النصَّ وأبقى المفتاحَ يحمرّ هنا.

    القياسُ على **السطور المضافة في رقعِ النواة** وحدَها — لا على المنبع كلِّه: ما نضيفه
    نحن مسؤوليّتُنا، وما يرثه المنبعُ تغطّيه حزمةُ اللغة ونسبةُ التعريب المقيسة.
    """
    import json as _json
    import re as _re

    supplement = _json.loads(_read(os.path.join(ROOT, "build", "mihrab_ar_supplement.json")))
    pack_path = os.path.join(ROOT, ".upstream", ".mihrab-extensions", "language-pack-ar",
                             "translations", "main.i18n.json")
    pack_keys, pack_texts = set(), set()
    if os.path.isfile(pack_path):
        def _walk(node, key=""):
            if isinstance(node, dict):
                for k, v in node.items():
                    _walk(v, k)
            elif isinstance(node, str) and node:
                pack_keys.add(key)
                pack_texts.add(node)
        _walk(_json.loads(_read(pack_path)))

    # ‏`localize('key', "text"` و`localize2(...)` على سطرٍ مضاف. الأقواسُ المتداخلةُ
    # والوسائطُ اللاحقةُ لا تهمّ: يكفي المفتاحُ والنصُّ الحرفيّ.
    CALL = _re.compile('localize2?\\(\\s*(?:\\{\\s*key:\\s*)?[\'"]([^\'"]+)[\'"][^,]*,\\s*"((?:[^"\\\\]|\\\\.)*)"\\s*[,\\)]')

    missing = []
    checked = 0
    for name in sorted(os.listdir(os.path.join(ROOT, "patches", "core"))):
        if not name.endswith(".patch"):
            continue
        for line in _read(os.path.join(ROOT, "patches", "core", name)).splitlines():
            if not line.startswith("+") or line.startswith("+++"):
                continue
            for key, text in CALL.findall(line[1:]):
                checked += 1
                english = text.replace(chr(92) + chr(34), chr(34)).replace(chr(92) * 2, chr(92))
                if english in supplement:
                    continue
                # ترجمةٌ منبعيّةٌ **بالمفتاح نفسِه** لا تكفي إن كان النصُّ قد تغيّر: هي
                # ترجمةُ الجملة القديمة. فتُقبَل وحدَها متى طابق النصُّ المنبعَ كذلك.
                if key in pack_keys and english in pack_texts:
                    continue
                missing.append("%s: localize(%r, %r)" % (name, key, english[:60]))

    assert checked, ("لم يُلتقَط أيُّ نداءِ `localize` في رقعِ النواة — إمّا أنّ الصيغةَ "
                     "تغيّرت فيجب تحديثُ النمط، أو أنّ الحارسَ صار يقيس الهواء")
    assert not missing, (
        "نصٌّ إنجليزيٌّ تضيفه رقعةٌ بلا عربيّة (أضِفْه إلى build/mihrab_ar_supplement.json "
        "بمفتاحٍ هو نصُّ الإنجليزيّة حرفًا):\n       " + "\n       ".join(missing))


@check("مُعرِّفُ امتدادٍ مكتوبٌ بيدٍ يطابق ناشرَه [EXT-01]")
def _extension_ids_match_their_publisher():
    """مُعرِّفُ الامتداد `publisher.name` مكتوبٌ في مكانين لا يعرف أحدُهما الآخر.

    الأوّلُ `package.json` (الحقيقةُ التي يبني منها كلُّ شيء)، والثاني سلاسلُ نصٍّ
    في الشيفرة تُنادي `extensions.getExtension(...)`. وحين انتقل محرابٌ إلى منظّمته
    تغيّر الناشرُ إلى `mihrab` في ستّة `package.json` وأربعِ سلاسلَ —
    **ولا شيءَ كان يربط بينها.**

    قِيس بالطفرة: إعادةُ `publisher` في `mihrab-shell` وحدَه إلى القديم، مع بقاء
    `mihrab.mihrab-shell` في `import-settings.js` ⇒ ‎91/91‎ نجحت. و[ORG-01] لا يمسكه:
    هو يطابق مسارَ المستودع القديم بشَرطةٍ مائلة، لا اسمَ الناشر بنقطةٍ بعده.

    **والفشلُ عند المستخدم صامت**: `getExtension()` يردّ `undefined` فلا يجد مستورِدُ
    الإعدادات مصدرَه. لا استثناءَ يُرمى، ولا سطرَ في سجلّ.
    """
    import json as _json
    import re as _re

    ext_root = os.path.join(ROOT, "extensions")
    if not os.path.isdir(ext_root):
        return  # لا امتداداتٍ في هذا الفرع — تخطٍّ

    # الحقيقةُ تُقرأ من `package.json` ولا تُكتَب هنا: اسمُ الامتداد ⇐ ناشرُه.
    owner, where = {}, {}
    for d in sorted(os.listdir(ext_root)):
        pkg = os.path.join(ext_root, d, "package.json")
        if not os.path.isfile(pkg):
            continue
        try:
            meta = _json.loads(_read(pkg))
        except ValueError as e:
            raise AssertionError(f"‏extensions/{d}/package.json غيرُ صالح: {e}")
        name, pub = meta.get("name"), meta.get("publisher")
        if name and pub:
            owner[name] = pub
            where[name] = f"extensions/{d}/package.json"
    assert len(owner) >= 5, f"لم يُقرأ إلّا {len(owner)} امتدادًا — الحارسُ يقيس الهواء"

    # ⛔ ولا يُشترَط ناشرٌ واحدٌ للجميع: `vscode-language-pack-ar` امتدادٌ **مورَّد**
    #    ناشرُه `arabic-dev`، وهو صحيحٌ كما هو. والسؤالُ المقيسُ هنا ليس «كم ناشرًا»
    #    بل «أيطابق كلُّ مُعرِّفٍ مكتوبٍ بيدٍ ناشرَ امتدادِه» — وهو ما يمسك الطفرةَ
    #    الحقيقيّة: `package.json` يقول ناشرًا والشيفرةُ تنادي آخرَ.

    NAMES = "|".join(_re.escape(n) for n in sorted(owner, key=len, reverse=True))
    ID = _re.compile(r"([A-Za-z0-9][A-Za-z0-9_-]*)\.(" + NAMES + r")\b")

    wrong, seen = [], 0
    for base, dirs, files in os.walk(ext_root):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "__pycache__")]
        for fn in sorted(files):
            if not fn.endswith((".js", ".json", ".ts")):
                continue
            rel = os.path.relpath(os.path.join(base, fn), ROOT).replace(os.sep, "/")
            try:
                text = _read(os.path.join(base, fn))
            except (UnicodeDecodeError, OSError):
                continue
            for i, line in enumerate(text.splitlines(), 1):
                for m in ID.finditer(line):
                    prefix, ext = m.group(1), m.group(2)
                    seen += 1
                    if prefix != owner[ext]:
                        # **الطرفان معًا.** أوّلُ صياغةٍ ذكرت موضعَ السلسلة وحدَه — وهو
                        # غالبًا الطرفُ **السليم**. فالمطوّرُ المستعجلُ يفتح السطرَ
                        # المذكورَ ويُوافِقه مع الناشر الخاطئ، فيخضرّ الحارسُ وقد رسّخ
                        # العطبَ. رسالةٌ تجعل الإصلاحَ الخاطئَ أسهلَ من الصحيح عبءٌ لا حارس.
                        wrong.append(
                            f"{rel}:{i} يقول \u00ab{prefix}.{ext}\u00bb"
                            f"\n           بينما {where[ext]} يقول publisher = \u00ab{owner[ext]}\u00bb")

    # ثلاثةٌ بعد إزالة امتدادَين مدمجَين (2026-11-22): كانت أربعة.
    assert seen >= 3, (
        f"لم يُرَ إلّا {seen} مُعرِّفًا مكتوبًا بيد — إمّا أنّها زالت (فيُحدَّث الحارس) "
        "أو أنّ النمطَ كُسِر. لا يُترَك أخضرَ فارغًا.")
    assert not wrong, (
        "مُعرِّفُ امتدادٍ لا يطابق ناشرَه:\n       "
        + "\n       ".join(wrong[:20])
        + "\n       ← أحدُهما خطأ، والحقيقةُ في `package.json`: إن كان الناشرُ صحيحًا"
        + "\n         فصحّحِ السلسلة، وإلّا فصحّحِ `package.json` — ولا تُوافِقِ السلسلةَ"
        + "\n         ناشرًا خاطئًا لتُسكِت الحارس."
        + "\n       والفشلُ عند المستخدم صامت: getExtension() يردّ undefined بلا استثناءٍ ولا سجلّ.")


@check("كلُّ عنوانٍ نعرضه للمستخدم في نطاقٍ موثوق [LNK-01]")
def _shown_urls_are_trusted_domains():
    """حوارُ حماية الروابط يستجوب المستخدمَ عن حدٍّ ليس ذنبَه.

    ‏`linkProtectionTrustedDomains` هي ما يمنع ذلك. وصفحةُ التنزيل موضعُ **كلّ**
    مخرجٍ نعرضه في نسخة المتصفّح: تسعةُ أوامرَ معطّلةٍ تنتهي بزرّ «افتح صفحةَ
    التنزيل». وبلا النطاق يعترض الحوارُ كلَّ نقرةٍ منها بعنوانٍ لاتينيٍّ عارٍ —
    ثلاثُ خطواتٍ ونافذتان.

    **والعطبُ أُعيد إنتاجُه فعلًا**: نُقِلت خمسةُ مفاتيحَ إلى النطاق الجديد في إيداعٍ
    واحد، وبقيت القائمةُ على القديم. والتعليقُ الذي يشرح خطورةَ ذلك كان في الملفّ
    نفسِه على بُعد عشرين سطرًا. فيُقاس الاتّساقُ هنا: كلُّ مضيفٍ في عنوانٍ نعرضه
    يجب أن يكون في القائمة.
    """
    import json as _json
    from urllib.parse import urlparse as _urlparse

    prod = _product()
    trusted = prod.get("linkProtectionTrustedDomains") or []
    assert trusted, "لا `linkProtectionTrustedDomains` في الهويّة [LNK-01]"
    hosts = {(_urlparse(t).hostname or "").lower() for t in trusted}

    # المفاتيحُ التي **نعرضها نحن** زرًّا أو عنصرَ قائمة. وروابطُ GitHub مستثناةٌ
    # عمدًا: المستخدمُ يعلم أنّه يغادر إلى موقعٍ آخر، والحوارُ في محلّه هناك.
    SHOWN = ("downloadUrl", "documentationUrl",
             "keyboardShortcutsUrlWin", "keyboardShortcutsUrlLinux",
             "keyboardShortcutsUrlMac", "releaseNotesBaseUrl")
    missing, seen = [], 0
    for k in SHOWN:
        v = prod.get(k)
        if not isinstance(v, str):
            continue
        # كان يتخطّى ما لا يبدأ بـ`http` صامتًا: رمزٌ غيرُ مُصيَّر كان يمرّ هكذا [URL-02].
        assert v.startswith("https://"), f"{k} معروضٌ وليس عنوانَ https: {v!r} [LNK-01]"
        seen += 1
        h = (_urlparse(v).hostname or "").lower()
        if h and h not in hosts:
            missing.append(f"{k} → {h}")
    assert seen >= 4, (
        f"لم يُرَ إلّا {seen} عنوانًا معروضًا — إمّا زالت المفاتيح (فيُحدَّث الحارس) "
        "أو تغيّرت أسماؤها. لا يُترَك أخضرَ فارغًا [LNK-01]")
    assert not missing, (
        "عنوانٌ نعرضه للمستخدم ومضيفُه خارج `linkProtectionTrustedDomains`:\n       "
        + "\n       ".join(missing)
        + "\n       الأثر: حوارُ «أتريد فتحَ هذا الموقع الخارجيّ؟» على كلّ نقرةٍ، "
        "بعنوانٍ لاتينيٍّ عارٍ.")


@check("لا سكربتَ داخليًّا في مخرَج الموقع [WEB-10]")
def _site_output_has_no_inline_script():
    """سياسةُ جذر الموقع `script-src 'self'` بلا `'unsafe-inline'` ولا نونس.

    فأيُّ `<script>` بلا `src` يُحجَب — **والصفحةُ تُصيَّر ‎200‎ وتبدو سليمة**. أُوقِع
    فعلًا: صفحةٌ كانت تبني جدولَ التنزيل كلَّه من سكربتٍ داخليّ،
    فصارت بعد تضييق السياسة صفحةً بعنوانٍ ونصٍّ **وبلا رابطِ تنزيلٍ واحد**، بلا
    رسالةِ خطأ ولا ‎404‎ ولا شيءٍ أحمر. والعلاجُ ما فُعل بسكربت الإقلاع [WEB-09].

    و`<script type="application/json">` مستثنًى: لا يُنفَّذ فلا تُستشار له السياسة —
    وهو آليّةُ «جُزُر البيانات» في المولِّد.
    """
    import re as _re
    import subprocess
    import tempfile

    # ‏`site/public/` متجاهَلٌ في git، فهو غائبٌ في CI دائمًا. والتخطّي عند غيابه
    # جعل الفحصَ يقيس صفرًا في المكان الوحيد الذي يحرس فيه — وشاهدُ التفعيل
    # أحمرَ `main` على ذلك منذ 2026-09-21. فيُبنى المخرَجُ هنا كما في [SITE-01].
    # ‏ويُبنى دائمًا لا حين يغيب: `site/public/` الباقي على جهاز المطوّر قد يكون أقدمَ من
    # المصدر، فيُقاس ما لم يعد يُنشَر.
    tmp = tempfile.TemporaryDirectory()
    out = tmp.name
    env = dict(os.environ, MIHRAB_SITE_OUT=out, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "site", "build.py")],
                       cwd=ROOT, env=env, capture_output=True, text=True,
                       errors="replace")
    assert r.returncode == 0, (
        "‏site/build.py يخرج بـ" + str(r.returncode) + " — لا مخرَجَ يُفحَص [WEB-10]")

    OPEN = _re.compile(r"<script\b([^>]*)>", _re.IGNORECASE)
    bad, seen = [], 0
    for base, dirs, files in os.walk(out):
        dirs[:] = [d for d in dirs if d not in (".git", "dl")]
        for fn in sorted(files):
            if not fn.endswith(".html"):
                continue
            rel = os.path.relpath(os.path.join(base, fn), out).replace(os.sep, "/")
            text = _read(os.path.join(base, fn))
            for m in OPEN.finditer(text):
                attrs = m.group(1)
                seen += 1
                if "src=" in attrs:
                    continue
                if _re.search(r'type\s*=\s*["\']application/json', attrs, _re.IGNORECASE):
                    continue
                line = text[:m.start()].count("\n") + 1
                bad.append(f"{rel}:{line}")
    tmp.cleanup()
    assert seen >= 5, (
        f"لم يُرَ إلّا {seen} وسمَ `script` في المخرَج — إمّا لم يُبنَ الموقعُ أو كُسِر "
        "النمط. لا يُترَك أخضرَ فارغًا [WEB-10]")
    assert not bad, (
        "سكربتٌ داخليٌّ في مخرَج الموقع — تحجبه سياسةُ الجذر فتُصيَّر الصفحةُ ‎200‎ "
        "وقد بطُل ما يبنيه:\n       " + "\n       ".join(bad[:20])
        + "\n       أخرِجه إلى `site/assets/<اسم>.js` وصِلْه بـ`src` [WEB-10 · WEB-09].")


@check("مرقِّعُ undo_telemetry يحفظ بتَّ التنفيذ [UNDO-01]")
def _undo_telemetry_patcher_keeps_exec_bit():
    """‏`prepare_vscode.sh` **يُنفِّذ** `../undo_telemetry.sh` مباشرةً لا يُلقِّمه (`.`) — فهو
    وحدَه بين السكربتات التي نرقّعها يحتاج بتَّ التنفيذ. والمرقِّعُ يكتب ملفًّا مؤقّتًا
    ثمّ `os.replace`، فيولد الجديدُ بأذونات umask (‏644) ⇒ `Permission denied` على macOS
    arm64 في `c1183ec`، وويندوز لا يرى البتَّ أصلًا فمرّ أخضر. يُقاس هنا على لينكس (CI).
    """
    import importlib.util as _ilu
    import stat as _st
    import tempfile as _tf
    spec = _ilu.spec_from_file_location(
        "_pu", os.path.join(ROOT, "build", "patch_undo_telemetry.py"))
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with _tf.TemporaryDirectory() as d:
        p = os.path.join(d, "undo_telemetry.sh")
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write('#!/usr/bin/env bash\nset -ex\n'
                     'if [[ "${OS_NAME}" == "linux" ]]; then\n  :\nfi\n')
        os.chmod(p, 0o755)
        before = _st.S_IMODE(os.stat(p).st_mode)
        assert mod.main(p) == 0, "المرقِّعُ فشل على مِرساته [UNDO-01]"
        with open(p, encoding="utf-8") as fh:
            assert "[UNDO-01]" in fh.read(), "المرقِّعُ لم يرقّع — الفحصُ يقيس صفرًا"
        after = _st.S_IMODE(os.stat(p).st_mode)
        assert after == before, (
            f"أذوناتُ undo_telemetry.sh صارت {after:o} وكانت {before:o} — "
            "`prepare_vscode.sh` يُنفّذه فيسقط بـPermission denied [UNDO-01]")


def _posix(p):
    """مسارٌ لـPATH في bash: على ويندوز ‏`C:/x` ⇒ ‏`/c/x` (فاصلُ PATH هناك `:` لا يحتمل حرفَ القرص)."""
    p = p.replace("\\", "/")
    return ("/" + p[0].lower() + p[2:]) if len(p) > 1 and p[1] == ":" else p


def _net_patched(text):
    """⇒ نصُّ `get_repo.sh` بعد المرقِّع، أو يرفع إن فشل."""
    import importlib.util as _ilu
    import tempfile as _tf
    spec = _ilu.spec_from_file_location("_pgr", os.path.join(ROOT, "build", "patch_get_repo_retry.py"))
    mod = _ilu.module_from_spec(spec)
    spec.loader.exec_module(mod)
    with _tf.TemporaryDirectory() as d:
        p = os.path.join(d, "get_repo.sh")
        with open(p, "w", encoding="utf-8", newline="") as fh:
            fh.write(text)
        rc = mod.main(p)
        with open(p, encoding="utf-8", newline="") as fh:
            return rc, fh.read()


_GET_REPO = 'git init -q\ngit fetch --depth 1 origin "${MS_COMMIT}"\ngit checkout FETCH_HEAD\n'


@check("مرقِّعُ get_repo يلفّ الجلبَ في حلقةٍ مرّةً واحدة، على النهايتَين [NET-01]")
def _get_repo_retry_patcher_shape():
    """المِرساةُ سطرُ الجلب وحدَه؛ والمرقِّعُ يُطبَّق مرّةً (الثانيةُ تخطٍّ)، ويحفظ نهايةَ السطر
    [CRLF-02]، ويرفض بنيةً لم تُقَس (المِرساةُ غائبةٌ أو مكرَّرة) بدل أن يرقّع موضعًا لم يُقرأ."""
    for nl in ("\n", "\r\n"):
        rc, out = _net_patched(_GET_REPO.replace("\n", nl))
        assert rc == 0, "المرقِّعُ فشل على مِرساته [NET-01]"
        assert "# [NET-01] محراب" in out and out.count('git fetch --depth 1 origin "${MS_COMMIT}"') == 1, (
            "المرقِّعُ لم يلفّ سطرَ الجلب [NET-01]")
        if nl == "\r\n":
            assert out.count("\r\n") == out.count("\n"), "ملفٌّ CRLF خرج مختلطَ النهايات [CRLF-02]"
        rc2, out2 = _net_patched(out)
        assert rc2 == 0 and out2 == out, "التطبيقُ الثاني غيّر الملفّ — المرقِّعُ ليس متساويَ القوى [NET-01]"
    for bad in ('git init -q\n', _GET_REPO + 'git fetch --depth 1 origin "${MS_COMMIT}"\n'):
        rc, _ = _net_patched(bad)
        assert rc == 1, "مِرساةٌ غائبةٌ أو مكرَّرة رُقِّعت بدل أن تُرفض [NET-01]"


def _net_get_repo_run(fails):
    """⇒ (رمزُ الخروج، عددُ استدعاءات git) لـ`get_repo.sh` المرقَّع تحت `set -e` كما يُلقَّم من
    `dev/build.sh`، و`git` يفشل أوّلَ `fails` مرّة، و`sleep` لا ينتظر."""
    import re as _re
    import subprocess
    import tempfile as _tf
    bash = _bash()
    assert bash, "لا bash لتشغيل get_repo.sh المرقَّع [NET-01]"
    rc, out = _net_patched(_GET_REPO)
    assert rc == 0
    head = ("set -e\nn=0\ns=0\ntrap 'echo calls=$n slept=$s' EXIT\n"
            "git() { [ \"$1\" = fetch ] || return 0; n=$((n+1)); [ \"$n\" -gt %d ]; }\n"
            "sleep() { s=$((s+$1)); }\nMS_COMMIT=abc\n" % fails)
    with _tf.TemporaryDirectory() as d:
        sp = os.path.join(d, "s.sh")
        with open(sp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write(head + out)
        r = subprocess.run([bash, sp.replace("\\", "/")], capture_output=True, timeout=60)
    m = _re.search(rb"calls=(\d+) slept=(\d+)", r.stdout)
    # محاولاتُ الجلب وحدَها، وثواني الانتظار التي طُلبت بينها
    return (r.returncode,) + ((int(m.group(1)), int(m.group(2))) if m else (-1, -1))


@check("جلبُ vscode يُعاد بعد فشلٍ عابر، والفشلُ الأخيرُ يُسقط [NET-01]")
def _get_repo_retry_behaviour():
    """يُشغَّل الناتجُ نفسُه في bash: فشلان ثمّ نجاحٌ ⇒ خروجٌ بصفرٍ بعد ثلاث محاولات؛ وفشلٌ دائمٌ
    ⇒ خروجٌ غيرُ صفريٍّ بعد أربع — لا حلقةٌ تنتهي فيمضي السكربتُ بلا شجرة."""
    rc, calls, slept = _net_get_repo_run(2)
    assert rc == 0 and calls == 3, "فشلان عابران ثمّ نجاح ⇒ خروجٌ %d بعد %d محاولة، والمطلوب 0 بعد 3 [NET-01]" % (rc, calls)
    assert slept == 90, "get_repo.sh: انتظارٌ %d ثانيةً بين فشلَين ونجاح، والمطلوب 30+60 — إعادةٌ فوريّة لا تنفع مع 429 [NET-01]" % slept
    rc, calls, slept = _net_get_repo_run(99)
    assert rc != 0 and calls == 4, "فشلٌ دائم ⇒ خروجٌ %d بعد %d محاولة، والمطلوب غيرُ صفريٍّ بعد 4 [NET-01]" % (rc, calls)
    assert slept == 180, "get_repo.sh: انتظارٌ %d ثانيةً قبل الفشل الأخير، والمطلوب 30+60+90 [NET-01]" % slept


@check("build.sh يرقّع get_repo.sh قبل أن يبدأ dev/build.sh [NET-01]")
def _build_sh_runs_get_repo_retry():
    """مرقِّعٌ لا يُستدعى لا يحمي شيئًا، ومرقِّعٌ يُستدعى بعد `dev/build.sh` يرقّع ملفًّا قد لُقِّم."""
    b = _read(os.path.join(BUILD, "build.sh"))
    call = b.find('"$ROOT/build/patch_get_repo_retry.py" "$UP/get_repo.sh"')
    start = b.find("bash dev/build.sh")
    assert call != -1, "build.sh لا يستدعي patch_get_repo_retry.py [NET-01]"
    assert start != -1 and call < start, "build.sh يرقّع get_repo.sh بعد أن يبدأ dev/build.sh [NET-01]"


_PIN_SHA = "ab" * 20   # إيداعٌ مثبَّتٌ مزيَّف بصيغةٍ صحيحة [PIN-01]
_PIN_MOVED = "cd" * 20  # إيداعٌ آخر: ما يشير إليه وسمٌ نُقل [PIN-01]


def _net_prepare_run(fails, existing, head=_PIN_SHA, commit=_PIN_SHA, stale=_PIN_SHA, args="", out=False,
                     upstream_text=None, nojq=False):
    """⇒ (رمزُ الخروج، عددُ استدعاءات git، ثواني الانتظار[، الخرج]) لنسخةٍ من `prepare.sh` في جذرٍ
    مؤقّت (لا يمسّ `.upstream` الحقيقيّ)، و`git` مزيَّفٌ في PATH يفشل أوّلَ `fails` مرّة، و`sleep` لا ينتظر.

    و`git` المزيَّفُ **صارمٌ وذو حال** [PIN-01]: يجيب `git -C <…/.upstream> rev-parse HEAD` وحدَها
    — لا إيداعًا مسمًّى ولا دليلًا آخر — بما في `.git/fakehead`، ولا يعدّها نداءَ شبكة. والشجرةُ
    الموجودةُ تبدأ على `stale`، والاستنساخُ و`checkout` ينقلانها إلى `head`؛ فالفحصُ قبل المزامنة
    يرى `stale` لا ما يُبنى. وجلبُ وسمٍ نُقل بلا `+` يُرفض كما يرفضه git الحقيقيّ. و`commit` هو
    المثبَّتُ في upstream.json (أو `upstream_text` الملفُّ كلُّه)، و`args` وسيطُ السكربت. و`nojq`
    يُخفي jq بـ`BASH_ENV` فيجري التحليلُ الاحتياطيّ ولو كان jq على العدّاء."""
    import shutil
    import subprocess
    import tempfile as _tf
    bash = _bash()
    assert bash, "لا bash لتشغيل prepare.sh [NET-01]"
    with _tf.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "build"))
        shutil.copy(os.path.join(BUILD, "prepare.sh"), os.path.join(d, "build", "prepare.sh"))
        with open(os.path.join(d, "upstream.json"), "w", encoding="utf-8") as fh:
            fh.write(upstream_text if upstream_text is not None else
                     '{"vscodium": {"repo": "https://example.invalid/r", "tag": "1.0", "commit": "%s"}}\n' % commit)
        if existing:
            os.makedirs(os.path.join(d, ".upstream", ".git"))
            with open(os.path.join(d, ".upstream", ".git", "fakehead"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(stale + "\n")
        fake = os.path.join(d, "fakebin")
        os.makedirs(fake)
        cnt = _posix(os.path.join(d, "count"))
        with open(os.path.join(fake, "git"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write('#!/usr/bin/env bash\n'
                     'if [ "$3" = rev-parse ]; then\n'
                     '  case "$2" in */.upstream) ;; *) exit 128 ;; esac\n'
                     '  [ "$#" -eq 4 ] && [ "$1" = -C ] && [ "$4" = HEAD ] && [ -f "$2/.git/fakehead" ] '
                     '&& { cat "$2/.git/fakehead"; exit 0; }\n'
                     '  exit 128\n'
                     'fi\n'
                     'n=$(( $(cat "%s" 2>/dev/null || echo 0) + 1 )); echo "$n" > "%s"\n'
                     '[ "$n" -le %d ] && exit 128\n'
                     '[ "$3" = fetch ] && case "${@: -1}" in +*) ;; '
                     '*) [ "$(cat "$2/.git/fakehead")" = "%s" ] || exit 1 ;; esac\n'
                     '[ "$1" = clone ] && { mkdir -p "${@: -1}/.git"; echo "%s" > "${@: -1}/.git/fakehead"; }\n'
                     '[ "$3" = checkout ] && echo "%s" > "$2/.git/fakehead"\n'
                     'exit 0\n' % (cnt, cnt, fails, head, head, head))
        slept = _posix(os.path.join(d, "slept"))
        with open(os.path.join(fake, "sleep"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write('#!/usr/bin/env bash\necho $(( $(cat "%s" 2>/dev/null || echo 0) + $1 )) > "%s"\n' % (slept, slept))
        for f in ("git", "sleep"):
            os.chmod(os.path.join(fake, f), 0o755)
        env = ""
        if nojq:
            benv = os.path.join(d, "nojq.sh")
            with open(benv, "w", encoding="utf-8", newline="\n") as fh:
                fh.write('command() { if [ "$1" = -v ] && [ "$2" = jq ]; then return 1; fi; builtin command "$@"; }\n')
            env = 'export BASH_ENV="%s"; ' % _posix(benv)
        cmd = '%sexport PATH="%s:$PATH"; bash "%s/build/prepare.sh" %s' % (env, _posix(fake), _posix(d), args)
        r = subprocess.run([bash, "-c", cmd], capture_output=True, timeout=60)
        vals = []
        for name in ("count", "slept"):
            try:
                with open(os.path.join(d, name), encoding="utf-8") as fh:
                    vals.append(int(fh.read().strip()))
            except (OSError, ValueError):
                vals.append(0)
    res = (r.returncode,) + tuple(vals)   # رمزُ الخروج، ونداءاتُ git، وثواني الانتظار
    return res + ((r.stdout + r.stderr).decode("utf-8", "replace"),) if out else res


@check("prepare.sh يعيد الاستنساخَ والجلبَ بعد فشلٍ عابر، والفشلُ الأخيرُ يُسقط [NET-01]")
def _prepare_sh_retry_behaviour():
    """استنساخٌ يفشل مرّتين ثمّ ينجح ⇒ صفرٌ بعد ثلاث؛ ويفشل دائمًا ⇒ غيرُ صفريٍّ بعد أربع. وشجرةٌ
    موجودة: جلبٌ يفشل مرّةً ثمّ ينجح ثمّ `checkout` ⇒ صفرٌ بعد ثلاثة استدعاءات."""
    rc, calls, slept = _net_prepare_run(2, existing=False)
    assert rc == 0 and calls == 3, "استنساخٌ يفشل مرّتين ⇒ خروجٌ %d بعد %d، والمطلوب 0 بعد 3 [NET-01]" % (rc, calls)
    assert slept == 90, "prepare.sh: انتظارٌ %d ثانيةً بين فشلَين ونجاح، والمطلوب 30+60 — إعادةٌ فوريّة لا تنفع مع 429 [NET-01]" % slept
    rc, calls, slept = _net_prepare_run(99, existing=False)
    assert rc != 0 and calls == 4, "استنساخٌ يفشل دائمًا ⇒ خروجٌ %d بعد %d، والمطلوب غيرُ صفريٍّ بعد 4 [NET-01]" % (rc, calls)
    assert slept == 180, "prepare.sh: انتظارٌ %d ثانيةً قبل الفشل الأخير، والمطلوب 30+60+90 [NET-01]" % slept
    rc, calls, slept = _net_prepare_run(1, existing=True)
    assert rc == 0 and calls == 3, "جلبٌ يفشل مرّةً في شجرةٍ موجودة ⇒ خروجٌ %d بعد %d، والمطلوب 0 بعد 3 [NET-01]" % (rc, calls)
    assert slept == 30, "prepare.sh: انتظارٌ %d ثانيةً بعد جلبٍ فشل مرّة، والمطلوب 30 [NET-01]" % slept


@check("prepare.sh يرفض شجرةً على غير الإيداع المثبَّت، وتثبيتًا ليس إيداعًا كاملًا [PIN-01]")
def _prepare_sh_pinned_commit():
    """الوسمُ اسمٌ يمكن نقلُه: شجرةٌ صارت بعد المزامنة على غير المثبَّت ⇒ فشلٌ برسالة [PIN-01]، في
    الاستنساخ وفي تحديث شجرةٍ موجودة. وشجرةٌ قديمةٌ تُنقل إلى المثبَّت ⇒ نجاح (الفحصُ بعد المزامنة لا
    قبلها). وتثبيتٌ غائبٌ أو مختصَرٌ أو بحروفٍ كبيرة أو بحرفٍ زائد ⇒ فشلٌ قبل أيّ نداءٍ للشبكة."""
    for existing in (False, True):
        rc, _, _, o = _net_prepare_run(0, existing=existing, head=_PIN_MOVED, out=True)
        assert rc != 0 and "[PIN-01]" in o, (
            "وسمٌ يشير إلى إيداعٍ غيرِ المثبَّت ⇒ خروجٌ %d (شجرةٌ موجودة=%s)، والمطلوب فشلٌ برسالة [PIN-01]: %s"
            % (rc, existing, o[-200:]))
    rc, _, _, o = _net_prepare_run(0, existing=False, out=True)
    assert rc == 0, "الشجرةُ على الإيداع المثبَّت ⇒ خروجٌ %d، والمطلوب 0 [PIN-01]: %s" % (rc, o[-200:])
    rc, _, _, o = _net_prepare_run(0, existing=True, stale=_PIN_MOVED, out=True)
    assert rc == 0, ("شجرةٌ قديمةٌ تُنقل إلى الإيداع المثبَّت ⇒ خروجٌ %d، والمطلوب 0 — الفحصُ يرى الشجرةَ "
                     "قبل المزامنة [PIN-01]: %s" % (rc, o[-200:]))
    for bad in ("", _PIN_SHA[:12], _PIN_SHA.upper(), _PIN_SHA + "0"):
        rc, calls, _ = _net_prepare_run(0, existing=False, head=bad, commit=bad)
        assert rc != 0 and calls == 0, ("vscodium.commit=%r ⇒ خروجٌ %d بعد %d نداء، والمطلوب فشلٌ قبل الشبكة — "
                                        "تثبيتٌ ليس إيداعًا كاملًا يمرّ فحصَ الصيغة [PIN-01]" % (bad, rc, calls))
    # بلا jq: ‏`commit` في vscode وفي vscodium، وvscode أوّلًا — يُقرأ ما في vscodium وحدَه.
    two = ('{\n  "vscode": {\n    "commit": "%s"\n  },\n  "vscodium": {\n    "repo": "https://example.invalid/r",\n'
           '    "tag": "1.0",\n    "_note": "x^{commit}"%s\n  }\n}\n')   # ‏`}` داخل قيمةٍ لا يُنهي الكتلة
    rc, _, _, o = _net_prepare_run(0, existing=False, head=_PIN_MOVED, nojq=True, out=True,
                                   upstream_text=two % (_PIN_SHA, ',\n    "commit": "%s"' % _PIN_MOVED))
    assert rc == 0, ("بلا jq: قُرئ commit من كتلة vscode لا vscodium ⇒ خروجٌ %d، والمطلوب 0 — "
                     "التحليلُ الاحتياطيّ لا يقتصر على كتلة الكائن [PIN-01]: %s" % (rc, o[-200:]))
    rc, calls, _ = _net_prepare_run(0, existing=False, nojq=True, upstream_text=two % (_PIN_SHA, ""))
    assert rc != 0 and calls == 0, ("بلا jq: vscodium بلا commit وvscode به ⇒ خروجٌ %d بعد %d نداء، والمطلوب "
                                    "فشلٌ قبل الشبكة — التحليلُ الاحتياطيّ لا يقتصر على كتلة الكائن [PIN-01]" % (rc, calls))


@check("prepare.sh --check يفحص الشجرةَ الموجودة بلا شبكة، وbuild.sh يناديه حين يتخطّى التحضير [PIN-01]")
def _prepare_sh_check_mode():
    """‏`SKIP_SOURCE=yes` يعيد شجرةً موجودةً بلا استنساخ: بلا هذا الطريق لا يُسأل إيداعُها أصلًا."""
    rc, calls, _, o = _net_prepare_run(0, existing=True, stale=_PIN_SHA, args="--check", out=True)
    assert rc == 0 and calls == 0, "‏--check على الإيداع المثبَّت ⇒ خروجٌ %d بعد %d نداء، والمطلوب 0 بلا شبكة: %s" % (
        rc, calls, o[-200:])
    rc, calls, _, o = _net_prepare_run(0, existing=True, stale=_PIN_MOVED, args="--check", out=True)
    assert rc != 0 and calls == 0 and "[PIN-01]" in o, (
        "‏--check على إيداعٍ غيرِ المثبَّت ⇒ خروجٌ %d بعد %d نداء، والمطلوب فشلٌ برسالة [PIN-01] بلا شبكة: %s"
        % (rc, calls, o[-200:]))
    rc, calls, _ = _net_prepare_run(0, existing=False, args="--check")
    assert rc != 0 and calls == 0, "‏--check بلا شجرة ⇒ خروجٌ %d بعد %d نداء، والمطلوب فشلٌ بلا شبكة" % (rc, calls)
    for bad in ("--chek", "--check junk"):
        rc, calls, _ = _net_prepare_run(0, existing=True, args=bad)
        assert rc == 2 and calls == 0, ("prepare.sh %s ⇒ خروجٌ %d بعد %d نداء، والمطلوب 2 بلا شبكة — وسيطٌ خاطئٌ "
                                        "يمضي إلى تحضيرٍ كامل [PIN-01]" % (bad, rc, calls))
    b = _read(os.path.join(BUILD, "build.sh"))
    m = re.search(r'^if \[\[ "\$\{SKIP_SOURCE:-no\}" != "yes".*?^fi$', b, re.M | re.S)
    assert m, "build.sh بلا كتلة SKIP_SOURCE التي تنادي prepare.sh [PIN-01]"
    blk = m.group(0)
    assert "\nelse\n" in blk and re.search(r'^\s*bash "\$ROOT/build/prepare\.sh" --check\s*$',
                                           blk.split("\nelse\n", 1)[1], re.M), (
        "build.sh يتخطّى prepare.sh مع SKIP_SOURCE=yes ولا ينادي prepare.sh --check — شجرةٌ على غير "
        "الإيداع المثبَّت تُبنى [PIN-01]")


@check("upstream.json يثبّت VSCodium بإيداعٍ كامل [PIN-01]")
def _upstream_pins_commit():
    """الوسمُ وحدَه اسمٌ يمكن نقلُه. والسكربتان يرفضان تثبيتًا مختصَرًا، فهذا يمسكه قبل أيّ بناء."""
    pin = json.loads(_read(os.path.join(ROOT, "upstream.json")))["vscodium"]
    c = pin.get("commit") or ""
    assert re.fullmatch(r"[0-9a-f]{40}", c), (
        "upstream.json: vscodium.commit=%r ليس إيداعًا كاملًا (40 حرفًا من 0-9 وa-f) [PIN-01]" % c)


_PS1_PIN_FORMAT_CASES = (("", True), (_PIN_SHA[:12], True), (_PIN_SHA.upper(), True), (_PIN_SHA + "0", True),
                         (_PIN_SHA + "\n", True), (_PIN_SHA, False))


def _pin_ps1_run(head):
    """⇒ (هل رمت `Assert-PinnedCommit` و`git rev-parse` يعيد `head`، [هل رمت `Assert-PinFormat` لكلّ
    حالةٍ في `_PS1_PIN_FORMAT_CASES`])؛ أو None إن لم توجد PowerShell. الدالّتان مستخرَجتان من
    `prepare.ps1`، و`git` دالّةٌ في الجلسة (الدالّةُ تسبق البرنامجَ في PowerShell) صارمة: تجيب
    `-C x rev-parse HEAD` وحدَها، وغيرُها رمزُ خروجٍ 128."""
    import re as _re
    import shutil
    import subprocess
    import tempfile as _tf
    ps = shutil.which("pwsh") or (shutil.which("powershell") if os.name == "nt" else None)
    if not ps:
        return None
    src = _read(os.path.join(BUILD, "prepare.ps1")).replace("\r\n", "\n")   # الملفُّ CRLF في الشجرة
    fns = []
    for name in ("Assert-PinFormat", "Assert-PinnedCommit"):
        m = _re.search(r"^function %s\b.*?^}" % name, src, _re.M | _re.S)
        assert m, "prepare.ps1 بلا `function %s` [PIN-01]" % name
        fns.append(m.group(0))
    cases = "".join("try { Assert-PinFormat \"%s\"; $t = 0 } catch { $t = 1 }; Write-Output \"fmt=$t\"\n"
                    % v.replace("\n", "`n") for v, _ in _PS1_PIN_FORMAT_CASES)
    body = ("$ErrorActionPreference = 'Stop'\n" + "\n".join(fns) + "\n"
            "function git { if (($args -join ' ') -cne '-C x rev-parse HEAD') { $global:LASTEXITCODE = 128; return }; "
            "$global:LASTEXITCODE = 0; '%s' }\n"
            "try { Assert-PinnedCommit 'x' 't' '%s'; $t = 0 } catch { $t = 1 }\n"
            "Write-Output \"threw=$t\"\n" % (head, _PIN_SHA) + cases)
    with _tf.TemporaryDirectory() as d:
        sp = os.path.join(d, "t.ps1")
        with open(sp, "w", encoding="utf-8-sig", newline="\n") as fh:   # ‏BOM: PowerShell 5.1 يقرأ بلاه بترميز النظام
            fh.write(body)
        r = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", sp],
                           capture_output=True, timeout=120)
    got = _re.search(rb"threw=(\d)", r.stdout)
    fmt = _re.findall(rb"fmt=(\d)", r.stdout)
    assert got and len(fmt) == len(_PS1_PIN_FORMAT_CASES), (
        "تشغيلُ دالّتَي [PIN-01] لم يُخرج نتيجتَه: %r" % (r.stdout + r.stderr)[-300:])
    return got.group(1) == b"1", [f == b"1" for f in fmt]


@check("prepare.ps1 يرفض شجرةً على غير الإيداع المثبَّت، وتثبيتًا ليس إيداعًا كاملًا [PIN-01]")
def _prepare_ps1_pinned_commit():
    """نظيرُ فحص prepare.sh: إيداعٌ مختلف ⇒ رمي، والمثبَّتُ نفسُه ⇒ لا رمي، وكلُّ صيغةٍ غيرِ إيداعٍ
    كاملٍ ⇒ رمي. والنداءان في موضعهما: فحصُ الصيغة قبل أوّل نداءِ شبكة، وفحصُ الشجرة على `$Work`
    بعد الاستنساخ والمزامنة. ومحلّيًّا بلا PowerShell يُعلَن التخطّي، وعلى CI غيابُها أحمر."""
    src = _read(os.path.join(BUILD, "prepare.ps1")).replace("\r\n", "\n")   # الملفُّ CRLF في الشجرة
    fmt_call = re.findall(r"^Assert-PinFormat \$commit$", src, re.M)
    pin_call = re.findall(r"^Assert-PinnedCommit \$Work \$tag \$commit$", src, re.M)
    assert len(fmt_call) == 1 and len(re.findall(r"^Assert-PinFormat\b", src, re.M)) == 1, (
        "prepare.ps1 لا ينادي `Assert-PinFormat $commit` مرّةً واحدة [PIN-01]")
    assert len(pin_call) == 1 and len(re.findall(r"^Assert-PinnedCommit\b", src, re.M)) == 1, (
        "prepare.ps1 لا ينادي `Assert-PinnedCommit $Work $tag $commit` مرّةً واحدة — يُقاس غيرُ شجرة المنبع [PIN-01]")
    i_fmt, i_pin = src.index(fmt_call[0]), src.index(pin_call[0])
    first_net = src.index("Invoke-NetRetry {")
    sync = [src.index(x) for x in ("git -C $Work checkout -f $tag", "git clone --depth 1")]
    assert i_fmt < first_net, "prepare.ps1 يفحص صيغةَ التثبيت بعد نداء الشبكة لا قبله [PIN-01]"
    assert i_pin > max(sync), "prepare.ps1 يفحص إيداعَ الشجرة قبل الاستنساخ أو المزامنة — يرى الشجرةَ القديمة [PIN-01]"
    assert '"+refs/tags/${tag}:refs/tags/${tag}"' in src, (
        "prepare.ps1 يجلب الوسمَ بلا `+`: وسمٌ نُقل يُرفض جلبُه فتنتهي الإعادةُ بخطأ شبكةٍ كاذب لا برسالة [PIN-01]")
    r = _pin_ps1_run(_PIN_MOVED)
    if r is None:
        assert os.environ.get("GITHUB_ACTIONS") != "true", "لا pwsh على عدّاء CI — prepare.ps1 لم يُقَس [PIN-01]"
        print("  ⏭️ لا PowerShell هنا — prepare.ps1 لم يُقَس [PIN-01]")
        return
    assert r[0] is True, "إيداعٌ غيرُ المثبَّت ⇒ لم ترمِ Assert-PinnedCommit [PIN-01]"
    for (v, want), threw in zip(_PS1_PIN_FORMAT_CASES, r[1]):
        assert threw == want, "Assert-PinFormat %r ⇒ رمي=%s، والمطلوب %s [PIN-01]" % (v, threw, want)
    assert _pin_ps1_run(_PIN_SHA)[0] is False, (
        "الشجرةُ على الإيداع المثبَّت ⇒ رمت Assert-PinnedCommit — لا تسأل `rev-parse HEAD` [PIN-01]")


def _net_ps1_run(fails):
    """⇒ (عددُ النداءات، هل رمى) لـ`Invoke-NetRetry` مستخرَجةً من `prepare.ps1`، بكتلةٍ تفشل أوّلَ
    `fails` مرّة و`Start-Sleep` لا ينتظر؛ أو None إن لم توجد PowerShell."""
    import re as _re
    import shutil
    import subprocess
    import tempfile as _tf
    ps = shutil.which("pwsh") or (shutil.which("powershell") if os.name == "nt" else None)
    if not ps:
        return None
    src = _read(os.path.join(BUILD, "prepare.ps1"))
    m = _re.search(r"^function Invoke-NetRetry\b.*?^}", src, _re.M | _re.S)
    assert m, "prepare.ps1 بلا `function Invoke-NetRetry` — الاستنساخُ بلا إعادة [NET-01]"
    body = ("$ErrorActionPreference = 'Stop'\n" + m.group(0) + "\n"
            "function Start-Sleep { param($Seconds) $global:s += $Seconds }\n$global:n = 0\n$global:s = 0\n"
            "try { Invoke-NetRetry { $global:n++; if ($global:n -le %d) { $global:LASTEXITCODE = 128 } "
            "else { $global:LASTEXITCODE = 0 } } 'x'; $t = 0 } catch { $t = 1 }\n"
            "Write-Output \"calls=$($global:n) threw=$t slept=$($global:s)\"\n" % fails)
    with _tf.TemporaryDirectory() as d:
        sp = os.path.join(d, "t.ps1")
        with open(sp, "w", encoding="utf-8-sig", newline="\n") as fh:   # ‏BOM: PowerShell 5.1 يقرأ بلاه بترميز النظام
            fh.write(body)
        r = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", sp],
                           capture_output=True, timeout=120)
    got = _re.search(rb"calls=(\d+) threw=(\d) slept=(\d+)", r.stdout)
    assert got, "تشغيلُ Invoke-NetRetry لم يُخرج نتيجته: %r" % (r.stdout + r.stderr)[-300:]
    return int(got.group(1)), got.group(2) == b"1", int(got.group(3))


@check("prepare.ps1 يعيد الاستنساخَ بعد فشلٍ عابر، والفشلُ الأخيرُ يرمي [NET-01]")
def _prepare_ps1_retry_behaviour():
    """‏`Invoke-NetRetry` نفسُها تُشغَّل في PowerShell: فشلان ثمّ نجاحٌ ⇒ لا رميَ بعد ثلاثة نداءات؛
    وفشلٌ دائم ⇒ رميٌ بعد أربعة. وأمرُ git لا يرمي في PowerShell، فدالّةٌ لا تسأل `$LASTEXITCODE`
    تمضي «جاهزةً» بعد استنساخٍ فشل. صورُ GitHub (لينكس وويندوز) تحمل pwsh، فغيابُها في CI أحمر؛
    ومحلّيًّا يُعلَن التخطّي ولا يمرّ صامتًا."""
    r = _net_ps1_run(2)
    if r is None:
        assert os.environ.get("GITHUB_ACTIONS") != "true", "لا pwsh على عدّاء CI — prepare.ps1 لم يُقَس [NET-01]"
        print("  ⏭️ لا PowerShell هنا — prepare.ps1 لم يُقَس [NET-01]")
        return
    assert r[:2] == (3, False), "فشلان ثمّ نجاح ⇒ %d نداءً ورميٌ=%s، والمطلوب 3 بلا رمي [NET-01]" % r[:2]
    assert r[2] == 90, "prepare.ps1: انتظارٌ %d ثانيةً بين فشلَين ونجاح، والمطلوب 30+60 — إعادةٌ فوريّة لا تنفع مع 429 [NET-01]" % r[2]
    r = _net_ps1_run(99)
    assert r[:2] == (4, True), "فشلٌ دائم ⇒ %d نداءً ورميٌ=%s، والمطلوب 4 ورمي [NET-01]" % r[:2]
    assert r[2] == 180, "prepare.ps1: انتظارٌ %d ثانيةً قبل الفشل الأخير، والمطلوب 30+60+90 [NET-01]" % r[2]


# إيداعٌ ساعتُه معروفة: 2026-12-07 ‏20:51 UTC، يومُ السنة 341 ⇒ ‏341×24+20 = 8204 (‏0989e19 بُني بـ1.143.18204).
_VER_AT = "2026-12-07T20:51:36Z"
# ‏ساعةُ المؤلّف يومًا قبلها: الدمجُ بـrebase وcherry-pick يُبقيانها قديمة، والرقمُ من ساعة الإيداع وحدها.
_VER_AUTHOR_AT = "2026-12-06T09:10:00Z"
# ‏منطقةٌ غيرُ UTC (‏UTC+3، صيغةٌ يفهمها POSIX وويندوز): عدّاءاتُ CI على UTC فلا يظهر عليها ختمٌ بالساعة المحلّيّة.
_VER_TZ = "AST-3"


def _ver_block_run(tag="1.143.1", git=True, at=_VER_AT, **env):
    """⇒ (رمزُ الخروج، الرقمُ كما يراه أمرٌ ابنٌ كـ`dev/build.sh`، السجلّ) لكتلة [VER-01] من build.sh
    مستخرَجةً، تحت `set -euo pipefail`، في جذرٍ مؤقّت: `jq` مزيَّفٌ يعيد `tag`، و`ROOT` مستودعٌ بإيداعٍ
    ساعتُه `at` وساعةُ مؤلّفه `_VER_AUTHOR_AT` (أو مجلّدٌ بلا git)، و`TZ` منطقةٌ غيرُ UTC."""
    import subprocess
    import tempfile as _tf
    bash = _bash()
    assert bash, "لا bash لتشغيل كتلة الإصدار [VER-01]"
    b = _read(os.path.join(BUILD, "build.sh"))
    i = b.find("# ── [VER-01]")
    j = b.find('log "الإصدار: ${RELEASE_VERSION', i)
    assert i != -1 and j != -1, "كتلةُ [VER-01] غائبةٌ من build.sh"
    block = b[i:b.index("\n", j) + 1]
    with _tf.TemporaryDirectory() as d:
        up, tools, root = (os.path.join(d, x) for x in ("up", "bin", "root"))
        for x in (os.path.join(up, "upstream"), tools, root):
            os.makedirs(x)
        with open(os.path.join(up, "upstream", "stable.json"), "w", encoding="utf-8") as fh:
            fh.write('{"tag": "%s"}\n' % tag)
        with open(os.path.join(tools, "jq"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write("#!/bin/sh\necho %s\n" % tag)
        os.chmod(os.path.join(tools, "jq"), 0o755)
        genv = dict(os.environ, GIT_CEILING_DIRECTORIES=d.replace("\\", "/"), TZ=_VER_TZ)
        for k in ("RELEASE_VERSION", "SKIP_SOURCE"):
            genv.pop(k, None)
        if git:
            ge = dict(genv, GIT_COMMITTER_DATE=at, GIT_AUTHOR_DATE=_VER_AUTHOR_AT)
            # ‏بلا توقيع: إعدادُ git العامّ قد يوقّع بمفتاح المطوّر وينتظر كلمةَ سرّه
            for cmd in (["init", "-q"], ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
                                         "commit", "-q", "--allow-empty", "-m", "t"]):
                subprocess.run(["git", "-C", root] + cmd, env=ge, check=True, capture_output=True, timeout=60)
        sp = os.path.join(d, "s.sh")
        # ‏PATH يُمدّ داخل bash: على ويندوز فاصلُ PATH الخارجيّ `;` لا يحتمل `/c/…`
        with open(sp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("set -euo pipefail\nPATH=\"$2:$PATH\"\nlog() { echo \"$*\"; }\ncd \"$1\"\n" + block
                     + "bash -c 'echo \"RV=${RELEASE_VERSION:-}\"'\n")
        e = dict(genv, ROOT=root.replace("\\", "/"), PY_BIN=sys.executable.replace("\\", "/"), **env)
        r = subprocess.run([bash, sp.replace("\\", "/"), up.replace("\\", "/"), _posix(tools)], env=e, capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=60)
    m = re.search(r"^RV=(.*)$", r.stdout, re.M)
    return r.returncode, (m.group(1) if m else None), r.stdout + r.stderr


@check("رقمُ الإصدار من ساعة الإيداع، ويصل إلى dev/build.sh [VER-01]")
def _release_version_from_commit():
    """المنصّاتُ الخمس تبني الإيداعَ نفسَه في ساعاتٍ مختلفة: رقمٌ من ساعة البناء يفترق (‏0989e19:
    ‏macOS arm64 ‏18205 والبقيّةُ 18204). والرقمُ يُصدَّر، فيراه `dev/build.sh` ثمّ `get_repo.sh`."""
    rc, rv, log = _ver_block_run()
    assert rc == 0 and rv == "1.143.18204", (
        "إيداعٌ في %s ⇒ الرقمُ %r (خروج %d)، والمطلوب 1.143.18204 — الرقمُ من ساعة الإيداع لا ساعةِ البناء "
        "[VER-01]\n%s" % (_VER_AT, rv, rc, log[-300:]))
    # ‏2027-01-01 ‏03:00 UTC: يومُ السنة 1 ⇒ ‏1×24+3 = 27، يُحشى إلى 0027 كما يحشو المنبع.
    rc, rv, _ = _ver_block_run(at="2027-01-01T03:00:00Z")
    assert rc == 0 and rv == "1.143.10027", (
        "إيداعٌ في 2027-01-01T03:00Z ⇒ الرقمُ %r، والمطلوب 1.143.10027 — الساعةُ أربعُ خاناتٍ محشوّةٌ بالأصفار "
        "[VER-01]" % rv)
    rc, rv, _ = _ver_block_run(RELEASE_VERSION="1.143.10001")
    assert rc == 0 and rv == "1.143.10001", "رقمٌ مضبوطٌ سلفًا صار %r — يُحترم ولا يُكتب فوقه [VER-01]" % rv
    b = _read(os.path.join(BUILD, "build.sh"))
    assert -1 < b.find("# ── [VER-01]") < b.find("bash dev/build.sh"), "كتلةُ [VER-01] بعد dev/build.sh — لا تصله [VER-01]"


@check("رقمُ الإصدار يبقى لختم المنبع حيث لا يصحّ ختمُ الإيداع [VER-01]")
def _release_version_fallbacks():
    """بلا git لا ساعةَ إيداع؛ ووسمٌ رقمُه الثالث غيرُ خانةٍ من 0–5 يرفضه تعبيرُ `get_repo.sh` من رقمٍ
    جاهز فيُسقط البناء؛ ومع SKIP_SOURCE=yes الرقمُ من dev/build.env والسجلُّ يقول ذلك."""
    rc, rv, _ = _ver_block_run(git=False)
    assert rc == 0 and rv == "", "بلا git ⇒ الرقمُ %r (خروج %d)، والمطلوب ألّا يُضبط [VER-01]" % (rv, rc)
    for tag in ("1.143.6", "1.143.10"):
        rc, rv, _ = _ver_block_run(tag=tag)
        assert rc == 0 and rv == "", (
            "الوسم %s ⇒ الرقمُ %r — يرفضه get_repo.sh فيسقط البناء، والمطلوب ألّا يُضبط [VER-01]" % (tag, rv))
    rc, rv, log = _ver_block_run(SKIP_SOURCE="yes")
    assert rc == 0 and rv == "" and "dev/build.env" in log and "1.143.1" not in log, (
        "SKIP_SOURCE=yes ⇒ الرقمُ %r والسجلّ %r — dev/build.env هو المصدر، ولا يُطبع رقمٌ لا يُبنى به "
        "[VER-01]" % (rv, log[-200:]))


@check("كلُّ منصّةٍ تُعلِنُها الصفحةُ تُبنى وتُغلَّف [PKG-01]")
def _every_advertised_platform_is_actually_built():
    """صفحةُ التنزيل تُعلِن ثمانيَ منصّاتٍ ولا يُبنى منها إلّا ثلاث.

    والأثرُ ليس نقصَ ميزةٍ بل **إعلانٌ يُنقَض في الشاشة نفسِها**: خمسةُ صفوفٍ
    رماديّةٍ تقول «لم يُبنَ بعد» من ثمانٍ — أي أنّ أغلبَ الجدول «لا»، والانطباعُ
    الأوّل «مشروعٌ ناقص». وجدولُ المتطلّبات تحتَه يَعِد صراحةً بـ«macOS 12 أو
    أحدث · Intel أو Apple Silicon» — وعدٌ في الجدول ونقضُه في الجدول نفسِه.

    والضلعان يُقاسان معًا لأنّ أحدَهما وحدَه لا يكفي: فرعُ تغليفٍ بلا صفٍّ في
    المصفوفة شيفرةٌ لا تُشغَّل، وصفٌّ بلا فرعٍ وظيفةُ ساعةٍ تنتهي بلا ملفّ.
    """
    import json as _json
    import re as _re

    site = _json.loads(_read(os.path.join(ROOT, "site", "data", "site.json")))
    ids = [p["id"] for p in site["platforms"]]
    assert len(ids) >= 6, (
        "لم تُقرَأ إلّا %d منصّةً في صفحة التنزيل — تغيّرت البنية؛ لا يُترَك "
        "الحارسُ يقيس الهواء [PKG-01]" % len(ids))

    # ── ١ · المُغلِّفُ يعرف كلَّ معرّف ──
    # المعرّفاتُ فيه مكتوبةٌ بمعماريّةٍ متغيّرة (`win-$VSCODE_ARCH-zip`)، فيُوضَع
    # مكانَها ما يطابقها قبل المقارنة.
    pkg_raw = _read(os.path.join(ROOT, "build", "package_assets.sh"))

    # ── ويُقاس النصُّ **الحيّ** لا التعليقات ──
    # كان المقياسُ يقرأ الملفَّ خامًّا، فحذفُ حلقة التحقّق كلِّها مع إبقاء أضلاعها
    # الثلاثة في تعليقٍ يمرّ أخضرَ حرفًا بحرف (قِيس: مرّت، و`bash -n` سليم).
    # فالاشتراطُ على ثلاث سلاسلَ بدل واحدةٍ لم يُغلق الثقب — نقله من سلسلةٍ إلى
    # ثلاث. والإغلاقُ هو تجريدُ التعليقات.
    def _sh_strip(text):
        out = []
        for line in text.splitlines(True):
            q = None
            for i, ch in enumerate(line):
                if q:
                    if ch == q:
                        q = None
                elif ch in "'\"":
                    q = ch
                elif ch == "#" and (i == 0 or line[i - 1] in " \t"):
                    line = line[:i] + ("\n" if line.endswith("\n") else "")
                    break
            out.append(line)
        return "".join(out)

    pkg = _sh_strip(pkg_raw)

    # ‏`want` لا مجرّدُ ورودٍ في الملفّ: الاسمُ يظهر في السكربت ثلاثَ مرّاتٍ
    # (الشرطُ ومهمّةُ gulp واسمُ المخرَج)، فـ«موجودٌ في النصّ» أضعفُ ممّا يلزم.
    #
    # ⚠️ **وحدُّ هذا الحارس معلَنٌ هنا**: هو يقيس أنّ الاسمَ مكتوبٌ في شرطِ `want`،
    # **لا أنّ الفرعَ يُنفَّذ**. فمن لفَّ الفرعَ بشرطٍ كاذبٍ أو أفرغ جسمَه يمرّ
    # خضراءَ عليه (جُرِّب: مرّت). وتنفيذُ Bash ساكنًا ليس متاحًا، فالطبقةُ التي
    # تمسك ذلك هي **وقتُ التشغيل**: `package_assets.sh` يتحقّق في نهايته أنّ كلَّ
    # أصلٍ طُلِب قد وُلِد له ملفٌّ فعلًا، ويسقط بخطأٍ يسمّي المنصّةَ إن لم يُولَد.
    # حارسان في طبقتين، وادّعاءُ كلٍّ منهما بقدره — **وهذا الحارسُ يشترط بقاءَ
    # أخيه**: إفراغُ تلك الحلقة في السكربت كان يمرّ خضراءَ هنا، فتنهار الطبقةُ
    # الثانيةُ بلا أثرٍ بينما يُحيل هذا التعليقُ إليها.
    # والشرطُ على **الحلقة** لا على الرسالة: إبقاءُ السلسلة في تعليقٍ مع إفراغ
    # الحلقة كان يمرّ أخضر. فتُشترَط أضلاعُها الثلاثةُ معًا — المسحُ والشرطُ
    # والخروج — إذ لا ينفع واحدٌ منها بلا صاحبَيه.
    for _need in ('for a in $ASSETS', 'compgen -G "$DIST/$STEM-$a."*', "exit 1"):
        assert _need in pkg, (
            "فحصُ «كلُّ أصلٍ طُلِب قد وُلِد» ناقصٌ في `build/package_assets.sh`: "
            "ينقص `%s`. وهو الطبقةُ الوحيدةُ التي تمسك فرعًا مكتوبًا لا يُنفَّذ — "
            "وبدونه يخرج المُغلِّفُ بـ0 و`dist/` فارغة، ويرفع `upload-artifact` "
            "لا شيء، والسيرُ أخضر [PKG-01]" % _need)
    # ‏`codesign --verify` كذلك: بناءُ ماك بلا توقيعٍ صالحٍ لا يُقلِع على Apple
    # Silicon البتّة (النواةُ ترفض تنفيذَه)، وذلك عطبٌ لا يظهر إلّا عند المستخدم.
    assert "codesign --verify" in pkg, (
        "‏`codesign --verify` زال من `build/package_assets.sh` — فتوقيعٌ فاشلٌ "
        "يمرّ صامتًا، وحزمةُ ماك تُشحَن غيرَ قابلةٍ للإقلاع على Apple Silicon [PKG-01]")
    assert "طُلِبَ تغليفُها ولم يُولَد لها ملفّ" in pkg, (
        "فحصُ «كلُّ أصلٍ طُلِب قد وُلِد» زال من `build/package_assets.sh` — وهو "
        "الطبقةُ الوحيدةُ التي تمسك فرعًا مكتوبًا لا يُنفَّذ. وبدونه يخرج المُغلِّفُ "
        "بـ0 و`dist/` فارغة، ويرفع `upload-artifact` لا شيء، والسيرُ أخضر [PKG-01]")
    def _covered(pid):
        cands = {pid}
        for arch in ("x64", "arm64"):
            cands.add(pid.replace("-" + arch + "-", "-$VSCODE_ARCH-"))
            if pid.endswith("-" + arch):
                cands.add(pid[:-len(arch)] + "$VSCODE_ARCH")
        return any(_re.search(r'want\s+"?' + _re.escape(c) + r'"?(\s|$|;|\|)', pkg)
                   for c in cands)

    missing_pkg = [p for p in ids if not _covered(p)]
    assert not missing_pkg, (
        "منصّةٌ تُعلِنُها صفحةُ التنزيل ولا فرعَ تغليفٍ لها في "
        "`build/package_assets.sh`:\n       " + "\n       ".join(missing_pkg)
        + "\n       الأثر: صفٌّ رماديٌّ دائمٌ يقول «لم يُبنَ بعد» ولا شيءَ يبنيه [PKG-01].")

    # ── ٢ · والمصفوفةُ تطلُبه فعلًا ──
    wf = _read(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml"))
    declared = set()
    for m in _re.finditer(r"assets:\s*([A-Za-z0-9 _.-]+?)\s*[,}]", wf):
        declared.update(m.group(1).split())
    assert declared, (
        "لا حقلَ `assets:` في مصفوفة البناء — تغيّرت صيغةُ السير؛ يُحدَّث الحارس [PKG-01]")
    missing_ci = [p for p in ids if p not in declared]
    assert not missing_ci, (
        "منصّةٌ تُعلِنُها الصفحةُ ولا تبنيها مصفوفةُ البناء:\n       "
        + "\n       ".join(missing_ci)
        + "\n       الأثر: فرعُ تغليفٍ مكتوبٌ لا يُشغّلُه أحدٌ [PKG-01].")
    stray = [d for d in sorted(declared) if d not in ids and d != "web"]
    assert not stray, (
        "المصفوفةُ تبني معرّفًا لا تعرفه صفحةُ التنزيل: " + ", ".join(stray)
        + " — وظيفةُ ساعةٍ تُنتِج أصلًا لا يظهر في الجدول [PKG-01].")

    # ── ٣ · ونسخةُ الويب أصلٌ خارجَ الجدول [WEB-11] ──
    # لا صفَّ لها في الصفحة فلا يطلبها الضلعان أعلاه، ولا يراها أحدٌ إن سقطت: يبقى الإصدارُ بلا
    # نسخة ويب، ويبقى المضيفُ الثابتُ على السابق. فتُطلَب في صفِّ لينكس x64 وحدَه — مرّتان
    # أصلان بالاسم نفسِه يكتب ثانيهما فوق أوّلهما — وبفرعٍ يتحقّق من الشجرة قبل أن يحزمها.
    _web_rows = [m.group(1).strip() for m in _re.finditer(
        r"-\s*\{\s*name:\s*([^,]+),[^}]*?assets:\s*[^,}]*(?<![\w-])web(?![\w-])", wf)]
    assert _web_rows == ["لينكس x64"], (
        "نسخةُ الويب (‏`web` في `assets:`) تُحزَم من صفِّ «لينكس x64» وحدَه، ووُجدت في: %r — "
        "فإمّا إصدارٌ بلا نسخة ويب، وإمّا أصلان بالاسم نفسِه [WEB-11]" % (_web_rows,))
    for _need in ('want web', 'patch_web_host.py" --verify "$WEB"', 'web_tree.py" pack "$WEB" "$DIST/$STEM-web.tar.gz"'):
        assert _need in pkg, (
            "فرعُ نسخة الويب في `build/package_assets.sh` ينقصه `%s`: شجرةٌ لم تُتحقَّق تُحزَم كما هي، "
            "أو لا تُحزَم أصلًا [WEB-11]" % _need)


@check("سكربتاتُ البناء تطبع العربيّةَ بـUTF-8 لا بترميز الطرفيّة [ENC-01]")
def _scripts_print_utf8():
    """كلُّ بايثون في `build/` و`tests/bundle/` و`patches/` و`tests/apply/` يطبع نصًّا غيرَ ASCII يحوّل خرجَه إلى UTF-8.

    على ويندوز في CI خرجُ بايثون أنبوبٌ بترميز النظام (cp1252) لا يحمل العربيّة: سقط
    `build/lib/help_data.py` بعد أن كتب بياناته، فأسقط بناءَي ويندوز (#51) وماك ولينكس خضراء.
    والإصلاحُ في كلّ سكربت: ‏`reconfigure(encoding="utf-8")` — استدعاءً في الشيفرة لا كلمةً في تعليق.
    و`tests/bundle/` معها لأنّ L2 يُشغَّل على المنصّات الخمس. وما يرث التحويلَ باستيراد وحدةٍ
    (‏`tests/docs/`) لا يُفحَص ساكنًا هنا، بل تشغيلًا في `quick-windows`. و`patches/` (المنفِّذ) و`tests/apply/`
    (‏L1) يُشغَّلان من البناء والطرفيّة كذلك — ويُحلَّلان هنا، فخطأُ صياغةٍ فيهما يُحمِّر الفحص."""
    import ast as _ast

    def _reconfigures(tree):
        return any(isinstance(n, _ast.Call) and isinstance(n.func, _ast.Attribute)
                   and n.func.attr == "reconfigure"
                   and any(k.arg == "encoding" and isinstance(k.value, _ast.Constant)
                           and str(k.value.value).lower().replace("-", "") == "utf8" for k in n.keywords)
                   for n in _ast.walk(tree))
    files = sorted(glob.glob(os.path.join(ROOT, "build", "**", "*.py"), recursive=True)
                   + glob.glob(os.path.join(ROOT, "tests", "bundle", "**", "*.py"), recursive=True)
                   + glob.glob(os.path.join(ROOT, "patches", "*.py"))
                   + glob.glob(os.path.join(ROOT, "tests", "apply", "*.py")))
    assert files, "لا بايثون في build/ ولا tests/bundle/ — الفحصُ يقيس الهواء [ENC-01]"
    bad = []
    for f in files:
        src = _read(f)
        tree = _ast.parse(src)
        prints = any(isinstance(n, _ast.Call) and (
            (isinstance(n.func, _ast.Name) and n.func.id == "print")
            or (isinstance(n.func, _ast.Attribute) and n.func.attr == "write"))
            for n in _ast.walk(tree))
        arabic_text = any(isinstance(n, _ast.Constant) and isinstance(n.value, str)
                          and any(ord(ch) > 127 for ch in n.value) for n in _ast.walk(tree))
        if prints and arabic_text and not _reconfigures(tree):
            bad.append(os.path.relpath(f, ROOT).replace(os.sep, "/"))
    assert not bad, (
        "يطبع نصًّا غيرَ ASCII ولا يحوّل خرجَه إلى UTF-8: %s — على ويندوز يسقط بـUnicodeEncodeError. "
        "أضِف `for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding=\"utf-8\")` [ENC-01]" % "، ".join(bad))

# مخرجاتُ الطقم المُتجاهَلة تحت `tests/`: كلُّ سطرٍ في `.gitignore` يبدأ بـ`/tests/` يجب أن يكون
# هنا. إضافةُ مخرجٍ جديد تمرّ بهذه القائمة فتُرى في المراجعة، بدل أن يتراكم في مجلّدٍ مُتجاهَلٍ لا
# يراه أحد (هكذا تراكمت في `runtime/artifacts/` عشراتُ الميغابايتات من ذاكرة Chromium).
TESTS_IGNORED_OUTPUTS = {
    "/tests/runtime/artifacts/",          # لقطات L3 و`electron.log`
    "/tests/perf/.runs/",                 # قياساتُ الإقلاع والثراء
    "/tests/meta/.mutation.lock",         # قفلُ تشغيلة الطفرات
    "/tests/meta/.mutation-journal.json", # سجلُّ تشغيلة الطفرات
    "/tests/meta/.mutants-fixing/",       # كتابةُ `mutants_spec.py --fix` المؤقّتة [TST-05]
    "/tests/meta/mutants.new/",           # كتابةُ `migrate_mutants.py` المؤقّتة [TST-05]
    "/tests/meta/mutants.old/",           # السجلُّ السابق أثناء استبداله [TST-05]
    "/tests/meta/mutants.json.migrating", # الملفُّ القديم مُخفًى أثناء الترحيل [TST-05]
}


@check("ملفُّ مستخدم Electron خارج المستودع، ومخرجاتُ الطقم معلنة [TST-01]")
def _l3_profiles_outside_repo():
    """كلُّ مُطلِقٍ يمرّر `--user-data-dir=` يبنيه تحت `tmpdir()` لا تحت الشجرة.

    ملفُّ المستخدم هو ما يكبر: Cache وGPUCache وCachedData، عشراتُ الميغابايتات لكلّ تشغيلة.
    كان `launch.mjs` يضعه في `runtime/artifacts/`، وهو مُتجاهَل، فتراكم بلا أن يراه `git status`.

    **يُتتبَّع المعرّفُ إلى إسناده**، لا يُقرأ سطرُ الوسيط وحده: الوسيطُ عادةً `${userData}`، و
    `userData = join(tmp, …)`، و`tmp = mkdtempSync(join(tmpdir(), …))`. فحصُ السطر وحده يفوته
    انحرافُ الإسناد (‏`mkdtempSync(join(ARTIFACTS, …))`)، ووجودُ `tmpdir()` في أيّ موضعٍ من الملفّ
    لا يعني أنّ **هذا** المسارَ تحته. فتُجمَع نصوصُ الإسنادات المتّصلة (حتّى أربع خطوات)، ويُشترط
    أن تبلغ `tmpdir()` وألّا تمرّ بجذرٍ من الشجرة.

    و`.gitignore`: كلُّ سطرٍ يذكر `tests/` (مثبَّتًا بـ`/` أو لا) يجب أن يكون في
    `TESTS_IGNORED_OUTPUTS`. الأنماطُ العامّة بلا `tests/` (‏`*.log`، `__pycache__/`،
    `node_modules/`، `.vscode-test/`) مستثناة عمدًا: مخلّفاتُ أدواتٍ في كلّ المستودع لا مخرجاتُ
    الطقم، ولا يكتب فيها مُطلِقٌ ملفَّ مستخدم.
    """
    REPO_ROOTS = re.compile(r"\b(ARTIFACTS|HERE|ROOT|UP|__dirname|process\.cwd)\b")
    ARG = re.compile(r"--user-data-dir=\$\{([^}]*)\}")
    IDENT = re.compile(r"[A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*")
    CALLS = {"join", "resolve", "mkdtempSync", "tmpdir", "String", "process.pid"}

    # النصوصُ الحرفيّة تُفرَّغ قبل استخراج الأسماء: `"…/p-"` لا يجوز أن يقود إلى متغيّرٍ اسمُه `p`.
    LITERAL = re.compile(r"\"[^\"]*\"|'[^']*'|`[^`$]*`")

    def chain(text, expr, depth=4):
        """نصوصُ `expr` وكلِّ إسنادٍ يغذّيه، حتّى `depth` خطوات."""
        seen, todo, out = set(), [expr], [expr]
        for _ in range(depth):
            nxt = []
            for e in todo:
                for name in IDENT.findall(LITERAL.sub('""', e)):
                    if name in seen or name in CALLS:
                        continue
                    seen.add(name)
                    pat = r"(?<![\w$.])" + re.escape(name) + r"\s*=(?!=)\s*([^;\n]+)"
                    for m in re.finditer(pat, text):
                        out.append(m.group(1))
                        nxt.append(m.group(1))
            todo = nxt
        return out

    found, bad = 0, []
    for path in sorted(glob.glob(os.path.join(ROOT, "tests", "**", "*.mjs"), recursive=True)):
        text = _read(path)
        # كلُّ ظهورٍ للراية في الشيفرة (لا التعليقات) يجب أن يكون بصيغة القالب `${…}`: الجمعُ
        # (‏`"--user-data-dir=" + p`) لا يتتبّعه الحارس، وكان الملفُّ يسقط من البحث كلّه بصمت.
        # والعدّان كلاهما على سطور الشيفرة: تعليقٌ فيه `${…}` لا يجوز أن يُحمِّر الحارس.
        code = [ln for ln in text.splitlines() if not ln.lstrip().startswith(("//", "*", "/*"))]
        exprs = ARG.findall("\n".join(code))
        raw = sum(ln.count("--user-data-dir=") for ln in code)
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        if raw != len(exprs):
            bad.append(rel + ": --user-data-dir بصيغةٍ لا يتتبّعها الحارس — استعمل القالب `--user-data-dir=${…}`")
        if not exprs:
            continue
        found += 1
        for expr in exprs:
            parts = chain(text, expr)
            hit = [p.strip() for p in parts if REPO_ROOTS.search(p)]
            if hit:
                bad.append(rel + ": ${" + expr + "} ← " + hit[0])
            elif not any("tmpdir()" in p for p in parts):
                bad.append(rel + ": ${" + expr + "} لا يبلغ tmpdir()")
    # شاهدُ التفعيل: المُطلِقاتُ الحيّةُ اليوم أحدَ عشر؛ واحدٌ على الأقلّ يُثبت أنّ البحث يرى.
    assert found >= 1, "لا مُطلِقَ يمرّر --user-data-dir تحت tests/ — البحثُ لا يرى شيئًا [TST-01]"
    assert not bad, ("ملفُّ مستخدم Electron يُبنى داخل المستودع (يتراكم فيه مُتجاهَلًا): "
                     + " ؛ ".join(bad) + " — ابنِه بـmkdtempSync(join(tmpdir(), …)) [TST-01]")

    ignored = [ln.strip() for ln in _read(os.path.join(ROOT, ".gitignore")).splitlines()
               if "tests/" in ln and not ln.strip().startswith("#")]
    assert ignored, "لا سطرَ يذكر tests/ في .gitignore — القراءةُ معطوبة [TST-01]"
    stray = [ln for ln in ignored if ln not in TESTS_IGNORED_OUTPUTS]
    assert not stray, ("مخرجٌ مُتجاهَلٌ جديد تحت tests/ غيرُ معلَن: " + ", ".join(stray)
                       + " — أضِفه إلى TESTS_IGNORED_OUTPUTS بسببٍ مكتوب [TST-01]")


# صعودٌ بالعدّ مسموحٌ به تحت `tests/`، بسببٍ مكتوب. المفتاح (الملفّ، نصٌّ من السطر)، والإعفاءُ
# للمقطع المطابَق **داخل** ذلك النصّ وحده، لا للسطر كلِّه: صعودٌ آخرُ في السطر نفسِه يُرى. والمدخلُ
# الذي لم يعد يطابق شيئًا يُفشِل الفحص، فلا تبقى القائمةُ تغطّي ما زال.
CLIMB_ALLOWED = {
    ("tests/run.sh", '"$HERE/../.upstream/'):
        "المشغّلُ في جذر tests/ ويبقى فيه بعد النقل؛ `..` منه هو جذرُ المستودع دائمًا",
    ("tests/run.sh", '"$HERE/../extensions/'):
        "المشغّلُ في جذر tests/ ويبقى فيه بعد النقل؛ `..` منه هو جذرُ المستودع دائمًا",
    ("tests/bundle/check_injected.py", "os.path.dirname(os.path.dirname(_apps[0]))"):
        "يصعد داخل حزمة التطبيق المبنيّة (‏resources/app ← الجذر المُوزَّع)، لا داخل المستودع",
    ("tests/docs/site_guard/core.py", "DOCS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))"):
        "‏site_guard حزمةٌ فرعيّةٌ من docs/ تنتقل معها؛ أبوها هو docs/ أينما كانت",
    ("tests/docs/dl_sandbox.js", "'data-base' ? '..'"):
        "قيمةُ سِمةٍ في DOM وهميّ (‏data-base لصفحةٍ في مجلّدٍ فرعيّ)، لا مسارُ ملفّ",
    ("tests/docs/site_guard/guides.py", 'if joined == ".." or joined.startswith("../"):'):
        "يحلّ رابطَ href داخل مخرَج الموقع كما يحلّه المتصفّح ويرفض ما خرج منه، لا يصعد في المستودع",
    ("tests/docs/site_guard/guides.py", 'if path.endswith("/") or path in ("", ".", ".."):'):
        "رابطُ href ينتهي بمجلّدٍ فيُكمَل بـ index.html كما يفعل المضيف، لا مسارُ ملفٍّ في المستودع",
    ("tests/docs/test_render_md.py", 'DOCS_BASE = ".."'):
        "أصلُ الموقع من صفحةٍ في التوثيق كما يمرّره build.py إلى render_md لروابط الصور، لا مسارُ ملفّ",
    ("tests/meta/mutation.mjs", '!r.split("/").includes("..")'):
        "يرفض `..` في مسارات الطفرات، لا يصعد بها",
    ("tests/meta/mutants_spec.py", 'all(p not in ("", os.curdir, os.pardir) for p in gf.split("/"))'):
        "يرفض الصعودَ في `guardFile` كي لا يكتب `--fix` خارج مجلّد المُصابات، لا يصعد به",
    ("tests/static/test_lint_framework.py", 'js(m("a", os.pardir + "/x.py"))'):
        "حارسٌ مزيَّفٌ يصعد في حالةِ اختبارٍ لذلك الرفض، لا مسارٌ يُفتَح",
    ("tests/meta/mutation.mjs", '.replace("$HERE/../", "")'):
        "يحوّل نصَّ run.sh (‏`$HERE/../extensions/…`) إلى مسارٍ من الجذر، لا يصعد بنفسه",
    ("tests/static/test_urls.py", '(os.pardir, "bin", "bash.exe"), (os.pardir, os.pardir, "bin", "bash.exe")'):
        "يصعد من مجلّد git.exe المثبَّت إلى bash.exe بجواره، لا داخل المستودع",
    ("tests/static/test_cloudflare_job.py", '(os.pardir, "bin", "bash.exe"), (os.pardir, os.pardir, "bin", "bash.exe")'):
        "يصعد من مجلّد git.exe المثبَّت إلى bash.exe بجواره، لا داخل المستودع",
    ("tests/static/test_app_deploy.py", '(os.pardir, "bin", "bash.exe"), (os.pardir, os.pardir, "bin", "bash.exe")'):
        "يصعد من مجلّد git.exe المثبَّت إلى bash.exe بجواره، لا داخل المستودع",
    ("tests/static/lint_checks/core.py", "os.path.dirname(os.path.dirname(os.path.realpath(git)))"):
        "يصعد من git.exe المثبَّت إلى جذر Git لإيجاد bash.exe، لا داخل المستودع",
}


@check("جذرُ المستودع بالبحث عن upstream.json لا بعدّ المستويات [TST-02]")
def _tests_root_by_search():
    """لا ملفَّ تحت `tests/` يبلغ جذرَ المستودع أو مجلّدًا شقيقًا بعدّ `..`.

    نقلُ ملفٍّ مستوًى واحدًا (‏`static/` ← `L0-static/…`) يكسر كلَّ صعودٍ بالعدّ بصمت: المسارُ
    يُحسَب، ويشير إلى مجلّدٍ آخر، وكثيرٌ من الفحوص يتخطّى حين لا يجد ملفَّه. فالجذرُ يُحسَب في كلّ
    ملفٍّ بأوّل أبٍ فيه `upstream.json`، وكلُّ مسارٍ آخر يُبنى منه (‏`join(ROOT, "tests", …)`).
    ولا ملفَّ مشتركًا لذلك عمدًا: استيرادُه نفسُه يحتاج مسارًا نسبيًّا، فيعود العدُّ في سطر الاستيراد.

    شاهدُ التفعيل: كلُّ إسنادٍ لـ`ROOT` يُشتقّ من موضع الملفّ (‏`HERE`، `__file__`،
    `import.meta`) يبحث عن `upstream.json` في **شيفرته** لا في تعليقه، ويُرى منها في `.py` و`.mjs`
    كليهما، ويُرى بحثُ الصدفة في `.sh`: ماسحٌ يُسقط امتدادًا بعطبٍ يحمرّ. و`ROOT` الثابتُ في اختبار
    وحدةٍ (‏`dump_norm.test.mjs`: مسارٌ مُختلَق) ليس صعودًا فلا يُعَدّ.

    والبحثُ يقف عند أقرب `upstream.json`، وشجراتُ العمل تقع داخل نسخة المالك (‏`.claude/worktrees/`).
    فشجرةٌ بلا العلامة كانت ستختبر نسخةَ المالك فوقها بلا خطأ؛ لذلك يُطابَق الجذرُ بجذر git.

    سطورُ هذا الفحص نفسِه وقائمةِ `CLIMB_ALLOWED` تُستثنى من المسح: فيها الأنماطُ التي يبحث عنها.

    **حدودُه** (صيغٌ معروفة لا برهان): يرى الجملةَ الملفوفة على أسطر، والاسمَ المُسنَد من موضع الملفّ
    (‏`D = dirname(…)` ثمّ `dirname(D)`). ولا يرى ما يمرّ عبر ثابتٍ أو حسابٍ أو دالّة: ‏`UP = '../..'`
    ثمّ `resolve(HERE, UP)`، ‏`list(…parents)[1]`، ‏`HERE.split(sep).slice(0, -2)`. مطاردتُها بأنماطٍ
    أكثر تكلّف أكثرَ ممّا تنفع؛ والمراجعةُ تراها. وما داخل نصٍّ متعدّد الأسطر (‏`${…}` في قالبٍ ممتدّ)
    يُفحص للصعود سطرًا سطرًا ولا يُضمّ. والنثرُ في docstring أو قالب يُفحص كالشيفرة، وكذلك جسمُ
    heredoc في الصدفة: المثالُ التاريخيّ مكانُه تعليقُ `#`/`//`، والمقصودُ منه في CLIMB_ALLOWED.

    **النطاقُ مجمَّد**: صيغةٌ جديدةٌ لا يراها الفحص تُضاف إلى «حدوده» أعلاه أو إلى CLIMB_ALLOWED، لا
    إلى الماسح. كلُّ جولةٍ وسّعت الماسحَ أصلحت عطبًا وكشفت التالي (مراجعةُ الجولات ٣–٥).
    """
    # ‏أوّلًا جذرُ git: في الحالة التي وُضع لها (شجرةُ عملٍ بلا `upstream.json` داخل نسخة المالك) يمسح
    # الفحصُ ملفّاتِ المالك، فلو جاء آخرًا لاختبأ السببُ وراء فشلٍ لا علاقةَ له به.
    # ‏البحثُ يتجاوز شجرةً بلا علامةٍ إلى النسخة فوقها، فيُفحَص أنّ جذرَ git ليس **تحت** الجذر المحسوب.
    # والعكسُ سليم: مستودعُنا مجلّدٌ داخل مستودعٍ أكبر (‏subtree) جذرُ git فيه **فوق** جذرنا. ولا يحمي
    # هذا إلّا تشغيلاتِ L0؛ السكربتُ المُشغَّل وحده لا يُفحَص.
    env = dict(os.environ, LC_ALL="C", LANGUAGE="C")
    try:
        top = subprocess.run(["git", "-C", HERE, "rev-parse", "--show-toplevel"],
                             capture_output=True, text=True, env=env)
    except FileNotFoundError:
        top = None
        print("       ⏭️  لا git على المسار: لم يُطابَق الجذرُ بشجرة العمل [TST-02]")
    if top is not None and top.returncode != 0:
        # خارجَ git (نسخةٌ مؤقّتة) لا شجرةَ تُطابَق. وأيُّ رفضٍ آخر (‏dubious ownership) يحمرّ لا يُتخطّى.
        assert "not a git repository" in top.stderr, (
            "git rev-parse رفض: %s — لم يُطابَق الجذرُ بشجرة العمل [TST-02]" % top.stderr.strip())
        print("       ⏭️  خارج git: لم يُطابَق الجذرُ بشجرة العمل [TST-02]")
    elif top is not None:
        t = os.path.normcase(os.path.realpath(top.stdout.strip()))
        r = os.path.normcase(os.path.realpath(ROOT))
        # ‏قرصان مختلفان (‏subst، أو نقلٌ عبر junction): لا يكون أحدُهما تحت الآخر، و`commonpath` يرمي.
        below = (t != r and os.path.splitdrive(t)[0] == os.path.splitdrive(r)[0]
                 and os.path.commonpath([t, r]) == r)
        assert not below, ("الجذرُ بالبحث %s ليس جذرَ git %s بل فوقه — شجرةُ عملٍ بلا upstream.json تختبر "
                           "النسخةَ فوقها [TST-02]" % (ROOT, top.stdout.strip()))

    # ‏أصولُ الموضع: أسماءٌ تحمل مجلّدَ الملفّ أو مسارَه. وكلُّ اسمٍ يُسنَد منها في الملفّ نفسِه
    # (‏`const D = dirname(fileURLToPath(import.meta.url))`، `P = Path(__file__).parent`) يصير أصلًا
    # هو الآخر، فلا يُفلت الصعودُ بتسمية المجلّد اسمًا غيرَ HERE. وما كان منها **مجلّدًا** (‏`dirname(`
    # أو `.parent` في إسناده) فأبوه صعود: ‏`dirname(D)`، ‏`D.parent`.
    BASE_ORIGIN = ("HERE", "__dirname", "__file__", "import.meta", "$0", "BASH_SOURCE")
    BASE_DIRS = ("HERE", "__dirname")
    ASSIGN = re.compile(r"^\s*(?:export\s+)?(?:(?:const|let|var)\s+)?([A-Za-z_$][\w$]*)\s*(?::\s*[\w.\[\]]+\s*)?=(?!=)(.*)$")
    YIELDS_DIR = re.compile(r"dirname\(|\.parent\b")
    LITERAL = re.compile(r"\"[^\"]*\"|'[^']*'|`[^`$]*`")
    DOTDOT = r"""["'`](?:\./)*\.\./"""                                         # "../…" و"./../…"

    def alt(names):
        return "(?:%s)" % "|".join(r"(?<![\w.])" + re.escape(n) + r"(?![\w$])" for n in sorted(names))

    def climbs_for(origin, dirs):
        o, d = alt(origin), alt(dirs)
        return [
            re.compile(r"dirname\([^;\n]*dirname\("),                          # dirname(… dirname(…))
            re.compile(r"dirname\((?:[\w.]+\()*\s*" + d + r"\s*\)"),            # dirname(HERE)، dirname(realpath(D))
            re.compile(r"""(["'`])\.\.\1"""),                                   # ".." مكوِّنُ مسار
            re.compile(r"new URL\(\s*" + DOTDOT),                               # new URL("../…")
            re.compile(r"""^\s*(?:import|export)\b[^;\n]*\bfrom\s*""" + DOTDOT),  # import … from "../dx/…"
            re.compile(r"\b(?:import|require)\(\s*" + DOTDOT),                  # import("../…")، require("../…")
            # ‏نسبةً إلى مجلّد العمل لا إلى الملفّ: ينكسر بالنقل وبتغيير مجلّد التشغيل كليهما.
            re.compile(r"\b(?:open|readFileSync|readFile|existsSync|statSync|readdirSync)\(\s*" + DOTDOT),
            re.compile(o + r"""[^;\n]*?["'`/\\]\.\.(?![\w.])"""),              # HERE … "../…" و"\\..\\"
            re.compile(r"\b(?:os\.(?:path\.)?)?pardir\b"),                    # os.pardir، os.path.pardir، pardir
            re.compile(r"^\s*from\s+\.\."),                                    # from ..x import y
            re.compile(r"\brsplit\(\s*os\.sep"),                                # HERE.rsplit(os.sep, 2)[0]
            re.compile(r"\bsplit\(\s*" + d + r"\s*\)\s*\[\s*0"),               # os.path.split(HERE)[0]
            re.compile(r"\.parent\s*\.parent\b|\.parents\[\s*-?\d+\s*\]|\bHERE\w*\.parent\b|"
                       + d + r"\)?\.parent\b"),                                 # pathlib
        ]
    SH_CLIMBS = [
        re.compile(r"/\.\.(?![\w.])"),                                      # …/.. أيًّا كان ما بعده
        re.compile(r"\b(?:cd|pushd)\s+\.\.(?![\w.])"),
        re.compile(r"""dirname\s+["']?\$\(\s*dirname"""),
        re.compile(r"""(?:^|[;&|]\s*|\s)(?:source|\.)\s+["']?(?:\./)*\.\./"""),  # . ../lib.sh
    ]
    ROOT_DEF = re.compile(r"^\s*(?:export\s+)?(?:(?:const|let|var)\s+)?ROOT\s*(?::\s*[\w.\[\]]+\s*)?=(?!=)(.*)$")
    FROM_HERE = re.compile(alt(BASE_ORIGIN))
    # ‏التعليقُ الذيليّ يُحذف لفحص `ROOT` وحده (كي لا يكفيه `# upstream.json` في التعليق). أمّا أنماطُ
    # الصعود فتجري على السطر كاملًا: الحذفُ يقطع ما بعد `" # "` أو `"https:// "` داخل نصٍّ فيُخفي شيفرةً.
    TAIL = {".py": re.compile(r"(?:^|\s)#\s.*$"), ".sh": re.compile(r"(?:^|\s)#\s.*$")}
    TAIL_JS = re.compile(r"(?:^|\s)//\s.*$")
    SH_SEARCH = re.compile(r"""\[\s*!?\s*-f\s+["']?\$\w+/upstream\.json""")
    JOIN_MAX = 12

    TRIPLE = re.compile(r'"""[\s\S]*?"""|' + r"'''[\s\S]*?'''")
    BARE_JS = re.compile(r"`[^`]*`")  # ‏قالبُ JS المُغلَق في سطره، بـ`${…}` أو بدونه
    ESCAPED = re.compile(r"\\.")      # ‏`"'\""`: الاقتباسُ المُهرَّب لا يُغلق نصًّا ولا يفتحه
    # ‏تعبيرٌ نمطيٌّ في JS (‏`/`/`): يُفرَّغ قبل البحث عن قالب، وإلّا ظُنّت علامتُه فتحًا.
    REGEX_JS = re.compile(r"([=(,:!&|?;{}]\s*|^\s*|\breturn\s+)/(?![/*])(?:\[[^\]\n]*\]|[^/\n\[])+/[a-z]*")
    JS_EXT = (".mjs", ".js", ".cjs")

    def scan_line(s, quotes, comment, triples):
        """⇒ (السطرُ بنصوصٍ مفرَّغة حتّى التعليق، فاتحُ نصٍّ متعدّد الأسطر أو None). يمرّ حرفًا حرفًا:
        الاقتباسُ الثلاثيّ يُرى **قبل** أن يُفرَّغ المفرد (التعبيرُ النمطيّ كان يأكل الفاتحَ فلا يُتتبَّع docstring)،
        و`#`/`//` داخل نصٍّ ليس تعليقًا. والقالبُ (‏`` ` ``) الذي لا يُغلق في سطره فاتح؛ والمفردُ غيرُ المُغلق
        يُترك (خطأُ صياغةٍ لا نصٌّ ممتدّ)."""
        out, i = [], 0
        while i < len(s):
            t = next((x for x in triples if s.startswith(x, i)), None)
            if t:
                return "".join(out), t
            if s.startswith(comment, i):
                break
            c = s[i]
            if c in quotes:
                j = s.find(c, i + 1)
                if j < 0:
                    if c == "`":
                        return "".join(out), "`"
                    break
                out.append('""')
                i = j + 1
                continue
            out.append(c)
            i += 1
        return "".join(out), None

    def physical(text, ext):
        """⇒ [(رقمُ السطر، السطرُ كاملًا، شيفرتُه بلا تعليقٍ ذيليّ، شيفرتُه بنصوصٍ مفرَّغة، داخلَ نصّ؟)]
        لكلّ سطرٍ غيرِ تعليق، و⇒ موضعَ نصٍّ متعدّد الأسطر لم يُغلق حتّى آخر الملفّ (أو None).

        تتبُّعُ النصوص متعدّدة الأسطر (‏docstring بايثون، قالبُ JS) يخدم **عدَّ الأقواس وفحوصَ رأس
        السطر وحدها**: سطرٌ داخل نصٍّ لا يفتح جملةً ولا يُسنِد ROOT. أمّا أنماطُ الصعود فتجري على كلّ
        سطرٍ أيًّا كان الظنّ، فلا يُخفي خطأُ التتبّع صعودًا. وخطؤه يُرى: نصٌّ «مفتوح» حتّى آخر الملفّ
        يحمرّ."""
        tail = TAIL.get(ext, TAIL_JS)
        out, open_by, opened_at = [], None, None
        for no, ln in enumerate(text.splitlines(), 1):
            rest, inside = ln, bool(open_by)
            if open_by:  # داخلَ نصٍّ متعدّد الأسطر: ما بعد الإغلاق شيفرة
                at = ESCAPED.sub("__", rest).find(open_by)
                if at < 0:
                    out.append((no, ln, "", "", True))
                    continue
                # ‏ما قبل الإغلاق داخلَ النصّ (‏`  ${join(HERE, "../x")}` ثمّ الإغلاق): يُفحص للصعود كذلك.
                out.append((no, rest[:at + len(open_by)], "", "", True))
                rest, open_by, inside = rest[at + len(open_by):], None, False
            s = rest.lstrip()
            # ‏التعليقُ بصيغة لغة الملفّ: ‏`**({} …)` في بايثون شيفرةٌ لا سطرُ تعليقِ JS. و`*/ const ROOT = …`
            # في JS شيفرةٌ بعد إغلاق تعليق.
            if ext in (".py", ".sh"):
                comment = s.startswith("#")
            else:
                comment = s.startswith(("//", "/*")) or (s.startswith("*") and not s.startswith("*/"))
            if comment:
                continue
            # ‏`bare`: الشيفرةُ والنصوصُ مفرَّغة، لعدّ الأقواس. المُهرَّبُ أوّلًا، ثمّ النصوصُ المُغلقة، ثمّ
            # التعليقُ الذيليّ (فـ`# see """` لا يفتح نصًّا)، ثمّ يُبحث عن نصٍّ يُفتح ولا يُغلق: يُقطع عنده،
            # فما بعده نصٌّ لا شيفرة، وقوسُه (‏`"""… url(`) لا يفتح جملة.
            bare = ESCAPED.sub("__", rest)
            if ext == ".py":
                bare, open_by = scan_line(TRIPLE.sub('""', bare), ("'", '"'), "#", ('"""', "'''"))
            elif ext in JS_EXT:
                bare, open_by = scan_line(REGEX_JS.sub(r'\1""', bare), ("'", '"', "`"), "//", ())
            else:
                bare = tail.sub("", LITERAL.sub('""', bare))
            if open_by:
                opened_at = no
            if s:
                out.append((no, rest, tail.sub("", rest), bare, inside))
        return out, (opened_at if open_by else None)

    def statements(lines):
        """⇒ [(السطرُ الأوّل، الجملةُ مضمومة، شيفرتُها مضمومة)]: الجملةُ الممتدّة على أسطرٍ ما دامت
        أقواسُها مفتوحة (‏`dirname(⏎ dirname(…))` كما يلفّه black). الأقواسُ تُعدّ **بعد تفريغ النصوص**،
        فـ`"url("` لا يفتح جملة؛ وحتّى JOIN_MAX سطرًا."""
        out, buf, cbuf, start, n, depth = [], "", "", 0, 0, 0
        for no, raw, code, bare, _inside in lines:
            if not n:
                start, buf, cbuf = no, raw, code
            else:
                buf += " " + raw.strip()
                cbuf += " " + code.strip()
            n += 1
            depth += bare.count("(") - bare.count(")")
            if depth > 0 and n < JOIN_MAX:
                continue
            out.append((start, buf, cbuf))
            n, depth = 0, 0
        if n:
            out.append((start, buf, cbuf))
        return out

    own = os.path.abspath(__file__)
    src = _read(own).splitlines()
    a = src.index("CLIMB_ALLOWED = {")
    own_skip = set(range(a + 1, src.index("}", a) + 2))
    body, first = inspect.getsourcelines(sys._getframe().f_code)
    own_skip.update(range(first, first + len(body)))

    base = os.path.join(ROOT, "tests")
    snapshot = os.path.join(base, "apply", "snapshot") + os.sep
    bad, used, roots = {}, set(), {".py": 0, ".mjs": 0, ".sh": 0}
    # ‏os.walk لا glob: ‏glob يُسقط المجلّداتِ المخفيّة (‏`tests/.x/`) بصمت. ولا تخطّيَ «للثنائيّ»:
    # كلُّ ملفٍّ بهذه الامتدادات نصٌّ يُقرأ UTF-8 (‏regex-richness.cjs فيه NUL ويُقرأ)، وما لا يُقرأ يحمرّ.
    for path in sorted(os.path.join(d, f) for d, _, fs in os.walk(base) for f in fs):
        ext = os.path.splitext(path)[1]
        if path.startswith(snapshot) or ext not in (".py", ".mjs", ".js", ".cjs", ".sh"):
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        keys = [k for k in CLIMB_ALLOWED if k[0] == rel]
        lines, unclosed = physical(_read(path), ext)
        lines = [x for x in lines if not (path == own and x[0] in own_skip)]
        if unclosed and not (path == own and unclosed in own_skip):
            bad[(rel, unclosed, "str")] = ("%s:%d: نصٌّ متعدّد الأسطر «مفتوح» حتّى آخر الملفّ — تتبُّعُ النصوص "
                                           "ضلّ، ففحوصُ رأس السطر بعده عمياء" % (rel, unclosed))
        code_lines = [x for x in lines if not x[4]]
        # ‏فحصُ ROOT وتتبّعُ الأسماء على كلّ سطرٍ غيرِ تعليق كذلك: خطآن في تتبّع النصوص يتعادلان في آخر
        # الملفّ فلا يراهما شاهدُ «المفتوح»، وما بينهما شيفرةٌ ظُنّت نصًّا. إصابةٌ زائدةٌ في docstring
        # تحمرّ ظاهرةً، واسمٌ زائدٌ يزيد الأنماطَ فقط؛ فلا يُعمي خطأُ التتبّع فحصًا، بل يمسّ الضمَّ وحده.
        any_lines = [(n_, c_ or r_) for n_, r_, c_, _b, _i in lines]

        origin, dirs = set(BASE_ORIGIN), set(BASE_DIRS)
        for _ in range(3):  # سلاسلُ الأسماء: D من import.meta، ثمّ E من D …
            o = re.compile(alt(origin))
            for _no, c in any_lines:
                m = ASSIGN.match(c)
                # ‏النصوصُ الحرفيّة تُفرَّغ: ‏`{ "$HERE": "tests" }` نصٌّ لا موضعُ ملفّ.
                if m and m.group(1) != "ROOT" and o.search(LITERAL.sub('""', m.group(2))):
                    origin.add(m.group(1))
                    if YIELDS_DIR.search(m.group(2)) or re.fullmatch(r"\s*" + alt(dirs) + r"\s*;?\s*", m.group(2)):
                        dirs.add(m.group(1))
        pats = climbs_for(origin, dirs) + (SH_CLIMBS if ext == ".sh" else [])
        joined = statements(code_lines)

        # ‏إسنادُ ROOT: على الجملة المضمومة (‏`ROOT = next(⏎ …)` كما يلفّه black)، وعلى كلّ سطرٍ فعليّ
        # كذلك (سطرٌ ضُمَّ خطأً إلى جملةٍ قبله لا يغيب). ويُعدّ الموضعُ مرّةً واحدة.
        seen_roots = set()
        if ext != ".sh":  # في الصدفة يُسنَد الجذرُ ثمّ تصعد به حلقةٌ يراها SH_SEARCH
            for no, code in [(n_, c_) for n_, _r, c_ in joined] + any_lines:
                m = ROOT_DEF.match(code)
                if not (m and FROM_HERE.search(m.group(1))) or no in seen_roots:
                    continue
                seen_roots.add(no)
                if "upstream.json" in m.group(1):
                    roots[ext] = roots.get(ext, 0) + 1
                else:
                    bad[(rel, no, "root")] = "%s:%d: ROOT لا يبحث عن upstream.json" % (rel, no)
        if ext == ".sh":
            roots[".sh"] += sum(1 for _n, c in any_lines if SH_SEARCH.search(c))
        # ‏أنماطُ الصعود على **كلّ** سطرٍ غيرِ تعليق (داخلَ نصٍّ أو لا) وعلى الجملة المضمومة: الأوّلُ يرى ما
        # في رأس السطر (‏`from "../"`) ولا يعميه خطأُ تتبّع النصوص، والثاني ما لُفَّ على أسطر.
        for no, text in [(n_, r_) for n_, r_, _c, _b, _i in lines] + [(n_, r_) for n_, r_, _c in joined]:
            for pat in pats:
                for hit in pat.finditer(text):
                    # الإعفاءُ للمقطع المطابَق داخل **أيِّ** ظهورٍ للمفتاح في السطر، لا للسطر كلِّه.
                    cover = [k for k in keys
                             for at in (x.start() for x in re.finditer(re.escape(k[1]), text))
                             if at <= hit.start() and hit.end() <= at + len(k[1])]
                    if cover:
                        used.update(cover)
                    else:
                        bad.setdefault((rel, no, "climb"), "%s:%d: %s" % (rel, no, text.strip()[:90]))
    blind = [e for e, n in roots.items() if n < 1]
    assert not blind, ("لا إسنادَ لـROOT يبحث عن upstream.json في %s تحت tests/ — البحثُ لا يرى شيئًا%s [TST-02]"
                       % ("، ".join(blind),
                          " (بحثُ الصدفة اليومَ في tests/static/test_curl_shim.sh وحده: هل أُعيدت كتابتُه؟)"
                          if ".sh" in blind else ""))
    stale = sorted(set(CLIMB_ALLOWED) - used)
    assert not stale, ("مدخلٌ في CLIMB_ALLOWED لا يطابق شيئًا: "
                       + " ؛ ".join("%s ‹%s›" % k for k in stale) + " — احذفه [TST-02]")
    assert not bad, ("صعودٌ بعدّ المستويات تحت tests/ (ينكسر بصمتٍ حين يُنقل الملفّ): "
                     + " ؛ ".join(bad.values()) + " — ابحث عن upstream.json: "
                     "`ROOT = next((str(p) for p in …parents if (p / \"upstream.json\").is_file()), None) "
                     "or sys.exit(…)` (وفي JS ‏`statSync(…)?.isFile()`) ثمّ join(ROOT, \"tests\", …)، "
                     "أو أضِف المسموحَ إلى CLIMB_ALLOWED بسببٍ مكتوب. ومثالٌ نثريّ في docstring أو قالب يُفحص "
                     "كالشيفرة: أعِد صياغتَه أو انقله إلى تعليق `#`/`//` [TST-02]")



# ‏اختبارٌ يُفسد نسخَ الأسماء عمدًا ليقيس `patched()` نفسَه — بسببٍ مكتوب، ويحمرّ المدخلُ إن زال ملفُّه.
PATCH_SCAN_EXEMPT = {
    "tests/static/test_lint_framework.py": "يقيس patched(): يُفسد نسخةً عمدًا ليرى كشفَ الانجراف",
}
# ‏نداءاتٌ تُسنِد اسمًا بنصّه أو بكلمته المفتاحيّة: ‏`setattr(lp, "ROOT", …)`، و`lp.__setattr__("ROOT", …)`،
# و`mock.patch.object(lp, "ROOT", …)`، و`mock.patch.dict(vars(lp), ROOT=…)`، و`vars(lp).update(ROOT=…)`.
_SETTER_CALLS = {"setattr", "delattr", "__setattr__", "__delattr__", "object", "dict", "update", "setdefault"}


def _shared_names():
    """الأسماءُ المشتركة: ما تُعرِّفه وحدةٌ محمَّلة من lint_checks في مستواها الأعلى، وما تستورده نقطةُ الدخول
    منها — ثابتٌ في وحدة موضوع (‏`MUST_DECLARE_URLS`) أو دالّةٌ تُستبدل (‏`lp._product = lambda: …`) يُبدَّل
    بإسنادٍ فيبقى أثرُه حيث لا يُقرأ: الوحدةُ المنقولة تستدعي نسختَها، فيقيس الاختبارُ الحقيقيَّ ويخضرّ.
    القيمُ كلُّها، والدوالُّ **الخاصّة** وحدها (اسمُها يبدأ بـ`_`): العامّةُ (‏`check`) أسماءٌ شائعةٌ
    تُحمِّر ما لا علاقةَ له (‏`cfg.check = 1`). لا الوحداتُ (‏`os`، `M`). وثمنُ الخاصّة أنّ اسمًا عامًّا
    منها (‏`self._read = open`) يحمرّ في اختبارٍ يذكر lint_patchers: رسالةُ الحارس تدلّ على `patched`،
    والاسمُ الآخرُ للخاصّيّة يُصلحه. ولا يُرى اسمٌ يُركَّب وقتَ التشغيل (‏`"lp.%s = 1" % "ROOT"`): ذلك
    تحايلٌ مقصود لا خطأٌ يقع."""
    names = set()
    for mod, space, path in _lint_spaces():
        defined, imported = _top_names(path)
        cand = set(imported) if mod == "lint_patchers" else defined
        names |= {n for n in cand if n in space and not n.startswith("__")
                  and (not callable(space[n]) or n.startswith("_"))
                  and not isinstance(space[n], types.ModuleType)}
    return names


# ‏مسارُ اسمٍ مشتركٍ نصًّا: ‏`mock.patch("lint_checks.core.ROOT", …)` يبدّل نسخةَ core وحدها.
_LINT_PATH = re.compile(r"\blint_checks\.\w+\.(\w+)\b")


def _patch_assignments(text, shared):
    """⇒ [(السطر، الوصف)] لكلّ إسنادٍ أو حذفٍ لاسمٍ مشترك على **أيّ** وحدة في شيفرة اختبار: هدفُ إسنادٍ
    (‏`=`، و`+=` وأخواتها، والموسوم، والصفوف والقوائم، ومتغيّرُ `for` و`with … as`)، و`del`، و`vars(x)[…]`/`x.__dict__[…]`، ونداءُ
    إسنادٍ بالنصّ أو بالكلمة (‏`_SETTER_CALLS`)، ومسارٌ نصّيٌّ إليه (‏`"lint_checks.core.ROOT"`)؛ و`setattr`
    و`delattr` باسمٍ متغيّرٍ يحمرّ لأنّه لا يُتحقَّق منه. وكلُّ نصٍّ يُعرَب شيفرةً ويُقرأ بالقواعد نفسها
    (مسبارُ ‏test_policy_links شيفرةٌ في نصّ، وقد يكون فيها `x=1; lp.ROOT = 2`)، وما لا يُعرَب (قالبٌ فيه
    ‏`%r`) يُقرأ أسطرًا يسارُها أهدافُ إسنادٍ وحدها. ولا تُقرأ سلاسلُ التوثيق ولا التعليق."""
    out = []

    def target(t, no):
        if isinstance(t, (ast.Tuple, ast.List)):
            for e in t.elts:
                target(e, no)
        elif isinstance(t, ast.Starred):
            target(t.value, no)
        elif isinstance(t, ast.Attribute) and t.attr in shared:
            out.append((no, f".{t.attr}"))
        elif isinstance(t, ast.Subscript) and isinstance(t.slice, ast.Constant) and t.slice.value in shared:
            v = t.value
            if (isinstance(v, ast.Call) and isinstance(v.func, ast.Name) and v.func.id == "vars") or (
                    isinstance(v, ast.Attribute) and v.attr == "__dict__"):
                out.append((no, f"[{t.slice.value!r}]"))

    lhs_only = re.compile(r"^\s*((?:[\w.]+\s*,\s*)*[\w.]+)\s*(?://|\*\*|<<|>>|[-+*/%|&^@])?=(?!=)")
    queue = [(ast.parse(text), 0)]
    while queue:
        tree, off = queue.pop()
        docs = {id(n.body[0].value) for n in ast.walk(tree)
                if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body
                and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
        for node in ast.walk(tree):
            no = off + getattr(node, "lineno", 1)
            if isinstance(node, ast.Assign):
                for t in node.targets:
                    target(t, no)
            elif isinstance(node, (ast.AugAssign, ast.AnnAssign)):
                target(node.target, no)
            elif isinstance(node, ast.Delete):
                for t in node.targets:
                    target(t, no)
            elif isinstance(node, (ast.For, ast.AsyncFor, ast.comprehension)):
                # ‏`[0 for lp.ROOT in a]` يُسنِد كذلك (ولا سطرَ لـcomprehension فيُؤخذ من هدفه).
                target(node.target, off + node.target.lineno)
            elif isinstance(node, ast.withitem) and node.optional_vars is not None:
                target(node.optional_vars, off + node.optional_vars.lineno)
            elif isinstance(node, ast.Call):
                f = node.func
                fname = f.id if isinstance(f, ast.Name) else f.attr if isinstance(f, ast.Attribute) else ""
                # ‏`dict(os.environ, BUILD="1")` يبني قاموسًا جديدًا ولا يُسنِد شيئًا؛ ‏`mock.patch.dict` يُسنِد.
                if fname not in _SETTER_CALLS or isinstance(f, ast.Name) and f.id == "dict":
                    continue
                said = [a.value for a in node.args if isinstance(a, ast.Constant) and isinstance(a.value, str)]
                said += [k.arg for k in node.keywords if k.arg]
                hit = [n for n in said if n in shared]
                if hit:
                    out.append((no, f"{fname}(…, {hit[0]!r})"))
                elif fname in ("setattr", "delattr") and len(node.args) >= 2 and not isinstance(node.args[1], ast.Constant):
                    out.append((no, f"{fname}(…, اسمٌ متغيّر)"))
            elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
                for m in _LINT_PATH.finditer(node.value):
                    if m.group(1) in shared:
                        out.append((no, f"«{m.group(0)}» (مسارٌ نصّيّ)"))
                try:
                    sub = ast.parse(textwrap.dedent(node.value))
                except (SyntaxError, ValueError):
                    for i, line in enumerate(node.value.splitlines()):
                        m = lhs_only.match(line)
                        if m:
                            for name in re.findall(r"\.(\w+)", m.group(1)):
                                if name in shared:
                                    out.append((no + i, f".{name} (في نصّ)"))
                else:
                    queue.append((sub, no - 1))
    return out


@check("وحداتُ lint_checks موصولةٌ بترتيب أقسامها، ولا يُبدَّل اسمٌ مشتركٌ بإسنادٍ مباشر [TST-04]")
def _lint_checks_wired():
    """تقسيمُ هذا الملفّ يفتح عطوبًا صامتة:

    - **وحدةُ موضوعٍ لا تُستورَد** (أو استُوردت ولم تسجّل شيئًا): فحوصُها لا تُشغَّل وL0 أخضرُ بفحوصٍ
      أقلّ. فكلُّ ملفٍّ في `lint_checks/` سوى `core` يسجّل فحصًا، وتستورده نقطةُ الدخول بسطرٍ في مستواها
      الأعلى؛ والمساعدُ المشترك بلا فحوصٍ يُسمّى بشرطةٍ سفليّة (‏`_helpers.py`) وتستورده وحداتُ الموضوع،
      وتستورده هي ما دام فيها قسمٌ يستعمله.
    - **ترتيبٌ يتغيّر بلا أثر**: استيرادٌ نُقل، أو وحدةٌ حمّلتها وحدةٌ أخرى قبل موضعها. فيُقاس الترتيبُ
      الفعليّ: فحوصُ نقطة الدخول بسطر تعريفها، وفحوصُ كلِّ وحدةٍ بسطر استيرادها فيها، متجاورةً.
    - **استيرادٌ من الحزمة نسبيٌّ أو باسمٍ مستعار** (‏`from .core import ROOT`، `import ROOT as R`):
      ‏`patched` يعرف حاملي الاسم من استيرادهم إيّاه بنصّه، فلا يراهما ويتركهما على الجذر الحقيقيّ.
    - **إسنادٌ مباشرٌ لاسمٍ مشترك** في اختبار (‏`lp.ROOT = tmp`، `core.ROOT = …`، `mock.patch.object(lp,
      "ROOT", …)`): يبدّل نسخةً واحدة والدالّةُ المنقولة تقرأ نسختَها، فيقيس الاختبارُ غيرَ المقصود ويخضرّ.
      فالمشتركُ (‏`_shared_names`) يُبدَّل بـ`patched(...)` وحده، أيًّا كان اسمُ الوحدة في الاختبار. ويُقرأ
      ما يذكر `lint_patchers` أو `lint_checks` نصًّا: اختبارٌ يبني المسارَ تركيبًا لا يُرى."""
    pkg = os.path.join(HERE, "lint_checks")
    mods = sorted(f[:-3] for f in os.listdir(pkg)
                  if f.endswith(".py") and f not in ("__init__.py", "core.py") and not f.startswith("_"))
    assert mods, "لا وحدةَ موضوعٍ في lint_checks/ — الحارسُ لا يرى شيئًا [TST-04]"
    # ‏الوحدةُ التي سجّلت الفحصَ بنداء `check(...)` فيها، لا التي عرَّفت دالّتَه: فحصٌ يُسجَّل بدالّةٍ من
    # مساعدٍ أو مصنع يُنسَب إلى موضع تسجيله.
    registered = {core._REGISTERED_AT[n][0] for n, _ in _checks}
    dead = [m for m in mods if "lint_checks." + m not in registered]
    assert not dead, ("وحدةٌ في lint_checks/ لا تسجّل فحصًا (لم تستوردها lint_patchers.py في موضع "
                      "قسمها؟): " + "، ".join(dead) + " [TST-04]")
    helpers = sorted(m for m in registered if m.startswith("lint_checks._"))
    assert not helpers, ("مساعدٌ (‏`_*.py`) يسجّل فحوصًا: لا موضعَ قسمٍ له فلا يُقاس ترتيبُه، ويُعفى من "
                         "فحص الوحدة المهملة — انقل فحوصَه إلى وحدة موضوع: " + "، ".join(helpers) + " [TST-04]")

    for path in [__file__] + [os.path.join(pkg, f) for f in sorted(os.listdir(pkg)) if f.endswith(".py")]:
        for node in ast.walk(ast.parse(_read(path))):
            if isinstance(node, ast.ImportFrom):
                ours = node.level or (node.module or "").split(".")[0] == "lint_checks"
                odd = node.level or any(a.asname for a in node.names)
            elif isinstance(node, ast.Import):
                ours = odd = any(a.name.split(".")[0] == "lint_checks" and a.asname for a in node.names)
            else:
                continue
            assert not (ours and odd), (
                f"{os.path.relpath(path, ROOT)}:{node.lineno}: استيرادٌ من lint_checks نسبيٌّ أو باسمٍ مستعار — "
                "‏`patched` لا يرى حاملَه فيتركه على الجذر الحقيقيّ؛ استورد مطلقًا بالاسم نفسه [TST-04]")

    # ‏ونقطةُ الدخول تستورد من مساعدٍ ما تستعمله وحدَه: حين يُنقَل آخرُ قسمٍ يستعمل اسمًا يسقط استيرادُه،
    # ولا يبقى سطرٌ يوهم أنّ في نقطة الدخول مستهلكًا. (‏`noqa: F401` كان سيُسكت المدقّق، وCI لا يشغّله.)
    entry = ast.parse(_read(__file__))
    loads = {n.id for n in ast.walk(entry) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
    unused = [f"{a.name} ({node.module}:{node.lineno})" for node in entry.body
              if isinstance(node, ast.ImportFrom) and (node.module or "").startswith("lint_checks._")
              for a in node.names if a.name not in loads]
    assert not unused, ("نقطةُ الدخول تستورد من مساعدٍ اسمًا لا تستعمله — نُقل مستهلكُه فاحذف استيرادَه: "
                        + "، ".join(unused) + " [TST-04]")

    at = {}
    for node in entry.body:
        if isinstance(node, ast.ImportFrom) and node.module == "lint_checks":
            for a in node.names:
                if a.name != "core":
                    at["lint_checks." + a.name] = node.lineno
    assert sorted(m.split(".", 1)[1] for m in at) == mods, (
        f"وحداتُ موضوعٍ لا تستوردها نقطةُ الدخول بسطرٍ في مستواها الأعلى: "
        f"{sorted(set(mods) - {m.split('.', 1)[1] for m in at})} [TST-04]")

    def anchor(name):
        mod, line = core._REGISTERED_AT[name]
        return line if mod == __name__ else at.get(mod, -1)
    got = [n for n, _ in _checks]
    want = [n for n, _ in sorted(_checks, key=lambda c: anchor(c[0]))]
    assert got == want, ("ترتيبُ الفحوص ليس ترتيبَ أقسامها: أوّلُ افتراقٍ «%s» حيث يُنتظَر «%s» — وحدةٌ "
                         "استُوردت في غير موضع قسمها، أو حمّلتها وحدةٌ أخرى قبله [TST-04]"
                         % next((g, w) for g, w in zip(got, want) if g != w))

    shared = _shared_names()
    assert {"ROOT", "MUST_DECLARE_URLS"} <= shared, \
        "أسماءُ lint_checks المشتركة لا تُرى — الحارسُ لا يرى شيئًا [TST-04]"
    for rel in PATCH_SCAN_EXEMPT:
        assert os.path.isfile(os.path.join(ROOT, *rel.split("/"))), \
            f"مدخلٌ في PATCH_SCAN_EXEMPT لا ملفَّ له: {rel} — احذفه [TST-04]"
    own = {os.path.normcase(os.path.abspath(__file__))}
    bad = []
    for d, dirs, files in os.walk(os.path.join(ROOT, "tests")):
        # ‏نقطةُ الدخول وحزمتُها تُعرِّفان الأسماءَ ولا تُبدِّلانها.
        dirs[:] = [x for x in dirs if x not in ("__pycache__", "node_modules")
                   and os.path.normcase(os.path.join(d, x)) != os.path.normcase(pkg)]
        for f in files:
            p = os.path.join(d, f)
            rel = os.path.relpath(p, ROOT).replace(os.sep, "/")
            if not f.endswith(".py") or os.path.normcase(os.path.abspath(p)) in own or rel in PATCH_SCAN_EXEMPT:
                continue
            body = _read(p)
            # ‏ملفٌّ لا يُحمِّل نقطةَ الدخول ولا حزمتَها لا يبدّل نسخَها: ‏`setattr` بمتغيّرٍ في أداةٍ أخرى ليس منها.
            if "lint_patchers" not in body and "lint_checks" not in body:
                continue
            bad += [f"{rel}:{no}: {what}" for no, what in _patch_assignments(body, shared)]
    assert not bad, ("إسنادٌ مباشرٌ لاسمٍ مشتركٍ من lint_checks — يبدّل نسخةً واحدة ويقيس غيرَ المقصود: "
                     + " ؛ ".join(bad) + " — استعمل `with lp.patched(NAME=…)` [TST-04]")


def _assert_lines(path):
    """أسطرُ كلِّ عبارةِ `assert` في الملفّ، **كلُّها** من أوّلها إلى آخرها (‏`ast` لا بادئةُ السطر):
    بايثون لا يُطلق حدثَ السطر على `assert (` المكسورة إلى أسطر بل على سطرٍ داخلها، و`assert(v)`
    بلا مسافة توكيدٌ كغيره. والثمنُ أنّ سطرَ رسالة التوكيد يُحسب منه: دالّةٌ فيها تُنفَّذ بلا الشرط نادرةٌ
    لا يُبنى عليها. ملفٌّ لا يُقرأ أو لا يُعرَب ⇒ لا توكيد فيه (يُعلَن الفحصُ صامتًا، لا ناجحًا)."""
    try:
        tree = ast.parse(_read(path), path)
    except (OSError, SyntaxError, UnicodeDecodeError, ValueError):
        return set()
    return {n for node in ast.walk(tree) if isinstance(node, ast.Assert)
            for n in range(node.lineno, node.end_lineno + 1)}


# ‏ما يتتبّعه شاهدُ التفعيل: **كلُّ** ملفّ ‎.py تحت هذه الجذور، لا هذا الملفُّ وحده. فحصٌ يُنقل إلى وحدةٍ
# أخرى (تقسيمُ هذا الملفّ حسب الموضوع)، أو يستدعي مساعدًا في وحدةٍ أخرى يُنفّذ التوكيد، يبقى مَشهودًا؛
# وكان التتبّعُ على `__file__` وحده سيُعلنه «صامتًا» زورًا، أو يدفع إلى إعفاءٍ يُعمي الشاهد.
# قائمةٌ لا ثابت: اختبارُ الشاهد (‏test_activation_witness.py) يضيف إليها مجلّدَ وحداته المؤقّتة،
# ويتوكّد أنّ ‏`tests/` كلَّه فيها (لا ‏`tests/static` وحده).
#
# ‏وثمنُ الاتّساع مقصود: توكيدٌ في مساعدٍ مشترك تحت ‏`tests/` يشهد لكلّ فحصٍ يستدعيه — فليتوكّد المساعدُ
# ما يخصّ مستدعيه (وجودَ ما يُفحص) لا ثابتًا عامًّا. وتوكيدٌ على مستوى وحدةٍ تُستورَد كسولًا داخل فحص
# يشهد لأوّل فحصٍ يستوردها وحده، فيتعلّق بترتيب الفحوص: لا توكيداتٍ على مستوى الوحدات عند التقسيم.
WITNESS_ROOTS = [os.path.join(ROOT, "tests")]


def _witness_tracker():
    """⇒ (هل يُتتبَّع ملفُّ الإطار؟، أسطرُ التوكيد فيه). كلاهما مُخزَّنٌ لكلّ `co_filename`، لأنّ الشاهد
    يُستدعى لكلّ موضعٍ في كلّ فحص. وأسطرُ التوكيد تُقرأ **عند أوّل تتبُّعٍ للملفّ** لا بعد الفحص: فحصٌ يكتب وحدةً
    مؤقّتةً ثمّ يحذفها يبقى مشهودًا بما نفّذ فيها. و‏`abspath` لـ`co_filename` نسبيٍّ (‏`-m` أو مدخلٌ نسبيّ
    في ‏`sys.path`)، و‏`.py` شرطٌ يُسقط الأسماءَ الوهميّة (‏`<string>` و`<frozen …>`) التي يجعلها
    ‏`abspath` تحت المجلّد الحاليّ. والمسارُ النسبيّ يُحَلّ من المجلّد الحاليّ عند أوّل رؤيةٍ ويُخزَّن:
    فحصٌ يغيّر المجلّدَ (‏`os.chdir`) يُعيده قبل أن يعود."""
    roots = [os.path.normcase(os.path.abspath(r)) + os.sep for r in WITNESS_ROOTS]
    tracked, lines = {}, {}

    def is_tracked(co_filename):
        t = tracked.get(co_filename)
        if t is None:
            p = os.path.normcase(os.path.abspath(co_filename))
            t = tracked[co_filename] = p.endswith(".py") and any(p.startswith(r) for r in roots)
            if t:
                lines[co_filename] = _assert_lines(co_filename)
        return t

    def asserts_of(co_filename):
        return lines.get(co_filename, set())

    return is_tracked, asserts_of


WITNESS_TOOL = "mihrab-L0-witness"


# ───────────────────────── المشغّل ─────────────────────────
def main():
    print("═══ L0: فحص ساكن لطبقة الرقعة ═══")
    is_tracked, asserts_of = _witness_tracker()
    failed = 0
    silent, needless = [], []
    # ‏الشاهدُ بـ`sys.monitoring` (بايثون 3.12) لا بـ`sys.settrace`: حدثُ السطر يُطلَق **مرّةً لكلّ موضع** ثمّ
    # يُطفأ (‏DISABLE)، و`restart_events()` قبل كلّ فحصٍ يعيده — فمجموعةُ (الملفّ، السطر) هي نفسُها، بلا ثمنِ
    # نداءٍ على كلّ سطرٍ يُنفَّذ. قِيس: مظهرُ الزجاج ‎265→46‎ ثانية ولونُ التطبيق ‎92→11‎، والمجموعتان متطابقتان
    # في كلّ فحصٍ قِيس. وخلافًا لـ`settrace` يرى الخيوطَ كلَّها: توكيدٌ في خيطٍ يُنتظَر داخل الفحص يشهد له —
    # فلا يترك فحصٌ خيطًا حيًّا بعده (يُحتسَب ما ينفّذه لفحصٍ لاحق). ويرى الإطارَ الجاريَ أيضًا، وهو ما لم يره
    # ‏`settrace`: أسطرُ ‏main() نفسِها لا تُسجَّل، وإلّا شهد توكيدٌ يُضاف هنا لكلّ فحص. و‏`restart_events()` عامٌّ
    # للأدوات كلّها: يعيد ما أطفأه مُغطٍّ (‏COVERAGE_CORE=sysmon) — أبطأُ له لا أخطأ.
    assert hasattr(sys, "monitoring"), "L0 يحتاج بايثون ‎3.12+‎ (‏sys.monitoring لشاهد التفعيل)"
    mon = sys.monitoring
    # ‏3 و4 غيرُ محجوزين، ثمّ ما سواهما؛ و0 (المُنقِّح) آخرًا فلا يُرفَض مُنقِّحٌ يتّصل بعدنا.
    tool = next((i for i in (3, 4, 2, 5, 1, 0) if mon.get_tool(i) is None), None)
    assert tool is not None, "لا مُعرِّفَ أداةٍ حرٌّ في sys.monitoring لشاهد التفعيل (مُغطٍّ أو مُنقِّحٌ يحجزها كلَّها؟)"
    mon.use_tool_id(tool, WITNESS_TOOL)
    hit = set()  # (الملفّ، السطر) لكلّ سطرٍ نُفِّذ في ملفٍّ متتبَّع — في الفحص الجاري
    own = main.__code__

    def _line(code, line):
        if code is not own and is_tracked(code.co_filename):
            hit.add((code.co_filename, line))
        return mon.DISABLE

    mon.register_callback(tool, mon.events.LINE, _line)
    try:
        for name, fn in _checks:
            hit.clear()
            before = len(_upstream_skips)
            mon.restart_events()
            mon.set_events(tool, mon.events.LINE)
            try:
                fn()
                mon.set_events(tool, 0)
                print(f"  ✅ {name}")
                for why in dict.fromkeys(_upstream_skips[before:]):
                    print(f"       ⏭️  لم يُقَس لغياب المنبع: {why}")
                witnessed = any(n in asserts_of(f) for f, n in hit)
                if not witnessed and name not in ASSERT_FREE_WAIVERS:
                    silent.append(name)
                elif witnessed and name in ASSERT_FREE_WAIVERS:
                    needless.append(name)
            except Exception as e:  # noqa: BLE001
                mon.set_events(tool, 0)
                failed += 1
                print(f"  ❌ {name}\n       {type(e).__name__}: {e}")
    finally:
        # ‏في 3.12 لا يمسح ‏free_tool_id أحداثَ المُعرِّف ولا نداءَه (‏clear_tool_id من 3.14): أداةٌ تحجزه بعدنا
        # وتطلب LINE كانت ستوقظ نداءَنا.
        mon.set_events(tool, 0)
        mon.register_callback(tool, mon.events.LINE, None)
        mon.free_tool_id(tool)
    print(f"─── {len(_checks) - failed}/{len(_checks)} نجحت ───")
    if _upstream_skips:
        print(f"  ⏭️  لم يُقَس لغياب `.upstream`: {len(dict.fromkeys(_upstream_skips))} — "
              "يُقاس في وظيفة البناء بعد build.sh (MIHRAB_REQUIRE_UPSTREAM=1)")
    if silent:
        print(f"  ❌ شاهدُ التفعيل: {len(silent)} فحصًا نجح ولم يُنفّذ توكيدًا واحدًا — يقيس صفرًا:")
        for name in silent:
            print(f"       {name}")
        print("     أضِف شاهدَ تفعيلٍ موجبًا (توكيدًا أنّ ما يُفحَص وُجِد)، أو أعلِنه في "
              "ASSERT_FREE_WAIVERS بسببٍ مكتوب.")
    stale = sorted(set(ASSERT_FREE_WAIVERS) - {n for n, _ in _checks})
    for name in stale:
        print(f"  ❌ إعفاءٌ عن فحصٍ زائل: «{name}» — احذف سطرَ الإعفاء.")
    for name in needless:
        print(f"  ❌ إعفاءٌ عن فحصٍ مشهود: «{name}» نفّذ توكيدًا — احذف سطرَ الإعفاء.")
    return 1 if (failed or silent or stale or needless) else 0


if __name__ == "__main__":
    sys.exit(main())
