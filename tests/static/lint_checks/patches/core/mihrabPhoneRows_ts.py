# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabPhoneRows.ts` [PHN-01 · T401]: جوابُ الإقلاع لصفوف الهاتف، بقراءة نصّه: لا متصفّحَ في L0.
والقرارُ نفسُه (‏once و‏rowSize في mihrabPhone.ts) يقيسه `tests/apply/phone_mode.test.mjs`؛ وهنا ما يعطيه إيّاه الملفّ: القياسُ
من الجهاز والشاشة مرّةً واحدة، وأنّ الارتفاعَ من ذلك الجواب. ويستورده المستكشفُ والواجهةُ الحديثة في نسخة سطح المكتب كذلك،
فخطأٌ هنا يجعل صفوفَ الحاسوب 44 أو صفوفَ الهاتف 22 والاختباراتُ خضراء.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabPhoneRows_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("صفوفُ الهاتف: جوابُ الإقلاع من الجهاز والشاشة مرّةً واحدة، والارتفاعُ منه [T401]",
       subject="patches/core/mihrabPhoneRows.ts", reads=[])
def _phone_rows_startup():
    flat = re.sub(r"\s+", " ", re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneRows.ts")), flags=re.S)))
    assert "export const phoneAtStartup = once(() => isPhone(isMobile, mainWindow.screen));" in flat, (
        "جوابُ الإقلاع ليس قياسَ الجهاز والشاشة مرّةً واحدة: صفوفُ الحاسوب 44، أو صفوفُ الهاتف 22، أو يتبع القياسَ بعد الرسم [T401]")
    assert "export function phoneRowSize(upstream: number): number { return rowSize(phoneAtStartup(), upstream); }" in flat, (
        "ارتفاعُ الصفّ والرأس ليس من جواب الإقلاع: يختلف المستكشفُ عن ورقته، أو تتغيّر صفوفُ الحاسوب [T401]")
