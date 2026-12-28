# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabPhoneNav.ts` [PHN-01 · T399]: وصلُ التنقّل السفليّ بالمنضدة، بقراءة نصّه: لا متصفّحَ في L0.
والوجهاتُ ومنطقُها في ‏mihrabNav.ts وmihrabPhoneBar.ts، يشغّلهما `tests/apply/phone_nav.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabPhoneNav_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("التنقّلُ السفليّ: لا يعمل على الحاسوب، ولا يأخذ المؤشّرَ من المحرّر، ويغيب حين تُفتح لوحةُ الشاشة، ويحلّ محلّ شريط النشاط، واسمُه ما يبحث عنه L2 [T399]، و«المزيد» يفتح قائمتَه ويشغّل ما يُختار [T671]",
       subject="patches/core/mihrabPhoneNav.ts", reads=["tests/bundle/check_injected.py", "patches/core/mihrabPhone.ts", "patches/core/mihrabNav.ts", "patches/core/mihrabMenuSheet.css", "patches/core/mihrabPhoneNav.css"])
def _phone_nav_wiring():
    src = _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneNav.ts"))
    flat = re.sub(r"\s+", " ", re.sub(r"(?<!:)//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S)))
    for what, needle in (
        ("يسجّل مستمعين على الحاسوب", "super(); if (!isMobile) { return; }"),
        ("يأخذ المؤشّرَ من المحرّر فتُفتح لوحةُ الشاشة أو تُغلق", "for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) { this._register(addDisposableListener(this.element, type, e => e.preventDefault())); }"),
        ("لا يسمع لوحةَ المفاتيح", "this._register(shell.onDidChangeKeyboard(update));"),
        ("لا يعيد رسمَ وجهاته في التطبيق", "this._register(shell.onDidConnect(() => { this.draw(); update(); }));"),
        ("لا يتبع ما يُفتح ويُغلق", "this._register(layoutService.onDidChangePartVisibility(update)); this._register(status.onDidChange(update)); this._register(layoutService.onDidLayoutMainContainer(update)); this._register(paneCompositeService.onDidPaneCompositeOpen(update)); this._register(paneCompositeService.onDidPaneCompositeClose(update));"),
        ("يظهر مع لوحة الشاشة، أو على جهازٍ لوحيّ", "const shown = !this.shell.keyboard && this.layoutService.mainContainer.classList.contains(PHONE_CLASS);"),
        ("لا يحجز مكانَه أو لا يتركه", "reservePhoneBar(this.layoutService, OWNER, shown ? side ? NAV_SIDE_WIDTH : NAV_HEIGHT : 0, side ? 'right' : 'bottom');"),
        ("يبقى في الأسفل والهاتفُ بالعرض، أو لا يعود إليه [T409]", "side = isSideBySide(width, height); if (shown !== this.shown || side !== this.side) { this.shown = shown; this.side = side; this.element.classList.toggle('side', side);"),
        ("يحجز من الأسفل عند الفتح والهاتفُ بالعرض: المنضدةُ لم توضع في الصفحة بعد ومقاسُها صفر [T409]", "const { width, height } = box.width ? box : { width: mainWindow.innerWidth, height: mainWindow.innerHeight }, side = isSideBySide(width, height);"),
        ("بلا اسمٍ لأزراره حين تغيب تسمياتُها [T409]", "'data-id': item.id, 'aria-label': item.label, "),
        ("لا يعلّم الوجهةَ الحاليّة لقارئ الشاشة", "button.setAttribute('aria-current', 'page');"),
        ("لا يعلّم الوجهةَ الحاليّة للعين", "button.classList.toggle('on', on);"),
        ("بلا اسمٍ لقارئ الشاشة", "$('nav.mihrab-phone-nav', { 'aria-label': 'التنقّل' })"),
        ("لا يرتجّ اللمسُ في التطبيق", "private run(item: INavItem): void { this.shell.tap();"),
        ("وجهاتُه لا تتبع التطبيق", "this.items = navItems(this.shell.app);"),
        ("يكتب في الصفحة نصًّا تمنعه المنضدة", "mainWindow.document.createElementNS(SVG, tag)"),
        ("لا يُغلق ما فتحه", "if (action === 'closeSidebar') { this.layoutService.setPartHidden(true, Parts.SIDEBAR_PART); } else if (action === 'closePanel') { this.layoutService.setPartHidden(true, Parts.PANEL_PART); } else { this.commandService.executeCommand(item.command); }"),
        ("لا يُسجَّل في الإقلاع", "registerWorkbenchContribution2(MihrabPhoneNav.ID, MihrabPhoneNav, WorkbenchPhase.BlockRestore);"),
        ("لا يسجّل أمرَ «المزيد» فلمستُه لا تفعل شيئًا [T671]", "this._register(CommandsRegistry.registerCommand(MORE_COMMAND, () => this.more()));"),
        ("لا يقدّم «فتح مجلد» حين لا مجلّد [T671]", "const folder = this.contextService.getWorkbenchState() !== WorkbenchState.EMPTY;"),
        ("يعرض في «المزيد» بنودَ غير ما فيه، التطبيقِ أو المتصفّح [T671]", "const app = this.shell.app;"),
        ("يعرض في «المزيد» أمرًا لا يسجّله المنبع [T671]", "const items = moreItems(app, folder, id => !!CommandsRegistry.getCommand(id), "),
        ("الإشعاراتُ بلا بندٍ وشريطُ الحالة مخفيّ، أو ببندٍ وهو ظاهر [T623]", "this.status.replaced ? this.status.notifications : undefined);"),
        ("لا يُرى أنّ إشعارًا لم يُقرأ [T623]", "more?.classList.toggle('unread', this.status.unread);"),
        ("لا يُسمع أنّ إشعارًا لم يُقرأ [T623]", "more?.setAttribute('aria-label', this.status.unread ? 'المزيد، وفيه إشعارات جديدة' : 'المزيد');"),
        ("لا يعرض «المزيد» لوحًا ببنود moreItems وفواصلها [T681]", "this.sheet(moreRows<IAction>(items, ({ command, label, icon }) => {"),
        ("لا يشغّل ما يُختار من «المزيد» [T671]", ": toAction({ id: command, label, class: cssClass, run: () => this.commandService.executeCommand(command) }); }, () => new Separator()));"),
        ("بنودُ «المزيد» بلا أيقونات [T681]", "const cssClass = `${MENU_ICON_CLASS} codicon codicon-${icon}`;"),
        ("«كل القوائم» لا تُفتح [T681]", "return command === ALL_MENUS ? new SubmenuAction(command, label, this.menubar(), cssClass)"),
        ("أسماءُ «كل القوائم» بالإنجليزيّة [T681]", "typeof title === 'object' && title.mnemonicTitle ? new SubmenuAction(action.id, mnemonicMenuLabel(title.mnemonicTitle, true), action.actions) : action;"),
        ("«الحساب» لا يُفتح [T681]", "this._register(CommandsRegistry.registerCommand(ACCOUNT_COMMAND, () => this.account()));"),
        ("«الحساب» لا يقرأ الحسابات [T681]", "await phoneAccounts(auth.getProviderIds(), INTERNAL_AUTH_PROVIDER_PREFIX, id => auth.getProvider(id).label, id => auth.getAccounts(id));"),
        ("«تسجيل الخروج» لا يخرج من حسابه [T681]", "executeCommand('_signOutOfAccount', { providerId, accountLabel })"),
        ("«الإضافات الموثوقة» لا تُفتح لحسابها [T681]", "executeCommand('_manageTrustedExtensionsForAccount', { providerId, accountLabel })"),
        ("«الحساب» بلا ما يضعه المنبعُ والإضافات [T681]", "const others = this.actions(MenuId.AccountsContext);"),
        ("«الحساب» لا يُفتح حين لا حساب [T681]", "this.sheet(all.length ? all : [toAction({ id: 'mihrab.phone.account.none',"),
        ("«الحساب» بلا اسمٍ فوقه [T681]", "enabled: false, run: () => { } })], 'الحساب'); }"),
        ("لا يعطي اللوحَ اسمَه [T681]", "const menu: IPhoneMenuDelegate = { phoneTitle,"),
        ("زرُّ «المزيد» لا يقول إنّه يفتح قائمة [T682]", "if (item.command === MORE_COMMAND) { button.setAttribute('aria-haspopup', 'menu'); button.setAttribute('aria-expanded', 'false'); }"),
        ("زرُّ «المزيد» لا يقول أمفتوحةٌ قائمتُه [T682]", "button.setAttribute('aria-expanded', 'true'); const menu: IPhoneMenuDelegate = {"),
        ("زرُّ «المزيد» يقول إنّ قائمتَه مفتوحةٌ بعد إغلاقها [T682]", "onHide: () => button.setAttribute('aria-expanded', 'false'),"),
        ("لوحُ «المزيد» يغطّي زرَّه: اللمسةُ الثانية تشغّل بندًا [T682]", "getMenuClassName: () => ABOVE_NAV_CLASS,"),
    ):
        assert needle in flat, f"التنقّلُ السفليّ {what}"
    above = re.search(r"const ABOVE_NAV_CLASS = '([^']+)';", flat).group(1)
    height, side = (re.search(rf"^export const {name} = (\d+);$", _read(os.path.join(ROOT, "patches", "core", "mihrabNav.ts")), re.M).group(1) for name in ("NAV_HEIGHT", "NAV_SIDE_WIDTH"))
    sheet = re.sub(r"\s+", " ", _read(os.path.join(ROOT, "patches", "core", "mihrabMenuSheet.css")))
    assert f".mihrab-menu-sheet.{above} {{ bottom: {height}px !important; }}" in sheet, "لوحُ «المزيد» ليس فوق الشريط السفليّ بارتفاعه: يغطّي زرَّه أو يبتعد عنه [T682]"
    assert f".monaco-workbench:has(> .mihrab-phone-nav.side) > .context-view.mihrab-menu-sheet.{above} {{ bottom: 0 !important; right: {side}px !important; width: auto !important; }}" in sheet, "لوحُ «المزيد» والهاتفُ بالعرض ليس بجانب العمود: يغطّي زرَّه أو يبقى تحته فراغ [T409، T682]"
    nav = re.sub(r"\s+", " ", _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneNav.css")))
    assert '.mihrab-phone-nav > button[aria-expanded="true"] .icon { background: color-mix(' in nav, "زرُّ «المزيد» لا يُرى مفتوحًا [T682]"
    assert "innerHTML" not in flat, "التنقّلُ السفليّ يكتب ‏innerHTML، والمنضدةُ تمنعه"
    ident = re.search(r"static readonly ID = '([^']+)'", flat).group(1)
    l2 = re.search(r"^_NAV_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"
    phone = _read(os.path.join(ROOT, "patches", "core", "mihrabPhone.ts"))
    assert re.search(r"^\t'workbench\.activityBar\.location': 'hidden',$", phone, re.M), "شريطُ النشاط يبقى على الهاتف بجانب التنقّل السفليّ"
