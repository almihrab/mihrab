#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: وضعُ الهاتف في المنضدة — الطبقة 3 [PHN-01 · T391].

## الغرض

واجهةُ الهاتف (الخطّة PHN-01) تحتاج جوابًا واحدًا عن سؤالٍ واحد: أهاتفٌ هذا؟ وتقرؤه الأوراقُ صنفًا
(‏`.mihrab-phone` على حاوية المنضدة)، والقوائمُ مفتاحَ سياق (‏`mihrabPhone`)، والإعداداتُ افتراضاتٍ.
ومن غير هذا الموضع الواحد يقيس كلُّ جزءٍ عرضَه بنفسه، فتختلف الأجزاءُ بعد التدوير أو مع لوحة المفاتيح.

## لماذا لا تكفي طبقةٌ أدنى

- **لا CSS**: ‏`@media (max-width)` تصيب نافذةَ الحاسوب الضيّقة، وتخطئ الهاتفَ مُدارًا.
- **لا إضافة**: لا تبلغ حاويةَ المنضدة ولا مفاتيحَ السياق عند الإقلاع، ولا تسحب افتراضًا سجّلته.
- **لا إعداد**: ‏`configurationDefaults` واحدةٌ لكلّ الأجهزة.

## ما يمسّه

ينسخ ‏`mihrabPhone.ts` (القرار والافتراضات) و`mihrabPhoneMode.ts` (الوصل) وورقتَه ‏`mihrabPhone.css` [T401] من ‏patches/core إلى
‏`src/vs/workbench/browser`، ومعهما ‏`mihrabShell.ts` و`mihrabPhoneShell.ts` [T394] (لوحةُ المفاتيح، وما بين الصفحة
وتطبيق أندرويد) يستوردهما هو، ويستورد الثاني في ‏`src/vs/workbench/workbench.web.main.ts` وحدَه: فتأخذه
نسخةُ المتصفّح وخادمُ محراب، ولا تأخذه نسخةُ سطح المكتب ولا نافذةُ الوكلاء.

ويضيف ‏`interactive-widget=resizes-content` إلى ‏viewport في ‏`workbench.html` [T345]: كروم على أندرويد لا يقصّر الصفحةَ
حين تُفتح لوحةُ المفاتيح، فتغطّي المؤشّرَ وآخرَ المحرّر. وهو على الحاسوب بلا أثر: لا لوحةَ فيه.

وتعلن الصفحةُ نفسُها أنّ لغتَها العربيّة، وأين حزمتُها [T636]: خادمُ المنبع يرسل رسائلَ الواجهة ولا يسمّي لغتَها، فتبقى رسائلُ الإضافات
المدمجة (‏Git وGitHub) إنجليزيّة. ونسخةُ المتصفّح بلا خادمٍ تفعله في ‏`web/boot-early.js` و`web/boot.js`، والمفتاحُ من الرقعة 048.

ويستثني أندرويد في ‏`contextview.ts` من إغلاق القائمة حين يتغيّر قياسُ النافذة، والمنبعُ يستثني iOS [T394]: القائمةُ تأخذ
المؤشّرَ، فتُغلق لوحةُ المفاتيح، فتطول النافذة، فتُغلق القائمةُ التي فُتحت لتوّها. ومن يكتب لا تُفتح له قائمةٌ أبدًا.

وينسخ وحدات صفّ مفاتيح الشيفرة والطرفيّة [T363، T396]: ‏`mihrabKeys.ts` و`mihrabKeyRow.ts` وورقتَه في نسخة المتصفّح وحدَها. ويعدّل ‏`layout.ts`:
تطرح المنضدةُ ما يحجزه ‏`mihrabPhoneBar.ts` في أسفلها، ويُغلق شريطُ المحادثة في أوّل فتحٍ على الهاتف. و‏`layout.ts` في النسختين،
فيأخذ سطحُ المكتب منه ‏`mihrabPhone.ts` و`mihrabPhoneBar.ts` بلا أثر. ومثلُه ‏`editorGroupView.ts` [T1195]: أقلُّ ارتفاع المحرّر لا يزيد على ما بقي لمن يكتب والهاتفُ بالعرض.

وينسخ لوحَ التلميح [T672]: ‏`mihrabSheet.ts` (منطقُ السحب) و`mihrabHoverSheet.ts` وورقتَه في نسخة المتصفّح وحدَها:
بندُ «إظهار التلميح» في قائمة المحرّر (من «المزيد» في شريط التحديد) ولوحة الأوامر على الهاتف، ومحتواه من مشاركي تلميح المنبع في لوحٍ سفليّ.

وينسخ شريطَ الإيداع [T367] إلى ‏`src/vs/workbench/contrib/mihrabCommit/browser` (‏`mihrabCommit.ts` و`mihrabCommitBar.ts` وورقتَه)، في
نسخة المتصفّح وحدَها، ويجعل صفَّ «التغييرات» في ‏`scmViewPane.ts` بارتفاع الإصبع على الهاتف: ارتفاعُ الصفّ رقمٌ في الشيفرة، فلا تبلغه الأوراق.

وينسخ شريطَ الاقتراحات [T408] (‏`mihrabSuggest.ts` و`mihrabSuggestStrip.ts` وورقتَه)، والتكبيرَ بإصبعين [T407] (‏`mihrabPinch.ts` و`mihrabPinchZoom.ts`)، واسمَ الزرّ بالضغط المطوّل [T679] (‏`mihrabNames.ts` و`mihrabButtonNames.ts` وورقتَه)، وشريطَ التحديد [T398] (‏`mihrabSelection.ts` و`mihrabSelectionStrip.ts` وورقتَه) ومقبضيه [T406] (‏`mihrabHandles.ts`)، وزرَّ التشغيل وناتجَه [T365] إلى
‏`src/vs/workbench/contrib/mihrabRun/browser` (‏`mihrabRun.ts` و`mihrabRunner.ts` و`mihrabRunView.ts` وورقتَه)، في نسخة المتصفّح وحدَها.
وينسخ ملفّاتِ الهاتف [T401] (‏`mihrabPhoneFiles.ts`: «تراجع» بعد الحذف، وفي قائمة الملفّ «نقل إلى...» و«النسخ السابقة...»
و«حذف») إلى ‏`src/vs/workbench/contrib/mihrabPhoneFiles/browser`، ويستوردها مدخلُ المتصفّح وحدَه. وفي ‏`fileActions.contribution.ts`
يخفي القصَّ والنسخَ واللصقَ على الهاتف، ويُبقي «حذف نهائياً» للمجلّد وحدَه: للملفّ «حذف» من ‏`mihrabPhoneFiles.ts`. والسياقُ لا يوضع
على سطح المكتب، فتبقى قائمتُه كالمنبع. وفي ‏`explorerView.ts` يخفي «تحديث» و«طي المجلدات» من رأس المجلّد على الهاتف [T1094]، وهما
في قائمة نقاط المستكشف من ‏`mihrabPhoneFiles.ts`.

و**على كلّ المنصّات** [T733]: في ‏`fileActions.ts` يقرأ حوارُ الحذف حجمَ الملفّ قبل أن يَعِد بالتراجع: المنبعُ لا يحفظ للتراجع ما فوق
‏`MAX_UNDO_FILE_SIZE`، وكان حوارُه يَعِد باستعادته. فيقول «هذا الإجراء لا يمكن التراجع عنه!» كما يقول للمجلّد، على الحاسوب
والهاتف. ويُقرأ الحجمُ حين يُعرض النصّ وحدَه: قبل حوار الحذف النهائيّ، وحين تفشل سلّةُ المهملات.

وصفوفُ المستكشف ورؤوسُ اللوحات 44 على الهاتف [T401]، تُقرَّر عند الإقلاع (‏`mihrabPhoneRows.ts` في ‏`src/vs/workbench/browser`):
يعدّل ارتفاعَ الصفّ في ‏`explorerViewer.ts`، وما تضعه الواجهةُ الحديثة لرأس اللوحة في ‏`modernUI.contribution.ts`. والملفّان في
النسختين، وعلى سطح المكتب ليس هاتفًا فيبقى ما يعطيه المنبع. وزرُّ النقاط في الصفّ من ‏`mihrabPhoneFiles.ts` بسجلّ المستكشف نفسه.

وما يمرّ بخدمة القوائم من قوائم السياق والمنسدلات لوحٌ سفليٌّ على الهاتف [T366]: ‏`mihrabMenuSheet.ts` يرث ‏`ContextMenuService`، ويُسجَّل مكانَها في
‏`workbench.web.main.ts`. ويُبدَل سطرُ التسجيل نفسُه: تسجيلٌ ثانٍ من ملفٍّ يُستورد يسبقه فيغلبه تسجيلُ المنبع.

ولوحةُ الأوامر وكلُّ اختيارٍ سريعٍ لوحٌ سفليٌّ على الهاتف [T366]: ‏`mihrabQuickSheet.ts` وورقتُه، في نسخة المتصفّح وحدَها. وارتفاعُ صفوفه في النسختين: ‏`quickInputList.ts` و`tree/quickInputDelegate.ts` (ويغيّره VSCodium قبلنا: ‏FONT) و`tree/quickInputTreeController.ts` تسأل ‏`mihrabQuickRows.ts` (في ‏platform)، ولا يجيب أحدٌ على سطح المكتب فيبقى ارتفاعُ المنبع.
وحقلُ الإدخال على الهاتف شرحُه وحدَه، بلا «اضغط Enter أو Escape» [T977]: ‏`quickInput.ts` يسأل الملفَّ نفسَه.

وصفحاتُ الإضافات كالمعاينة تتبع مكانَها على الهاتف بالحساب لا بربط CSS [T888]: ‏`mihrabOverlayFollow.ts` (في ‏base) يستوردها
‏`overlayLayoutElement.ts` في النسختين، ولا تعمل بلا صنف الهاتف. محرّكُ WebView 134 يسقط حين تختفي منطقةُ المحرّر وهي مربوطةٌ بها.

وينسخ نسخةَ الإعدادات وما لم يُحفظ خارج الصفحة [T781 · T805] إلى ‏`src/vs/workbench/contrib/mihrabMirror/browser` (‏`mihrabMirror.ts` و`mihrabSettingsMirror.ts`)،
في نسخة المتصفّح وحدَها، ولا تعمل إلّا في تطبيق أندرويد: محرّكُه يحذف تخزينَ الصفحة إن تلف، وفيه الإعدادات.
و«إعادة تعيين بيانات المستخدم» (‏`web.main.ts`) تحذفها أوّلًا [T806]: لو بقيت لأعادت ما أراد صاحبُه محوَه.

ورأسُ الهاتف [T623]: ‏`mihrabPhoneHead.ts` صفٌّ 48 مكانَ شريط العنوان ورأس المحرّر، تخفيهما افتراضاتٌ في ‏`PHONE_DEFAULTS`. وعنوانُ الشريط الجانبيّ واللوحة
بارتفاعه: ‏`Part` في ‏part.ts يسأل ‏`phoneTitleSize`، وهو على الحاسوب ما يعطيه المنبع.
وشريطُ الحالة مخفيٌّ بافتراضٍ مثلِها: ‏`mihrabPhoneStatus.ts` يقرأ بنودَه من عناصرها، فتصير صفحةَ «الحالة» في لوح النقاط، والإشعاراتُ في «المزيد».
وشاشةُ البداية [T404]: ‏`mihrabPhoneStart.ts` في مكان المحرّر حين لا ملفَّ ولا مشروعَ مفتوحًا، وصفحةُ الترحيب يمنعها افتراضٌ مثلُها.

idempotent عبر الوسم mihrab-phone-mode، وعبر النصّ المضاف نفسِه فيما عداه. كتابة ذرّيّة، وسلامةُ CRLF.
الاستعمال: python patch_phone_mode.py <جذر مصدر vscode>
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

MARK = "mihrab-phone-mode"

NEW_FILES = [
    ("mihrabPhone.ts", "src/vs/workbench/browser/mihrabPhone.ts"),
    ("mihrabPhoneMode.ts", "src/vs/workbench/browser/mihrabPhoneMode.ts"),
    ("mihrabPhone.css", "src/vs/workbench/browser/media/mihrabPhone.css"),
    ("mihrabShell.ts", "src/vs/workbench/browser/mihrabShell.ts"),
    ("mihrabPhoneShell.ts", "src/vs/workbench/browser/mihrabPhoneShell.ts"),
    ("mihrabPhoneBar.ts", "src/vs/workbench/browser/mihrabPhoneBar.ts"),
    ("mihrabPinch.ts", "src/vs/workbench/browser/mihrabPinch.ts"),
    ("mihrabPinchZoom.ts", "src/vs/workbench/browser/mihrabPinchZoom.ts"),
    ("mihrabNames.ts", "src/vs/workbench/browser/mihrabNames.ts"),
    ("mihrabButtonNames.ts", "src/vs/workbench/browser/mihrabButtonNames.ts"),
    ("mihrabButtonNames.css", "src/vs/workbench/browser/media/mihrabButtonNames.css"),
    ("mihrabExport.ts", "src/vs/workbench/contrib/mihrabExport/browser/mihrabExport.ts"),
    ("mihrabMirror.ts", "src/vs/workbench/contrib/mihrabMirror/browser/mihrabMirror.ts"),
    ("mihrabSettingsMirror.ts", "src/vs/workbench/contrib/mihrabMirror/browser/mihrabSettingsMirror.ts"),
    ("mihrabKeys.ts", "src/vs/workbench/browser/mihrabKeys.ts"),
    ("mihrabKeyRow.ts", "src/vs/workbench/browser/mihrabKeyRow.ts"),
    ("mihrabKeyRow.css", "src/vs/workbench/browser/media/mihrabKeyRow.css"),
    ("mihrabNav.ts", "src/vs/workbench/browser/mihrabNav.ts"),
    ("mihrabPhoneNav.ts", "src/vs/workbench/browser/mihrabPhoneNav.ts"),
    ("mihrabPhoneNav.css", "src/vs/workbench/browser/media/mihrabPhoneNav.css"),
    ("mihrabStart.ts", "src/vs/workbench/browser/mihrabStart.ts"),
    ("mihrabPhoneStart.ts", "src/vs/workbench/browser/mihrabPhoneStart.ts"),
    ("mihrabPhoneStart.css", "src/vs/workbench/browser/media/mihrabPhoneStart.css"),
    ("mihrabHead.ts", "src/vs/workbench/browser/mihrabHead.ts"),
    ("mihrabPhoneHead.ts", "src/vs/workbench/browser/mihrabPhoneHead.ts"),
    ("mihrabStatus.ts", "src/vs/workbench/browser/mihrabStatus.ts"),
    ("mihrabPhoneStatus.ts", "src/vs/workbench/browser/mihrabPhoneStatus.ts"),
    ("mihrabPhoneHead.css", "src/vs/workbench/browser/media/mihrabPhoneHead.css"),
    ("mihrabSheet.ts", "src/vs/workbench/browser/mihrabSheet.ts"),
    ("mihrabHoverSheet.ts", "src/vs/workbench/browser/mihrabHoverSheet.ts"),
    ("mihrabHoverSheet.css", "src/vs/workbench/browser/media/mihrabHoverSheet.css"),
    ("mihrabSelection.ts", "src/vs/workbench/browser/mihrabSelection.ts"),
    ("mihrabSelectionStrip.ts", "src/vs/workbench/browser/mihrabSelectionStrip.ts"),
    ("mihrabHandles.ts", "src/vs/workbench/browser/mihrabHandles.ts"),
    ("mihrabSelectionStrip.css", "src/vs/workbench/browser/media/mihrabSelectionStrip.css"),
    ("mihrabSuggest.ts", "src/vs/workbench/browser/mihrabSuggest.ts"),
    ("mihrabSuggestStrip.ts", "src/vs/workbench/browser/mihrabSuggestStrip.ts"),
    ("mihrabSuggestStrip.css", "src/vs/workbench/browser/media/mihrabSuggestStrip.css"),
    ("mihrabRun.ts", "src/vs/workbench/contrib/mihrabRun/browser/mihrabRun.ts"),
    ("mihrabTrace.ts", "src/vs/workbench/contrib/mihrabRun/browser/mihrabTrace.ts"),
    ("mihrabRunner.ts", "src/vs/workbench/contrib/mihrabRun/browser/mihrabRunner.ts"),
    ("mihrabRunView.ts", "src/vs/workbench/contrib/mihrabRun/browser/mihrabRunView.ts"),
    ("mihrabRunView.css", "src/vs/workbench/contrib/mihrabRun/browser/media/mihrabRunView.css"),
    ("mihrabPhoneFiles.ts", "src/vs/workbench/contrib/mihrabPhoneFiles/browser/mihrabPhoneFiles.ts"),
    ("mihrabPhoneRows.ts", "src/vs/workbench/browser/mihrabPhoneRows.ts"),
    ("mihrabCommit.ts", "src/vs/workbench/contrib/mihrabCommit/browser/mihrabCommit.ts"),
    ("mihrabCommitBar.ts", "src/vs/workbench/contrib/mihrabCommit/browser/mihrabCommitBar.ts"),
    ("mihrabCommitBar.css", "src/vs/workbench/contrib/mihrabCommit/browser/media/mihrabCommitBar.css"),
    ("mihrabMenuSheet.ts", "src/vs/workbench/browser/mihrabMenuSheet.ts"),
    ("mihrabMenuSheet.css", "src/vs/workbench/browser/media/mihrabMenuSheet.css"),
    ("mihrabQuickSheet.ts", "src/vs/workbench/browser/mihrabQuickSheet.ts"),
    ("mihrabQuickSheet.css", "src/vs/workbench/browser/media/mihrabQuickSheet.css"),
    ("mihrabQuickRows.ts", "src/vs/platform/quickinput/browser/mihrabQuickRows.ts"),
    ("mihrabOverlayFollow.ts", "src/vs/base/browser/mihrabOverlayFollow.ts"),
]

_ANCHOR = "//#region --- workbench contributions\n"
_MENU_IMPORT = "import { ContextMenuService } from '../platform/contextview/browser/contextMenuService.js';\n"
_MENU_REGISTER = "registerSingleton(IContextMenuService, ContextMenuService, InstantiationType.Delayed);\n"
_LAYOUT_IMPORT = "import { SidebarPart } from './parts/sidebar/sidebarPart.js';\n"
_LAYOUT_PLATFORM = "isWeb, isIOS }"
_PART_IMPORT = "import { assertReturnsDefined } from '../../base/common/types.js';\n"
_PART_TITLE = "const titleHeight = this.options.titleHeight?.() ?? (this.layoutService.isFloatingPanelsEnabled() ? PartLayout.AREA_HEIGHT_MODERN_UI : PartLayout.TITLE_HEIGHT);"
_CHAT_HIDDEN = "if (isWeb && !this.environmentService.remoteAuthority) {"
_GROUP_IMPORT = "import { EditorInput } from '../../../common/editor/editorInput.js';\n"
_GROUP_HEIGHT = "\tget minimumHeight(): number { return this.editorPane.minimumHeight; }\n"
_GRID_LAYOUT = "this.workbenchGrid.layout(this._mainContainerDimension.width, this._mainContainerDimension.height);"
_MENU_RESIZE = "this.delegate!.canRelayout === false && !("
_MENU_FONT = ".monaco-menu {\n\tfont-size: 13px;"
_SCM_IMPORT = "import { asCSSUrl } from '../../../../base/browser/cssValue.js';\n"
_SCM_ROW = "FONT.sidebarSize28 + 8;\n\t\t} else {\n\t\t\treturn "
_OVERLAY_IMPORT = "import { generateUuid } from '../common/uuid.js';\n"
_OVERLAY_FIELD = "\tprivate _clippingAnchor?: { readonly element: HTMLElement; readonly name: string };\n"
_OVERLAY_STYLES = "\t\tthis._root.style.pointerEvents = 'none';\n"
_OVERLAY_DISPOSE = "\t\tthis.root.remove();\n"
_OVERLAY_ANCHOR = "\t\tif (this._currentAnchor?.element !== anchorElement) {\n"
_QUICK_IMPORT = "import { IQuickInputStyles } from './quickInput.js';\n"
_QUICK_HEIGHTS = "\t\t\treturn 30;\n\t\t}\n\t\treturn element.saneDetail ? 44 : 22;\n"
_QUICK_STEP = "Math.floor(maxHeight / 44) * 44"
_QUICK_STEP_PHONE = "Math.floor(maxHeight / quickRowSize(44)) * quickRowSize(44)"
_QUICK_PEEK = "\t\t\t+ 6\n\t\t\t}px`"
_QUICK_PEEK_PHONE = _QUICK_PEEK.replace("6", "quickRowPeek()")
_INPUT_IMPORT = "import { QuickInputBox } from './quickInputBox.js';\n"
_INPUT_MESSAGE = "protected noValidationMessage: string | undefined = QuickInput.noPromptMessage;"
_INPUT_PROMPT = "\t\tthis.noValidationMessage = prompt\n\t\t\t? localize('inputModeEntryDescription', \"{0} (Press 'Enter' to confirm or 'Escape' to cancel)\", prompt)\n\t\t\t: QuickInput.noPromptMessage;\n"
_TREE_ROW_IMPORT = "import { QuickInputTreeRenderer } from './quickInputTreeRenderer.js';\n"
_TREE_ROW = "\tgetHeight(_element: T): number {\n\t\treturn FONT.sidebarSize22;\n"
_TREE_IMPORT = "import { IQuickInputStyles } from '../quickInput.js';\n"
_VIEWPORT = "width=device-width, initial-scale=1.0, maximum-scale=1.0, minimum-scale=1.0, user-scalable=no"
_EXPLORER_IMPORT = "import { asCssVariable } from '../../../../../platform/theme/common/colorUtils.js';\n"
_EXPLORER_STATIC_HEIGHT = "\tstatic getHeight(): number {\n\t\treturn FONT.sidebarSize22;\n"
_EXPLORER_HEIGHT = "\tgetHeight(element: ExplorerItem): number {\n\t\treturn FONT.sidebarSize22;\n"
_MODERN_UI_IMPORT = "import { LayoutDensityMenu } from '../../../browser/actions/layoutDensityActions.js';\n"
_PANE_HEADER = "\t\tsetGlobalPaneHeaderSize(paneHeaderSize);\n"
_FILE_MENU_IMPORT = "import { Categories } from '../../../../platform/action/common/actionCommonCategories.js';\n"
_NOT_PHONE = "ContextKeyExpr.not(PHONE_CONTEXT)"
_EXPLORER_VIEW_IMPORT = "import { IViewPaneOptions, ViewPane } from '../../../../browser/parts/views/viewPane.js';\n"
_REFRESH_WHEN = "when: ContextKeyExpr.equals('view', VIEW_ID),\n\t\t\t\torder: 30"
_COLLAPSE_WHEN = "when: ContextKeyExpr.equals('view', VIEW_ID),\n\t\t\t\torder: 40"
_CUT_WHEN = "\t\ttitle: nls.localize('cut', \"Cut\"),\n\t},\n\twhen: ContextKeyExpr.and(ExplorerRootContext.toNegated(), ExplorerResourceWritableContext)"
_COPY_WHEN = "\t\ttitle: COPY_FILE_LABEL,\n\t},\n\twhen: ExplorerRootContext.toNegated()"
_PASTE_WHEN = "\t\tprecondition: ContextKeyExpr.and(ExplorerResourceWritableContext, FileCopiedContext)\n\t},\n\twhen: ExplorerFolderContext"
_DELETE_WHEN = "\twhen: ContextKeyExpr.and(ExplorerRootContext.toNegated(), ExplorerResourceMoveableToTrash.toNegated())"
_DELETE_IMPORT = "import { IFileService } from '../../../../platform/files/common/files.js';\n"
_DELETE_SIGNATURE = "skipConfirm = false, ignoreIfNotExists = false): Promise<void> {"
_DELETE_RETRY = "elements, useTrash, skipConfirm, ignoreIfNotExists);"
_DELETE_DETAIL = "\tconst deleteDetail = distinctElements.some(e => e.isDirectory || e.isUnknown) ?"
_DETAIL_CONFIRM = "\t\tdetail += deleteDetail;\n"
_DETAIL_TRASH_FAILED = "\t\t\tdetailMessage = deleteDetail;\n"
_DELETE_CALL = "accessor.get(IFilesConfigurationService), stats, "
_PAGE_ROOT = "\t\tglobalThis._VSCODE_FILE_ROOT = baseUrl + '/out/';\n"
_PAGE_LANGUAGE = """\
\t\tglobalThis._VSCODE_NLS_LANGUAGE = 'ar';
\t\tconst configuration = document.getElementById('vscode-workbench-web-configuration');
\t\tconst settings = JSON.parse(configuration.getAttribute('data-settings'));
\t\tsettings.productConfiguration.builtInExtensionsLanguagePackUrlTemplate = baseUrl + '/extensions/language-pack-{language}';
\t\tconfiguration.setAttribute('data-settings', JSON.stringify(settings));
"""

# صنفُ الهاتف كما في ‏patches/core/mihrabPhone.ts (‏PHONE_CLASS)؛ ويطابق L0 بينهما.
PHONE_CLASS = "mihrab-phone"
_RESET_SERVICES = "\t\t\t\tconst logService = accessor.get(ILogService);\n"
_RESET = "\t\t\t\t\t\tawait provider?.reset();\n"
_RESET_QUESTION = """\
\t\t\t\tconst result = await dialogService.confirm({
\t\t\t\t\tmessage: localize('reset user data message', "Would you like to reset your data (settings, keybindings, extensions, snippets and UI State) and reload?")
\t\t\t\t});

\t\t\t\tif (result.confirmed) {
"""
# الإضافاتُ عند الخادم إن كان، فلا تُمحى. والدخولُ إلى الحسابات في localStorage في التطبيق، ولا يمسّه المحو؛ وبلا خادمٍ
# في الذاكرة (‏web/boot.js بلا secretStorageProvider)، فيضيع مع كلّ تحميلٍ ولا يَعِد به السؤال [T823].
_RESET_WARNING = """\
\t\t\t\tconst result = await dialogService.confirm({
\t\t\t\t\ttype: 'warning',
\t\t\t\t\tmessage: localize('mihrabResetQuestion', "Erase your data and reload?"),
\t\t\t\t\tdetail: accessor.get(IBrowserWorkbenchEnvironmentService).remoteAuthority
\t\t\t\t\t\t? localize('mihrabResetDetail', "Settings, keybindings, snippets, UI state and everything you typed but did not save will be erased and cannot be recovered. Your saved files, extensions and sign-ins stay.")
\t\t\t\t\t\t: localize('mihrabResetDetailExtensions', "Settings, keybindings, extensions, snippets, UI state and everything you typed but did not save will be erased and cannot be recovered. Your saved files stay."),
\t\t\t\t\tprimaryButton: localize('mihrabResetButton', "Erase Data")
\t\t\t\t});
\t\t\t\tif (!result.confirmed) {
\t\t\t\t\treturn; // كان الإلغاءُ يعيد التحميل أيضًا [T823]
\t\t\t\t}

\t\t\t\tif (result.confirmed) {
"""
_MAIN_PART_END = ("\t\tsuper(editorPartsView, Parts.EDITOR_PART, '', mainWindow.vscodeWindowId, instantiationService, themeService, "
                  "configurationService, storageService, layoutService, hostService, contextKeyService);\n\t}\n")

FILES = [
    (
        "src/vs/workbench/workbench.web.main.ts",
        MARK,
        [
            (
                _ANCHOR,
                _ANCHOR + "\n// " + MARK + ": وضعُ الهاتف — في المتصفّح وحدَه\nimport './browser/mihrabPhoneMode.js';\nimport './browser/mihrabKeyRow.js';\nimport './browser/mihrabPhoneNav.js';\nimport './browser/mihrabPhoneHead.js';\nimport './browser/mihrabPhoneStart.js';\nimport './browser/mihrabHoverSheet.js';\nimport './browser/mihrabQuickSheet.js';\nimport './browser/mihrabSelectionStrip.js';\nimport './contrib/mihrabRun/browser/mihrabRunView.js';\nimport './contrib/mihrabPhoneFiles/browser/mihrabPhoneFiles.js';\nimport './contrib/mihrabExport/browser/mihrabExport.js';\nimport './contrib/mihrabMirror/browser/mihrabSettingsMirror.js';\nimport './contrib/mihrabCommit/browser/mihrabCommitBar.js';\nimport './browser/mihrabPinchZoom.js';\nimport './browser/mihrabButtonNames.js';\nimport './browser/mihrabSuggestStrip.js';\n",
                1,
            ),
            (_MENU_IMPORT, "import { MihrabContextMenuService } from './browser/mihrabMenuSheet.js';\n", 1),
            (_MENU_REGISTER, _MENU_REGISTER.replace(", ContextMenuService,", ", MihrabContextMenuService,"), 1),
        ],
    ),
    (
        # [T364] على الهاتف أقلُّ عرض المحرّر الرئيس صفر، فيمكن أن يأخذ الشريطُ الجانبيّ عرضَ الشاشة (يملؤه ‏PhonePanels
        # في mihrabPhone.ts). في ‏MainEditorPart وحدَه لا في ‏EditorPart: فلو وُضع فيه لورثه المحرّرُ في نافذةٍ مساعدة وفي العائمة.
        # والقرارُ صنفُ الحاوية لا استيرادٌ من mihrabPhone.ts: فلا يتغيّر سلوكُ نسخة سطح المكتب، والصنفُ لا يوضع فيها.
        "src/vs/workbench/browser/parts/editor/editorPart.ts",
        MARK,
        [
            (
                _MAIN_PART_END,
                _MAIN_PART_END
                + "\n\t// " + MARK + ": على الهاتف يأخذ الشريطُ الجانبيّ عرضَ الشاشة [T364]\n"
                + "\toverride get minimumWidth(): number { return this.layoutService.mainContainer.classList.contains('"
                + PHONE_CLASS + "') ? 0 : super.minimumWidth; }\n",
                1,
            ),
        ],
    ),
    (
        # [T806] قبل المحو لا بعده: إن أُغلق التطبيقُ بينهما بقيت البياناتُ كلُّها ونُسخت من جديد، ولم يُظنّ أنّها تلفت.
        "src/vs/workbench/browser/web.main.ts",
        "_mihrab.forgetSettingsMirror",
        [
            (_RESET_SERVICES, _RESET_SERVICES + "\t\t\t\tconst commandService = accessor.get(ICommandService);\n", 1),
            (_RESET, "\t\t\t\t\t\tawait commandService.executeCommand('_mihrab.forgetSettingsMirror');\n" + _RESET, 1),
            (_RESET_QUESTION, _RESET_WARNING, 1),
        ],
    ),
    (
        # [T623] عنوانُ الشريط الجانبيّ واللوحة 48 على هاتفٍ عند الإقلاع، كرأس المحرّر (‏phoneTitleSize في mihrabPhoneRows.ts).
        "src/vs/workbench/browser/part.ts",
        "mihrabPhoneRows.js",
        [
            (_PART_IMPORT, _PART_IMPORT + "import { phoneTitleSize } from './mihrabPhoneRows.js';\n", 1),
            (_PART_TITLE, _PART_TITLE.replace("= this", "= phoneTitleSize(this").replace(";", ");"), 1),
        ],
    ),
    (
        "src/vs/workbench/browser/layout.ts",
        "mihrabPhoneBar.js",
        [
            (_LAYOUT_IMPORT, _LAYOUT_IMPORT + "import { isPhone } from './mihrabPhone.js';\nimport { phoneSideWidth, phoneTakenHeight } from './mihrabPhoneBar.js';\n", 1),
            (_LAYOUT_PLATFORM, "isWeb, isIOS, isMobile }", 1),
            (_CHAT_HIDDEN, "if (isWeb && (!this.environmentService.remoteAuthority || isPhone(isMobile, mainWindow.screen))) {", 1),
            (_GRID_LAYOUT, "this.workbenchGrid.layout(this._mainContainerDimension.width - phoneSideWidth(), this._mainContainerDimension.height - phoneTakenHeight());", 1),
        ],
    ),
    (
        # [T1195] أقلُّ ارتفاع المحرّر 70، وما بقي فوق صفّ المفاتيح لمن يكتب والهاتفُ بالعرض قد يكون أقلَّ منه.
        "src/vs/workbench/browser/parts/editor/editorGroupView.ts",
        "mihrabPhoneBar.js",
        [
            (_GROUP_IMPORT, _GROUP_IMPORT + "import { phoneEditorMinimum } from '../../mihrabPhoneBar.js';\n", 1),
            (_GROUP_HEIGHT, _GROUP_HEIGHT.replace("this.editorPane.minimumHeight", "phoneEditorMinimum(this.editorPane.minimumHeight)"), 1),
        ],
    ),
    (
        # [T401] صفُّ المستكشف 44 على هاتفٍ عند الإقلاع (‏phoneRowSize في mihrabPhoneRows.ts)، والارتفاعُ من خطّ الشريط الجانبيّ
        # كما يضعه VSCodium فيما عداه. ويقرأ المستكشفُ الثابتَ حشوةً أسفل قائمته، فيُرقَّع معه.
        "src/vs/workbench/contrib/files/browser/views/explorerViewer.ts",
        "mihrabPhoneRows.js",
        [
            (_EXPLORER_IMPORT, _EXPLORER_IMPORT + "import { phoneRowSize } from '../../../../browser/mihrabPhoneRows.js';\n", 1),
            (_EXPLORER_STATIC_HEIGHT, _EXPLORER_STATIC_HEIGHT.replace("return FONT.sidebarSize22;", "return phoneRowSize(FONT.sidebarSize22);"), 1),
            (_EXPLORER_HEIGHT, _EXPLORER_HEIGHT.replace("return FONT.sidebarSize22;", "return phoneRowSize(FONT.sidebarSize22);"), 1),
        ],
    ),
    (
        # [T401] رأسُ اللوحة 44 على هاتفٍ عند الإقلاع: الواجهةُ الحديثة وحدَها تضع ما يحسبه التخطيطُ (‏setGlobalPaneHeaderSize)،
        # عند الإقلاع وكلّما تغيّر إعدادُها، ولا حدثَ له يُستمع إليه. فيمرّ ما تضعه بـphoneRowSize، ومتغيّرُ الورقة في mihrabPhone.css.
        "src/vs/workbench/contrib/modernUI/browser/modernUI.contribution.ts",
        "mihrabPhoneRows.js",
        [
            (_MODERN_UI_IMPORT, _MODERN_UI_IMPORT + "import { phoneRowSize } from '../../../browser/mihrabPhoneRows.js';\n", 1),
            (_PANE_HEADER, "\t\tsetGlobalPaneHeaderSize(phoneRowSize(paneHeaderSize));\n", 1),
        ],
    ),
    (
        # [T401] على الهاتف القصُّ والنسخُ واللصق مخفيّة («نقل إلى...» بدلُها في mihrabPhoneFiles.ts)، و«حذف نهائياً» للمجلّد
        # وحدَه: للملفّ «حذف» هناك. والسياقُ ‏PHONE_CONTEXT حيٌّ لا يُقرَّر عند الإقلاع، ولا يوضع على سطح المكتب فيبقى كالمنبع.
        "src/vs/workbench/contrib/files/browser/fileActions.contribution.ts",
        "PHONE_CONTEXT",
        [
            (_FILE_MENU_IMPORT, _FILE_MENU_IMPORT + "import { PHONE_CONTEXT } from '../../../browser/mihrabPhone.js';\n", 1),
            (_CUT_WHEN, _CUT_WHEN.replace("ExplorerResourceWritableContext)", "ExplorerResourceWritableContext, " + _NOT_PHONE + ")"), 1),
            (_COPY_WHEN, _COPY_WHEN.replace("ExplorerRootContext.toNegated()", "ContextKeyExpr.and(ExplorerRootContext.toNegated(), " + _NOT_PHONE + ")"), 1),
            (_PASTE_WHEN, _PASTE_WHEN.replace("when: ExplorerFolderContext", "when: ContextKeyExpr.and(ExplorerFolderContext, " + _NOT_PHONE + ")"), 1),
            (_DELETE_WHEN, _DELETE_WHEN.replace(".toNegated())", ".toNegated(), ContextKeyExpr.or(ExplorerFolderContext, " + _NOT_PHONE + "))"), 1),
        ],
    ),
    (
        # [T1094] «تحديث» و«طي المجلدات» على الهاتف في قائمة نقاط المستكشف (‏mihrabPhoneFiles.ts) لا في رأس المجلّد: أربعةُ أزرارٍ
        # بعرض 48 لا تُبقي لاسمه مكانًا. و«ملف جديد» و«مجلد جديد» يبقيان.
        "src/vs/workbench/contrib/files/browser/views/explorerView.ts",
        "PHONE_CONTEXT",
        [
            (_EXPLORER_VIEW_IMPORT, "import { PHONE_CONTEXT } from '../../../../browser/mihrabPhone.js';\n" + _EXPLORER_VIEW_IMPORT, 1),
            (_REFRESH_WHEN, _REFRESH_WHEN.replace("ContextKeyExpr.equals('view', VIEW_ID)", "ContextKeyExpr.and(ContextKeyExpr.equals('view', VIEW_ID), " + _NOT_PHONE + ")"), 1),
            (_COLLAPSE_WHEN, _COLLAPSE_WHEN.replace("ContextKeyExpr.equals('view', VIEW_ID)", "ContextKeyExpr.and(ContextKeyExpr.equals('view', VIEW_ID), " + _NOT_PHONE + ")"), 1),
        ],
    ),
    (
        # [T733] حوارُ الحذف يَعِد باستعادة ملفٍّ لا يحفظه التراجع: المنبعُ لا يحفظ ما فوق ‏MAX_UNDO_FILE_SIZE (‏maxSize في
        # bulkFileEdits.ts). فيُقرأ حجمُه حين يُعرض النصّ، ويُقال ما يُقال للمجلّد. على كلّ المنصّات: الوعدُ خطأٌ في كلّها.
        "src/vs/workbench/contrib/files/browser/fileActions.ts",
        "restorableBySize",
        [
            (_DELETE_IMPORT, _DELETE_IMPORT + "import { restorableBySize } from '../../../browser/mihrabPhone.js';\n", 1),
            (_DELETE_SIGNATURE, _DELETE_SIGNATURE.replace("): Promise<void> {", ", fileService?: IFileService): Promise<void> {"), 1),
            (_DELETE_RETRY, _DELETE_RETRY.replace(");", ", fileService);"), 1),
            (_DELETE_DETAIL,
             "\tconst restorable = async () => !fileService || restorableBySize(await Promise.all(distinctElements.map(e => e.isDirectory ? undefined : "
             "fileService.stat(e.resource).then(stat => stat.size, () => undefined))), MAX_UNDO_FILE_SIZE);\n"
             + _DELETE_DETAIL.replace("= distinctElements.some(", "= async () => !(await restorable()) || distinctElements.some("), 1),
            (_DETAIL_CONFIRM, _DETAIL_CONFIRM.replace("deleteDetail;", "await deleteDetail();"), 1),
            (_DETAIL_TRASH_FAILED, _DETAIL_TRASH_FAILED.replace("deleteDetail;", "await deleteDetail();"), 1),
            (_DELETE_CALL + "true);", _DELETE_CALL + "true, false, false, accessor.get(IFileService));", 1),
            (_DELETE_CALL + "false);", _DELETE_CALL + "false, false, false, accessor.get(IFileService));", 1),
        ],
    ),
    (
        "src/vs/code/browser/workbench/workbench.html",
        "interactive-widget=",
        [
            (_VIEWPORT, _VIEWPORT + ", interactive-widget=resizes-content", 1),
            (_PAGE_ROOT, _PAGE_ROOT + _PAGE_LANGUAGE, 1),
        ],
    ),
    (
        "src/vs/workbench/contrib/scm/browser/scmViewPane.ts",
        "mihrabPhone.js",
        [
            (_SCM_IMPORT, "import { mainWindow } from '../../../../base/browser/window.js';\nimport { isMobile } from '../../../../base/common/platform.js';\nimport { isPhone } from '../../../browser/mihrabPhone.js';\n" + _SCM_IMPORT, 1),
            (_SCM_ROW, _SCM_ROW + "isPhone(isMobile, mainWindow.screen) ? 48 : ", 1),
        ],
    ),
    (
        "src/vs/base/browser/ui/contextview/contextview.ts",
        "platform.isMobile",
        [(_MENU_RESIZE + "platform.isIOS && ", _MENU_RESIZE + "(platform.isIOS || platform.isMobile) && ", 1)],
    ),
    (
        # القائمةُ في ‏shadow DOM: لا تبلغها أوراقُنا، ويبلغها المتغيّر. وبلا وضع الهاتف واحد [T410]
        "src/vs/base/browser/ui/menu/menu.ts",
        "--mihrab-text-scale",
        [(_MENU_FONT, _MENU_FONT.replace("13px", "calc(13px * var(--mihrab-text-scale, 1))"), 1)],
    ),
    (
        # [T366] صفُّ الاختيار السريع 48 على الهاتف ويكبر مع الخطّ (‏phoneQuickRow في mihrabQuickRows.ts)، وأقصى القائمة صفوفٌ
        # ونصفُ صفّ (‏quickRowPeek). وبلا جوابٍ من ‏mihrabQuickSheet.ts (سطحُ المكتب) يبقى ارتفاعُ المنبع.
        "src/vs/platform/quickinput/browser/quickInputList.ts",
        "mihrabQuickRows.js",
        [
            (_QUICK_IMPORT, "import { quickRowPeek, quickRowSize } from './mihrabQuickRows.js';\n" + _QUICK_IMPORT, 1),
            (_QUICK_HEIGHTS, _QUICK_HEIGHTS.replace("return 30;", "return quickRowSize(30);").replace("element.saneDetail ? 44 : 22;", "quickRowSize(element.saneDetail ? 44 : 22);"), 1),
            (_QUICK_STEP, _QUICK_STEP_PHONE, 1),
            (_QUICK_PEEK, _QUICK_PEEK_PHONE, 1),
        ],
    ),
    (
        # [T977] حقلُ الإدخال على الهاتف شرحُه وحدَه. وبلا جوابٍ من ‏mihrabQuickSheet.ts (سطحُ المكتب) يبقى نصُّ المنبع.
        "src/vs/platform/quickinput/browser/quickInput.ts",
        "mihrabQuickRows.js",
        [
            (_INPUT_IMPORT, "import { inputMessage } from './mihrabQuickRows.js';\n" + _INPUT_IMPORT, 1),
            (_INPUT_MESSAGE, _INPUT_MESSAGE.replace("QuickInput.noPromptMessage", "inputMessage(undefined, QuickInput.noPromptMessage)"), 1),
            (_INPUT_PROMPT, _INPUT_PROMPT.replace("= prompt\n", "= inputMessage(prompt, prompt\n").replace("noPromptMessage;", "noPromptMessage);"), 1),
        ],
    ),
    (
        "src/vs/platform/quickinput/browser/tree/quickInputDelegate.ts",
        "mihrabQuickRows.js",
        [
            (_TREE_ROW_IMPORT, "import { quickRowSize } from '../mihrabQuickRows.js';\n" + _TREE_ROW_IMPORT, 1),
            (_TREE_ROW, _TREE_ROW.replace("return FONT.sidebarSize22;", "return quickRowSize(FONT.sidebarSize22);"), 1),
        ],
    ),
    (
        "src/vs/platform/quickinput/browser/tree/quickInputTreeController.ts",
        "mihrabQuickRows.js",
        [
            (_TREE_IMPORT, "import { quickRowPeek, quickRowSize } from '../mihrabQuickRows.js';\n" + _TREE_IMPORT, 1),
            (_QUICK_STEP, _QUICK_STEP_PHONE, 1),
            (_QUICK_PEEK, _QUICK_PEEK_PHONE, 1),
        ],
    ),
    (
        "src/vs/base/browser/overlayLayoutElement.ts",
        "mihrabOverlayFollow.js",
        [
            (_OVERLAY_IMPORT, _OVERLAY_IMPORT + "import { followsOnPhone, OverlayFollow } from './mihrabOverlayFollow.js';\n", 1),
            (_OVERLAY_FIELD, _OVERLAY_FIELD + "\tprivate _follow?: OverlayFollow;\n", 1),
            (_OVERLAY_STYLES, _OVERLAY_STYLES + "\t\tthis._follow?.update();\n", 1),
            (_OVERLAY_DISPOSE, "\t\tthis._follow?.dispose();\n" + _OVERLAY_DISPOSE, 1),
            (_OVERLAY_ANCHOR, "\t\tif (this._follow || followsOnPhone(anchorElement)) {\n\t\t\tthis._follow ??= new OverlayFollow(this._root, this.content);\n"
             "\t\t\tthis._follow.follow(anchorElement, options?.clippingContainer);\n\t\t\tsetParentFlowTo(this.content, anchorElement);\n"
             "\t\t\tthis._updateZIndex(anchorElement);\n\t\t\treturn;\n\t\t}\n" + _OVERLAY_ANCHOR, 1),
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
        print("الاستعمال: python patch_phone_mode.py <جذر مصدر vscode>", file=sys.stderr)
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
        print("❌ رقعةُ وضع الهاتف لم تكتمل.", file=sys.stderr)
        return 1
    print("✅ وضعُ الهاتف في المنضدة (صنفٌ ومفتاحُ سياقٍ وافتراضات).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
