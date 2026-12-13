# -*- coding: utf-8 -*-
"""L0-2 وL0-2ب، بترتيب فحوصهما: رُقَعُ المنبع (`CORE_DIFFS`) موجودةٌ وسليمةُ الشكل ولا تمسّ غير src/،
وكلٌّ منها موصولةٌ (خطوةٌ في `APPLY_STEPS` يطبّقها المنفِّذ فشلًا لا تخطّيًا)، و`FILES` في مرقِّعات
الجذر سليمةُ البنية.

منقولٌ من lint_patchers.py كما هو [TST-04]؛ تستورده نقطةُ الدخول في موضع قسمه فيبقى ترتيبُ الفحوص.
"""
import os
import re

from lint_checks.core import BUILD, M, ROOT, _read, check


@check("رُقَعُ المنبع (CORE_DIFFS) موجودةٌ وسليمةُ الشكل ولا تمسّ غير src/")
def _core_diffs_shape():
    for diff in getattr(M, "CORE_DIFFS", []):
        path = os.path.join(ROOT, diff.replace("/", os.sep))
        assert os.path.isfile(path), f"رُقعةُ منبعٍ مفقودة: {diff}"
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
        assert text.startswith("diff --git "), f"ليست diff موحَّدة: {diff}"
        files = M.core_diff_files(ROOT, diff)
        assert files, f"رُقعةٌ بلا ملفّات: {diff}"
        for rel in files:
            assert rel.startswith("src/"), f"رُقعةُ منبعٍ تمسّ خارج src/: {rel} ({diff})"
        # وسمُ محرابٍ في شيفرةٍ يُفترَض أنّها منبعيّةٌ صرفة = دَينٌ لا يُرفَع.
        for token in ("mihrab", "محراب"):
            assert token not in text.lower() if token == "mihrab" else token not in text, (
                f"رُقعةُ المنبع {diff} تحوي «{token}» — لن تُقبَل في الرفع")


@check("كلُّ رُقعةِ منبعٍ موصولةٌ: ملفُّها في patches/core/ خطوةٌ في APPLY_STEPS، ومذكورةٌ في patches/README.md")
def _core_diffs_wired():
    """رُقعةٌ في `patches/core/` لا يطبّقها أحدٌ **تُقرأ كأنّها تعمل**.

    والتطبيقُ صفٌّ واحد: خطوةُ `diff` في APPLY_STEPS (‏patches/manifest.py) يطبّقها المنفِّذ في البناء والتشغيل
    الحيّ، وفشلُها قاتلٌ هناك (يقيسه `_apply_executor_behaviour`). فيُقاس هنا الاتّجاهُ الآخر: كلُّ ملفٍّ `.patch`
    على القرص له صفّ — ملفٌّ بلا صفٍّ يخرج المنتجُ ناقصَه ولا يفشل شيء.
    """
    diffs = list(getattr(M, "CORE_DIFFS", []))
    assert diffs, "لا رُقَعَ منبعٍ في المانيفست — عمِيَ الفحص"
    core = os.path.join(ROOT, "patches", "core")
    on_disk = sorted("patches/core/" + n for n in os.listdir(core) if n.endswith(".patch"))
    orphan = [p for p in on_disk if p not in diffs]
    assert not orphan, (f"رُقَعٌ في patches/core/ بلا خطوةٍ في APPLY_STEPS — لا تُطبَّق: {orphan}. أضِف صفَّها "
                        f"(\"diff\", \"<المسار>\", None) في موضعه من الخطّة (patches/README.md «أضفتَ رقعةَ منبع؟»)")
    readme = _read(os.path.join(ROOT, "patches/README.md"))
    for diff in diffs:
        # ورقعةٌ بلا سطرٍ في جدول `patches/README.md` دَينٌ لا يعرفه أحدٌ بعد أشهر.
        assert os.path.basename(diff) in readme, (
            f"‏{diff} غيرُ مذكورٍ في patches/README.md — رقعةٌ تُشحَن بلا مبرَّرٍ مكتوب")


# ───────────────────── L0-2ب: بنية FILES في مرقِّعات الجذر ─────────────────────
@check("FILES في مرقِّعات الجذر سليمة (وسوم فريدة، عدّ موجب، شكل صحيح)")
def _editor_files_shape():
    import importlib.util
    root_patchers = [n for n, m, _t in M.PATCHERS if m == "root"]
    assert root_patchers, "لا مرقِّعَ جذرٍ في المانيفست"
    for patcher in root_patchers:
        _check_files_shape(patcher)


# ‏جذورُ شجرة vscode التي يجوز لمرقِّعٍ أن يمسّها. و`extensions/` أُضيفت بعد أن
# مُنِع بها `patch_esbuild_fileurl.py` — وهدفُه ملفُّ منبعٍ نظيفٌ كسائرها
# (`extensions/html-language-features/esbuild.browser.mts`). وهي الحجّةُ الشكليّةُ
# نفسُها التي يحذّر منها التعليقُ أدناه حين وُسِّعت من `src/` إلى `build/` و`cli/`.
_VSCODE_ROOTS = ("src/", "build/", "cli/", "extensions/")
# ‏ملفّاتٌ في جذر الشجرة بأسمائها لا بمجلّدها: ‏`LICENSE.txt` يشحنه التحزيمُ ويقرؤه المثبِّت [LIC-01]. تُسرَد
# بأسمائها لا يُفتح الجذرُ كلُّه: مسارٌ بلا مجلّدٍ ما زال على الأرجح خطأً في الكتابة.
_VSCODE_ROOT_FILES = ("LICENSE.txt",)


def _check_files_shape(patcher):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_root_" + patcher.replace(".", "_"), os.path.join(BUILD, patcher))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    attr = M.ROOT_PATCHER_FILES_ATTR.get(patcher, "FILES")
    files = getattr(mod, attr, None)
    assert files, f"{attr} مفقودة/فارغة في {patcher}"
    # ‏[PM-01] شكلان مقبولان: **مسارٌ مجرَّد** لمرقِّعٍ يعرف ملفَّه ولا يجدول تعديلاتِه
    # (يُعلِنه ليبلغه L1 وحسب)، وثلاثيّةٌ لمرقِّعٍ يجدولها. وفرضُ الثلاثيّة كان يعني
    # أنّ النوعَ الأوّل لا يُسجَّل، أي يبقى خارجَ كلّ قياس — وهو كيف كسر
    # `patch_welcome_web_entries.py` بناءَ ويندوز. والمسارُ المجرّدُ يُفحَص شكلًا
    # كنظيره في الثلاثيّة، ثمّ يُترَك لـL1 يقيس سلوكَه فعلًا (تطبيقٌ · idempotency ·
    # نهاياتُ سطر) — وذاك برهانٌ أقوى من جدولٍ يُقرأ.
    marks = []
    for entry in files:
        if isinstance(entry, str):
            assert entry.startswith(_VSCODE_ROOTS) or entry in _VSCODE_ROOT_FILES, f"مسار غير صالح: {entry}"
            continue
        assert len(entry) == 3, f"إدخال FILES ليس ثلاثيًّا: {entry[:1]}"
        relpath, mark, edits = entry
        # ‏`src/` ليست الجذرَ الوحيد: بياناتُ نسخةِ ويندوز تُكتَب في سكربتات البناء
        # (`build/lib/electron.ts`) وفي مواردِ Rust (`cli/build.rs`)، لا في مصدر المحرّر.
        # وحصرُ المسار في `src/` كان سيمنع رقعةً صحيحةً بحجّةٍ شكليّة.
        assert isinstance(relpath, str) and relpath.startswith(_VSCODE_ROOTS),             f"مسار غير صالح: {relpath}"
        assert isinstance(mark, str) and mark, f"وسم غير صالح لـ{relpath}"
        marks.append(mark)
        assert edits, f"لا تعديلات لـ{relpath}"
        for e in edits:
            assert len(e) == 3, f"تعديل ليس ثلاثيًّا في {relpath}"
            old, new, count = e
            # **والمرساةُ قد تكون صورًا لا صورةً واحدة.** مرقِّعٌ يعمل على شجرتين
            # (نظيفةٍ من مايكروسوفت في L1 وdev_sync · ومعالَجةٍ بـVSCodium في البناء)
            # يحتاج صورتين للنصّ نفسِه. تُفحَص كلُّ صورةٍ بالشروط نفسِها — فالتعميمُ
            # يوسّع ما يُقبَل شكلًا ولا يُرخي شيئًا ممّا يُفحَص.
            forms = old if isinstance(old, (tuple, list)) else (old,)
            assert forms, f"مرساة فارغة في {relpath}"
            for form in forms:
                assert isinstance(form, str) and form, f"مرساة فارغة في {relpath}"
                assert form != new, f"مرساة == استبدال في {relpath} (لا عمل)"
            assert isinstance(new, str) and new, f"استبدال فارغ في {relpath}"
            assert isinstance(count, int) and count > 0, f"عدّ غير موجب في {relpath}"
    # لا نُلزِم «الاستبدالُ يحوي المرساةَ أو الوسم»: مرقِّعاتُ الجذر تختلف في آليّة
    # الـidempotency (وسمٌ في الملفّ · ثابتٌ مستورَد · استبدالٌ كامل)، وL1 يبرهنها فعليًّا
    # بإعادة تشغيل المرقِّع والتأكّد أنّ شيئًا لم يتغيّر — وهو برهانٌ لا ادّعاء.
    # المسارات لا تتكرّر (إدخالان لملفٍّ واحد ⇒ الثاني يُتخطّى بالوسم فيموت صامتًا).
    # أمّا الوسمُ نفسُه فقد يتكرّر عبر ملفّاتٍ عمدًا (رقعةٌ واحدة بوسمٍ واحد لملفّين).
    # والمسارُ المجرّدُ مسارٌ لا ثلاثيّة: ‏`e[0]` عليه حرفُه الأوّل، فمساران يبدآن بـ`s` كانا «مكرّرَين» [SIGN-04].
    paths = [e if isinstance(e, str) else e[0] for e in files]
    assert len(paths) == len(set(paths)), f"مساراتٌ مكرّرة في {patcher}: {paths}"
