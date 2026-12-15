# -*- coding: utf-8 -*-
"""L0-ماك: مكانُ إشارات المرور في شريط العنوان على ماك [MAC-01] — الشيفرةُ تُشغَّل بحالاتها، والأنماطُ بقيمها.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._css import _css_decls, _css_rules_in_context, _split_selector_list, _strip_css_comments
from lint_checks.core import ROOT, _read, check

_REL = "src/vs/workbench/browser/parts/titlebar/titlebarPart.ts"

_RUN = r"""
const [body, cases] = [process.argv[1], JSON.parse(process.argv[2])];
const f = new Function('isMacintosh', 'isNative', 'isWeb', 'isLinux', 'safeIntl', 'platformLocale', 'getWindowControlsStyle',
  'WindowControlsStyle', 'isWCOEnabled', '$', 'append', 'prepend', body);
const out = cases.map(c => {
  const el = cls => ({ cls, kids: [], classList: { add() { } } });
  const self = { leftContent: el('L'), rightContent: el('R'), configurationService: {} };
  self.leftContent.kids.push('first'); self.rightContent.kids.push('first');
  // the real method throws when it is called detached from its locale
  const locale = c.api === 'getTextInfo' ? { getTextInfo() { if (this !== locale) { throw new TypeError('receiver'); } return { direction: c.dir }; } }
    : c.api === 'textInfo' ? { textInfo: { direction: c.dir } } : {};
  f.call(self, c.os === 'mac', !c.web, !!c.web, c.os === 'linux', { Locale: () => ({ value: locale }) }, 'x',
    () => 'custom', { HIDDEN: 'hidden' }, () => false, s => s, (p, k) => { p.kids.push(k); return el(k); },
    (p, k) => { p.kids.unshift(k); return el(k); });
  return [self.leftContent.kids.join(), self.rightContent.kids.join(), !!self.windowControlsContainer];
});
console.log(JSON.stringify(out));
"""


@check("شريطُ العنوان على ماك: حاويةٌ في الجهة التي يرسم فيها النظامُ إشاراتِه، بنظامٍ عربيٍّ وغيرِ عربيّ، وسائرُ المنصّات كالمنبع",
       subject="build/patch_mac_traffic_lights.py", reads=["tests/apply/snapshot/src/vs/workbench/browser/parts/titlebar/titlebarPart.ts"])
def _mac_traffic_lights_side():
    tmp = tempfile.mkdtemp(prefix="mihrab-mac-lights-")
    try:
        path = os.path.join(tmp, "titlebarPart.ts")
        shutil.copyfile(os.path.join(ROOT, "tests", "apply", "snapshot", *_REL.split("/")), path)
        r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_mac_traffic_lights.py"), path],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"مُرقِّعُ إشارات المرور خرج {r.returncode}: {(r.stderr or r.stdout).strip()[:300]}"
        src = _read(path).replace("\r\n", "\n")
        added = set(src.splitlines()) - set(_read(os.path.join(ROOT, "tests", "apply", "snapshot", *_REL.split("/"))).splitlines())
        bad = [x for x in added if not x.isascii()]
        assert not bad, f"سطرٌ مُضافٌ غيرُ ASCII (يُسقط hygiene المنبع): {bad[0][:80]!r}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    m = re.search(r"(\t\t\tlet primaryWindowControlsLocation = .*?\n\t\t\t\}\n)\t\t\}\n\n\t\t// Context menu over title bar", src, re.S)
    assert m, "لم تُعثَر كتلةُ أزرار النافذة في titlebarPart.ts المرقَّع — تغيّر المنبع"
    body = re.sub(r" as \{[^}]*\}", "", m.group(1))
    M, F = "div.window-controls-container", "first"
    mac = {"os": "mac"}
    cases = [  # (الوصف، الحالة، [محتوى ‏.titlebar-left، محتوى ‏.titlebar-right، حاويةٌ محفوظة])
        ("نظامٌ غيرُ عربيّ، Electron 43", {**mac, "api": "getTextInfo", "dir": "ltr"}, [F, F + "," + M, False]),
        ("نظامٌ عربيّ، Electron 43", {**mac, "api": "getTextInfo", "dir": "rtl"}, [M + "," + F, F, False]),
        ("نظامٌ عربيّ، محرّكٌ بـtextInfo", {**mac, "api": "textInfo", "dir": "rtl"}, [M + "," + F, F, False]),
        ("محرّكٌ لا يعرف الجهة", mac, [F, F + "," + M, False]),
        ("ويندوز", {"os": "win"}, [F, F + "," + M, True]),
        ("لينكس", {"os": "linux"}, [F, F + "," + M, True]),
        ("الويب على ماك", {**mac, "web": True}, [F + "," + M, F + "," + M, True]),
    ]
    node = shutil.which("node")
    assert node, "node غيرُ موجود — الحارسُ يُشغِّل الشيفرةَ المرقَّعة ولا يكتفي بقراءتها"
    res = subprocess.run([node, "-e", _RUN, body, json.dumps([c for _d, c, _w in cases])],
                         capture_output=True, text=True, encoding="utf-8", errors="replace")
    assert res.returncode == 0, f"تشغيلُ كتلة أزرار النافذة فشل: {res.stderr.strip()[:300]}"
    wrong = [f"{d}: {g} لا {w}" for (d, _c, w), g in zip(cases, json.loads(res.stdout)) if g != w]
    assert not wrong, "مكانُ إشارات المرور: " + " · ".join(wrong[:3])


@check("ورقةُ الاتّجاه على ماك: شريطُ الأدوات داخل النافذة بعد إشارات المرور، والحبّةُ تنقلب حين تكون يمينًا",
       subject="patches/mihrab-rtl.css", reads=["patches/mihrab-glass.css"])
def _mac_traffic_lights_css():
    flat = lambda x: " ".join(x.split())
    bar = " .part.titlebar > .titlebar-container"
    # ‏`html[dir]` لا اتّجاهُ المنضدة: النافذةُ المساعدة لا تحمله (مراجعةُ الشيفرة).
    plain = 'html[dir="rtl"] .monaco-workbench.mac:not(.web)' + bar + " > .titlebar-right > "
    glass = ('html[dir="rtl"] .monaco-workbench[dir="rtl"].mac:not(.web)@.floating-panels.modern-ui-frosted-glass'
             ":not(.modern-ui-compact) .part.titlebar.mihrab-titlebar-card > .titlebar-container")
    card, shown = glass.replace("@", ""), glass.replace("@", ":not(.fullscreen)") + ":has(> .titlebar-left > .window-controls-container)"
    gap = "var(--modern-ui-floating-card-{}) * var(--mihrab-titlebar-unit, 1)"
    want = {}
    for c in (".action-toolbar-container", ".update-toolbar-container"):
        want[plain + c] = {"right": "auto", "left": "8px"}
        want[card + " > .titlebar-right > " + c] = {"left": "0"}
    want[plain + ".window-controls-container"] = {"margin-right": "6px"}
    want['html[dir="rtl"] .monaco-workbench.mac:not(.web)' + bar + " .window-controls-container"] = {"-webkit-app-region": "drag"}
    want[shown + "::before"] = {
        "left": "calc(" + gap.format("outer-margin") + ")",
        "right": "calc(var(--mihrab-titlebar-controls, 0px) + " + gap.format("margin") + ")"}
    want[shown + " > .titlebar-right"] = {
        "padding-left": "calc((var(--modern-ui-floating-card-margin) + 6px) * var(--mihrab-titlebar-unit, 1))"}
    got = {}
    css = _strip_css_comments(_read(os.path.join(ROOT, "patches", "mihrab-rtl.css")))
    for sel, decls, at in _css_rules_in_context(css):
        for part in map(flat, _split_selector_list(sel)):
            if ".mac" in part and re.search(r"\.titlebar|window-controls-container|-toolbar-container", part):
                assert not at, f"قاعدةُ شريط ماك داخل {at} لا في أعلى الورقة: «{part[-80:]}»"
                assert part not in got, f"قاعدةُ شريط ماك مكرَّرةٌ بمحدِّدها: «{part[-80:]}»"
                got[part] = {k: flat(v) for k, v in _css_decls(decls)}
    assert got == want, ("قواعدُ شريط ماك في ورقة الاتّجاه (القاعدة 50): "
                         f"زائدٌ {[(k[-80:], v) for k, v in got.items() if want.get(k) != v][:2]} · "
                         f"ناقصٌ {[(k[-80:], v) for k, v in want.items() if got.get(k) != v][:2]}")
    # الحاويةُ فارغةٌ على ماك وحدَه: قاعدةٌ تُخفيها أو تصفّر عرضَها (‏`:empty` مثلًا، ولو بلا ‏.mac) تعيد العطبَ نفسَه. والمستثنى
    # حاويةُ الأزرار المرسومة (‏`:has(> .window-icon…)` لا نفيُه) وقواعدُ ويندوز ولينكس.
    for name in ("mihrab-rtl.css", "mihrab-glass.css"):
        for sel, decls, _at in _css_rules_in_context(_strip_css_comments(_read(os.path.join(ROOT, "patches", name)))):
            for part in map(flat, _split_selector_list(sel)):
                last = re.split(r"[ >+~](?![^(]*\))", part)[-1]
                drawn = (re.search(r"(?<!:not\():has\(> \.window-icon", last)
                         or re.search(r"(?<!:not\()\.(windows|linux)\b", part))
                if ".window-controls-container" in last and "::" not in last and not drawn:
                    hides = [k for k, _v in _css_decls(decls) if re.search(r"^(min-|max-)?(width|inline-size)$|^display$|^zoom$", k)]
                    assert not hides, f"قاعدةُ شريط ماك: {name} تغيّر عرضَ حاوية الإشارات أو ظهورَها ({hides}): «{part[-80:]}»"
