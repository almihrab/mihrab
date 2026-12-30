# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabButtonNames.ts` وورقتِه [PHN-01 · T679]: وصلُ اسم الزرّ بالضغط المطوّل، بقراءة نصّه: لا متصفّحَ في L0.
وما يُكتب وأين في ‏mihrabNames.ts، يشغّله `tests/apply/phone_mode.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabButtonNames_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check

_CORE = os.path.join(ROOT, "patches", "core")
_FADES = re.compile(r"\bFADES = (\d+)[;,]")


def _flat(name):
    text = re.sub(r"/\*.*?\*/", "", _read(os.path.join(_CORE, name)), flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"//.*", "", text) if name.endswith(".ts") else text)


@check("اسمُ الزرّ بالضغط المطوّل: على الهاتف وحدَه وما لا نصَّ عليه، ورفعُ الإصبع بعده لا يشغّل الزرَّ ولا يفتح قائمة، والتمريرُ لا يظهره، واسمُه ما يبحث عنه L2 [T679]",
       subject="patches/core/mihrabButtonNames.ts", reads=["patches/core/mihrabButtonNames.css", "tests/bundle/check_injected.py"])
def _button_names_wiring():
    flat = _flat("mihrabButtonNames.ts")
    for what, needle in (
        ("يسجّل مستمعين على الحاسوب", "super(); if (!isMobile) { return; }"),
        ("يظهر بعد قائمة النظام، أو مع كلّ رعشة", "HOLD_AFTER = 450, HOLD_MOVE = 10;"),
        ("يزول قبل أن يُقرأ", "STAYS = 1500,"),
        ("لا يسمع الضغطَ قبل الزرّ", "this._register(addDisposableListener(mainWindow, EventType.POINTER_DOWN, e => this.down(e), true));"),
        ("يظهر لمن يمرّر", "> HOLD_MOVE) { this.hide(); }"),
        ("يظهر بعد أن رُفعت الإصبع", "for (const type of [EventType.POINTER_UP, 'pointercancel']) { this._register(addDisposableListener(mainWindow, type, () => this.up(), true)); }"),
        ("يظهر بعد ضغطةٍ قصيرة", "private up(): void { this.press.clear(); this.pressed = undefined; if (!this.held) { return; }"),
        ("يظهر بعد أن أُخفي قبل أوانه، أو يزيله مؤقّتُ ما قبله", "private hide(): void { this.press.clear(); this.leaving.clear(); this.element.remove();"),
        ("يبقى والإصبعُ على زرٍّ آخر", "private down(e: PointerEvent): void { this.hide();"),
        ("يظهر لما هو خارج المنضدة", "if (!button || !container.contains(button) ||"),
        ("يبقى فوق ما تحرّك بلوحة المفاتيح", "this._register(shell.onDidChangeKeyboard(() => this.hide()));"),
        ("يبقى حيث كان الزرُّ قبل أن تُدار الشاشة", "this._register(addDisposableListener(mainWindow, EventType.RESIZE, () => this.hide()));"),
        ("يشغّل الزرَّ أو يفتح قائمةَ الأقسام بعد رفع الإصبع",
         "for (const type of [EventType.CONTEXT_MENU, TouchEventType.Contextmenu, TouchEventType.Tap, EventType.MOUSE_DOWN, EventType.MOUSE_UP, EventType.CLICK]) {"),
        ("تسبقه قائمةُ النظام", "if (this.held || (this.press.value && type === EventType.CONTEXT_MENU)) { e.preventDefault(); e.stopPropagation(); } }, true));"),
        ("تشغّل الإصبعُ الثانيةُ ما ضُغط بالأولى", "if (!e.isPrimary) { return; } this.release.clear(); this.held = false;"),
        ("يظهر للفأرة أو على الجهاز اللوحيّ", "e.pointerType === 'touch' && container.classList.contains(PHONE_CLASS) && isHTMLElement(e.target) ? e.target.closest<HTMLElement>(BUTTONS) : null;"),
        ("لا يعرف الأزرار", "const BUTTONS = 'button[aria-label], .action-label[aria-label]';"),
        ("يكرّر ما هو مكتوبٌ على الزرّ", "|| button.textContent?.trim() ||"),
        ("يمنع تكرارَ المفتاح المضغوط، أو يكرّر أسماءَ التنقّل", "const NOT_HERE = '.mihrab-phone-nav, .mihrab-key-row';"),
        ("لا يستثني ما استُثني", "|| button.closest(NOT_HERE)) { return; }"),
        ("يقول ما ليس اسمَ الزرّ", "const name = buttonName(button.getAttribute('aria-label'));"),
        ("يظهر لزرٍّ أُزيل", "this.press.clear(); if (!button.isConnected) { return; } this.held = true;"),
        ("يفتح لوحةَ المفاتيح برفع الإصبع", "this.shell.held(); this.shell.tap();"),
        ("ليس عند الزرّ", "namePlace(button.getBoundingClientRect(), this.element.getBoundingClientRect(), { width: mainWindow.innerWidth, height: mainWindow.innerHeight });"),
        ("يُقاس حيث تضيّقه الحافة", "this.element.style.left = this.element.style.top = '0'; append(container, this.element);"),
        ("يبتلع ما بعد الضغط من لمس", "this.release.value = disposableTimeout(() => this.held = false, LATE);"),
        ("لا يزول بعد رفع الإصبع", "this.leaving.value = disposableTimeout(() => this.hide(), FADES); }, STAYS);"),
        ("يظهر باهتًا في المرّة التالية", "this.element.remove(); this.element.classList.remove('leaving');"),
        ("يقرؤه قارئُ الشاشة مرّتين", "$('.mihrab-button-name', { 'aria-hidden': 'true' });"),
        ("لا يُسجَّل", "registerWorkbenchContribution2(MihrabButtonNames.ID, MihrabButtonNames, WorkbenchPhase.AfterRestored);"),
    ):
        assert needle in flat, f"اسمُ الزرّ {what}"
    ident = re.search(r"static readonly ID = '([^']+)'", flat).group(1)
    l2 = re.search(r"^_NAMES_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"
    css = _flat("mihrabButtonNames.css")
    for what, needle in (
        ("يأخذ اللمسةَ التي عليه", "pointer-events: none;"),
        ("يخرج من الشاشة", "max-width: calc(100vw - 16px);"),
        ("يختلط بما تحته", "box-shadow: 0 2px 8px var(--vscode-widget-shadow);"),
        ("تحت لوحة الأوامر", "z-index: 2600;"),
        ("لا يتبع خطَّ النظام", "font-size: calc(13px * var(--mihrab-text-scale, 1));"),
        ("ينقطع زوالُه أو يتأخّر", f"transition: opacity {_FADES.search(flat).group(1)}ms;"),
        ("يتحرّك لمن أوقف الحركة", ".monaco-workbench.monaco-reduce-motion > .mihrab-button-name { transition: none; }"),
        ("يحدّد النظامُ الزرَّ معه", ".monaco-workbench.mihrab-phone .action-label[aria-label] { -webkit-touch-callout: none; -webkit-user-select: none; user-select: none; }"),
    ):
        assert needle in css, f"اسمُ الزرّ {what}"
