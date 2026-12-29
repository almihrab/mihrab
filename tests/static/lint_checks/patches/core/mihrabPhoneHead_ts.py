# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabPhoneHead.ts` [PHN-01 · T623]: وصلُ رأس الهاتف بالمنضدة، بقراءة نصّه: لا متصفّحَ في L0.
والمنطقُ في ‏mihrabHead.ts وmihrabPhoneBar.ts، يشغّلهما `tests/apply/phone_head.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabPhoneHead_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


@check("رأسُ الهاتف: لا يعمل على الحاسوب، ولا يأخذ المؤشّرَ من المحرّر، ويحجز مكانَه حين يظهر، ويتبع الملفَّ وحفظَه وأخطاءَه، ويتراجع بلا فتح لوحة المفاتيح، وفي لوحه ما كان في رأس المحرّر، واسمُه ما يبحث عنه L2 [T623]",
       subject="patches/core/mihrabPhoneHead.ts", reads=["tests/bundle/check_injected.py"])
def _phone_head_wiring():
    src = _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneHead.ts"))
    flat = re.sub(r"\s+", " ", re.sub(r"(?<!:)//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S)))
    for what, needle in (
        ("يسجّل مستمعين على الحاسوب", "super(); if (!isMobile) { return; }"),
        ("يأخذ المؤشّرَ من المحرّر فتُفتح لوحةُ الشاشة أو تُغلق", "for (const type of [EventType.POINTER_DOWN, EventType.MOUSE_DOWN]) { this._register(addDisposableListener(this.element, type, e => e.preventDefault())); }"),
        ("لا يتبع لوحةَ المفاتيح وما يُفتح ويُغلق", "this._register(shell.onDidChangeKeyboard(place)); this._register(layoutService.onDidChangePartVisibility(place)); this._register(layoutService.onDidLayoutMainContainer(place));"),
        ("لا يتبع الملفَّ المفتوح", "this._register(editorService.onDidActiveEditorChange(() => { this.follow(); this.update(); }));"),
        ("لا يتبع المجموعةَ النشطة", "this._register(groupsService.onDidChangeActiveGroup(() => { this.follow(); this.update(); }));"),
        ("لا يتبع الحفظَ وإعادةَ التسمية", "store.add(this.groupsService.activeGroup.onDidModelChange(() => this.soon.schedule()));"),
        ("لا يتبع عددَ الأخطاء", "this._register(markerService.onMarkerChanged(soon));"),
        ("لا يعرف متى صار في الملفّ ما يُتراجع عنه", "store.add(editor.onDidChangeModelContent(() => this.soon.schedule()));"),
        ("يظهر على جهازٍ لوحيّ، أو فوق شاشةٍ لها عنوانُها", "headShown({ phone: mainContainer.classList.contains(PHONE_CLASS), sidebar: this.layoutService.isVisible(Parts.SIDEBAR_PART), editor: this.layoutService.isVisible(Parts.EDITOR_PART, mainWindow), typingWide: this.shell.keyboard && isSideBySide(box.width, box.height), })"),
        ("لا يحجز مكانَه أو لا يتركه", "reservePhoneBar(this.layoutService, OWNER, shown ? HEAD_HEIGHT : 0, 'top');"),
        ("محجوزٌ مكانُه ولا يُرسم، أو يبقى فوق شاشةٍ لها عنوانُها", "if (shown) { mainContainer.prepend(this.element); } else { this.element.remove(); }"),
        ("يظهر فارغًا حتّى يتغيّر شيء", "'top'); } this.update(); }"),
        ("لا يُرسم حتّى تتغيّر المنضدة", "this._register(contextService.onDidChangeWorkspaceName(soon)); place();"),
        ("يقرأ المجموعةَ النشطة قبل أن تجهز فيسقط عند الإقلاع", "place(); groupsService.whenReady.then(() => { if (!this._store.isDisposed) { this.follow(); this.update(); } }); }"),
        ("يخلط ما يُتراجع عنه وما يُعاد", "can = { undo: !!model?.canUndo(), redo: !!model?.canRedo() };"),
        ("نقطةُ «غير محفوظ» على غير موضعها", "const dirty = !!editor?.isDirty() && !editor.isSaving();"),
        ("لا يتجدّد حين يتغيّر العددُ أو التراجعُ أو حين يُحمَّل النصّ", "JSON.stringify([name, resource?.toString(), dirty, errors, shown, can, icons, folder, alert, restricted, !!model]);"),
        ("زرُّ النقاط لا يفتح شيئًا", "this.contextMenuService.showContextMenu(menu);"),
        ("يعدّ أخطاءَ غير الملفّ المفتوح، أو التحذيرات", "this.markerService.read({ resource: model.uri, severities: MarkerSeverity.Error }).length"),
        ("بلا بحثٍ ولا رموزٍ في ملفٍّ للقراءة", "() => this.more(!!model, editable && !shown.includes('redo'))],"),
        ("يعرض التراجعَ في ملفٍّ للقراءة", "const editable = !!model && !code!.getOption(EditorOption.readOnly);"),
        ("لمسةُ الاسم لا تفتح الملفّات المفتوحة", "executeCommand(editor ? 'workbench.action.showAllEditors' : folder ? 'workbench.view.explorer' : 'mihrab.phone.more')"),
        ("العددُ لا يفتح المشاكل", "executeCommand('workbench.actions.view.problems')"),
        ("«تراجع» يفتح لوحةَ المفاتيح لمن يقرأ", "() => this.code?.getModel()?.undo()],"),
        ("«إعادة» تفتح لوحةَ المفاتيح لمن يقرأ", "() => this.code?.getModel()?.redo()],"),
        ("«تراجع» لا يبهت حين لا شيءَ يُتراجع عنه", "if ((id === 'undo' || id === 'redo') && !can[id]) { button.setAttribute('aria-disabled', 'true'); }"),
        ("زرٌّ باهتٌ يعمل، أو لا يرتجّ اللمسُ في التطبيق", "if (button.getAttribute('aria-disabled') !== 'true') { this.shell.tap(); run(); }"),
        ("بلا اسمٍ لأزراره", "$(`button.${id}`, { type: 'button', 'aria-label': label, tabIndex: -1 })"),
        ("لا يقول لقارئ الشاشة إنّ الملفَّ لم يُحفظ", "${dirty ? '، غير محفوظ' : ''}"),
        ("لوحُ النقاط بلا ما تضيفه الإضافاتُ إلى رأس المحرّر", "const { primary, secondary } = group.createEditorActions(store).actions;"),
        ("في لوح النقاط «إغلاق» مرّتين", "icons: primary.filter(action => action.id !== 'workbench.action.closeActiveEditor' && !(action instanceof Separator)),"),
        ("لوحُ النقاط بلا قائمة رأس المحرّر", "page: [...(secondary.length ? [new SubmenuAction('mihrab.phone.editorMenu', 'إجراءات المحرر', secondary)] : []), ...(first ? [] : state)],"),
        ("بلا صفحة «الحالة»، أو لا تتقدّم حين يكون فيها تنبيه", "first = this.status.alert; const state = rows.length ? [new SubmenuAction('mihrab.phone.status', 'الحالة', rows, first ? `${MENU_ICON_CLASS} mihrab-status-alert` : undefined)] : []; const groups = headMenu<IAction>({ first: [ ...(first ? state : []),"),
        ("لا يتبع الحالة", "this._register(status.onDidChange(soon));"),
        ("لا يُرى فيه عملٌ جارٍ", "this.element.classList.toggle('busy', this.status.busy);"),
        ("لا يُرى على نقاطه تنبيه", "more?.classList.toggle('alert', alert);"),
        ("المجلّدُ المقيّد بلا درع", "if (restricted) { append(file, $('span.codicon.codicon-shield')); }"),
        ("لا يقول لقارئ الشاشة إنّ المجلّد مقيّد", "restricted ? `${label}، الوضع المقيد` : label"),
        ("لا طريقَ منه إلى ثقة المجلّد", "...(this.status.restricted ? [toAction({ id: 'mihrab.phone.trust', label: 'إدارة الوضع المقيد...', run: () => this.commandService.executeCommand('workbench.trust.manage') })] : []),"),
        ("«إعادة» المنقولةُ إلى اللوح تظهر ولا شيءَ يُعاد", "redoHidden: redoHidden && !!this.code?.getModel()?.canRedo(),"),
        ("لوحُ النقاط بلا مسار الملفّ", "phoneTitle: resource ? this.labelService.getUriLabel(resource, { relative: true }) : editor?.getName(),"),
        ("أفعالُ رأس المحرّر تعمل على غير مجموعته", "getActionsContext: () => ({ groupId: group.id }),"),
        ("لا يُسجَّل في الإقلاع", "registerWorkbenchContribution2(MihrabPhoneHead.ID, MihrabPhoneHead, WorkbenchPhase.BlockRestore);"),
    ):
        assert needle in flat, f"رأسُ الهاتف {what}"
    assert "innerHTML" not in flat, "رأسُ الهاتف يكتب ‏innerHTML، والمنضدةُ تمنعه"
    ident = re.search(r"static readonly ID = '([^']+)'", flat).group(1)
    l2 = re.search(r"^_HEAD_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"
