# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabKeyRow.ts` [PHN-01 · T363]: وصلُ صفّ مفاتيح الشيفرة بالمحرّر، بقراءة نصّه: لا متصفّحَ في L0.
والمفاتيحُ ومنطقُها في ‏mihrabKeys.ts وmihrabPhoneBar.ts، يشغّلهما `tests/apply/phone_keys.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabKeyRow_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("صفُّ مفاتيح الشيفرة: لا يعمل على الحاسوب، ولا يأخذ المؤشّرَ من المحرّر، ويظهر لمن يكتب على هاتفٍ وحدَه، واسمُه ما يبحث عنه L2 [T363]",
       subject="patches/core/mihrabKeyRow.ts", reads=["tests/bundle/check_injected.py"])
def _key_row_wiring():
    src = _read(os.path.join(ROOT, "patches", "core", "mihrabKeyRow.ts"))
    flat = re.sub(r"\s+", " ", re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S)))
    for what, needle in (
        ("يسجّل مستمعين على الحاسوب", "super(); if (!isMobile) { return; } const later"),
        ("لا يسمع لوحةَ المفاتيح أو المؤشّر", "this._register(addDisposableListener(mainWindow, EventType.FOCUS_IN, later)); this._register(addDisposableListener(mainWindow, EventType.FOCUS_OUT, later)); this._register(shell.onDidChangeKeyboard(later));"),
        ("يأخذ المؤشّرَ من المحرّر بالضغط المطوّل فتُغلق اللوحة", "for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) { this._register(addDisposableListener(this.element, type, e => e.preventDefault())); }"),
        ("يظهر بلا لوحة مفاتيح، أو على جهازٍ لوحيّ", "this.shell.keyboard && this.layoutService.mainContainer.classList.contains(PHONE_CLASS) ? this.focusedEditor() : undefined"),
        ("لا يُرسم أو لا يوضع في المنضدة", "this.editor = editor; if (editor) { this.draw(editor.getModel()?.getLanguageId()); if (!wasShown) { append(this.layoutService.mainContainer, this.element); } } else {"),
        ("يظهر فيما لا يُكتب فيه، أو لا يعرف محرّرًا داخل آخر", "const editor = this.codeEditorService.getFocusedCodeEditor(); return editor?.hasTextFocus() && !editor.getOption(EditorOption.readOnly) ? editor : undefined"),
        ("لا يحجز للصفّين مكانَهما", "reservePhoneBar(this.layoutService, OWNER, shown ? KEY_ROW_HEIGHT * (this.more ? 2 : 1) : 0);"),
        ("يدع المؤشّرَ وراء ما قصُر", "this.editor!.revealPositionInCenterIfOutsideViewport(position);"),
        ("لا يحجز مكانَه حين يظهر ويختفي", "this.element.remove(); } this.reserve(shown); }"),
        ("ينقصه صفٌّ أو يراكم مفاتيحَه", "this.drawn = key; this.keys.clear(); this.repeat.clear(); clearNode(this.element); if (this.more) { this.drawRow('.keys.more', secondRow(languageId)); } this.drawRow('.keys', firstRow(languageId)); }"),
        ("مفاتيحُه بلا نصّ", "} else { button.textContent = key.label;"),
        ("مفاتيحُه لا تسمع اللمس", "this.listen(button, key); } }"),
        ("لا يسحب", "if (key.act === 'move') { button.setPointerCapture(e.pointerId); pad = new MovePad(); [x, y] = [e.clientX, e.clientY]; } else if (key.repeat) {"),
        ("يسحب بلا حركة، أو بغير محورها", "for (const step of pad.drag(e.clientX - x, e.clientY - y)) { this.press(step); this.shell.tap(); } [x, y] = [e.clientX, e.clientY];"),
        ("لا يكرّر المضغوط", "store.add(disposableTimeout(again, REPEAT_AFTER));"),
        ("لا تُظهر «أكثر» صفَّه الثاني ثمّ تخفيه", "this.more = key.act === 'move' || !this.more; this.draw(this.editor?.getModel()?.getLanguageId()); this.reserve(!!this.editor); } else if (key.press) { this.press(key.press); } else if (key.type) {"),
        ("لا يخرج بـ‏Tab من القوس، أو يخرج بسهمٍ يرجع في السطر العربيّ", "if (name === 'tab' && this.leavePair(target)) { this.editor!.setSelections(this.editor!.getSelections()!.map(s => Selection.fromPositions(s.getPosition().delta(0, 1)))); return; }"),
        ("ينظر إلى غير ما حول المؤشّر", "const line = model.getLineContent(selection.positionLineNumber), at = selection.positionColumn - 1; return tabLeavesPair(line.slice(0, at), line.slice(at));"),
        ("لا تغيّر لغتُه المفاتيح", "const key = `${languageId} ${this.more}`; if (key === this.drawn) { return; }"),
        ("يكتب الرمزَ بلا إغلاق القوس", "this.editor?.trigger('keyboard', Handler.Type, { text: key.type });"),
        ("يضغط المفتاحَ بغير اختصاره في السياق", "this.keybindingService.dispatchByUserSettingsLabel(name, target);"),
        ("يقفز من الاقتراح أو من موضع القالب بدل أن يقبله", "TAB_TAKEN = ['suggestWidgetVisible', 'inlineSuggestionVisible', 'inlineEditIsVisible', 'hasNextTabstop'];"),
        ("يخرج من القوس والاقتراحُ ظاهر", "!model || TAB_TAKEN.some(key => context.getValue(key))) { return false; }"),
        ("يعدّ آخرَ السحب نقرة، أو يضيع النقرةَ بعده", "addDisposableListener(button, EventType.CLICK, () => { const skip = used; used = false; if (!skip) { this.run(key); }"),
        ("يبقى يكرّر بعد رفع الإصبع", "addDisposableListener(button, EventType.POINTER_UP, () => { used ||= !!pad?.moved; pad = undefined; up(); })"),
        ("يبقى يكرّر بعد أن يختفي", "} else { this.repeat.clear(); this.element.remove(); }"),
        ("يبقى يكرّر بفعلٍ أخفاه", "store.add(disposableTimeout(again, REPEAT_EVERY)); this.run(key);"),
        ("يبقى يكرّر بعد أن يُسحب الصفّ", "'pointercancel', () => { pad = undefined; up(); }"),
        ("لا يُسجَّل في الإقلاع", "registerWorkbenchContribution2(MihrabKeyRow.ID, MihrabKeyRow, WorkbenchPhase.BlockRestore);"),
    ):
        assert needle in flat, f"صفُّ المفاتيح {what}"
    ident = re.search(r"static readonly ID = '([^']+)'", flat).group(1)
    l2 = re.search(r"^_KEYS_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"
