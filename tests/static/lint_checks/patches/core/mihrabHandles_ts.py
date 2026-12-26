# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabHandles.ts` [PHN-01 · T406]: وصلُ مقبضي التحديد بالمحرّر، بقراءة نصّه: لا متصفّحَ في L0.
وحسابُ أماكنهما في ‏mihrabSelection.ts، يشغّله `tests/apply/phone_selection.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabHandles_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("مقبضا التحديد: يتبعان الحرفَ والتمرير، والطرفُ الآخر ثابت، ولا يفرغ المحدَّد، ولا يأخذان المؤشّرَ من المحرّر [T406]",
       subject="patches/core/mihrabHandles.ts")
def _selection_handles_wiring():
    flat = re.sub(r"\s+", " ", re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, "patches", "core", "mihrabHandles.ts")), flags=re.S)))
    for what, needle in (
        ("يأخذان المؤشّرَ من المحرّر فتُغلق لوحةُ المفاتيح", "node, EventType.MOUSE_DOWN, e => e.preventDefault())); this._register(addDisposableListener(node, EventType.POINTER_DOWN, e => { e.preventDefault(); this.grab(end, node, e); }));"),
        ("يُسحبان بإصبعٍ غير التي أمسكت", "if (e.pointerId === this.drag?.pointer) { this.drag.x = e.clientX; this.drag.y = e.clientY; this.follow(); }"),
        ("لا يُفلتان", "for (const type of [EventType.POINTER_UP, 'pointercancel', 'lostpointercapture'])"),
        ("يتحرّك الطرفُ الآخر", "const fixed = this.positionOf(selection, end ? 0 : 1); if (end !== this.active) { editor!.setSelection(Selection.fromPositions(selection.getPosition(), selection.getSelectionStart())); this.active = end; }"),
        ("يفلت المقبضُ إن سبقه الإصبع", "node.setPointerCapture(e.pointerId);"),
        ("يقفز المحدَّدُ إلى ما تحت الإصبع لا ما فوقه", "dx: x - e.clientX, dy: at.y - e.clientY,"),
        ("يغطّي المقبضُ ما يُسأل عنه، أو ينقل الشريطُ النصَّ تحت الإصبع", "this.container.classList.add(HANDLING_CLASS);"),
        ("لا يمرّران عند الحافة والإصبعُ واقف", "if (!step) { this.rest(); } else if (!this.scrolling) { this.scrolling = true; this.edge.cancelAndSet(() => { editor.setScrollTop(editor.getScrollTop() + this.step); this.follow(); }, EDGE_EVERY); } this.step = step;"),
        ("يمرّران تحت الشريط", "floor = Math.min(bottom, this.floor());"),
        ("يحدّدان ما تحت الشريط", "row = Math.min(Math.max(y, top + 1), floor - 1); const hit = held ? undefined : editor.getTargetAtClientPoint(x, row)?.position,"),
        ("ينقلب المحدَّدُ إن جاوز الإصبعُ طرفَ النصّ", "if (text.length > 1000) { return hit; } return hit.with(undefined, 1 + offsetBeside(hit.column - 1, x, y, offset => this.pointOf(editor, new Position(hit.lineNumber, offset + 1)),"),
        ("يقفان في وسط حرفٍ مركّب", "offset => offset < text.length ? offset + nextCharLength(text, offset) : undefined, offset => offset > 0 ? offset - prevCharLength(text, offset) : undefined));"),
        ("يفرغ المحدَّدُ فيختفي المقبضُ من تحت الإصبع", "if (position && !position.equals(drag.fixed) && !position.equals(editor.getPosition()!)) { editor.setSelection(Selection.fromPositions(drag.fixed, position)); }"),
        ("يبقى المحرّرُ يمرّر بعد رفع الإصبع", "private rest(): void { this.edge.cancel(); this.scrolling = false; } private release(): void { this.rest(); this.drag = undefined; this.container.classList.remove(HANDLING_CLASS); }"),
        ("يبقيان حيث كانا والنصُّ يُمرَّر، أو والخطُّ يتبدّل", "store.add(editor.onDidScrollChange(this.later)); store.add(editor.onDidChangeConfiguration(this.later)); store.add(editor.onDidContentSizeChange(this.later));"),
        ("يعلق السحبُ إن أُغلق الملفُّ والإصبعُ عليه", "store.add(editor.onDidChangeModel(() => this.release())); store.add(editor.onDidDispose(() => this.release()));"),
        ("يبقيان في محرّرٍ تركه صاحبُه", "store.add(toDisposable(() => editor.removeOverlayWidget(widget)));"),
        ("يبقى السحبُ والمحرّرُ تبدّل", "this.release(); this.editor = editor;"),
        ("يتبادلان إن قُلب المحدَّد", "return end === this.active ? selection.getPosition() : selection.getSelectionStart();"),
        ("يظهران لسطرٍ خارج المحرّر", "node.style.display = bottom > 0 && bottom <= layout.height ? '' : 'none';"),
        ("يقعان بعيدًا عن الحرف", "node.style.left = `${(caret ? caretLeft(caret.left, layout, rtl) : 0) - HANDLE_REACH}px`;"),
        ("يتطابقان على كلمةٍ عربيّةٍ بين لاتينيّتين", "for (const [i, end] of [first, last].entries()) { const caret = at[end]; at[end] = caret && { ...caret, left: caret.left + shifts[i] }; }"),
        ("يقفز المحدَّدُ حين يُمسك مقبضُ أوّله", "const origin = this.positionOf(selection, end), x = at.x + this.shifts(editor!, selection)[origin.equals(selection.getStartPosition()) ? 0 : 1]; const fixed ="),
        ("لا يُزاح مقبضاه وهما في نقطةٍ واحدة، أو يُقاسان بغير المرسوم", "return boxes.length ? endShifts(start.x, Math.min(...boxes.map(box => box.left)), Math.max(...boxes.map(box => box.right)), editor.getOption(EditorOption.effectiveTextDirection) === 'rtl') : [0, 0];"),
        ("تغيّر المحدَّدَ رجفةُ إصبعٍ أمسك المقبض", "const held = Math.hypot(drag.x - drag.from.x, drag.y - drag.from.y) < HANDLE_SLOP; const y = drag.y + drag.dy, step = held ? 0 : edgeScroll(y, top, floor);"),
        ("لا يعيدان المحدَّدَ إلى ما كان إن عاد الإصبعُ إلى حيث أمسك، أو لا يتبعان الإصبع", "position = held ? drag.origin : hit && this.beside(editor, hit, x, row);"),
        ("يجمدان والإصبعُ خارج حافة المحرّر", "const x = Math.min(Math.max(drag.x + drag.dx, left + 1), right - 1),"),
        ("لا يُعرف حيث أُمسك المقبض", "from: { x: e.clientX, y: e.clientY }, origin, x: e.clientX, y: e.clientY };"),
        ("يُزاحان وهما متفرّقان", "if (!start || !end || start.y !== end.y || Math.abs(start.x - end.x) >= 1) { return [0, 0]; }"),
        ("يُزاحان إلى مرسوم صفٍّ آخر", ".filter(box => box.top < start.y && box.bottom > start.y);"),
        ("يميلان إلى داخل المحدَّد", "const [start, finish] = handleSides(at[first], at[last], rtl);"),
        ("يقرؤهما قارئُ الشاشة، ولا يُسحبان به", "$('.mihrab-selection-handle', { 'aria-hidden': 'true' });"),
    ):
        assert needle in flat, f"مقبضا التحديد {what}"
