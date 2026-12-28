# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabPhoneStatus.ts` [PHN-01 · T623]: قراءةُ بنود شريط الحالة وهو مخفيّ، بنصّ الملفّ: لا متصفّحَ في L0.
والمنطقُ في ‏mihrabStatus.ts، يشغّله `tests/apply/phone_status.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabPhoneStatus_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("صفحةُ الحالة على الهاتف: تقرأ بنودَ الشريط من عناصرها وتتبعها، ولا تعمل على الحاسوب ولا والشريطُ ظاهر، ولمسُ البند لمسٌ لعنصره، واسمُ خدمتها ما يبحث عنه L2 [T623]",
       subject="patches/core/mihrabPhoneStatus.ts", reads=["tests/bundle/check_injected.py"])
def _phone_status_wiring():
    src = _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneStatus.ts"))
    flat = re.sub(r"\s+", " ", re.sub(r"(?<!:)//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S)))
    for what, needle in (
        ("تعمل على الحاسوب", "super(); if (!isMobile) { return; }"),
        ("لا تتبع ما يظهر من أجزاء المنضدة", "this._register(layoutService.onDidChangePartVisibility(this.later));"),
        ("لا تجد الشريطَ إن أُنشئ بعدها", "this._register(layoutService.onDidLayoutMainContainer(this.later)); this.read(); }"),
        ("لا تتبع بنودَ الشريط", "observer.observe(bar, { subtree: true, childList: true, characterData: true, attributes: true, attributeFilter: ['class', 'aria-label', 'style'] });"),
        ("تؤخّر القراءةَ ما دام الشريطُ يتغيّر", "later = () => { if (!this.soon.isScheduled()) { this.soon.schedule(); } };"),
        ("لا تشغّل البندَ الذي لُمس", "run: item.tap,"),
        ("تلمس عنصرًا أبدله المنبع، أو صفحتُها فارغة", "this.items = items; const replaced"),
        ("لا تبدأ بمراقبة الشريط", "private read(): void { this.observe(); const items = statusItems("),
        ("لا تخبر بكلّ ما يتغيّر", "const drawn = JSON.stringify([items, replaced, restricted, unread]);"),
        ("تكرّر ما في شريطٍ أظهره صاحبُه", "return this.replaced ? Separator.join("),
        ("تعلّم الرأسَ والشريطُ ظاهر", "get busy(): boolean { return this.replaced && this.items.some(i => i.busy); } get alert(): boolean { return this.replaced && this.items.some(i => i.alert); }"),
        ("لا تعرف أنّ الشريطَ مخفيّ", "const replaced = !this.layoutService.isVisible(Parts.STATUSBAR_PART, mainWindow);"),
        ("تعرض ما فعلُه تلميحٌ مخفيٌّ كأنّه يُلمس", "enabled: statusEnabled(item),"),
        ("تبهت ما وُضع ليُقرأ", "class: statusEnabled(item) ? undefined : MENU_READ_CLASS,"),
        ("الدرعُ مع شريط التنبيه، أو بلا تقييد", "const restricted = replaced && items.some(i => i.id === TRUST_ENTRY) && !this.layoutService.isVisible(Parts.BANNER_PART, mainWindow);"),
        ("لا ترى إشعارًا لم يُقرأ", ":is(.codicon-bell-dot, .codicon-bell-slash-dot)`);"),
        ("لا تعدّ الإشعارات", "this.notificationService instanceof NotificationService ? this.notificationService.model.notifications.length : 0"),
        ("لا تخبر بما تغيّر", "this.drawn = drawn; this.replaced = replaced; this.restricted = restricted; this.unread = unread; this._onDidChange.fire();"),
        ("لا تُسجَّل", "registerSingleton(IMihrabStatusService, MihrabStatusService, InstantiationType.Delayed);"),
    ):
        assert needle in flat, f"صفحةُ الحالة {what}"
    ident = re.search(r"createDecorator<IMihrabStatusService>\('([^']+)'\)", flat).group(1)
    l2 = re.search(r"^_STATUS_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم الخدمة «{ident}»"
