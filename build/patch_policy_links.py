#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رابطُ «الامتدادات المسموحة» إلى صفحة محراب لا إلى توثيق مايكروسوفت [BR-05] — الطبقة 3.

## العطب، مقيسًا على المشحون

وصفُ سياسة `AllowedExtensions` ينتهي بـ`More information: https://aka.ms/vscode/enterprise/extensions/allowed`،
فيُحال مديرُ التقنية الذي يضبط محرابًا إلى توثيق Visual Studio Code في ملفّ ADML على ويندوز
وفي بيان السياسة على ماك. ووصفُ الإعداد `extensions.allowed` في محرّر الإعدادات يحمل الرابطَ
نفسَه («Configure Allowed Extensions»).

## ومن أين يأتي، وما يُرقَّع

الرابطُ مكتوبٌ في مصدر vscode في موضعين من `extensionManagement.ts`: وصفُ الإعداد
(`markdownDescription`) ووصفُ السياسة (`localize('extensions.allowed.policy', …)`). ومن الثاني
يُولَّد `build/lib/policies/policyData.jsonc` المودَعُ في المنبع، ومنه يكتب `policyGenerator.ts`
ملفّاتِ السياسة في خطوة التغليف. فيُرقَّع الملفّان معًا: المولِّدُ يقرأ الأوّل، والواجهةُ الثاني.
والمولِّدُ لا يجلب ترجماتٍ بلا `resourceUrlTemplate` في `product.json` — وليس عندنا.

## العلاج

يُستبدَل الرابطُ بصفحة «سياسات المؤسّسات» في موقع محراب، عند قسم الامتدادات المسموحة. والرابطُ
**قيمةٌ واحدة** هنا (`LINK`)، يقيس `[BR-05]` في lint_patchers.py أنّها تشير إلى صفحةٍ في
`site/content/` وفي تنقّل الموقع وإلى عنوانٍ فيها. والترجمةُ العربيّة في `language-pack-ar` تحمل
الرابطَ نفسَه، ويقيسها الحارسُ نفسُه.

ويُرقَّع **قبل** خطوة التوليد (تحقنه `patch_bundle_extensions.py` بعد `cd vscode`)، لأنّ المولِّد
يكتب الملفّاتِ في `.build/policies` ثمّ تنسخها gulp — وما يُكتَب بعد ذلك لا يصل.

لكلّ ملفٍّ عددُ وقوعاتٍ منتظَر: أقلُّ أو أكثرُ منه يُفشِل (المنبعُ تغيّر، ولا يُرقَّع موضعٌ لم
يُقرأ). ومُرقَّعٌ سلفًا يُتخطّى. ويتبع نهاياتِ الملفّ (LF أو CRLF) [CRLF-01]. كتابة ذرّيّة.
الاستعمال: python patch_policy_links.py <جذر مصدر vscode>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# عناوينُ المشروع من urls.json. من المستودع: ‏`build/lib` بجواره. ومن نسخته في شجرة المنبع
# (‏build.sh ينسخه `.mihrab-patch-*.py` إلى `$ROOT/.upstream` ويشغّله سكربتُ المنبع هناك):
# ‏`MIHRAB_URLS_LIB` يصدّره build.sh، و`../build/lib` لمن يعيد بناءَ المنبع بيده بلا build.sh
# [URL-04]. ويُستورَد بلا بايتكود: لا يترك المرقِّعُ `__pycache__` في build/lib.
_HERE = os.path.dirname(os.path.abspath(__file__))
_LIB = next((d for d in (os.path.join(_HERE, "lib"), os.environ.get("MIHRAB_URLS_LIB", ""),
                         os.path.join(_HERE, os.pardir, "build", "lib"))
             if d and os.path.isfile(os.path.join(d, "urls.py"))), None)
if _LIB is None:
    sys.exit("❌ لا build/lib/urls.py بجوار المرقِّع ولا في MIHRAB_URLS_LIB ولا في ../build/lib — "
             "عناوينُ المشروع منه [URL-04]")
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
sys.path.insert(0, _LIB)
try:
    import urls  # noqa: E402
finally:
    sys.dont_write_bytecode = _dwb
    sys.path.remove(_LIB)

OLD = "https://aka.ms/vscode/enterprise/extensions/allowed"
LINK = urls.get("site") + "policies/#الامتدادات-المسموحة"

# ‏`FILES` مساراتٌ مجرّدة (يقرؤها المانيفست وL1)، وعددُ وقوعات الرابط في كلٍّ منها في `COUNT`.
FILES = [
    "build/lib/policies/policyData.jsonc",
    "src/vs/platform/extensionManagement/common/extensionManagement.ts",
]
COUNT = {
    "build/lib/policies/policyData.jsonc": 1,                                 # وصفُ السياسة
    "src/vs/platform/extensionManagement/common/extensionManagement.ts": 2,   # الإعدادُ والسياسة
}


def _patch(root, rel, count):
    """⇒ True نجاحًا أو تخطّيًا، False إخفاقًا."""
    path = os.path.join(root, *rel.split("/"))
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        print(f"⚠️ تعذّر فتح {rel}: {e}", file=sys.stderr)
        return False

    n = text.count(OLD)
    if n == 0 and text.count(LINK) == count:
        print(f"  ⏭️  {rel} — مُرقَّع مسبقًا.")
        return True
    if n != count:
        print(f"⚠️ {rel}: رابطُ aka.ms وقع {n} مرّةً والمنتظَرُ {count} — تغيّر المنبع. "
              "لا يُرقَّع موضعٌ لم يُقرأ [BR-05].", file=sys.stderr)
        return False

    text = text.replace(OLD, LINK)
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
        print(f"⚠️ تعذّر كتابة {rel}: {e}", file=sys.stderr)
        return False
    print(f"  ✅ {rel}")
    return True


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_policy_links.py <جذر مصدر vscode>", file=sys.stderr)
        return 2
    root = sys.argv[1]
    ok = True
    for rel in FILES:
        ok = _patch(root, rel, COUNT[rel]) and ok
    if not ok:
        print("❌ رقعةُ رابط الامتدادات المسموحة لم تكتمل.", file=sys.stderr)
        return 1
    print("✅ رابطُ الامتدادات المسموحة يشير إلى " + LINK)
    return 0


if __name__ == "__main__":
    sys.exit(main())
