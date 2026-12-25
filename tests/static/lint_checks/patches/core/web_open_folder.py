# -*- coding: utf-8 -*-
"""فحصُ رقعة النواة `patches/core/050-web-open-folder.patch` [T417 · T418]: في متصفّحٍ بلا خادمٍ يفتح المجلّدَ كلُّ مدخلٍ يَعِد بذلك،
في النافذة نفسِها وبلا حوارٍ كاذب. مِجَسُّ L2 يقيسه في الحزمة بعد بناءٍ كامل، وهذا يقيسه في الرقعة قبل البناء.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.web_open_folder`.
"""
import os
import re

from lint_checks._framework import M, ROOT, _read, check

_REL = "patches/core/050-web-open-folder.patch"
_WB = "src/vs/workbench/"
_WHEN = ("const CanOpenFolderContext = ContextKeyExpr.or( OpenFolderWorkspaceSupportContext, "
         "ContextKeyExpr.and(HasWebFileSystemAccess, WorkbenchStateContext.notEqualsTo('workspace')) );")
_CHORD = "KeyChord(KeyMod.CtrlCmd | KeyCode.KeyK, KeyMod.CtrlCmd | KeyCode.KeyO)"
_REVEAL = "await revealPickedFolders(commandService, environmentService);"
# (الملفّ، ما يُضاف، ما يُحذف، ماذا ينكسر بلاه)
_WANT = (
    ("services/dialogs/browser/fileDialogService.ts",
     "if (!this.environmentService.remoteAuthority) { return this.commandService.executeCommand('setRootFolder'); }", "",
     "زرُّ «فتح المجلد» في المستكشف ورابطُه في البحث يرميان خطأً لا يُرى، أو يُستبدل مع خادمٍ ما فتحه المستخدم"),
    ("browser/actions/workspaceActions.ts", _WHEN, "",
     "الشرطُ يشمل النافذةَ الفارغةَ في متصفّحٍ يفتح المجلّدات وحدَها"),
    ("browser/actions/workspaceActions.ts", "precondition: CanOpenFolderContext,", "precondition: OpenFolderWorkspaceSupportContext,",
     "الاختصارُ Ctrl+K Ctrl+O ولوحةُ الأوامر لا يفتحان مجلّدًا قبل أوّل مجلّد"),
    ("browser/actions/workspaceActions.ts", "when: CanOpenFolderContext", "when: OpenFolderWorkspaceSupportContext",
     "قائمةُ «ملف» بلا «فتح مجلد» قبل أوّل مجلّد"),
    ("browser/actions/workspaceActions.ts", f"secondary: [{_CHORD}]", "",
     "الاختصارُ يعمل مرّةً ثمّ يسكت بعد أوّل مجلّد"),
    ("browser/actions/workspaceActions.ts",
     "id: OpenFolderAction.ID, weight: KeybindingWeight.WorkbenchContrib, "
     "when: ContextKeyExpr.and(IsWebContext, CanOpenFolderContext), "
     f"primary: undefined, mac: {{ primary: {_CHORD} }}", "",
     "متصفّحُ ماك بلا اختصارٍ قبل أوّل مجلّد، أو تعرض قائمةُ تطبيق ماك اختصارًا لا يعمل"),
    ("services/workspaces/browser/workspaceEditingService.ts",
     "if (!this.environmentService.remoteAuthority) { return; }", "",
     "بعد فتح المجلّد حوارٌ كاذب «المتصفح منع فتح علامة تبويب أو نافذة جديدة»"),
    ("browser/actions/workspaceCommands.ts",
     "if (isWeb && !environmentService.remoteAuthority) { await commandService.executeCommand('workbench.files.action.focusFilesExplorer'); }",
     "", "يُفتح المجلّدُ والمستكشفُ مغلق، فلا شيءَ يقول إنّه فُتح"),
    ("contrib/files/browser/explorerViewlet.ts", "OpenFolderWorkspaceSupportContext,", "",
     "المستكشفُ الفارغ يحذّر من إغلاق محرّراتٍ لا تُغلق في المتصفّح"),
    ("contrib/files/browser/explorerViewlet.ts",
     "ContextKeyExpr.or(ContextKeyExpr.has('editorIsOpen')?.negate(), OpenFolderWorkspaceSupportContext.toNegated()),",
     "ContextKeyExpr.has('editorIsOpen')?.negate(),", "المستكشفُ الفارغ بلا زرٍّ حين يُفتح محرّر، وصفحةُ الترحيب محرّر"),
)


@check("فتحُ المجلّد في المتصفّح (الرقعة 050): الزرُّ والقائمةُ والاختصارُ قبل أوّل مجلّدٍ وبعده، وبلا طلب نافذة [T417]",
       subject=_REL, reads=["patches/manifest.py"])
def _web_open_folder():
    assert ("diff", _REL, None) in M.APPLY_STEPS, f"{_REL} ليست في APPLY_STEPS — لا تُطبَّق في البناء"
    parts = {}
    for part in re.split(r"^diff --git a/", _read(os.path.join(ROOT, _REL)), flags=re.M)[1:]:
        lines = [l for l in part.splitlines()[1:] if not l.startswith(("+++", "---"))]
        # سطرٌ واحدٌ بلا تعليقات: تعليقٌ يذكر الشيفرةَ لا يُعدّ شيفرة، والسطورُ المجاورةُ تُقرأ جملةً.
        parts[part.split(" ", 1)[0]] = tuple(
            re.sub(r"\s+", " ", " ".join(l[1:].strip() for l in lines if l[:1] == sign and not l[1:].strip().startswith("//")))
            for sign in "+-")
    for rel, plus, minus, breaks in _WANT:
        added, removed = parts.get(_WB + rel, ("", ""))
        assert plus in added, f"{_REL} لا تضيف في {rel}: {plus} — {breaks} [T417]"
        assert minus in removed, f"{_REL} لا تحذف من {rel}: {minus} — {breaks} [T417]"
    # المجلّدُ الثاني لا يمرّ بـ‏enterWorkspace: كلُّ أمرٍ من الأمرين يُظهر المستكشفَ بعد أن يضع المجلّد، لا قبله ولا أحدُهما مرّتين.
    cmds = next(p for p in _read(os.path.join(ROOT, _REL)).split("diff --git a/") if p.startswith(_WB + "browser/actions/workspaceCommands.ts "))
    after = re.sub(r"\s+", " ", " ".join(l[1:].strip() for l in cmds.splitlines() if l[:1] in "+ " and not l.startswith("+++")))
    for cmd, call in (("addRootFolder", "workspaceEditingService.addFolders(folders.map(folder => ({ uri: folder })));"),
                      ("setRootFolder", "contextService.getWorkspace().folders.length, folders.map(folder => ({ uri: folder })));")):
        assert f"{call} {_REVEAL}" in after, f"{_REL}: ‏{cmd} لا يُظهر المستكشفَ بعد وضع المجلّد — المجلّدُ الثاني أو المضافُ لا يُرى [T417]"
