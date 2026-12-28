# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabMenuSheet.ts` وورقتِه [PHN-01 · T366]: وصلُ لوح القوائم بخدمة المنبع، بقراءة نصّه: لا متصفّحَ في L0.
والانتقالُ بين صفحات اللوح في ‏PhoneMenuPages (‏mihrabPhone.ts)، يشغّله `tests/apply/phone_mode.test.mjs`؛ وهنا ما يعطيه إيّاه
الوصل، وما يفترضه من المنبع في اللقطة، وأنّ الورقةَ تصيب الأصنافَ التي يضعها. وتسجيلُ الخدمة في فحص `build/patch_phone_mode.py`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabMenuSheet_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check

_CORE = os.path.join(ROOT, "patches", "core")
_SNAP = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs")


def _flat(src):
    return re.sub(r"\s+", " ", re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S)))


@check("لوحُ القوائم: على الهاتف وحدَه، بلا بنودٍ مكرّرة ولا ‏shadow DOM، وصاحبُ القائمة لا يُخبَر بانتقالٍ بين صفحتين [T366]",
       subject="patches/core/mihrabMenuSheet.ts")
def _menu_sheet_wiring():
    flat = _flat(_read(os.path.join(_CORE, "mihrabMenuSheet.ts")))
    for what, needle in (
        ("يعمل على غير الهاتف، أو لا يمرّر القائمةَ كما هي", "if (!this.keys.getContextKeyValue(PHONE_CONTEXT)) { super.showContextMenu(delegate); return; }"),
        ("لا يفتح القائمةَ الفرعيّة صفحةً", "children: item => item instanceof SubmenuAction ? item.actions : undefined,"),
        ("بندُ الفرعيّة فيه بلا اسمها، أو يُلمس وهو معطّل", "toAction({ id: item.id, label: item.label, enabled: item.enabled, class: item.class?.startsWith(MENU_ICON_CLASS) ? `${LINK_CLASS} ${item.class}` : LINK_CLASS, run })"),
        ("صفحةُ الفرعيّة فيه بلا رجوع", "back: (parent, run) => [toAction({ id: 'mihrab.phone.menuBack', label: `رجوع من «${parent.label.replace(/\\.{3}$/, '')}»`, class: BACK_CLASS, run }), new Separator()],"),
        ("يكرّر بنودَ قائمةٍ لها معرّف", "super.showContextMenu({ ...menu, menuId: undefined, getActions: () => [...rows],"),
        ("لا يعلم بالبند قبل أن تُخفى القائمة", "actionRunner, getAnchor:"),
        ("لا تبلغ ورقتُه قائمةَ المحرّر (‏shadow DOM)", "domForShadowRoot: undefined, useWindowContainerForShadowRoot: undefined,"),
        ("تبقى الصفحةُ السابقة تحت التالية بحركة الإغلاق", "closeAnimation: undefined,"),
        ("بلا صنف الورقة، أو يُسقط صنفَ صاحب القائمة", "getMenuClassName: () => `${menu.getMenuClassName?.() ?? ''} ${SHEET_CLASS}`.trim(),"),
        ("يخبر صاحبَ القائمة بالإغلاق وهو ينتقل بين صفحتين، أو لا يخبره حين تُغلق", "onHide: didCancel => { if (!pages.moving) { open = undefined; store.dispose(); menu.onHide?.(didCancel); } },"),
        ("يعلّم غيرَ بنده: الفواصلُ تُعدّ", "rows.filter(row => !(row instanceof Separator)).forEach((row, i) => {"),
        ("لا يميّز بندَي الانتقال", "if (kind === LINK_CLASS || kind === BACK_CLASS || kind === MENU_READ_CLASS) { item?.classList.add(kind); }"),
        ("لا يقول لقارئ الشاشة إنّ البندَ يفتح قائمة", "if (kind === LINK_CLASS) { item?.setAttribute('aria-haspopup', 'menu'); }"),
        ("لا يرسم أيقوناتِ «المزيد»، أو يقرؤها قارئُ الشاشة", "if (icon) { item?.prepend($('span', { class: icon, 'aria-hidden': 'true' })); }"),
        ("لا يختصر قائمةَ المستكشف، أو يختصر غيرَها", "const explorer = 'menuId' in delegate && delegate.menuId === MenuId.ExplorerContext; const actions = explorer ? phoneExplorerMenu<IAction>(all, {"),
        ("يعطي «المزيد...» بندًا لا يُفتح", "more: items => new SubmenuAction('mihrab.phone.menuMore', PHONE_EXPLORER_MENU.more, items),"),
        ("لا يقول لأيّ ملفٍّ القائمة، أو يُسقط اسمًا أعطاه صاحبُها", "const title = explorer ? this.title(menu, delegate.menuActionOptions?.arg) : 'phoneTitle' in delegate ? delegate.phoneTitle : undefined;"),
        ("يسمّي ملفًّا واحدًا والمحدَّدُ أكثر", "if (Array.isArray(selected) && selected.length > 1) { return `المحدد: ${selected.length}`; } return URI.isUri(resource) ? basename(resource) : undefined;"),
        ("لا يعود به زرُّ الجهاز صفحة", "export function phoneMenuBack(): boolean { return !!open?.back(); }"),
        ("لا يعرف زرُّ الجهاز صفحتَه، أو لا تُخفى", "hide: () => this.views.hideContextView(false), show: rows => { open = pages;"),
        ("لا ينتهي في نصف بندٍ حين يطول", "const max = Math.floor(mainWindow.innerHeight * SHEET_MAX) - GRIP_HEIGHT - (title ? TITLE_HEIGHT : 0); "
         "this.views.getContextViewElement().style.setProperty(MENU_HEIGHT, `${menuPeek(rows.map(row => row instanceof Separator), max) ?? max}px`);"),
        ("بلا رأسٍ في صفحاته", "}); this.head(title); },"),
        ("لا يسمع قارئُ الشاشة اسمَ ما فُتحت له", "view.querySelector('[role=\"menu\"]')?.setAttribute('aria-label', title);"),
        ("يُغلق حين يُلمس رأسُه: يأخذ التركيزَ من القائمة", "addDisposableListener(head, EventType.MOUSE_DOWN, e => e.preventDefault());"),
        ("مقبضُه لا يُسحب فيُغلق", "if (from !== undefined && sheetAfterDrag('half', e.clientY - from) === 'closed') { close(); }"),
        ("سحبُ مقبضه لا يغلق القائمة", "dragToClose(head, () => this.views.hideContextView(true));"),
        ("لا يعلم الانتقالَ من الإغلاق", "store.add(actionRunner.onWillRun(e => pages.willRun(e.action))); pages.show(actions);"),
    ):
        assert needle in flat, f"لوحُ القوائم {what} [T366]"


@check("لوحُ القوائم: ورقتُه تصيب أصنافَه، وما يفترضه من المنبع ما زال فيه: الإخفاءُ قبل التشغيل، والصنفُ على الحاوية، والستار [T366]",
       subject="patches/core/mihrabMenuSheet.css",
       reads=["patches/core/mihrabMenuSheet.ts", *("tests/apply/snapshot/src/vs/" + f for f in (
           "platform/contextview/browser/contextMenuHandler.ts", "platform/contextview/browser/contextMenuService.ts",
           "base/browser/ui/contextview/contextview.ts", "base/browser/ui/menu/menu.ts", "workbench/contrib/files/browser/views/explorerView.ts")),
              "patches/core/mihrabPhone.ts", "patches/core/mihrabPhone.css"])
def _menu_sheet_upstream():
    css = _flat(_read(os.path.join(_CORE, "mihrabMenuSheet.css")))
    names = dict(re.findall(r"^(?:export )?const (\w+_CLASS) = '([^']+)';$", _read(os.path.join(_CORE, "mihrabMenuSheet.ts")), re.M))
    for rule in (".monaco-workbench > .context-view.{SHEET_CLASS} { top: auto !important; bottom: 0 !important; left: 0 !important; right: 0 !important; width: 100% !important; max-width: 640px; margin-inline: auto; }",
                 ".{SHEET_CLASS} > .context-view-block {", ".{SHEET_CLASS} .monaco-menu { max-width: none; max-height: var(--mihrab-menu-height, 75vh) !important; border: none; }",
                 ".{SHEET_CLASS} .{LINK_CLASS}::after {", ".{SHEET_CLASS} .{BACK_CLASS}::before {", ".{SHEET_CLASS} .monaco-menu .action-menu-item > .{MENU_ICON_CLASS} {",
                 ".{SHEET_CLASS} .monaco-menu .monaco-action-bar .action-item.disabled .{MENU_READ_CLASS} > .action-label { color: color-mix(in srgb, var(--vscode-menu-foreground) 75%, transparent); }"):
        rule = re.sub(r"\{(\w+_CLASS)\}", lambda m: names[m.group(1)], rule)
        assert rule in css, f"ورقةُ لوح القوائم بلا «{rule}»: القائمةُ عند المؤشّر، أو بلا ستارٍ أو سهم [T366]"
    ts = _read(os.path.join(_CORE, "mihrabMenuSheet.ts"))
    for const, rule in (("GRIP_HEIGHT", ".mihrab-menu-head > .grip { display: grid; place-items: center; height: %spx; }"),
                        ("TITLE_HEIGHT", ".mihrab-menu-head > .title { box-sizing: border-box; height: %spx;")):
        assert rule % re.search(rf"^const {const} = (\d+);$", ts, re.M).group(1) in css, f"{const} في mihrabMenuSheet.ts غيرُ ارتفاعه في الورقة: آخرُ القائمة خارج الشاشة [T366]"
    assert "overflow: hidden; font-size: calc(13px * var(--mihrab-text-scale, 1)); font-weight: 600;" in css, "اسمُ ما فُتحت له القائمةُ لا يكبر مع بنودها [T366]"
    assert ".mihrab-menu-head { touch-action: none; }" in css, "سحبُ المقبض يقطعه تمريرُ المتصفّح [T366]"
    read = lambda f: _flat(_read(os.path.join(_SNAP, *f.split("/"))))  # noqa: E731
    handler = read("platform/contextview/browser/contextMenuHandler.ts")
    for what, needle in (
        ("لا يضع صنفَ القائمة على حاويتها", "if (className) { container.className += ' ' + className; }"),
        ("لا يضع الستارَ في الحاوية", "this.block = container.appendChild($('.context-view-block'));"),
        ("لا يُخفي القائمةَ قبل أن يشغّل البند", "actionRunner.onWillRun(evt => this.onActionRun(evt, !delegate.skipTelemetry), this, menuDisposables);"),
        ("لا يشغّل بمشغّل صاحبها", "const actionRunner = delegate.actionRunner || menuDisposables.add(new ActionRunner());"),
    ):
        assert needle in handler, f"المنبعُ {what} كما يفترض لوحُ القوائم: contextMenuHandler.ts [T366]"
    assert re.search(r"private onActionRun\([^)]*\): void \{ (?:(?!private ).)*?this\.contextViewService\.hideContextView\(false\); \}", handler), (
        "المنبعُ لا يُخفي القائمةَ حين يبدأ البند: الصفحةُ التالية تُفتح ثمّ تُخفى [T366]")
    service = read("platform/contextview/browser/contextMenuService.ts")
    assert "const { menuId, menuActionOptions, contextKeyService } = delegate; return { ...delegate, getActions: () => {" in service, (
        "المنبعُ يجمع بنودَ المعرّف بغير ما يفترضه لوحُ القوائم: contextMenuService.ts [T366]")
    assert "this.view.style.left = `${left - positioningOrigin.left}px`;" in read("base/browser/ui/contextview/contextview.ts"), (
        "المنبعُ لا يكتب موضعَ القائمة في سطر النمط: راجع ‏!important في mihrabMenuSheet.css [T366]")
    menu = read("base/browser/ui/menu/menu.ts")
    assert "this.item = append(this.element, $('a.action-menu-item'));" in menu, "صنفُ البند في المنبع تغيّر: لا سهمَ على بندَي الانتقال [T366]"
    # التعليمُ بترتيب البنود بلا الفواصل: فلو حذف المنبعُ غيرَ الفواصل، أو صار الفاصلُ ‏action-menu-item، انزاح السهمُ إلى بندٍ آخر.
    assert ("actions = actions.filter((a, idx) => { if (options.submenuIds?.has(a.id)) { console.warn(`Found submenu cycle: ${a.id}`); return false; } "
            "if (a instanceof Separator) { if (idx === actions.length - 1 || idx === 0) { return false; } const prevAction = actions[idx - 1]; "
            "if (prevAction instanceof Separator) { return false; } } return true; });") in menu, "المنبعُ يحذف من القائمة غيرَ الفواصل الزائدة: السهمُ على غير بنده [T366]"
    separator = menu.split("class MenuSeparatorActionViewItem extends ActionViewItem {")
    assert len(separator) == 2 and "action-menu-item" not in separator[1].split(" } }")[0], "فاصلُ المنبع صار بندًا: السهمُ على غير بنده [T366]"
    # قائمةُ المستكشف تُعرف بمعرّفها، ويُؤخذ اسمُ ملفّها من ‏arg، وعددُ المحدَّد من ‏getActionsContext: لو تغيّر واحدٌ منها عادت الطويلةُ أو ضاع الاسمُ بلا خطأ.
    explorer = read("workbench/contrib/files/browser/views/explorerView.ts")
    for what, needle in (
        ("لا يفتح قائمةَ المستكشف بمعرّفها: تعود القائمةُ الطويلة", "this.contextMenuService.showContextMenu({ menuId: MenuId.ExplorerContext,"),
        ("لا يعطي القائمةَ عنوانَ ملفّها: الرأسُ بلا اسم", "menuActionOptions: { arg, shouldForwardArgs: true },"),
        ("عنوانُ القائمة فيه ليس عنوانَ الصفّ", "arg = compressedControllers?.length ? compressedControllers[0].current.resource : stat.resource;"),
        ("لا يعطي القائمةَ عناوينَ المحدَّد: الرأسُ لا يعدّها", "getActionsContext: () => stat && selection && selection.indexOf(stat) >= 0 ? selection.map((fs: ExplorerItem) => fs.resource) : stat instanceof ExplorerItem ? [stat.resource] : []"),
    ):
        assert needle in explorer, f"المنبعُ {what}: explorerView.ts [T366]"
    # نصفُ البند الأخير يُحسب من ارتفاعاتٍ لا يقيسها: البندُ من ورقة الهاتف، والفاصلُ (خطٌّ بهامشين) والحشوةُ من ورقة المنبع.
    size = dict(re.findall(r"^const (MENU_\w+) = (\d+);$", _read(os.path.join(_CORE, "mihrabPhone.ts")), re.M))
    row = re.search(r"--mihrab-menu-item-height: (\d+)px;", _read(os.path.join(_CORE, "mihrabPhone.css"))).group(1)
    assert size["MENU_ROW"] == row, "‏MENU_ROW في mihrabPhone.ts غيرُ ارتفاع البند في mihrabPhone.css: القائمةُ لا تنتهي في نصف بند [T366]"
    margin = re.search(r"\.monaco-menu \.monaco-action-bar\.vertical \.action-label\.separator \{ font-size: inherit; margin: (\d+)px 0 !important;", menu)
    line = re.search(r"\.monaco-menu \.monaco-action-bar\.vertical \.action-label\.separator \{ display: block; border-bottom: (\d+)px solid", menu)
    assert margin and line and int(size["MENU_SEPARATOR"]) == 2 * int(margin.group(1)) + int(line.group(1)), "‏MENU_SEPARATOR في mihrabPhone.ts غيرُ ارتفاع الفاصل في المنبع [T366]"
    assert f".monaco-menu .monaco-action-bar.vertical {{ padding: {size['MENU_PADDING']}px 0; }}" in menu, "‏MENU_PADDING في mihrabPhone.ts غيرُ حشوة القائمة في المنبع [T366]"
