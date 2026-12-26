# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabCommitBar.css` [PHN-01 · T367]: ما لا يظهر عيبُه إلّا على الشاشة.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabCommitBar_css`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("شريطُ الإيداع في الورقة: كلُّ هدفٍ بحجم الإصبع، ويُقرأ تلميحُه وزرُّه الخافت، وما أُخفي لا يُلمس [T367]", subject="patches/core/mihrabCommitBar.css")
def _commit_sheet():
    css = re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, "patches", "core", "mihrabCommitBar.css")), flags=re.S))
    rule = lambda sel: re.search(re.escape(sel) + r" \{([^}]*)\}", css).group(1)  # noqa: E731
    for what, sel, needle in (
        ("الحقلُ دون حجم الإصبع", ".mihrab-commit-bar > .message", "min-height: 48px;"),
        ("الزرُّ دون حجم الإصبع", ".mihrab-commit-bar > .step", "min-height: 48px;"),
        ("زرُّ الصفّ دون حجم الإصبع", ".mihrab-phone .scm-view .monaco-list-row .monaco-action-bar .action-item > .action-label", "width: 48px; height: 48px;"),
        ("اسمُ الفرع مقصوصٌ إلى حرف", ".mihrab-phone .scm-view .monaco-list-row .monaco-action-bar .scm-status-bar-action > .action-label", "width: auto; min-width: 48px; max-width: 7em; font-size: inherit;"),
        ("أيقونةُ الفرع تلاصق ما بجانبها أو يضيّقها الاسم", ".mihrab-phone .scm-view .monaco-list-row .monaco-action-bar .scm-status-bar-action > .action-label > .codicon", "flex: none; width: 20px; margin-inline-start: 4px; font-size: 20px;"),
        ("اسمُ الملفّ أعلى من أزراره", ".mihrab-phone .scm-view .monaco-list-row .resource, .mihrab-phone .scm-view .monaco-list-row .resource > .name > .monaco-icon-label", "align-items: center;"),
        ("تلميحُ الحقل يبدأ من اليسار", ".mihrab-commit-bar > .message:placeholder-shown", "direction: rtl;"),
        ("تلميحُ الحقل لا يُقرأ", ".mihrab-commit-bar > .message::placeholder", "color: color-mix(in srgb, currentColor 75%, transparent); opacity: 1;"),
        ("الزرُّ الخافتُ لا يُقرأ نصُّه", ".mihrab-commit-bar > .step.dim", "background: none; color: inherit;"),
        ("أيقونةُ الزرّ لا تُرى على لونه", ".mihrab-commit-bar > .step .codicon[class]", "color: inherit;"),
        ("وصفٌ طويلٌ يدفع ما بعده خارج الشاشة", ".mihrab-commit-bar > .note > .detail", "overflow: hidden; text-overflow: ellipsis; white-space: nowrap;"),
        ("ما أُخفي يبقى يُلمس", ".mihrab-commit-bar .hidden", "display: none !important;"),
        ("مقبضُ العرض يُرسم فوقه", ".monaco-workbench:has(> .mihrab-commit-bar) .monaco-sash", "visibility: hidden;"),
    ):
        assert needle in rule(sel), what
