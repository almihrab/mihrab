# -*- coding: utf-8 -*-
"""فحصُ `build/patch_web_tabs.py` [WEB-03 · T658]: المُرقِّعُ على لقطة L1.
والمعرّفُ وقفلُه يقيسهما `tests/apply/tab_window.test.mjs`، والاسترجاعُ في `patches/core/mihrabTabRecovery_ts.py`، ورسالةُ المجلّد في `mihrabFolderPickLost_ts.py`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_web_tabs`.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._framework import M, ROOT, check

_SNAP = "tests/apply/snapshot/"
_ENTRY = "src/vs/workbench/workbench.web.main.ts"
_MAIN = "src/vs/workbench/browser/web.main.ts"
_TRACKER = "src/vs/workbench/services/workingCopy/browser/workingCopyBackupTracker.ts"
_DIALOG = "src/vs/workbench/services/dialogs/browser/fileDialogService.ts"
_HOST = "src/vs/workbench/services/host/browser/browserHostService.ts"
_NEW = {n: "src/vs/workbench/browser/" + n for n in ("mihrabTabWindow.ts", "mihrabTabRecovery.ts", "mihrabFolderPick.ts", "mihrabFolderPickLost.ts")}
# كلُّه لا بعضُه: سطرٌ مقلوبٌ فيه يُبقي الشكلَ ولا ينسخ شيئًا
_BACKUP_NOW = """	private backupNow(): void {
		for (const workingCopy of this.workingCopyService.modifiedWorkingCopies) {
			const version = this.getContentVersion(workingCopy);
			if (this.workingCopyBackupService.hasBackupSync(workingCopy, version)) {
				continue;
			}
			workingCopy.backup(CancellationToken.None).then(backup => {
				if (workingCopy.isModified() && this.getContentVersion(workingCopy) === version) {
					return this.workingCopyBackupService.backup(workingCopy, backup.content, version, backup.meta);
				}
				return undefined;
			}).catch(error => this.logService.error(error));
		}
	}
"""
# الملفّ ← المرساة، ثمّ ما يضيفه المرقِّعُ (نمطًا) وما كان مكانَه، وما يفسد إن غاب. وما سوى ذلك لا يتغيّر.
_EDITS = {
    _ENTRY: ("//#region --- workbench contributions", (
        (r"\n// mihrab-web-tabs: .*\nimport '\./browser/mihrabTabRecovery\.js';\nimport '\./browser/mihrabFolderPickLost\.js';\n", "",
         "نصوصُ العلامات المغلقة لا تعود، أو لا يُقال إنّ المجلّدَ لم يُفتح"),)),
    _DIALOG: ("showDirectoryPicker({", (
        (r"import \{ folderPick \} from '\.\./\.\./\.\./browser/mihrabFolderPick\.js'; // mihrab-web-tabs\n", "", "لا يستورد ما يستعمله"),
        (r"await folderPick\.during\(\(\) => activeWindow\.showDirectoryPicker\(\{ \.\.\.\{ startIn \} \}\)\); // mihrab-web-tabs: .*",
         "await activeWindow.showDirectoryPicker({ ...{ startIn } });", "لا علامةَ والمنتقي مفتوح، فيضيع المجلّدُ بلا رسالة"))),
    _MAIN: ("const workspace = this.resolveWorkspace();", (
        (r"import \{ claimTabWindow, isTabId \} from '\./mihrabTabWindow\.js'; // mihrab-web-tabs\n", "", "لا يستورد ما يستعمله"),
        (r"(?<=private async initServices\(\): Promise<\{ serviceCollection: ServiceCollection; configurationService: IWorkbenchConfigurationService; logService: ILogService \}> \{\n"
         r"\t\tconst serviceCollection = new ServiceCollection\(\);\n)((?:\n|\t\t//.*\n)*)\t\tconst workspace = await claimTabWindow\(this\.resolveWorkspace\(\)\);",
         r"\1\t\tconst workspace = this.resolveWorkspace();", "المعرّفُ لا يُحجز قبل كلّ تخزين، فتبقى العلاماتُ على معرّفٍ واحد"),
        (r"(?<=return userDataProfilesService\.getProfileForWorkspace\(workspace\))\n\t+\?\? \(isTabId\(workspace\.id\) \? "
         r"userDataProfilesService\.getProfileForWorkspace\(UNKNOWN_EMPTY_WINDOW_WORKSPACE\) : undefined\)\n\t+\?\?(?= userDataProfilesService\.defaultProfile;)",
         " ??", "العلامةُ الجديدة تعود إلى الملفّ الشخصيّ الافتراضيّ"))),
    _HOST: ("if (newWindowProfile && !newWindowProfile.isDefault) {", (
        (r"if \(newWindowProfile\) \{ // mihrab-web-tabs: .*", "if (newWindowProfile && !newWindowProfile.isDefault) {", "نافذةٌ جديدةٌ بالملفّ الافتراضيّ تُفتح بملفّ العلامة الأولى"),)),
    _TRACKER: ("workingCopyEditorService, editorService);", (
        (r"import \{ addDisposableListener \} from '.*/dom\.js'; // mihrab-web-tabs\nimport \{ mainWindow \} from '.*/window\.js';\nimport \{ CancellationToken \} from '.*/cancellation\.js';\n",
         "", "لا يستورد ما يستعمله"),
        (r"\n\t\tthis\._register\(addDisposableListener\(mainWindow\.document, 'visibilitychange', \(\) => \{\n\t+if \(mainWindow\.document\.visibilityState === 'hidden'\) \{\n"
         r"\t+this\.backupNow\(\);\n\t+\}\n\t+\}\)\);\n", "", "ما كُتب في الثانية الأخيرة يضيع حين يُنهي الهاتفُ الصفحة"),
        (r"\n\t// mihrab-web-tabs: .*\n" + re.escape(_BACKUP_NOW), "",
         "النسخُ الفوريّ يعيد نسخةً حُفظ ملفُّها أو تغيّر نصُّها"))),
}


def _run(tree):
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_web_tabs.py"), tree],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stderr or r.stdout).strip()


def _raw(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


def _put(tree, texts):
    for rel, text in texts.items():
        path = os.path.join(tree, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(text)


@check("علاماتُ التبويب: المُرقِّعُ يضيف ما قُصد وحدَه مرّةً في كلّ ملفّ، ويُعيد التشغيلَ بلا أثر، وعلى CRLF، ويفشل إن غابت مرساةٌ أيًّا كانت [T658]",
       subject="build/patch_web_tabs.py", reads=[*(_SNAP + f for f in _EDITS), "patches/manifest.py", *("patches/core/" + n for n in _NEW)])
def _web_tabs_patcher():
    assert ("patcher", "build/patch_web_tabs.py", ".") in [tuple(x) for x in M.APPLY_STEPS], "ليست خطوةً في APPLY_STEPS"
    tmp = tempfile.mkdtemp(prefix="mihrab-web-tabs-")
    read = lambda: {f: _raw(os.path.join(tmp, *f.split("/"))) for f in _EDITS}  # noqa: E731
    try:
        before = {f: _raw(os.path.join(ROOT, *(_SNAP + f).split("/"))) for f in _EDITS}
        _put(tmp, before)
        code, out = _run(tmp)
        assert code == 0, f"المُرقِّعُ فشل على اللقطة: {out}"
        after = read()
        for f, (_anchor, edits) in _EDITS.items():
            text = after[f]
            for added, old, broken in edits:
                text, count = re.subn(added, old, text)
                assert count == 1, f"{os.path.basename(f)}: {broken}"
            assert text == before[f], f"المُرقِّعُ غيّر في {os.path.basename(f)} غيرَ المقصود"
        placed = sorted(os.path.relpath(os.path.join(b, f), tmp).replace(os.sep, "/") for b, _d, fs in os.walk(tmp) for f in fs)
        assert placed == sorted([*_EDITS, *_NEW.values()]), f"ملفّاتٌ غيرُ المقصودة: {placed}"
        for n, dest in _NEW.items():
            assert _raw(os.path.join(tmp, *dest.split("/"))) == _raw(os.path.join(ROOT, "patches", "core", n)), f"{n} في الشجرة ليس نسخةَ patches/core"
        code, out = _run(tmp)
        assert code == 0 and read() == after, f"التشغيلُ الثاني غيّر ملفًّا أو فشل: {out}"
        crlf = lambda texts: {f: t.replace("\n", "\r\n") for f, t in texts.items()}  # noqa: E731
        _put(tmp, crlf(before))
        code, out = _run(tmp)
        assert code == 0 and read() == crlf(after), f"المُرقِّعُ على CRLF ليس كما على LF: {out}"
        for f, (anchor, _edits) in _EDITS.items():
            moved = before[f].replace(anchor, "x")
            assert moved != before[f], f"مرساةُ {os.path.basename(f)} ليست في اللقطة كما يفترضها الفحص"
            _put(tmp, {**before, f: moved})
            code, _ = _run(tmp)
            assert code != 0 and read()[f] == moved, f"المُرقِّعُ مرّ بلا مرساةٍ في {os.path.basename(f)}، أو كتب الملفَّ وهو يفشل"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
