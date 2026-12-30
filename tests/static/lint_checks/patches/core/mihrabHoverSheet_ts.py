# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabHoverSheet.ts` [PHN-01 · T672]: وصلُ لوح التلميح بالمنضدة، بقراءة نصّه: لا متصفّحَ في L0.
ومنطقُ السحب في ‏mihrabSheet.ts ورتبتُه في ‏mihrabShell.ts، يشغّلهما `tests/apply/phone_sheet.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabHoverSheet_ts`.
"""
import os
import re

from lint_checks._framework import M, ROOT, _read, check


@check("لوحُ التلميح: على الهاتف وحدَه، بندٌ في قائمة المحرّر ولوحة الأوامر، ومحتواه من مشاركي المنبع بلا عائمِه، ويغلقه الرجوع [T672]",
       subject="patches/core/mihrabHoverSheet.ts")
def _hover_sheet_wiring():
    src = _read(os.path.join(ROOT, "patches", "core", "mihrabHoverSheet.ts"))
    flat = re.sub(r"\s+", " ", re.sub(r"(?<!:)//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S)))
    for what, needle in (
        ("يسجّل أمرَه وبنودَه على الحاسوب", "if (!isMobile) { return; } this._register(CommandsRegistry.registerCommand(HOVER_SHEET_COMMAND, () => this.show()));"),
        ("بندُه في قائمة المحرّر يظهر على غير الهاتف", "const when = ContextKeyExpr.has(PHONE_CONTEXT); this._register(MenuRegistry.appendMenuItem(MenuId.EditorContext, { command: { id: HOVER_SHEET_COMMAND, title: 'إظهار التلميح' }, group: 'navigation', order: 0, when }));"),
        ("لا يُبلغ من لوحة الأوامر على الهاتف", "this._register(MenuRegistry.appendMenuItem(MenuId.CommandPalette, { command: { id: HOVER_SHEET_COMMAND, title: 'إظهار التلميح' }, when }));"),
        ("لا يغلقه الرجوع، أو برتبةٍ غير رتبته", "this.back = this._register(shell.back.add(BackRank.Hover, () => this.hide()));"),
        ("يُفتح ولا يعلم به الرجوع", "this.visible.set(true); this.back.set(true);"),
        ("يُغلق والرجوعُ يحسبه مفتوحًا، أو يُرسم بعد إغلاقه أثناء التحميل", "private hide(): void { this.request++; const inside = this.sheet.contains(getActiveElement()); this.shown.clear(); this.visible.set(false); this.back.set(false);"),
        ("يُغلق والمؤشّرُ ليس في المحرّر، فلا شريطَ للكلمة المحدَّدة والرجوعُ يخرج من التطبيق [T700]", "if (inside && this.shell.app) { this.shell.read(); this.editor?.focus(); } this.editor = undefined; }"),
        ("يعيد المؤشّرَ إلى محرّرٍ غير الذي عُرض تلميحُه", "this.editor = editor; const word ="),
        ("لا يُغلق بلمسةٍ خارجه، أو تُغلقه نقرةُ لمسٍ بدأ على المقبض", "this._register(addDisposableListener(this.scrim, EventType.CLICK, () => { if (scrimDown) { this.hide(); } scrimDown = false; }));"),
        ("تأخذ لمسةُ الستار التركيزَ قبل إغلاقه، فلا يعود المؤشّرُ إلى المحرّر [T700]", "this._register(addDisposableListener(this.scrim, EventType.MOUSE_DOWN, e => e.preventDefault()));"),
        ("لا يعرف أنّ اللمسَ بدأ على الستار", "this._register(addDisposableListener(this.scrim, EventType.POINTER_DOWN, () => { scrimDown = true; }));"),
        ("يُبقي لمسَ الستار السابق فتُغلقه نقرةُ المقبض", "this._register(addDisposableListener(this.handle, EventType.POINTER_DOWN, () => { scrimDown = false; }));"),
        ("يُضيع التركيزَ بعد لمس المقبض فيفقد قارئُ الشاشة موضعَه", "this.setState(next); this.sheet.focus();"),
        ("يقرّر اللمسةَ والسحبَ بغير sheetAfterRelease", "dragSheet(this.handle, this.sheet, dy => { const before = this.state, next = sheetAfterRelease(before, dy, this.grows);"),
        ("لا يُغلقه سحبُ المقبض، أو يقفز إلى مكانه بعد سحبٍ لا يغيّره [T687]", "if (next === 'closed') { return next; } this.setState(next); this.sheet.focus(); return next === before ? 'same' : 'changed'; }, () => this.hide());"),
        ("بلا الكلمة التي يُعرض تلميحُها، أو لا يسمعها قارئُ الشاشة [T687]", "const word = editor.getModel().getWordAtPosition(position)?.word; this.title.textContent = word ?? 'التلميح'; this.sheet.setAttribute('aria-label', word ? `تلميح ${word}` : 'التلميح');"),
        ("كلمةٌ إنجليزيّةٌ طويلةٌ يُقصّ أوّلُها في رأسه [T687]", "this.title = append(this.handle, $('span.title', { dir: 'auto' }));"),
        ("يكبر ولا يطابق صنفُه ورقتَه، أو لا يقول قارئُ الشاشة حالَه", "this.sheet.classList.toggle('full', state === 'full'); this.fit(); this.resized(); }"),
        ("يكبّره المقبضُ وما فيه ظاهرٌ كلُّه، أو لا يكبّره وهو مقصوص [T687]", "this.grows = full || this.body.scrollHeight > this.body.clientHeight + 1;"),
        ("لا يقول قارئُ الشاشة حالَه [T687]", "if (this.grows) { this.handle.setAttribute('role', 'button'); this.handle.setAttribute('aria-expanded', String(full)); this.handle.setAttribute('aria-label', full ? 'تصغير التلميح' : 'تكبير التلميح'); this.handle.removeAttribute('aria-hidden');"),
        ("يعرض على قارئ الشاشة تكبيرًا لا يكبّر [T687]", "} else { this.handle.setAttribute('role', 'presentation'); this.handle.setAttribute('aria-hidden', 'true'); this.handle.removeAttribute('aria-expanded'); this.handle.removeAttribute('aria-label'); }"),
        ("يغطّي السطرَ الذي يُعرض تلميحُه [T687]", "const hidden = scrollAboveSheet(top, Math.min(bottom, this.sheet.getBoundingClientRect().top), top + line.top, line.height); if (hidden) { this.editor!.setScrollTop(this.editor!.getScrollTop() + hidden); }"),
        ("يمرّر المحرّرَ وهو يملأ الشاشة [T687]", "if (!full && line) {"),
        ("يُفتح نازلًا إن أُغلق والإصبعُ تسحبه [T687]", "private open(store: DisposableStore): void { this.sheet.style.translate = ''; clearNode(this.body);"),
        ("لا يعرف أنّ طولَه تغيّر بعد أن حلّ التلميح [T687]", "if (this.sheet.isConnected) { this.fit(); } })); this._register(size.observe(this.body));"),
        ("يُقاس قبل أن يُعلَّق فلا يُعرف مكانُه [T687]", "this.layoutService.mainContainer.append(this.scrim, this.sheet); this.setState('half');"),
        ("يأخذ مشاركي التلميح من غير المنبع، أو بغير ترتيبه", "HoverParticipantRegistry.getAll() .map(ctor => instantiation.createInstance(ctor, editor)) .sort((a, b) => a.hoverOrdinal - b.hoverOrdinal);"),
        ("يُبقي طلبًا قديمًا يعمل بعد أحدث منه", "store.add(toDisposable(() => tokens.dispose(true)));"),
        ("لا يُفتح حتى يجيب أبطأُ مزوّد", "this.open(store); const computer"),
        ("بلا تلميح اللغة: لا يجمع ما يأتي من مزوّديها", "for await (const part of computer.computeAsync(options, tokens.token)) { parts.push(part); }"),
        ("يرسم تلميحَ موضعٍ سابقٍ فوق الأحدث", "if (request !== this.request) { return; }"),
        ("يأخذ رقمَ الطلب قبل أن يُبطله إغلاقُ اللوح السابق", "this.hide(); const request = this.request;"),
        ("يعطي كلَّ مشاركٍ أجزاءَ غيره", "const own = parts.filter(part => part.owner === participant); if (own.length) { const rendered = store.add(participant.renderHoverParts(context, own));"),
        ("زرّا «+» و«−» فيه لا يعملان: أمرُهما يذهب إلى العائم [T700]", "executeCommand: (id, ...args) => id === INCREASE_HOVER_VERBOSITY_ACTION_ID ? this.detail(HoverVerbosityAction.Increase) : id === DECREASE_HOVER_VERBOSITY_ACTION_ID ? this.detail(HoverVerbosityAction.Decrease) : commands.executeCommand(id, ...args),"),
        ("لا يعرف الجزءَ الذي يوسّعه [T700]", "if (participant instanceof MarkdownHoverParticipant) { this.details.push({ participant, rendered }); }"),
        ("يوسّع جزءًا غير الذي لُمس زرُّه [T700]", "const index = rendered.renderedHoverParts.findIndex(part => part.hoverElement.contains(button)); if (index >= 0) { await participant.updateMarkdownHoverVerbosityLevel(action, index); }"),
        ("يفقد التركيزَ بعد «+»، أو يأخذه وقد أُغلق [T700]", "if (request === this.request) { this.sheet.focus(); } }"),
        ("يبقي ما رُسم في لوحٍ أُغلق [T700]", "this.participants = []; this.details = [];"),
        ("بلا أزرار الإصلاح السريع", "if (statusBar.hasContent) { fragment.append(statusBar.hoverElement); }"),
        ("يسكت حين لا تلميح", "append(this.body, $('div.hover-row.empty')).textContent = 'لا تلميحَ عند المؤشّر.';"),
        ("يقول اختصارًا لا مفتاحَ له على الهاتف [T700]", "const action = statusBar.addAction(options); const label = statusBar.actions.at(-1)?.actionContainer.querySelector('.action > span:last-child'); if (label) { label.textContent = options.label; } return action;"),
        ("لا يُعلَّق في المنضدة", "this.layoutService.mainContainer.append(this.scrim, this.sheet);"),
        ("منتقي الألوان فيه فارغ: لا يُعاد قياسُ المشاركين بعد العرض", "participant.handleResize?.();"),
        ("لا يأخذ التركيزَ فتغطّي لوحةُ الشاشة نصفَه", "this.back.set(true); this.sheet.focus(); }"),
        ("لا يُسجَّل في المنضدة", "registerWorkbenchContribution2(MihrabHoverSheet.ID, MihrabHoverSheet, WorkbenchPhase.AfterRestored);"),
    ):
        assert needle in flat, f"لوحُ التلميح {what}"
    assert "editor.action.showHover" not in flat, "لوحُ التلميح يشغّل ‏editor.action.showHover فيظهر العائمُ فوق الكلمة"
    pinned = sum(rel == "src/vs/editor/contrib/hover/browser/markdownHoverParticipant.ts" and "[T700]" in why for rel, _n, why in M.UPSTREAM_CONTRACTS)
    assert pinned == 2, f"أمرُ «+» و«−» وصفُّهما في المنبع بلا عقديهما [T700] في UPSTREAM_CONTRACTS ({pinned})"
    assert "innerHTML" not in flat, "لوحُ التلميح يكتب ‏innerHTML، والمنضدةُ تمنعه"
