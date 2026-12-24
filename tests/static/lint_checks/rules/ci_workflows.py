# -*- coding: utf-8 -*-
"""سيرُ عمل CI كلُّه: لا خطوةَ تحذف ذاكرةَ الأدوات (‏`$AGENT_TOOLSDIRECTORY`) بعد `setup-*`،
فيبقى بايثون 3.12 في كلّ وظيفة [CI-03]؛ وكلُّ خطوةٍ تشغّل L0 تشغّله مخلوطًا ببذرةٍ جديدة [TST-04].

فحصُ الخلط ومساعدُه منقولان من نقطة الدخول [TST-04]، إلّا أنّه صار يمشي نمطَ القاعدة
(‏`*.yml` و`*.yaml`) بدل `.github/workflows/*`. ويكتشف L0 (‏`_discover`) فحصَي الوحدة بلا سطرِ استيراد.
تشغيلُهما وحدَهما: ‏`python tests/static/lint_patchers.py --module rules.ci_workflows` (ثانية).
"""
import os
import re

from lint_checks._framework import ROOT, _read, check
from lint_checks._patterns import _pattern_files

PATTERN = ".github/workflows/*.y*ml"   # ‏‎.yml‎ و‎.yaml‎: يقرأ GitHub الاثنين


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


# ── L0 مخلوطٌ في كلّ خطوة CI [TST-04] (من نقطة الدخول)
def _l0_unshuffled(texts):
    """‏`{مسارُ ملفّ سير العمل: نصُّه}` ⇒ (أوامرُ L0 فيه، ما لا يُخلط منها). كلُّ أمرٍ بين ‏`&&` و`||` و`;` و`|`
    يُحكم عليه وحده، وما بعد `#` في أوّل السطر أو بعد مسافة تعليقٌ لا وسيط (‏`echo "#x"` ليس تعليقًا).
    - **يُعَدّ تشغيلًا لـ L0:** ‏`python` (‏`python3`، `python3.12`) أو `py`، في أوّل الأمر أو بعد مسافةٍ أو `/` أو `(`
      أو `&` أو علامةِ اقتباس (‏`VAR=1 python`، `timeout 900 python`، `.venv/bin/python`، `bash -c "python …"`)،
      بأيّ رايةٍ قبل الملفّ (‏`-X utf8`)، يشغّل lint_patchers.py بأيّ مسار — في `run:` على سطره، أو داخل كتلة
      ‏`run: |`، أو بعد `cd … &&`. وعلاماتُ الاقتباس والأقواسُ حول الوسائط تُنزع (‏`--shuffle"`، `5'`).
    - **لا يُعَدّ:** ‏`-m` في أيّ موضعٍ قبل الملفّ (‏`python -m pytest …`، `-mpytest`)، و`cat x.py lint_patchers.py`
      (قبل `py` نقطة)، و`--where` و`--help` (لا يشغّلان الفحوص).
    - **لا يُرى:** مفسّرٌ في متغيّر (‏`"$PY" …lint_patchers.py`): الشاهدُ ‏`len(runs) >= 3` يمسك غيابَ الخطوات
      القائمة، لا خطوةً جديدةً بهذه الصيغة.
    ويُخلط إن حمل ‏`--shuffle` بلا بذرةٍ بعده: البذرةُ الثابتة تعيد الترتيبَ نفسَه كلَّ مرّة."""
    runs, bad = [], []
    for wf, text in texts.items():
        for i, ln in enumerate(text.splitlines(), 1):
            s = ln.strip()
            for cmd in re.split(r"&&|\|\||;|\|", re.split(r"(?:^|\s)#", s, 1)[0]):
                m = re.search(r"(?:^|[\s/(&\x22\x27`])(?:python[\d.]*|py)(?:\.exe)?\s+(.*?)\blint_patchers\.py\b(.*)$", cmd)
                if not m or any(a.startswith("-m") for a in m.group(1).split()):
                    continue
                args = [a.strip("\x22\x27`()") for a in m.group(2).split()]  # bash -c "… --shuffle"
                if {"--where", "-h", "--help"} & set(args):
                    continue
                at = f"{wf}:{i}"
                runs.append(at)
                if "--shuffle" not in args:
                    bad.append(f"{at}  بلا --shuffle: {s}")
                elif args.index("--shuffle") + 1 < len(args) and args[args.index("--shuffle") + 1].isdigit():
                    bad.append(f"{at}  ببذرةٍ ثابتة: {s}")
    return runs, bad


@check("كلُّ خطوةٍ في CI تشغّل L0 تشغّله مخلوطًا ببذرةٍ جديدة (‏--shuffle بلا بذرة) [TST-04]",
       pattern=PATTERN)
def _ci_runs_l0_shuffled():
    """خطوةٌ تشغّل L0 مرتّبًا تُخفي فحصًا يعتمد على ما قبله؛ وببذرةٍ ثابتة تعيد الترتيبَ نفسَه كلَّ مرّة."""
    texts = {f: _read(os.path.join(ROOT, *f.split("/"))) for f in _pattern_files(ROOT, PATTERN)[0]}
    runs, bad = _l0_unshuffled(texts)
    # ‏شاهدٌ موجب: خطوةُ الفحص السريع، وخطوتا البناء (العاديّةُ وعلى المنبع).
    assert len(runs) >= 3, (f"‏{len(runs)} أوامرَ فقط تشغّل L0 في CI — تغيّرت صيغتُها؟ {runs}\n    "
                             "حدِّث `_l0_unshuffled` في tests/static/lint_checks/rules/ci_workflows.py [TST-04]")
    assert not bad, ("أوامرُ تشغّل L0 بلا خلط:\n    " + "\n    ".join(bad)
                     + "\n    — أضِف `--shuffle` بلا بذرة [TST-04]")
