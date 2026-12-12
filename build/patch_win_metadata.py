#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بياناتُ نسخةِ ويندوز في الثنائيّات المشحونة (‏VERSIONINFO) — الطبقة 3.

## العطب، مقيسًا على المشحون

فحصنا `VersionInfo` لكلّ ‎exe/dll‎ في حزمة ‏1.126.05942 فوجدنا ثلاثةَ ملفّاتٍ تحمل
اسمَ منتَجِنا ونسبةَ ناشرٍ ليست لنا:

| الملفّ | ‏ProductName | ‏CompanyName | ‏LegalCopyright |
|---|---|---|---|
| `Mihrab.exe` | محراب | ‏**VSCodium** | ‏(C) 2026 **VSCodium** |
| `…/ripgrep-universal/bin/win32-x64/rg.exe` | محراب | ‏**VSCodium** | ‏(C) 2026 **VSCodium** |
| `bin/mihrab-tunnel.exe` | محراب | ‏**Microsoft Corporation** | ‏(C) 2026 **Microsoft** |

وهذه ليست زينةً في لوحة الخصائص: `CompanyName` هو ما يعرضه ويندوز ناشرًا، وما تقرؤه
أدواتُ الجرد وسياساتُ AppLocker. وملفٌّ باسم `mihrab-tunnel.exe` ينسب نفسَه إلى
مايكروسوفت **نسبةٌ خاطئةٌ لجهةٍ حقيقيّة**، لا مجرّدُ حقلٍ متروك.

## ولماذا الآن

لأنّ التوقيعَ يجعلها تناقضًا لا سهوًا: الموقِّعُ الذي يُظهره ويندوز هو ‏SignPath Foundation
(الشهادةُ صادرةٌ لها)، فبياناتُ الملفّ وحدَها تقول لأيّ مشروعٍ هو. فإن قالت «‏VSCodium» أو
«‏Microsoft» نسب الملفُّ نفسَه إلى غير المشروع الذي وُقِّع له. وشروطُ SignPath للمشاريع المفتوحة
تشترط صراحةً أن تحمل الثنائيّاتُ الموقَّعةُ بياناتِ منتَجٍ صحيحةً ومفروضة.

## ولماذا لم يمسكه حارس

حرّاسُ الهويّة عندنا (‏L0 وL2) يسألون `product.json` والنصَّ المُصيَّر — وهذان صحيحان
تمامًا: `nameLong=محراب`. أمّا `VERSIONINFO` فمَورِدُه مصادرُ البناء لا المنتَج، ولم
يكن في نطاق أيّ فحص. أضفنا الحارسَ مع الرقعة لا بعدها.

## المصادرُ الخمسة

أربعةٌ يضبطها VSCodium بـ`replace` في `prepare_vscode.sh` (فيرث محرابٌ اسمَهم)، والخامس
لم تبلغه يدُهم فبقي على نصّ مايكروسوفت:

  ‏`build/lib/electron.ts`      ⇐ حزمةُ Electron نفسُها (`Mihrab.exe`)
  ‏`build/gulpfile.vscode.ts`   ⇐ `rcedit` على الوحدات الأصليّة المرافقة (`rg.exe`) — **نداؤه يسقط [SIGN-03]**
  ‏`build/gulpfile.reh.ts`      ⇐ المثلُ لبناء الخادم البعيد — ونداؤه يسقط كذلك
  ‏`build/win32/code.iss`       ⇐ **المثبِّت**: `AppPublisher` وثلاثةُ عناوين، واسمُ المنتَج وحقوقُه
  ‏`cli/build.rs`               ⇐ مواردُ Rust لـ`mihrab-tunnel.exe`

**والخامسُ في الترتيب أوّلُ ما يراه المستخدم**: `AppPublisher` هو عمودُ «الناشر» في
«إضافةُ برامجَ وإزالتها»، وهو في نافذة المثبِّت نفسِها. ولم يظهر في مسحِنا الأوّل لأنّ
الحزمةَ المضغوطةَ لا تحمل مثبِّتًا — ينكشف أوّلَ ما يُبنى واحد.

ويُرقَّع بناءُ الخادم ولو لم يُشحَن اليومَ في سطح المكتب: العطبُ واحدٌ والكلفةُ سطران،
وتركُه يعني أن يعود حين يُنشَر.

## ولا اسمَ لنا على ثنائيّات الأطراف الأخرى [SIGN-03]

كان المرقِّعُ يجعل `rcedit` يكتب اسمَنا مكانَ اسم VSCodium على `rg.exe` و`*.node` — 21 ملفًّا في
‏1.143.18259 ليست لنا، وأصولُها في `node_modules` بلا بياناتٍ وبلا توقيع (قِيس). ومايكروسوفت تختمها
لأنّها توقّعها كلَّها؛ ونحن لا نوقّعها (المثبِّتُ وحدَه)، فالختمُ ادّعاءُ حقوقِ ripgrep ومايكروسوفت
داخل مثبِّتٍ نطلب توقيعَه. فصار المرقِّعُ يُسقط نداءَ المهمّة نفسِها، وتُشحن الملفّاتُ كما وصلت؛
ويقيس ذلك على الحزمة `[SIGN-03]` في `tests/bundle/check_injected.py`. ولا أثرَ وظيفيّ: لا يقرأ
‏VERSIONINFO مُحمِّلُ ويندوز ولا Node، والمثبِّتُ يكتب الملفّاتِ بلا مقارنة نُسَخ (‏`ignoreversion`).

## والمثبِّتُ وحدَه يحمل `ProductName` لاتينيًّا [SIGN-02]

المثبِّتُ هو الملفُّ الوحيدُ الذي يُوقَّع (‏`docs/سياسة-توقيع-الشيفرة.md`)، وقيودُ SignPath تطابق
`ProductName` فيه باسم المشروع المسجَّل عندهم، ‏`Mihrab`. وInno يأخذه افتراضًا من `AppName`
(‏`{#NameLong}` = محراب) فيُضبط صراحةً بـ`VersionInfoProductName`. أمّا ثنائيّانا غيرُ
الموقَّعَين (‏`Mihrab.exe` و`mihrab-tunnel.exe`) فيبقيان على «محراب»: العربيّةُ حيث تُقرأ، ولا قيدَ عليهما.

و`LegalCopyright` كان فارغًا: Inno يأخذه من `AppCopyright`، والمنبعُ لا يكتبه. **والسنةُ تُقرأ من
‏`build/lib/electron.ts` في الشجرة نفسِها** — مصدرِ سنةِ `Mihrab.exe`، وهي فيه نصٌّ مكتوبٌ في المنبع لا
ساعةُ البناء. فساعةُ البناء (‏`GetDateTimeString` في Inno) كانت ستفترق عنها من أوّل يناير حتّى يغيّر
المنبعُ نصَّه، ويسقط فحصُ `[SIGN-02]` على كلّ بناء. وإن لم تقع السنةُ فيه مرّةً واحدةً بالضبط فشل المرقِّع بلا كتابة.

**وInno يكتب «(C)» رمزًا «©»**
في بيانات الملفّ أيًّا كان الحقل (قِيس على ‏ISCC 6.4: ‏`AppCopyright` و`VersionInfoCopyright`
سواء)، فنصُّ المثبِّت «Copyright © …» ونصُّ الثنائيّات «Copyright (C) …» — والفرقُ منه لا منّا.
(ونصٌّ ليس ASCII في `code.iss` يقرؤه ‏ISCC 6.4 صحيحًا بلا BOM — قِيس أيضًا.)

## والسنةُ خارجَ المرساة عمدًا

المنبعُ يكتب `Copyright (C) <سنة> VSCodium. All rights reserved`، والسنةُ تتغيّر معه كلّ
عام. فلو رست الرقعةُ على السطر كاملًا لانكسر البناءُ كلَّ أوّلِ يناير بلا سببٍ يخصّنا.
المرساةُ هنا ما **بعد** السنة (` VSCodium. All rights reserved',`)، فتبقى السنةُ متدفّقةً
من المنبع ولا نستبدل إلّا الجهة.

## ولا «All rights reserved»

محرابٌ تحت MIT، و«كلُّ الحقوق محفوظة» نقيضُ ما ترخّصه. النصُّ الجديد يقول صاحبَ الحقوق
كما في `LICENSE` ‏(‏`The Mihrab contributors`) والرخصةَ باسمها — والملفُّ التنفيذيُّ أوّلُ ما يقرؤه من يسأل «لمن هذا البرنامج؟».

يُشغَّل **بعد** `prepare_vscode.sh` (مثلَ بقيّة مرقِّعاتنا) فيرى نصَّ VSCodium لا نصَّ
مايكروسوفت في الثلاثة الأولى. idempotent عبر الوسم `mihrab-win-metadata`. كتابة ذرّيّة.

الاستعمال: python build/patch_win_metadata.py <جذر مصدر vscode>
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


# عناوينُ المشروع من urls.json عبر ‏`build/lib` بجوار المرقِّع: المنفِّذُ يشغّله من مكانه في المستودع
# [URL-04 · L3-03]. ويُستورَد بلا بايتكود: لا يترك المرقِّعُ `__pycache__` في build/lib.
_HERE = os.path.dirname(os.path.abspath(__file__))
_LIB = os.path.join(_HERE, "lib")
if not os.path.isfile(os.path.join(_LIB, "urls.py")):
    sys.exit("❌ لا build/lib/urls.py بجوار المرقِّع (" + _HERE + ") — يُشغَّل من build/ في المستودع "
             "(‏patches/apply.py)، لا من نسخةٍ في موضعٍ آخر [URL-04]")
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
sys.path.insert(0, _LIB)
try:
    import urls  # noqa: E402
    import licensing  # noqa: E402  ‏[LIC-01] صاحبُ الحقوق والرخصةُ من المصدر الواحد
finally:
    sys.dont_write_bytecode = _dwb
    sys.path.remove(_LIB)

MARK = "mihrab-win-metadata"

# هويّةُ الناشر: **محراب.**
#
# كُتب أوّلًا اسمُ منظّمةٍ سابقة قياسًا على ما كان يومَها في `win32AppUserModelId`.
# وذاك خطأٌ في القراءة: المعرِّفُ نطاقٌ (‏`المنظّمة.المنتَج`) لا يُعرَض لأحد، و`CompanyName`
# سطرٌ **يقرؤه المطوّر** في خصائص الملفّ.
#
# والفرقُ ليس ذوقًا. محرابٌ «منصّةُ تطويرٍ عربيّةٌ تستضيف اللغات»، فناشرٌ اسمُه لغةٌ
# بعينها ينقض ذلك في أوّل نافذةٍ يفتحها من يتفحّص الملفّ — ويصرف مطوّرًا لا يكتب تلك
# اللغةَ عن أداةٍ بُنيت له هو أيضًا. حقلٌ واحدٌ يزن ما تزنه صفحةُ تعريف.
#
# ولاتينيٌّ لا عربيّ: قواعدُ AppLocker وأدواتُ الجرد وقواعدُ سمعةِ الناشر تطابق هذا
# الحقلَ نصًّا. والعربيّةُ حاضرةٌ حيث تُقرأ فعلًا — `ProductName` = محراب.
#
# **والمعرِّفان تغيّرا بعدها**: `win32AppUserModelId` صار `Mihrab.Mihrab` و
# `darwinBundleIdentifier` صار `dev.mihrab.ide`، حين انتقل محرابٌ إلى منظّمته.
# وذلك التغييرُ ليس من جنس هذا الحقل: هما نطاقان لا سلاسلُ عرض، وتغييرُ الأوّل يفكّ
# ارتباطَ الاختصارات المثبَّتة في شريط المهامّ، والثاني يقطع استمراريّةَ هويّة التطبيق
# على macOS — فلا يُغيَّران إلّا في لحظةٍ تُدفَع كلفتُها عمدًا، وقد دُفعت مرّةً وحدةً
# بإصدارٍ واحدٍ منشور. **ولا يُغيَّران ثانيةً بعد اليوم.**
COMPANY = "Mihrab"
# ‏`ProductName` في المثبِّت (الملفِّ الموقَّع وحدَه) [SIGN-02]: اسمُ المشروع المسجَّلُ في SignPath.
PRODUCT_SIGNED = "Mihrab"
# ‏`LegalCopyright` بصيغة الرخصة نفسِها في كلّ مكان [LIC-01]: صاحبُها كما في سطر LICENSE الأوّل، واسمُها.
COPYRIGHT_TAIL = " " + licensing.HOLDER + " — " + licensing.SPDX + " License"

# **ولكلّ مرساةٍ صورتان، لأنّ للملفّ حالتين.** يُشغَّل هذا المرقِّعُ في البناء **بعد**
# ‏`prepare_vscode.sh` فيجد نصَّ VSCodium؛ ويُشغَّل في `dev_sync.py` وفي L1 على شجرةٍ
# **نظيفةٍ من مايكروسوفت** فيجد نصَّها هي. وصورةٌ واحدةٌ كانت ستجعل الفحصَ الذي يُفترَض
# أن يحرس الرقعةَ هو أوّلَ ما يسقط عليها. تُجرَّب الصورتان بالترتيب، وواحدةٌ منهما
# يجب أن تقعَ مرّةً واحدةً بالضبط — لا صفرًا ولا اثنتين.
#
# ‏`electron.ts` يستبدل فيه `prepare_vscode.sh` بـ`VSCodium` مضروبًا، فصورتُه الأولى نصُّ VSCodium.
_CO_TS = ("companyName: 'VSCodium',", "companyName: 'Microsoft Corporation',")
_CP_TS = (" VSCodium. All rights reserved',", " " + COMPANY + ". All rights reserved',",
          " Microsoft. All rights reserved',")

# سنةُ حقوق `Mihrab.exe` كما يكتبها المنبعُ في `electron.ts` — بأيٍّ من صاحبَيه (قبل ترقيعه أو بعده).
_EXE_YEAR = re.compile(r"copyright: 'Copyright \(C\) (\d{4}) ")
EXE_YEAR_SOURCE = "build/lib/electron.ts"


def exe_year(root):
    """⇒ سنةُ حقوق `Mihrab.exe` من `electron.ts` في الشجرة، أو None إن لم تقع مرّةً واحدةً بالضبط."""
    try:
        found = _EXE_YEAR.findall(_read(os.path.join(root, *EXE_YEAR_SOURCE.split("/"))))
    except OSError:
        return None
    return found[0] if len(found) == 1 else None


# خانةٌ في نصّ الاستبدال يملؤها `_apply` بسنة `Mihrab.exe` من الشجرة نفسِها [SIGN-02]: الاستبدالُ يبقى نصًّا
# (يقيس شكلَه L0 كسائر الاستبدالات)، والسنةُ وحدَها تُقرأ عند الترقيع.
EXE_YEAR_SLOT = "{{mihrab:exe-year}}"


# نداءُ المهمّة في الملفَّين بنصٍّ واحد، بعيدٌ عن رقعة VSCodium ‏59 (تلك تمسّ جسمَ الدالّة لا نداءَها).
_CALL = ("packageTasks.push(patchWin32DependenciesTask(destinationFolderName));",)
_NO_CALL = "void patchWin32DependenciesTask; // " + MARK + ": ثنائيّاتُ الأطراف الأخرى تُشحن كما وصلت [SIGN-03]"


# ملفٌّ رُقِّع بنسخةٍ أقدمَ من المرقِّع يحمل الوسمَ ولا يحمل ما أُضيف بعدها، فيُتخطّى بصمتٍ ويُبنى
# مثبِّتٌ بلا اسمٍ لاتينيٍّ ولا حقوق — يراه `[SIGN-02]` بعد ساعة، ولا يقول السبب. فالمسبارُ يقوله هنا.
# ‏{الملفّ: (الوسمُ في الرسالة، نصوصٌ يجب أن تحضر، نصوصٌ يجب أن تغيب)}.
STALE_PROBES = {
    "build/win32/code.iss": ("[SIGN-02]", ("\nVersionInfoProductName=" + PRODUCT_SIGNED, "\nAppCopyright=Copyright (C) "), ()),
    # نسخةٌ قبل [SIGN-03] رقّعت `rcedit` بالوسم نفسِه وأبقت النداء؛ وشجرةٌ فيها السطران معًا (تحريرٌ يدويٌّ أو دمجٌ
    # ناقص) تُشحن مختومة — فالنداءُ نفسُه يجب أن يغيب.
    "build/gulpfile.vscode.ts": ("[SIGN-03]", (_NO_CALL,), _CALL),
    "build/gulpfile.reh.ts": ("[SIGN-03]", (_NO_CALL,), _CALL),
}

FILES = [
    # (١) حزمةُ Electron: منها `CompanyName`/`LegalCopyright` في `Mihrab.exe`.
    (
        "build/lib/electron.ts",
        MARK,
        [
            (_CO_TS, "companyName: '" + COMPANY + "', // " + MARK, 1),
            (_CP_TS, COPYRIGHT_TAIL + "',", 1),
        ],
    ),
    # (٢) **لا `rcedit` على ثنائيّات الأطراف الأخرى [SIGN-03].** مهمّةُ المنبع `patchWin32DependenciesTask`
    #     تكتب بياناتِ نسختنا (الجهة والمنتَج والحقوق) على كلّ `*.node` و`rg.exe` في الحزمة — 21 ملفًّا
    #     ليست لنا، وأصولُها بلا بياناتٍ وبلا توقيع (قِيس). ومايكروسوفت تكتبها لأنّها توقّعها كلَّها؛ ونحن
    #     لا نوقّعها، فالكتابةُ ادّعاءُ حقوقِ ripgrep ومايكروسوفت داخل مثبِّتٍ نطلب توقيعَه. فيسقط النداءُ
    #     وتبقى الدالّةُ مُشارًا إليها (‏`noUnusedLocals` في `build/tsconfig.json`)، والملفّاتُ تُشحن كما وصلت.
    (
        "build/gulpfile.vscode.ts",
        MARK,
        [(_CALL, _NO_CALL, 1)],
    ),
    # (٣) المثلُ لبناء الخادم البعيد — لا يُشحَن في سطح المكتب اليومَ ويُرقَّع كي لا
    #     يعود العطبُ حين يُنشَر.
    (
        "build/gulpfile.reh.ts",
        MARK,
        [(_CALL, _NO_CALL, 1)],
    ),
    # (٥) **سكربتُ Inno Setup — وهو الأظهرُ من الخمسة.** `AppPublisher` هو ما تعرضه
    #     «إضافةُ برامجَ وإزالتها» في عمود الناشر، وما تقرؤه نافذةُ المثبِّت نفسُها.
    #     وثلاثةُ عناوينَ تحته تقود إلى موقع VSCodium: الناشرُ والدعمُ والتحديثات.
    #     ولم يظهر هذا في مسحِنا الأوّل لأنّه **لا يُشحَن في الحزمة المضغوطة** — يظهر
    #     أوّلَ ما يُبنى مثبِّت، أي في الخطوة التالية بالضبط.
    (
        "build/win32/code.iss",
        MARK,
        [
            (("AppPublisher=VSCodium", "AppPublisher=Microsoft Corporation"),
             "AppPublisher=" + COMPANY + "\n; " + MARK
             + "\nVersionInfoProductName=" + PRODUCT_SIGNED
             + "\nAppCopyright=Copyright (C) " + EXE_YEAR_SLOT + COPYRIGHT_TAIL, 1),
            (("AppPublisherURL=https://vscodium.com/",
              "AppPublisherURL=https://code.visualstudio.com/"),
             "AppPublisherURL=" + urls.get("site"), 1),
            (("AppSupportURL=https://vscodium.com/",
              "AppSupportURL=https://code.visualstudio.com/"),
             "AppSupportURL=" + urls.get("repo") + "/issues", 1),
            (("AppUpdatesURL=https://vscodium.com/",
              "AppUpdatesURL=https://code.visualstudio.com/"),
             "AppUpdatesURL=" + urls.get("repo") + "/releases", 1),
        ],
    ),
    # (٤) مواردُ Rust لـ`mihrab-tunnel.exe`. **الوحيدُ الذي يقول «مايكروسوفت» في المشحون**:
    #     ‏`prepare_vscode.sh` يستبدل في `build/lib/electron.ts` وحدَه، فلم تبلغه يدُهم —
    #     فصورتُه واحدةٌ لا صورتان.
    (
        "cli/build.rs",
        MARK,
        [
            (('res.set("CompanyName", "Microsoft Corporation");',),
             'res.set("CompanyName", "' + COMPANY + '"); // ' + MARK, 1),
            ((' Microsoft. All rights reserved");',),
             COPYRIGHT_TAIL + '");', 1),
        ],
    ),
]


def _read(path):
    with io.open(path, encoding="utf-8", newline="") as f:
        return f.read()


def _write_atomic(path, text):
    # ── [CRLF-01] المُدرَجُ يتبع نهاياتِ الملفّ ─────────────────────────────
    # سطورُ الحقن مكتوبةٌ بـ`\n` في مصدر المُرقِّع، والملفُّ يُقرأ ويُكتَب بـ
    # `newline=""` (بلا ترجمة) كي يعود كما وُجِد. وشجرةُ ويندوز تُستنسَخ
    # بـ`core.autocrlf` مفعَّلًا، فالحقنُ يُنتج ملفًّا **مختلطَ النهايات**: يُصرَّف
    # ويُشحَن، ولا يُرى في المحرّر، ويُفسِد كلَّ فرقٍ بعده.
    #
    # والقاعدةُ تُقرأ من النصّ نفسِه لا من نسخةٍ سابقة، فتصلح لكلّ مسارٍ يمرّ من
    # هنا وتبقى idempotent: ملفٌّ أغلبُه CRLF يُوحَّد إليه، وملفُّ LF لا يُمَسّ.
    _crlf = text.count("\r\n")
    if _crlf > text.count("\n") - _crlf:
        text = text.replace("\r\n", "\n").replace("\n", "\r\n")

    tmp = path + ".mihrab-tmp"
    with io.open(tmp, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    os.replace(tmp, path)


def _apply(root, relpath, mark, edits):
    """يطبّق تعديلات ملفٍّ واحد. يعيد True نجاحًا (أو تخطّيًا)، False إخفاقًا."""
    path = os.path.join(root, relpath.replace("/", os.sep))
    try:
        text = _read(path)
    except OSError as e:
        print("⚠️ تعذّر فتح %s: %s" % (relpath, e), file=sys.stderr)
        return False

    if mark in text:
        norm = text.replace("\r\n", "\n")
        tag, need, lack = STALE_PROBES.get(relpath, ("", (), ()))
        missing = [p.strip() for p in need if p not in norm]
        left = [p.strip() for p in lack if p in norm]
        if missing or left:
            print("⚠️ %s: فيه الوسمُ %s %s — رُقِّع بنسخةٍ أقدمَ من المرقِّع أو حُرِّر بعده؛ أعد تحضيرَ شجرة المنبع "
                  "(‏build/prepare.sh) %s" % (relpath, mark, " · ".join(["بلا %r" % p for p in missing]
                                                                       + ["ومعه %r" % p for p in left]), tag),
                  file=sys.stderr)
            return False
        print("  ⏭️  %s — مُرقَّع مسبقًا." % relpath)
        return True

    for forms, new, count in edits:
        # المرساةُ مرّةً واحدةً بالضبط: مرّتان تعنيان أنّنا نستبدل موضعًا لم نقرأه،
        # والإخفاقُ حينها أسلمُ من النجاح. وتُجرَّب الصورُ بالترتيب — أوّلُ صورةٍ تقع
        # مرّةً هي المقصودة، وصورةٌ تقع مرّتين تُوقِف ولا تُتخطّى.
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
        if EXE_YEAR_SLOT in new:
            year = exe_year(root)
            if year is None:
                print("⚠️ %s: سنةُ الحقوق (‏copyright: 'Copyright (C) <سنة> …') لا تقع مرّةً واحدةً — تغيّر "
                      "المنبع؟ [SIGN-02]" % EXE_YEAR_SOURCE, file=sys.stderr)
                return False
            new = new.replace(EXE_YEAR_SLOT, year)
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
        print("الاستعمال: python patch_win_metadata.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    root = sys.argv[1]

    ok = True
    for relpath, mark, edits in FILES:
        if not _apply(root, relpath, mark, edits):
            ok = False

    if not ok:
        print("❌ رقعةُ بيانات نسخةِ ويندوز لم تكتمل.", file=sys.stderr)
        return 1
    print("✅ رُقِّعت بياناتُ النسخة (‏CompanyName/LegalCopyright ⇐ %s)." % COMPANY)
    return 0


if __name__ == "__main__":
    sys.exit(main())
