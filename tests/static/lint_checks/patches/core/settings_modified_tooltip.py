# -*- coding: utf-8 -*-
"""فحصُ رقعة النواة `patches/core/069-settings-modified-tooltip.patch` [T911]: تلميحُ عنوان الإعداد المعدَّل مترجَم.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.settings_modified_tooltip`.
"""
import json
import os

from lint_checks._framework import M, ROOT, _read, check

_REL = "patches/core/069-settings-modified-tooltip.patch"


@check("الرقعةُ 069 تأخذ كلمةَ «معدَّل» في التلميح من الترجمة، بمفتاحٍ يترجمه المنبعُ أصلًا [T911]", subject=_REL, reads=["patches/manifest.py", "extensions/language-pack-ar/translations/main.i18n.json"])
def _settings_modified_tooltip():
    assert ("diff", _REL, None) in M.APPLY_STEPS, f"{_REL} ليست في APPLY_STEPS — لا تُطبَّق في البناء"
    flat = " ".join(l[1:].strip() for l in _read(os.path.join(ROOT, _REL)).splitlines() if l.startswith("+") and not l.startswith("+++"))
    pack = json.loads(_read(os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json")))["contents"]
    assert "settings.Modified" in pack["vs/workbench/contrib/preferences/browser/settingsTree"], "لا ترجمةَ لـsettings.Modified في حزمة العربيّة"
    assert "localize('settings.Modified', 'Modified.')" in flat, f"{_REL} بلا المفتاح المترجَم، فيبقى التلميحُ بالإنجليزيّة"
    # النصُّ جملةٌ لقارئ الشاشة، والتلميحُ فقرةٌ من اليسار، فتظهر نقطتُه قبل الكلمة العربيّة.
    assert "localize('settings.Modified', 'Modified.').replace(/\\.$/, '')" in flat, f"{_REL} تُبقي نقطةَ الجملة، فتظهر في التلميح قبل الكلمة"
