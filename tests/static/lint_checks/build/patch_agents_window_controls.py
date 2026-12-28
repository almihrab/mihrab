# -*- coding: utf-8 -*-
"""فحصُ `build/patch_agents_window_controls.py` [GLS-01 · T289]: مكانُ أزرار النظام في نافذة الوكلاء — الشيفرةُ المرقَّعة
تُشغَّل بحالاتها: ماك بنظامٍ عربيٍّ وغيرِ عربيّ، وويندوز ولينكس بأزرار النظام وبأزرار محراب، والويبُ كالمنبع.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد. تشغيلُه وحدَه:
‏`python tests/static/lint_patchers.py --module build.patch_agents_window_controls` (نحو ثانية)،
و`--where build/patch_agents_window_controls.py` يسرده.
"""
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._framework import M, ROOT, _read, check


_REL = "src/vs/sessions/browser/parts/titlebarPart.ts"

# ما يقوم عليه ‏`min(1, var(--zoom-factor, 1))` في المنبع: كلُّ جزءٍ مثبَّتٌ بعقدٍ [T289] في UPSTREAM_CONTRACTS.
_ZOOM_UPSTREAM = [
    (_REL, "< 1 || !this.hasZoomableElements;"),
    (_REL, "get hasZoomableElements(): boolean {\n\t\treturn true;"),
    (_REL, "setProperty('--zoom-factor',"),
    ("src/vs/workbench/browser/parts/titlebar/media/titlebarpart.css", ".counter-zoom {\n\tzoom: calc(1.0 / var(--zoom-factor));")]

# كلُّ حاويةٍ تُكتب «الصنفُ{العرض}»، فيُقاس مكانُها وعرضُها معًا.
_RUN = r"""
const [body, cases] = [process.argv[1], JSON.parse(process.argv[2])];
const f = new Function('isMacintosh', 'isNative', 'isWeb', 'isLinux', 'safeIntl', 'platformLocale', 'getWindowControlsStyle',
  'WindowControlsStyle', 'isWCOEnabled', '$', 'append', 'hasNativeTitlebar', 'isFullscreen', 'mainWindow', 'onDidChangeFullscreen', 'getWindowId', 'Parts', body);
const out = cases.map(c => {
  const el = cls => ({ cls, kids: [], style: {}, classList: { add(x) { this.o.cls += '.' + x; } } });
  const make = cls => { const e = el(cls); e.classList.o = e; return e; };
  const self = { getId: () => c.aux ? 'aux' : 'main', leftContent: make('L'), rightContent: make('R'), configurationService: {}, leftSpacerWidth: 0,
    _register() { } };
  // the real method throws when it is called detached from its locale
  const locale = c.api === 'getTextInfo' ? { getTextInfo() { if (this !== locale) { throw new TypeError('receiver'); } return { direction: c.dir }; } }
    : c.api === 'textInfo' ? { textInfo: { direction: c.dir } } : {};
  f.call(self, c.os === 'mac', !c.web, !!c.web, c.os === 'linux', { Locale: () => ({ value: locale }) }, 'x',
    () => c.style ?? 'native', { HIDDEN: 'hidden' }, () => !!c.overlay, make, (p, k) => { p.kids.push(k); return k; },
    () => false, () => false, {}, () => { }, () => 1, { TITLEBAR_PART: 'main' });
  const show = p => p.kids.map(k => k.cls.replace('div.window-controls-container', 'C') + '{' + (k.style.width ?? '') + '}').join(' ');
  return [show(self.leftContent), show(self.rightContent), !!self.windowControlsContainer];
});
console.log(JSON.stringify(out));
"""


@check("نافذةُ الوكلاء: مكانُ أزرار النظام في الجهة التي يرسمها فيها، على ماك بنظامٍ عربيّ وعلى ويندوز ولينكس، وما عداها كالمنبع [T289 · T621]",
       subject="build/patch_agents_window_controls.py", reads=["tests/apply/snapshot/src/vs/sessions/browser/parts/titlebarPart.ts", "patches/manifest.py"])
def _agents_window_controls_side():
    clean = os.path.join(ROOT, "tests", "apply", "snapshot", *_REL.split("/"))
    tmp = tempfile.mkdtemp(prefix="mihrab-agents-controls-")
    try:
        path = os.path.join(tmp, "titlebarPart.ts")
        shutil.copyfile(clean, path)
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_agents_window_controls.py"), path],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"مُرقِّعُ أزرار نافذة الوكلاء خرج {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}"
        src = _read(path).replace("\r\n", "\n")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    bad = [x for x in set(src.splitlines()) - set(_read(clean).splitlines()) if not x.isascii()]
    assert not bad, f"سطرٌ مُضافٌ غيرُ ASCII (يُسقط hygiene المنبع): {bad[0][:80]!r}"
    m = re.search(r"(\t\tif \(!hasNativeTitlebar\(.*?\n\t\t\}\n)\n\t\t// Left toolbar", src, re.S)
    assert m, "لم تُعثَر كتلةُ أزرار النافذة في titlebarPart.ts نافذةِ الوكلاء المرقَّع — تغيّر المنبع"
    body = re.sub(r" as \{.*\};\n", ";\n", re.sub(r"\(localeInfo as \{[^\n]*\}\)\.", "localeInfo.", m.group(1)))
    C = "C{}"
    right = "C.wco-enabled{calc((100vw - env(titlebar-area-width, calc(100vw - 138px)) - env(titlebar-area-x, 0px)) * min(1, var(--zoom-factor, 1)))}"
    left = "C.wco-enabled{calc(env(titlebar-area-x, 0px) * min(1, var(--zoom-factor, 1)))}"
    mac, win = {"os": "mac", "overlay": True}, {"os": "win"}
    cases = [  # (الوصف، الحالة، [‏.titlebar-left، ‏.titlebar-right، حاويةٌ محفوظة])
        ("ماك بنظامٍ عربيّ، Electron 43", {**mac, "api": "getTextInfo", "dir": "rtl"}, ["", "C{74px}", False]),
        ("ماك بنظامٍ عربيّ، نافذةٌ ثانويّة", {**mac, "api": "getTextInfo", "dir": "rtl", "aux": True}, ["", "C{78px}", False]),
        ("ماك بنظامٍ عربيّ، محرّكٌ بـtextInfo", {**mac, "api": "textInfo", "dir": "rtl"}, ["", "C{74px}", False]),
        ("ماك بنظامٍ غيرِ عربيّ", {**mac, "api": "getTextInfo", "dir": "ltr"}, ["C{70px}", "", False]),
        ("ماك ومحرّكٌ لا يعرف الجهة", mac, ["C{70px}", "", False]),
        ("ويندوز بأزرار النظام", {**win, "overlay": True}, [left, right, True]),
        ("ويندوز بأزرار محراب", {**win, "style": "custom"}, ["", C, True]),
        ("ويندوز بلا أزرار", {**win, "style": "hidden"}, ["", "", False]),
        ("لينكس بأزرار النظام", {"os": "linux", "overlay": True}, [left, right, True]),
        ("لينكس بأزرار محراب", {"os": "linux", "style": "custom"}, ["", C, True]),
        ("الويب على ماك", {"os": "mac", "web": True}, [C, C, True]),
    ]
    node = shutil.which("node")
    assert node, "node غيرُ موجود — الحارسُ يُشغِّل الشيفرةَ المرقَّعة ولا يكتفي بقراءتها"
    res = subprocess.run([node, "-e", _RUN, body, json.dumps([c for _d, c, _w in cases])],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert res.returncode == 0, f"تشغيلُ كتلة أزرار نافذة الوكلاء فشل: {res.stderr.strip()[:300]}"
    wrong = [f"{d}: {g} لا {w}" for (d, _c, w), g in zip(cases, json.loads(res.stdout)) if g != w]
    assert not wrong, "مكانُ أزرار النظام في نافذة الوكلاء: " + " · ".join(wrong[:3])
    pinned = [(rel, needle) for rel, needle, why in M.UPSTREAM_CONTRACTS if "[T289]" in why]
    missing = [part for rel, part in _ZOOM_UPSTREAM if not any(r == rel and part in n for r, n in pinned)]
    assert not missing, f"لا عقدَ [T289] في UPSTREAM_CONTRACTS على {missing} — لو غيّر المنبعُ معاكسةَ التصغير خالف الحجزُ أزرارَ النظام بلا إنذار"
    ids = [needle for rel, needle, why in M.UPSTREAM_CONTRACTS if rel == _REL and "[T611]" in why]
    missing = [part for part in ("Parts.TITLEBAR_PART, mainWindow", "auxiliaryTitle.${id}`") if not any(part in n for n in ids)]
    assert not missing, f"لا عقدَ [T611] في UPSTREAM_CONTRACTS على {missing} — لو وحّد المنبعُ المعرّفين ضاقت فسحةُ النافذة الثانويّة على ماك بلا إنذار"


# ما يخرجه المُصغِّر من الأسطر الثلاثة المرقَّعة، بالأسماء القصيرة وما يجاورها.
_MIN = ('let m=S.Locale(P).value;(m.getTextInfo?.()??m.textInfo)?.direction==="rtl"&&(k="right")}'
        'else D&&N?_(this.rightContent,E("div.window-controls-container")).style.width=this.getId()==="workbench.parts.titlebar"?"74px":"78px":'
        'q(this.c)!=="hidden"&&(this.windowControlsContainer=_(k==="left"?this.leftContent:this.rightContent,E("div.window-controls-container")),'
        'w()?(this.windowControlsContainer.classList.add("wco-enabled"),W?_(k==="left"?this.rightContent:this.leftContent,E("div.window-controls-container.wco-enabled")):'
        '(this.windowControlsContainer.style.width="calc((100vw - env(titlebar-area-width, calc(100vw - 138px)) - env(titlebar-area-x, 0px)) * min(1, var(--zoom-factor, 1)))",'
        '_(this.leftContent,E("div.window-controls-container.wco-enabled")).style.width="calc(env(titlebar-area-x, 0px) * min(1, var(--zoom-factor, 1)))")):0)')

# والمقطعُ نفسُه من حزمةٍ منشورةٍ بلا الرقعة (‏1.143.18259)، بأسماءٍ قصيرة.
_MIN_UPSTREAM = ('S.Locale(P).value.textInfo?.direction==="rtl"&&(k="right")}'
                 'else q(this.c)!=="hidden"&&(this.windowControlsContainer=_(k==="left"?this.leftContent:this.rightContent,E("div.window-controls-container")),'
                 'w()?(this.windowControlsContainer.classList.add("wco-enabled"),(W||L)&&_(k==="left"?this.rightContent:this.leftContent,E("div.window-controls-container.wco-enabled"))):0)')


@check("مِجَسُّ L2 لأزرار نافذة الوكلاء يعضّ على حزمٍ وهميّة (سليمة · منبعيّة · بلا كلّ جزء · جهةٌ مبدَّلة) [T289]",
       subject="build/patch_agents_window_controls.py", reads=["tests/bundle/check_injected.py"])
def _agents_controls_l2_selftest():
    spec = importlib.util.spec_from_file_location("_mihrab_check_injected_t289", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    inj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inj)
    assert not inj.agents_controls_wrong(_MIN), f"العيّنةُ السليمة مرفوضة: {inj.agents_controls_wrong(_MIN)}"
    assert not inj.agents_controls_wrong(_MIN.replace('"', "`")), "الاقتباسُ المائل مرفوض"
    n, table = len(inj.agents_controls_wrong(_MIN_UPSTREAM)), len(inj._AGENTS_CONTROLS)
    assert n == table, f"مقطعُ المنبع غيرُ المرقَّع: رفضته {n} من {table} شواهد"
    bad = {
        "بلا getTextInfo": ("m.getTextInfo?.()??", ""),
        "عرضُ المنبع على ماك": ('"74px"', '"70px"'),
        "النافذةُ الثانويّة بعرض الرئيسة": (':"78px"', ':"74px"'),
        "العرضان متبادلان": ('"74px":"78px"', '"78px":"74px"'),
        "عرضُ ماك مشروطٌ بالإصدار": ('this.getId()==="workbench.parts.titlebar"?', 'T?'),
        "حاويةُ ماك يسارًا": ('_(this.rightContent,E("div.window-controls-container")).style', '_(this.leftContent,E("div.window-controls-container")).style'),
        "يسارُ ويندوز بلا حجز": ('.style.width="calc(env(titlebar-area-x, 0px) * min(1, var(--zoom-factor, 1)))"', ""),
        "يسارُ ويندوز بلا معاكسة التصغير": ('"calc(env(titlebar-area-x, 0px) * min(1, var(--zoom-factor, 1)))"', '"env(titlebar-area-x, 0px)"'),
        "يمينُ ويندوز بلا معاكسة التصغير": ('"calc((100vw - env(titlebar-area-width, calc(100vw - 138px)) - env(titlebar-area-x, 0px)) * min(1, var(--zoom-factor, 1)))"', '"calc(100vw - env(titlebar-area-width, calc(100vw - 138px)) - env(titlebar-area-x, 0px))"'),
        "حجزُ ويندوز في اليمين": ('_(this.leftContent,E("div.window-controls-container.wco-enabled")).style', '_(this.rightContent,E("div.window-controls-container.wco-enabled")).style'),
        "يمينُ ويندوز بعرض المنبع": ('this.windowControlsContainer.style.width="calc(', 'this.x.style.width="calc('),
    }
    for name, (old, new) in bad.items():
        assert _MIN.count(old) == 1, f"عيّنةُ «{name}»: الوسمُ وقع {_MIN.count(old)} مرّة"
        assert inj.agents_controls_wrong(_MIN.replace(old, new)), f"المِجَسُّ يقبل خطأً: {name}"
    src = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    assert "    wrong = agents_controls_wrong(_readtext(SESSIONS_BUNDLE))\n" in src, "فحصُ الحزمة لا يستدعي agents_controls_wrong"
