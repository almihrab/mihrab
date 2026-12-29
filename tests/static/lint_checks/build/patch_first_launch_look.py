# -*- coding: utf-8 -*-
"""فحصُ `build/patch_first_launch_look.py` [T187 · T756 · T849 · T915]: ألوانُ أوّل تشغيلٍ هي ألوانُ ملفَّي السمتين، وتخطيطُه افتراضاتُ القشرة، والملفّاتُ الأربعةُ تُرقَّع معًا أو لا
يُرقَّع منها شيء. وسلوكُ العمليّة الرئيسيّة يقيسه ‏`tests/apply/theme_main_service.test.mjs`.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_first_launch_look` (نحو ثانيتين).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._patchers import _diff_lines, _patcher_module
from lint_checks._framework import ROOT, _read, check

_MAIN = "src/vs/platform/theme/electron-main/themeMainServiceImpl.ts"
_DEFAULTS = "src/vs/workbench/services/themes/common/workbenchThemeService.ts"
_SERVICE = "src/vs/workbench/services/themes/browser/workbenchThemeService.ts"
_CONFIGURATION = "src/vs/workbench/services/configuration/browser/configuration.ts"
_FILES = (_MAIN, _DEFAULTS, _SERVICE, _CONFIGURATION)
_SNAP = os.path.join(ROOT, "tests", "apply", "snapshot")


def _run(root):
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_first_launch_look.py"), root],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stderr or r.stdout).strip()


def _tree(root, change=lambda rel, text: text):
    for rel in _FILES:
        dst = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "w", encoding="utf-8", newline="") as f:
            f.write(change(rel, _read(os.path.join(_SNAP, *rel.split("/")))))


def _texts(root):
    return {rel: _read(os.path.join(root, *rel.split("/"))) for rel in _FILES}


def _theme(kind):
    with open(os.path.join(ROOT, "extensions", "mihrab-themes", "themes", f"mihrab-{kind}-color-theme.json"), encoding="utf-8") as f:
        return json.load(f)["colors"]


def _table(text, name):
    m = re.search(r"\nexport const " + name + r" = \{\n(.*?)\};\n", text, re.S)
    return dict(re.findall(r"^\t'([^']+)': '([^']+)',$", m.group(1), re.M)) if m else None


def _first_defaults(ts):
    """ما تقرؤه الواجهةُ من ذاكرة الافتراضات قبل الامتدادات، لأربع أحوال: لا ذاكرة، وملفٌّ شخصيٌّ جديد، ومعطوبة، ومحفوظة."""
    seed = re.search(r"const MIHRAB_FIRST_DEFAULTS: IStringDictionary<unknown> = (\{\n.*?\n\});\n", ts, re.S)
    body = re.search(r"Promise = \(async \(\) => \{\n(.*?)\n\t\t\t\}\)\(\);", ts, re.S)
    assert seed and body, "لا جدولَ افتراضاتٍ أولى أو لا دالّةَ تهيئة"
    js = ("const isObject=x=>typeof x==='object'&&x!==null&&!Array.isArray(x),isEmptyObject=x=>isObject(x)&&!Object.keys(x).length;"
          "const MIHRAB_FIRST_DEFAULTS=" + seed.group(1) + ";const DefaultConfiguration={DEFAULT_OVERRIDES_CACHE_EXISTS_KEY:'k'};const out={};"
          "(async()=>{for(const [n,flag,content] of [['empty',null],['fresh','yes',undefined],['broken','yes','{'],['cached','yes','{\"a.b\":1}']]){"
          "const localStorage={getItem:()=>flag};const o={cachedConfigurationDefaultsOverrides:{},configurationCache:{read:async()=>content}};"
          "await (async function(){" + body.group(1) + "}).call(o);out[n]=o.cachedConfigurationDefaultsOverrides;}console.log(JSON.stringify(out));})()")
    r = subprocess.run(["node", "-e", js], capture_output=True, text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, f"تعذّر تشغيلُ تهيئة الافتراضات: {r.stderr[-300:]}"
    return json.loads(r.stdout)


@check("أوّلُ تشغيل: لونُ النافذة وألوانُ الواجهة قبل السمة هي ألوانُ ملفَّي سمتَي محراب، والمتصفّحُ على حاله، والتخطيطُ تخطيطُ القشرة [T187 · T756 · T849 · T915]",
       subject="build/patch_first_launch_look.py",
       reads=["tests/apply/snapshot/" + r for r in _FILES] + ["extensions/mihrab-themes/package.json", "extensions/mihrab-shell/package.json"]
       + [f"extensions/mihrab-themes/themes/mihrab-{k}-color-theme.json" for k in ("dark", "light")])
def _first_launch_output():
    tmp = tempfile.mkdtemp(prefix="mihrab-first-")
    try:
        _tree(tmp)
        before = _texts(tmp)
        rc, msg = _run(tmp)
        assert rc == 0, f"المُرقِّعُ خرج {rc}: {msg[:200]}"
        after = _texts(tmp)
        dark, light = _theme("dark"), _theme("light")
        for name, want in (("MIHRAB_DARK_INITIAL_COLORS", dark), ("MIHRAB_LIGHT_INITIAL_COLORS", light)):
            assert _table(after[_DEFAULTS], name) == want, f"{name} ليست ألوانَ ملفّ السمة"
        for name, want in (("LIGHT", light), ("DARK", dark)):
            assert f"const DEFAULT_BG_{name} = '{want['editor.background']}';" in after[_MAIN], f"DEFAULT_BG_{name} ليس خلفيّةَ محرّر سمة محراب"
        labels = {t["path"].split("mihrab-")[1].split("-")[0]: t["label"]
                  for t in json.loads(_read(os.path.join(ROOT, "extensions", "mihrab-themes", "package.json")))["contributes"]["themes"]}
        for kind in ("dark", "light"):
            m = re.search(r"export const MIHRAB_THEME_" + kind.upper() + r" = '([^']*)';", after[_DEFAULTS])
            assert m and json.loads('"' + m.group(1) + '"') == labels[kind], f"اسمُ السمة {kind} في الواجهة ليس اسمَها في الامتداد"
        for want in ("const mihrabLight = !isWeb && colorThemeSetting === MIHRAB_THEME_LIGHT;",
                     "const mihrabDark = !isWeb && (colorThemeSetting === MIHRAB_THEME_DARK || colorThemeSetting === ThemeSettingDefaults.COLOR_THEME_DARK);",
                     "const mihrabOtherLight = !isWeb && !this.settings.getPreferredColorScheme() && /\\bLight\\b/.test(colorThemeSetting);",
                     "MIHRAB_DARK_INITIAL_COLORS : mihrabOtherLight || colorThemeSetting === ThemeSettingDefaults.COLOR_THEME_LIGHT ?",
                     "?? (isWeb || mihrabLight || mihrabOtherLight ? ColorScheme.LIGHT : ColorScheme.DARK);"):
            assert after[_SERVICE].count(want) == 1, f"في خدمة السمات غاب: {want[:70]}"
        # ‏[T915] صنفُ السمة من أوّل لحظة: الأصنافُ نفسُها التي تقيس بها رقعةُ الفجوة، وكلٌّ مع نوعه.
        dark_cls, light_cls = _patcher_module("build/patch_floating_gap.py", "_patch_floating_gap").theme_classes()
        want = (f"mihrabLight && colorScheme === ColorScheme.LIGHT ? '{light_cls}' : mihrabDark && colorScheme === ColorScheme.DARK ? '{dark_cls}' : undefined;")
        assert after[_SERVICE].count(want) == 1, f"السمةُ الأولى بلا صنفِها على القشرة، فتتحرّك الألواحُ حين تصل السمة [T915]: {want}"
        assert after[_SERVICE].count("themeData = mihrabClass ? ColorThemeData.createUnloadedTheme(`${colorScheme === ColorScheme.LIGHT ? ThemeTypeSelector.VS : ThemeTypeSelector.VS_DARK} ${mihrabClass}`, defaultColorMap)") == 1, \
            "صنفُ السمة محسوبٌ ولا تُنشأ به السمةُ الأولى [T915]"
        # ‏[T849] الجدولُ يُشغَّل بـnode لا يُقرأ نصًّا: دالّةُ التهيئة كما رُقِّعت، بذاكرةٍ فارغةٍ وبمحفوظةٍ وبمعطوبة.
        with open(os.path.join(ROOT, "extensions", "mihrab-shell", "package.json"), encoding="utf-8") as f:
            shell = json.load(f)["contributes"]["configurationDefaults"]
        want = {k: v for k, v in shell.items() if k.startswith("workbench.")}
        assert want.get("workbench.sideBar.location") == "right", "افتراضُ الشريط الجانبيّ في القشرة ليس يمينًا"
        # بالاسم: افتراضٌ جديدٌ في القشرة يبدأ بـworkbench يُملأ به أوّلُ تشغيلٍ أيضًا، فليُقرَّر لا ليقع.
        assert sorted(want) == ["workbench.experimental.modernUI", "workbench.experimental.modernUIEditorTabStyle", "workbench.sideBar.location"], \
            f"تغيّرت افتراضاتُ workbench في mihrab-shell، وأوّلُ تشغيلٍ يُملأ بها قبل الامتدادات: {sorted(want)}. إن قُصد ذلك فأضِفها هنا"
        got = _first_defaults(after[_CONFIGURATION])
        assert got["empty"] == got["broken"] == got["fresh"] == want, f"بلا ذاكرةٍ محفوظة ليست افتراضاتُ التخطيط افتراضاتِ القشرة: {got}"
        assert got["cached"] == {"a.b": 1}, f"ذاكرةٌ محفوظةٌ غُيّرت: {got['cached']}"
        for rel in _FILES:
            bad = [a.strip()[:60] for a in _diff_lines(before[rel], after[rel])[1] if not a.isascii()]
            assert not bad, f"محارفُ خارج ASCII في سطورٍ تدخل {rel}: {bad[:2]}"
        rc, msg = _run(tmp)
        assert rc == 0 and _texts(tmp) == after, f"التشغيلُ الثاني غيّر الشجرةَ أو فشل ({rc}): {msg[:200]}"
        _tree(tmp, lambda rel, t: t.replace("\n", "\r\n"))
        rc, msg = _run(tmp)
        got = _texts(tmp)
        assert rc == 0 and all(t.count("\n") == t.count("\r\n") and t.replace("\r\n", "\n") == after[r] for r, t in got.items()), \
            f"المخرَجُ على شجرة CRLF ليس الفرقَ نفسَه بنهاياتها ({rc}): {msg[:200]}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("أوّلُ تشغيل: مرساةٌ مكرَّرةٌ أو غائبةٌ في أيّ الملفّات تُفشِل المُرقِّعَ وكلُّها كما هي [T187 · T756]",
       subject="build/patch_first_launch_look.py", reads=["tests/apply/snapshot/" + r for r in _FILES])
def _first_launch_all_or_nothing():
    plan = _patcher_module("build/patch_first_launch_look.py", "_patch_first_launch_look").edits()
    assert tuple(plan) == _FILES, f"المُرقِّعُ يمسّ {sorted(plan)} لا الملفّات الأربعة"
    tmp = tempfile.mkdtemp(prefix="mihrab-first-")
    try:
        for rel, pairs in plan.items():
            for old, _new in pairs:
                for label, change in (("مكرَّرة", lambda t: t + old), ("غائبة", lambda t: t.replace(old, ""))):
                    _tree(tmp, lambda r, t: change(t) if r == rel else t)
                    before = _texts(tmp)
                    rc, msg = _run(tmp)
                    assert rc == 1 and rel in msg, f"المُرقِّعُ مرّ والمرساةُ «{old.strip()[:50]}» {label} ({rc}): {msg[:200]}"
                    assert _texts(tmp) == before, f"كُتب ملفٌّ والمرساةُ «{old.strip()[:50]}» {label}: نصفُ رقعةٍ لا يُبنى"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
