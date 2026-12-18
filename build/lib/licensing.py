#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""رخصةُ محراب من مصدرٍ واحد: ملفُّ `LICENSE` في جذر المستودع [LIC-01].

    python build/lib/licensing.py rtf <خرج>   # ‏`LICENSE` بصيغة RTF، والجملةُ العربيّةُ فوقه

## أين تظهر الرخصة، ومن أين تأتي

  ‏`LICENSE` (المستودع)                          ⇐ المصدر. نصُّ MIT كما هو، وأصحابُ الحقوق الأربعة
  ‏`resources/app/LICENSE.txt` (التطبيق)           ⇐ `patch_license.py` ينسخ `LICENSE` فوق نسخة VSCodium
  صفحةُ الترخيص في مثبِّت ويندوز                 ⇐ `patch_license.py` يكتب `rtf()` ويوجّه `code.iss` إليه
  ‏`LegalCopyright` في `Mihrab.exe`               ⇐ `patch_win_metadata.py` من `HOLDER` و`SPDX`
  ‏`licenseName` (‏product-overrides/product.json) ⇐ `SPDX` مكتوبًا، ومنه `License:` في RPM و`project_license` في appdata
  ‏`license` في `extensions/mihrab-*/package.json` ⇐ `SPDX`
  ‏`README.md` (قسم «الرخصة»)                    ⇐ `STATEMENT_AR` حرفًا
  ‏`docs/سياسة-توقيع-الشيفرة.md` (‏LegalCopyright) ⇐ مكتوبٌ يدويًّا بصيغة `patch_win_metadata.py`
ويحرس الجدولَ كلَّه `tests/static/test_license.py`.

## لماذا يبقى نصُّ `LICENSE` إنجليزيًّا خالصًا

الجملةُ العربيّة لا تُكتب في `LICENSE` نفسِه: أدواتُ كشف الرخص (ومنها ما يعرض «MIT» في صفحة المستودع)
تقارن النصَّ بنصّ MIT القياسيّ، وسطرٌ زائدٌ قبله قد يجعلها تقول «رخصةٌ غيرُ معروفة» — عكسُ ما نريد.
فالجملةُ تُضاف حيث يقرؤها إنسان: رأسُ صفحة المثبِّت، وقسمُ README.

## ولماذا أصحابُ الحقوق أربعة

محرابٌ مبنيٌّ على VSCodium وهو مبنيٌّ على VS Code، وMIT تشترط بقاءَ إشعار الحقوق في كلّ نسخة. فحذفُ سطور
المنبع من رخصتنا مخالفةٌ لرخصتهم. و`patch_license.py` يرفض البناءَ إن ظهر في رخصة المنبع صاحبُ حقٍّ
ليس في `LICENSE`. **وسطرُ حقوقٍ لا يُفهم يرفضه كذلك** (‏`NoticeError`): لو تُجوهل لما عُدّ مفقودًا، فيُحذف
الإشعارُ صامتًا — وهو بالضبط ما يُمنع.
"""
import io
import os
import re
import sys

# صاحبُ الحقوق كما يُكتب في كلّ مكان. لاتينيٌّ عمدًا: أدواتُ الجرد وخصائصُ الملفّ في ويندوز تقرؤه نصًّا.
HOLDER = "The Mihrab contributors"
# معرّفُ الرخصة (‏SPDX) — ‏`licenseName` في الهويّة، و`License:` في حزمة RPM.
SPDX = "MIT"
# الجملةُ العربيّةُ الواحدة. بلا تشكيل: تُعرض في معالج التثبيت بخطٍّ صغيرٍ بجوار رسائل Inno غير المشكولة.
STATEMENT_AR = "محراب برمجية حرة ومفتوحة المصدر بترخيص MIT."
# تتمّتُها في المثبِّت، حيث يتبعها النصُّ الإنجليزيّ. خبرٌ جديدٌ لا تكرارٌ لعنوان الصفحة («وهي بالإنجليزيّة» كانت
# فيه وفي المربّع معًا): العنوانُ يقول «اقرأ واقبل»، والمربّعُ يقول ما الرخصةُ وأيُّ نصٍّ هو الملزم.
INSTALLER_TAIL_AR = "والنص الإنجليزي أدناه هو الملزم."

# نصُّ MIT القياسيّ بعد العنوان وسطور الحقوق (‏SPDX: MIT). يُقارَن به حرفًا بعد توحيد المسافات.
MIT_BODY = (
    'Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated '
    'documentation files (the "Software"), to deal in the Software without restriction, including without limitation '
    'the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and '
    'to permit persons to whom the Software is furnished to do so, subject to the following conditions: '
    'The above copyright notice and this permission notice shall be included in all copies or substantial portions '
    'of the Software. '
    'THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO '
    'THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE '
    'AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF '
    'CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER '
    'DEALINGS IN THE SOFTWARE.'
)
_MIT_TITLES = {"mit license", "the mit license", "the mit license (mit)"}

_REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir, os.pardir))

# سطرُ إشعار: يبدأ بـ`Copyright` أو `Portions Copyright` أو `SPDX-FileCopyrightText:` أو `(c)` أو `©`.
# ‏(ونصُّ MIT نفسُه يذكر «copyright» في وسط جملتين — ليستا سطرَي إشعار، ولا تبدآن به.)
_NOTICE = re.compile(r"^\s*(?:portions\s+)?(?:copyright\b|spdx-filecopyrighttext\s*:|\(c\)\s|©)", re.I)
_YEAR = r"[0-9]{4}(?:\s*[-–—]\s*(?:present|[0-9]{4}))?"
# ما بعد بادئة الإشعار: ‏`(c)` أو `©` إن بقيت، ثمّ سنواتٌ اختياريّة (قائمةٌ بفواصل، ومداها بأيّ شَرطة)، ثمّ الاسم —
# وأوّلُه حرف: سطرٌ بلا اسمٍ (‏`Copyright (c) 2020`) لا يُطابِق فيُرفض.
_HOLDER = re.compile(
    r"^\s*(?:\(c\)|©)?\s*(?:" + _YEAR + r"(?:\s*,\s*" + _YEAR + r")*\s*,?)?\s*(?P<name>[^\W\d_].*?)\s*$", re.I)
_RESERVED = re.compile(r"[.,]?\s*all rights reserved\.?$", re.I)


class NoticeError(ValueError):
    """سطرُ حقوقٍ لا يُستخرج منه صاحبُه. ‏`args[0]` قائمةُ السطور."""


def license_text(root=None):
    """نصُّ `LICENSE` بنهايات LF."""
    with io.open(os.path.join(root or _REPO, "LICENSE"), encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n")


def _clean(text):
    return text.lstrip("\ufeff").replace("\r\n", "\n")


_GRANT = re.compile(r"^\s*permission is hereby granted\b", re.I)


def _split_head(text):
    """(رأسُ الرخصة، متنُها): الرأسُ ما قبل «Permission is hereby granted»، وفيه وحده سطورُ الحقوق.

    فسطرٌ ملفوفٌ من المتن يبدأ بـ`COPYRIGHT HOLDERS BE LIABLE` لا يُعدّ إشعارًا: لو عُدّ لسقط من المتن (فليس MIT)
    ولصار «HOLDERS BE LIABLE…» صاحبَ حقوق."""
    lines = _clean(text).split("\n")
    for i, ln in enumerate(lines):
        if _GRANT.match(ln):
            return lines[:i], lines[i:]
    return lines, []


def holders(text):
    """أصحابُ الحقوق في رأس رخصة (‏`_split_head`)، بلا سنواتٍ ولا «All rights reserved» — للمقارنة لا للعرض.

    سطرُ إشعارٍ لا يُستخرج منه اسمٌ يرفع `NoticeError`: تجاهُله يعني أنّه لا يُعدّ مفقودًا إن لم يكن عندنا."""
    out, bad = [], []
    for line in _split_head(text)[0]:
        notice = _NOTICE.match(line)
        if not notice:
            continue
        m = _HOLDER.match(line[notice.end():])
        name = _RESERVED.sub("", m.group("name")).rstrip(". ") if m else ""
        if not name:
            bad.append(line.strip())
            continue
        out.append(re.sub(r"\s+", " ", name))
    if bad:
        raise NoticeError(bad)
    return out


def is_mit(text):
    """نصُّ MIT القياسيّ حرفًا (بعد توحيد المسافات)، بعنوانه وسطور حقوقه — لا أكثر ولا أقلّ."""
    head, body = _split_head(text)
    lines = [ln for ln in head if not _NOTICE.match(ln)] + body
    while lines and not lines[0].strip():
        lines.pop(0)
    if not lines or lines[0].strip().lower() not in _MIT_TITLES:
        return False
    return re.sub(r"\s+", " ", " ".join(lines[1:])).strip() == MIT_BODY


# ويستعملها كذلك `build/patch_installer_privacy.py` لصفحة الخصوصيّة في المثبِّت [INS-PRIV].
def rtf_escape(s):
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
            # ‏`\uN` عددٌ موقَّعٌ بـ16 بتًّا: ما فوق 0x7FFF يُكتب سالبًا.
            out.append("\\u%d?" % (cp if cp < 0x8000 else cp - 0x10000))
    return "".join(out)


def rtf(text=None):
    """صفحةُ الترخيص في المثبِّت: الجملةُ العربيّةُ من اليمين، ثمّ `LICENSE` من اليسار.

    ASCII خالص (العربيّةُ `\\uN?`)، فلا يتوقّف على ترميز ملفٍّ ولا على صفحةِ رموزِ النظام. وهذا ما يعجز عنه
    ‏`build/windows/rtf/make.sh` في VSCodium: يكتب البايتات كما هي تحت `\\ansi`، فتصير العربيّةُ رموزًا.
    الفقرةُ أسطرُها تُضمّ بمسافة (عرضُ الصفحة يلفّها)، إلّا سطورَ الحقوق: كلٌّ في سطره.
    وخطُّ الجملة العربيّة يُضبط للاتّجاهين (‏`\\f1` و`\\af1`): «MIT» فيها لاتينيّةٌ، وبلا `\\f1` ترجع إلى `\\deff0`."""
    text = license_text() if text is None else _clean(text)
    paras = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [ln.strip() for ln in block.split("\n") if ln.strip()]
        if all(_NOTICE.match(ln) for ln in lines):
            paras.append("\\line\n".join(rtf_escape(ln) for ln in lines))
        else:
            paras.append(rtf_escape(" ".join(lines)))
    head = rtf_escape(STATEMENT_AR + " " + INSTALLER_TAIL_AR)
    return ("{\\rtf1\\ansi\\ansicpg1252\\deff0\\uc1\n"
            "{\\fonttbl{\\f0\\fmodern\\fcharset0 Consolas;}{\\f1\\fswiss\\fcharset178 Segoe UI;}}\n"
            "\\viewkind4\n"
            "\\pard\\rtlpar\\qr\\sa240{\\f1\\af1\\fs20\\afs20 " + head + "}\\par\n"
            + "".join("\\pard\\ltrpar\\ql\\sa160{\\f0\\fs18 " + p + "}\\par\n" for p in paras)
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
