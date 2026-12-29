# -*- coding: utf-8 -*-
"""فحصُ `patches/core/mihrabPhoneStart.ts` [PHN-01 · T404]: وصلُ شاشة البداية بالمنضدة وبما تفتحه، بقراءة نصّه: لا متصفّحَ في L0.
والمنطقُ في ‏mihrabStart.ts، يشغّله `tests/apply/phone_start.test.mjs`.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.mihrabPhoneStart_ts`.
"""
import json
import os
import re

from lint_checks._framework import ROOT, _read, check


def _flat(*parts):
    return re.sub(r"\s+", " ", re.sub(r"(?<![:\\])//.*", "", re.sub(r"/\*.*?\*/", "", _read(os.path.join(ROOT, *parts)), flags=re.S)))


@check("شاشةُ البداية: لا تعمل على الحاسوب، ولا تسبق ملفّاتِ آخر مرّة، وتتبع ما يُفتح ويُغلق، ولا يُسأل صاحبُ المشروع الجديد أيثق به، واسمُها ما يبحث عنه L2 [T404]",
       subject="patches/core/mihrabPhoneStart.ts", reads=["tests/bundle/check_injected.py"])
def _phone_start_wiring():
    flat = _flat("patches", "core", "mihrabPhoneStart.ts")
    for what, needle in (
        ("تسجّل مستمعين على الحاسوب", "super(); if (!isMobile) { return; }"),
        ("تظهر لحظةً قبل أن تعود ملفّاتُ آخر مرّة", "groupsService.whenReady.then(() => {"),
        ("تبقى فوق ملفٍّ فُتح", "this.groups.add(group.onDidModelChange(() => { this.soon.schedule();"),
        ("لا تتبع مجموعةً جديدة", "for (const event of [groupsService.mainPart.onDidAddGroup, groupsService.mainPart.onDidRemoveGroup]) { this._register(event(() => { this.follow(); soon(); })); }"),
        ("تبقى فوق مجلّدٍ فُتح", "this._register(contextService.onDidChangeWorkbenchState(soon)); this._register(contextService.onDidChangeWorkspaceFolders(() => { this.opened = true; this.checkEmpty().catch(onUnexpectedError); soon(); }));"),
        ("تبقى بعد أن يصير الجهازُ لوحيًّا", "this._register(layoutService.onDidLayoutMainContainer(soon));"),
        ("لا تعود بعد «الملفّات»", "this._register(layoutService.onDidChangePartVisibility(() => { this.checkEmpty().catch(onUnexpectedError); soon(); }));"),
        ("لا تعرف أنّها في التطبيق", "this._register(shell.onDidConnect(() => { this.findProjects(); soon(); }));"),
        ("لا يظهر الاستنساخُ حين يحضر Git", "if (e.affectsSome(GIT_KEYS)) { soon(); }"),
        ("تظهر على جهازٍ لوحيّ", "phone: this.layoutService.mainContainer.classList.contains(PHONE_CLASS),"),
        ("يقرؤها قارئُ الشاشة تحت «الملفّات»", "sidebar: this.layoutService.isVisible(Parts.SIDEBAR_PART),"),
        ("تغيب في أوّل فتحٍ للتطبيق، أو تبقى فوق مشروع", "if (this.contextService.getWorkbenchState() === WorkbenchState.EMPTY) { return 'none'; } const { folders } = this.contextService.getWorkspace(); return folders.length === 1 && isProjectsRoot(this.shell.app, folders[0].uri.path) ? 'projects' : this.empty ? 'empty' : 'other';"),
        ("لا تسأل عن المفتوح", "folder: this.folder(), });"),
        ("لا يُعاد رسمُها حين تتغيّر المشاريع", "const drawn = JSON.stringify([app, rows, this.projects]);"),
        ("تقدّم مشروعًا لأنّ مجلّدًا باسمه فُتح من مكانٍ آخر", ".filter(uri => isEqual(dirname(uri), root))"),
        ("تَعِد بوعد المتصفّح ومن ورائها خادم", "server: !!this.environmentService.remoteAuthority && !this.shell.app,"),
        ("فوق ملفٍّ مفتوحٍ في مجموعةٍ أخرى", "editors: this.groupsService.mainPart.groups.some(group => !group.isEmpty),"),
        ("تعرض المجلّدَ حيث لا يختاره المتصفّح", "folders: !!HasWebFileSystemAccess.getValue(this.contextKeyService),"),
        ("تبقى بعد أن يُفتح شيء", "if (!this.shown) { this.element.remove(); return; }"),
        ("تعرض مشروعًا حُذف من «الملفّات»", "append(editor, this.element); this.readProjects().catch(onUnexpectedError);"),
        ("تنشئ فوق مشروعٍ قائم", "validateInput: async value => projectNameProblem(value, existing),"),
        ("لا ترى المشاريعَ القائمة لمن لمس قبل أن يُعرف جذرُها، فتكرّر الاسم", "const root = await this.projectsRoot(), existing = await this.existing(root) ?? [];"),
        ("تثق بمجلّدٍ كان قائمًا ولم يُنشأ الآن", "if (await this.fileService.exists(folder)) { this.notificationService.error(NAME_TAKEN); return; } await this.fileService.createFolder(folder);"),
        ("تُخفي ما زاد على ثلاثة مشاريع", "if (this.projects.length > PROJECTS_SHOWN) { this.row('project', 'folder-library', 'كل المشاريع', undefined, () => this.pickProject()); }"),
        ("لا يفتح «كل المشاريع» ما اختير", "if (picked) { await this.open(joinPath(this.root!, picked.name)); }"),
        ("تترك مشروعًا جديدًا على «الملفّات» الفارغة [T975]", "if (this.opened) { this.opened = false; this.uncover(); }"),
        ("لا تسأل عند الإقلاع أفارغٌ المشروع [T975]", "this.follow(); this.findProjects(); this.checkEmpty().catch(onUnexpectedError);"),
        ("تُخفي «الملفّات» على الجهاز اللوحيّ، أو في مشروعٍ فيه ملفّات [T975]", "if (this.folder() === 'empty' && !this._store.isDisposed && this.layoutService.mainContainer.classList.contains(PHONE_CLASS)) { this.layoutService.setPartHidden(true, Parts.SIDEBAR_PART); }"),
        ("تقول «مشروعك جاهز» فوق ملفّاتٍ لم تُقرأ [T975]", "if (this.empty !== (files?.length === 0)) {"),
        ("تصدّق قراءةً قديمة، فتقول «مشروعك جاهز» فوق ملفّ [T975]", "const asked = ++this.asked, { folders } = this.contextService.getWorkspace();"),
        ("تصدّق قراءةً سُئل بعدها [T975]", "if (asked !== this.asked) { return; }"),
        ("تصدّق قراءةً بدأت قبل أن يُنشأ الملفّ [T975]", "this.empty = false; this.asked++;"),
        ("لا تعود حين يُحذف كلُّ ما في المشروع [T975]", "if (group.isEmpty) { this.checkEmpty().catch(onUnexpectedError); }"),
        ("تكتب فوق ملفٍّ قائم [T975]", "if (await this.fileService.exists(resource)) { this.notificationService.error(FILE_TAKEN); return; } await this.fileService.createFile(resource);"),
        ("لا تفتح الملفَّ الذي أنشأته [T975]", "await this.editorService.openEditor({ resource, options: { pinned: true } });"),
        ("تسكت حين يفشل صفّ", "Promise.resolve(run()).catch(onUnexpectedError);"),
        ("تنشئ الاسمَ بمسافاته", "}))?.trim();"),
        ("تسكت حين لا يُنشأ المشروع", "} catch { this.notificationService.error('تعذّر إنشاء المشروع."),
        ("تسكت حين لا يُنشأ الملفّ [T975]", "} catch { this.notificationService.error(this.shell.app ? 'تعذّر إنشاء الملف."),
        ("تثق بمجلّدٍ سبقها إليه استنساخ", "if ((await this.fileService.resolve(folder)).children?.length !== 0) { this.notificationService.error(NAME_TAKEN); return; } } catch"),
        ("تُبقي الثقةَ لمسارِ مشروعٍ حُذف، فيرثها ما يُستنسخ مكانَه", "const deleted = existing && this.trustService.getTrustedUris().filter(uri => isEqual(dirname(uri), root) && !existing.includes(basename(uri))); if (deleted?.length) { await this.trustService.setUrisTrust(deleted, false); }"),
        ("تُبقي الثقةَ لما حُذف أو استُبدل من «الملفّات» أو من الطرفيّة", "const replaced = this.trustService.getTrustedUris().filter(uri => isEqual(dirname(uri), root) && e.contains(uri, FileChangeType.DELETED, FileChangeType.UPDATED)); if (replaced.length) { this.trustService.setUrisTrust(replaced, false).catch(onUnexpectedError); }"),
        ("لا تراقب مجلّدَ المشاريع", "this._register(this.fileService.watch(root, { recursive: false, excludes: [] }));"),
        ("لا تبدأ مراقبةَ المشاريع", "if (this.shell.app && !this.watched) { this.watched = true; this.projectsRoot().then(root => { this.watchProjects(root); return this.readProjects(); }).catch(err => { this.watched = !!this.root; onUnexpectedError(err); }); }"),
        ("تستنسخ قبل أن تنسى الثقةَ بما حُذف، أو تسكت حين لا تقدر", "try { await this.readProjects(); } catch { this.notificationService.error('تعذّرت قراءة مشاريعك، فلم يبدأ الاستنساخ. أعد المحاولة.'); return; } await this.commandService.executeCommand("),
        ("لا تنسى الثقةَ بما حُذف", "await this.forgetDeleted(root, existing);"),
        ("صفٌّ فيها لا يفعل شيئًا", "case 'firstFile': return this.firstFile(); case 'newProject': return this.newProject(); case 'clone': return this.clone(); case 'openFolder': return this.commandService.executeCommand('workbench.action.files.openFolder'); case 'newFile': return this.commandService.executeCommand('workbench.action.files.newUntitledFile'); case 'openFile': return this.commandService.executeCommand('workbench.action.files.openFile'); }"),
        ("تعرض في مشروعٍ فارغٍ بداياتِ من لا مشروعَ له [T975]", "rows = empty ? [FIRST_FILE] : startRows("),
        ("تسأل «ماذا تبرمج اليوم؟» داخل مشروع [T975]", ".textContent = empty ? EMPTY_TITLE : TITLE;"),
        ("تسأل صاحبَ المجلّد الفارغ أيثق به", "await this.trustService.setUrisTrust([folder], true);"),
        ("تضيع الثقةُ مع انتقال الصفحة", "await this.storageService.flush(); await this.open(folder);"),
        ("تفتح المشروعَ في نافذةٍ لا يعرفها التطبيق", "this.hostService.openWindow([{ folderUri }], { forceReuseWindow: true })"),
        ("لا تُسجَّل في الإقلاع", "registerWorkbenchContribution2(MihrabPhoneStart.ID, MihrabPhoneStart, WorkbenchPhase.BlockRestore);"),
    ):
        assert needle in flat, f"شاشةُ البداية {what}"
    assert "innerHTML" not in flat, "شاشةُ البداية تكتب ‏innerHTML، والمنضدةُ تمنعه"
    ident = re.search(r"static readonly ID = '([^']+)'", flat).group(1)
    l2 = re.search(r"^_START_ID = '\"([^\"]+)\"'$", _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py")), re.M)
    assert l2 and l2.group(1) == ident, f"‏L2 يبحث عن غير اسم المساهمة «{ident}»"


@check("شاشةُ البداية تفتح ما هو موجود: خطوةُ الجولة وأمرُ الاستنساخ في إضافة الترحيب، ومجلّدُ المشاريع كما ينشئه التطبيق [T404]",
       subject="patches/core/mihrabPhoneStart.ts",
       reads=["patches/core/mihrabStart.ts", "patches/core/mihrabPhone.ts", "patches/core/mihrabPhoneHead.ts", "extensions/mihrab-welcome/package.json",
              "extensions/mihrab-welcome/phone-git.js", "extensions/mihrab-welcome/open-tour.js", "android/src/dev/mihrab/android/ServerService.java"])
def _phone_start_targets():
    flat, pkg = _flat("patches", "core", "mihrabPhoneStart.ts"), json.loads(_read(os.path.join(ROOT, "extensions", "mihrab-welcome", "package.json")))
    tour = re.search(r"\{ category: '([^'#]+)#([^']+)', step: '([^']+)' \}", flat)
    assert tour, "«ما الذي لا يعمل هنا؟» لا يفتح خطوةً بعينها"
    owner, category, step = tour.groups()
    assert owner == f"{pkg['publisher']}.{pkg['name']}", f"الجولةُ من غير إضافة الترحيب: {owner}"
    steps = {w["id"]: [s["id"] for s in w["steps"]] for w in pkg["contributes"]["walkthroughs"]}
    assert step in steps.get(category, ()), f"لا خطوةَ «{step}» في الجولة «{category}»"
    clone = re.search(r"private async clone\(\): Promise<void> \{ .*? await this\.commandService\.executeCommand\('([^']+)'\)", flat).group(1)
    assert f'clone: "{clone}"' in _flat("extensions", "mihrab-welcome", "phone-git.js"), f"لا أمرَ «{clone}» في إضافة الترحيب"
    start, java = _flat("patches", "core", "mihrabStart.ts"), _flat("android", "src", "dev", "mihrab", "android", "ServerService.java")
    folder = re.search(r"PROJECTS_FOLDER = '([^']+)'", start).group(1)
    assert f'return new File(c.getFilesDir(), "home/{folder}");' in java and "path.endsWith(`/files/home/${PROJECTS_FOLDER}`)" in start, \
        "مجلّدُ المشاريع غيرُ الذي ينشئه التطبيق، فلا شاشةَ بدايةٍ في أوّل فتح"
    assert "isProjectsRoot(this.shell.app, folders[0].uri.path)" in _flat("patches", "core", "mihrabPhoneHead.ts"), "رأسُ الهاتف يقول «projects» فوق شاشة البداية"
    assert "this._register(shell.onDidConnect(soon));" in _flat("patches", "core", "mihrabPhoneHead.ts"), "رأسُ الهاتف لا يعرف مجلّدَ المشاريع حين يتّصل التطبيق"
    assert "'workbench.startupEditor': 'none'," in _flat("patches", "core", "mihrabPhone.ts"), "صفحةُ الترحيب تفتح فوق شاشة البداية"
    assert "'workbench.tips.enabled': false," in _flat("patches", "core", "mihrabPhone.ts"), "المحرّرُ الفارغ على الهاتف يعرض اختصاراتِ لوحة مفاتيح الحاسوب"
    assert 'inspect("startupEditor")?.defaultValue === "none"' in _flat("extensions", "mihrab-welcome", "open-tour.js"), "الجولةُ تفتح فوق شاشة البداية"
