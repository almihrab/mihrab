# -*- coding: utf-8 -*-
"""فحصُ رقعة النواة `patches/core/057-list-edited-row-visible.patch` [T656]: الصفُّ الذي يُكتب فيه يبقى ظاهرًا حين تقصر القائمة. والأثرُ
يقيسه `tests/android/smoke.mjs` بلوحة مفاتيحَ حقيقيّة، وهذا يقيس الترتيبَ قبل البناء.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.list_edited_row_visible`.
"""
import os

from lint_checks._framework import M, ROOT, _read, check

_REL = "patches/core/057-list-edited-row-visible.patch"


@check("الرقعةُ 057 تمرّر القائمةَ إلى الصفّ الذي يُكتب فيه قبل أن تقصر، ولا تمسّ ما ليس حقلًا [T656]",
       subject=_REL, reads=["patches/manifest.py"])
def _edited_row_visible():
    assert ("diff", _REL, None) in M.APPLY_STEPS, f"{_REL} ليست في APPLY_STEPS — لا تُطبَّق في البناء"
    flat = " ".join(l[1:].strip() for l in _read(os.path.join(ROOT, _REL)).splitlines() if l.startswith("+") and not l.startswith("+++"))
    for what, needle in (
        ("تمرّر والقائمةُ لا تقصر، أو لغير الحقل كخلايا الدفاتر", "if (height >= this.renderHeight || !isHTMLElement(input) || input.tagName !== 'INPUT' || !isAncestor(input, this.rowsContainer)) { return undefined; }"),
        ("تمرّر والصفُّ ظاهر، أو إلى غير آخره", "return bottom > this.getScrollTop() + height && this.elementHeight(index) <= height ? bottom - height : undefined;"),
        ("تقيس أسفلَ الصفّ بغير ارتفاعه", "const bottom = this.elementTop(index) + this.elementHeight(index);"),
        ("بلا أثرٍ في layout، أو تقيس بالارتفاع القديم أو بكسره والقائمةُ تقرّبه", "const editedRowScrollTop = this.getEditedRowScrollTop(Math.floor(scrollDimensions.height!)); if (editedRowScrollTop === undefined) {"),
        ("تقصر القائمةَ قبل أن تمرّرها، أو تنسى الموضعَ المطلوب", "this.scrollable.setScrollPositionNow({ scrollTop: editedRowScrollTop }); this.scrollable.setScrollDimensions(scrollDimensions, true);"),
    ):
        assert needle in flat, f"{_REL} {what}"
