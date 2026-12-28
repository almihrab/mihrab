# -*- coding: utf-8 -*-
"""مانيفست رُقَع محراب (الطبقة الثالثة) — مصدر الحقيقة الذي يقيس عليه L0 وL1.

**`APPLY_STEPS` هو الجدولُ الوحيد** لما يُطبَّق على مصدر المنبع (VSCode داخل VSCodium) وبأيّ ترتيب:
المرقِّعاتُ وأهدافُها، ورُقَعُ المنبع، وأصولُ القشرة. ينفّذه `patches/apply.py` في البناء (كتلةُ الحقن تستدعيه)
وفي التشغيل الحيّ، ويقرؤه L1 (‏`tests/apply/check_anchors.py`) بمساراته وترتيبه ثمّ يشغّله كاملًا بوضع `check`.
و`PATCHERS` و`CORE_DIFFS` مشتقّان منه لقرّاء L0.

أوضاعُ `PATCHERS` المشتقّة:
  - "file": يُستدعى `python <patcher> <target.ts>` — target واحد.
  - "root": يُستدعى `python <patcher> .` — يشتقّ ملفّاته من قائمة FILES داخله.

وجداولُ أصول الهويّة (‏`BRANDING_*`) ليست هنا: أصولٌ تُنسَخ لا شيفرةٌ تُرقَّع، فمكانُها
`assets/branding/manifest.py` بجانب ما تصفه. ويحمّل الاثنين كلُّ قارئٍ عبر `build/lib/manifests.py`.
"""

# ── خطّةُ التطبيق: **الجدولُ الوحيد** لما يُطبَّق على مصدر المنبع وبأيّ ترتيب ─────────────────
# ينفّذه `patches/apply.py` خطوةً خطوة، ويطبع `apply.py --dry-run` الخطّةَ كما ستجري. وكلُّ خطوة:
#   ("patcher", <مسار المرقِّع من جذر المستودع>, <وسيطُه>)  ⇐ `python <المرقِّع> <الوسيط>` من جذر شجرة vscode.
#        الوسيطُ ملفٌّ نسبيّ («مرقِّعُ ملفّ»)، أو "." («مرقِّعُ جذر» يشتقّ ملفّاتِه من FILES داخله).
#   ("diff", <مسار الرقعة>, None)  ⇐ رقعةُ منبعٍ (diff موحَّد): `git apply`؛ فإن رُدّ وكانت مطبَّقةً سلفًا
#        (‏`--check --reverse`) ففشلٌ في build وتخطٍّ مُعلَنٌ باسمها في dev، وإلّا `--3way` احتياطًا.
#   ("shell", <اسمُ خطوةٍ في apply.py>, None)  ⇐ أصولُ القشرة، ودالّتُها في المنفِّذ باسمها.
# **الترتيبُ ملزِم**: خطوةٌ تستعمل ما أدرجته سابقتُها تأتي بعدها (‏PATCHER_PREREQUISITES يقيسه L0). ولا
# تخطّيَ صامتًا لشيء: ملفٌّ مفقودٌ في الخطّة يوقف التطبيقَ قبل أن يمسّ الشجرة.
# ومنه يُشتقّ `PATCHERS` و`CORE_DIFFS` أدناه — فلا نسخةَ ثانيةً من الأسماء تنجرف عنه.
APPLY_STEPS = [
    ("patcher", "build/patch_main_locale.py", "src/mainImpl.ts"),
    # الأوراقُ الثلاث (‏CSS_PATCH · IDENTITY_CSS · GLASS_CSS) تُنسَخ إلى media/، والخطُّ العربيُّ (‏ARABIC_FONT)
    # يُقدَّم إليها `@font-face` بمصدر data:. **قبل** `patch_workbench_rtl`: هو يحقن استيرادَ الأوراق، فغيابُها
    # يُسقِط esbuild بعد دقائق. والمرقِّعُ يحقن **الاستيرادَ** وحدَه، لا يَنسخ الأوراق.
    ("shell", "shell_assets", None),
    ("patcher", "build/patch_workbench_rtl.py", "src/vs/workbench/browser/workbench.ts"),
    # نافذةُ الوكلاء حزمةٌ مستقلّةٌ لا تستورد workbench.ts أعلاه: يُحقَن فيها استيرادُ ورقة الهويّة وحدَها
    # [VA-05 · BR-07]. بعد `shell_assets`: الاستيرادُ يشير إلى نسخة media/ التي ينسخها.
    ("patcher", "build/patch_sessions_identity.py", "src/vs/sessions/browser/workbench.ts"),
    ("patcher", "build/patch_menubar_rtl.py", "src/vs/base/browser/ui/menu/menubar.ts"),
    ("patcher", "build/patch_menu_rtl.py", "src/vs/base/browser/ui/menu/menu.ts"),
    ("patcher", "build/patch_gridview_marker.py", "src/vs/base/browser/ui/grid/gridview.ts"),
    # ‏[DR-08] xterm المكتبيّ يُحزَم في node_modules.asar، فيُرقَّع في شجرة vscode قبل التحزيم (بعد npm ci).
    # وهو من مرقِّعات المخرَج أيضًا (‏L3_BUILD_PATCHERS) فلا يقيسه L1: لا `node_modules` في المنبع النظيف.
    ("patcher", "build/patch_xterm_bidi.py", "."),
    ("patcher", "build/patch_splitview_rtl.py", "src/vs/base/browser/ui/splitview/splitview.ts"),
    ("patcher", "build/patch_sash_rtl.py", "src/vs/base/browser/ui/sash/sash.ts"),
    ("patcher", "build/patch_tabsdrop_rtl.py", "src/vs/workbench/browser/parts/editor/multiEditorTabsControl.ts"),
    # أسهمُ منتقي الأيقونات تتبع اتّجاهَ شبكته [RTL-4]: في القشرة اليمينيّة ‏→ للسابق و← للتالي (الشبكةُ: القسم 49).
    ("patcher", "build/patch_icon_select_rtl_keys.py", "src/vs/workbench/services/userDataProfile/browser/iconSelectBox.ts"),
    # وتباعدُها منطقيّ [RTL-5]: ‏layout() يوزّع العرضَ الزائد بـmarginInlineEnd وpaddingInline* لا Right/Left.
    ("patcher", "build/patch_icon_select_rtl_layout.py", "src/vs/base/browser/ui/icons/iconSelectBox.ts"),
    # ── رُقَعُ **المنبع** (diff موحَّد لا مرقِّع بايثون): تعديلاتٌ مصوغةٌ للرفع إلى صاحب الشيفرة (microsoft/vscode
    # أو VSCodium/vscodium) ومحفوظةٌ هنا حتّى تُدمَج. لا مراسيَ لها تُفحَص فرديًّا: الفحصُ أن تُطبَّق نظيفةً على
    # شجرة VSCodium، وعلى VS Code النقيّ إن كانت لـmicrosoft/vscode (‏DIFF_PROPOSED_TO أدناه، L1) — وهو أقوى من مرساة.
    # ‏010 ⇐ المقترح م-٢ (خيار editor.textDirection). وُلِّد من شوكةٍ نظيفة على العقدة نفسها؛ لا يُحرَّر
    # يدويًّا بل يُعاد توليده منها.
    ("diff", "patches/core/010-editor-text-direction.patch", None),
    # ‏020 ⇐ المقترح م-١٥/ب (حدُّ الكلمة بعد أداة التعريف في المطابقة الضبابيّة). أثرُه مقيسٌ في
    # tests/dx/completion_rank.mjs — قبلَه وبعدَه.
    ("diff", "patches/core/020-nonlatin-word-start.patch", None),
    # صناديقُ الإدخال البسيطة (رسالةُ الالتزام · وحدةُ التصحيح · شرطُ نقطة التوقّف · المحادثة):
    # `getSimpleEditorOptions` يقرأ ستّةَ مفاتيحَ من الإعدادات ولا يقرأ `textDirection` ولا
    # `fontLigatures` — فكلُّ صندوقِ كتابةٍ في المنضدة فقرةٌ LTR بأحرفٍ مفكَّكة. وموضعُ الإصلاح
    # اختير هنا لا في `scmInput.ts` وحدَه: أحدَ عشرَ مستهلكًا يعبرون منه دفعةً واحدة.
    ("diff", "patches/core/030-simple-editor-rtl-input.patch", None),
    # شجرةُ التنقيح تُحجَّم نصفَ تحجيم [DG-01]: ارتفاعُ الصفّ يتبع
    # `workbench.sideBar.experimental.fontSize` (‏`VariablesDelegate.getHeight` ⇐ `FONT.sidebarSize22`)
    # والحبرُ داخلَه مثبَّتٌ ‎13px‎ في الورقة. فمن كبّر خطَّ شريطه الجانبيّ كبُر صفُّه وبقي حرفُه —
    # وهو السطحُ الوحيدُ في الشريط الذي لا يجيب المفتاحَ الموضوعَ لتحجيمه. والرقعةُ **لا تُنشئ
    # مفتاحًا**: تربط الورقةَ بالمتغيّر الذي يضعه `sidebarPart.ts` سلفًا ويستهلكه بقيّةُ التنقيح.
    ("diff", "patches/core/031-debug-tree-font-size.patch", None),
    # صندوقُ الالتزام يلتقط الاتّجاهَ والأشكالَ السياقيّةَ وارتفاعَ السطر **عند الإنشاء ولا
    # يتجدّد** [SC-01 · م-١٧]: المفاتيحُ الثلاثةُ ليست في مُرشِّح تغيّر الإعدادات، ومفتاحان
    # منها ليسا في حمولة `getEditorOptions()` أصلًا — فالمرشِّحُ وحدَه إصلاحٌ فارغٌ لاثنين من
    # ثلاثة. والصندوقُ يعمّر عمرَ الجلسة (‏`RowCache` يُعيد الصفوفَ إلى مخبأ)، فمن غيّر ثمّ
    # أظهر مستودعًا ثانيًا رأى **صندوقَين يختلفان في الاتّجاه** — خللٌ لا تأخير.
    ("diff", "patches/core/032-scm-input-live-options.patch", None),
    # بندُ هروبِ إبراز يونيكود يعدّ **أيَّ** محرف ASCII خلطَ كتابتَين [AR-05 · م-١٣/ب]:
    # تعليقُ المنبع نفسُه يقول «لا تخلط الغريبَ بـASCII» — والمقصودُ خلطُ **كتابتَين**، لا
    # وجودُ غِراءِ معرّفات. فالشَرطةُ السفليّةُ في `حقل_اسم` كانت تُسقِط الإعفاءَ فتُصنَّد كلُّ
    # ألفٍ وهاءٍ في المعرّفات العربيّة. والقياسُ على بلاغِ مستخدمٍ حقيقيّ
    # (‏مفردات.yaml): ‎622‎ إبرازًا مرسومًا ⇐ ‎0‎، و‎1567‎ في كلّ ملفّات yaml ⇐ ‎7‎. **وصفرُ
    # حمايةٍ تسقط**: الكلمةُ التي تخلط كتابتَين حقًّا فيها حرفُ ASCII فتبقى مُشخَّصة.
    # والبديلُ المرفوض — رفعُ `allowedCharacters` إلى الجذر — كان يُسقِط الفحصَ الثلاثيَّ
    # كلَّه لتلك النقاط في كلّ لغة، ويمنعه توكيدٌ قائمٌ في AR-04.
    ("diff", "patches/core/033-unicode-word-script-mixing.patch", None),
    # الطرفيّةُ حيث لا طرفيّة [WEB-05]: بناؤنا الثابت بلا خادم ⇒ `processSupported` كاذب،
    # وكلُّ أوامر الطرفيّة مُقيَّدةٌ به سلفًا. لكنّ **وصفَ العرض** غيرُ مقيَّد، ومنه يشتقّ
    # `viewsService` لسانَ اللوحة وأمرَ الفتح (‏Ctrl+Backquote) وبندَ قائمة العرض — ثلاثةُ
    # مداخلَ من إغفالٍ واحد. والرابعُ قاعدةُ Ctrl+Shift+C في `terminal.web.contribution.ts`:
    # تُسجَّل على سجلّ الاختصارات مباشرةً فتتخطّى `precondition` الذي يحرس الأمرَ في كلّ
    # مكانٍ آخر. والخامسُ بندُ «طرفيّة جديدة» في قائمة الطرفيّة — إخوتُه الأربعةُ في الكتلة
    # نفسِها يحملون الشرطَ وهو وحدَه لا يحمله. والوعدُ الذي لا خلفيّةَ له أسوأُ من غياب
    # الميزة: لوحٌ يُفتَح ولا يُنتج شيئًا يُقرأ عطبًا في جهاز المستخدم لا حدًّا في المنتَج.
    # ‏[T343] وشرطُ الوصف «سطحُ مكتبٍ أو خادمٌ متّصل أو ملفُّ طرفيّةٍ من إضافة» لا `processSupported`: ذاك تضبطه TerminalService في مُنشئها، فيظهر العرضُ
    # المستعادُ ويطلبها قبل أن تكتمل، فيفيض المكدّسُ ولا تعود الطرفيّةُ بعد إعادة التشغيل أو التحميل.
    ("diff", "patches/core/034-terminal-unavailable-in-web.patch", None),
    # ‏**اتّجاهُ حقول الإدخال يتبع محتواها، وافتراضُه اتّجاهُ التطبيق.** الطبقةُ الثانية لا تكفي:
    # ‏`unicode-bidi: plaintext` يضبط **تصييرَ** النصّ ولا يمسّ `direction` العنصر، وذاك ما يقرّر
    # **جهةَ الفيض** — وفيضُ اليسار في صندوقٍ يساريٍّ لا يُمرَّر أصلًا، فاستعلامٌ عربيٌّ طويل يخرج
    # من الصندوق ولا يلاحقه المؤشّر (مقيس: `scrollWidth = clientWidth`). وقلبُ الاتّجاه بالـCSS
    # يقلب العطبَ إلى اللاتينيّ ولا يزيله. و`dir="auto"` وحدَه لا يكفي كذلك: ارتدادُه المنصوصُ
    # عليه في HTML هو **اليسار** حين لا يجد محرفًا قويًّا، فحقلٌ فارغٌ أو `123` أو `-->` يصير
    # يساريًّا في تطبيقٍ عربيّ. فالرقعةُ تحسب أوّلَ محرفٍ قويٍّ بنفسها وترتدّ إلى اتّجاه المستند.
    ("diff", "patches/core/035-inputbox-content-direction.patch", None),
    # عنوانُ نصّ الملاحظات كان حرفيًّا في `releaseNotesEditor.ts`، فلا يبلغه مفتاحٌ في
    # الهويّة: بلا الرقعة يقرأ مستخدمُ محرابٍ ملاحظاتِ إصدارِ VS Code — إنجليزيّةً،
    # ويساريّةً، وتصف بناءً غيرَ الذي بين يديه ولا تذكر تعديلَ محرابٍ واحدًا. وتُورِث
    # الرقعةُ مستندَ العرضِ اتّجاهَ القشرة: الـwebview مستندٌ مستقلٌّ لا يرث شيئًا.
    ("diff", "patches/core/036-release-notes-source.patch", None),
    # ‏037 ⇐ المقترح م-٤٦: أزرارُ النافذة التي يرسمها المحرّر (الافتراضُ عندنا منذ WCO-01) بلا إطارٍ عند المرور في
    # التباين العالي — مرورُها خلفيّةٌ ‎10%‎ لا تكاد تُرى، وأشرطةُ الأدوات كلُّها تُرسَم بإطارٍ منقَّط. فالإطارُ نفسُه بلون
    # ‏`toolbar.hoverOutline`: غيرُ معرَّفٍ في السمات العاديّة فيبطل التصريحُ ولا يُرسَم إلّا في التباين العالي.
    ("diff", "patches/core/037-window-controls-hover-outline.patch", None),
    # ‏038 ⇐ شروطُ أمان المحدِّث [UPD-02a]، على شيفرةٍ **كتبتها رُقَعُ VSCodium** (المحدِّث: 11 و12) فلا تُقاس على النقيّ.
    # التغذيةُ على الموقع والمثبِّتُ على إصدارات GitHub، والمحدِّثُ كان يأخذ من التغذية ما يُشغَّل: ينزّل أيَّ `url`،
    # ويتخطّى البصمةَ إن غابت، ويبني مسارَ الملفّ من `version` (فيشغّل ملفًّا موجودًا خارج مجلّد التخزين بلا تنزيل)،
    # ويفتح رابطَ الأرشيف بأيّ مخطّط (‏file: مثلًا). فالرقعةُ تفحص التغذيةَ في `_isLatestVersion` **قبل مقارنة الإصدار**
    # (فلا تُلغي تغذيةٌ مرفوضةٌ تحديثًا معلَّقًا سليمًا)، وترفض مثبِّتًا رابطُه ليس بصورته القانونيّة أو ليس وسمًا وملفًّا
    # أو خارج `updateDownloadPrefix` (مفتاحٌ جديدٌ في product.json، وغيابُه يرفض كلَّ تنزيل)، أو بصمتُه ليست 64 خانةً
    # ست عشريّةً صغيرة، أو معرّفُه ليس 40 خانةً ست عشريّةً صغيرة، أو رقمُ إصداره ليس X.Y.Z؛ ولا تفتح صفحةَ أرشيفٍ خارج `downloadUrl`؛
    # ويرى المستخدمُ نصًّا ثابتًا مترجَمًا حين يطلب الفحصَ بنفسه (والتلقائيُّ يسكت كما في المنبع)، والسببُ في السجلّ. ويبقى لمالك الموقع أن يختار أيَّ أصلٍ تحت البادئة (إصدارًا أقدمَ مثلًا).
    # وفيها **سياسةُ توزيعتنا** لا تُقترَح: افتراضُ `update.minReleaseAge` ‏24 ساعةً لا 120، وتثبيتٌ تحت Program Files
    # بلا Inno Setup يُعامَل أرشيفًا لا msi (لا ننشر msi). والمقترَحُ على VSCodium الفحصُ ومفتاحُه وحدَهما.
    # تعمل حيث `updateUrl` مضبوط: نسخةُ ويندوز المكتبيّة وحدها (‏product.win32.json) [UPD-02b]. يشغّلها `tests/apply/update_guard.test.mjs`.
    ("diff", "patches/core/038-update-download-guard.patch", None),
    # ‏039 ⇐ المقترح م-٦٠ [RTL-8]: تسميةُ الاختصار في جملةٍ عربيّةٍ («بحث (⇧⌘F)») تنقلب رموزُها، لأنّها نصٌّ عاديٌّ بلا عنصرٍ
    # حوله تعزله القاعدة 5. فالعزلُ (‏LRI…PDI) في الدالّة الواحدة التي تصوغ كلَّ تسمية، ومن يقارن التسميةَ بنصٍّ ينزعه أوّلًا.
    # يشغّلها `tests/apply/keybinding_labels.test.mjs`.
    ("diff", "patches/core/039-keybinding-label-isolate.patch", None),
    # ‏040 ⇐ المقترح م-٦١ [RTL-7]: ما يُكتب في حقل بحث الإضافات أو الإعدادات يبدأ بعد عبارة الحقل بـ‎14‎ نقطة. المحرّرُ يحشو السطرَ
    # اليمينيَّ بعرض شريط التمرير الرأسيّ (‏viewLine.ts) ولو كان مخفيًّا، وهو مخفيٌّ في هذا الحقل: فعرضُه
    # نقطةٌ واحدة، لا صفر: المؤشّرُ في أوّل السطر يُرسَم في تلك الحشوة (‏cursorWidth: 1)، والصفرُ يخفيه (قِيس).
    ("diff", "patches/core/040-search-field-rtl-inset.patch", None),
    # ‏041 ⇐ المقترح م-٦٣ [RTL-10]: تلميحُ الملفّ الفارغ كان قطعةَ حرفٍ بجانب المؤشّر في المحرّر اليمينيّ. عنصرُ المحرّر المثبَّتُ بموضعٍ دقيق
    # (‏EXACT) يضع حافّتَه اليسرى عند الموضع، والعمودُ الأوّلُ أقصى اليمين: فامتدّ خارج الحافّة. في اليمينيّ تُوضع حافّتُه اليمنى كالتفضيلين
    # الآخرين في 010 (يعتمد `_isRtl` منها). وفي اليمينيّ يُقاس العرضُ في كلّ رسم (المحفوظُ قديمٌ إن حُمّل الخطّ بعده). وتلميحا الملفّ الفارغ وREPL باتّجاه المحرّر، وفراغُهما منطقيّ.
    ("diff", "patches/core/041-content-widget-exact-rtl.patch", None),
    # ‏042 ⇐ المقترح م-٦٤ [RTL-11]: تلميحُ الطرفيّة («اعرض الاقتراحات…») مقصوصٌ من أوّله. يبدأ بعد المؤشّر بخانة (‏`x: cursorX + 1`)
    # وعرضُه من المؤشّر (‏`cols - cursorX`): أعرضُ من الباقي بخانة، فيتجاوز الشاشةَ بها (قِيس: ‎11‎ نقطة، خانةٌ ‎10.5‎). وفي القشرة اليمينيّة
    # نصُّه محاذًى يمينًا، فالتجاوزُ يأكل أوّلَه.
    ("diff", "patches/core/042-terminal-hint-width.patch", None),
    # ‏043 ⇐ المقترح م-٦٥ [QI-01]: مربّعُ البحث يفتح تحت الفأرة التي نقرت مركزَ الأوامر، وصندوقُ الإدخال ذو السجلّ يجعل عبارتَه الإرشاديّة
    # تلميحًا عند الفأرة: فبعد مهلة التلميح تظهر العبارةُ الظاهرةُ أصلًا مرّةً ثانيةً فوق أوّل خيار. التلميحُ الفارغ لا يُرسَم.
    ("diff", "patches/core/043-quick-input-placeholder-hover.patch", None),
    # ‏044 ⇐ المقترح م-٩٣ [THM-01j]: حقلُ البحث والاستبدال في المحرّر بإطارٍ برتقاليٍّ عند التركيز في كلّ سمة، على شيفرةٍ **كتبتها رُقَعُ
    # VSCodium** ‏(00-ui-custom-font). مولّدُ أحجام الخطّ ينسخ التصريحاتِ ذاتَ المقاسات: نسخ ‏`outline` المختصر وترك ‏`outline-color` بعده،
    # ومحدِّدُه أقوى فيمحو اللون. وفي الرقعة نفسِها قاعدةٌ ثانيةٌ فقدت لونَها،
    # لا يكتبها المولّد: إطارُ القائمة الفارغة في الشريطين الجانبيّين (التباينُ العالي وحده). فاللونُ ‏focusBorder في المختصر.
    ("diff", "patches/core/044-generated-focus-outline.patch", None),
    # ‏046 ⇐ المقترح م-٧٣ [T349]: الأسطرُ اللاصقة أعلى الطرفيّة لا تتجاوز 40% من أسطرها. ففي طرفيّةٍ من سطرين يصير حدُّها صفرًا، ومع
    # ذلك كان يُرسَم سطرٌ مقطوعٌ بـ«…» فوق آخر سطرٍ من الناتج (قِيس على هاتف). فإن كان الحدُّ صفرًا لا يُرسَم منها شيء.
    ("diff", "patches/core/046-terminal-sticky-scroll-short.patch", None),
    # ‏047 ⇐ المقترح م-٧٤ [RTL-18]: لا تلميحَ عند الفأرة فوق كلمات السطر اليمينيّ. المسافةُ من الفأرة إلى النصّ كانت تُحسب من اليسار مهما كان
    # اتّجاهُ السطر: فالكلمةُ في سطرٍ قصير «فراغٌ بعيد»، وقربَ الحافّة اليسرى تلميحٌ زائد. دالّةٌ واحدةٌ للاتّجاهين مكانَ ثلاث نسخ، وبدايةُ السطر من عرض
    # المحتوى المتمرّر (‏`scrollWidth`) لا من عرض المحرّر: يختلفان حين يطول سطرٌ عنه.
    ("diff", "patches/core/047-rtl-mouse-target-distance.patch", None),
    # ‏048 ⇐ المقترح م-٧٥ [WEB-30]: في المتصفّح تُطلَب ترجماتُ الإضافات المدمجة من حزمة لغةٍ يجدها البحثُ في السوق (‏`tag:"lp-ar"`)،
    # أي حزمةِ طرفٍ ثالثٍ على Open VSX لا حزمتِنا. ومفتاحُ المنتَج `builtInExtensionsLanguagePackUrlTemplate` يسمّي حزمةً مشحونةً مع
    # بناء الويب، فتُقرأ ترجماتُها منها، ولا يُسأل السوق. ومع خادمٍ (أندرويد) كان ما يجده البحثُ يُثبَّت فيه [T740]: ثُبّتت الحزمةُ الإسبانيّة.
    ("diff", "patches/core/048-web-shipped-language-pack.patch", None),
    # ‏049 ⇐ المقترح م-٧٦ [T391]: افتراضُ إعدادٍ يتغيّر والمحرّرُ مفتوحٌ لا يبلغه. المنبعُ يعدّل نموذجَ الافتراضات في مكانه، ثمّ يقارن السابقَ
    # بالحاليّ وهما الكائنُ نفسُه، فلا يرى تغيّرًا. النسخُ قبل التعديل يُبقي السابقَ كما كان. وعليه يعتمد خطُّ وضع الهاتف أدناه.
    ("diff", "patches/core/049-default-configuration-copy.patch", None),
    # ‏050 ⇐ المقترح م-٧٨ [T417 · T418]: في متصفّحٍ بلا خادم كان زرُّ «فتح المجلد» في المستكشف ورابطُه في البحث يرميان خطأً لا يُرى،
    # والقائمةُ غائبةً حتّى يُفتح مجلّد، و‎Ctrl+K Ctrl+O‎ غائبًا قبله وبعده، والمداخلُ العاملةُ تنتهي بحوار «المتصفح منع فتح علامة تبويب»
    # ولا نافذةَ طُلبت. فالمجلّدُ يدخل النافذةَ نفسَها ويُظهره المستكشف، ولا يُحذَّر من إغلاق محرّراتٍ لا تُغلق. وفي سطح المكتب
    # لا يتغيّر شيء، ومع خادمٍ لا يزيد إلّا اختصارُ متصفّح ماك.
    ("diff", "patches/core/050-web-open-folder.patch", None),
    # ‏051 ⇐ المقترح م-٧٩ [T325]: من يكتب «اتجاه» في لوحة الأوامر لا يجد «تغيير اتّجاه نصّ المحرِّر». المطابقةُ في filters.ts تقارن
    # الحروفَ والتشكيلَ معًا، والمنبعُ يتجاهل نبراتِ اللاتينيّة وحدَها. فالدالّتان اللتان تبحث بهما اللوحةُ وأوصافُ الإعدادات تقارنان بلا
    # تشكيل، وتعيدان مواضعَ الإبراز إلى النصّ الأصليّ. ومعه [T454] الهمزةُ ونقطتا التاء المربوطة: «اضافه» تجد «إضافة». يشغّلها `tests/apply/search_diacritics.test.mjs`.
    ("diff", "patches/core/051-search-arabic-diacritics.patch", None),
    # ‏052 ⇐ المقترح م-٨٠ [T458]: كشفُ توزيعات WSL يشغّل ‎`wsl.exe -l -q`‎ عند كلّ إقلاع، وويندوز 11 يجيبه حين يغيب WSL أو يقدُم بنافذةٍ
    # فوق المحرّر تطلب تثبيتَه أو تحديثَه. فيُسأل قبله ‎`wsl.exe --status`‎، وهو يفشل بلا نافذة.
    ("diff", "patches/core/052-terminal-wsl-prompt.patch", None),
    # ‏053 ⇐ المقترح م-٨٤ [T622]: الصفحةُ المفتوحةُ من خادمٍ تقرأ رسائلَه واحدةً بعد واحدةٍ قراءةَ ملفّ، وقد تطول القراءةُ على ما بين رسالتين،
    # فيقف فتحُ الملفّات والطرفيّات وراء برنامجٍ يكتب بلا توقّف. فتصل الرسالةُ بايتاتٍ ولا قراءةَ بعدها.
    ("diff", "patches/core/053-remote-socket-bytes.patch", None),
    # ‏054 ⇐ المقترح م-٨٥ [T359]: المحرّرُ يقيس الخطَّ المشحون قبل أن يصل، فيحفظ قياسَ البديل: خطوطُ المسافة البادئة في غير موضعها طوالَ الجلسة
    # الأولى على سطح المكتب. وإن تأخّر عن أوّل سطرٍ أخطأ التلميحُ، والمؤشّرُ والنقرُ في السطر اللاتينيّ. فيُنتظر خطُّ المحرّر، وحين يصل يُعاد القياسُ ويُنسى العرضُ المحفوظ.
    ("diff", "patches/core/054-late-font-measurements.patch", None),
    # ‏055 ⇐ المقترح م-٨٧ [T608]: السهمان بين أزرار الحوار معكوسان في القشرة اليمينيّة. المنبعُ يجعل الأيمنَ للتالي مهما كان الاتّجاه،
    # والتالي يسارًا: فالأيسرُ من أوّل زرٍّ يقفز إلى آخرها. وTab على حاله.
    ("diff", "patches/core/055-dialog-arrow-keys-rtl.patch", None),
    # ‏056 ⇐ المقترح م-٨٨ [T422 · T423 · T441 · T593 · T594]: بعد 050، ما بقي من فتح ملفّات الجهاز وحفظِها في متصفّحٍ بلا خادم. حيث لا يُفتح
    # مجلّد يعرض المستكشفُ «فتح ملفّ»، وأمرُ «فتح ملفّ» يختاره بلا حوار، والحوارُ لا يعرض «فتح بعيد» ولا بعيدَ، والحفظُ ينزّل الجديدَ باسمٍ له امتدادٌ ويقول
    # إنّه نُزِّل. وخطأُ نافذة الاختيار يُقال، والإلغاءُ يسكت. واسمُ المجلّد المفتوح يظهر بدل «بدون عنوان (مساحة العمل)».
    ("diff", "patches/core/056-web-local-files.patch", None),
    # ‏057 ⇐ المقترح م-٨٩ [T656]: لوحةُ مفاتيح الهاتف تقصر القائمةَ حين يُفتح حقلٌ في صفٍّ منها، والصفُّ الذي يصير تحت الظاهر يُحذف
    # ومعه الحقل. فتُمرَّر القائمةُ إليه وهي تقصر.
    ("diff", "patches/core/057-list-edited-row-visible.patch", None),
    # ‏058 ⇐ المقترح م-٩٠ [T461]: خطوةُ الجولة حين تُفتح قد ينزل أسفلُها، وفيه زرُّها أو اختصارُها، عن الظاهر من القائمة، أو يعلو عنوانُها عليه،
    # ولا يمرّرها المنبع. فتُمرَّر بقدر ما تظهر كلُّها، ولا يفوت أعلاها. قبل مرقِّع الترحيب أدناه: كلاهما في gettingStarted.ts.
    ("diff", "patches/core/058-walkthrough-step-visible.patch", None),
    # ‏061 ⇐ المقترح م-٩٢ [T465]: مجلّداتٌ عربيّةٌ متتاليةٌ في المسار تُعرض معكوسةَ الترتيب، ولا تكفيها ورقةُ الأنماط: الفاصلُ بين اسمين
    # عربيّين يلتحق بهما أيًّا كان اتّجاهُ الفقرة. فعلامةُ يسارٍ بعد كلّ فاصل، حيث يُعرض المسارُ وحدَه لا حيث يُبحث فيه. تشغّلها
    # `tests/apply/display_path.test.mjs`. قبل مرقِّع الترحيب أدناه: كلاهما في gettingStarted.ts.
    ("diff", "patches/core/061-display-path-order.patch", None),
    # ‏062 ⇐ المقترح م-٩٤ [T662]: المعاينةُ وصفحاتُ الإضافات طبقاتٌ فوق المحرّر، يضعها المتصفّحُ في مكانها بخاصّيّة CSS anchor. وسفاري قبل 26 لا يعرفها
    # فتظهر فارغة، و26 لا يطبّقها أحيانًا فتصغر. فعلى WebKit وحدَه يُقاس مكانُها عند كلّ إطار رسمٍ ما دامت ظاهرة. وهي ملفُّ المصدر في
    # microsoft/vscode#340752 ومعه إصلاحان (صفحةُ محرّرٍ مخفيّ، والعرضُ في الواجهة اليمينيّة): تُحذف عند الترقية إلى إصدارٍ هي فيه.
    ("diff", "patches/core/062-webview-overlay-webkit.patch", None),
    # ‏063 ⇐ المقترح م-٩٧ [T240 · T248]: السهمان الأيمنُ والأيسر في القوائم وأشرطة الأدوات والتبويبات معكوسان في القشرة اليمينيّة. المنبعُ
    # يربط الأيمنَ بالتالي وبفتح القائمة الفرعيّة، وكلاهما يسارًا. فيُقرأ اتّجاهُ العنصر المحسوب، وما هو من اليسار يبقى على حاله.
    ("diff", "patches/core/063-arrow-keys-in-direction.patch", None),
    # ‏065 ⇐ المقترح م-١٠٠ [T450]: من يضع محرابَ المتصفّح داخل تطبيقٍ (آيفون) لا يجد كيف يفتح الروابطَ بنفسه، ولا كيف يطلب حفظَ الحالة قبل أن
    # يوقف النظامُ الصفحة. فالخيارُ `externalURLOpener` يُسأل أوّلًا، والأمرُ `_workbench.flushStorage` يحفظ. وبلا الخيار تُفتح الروابطُ كما كانت.
    ("diff", "patches/core/065-web-host-hooks.patch", None),
    ("patcher", "build/patch_welcome_rtl.py",
     "src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStarted.ts"),
    # ‏[SIGN-04] لوحُ الترحيب لا يطلب `announcements-extra.json` (شيفرةُ رقعة VSCodium ‏00-community-add-announcements)،
    # ولا إعدادَ له، ولا يُعرَض قسمُ الإعلانات فارغًا. كان أحدَ اتّصالَين اثنين بلا اختيار المستخدم (قِيس على بناء CI)،
    # وSignPath تشترط سردَ كلِّ اتّصالٍ كهذا وإيقافَه — والقائمةُ المدمجةُ فارغة، و`announcements-extra.json` غيرُ موجودٍ في مستودعنا (404). مرقِّعٌ لا رقعة: سطرُ الجلب
    # يحمل اسمَ مستودعنا بعد استبدال `!!GH_REPO_PATH!!`، ورُقَعُ patches/core/ لا تحمله [URL-01].
    ("patcher", "build/patch_welcome_announcements.py", "."),
    # ‏[UA-01] ترويسةُ User-Agent بالاسم اللاتينيّ: امتدادا JSON وتسجيلِ الدخول إلى GitHub ومضيفُ الامتدادات (‏MCP)
    # تبنيها من الاسم الطويل، وهو «محراب»، فيرمي `fetch` و`http.request` قبل أن يخرج الطلب (ترويسةُ HTTP لا تقبل إلّا
    # ‏Latin-1). فلا تُنزَّل مخطّطاتُ JSON أبدًا. مرقِّعٌ لا رقعة: الاسمُ يُقرأ من product-overrides، ورُقَعُ patches/core/ لا تحمله.
    ("patcher", "build/patch_ascii_user_agent.py", "."),
    # ‏[BR-13] واجهةُ التحديث تسمّي المنتجَ «محراب» لا «Mihrab»: فئةُ أوامرها الخمسة وشاراتُها وتلميحُها من `nameShort`
    # اللاتينيّ (يلزم لاتينيًّا للمسارات والترويسة). مرقِّعٌ لا رقعة، والقاعدةُ مقترحةٌ على المنبع (م-٦٢): نصُّ الواجهة من nameLong.
    ("patcher", "build/patch_update_name.py", "."),
    # ‏[BR-14] والقاعدةُ نفسُها في بقيّة الجمل التي يقرؤها المستخدم: فتحُ ملفٍّ من تطبيقٍ خارجيّ ونسخةٌ ثانية، والثقةُ بمساحة العمل،
    # والتشغيلُ كمسؤول، وسلامةُ التثبيت، وبوّابةُ سياسات المؤسّسة، وغيرُها (٢٨ موضعًا في ١٥ ملفًّا). نافذةُ الوكلاء خارجَه: بلا ترجمة.
    ("patcher", "build/patch_name_long_ui.py", "."),
    # ‏[BR-15 · T51] فاصلُ الامتدادات وخوادم MCP الموثوقة افتراضيًّا وتلميحاهما تنسب الثقةَ إلى Microsoft، والقائمةُ
    # يقرّرها product.json الذي يشحنه محراب: «Trusted by default in Mihrab» (قرار المالك D3)، والعربيّةُ يوحّدها mihrab_brand.
    ("patcher", "build/patch_trusted_label.py", "."),
    # ‏[NPM-01] إعدادُ ‏`npm.fetchOnlinePackageInfo` يوقف كلَّ ما يتّصل بسجلّ npm من package.json: في المنبع يبقى البحثُ
    # في السجلّ و‏`npm view` متى وُجد npm على الجهاز أيًّا كان الإعداد (قِيس على محراب 1.143.18337). وافتراضُه false في قشرة محراب،
    # ومجلّدٌ غيرُ موثوقٍ لا يعيده (‏restrictedConfigurations في extensions/npm/package.json).
    ("patcher", "build/patch_npm_online_info.py", "."),
    # اتّجاهُ لوح شرح الجولة: مستندُ webview مستقلٌّ لا يرث dir القشرة (والمطهِّر ينزع dir
    # من محتوانا، فلا مَخرجَ من L1). يشتقّ dir/lang من مستند المضيف.
    ("patcher", "build/patch_walkthrough_dir.py",
     "src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStartedDetailsRenderer.ts"),
    # إسقاط جولات المنبع التعريفيّة كي تتصدّر جولة محراب صفحةَ الترحيب.
    ("patcher", "build/patch_walkthroughs_drop.py",
     "src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStartedService.ts"),
    # بنودُ لوح الترحيب في المتصفّح [م-٢٨]: يُطفِئ «فتح المستودع…» (أمرُه من إضافةِ
    # مايكروسوفت المِلكيّة التي لا نشحنها) ويضع مكانَه «افتح مجلّداً…» بشرط
    # `isWeb && hasWebFileSystemAccess` بلا خادم، ويُظهر «فتح مجلد...» مع الخادم [T346]. **وكان خارجَ PATCHERS**، أي خارجَ L1 كلِّه — حتّى
    # كسر بناءَ ويندوز بمِرساةٍ فيها `\n` حرفيًّا لا تُطابِق `\r\n` [CRLF-01].
    ("patcher", "build/patch_welcome_web_entries.py", "."),
    # تصريح <html lang> من product.defaultLocale (يُفعّل :lang(ar) ويُصلح نطق قارئات الشاشة).
    ("patcher", "build/patch_html_lang.py", "src/vs/code/electron-browser/workbench/workbench.ts"),
    # افتراضُ الحوار المشروط = custom: بدونه يعرض ويندوز حوارَه بلغته وباتّجاه LTR.
    ("patcher", "build/patch_dialog_style.py", "src/vs/workbench/electron-browser/desktop.contribution.ts"),
    # رسالةُ انهيار الصفحة [T169] (مربّعُ نظامٍ، لا نافذةُ الواجهة): العنوانُ جملةٌ واحدة، والسببُ مترجَمًا والرمزُ بين علامتي LRM في سطر التفاصيل.
    ("patcher", "build/patch_crash_dialog_reason.py", "src/vs/platform/windows/electron-main/windowImpl.ts"),
    # افتراضُ قوائم السياق على ماك = custom [MAC-05]: قائمةُ النظام لا تبلغها أوراقُنا (LTR، واختصارُها ‎1.9:1‎).
    ("patcher", "build/patch_menu_style.py", "src/vs/workbench/electron-browser/desktop.contribution.ts"),
    # لغةُ التطبيق على ماك عربيّة [T313]: نوافذُ النظام ورسائلُه وأزرارُ النافذة من اليمين على نظامٍ غيرِ عربيّ، وإعدادُها
    # ‏window.nativeRightToLeft. ينسخ وحدتَي TS من patches/core/، ومنطقُه في `tests/apply/mac_language.test.mjs`.
    ("patcher", "build/patch_mac_app_language.py", "."),
    # ترتيبُ أزرار التخطيط في شريط العنوان للقشرة اليمينيّة [LAY-01]: كلُّ زرٍّ في جهة شريطه، و«تخصيصُ التخطيط»
    # أوّلًا بلا مقارنة عناوين (layoutActions.ts وauxiliaryBarActions.ts).
    ("patcher", "build/patch_layout_control_order.py", "."),
    # النافذةُ المنفصلة تأخذ اتّجاهَ المنضدة لا أصنافَها وحدها [T168]: بدونه لا تبلغها قواعدُ
    # ‏`.monaco-workbench[dir="rtl"]`، فيقع شريطُ أدوات عنوانها ملاصقًا لمركز الأوامر لا لأزرار النافذة.
    ("patcher", "build/patch_aux_window_dir.py", "src/vs/workbench/services/auxiliaryWindow/browser/auxiliaryWindowService.ts"),
    # رابطُ «الامتدادات المسموحة» [BR-05] إلى صفحة محراب لا إلى aka.ms، في مصدر المولِّد
    # (`policyData.jsonc`، ملفٌّ مولَّدٌ مودَعٌ في المنبع) وفي وصف الإعداد (`extensionManagement.ts`).
    # يسبق `policyGenerator.ts` في خطوة التغليف — بعدها تكون الملفّاتُ قد كُتبت.
    ("patcher", "build/patch_policy_links.py", "."),
    # مجلّد إعدادات المشروع `.محراب` بتوافقٍ خلفيّ. ستّةَ عشرَ ملفًّا لأنّ المنبع
    # يكتب '.vscode' حرفيًّا خارج ثابته — تبديلُ الثابت وحده يجعل المحرّر يقرأ من
    # مكانٍ ويكتب في آخر بلا خطأٍ ولا سجلّ. يُضيف كذلك وحدتَي TS من patches/core/.
    ("patcher", "build/patch_config_folder.py", "."),
    # عناوين لوحة الإعدادات: مشتقّةٌ حسابيًّا من اسم المفتاح وقت التشغيل، فلا مدخلَ لها
    # في NLS ولا يبلغها خبزُ العربيّة. تُعرَّب بإلحاق استدعاءٍ بمخرَج wordifyKey.
    ("patcher", "build/patch_settings_labels.py", "."),
    # وضعُ الهاتف [PHN-01 · T391]: صنفٌ على حاوية المنضدة ومفتاحُ سياقٍ وافتراضاتٌ للهاتف. في نسخة المتصفّح وحدَها
    # (‏workbench.web.main.ts)، فلا تأخذه نسخةُ سطح المكتب. يشغّل منطقَه `tests/apply/phone_mode.test.mjs`.
    # ومعه لوحةُ المفاتيح وما بين الصفحة وتطبيق أندرويد [T394]، ومنطقُه في `tests/apply/phone_shell.test.mjs`.
    # وشرطُه في ‏contextview.ts في النسختين، ولا يصدق على الحاسوب.
    # وصفُّ مفاتيح الشيفرة والطرفيّة ومكانُه [T363، T396، T397]، ومنطقُه في `tests/apply/phone_keys.test.mjs`. والمكانُ وإخفاءُ شريط المحادثة أوّلَ
    # مرّةٍ على الهاتف في ‏layout.ts، وهو في نسخة سطح المكتب بلا أثر: لا أحدَ يحجز فيها، وليست هاتفًا.
    # وشريطُ الاقتراحات [T408]: ما في نافذة المنبع فوق صفّ المفاتيح، ومنطقُه في `tests/apply/phone_suggest.test.mjs`.
    # وشريطُ التحديد [T398] ومقبضاه [T406]: النسخُ واللصقُ والتحديدُ بأزرارٍ وبالسحب، ومنطقُه في `tests/apply/phone_selection.test.mjs`.
    # ونصُّ الواجهة يتبع خطَّ النظام [T410]: حجمُ القوائم في ‏menu.ts متغيّرٌ لا يعطيه إلّا الهاتف.
    # وتشغيلُ الملفّ وناتجُه [T365] في ‏contrib/mihrabRun، ومنطقُه في `tests/apply/phone_run.test.mjs`،
    # وقراءةُ الخطأ من ناتجه [T403] في `tests/apply/phone_trace.test.mjs`.
    # وتصديرُ المشروع [T402] في ‏contrib/mihrabExport، وما يكتبه التطبيقُ في `tests/apply/phone_export.test.mjs`.
    # ونسخةُ الإعدادات وما لم يُحفظ خارج الصفحة [T781 · T805] في ‏contrib/mihrabMirror، ومنطقُها في `tests/apply/phone_mirror.test.mjs`.
    # وصفحاتُ الإضافات (‏overlayLayoutElement.ts، في النسختين) تتبع مكانَها على الهاتف بالحساب [T888]، ومنطقُه في `tests/apply/phone_mode.test.mjs`.
    ("patcher", "build/patch_phone_mode.py", "."),
    # ‏[WEB-03 · T658] لكلّ علامة تبويبٍ في المتصفّح نصوصُها غيرُ المحفوظة: معرّفٌ يحجزه قفلُ المتصفّح (‏patches/core/mihrabTabWindow.ts، يشغّله
    # `tests/apply/tab_window.test.mjs`)، ونصوصُ العلامات المغلقة تعود عند الفتح، وما كُتب يُنسخ حين تُخفى الصفحة. في نسخة المتصفّح وحدَها.
    ("patcher", "build/patch_web_tabs.py", "."),
    # فجوةُ البطاقات العائمة ‎10px‎ مع سمتَي محراب و‎4px‎ مع غيرهما (تصميمُ الزجاج السائل، القسم 2ب):
    # دالّتا الهامش وكتلةُ CSS بأصناف السمتين، وإعادةُ الرسم عند تبديل السمة، وشاشةُ البدء — سبعةُ
    # ملفّات تُغيَّر معًا أو لا تُغيَّر.
    ("patcher", "build/patch_floating_gap.py", "."),
    # شريطُ الأنشطة بطاقةٌ مستقلّةٌ مع سمتَي محراب (تصميمُ الزجاج السائل، القسم 3): شروطُ الالتصاق الثلاثةُ في
    # الشيفرة وقواعدُه في الورقة تُبوَّب بشرط الفجوة نفسِه (‏isMihrabFloatingGap) — فتتطلّب رقعةَ الفجوة قبلها.
    ("patcher", "build/patch_activitybar_card.py", "."),
    # شريطُ العنوان يتّسع لحبّةٍ زجاجيّةٍ بفجوة البطاقات فوقها وتحتها مع سمتَي محراب (القسم 4): ‏minimumHeight في
    # الجزأين، وإشاراتُ المرور في macOS — بشرط الفجوة نفسِه (‏isMihrabFloatingGap)، فتتطلّب رقعةَ الفجوة قبلها.
    ("patcher", "build/patch_titlebar_card.py", "."),
    # نافذةٌ يُرى ما خلفها على ويندوز وماك [AC-05، MAC-02] (القسم 8): تُجعَل شفّافة (زجاجُ النظام ‏`blur` افتراضًا، أو صافيةً ‏`clear`)، ولا
    # يعيدها المنبعُ مُصمَتةً عند حفظ الألوان، وتُعلَم الصفحةُ بمتغيّرٍ تقرؤه ورقةُ الزجاج، وتغييرُه يسأل إعادةَ التشغيل — ثلاثةُ ملفّاتٍ في العمليّة الرئيسة واثنان في الواجهة.
    ("patcher", "build/patch_window_backdrop.py", "."),
    # أزرارُ النافذة يرسمها المحرّرُ ما لم يضبط المستخدمُ ‏`window.controlsStyle` (لا شرطَ بالواجهة الحديثة: لا تراها الرئيسيّة):
    # طبقةُ النظام مصمتةٌ لا تبلغها ورقةُ الزجاج. ‏`getWindowControlsStyle` (تقرؤها العمليّةُ الرئيسيّة أيضًا) وطلبُ
    # إعادة التشغيل يتبع النمطَ الفعليّ.
    ("patcher", "build/patch_glass_window_controls.py", "."),
    # «زيادة التباين» على ماك [T171 · T336 · T337]: في ‏`auto` (افتراضُ patch_window_backdrop أعلاه) تُختار العاليةُ من عائلة سمة المستخدم مرّةً
    # واحدة وتُحفظ العائلة، و‏`themeSource` يتبع السمةَ الظاهرة، فأدواتُ النظام بلونها.
    ("patcher", "build/patch_hc_system_theme.py", "src/vs/platform/theme/electron-main/themeMainServiceImpl.ts"),
    # أوّلُ تشغيلٍ بألوان محراب من أوّل لحظة [T187 · T756]: لا سمةَ محفوظةً بعد، فلونُ النافذة وألوانُ الواجهة حتّى تصل السمةُ من ملفَّي السمتين.
    ("patcher", "build/patch_first_launch_look.py", "."),
    # مكانُ إشارات المرور على ماك [MAC-01]: في الجهة التي يرسمها فيها النظام، وكشفُ لغة النظام العربيّة بـ‏`getTextInfo()`.
    ("patcher", "build/patch_mac_traffic_lights.py", "src/vs/workbench/browser/parts/titlebar/titlebarPart.ts"),
    # ومثلُه في نافذة الوكلاء [T289]، ومعه أزرارُ النظام على ويندوز: مكانُها في الجهة التي يرسمها فيها النظام.
    ("patcher", "build/patch_agents_window_controls.py", "src/vs/sessions/browser/parts/titlebarPart.ts"),
    # لوحةُ الأوامر [T170]: أمرٌ في عنوانه عربيّةٌ يأخذ صنفًا يقرؤه القسمُ 57 في mihrab-rtl.css، فيُرى يمينيًّا وفئتُه اللاتينيّةُ يمينًا.
    ("patcher", "build/patch_command_palette_rtl.py", "src/vs/platform/quickinput/browser/commandsQuickAccess.ts"),
    # ارتفاعُ بنود القوائم وقوّةُ تمويهها متغيّران (بقيم المنبع افتراضًا): الورقةُ المولَّدة تُحقَن في
    # shadow DOM فلا تبلغها قاعدة، والمتغيّرُ يعبر الظلَّ بالوراثة. يمسّ menu.ts بعد `patch_menu_rtl` ولا
    # يتطلّبه: مراسيه في شجرة VSCodium قبل الخطّة (‏L1 يقيسه عليها)، فليس في PATCHER_PREREQUISITES.
    ("patcher", "build/patch_menu_tokens.py", "src/vs/base/browser/ui/menu/menu.ts"),
    # بياناتُ نسخةِ ويندوز في الثنائيّات المشحونة: المنبعُ يكتب ناشرَه في أربعة
    # مواضعَ (‏حزمةُ Electron · rcedit للوحدات الأصليّة · بناءُ الخادم · مواردُ CLI)،
    # فكان المشحونُ ينسب نفسَه إلى VSCodium وإلى Microsoft Corporation. يسبق التصريفَ والتحزيم.
    ("patcher", "build/patch_win_metadata.py", "."),
    # أيقوناتُ أنواع الملفّات [BR-07]: كلُّ لغةٍ يرسمها المنبع بـdefault (Rust وLua…) تُوجَّه إلى أيقونتها في سجلّ
    # ويندوز (‏code.iss) وفي Info.plist (‏electron.ts)، وتُضمّ أيقوناتُ ويندوز الجديدة إلى قائمة التحزيم (‏gulpfile).
    ("patcher", "build/patch_filetype_icons.py", "."),
    # مثبِّتُ ويندوز بالعربيّة [INS-01]: ‏code.iss يسرد ثلاثَ عشرةَ لغةً ليس فيها العربيّة، فكان المعالجُ إنجليزيًّا
    # على كلّ جهاز. العربيّةُ أوّلًا بلا سؤال، ورسائلُ المنبع الخاصّة معرَّبةٌ في السكربت نفسِه.
    ("patcher", "build/patch_installer_arabic.py", "."),
    # صفحةُ إتمام الدخول بحساب Microsoft [BR-08]: قالبٌ مضمَّن في امتداد المصادقة (لا ملفٌّ في media/)، فيُبدَّل
    # فيه شعارُ VS Code ونصُّه ورابطُه بقوس محراب واسمِه وموقعِه.
    ("patcher", "build/patch_ms_loopback.py", "extensions/microsoft-authentication/src/node/loopbackTemplate.ts"),
    # رخصةُ محراب [LIC-01]: ‏`prepare_vscode.sh` ينسخ رخصةَ VSCodium إلى `LICENSE.txt` (المشحونِ في التطبيق ومصدرِ صفحة
    # المثبِّت)، فلا يذكر محرابًا. ينسخ `LICENSE` المستودع فوقه — ويرفض إن سقط منه صاحبُ حقٍّ في رخصة المنبع —
    # ويكتب صفحةَ المثبِّت RTF بعربيّةٍ سليمة، ويوجّه `code.iss` إليها لكلّ لغة.
    ("patcher", "build/patch_license.py", "."),
    # صفحةُ الخصوصيّة في مثبِّت ويندوز [INS-PRIV]: ما يتّصل به محرابٌ دون أن تطلب وبعد إذنك، وما يوقف كلًّا، ورابطُ
    # صفحة الموقع — من `network.json` الذي تُولَّد منه صفحةُ الموقع. صفحةُ «معلومات» بعد الترخيص (‏`InfoBeforeFile`).
    ("patcher", "build/patch_installer_privacy.py", "."),
    # هالةُ شعار صفحة الدخول بحساب GitHub [BR-08]: لونُ ‎drop-shadow‎ في ‎auth.css‎ (أزرقُ VS Code) ← تيلُ القوس،
    # ولونُ الروابط ← روابطُ سمتَي محراب مسطَّرةً، وقاعدةُ ‎prefers-reduced-motion‎ للحركة.
    ("patcher", "build/patch_github_auth_halo.py", "extensions/github-authentication/media/auth.css"),
    # نصُّ صفحة الدخول بحساب GitHub [BR-08]: ‎index.html‎ بالعربيّة من اليمين، واسمُ التطبيق في ‎<bdi>‎، ورسالةُ
    # الخطأ الخام ‎dir="auto" lang="en"‎؛ ولا يبقى نصٌّ إنجليزيّ.
    ("patcher", "build/patch_github_auth_page.py", "extensions/github-authentication/media/index.html"),
    # سمكُ «الحوض» في نافذة الوكلاء وماؤه [BR-10]: ألوانُ قنوات إصدار VS Code في ‎SPECIES_COLOR‎ وفي تدرّج الماء
    # ووهجَيه ← تيلُ القوس وذهبيُّ المؤشّر من شعار التطبيق.
    ("patcher", "build/patch_aquarium_fish.py", "src/vs/sessions/contrib/aquarium/browser/fish.ts"),
    ("patcher", "build/patch_aquarium_water.py", "src/vs/sessions/contrib/aquarium/browser/media/aquarium.css"),
    # اسمُ قوس محراب في منتقيات الأيقونات [BR-11]: التلميحُ والبحث يعرضان «mihrab» لا «vscode»، وصيغُه المكرّرة تُسقَط.
    ("patcher", "build/patch_icon_select_label.py", "src/vs/base/browser/ui/icons/iconSelectBox.ts"),
    # ‏`patch_esbuild_fileurl.py` [م-٣٢] تقاعد مع ترقية 1.143: المنبعُ اعتمد الإصلاحَ
    # نفسَه حرفيًّا (`fileURLToPath(import.meta.resolve('typescript'))`)، فصار المرقِّعُ
    # لا يغيّر شيئًا — وأمسك L1 ذلك («لم يتغيّر أيّ ملفّ»).
]

# الخطُّ العربيُّ المحزوم (Kawkab Mono، ‏OFL) الذي تُقدِّمه خطوةُ `shell_assets` إلى ورقة الاتّجاه.
# **غيابُه — أو فراغُه — قاتلٌ في المنفِّذ** قبل أن تُمسّ الشجرة: إصدارٌ بلا خطٍّ عربيٍّ كان يخرج أخضرَ وسطرٌ في
# السجلّ وحدَه يشهد. وكتلةُ الحقن ما زالت تتخطّاه بتحذير حتّى ينتقل البناءُ إلى المنفِّذ (‏2ب-3). ويُبدَّل
# بـ`MIHRAB_ARABIC_FONT`، وغيابُ ما يشير إليه قاتلٌ كذلك.
ARABIC_FONT = "patches/fonts/kawkab-mono.woff2"

# ‏**مرقِّعٌ يتطلّب آخرَ قبله**: يستعمل ما يُدرجه ذاك في المنبع (دالّةً، صنفًا). وL1 يطبّق المتطلَّبَ على
# الشجرة نفسِها أوّلًا ثمّ يقيس المرقِّعَ على ناتجه — كما في البناء. وبلا هذا الجدول كان L1 يقيسه على شجرة
# VSCodium **قبل الخطّة** لا يجد فيها ما يتطلّبه، أو يُطمئن إلى مراسٍ لا يراها البناءُ بعد ترقيعٍ سابق.
PATCHER_PREREQUISITES = {
    "patch_activitybar_card.py": ["patch_floating_gap.py"],
    "patch_titlebar_card.py": ["patch_floating_gap.py"],
    # ‏[AC-05] يُلحق سطرَه بعد سطر `controlsStyle.handleChange(config.window?.controlsStyle)` في المُعيد، وأزرارُ
    # النافذة تعيد كتابةَ السطر نفسِه: فلو سبقت، صارت مرساةُ AC-05 صفرًا وسقط البناء. مراسيهما في شجرة VSCodium،
    # لكنّه استثناءٌ مقصودٌ من قاعدة الجدول: الصفُّ هو ما يُلزم الترتيبَ في الخطّة والحقن، فلا يُحذف «تنظيفًا».
    "patch_glass_window_controls.py": ["patch_window_backdrop.py"],
}

# رُقَع «الجذر» تشتقّ ملفّاتها من قائمة FILES داخلها. لا تُسرَد هنا يدويًّا: نسخةٌ
# يدويّة تتباعد عن الحقيقة صامتةً، فيمرّ فحصُ المراسي على ملفٍّ لم يعد مقصودًا.
ROOT_PATCHER_FILES_ATTR = {
    "patch_config_folder.py": "FILES",
    "patch_mac_app_language.py": "FILES",
    "patch_settings_labels.py": "FILES",
    "patch_phone_mode.py": "FILES",
    "patch_web_tabs.py": "FILES",
    "patch_win_metadata.py": "FILES",
    "patch_filetype_icons.py": "FILES",
    "patch_installer_arabic.py": "FILES",
    "patch_license.py": "FILES",
    "patch_installer_privacy.py": "FILES",
    "patch_welcome_web_entries.py": "FILES",
    "patch_policy_links.py": "FILES",
    "patch_welcome_announcements.py": "FILES",
    "patch_ascii_user_agent.py": "FILES",
    "patch_update_name.py": "FILES",
    "patch_name_long_ui.py": "FILES",
    "patch_trusted_label.py": "FILES",
    "patch_npm_online_info.py": "FILES",
    "patch_floating_gap.py": "FILES",
    "patch_activitybar_card.py": "FILES",
    "patch_titlebar_card.py": "FILES",
    "patch_window_backdrop.py": "FILES",
    "patch_first_launch_look.py": "FILES",
    "patch_glass_window_controls.py": "FILES",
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
    # ‏`get_repo.sh` (سكربتُ VSCodium) يجلب vscode مرّةً بلا إعادة، فيُسقط 429 عابرٌ البناءَ [NET-01].
    "patch_get_repo_retry.py",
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

# ‏(اسم المرقِّع، الوضع، [ملفّات المنبع النسبيّة التي يمسّها] أو None للجذر) — **مشتقٌّ من APPLY_STEPS** لقرّاء
# L0 بترتيب التطبيق (‏L1 ومجدِّدُ لقطته يقرآن APPLY_STEPS نفسَه بمساراته). يُستثنى منه ما في L3_BUILD_PATCHERS (‏xterm_bidi):
# هدفُه `node_modules` المثبَّتة لا مصدرُ المنبع، فلا يقيسه L1. وملفّاتُ مرقِّع الجذر تُقرأ من FILES داخله
# (‏root_target_files) لا تُسرَد.
PATCHERS = [
    (path.rsplit("/", 1)[-1], "root" if arg == "." else "file", None if arg == "." else [arg])
    for kind, path, arg in APPLY_STEPS
    if kind == "patcher" and path.rsplit("/", 1)[-1] not in L3_BUILD_PATCHERS
]

# رُقَعُ **المنبع** بترتيب تطبيقها — مشتقّةٌ من APPLY_STEPS (وتعليلُ كلٍّ منها هناك). تُطبَّق داخل شجرة vscode
# بعد reset: ‏`git apply`، ثمّ `--3way` احتياطًا لانجراف المنبع (‏`patches/apply.py`).
CORE_DIFFS = [path for kind, path, _arg in APPLY_STEPS if kind == "diff"]

# ‏**أين تُقترَح كلُّ رقعةِ منبع** [L1-01] — ومنه يعرف L1 على أيّ طبقةٍ يقيسها. البناءُ يطبّق الخطّةَ كلَّها فوق
# شجرةِ VSCodium (‏VS Code + رُقَعِ VSCodium)، فكلُّ رقعةٍ تُقاس عليها أوّلًا لأنّها ما يُشحَن. ثمّ:
#   • ‏microsoft/vscode: رقعةٌ على شيفرةٍ يملكها VS Code، تُرفَع إليه وتُحذَف حين تُقبَل — فتُقاس على VS Code
#     **النقيّ** أيضًا، وإلّا فليست صالحةً للاقتراح هناك.
#   • ‏VSCodium/vscodium: رقعةٌ على شيفرةٍ **كتبتها رُقَعُ VSCodium** (المحدِّثُ مثلًا: رقعتاه 11 و12) — لا وجودَ لها
#     في النقيّ، فلا تُقاس عليه؛ وإن انطبقت عليه نبّه L1 أنّ مكانَ اقتراحها قد يكون microsoft/vscode.
# كلُّ صفّ diff في APPLY_STEPS له مدخلٌ هنا ولا مدخلَ لغيره (يقيسه L0).
PROPOSED_MICROSOFT = "microsoft/vscode"
PROPOSED_VSCODIUM = "VSCodium/vscodium"
DIFF_PROPOSED_TO = {
    "patches/core/010-editor-text-direction.patch": PROPOSED_MICROSOFT,
    "patches/core/020-nonlatin-word-start.patch": PROPOSED_MICROSOFT,
    "patches/core/030-simple-editor-rtl-input.patch": PROPOSED_MICROSOFT,
    "patches/core/031-debug-tree-font-size.patch": PROPOSED_MICROSOFT,
    "patches/core/032-scm-input-live-options.patch": PROPOSED_MICROSOFT,
    "patches/core/033-unicode-word-script-mixing.patch": PROPOSED_MICROSOFT,
    "patches/core/034-terminal-unavailable-in-web.patch": PROPOSED_MICROSOFT,
    "patches/core/035-inputbox-content-direction.patch": PROPOSED_MICROSOFT,
    "patches/core/036-release-notes-source.patch": PROPOSED_MICROSOFT,
    "patches/core/037-window-controls-hover-outline.patch": PROPOSED_MICROSOFT,
    "patches/core/038-update-download-guard.patch": PROPOSED_VSCODIUM,
    "patches/core/039-keybinding-label-isolate.patch": PROPOSED_MICROSOFT,
    "patches/core/040-search-field-rtl-inset.patch": PROPOSED_MICROSOFT,
    "patches/core/041-content-widget-exact-rtl.patch": PROPOSED_MICROSOFT,
    "patches/core/042-terminal-hint-width.patch": PROPOSED_MICROSOFT,
    "patches/core/043-quick-input-placeholder-hover.patch": PROPOSED_MICROSOFT,
    "patches/core/044-generated-focus-outline.patch": PROPOSED_VSCODIUM,
    "patches/core/046-terminal-sticky-scroll-short.patch": PROPOSED_MICROSOFT,
    "patches/core/047-rtl-mouse-target-distance.patch": PROPOSED_MICROSOFT,
    "patches/core/048-web-shipped-language-pack.patch": PROPOSED_MICROSOFT,
    "patches/core/049-default-configuration-copy.patch": PROPOSED_MICROSOFT,
    "patches/core/050-web-open-folder.patch": PROPOSED_MICROSOFT,
    "patches/core/051-search-arabic-diacritics.patch": PROPOSED_MICROSOFT,
    "patches/core/052-terminal-wsl-prompt.patch": PROPOSED_MICROSOFT,
    "patches/core/053-remote-socket-bytes.patch": PROPOSED_MICROSOFT,
    "patches/core/054-late-font-measurements.patch": PROPOSED_MICROSOFT,
    "patches/core/055-dialog-arrow-keys-rtl.patch": PROPOSED_MICROSOFT,
    "patches/core/056-web-local-files.patch": PROPOSED_MICROSOFT,
    "patches/core/057-list-edited-row-visible.patch": PROPOSED_MICROSOFT,
    "patches/core/058-walkthrough-step-visible.patch": PROPOSED_MICROSOFT,
    "patches/core/061-display-path-order.patch": PROPOSED_MICROSOFT,
    "patches/core/062-webview-overlay-webkit.patch": PROPOSED_MICROSOFT,
    "patches/core/063-arrow-keys-in-direction.patch": PROPOSED_MICROSOFT,
    "patches/core/065-web-host-hooks.patch": PROPOSED_MICROSOFT,
}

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

# أصنافٌ **منبعيّة** تستهدفها ورقةُ الهويّة لتضع علامةَ محراب مكانَ علامة VS Code، أو حافّةَ مربّع البحث
# ومقبضَ عرضه في سمتَي محراب [THM-01k] [THM-01l] — استثناءٌ معلَنٌ ضيّق من قاعدة
# «أصنافُنا وحدَها» [VA-05]: كلُّ صنفٍ هنا مثبَّتٌ بعقدٍ في UPSTREAM_CONTRACTS (فلا تصير القاعدةُ خاملةً إن أعاد
# المنبعُ تسميتَه)، ولقاعدته شاهدٌ فريدٌ لا يعرفه المنبع يبحث عنه L2 في الحزمة (فالصنفُ نفسُه موجودٌ في CSS المنبع
# ولا يشهد على وصول ورقتنا). (الصنف، شاهدُ L2، ما يضعه)
IDENTITY_UPSTREAM_TARGETS = (
    ("chat-working-logo-no-icon", "M14 88 L14 52 A68 68 0 0 1 48 8", "قوسُ محراب الساكن في خانة مؤشّر «يعمل…» [BR-07]"),
    # صنفا رمزٍ (‏codicon) لا يَرِدان حرفيًّا في المنبع: يُشتقّان من معرّف السجلّ بقالب iconsStyleSheet.ts، فيُثبَّتان
    # بسطر التسجيل وبالقالب (‏_identity_css_lint). والشاهدُ المحدِّدُ نفسُه: لا يَرِد في CSS المنبع (القاعدةُ تُولَّد وقتَ التشغيل).
    ("codicon-vscode", ".codicon.codicon-vscode:", "قوسُ محراب مكانَ رمز VS Code في الأيقونات [BR-07]"),
    ("codicon-vscode-insiders", ".codicon.codicon-vscode-insiders:", "قوسُ محراب مكانَ رمز VS Code Insiders [BR-07]"),
    ("codicon-vscode-outline", ".codicon.codicon-vscode-outline:", "قوسُ محراب مكانَ رمز VS Code الخطّيّ [BR-07]"),
    ("codicon-vscode-insiders-outline", ".codicon.codicon-vscode-insiders-outline:",
     "قوسُ محراب مكانَ رمز VS Code Insiders الخطّيّ [BR-07]"),
    # ورمزُ التبويب ومنتقيات المحرّرات: الصنفُ codicon-<المعرّف> مع predefined-file-icon بلا codicon (‏getIconClasses.ts).
    ("predefined-file-icon", ".predefined-file-icon.codicon-vscode:",
     "قوسُ محراب في تبويب ملاحظات الإصدار ومنتقيات المحرّرات [BR-07]"),
    # مربّعا البحث (المحرّرُ والطرفيّة): حافّةٌ في سمتَي محراب وحدَهما. الشاهدُ ذيلُ صنف السمة مع الصنف: لا يعرفه المنبع.
    ("find-widget", "-color-theme-json .monaco-editor .find-widget", "حافّةُ مربّع البحث في المحرّر [THM-01k]"),
    ("simple-find-part", "-color-theme-json) div.simple-find-part", "حافّةُ مربّع البحث في الطرفيّة وصفحات الويب والمحادثة [THM-01k]"),
    # رأسُ «الجلسات» في نافذة الوكلاء: يذهب الاختصارُ من زرّ «جديد» حين يضيق الصفّ.
    ("agent-sessions-header-row", ".agent-sessions-header-row:has(", "الصفُّ الذي يُقاس عرضُه في رأس الجلسات [T610]"),
    ("new-session-keybinding-hint", ".agent-sessions-header-row .agent-sessions-compact-new-button.monaco-button .new-session-keybinding-hint",
     "اختصارُ زرّ «جديد» يذهب حين يضيق الصفّ [T610]"),
)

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
    # ‏أرقامُ الأنظمة (‏OperatingSystem): يقابلها اختبارُ تسمية الاختصار ببديله [RTL-8].
    "src/vs/base/common/platform.ts",
    # ‏ما تستورده filters.ts ويمسّ العربيّة: يشغّلهما اختبارُ البحث بلا تشكيل كما هما، لا ببديل [T325].
    "src/vs/base/common/charCode.ts",
    "src/vs/base/common/normalization.ts",
    # ‏أسماءُ الرموز المشتقّة بالاسم (‏register('dialog-error', 'error')): يقيس منها L0 أنّ لا اسمَ آخرَ يرسم حرفَ VS Code
    # تحت صنفٍ لا قاعدةَ له في القسم 35 من ورقة الهويّة [BR-07].
    "src/vs/base/common/codicons.ts",
    "src/vs/editor/common/core/wordHelper.ts",
    "src/vs/workbench/contrib/webview/browser/pre/index.html",
    # ‏قائمةُ التحزيم وأنواعُ Info.plist: يشتقّ منها L0 أنواعَ الملفّات التي نستبدل أيقوناتِها (BRANDING_FILETYPES_*).
    "build/gulpfile.vscode.ts",
    "build/lib/electron.ts",
    # ‏رسائلُ المثبِّت التي يدهس بها المنبعُ ترجمةَ Inno [INS-01]: يشتقّ منها test_installer_arabic ما يلزمه عربيّة.
    "build/win32/i18n/messages.en.isl",
    # ‏يعدّ منهما L0 أزرارَ قائمة التخطيط في النافذة المساعدة [LAY-01]، ولا يرقّعهما مرقِّع.
    "src/vs/workbench/browser/parts/editor/auxiliaryEditorPart.ts",
    "src/vs/workbench/electron-browser/actions/windowActions.ts",
    # ‏يقيس منهما L0 أنّ افتراضَ الطرفيّة في وضع الهاتف (‏PHONE_DEFAULTS) إعدادٌ يسجّله المنبع [T362].
    "src/vs/platform/terminal/common/terminal.ts",
    "src/vs/workbench/contrib/terminal/common/terminalConfiguration.ts",
    # ‏ويقيس منه أنّ افتراضَ المستكشف في وضع الهاتف (‏explorer.enableDragAndDrop) إعدادٌ يسجّله المنبع [T401].
    "src/vs/workbench/contrib/files/browser/files.contribution.ts",
    # ‏ويقيس منه أنّ إشعارَ «تراجع» على الهاتف يتراجع بمصدرٍ يضعه المستكشفُ في كلّ عمليّة (‏UNDO_REDO_SOURCE) [T401].
    "src/vs/workbench/contrib/files/browser/explorerService.ts",
    # ‏ويقيس منه أنّ «استعادة» بعد «النسخ السابقة…» على الهاتف أمرٌ في المنبع يجد النسخةَ بمعرّفها [T401].
    "src/vs/workbench/contrib/localHistory/browser/localHistoryCommands.ts",
    # ‏ومنهما كذلك إعداداتُ شاشة التغييرات على الهاتف [T367].
    "src/vs/editor/common/config/editorConfigurationSchema.ts",
    "src/vs/workbench/contrib/scm/browser/scm.contribution.ts",
    # ‏ويقيس منهما ما يرثه لوحُ القوائم على الهاتف (‏mihrabMenuSheet.ts): أنّ القائمةَ تُخفى قبل تشغيل البند، وأنّ صنفَها على حاويتها [T366].
    "src/vs/platform/contextview/browser/contextMenuHandler.ts",
    "src/vs/platform/contextview/browser/contextMenuService.ts",
    # ‏ويقيس منهما أنّ «فتح» و«البحث في المجلد» في قائمة المستكشف على الهاتف أمران يسجّلهما المنبع [T366].
    "src/vs/workbench/browser/parts/editor/editorCommands.ts",
    "src/vs/workbench/contrib/search/common/constants.ts",
    # ‏ويقيس منهما ما يفترضه لوحُ الاختيار السريع على الهاتف (‏mihrabQuickSheet.ts): الإخبارُ بالفتح قبل وضع المؤشّر، والموضعُ في سطر النمط،
    # وأنّ حاويته ابنُ المنضدة [T366].
    "src/vs/platform/quickinput/browser/quickInputController.ts",
    "src/vs/platform/quickinput/browser/quickInputService.ts",
    # ‏ومنه أسماءُ أصناف صفّ الشجرة التي تصيبها ورقتُه.
    "src/vs/platform/quickinput/browser/tree/quickInputTreeRenderer.ts",
]

# ‏**إعداداتُ المنبع الموسومة usesOnlineServices** [NET-SETTINGS]: لكلّ ملفٍّ ما يعرّفه منها، (المفتاحُ كما يُكتب في الملفّ،
# اسمُ الإعداد) في شجرة VSCodium التي تُبنى. يقيس L0 على شجرة كلّ نظامٍ من اللقطة أنّ كلَّ وسمٍ في هذه الملفّات يقع
# على إعدادٍ هنا، وأنّ كلَّ إعدادٍ هنا يذكره network.json أو جدولُ `_ACCOUNTED` في
# tests/static/lint_checks/network_json.py بسببه. ويقيس L0 كذلك (في CI) جردَ الوسم في اللقطة (‏online_tags.json: ملفّاتُ
# src وextensions من VS Code النقيّ التي تحمله، وما تُدخله فيه رُقَعُ VSCodium): كلُّ ملفٍّ فيه هنا أو في ONLINE_TAG_MENTIONS،
# فملفٌّ جديدٌ يتّصل يُحمِّر عند رفع المنبع، لا يدخل صامتًا. ويقيس L1 بمنبعٍ محضَّر (‏.upstream أو --upstream) أنّ الجردَ حديث.
ONLINE_SETTINGS = {
    "extensions/git/package.json": (('"git.autofetch"', "git.autofetch"),),
    "extensions/json-language-features/package.json": (
        ('"json.schemaDownload.enable"', "json.schemaDownload.enable"),
        ('"json.schemaDownload.trustedDomains"', "json.schemaDownload.trustedDomains")),
    "extensions/npm/package.json": (('"npm.fetchOnlinePackageInfo"', "npm.fetchOnlinePackageInfo"),),
    # الوسمُ هنا في keywords لا tags (علّةٌ في المنبع: لا يظهران في مرشّح ‎@tag:usesOnlineServices‎)، ويُعدّ كغيره.
    "extensions/typescript-language-features/package.json": (
        ('"js/ts.tsserver.automaticTypeAcquisition.enabled"', "js/ts.tsserver.automaticTypeAcquisition.enabled"),
        ('"typescript.disableAutomaticTypeAcquisition"', "typescript.disableAutomaticTypeAcquisition")),
    "src/vs/platform/meteredConnection/common/meteredConnection.config.contribution.ts": (
        ("'network.meteredConnection'", "network.meteredConnection"),),
    "src/vs/platform/telemetry/common/telemetryService.ts": (
        ("[TELEMETRY_SETTING_ID]", "telemetry.telemetryLevel"),
        ("[TELEMETRY_OLD_SETTING_ID]", "telemetry.enableTelemetry")),
    "src/vs/platform/update/common/update.config.contribution.ts": (
        ("'update.mode'", "update.mode"),
        ("'update.showReleaseNotes'", "update.showReleaseNotes"),
        ("'update.showPostInstallInfo'", "update.showPostInstallInfo")),
    "src/vs/platform/userDataSync/common/userDataSync.ts": (
        ("[CONFIG_SYNC_KEYBINDINGS_PER_PLATFORM]", "settingsSync.keybindingsPerPlatform"),
        ("'settingsSync.ignoredExtensions'", "settingsSync.ignoredExtensions"),
        ("'settingsSync.ignoredSettings'", "settingsSync.ignoredSettings")),
    "src/vs/workbench/contrib/chat/browser/chat.shared.contribution.ts": (
        ("[mcpGalleryServiceUrlConfig]", "chat.mcp.gallery.serviceUrl"),),
    "src/vs/workbench/contrib/editSessions/browser/editSessions.contribution.ts": (
        ("'workbench.experimental.cloudChanges.autoStore'", "workbench.experimental.cloudChanges.autoStore"),
        ("'workbench.cloudChanges.autoResume'", "workbench.cloudChanges.autoResume"),
        ("'workbench.cloudChanges.continueOn'", "workbench.cloudChanges.continueOn"),
        ("'workbench.experimental.cloudChanges.partialMatches.enabled'",
         "workbench.experimental.cloudChanges.partialMatches.enabled")),
    "src/vs/workbench/contrib/extensions/browser/extensions.contribution.ts": (
        ("'extensions.autoUpdate'", "extensions.autoUpdate"),
        ("'extensions.autoCheckUpdates'", "extensions.autoCheckUpdates"),
        ("'extensions.showRecommendationsOnlyOnDemand'", "extensions.showRecommendationsOnlyOnDemand"),
        ("[ExtensionGalleryServiceUrlConfigKey]", "extensions.gallery.serviceUrl"),
        ("[ExtensionRequestsTimeoutConfigKey]", "extensions.requestTimeout"),
        # يضيفهما VSCodium (‏patches/ في مستودعه)، لا المنبعُ النقيّ.
        ("'extensions.minReleaseAge'", "extensions.minReleaseAge"),
        ("'extensions.excludeUnsafes'", "extensions.excludeUnsafes")),
    "src/vs/workbench/contrib/preferences/common/preferencesContribution.ts": (
        ("'workbench.settings.enableNaturalLanguageSearch'", "workbench.settings.enableNaturalLanguageSearch"),),
    "src/vs/workbench/electron-browser/desktop.contribution.ts": (
        ("'telemetry.enableCrashReporter'", "telemetry.enableCrashReporter"),),
    "src/vs/workbench/services/assignment/common/assignmentService.ts": (
        ("'workbench.enableExperiments'", "workbench.enableExperiments"),),
    # يضيفه VSCodium (‏00-community-add-announcements)، ويحذفه مرقِّعُنا مع الجلب [SIGN-04].
    "src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStarted.contribution.ts": (
        ("'workbench.welcomePage.extraAnnouncements'", "workbench.welcomePage.extraAnnouncements"),),
}
# ‏ملفّاتٌ يقع فيها الوسمُ اسمًا لا إعدادًا (مرشّحُ صفحة الإعدادات وقائمةُ الوسوم المعروفة): عددُ أسطره، يقيسه L0 من الجرد.
ONLINE_TAG_MENTIONS = {
    "src/vs/workbench/api/common/configurationExtensionPoint.ts": 2,
    "src/vs/workbench/contrib/preferences/browser/preferences.contribution.ts": 2,
    "src/vs/workbench/contrib/preferences/browser/settingsEditor2.ts": 1,
    "src/vs/workbench/contrib/preferences/browser/settingsSearchMenu.ts": 1,
    "src/vs/workbench/contrib/preferences/browser/settingsTreeModels.ts": 1,
}
# ‏واللقطةُ تحمل ملفّاتِ الإعدادات ليقيسها L0 في CI.
REFERENCE_FILES += [rel for rel in ONLINE_SETTINGS if rel not in REFERENCE_FILES]

# ‏**عقودُ المنبع التي تعتمد عليها ورقةُ الزجاج** (patches/mihrab-glass.css) ولا يرقّعها مرقِّع: أسماءُ
# أصنافٍ ومتغيّراتٍ ومفاتيحِ ألوانٍ وخوارزميّةُ اشتقاق صنف السمة. إن أعاد المنبعُ تسميةَ واحدٍ منها صارت
# الورقةُ خاملةً بصمت — كلُّ طبقةٍ خضراء والنافذةُ بلا زجاج (مراجعةُ الاختبارات). فيقيسها L1 على شجرة VSCodium
# لكلّ نظام (أو لقطتِها) كما يقيس مراسيَ الرُّقَع: (الملفّ، النصُّ الحرفيّ، ما يعتمد عليه).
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
    # ── أزرارُ النافذة (build/patch_glass_window_controls.py): «لم يضبطه المستخدم» = طبقتا المستخدم والتطبيق في
    #     ‏IConfigurationValue. اسمٌ يتغيّر لا يُصرَّف — يُكتشَف هنا لا بعد ساعاتٍ من البناء (مراجعةُ الاختبارات).
    ("src/vs/platform/configuration/common/configuration.ts", "\treadonly userValue?: T;",
     "أزرارُ النافذة: طبقةُ المستخدم في IConfigurationValue"),
    ("src/vs/platform/configuration/common/configuration.ts", "\treadonly applicationValue?: T;",
     "أزرارُ النافذة: طبقةُ التطبيق (ملفٌّ شخصيٌّ غيرُ افتراضيّ) في IConfigurationValue"),
    # ── إشاراتُ المرور على ماك [MAC-01]: الحاويةُ فارغةٌ عندنا فعرضُها من المنبع، والقاعدةُ 50 تعكس إزاحتَه ‎8px‎.
    ("src/vs/workbench/browser/parts/titlebar/media/titlebarpart.css",
     ".monaco-workbench:not(.web).mac .part.titlebar .window-controls-container {\n\twidth: 70px;",
     "إشاراتُ المرور: عرضُ حاويتها على ماك"),
    ("src/vs/workbench/browser/parts/titlebar/media/titlebarpart.css",
     ".monaco-workbench.mac:not(.web) .part.titlebar > .titlebar-container > .titlebar-right > .action-toolbar-container,\n"
     ".monaco-workbench.mac:not(.web) .part.titlebar > .titlebar-container > .titlebar-right > .update-toolbar-container {\n"
     "\tposition: relative;\n\tright: 8px;",
     "إشاراتُ المرور: إزاحةُ شريط الأدوات التي تعكسها القاعدة 50"),
    ("src/vs/workbench/browser/parts/titlebar/media/titlebarpart.css",
     ".monaco-workbench.fullscreen .part.titlebar .window-controls-container {\n\tdisplay: none;",
     "إشاراتُ المرور: حاويتُها تُخفى في الشاشة الكاملة"),
    # ‏[MAC-04]: عرضُ الحاوية على macOS 26 ‎78px‎ بصنف المنبع ‏`macos-tahoe` على المنضدة؛ لو كفّ عن وضعه أو غيّر حدَّه عادت
    # الإشاراتُ تلاصق الحبّة صامتةً.
    ("src/vs/workbench/electron-browser/desktop.main.ts",
     "\t\tif (isMacintosh && isTahoeOrNewer(this.configuration.os.release)) {\n\t\t\treturn ['macos-tahoe'];",
     "إشاراتُ المرور: صنفُ macOS 26 على المنضدة [MAC-04]"),
    ("src/vs/base/common/platform.ts",
     "export function isTahoeOrNewer(osVersion: string): boolean {\n\treturn parseFloat(osVersion) >= 25;",
     "إشاراتُ المرور: macOS 26 = دارون 25 [MAC-04]"),
    # نافذةُ الوكلاء على ويندوز بأزرار النظام [T289]: الحجزُ يُضرب في min(1, --zoom-factor) لأنّ المنبعَ لا يعاكس التصغيرَ في
    # الشريط كلِّه إلّا تحت 1. لو غيّر الشرطَ أو اسمَ المتغيّر زاد الحجزُ أو نقص عن أزرار النظام بلا إنذار.
    ("src/vs/sessions/browser/parts/titlebarPart.ts",
     "return getZoomFactor(getWindow(this.element)) < 1 || !this.hasZoomableElements;",
     "نافذةُ الوكلاء: شريطُ العنوان يعاكس تصغيرَ الواجهة تحت 1 [T289]"),
    ("src/vs/sessions/browser/parts/titlebarPart.ts",
     "\tget hasZoomableElements(): boolean {\n\t\treturn true;",
     "نافذةُ الوكلاء: شريطُها فيه عناصرُ دائمًا، فلا معاكسةَ فوق 1 [T289]"),
    ("src/vs/sessions/browser/parts/titlebarPart.ts",
     "this.element.style.setProperty('--zoom-factor', zoomFactor.toString());",
     "نافذةُ الوكلاء: معاملُ التكبير باسمه على شريط العنوان [T289]"),
    ("src/vs/workbench/browser/parts/titlebar/media/titlebarpart.css",
     ".monaco-workbench .part.titlebar > .titlebar-container.counter-zoom {\n\tzoom: calc(1.0 / var(--zoom-factor));",
     "نافذةُ الوكلاء: معاكسةُ التصغير بمقلوب المعامل على الشريط كلِّه [T289]"),
]
# ── مؤشّرُ «يعمل…» في المحادثة بلا علامة VS Code: ‏`chat.experimental.persistentProgress` = `drawMonochromeNoIcon`
# في extensions/mihrab-shell/package.json. لا مرقِّعَ يمسّه، فلو أعاد المنبعُ تسميةَ المفتاح أو القيمة، أو كفَّ القارئُ
# عن قبولها، أو صارت القيمةُ ترسم العلامة، لعادت علامةُ VS Code بصمت. ويقيس L0 (‏_chat_progress_default) الافتراضَ
# بالمفتاح والقيمة وقبولِ المنبع افتراضَ امتدادٍ له (النطاق وdisallowConfigurationDefault) في اللقطة نفسِها.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/contrib/chat/common/constants.ts",
     "PersistentProgress = 'chat.experimental.persistentProgress',", "مؤشّرُ «يعمل…»: اسمُ المفتاح في قشرة محراب"),
    ("src/vs/workbench/contrib/chat/common/constants.ts",
     "DrawMonochromeNoIcon = 'drawMonochromeNoIcon',", "مؤشّرُ «يعمل…»: قيمةُ «بلا علامة» في قشرة محراب"),
    ("src/vs/workbench/contrib/chat/browser/widget/chatWorkingLogo.ts",
     "\t\tcase ChatProgressAnimation.DrawMonochromeNoIcon:\n\t\t\treturn animation;",
     "مؤشّرُ «يعمل…»: القارئُ يقبل «بلا علامة» كما هي (لا يردّها إلى off)"),
    ("src/vs/workbench/contrib/chat/browser/widget/chatWorkingLogo.ts",
     "return animation === ChatProgressAnimation.Draw || animation === ChatProgressAnimation.DrawMonochrome;",
     "مؤشّرُ «يعمل…»: «بلا علامة» ليست رسمًا — علامةُ VS Code لا تُرسم"),
    ("src/vs/workbench/contrib/chat/browser/widget/media/chatWorkingLogo.css",
     ".chat-working-logo-no-icon {\n\t/* Preserve the text gutter shared with thinking and tool rows. */\n\tvisibility: hidden;",
     "مؤشّرُ «يعمل…»: موضعُ العلامة مخفيٌّ ويبقى هامشُه"),
    # رمزُ VS Code في خطّ الأيقونات: الصنفُ codicon-<المعرّف> يُولَّد من السجلّ وقتَ التشغيل؛ قاعدةُ القسم 35 تشترطه
    # مع ‏.codicon وتعلو خصوصيّتَه [BR-07].
    ("src/vs/base/common/codiconsLibrary.ts", "\tvscode: register('vscode', 0xec29),",
     "رمزُ VS Code: المعرّفُ vscode الذي يصير الصنفَ codicon-vscode"),
    ("src/vs/base/common/codiconsLibrary.ts", "\tvscodeInsiders: register('vscode-insiders', 0xec2a),",
     "رمزُ VS Code Insiders: المعرّفُ vscode-insiders الذي يصير الصنفَ codicon-vscode-insiders"),
    ("src/vs/platform/theme/browser/iconsStyleSheet.ts",
     "rules.push(css.inline`.codicon-${css.className(contribution.id)}:before { content: ${css.stringValue(definition.fontCharacter)}; }`);",
     "حرفُ الرمز قاعدةٌ وقتَ التشغيل على .codicon-<المعرّف>:before بخصوصيّة (0,1,1) — قاعدتُنا (0,2,1) فوقها"),
    ("src/vs/base/common/themables.ts", "const classNames = ['codicon', 'codicon-' + id];",
     "عنصرُ الرمز يحمل الصنفين codicon وcodicon-<المعرّف> معًا — محدِّدُ القسم 35 يشترطهما"),
    ("src/vs/base/common/codiconsLibrary.ts", "\tvscodeInsidersOutline: register('vscode-insiders-outline', 0xecc9),",
     "رمزُ VS Code Insiders الخطّيّ: المعرّفُ الذي يصير الصنفَ codicon-vscode-insiders-outline"),
    ("src/vs/base/common/codiconsLibrary.ts", "\tvscodeOutline: register('vscode-outline', 0xecca),",
     "رمزُ VS Code الخطّيّ: المعرّفُ الذي يصير الصنفَ codicon-vscode-outline"),
    ("src/vs/editor/common/services/getIconClasses.ts", "return [`codicon-${icon.id}`, 'predefined-file-icon'];",
     "رمزُ المحرّر في التبويب ومنتقياته: codicon-<المعرّف> مع predefined-file-icon بلا صنف codicon — للقسم 35 قاعدةٌ ثانية"),
    ("src/vs/workbench/browser/media/style.css",
     ".predefined-file-icon::before { /* do add additional specificity to this selector, so it can be overridden by product themes */\n\tfont-family: 'codicon';",
     "رمزُ التبويب حرفٌ من خطّ الأيقونات على ::before — قاعدتُنا تُفرغه وترسم القوس"),
    ("src/vs/workbench/contrib/chat/browser/widget/media/chat.css",
     ".interactive-item-container .progress-container.chat-working-progress > .chat-progress-icon::before {\n\tdisplay: none;",
     "تقدّمُ المحادثة يخفي رمزَ VS Code ويضع خانةَ المؤشّر (القسم 34) — لونُه هناك أزرقُ VS Code لو ظهر"),
    ("src/vs/workbench/contrib/chat/browser/chatProgressConfiguration.ts",
     "[ChatConfiguration.PersistentProgress]: {\n\t\ttype: 'string',\n\t\tdefault: ChatProgressAnimation.Draw,",
     "مؤشّرُ «يعمل…»: افتراضُ المنبع الذي نغيّره (ويقيس L0 نطاقَ الكتلة)"),
    # وجهُ VS Code يُبنى دائمًا داخل الخانة ولو لم يُرسم، والخانةُ بلا تسميةٍ لقارئ الشاشة: إخفاؤه تابعٌ لإخفائها
    # (‏visibility على الأب)، وكلُّ رسمٍ لقوس محراب في الخانة لاحقًا يجب أن يُخفي هذا الوجهَ صراحةً.
    # والسطرُ الذي يضع صنفَ الإخفاء: قاعدةُ CSS وحدَها لا تُخفي شيئًا إن كفّ القارئُ عن وضع الصنف.
    ("src/vs/workbench/contrib/chat/browser/widget/chatWorkingLogo.ts",
     "const noIcon = animation === ChatProgressAnimation.DrawMonochromeNoIcon;",
     "مؤشّرُ «يعمل…»: «بلا علامة» تُعرَف من القيمة"),
    ("src/vs/workbench/contrib/chat/browser/widget/chatWorkingLogo.ts",
     "this.domNode.classList.toggle('chat-working-logo-no-icon', noIcon);",
     "مؤشّرُ «يعمل…»: صنفُ الإخفاء يوضع على الخانة"),
    # وقبولُ افتراضات الامتدادات (يقرؤه L0 ‏_chat_progress_default): نطاقاتُه المسموحة وحذفُ ما يمنع الافتراض.
    ("src/vs/workbench/api/common/configurationExtensionPoint.ts",
     "const allowedScopes = [ConfigurationScope.MACHINE_OVERRIDABLE, ConfigurationScope.WINDOW, "
     "ConfigurationScope.RESOURCE, ConfigurationScope.LANGUAGE_OVERRIDABLE];",
     "مؤشّرُ «يعمل…»: نطاقاتُ افتراضات الامتدادات المقبولة"),
    ("src/vs/workbench/api/common/configurationExtensionPoint.ts",
     "if (registeredPropertyScheme?.disallowConfigurationDefault) {",
     "مؤشّرُ «يعمل…»: ‏disallowConfigurationDefault يحذف افتراضَ الامتداد"),
    ("src/vs/workbench/contrib/chat/browser/widget/chatWorkingLogo.ts",
     "this.domNode = $('span.chat-working-logo', { 'aria-hidden': 'true' });",
     "مؤشّرُ «يعمل…»: الخانةُ مخفيّةٌ عن قارئ الشاشة"),
    ("src/vs/workbench/contrib/chat/browser/widget/chatWorkingLogo.ts",
     "const wrapper = append(this.domNode, $('span.chat-working-logo-face'));",
     "مؤشّرُ «يعمل…»: وجهُ VS Code داخل الخانة (يخفيه إخفاؤها)"),
]
# ── المظهرُ الزجاجيّ افتراضُ محراب [GD-01]: ‏`workbench.experimental.modernUI` = true في extensions/mihrab-shell/package.json
# (رقعةُ VSCodium تجعل افتراضَ المنبع false). لا مرقِّعَ يمسّه، فلو أعاد المنبعُ تسميةَ المفتاح عادت النافذةُ بلا بطاقاتٍ
# ولا زجاج بصمت. ويقيس L0 (‏_modern_ui_default) الافتراضَ والمفتاحَ وقبولَ المنبع افتراضَ امتدادٍ له في اللقطة نفسِها.
# واللقطةُ منبعٌ نظيفٌ لا تمسّه رقعُ VSCodium: رقعةُ 00-ui-disable-modernui.patch تغيّر 'default' وحدَه اليوم؛ فلو أضافت
# يومًا scope أو disallowConfigurationDefault لما رآه هذا العقد — اقرأها عند كلّ ترقيةٍ لـVSCodium.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/services/layout/browser/layoutService.ts",
     "MODERN_UI = 'workbench.experimental.modernUI',", "المظهرُ الزجاجيّ: اسمُ المفتاح في قشرة محراب"),
    ("src/vs/workbench/services/layout/browser/layoutService.ts",
     "MODERN_UI_FROSTED_GLASS = 'workbench.modernUIFrostedGlass',", "المظهرُ الزجاجيّ: مفتاحُ الزجاج في صفحة السمات"),
    ("src/vs/workbench/browser/workbench.contribution.ts",
     "[LayoutSettings.MODERN_UI]: {\n\t\t\t\t'type': 'boolean',",
     "المظهرُ الزجاجيّ: كتلةُ الإعداد الذي نغيّر افتراضَه (ويقيس L0 نطاقَها)"),
    ("src/vs/workbench/browser/layout.ts",
     "if (e.affectsConfiguration(LayoutSettings.MODERN_UI) || e.affectsConfiguration(LayoutSettings.MODERN_UI_DENSITY)) {\n\t\t\t\tthis.updateFloatingPanels();",
     "المظهرُ الزجاجيّ: يتغيّر حيًّا بلا إعادة تشغيل (كما يقول الموقع)"),
]
# ── إطارُ المرور على أزرار النافذة في التباين العالي [HC-01] (رقعةُ ‎037‎، المقترح م-٤٦): لونُه ‏`toolbar.hoverOutline`،
# فارغٌ في السمات العاديّة ولونُ حدّ التباين في العالية — فلا يُرسَم إلّا هناك. لو صار له لونٌ في الداكنة أو الفاتحة لرُسم
# إطارٌ منقَّطٌ فوق حبّة الزجاج، ولو انفكّ عن حدّ التباين لاختفى في العالية؛ ويقيس L0 (‏_window_controls_hc_outline) سمتَينا.
UPSTREAM_CONTRACTS += [
    ("src/vs/platform/theme/common/colors/editorColors.ts",
     "export const toolbarHoverOutline = registerColor('toolbar.hoverOutline',\n\t{ dark: null, light: null, hcDark: activeContrastBorder, hcLight: activeContrastBorder },",
     "إطارُ المرور على أزرار النافذة: فارغٌ إلّا في التباين العالي"),
]
# ── أيقوناتُ حقلَي البحث وسهمُ قوائم الإعدادات [RTL-6] (القسمان 51 و52 من ورقة الاتّجاه): المنبعُ يثبّتها يمينًا ويضيّق
# الحقلَ بقدرها، فيبقى مكانُها فارغًا في آخره. لو صارت منطقيّةً في المنبع أو تغيّر الحجزُ لزمت مراجعةُ القسمين.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/contrib/extensions/browser/media/extensionsViewlet.css",
     ".extensions-viewlet > .header  > .extensions-search-container >  .extensions-search-actions-container {\n\tdisplay: flex;\n"
     "\talign-items: center;\n\tposition: absolute;\n\ttop: 0;\n\tright: 0;", "أيقوناتُ بحث الإضافات يمينًا [RTL-6]"),
    ("src/vs/workbench/contrib/extensions/browser/extensionsViewlet.ts",
     "this.searchBox?.layout(new Dimension(dimension.width - FONT.sidebarSize34 - /*padding*/FONT.sidebarSize8 - (FONT.sidebarSize24 * 2), FONT.sidebarSize20));",
     "حقلُ بحث الإضافات أضيقُ بقدر أيقونتيه [RTL-6]"),
    ("src/vs/workbench/contrib/preferences/browser/media/settingsEditor2.css",
     ".settings-editor > .settings-header > .search-container > .search-container-widgets {\n\tdisplay: flex;\n"
     "\talign-items: center;\n\tposition: absolute;\n\ttop: 0;\n\tright: 0;\n\theight: 100%;\n\tmargin-right: 1px;",
     "أيقوناتُ بحث الإعدادات وعدّادُه يمينًا [RTL-6]"),
    ("src/vs/workbench/contrib/preferences/browser/media/settingsEditor2.css",
     ".settings-editor > .settings-header > .search-container > .search-container-widgets > .settings-count-widget {\n\tmargin-right: 3px;",
     "فسحةُ عدد النتائج عن أيقوناته يمينًا [RTL-6]"),
    ("src/vs/workbench/contrib/preferences/browser/settingsEditor2.ts",
     "const monacoWidth = innerWidth - 10 - this.controlsElement.clientWidth - 12;",
     "حقلُ بحث الإعدادات أضيقُ بقدر أيقوناته وعدّاده [RTL-6]"),
    ("src/vs/workbench/contrib/preferences/browser/media/settingsEditor2.css",
     ".setting-item-contents .monaco-select-box {\n\twidth: initial;\n\tfont: inherit;\n\theight: 26px;\n\tpadding: 2px 6px;",
     "حشوةُ قوائم الإعدادات متماثلة، فلا مكانَ محجوزًا للسهم يمينًا [RTL-6]"),
    ("src/vs/workbench/browser/media/style.css",
     "\ttop: 0;\n\tbottom: 0;\n\tright: 4px;\n\tmargin: auto;", "سهمُ القوائم المنسدلة يمينًا [RTL-6]"),
]
# ── حشوةُ السطر اليمينيّ [RTL-7] (رقعةُ 040): لو ربطها المنبعُ بظهور الشريط سقطت الرقعة.
UPSTREAM_CONTRACTS += [
    ("src/vs/editor/browser/viewParts/viewLines/viewLine.ts",
     "\t\t\tsb.appendString('px;padding-right:');\n\t\t\tsb.appendString(String(options.verticalScrollbarSize));",
     "السطرُ اليمينيُّ محشوٌّ بعرض شريط التمرير ولو كان مخفيًّا [RTL-7]"),
    ("src/vs/workbench/contrib/codeEditor/browser/suggestEnabledInput/suggestEnabledInput.ts",
     "\t\tcursorWidth: 1,", "مؤشّرُ حقل البحث نقطةٌ، وبقدره الحشوةُ الباقية [RTL-7]"),
]
# ── قيمُ قوائم الإعدادات والشيفرةُ في وصفها باتّجاه محتواها [RTL-7] (القسم 53): لو أعاد المنبعُ تسميةَ عنصرٍ عاد النمطُ معكوسًا بصمت.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/contrib/preferences/browser/settingsWidgets.ts",
     "const valueElement = DOM.append(rowElement, $('.setting-list-value'));\n\t\tconst siblingElement = DOM.append(rowElement, $('.setting-list-sibling'));",
     "نمطُ الاستثناء وشرطُه في عنصريهما [RTL-7]"),
    ("src/vs/workbench/contrib/preferences/browser/settingsWidgets.ts",
     "const keyElement = DOM.append(rowElement, $('.setting-list-object-key'));\n\t\tconst valueElement = DOM.append(rowElement, $('.setting-list-object-value'));",
     "المفتاحُ وقيمتُه في عنصريهما [RTL-7]"),
    ("src/vs/workbench/contrib/preferences/browser/settingsTree.ts",
     "renderedMarkdown.element.classList.add('setting-item-markdown');", "وصفُ الإعداد [RTL-7]"),
    ("src/vs/workbench/contrib/preferences/browser/media/settingsEditor2.css",
     ".monaco-select-box-dropdown-container > .select-box-details-pane > .select-box-description-markdown code {", "وصفُ خيار القائمة [RTL-7]"),
]
# ── إغلاقُ الحوار وحشوةُ رسالته في القشرة اليمينيّة [RTL-9] (القسم 54)، وإطارُ خانة الاختيار في سمات محراب: لو نقل المنبعُ
# الإغلاقَ أو غيّر الحشوة بقيت القاعدةُ تعكس ما لم يعد، ولو غيّر سلسلةَ افتراض الإطار قاس الحارسُ لونًا لا يُرسَم.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/contrib/modernUI/browser/media/notificationsDialogs.css",
     ".modern-ui-notifications-dialogs .monaco-dialog-box .dialog-toolbar-row {\n\tposition: absolute;\n\ttop: var(--vscode-spacing-size80);\n\tright: var(--vscode-spacing-size80);",
     "إغلاقُ الحوار مثبَّتٌ يمينًا [RTL-9]"),
    ("src/vs/workbench/contrib/modernUI/browser/media/notificationsDialogs.css",
     ".dialog-message-container {\n\tpadding-left: var(--vscode-spacing-size80);\n\tpadding-right: var(--vscode-spacing-size200);",
     "حشوةُ رسالة الحوار فيزيائيّة [RTL-9]"),
    ("src/vs/base/browser/ui/toggle/toggle.css",
     ".monaco-custom-toggle.monaco-checkbox {\n\theight: 18px;\n\twidth: 18px;\n\tborder: 1px solid transparent;\n\tborder-radius: 3px;\n\tmargin-right: 9px;\n\tmargin-left: 0px;",
     "فراغُ الخانة يمينَها [RTL-9]"),
    ("src/vs/base/browser/ui/dialog/dialog.css",
     ".monaco-dialog-box:not(.align-vertical) > .dialog-buttons-row > .dialog-buttons {\n\toverflow: hidden;\n\tjustify-content: flex-end;\n\tmargin-left: 67px;",
     "أزرارُ الحوار تحجز جهةَ الأيقونة يسارًا [RTL-9]"),
    ("src/vs/platform/theme/common/colors/inputColors.ts",
     "registerColor('checkbox.border',\n\tselectBorder,", "إطارُ الخانة افتراضُه إطارُ القائمة [RTL-9]"),
    ("src/vs/platform/theme/common/colors/inputColors.ts",
     "registerColor('dropdown.border',\n\t{ dark: selectBackground, light: '#CECECE', hcDark: contrastBorder, hcLight: contrastBorder },",
     "إطارُ القائمة في الداكنة لونُ خلفيّتها [RTL-9]"),
    ("src/vs/platform/theme/common/colors/inputColors.ts",
     "registerColor('checkbox.background',\n\tselectBackground,", "خلفيّةُ الخانة خلفيّةُ القائمة [RTL-9]"),
    ("src/vs/platform/theme/common/colors/inputColors.ts",
     "registerColor('dropdown.background',\n\t{ dark: '#3C3C3C', light: Color.white, hcDark: Color.black, hcLight: Color.white },",
     "خلفيّةُ القائمة [RTL-9]"),
    ("src/vs/platform/theme/common/colors/editorColors.ts",
     "registerColor('editorWidget.background',\n\t{ dark: '#252526', light: '#F3F3F3', hcDark: '#0C141F', hcLight: Color.white },",
     "خلفيّةُ الحوار افتراضًا [RTL-9]"),
    ("src/vs/platform/theme/common/colors/baseColors.ts",
     "registerColor('contrastBorder',\n\t{ light: null, dark: null, hcDark: '#6FC3DF', hcLight: '#0F4A85' },",
     "إطارُ التباين العالي [RTL-9]"),
    ("src/vs/platform/theme/browser/defaultStyles.ts",
     "dialogBackground: asCssVariable(editorWidgetBackground),", "خلفيّةُ الحوار [RTL-9]"),
]
# ── طبقاتُ التحديد والبحث في سمتَي محراب [THM-01] (‏gen_themes.py ‏EDITOR_LAYERS_*): حدودُها في L0
# (‏lint_checks/extensions/mihrab_themes/gen_themes.py) مبنيّةٌ على حقائق من المنبع، عقدٌ لكلٍّ منها. لو تغيّرت واحدةٌ
# لقاس الحارسُ ما لا يُرسَم:
UPSTREAM_CONTRACTS += [
    # التحديدُ يُقاس على المحرّر وحده: السطرُ الحاليّ لا يُرسَم في المتن ما دام تحديدٌ غيرُ فارغ.
    ("src/vs/editor/browser/viewParts/currentLineHighlight/currentLineHighlight.ts",
     "(this._renderLineHighlight === 'line' || this._renderLineHighlight === 'all')\n\t\t\t&& this._selectionIsEmpty",
     "طبقاتُ التحديد: السطرُ الحاليّ يغيب تحت التحديد"),
    # ‏editor.selectionForeground لا يُرسَم إلّا في التباين العالي: فالكودُ فوق التحديد بألوانه، ويقيسه الحارس.
    ("src/vs/editor/browser/viewParts/viewLines/viewLine.ts",
     "if (isHighContrast(options.themeType)) {\n\t\t\t\t\t\tactualInlineDecorations.push(new LineDecoration(startColumn, endColumn, 'inline-selected-text', InlineDecorationType.Regular));",
     "طبقاتُ التحديد: لونُ نصّ التحديد للتباين العالي وحده"),
    # وقاعدةُ لون نصّ التحديد أقوى من قاعدة لون القوس، فتغلب ألوانَ الأزواج: حارسُ التباين العالي يقيسها على المحرّر وحده [THM-01o].
    ("src/vs/editor/browser/viewParts/selections/selections.ts",
     "collector.addRule(`.monaco-editor .view-line span.inline-selected-text { color: ${editorSelectionForegroundColor}; }`);",
     "التباينُ العالي: نصُّ التحديد بلونٍ واحد يغلب ألوانَ الأقواس"),
    # مفتاحا نصّ البحث معكوسان عن وصفهما: نضع لونَ نصّ النتيجة الحاليّة وحده، والبقيّةُ بألوان الكود.
    ("src/vs/editor/contrib/find/browser/findWidget.ts",
     "collector.addRule(`.monaco-editor .findMatchInline { color: ${findMatchForeground}; }`);",
     "نتائجُ البحث: editor.findMatchForeground يلوّن البقيّة"),
    ("src/vs/editor/contrib/find/browser/findWidget.ts",
     "collector.addRule(`.monaco-editor .currentFindMatchInline { color: ${findMatchHighlightForeground}; }`);",
     "نتائجُ البحث: editor.findMatchHighlightForeground يلوّن الحاليّة"),
    # الطرفيّةُ ترث التحديدَ وألوانَ البحث من المحرّر: فنكتبها صراحةً (لا يُضبط فيها لونُ نصّ النتيجة).
    ("src/vs/workbench/contrib/terminal/common/terminalColorRegistry.ts",
     "registerColor('terminal.selectionBackground', editorSelectionBackground,",
     "الطرفيّة: تحديدُها يرث تحديدَ المحرّر"),
    ("src/vs/workbench/contrib/terminal/common/terminalColorRegistry.ts",
     "registerColor('terminal.findMatchBackground', {\n\tdark: editorFindMatch,",
     "الطرفيّة: نتيجةُ بحثها ترث نتيجةَ المحرّر"),
    # ‏[THM-01m] النتيجةُ الحاليّة تُسلَّم إلى xterm بلا مزجٍ بالخلفيّة، وهو يسقط الشفافيّة: تُرسم مُصمَتة. ونصُّها يصحَّح افتراضًا.
    ("src/vs/workbench/contrib/terminal/browser/xterm/xtermTerminal.ts",
     "activeMatchBackground: findMatchBackground?.toString(),",
     "الطرفيّة: نتيجةُ البحث الحاليّة تُسلَّم بلا مزج فتُرسم مُصمَتة [THM-01m]"),
    ("src/vs/workbench/contrib/terminal/browser/xterm/xtermTerminal.ts",
     "matchBackground: terminalBackground ? findMatchHighlightBackground?.blend(terminalBackground).toString() : undefined,",
     "الطرفيّة: بقيّةُ النتائج يمزجها المنبعُ بخلفيّتها [THM-01m]"),
    ("src/vs/workbench/contrib/terminal/common/terminalConfiguration.ts",
     "- 21: White on black or black on white.\"),\n\t\ttype: 'number',\n\t\tdefault: 4.5,\n\t\ttags: ['accessibility']",
     "الطرفيّة: تباينُ النصّ يُصحَّح إلى 4.5 افتراضًا [THM-01m]"),
    # ولونُ نصّ التحديد بلا افتراضٍ في الداكنة والفاتحة: لو صار له لونٌ لغلب ألوانَ الكود التي يقيسها الحارسُ فوق التحديد.
    ("src/vs/platform/theme/common/colors/editorColors.ts",
     "registerColor('editor.selectionForeground',\n\t{ light: null, dark: null,",
     "طبقاتُ التحديد: لا لونَ لنصّ التحديد في السمات العاديّة"),
    # تكراراتُ التحديد بنصف شفافيّتها حين يفقد المحرّرُ التركيز: حدودُ الحارس للمحرّر المركَّز.
    ("src/vs/editor/contrib/wordHighlighter/browser/highlightDecorations.ts",
     "collector.addRule(`.monaco-editor .selectionHighlight { background-color: ${selectionHighlight.transparent(0.5)}; }`);",
     "طبقاتُ التحديد: التكراراتُ تخفت بلا تركيز"),
    # النتيجةُ الحاليّة تُرسَم فوق البقيّة وفوق التحديد: لذلك هي مُصمَتةٌ ونصُّها بالحبر.
    ("src/vs/editor/contrib/find/browser/findDecorations.ts",
     "zIndex: 13,\n\t\tclassName: 'currentFindMatch',\n\t\tinlineClassName: 'currentFindMatchInline',",
     "نتائجُ البحث: الحاليّةُ فوق البقيّة"),
]
# ── ترتيبُ رسم طبقات التحديد والبحث [THM-01d]: يقيس حارسُ L0 (‏lint_checks/extensions/mihrab_themes/gen_themes.py)
# الطبقاتِ حين تجتمع من بياناتٍ (‏tests/static/editor_layer_stacks.json) مرتَّبةٍ كما يرسمها المحرّر، ويرفض تراكبًا لا
# يُرسَم ويطلب كلَّ تراكبٍ يُرسَم. وكلُّ حقيقةٍ بُني عليها الترتيبُ عقدٌ هنا: لو تغيّرت واحدةٌ لقاس الحارسُ تراكبًا لا
# يُرى وترك ما يُرى. وعقودُ «بلا zIndex» تثبت الكتلةَ إلى آخرها، فلا يمرّ zIndex يُضاف في ذيلها.
UPSTREAM_CONTRACTS += [
    ("src/vs/editor/browser/view.ts",
     "contentViewOverlays.addDynamicOverlay(new CurrentLineHighlightOverlay(this._context));\n\t\tcontentViewOverlays.addDynamicOverlay(new SelectionsOverlay(this._context));\n\t\tcontentViewOverlays.addDynamicOverlay(new IndentGuidesOverlay(this._context));\n\t\tcontentViewOverlays.addDynamicOverlay(new DecorationsOverlay(this._context));",
     "ترتيبُ الطبقات: السطرُ الحاليّ ثمّ التحديدُ ثمّ الزخارف"),
    ("src/vs/editor/browser/viewParts/decorations/decorations.ts",
     "decorations = decorations.sort((a, b) => {\n\t\t\tif (a.options.zIndex! < b.options.zIndex!) {",
     "ترتيبُ الطبقات: الزخارفُ بـzIndex أوّلًا"),
    ("src/vs/editor/browser/viewParts/decorations/decorations.ts",
     "const aClassName = a.options.className!;\n\t\t\tconst bClassName = b.options.className!;\n\n\t\t\tif (aClassName < bClassName) {\n\t\t\t\treturn -1;",
     "ترتيبُ الطبقات: الزخارفُ المتساويةُ في zIndex تُرتَّب باسم الصنف"),
    ("src/vs/editor/common/model/textModel.ts",
     "this.zIndex = options.zIndex || 0;",
     "ترتيبُ الطبقات: زخرفةٌ بلا zIndex مرتبتُها 0"),
    ("src/vs/editor/contrib/find/browser/findDecorations.ts",
     "description: 'find-match',\n\t\tstickiness: TrackedRangeStickiness.NeverGrowsWhenTypingAtEdges,\n\t\tzIndex: 10,\n\t\tclassName: 'findMatch',",
     "ترتيبُ الطبقات: بقيّةُ النتائج فوق تكرار التحديد وتظليل الكلمة"),
    ("src/vs/editor/contrib/find/browser/findDecorations.ts",
     "description: 'find-match-no-overview',\n\t\tstickiness: TrackedRangeStickiness.NeverGrowsWhenTypingAtEdges,\n\t\tclassName: 'findMatch',\n\t\tshowIfCollapsed: true\n\t});",
     "ترتيبُ الطبقات: فوق ألف نتيجةٍ تفقد بقيّةُ النتائج zIndex (العقدُ يغطّي الكتلةَ إلى آخرها)"),
    ("src/vs/editor/contrib/find/browser/findDecorations.ts",
     "if (findMatches.length > 1000) {",
     "ترتيبُ الطبقات: حدُّ الألف نتيجة"),
    ("src/vs/editor/contrib/find/browser/findDecorations.ts",
     "findMatchesOptions = FindDecorations._FIND_MATCH_NO_OVERVIEW_DECORATION;",
     "ترتيبُ الطبقات: فوق حدّ الألف تُستعمل زخرفةُ البقيّة بلا zIndex"),
    ("src/vs/editor/contrib/wordHighlighter/browser/highlightDecorations.ts",
     "description: 'word-highlight-strong',\n\tstickiness: TrackedRangeStickiness.NeverGrowsWhenTypingAtEdges,\n\tclassName: 'wordHighlightStrong',\n\toverviewRuler: {\n\t\tcolor: themeColorFromId(overviewRulerWordHighlightStrongForeground),\n\t\tposition: OverviewRulerLane.Center\n\t},\n\tminimap: {\n\t\tcolor: themeColorFromId(minimapSelectionOccurrenceHighlight),\n\t\tposition: MinimapPosition.Inline\n\t},\n});",
     "ترتيبُ الطبقات: تظليلُ الكلمة (موضعُ كتابة) بلا zIndex (العقدُ يغطّي الكتلةَ إلى آخرها)"),
    ("src/vs/editor/contrib/wordHighlighter/browser/highlightDecorations.ts",
     "description: 'word-highlight-text',\n\tstickiness: TrackedRangeStickiness.NeverGrowsWhenTypingAtEdges,\n\tclassName: 'wordHighlightText',\n\toverviewRuler: {\n\t\tcolor: themeColorFromId(overviewRulerWordHighlightTextForeground),\n\t\tposition: OverviewRulerLane.Center\n\t},\n\tminimap: {\n\t\tcolor: themeColorFromId(minimapSelectionOccurrenceHighlight),\n\t\tposition: MinimapPosition.Inline\n\t},\n});",
     "ترتيبُ الطبقات: تظليلُ الكلمة (نصّيّ) بلا zIndex (العقدُ يغطّي الكتلةَ إلى آخرها)"),
    ("src/vs/editor/contrib/wordHighlighter/browser/highlightDecorations.ts",
     "description: 'selection-highlight-overview',\n\tstickiness: TrackedRangeStickiness.NeverGrowsWhenTypingAtEdges,\n\tclassName: 'selectionHighlight',\n\toverviewRuler: {\n\t\tcolor: themeColorFromId(overviewRulerSelectionHighlightForeground),\n\t\tposition: OverviewRulerLane.Center\n\t},\n\tminimap: {\n\t\tcolor: themeColorFromId(minimapSelectionOccurrenceHighlight),\n\t\tposition: MinimapPosition.Inline\n\t},\n});",
     "ترتيبُ الطبقات: تكرارُ التحديد بلا zIndex (العقدُ يغطّي الكتلةَ إلى آخرها)"),
    ("src/vs/editor/contrib/wordHighlighter/browser/highlightDecorations.ts",
     "description: 'selection-highlight',\n\tstickiness: TrackedRangeStickiness.NeverGrowsWhenTypingAtEdges,\n\tclassName: 'selectionHighlight',\n});",
     "ترتيبُ الطبقات: تكرارُ التحديد بلا مسطرةٍ وبلا zIndex (العقدُ يغطّي الكتلةَ إلى آخرها)"),
    ("src/vs/editor/contrib/wordHighlighter/browser/highlightDecorations.ts",
     "description: 'word-highlight',\n\tstickiness: TrackedRangeStickiness.NeverGrowsWhenTypingAtEdges,\n\tclassName: 'wordHighlight',\n\toverviewRuler: {\n\t\tcolor: themeColorFromId(overviewRulerWordHighlightForeground),\n\t\tposition: OverviewRulerLane.Center\n\t},\n\tminimap: {\n\t\tcolor: themeColorFromId(minimapSelectionOccurrenceHighlight),\n\t\tposition: MinimapPosition.Inline\n\t},\n});",
     "ترتيبُ الطبقات: تظليلُ الكلمة (موضعُ قراءة) بلا zIndex (العقدُ يغطّي الكتلةَ إلى آخرها)"),
    ("src/vs/editor/contrib/multicursor/browser/multicursor.ts",
     "// do not overlap with selection (issue #64 and #512)\n\t\tconst matches: Range[] = [];\n\t\tfor (let i = 0, j = 0, len = allMatches.length, lenJ = selections.length; i < len;) {\n\t\t\tconst match = allMatches[i];\n\n\t\t\tif (j >= lenJ) {\n\t\t\t\t// finished all editor selections\n\t\t\t\tmatches.push(match);\n\t\t\t\ti++;\n\t\t\t} else {\n\t\t\t\tconst cmp = Range.compareRangesUsingStarts(match, selections[j]);\n\t\t\t\tif (cmp < 0) {\n\t\t\t\t\t// match is before sel\n\t\t\t\t\tif (selections[j].isEmpty() || !Range.areIntersecting(match, selections[j])) {\n\t\t\t\t\t\tmatches.push(match);\n\t\t\t\t\t}\n\t\t\t\t\ti++;\n\t\t\t\t} else if (cmp > 0) {\n\t\t\t\t\t// sel is before match\n\t\t\t\t\tj++;\n\t\t\t\t} else {\n\t\t\t\t\t// sel is equal to match\n\t\t\t\t\ti++;",
     "ترتيبُ الطبقات: تكرارُ التحديد لا يقع على التحديد (يُسقط ما يتقاطع معه وما يساويه)"),
    ("src/vs/editor/contrib/multicursor/browser/multicursor.ts",
     "if (r.currentMatch) {\n\t\t\t// This is an empty selection\n\t\t\t// Do not interfere with semantic word highlighting in the no selection case\n\t\t\treturn null;",
     "ترتيبُ الطبقات: تكرارُ التحديد لا يُرسَم بلا تحديد، فلا يقع على السطر الحاليّ"),
    ("src/vs/editor/contrib/multicursor/browser/multicursor.ts",
     "if (findStateSearchString === mySearchString && r.matchCase === findState.matchCase && r.wholeWord === findState.wholeWord && !findState.isRegex) {\n\t\t\t\treturn null;",
     "ترتيبُ الطبقات: تكرارُ التحديد يُرسَم مع البحث إن اختلف نصُّه"),
    ("src/vs/editor/contrib/wordHighlighter/browser/wordHighlighter.ts",
     "// The selection must be inside a word or surround one word at most\n\t\t\tif (!word || word.startColumn > startColumn || word.endColumn < endColumn) {",
     "ترتيبُ الطبقات: تظليلُ الكلمة فوق تحديدٍ داخل كلمة"),
    ("src/vs/editor/contrib/wordHighlighter/browser/highlightDecorations.css",
     ".monaco-editor .focused .selectionHighlight {\n\tbackground-color: var(--vscode-editor-selectionHighlightBackground);",
     "ترتيبُ الطبقات: تكرارُ التحديد بشفافيّته كاملةً في المحرّر المركَّز"),
]
# ── تطابقُ القوس [THM-01f]: تعبئتُه شفّافة في سمتَينا والإطارُ وحده يُري القوسين؛ ويقيس حارسُ L0
# (‏lint_checks/extensions/mihrab_themes/gen_themes.py) الإطارَ فوق المحرّر والسطر الحاليّ والتحديد، وحرفَ القوس فوق تعبئته.
# والحقائقُ التي بُني عليها ذلك عقودٌ هنا: لو تغيّرت واحدةٌ لقاس الحارسُ ما لا يُرسَم.
UPSTREAM_CONTRACTS += [
    ("src/vs/editor/contrib/bracketMatching/browser/bracketMatching.css",
     ".monaco-editor .bracket-match {\n\tbox-sizing: border-box;\n\tbackground-color: var(--vscode-editorBracketMatch-background);\n\tborder: 1px solid var(--vscode-editorBracketMatch-border);\n}",
     "تطابقُ القوس: تعبئةٌ وإطارٌ 1px داخل مربّع الحرف"),
    ("src/vs/editor/contrib/bracketMatching/browser/bracketMatching.ts",
     "description: 'bracket-match-overview',\n\t\tstickiness: TrackedRangeStickiness.NeverGrowsWhenTypingAtEdges,\n\t\tclassName: 'bracket-match',\n\t\tinlineClassName: 'bracket-match-inline',\n\t\toverviewRuler: {\n\t\t\tcolor: themeColorFromId(overviewRulerBracketMatchForeground),\n\t\t\tposition: OverviewRulerLane.Center\n\t\t}\n\t});",
     "ترتيبُ الطبقات: تطابقُ القوس بلا zIndex، وصنفُه bracket-match أوّلُ الأصناف أبجديًّا فيُرسَم تحت بقيّة الزخارف (العقدُ يغطّي الكتلةَ إلى آخرها)"),
    ("src/vs/editor/contrib/bracketMatching/browser/bracketMatching.ts",
     "description: 'bracket-match-no-overview',\n\t\tstickiness: TrackedRangeStickiness.NeverGrowsWhenTypingAtEdges,\n\t\tclassName: 'bracket-match',\n\t\tinlineClassName: 'bracket-match-inline'\n\t});",
     "ترتيبُ الطبقات: تطابقُ القوس بلا مسطرةٍ وبلا zIndex (العقدُ يغطّي الكتلةَ إلى آخرها)"),
    ("src/vs/editor/contrib/bracketMatching/browser/bracketMatching.ts",
     "if (selection.isEmpty()) {\n\t\t\t\t// will bracket match a cursor only if the selection is collapsed",
     "تطابقُ القوس: لا يُطابَق إلّا عند مؤشّرٍ بلا تحديد، فالقوسُ داخل تحديدٍ لا يقع إلّا بمؤشّرين"),
    ("src/vs/editor/contrib/bracketMatching/browser/bracketMatching.ts",
     "collector.addRule(`.monaco-editor .bracket-match-inline { color: ${bracketMatchForeground} !important; }`);",
     "تطابقُ القوس: لونُ حرفه (editorBracketMatch.foreground) لا نكتبه، فالحرفُ بألوان الأزواج التي يقيسها الحارس"),
]
# ── محرّرُ الفروق [THM-01h]: يقيس حارسُ L0 (‏_diff_editor في lint_checks/extensions/mihrab_themes/gen_themes.py) الكودَ والتحديدَ تحت
# لونَي المضاف والمحذوف بترتيب رسمهما: كاملُ السطر أوّلًا ثمّ العاديّ، وداخلَ كلٍّ باسم الصنف (‏char- قبل line-). وعقودُ
# «بلا zIndex» تثبت الكتلةَ إلى آخرها.
UPSTREAM_CONTRACTS += [
    ("src/vs/editor/browser/widget/diffEditor/registrations.contribution.ts",
     "export const diffLineAddDecorationBackground = ModelDecorationOptions.register({\n\tclassName: 'line-insert',\n\tdescription: 'line-insert',\n\tisWholeLine: true,\n\tmarginClassName: 'gutter-insert',\n});",
     "محرّرُ الفروق: سطرُ المضاف كاملُ السطر وبلا zIndex"),
    ("src/vs/editor/browser/widget/diffEditor/registrations.contribution.ts",
     "export const diffLineAddDecorationBackgroundWithIndicator = ModelDecorationOptions.register({\n\tclassName: 'line-insert',\n\tdescription: 'line-insert',\n\tisWholeLine: true,\n\tlinesDecorationsClassName: 'insert-sign ' + ThemeIcon.asClassName(diffInsertIcon),\n\tmarginClassName: 'gutter-insert',\n});",
     "محرّرُ الفروق: سطرُ المضاف بعلامته كاملُ السطر وبلا zIndex"),
    ("src/vs/editor/browser/widget/diffEditor/registrations.contribution.ts",
     "export const diffWholeLineAddDecoration = ModelDecorationOptions.register({\n\tclassName: 'char-insert',\n\tdescription: 'char-insert',\n\tisWholeLine: true,\n});",
     "محرّرُ الفروق: نصُّ المضاف كلِّه كاملُ السطر، فيُرسَم تحت لون سطره"),
    ("src/vs/editor/browser/widget/diffEditor/registrations.contribution.ts",
     "export const diffAddDecoration = ModelDecorationOptions.register({\n\tclassName: 'char-insert',\n\tdescription: 'char-insert',\n\tshouldFillLineOnLineBreak: true,\n});",
     "محرّرُ الفروق: نصُّ المضاف داخل السطر عاديّ، فيُرسَم فوق لون سطره"),
    ("src/vs/editor/browser/widget/diffEditor/style.css",
     ".monaco-editor .line-insert, .monaco-diff-editor .line-insert {\n\tbackground-color: var(--vscode-diffEditor-insertedLineBackground, ",
     "محرّرُ الفروق: لونُ سطر المضاف"),
    ("src/vs/editor/browser/widget/diffEditor/style.css",
     ".monaco-editor .char-insert, .monaco-diff-editor .char-insert {\n\tbackground-color: var(--vscode-diffEditor-insertedTextBackground);",
     "محرّرُ الفروق: لونُ نصّ المضاف"),
    ("src/vs/platform/theme/common/colors/editorColors.ts",
     "registerColor('diffEditor.insertedTextBorder',\n\t{ dark: null, light: null,",
     "محرّرُ الفروق: المضاف بلا إطارٍ في السمات العاديّة"),
    ("src/vs/editor/browser/widget/diffEditor/registrations.contribution.ts",
     "export const diffLineDeleteDecorationBackground = ModelDecorationOptions.register({\n\tclassName: 'line-delete',\n\tdescription: 'line-delete',\n\tisWholeLine: true,\n\tmarginClassName: 'gutter-delete',\n});",
     "محرّرُ الفروق: سطرُ المحذوف كاملُ السطر وبلا zIndex"),
    ("src/vs/editor/browser/widget/diffEditor/registrations.contribution.ts",
     "export const diffLineDeleteDecorationBackgroundWithIndicator = ModelDecorationOptions.register({\n\tclassName: 'line-delete',\n\tdescription: 'line-delete',\n\tisWholeLine: true,\n\tlinesDecorationsClassName: 'delete-sign ' + ThemeIcon.asClassName(diffRemoveIcon),\n\tmarginClassName: 'gutter-delete',\n});",
     "محرّرُ الفروق: سطرُ المحذوف بعلامته كاملُ السطر وبلا zIndex"),
    ("src/vs/editor/browser/widget/diffEditor/registrations.contribution.ts",
     "export const diffWholeLineDeleteDecoration = ModelDecorationOptions.register({\n\tclassName: 'char-delete',\n\tdescription: 'char-delete',\n\tisWholeLine: true,\n});",
     "محرّرُ الفروق: نصُّ المحذوف كلِّه كاملُ السطر، فيُرسَم تحت لون سطره"),
    ("src/vs/editor/browser/widget/diffEditor/registrations.contribution.ts",
     "export const diffDeleteDecoration = ModelDecorationOptions.register({\n\tclassName: 'char-delete',\n\tdescription: 'char-delete',\n\tshouldFillLineOnLineBreak: true,\n});",
     "محرّرُ الفروق: نصُّ المحذوف داخل السطر عاديّ، فيُرسَم فوق لون سطره"),
    ("src/vs/editor/browser/widget/diffEditor/style.css",
     ".monaco-editor .line-delete, .monaco-diff-editor .line-delete {\n\tbackground-color: var(--vscode-diffEditor-removedLineBackground, ",
     "محرّرُ الفروق: لونُ سطر المحذوف"),
    ("src/vs/editor/browser/widget/diffEditor/style.css",
     ".monaco-editor .char-delete, .monaco-diff-editor .char-delete, .monaco-editor .inline-deleted-text {\n\tbackground-color: var(--vscode-diffEditor-removedTextBackground);",
     "محرّرُ الفروق: لونُ نصّ المحذوف"),
    ("src/vs/platform/theme/common/colors/editorColors.ts",
     "registerColor('diffEditor.removedTextBorder',\n\t{ dark: null, light: null,",
     "محرّرُ الفروق: المحذوف بلا إطارٍ في السمات العاديّة"),
    ("src/vs/editor/browser/widget/diffEditor/components/diffEditorDecorations.ts",
     "if (m.lineRangeMapping.modified.isEmpty || m.lineRangeMapping.original.isEmpty) {\n\t\t\t\t\tif (!m.lineRangeMapping.original.isEmpty) {\n\t\t\t\t\t\toriginalDecorations.push({ range: m.lineRangeMapping.original.toInclusiveRange()!, options: diffWholeLineDeleteDecoration });\n\t\t\t\t\t}\n\t\t\t\t\tif (!m.lineRangeMapping.modified.isEmpty) {\n\t\t\t\t\t\tmodifiedDecorations.push({ range: m.lineRangeMapping.modified.toInclusiveRange()!, options: diffWholeLineAddDecoration });",
     "محرّرُ الفروق: ما أُضيف كلُّه أو حُذف كلُّه يأخذ لونَ النصّ كاملَ السطر مع لون سطره"),
    ("src/vs/platform/theme/common/colors/editorColors.ts",
     "registerColor('diffEditorOverview.insertedForeground',\n\tnull,",
     "محرّرُ الفروق: مفتاحُ علامة المضاف في المسطرة، وبلا قيمةٍ في المنبع"),
    ("src/vs/platform/theme/common/colors/editorColors.ts",
     "registerColor('diffEditorOverview.removedForeground',\n\tnull,",
     "محرّرُ الفروق: مفتاحُ علامة المحذوف في المسطرة، وبلا قيمةٍ في المنبع"),
    ("src/vs/editor/browser/widget/diffEditor/style.css",
     "background-color: var(--vscode-diffEditorGutter-insertedLineBackground, var(--vscode-diffEditor-insertedLineBackground), var(--vscode-diffEditor-insertedTextBackground));",
     "محرّرُ الفروق: هامشُ المضاف بلا مفتاحه لا يتلوّن (البديلُ بفاصلتين يبطل)؛ إن أُصلح نزلت أرقامُ الأسطر"),
    ("src/vs/editor/browser/widget/diffEditor/style.css",
     "background-color: var(--vscode-diffEditorGutter-removedLineBackground, var(--vscode-diffEditor-removedLineBackground), var(--vscode-diffEditor-removedTextBackground));",
     "محرّرُ الفروق: هامشُ المحذوف بلا مفتاحه لا يتلوّن (البديلُ بفاصلتين يبطل)؛ إن أُصلح نزلت أرقامُ الأسطر"),
    # ‏علاماتُ التغطية: أربعةُ مفاتيحَ تكتبها السمتان، لو تغيّر اسمُها عادت العلامةُ تُشتقّ من لونَي النصّ الخفيفين.
    ("src/vs/workbench/contrib/testing/browser/theme.ts",
     "registerColor('testing.coveredGutterBackground', {\n\tdark: transparent(diffInserted, 0.6),",
     "تغطيةُ الاختبارات: علامةُ المغطّى في الهامش"),
    ("src/vs/workbench/contrib/testing/browser/theme.ts",
     "registerColor('testing.uncoveredGutterBackground', {\n\tdark: transparent(diffRemoved, 1.5),",
     "تغطيةُ الاختبارات: علامةُ غير المغطّى في الهامش"),
    ("src/vs/workbench/contrib/testing/browser/theme.ts",
     "registerColor('testing.coveredMinimapBackground', {\n\tdark: transparent(diffInserted, 0.6),",
     "تغطيةُ الاختبارات: علامةُ المغطّى في الخريطة المصغّرة"),
    ("src/vs/workbench/contrib/testing/browser/theme.ts",
     "registerColor('testing.uncoveredMinimapBackground', {\n\tdark: transparent(diffRemoved, 1.5),",
     "تغطيةُ الاختبارات: علامةُ غير المغطّى في الخريطة المصغّرة"),
]
# ── شريطا السطر [THM-01c]: ‏rangeHighlight (يضعه البحثُ على سطر النتيجة الحاليّة، و«اذهب إلى سطر» والمخطّطُ ونتائجُ البحث
# في الملفّات) وfindScope (البحثُ في التحديد). يرتّبهما حارسُ L0 (‏lint_checks/extensions/mihrab_themes/gen_themes.py) تحت
# الزخارف كلّها ويقيسهما بلونَي سمتَينا ‏[THM-01c-2]، ولونُ المنبع (‏editor_layer_stacks.json ‏`upstream`) مرجعُ النزول في ‏_line_bands. وأنّ كلَّ زخرفةٍ
# بالصنفين كاملةُ السطر جردٌ لا عقد (‏tests/apply/vscodium_tree.py ‏range_class_inventory): موضعٌ جديدٌ يُرى بلا تعديلٍ هنا.
UPSTREAM_CONTRACTS += [
    ("src/vs/editor/common/core/editorColorRegistry.ts",
     "registerColor('editor.rangeHighlightBackground', { dark: '#ffffff0b', light: '#fdff0033', hcDark: null, hcLight: null }",
     "شريطا السطر: لونُ rangeHighlight في المنبع (مرجعُ الحارس للنزول)"),
    ("src/vs/editor/common/core/editorColorRegistry.ts",
     "registerColor('editor.rangeHighlightBorder', { dark: null, light: null,",
     "شريطا السطر: rangeHighlight بلا إطارٍ في السمات العاديّة"),
    ("src/vs/platform/theme/common/colors/editorColors.ts",
     "registerColor('editor.findRangeHighlightBackground',\n\t{ dark: '#3a3d4166', light: '#b4b4b44d', hcDark: null, hcLight: null }",
     "شريطا السطر: لونُ findScope في المنبع (مرجعُ الحارس للنزول)"),
    ("src/vs/platform/theme/common/colors/editorColors.ts",
     "registerColor('editor.findRangeHighlightBorder',\n\t{ dark: null, light: null,",
     "شريطا السطر: findScope بلا إطارٍ في السمات العاديّة"),
    ("src/vs/editor/browser/widget/codeEditor/editor.css",
     ".monaco-editor .rangeHighlight {\n\tbackground-color: var(--vscode-editor-rangeHighlightBackground);",
     "شريطا السطر: الصنفُ rangeHighlight بلون editor.rangeHighlightBackground"),
    ("src/vs/editor/contrib/find/browser/findWidget.css",
     ".monaco-editor .findScope {\n\tbackground-color: var(--vscode-editor-findRangeHighlightBackground);",
     "شريطا السطر: الصنفُ findScope بلون editor.findRangeHighlightBackground"),
    ("src/vs/editor/browser/viewParts/decorations/decorations.ts",
     "// Render first whole line decorations and then regular decorations\n\t\tthis._renderWholeLineDecorations(ctx, decorations, output);\n\t\tthis._renderNormalDecorations(ctx, decorations, output);",
     "ترتيبُ الطبقات: ما هو كاملُ السطر يُرسَم تحت الزخارف العاديّة كلّها"),
    ("src/vs/editor/common/model/textModel.ts",
     "this.isWholeLine = options.isWholeLine || false;",
     "ترتيبُ الطبقات: زخرفةٌ بلا isWholeLine ليست كاملةَ السطر (فالجردُ يطلب العلَم صراحةً)"),
    ("src/vs/editor/contrib/find/browser/findDecorations.ts",
     "this._rangeHighlightDecorationId = changeAccessor.addDecoration(rng, FindDecorations._RANGE_HIGHLIGHT_DECORATION);",
     "شريطا السطر: البحثُ يضع rangeHighlight على سطر النتيجة الحاليّة في كلّ تنقّل"),
    ("src/vs/workbench/browser/codeeditor.ts",
     "private createRangeHighlightDecoration(isWholeLine: boolean = true): ModelDecorationOptions {\n\t\treturn (isWholeLine ? RangeHighlightDecorations._WHOLE_LINE_RANGE_HIGHLIGHT : RangeHighlightDecorations._RANGE_HIGHLIGHT);",
     "شريطا السطر: highlightRange كاملُ السطر ما لم يمرّر مستدعٍ isWholeLine — وعليه يقوم استثناءُ RANGE_NOT_WHOLE الوحيد"),
]
# ── إطارُ التركيز [THM-01j] (رقعةُ 044): اللونُ الذي تعيده الرقعةُ هو لونُ القاعدتين الأصليّتين. لو اختار المنبعُ غيرَه لخالفته نسخةُ VSCodium.
UPSTREAM_CONTRACTS += [
    ("src/vs/editor/contrib/find/browser/findWidget.css",
     ".monaco-editor .find-widget .monaco-inputbox.synthetic-focus {\n\toutline: 1px solid -webkit-focus-ring-color;\n\toutline-offset: -1px;\n\toutline-color: var(--vscode-focusBorder);",
     "إطارُ حقل البحث عند التركيز بلون focusBorder في القاعدة الأصليّة [THM-01j]"),
    ("src/vs/workbench/browser/media/style.css",
     "outline: 1px solid; /* we still need to handle the empty tree or no focus item case */\n\toutline-width: 1px;\n\toutline-style: solid;\n\toutline-offset: -1px;\n\toutline-color: var(--vscode-focusBorder);",
     "إطارُ القائمة الفارغة عند التركيز بلون focusBorder في القاعدة الأصليّة [THM-01j]"),
]
# ── حافّةُ مربّع البحث والخيارُ المفعَّل ومقبضُ التمرير [THM-01k]: قاعدةُ ورقة الهويّة تكمّل حافّةَ المنبع (بلون widget.border إن كُتب،
# ثمّ contrastBorder، وإلّا editorWidget.border)، وألوانُ السمتين
# مكتوبةٌ لما يقرؤه المنبعُ هنا. لو صار إطارُ الخيار مشتقًّا من focusBorder لزال سببُ كتابته في السمة وأداةِ اللون.
UPSTREAM_CONTRACTS += [
    ("src/vs/editor/contrib/find/browser/findWidget.css",
     "\tborder: 1px solid var(--vscode-widget-border);\n\tborder-radius: var(--vscode-cornerRadius-large);\n\tbackground-color: var(--vscode-editorWidget-background);\n}\n\n.monaco-reduce-motion .monaco-editor .find-widget {",
     "حافّةُ مربّع البحث في المحرّر بلون widget.border الذي بلا افتراض [THM-01k]"),
    ("src/vs/workbench/contrib/codeEditor/browser/find/simpleFindWidget.css",
     ".monaco-workbench .simple-find-part {\n\tvisibility: hidden;", "صنفُ مربّع البحث في الطرفيّة [THM-01k]"),
    ("src/vs/workbench/contrib/codeEditor/browser/find/simpleFindWidget.css",
     "\tborder: 1px solid var(--vscode-widget-border);\n\tborder-bottom-left-radius: 4px;",
     "حافّةُ مربّع البحث في الطرفيّة بلون widget.border [THM-01k]"),
    ("src/vs/workbench/contrib/codeEditor/browser/find/simpleFindWidget.ts",
     "this._innerDomNode = document.createElement('div');\n\t\tthis._innerDomNode.classList.add('simple-find-part');",
     "مربّعُ البحث المشتركُ عنصرُ div كما في محدِّد القسم 36 [THM-01k]"),
    ("src/vs/workbench/contrib/browserView/electron-browser/media/browser.css",
     "\t\t.simple-find-part {\n\t\t\tborder-radius: 0;\n\t\t\tborder: none;",
     "المتصفّحُ المدمج يلغي حافّةَ مربّع البحث عمدًا، وقاعدتُنا دونه قوّةً [THM-01k]"),
    ("src/vs/editor/contrib/find/browser/findWidget.ts",
     "const hcBorder = theme.getColor(contrastBorder);\n\tif (hcBorder) {\n\t\tcollector.addRule(`.monaco-editor .find-widget { border: 1px solid ${hcBorder}; }`);",
     "المنبعُ يرسم حافّةَ مربّع البحث بلون contrastBorder إن كُتب، وقاعدتُنا تُبقيه [THM-01k]"),
    ("src/vs/platform/theme/common/colors/editorColors.ts",
     "registerColor('editorWidget.border',\n\t{ dark: transparent(editorWidgetForeground, 0.2), light: transparent(editorWidgetForeground, 0.2),",
     "لونُ حافّة مربّع البحث: خُمسُ لون نصّ اللوحة، والسمتان لا تكتبانه [THM-01k]"),
    ("src/vs/platform/theme/common/colors/editorColors.ts",
     "registerColor('editorWidget.foreground',\n\tforeground,", "لونُ نصّ اللوحة هو foreground، ومنه تُقاس الحافّة [THM-01k]"),
    ("src/vs/platform/theme/common/colors/inputColors.ts",
     "registerColor('inputOption.activeBorder',\n\t{ dark: '#007ACC', light: '#007ACC',",
     "إطارُ الخيار المفعَّل أزرقُ ثابتٌ في المنبع لا مشتقٌّ من focusBorder [THM-01k]"),
    ("src/vs/platform/theme/common/colors/inputColors.ts",
     "registerColor('inputOption.activeBackground',\n\t{ dark: transparent(focusBorder, 0.4), light: transparent(focusBorder, 0.2),",
     "تعبئةُ الخيار المفعَّل تتبع focusBorder فلا تُكتب [THM-01k]"),
    ("src/vs/base/browser/ui/scrollbar/media/scrollbars.css",
     ".monaco-scrollable-element > .scrollbar > .slider.active {\n\tbackground: var(--vscode-scrollbarSlider-activeBackground);",
     "لونُ المقبض لحظةَ السحب من scrollbarSlider.activeBackground [THM-01k]"),
]
# ── تنزيلُ أنواع TypeScript مطفأٌ افتراضًا [DEF-01]: ‏`typescript.disableAutomaticTypeAcquisition` = true و
# ‏`js/ts.tsserver.automaticTypeAcquisition.enabled` = false في extensions/mihrab-shell/package.json. لا مرقِّعَ يمسّه:
# القديمُ يطفئ لأنّ المنبعَ يرجع إليه ما لم يضبط المستخدمُ الموحَّد، فلو أسقط المنبعُ الرجوعَ أو صار الإطفاءُ لا يبلغ
# tsserver لعاد npm يُنزِّل الأنواعَ بلا سؤالٍ بصمت. ويقيس L0 (‏_type_acquisition_default في
# ‏lint_checks/extensions/mihrab_shell/package_json.py) تعريفَ المفتاحين وقبولَ افتراضهما وغيابَ المفتاح الوسيط في
# الملفّات التي يسمّيها `reads=` فيه.
UPSTREAM_CONTRACTS += [
    ("extensions/typescript-language-features/src/configuration/configuration.ts",
     "const enabled = readUnifiedConfig<boolean | undefined>('tsserver.automaticTypeAcquisition.enabled', undefined, "
     "{ fallbackSection: 'typescript' });",
     "تنزيلُ الأنواع: المفتاحُ الموحَّد يُقرأ أوّلًا، فإعدادُ المستخدم يغلب"),
    ("extensions/typescript-language-features/src/configuration/configuration.ts",
     "return configuration.get<boolean>('typescript.disableAutomaticTypeAcquisition', false);",
     "تنزيلُ الأنواع: الرجوعُ إلى المفتاح القديم الذي تطفئه قشرةُ محراب"),
    ("extensions/typescript-language-features/src/utils/configuration.ts",
     "export const unifiedConfigSection = 'js/ts';", "تنزيلُ الأنواع: قسمُ المفتاح الموحَّد js/ts"),
    ("extensions/typescript-language-features/src/utils/configuration.ts",
     "typeof inspect.globalValue !== 'undefined'", "تنزيلُ الأنواع: الموحَّدُ في إعدادات المستخدم يُعَدّ ضبطًا، فيغلب افتراضَنا"),
    ("extensions/typescript-language-features/src/tsServer/spawner.ts",
     "if (configuration.disableAutomaticTypeAcquisition || kind === TsServerProcessKind.Syntax || "
     "kind === TsServerProcessKind.Diagnostics) {\n\t\t\targs.push('--disableAutomaticTypingAcquisition');",
     "تنزيلُ الأنواع: الإطفاءُ يبلغ tsserver"),
]
# ── عنوانُ بطاقة الجولة يلتفّ في القشرة اليمينيّة [RTL-12] (القسم 55): القاعدةُ تُبطل قصَّ المنبع؛ فلو كفّ عنه أو نقله
# إلى عنصرٍ آخر بقيت تُبطل ما لم يعد، أو عاد القصُّ من حيث لا تراه.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/contrib/welcomeGettingStarted/browser/media/gettingStarted.css",
     ".gettingStartedSlideCategories .category-title {\n\tmargin: 4px 0 4px;\n\tfont-size: var(--vscode-bodyFontSize);\n"
     "\tfont-weight: var(--vscode-fontWeight-semiBold);\n\ttext-align: left;\n\tdisplay: inline-block;\n\toverflow: hidden;\n"
     "\ttext-overflow: ellipsis;\n\twhite-space: nowrap;",
     "عنوانُ بطاقة الجولة يُقصّ في سطرٍ واحد [RTL-12]"),
    ("src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStarted.ts",
     "$('h3.category-title.max-lines-3'", "سقفُ العنوان ثلاثةُ أسطرٍ بصنفه [RTL-12]"),
]
# ── بطاقةُ خطوة الجولة [T461] (القسم 61) وترويسةُ الترحيب [T462] (القسم 17ب في ورقة الهويّة): القاعدتان تُبطلان قصًّا يفرضه
# المنبعُ بهذه القيم؛ فلو غيّرها بقيتا تُصلحان ما لم يعد، أو عاد القصُّ من حيث لا تراه.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/contrib/welcomeGettingStarted/browser/media/gettingStarted.css",
     ".getting-started-step .shortcut-message {\n\tdisplay: flex;\n\tcolor: var(--vscode-descriptionForeground);\n"
     "\tfont-size: 12px;\n\tmargin-top: 12px;\n\twhite-space: pre;",
     "سطرُ الاختصار في خطوة الجولة لا يلتفّ [T461]"),
    ("src/vs/workbench/contrib/welcomeGettingStarted/browser/media/gettingStarted.css",
     ".getting-started-step {\n\tdisplay: flex;\n\twidth: 100%;\n\toverflow: hidden;", "بطاقةُ الخطوة تقصّ ما زاد [T461]"),
    ("src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStarted.ts",
     "const stepDescription = $('.step-container', {},", "محتوى بطاقة الخطوة بصنفه [T461]"),
    # الرقعةُ 058 تجد القائمةَ بصنفها البعيد عن سياقها، وتسكت إن لم تجدها.
    ("src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStarted.ts",
     "'.getting-started-detail-container', { 'role': 'list' },", "قائمةُ الخطوات بصنفها، تمرّرها الرقعة 058 [T461]"),
    ("src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStarted.ts",
     "this.detailsScrollbar.value = new DomScrollableElement(stepsContainer,", "القائمةُ نفسُها هي التي تُمرَّر [T461]"),
    ("src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStarted.ts",
     "stepListContainer,\n\t\t\t$('.done-next-container', {},", "روابطُ آخر القائمة بصنفها، تُظهرها الرقعة 058 مع الخطوة الأخيرة [T461]"),
    ("src/vs/workbench/contrib/welcomeGettingStarted/browser/media/gettingStarted.css",
     "grid-template-rows: 25% minmax(min-content, auto) min-content;", "صفُّ ترويسة الترحيب ربعُ الصفحة [T462]"),
    ("src/vs/workbench/contrib/welcomeGettingStarted/browser/media/gettingStarted.css",
     ".gettingStartedCategoriesContainer > .header {\n\tgrid-area: header;\n\talign-self: end;",
     "ترويسةُ الترحيب في أسفل صفّها [T462]"),
    ("src/vs/workbench/contrib/welcomeGettingStarted/browser/gettingStarted.ts",
     "this.container.classList.toggle('height-constrained', size.height <= 600);", "الصفحةُ القصيرةُ بصنفها [T462]"),
]
# ── تسميةُ مركز الأوامر [RTL-14] (القسم 56): القاعدةُ تنقل حشوةَ الوضع المختصر إلى جهة البداية؛ فلو غيّر المنبعُ
# قيمتَها أو جهتَها، أو كفّ عن جعل الوضع المختصر افتراضًا، بقيت تعكس ما لم يعد.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/browser/parts/titlebar/media/titlebarpart.css",
     ".command-center-quick-pick.compact-mode {\n\tmargin: auto auto auto 0;\n\tpadding-left: 8px;\n\tflex: 1;",
     "مركزُ الأوامر المختصر: التسميةُ إلى البداية بحشوةٍ يسرى [RTL-14]"),
    ("src/vs/workbench/browser/parts/titlebar/commandCenterControl.ts",
     "const isCompactMode = !forcedHidden && (agentControlValue === true || agentControlValue === undefined || agentControlValue === 'compact');\n"
     "\t\t\t\t\t\t\tcontainer.classList.toggle('compact-mode', isCompactMode);",
     "مركزُ الأوامر مختصرٌ افتراضًا [RTL-14]"),
]
# ── أزرارُ النظام على لينكس في شريط العنوان [T192] (القسم 65): لو قلب المنبعُ العرضين في الواجهة اليمينيّة بنفسه عاد الحجزُ إلى الجهة الأخرى.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/browser/parts/titlebar/media/titlebarpart.css",
     ".monaco-workbench.linux:not(.web) .part.titlebar .titlebar-right .window-controls-container.wco-enabled {\n"
     "\twidth: calc(100vw - env(titlebar-area-width, 100vw) - env(titlebar-area-x, 0px));",
     "أزرارُ النظام على لينكس: ما على يمين المتاح محجوزٌ في ‎.titlebar-right‎ [T192]"),
    ("src/vs/workbench/browser/parts/titlebar/media/titlebarpart.css",
     ".monaco-workbench.linux:not(.web) .part.titlebar .titlebar-left .window-controls-container.wco-enabled {\n"
     "\twidth: env(titlebar-area-x, 0px);",
     "أزرارُ النظام على لينكس: ما على يسار المتاح محجوزٌ في ‎.titlebar-left‎ [T192]"),
]
# ── الحوارُ على الشاشة الضيّقة [T602] (القسم 60): القاعدةُ تُبطل الحدَّ الأدنى في المنبع حتّى ‎500‎ نقطة؛ فلو كبّره المنبعُ
# فوق هذا الحدّ عاد الحوارُ أعرضَ من الشاشة، ولو أزاله بقيت القاعدةُ بلا معنى. والعقدُ الثالث لصفّ الأزرار: ‏`overflow: hidden`
# فيه يقصّها إن انكمش تحت رسالةٍ طويلة.
UPSTREAM_CONTRACTS += [
    ("src/vs/base/browser/ui/dialog/dialog.css",
     "\twidth: min-content;\n\tmin-width: 480px;\n\tmax-width: 90vw;\n\tmax-height: 90vh;\n\tmin-height: 75px;\n\tpadding: 8px;",
     "أدنى عرض الحوار يغلب أقصاه [T602]"),
    ("src/vs/workbench/contrib/modernUI/browser/media/notificationsDialogs.css",
     ".modern-ui-notifications-dialogs .monaco-dialog-box {\n\tpadding: var(--vscode-spacing-size40);\n\tmin-width: 440px;",
     "أدنى عرض الحوار في الواجهة الحديثة [T602]"),
    ("src/vs/base/browser/ui/dialog/dialog.css",
     ".monaco-dialog-box > .dialog-buttons-row {\n\tdisplay: flex;\n\talign-items: center;\n\tpadding-right: 1px;\n\toverflow: hidden;",
     "صفُّ أزرار الحوار ينكمش ويقصّ [T602]"),
    # وارتفاعُه [T629]: ‏`90vh` هي التي تتجاوز الظاهرَ على هاتفٍ مُدار، فلو غيّرها المنبعُ راجعنا قاعدتَنا.
    ("src/vs/base/browser/ui/dialog/dialog.css",
     "\tmax-width: 90vw;\n\tmax-height: 90vh;",
     "أقصى ارتفاع الحوار من الشاشة وشريطُ العنوان مخفيّ [T629]"),
]
# ── شاراتُ الإعداد بعد عنوانه [RTL-17] (القسم 58): القاعدةُ تعكس طفوًا وهامشين كتبها المنبعُ فيزيائيّةً؛ فلو صارت منطقيّةً أو
# تغيّرت قيمُها، أو ترك العنوانُ حاويتَه، بقيت تعكس ما لم يعد.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/contrib/preferences/browser/media/settingsEditor2.css",
     ".setting-item-contents .setting-item-cat-label-container {\n\tfloat: left;", "عنوانُ الإعداد طافٍ يسارًا [RTL-17]"),
    ("src/vs/workbench/contrib/preferences/browser/media/settingsEditor2.css",
     ".setting-item-contents .setting-item-label {\n\tmargin-right: 7px;", "فسحةُ عنوان الإعداد يمينًا [RTL-17]"),
    ("src/vs/workbench/contrib/preferences/browser/media/settingsEditor2.css",
     ".setting-indicator.setting-item-preview {\n\tcolor: var(--vscode-badge-foreground);\n\tbackground: var(--vscode-badge-background);\n"
     "\tfont-style: italic;\n\tmargin-right: 4px;", "فسحةُ شارة «تجريبيّ» يمينًا [RTL-17]"),
    ("src/vs/workbench/contrib/preferences/browser/settingsTree.ts",
     "const labelCategoryContainer = DOM.append(titleElement, $('.setting-item-cat-label-container'));\n"
     "\t\tconst categoryElement = DOM.append(labelCategoryContainer, $('span.setting-item-category'));\n"
     "\t\tconst labelElementContainer = DOM.append(labelCategoryContainer, $('span.setting-item-label'));",
     "الفئةُ والعنوانُ في الحاوية الطافية [RTL-17]"),
]
# ── شاشةُ الطرفيّة وشريطُ التمرير [RTL-16] (القسم 2): حاويتان يساريّتان لأنّ المنبع يحسب موضعَ الشاشة والعلامات من اليسار؛
# فلو غيّر الحسابَ أو سمّى الحاويتين بغير اسميهما بقيت القاعدةُ بلا أثرٍ أو بلا معنى.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/contrib/terminal/browser/terminalInstance.ts",
     "parseInt(computedStyle.paddingRight) + this.xterm.scrollbarWidth/*scroll bar padding*/;",
     "عددُ الأعمدة بعد طرح عرض الشريط [RTL-16]"),
    ("src/vs/workbench/contrib/terminal/browser/media/terminal.css",
     ".monaco-workbench .xterm .xterm-scrollable-element {\n\t/* Offset the scrollable element such that:\n"
     "\t * - The terminal grid will be positioned to the right of the gutter\n"
     "\t * - Elements are not hidden in the gutter */\n"
     "\tmargin-left: calc(-1 * var(--vscode-spacing-size200));\n\tpadding-left: var(--vscode-spacing-size200);",
     "حاويةُ التمرير باسمها وهامشها الأيسر 20px، وفيه علامةُ الأمر [RTL-16]"),
    ("src/vs/workbench/contrib/terminal/browser/media/xterm.css",
     ".xterm-screen .xterm-decoration-container .xterm-decoration {\n\tz-index: 6;\n\tposition: absolute;",
     "العلاماتُ مطلقةُ الموضع في حاويتها [RTL-16]"),
    ("src/vs/workbench/contrib/terminal/browser/xterm/decorationStyles.ts",
     "element.style.marginLeft = `${scalar * DecorationStyles.MarginLeft}px`;",
     "علامةُ الأمر في الهامش الأيسر بهامشٍ سالبٍ من بداية الحاوية [RTL-16]"),
]
# ── مقبضُ عرض مربّع البحث وفسحةُ عدّاده [THM-01l]: السمةُ تُخفي خطَّ مقبض الطرفيّة ساكنًا (‏simpleFindWidget.sashBorder)، والقسمُ
# 36 من ورقة الهويّة يُخفي خطَّ مقبض المحرّر، والقسمُ 59 من ورقة الاتّجاه ينقل الفسحتين إلى جهة البداية. وظهورُ المقبض عند المرور من المنبع.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/contrib/codeEditor/browser/find/simpleFindWidget.ts",
     "collector.addRule(`.monaco-workbench .simple-find-part .monaco-sash { background-color: ${resizeBorderBackground}; border-color: ${resizeBorderBackground} }`);",
     "مقبضُ مربّع البحث في الطرفيّة: تعبئتُه وحافّتُه بلون simpleFindWidget.sashBorder وحده [THM-01l]"),
    ("src/vs/editor/contrib/find/browser/findWidget.css",
     ".monaco-editor .find-widget .monaco-sash {\n\tleft: 0 !important;\n\tbackground-color: var(--vscode-editorWidget-resizeBorder, var(--vscode-editorWidget-border));",
     "مقبضُ مربّع البحث في المحرّر يُملأ ساكنًا بلون الحافّة [THM-01l]"),
    ("src/vs/workbench/contrib/browserView/electron-browser/media/browser.css",
     "background: var(--vscode-editorWidget-resizeBorder, var(--vscode-editorWidget-border));",
     "المتصفّحُ المدمج يلوّن مقابضَ تغيير حجم الصفحة بـeditorWidget.resizeBorder، فلا تكتبه السمة [THM-01l]"),
    ("src/vs/base/browser/ui/sash/sash.css",
     ".monaco-sash.hover:before,\n.monaco-sash.active:before {\n\tbackground: var(--vscode-sash-hoverBorder);",
     "المقبضُ يظهر عند المرور والسحب بلون sash.hoverBorder [THM-01l]"),
    ("src/vs/workbench/contrib/codeEditor/browser/find/simpleFindWidget.css",
     ".monaco-workbench .simple-find-part .matchesCount {\n\twidth: 73px;\n\tmax-width: 73px;\n\tmin-width: 73px;\n\tpadding-left: 5px;",
     "عدّادُ مربّع البحث في الطرفيّة: فسحتُه يسارًا [THM-01l]"),
    ("src/vs/workbench/contrib/codeEditor/browser/find/simpleFindWidget.css", ".monaco-workbench .simple-find-part .button {\n\tmin-width: 20px;\n\twidth: 20px;\n\theight: 20px;\n\tline-height: 20px;\n\tdisplay: flex;\n\tflex: initial;\n\tjustify-content: center;\n\tmargin-left: 3px;", "أزرارُ مربّع البحث في الطرفيّة: فسحتُها يسارًا [THM-01l]"),
]
# ── قوائمُ السياق على ماك [MAC-05] (‏build/patch_menu_style.py): مرساةُ المُرقِّع تحرس سطرَ الافتراض، وهذان يحرسان
# معناه — أنّ 'native' صريحةً تبقى قائمةَ النظام، وأنّ 'custom' يعني قائمةَ محراب حتّى على ماك، وأنّ شريطَ القوائم العلويّ
# في ماك أصليٌّ لا يقرأ الإعداد. وفحصُ ‏build/patch_menu_style.py يفرض الثلاثة.
UPSTREAM_CONTRACTS += [
    ("src/vs/platform/window/common/window.ts",
     "\tif (windowConfigurations?.menuStyle === MenuStyleConfiguration.NATIVE) {\n"
     "\t\t// Do not support native menu with custom title bar\n"
     "\t\tif (!isMacintosh && !nativeTitle) {\n\t\t\treturn false;\n\t\t}\n\t\treturn true;\n\t}",
     "‏menuStyle=native صريحةً تبقى قائمةَ النظام على ماك أيًّا كان الافتراض [MAC-05]"),
    ("src/vs/platform/window/common/window.ts",
     "\tif (windowConfigurations?.menuStyle === MenuStyleConfiguration.CUSTOM) {\n\t\treturn false;\n\t}",
     "‏menuStyle=custom يعني قائمةَ محراب على كلّ منصّة [MAC-05]"),
    ("src/vs/platform/window/common/window.ts",
     "export function hasNativeMenu(configurationService: IConfigurationService, titleBarStyle?: TitlebarStyle): boolean {\n"
     "\tif (isWeb) {\n\t\treturn false;\n\t}\n\n\tif (isMacintosh) {\n\t\treturn true;\n\t}",
     "شريطُ القوائم العلويّ في ماك أصليٌّ لا يقرأ menuStyle [MAC-05]"),
]
# ── ترتيبُ أزرار التخطيط [LAY-01] (‏build/patch_layout_control_order.py): الرقعةُ تغيّر ‏`order` وحده، فمعناها
# قائمٌ على أنّ الفرز مجموعةٌ ثمّ ‏`order` ثمّ العنوان، وأنّ الشريطَ يعرض ‏navigation وحدها، وأنّ اللوحةَ ‏1 بين الزرّين.
# وجردُ تسجيلات ‏LayoutControlMenu في فحص ‏build/patch_layout_control_order.py.
UPSTREAM_CONTRACTS += [
    ("src/vs/platform/actions/common/menuService.ts",
     "\t\t\t// 'navigation' group comes first\n\t\t\tif (aGroup === 'navigation') {\n\t\t\t\treturn -1;",
     "مجموعةُ navigation أوّلُ الفرز [LAY-01]"),
    ("src/vs/platform/actions/common/menuService.ts",
     "\t\t// sort on priority - default is 0\n\t\tconst aPrio = a.order || 0;\n\t\tconst bPrio = b.order || 0;\n"
     "\t\tif (aPrio < bPrio) {\n\t\t\treturn -1;\n\t\t} else if (aPrio > bPrio) {\n\t\t\treturn 1;\n\t\t}\n\n"
     "\t\t// sort on titles",
     "‏order قبل العنوان، والأصغرُ أوّلًا [LAY-01]"),
    ("src/vs/workbench/browser/parts/titlebar/titlebarPart.ts",
     "\t\t\tif (this.layoutToolbarMenu) {\n\t\t\t\tfillInActionBarActions(\n\t\t\t\t\tthis.layoutToolbarMenu.getActions(),\n"
     "\t\t\t\t\tactions,\n\t\t\t\t\t(group) => group === 'navigation'\n\t\t\t\t);",
     "شريطُ العنوان يعرض من أزرار التخطيط مجموعةَ navigation وحدها [LAY-01]"),
    ("src/vs/workbench/browser/parts/panel/panelActions.ts",
     "\t\t\t\t\t\tContextKeyExpr.equals('config.workbench.layoutControl.type', 'both')\n\t\t\t\t\t)\n\t\t\t\t),\n\t\t\torder: 1\n",
     "زرُّ اللوحة ‏order: 1 بين زرَّي الشريطين [LAY-01]"),
]
# ── اتّجاهُ النافذة المنفصلة [T168] (‏build/patch_aux_window_dir.py): الرقعةُ تضيف 'dir' إلى ما يُنسخ من حاوية المنضدة،
# ومعناها قائمٌ على أنّ ‏trackAttributes تنسخ القيمةَ أوّلَ مرّةٍ ثمّ تتابع تغيّرها — لا تتابع وحده.
UPSTREAM_CONTRACTS += [
    ("src/vs/base/browser/dom.ts",
     "export function trackAttributes(from: Element, to: Element, filter?: string[]): IDisposable {\n"
     "\tcopyAttributes(from, to, filter);",
     "‏trackAttributes تنسخ القيمةَ أوّلَ مرّة، فالنافذةُ المنفصلة تُفتح يمينيّةً [T168]"),
]
# ── رسالةُ انهيار الصفحة [T169] (‏build/patch_crash_dialog_reason.py): سطرُ السبب يترجم ما يمرّره Electron، فمعناه
# قائمٌ على أنّ ‏details هي ‏RenderProcessGoneDetails كما هي (السببُ كلمةُ Electron والرمزُ رقمُه).
UPSTREAM_CONTRACTS += [
    ("src/vs/platform/windows/electron-main/windowImpl.ts",
     "this._register(Event.fromNodeEventEmitter(this._win.webContents, 'render-process-gone', (event, details) => details)"
     "(details => this.onWindowError(WindowError.PROCESS_GONE, { ...details })));",
     "‏details في رسالة الانهيار هي ‏RenderProcessGoneDetails من Electron كما هي [T169]"),
]
# ── لوحةُ الأوامر [T170] (‏build/patch_command_palette_rtl.py): الرقعةُ تضع صنفًا في ‏iconClasses، فمعناها قائمٌ على أنّ القائمةَ
# تمرّره إلى التسمية، وأنّ التسميةَ تضعه على عنصر ‏.monaco-icon-label الذي يقرؤه القسمُ 57.
UPSTREAM_CONTRACTS += [
    ("src/vs/platform/quickinput/browser/quickInputList.ts",
     "\t\toptions.extraClasses = mainItem.iconClasses;",
     "صفُّ القائمة يمرّر ‏iconClasses إلى التسمية [T170]"),
    ("src/vs/base/browser/ui/iconLabel/iconLabel.ts",
     "\t\tconst labelClasses = ['monaco-icon-label'];",
     "التسميةُ تبدأ أصنافَها بـ‏monaco-icon-label [T170]"),
    ("src/vs/base/browser/ui/iconLabel/iconLabel.ts",
     "\t\t\tif (options.extraClasses) {\n\t\t\t\tlabelClasses.push(...options.extraClasses);",
     "والأصنافُ الإضافيّة على عنصر ‏.monaco-icon-label نفسِه [T170]"),
]
# ── ونافذتُها الثانويّة على ماك [T611] (build/patch_agents_window_controls.py): تُعرَف بمعرّفٍ غيرِ معرّف الرئيسة، فتأخذ حاويةُ الإشارات فيها 78px.
UPSTREAM_CONTRACTS += [
    ("src/vs/sessions/browser/parts/titlebarPart.ts",
     "super(Parts.TITLEBAR_PART, mainWindow,",
     "شريطُ النافذة الرئيسة للوكلاء بمعرّف TITLEBAR_PART [T611]"),
    ("src/vs/sessions/browser/parts/titlebarPart.ts",
     "super(`workbench.parts.auxiliaryTitle.${id}`, getWindow(container),",
     "وشريطُ الثانويّة بمعرّفٍ آخر [T611]"),
]

# ── رأسُ «الجلسات» في نافذة الوكلاء [T610] (القسم 37 في patches/mihrab-identity.css): الصفُّ والزرُّ واختصارُه بهذه الأصناف، ويبقى الاختصارُ
# في تلميح الزرّ.
UPSTREAM_CONTRACTS += [
    ("src/vs/sessions/contrib/sessions/browser/views/sessionsView.ts",
     "const row = DOM.append(parent, $('.agent-sessions-header-row'));",
     "صفُّ رأس الجلسات بصنفه [T610]"),
    ("src/vs/sessions/contrib/sessions/browser/sessionsActions.ts",
     "button.element.classList.add('agent-sessions-compact-new-button');",
     "وزرُّ «جديد» بصنفه [T610]"),
    ("src/vs/sessions/contrib/sessions/browser/sessionsActions.ts",
     "const keybindingHint = $('span.new-session-keybinding-hint');",
     "واختصارُه في عنصرٍ وحدَه [T610]"),
    ("src/vs/sessions/contrib/sessions/browser/sessionsActions.ts",
     "content: this.getHoverContent(getKeybinding()?.getLabel() ?? undefined),",
     "والتلميحُ يذكر الاختصارَ وإن أُخفي [T610]"),
]
# ── أوّلُ تشغيل [T187 · T756] (‏build/patch_first_launch_look.py): الألوانُ الأولى من جدولٍ يُختار باسم السمة في الإعداد حين لا سمةَ محفوظة.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/services/themes/browser/workbenchThemeService.ts",
     "themeData = ColorThemeData.createUnloadedThemeForThemeType(colorScheme, defaultColorMap);",
     "بلا سمةٍ محفوظة تُرسم الواجهةُ بجدول الألوان الأوّل [T187]"),
]
# ── «زيادة التباين» على ماك [T171] (‏build/patch_hc_system_theme.py): التبديلُ الثاني يأتي من أنّ حفظَ السمة يعيد حسابَ
# ‏themeSource، ومن أنّ ماك يقرأ داكنَ التباين العالي من shouldUseDarkColors التابعِ له. فإن تغيّر أحدُهما في المنبع أُعيد النظرُ في الرقعة.
UPSTREAM_CONTRACTS += [
    ("src/vs/platform/theme/electron-main/themeMainServiceImpl.ts",
     "\t\t// Update system theme\n\t\tthis.updateSystemColorTheme();\n\t}",
     "حفظُ السمة يعيد حسابَ themeSource [T171]"),
    ("src/vs/platform/theme/electron-main/themeMainServiceImpl.ts",
     "\t\t\tif (electron.nativeTheme.shouldUseInvertedColorScheme || electron.nativeTheme.shouldUseHighContrastColors) {\n"
     "\t\t\t\treturn { dark: electron.nativeTheme.shouldUseDarkColors, highContrast: true };",
     "ماك يقرأ داكنَ التباين العالي من shouldUseDarkColors [T171]"),
]
# ── فتحُ المجلّد في المتصفّح [T417] (‏patches/core/050-web-open-folder.patch): الرقعةُ تنادي أمرَين باسمَيهما حرفًا، لأنّ طبقتَها
# لا تستورد من طبقتَيهما. فإن تغيّر اسمُ أحدهما في المنبع انطبقت الرقعةُ وسكت الزرُّ من جديد. وزرُّ المستكشف الفارغ زرُّ المنبع
# وحدَه (لا زرَّ من الترحيب)، فأمرُه وظهورُه في المتصفّح عقدان.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/browser/actions/workspaceCommands.ts",
     "export const SET_ROOT_FOLDER_COMMAND_ID = 'setRootFolder';",
     "أمرُ اختيار المجلّد ووضعِه في النافذة اسمُه setRootFolder [T417]"),
    ("src/vs/workbench/contrib/files/browser/fileActions.ts",
     "\tstatic readonly ID = 'workbench.files.action.focusFilesExplorer';",
     "أمرُ إظهار المستكشف اسمُه workbench.files.action.focusFilesExplorer [T417]"),
    ("src/vs/workbench/browser/actions/workspaceActions.ts",
     "\t\t\tprecondition: OpenFolderWorkspaceSupportContext,\n\t\t\tkeybinding: {\n\t\t\t\tweight: KeybindingWeight.WorkbenchContrib,\n"
     "\t\t\t\tprimary: undefined,\n\t\t\t\tlinux: {\n\t\t\t\t\tprimary: KeyChord(KeyMod.CtrlCmd | KeyCode.KeyK, KeyMod.CtrlCmd | KeyCode.KeyO)\n"
     "\t\t\t\t},\n\t\t\t\twin: {\n\t\t\t\t\tprimary: KeyChord(KeyMod.CtrlCmd | KeyCode.KeyK, KeyMod.CtrlCmd | KeyCode.KeyO)\n\t\t\t\t}\n",
     "اختصارُ OpenFolderAction على ويندوز ولينكس Ctrl+K Ctrl+O، وبلا اختصارٍ على ماك [T417]"),
    ("src/vs/workbench/contrib/files/browser/explorerViewlet.ts",
     "const openFolderButton = `[${openFolder}](command:${OpenFolderAction.ID})`;",
     "زرُّ «فتح المجلد» في المستكشف الفارغ ينادي OpenFolderAction [T417]"),
    ("src/vs/workbench/contrib/files/browser/explorerViewlet.ts",
     "\t\t\"You have not yet opened a folder.\\n{0}\", openFolderButton),\n\twhen: ContextKeyExpr.and(\n\t\t// no editor is open\n"
     "\t\tContextKeyExpr.has('editorIsOpen')?.negate(),\n\t\tContextKeyExpr.or(\n\t\t\t// not inside a .code-workspace and local\n"
     "\t\t\tContextKeyExpr.and(WorkbenchStateContext.notEqualsTo('workspace'), RemoteNameContext.isEqualTo('')),\n"
     "\t\t\t// not inside a .code-workspace and web\n"
     "\t\t\tContextKeyExpr.and(WorkbenchStateContext.notEqualsTo('workspace'), IsWebContext)\n",
     "كتلةُ الزرّ في المستكشف الفارغ تظهر في المتصفّح [T417]"),
]
# ── الزرُّ المستعار [T367] (‏patches/core/mihrabCommit.ts، ‏commandName): أمرٌ له وسائطُ يصل من إضافة Git باسمٍ يبدأ بـ‏__vsc، واسمُه
# الحقُّ أوّلُ وسائطه ومعه رقم. فإن تغيّرت إحدى الصيغتين في المنبع لم يُعرض النشرُ ولا الدفعُ على الهاتف، والبناءُ أخضر.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/api/common/extHostCommands.ts",
     "\treadonly delegatingCommandId: string = `__vsc${generateUuid()}`;",
     "الأمرُ ذو الوسائط يصل باسمٍ مستعارٍ يبدأ بـ‏__vsc [T367]"),
    ("src/vs/workbench/api/common/extHostCommands.ts",
     "\t\t\tconst id = `${command.command} /${++this._cachIdPool}`;\n",
     "واسمُه الحقُّ قبل « /رقم» [T367]"),
    ("src/vs/workbench/api/common/extHostCommands.ts",
     "\t\t\tresult.id = this.delegatingCommandId;\n\t\t\tresult.arguments = [id];\n",
     "وهو أوّلُ وسائطه [T367]"),
]
# ── «+» و«−» في لوح التلميح [T700] (‏patches/core/mihrabHoverSheet.ts): يُعترض أمرُهما في طريقه إلى التلميح العائم. فإن أرسله المنبعُ
# من طريقٍ آخر لم يفعلا شيئًا على الهاتف، والبناءُ أخضر.
UPSTREAM_CONTRACTS += [
    ("src/vs/editor/contrib/hover/browser/markdownHoverParticipant.ts",
     "const actionFunction = () => this._commandService.executeCommand(action === HoverVerbosityAction.Increase ? INCREASE_HOVER_VERBOSITY_ACTION_ID : DECREASE_HOVER_VERBOSITY_ACTION_ID, { focus: true });",
     "«+» و«−» يُرسَلان أمرًا بخدمة الأوامر التي تُعطى لمشارك التلميح [T700]"),
    ("src/vs/editor/contrib/hover/browser/markdownHoverParticipant.ts",
     "const actionsContainerInner = $('div.verbosity-actions-inner');",
     "وصفُّهما بالاسم الذي في ورقة اللوح [T700]"),
]
# ── حاويةُ قارئ الشاشة خارجَ الشاشة [T735] (‏القسم 62 من ‏patches/mihrab-rtl.css). لو أخفاها المنبعُ بطريقٍ آخر بقيت القاعدةُ بلا داعٍ.
UPSTREAM_CONTRACTS += [
    ("src/vs/base/browser/ui/aria/aria.css",
     "\tleft:-999em;",
     "ما يُعلَن لقارئ الشاشة يُخفى يسارَ الشاشة [T735]"),
]
# ── ارتفاعُ الإشعار على الهاتف [T804] (‏patches/core/mihrabPhone.css): تعرف القاعدةُ عددَ أزراره من العرض الذي يكتبه المنبعُ هنا (‏380 و354
# و328). فإن غيّره عاد زرُّ الإشعار الطويل يُقصّ، والبناءُ أخضر.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/browser/parts/notifications/notificationsViewer.ts",
     "this.offsetHelper.style.width = `${450 /* notifications container width */ - (10 /* padding */ + 30 /* severity icon */ + (actions * 30) /* actions */ - (Math.max(actions - 1, 0) * 4) /* less padding for actions > 1 */)}px`;",
     "عرضُ صندوق القياس يدلّ على عدد أزرار الإشعار [T804]"),
]
# ── ما كُتب ولم يُحفظ يُنسخ خارج الصفحة [T805] (‏patches/core/mihrabSettingsMirror.ts): فإن نقل المنبعُ مكانَه لم يُنسخ منه شيء، والبناءُ أخضر.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/services/workingCopy/browser/workingCopyBackupService.ts",
     "super(joinPath(environmentService.userRoamingDataHome, 'Backups', contextService.getWorkspace().id), fileService, logService);",
     "ما كُتب ولم يُحفظ في مجلّد Backups من بيانات المستخدم [T805]"),
]
# ── شارةُ عدد المحدَّد في قائمة الاختيار [T839] (‏القسم 66 من ‏patches/mihrab-rtl.css): لو نقلها المنبعُ إلى جهة النهاية بنفسه صارت القاعدةُ زائدة.
UPSTREAM_CONTRACTS += [
    ("src/vs/platform/quickinput/browser/media/quickInput.css",
     ".quick-input-count {\n\talign-self: center;\n\tposition: absolute;\n\tright: 4px;",
     "شارةُ العدد مثبَّتةٌ على يمين الحقل [T839]"),
    ("src/vs/platform/quickinput/browser/quickInput.ts",
     "this.ui.countContainer.style.right = inputButtonOffset > 0 ? `${4 + inputButtonOffset}px` : '4px';",
     "وموضعُها يُكتب في سمة العنصر، فلا تغلبه ورقتُنا إلّا بـ!important [T839]"),
    ("src/vs/platform/quickinput/browser/quickInputController.ts",
     "ui.countContainer.style.display = visibilities.count ? '' : 'none';",
     "وإخفاؤها من سمة العنصر، وبه يُعرف متى يُحجز لها مكان [T839]"),
]
# ── البحثُ بلا تشكيل [T325] (رقعة 051): الرقعةُ في filters.ts، ولا تبلغ السطحين إلّا إن ظلّا يبحثان بالدالّتين.
UPSTREAM_CONTRACTS += [
    ("src/vs/platform/quickinput/browser/commandsQuickAccess.ts",
     "private static WORD_FILTER = or(matchesBaseContiguousSubString, matchesWords);",
     "لوحةُ الأوامر تبحث بالدالّتين المرقَّعتين [T325]"),
    ("src/vs/workbench/contrib/preferences/browser/preferencesSearch.ts",
     "const descriptionMatches = matchesBaseContiguousSubString(word, searchableLines[lineIndex]);",
     "أوصافُ الإعدادات تُبحَث بالدالّة المرقَّعة [T325]"),
]
# ── حوافُّ الطرفيّة في شاشةٍ يمينيّة [T589 · T590 · T732] (‏القسم 63 من ‏patches/mihrab-rtl.css): ما تقوم عليه القواعدُ الأربع.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/contrib/terminal/browser/media/terminal.css",
     ".terminal-scroll-highlight {\n\tleft: 0;\n\tright: 0;\n\tmargin-left: calc(-1 * var(--vscode-spacing-size200));",
     "شريطُ الأمر المنتقَل إليه بحافّتين وهامشٍ أيسر سالب [T732]"),
    ("src/vs/workbench/contrib/terminalContrib/stickyScroll/browser/media/stickyScroll.css",
     "\tright: 14px; /* Don't overlap terminal scroll bar */",
     "شريطُ الأسطر المثبّتة ينتهي قبل الحافّة بـ14 في كلّ واجهة [T590]"),
    ("src/vs/workbench/contrib/terminal/browser/xterm/xtermTerminal.ts",
     "\tModernUI = 10\n",
     "وعرضُ شريط تمرير الطرفيّة في الواجهة الحديثة 10 [T590]"),
    ("src/vs/workbench/contrib/terminal/browser/terminalInstance.ts",
     "const horizontalPadding = parseInt(computedStyle.paddingLeft) + parseInt(computedStyle.paddingRight) + this.xterm.scrollbarWidth",
     "حشوةُ xterm اليمنى تُطرح من عرض السطر مع الشريط [T589]"),
]
# ── المنتقي المنسدلُ المرسوم وحبّةُ حالة الوكلاء [T241 · T230] (‏القسم 64 من ‏patches/mihrab-rtl.css).
UPSTREAM_CONTRACTS += [
    ("src/vs/base/browser/ui/selectBox/selectBoxCustom.css",
     ".monaco-list-row > .option-text {\n\ttext-overflow: ellipsis;\n\toverflow: hidden;\n\tpadding-left: 6px;\n\twhite-space: nowrap;\n\tfloat: left;\n}",
     "نصُّ الصفّ في المنتقي يطفو يسارًا بحشوةٍ يسرى [T241]"),
    ("src/vs/base/browser/ui/selectBox/selectBoxCustom.css",
     ".monaco-list-row > .option-decorator-right {\n\ttext-overflow: ellipsis;\n\toverflow: hidden;\n\tpadding-right: 10px;\n\twhite-space: nowrap;\n\tfloat: right;\n}",
     "ووصفُه في الجهة الأخرى [T241]"),
    ("src/vs/workbench/contrib/chat/browser/agentSessions/experiments/media/agenttitlebarstatuswidget.css",
     ".agent-status-pill.compact-mode .agent-status-label {\n\ttext-align: left;\n}",
     "نصُّ حبّة الوكلاء المختصرة إلى اليسار [T230]"),
]
# ‏يقرؤه L0 (‏_type_acquisition_default) من اللقطة: تعريفُ المفتاحين ونطاقُهما؛ ليس ملفَّ عقد.
REFERENCE_FILES.append("extensions/typescript-language-features/package.json")
# ‏رأسُ الهاتف [T623]: شريطُ العنوان يخفيه المنبعُ حين لا يبقى فيه شيء، وأوامرُ الرأس بأسمائها في المنبع.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/browser/parts/editor/breadcrumbs.ts", "'breadcrumbs.enabled': {", "رأسُ الهاتف: سطرُ المسار يُخفى بافتراض [T623]"),
    ("src/vs/workbench/services/layout/browser/layoutService.ts",
     "editorActionsLocation === EditorActionsLocation.DEFAULT && editorTabsMode === EditorTabsMode.NONE",
     "رأسُ الهاتف: بلا ألسنةٍ تنتقل أفعالُ المحرّر إلى شريط العنوان فيبقى، إلّا أن يُخفى مكانُها [T623]"),
    ("src/vs/workbench/browser/parts/editor/editorQuickAccess.ts", ": ThemeIcon.asClassName(Codicon.close),", "رأسُ الهاتف: لكلّ ملفٍّ في قائمة المفتوحة زرُّ إغلاقٍ بهذه الأيقونة [T623]"),
    ("src/vs/workbench/contrib/markers/browser/markers.contribution.ts", "id: 'workbench.actions.view.problems',", "رأسُ الهاتف: لمسةُ عدد الأخطاء تفتح المشاكل [T623]"),
    ("src/vs/workbench/browser/parts/editor/editorActions.ts", "static readonly ID = 'workbench.action.showAllEditors';", "رأسُ الهاتف: لمسةُ الاسم تفتح قائمةَ المفتوحة [T623]"),
]
# ‏وصفحةُ الحالة [T623] تقرأ بنودَ الشريط من عناصرها وهو مخفيّ: معرّفاتُها وأصنافُها كما يكتبها المنبع.
UPSTREAM_CONTRACTS += [
    ("src/vs/workbench/browser/parts/statusbar/statusbarPart.ts", "const itemContainer = $('.statusbar-item', { id });", "صفحةُ الحالة: لكلّ بندٍ معرّفُه [T623]"),
    ("src/vs/workbench/browser/parts/statusbar/statusbarItem.ts", "this.container.classList.add(`${entry.kind}-kind`);", "صفحةُ الحالة: الخطأُ والتحذيرُ والانقطاعُ صنفٌ على البند [T623]"),
    ("src/vs/workbench/browser/parts/statusbar/statusbarItem.ts", "this.labelContainer = $('a.statusbar-item-label', {", "صفحةُ الحالة: لمسُ البند لمسٌ لهذا العنصر [T623]"),
    ("src/vs/workbench/browser/parts/statusbar/statusbarItem.ts", "this.container.classList.add('has-command');", "صفحةُ الحالة: ما لا أمرَ له يبهت [T623]"),
    ("src/vs/workbench/browser/parts/notifications/notificationsStatus.ts", "'$(bell-dot)' : '$(bell)'", "نقطةُ «المزيد»: الجرسُ بنقطةٍ حين يبقى إشعارٌ لم يُقرأ [T623]"),
    ("src/vs/workbench/contrib/workspace/browser/workspace.contribution.ts", "private readonly entryId = `status.workspaceTrust`;", "درعُ الرأس: بندُ الوضع المقيّد [T623]"),
]
# ‏وخطوةُ التغليف [T893] تمرّر GITHUB_TOKEN لأداةٍ في المنبع: لو كفّت عن قراءته أو إرساله عاد السقوطُ بـ403 والسطرُ حاضر.
UPSTREAM_CONTRACTS += [
    ("build/linux/debian/install-sysroot.ts", "ghApiHeaders.Authorization = 'Basic ' + Buffer.from(process.env.GITHUB_TOKEN).toString('base64');", "رمزُ التغليف: الأداةُ تقرؤه من البيئة [T893]"),
    ("build/linux/debian/install-sysroot.ts", "await download(releaseUrl, { ...downloadOptions, headers: ghApiHeaders });", "رمزُ التغليف: وترسله مع سؤال api.github.com [T893]"),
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
