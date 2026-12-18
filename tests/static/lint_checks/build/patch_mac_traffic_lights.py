# -*- coding: utf-8 -*-
"""فحصُ `build/patch_mac_traffic_lights.py` [MAC-01]: مكانُ إشارات المرور في شريط العنوان على ماك — الشيفرةُ
المرقَّعة تُشغَّل بحالاتها: حاويةٌ في الجهة التي يرسم فيها النظامُ إشاراتِه، بنظامٍ عربيٍّ وغيرِ عربيّ، وسائرُ المنصّات
كالمنبع.

منقولٌ من mac_lights.py كما هو [TST-04] (وحُذفت تلك الوحدة، إذ لم يبقَ فيها فحص؛ وحارسُ قواعد شريط ماك في ورقة
الاتّجاه في patches/mihrab_rtl_css.py). يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_mac_traffic_lights` (ثانية)،
و`--where build/patch_mac_traffic_lights.py` يسرده.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._framework import ROOT, _read, check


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
