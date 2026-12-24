# -*- coding: utf-8 -*-
"""‏`build/mihrab_brand.py`: وحدةُ تطبيع الهويّة موصولةٌ بمسارَي النصّ المُصيَّر (الخَبز والحقن)، والحقنُ يكتب في الملفّ
المقروء فعلًا، و`build/build.sh` يستدعي بوّابتَه ويحرس تسرّبَ اسم التوزيعة الأمّ بنمطِ grep يعمل على macOS.

منقولٌ من نقطة الدخول [TST-04]، ويُقرأ الوصلُ من شجرة الصياغة: الاستيرادُ ونداءُ `rebrand` (وفي الحقن:
في `_build_map` و`keep_command_originals` كلتيهما، و`rebrand_tree`) لا ذكرُ الاسم. ولا يُقاس أنّ نتيجةَ النداء تُستعمل. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.mihrab_brand` (ثانية)، و`--where build/mihrab_brand.py` يسرده.
"""
import ast
import os

from lint_checks._framework import BUILD, _read, check


# ── تطبيعُ الهويّة موصولٌ بمسارَي النصّ المُصيَّر (من نقطة الدخول)
@check("تطبيع الهويّة: الوحدة موصولةٌ بكلّ مسارٍ يُكتَب فيه نصٌّ مُصيَّر، والمسارُ المقروء مقصود",
       subject="build/mihrab_brand.py", reads=["build/bake_nls_arabic.py", "build/patch_extension_nls.py", "build/build.sh"])
def _brand_wiring():
    assert os.path.isfile(os.path.join(BUILD, "mihrab_brand.py")), \
        "وحدة تطبيع الهويّة مفقودة: build/mihrab_brand.py"
    # النصُّ المُصيَّر يُكتَب في مسارين اثنين لا غير؛ كلاهما يجب أن يمرّ بالتطبيع، وإلّا
    # تسرّب اسمُ التوزيعة الأمّ من المسار المنسيّ — وهو بعينه ما وقع قبل [م1].
    # ويُقرأ من شجرة الصياغة: ذكرُ الوحدة في وثيقةٍ أو تعليقٍ أو اسمِ متغيّرٍ ليس وصلًا.
    # ‏`{نداء: الدوالُّ التي يُطلب في كلٍّ منها}`، و`None` = في أيّ موضعٍ من الملفّ. في الحقن نداءان لـ`rebrand`
    # (القيمُ العربيّة، والاسمُ الإنجليزيُّ في `original`)، فأحدُهما لا يشهد للآخر.
    for f, wants in (("bake_nls_arabic.py", {"rebrand": (None,)}),
                     ("patch_extension_nls.py", {"rebrand": ("_build_map", "keep_command_originals"),
                                                 "rebrand_tree": (None,)})):
        tree = ast.parse(_read(os.path.join(BUILD, f)))
        # ‏`import mihrab_brand as x` ثمّ `x.rebrand(…)`، أو `from mihrab_brand import rebrand` ثمّ `rebrand(…)`.
        alias = {a.asname or a.name for n in ast.walk(tree) if isinstance(n, ast.Import)
                 for a in n.names if a.name == "mihrab_brand"}
        direct = {a.asname or a.name: a.name for n in ast.walk(tree)
                  if isinstance(n, ast.ImportFrom) and n.module == "mihrab_brand" for a in n.names}
        assert alias or direct, f"build/{f} لا يستدعي تطبيع الهويّة: لا يستورد mihrab_brand (تسرّبُ اسمِ المنبع)"
        called = set()                         # ‏(النداء، الدالّةُ العليا التي هو فيها)، ويُسجَّل كلُّ نداءٍ أيضًا بـNone
        scopes = [(None, tree)] + [(n.name, n) for n in tree.body if isinstance(n, ast.FunctionDef)]
        absent = sorted({w for places in wants.values() for w in places} - {n for n, _ in scopes} - {None})
        assert not absent, (f"build/{f} بلا الدالّة {' · '.join(absent)} التي يُطلب فيها نداءُ التطبيع — إن أُعيدت "
                            "تسميتُها عمدًا فحدِّث الاسمَ في tests/static/lint_checks/build/mihrab_brand.py")
        for where, fn in ((w, n.func) for w, top in scopes for n in ast.walk(top) if isinstance(n, ast.Call)):
            if isinstance(fn, ast.Attribute) and isinstance(fn.value, ast.Name) and fn.value.id in alias:
                called.add((fn.attr, where))
            elif isinstance(fn, ast.Name) and fn.id in direct:
                called.add((direct[fn.id], where))
        lost = [name + (f" في {w}" if w else "") for name, places in wants.items() for w in places
                if (name, w) not in called]
        assert not lost, f"build/{f} يستورد التطبيع ولا يستدعي منه: {' · '.join(lost)} (تسرّبُ اسمِ المنبع)"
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
