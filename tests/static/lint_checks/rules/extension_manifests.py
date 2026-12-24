# -*- coding: utf-8 -*-
"""L0-4: كلُّ حزمة امتدادٍ (‏`extensions/*/package.json`) JSON صالح — يقرؤها البناءُ والمحرّرُ عند التحميل، وخطأٌ
نحويٌّ فيها يُسقط الامتدادَ كلَّه بلا كلمةٍ في الواجهة.

ويقيس الفحصُ الثاني (‏`_extension_ids_match_their_publisher`) أنّ كلَّ مُعرِّفِ امتدادٍ `publisher.name` مكتوبٍ بيدٍ في
شيفرة مجلّد الامتداد (‏‎.js‎ و‎.json‎ و‎.ts‎) يطابق ناشرَه في package.json الذي يطابقه PATTERN [EXT-01]. والنمطُ نمطُ الحزم
وحدها، فـ`--where` على ملفّ شيفرةٍ لا يسرد هذا الفحص وإن قرأه (نمطٌ يطابق كلَّ ما تحت المجلّد يكذب على `--where`).

نُقل من `_json_valid` في lint_checks/product.py، وفحصُ المُعرِّفات من نقطة الدخول [TST-04]: شرطٌ على كلّ ملفٍّ يطابق
النمط، فهو قاعدة. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُهما وحدَهما: ‏`python tests/static/lint_patchers.py --module rules.extension_manifests` (ثانية).
"""
import glob
import json
import os

from lint_checks._framework import ROOT, _read, check

PATTERN = "extensions/*/package.json"


@check("حزمُ الامتدادات (extensions/*/package.json) صالحةٌ JSON", pattern=PATTERN)
def _extension_manifests_json():
    paths = sorted(glob.glob(os.path.join(ROOT, *PATTERN.split("/"))))
    assert len(paths) > 1, (f"‏{PATTERN} يطابق أقلَّ من ملفّين — نُقلت الامتدادات؟ حدِّث PATTERN في tests/static/lint_checks/rules/extension_manifests.py، "
                            "وإلّا عمِيَ الفحص")
    bad = []
    for path in paths:
        try:
            with open(path, "r", encoding="utf-8") as f:
                json.load(f)
        except ValueError as e:
            bad.append(f"{os.path.relpath(path, ROOT).replace(os.sep, '/')}: {e}")
    assert not bad, "حزمُ امتداداتٍ ليست JSON صالحًا:\n    " + "\n    ".join(bad)


# ── مُعرِّفُ الامتداد المكتوب بيدٍ يطابق ناشرَه في package.json (من نقطة الدخول)
@check("مُعرِّفُ امتدادٍ مكتوبٌ بيدٍ يطابق ناشرَه [EXT-01]", pattern=PATTERN)
def _extension_ids_match_their_publisher():
    """مُعرِّفُ الامتداد `publisher.name` مكتوبٌ في مكانين لا يعرف أحدُهما الآخر.

    الأوّلُ `package.json` (الحقيقةُ التي يبني منها كلُّ شيء)، والثاني سلاسلُ نصٍّ
    في الشيفرة تُنادي `extensions.getExtension(...)`. وحين انتقل محرابٌ إلى منظّمته
    تغيّر الناشرُ إلى `mihrab` في ستّة `package.json` وأربعِ سلاسلَ —
    **ولا شيءَ كان يربط بينها.**

    قِيس بالطفرة: إعادةُ `publisher` في `mihrab-shell` وحدَه إلى القديم، مع بقاء
    `mihrab.mihrab-shell` في `import-settings.js` ⇒ ‎91/91‎ نجحت. و[ORG-01] لا يمسكه:
    هو يطابق مسارَ المستودع القديم بشَرطةٍ مائلة، لا اسمَ الناشر بنقطةٍ بعده.

    **والفشلُ عند المستخدم صامت**: `getExtension()` يردّ `undefined` فلا يجد مستورِدُ
    الإعدادات مصدرَه. لا استثناءَ يُرمى، ولا سطرَ في سجلّ.
    """
    import json as _json
    import re as _re

    ext_root = os.path.join(ROOT, PATTERN.split("/")[0])   # ‏الحقيقةُ ما يطابقه PATTERN، والسلاسلُ في شيفرة المجلّد نفسِه
    if not os.path.isdir(ext_root):
        return  # لا امتداداتٍ في هذا الفرع — تخطٍّ

    # الحقيقةُ تُقرأ من `package.json` ولا تُكتَب هنا: اسمُ الامتداد ⇐ ناشرُه.
    owner, where = {}, {}
    for pkg in sorted(glob.glob(os.path.join(ROOT, *PATTERN.split("/")))):
        d = os.path.basename(os.path.dirname(pkg))
        try:
            meta = _json.loads(_read(pkg))
        except ValueError as e:
            raise AssertionError(f"‏extensions/{d}/package.json غيرُ صالح: {e}")
        name, pub = meta.get("name"), meta.get("publisher")
        if name and pub:
            owner[name] = pub
            where[name] = f"extensions/{d}/package.json"
    assert len(owner) >= 5, f"لم يُقرأ إلّا {len(owner)} امتدادًا — الحارسُ يقيس الهواء"

    # ⛔ ولا يُشترَط ناشرٌ واحدٌ للجميع: `vscode-language-pack-ar` امتدادٌ **مورَّد**
    #    ناشرُه `arabic-dev`، وهو صحيحٌ كما هو. والسؤالُ المقيسُ هنا ليس «كم ناشرًا»
    #    بل «أيطابق كلُّ مُعرِّفٍ مكتوبٍ بيدٍ ناشرَ امتدادِه» — وهو ما يمسك الطفرةَ
    #    الحقيقيّة: `package.json` يقول ناشرًا والشيفرةُ تنادي آخرَ.

    NAMES = "|".join(_re.escape(n) for n in sorted(owner, key=len, reverse=True))
    ID = _re.compile(r"([A-Za-z0-9][A-Za-z0-9_-]*)\.(" + NAMES + r")\b")

    wrong, seen = [], 0
    for base, dirs, files in os.walk(ext_root):
        dirs[:] = [d for d in dirs if d not in ("node_modules", ".git", "__pycache__")]
        for fn in sorted(files):
            if not fn.endswith((".js", ".json", ".ts")):
                continue
            rel = os.path.relpath(os.path.join(base, fn), ROOT).replace(os.sep, "/")
            try:
                text = _read(os.path.join(base, fn))
            except (UnicodeDecodeError, OSError):
                continue
            for i, line in enumerate(text.splitlines(), 1):
                for m in ID.finditer(line):
                    prefix, ext = m.group(1), m.group(2)
                    seen += 1
                    if prefix != owner[ext]:
                        # **الطرفان معًا.** أوّلُ صياغةٍ ذكرت موضعَ السلسلة وحدَه — وهو
                        # غالبًا الطرفُ **السليم**. فالمطوّرُ المستعجلُ يفتح السطرَ
                        # المذكورَ ويُوافِقه مع الناشر الخاطئ، فيخضرّ الحارسُ وقد رسّخ
                        # العطبَ. رسالةٌ تجعل الإصلاحَ الخاطئَ أسهلَ من الصحيح عبءٌ لا حارس.
                        wrong.append(
                            f"{rel}:{i} يقول \u00ab{prefix}.{ext}\u00bb"
                            f"\n           بينما {where[ext]} يقول publisher = \u00ab{owner[ext]}\u00bb")

    # ثلاثةٌ بعد إزالة امتدادَين مدمجَين (2026-11-22): كانت أربعة.
    assert seen >= 3, (
        f"لم يُرَ إلّا {seen} مُعرِّفًا مكتوبًا بيد — إمّا أنّها زالت (فيُحدَّث الحارس) "
        "أو أنّ النمطَ كُسِر. لا يُترَك أخضرَ فارغًا.")
    assert not wrong, (
        "مُعرِّفُ امتدادٍ لا يطابق ناشرَه:\n       "
        + "\n       ".join(wrong[:20])
        + "\n       ← أحدُهما خطأ، والحقيقةُ في `package.json`: إن كان الناشرُ صحيحًا"
        + "\n         فصحّحِ السلسلة، وإلّا فصحّحِ `package.json` — ولا تُوافِقِ السلسلةَ"
        + "\n         ناشرًا خاطئًا لتُسكِت الحارس."
        + "\n       والفشلُ عند المستخدم صامت: getExtension() يردّ undefined بلا استثناءٍ ولا سجلّ.")
