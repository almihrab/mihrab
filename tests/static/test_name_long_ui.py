# -*- coding: utf-8 -*-
"""[BR-14] جملُ الواجهة التي يقرؤها المستخدم تسمّي المنتجَ «محراب» لا «Mihrab».

  ‏(١) ‏`patch_name_long_ui.py` على شجرة VSCodium من لقطة L1 لكلّ نظام، بنهايات LF وCRLF: لا يبقى `nameShort` إلّا
      ما ليس جملةً للمستخدم (‏KEPT)، والوسمُ بعدده قبل nameLong، ولم يتغيّر سطرٌ غيرُ سطور الاسم، ولم يتغيّر فيها غيرُ
      الاسم، ونهاياتُ الأسطر كما دخلت، والمرّةُ الثانيةُ لا تغيّر.
  ‏(٢) ما لا يُرقَّع: موضعٌ ناقصٌ أو زائد، ونصفُ ترقيع — فشلٌ بلا كتابة.
  ‏(٣) العربيّة: كلُّ جملةٍ رُقِّعت لها ترجمةٌ عربيّة (في الحزمة بمفتاحها، أو في الملحق بنصّها الإنجليزيّ) تحمل {0}،
      ولا «لـ{0}» ولا «لـ {0}» (‏«لـمحراب»). بلا ترجمةٍ يقرأ المستخدمُ «محراب» وسطَ جملةٍ إنجليزيّة، وهذا أسوأ.

    python tests/static/test_name_long_ui.py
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


P = _load("_name_long_ui", os.path.join(ROOT, "build", "patch_name_long_ui.py"))
VT = _load("_vscodium_tree", os.path.join(ROOT, "tests", "apply", "vscodium_tree.py"))

# {ملفّ: مفاتيحُ الجمل المرقَّعة}: عددُها عددُ المواضع، ومنها تُقرأ الترجمات في (٣).
KEYS = {
    "src/vs/code/electron-main/app.ts": ["confirmOpenMessageWorkspace", "confirmOpenMessageFolder",
                                         "confirmOpenMessageFileOrFolder"],
    "src/vs/code/electron-main/main.ts": ["innoSetupActive", "secondInstanceAdmin", "secondInstanceNoResponse",
                                          "statusWarning"],
    "src/vs/platform/native/electron-main/nativeHostMainService.ts": ["warnEscalation", "warnEscalationUninstall"],
    "src/vs/workbench/contrib/extensions/browser/extensionsActions.ts": ["update product"],
    "src/vs/workbench/contrib/issue/electron-browser/issueReporterEditorPane.ts": [
        "screenRecordingPermissionDenied", "screenRecordingPermissionDeniedGeneric"],
    "src/vs/workbench/contrib/mcp/browser/mcpWorkbenchService.ts": ["mcp.configuration.userLocalValue"],
    "src/vs/workbench/contrib/mcp/common/mcpLanguageModelToolContribution.ts": ["mcp.tool.warning"],
    "src/vs/workbench/contrib/remoteTunnel/electron-browser/remoteTunnel.contribution.ts": [
        "tunnel.enable.session.description"],
    "src/vs/workbench/contrib/url/browser/trustedDomainsValidator.ts": ["openExternalLinkAt"],
    "src/vs/workbench/contrib/workspace/browser/workspace.contribution.ts": ["workspaceStartupTrustDetails",
                                                                            "folderStartupTrustDetails"],
    "src/vs/workbench/contrib/workspace/browser/workspaceTrustEditor.ts": ["untrustedDescription"],
    "src/vs/workbench/electron-browser/window.ts": ["runningAsRoot"],
    "src/vs/workbench/services/extensionManagement/browser/extensionBisect.ts": ["done.detail2"],
    "src/vs/workbench/services/integrity/electron-browser/integrityService.ts": ["integrity.prompt"],
    "src/vs/workbench/services/policies/browser/accountPolicyGateContribution.ts": [
        "managedSettingsRefresh.notification.pending", "managedSettingsRefresh.dialog.noToken",
        "managedSettingsRefresh.dialog.noUrl", "managedSettingsRefresh.dialog.httpError",
        "managedSettingsRefresh.dialog.malformed", "managedSettingsRefresh.dialog.network"],
}
# ما يبقى قصيرًا عمدًا، وليس جملةً للمستخدم: رسالةُ اختبارات الامتدادات في سطر الأوامر، ومسارُ ‎.icns،
# ونسخةُ المنتج في مُبلِّغ المشكلات (يقرؤها فريقُ المنبع).
KEPT = {"src/vs/code/electron-main/main.ts": 1,
        "src/vs/platform/native/electron-main/nativeHostMainService.ts": 1,
        "src/vs/workbench/contrib/issue/electron-browser/issueReporterEditorPane.ts": 1}
_REF = r"(product|productService|this\.productService|this\._productService)"
_CALL = re.compile(r"localize\(\s*'([^']+)',\s*(\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*')")


def _sites(text, needle):
    """⇒ [(المفتاح، رقمُ موضع الاسم)] لكلّ `needle`: نداءُ ‏localize الذي يحويه، ورقمُ الوسيط بعد الجملة.
    العدُّ بالفواصل في العمق صفر بعد الجملة، فوسيطٌ فيه أقواسٌ وفواصلُ (‏getPathLabel(…, { … })) يُعَدّ واحدًا.
    وحدُّه: وسيطٌ نصّيٌّ أو تعليقٌ فيه فاصلةٌ قبل الاسم يُخطئ الرقم؛ لا شيءَ من ذلك في المواضع اليوم، والخطأُ يُفشِل
    غالبًا (رقمٌ لا تحمله الجملة)."""
    out, pos = [], 0
    while (at := text.find(needle, pos)) >= 0:
        pos = at + 1
        call = None
        for m in _CALL.finditer(text, 0, at):
            call = m
        if call is None:
            out.append((None, None))
            continue
        depth, commas = 0, 0
        for ch in text[call.end():at]:
            if ch in "([{":
                depth += 1
            elif ch in ")]}":
                depth -= 1
                if depth < 0:
                    break
            elif ch == "," and depth == 0:
                commas += 1
        out.append((call.group(1), commas - 1) if depth >= 0 else (None, None))
    return out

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


report(sorted(KEYS) == sorted(P.FILES), "‏KEYS والمرقِّعُ على الملفّات نفسِها",
       sorted(set(KEYS) ^ set(P.FILES)))
WANT = {rel: sum(n for _, n, _ in P.EDITS.get(rel, [])) for rel in P.FILES}
report(all(WANT[rel] == len(KEYS.get(rel, [])) for rel in P.FILES), "عددُ المواضع في المرقِّع = عددُ الجمل في KEYS",
       {rel.rsplit("/", 1)[1]: (WANT[rel], len(KEYS.get(rel, []))) for rel in P.FILES
        if WANT[rel] != len(KEYS.get(rel, []))})

# ── (١) على شجرة VSCodium ─────────────────────────────────────────────────────
print("── (١) المرقِّعُ على شجرة VSCodium من اللقطة ──")
for os_name in VT.OSES:
    trees = VT.build_from_snapshot(SNAP, ROOT, list(P.FILES), _pristine, os_name)
    for rel in P.FILES:
        base = trees[rel]
        short = rel.rsplit("/", 1)[1]
        want, kept = WANT[rel], KEPT.get(rel, 0)
        if base is None:
            report(False, f"[{os_name}] {short} في الشجرة")
            continue
        report(base.count("nameShort") == want + kept, f"[{os_name}] {short}: ‏nameShort {want + kept} مرّةً قبل الترقيع",
               base.count("nameShort"))
        for eol in ("\n", "\r\n"):
            tag = f"[{os_name}·{'CRLF' if eol != chr(10) else 'LF'}] {short}"
            src = base.replace("\n", eol)
            new, why = P.apply_text(rel, src)
            report(why is None and new is not None, f"{tag} طُبِّق", why)
            if new is None:
                continue
            report(new.count("nameShort") == kept, f"{tag} لا ‏nameShort إلّا ما ليس جملةً ({kept})",
                   new.count("nameShort"))
            report(new.count(P.MARK) == want and len(re.findall(re.escape(P.MARK) + _REF + r"\.nameLong", new)) == want,
                   f"{tag} الوسمُ قبل nameLong {want} مرّة")
            gone, added = _diff(src.replace(eol, "\n"), new.replace(eol, "\n"))
            report(len(gone) == len(added) == want, f"{tag} لم يتغيّر غيرُ سطور الاسم", (len(gone), len(added)))
            expect = [re.sub(_REF + r"\.nameShort", r"\1.nameLong", l, count=1) for l in gone]
            report([l.replace(P.MARK, "") for l in added] == expect, f"{tag} لم يتغيّر في السطر غيرُ الاسم",
                   (added[:1], expect[:1]))
            if eol == "\n":
                sites = _sites(new, P.MARK)
                report(sorted(k for k, _ in sites if k) == sorted(KEYS[rel]) and all(k for k, _ in sites),
                       f"{tag} كلُّ سطرٍ مرقَّعٍ داخلَ localize لمفتاحٍ من KEYS", sites)
            same_eol = ("\r" not in new) if eol == "\n" else (new.count("\n") == new.count("\r\n"))
            report(same_eol, f"{tag} نهاياتُ الأسطر كما دخلت")
            again, w = P.apply_text(rel, new)
            report(w == "skip" and again == new, f"{tag} المرّةُ الثانيةُ لا تغيّر")

# ── (٢) ما لا يُرقَّع ─────────────────────────────────────────────────────────
print("── (٢) ما لا يُرقَّع: فشلٌ بلا ترقيع ──")
_APP, _MAIN = P.FILES[0], P.FILES[1]
_POLICY = "src/vs/workbench/services/policies/browser/accountPolicyGateContribution.ts"
app, main, pol = _pristine(_APP), _pristine(_MAIN), _pristine(_POLICY)
_root = "again after {0} has started.\", productService.nameShort"
CASES = [
    ("فتحٌ من تطبيقٍ خارجيّ: موضعٌ ثالثٌ غائب (منبعٌ تغيّر)", _APP,
     app.replace("toString(true), this.productService.nameShort", "toString(true), this.productService.nameLong", 1),
     "تغيّر المنبع"),
    ("السياسات: جملةٌ سابعة", _POLICY, pol + "\n// x.\", this.productService.nameShort\n", "تغيّر المنبع"),
    ("‎--status: نصُّها تغيّر", _MAIN, main.replace(_root, _root.replace("started.", "started!")), "تغيّر المنبع"),
    ("نصفُ ترقيع: الوسمُ والقديمُ معًا", _MAIN, "// " + P.MARK + "\n" + main, "نصفُ ترقيع"),
    ("نصفُ ترقيع: وسمٌ ناقص", _APP, P.apply_text(_APP, app)[0].replace(P.MARK, "", 1), "نصفُ ترقيع"),
    ("نصفُ ترقيع: الوسمُ بعدده والقديمُ باقٍ", _MAIN, P.apply_text(_MAIN, main)[0] + "\n// " + _root + "\n", "نصفُ ترقيع"),
    ("نصفُ ترقيع: وسمٌ زائدٌ بلا موضع", _POLICY, P.apply_text(_POLICY, pol)[0] + "\n// " + P.MARK + "\n", "نصفُ ترقيع"),
    ("نصفُ ترقيع: الوسمُ باقٍ والاسمُ عاد قصيرًا", _MAIN,
     P.apply_text(_MAIN, main)[0].replace(P.MARK + "productService.nameLong", P.MARK + "productService.nameShort", 1),
     "نصفُ ترقيع"),
]
for label, rel, text, expect in CASES:
    new, why = P.apply_text(rel, text)
    report(new is None and bool(why) and expect in why, label, why)

# ── (٣) العربيّة ──────────────────────────────────────────────────────────────
print("── (٣) لكلّ جملةٍ مرقَّعةٍ ترجمةٌ عربيّة تقرأ الاسمَ في موضعه ──")
pack = json.load(open(os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json"),
                      encoding="utf-8"))["contents"]
supp = json.load(open(os.path.join(ROOT, "build", "mihrab_ar_supplement.json"), encoding="utf-8"))
for rel, keys in sorted(KEYS.items()):
    src = _pristine(rel)
    slot = {k: s for k, s in _sites(src, ".nameShort") if k}
    mod = rel[len("src/"):-len(".ts")]
    for key in keys:
        m = re.search(r"localize\(\s*'" + re.escape(key) + r"',\s*(\"(?:[^\"\\]|\\.)*\"|'(?:[^'\\]|\\.)*')", src)
        if not m:
            report(False, f"‏{key}: الجملةُ في {rel.rsplit('/', 1)[1]}")
            continue
        en = m.group(1)[1:-1].replace("\\'", "'").replace('\\"', '"').replace("\\n", "\n")
        ar = pack.get(mod, {}).get(key) or supp.get(en)
        name = "{%d}" % slot.get(key, -1)   # موضعُ الاسم في الجملة: {1} في جمل app.ts، و{0} في غيرها
        ok = (bool(ar) and name in en and name in ar and bool(re.search(r"[؀-ۿ]", ar))
              and not re.search(r"لـ ?" + re.escape(name), ar))
        report(ok, f"‏{key} (الاسمُ {name}): «{(ar or '')[:50]}»", ar or "بلا ترجمة")

print(f"\n{ran - bad}/{ran} ✅")
sys.exit(1 if bad else 0)
