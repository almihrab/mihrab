# -*- coding: utf-8 -*-
"""ملاحظاتُ الإصدار [RN-01]: يبنيها المولِّدُ من `release-notes/` إلى `notes/` في الموقع.

المحرِّرُ داخل محرابٍ يطلب `<releaseNotesBaseUrl>/v<كبير>_<صغير>.md` (رقعةُ النواة ‎036‎)، والقاعدةُ
`release_notes` في urls.json تحت الموقع. فتُنشَر الملاحظاتُ مع الموقع على Pages عند كلّ دمج، بلا
ناشرٍ ولا مضيفٍ آخر. ونسخةُ المكتب تجلب من أصل `vscode-file://vscode-app`، فطلبُها عابرُ أصلٍ
يحتاج `Access-Control-Allow-Origin` — ويرسلها `*` ما يكتبه المولِّدُ في `_headers` [HOST-01].

والبوّاباتُ هنا لأنّ الفشلَ عند القارئ صامت: نصٌّ لا يبدأ بـ«# » يرفضه المحرِّرُ بـ`Invalid release
notes` ويرتدّ إلى المتصفّح، واسمٌ بغير الصيغة لا يُطلَب أبدًا، وتاريخٌ في المستقبل يصل القارئَ كاذبًا
(أُوقِع: كُتب «14 سبتمبر» قبل يومه). وكلُّ عطبٍ يُفشِل البناءَ لا يُتخطّى.

والمولِّدُ لا يقرأ الساعة [DET-01]: «في المستقبل» تُقاس بيومٍ يمرّره من يسأل — ‏test_urls بيوم اليوم
على كلّ ملاحظاتٍ حقيقيّة (فيحمرّ الطلبُ الذي يدمجها قبل يومها)، وبيومٍ ثابتٍ على العيّنات.
"""
import os
import re

from .data import SITE_DIR, render_urls

SRC = os.path.join(os.path.dirname(SITE_DIR), "release-notes")
NAME = re.compile(r"v\d+_\d+\.md")
DATE = re.compile(r"تاريخ الإصدار:\s*(\d{1,2})\s+(\S+)\s+(\d{4})")
AR_MONTHS = ("يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
             "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر")


class NotesError(ValueError):
    pass


def _days_in(year, month):
    if month == 2:
        return 29 if year % 4 == 0 and (year % 100 != 0 or year % 400 == 0) else 28
    return 30 if month in (4, 6, 9, 11) else 31


def note_problems(name, text, day=None):
    """أعطابُ ملفّ ملاحظاتٍ واحد (قائمةٌ فارغةٌ إن سلم). ‏`day` (‏`(سنة، شهر، يوم)` أو تاريخ) يفعّل
    «في المستقبل»؛ والمولِّدُ لا يمرّره."""
    out = []
    if not NAME.fullmatch(name):
        out.append("%s: اسمٌ لا يطلبه المحرِّر (المتوقَّع v<كبير>_<صغير>.md)" % name)
    if not re.match(r"#\s", text):
        out.append("%s لا يبدأ بـ«#» ثمّ فراغ — يرفضه المحرِّرُ بـInvalid release notes" % name)
    m = DATE.search(text)
    if not m:
        out.append("%s بلا سطر «تاريخ الإصدار: <يوم> <شهر> <سنة>»" % name)
        return out
    if m.group(2) not in AR_MONTHS:
        out.append("%s: شهرٌ غيرُ معروف «%s»" % (name, m.group(2)))
        return out
    stamped = (int(m.group(3)), AR_MONTHS.index(m.group(2)) + 1, int(m.group(1)))
    if not 1 <= stamped[2] <= _days_in(stamped[0], stamped[1]):
        out.append("%s: تاريخٌ لا وجودَ له «%s»" % (name, m.group(0)))
        return out
    if day is not None:
        today = (day.year, day.month, day.day) if hasattr(day, "year") else tuple(day)
        if stamped > today:
            out.append("%s يُعلِن تاريخًا في المستقبل: %04d-%02d-%02d (اليوم %04d-%02d-%02d)"
                       % ((name,) + stamped + today))
    return out


def build_notes(src=SRC):
    """⇒ {اسمُ الملفّ: نصُّه مُصيَّرًا} لكلّ `v*.md` في `release-notes/`؛ وأيُّ عطبٍ يرفع `NotesError`.

    ‏`README.md` شرحُ المسار لا ملاحظات: التمييزُ بالبادئة `v`، فأيُّ ملفٍّ يبدأ بها ادّعاءُ إصدار."""
    out, probs = {}, []
    for name in sorted(os.listdir(src)):
        if not (name.startswith("v") and name.endswith(".md")):
            continue
        with open(os.path.join(src, name), encoding="utf-8", newline="") as f:
            text = f.read()
        p = note_problems(name, text)
        if p:
            probs += p
            continue
        out[name] = render_urls(text)
    if probs:
        raise NotesError("؛ ".join(probs))
    if not out:
        raise NotesError("لا ملاحظاتِ إصدارٍ في release-notes/")
    return out
