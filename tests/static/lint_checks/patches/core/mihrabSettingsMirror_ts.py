# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabSettingsMirror.ts` [PHN-01 · T781]: الإعداداتُ لا تضيع مع تخزين الصفحة في تطبيق أندرويد.
وما يُستعاد وما يُنسخ وما يقال يقيسه `tests/apply/phone_mirror.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabSettingsMirror_ts`.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


def _flat(*parts):
    return re.sub(r"\s+", " ", re.sub(r"(?<![:\\])//.*", "", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, *parts)), flags=re.S)))


@check("نسخةُ الإعدادات خارج الصفحة: في تطبيق أندرويد وحدَه، وتُعاد قبل أن يُنسخ فوقها، وبعد تمامها تُعلَّم، ويقال لصاحبها [T781]",
       subject="patches/core/mihrabSettingsMirror.ts",
       reads=["android/src/dev/mihrab/android/ServerService.java", "tests/bundle/check_injected.py"])
def _settings_mirror_wiring():
    page = _flat("patches", "core", "mihrabSettingsMirror.ts")
    for what, needle in (
        ("تسجّل مستمعين على الحاسوب", "super(); if (!isMobile) { return; }"),
        ("تعمل في متصفّحٍ لا تطبيقَ وراءه", "if (shell.app && !this.started) {"),
        ("لا تبدأ إن اتّصل التطبيقُ بعدها", "this._register(shell.onDidConnect(start)); start();"),
        ("تكتب في المشاريع", "return joinPath(dirname(dirname(machineSettings)), 'mihrab-settings');"),
        ("تترك نصفَ ملفٍّ إن أُغلق التطبيقُ وهي تكتب", "new Side(this.fileService, name => joinPath(folder, name), true);"),
        ("تترك نصفَ ملفٍّ إن أُغلق التطبيقُ وهي تكتب", "this.atomic ? { atomic: { postfix: TMP } } : undefined"),
        ("تنسخ وتعيد بغير التسلسل المختبَر", "const opened = await openMirror(page, mirror, { marked: async () => await has(this.fileService, mark) ? (await this.fileService.readFile(mark)).value.toString() as MirrorMark : undefined, mark: async text => { await this.fileService.writeFile(mark, VSBuffer.fromString(text)); }, exists: () => has(this.fileService, folder), create: async () => { await this.fileService.createFolder(folder); }, reopen: () => this.reopen(), }); if (!opened || this.forgotten || this._store.isDisposed) { return; } mainWindow.sessionStorage.removeItem(REOPENED_KEY); const { copy, lost, settings, unsaved } = opened;"),
        ("تظنّ ما تعذّر النظرُ إليه غائبًا", "try { await files.stat(resource); return true; } catch (e) { if (toFileOperationResult(e) === FileOperationResult.FILE_NOT_FOUND) { return false; } throw e; }"),
        ("تنسخ ما بقي من كتابةٍ لم تتمّ", "c => c.isFile && !c.name.endsWith(TMP)"),
        ("تُعلَّم في غير مخزن النصوص، فتظنّ مخزنًا فارغًا سليمًا", "const mark = joinPath(this.environmentService.userRoamingDataHome, MARK_FILE);"),
        ("تنسخ ما لم يُحفظ من غير مكانه", "const backups = joinPath(this.environmentService.userRoamingDataHome, 'Backups');"),
        ("تنسخ ما لم يُحفظ من غير مكانه", "`${name}/`.startsWith(UNSAVED) ? joinPath(backups, name.slice(UNSAVED.length)) : joinPath(dirname(snippetsHome), name), false);"),
        ("لا تنظر في ما لم يُحفظ", "await this.walk(UNSAVED.slice(0, -1), found); return found;"),
        ("تفتح الصفحةَ من جديدٍ بلا نهاية", "if (times >= 2) { return false; } mainWindow.sessionStorage.setItem(REOPENED_KEY, String(times + 1)); this.hostService.reload()"),
        ("تظنّ ما تعذّرت قراءتُه غائبًا", "if (toFileOperationResult(e) === FileOperationResult.FILE_NOT_FOUND) { return undefined; } throw e;"),
        ("لا تتبع الإعداداتِ والاختصاراتِ والمقتطفاتِ وما لم يُحفظ", "if (e.affects(settingsResource) || e.affects(keybindingsResource) || e.affects(snippetsHome) || e.affects(backups)) { later.schedule(); }"),
        ("تكتب نسختين معًا", "this.running = this.running.then(() => copy.run())"),
        ("لا تُحذف مع بيانات المستخدم", "const FORGET_COMMAND = '_mihrab.forgetSettingsMirror';"),
        ("تُفشل إعادةَ التعيين حيث لا نسخة", "CommandsRegistry.registerCommand(FORGET_COMMAND, () => forget?.());"),
        ("تُكتب من جديدٍ بعد حذفها", "this.forgotten = true; this.watching.clear(); await this.started; await this.running;"),
        ("تمحو البياناتِ والنسخةُ باقية", "if (!server) { throw new Error('no remote environment'); } const folder = mirrorFolder(server.settingsPath); if (await has(this.fileService, folder)) { await this.fileService.del(folder, { recursive: true }); }"),
        ("تتوقّف بعد محوٍ فشل، أو تسكت عنه", "} catch (e) { this.logService.error('[mihrab] settings mirror', e); this.forgotten = false; this.begin(); throw new Error('تعذّر محو بياناتك، فلم يُمحَ شيء. أعد فتح التطبيق ثم حاول من جديد.'); }"),
        ("لا تُحذف إن فشل بدؤها", "this.begin(); forget = () => this.forget();"),
        ("لا تُحذف إن فشل بدؤها", "this.started = this.start().catch(e => this.logService.error('[mihrab] settings mirror', e));"),
        ("تُكتب من جديدٍ بعد حذفها", "const later = this.watching.add(new RunOnceScheduler("),
        ("تُكتب من جديدٍ بعد حذفها", "this.watching.add(this.fileService.onDidFilesChange("),
        ("تسكت عن الضياع", "if (lost) { const mine = `${UNSAVED}${this.contextService.getWorkspace().id}/`, here = unsaved.filter(name => name.startsWith(mine)).length; this.notificationService.prompt(Severity.Warning, lossMessage({ settings, here, elsewhere: here < unsaved.length,"),
        ("تطمئن على مشاريعَ لم تنظر إليها", "await this.hasProjects(joinPath(server.userHome, 'projects'))"),
        ("تذكر الثقةَ ولا مجلّدَ ينتظرها", "await this.trustService.workspaceTrustInitialized; return this.contextService.getWorkbenchState() !== WorkbenchState.EMPTY && !this.trustService.isWorkspaceTrusted();"),
        ("لا تدلّ على بقيّة النصوص", "...here > 1 ? [{ label: 'اعرضها', run: () => { this.commandService.executeCommand('workbench.action.showAllEditors'); } }] : [],"),
        ("تخفي خبرَها قبل أن يُقرأ", "{ label: 'حسنًا', run: () => { } }, ], { sticky: true }); if (here) { await this.show(); }"),
        ("تعيد النصَّ خلف صفحة الترحيب", "await this.lifecycleService.when(LifecyclePhase.Eventually);"),
        ("تأخذ صاحبَها ممّا فتحه", "if (text && (!activeEditor || activeEditor.typeId === WELCOME)) { await this.editorService.openEditor(text.editor, { pinned: true, preserveFocus: true }, text.groupId); }"),
    ):
        assert needle in page, f"نسخةُ الإعدادات {what}"
    service = _flat("android", "src", "dev", "mihrab", "android", "ServerService.java")
    assert 'new File(c.getFilesDir(), "home/projects")' in service and 'e.put("HOME", root + "/home")' in service, "مجلّدُ المشاريع ليس حيث تنظر نسخةُ الإعدادات"
    l2 = re.search(r"^_MIRROR_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    ident = re.search(r"static readonly ID = '([^']+)'", page).group(1)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"
