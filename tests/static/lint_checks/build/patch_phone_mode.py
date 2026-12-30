# -*- coding: utf-8 -*-
"""فحصُ `build/patch_phone_mode.py` [PHN-01 · T391]: المُرقِّعُ على لقطة L1.
والوصلُ بالمنضدة في `patches/core/mihrabPhoneMode_ts.py` و`mihrabPhoneShell_ts.py` و`mihrabKeyRow_ts.py` و`mihrabSelectionStrip_ts.py` و`mihrabHandles_ts.py` و`mihrabSuggestStrip_ts.py` و`mihrabPinchZoom_ts.py` و`mihrabButtonNames_ts.py`
و`mihrabRunView_ts.py` و`mihrabRunner_ts.py` و`mihrabPhoneFiles_ts.py` و`mihrabCommitBar_ts.py` و`mihrabMenuSheet_ts.py` و`mihrabQuickSheet_ts.py`، والمنطقُ نفسُه يقيسه `tests/apply/phone_mode.test.mjs` و`phone_shell.test.mjs` و`phone_keys.test.mjs`
و`phone_selection.test.mjs` و`phone_suggest.test.mjs` و`phone_run.test.mjs` و`phone_trace.test.mjs` و`phone_export.test.mjs` و`phone_commit.test.mjs` و`phone_mirror.test.mjs`
و`phone_start.test.mjs`.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_phone_mode` (نحو ثانية).
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._framework import M, ROOT, _read, check

_MAIN = "src/vs/workbench/workbench.web.main.ts"
_HTML = "src/vs/code/browser/workbench/workbench.html"
_MENU = "src/vs/base/browser/ui/contextview/contextview.ts"
_MENU_FONT = "src/vs/base/browser/ui/menu/menu.ts"
_OVERLAY = "src/vs/base/browser/overlayLayoutElement.ts"
_QUICK_LIST = "src/vs/platform/quickinput/browser/quickInputList.ts"
_QUICK_INPUT = "src/vs/platform/quickinput/browser/quickInput.ts"
_QUICK_TREE_ROW = "src/vs/platform/quickinput/browser/tree/quickInputDelegate.ts"
_QUICK_TREE = "src/vs/platform/quickinput/browser/tree/quickInputTreeController.ts"
_PART = "src/vs/workbench/browser/parts/editor/editorPart.ts"
_GROUP = "src/vs/workbench/browser/parts/editor/editorGroupView.ts"
_SNAP = "tests/apply/snapshot/"
_SCM = "src/vs/workbench/contrib/scm/browser/scmViewPane.ts"
_WEB_MAIN = "src/vs/workbench/browser/web.main.ts"
_LAYOUT = "src/vs/workbench/browser/layout.ts"
_TITLE = "src/vs/workbench/browser/part.ts"
_EXPLORER = "src/vs/workbench/contrib/files/browser/views/explorerViewer.ts"
_MODERN_UI = "src/vs/workbench/contrib/modernUI/browser/modernUI.contribution.ts"
_FILE_MENU = "src/vs/workbench/contrib/files/browser/fileActions.contribution.ts"
_EXPLORER_VIEW = "src/vs/workbench/contrib/files/browser/views/explorerView.ts"
_FILE_ACTIONS = "src/vs/workbench/contrib/files/browser/fileActions.ts"
# ملفّاتٌ يغيّرها VSCodium قبلنا (‏FONT من رقعة الخطّ)، فتُرقَّع كما يبنيها البناءُ لا كما في اللقطة النقيّة [T401].
_VSCODIUM = (_EXPLORER, _EXPLORER_VIEW, _MODERN_UI, _SCM, _QUICK_TREE_ROW)
_NEW = {n: "src/vs/workbench/browser/" + n for n in (
    "mihrabPhone.ts", "mihrabPhoneMode.ts", "mihrabShell.ts", "mihrabPhoneShell.ts", "mihrabPhoneBar.ts", "mihrabKeys.ts", "mihrabKeyRow.ts",
    "mihrabNav.ts", "mihrabPhoneNav.ts", "mihrabHead.ts", "mihrabPhoneHead.ts", "mihrabStart.ts", "mihrabPhoneStart.ts", "mihrabStatus.ts", "mihrabPhoneStatus.ts", "mihrabSheet.ts", "mihrabHoverSheet.ts", "mihrabSelection.ts", "mihrabSelectionStrip.ts", "mihrabHandles.ts", "mihrabSuggest.ts", "mihrabSuggestStrip.ts", "mihrabPinch.ts", "mihrabPinchZoom.ts", "mihrabNames.ts", "mihrabButtonNames.ts")}
_NEW["mihrabButtonNames.css"] = "src/vs/workbench/browser/media/mihrabButtonNames.css"
_NEW.update({n: "src/vs/workbench/contrib/mihrabRun/browser/" + n for n in ("mihrabRun.ts", "mihrabTrace.ts", "mihrabRunner.ts", "mihrabRunView.ts")})
_NEW["mihrabPhoneFiles.ts"] = "src/vs/workbench/contrib/mihrabPhoneFiles/browser/mihrabPhoneFiles.ts"
_NEW["mihrabPhoneRows.ts"] = "src/vs/workbench/browser/mihrabPhoneRows.ts"
_NEW.update({n: "src/vs/workbench/contrib/mihrabMirror/browser/" + n for n in ("mihrabMirror.ts", "mihrabSettingsMirror.ts")})
_NEW["mihrabExport.ts"] = "src/vs/workbench/contrib/mihrabExport/browser/mihrabExport.ts"
_NEW.update({n: "src/vs/workbench/contrib/mihrabCommit/browser/" + n for n in ("mihrabCommit.ts", "mihrabCommitBar.ts")})
_NEW["mihrabCommitBar.css"] = "src/vs/workbench/contrib/mihrabCommit/browser/media/mihrabCommitBar.css"
_NEW["mihrabMenuSheet.ts"] = "src/vs/workbench/browser/mihrabMenuSheet.ts"
_NEW["mihrabMenuSheet.css"] = "src/vs/workbench/browser/media/mihrabMenuSheet.css"
_NEW["mihrabQuickSheet.ts"] = "src/vs/workbench/browser/mihrabQuickSheet.ts"
_NEW["mihrabQuickSheet.css"] = "src/vs/workbench/browser/media/mihrabQuickSheet.css"
_NEW["mihrabQuickRows.ts"] = "src/vs/platform/quickinput/browser/mihrabQuickRows.ts"
_NEW["mihrabOverlayFollow.ts"] = "src/vs/base/browser/mihrabOverlayFollow.ts"
_NEW["mihrabRunView.css"] = "src/vs/workbench/contrib/mihrabRun/browser/media/mihrabRunView.css"
_NEW["mihrabPhone.css"] = "src/vs/workbench/browser/media/mihrabPhone.css"
_NEW["mihrabKeyRow.css"] = "src/vs/workbench/browser/media/mihrabKeyRow.css"
_NEW["mihrabPhoneNav.css"] = "src/vs/workbench/browser/media/mihrabPhoneNav.css"
_NEW["mihrabPhoneHead.css"] = "src/vs/workbench/browser/media/mihrabPhoneHead.css"
_NEW["mihrabPhoneStart.css"] = "src/vs/workbench/browser/media/mihrabPhoneStart.css"
_NEW["mihrabHoverSheet.css"] = "src/vs/workbench/browser/media/mihrabHoverSheet.css"
_NEW["mihrabSelectionStrip.css"] = "src/vs/workbench/browser/media/mihrabSelectionStrip.css"
_NEW["mihrabSuggestStrip.css"] = "src/vs/workbench/browser/media/mihrabSuggestStrip.css"
# صنفُ الهاتف من ‏mihrabPhone.ts: يحلّ محلّ ‎@CLASS@‎ أدناه [T364].
_PHONE_CLASS = re.compile(r"^export const PHONE_CLASS = '([^']+)';$", re.M)
# الملفّ ← المرساة، ثمّ ما يضيفه المرقِّعُ (نمطًا) وما كان مكانَه، ثمّ ما يفسد إن غاب. وما سوى ذلك في الملفّ لا يتغيّر.
_EDITS = {
    _MAIN: ("//#region --- workbench contributions", (
        (r"import '\./contrib/mihrabPhoneFiles/browser/mihrabPhoneFiles\.js';\n", "", "مدخلُ المتصفّح لا يستورد ملفّاتِ الهاتف [T401]"),
        (r"import '\./contrib/mihrabCommit/browser/mihrabCommitBar\.js';\n", "", "مدخلُ المتصفّح لا يستورد شريطَ الإيداع [T367]"),
        (r"import '\./contrib/mihrabRun/browser/mihrabRunView\.js';\n", "", "مدخلُ المتصفّح لا يستورد زرَّ التشغيل [T365]"),
        (r"import '\./contrib/mihrabMirror/browser/mihrabSettingsMirror\.js';\n", "", "مدخلُ المتصفّح لا يستورد نسخةَ الإعدادات [T781]"),
        (r"import '\./contrib/mihrabExport/browser/mihrabExport\.js';\n", "", "مدخلُ المتصفّح لا يستورد تصديرَ المشروع [T402]"),
        (r"import '\./browser/mihrabButtonNames\.js';\n", "", "مدخلُ المتصفّح لا يستورد اسمَ الزرّ بالضغط المطوّل [T679]"),
        (r"import '\./browser/mihrabPinchZoom\.js';\n", "", "مدخلُ المتصفّح لا يستورد التكبيرَ بإصبعين [T407]"),
        (r"import '\./browser/mihrabSuggestStrip\.js';\n", "", "مدخلُ المتصفّح لا يستورد شريطَ الاقتراحات [T408]"),
        (r"import '\./browser/mihrabSelectionStrip\.js';\n", "", "مدخلُ المتصفّح لا يستورد شريطَ التحديد [T398]"),
        (r"import '\./browser/mihrabPhoneNav\.js';\n", "", "مدخلُ المتصفّح لا يستورد التنقّلَ السفليّ [T399]"),
        (r"import '\./browser/mihrabPhoneHead\.js';\n", "", "مدخلُ المتصفّح لا يستورد رأسَ الهاتف [T623]"),
        (r"import '\./browser/mihrabPhoneStart\.js';\n", "", "مدخلُ المتصفّح لا يستورد شاشةَ البداية [T404]"),
        (r"import '\./browser/mihrabHoverSheet\.js';\n", "", "مدخلُ المتصفّح لا يستورد لوحَ التلميح [T672]"),
        (r"import '\./browser/mihrabQuickSheet\.js';\n", "", "مدخلُ المتصفّح لا يستورد لوحَ الاختيار السريع [T366]"),
        (r"import '\./browser/mihrabKeyRow\.js';\n", "", "مدخلُ المتصفّح لا يستورد صفَّ المفاتيح [T363]"),
        (r"\n// mihrab-phone-mode: .*\nimport '\./browser/mihrabPhoneMode\.js';\n", "", "مدخلُ المتصفّح لا يستورد وضعَ الهاتف مرّةً واحدة"),
        (r"import \{ MihrabContextMenuService \} from '\./browser/mihrabMenuSheet\.js';\n", "import { ContextMenuService } from '../platform/contextview/browser/contextMenuService.js';\n",
         "مدخلُ المتصفّح لا يستورد خدمةَ لوح القوائم مكانَ خدمة المنبع [T366]"),
        (r"(?<=registerSingleton\(IContextMenuService, )MihrabContextMenuService(?=, InstantiationType\.Delayed\);\n)", "ContextMenuService",
         "القوائمُ على الهاتف ليست لوحًا سفليًّا: خدمتُها غيرُ مسجَّلة [T366]"))),
    _PART: ("mainWindow.vscodeWindowId, instantiationService, themeService", (
        (r"\n\t// mihrab-phone-mode: .*\n\toverride get minimumWidth\(\): number \{ return this\.layoutService\.mainContainer\.classList\.contains\('@CLASS@'\) \? 0 : super\.minimumWidth; \}\n",
         "", "أقلُّ عرض المحرّر ليس صفرًا بصنف الهاتف وحدَه [T364]"),)),
    _GROUP: ("get minimumHeight(): number { return this.editorPane.minimumHeight; }", (
        (r"import \{ phoneEditorMinimum \} from '\.\./\.\./mihrabPhoneBar\.js';\n", "", "المحرّرُ لا يستورد أقلَّ ارتفاعه على الهاتف [T1195]"),
        (r"(?<=get minimumHeight\(\): number \{ return )phoneEditorMinimum\(this\.editorPane\.minimumHeight\)(?=; \})", "this.editorPane.minimumHeight",
         "يدخل آخرُ المحرّر تحت صفّ المفاتيح والهاتفُ بالعرض [T1195]"))),
    _WEB_MAIN: ("await provider?.reset();", (
        (r"(?<=\t\t\t\tconst logService = accessor\.get\(ILogService\);\n)\t\t\t\tconst commandService = accessor\.get\(ICommandService\);\n", "", "إعادةُ التعيين بلا خدمة الأوامر [T806]"),
        (r"\t\t\t\t\t\tawait commandService\.executeCommand\('_mihrab\.forgetSettingsMirror'\);\n(?=\t\t\t\t\t\tawait provider\?\.reset\(\);\n)", "",
         "إعادةُ التعيين لا تحذف النسخةَ قبل المحو، فتعود الإعدادات [T806]"),
        (r"(?<=\t\t\t\t\}\);\n)\t\t\t\tif \(!result\.confirmed\) \{\n\t\t\t\t\treturn; // .*\n\t\t\t\t\}\n(?=\n\t\t\t\tif \(result\.confirmed\) \{\n)", "",
         "إلغاءُ إعادة التعيين يعيد تحميل الصفحة [T823]"),
        (r"type: 'warning',\n\t\t\t\t\tmessage: localize\('mihrabResetQuestion', \"[^\"]+\"\),\n"
         r"\t\t\t\t\tdetail: accessor\.get\(IBrowserWorkbenchEnvironmentService\)\.remoteAuthority\n"
         r"\t\t\t\t\t\t\? localize\('mihrabResetDetail', \"[^\"]*did not save will be erased[^\"]*saved files, extensions and sign-ins stay\.\"\)\n"
         r"\t\t\t\t\t\t: localize\('mihrabResetDetailExtensions', \"[^\"]*, extensions, [^\"]*did not save will be erased[^\"]*Your saved files stay\.\"\),\n"
         r"\t\t\t\t\tprimaryButton: localize\('mihrabResetButton', \"[^\"]+\"\)(?=\n\t\t\t\t\}\);\n)",
         "message: localize('reset user data message', \"Would you like to reset your data (settings, keybindings, extensions, snippets and UI State) and reload?\")",
         "سؤالُ إعادة التعيين لا يقول ما يُمحى وما يبقى [T823]"))),
    _TITLE: ("const titleHeight = this.options.titleHeight?.() ?? (", (
        (r"import \{ phoneTitleSize \} from '\./mihrabPhoneRows\.js';\n", "", "الأجزاءُ لا تستورد ارتفاعَ عنوان الهاتف [T623]"),
        (r"phoneTitleSize\((this\.options\.titleHeight\?\.\(\) \?\? \(this\.layoutService\.isFloatingPanelsEnabled\(\) \? PartLayout\.AREA_HEIGHT_MODERN_UI : PartLayout\.TITLE_HEIGHT\))\);",
         "this.options.titleHeight?.() ?? (this.layoutService.isFloatingPanelsEnabled() ? PartLayout.AREA_HEIGHT_MODERN_UI : PartLayout.TITLE_HEIGHT);",
         "عنوانُ الشريط الجانبيّ واللوحة يُحسب 32 ويُرسم 48 على الهاتف [T623]"))),
    _LAYOUT: ("this.workbenchGrid.layout(this._mainContainerDimension.width", (
        (r"(?<=this\.workbenchGrid\.layout\(this\._mainContainerDimension\.width) - phoneSideWidth\(\)(?=, this\._mainContainerDimension\.height)", "",
         "التنقّلُ أو الناتجُ يغطّي طرفَ المحرّر والهاتفُ بالعرض [T409]"),
        (r"import \{ isPhone \} from '\./mihrabPhone\.js';\nimport \{ phoneSideWidth, phoneTakenHeight \} from '\./mihrabPhoneBar\.js';\n", "", "لا يستورد ما يستعمله [T363]"),
        (r"(?<=isWeb, isIOS), isMobile(?= \} from ')", "", "لا يستورد isMobile [T363]"),
        (r"\(!this\.environmentService\.remoteAuthority \|\| isPhone\(isMobile, mainWindow\.screen\)\)(?=\) \{\n\t+return true;)", "!this.environmentService.remoteAuthority",
         "شريطُ المحادثة يفتح أوّلَ مرّةٍ على الهاتف فيختفي المحرّر [T363]"),
        (r"(?<=, this\._mainContainerDimension\.height) - phoneTakenHeight\(\)(?=\);)", "",
         "صفُّ المفاتيح يغطّي آخرَ المحرّر [T363]"))),
    _SCM: ("asCSSUrl } from '../../../../base/browser/cssValue.js'", (
        (r"import \{ mainWindow \} from '\.\./\.\./\.\./\.\./base/browser/window\.js';\nimport \{ isMobile \} from '\.\./\.\./\.\./\.\./base/common/platform\.js';\nimport \{ isPhone \} from '\.\./\.\./\.\./browser/mihrabPhone\.js';\n",
         "", "لا يستورد ما يستعمله [T367]"),
        (r"(?<=\} else \{\n\t\t\treturn )isPhone\(isMobile, mainWindow\.screen\) \? 48 : (?=FONT\.sidebarSize22;)", "", "صفُّ «التغييرات» دون ارتفاع الإصبع [T367]"))),
    _HTML: ("user-scalable=no", (
        (r'(?<=user-scalable=no), interactive-widget=resizes-content(?=">)', "", "لوحةُ المفاتيح تغطّي آخرَ الصفحة [T345]"),
        (r"(?<=globalThis\._VSCODE_FILE_ROOT = baseUrl \+ '/out/';\n)\t\tglobalThis\._VSCODE_NLS_LANGUAGE = 'ar';\n", "", "الصفحةُ لا تعلن لغتَها، فرسائلُ Git إنجليزيّة [T636]"),
        (r"\t\tconst configuration = document\.getElementById\('vscode-workbench-web-configuration'\);\n\t\tconst settings = JSON\.parse\(configuration\.getAttribute\('data-settings'\)\);\n"
         r"\t\tsettings\.productConfiguration\.builtInExtensionsLanguagePackUrlTemplate = baseUrl \+ '/extensions/language-pack-\{language\}';\n"
         r"\t\tconfiguration\.setAttribute\('data-settings', JSON\.stringify\(settings\)\);\n", "", "الصفحةُ لا تقول أين حزمةُ العربيّة، فتُطلب من السوق [T636]"))),
    _MENU: ("this.delegate!.canRelayout === false", (
        (r"(?<=canRelayout === false && !\()\(platform\.isIOS \|\| platform\.isMobile\)(?= && )", "platform.isIOS", "القائمةُ تُغلق حين تُغلق لوحةُ المفاتيح [T394]"),)),
    _OVERLAY: ("if (this._currentAnchor?.element !== anchorElement) {", (
        (r"import \{ followsOnPhone, OverlayFollow \} from '\./mihrabOverlayFollow\.js';\n", "", "طبقةُ صفحات الإضافات لا تستورد ما يضعها على الهاتف [T888]"),
        (r"\tprivate _follow\?: OverlayFollow;\n", "", "طبقةُ صفحات الإضافات لا تحفظ ما يضعها [T888]"),
        (r"(?<=\t\tthis\._root\.style\.pointerEvents = 'none';\n)\t\tthis\._follow\?\.update\(\);\n", "", "الدفترُ يعيد ربطَ المنبع بعد كلّ فتح، ولا يُحسب المكانُ بعده [T888]"),
        (r"\t\tthis\._follow\?\.dispose\(\);\n(?=\t\tthis\.root\.remove\(\);\n)", "", "ما يتبع المكانَ يبقى بعد إغلاق الصفحة [T888]"),
        (r"(?<=\t\): void \{\n)\t\tif \(this\._follow \|\| followsOnPhone\(anchorElement\)\) \{\n\t\t\tthis\._follow \?\?= new OverlayFollow\(this\._root, this\.content\);\n"
         r"\t\t\tthis\._follow\.follow\(anchorElement, options\?\.clippingContainer\);\n\t\t\tsetParentFlowTo\(this\.content, anchorElement\);\n"
         r"\t\t\tthis\._updateZIndex\(anchorElement\);\n\t\t\treturn;\n\t\t\}\n(?=\t\tif \(this\._currentAnchor)", "",
         "الصفحةُ على الهاتف مربوطةٌ بـCSS، فيسقط WebView 134 حين يختفي المحرّر [T888]"))),
    _EXPLORER: ("getHeight(element: ExplorerItem): number {", (
        (r"import \{ phoneRowSize \} from '\.\./\.\./\.\./\.\./browser/mihrabPhoneRows\.js';\n", "", "المستكشفُ لا يستورد صفوفَ الهاتف [T401]"),
        (r"(?<=\tstatic getHeight\(\): number \{\n\t\treturn )phoneRowSize\(FONT\.sidebarSize22\)(?=;)", "FONT.sidebarSize22",
         "حشوةُ أسفل المستكشف 22 والصفوفُ 44 [T401]"),
        (r"(?<=\tgetHeight\(element: ExplorerItem\): number \{\n\t\treturn )phoneRowSize\(FONT\.sidebarSize22\)(?=;)", "FONT.sidebarSize22",
         "صفُّ المستكشف 22 على الهاتف [T401]"))),
    _MODERN_UI: ("setGlobalPaneHeaderSize(paneHeaderSize);", (
        (r"import \{ phoneRowSize \} from '\.\./\.\./\.\./browser/mihrabPhoneRows\.js';\n", "", "الواجهةُ الحديثة لا تستورد صفوفَ الهاتف [T401]"),
        (r"(?<=\t\tsetGlobalPaneHeaderSize\()phoneRowSize\(paneHeaderSize\)(?=\);)", "paneHeaderSize",
         "رأسُ اللوحة يُحسب 22 أو 28 ويُرسم 44 على الهاتف [T401]"))),
    _FILE_MENU: ("ExplorerResourceMoveableToTrash.toNegated())", (
        (r"import \{ PHONE_CONTEXT \} from '\.\./\.\./\.\./browser/mihrabPhone\.js';\n", "", "قائمةُ الملفّ لا تستورد سياقَ الهاتف [T401]"),
        (r"(?<=\twhen: ContextKeyExpr\.and\(ExplorerRootContext\.toNegated\(\), ExplorerResourceWritableContext), ContextKeyExpr\.not\(PHONE_CONTEXT\)(?=\))", "",
         "«قص» في قائمة الملفّ على الهاتف [T401]"),
        (r"(?<=\t\ttitle: COPY_FILE_LABEL,\n\t\},\n\twhen: )ContextKeyExpr\.and\(ExplorerRootContext\.toNegated\(\), ContextKeyExpr\.not\(PHONE_CONTEXT\)\)",
         "ExplorerRootContext.toNegated()", "«نسخ» في قائمة الملفّ على الهاتف [T401]"),
        (r"(?<=FileCopiedContext\)\n\t\},\n\twhen: )ContextKeyExpr\.and\(ExplorerFolderContext, ContextKeyExpr\.not\(PHONE_CONTEXT\)\)",
         "ExplorerFolderContext", "«لصق» في قائمة المجلّد على الهاتف، وهو يفشل بلا إذن الحافظة [T401]"),
        (r"(?<=ExplorerResourceMoveableToTrash\.toNegated\(\)), ContextKeyExpr\.or\(ExplorerFolderContext, ContextKeyExpr\.not\(PHONE_CONTEXT\)\)", "",
         "«حذف نهائياً» و«حذف» معًا في قائمة الملفّ على الهاتف [T401]"))),
    _EXPLORER_VIEW: ("when: ContextKeyExpr.equals('view', VIEW_ID),\n\t\t\t\torder: 40", (
        (r"import \{ PHONE_CONTEXT \} from '\.\./\.\./\.\./\.\./browser/mihrabPhone\.js';\n", "", "رأسُ المجلّد لا يستورد سياقَ الهاتف [T1094]"),
        (r"ContextKeyExpr\.and\(ContextKeyExpr\.equals\('view', VIEW_ID\), ContextKeyExpr\.not\(PHONE_CONTEXT\)\)(?=,\n\t\t\t\torder: 30)",
         "ContextKeyExpr.equals('view', VIEW_ID)", "«تحديث» زرٌّ في رأس المجلّد على الهاتف، فيُقصّ اسمُه [T1094]"),
        (r"ContextKeyExpr\.and\(ContextKeyExpr\.equals\('view', VIEW_ID\), ContextKeyExpr\.not\(PHONE_CONTEXT\)\)(?=,\n\t\t\t\torder: 40)",
         "ContextKeyExpr.equals('view', VIEW_ID)", "«طي المجلدات» زرٌّ في رأس المجلّد على الهاتف، فيُقصّ اسمُه [T1094]"))),
    _FILE_ACTIONS: ("const deleteDetail = distinctElements.some(", (
        (r"import \{ restorableBySize \} from '\.\./\.\./\.\./browser/mihrabPhone\.js';\n", "", "أوامرُ الملفّ لا تستورد حدَّ الاستعادة [T733]"),
        (r", fileService\?: IFileService(?=\): Promise<void> \{)", "", "الحذفُ لا يعرف أحجامَ الملفّات [T733]"),
        (r"(?<=useTrash, skipConfirm, ignoreIfNotExists), fileService(?=\);)", "", "إعادةُ الحذف بعد خطأٍ تنسى أحجامَ الملفّات [T733]"),
        (r"\tconst restorable = async \(\) => !fileService \|\| restorableBySize\(await Promise\.all\(distinctElements\.map\(e => e\.isDirectory \? undefined : "
         r"fileService\.stat\(e\.resource\)\.then\(stat => stat\.size, \(\) => undefined\)\)\), MAX_UNDO_FILE_SIZE\);\n", "",
         "حوارُ الحذف لا يقرأ حجمَ الملفّ [T733]"),
        (r"(?<=\tconst deleteDetail = )async \(\) => !\(await restorable\(\)\) \|\| (?=distinctElements\.some\()", "", "حوارُ الحذف يَعِد باستعادة ملفٍّ أكبر من حدّ التراجع [T733]"),
        (r"(?<=\t\tdetail \+= )await deleteDetail\(\)(?=;\n)", "deleteDetail", "حوارُ الحذف النهائيّ لا ينتظر نصَّه [T733]"),
        (r"(?<=\t\t\tdetailMessage = )await deleteDetail\(\)(?=;\n)", "deleteDetail", "حوارُ فشل سلّة المهملات لا ينتظر نصَّه [T733]"),
        (r"(?<=stats, true), false, false, accessor\.get\(IFileService\)(?=\);)", "", "«نقل إلى سلّة المهملات» لا يعرف أحجامَ الملفّات [T733]"),
        (r"(?<=stats, false), false, false, accessor\.get\(IFileService\)(?=\);)", "", "«حذف» لا يعرف أحجامَ الملفّات [T733]"))),
    _MENU_FONT: (".monaco-menu {\n\tfont-size: 13px;", (
        (r"(?<=\n\.monaco-menu \{\n\tfont-size: )calc\(13px \* var\(--mihrab-text-scale, 1\)\)(?=;)", "13px", "القوائمُ لا تتبع خطَّ النظام [T410]"),)),
    _QUICK_LIST: ("return element.saneDetail ? 44 : 22;", (
        (r"import \{ quickRowPeek, quickRowSize \} from '\./mihrabQuickRows\.js';\n", "", "الاختيارُ السريع لا يستورد صفوفَ الهاتف [T366]"),
        (r"(?<=\t\t\treturn )quickRowSize\(30\)(?=;)", "30", "العنوانُ بين صفوف الاختيار السريع لا يكبر مع الخطّ [T366]"),
        (r"(?<=\t\treturn )quickRowSize\(element\.saneDetail \? 44 : 22\)(?=;)", "element.saneDetail ? 44 : 22", "صفُّ الاختيار السريع 22 على الهاتف [T366]"),
        (r"(?<=Math\.floor\(maxHeight / )quickRowSize\(44\)\) \* quickRowSize\(44\)", "44) * 44", "أقصى الاختيار السريع بصفوف المنبع لا بصفوف الهاتف [T366]"),
        (r"(?<=\t\t\t\+ )quickRowPeek\(\)(?=\n\t\t\t\}px`)", "6", "القائمةُ لا تُظهر أنّ تحتها غيرَها على الهاتف [T366]"))),
    _QUICK_INPUT: ("'inputModeEntryDescription'", (
        (r"import \{ inputMessage \} from '\./mihrabQuickRows\.js';\n", "", "حقلُ الإدخال لا يستورد رسالةَ الهاتف [T977]"),
        (r"(?<=noValidationMessage: string \| undefined = )inputMessage\(undefined, QuickInput\.noPromptMessage\)(?=;)", "QuickInput.noPromptMessage",
         "حقلٌ بلا شرحٍ على الهاتف يقول «اضغط Enter» [T977]"),
        (r"(?<=this\.noValidationMessage = )inputMessage\(prompt, (prompt\n)", "prompt\n", "شرحُ الحقل على الهاتف يزيد «اضغط Enter أو Escape» [T977]"),
        (r"(?<=\t\t\t: QuickInput\.noPromptMessage)\)(?=;)", "", "شرحُ الحقل على الهاتف لا يُغلق نداءَه [T977]"))),
    _QUICK_TREE_ROW: ("getHeight(_element: T): number {\n\t\treturn FONT.sidebarSize22;", (
        (r"import \{ quickRowSize \} from '\.\./mihrabQuickRows\.js';\n", "", "شجرةُ الاختيار السريع لا تستورد صفوفَ الهاتف [T366]"),
        (r"(?<=\t\treturn )quickRowSize\(FONT\.sidebarSize22\)(?=;)", "FONT.sidebarSize22", "صفُّ شجرة الاختيار السريع 22 على الهاتف [T366]"))),
    _QUICK_TREE: ("Math.floor(maxHeight / 44) * 44", (
        (r"import \{ quickRowPeek, quickRowSize \} from '\.\./mihrabQuickRows\.js';\n", "", "تخطيطُ الشجرة لا يستورد صفوفَ الهاتف [T366]"),
        (r"(?<=Math\.floor\(maxHeight / )quickRowSize\(44\)\) \* quickRowSize\(44\)", "44) * 44", "أقصى الشجرة بصفوف المنبع لا بصفوف الهاتف [T366]"),
        (r"(?<=\t\t\t\+ )quickRowPeek\(\)(?=\n\t\t\t\}px`)", "6", "الشجرةُ لا تُظهر أنّ تحتها غيرَها على الهاتف [T366]"))),
}


def _vscodium(rel):
    """الملفُّ كما يرقّعه البناء: اللقطةُ النقيّة وفوقها رُقَعُ VSCodium (لينكس؛ والأنظمةُ فيه سواء، يقيسها L1)."""
    import importlib.util as _ilu
    spec = _ilu.spec_from_file_location("_mihrab_vscodium_tree", os.path.join(ROOT, "tests", "apply", "vscodium_tree.py"))
    vt = _ilu.module_from_spec(spec)
    spec.loader.exec_module(vt)
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    return vt.build_from_snapshot(snap, ROOT, [rel], lambda r: _raw(os.path.join(snap, *r.split("/"))), "linux")[rel]


def _run(tree):
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_phone_mode.py"), tree],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stderr or r.stdout).strip()


def _write(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _put(tree, texts):
    for rel, text in texts.items():
        path = os.path.join(tree, *rel.split("/"))
        os.makedirs(os.path.dirname(path), exist_ok=True)
        _write(path, text)


def _raw(path):
    with open(path, encoding="utf-8", newline="") as f:
        return f.read()


@check("وضعُ الهاتف: المُرقِّعُ يضيف ما قُصد وحدَه مرّةً في كلّ ملفٍّ يمسّه، ويُعيد التشغيلَ بلا أثر، وعلى CRLF، ويفشل إن غابت مرساةٌ أيًّا كانت [T391، T345، T394، T363، T399، T672، T401، T733، T636، T366، T623، T1094]؛ "
       "وأقلُّ عرض المحرّر الرئيس صفرٌ بصنف الهاتف وحدَه [T364]، وأقلُّ ارتفاعه من ‏mihrabPhoneBar.ts [T1195]",
       subject="build/patch_phone_mode.py", reads=["build/mihrab_ar_supplement.json", *(_SNAP + f for f in _EDITS), "tests/apply/snapshot/vscodium/linux.patch", "tests/apply/vscodium_tree.py", "patches/manifest.py", *("patches/core/" + n for n in _NEW)])
def _phone_mode_patcher():
    assert ("patcher", "build/patch_phone_mode.py", ".") in [tuple(x) for x in M.APPLY_STEPS], "ليست خطوةً في APPLY_STEPS"
    tmp = tempfile.mkdtemp(prefix="mihrab-phone-mode-")
    read = lambda: {f: _raw(os.path.join(tmp, *f.split("/"))) for f in _EDITS}  # noqa: E731
    try:
        before = {f: _vscodium(f) if f in _VSCODIUM else _raw(os.path.join(ROOT, *(_SNAP + f).split("/"))) for f in _EDITS}
        _put(tmp, before)
        code, out = _run(tmp)
        assert code == 0, f"المُرقِّعُ فشل على اللقطة: {out}"
        after = read()
        cls = _PHONE_CLASS.search(_raw(os.path.join(ROOT, "patches", "core", "mihrabPhone.ts"))).group(1)
        for f, (_anchor, edits) in _EDITS.items():
            text = after[f]
            for added, old, broken in edits:
                text, count = re.subn(added.replace("@CLASS@", re.escape(cls)), lambda _m, old=old: old, text)
                assert count == 1, f"{os.path.basename(f)}: {broken}"
            assert text == before[f], f"المُرقِّعُ غيّر في {os.path.basename(f)} غيرَ المقصود"
        arabic = json.loads(_raw(os.path.join(ROOT, "build", "mihrab_ar_supplement.json")))
        asked = re.findall(r"localize\('mihrabReset\w+', \"([^\"]+)\"\)", after[_WEB_MAIN])
        assert len(asked) == 4 and all(arabic.get(t) for t in asked), "سؤالُ إعادة التعيين بلا عربيّته [T823]"
        owner = re.findall(r"^export class (\w+)", after[_PART].split("override get minimumWidth(): number { return this.layoutService.mainContainer")[0], re.M)[-1]
        assert owner == "MainEditorPart", f"أقلُّ العرض في غير المحرّر الرئيس: {owner} [T364]"
        placed = sorted(os.path.relpath(os.path.join(b, f), tmp).replace(os.sep, "/") for b, _d, fs in os.walk(tmp) for f in fs)
        assert placed == sorted([*_EDITS, *_NEW.values()]), f"ملفّاتٌ غيرُ المقصودة: {placed}"
        for n, dest in _NEW.items():
            assert _raw(os.path.join(tmp, *dest.split("/"))) == _raw(os.path.join(ROOT, "patches", "core", n)), (
                f"{n} في الشجرة ليس نسخةَ patches/core")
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
