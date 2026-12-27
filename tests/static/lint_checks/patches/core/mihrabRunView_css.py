# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabRunView.css` [PHN-01 · T365]: ما لا يظهر عيبُه إلّا على الشاشة: التباينُ والموضعُ والهامش.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabRunView_css`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("ناتجُ البرنامج: هامشٌ من الجهتين، فلا يلتصق أوّلُ السطر العربيّ بحافّة الشاشة [T365]", subject="patches/core/mihrabRunView.css")
def _run_output_margins():
    css = re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, "patches", "core", "mihrabRunView.css")), flags=re.S))
    # والهامشُ على ‎.xterm‎ نفسِه: منه يحسب المنبعُ عددَ الأعمدة.
    assert re.search(r"\.monaco-workbench > \.mihrab-run-output \.xterm \{ padding-inline: (?!0)\d+px; \}", css), \
        "أوّلُ السطر العربيّ يلتصق بحافّة الشاشة: لا هامشَ من الجهتين"


@check("زرُّ التشغيل وناتجُه في الورقة: لا يغطّي ما حول المحرّر، وتُقرأ أيقونتُه وسطورُه، ولا يطفو قياسُ الأعمدة، وما أُخفي لا يُلمس [T365]", subject="patches/core/mihrabRunView.css")
def _run_sheet():
    css = re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, "patches", "core", "mihrabRunView.css")), flags=re.S))
    for what, needle in (
        ("الزرُّ يغطّي شريطَ الأنشطة", "right: calc(var(--mihrab-editor-right, 0px) + 12px);"),
        ("الزرُّ لا يرتفع عمّا تحته", "bottom: calc(var(--mihrab-run-bottom) + 12px);"),
        ("الزرُّ يغطّي شريطَ الحالة أو صفَّ المفاتيح", "--mihrab-run-bottom: max(var(--mihrab-phone-bar, 0px), var(--mihrab-editor-bottom, 0px));"),
        ("الزرُّ تحت شريط الناتج أو شريط التحديد", ":has(> .mihrab-run-strip) { --mihrab-run-bottom: max(calc(var(--mihrab-phone-bar, 0px) + 51px), var(--mihrab-editor-bottom, 0px)); } "
         ".monaco-workbench:has(> .mihrab-run-button):has(> .mihrab-selection-strip) { --mihrab-run-bottom: calc(max(var(--mihrab-phone-bar, 0px), var(--mihrab-editor-bottom, 0px)) + 51px); }"),
        ("الزرُّ نصفُه تحت شريط الاقتراحات [T408]", ".monaco-workbench:has(> .mihrab-suggest-strip) > .mihrab-run-button { display: none; }"),
        ("الزرُّ خارجَ الشاشة والهاتفُ بالعرض وفوق اللوحة شريطُ التحديد [T409]", "@media (max-height: 240px) { .monaco-workbench:has(> .mihrab-selection-strip) > .mihrab-run-button { display: none; } }"),
        ("اسمُ من شُغّل يدفع آخرَ سطرٍ خارج الشاشة [T691]", ".mihrab-run-strip .owner { flex: none; display: flex; max-width: 40%; } .mihrab-run-strip .owner > bdi { overflow: hidden; text-overflow: ellipsis; }"),
        ("اسمُ من شُغّل ملتصقٌ بآخر سطر [T691]", ".mihrab-run-strip .owner:has(+ .line:not(:empty))::after { content: '·'; margin-inline-start: 0.3em; }"),
        ("الزرُّ يغطّي الإشعار", "margin-bottom: calc(var(--mihrab-run-bottom) + 68px);"),
        ("الناتجُ أو شريطُه يغطّي عمودَ التنقّل والهاتفُ بالعرض [T409]", ".monaco-workbench > .mihrab-run-output { left: 0; right: var(--mihrab-phone-right, 0px);"),
        ("شريطُ الناتج يغطّي عمودَ التنقّل والهاتفُ بالعرض [T409]", ".monaco-workbench > .mihrab-run-strip { left: 0; right: var(--mihrab-phone-right, 0px);"),
        ("أيقونةُ الزرّ لا تُرى على لونه", ".mihrab-run-button .codicon[class] { color: inherit;"),
        ("السطورُ الصغيرةُ لا تُقرأ", ".mihrab-run-output .detail, .mihrab-run-strip :is(.owner, .line) { font-size: calc(13px * var(--mihrab-text-scale, 1)); color: color-mix(in srgb, var(--vscode-foreground) 90%, transparent); }"),
        ("موضعُ الخطأ لا يُقرأ", "white-space: nowrap; color: var(--vscode-foreground); }"),
        ("سطرُ الخطأ بلا لون، أو لونُه يطمس شيفرتَه", ".monaco-editor .mihrab-run-error-line { background: color-mix(in srgb, var(--vscode-errorForeground) 8%, transparent); }"),
        ("رقمُ سطر الخطأ كغيره", ".monaco-editor .margin .line-numbers.mihrab-run-error-number { color: var(--vscode-errorForeground);"),
        ("الرسالةُ اللاتينيّةُ بعيدةٌ عن ملفّها", ".mihrab-run-output .error .message { grid-column: 2 / -1; text-align: right;"),
        ("السطرُ اللاتينيُّ في الشريط بعيدٌ عن الحالة", ".mihrab-run-strip .line { flex: 1; text-align: right;"),
        ("الاسمُ الطويلُ يخفي السطر", ".mihrab-run-output .error .place bdi { overflow: hidden; text-overflow: ellipsis; }"),
        ("قياسُ الأعمدة يطفو فوق الناتج", ".monaco-workbench > .mihrab-run-output .terminal-resize-overlay { display: none; }"),
        ("اللمسةُ الثانيةُ على الزرّ تقع في الناتج", ".mihrab-run-output > .integrated-terminal:not(.settled) { pointer-events: none; }"),
        ("زرٌّ لا مكانَ له الآن يبقى ظاهرًا", ".mihrab-run-output > .action.hidden { display: none; }"),
    ):
        assert needle in css, what
