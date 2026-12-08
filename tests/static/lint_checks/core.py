# -*- coding: utf-8 -*-
"""إطارُ فحوص L0 المشترك: تسجيلُ الفحص، وجذرُ المستودع، والقراءة، وغيابُ المنبع المُعلَن.

‏كلُّ وحدةِ موضوعٍ تستورد منه بالاسم (‏`from lint_checks.core import ROOT, check, …`)، فالاسمُ
نسخةٌ في كلّ وحدة: اختبارٌ يبدّل `ROOT` أو غيرَه يبدّله بـ`lint_patchers.patched(...)` الذي
يبدّله حيث وُجد، لا بإسنادٍ مباشرٍ على وحدةٍ واحدة يبقى أثرُه حيث لا يُستدعى شيء.
"""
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
# يقيس به `_lint_checks_wired` ترتيبَ الفحوص، وفحصٌ يُسجَّل بدالّةٍ من مصنعٍ أو مساعد يُنسَب إلى تسجيله.
_REGISTERED_AT = {}


def check(name):
    # ‏اسمٌ مكرَّر = تحميلٌ ثانٍ لـlint_patchers.py في العمليّة نفسها: وحداتُ الموضوع لا تُنفَّذ مرّتين
    # فقائمتُها المشتركة تحمل فحوصَ نقطة الدخول مكرّرةً — يحمرّ هنا بدلَ أن يُشغَّل الفحصُ مرّتين.
    assert all(n != name for n, _ in _checks), f"فحصٌ مسجَّلٌ مرّتين: «{name}» [TST-04]"
    caller = sys._getframe(1)
    at = (caller.f_globals.get("__name__"), caller.f_lineno)

    def deco(fn):
        _checks.append((name, fn))
        _REGISTERED_AT[name] = at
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
REQUIRE_UPSTREAM = (os.environ.get("MIHRAB_REQUIRE_UPSTREAM", "").strip() == "1"
                    or "--require-upstream" in sys.argv[1:])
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
