# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabPinchZoom.ts` [PHN-01 · T407]: وصلُ التكبير بإصبعين باللمس، بقراءة نصّه: لا متصفّحَ في L0.
وكم يكبر الخطُّ في ‏mihrabPinch.ts، يشغّله `tests/apply/phone_mode.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabPinchZoom_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("التكبيرُ بإصبعين: لا يعمل على الحاسوب، ولا يمرّر ولا ينقل المؤشّرَ معه، ويبقى السطرُ بين الإصبعين، ولا يكتب إعدادًا، واسمُه ما يبحث عنه L2 [T407]",
       subject="patches/core/mihrabPinchZoom.ts", reads=["tests/bundle/check_injected.py"])
def _pinch_zoom_wiring():
    flat = re.sub(r"\s+", " ", re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, "patches", "core", "mihrabPinchZoom.ts")), flags=re.S)))
    for what, needle in (
        ("يسجّل مستمعين على الحاسوب", "super(); if (!isMobile) { return; }"),
        ("يسمع بعد المحرّر والطرفيّة، أو لا يملك منعَ التمرير", "first = { capture: true, passive: false };"),
        ("لا يسمع اللمسَ كلَّه", " ".join(f"this._register(addDisposableListener(root, '{t}', (e: TouchEvent) => this.{m}(e), first));"
                                    for t, m in (("touchstart", "start"), ("touchmove", "move"), ("touchend", "end"), ("touchcancel", "end")))),
        ("يعمل بغير إصبعين، أو في غير الشيفرة والطرفيّة", "const surface = e.touches.length === 2 && (e.touches[0].target as Element).closest<HTMLElement>(SURFACES);"),
        ("لا يعرف أين تُقرأ الشيفرة", "const SURFACES = '.editor-instance .monaco-editor, .xterm';"),
        ("يكبّر بإصبعٍ على الشيفرة وأخرى خارجها", "if (!surface || !surface.contains(e.touches[1].target as Element)) { return; }"),
        ("يبدأ من غير الحجم الحاليّ", "this.level = EditorZoom.getZoomLevel(); this.pinch = new Pinch(this.level, this.distance(e));"),
        ("ينقل المؤشّرَ حين تُرفع الإصبعان", "store.add(Gesture.ignoreTarget(surface));"),
        ("يمرّر المحرّرُ وهو يكبر", "if (!this.surface) { return; } e.preventDefault(); e.stopPropagation();"),
        ("يعدّ إصبعًا باقيةً تكبيرًا", "const level = e.touches.length === 2 ? this.pinch?.move(this.distance(e)) : undefined;"),
        ("لا يُرى والإصبعان على الشاشة", "this.surface.style.transform = `scale(${zoomScale(level) / zoomScale(EditorZoom.getZoomLevel())})`;"),
        ("يغطّي ما حوله وهو يكبر", "frame.style.overflow = 'clip';"),
        ("يبقى مكبَّرًا مرّتين بعد الرفع", "surface.style.transform = surface.style.transformOrigin = frame.style.overflow = '';"),
        ("لا يكبّر، أو يضيع السطرَ الذي بين الإصبعين", "if (this.level !== EditorZoom.getZoomLevel()) { EditorZoom.setZoomLevel(this.level); keepPlace?.(); }"),
        ("ينزلق النصُّ بعد الرفع", "surface.ownerDocument.dispatchEvent(new TouchEvent('touchstart', { cancelable: true }));"),
        ("يبتلع ما بعده إن لم يبلغه الرفع", "if (e.touches.length === 1) { this.until.clear(); }"),
        ("يعود يكبّر بعد أن رُفعت إصبع", "e.preventDefault(); this.pinch = undefined; if (!e.touches.length) {"),
        ("يسكت اللمسَ في المحرّر بعده", "if (!e.touches.length) { mainWindow.setTimeout(() => this.until.clear(), 0); }"),
        ("لا يعرف ما بين الإصبعين", "keepPlace = this.placeOf(surface, x, y);"),
        ("يكبّر من غير ما بين الإصبعين", "surface.style.transformOrigin = `${x - left}px ${y - top}px`;"),
        ("يقفز بملفٍّ مُرِّر", "const top = editor.getTopForPosition(at.lineNumber, at.column) - editor.getScrollTop();"),
        ("يعيد غيرَ السطر إلى مكانه", "return () => editor.setScrollTop(editor.getTopForPosition(at.lineNumber, at.column) - top);"),
        ("لا يُسجَّل في الإقلاع", "registerWorkbenchContribution2(MihrabPinchZoom.ID, MihrabPinchZoom, WorkbenchPhase.BlockRestore);"),
    ):
        assert needle in flat, f"التكبيرُ بإصبعين {what}"
    # تغييرُ الخطّ يستبدل عناصرَ الأسطر ومنها ما بدأ عليه اللمس: ما كُبِّر في الحركة وقف بعد أوّل خطوة.
    assert flat.count("EditorZoom.setZoomLevel(") == 1, "التكبيرُ بإصبعين يغيّر الخطَّ والإصبعان على الشاشة، فيقف بعد أوّل خطوة"
    # الإعداداتُ تُزامَن: ما كُتب فيها يكبّر الخطَّ على الحاسوب.
    assert not re.search(r"configurationService|updateValue", flat, re.I), "التكبيرُ بإصبعين يكتب إعدادًا، فيبلغ الحاسوبَ بالمزامنة"
    ident = re.search(r"static readonly ID = '([^']+)'", flat).group(1)
    l2 = re.search(r"^_PINCH_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"
