#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: لكلّ علامة تبويبٍ في المتصفّح نصوصُها غيرُ المحفوظة — الطبقة 3 [WEB-03 · T658].

## الغرض

كلُّ علامةٍ من محراب المتصفّح تبدأ بمعرّفٍ واحد (‏`empty-window`)، والنصوصُ غيرُ المحفوظة تُخزَّن باسمه. قِيس في كروم وفايرفوكس
وWebKit: علامتان تكتبان في ملفٍّ جديد فيبقى نصُّ الأخيرة وحدَه، وتجاهلُ النصّ في إحداهما يحذف نصَّ الأخرى.

ومعه [T776]: مجلّدٌ يختاره المستخدمُ على هاتفٍ قليل الذاكرة، فتُنهى الصفحةُ والمنتقي مفتوح، فيُقال له ذلك.

## لماذا لا تكفي طبقةٌ أدنى

- **لا إضافة ولا إعداد**: المعرّفُ يُقرَّر في أوّل الإقلاع، قبل التخزين وقبل مضيف الإضافات.
- **لا `web/boot.js` وحدَها**: لا يقبل المنبعُ من الصفحة معرّفًا لنافذةٍ بلا مجلّد، والتبديلُ إلى مجلّدٍ مؤقّت يُخفي ما كتبه الزائرُ من قبل.
  وهي تقول قبل تحميل الحزمة إنّ العلامةَ عائدة، فلا تُعدّ مغلقةً وقفلُها خالٍ.

## ما يمسّه

ينسخ ‏`mihrabTabWindow.ts` (المعرّفُ وقفلُه) و`mihrabTabRecovery.ts` (استرجاعُ نصوص العلامات المغلقة) من ‏patches/core إلى
‏`src/vs/workbench/browser`، ومعهما ‏`mihrabFolderPick.ts` و`mihrabFolderPickLost.ts` (مجلّدٌ اختير ولم يُفتح)، ثمّ:

- ‏`web.main.ts`: يحجز المعرّفَ قبل أن يُنشأ أيُّ تخزين. والعلامةُ الجديدة تأخذ الملفَّ الشخصيّ للأولى: ربطُه في المنبع بالمعرّف.
- ‏`workingCopyBackupTracker.ts` (المتصفّح): ينسخ ما لم يُنسَخ حين تُخفى الصفحة. النسخُ يتأخّر ثانيةً بعد الكتابة، والهاتفُ قد
  يُنهي الصفحةَ المخفيّةَ بلا إنذار.
- ‏`browserHostService.ts`: يمرّر الملفَّ الشخصيَّ المطلوبَ لنافذةٍ جديدة ولو كان الافتراضيّ. المنبعُ يُسقطه، فترث النافذةُ ملفَّ
  العلامة الأولى [T442].
- ‏`fileDialogService.ts` (المتصفّح): يترك علامةً ما دام منتقي المجلّد مفتوحًا، فإن أنهى الهاتفُ الصفحةَ معه قالت
  ‏`mihrabFolderPickLost.ts` عند الإقلاع إنّ المجلّدَ لم يُفتح [T776].
- ‏`workbench.web.main.ts`: يستورد الاسترجاعَ وتلك الرسالة، في نسخة المتصفّح وحدَها.

idempotent عبر الوسم mihrab-web-tabs. كتابة ذرّيّة، وسلامةُ CRLF.
الاستعمال: python patch_web_tabs.py <جذر مصدر vscode>
"""
import os
import shutil
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
CORE = os.path.join(os.path.dirname(HERE), "patches", "core")

MARK = "mihrab-web-tabs"

NEW_FILES = [
    ("mihrabTabWindow.ts", "src/vs/workbench/browser/mihrabTabWindow.ts"),
    ("mihrabTabRecovery.ts", "src/vs/workbench/browser/mihrabTabRecovery.ts"),
    ("mihrabFolderPick.ts", "src/vs/workbench/browser/mihrabFolderPick.ts"),
    ("mihrabFolderPickLost.ts", "src/vs/workbench/browser/mihrabFolderPickLost.ts"),
]

_ANCHOR = "//#region --- workbench contributions\n"
_WINDOW_IMPORT = "import { mainWindow } from '../../base/browser/window.js';\n"
_RESOLVE = "const workspace = this.resolveWorkspace();"
_PROFILE = "return userDataProfilesService.getProfileForWorkspace(workspace) ?? userDataProfilesService.defaultProfile;"
_TRACKER_IMPORT = "import { IEditorService } from '../../editor/common/editorService.js';\n"
_TRACKER_SUPER = "workingCopyEditorService, editorService);\n\t}\n"

_DIALOG_IMPORT = "import { AbstractFileDialogService } from './abstractFileDialogService.js';\n"
_PICK = "await activeWindow.showDirectoryPicker({ ...{ startIn } });"

_NEW_WINDOW_PROFILE = "if (newWindowProfile && !newWindowProfile.isDefault) {"

FILES = [
    (
        "src/vs/workbench/workbench.web.main.ts",
        MARK,
        [(_ANCHOR, _ANCHOR + "\n// " + MARK + ": نصوصُ العلامات المغلقة تعود\nimport './browser/mihrabTabRecovery.js';\nimport './browser/mihrabFolderPickLost.js';\n", 1)],
    ),
    (
        "src/vs/workbench/browser/web.main.ts",
        MARK,
        [
            (_WINDOW_IMPORT, _WINDOW_IMPORT + "import { claimTabWindow, isTabId } from './mihrabTabWindow.js'; // " + MARK + "\n", 1),
            (_RESOLVE, "const workspace = await claimTabWindow(this.resolveWorkspace());", 1),
            (
                _PROFILE,
                "return userDataProfilesService.getProfileForWorkspace(workspace)\n"
                "\t\t\t?? (isTabId(workspace.id) ? userDataProfilesService.getProfileForWorkspace(UNKNOWN_EMPTY_WINDOW_WORKSPACE) : undefined)\n"
                "\t\t\t?? userDataProfilesService.defaultProfile;",
                1,
            ),
        ],
    ),
    (
        "src/vs/workbench/services/host/browser/browserHostService.ts",
        MARK,
        [(_NEW_WINDOW_PROFILE, "if (newWindowProfile) { // " + MARK + ": والافتراضيُّ أيضًا، وإلّا وُرث ملفُّ العلامة الأولى", 1)],
    ),
    (
        "src/vs/workbench/services/dialogs/browser/fileDialogService.ts",
        MARK,
        [
            (_DIALOG_IMPORT, _DIALOG_IMPORT + "import { folderPick } from '../../../browser/mihrabFolderPick.js'; // " + MARK + "\n", 1),
            (_PICK, "await folderPick.during(() => activeWindow.showDirectoryPicker({ ...{ startIn } })); // " + MARK + ": الهاتفُ قد يُنهي الصفحةَ والمنتقي مفتوح", 1),
        ],
    ),
    (
        "src/vs/workbench/services/workingCopy/browser/workingCopyBackupTracker.ts",
        MARK,
        [
            (
                _TRACKER_IMPORT,
                _TRACKER_IMPORT
                + "import { addDisposableListener } from '../../../../base/browser/dom.js'; // " + MARK + "\n"
                + "import { mainWindow } from '../../../../base/browser/window.js';\n"
                + "import { CancellationToken } from '../../../../base/common/cancellation.js';\n",
                1,
            ),
            (
                _TRACKER_SUPER,
                _TRACKER_SUPER[:-len("\t}\n")]
                + "\n\t\tthis._register(addDisposableListener(mainWindow.document, 'visibilitychange', () => {\n"
                "\t\t\tif (mainWindow.document.visibilityState === 'hidden') {\n"
                "\t\t\t\tthis.backupNow();\n"
                "\t\t\t}\n"
                "\t\t}));\n"
                "\t}\n"
                "\n"
                "\t// " + MARK + ": الهاتفُ قد يُنهي الصفحةَ المخفيّةَ بلا إنذار، والنسخُ المجدول يتأخّر ثانية\n"
                "\tprivate backupNow(): void {\n"
                "\t\tfor (const workingCopy of this.workingCopyService.modifiedWorkingCopies) {\n"
                "\t\t\tconst version = this.getContentVersion(workingCopy);\n"
                "\t\t\tif (this.workingCopyBackupService.hasBackupSync(workingCopy, version)) {\n"
                "\t\t\t\tcontinue;\n"
                "\t\t\t}\n"
                "\t\t\tworkingCopy.backup(CancellationToken.None).then(backup => {\n"
                "\t\t\t\tif (workingCopy.isModified() && this.getContentVersion(workingCopy) === version) {\n"
                "\t\t\t\t\treturn this.workingCopyBackupService.backup(workingCopy, backup.content, version, backup.meta);\n"
                "\t\t\t\t}\n"
                "\t\t\t\treturn undefined;\n"
                "\t\t\t}).catch(error => this.logService.error(error));\n"
                "\t\t}\n"
                "\t}\n",
                1,
            ),
        ],
    ),
]


def _read(path):
    with open(path, "r", encoding="utf-8", newline="") as f:
        return f.read()


def _write_atomic(path, text):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


def _apply(root, relpath, mark, edits):
    """يطبّق تعديلات ملفٍّ واحد. يعيد True نجاحًا (أو تخطّيًا)، False إخفاقًا."""
    path = os.path.join(root, relpath.replace("/", os.sep))
    try:
        text = _read(path)
    except OSError as e:
        print(f"⚠️ تعذّر فتح {relpath}: {e}", file=sys.stderr)
        return False

    if mark in text:
        print(f"  ⏭️  {relpath} — مُرقَّع مسبقًا.")
        return True

    nl = "\r\n" if "\r\n" in text else "\n"
    for old, new, count in edits:
        old_nl = old.replace("\n", nl)
        found = text.count(old_nl)
        if found != count:
            print(f"⚠️ {relpath}: المرساة وُجدت {found} مرّة والمتوقَّع {count} — "
                  f"تغيّر المنبع؟\n   المرساة: {old.splitlines()[0][:100]}", file=sys.stderr)
            return False
        text = text.replace(old_nl, new.replace("\n", nl), count)

    try:
        _write_atomic(path, text)
    except OSError as e:
        print(f"⚠️ تعذّر كتابة {relpath}: {e}", file=sys.stderr)
        return False
    print(f"  ✅ {relpath}")
    return True


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_web_tabs.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    root = sys.argv[1]

    ok = True
    for src_name, dest_rel in NEW_FILES:
        src = os.path.join(CORE, src_name)
        dest = os.path.join(root, dest_rel.replace("/", os.sep))
        try:
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            shutil.copyfile(src, dest)
            print(f"  ✅ نُسخ {dest_rel}")
        except OSError as e:
            print(f"⚠️ تعذّر نسخ {dest_rel}: {e}", file=sys.stderr)
            ok = False

    for relpath, mark, edits in FILES:
        if not _apply(root, relpath, mark, edits):
            ok = False

    if not ok:
        print("❌ رقعةُ علامات التبويب لم تكتمل.", file=sys.stderr)
        return 1
    print("✅ لكلّ علامة تبويبٍ نصوصُها، وما أُغلق منها يعود.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
