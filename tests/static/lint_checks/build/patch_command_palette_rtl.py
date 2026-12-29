# -*- coding: utf-8 -*-
"""فحصُ `build/patch_command_palette_rtl.py` [T170]: المُرقِّعُ يضع صنفَ `mihrab-rtl-title` على تسمية أمرٍ في عنوانه حرفٌ
عربيّ في لوحة الأوامر، على لقطة L1، ويرتّب
الأوامرَ بالعربيّة لا بلغة الجهاز [T916]؛ والقسمُ 57 في `patches/mihrab-rtl.css` يقرأ الصنفَ نفسَه فيعزل الاسمَ يمينيًّا.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_command_palette_rtl` (نحو ثانية)،
و`--where build/patch_command_palette_rtl.py` يسرده.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._patchers import _diff_lines
from lint_checks._framework import M, ROOT, _read, check
from lint_checks.patches.mihrab_rtl_css import _rules

_REL = "src/vs/platform/quickinput/browser/commandsQuickAccess.ts"
_CLASS = "mihrab-rtl-title"
_COMMENT = ("\t\t\t// Mihrab [T170]: a label with Arabic text reads right-to-left as a whole, so a Latin category sits at its"
            " start.")
_ICON = re.compile(r"^\t\t\ticonClasses: /\[([^\]]+)\]/\.test\(commandPick\.label\) \? "
                   r"\[\.\.\.\(commandPick\.iconClasses \?\? \[\]\), '" + _CLASS + r"'\] : commandPick\.iconClasses,"
                   r" /\* mihrab-palette-rtl \*/$")
_ARIA = "\t\t\tariaLabel,"
_DETAIL = ("\t\t\tdetail: this.options.showAlias && commandPick.commandAlias !== commandPick.label ? commandPick.commandAlias"
           " : undefined,")
# تسمياتٌ تُعرض في اللوحة، وما يجب أن يحكم به صنفُ الرقعة عليها: عربيّةٌ أيًّا كان موضعُها أو كتلتُها، والإنجليزيّةُ كلُّها لا.
_SAMPLES = [
    ("Calls: إظهار الاستدعاءات الصادرة", True),
    ("Git: استنساخ", True),
    ("تصحيح: إضافة تكوين...", True),
    ("Terminal: ﻣﺴﺢ", True),
    ("Debug: ی", True),
    # حرفٌ واحدٌ من كلّ كتلةٍ غير الأساس وحدها: الملحق، والممتدّ-أ، وأشكالُ العرض-أ.
    ("Debug: \u0750", True),
    ("Debug: \u08A0", True),
    ("Debug: \uFB50", True),
    ("Voice: Reset Onboarding", False),
    ("\ufeffGit: Fetch", False),
    ("Docker: Add Docker Files to Workspace...", False),
    ("JSON: Clear Schema Cache (1)", False),
]
# الترتيبُ بالاسم في موضعيه [T916]: سطرُ المنبع، وسطرُنا.
_SORT = re.compile(r"^(\t+return commandPickA\.label\.localeCompare\(commandPickB\.label)\);")
_RULE_SEL = '.monaco-workbench[dir="rtl"] .monaco-icon-label.' + _CLASS + " .label-name"


def _run(path):
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_command_palette_rtl.py"), path],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stderr or r.stdout).strip()


def _palette_errors(before, after):
    """ما يخالف العقدَ في فرق المُرقِّع: يتبدّل سطرا الترتيب وحدَهما [T916]، ويُضاف بين ‏ariaLabel و‏detail تعليقٌ وسطرُ الصنف موسومًا، وحرفُ
    العربيّة في شرطه يحكم على التسميات كما في _SAMPLES."""
    errs = []
    dels, adds = _diff_lines(before, after)
    sort = [d for d in dels if _SORT.match(d)]
    by_ar = [_SORT.sub(r"\1, 'ar');", d) for d in sort]
    if len(sort) != 2 or [a for a in adds if "localeCompare" in a] != by_ar:
        errs.append(f"الترتيبُ بالاسم ليس بالعربيّة في موضعيه: {[a.strip()[:80] for a in adds if 'localeCompare' in a]}")
    dels, adds = [d for d in dels if d not in sort], [a for a in adds if "localeCompare" not in a]
    if dels:
        errs.append(f"حُذف {dels[:2]}: الرقعةُ إضافةٌ لا تبديل")
    if len(adds) != 2 or adds[0] != _COMMENT or not _ICON.match(adds[1]):
        errs.append(f"المضافُ {[a.strip()[:60] for a in adds[:3]]} لا التعليقُ ثمّ سطرُ iconClasses بالصنف موسومًا")
        return errs
    at = after.split("\n").index(adds[1]) if adds[1] in after.split("\n") else -1
    lines = after.split("\n")
    if at < 2 or lines[at - 2] != _ARIA or lines[at + 1] != _DETAIL:
        errs.append("سطرُ الصنف ليس بين ariaLabel وdetail في toCommandPick")
    cls = _ICON.match(adds[1]).group(1)
    try:
        arabic = re.compile("[" + cls + "]")
    except re.error as e:
        return errs + [f"صنفُ الحروف في الشرط لا يُقرأ: {e}"]
    wrong = [s for s, want in _SAMPLES if bool(arabic.search(s)) != want]
    if wrong:
        errs.append(f"شرطُ الصنف يحكم خطأً على {wrong}")
    return errs


@check("لوحةُ الأوامر: أمرٌ في تسميته حرفٌ عربيّ يأخذ صنفَ mihrab-rtl-title، والإنجليزيُّ كلُّه لا، والمُرقِّعُ يُعيد التشغيلَ بلا أثر [T170]",
       subject="build/patch_command_palette_rtl.py", reads=["tests/apply/snapshot/" + _REL])
def _palette_output():
    """قِيس: «Calls: إظهار الاستدعاءات الصادرة» فقرةٌ يساريّة والفئةُ في آخر الصفّ. والفحصُ يُشغِّل المرقِّعَ على اللقطة مرّتين
    ويقرأ الفرق، ثمّ على CRLF، ثمّ بالمرساة مكرَّرةً ثمّ غائبةً فيجب أن يفشل صراحةً والملفُّ كما هو؛ ويحكم بشرط الصنف على
    تسمياتٍ عربيّةٍ من الكتل كلّها وإنجليزيّةٍ بنقاطٍ وأقواس."""
    tmp = tempfile.mkdtemp(prefix="mihrab-palette-rtl-")
    try:
        dst = os.path.join(tmp, "commandsQuickAccess.ts")
        shutil.copyfile(os.path.join(ROOT, "tests", "apply", "snapshot", *_REL.split("/")), dst)
        before = _read(dst)
        assert before.count(_ARIA + "\n" + _DETAIL + "\n") == 1, "سطرا ariaLabel وdetail في اللقطة ليسا كما يفترضه الفحص (تغيّر المنبع؟)"
        rc, msg = _run(dst)
        assert rc == 0, f"المُرقِّعُ خرج {rc}: {msg[:200]}"
        after = _read(dst)
        errs = _palette_errors(before, after)
        assert not errs, "؛ ".join(errs)
        rc, msg = _run(dst)
        assert rc == 0 and _read(dst) == after, f"التشغيلُ الثاني غيّر الملفّ أو فشل ({rc}): {msg[:200]}"
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(before.replace("\n", "\r\n"))
        rc, msg = _run(dst)
        crlf = _read(dst)
        assert rc == 0, f"المُرقِّعُ خرج {rc} على CRLF: {msg[:200]}"
        assert crlf.count("\n") == crlf.count("\r\n") and crlf.replace("\r\n", "\n") == after, \
            "المخرَجُ على شجرة CRLF ليس الفرقَ نفسَه بنهاياتها (سطرٌ بنهاية LF وسط CRLF)"
        for label, bad in [("مكرَّرة", before + _ARIA + "\n" + _DETAIL + "\n"),
                           ("سليمةٌ والترتيبُ في موضعٍ واحد", before.replace("commandPickA.label.localeCompare(", "commandPickA.label.compare(", 1)),
                           ("غائبة", before.replace(_ARIA + "\n" + _DETAIL, _ARIA + "\n\t\t\ttooltip,\n" + _DETAIL))]:
            with open(dst, "w", encoding="utf-8", newline="") as f:
                f.write(bad)
            rc, msg = _run(dst)
            assert rc != 0 and _read(dst) == bad, f"المُرقِّعُ مرّ والمرساةُ {label} ({rc}): {msg[:200]}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    icon = next(a for a in _diff_lines(before, after)[1] if a.startswith("\t\t\ticonClasses"))
    for label, bad, want in [
        ("صنفٌ آخر", after.replace("'" + _CLASS + "'", "'mihrab-rtl'"), "لا التعليقُ ثمّ سطرُ iconClasses"),
        ("بلا وسم", after.replace(" /* mihrab-palette-rtl */", ""), "لا التعليقُ ثمّ سطرُ iconClasses"),
        ("الأساسُ وحده", after.replace(icon, icon.replace("\\u0750-\\u077F\\u08A0-\\u08FF\\uFB50-\\uFDFF\\uFE70-\\uFEFC", "")),
         "يحكم خطأً"),
        ("كلُّ حرف", after.replace(icon, icon.replace("[\\u0600-", "[\\u0000-")), "يحكم خطأً"),
        ("في موضعٍ آخر", after.replace(_ARIA + "\n" + _COMMENT + "\n" + icon + "\n", _ARIA + "\n", 1)
         .replace("\t\t\ttooltip,\n", "\t\t\ttooltip,\n" + _COMMENT + "\n" + icon + "\n", 1), "ليس بين ariaLabel وdetail"),
        ("ترتيبٌ بلغة الجهاز", after.replace(".label, 'ar')", ".label)", 1), "ليس بالعربيّة في موضعيه"),
        ("سطرٌ حُذف", after.replace(_DETAIL + "\n", "", 1), "حُذف"),
    ]:
        assert bad != after, f"اختبارُ الحكم «{label}» لم يغيّر شيئًا"
        errs = _palette_errors(before, bad)
        assert any(want in e for e in errs), f"الفحصُ لم يمسك «{label}» بحكم «{want}» (أحكامُه: {errs})"


def _rule_errors(css, others=()):
    """القسمُ 57: قاعدةٌ واحدةٌ بالمحدِّد نفسِه خارج ‎@media‎ تعزل الاسمَ، ولا قاعدةَ أخرى في الأوراق الثلاث تمسّ اتّجاهَ
    تسميةٍ بالصنف (تُحمَّل الأخريان بعد هذه، فتغلبه صامتةً)."""
    errs = []
    got = [d for s, d, ctx in _rules(css) if s == _RULE_SEL and not ctx]
    if got != [{"unicode-bidi": "isolate"}]:
        errs.append(f"«{_RULE_SEL}» = {got} لا [{{'unicode-bidi': 'isolate'}}]")
    for name, sheet in ((M.CSS_PATCH, css),) + tuple(others):
        for s, d, ctx in _rules(sheet):
            if name == M.CSS_PATCH and s == _RULE_SEL and not ctx:
                continue
            if _CLASS in s and any(k in d for k in ("unicode-bidi", "direction", "all")):
                errs.append(f"{name}: قاعدةٌ أخرى تمسّ اتّجاهَ التسمية بالصنف: «{s[-80:]}»")
    return errs


@check("القسمُ 57 في mihrab-rtl.css يعزل اسمَ الأمر بالصنف الذي يضعه المُرقِّع، والقسمُ 21 الذي يغلبه باقٍ أضعفَ منه [T170]",
       subject="build/patch_command_palette_rtl.py",
       reads=["patches/manifest.py", "patches/mihrab-rtl.css", "patches/mihrab-glass.css", "patches/mihrab-identity.css",
              "tests/bundle/check_injected.py",
              "build/patch_command_palette_rtl.py"])
def _palette_rule():
    """الرقعةُ بلا القاعدة صنفٌ لا يفعل شيئًا، والقاعدةُ بلا الرقعة لا تطابق شيئًا: الصنفُ في المُرقِّع هو الصنفُ في الورقة.
    ومعنى القاعدة قائمٌ على أنّ القسمَ 21 هو ما يجعل الاسمَ ‏plaintext (فلو اتّسع محدِّدُه غلبها)، وعلى أنّ القائمةَ تمرّر
    ‏iconClasses إلى عنصر ‏.monaco-icon-label: ثلاثةُ عقودٍ [T170] في UPSTREAM_CONTRACTS."""
    css = _read(os.path.join(ROOT, M.CSS_PATCH))
    others = tuple((n, _read(os.path.join(ROOT, n))) for n in (M.GLASS_CSS, M.IDENTITY_CSS))
    errs = _rule_errors(css, others)
    patcher = _read(os.path.join(ROOT, "build", "patch_command_palette_rtl.py"))
    if f'CLASS = "{_CLASS}"' not in patcher:
        errs.append(f"المُرقِّعُ لا يضع الصنفَ {_CLASS} الذي تقرؤه الورقة")
    l2 = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    for needle in (f",\"{_CLASS}\"]:", f".{_CLASS} .label-name{{unicode-bidi:isolate}}"):
        if needle not in l2:
            errs.append(f"L2 (‏tests/bundle/check_injected.py) لا يشهد بـ{needle} في الحزمة")
    plain = [s for s, d, ctx in _rules(css) if d.get("unicode-bidi") == "plaintext" and ".label-name" in s and not ctx]
    if plain != ['.monaco-workbench[dir="rtl"] .monaco-icon-label .label-name']:
        errs.append(f"ما يجعل .label-name plaintext {plain} لا محدِّدُ القسم 21 وحده — قد يغلب القسمَ 57")
    pinned = sorted(rel for rel, n, why in M.UPSTREAM_CONTRACTS if "[T170]" in why)
    if pinned != ["src/vs/base/browser/ui/iconLabel/iconLabel.ts", "src/vs/base/browser/ui/iconLabel/iconLabel.ts",
                  "src/vs/platform/quickinput/browser/quickInputList.ts"]:
        errs.append(f"عقودُ [T170] في UPSTREAM_CONTRACTS على {pinned} لا على quickInputList.ts وiconLabel.ts مرّتين")
    assert not errs, f"{M.CSS_PATCH}، القسم 57 [T170]: " + " · ".join(errs)
    for what, extra in (("تعيده plaintext", _RULE_SEL + " { unicode-bidi: plaintext; }"),
                        ("تقلب اتّجاهَه", ".monaco-workbench .monaco-icon-label." + _CLASS + " .label-name { direction: ltr; }"),
                        ("داخل @media", f"@media print {{ {_RULE_SEL} {{ unicode-bidi: normal; }} }}")):
        assert _rule_errors(css + "\n" + extra + "\n"), f"الفحصُ لا يرى قاعدةً {what} [T170]"
