# -*- coding: utf-8 -*-
"""‏`.github/workflows/build-matrix.yml`، سيرُ بناء الإصدار: وظيفةُ `build` تشغّل L0 بالمنبع مطلوبًا بعد
`bash build/build.sh`، بلا `if:` ولا `continue-on-error` [UP-01].

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module github.workflows.build_matrix_yml` (ثانية)،
و`--where .github/workflows/build-matrix.yml` يسرده.
"""
import os
import re

from lint_checks._framework import ROOT, _read, check


# ── المنبعُ مطلوبٌ في وظيفة البناء [UP-01] (من نقطة الدخول)
@check("المنبعُ مطلوبٌ في وظيفة البناء: ما يقرأ `.upstream` من L0 يُقاس في CI [UP-01]",
       subject=".github/workflows/build-matrix.yml")
def _upstream_required_in_build():
    """الأجزاءُ التي تمرّ من `_upstream()` تُطبَع «لم يُقَس» حيث يغيب المنبع، ولا تحمرّ إلّا
    تحت `MIHRAB_REQUIRE_UPSTREAM=1`. فإن سقطت الرايةُ من وظيفة البناء — وهي الموضعُ الوحيدُ
    في CI الذي فيه المنبع — عادت هذه الأجزاءُ لا تُقاس أبدًا، والسيرُ أخضر. رايةٌ تُصنَع ولا
    تُرفَع هي العلّةُ نفسُها التي صُنعت لأجلها."""
    wf = _read(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml"))
    m = re.search(r"(?m)^  build:\n", wf)
    assert m, "لا وظيفةَ `build` في build-matrix.yml [UP-01]"
    body = wf[m.end():]
    nxt = re.search(r"(?m)^  [\w-]+:\n", body)
    body = body[:nxt.start()] if nxt else body
    # تُقطَّع الوظيفةُ خطواتٍ بعد حذف التعليقات: المطابقةُ النصّيّة كانت تقبل `build.sh` في
    # تعليقٍ شاهدًا على الترتيب، وتقبل خطوةً عُطِّلت بـ`if:` أو `continue-on-error`.
    steps = []
    for ln in body.split("\n"):
        if ln.lstrip().startswith("#"):
            continue
        if re.match(r"^      - ", ln):
            steps.append([ln])
        elif steps:
            steps[-1].append(ln)
    steps = ["\n".join(s) for s in steps]
    flag = re.compile(r"(?m)MIHRAB_REQUIRE_UPSTREAM:\s*['\"]?1['\"]?\s*(#.*)?$|--require-upstream")
    mine = [i for i, s in enumerate(steps) if "tests/static/lint_patchers.py" in s and flag.search(s)]
    assert mine, ("وظيفةُ البناء لا تشغّل lint_patchers.py بـMIHRAB_REQUIRE_UPSTREAM='1' — "
                  "ما يقرأ `.upstream` من L0 لا يُقاس في CI أبدًا [UP-01]")
    i = mine[0]
    assert not re.search(r"(?m)^\s+(continue-on-error|if):", steps[i]), (
        "خطوةُ المنبع المطلوب مشروطةٌ أو لا تُفشِل السيرَ (`if:` أو `continue-on-error`) — "
        "فاحمرارُها لا يُحمِّر شيئًا [UP-01]")
    built = [j for j, s in enumerate(steps) if re.search(r"(?m)^\s+run:\s*bash build/build\.sh\s*$", s)]
    assert built and built[0] < i, (
        "لا خطوةَ `bash build/build.sh` قبل خطوة المنبع المطلوب — المنبعُ لم يُحضَّر بعد، "
        "فتحمرّ بلا عطب [UP-01]")
