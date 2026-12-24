# -*- coding: utf-8 -*-
"""فحصُ رقعة النواة `patches/core/034-terminal-unavailable-in-web.patch` [T343]: شرطُ عرض الطرفيّة لا يقرأ مفتاحًا تضبطه
خدمةُ الطرفيّة في مُنشئها. مِجَسُّ L2 يقيس الشرطَ في الحزمة بعد بناءٍ كامل، وهذا يقيسه في الرقعة قبل البناء.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.terminal_unavailable_in_web`.
"""
import os
import re

from lint_checks._framework import M, ROOT, _read, check

_REL = "patches/core/034-terminal-unavailable-in-web.patch"
_VIEW = "src/vs/workbench/contrib/terminal/browser/terminal.contribution.ts"
_WHEN = "when: ContextKeyExpr.or(IsWebContext.negate(), RemoteNameContext, TerminalContextKeys.webExtensionContributedProfile),"


@check("شرطُ عرض الطرفيّة في الرقعة 034: سطحُ مكتبٍ أو خادمٌ متّصل أو ملفُّ طرفيّةٍ من إضافة، لا processSupported [T343]",
       subject=_REL, reads=["patches/manifest.py"])
def _terminal_view_when():
    assert ("diff", _REL, None) in M.APPLY_STEPS, f"{_REL} ليست في APPLY_STEPS — لا تُطبَّق في البناء"
    parts = re.split(r"^diff --git ", _read(os.path.join(ROOT, _REL)), flags=re.M)[1:]
    view = [p for p in parts if p.startswith(f"a/{_VIEW} ")]
    assert len(view) == 1, f"{_REL} لا ترقّع {_VIEW} مرّةً واحدة"
    whens = [l[1:].strip() for l in view[0].splitlines() if re.match(r"\+\s*when:", l)]
    assert whens == [_WHEN], (f"شرطُ عرض الطرفيّة في الرقعة {whens} لا [{_WHEN!r}] — و`processSupported` تضبطه TerminalService "
                              f"في مُنشئها، فلا تعود الطرفيّةُ بعد إعادة التشغيل أو التحميل")
