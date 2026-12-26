# -*- coding: utf-8 -*-
"""فحصُ رقعة النواة `patches/core/056-web-local-files.patch` [T422 · T423 · T441 · T593 · T594]: في متصفّحٍ بلا خادمٍ يُعرَض ما يعمل، ويُقال ما وقع.
مِجَسُّ L2 يقيسه في الحزمة بعد بناءٍ كامل، وهذا يقيسه في الرقعة قبل البناء.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.web_local_files`.
"""
import json
import os
import re

from lint_checks._framework import M, ROOT, _read, check

_REL = "patches/core/056-web-local-files.patch"
_WB = "src/vs/workbench/"
_DLG = "services/dialogs/browser/fileDialogService.ts"
_EXP = "contrib/files/browser/explorerViewlet.ts"
_FOLDER = "ContextKeyExpr.or(HasWebFileSystemAccess, OpenFolderWorkspaceSupportContext)"
_NOTIFY = "this.instantiationService.invokeFunction(accessor => accessor.get(INotificationService))"
# (الملفّ، ما يُضاف، ما يُحذف، ماذا ينكسر بلاه)
_WANT = (
    (_DLG, "return this.uploadAndOpenFiles(); // single files can be opened in any browser", "return this.showUnsupportedBrowserWarning('open');",
     "«فتح ملفّ» يعرض حوارَ المجلّدات حيث لا تُفتح [T422]"),
    (_DLG, "if ((error as Error | undefined)?.name === 'AbortError') { return undefined;", "", "إلغاءُ الاختيار يُعرَض خطأً [T593]"),
    (_DLG, _NOTIFY + ".error(localize('pickerError',", "", "خطأُ نافذة الاختيار يمرّ بلا رسالة [T593]"),
    (_DLG, r"if (/^Untitled-\d+$/.test(name)) { // a file that the user named keeps its name "
     "const languageService = this.instantiationService.invokeFunction(accessor => accessor.get(ILanguageService)); "
     "name += languageService.getExtensions(model.getLanguageId()).at(0) ?? PLAINTEXT_EXTENSION; }", "",
     "الملفُّ الجديد ينزل بلا امتداد، أو يتغيّر اسمٌ اختاره صاحبُه (‏Makefile) [T423]"),
    (_DLG, "return void this.downloadTextModel(activeTextModel);", "triggerDownload(VSBuffer.fromString(activeTextModel.getValue()).buffer, basename(activeTextModel.uri));",
     "الحفظُ ينزّل باسمٍ بلا امتدادٍ وبلا رسالة [T423]"),
    (_DLG, "const isDirty = this.instantiationService.invokeFunction(accessor => accessor.get(IWorkingCopyService)).isDirty(model.uri); " + _NOTIFY + ".info(isDirty ? localize('downloadedStaysUnsaved',", "", "الحفظُ ينزّل ولا يقول، أو يقول عن محفوظٍ إنّه غيرُ محفوظ [T423]"),
    (_DLG, "const canOpenRemote = !!remoteExtensionTips || !!virtualWorkspaceExtensionTips; if (canOpenRemote) { buttons.push({ label: localize({ key: 'openRemote',", "",
     "الحوارُ يعرض «فتح بعيد» ولا بعيدَ يُفتح [T441]"),
    (_DLG, "detail: canOpenRemote ? localize('unsupportedBrowserDetail',", "", "نصُّ الحوار يذكر مستودعًا بعيدًا بلا زرٍّ له [T441]"),
    (_EXP, "const openFileButton = `[${openFile}](command:${OpenFileAction.ID})`;", "", "زرُّ «فتح ملفّ» يشغّل أمرًا آخر [T422]"),
    ("browser/parts/editor/editorGroupWatermark.ts", "const openFolderIfSupported: WatermarkEntry = { ...openFolder, when: { web: " + _FOLDER + " } }; "
     "...(isMacintosh && !isWeb ? [openFileOrFolder] : [openFile, openFolderIfSupported]),", "",
     "الصفحةُ الفارغة تعرض «فتح مجلد» واختصارُه لا يفعل شيئًا [T422]"),
    (_EXP, _FOLDER, "",
     "المستكشفُ الفارغ يعرض «فتح المجلد» في متصفّحٍ لا يفتحه [T422]"),
    (_EXP, "openFileButton), when: ContextKeyExpr.and( HasWebFileSystemAccess.toNegated(), OpenFolderWorkspaceSupportContext.toNegated()", "",
     "المستكشفُ الفارغ بلا زرٍّ حيث لا يُفتح مجلّد [T422]"),
    ("services/label/common/labelService.ts",
     "if (isWeb && !this.environmentService.remoteAuthority && workspace.folders.length === 1 && workspace.configuration && "
     "isUntitledWorkspace(workspace.configuration, this.environmentService)) { "
     "return this.doGetSingleFolderWorkspaceLabel(workspace.folders[0].uri, options); }", "",
     "المجلّدُ المفتوح باسم «بدون عنوان (مساحة العمل)»، أو يضيع اسمُ المساحة حيث طلبها المستخدم [T594]"),
    ("contrib/files/browser/views/explorerView.ts", "this._register(this.contextService.onDidChangeWorkspaceFolders(() => { // the name can be that of the only folder setHeader(); this.updateWorkspaceTitleCase(); }));", "",
     "رأسُ المستكشف باسم المجلّد السابق بعد استبداله [T594]"),
    ("contrib/files/browser/views/explorerView.ts", "const showsFolderName = workspace.folders.length === 1 && workspace.folders[0].name === this.name; "
     "const preserveWorkspaceNameCase = showsFolderName || shouldPreserveWorkspaceNameCase(", "",
     "اسمُ المجلّد يظهر بأحرفٍ أولى كبيرةٍ لم يكتبها صاحبُه [T594]"),
)


@check("ملفّاتُ الجهاز في المتصفّح (الرقعة 056): ما لا يعمل لا يُعرَض، وما وقع يُقال، والمجلّدُ باسمه، ونصوصُها بالعربيّة [T422]",
       subject=_REL, reads=["patches/manifest.py", "build/mihrab_ar_supplement.json"])
def _web_local_files():
    steps = [s[1] for s in M.APPLY_STEPS if s[0] == "diff"]
    assert _REL in steps, f"{_REL} ليست في APPLY_STEPS — لا تُطبَّق في البناء"
    assert steps.index("patches/core/050-web-open-folder.patch") < steps.index(_REL), f"{_REL} قبل 050، وهي مكتوبةٌ فوقها"
    text = _read(os.path.join(ROOT, _REL))
    parts = {}
    for part in re.split(r"^diff --git a/", text, flags=re.M)[1:]:
        lines = [l for l in part.splitlines()[1:] if not l.startswith(("+++", "---"))]
        # سطرٌ واحدٌ بلا أسطر التعليق: تعليقٌ يذكر الشيفرةَ لا يُعدّ شيفرة.
        parts[part.split(" ", 1)[0]] = tuple(
            re.sub(r"\s+", " ", " ".join(l[1:].strip() for l in lines if l[:1] == sign and not l[1:].strip().startswith("//")))
            for sign in "+-")
    for rel, plus, minus, breaks in _WANT:
        added, removed = parts.get(_WB + rel, ("", ""))
        assert plus in added, f"{_REL} لا تضيف في {rel}: {plus} — {breaks}"
        assert minus in removed, f"{_REL} لا تحذف من {rel}: {minus} — {breaks}"
    # مداخلُ الاختيار الأربعة: ملفٌّ، وحفظان، وحوارُ الامتدادات والمجلّد.
    n = parts[_WB + _DLG][0].count("this.onPickerError(error);")
    assert n == 4, f"{n} من نوافذ الاختيار الأربع يمرّ خطؤها بـonPickerError — الباقي يبتلعه [T593]"
    # ما يعمل أوّلًا: «فتح الملفّات»، ثمّ البعيد، ثمّ «معرفة المزيد» [T441].
    after = "\n".join(l[1:] for l in text.split(_WB + _DLG, 1)[1].split("\ndiff --git", 1)[0].splitlines() if l[:1] in ("+", " "))
    order = [after.find(f"label: localize({{ key: '{k}'") for k in ("openFiles", "openRemote", "learnMore")]
    assert -1 < order[0] < order[1] < order[2], f"أزرارُ حوار المجلّدات لا تبدأ بـ«فتح الملفّات» ثمّ البعيد: {order} [T441]"
    supp = json.loads(_read(os.path.join(ROOT, "build", "mihrab_ar_supplement.json")))
    texts = [json.loads(f'"{t}"') for t in re.findall(r"^\+(?:.*?localize\('\w+', |\t\t)\"((?:[^\"\\]|\\.)+)\"", text, flags=re.M)]
    assert len(texts) == 7, f"الفحصُ لا يرى نصوصَ الرقعة: {texts}"
    missing = [t for t in texts if t not in supp]
    assert not missing, f"نصوصٌ من {_REL} بلا ترجمةٍ في mihrab_ar_supplement.json: {missing}"
