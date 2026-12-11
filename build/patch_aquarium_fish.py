#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ألوانُ سمك «الحوض» في نافذة الوكلاء بلونَي شعار محراب [BR-10] — الطبقة 3.

## المشكلة

نافذةُ الوكلاء ترسم سمكًا يسبح (‏`src/vs/sessions/contrib/aquarium/browser/fish.ts`)، ظاهرًا افتراضيًّا بالإعداد
‏`sessions.developerJoy.enabled`. شكلُه قوسُ محراب (‏`BRANDING_SESSIONS_ASSETS`)، لكنّ لونَه من `SPECIES_COLOR`:
ألوانُ قنوات إصدار VS Code (‏Stable ‏`#007ACC`، وInsiders ‏`#24bfa5`، وExploration ‏`#E04F00`).

## الحلّ

القيمُ الثلاث وحدها تُبدَّل، والأنواعُ وأوزانُها كما هي (‏`pickRandomSpecies`: ‎50/30/20‎):
  • Stable وExploration ← تيلُ القوس (‏`BRANDING_AQUARIUM_TEAL`)، فيصير التيلُ ‎70%‎.
  • Insiders ← ذهبيُّ المؤشّر (‏`BRANDING_AQUARIUM_GOLD`)، ‎30%‎.
لونان لا ثلاثة، ولماذا: في `assets/branding/manifest.py`. ماءُ الحوض في `patch_aquarium_water.py`.

كلُّ سطرٍ من الثلاثة يقع **مرّةً واحدة** بقيمته في المنبع، وإلّا يفشل البناء. ولا يبقى في الملفّ لونٌ من ألوان
القنوات بأيّ صيغة: ما بقي منها قاعدةٌ لم نقرأها. ومُرقَّعٌ سلفًا يُتخطّى (الوسمُ تعليق). يتبع نهاياتِ الملفّ
[CRLF-01]. كتابةٌ ذرّيّة.
الاستعمال: python patch_aquarium_fish.py <مسار fish.ts>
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


MARK = "/* mihrab-aquarium-fish */"
ANCHOR = "const SPECIES_COLOR: Record<FishSpecies, string> = {"
# (النوع، لونُ المنبع، أيُّ لونَينا): أسطرُ `SPECIES_COLOR` الثلاثة كما في المنبع.
SPECIES = (("Stable", "#007ACC", 0), ("Insiders", "#24bfa5", 1), ("Exploration", "#E04F00", 0))
# ألوانُ القنوات بأيّ صيغةٍ تُكتب بها في TS: سداسيٌّ بحالتَي الأحرف وبشفافيّةٍ أو بدونها، أو rgb/rgba بفواصل أو مسافات.
VSCODE = re.compile(r"#007acc(?:[0-9a-f]{2})?\b|#24bfa5(?:[0-9a-f]{2})?\b|#e04f00(?:[0-9a-f]{2})?\b"
                    r"|rgba?\(\s*0\s*[,\s]\s*122\s*[,\s]\s*204\b|rgba?\(\s*36\s*[,\s]\s*191\s*[,\s]\s*165\b"
                    r"|rgba?\(\s*224\s*[,\s]\s*79\s*[,\s]\s*0\b", re.I)


def line(name, value):
    return f"\t[FishSpecies.{name}]: '{value}',"


def patch(text):
    """(النصُّ المرقَّع، رسالةُ خطأ أو None). النصُّ مرقَّعٌ سلفًا يعود كما هو."""
    if MARK in text:
        return text, None
    ours = colors()
    bad = [c for c in ours if not re.fullmatch(r"#[0-9A-Fa-f]{6}", c or "")]
    if bad:
        return text, f"BRANDING_AQUARIUM_TEAL/GOLD {ours} ليسا ‎#RRGGBB‎ [BR-10]"
    if text.count(ANCHOR) != 1:
        return text, f"«{ANCHOR}» وقع {text.count(ANCHOR)} مرّةً لا مرّةً واحدة — تغيّر ملفُّ المنبع [BR-10]"
    for name, upstream, _i in SPECIES:
        old = line(name, upstream)
        if text.count(old) != 1:
            return text, (f"«{old.strip()}» وقع {text.count(old)} مرّةً لا مرّةً واحدة — تغيّرت ألوانُ المنبع، "
                          "ولا يُرقَّع موضعٌ لم يُقرأ [BR-10]")
    for name, upstream, i in SPECIES:
        text = text.replace(line(name, upstream), line(name, ours[i]))
    left = VSCODE.search(text)
    if left:
        return text, (f"لونُ قنوات VS Code «{left.group(0)}» خارج `SPECIES_COLOR` — المنبعُ أضاف موضعًا لم نقرأه، "
                      "فراجِعه قبل الترقيع [BR-10]")
    nl = "\r\n" if "\r\n" in text else "\n"
    text = text.replace(ANCHOR, MARK + nl + ANCHOR)
    return text, None


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_aquarium_fish.py <مسار fish.ts>", file=sys.stderr)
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
    print("✅ رُقِّع fish.ts (سمكُ الحوض بلونَي شعار محراب: تيلُ القوس وذهبيُّ المؤشّر).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
