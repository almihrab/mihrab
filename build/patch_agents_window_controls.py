#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مكانُ أزرار النظام في نافذة الوكلاء، في الجهة التي يرسمها فيها [GLS-01 · T289] — الطبقة 3.

## المشكلة (قِيست على ويندوز 11 (26200، arm) و2025، وmacOS 15 و26)

نافذةُ الوكلاء لها نسختُها من شريط العنوان (‏src/vs/sessions)، وصفحتُها من اليسار إلى اليمين. والنظامُ يرسم أزرارَه فوقها:

‏(١) ماك والنظامُ عربيّ: الإشاراتُ **يمينًا** (‏x≈999 من ‎1024‎)، فوق زرَّي اللوحة والشريط الثانويّ، والمكانُ
    محجوزٌ يسارًا (‎70px‎). والسببُ ما في build/patch_mac_traffic_lights.py: ‏`Intl.Locale.textInfo` غائبةٌ في
    Electron 43 والموجودُ ‏`getTextInfo()`. وهذا هو الافتراض، لا خيارٌ يختاره المستخدم.
‏(٢) ويندوز بأزرار النظام (‏`window.controlsStyle: native`) والواجهةُ عربيّة: الأزرارُ **يسارًا** فوق زرّ الشريط
    الجانبيّ، والمكانُ محجوزٌ يمينًا (‎138px‎). أمّا الأزرارُ التي يرسمها محراب (الافتراض) فداخلَ الصفحة، ولا عيبَ فيها.

## الحلّ

  • ماك: جهةُ الكتابة من ‏`getTextInfo()`، ومن ‏`textInfo` إن غابت. وحين تكون الإشاراتُ يمينًا تُضاف الحاويةُ في
    ‏`.titlebar-right` بعرض ‎74px‎، و‎78‎ في نافذتها الثانويّة: ليس فيها حشوةُ الـ‎4px‎ الآتية. وحشوةُ المنبع ‎4px‎ بين حافّة النافذة والحاوية، و‎8px‎ بين الحاوية والأزرار، فأقربُ زرٍّ إلى
    الإشارات يبدأ عند ‎86‎ من الحافّة. والإشاراتُ تنتهي في هذه النافذة عند ‎65‎ على macOS 15 و‎72‎ على 26 (قِيس من إطارات
    النظام)، فالفسحةُ ‎21‎ و‎14‎، كما في المنبع بنظامٍ إنجليزيّ [T611]. وليست كالنافذة الرئيسة:
    المنبعُ يحسب هنا إزاحةَ الإشارات الأفقيّة من ارتفاع ‎35px‎ ثابتًا أيًّا كان ارتفاعُ الشريط، فتقع أقربَ إلى الحافّة.
  • ويندوز ولينكس: حاويةٌ في كلّ جهةٍ بعرض ما يحجزه النظامُ فيها (‏`env(titlebar-area-*)`). والمنبعُ يفعل هذا على لينكس وحدَه وبلا تصحيح
    التصغير، فيزيد المحجوزُ كلّما صُغِّرت الواجهة [T621]. فالجهةُ
    من النظام نفسِه لا من تخمين اللغة، وتصحّ لو تغيّرت الجهةُ أو العرضُ بعد الفتح. وعند تصغير الواجهة (zoom أقلّ من 1)
    يعاكس المنبعُ التصغيرَ في شريط العنوان كلِّه (‏`counter-zoom`) فيكبر العرضُ
    بمقلوب معامل التصغير فوق ما يأخذه النظام، فيُضرب في `min(1, --zoom-factor)`.
    وإن غاب متغيّرُ النظام بقي ‎138px‎ يمينًا (بلا تصحيح التكبير الذي في قاعدة المنبع)، ولا يغيب مع أزرار النظام: هما من الطبقة نفسِها.

## الحدود

- الأنماطُ في السطر نفسِه لا في ورقة: ورقةُ الاتّجاه لا تُحقَن في حزمة الوكلاء (‏build/patch_sessions_identity.py يحقن
  ورقةَ الهويّة وحدَها)، وقاعدةُ المنبع لويندوز (‎138px‎) أعلى تخصيصًا من صنفٍ واحد.
- حاويةُ ماك فارغةٌ ولا تُحفَظ في ‏`windowControlsContainer`، وتختفي في الشاشة الكاملة بقاعدة المنبع
  (‏`.monaco-workbench.fullscreen .part.titlebar .window-controls-container`)، ولا تنكمش في نافذةٍ ضيّقة بقاعدته أيضًا
  (‏`flex-shrink: 0`): ورقةُ شريط عنوان المنضدة مستوردةٌ في نافذة الوكلاء. وتبقى في تخطيط الهاتف (‏`phone-layout`)، لأنّ النظامَ
  ما زال يرسم الإشارات، والمنبعُ يخفي فيه حاويةَ اليسار وحدَها.
- فرعُ ماك يسبق فرعَ المنبع لبقيّة الأنظمة. فإن أضاف المنبعُ يومًا معالجتَه للإشارات يمينًا حجبها هذا الفرعُ والمرساةُ مطابقة:
  يُحذف حينئذٍ.
- ‏sidebarPart.ts يضيف في المنبع فسحةً لماك في عنوان الشريط الجانبيّ، ولم تظهر في الصفحة المقيسة (الشريطُ بعرض النافذة
  كلّها فوقه)، فلا تُمسّ.
- اتّجاهُ نافذة الوكلاء نفسُه (يمينيّةٌ كالمحرّر) مؤجَّلٌ في مسارٍ مستقلّ. فإن صارت يمينيّةً انقلب معنى
  ‏`.titlebar-left` و‏`.titlebar-right` فيها ووجبت مراجعةُ هذا المرقِّع.

كلُّ مرساةٍ تقع مرّةً واحدة وإلّا يفشل البناء. ومُرقَّعٌ سلفًا يُتخطّى. يتبع نهاياتِ الملفّ [CRLF-01]. كتابةٌ ذرّيّة.
الاستعمال: python patch_agents_window_controls.py <مسار src/vs/sessions/browser/parts/titlebarPart.ts>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-agents-window-controls"

# (المرساة، الاستبدال). التعليقاتُ المُدرَجة ASCII (فحصُ hygiene في المنبع).
EDITS = [
    ("\t\t\t\tconst textInfo = (localeInfo as { textInfo?: { direction?: string } }).textInfo;\n",
     "\t\t\t\t// " + MARK + ": Electron 43 has no Intl.Locale.textInfo, only getTextInfo().\n"
     "\t\t\t\tconst mihrabLocale = localeInfo as { textInfo?: { direction?: string }; getTextInfo?(): { direction?: string } };\n"
     "\t\t\t\tconst textInfo = mihrabLocale.getTextInfo?.() ?? mihrabLocale.textInfo;\n"),
    ("\t\t\t} else if (getWindowControlsStyle(this.configurationService) === WindowControlsStyle.HIDDEN) {\n",
     "\t\t\t} else if (isMacintosh && isNative) {\n"
     "\t\t\t\t// " + MARK + ": macOS draws the traffic lights on the right when the system language is right-to-left.\n"
     "\t\t\t\t// The layout actions add 8px after this container. An auxiliary window lacks the 4px inset of the main one.\n"
     "\t\t\t\tappend(this.rightContent, $('div.window-controls-container')).style.width = this.getId() === Parts.TITLEBAR_PART ? '74px' : '78px';\n"
     "\t\t\t} else if (getWindowControlsStyle(this.configurationService) === WindowControlsStyle.HIDDEN) {\n"),
    ("import { isLinux, isMacintosh, isWeb, isNative, platformLocale } from", "import { isMacintosh, isWeb, isNative, platformLocale } from"),
    ("\t\t\t\t\tif (isWeb || isLinux) {\n"
     "\t\t\t\t\t\tappend(primaryWindowControlsLocation === 'left' ? this.rightContent : this.leftContent, $('div.window-controls-container.wco-enabled'));\n"
     "\t\t\t\t\t}\n",
     "\t\t\t\t\tif (isWeb) {\n"
     "\t\t\t\t\t\tappend(primaryWindowControlsLocation === 'left' ? this.rightContent : this.leftContent, $('div.window-controls-container.wco-enabled'));\n"
     "\t\t\t\t\t} else {\n"
     "\t\t\t\t\t\t// " + MARK + ": Windows draws its controls on the left when the display language is right-to-left, Linux where the desktop puts them.\n"
     "\t\t\t\t\t\t// Reserve on each side what the system overlay really takes there. Below 100% zoom the title bar is\n"
     "\t\t\t\t\t\t// counter-zoomed while env() stays in page pixels, so scale it back.\n"
     "\t\t\t\t\t\tthis.windowControlsContainer.style.width = 'calc((100vw - env(titlebar-area-width, calc(100vw - 138px)) - env(titlebar-area-x, 0px)) * min(1, var(--zoom-factor, 1)))';\n"
     "\t\t\t\t\t\tappend(this.leftContent, $('div.window-controls-container.wco-enabled')).style.width = 'calc(env(titlebar-area-x, 0px) * min(1, var(--zoom-factor, 1)))';\n"
     "\t\t\t\t\t}\n"),
]


def fail(msg):
    print("⚠️ " + msg, file=sys.stderr)
    return 1


def main(path):
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        return fail("تعذّر فتح " + path + ": " + str(e))
    if MARK in text:
        print("مُرقَّع مسبقًا — تخطٍّ.")
        return 0
    nl = "\r\n" if "\r\n" in text else "\n"
    for anchor, replacement in EDITS:
        a = anchor.replace("\n", nl)
        n = text.count(a)
        if n != 1:
            return fail("مرساةٌ وقعت " + str(n) + " مرّةً لا 1 — تغيّر المنبع: " + anchor.strip()[:90])
        text = text.replace(a, replacement.replace("\n", nl))
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        os.replace(tmp, path)
    except OSError as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        return fail("تعذّر كتابة " + path + ": " + str(e))
    print("✅ نافذةُ الوكلاء تحجز مكانَ أزرار النظام في الجهة التي يرسمها فيها.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_agents_window_controls.py <مسار src/vs/sessions/browser/parts/titlebarPart.ts>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
