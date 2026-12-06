# -*- coding: utf-8 -*-
"""مانيفست رُقَع محراب — مصدر الحقيقة الوحيد لطبقة الاختبار (L0/L1).

لكلّ مرقِّع يُطبَّق على مصدر المنبع (VSCode داخل VSCodium): كيف يُستدعى (ملفّ مفرد أم
جذر)، وأيّ ملفّات المنبع يمسّها. **مشتقّ حرفيًّا من كتلة الحقن في patch_bundle_extensions.py**
(الأوامر التي يشغّلها build.sh المنبع). حين تُغيّر أهداف مرقِّع، حدّث هنا — واختبار L0
يتحقّق أنّ المانيفست متّسق مع المرقِّعات الفعليّة.

الأوضاع:
  - "file": يُستدعى `python <patcher> <target.ts>` — target واحد.
  - "root": يُستدعى `python <patcher> <root>` — يشتقّ ملفّاته من قائمة FILES داخله.
"""

# (اسم المرقِّع، الوضع، [ملفّات المنبع النسبيّة التي يمسّها])
# ملاحظة: نسخُ ورقتَي الأنماط إلى media/ ليس من عمل `patch_workbench_rtl` (كما كان مكتوبًا
# هنا خطأً) — يفعله `build.sh` تهيئةً و`patch_bundle_extensions` حقنًا. والمرقِّعُ يحقن
# **استيرادَهما** وحدَه. وفحصُ المراسي يحتاج workbench.ts فقط.
PATCHERS = [
    ("patch_main_locale.py", "file", ["src/mainImpl.ts"]),
    ("patch_workbench_rtl.py", "file", ["src/vs/workbench/browser/workbench.ts"]),
    ("patch_menubar_rtl.py", "file", ["src/vs/base/browser/ui/menu/menubar.ts"]),
    ("patch_menu_rtl.py", "file", ["src/vs/base/browser/ui/menu/menu.ts"]),
    ("patch_gridview_marker.py", "file", ["src/vs/base/browser/ui/grid/gridview.ts"]),
    ("patch_splitview_rtl.py", "file", ["src/vs/base/browser/ui/splitview/splitview.ts"]),
    ("patch_sash_rtl.py", "file", ["src/vs/base/browser/ui/sash/sash.ts"]),
    ("patch_tabsdrop_rtl.py", "file",
     ["src/vs/workbench/browser/parts/editor/multiEditorTabsControl.ts"]),
    ("patch_welcome_rtl.py", "file",
     ["src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStarted.ts"]),
    # اتّجاهُ لوح شرح الجولة: مستندُ webview مستقلٌّ لا يرث dir القشرة (والمطهِّر ينزع dir
    # من محتوانا، فلا مَخرجَ من L1). يشتقّ dir/lang من مستند المضيف.
    ("patch_walkthrough_dir.py", "file",
     ["src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStartedDetailsRenderer.ts"]),
    # إسقاط جولات المنبع التعريفيّة كي تتصدّر جولة محراب صفحةَ الترحيب.
    ("patch_walkthroughs_drop.py", "file",
     ["src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStartedService.ts"]),
    # تصريح <html lang> من product.defaultLocale (يُفعّل :lang(ar) ويُصلح نطق قارئات الشاشة).
    ("patch_html_lang.py", "file",
     ["src/vs/code/electron-browser/workbench/workbench.ts"]),
    # افتراضُ الحوار المشروط = custom: بدونه يعرض ويندوز حوارَه بلغته وباتّجاه LTR.
    ("patch_dialog_style.py", "file",
     ["src/vs/workbench/electron-browser/desktop.contribution.ts"]),
    # جذر: رابطُ «الامتدادات المسموحة» [BR-05] إلى صفحة محراب لا إلى aka.ms، في مصدر المولِّد
    # (`policyData.jsonc`، ملفٌّ مولَّدٌ مودَعٌ في المنبع) وفي وصف الإعداد (`extensionManagement.ts`).
    ("patch_policy_links.py", "root", None),
    # جذر: مجلّد إعدادات المشروع `.محراب` بتوافقٍ خلفيّ. ستّةَ عشرَ ملفًّا لأنّ المنبع
    # يكتب '.vscode' حرفيًّا خارج ثابته — تبديلُ الثابت وحده يجعل المحرّر يقرأ من
    # مكانٍ ويكتب في آخر بلا خطأٍ ولا سجلّ. يُضيف كذلك وحدتَي TS من patches/core/.
    ("patch_config_folder.py", "root", None),
    # عناوين لوحة الإعدادات: مشتقّةٌ حسابيًّا من اسم المفتاح وقت التشغيل، فلا مدخلَ لها
    # في NLS ولا يبلغها خبزُ العربيّة. تُعرَّب بإلحاق استدعاءٍ بمخرَج wordifyKey.
    ("patch_settings_labels.py", "root", None),
    # بياناتُ نسخةِ ويندوز في الثنائيّات المشحونة: المنبعُ يكتب ناشرَه في أربعة
    # مواضعَ (‏حزمةُ Electron · rcedit للوحدات الأصليّة · بناءُ الخادم · مواردُ CLI)،
    # فكان المشحونُ ينسب نفسَه إلى VSCodium وإلى Microsoft Corporation.
    ("patch_win_metadata.py", "root", None),
    # بنودُ لوح الترحيب في المتصفّح [م-٢٨]: يُطفِئ «فتح المستودع…» (أمرُه من إضافةِ
    # مايكروسوفت المِلكيّة التي لا نشحنها) ويضع مكانَه «فتح مجلّداً…» بشرط
    # `hasWebFileSystemAccess`. **وكان خارجَ هذه القائمة**، أي خارجَ L1 كلِّه — حتّى
    # كسر بناءَ ويندوز بمِرساةٍ فيها `\n` حرفيًّا لا تُطابِق `\r\n` [CRLF-01].
    ("patch_welcome_web_entries.py", "root", None),
    # فجوةُ البطاقات العائمة ‎10px‎ مع سمتَي محراب و‎4px‎ مع غيرهما (تصميمُ الزجاج السائل، القسم 2ب):
    # دالّتا الهامش وكتلةُ CSS بأصناف السمتين، وإعادةُ الرسم عند تبديل السمة، وشاشةُ البدء — سبعةُ
    # ملفّات تُغيَّر معًا أو لا تُغيَّر.
    ("patch_floating_gap.py", "root", None),
    # شريطُ الأنشطة بطاقةٌ مستقلّةٌ مع سمتَي محراب (تصميمُ الزجاج السائل، القسم 3): شروطُ الالتصاق الثلاثةُ في
    # الشيفرة وقواعدُه في الورقة تُبوَّب بشرط الفجوة نفسِه (‏isMihrabFloatingGap) — فتتطلّب رقعةَ الفجوة قبلها.
    ("patch_activitybar_card.py", "root", None),
    # شريطُ العنوان يتّسع لحبّةٍ زجاجيّةٍ بفجوة البطاقات فوقها وتحتها مع سمتَي محراب (القسم 4): ‏minimumHeight في
    # الجزأين، وإشاراتُ المرور في macOS — بشرط الفجوة نفسِه (‏isMihrabFloatingGap)، فتتطلّب رقعةَ الفجوة قبلها.
    ("patch_titlebar_card.py", "root", None),
    # ارتفاعُ بنود القوائم وقوّةُ تمويهها متغيّران (بقيم المنبع افتراضًا): الورقةُ المولَّدة تُحقَن في
    # shadow DOM فلا تبلغها قاعدة، والمتغيّرُ يعبر الظلَّ بالوراثة.
    ("patch_menu_tokens.py", "file", ["src/vs/base/browser/ui/menu/menu.ts"]),
    # ‏`patch_esbuild_fileurl.py` [م-٣٢] تقاعد مع ترقية 1.143: المنبعُ اعتمد الإصلاحَ
    # نفسَه حرفيًّا (`fileURLToPath(import.meta.resolve('typescript'))`)، فصار المرقِّعُ
    # لا يغيّر شيئًا — وأمسك L1 ذلك («لم يتغيّر أيّ ملفّ»).
]

# ‏**مرقِّعٌ يتطلّب آخرَ قبله**: يستعمل ما يُدرجه ذاك في المنبع (دالّةً، صنفًا). وL1 يطبّق المتطلَّبَ على
# الشجرة نفسِها أوّلًا ثمّ يقيس المرقِّعَ على ناتجه — كما في البناء. وبلا هذا الجدول كان L1 يقيسه على منبعٍ
# نظيفٍ لا يجد فيه ما يتطلّبه، أو يُطمئن إلى مراسٍ لا يراها البناءُ بعد ترقيعٍ سابق.
PATCHER_PREREQUISITES = {
    "patch_activitybar_card.py": ["patch_floating_gap.py"],
    "patch_titlebar_card.py": ["patch_floating_gap.py"],
}

# رُقَع «الجذر» تشتقّ ملفّاتها من قائمة FILES داخلها. لا تُسرَد هنا يدويًّا: نسخةٌ
# يدويّة تتباعد عن الحقيقة صامتةً، فيمرّ فحصُ المراسي على ملفٍّ لم يعد مقصودًا.
ROOT_PATCHER_FILES_ATTR = {
    "patch_config_folder.py": "FILES",
    "patch_settings_labels.py": "FILES",
    "patch_win_metadata.py": "FILES",
    "patch_welcome_web_entries.py": "FILES",
    "patch_policy_links.py": "FILES",
    "patch_floating_gap.py": "FILES",
    "patch_activitybar_card.py": "FILES",
    "patch_titlebar_card.py": "FILES",
}

# مرقِّعات بناء لا تُطبَّق على مصدر vscode مباشرةً (تُستثنى من فحص المراسي L1، لكنّها
# تخضع لفحص الصياغة في L0):
BUILD_PATCHERS = [
    "patch_bundle_extensions.py",  # يرقّع build.sh المنبع (لا مصدر vscode)
    "bake_nls_arabic.py",          # خطوة بعد-بناء على الـartifacts
    "patch_extension_nls.py",      # حقن package.nls.ar.json للامتدادات (بعد-بناء)
    "patch_node_gyp_spectre.py",   # م0
    # ── مرقِّعاتُ ما بعد البناء: تعمل على شجرةِ مخرَجٍ لا على مصدر vscode ──
    # ‏L1 يقيس «هل تُطابِق المِرساةُ مصدرَ المنبع النظيف؟»، وهذه لا مصدرَ منبعٍ لها:
    # مدخلاتُها ناتجُ البناء أو سكربتاتُ VSCodium. وقاطعُها L2 (مِجَسُّ الحزمة) وL0.
    "patch_web_host.py",           # صفحةُ مضيف vscode-web وهويّتُها [WEB-04]
    "patch_workbench_font.py",     # نقلُ الخطّ المحزوم إلى ملفٍّ مجاور [AR-02 · م-٢٥]
    "patch_xterm_bidi.py",         # اتّجاهُ xterm في الحزمة المبنيّة
    "patch_cli_macapp.py",         # يرقّع build_cli.sh/prepare_assets.sh (سكربتا VSCodium)
    # ‏`dev/build.sh` يدهس `GH_REPO_PATH` بلا شرطٍ قبل أن تصل `utils.sh`، فتصديرُنا
    # كان يبدو إصلاحًا ولا يصل شيئًا — و[BR-05] يعود في كلّ بناءٍ كامل. يرقّع
    # سكربتَ VSCodium لا مصدرَ vscode، فلا مصدرَ منبعٍ نظيفًا له في L1.
    "patch_dev_build_env.py",
    # وجهتا الـCLI مخبوزتان في Rust بـ`option_env!` وقتَ الترجمة، فلا يبلغهما ترقيعُ
    # `product.json` ولا حزمةِ JS. يرقّع `build_cli.sh` (سكربتَ VSCodium) قبل
    # `cargo build` — لا مصدرَ منبعٍ نظيفًا له في L1 [BR-05].
    "patch_cli_endpoints.py",
    # ‏`undo_telemetry.sh` (سكربتُ VSCodium) يبتلع فشلَ `rg` في البناء المتقاطع [UNDO-01].
    "patch_undo_telemetry.py",
]

# مرقِّعاتٌ من `BUILD_PATCHERS` تعدّل **شيفرةَ VS Code** (في مخرَجه المبنيّ، أو في حزمةٍ من شجرته
# قبل التحزيم) فهي من الطبقة الثالثة لا من بناء محراب، وتذكرها شجرةُ `patches/README.md`.
# والمعيارُ **الشيفرة**: حقنُ ترجمات محراب (‏`bake_nls_arabic.py` · `patch_extension_nls.py`) بياناتُ
# بناءٍ لا تعديلُ شيفرة، وسكربتاتُ VSCodium وأدواتُ البناء كذلك — مكانُها كلِّها `build/`.
# يحرس الشجرةَ `_l3_tree_matches_manifest`.
L3_BUILD_PATCHERS = [
    "patch_xterm_bidi.py",
    "patch_workbench_font.py",
    "patch_web_host.py",
]

# رُقَعُ **المنبع** (diff موحَّد لا مرقِّع بايثون): تعديلاتٌ مصوغةٌ للرفع إلى microsoft/vscode
# ومحفوظةٌ هنا حتّى تُدمَج. تُطبَّق بـ`git apply --3way` داخل شجرة vscode بعد reset. لا مراسيَ
# لها تُفحَص فرديًّا: الفحصُ أن تُطبَّق نظيفةً على المنبع المثبَّت (L1) — وهو أقوى من مرساة.
#   • 010-editor-text-direction.patch ⇐ المقترح م-٢ (خيار editor.textDirection). وُلِّد من
#     شوكةٍ نظيفة على العقدة نفسها؛ لا يُحرَّر يدويًّا بل يُعاد توليده منها.
#   • 020-nonlatin-word-start.patch ⇐ المقترح م-١٥/ب (حدُّ الكلمة بعد أداة التعريف في
#     المطابقة الضبابيّة). أثرُه مقيسٌ في tests/dx/completion_rank.mjs — قبلَه وبعدَه.
CORE_DIFFS = [
    "patches/core/010-editor-text-direction.patch",
    "patches/core/020-nonlatin-word-start.patch",
    # صناديقُ الإدخال البسيطة (رسالةُ الالتزام · وحدةُ التصحيح · شرطُ نقطة التوقّف · الدردشة):
    # `getSimpleEditorOptions` يقرأ ستّةَ مفاتيحَ من الإعدادات ولا يقرأ `textDirection` ولا
    # `fontLigatures` — فكلُّ صندوقِ كتابةٍ في المنضدة فقرةٌ LTR بأحرفٍ مفكَّكة. وموضعُ الإصلاح
    # اختير هنا لا في `scmInput.ts` وحدَه: أحدَ عشرَ مستهلكًا يعبرون منه دفعةً واحدة.
    "patches/core/030-simple-editor-rtl-input.patch",
    # شجرةُ التنقيح تُحجَّم نصفَ تحجيم [DG-01]: ارتفاعُ الصفّ يتبع
    # `workbench.sideBar.experimental.fontSize` (‏`VariablesDelegate.getHeight` ⇐ `FONT.sidebarSize22`)
    # والحبرُ داخلَه مثبَّتٌ ‎13px‎ في الورقة. فمن كبّر خطَّ شريطه الجانبيّ كبُر صفُّه وبقي حرفُه —
    # وهو السطحُ الوحيدُ في الشريط الذي لا يجيب المفتاحَ الموضوعَ لتحجيمه. والرقعةُ **لا تُنشئ
    # مفتاحًا**: تربط الورقةَ بالمتغيّر الذي يضعه `sidebarPart.ts` سلفًا ويستهلكه بقيّةُ التنقيح.
    "patches/core/031-debug-tree-font-size.patch",
    # صندوقُ الالتزام يلتقط الاتّجاهَ والأشكالَ السياقيّةَ وارتفاعَ السطر **عند الإنشاء ولا
    # يتجدّد** [SC-01 · م-١٧]: المفاتيحُ الثلاثةُ ليست في مُرشِّح تغيّر الإعدادات، ومفتاحان
    # منها ليسا في حمولة `getEditorOptions()` أصلًا — فالمرشِّحُ وحدَه إصلاحٌ فارغٌ لاثنين من
    # ثلاثة. والصندوقُ يعمّر عمرَ الجلسة (‏`RowCache` يُعيد الصفوفَ إلى مخبأ)، فمن غيّر ثمّ
    # أظهر مستودعًا ثانيًا رأى **صندوقَين يختلفان في الاتّجاه** — خللٌ لا تأخير.
    "patches/core/032-scm-input-live-options.patch",
    # بندُ هروبِ إبراز يونيكود يعدّ **أيَّ** محرف ASCII خلطَ كتابتَين [AR-05 · م-١٣/ب]:
    # تعليقُ المنبع نفسُه يقول «لا تخلط الغريبَ بـASCII» — والمقصودُ خلطُ **كتابتَين**، لا
    # وجودُ غِراءِ معرّفات. فالشَرطةُ السفليّةُ في `حقل_اسم` كانت تُسقِط الإعفاءَ فتُصنَّد كلُّ
    # ألفٍ وهاءٍ في المعرّفات العربيّة. والقياسُ على بلاغِ مستخدمٍ حقيقيّ
    # (‏مفردات.yaml): ‎622‎ إبرازًا مرسومًا ⇐ ‎0‎، و‎1567‎ في كلّ ملفّات yaml ⇐ ‎7‎. **وصفرُ
    # حمايةٍ تسقط**: الكلمةُ التي تخلط كتابتَين حقًّا فيها حرفُ ASCII فتبقى مُشخَّصة.
    # والبديلُ المرفوض — رفعُ `allowedCharacters` إلى الجذر — كان يُسقِط الفحصَ الثلاثيَّ
    # كلَّه لتلك النقاط في كلّ لغة، ويمنعه توكيدٌ قائمٌ في AR-04.
    "patches/core/033-unicode-word-script-mixing.patch",
    # الطرفيّةُ حيث لا طرفيّة [WEB-05]: بناؤنا الثابت بلا خادم ⇒ `processSupported` كاذب،
    # وكلُّ أوامر الطرفيّة مُقيَّدةٌ به سلفًا. لكنّ **وصفَ العرض** غيرُ مقيَّد، ومنه يشتقّ
    # `viewsService` لسانَ اللوحة وأمرَ الفتح (‏Ctrl+Backquote) وبندَ قائمة العرض — ثلاثةُ
    # مداخلَ من إغفالٍ واحد. والرابعُ قاعدةُ Ctrl+Shift+C في `terminal.web.contribution.ts`:
    # تُسجَّل على سجلّ الاختصارات مباشرةً فتتخطّى `precondition` الذي يحرس الأمرَ في كلّ
    # مكانٍ آخر. والخامسُ بندُ «طرفيّة جديدة» في قائمة الطرفيّة — إخوتُه الأربعةُ في الكتلة
    # نفسِها يحملون الشرطَ وهو وحدَه لا يحمله. والوعدُ الذي لا خلفيّةَ له أسوأُ من غياب
    # الميزة: لوحٌ يُفتَح ولا يُنتج شيئًا يُقرأ عطبًا في جهاز المستخدم لا حدًّا في المنتَج.
    "patches/core/034-terminal-unavailable-in-web.patch",
    # ‏**اتّجاهُ حقول الإدخال يتبع محتواها، وافتراضُه اتّجاهُ التطبيق.** الطبقةُ الثانية لا تكفي:
    # ‏`unicode-bidi: plaintext` يضبط **تصييرَ** النصّ ولا يمسّ `direction` العنصر، وذاك ما يقرّر
    # **جهةَ الفيض** — وفيضُ اليسار في صندوقٍ يساريٍّ لا يُمرَّر أصلًا، فاستعلامٌ عربيٌّ طويل يخرج
    # من الصندوق ولا يلاحقه المؤشّر (مقيس: `scrollWidth = clientWidth`). وقلبُ الاتّجاه بالـCSS
    # يقلب العطبَ إلى اللاتينيّ ولا يزيله. و`dir="auto"` وحدَه لا يكفي كذلك: ارتدادُه المنصوصُ
    # عليه في HTML هو **اليسار** حين لا يجد محرفًا قويًّا، فحقلٌ فارغٌ أو `123` أو `-->` يصير
    # يساريًّا في تطبيقٍ عربيّ. فالرقعةُ تحسب أوّلَ محرفٍ قويٍّ بنفسها وترتدّ إلى اتّجاه المستند.
    "patches/core/035-inputbox-content-direction.patch",
    # عنوانُ نصّ الملاحظات كان حرفيًّا في `releaseNotesEditor.ts`، فلا يبلغه مفتاحٌ في
    # الهويّة: بلا الرقعة يقرأ مستخدمُ محرابٍ ملاحظاتِ إصدارِ VS Code — إنجليزيّةً،
    # ويساريّةً، وتصف بناءً غيرَ الذي بين يديه ولا تذكر تعديلَ محرابٍ واحدًا. وتُورِث
    # الرقعةُ مستندَ العرضِ اتّجاهَ القشرة: الـwebview مستندٌ مستقلٌّ لا يرث شيئًا.
    "patches/core/036-release-notes-source.patch",
]

# طبقة الأنماط (تُفحَص في L0/L2 لا L1):
CSS_PATCH = "patches/mihrab-rtl.css"

# ورقةُ الهويّة البصريّة [VA-05] — **منفصلةٌ عمدًا** عن ورقة الاتّجاه. قواعدُها ليست دَينَ
# اتّجاهٍ (لا تقلب شيئًا)، وخلطُها بالأولى كان يجعل مؤشّرَ صحّة الطبقات يبالغ في الدَّين.
# تُستورَد بعدها في workbench.ts، وتخضع لحارسٍ خاصٍّ يمنع تسلّلَ أيّ خاصّيّةٍ اتّجاهيّة إليها.
IDENTITY_CSS = "patches/mihrab-identity.css"

# ورقةُ الزجاج السائل — الثالثة، تُستورَد بعد الهويّة. لا تملك أصنافًا ولا تحمل اتّجاهًا:
# كلُّ محدّدٍ فيها معلَّقٌ على بوّابة الزجاج المنبعيّة (‏`modern-ui-frosted-glass`) وعلى صنفِ
# سمةٍ من سمات محراب يشتقّه VS Code من مُعرِّف الإضافة ومسار السمة. يحرسها `_glass_css_lint`
# (الحدود) و`_glass_contrast` (التباين فوق الزجاج) و`_glass_css_wired` (الوصول للحزمة).
GLASS_CSS = "patches/mihrab-glass.css"
GLASS_GATE_CLASS = "modern-ui-frosted-glass"
# السمتان اللتان يعمل عليهما الزجاج (ملفّ السمة كما في package.json). عاليتا التباين خارجه عمدًا.
GLASS_THEME_FILES = ("mihrab-dark-color-theme.json", "mihrab-light-color-theme.json")

# أصنافُ الهويّة المحقونة — **مصدرُ حقيقةٍ واحد** لثلاثة قرّاء: حارسا L0 (‏`_css_lint`
# و`_identity_css_lint`) ومِجَسّاتُ L2 في `check_injected.py`. تحقنها `patch_welcome_rtl.py`
# في ترويسة صفحة الترحيب. وكانت مسرودةً في موضعين، ونسختان لحقيقةٍ واحدة تتباعدان صامتتين:
# صنفٌ رابعٌ يُضاف إلى الحارس ولا يُضاف إلى المِجَسّ يمرّ بلا شاهدٍ على وصوله.
IDENTITY_CLASSES = ("mihrab-welcome-mark", "mihrab-welcome-pattern", "mihrab-welcome-lede")

# أصول الهوية البصريّة: يجهّزها build.sh في .mihrab-branding ويحقنها patch_bundle_extensions
# فوق resources/win32/ (electron.ts:winIcon='resources/win32/code.ico' ⇒ أيقونة الـexe؛
# code.iss:SetupIconFile ⇒ المُثبِّت؛ code_*x*.png ⇒ بلاطات ابدأ؛ default.ico ⇒ أيقونة
# المستند الافتراضيّة في المستكشف). تُفحَص في L0 (وجود) وL2 (تطابق بايتيّ مع الحزمة).
# قائمة أزواج (مصدر، هدف في resources/win32/) — الأصل الواحد قد يُنسَخ لهدفين.
BRANDING_ASSETS = [
    ("assets/branding/windows/mihrab.ico", "code.ico"),
    ("assets/branding/windows/mihrab.ico", "default.ico"),
    # نافذةُ الوكلاء (Agents): أيقونةُ شريط المهامّ وقائمةُ القفز (‏windowImpl.ts ⇐ resources/win32/sessions.ico،
    # ويشحنها gulpfile.vscode.ts في قائمته الصريحة). الشعارُ نفسُه عمدًا، كأيقونة المحرّر.
    ("assets/branding/windows/mihrab.ico", "sessions.ico"),
    ("assets/branding/windows/mihrab_150x150.png", "code_150x150.png"),
    ("assets/branding/windows/mihrab_70x70.png", "code_70x70.png"),
]

# صورُ معالج التثبيت Inno بأسمائها في code.iss (‏WizardImageFile/WizardSmallImageFile): كبيرةٌ وصغيرة بسبعة
# مقاييس DPI. تشتقّ منها BRANDING_WIN32_TREE وBRANDING_STAGE وBRANDING_INJECT.
BRANDING_INNO = [f"inno-{k}-{s}" for k in ("big", "small") for s in (100, 125, 150, 175, 200, 225, 250)]

# أصولٌ في resources/win32 **لا تُشحن داخل التطبيق** (فلا يقيسها L2 في ‎app/resources/win32‎): صورُ معالج
# التثبيت يقرؤها code.iss من شجرة vscode وقتَ التغليف، والبلاطةُ يعيد gulpfile.vscode.ts تسميتَها
# ‏`<nameShort>.VisualElementsManifest.xml` في جذر الحزمة. (مصدر، هدف في resources/win32/) — يقيسها L2 في
# الشجرة بعد الحقن، والبلاطةَ في الحزمة. ومجموعُها مع BRANDING_ASSETS = كلُّ ما يحقنه الحقنُ في resources/win32.
BRANDING_WIN32_TREE = [
    (f"assets/branding/windows/installer/{n}.bmp", f"{n}.bmp") for n in BRANDING_INNO
] + [
    ("assets/branding/windows/VisualElementsManifest.xml", "VisualElementsManifest.xml"),
]

# أصول SVG لهوية الأسطح غير resources/win32/ (شعار رأس التطبيق + خلفية المحرّر الفارغ).
# (مصدر, مسار الوجهة المنبعيّ داخل src/) — تُحقَن في كتلة INJECT بـcp -f.
BRANDING_SVG_ASSETS = [
    ("assets/branding/workbench/mihrab-appicon.svg", "src/vs/workbench/browser/media/code-icon.svg"),
    ("assets/branding/workbench/mihrab-letterpress-dark.svg", "src/vs/workbench/browser/parts/editor/media/letterpress-dark.svg"),
    ("assets/branding/workbench/mihrab-letterpress-light.svg", "src/vs/workbench/browser/parts/editor/media/letterpress-light.svg"),
    ("assets/branding/workbench/mihrab-letterpress-hcDark.svg", "src/vs/workbench/browser/parts/editor/media/letterpress-hcDark.svg"),
    ("assets/branding/workbench/mihrab-letterpress-hcLight.svg", "src/vs/workbench/browser/parts/editor/media/letterpress-hcLight.svg"),
]

# أصول مساحة sessions التجريبيّة (شعار حوض الأسماك المطموس + أيقونة Open-in + خلفيّة فارغة + شعارُها)،
# وزرُّ الوكلاء في المحرّر. (مصدر, وجهة داخل src/). vscodeLogoPath.ts مسار مطموس مملوء يُبنَى في
# sessions.desktop.main.js؛ وملفّاتُ ‎browser/media‎ يشحنها البناءُ في ‎out/media/‎ مُصغَّرةً (فيقيسها L2 بألوان القوس).
#   • sessions-logo-{dark,light}.svg: شعارُ الوكلاء في تخطيط الجوّال (‏mobileChatShell.css) وفي بطاقة حالة نافذة
#     الوكلاء (‏sessionsPolicyBlocked.css: التحميل، والحظر بالسياسة، وطلب التحديث). في اسمه يصف «dark» لونَ الشعار
#     لا الأرضيّة.
#   • sessions-icon.svg: زرُّ «افتح في الوكلاء» في شريط عنوان المحرّر (‏openInAgents.css، بعرض 16 بكسل ورماديٌّ في
#     السكون): القوسُ المملوء (بديلُ التطوير لزرّ «افتح في المحرّر»؛ الحزمةُ تعرض هناك code-icon.svg): القوسُ
#     الخطّيّ يكاد يختفي بهذا المقاس، ويكرّر أيقونةَ التطبيق في الشريط نفسه.
BRANDING_SESSIONS_ASSETS = [
    ("assets/branding/sessions/mihrab-sessions-icon.svg", "src/vs/sessions/browser/media/vscode-icon.svg"),
    ("assets/branding/sessions/mihrab-vscodeLogoPath.ts", "src/vs/sessions/contrib/aquarium/browser/vscodeLogoPath.ts"),
    ("assets/branding/sessions/mihrab-letterpress-sessions-dark.svg", "src/vs/sessions/contrib/chat/browser/media/letterpress-sessions-dark.svg"),
    ("assets/branding/sessions/mihrab-letterpress-sessions-light.svg", "src/vs/sessions/contrib/chat/browser/media/letterpress-sessions-light.svg"),
    ("assets/branding/sessions/mihrab-sessions-logo-dark.svg", "src/vs/sessions/browser/media/sessions-logo-dark.svg"),
    ("assets/branding/sessions/mihrab-sessions-logo-light.svg", "src/vs/sessions/browser/media/sessions-logo-light.svg"),
    ("assets/branding/sessions/mihrab-sessions-icon.svg", "src/vs/sessions/browser/media/sessions-icon.svg"),
]

# صفحةُ إتمام الدخول التي يفتحها امتدادُ GitHub للمصادقة في المتصفّح (‏authServer.ts يخدم ‎media/‎ كما هي:
# ‏index.html فيها ‎<img src="code-icon.svg">‎، والمتصفّحُ يطلب ‎/favicon.ico‎ لتبويبها من تلقاء نفسه).
# (مصدر, وجهة في شجرة vscode). تُشحن بلا تصغير، فيقيسها L2 بايتيًّا. امتدادُ Microsoft ليس هنا عمدًا:
# صفحتُه قالبٌ مضمَّن في ‎loopbackTemplate.ts‎، و‎media/‎ فيه لا يقرؤها شيء.
BRANDING_AUTH_ASSETS = [
    ("assets/branding/workbench/mihrab-appicon.svg", "extensions/github-authentication/media/code-icon.svg"),
    ("assets/branding/windows/mihrab.ico", "extensions/github-authentication/media/favicon.ico"),
]

# مصدرا code.png (لينكس، 1024) وcode.icns (macOS، بمقاساته الحقيقيّة) — يرسمهما gen_ico.py ويُلتزَمان، فيُنسخان
# في التجهيز. لا يفحص الحقنُ غيابَهما فحصًا قاتلًا، فيحرسهما L0 عبر BRANDING_STAGE، وL2 على الحزمة.
BRANDING_LINUX_SOURCE = "assets/branding/logo/mihrab-mark-color-1024.png"   # ‏resources/linux/code.png
BRANDING_MAC_SOURCE = "assets/branding/logo/mihrab.icns"                     # ‏resources/darwin/code.icns
# كتلُ ‎code.icns‎ (النوع، المقاسُ بالبكسل) — مواصفةُ Apple، مستقلّةً عن المولِّد: ‏icp4 = 16، ‏icp5 = 32،
# ‏ic11 = ‏16@2x، ‏ic12 = ‏32@2x، ‏ic07 = 128، ‏ic08 = 256، ‏ic13 = ‏128@2x، ‏ic09 = 512، ‏ic14 = ‏256@2x،
# ‏ic10 = ‏512@2x. يطابقها ICNS_TYPES في gen_ico.py (الحارس)، ويقرأ L0 الملفَّ الملتزَم بلا Pillow فيطابقه بها.
BRANDING_ICNS_TYPES = (("icp4", 16), ("icp5", 32), ("ic11", 32), ("ic12", 64), ("ic07", 128), ("ic08", 256),
                       ("ic13", 256), ("ic09", 512), ("ic14", 512), ("ic10", 1024))
# أصولٌ لينكسيّة لا تُشحن داخل التطبيق: أيقونةُ RPM يقرؤها gulpfile.vscode.linux.ts من الشجرة وقتَ بناء الحزمة.
# (مصدر، هدف في resources/linux/) — يقيسها L2 في الشجرة بعد الحقن.
BRANDING_LINUX_TREE = [("assets/branding/linux/mihrab.xpm", "rpm/code.xpm")]

# ما يجهّزه build.sh في ‎.upstream/.mihrab-branding/‎: (مصدر ← اسمُه في مجلّد التجهيز). يطابقه L0
# **زوجًا زوجًا** في الاتّجاهين (‏سطورُ cp، وgen_icns إن عاد)، ويشترط أن تقرأ كتلةُ الحقن كلَّ اسم. فلا يمرّ
# مسارٌ خاطئ ولا اسمُ وجهةٍ خاطئ ولا سطرٌ محذوف — وكلُّها يتخطّاها ‎[[ -f ]]‎ بصمت.
BRANDING_STAGE = [
    ("assets/branding/windows/mihrab.ico", "code.ico"),
    ("assets/branding/windows/mihrab_150x150.png", "code_150x150.png"),
    ("assets/branding/windows/mihrab_70x70.png", "code_70x70.png"),
    (BRANDING_LINUX_SOURCE, "code.png"),
    (BRANDING_MAC_SOURCE, "code.icns"),
    ("assets/branding/linux/mihrab.xpm", "code.xpm"),
    ("assets/branding/workbench/mihrab-appicon.svg", "code-icon.svg"),
] + [
    (f"assets/branding/windows/installer/{n}.bmp", f"{n}.bmp") for n in BRANDING_INNO
] + [
    ("assets/branding/windows/VisualElementsManifest.xml", "VisualElementsManifest.xml"),
] + [
    (f"assets/branding/workbench/mihrab-letterpress-{v}.svg", f"letterpress-{v}.svg")
    for v in ("dark", "light", "hcDark", "hcLight")
] + [
    ("assets/branding/sessions/mihrab-sessions-icon.svg", "vscode-icon.svg"),
    ("assets/branding/sessions/mihrab-vscodeLogoPath.ts", "vscodeLogoPath.ts"),
] + [
    (f"assets/branding/sessions/mihrab-letterpress-sessions-{v}.svg", f"letterpress-sessions-{v}.svg")
    for v in ("dark", "light")
] + [
    (f"assets/branding/sessions/mihrab-sessions-logo-{v}.svg", f"sessions-logo-{v}.svg")
    for v in ("dark", "light")
]

# كتلةُ حقن الهويّة في build/patch_bundle_extensions.py **سطرًا سطرًا**: (الاسمُ في مجلّد التجهيز،
# الوجهةُ في شجرة vscode، قاتل؟). يطابقها L0 في الاتّجاهين بأسطر cp كاملة (بعد توسيع الحلقات):
#   • قاتل: الاسمُ في قائمة فحصٍ قاتلة (‏`for _x in …` يليها `[ -f … ] || { …; exit 1; }`) — غيابُه
#     يُفشِل البناء لا يُشحن مكانَه أصلُ VSCodium؛
#   • غيرُ قاتل: سطرُ cp تحت ‎`if [ -f ../.mihrab-branding/<الاسم نفسه> ]`‎ مباشرةً (سقوطٌ رشيق مقصود،
#     واسمُ الشرط هو اسمُ ما يُنسخ، فلا يتخطّاه خطأٌ إملائيّ بصمت). ويحرسه L2 على الحزمة.
# وتشتقّ منه جداولُ الوجهات أعلاه (‏L0 يشترط اتّساقها)، وأسماؤه = أسماءُ BRANDING_STAGE.
BRANDING_INJECT = [
    ("code.ico", "resources/win32/code.ico", True),
    ("code.ico", "resources/win32/default.ico", True),
    ("code.ico", "resources/win32/sessions.ico", True),
    ("code_150x150.png", "resources/win32/code_150x150.png", True),
    ("code_70x70.png", "resources/win32/code_70x70.png", True),
    ("code.png", "resources/linux/code.png", False),
    ("code.icns", "resources/darwin/code.icns", False),
    ("code.xpm", "resources/linux/rpm/code.xpm", True),
    ("code-icon.svg", "src/vs/workbench/browser/media/code-icon.svg", True),
] + [
    (f"{n}.bmp", f"resources/win32/{n}.bmp", True) for n in BRANDING_INNO
] + [
    ("VisualElementsManifest.xml", "resources/win32/VisualElementsManifest.xml", True),
] + [
    (f"letterpress-{v}.svg", f"src/vs/workbench/browser/parts/editor/media/letterpress-{v}.svg", True)
    for v in ("dark", "light", "hcDark", "hcLight")
] + [
    ("vscode-icon.svg", "src/vs/sessions/browser/media/vscode-icon.svg", True),
    ("vscodeLogoPath.ts", "src/vs/sessions/contrib/aquarium/browser/vscodeLogoPath.ts", True),
] + [
    (f"letterpress-sessions-{v}.svg", f"src/vs/sessions/contrib/chat/browser/media/letterpress-sessions-{v}.svg", True)
    for v in ("dark", "light")
] + [
    (f"sessions-logo-{v}.svg", f"src/vs/sessions/browser/media/sessions-logo-{v}.svg", True) for v in ("dark", "light")
] + [
    ("vscode-icon.svg", "src/vs/sessions/browser/media/sessions-icon.svg", True),
    ("code-icon.svg", "extensions/github-authentication/media/code-icon.svg", True),
    ("code.ico", "extensions/github-authentication/media/favicon.ico", True),
]

# ── أصولٌ يولّدها assets/branding/gen_ico.py ويقيس L0 بنيتَها والحارسُ tests/brand/check_icons.py
#    بكسلاتِها. **مصادرُ لا وجهات**: ما لم يُوصَل منها بالبناء بعدُ مسرودٌ في README (لا عمودَ وجهةٍ
#    لا يقرؤه فحص). ──
# صور معالج التثبيت Inno بمقاييس DPI السبعة التي يسردها build/win32/code.iss، ومقاساتُها بالبكسل
# منسوخةٌ من أصول المنبع (Inno يمطّ ما عداها فيُضبِّبها). ويطابقها INNO_BIG/INNO_SMALL في gen_ico.py.
BRANDING_INSTALLER_SCALES = (100, 125, 150, 175, 200, 225, 250)
BRANDING_INSTALLER_SIZES = {
    "big": {100: (164, 314), 125: (192, 386), 150: (246, 459), 175: (273, 556),
            200: (328, 604), 225: (355, 700), 250: (410, 797)},
    "small": {100: (55, 55), 125: (64, 68), 150: (83, 80), 175: (92, 97),
              200: (110, 106), 225: (119, 123), 250: (138, 140)},
}
BRANDING_INSTALLER_FILES = [
    f"assets/branding/windows/installer/inno-{kind}-{scale}.bmp"
    for kind in ("big", "small") for scale in BRANDING_INSTALLER_SCALES
]
# أيقونات أنواع الملفّات (الأسماءُ مفاتيحُ في code.iss وInfo.plist فلا تُغيَّر): ‎.png‎ لكلّ نوع، و‎.ico‎
# لما له اقترانٌ في ويندوز. يطابق FILETYPES وMAC_ONLY في gen_ico.py (يحرسه check_icons).
BRANDING_FILETYPES = (
    "bat", "bower", "c", "config", "cpp", "csharp", "css", "default", "go", "html",
    "jade", "java", "javascript", "json", "less", "markdown", "php", "powershell",
    "python", "react", "ruby", "sass", "shell", "sql", "typescript", "vue", "xml", "yaml",
    "clojure", "cmake", "coffee", "csv", "dart", "diff", "docker", "dot", "fsharp", "groovy",
    "handlebars", "ipynb", "log", "lua", "makefile", "objc", "ocaml", "perl", "r", "rst",
    "rust", "svg", "swift", "tex", "toml", "txt", "vb",
)
BRANDING_FILETYPES_MAC_ONLY = ("bat", "ipynb", "swift")
# إطاراتُ كلّ ‎.ico‎ (أيقونة التطبيق وأيقونات الأنواع): يطابق SIZES في gen_ico.py.
BRANDING_ICO_SIZES = (16, 24, 32, 48, 64, 128, 256)
# أصولٌ نقطيّةٌ مربّعة ومقاسُها بالبكسل (يقيسه L0 من ترويسة PNG بلا Pillow).
BRANDING_PNG_SIZES = {
    "assets/branding/logo/mihrab-mark-color-256.png": 256,
    "assets/branding/logo/mihrab-mark-color-1024.png": 1024,
    "assets/branding/logo/mihrab-mark-dark-256.png": 256,
    "assets/branding/windows/mihrab_150x150.png": 150,
    "assets/branding/windows/mihrab_70x70.png": 70,
    "assets/branding/web/mihrab-pwa-192.png": 192,
    "assets/branding/web/mihrab-pwa-512.png": 512,
}
BRANDING_LINUX_FILES = ["assets/branding/linux/mihrab.svg", "assets/branding/linux/mihrab.xpm"]
# أيقوناتُ الويب: (اسمُها، مصدرُها) — في جذر مضيف الويب الثابت (‏vscode-web) وفي ‎resources/server/‎ لخادم
# الويب (‏vscode-reh-web-*). يطابقها جدولُ ICONS في build/patch_web_host.py (يقرؤها من assets/branding مباشرةً
# بلا تجهيز، ويكتبها في الشجرتين ويقارنها بها بايتيًّا)؛ L0 يقيس المقاسَ والبنية.
BRANDING_WEB_ICONS = [
    ("favicon.ico", "assets/branding/windows/mihrab.ico"),
    ("code-192.png", "assets/branding/web/mihrab-pwa-192.png"),
    ("code-512.png", "assets/branding/web/mihrab-pwa-512.png"),
]
# مراجعُ لا يُشحن منها شيء (الموقع والوثائق، ومصدرُ هندسة المولِّد)، وملفّا المجلّد نفسِه. كلُّ ملفٍّ
# آخر في assets/branding يجب أن يظهر في جدولٍ يحرسه (يفحصه L0: لا أصلَ بلا حارس).
BRANDING_REFERENCE_FILES = [
    "assets/branding/README.md",
    "assets/branding/gen_ico.py",
    "assets/branding/logo/mihrab-mark-color.svg",
    "assets/branding/logo/mihrab-mark-dark.svg",
    "assets/branding/logo/mihrab-mark-mono.svg",
    "assets/branding/logo/mihrab-lockup.svg",
]


# ملفّاتُ **مرجعٍ** لا ترقيع: لا نمسّها، لكنّ فحوصًا تشتقّ منها توقّعاتِها بدل كتابتها
# بالحدس. تُنسَخ إلى اللقطة مع ملفّات الرُقَع لأنّ `.upstream/` مُتجاهَلٌ في git، وبلا
# نسخةٍ مُلتزَمةٍ يصير الفحصُ المشتقّ معطَّلًا في CI صامتًا.
#   • strings.ts: جدولُ المحارف الملتبِسة (`_common`) ⇐ يشتقّ منه AR-04 قائمةَ الإعفاء.
#   • wordHelper.ts: `USUAL_WORD_SEPARATORS` ⇐ يشتقّ منه IN-01 **بادئةَ** قيمتنا. وقيمةُ
#     `editor.wordSeparators` سُلَّميّةٌ من نوع string: تجاوزُها **يستبدل** الافتراضَ ولا
#     يضيف إليه، فنحن مضطرّون إلى نسخ ثابتٍ منبعيٍّ إلى ملفّنا. ولولا هذا المرجعُ لانحرفت
#     النسخةُ صامتةً لو زاد المنبعُ محرفًا — وهو الصنفُ نفسُه الذي يحرسه strings.ts.
#     ولم يُضَف `cursorWordOperations.ts` ولا `wordCharacterClassifier.ts`: لا فحصَ يشتقّ
#     منهما توقُّعًا، وانجرافُ **الخوارزميّة** يمسكه القياسُ الحيّ (`word_boundaries.live.mjs`)
#     لا مقارنةُ نصّ. ملفُّ مرجعٍ بلا مشتقٍّ منه وزنٌ يُحمَل بلا حراسةٍ تُكتسَب.
#   • webview/pre/index.html: مستضيفُ **كلِّ** لوحات الـwebview، وترويسةُ CSP فيه تحمل
#     `script-src 'sha256-…'` لبرنامجها المضمَّن الوحيد. البصمةُ **مصونةٌ يدويًّا** — ظهرت
#     مرّةً واحدةً في الشجرة كلِّها، ولا خطوةَ بناءٍ تعيد حسابها. فتعديلُ بايتٍ واحدٍ في جسم
#     البرنامج يُبطلها، فيحجب المتصفّحُ البرنامجَ كلَّه وتنطفئ **كلُّ** اللوحات — بلا خطأٍ في
#     الطرفيّة ولا لوحٍ فارغٍ مُعلَّل. كمينٌ صامتٌ يستحقّ حارسًا قبل أن تُكتَب رقعتُه، لا بعدها.
#     ويشتقّ منه `check_webview_csp` توقُّعَه: البصمةُ تُحسَب على الجسم **بعد تسوية الأسطر
#     إلى LF** (‏CRLF يعطي بصمةً أخرى — قِيس الطرفان).
REFERENCE_FILES = [
    "src/vs/base/common/strings.ts",
    "src/vs/editor/common/core/wordHelper.ts",
    "src/vs/workbench/contrib/webview/browser/pre/index.html",
]

# ‏**عقودُ المنبع التي تعتمد عليها ورقةُ الزجاج** (patches/mihrab-glass.css) ولا يرقّعها مرقِّع: أسماءُ
# أصنافٍ ومتغيّراتٍ ومفاتيحِ ألوانٍ وخوارزميّةُ اشتقاق صنف السمة. إن أعاد المنبعُ تسميةَ واحدٍ منها صارت
# الورقةُ خاملةً بصمت — كلُّ طبقةٍ خضراء والنافذةُ بلا زجاج (مراجعةُ الاختبارات). فيقيسها L1 على المنبع النظيف
# (أو اللقطة) كما يقيس مراسيَ الرُّقَع: (الملفّ، النصُّ الحرفيّ، ما يعتمد عليه).
UPSTREAM_CONTRACTS = [
    ("src/vs/workbench/contrib/modernUI/electron-browser/frostedGlass.contribution.ts",
     "const FROSTED_GLASS_CLASS = 'modern-ui-frosted-glass';", "صنفُ البوّابة على كلّ محدّد"),
    ("src/vs/workbench/contrib/modernUI/electron-browser/frostedGlass.contribution.ts",
     "const FROSTED_GLASS_OPACITY_PROPERTY = '--modern-ui-glass-opacity';", "كثافةُ البطاقات تتبع إعدادَ المنبع"),
    ("src/vs/workbench/browser/layout.ts", "FLOATING_PANELS = 'floating-panels',", "صنفُ البطاقات العائمة"),
    ("src/vs/workbench/browser/parts/editor/editor.ts",
     "export const CONNECTED_EDITOR_TABS_CLASS = 'modern-ui-connected-editor-tabs';", "استثناءُ التبويب المتّصل"),
    ("src/vs/workbench/common/theme.ts", "registerColor('modernUI.shellBackground'", "لونُ القشرة"),
    ("src/vs/workbench/common/theme.ts", "registerColor('modernUI.inactiveShellBackground'", "لونُ القشرة غيرِ النشطة"),
    ("src/vs/workbench/common/theme.ts", "registerColor('modernActivityBar.background'", "زجاجُ شريط الأنشطة"),
    ("src/vs/workbench/services/themes/common/colorThemeData.ts", "str = str.replace(/[^_a-zA-Z0-9-]/g, '-');",
     "اشتقاقُ صنف السمة (_glass_theme_classes)"),
    ("src/vs/workbench/services/themes/common/colorThemeData.ts", "let str = `${extensionId}-${path}`;",
     "صيغةُ صنف السمة: المعرِّفُ ثمّ المسار"),
    ("src/vs/workbench/services/themes/common/colorThemeData.ts", "path = path.substr(2);",
     "حذفُ ‎./‎ من مسار السمة"),
    ("src/vs/workbench/services/themes/common/colorThemeData.ts", "str = '_' + str;",
     "بادئةُ ‎_‎ لصنفٍ يبدأ برقم"),
    ("src/vs/workbench/contrib/modernUI/electron-browser/frostedGlass.contribution.ts",
     "!this.accessibilityService.isTransparencyReduced()", "البوّابةُ تنطفئ مع workbench.reduceTransparency"),
    ("src/vs/workbench/browser/parts/editor/multiEditorTabsControl.ts", "$('.tab-fill'", "حبّاتُ التبويبات"),
    ("src/vs/base/browser/ui/list/listWidget.ts", "classList.contains('monaco-tree-sticky-container')", "الرأسُ اللاصق"),
    ("src/vs/workbench/contrib/modernUI/browser/media/connectedEditorTabs.css",
     "--modern-ui-connected-tab-active-background: var(--modern-ui-editor-tab-custom-active-background,",
     "التبويبُ المتّصلُ يقرأ متغيّرَ custom"),
    ("src/vs/workbench/contrib/modernUI/browser/media/connectedEditorTabs.css",
     "--modern-ui-connected-tab-active-background: var(--modern-ui-editor-tab-custom-unfocused-active-background,",
     "التبويبُ المتّصلُ في المجموعة غير النشطة"),
    ("src/vs/workbench/services/themes/browser/modernTabColorCustomizations.ts",
     "addColorVariable(collector, '--modern-ui-editor-tab-inactive-foreground', resolveLegacyTabColor(theme, TAB_INACTIVE_FOREGROUND,",
     "نصُّ الحبّة غيرِ النشطة من tab.inactiveForeground"),
    ("src/vs/workbench/browser/media/part.css", ".monaco-workbench .part > .content > .monaco-progress-container,",
     "شريطُ التقدّم مطلقٌ إلى البطاقة"),
    # ── فجوةُ البطاقات تتبع السمة (القسم 2ب، build/patch_floating_gap.py) — افتراضاتُها في المنبع (مراجعةُ الشيفرة).
    # (١) خدمةُ السمة تضع أصنافَ السمة على الحاوية الرئيسة **قبل** أن تُعلن التبديل: فدالّتا الهامش تقرآن
    #     صنفَ السمة الجديدة في أيّ مستمع. الكتلةُ كاملةً لأنّ **الترتيب** هو العقد؛ وانكسارُها لتغيّرٍ بينهما
    #     يعني «أعِد التحقّق من الترتيب» لا «انكسر الترتيب».
    ("src/vs/workbench/services/themes/browser/workbenchThemeService.ts",
     "this.container = layoutService.mainContainer;", "أصنافُ السمة على الحاوية التي تقرؤها دالّتا الهامش"),
    ("src/vs/workbench/services/themes/browser/workbenchThemeService.ts",
     "\t\tthis.container.classList.add(...newTheme.classNames);\n\n\t\tthis.currentColorTheme.clearCaches();\n"
     "\t\tthis.currentColorTheme = newTheme;\n\t\tif (!this.colorThemingParticipantChangeListener) {\n"
     "\t\t\tthis.colorThemingParticipantChangeListener = themingRegistry.onThemingParticipantAdded(_ => "
     "this.updateDynamicCSSRules(this.currentColorTheme));\n\t\t}\n\n\t\tthis.colorThemeWatcher.update(newTheme);\n\n"
     "\t\tthis.sendTelemetry(newTheme.id, newTheme.extensionData, 'color');\n\n\t\tif (silent) {\n"
     "\t\t\treturn Promise.resolve(null);\n\t\t}\n\n\t\tthis.onColorThemeChange.fire(this.currentColorTheme);",
     "أصنافُ السمة توضع قبل onDidColorThemeChange"),
    # (٢) خبيئةُ الشبكة مفتاحُها الحجمُ **والموضع**: إعادةُ الرسم عند تبديل السمة تُسقطها بإزاحةٍ ببكسلٍ بالأحجام
    #     نفسها. لو صار المفتاحُ الحجمَ وحده لتوقّفت الإزاحةُ عن العمل صامتةً (والتعليقُ في layout.ts يشرح ولا يحرس).
    ("src/vs/base/browser/ui/grid/gridview.ts",
     "if (this.cachedWidth === width && this.cachedHeight === height && this.cachedTop === top && this.cachedLeft === left) {",
     "خبيئةُ الشبكة تشمل الموضع (إعادةُ الرسم بالإزاحة)"),
]
REFERENCE_FILES += sorted({rel for rel, _n, _w in UPSTREAM_CONTRACTS} - set(REFERENCE_FILES))

# الملفُّ الذي يفحصه حارسُ بصمةِ CSP (‏L1) — مُسمًّى مرّةً ليقرأه الحارسُ والوثائقُ معًا.
WEBVIEW_HOST_HTML = "src/vs/workbench/contrib/webview/browser/pre/index.html"


def root_target_files(build_dir, patcher):
    """يستورد مرقِّعَ جذرٍ ويعيد قائمة الملفّات النسبيّة التي يمسّها (من FILES).

    build_dir: مسار مجلّد build/ (حيث المرقِّع). يعيد قائمة relpaths (بأسلوب src/vs/...).
    """
    import importlib.util
    import os

    attr = ROOT_PATCHER_FILES_ATTR.get(patcher, "FILES")
    path = os.path.join(build_dir, patcher)
    spec = importlib.util.spec_from_file_location(
        "_mihrab_" + patcher.replace(".", "_"), path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # شكلان مقبولان لـ`FILES`: ثلاثيّاتُ (مسار، وسم، تعديلات) كما في مرقِّعات
    # الجذر ذاتِ الجداول، **أو** مساراتٌ مجرّدةٌ لمرقِّعٍ يعرف ملفَّه ولا يجدول
    # تعديلاتِه. وفرضُ الشكل الأوّل كان يعني أنّ الثاني لا يُسجَّل أصلًا — وهو
    # كيف بقي `patch_welcome_web_entries.py` خارجَ L1 حتّى كسر بناءَ ويندوز [PM-01].
    out = []
    for item in getattr(mod, attr):
        out.append(item if isinstance(item, str) else item[0])
    return out


def core_diff_files(root_dir, diff_relpath, existing_only=False):
    """الملفّاتُ التي يمسّها diff موحَّد (من أسطر `+++ b/...`) — لا تُسرَد يدويًّا.

    existing_only=True يستثني الملفّاتِ التي **يُنشئها** الـdiff (`--- /dev/null`): لا نسخةَ
    نظيفةَ لها في المنبع بحكم التعريف، فطلبُها يُسقِط الفحصَ تخطّيًا كاذبًا.
    """
    import os

    files = []
    path = os.path.join(root_dir, diff_relpath.replace("/", os.sep))
    prev = ""
    with open(path, "r", encoding="utf-8", newline="") as f:
        for line in f:
            if line.startswith("+++ b/"):
                rel = line[6:].strip()
                is_new = prev.startswith("--- /dev/null")
                if rel != "/dev/null" and rel not in files and not (existing_only and is_new):
                    files.append(rel)
            prev = line
    return files
