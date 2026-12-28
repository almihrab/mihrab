# -*- coding: utf-8 -*-
"""فحصُ `build/patch_extension_nls.py`: الأمرُ المترجَمُ في امتدادٍ مدمج يبقى له اسمُه الإنجليزيّ في `original`، فتجده لوحةُ
الأوامر لمن يكتب «git clone» [T331]؛ وبوّابةُ المشحون ترفض ما بلا اسم.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_extension_nls` (ثانية)،
و`--where build/patch_extension_nls.py` يسرده.
"""
import copy
import importlib.util
import json
import os
import shutil
import tempfile

from lint_checks._framework import BUILD, check

_EN = {"clone": "Clone", "cat": "References", "same": "Emmet", "note": {"message": "Open in VS Code", "comment": ["x"]},
       "blank": " "}
_AR = {"clone": "استنساخ", "cat": "المراجع", "same": "Emmet", "note": "فتح في محراب", "blank": "فراغ"}
_MANIFEST = {"name": "t", "contributes": {"commands": [
    {"command": "a", "title": "%clone%", "shortTitle": "%clone%", "category": "Git"},
    {"command": "b", "title": "%note%", "category": "%cat%"},
    {"command": "c", "title": "%same%"},
    {"command": "d", "title": "Literal"},
    {"command": "e", "title": "%blank%"},
    {"command": "f", "title": "%missing%"},
]}}


def _load():
    spec = importlib.util.spec_from_file_location("mihrab_ext_nls_lint", os.path.join(BUILD, "patch_extension_nls.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@check("امتدادٌ مدمج: عنوانُ الأمر المترجَم وفئتُه يحملان الاسمَ الإنجليزيّ للبحث، وما لا يُترجم يبقى نصًّا، والإعادةُ بلا أثر [T331]",
       subject="build/patch_extension_nls.py", reads=["build/mihrab_brand.py"])
def _command_originals():
    """اللوحةُ تبحث في `title.original`، ولا يصلها إلّا من بيان الامتداد: ترجمتُنا في `package.nls.json` وحدَه تمحو الأصل."""
    mod = _load()
    manifest = copy.deepcopy(_MANIFEST)
    assert mod.keep_command_originals(manifest, _EN, _AR), "لم يتغيّر بيانٌ فيه أمرٌ مترجَم"
    got = manifest["contributes"]["commands"]
    want = [
        ("الأمر", got[0]["title"], {"value": "%clone%", "original": "Clone"}),
        ("فئةٌ حرفيّة", got[0]["category"], "Git"),
        ("العنوانُ القصير", got[0]["shortTitle"], "%clone%"),
        ("قيمةٌ بصيغة message، واسمُ المنبع", got[1]["title"], {"value": "%note%", "original": "Open in محراب"}),
        ("فئةٌ مترجَمة", got[1]["category"], {"value": "%cat%", "original": "References"}),
        ("ما لا ترجمةَ له", got[2]["title"], "%same%"),
        ("عنوانٌ حرفيّ", got[3]["title"], "Literal"),
        ("أصلٌ فارغ", got[4]["title"], "%blank%"),
        ("مفتاحٌ غائب", got[5]["title"], "%missing%"),
    ]
    bad = [f"{name}: {value!r} لا {expected!r}" for name, value, expected in want if value != expected]
    assert not bad, "؛ ".join(bad)
    before = json.dumps(manifest, ensure_ascii=False)
    assert not mod.keep_command_originals(manifest, _EN, _AR) and json.dumps(manifest, ensure_ascii=False) == before, \
        "التشغيلُ الثاني على البيان نفسِه غيّره"
    # ترجمةٌ سقطت في تشغيلةٍ تالية: يعود النصّ، ولا يبقى كائنٌ بقيمتين متساويتين.
    assert mod.keep_command_originals(manifest, _EN, dict(_AR, clone="Clone")) and \
        manifest["contributes"]["commands"][0]["title"] == "%clone%", "أمرٌ لم يعد مترجَمًا بقي كائنًا"
    single = {"contributes": {"commands": {"command": "a", "title": "%clone%"}}}
    assert mod.keep_command_originals(single, _EN, _AR) and isinstance(single["contributes"]["commands"]["title"], dict), \
        "أمرٌ واحدٌ بلا قائمة (يقبله المنبع) لم يُعالَج"
    for empty in ({}, {"contributes": {}}, {"contributes": {"commands": None}}):
        assert not mod.keep_command_originals(empty, _EN, _AR), f"بيانٌ بلا أوامر عُدّ متغيّرًا: {empty}"


@check("بوّابةُ الامتدادات تعدّ الأوامرَ المترجَمة في المشحون، وترفض ما بلا اسمٍ إنجليزيّ يُبحث به [T331]",
       subject="build/patch_extension_nls.py")
def _missing_originals_gate():
    mod = _load()
    tmp = tempfile.mkdtemp(prefix="mihrab-ext-nls-")
    try:
        ext = os.path.join(tmp, "t")
        os.makedirs(ext)

        def write(manifest, nls):
            for name, obj in (("package.json", manifest), ("package.nls.json", nls)):
                with open(os.path.join(ext, name), "w", encoding="utf-8") as f:
                    json.dump(obj, f, ensure_ascii=False)

        shipped = copy.deepcopy(_MANIFEST)
        shipped["contributes"]["commands"] = shipped["contributes"]["commands"][:4]
        write(shipped, _AR)
        n, bad = mod.missing_originals(tmp)
        assert n == 3 and bad == ["t: a (title)", "t: b (title)", "t: b (category)"], f"بيانٌ كما في المنبع: {n}، {bad}"
        mod.keep_command_originals(shipped, _EN, _AR)
        write(shipped, _AR)
        assert mod.missing_originals(tmp) == (3, []), f"بيانٌ مرقَّع: {mod.missing_originals(tmp)}"
        for label, original in (("عربيّ", "استنساخ"), ("فارغ", "  "), ("غائب", None)):
            wrong = copy.deepcopy(shipped)
            wrong["contributes"]["commands"][0]["title"]["original"] = original
            write(wrong, _AR)
            assert mod.missing_originals(tmp)[1] == ["t: a (title)"], f"أصلٌ {label} لم يُرفض"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # والبوّابةُ نفسُها تحكم به، لا الدالّةُ وحدَها.
    calls = mod.verify.__code__.co_names
    assert "missing_originals" in calls, "‏verify لا تستدعي missing_originals"
    assert "keep_command_originals" in mod.main.__code__.co_names, "‏main لا تستدعي keep_command_originals"
