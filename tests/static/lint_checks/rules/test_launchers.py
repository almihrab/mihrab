# -*- coding: utf-8 -*-
"""مُطلِقاتُ الاختبار (‏`tests/**/*.mjs`): ملفُّ مستخدم Electron (‏`--user-data-dir`) يُتتبَّع حتّى `tmpdir()` فلا يسكن
المستودع؛ وكلُّ سطرٍ في `.gitignore` يذكر `tests/` معلَنٌ في `TESTS_IGNORED_OUTPUTS` بسببٍ مكتوب [TST-01].

منقولٌ من نقطة الدخول، ومعه `TESTS_IGNORED_OUTPUTS`، ورسالتُه تسمّي ملفَّ القائمة الجديد [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module rules.test_launchers` (ثانية).
"""
import glob
import os
import re

from lint_checks._framework import ROOT, _read, check

PATTERN = "tests/**/*.mjs"


# ── ملفُّ مستخدم Electron ومخرجاتُ الطقم [TST-01] (من نقطة الدخول)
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


@check("ملفُّ مستخدم Electron خارج المستودع، ومخرجاتُ الطقم معلنة [TST-01]",
       pattern=PATTERN, reads=[".gitignore"])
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
                       + " — أضِفه إلى TESTS_IGNORED_OUTPUTS (‏tests/static/lint_checks/rules/test_launchers.py) بسببٍ مكتوب [TST-01]")
