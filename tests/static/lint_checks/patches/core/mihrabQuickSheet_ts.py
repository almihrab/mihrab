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
_PHONE = ".monaco-workbench.mihrab-phone > .quick-input-widget"
_SCALED = "calc(%spx * var(--mihrab-text-scale, 1))"
# ما تصيبه الورقةُ في صفّ القائمة وصفّ الشجرة، كما يكتبه المنبع: لو تغيّر اسمٌ عاد ما في الصفّ إلى أعلاه وزرُّه إلى 22 بلا خطأ.
_ROW_NAMES = {
    "quickInputList.ts": {
        "القائمة": "$('.quick-input-list')", "الصفّ": "$('.quick-input-list-entry')", "السطرين": "$('.quick-input-list-rows')", "الأيقونة": "$('.quick-input-list-icon')",
        "ما بجانبه": "$('.quick-input-list-separator')", "العنوانَ بين الصفوف": "classList.add('quick-input-list-separator-as-item')", "الأزرار": "classList.add('quick-input-list-entry-action-bar')"},
    "tree/quickInputTreeRenderer.ts": {
        "صفَّ الشجرة": "$('.quick-input-tree-entry')", "سطرَ الشجرة": "$('.quick-input-tree-rows')", "أيقونةَ الشجرة": "$('.quick-input-tree-icon')",
        "أزرارَ الشجرة": "classList.add('quick-input-tree-entry-action-bar')"},
}
_SHEET = ".monaco-workbench.mihrab-phone > .quick-input-widget:not(.quick-input-widget-overlay)"


def _flat(src):
    return re.sub(r"\s+", " ", re.sub(r"(?<!:)//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S)))


@check("لوحُ الاختيار السريع: على الهاتف وحدَه، ولوحةُ المفاتيح لما يُكتب فيه أو يُلمس حقلُه، والستارُ والمقبضُ يغلقانه [T366]",
       subject="patches/core/mihrabQuickSheet.ts")
def _quick_sheet_wiring():
    flat = _flat(_read(os.path.join(_CORE, "mihrabQuickSheet.ts")))
    for what, needle in (
        ("يسجّل مستمعين على الحاسوب", "super(); if (!isMobile) { return; }"),
        ("لا يعلم بفتحه", "this._register(quickInputService.onShow(() => this.show()));"),
        ("يترك الستارَ بعد الإغلاق، أو لوحةَ المفاتيح مأذونًا لها لما بعده", "onHide(() => { this.typing.hidden(); this.value.clear(); this.scrim.remove(); })"),
        ("يغلقه ستارُه بنقرة الزرّ الذي فتحه", "addDisposableListener(this.scrim, EventType.POINTER_DOWN, () => { down = true; })"),
        ("يأخذ ستارُه المؤشّرَ إلى لا مكان", "addDisposableListener(this.scrim, EventType.MOUSE_DOWN, e => e.preventDefault())"),
        ("لا يغلقه ستارُه، أو يغلق ما طلب صاحبُه أن يبقى", "if (down && !quickInputService.currentQuickInput?.ignoreFocusOut) { quickInputService.cancel(); } down = false;"),
        ("يعمل على غير الهاتف", "private get phone(): boolean { return !!this.contextKeyService.getContextKeyValue(PHONE_CONTEXT); }"),
        ("صفوفُه بارتفاع المنبع، أو لا تتبع خطَّ النظام، أو تتغيّر على غير الهاتف", "setQuickRowSize(upstream => this.phone ? phoneQuickRow(upstream, textScale(shell.fontScale)) : upstream);"),
        ("يفتح لوحةَ المفاتيح لما يُختار منه، أو يمنعها عمّا يُكتب فيه",
         "const keyboard = !this.phone || this.typing.shown(input?.type === QuickInputType.InputBox); field.inputMode = keyboard ? '' : 'none';"),
        ("يقول «اضغط Enter» لمن لا مفتاحَ عنده بهذا الاسم [T977]", "setInputKeyboard(() => !this.phone);"),
        ("لا يُظهر «تم» على مفتاح لوحةٍ لا جملةَ تشرحها [T977]", "field.enterKeyHint = this.phone && input?.type === QuickInputType.InputBox ? 'done' : '';"),
        ("لا يقول إنّ حقلَ الأوامر يُلمس، أو يقوله لاختيارٍ سابق [T917]",
         "const pick = input?.type === QuickInputType.QuickPick ? input as IQuickPick<IQuickPickItem> : undefined;"
         " const hint = (value: string | undefined) => this.hint(commandHint(value, field.inputMode !== 'none')); hint(pick?.value);"),
        ("يترك النصَّ الخافت فوق ما يُكتب بلوحةٍ موصولة، أو ما يكتبه صاحبُ الاختيار [T917]", "this.value.value = pick?.onDidChangeValue(hint);"),
        ("لا يضع النصَّ الخافت أو لا يرفعه [T917]",
         "if (text) { box?.setAttribute('data-mihrab-hint', text); } else { box?.removeAttribute('data-mihrab-hint'); }"),
        ("بلا ستار", "onDidChangeValue(hint); } this.layoutService.mainContainer.append(this.scrim); }"),
        ("يبني مقبضَه في كلّ فتح", "const field = this.field ??= this.attach();"),
        ("مقبضُه لا يغلقه", "widget.prepend(head); dragToClose(head, widget, () => this.quickInputService.cancel());"),
        ("لا تنفتح لوحةُ المفاتيح بلمس حقله", "addDisposableListener(field, EventType.POINTER_DOWN, () => { this.typing.touched(); field.inputMode = ''; this.hint(undefined); })"),
        ("لا يُسجَّل في الإقلاع", "registerWorkbenchContribution2(MihrabQuickSheet.ID, MihrabQuickSheet, WorkbenchPhase.BlockRestore);"),
    ):
        assert needle in flat, f"لوحُ الاختيار السريع {what} [T366]"


@check("لوحُ الاختيار السريع: ورقتُه تصيب أصنافَه، وما يفترضه من المنبع ما زال فيه: الإخبارُ بالفتح قبل وضع المؤشّر، والموضعُ والإخفاءُ في سطر النمط [T366]",
       subject="patches/core/mihrabQuickSheet.css",
       reads=["patches/core/mihrabQuickSheet.ts", "patches/core/mihrabPhone.ts", *("tests/apply/snapshot/src/vs/" + f for f in (
                  "platform/quickinput/browser/quickInputController.ts", "platform/quickinput/browser/quickInputService.ts", "platform/quickinput/browser/quickAccess.ts", "platform/quickinput/browser/quickInputList.ts",
                  "platform/quickinput/browser/tree/quickInputTreeRenderer.ts", "base/browser/ui/inputbox/inputBox.ts")),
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
        ("نصُّه الخافت فوق «>»، أو يأخذ اللمسةَ من الحقل، أو يُقرأ مرّتين، أو لا يُقرأ لخفوته [T917]",
         _SHEET + " .quick-input-filter .ibwrapper[data-mihrab-hint]::after { content: attr(data-mihrab-hint) / ''; position: absolute; inset-block: 0; left: calc(12px + 1ch); right: 6px;"
         " overflow: hidden; line-height: 44px; text-overflow: ellipsis; white-space: nowrap; color: var(--vscode-descriptionForeground); pointer-events: none; }"),
        ("عنوانُه شريطٌ بلونٍ آخر تحت المقبض", _SHEET + " > .quick-input-titlebar { background: none !important; }"),
        ("زرُّ الرجوع فيه أصغرُ من هدف اللمس", _SHEET + " > .quick-input-titlebar .action-label.codicon { display: flex; align-items: center; justify-content: center; box-sizing: border-box; width: 44px; height: 44px; }"),
        ("«تحديد الكلّ» أصغرُ من هدف اللمس", _SHEET + " > .quick-input-header > .monaco-checkbox { position: relative; overflow: visible; margin: 14px; align-self: flex-start; } " + _SHEET + " > .quick-input-header > .monaco-checkbox::after { content: ''; position: absolute; inset: -16px; }"),
        ("نصُّه لا يتبع خطَّ النظام", _PHONE + ", " + _PHONE + " .monaco-inputbox { font-size: " + _SCALED % 13 + "; }"),
        ("سطرُه أضيقُ من نصِّه حين يكبر", _PHONE + " :is(.quick-input-list, .quick-input-tree) { line-height: " + _SCALED % 22 + "; }"),
        ("ما بجانب الصفّ في أعلاه، أو لا يكبر", _PHONE + " .quick-input-list .quick-input-list-separator { align-self: center; font-size: " + _SCALED % 11 + "; }"),
        ("العنوانُ بين الصفوف لا يكبر", _PHONE + " .quick-input-list .quick-input-list-separator-as-item { font-size: " + _SCALED % 12 + "; }"),
        ("الصفُّ في أعلى ارتفاعه", _PHONE + " :is(.quick-input-list-entry, .quick-input-tree-entry) { height: 100%; } " + _PHONE + " :is(.quick-input-list-rows, .quick-input-tree-rows) { justify-content: center; }"),
        ("أيقونةُ الصفّ في أعلاه", _PHONE + " :is(.quick-input-list-icon, .quick-input-tree-icon) { height: 100%; }"),
        ("أيقونةُ الملفّ فوق سطره حين يكبر", _PHONE + " :is(.quick-input-list, .quick-input-tree) .monaco-icon-label::before { height: " + _SCALED % 22 + "; }"),
        ("مربّعُ الاختيار في أعلى الصفّ، أو ملتصقٌ بالاسم", _PHONE + " :is(.quick-input-list, .quick-input-tree) .monaco-checkbox { align-self: center; margin: 0; margin-inline-end: 8px; }"),
        ("أزرارُ الصفّ في أعلاه", _PHONE + " :is(.quick-input-list-entry-action-bar, .quick-input-tree-entry-action-bar) { align-items: center; margin-top: 0; }"),
        ("أزرارُ الصفّ أصغرُ من هدف اللمس", _PHONE + " :is(.quick-input-list-entry-action-bar, .quick-input-tree-entry-action-bar) .action-label.codicon { align-items: center; justify-content: center; box-sizing: border-box; width: 44px; height: 44px; margin: 0; }"),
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
    access = _flat(_read(os.path.join(_SNAP, "platform", "quickinput", "browser", "quickAccess.ts")))
    opened = access.partition("const picker = disposables.add(this.quickInputService.createQuickPick(")[2].partition("picker.show();")
    assert opened[1] and "picker.value = value;" in opened[0], (
        "المنبعُ لا يضع «>» في لوحة الأوامر قبل أن يفتحها، فلا يظهر نصُّ الحقل الخافت: quickAccess.ts [T917]")
    for f, what, needle in (
        ("platform/quickinput/browser/quickInputService.ts", "لا يضع الحاويةَ في المنضدة نفسِها، فلا تصيبها الورقةُ ولا يوجد الحقل", "container: host.activeContainer,"),
        ("platform/quickinput/browser/quickInputList.ts", "لا يسمّي الاختصار", "$('.quick-input-list-entry-keybinding')"),
        *(("platform/quickinput/browser/" + f, f"لا يسمّي {c} في الصفّ", n) for f, names in _ROW_NAMES.items() for c, n in names.items()),
        ("base/browser/ui/inputbox/inputBox.ts", "لا يضع الحقلَ في غلافه، فلا مكانَ للنصّ الخافت", "const wrapper = dom.append(this.element, $('.ibwrapper'));"),
        ("base/browser/ui/inputbox/inputBox.ts", "لا يسمّي حقلَ النصّ", "this.input = dom.append(wrapper, $(tagName + '.input.empty'));"),
    ):
        assert needle in _flat(_read(os.path.join(_SNAP, *f.split("/")))), f"المنبعُ {what} كما يفترض لوحُ الاختيار السريع: {f} [T366]"
