# -*- coding: utf-8 -*-
"""‏`docs/milestones.md`: لوحُ الحالة الوحيد [DR-01] لا يحيل إلى معدوم، وما يقبل الإرساءَ فيه مُرسًى: كلُّ معرّفِ مُصابٍ
يذكره موجودٌ في سجلّ المُصابات، وكلُّ حكمٍ سلبيٍّ في `docs/` يذكره اللوحُ ويقرؤه حارسٌ في `tests/`.

ويمشي الثاني أسماءَ ملفّات المستودع وشجرتَي `docs/` و`tests/` ولا يعلنها في `reads` (يعلن السجلَّ ومحمِّلَه
وحدهما): مرجعٌ يطابق كلَّ ما تحت المجلّد يكذب على `--where`.

منقولةٌ من نقطة الدخول كما هي [TST-04]. يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module docs.milestones_md` (ثوانٍ)، و`--where docs/milestones.md` يسردها.
"""
import os
import re
import urllib.parse

from lint_checks._framework import ROOT, _read, check
from lint_checks._mutants import _mutants_spec


# ── لوحُ الحالة لا يحيل إلى معدوم، وما يقبل الإرساءَ فيه مُرسًى [DR-01] (من نقطة الدخول)
@check("روابط لوح الحالة [DR-01]: كلّ رابط نسبيّ في milestones.md يحلّ إلى ملفٍّ موجود",
       subject="docs/milestones.md")
def _milestones_links_resolve():
    """لوحُ الحالة الوحيدُ لا يجوز أن يحيل إلى معدوم.

    وحّدنا المصادرَ في `milestones.md` ثمّ صار أوّلَ ما يقرؤه القادمُ الجديد — فرابطٌ ميّتٌ
    فيه أسوأُ من تناقضٍ في ثلاثة ملفّات: التناقضُ يُكتشَف، والرابطُ الميّتُ يُقرأ إهمالًا.
    """
    path = os.path.join(ROOT, "docs", "milestones.md")
    if not os.path.isfile(path):
        return
    base = os.path.dirname(path)
    dead = []
    for target in re.findall(r"\]\(([^)#]+?)(?:#[^)]*)?\)", _read(path)):
        if target.startswith(("http://", "https://", "mailto:")):
            continue
        resolved = os.path.normpath(os.path.join(base, urllib.parse.unquote(target)))
        if not os.path.exists(resolved):
            dead.append(target)
    assert not dead, (
        "روابطُ نسبيّةٌ ميّتةٌ في لوح الحالة الوحيد: " + " · ".join(dead) + " [DR-01]")


@check("صدقُ لوح الحالة [DR-01]: معرّفُ مُصابٍ يُذكَر موجود · وحكمٌ سلبيٌّ مذكورٌ يقرؤه حارس",
       subject="docs/milestones.md", reads=["tests/meta/mutants_spec.py", "tests/meta/mutants"])
def _milestones_claims_are_anchored():
    """‏**لا يقرأ هذا الفحصُ نثرًا ولا يحكم على 🟡 و⏳.**

    الحالاتُ نفسُها (🟢/🟡/⏳/⛔) حكمٌ بشريٌّ لا يُقاس، وفحصٌ يحاول تكذيبَها بتحليل
    جملٍ عربيّةٍ يبطل عند أوّل إعادة صياغة — وتنفيذُه الرخيصُ يقتضي **قائمةً ثانيةً
    مكتوبةً بيدنا**، أي لوحَ حالةٍ ثانيًا ينجرف. وذاك عينُ ما يمنعه [DR-01].

    فيُحرَس **ما يقبل الإرساء** وحدَه — رابطان ثنائيّا الاتّجاه:

      ‏(١) كلُّ معرّفِ مُصابٍ يذكره اللوحُ موجودٌ في سجلّ المُصابات (‏`tests/meta/mutants/`). اللوحُ يسمّي
          حرّاسًا «شُوهدوا وهم يحمرّون»؛ ومعرّفٌ يُعاد تسميتُه أو يُحذَف يُبقي على اللوح
          **دعوى مشاهدةٍ لا شاهدَ لها**.
      ‏(٢) كلُّ ملفِّ حكمٍ **سلبيٍّ** في `docs/` يُذكَر في اللوح، **ويقرؤه حارسٌ حيٌّ** في
          `tests/`. الإغلاقُ السلبيُّ قرارُ «لا يُشحَن هذا»، وقرارٌ بلا حارسٍ يُنقَض
          بيدٍ حسنةِ النيّة بعد ستّة أشهر ولا شيءَ يصرخ. والنموذجُ: حارسٌ في `tests/`
          يقرأ وجودَ ملفّ الحكم، فرفعُ الحكم يبدأ بحذفه.

    وشاهدُ التفعيل قبل التأكيدات: **وُجِد ما يُفحَص أصلًا**.
    """
    board_path = os.path.join(ROOT, "docs", "milestones.md")
    board = _read(board_path)
    try:
        known = {m["id"] for m in _mutants_spec().load(ROOT, check_order=False)["mutants"]}
    except _mutants_spec().SpecError:
        raise AssertionError("سجلُّ المُصابات لا يُقرأ — سببُه في فحص [TST-05] أعلاه") from None

    # ‏(١) معرّفاتُ المُصابات — تُلتقَط من الشولات المائلة، فلا نصَّ حرًّا يُخمَّن.
    quoted = set(re.findall(r"`([a-z0-9]+(?:-[a-z0-9]+){2,})`", board))
    cited = {q for q in quoted if q in known or q.replace("-", "_") in known}
    # مرشَّحٌ يشبه معرّفَ مُصابٍ ولا يوجد: إمّا مُصابٌ أُعيدت تسميتُه، وإمّا **اسمُ ملفّ**
    # (بادئةُ ملفِّ حكمٍ مثلًا). فيُستثنى ما يقابله أو يُبادِئ اسمَ ملفٍّ في الشجرة.
    SKIP = {".git", "node_modules", ".upstream", "__pycache__", ".toolchain", "public"}
    stems = set()
    for base, dirs, files in os.walk(ROOT):
        dirs[:] = [d for d in dirs if d not in SKIP]  # التقليمُ في المكان: بلا هذا يُمسَح `.upstream`
        stems.update(os.path.splitext(f)[0] for f in files)
    ghosts = sorted(q for q in quoted - cited
                    if "." not in q
                    and not any(st == q or st.startswith(q) for st in stems)
                    and any(q.startswith(pre) for pre in {i.split("-")[0] for i in known}))
    assert not ghosts, (
        "معرّفاتُ مُصاباتٍ يذكرها لوحُ الحالة ولا وجودَ لها في سجلّ المُصابات: "
        + " · ".join(ghosts) + " — دعوى «شوهد وهو يحمرّ» بلا شاهد [DR-01].")
    assert cited, (
        "لا معرّفَ مُصابٍ واحدًا في لوح الحالة — إمّا زال جدولُ الحرّاس، وإمّا تغيّرت "
        "صياغتُه فصار هذا التأكيدُ أخضرَ على العدم.")

    # ‏(٢) أحكامُ الإغلاق السلبيّ: تُعرَف من عنوان الملفّ نفسِه لا من قائمةٍ عندنا.
    judgments = []
    for name in sorted(os.listdir(os.path.join(ROOT, "docs"))):
        if not name.endswith(".md"):
            continue
        head = _read(os.path.join(ROOT, "docs", name)).splitlines()[0]
        if re.search(r"مُغلَق\S*\s+سلب", head):
            judgments.append(name)
    # لا حدَّ أدنى لعددها: الحكمان اللذان كانا هنا خصّا اللغةَ المدمجةَ وأُزيلا معها
    # (2026-11-22). وشاهدُ التفعيل في (١) أعلاه، فالفحصُ لا يقيس العدمَ بغيابهما.
    unlinked = [n for n in judgments if n not in board and urllib.parse.quote(n) not in board]
    assert not unlinked, (
        "أحكامٌ سلبيّةٌ لا يذكرها لوحُ الحالة الوحيد: " + " · ".join(unlinked)
        + " — قرارُ «لا يُشحَن» غيرُ مرئيٍّ لمن يقرأ اللوح [DR-01].")
    unguarded = []
    for n in judgments:
        seen = False
        for base, _dirs, files in os.walk(os.path.join(ROOT, "tests")):
            if "node_modules" in base or "__pycache__" in base:
                continue
            for f in files:
                if f.endswith((".py", ".mjs", ".js", ".json", ".sh")) and n in _read(os.path.join(base, f)):
                    seen = True
                    break
            if seen:
                break
        if not seen:
            unguarded.append(n)
    assert not unguarded, (
        "أحكامٌ سلبيّةٌ **لا يقرؤها حارسٌ واحد**: " + " · ".join(unguarded)
        + " — «لا يُشحَن هذا» بلا حارسٍ يُنقَض بيدٍ حسنةِ النيّة ولا شيءَ يصرخ. "
        "اكتب حارسًا في tests/ يذكر اسمَ ملفّ الحكم ويفشل حين يُشحَن ما مُنِع.")
