#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""اسمُ قوس محراب في منتقيات الأيقونات [BR-11] — الطبقة 3.

## المشكلة

منذ 5a تُرسم رموزُ VS Code الأربعة (‏`vscode` و`vscode-insiders` و`vscode-outline` و`vscode-insiders-outline`) قوسَ
محراب (‏`patches/mihrab-identity.css`، القسم 35). لكنّ منتقي الأيقونات المشترك
(‏`src/vs/base/browser/ui/icons/iconSelectBox.ts`) يعرض معرّفَ الرمز نفسَه في ثلاثة مواضع: تلميحُ الخانة، والاسمُ
تحت الشبكة، ومفتاحُ البحث. فمن مرّر المؤشّر على القوس قرأ «vscode»، ومن كتب «mihrab» لم يجده. والمنتقي نفسُه في
ثلاثة أماكن: أيقونةُ الملفّ الشخصيّ، وأيقونةُ الطرفيّة (فيها الأقواسُ الأربعة)، وشريطُ المشاريع في نافذة الوكلاء.

## الحلّ

دوالُّ صغيرةٌ في رأس الملفّ، وخمسةُ مواضع تمرّ بها (من جداول الهويّة، ‏`BRANDING_ICON_SELECT_*`):
  • الاسمُ المعروض (التلميحُ والاسمُ تحت الشبكة): `vscode` ← «mihrab».
  • البحث: يطابق الاسمَ المعروض ويُظلَّل فيه؛ ويطابق أيضًا البدائل («vscode» و«محراب») بلا تظليل.
  • القائمةُ المعروضة (العرضُ الأوّل والبحث) تُسقط الصيغَ الثلاث الأخرى: تُرسم القوسَ نفسَه.
المعرّفُ المخزَّن لا يتغيّر، وما خُزّن بصيغةٍ مُسقَطة يبقى يُرسم قوسًا.

كلُّ موضعٍ يقع **مرّةً واحدة** بنصّه في المنبع، وإلّا يفشل البناء. وبعد الترقيع لا يبقى `icon.id` ولا `options.icons`
خارج هذه الدوالّ: ما بقي منهما موضعٌ أضافه المنبع ولم نقرأه. ومُرقَّعٌ سلفًا يُتخطّى (الوسمُ تعليق). يتبع نهاياتِ
الملفّ [CRLF-01]. كتابةٌ ذرّيّة.
الاستعمال: python patch_icon_select_label.py <مسار iconSelectBox.ts>
"""
import json
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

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
finally:
    sys.dont_write_bytecode = _dwb
    sys.path.remove(_LIB)

ROOT = urls.ROOT


def table():
    """(المعرّف، الاسم، البدائل، المُسقَطة) من جداول الهويّة عبر المحمِّل الوحيد، من الجذر. عند الحاجة [L3-03]."""
    sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
    _was, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        import manifests  # noqa: E402
    finally:
        sys.dont_write_bytecode = _was
        sys.path.pop(0)
    b = manifests.branding(ROOT)
    return (b.BRANDING_ICON_SELECT_ID, b.BRANDING_ICON_SELECT_LABEL,
            tuple(b.BRANDING_ICON_SELECT_ALIASES), tuple(b.BRANDING_ICON_SELECT_HIDDEN))


MARK = "/* mihrab-icon-label */"
ANCHOR = "import { HighlightedLabel } from '../highlightedlabel/highlightedLabel.js';"
# (موضعُ المنبع، بديلُه). كلٌّ سطرٌ بمسافاته البادئة، فلا يطابق إلّا هو.
REPLACE = (
    ("\t\ticonsDisposables.value = this.renderIcons(this.options.icons, [], iconsContainer);",
     "\t\ticonsDisposables.value = this.renderIcons(mihrabIcons(this.options.icons), [], iconsContainer);"),
    ("\t\t\tfor (const icon of this.options.icons) {",
     "\t\t\tfor (const icon of mihrabIcons(this.options.icons)) {"),
    ("\t\t\t\tconst match = this.matchesContiguous(value, icon.id);",
     "\t\t\t\tconst match = mihrabMatches(value, icon.id, (word, label) => this.matchesContiguous(word, label));"),
    ("\t\t\t\ticonContainer.title = icon.id;",
     "\t\t\t\ticonContainer.title = mihrabIconLabel(icon.id);"),
    ("\t\t\t\tthis.iconIdElement.set(renderedItem.icon.id, renderedItem.highlightMatches);",
     "\t\t\t\tthis.iconIdElement.set(mihrabIconLabel(renderedItem.icon.id), renderedItem.highlightMatches);"),
)
# ما يبقى بعد الترقيع ولا يمرّ بدوالّنا: موضعٌ لم نقرأه. السطرُ الذي فيه `mihrab` مقروء. يرى معرّفَ أيّ متغيّرٍ اسمُه
# ينتهي بـicon/Icon (‏`focusedIcon.id`)، والتفكيكَ (‏`{ id } of`)، والقوسين (‏`['id']`)، والقائمة. ومتغيّرٌ باسمٍ آخر
# لا يراه هنا، ويراه L2 في المواضع التي يعرضها المنتقي.
LEFTOVER = re.compile(r"^.*(?:\b\w*[iI]con\.id\b|\boptions\.icons\b|\{\s*id\b[^{}]*\}\s*(?:of\b|=)"
                      r"|\[['\"]id['\"]\]).*$", re.M)


def ts(s):
    """حرفيّةُ نصٍّ TS بعلامتين مفردتين، ASCII وحده (‏\\uXXXX لغيره) كما تكتبه حزمةُ النواة."""
    return "'" + json.dumps(s, ensure_ascii=True)[1:-1].replace("'", "\\'") + "'"


def helpers(ident, label, aliases, hidden, nl):
    lines = (
        MARK,
        "// محراب [BR-11]: رمزُ VS Code يُرسم قوسَ محراب (mihrab-identity.css، القسم 35)، فاسمُه في المنتقي «mihrab»،",
        "// ويُبحث عنه بالبدائل أيضًا. وصيغُه الأخرى تُرسم القوسَ نفسَه فتُسقَط من القائمة. المعرّفُ المخزَّن لا يتغيّر.",
        f"const MIHRAB_ICON_ID = {ts(ident)};",
        f"const MIHRAB_ICON_LABEL = {ts(label)};",
        f"const MIHRAB_ICON_ALIASES: readonly string[] = [{', '.join(ts(a) for a in aliases)}];",
        f"const MIHRAB_HIDDEN_ICON_IDS: ReadonlySet<string> = new Set([{', '.join(ts(h) for h in hidden)}]);",
        "function mihrabIconLabel(id: string): string {",
        "\treturn id === MIHRAB_ICON_ID ? MIHRAB_ICON_LABEL : id;",
        "}",
        "function mihrabIcons(icons: ThemeIcon[]): ThemeIcon[] {",
        "\treturn icons.filter(icon => !MIHRAB_HIDDEN_ICON_IDS.has(icon.id));",
        "}",
        "function mihrabMatches(value: string, id: string, match: (word: string, label: string) => IMatch[] | null): IMatch[] | null {",
        "\tconst found = match(value, mihrabIconLabel(id));",
        "\tif (found || id !== MIHRAB_ICON_ID) {",
        "\t\treturn found;",
        "\t}",
        "\treturn MIHRAB_ICON_ALIASES.some(alias => match(value, alias)) ? [] : null;",
        "}",
    )
    return nl.join(lines)


def patch(text):
    """(النصُّ المرقَّع، رسالةُ خطأ أو None). النصُّ مرقَّعٌ سلفًا يعود كما هو."""
    if MARK in text:
        return text, None
    ident, label, aliases, hidden = table()
    if not ident or not label or label == ident or not aliases or not hidden or ident in hidden:
        return text, (f"BRANDING_ICON_SELECT_* ناقصة أو متناقضة ({ident!r}, {label!r}, {aliases!r}, {hidden!r}) [BR-11]")
    if text.count(ANCHOR) != 1:
        return text, f"«{ANCHOR}» وقع {text.count(ANCHOR)} مرّةً لا مرّةً واحدة — تغيّر ملفُّ المنبع [BR-11]"
    for old, _new in REPLACE:
        if text.count(old) != 1:
            return text, (f"«{old.strip()}» وقع {text.count(old)} مرّةً لا مرّةً واحدة — تغيّر المنتقي في المنبع، "
                          "ولا يُرقَّع موضعٌ لم يُقرأ [BR-11]")
    for old, new in REPLACE:
        text = text.replace(old, new)
    left = [m.group(0).strip() for m in LEFTOVER.finditer(text) if "mihrab" not in m.group(0)]
    if left:
        return text, (f"«{left[0]}» يعرض المعرّفَ أو القائمةَ بلا دوالّ محراب — المنبعُ أضاف موضعًا لم نقرأه، "
                      "فراجِعه قبل الترقيع [BR-11]")
    nl = "\r\n" if "\r\n" in text else "\n"
    text = text.replace(ANCHOR, ANCHOR + nl + nl + helpers(ident, label, aliases, hidden, nl))
    return text, None


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_icon_select_label.py <مسار iconSelectBox.ts>", file=sys.stderr)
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
    new, err = patch(text)
    if err:
        print(f"⚠️ {err}", file=sys.stderr)
        return 1
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            f.write(new)
        os.replace(tmp, path)
    except OSError as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        print(f"⚠️ تعذّر كتابة {path}: {e}", file=sys.stderr)
        return 1
    print("✅ رُقِّع iconSelectBox.ts (قوسُ محراب باسم «mihrab» في منتقيات الأيقونات، وصيغُه المكرّرة مُسقَطة).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
