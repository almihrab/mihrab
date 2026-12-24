# -*- coding: utf-8 -*-
"""L0-2ب: ‏`FILES` في مرقِّعات build/ سليمةُ البنية — لكلّ مرقِّعِ جذرٍ في المانيفست `FILES`، ووسومٌ غيرُ فارغة،
وتعديلاتٌ ثلاثيّةٌ بعدٍّ موجب، ومساراتٌ لا تتكرّر ولا تخرج عن شجرتها. ‏`FILES` هو ما يقرؤه L1 ليبلغ الملفّاتِ التي
يمسّها المرقِّع؛ فإدخالٌ معوجٌّ يُخرج الملفَّ من كلّ قياسٍ بلا كلمة.

نُقل من lint_checks/patch_shape.py [TST-04] — وكان يمرّ على مرقِّعات الجذر في المانيفست وحدها؛ والآن على كلّ
مرقِّعٍ يطابق النمط ويعرّف `FILES` (مرقِّعُ الجذر يجب أن يعرّفه). وفحصُ «مِرساةٌ لا تبتلع نهايةَ السطر» [CRLF-02]
منقولٌ من نقطة الدخول كما هو. يكتشفهما L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُهما وحدَهما: ‏`python tests/static/lint_patchers.py --module rules.patcher_files` (ثانية).
"""
import ast
import glob
import importlib.util
import os
import re

from lint_checks._framework import BUILD, M, ROOT, _read, check

PATTERN = "build/patch_*.py"


def _defines(path, attr):
    """هل يُسنَد `attr` في أعلى الملفّ (‏`FILES = …` أو `FILES: … = …`)؟ يُقرأ ولا يُنفَّذ: المرقِّعُ بلا `FILES` لا
    يُحمَّل. ومرقِّعٌ غيرُ جذرٍ يعرّفه داخل `if`/`try` أو بتفكيكٍ لا يُرى — ومرقِّعُ الجذر يُفحص أيًّا كان."""
    with open(path, encoding="utf-8-sig") as fh:
        body = ast.parse(fh.read(), filename=os.path.relpath(path, ROOT).replace(os.sep, "/")).body
    return any(isinstance(t, ast.Name) and t.id == attr
               for n in body if isinstance(n, (ast.Assign, ast.AnnAssign))
               for t in (n.targets if isinstance(n, ast.Assign) else [n.target]))


@check("FILES في مرقِّعات build/ سليمة (مساراتٌ لا تتكرّر، وسومٌ غيرُ فارغة، عدٌّ موجب، شكلٌ صحيح، ولكلّ مرقِّع جذرٍ FILES)",
       pattern=PATTERN,
       reads=["patches/manifest.py"])
def _editor_files_shape():
    paths = sorted(glob.glob(os.path.join(ROOT, *PATTERN.split("/"))))
    assert len(paths) > 1, (f"‏{PATTERN} يطابق أقلَّ من ملفّين — نُقلت المرقِّعات؟ حدِّث PATTERN في tests/static/lint_checks/rules/patcher_files.py، "
                            "وإلّا عمِيَ الفحص")
    root_patchers = {n for n, m, _t in M.PATCHERS if m == "root"}
    assert root_patchers, "patches/manifest.py: لا مرقِّعَ جذرٍ في PATCHERS — أعِد صفًّا واحدًا على الأقلّ بوضع root (مثلًا git checkout patches/manifest.py)، وإلّا عمِيَ الفحص"
    names = {os.path.basename(p) for p in paths}
    assert root_patchers <= names, (
        f"patches/manifest.py: مرقِّعُ جذرٍ لا يطابقه {PATTERN}: {'، '.join('build/' + x for x in sorted(root_patchers - names))} "
        "— إن كان على القرص باسمٍ آخر فسمِّه build/patch_<…>.py وحدِّث صفَّه في PATCHERS؛ وإن غاب فأعِده أو احذف صفَّه")
    for path in paths:
        patcher = os.path.basename(path)
        attr = M.ROOT_PATCHER_FILES_ATTR.get(patcher, "FILES")
        if patcher in root_patchers or _defines(path, attr):
            _check_files_shape(patcher, vscode_tree=patcher in root_patchers)


def _path_ok(p, vscode_tree, files_ok=True):
    """مسارٌ في `FILES`: في شجرة vscode يبدأ بجذرٍ من `_VSCODE_ROOTS` (أو هو ملفٌّ من `_VSCODE_ROOT_FILES` إن كان
    مسارًا مجرَّدًا)؛ وفي غيرها نسبيٌّ غيرُ فارغ: لا شرطةَ ولا حرفَ قرصٍ في أوّله، ولا جزءَ فيه نقاطٌ وحدها (يصعد
    فوق جذره، أو لا يدلّ على شيء)."""
    if vscode_tree:
        return p.startswith(_VSCODE_ROOTS) or (files_ok and p in _VSCODE_ROOT_FILES)
    return (bool(p) and not p.startswith(("/", "\\")) and not re.match(r"[A-Za-z]:", p)
            and all(x.strip(".") for x in p.replace("\\", "/").split("/")))


# ‏جذورُ شجرة vscode التي يجوز لمرقِّعٍ أن يمسّها. و`extensions/` أُضيفت بعد أن
# مُنِع بها `patch_esbuild_fileurl.py` — وهدفُه ملفُّ منبعٍ نظيفٌ كسائرها
# (`extensions/html-language-features/esbuild.browser.mts`). وهي الحجّةُ الشكليّةُ
# نفسُها التي يحذّر منها التعليقُ أدناه حين وُسِّعت من `src/` إلى `build/` و`cli/`.
_VSCODE_ROOTS = ("src/", "build/", "cli/", "extensions/")
# ‏ملفّاتٌ في جذر الشجرة بأسمائها لا بمجلّدها: ‏`LICENSE.txt` يشحنه التحزيمُ ويقرؤه المثبِّت [LIC-01]. تُسرَد
# بأسمائها لا يُفتح الجذرُ كلُّه: مسارٌ بلا مجلّدٍ ما زال على الأرجح خطأً في الكتابة.
_VSCODE_ROOT_FILES = ("LICENSE.txt",)


def _check_files_shape(patcher, vscode_tree=True):
    """شكلُ `FILES` في مرقِّع. ‏`vscode_tree`: مساراتُه في شجرة vscode (مرقِّعُ جذر) فتبدأ بجذرٍ منها؛ وإلّا (مرقِّعٌ
    على شجرة VSCodium، ‏`patch_cli_endpoints.py`) فمسارٌ نسبيٌّ لا يخرج عن شجرته."""
    spec = importlib.util.spec_from_file_location(
        "_root_" + patcher.replace(".", "_"), os.path.join(BUILD, patcher))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    attr = M.ROOT_PATCHER_FILES_ATTR.get(patcher, "FILES")
    files = getattr(mod, attr, None)
    at = f"build/{patcher}"
    assert files, f"{at}: {attr} مفقودة/فارغة — مرقِّعُ الجذر يُعلن فيها ملفّاتِه ليبلغها L1"
    assert not isinstance(files, str), (f"{at}: {attr} نصٌّ لا صفّ ({files!r}) — نقصت الفاصلةُ بعد العنصر الوحيد؟ "
                                        f"‏{attr} = (\"…\",)")
    # ‏[PM-01] شكلان مقبولان: **مسارٌ مجرَّد** لمرقِّعٍ يعرف ملفَّه ولا يجدول تعديلاتِه
    # (يُعلِنه ليبلغه L1 وحسب)، وثلاثيّةٌ لمرقِّعٍ يجدولها. وفرضُ الثلاثيّة كان يعني
    # أنّ النوعَ الأوّل لا يُسجَّل، أي يبقى خارجَ كلّ قياس — وهو كيف كسر
    # `patch_welcome_web_entries.py` بناءَ ويندوز. والمسارُ المجرّدُ يُفحَص شكلًا
    # كنظيره في الثلاثيّة، ثمّ يُترَك لـL1 يقيس سلوكَه فعلًا (تطبيقٌ · idempotency ·
    # نهاياتُ سطر) — وذاك برهانٌ أقوى من جدولٍ يُقرأ.
    why = (f" — يبدأ بأحد {', '.join(_VSCODE_ROOTS)} في شجرة vscode" if vscode_tree else
           " — نسبيٌّ من جذر شجرته، بلا شرطةٍ ولا حرفِ قرصٍ في أوّله ولا جزءٍ من نقاطٍ وحدها")
    for entry in files:
        if isinstance(entry, str):
            assert _path_ok(entry, vscode_tree), f"{at}: مسار غير صالح: {entry!r}" + why
            continue
        assert isinstance(entry, (tuple, list)) and len(entry) == 3, (
            f"{at}: إدخال FILES ليس ثلاثيًّا (المسار، الوسم، التعديلات) ولا مسارًا: {entry!r}"[:300])
        relpath, mark, edits = entry
        # ‏`src/` ليست الجذرَ الوحيد: بياناتُ نسخةِ ويندوز تُكتَب في سكربتات البناء
        # (`build/lib/electron.ts`) وفي مواردِ Rust (`cli/build.rs`)، لا في مصدر المحرّر.
        # وحصرُ المسار في `src/` كان سيمنع رقعةً صحيحةً بحجّةٍ شكليّة.
        assert isinstance(relpath, str) and _path_ok(relpath, vscode_tree, files_ok=False), \
            f"{at}: مسار غير صالح: {relpath!r}" + why
        assert isinstance(mark, str) and mark, f"{at}: وسم غير صالح لـ{relpath}"
        assert edits, f"{at}: لا تعديلات لـ{relpath}"
        for e in edits:
            assert len(e) == 3, f"{at}: تعديل ليس ثلاثيًّا في {relpath} — (المرساة، الاستبدال، العدد)"
            old, new, count = e
            # **والمرساةُ قد تكون صورًا لا صورةً واحدة.** مرقِّعٌ يعمل على شجرتين
            # (نظيفةٍ من مايكروسوفت في L1 وdev_sync · ومعالَجةٍ بـVSCodium في البناء)
            # يحتاج صورتين للنصّ نفسِه. تُفحَص كلُّ صورةٍ بالشروط نفسِها — فالتعميمُ
            # يوسّع ما يُقبَل شكلًا ولا يُرخي شيئًا ممّا يُفحَص.
            forms = old if isinstance(old, (tuple, list)) else (old,)
            assert forms, f"{at}: مرساة فارغة في {relpath}"
            for form in forms:
                assert isinstance(form, str) and form, f"{at}: مرساة فارغة في {relpath}"
                assert form != new, f"{at}: مرساة == استبدال في {relpath} (لا عمل)"
            assert isinstance(new, str) and new, f"{at}: استبدال فارغ في {relpath}"
            assert isinstance(count, int) and count > 0, f"{at}: عدّ غير موجب في {relpath}"
    # لا نُلزِم «الاستبدالُ يحوي المرساةَ أو الوسم»: مرقِّعاتُ الجذر تختلف في آليّة
    # الـidempotency (وسمٌ في الملفّ · ثابتٌ مستورَد · استبدالٌ كامل)، وL1 يبرهنها فعليًّا
    # بإعادة تشغيل المرقِّع والتأكّد أنّ شيئًا لم يتغيّر — وهو برهانٌ لا ادّعاء.
    # المسارات لا تتكرّر (إدخالان لملفٍّ واحد ⇒ الثاني يُتخطّى بالوسم فيموت صامتًا).
    # أمّا الوسمُ نفسُه فقد يتكرّر عبر ملفّاتٍ عمدًا (رقعةٌ واحدة بوسمٍ واحد لملفّين).
    # والمسارُ المجرّدُ مسارٌ لا ثلاثيّة: ‏`e[0]` عليه حرفُه الأوّل، فمساران يبدآن بـ`s` كانا «مكرّرَين» [SIGN-04].
    paths = [e if isinstance(e, str) else e[0] for e in files]
    assert len(paths) == len(set(paths)), (
        f"{at}: مساراتٌ مكرّرة في {attr}: {sorted({x for x in paths if paths.count(x) > 1})} — الإدخالُ الثاني يرى وسمَ "
        "الأوّل فيُتخطّى صامتًا: اجمع تعديلاتِهما في إدخالٍ واحد")


# ── مِرساةٌ لا تبتلع نهايةَ السطر [CRLF-02] (من نقطة الدخول)
@check("مِرساةٌ لا تبتلع نهايةَ السطر [CRLF-02]",
       pattern=PATTERN)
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
