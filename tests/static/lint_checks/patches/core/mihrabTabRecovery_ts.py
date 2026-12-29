# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabTabRecovery.ts` [WEB-03 · T658]: استرجاعُ نصوص العلامات المغلقة، بقراءة نصّه: لا متصفّحَ في L0.
والمعرّفُ وقفلُه في ‏mihrabTabWindow.ts، يشغّلهما `tests/apply/tab_window.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabTabRecovery_ts`.
"""
import json
import os
import re

from lint_checks._framework import ROOT, _read, check

_WRITE = "await this.backupService.backup(target, bufferToReadable(text), undefined, isTaken ? undefined : content.meta);"
_WANT = (
    ("يعمل حيث لا عزل، فيأخذ نصَّ علامةٍ حيّة", "if (!tabWindows.id) { return; }"),
    ("لا يبدأ أبدًا", "this.run().catch(error => this.logService.error(error));"),
    ("يقرأ مجلّدًا غيرَ مجلّد النسخ في المنبع", "this.home = joinPath(environmentService.userRoamingDataHome, 'Backups');"),
    ("لا يُعرف متى غادرت علامة", "this._register(addDisposableListener(mainWindow.document, 'visibilitychange', () => tabWindows.touch())); this._register(addDisposableListener(mainWindow, 'pagehide', () => tabWindows.touch()));"),
    ("يسبق العلاماتِ التي يعيدها المتصفّحُ معًا إلى نصوصها", "const SETTLE = 3000;"),
    ("يسبق العلاماتِ التي يعيدها المتصفّحُ معًا إلى نصوصها", "when(LifecyclePhase.Eventually); await timeout(SETTLE);"),
    ("يقرأ علامتَه، أو مجلّدًا ليس لعلامة", "filter(name => isTabId(name) && name !== tabWindows.id)"),
    ("لا يبدأ بآخر ما استُعمل", "sort((a, b) => tabWindows.lastUsed(b) - tabWindows.lastUsed(a));"),
    ("لا يسأل ثانيةً عن علامةٍ قد تعود", "waiting = await this.visit(waiting);"),
    ("يسأل عنها بلا مهلة", "const ASK_AGAIN = 5000;"),
    ("يأخذ نصَّ علامةٍ حيّة", "const closed = await tabWindows.withClosedTab(name, async () => {"),
    ("يأخذ نصَّ علامةٍ يُعاد تحميلُها", "if (tabWindows.mayReturn(name)) { waiting.push(name); return; } try { restored += await this.restoreAll(name, backups); } catch (error) { if (await this.hasText(name)) { this.fail(error); } }"),
    ("خطأٌ في نصٍّ يوقف البقيّة", "if (await this.restore(name, backups, backup)) { restored++; } } catch (error) { this.fail(error); }"),
    ("يسكت حين لا يعود نصّ", "if (this.failed) { this.notificationService.warn("),
    ("يحذّر من نصٍّ حُذف أو استعادته علامةٌ أخرى", "if (await this.isInStore(file.resource)) { return true; }"),
    ("زرُّه يفتح نصًّا من مرّةٍ سابقة", "this.failed = false; this.hidden = undefined;"),
    ("يسكت حين لا يعود نصّ", "this.failed = true; this.logService.error(error);"),
    ("يقول «في علامةٍ أخرى» ولا نصَّ فيها، أو لصاحبة «نافذة جديدة»", "elsewhere ||= !closed && name !== tabWindows.opener && await this.hasText(name);"),
    ("يقوله عند كلّ إعادة تحميل", "if (elsewhere && tabWindows.isNew && !this.saidElsewhere) {"),
    ("يفتح نسخةَ دفترٍ نصًّا", "if (backup.typeId !== NO_TYPE_ID) { tabWindows.keep(name); this.sayKept(); return false; }"),
    ("لا يقول في «نافذة جديدة» أين يعود ما لا يُنقل", "if (tabWindows.opener !== undefined && !this.saidKept) { this.saidKept = true; this.notificationService.info("),
    ("ينقل نصَّ صاحبةٍ حيّةٍ بلا قفل", "filter(name => name !== FIRST_TAB || tabWindows.opener !== '')"),
    ("يكتب فوق نصٍّ بالاسم نفسه", "const isTaken = this.workingCopyService.has(backup) || await this.isStored(backup);"),
    ("يحذف نصًّا لم يعد، أو يفتح المكرَّرَ مرّتين بعد انقطاع", "if ((isUntitled && !text.byteLength) || await this.isHere(backup, text, isUntitled || isTaken)) { await backups.discardBackup(backup); return false; }"),
    ("يعدّ كلَّ نصٍّ مكرَّرًا فيحذفه", "if (mine.typeId === NO_TYPE_ID && ((orUntitled && mine.resource.scheme === Schemas.untitled) || mine.resource.toString() === backup.resource.toString())) { const content = await this.backupService.resolve(mine); if (content && (await streamToBuffer(content.value)).equals(text)) { return true; } }"),
    ("لا تعرف العلامةُ العائدةُ أنّ نصَّها نُقل", "tabWindows.markMoved(name);"),
    ("يعود النصُّ خلف صفحة الترحيب فلا يُرى على الهاتف، أو يغيّر ما أمام صاحبه", "return !this.editorService.activeEditor || this.editorService.activeEditor.typeId === WELCOME;"),
    ("يعود النصُّ خلف صفحة الترحيب فلا يُرى على الهاتف، أو يغيّر ما أمام صاحبه", "const isShown = !this.anyOpened && (tabWindows.opener === undefined ? this.isWelcome() : !this.editorService.activeEditor); this.anyOpened = true;"),
    ("يُظهر نصًّا أقدم، وأحدثُها خلف الترحيب", "await this.showMine(); if (!await this.fileService.exists(this.home)) {"),
    ("يغيّر ما أمام صاحبه في علامةٍ أُعيد تحميلُها", "if (!tabWindows.isNew || tabWindows.opener !== undefined || !this.isWelcome()) { return; }"),
    ("يُظهر نصًّا أقدم، وأحدثُها خلف الترحيب", "getEditors(EditorsOrder.MOST_RECENTLY_ACTIVE).find(({ editor }) => editor.isDirty()); if (mine) { this.anyOpened = true; await this.editorService.openEditor(mine.editor, { pinned: true, preserveFocus: true }, mine.groupId); }"),
    ("يقطع اسمٌ طويلٌ زرَّ الرسالة على الهاتف", "const NARROW = 480;"),
    ("يقطع اسمٌ طويلٌ زرَّ الرسالة على الهاتف", "mainWindow.innerWidth < NARROW ? shortName(fileName) : fileName"),
    ("لا يعرف صفحةَ الترحيب", "const WELCOME = 'workbench.editors.gettingStartedInput';"),
    ("لا زرَّ يُظهر نصًّا عاد خلف غيره", "if (!isShown) { this.hidden ??= target.resource; }"),
    ("لا زرَّ يُظهر نصًّا عاد خلف غيره", "run: () => this.open(hidden, true),"),
    ("يقفز بلوحة المفاتيح، أو لا يُظهر ما طُلب إظهارُه", "preserveFocus: true, inactive: !isShown }"),
    ("يعطي المستعادَ اسمًا مأخوذًا", "if (!this.untitledService.get(resource) && !await this.isStored({ resource, typeId: NO_TYPE_ID })) { return resource; }"),
    ("يكتب فوق نصٍّ وصل المخزنَ بعد الإقلاع", "if (this.backupService.hasBackupSync(copy) || !(this.backupService instanceof WorkingCopyBackupService)) { return this.backupService.hasBackupSync(copy); } return this.isInStore(this.backupService.toBackupResource(copy));"),
    ("يكتب فوق نصٍّ وصل المخزنَ بعد الإقلاع", "try { await provider.readFile(file); return true; } catch (error) { if (toFileSystemProviderErrorCode(error) === FileSystemProviderErrorCode.FileNotFound) { return false; } throw error; }"),
    ("يكتب فوق نصٍّ بالاسم نفسه", "const target = isTaken ? { resource: await this.freeUntitled(), typeId: NO_TYPE_ID } : backup;"),
    ("يكتب فوق نصٍّ وصل المخزنَ بعد الإقلاع", "const provider = this.fileService.getProvider(file.scheme); if (!provider || !hasReadWriteCapability(provider)) { return false; }"),
    ("يترك نصًّا قرأه", "const content = await backups.resolve(backup); if (!content) { return false; }"),
    ("يعدّ الملفَّ المحفوظَ نصًّا جديدًا", "const text = await streamToBuffer(content.value); const isUntitled = backup.resource.scheme === Schemas.untitled;"),
    ("ينسى علامةً قد تعود", "backups.dispose(); } }"),
    ("ينسى علامةً قد تعود", 'another browser tab.")); } return waiting; }'),
    ("يقول «استُعيدت» ولم يعد شيء، أو يسكت", "if (restored) { this.tell("),
    ("لا يقول في أيّ ملفٍّ فُتحت التعديلات", "if (isTaken && !isUntitled) { const fileName = basename(backup.resource); this.tell("),
    ("يفتح الملفَّ الجديدَ ملفًّا على القرص", "...(isUntitled ? { forceUntitled: true } : {}),"),
    ("يفتح الملفَّ الجديدَ ملفًّا على القرص", "const isUntitled = resource.scheme === Schemas.untitled; const editor ="),
    ("يفتح النصَّ فارغًا", "if (!this.editorService.isVisible(editor)) { await editor.resolve(); }"),
    ("لا يسجّل المساهمة", "registerWorkbenchContribution2(MihrabTabRecovery.ID, MihrabTabRecovery, WorkbenchPhase.AfterRestored);"),
)


@check("نصوصُ العلامات المغلقة: لا تُؤخذ من علامةٍ حيّة، ولا يُحذف الأصلُ قبل كتابة النسخة، ولا يُكتب فوق نصّ، ورسائلُها بالعربيّة [T658]",
       subject="patches/core/mihrabTabRecovery.ts", reads=["build/mihrab_ar_supplement.json"])
def _tab_recovery():
    src = _read(os.path.join(ROOT, "patches", "core", "mihrabTabRecovery.ts"))
    flat = re.sub(r"\s+", " ", re.sub(r"//.*", "", re.sub(r"/\*.*?\*/", "", src, flags=re.S)))
    for broken, needle in _WANT:
        assert flat.count(needle) == 1, f"{broken}: {needle}"
    body = flat.split("private async restore(", 1)[1].split("private async isHere(", 1)[0]
    write, drop, show = body.find(_WRITE), body.rfind("await backups.discardBackup(backup);"), body.find("await this.open(target.resource, isShown);")
    assert -1 < write < drop < show, f"الأصلُ يُحذف قبل أن تُكتب النسخة، أو لا يُحذف: {(write, drop, show)}"
    supp = json.loads(_read(os.path.join(ROOT, "build", "mihrab_ar_supplement.json")))
    texts = re.findall(r"localize\('\w+', \"([^\"]+)\"", flat)
    assert len(texts) == 6, f"الفحصُ لا يرى الرسائلَ الخمسَ والزرّ: {texts}"
    missing = [t for t in texts if t not in supp]
    assert not missing, f"رسائلُ بلا ترجمةٍ في mihrab_ar_supplement.json: {missing}"


@check("علامةٌ يُعاد تحميلُها تقول إنّها عائدة قبل تحميل الحزمة، بالمفاتيح التي تقرؤها النواة [T658]",
       subject="patches/core/mihrabTabRecovery.ts", reads=["web/boot.js", "patches/core/mihrabTabWindow.ts"])
def _coming_back():
    keys = dict(re.findall(r"^const (MINE|BACK|OPENER) = '([^']+)';", _read(os.path.join(ROOT, "patches", "core", "mihrabTabWindow.ts")), re.M))
    boot = re.sub(r"^\s*//.*$", "", _read(os.path.join(ROOT, "web", "boot.js")), flags=re.M)
    mark = (f"const tab = sessionStorage.getItem('{keys['MINE']}');\n"
            f"  if (tab) {{ localStorage.setItem('{keys['BACK']}' + tab, String(Date.now())); }}")
    assert -1 < boot.find(mark) < boot.find("await import("), "web/boot.js لا يقول إنّ العلامةَ عائدة قبل الحزمة، أو بمفتاحٍ لا تقرؤه النواة"
    opener = (f"const opener = sessionStorage.getItem('{keys['MINE']}') ?? '';", f"sessionStorage.setItem('{keys['OPENER']}', opener);")
    assert all(boot.count(line) == 1 for line in opener), "«نافذة جديدة» لا تقول من فتحها بالمفتاح الذي تقرؤه النواة، فتبدأ بنصوص علامةٍ أُغلقت [T746]"
