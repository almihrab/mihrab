#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مكانٌ لإشارات المرور في شريط العنوان على ماك [MAC-01] — الطبقة 3.

## المشكلة (قِيست على macOS 15.8 بالإصدار 1.143.18359)

أزرارُ نافذة ماك (الإغلاقُ والتصغيرُ والتكبير) يرسمها النظامُ فوق صفحتنا، ‎[16, 72]‎ من حافّة النافذة والشريطُ
بارتفاع ‎48‎. فوقعت على
أيقونات التخطيط وغطّتها. والسببان:

‏(١) المنبعُ لا يحجز لها مكانًا حين تكون يسارًا: يسارُ الشريط عنده فارغ. وفي قشرتنا اليمينيّة ‏`.titlebar-right`
    هو الذي يقع يسارًا، وفيه شريطُ أدوات التخطيط.
‏(٢) حين تكون لغةُ النظام عربيّةً ينقلها ماك إلى **اليمين** (قِيس: الإغلاقُ عند ‎[992, 1008]‎ من ‎1024‎). والمنبعُ يقصد أن
    يعرف ذلك من ‏`Intl.Locale.textInfo`، وهي غائبةٌ في ‏Electron 43.7.7 (قِيس: ‏`undefined`) والموجودُ ‏`getTextInfo()`
    — فيظنّها يسارًا دائمًا.

## الحلّ

  • جهةُ الكتابة من ‏`getTextInfo()`، ومن ‏`textInfo` إن غابت.
  • وعلى ماك (التطبيق لا الويب) تُضاف حاويةُ الأزرار (‏`.window-controls-container`، عرضُها في المنبع ‎70px‎، و‎78px‎ على
    macOS 26 في patches/mihrab-rtl.css القاعدة 50 و [MAC-04]، وتُخفى في الشاشة الكاملة) في **الجهة الفيزيائيّة** التي فيها
    الإشارات: ‏`.titlebar-right` إن كانت يسارًا، وإلّا ‏`.titlebar-left`.
    المنضدةُ يمينيّةٌ دائمًا أيًّا كانت لغةُ الواجهة (‏build/patch_workbench_rtl.py)، فلا شرطَ بالاتّجاه.

وما بقي (إزاحةُ المنبع ‎8px‎ لشريط الأدوات، والفسحةُ بعد الحاوية، وسحبُ النافذة منها، وجهةُ الحبّة الزجاجيّة) أنماطٌ في patches/mihrab-rtl.css، القاعدة 50.

## الحدود

- الحاويةُ فارغةٌ ولا تُحفَظ في ‏`windowControlsContainer`: لا يرسم المحرّرُ فيها أزرارًا على ماك.
- الجهةُ من اللغة الأولى للتطبيق عند ماك، كالمنبع، وهي لغةُ النظام ما لم تُخصَّ للتطبيق لغة. ومحرابٌ يخصّ نفسَه بالعربيّة
  على نظامٍ غيرِ عربيّ (‏build/patch_mac_app_language.py [T313])، فتنتقل الإشاراتُ يمينًا، وقيست في الجهة المحسوبة: الإغلاقُ
  عند ‎992‎ من نافذةٍ عرضُها ‎1024‎ على 15 ARM، و‎991‎ على 26 (التشغيلة 52078669071).
- صنفُ ‏`fullscreen` في النافذة المساعدة يتبع الرئيسيّة (المنبع): فإن كانت الرئيسيّةُ وحدَها في الشاشة الكاملة سقط الحجزُ في
  المساعدة، وإن كانت المساعدةُ وحدَها بقي فارغًا.
- قِيس في النافذة الرئيسيّة على macOS 15.8، وعلى 26 (إشاراتُه أكبر، فحاويتُه ‎78px‎ [MAC-04]) والإشاراتُ يمينًا: بين ‎945‎
  و‎1007‎ في حاويةٍ من ‎930‎ إلى ‎1008‎ (التشغيلة 52078669071). ولم تُقَس النوافذُ المساعدة حيًّا.
- التكبير: الإشاراتُ بنقاط الشاشة وعرضُ الحاوية بنقاط CSS، فلا يطابقها تمامًا في نافذةٍ مكبَّرة (لم يُقَس). والمنبعُ كذلك
  (‎70px‎ ثابتة).
- نافذةُ الوكلاء لها نسختُها من هذه الشيفرة (‏src/vs/sessions)، ومرقِّعُها build/patch_agents_window_controls.py.

كلُّ مرساةٍ تقع مرّةً واحدة وإلّا يفشل البناء. ومُرقَّعٌ سلفًا يُتخطّى. يتبع نهاياتِ الملفّ [CRLF-01]. كتابةٌ ذرّيّة.
الاستعمال: python patch_mac_traffic_lights.py <مسار titlebarPart.ts>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-mac-traffic-lights"

# (المرساة، الاستبدال). التعليقاتُ المُدرَجة ASCII (فحصُ hygiene في المنبع).
EDITS = [
    ("\t\t\t\tconst textInfo = (localeInfo as { textInfo?: unknown }).textInfo;\n",
     "\t\t\t\t// " + MARK + ": Electron 43 has no Intl.Locale.textInfo, only getTextInfo().\n"
     "\t\t\t\tconst mihrabLocale = localeInfo as { textInfo?: unknown; getTextInfo?(): unknown };\n"
     "\t\t\t\tconst textInfo = mihrabLocale.getTextInfo?.() ?? mihrabLocale.textInfo;\n"),
    ("\t\t\tif (isMacintosh && isNative && primaryWindowControlsLocation === 'left') {\n"
     "\t\t\t\t// macOS native: controls are on the left and the container is not needed to make room\n",
     "\t\t\tif (isMacintosh && isNative) {\n"
     "\t\t\t\t// " + MARK + ": the workbench is always right-to-left, so .titlebar-right (the layout actions) is on the\n"
     "\t\t\t\t// physical left. Make room for the traffic lights on the side where macOS draws them;\n"
     "\t\t\t\t// the window can be dragged from it (mihrab-rtl.css, rule 50).\n"
     "\t\t\t\tif (primaryWindowControlsLocation === 'left') {\n"
     "\t\t\t\t\tappend(this.rightContent, $('div.window-controls-container'));\n"
     "\t\t\t\t} else {\n"
     "\t\t\t\t\tprepend(this.leftContent, $('div.window-controls-container'));\n"
     "\t\t\t\t}\n"
     "\n"
     "\t\t\t\t// Upstream (a left-to-right workbench): controls are on the left and the container is not needed to make room\n"),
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
    print("✅ شريطُ العنوان على ماك يحجز مكانَ إشارات المرور في جهتها.")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_mac_traffic_lights.py <مسار titlebarPart.ts>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
