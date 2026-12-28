# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabFolderPickLost.ts` [WEB-03 · T776]: رسالةُ مجلّدٍ اختير ولم يُفتح، بقراءة نصّه: لا متصفّحَ في L0.
والعلامةُ في ‏mihrabFolderPick.ts يشغّلها `tests/apply/folder_pick.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabFolderPickLost_ts`.
"""
import json
import os
import re

from lint_checks._framework import ROOT, _read, check

_WANT = (
    ("يقول «لم يُفتح» ولم يضع مجلّد", "if (!folderPick.isLost()) { return; }"),
    ("علامةٌ مكرَّرةٌ تقول ما يخصّ صاحبتَها، أو يقول «لم يُفتح» وفي النافذة مجلّد",
     "if (tabWindows.isNew || contextService.getWorkspace().folders.length) { folderPick.forget(); return; } this.tell()"),
    ("العلامةُ تُمحى قبل أن يجيب صاحبُها، أو لا تُمحى، أو يفتح المنتقي ولم يُطلب، أو زرُّه لا يفتحه", "}); folderPick.forget(); if (confirmed) { await this.commandService.executeCommand('workbench.action.files.openFolder'); }"),
    ("لا يسجّل المساهمة", "registerWorkbenchContribution2(MihrabFolderPickLost.ID, MihrabFolderPickLost, WorkbenchPhase.AfterRestored);"),
)


@check("مجلّدٌ اختير ولم يُفتح: يُقال لصاحبه وحدَه، وزرُّه يفتح المنتقي، ونصوصُه بالعربيّة [T776]",
       subject="patches/core/mihrabFolderPickLost.ts", reads=["build/mihrab_ar_supplement.json"])
def _folder_pick_lost():
    src = _read(os.path.join(ROOT, "patches", "core", "mihrabFolderPickLost.ts"))
    flat = re.sub(r"\s+", " ", re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S)))
    for broken, needle in _WANT:
        assert flat.count(needle) == 1, f"{broken}: {needle}"
    texts = re.findall(r"localize\('\w+', \"([^\"]+)\"", flat)
    assert len(texts) == 3, f"الفحصُ لا يرى العنوانَ والشرحَ والزرّ: {texts}"
    supp = json.loads(_read(os.path.join(ROOT, "build", "mihrab_ar_supplement.json")))
    missing = [t for t in texts if t not in supp]
    assert not missing, f"نصوصٌ بلا ترجمةٍ في mihrab_ar_supplement.json: {missing}"
