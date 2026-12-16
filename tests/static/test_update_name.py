# -*- coding: utf-8 -*-
"""[BR-13] واجهةُ التحديث تسمّي المنتجَ «محراب» لا «Mihrab».

  ‏(١) ‏`patch_update_name.py` على شجرة VSCodium من لقطة L1 لكلّ نظام، بنهايات LF وCRLF: لا يبقى `nameShort` في
      واجهة التحديث إلّا `original` الفئة (البحثُ بالإنجليزيّة)، والوسمُ بعدده، ولم يتغيّر سطرٌ غيرُ سطور الاسم، ولم
      يتغيّر فيها غيرُ الاسم، ونهاياتُ الأسطر كما دخلت، والمرّةُ الثانيةُ لا تغيّر.
  ‏(٢) ما لا يُرقَّع: موضعٌ ناقصٌ أو زائد، ونصفُ ترقيع — فشلٌ بلا كتابة.
  ‏(٣) الهويّة: الاسمُ الطويلُ في product-overrides عربيّ، والقصيرُ لاتينيّ — وإلّا فلا معنى للرقعة.
  ‏(٤) العربيّة: ترجماتُ هذه النصوص تُكتب لاسمٍ في موضع {0} — «جارٍ تنزيل تحديث محراب...» لا «جارٍ تنزيل محراب تحديث...»،
      ولا «لـ {0}» بفراغٍ بعد اللام؛ وما لا تترجمه الحزمةُ يترجمه الملحق، فلا يبقى «Restarting محراب».

    python tests/static/test_update_name.py
"""
import difflib
import importlib.util
import json
import os
import pathlib
import re
import sys

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
SNAP = os.path.join(ROOT, "tests", "apply", "snapshot")


def _load(name, path):
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.dont_write_bytecode = _dwb


P = _load("_update_name", os.path.join(ROOT, "build", "patch_update_name.py"))
VT = _load("_vscodium_tree", os.path.join(ROOT, "tests", "apply", "vscodium_tree.py"))
CONTRIB, UPDATE, TOOLTIP = P.FILES
WANT = {CONTRIB: 5, UPDATE: 5, TOOLTIP: 2}
# ‏`original` الفئة وحدَه يبقى قصيرًا: ما يطابقه البحثُ بالإنجليزيّة في لوحة الأوامر.
KEPT = {CONTRIB: 5, UPDATE: 0, TOOLTIP: 0}

ran = bad = 0


def report(ok, label, detail=""):
    global ran, bad
    ran += 1
    if not ok:
        bad += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok or not detail else " — " + str(detail)))


def _pristine(rel):
    with open(os.path.join(SNAP, *rel.split("/")), encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n")


def _diff(before, after):
    d = list(difflib.ndiff(before.split("\n"), after.split("\n")))
    return [l[2:] for l in d if l.startswith("- ")], [l[2:] for l in d if l.startswith("+ ")]


# ── (١) على شجرة VSCodium ─────────────────────────────────────────────────────
print("── (١) المرقِّعُ على شجرة VSCodium من اللقطة ──")
for os_name in VT.OSES:
    trees = VT.build_from_snapshot(SNAP, ROOT, list(P.FILES), _pristine, os_name)
    for rel in P.FILES:
        base = trees[rel]
        short = rel.rsplit("/", 1)[1]
        if base is None:
            report(False, f"[{os_name}] {short} في الشجرة")
            continue
        report(base.count("nameShort") == WANT[rel] + KEPT[rel], f"[{os_name}] {short}: ‏nameShort {WANT[rel] + KEPT[rel]} مرّةً قبل الترقيع",
               base.count("nameShort"))
        for eol in ("\n", "\r\n"):
            tag = f"[{os_name}·{'CRLF' if eol != chr(10) else 'LF'}] {short}"
            src = base.replace("\n", eol)
            new, why = P.apply_text(rel, src)
            report(why is None and new is not None, f"{tag} طُبِّق", why)
            if new is None:
                continue
            report(new.count("nameShort") == KEPT[rel], f"{tag} لا ‏nameShort إلّا original الفئة ({KEPT[rel]})",
                   new.count("nameShort"))
            report(new.count(P.MARK) == WANT[rel] and new.count(P.MARK + "product.nameLong") +
                   new.count(P.MARK + "this.productService.nameLong") == WANT[rel], f"{tag} الوسمُ قبل nameLong {WANT[rel]} مرّة")
            gone, added = _diff(src.replace(eol, "\n"), new.replace(eol, "\n"))
            report(len(gone) == len(added) == WANT[rel], f"{tag} لم يتغيّر غيرُ سطور الاسم", (len(gone), len(added)))
            # كلُّ سطرٍ جديدٍ هو القديمُ بعينه إلّا الاسم: الأولُ قصيرٌ يصير طويلًا، وoriginal يبقى.
            expect = [re.sub(r"(value: |, |\t)(product|this\.productService)\.nameShort", r"\1\2.nameLong", l, count=1)
                      for l in gone]
            report([l.replace(P.MARK, "") for l in added] == expect, f"{tag} لم يتغيّر في السطر غيرُ الاسم",
                   (added[:1], expect[:1]))
            if rel == CONTRIB:
                report(new.count("original: product.nameShort }") == 5, f"{tag} ‏original الفئة باقٍ قصيرًا للبحث")
            same_eol = ("\r" not in new) if eol == "\n" else (new.count("\n") == new.count("\r\n"))
            report(same_eol, f"{tag} نهاياتُ الأسطر كما دخلت")
            again, w = P.apply_text(rel, new)
            report(w == "skip" and again == new, f"{tag} المرّةُ الثانيةُ لا تغيّر")

# ── (٢) ما لا يُرقَّع ─────────────────────────────────────────────────────────
print("── (٢) ما لا يُرقَّع: فشلٌ بلا ترقيع ──")
con, upd, tip = _pristine(CONTRIB), _pristine(UPDATE), _pristine(TOOLTIP)
cat = "category: { value: product.nameShort, original: product.nameShort }"
CASES = [
    ("الفئة: موضعٌ خامسٌ غائب (منبعٌ تغيّر)", CONTRIB, con.replace(cat, "category: Categories.Help", 1), "تغيّر المنبع"),
    ("الفئة: موضعٌ سادس", CONTRIB, con + "\n// " + cat + "\n", "تغيّر المنبع"),
    ("الشارات: صارت من nameLong في المنبع", UPDATE, upd.replace(", this.productService.nameShort));",
                                                                 ", this.productService.nameLong));"), "تغيّر المنبع"),
    ("التلميح: «إعادة التشغيل» تغيّر نصُّها", TOOLTIP, tip.replace("\"Restarting {0}\"", "\"Restarting {0} now\""),
     "تغيّر المنبع"),
    ("نصفُ ترقيع: الوسمُ والقديمُ معًا", UPDATE, "// " + P.MARK + "\n" + upd, "نصفُ ترقيع"),
    ("نصفُ ترقيع: وسمٌ ناقص", CONTRIB, P.apply_text(CONTRIB, con)[0].replace(P.MARK, "", 1), "نصفُ ترقيع"),
    ("نصفُ ترقيع: الوسمُ بعدده والقديمُ باقٍ", UPDATE,
     P.apply_text(UPDATE, upd)[0] + "\n// , this.productService.nameShort));\n", "نصفُ ترقيع"),
    ("نصفُ ترقيع: وسمٌ زائدٌ بلا موضع", UPDATE, P.apply_text(UPDATE, upd)[0] + "\n// " + P.MARK + "\n", "نصفُ ترقيع"),
    ("نصفُ ترقيع: الوسمُ باقٍ والاسمُ عاد قصيرًا", TOOLTIP,
     P.apply_text(TOOLTIP, tip)[0].replace(P.MARK + "this.productService.nameLong), update);",
                                            P.MARK + "this.productService.nameShort), update);"), "نصفُ ترقيع"),
]
for label, rel, text, expect in CASES:
    new, why = P.apply_text(rel, text)
    report(new is None and bool(why) and expect in why, label, why)

# ── (٣) الهويّة ───────────────────────────────────────────────────────────────
print("── (٣) الاسمان في product-overrides ──")
prod = json.load(open(os.path.join(ROOT, "product-overrides", "product.json"), encoding="utf-8"))
report(bool(re.fullmatch(r"[؀-ۿ ]+", prod.get("nameLong", ""))), "‏nameLong عربيّ: هو ما تعرضه الرقعة",
       prod.get("nameLong"))
report(bool(re.fullmatch(r"[A-Za-z0-9 ._-]+", prod.get("nameShort", ""))), "‏nameShort لاتينيّ: هو ما تستبدله الرقعة",
       prod.get("nameShort"))

# ── (٤) العربيّة ──────────────────────────────────────────────────────────────
print("── (٤) ترجماتُ نصوص التحديث تقرأ الاسمَ العربيّ ──")
pack = json.load(open(os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json"),
                      encoding="utf-8"))["contents"]
supp = json.load(open(os.path.join(ROOT, "build", "mihrab_ar_supplement.json"), encoding="utf-8"))
_U, _T = "vs/workbench/contrib/update/browser/update", "vs/workbench/contrib/update/browser/updateTooltip"
AR = {
    (_U, "updateIsReady"): "تحديث {0} الجديد متاح.",
    (_U, "checkingForUpdates"): "البحث عن تحديثات {0}...",
    (_U, "downloading"): "جارٍ تنزيل تحديث {0}...",
    (_U, "updating"): "جارٍ تحديث {0}...",
    (_T, "updateTooltip.disabledRunningAsAdmin"): "التحديثات غير متاحة حين يعمل {0} المثبَّت للمستخدم كمسؤول.",
}
for (mod, key), want in AR.items():
    got = pack.get(mod, {}).get(key)
    report(got == want, f"‏{key}: «{want}»", got)
# ما لا تترجمه الحزمة يترجمه الملحقُ بالنصّ الإنجليزيّ.
for en, mod, key in (("Cancelling {0} update...", _U, "cancellingUpdate"), ("Restarting {0}", _T, "updateTooltip.restartingTitle")):
    got = pack.get(mod, {}).get(key) or supp.get(en)
    report(bool(got) and "{0}" in got and not re.search(r"[A-Za-z]", got.replace("{0}", "")), f"«{en}» مترجَمٌ عربيّةً", got)
bad_lam = sorted(k for mod in (_U, _T) for k, v in pack.get(mod, {}).items() if "لـ {0}" in v)
report(not bad_lam, "لا «لـ {0}» بفراغٍ بعد اللام في نصوص التحديث", bad_lam)

print(f"\n{ran - bad}/{ran} ✅")
sys.exit(1 if bad else 0)
