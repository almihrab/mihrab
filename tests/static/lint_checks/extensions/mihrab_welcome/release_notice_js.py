# -*- coding: utf-8 -*-
"""[UPD-08] ما يقرؤه إشعارُ الإصدارات من محدِّث المنبع ما زال في المنبع.

‏release-notice.js يسأل المحدِّثَ عن حاله بأمره الداخليّ `_update.state`، ولوحةُ الأوامر تقرأ مفتاحَ سياقه
‏`updateState` (‏package.json)، وكلاهما يقارن بالقيمة `disabled`. ثلاثةُ أسماءٍ من المنبع لا يحرسها اختبارُ الوحدة
(يزيّف الأمر): ترقيةٌ تعيد تسميةَ أحدها تُعيد مستخدمَ «يعمل كمسؤول» إلى ما قبل UPD-08 — لا محدِّثَ ولا إشعارَ
ولا أمر — والاختباراتُ خضراء. فيُقرأ المنبعُ نفسُه، وذلك في وظيفة البناء حيث `.upstream` حاضر.

سُمّيت release_notice.py حتى TST-04 6د-2 (المرآةُ باسم الملفّ المحروس). تشغيلُها وحدَها:
‏`python tests/static/lint_patchers.py --module extensions.mihrab_welcome.release_notice_js` (ثانية؛ يتخطّى ما يقرأ المنبعَ
بلا `.upstream`)، و`--where extensions/mihrab-welcome/release-notice.js` يسردها.
"""
import json
import os
import re

from lint_checks._framework import ROOT, _read, _upstream, check

_EXT = "extensions/mihrab-welcome"
_CONTRIB = "vscode/src/vs/workbench/contrib/update/browser/update.ts"
_COMMON = "vscode/src/vs/platform/update/common/update.ts"


@check("إشعارُ الإصدارات يقرأ حالَ المحدِّث بأسماءٍ ما زالت في المنبع: ‏_update.state وupdateState وdisabled [UPD-08]",
       subject=_EXT + "/release-notice.js", reads=[_EXT + "/package.json"])
def _release_notice_upstream_names():
    rn = _read(os.path.join(ROOT, *_EXT.split("/"), "release-notice.js"))
    m = re.search(r'const UPDATER_STATE_CMD = "([^"]+)";', rn)
    assert m, "release-notice.js بلا UPDATER_STATE_CMD [UPD-08]"
    cmd = m.group(1)
    pkg = json.loads(_read(os.path.join(ROOT, *_EXT.split("/"), "package.json")))
    whens = [x.get("when", "") for x in pkg.get("contributes", {}).get("menus", {}).get("commandPalette", [])
             if x.get("command") == "mihrab.checkForUpdate"]
    keys = {m.group(1) for w in whens for m in re.finditer(r"\b(\w+)\s*==\s*(['\"]?)disabled\2(?![\w.\-])", w)}
    assert keys, f"أمرُ الفحص في package.json لا يقرأ حالَ المحدِّث (‏when: {whens}) [UPD-08]"
    contrib = _upstream(_CONTRIB, "أمرُ حال المحدِّث ومفتاحُ سياقه في المنبع [UPD-08]")
    common = _upstream(_COMMON, "قيمةُ «معطَّل» في حال المحدِّث [UPD-08]")
    if contrib:
        src = _read(contrib)
        assert re.search(r"registerCommand\('" + re.escape(cmd) + r"',\s*\(\)\s*=>\s*\{\s*return this\.state;", src), (
            f"المنبعُ لا يسجّل «{cmd}» يعيد this.state ({_CONTRIB}) — الإشعارُ لا يرى المحدِّثَ المعطَّل [UPD-08]")
        for k in sorted(keys):
            # المفتاحُ باسمه، ثمّ ما يُربَط به (‏`bindTo`)، ثمّ ذاك يكتب نوعَ الحال — لا أيُّ مفتاحٍ آخر في الملفّ.
            const = re.search(r"const (\w+) = new RawContextKey<string>\('" + re.escape(k) + r"',", src)
            assert const, f"مفتاحُ السياق «{k}» ليس في المنبع ({_CONTRIB}) — الأمرُ لا يظهر والمحدِّثُ معطَّل [UPD-08]"
            bound = re.search(r"this\.(\w+) = " + re.escape(const.group(1)) + r"\.bindTo\(", src)
            assert bound, (
                f"المنبعُ لا يربط «{k}» بمتغيّرٍ (‏{const.group(1)}.bindTo) في {_CONTRIB} — مفتاحُ السياق لا يحمل الحال [UPD-08]")
            assert re.search(r"this\." + re.escape(bound.group(1)) + r"\.set\(state\.type\);", src), (
                f"المنبعُ لا يكتب state.type في «{k}» ({_CONTRIB}) [UPD-08]")
    if common:
        assert re.search(r"^\s*Disabled = 'disabled',", _read(common), re.M), (
            f"قيمةُ StateType.Disabled في المنبع ليست 'disabled' ({_COMMON}) [UPD-08]")
