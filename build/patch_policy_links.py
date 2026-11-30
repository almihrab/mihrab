#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ملفّاتُ السياسة المؤسّسيّة بلا رابطٍ إلى توثيق مايكروسوفت [BR-05] — الطبقة 3.

## العطب، مقيسًا على المشحون

ملفُّ ADML الذي يشحنه محرابٌ على ويندوز (`policies/en-us/Mihrab.adml`)، ومثلُه بيانُ
السياسة في تطبيق ماك، يصف سياسةَ `AllowedExtensions` بنصٍّ ينتهي بـ:

    More information: https://aka.ms/vscode/enterprise/extensions/allowed

أي أنّ مديرَ التقنية الذي يضبط محرابًا في مؤسّسته يُحال إلى توثيق Visual Studio Code
على نطاق مايكروسوفت، في الأداة التي يُعِدّ بها سياساتِ مؤسّسته. وهو الرابطُ الوحيد في
وصف السياسات كلِّها (قِيس على `policyData.jsonc`).

## ومن أين يأتي

`build/lib/policies/policyGenerator.ts` يولّد ملفّات السياسة من
`build/lib/policies/policyData.jsonc`، وهذا ملفٌّ **مولَّدٌ في المنبع ومودَعٌ فيه**
(‏`npm run export-policy-data` من `localize('extensions.allowed.policy', …)`). والمولِّدُ
لا يجلب ترجمةً بلا `resourceUrlTemplate` في `product.json` — وليس عندنا — فالنصُّ
الإنجليزيُّ هنا هو كلُّ ما يُشحَن.

## العلاج

يُحذَف السطرُ الأخير من الوصف وحده؛ يبقى الوصفُ جملتَين صحيحتَين عن السياسة. لا رابطَ
بديلًا: لا صفحةَ عندنا عن سياسات المؤسّسات، ورابطٌ إلى صفحةٍ لا توجد شرٌّ من غيابه.

ويُرقَّع **قبل** خطوة التوليد (تحقنه `patch_bundle_extensions.py` بعد `cd vscode`)،
لأنّ المولِّد يكتب الملفّاتِ في `.build/policies` ثمّ تنسخها gulp — وما يُكتَب بعد
ذلك لا يصل.

يتبع نهاياتِ الملفّ (LF أو CRLF) [CRLF-01]. مرّةٌ ثانيةٌ لا تغيّر شيئًا. كتابة ذرّيّة.
الاستعمال: python patch_policy_links.py <مسار policyData.jsonc>
"""
import os
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# المرساةُ ذيلُ الوصف ومعه علامةُ التنصيص الخاتمة: الرابطُ نفسُه يرد في وصف الإعداد
# (‏`markdownDescription`) في مصدر TS لا هنا، لكنّ تقييدَه بنهاية القيمة يمنع أن يُصاب
# نصٌّ غيرُه لو أضاف المنبعُ الجملةَ إلى وصفٍ ثانٍ — حينها يقع مرّتين فيُفشِل.
ANCHOR = ' More information: https://aka.ms/vscode/enterprise/extensions/allowed"'
REPLACEMENT = '"'
# ما يدلّ على أنّ الملفّ رُقِّع: ذيلُ الجملة التي تسبق الرابطَ صار خاتمةَ القيمة.
DONE = 'by restricting the use of unauthorized extensions."'


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_policy_links.py <مسار policyData.jsonc>", file=sys.stderr)
        return 2
    path = sys.argv[1]
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        print(f"⚠️ تعذّر فتح {path}: {e}", file=sys.stderr)
        return 1

    n = text.count(ANCHOR)
    if n == 0 and DONE in text:
        print("مُرقَّع مسبقًا — تخطٍّ.")
        return 0
    if n != 1:
        print(f"⚠️ رابطُ aka.ms في وصف AllowedExtensions وقع {n} مرّةً لا مرّةً واحدة — "
              "تغيّر المنبع. لا يُرقَّع موضعٌ لم يُقرأ [BR-05].", file=sys.stderr)
        return 1

    text = text.replace(ANCHOR, REPLACEMENT, 1)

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
        print(f"⚠️ تعذّر كتابة {path}: {e}", file=sys.stderr)
        return 1

    print("✅ رُقِّع policyData.jsonc (وصفُ AllowedExtensions بلا رابط aka.ms).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
