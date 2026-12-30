# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabPhoneFiles.ts` [PHN-01 · T401]: وصلُ الملفّات على الهاتف بالمنضدة، بقراءة نصّه: لا متصفّحَ في L0.
والسلوكُ في ‏wirePhoneDeleteUndo (‏mihrabPhone.ts)، يشغّله `tests/apply/phone_mode.test.mjs` بخدماتٍ مزيّفة؛ وهنا ما يعطيه إيّاه
الوصل، وما يفترضه من المنبع في اللقطة: حدُّ الحجم، ورمزُ عمليّات المستكشف ومصدرُها، وأنّ حذفَ المستكشف يمرّ بهما.
وبنودُ قائمة الملفّ على الهاتف [T401]: أوامرُها وشروطُها ووصلُها، وأمرُ الحذف ومجموعتُه في المنبع؛ وسلوكُها في ‏phoneMoveTo
و‏phonePreviousVersions يشغّله الاختبارُ نفسُه.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabPhoneFiles_ts`.
"""
import os
import re

from lint_checks._framework import M, ROOT, _read, check

_SNAP = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "workbench", "contrib", "files", "browser")


def _flat(src):
    return re.sub(r"\s+", " ", re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S)))


@check("ملفّاتُ الهاتف: إشعارُ «تراجع» بعد الحذف موصولٌ بخدمات المنبع على المحمول وحدَه، لحذف المستكشف وبمصدره [T401]",
       subject="patches/core/mihrabPhoneFiles.ts", reads=[])
def _phone_delete_undo_wiring():
    flat = _flat(_read(os.path.join(ROOT, "patches", "core", "mihrabPhoneFiles.ts")))
    wiring = ("this._register(wirePhoneDeleteUndo({ files: workingCopyFileService, deleteOperation: FileOperation.DELETE, "
              "stat: resource => fileService.stat(resource), name: resource => basename(resource), "
              "notify: (message, action) => notificationService.prompt(Severity.Info, message, [action]), "
              "fromExplorer: resources => { const last = undoRedoService.getLastElement(resources[0]); "
              "return last?.code === EXPLORER_UNDO_CODE && resources.every(resource => undoRedoService.getLastElement(resource) === last); }, "
              "undo: () => undoRedoService.undo(UNDO_REDO_SOURCE), reveal: resource => { explorerService.select(resource, 'force'); }, defer: run => mainWindow.setTimeout(run, 0), "
              "isPhone: () => contextKeyService.getContextKeyValue<boolean>(PHONE_CONTEXT) === true, }));")
    assert wiring in flat, ("وصلُ إشعار التراجع في mihrabPhoneFiles.ts غيرُ ما يُنتظر (العمليّةُ حذف، وحذفُ المستكشف وحدَه بعد أن "
                            "يُدفع عنصرُه، والتراجعُ بمصدره، والسؤالُ عن الهاتف ساعةَ الحدث): فيُعرض «تراجع» على الحاسوب، أو بعد "
                            "حذفٍ من إضافة فيعيد عمليّةً أخرى، أو يسأل «هل تريد التراجع؟» بعد لمسه [T401]")
    assert flat.index("if (!isMobile) { return; }") < flat.index("wirePhoneDeleteUndo("), (
        "إشعارُ التراجع يُوصَل قبل ‏`if (!isMobile) return`: يُسجَّل مشاركٌ في كلّ حذفٍ على متصفّح الحاسوب [T401]")
    assert "registerWorkbenchContribution2(MihrabPhoneFiles.ID, MihrabPhoneFiles, WorkbenchPhase.AfterRestored);" in flat, (
        "ملفّاتُ الهاتف لا تُسجَّل مساهمةً، فلا إشعارَ بعد الحذف [T401]")


@check("ملفّاتُ الهاتف: ما يفترضه إشعارُ «تراجع» من المنبع ما زال فيه: حدُّ الحجم، ورمزُ المستكشف ومصدرُه، وحذفُه يمرّ بهما [T401]",
       subject="patches/core/mihrabPhoneFiles.ts",
       reads=["patches/core/mihrabPhone.ts",
              "tests/apply/snapshot/src/vs/workbench/contrib/files/browser/explorerService.ts",
              "tests/apply/snapshot/src/vs/workbench/contrib/files/browser/fileActions.ts"])
def _phone_delete_undo_upstream():
    ours = re.search(r"^export const DELETE_UNDO_MAX_SIZE = (\d+);$", _read(os.path.join(ROOT, "patches", "core", "mihrabPhone.ts")), re.M)
    actions = _flat(_read(os.path.join(_SNAP, "fileActions.ts")))
    theirs = re.search(r"const MAX_UNDO_FILE_SIZE = (\d+);", actions)
    assert ours and theirs and ours.group(1) == theirs.group(1), (
        f"حدُّ «تراجع» ({ours and ours.group(1)}) غيرُ ما يحفظه المنبعُ قبل الحذف ({theirs and theirs.group(1)}): "
        "يُعرض «تراجع» لملفٍّ لا يعود، أو يغيب عن ملفٍّ يعود [T401]")
    # الحذفُ نفسُه: تعديلاتُه بالحدّ، ثمّ تمرّ بالمستكشف (مصدرُه ورمزُه) لا بخدمة التعديلات مباشرة.
    assert re.search(r"skipTrashBin: !useTrash, maxSize: MAX_UNDO_FILE_SIZE \}\)\); const options = \{.*?\}; "
                     r"await explorerService\.applyBulkEdit\(resourceFileEdits, options\);", actions), (
        "حذفُ المستكشف في المنبع لم يعد كما يُنتظر (التعديلاتُ بالحدّ ثمّ ‏explorerService.applyBulkEdit): "
        "الحدُّ أو المصدرُ لا يصيبه [T401]")
    code = re.search(r"^const EXPLORER_UNDO_CODE = '([^']+)';$", _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneFiles.ts")), re.M)
    explorer = _flat(_read(os.path.join(_SNAP, "explorerService.ts")))
    for needle in ("export const UNDO_REDO_SOURCE = new UndoRedoSource();", "undoRedoSource: UNDO_REDO_SOURCE,",
                   f"code: '{code and code.group(1)}',"):
        assert needle in explorer, (f"المستكشفُ في المنبع لم يعد يضع ما يُنتظر في عمليّاته (`{needle}`): لا يُعرض «تراجع» أبدًا، "
                                    "أو يتراجع اللمسُ عن غير الحذف [T401]")


@check("ملفّاتُ الهاتف: زرُّ النقاط في كلّ صفٍّ من المستكشف على هاتفٍ عند الإقلاع وحدَه، واللمسةُ له والسحبُ للقائمة، ويفتح قائمةَ صفّه [T401]",
       subject="patches/core/mihrabPhoneFiles.ts", reads=["patches/core/mihrabPhone.css"])
def _phone_row_menu_wiring():
    src = _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneFiles.ts"))
    flat = _flat(src)
    for what, needle in (
        ("يُسجَّل على غير الهاتف، أو لا يُسجَّل في سجلّ المستكشف",
         "if (phoneAtStartup()) { explorerFileContribRegistry.register({ create: (_insta, container) => new PhoneRowMenu(container) }); }"),
        ("لا تبلغه الإيماءات قبل القائمة [T753]", "Gesture.addTarget(this.button),"),
        ("يقرأ غيرَ إيماءات المنبع [T753]", "gestures: { start: GestureType.Start, move: GestureType.Change, tap: GestureType.Tap },"),
        ("تأخذ القائمةُ لمستَه فتفتح الملفَّ تحته [T753]", "handled: e => { e.isHandledByList = true; },"),
        ("يبلغ حدثُه القائمةَ فتحدّد الملفَّ أو تفتحه", "stop: e => { e.stopPropagation(); e.preventDefault(); },"),
        ("لا يفتح قائمةَ صفّه (حدثُ ‏contextmenu على الزرّ يصعد إلى القائمة فتعرف صفَّه منه)",
         "this.button.dispatchEvent(new (getWindow(this.button).MouseEvent)('contextmenu', { bubbles: true, cancelable: true, button: 2,"),
        ("ظاهرٌ في صفٍّ بلا ملفّ", "setResource(resource: unknown): void { this.button.hidden = !resource; }"),
        ("يبقى بعد التخلّص", "dispose(): void { this.listeners.splice(0).forEach(l => l.dispose()); this.button.remove(); }"),
    ):
        assert needle in flat, f"زرُّ النقاط {what} [T401]"
    cls = re.search(r"^const ROW_MENU_CLASS = '([^']+)';$", src, re.M)
    css = _read(os.path.join(ROOT, "patches", "core", "mihrabPhone.css"))
    assert cls and f".explorer-folders-view .{cls.group(1)} {{" in css, (
        f"صنفُ زرّ النقاط ({cls and cls.group(1)}) لا تقرؤه ورقةُ الهاتف: زرٌّ بلا حجمٍ ولا مكان [T401]")
    pinned = sorted(rel.rsplit("/", 1)[-1] for rel, _n, why in M.UPSTREAM_CONTRACTS if "[T753]" in why)
    assert pinned == ["abstractTree.ts", "listWidget.ts", "touch.ts", "touch.ts"], (
        f"لمسةُ زرّ النقاط تعتمد على ترتيب الإيماءات في المنبع، وعقودُها الأربعة [T753] ناقصةٌ من UPSTREAM_CONTRACTS ({pinned})")


@check("ملفّاتُ الهاتف: المستكشفُ في المنبع ينشئ مساهماتِ سجلّه في كلّ صفّ ويعطيها ملفَّه، فيقوم عليه زرُّ النقاط [T401]",
       subject="patches/core/mihrabPhoneFiles.ts",
       reads=["tests/apply/snapshot/src/vs/workbench/contrib/files/browser/views/explorerViewer.ts"])
def _phone_row_menu_upstream():
    # بلا نزع التعليقات: في الملفّ أنماطٌ مثل ‏`**/*` يأخذها نزعُ ‏`/* … */` تعليقًا فيبتلع الشيفرة.
    viewer = re.sub(r"\s+", " ", _read(os.path.join(_SNAP, "views", "explorerViewer.ts")))
    for needle in ("const contribs = explorerFileContribRegistry.create(this.instantiationService, container, templateDisposables);",
                   "contr.setResource(templateData.currentContext?.resource);",
                   "templateData.contribs.forEach(c => c.setResource(stat.resource));"):
        assert needle in viewer, (f"المستكشفُ في المنبع لم يعد كما يُنتظر (`{needle}`): لا يظهر زرُّ النقاط، أو يبقى على صفٍّ غيرِ صفّه [T401]")


@check("ملفّاتُ الهاتف: «نقل إلى...» و«النسخ السابقة...» و«حذف» في قائمة الملفّ على الهاتف وحدَه، وكلٌّ بأمره وشرطه ومكانه [T401]",
       subject="patches/core/mihrabPhoneFiles.ts", reads=[])
def _phone_file_menu_wiring():
    flat = _flat(_read(os.path.join(ROOT, "patches", "core", "mihrabPhoneFiles.ts")))
    for what, needle in (
        ("على غير الهاتف", "const onPhone = ContextKeyExpr.equals(PHONE_CONTEXT, true);"),
        ("«نقل إلى...» على الجذر أو على ما لا يُكتب، أو بعد «حذف» أو قبل «إعادة تسمية»",
         "group: '7_modification', order: 15, command: { id: MOVE_TO_ID, title: PHONE_FILE_MENU.moveTo }, when: ContextKeyExpr.and(onPhone, ExplorerRootContext.toNegated(), ExplorerResourceWritableContext), });"),
        ("«النسخ السابقة...» على مجلّد، أو والسجلُّ المحلّيّ مطفأ، أو بعد «حذف»",
         "group: '7_modification', order: 18, command: { id: VERSIONS_ID, title: PHONE_FILE_MENU.versions }, when: ContextKeyExpr.and(onPhone, ExplorerFolderContext.toNegated(), ContextKeyExpr.has('config.workbench.localHistory.enabled')), });"),
        ("«حذف» على مجلّدٍ لا يعيده التراجع، أو بجانب «نقل إلى سلّة المهملات»، أو في غير مكان حذف المنبع",
         "group: '7_modification', order: 20, command: { id: DELETE_FILE_ID, title: PHONE_FILE_MENU.deleteFile }, when: ContextKeyExpr.and(onPhone, ExplorerRootContext.toNegated(), ExplorerFolderContext.toNegated(), ExplorerResourceMoveableToTrash.toNegated()), });"),
        ("«نقل إلى...» يعمل على الجذر", "if (!source?.parent || source.isRoot) { return; }"),
        ("«نقل إلى...» يعرض ملفّاتٍ أو ما يستبعده ‏files.exclude (والمستكشفُ لا يضع ‏isExcluded لما تحت مجلّدٍ مطويّ)",
         ".filter(child => child.isDirectory && !child.isExcluded && !excluded(child))"),
        ("«نقل إلى...» لا يطابق ‏files.exclude بمسار المجلّد من جذره",
         "parsed = parse(configuration.getValue<IExpression>('files.exclude', { resource: root.resource }) ?? {});"),
        ("«نقل إلى...» يطابق اسمَ المجلّد وحدَه لا مسارَه من جذره",
         "return !!parsed(relativePath(root.resource, child.resource) ?? child.name, child.name);"),
        ("قائمةُ «نقل إلى...» تبقى تنتظر بعد إغلاقها، أو بعد خطأٍ في القراءة",
         "try { const folders = await Promise.race([load, chosen.then(() => undefined)]); if (!folders?.length) { return undefined; }"),
        ("قائمةُ «نقل إلى...» لا تُغلق بعد الاختيار أو الخطأ", "return await chosen; } finally { store.dispose(); }"),
        ("«نقل إلى...» يعرض المنقولَ أو ما تحته", "contains: (folder, item) => isEqualOrParent(item.resource, folder.resource),"),
        ("«نقل إلى...» يسأل عن الاستبدال في غير موضع الاسم", "exists: folder => files.exists(joinPath(folder.resource, name)),"),
        ("«نقل إلى...» يستبدل بلا حوار المنبع",
         "confirmReplace: async () => (await dialogs.confirm(getFileOverwriteConfirm(name))).confirmed,"),
        ("«نقل إلى...» لا يمرّ بالمستكشف فلا يعيده التراجع، أو يضيّع الاسمَ أو الاستبدال",
         "move: (folder, overwrite) => explorer.applyBulkEdit([new ResourceFileEdit(source.resource, joinPath(folder.resource, name), { overwrite })], {"),
        ("«النسخ السابقة...» لا تفتح المقارنةَ بالملفّ",
         "open: async entry => { await commands.executeCommand(API_OPEN_DIFF_EDITOR_COMMAND_ID, ...toDiffEditorArguments(entry, resource)); },"),
        ("«استعادة» بعد «النسخ السابقة...» لا تعيد النسخةَ المختارة إلى الملفّ",
         "run: () => commands.executeCommand(RESTORE_ID, { uri: resource, handle: entry.id } satisfies ITimelineCommandArgument),"),
        ("«لا مجلد آخر» ينكسر فيه الاسمُ عند شرطته فيبدو اسمين [T1098]", "notifications.info(`لا مجلد آخر يمكن نقل «${messageName(name)}» إليه.`),"),
        ("«لا نسخ سابقة» ينكسر فيه الاسمُ عند شرطته فيبدو اسمين [T1098]", "notifications.info(`لا نسخ سابقة لـ«${messageName(basename(resource))}» بعد."),
        ("إشعارُ «استعادة» يختفي بعد عشر ثوانٍ والمقارنةُ تُقرأ", "}], { sticky: true }),"),
    ):
        assert needle in flat, f"قائمةُ الملفّ على الهاتف: {what} [T401]"


@check("ملفّاتُ الهاتف: أمرُ الحذف في المنبع ومجموعتُه كما يفترضهما «حذف» على الهاتف، وأمرُ «استعادة» يجد النسخةَ بمعرّفها [T401]",
       subject="patches/core/mihrabPhoneFiles.ts",
       reads=["tests/apply/snapshot/src/vs/workbench/contrib/files/browser/fileActions.contribution.ts",
              "tests/apply/snapshot/src/vs/workbench/contrib/localHistory/browser/localHistoryCommands.ts"])
def _phone_file_menu_upstream():
    ours = re.search(r"^const DELETE_FILE_ID = '([^']+)';$", _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneFiles.ts")), re.M)
    menu = _flat(_read(os.path.join(_SNAP, "fileActions.contribution.ts")))
    assert ours and f"const DELETE_FILE_ID = '{ours.group(1)}';" in menu, (
        f"أمرُ الحذف في المنبع ليس `{ours and ours.group(1)}`: «حذف» على الهاتف لا يحذف [T401]")
    assert "group: '7_modification', order: 20, command: { id: DELETE_FILE_ID, title: nls.localize('deleteFile', \"Delete Permanently\") }," in menu, (
        "«حذف نهائياً» في المنبع لم يعد في مجموعته وترتيبه (‏7_modification، 20): «حذف» على الهاتف وبنودُه في غير مكانها [T401]")
    restore = re.search(r"^const RESTORE_ID = '([^']+)';$", _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneFiles.ts")), re.M)
    history = _flat(_read(os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "workbench", "contrib", "localHistory", "browser", "localHistoryCommands.ts")))
    for needle in (f"id: '{restore and restore.group(1)}', title: RESTORE_CONTENTS_LABEL,",
                   "async run(accessor: ServicesAccessor, item: ITimelineCommandArgument): Promise<void> { return restore(accessor, item); }",
                   "if (entry.id === descriptor.handle) {"):
        assert needle in history, (f"«استعادة» في المنبع لم تعد كما يُنتظر (`{needle}`): زرُّ «استعادة» بعد «النسخ السابقة…» "
                                   "لا يعيد النسخة [T401]")


@check("ملفّاتُ الهاتف: «فتح» و«عرض التغييرات» في قائمة الملفّ على الهاتف وحدَه، والثاني لما تغيّر، ويتبع مزوّداتِ إدارة المصدر [T366]",
       subject="patches/core/mihrabPhoneFiles.ts",
       reads=["patches/core/mihrabPhone.ts", "tests/apply/snapshot/src/vs/workbench/contrib/files/browser/fileActions.contribution.ts",
              "tests/apply/snapshot/src/vs/workbench/browser/parts/editor/editorCommands.ts", "tests/apply/snapshot/src/vs/workbench/contrib/search/common/constants.ts"])
def _phone_explorer_items():
    flat = _flat(_read(os.path.join(ROOT, "patches", "core", "mihrabPhoneFiles.ts")))
    for what, needle in (
        ("«فتح» يظهر على الحاسوب أو للمجلّد", "command: { id: OPEN_ID, title: PHONE_FILE_MENU.open }, when: ContextKeyExpr.and(onPhone, ExplorerFolderContext.toNegated(), ResourceContextKey.HasResource),"),
        ("«عرض التغييرات» يظهر لما لم يتغيّر، أو على الحاسوب", "command: { id: OPEN_CHANGES_ID, title: PHONE_FILE_MENU.openChanges }, when: ContextKeyExpr.and(onPhone, ExplorerFolderContext.toNegated(), "
         "ContextKeyExpr.in(ResourceContextKey.Resource.key, CHANGED_CONTEXT.key)),"),
        ("«عرض التغييرات» لا يفتح تغييراتِ ملفّه", "if (resource && isEqual(changed.sourceUri, resource)) { return changed.open(false); }"),
        ("ما تغيّر لا يُقرأ بعناوينه", "const update = () => changed.set(Object.fromEntries(Array.from(changedResources(scmService), r => [r.sourceUri.toString(), true])));"),
        ("ما تغيّر لا يتبع المستودعَ بعد فتحه", "watched.set(repository, repository.provider.onDidChangeResources(update)); update(); };"),
        ("مستودعٌ يُفتح بعد الإقلاع لا يُقرأ", "this._register(scmService.onDidAddRepository(watch));"),
        ("مستودعٌ أُغلق تبقى تغييراتُه", "this._register(scmService.onDidRemoveRepository(repository => { watched.deleteAndDispose(repository); update(); }));"),
        ("مستودعٌ فُتح قبله لا يُقرأ", "for (const repository of scmService.repositories) { watch(repository); }"),
    ):
        assert needle in flat, f"قائمةُ الملفّ على الهاتف: {what} [T366]"
    core = _read(os.path.join(ROOT, "patches", "core", "mihrabPhone.ts"))
    ordered = set(re.findall(r"'([a-zA-Z.]+)'", re.search(r"export const PHONE_EXPLORER_MENU = \{(.*?)\n\} as const;", re.sub(r"/\*.*?\*/", "", core, flags=re.S), re.S).group(1)))
    ours = set(re.findall(r"_ID = '([\w.]+)';", _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneFiles.ts")))) - {"vscode.open"}
    upstream = _flat(_read(os.path.join(_SNAP, "fileActions.contribution.ts")))
    # ما ليس لنا فمن أوامر المنبع: الثوابتُ التي تستعملها قائمتُه، والبحثُ في المجلّد من contrib/search.
    for name, command in (("renameFile", "const RENAME_ID = 'renameFile';"), ("moveFileToTrash", "const MOVE_FILE_TO_TRASH_ID = 'moveFileToTrash';"),
                          ("explorer.newFile", "id: NEW_FILE_COMMAND_ID,"), ("explorer.newFolder", "id: NEW_FOLDER_COMMAND_ID,"),
                          ("explorer.openToSide", "command: openToSideCommand,"), ("copyFilePath", "command: copyPathCommand,")):
        assert name in ordered and command in upstream, f"«{name}» خرج من قائمة المستكشف في المنبع أو من ترتيبنا: يقع في «المزيد...» [T366]"
    snap = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "workbench")
    for name, f, needle in (("filesExplorer.findInFolder", "contrib/search/common/constants.ts", "FindInFolderId = 'filesExplorer.findInFolder',"),
                            ("vscode.open", "browser/parts/editor/editorCommands.ts", "CommandsRegistry.registerCommand({ id: 'vscode.open', handler: (accessor, arg) => {")):
        assert name in ordered and needle in _flat(_read(os.path.join(snap, *f.split("/")))), f"«{name}» لا يسجّله المنبعُ في {f}: بندُه لا يعمل أو يقع في «المزيد...» [T366]"
    known = {"vscode.open", "renameFile", "moveFileToTrash", "explorer.newFile", "explorer.newFolder", "explorer.openToSide", "copyFilePath", "filesExplorer.findInFolder"}
    assert ordered <= ours | known, f"أمرٌ في ترتيب القائمة لا يُعرف: {sorted(ordered - ours - known)} [T366]"


@check("ملفّاتُ الهاتف: «تحديث قائمة الملفات» و«طي المجلدات» في قائمة نقاط المستكشف على الهاتف وحدَه وفيه مجلّد، وبأمرَي المنبع [T1094]",
       subject="patches/core/mihrabPhoneFiles.ts",
       reads=["tests/apply/snapshot/src/vs/workbench/contrib/files/browser/views/explorerView.ts"])
def _phone_explorer_title_menu():
    src = _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneFiles.ts"))
    flat = _flat(src)
    for what, needle in (
        ("على الحاسوب، أو في غير المستكشف، أو بلا مجلّدٍ مفتوح",
         "const explorerWithFolder = ContextKeyExpr.and(onPhone, ContextKeyExpr.equals('viewContainer', VIEWLET_ID), WorkbenchStateContext.notEqualsTo('empty'));"),
        ("بلا «تحديث قائمة الملفات»",
         "MenuRegistry.appendMenuItem(MenuId.ViewContainerTitle, { group: '0_mihrab', order: 10, command: { id: REFRESH_ID, title: PHONE_EXPLORER_TITLE_MENU.refresh }, when: explorerWithFolder, });"),
        ("بلا «طي المجلدات»",
         "MenuRegistry.appendMenuItem(MenuId.ViewContainerTitle, { group: '0_mihrab', order: 20, command: { id: COLLAPSE_ID, title: PHONE_EXPLORER_TITLE_MENU.collapse }, when: explorerWithFolder, });"),
    ):
        assert needle in flat, f"قائمةُ نقاط المستكشف على الهاتف {what} [T1094]"
    view = re.sub(r"\s+", " ", _read(os.path.join(_SNAP, "views", "explorerView.ts")))
    for const, order in (("REFRESH_ID", 30), ("COLLAPSE_ID", 40)):
        ours = re.search(rf"^const {const} = '([^']+)';$", src, re.M)
        assert ours and re.search(rf"id: '{re.escape(ours.group(1))}', title: (?:(?!registerAction2).)*? id: MenuId.ViewTitle, (?:(?!registerAction2|id: ).)*? order: {order}\b", view), (
            f"أمرُ {const} ({ours and ours.group(1)}) ليس زرَّ رأس المجلّد في المنبع بترتيب {order}: البندُ لا يفعل شيئًا، أو يُخفى غيرُه [T1094]")


@check("رسائلُ الملفّات والتصدير وشريط الإيداع على الهاتف: كلُّ اسم ملفٍّ أو مجلّدٍ فيها يمرّ من ‏messageName [SEC-14]",
       subject="patches/core/mihrabPhone.ts",
       reads=["patches/core/mihrabPhoneFiles.ts", "patches/core/mihrabExport.ts", "patches/core/mihrabCommitBar.ts"])
def _phone_message_names():
    seen = 0
    for name in ("mihrabPhone.ts", "mihrabPhoneFiles.ts", "mihrabExport.ts", "mihrabCommitBar.ts"):
        src = _read(os.path.join(ROOT, "patches", "core", name))
        body = src
        if name == "mihrabPhone.ts":
            body, count = re.subn(r"export function messageName\(name: string\): string \{\n.*\n\}\n", "", src)
            assert count == 1, "‏messageName ليست كما يفترضها الفحص [SEC-14]"
        assert not re.search(r"[\u2066-\u2069]|\\u206[6-9]", re.sub(r"const NAME_MARKS = .*", "", body)), f"{name} يعزل اسمًا بيده لا بـ‏messageName [SEC-14]"
        for literal in re.findall(r"`[^`]*[\u0600-\u06ff][^`]*`", _flat(src)):
            for inner in re.findall(r"\$\{((?:[^{}]|\{[^{}]*\})*)\}", literal):
                assert not re.fullmatch(r"(?:name|basename\(.*\)|\w+(?:\.\w+)*\.name)", inner), f"{name}: اسمٌ في رسالةٍ بلا ‏messageName: {inner} [SEC-14]"
                seen += inner.startswith("messageName(")
    assert seen == 9, f"الفحصُ رأى {seen} أسماءٍ في الرسائل لا تسعة: تغيّر ما يقرؤه [SEC-14]"
