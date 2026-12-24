# -*- coding: utf-8 -*-
"""[BR-15 · T51] الموثوقُ افتراضيًّا تنسبه الواجهةُ إلى محراب لا إلى Microsoft (قرار المالك D3).

  ‏(١) ‏`patch_trusted_label.py` على شجرة VSCodium من لقطة L1 لكلّ نظام، بنهايات LF وCRLF: لا يبقى «by Microsoft» في
      الملفّات الثلاثة، والجديدُ بعدده داخل ‏`localize` بمفتاحه نفسِه، ولم يتغيّر سطرٌ غيرُ سطور العبارة، ولا فيها غيرُ
      العبارة، ونهاياتُ الأسطر كما دخلت، والمرّةُ الثانيةُ لا تغيّر.
  ‏(٢) ما لا يُرقَّع: موضعٌ ناقصٌ أو زائد، ونصفُ ترقيع — فشلٌ بلا كتابة.
  ‏(٣) العربيّة: ترجماتُ المفاتيح الخمسة في الحزمة تصير بالتطبيع نصَّ المالك، والمفاتيحُ التي يكتبها المرقِّع هي التي
      تترجمها الحزمة — وإلّا عادت الإنجليزيّة.

    python tests/static/test_trusted_label.py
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


P = _load("_trusted_label", os.path.join(ROOT, "build", "patch_trusted_label.py"))
VT = _load("_vscodium_tree", os.path.join(ROOT, "tests", "apply", "vscodium_tree.py"))
sys.path.insert(0, os.path.join(ROOT, "build"))
import mihrab_brand as B  # noqa: E402

EXT, MCP, CHAT = P.FILES
# المفاتيحُ في كلّ ملفّ: ما يكتبه المرقِّعُ داخل localize.
KEYS = {EXT: ("trustedExtensions", "trustedExtensionTooltip"), MCP: ("trustedMcpServers", "trustedMcpServerTooltip"),
        CHAT: ("trustedExtension",)}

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
        want = len(KEYS[rel])
        if base is None:
            report(False, f"[{os_name}] {short} في الشجرة")
            continue
        report(base.count("by Microsoft") == want, f"[{os_name}] {short}: «by Microsoft» {want} مرّةً قبل الترقيع",
               base.count("by Microsoft"))
        for eol in ("\n", "\r\n"):
            tag = f"[{os_name}·{'CRLF' if eol != chr(10) else 'LF'}] {short}"
            src = base.replace("\n", eol)
            new, why = P.apply_text(rel, src)
            report(why is None and new is not None, f"{tag} طُبِّق", why)
            if new is None:
                continue
            report("by Microsoft" not in new, f"{tag} لا «by Microsoft» بعد الترقيع (إشعارُ الحقوق باقٍ)", new.count("by Microsoft"))
            # الجديدُ داخل localize بمفتاحه: الفاصلُ والتلميح.
            inside = [k for k in KEYS[rel]
                      if re.search(r"localize\('" + k + r"', [\"'][^\"']*default in Mihrab", new)]
            report(inside == list(KEYS[rel]), f"{tag} الجديدُ داخل localize بمفاتيحه {list(KEYS[rel])}", inside)
            gone, added = _diff(src.replace(eol, "\n"), new.replace(eol, "\n"))
            report(len(gone) == len(added) == want, f"{tag} لم يتغيّر غيرُ سطور العبارة", (len(gone), len(added)))
            expect = [l.replace("Trusted by Microsoft", P.NEW_LABEL).replace("trusted by Microsoft",
                                                                              "trusted by default in Mihrab")
                      for l in gone]
            report(added == expect, f"{tag} لم يتغيّر في السطر غيرُ العبارة", (added[:1], expect[:1]))
            same_eol = ("\r" not in new) if eol == "\n" else (new.count("\n") == new.count("\r\n"))
            report(same_eol, f"{tag} نهاياتُ الأسطر كما دخلت")
            again, w = P.apply_text(rel, new)
            report(w == "skip" and again == new, f"{tag} المرّةُ الثانيةُ لا تغيّر")

# ── (٢) ما لا يُرقَّع ─────────────────────────────────────────────────────────
print("── (٢) ما لا يُرقَّع: فشلٌ بلا ترقيع ──")
ext, mcp, chat = _pristine(EXT), _pristine(MCP), _pristine(CHAT)
CASES = [
    ("الفاصل: غاب (منبعٌ تغيّر)", EXT, ext.replace('"Trusted by Microsoft"', '"Trusted"'), "تغيّر المنبع"),
    ("الفاصل: موضعٌ ثانٍ", CHAT, chat + "\n// 'Trusted by Microsoft'\n", "تغيّر المنبع"),
    ("التلميح: تغيّرت صياغتُه", MCP, mcp.replace("always has access", "can always access"), "تغيّر المنبع"),
    ("نصفُ ترقيع: الجديدُ والقديمُ معًا", EXT, ext + '\n// "Trusted by default in Mihrab"\n', "نصفُ ترقيع"),
    ("نصفُ ترقيع: الجديدُ بعدده والقديمُ باقٍ", CHAT, P.apply_text(CHAT, chat)[0] + "\n// 'Trusted by Microsoft'\n",
     "نصفُ ترقيع"),
    ("نصفُ ترقيع: التلميحُ وحدَه رُقِّع", MCP,
     mcp.replace("is trusted by Microsoft and", "is trusted by default in Mihrab and"), "نصفُ ترقيع"),
]
for label, rel, text, expect in CASES:
    new, why = P.apply_text(rel, text)
    report(new is None and bool(why) and expect in why, label, why)

# ── (٣) العربيّة ──────────────────────────────────────────────────────────────
print("── (٣) ترجماتُ المفاتيح الخمسة تصير نصَّ المالك ──")
pack = json.load(open(os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json"),
                      encoding="utf-8"))["contents"]
_A = "vs/workbench/contrib/authentication/browser/actions/"
MODULES = {EXT: _A + "manageTrustedExtensionsForAccountAction", MCP: _A + "manageTrustedMcpServersForAccountAction",
           CHAT: "vs/workbench/contrib/chat/browser/actions/chatLanguageModelActions"}
label = "موثوقٌ افتراضيًّا في " + B.NAME
AR = {
    "trustedExtensions": label, "trustedMcpServers": label, "trustedExtension": label,
    "trustedExtensionTooltip": "هذه الإضافة موثوقةٌ افتراضيًّا في " + B.NAME + "،\nولها وصولٌ دائم إلى هذا الحساب",
    "trustedMcpServerTooltip": "خادم MCP هذا " + label + "،\nوله وصولٌ دائم إلى هذا الحساب",
}
for rel, keys in KEYS.items():
    for k in keys:
        raw = pack.get(MODULES[rel], {}).get(k)
        got = B.rebrand(raw)[0].replace("\r\n", "\n") if raw else raw
        report(got == AR[k], f"‏{k}: «{AR[k]}»", got)

print(f"\n{ran - bad}/{ran} ✅")
sys.exit(1 if bad else 0)
