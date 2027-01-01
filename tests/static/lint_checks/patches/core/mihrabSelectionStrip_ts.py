# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabSelectionStrip.ts` [PHN-01 · T398]: وصلُ شريط التحديد بالمحرّر، بقراءة نصّه: لا متصفّحَ في L0.
وأزرارُه ومكانُه في ‏mihrabSelection.ts، يشغّله `tests/apply/phone_selection.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabSelectionStrip_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("شريطُ التحديد: لا يعمل على الحاسوب، ولا يأخذ المؤشّرَ من المحرّر، ويبقى بعد النسخ حتّى يُلصق، والضغطُ المطوّلُ يحدّد الكلمة، واسمُه ما يبحث عنه L2 [T398]",
       subject="patches/core/mihrabSelectionStrip.ts", reads=["tests/bundle/check_injected.py", "patches/core/mihrabKeyRow.ts"])
def _selection_strip_wiring():
    core = os.path.join(ROOT, "patches", "core")
    flat, row = (re.sub(r"\s+", " ", re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", _read(os.path.join(core, n)), flags=re.S)))
                 for n in ("mihrabSelectionStrip.ts", "mihrabKeyRow.ts"))
    for what, needle in (
        ("يسجّل مستمعين على الحاسوب", ")); if (!isMobile) { return; } for (const button"),
        ("يمرّر بمقبضه إلى حدٍّ غيرِ ما يُرى حين لا يظهر [T1194]", "new SelectionHandles(layoutService.mainContainer, () => this.element.isConnected ? this.element.getBoundingClientRect().top : layoutService.mainContainer.getBoundingClientRect().bottom - phoneBarHeight())"),
        ("لا يعود حين تُغلق لوحةُ المفاتيح [T1194]", "this._register(shell.onDidChangeKeyboard(this.later));"),
        ("يأخذ المؤشّرَ من المحرّر فلا يجد الأمرُ ما يعمل فيه", "for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) { this._register(addDisposableListener(this.element, type, e => e.preventDefault())); }"),
        ("يظهر على جهازٍ لوحيّ", "editor = this.phone && active ? this.editorOf(active) : undefined; this.listen(editor?.hasTextFocus() ? editor : undefined);"),
        ("يظهر في حقول المحادثة والإيداع", "find(e => !e.isSimpleWidget && "),
        ("يأخذ ضغطةً في نافذة المعاينة إلى المحرّر الذي تحتها", "const nearest = node.closest('.monaco-editor'); return this.codeEditorService.listCodeEditors().find(e => !e.isSimpleWidget && e.getDomNode() === nearest);"),
        ("لا يظهر بالتحديد، أو بعد النسخ، أو مع صفحة الأسهم", "(selected || this.waiting || keyRowArrows.get());"),
        ("لا يتبع صفحةَ الأسهم", "keyRowArrows.read(reader); this.later();"),
        ("ينسخ السطرَ خفيةً بلا تحديد", "node.disabled = !stripButtonEnabled(button, selected, writable);"),
        ("يغلقه الرجوعُ وهو من صفّ المفاتيح وحدَه، أو لا يغلقه", "this.back?.set(selected || fits && this.waiting); this.handles.show(selected"),
        ("لا يزيل التحديدَ بالرجوع", "this.waiting = false; const position = this.editor?.getPosition(); if (position) { this.editor!.setPosition(position); } this.update();"),
        ("لا يسمع الضغطَ المطوّل، أو يسمعه من فأرةٍ أو في غير نصّ المحرّر", "this.press.value = e.pointerType === 'touch' && e.isPrimary && isHTMLElement(e.target) && this.phone && e.target.closest(LINES) ? disposableTimeout(() => this.hold(e), HOLD_AFTER) : undefined; this.pressed = e; }, true)"),
        ("يعدّ التمريرَ ضغطًا مطوّلًا", "> HOLD_MOVE) { this.press.clear(); } }, true)"),
        ("يعدّ اللمسةَ ضغطًا مطوّلًا", "for (const type of [EventType.POINTER_UP, 'pointercancel']) { this._register(addDisposableListener(mainWindow, type, () => this.press.clear(), true)); }"),
        ("تفتح لوحةَ المفاتيح بعد الضغط المطوّل", "this.held = true; this.shell.held(); this.shell.tap(); editor.focus();"),
        ("يمحو ما حُدّد إن ضُغط عليه", "if (!editor.getSelections()?.some(s => !s.isEmpty() && s.containsPosition(position))) { editor.setPosition(position); this.selectWord(editor, position, false); }"),
        ("لا يظهر إن ضُغط حيث لا كلمة، فلا يُلصق فيه", "this.waiting ||= !!editor.getSelection()?.isEmpty();"),
        ("يُظهر القائمةَ مع الشريط، أو تمحو تحديدَه نقرةٌ تأتي مع رفع الإصبع", "for (const type of [EventType.CONTEXT_MENU, TouchEventType.Contextmenu, TouchEventType.Tap]) { this._register(addDisposableListener(mainWindow, type, e => { if (this.held) { e.preventDefault(); e.stopPropagation(); } }, true)); }"),
        ("يبتلع النقرةَ التالية", "EventType.POINTER_DOWN, e => { this.held = false;"),
        ("يبقى بعد أن يُكتب أو يُلصق", "store.add(editor.onDidType(done)); store.add(editor.onDidPaste(done));"),
        ("يزول بعد النسخ قبل أن يُلصق", "if (button.command === COPY || button.command === CUT) { this.waiting = true; this.tell(button, button.done!, `${button.done} المحدَّد`); }"),
        ("لا يقول إنّ النسخ نجح", "node.textContent = label; node.classList.add('told'); status(said);"),
        ("يسكت إن كانت الحافظةُ فارغة", "if (button.command === PASTE && this.shell.app && !await this.clipboardService.readText()) { this.tell(button, 'لا نصّ', 'لا نصّ في الحافظة'); return; }"),
        ("يغطّي ما يُحدَّد", "if (by > 0) { editor.setScrollTop(editor.getScrollTop() + by); } return fits; }"),
        ("يغطّي السطرَ الوحيد [T1194]", "fits = stripFits(top, at.top, at.bottom, editor.getOption(EditorOption.lineHeight)); if (fits) { element.style.top = `${top - container.top}px`; } else { element.remove(); }"),
        ("يقف حيث كان بعد أن يتغيّر المحرّر", "store.add(editor.onDidChangeCursorSelection(this.later)); store.add(editor.onDidLayoutChange(this.later));"),
        ("يغطّي صفَّ المفاتيح", "const floor = container.bottom - phoneBarHeight(), top = stripTop(at.top, at.bottom, floor);"),
        ("لا يزيد «كلمة» كلمةً، أو ينقصها في السطر العربيّ [T497]", "editor.setSelections(editor.getSelections()!.map(s => Selection.fromPositions(s.getSelectionStart(), WordOperations.moveWordRight(separators, model, s.getPosition(), WordNavigationType.WordEnd))));"),
        ("يحدّد بعد «كلمة» غيرَ الأقرب", "near ? nearestWord(column, model.getLineMaxColumn(lineNumber), wordAt) : wordAt(column);"),
        ("بلا «تحديد الكلّ» في المزيد، أو هو على الحاسوب كذلك", "when: MihrabPhoneContext, command: { id: 'editor.action.selectAll', title: 'تحديد الكلّ' } });"),
        ("بلا «تعليق» في المزيد، أو هو على الحاسوب كذلك", "when: ContextKeyExpr.and(MihrabPhoneContext, EditorContextKeys.writable), command: { id: 'editor.action.commentLine', title: 'تعليق السطر أو إلغاؤه' } });"),
        ("لا يُسجَّل في الإقلاع", "registerWorkbenchContribution2(MihrabSelectionStrip.ID, MihrabSelectionStrip, WorkbenchPhase.BlockRestore);"),
        ("أزرارُه لا تسمع اللمس", "this._register(addDisposableListener(node, EventType.CLICK, () => this.run(button)));"),
        ("لا ينفّذ زرُّه أمرَه", "await this.commandService.executeCommand(button.command); if"),
        ("لا تعمل «كلمة»، أو لا تبلغ الأقرب", "if (!button.command) { this.selectWord(editor, editor.getPosition()!, true); return; }"),
        ("يجد الكلمةَ ولا يحدّدها", "if (word) { editor.setSelection({ startLineNumber: lineNumber, startColumn: word.startColumn, endLineNumber: lineNumber, endColumn: word.endColumn }); }"),
        ("لا يجيب زرَّ الرجوع", "shell.back.add(BackRank.Selection, () => this.leave())"),
        ("يحدّد بلمسةٍ أو بتمرير، أو لا يحدّد بالضغط المطوّل", "const HOLD_AFTER = 500, HOLD_MOVE = 10;"),
        ("لا يعرف نصَّ المحرّر", "const LINES = '.monaco-editor .lines-content';"),
        ("يحدّد غيرَ ما تحت الإصبع", "position = editor?.getTargetAtClientPoint(clientX, clientY)?.position; if (!editor || !position) { return; }"),
        ("لا يظهر بعد الضغط المطوّل", "this.waiting ||= !!editor.getSelection()?.isEmpty(); this.update(); }"),
        ("لا يُرسم، أو لا يوضع", "if (!this.element.isConnected) { append(this.layoutService.mainContainer, this.element); } const fits = placeStrip(this.editor!, this.element, this.layoutService.mainContainer);"),
        ("بلا مقبضين، أو معهما تحت مؤشّراتٍ كثيرة [T406]", "this.handles.show(selected && this.editor!.getSelections()!.length === 1 ? this.editor : undefined); }"),
        ("يختفي ويبقى مقبضاه [T406]", "if (!shown) { this.back?.set(false); this.handles.show(undefined); this.element.remove(); return; }"),
        ("يغطّي مقبضَ ما حُدِّد [T406]", "handle = fits && !selection.isEmpty() ? HANDLE_HEIGHT : 0; const edge"),
        ("ينقل النصَّ تحت إصبعٍ يسحب مقبضًا [T406]", "if (within.classList.contains(HANDLING_CLASS)) { return fits; }"),
        ("لا يقف حيث حُسب", "element.style.top = `${top - container.top}px`;"),
        ("يُبقي السطرَ تحت صفّ المفاتيح حيث لا شريط [T1194]", "const edge = fits ? top : floor; const by = cursor && edge < at.bottom && cursor.top < at.height ? stripScroll(cursor.top, cursor.height, handle, edge - at.top) : 0;"),
        ("يعمل على غير الهاتف", "return this.layoutService.mainContainer.classList.contains(PHONE_CLASS);"),
        ("لا يعرف أنّ شيئًا محدَّد", "const selected = !!this.editor && !this.editor.getSelection()?.isEmpty();"),
        ("يقصّ فيما لا يُكتب فيه", "const writable = !this.editor!.getOption(EditorOption.readOnly);"),
        ("لا يعرف محرّرَه", "this.editor = editor; const store = this.listening.value = new DisposableStore();"),
        ("يبقى بعد اللصق والكتابة", "const done = () => { this.waiting = false; this.later(); };"),
        ("يبقى «نُسخ» على زرّه، أو يزول قبل أن يُقرأ", "store.add({ dispose: () => { node.textContent = button.label; node.classList.remove('told'); } }); store.add(disposableTimeout(() => this.told.clear(), DONE_FOR));"),
        ("لا يُرى «نُسخ»", "const DONE_FOR = 2000;"),
        ("يضيع من نسخ وفتح ملفًّا آخر", "store.add(editor.onDidChangeModel(this.later));"),
        ("لا يُعاد حسابُه بعد كتابةٍ أو صفٍّ ثانٍ", "private readonly later = () => { this.frame.value = scheduleAtNextAnimationFrame(mainWindow, () => this.update()); };"),
        ("يقرأ قارئُ الشاشة «سطر» وحدَها", "{ tabIndex: -1, 'aria-label': button.name }, button.label));"),
    ):
        assert needle in flat, f"شريطُ التحديد {what}"
    assert "export const keyRowArrows = observableValue<boolean>(" in row and "keyRowArrows.set(arrows, undefined);" in row, "صفُّ المفاتيح لا يخبر شريطَ التحديد بصفحة أسهمه"
    ident = re.search(r"static readonly ID = '([^']+)'", flat).group(1)
    l2 = re.search(r"^_STRIP_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"
