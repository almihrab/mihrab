# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabSuggestStrip.ts` [PHN-01 · T408]: وصلُ شريط الاقتراحات بالمحرّر، بقراءة نصّه: لا متصفّحَ في L0.
وما على أزراره وما يُقبل منها في ‏mihrabSuggest.ts، يشغّله `tests/apply/phone_suggest.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabSuggestStrip_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("شريطُ الاقتراحات: لا يعمل على الحاسوب ولا بلا لوحة شاشة، ولا يأخذ المؤشّرَ من المحرّر، ويختفي مع نافذة المنبع، واسمُه ما يبحث عنه L2 [T408]",
       subject="patches/core/mihrabSuggestStrip.ts", reads=["tests/bundle/check_injected.py", "patches/core/mihrabSuggestStrip.css"])
def _suggest_strip_wiring():
    flat = re.sub(r"\s+", " ", re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, "patches", "core", "mihrabSuggestStrip.ts")), flags=re.S)))
    for what, needle in (
        ("يسجّل مستمعين على الحاسوب", "super(); if (!isMobile) { return; } for (const type"),
        ("يأخذ المؤشّرَ من المحرّر فتُغلق الاقتراحاتُ قبل اللمسة", "for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) { this._register(addDisposableListener(this.element, type, e => e.preventDefault())); }"),
        ("يظهر على جهازٍ لوحيّ، أو بلا لوحة شاشة، أو فارغًا", "const shown = !!this.editor?.hasTextFocus() && this.items.length > 0 && this.shell.keyboard && container.classList.contains(PHONE_CLASS);"),
        ("يُخفي نافذةَ المنبع ولا شريطَ مكانها، أو يتركها فوقه", "container.classList.toggle(SUGGESTING_CLASS, shown); if (!shown) { this.element.remove(); this.drawn = []; return; }"),
        ("لا يتبع لوحةَ المفاتيح", "this._register(shell.onDidChangeKeyboard(this.later));"),
        ("يظهر في حقول المحادثة والإيداع", "if (!controller || editor.isSimpleWidget) { return; }"),
        ("لا يعرف المحرّراتِ التي فُتحت قبله", "for (const editor of codeEditorService.listCodeEditors()) { this.watch(editor); }"),
        ("لا يعرف المحرّراتِ التي تُفتح بعده", "codeEditorService.onCodeEditorAdd(editor => this.watch(editor))"),
        ("يُبقي ما يسمعه من محرّرٍ أُغلق", "this.editors.deleteAndDispose(editor); this.forget(editor);"),
        ("يعرض اقتراحًا لم يطلبه أحد", "if (e.triggerOptions.shy) { return; }"),
        ("لا يعرض ما اقتُرح", "this.editor = editor; this.items = e.completionModel.items.slice(0, SUGGEST_LIMIT);"),
        ("لا يُظهر المختارَ في أوّل قائمة، وTab يقبله", "this.focused = controller.widget.value.getFocusedItem()?.index; this.later();"),
        ("لا يُظهر ما يقبله Tab", "if (this.editor === editor) { this.focused = index; this.later(); }"),
        ("لا يُظهر المختار", "node.setAttribute('aria-current', String(index === this.focused));"),
        ("يبقى بعد نافذة المنبع", "store.add(widget.onDidHide(() => this.forget(editor)));"),
        ("يبقى بعد أن أُلغيت الاقتراحات", "store.add(controller.model.onDidCancel(({ retrigger }) => { if (!retrigger) { this.forget(editor); } }));"),
        ("يُزيل اقتراحاتِ محرّرٍ حين تُغلق في غيره", "private forget(editor: ICodeEditor): void { if (this.editor === editor) {"),
        ("يغطّيه شريطُ التحديد، أو يعود تمريرُه إلى أوّله", "if (container.lastElementChild !== this.element) { append(container, this.element); }"),
        ("يقف في غير مكانه، أو يُبقي اقتراحًا لا يُرى فيقبله Tab أو Enter [T1194]", "if (!placeStrip(this.editor!, this.element, container)) { SuggestController.get(this.editor!)?.cancelSuggestWidget(); }"),
        ("يقف حيث كان بعد أن يتغيّر المحرّر", "store.add(editor.onDidLayoutChange(this.later));"),
        ("يعيد رسمَ أزراره تحت الإصبع", "if (this.drawn !== this.items) { this.drawn = this.items;"),
        ("أزرارُه لا تسمع اللمس", "node.addEventListener(EventType.CLICK, () => this.accept(item, index));"),
        ("يكتب غيرَ ما لُمس", "if (reachSuggestion(widget, index, () => widget.getFocusedItem()?.item === item ? index : undefined)) { controller.acceptSelectedSuggestion(false, false); }"),
        ("لا يُسجَّل في الإقلاع", "registerWorkbenchContribution2(MihrabSuggestStrip.ID, MihrabSuggestStrip, WorkbenchPhase.BlockRestore);"),
    ):
        assert needle in flat, f"شريطُ الاقتراحات {what}"
    css = re.sub(r"\s+", " ", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, "patches", "core", "mihrabSuggestStrip.css")), flags=re.S))
    high = int(re.search(r"\.monaco-workbench > \.mihrab-suggest-strip \{[^}]*? height: (\d+)px;", css).group(1))
    assert ("@media (min-height: 241px) { .mihrab-phone:is(.mihrab-keyboard, :has(> .mihrab-selection-strip)):not(:has(> .mihrab-run-button)) > :is(.notifications-toasts, .notifications-center) { "
            f"margin-bottom: calc(var(--mihrab-phone-bar, 0px) + {high}px); }} }}") in css, "شريطُ الاقتراحات يغطّيه الإشعار، فتقع عليه اللمسةُ وتُغلق لوحةُ المفاتيح"
    ident = re.search(r"static readonly ID = '([^']+)'", flat).group(1)
    l2 = re.search(r"^_SUGGEST_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"
