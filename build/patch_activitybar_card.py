#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رُقعة نواة محراب: شريطُ الأنشطة بطاقةٌ مستقلّةٌ عن الشريط الجانبيّ مع سمتَي محراب — الطبقة 3.

## لماذا

في الواجهة الحديثة يلتصق شريطُ الأنشطة بالشريط الجانبيّ فيبدوان سطحًا واحدًا: الحافّةُ المشتركة
بلا فجوةٍ ولا زوايا. وتصميمُ الزجاج السائل (‏patches/mihrab-glass.css) يجعل كلَّ لوحةٍ بطاقةً زجاجيّةً
عائمةً فوق قشرةٍ حيّة، وشريطُ الأنشطة فيه بطاقةٌ مستقلّةٌ مستديرةُ الزوايا الأربع بينها وبين الشريط
الجانبيّ فجوةُ البطاقات نفسُها. **وهو تصميمُ سمتَي محراب وحدهما** (قرارُ المالك، كفجوة القسم 2ب): مع
أيّ سمةٍ أخرى يبقى الشريطان سكّةً واحدةً كما في المنبع.

## لماذا رُقعةُ نواة لا ورقةُ أنماط

الالتصاقُ ليس رسمًا فقط: الشيفرةُ **تحجز** الفجوةَ أو تُسقطها في حساب العرض، بثلاثة شروط:
  ‏(١) ‏`meetsActivityBarRail` (‏layoutService.ts): الشريطُ الجانبيّ الأيسر لا يحجز هامشًا أماميًّا حين
      يجاور شريطَ الأنشطة.
  ‏(٢) ‏`panelMeetsRightActivityBar` (الموضعُ نفسُه): اللوحةُ الأفقيّةُ تحجز الفجوةَ عن شريطٍ أيمن نيابةً
      عنه، لأنّه لا يحجزها لنفسه وهو ملتصق.
  ‏(٣) ‏`needsFloatingLeadingGap` (‏activitybarPart.ts): الشريطُ الأيمن يحجز فجوتَه الأماميّة **فقط** حين
      يغيب الشريطُ الجانبيّ.
والمنبعُ يملك سلفًا حالةَ «البطاقة المستقلّة» كاملةً، حين يُخفى الشريطُ الجانبيّ (‏`.nosidebar`):
زوايا أربعٌ وفجوةٌ محجوزةٌ في الشيفرة والورقة معًا. فالرقعةُ لا تخترع تخطيطًا: **تطلب تلك الحالةَ
مع سمتَي محراب** خارج الكثافة المضغوطة، وتُبقي قواعدَ الالتصاق لكلّ ما سواها.

## كيف — على ما دمجه القسم 2ب

الشرطُ هو شرطُ الفجوة نفسُه: ‏`isMihrabFloatingGap(layoutService)` (‏build/patch_floating_gap.py) —
القشرةُ تحمل صنفَ إحدى سمتَي محراب، تضعه خدمةُ السمة قبل إعلان التبديل. فالرقعةُ **تتطلّب رقعةَ الفجوة
قبلها** (‏`PATCHER_PREREQUISITES` في المانيفست، وL1 يطبّقها قبلها)، ويُرفَض الترقيعُ بدونها. وإعادةُ الرسم
عند تبديل السمة موجودةٌ هناك: الفجوةُ تتبدّل (‏10↔4) مع كلّ تبديلٍ يغيّر البطاقة، فيُبلغ شريطُ الأنشطة
الشبكةَ بعرضه الجديد وتُعاد حساباتُ البطاقات كلِّها.

والورقةُ تبوّب بالأصناف نفسها (تُشتقّ كما في رقعة الفجوة):
  - قواعدُ الالتصاق تسري حين **لا** تكون السمةُ سمةَ محراب أو تكون الكثافةُ مضغوطة؛
  - وحالةُ البطاقة المستقلّة (‏`.nosidebar`) تسري أيضًا مع سمتَي محراب.

## الحدود

- **إعادةُ الرسم عند تبديل السمة مقترنةٌ بتغيّر رقم الفجوة** (‏GAP_PX ≠ UPSTREAM_GAP_PX في رقعة الفجوة): مستمعا
  ‏layout.ts وشريط الأنشطة يُعيدان الرسمَ حين يتغيّر `getFloatingPanelMargin`، والبطاقةُ تتبدّل معه لأنّ الشرطَ
  واحد. فلو تساوت الفجوتان يومًا لتبدّلت البطاقةُ بلا إعادة رسم — وحارسُ L0 يرفض تساويهما (مراجعةُ الشيفرة).
- **شاشةُ البدء في مسارها الاحتياطيّ** (أوّلُ تشغيلٍ بلا حدودٍ محفوظة، ‏code/electron-browser/workbench/workbench.ts)
  ترسم الشريطين ملتصقين، ثمّ تنفصل البطاقةُ عند أوّل رسم — قفزةٌ مرّةً واحدة، من فصيلة زوايا شاشة البدء (‎8‎ مقابل
  ‎18‎). ومع حدودٍ محفوظة تُرسَم المواضعُ الحقيقيّة.
- الكثافةُ المضغوطةُ لا تتغيّر في أيّ سمة: البطاقاتُ متلاصقةٌ فيها أصلًا.
- سمتا التباين العالي من محراب على سلوك المنبع (سكّةٌ واحدة) — كالفجوة.
- **التعليقاتُ المُدرَجة في ملفّات المنبع ASCII وحدَها** (فحصُ hygiene في المنبع).

idempotent عبر الوسم mihrab-activitybar-card. كتابةٌ تُسترجَع إن فشلت في المنتصف. Python 3.12-آمن.
الاستعمال: python patch_activitybar_card.py <جذر شجرة vscode>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))


def _load_gap():
    """رقعةُ الفجوة بجانب هذه (‏`build/patch_floating_gap.py`): يشغّلهما المنفِّذُ من مكانهما. تُحمَّل من
    مسارها لا بـ`import` (‏build/ ليس حزمة)، وأصنافُ سمتَي الزجاج منها وحدها — مصدرٌ واحد."""
    import importlib.util
    path = os.path.join(HERE, "patch_floating_gap.py")
    if not os.path.isfile(path):
        print("❌ لا رقعةَ فجوة البطاقات بجانب " + __file__ + " — تتطلّبها هذه الرقعة.", file=sys.stderr)
        sys.exit(1)
    dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location("_mihrab_floating_gap", path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = dwb
    return mod


_gap = _load_gap()

MARK = "mihrab-activitybar-card"
GAP_MARK = _gap.MARK

LAYOUT_REL = "src/vs/workbench/services/layout/browser/layoutService.ts"
RAIL_REL = "src/vs/workbench/browser/parts/activitybar/activitybarPart.ts"
CSS_REL = "src/vs/workbench/browser/media/floatingPanels.css"

# الالتصاقُ إلّا مع سمة محراب خارج المضغوطة.
_JOINED = ("\t\t&& (layoutService.isModernUICompact() || !isMihrabFloatingGap(layoutService)) // "
           + MARK + ": the Mihrab themes keep the rail a separate card\n")


def _edits(classes):
    mihrab = ", ".join("." + c for c in classes)
    # يلتصق إن كانت الكثافةُ مضغوطةً أو لم تكن السمةُ سمةَ محراب.
    joined = ":is(.modern-ui-compact, :not(:is(" + mihrab + ")))"
    # بطاقةٌ مستقلّة إن غاب الشريطُ الجانبيّ (المنبع) أو كانت السمةُ سمةَ محراب.
    card = ":is(.nosidebar, " + mihrab + ")"
    note = "/* " + MARK + ": the Mihrab themes keep the activity bar a separate card; other themes and compact density keep it joined. */\n"

    layout = [
        ("\tconst meetsActivityBarRail = partId === Parts.SIDEBAR_PART\n"
         "\t\t&& layoutService.getSideBarPosition() === Position.LEFT\n",
         "\tconst meetsActivityBarRail = partId === Parts.SIDEBAR_PART\n"
         + _JOINED +
         "\t\t&& layoutService.getSideBarPosition() === Position.LEFT\n", 1),
        ("\tconst panelMeetsRightActivityBar = partId === Parts.PANEL_PART\n"
         "\t\t&& isHorizontal(layoutService.getPanelPosition())\n",
         "\tconst panelMeetsRightActivityBar = partId === Parts.PANEL_PART\n"
         + _JOINED +
         "\t\t&& isHorizontal(layoutService.getPanelPosition())\n", 1),
    ]
    rail = [
        ("isFloatingTopEdgeExposed } from '../../../services/layout/browser/layoutService.js';\n",
         "isFloatingTopEdgeExposed, isMihrabFloatingGap } from '../../../services/layout/browser/layoutService.js'; // "
         + MARK + "\n", 1),
        ("\t\t\t&& this.layoutService.getSideBarPosition() === Position.RIGHT\n"
         "\t\t\t&& !this.layoutService.isVisible(Parts.SIDEBAR_PART);\n",
         "\t\t\t&& this.layoutService.getSideBarPosition() === Position.RIGHT\n"
         "\t\t\t&& (!this.layoutService.isVisible(Parts.SIDEBAR_PART) || isMihrabFloatingGap(this.layoutService)); // "
         + MARK + ": a separate card with the Mihrab themes\n", 1),
    ]
    css = [
        (".monaco-workbench.floating-panels:not(.noactivitybar) .part.sidebar.left {\n",
         note + ".monaco-workbench.floating-panels:not(.noactivitybar)" + joined + " .part.sidebar.left {\n", 1),
        (".monaco-workbench.floating-panels:not(.noactivitybar) .part.sidebar.right {\n",
         ".monaco-workbench.floating-panels:not(.noactivitybar)" + joined + " .part.sidebar.right {\n", 1),
        (".monaco-workbench.floating-panels:not(.nosidebar):is(.panel-alignment-justify, .panel-alignment-right)"
         " .part.panel:is(.top, .bottom):not(.floating-part-outer-right) {\n",
         ".monaco-workbench.floating-panels:not(.nosidebar)" + joined + ":is(.panel-alignment-justify, .panel-alignment-right)"
         " .part.panel:is(.top, .bottom):not(.floating-part-outer-right) {\n", 1),
        (".monaco-workbench.floating-panels:not(.modern-ui-compact).nosidebar .part.activitybar {\n",
         ".monaco-workbench.floating-panels:not(.modern-ui-compact)" + card + " .part.activitybar {\n", 1),
        (".monaco-workbench.floating-panels:not(.modern-ui-compact).nosidebar .part.activitybar.right {\n",
         ".monaco-workbench.floating-panels:not(.modern-ui-compact)" + card + " .part.activitybar.right {\n", 1),
    ]
    return [(LAYOUT_REL, layout), (RAIL_REL, rail), (CSS_REL, css)]


# (المسار، الوسم، [(المرساة، الاستبدال، العدد المتوقَّع)]) — الشكلُ الذي يفحصه L0 ويطبّقه L1.
FILES = [(rel, MARK, edits) for rel, edits in _edits(_gap.theme_classes())]


def fail(msg):
    print("⚠️ " + msg, file=sys.stderr)
    return 1


def main(tree):
    pending = []
    for rel, mark, edits in FILES:
        path = os.path.join(tree, *rel.split("/"))
        try:
            with open(path, "r", encoding="utf-8", newline="") as f:
                text = f.read()
        except OSError as e:
            return fail("تعذّر فتح " + path + ": " + str(e))
        if mark in text:
            # ‏يُطبَع ولا يُتخطّى صامتًا: وسمٌ أدرجته خطوةٌ قبله في الخطّة يُرى في سلسلة L1 لا في الحزمة.
            print(f"  ⏭️  {rel} — مُرقَّع مسبقًا.")
            continue
        # الشرطُ (‏isMihrabFloatingGap) من رقعة الفجوة: بدونها لا تُصرَّف الشيفرة.
        if rel == LAYOUT_REL and "export function isMihrabFloatingGap(" not in text:
            return fail(rel + ": لا isMihrabFloatingGap — طبّق patch_floating_gap.py قبل هذه الرقعة.")
        nl = "\r\n" if "\r\n" in text else "\n"
        for anchor, replacement, count in edits:
            a = anchor.replace("\n", nl)
            n = text.count(a)
            if n != count:
                return fail("مرساةٌ وقعت " + str(n) + " مرّةً لا " + str(count) + " في "
                            + rel + " — تغيّر المنبع.")
            text = text.replace(a, replacement.replace("\n", nl), count)
        pending.append((path, text))

    # المراسي كلُّها تحقّقت قبل أيّ كتابة؛ وكتابةٌ تفشل في المنتصف تُسترجَع معها ما كُتب: شيفرةٌ تحجز
    # الفجوةَ وورقةٌ لا ترسمها (أو العكس) تُزيح المحتوى عن بطاقته.
    written = []
    for path, text in pending:
        tmp = path + ".tmp"
        try:
            with open(path, "r", encoding="utf-8", newline="") as f:
                original = f.read()
            with open(tmp, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            os.replace(tmp, path)
            written.append((path, original))
        except OSError as e:
            try:
                os.remove(tmp)
            except OSError:
                pass
            for p, orig in written:
                try:
                    with open(p, "w", encoding="utf-8", newline="") as f:
                        f.write(orig)
                except OSError:
                    pass
            return fail("تعذّر كتابة " + path + ": " + str(e) + " — استُرجع ما كُتب قبله.")

    if not pending:
        print("مُرقَّع مسبقًا — تخطٍّ.")
        return 0
    print("✅ شريطُ الأنشطة بطاقةٌ مستقلّةٌ مع سمتَي محراب (" + str(len(pending)) + " ملفّات).")
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_activitybar_card.py <جذر شجرة vscode>", file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
