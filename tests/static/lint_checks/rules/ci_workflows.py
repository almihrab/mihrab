# -*- coding: utf-8 -*-
"""سيرُ عمل CI كلُّه: لا خطوةَ تحذف ذاكرةَ الأدوات (‏`$AGENT_TOOLSDIRECTORY`) بعد `setup-*`، فيبقى بايثون 3.12 في كلّ وظيفة [CI-03].

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module rules.ci_workflows` (ثانية).
"""
import os
import re

from lint_checks._framework import ROOT, _read, check

PATTERN = ".github/workflows/*.yml"


# ── ذاكرةُ الأدوات تبقى بعد setup-* [CI-03] (من نقطة الدخول)
@check("بايثون ‎3.12‎ يبقى في كلّ وظيفة: لا خطوةَ تحذف ذاكرةَ الأدوات بعد setup-python [CI-03]",
       pattern=PATTERN)
def _setup_python_survives_cleanup():
    """تحريرُ المساحة على لينكس يحذف `$AGENT_TOOLSDIRECTORY` (‏/opt/hostedtoolcache)، وفيه بايثون الذي ثبّتته
    setup-python. فإن جاء الحذفُ بعدها جرت الخطواتُ اللاحقة ببايثون النظام (3.10 على ubuntu-22.04)، وL0 يحتاج
    ‎3.12‎ (‏sys.monitoring)، فتحمرّ وظيفةُ لينكس وحدها ولا عطبَ في الشيفرة. وكذلك كلُّ أداةٍ تثبّتها ‎setup-*‎
    (‏node وgo وjava) في الذاكرة نفسها. والحذفُ يُعرف بالمتغيّرين أو بالمسار أو بإجراء free-disk-space الشائع.
    ولا يفرغ الفحصُ بصمت: ملفٌّ فيه ‎steps:‎ بلا خطوةٍ مقروءة (إزاحةٌ أخرى) يُحمِّر، ووظيفةُ البناء تحذف ثمّ تثبّت."""
    tool = re.compile(r"actions/setup-(?:python|node|go|java)@")
    wipe_re = re.compile(r"AGENT_TOOLSDIRECTORY|RUNNER_TOOL_CACHE|hostedtoolcache|free-disk-space|rm -rf[^\n]*\s/opt(?:/\*|/?\s|/?$)")
    ordered = False
    for wf_name in sorted(os.listdir(os.path.join(ROOT, ".github", "workflows"))):
        if not wf_name.endswith((".yml", ".yaml")):
            continue
        wf = _read(os.path.join(ROOT, ".github", "workflows", wf_name))
        read = 0
        for job in re.split(r"(?m)^  (?=[\w-]+:\n)", wf)[1:]:
            name = job.split(":", 1)[0]
            steps = []
            for ln in job.split("\n"):
                if ln.lstrip().startswith("#"):
                    continue
                if re.match(r"^      - ", ln):
                    steps.append([ln])
                elif steps:
                    steps[-1].append(ln)
            steps = ["\n".join(x) for x in steps]
            read += len(steps)
            py = [i for i, x in enumerate(steps) if tool.search(x)]
            wipe = [i for i, x in enumerate(steps) if wipe_re.search(x)]
            late = [i for i in wipe if py and py[0] < i]
            assert not late, (
                f"{wf_name} ‏{name}: خطوةٌ تحذف ذاكرةَ الأدوات (‏$AGENT_TOOLSDIRECTORY) بعد setup-* — يذهب "
                "بايثون ‎3.12‎ وتجري الخطواتُ اللاحقة ببايثون النظام [CI-03]")
            if wf_name == "build-matrix.yml" and name == "build" and wipe and py and wipe[0] < py[0]:
                ordered = True
        assert read or not re.search(r"(?m)^\s+steps:", wf), (
            f"{wf_name}: فيه ‎steps:‎ ولم تُقرأ منه خطوة — تغيّرت الإزاحة، فالفحصُ أعمى عنه [CI-03]")
    assert ordered, ("وظيفةُ build في build-matrix.yml لا تحذف ذاكرةَ الأدوات ثمّ تثبّت بايثون — تغيّر شكلُها، "
                     "فالفحصُ لا يرى ما صُنع له [CI-03]")
