# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabQuickSheet.ts` وورقتِه [PHN-01 · T366]: وصلُ لوح الاختيار السريع بالمنضدة، بقراءة نصّه: لا متصفّحَ في L0.
ومتى تنفتح لوحةُ المفاتيح في ‏QuickTyping (‏mihrabSheet.ts)، يشغّله `tests/apply/phone_sheet.test.mjs`؛ وهنا أين يُسأل، وما يفترضه
من المنبع في اللقطة. واستيرادُه في فحص `build/patch_phone_mode.py`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabQuickSheet_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check

_CORE = os.path.join(ROOT, "patches", "core")
_SNAP = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs")
_SHEET = ".monaco-workbench.mihrab-phone > .quick-input-widget:not(.quick-input-widget-overlay)"


def _flat(src):
    return re.sub(r"\s+", " ", re.sub(r"(?<!:)//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S)))


@check("لوحُ الاختيار السريع: على الهاتف وحدَه، ولوحةُ المفاتيح لما يُكتب فيه أو يُلمس حقلُه، والستارُ والمقبضُ يغلقانه [T366]",
       subject="patches/core/mihrabQuickSheet.ts")
def _quick_sheet_wiring():
    flat = _flat(_read(os.path.join(_CORE, "mihrabQuickSheet.ts")))
    for what, needle in (
        ("يسجّل مستمعين على الحاسوب", "super(); if (!isMobile) { return; } this._register(quickInputService.onShow(() => this.show()));"),
        ("يترك الستارَ بعد الإغلاق، أو لوحةَ المفاتيح مأذونًا لها لما بعده", "onHide(() => { this.typing.hidden(); this.scrim.remove(); })"),
        ("يغلقه ستارُه بنقرة الزرّ الذي فتحه", "addDisposableListener(this.scrim, EventType.POINTER_DOWN, () => { down = true; })"),
        ("يأخذ ستارُه المؤشّرَ إلى لا مكان", "addDisposableListener(this.scrim, EventType.MOUSE_DOWN, e => e.preventDefault())"),
        ("لا يغلقه ستارُه، أو يغلق ما طلب صاحبُه أن يبقى", "if (down && !quickInputService.currentQuickInput?.ignoreFocusOut) { quickInputService.cancel(); } down = false;"),
        ("يعمل على غير الهاتف", "const phone = !!this.contextKeyService.getContextKeyValue(PHONE_CONTEXT);"),
        ("يفتح لوحةَ المفاتيح لما يُختار منه، أو يمنعها عمّا يُكتب فيه",
         "field.inputMode = phone && !this.typing.shown(this.quickInputService.currentQuickInput?.type === QuickInputType.InputBox) ? 'none' : '';"),
        ("بلا ستار", "'none' : ''; } this.layoutService.mainContainer.append(this.scrim); }"),
        ("يبني مقبضَه في كلّ فتح", "const field = this.field ??= this.attach();"),
        ("مقبضُه لا يغلقه", "widget.prepend(head); dragToClose(head, () => this.quickInputService.cancel());"),
        ("لا تنفتح لوحةُ المفاتيح بلمس حقله", "addDisposableListener(field, EventType.POINTER_DOWN, () => { this.typing.touched(); field.inputMode = ''; })"),
        ("لا يُسجَّل في الإقلاع", "registerWorkbenchContribution2(MihrabQuickSheet.ID, MihrabQuickSheet, WorkbenchPhase.BlockRestore);"),
    ):
        assert needle in flat, f"لوحُ الاختيار السريع {what} [T366]"


@check("لوحُ الاختيار السريع: ورقتُه تصيب أصنافَه، وما يفترضه من المنبع ما زال فيه: الإخبارُ بالفتح قبل وضع المؤشّر، والموضعُ والإخفاءُ في سطر النمط [T366]",
       subject="patches/core/mihrabQuickSheet.css",
       reads=["patches/core/mihrabQuickSheet.ts", "patches/core/mihrabPhone.ts", *("tests/apply/snapshot/src/vs/" + f for f in (
                  "platform/quickinput/browser/quickInputController.ts", "platform/quickinput/browser/quickInputService.ts", "platform/quickinput/browser/quickInputList.ts",
                  "base/browser/ui/inputbox/inputBox.ts")),
              "patches/core/mihrabHoverSheet.css", "patches/core/mihrabShell.ts"])
def _quick_sheet_upstream():
    css = _flat(_read(os.path.join(_CORE, "mihrabQuickSheet.css")))
    assert "export const PHONE_CLASS = 'mihrab-phone';" in _read(os.path.join(_CORE, "mihrabPhone.ts")), "صنفُ الهاتف تغيّر، وورقةُ لوح الاختيار السريع بالقديم [T366]"
    for what, rule in (
        ("ليس أسفلَ الشاشة بعرضها، أو يظهر وهو مغلق", _SHEET + " { top: auto !important; bottom: 0 !important; left: 0 !important; right: 0 !important; width: 100% !important; max-width: 640px; margin-inline: auto; display: flex; flex-direction: column;"),
        ("شريطُ تقدّمه ليس فوق الحقل", _SHEET + " > .quick-input-progress { order: 1; }"),
        ("حقلُه ليس أسفلَه", _SHEET + " > .quick-input-header { order: 2;"),
        ("حشوةُ الإيماءات فوق لوحة المفاتيح", ".monaco-workbench.mihrab-phone.mihrab-keyboard > .quick-input-widget:not(.quick-input-widget-overlay) { padding-bottom: 6px; }"),
        ("شرحُ حقله بعده", _SHEET + " .quick-input-message { order: -1; }"),
        ("ستارُه يبقى بلا لوح", ".monaco-workbench:not(.mihrab-phone) > .mihrab-quick-scrim, .quick-input-widget-overlay ~ .mihrab-quick-scrim { display: none; }"),
        ("حقلُه أصغرُ من هدف اللمس", _SHEET + " .quick-input-filter .monaco-inputbox .input { height: 44px; }"),
        ("عنوانُه شريطٌ بلونٍ آخر تحت المقبض", _SHEET + " > .quick-input-titlebar { background: none !important; }"),
        ("زرُّ الرجوع فيه أصغرُ من هدف اللمس", _SHEET + " > .quick-input-titlebar .action-label.codicon { display: flex; align-items: center; justify-content: center; box-sizing: border-box; width: 44px; height: 44px; }"),
        ("فيه اختصاراتٌ لا تُضغط", ".monaco-workbench.mihrab-phone > .quick-input-widget .quick-input-list-entry-keybinding { display: none; }"),
        ("مقبضُه يظهر في غيره", ".quick-input-widget > .mihrab-quick-head { display: none; } " + _SHEET + " > .mihrab-quick-head { display: block; }"),
        ("ستارُه فوقه أو تحت المنضدة", ".monaco-workbench > .mihrab-sheet-scrim.mihrab-quick-scrim { z-index: 2549; }"),
    ):
        assert rule in css, f"ورقةُ لوح الاختيار السريع: {what} [T366]"
    assert "export const KEYBOARD_CLASS = 'mihrab-keyboard';" in _read(os.path.join(_CORE, "mihrabShell.ts")), "صنفُ لوحة المفاتيح تغيّر، وورقةُ لوح الاختيار السريع بالقديم [T366]"
    assert ".monaco-workbench > .mihrab-sheet-scrim { position: absolute; inset: 0; z-index: 40; background:" in _flat(_read(os.path.join(_CORE, "mihrabHoverSheet.css"))), "ستارُ لوح الاختيار السريع بلا شكله: أساسُه في mihrabHoverSheet.css [T366]"
    ts = _read(os.path.join(_CORE, "mihrabQuickSheet.ts"))
    assert "$('div.mihrab-sheet-scrim.mihrab-quick-scrim'," in ts and "$('.mihrab-menu-head.mihrab-quick-head'," in ts, "أصنافُ لوح الاختيار السريع غيرُ ما في ورقته [T366]"
    up = _flat(_read(os.path.join(_SNAP, "platform", "quickinput", "browser", "quickInputController.ts")))
    for what, needle in (
        ("لا يخبر بالفتح قبل أن يضع المؤشّر، فتنفتح لوحةُ المفاتيح", "this.onShowEmitter.fire(); ui.inputBox.setFocus();"),
        ("لا يُبقي الظاهرَ مقروءًا حين يخبر بالفتح", "this.controller = controller; oldController?.didHide();"),
        ("لا يعطي الاختيارَ الظاهر", "get currentQuickInput() { return this.controller ?? undefined; }"),
        ("لا يكتب الموضعَ في سطر النمط", "style.top = `${this.viewState?.top !== undefined ?"),
        ("لا يُظهره بسطر النمط", "ui.container.style.display = ''; this.updateLayout();"),
        ("لا يُخفيه بسطر النمط", "container.style.display = 'none';"),
        ("لا يسمّي حاويةَ الحقل", "const filterContainer = dom.append(inputContainer, $('.quick-input-filter'));"),
        ("لا يسمّي شريطَ الحقل", "const headerContainer = dom.append(container, $('.quick-input-header'));"),
        ("لا يسمّي الحاوية", "const container = dom.append(this._container, $('.quick-input-widget.show-file-icons'));"),
        ("لا يعيد الحاويةَ إلى المنضدة", "dom.append(this._container, this.ui.container);"),
        ("لا يسمّي ما فوق عنصرٍ بعينه", "const QUICK_INPUT_OVERLAY_CLASS = 'quick-input-widget-overlay';"),
        ("لا يسمّي العنوان", "const titleBar = dom.append(container, $('.quick-input-titlebar'));"),
        ("لا يسمّي شريطَ التقدّم", "progressBar.getContainer().classList.add('quick-input-progress');"),
        ("لا يسمّي شرحَ الحقل", "message.quick-input-message`));"),
    ):
        assert needle in up, f"المنبعُ {what} كما يفترض لوحُ الاختيار السريع: quickInputController.ts [T366]"
    for f, what, needle in (
        ("platform/quickinput/browser/quickInputService.ts", "لا يضع الحاويةَ في المنضدة نفسِها، فلا تصيبها الورقةُ ولا يوجد الحقل", "container: host.activeContainer,"),
        ("platform/quickinput/browser/quickInputList.ts", "لا يسمّي الاختصار", "$('.quick-input-list-entry-keybinding')"),
        ("base/browser/ui/inputbox/inputBox.ts", "لا يسمّي حقلَ النصّ", "this.input = dom.append(wrapper, $(tagName + '.input.empty'));"),
    ):
        assert needle in _flat(_read(os.path.join(_SNAP, *f.split("/")))), f"المنبعُ {what} كما يفترض لوحُ الاختيار السريع: {f} [T366]"
