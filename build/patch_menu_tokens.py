#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: ارتفاعُ بنود القوائم وقوّةُ تمويهها متغيّران لا رقمان — الطبقة 3.

## لماذا

تصميمُ الزجاج السائل (‏patches/mihrab-glass.css) يريد بنودَ القوائم بارتفاع ‎30px‎ وزجاجًا أكثفَ
تمويهًا (تمويهُ البطاقات نفسُه، ‎28px‎) — والمنبعُ يكتب ‎24px‎ و‎12px‎ رقمَين في ورقةٍ تولّدها الشيفرة
(‏`menu.ts: getMenuWidgetCSS`) وتُحقَن **داخل shadow DOM** قائمةِ السياق. فلا تبلغهما قاعدةٌ من
ورقة الزجاج أبدًا: الظلُّ يحجب القواعدَ ولا يحجب المتغيّرات.

## ما تفعله

تستبدل الأرقامَ الأربعة بمتغيّراتٍ **بقيمة المنبع نفسِها افتراضًا**:
  ‏`height: 24px` (موضعان) ⇐ ‏`height: var(--mihrab-menu-item-height, 24px)`
  ‏`blur(12px)` ⇐ ‏`blur(var(--mihrab-menu-blur, 12px))`
  ‏`opacity: 0.7` (الاختصارُ وسهمُ القائمة الفرعيّة) ⇐ ‏`opacity: var(--mihrab-menu-keybinding-opacity, 0.7)`
  وقاعدةٌ جديدةٌ للاختصار وحده ‏`display: var(--mihrab-menu-keybinding-display, inline-block)` [T401]، بقيمة القاعدة قبلها
فبلا ورقة الزجاج لا يتغيّر بكسلٌ واحد — في السمات كلِّها وفي التباين العالي. وورقةُ الزجاج تضبط
الارتفاعَ والتمويهَ على مضيف القائمة (‏`.shadow-root-host` و`.menubar-menu-items-holder`)، وشفافيّةَ
الاختصار على قاعدة السمة الفاتحة، فتعبر الظلَّ بالوراثة. والارتفاعُ لا تحسبه الشيفرةُ في موضعٍ آخر: القائمةُ تُقاس من DOM (قِيس بالبحث في
‏menu.ts وmenubar.ts)، فتغييرُه في الورقة وحدَها آمن.

idempotent عبر الوسم mihrab-menu-tokens. كتابة ذرّيّة. Python 3.12-آمن.
الاستعمال: python patch_menu_tokens.py <مسار menu.ts>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-menu-tokens"
HEIGHT = "var(--mihrab-menu-item-height, 24px)"
BLUR = "blur(var(--mihrab-menu-blur, 12px))"
KB_OPACITY = "var(--mihrab-menu-keybinding-opacity, 0.7)"
KB_DISPLAY = "var(--mihrab-menu-keybinding-display, inline-block)"

# المراسي كتلٌ لا أسطر: `height: 24px;` يقع مرّتين في الورقة نفسِها بسياقين مختلفين.
# ‏**والوسمُ في التعديل الأوّل وحده** (‏`/* mihrab-menu-tokens */`): عليه يقوم التخطّي عند إعادة التشغيل. فلا يُنقَل
# ولا يُحذَف من ذلك التعديل، ولا يُعاد ترتيبُ التعديلات بحيث يسبقه آخرُ بلا وسم (مراجعةُ الاختبارات؛ وL1 يمسك «ليس idempotent»).
EDITS = [
    ("\tdisplay: flex;\n\theight: 24px;\n\talign-items: center;\n",
     "\tdisplay: flex;\n\theight: " + HEIGHT + "; /* " + MARK + " */\n\talign-items: center;\n"),
    (".monaco-menu .monaco-action-bar.vertical .action-menu-item {\n\theight: 24px;\n}\n",
     ".monaco-menu .monaco-action-bar.vertical .action-menu-item {\n\theight: " + HEIGHT + ";\n}\n"),
    ("\t\t\tbackdrop-filter: blur(12px);\n",
     "\t\t\tbackdrop-filter: " + BLUR + ";\n"),
    # شفافيّةُ الاختصار (وسهمِ القائمة الفرعيّة في القاعدة نفسِها): ‏0.7 رقمٌ داخل الظلّ — ورقةُ الزجاج ترفعها في الفاتحة.
    ("\tline-height: 1;\n\topacity: 0.7;\n}\n",
     "\tline-height: 1;\n\topacity: " + KB_OPACITY + ";\n}\n"),
    # ‏وظهورُ الاختصار وحدَه [T401]: القاعدةُ قبله يشترك فيها مع سهم القائمة الفرعيّة، فتُضاف بعدها قاعدةٌ للاختصار وحده
    # بقيمة المنبع (‏inline-block). وضعُ الهاتف يجعلها none (‏patches/core/mihrabPhone.css): لا لوحةَ مفاتيح، والاختصارُ نصفُ عرض البند.
    (".monaco-menu .monaco-action-bar.vertical .submenu-indicator {\n\theight: 100%;\n}\n",
     ".monaco-menu .monaco-action-bar.vertical .keybinding {\n\tdisplay: " + KB_DISPLAY + ";\n}\n\n"
     ".monaco-menu .monaco-action-bar.vertical .submenu-indicator {\n\theight: 100%;\n}\n"),
]


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_menu_tokens.py <مسار menu.ts>", file=sys.stderr)
        return 2
    path = sys.argv[1]
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        print(f"⚠️ تعذّر فتح {path}: {e}", file=sys.stderr)
        return 1

    if MARK in text:
        print("مُرقَّع مسبقًا — تخطٍّ.")
        return 0

    nl = "\r\n" if "\r\n" in text else "\n"
    for old, new in EDITS:
        a = old.replace("\n", nl)
        n = text.count(a)
        if n != 1:
            print(f"⚠️ مرساةٌ في menu.ts وقعت {n} مرّةً لا مرّةً واحدة — تغيّر المنبع: {old[:50]!r}",
                  file=sys.stderr)
            return 1
        text = text.replace(a, new.replace("\n", nl), 1)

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
        print(f"⚠️ تعذّر كتابة {path}: {e}", file=sys.stderr)
        return 1

    print("✅ رُقِّع menu.ts (ارتفاعُ البنود وتمويهُ الزجاج وشفافيّةُ الاختصار متغيّراتٌ بقيم المنبع افتراضًا).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
