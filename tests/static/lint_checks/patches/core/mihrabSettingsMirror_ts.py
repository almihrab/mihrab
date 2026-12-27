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
        ("تعمل في متصفّحٍ لا تطبيقَ وراءه", "if (shell.app && !started) {"),
        ("لا تبدأ إن اتّصل التطبيقُ بعدها", "this._register(shell.onDidConnect(start)); start();"),
        ("تكتب في المشاريع", "joinPath(dirname(dirname(server.settingsPath)), 'mihrab-settings')"),
        ("تترك نصفَ ملفٍّ إن أُغلق التطبيقُ وهي تكتب", "new Side(this.fileService, name => joinPath(folder, name), true);"),
        ("تترك نصفَ ملفٍّ إن أُغلق التطبيقُ وهي تكتب", "this.atomic ? { atomic: { postfix: TMP } } : undefined"),
        ("تنسخ وتعيد بغير التسلسل المختبَر", "const { copy, lost, settings } = await openMirror(page, mirror, { marked: () => this.storageService.getBoolean(PAGE_KEY, StorageScope.APPLICATION, false), mark: () => this.mark(), exists: () => has(this.fileService, folder), create: async () => { await this.fileService.createFolder(folder); }, });"),
        ("تظنّ ما تعذّر النظرُ إليه غائبًا", "try { await files.stat(resource); return true; } catch (e) { if (toFileOperationResult(e) === FileOperationResult.FILE_NOT_FOUND) { return false; } throw e; }"),
        ("تنسخ ما بقي من كتابةٍ لم تتمّ", "c => c.isFile && !c.name.endsWith(TMP)"),
        ("تُعلَّم في الذاكرة وحدَها", "this.storageService.store(PAGE_KEY, true, StorageScope.APPLICATION, StorageTarget.MACHINE); return this.storageService.flush();"),
        ("تظنّ ما تعذّرت قراءتُه غائبًا", "if (toFileOperationResult(e) === FileOperationResult.FILE_NOT_FOUND) { return undefined; } throw e;"),
        ("لا تتبع الإعداداتِ والاختصاراتِ والمقتطفات", "if (e.affects(settingsResource) || e.affects(keybindingsResource) || e.affects(snippetsHome)) { later.schedule(); }"),
        ("تكتب نسختين معًا", "running = running.then(() => copy.run())"),
        ("تسكت عن الضياع", "if (lost) { this.notificationService.prompt(Severity.Warning, lossMessage(settings,"),
        ("تطمئن على مشاريعَ لم تنظر إليها", "await this.hasProjects(joinPath(server.userHome, 'projects'))"),
        ("تذكر الثقةَ ولا مجلّدَ ينتظرها", "await this.trustService.workspaceTrustInitialized; return this.contextService.getWorkbenchState() !== WorkbenchState.EMPTY && !this.trustService.isWorkspaceTrusted();"),
        ("تخفي خبرَها قبل أن يُقرأ", "[{ label: 'حسنًا', run: () => { } }], { sticky: true });"),
    ):
        assert needle in page, f"نسخةُ الإعدادات {what}"
    service = _flat("android", "src", "dev", "mihrab", "android", "ServerService.java")
    assert 'new File(c.getFilesDir(), "home/projects")' in service and 'e.put("HOME", root + "/home")' in service, "مجلّدُ المشاريع ليس حيث تنظر نسخةُ الإعدادات"
    l2 = re.search(r"^_MIRROR_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    ident = re.search(r"static readonly ID = '([^']+)'", page).group(1)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"
