#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مثبِّتُ ويندوز بالعربيّة [INS-01] — الطبقة 3.

## العطب

‏`build/win32/code.iss` يسرد ثلاثَ عشرةَ لغةً ليس فيها العربيّة، مع `ShowLanguageDialog=auto`:
على ويندوز إنجليزيٍّ يختار الإنجليزيّةَ صامتًا، وعلى ويندوز عربيٍّ لا يجد لغتَه فيعرض نافذةَ
«اختر اللغة» بلا عربيّةٍ فيها والإنجليزيّةُ محدَّدة. فكان محرابٌ — وواجهتُه عربيّةٌ مخبوزةٌ في
البناء — يُستقبَل بمعالجِ تثبيتٍ إنجليزيّ على كلّ جهاز.

## الرقعة

١. ‏**العربيّةُ أوّلُ لغةٍ في `[Languages]`**، برسائلِ Inno الرسميّة (‏`compiler:Languages\\Arabic.isl`،
   وفيها `RightToLeft=yes`: المعالجُ نفسُه يُرسَم من اليمين). أُضيفت الترجمةُ إلى Inno في 6.4.1،
   وهي ما يعتمده المنبع (‏`innosetup ^6.4.1`).
٢. ‏**`[Setup]`**: ‏`ShowLanguageDialog=no` و`LanguageDetectionMethod=none` (لا سؤالَ ولا قراءةَ للغة
   ويندوز)، و**`UsePreviousLanguage=no`**: افتراضُ Inno أن يعيد لغةَ التثبيت السابق، وكلُّ تثبيتٍ
   لمحرابٍ قبل هذه الرقعة إنجليزيّ — فبلاه يبقى كلُّ تحديثٍ (والصامتُ منه) إنجليزيًّا إلى الأبد.
   وتبقى اللغاتُ الأخرى في الجدول فتُختار صراحةً بـ`/LANG=english`.
٣. ‏**الرسائل** تُكتب في السكربت نفسِه بالبادئة `arabic.` — وما في السكربت يغلب ما في ملفّات الرسائل:
   ‏• ما يدهسه المنبعُ بالإنجليزيّة في `messages.en.isl` (‏`[Messages]` و`[CustomMessages]`).
   ‏• وما في `Arabic.isl` الرسميّ من أخطاءٍ يراها كلُّ مستخدم: «بتثبي» في صفحة التثبيت، و«الإتفاقية»،
     وحرفٌ لاتينيٌّ أوّلَ تحذير المساحة، وفاصلةٌ لاتينيّة، ومسافاتٌ مزدوجة، وثلاثةُ أسماءٍ للمعالج
     (‏«معالج التثبيت» و«برنامج الإعداد» و«الإعداد») — فيُوحَّد على «المعالج».
٤. ‏**نافذتا رسالةٍ مكتوبتان حرفيًّا بالإنجليزيّة في `[Code]`** تصيران `CustomMessage` لها عربيّة. وأولاهما
   كانت تنصح بـ«مثبِّت النظام» ونحن لا نبني إلّا مثبِّتَ المستخدم (‏`build/package_assets.sh`).

٥. ‏**عنوانُ الصفحة العريض بخط Tahoma** في العربيّة وحدَها (‏`InitializeWizard` أوّلَ `[Code]`): Segoe UI العريض
   يقصّ قممَ الألف واللام في خانة العنوان («اختر مكان التثبيت»). مقيسٌ على عدّاء ويندوز [UXJ-01].
٦. ‏**«جار»** صيغةٌ واحدةٌ لسطور الحالة، وما يقول «جاري» في `Arabic.isl` الرسميّ مدهوسٌ كلُّه.

## اسمُ التطبيق في الرسائل: «محراب» مكتوبًا

يمرّر `code.iss` إلى `%1` في رسائل المهامّ `{#NameShort}` = ‏Mihrab اللاتينيّ، وإلى قائمة المستكشف
‏`{#ShellNameShort}` = محراب. فكان مربّعُ الاختيار يَعِد بـ«فتح بـMihrab» والمستكشفُ يكتب «فتح في محراب».
فالرسائلُ التي وسيطُها اسمُ التطبيق (‏`APP_NAME_ARGS`) تكتب `NAME` ولا تستعمل `%1` — و`FmtMessage` لا
يشترط استعمالَه. وكذلك عنوانُ النافذة: كان `Mihrab (User)` من `win32NameVersion`.

## ولماذا `messages.en.isl` في سلسلة العربيّة

لأنّ المنبعَ يضيف رسائلَ إلى ذلك الملفّ مع كلّ إصدار (أُضيفت رسائلُ Copilot CLI بالعشرات)، ورسالةٌ
تُستعمَل بلا تعريفٍ للغةٍ ما **تُسقِط التصريف**. فالسلسلةُ `Arabic.isl ثمّ messages.en.isl` تجعل كلَّ رسالةٍ
جديدةٍ إنجليزيّةً إلى أن نترجمها، لا بناءً مكسورًا. ويحرس `tests/static/test_installer_arabic.py` أنّ كلَّ
رسالةٍ يستعملها `code.iss` ويعرّفها `messages.en.isl` لها عربيّة (وكلاهما في لقطة L1).

## والعربيّةُ في سكربتٍ بلا BOM

‏`code.iss` محفوظٌ بلا BOM. قِسناه على ‏ISCC 6.4.1: يُقرأ UTF-8، والنصُّ يصل إلى المعالج سليمًا (سجلُّ
تشغيلٍ فعليّ، ولقطاتُ المعالج). فلا ملفَّ رسائلَ عربيًّا منفصلًا ينسخه البناء.

## والرخصةُ إنجليزيّة

السطرُ العربيّ يستدعي `{#LocalizedLanguageFile}` بلا وسيط كبقيّة اللغات، والماكرو يعيد `LICENSE-mihrab.rtf` لكلّ
لغة (‏`build/patch_license.py` [LIC-01]): جملةٌ عربيّةٌ تقول ما الرخصةُ وأيُّ نصٍّ هو الملزم، ثمّ نصُّ MIT الإنجليزيّ —
فالنصُّ القانونيُّ لا يُترجَم. وعنوانُ الصفحة (‏`LicenseLabel3`) لا يكرّر ذلك: يقول «اقرأ واقبل» وحسب.

يُشغَّل **بعد** `prepare_vscode.sh`. idempotent عبر الوسم `mihrab-installer-arabic`. كتابة ذرّيّة.

الاستعمال: python build/patch_installer_arabic.py <جذر مصدر vscode>
"""
import io
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-installer-arabic"

LANGUAGE = "arabic"

# اسمُ التطبيق كما تعرضه الواجهة (‏`nameLong` في product-overrides؛ ويحرس الاختبارُ تطابقَه مع
# ‏build/mihrab_brand.py، ويبقى المرقِّعُ قائمًا بنفسه بلا استيرادٍ من المستودع). يُكتب حيث يمرّر المنبعُ
# ‏`NameShort` اللاتينيّ. أمّا `%1` في رسائل Inno نفسِها (‏ConfirmUninstall وStatusUninstalling…) فهو `AppName` =
# ‏`{#NameLong}` = محراب — فيبقى `%1` (لقطةُ تأكيد الإزالة: «هل تريد إزالة محراب…»).
NAME = "محراب"

# ‏[Messages]. «جار» لا «جاري» ولا «يجري» ولا «يتم»: اسمُ الفاعل المنقوص نكرةً تُحذف ياؤه («جارٍ»)، وبلا تشكيلٍ يُكتب «جار».
# وArabic.isl الرسميُّ يقول «جاري» في مواضعَ يراها المستخدم (منها عنوانُ صفحة التثبيت)، فتُدهس كلُّها فلا يقول
# المعالجُ الصيغتين. (‏ExtractingLabel وStatusDownloadFiles لتنزيلاتٍ لا يستعملها code.iss، وليستا في Inno 6.4.1.) بلا تشكيل: رسائلُ Inno الرسميّة بلا تشكيلٍ تجاورها في الصفحة نفسِها، وحركاتُ الإعراب
# تزاحم خطَّ مفتاح الاختصار وإطارَ التركيز بقياس 9pt. و«المعالج» اسمٌ واحدٌ لبرنامج التثبيت.
_BROWSE = "للمتابعة اضغط «التالي». لاختيار مجلد آخر اضغط «استعراض»."
MESSAGES = [
    # ── ما يدهسه `messages.en.isl` بالإنجليزيّة ──
    ("FinishedLabel", "[name] جاهز على جهازك. يمكنك تشغيله من اختصاراته."),
    ("ConfirmUninstall", "هل تريد إزالة %1 وكل مكوناته إزالة تامة؟"),
    # ── عنوانا النافذة: ‏Inno يمرّر إليهما `AppVerName` = ‏`{#NameVersion}` = ‏`Mihrab (User)`، لا `AppName` ──
    ("SetupWindowTitle", "تثبيت " + NAME),
    ("UninstallAppFullTitle", "إزالة " + NAME),
    # ── تصويبُ Arabic.isl الرسميّ، بترتيب الصفحات ──
    ("LicenseLabel", "يرجى قراءة المعلومات المهمة التالية قبل المتابعة."),
    ("LicenseLabel3", "يرجى قراءة اتفاقية الترخيص التالية. يجب قبول شروطها قبل متابعة التثبيت."),
    ("LicenseAccepted", "قرأت الاتفاقية وأ&وافق على شروطها"),
    ("LicenseNotAccepted", "&لا أوافق على الاتفاقية"),
    ("WizardSelectDir", "اختر مكان التثبيت"),
    ("SelectDirDesc", "أين تريد تثبيت [name]؟"),
    ("SelectDirLabel3", "سيقوم المعالج بتثبيت [name] في المجلد التالي."),
    ("SelectDirBrowseLabel", _BROWSE),
    # «استعراض» الرسميُّ ت كـ«التالي» في الصفحة نفسِها: Alt+ت يدور بينهما ولا يضغط.
    ("ButtonBrowse", "استعرا&ض..."),
    ("ButtonWizardBrowse", "استعرا&ض..."),
    ("ButtonOK", "&موافق"),
    ("BrowseDialogTitle", "اختر مجلدا"),
    ("BrowseDialogLabel", "اختر مجلدا من القائمة أدناه، ثم اضغط «موافق»."),
    # الرسميُّ `%n%أو` (رمزٌ مكسورٌ يُطبع «%») وفاصلةٌ منقوطةٌ لاتينيّة.
    ("InvalidPath", "يجب إدخال مسار كامل يبدأ بحرف القرص، مثل:%n%nC:\\APP%n%nأو مسار شبكة بالشكل:%n%n\\\\server\\share"),
    ("DirExists", "المجلد:%n%n%1%n%nموجود بالفعل. هل تريد التثبيت فيه على أي حال؟"),
    ("DiskSpaceGBLabel", "يتطلب التثبيت [gb] غيغابايت على الأقل من المساحة الحرة."),
    ("DiskSpaceMBLabel", "يتطلب التثبيت [mb] ميغابايت على الأقل من المساحة الحرة."),
    ("DiskSpaceWarning", "يتطلب التثبيت %1 ك.ب على الأقل من المساحة الحرة، والمتوفر في القرص المحدد %2 ك.ب فقط.%n%n"
                         "هل تريد المتابعة على أي حال؟"),
    ("WizardSelectProgramGroup", "اختر مجلد قائمة ابدأ"),
    ("SelectStartMenuFolderDesc", "أين تريد وضع اختصارات البرنامج؟"),
    ("SelectStartMenuFolderLabel3", "سينشئ المعالج اختصارات البرنامج في مجلد قائمة ابدأ التالي."),
    ("SelectStartMenuFolderBrowseLabel", _BROWSE),
    ("WizardSelectTasks", "اختر المهام الإضافية"),
    ("SelectTasksDesc", "ما المهام الإضافية التي تريد تنفيذها؟"),
    ("SelectTasksLabel2", "اختر المهام الإضافية التي تريد تنفيذها أثناء تثبيت [name]، ثم اضغط «التالي»."),
    # ‏`CloseApplications=force`: من يحدّث ومحرابٌ مفتوحٌ يرى هذه في صفحة التحضير.
    ("ApplicationsFound", "التطبيقات التالية تستخدم ملفات يحتاج المعالج إلى تحديثها. ننصح بأن تسمح للمعالج بإغلاقها تلقائيا."),
    ("ApplicationsFound2", "التطبيقات التالية تستخدم ملفات يحتاج المعالج إلى تحديثها. ننصح بأن تسمح للمعالج بإغلاقها تلقائيا، وسيحاول إعادة تشغيلها بعد اكتمال التثبيت."),
    ("CloseApplications", "&أغلق التطبيقات تلقائيا"),
    ("ErrorCloseApplications", "تعذر على المعالج إغلاق كل التطبيقات تلقائيا. ننصح بإغلاق التطبيقات التي تستخدم ملفات يحتاج المعالج إلى تحديثها قبل المتابعة."),
    ("PrepareToInstallNeedsRestart", "يجب إعادة تشغيل جهازك. بعد إعادة التشغيل افتح المعالج مرة أخرى لإكمال تثبيت [name].%n%nهل تريد إعادة التشغيل الآن؟"),
    ("ReadyLabel1", "المعالج جاهز الآن لتثبيت [name] على جهازك."),
    ("ReadyLabel2a", "اضغط «تثبيت» لبدء التثبيت، أو «السابق» لمراجعة الإعدادات أو تغييرها."),
    ("ReadyMemoDir", "مجلد التثبيت:"),
    ("PreparingDesc", "المعالج يستعد لتثبيت [name] على جهازك."),
    ("InstallingLabel", "يرجى الانتظار حتى يكتمل تثبيت [name] على جهازك."),
    ("StatusExtractFiles", "جار استخراج الملفات..."),
    ("StatusCreateIcons", "جار إنشاء الاختصارات..."),
    ("StatusRegisterFiles", "جار تسجيل الملفات..."),
    ("StatusRestartingApplications", "جار إعادة تشغيل التطبيقات..."),
    ("StatusCreateRegistryEntries", "جار إنشاء مفاتيح السجل..."),
    ("StatusRunProgram", "جار إنهاء التثبيت..."),
    ("FinishedHeadingLabel", "اكتمل تثبيت [name]"),
    ("FinishedLabelNoIcons", "اكتمل تثبيت [name] على جهازك."),
    ("ClickFinish", "اضغط «إنهاء» للخروج من المعالج."),
    ("FinishedRestartLabel", "لإكمال تثبيت [name] يجب إعادة تشغيل جهازك. هل تريد إعادة التشغيل الآن؟"),
    # يراه من يحدّث محرابًا وهو مفتوح: الرسميُّ بـ«إضغط» وفاصلةٍ لاتينيّةٍ ومسافتين، ويسمّي زرَّين قد
    # تكتبهما ويندوز بغير ما يكتب.
    ("SetupAppRunningError", "اكتشف المعالج أن %1 يعمل الآن.%n%nأغلق كل نوافذه ثم تابع، أو اختر الإلغاء للخروج."),
    ("UninstallAppRunningError", "اكتشف معالج الإزالة أن %1 يعمل الآن.%n%nأغلق كل نوافذه ثم تابع، أو اختر الإلغاء للخروج."),
    ("ExitSetupMessage", "لم يكتمل التثبيت بعد. إن خرجت الآن فلن يكون البرنامج مثبتا على جهازك.%n%n"
                         "يمكنك تشغيل المعالج لاحقا لإكمال التثبيت.%n%nهل تريد الخروج؟"),
    # ── «جاري» في Arabic.isl الرسميّ (6.4): صفحةُ التثبيت وسطورُ حالتها، وسببُ منع إيقاف التشغيل ──
    ("WizardInstalling", "جار التثبيت"),
    ("StatusClosingApplications", "جار إغلاق التطبيقات..."),
    ("StatusCreateDirs", "جار إنشاء المجلدات..."),
    ("StatusSavingUninstall", "جار حفظ معلومات الإزالة..."),
    ("StatusRollback", "جار التراجع عن التغييرات..."),
    ("ShutdownBlockReasonInstallingApp", "جار تثبيت %1."),
    ("ShutdownBlockReasonUninstallingApp", "جار إزالة %1."),
    ("WizardUninstalling", "جار الإزالة"),
    ("StatusUninstalling", "جار إزالة %1..."),
    ("UninstallStatusLabel", "يرجى الانتظار حتى تكتمل إزالة %1 من جهازك."),
    ("UninstalledAll", "تمت إزالة %1 من جهازك بنجاح."),
    ("UninstalledMost", "اكتملت إزالة %1.%n%nتعذرت إزالة بعض العناصر، ويمكن إزالتها يدويا."),
    # مساراتُ الخطأ والتحديث وإعادة التشغيل: الرسميُّ يقول «برنامج الإعداد» ويضع «?» وفاصلةً لاتينيّةً ومسافتين،
    # و«CannotContinue» يسمّي زرًّا «إلغاء» لا وجودَ له (الزرُّ «إلغاء الأمر»).
    ("SetupAlreadyRunning", "المعالج يعمل بالفعل."),
    ("ErrorCreatingDir", "تعذر على المعالج إنشاء المجلد «%1»."),
    ("PreviousInstallNotCompleted", "لم يكتمل تثبيت أو إزالة سابقة. أعد تشغيل جهازك لإكمالها.%n%n"
                                    "بعد إعادة التشغيل افتح المعالج مرة أخرى لإكمال تثبيت [name]."),
    ("FinishedRestartMessage", "لإكمال تثبيت [name] يجب إعادة تشغيل جهازك.%n%nهل تريد إعادة التشغيل الآن؟"),
    ("YesRadio", "نعم، أعد تشغيل ال&جهاز الآن"),  # ن لزرّ «إ&نهاء» في الصفحة نفسِها
    ("NoRadio", "&لا، سأعيد تشغيل الجهاز لاحقا"),
    ("UninstalledAndNeedsRestart", "لإكمال إزالة %1 يجب إعادة تشغيل جهازك.%n%nهل تريد إعادة التشغيل الآن؟"),
    ("ErrorRestartingComputer", "تعذر على المعالج إعادة تشغيل الجهاز. يرجى إعادة تشغيله يدويا."),
    ("SetupAborted", "لم يكتمل التثبيت.%n%nيرجى إصلاح المشكلة ثم تشغيل المعالج مرة أخرى."),
    ("CannotContinue", "لا يمكن للمعالج المتابعة. اضغط «إلغاء الأمر» للخروج."),
    ("ExistingFileNewer2", "الملف الموجود أحدث من الملف الذي سيثبته المعالج."),
]

# ‏[CustomMessages]: كلُّ ما يستعمله `code.iss` من `messages.en.isl`. ‏`&` مفتاحُ الاختصار، ولا يتكرّر في
# صفحته: «السابق» س، «التالي» ت، «إلغاء الأمر» غ — فسطحُ المكتب م.
CUSTOM_MESSAGES = [
    ("AdditionalIcons", "اختصارات إضافية:"),
    ("CreateDesktopIcon", "إنشاء اختصار على سطح ال&مكتب"),
    ("CreateQuickLaunchIcon", "إن&شاء اختصار في شريط التشغيل السريع"),
    ("AddContextMenuFiles", "إضافة «فتح في " + NAME + "» إلى القائمة المختصرة للملفات في مستكشف الملفات"),
    ("AddContextMenuFolders", "إضافة «فتح في " + NAME + "» إلى القائمة المختصرة للمجلدات في مستكشف الملفات"),
    ("AssociateWithFiles", "تسجيل " + NAME + " محررا لأنواع الملفات المدعومة"),
    ("AddToPath", "إضافة " + NAME + " إلى PATH (يتطلب إعادة تشغيل الطرفية)"),
    ("RunAfter", "تشغيل " + NAME + " بعد التثبيت"),
    ("Other", "أخرى:"),
    ("SourceFile", "ملف مصدر %1"),
    ("OpenWithCodeContextMenu", "فتح في &" + NAME),
    ("UpdatingVisualStudioCode", "جار تحديث " + NAME + "..."),
]

# رسائلُ وسيطُها `%1` اسمُ التطبيق (‏NameShort أو ShellNameShort): تكتب `NAME` بدله.
APP_NAME_ARGS = {"AddContextMenuFiles", "AddContextMenuFolders", "AssociateWithFiles", "RunAfter",
                 "OpenWithCodeContextMenu", "MihrabInstalledForAllUsers", "SetupWindowTitle",
                 "UninstallAppFullTitle"}

# ‏(٤) نافذتا `[Code]`: (المفتاح، صورُ النصّ الإنجليزيّ في المنبع، الإنجليزيّةُ لبقيّة اللغات، العربيّة).
_ADMIN_TAIL = (" Are you sure you want to continue?', mbError")
_ADMIN_HEAD = ("MsgBox('This User Installer is not meant to be run as an Administrator. If you would like to install "
               "VS Code for all users in this system, download the System Installer instead from ")
CODE_MESSAGES = [
    ("MihrabUserInstallerAsAdmin",
     tuple(_ADMIN_HEAD + url + "." + _ADMIN_TAIL for url in ("https://vscodium.com", "https://code.visualstudio.com")),
     "This installer is meant for the current user account and does not need Administrator rights. "
     "If you continue, %1 will be installed for the Administrator account only. Are you sure you want to continue?",
     "هذا المعالج مخصص لحساب المستخدم الحالي ولا يحتاج إلى صلاحيات المسؤول. إن تابعت فسيقتصر تثبيت " + NAME
     + " على حساب المسؤول. هل تريد المتابعة؟",
     ", mbError"),
    ("MihrabInstalledForAllUsers",
     ("MsgBox('{#NameShort} is already installed on this system for all users. We recommend first uninstalling that "
      "version before installing this one. Are you sure you want to continue the installation?', mbConfirmation",),
     "%1 is already installed on this system for all users. We recommend first uninstalling that version before "
     "installing this one. Are you sure you want to continue the installation?",
     NAME + " مثبت على هذا الجهاز لكل المستخدمين. ننصح بإزالة تلك النسخة قبل تثبيت هذه. هل تريد متابعة التثبيت؟",
     ", mbConfirmation"),
]
APP_NAME_ARGS.add("MihrabUserInstallerAsAdmin")

# عنوانُ الصفحة العريض [UXJ-01]: خانتُه في المعالج 16 نقطةً بقياس 9pt، والألفُ واللامُ في Segoe UI العريض أعلى منها،
# فتُقصّ قممُها عند حافّة الخانة («اختر مكان التثبيت»، «جار التثبيت»). قِيس على عدّاء ويندوز: إنزالُ الخانة ينزل
# خطَّ القصّ معها ويغطّي همزةَ سطر الوصف تحتها؛ وخطُّ Tahoma العريض (خطُّ واجهة ويندوز العربيّ) يتّسع للحرف كاملًا.
# فيُبدَّل خطُّ العنوان وحدَه، وفي العربيّة وحدَها. و`InitializeWizard` لا يعرّفه المنبعُ ولا VSCodium.
HEADING_PROC = (
    "// " + MARK + " [UXJ-01]: عنوان الصفحة العريض بخط Tahoma في العربية: Segoe UI العريض يقص قمم الألف واللام\n"
    "procedure InitializeWizard();\n"
    "begin\n"
    "  if ActiveLanguage() = '" + LANGUAGE + "' then\n"
    "    WizardForm.PageNameLabel.Font.Name := 'Tahoma';\n"
    "end;\n"
)

_LANG_LINE = ('Name: "' + LANGUAGE + '"; MessagesFile: "compiler:Languages\\Arabic.isl,'
              '{#RepoDir}\\build\\win32\\i18n\\messages.en.isl" {#LocalizedLanguageFile}')

_SECTIONS = ("; " + MARK + " [INS-01]: رسائلُ المعالج العربيّة (تغلب ما في ملفّات الرسائل)\n"
             "[Messages]\n"
             + "".join(LANGUAGE + "." + k + "=" + v + "\n" for k, v in MESSAGES)
             + "\n[CustomMessages]\n"
             + "".join(LANGUAGE + "." + k + "=" + v + "\n" for k, v in CUSTOM_MESSAGES)
             # نافذتا `[Code]`: بلا بادئةٍ لكلّ اللغات، ثمّ العربيّةُ تغلب.
             + "".join(k + "=" + en + "\n" + LANGUAGE + "." + k + "=" + ar + "\n"
                       for k, _forms, en, ar, _tail in CODE_MESSAGES)
             + "\n[InstallDelete]")

# (صور المرساة، البديل، العدد المتوقَّع). المراسي بلا نهاية سطر: الملفُّ LF في المنبع وCRLF في شجرةٍ
# استُنسخت بـ`core.autocrlf`، و`_write_atomic` يوحّد ما أُدرج على نهايات الملفّ.
FILES = [
    (
        "build/win32/code.iss",
        MARK,
        [
            (("ShowLanguageDialog=auto",),
             "ShowLanguageDialog=no\nLanguageDetectionMethod=none\nUsePreviousLanguage=no", 1),
            (("[Languages]",), "[Languages]\n" + _LANG_LINE, 1),
        ]
        # المرساةُ بلا نهاية سطر، فنهايةُ سطر [Code] الأصليّةُ تختم الإجراء.
        + [(("[Code]",), "[Code]\n" + HEADING_PROC[:-1], 1)]
        + [(forms, "MsgBox(FmtMessage(CustomMessage('" + k + "'), ['{#NameShort}'])" + tail, 1)
           for k, forms, _en, _ar, tail in CODE_MESSAGES]
        + [(("[InstallDelete]",), _SECTIONS, 1)],
    ),
]

# لغةٌ بالاسم نفسِه في المنبع (لو قُبل مقترحُ م-٤٥) تجعل سطرَنا الثاني، فيرفضه ISCC بعد ساعة.
_UPSTREAM_ADOPTED = re.compile(r'^Name: "' + LANGUAGE + r'";', re.M)


def _read(path):
    with io.open(path, encoding="utf-8", newline="") as f:
        return f.read()


def _write_atomic(path, text):
    # [CRLF-01] المُدرَجُ يتبع نهاياتِ الملفّ (انظر patch_win_metadata.py).
    _crlf = text.count("\r\n")
    if _crlf > text.count("\n") - _crlf:
        text = text.replace("\r\n", "\n").replace("\n", "\r\n")

    tmp = path + ".mihrab-tmp"
    try:
        with io.open(tmp, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(tmp, path)
    except OSError:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise


def _apply(root, relpath, mark, edits):
    """يطبّق تعديلات ملفٍّ واحد. يعيد True نجاحًا (أو تخطّيًا)، False إخفاقًا."""
    path = os.path.join(root, relpath.replace("/", os.sep))
    try:
        text = _read(path)
    except OSError as e:
        print("⚠️ تعذّر فتح %s: %s" % (relpath, e), file=sys.stderr)
        return False

    if mark in text:
        print("  ⏭️  %s — مُرقَّع مسبقًا." % relpath)
        return True

    if _UPSTREAM_ADOPTED.search(text):
        print("⚠️ %s: في المنبع لغةٌ باسم \"%s\" — قُبل مقترحُ م-٤٥؟ احذف سطرَ اللغة من المرقِّع ورسائلَه التي"
              " صارت في المنبع." % (relpath, LANGUAGE), file=sys.stderr)
        return False

    for forms, new, count in edits:
        # المرساةُ مرّةً واحدةً بالضبط: مرّتان تعنيان أنّنا نستبدل موضعًا لم نقرأه.
        hit = None
        for form in forms:
            n = text.count(form)
            if n == count:
                hit = form
                break
            if n > count:
                print("⚠️ %s: المرساة وُجدت %d مرّة والمتوقَّع %d — تغيّر المنبع؟\n"
                      "   المرساة: %s" % (relpath, n, count, form[:100]), file=sys.stderr)
                return False
        if hit is None:
            print("⚠️ %s: لا مرساةَ من %d — تغيّر المنبع؟\n   المُجرَّب: %s"
                  % (relpath, len(forms), " · ".join(f[:60] for f in forms)),
                  file=sys.stderr)
            return False
        text = text.replace(hit, new, count)

    try:
        _write_atomic(path, text)
    except OSError as e:
        print("⚠️ تعذّر كتابة %s: %s" % (relpath, e), file=sys.stderr)
        return False
    print("  ✅ %s" % relpath)
    return True


def main():
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_installer_arabic.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    root = sys.argv[1]

    ok = True
    for relpath, mark, edits in FILES:
        if not _apply(root, relpath, mark, edits):
            ok = False

    if not ok:
        print("❌ رقعةُ المثبِّت العربيّ لم تكتمل.", file=sys.stderr)
        return 1
    print("✅ رُقِّع المثبِّت: العربيّةُ لغتُه الأولى والوحيدةُ المعروضة.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
