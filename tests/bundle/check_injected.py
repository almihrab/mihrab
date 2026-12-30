#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L2 — تأكيدات ما بعد البناء: الكود المحقون وصل الحزمة المشحونة فعلًا (ثوانٍ).

L1 يضمن أنّ الرُقَع **طبَّقت على المصدر**؛ L2 يضمن أنّها **نجت من التحزيم/التصغير** إلى
`workbench.desktop.main.{js,css}` المشحون، وأنّ الـartifacts سليمة (exe، عربيّ افتراضيّ).

**تغطية تمثيليّة لا شاملة:** يفحص العلامات القابلة للاكتشاف نصّيًّا (أصناف CSS + سلاسل JS
حرفيّة تنجو من التصغير). الرُقَع العدديّة/المنطقيّة (minimap setLeft، margin، viewLayout…)
لا تُخلّف سلاسل ⇒ تغطّيها الطبقة الوقتيّة L3. سقوط فئة كاملة يُمسَك هنا.

الاستعمال: python tests/bundle/check_injected.py   (يتطلّب بناءً؛ يتخطّى بلطف إن غاب)
"""
import base64
import glob
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import urllib.parse

# الفحصُ يستورد وحداتٍ من build/ (‏mihrab_brand · patch_extension_nls · المرقِّعات): لا `__pycache__` يُكتَب
# فيه من فحصٍ للقراءة (مراجعةُ الاختبارات، القسم 2).
sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # لا `__pycache__` في build/lib
import manifests  # noqa: E402
sys.dont_write_bytecode = _dwb
M = manifests.patches(ROOT)
B = manifests.branding(ROOT)
# وجهة التوزيع. الافتراضيّ هو ما ينتجه build/build.sh؛ و`MIHRAB_DIST_ROOT` يسمح بفحص
# حزمةٍ غُلِّفت في مجلّد آخر — لزِمنا حين حجب قفلُ نظام ملفّات (مقبض مُسرَّب لا تملكه أيّ
# عمليّة) المجلّدَ المعتاد، فغلّفنا جانبًا. لا يغيّر ما يُفحَص، بل أين يُقرأ.
# **يُشتقّ من المنصّة لا يُثبَّت.** كان `VSCode-win32-x64` حرفيًّا، فعلى لينكس — وهي
# المنصّةُ التي تُنتج بناءَ الويب المنشور — لا يوجد المجلّدُ فيصير `packaged=False`
# فتُتخطّى **كلُّ** فحوص `@check` وتُحسَب نجاحًا. أي أنّ خمسةً وسبعين حارسًا يصمتون
# على المنصّة التي يهمّ فيها أن يتكلّموا. والاصطلاحُ يطابق `build/build.sh`.
def overlay_update(mj, wset, clear, win_os):
    """‏[GP-04] لونُ طبقة أزرار النظام في كلّ تحديث (‏setTitleBarOverlay على النافذة نفسِها): شفّافٌ إن كانت النافذةُ في مجموعة
    الزجاج ‏`wset`، أو ‏`isWindows` وليست في مجموعة الوكلاء. ‏mihrabClearOverlay تبقى باسمها أو تُدمَج في موضعها (بقوسين أو بلا) —
    فيُقبل الثلاثةُ ويُقاس جسمُها. ⇒ ‏(اللون الشفّاف، اسمُ مجموعة الوكلاء) أو ‏None. و‏`win_os` اسمُ ‏isWindows في الحزمة."""
    def body(w):
        return re.escape(wset) + r'\.has\(' + w + r'\)\|\|' + re.escape(win_os) + r'&&!([\w$]+)\.has\(' + w + r'\)'
    head = r'(?<![\w$])([\w$]+)\.setTitleBarOverlay\(\{color:'
    tail = r'\?(' + clear + r'):'
    m = re.search(head + r'([\w$]+)\(\1\)' + tail, mj)
    if m:
        fnb = re.search(r'function ' + re.escape(m.group(2)) + r'\(([\w$]+)\)\{return ' + body(r'\1') + r'\}', mj)
        return (m.group(3), fnb.group(2)) if fnb else None
    for form in (r'\(' + body(r'\1') + r'\)', body(r'\1')):
        m = re.search(head + form + tail, mj)
        if m:
            return (m.group(3), m.group(2))
    return None


def sessions_registered(mj, oset):
    """‏[GP-04] نافذةُ الوكلاء تُسجَّل في مجموعة الطبقة المُصمَتة ‏`oset` بعد إنشائها (‏a&&b.add أو ‏if(a)b.add)."""
    return bool(re.search(r'\.isSessionsWindow(?:&&|\)\{?)' + re.escape(oset) + r'\.add\(this\._win\)', mj))


def _default_dist():
    import platform
    sysname = platform.system()
    arch = {"AMD64": "x64", "x86_64": "x64", "arm64": "arm64", "aarch64": "arm64"}.get(
        platform.machine(), "x64")
    name = {"Windows": f"VSCode-win32-{arch}",
            "Linux":   f"VSCode-linux-{arch}",
            "Darwin":  f"VSCode-darwin-{arch}"}.get(sysname, f"VSCode-win32-{arch}")
    return os.path.join(ROOT, ".upstream", name)


DIST = os.environ.get("MIHRAB_DIST_ROOT") or _default_dist()
# macOS: المخرَجُ حزمةُ `.app` واسمُها عربيٌّ مشتقٌّ من nameLong، فيُحلّ بالبحث.
if not os.path.isdir(os.path.join(DIST, "resources")) and os.path.isdir(DIST):
    import glob as _g
    _apps = _g.glob(os.path.join(DIST, "*.app", "Contents", "Resources", "app"))
    if _apps:
        DIST = os.path.dirname(os.path.dirname(_apps[0]))
APP = os.path.join(DIST, "resources", "app")
OUT = os.path.join(APP, "out")
# **مصدر بديل لعلامات الحزمة — مكافئ لا تنازل.** مهمّة L2 المُعلَنة أعلاه هي أنّ الحقن
# «نجا من التحزيم/التصغير». وناتج التصغير هو `out-vscode-min/`، ومهمّة التحزيم في
# ‏`build/gulpfile.vscode.ts:262` تنسخه حرفيًّا: `gulp.src(out + '/**')` ثمّ إعادة تسمية
# المجلّد إلى `out/` فقط — بلا أيّ تحويل للمحتوى. فملفّا workbench.desktop.main.{js,css}
# في الاثنين **متطابقان بايتيًّا بالبناء**، ومِجَسّاتُنا نصّيّة عليهما وحدهما.
# فحين تغيب الحزمة (أو يفشل تغليفها لسببٍ بيئيّ كقفل ملفّ) نقرأ ناتج التصغير مباشرةً:
# تغطية العلامات تبقى كاملة، ويبقى ما يحتاج الحزمة فعلًا (exe، أصول win32، الامتدادات
# المشحونة) متخطّىً بصراحة لا مُدّعىً. الترتيب: الحزمة أوّلًا حين توجد.
MIN_OUT = os.path.join(ROOT, ".upstream", "vscode", "out-vscode-min")


def _shipped_theme_classes():
    """[(ملفُّ السمة، صنفُها)] كما يشتقّه VS Code (‏colorThemeData.ts: toCSSSelector) من مانيفست
    ‏mihrab-themes **المشحون** في الحزمة. وبلا حزمةٍ يُقرأ مانيفستُ المستودع (الفحصُ يسقط قبله على أيّ حال)."""
    shipped = os.path.join(APP, "extensions", "mihrab-themes", "package.json")
    src = shipped if os.path.isfile(shipped) else os.path.join(ROOT, "extensions", "mihrab-themes", "package.json")
    with open(src, encoding="utf-8") as f:
        pkg = json.load(f)
    out = []
    for t in pkg["contributes"]["themes"]:
        path = t["path"][2:] if t["path"].startswith("./") else t["path"]
        if os.path.basename(path) not in M.GLASS_THEME_FILES:
            continue
        cls = re.sub(r"[^_a-zA-Z0-9-]", "-", f'{pkg["publisher"]}.{pkg["name"]}-{path}')
        out.append((os.path.basename(path), "_" + cls if re.match(r"[0-9-]", cls) else cls))
    return out


def _bundle_pair(rel):
    """مسار (js|css) الحزمة إن وُجد، وإلّا ناتج التصغير المكافئ بايتيًّا."""
    packaged = os.path.join(OUT, *rel)
    return packaged if os.path.isfile(packaged) else os.path.join(MIN_OUT, *rel)


JS = _bundle_pair(("vs", "workbench", "workbench.desktop.main.js"))
CSS = _bundle_pair(("vs", "workbench", "workbench.desktop.main.css"))
MAIN_JS = _bundle_pair(("mainImpl.js",))
EXE = os.path.join(DIST, "Mihrab.exe")
# هوية بصريّة: مجلّد أصول win32 في الحزمة المشحونة (يُقارَن بالمصدر عبر B.BRANDING_ASSETS).
WIN32_OUT = os.path.join(APP, "resources", "win32")

# (وصف، ملفّ، سلسلة يجب وجودها، أدنى عدد)
# ورقةُ الهويّة في المصدر **بلا تعليقات** (المصغِّرُ يحذفها): منها يُعدّ الحدُّ الأدنى لشواهد قواعدها على أصنافٍ منبعيّة.
with open(os.path.join(ROOT, M.IDENTITY_CSS), encoding="utf-8") as _f:
    _IDENTITY_SRC = re.sub(r"/\*.*?\*/", "", _f.read(), flags=re.S)

BUNDLE_MARKERS = [
    # JS — طبقة النواة (الطبقة 3)
    ("workbench dir=rtl (القشرة عربيّة الاتّجاه)", JS, 'setAttribute("dir","rtl")', 1),
    ("استيراد ورقة mihrab-rtl في workbench", JS, "mihrab-rtl", 1),
    # اتّجاهُ نصّ المحرّر: **المِجَسُّ يتبع المُنفِّذ لا الغرض**. كان `.cursors-layer .cursor`
    # يشهد لـ`patch_editor_rtl.py` (تسع ملفّات)؛ وقد حلّت محلّه رُقعةُ المنبع
    # \u200F`010-editor-text-direction.patch`، فسقط المِجَسُّ على أوّل بناءٍ بعدها — أي أنّه صار
    # يُحمِّر **الطريقةَ القديمة** لا غيابَ الميزة. فنشهد بمعرّف الإعداد نفسِه: سلسلةٌ
    # حرفيّةٌ لا يمسّها المُصغِّر، ولا يولّدها المنبعُ قبل الرُقعة (عُدَّت: 3).
    ("محرّر: خيارُ اتّجاه النصّ (رُقعة المنبع م-٢)", JS, "editor.textDirection", 1),
    ("محرّر: تمرير لاصق RTL (sticky content)", JS, "sticky-line-content", 1),
    # مِجَسّ الشعار (ASCII، يصمد أمام التصغير) يثبت أنّ **رُقعة الترويسة شُحنت**. لا يثبت نصّ
    # الجملة نفسه (esbuild يهرّب غير-ASCII إلى \\uXXXX ⇒ لا عربيّة حرفيّة في الحزمة، تحقّقنا).
    # نصّ الجملة يتحقّق منه L1 (السلسلة حرفيًّا في المصدر المُرقَّع) وL3 الوقتيّ (نصّ العنوان الفرعيّ).
    ("ترحيب: عنصر شعار القوس (ترويسة Get Started)", JS, "mihrab-welcome-mark", 1),
    ("ترحيب: طبقة الزخرفة النجميّة المحيطيّة", JS, "mihrab-welcome-pattern", 1),
    ("ترحيب: الشطر الثاني من الجملة (صوتٌ ثانٍ)", JS, "mihrab-welcome-lede", 1),
    # اتّجاهُ لوح شرح الجولة (م-١٦). **لا نشهد باسم المتغيّر** (`mihrabDir` محلّيٌّ يُعيد
    # المُصغِّرُ تسميتَه)، بل بالشظيّة الحرفيّة التي يخرج بها القالبُ نفسُه: `<html dir=` —
    # نصٌّ داخل قالبٍ لا يمسّه التصغير، ولا يولّده المنبعُ قبل الرقعة (عُدَّ: 0).
    ("ترحيب: لوحُ شرح الجولة يرث اتّجاهَ مضيفه (م-١٦)", JS, '<html dir=', 1),
    # والحشوةُ المنطقيّة شاهدٌ ثانٍ مستقلّ: بدونها يبقى نصفُ العطب (اتّجاهٌ صحيحٌ وفجوةٌ
    # في الجهة الخطأ) بينما يخضرّ المِجَسُّ الأوّل — وهو عينُ النجاح الكاذب.
    ("ترحيب: فجوةُ لوح الجولة منطقيّةٌ لا فيزيائيّة", JS, "padding-inline-end: 32px", 1),
    ("ترحيب: رأسُ جدول الجولة وشريطُ اقتباسها من بداية السطر", JS, "border-inline-start-width: 5px", 1),
    # إسقاط جولات المنبع التعريفيّة. **مِجَسٌّ على المعرّف وحده يُخدَع**: 'Setup' وأخواتها
    # موجودة في الحزمة قبل الرُقعة وبعدها (تعريف الجولات باقٍ — رشّحناه عند التسجيل لا
    # حذفناه). و**اسم المتغيّر لا يصلح** أيضًا: المُصغِّر يُعيد تسمية المحلّيّات. فنطابق
    # **قائمة الإسقاط بترتيبها** — سلسلة لا يولّدها المنبع، وتُولَّد بلا مسافات في المصدر
    # فتطابق المُصغَّر حرفيًّا (انظر _IDS_JS في patch_walkthroughs_drop.py).
    ("ترحيب: ترشيح جولات المنبع قبل التسجيل", JS, '["Setup","SetupWeb","Beginner"]', 1),
    # افتراضُ الحوار المشروط. المِجَسُّ يشمل **اسمَ الإعداد** لا `default:"custom"` وحده:
    # الأخيرُ يرِد لإعداداتٍ أخرى (menuStyle وغيره) فينجح زورًا. عددناه على الحزمة قبل
    # الرُقعة: `…enum:["native","custom"],default:"native"` — أي 0 لصيغتنا.
    ("حوارٌ مشروط عربيّ RTL (dialogStyle=custom)", JS,
     'dialogStyle":{type:"string",enum:["native","custom"],default:"custom"', 1),
    # افتراضُ قوائم السياق على ماك [MAC-05]: فرعُ ماك وحده 'custom'. المُصغِّرُ يعيد تسمية `product` و`isMacintosh`
    # (‏`lo.quality!=="stable"?"inherit":ft?"native":"inherit",scope:1` في حزمة 1.143.18259)، فالإبرةُ ما بعدهما. وعُدَّت
    # على تلك الحزمة غيرِ المرقَّعة: ‎?"native":"inherit",scope:1‎ مرّةً واحدة، والإبرةُ صفر.
    ("قوائمُ السياق على ماك مخصّصة (menuStyle=custom)", JS, '?"custom":"inherit",scope:1', 1),
    # معجم عناوين الإعدادات. **المِجَسّ مهروبٌ لا حرفيّ**: esbuild يحوّل غيرَ-ASCII إلى
    # ‎\uXXXX بحروفٍ كبيرة، فالبحث بالحرف العربيّ يعطي صفرًا ويبدو أنّ الرقعة لم تصل —
    # وهو بلاغٌ كاذبٌ وقعنا فيه فعلًا. عُدَّ على الحزمة: «المحرّر» مهرَّبًا = 3.
    ("معجم الإعدادات: قيمةٌ عربيّةٌ مشحونة (المحرّر)", JS,
     "\\u0627\\u0644\\u0645\\u062D\\u0631\\u0651\\u0631", 1),
    # التعبيرُ النمطيّ لقاعدة الإضافة: مِجَسٌّ **مزدوجُ الغرض**. وجودُه يثبت شحنَ منطق
    # التركيب لا السلاسل وحدها؛ وصورتُه المهروبة تثبت أنّه لم يُكتَب بالحرف العربيّ —
    # وذلك كان يُسقِط البناءَ كلَّه (‏'Found non-ascii character' من optimize.ts).
    ("معجم الإعدادات: قاعدة الإضافة (تعبيرٌ نمطيٌّ مهروب)", JS,
     "\\u0627\\u0644\\S+", 1),
    # عزلُ الاتّجاه: محرفان بلا عرضٍ ولا صورة، فلا سبيلَ إلى رؤيتهما في لقطةِ شاشة —
    # وجودُهما في الحزمة هو الدليلُ الوحيدُ الممكن قبل القياس الحيّ. ونعدّ صنفَ العزل
    # في التعبير النمطيّ أيضًا: لو كُتب بالحرف لأسقط البناء.
    ("معجم الإعدادات: عزل الاتّجاه FSI", JS, "\\u2068", 1),
    ("معجم الإعدادات: صنفُ العزل مهروبٌ في التعبير النمطيّ", JS,
     "\\u2066-\\u2069", 1),
    # ‏[RTL-8] رقعةُ 039: القوسان حول تسمية الاختصار، وصنفُ نزعهما قبل المقارنة. بلا الأوّل ينقلب الاختصارُ في التلميح.
    ("تسميةُ الاختصار معزولةٌ من اليسار (039)", JS, "`\\u2066${", 1),
    ("نزعُ عزل الاختصار قبل المقارنة (039)", JS, "[\\u2066\\u2069]", 1),
    # القاعدة 35: عزلٌ **لا** plaintext على سطحَي العنوان. المِجَسّ على القاعدة المدمَجة
    # كما يُخرِجها المُصغِّر (قِسناه على الحزمة)، لا على المصدر: esbuild يدمج المحدِّدات
    # المتجاورة. ويشمل `unicode-bidi:isolate` عمدًا — لو ارتدّت إلى plaintext لانقلب
    # ترتيبُ المقاطع (‏P2 تتخطّى ما بين FSI وPDI) وسقط المِجَسّ.
    ("CSS35: عزلُ سطحَي عنوان الإعداد (isolate لا plaintext)", CSS,
     ".setting-item-label{unicode-bidi:isolate}", 1),
    # ‏[T170] لوحةُ الأوامر: الصنفُ في آخر مصفوفة iconClasses قبل فرع «لا عربيّة» (‏`]:`)، فلا تشهد له سلسلةٌ في
    # مكانٍ آخر؛ والقاعدةُ 57 بعد التصغير بلا فراغٍ قبل القوس. كلاهما بلا عربيّةٍ حرفيّة فينجو من التهريب. والمصغِّرُ يدمج
    # قاعدتين متجاورتين بتصريحٍ واحد: فإن تلت القسمَ 57 قاعدةٌ بـunicode-bidi:isolate خارج ‎@media‎ صار بعد
    # ‎.label-name‎ فاصلةٌ لا قوس، فتحمرّ الإبرةُ كذبًا (لا تخضرّ).
    ("لوحةُ الأوامر: صنفُ التسمية العربيّة على أمرها [T170]", JS, ',"mihrab-rtl-title"]:', 1),
    ("CSS57: اسمُ الأمر بالصنف معزولٌ لا plaintext [T170]", CSS,
     ".mihrab-rtl-title .label-name{unicode-bidi:isolate}", 1),

    # CSS — طبقة الأنماط (mihrab-rtl.css)
    # القاعدة 13 أُسقِطت مع 1·7·14·15 (صارت أصيلةً في رُقعة المنبع)، فمِجَسُّها في **الورقة**
    # لم يعد له مشهودٌ عليه. وكان الشاهدُ البديلُ اسمَ الخيار `verticalScrollbarSide` —
    # **وقد سقط الخيارُ نفسُه من الرقعة** في جولة مراجعة microsoft/vscode: الشريطُ العموديُّ
    # يبقى يمينًا في الاتّجاهين لأنّ السطرَ اليمينيَّ يحجز عرضَه بـ`padding-right` منبعيًّا،
    # فنقلُه يحجز جهةً ويرسم في الأخرى. ومعه رُدَّت ملفّاتُ `base/browser/ui/scrollbar` إلى
    # حالة المنبع — أي أنّ الطلبَ لم يعد يمسّ طبقةَ `base` أصلًا (بندٌ كان مفتوحًا في
    # `docs/اقتراحات تعديلات المصدر/README.md` وأُغلِق هنا).
    #
    # فالشاهدُ اليومَ **معرّفُ أمر تبديل الاتّجاه**: سلسلةٌ حرفيّةٌ نملكها وحدَنا، لا يعرفها
    # المنبع، وتنجو من التصغير نجاةَ كلِّ معرّفِ أمر. وهي في الوقت نفسِه تشهد على الشيء
    # الذي يراه المستخدم: مدخلُ «اتّجاه النصّ» في قائمة العرض. (عُدَّ في المصدر: 1.)
    ("محرّر: أمرُ تبديل اتّجاه النصّ (م-٢)", JS, "editor.action.changeTextDirection", 1),
    ("CSS14: أرقام التمرير اللاصق يمينًا", CSS, "sticky-widget-line-numbers", 1),
    ("CSS15: ودجة الاقتراحات RTL", CSS, "suggest-widget{direction:rtl}", 1),
    ("CSS16: مرآة الإشعارات (مقصورة)", CSS, "notifications-toasts:not(.bottom-left)", 1),
    ("CSS16: مرآة الزرّ العائم", CSS, "floating-click-widget", 1),
    # القواعد 17 و19 و33 تسكن **ورقةً ثانية** منذ [VA-05]: `patches/mihrab-identity.css`.
    # وهي تُستورَد في workbench.ts بعد ورقة الاتّجاه، فيدمجها esbuild في ملفّ CSS نفسِه —
    # ولذلك تبقى هذه المِجَسّات الثلاثةُ صالحةً بلا تغيير. **وهي دليلُ الوصول الوحيد**: لو
    # سقط الاستيرادُ الجديد من الرُقعة لَبَقيت الحزمةُ تُبنى بلا خطأ، وسقطت هذه الثلاثةُ وحدَها.
    # **مشتقّةٌ من `M.IDENTITY_CLASSES` لا مكتوبةً**: صنفُ هويّةٍ رابعٌ يُضاف إلى المانيفست
    # ولا يُضاف هنا يبقى بلا شاهدٍ على وصوله إلى الحزمة. (الترتيبُ ثابتٌ فالوصفُ مطابق.)
    *[(f"CSS [هويّة]: {cls}", CSS, cls, 1) for cls in M.IDENTITY_CLASSES],
    # وقواعدُ الهويّة على أصنافٍ منبعيّة (‏IDENTITY_UPSTREAM_TARGETS): الصنفُ نفسُه في CSS المنبع فلا يشهد؛
    # الشاهدُ نصٌّ من قاعدتنا لا يعرفه المنبع (مسارُ القوس في القناع).
    # والحدُّ الأدنى لعدد الشاهد في الحزمة عددُه في ورقة المصدر (القناعان ‎-webkit-mask‎ وmask): مصغِّرٌ يُسقط أحدهما يُحمِّر.
    *[(f"CSS [هويّة على صنفٍ منبعيّ]: {what}", CSS, witness, _IDENTITY_SRC.count(witness))
      for _c, witness, what in M.IDENTITY_UPSTREAM_TARGETS],
    # ورقةُ الزجاج: شاهدان لا واحد. المتغيّرُ المسمّى لا يعرفه المنبع فيشهد أنّ الورقةَ دُمجت؛
    # وصنفُ السمة مشتقٌّ من **مانيفست الإضافة المشحونة** بخوارزميّة `toCSSSelector` (لا مكتوبٌ بأيدينا،
    # فكان نصُّنا يُقارَن بنصّنا — مراجعةُ الاختبارات): ناشرٌ أو مسارُ سمةٍ تغيّر في الحزمة يُسقطه. والخوارزميّةُ
    # نفسُها مِرساةُ L1 (‏UPSTREAM_CONTRACTS)؛ وأنّ VS Code يضعه على القشرة فعلًا لا يشهد عليه إلّا L3.
    ("CSS [زجاج]: متغيّرُ الشفافيّة", CSS, "--mihrab-glass-tint", 1),
    *[(f"CSS [زجاج]: صنفُ السمة {f}", CSS, cls, 1) for f, cls in _shipped_theme_classes()],
    # AR-03: مكدّس خطّ القشرة العربيّة — قاعدة واحدة مدمَجة لكلّ منصّة = 3 مطابقات لـ`:lang(ar)`.
    # (المنبع لا يعرّف `:lang(ar)` إطلاقًا — راجع القاعدة 20 — فالمطابقات لنا وحدنا.) الدمج
    # في قاعدة واحدة/منصّة مقصود: مُصغِّر esbuild يدمج القواعد المتجاورة ذات المحدِّد نفسه،
    # فعدّ ٦ كان سيصير ٣ بعد التحزيم ويُسقِط المِجَسّ زورًا.
    ("CSS20: مكدّس خطّ القشرة لـ:lang(ar) [AR-03]", CSS, ":lang(ar)", 3),
    # مِجَسّ الوجه العربيّ الصريح على لينكس — الثغرة الحقيقيّة التي تسدّها القاعدة (مكدّس
    # المنبع هناك بلا محارف عربيّة). سلسلة فريدة لنا لا يعرّفها المنبع.
    ("CSS20: الوجه العربيّ الصريح على لينكس [AR-03]", CSS, "Noto Sans Arabic", 1),
    # القاعدة 21: اتّجاه التسميات المحايدة. المنبع **لا يستعمل** unicode-bidi:plaintext في
    # ‏workbench/base (تحقّقنا) ⇒ كلّ مطابقة لنا. قاعدتان (صناديق الإدخال 4 + التسميات 21).
    ("CSS21: اتّجاه التسميات المحايدة (plaintext)", CSS, "unicode-bidi:plaintext", 2),
    # القاعدة 22: الرموز الاتّجاهيّة. **المِجَسّان أدناه مُختاران بعد فشل مِجَسّين ساذجين
    # على حزمةٍ حقيقيّة** — وهو بالضبط ما وُجدت L2 لأجله:
    #   ‏(١) `translateX(-3px)` سقط لأنّ مُصغِّر esbuild يعيد كتابة الدالّة إلى الشكل العامّ
    #       `translate(-3px)`. فالمِجَسّ على النصّ المصدريّ لا على ناتج التصغير كان وهمًا.
    #   ‏(٢) `codicon-breadcrumb-separator` **نجح زورًا**: المنبع نفسه يعرّف
    #       `.codicon-breadcrumb-separator{color:inherit}`، فالمِجَسّ كان يقيس المنبع لا حقننا.
    # البديلان فريدان لنا قطعًا: السالب في `translate(-3px)` (المنبع `translate(3px)`)،
    # وصنف `codicon-view-pane-container-collapsed` الذي لا ترد له قاعدة CSS ساكنة في المنبع
    # إطلاقًا (يولّده registerIcon زمن التشغيل) — عددناهما على الحزمة: ‎0‎ قبل حقننا.
    ("CSS22: قلب مثلّث الشجرة (تدرّج + اتّجاه)", CSS, "translate(-3px)", 1),
    ("CSS22: عكس الأسهم المخصَّصة للاتّجاه", CSS, "codicon-view-pane-container-collapsed", 1),
    # القاعدة 23: عكس الحشوات الفيزيائيّة في تسمية الأيقونة. القيمتان معًا بهذا الترتيب
    # لا ترِدان في المنبع (قيمته `margin: auto 16px 0 5px` فيزيائيّة، لا منطقيّة).
    ("CSS23: عكس حشوات تسمية الأيقونة", CSS, "margin-inline:5px 16px", 1),
    # القاعدة 24: محايدات bidi في اللوحات. عددنا المرشّحين على الحزمة **قبل** حقن القاعدة:
    #   suggest-input-container .view-line ‎0‎ · extension-list-item .description ‎0‎
    #   markers-panel .marker-line ‎0‎ · search-view .messages .message ‎0‎
    # واستبعدنا `pane-header>.title` — عدده ‎1‎ في المنبع، فكان سينجح زورًا كما فعل
    # `codicon-breadcrumb-separator` في القاعدة 22. المختاران صفران قطعًا.
    ("CSS24: bidi حقل بحث الامتدادات", CSS, "suggest-input-container .view-line", 1),
    ("CSS24: bidi رسائل لوحة المشاكل", CSS, "markers-panel .marker-line", 1),
    # القاعدة 25: قوائم السياق. `.monaco-menu .keybinding` فريدٌ في الحزمة (مقيس) —
    # اخترناه علامةً لأنّه لا يظهر إلّا في كتلتنا، بخلاف `.action-label` الشائع.
    ("CSS25: bidi اختصار بند القائمة", CSS, "monaco-menu .keybinding", 1),
    # القاعدة 26: الإشعارات. `.notification-list-item-source` **يعرّفه المنبع أصلًا**
    # (عدده ‎1‎ قبل الحقن — قِسناه)، فاتّخاذه علامةً عاريةً كان سينجح زورًا كما فعل
    # `codicon-breadcrumb-separator` في القاعدة 22. نُقرِنه ببادئة RTL: ‎0‎ قبل، ‎1‎ بعد.
    ("CSS26: bidi مصدر الإشعار", CSS, "[dir=rtl] .notification-list-item-source", 1),
    # القاعدة 27: التلميحات. `.monaco-hover .hover-contents` عدده ‎7‎ في المنبع، فالبادئة
    # لازمةٌ هنا أيضًا: ‎0‎ قبل الحقن، ‎2‎ بعده (الحاوية وذرّيّتها في السطرين).
    ("CSS27: bidi محتوى التلميح", CSS, "[dir=rtl] .monaco-hover .hover-contents", 2),
    # القاعدة 28: رسالة الحالة الفارغة. `.message-box-container` عدده ‎3‎ في المنبع
    # (‏markers + comments)، فالبادئة لازمة: ‎0‎ قبل الحقن، ‎2‎ بعده.
    ("CSS28: bidi رسالة الحالة الفارغة", CSS, "[dir=rtl] .message-box-container", 2),
    # القاعدة 29: شريط العنوان. `.search-label` عدده ‎1‎ في المنبع و`.window-title` ‎26‎،
    # فالعلامةُ العارية كانت ستنجح زورًا في الاثنين. بالبادئة: ‎0‎ قبل الحقن، ‎1‎ لكلٍّ بعده.
    ("CSS29: bidi تسمية مركز الأوامر", CSS, "[dir=rtl] .search-label", 1),
    ("CSS29: bidi عنوان النافذة", CSS, "[dir=rtl] .window-title", 1),
    # القاعدة 30: عدّاد نتائج البحث. `.matchesCount` عدده ‎8‎ في المنبع، والبادئةُ RTL
    # مع سلسلة الآباء تُميّز قاعدتَنا وحدها: ‎0‎ قبل الحقن، ‎1‎ بعده.
    ("CSS30: bidi عدّاد نتائج البحث", CSS,
     "[dir=rtl] .monaco-editor .find-widget .matchesCount", 1),
    # القاعدة 31: بقيّةُ ودجات الحاوية LTR. الأصنافُ الثلاثة كلُّها موجودةٌ في المنبع
    # (‏`.title` و`.dirname` و`.message` بالمئات)، فلا علامةَ عاريةً تصلح — البادئةُ RTL
    # مع سلسلة الآباء الكاملة تُميّز قواعدنا وحدها: ‎0‎ قبل الحقن، ‎1‎ لكلٍّ بعده.
    ("CSS31: bidi عنوان إجراء الكود", CSS,
     "[dir=rtl] .action-widget .monaco-list-row .title", 1),
    ("CSS31: bidi ترويسة نظرة المشاكل", CSS,
     "[dir=rtl] .zone-widget .peekview-title .dirname", 1),
    ("CSS31: bidi متن رسالة المُشخِّص", CSS,
     "[dir=rtl] .zone-widget .descriptioncontainer .message div", 1),
    # القاعدة 39: مرآةُ **داخل** ودجة البحث [VA-03]. ثلاثُ علاماتٍ لا واحدة، لأنّ العطبَ
    # كان يُقاوَم على ثلاث طبقات: قلبُ الصفّ، ثمّ نقلُ الحاوية المُطلَقة، ثمّ **قلبُ العوامة**
    # (‏`float:left` لا يبالي بالاتّجاه — وهو ما أبقى المقابضَ الثلاثة صاعدةً بعد أوّل قاعدتين).
    # كلُّ سلسلةٍ منها معدومةٌ في المنبع بالبادئة RTL: ‎0‎ قبل الحقن، ‎1‎ بعده.
    ("CSS39: مرآة صفّ ودجة البحث", CSS,
     "[dir=rtl] .monaco-editor .find-widget>.find-part", 1),
    ("CSS39: زرّ فتح الاستبدال إلى اليمين", CSS,
     "[dir=rtl] .monaco-editor .find-widget .button.toggle", 1),
    # ⚠️ **بلا `.monaco-editor .find-widget`**: عُمِّمت القاعدةُ في e224532 (٢٠٢٦-٠٩-١٤) إلى
    # كلّ `findInput` في القشرة — وبقي هذا الحارسُ يطلب السلسلةَ الخاصّةَ القديمة، فكان
    # يحمرّ على كلّ بناءٍ سليمٍ منذ ذلك اليوم ولم يره أحد: L2 لم يكن في البوّابة.
    # (الجولة ١١: قِيس على المشحون محلّيًّا — ‎0‎ للقديمة و‎1‎ للمعمَّمة.)
    ("CSS39: قلبُ عوامة مقابض الحقل", CSS,
     "[dir=rtl] .monaco-findInput>.controls .monaco-custom-toggle", 1),
    # وعلامةٌ رابعة: **زرُّ الإغلاق** مُطلَقُ الموضع كالاستبدال، وكان يبقى على `right:4px`
    # فيتراكب مع الاستبدال بعد نقلِه (قِيس حيًّا: ‎[789,807]‎ و‎[783,805]‎ — ستّةَ عشرَ بكسلًا
    # من ثمانيةَ عشر). ولا يكفي أن تُقاس القاعدةُ الأولى: نقلُ أحدِ المُطلَقَين بلا الآخر
    # هو العطبُ بعينه، فلكلٍّ علامتُه.
    ("CSS39: زرّ الإغلاق إلى اليسار", CSS,
     "[dir=rtl] .monaco-editor .find-widget>.button.codicon-widget-close", 1),
    # القاعدة 32: محاذاة صفحة الترحيب والجولة. `text-align:start` **معدومٌ في الحزمة كلِّها
    # قبل حقننا** (قِسناه: ‎0‎) — المنبع يكتب المحاذاة فيزيائيّةً دائمًا، وهو عين العطب.
    # وشارةُ «مميَّزة» علامةٌ ثانية على الجزء الفيزيائيّ من القاعدة (‏`.featured-badge`
    # عدده ‎1‎ في المنبع عاريًا، فالبادئةُ RTL لازمة: ‎0‎ قبل الحقن).
    ("CSS32: محاذاة الجولة منطقيّة لا يسارًا", CSS, "text-align:start", 1),
    ("CSS32: عكس شارة «مميَّزة» في بطاقة الجولة", CSS,
     "[dir=rtl] .part.editor>.content .gettingStartedContainer .gettingStartedSlide"
     " .getting-started-category .featured-badge", 1),
    # القاعدة 36 [LN-01]: عدساتُ الكود. الصنفُ منبعيٌّ وموجودٌ في الحزمة، فالبادئةُ RTL
    # مع سلسلة الآباء الكاملة تُميّز قاعدتَنا وحدَها: ‎0‎ قبل الحقن، ‎1‎ لكلٍّ بعده.
    ("CSS36: bidi عدسات الكود [LN-01]", CSS,
     "[dir=rtl] .monaco-editor .codelens-decoration a", 1),
    ("CSS36: bidi مقاطع عدسة الكود [LN-01]", CSS,
     "[dir=rtl] .monaco-editor .codelens-decoration span", 1),
    # القاعدة 37 [SC-01] **أُسقِطت**: صارت أصيلةً في المصدر برقعة النواة ‎030‎، فحقنُها
    # لم يعد يغيّر القيمةَ المحسوبة (قِيس حيًّا). ومِجَسٌّ على قاعدةٍ لا أثرَ لها يُوهم بحراسة.
    # رقعةُ النواة ‎030‎ [SC-01 · م-١٧]: `getSimpleEditorOptions` صار يقرأ المفتاحين.
    # الشاهدُ **سلسلةُ المفتاح نفسُها**: المصغِّر يُبقي حرفيّاتِ النصّ كما هي، ويُعيد تسميةَ
    # المعرّفات — فسلسلةٌ تُقاس وأمّا اسمُ الدالّة فلا. و`editor.textDirection` لا ترد في
    # المنبع خارجَ رقعتنا ‎010‎، فوجودُها هنا **مرّتين** (‎010‎ و‎030‎) هو ما يميّز الحقن.
    # الاقتباسُ **مقيسٌ لا مفترَض**: كُتبت الإبرةُ أوّلًا بعلامتين مفردتين كما في المصدر،
    # فأحمرّت على حزمةٍ تحوي المفتاحَ فعلًا — المصغِّر يُوحِّد إلى المزدوجة. والعددُ حدٌّ
    # أدنى: ‎3‎ مقيسةٌ لكلٍّ منهما، والواحدُ يكفي شاهدًا على أنّ الرقعةَ بلغت الحزمة.
    ("‏CORE030: اتّجاه صناديق الإدخال البسيطة [SC-01]", JS, '"editor.textDirection"', 3),
    ("‏CORE030: أشكال صناديق الإدخال السياقيّة [SC-01]", JS, '"editor.fontLigatures"', 3),
    # القاعدة 38 [DG-01]: هوامشُ لوحات التنقيح. الأربعُ **مقيسةٌ أثرًا** في
    # ‏`debug_panes.live.mjs`: يُحقَن نصُّ القاعدة **من الملفّ** على جلسةِ تنقيحٍ حيّة،
    # ويُقرأ الصندوقُ قبلُ وبعدُ. وثلاثةُ مرشّحين أُسقِطوا لأنّهم لم يزحزحوا شيئًا.
    #
    # ‏**والمحدِّدُ يُسجَّل هنا بنصّه المشحون**: أوّلُ صياغةٍ كتبناها استعملت `>` بين `.file`
    # و`.file-name` فلم تطابق شيئًا — قاعدةٌ تجتاز الحرّاسَ ولا تفعل. أمسكها التحقّقُ الحيُّ
    # قبل الشحن، وهذا الحارسُ يمسك ضياعَها في التحزيم.
    ("CSS38: هامش اسم الملفّ في كومة الاستدعاء [DG-01]", CSS,
     "[dir=rtl] .debug-pane .debug-call-stack .stack-frame .file-name", 1),
    ("CSS38: هامش كتلة الملفّ [DG-01]", CSS,
     # الرابطةُ `>` كما في `patches/mihrab-rtl.css` — كانت الإبرةُ تكتبها نَسَبًا فلا
     # تطابق المصدرَ نفسَه، أي حارسٌ يترقّب قاعدةً لم تُكتَب قطّ.
     "[dir=rtl] .debug-pane .debug-call-stack .stack-frame > .file:not(:first-child)", 1),
    ("CSS38: هامش قيمة المتغيّر [DG-01]", CSS,
     "[dir=rtl] .debug-pane .monaco-list-row .expression > .value", 1),
    ("CSS38: رابط المصدر في وحدة التصحيح [DG-01]", CSS,
     "[dir=rtl] .repl .repl-tree .group .source", 1),
    # القاعدة 49 [RTL-4]: شبكةُ منتقي الأيقونات تعود إلى اتّجاه حاويتها. بنصّها المصغَّر كاملًا مع التصريح: المحدِّدُ وحده
    # يبقى لو أسقط مصغِّرٌ التصريحَ أو بدّله.
    ("CSS49: شبكةُ منتقي الأيقونات من اليمين [RTL-4]", CSS,
     "[dir=rtl] .icon-select-box>.icon-select-box-container .icon-select-icons-container{unicode-bidi:normal}", 1),
    # القسمان 51 و52 [RTL-6]: أيقوناتُ حقلَي البحث وسهمُ قوائم الإعدادات في آخرها.
    ("CSS51: أيقوناتُ بحث الإضافات في آخر الحقل [RTL-6]", CSS,
     "html[dir=rtl] .monaco-workbench .extensions-viewlet>.header>.extensions-search-container>.extensions-search-actions-container{right:auto;left:0}", 1),
    ("CSS51: أيقوناتُ بحث الإعدادات في آخر الحقل [RTL-6]", CSS,
     "html[dir=rtl] .monaco-workbench .settings-editor>.settings-header>.search-container>.search-container-widgets{right:auto;left:0;", 1),
    ("CSS51: عددُ نتائج بحث الإعدادات مفصولٌ عن أيقوناته [RTL-6]", CSS,
     "html[dir=rtl] .monaco-workbench .settings-editor>.settings-header>.search-container>.search-container-widgets>.settings-count-widget{margin-right:0;margin-left:3px}", 1),
    ("CSS52: سهمُ القوائم المنسدلة في آخرها [RTL-6 · T847]", CSS,
     "html[dir=rtl] .monaco-workbench .select-container:dir(rtl):after{right:auto;left:4px}", 1),
    ("CSS67: ترسُ الإعداد في أوّل بطاقته [T892]", CSS, ".settings-tree-container .setting-toolbar-container{left:auto;right:-22px}", 1),
    ("CSS68: الاسمُ الطويل في مركز الأوامر ينتهي بنقطٍ [T846]", CSS, ".command-center .action-item.command-center-center>.monaco-toolbar{min-width:0}", 1),
    ("CSS69: عنوانُ الجولة متوازن [T848]", CSS, ".gettingStartedSlideDetails .category-title{text-wrap:balance}", 1),
    ("CSS70: المنتقي المنسدلُ ينتهي بنقطٍ [T914]", CSS, "html[dir=rtl] .monaco-workbench .select-container>.monaco-select-box{text-overflow:ellipsis}", 1),
    # رقعةُ 067 [T837]: قائمةُ الأوامر التي يتبع سهماها اتّجاهَ المنضدة. أوّلُها كما يكتبه المصغِّر، ولا يكتبه المنبعُ متتابعًا.
    ("سهما الاختصارات باتّجاه المنضدة (067) [T837]", JS, '"workbench.statusBar.focusNext","workbench.statusBar.focusPrevious","workbench.banner.focusNextAction"', 1),
    ("باش ماك لا يحسب الحروفَ محارفَ تحكّم (068) [T908]", _bundle_pair(("vs", "workbench", "contrib", "terminal", "common", "scripts", "shellIntegration-bash.sh")), "val >= 0 && val < 31", 1),
    ("حقلُ العدد على لينكس يقبل الأرقامَ العربيّة والفارسيّة (071) [T912]", JS, "/[\\u0660-\\u0669\\u06F0-\\u06F9]/g", 1),
    # رقعةُ 040 [RTL-7]: عرضُ شريط التمرير المخفيّ نقطةٌ في حقول البحث، فلا فراغَ قبل ما يُكتب، والمؤشّرُ ظاهر.
    ("حقلُ البحث بلا حشوة شريط التمرير (040) [RTL-7]", JS, '{vertical:"hidden",verticalScrollbarSize:1}', 1),
    # رقعةُ 041 [RTL-10]: تلميحا الملفّ الفارغ ونافذةِ REPL فراغُهما عن المؤشّر منطقيّ (حرفيّةٌ يبقيها المصغِّر، ولا يكتبها المنبع:
    # عُدَّت 0؛ فاثنتان من الرقعة). وجهةُ EXACT في contentWidgets.ts بلا حرفيّة: يشهد لها انطباقُ الرقعة في L1 وصورةُ رحلة الملفّ الجديد.
    ("تلميحا الملفّ الفارغ وREPL بفراغٍ منطقيّ (041) [RTL-10]", JS, 'paddingInlineStart="4px"', 2),
    # رقعةُ 042 [RTL-11]: عرضُ تلميح الطرفيّة لا يعدّ الخانةَ التي تلي المؤشّر. أسماءُ xterm عامّةٌ لا يغيّرها المصغِّر، والمنبعُ يكتب
    # `cursorX+1` لا `cursorX-1)/` (عُدَّت 0).
    ("عرضُ تلميح الطرفيّة بلا خانة المؤشّر (042) [RTL-11]", JS, ".buffer.active.cursorX-1)/", 1),
    # رقعةُ 051 [T325 · T454 · T894]: صنفُ ما يوحّده البحث في تعبيرٍ نمطيٍّ مهروب. ومعجمُ الإعدادات يكتب صنفًا آخرَ (فيه التطويل)، فلا يشهد لها.
    ("البحثُ يتجاهل التشكيلَ والهمزة (051) [T325 · T454 · T894]", JS, "[\\u0622-\\u0626\\u0629\\u0649\\u064B-\\u0655\\u0670]", 1),
    # رقعةُ 043 [QI-01]: مربّعُ البحث يفرّغ تلميحَ عبارته. ‏`inputBox` و`setTooltip` عامّان لا يغيّرهما المصغِّر، والمنبعُ لا يكتب
    # `setTooltip('')` في أيّ موضع.
    ("مربّعُ البحث بلا تلميحٍ يكرّر عبارتَه (043) [QI-01]", JS, '.inputBox.setTooltip("")', 1),
    # رقعةُ 044 [THM-01j]: إطارُ التركيز بلون السمة في القاعدتين اللتين أضافتهما رقعةُ VSCodium ‏`00-ui-custom-font`. والشاهدُ يبدأ من آخر المحدِّد.
    ("إطارُ حقل البحث في المحرّر بلون التركيز (044) [THM-01j]", CSS,
     ".monaco-workbench .part .monaco-editor .find-widget .monaco-inputbox.synthetic-focus{outline:1px solid var(--vscode-focusBorder);", 1),
    ("إطارُ القائمة الفارغة في الشريطين بلون التركيز (044) [THM-01j]", CSS,
     ".monaco-workbench .part.auxiliarybar .monaco-list:not(.element-focused):not(:active):focus:before{outline:calc(var(--vscode-workbench-sidebar-font-size) * .076923) solid var(--vscode-focusBorder);", 1),
    # رقعةُ 046 [T349]: إن كان حدُّ الأسطر اللاصقة أقلَّ من واحدٍ تُخفى. والمنبعُ لا يكتب `<1` قبل هذا الخروج المبكّر (عُدَّت 0 في حزمةٍ
    # بلا الرقعة).
    ("التمريرُ اللاصق لا يُرسَم في طرفيّةٍ من سطرين (046) [T349]", JS, "<1){this._setVisible(!1);return}", 1),
    # رقعةُ 047 [RTL-18]: المواضعُ الثلاثةُ تسأل دالّةَ المسافة. أسماءُ التوابع لا يغيّرها المصغِّر (‏`getCurrentScrollLeft` باقٍ في الحزمة)، والمنبعُ بلا
    # هذا الاسم.
    ("مسافةُ الفأرة إلى النصّ باتّجاه السطر (047) [RTL-18]", JS, ".getHorizontalDistanceToText(", 3),
    # رقعةُ 049 [T391]: نموذجُ الافتراضات يُنسخ قبل تعديله. والمنبعُ بلا هذا النسخ (عُدَّت 0 في حزمةٍ بلا الرقعة).
    ("افتراضٌ يتغيّر يبلغ المحرّرَ المفتوح (049) [T391]", JS, "this._configurationModel=this._configurationModel.merge()", 1),
    # رقعةُ 052 [T458] في العمليّة الرئيسة: كشفُ توزيعات WSL يتوقّف قبل ‎`wsl.exe -l -q`‎ إن لم يعمل WSL، وللسؤال عنه مهلة. وأوّلُ
    # النصّين آخرُ السؤال (‏`true` يصير ‎`!0`‎) ملاصقًا لرمي الخطأ. ولا يكتبهما المنبع (عُدّا 0 في حزمة 1.143.18221؛ وفيها السطرُ `trace("WSL is not installed, so…`).
    ("كشفُ توزيعات WSL يسأل عنه أوّلًا (052) [T458]", MAIN_JS, '(!0))throw new Error("WSL is not installed")', 1),
    ("للسؤال عن WSL مهلة (052) [T458]", MAIN_JS, '["--status"],{timeout:3e3}', 1),
    # رقعةُ 061 [T465]: مجلّداتٌ عربيّةٌ متتاليةٌ في المسار بترتيبها. والمنبعُ لا يكتب هذا التعبير.
    ("مجلّداتُ المسار بترتيبها (061) [T465]", JS, "/^(?:[a-zA-Z]:|~)?[\\\\/]/.test(", 1),
    # مرقِّعُ markdown_preview_scroll [T907]: المعاينةُ تعرف نصَّها من رقمه. واسمُ الخاصّيّة لا يغيّره المصغِّر، ولا يكتبه المنبعُ في هذا الملفّ (عُدّ 0 في نسخة أندرويد).
    ("المعاينةُ تعود إلى موضع القراءة [T907]", os.path.join(APP, "extensions", "markdown-language-features", "media", "index.js"), ".page===", 1),
    # مرقِّعُ markdown_preview_direction [T923]: اسمُ الصنف نصٌّ لا يغيّره المصغِّر، ولا يكتبه المنبعُ في الملفّين.
    ("قوائمُ المعاينة وجداولُها في اتّجاه نصّها [T923]", os.path.join(APP, "extensions", "markdown-language-features", "dist", "extension.js"), "other-direction", 1),
    ("وسمتُها معها [T923]", os.path.join(APP, "extensions", "markdown-language-features", "media", "markdown.css"), "li.other-direction", 1),
    # رقعةُ 077 [T497]: ‏Ctrl مع السهم يتبع اتّجاهَ السطر. أسماءُ التوابع لا يغيّرها المصغِّر، والمنبعُ بلا هذا الاسم (عُدَّ 0 في حزمةٍ بلا الرقعة).
    ("‏Ctrl مع السهم في جهته من الشاشة (077) [T497]", JS, "this._moveOpposite(", 1),
    ("السهمُ وحدَه في جهته من الشاشة في سطرٍ لاتينيٍّ يمينيّ (079) [T955]", JS, "this._moveInRtlLine(", 2),
    # رقعةُ 080 [T969]: عنوانُ الموقع في سؤال فتحه. والمنبعُ لا يكتب هذا التعبير.
    ("عنوانُ الرابط الخارجيّ يُقرأ كما كُتب (080) [T969]", JS, "p{Cc}\\p{Cf}\\u2028\\u2029]/gu,encodeURIComponent)", 1),
    # رقعةُ 097 [T1156]: السطرُ العربيّ في «المخرجات» من اليمين. الاسمُ من عندنا، فلا يُعدّ في حزمةٍ بلا الرقعة (عُدَّ 0 في 1.143.18767).
    ("السطرُ العربيّ في «المخرجات» من اليمين (097) [T1156]", JS, '"output-rtl-line"', 1),
    # رقعةُ 054 [T359]: وصولُ الخطّ يعيد القياس، والعرضُ المحفوظُ يُنسى. والمنبعُ لا يسأل عن خطّ المحرّر أوَصَل (عُدَّ 0 في حزمة 1.143.18646)،
    # ولا يمحو مواضعَ أعمدة السطر الطويل.
    ("وصولُ الخطّ يعيد قياسَه (054) [T359]", JS, '.getMassagedFontFamily()}`;try{if(', 1),
    ("مواضعُ أعمدة السطر الطويل تُنسى مع عرضه (054) [T359]", JS, "this._keyColumnPixelOffsetCache?.fill(-1)", 1),
    # رقعةُ 010 [T674]: خطوطُ المسافة البادئة تمضي من بداية السطر باتّجاهه. ولا تكتب الحزمةُ بلا التعديل هذا الشكل (عُدَّ 0 في 1.143.18646).
    ("خطوطُ المسافة البادئة على حافّة الحرف في السطر اليمينيّ (010) [T674]", JS, "?-1:1)*(", 1),
    # رقعةُ 055 [T608]: السهمُ إلى الزرّ التالي في الحوار باتّجاهه. ‏15 و17 السهمان الأيسر والأيمن، ولا تكتب الحزمةُ بلا الرقعة هذا
    # الاختيار (عُدَّت 0 في 1.143.18655).
    ("سهما الحوار باتّجاهه (055) [T608]", JS, "?15:17)", 1),
    # رقعةُ 063 [T240 · T248]: مبدِّلُ السهمين في dom.ts، تناديه القوائمُ وأشرطةُ الأدوات والتبويبات. ولا يكتب المنبعُ هذا الاختيار (عُدَّ 0 في 1.143.18660).
    ("السهمان يتبعان اتّجاهَ العنصر (063) [T240]", JS, "===15?17:15}", 1),
    # رقعةُ 075 [T936]: قائمةُ الإعدادات بعرض الصفحة حين تكون أضيقَ من 500. ولا يكتب المنبعُ `minimumSize` بهذه الصيغة.
    ("قائمةُ الإعدادات لا تُقصّ على شاشةٍ ضيّقة (075) [T936]", JS, "get minimumSize(){return Math.min(", 1),
    # رقعةُ 076 [T935]: نصُّ تكامل bash يُنسخ إلى الحزمة كما هو، فالعلامةُ سطرُه.
    ("ملفُّ المستخدم لا تدخله رموزُ طرفيّة bash (076) [T935]", _bundle_pair(("vs", "workbench", "contrib", "terminal", "common", "scripts", "shellIntegration-bash.sh")), "2>/dev/null >/dev/tty || builtin true", 1),
    # رقعةُ 078 [T957]: الرسالةُ عند طرفَيها، مُرسِلِها في إطار الدفتر ومستقبِلِها في المحرّر. ولا يكتبها المنبع.
    ("دفترُ Jupyter يُمرَّر بالإصبع (078) [T957]", JS, "did-scroll-touch", 2),
    # رقعةُ 082 [T332]: غلافُ قطع الرمز الواحد في السطر المحذوف، وأنماطُه. ولا يكتبهما المنبع (عُدّا 0 في 1.143.18660).
    ("السطرُ المحذوف في الفروق: غلافُ الرمز (082) [T332]", JS, "rtl-token", 1),
    ("والقطعُ سطريّةٌ لا صناديق (082) [T332]", CSS, ".view-line[dir]>span span:not(.mtkz,.mtkfullwidth)", 3),
    # قواعدُ القوائم اليمينيّة [T426]: محدِّداتُها الخمسةُ (في أربع قواعد) كلُّها بـ‎:dir(rtl)‎، والمنبعُ لا يكتبه (عُدَّت 0 في 1.143.18655).
    ("القوائمُ اليمينيّة في كلّ متصفّح [T426]", JS, ".monaco-menu.monaco-menu:dir(rtl) .monaco-action-bar.vertical", 5),
    # رقعةُ 058 [T461]: خطوةُ الجولة المفتوحة تُمرَّر حتّى تظهر كلُّها. والمنبعُ لا ينادي `closest` بهذا الصنف.
    ("خطوةُ الجولة تظهر كلُّها حين تُفتح (058) [T461]", JS, '.closest(".getting-started-detail-container")', 1),
    # القسم 53 [RTL-7]: قيمُ قوائم الإعدادات والشيفرةُ في وصفها باتّجاه محتواها.
    ("CSS53: قيمُ قوائم الإعدادات باتّجاه محتواها [RTL-7]", CSS,
     "html[dir=rtl] .monaco-workbench .settings-editor .setting-item-list .setting-list-object-row:not(.setting-item-bool)>.setting-list-object-value{unicode-bidi:plaintext;text-align:right}", 1),
    ("CSS53: الشيفرةُ في وصف الإعداد باتّجاه محتواها [RTL-7]", CSS,
     "html[dir=rtl] .monaco-workbench .select-box-description-markdown code{unicode-bidi:plaintext}", 1),
    # القسم 54 [RTL-9]: إغلاقُ الحوار في آخره لا فوق أيقونته، وحشوةُ رسالته معكوسة.
    ("CSS54: إغلاقُ الحوار في آخره [RTL-9]", CSS,
     "html[dir=rtl] .modern-ui-notifications-dialogs .monaco-dialog-box .dialog-toolbar-row{right:auto;left:var(--vscode-spacing-size80)}", 1),
    ("CSS54: حشوةُ رسالة الحوار معكوسة [RTL-9]", CSS,
     "html[dir=rtl] .modern-ui-notifications-dialogs .monaco-dialog-box:not(.align-vertical) .dialog-message-row .dialog-message-container"
     "{padding-left:var(--vscode-spacing-size200);padding-right:var(--vscode-spacing-size80)}", 1),
    ("CSS54: فراغُ خانة الحوار بينها وبين عبارتها [RTL-9]", CSS,
     "html[dir=rtl] .monaco-dialog-box .dialog-message-row .dialog-message-container .dialog-checkbox-row>.monaco-custom-toggle.monaco-checkbox"
     "{margin-right:0;margin-left:9px}", 1),
    ("CSS54: أزرارُ الحوار تحجز جهةَ الأيقونة يمينًا [RTL-9]", CSS,
     "html[dir=rtl] .monaco-dialog-box:not(.align-vertical)>.dialog-buttons-row>.dialog-buttons{margin-left:0;margin-right:67px}", 1),
    # القسم 55 [RTL-12]: عنوانُ بطاقة الجولة يلتفّ ولا يُقصّ من وسطه.
    ("CSS55: عنوانُ بطاقة الجولة يلتفّ [RTL-12]", CSS,
     ".monaco-workbench[dir=rtl] .part.editor>.content .gettingStartedContainer .gettingStartedSlideCategories .category-title"
     "{white-space:normal;text-overflow:clip;overflow-wrap:anywhere;display:-webkit-box;-webkit-box-orient:vertical;"
     "-webkit-line-clamp:3;line-clamp:3}", 1),
    # القسم 56 [RTL-14]: تسميةُ مركز الأوامر بحشوة البداية لا اليسرى.
    ("CSS56: تسميةُ مركز الأوامر بعيدةٌ عن حافّته [RTL-14]", CSS,
     ".monaco-workbench[dir=rtl] .part.titlebar>.titlebar-container>.titlebar-center>.window-title>.command-center"
     " .action-item.command-center-center .action-item.command-center-quick-pick.compact-mode{padding-left:0;padding-right:8px}", 1),
    # القسم 58 [RTL-17]: شاراتُ الإعداد بعد عنوانه وبفسحته.
    ("CSS58: عنوانُ الإعداد قبل شاراته [RTL-17]", CSS,
     ".monaco-workbench[dir=rtl] .settings-editor>.settings-body .settings-tree-container .setting-item-contents .setting-item-cat-label-container"
     "{float:right}", 1),
    ("CSS58: فسحةُ عنوان الإعداد عن شاراته [RTL-17]", CSS,
     ".monaco-workbench[dir=rtl] .settings-editor>.settings-body .settings-tree-container .setting-item-contents .setting-item-label"
     "{margin-right:0;margin-left:7px}", 1),
    ("CSS58: فسحةُ «تجريبيّ» عمّا بعدها [RTL-17]", CSS,
     ".monaco-workbench[dir=rtl] .settings-editor>.settings-body .settings-tree-container .setting-item-contents .setting-item-title"
     ">.setting-indicators-container .setting-indicator.setting-item-preview{margin-right:0;margin-left:4px;font-style:normal;unicode-bidi:isolate}", 1),
    ("CSS58: شاراتُ الإعداد بخطٍّ معتدل [T581]", CSS,
     ".monaco-workbench[dir=rtl] .settings-editor>.settings-body .settings-tree-container .setting-item-contents .setting-item-title"
     ">.setting-indicators-container{font-style:normal}", 1),
    # القسم 59 [THM-01l]: فسحةُ العدّاد والأزرار في مربّع بحث الطرفيّة في جهة البداية.
    ("CSS59: عدّادُ مربّع بحث الطرفيّة بعيدٌ عن الحقل [THM-01l]", CSS,
     ".monaco-workbench[dir=rtl] .simple-find-part .matchesCount{padding-left:0;padding-right:5px}", 1),
    ("CSS59: أزرارُ مربّع بحث الطرفيّة [THM-01l]", CSS,
     ".monaco-workbench[dir=rtl] .simple-find-part .button{margin-left:0;margin-right:3px}", 1),
    ("ورقةُ الهويّة: مقبضُ مربّع بحث المحرّر بلا خطٍّ ساكنًا [THM-01l]", CSS,
     "-color-theme-json .monaco-editor .find-widget .monaco-sash{background-color:var(--vscode-editorWidget-resizeBorder, transparent)}", 1),
    # القسم 61 [T461]: بطاقةُ خطوة الجولة لا تُقصّ من يسارها.
    ("CSS61: محتوى بطاقة الخطوة لا يتجاوزها [T461]", CSS,
     ".monaco-workbench[dir=rtl] .part.editor>.content .gettingStartedContainer .gettingStartedSlideDetails .getting-started-step"
     " .step-container{min-width:0}", 1),
    ("CSS61: سطرُ الاختصار يلتفّ [T461]", CSS,
     ".monaco-workbench[dir=rtl] .part.editor>.content .gettingStartedContainer .gettingStartedSlideDetails .getting-started-step"
     " .shortcut-message{flex-wrap:wrap;row-gap:6px;white-space:pre-wrap}", 1),
    # القسم 17ب في ورقة الهويّة [T462]: صفُّ الترويسة يتّسع للشعار.
    ("CSS [هويّة]: صفُّ ترويسة الترحيب يتّسع للشعار [T462]", CSS,
     ":has(>.header>.mihrab-welcome-mark){grid-template-rows:minmax(min-content,25%) minmax(min-content,auto) min-content}", 1),
    # القسم 60 [T602]: الحوارُ بعرض الشاشة الضيّقة، وأزرارُه لا تُقصّ. ما داخل ‎@media‎ لا يدمجه المصغِّرُ بما خارجها.
    ("CSS60: الحوارُ بعرض الشاشة الضيّقة [T602]", CSS, "@media(max-width:500px){html[dir=rtl] .monaco-dialog-box{width:90vw;min-width:0}", 1),
    ("CSS60: صفُّ أزرار الحوار لا ينكمش [T602]", CSS, "html[dir=rtl] .monaco-dialog-box>.dialog-buttons-row{flex-shrink:0}", 1),
    ("CSS60: أزرارُ الحوار تلتفّ بلا فراغ [T602]", CSS,
     "html[dir=rtl] .monaco-dialog-box:not(.align-vertical)>.dialog-buttons-row>.dialog-buttons{flex-wrap:wrap;margin-right:0}", 1),
    ("CSS60: ارتفاعُ الحوار من الظاهر [T629]", CSS, "html[dir=rtl] .monaco-dialog-modal-block .monaco-dialog-box{max-height:90dvh}", 1),
    # القسم 2 [RTL-16]: شاشةُ الطرفيّة تنتهي قبل شريط التمرير، وعلامةُ الأمر في الهامش.
    ("CSS2: حاويتا الطرفيّة يساريّتان فالشاشةُ قبل الشريط [RTL-16]", CSS,
     ".monaco-workbench[dir=rtl] .xterm .xterm-scrollable-element,.monaco-workbench[dir=rtl] .xterm .xterm-decoration-container{direction:ltr}", 1),
    ("CSS2: محتوى علامة الطرفيّة يمينيّ، ومنه تلميحُها [RTL-16]", CSS,
     ".monaco-workbench[dir=rtl] .xterm .xterm-decoration-container>.xterm-decoration{direction:rtl}", 1),
    # القسم 62 [T735]: ما يُعلَن لقارئ الشاشة لا يترك في الواجهة مساحةً تُمرَّر.
    ("CSS62: حاويةُ قارئ الشاشة خارجَ الشاشة من يمينها [T735]", CSS, ".monaco-workbench[dir=rtl] .monaco-aria-container{left:auto;right:-999em}", 1),
    # القسم 63: حوافُّ الطرفيّة في شاشةٍ يمينيّة [T589 · T590 · T732].
    ("CSS63: شريطُ الأمر المنتقَل إليه في الهامش [T732]", CSS,
     ".monaco-workbench[dir=rtl] .xterm .terminal-scroll-highlight{width:auto!important}", 1),
    ("CSS63: شريطُ الأسطر المثبّتة يبلغ شريطَ التمرير [T590]", CSS,
     ".monaco-workbench[dir=rtl].modern-ui .terminal-sticky-scroll{right:10px}", 1),
    ("CSS63: فسحةٌ بين السطر العربيّ وشريط التمرير [T589]", CSS,
     ".monaco-workbench[dir=rtl]:not(.mihrab-phone) .xterm{padding-right:6px}"
     ".monaco-workbench[dir=rtl]:not(.mihrab-phone) .xterm .xterm-scrollable-element{margin-right:-6px}", 1),
    # القسم 64 [T241 · T230]: المنتقي المنسدلُ المرسوم وحقلُه، وحبّةُ حالة الوكلاء.
    ("CSS64: خيارُ المنتقي يُقرأ باتّجاه نصّه [T241]", CSS, "html[dir=rtl] .monaco-workbench .monaco-select-box>option{unicode-bidi:plaintext}", 1),
    ("CSS64: صفوفُ المنتقي من اليمين [T241]", CSS,
     ".monaco-list-row:not(.option-separator)>.option-detail{float:right;padding-left:0;padding-right:6px;unicode-bidi:plaintext}", 1),
    ("CSS64: حبّةُ الوكلاء المختصرة [T230]", CSS,
     "html[dir=rtl] .monaco-workbench .agent-status-pill.compact-mode .agent-status-label{text-align:right}", 1),
    # إشاراتُ المرور على ماك [MAC-01]: الجهةُ من getTextInfo (لا يذكرها المنبعُ في القشرة)، وإزاحةُ شريط الأدوات معكوسة.
    ("جهةُ إشارات المرور من getTextInfo [MAC-01]", JS, ".getTextInfo?.()", 1),
    ("CSS50: شريطُ الأدوات داخل النافذة على ماك [MAC-01]", CSS,
     "html[dir=rtl] .monaco-workbench.mac:not(.web) .part.titlebar>.titlebar-container>.titlebar-right>.action-toolbar-container,"
     "html[dir=rtl] .monaco-workbench.mac:not(.web) .part.titlebar>.titlebar-container>.titlebar-right>.update-toolbar-container{right:auto;left:8px}", 1),
    ("CSS50: الحبّةُ تنتهي قبل إشارات المرور يمينًا [MAC-01]", CSS,
     ".titlebar-container:has(>.titlebar-left>.window-controls-container):before{"
     "left:calc(var(--modern-ui-floating-card-outer-margin) * var(--mihrab-titlebar-unit, 1));"
     "right:calc(var(--mihrab-titlebar-controls, 0px) + ", 1),
    # ‏[MAC-04]: حاويةُ الإشارات ‎78px‎ على macOS 26 — الإشاراتُ أكبر، وبعرض المنبع ‎70‎ تلاصق الحبّة.
    ("CSS50: حاويةُ الإشارات ‎78px‎ على macOS 26 [MAC-04]", CSS,
     "html[dir=rtl] .monaco-workbench.mac.macos-tahoe:not(.web) .part.titlebar>.titlebar-container .window-controls-container{width:78px}", 1),
    # ‏CORE031 [DG-01]: حبرُ شجرة التنقيح يتبع مفتاحَ حجم خطّ الشريط الجانبيّ.
    #
    # **والإبرةُ قاعدةُ macOS لا قاعدةُ الافتراض.** المتغيّرُ نفسُه
    # ‏(`--vscode-workbench-sidebar-font-size`) مستهلَكٌ في المنبع في عشرات المواضع
    # (‏`debugToolBar.css` · `debugViewlet.css` · `actionbar.css`)، فالبحثُ عن اسمه وحدَه
    # **يمرّ خضرةً والرقعةُ ساقطةٌ كلُّها** — حارسٌ يقيس المنبعَ ويظنّه يقيسنا. أمّا
    # ‏`calc(...*11/13)` فلا يكتبه إلّا هذه الرقعة، وهو الذي يُثبِت أنّ نسبةَ macOS
    # حُفِظت بدل أن تُطمَس برقمٍ حرفيّ.
    # **والإبرةُ بالفراغ الذي يكتبه المصغِّرُ فعلًا لا بالذي يُظنّ.** كُتبت أوّلَ مرّةٍ
    # مضغوطةً بلا فراغ (‏`,13px` و`*11/13`) على افتراضِ أنّ التصغيرَ يحذف كلَّ فراغ —
    # والحزمةُ تكتب `‏, 13px` و`* 11 / 13`. فاحمرّ الحارسُ على رقعةٍ **حاضرةٍ فعلًا**،
    # وهو الأحمرُ الكاذبُ الموصوفُ في `_squeeze_combinators` بعينه. والإبرةُ الآن
    # منقولةٌ عن المشحون، والتطبيعُ يوحّد الفراغَ إن تبدّل إعدادُ التصغير.
    ("‏CORE031: حجم خطّ شجرة التنقيح [DG-01]", CSS,
     ".debug-pane .monaco-list-row .expression{font-size:var(--vscode-workbench-sidebar-font-size, 13px)}", 1),
    ("‏CORE031: نسبة macOS محفوظة [DG-01]", CSS,
     "calc(var(--vscode-workbench-sidebar-font-size, 13px) * 11 / 13)", 1),
]


def _squeeze_combinators(s):
    """يحذف الفراغَ حول رابطات CSS (‏`>` `+` `~`) ويوحّد الفراغَ الباقي.

    المصغِّرُ يكتب `‏.a>.b` والمصدرُ يكتب `‏.a > .b` — والمقارنةُ الحرفيّةُ تراهما مختلفين.
    فكانت ثلاثُ قواعدَ من DG-01 **حاضرةً في الحزمة** وتُبلَّغ «غائبةً عن الحزمة (سقطت في
    التحزيم؟)». وأحمرُ كاذبٌ عطبٌ من صنف الأخضر الكاذب لا نقيضُه: كلاهما يفصل الحارسَ
    عن الواقع، وهذا يُعلِّم تجاهُلَه — فيمرّ الغيابُ الحقيقيُّ يومَ يقع.
    التطبيعُ يُجرى على **الطرفين** كي لا يصير تساهلًا في اتّجاهٍ واحد.
    """
    return re.sub(r"\s*([>+~])\s*", r"\1", re.sub(r"\s+", " ", s))


def _count(path, needle):
    if not os.path.isfile(path):
        return None
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        blob = f.read()
    n = blob.count(needle)
    if n:
        return n
    # لا يُطبَّع إلّا **بعد** فشل المطابقة الحرفيّة، ولإبرةٍ فيها رابطةٌ أو فراغ: إبرةٌ
    # بلا فراغٍ (اسمُ دالّةٍ، سلسلةُ نصّ) لا شأنَ لها بتصغير CSS، وتطبيعُها تساهلٌ بلا سبب.
    if not re.search(r"[>+~]|\s", needle):
        return 0
    return _squeeze_combinators(blob).count(_squeeze_combinators(needle))


_checks = []

# ‏**تخطٍّ مُعلَنٌ لا صامت.** بعد أن صار `DIST` مشتقًّا من المنصّة، صارت فحوصُ
# ويندوز تعمل على لينكس فتحمرّ على بناءٍ سليم (‏`Mihrab.exe` · `code.ico` ·
# ‏`VERSIONINFO`). والبديلُ السهل — إعادةُ تثبيت المسار على ويندوز — يُعيد العطبَ
# الأصليّ: صمتُ الطبقة كلِّها على المنصّة التي تُنتج بناءَ الويب المنشور.
# فيُعلَن ما يخصّ منصّةً بعينها، ويُطبَع تخطّيه بسببه.
import platform as _platform

_IS_WIN = _platform.system() == "Windows"


class _Skip(Exception):
    """تخطٍّ **معلَن** من داخل الفحص: شرطُه غيرُ متحقّقٍ في هذه الشجرة.

    يُميَّز عن الفشل عمدًا، ويُطبَع بسببِه ويُخصَم من العدّ — فلا نَدَّعي تغطيةً لم تجرِ
    ولا نُحمِّر بناءً سليمًا لم يُخرِج هدفًا اختياريًّا.
    """


def check(name, win_only=False):
    def deco(fn):
        _checks.append((name, fn, win_only))
        return fn
    return deco


@check("Mihrab.exe منتَج", win_only=True)
def _exe():
    assert os.path.isfile(EXE), f"لا exe: {EXE}"


def _dist_arch():
    """معماريّةُ الحزمة المقيسة من اسمها (`VSCode-<نظام>-<معماريّة>`)، وx64 إن لم تُقرأ."""
    m = re.match(r"VSCode-[a-z0-9]+-([a-z0-9]+)$", os.path.basename(os.path.normpath(DIST)))
    return m.group(1) if m else "x64"


# الثنائيّاتُ التي نبنيها نحن: تحمل ناشرَنا. وثنائيّاتُ الأطراف الأخرى (‏`rg.exe` و`*.node` …) كانت هنا
# حين كان `rcedit` يختمها باسمنا؛ صارت تُشحن كما وصلت ويقيسها `_thirdparty_as_received` [SIGN-03].
_VERSIONED_BINARIES = [
    "Mihrab.exe",
    os.path.join("bin", "mihrab-tunnel.exe"),
]
_EXPECTED_COMPANY = "Mihrab"


def _version_fields(path):
    """‏CompanyName/ProductName/LegalCopyright من VS_VERSION_INFO، أو None إن تعذّر.

    **عبر PowerShell لا بقارئٍ محلّيّ الصنع.** جُرِّب قارئُ بايتٍ يبحث عن المفتاح
    بترميز UTF-16LE ثمّ يقرأ ما بعده: نجح على `rg.exe` و`mihrab-tunnel.exe` وأعاد على
    `Mihrab.exe` قيمةَ مفتاحٍ مجاور (`CompanyShortName`) واسمَ منتَجٍ مشوَّشًا — لأنّ
    قسمَ موارد Electron أكبرُ وبنيتُه لا تُقرَأ بالجوار. وحارسٌ يعيد قيمةً خاطئةً
    أسوأُ من حارسٍ لا يعمل. فـ`.VersionInfo` في .NET هو القارئُ الذي يقرأ ما يقرؤه
    ويندوز نفسُه — وهو المرجعُ الذي نحرسه أصلًا.
    """
    ps = shutil.which("powershell") or shutil.which("pwsh")
    if not ps:
        return None
    script = (
        "$v=(Get-Item -LiteralPath $env:MIHRAB_VI_PATH).VersionInfo;"
        "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
        "Write-Output $v.CompanyName; Write-Output $v.ProductName;"
        "Write-Output $v.LegalCopyright"
    )
    env = dict(os.environ, MIHRAB_VI_PATH=path)
    try:
        r = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-Command", script],
                           capture_output=True, env=env, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    if r.returncode != 0:
        return None
    lines = r.stdout.decode("utf-8", "replace").replace("\r", "").split("\n")
    while len(lines) < 3:
        lines.append("")
    return {"CompanyName": lines[0].strip(), "ProductName": lines[1].strip(),
            "LegalCopyright": lines[2].strip()}


@check("ناشرُ الثنائيّات المشحونة هو ناشرُنا [BR-04]", win_only=True)
def _binary_publisher():
    """‏`CompanyName` هو ما يعرضه ويندوز ناشرًا، وما تقرؤه أدواتُ الجرد وسياساتُ AppLocker.

    **وقد قِيس في المشحون** (‏1.126.05942): `Mihrab.exe` يقول «VSCodium»،
    و`bin/mihrab-tunnel.exe` يقول «**Microsoft Corporation**» — ملفٌّ باسمنا واسمُ منتَجِنا
    فيه (محراب) ينسب نفسَه إلى جهةٍ حقيقيّةٍ ليست ناشرَه.

    ولم يمسكه حارسٌ لأنّ حرّاسَ الهويّة يسألون `product.json` والنصَّ المُصيَّر، وهما
    صحيحان تمامًا. أمّا `VERSIONINFO` فمَورِدُه مصادرُ البناء لا المنتَج (حزمةُ Electron
    ومواردُ CLI) ولم يكن في نطاق أيّ فحص.

    ويزداد وزنُه مع التوقيع: التوقيعُ يقول ناشرًا والملفُّ يقول غيرَه، فيعرض
    ويندوز المتناقضَين في النافذة نفسِها — وشروطُ التوقيع للمشاريع المفتوحة تشترط
    بياناتِ منتَجٍ صحيحةً على كلّ ما يُوقَّع.
    """
    probed = 0
    for rel in _VERSIONED_BINARIES:
        path = os.path.join(DIST, rel)
        if not os.path.isfile(path):
            continue
        fields = _version_fields(path)
        if fields is None:
            print("  ⏭️  لا PowerShell لقراءة VERSIONINFO — تخطٍّ.")
            return
        probed += 1
        co = fields["CompanyName"]
        assert co == _EXPECTED_COMPANY, (
            f"{rel}: CompanyName = {co!r} لا {_EXPECTED_COMPANY!r} — "
            "الملفُّ ينسب نفسَه إلى ناشرٍ ليس ناشرَه")
        cp = fields["LegalCopyright"]
        assert "VSCodium" not in cp and "Microsoft" not in cp, (
            f"{rel}: LegalCopyright ما زال يذكر جهةً أخرى: {cp!r}")
        assert "All rights reserved" not in cp, (
            f"{rel}: LegalCopyright يقول «All rights reserved» ومحرابٌ تحت MIT: {cp!r}")
    # شاهدُ تفعيلٍ موجَب: لا ملفَّ يُقاس ⇒ الفحصُ يمرّ على العمى.
    assert probed, ("لم يُقَس أيُّ ثنائيّ — لا حزمةَ أو تغيّرت المسارات "
                    "(‏_VERSIONED_BINARIES)")
    print(f"  ↳ {probed} ثنائيًّا: CompanyName={_EXPECTED_COMPANY}")


@check("ثنائيّاتُ الأطراف الأخرى تُشحن كما وصلت: لا اسمَنا فيها، وبايتاتُها بايتاتُ المصدر [SIGN-03]", win_only=True)
def _thirdparty_as_received():
    """‏`rg.exe` و`*.node` في الحزمة ليست لنا: لا نكتب عليها بياناتِ نسختنا ولا نوقّعها (‏`docs/سياسة-توقيع-الشيفرة.md`).

    القواعدُ ووجهُها في `tests/bundle/thirdparty_bins.py`. وشجرةُ المصدر هي شجرةُ هذه الحزمة (‏`_TREE_ROOT`، ومعها
    ‏`MIHRAB_TREE_ROOT`/`MIHRAB_REQUIRE_TREE` كفحوص الشجرة الأخرى): في CI غيابُها أو غيابُ PowerShell فشلٌ لا تخطٍّ،
    فبلا مطابقة البايتات لا يُمسَك ختمٌ باسمٍ غيرِ ممنوعٍ نصًّا.
    """
    T = _thirdparty_bins()
    if not _powershell():
        assert not TREE_REQUIRED, "لا PowerShell لقراءة VERSIONINFO — والفحصُ مطلوب (‏MIHRAB_REQUIRE_TREE=1)"
        raise _Skip("لا PowerShell لقراءة VERSIONINFO")
    src, why = _TREE_ROOT, None
    if TREE_FOREIGN:
        why = "MIHRAB_DIST_ROOT بلا MIHRAB_TREE_ROOT: الشجرةُ المحلّيّة ليست شجرةَ هذه الحزمة"
    elif not os.path.isdir(os.path.join(src, "node_modules")):
        why = f"لا شجرةَ مصدرٍ ({src})"
    elif not TREE_REQUIRED and not glob.glob(os.path.join(src, "node_modules", "@vscodium",
                                                          "os-proxy-resolver-win32-" + _dist_arch() + "*")):
        # جهازُ مطوّر: شجرةٌ بُنيت لمعماريّةٍ أخرى بعد هذه الحزمة — مقارنتُها تُسقط كلَّ ملفٍّ بلا عطب.
        why = f"شجرةُ المصدر ليست لمعماريّة الحزمة ({_dist_arch()})"
    if why:
        src = None
    n, bad = T.problems(DIST, src, _version_fields_many(T.find(DIST)), TREE_REQUIRED)
    assert not bad, "ثنائيّاتٌ ليست لنا عُدِّلت أو تحمل اسمًا ليس لها:\n    " + "\n    ".join(bad)
    print(f"  ↳ {n} ثنائيًّا مساعدًا: بلا اسمنا" + ("، ومطابقةٌ للمصدر بايتيًّا" if src else
                                                   " — البايتاتُ لم تُطابَق: " + why))


def _thirdparty_bins():
    """‏`tests/bundle/thirdparty_bins.py` من مساره لا من `sys.path` (يعمل تحت `python -I` ومن أيّ مجلّد)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_thirdparty_bins", os.path.join(HERE, "thirdparty_bins.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _powershell():
    return shutil.which("powershell") or shutil.which("pwsh")


def _version_fields_many(rels):
    """⇐ قارئٌ `path ⇒ dict|None` لحقول VERSIONINFO في الثنائيّات المساعدة، **بنداءِ PowerShell واحد** لها كلِّها
    (لا نداءٍ لكلٍّ منها: عشرون ثانيةً على عدّاءات GitHub). ملفٌّ تعذّرت قراءتُه ⇐ None فيعدّه `problems` عيبًا."""
    paths = [os.path.abspath(os.path.join(DIST, r)) for r in rels]
    script = (
        "[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
        "$r = foreach ($p in ($env:MIHRAB_VI_PATHS -split \"`n\")) {"
        " try { $v = (Get-Item -LiteralPath $p -ErrorAction Stop).VersionInfo;"
        " [pscustomobject]@{p=$p; ok=$true; CompanyName=''+$v.CompanyName; ProductName=''+$v.ProductName;"
        " FileDescription=''+$v.FileDescription; LegalCopyright=''+$v.LegalCopyright} }"
        " catch { [pscustomobject]@{p=$p; ok=$false} } };"
        "ConvertTo-Json -InputObject @($r) -Compress"
    )
    got = {}
    try:
        r = subprocess.run([_powershell(), "-NoProfile", "-NonInteractive", "-Command", script],
                           capture_output=True, timeout=120,
                           env=dict(os.environ, MIHRAB_VI_PATHS="\n".join(paths)))
        if r.returncode == 0:
            for o in json.loads(r.stdout.decode("utf-8", "replace") or "[]"):
                if o.get("ok"):
                    got[os.path.normcase(o["p"])] = {k: (o.get(k) or "").strip()
                                                     for k in ("CompanyName", "ProductName", "FileDescription",
                                                               "LegalCopyright")}
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return lambda path: got.get(os.path.normcase(os.path.abspath(path)))


@check("هوية بصريّة: كلّ أصول win32 في الحزمة = مصدر محراب (بايتيًّا)", win_only=True)
def _app_icon():
    for src, target in B.BRANDING_ASSETS:
        sp = os.path.join(ROOT, *src.split("/"))
        tp = os.path.join(WIN32_OUT, target)
        assert os.path.isfile(sp), f"لا أصل مصدر: {src} (شغّل assets/branding/gen_ico.py)"
        assert os.path.isfile(tp), f"لا {target} في الحزمة (لم تُحقَن الهوية؟)"
        # البايتاتُ مباشرةً لا ‏filecmp.cmp (تخزينُه بمفتاح الحجم ووقت التعديل تقلّب — انظر _linux_mac_icon).
        with open(sp, "rb") as f1, open(tp, "rb") as f2:
            same = f1.read() == f2.read()
        assert same, f"{target} المشحون ≠ {src} (رجعت هوية VSCodium؟)"


@check("هوية بصريّة: أيقونةُ التطبيق في حزمة لينكس (code.png) وmacOS (‎.icns‎) = مصدرُ محراب")
def _linux_mac_icon():
    """الحقنُ ينسخهما بسقوطٍ رشيق (‏`if [ -f … ]`)، فغيابُهما في التجهيز لا يُفشِل البناء ويُشحن
    شعارُ VSCodium. هذا المِجَسُّ قاطعُ ذلك الغياب: يقيس الحزمةَ على منصّتها، بايتًا ببايت."""
    import platform
    src = os.path.join(ROOT, *B.BRANDING_LINUX_SOURCE.split("/"))
    assert os.path.isfile(src), f"لا أصل مصدر: {B.BRANDING_LINUX_SOURCE}"
    sysname = platform.system()
    if sysname == "Linux":
        # ‏gulpfile.vscode.ts يضمّ ‎`resources/linux/code.png`‎ إلى التطبيق (‏base: '.').
        shipped = os.path.join(APP, "resources", "linux", "code.png")
        assert os.path.isfile(shipped), (
            f"لا code.png في حزمة لينكس: {shipped} — تحقّق من سطر تجهيز code.png في build.sh، أو أعِد البناء")
        # البايتاتُ مباشرةً لا ‏filecmp.cmp: ذاك يخزّن نتيجته بمفتاح (الحجم، وقتُ التعديل)، فملفٌّ يُكتب بالحجم
        # نفسِه في نبضة الساعة نفسِها يُعاد له «متطابق» مخزَّنًا (تقلّبٌ قِيس: 3 من 200).
        with open(src, "rb") as f1, open(shipped, "rb") as f2:
            same = f1.read() == f2.read()
        assert same, (
            f"{shipped} ≠ {B.BRANDING_LINUX_SOURCE}: شعارُ VSCodium، أو حزمةٌ أقدم من المصدر، أو تجهيزٌ "
            "تخطّاه ‎[[ -f ]]‎ — تحقّق من سطر تجهيز code.png في build.sh، أو أعِد البناء")
        print("  ↳ لينكس: resources/linux/code.png = مصدر محراب")
    elif sysname == "Darwin":
        # ‏@vscode/gulp-electron (darwin.js) ينسخ darwinIcon إلى ‎`Contents/Resources/<productName>.icns`‎
        # ويكتب اسمَه في ‎`CFBundleIconFile`‎؛ فيُقرأ الاسمُ من Info.plist ولا يُخمَّن.
        import plistlib
        plist = os.path.join(DIST, "Info.plist")
        assert os.path.isfile(plist), f"لا Info.plist في حزمة macOS: {plist} — حزمةٌ ناقصة؟ أعِد البناء"
        with open(plist, "rb") as f:
            icon = plistlib.load(f).get("CFBundleIconFile")
        assert icon, f"{plist} بلا CFBundleIconFile — لا يُعرف ملفُّ أيقونة التطبيق (تغيّر تغليفُ macOS؟)"
        shipped = os.path.join(DIST, "Resources", icon if icon.endswith(".icns") else icon + ".icns")
        assert os.path.isfile(shipped), f"لا {icon} في حزمة macOS: {shipped} — تحقّق من سطر تجهيز code.icns في build.sh وسطرها في الحقن، أو أعِد البناء"
        # ‏.icns أصلٌ ملتزَمٌ يرسمه gen_ico.py بمقاساته (لا يُولَّد في البناء): الحزمةُ تحمله كما هو.
        with open(os.path.join(ROOT, *B.BRANDING_MAC_SOURCE.split("/")), "rb") as f:
            want = f.read()
        with open(shipped, "rb") as f:
            assert f.read() == want, (
                f"{shipped} ≠ {B.BRANDING_MAC_SOURCE}: شعارُ VSCodium، أو حزمةٌ أقدم، "
                "أو تجهيزٌ تخطّاه ‎[[ -f ]]‎ — تحقّق من سطر تجهيز code.icns في build.sh، أو أعِد البناء")
        print(f"  ↳ macOS: Contents/Resources/{icon} = مصدر محراب (‏logo/mihrab.icns)")
    else:
        raise _Skip(f"تُقاس في وظيفتَي لينكس وmacOS، لا على {sysname}")


def _mac_doc_icons(plist_path, resources, rows):
    """أيقوناتُ أنواع الملفّات في حزمة macOS. ‏electron.ts يكتب لكلّ نوعٍ ‎`CFBundleTypeIconFile`‎ في Info.plist،
    و@vscode/gulp-electron ينسخ ‎resources/darwin/<أيقونة>.icns‎ إلى ‎Contents/Resources/‎. فلكلّ صفّ: الاسمُ
    يُقرأ في Info.plist (وإلّا فالأيقونةُ ميّتة)، والملفُّ = مصدرُه الملتزَم بايتيًّا. ⇒ عددُ ما قِيس."""
    import plistlib
    with open(plist_path, "rb") as f:
        types = plistlib.load(f).get("CFBundleDocumentTypes") or []
    used = {t.get("CFBundleTypeIconFile") for t in types if isinstance(t, dict)}
    assert used - {None}, f"{plist_path} بلا CFBundleDocumentTypes بأيقونات — تغيّر تغليفُ macOS؟"
    for src, name in rows:
        assert name in used, (f"لا نوعَ في Info.plist يقرأ {name} — أيقونةٌ ميّتة (تغيّر electron.ts في المنبع؟)؛ "
                              "أزِل صفَّها من BRANDING_FILETYPES_MAC أو أعِد ربطَه")
        shipped = os.path.join(resources, name)
        assert os.path.isfile(shipped), f"لا {name} في Contents/Resources — لم يُحقَن؟ أعِد البناء"
        with open(os.path.join(ROOT, *src.split("/")), "rb") as f:
            want = f.read()
        with open(shipped, "rb") as f:
            assert f.read() == want, (f"{name} في الحزمة ≠ {src}: أيقونةُ VSCodium، أو حزمةٌ أقدم — "
                                      "تحقّق من حلقة ft-*.icns في build.sh والحقن، أو أعِد البناء")
    return len(rows)


@check("هوية بصريّة: أيقوناتُ أنواع الملفّات في حزمة macOS = ‎.icns‎ مصدر محراب، ويقرؤها Info.plist")
def _mac_filetype_icons():
    import platform
    if platform.system() != "Darwin":
        raise _Skip(f"تُقاس في وظيفة macOS، لا على {platform.system()}")
    plist = os.path.join(DIST, "Info.plist")
    assert os.path.isfile(plist), f"لا Info.plist في حزمة macOS: {plist} — حزمةٌ ناقصة؟ أعِد البناء"
    n = _mac_doc_icons(plist, os.path.join(DIST, "Resources"), B.BRANDING_MAC_FILETYPES)
    print(f"  ↳ {n} أيقونةَ نوعٍ = المصدر، وكلٌّ يقرؤه Info.plist")


# شجرةُ vscode بعد الحقن: ما لا يُشحن داخل التطبيق (صورُ المُثبِّت يقرؤها code.iss منها وقتَ التغليف).
# ‏MIHRAB_TREE_ROOT يجاوزها (مثلُ MIHRAB_DIST_ROOT للحزمة)؛ وإن جووزت الحزمةُ وحدها فالشجرةُ المحلّيّة من بناءٍ
# آخر — لا تُقاس (تخطٍّ معلَن) كي لا تُنسب نتيجتُها إلى الحزمة المفحوصة.
_TREE_ROOT = os.environ.get("MIHRAB_TREE_ROOT") or os.path.join(ROOT, ".upstream", "vscode")
TREE_WIN32 = os.path.join(_TREE_ROOT, "resources", "win32")
TREE_LINUX = os.path.join(_TREE_ROOT, "resources", "linux")
TREE_FOREIGN = bool(os.environ.get("MIHRAB_DIST_ROOT")) and not os.environ.get("MIHRAB_TREE_ROOT")
TREE_REQUIRED = os.environ.get("MIHRAB_REQUIRE_TREE") == "1"


@check("هوية بصريّة: صورُ معالج التثبيت وبلاطةُ قائمة ابدأ في شجرة vscode بعد الحقن = مصدرُ محراب (بايتيًّا)")
def _win32_tree_assets():
    """صورُ Inno لا تُشحن في التطبيق: يضمّها المُثبِّتُ من resources/win32 في الشجرة. فتُقاس هناك، على كلّ منصّة
    (الحقنُ واحد)، بعد البناء الذي حقنها."""
    why = ("MIHRAB_DIST_ROOT بلا MIHRAB_TREE_ROOT: الشجرةُ المحلّيّة ليست شجرةَ هذه الحزمة" if TREE_FOREIGN else
           f"لا شجرةَ vscode بعد الحقن ({TREE_WIN32})" if not os.path.isdir(TREE_WIN32) else None)
    if why:
        # البوّابةُ (‏build-matrix.yml) ترفع MIHRAB_REQUIRE_TREE: حارسٌ يتخطّى نفسَه فيها ليس حارسًا.
        assert not TREE_REQUIRED, why + " — والشجرةُ مطلوبة (‏MIHRAB_REQUIRE_TREE=1)"
        raise _Skip(why + " — تُقاس في وظائف البناء (‏MIHRAB_REQUIRE_TREE=1 يجعل غيابَها فشلًا)")
    bad = []
    for src, target in B.BRANDING_WIN32_TREE:
        with open(os.path.join(ROOT, *src.split("/")), "rb") as f:
            want = f.read()
        p = os.path.join(TREE_WIN32, target)
        got = open(p, "rb").read() if os.path.isfile(p) else None
        if got != want:
            bad.append(target + (" غائب" if got is None else " ≠ مصدره"))
    assert not bad, ("في resources/win32 بعد الحقن: " + " · ".join(bad)
                     + " — صورُ VSCodium في المُثبِّت؟ تحقّق من حلقة ‎_wasset‎ في build/patch_bundle_extensions.py")
    print(f"  ↳ {len(B.BRANDING_WIN32_TREE)} أصلًا في resources/win32 = مصدر محراب")


def _iss_registry_errors(iss, win_icons, shipped):
    """أخطاءُ سجلّ ويندوز في code.iss بعد الترقيع: كلُّ امتدادٍ في ‏win_icons (‏patch_filetype_icons.WIN_ICONS) يشير
    ‏DefaultIcon فيه إلى أيقونته، ولا يشير امتدادٌ إلى أيقونةٍ خارج ‏shipped (‏BRANDING_FILETYPES_WIN وcode). نصٌّ لا ملفّ."""
    import re
    rows = dict(re.findall(r'Software\\Classes\\\{#RegValueName\}(\.[\w.+-]+)\\DefaultIcon"; ValueType: string; '
                           r'ValueName: ""; ValueData: "[^"]*\\resources\\win32\\([\w-]+)\.ico"', iss))
    errs = [f"{ext} ⇐ {rows.get(ext, 'لا سطر')} (المتوقَّع {icon})" for ext, icon in sorted(win_icons.items())
            if rows.get(ext) != icon]
    errs += [f"{ext} ⇐ {icon}.ico لا تُشحن" for ext, icon in sorted(rows.items()) if icon not in shipped]
    return errs


@check("هوية بصريّة: سجلُّ ويندوز في code.iss بعد الحقن يقرن كلَّ لغةٍ بأيقونتها، ولا يشير إلى أيقونةٍ لا تُشحن")
def _win32_tree_registry():
    """‏code.iss لا يُشحن في التطبيق: يقرؤه Inno وقتَ التغليف، فيُقاس في الشجرة كصور المُثبِّت. وأثرُ
    ‏build/patch_filetype_icons.py فيه هو ما يراه المستخدم: أيقونةُ ملفّ Rust في المستكشف."""
    iss_path = os.path.join(_TREE_ROOT, "build", "win32", "code.iss")
    why = ("MIHRAB_DIST_ROOT بلا MIHRAB_TREE_ROOT: الشجرةُ المحلّيّة ليست شجرةَ هذه الحزمة" if TREE_FOREIGN else
           f"لا شجرةَ vscode بعد الحقن ({iss_path})" if not os.path.isfile(iss_path) else None)
    if why:
        assert not TREE_REQUIRED, why + " — والشجرةُ مطلوبة (‏MIHRAB_REQUIRE_TREE=1)"
        raise _Skip(why + " — تُقاس في وظائف البناء (‏MIHRAB_REQUIRE_TREE=1 يجعل غيابَها فشلًا)")
    import importlib.util
    spec = importlib.util.spec_from_file_location("_ft_icons", os.path.join(ROOT, "build", "patch_filetype_icons.py"))
    ft = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ft)
    with open(iss_path, encoding="utf-8") as f:
        iss = f.read()
    errs = _iss_registry_errors(iss, ft.WIN_ICONS, set(B.BRANDING_FILETYPES_WIN) | {"code"})
    assert not errs, ("سجلُّ ويندوز في build/win32/code.iss: " + " · ".join(errs[:6])
                      + (f" …و{len(errs) - 6} غيرُها" if len(errs) > 6 else "")
                      + " — رقعةُ أيقونات الأنواع لم تُطبَّق؟ تحقّق من خطوة patch_filetype_icons.py في سجلّ المنفِّذ")
    print(f"  ↳ {len(ft.WIN_ICONS)} امتدادًا بأيقونتها في سجلّ ويندوز")


def _iss_arabic_errors(iss, ar):
    """أخطاءُ المثبِّت العربيّ [INS-01] في code.iss بعد الترقيع، و‏ar وحدةُ build/patch_installer_arabic.py. نصٌّ لا ملفّ:
    العربيّةُ أوّلُ لغة، و‏[Setup] لا يسأل ولا يقرأ لغةَ ويندوز ولا يعيد لغةَ التثبيت السابق، وكلُّ رسالةٍ في
    المرقِّع مكتوبةٌ بادئتُها ‏`arabic.`، ونافذتا ‏[Code] تقرآن ‏`CustomMessage` ولهما سطرٌ بلا بادئة (بلاه يرمي
    ‏`/LANG=english` «Unknown custom message» وقتَ التشغيل لا التصريف). يُقرأ الملفُّ نصًّا فالنهاياتُ LF."""
    import re
    errs = []
    sec = re.search(r"^\[Setup\]\n(.*?)(?=^\[)", iss, re.S | re.M)
    setup = sec.group(1) if sec else ""
    for want in ("ShowLanguageDialog=no", "LanguageDetectionMethod=none", "UsePreviousLanguage=no"):
        if not re.search(r"^" + re.escape(want) + r"$", setup, re.M):
            errs.append("[Setup] بلا " + want)
    sec = re.search(r"^\[Languages\]\n(.*?)(?=^\[)", iss, re.S | re.M)
    langs = re.findall(r'^Name: "([^"]+)"', sec.group(1) if sec else "", re.M)
    if langs[:1] != [ar.LANGUAGE]:
        errs.append("أوّلُ لغةٍ " + (langs[0] if langs else "لا شيء") + " لا " + ar.LANGUAGE)
    keys = [k for k, _v in ar.MESSAGES + ar.CUSTOM_MESSAGES] + [m[0] for m in ar.CODE_MESSAGES]
    lost = [k for k in keys if not re.search(r"^" + ar.LANGUAGE + r"\." + k + "=", iss, re.M)]
    if lost:
        errs.append("بلا عربيّة: " + ", ".join(lost[:5]) + (f" …و{len(lost) - 5}" if len(lost) > 5 else ""))
    code = [m[0] for m in ar.CODE_MESSAGES]
    bare = [k for k in code if not re.search(r"^" + k + "=", iss, re.M)]
    if bare:
        errs.append("بلا سطرٍ لكلّ اللغات: " + ", ".join(bare))
    if re.search(r"MsgBox\('[A-Z{]", iss) or sum(iss.count("CustomMessage('" + k + "')") for k in code) != len(code):
        errs.append("نافذةُ رسالةٍ في [Code] ما زالت بالإنجليزيّة")
    return errs


@check("المثبِّت: code.iss بعد الحقن عربيٌّ — العربيّةُ أوّلًا بلا سؤالٍ ولا لغةٍ سابقة، ورسائلُه معرَّبة [INS-01]")
def _win32_tree_installer_arabic():
    """‏code.iss لا يُشحن في التطبيق: يقرؤه Inno وقتَ التغليف، فيُقاس في الشجرة. وأثرُ build/patch_installer_arabic.py فيه
    هو أوّلُ ما يراه المستخدم: لغةُ معالج التثبيت."""
    iss_path = os.path.join(_TREE_ROOT, "build", "win32", "code.iss")
    why = ("MIHRAB_DIST_ROOT بلا MIHRAB_TREE_ROOT: الشجرةُ المحلّيّة ليست شجرةَ هذه الحزمة" if TREE_FOREIGN else
           f"لا شجرةَ vscode بعد الحقن ({iss_path})" if not os.path.isfile(iss_path) else None)
    if why:
        assert not TREE_REQUIRED, why + " — والشجرةُ مطلوبة (‏MIHRAB_REQUIRE_TREE=1)"
        raise _Skip(why + " — تُقاس في وظائف البناء (‏MIHRAB_REQUIRE_TREE=1 يجعل غيابَها فشلًا)")
    import importlib.util
    spec = importlib.util.spec_from_file_location("_installer_ar", os.path.join(ROOT, "build", "patch_installer_arabic.py"))
    ar = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ar)
    with open(iss_path, encoding="utf-8") as f:
        iss = f.read()
    errs = _iss_arabic_errors(iss, ar)
    assert not errs, ("المثبِّت في build/win32/code.iss: " + " · ".join(errs)
                      + " — رقعةُ المثبِّت العربيّ لم تُطبَّق؟ تحقّق من صفّه في APPLY_STEPS (patches/manifest.py)")
    print(f"  ↳ العربيّةُ أوّلُ لغة، و{len(ar.MESSAGES) + len(ar.CUSTOM_MESSAGES) + len(ar.CODE_MESSAGES)} رسالةً معرَّبة")


def _licensing():
    import importlib.util
    spec = importlib.util.spec_from_file_location("_licensing", os.path.join(ROOT, "build", "lib", "licensing.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@check("الرخصة: ‏resources/app/LICENSE.txt المشحون = ‏LICENSE المستودع [LIC-01]")
def _shipped_license():
    """‏`prepare_vscode.sh` ينسخ رخصةَ VSCodium إلى الجذر، و`build/patch_license.py` ينسخ رخصتَنا فوقها. هنا يُقاس ما شُحن:
    رخصةٌ أخرى في التطبيق تعني أنّ الرقعةَ لم تُطبَّق، أو أنّ التحزيمَ أخذ الملفَّ من غير الشجرة."""
    lic = _licensing()
    path = os.path.join(APP, "LICENSE.txt")
    assert os.path.isfile(path), f"لا LICENSE.txt في التطبيق: {path}"
    with open(path, encoding="utf-8") as f:   # نهاياتٌ موحَّدة: يُقارَن النصّ
        got = f.read()
    assert got.strip() == lic.license_text(ROOT).strip(), (
        "LICENSE.txt المشحون ليس LICENSE المستودع (أصحابه: " + " · ".join(lic.holders(got))
        + ") — رخصةُ VSCodium؟ تحقّق من صفّ patch_license.py في APPLY_STEPS (patches/manifest.py)")
    print("  ↳ أصحابُ الحقوق المشحونون: " + " · ".join(lic.holders(got)))


@check("الرخصة: صفحةُ مثبِّت ويندوز في الشجرة بعد الحقن = ‏licensing.rtf()، و‏code.iss يعرضها لكلّ لغة [LIC-01]")
def _tree_installer_license():
    iss_path = os.path.join(_TREE_ROOT, "build", "win32", "code.iss")
    why = ("MIHRAB_DIST_ROOT بلا MIHRAB_TREE_ROOT: الشجرةُ المحلّيّة ليست شجرةَ هذه الحزمة" if TREE_FOREIGN else
           f"لا شجرةَ vscode بعد الحقن ({iss_path})" if not os.path.isfile(iss_path) else None)
    if why:
        assert not TREE_REQUIRED, why + " — والشجرةُ مطلوبة (‏MIHRAB_REQUIRE_TREE=1)"
        raise _Skip(why + " — تُقاس في وظائف البناء (‏MIHRAB_REQUIRE_TREE=1 يجعل غيابَها فشلًا)")
    lic = _licensing()
    with open(iss_path, encoding="utf-8") as f:
        iss = f.read()
    name = "LICENSE-mihrab.rtf"
    assert "mihrab-license" in iss and "'\\" + name + "\"'" in iss and "licenses\\LICENSE-" not in iss, (
        "build/win32/code.iss لا يعرض " + name + " — رقعةُ الرخصة لم تُطبَّق؟ (‏build/patch_license.py)")
    rtf = os.path.join(_TREE_ROOT, name)
    assert os.path.isfile(rtf), f"لا {name} في الشجرة: {rtf}"
    with open(rtf, encoding="ascii") as f:
        assert f.read() == lic.rtf(lic.license_text(ROOT)), name + " في الشجرة ليس licensing.rtf() — كُتب من مصدرٍ آخر؟"
    print("  ↳ " + name + ": الجملةُ العربيّةُ ثمّ LICENSE، لكلّ لغات المعالج")


def _privacy_module():
    import importlib.util
    spec = importlib.util.spec_from_file_location("_patch_installer_privacy",
                                                  os.path.join(ROOT, "build", "patch_installer_privacy.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _iss_privacy_errors(iss, page, priv):
    """أسبابُ رفض شجرةٍ بعد الحقن: ‏`code.iss` نصًّا، والصفحةُ نصًّا (أو None إن غابت). يختبرها
    ‏`tests/static/test_installer_privacy.py` على اللقطة المرقَّعة والخام وصفحةٍ قديمة."""
    errs = []
    line = "InfoBeforeFile={#RepoDir}\\" + priv.RTF_NAME
    if not (priv.MARK in iss and iss.count("InfoBeforeFile") == 1 and line in iss):
        errs.append("build/win32/code.iss لا يعرض " + priv.RTF_NAME + " — رقعةُ الخصوصيّة لم تُطبَّق؟ (‏build/patch_installer_privacy.py)")
    if page is None:
        errs.append("لا " + priv.RTF_NAME + " في الشجرة")
    elif page != priv.rtf(priv.network.load()):
        errs.append(priv.RTF_NAME + " في الشجرة ليس rtf() من network.json الحاضر — كُتب قبل تعديله أو من مصدرٍ آخر؟")
    return errs


@check("الخصوصيّة: صفحةُ «معلومات» في مثبِّت ويندوز بعد الحقن = ‏rtf() من network.json، و‏code.iss يعرضها [INS-PRIV]")
def _tree_installer_privacy():
    """‏`build/patch_installer_privacy.py` يكتب الصفحةَ ويضيف `InfoBeforeFile`. هنا تُقاس الشجرةُ التي يغلّفها ISCC:
    صفحةٌ قديمةٌ أو من مصدرٍ آخر تعني أنّ المثبِّتَ يقول عن الشبكة غيرَ ما يقوله network.json."""
    iss_path = os.path.join(_TREE_ROOT, "build", "win32", "code.iss")
    why = ("MIHRAB_DIST_ROOT بلا MIHRAB_TREE_ROOT: الشجرةُ المحلّيّة ليست شجرةَ هذه الحزمة" if TREE_FOREIGN else
           f"لا شجرةَ vscode بعد الحقن ({iss_path})" if not os.path.isfile(iss_path) else None)
    if why:
        assert not TREE_REQUIRED, why + " — والشجرةُ مطلوبة (‏MIHRAB_REQUIRE_TREE=1)"
        raise _Skip(why + " — تُقاس في وظائف البناء (‏MIHRAB_REQUIRE_TREE=1 يجعل غيابَها فشلًا)")
    priv = _privacy_module()
    with open(iss_path, encoding="utf-8") as f:
        iss = f.read()
    rtf = os.path.join(_TREE_ROOT, priv.RTF_NAME)
    page = None
    if os.path.isfile(rtf):
        with open(rtf, encoding="ascii") as f:
            page = f.read()
    errs = _iss_privacy_errors(iss, page, priv)
    assert not errs, " · ".join(errs)
    print("  ↳ " + priv.RTF_NAME + ": %d اتّصالًا بما يوقفه، بعد صفحة الترخيص"
          % sum(1 for k, _ in priv.summary(priv.network.load()) if k == "item"))


@check("هوية بصريّة: أيقونةُ حزمة RPM في شجرة vscode بعد الحقن = مصدرُ محراب (بايتيًّا)")
def _linux_tree_assets():
    """‏resources/linux/rpm/code.xpm لا تُشحن في التطبيق: يضمّها gulpfile.vscode.linux.ts إلى رأس spec. فتُقاس في
    الشجرة، على كلّ منصّة، بشروط الشجرة نفسِها (أجنبيّة ⇒ تخطٍّ؛ ومطلوبةٌ في البوّابة)."""
    why = ("MIHRAB_DIST_ROOT بلا MIHRAB_TREE_ROOT: الشجرةُ المحلّيّة ليست شجرةَ هذه الحزمة" if TREE_FOREIGN else
           f"لا شجرةَ vscode بعد الحقن ({TREE_LINUX})" if not os.path.isdir(TREE_LINUX) else None)
    if why:
        assert not TREE_REQUIRED, why + " — والشجرةُ مطلوبة (‏MIHRAB_REQUIRE_TREE=1)"
        raise _Skip(why + " — تُقاس في وظائف البناء (‏MIHRAB_REQUIRE_TREE=1 يجعل غيابَها فشلًا)")
    bad = []
    for src, target in B.BRANDING_LINUX_TREE:
        with open(os.path.join(ROOT, *src.split("/")), "rb") as f:
            want = f.read()
        p = os.path.join(TREE_LINUX, *target.split("/"))
        got = open(p, "rb").read() if os.path.isfile(p) else None
        if got != want:
            bad.append(target + (" غائب" if got is None else " ≠ مصدره"))
    assert not bad, ("في resources/linux بعد الحقن: " + " · ".join(bad)
                     + " — أيقونةُ VSCodium في حزمة RPM؟ تحقّق من سطر code.xpm في build/patch_bundle_extensions.py")
    print(f"  ↳ {len(B.BRANDING_LINUX_TREE)} أصلًا في resources/linux = مصدر محراب")


@check("هوية بصريّة: بلاطةُ قائمة ابدأ المشحونة (‏<nameShort>.VisualElementsManifest.xml) = بلاطةُ محراب", win_only=True)
def _start_tile():
    import xml.dom.minidom
    with open(os.path.join(APP, "product.json"), encoding="utf-8") as f:
        short = json.load(f)["nameShort"]
    shipped = os.path.join(DIST, short + ".VisualElementsManifest.xml")
    assert os.path.isfile(shipped), f"لا {os.path.basename(shipped)} في الحزمة: {shipped}"
    src = next(s_ for s_, t in B.BRANDING_WIN32_TREE if t == "VisualElementsManifest.xml")

    def attrs(path):
        with open(path, "rb") as f:
            return dict(xml.dom.minidom.parseString(f.read()).getElementsByTagName("VisualElements")[0].attributes.items())
    want, got = attrs(os.path.join(ROOT, *src.split("/"))), attrs(shipped)
    # مسارا البلاطتين: ‏gulpfile يصيّر ‎@@VERSIONFOLDER@@‎ (فارغًا أو مجلّدَ الإصدار) — يُقارن ما بعده.
    # ‏util.getVersionedResourcesFolder: أوّلُ عشر خاناتٍ من الإيداع، أو فارغ — ثمّ ‎`\`‎ يضيفه gulpfile.
    import re
    for k in ("Square150x150Logo", "Square70x70Logo"):
        tail = want.pop(k).replace("@@VERSIONFOLDER@@", "")
        g = got.pop(k, "")
        assert re.fullmatch(r"(?:[0-9a-f]{10}\\)?" + re.escape(tail), g), \
            f"{k} المشحون {g!r} ليس ‎[<إيداعٌ من 10 خانات>\\]{tail}‎ (لم يُصيَّر، أو صُيِّر بلا فاصل؟)"
    diff = {k: (got.get(k), want.get(k)) for k in sorted(want.keys() | got.keys()) if got.get(k) != want.get(k)}
    assert not diff, f"البلاطةُ المشحونة تفترق عن بلاطة محراب ({{مفتاح: (المشحون، المتوقَّع)}}): {diff} — رجعت بلاطةُ VSCodium؟"
    print(f"  ↳ {os.path.basename(shipped)}: «{got.get('ShortDisplayName')}» على {got.get('BackgroundColor')}")


# **الحكمُ يُستدعى ولا يُستنسَخ.** عتبتان مكتوبتان في مكانين تفترقان عند أوّل تعديل
# فتصير إحداهما تكذب على الأخرى — وهو صنفُ العطب نفسِه الذي أوجب هذا المِجَسّ. فنستدعي
# ‏`verify` من المرقِّع: بوّابةُ البناء وبوّابةُ الاختبار دالّةٌ واحدةٌ لا نسختان.
sys.path.insert(0, os.path.join(ROOT, "build"))
import patch_extension_nls as _NLS  # noqa: E402
import mihrab_brand as _BRAND  # noqa: E402


@check("بوّابةُ بيانات الامتدادات على المشحون (تعريبٌ في الملفّ المقروء + لا تسرّبَ هويّة)")
def _ext_nls_gate():
    if not os.path.isdir(os.path.join(APP, "extensions")):
        return
    # العطبُ الذي أوجب هذا: كان 0/1602 والسطرُ يقول 100% — لأنّ الحقن ذهب إلى
    # ‏contents.package في حزمةِ لغةٍ **غيرِ مسجَّلة**، وإلى package.nls.ar.json الذي لا
    # يُستشار بلا لغةٍ محلولة (‏extensionsScannerService.ts:928). حكمٌ على المخرَج لا النيّة.
    assert _NLS.verify(APP) == 0, "بوّابةُ تعريب بيانات الامتدادات ردّت المخرَج (التفصيل أعلاه)"


@check("نسختا المتصفّح تحملان الترجمةَ داخل حزمتهما: قائمةُ الإضافات المدمجة فيها كما على القرص [T916]")
def _ext_nls_embedded():
    trees = [t for t in (_web_dir(), _static_dir()) if t]
    if not trees:
        raise _Skip("لا شجرةَ ويبٍ في هذا البناء")
    for tree in trees:
        want = list(_NLS.STATIC_BUNDLES if tree == _static_dir() else _NLS.SERVER_BUNDLES)
        assert _NLS.web_bundles(tree) == want, f"حزمُ المتصفّح في {os.path.basename(tree)}: {_NLS.web_bundles(tree)} لا {want} — تغيّر اسمُها في المنبع؟"
        bad = _NLS.embedded_errors(tree)
        assert not bad, f"{os.path.basename(tree)}: " + "؛ ".join(bad)


# فرزُ لوحة الأوامر كما يكتبه المصغِّر: موضعاه في دالّةٍ واحدةٍ تبدأ بدرجة البحث التقريبيّ، فلا يشهد له فرزٌ عربيٌّ في مكانٍ آخر.
_PALETTE_SORT = re.compile(
    r"\.tfIdfScore===([\w$]+)\.tfIdfScore\?([\w$]+)\.label\.localeCompare\(\1\.label,[\"'`]ar[\"'`]\)"
    r".{0,900}?\?-1:\2\.label\.localeCompare\(\1\.label,[\"'`]ar[\"'`]\)", re.S)


@check("لوحةُ الأوامر: ترتيبُها بالعربيّة لا بلغة الجهاز، في سطح المكتب والمتصفّح [T916]")
def _palette_sort_arabic():
    bundles = [JS] + [os.path.join(t, rel) for t in (_web_dir(), _static_dir()) if t for rel in _NLS.web_bundles(t)]
    for path in bundles:
        n = len(_PALETTE_SORT.findall(_readtext(path)))
        assert n == 1, f"فرزُ لوحة الأوامر بالعربيّة في {os.path.basename(path)} ×{n} لا ×1: الأسماءُ اللاتينيّة أوّلًا على جهازٍ إنجليزيّ اللغة"


@check("الهويّة: لا اسمَ توزيعةٍ أمٍّ ولا «الدردشة» (المصطلحُ «المحادثة» [T52]) في أيّ سطحٍ مُصيَّرٍ مشحون (لا المقروءِ وحدَه)")
def _no_upstream_brand():
    """كان هذا المِجَسُّ يقرأ `out/nls.messages.json` وحدَه — ملفًّا واحدًا من ‎279‎.

    والباقي ليس زينة: ‏91 ملفَّ `package.nls.ar.json` و95 ملفَّ i18n كُتبت **تحصينًا**
    لو سُجِّلت حزمةُ لغةٍ يومًا. فكان الحرسُ يحمي المسارَ الحيَّ اليومَ ويترك الخامدَ الذي
    يُحييه إعدادٌ واحد (`nls.language`). مسحٌ واحدٌ يغطّي الجميع، من الوحدة نفسِها التي
    تُطبِّع — فلا تتباعد قاعدةُ الكتابة عن قاعدة الفحص.
    """
    # `residue` لا `in`: الاسمُ داخل شَولتين مائلتين أمرٌ يُنسَخ ويُنفَّذ، واستبدالُه يُملي
    # على المستخدم أمرًا لا وجودَ له. الوحدةُ تصونه بحقّ، فحرسٌ يرفضه رفضًا مطلقًا يجعل
    # تلك الصيانةَ شيفرةً لا سبيلَ إلى تفعيلها.
    # و«VS Code» لا يُفحَص هنا: بعضُه إشارةٌ صادقةٌ إلى طرفٍ ثالث (سوقٌ، قناةُ Insiders،
    # نسبةُ سمةٍ إلى صانعها) واستبدالُه كذبٌ لا تعريب. القائمةُ المصانةُ مُعلَنةٌ ومُختبَرةٌ
    # في build/mihrab_brand.py و tests/brand/check_brand.py — دَينٌ مرئيٌّ لا صمت.
    bad, scan = _BRAND.scan_shipped(APP)
    assert not bad, "اسمُ التوزيعة الأمّ أو «الدردشة» يظهر لمستخدم محراب: " + " | ".join(bad[:5])
    # ومسحٌ لم يجد شيئًا ليس مسحًا نظيفًا: يُشترَط شاهدٌ من كلّ صنف.
    for kind in ("nls.messages", "package.nls.json", "package.nls.ar.json", "i18n"):
        assert scan.get(kind), f"مسحُ الهويّة بلا سطحٍ من صنف «{kind}» — تخطيطٌ تغيّر فعمِيَ المِجَسّ"


# الحزمة تُسطّح أصول media/ إلى out/media/<basename> (لا تُمرِّر بنية src)، **وتُحسِّنها بـsvgo**:
# تُجرَّد التعليقات والـ id وviewBox ويُختصر المسار ⇒ لا مطابقة بايتيّة ولا مِجَسّ id يصمد.
# لكنّ svgo يُبقي ألوان stroke وبيانات المسار ⇒ نتحقّق بتوقيع لونيّ مشتقّ من المصدر.
OUT_MEDIA = os.path.join(APP, "out", "media")


def _readtext(path):
    with open(path, encoding="utf-8", errors="replace") as f:
        return f.read()


def _stroke_colors(svg_text):
    import re
    return {c.lower() for c in re.findall(r'stroke="(#[0-9A-Fa-f]{6})"', svg_text)}


@check("هوية بصريّة: أصول SVG للأسطح (رأس التطبيق + خلفية المحرّر) في الحزمة = شعار محراب")
def _surface_svgs():
    matched, pending = [], []
    for src, dest in B.BRANDING_SVG_ASSETS:
        sp = os.path.join(ROOT, *src.split("/"))
        tp = os.path.join(OUT_MEDIA, os.path.basename(dest))
        assert os.path.isfile(sp), f"لا أصل مصدر: {src}"
        colors = _stroke_colors(_readtext(sp))  # ألوان القوس في مصدر محراب (تُشتَقّ، لا تُكتب حرفيًّا)
        assert colors, f"لا لون stroke في مصدر {src} (بنية SVG غير متوقَّعة؟)"
        if not os.path.isfile(tp):
            pending.append(os.path.basename(dest))
            continue
        shipped = _stroke_colors(_readtext(tp))
        # كلّ لون قوس محرابيّ حاضر في المخرَج المُحسَّن ⇒ شُحن شعار محراب (لا أصل VSCodium الأصليّ
        # ذو التدرّج الأزرق/الرماديّ #B2B2B2 — ألواننا الفيروزيّة غائبة عنه قطعًا).
        (matched if colors <= shipped else pending).append(os.path.basename(dest))
    if matched and pending:
        raise AssertionError(f"شحن جزئيّ لأسطح الهوية: طابق {matched}، وتخلّف {pending} (انحدار؟)")
    if not matched:
        # لا سطح مشحون بعد ⇒ بناء أقدم من v17 (الأسطح تُدخَل بإعادة البناء). L0 يضمن الربط ساكنًا.
        print("  ⏭️  أسطح SVG (رأس/خلفية) غير مشحونة بعد — يحتاج إعادة بناء v17 (الربط مضمون بـL0).")


# حزمة مساحة sessions التجريبيّة: شعار الحوض (VSCODE_LOGO_PATH) يُبنَى فيها كسلسلة مسار.
# ‏مسارُ حزمة نافذة الوكلاء **مرّةً واحدة**: يقرؤه شعارُ الحوض هنا وورقةُ الهويّة أدناه، فلا تعريفان ينجرفان.
_SESSIONS_DIR, _SESSIONS_ENTRY = ("vs", "sessions"), "sessions.desktop.main"
SESSIONS_BUNDLE = os.path.join(OUT, *_SESSIONS_DIR, _SESSIONS_ENTRY + ".js")


@check("هوية بصريّة: شعار حوض sessions في الحزمة = قوس محراب (لا VSCodium)")
def _sessions_aquarium_logo():
    if not os.path.isfile(SESSIONS_BUNDLE):
        print("  ⏭️  حزمة sessions غير مبنيّة — تخطٍّ.")
        return
    txt = _readtext(SESSIONS_BUNDLE)
    if "M14 88" in txt:  # مسار قوس محراب المطموس
        assert "M65.566" not in txt, "الحزمة تحمل مسار محراب ومسار VSCodium معًا (حقن جزئيّ؟)"
        return  # pass: شعار الحوض = محراب
    # لا مسار محراب ⇒ بناء أقدم من v18 (يُدخَل بإعادة البناء). L0 يضمن الربط ساكنًا.
    print("  ⏭️  شعار حوض sessions غير مشحون بعد — يحتاج إعادة بناء v18 (الربط مضمون بـL0).")


# مكانُ أزرار النظام في نافذة الوكلاء [T289] بعد التصغير: كلُّ نصٍّ وعددُه في sessions.desktop.main.js (الاقتباسُ أيًّا كان).
_AGENTS_CONTROLS = (
    ("جهةُ لغة النظام من getTextInfo على ماك", r"\.getTextInfo\?\.\(\)", 1),
    ("حاويةُ ماك يمينًا بعرض 74px، و78 في النافذة الثانويّة", r"\.rightContent,[^;{}]{0,60}?window-controls-container[\"'`]\)\)\.style\.width=this\.getId\(\)===[\"'`]workbench\.parts\.titlebar[\"'`]\?[\"'`]74px[\"'`]:[\"'`]78px[\"'`]", 1),
    ("حجزُ ويندوز ولينكس يسارًا من النظام", r"\.leftContent,[^;{}]{0,60}?wco-enabled[\"'`]\)\)\.style\.width=[\"'`]calc\(env\(titlebar-area-x, 0px\) \* min\(1, var\(--zoom-factor, 1\)\)\)[\"'`]", 1),
    ("حجزُ ويندوز ولينكس يمينًا من النظام", r"windowControlsContainer\.style\.width=[\"'`]calc\(\(100vw - env\(titlebar-area-width, calc\(100vw - 138px\)\) - env\(titlebar-area-x, 0px\)\) \* min\(1, var\(--zoom-factor, 1\)\)\)[\"'`]", 1),
)


def agents_controls_wrong(js):
    """ما خالف جدولَ ‏_AGENTS_CONTROLS في نصّ الحزمة. يحكم عليه L0 بعيّناتٍ (‏patch_agents_window_controls)."""
    return [f"{name}: {len(re.findall(pat, js))} لا {n}" for name, pat, n in _AGENTS_CONTROLS if len(re.findall(pat, js)) != n]


@check("نافذةُ الوكلاء: مكانُ أزرار النظام في الجهة التي يرسمها فيها [T289]")
def _agents_controls_shipped():
    assert os.path.isfile(SESSIONS_BUNDLE), "لا حزمةَ لنافذة الوكلاء (sessions.desktop.main.js) — هل غيّر المنبعُ اسمَها؟"
    wrong = agents_controls_wrong(_readtext(SESSIONS_BUNDLE))
    assert not wrong, "مكانُ أزرار النظام في نافذة الوكلاء لم يُشحن: " + " · ".join(wrong)


# لغةُ التطبيق على ماك [T313] بعد التصغير: (الشاهد، النمط، في العمليّة الرئيسة؟). والاقتباسُ أيًّا كان.
_MAC_LANGUAGE = (
    ("علامةُ ما كتبه محراب", r"[\"'`]MihrabAppliedLanguages[\"'`]", True),
    ("الاستدعاءُ عند الإقلاع بمعرّف التطبيق", r"_register\([\w$]+\([\w$.]+\.isBuilt\?[\w$.]+\.darwinBundleIdentifier:", True),
    ("الإعدادُ مفعَّلٌ افتراضًا", r"[\"'`]window\.nativeRightToLeft[\"'`]:\{type:[\"'`]boolean[\"'`],default:(?:!0|true)", False),
    ("طلبُ إعادة التشغيل", r"\.handleChange\([\w$.]+\.getValue\([\"'`]window\.nativeRightToLeft[\"'`]\)\)", False),
)


def mac_language_wrong(main_js, workbench_js):
    """ما غاب من شواهد ‏_MAC_LANGUAGE. يحكم عليه L0 بعيّناتٍ (‏patch_mac_app_language)."""
    return [name for name, pat, in_main in _MAC_LANGUAGE if not re.search(pat, main_js if in_main else workbench_js)]


@check("لغةُ التطبيق على ماك: تُكتب عند الإقلاع، ولها إعدادٌ يطلب إعادةَ التشغيل [T313]")
def _mac_language_shipped():
    wrong = mac_language_wrong(_readtext(MAIN_JS), _readtext(JS))
    assert not wrong, "لغةُ التطبيق على ماك لم تُشحن: " + " · ".join(wrong)


# ورقةُ الهويّة في نافذة الوكلاء [VA-05 · BR-07]: حزمتُها مستقلّة (‏sessions.desktop.main.css)، ويحقن استيرادَها
# ‏patch_sessions_identity.py. والشواهدُ نفسُها التي في حزمة المحرّر: أصنافُ الهويّة، وشواهدُ القواعد على أصنافٍ
# منبعيّة بحدٍّ أدنى هو عددُها في المصدر بلا تعليقات (مصغِّرٌ يُسقط أحدَ القناعين يُحمِّر).


@check("ورقة الهويّة في نافذة الوكلاء: قواعدُها في sessions.desktop.main.css [VA-05 · BR-07]")
def _sessions_identity_css():
    # ‏**الجذرُ يُختار مرّةً واحدةً بملفّ JS، والورقةُ من الجذر نفسِه**: حلُّ كلٍّ منهما وحدَه (‏_bundle_pair) كان يُرجع
    # ورقةَ ناتج التصغير السليمةَ لحزمةٍ مشحونةٍ بلا ورقة — نافذةٌ بلا أنماط والحارسُ أخضر.
    root = next((r for r in (OUT, MIN_OUT)
                 if os.path.isfile(os.path.join(r, *_SESSIONS_DIR, _SESSIONS_ENTRY + ".js"))), None)
    if root is None:
        # ‏والتخطّي لبناءٍ لم يُخرج المحرّرَ نفسَه وحدَه: حزمةُ محرّرٍ بلا حزمة الوكلاء اسمٌ غيّره المنبع (‏sessions ⇐ agents؟)،
        # وتخطّيه يترك النافذةَ بهويّة VS Code في كلّ بناءٍ كامل.
        assert not os.path.isfile(JS) and not TREE_REQUIRED, (
            f"حزمةُ المحرّر مبنيّةٌ ولا حزمةَ لنافذة الوكلاء ({_SESSIONS_ENTRY}.js) — هل غيّر المنبعُ اسمَها؟ [VA-05]")
        print("  ⏭️  لا حزمةَ مبنيّة (المحرّرُ ولا نافذةُ الوكلاء) — تخطٍّ (الربط مضمون بـL0: ‏_identity_css_wired).")
        return
    css_path = os.path.join(root, *_SESSIONS_DIR, _SESSIONS_ENTRY + ".css")
    # حزمةُ JS بلا ورقتها ليست «غيرَ مبنيّة»: هي نافذةٌ بلا أنماط، أو مسارٌ تغيّر — فشلٌ لا تخطٍّ.
    assert os.path.isfile(css_path), f"حزمةُ نافذة الوكلاء مبنيّةٌ وورقتُها مفقودة: {css_path}"
    sheet = _readtext(css_path)
    for cls in M.IDENTITY_CLASSES:
        assert cls in sheet, (
            f"صنفُ الهويّة «{cls}» غائبٌ عن ورقة نافذة الوكلاء — لم يُحقن استيرادُ ورقة الهويّة فيها [VA-05]")
    for _c, witness, what in M.IDENTITY_UPSTREAM_TARGETS:
        assert sheet.count(witness) >= _IDENTITY_SRC.count(witness), (
            f"ورقةُ نافذة الوكلاء فيها شاهدُ «{what}» {sheet.count(witness)} مرّةً، وفي {M.IDENTITY_CSS} "
            f"{_IDENTITY_SRC.count(witness)} — أسقطه المصغِّر، أو لم يُحقن استيرادُ ورقة الهويّة فيها [VA-05]")


@check("صفُّ الإعداد العربيّ في نافذة الوكلاء: لغةُ مستندها عربيّة، وقواعدُ الرقعة 083 الستّ في ورقتها [T905]")
def _sessions_settings_row():
    root = next((r for r in (OUT, MIN_OUT)
                 if os.path.isfile(os.path.join(r, *_SESSIONS_DIR, _SESSIONS_ENTRY + ".js"))), None)
    if root is None:  # غيابُ حزمة الوكلاء وحدَها يُفشله فحصُ ورقة الهويّة أعلاه.
        print("  ⏭️  لا حزمةَ لنافذة الوكلاء — تخطٍّ.")
        return
    # ‏:lang(ar) في الرقعة لا يطابق إلّا إن ضبط المُمهِّدُ ‎lang‎ من defaultLocale، ولا يذكره المنبعُ في هذا الملفّ.
    boot = os.path.join(root, *_SESSIONS_DIR, "electron-browser", "sessions.js")
    assert os.path.isfile(boot), f"لا مُمهِّدَ لنافذة الوكلاء: {boot} — هل غيّر المنبعُ مكانَه؟ [T905]"
    assert "defaultLocale" in _readtext(boot), "لغةُ مستند نافذة الوكلاء غيرُ مضبوطة في الحزمة: ‎lang=en‎ ونصُّها عربيّ [T905]"
    sheet = re.sub(r"\s*([>{:;])\s*", r"\1", _readtext(os.path.join(root, *_SESSIONS_DIR, _SESSIONS_ENTRY + ".css")))
    ind = ">.setting-indicators-container"
    for tail, decl in (("", "direction:rtl"), (">.setting-item-cat-label-container", "float:right"),
                       (" .setting-item-label", "margin-left:7px"), (ind, "font-style:normal"),
                       (ind + " .setting-indicator", "unicode-bidi:isolate"),
                       (ind + " .setting-indicator.setting-item-preview", "margin-left:4px")):
        assert re.search(re.escape(".setting-item-title:lang(ar):dir(ltr)" + tail) + r"\{[^{}]*" + decl, sheet), (
            f"رقعةُ 083 غائبةٌ عن ورقة نافذة الوكلاء المشحونة: {decl} على «{tail}» [T905]")


# ملفّاتُ ‎src/vs/sessions/browser/media/‎ التي يقرؤها CSS يشحنها البناءُ في ‎out/media/‎ بعد تصغيرٍ يُسقط ترويسةَ
# XML والمسافات، فلا تُقارَن بايتيًّا؛ تُقاس بألوان القوس كـ_surface_svgs (‏stroke للقوس الخطّيّ و‏fill للمملوء).
# وبلا تخطٍّ: L0 يضمن أنّ المنبعَ يقرؤها وأنّها تُحقَن، فغيابُها أو لونٌ غيرُ لوننا في حزمةٍ مبنيّة انحدار (أو حزمةٌ
# أقدم من الحقن: أعِد البناء). ويختبرهما L0 على حزمٍ وهميّة (‏_l2_sessions_auth_selftest).
_SESSIONS_MEDIA = "src/vs/sessions/browser/media/"


def _arch_colors(svg_text):
    import re
    return {c.lower() for c in re.findall(r'(?:stroke|fill)="(#[0-9A-Fa-f]{6})"', svg_text)}


@check("هوية بصريّة: شعارا مساحة الوكلاء وزرُّ «افتح في الوكلاء» في الحزمة (‏out/media/) = شعارُ محراب")
def _sessions_media_svgs():
    rows = [(s_, d) for s_, d in B.BRANDING_SESSIONS_ASSETS
            if d.startswith(_SESSIONS_MEDIA) and d.rsplit("/", 1)[-1].startswith("sessions-")]
    assert rows, f"لا صفَّ ‎{_SESSIONS_MEDIA}sessions-*‎ في BRANDING_SESSIONS_ASSETS — تغيّر الجدول؟"
    for src, dest in rows:
        name = dest.rsplit("/", 1)[-1]
        colors = _arch_colors(_readtext(os.path.join(ROOT, *src.split("/"))))
        assert colors, f"لا لون stroke/fill في مصدر {src} (بنية SVG غير متوقَّعة؟)"
        shipped = os.path.join(OUT_MEDIA, name)
        assert os.path.isfile(shipped), (f"لا {name} في ‎out/media/‎ — إن كانت الحزمةُ أقدمَ من هذا التغيير فأعِد البناء؛ "
                                         "وإلّا فقد كفّ CSS المنبع عن قراءته (يمسكه L0: _INJECT_CONSUMERS في tests/static/lint_checks/build/patch_bundle_extensions.py)")
        got = _arch_colors(_readtext(shipped))
        # تطابقٌ لا احتواء: التصغيرُ لا يضيف لونًا، وأصلٌ آخر من أصولنا يشمل ألوانَ المصدر (أيقونةُ التطبيق في خانة
        # الزرّ) يمرّ بالاحتواء. ويبقى L2 هنا مميِّزًا لمحراب من VSCodium؛ وأيُّ أصلٍ لنا في أيّ وجهة يضمنه L0.
        assert colors == got, (f"ألوانُ ‎out/media/{name}‎ {sorted(got)} ≠ ألوان {src} {sorted(colors)} — شعارُ "
                               "VSCodium، أو أصلٌ آخر، أو حزمةٌ أقدم من الحقن (أعِد البناء)")
    print("  ↳ " + " · ".join(d.rsplit("/", 1)[-1] for _s, d in rows) + " = ألوانُ قوس المصدر")


@check("هوية بصريّة: صفحةُ الدخول بحساب GitHub (شعارُها وأيقونةُ تبويبها) في الحزمة = مصدرُ محراب (بايتيًّا)")
def _github_auth_media():
    # تُنسخ ‎extensions/github-authentication/media/‎ بلا تحويل، فالمقارنةُ بايتيّة. والبايتاتُ لا ‏filecmp.cmp
    # (يخزّن نتيجتَه بمفتاح الحجم ووقت التعديل).
    for src, dest in B.BRANDING_AUTH_ASSETS:
        shipped = os.path.join(APP, *dest.split("/"))
        assert os.path.isfile(shipped), f"لا {dest} في الحزمة — أُسقط امتدادُ المصادقة أو مجلّدُ media؟"
        with open(os.path.join(ROOT, *src.split("/")), "rb") as f1, open(shipped, "rb") as f2:
            assert f1.read() == f2.read(), f"{dest} المشحون ≠ {src} — شعارُ VS Code، أو حزمةٌ أقدم (أعِد البناء)"
    print("  ↳ " + " · ".join(d.rsplit("/", 1)[-1] for _s, d in B.BRANDING_AUTH_ASSETS) + " = المصدر")


# ‏ورقةُ صفحة GitHub تُشحن كما هي (‏media/ بلا تصغير)، فتُقرأ نصًّا. لونا الهالة في المنبع: أزرقُ VS Code وفرعُ Insiders.
_GITHUB_AUTH_CSS = "extensions/github-authentication/media/auth.css"
# بأيّ صيغة: ‏rgba/rgb بفواصل أو مسافات، أو سداسيًّا — قاعدةٌ يضيفها المنبع بصياغةٍ أخرى لا تفوت.
_GITHUB_HALO_VSCODE = re.compile(r"rgba?\(\s*0\s*[,\s]\s*122\s*[,\s]\s*204\b|rgba?\(\s*36\s*[,\s]\s*191\s*[,\s]\s*165\b"
                   r"|#007acc(?:[0-9a-f]{2})?\b|#24bfa5(?:[0-9a-f]{2})?\b|#4daafc\b|#005fb8\b", re.I)
# لونُ روابط الصفحة من سمتَي محراب (الداكنةُ افتراضُ الصفحة ثمّ الفاتحة).
_GITHUB_LINK_THEMES = ("extensions/mihrab-themes/themes/mihrab-dark-color-theme.json",
                       "extensions/mihrab-themes/themes/mihrab-light-color-theme.json")


@check("هوية بصريّة: هالةُ الشعار في صفحة الدخول بحساب GitHub في الحزمة = تيلُ القوس، ومعها تقليلُ الحركة [BR-08]")
def _github_auth_halo_shipped():
    path = os.path.join(APP, *_GITHUB_AUTH_CSS.split("/"))
    assert os.path.isfile(path), f"لا {_GITHUB_AUTH_CSS} في الحزمة — أُسقط امتدادُ GitHub أو مجلّدُ media؟"
    css = re.sub(r"\s+", " ", _readtext(path))
    assert "/* mihrab-github-halo */" in css, "لا وسمَ المرقِّع في auth.css المشحون — لم يُرقَّع، أو حزمةٌ أقدم (أعِد البناء)"
    left = _GITHUB_HALO_VSCODE.search(css)
    assert not left, f"لونُ هالة VS Code «{left.group(0)}» باقٍ في صفحة GitHub"
    h = B.BRANDING_GITHUB_AUTH_HALO
    teal = ", ".join(str(int(h[i:i + 2], 16)) for i in (1, 3, 5))
    got = len(re.findall(r"--vscode-(?:insiders-)?filter-\d+: drop-shadow\([^;()]*rgba\(" + re.escape(teal) + r",", css))
    assert got == 8, f"متغيّراتُ الهالة بتيل القوس ‏rgba({teal}, …): {got} لا 8"
    assert re.search(r"@media \(prefers-reduced-motion: reduce\) \{ \.vscode-icon \{ animation: none;", css), (
        "لا قاعدةَ prefers-reduced-motion تُوقف حركةَ الشعار في auth.css المشحون")
    links = [json.loads(_readtext(os.path.join(ROOT, *t.split("/"))))["colors"]["textLink.foreground"]
             for t in _GITHUB_LINK_THEMES]
    got = re.findall(r"--vscode-textLink-foreground: (#[0-9A-Fa-f]{6});", css)
    assert [g.upper() for g in got] == [c.upper() for c in links], (
        f"لونُ روابط صفحة GitHub {got} ≠ روابطُ سمتَي محراب (الداكنة ثمّ الفاتحة) {links}")
    assert re.search(r"(?:^|\}) ?a \{ text-decoration: underline;", css), (
        "روابطُ صفحة GitHub بلا خطٍّ تحتها — تقع داخل جملة، واللونُ وحده لا يميّزها")
    print(f"  ↳ auth.css: الهالةُ {h} ×8 · الروابطُ {' / '.join(links)} مسطَّرة · تقليلُ الحركة")


# ‏صفحةُ GitHub تُشحن كما هي (‏media/ بلا تصغير). نصوصُها العربيّة تُقاس بحروفها، والإنجليزيّةُ المعروفةُ غائبة.
_GITHUB_AUTH_PAGE = "extensions/github-authentication/media/index.html"
_GITHUB_PAGE_AR = ("<title>تسجيلُ الدخول بحساب GitHub</title>",
                   '<h1 class="title">جارٍ فتحُ <bdi class="app-name"></bdi></h1>',
                   "ستُحوَّل إليه بعد لحظات.",
                   '<a href="#" id="fallback-link">فافتح هذا الرابط</a>',
                   "تعذّر تسجيلُ الدخول:",
                   "'سُجِّل دخولُك بنجاح.'",
                   "'يمكنك الآن إغلاقُ هذه النافذة.'")
_GITHUB_PAGE_EN = ("Launching", "You will be redirected", "If nothing happens", "open this link",
                   "An error occurred", "You have successfully signed in", "You can now close")


@check("هوية بصريّة: صفحةُ الدخول بحساب GitHub في الحزمة بالعربيّة من اليمين، ورسالةُ الخطأ الخام بلغتها [BR-08]")
def _github_auth_page_shipped():
    path = os.path.join(APP, *_GITHUB_AUTH_PAGE.split("/"))
    assert os.path.isfile(path), f"لا {_GITHUB_AUTH_PAGE} في الحزمة — أُسقط امتدادُ GitHub أو مجلّدُ media؟"
    page = _readtext(path)
    assert "<!-- mihrab-github-page -->" in page, "لا وسمَ المرقِّع في index.html المشحون — لم يُرقَّع، أو حزمةٌ أقدم (أعِد البناء)"
    assert page.count('<html lang="ar" dir="rtl">') == 1, "صفحةُ GitHub ليست ‎<html lang=\"ar\" dir=\"rtl\">‎"
    for ar in _GITHUB_PAGE_AR:
        assert page.count(ar) == 1, f"«{ar}» وقع {page.count(ar)} مرّةً لا مرّةً واحدة في صفحة GitHub المشحونة"
    left = [en for en in _GITHUB_PAGE_EN if en in page]
    assert not left, f"نصٌّ إنجليزيٌّ باقٍ في صفحة GitHub المشحونة: {left}"
    assert re.search(r'<div class="detail" dir="auto" lang="en"></div>', page), (
        "حاويةُ رسالة الخطأ الخام في صفحة GitHub بلا ‎dir=\"auto\" lang=\"en\"‎")
    print("  ↳ index.html: ‎lang=ar dir=rtl‎ · " + str(len(_GITHUB_PAGE_AR)) + " نصوصٍ عربيّة · الخطأ الخام ‎en/auto‎")


# ‏بصمةُ شعار VS Code في القالب: أوّلُ ترويسة PNG ‏150×150 المضمَّنة (‏IHDR بعرضه وارتفاعه). لا «Visual Studio Code»
# عامّةً: ‏dist/extension.js يحزم مكتباتِ MSAL معه، وما فيها ليس صفحتَنا.
_MS_LOOPBACK_VSCODE_PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAJYAAACW"
_MS_LOOPBACK_BUNDLE = "extensions/microsoft-authentication/dist/extension.js"
# نصُّ القالب واتّجاهُه: العربيّةُ بحروفها (بعد فكّ التهريب)، والإنجليزيّةُ ومواضعُ اليسار في رأسه غائبة.
_MS_LOOPBACK_AR = ('<html lang="ar" dir="rtl">', "<title>تسجيلُ الدخول بحساب Microsoft</title>",
                   "سُجِّل دخولُك، ويمكنك إغلاقُ هذه الصفحة الآن.", "تعذّر تسجيلُ الدخول:",
                   '<div class="error-text" dir="auto" lang="en"></div>',
                   "background-position: right center;", "padding-right: 36px;", "letter-spacing: normal;")
_MS_LOOPBACK_EN = ("Microsoft Account - Sign In", "You are signed in now", "An error occurred while signing in",
                   "background-position: left center;", "padding-left: 36px;", "letter-spacing: -0.04rem;")


@check("هوية بصريّة: صفحةُ الدخول بحساب Microsoft في الحزمة = قوسُ محراب واسمُه وموقعُه، لا شعارُ VS Code [BR-08]")
def _ms_loopback_shipped():
    # القالبُ يُحزَم في ‎dist/extension.js‎ (‏esbuild)، فيُقاس ما خرج: المرقِّعُ قد يعمل والحزمةُ أقدمُ منه.
    js_path = os.path.join(APP, *_MS_LOOPBACK_BUNDLE.split("/"))
    assert os.path.isfile(js_path), f"لا {_MS_LOOPBACK_BUNDLE} في الحزمة — أُسقط امتدادُ Microsoft أو تغيّر مخرَجُه"
    # ‏esbuild امتدادات المنبع بلا `charset`، فيكتب غيرَ ASCII ‎\uXXXX‎ (قِيس في حزمةٍ مبنيّة: العربيّةُ في
    # امتداداتٍ أخرى كلُّها مهرَّبة). فيُفكّ التهريبُ قبل البحث عن اسم المنتج؛ والقالبُ نفسُه يبقى حرفيًّا.
    js = re.sub(r"\\u([0-9a-fA-F]{4})", lambda m: chr(int(m.group(1), 16)), _readtext(js_path))
    logo = os.path.join(ROOT, *B.BRANDING_MS_LOOPBACK_LOGO.split("/"))
    with open(logo, "rb") as f:
        uri = "data:image/svg+xml;base64," + base64.b64encode(f.read()).decode("ascii")
    urls = _urls_mod()
    site, name, loc = urls.get("site"), urls.product()["nameLong"], urls.product()["defaultLocale"]
    assert "mihrab-ms-loopback" in js, "لا وسمَ المرقِّع في القالب المحزوم — لم يُرقَّع، أو حزمةٌ أقدم (أعِد البناء)"
    assert _MS_LOOPBACK_VSCODE_PNG not in js, "شعارُ VS Code (‏PNG المضمَّن) باقٍ في صفحة دخول Microsoft"
    assert js.count(uri) == 1, (f"قوسُ محراب (‏{B.BRANDING_MS_LOOPBACK_LOGO} data URI) وقع {js.count(uri)} مرّةً "
                                "لا مرّةً واحدة في القالب المحزوم")
    assert f'href="{site}"' in js, f"رابطُ رأس الصفحة ليس موقعَ محراب ({site})"
    assert 'href="https://code.visualstudio.com/"' not in js, "رابطُ code.visualstudio.com باقٍ في صفحة دخول Microsoft"
    assert re.search(r'class="branding"[^>]*>\s*' + re.escape(f'<span lang="{loc}">{name}</span>') + r"\s*</a>", js), (
        f"نصُّ رابط الرأس ليس اسمَ المنتج («{name}») في ‎<span lang=\"{loc}\">‎")
    for ar in _MS_LOOPBACK_AR:
        assert js.count(ar) == 1, f"«{ar}» وقع {js.count(ar)} مرّةً لا مرّةً واحدة في صفحة Microsoft المحزومة"
    left = [en for en in _MS_LOOPBACK_EN if en in js]
    assert not left, f"نصٌّ إنجليزيٌّ أو اتّجاهٌ من اليسار باقٍ في صفحة Microsoft المحزومة: {left}"
    print(f"  ↳ {_MS_LOOPBACK_BUNDLE.rsplit('/', 1)[-1]}: القوس · «{name}» · {site} · ‎lang=ar dir=rtl‎")


# اسمُ VS Code مكتوبًا في الإنجليزيّة: بأيّ حالةٍ للأحرف (‏«/vscode-pet»)، وباسمه الكامل. أمّا ما يُدرج الاسمَ وقتَ
# التشغيل (‏`"Open in {0}"` مع nameShort) فلا يُرى في النصّ: مؤجَّلٌ معلَن [BR-09].
_VSCODE_NAMED = re.compile(r"(?i)\bVS ?Code\b|Visual Studio Code")


@check("نصوصُ نافذة الوكلاء التي تعني المحرّر في الحزمة = «المحرّر» بالمصدر، لا «محراب» ولا إنجليزيّة [BR-09]")
def _agents_editor_texts_shipped():
    # تُقاس المصفوفةُ المخبوزة لا الملفُّ التكميليّ: مفتاحُ حزمة اللغة يفوز على نصّه، وارتدادُ المفتاح يعبر الوحدات.
    out = os.path.join(APP, "out")
    keys = json.loads(_readtext(os.path.join(out, "nls.keys.json")))
    msgs = json.loads(_readtext(os.path.join(out, "nls.messages.json")))
    assert sum(len(ks) for _m, ks in keys) == len(msgs), "nls.keys.json لا يصف nls.messages.json — لا يُقاس بخريطةٍ لا تطابق"
    # الإنجليزيّةُ الأصليّة: يحفظها الخَبزُ بجوار المخبوزة قبل أن يكتب فوقها.
    en_path = os.path.join(out, "nls.messages.en.json")
    assert os.path.isfile(en_path), "لا out/nls.messages.en.json — لم يجرِ الخَبزُ، أو تغيّر ما يحفظه"
    en = json.loads(_readtext(en_path))
    assert len(en) == len(msgs), f"nls.messages.en.json فيه {len(en)} رسالةً والمخبوزةُ {len(msgs)}"
    want = {(mod, key): ar for mod, key, _en, ar in B.BRANDING_AGENTS_EDITOR_TEXTS}
    product = {(m, k) for m, k, _en in B.BRANDING_AGENTS_PRODUCT_TEXTS}
    got, unknown, i = {}, [], 0
    for mod, ks in keys:
        for key in ks:
            if (mod, key) in want:
                got[(mod, key)] = msgs[i]
            elif mod.startswith("vs/sessions/") and _VSCODE_NAMED.search(en[i]) and (mod, key) not in product:
                unknown.append(f"{mod.rsplit('/', 1)[-1]} ‏{key}: «{en[i][:60]}» ← «{msgs[i][:60]}»")
            i += 1
    # اكتمالٌ لا جدولٌ فقط: نصٌّ جديدٌ من المنبع يسمّي «VS Code» في النافذة يُقرَّر قبل أن يُشحن.
    assert not unknown, ("نصوصٌ في نافذة الوكلاء تسمّي «VS Code» ولم يُقرَّر أتعني المحرّرَ أم المنتج — أضِفها إلى "
                         "BRANDING_AGENTS_EDITOR_TEXTS (وعربيّتَها) أو BRANDING_AGENTS_PRODUCT_TEXTS [BR-09]:\n    "
                         + "\n    ".join(unknown))
    # صفوفُ نافذة الوكلاء مطلوبةٌ كلُّها؛ وصفّا الصوت (‏vs/workbench) يُقاسان إن شُحنت وحدتاهما.
    missing = [k for (m, k) in want if m.startswith("vs/sessions/") and (m, k) not in got]
    assert not missing, f"مفاتيحُ نافذة الوكلاء غائبةٌ من nls.keys.json المشحون: {missing} — تغيّرت وحداتُها فلا يُقاس النصّ"
    bad = [f"{m.rsplit('/', 1)[-1]} ‏{k}: «{v}» لا «{want[(m, k)]}»" for (m, k), v in got.items() if v != want[(m, k)]]
    assert not bad, "نصوصُ نافذة الوكلاء في الحزمة لا تقول «المحرّر»:\n    " + "\n    ".join(bad)
    print(f"  ↳ nls.messages.json: {len(got)}/{len(want)} نصًّا «المحرّر» (‏{len(want) - len(got)} من وحداتٍ لم تُشحن)")


# جملةٌ إنجليزيّةٌ باقية: كلمتان لاتينيّتان صغيرتان متتاليتان (‏«This is taking»). أسماءُ الإعدادات والمفاتيح
# (‏chat.agent.collapseCompletedResponses) والمصطلحاتُ المفردة (‏Tab، MCP) و«(VS Code)» لا تطابقه.
_PROGRESS_ENGLISH = re.compile(r"(?<![\w.])[a-z]{2,}\s+[a-z]{2,}(?![\w.])")


@check("نصوصُ نافذة الوكلاء التي تعني المنتج في الحزمة عربيّةٌ كلُّها، وأسماءُ الأزرار فيها كما تُعرض [BR-09]")
def _agents_product_texts_shipped():
    out = os.path.join(APP, "out")
    keys = json.loads(_readtext(os.path.join(out, "nls.keys.json")))
    msgs = json.loads(_readtext(os.path.join(out, "nls.messages.json")))
    flat = [(m, k) for m, ks in keys for k in ks]
    assert len(flat) == len(msgs), "nls.keys.json لا يصف nls.messages.json — لا يُقاس بخريطةٍ لا تطابق"
    got = dict(zip(flat, msgs))
    rows = {k: got.get((m, k)) for m, k, _en in B.BRANDING_AGENTS_PRODUCT_TEXTS}
    errs = [f"‏{k}: غائبٌ من nls.keys.json المشحون — تغيّرت وحدتُه فلا يُقاس" for k, v in rows.items() if v is None]
    for k, v in rows.items():
        # أسماءُ الأزرار بين «» قد تكون إنجليزيّة كما تُعرض: لا تُعدّ جملةً باقية.
        if v is not None and (not re.search(r"[؀-ۿ]", re.sub(r"محراب", "", v) if len(v) > 5 else v)
                              or _PROGRESS_ENGLISH.search(re.sub(r"«[^»]*»", "", v))):
            errs.append(f"‏{k}: إنجليزيّةٌ باقية «{v[:70]}»")
    for help_key, mod, key, _en in B.BRANDING_AGENTS_HELP_LABELS:
        label = got.get((mod, key))
        if label is None:
            errs.append(f"‏{key}: اسمٌ يذكره {help_key} غائبٌ من الحزمة")
        elif f"«{label}»" not in (rows.get(help_key) or ""):
            errs.append(f"‏{help_key}: لا يذكر «{label}» كما يُعرض (‏{key})")
    # والعكس: اسمٌ بين «» لا صفَّ له في الجدول لا يحرسه شيءٌ إن تغيّر على الشاشة.
    for help_key in sorted({h for h, _m, _k, _en in B.BRANDING_AGENTS_HELP_LABELS}):
        shown = {got.get((m, k)) for h, m, k, _en in B.BRANDING_AGENTS_HELP_LABELS if h == help_key}
        extra = sorted(set(re.findall(r"«([^»]*)»", rows.get(help_key) or "")) - shown)
        if extra:
            errs.append(f"‏{help_key}: يذكر {extra} ولا صفَّ له في BRANDING_AGENTS_HELP_LABELS")
    assert not errs, "نصوصُ نافذة الوكلاء التي تعني المنتج [BR-09]:\n    " + "\n    ".join(errs)
    print(f"  ↳ nls.messages.json: {len(rows)} نصًّا يسمّي محرابًا عربيّةً، و{len(B.BRANDING_AGENTS_HELP_LABELS)} اسمَ زرٍّ كما يُعرض")


# علامةُ VS Code منسوبةً إلى محراب: «the محراب mark» (تطبيعُ الاسم على الإنجليزيّة) أو «شعار محراب» في ترجمةٍ تنسى «(VS Code)».
_PROGRESS_FALSE_MARK = re.compile(r"محراب (?:mark|icon|logo)|(?:شعار|علامة|أيقونة|رمز|شارة)\S*\s+محراب")


def _progress_text_errors(label, text):
    """ما يجعل نصَّ مؤشّر «يعمل…» غيرَ مقبول [NLS-02]: إنجليزيٌّ باقٍ، أو علامةُ المنبع منسوبةٌ إلى محراب."""
    errs = []
    if not re.search(r"[؀-ۿ]", text) or _PROGRESS_ENGLISH.search(text):
        errs.append(f"{label}: إنجليزيّةٌ باقية «{text[:70]}»")
    if _PROGRESS_FALSE_MARK.search(text):
        errs.append(f"{label}: علامةُ VS Code منسوبةٌ إلى محراب «{_PROGRESS_FALSE_MARK.search(text).group(0)}»")
    return errs


@check("وصفُ إعداد القياس يقول إنّ محرابًا لا يرسل بيانات قياس، ولا رابطَ إلى صفحة القياس في Microsoft [T933]")
def _telemetry_text_shipped():
    out = os.path.join(APP, "out")
    keys = json.loads(_readtext(os.path.join(out, "nls.keys.json")))
    msgs = json.loads(_readtext(os.path.join(out, "nls.messages.json")))
    flat = [(m, k) for m, ks in keys for k in ks]
    assert len(flat) == len(msgs), "nls.keys.json لا يصف nls.messages.json — لا يُقاس بخريطةٍ لا تطابق"
    got = dict(zip(flat, msgs))
    mod = "vs/platform/telemetry/common/telemetryService"
    for key, part in (("telemetry.noneCollected", "لا يرسل {0} بيانات قياس"),
                      ("telemetry.privacyStatement", "[سياسة الخصوصية]({0})")):
        text = got.get((mod, key))
        assert text is not None, f"‏{key} غائبٌ من الحزمة — لم تُطبَّق الرقعةُ 072"
        assert part in text, f"‏{key} في الحزمة بلا «{part}»: «{text[:80]}»"
    assert "aka.ms/vscode-telemetry" not in _readtext(JS), "رابطُ صفحة القياس في Microsoft باقٍ في الحزمة"


@check("مؤشّرُ «يعمل…» وإعداداتُه في الحزمة عربيّةٌ صادقة: لا إنجليزيّة، ولا «محراب mark»، والافتراضُ باسمه [NLS-02]")
def _progress_texts_shipped():
    out = os.path.join(APP, "out")
    keys = json.loads(_readtext(os.path.join(out, "nls.keys.json")))
    msgs = json.loads(_readtext(os.path.join(out, "nls.messages.json")))
    assert sum(len(ks) for _m, ks in keys) == len(msgs), "nls.keys.json لا يصف nls.messages.json — لا يُقاس بخريطةٍ لا تطابق"
    # الإنجليزيّةُ الأصليّة: يحفظها الخَبزُ بجوار المخبوزة قبل أن يكتب فوقها.
    en_path = os.path.join(out, "nls.messages.en.json")
    assert os.path.isfile(en_path), "لا out/nls.messages.en.json — لم يجرِ الخَبزُ، أو تغيّر ما يحفظه"
    en = json.loads(_readtext(en_path))
    assert len(en) == len(msgs), f"nls.messages.en.json فيه {len(en)} رسالةً والمخبوزةُ {len(msgs)}"
    scope = [(m, re.compile(p)) for m, p in B.BRANDING_PROGRESS_SCOPE]
    want = {(m, k) for m, k, _en in B.BRANDING_PROGRESS_TEXTS}
    # بلوغُ ما وراء النطاق بالنصّ كاملًا: النصوصُ القصيرة في الجدول كاملة، والطويلةُ ببادئتها لا تتكرّر عمليًّا.
    heads = {h for _m, _k, h in B.BRANDING_PROGRESS_TEXTS}
    got, errs, reach, i = {}, [], {}, 0
    for mod, ks in keys:
        for key in ks:
            # اكتمالٌ لا جدولٌ فقط: كلُّ مفتاحٍ في النطاق يُقاس، فنصٌّ جديدٌ من المنبع يُحمِّر حتّى يُترجَم.
            if (mod, key) in want or any(mod == m and p.match(key) for m, p in scope):
                got[(mod, key)] = msgs[i]
                errs += _progress_text_errors(f"{mod.rsplit('/', 1)[-1]} ‏{key}", msgs[i])
            elif en[i] in heads:
                # الملفُّ التكميليّ عامٌّ بالنصّ: ترجمةُ نصٍّ قصيرٍ («Off») تبلغ كلَّ وحدةٍ بلا ترجمة.
                reach.setdefault(en[i], []).append(f"{mod.rsplit('/', 1)[-1]} ‏{key}")
            i += 1
    for text, where in sorted(reach.items()):
        if text not in B.BRANDING_PROGRESS_SHARED:
            errs.append(f"«{text}» تبلغ ترجمتُه {len(where)} موضعًا خارج المؤشّر ({', '.join(where[:4])}) — "
                        "أتصلح لها؟ قرِّره في BRANDING_PROGRESS_SHARED")
    missing = sorted(k for _m, k in want - set(got))
    assert not missing, f"مفاتيحُ مؤشّر «يعمل…» غائبةٌ من nls.keys.json المشحون: {missing} — تغيّرت وحداتُها فلا يُقاس النصّ"
    label = got[(_progress_module("chat.progressAnimation.drawMonochromeNoIcon.label"),
                 "chat.progressAnimation.drawMonochromeNoIcon.label")]
    if label != B.BRANDING_PROGRESS_DEFAULT_AR:
        errs.append(f"اسمُ قيمة الافتراض «{label}» لا «{B.BRANDING_PROGRESS_DEFAULT_AR}» الذي تذكره الأوصاف")
    assert not errs, "نصوصُ مؤشّر «يعمل…» في الحزمة [NLS-02]:\n    " + "\n    ".join(errs)
    shared = sum(len(w) for w in reach.values())
    print(f"  ↳ nls.messages.json: {len(got)} نصًّا لمؤشّر «يعمل…» عربيّةً، والافتراضُ «{label}»؛ "
          f"ونصوصٌ مشتركةٌ مقرَّرة تبلغ {shared} موضعًا خارجه")


def _progress_module(key):
    return next(m for m, k, _en in B.BRANDING_PROGRESS_TEXTS if k == key)


_AQUARIUM_JS = "out/vs/sessions/sessions.desktop.main.js"
_AQUARIUM_CSS = "out/vs/sessions/sessions.desktop.main.css"
# ‏`SPECIES_COLOR` بعد التصغير (قِيس: ‏`{stable:"#007ACC",insiders:"#24bfa5",exploration:"#E04F00"}`)، والقيمُ أيًّا كانت.
# الشكلُ شكلُ esbuild اليوم (مفاتيحُ التعداد كما هي): ترقيتُه قد تغيّره، فيحمرّ الفحصُ ولا يمرّ صامتًا — فيُحدَّث هذا.
_AQUARIUM_SPECIES = re.compile(r'\{stable:"([^"]*)",insiders:"([^"]*)",exploration:"([^"]*)"\}')
# ما يجوز أن يبقى في قيمة الخلفيّة بعد حذف الألوان المقروءة: دوالُّ التدرّج وكلماتُها، والأعداد، والفواصل.
_CSS_GRADIENT_WORDS = re.compile(r"(?:linear|radial)-gradient\(|\b(?:transparent|closest-side|closest-corner|farthest-side"
                                 r"|farthest-corner|circle|ellipse|at|to|left|right|top|bottom|center)\b"
                                 r"|-?\d*\.?\d+(?:%|deg|turn|px)?|[(),\s]")


def _css_unread(text):
    """ما بقي في قيم الخلفيّة بعد حذف ما يقرؤه `_css_colours` وكلماتِ التدرّج: لونٌ بصيغةٍ لا نقرؤها (‏hsl، سداسيٌّ
    قصير، اسمٌ، ‎var()‎، ‎color-mix()‎). القياسُ بالقائمة البيضاء، فما لا يُعرف لا يُعدّ غائبًا."""
    vals = " ".join(re.findall(r"background(?:-image)?:([^;}]*)", text))
    vals = re.sub(r"#[0-9a-fA-F]{6}(?:[0-9a-fA-F]{2})?(?![0-9a-fA-F])|rgba?\([^()]*\)", " ", vals)
    return _CSS_GRADIENT_WORDS.sub(" ", vals).split()


def _css_colours(text):
    """كلُّ لونٍ في نصّ CSS ثلاثيًّا (‏r, g, b): سداسيٌّ بشفافيّةٍ أو بدونها، وrgb/rgba بفواصل أو مسافات. المصغِّرُ يكتب
    التدرّجَ الخطّيّ سداسيًّا بشفافيّة (‏#24bfa50f) والشعاعيَّ rgba، فيُقاس اللونُ لا صيغتُه."""
    out = [tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
           for h in re.findall(r"#([0-9a-fA-F]{6})(?:[0-9a-fA-F]{2})?(?![0-9a-fA-F])", text)]
    out += [tuple(int(x) for x in m) for m in re.findall(r"rgba?\(\s*(\d+)\s*[,\s]\s*(\d+)\s*[,\s]\s*(\d+)", text)]
    return out


@check("هوية بصريّة: سمكُ «الحوض» في نافذة الوكلاء وماؤه في الحزمة = لونا شعار محراب، لا ألوانُ قنوات VS Code [BR-10]")
def _aquarium_shipped():
    teal, gold = B.BRANDING_AQUARIUM_TEAL.upper(), B.BRANDING_AQUARIUM_GOLD.upper()
    js_path, css_path = (os.path.join(APP, *p.split("/")) for p in (_AQUARIUM_JS, _AQUARIUM_CSS))
    assert os.path.isfile(js_path) and os.path.isfile(css_path), (
        f"لا {_AQUARIUM_JS} أو {_AQUARIUM_CSS} في الحزمة — أُسقطت نافذةُ الوكلاء أو تغيّر مخرَجُها")
    species = _AQUARIUM_SPECIES.findall(_readtext(js_path))
    assert len(species) == 1, f"‏SPECIES_COLOR المصغَّر وقع {len(species)} مرّةً لا مرّةً واحدة — تغيّر شكلُه فلا يُقاس"
    got = tuple(c.upper() for c in species[0])
    assert got == (teal, gold, teal), f"ألوانُ السمك في الحزمة {got} لا ({teal}, {gold}, {teal}) — سمكٌ بألوان قنوات VS Code"
    css = _readtext(css_path)
    rules = re.findall(r"([^{}]*agents-aquarium-water[^{}]*)\{([^{}]*)\}", css)
    bodies = [body for sel, body in rules if "@" not in sel]
    painted = [b for b in bodies if "gradient(" in b]
    assert len(painted) == 3, (f"قواعدُ الماء الملوَّنة في الحزمة {len(painted)} لا 3 (التدرّجُ والوهجان) — تغيّرت الورقةُ "
                               "فلا يُقاس الماء")
    # ‏«;» بين القواعد لا مسافة: آخرُ إعلانٍ في القاعدة بلا «;»، فلولاه لامتدّت قيمةُ الخلفيّة إلى القاعدة التالية.
    unread = _css_unread(";".join(painted))
    assert not unread, (f"في ماء الحوض لونٌ بصيغةٍ لا يقرؤها الفحص {unread[:6]} — قد يكون لونَ VS Code، فيُقرأ قبل أن "
                        "يُشحن [BR-10]")
    want = {tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in (teal, gold)}
    seen = set(_css_colours(" ".join(painted)))
    assert seen == want, (f"ألوانُ ماء الحوض في الحزمة {sorted(seen)} لا لونا الشعار {sorted(want)} — ماءٌ بألوان قنوات "
                          "VS Code")
    print(f"  ↳ الحوض: السمكُ {got} · الماءُ {len(painted)} قواعد بلونَي الشعار")


# الحزمتان اللتان فيهما منتقي الأيقونات (قِيس: المحرّر، ونافذةُ الوكلاء لشريط المشاريع).
_ICON_SELECT_BUNDLES = ("out/vs/workbench/workbench.desktop.main.js", "out/vs/sessions/sessions.desktop.main.js")
# الصنفُ من أوّله (‏`icon_select_box_id_`) إلى تعريف `matchesContiguous`: أسماءُ الخصائص والطرائق تبقى بعد التصغير.
_ICON_SELECT_START = "icon_select_box_id_"
_ICON_SELECT_END = re.compile(r"matchesContiguous\([\w$]+,[\w$]+\)\{")
# المواضعُ الثلاثة التي تعرض المعرّفَ خامًا (شكلُ esbuild اليوم: ‏`p.title=u.id`، ‏`set(i.icon.id,`، ‏`matchesContiguous(a,u.id)`).
_ICON_SELECT_RAW = re.compile(r"\.title=[\w$]+\.id\b|iconIdElement\.set\([\w$]+\.icon\.id\b"
                              r"|matchesContiguous\([\w$]+,[\w$]+\.id\)|ariaLabel=[\w$.]+\.id\b"
                              r"|setAttribute\(\"aria-label\",[\w$.]+\.id\)")
# نافذةُ ما قبل الصنف التي تقع فيها دوالُّ محراب (‏esbuild يحفظ ترتيبَ الوحدة: الدوالُّ بعد الاستيرادات، قبل الصنف).
# واسعةٌ عمدًا (قِيس: الدوالُّ ملاصقةٌ للصنف)، والحرفيّاتُ المطلوبة خاصّةٌ بنا فلا تطابق وحدةً أخرى.
_ICON_SELECT_BEFORE = 20000


def _js_str(s):
    """حرفيّةُ نصٍّ في الحزمة: خامًا أو بـ‎\\uXXXX‎ (حزمةُ النواة ASCII وحده)، بحالتَي الحروف الست عشريّة."""
    esc = "".join(c if ord(c) < 128 else f"\\\\u{ord(c):04x}" for c in s)
    return f'"(?:{re.escape(s)}|{esc})"'


@check("هوية بصريّة: قوسُ محراب في منتقيات الأيقونات اسمُه «mihrab» تلميحًا وبحثًا، وصيغُه المكرّرة لا تُعرض [BR-11]")
def _icon_select_label_shipped():
    ident, label = B.BRANDING_ICON_SELECT_ID, B.BRANDING_ICON_SELECT_LABEL
    hidden = r"new Set\(\[" + ",".join(_js_str(h) for h in B.BRANDING_ICON_SELECT_HIDDEN) + r"\]\)"
    aliases = r"\[" + ",".join(_js_str(a) for a in B.BRANDING_ICON_SELECT_ALIASES) + r"\]"
    for rel in _ICON_SELECT_BUNDLES:
        path = os.path.join(APP, *rel.split("/"))
        assert os.path.isfile(path), f"لا {rel} في الحزمة — تغيّر مخرَجُ المنتقي فلا يُقاس"
        js = _readtext(path)
        assert js.count(_ICON_SELECT_START) == 1, (
            f"صنفُ منتقي الأيقونات وقع {js.count(_ICON_SELECT_START)} مرّةً في {rel} لا مرّةً واحدة — تغيّر شكلُه فلا يُقاس")
        a = js.index(_ICON_SELECT_START)
        end = _ICON_SELECT_END.search(js, a)
        assert end, f"لا تعريفَ matchesContiguous بعد صنف المنتقي في {rel} — تغيّر شكلُه فلا يُقاس"
        box, before = js[a:end.start()], js[max(0, a - _ICON_SELECT_BEFORE):a]
        raw = _ICON_SELECT_RAW.findall(box)
        assert not raw, f"منتقي الأيقونات في {rel} يعرض المعرّفَ خامًا {raw} — «{ident}» يظهر اسمًا لقوس محراب [BR-11]"
        loops = box.count("this.options.icons")
        wrapped = len(re.findall(r"[\w$]+\(this\.options\.icons\)", box))
        assert loops == 2 and wrapped == loops, (
            f"قائمةُ المنتقي في {rel}: {loops} موضعًا لا 2، الملفوفُ منها {wrapped} — صيغُ القوس المكرّرة تُعرض [BR-11]")
        for what, pattern in (("الصيغُ المُسقَطة", hidden), ("البدائل", aliases), ("الاسم", _js_str(label))):
            n = len(re.findall(pattern, before, re.I))
            assert n >= 1, (f"{what} ({pattern}) ليست في {_ICON_SELECT_BEFORE} محرفًا قبل صنف المنتقي في {rel} — دوالُّ "
                            "محراب غائبة، أو أضاف المنبعُ بينها وبين الصنف ما يُبعدها فتُوسَّع النافذة [BR-11]")
    print(f"  ↳ منتقي الأيقونات: «{ident}» ← «{label}» في المحرّر ونافذة الوكلاء، "
          f"والصيغُ المُسقَطة {len(B.BRANDING_ICON_SELECT_HIDDEN)}")


# الحزمتان اللتان تسجّلان أسهمَ المنتقي (قِيس: المحرّر، ونافذةُ الوكلاء — وهناك يُحسب الاتّجاهُ ltr فلا يتغيّر شيء).
_ICON_RTL_BUNDLES = _ICON_SELECT_BUNDLES
# جسمُ المعالج بعد التصغير: ‏`s&&(C(s)?s.focusPrevious():s.focusNext())` — الدالّةُ والصندوقُ بأسمائهما المصغَّرة.
_ICON_RTL_SWAP = r"([\w$]+)\(([\w$]+)\)\?\2\.focus{0}\(\):\2\.focus{1}\(\)"
# دالّةُ الاتّجاه قبل صنف ‏WorkbenchIconSelectBox، والتسجيلُ بعده في الوحدة نفسِها (قِيس على مخرَج esbuild: بينهما الصنفُ وحده).
_ICON_RTL_BEFORE = 4000


@check("اتّجاه: سهما منتقي الأيقونات الأفقيّان يتبعان اتّجاهَ شبكته (‏→ للسابق في RTL) [RTL-4]")
def _icon_select_rtl_shipped():
    for rel in _ICON_RTL_BUNDLES:
        path = os.path.join(APP, *rel.split("/"))
        assert os.path.isfile(path), f"لا {rel} في الحزمة — تغيّر مخرَجُ المنتقي فلا يُقاس"
        js = _readtext(path)
        names = set()
        for cmd, first, second in (("Next", "Previous", "Next"), ("Previous", "Next", "Previous")):
            needle = f'id:"iconSelectBox.focus{cmd}"'
            assert js.count(needle) == 1, (f"تسجيلُ {needle} وقع {js.count(needle)} مرّةً في {rel} لا مرّةً واحدة — "
                                           "تغيّر شكلُه فلا يُقاس")
            a = js.index(needle)
            end = js.find("registerCommandAndKeybindingRule", a)
            body = js[a:end if end != -1 else a + 600]
            m = re.search(_ICON_RTL_SWAP.format(first, second), body)
            assert m, (f"معالجُ focus{cmd} في {rel} لا يقلب السهمَ في RTL (لا ‏`X(s)?s.focus{first}():s.focus{second}()`) — "
                       "السهمُ يقفز عكسَ الشبكة [RTL-4]")
            names.add(m.group(1))
        assert len(names) == 1, f"المعالجان في {rel} يستدعيان دالّتَين مختلفتين {sorted(names)} — ليست دالّةَ الاتّجاه نفسَها"
        name = re.escape(names.pop())
        # دالّتُنا لا سميُّها: الاسمُ المصغَّر قصيرٌ يتكرّر عبر نطاقات الحزمة، فتُبحث قبل التسجيل الأوّل في وحدته،
        # وتقرأ الاتّجاهَ **المحسوب** لا ‏`style.direction` المضمَّن.
        first = js.index('id:"iconSelectBox.focusNext"')
        before = js[max(0, first - _ICON_RTL_BEFORE):first]
        fn = re.search(r"function " + name + r"\([\w$]+\)\{return[^{}]*\.getComputedStyle\([^{}]*\)\.direction===\"rtl\"\}",
                       before)
        assert fn, (f"دالّةُ الاتّجاه في {rel} ليست في {_ICON_RTL_BEFORE} محرفًا قبل تسجيل الأسهم، أو لا تقرأ "
                    "‏`getComputedStyle(…).direction===\"rtl\"` — القلبُ لا يتبع الاتّجاه [RTL-4]")
    print("  ↳ أسهمُ المنتقي: ‏→ للسابق و← للتالي في RTL، في المحرّر ونافذة الوكلاء")


# ‏layout() في صنف المنتقي: من ‏`layout(` إلى ‏`getFocus(){`، ويُعرَف بخطأ «Insufficient width» فيه (أسماءُ الطرائق وخصائصُ
# النمط تبقى بعد التصغير). الخصائصُ المنطقيّة مرّةً لكلٍّ، ولا فيزيائيّةَ أفقيّة.
_ICON_LAYOUT_LOGICAL = ("marginInlineEnd", "paddingInlineStart", "paddingInlineEnd")
_ICON_LAYOUT_PHYSICAL = re.compile(r"\.style\.(?:margin|padding)(?:Left|Right)=")


@check("اتّجاه: تباعدُ شبكة منتقي الأيقونات منطقيّ (‏marginInlineEnd وpaddingInline*) في الحزمة [RTL-5]")
def _icon_select_layout_shipped():
    for rel in _ICON_SELECT_BUNDLES:
        path = os.path.join(APP, *rel.split("/"))
        assert os.path.isfile(path), f"لا {rel} في الحزمة — تغيّر مخرَجُ المنتقي فلا يُقاس"
        js = _readtext(path)
        classes = js.count(_ICON_SELECT_START)
        assert classes == 1, f"صنفُ منتقي الأيقونات وقع {classes} مرّةً في {rel} لا مرّةً واحدة — تغيّر شكلُه فلا يُقاس"
        a = js.index(_ICON_SELECT_START)
        w = js.find('"Insufficient width"', a)
        start = js.rfind("layout(", a, w) if w != -1 else -1
        end = js.find("getFocus(){", w) if w != -1 else -1
        assert -1 not in (w, start, end), f"لا ‏layout() بخطأ «Insufficient width» في صنف المنتقي في {rel} — تغيّر شكلُه فلا يُقاس"
        body = js[start:end]
        counts = {p: body.count(f".style.{p}=") for p in _ICON_LAYOUT_LOGICAL}
        assert all(n == 1 for n in counts.values()), (
            f"تباعدُ الشبكة في {rel}: {counts} لا مرّةً لكلٍّ — المرقِّعُ لم يبلغ الحزمة [RTL-5]")
        left = _ICON_LAYOUT_PHYSICAL.findall(body)
        assert not left, f"تباعدُ الشبكة في {rel} ما زال فيزيائيًّا {left} — الصفُّ مزاحٌ عن حافّته الأولى في RTL [RTL-5]"
    print("  ↳ تباعدُ شبكة المنتقي منطقيّ في المحرّر ونافذة الوكلاء")


@check("سمات محراب: مشحونة (داكنة + فاتحة) + الافتراضيّة معلَنة")
def _themes_shipped():
    d = os.path.join(APP, "extensions", "mihrab-themes")
    if not os.path.isdir(os.path.join(ROOT, "extensions", "mihrab-themes")):
        return  # لا إضافة سمات في هذا الفرع — تخطٍّ (لا يُفشِل)
    assert os.path.isdir(d), "إضافة سمات محراب غير مشحونة في المخرَج (extensions/mihrab-themes)"
    for fn in ("mihrab-dark-color-theme.json", "mihrab-light-color-theme.json"):
        assert os.path.isfile(os.path.join(d, "themes", fn)), f"سمة مفقودة في الحزمة: {fn}"
    pkg = json.load(open(os.path.join(d, "package.json"), encoding="utf-8"))
    assert pkg.get("contributes", {}).get("configurationDefaults", {}).get("workbench.colorTheme"), \
        "السمة الافتراضيّة غير معلَنة في حزمة المخرَج"


def _help_data_mismatch(ext_base):
    """المقارنةُ بالمحتوى لا بالبايت (البناءُ يصغّر JSON)، في المولِّد نفسِه حيث يحرسها جدولُ
    `tests/static/test_help_data.py` قبل البناء — كان هنا فلم يُرَ خطؤه إلّا بعد بناءٍ كامل."""
    lib = os.path.join(ROOT, "build", "lib")
    if lib not in sys.path:
        sys.path.insert(0, lib)
    import help_data
    return help_data.mismatch(ext_base)


@check("بياناتُ المساعدة في امتداد الترحيب المشحون: مولَّدةٌ من site/data/ [ON-03]")
def _help_data_shipped():
    # لا تُحفَظ في الامتداد، بل تُولَّد في `build.sh` (‏build/lib/help_data.py). فيُقاس **ما خرج**:
    # خطوةٌ تحزم الامتدادَ ولا تولّدها تُخرج لوحةَ مساعدةٍ فارغةً بلا خطأٍ في أيّ طبقة.
    if not os.path.isdir(os.path.join(ROOT, "extensions", "mihrab-welcome")):
        return
    why = _help_data_mismatch(os.path.join(APP, "extensions", "mihrab-welcome"))
    assert not why, f"بياناتُ المساعدة: {why} [ON-03]"


def _urls_mod():
    lib = os.path.join(ROOT, "build", "lib")
    if lib not in sys.path:
        sys.path.insert(0, lib)
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        import urls
    finally:
        sys.dont_write_bytecode = _dwb
    return urls


_TOKEN_SHAPE = re.compile(r"@@[A-Za-z_]+(?:\|[A-Za-z_]+)?@@")


@check("عناوينُ المشحون مُصيَّرة: لا رمزَ باقٍ، وعناوينُ الترحيب = urls.json [URL-03]")
def _urls_rendered_shipped():
    # ‏[URL-02] في L0 يحرس أنّ كلَّ ملفٍّ برمزٍ له موضعُ تصيير؛ وهذا يقيس **ما خرج**: دمجٌ قرأ
    # التجاوزاتِ خامًا، أو حلقةُ نسخٍ تخطّت التصيير، تُخرج `@@…@@` في رابطٍ والبناءُ أخضر.
    urls = _urls_mod()
    want = urls.load()
    targets = [os.path.join(APP, "product.json"),
               os.path.join(APP, "out", "nls.messages.json"),
               os.path.join(APP, "extensions", "language-pack-ar", "translations", "main.i18n.json")]
    welcome = os.path.join(APP, "extensions", "mihrab-welcome")
    if os.path.isdir(os.path.join(ROOT, "extensions", "mihrab-welcome")):
        data = os.path.join(welcome, "data", "urls.json")
        assert os.path.isfile(data), (
            "امتدادُ الترحيب المشحون بلا data/urls.json — يسقط `require` فيسقط الامتدادُ كلُّه [URL-03]")
        # بالمحتوى لا بالبايت: البناءُ يصغّر JSON.
        got = json.loads(_readtext(data))
        assert got == want, (
            "data/urls.json المشحون يخالف urls.json: "
            + " · ".join(sorted(k for k in set(got) | set(want) if got.get(k) != want.get(k)))
            + " [URL-03]")
        for base, _dirs, files in os.walk(welcome):
            targets += [os.path.join(base, f) for f in files if f.endswith((".js", ".json"))]
    trees = [t for t in (_web_dir(), _static_dir()) if t]
    for tree in trees:
        targets += [os.path.join(tree, *rel.split("/")) for rel in
                    ("index.html", "product.web.js", "product.json", "out/nls.messages.json",
                     "out/nls.messages.js")]
        # امتدادُ الترحيب في شجرة الويب: مدخلُه المحزوم وحده يُشحَن للمتصفّح (‏`dist/web` يُحذف
        # من شجرة سطح المكتب)، فهنا يُقاس لا هناك.
        for base, _dirs, files in os.walk(os.path.join(tree, "extensions", "mihrab-welcome")):
            targets += [os.path.join(base, f) for f in files if f.endswith((".js", ".json"))]
    # شاهدٌ موجَب **بالأسماء لا بالعدد**: عددٌ يرضيه امتدادُ الترحيب وحده، فمسارٌ يتغيّر لأحد
    # الملفّات الثلاثة يخرج من الكنس صامتًا والفحصُ أخضر.
    required = targets[:3] + ([os.path.join(welcome, "data", "urls.json")]
                              if os.path.isdir(os.path.join(ROOT, "extensions", "mihrab-welcome")) else [])
    st = _static_dir()
    if st:
        required += [os.path.join(st, "index.html"), os.path.join(st, "product.web.js")]
    bundles = [os.path.join(t, "extensions", "mihrab-welcome", "dist", "web", "extension.js")
               for t in trees] if os.path.isdir(os.path.join(ROOT, "extensions", "mihrab-welcome")) else []
    required += bundles
    missing = [os.path.relpath(p, ROOT) for p in required if not os.path.isfile(p)]
    assert not missing, "كنسُ [URL-03] لا يجد ما يجب أن يقيسه: " + " · ".join(missing)
    # ومدخلُ المتصفّح المحزوم يحمل القيمةَ فعلًا: ‏esbuild ضمّ `data/urls.json` لا تركه `require`.
    # يُقاس في شجرتَي الويب: شجرةُ سطح المكتب لا تشحن `dist/web` أصلًا (يحذفه build.sh).
    stale = [os.path.relpath(b, ROOT) for b in bundles if want["download_page"] not in _readtext(b)]
    assert not stale, (
        "مدخلُ المتصفّح المحزوم لا يحمل download_page — لم يُحزَم data/urls.json [URL-03]: "
        + " · ".join(stale))
    bad = []
    for p in targets:
        if not os.path.isfile(p):
            continue
        # شكلُ الرمز لا صيغتُه الصارمة: رمزٌ بمرشّحٍ مجهولٍ لا يمرّ على التصيير أبدًا فيُشحَن نصًّا.
        m = _TOKEN_SHAPE.search(_readtext(p))
        if m:
            bad.append(os.path.relpath(p, ROOT) + ": " + m.group(0))
    assert not bad, ("رمزُ عنوانٍ غيرُ مُصيَّر في المشحون — يصل المستخدمَ نصًّا مكانَ رابط:\n       "
                     + "\n       ".join(bad) + " [URL-03]")


@check("سمة أيقونات محراب: مشحونة (SVG + JSON) + الافتراضيّة معلَنة")
def _icons_shipped():
    if not os.path.isdir(os.path.join(ROOT, "extensions", "mihrab-icons")):
        return  # لا إضافة أيقونات في هذا الفرع — تخطٍّ
    d = os.path.join(APP, "extensions", "mihrab-icons")
    assert os.path.isdir(d), "إضافة أيقونات محراب غير مشحونة (extensions/mihrab-icons)"
    tj = os.path.join(d, "mihrab-icon-theme.json")
    assert os.path.isfile(tj), "ملفّ سمة الأيقونات مفقود في الحزمة"
    # الأصول اليدويّة + **عائلة [AR-06] المولَّدة**: `cp -r` في build.sh يجرّد `*.py`
    # (المولّد) ويُبقي الـSVG. سقوطها يعيد المستكشف إلى صفحاتٍ متطابقة بلا أن يُفشِل L0.
    for svg in ("file.svg", "folder.svg", "folder-open.svg",
                "code.svg", "data.svg", "doc.svg", "image.svg", "meta.svg"):
        assert os.path.isfile(os.path.join(d, "icons", svg)), f"أيقونة SVG مفقودة في الحزمة: {svg}"
    assert not os.path.isfile(os.path.join(d, "gen_icons.py")), \
        "مولّد الأيقونات شُحن مع المنتج (يجب أن يجرّده build.sh مع بقيّة *.py)"
    # افحص **محتوى** الـJSON المشحون لا وجوده فقط (بناء يشحن JSON بائتًا/فارغًا يمرّ وإلّا):
    td = json.load(open(tj, encoding="utf-8"))
    defs = td.get("iconDefinitions", {})
    _file = td.get("file")
    assert _file in defs, "أيقونة الملفّ العامّ مفقودة/مكسورة في سمة الأيقونات المشحونة"
    pkg = json.load(open(os.path.join(d, "package.json"), encoding="utf-8"))
    default = pkg.get("contributes", {}).get("configurationDefaults", {}).get("workbench.iconTheme")
    ids = {i.get("id") for i in pkg.get("contributes", {}).get("iconThemes", [])}
    assert default in ids, "سمة الأيقونات الافتراضيّة لا تطابق أيّ id في حزمة المخرَج"


@check("لا عنوانَ قياسٍ لمايكروسوفت في الحزمة [UNDO-01]")
def _no_ms_telemetry_endpoint_shipped():
    """‏`undo_telemetry.sh` (VSCodium) يستبدل `//*.data.microsoft.com` بـ`//0.0.0.0` في شجرة
    المصدر قبل الترجمة — **ولا شيءَ بعده يقيس أنّه فعل.** على ويندوز arm64 المتقاطع جلب
    ‏`npm_config_arch=arm64` نسخةَ `rg` لا تعمل على المضيف، فخرجت `Exec format error` داخل
    أنبوبٍ بلا `pipefail` ⇒ `undo_telemetry: 0s` والخطوةُ خضراء: صفرُ ملفٍّ مُستبدَل مقابل
    ‏472 على x64 من الشجرة نفسِها (`ea497f3`، الوظيفتان 137237604259 و137237604282).

    فيُقاس **ما شُحن** على كلّ منصّة: لا عنوانَ قياس، وشاهدُ تفعيلٍ موجبٌ أنّ الاستبدالَ
    جرى فعلًا (‏`//0.0.0.0/` حاضر) — وإلّا لكان غيابُ العنوان قد يعني فقط أنّا لم نقرأ شيئًا.
    """
    import re as _re
    bad = _re.compile(rb"//[a-z0-9.-]+\.data\.microsoft\.com")
    hits, seen, witness = [], 0, 0
    for base, dirs, files in os.walk(APP):
        for fn in files:
            if not fn.endswith((".js", ".mjs", ".cjs", ".json", ".map", ".html")):
                continue
            with open(os.path.join(base, fn), "rb") as fh:
                data = fh.read()
            seen += 1
            if bad.search(data):
                hits.append(os.path.relpath(os.path.join(base, fn), APP).replace(os.sep, "/"))
            witness += data.count(b"//0.0.0.0/")
    assert seen > 100, f"قُرئ {seen} ملفًّا فقط من {APP} — لا حزمةَ تُقاس [UNDO-01]"
    assert not hits, (
        f"{len(hits)} ملفًّا في الحزمة ما زال يحمل عنوانَ قياسِ مايكروسوفت — `undo_telemetry` "
        "لم يستبدل (هل عمل `rg` على المضيف؟):\n       " + "\n       ".join(hits[:8]))
    assert witness > 0, (
        "لا `//0.0.0.0/` في الحزمة — الاستبدالُ لم يجرِ أصلًا، وغيابُ العنوان لا يُثبت شيئًا [UNDO-01]")


@check("قشرة محراب [AR-04]: افتراضاتُ الإعداد في الحزمة = المصدر (إعفاءُ يونيكود وصل فعلًا)")
def _shell_defaults_shipped():
    """‏L0 يحرس المصدر، وهذا يحرس **ما وصل**. الفرقُ ليس نظريًّا: العطبُ الذي أبلغه
    المستخدم (مستطيلٌ أصفر حول كلّ ألف) كان إعفاءً صحيحًا في المصدر لم يبلغ الحزمة.
    وفحصُ وجودِ المجلّد وحده لا يمسك ذلك — فنقارن الافتراضات كائنًا بكائن.
    """
    src = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    # لا تخطٍّ عند الغياب: القشرةُ ليست فرعًا اختياريًّا كالسمات، وحذفُ ملفّها يجب أن
    # يُخفق لا أن يُحوِّل الحارسَ إلى لا-عمليّةٍ صامتة.
    assert os.path.isfile(src), "مصدر قشرة محراب مفقود: extensions/mihrab-shell/package.json"
    d = os.path.join(APP, "extensions", "mihrab-shell")
    assert os.path.isdir(d), "قشرة محراب غير مشحونة (extensions/mihrab-shell)"
    shipped = os.path.join(d, "package.json")
    assert os.path.isfile(shipped), "package.json القشرة مفقود في الحزمة"
    want = json.load(open(src, encoding="utf-8"))["contributes"]["configurationDefaults"]
    got = json.load(open(shipped, encoding="utf-8")).get("contributes", {}).get(
        "configurationDefaults", {})
    # التشخيصُ يشير إلى **أوّل مسارٍ مختلف** لا إلى مفاتيح المستوى الأعلى وحدها: انجرافُ
    # محرفٍ داخل مفتاحٍ لغويٍّ (`[markdown]`) كان يُنتج «مفاتيحُ ناقصة/زائدة: []» — رسالةً تقرأ كأنّ الفحصَ
    # معطوبٌ لا كأنّ الحزمةَ بائتة. (رصدَته مراجعةٌ هندسيّة بأربع طفرات.)
    if got != want:
        def _first_diff(a, b, path=""):
            for k in sorted(set(a) | set(b)):
                p = f"{path}.{k}" if path else k
                if k not in a:
                    return f"{p} (زائدٌ في الحزمة)"
                if k not in b:
                    return f"{p} (مفقودٌ من الحزمة)"
                if isinstance(a[k], dict) and isinstance(b[k], dict):
                    d = _first_diff(a[k], b[k], p)
                    if d:
                        return d
                elif a[k] != b[k]:
                    return f"{p}: المصدر={a[k]!r} الحزمة={b[k]!r}"
            return None
        raise AssertionError(
            "افتراضاتُ قشرة محراب في الحزمة تخالف المصدر — نسخةٌ بائتةٌ شُحنت. "
            f"أوّلُ فرق: {_first_diff(want, got)} [AR-04]")


def _floating_gap_px():
    """الرقمُ من المُرقِّع نفسِه لا مكتوبًا هنا: هذا المِجَسُّ يشهد أنّ **ما كتبه المرقِّعُ وصل** إلى الحزمة، لا أنّ
    الرقمَ صحيح — ‏`GAP_PX = 12` يطلبه هنا ويجده. صحّةُ الرقم يحرسها L0 (‏`FLOATING_GAP_DESIGN_PX`، مراجعةُ الاختبارات).
    ويُحمَّل بلا `__pycache__` يُكتَب في build/."""
    import importlib.util
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(
            "patch_floating_gap", os.path.join(ROOT, "build", "patch_floating_gap.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = _dwb
    return mod.GAP_PX


@check("فجوةُ البطاقات: ‎10px‎ بسمتَي محراب و‎4px‎ بغيرهما — في الشيفرة والورقة وشاشة البدء")
def _floating_gap_shipped():
    """الرقعةُ (القسم 2ب) تجعل الفجوةَ تتبع السمة، في سبعة ملفّات؛ وهذا يشهد أنّ ما يُقرأ وقتَ التشغيل وصل.

    ‏**بالمحتوى لا بالنصّ** — الأسماءُ تتغيّر كلَّ بناء، والمصغِّرُ يكتب `margin: 10px` بفراغ أو بدونه:
    - الشيفرة: دالّتا الهامش بفروعها الثلاثة — المضغوطة ‎0‎، وسمةُ محراب ‎10‎، وغيرُها ‎4‎ (المنبع) —
      تُتتبَّع أسماؤها إلى قيمها؛ وأصنافُ سمتَي الزجاج (من مانيفست الإضافة المشحونة) حاضرةٌ في الشيفرة.
    - الورقة: كتلةُ المنبع باقيةٌ على `size40`، وكتلتُنا بأصناف السمتين نفسها ‎10px‎.
    - شاشةُ البدء: تحفظ `floatingGap` وتقرؤه (‏4 لبياناتٍ قديمة).
    هذا يشهد على الوصول لا على صحّة الرقم (يحرسها L0)، ولا على السلوك عند تبديل السمة (يحرسه L3).

    ‏**يفترض أنّ المصغِّر لا يعيد تسمية الخصائص الخاصّة** (‏`floatingGap` · `disposed` · `_onDidChange` ·
    ‏`_mainContainerDimension`) — صحيحٌ اليومَ على بناءٍ حقيقيّ. إن تغيّر ذلك فالفشلُ صاخبٌ برسالةٍ تذكر النمط، لا صامت.
    """
    gap = _floating_gap_px()
    up = 4
    classes = sorted(c for _f, c in _shipped_theme_classes())
    assert len(classes) == len(M.GLASS_THEME_FILES), f"أصنافُ سمتَي الزجاج في الحزمة: {classes}"

    assert os.path.isfile(CSS), f"لا ورقةَ مجمَّعة: {CSS}"
    css = open(CSS, encoding="utf-8", errors="replace").read()

    def decls(body):
        out = {}
        for d in body.split(";"):
            if ":" in d:
                k, v = d.split(":", 1)
                out[k.strip()] = re.sub(r"\s+", "", v)
        return out
    base = re.findall(r"\.monaco-workbench\.floating-panels\s*\{([^}]*)\}", css)
    assert base, "لا كتلةَ المنبع `.monaco-workbench.floating-panels{…}` في الورقة المشحونة"
    for b in base:
        v = decls(b).get("--modern-ui-floating-card-margin")
        assert v in (None, "var(--vscode-spacing-size40)"), f"كتلةُ المنبع مُسَّت: card-margin = {v}"
    ours = re.findall(r"\.monaco-workbench\.floating-panels:is\(([^)]*)\):not\(\.modern-ui-compact\)\s*\{([^}]*)\}", css)
    assert len(ours) == 1, f"كتلةُ فجوة سمتَي محراب وُجدت {len(ours)} مرّةً لا مرّةً واحدة"
    sel, body = ours[0]
    got = sorted(x.strip().lstrip(".") for x in sel.split(","))
    assert got == classes, f"أصنافُ كتلة الفجوة {got} لا أصنافُ سمتَي الزجاج {classes}"
    d = decls(body)
    for k in ("margin", "outer-margin", "statusbar-margin"):
        assert d.get(f"--modern-ui-floating-card-{k}") == f"{gap}px", (
            f"--modern-ui-floating-card-{k} في كتلة الفجوة = {d.get(f'--modern-ui-floating-card-{k}')} لا {gap}px")

    assert os.path.isfile(JS), f"لا شيفرةَ مجمَّعة: {JS}"
    wb = open(JS, encoding="utf-8", errors="replace").read()
    branches = re.findall(r"isModernUICompact\(\)\s*\?\s*([\w$]+)\s*:\s*([\w$]+)\(\s*[\w$]+\s*\)\s*\?\s*([\w$]+)\s*:\s*([\w$]+)\s*[};]", wb)
    assert len(branches) == 2, (f"دالّتا الهامش بفروعها الثلاثة وُجدتا {len(branches)} مرّةً لا مرّتين — "
                                "لم تصل الرقعةُ أو تغيّر شكلُ التصغير")

    def _val(name):
        # الاسمُ يجب أن يُعرَّف مرّةً واحدةً في الحزمة كلِّها. والمصغِّرُ قد يعيد اسمًا قصيرًا في نطاقٍ آخر،
        # فيحمرّ هذا **كاذبًا** برسالةٍ صريحة — لا يخضرّ كاذبًا؛ وحينها يُضيَّق البحثُ إلى وحدة layoutService.
        m = re.findall(r"(?<![\w$.])" + re.escape(name) + r"\s*=\s*(\d+)\s*[,;]", wb)
        assert len(m) == 1, f"قيمةُ {name} وُجدت {len(m)} مرّة"
        return int(m[0])
    for compact, _pred, mihrab, upstream in branches:
        assert _val(compact) == 0, f"فرعُ الكثافة المضغوطة = {_val(compact)} لا 0 — الرقعةُ مسّت ما لا تمسّه"
        assert _val(mihrab) == gap, f"فرعُ سمة محراب = {_val(mihrab)} لا {gap}"
        assert _val(upstream) == up, f"فرعُ السمات الأخرى = {_val(upstream)} لا {up} — صارت الفجوةُ لكلّ السمات"
    for c in classes:
        assert f'"{c}"' in wb or f"'{c}'" in wb, f"صنفُ السمة {c} غائبٌ من الشيفرة — الشرطُ لا يطابق السمة"
    assert re.search(r"floatingGap:\s*[\w$]+\(", wb), "شاشةُ البدء لا تحفظ floatingGap في الشيفرة المشحونة"
    # إعادةُ الرسم عند تبديل السمة: كان شاهدُها L3 وحده، وهو يدويّ (مراجعةُ الاختبارات: حذفُ المستمع من الحزمة كان يمرّ هنا).
    # قِيس على بناءٍ حقيقيّ: `…isFloatingPanelsEnabled()&&queueMicrotask(()=>{this.disposed||(this.workbenchGrid.layout(…,1,1),this.layout())})`.
    relayout = re.findall(r"isFloatingPanelsEnabled\(\)\s*&&\s*queueMicrotask\(\s*\(\)\s*=>\s*\{[^{}]{0,300}?\.layout\([^()]*?,\s*1\s*,\s*1\s*\)\s*,\s*this\.layout\(\)", wb)
    assert len(relayout) == 1, f"إعادةُ رسم المنضدة عند تبديل السمة (إزاحةٌ ثمّ رسم) وُجدت {len(relayout)} مرّةً لا مرّةً واحدة"
    # داخل جسم onThemeChange وحده (لا `}` قبل الإطلاق): لا يطابق إطلاقًا في دالّةٍ مجاورة (مراجعةُ الاختبارات).
    assert re.search(r"super\.onThemeChange\([\w$]+\);[^}]{0,300}?\.floatingGap[^}]{0,300}?this\._onDidChange\.fire\(", wb), (
        "شريطُ الأنشطة لا يُبلغ الشبكةَ حين تتبدّل الفجوةُ مع السمة (‏onThemeChange → _onDidChange)")

    splash = _bundle_pair(("vs", "code", "electron-browser", "workbench", "workbench.js"))
    assert os.path.isfile(splash), f"لا شيفرةَ لشاشة البدء: {splash}"
    js = open(splash, encoding="utf-8", errors="replace").read()
    fb = re.findall(r"typeof\s+([\w$]+)\.floatingGap\s*==+\s*['\"]number['\"]\s*\?\s*\1\.floatingGap\s*:\s*(\d+)", js)
    assert len(fb) == 1 and int(fb[0][1]) == up, f"شاشةُ البدء لا تقرأ floatingGap (احتياطُها {up}): {fb}"
    hits = re.findall(r"floatingMargin:\s*([\w$]+)\s*\?\s*0\s*:\s*([\w$]+)\s*,\s*"
                      r"floatingOuterMargin:\s*\1\s*\?\s*0\s*:\s*\2\b", js)
    assert len(hits) == 1, (f"هامشُ شاشة البدء من الفجوة المحفوظة وُجد {len(hits)} مرّةً لا مرّةً واحدة — "
                            "ما زالت ترسم رقمًا مكتوبًا؟")


@check("القسم 3: بطاقةُ شريط الأنشطة بسمتَي محراب، ومتغيّراتُ القوائم وقسمُها في الورقة — في الحزمة")
def _activitybar_card_and_menus_shipped():
    """ما يُقرأ وقتَ التشغيل من رقعتَي القسم 3 وورقته وصل إلى الحزمة (بالمحتوى؛ الأسماءُ تتغيّر كلَّ بناء):
    - الشيفرة: شرطُ «مضغوطةٌ أو غيرُ محراب» في موضعَي الالتصاق، وشرطُ «الشريطُ الجانبيّ غائبٌ أو سمةُ محراب» في
      شريط الأنشطة؛ وورقةُ القوائم المولَّدة (نصٌّ في الشيفرة) بمتغيّرَيها وقيمتَي المنبع افتراضًا.
    - الورقة: قواعدُ الالتصاق مبوَّبةٌ بأصناف سمتَي الزجاج، وحالةُ البطاقة المستقلّة لها، وقسمُ القوائم في ورقة الزجاج.
    الصحّةُ يحرسها L0، والسلوكُ (الفجوةُ بين الشريطين، والقائمةُ المرسومة) يحرسه L3.
    """
    classes = sorted(c for _f, c in _shipped_theme_classes())
    assert os.path.isfile(JS), f"لا شيفرةَ مجمَّعة: {JS}"
    wb = open(JS, encoding="utf-8", errors="replace").read()
    joined = re.findall(r"isModernUICompact\(\)\s*\|\|\s*!\s*[\w$]+\(\s*[\w$]+\s*\)", wb)
    assert len(joined) >= 2, f"شرطُ الالتصاق «مضغوطةٌ أو غيرُ محراب» وُجد {len(joined)} مرّةً لا مرّتين (meetsActivityBarRail · panelMeetsRightActivityBar)"
    assert re.search(r"!\s*this\.layoutService\.isVisible\([^)]*\)\s*\|\|\s*[\w$]+\(\s*this\.layoutService\s*\)", wb), (
        "شريطُ الأنشطة لا يحجز فجوتَه مع سمة محراب (‏needsFloatingLeadingGap)")
    for needle, n in (("var(--mihrab-menu-item-height, 24px)", 2), ("blur(var(--mihrab-menu-blur, 12px))", 1)):
        got = wb.count(needle)
        assert got == n, f"ورقةُ القوائم المولَّدة: «{needle}» وُجد {got} مرّةً لا {n}"

    assert os.path.isfile(CSS), f"لا ورقةَ مجمَّعة: {CSS}"
    css = re.sub(r"\s+", " ", open(CSS, encoding="utf-8", errors="replace").read())
    sq = lambda x: re.sub(r"\s*([,()>])\s*", r"\1", x)
    css_sq = sq(css)
    mihrab = ",".join("." + c for c in classes)
    for sel in (":is(.modern-ui-compact,:not(:is(" + mihrab + "))) .part.sidebar.left",
                ":is(.nosidebar," + mihrab + ") .part.activitybar"):
        assert sq(sel) in css_sq, f"قاعدةُ البطاقة غائبةٌ من الورقة المشحونة: {sel[:80]}…"
    assert "--mihrab-menu-item-height:" in css_sq.replace(" ", "") and ".shadow-root-host" in css_sq, (
        "قسمُ القوائم من ورقة الزجاج غائبٌ عن الورقة المشحونة")
    # المضيفُ مجرّدًا: ‏:has() لا يرى القائمةَ داخل الظلّ فلا يطابق أبدًا، وكان الشرطُ أعلاه يمرّ معه (مراجعةُ الاختبارات).
    assert ".shadow-root-host:has(" not in css_sq and ".shadow-root-host:host" not in css_sq, (
        "مضيفُ الظلّ في الورقة المشحونة بشرطٍ لا يرى داخل الظلّ — يسقط زجاجُ قائمة سياق المحرّر")
    # والقاعدتان اللتان لا يبلغهما متغيّر: الحافّةُ تُخفى عن البند تحت المؤشّر في القائمتين اللتين في الصفحة، وصفوفُ
    # ‏.action-widget بزاوية بند القائمة (مراجعةُ الاختبارات: L2 لم يتحقّق من وصولهما).
    for cont in (".context-view.monaco-menu-container", ".menubar-menu-items-holder"):
        assert sq(cont + " .monaco-menu .action-item.focused:hover>.action-menu-item") in css_sq, (
            f"حافّةُ البند تحت الفأرة: قاعدةُ {cont} غائبةٌ عن الورقة المشحونة")
    assert re.search(r"focused:hover>\.action-menu-item\s*\{\s*outline\s*:\s*none\s*!\s*important", css_sq), (
        "حافّةُ البند تحت الفأرة: ‏outline:none!important غائبٌ عن الورقة المشحونة — تغلبه الحافّةُ المضمَّنة")
    # ودرجاتُ النافذة القصيرة (مراجعةُ الشيفرة): ‏‎848/804/756px‎ بهذا الترتيب.
    tiers = re.findall(r"@media ?\(max-height: ?(\d+)px\) ?\{[^{}]*\{ ?--mihrab-glass-menu-item-height: ?(\d+)px", css_sq)
    assert [(int(h), int(v)) for h, v in tiers] == [(848, 28), (804, 26), (756, 24)], (
        f"درجاتُ النافذة القصيرة في الورقة المشحونة: {tiers}")
    assert re.search(r"\.action-widget \.monaco-list \.monaco-list-row:not\(\.separator\)\s*\{\s*border-radius\s*:\s*var\(--mihrab-glass-menu-item-radius\)",
                     css_sq), "صفوفُ ‏.action-widget بلا زاوية بند القائمة في الورقة المشحونة"


def backdrop_main(mj):
    """‏[AC-05، MAC-02] فحوصُ العمليّة الرئيسة على نصّ الحزمة ‏`mj`: دالّةٌ وحدَها كي يشغّلها L0 على عيّنةٍ صحيحةٍ وعيّناتٍ معطوبة
    (‏_backdrop_l2_table) قبل أيّ بناء."""
    near = lambda needle, span=160: [mj[max(0, i - span):i + span] for i in [m.start() for m in re.finditer(re.escape(needle), mj)]]
    show = lambda needle: " ¦ ".join(near(needle)[:2]) or "لا أثر"
    # الأسماءُ يغيّرها المُصغِّرُ كلَّ بناء، فتُلتقط ويُشترط بها ما بعدها: الدالّةُ نفسُها تُستدعى، والمجموعةُ نفسُها تُسأل
    # (مراجعةُ الاختبارات: كانت التعابيرُ تشترط الوجودَ وحده فنجت عشرُ طفراتٍ دلاليّة).
    fn = re.findall(r'function ([\w$]+)\(([\w$]+)\)\{if\((?:!\(([\w$]+)\|\|([\w$]+)\)|!([\w$]+)&&!([\w$]+))\|\|[\w$]+\(\2\)\)return;let ([\w$]+)=\2\.getValue\("mihrab\.appearance\.windowBackdrop"\);'
                    r'if\(\7!=="none"\)return \7==="clear"\?"clear":(?:\4|\6)\|\|[^;]{0,40}?\.split\("\."\)\[2\]\)?>=22621\?"blur":void 0\}', mj)
    assert len(fn) == 1, ("‏mihrabWindowBackdrop في الحزمة ليست: خارجَ ويندوز وماك وبشريطٍ أصليّ لا شيء، و‏none مُصمَتة، و‏clear بطلبه، "
                          "وما سواهما ‏blur بشرط ‎22621‎ على ويندوز: " + show("mihrab.appearance.windowBackdrop"))
    pick, win_os, mac_os = fn[0][0], fn[0][2] or fn[0][4], fn[0][3] or fn[0][5]  # اسما isWindows وisMacintosh في الحزمة
    # والاسمان هما حقًّا لا بالموضع وحده: ‏sessions.ico لويندوز و‏setWindowButtonPosition لماك في شيفرة المنبع.
    assert re.search(r'(?<![\w$])' + re.escape(win_os) + r'\?[^;]{0,80}"resources/win32/sessions\.ico"', mj) and re.search(
        r'(?<![\w$!])' + re.escape(mac_os) + r'&&[^;]{0,80}\.setWindowButtonPosition\(', mj), (
        f"الشرطان ({win_os}، {mac_os}) ليسا ويندوز وماك: " + show("sessions.ico") + " ¦ " + show("setWindowButtonPosition"))
    css_fn = re.findall(r'function ([\w$]+)\([\w$]+\)\{return`:root \{ --mihrab-window-backdrop: \$\{[\w$]+\}; \} '
                        r'html, body \{ background: transparent !important; \}`\}', mj)
    assert len(css_fn) == 1, "‏mihrabBackdropCss في الحزمة لا تُعلِم بالنوع أو تُبقي الصفحةَ مُصمَتة: " + show("--mihrab-window-backdrop")
    make = re.search(r'([\w$]+)=![\w$]+\.isSessionsWindow&&\(' + re.escape(mac_os) + r'\|\|([\w$]+)\.frame===!1\)\?' + re.escape(pick) + r'\([\w$]+\):void 0;'
                     r'\1==="blur"&&' + re.escape(mac_os) + r'\?\2\.vibrancy="fullscreen-ui":\1==="blur"\?\2\.backgroundMaterial="acrylic":'
                     r'\1==="clear"&&\(\2\.transparent=!0\)', mj)
    assert make, "إنشاءُ النافذة: ليس ‏fullscreen-ui لـblur على ماك و‏acrylic على ويندوز و‏transparent لـclear، للنافذة الرئيسة بشريطٍ مخصَّص: " + show('"acrylic"')
    mode = make.group(1)
    reg = re.search(r'"code/didCreateCodeBrowserWindow"\),' + re.escape(mode) + r'\)\{let ([\w$]+)=this\._win;([\w$]+)\.add\(\1\)', mj)
    assert reg, "النافذةُ الشفّافةُ لا تُضاف إلى mihrabBackdropWindows بعد إنشائها: " + show('"code/didCreateCodeBrowserWindow"')
    win, wset = reg.group(1), reg.group(2)
    tail = mj[reg.end():reg.end() + 600]
    # متّصلةً بترتيبها [MAC-02]: حالُ الشاشة الكاملة لـ‏clear ومراقِباها داخل شرط ويندوز، والإعلامُ خارجه لكلّ نظام — وإلّا بقيت
    # صفحةُ ماك مُصمَتةً، أو غلبت الحالُ المحاكاةُ حالَ ماك (مراجعةُ الاختبارات).
    g, st = re.escape(win), r'this\.mihrabEmulatedFullScreen='
    assert re.match(r',' + re.escape(mode) + r'==="clear"&&' + re.escape(win_os) + r'&&\(' + st + r'!1,'
                    + g + r'\.on\("enter-full-screen",\(\)=>\{' + st + r'!0\}\),' + g + r'\.on\("leave-full-screen",\(\)=>\{' + st + r'!1\}\)\),'
                    + g + r'\.webContents\.on\("dom-ready",\(\)=>\{' + g + r'\.webContents\.insertCSS\(' + re.escape(css_fn[0]) + r'\(' + re.escape(mode)
                    + r'\)\)\}\);let ', tail), (
        "بعد تسجيل النافذة ليس: حالُ الشاشة الكاملة لـclear على ويندوز وحده، ثمّ --mihrab-window-backdrop بعد كلّ تحميلٍ لكلّ نظام: " + tail[:400])
    # وعلى ويندوز وماك: لونُ السمة [T845] مع كلّ تحميل (‏did-navigate: بدايةُ التنقّل تقع لنقرةٍ تُلغى أيضًا) وانهيار، ثمّ شفّافةٌ بعد جاهزيّة
    # الواجهة وإطارَي رسم ما لم يقع تحميلٌ آخر (عدٌّ يزيد مع كلّ تحميل: ‏isReady تصدق لصفحةٍ مضت).
    # ‏[T292] وعلى ماك وحده مادّةُ ‏blur تعود مع الشفافيّة، وتُنزَع قبل اللون بعد الإنشاء حالًا ومع كلّ تحميلٍ وعند الانهيار ‏[MAC-03]: تغطّيه،
    # فتومض النافذةُ زجاجًا فارغًا أو تظهر رسالةُ الانهيار فوقه.
    tail = mj[reg.end():reg.end() + 1400]
    on_mac = r'&&' + re.escape(mac_os)
    assert re.search(r';let ([\w$]+)=([\w$]+)=>\{' + g + r'\.isDestroyed\(\)\|\|' + g + r'\.setBackgroundColor\(\2\)\},'
                     r'([\w$]+)=0,([\w$]+)=\(\)=>\{\3\+\+,' + re.escape(mode) + r'==="blur"' + on_mac + r'&&!' + g + r'\.isDestroyed\(\)&&' + g
                     + r'\.setVibrancy\(null\),\1\(this\.themeMainService\.getBackgroundColor\(\)\)\};\4\(\),' + g + r'\.webContents\.on\("did-navigate",\4\),' + g
                     + r'\.webContents\.on\("render-process-gone",\4\),this\._register\(this\.onDidSignalReady\(\(\)=>\{let ([\w$]+)=\3;' + g
                     + r'\.webContents\.executeJavaScript\(' + re.escape('"new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(0))))"')
                     + r'\)\.then\(\(\)=>\{\5===\3&&\(' + re.escape(mode) + r'==="blur"' + on_mac + r'&&!' + g + r'\.isDestroyed\(\)&&' + g
                     + r'\.setVibrancy\("fullscreen-ui"\),\1\("#00000000"\)\)\},\(\)=>\{\}\)\}\)\)\}', tail), (
        "النافذةُ ليست بلون السمة حتّى تُرسم الواجهة ثمّ شفّافة، أو مادّةُ blur لا تُضاف مع الكشف أو لا تُنزَع قبل اللون: " + tail[:1100])
    # ولا يُبطل ذلك سطرٌ آخر: لونُ نافذةٍ لا يُكتب إلّا هنا وفي ‏updateBackgroundColor (و‏_view متصفّحُ المنبع المدمج).
    # العدُّ بالاسم وحده أيًّا كان ما قبله: ‏`this._win?.` و`wins()[0].` يكتبان اللونَ أيضًا (مراجعةُ الاختبارات).
    colours, views = mj.count(".setBackgroundColor("), mj.count("._view.setBackgroundColor(")
    assert colours == 3 and views == 1, (f"لونُ النافذة يُكتب في {colours - views} موضعًا لا موضعين (ومعها {views} للمتصفّح المدمج لا واحد) — "
                                         "قد يُبطل أحدُها لونَ الإقلاع أو الزجاج: " + show(".setBackgroundColor("))
    assert re.search(r'updateBackgroundColor\([\w$]+,[\w$]+\)\{for\(let ([\w$]+) of [\w$]+\(\)\)if\(\1\.id===[\w$]+\)\{'
                     + re.escape(wset) + r'\.has\(\1\)\|\|\1\.setBackgroundColor\(', mj), (
        "‏updateBackgroundColor يعيد النافذةَ الشفّافةَ مُصمَتة: " + show("updateBackgroundColor("))
    # أزرارُ النظام (‏controlsStyle: native) على الزجاج: طبقتُها شفّافةٌ عند الإنشاء وفي كلّ تحديث (‏updateWindowControls) —
    # والثابتُ قد يُدمَج حرفيًّا أو يبقى اسمًا، فيُقبل الاثنان ويُقاس الاسمُ بقيمته.
    clear = r'(?:"#[0-9A-Fa-f]{6}00"|[\w$]+)'
    # عند الإنشاء: بعد كتلة النوع وقبل ‏new BrowserWindow (لا مسافةٌ ثابتة)، وعلى خيارات النافذة نفسِها لا أيِّ كائن؛
    # بصيغة ‏a&&(b=c) أو ‏if(a)b=c.
    opts = re.escape(make.group(2))
    nbw = re.compile(r'new (?:[\w$]+\.)?BrowserWindow\(').search(mj, make.end())
    end = nbw.start() if nbw else -1
    assert end > 0, "لا ‏new BrowserWindow بعد كتلة النوع: " + show('"acrylic"')
    props = r'(?:backgroundColor|backgroundMaterial|vibrancy|transparent)(?![\w$])'
    later = re.search(r'(?<![\w$])' + opts + r'\.' + props + r'=(?!=)|delete ' + opts + r'\.' + props + r'|Object\.assign\(' + opts + r',', mj[make.end():end])
    # والمادّةُ لا تُغيَّر إلّا في موضعيها أعلاه: إضافتُها مع الكشف ونزعُها مع الغطاء ‏[T292].
    assert not later and mj.count(".setVibrancy(") == 2 and ".setBackgroundMaterial(" not in mj, "خلفيّةُ النافذة تُغيَّر بعد كتلة النوع فتُلغيها: " + (
        mj[make.end():end][:400] if later else show(".setVibrancy(") + " ¦ " + show(".setBackgroundMaterial("))
    born = re.search(r"(?<![\w$])" + re.escape(mode) + r'&&typeof ' + opts + r'\.titleBarOverlay=="object"(?:&&\(' + opts
                     + r'\.titleBarOverlay\.color=(' + clear + r')\)|\)\{?' + opts + r'\.titleBarOverlay\.color=(' + clear
                     + r')(?![\w$]))', mj[make.end():end])
    # في كلّ تحديث: على النافذة نفسِها التي تُرسَل إليها الطبقة — ‏[GP-04] بـmihrabClearOverlay (‏overlay_update).
    assert born, "أزرارُ النظام ليست شفّافةً عند الإنشاء — كتلةٌ داكنةٌ فوق الزجاج: " + mj[make.end():end][:400]
    upd = overlay_update(mj, wset, clear, win_os)
    assert upd, ("أزرارُ النظام ليست شفّافةً في كلّ تحديث (الزجاجُ، وويندوز ونافذةٌ ليست للوكلاء) — كتلةٌ مُصمَتة: "
                 + show("setTitleBarOverlay({color:"))
    assert sessions_registered(mj, upd[1]), (
        "نافذةُ الوكلاء لا تُسجَّل في مجموعة الطبقة المُصمَتة — طبقتُها تصير شفّافةً على ويندوز: " + show(".isSessionsWindow"))
    for v in (born.group(1) or born.group(2), upd[0]):
        assert v.startswith('"') or re.search(r'(?<![\w$])' + re.escape(v) + r'="#[0-9A-Fa-f]{6}00"', mj), (
            f"لونُ طبقة أزرار النظام ({v}) ليس شفّافًا في الحزمة: " + show(v))
    # ‏clear: Electron يحاكي الشاشةَ الكاملةَ لنافذةٍ بلا إطار فيقول ‏isFullScreen() ‏false — فالحالُ تُبدَأ وتُحفَظ وتُقرأ منها.
    fs = {"تُحفَظ عند طلبها": r'setFullScreen\(([\w$]+),[\w$]+\)\{typeof this\.mihrabEmulatedFullScreen=="boolean"&&\(this\.mihrabEmulatedFullScreen=\1\)',
          "تُقرأ منها": r'typeof this\.mihrabEmulatedFullScreen=="boolean"\)return this\.mihrabEmulatedFullScreen;'}
    missing = [k for k, pat in fs.items() if not re.search(pat, mj)]
    assert not missing, f"‏clear: حالُ الشاشة الكاملة لا {'، ولا '.join(missing)} — F11 يدخل ولا يخرج: " + show("mihrabEmulatedFullScreen")
    assert re.search(r'"window\.systemColorTheme",(?:' + re.escape(win_os) + r'\|\|' + re.escape(mac_os) + r')\?"auto":"default"\)', mj), (
        "افتراضُ window.systemColorTheme في العمليّة الرئيسة ليس auto على ويندوز وماك وحدهما: " + show('"window.systemColorTheme"'))


def backdrop_workbench(wb):
    """‏[AC-05، MAC-02] فحوصُ الواجهة على نصّ الحزمة ‏`wb` — يشغّلها L0 أيضًا."""
    i = wb.find('"window.systemColorTheme":{')
    seg = wb[i:wb.find("}", i)] if i >= 0 else ""
    # ‏`included: !isLinux` في التعريف نفسِه يسمّي ‏isLinux في الحزمة: فلا يُقبل هو في الافتراض، ويُشترط هو في إعادة التشغيل.
    lin = re.search(r'\bincluded:!([\w$]+)', seg)
    dflt = re.search(r'\bdefault:([\w$]+)\|\|([\w$]+)\?"auto":"default"', seg)
    assert lin and dflt and dflt.group(1) != dflt.group(2) and lin.group(1) not in dflt.groups(), (
        "افتراضُ window.systemColorTheme في الواجهة ليس auto على ويندوز وماك وحدهما — يخالف العمليّةَ الرئيسة: " + (seg or "لا تعريف"))
    # تغييرُ النوع يسأل أن يُعاد التشغيل (‏relauncher) على ويندوز وماك: في قائمة المراقَبة، ويُسأل عنه بافتراضه.
    assert re.search(r'"window\.controlsStyle","mihrab\.appearance\.windowBackdrop"', wb) and re.search(
        r'\(!' + re.escape(lin.group(1)) + r'&&this\.mihrabWindowBackdrop\.handleChange\(this\.configurationService\.getValue\("mihrab\.appearance\.windowBackdrop"\)\?\?"blur"\)', wb), (
        "تغييرُ نوع النافذة لا يسأل إعادةَ التشغيل على ويندوز وماك: " + " ¦ ".join(
            wb[max(0, m.start() - 120):m.start() + 160] for m in list(re.finditer(r"mihrab\.appearance\.windowBackdrop", wb))[:2]))


@check("[AC-05] نافذةٌ يُرى ما خلفها: الرقعةُ في العمليّة الرئيسة، والافتراضُ في الشيفرة، وكتلةُ القشرة في الورقة — في الحزمة")
def _window_backdrop_shipped():
    """ما يجعل النافذةَ شفّافةً (‏build/patch_window_backdrop.py) وصل إلى الحزمة بالمحتوى — والأسماءُ تتغيّر كلَّ بناء:
    - العمليّةُ الرئيسة (‏out/mainImpl.js): الإعدادُ يُقرأ، والنافذةُ تُنشأ ‏transparent (‏clear) أو بمادّة ‏acrylic (‏blur على ويندوز؛ و‏fullscreen-ui على ماك، تُنزَع قبل العرض ومع كلّ تحميلٍ وتعود بعد رسم الواجهة) بلونٍ
      شفّاف (وعلى ماك بلون السمة حتّى تُرسم الواجهة)، و‏updateBackgroundColor يتخطّاها فلا يعيدها مُصمَتة، والصفحةُ تُعلَم بـ‏--mihrab-window-backdrop بعد كلّ تحميل،
      وحالُ الشاشة الكاملة لـ‏clear محفوظة، وافتراضُ ‏window.systemColorTheme ‏auto على ويندوز وماك، وطبقةُ أزرار النظام
      شفّافةٌ عند الإنشاء وفي كلّ تحديث.
    - الشيفرةُ (‏workbench): افتراضُ ‏window.systemColorTheme كذلك، وتغييرُ النوع يسأل إعادةَ التشغيل (وإلّا خالفت الواجهةُ العمليّةَ الرئيسة).
    - الورقة: كتلةُ ‏@container style() بالنوعين، والقشرةُ بكثافتها، والبطاقاتُ بأرضيّتها.
    الصحّةُ والتباينُ يحرسهما L0 (‏_glass_window_backdrop)، والنافذةُ الحيّة L3."""
    main = _bundle_pair(("mainImpl.js",))
    assert os.path.isfile(main), f"لا شيفرةَ للعمليّة الرئيسة: {main}"
    mj = open(main, encoding="utf-8", errors="replace").read()
    backdrop_main(mj)
    assert os.path.isfile(JS), f"لا شيفرةَ مجمَّعة: {JS}"
    wb = open(JS, encoding="utf-8", errors="replace").read()
    backdrop_workbench(wb)
    css = open(CSS, encoding="utf-8", errors="replace").read()
    q = re.search(r"@container\s+style\(\s*--mihrab-window-backdrop:\s*clear\s*\)\s+or\s+style\(\s*--mihrab-window-backdrop:\s*blur\s*\)\s*\{", css)
    assert q, "كتلةُ النافذة الشفّافة (‏@container style) ليست في الورقة المشحونة: " + " ¦ ".join(
        css[max(0, m.start() - 80):m.start() + 200] for m in list(re.finditer(r"--mihrab-window-backdrop", css))[:2])
    tail = css[q.end():q.end() + 4000]
    assert re.search(r"--mihrab-window-shell:\s*80%", tail) and re.search(
        r"background-color:\s*color-mix\(in srgb,\s*var\(--modern-ui-shell-background\)\s+var\(--mihrab-window-shell\),\s*transparent\)", tail), (
        "القشرةُ في الكتلة المشحونة ليست بكثافتها: " + tail[:500])
    assert re.search(r"--mihrab-glass-tint:\s*max\(75%", tail), "البطاقاتُ في الكتلة المشحونة بلا أرضيّتها: " + tail[:500]


@check("القسم 4: شريطا العنوان والحالة حبّتان بسمتَي محراب — في الحزمة")
def _titlebar_card_shipped():
    """ما يُقرأ وقتَ التشغيل من رقعة القسم 4 وورقته وصل إلى الحزمة (بالمحتوى؛ الأسماءُ تتغيّر كلَّ بناء):
    - الشيفرة: الارتفاعُ ‏`2 × فجوة + 28` بشرط «واجهةٌ حديثةٌ بغير المضغوطة وسمةُ محراب» — والثابتان في الحزمة ‎10‎ و‎28‎
      (مراجعةُ الاختبارات: كانا يُلتقطان ولا يُفحصان) — يأخذه ‏minimumHeight الأكبرَ مع ارتفاع المنبع، للشريط الرئيسيّ وحده؛
      والشبكةُ تُبلَّغ مع السمة والإعدادات؛ والصنفان على الجزأين؛ وشريطُ الحالة ‏`max(28 − ارتفاعه, 0) + فجوة`.
    - الورقة: طبقةُ الحبّة كبسولةً بحوافّ البطاقات بالصنف، وجهتُها قبل أزرار النافذة وحشوةُ المحتوى من ورقة الاتّجاه،
      وحبّةُ شريط الحالة حدًّا شفّافًا بفجوةٍ سفلى، ومتغيّرُ زجاج الإشعارات على القشرة.
    الصحّةُ يحرسها L0، والمقاساتُ الحيّة يحرسها L3.
    """
    assert os.path.isfile(JS), f"لا شيفرةَ مجمَّعة: {JS}"
    wb = open(JS, encoding="utf-8", errors="replace").read()
    cond = re.findall(r"isFloatingPanelsEnabled\(\)\s*&&\s*!\s*[\w$]+\.isModernUICompact\(\)\s*&&\s*[\w$]+\(\s*[\w$]+\s*\)\s*\?\s*2\s*\*\s*([\w$.]+)\s*\+\s*([\w$.]+)\s*:\s*void 0", wb)
    assert len(cond) == 1, f"شرطُ الشريط الأطول («واجهةٌ حديثةٌ بغير المضغوطة وسمةُ محراب ? 2×فجوة+حبّة») وُجد {len(cond)} مرّةً لا مرّةً واحدة"

    def const(name):
        """قيمةُ ثابتٍ في الحزمة: رقمٌ مطويٌّ، أو تعريفُه (‏`X=10` بعد var/let/const أو فاصلة)."""
        if re.fullmatch(r"\d+", name):
            return int(name)
        m = re.findall(r"(?:\bvar|\blet|\bconst|,)\s*" + re.escape(name) + r"\s*=\s*(\d+)\s*[,;]", wb)
        return int(m[0]) if len(set(m)) == 1 else None
    gap, card = (const(x) for x in cond[0])
    assert (gap, card) == (10, 28), f"ثابتا الشريط الأطول في الحزمة: الفجوة {gap} والحبّة {card} لا 10 و28"
    assert re.search(r"Math\.max\(\s*[\w$]+\s*,\s*this\.[\w$]+\s*\?\?\s*0\s*\)", wb), (
        "‏minimumHeight لا يأخذ الأكبرَ من ارتفاع المنبع وارتفاع محراب")
    assert re.search(r"this\.[\w$]+\s*\?\s*void 0\s*:\s*[\w$]+\(\s*this\.layoutService\s*\)", wb), (
        "الشريطُ الأطول لا يستثني النوافذَ المساعدة")
    assert re.search(r"onDidColorThemeChange\(\s*([\w$]+)\s*\)\s*\)\s*,\s*this\._register\(\s*this\.configurationService\.onDidChangeConfiguration\(\s*\1\s*\)", wb), (
        "الشريطُ لا يُبلغ الشبكةَ مع السمة والإعدادات معًا (المستمعُ نفسُه على الحدثين)")
    for cls in ("mihrab-titlebar-card", "mihrab-statusbar-card"):
        assert len(re.findall(r"classList\.toggle\(\s*[\"']" + cls + r"[\"']", wb)) >= 1, f"الشيفرةُ لا تضع الصنف {cls} — الورقةُ تتعلّق به"
    assert re.search(r"Math\.max\(\s*[\w$.]+\s*-\s*[\w$]+\.HEIGHT\s*,\s*0\s*\)\s*\+\s*[\w$.]+", wb), (
        "شريطُ الحالة بلا ارتفاع حبّته وفجوتها (‏max(28 − ارتفاعه, 0) + فجوة)")

    assert os.path.isfile(CSS), f"لا ورقةَ مجمَّعة: {CSS}"
    css = re.sub(r"\s+", " ", open(CSS, encoding="utf-8", errors="replace").read())
    sq = lambda x: re.sub(r"\s*([,()>*+])\s*", r"\1", x)
    css_sq = sq(css)
    TB = r":not\(\.modern-ui-compact\) ?\.part\.titlebar\.mihrab-titlebar-card>\.titlebar-container"
    assert re.search(TB + r"::?before\{[^{}]*inset:calc\(var\(--modern-ui-floating-card-margin\)\*var\(--mihrab-titlebar-unit\)\) ?calc\(var\(--modern-ui-floating-card-outer-margin\)\*var\(--mihrab-titlebar-unit\)\)[^{}]*border-radius:999px", css_sq), (
        "طبقةُ حبّة شريط العنوان (بالصنف، بحوافّ البطاقات، كبسولةً) غائبةٌ عن الورقة المشحونة")
    assert re.search(TB + r"\{[^{}]*--mihrab-titlebar-unit: ?1[;}]", css_sq) and re.search(TB + r"\.counter-zoom\{[^{}]*--mihrab-titlebar-unit: ?var\(--zoom-factor,1\)", css_sq), (
        "وحدةُ الحبّة (‎1‎، وتكبيرُ الصفحة في «مضادّة التكبير» وحدَها) غائبةٌ عن الورقة المشحونة")
    assert re.search(r'html\[dir="?rtl"?\] \.monaco-workbench\[dir="?rtl"?\][^{}]*\.part\.titlebar\.mihrab-titlebar-card>\.titlebar-container::?before\{left:calc\(var\(--mihrab-titlebar-controls,0px\)\+var\(--modern-ui-floating-card-margin\)\*var\(--mihrab-titlebar-unit,1\)\)', css_sq), (
        "جهةُ الحبّة قبل أزرار النافذة (ورقةُ الاتّجاه، القاعدة 40) غائبةٌ عن الورقة المشحونة")
    assert re.search(r'html\[dir="?rtl"?\] \.monaco-workbench\[dir="?rtl"?\][^{}]*\.part\.titlebar\.mihrab-titlebar-card>\.titlebar-container>\.titlebar-left\{padding-right:calc\(', css_sq), (
        "حشوةُ محتوى الشريط عن طرف الحبّة (ورقةُ الاتّجاه، القاعدة 41) غائبةٌ عن الورقة المشحونة")
    assert re.search(r":not\(\.modern-ui-compact\) ?\.part\.statusbar\.mihrab-statusbar-card\{[^{}]*border-width:0 var\(--modern-ui-floating-card-outer-margin\) ?var\(--modern-ui-floating-card-margin\)[^{}]*background-clip:padding-box", css_sq), (
        "حبّةُ شريط الحالة (بالصنف، بفجوةٍ سفلى) غائبةٌ عن الورقة المشحونة")
    assert re.search(r":not\(\.modern-ui-compact\) ?\.part\.statusbar\.mihrab-statusbar-card\{[^{}]*box-shadow: ?none ?!important", css_sq), (
        "حبّةُ شريط الحالة بظلّ المنبع في الورقة المشحونة — قوسٌ خارجها عند زاويتي النافذة")
    # خارج بوّابة الزجاج (بلا ‏.modern-ui-frosted-glass): ارتفاعُها من الشيفرة يقوم بلا زجاج، وزواياها تعوّض الحدّ.
    assert re.search(r"\.monaco-workbench\.floating-panels:is\([^{}]*?\):not\(\.modern-ui-compact\) ?\.part\.statusbar\.mihrab-statusbar-card\{[^{}]*border-radius:calc\(var\(--modern-ui-floating-card-outer-margin\)\+var\(--mihrab-statusbar-r\)\) ?/", css_sq), (
        "حبّةُ شريط الحالة ليست خارج بوّابة الزجاج بزواياها الإهليلجيّة في الورقة المشحونة — بلا زجاجٍ كتلةٌ ‎38px‎")
    for part, px in (("toasts", 44), ("center", 48)):
        assert re.search(r":has\(\.part\.statusbar\.mihrab-statusbar-card\)>\.notifications-" + part + r":not\(\.top-right\)\{bottom:" + str(px) + "px", css_sq), (
            f"إزاحةُ الإشعارات ({part}) فوق حبّة شريط الحالة غائبةٌ عن الورقة المشحونة — تغطّي الحبّة")
    assert re.search(r"\.linux:not\(\.web\) ?\.part\.titlebar\.mihrab-titlebar-card>\.titlebar-container:has\(>\.titlebar-right>\.window-controls-container\.wco-enabled\)\{--mihrab-titlebar-controls: ?calc\(100vw", css_sq), (
        "حجزُ أزرار لينكس من البيئة لطبقة النظام وحدها (‏.wco-enabled) غائبٌ عن الورقة المشحونة")
    assert re.search(r"\.mac\.macos-tahoe:not\(\.web\) ?\.part\.titlebar\.mihrab-titlebar-card>\.titlebar-container:has\(\.window-controls-container\)\{--mihrab-titlebar-controls: ?78px", css_sq), (
        "حجزُ إشارات macOS 26 في حبّة الزجاج (‎78px‎) غائبٌ عن الورقة المشحونة — الحبّةُ تلاصق الزرَّ الأخضر [MAC-04]")
    # ‏[HC-01] رقعةُ ‎037‎: إطارُ المرور المنقَّط على أزرار النافذة بلون toolbar.hoverOutline (يُرسَم في التباين العالي وحده).
    assert re.search(r"\.monaco-workbench \.part\.titlebar \.window-controls-container>\.window-icon:hover ?\{[^{}]*outline: ?1px dashed var\(--vscode-toolbar-hoverOutline\) ?;[^{}]*outline-offset: ?-1px", css_sq), (
        "إطارُ المرور على أزرار النافذة (رقعةُ ‎037‎) غائبٌ عن الورقة المشحونة — في التباين العالي لا يُرى المرور")
    # وقاعدةٌ واحدةٌ في الورقة كلِّها تمسّ إطارَ الأزرار: أخرى بعدها (منبعٌ أو ورقةٌ لنا) قد تُلغيه (مراجعةُ الاختبارات).
    outl = re.findall(r"[^{}]*window-icon[^{}]*\{[^{}]*outline[^{}]*\}", css_sq)
    assert len(outl) == 1, f"{len(outl)} قاعدةً تمسّ إطارَ أزرار النافذة في الورقة المشحونة — قاعدةٌ لاحقةٌ قد تُلغي إطارَ التباين العالي"
    # ‏٧أ والقاعدة 47: الأزرارُ المرسومة حبّةٌ ‎112px‎ يُحجَز لها عرضُها والهامش، وفي المكبَّرة تبلغ أعلى الشاشة والإغلاقُ زاويتَها.
    assert re.search(r":not\(\.web\) ?\.part\.titlebar\.mihrab-titlebar-card>\.titlebar-container:has\(>\.titlebar-right>\.window-controls-container>\.window-icon\)\{--mihrab-titlebar-controls: ?calc\(112px ?/ ?var\(--zoom-factor,1\) ?\+", css_sq), (
        "حجزُ حبّة الأزرار المرسومة (‎112px‎ والهامش) غائبٌ عن الورقة المشحونة — تبقى فجوةُ ‎138‎ بين الحبّتين")
    assert re.search(r":not\(\.web\) ?\.part\.titlebar\.mihrab-titlebar-card>\.titlebar-container>\.titlebar-right>\.window-controls-container:has\(>\.window-icon\)::?before\{[^{}]*border-radius:999px", css_sq), (
        "طبقةُ زجاج حبّة الأزرار المرسومة غائبةٌ عن الورقة المشحونة")
    assert re.search(r"\.window-controls-container:has\(>\.window-max-restore\.codicon-chrome-restore\)>\.window-icon::?after\{[^{}]*inset:-200px 0 0", css_sq) and re.search(
        r'html\[dir="?rtl"?\] \.monaco-workbench\[dir="?rtl"?\][^{}]*\.window-controls-container:has\(>\.window-max-restore\.codicon-chrome-restore\)>\.window-icon\.window-close\.codicon-chrome-close::?after\{left:-200px', css_sq), (
        "منطقةُ نقر الأزرار إلى أعلى الشاشة والإغلاقِ إلى حافّتها في المكبَّرة (القسم ٧أ والقاعدة 47) غائبةٌ عن الورقة المشحونة")
    # ‏٧أ: الزرُّ تحت المؤشّر كاملٌ في النافذة غير النشطة — الحاويةُ ‏1، والتعتيمُ ‏0.6 على كلّ ما فيها غيرَه (المحدِّداتُ
    # الخمسةُ بترتيبها في قائمةٍ واحدة)، وتمويهُ الطبقتين مطفأ.
    ina = r"\.part\.titlebar\.mihrab-titlebar-card\.inactive:not\(\.menubar-focused\):has\(>\.titlebar-container>\.titlebar-right>\.window-controls-container>\.window-icon:hover\)>\.titlebar-container"
    sel = lambda tail: r"(?:[^{},()]|\([^()]*\))*" + ina + tail  # البوّابةُ فيها ‏:is(…, …) بفاصلة
    dim = ",".join(sel(t) for t in (r"::?before", r">:is\(\.titlebar-left, ?\.titlebar-center\)", r">\.titlebar-right>:is\(\.center-adjacent-toolbar-container, ?\.update-toolbar-container, ?\.action-toolbar-container\)",
                                    r">\.titlebar-right>\.window-controls-container::?before",
                                    r">\.titlebar-right>\.window-controls-container>\.window-icon:not\(:hover\)"))
    blur = ",".join(sel(t) for t in (r"::?before", r">\.titlebar-right>\.window-controls-container::?before"))
    assert re.search(ina + r" ?\{ ?opacity: ?1;? ?\}", css_sq) and re.search(dim + r" ?\{ ?opacity: ?0?\.6;? ?\}", css_sq) \
        and re.search(blur + r" ?\{ ?backdrop-filter: ?none;? ?\}", css_sq), (
        "الزرُّ تحت المؤشّر كاملًا في النافذة غير النشطة (القسم ٧أ) غائبٌ عن الورقة المشحونة — يبهت بتعتيم المنبع، أو يتغيّر لونُ الزجاج لحظةَ المرور")
    assert re.search(r'\.monaco-workbench\[dir="?rtl"?\] \.part\.titlebar>\.titlebar-container>\.titlebar-right>\.action-toolbar-container\{margin-left:0;margin-right:auto', css_sq), (
        "هوامشُ ‏.titlebar-right معكوسة (ورقةُ الاتّجاه، القاعدة 42) غائبةٌ عن الورقة المشحونة")
    assert re.search(r'\.monaco-workbench\[dir="?rtl"?\]\.floating-panels \.part\.activitybar>\.content\{left:auto;right:calc\(', css_sq), (
        "توسيطُ محتوى شريط الأنشطة معكوسًا (ورقةُ الاتّجاه، القاعدة 44) غائبٌ عن الورقة المشحونة")
    assert re.search(r'\.monaco-workbench\[dir="?rtl"?\]:not\(\.nostatusbar\):has\(\.part\.statusbar\.mihrab-statusbar-card\)>\.notifications-center:not\(\.bottom-left\):not\(\.top-right\)\{left:var\(--modern-ui-floating-card-outer-margin\)', css_sq), (
        "محاذاةُ الإشعارات بحافّة البطاقات (ورقةُ الاتّجاه، القاعدة 45) غائبةٌ عن الورقة المشحونة")
    assert re.search(r"\.part\.activitybar \.action-item\.checked:focus-visible \.active-item-indicator\{box-shadow:none", css_sq), (
        "إسقاطُ حافّة النشط تحت التركيز غائبٌ عن الورقة المشحونة — حلقتان بلونٍ واحد")
    assert re.search(r"\.update-toolbar-container:not\(\.has-no-actions\):not\(\.overflowing\)\+\.action-toolbar-container\{margin-right:0", css_sq), (
        "قاعدةُ الأخوّة المعكوسة (القاعدة 42، شريطُ التحديث) غائبةٌ عن الورقة المشحونة")
    assert re.search(r'\.modern-ui-notifications-dialogs\.monaco-workbench\[dir="?rtl"?\]>\.notifications-center>\.notifications-center-header\{padding-left:var\(--vscode-spacing-size20\);padding-right:var\(--mihrab-glass-menu-radius,8px\)', css_sq), (
        "حشوةُ رأس مركز الإشعارات المعكوسة (ورقةُ الاتّجاه، القاعدة 46) غائبةٌ عن الورقة المشحونة")
    assert re.search(r'\.notifications-center-header-toolbar \.action-item\{margin-right:0;margin-left:4px', css_sq), (
        "هوامشُ أزرار الإشعارات المعكوسة (ورقةُ الاتّجاه، القاعدة 46) غائبةٌ عن الورقة المشحونة")
    assert re.search(r"\.part\.statusbar\.mihrab-statusbar-card>\.items-container>\.statusbar-item\.has-beak>\.status-bar-item-beak-container\{display:none", css_sq), (
        "إخفاءُ منقار بند الحالة فوق الحبّة (الزجاج ٨د) غائبٌ عن الورقة المشحونة")
    assert re.search(r"\.center-adjacent-toolbar-container:not\(\.has-no-actions\):not\(\.overflowing\)\+\.update-toolbar-container\{margin-right:0", css_sq), (
        "قاعدةُ الأخوّة المعكوسة (القاعدة 42، ما يجاور المركز) غائبةٌ عن الورقة المشحونة")
    assert re.search(r"light-color-theme-json\)\{--modern-ui-glass-notifications-background: ?color-mix\(", css_sq), (
        "متغيّرُ زجاج الإشعارات ليس على القشرة في الورقة المشحونة — على العنصر شفّافٌ كلُّه")


_WORKBENCH_FONT = []


def _workbench_font():
    """وحدةُ `build/patch_workbench_font.py` محمَّلةً مرّةً واحدة: أجزاءُ الرخصة المشروطة منها (‏LICENSE_MARKS)،
    لا قائمةٌ ثانيةٌ تتباعد عنها. وتحميلُها لا يرقّع شيئًا: التنفيذُ خلف `__main__`."""
    if not _WORKBENCH_FONT:
        import importlib.util
        spec = importlib.util.spec_from_file_location("_workbench_font",
                                                      os.path.join(ROOT, "build", "patch_workbench_font.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _WORKBENCH_FONT.append(mod)
    return _WORKBENCH_FONT[0]


def _font_license_beside(font_dir, where):
    """‏[LIC-02] كلُّ نسخةٍ مشحونةٍ من الخطّ تصحبها رخصتُه: ‏OFL-1.1 (البندُ ٢) يشترط ذلك.

    الخطُّ لا يحمل إلّا رابطَ الرخصة، وقِيس الإصدارُ 1.143.18359 فإذا نسختاه بلا نصّها."""
    lic = os.path.join(font_dir, "kawkab-mono.OFL.txt")
    assert os.path.isfile(lic), (
        f"خطُّ {where} بلا رخصته بجانبه: {lic} — لم ينسخها build.sh أو patch_workbench_font.py [LIC-02]")
    missing = _workbench_font().license_problems(_readtext(lic))
    assert not missing, f"رخصةُ خطّ {where} ينقصها من نصّ OFL-1.1: {missing} [LIC-02]"


@check("خطّ AR-02: @font-face بملفٍّ مجاور في CSS المشحون، ورخصتُه بجانبه [LIC-02]")
def _arabic_font_shipped():
    # الخطُّ إلزاميٌّ في البناء: المنفِّذُ (‏patches/apply.py) يتوقّف إن غاب قبل أن يمسّ الشجرة، وbuild.sh يفحص
    # الخطّةَ جافّةً قبل المنبع — فحزمةٌ بلا @font-face عطبٌ لا «سقوطٌ رشيق».
    if not os.path.isfile(CSS):
        return  # لا حزمة — يتخطّى الإطار العامّ أصلًا، وهذا احتياط
    css = _readtext(CSS)
    # **المصدرُ ملفٌّ مجاورٌ لا data: — تصحيحُ عطبٍ مقيسٍ لا تفضيلُ صياغة.** الترقيعُ زمنَ
    # البناء (المنفِّذ، خطوةُ shell_assets) يكتب data:font/woff2 لأنّ esbuild بلا مُحمِّلٍ
    # لـ.woff2؛ وسياسةُ أمانِ محتوى القشرة لا تسمح بـdata: في font-src — فكان الوجهُ
    # **يُعلَن ولا يُحمَّل** (قِيس حيًّا: document.fonts تردّ «Kawkab Mono:error» و
    # securitypolicyviolation تقول «font-src data»). فصار build/patch_workbench_font.py
    # يكتب الوجهَ ملفًّا بجانب CSS ويعيد كتابة القاعدة ⇒ المصدرُ self بلا توسيعِ CSP [م-٢٥].
    assert "@font-face" in css and "Kawkab Mono" in css, (
        "@font-face/Kawkab Mono غائب عن CSS المشحون — لم تُطبَّق خطوةُ shell_assets زمن البناء؟")
    assert "kawkab-mono.woff2" in css, (
        "قاعدةُ @font-face لا تشير إلى الملفّ المجاور — لم يعمل patch_workbench_font.py [م-٢٥]")
    assert "data:font/woff2" not in css, (
        "بقي مصدرُ data: في CSS المشحون — تحجبه سياسةُ أمان المحتوى فلا يُحمَّل الوجه [م-٢٥]")
    side = os.path.join(os.path.dirname(CSS), "kawkab-mono.woff2")
    assert os.path.isfile(side) and open(side, "rb").read(4) == b"wOF2", (
        f"لا ملفَّ خطٍّ صالحًا بجانب CSS المشحون: {side} [م-٢٥]")
    _font_license_beside(os.path.dirname(CSS), "الورشة")
    # ونسخةُ صفحة الترحيب (تصديرُ الطباعة [PR-01]) نسخةٌ مشحونةٌ ثانية، فرخصتُها شرطٌ مثلها.
    # وغيابُ الخطّ نفسِه منها يقيسه tests/perf/size.mjs (حدُّه الأدنى للملفّ)، لا هذا الفحص.
    welcome = os.path.join(APP, "extensions", "mihrab-welcome", "media")
    if os.path.isfile(os.path.join(welcome, "kawkab-mono.woff2")):
        _font_license_beside(welcome, "صفحة الترحيب")


@check("بصماتُ النزاهة في المشحون تصف ما شُحن فعلًا [PK-01]")
def _integrity_checksums_match():
    """المنبعُ يبصم عشرةَ ملفّاتٍ ويتحقّق منها **عند كلّ إقلاع**.

    فإن اختلفت واحدةٌ عرض «يبدو أن تثبيت Mihrab تالف. يرجى إعادة التثبيت» — إشعارٌ
    يراه كلُّ مستخدمٍ في كلّ مرّة، ويقول له إنّ نسختَه معطوبةٌ وهي سليمة.

    **وقد وقع.** خطوةُ (ط-0أ3) تعيد كتابةَ `workbench.desktop.main.css` بعد التحزيم
    لتصلَ الخطَّ العربيَّ بملفٍّ مجاور، والبصمةُ محسوبةٌ قبلها. قِيس على ‎1.121.05937‎:
    تسعٌ مطابقةٌ وواحدةٌ بائتة — الورقةُ بعينها.

    ولم يمسكه شيء: بقيّةُ مِجَسّات L2 تسأل «أوصلَت الشيفرةُ إلى الحزمة؟» لا «أهي
    النسخةُ التي بُصِمت؟»، ومِجَسُّ L3 يقرأ الإشعاراتِ بـ`some()` فلا يسقط لإشعارٍ
    زائد. وهذا الفحصُ هو الحارسُ الوحيد.

    ويُشغَّل الحسابَ نفسَه الذي يُصلحه `build/refresh_checksums.py` — لا نسخةً
    ثانيةً منه: حارسٌ يعيد كتابةَ ما يحرسه يقيس نفسَه.
    """
    sys.path.insert(0, os.path.join(ROOT, "build"))
    import refresh_checksums as R  # noqa: E402

    pj = os.path.join(APP, "product.json")
    if not os.path.isfile(pj):
        print("  ⏭️  لا product.json مشحون — تخطٍّ.")
        return
    with open(pj, encoding="utf-8-sig") as f:
        recorded = json.load(f).get("checksums") or {}
    assert recorded, "لا مفاتيحَ `checksums` في product.json المشحون — الآليّةُ غائبةٌ لا سليمة"
    stale = []
    for key, want in sorted(recorded.items()):
        f = os.path.join(APP, "out", key)
        assert os.path.isfile(f), f"ملفٌّ مبصومٌ مفقودٌ من المشحون: out/{key}"
        got = R._digest(f)
        if got != want:
            stale.append(f"out/{key} (مسجَّلة {want} · فعليّة {got})")
    assert not stale, (
        "بصماتٌ بائتةٌ في المشحون ⇒ «يبدو أن تثبيت Mihrab تالف» عند كلّ إقلاع: "
        + " · ".join(stale)
        + " — خطوةُ ما بعد بناءٍ كتبت في out/ بعد (ط-0ج)، أو سقط refresh_checksums.py")


@check("product.json المبنيّ: عربيّ افتراضيّ (defaultLocale=ar)")
def _built_locale():
    pj = os.path.join(APP, "product.json")
    assert os.path.isfile(pj), "لا product.json مبنيّ"
    assert json.load(open(pj, encoding="utf-8")).get("defaultLocale") == "ar", \
        "defaultLocale ليس ar في المخرَج (خبز/هوية فشل)"


@check("product.json المبنيّ: «حدِّث» لا يجلب المنبع (المحدِّث لمحرابٍ في ويندوز ومعطَّلٌ في غيرها + روابطُ محراب)")
def _built_update_identity():
    """
    ⚠️ العطبُ الذي أبلغه المستخدم يعيش في **المشحون** لا في ملفّ التجاوزات: التجاوزُ
    قد يكون سليمًا ودمجُه ساقطًا. فالسؤالُ هنا يُوجَّه إلى ما يُشغّله المستخدم فعلًا.

    وشرطُ التعطيل ليس `updateUrl` وحده: `abstractUpdateService` يعطّل عند `!updateUrl ||
    !commit`. فنقبل غيابَ أيّهما، ونرفض أن يكون العنوانُ حيًّا ويشير إلى منبع.
    """
    pj = os.path.join(APP, "product.json")
    assert os.path.isfile(pj), "لا product.json مبنيّ"
    prod = json.load(open(pj, encoding="utf-8"))
    upd = prod.get("updateUrl")
    # ‏[UPD-02b] في نسخة ويندوز المكتبيّة المحدِّثُ حيٌّ ووجهتاه ما في urls.json **حرفًا**: تغذيةٌ أخرى
    # تثبّت غيرَ محراب، وبادئةٌ أخرى ترفض كلَّ تحديثٍ صامتًا (رقعةُ 038). وفي ماك ولينكس معطَّل.
    # بالمخرَج لا بالمضيف: ‏`MIHRAB_DIST_ROOT` قد يشير إلى بناءٍ لمنصّةٍ أخرى.
    # ومشغِّلُ ويندوز نفسُه (‏`<nameShort>.exe`) شاهدٌ ثانٍ: مجلّدٌ أُعيدت تسميتُه بعد التغليف يبقى ويندوزيًّا.
    is_win = (os.path.basename(os.path.normpath(DIST)).startswith("VSCode-win32-")
              or os.path.isfile(os.path.join(DIST, str(prod.get("nameShort") or "") + ".exe")))
    if is_win:
        urls = _urls_mod()
        want = {"updateUrl": urls.get("update_feed"), "updateDownloadPrefix": urls.get("downloads")}
        got = {k: prod.get(k) for k in want}
        assert got == want, f"المحدِّثُ في ويندوز لا يشير إلى محراب: {got} لا {want} [UPD-02b]"
    else:
        assert not upd, f"المحدِّث فعّالٌ خارج ويندوز: updateUrl={upd} — ماك بلا توقيعٍ ولينكس يفتح صفحةً [UPD-02b]"
        pfx = prod.get("updateDownloadPrefix")
        assert not pfx, f"updateDownloadPrefix خارج ويندوز: {pfx!r} [UPD-02b]"
    # روابطُ الهويّة التي نملكها. (‏keyboardShortcutsUrl*/documentation المتروكةُ عمدًا
    # توثيقُ المحرّر نفسِه لا هويّةُ منتجٍ منافس — تُستثنى صراحةً لا صمتًا.)
    owned = ("downloadUrl", "reportIssueUrl", "licenseUrl", "requestFeatureUrl",
             "releaseNotesUrl", "serverDownloadUrlTemplate", "twitterUrl", "privacyStatementUrl")
    for k in owned:
        v = prod.get(k)
        if not v:
            continue
        low = str(v).lower()
        assert not any(u in low for u in ("vscodium", "microsoft", "visualstudio")), \
            f"{k} يقود المستخدمَ إلى المنبع: {v}"


@check("product.json المبنيّ: كلُّ مفتاح عنوانٍ مصنَّفٌ في network.json، وأصلُه من أصول اتّصاله [NET-02]")
def _built_network_keys():
    """
    ‏L0 يرى ما نكتبه في product-overrides وحدَه؛ والمشحونُ فيه أيضًا ما يرثه البناءُ من المنبع ولا نكتبه
    (‏`defaultChatAgent.*`، و`webviewContentExternalBaseUrlTemplate`…). وصفحةُ الخصوصيّة تقول للمستخدم ما
    يتّصل به محراب من `network.json`: فمفتاحٌ يضيفه المنبعُ في تحديثٍ، أو عنوانٌ ينقله إلى مضيفٍ آخر، يجعلها
    ناقصةً أو كاذبةً ولا يحمرّ شيءٌ غيرُ هذا. والقاعدةُ قاعدةُ L0 نفسُها (‏`build/lib/network.py`).
    """
    import network as N
    import urls
    pj = os.path.join(APP, "product.json")
    assert os.path.isfile(pj), "لا product.json مبنيّ"
    with open(pj, encoding="utf-8-sig") as f:
        keys = N.url_keys(json.load(f))
    assert keys, "لا مفاتيحَ عناوين في product.json المشحون — الحارسُ يقيس الهواء"
    data = N.load()
    problems, hits = N.classify(keys, data, include_inherited=True)
    # نمطٌ موروثٌ لا يطابق شيئًا في المشحون: حذفه المنبعُ أو غيّر اسمَه، وصفحةُ الخصوصيّة ما زالت تذكره.
    inherited = {(tag, p) for tag, ps, inh in N.entries(data) if inh for p in ps}
    stale = ["%s ⇐ %s" % k for k in sorted(inherited) if hits.get(k) == 0]
    if stale:
        problems.append("أنماطٌ موروثةٌ لا يطابقها مفتاحٌ في المشحون: " + "، ".join(stale))
    problems += N.origin_problems(keys, data, render=urls.render)
    assert not problems, " · ".join(problems)


@check("product.json المبنيّ: السوقُ مُصرَّحٌ به لا موروثٌ صامتًا (MK-01)")
def _built_gallery():
    """
    ‏[MK-01] المفتاحُ الذي يُنزَّل منه **شيفرةٌ تُنفَّذ في جهاز المستخدم** كان يصل الحزمةَ
    بالميراث وحدَه: صفرُ ذِكرٍ لـ`extensionsGallery` في `product-overrides/` و`build/`
    و`tests/` — فقيمتُه رهنُ قرارِ فرعٍ لا نملكه. صار مُصرَّحًا به، وهذا الحارسُ يقرأ
    **المشحون** لا ملفَّ التجاوزات (التجاوزُ قد يكون سليمًا ودمجُه ساقطًا — القاعدةُ
    نفسُها التي كُتبت لحارس المُحدِّث).

    والسؤالان اللذان يجيب عنهما: (١) أما زال السوقُ حاضرًا أصلًا؟ سقوطُه يُخفي نحوَ خمسٍ
    وعشرين تسجيلةَ عرضٍ وأمرٍ **بلا رسالةِ خطأٍ واحدة** (`extensionGalleryManifestService.ts:30`
    ⇒ `Unavailable` ⇒ مفتاحُ السياق `CONTEXT_HAS_GALLERY`)، فيرى المستخدمُ شريطًا مبتورًا
    ولا يعرف السبب. (٢) وأهو النطاقُ الذي قرّرناه؟ انجرافُه إلى سوقٍ آخر تغييرُ مصدرِ
    شيفرةٍ لا تغييرُ رابط — ولذلك يُقارَن الأصلُ (origin) لا السلسلةُ كاملةً: المسارُ
    قد يتبدّل بترقيةٍ منبعيّة، والمضيفُ لا يجوز أن يتبدّل صامتًا.
    """
    pj = os.path.join(APP, "product.json")
    assert os.path.isfile(pj), "لا product.json مبنيّ"
    prod = json.load(open(pj, encoding="utf-8"))
    gal = prod.get("extensionsGallery") or {}
    svc = gal.get("serviceUrl")
    assert svc, ("لا سوقَ في المشحون (extensionsGallery.serviceUrl غائب) — الشريطُ "
                 "الجانبيّ سيُبتَر صامتًا. إن كان ذلك قرارًا فيجب أن يُكتَب قرارًا "
                 "ويُحدَّث هذا الحارس، لا أن يمرّ سقوطًا.")
    host = urllib.parse.urlparse(svc).netloc.lower()
    assert host == "open-vsx.org", \
        f"السوقُ انجرف إلى مضيفٍ آخر: {svc} — مصدرُ شيفرةٍ تُنفَّذ في جهاز المستخدم"
    trusted = prod.get("linkProtectionTrustedDomains") or []
    assert any(urllib.parse.urlparse(d).netloc.lower() == host for d in trusted), \
        (f"نطاقُ السوق ({host}) خارجَ linkProtectionTrustedDomains — كلُّ نقرةٍ في صفحة "
         f"إضافةٍ تستجوب المستخدمَ بحوارِ ثقةٍ في مسارٍ نمرّ به عمدًا")


# ── [WEB-01] بناءُ الويب مُعرَّبٌ كالمكتبيّ، لا هيكلًا عربيَّ الاتّجاه بواجهةٍ إنجليزيّة ──
_WEB_MIN_AR_PCT = 90       # المكتبيُّ يقيس 94%؛ العتبةُ تحت ذلك بهامشٍ لا تحته بمرحلة
_WEB_MIN_RTL_RULES = 100   # قِيست 130 في الويب والمكتبيّ معًا
_WEB_JS_PREFIX = "globalThis._VSCODE_NLS_MESSAGES="


def _web_dir():
    """مجلّدُ ويبِ **هذه الحزمة** (`vscode-reh-web-<نظام>-<معماريّة>`)، أو None إن لم يُبنَ.

    كان أيَّ `vscode-reh-web-*`: فمجلّدٌ باقٍ من بناءٍ سابقٍ بمعماريّةٍ أخرى يُقاس بدلَ
    المبنيّ الآن، أو يُخفي غيابَه. فيُشتقّ الاسمُ من الحزمة، وإن لم تُقرأ عاد إلى النمط.
    """
    m = re.match(r"VSCode-([a-z0-9]+)-([a-z0-9]+)$", os.path.basename(os.path.normpath(DIST)))
    pat = f"vscode-reh-web-{m.group(1)}-{m.group(2)}" if m else "vscode-reh-web-*"
    hits = sorted(glob.glob(os.path.join(ROOT, ".upstream", pat)))
    hits = [h for h in hits if os.path.isdir(h)]
    if len(hits) > 1:
        raise AssertionError(f"وُجد {len(hits)} مجلّدَ ويبٍ — لا يُقاس ما لم يُحدَّد أيُّه المشحون")
    return hits[0] if hits else None


def _static_dir():
    """شجرةُ `vscode-web` الثابتة — هدفٌ اختياريٌّ لا يُخرجه البناءُ الافتراضيّ."""
    d = os.path.join(ROOT, ".upstream", "vscode-web")
    return d if os.path.isdir(d) else None


_AR_RE = re.compile(r"[؀-ۿ]")


def _ar_ratio(strings):
    ar = sum(1 for x in strings if isinstance(x, str) and _AR_RE.search(x))
    return ar, len(strings)


# ‏**سطوحُ Copilot والوكلاء خارجَ مقياس التعريب — مسمّاةً هنا لا مُغفَلة.** ترقيةُ 1.143
# أضافت آلافَ السلاسل الإنجليزيّة، ثلاثةُ أرباعها في هذه الوحدات: محادثةُ Copilot ومضيفُ
# الوكيل والوضعُ الصوتيّ وMCP ونافذةُ الوكلاء (‏`vs/sessions`). وهي ميزاتٌ لا تعمل في
# محراب (لا إضافةَ Copilot في Open VSX). فقِيس على 1.143: الويب 75% بها، و94% بدونها —
# أي أنّ النسبةَ الإجماليّة كانت تقيس حجمَ ميزةٍ لا نشحنها، لا تعريبَ ما نشحنه.
# والاستثناءُ يُطبَع مع كلّ قياس (عددُه ونسبتُه)، فلا يتّسع صامتًا.
_AR_SCOPE_EXCLUDE = (
    "vs/workbench/contrib/chat",
    "vs/platform/agentHost",
    "vs/workbench/contrib/agentsVoice",
    "vs/workbench/contrib/mcp",
    "vs/sessions",
)


def _scoped_ar_ratio(out_dir, strings):
    """نسبةُ العربيّة في السلاسل **خارج** `_AR_SCOPE_EXCLUDE`. يعيد (عربيّ، مقيس، مستثنى).

    الوحدةُ تُعرَف من `nls.keys.json` — المصفوفةُ مرتّبةٌ بترتيب المفاتيح نفسِه، فاختلافُ
    العددين يعني أنّ الخريطة لا تصف هذه المصفوفة، والقياسُ حينها تخمين ⇒ فشل."""
    keys = json.loads(_readtext(os.path.join(out_dir, "nls.keys.json")))
    n = sum(len(ks) for _m, ks in keys)
    assert n == len(strings), (
        f"nls.keys.json يصف {n} رسالةً والمصفوفةُ {len(strings)} — لا يُقاس بخريطةٍ لا تطابق")
    ar = tot = excl = 0
    i = 0
    for mod, ks in keys:
        skip = mod.startswith(_AR_SCOPE_EXCLUDE)
        for _k in ks:
            x = strings[i]
            i += 1
            if skip:
                excl += 1
                continue
            tot += 1
            if isinstance(x, str) and _AR_RE.search(x):
                ar += 1
    return ar, tot, excl


def _nls_js_array(js):
    """مصفوفةُ الرسائل من `nls.messages.js` — والبادئةُ تُبحَث ولا يُشترَط موضعُها.

    البناءُ الثابت يسبقها بإشعارِ حقوقٍ منبعيٍّ يُحفَظ عمدًا، وشرطُ `startswith` كان
    يُحمِّر شجرةً سليمةً لهذا وحدَه.
    """
    at = js.find(_WEB_JS_PREFIX)
    assert at >= 0, "بنيةُ nls.messages.js تغيّرت — لم تعد تُخبَز حيث تُقرأ"
    close = js.rfind("]")
    assert close > at, "مصفوفةُ الرسائل غيرُ مغلقة في nls.messages.js"
    return json.loads(js[at + len(_WEB_JS_PREFIX):close + 1])


@check("محرابُ المتصفّح مُعرَّبٌ ومعكوسُ الاتّجاه [WEB-01]")
def _web_arabized():
    web = _web_dir()
    # ‏VSCodium نفسُه يُطفئ REH-web على ويندوز غيرِ x64 (‏`build.sh` المنبع:
    # ‏`if [[ "${VSCODE_ARCH}" != "x64" ]]; then … SHOULD_BUILD_REH_WEB="no"`) — فغيابُه هناك
    # ليس بناءً ناقصًا بل قرارُ المنبع، ويُعلَن تخطّيًا لا يُسكَت. قِيس على ويندوز arm64
    # في `61e877a`: «لا بناءَ ويب» والبناءُ سليم. وعلى كلّ منصّةٍ أخرى يبقى الغيابُ فشلًا.
    _dist = os.path.basename(os.path.normpath(DIST))
    if web is None and _dist.startswith("VSCode-win32-") and _dist != "VSCode-win32-x64":
        raise _Skip(f"{_dist}: VSCodium لا يبني REH-web على ويندوز غيرِ x64 — يُقاس على x64")
    assert web is not None, (
        "لا مجلّدَ vscode-reh-web-* في .upstream — البناءُ يُخرجه في كلّ مرّة، فغيابُه "
        "يعني بناءً ناقصًا لا ميزةً غائبة")

    prod = json.loads(_readtext(os.path.join(web, "product.json")))
    assert prod.get("nameLong") == "محراب", f"هويّةُ الويب انجرفت: nameLong={prod.get('nameLong')!r}"
    assert prod.get("defaultLocale") == "ar", f"defaultLocale={prod.get('defaultLocale')!r} لا ar"
    # ‏**مفتاحان قِيسا ناجيَين بقيمة المنبع** في شجرة الويب على 1.126.05942، لأنّ خطوةَ
    # إعادة فرض الهويّة (ط-0ز) كانت مربوطةً بالمكتبيّ وحدَه. وكان هذا الفحصُ أخضرَ
    # عليهما لأنّه لم يسألهما — يفحص اسمًا ولغةً ويسكت عن وجهةِ التنزيل.
    assert prod.get("updateUrl") in (None, "null"),         f"updateUrl في الويب ليس null: {prod.get('updateUrl')!r} — تحديثٌ يجرّ منبعًا"
    assert not prod.get("updateDownloadPrefix"), (
        f"updateDownloadPrefix في الويب: {prod.get('updateDownloadPrefix')!r} — مفتاحُ ويندوز تسرّب [UPD-02b]")
    _sdl = str(prod.get("serverDownloadUrlTemplate") or "")
    assert not any(k in _sdl.lower() for k in ("vscodium", "microsoft")), (
        f"serverDownloadUrlTemplate يشير إلى المنبع: {_sdl[:90]} — "
        f"محرابٌ المنشور يوزّع المنبعَ باسمه")

    # (1) نواةُ الترجمة — الملفُّ الذي تقرؤه العمليّة
    msgs = json.loads(_readtext(os.path.join(web, "out", "nls.messages.json")))
    ar, tot, excl = _scoped_ar_ratio(os.path.join(web, "out"), msgs)
    pct = (ar * 100) // tot if tot else 0
    assert pct >= _WEB_MIN_AR_PCT, (
        f"واجهةُ الويب {pct}% عربيّة ({ar}/{tot}، واستُثني {excl} من سطوح Copilot) — دون "
        f"العتبة {_WEB_MIN_AR_PCT}%. خطواتُ ما بعد البناء ربّما عادت مربوطةً بالمكتبيّ وحدَه.")
    print(f"     ‏[WEB-01] {pct}% عربيّة ({ar}/{tot}) · مستثنى بالاسم: {excl} "
          f"({excl * 100 // (tot + excl)}%) من سطوح Copilot والوكلاء")

    # (2) ونسخةُ المتصفّح — الملفُّ الذي **يُخدَم فعلًا** للصفحة. الفصلُ مقصود: خبزُ الأولى
    # وحدَها تركَ الواجهةَ إنجليزيّةً بالكامل (1/21922) والحارسُ لو قاسها وحدَها لكان أخضر.
    js = _readtext(os.path.join(web, "out", "nls.messages.js"))
    jar, jtot, _jx = _scoped_ar_ratio(os.path.join(web, "out"), _nls_js_array(js))
    jpct = (jar * 100) // jtot if jtot else 0
    assert jpct >= _WEB_MIN_AR_PCT, (
        f"‏nls.messages.js — وهو ما يصل المتصفّح — {jpct}% عربيّة ({jar}/{jtot})")
    # وتسرّبُ الهويّة في **الملفّ الذي يصل المتصفّح**: كان ذيلُه يحمل رابطَ
    # ‏sourceMappingURL إلى إصدارات VSCodium، وبوّابةُ (ي-2) تفحص الـjson المكتبيّة
    # وحدَها فلم ترَه. اسمُ منبعٍ يُخدَم للزائر، وجلبٌ من طرفٍ ثالثٍ عند فتح الأدوات.
    for _leak in ("vscodium", "VSCodium"):
        assert _leak not in js, (
            f"«{_leak}» في out/nls.messages.js — الملفُّ الذي يصل المتصفّح يحمل اسمَ المنبع")

    # (3) الاتّجاه
    wcss = os.path.join(web, "out", "vs", "code", "browser", "workbench", "workbench.css")
    css = _readtext(wcss)
    n_rtl = css.count("[dir=rtl]")
    assert n_rtl >= _WEB_MIN_RTL_RULES, f"قواعدُ الاتّجاه في الويب {n_rtl} < {_WEB_MIN_RTL_RULES}"

    # (4) الخطُّ — سياسةُ الويب `font-src 'self' blob:` تخلو من data: كسياسةِ المكتبيّ
    assert "src:url(kawkab-mono.woff2)" in css, (
        "خطُّ الويب ما زال data: — تحجبه CSP في المتصفّح [AR-02]")
    woff = os.path.join(os.path.dirname(wcss), "kawkab-mono.woff2")
    assert os.path.isfile(woff), f"القاعدةُ تشير إلى ملفٍّ غيرِ موجود: {woff}"
    with open(woff, "rb") as f:
        assert f.read(4) == b"wOF2", "ملفُّ خطِّ الويب ليس WOFF2 سليمًا"
    _font_license_beside(os.path.dirname(wcss), "الويب")


@check("هوية بصريّة: خادمُ الويب (‏resources/server/) — المانيفستُ وأيقوناتُ PWA والتبويب = مصدرُ محراب")
def _web_server_identity():
    # ما يراه من يفتح `serve-web` ويثبّته: أيقونةُ التبويب، وأيقونةُ التطبيق، واسمُه ووصفُه.
    # البوّابةُ نفسُها التي يشغّلها البناء قبل التحزيم (‏`patch_web_host.py --verify --reh`).
    web = _web_dir()
    if web is None:
        # غيابُ الشجرة يقيسه [WEB-01] أعلاه (فشلًا، أو تخطّيًا على ويندوز غيرِ x64) — لا ازدواج.
        raise _Skip("لا مجلّدَ vscode-reh-web-* — غيابُه يقيسه [WEB-01]")
    rc = subprocess.call([sys.executable, os.path.join(ROOT, "build", "patch_web_host.py"),
                          "--verify", "--reh", web])
    assert rc == 0, "بوّابةُ هويّة خادم الويب رفضت الشجرة (التفصيلُ أعلاه)"


# ── [WEB-03] محرابٌ الثابت (`vscode-web`) — الشجرةُ التي تُنشَر فعلًا ──
# بُنيت هذه الشجرةُ وعاشت خارجَ كلّ حارس: L2 يقيس `product.json`، ولا `product.json`
# فيها. فكانت تُنشَر بواجهةٍ إنجليزيّةٍ كاملةٍ وأيقونةِ VSCodium ومانيفستٍ باسمه —
# والطبقاتُ الخمسُ خضراء.
@check("محرابُ المتصفّح الثابت مُعرَّبٌ وهويّتُه هويّتُنا [WEB-03]")
def _static_arabized():
    web = _static_dir()
    if web is None:
        # **التخطّي مسموحٌ محلّيًّا، ممنوعٌ حيث يجب أن تُبنى.** حارسٌ يتخطّى نفسَه في
        # CI ليس حارسًا: الشجرةُ الثابتةُ هي ما يُنشَر، وغيابُها هناك عطبٌ لا ظرف.
        if os.environ.get("MIHRAB_REQUIRE_STATIC") == "1":
            raise AssertionError(
                "لا شجرةَ vscode-web مع MIHRAB_REQUIRE_STATIC=1 — البناءُ لم يُخرج "
                "ما يُنشَر على الموقع (راجِع خطوةَ ط-0ج2 في build.sh)")
        raise _Skip("لا شجرةَ vscode-web (اضبط MIHRAB_REQUIRE_STATIC=1 ليصير غيابُها فشلًا)")

    # (1) صفحةُ المضيف وهويّتُها — البوّابةُ نفسُها التي يشغّلها البناء، بلا ازدواج.
    rc = subprocess.call([sys.executable,
                          os.path.join(ROOT, "build", "patch_web_host.py"),
                          "--verify", web])
    assert rc == 0, "بوّابةُ صفحة المضيف رفضت الشجرة (التفصيلُ أعلاه)"

    # (2) نواةُ الترجمة، ثمّ **ما يصل المتصفّح**. الفصلُ مقصود: خبزُ الأولى وحدَها
    # ترك الواجهةَ إنجليزيّةً بالكامل مرّةً سابقة.
    msgs = json.loads(_readtext(os.path.join(web, "out", "nls.messages.json")))
    ar, tot, excl = _scoped_ar_ratio(os.path.join(web, "out"), msgs)
    pct = (ar * 100) // tot if tot else 0
    assert pct >= _WEB_MIN_AR_PCT, (
        f"الشجرةُ الثابتة {pct}% عربيّة ({ar}/{tot}، واستُثني {excl} من سطوح Copilot) — دون "
        f"العتبة {_WEB_MIN_AR_PCT}%. ربّما عادت خطوةُ (ط-0د2) مربوطةً بشجرتين لا بثلاث.")
    print(f"     ‏[WEB-03] {pct}% عربيّة ({ar}/{tot}) · مستثنى بالاسم: {excl} "
          f"({excl * 100 // (tot + excl)}%) من سطوح Copilot والوكلاء")

    js = _readtext(os.path.join(web, "out", "nls.messages.js"))
    jar, jtot, _jx = _scoped_ar_ratio(os.path.join(web, "out"), _nls_js_array(js))
    jpct = (jar * 100) // jtot if jtot else 0
    assert jpct >= _WEB_MIN_AR_PCT, (
        f"‏nls.messages.js الثابت — وهو ما يصل المتصفّح — {jpct}% عربيّة ({jar}/{jtot})")
    for _leak in ("vscodium", "VSCodium"):
        assert _leak not in js, f"«{_leak}» في nls.messages.js الثابت"

    # (3) الاتّجاهُ والخطُّ في **الورقة التي تحمّلها الصفحةُ فعلًا** — لا في ورقةٍ
    # أخرى. الحارسُ السابقُ كان يقيس `vs/code/browser/workbench/workbench.css`،
    # ولا وجودَ لها في هذه الشجرة.
    wcss = os.path.join(web, "out", "vs", "workbench", "workbench.web.main.internal.css")
    assert os.path.isfile(wcss), (
        "ورقةُ الورشة الثابتة مفقودة — والصفحةُ تصلها بـ<link>، فغيابُها واجهةٌ بلا أنماط")
    css = _readtext(wcss)
    n_rtl = css.count("[dir=rtl]")
    assert n_rtl >= _WEB_MIN_RTL_RULES, f"قواعدُ الاتّجاه في الثابت {n_rtl} < {_WEB_MIN_RTL_RULES}"
    assert "src:url(kawkab-mono.woff2)" in css, (
        "خطُّ الشجرة الثابتة ما زال data: — و`patch_workbench_font` لا يعرف ورقتَها [AR-02]")
    woff = os.path.join(os.path.dirname(wcss), "kawkab-mono.woff2")
    assert os.path.isfile(woff), f"القاعدةُ تشير إلى ملفٍّ غيرِ موجود: {woff}"
    with open(woff, "rb") as f:
        assert f.read(4) == b"wOF2", "ملفُّ خطِّ الشجرة الثابتة ليس WOFF2 سليمًا"
    _font_license_beside(os.path.dirname(wcss), "الشجرة الثابتة")
    # وقواعدُ الهويّة على أصنافٍ منبعيّة (قوسُ مؤشّر «يعمل…») في ورقة الويب أيضًا، لا في حزمة سطح المكتب وحدها.
    for _c, witness, what in M.IDENTITY_UPSTREAM_TARGETS:
        assert css.count(witness) >= _IDENTITY_SRC.count(witness), (
            f"ورقةُ الويب الثابتة فيها شاهدُ «{what}» {css.count(witness)} مرّةً، وفي {M.IDENTITY_CSS} "
            f"{_IDENTITY_SRC.count(witness)} — أسقطه المصغِّر، أو لم تُحقن ورقةُ الهويّة في مضيف الويب [VA-05]")

    # (4) وأصولُ الـwebview مشحونةٌ معنا — `boot.js` يوجّه إليها من نطاق `webview` المستقلّ
    # (الشجرةُ نفسُها، يخدم العاملُ منها `pre/` هناك [WEB-13]) بدل شبكة المنبع، وغيابُها
    # يعني إطارًا أبيضَ في كلّ معاينة.
    pre = os.path.join(web, "out", "vs", "workbench", "contrib", "webview",
                       "browser", "pre", "index.html")
    assert os.path.isfile(pre), (
        "أصولُ الـwebview غائبةٌ عن الشجرة — و`webviewEndpoint` يشير إليها")

    # (5) ‏[WEB-30] ورقعةُ 048 في حزمة الويب: المفتاحُ الذي يملؤه `boot.js` يقرؤه المتصفّحُ قبل أن يسأل السوقَ عن حزمة لغة.
    # اسمُ مفتاح المنتَج خاصّيّةٌ عامّةٌ لا يغيّرها المصغِّر، والمنبعُ لا يكتبه في أيّ موضع. والحزمةُ نفسُها يفحصها ‎--verify‎ في (1).
    wjs = _readtext(os.path.join(web, "out", "vs", "workbench", "workbench.web.main.internal.js"))
    # ونصُّ سجلٍّ من فرع الرقعة نفسِه (لا يمسّه المصغِّر): المفتاحُ وحدَه يُثبت أنّ الحزمةَ تقرؤه، لا أنّ فيها الفرعَ الذي يقرأ حزمتَنا.
    for n in ("builtInExtensionsLanguagePackUrlTemplate", "in the shipped language pack"):
        assert wjs.count(n) >= 1, (
            f"حزمةُ الويب بلا «{n}» من رقعة 048 — ترجماتُ الإضافات المدمجة تُطلَب من حزمةٍ يجدها البحثُ في السوق [WEB-30]")


# ── [WEB-06] الامتدادان اللذان سقطا من بناء المتصفّح صامتَين ──
# ‏`main` بلا `browser` ⇒ المضيفُ لا يُحمِّل الامتدادَ ولا يقرأ مساهماتِه التصريحيّة.
# فخرجت الشجرةُ المنشورةُ حيًّا بلا جولات ترحيبها —
# ولا سطرَ في سجلٍّ يقول ذلك. وحارسُ L0 يقيس المانيفستَ والمصدر؛ وهذا يقيس **ما خرج**.
@check("امتدادُ الترحيب في الشجرة الثابتة، وحزمتُه تُقلِع [WEB-06]")
def _static_web_extensions():
    web = _static_dir()
    if web is None:
        if os.environ.get("MIHRAB_REQUIRE_STATIC") == "1":
            raise AssertionError(
                "لا شجرةَ vscode-web مع MIHRAB_REQUIRE_STATIC=1 — لا شيءَ يُقاس [WEB-06]")
        raise _Skip("لا شجرةَ vscode-web (اضبط MIHRAB_REQUIRE_STATIC=1 ليصير غيابُها فشلًا)")

    exts = os.path.join(web, "extensions")
    assert os.path.isdir(exts), "لا مجلّدَ امتداداتٍ في الشجرة الثابتة"
    for name in ("mihrab-welcome",):
        base = os.path.join(exts, name)
        assert os.path.isdir(base), (
            f"‏{name} غائبٌ عن الشجرة الثابتة — وهذا ما يفعله `main` بلا `browser`: "
            "المضيفُ يُسقِط الامتدادَ كلَّه، لا ميزةً منه [WEB-06]")
        # الحزمةُ موجودةٌ **وتُقلِع**: ملفٌّ فارغٌ أو مبتورٌ يمرّ من كلّ فحصِ وجود،
        # ثمّ يسقط تنشيطُه عند المستخدم بلا رسالةٍ يفهمها.
        bundle = os.path.join(base, "dist", "web", "extension.js")
        assert os.path.isfile(bundle), f"‏{name}: لا حزمةَ متصفّحٍ في dist/web [WEB-06]"
        src = _readtext(bundle)
        assert "function activate" in src, f"‏{name}: حزمةُ المتصفّح بلا activate [WEB-06]"
        assert len(src) > 1024, f"‏{name}: حزمةُ المتصفّح {len(src)} بايتًا — مبتورة [WEB-06]"
        # ولا مصدرَ غيرَ محزومٍ يُشحَن معها: نسختان من الشيفرة، والثانيةُ لا تُحمَّل.
        assert not os.path.isfile(os.path.join(base, "extension.web.js")), (
            f"‏{name}: مصدرُ المدخل مشحونٌ مع حزمته — نسخةٌ ميّتةٌ في المنتَج [WEB-06]")
        # وبياناتُ المساعدة مولَّدةٌ في الشجرة الثابتة كما في المكتب [ON-03].
        why = _help_data_mismatch(base)
        assert not why, f"‏{name}: بياناتُ المساعدة في الشجرة الثابتة: {why} [ON-03]"

    # وجولاتُ الترحيب: في الشجرة الثابتة جولةٌ واحدةٌ على الأقلّ لا يحجبها `!isWeb`، فلا يعود العمودُ خاويًا. وشرطُ جولة
    # المتصفّح نفسُه يحرسه open-tour.test.js [T346].
    wpkg = json.loads(_readtext(os.path.join(exts, "mihrab-welcome", "package.json")))
    walks = wpkg["contributes"]["walkthroughs"]
    web_walks = [w for w in walks if w.get("when") != "!isWeb"]
    assert web_walks, (
        "كلُّ جولات الترحيب مشروطةٌ بـ`!isWeb` — عمودُ الجولات يعود خاويًا [WEB-06]")
    for w in web_walks:
        for st in w["steps"]:
            md = st["media"]["markdown"]
            mp = os.path.join(exts, "mihrab-welcome", *md.lstrip("./").split("/"))
            assert os.path.isfile(mp), (
                f"وسيطُ خطوةٍ مفقودٌ من الشجرة الثابتة: {md} (الخطوة {st['id']}) [WEB-06]")


# ترتيبُ أزرار التخطيط [LAY-01]: المصغِّرُ يعيد تسمية الأيقونات والأوامر، لكنّه يُبقي ترتيبَ المفاتيح في الكائن —
# زرُّ الشريط الرئيسيّ `icon:…,toggled:{…}}` وزرُّ الثانويّ `toggled:{…},icon:…}`. فالشكلُ يميّزهما. قِيس على حزمة
# 1.143.18259، والمفتاحُ قيمةُ sideBar.location أي موضعُ الرئيسيّ: الرئيسيّ left=0 وright=2، والثانويّ left=2 وright=0،
# و«تخصيصُ التخطيط» في navigation بلا order. واختبارُه الذاتيّ في tests/static/lint_checks/tests/bundle/check_injected.py.
_LAY_WHEN = r'when:[^{}]*?"config\.workbench\.sideBar\.location","(left|right)"\)\),order:(-?\d+)\}'
_LAY_PRIMARY = re.compile(r'icon:[\w$]+,toggled:\{condition:[\w$]+,icon:[\w$]+\}\},' + _LAY_WHEN)
_LAY_AUX = re.compile(r'toggled:\{condition:[\w$]+,icon:[\w$]+\},icon:[\w$]+\},' + _LAY_WHEN)
_LAY_CUSTOMIZE = re.compile(r'"config\.workbench\.layoutControl\.type","both"\),[\w$]+\.negate\(\)\),group:"navigation"(,order:(-?\d+))?\}')


def _layout_orders(wb):
    """الرتبُ في الحزمة: ‏{الرئيسيّ: [(الجهة، الرتبة)…]، الثانويّ: …، تخصيص: [الرتب]} — قوائمُ لا قواميس، فالمكرَّرُ يُرى."""
    return {"primary": sorted(_LAY_PRIMARY.findall(wb)), "aux": sorted(_LAY_AUX.findall(wb)),
            "customize": [m.group(2) for m in _LAY_CUSTOMIZE.finditer(wb)]}


@check("أزرارُ التخطيط في الحزمة: زرُّ الشريط الذي على اليمين أوّلًا، و«تخصيصُ التخطيط» ‏order: -1 [LAY-01]")
def _layout_control_order():
    assert os.path.isfile(JS), f"لا شيفرةَ مجمَّعة: {JS}"
    wb = open(JS, encoding="utf-8", errors="replace").read()
    got = _layout_orders(wb)
    want = {"primary": [("left", "2"), ("right", "0")], "aux": [("left", "0"), ("right", "2")], "customize": ["-1"]}
    assert got == want, (f"رتبُ أزرار التخطيط في الحزمة {got} لا {want} — لم تصل الرقعة، أو تغيّر شكلُ التصغير "
                         "(الرئيسيُّ ‏icon قبل toggled، والثانويُّ بعده)")


# اتّجاهُ النافذة المنفصلة [T168]: يُنسخ dir مع class من حاوية المنضدة. المُصغِّرُ يعيد تسمية trackAttributes والحاوية
# (‏`hjt(this.layoutService.mainContainer,i,["class"])` في 1.143.18245)، ويُبقي ‏`this.layoutService.mainContainer` والمصفوفة.
# والسطرُ في حزمتين من مصدرٍ واحد: المنضدة ونافذةُ الوكلاء (‏sessions.desktop.main.js)، فيُقرأ في كلتيهما.
_AUX_TRACK = re.compile(r'\(this\.layoutService\.mainContainer,[\w$]+,(\[[^\]]*\])\)')


_AUX_SESSIONS_JS = _bundle_pair((*_SESSIONS_DIR, _SESSIONS_ENTRY + ".js"))


def _aux_track_bundles():
    """حزمةُ المنضدة (‏JS) وحزمةُ نافذة الوكلاء (‏out/vs/sessions/…)، من الحزمة أو من ناتج التصغير كلتاهما."""
    return [JS, _AUX_SESSIONS_JS]


@check("النافذةُ المنفصلة في الحزمة تنسخ من حاوية المنضدة class وdir معًا، لا class وحده، في المنضدة ونافذة الوكلاء [T168]")
def _aux_window_dir():
    for path in _aux_track_bundles():
        assert os.path.isfile(path), f"لا شيفرةَ مجمَّعة: {path}"
        got = _AUX_TRACK.findall(open(path, encoding="utf-8", errors="replace").read())
        assert got == ['["class","dir"]'], (f"ما يُنسخ من حاوية المنضدة إلى النافذة المنفصلة في {os.path.basename(path)} "
                                            f"{got} لا ['[\"class\",\"dir\"]'] — لم تصل الرقعة، أو تغيّر شكلُ التصغير")


# وضعُ الهاتف [PHN-01 · T391]: اسمُ المساهمة نصٌّ لا يغيّره المصغِّر. مرّةً في كلّ حزمةِ ويب، ولا مرّةَ في سطح المكتب ولا نافذة الوكلاء.
# والاسمُ يثبت وصولَ الشيفرة لا تسجيلَها: التسجيلُ يحرسه L0 (‏patches/core/mihrabPhoneMode_ts.py).
_PHONE_ID = '"workbench.contrib.mihrabPhoneMode"'
# وقناةُ تطبيق أندرويد ولوحةُ المفاتيح [T394]: معه حيث كان.
_SHELL_ID = '"workbench.contrib.mihrabPhoneShell"'
# وصفُّ مفاتيح الشيفرة [T363]: معه حيث كان، والمنضدةُ تترك له مكانَه: ‏`…height-X())` في تخطيطها.
_KEYS_ID = '"workbench.contrib.mihrabKeyRow"'
# والتنقّلُ السفليّ [T399]: معه حيث كان.
_NAV_ID = '"workbench.contrib.mihrabPhoneNav"'
# ورأسُ الهاتف [T623]: معه حيث كان.
_HEAD_ID = '"workbench.contrib.mihrabPhoneHead"'
# وشاشةُ البداية [T404]: معه حيث كان.
_START_ID = '"workbench.contrib.mihrabPhoneStart"'
# وصفحةُ الحالة [T623]: معه حيث كان.
_STATUS_ID = '"mihrabStatusService"'
# وشريطُ التحديد [T398]: معه حيث كان.
_STRIP_ID = '"workbench.contrib.mihrabSelectionStrip"'
# وشريطُ الاقتراحات [T408]: معه حيث كان.
_SUGGEST_ID = '"workbench.contrib.mihrabSuggestStrip"'
# والتكبيرُ بإصبعين [T407]: معه حيث كان.
_PINCH_ID = '"workbench.contrib.mihrabPinchZoom"'
# واسمُ الزرّ بالضغط المطوّل [T679]: معه حيث كان.
_NAMES_ID = '"workbench.contrib.mihrabButtonNames"'
# وزرُّ التشغيل [T365]: معه حيث كان.
_RUN_ID = '"workbench.contrib.mihrabRunView"'
# وشريطُ الإيداع [T367]: معه حيث كان.
_COMMIT_ID = '"workbench.contrib.mihrabCommitBar"'
# وتصديرُ المشروع من تطبيق أندرويد [T402]: معه حيث كان.
_EXPORT_ID = '"workbench.contrib.mihrabExport"'
# ونسخةُ الإعدادات خارج الصفحة [T781]: معه حيث كان.
_MIRROR_ID = '"workbench.contrib.mihrabSettingsMirror"'
_BAR_ROOM = re.compile(r"\.workbenchGrid\.layout\(this\._mainContainerDimension\.width-[\w$]+\(\),this\._mainContainerDimension\.height-[\w$]+\(\)\)")
# والقائمةُ على أندرويد لا يغلقها إغلاقُ لوحة المفاتيح [T394]: شرطُ المنبع ‏`X&&` صار ‏`(X||Y)&&`.
_MENU_KEPT = re.compile(r"\.canRelayout===!1&&!\(\([\w$]+\|\|[\w$]+\)&&")
_WEB_PAGE = ("out", "vs", "code", "browser", "workbench", "workbench.html")
_WEB_BUNDLES = {"_web_dir": ("out", "vs", "code", "browser", "workbench", "workbench.js"),
                "_static_dir": ("out", "vs", "workbench", "workbench.web.main.internal.js")}
_WEB_AGENTS = ("out", "vs", "sessions", "sessions.web.main.internal.js")


@check("وضعُ الهاتف في حزم المتصفّح وحدَها: مرّةً في كلٍّ منها ومعه نسخُ الافتراضات، ولا أثرَ له في سطح المكتب ونافذة الوكلاء [T391]")
def _phone_mode_web_only():
    web = [os.path.join(tree, *_WEB_BUNDLES[name]) for name, tree in (("_web_dir", _web_dir()), ("_static_dir", _static_dir())) if tree]
    static = _static_dir()
    agents = [_AUX_SESSIONS_JS] + ([os.path.join(static, *_WEB_AGENTS)] if static else [])
    for path, want in [(p, 1) for p in web] + [(p, 0) for p in [JS] + agents]:
        assert os.path.isfile(path), f"لا شيفرةَ مجمَّعة: {path}"
        text = _readtext(path)
        got = text.count(_PHONE_ID)
        assert got == want, f"وضعُ الهاتف في {os.path.basename(path)} ×{got} لا ×{want}"
        got = text.count(_SHELL_ID)
        assert got == want, f"قناةُ تطبيق أندرويد في {os.path.basename(path)} ×{got} لا ×{want} [T394]"
        got = text.count(_KEYS_ID)
        assert got == want, f"صفُّ مفاتيح الشيفرة في {os.path.basename(path)} ×{got} لا ×{want} [T363]"
        got = text.count(_NAV_ID)
        assert got == want, f"التنقّلُ السفليّ في {os.path.basename(path)} ×{got} لا ×{want} [T399]"
        got = text.count(_HEAD_ID)
        assert got == want, f"رأسُ الهاتف في {os.path.basename(path)} ×{got} لا ×{want} [T623]"
        got = text.count(_START_ID)
        assert got == want, f"شاشةُ البداية في {os.path.basename(path)} ×{got} لا ×{want} [T404]"
        got = text.count(_STATUS_ID)
        assert got == want, f"صفحةُ الحالة في {os.path.basename(path)} ×{got} لا ×{want} [T623]"
        got = text.count(_STRIP_ID)
        assert got == want, f"شريطُ التحديد في {os.path.basename(path)} ×{got} لا ×{want} [T398]"
        got = text.count(_SUGGEST_ID)
        assert got == want, f"شريطُ الاقتراحات في {os.path.basename(path)} ×{got} لا ×{want} [T408]"
        got = text.count(_PINCH_ID)
        assert got == want, f"التكبيرُ بإصبعين في {os.path.basename(path)} ×{got} لا ×{want} [T407]"
        got = text.count(_NAMES_ID)
        assert got == want, f"اسمُ الزرّ بالضغط المطوّل في {os.path.basename(path)} ×{got} لا ×{want} [T679]"
        got = text.count(_RUN_ID)
        assert got == want, f"زرُّ التشغيل في {os.path.basename(path)} ×{got} لا ×{want} [T365]"
        got = text.count(_COMMIT_ID)
        assert got == want, f"شريطُ الإيداع في {os.path.basename(path)} ×{got} لا ×{want} [T367]"
        got = text.count(_EXPORT_ID)
        assert got == want, f"تصديرُ المشروع في {os.path.basename(path)} ×{got} لا ×{want} [T402]"
        got = text.count(_MIRROR_ID)
        assert got == want, f"نسخةُ الإعدادات في {os.path.basename(path)} ×{got} لا ×{want} [T781]"
        assert not want or _BAR_ROOM.search(text), f"{os.path.basename(path)}: المنضدةُ لا تترك مكانًا لصفّ المفاتيح، فيغطّي آخرَ المحرّر [T363]"
        assert not want or "this._configurationModel=this._configurationModel.merge()" in text, (
            f"{os.path.basename(path)} بلا الرقعة 049: خطُّ الهاتف لا يبلغ الملفَّ المفتوح")
        assert not want or _MENU_KEPT.search(text), f"{os.path.basename(path)}: القائمةُ على أندرويد تُغلق حين تُغلق لوحةُ المفاتيح [T394]"
    if _web_dir():
        page = _readtext(os.path.join(_web_dir(), *_WEB_PAGE))
        assert "interactive-widget=resizes-content" in page, "‏workbench.html بلا interactive-widget: لوحةُ مفاتيح أندرويد تغطّي المؤشّر [T345]"
        assert "_VSCODE_NLS_LANGUAGE = 'ar'" in page and "builtInExtensionsLanguagePackUrlTemplate = baseUrl + '/extensions/language-pack-{language}'" in page, (
            "‏workbench.html لا تعلن العربيّةَ أو لا تقول أين حزمتُها: رسائلُ Git إنجليزيّة [T636]")
        assert os.path.isfile(os.path.join(_web_dir(), "extensions", "language-pack-ar", "package.json")), "خادمُ الويب بلا حزمة العربيّة التي تسمّيها صفحتُه [T636]"
    if not web:
        # غيابُ الشجرتين يقيسه [WEB-01] و[WEB-03]؛ وغيابُ الوضع عن سطح المكتب قِيس أعلاه.
        raise _Skip("لا شجرةَ ويبٍ في هذا البناء — قِيس سطحُ المكتب وحدَه")


# رسالةُ انهيار الصفحة [T169]: مفاتيحُ سطر السبب في وحدة windowImpl المشحونة، كلٌّ بترجمته العربيّة — وجودُها في
# nls.keys.json يثبت أنّ الرقعةَ صُرِّفت، وقالبُ appGoneDetails غائبٌ منها لأنّ الرقعةَ تحذفه.
_CRASH_MODULE = "vs/platform/windows/electron-main/windowImpl"
_CRASH_KEYS = ("appGone", "mihrab.appGoneReason") + tuple("mihrab.goneReason." + r for r in (
    "clean-exit", "abnormal-exit", "killed", "crashed", "oom", "launch-failed", "integrity-failure", "memory-eviction"))

_CRASH_EMBEDDED = ("mihrab.appGoneReason", "appGoneDetailWorkspace", "appGoneDetailEmptyWindow")


def _crash_nls_errors(keys, msgs):
    """ما يخالف العقدَ في الخريطة المشحونة: ‏keys كـnls.keys.json (‏[[الوحدة، [المفاتيح]]…])، و‏msgs المصفوفةُ بترتيبها."""
    if sum(len(ks) for _m, ks in keys) != len(msgs):
        return ["nls.keys.json لا يصف nls.messages.json — لا يُقاس بخريطةٍ لا تطابق"]
    got, i = {}, 0
    for mod, ks in keys:
        for key in ks:
            if mod == _CRASH_MODULE:
                got[key] = msgs[i]
            i += 1
    if not got:
        return [f"لا وحدةَ {_CRASH_MODULE} في nls.keys.json — تغيّر اسمُها"]
    errs = []
    if "appGoneDetails" in got:
        errs.append("قالبُ appGoneDetails باقٍ في الوحدة المشحونة — لم تصل الرقعة")
    for key in _CRASH_KEYS:
        text = got.get(key)
        if text is None:
            errs.append(f"{key} غائبٌ من الوحدة المشحونة — لم تصل الرقعة")
        elif not re.search(r"[؀-ۿ]", text) or re.search(r"[A-Za-z]", text):
            errs.append(f"{key} = «{text}» لم يُخبَز عربيًّا")
    line = got.get("mihrab.appGoneReason", "")
    if line and ("{0}" not in line or "{1}" not in line or "'" in line):
        errs.append(f"سطرُ السبب المخبوز «{line}» لا {{0}} و{{1}} بلا علامات اقتباس")
    if "{" in got.get("appGone", ""):
        errs.append("العنوانُ المخبوز بمعاملات")
    # الأسطرُ الثلاثة مضمَّنةٌ يمينًا (RLE…PDF) لأنّ TaskDialog على ويندوز يرسم الفقرةَ من اليسار، ولا أثرَ للعلامتين في رسالةٍ أخرى.
    for key in _CRASH_EMBEDDED:
        text = got.get(key, "")
        if text[:1] != "\u202b" or text[-1:] != "\u202c":
            errs.append(f"{key} المخبوز {ascii(text[:1])}…{ascii(text[-1:])} بلا RLE وPDF حوله")
    for mark in "\u202b\u202c":
        n = sum(m.count(mark) for m in msgs)
        if n != len(_CRASH_EMBEDDED):
            errs.append(f"{ascii(mark)} وقعت {n} مرّةً في الرسائل المشحونة لا {len(_CRASH_EMBEDDED)}")
    return errs


@check("رسالةُ انهيار الصفحة في الحزمة: مفاتيحُ سطر السبب وكلماتُ Electron الثماني مخبوزةٌ عربيّة، ولا قالبَ appGoneDetails [T169]")
def _crash_reason_shipped():
    keys_path, msgs_path = os.path.join(OUT, "nls.keys.json"), os.path.join(OUT, "nls.messages.json")
    assert os.path.isfile(keys_path) and os.path.isfile(msgs_path), f"لا nls.keys.json أو nls.messages.json في {OUT}"
    errs = _crash_nls_errors(json.loads(_readtext(keys_path)), json.loads(_readtext(msgs_path)))
    assert not errs, "رسالةُ انهيار الصفحة [T169]:\n    " + "\n    ".join(errs)


def terminal_view_condition(js):
    """‏[T343] شرطُ ظهور عرض الطرفيّة في الحزمة: صيغتُه المصغَّرة، أو ‏None إن لم يُوجد وصفٌ واحدٌ بشرط."""
    found = re.findall(r'canToggleVisibility:!0,canMoveView:!0,ctorDescriptor:[^{}]{1,60},windowEnablement:\d,'
                       r'(?:when:([^{}]{1,200}),)?openCommandActionDescriptor:\{id:"workbench\.action\.terminal\.toggleTerminal"', js)
    return found[0] if len(found) == 1 and found[0] else None


def _terminal_view_bundles():
    """كلُّ حزمةٍ مشحونةٍ فيها وصفُ عرض الطرفيّة: المنضدةُ ونافذةُ الوكلاء، وخادمُ الويب والشجرةُ الثابتة إن بُنيا (غيابُهما يقيسه ‏[WEB-01] و[WEB-03])."""
    web, static = _web_dir(), _static_dir()
    return ([JS, _AUX_SESSIONS_JS]
            + ([os.path.join(web, "out", "vs", "code", "browser", "workbench", "workbench.js")] if web else [])
            + ([os.path.join(static, "out", "vs", "workbench", "workbench.web.main.internal.js"),
                os.path.join(static, "out", "vs", "sessions", "sessions.web.main.internal.js")] if static else []))


@check("شرطُ عرض الطرفيّة لا يقرأ مفتاحًا تضبطه خدمتُها وهي تُنشأ، ويُظهر طرفيّةَ الإضافة (034)، في كلّ حزمةٍ مشحونة [T343 · T1164]")
def _terminal_view_condition_shipped():
    for path in _terminal_view_bundles():
        assert os.path.isfile(path), f"لا شيفرةَ مجمَّعة: {path}"
        cond, name = terminal_view_condition(_readtext(path)), os.path.basename(path)
        assert cond, f"المتوقَّع في {name} وصفٌ واحدٌ لعرض الطرفيّة وله شرط، ولم يُوجد — هل سقطت 034، أو تكرّر الوصف، أو تغيّر شكلُه؟"
        # ‏processSupported تضبطه TerminalService في مُنشئها: يظهر العرضُ وهي لم تكتمل فيطلبها، فتدور حتّى يفيض المكدّس.
        # و‏groupCount [T1164] عددُ مجموعات اللوحة، وبلاه تكتب الإضافةُ في طرفيّتها ولا يراها أحدٌ في المتصفّح.
        assert re.fullmatch(r'[\w$]+\.or\([\w$]+\.negate\(\),[\w$]+,[\w$]+\.webExtensionContributedProfile,[\w$]+\.groupCount\)', cond), (
            f"شرطُ عرض الطرفيّة في {name} ليس «سطحُ مكتبٍ، أو خادمٌ متّصل، أو ملفُّ طرفيّةٍ من إضافة، أو طرفيّةٌ في اللوحة»: {cond}")


# ‏[T417 · T418] الرقعةُ 050 كما يُخرجها المصغِّر (قِيست الأنماطُ على حزمة ويبٍ كاملةٍ بالرقعة وبلاها). وأسماءُ الخدمات والأوامر
# وخصائصِها لا يغيّرها المصغِّر، وما عداها يُقرأ بشكله.
_WEB_OPEN_FOLDER = (
    ("زرُّ «فتح المجلد» يختار مجلّدًا حيث لا خادم",
     r'async pickFolderAndOpen\([\w$]+\)\{[^{}]*!this\.environmentService\.remoteAuthority\)return '
     r'this\.commandService\.executeCommand\("setRootFolder"\);throw '),
    ("دخولُ المجلّد بلا خادمٍ لا يطلب نافذة",
     r'fireDidEnterWorkspace\([^()]*\),!this\.environmentService\.remoteAuthority\)return;await this\.hostService\.openWindow\('),
    ("المستكشفُ يظهر بعد فتح مجلّدٍ وبعد إضافته",
     r'\.addFolders\([^;{}]*\(\{uri:[\w$]+\}\)\)\),await (?P<f>[\w$]+)\([\w$]+,[\w$]+\)\).{0,300}?'
     r'\.updateFolders\(0,[^;{}]*\(\{uri:[\w$]+\}\)\)\),await (?P=f)\([\w$]+,[\w$]+\)\)\}\}\);'
     r'async function (?P=f)\((?P<c>[\w$]+),(?P<e>[\w$]+)\)\{[\w$]+&&!(?P=e)\.remoteAuthority&&'
     r'await (?P=c)\.executeCommand\("workbench\.files\.action\.focusFilesExplorer"\)\}'),
    ("الاختصارُ نفسُه بعد أوّل مجلّد",
     r'\.toNegated\(\),[\w$]+\.isEqualTo\("workspace"\)\),keybinding:\{weight:\d+,primary:(\d+),secondary:\[[\w$]+\(\d+,\1\)\]\}'),
    ("التحذيرُ من إغلاق المحرّرات حيث تُغلق وحدَه",
     r'when:[\w$]+\.and\([\w$]+\.has\("editorIsOpen"\),[\w$]+,[\w$]+\.or\('),
    ("المستكشفُ الفارغ بزرّه ومحرّرٌ مفتوح",
     r'when:[\w$]+\.and\([\w$]+\.or\([\w$]+\.has\("editorIsOpen"\)\?\.negate\(\),[\w$]+\.toNegated\(\)\),'),
)
# الشرطُ ثابتٌ باسمٍ يغيّره المصغِّر: يُقرأ اسمُه من تعريفه، ثمّ يُطلب حيث يُستعمل — وجودُ التعريف وحدَه لا يفتح شيئًا.
_WEB_OPEN_FOLDER_WHEN = r'([\w$]+)=[\w$]+\.or\([\w$]+,[\w$]+\.and\([\w$]+,[\w$]+\.notEqualsTo\("workspace"\)\)\)'
_WEB_OPEN_FOLDER_USES = (
    ("الاختصارُ ولوحةُ الأوامر قبل أوّل مجلّد", r'precondition:%s,keybinding:'),
    ("قائمةُ «ملف» قبل أوّل مجلّد", r'order:2,when:%s\}'),
    ("اختصارُ ماك قبل أوّل مجلّد", r'when:[\w$]+\.and\([\w$]+,%s\),primary:void 0,mac:\{primary:'),
)


def _web_bundle_texts():
    """‏[(المسار، النصّ)] لحزمة المحرّر في خادم الويب وفي الشجرة الثابتة، ما بُني منهما؛ ولا شجرةَ = تخطٍّ."""
    web, static = _web_dir(), _static_dir()
    bundles = ([os.path.join(web, "out", "vs", "code", "browser", "workbench", "workbench.js")] if web else []) + (
        [os.path.join(static, "out", "vs", "workbench", "workbench.web.main.internal.js")] if static else [])
    if not bundles:
        raise _Skip("لا شجرةَ ويبٍ مبنيّة — غيابُها يقيسه [WEB-01] و[WEB-03]")
    for path in bundles:
        assert os.path.isfile(path), f"لا شيفرةَ مجمَّعة: {path}"
    return [(path, _readtext(path)) for path in bundles]


@check("فتحُ المجلّد في المتصفّح (050): كلُّ مدخلٍ يفتحه، ويُظهره المستكشف، ولا نافذةَ تُطلب [WEB-06] [T417]")
def _web_open_folder_shipped():
    for path, js in _web_bundle_texts():
        names = re.findall(_WEB_OPEN_FOLDER_WHEN, js)
        name = re.escape(names[0]) if len(names) == 1 else r"(?!)"
        for what, pat in _WEB_OPEN_FOLDER + tuple((w, p % name) for w, p in _WEB_OPEN_FOLDER_USES):
            n = len(re.findall(pat, js))
            assert n == 1, f"{what}: وُجد {n} مرّةً لا مرّةً في {os.path.basename(path)} — سقطت 050، أو تغيّر شكلُ التصغير [T417]"


# ‏[T422 · T423 · T593 · T594] الرقعةُ 056 كما يُخرجها المصغِّر (قِيست على ملفّاتها مصغَّرةً وحدَها): أسماءُ الدوالّ والخصائص باقية.
_WEB_LOCAL_FILES = (
    ("«فتح ملفّ» يفتح نافذةَ الاختيار بلا حوار", r'\.supported\([\w$]+\)\)return this\.uploadAndOpenFiles\(\);', 1),
    ("كلُّ نافذةِ اختيارٍ تقول ما رفضه المتصفّح", r'catch\((?P<e>[\w$]+)\)\{(?:return )?this\.onPickerError\((?P=e)\)\}', 4),
    ("الحفظُ بالتنزيل باسمٍ له امتدادٌ ورسالة", r'return void this\.downloadTextModel\([\w$]+\)', 1),
    ("المجلّدُ المفتوح باسمه", r'!this\.environmentService\.remoteAuthority&&(?P<w>[\w$]+)\.folders\.length===1&&(?P=w)\.configuration&&', 1),
    ("اسمُ المجلّد يتبع المجلّدات", r'\.onDidChangeWorkspaceFolders\(\(\)=>\{[\w$]+\(\),this\.updateWorkspaceTitleCase\(\)\}\)', 1),
    ("المستكشفُ الفارغ بزرّ «فتح ملفّ» حيث لا يُفتح مجلّد",
     r'when:[\w$]+\.and\([\w$]+\.toNegated\(\),[\w$]+\.toNegated\(\)\),group:"2_open"', 1),
)


@check("ملفّاتُ الجهاز في المتصفّح (056): «فتح ملفّ» والحفظُ بالتنزيل ورسائلُهما، واسمُ المجلّد المفتوح [T422] [T423]")
def _web_local_files_shipped():
    for path, js in _web_bundle_texts():
        for what, pat, want in _WEB_LOCAL_FILES:
            n = len(re.findall(pat, js))
            assert n == want, f"{what}: وُجد {n} مرّةً لا {want} في {os.path.basename(path)} — سقطت 056، أو تغيّر شكلُ التصغير [T423]"


# ‏[T450] الرقعةُ 065 كما يُخرجها المصغِّر (قِيست على ملفّها مصغَّرًا وحدَه). وقيمةُ SHUTDOWN قد تُكتب رقمًا أو باسمها.
_WEB_HOST_HOOKS = (
    ("المضيفُ يُسأل قبل فتح الرابط",
     r'setDefaultExternalOpener\(\{openExternal:async (?P<u>[\w$]+)=>\{if\(await this\.browserEnvironmentService\.options\?\.externalURLOpener\?\.openExternal\((?P=u)\)\)return!0;'),
    ("أمرٌ يحفظ الحالةَ الآن",
     r'\.registerCommand\("_workbench\.flushStorage",(?P<a>[\w$]+)=>(?P=a)\.get\([\w$]+\)\.flush\((?:1|[\w$]+\.SHUTDOWN)\)\)'),
)


def _once_each(texts, parts, patch, task):
    for path, js in texts:
        for what, pat in parts:
            got = len(re.findall(pat, js))
            assert got == 1, f"{what} في {os.path.basename(path)}: {got} لا 1 — سقطت {patch}، أو تغيّر شكلُ التصغير [{task}]"


@check("خطّافاتُ المضيف في المتصفّح (065): الرابطُ يُعرض على المضيف، والحالةُ تُحفظ بأمر، في حزمتَي المتصفّح [T450]")
def _web_host_hooks_shipped():
    _once_each(_web_bundle_texts(), _WEB_HOST_HOOKS, "065", "T450")


# ‏[T450] الرقعةُ 066 كما يُخرجها المصغِّر في حزمةٍ كاملةٍ بناها esbuild من المصدر: في النافذة، وفي عامل الإضافات. والعددُ لكلّ جزءٍ واحد.
_WEB_RESOURCE_SCHEME = (
    ("المخطَّطُ يُفحص قبل أن يدخل في سياسة الأمان", r'\.test\((?P<s>[\w$]+)\)\|\|(?P=s)===[\w$]+\.http\|\|(?P=s)===[\w$]+\.https\|\|(?P=s)===[\w$]+\.file\)throw new Error\(`Webview resources cannot be served from'),
    ("سياسةُ الأمان بالمخطَّط", r"return`'self' \$\{[\w$]+\.scheme\}://\*\.\$\{[\w$]+\}`"),
    ("وعنوانٌ حُوِّل من قبلُ لا يُحوَّل ثانية",
     r'(?P<w>[\w$]+)\.isServedByHost&&(?P<r>[\w$]+)\.scheme===(?P=w)\.scheme&&(?P=r)\.authority\.endsWith\(`\.\$\{[\w$]+\}`\)'),
)
_WEB_RESOURCE_WINDOW = _WEB_RESOURCE_SCHEME + (
    ("النافذةُ تأخذ المخطَّط", r'this\.configuration\.webviewResourceProvider&&[\w$]+\.setScheme\(this\.configuration\.webviewResourceProvider\.scheme\)'),
    ("وترسله إلى عامل الإضافات", r'webviewResourceScheme:(?P<w>[\w$]+)\.isServedByHost\?(?P=w)\.scheme:void 0'),
    ("والمضيفُ يأخذ معرّفَ الصفحة وجذورَها لحظةَ السؤال",
     r'(?P<p>[\w$]+)=this\._environmentService\.options\?\.webviewResourceProvider[;,](?:if\()?(?P=p)(?:&&|\))[\w$]+\.add\((?P=p)\.registerWebview\([\w$]+,\(\)=>[\w$]+\.contentOptions\.localResourceRoots\?\?\[\]\)\)'),
    ("والإطارُ بلا عاملِ خدمة", r'\(this\._options\.disableServiceWorker\|\|[\w$]+\.isServedByHost\)'),
    ("وإضافةٌ على المخطَّط تُقرأ", r'(?P<w>[\w$]+)\.isServedByHost(?:&&|\)(?:\{)?)this\._register\(this\._fileService\.registerProvider\((?P=w)\.scheme,'),
    ("ومعرّفُ مخرجات الدردشة عشوائيّ", r'renderOutputPart:async\([^()]*\)=>\{(?:let|const) (?P<h>[\w$]+)=[\w$]+\(\)[;,](?:return )?this\._mainThreadWebview\.addWebview\((?P=h),'),
    ("وصفحةُ الدفتر تجلب من المضيف", r'connect-src https:\$\{[\w$]+\(\)\};'),
    ("وصورُ جولة الترحيب وفيديوهاتُها في سياستها", r"default-src 'none'; \$\{[\w$]+\}\$\{(?P<h>[\w$]+)\(\)\}; media-src https:\$\{(?P=h)\(\)\};"),
    ("وفيديو الجولة وحدَه", r"img-src https:\$\{(?P<h>[\w$]+)\(\)\}; media-src https:\$\{(?P=h)\(\)\};"),
    ("والمنقّي يُبقي صورَ الجولة", r'allowedMediaProtocols:(?P<w>[\w$]+)\.isServedByHost\?\{override:\[[\w$]+\.http,[\w$]+\.https,(?P=w)\.scheme\]\}:void 0'),
)
_WEB_RESOURCE_WORKER = _WEB_RESOURCE_SCHEME + (
    ("العاملُ يأخذ المخطَّطَ قبل أن تُنشأ صفحة",
     r'(?P<d>[\w$]+)\.webviewResourceScheme&&[\w$]+\.setScheme\((?P=d)\.webviewResourceScheme\)[;,](?:(?:let|const) )?[\w$]+=[\w$]+\.set\([\w$]+\.ExtHostWebviews,'),
    ("والمعرّفُ في عنوان ما يطلبه من المضيف", r'\.isServedByHost\|\|(?P<u>[\w$]+)===[\w$]+\?(?P=u):(?P=u)\.with\(\{authority:`\$\{this\.#[\w$]+\}\.\$\{(?P=u)\.authority\}`\}\)'),
)


def _web_worker_texts():
    """‏[(المسار، النصّ)] لعامل الإضافات في خادم الويب وفي الشجرة الثابتة، ما بُني منهما؛ ولا شجرةَ = تخطٍّ."""
    roots = [d for d in (_web_dir(), _static_dir()) if d]
    if not roots:
        raise _Skip("لا شجرةَ ويبٍ مبنيّة — غيابُها يقيسه [WEB-01] و[WEB-03]")
    paths = [os.path.join(d, "out", "vs", "workbench", "api", "worker", "extensionHostWorkerMain.js") for d in roots]
    for path in paths:
        assert os.path.isfile(path), f"لا عاملَ إضافات: {path}"
    return [(path, _readtext(path)) for path in paths]


@check("مواردُ صفحات الإضافات من المضيف (066): في حزمتَي المتصفّح [T450]")
def _web_resource_window_shipped():
    _once_each(_web_bundle_texts(), _WEB_RESOURCE_WINDOW, "066", "T450")


@check("مواردُ صفحات الإضافات من المضيف (066): في عامل الإضافات في شجرتَي المتصفّح [T450]")
def _web_resource_worker_shipped():
    _once_each(_web_worker_texts(), _WEB_RESOURCE_WORKER, "066", "T450")


# ‏[T451] الرقعةُ 064 كما يُخرجها المصغِّر (قِيست على ملفّها مصغَّرًا وحدَه): أسماءُ الدوالّ والحقل باقية.
_WEB_RESERVED = (
    ("القائمةُ تُقرأ من ملفّ المنتج", r'this\.reservedExtensionIds=new Set\([\w$]+\.reservedExtensionIds\?\.map\(', 1),
    ("التثبيتُ يُرفض من السوق ومن عنوان", r'this\.assertNotReserved\([\w$]+\.identifier\)', 2),
    ("والاسمُ من ملفّ الترجمة يُرفض", r'this\.reservedExtensionIds\.size>0&&[\w$]+\.includes\("%"\)', 1),
    ("والمحفوظُ من قبلُ لا يُقرأ", r'if\(this\.isReserved\([\w$]+\.identifier\)\)\{', 1),
    ("الهويّةُ المحسوبة تغلب بيانَ الإضافة", r'return\{\.\.\.[\w$]+\.manifest,id:[\w$]+,identifier:new [\w$]+\(', 1),
    ("وإضافةٌ من مجلّد المشروع لا تدخل بمعرّفٍ محجوز", r'!([\w$]+)\.isBuiltin&&!\1\.isUserBuiltin&&this\._productService\.reservedExtensionIds\?\.some\(', 1),
)


@check("المعرّفاتُ المحجوزة في المتصفّح (064): لا تأخذ إضافةٌ مكانَ إضافةٍ لنا في حزمتَي المتصفّح [T451]")
def _web_reserved_shipped():
    for path, js in _web_bundle_texts():
        for what, pat, want in _WEB_RESERVED:
            got = len(re.findall(pat, js))
            assert got == want, f"{what} في {os.path.basename(path)}: {got} لا {want} — سقطت 064، أو تغيّر شكلُ التصغير [T451]"


# ‏[SEC-2] الرقعةُ 084، ومعها ما في 064 من extensions.ts: قِيس على حزمٍ مبنيّةٍ أنّ الدالّتين في حزمتَي المكتب، والثانيةَ وحدَها في الخادم.
_EXTENSION_IDENTITY = _WEB_RESERVED[4][1]


@check("هويّةُ الإضافة (084): في حزمتَي المكتب وفي الخادم [SEC-2]")
def _extension_identity_shipped():
    web = _web_dir()
    for path, want in [(JS, 2), (_AUX_SESSIONS_JS, 2)] + ([(os.path.join(web, "out", "server-main.js"), 1)] if web else []):
        assert os.path.isfile(path), f"لا شيفرةَ مجمَّعة: {path}"
        got = len(re.findall(_EXTENSION_IDENTITY, _readtext(path)))
        assert got == want, f"هويّةُ الإضافة في {os.path.basename(path)}: {got} لا {want} — سقطت 084 أو 064، أو تغيّر شكلُ التصغير [SEC-2]"


# ‏[T622] الرقعةُ 053: المقبسُ يُسلّم رسائلَ الخادم بايتات. وسطرُها يلي في المُنشئ سطرَ التشخيص، ونصُّه لا يغيّره المصغِّر.
_SOCKET_BYTES = re.compile(r'\{type:"BrowserWebSocket",url:[\w$]+\}\)[,;]\s*this\._socket\.binaryType="arraybuffer"')
_SOCKET_DELIVERS = re.compile(r'this\._socketMessageListener=\(?([\w$]+)\)?=>\{\s*this\.traceSocketEvent\("read",\1\.data\)[,;]\s*this\._onData\.fire\(\1\.data\)')


@check("رسائلُ الخادم تصل الصفحةَ بايتاتٍ، ولا تُقرأ واحدةً بعد واحدة (053) [T622]")
def _socket_bytes_shipped():
    web = [os.path.join(tree, *_WEB_BUNDLES[name]) for name, tree in (("_web_dir", _web_dir()), ("_static_dir", _static_dir())) if tree]
    for path in [JS] + web:
        assert os.path.isfile(path), f"لا شيفرةَ مجمَّعة: {path}"
        text = _readtext(path)
        for what, pattern in (("استقبالُ البايتات", _SOCKET_BYTES), ("تسليمُ الرسالة في الحال", _SOCKET_DELIVERS)):
            n = len(pattern.findall(text))
            assert n == 1, f"{what} في {os.path.basename(path)} ×{n} لا ×1 — سقطت 053، أو تغيّر شكلُ التصغير"


# ‏[T658] لكلّ علامة تبويبٍ معرّفُها: ما يصل الحزمةَ من ‏patch_web_tabs.py. والأسماءُ المحلّيّة يغيّرها التصغير.
_WEB_TABS = (
    ("المعرّفُ يُحجز في أوّل الإقلاع", r'=await [\w$]+\(this\.resolveWorkspace\(\)\)', 1),
    ("النافذةُ الجديدة بالملفّ المطلوب ولو كان الافتراضيّ [T442]", r'([\w$]+)&&[\w$]+\.push\(\["profile",\1\.name\]\)', 1),
    ("نصوصُ العلامات المغلقة تعود", r'"workbench\.contrib\.mihrabTabRecovery"', 1),
    ("مجلّدٌ اختير وأُنهيت الصفحةُ معه يُقال عند الإقلاع [T776]", r'"workbench\.contrib\.mihrabFolderPickLost"', 1),
    ("العلامةُ باقيةٌ ما دام منتقي المجلّد مفتوحًا [T776]", r'\.during\(\(\)=>[\w$]+\.showDirectoryPicker\(', 1),
    ("القفلُ باسم العلامة", r'"mihrab\.tab\."', 1),
    ("ما كُتب يُنسخ حين تُخفى الصفحة", r'\.document\.visibilityState==="hidden"&&this\.backupNow\(\)', 1),
)


@check("لكلّ علامة تبويبٍ في المتصفّح نصوصُها غيرُ المحفوظة، وما أُغلق منها يعود [T658]")
def _web_tabs_shipped():
    for path, js in _web_bundle_texts():
        for what, pat, want in _WEB_TABS:
            got = len(re.findall(pat, js))
            assert got == want, f"{what}: وُجد {got} مرّةً لا {want} في {os.path.basename(path)} — سقط patch_web_tabs.py، أو تغيّر شكلُ التصغير [T658]"


# ‏[T662] الرقعةُ 062 كما يُخرجها المصغِّر (قِيست على ملفّها مصغَّرًا وحدَه): أسماءُ الخصائص باقية، ولا شيءَ منها في حزمة 1.143.18359. وتُقاس في حزمتَي
# المتصفّح لا في سطح المكتب: هناك كروم، والرقعةُ لا تعمل فيه.
_WEB_OVERLAY = (
    ("مكانُ الصفحة يُقاس عند كلّ إطار رسم", r'this\._manualSyncFrame\.clear\(\),this\._syncWithAnchors\(\),this\._updateManualSync\(\)', 1),
    ("والقياسُ يبدأ حين توضع الصفحة", r'this\._updateZIndex\([\w$]+\),this\._manualAnchorSync&&this\._startManualSync\(', 1),
    ("والقيمُ تُقرأ قبل أوّل كتابة", r'=parseFloat\((?P<c>[\w$]+)\.left\)\+[\w$]+,[\w$]+=parseFloat\((?P=c)\.top\)\+[\w$]+,[\w$]+=parseFloat\((?P=c)\.width\)\+', 1),
)


@check("صفحاتُ الإضافات في سفاري (062): يُقاس مكانُها في حزمتَي المتصفّح [T662]")
def _web_overlay_shipped():
    for path, js in _web_bundle_texts():
        for what, pat, want in _WEB_OVERLAY:
            n = len(re.findall(pat, js))
            assert n == want, f"{what} في {os.path.basename(path)}: {n} مرّةً لا {want} — سقطت 062، أو تغيّر شكلُ التصغير [T662]"


# ‏[T171] فرعُ ‏auto في ‏updateSystemColorTheme كما يُخرجه المصغِّر (‏mainImpl.js في 1.143.18245): الثوابتُ مدمَجةٌ سلاسل
# (‏`case"vs-dark":`)، والمتغيّرُ قبل ‏`.nativeTheme` يتغيّر كلَّ بناء. وقد يدمج المصغِّرُ حالتين بجسمٍ واحد (‏`case"a":case"b":`)، فتُقرأ كذلك.
_HC_AUTO = re.compile(r'case"auto":switch\(this\.stateService\.getItem\((?:"theme"|[\w$]+)\)\?this\.getStoredBaseTheme\(\):this\.getPreferredBaseTheme\(\)\?\?this\.getStoredBaseTheme\(\)\)\{(.*?)\}break;')
_HC_CASES = re.compile(r'((?:case"[\w-]+":)+)[\w$]+\.nativeTheme\.themeSource="(\w+)";break;')


def _hc_auto_sources(mj):
    """‏{السمة: themeSource} في كلّ فرع ‏auto بالحزمة، و‏default بمفتاح ‏`*`: قائمةٌ بعدد الفروع، فالمكرَّرُ يُرى."""
    out = []
    for m in _HC_AUTO.finditer(mj):
        body, got = m.group(1), {}
        for c in _HC_CASES.finditer(body):
            for k in re.findall(r'case"([\w-]+)":', c.group(1)):
                got[k] = c.group(2)
        d = re.search(r'default:[\w$]+\.nativeTheme\.themeSource="(\w+)"$', body)
        got["*"] = d.group(1) if d else None
        out.append(got)
    return out


@check("«زيادة التباين» على ماك: في الحزمة أدواتُ النظام بلون السمة الظاهرة، والعائلةُ محفوظة [T171 · T336 · T337]")
def _hc_system_theme_shipped():
    main = _bundle_pair(("mainImpl.js",))
    assert os.path.isfile(main), f"لا شيفرةَ للعمليّة الرئيسة: {main}"
    mj = open(main, encoding="utf-8", errors="replace").read()
    got = _hc_auto_sources(mj)  # كلُّ فرعٍ لا أوّلُها
    want = [{"vs": "light", "vs-dark": "dark", "hc-black": "dark", "hc-light": "light", "*": "system"}]
    assert got == want, (f"فرعُ auto في mainImpl.js {got} لا {want} — لم تصل رقعةُ build/patch_hc_system_theme.py، "
                         "أو تغيّر شكلُ التصغير")
    n = len(re.findall(r"dark:this\.mihrabHighContrastDark\?\?", mj))
    assert n == 1, f"العائلةُ المحفوظة تُقرأ في {n} موضعٍ من mainImpl.js لا واحد [T337]"


# ‏[T187] في الحزمة: خلفيّةُ النافذة الأولى في العمليّة الرئيسيّة، وجدولا الألوان في الواجهة. والألوانُ من ملفَّي السمتين.
@check("أوّلُ تشغيل: ألوانُ سمتَي محراب في الحزمة قبل أن تُقرأ السمة [T187 · T756]")
def _first_launch_colours_shipped():
    main = _bundle_pair(("mainImpl.js",))
    assert os.path.isfile(main), f"لا شيفرةَ للعمليّة الرئيسة: {main}"
    mj, wj = _readtext(main), _readtext(JS)
    for kind in ("dark", "light"):
        with open(os.path.join(ROOT, "extensions", "mihrab-themes", "themes", f"mihrab-{kind}-color-theme.json"), encoding="utf-8") as f:
            colors = json.load(f)["colors"]
        bg = colors["editor.background"]
        assert re.search("[\"'`]" + bg + "[\"'`]", mj), f"خلفيّةُ النافذة الأولى {bg} ({kind}) ليست في mainImpl.js — سقط build/patch_first_launch_look.py"
        assert re.search("[\"'`]editor\\.background[\"'`]:[\"'`]" + bg + "[\"'`]", wj), f"جدولُ ألوان السمة ({kind}) ليس في حزمة الواجهة — سقط build/patch_first_launch_look.py"
    # ‏[T849] والتخطيطُ الأوّل: جدولُ افتراضات القشرة حيث لا افتراضاتٍ محفوظة.
    n = len(re.findall(r'["\'`]workbench\.sideBar\.location["\'`]:["\'`]right["\'`]', wj))
    assert n == 1, f"افتراضُ الشريط الجانبيّ يمينًا في {n} موضعٍ من حزمة الواجهة لا واحد — سقط build/patch_first_launch_look.py [T849]"


def main():
    print("═══ L2: تأكيدات الحزمة المشحونة ═══")
    packaged = os.path.isdir(OUT)
    if not packaged and not os.path.isfile(JS):
        print(f"  ⏭️  لا مخرَج بناء ({OUT}) ولا ناتج تصغير ({MIN_OUT}) — تخطٍّ "
              f"(شغّل build/build.sh أوّلًا).")
        return 0
    failed = 0
    skipped = 0
    ran = 0        # ما جرى فعلًا — لا ما كان يمكن أن يجري
    if not packaged:
        # وضعٌ جزئيّ **مُعلَن**: العلامات تُفحَص على ناتج التصغير (المكافئ بايتيًّا)، وفحوص
        # الحزمة (exe/أصول/امتدادات) تُتخطّى صراحةً. لا ندّعي تغطيةً لم تجرِ.
        print(f"  ⏭️  لا حزمة مُغلَّفة — العلامات تُفحَص على {os.path.relpath(MIN_OUT, ROOT)} "
              f"(نسخة حرفيّة منه في الحزمة)، وفحوص الأصول/exe متخطّاة.")
        for name, fn, _wo in _checks:
            # استثناءٌ مُعلَن: فحوصُ شجرة الويب لا تقرأ `$APP_DIR` إطلاقًا، فربطُها
            # ببوّابةِ «حزمةٌ مكتبيّةٌ مُغلَّفة» يُسكِتها بلا سبب — وهو ما كان يقع على
            # لينكس حيث تُبنى شجرةُ الويب المنشورة.
            if "[WEB-01]" in name or "[WEB-03]" in name or "[WEB-06]" in name:
                try:
                    fn(); ran += 1; print(f"  ✅ {name}")
                except _Skip as e:
                    skipped += 1; print(f"  ⏭️  {name} — {e}")
                except Exception as e:  # noqa: BLE001
                    ran += 1; failed += 1; print(f"  ❌ {name}: {e}")
                continue
            print(f"  ⏭️  {name} — يحتاج حزمة مُغلَّفة.")
    else:
        for name, fn, win_only in _checks:
            if win_only and not _IS_WIN:
                skipped += 1
                print(f"  ⏭️  {name} — يخصّ ويندوز ({_platform.system()}).")
                continue
            try:
                fn()
                ran += 1
                print(f"  ✅ {name}")
            except _Skip as e:
                skipped += 1
                print(f"  ⏭️  {name} — {e}")
            except Exception as e:  # noqa: BLE001
                ran += 1
                failed += 1
                print(f"  ❌ {name}: {e}")
    for desc, path, needle, minc in BUNDLE_MARKERS:
        c = _count(path, needle)
        if c is None:
            failed += 1
            print(f"  ❌ {desc}: ملفّ الحزمة مفقود ({os.path.basename(path)})")
        elif c >= minc:
            print(f"  ✅ {desc} (×{c})")
        else:
            failed += 1
            print(f"  ❌ {desc}: «{needle}» غائب عن الحزمة (سقط في التحزيم/التصغير؟)")
    # العدُّ من الواقع لا من النيّة: `len(_checks)` كان يَعِد بفحوصٍ لم تُشغَّل أصلًا
    # في الوضع غير المُغلَّف، ويطرح المتخطَّى منها فيختلّ الطرفان معًا.
    n = ran + len(BUNDLE_MARKERS)
    _sk = f" · {skipped} متخطًّى بسببٍ معلَن" if skipped else ""
    print(f"─── {n - failed}/{n} نجحت{_sk} ───")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
