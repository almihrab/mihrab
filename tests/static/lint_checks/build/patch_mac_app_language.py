# -*- coding: utf-8 -*-
"""فحصُ `build/patch_mac_app_language.py` [T313]: لغةُ التطبيق على ماك موصولةٌ بالإقلاع وبالإعداد وبطلب إعادة التشغيل،
ونصُّ الإعداد وعنوانُه بالعربيّة. ومنطقُ الكتابة والإزالة يقيسه `tests/apply/mac_language.test.mjs`.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد. تشغيلُه وحدَه:
‏`python tests/static/lint_patchers.py --module build.patch_mac_app_language`.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._framework import BUILD, M, ROOT, _read, check


def _load(name, *parts):
    dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, *parts))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = dwb
    return mod


@check("لغةُ التطبيق على ماك: موصولةٌ بالإقلاع وبإعدادها وبطلب إعادة التشغيل، ولا تُكتب في التشغيل من المصدر [T313]",
       subject="build/patch_mac_app_language.py",
       reads=["tests/apply/snapshot", "patches/core/mihrabMacLanguage.ts", "patches/core/mihrabMacLanguageMain.ts", "patches/manifest.py"])
def _mac_language_wired():
    p = _load("_l0_mac_language", "build", "patch_mac_app_language.py")
    assert ("patcher", "build/patch_mac_app_language.py", ".") in [tuple(x) for x in M.APPLY_STEPS], "المرقِّعُ ليس خطوةً في APPLY_STEPS"
    tmp = tempfile.mkdtemp(prefix="mihrab-mac-language-")
    try:
        clean = {}
        for rel, _mark, _edits in p.FILES:
            dest = os.path.join(tmp, *rel.split("/"))
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copyfile(os.path.join(ROOT, "tests", "apply", "snapshot", *rel.split("/")), dest)
            clean[rel] = _read(dest)
        out = {}
        for turn in (1, 2):
            r = subprocess.run([sys.executable, "-B", os.path.join(BUILD, "patch_mac_app_language.py"), tmp],
                               capture_output=True, text=True, encoding="utf-8", errors="replace")
            assert r.returncode == 0, f"المرقِّعُ خرج {r.returncode} في المرّة {turn}: {(r.stderr or r.stdout).strip()[:300]}"
            now = {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel in [*clean, *(d for _s, d in p.NEW_FILES)]}
            assert turn == 1 or now == out, "المرّةُ الثانية غيّرت ما كتبته الأولى"
            out = now
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    for rel in clean:
        bad = [x for x in set(out[rel].splitlines()) - set(clean[rel].splitlines()) if not x.isascii()]
        assert not bad, f"{rel}: سطرٌ مُضافٌ غيرُ ASCII (يُسقط hygiene المنبع): {bad[0][:80]!r}"
    app, desktop, relaunch = (out[rel] for rel in clean)
    call = ("this._register(registerMacLanguage(this.environmentMainService.isBuilt ? this.productService.darwinBundleIdentifier : undefined, "
            "this.configurationService, this.logService));")
    assert app.count(call) == 1, "app.ts لا يستدعي registerMacLanguage بمعرّف التطبيق في البناء وحدَه"
    assert app.index("async startup()") < app.index(call) < app.index("this.setupSharedProcess("), "الاستدعاءُ خارج startup أو بعد بناء الخدمات"
    entry = re.search(r"'window\.nativeRightToLeft': \{(.*?)\n\t\t\t\},?\n", desktop, re.S)
    assert entry, "الإعدادُ window.nativeRightToLeft غيرُ مسجَّل"
    for must in ("'type': 'boolean'", "'default': true", "ConfigurationScope.APPLICATION", "'included': isMacintosh"):
        assert must in entry.group(1), f"تسجيلُ الإعداد بلا {must}"
    assert re.search(r"SETTINGS = \[[^\]]*'window\.nativeRightToLeft'", relaunch), "تغييرُ الإعداد لا يبلغ طلبَ إعادة التشغيل"
    assert "processChanged(isMacintosh && this.nativeRightToLeft.handleChange(this.configurationService.getValue<boolean>('window.nativeRightToLeft')));" in relaunch, "طلبُ إعادة التشغيل لا يقرأ الإعداد"
    main = out["src/vs/code/electron-main/mihrabMacLanguageMain.ts"]
    for must, why in (
            ("const SETTING = 'window.nativeRightToLeft';", "اسمُ الإعداد"),
            ("if (!isMacintosh || !bundleIdentifier) {", "ماك وحدَه، وبمعرّفٍ وحدَه"),
            ("getValue(SETTING) !== false && isArabicInterface(process.env['VSCODE_NLS_CONFIG'])", "الغائبُ مفعَّل، والواجهةُ عربيّة"),
            ("['read', bundleIdentifier, LANGUAGES_KEY]", "يُقرأ مجالُ التطبيق لا النظام"),
            ("!error ? true : error.code === 1 ? false : undefined", "الغيابُ خروجٌ بـ1، وما عداه تعذّر"),
            ("get: (key, type) => systemPreferences.getUserDefault(key, type),", "القراءةُ بنوع المفتاح"),
            ("typeof value === 'string' ? systemPreferences.setUserDefault(key, 'string', value) : systemPreferences.setUserDefault(key, 'array', value),",
             "النصُّ نصًّا والقائمةُ قائمة"),
            ("if (e.affectsConfiguration(SETTING)) {\n\t\t\tupdate();", "يُطبَّق مع التغيير، قبل إعادة التشغيل")):
        assert must in main, f"mihrabMacLanguageMain.ts: {why} — غاب {must!r}"


@check("إعدادُ لغة التطبيق على ماك: وصفُه وعنوانُه بالعربيّة [T313]", subject="build/patch_mac_app_language.py",
       reads=["build/mihrab_ar_supplement.json", "patches/core/mihrabSettingsLexicon.ts"])
def _mac_language_arabic():
    p = _load("_l0_mac_language_text", "build", "patch_mac_app_language.py")
    got = json.loads(_read(os.path.join(ROOT, "build", "mihrab_ar_supplement.json"))).get(p.TEXT)
    assert got == p.TEXT_AR, f"وصفُ الإعداد في mihrab_ar_supplement.json: {got!r} — يظهر بالإنجليزيّة أو بنصٍّ قديم"
    assert re.search(r"^\t'native right to left': '[؀-ۿ][^']*',$", _read(os.path.join(ROOT, "patches", "core", "mihrabSettingsLexicon.ts")), re.M), (
        "عنوانُ الإعداد «native right to left» بلا ترجمةٍ في mihrabSettingsLexicon.ts")


# ما يخرجه المُصغِّر: التسجيلُ في العمليّة الرئيسة، والإعدادُ في المنضدة.
_MAIN = 'q="AppleLanguages",z="MihrabAppliedLanguages",y="NSForceRightToLeftWritingDirection";this._register(R(this.b.isBuilt?this.p.darwinBundleIdentifier:void 0,this.c,this.l))'
_DESK = '"window.nativeRightToLeft":{type:"boolean",default:!0,scope:1};A=["window.nativeTabs","window.nativeRightToLeft"];o(D&&this.n.handleChange(this.c.getValue("window.nativeRightToLeft")))'


@check("مِجَسُّ L2 للغة التطبيق على ماك يعضّ على حزمٍ وهميّة [T313]",
       subject="build/patch_mac_app_language.py", reads=["tests/bundle/check_injected.py"])
def _mac_language_l2_selftest():
    inj = _load("_mihrab_check_injected_t313", "tests", "bundle", "check_injected.py")
    assert not inj.mac_language_wrong(_MAIN, _DESK), f"العيّنةُ السليمة مرفوضة: {inj.mac_language_wrong(_MAIN, _DESK)}"
    assert not inj.mac_language_wrong(_MAIN.replace('"', "`"), _DESK.replace('"', "`")), "الاقتباسُ المائل مرفوض"
    assert len(inj.mac_language_wrong("", "")) == len(inj._MAC_LANGUAGE), "حزمةٌ بلا الرقعة لا يرفضها كلُّ شاهد"
    for name, main, desk in (
            ("بلا علامةِ ما كتبناه", _MAIN.replace("MihrabAppliedLanguages", "x"), _DESK),
            ("بلا استدعاءٍ عند الإقلاع", _MAIN.replace("this._register(R(", "("), _DESK),
            ("مطفأٌ افتراضًا", _MAIN, _DESK.replace("default:!0", "default:!1")),
            ("بلا طلبِ إعادة التشغيل", _MAIN, _DESK.replace(".handleChange(this.c.getValue(", "((("))):
        assert inj.mac_language_wrong(main, desk), f"المِجَسُّ يقبل خطأً: {name}"
    assert "    wrong = mac_language_wrong(_readtext(MAIN_JS), _readtext(JS))\n" in _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), "فحصُ الحزمة لا يستدعي mac_language_wrong"
