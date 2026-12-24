# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabPhoneMode.ts` [PHN-01 · T391]: وصلُ وضع الهاتف بالمنضدة، بقراءة نصّه: لا متصفّحَ في L0.
والقرارُ والافتراضاتُ في ‏mihrabPhone.ts، يشغّلهما `tests/apply/phone_mode.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabPhoneMode_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("وضعُ الهاتف: يقيس الشاشةَ لا النافذة، ويعيد القياسَ مع كلّ تخطيط، ولا يسجّل شيئًا على الحاسوب، واسمُه ما يبحث عنه L2 [T391]",
       subject="patches/core/mihrabPhoneMode.ts", reads=["tests/bundle/check_injected.py"])
def _phone_mode_wiring():
    src = _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneMode.ts"))
    code = re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S))
    flat = re.sub(r"\s+", " ", code)
    calls = re.findall(r"isPhone\(([^()]*)\)", flat)
    assert calls == ["isMobile, mainWindow.screen"] * 2, f"القياسُ ليس من الشاشة في الموضعين: {calls}"
    for what, needle in (
        ("لا يتبع التخطيط", "layoutService.onDidLayoutMainContainer(() => this.set(isPhone("),
        ("لا يبقى آخرَ السجلّ بعد تسجيل إضافة", "if (e.defaultsOverrides) { this.defaults.keepLast(); }"),
        ("يسجّل مستمعين على الحاسوب", "if (!isMobile) { return; } this._register("),
        ("لا يُسجَّل في الإقلاع", "registerWorkbenchContribution2(MihrabPhoneMode.ID, MihrabPhoneMode, WorkbenchPhase.BlockStartup);"),
        ("مفتاحُه صحيحٌ قبل القياس", "new RawContextKey<boolean>(PHONE_CONTEXT, false, true)"),
        ("لا يضع الصنف", "this.layoutService.mainContainer.classList.toggle(PHONE_CLASS, phone);"),
        ("لا يضع مفتاحَ السياق", "this.context.set(phone);"),
        ("لا يضع الافتراضات", "this.defaults.set(phone);"),
    ):
        assert needle in flat, f"وضعُ الهاتف {what}"
    assert "this.set(false)" not in flat and "dispose()" not in flat, "وضعُ الهاتف يُنزَع عند التخلّص: تقفز الصفحةُ قبل كلّ إعادة تحميل"
    ident = re.search(r"static readonly ID = '([^']+)'", code).group(1)
    l2 = re.search(r"^_PHONE_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"
