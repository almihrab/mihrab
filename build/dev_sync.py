#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مزامنة طبقتَي محراب 2/3 إلى شجرة المنبع للتشغيل الحيّ (dev run) — لا بناء كامل.

الغرض: رؤية محراب **حيًّا** بعد كلّ تعديل تصميم، دون دورة `build.sh` الكاملة (ساعات، ≥30GB).
الطبقةُ الثالثة يطبّقها **منفِّذُ البناء نفسُه** (‏`patches/apply.py`) على `.upstream/vscode` بوضع `dev`،
بخطّة `APPLY_STEPS` وترتيبِها — فما يُرى في `scripts/code.bat` (وضع التطوير) هو ما يرقّعه البناء.

⚠️ **لا يكرّر قائمة الأهداف**: يشتقّ المرقِّعاتِ وأهدافَها من `patches/manifest.py`، وأصولَ الهويّة
من `assets/branding/manifest.py` — مصدرَي الحقيقة اللذين يفحصهما L0/L1. إضافة مرقِّعٍ أو أصلٍ هناك تسري هنا تلقائيًّا، فلا ينجرف التشغيل الحيّ عن
البناء الحقيقيّ (وهو الخطر الأوّل لأيّ مسار «مختصر»).

الخطوات (كلّها تُعاد على الشجرة نفسها بلا ضرر):
  1. أصول الهوية   كلُّ صفٍّ في BRANDING_INJECT (‏resources/ وsrc/ وextensions/) من مصدره في BRANDING_STAGE
  2. الطبقة الثالثة  منفِّذُ `patches/apply.py` بوضع dev (يعادل `--mode dev --tree <المنبع>`): المرقِّعات ورُقَعُ المنبع والأوراقُ الثلاث والخطُّ العربيّ
                   بترتيب البناء. المرقِّعاتُ تتخطّى ما وجدت وسمَه، والرقعةُ المطبَّقةُ سلفًا تُتخطّى باسمها،
                   وأوّلُ فشلٍ يوقف المزامنةَ ويسمّي خطوتَه. ومرقِّعُ xterm يحتاج `npm ci` في الشجرة أوّلًا.
  3. الامتدادات    extensions/mihrab-* + language-pack-ar → <منبع>/extensions/
  4. الهوية        product-overrides/product.json مدموجًا فوق product.json المنبع

الاستعمال:  python build/dev_sync.py [--upstream .upstream/vscode] [--revert]
            --revert يُرجِع product.json وحده. وإرجاعُ الشجرة كلِّها: `git -C <المنبع> checkout HEAD -- .`
            للمتتبَّع (‏HEAD لا الفهرس: احتياطُ --3way يسجّل الرقعةَ فيه)، والأوراقُ في media/ غيرُ متتبَّعة
            فتُحذف باليد، وxterm في node_modules يعود بـ`npm ci`. أو أعِد build/prepare.sh.
"""
import argparse
import json
import os
import shutil
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
sys.dont_write_bytecode = True   # لا `__pycache__` في build/lib من نسخة التطوير
import manifests  # noqa: E402
M = manifests.patches(ROOT)
B = manifests.branding(ROOT)
import help_data  # noqa: E402
import urls  # noqa: E402

# الامتدادات المحزومة (الطبقة 1) التي تُنسَخ إلى شجرة المنبع كامتدادات مدمجة.
BUNDLED_EXTENSIONS = ("mihrab-shell", "mihrab-themes", "mihrab-icons", "mihrab-welcome",
                      "language-pack-ar")
PRODUCT_BACKUP = "product.json.mihrab-orig"
# منفِّذُ الطبقة الثالثة — هو نفسُه الذي سيطبّق به البناء.
APPLY_PY = os.path.join(ROOT, "patches", "apply.py")


def log(msg):
    print(f"▶ {msg}")


def asset_pairs():
    """(مصدر، وجهة في شجرة vscode) لكلّ ما يحقنه البناء: صفوفُ BRANDING_INJECT ومصدرُ كلِّ اسمٍ من
    BRANDING_STAGE — الجدولان اللذان يطابقهما L0 بكتلتَي التجهيز والحقن، فلا تنجرف المعاينةُ عن البناء."""
    src_of = {}
    for src, name in B.BRANDING_STAGE:
        src_of.setdefault(name, src)
    return [(src_of[name], dest) for name, dest, _fatal in B.BRANDING_INJECT]


def sync_assets(up):
    """أصول الهويّة كما يحقنها البناء (‏asset_pairs). غيابُ وجهةٍ ليس فشلًا (مساحةُ sessions تجريبيّة
    قد تغيب في وسوم منبعٍ أقدم) — نُبلّغ ونتابع، خلافًا للبناء الحقيقيّ الذي يُفشِل."""
    n = 0
    for src_rel, dst_rel in asset_pairs():
        src, dst = os.path.join(ROOT, src_rel), os.path.join(up, *dst_rel.split("/"))
        if not os.path.isfile(src):
            print(f"  ⚠️ أصل مفقود (تخطٍّ): {src_rel}", file=sys.stderr)
            continue
        if not os.path.isdir(os.path.dirname(dst)):
            print(f"  ⚠️ وجهة غير موجودة في هذا المنبع (تخطٍّ): {dst_rel}", file=sys.stderr)
            continue
        shutil.copyfile(src, dst)
        n += 1
    log(f"أصول الهوية: نُسِخ {n}")


def apply_layer3(up):
    """الطبقةُ الثالثة بمنفِّذ البناء (‏`patches/apply.py`) بوضع `dev`. ⇒ رمزُ خروجه (0 · 1 · 2).

    يُحمَّل بمساره لا باسمه: `apply` اسمٌ عامٌّ قد يظلّله غيرُه في `sys.path`."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_mihrab_apply", APPLY_PY)
    A = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(A)
    return A.run(list(M.APPLY_STEPS), M, ROOT, up, "dev")


def sync_extensions(up):
    n = 0
    for ext in BUNDLED_EXTENSIONS:
        src = os.path.join(ROOT, "extensions", ext)
        if not os.path.isdir(src):
            continue
        dst = os.path.join(up, "extensions", ext)
        if os.path.isdir(dst):
            shutil.rmtree(dst)
        # نتخطّى ضجيج التطوير، و**نجرّد `*.py` كما يفعل build.sh حرفيًّا**: مولّدات
        # السمات/الأيقونات مصنوعاتُ توليد لا جزءٌ من المنتج. تركُها هنا كان **انحرافًا عن
        # البناء الحقيقيّ** — وهو عين ما وُجد هذا الملفّ ليتجنّبه. أمسكه فحص L2 على أوّل
        # حزمةٍ غُلِّفت من هذه الشجرة: «مولّد الأيقونات شُحن مع المنتج».
        shutil.copytree(src, dst, ignore=shutil.ignore_patterns(
            "node_modules", "__pycache__", "*.test.js", ".gitignore", "*.py"))
        # ‏[URL-02] رابطُ المستودع في `package.json` رمزٌ: يُصيَّر كما في مرحلة build.sh.
        pkg_json = os.path.join(dst, "package.json")
        if os.path.isfile(pkg_json):
            with open(pkg_json, encoding="utf-8", newline="") as f:
                text = urls.render(f.read())
            with open(pkg_json, "w", encoding="utf-8", newline="") as f:
                f.write(text)
        # [ON-03] بياناتُ المساعدة تُولَّد من `site/data/` كما يفعل build.sh، لا تُنسَخ من نسخةٍ محفوظة.
        if ext == "mihrab-welcome":
            help_data.sync(dst)
            # ‏[URL-02] وعناوينُه محلولةً كما يكتبها build.sh — بلاها يسقط `require` فالامتدادُ كلُّه.
            os.makedirs(os.path.join(dst, "data"), exist_ok=True)
            with open(os.path.join(dst, "data", "urls.json"), "w", encoding="utf-8", newline="") as f:
                f.write(urls.ext_data())
        # ‏[URL-02] وترجمةُ النواة تحمل رموزَ عناوين: تُصيَّر كما في مرحلة build.sh.
        if ext == "language-pack-ar":
            i18n = os.path.join(dst, "translations", "main.i18n.json")
            with open(i18n, encoding="utf-8", newline="") as f:
                text = urls.render(f.read())
            with open(i18n, "w", encoding="utf-8", newline="") as f:
                f.write(text)
        n += 1
    log(f"الامتدادات المدمجة: نُسِخ {n}")


def sync_product(up):
    """يدمج هوية محراب فوق product.json المنبع، بعد حفظ نسخة أصليّة لمرّة واحدة."""
    prod = os.path.join(up, "product.json")
    backup = os.path.join(up, PRODUCT_BACKUP)
    if not os.path.isfile(prod):
        print("  ⚠️ لا product.json في المنبع — تخطٍّ", file=sys.stderr)
        return
    if not os.path.isfile(backup):
        shutil.copyfile(prod, backup)
    # ندمج دائمًا فوق **الأصل** لا فوق ناتج دمج سابق ⇒ إزالة مفتاح من التجاوزات تسري فعلًا.
    base = json.load(open(backup, encoding="utf-8"))
    # ‏[URL-02] مُصيَّرةً وبلا `_comment*` (‏`urls.product()`): الخامُ يحمل `@@…@@` مكانَ العناوين.
    over = urls.product()
    base.update(over)
    with open(prod, "w", encoding="utf-8", newline="\n") as f:
        json.dump(base, f, ensure_ascii=False, indent=2)
        f.write("\n")
    log(f"هوية المنتج: دُمِج {len(over)} مفتاحًا (nameLong={base.get('nameLong')}, locale={base.get('defaultLocale')})")


def revert_product(up):
    prod, backup = os.path.join(up, "product.json"), os.path.join(up, PRODUCT_BACKUP)
    if os.path.isfile(backup):
        shutil.copyfile(backup, prod)
        log("أُعيد product.json الأصليّ")
    else:
        print("لا نسخة أصليّة محفوظة — لا شيء لإرجاعه", file=sys.stderr)


def main():
    ap = argparse.ArgumentParser(description="مزامنة طبقتَي محراب 2/3 لشجرة المنبع (تشغيل حيّ)")
    ap.add_argument("--upstream", default=os.path.join(ROOT, ".upstream", "vscode"))
    ap.add_argument("--revert", action="store_true", help="أعِد product.json الأصليّ وحسب")
    a = ap.parse_args()
    up = os.path.abspath(a.upstream)
    if not os.path.isdir(os.path.join(up, "src", "vs")):
        print(f"❌ ليست شجرة مصدر vscode: {up}\n   شغّل build/prepare.sh أوّلًا.", file=sys.stderr)
        return 2
    if a.revert:
        revert_product(up)
        return 0

    print(f"═══ مزامنة محراب → {up} ═══")
    sync_assets(up)
    rc = apply_layer3(up)
    if rc == 2:
        print("═══ ❌ لم تبدأ الطبقةُ الثالثة — السببُ أعلاه. ولم يُرقَّع شيء، لكنّ أصولَ الهويّة نُسِخت قبلها ═══")
        return rc
    if rc:
        print("═══ ❌ توقّفت المزامنة عند الطبقة الثالثة — الخطوةُ الفاشلة وسببُها أعلاه ═══")
        return rc
    sync_extensions(up)
    sync_product(up)
    print("═══ ✅ جاهز للتشغيل الحيّ ═══")
    print("التالي:  node tests/runtime/launch.mjs --build   (تصريف + إطلاق + لقطة)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
