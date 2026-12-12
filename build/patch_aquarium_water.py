#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ماءُ «الحوض» في نافذة الوكلاء بلونَي شعار محراب [BR-10] — الطبقة 3.

## المشكلة

السمكُ يسبح في ماءٍ (‏`src/vs/sessions/contrib/aquarium/browser/media/aquarium.css`) ملوَّنٍ بألوان قنوات إصدار
VS Code: تدرّجٌ خطّيٌّ من أخضر Insiders ‏`rgba(36, 191, 165, …)` إلى أزرق Stable ‏`rgba(0, 122, 204, …)` إلى بنفسجيٍّ
‏`rgba(188, 63, 188, …)`، ووهجان سابحان (‏`::before` بالأخضر و`::after` بالأزرق). فلو تغيّر لونُ السمك وحده
(‏`patch_aquarium_fish.py`) سبح سمكُ محراب في ماءٍ بألوان VS Code.

## الحلّ

بالشفافيّات نفسها تقريبًا، بلونَي السمك (‏`BRANDING_AQUARIUM_TEAL` و`BRANDING_AQUARIUM_GOLD`):
  • التدرّج: تيلٌ ‎0.06‎ ثمّ تيلٌ ‎0.05‎ ثمّ ذهبيٌّ ‎0.04‎.
  • الوهجُ الأوّل تيلٌ (‎0.10‎ ثمّ ‎0.05‎)، والثاني ذهبيٌّ (‎0.08‎ ثمّ ‎0.04‎).
  والذهبيُّ أخفُّ من الموضع الذي يأخذه في الموضعين (‎0.05→0.04‎ و‎0.10/0.05→0.08/0.04‎) عمدًا: أسطعُ من الأزرق الذي
  يحلّ محلّه، فبشفافيّته الأصليّة يصير الماءُ بنّيًّا على الخلفيّة الداكنة.

كلُّ موضعٍ يُستبدل يقع **مرّةً واحدة** بقيمته في المنبع، وإلّا يفشل البناء. ولا يبقى في الورقة لونٌ من الثلاثة
بأيّ صيغة: ما بقي منها قاعدةٌ لم نقرأها. ومُرقَّعٌ سلفًا يُتخطّى (الوسمُ تعليقُ CSS). يتبع نهاياتِ الملفّ
[CRLF-01]. كتابةٌ ذرّيّة.
الاستعمال: python patch_aquarium_water.py <مسار aquarium.css>
"""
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


def colors():
    """(التيل، الذهبيّ) ‎#RRGGBB‎ من جداول الهويّة عبر المحمِّل الوحيد، من الجذر. عند الحاجة لا عند الاستيراد [L3-03]."""
    sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
    _was, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        import manifests  # noqa: E402
    finally:
        sys.dont_write_bytecode = _was
        sys.path.pop(0)
    b = manifests.branding(ROOT)
    return b.BRANDING_AQUARIUM_TEAL, b.BRANDING_AQUARIUM_GOLD


MARK = "/* mihrab-aquarium-water */"
_G, _B, _P = "36, 191, 165", "0, 122, 204", "188, 63, 188"
# (موضعُ المنبع، قالبُه عندنا بـ{T} للتيل و{G} للذهبيّ). كلُّ موضعٍ سطرٌ كاملٌ بمسافاته، فلا يطابق إلّا هو.
REPLACE = (
    (f"\t\t\trgba({_G}, 0.06) 0%,", "\t\t\trgba({T}, 0.06) 0%,"),
    (f"\t\t\trgba({_B}, 0.05) 55%,", "\t\t\trgba({T}, 0.05) 55%,"),
    (f"\t\t\trgba({_P}, 0.05) 100%);", "\t\t\trgba({G}, 0.04) 100%);"),
    (f"\tbackground: radial-gradient(closest-side, rgba({_G}, 0.10), rgba({_G}, 0.05) 35%, transparent 75%);",
     "\tbackground: radial-gradient(closest-side, rgba({T}, 0.10), rgba({T}, 0.05) 35%, transparent 75%);"),
    (f"\tbackground: radial-gradient(closest-side, rgba({_B}, 0.10), rgba({_B}, 0.05) 35%, transparent 75%);",
     "\tbackground: radial-gradient(closest-side, rgba({G}, 0.08), rgba({G}, 0.04) 35%, transparent 75%);"),
)
# الألوانُ الثلاثة بأيّ صيغة (‏rgba/rgb بفواصل أو مسافات، أو سداسيٌّ بشفافيّةٍ أو بدونها).
VSCODE = re.compile(r"rgba?\(\s*0\s*[,\s]\s*122\s*[,\s]\s*204\b|rgba?\(\s*36\s*[,\s]\s*191\s*[,\s]\s*165\b"
                    r"|rgba?\(\s*188\s*[,\s]\s*63\s*[,\s]\s*188\b"
                    r"|#007acc(?:[0-9a-f]{2})?\b|#24bfa5(?:[0-9a-f]{2})?\b|#bc3fbc(?:[0-9a-f]{2})?\b", re.I)


def rgb(hex_color):
    if not re.fullmatch(r"#[0-9A-Fa-f]{6}", hex_color or ""):
        return None
    return ", ".join(str(int(hex_color[i:i + 2], 16)) for i in (1, 3, 5))


def patch(text):
    """(النصُّ المرقَّع، رسالةُ خطأ أو None). النصُّ مرقَّعٌ سلفًا يعود كما هو."""
    if MARK in text:
        return text, None
    teal, gold = colors()
    t, g = rgb(teal), rgb(gold)
    if t is None or g is None:
        return text, f"BRANDING_AQUARIUM_TEAL/GOLD ({teal}, {gold}) ليسا ‎#RRGGBB‎ [BR-10]"
    for old, _new in REPLACE:
        if text.count(old) != 1:
            return text, (f"«{old.strip()}» وقع {text.count(old)} مرّةً لا مرّةً واحدة — تغيّرت ورقةُ المنبع، "
                          "ولا يُرقَّع موضعٌ لم يُقرأ [BR-10]")
    for old, new in REPLACE:
        text = text.replace(old, new.format(T=t, G=g))
    left = VSCODE.search(text)
    if left:
        return text, (f"لونُ VS Code «{left.group(0)}» خارج المواضع المعروفة — المنبعُ أضاف قاعدةً لم نقرأها، "
                      "فراجِعها قبل الترقيع [BR-10]")
    nl = "\r\n" if "\r\n" in text else "\n"
    return MARK + nl + text, None


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_aquarium_water.py <مسار aquarium.css>", file=sys.stderr)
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
    print("✅ رُقِّع aquarium.css (ماءُ الحوض ووهجاه بلونَي شعار محراب).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
