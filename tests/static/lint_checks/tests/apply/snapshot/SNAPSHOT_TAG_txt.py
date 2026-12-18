# -*- coding: utf-8 -*-
"""L0-6: لقطةُ L1 مواكِبةٌ لوسم المنبع المثبَّت: وسمُ `tests/apply/snapshot/SNAPSHOT_TAG.txt` = وسمُ upstream.json.

منقولٌ من lint_patchers.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد. سُمّيت css_layer.py حتى
TST-04 6هـ-2، وفيها كانت طبقةُ CSS كلُّها. تشغيلُها وحدَها:
‏`python tests/static/lint_patchers.py --module tests.apply.snapshot.SNAPSHOT_TAG_txt` (ثانية)، و`--where SNAPSHOT_TAG`
يسردها.
وما كان في css_layer.py انتقل إلى مراياه: حرّاسُ ورقة الزجاج إلى patches/mihrab_glass_css.py، وحارسا ورقة الاتّجاه إلى
patches/mihrab_rtl_css.py، وحارسُ ورقة الهويّة إلى patches/mihrab_identity_css.py (وجدولُ أصنافها إلى المساعد _css.py)،
وحقنُ ورقتَي الهويّة والزجاج في مسار البناء إلى build/patch_workbench_rtl.py، ووصلُ الخطّ بعد البناء إلى
build/patch_workbench_font.py، وحرّاسُ افتراضات القشرة إلى extensions/mihrab_shell/package_json.py، ولونُ التطبيق ومظهرُ
الزجاج إلى extensions/mihrab_welcome/accent_color_js.py، ومقروئيّةُ التبويبات وشريطُ العنوان إلى
extensions/mihrab_themes/gen_themes.py.
"""
import json
import os

from lint_checks._framework import ROOT, check


@check("لقطة L1 مواكِبة لوسم المنبع المثبَّت (upstream.json)",
       subject="tests/apply/snapshot/SNAPSHOT_TAG.txt", reads=["upstream.json"])
def _snapshot_matches_upstream():
    # يُغلق حلقيّة L1-في-CI: لو رُقِّي المنبع دون refresh_snapshot، يصير الفحص على لقطة
    # قديمة بلا معنى. نُلزِم أنّ وسم اللقطة = وسم upstream.json (وإلّا: حدِّث اللقطة).
    tag_file = os.path.join(ROOT, "tests", "apply", "snapshot", "SNAPSHOT_TAG.txt")
    up_file = os.path.join(ROOT, "upstream.json")
    # ‏اللقطةُ متتبَّعة، فغيابُها مسارٌ خاطئ لا «فرعٌ بلا لقطة»: نقلُ `apply/` دون تحديث هذا السطر
    # كان سيُحوِّل الفحصَ إلى نجاحٍ صامت [TST-02].
    assert os.path.isfile(tag_file), "لا %s — هل نُقلت اللقطة؟" % os.path.relpath(tag_file, ROOT)
    assert os.path.isfile(up_file), "لا upstream.json في الجذر %s" % ROOT
    up_tag = json.load(open(up_file, encoding="utf-8")).get("vscodium", {}).get("tag", "")
    snap_tag = ""
    for line in open(tag_file, encoding="utf-8"):
        if "tag:" in line:
            snap_tag = line.split("tag:", 1)[1].strip()
            break
    assert snap_tag == up_tag, (
        f"لقطة L1 ({snap_tag}) ≠ وسم المنبع ({up_tag}) — شغّل `python tests/apply/refresh_snapshot.py` بعد ترقية المنبع؛ "
        "لا تحرّر SNAPSHOT_TAG.txt باليد: يخضرّ الفحصُ واللقطةُ قديمة")
