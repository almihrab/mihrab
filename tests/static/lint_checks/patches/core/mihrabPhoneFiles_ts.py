# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabPhoneFiles.ts` [PHN-01 · T401]: وصلُ الملفّات على الهاتف بالمنضدة، بقراءة نصّه: لا متصفّحَ في L0.
والسلوكُ في ‏wirePhoneDeleteUndo (‏mihrabPhone.ts)، يشغّله `tests/apply/phone_mode.test.mjs` بخدماتٍ مزيّفة؛ وهنا ما يعطيه إيّاه
الوصل، وما يفترضه من المنبع في اللقطة: حدُّ الحجم، ورمزُ عمليّات المستكشف ومصدرُها، وأنّ حذفَ المستكشف يمرّ بهما.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabPhoneFiles_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check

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
              "undo: () => undoRedoService.undo(UNDO_REDO_SOURCE), defer: run => mainWindow.setTimeout(run, 0), "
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


@check("ملفّاتُ الهاتف: زرُّ النقاط في كلّ صفٍّ من المستكشف على هاتفٍ عند الإقلاع وحدَه، لا تأخذه الإيماءات، ويفتح قائمةَ صفّه [T401]",
       subject="patches/core/mihrabPhoneFiles.ts", reads=["patches/core/mihrabPhone.css"])
def _phone_row_menu_wiring():
    src = _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneFiles.ts"))
    flat = _flat(src)
    for what, needle in (
        ("يُسجَّل على غير الهاتف، أو لا يُسجَّل في سجلّ المستكشف",
         "if (phoneAtStartup()) { explorerFileContribRegistry.register({ create: (_insta, container) => new PhoneRowMenu(container) }); }"),
        ("تأخذه الإيماءات فتفتح اللمسةُ الملفَّ تحت الزرّ", "Gesture.ignoreTarget(this.button),"),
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
