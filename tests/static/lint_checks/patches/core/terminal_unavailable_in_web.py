# -*- coding: utf-8 -*-
"""فحصُ رقعة النواة `patches/core/034-terminal-unavailable-in-web.patch` [T343]: شرطُ عرض الطرفيّة لا يقرأ مفتاحًا تضبطه
خدمةُ الطرفيّة في مُنشئها، ويُظهر طرفيّةً تنشئها إضافة، والتقسيمُ
لا يظهر حيث لا عمليّة، وإغلاقُ آخر طرفيّةٍ لا يُعلَن قبل إخفاء اللوحة [T1164]، وطرفيّةُ الإضافة تأخذ التركيز [T1189]. مِجَسُّ L2 يقيس شرطَ العرض في الحزمة بعد بناءٍ كامل، وهذا يقيسه في الرقعة
قبل البناء.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.terminal_unavailable_in_web`.
"""
import os
import re

from lint_checks._framework import M, ROOT, _read, check

_REL = "patches/core/034-terminal-unavailable-in-web.patch"
_VIEW = "src/vs/workbench/contrib/terminal/browser/terminal.contribution.ts"
_WHEN = "when: ContextKeyExpr.or(IsWebContext.negate(), RemoteNameContext, TerminalContextKeys.webExtensionContributedProfile, TerminalContextKeys.groupCount),"
_MENUS = "src/vs/workbench/contrib/terminal/browser/terminalMenus.ts"
_GROUPS = "src/vs/workbench/contrib/terminal/browser/terminalGroupService.ts"
_GROUPS_SNAPSHOT = "tests/apply/snapshot/" + _GROUPS
_PANE = "src/vs/workbench/contrib/terminal/browser/terminalView.ts"
_CONNECTED = "this._terminalService.connectionState === TerminalConnectionState.Connected"
_FIRE = "this._onDidChangeGroups.fire();"
_CAN_START = "ContextKeyExpr.or(TerminalContextKeys.webExtensionContributedProfile, TerminalContextKeys.processSupported)"


def _hunk(path, anchor):
    """المقطعُ الوحيد في الرقعة لملفّ `path` الذي فيه السطرُ `anchor` من المنبع: (السطورُ المحذوفة، والمضافةُ بلا تعليقات)."""
    parts = [p for p in re.split(r"^diff --git ", _read(os.path.join(ROOT, _REL)), flags=re.M)[1:] if p.startswith(f"a/{path} ")]
    assert len(parts) == 1, f"{_REL} لا ترقّع {path} مرّةً واحدة"
    hunks = [h.splitlines()[1:] for h in re.split(r"^@@ ", parts[0], flags=re.M)[1:]]
    hunks = [h for h in hunks if anchor in [l[1:].strip() for l in h if l[:1] in " -"]]
    assert len(hunks) == 1, f"{_REL}: المتوقَّع مقطعٌ واحدٌ في {path} فيه «{anchor}»، ووُجد {len(hunks)} — ومقاطعُ التقسيم تحتاج من السياق ما يبلغ اسمَ الأمر (ستّةَ أسطرٍ قبل التبديل)"
    return [l[1:].strip() for l in hunks[0] if l.startswith("-")], " ".join(l[1:].strip() for l in hunks[0] if l.startswith("+") and not l[1:].strip().startswith("//"))


@check("شرطُ عرض الطرفيّة في الرقعة 034: سطحُ مكتبٍ أو خادمٌ متّصل أو ملفُّ طرفيّةٍ من إضافة أو طرفيّةٌ في اللوحة، لا processSupported [T343 · T1164]",
       subject=_REL, reads=["patches/manifest.py"])
def _terminal_view_when():
    assert ("diff", _REL, None) in M.APPLY_STEPS, f"{_REL} ليست في APPLY_STEPS — لا تُطبَّق في البناء"
    parts = re.split(r"^diff --git ", _read(os.path.join(ROOT, _REL)), flags=re.M)[1:]
    view = [p for p in parts if p.startswith(f"a/{_VIEW} ")]
    assert len(view) == 1, f"{_REL} لا ترقّع {_VIEW} مرّةً واحدة"
    whens = [l[1:].strip() for l in view[0].splitlines() if re.match(r"\+\s*when:", l)]
    assert whens == [_WHEN], (f"شرطُ عرض الطرفيّة في الرقعة {whens} لا [{_WHEN!r}] — و`processSupported` تضبطه TerminalService "
                              f"في مُنشئها، فلا تعود الطرفيّةُ بعد إعادة التشغيل أو التحميل")


@check("زرُّ التقسيم في رأس العرض وبندُه في قائمة الاسم لا يظهران حيث لا عمليّةَ تُطلَق: كلاهما يتخطّى شرطَ أمره، في الرقعة 034 [T1164]", subject=_REL)
def _terminal_split_when():
    # الحدّ: يبقى بلا هذا الشرط النقرُ مع Alt على الاسم في رأس العرض (terminalView.ts)، وما في قائمة الطرفيّات (terminalTabsList.ts): زرُّ
    # التقسيم، والنقرُ مع Alt، والنقرُ المزدوجُ في فراغها.
    for where, anchor, want in (
            ("زرّ التقسيم في رأس العرض", "id: TerminalCommandId.Split,",
             f"when: ContextKeyExpr.and( TerminalContextKeys.shouldShowViewInlineActions, {_CAN_START} )"),
            ("بند «تقسيم» في قائمة الاسم", "id: TerminalCommandId.SplitActiveTab,", f"order: 1, when: {_CAN_START}")):
        _, added = _hunk(_MENUS, anchor)
        assert added == want, f"شرطُ {where} في الرقعة «{added}» — وبلا processSupported يظهر في المتصفّح ولا يعطي إلّا رسالةَ خطأ"


@check("إغلاقُ آخر طرفيّةٍ يُعلَن في آخر الدالّة وحدَه، في الرقعة 034: قبله يغيب العرضُ وتبقى اللوحةُ مفتوحة [T1164]", subject=_REL,
       reads=[_GROUPS_SNAPSHOT])
def _terminal_last_group_order():
    removed, added = _hunk(_GROUPS, "this.groups.splice(index, 1);")
    # المحذوفُ يُقاس كذلك: إعلانٌ مبكّرٌ باقٍ قبل المشروط (تعارضُ ترقيةٍ حُلّ بإبقاء الطرفين) يعيد العطبَ والمضافُ سليم.
    assert removed == [_FIRE] and added == f"if (this.groups.length > 0) {{ {_FIRE} }}", (
        f"إعلانُ حذف المجموعة في الرقعة: حُذف {removed} وأُضيف «{added}» — وإعلانُ آخر مجموعةٍ قبل أن يُخفي hideOnLastClosed اللوحةَ يتركها مفتوحةً على عرضٍ آخر أو فارغة")
    body = re.search(r"\n\tprivate _removeGroup\(.*?\n\t\}\n", _read(os.path.join(ROOT, _GROUPS_SNAPSHOT)).replace("\r\n", "\n"), flags=re.S)
    assert body and f"\n\t\tthis._onDidChangeInstances.fire();\n\t\t{_FIRE}\n" in body.group(0), (
        "المنبعُ لا يعلن تغيّرَ المجموعات بعد تغيّر الطرفيّات في آخر _removeGroup — فلا يعود عددُها إلى الصفر ويبقى العرضُ بلا طرفيّة")


@check("عرضُ الطرفيّة يركّز طرفيّةَ الإضافة حيث لا عمليّة، في الرقعة 034: بلاه تذهب الكتابةُ إلى الملفّ المفتوح [T1189]", subject=_REL)
def _terminal_focus_without_backend():
    removed, added = _hunk(_PANE, f"if ({_CONNECTED}) {{")
    # شرطُ المنبع يبقى بنصّه طرفًا في الشرط الجديد: سطحُ المكتب والمتّصلُ بخادمٍ لا يتغيّران.
    # و`instances.length > 0` يمنع فرعَ المنبع من إنشاء طرفيّةٍ لا تعمل في متصفّحٍ بلا خادم.
    want = ("const hasExtensionTerminalOnly = !this._terminalService.isProcessSupportRegistered && this._terminalGroupService.instances.length > 0; "
            f"if (hasExtensionTerminalOnly || {_CONNECTED}) {{")
    assert removed == [f"if ({_CONNECTED}) {{"] and added == want, (
        f"شرطُ التركيز في الرقعة: حُذف {removed} وأُضيف «{added}» — وبلا خادمٍ لا تصير الحالةُ Connected أبدًا، فيبقى التركيزُ في المحرّر والطرفيّةُ ظاهرة")
