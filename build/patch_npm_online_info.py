#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إعدادُ npm.fetchOnlinePackageInfo يوقف كلَّ ما يتّصل بسجلّ npm من package.json [NPM-01] — الطبقة 3.

## العطب، مقيسًا

امتدادُ npm المدمج يقترح أسماءَ الحزم وأرقامَ إصداراتها في package.json ويصفها حين تمرّ عليها. وفي المنبع
‏`isEnabled()` «مفعَّلةٌ» متى وُجد npm على الجهاز **أيًّا كان الإعداد** (‏`this.npmCommandPath || this.onlineEnabled()`)،
فمع الإعداد false ونسخةِ npm مثبَّتة:
  • يبقى البحثُ في registry.npmjs.org حين تكتب اسمَ حزمة (‏`collectPropertySuggestions`)؛
  • ويشغّل المحرّرُ ‏`npm view` الذي يتّصل بالسجلّ بنفسه (‏`fetchPackageInfo`).
قِيس على محراب 1.143.18337: بحثٌ في السجلّ، و‏npm view مرّتين، والإعدادُ false. وبلا npm: صفرُ اتّصالات.

## ما يُرقَّع

في ‏extensions/npm/src/features/packageJSONContribution.ts:
  • ‏`isEnabled()` يتبع الإعدادَ وحده.
  • ‏`fetchPackageInfo` لا يشغّل npm ولا يطلب شيئًا والإعدادُ مطفأ: يبلغها ‏`resolveSuggestion` بلا ‏`isEnabled()`.
وفي ‏extensions/npm/package.json: الإعدادُ في ‏`restrictedConfigurations`. الامتدادُ يعمل في المجلّد غير الموثوق (‏`limited`)
ولا يحمي إعداداتِه، فكان ‏.vscode/settings.json في مستودعٍ لم تثق به يعيد البحثَ في السجلّ والإعدادُ مطفأٌ عندك. والمحميُّ
لا تُقرأ قيمتُه من مساحة العمل إلّا بعد الثقة بها (‏configurationExtensionPoint.ts)، كما يفعل المنبعُ لإعداداتِ markdown وphp.
فالإعدادُ false يعطي ما يعطيه المنبعُ بلا npm وبالإعداد false: لا اقتراحَ ولا وصفَ من السجلّ. والثمن: تغيب معه قائمتا
الحزم الشائعة والنطاقات (‏@types/ وأخواته) المحفوظتان في الامتداد، وسطرُ «الإصدار المثبَّت» (‏`npm ls`): ‏npm قد يسأل سجلَّه عن إصدارٍ أحدثَ منه
وهو يشغّل أمرًا محلّيًّا. والإعدادُ true يعطي سلوكَ المنبع كما هو. وافتراضُه false في قشرة محراب (‏extensions/mihrab-shell).

كلُّ مرساةٍ تقع مرّةً واحدة وإلّا يفشل البناء. ومُرقَّعٌ سلفًا يُتخطّى. يتبع نهاياتِ الملفّ [CRLF-01]. كتابةٌ ذرّيّة.
والحارس: tests/static/lint_checks/build/patch_npm_online_info.py يشغّل الدالّتين المرقَّعتين ويقرأ الحماية.
الاستعمال: python patch_npm_online_info.py <جذر مصدر vscode>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "mihrab-npm-online-setting"
_TS, _PKG = FILES = [
    "extensions/npm/src/features/packageJSONContribution.ts",
    "extensions/npm/package.json",
]

# {ملفّ: (وسمُ المُرقَّع سلفًا، عددُه، [(المرساة، الاستبدال)])}. التعليقاتُ المُدرَجة ASCII (فحصُ hygiene في المنبع)، وJSON بلا تعليق.
PLAN = {
    _TS: (MARK, 2, [
        ("\tprivate isEnabled() {\n"
         "\t\treturn this.npmCommandPath || this.onlineEnabled();\n"
         "\t}\n",
         "\tprivate isEnabled() {\n"
         "\t\t// " + MARK + ": the setting alone decides. `npm view` and the registry search reach the\n"
         "\t\t// registry too, so an installed npm must not turn them on when the user turned the setting off.\n"
         "\t\treturn this.onlineEnabled();\n"
         "\t}\n"),
        ("\t\tif (!this.isValidNPMName(pack)) {\n"
         "\t\t\treturn undefined; // avoid unnecessary lookups\n"
         "\t\t}\n",
         "\t\tif (!this.isValidNPMName(pack)) {\n"
         "\t\t\treturn undefined; // avoid unnecessary lookups\n"
         "\t\t}\n"
         "\t\tif (!this.onlineEnabled()) {\n"
         "\t\t\treturn undefined; // " + MARK + ": resolveSuggestion reaches here without isEnabled()\n"
         "\t\t}\n"),
    ]),
    _PKG: ('"restrictedConfigurations"', 1, [
        ('    "untrustedWorkspaces": {\n'
         '      "supported": "limited",\n'
         '      "description": "%workspaceTrust%"\n'
         '    }\n',
         '    "untrustedWorkspaces": {\n'
         '      "supported": "limited",\n'
         '      "description": "%workspaceTrust%",\n'
         '      "restrictedConfigurations": [\n'
         '        "npm.fetchOnlinePackageInfo"\n'
         '      ]\n'
         '    }\n'),
    ]),
}


def apply_text(rel, text):
    """⇒ (النصّ الجديد، None) نجاحًا · (None، سبب) إخفاقًا · (text، "skip") مُرقَّعًا سلفًا."""
    mark, want, edits = PLAN[rel]
    if rel == _PKG and mark in text:
        # المنبعُ قد يحمي إعداداتٍ له يومًا: المُرقَّعُ سلفًا ما فيه مفتاحُنا، لا ما فيه القائمةُ وحدَها.
        import json
        try:
            restricted = json.loads(text)["capabilities"]["untrustedWorkspaces"]["restrictedConfigurations"]
        except (ValueError, KeyError, TypeError):
            restricted = None
        if not isinstance(restricted, list) or "npm.fetchOnlinePackageInfo" not in restricted:
            return None, ("في package.json قائمةُ restrictedConfigurations بلا npm.fetchOnlinePackageInfo — أضافها المنبع؟ "
                          "اقرأها وحدِّث المرساةَ في PLAN")
        return text, "skip"
    if mark in text:
        if text.count(mark) != want:
            return None, f"الوسمُ {text.count(mark)} مرّةً لا {want}: نصفُ ترقيع. أعِده من المنبع ثمّ رقِّع من جديد"
        return text, "skip"
    nl = "\r\n" if "\r\n" in text else "\n"
    for anchor, replacement in edits:
        a = anchor.replace("\n", nl)
        n = text.count(a)
        if n != 1:
            return None, "مرساةٌ وقعت " + str(n) + " مرّةً لا 1 — تغيّر المنبع: " + anchor.strip()[:90]
        text = text.replace(a, replacement.replace("\n", nl))
    return text, None


def _patch(root, rel):
    path = os.path.join(root, *rel.split("/"))
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        print(f"⚠️ تعذّر فتح {rel}: {e}", file=sys.stderr)
        return False
    new, why = apply_text(rel, text)
    if why == "skip":
        print(f"  ⏭️  {rel} — مُرقَّع مسبقًا.")
        return True
    if new is None:
        print(f"❌ {rel}: {why} [NPM-01]", file=sys.stderr)
        return False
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
        print(f"⚠️ تعذّر كتابة {rel}: {e}", file=sys.stderr)
        return False
    print(f"  ✅ {rel}")
    return True


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_npm_online_info.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    ok = True
    for rel in FILES:
        ok = _patch(sys.argv[1], rel) and ok
    if not ok:
        print("❌ رقعةُ معلومات حزم npm لم تكتمل.", file=sys.stderr)
        return 1
    print("✅ إعدادُ npm.fetchOnlinePackageInfo يوقف البحثَ في سجلّ npm و‏npm view، ولا يعيده مجلّدٌ غيرُ موثوق [NPM-01]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
