#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رخصةُ محراب من مصدرٍ واحد: ملفُّ `LICENSE` في جذر المستودع [LIC-01].

    python build/lib/licensing.py rtf <خرج>   # ‏`LICENSE` بصيغة RTF، والجملةُ العربيّةُ فوقه

## أين تظهر الرخصة، ومن أين تأتي

  ‏`LICENSE` (المستودع)                ⇐ المصدر. نصُّ MIT كما هو، وأصحابُ الحقوق الأربعة
  ‏`resources/app/LICENSE.txt` (التطبيق) ⇐ `patch_license.py` ينسخ `LICENSE` فوق نسخة VSCodium
  صفحةُ الترخيص في مثبِّت ويندوز       ⇐ `patch_license.py` يكتب `rtf()` ويوجّه `code.iss` إليه
  ‏`LegalCopyright` في `Mihrab.exe`     ⇐ `patch_win_metadata.py` من `HOLDER` و`SPDX`
  ‏`README.md` (قسم «الرخصة»)          ⇐ يكتب `STATEMENT_AR` حرفًا، ويحرسه `tests/static/test_license.py`

## لماذا يبقى نصُّ `LICENSE` إنجليزيًّا خالصًا

الجملةُ العربيّة لا تُكتب في `LICENSE` نفسِه: أدواتُ كشف الرخص (ومنها ما يعرض «MIT» في صفحة المستودع)
تقارن النصَّ بنصّ MIT القياسيّ، وسطرٌ زائدٌ قبله قد يجعلها تقول «رخصةٌ غيرُ معروفة» — عكسُ ما نريد.
فالجملةُ تُضاف حيث يقرؤها إنسان: رأسُ صفحة المثبِّت، وقسمُ README.

## ولماذا أصحابُ الحقوق أربعة

محرابٌ مبنيٌّ على VSCodium وهو مبنيٌّ على VS Code، وMIT تشترط بقاءَ إشعار الحقوق في كلّ نسخة. فحذفُ سطور
المنبع من رخصتنا مخالفةٌ لرخصتهم. و`patch_license.py` يرفض البناءَ إن ظهر في رخصة المنبع صاحبُ حقٍّ
ليس في `LICENSE`.
"""
import io
import os
import re
import sys

# صاحبُ الحقوق كما يُكتب في كلّ مكان. لاتينيٌّ عمدًا: أدواتُ الجرد وخصائصُ الملفّ في ويندوز تقرؤه نصًّا.
HOLDER = "The Mihrab contributors"
# معرّفُ الرخصة (‏SPDX) — ‏`licenseName` في الهويّة، و`License:` في حزمة RPM.
SPDX = "MIT"
# الجملةُ العربيّةُ الواحدة. بلا تشكيل: تُعرض في معالج التثبيت بخطّ 9pt بجوار رسائل Inno غير المشكولة.
STATEMENT_AR = "محراب برمجية حرة ومفتوحة المصدر بترخيص MIT."
# تتمّتُها في المثبِّت، حيث يتبعها النصُّ الإنجليزيّ مباشرة.
INSTALLER_TAIL_AR = "النص الملزم للترخيص أدناه بالإنجليزية."

_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, os.pardir))

# ‏`Copyright (c) 2015 - present Microsoft Corporation` · ‏`Copyright (c) 2018-present The VSCodium contributors`
_COPYRIGHT = re.compile(r"^\s*Copyright\s*(?:\(c\)|©)?\s*[0-9]{4}(?:\s*-\s*(?:present|[0-9]{4}))?,?\s+(.+?)\s*$",
                        re.I | re.M)


def license_text(root=None):
    """نصُّ `LICENSE` بنهايات LF."""
    with io.open(os.path.join(root or _REPO, "LICENSE"), encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n")


def holders(text):
    """أصحابُ الحقوق في نصّ رخصة، بلا سنواتٍ ولا «All rights reserved» — للمقارنة لا للعرض."""
    out = []
    for m in _COPYRIGHT.finditer(text):
        name = re.sub(r"\.?\s*All rights reserved\.?$", "", m.group(1), flags=re.I).rstrip(". ")
        out.append(re.sub(r"\s+", " ", name))
    return out


def is_mit(text):
    """نصُّ MIT؟ (عنوانُه وجملةُ المنح وجملةُ الإشعار)"""
    flat = re.sub(r"\s+", " ", text)
    return (flat.lstrip().startswith("MIT License")
            and "Permission is hereby granted, free of charge, to any person obtaining a copy" in flat
            and "The above copyright notice and this permission notice shall be included in all copies" in flat)


def _rtf_escape(s):
    out = []
    for ch in s:
        cp = ord(ch)
        if ch in "\\{}":
            out.append("\\" + ch)
        elif 32 <= cp < 127:
            out.append(ch)
        elif cp > 0xFFFF:
            # خارج المستوى الأوّل: زوجٌ بديل، كلٌّ منهما `\u` بعددٍ موقَّع.
            v = cp - 0x10000
            for u in (0xD800 + (v >> 10), 0xDC00 + (v & 0x3FF)):
                out.append("\\u%d?" % (u - 0x10000))
        else:
            out.append("\\u%d?" % (cp if cp < 0x8000 else cp - 0x10000))
    return "".join(out)


def rtf(text=None):
    """صفحةُ الترخيص في المثبِّت: الجملةُ العربيّةُ من اليمين، ثمّ `LICENSE` من اليسار.

    ASCII خالص (العربيّةُ `\\uN?`)، فلا يتوقّف على ترميز ملفٍّ ولا على صفحةِ رموزِ النظام. وهذا ما يعجز عنه
    ‏`build/windows/rtf/make.sh` في VSCodium: يكتب البايتات كما هي تحت `\\ansi`، فتصير العربيّةُ رموزًا.
    الفقرةُ أسطرُها تُضمّ بمسافة (عرضُ الصفحة يلفّها)، إلّا سطورَ الحقوق: كلٌّ في سطره."""
    text = license_text() if text is None else text.replace("\r\n", "\n")
    paras = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        if all(_COPYRIGHT.match(ln) for ln in lines):
            paras.append("\\line\n".join(_rtf_escape(ln) for ln in lines))
        else:
            paras.append(_rtf_escape(" ".join(lines)))
    head = _rtf_escape(STATEMENT_AR + " " + INSTALLER_TAIL_AR)
    return ("{\\rtf1\\ansi\\ansicpg1252\\deff0\\uc1\n"
            "{\\fonttbl{\\f0\\fmodern\\fcharset0 Consolas;}{\\f1\\fswiss\\fcharset178 Segoe UI;}}\n"
            "\\viewkind4\n"
            "\\pard\\rtlpar\\qr\\sa240{\\rtlch\\f1\\fs22 " + head + "}\\par\n"
            + "".join("\\pard\\ltrpar\\ql\\sa160{\\ltrch\\f0\\fs18 " + p + "}\\par\n" for p in paras)
            + "}\n")


def main(argv):
    for _s in (sys.stdout, sys.stderr):   # ‏[ENC-01] الرسالةُ عربيّة، وطرفيّةُ ويندوز ليست UTF-8
        try:
            _s.reconfigure(encoding="utf-8")
        except (AttributeError, ValueError):
            pass
    if len(argv) == 3 and argv[1] == "rtf":
        with io.open(argv[2], "w", encoding="ascii", newline="\n") as f:
            f.write(rtf())
        return 0
    print("الاستعمال: python build/lib/licensing.py rtf <خرج>", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
