# -*- coding: utf-8 -*-
"""فحصُ `build/patch_extension_nls.py`: الأمرُ المترجَمُ في امتدادٍ مدمج يبقى له اسمُه الإنجليزيّ في `original`، فتجده لوحةُ
الأوامر لمن يكتب «git clone» [T331]؛ وبوّابةُ المشحون ترفض ما بلا اسم. ونسخةُ المتصفّح تقرأ الترجمةَ من داخل حزمتها [T916].

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_extension_nls` (ثانية)،
و`--where build/patch_extension_nls.py` يسرده.
"""
import contextlib
import copy
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile

from lint_checks._framework import BUILD, _read, check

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


@check("امتدادٌ مدمج: فئةُ الأمر أو عنوانُه المكتوبان نصًّا بلا مفتاح يُترجمان من التكميليّ، والإنجليزيّةُ تبقى للبحث [T916]",
       subject="build/patch_extension_nls.py", reads=["build/mihrab_ext_nls_ar.json"])
def _literal_fields():
    mod = _load()
    manifest = {"contributes": {"commands": [{"command": "a", "title": "%clone%", "category": "Calls"},
                                             {"command": "b", "title": "Show", "category": "JSON"}]}}
    supp = {"Calls": "الاستدعاءات", "Show": "إظهار"}
    assert mod.keep_command_originals(manifest, _EN, _AR, supp), "لم يتغيّر بيانٌ فئتُه نصّ"
    a, b = manifest["contributes"]["commands"]
    assert a["category"] == {"value": "الاستدعاءات", "original": "Calls"}, f"فئةٌ حرفيّةٌ لم تُترجم: {a['category']!r}"
    assert b == {"command": "b", "title": {"value": "إظهار", "original": "Show"}, "category": "JSON"}, f"عنوانٌ حرفيّ: {b!r}"
    assert not mod.keep_command_originals(manifest, _EN, _AR, supp), "التشغيلُ الثاني غيّر ما تُرجم"
    assert mod.keep_command_originals(manifest, _EN, _AR, {}) and a["category"] == "Calls", "ترجمةٌ سقطت وبقيت في البيان"
    with open(os.path.join(BUILD, "mihrab_ext_nls_ar.json"), encoding="utf-8") as f:
        shipped = json.load(f)
    missing = [w for w in ("Calls", "Types", "Create", "Notebook", "Markdown Editor", "Show") if w not in shipped]
    assert not missing, f"فئاتٌ كُتبت نصًّا في المنبع بلا ترجمة: {missing}"


#: بيانُ إضافةٍ نصوصُه بلا مفاتيح، كما في `ms-vscode.vscode-js-profile-table`: صفٌّ لكلّ حقلٍ في `LITERAL_FIELDS`. و`@` علامةُ
#: ما يُترجم، وما بلا علامةٍ معرّفٌ أو نصٌّ للنموذج يوافق لفظُه ترجمةً ولا يُمسّ.
_MARKED = {"name": "Table", "displayName": "@Table", "description": "@Table", "contributes": {
    "commands": [{"command": "Table", "title": "Clear"}],
    "configuration": {"title": "@Table", "properties": {"Table": {"default": "Table", "enum": ["Table"],
                                                                  "markdownDeprecationMessage": "@Table"}}},
    "customEditors": [{"viewType": "Table", "displayName": "@Table"}, {"displayName": "Heap in VSCodium"},
                      {"displayName": "VS Code"}, {"displayName": "%d%"}],
    "debuggers": [{"type": "Table", "deprecated": "@Table"}],
    "languageModelTools": [{"name": "Table", "toolReferenceName": "Table", "displayName": "@Table", "userDescription": "@Table",
                            "modelDescription": "Table"}, {"name": "Table", "displayName": "Table"}],
    "notebookRenderer": [{"id": "Table", "displayName": "@Table"}],
    "notebooks": [{"type": "Table", "displayName": "@Table"}],
    "problemMatchers": [{"name": "Table", "owner": "Table", "label": "@Table"}],
    "terminal": {"completionProviders": [{"id": "Table", "description": "@Table"}]},
    "views": {"Table": [{"id": "Table", "name": "@Table"}]}}}
_BARE, _BARE_AR = (json.loads(json.dumps(_MARKED, ensure_ascii=False).replace("@Table", to)) for to in ("Table", "جدول"))
_SUPP = {"Table": "جدول", "Clear": "مسح", "Clone": "استنساخ", "Heap in VSCodium": "الكومة في VSCodium", "%d%": "لا يُقرأ"}


@check("امتدادٌ مدمج: نصوصُ البيان المكتوبةُ بلا مفتاح في غير الأوامر تُترجم، ولو كان بلا package.nls.json، وفي نسخة المتصفّح أيضًا، والبوّابةُ ترفض ما بقي [T1066]",
       subject="build/patch_extension_nls.py", reads=["build/mihrab_ext_nls_ar.json"])
def _literal_manifest():
    mod = _load()
    names = [w for w in ("CPU Profile Table Visualizer", "Heap Profile Table Visualizer", "Heap Snapshot Table Visualizer",
                         "Clear Profile Code Lenses", "Table Visualizer for JavaScript Profiles", "Markdown Preview", "Terminal")
             if w not in mod._load_supplement()]
    assert not names, f"نصوصٌ حرفيّةٌ في المنبع بلا ترجمة: {names}"
    tmp = tempfile.mkdtemp(prefix="mihrab-ext-bare-")
    path = os.path.join(tmp, "extensions", "bare", "package.json")
    argv, mod._load_supplement = sys.argv, lambda: dict(_SUPP)
    try:
        def write(obj, to=path):
            os.makedirs(os.path.dirname(to), exist_ok=True)
            with open(to, "w", encoding="utf-8") as f:
                json.dump(obj, f, ensure_ascii=False)

        def run():
            sys.argv, err = ["x", tmp], io.StringIO()
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
                mod.main()   # شجرةٌ من إضافةٍ واحدة ترفضها البوّابةُ لأسبابٍ أخرى: يُنظر في قولها عن النصوص وحدَه
            return err.getvalue()

        write(_BARE)
        gate = io.StringIO()
        with contextlib.redirect_stderr(gate), contextlib.redirect_stdout(io.StringIO()):
            mod.verify(tmp, include_core=False)
        assert "15 نصًّا في بيانات الامتدادات له ترجمةٌ وبقي إنجليزيًّا: bare: «Table»" in gate.getvalue(), f"البوّابةُ قبلت بيانًا إنجليزيًّا: {gate.getvalue()}"
        said, got = run(), json.loads(_read(path))
        want = copy.deepcopy(_BARE_AR)
        want["contributes"]["customEditors"][1]["displayName"] = "الكومة في محراب"
        want["contributes"]["commands"][0]["title"] = {"value": "مسح", "original": "Clear"}
        assert got == want, f"بيانٌ بلا package.nls.json: {got}"
        assert "وبقي إنجليزيًّا" not in said, f"بيانٌ مترجَمٌ رُفض: {said}"
        run()
        assert json.loads(_read(path)) == want, "التشغيلُ الثاني غيّر البيان"
        # إضافةٌ لها package.nls.json وفيها نصٌّ مباشر: الأصلُ الإنجليزيّ يُكتب للبحث، والمباشرُ يُترجم.
        keyed = os.path.join(tmp, "extensions", "keyed", "package.json")
        write({"name": "keyed", "displayName": "Table", "contributes": {"commands": [
            {"command": "x", "title": "%clone%", "category": "Clear"}]}}, keyed)
        write({"clone": "Clone"}, os.path.join(os.path.dirname(keyed), "package.nls.json"))
        for turn in ("الأوّل", "الثاني"):
            run()
            assert json.loads(_read(keyed)) == {"name": "keyed", "displayName": "جدول", "contributes": {"commands": [
                {"command": "x", "title": {"value": "%clone%", "original": "Clone"},
                 "category": {"value": "مسح", "original": "Clear"}}]}}, f"بيانٌ له package.nls.json، التشغيلُ {turn}: {_read(keyed)}"
        # نسخةُ المتصفّح تأخذ ما على القرص.
        entry = {"extensionPath": "bare", "packageJSON": copy.deepcopy(_BARE)}
        assert mod._wanted_entry(entry, os.path.join(tmp, "extensions"))["packageJSON"] == want, "قائمةُ المتصفّح لم تأخذ نصوصَ البيان"
        assert entry["packageJSON"] == _BARE, "تغيّرت القائمةُ الأصل، فلا يُعرف أنّها تحتاج كتابة"
        write({"name": "bare", "contributes": {"commands": []}})
        try:
            mod._wanted_entry(entry, os.path.join(tmp, "extensions"))
        except ValueError as e:
            assert "ليس في package.json على القرص" in str(e), e
        else:
            raise AssertionError("نصٌّ سقط من القرص وبقي في الحزمة قُبل")
    finally:
        sys.argv = argv
        shutil.rmtree(tmp, ignore_errors=True)


# كما يكتبه المصغِّر: مفاتيحُ بلا اقتباس، ونصٌّ بثلاثة أصناف، و!0، وأُسٌّ، وقوسٌ داخل نصّ، وسطرٌ جديد في قالب.
_JS = (r"""a=1;if(o.isBuilt)c=[{extensionPath:"markdown-language-features",packageJSON:{name:'md',on:!0,off:!1,n:1e3,f:-.5,h:0x1F,z:null,"""
       r""""a-b":"}]\"\u0041\x42\u{1F600}\ud83d\ude00",1:[],contributes:{commands:[{command:"x",title:"%clone%"}],menus:{}}},"""
       r"""packageNLS:{clone:"Clone",cat:`two
lines \`q\``}},{extensionPath:"bare",packageJSON:{name:"bare"},readmePath:"bare/README.md"}];else{let l=[{x:1}]}""")


@check("نسخةُ المتصفّح: قائمةُ الإضافات داخل الحزمة تُقرأ كما كتبها المصغِّر، وتأخذ ترجمةَ القرص، وما حولها كما كان، والبوّابةُ ترفض ما بقي إنجليزيًّا [T916]",
       subject="build/patch_extension_nls.py")
def _embedded_list():
    mod = _load()
    entries, start, end = mod.read_embedded(_JS)
    first = entries[0]["packageJSON"]
    assert _JS[:start].endswith("c=") and _JS[end:].startswith(";else{"), f"حدودُ القائمة: {_JS[end:end + 20]!r}"
    assert {k: first[k] for k in ("on", "off", "n", "f", "h", "z", "a-b", "1")} == {
        "on": True, "off": False, "n": 1000, "f": -0.5, "h": 31, "z": None, "a-b": '}]"AB\U0001F600\U0001F600', "1": []}, f"قيمٌ لم تُقرأ كما هي: {first}"
    assert entries[0]["packageNLS"]["cat"] == "two\nlines `q`" and entries[1]["readmePath"] == "bare/README.md", f"{entries}"
    for label, text in (("بلا قائمة", "var a=[{x:1}]"), ("قائمتان", _JS + _JS), ("مبتورة", _JS[:end - 1]),
                        ("بمفتاحٍ عدديٍّ غير قياسيّ", _JS.replace(",1:[]", ",1e3:[]")), ("فيها تعبير", _JS.replace("n:1e3", "n:f(1)")), ("فيها قالبٌ بتعبير", _JS.replace("two\n", "${x}\n"))):
        try:
            mod.read_embedded(text)
        except ValueError:
            continue
        raise AssertionError(f"حزمةٌ {label} قُرئت بلا خطأ")
    tmp = tempfile.mkdtemp(prefix="mihrab-ext-web-")
    try:
        assert mod.web_bundles(tmp) == [] and mod.embedded_errors(tmp) == [], "المكتبيُّ بلا حزمة متصفّح، والبوّابةُ تطلبها"
        shipped = {"name": "md", "contributes": {"commands": [{"command": "x", "title": {"value": "%clone%", "original": "Clone"}}]}}
        nls = {"clone": "استنساخ", "cat": "المراجع"}
        for name, obj in (("markdown-language-features/package.json", shipped), ("markdown-language-features/package.nls.json", nls),
                          ("bare/package.json", {"name": "bare"})):
            path = os.path.join(tmp, "extensions", *name.split("/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(obj, f, ensure_ascii=False)
        for rel in mod.WEB_BUNDLES:
            os.makedirs(os.path.dirname(os.path.join(tmp, rel)), exist_ok=True)
            with open(os.path.join(tmp, rel), "w", encoding="utf-8", newline="") as f:
                f.write(_JS)
        assert len(mod.WEB_BUNDLES) == 3 and len(mod.embedded_errors(tmp)) == 3, f"البوّابةُ قبلت حزمًا إنجليزيّة: {mod.embedded_errors(tmp)}"
        assert mod.translate_embedded(tmp) == [(rel, 2, 1) for rel in mod.WEB_BUNDLES], "لم تأخذ الحزمُ الثلاث ترجمةَ القرص"
        assert mod.embedded_errors(tmp) == [], f"حزمٌ مترجَمةٌ رُفضت: {mod.embedded_errors(tmp)}"
        for rel in mod.WEB_BUNDLES:
            text = _read(os.path.join(tmp, rel))
            got, s2, e2 = mod.read_embedded(text)
            assert text[:s2] == _JS[:start] and text[e2:] == _JS[end:], f"{rel}: تغيّر ما حول القائمة"
            assert got[0]["packageNLS"] == nls and got[0]["packageJSON"]["contributes"]["commands"] == shipped["contributes"]["commands"], \
                f"{rel}: نصوصُ القائمة أو أوامرُها غيرُ ما على القرص: {got[0]}"
            assert {k: v for k, v in got[0]["packageJSON"].items() if k != "contributes"} == {k: v for k, v in first.items() if k != "contributes"} \
                and got[0]["packageJSON"]["contributes"]["menus"] == {} and got[1] == entries[1], f"{rel}: تغيّر من القائمة غيرُ الترجمة"
        os.remove(os.path.join(tmp, mod.STATIC_BUNDLES[1]))
        assert ["غائبة" in e for e in mod.embedded_errors(tmp)] == [True], f"حزمةُ موقعٍ تغيّر اسمُها مرّت: {mod.embedded_errors(tmp)}"
        with open(os.path.join(tmp, mod.STATIC_BUNDLES[1]), "w", encoding="utf-8", newline="") as f:
            f.write(text)
        assert mod.translate_embedded(tmp) == [(rel, 2, 0) for rel in mod.WEB_BUNDLES], "التشغيلُ الثاني كتب"
        with open(os.path.join(tmp, "extensions", "markdown-language-features", "package.json"), "w", encoding="utf-8") as f:
            json.dump({"name": "md", "contributes": {}}, f)
        for judge in (mod.embedded_errors, mod.translate_embedded):
            try:
                said = str(judge(tmp))
            except (ValueError, KeyError) as e:
                said = str(e)
            assert "ليست في package.json على القرص" in said, f"أوامرُ سقطت من القرص وبقيت في الحزمة، ولم يقله {judge.__name__}: {said}"
        # شاهدُ القائمة: بلا إضافةٍ معروفةٍ فيها فالقائمةُ غيرُ ما نظنّ.
        with open(os.path.join(tmp, mod.WEB_BUNDLES[2]), "w", encoding="utf-8") as f:
            f.write('c=[{extensionPath:"bare",packageJSON:{name:"bare"}}]')
        assert ["الشاهد" in e for e in mod.embedded_errors(tmp)] == [False, False, True], f"قائمةٌ بلا الشاهد: {mod.embedded_errors(tmp)}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    assert "translate_embedded" in mod.main.__code__.co_names, "‏main لا تكتب الترجمةَ في الحزمة"
    assert "embedded_errors" in mod.verify.__code__.co_names, "‏verify لا تقرأ الحزمة"
