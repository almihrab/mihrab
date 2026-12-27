# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabHoverSheet.ts` [PHN-01 · T672]: وصلُ لوح التلميح بالمنضدة، بقراءة نصّه: لا متصفّحَ في L0.
ومنطقُ السحب في ‏mihrabSheet.ts ورتبتُه في ‏mihrabShell.ts، يشغّلهما `tests/apply/phone_sheet.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabHoverSheet_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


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
        ("يُغلق والرجوعُ يحسبه مفتوحًا، أو يُرسم بعد إغلاقه أثناء التحميل", "private hide(): void { this.request++; this.shown.clear(); this.visible.set(false); this.back.set(false); }"),
        ("لا يُغلق بلمسةٍ خارجه، أو تُغلقه نقرةُ لمسٍ بدأ على المقبض", "this._register(addDisposableListener(this.scrim, EventType.CLICK, () => { if (scrimDown) { this.hide(); } scrimDown = false; }));"),
        ("لا يعرف أنّ اللمسَ بدأ على الستار", "this._register(addDisposableListener(this.scrim, EventType.POINTER_DOWN, () => { scrimDown = true; }));"),
        ("يُبقي لمسَ الستار السابق فتُغلقه نقرةُ المقبض", "start = e.clientY; scrimDown = false;"),
        ("يُضيع التركيزَ بعد لمس المقبض فيفقد قارئُ الشاشة موضعَه", "this.setState(next); this.sheet.focus();"),
        ("يُبقي بدايةَ سحبٍ قطعه النظام", "this._register(addDisposableListener(this.handle, 'pointercancel', () => { start = undefined; }));"),
        ("يقرّر اللمسةَ والسحبَ بغير sheetAfterRelease", "const next = sheetAfterRelease(this.state, e.clientY - start);"),
        ("يكبر ولا يطابق صنفُه ورقتَه، أو لا يقول قارئُ الشاشة حالَه", "this.sheet.classList.toggle('full', state === 'full'); this.handle.setAttribute('aria-expanded', String(state === 'full'));"),
        ("يأخذ مشاركي التلميح من غير المنبع، أو بغير ترتيبه", "HoverParticipantRegistry.getAll() .map(ctor => this.instantiationService.createInstance(ctor, editor)) .sort((a, b) => a.hoverOrdinal - b.hoverOrdinal);"),
        ("يُبقي طلبًا قديمًا يعمل بعد أحدث منه", "store.add(toDisposable(() => tokens.dispose(true)));"),
        ("لا يُفتح حتى يجيب أبطأُ مزوّد", "this.open(store); const computer"),
        ("بلا تلميح اللغة: لا يجمع ما يأتي من مزوّديها", "for await (const part of computer.computeAsync(options, tokens.token)) { parts.push(part); }"),
        ("يرسم تلميحَ موضعٍ سابقٍ فوق الأحدث", "if (request !== this.request) { return; }"),
        ("يأخذ رقمَ الطلب قبل أن يُبطله إغلاقُ اللوح السابق", "this.hide(); const request = this.request;"),
        ("يعطي كلَّ مشاركٍ أجزاءَ غيره", "const own = parts.filter(part => part.owner === participant); if (own.length) { store.add(participant.renderHoverParts(context, own)); }"),
        ("بلا أزرار الإصلاح السريع", "if (statusBar.hasContent) { fragment.append(statusBar.hoverElement); }"),
        ("يسكت حين لا تلميح", "append(this.body, $('div.hover-row.empty')).textContent = 'لا تلميحَ عند المؤشّر.';"),
        ("لا يُعلَّق في المنضدة", "this.layoutService.mainContainer.append(this.scrim, this.sheet);"),
        ("منتقي الألوان فيه فارغ: لا يُعاد قياسُ المشاركين بعد العرض", "participant.handleResize?.();"),
        ("لا يأخذ التركيزَ فتغطّي لوحةُ الشاشة نصفَه", "this.back.set(true); this.sheet.focus(); }"),
        ("لا يُسجَّل في المنضدة", "registerWorkbenchContribution2(MihrabHoverSheet.ID, MihrabHoverSheet, WorkbenchPhase.AfterRestored);"),
    ):
        assert needle in flat, f"لوحُ التلميح {what}"
    assert "editor.action.showHover" not in flat, "لوحُ التلميح يشغّل ‏editor.action.showHover فيظهر العائمُ فوق الكلمة"
    assert "innerHTML" not in flat, "لوحُ التلميح يكتب ‏innerHTML، والمنضدةُ تمنعه"
