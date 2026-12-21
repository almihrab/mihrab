# -*- coding: utf-8 -*-
"""‏`tests/lexicon/check_lexicon.mjs`: الاختبارُ السلوكيّ لمعجم عناوين الإعدادات يجري في CI بمصرِّف المنبع المثبَّت
[BR-15 · T53].

كان يشترط ‏tsc من شجرة المنبع، فلا يجري في CI (بلا ‎.upstream‎) ولا على أكثر الأجهزة، ومُعلَنًا «بلا مُصاب».
الآن تثبّت وظيفةُ patch-layer في ci.yml ‏typescript بإصدار ‏`toolchain.typescript` في upstream.json وتمرّره بـ‏MIHRAB_TSC.
وهذا الفحصُ يشترط تلك الخطوة بشكلها، ويقارن الإصدارَ المثبَّت بقفل المنبع حيث المنبعُ حاضر.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module tests.lexicon.check_lexicon_mjs` (ثانية)،
و`--where tests/lexicon/check_lexicon.mjs` يسردها.
"""
import json
import os
import re

from lint_checks._framework import ROOT, _read, _upstream, check

_GUARD = "tests/lexicon/check_lexicon.mjs"


def _ci_steps(text):
    """خطواتُ ملفّ سير عمل (‏`      - ` في كلّ وظيفة) بعد حذف أسطر التعليق."""
    steps = []
    for ln in text.split("\n"):
        if ln.lstrip().startswith("#"):
            continue
        if re.match(r"^      - ", ln):
            steps.append([ln])
        elif steps and not re.match(r"^  \S|^    \S", ln):
            steps[-1].append(ln)
    return ["\n".join(x) for x in steps]


def _ci_job_of(ci, needle):
    """نصُّ الوظيفة (‏`  <اسم>:` تحت jobs) التي يقع فيها `needle` في سطرٍ غيرِ تعليق، بلا أسطر التعليق؛ أو None."""
    jobs, cur = [], None
    for ln in ci.split("\n"):
        if ln.lstrip().startswith("#"):
            continue
        if re.match(r"^  [\w-]+:\s*$", ln):
            cur = [ln]
            jobs.append(cur)
        elif re.match(r"^\S", ln):
            cur = None
        elif cur is not None:
            cur.append(ln)
    hits = ["\n".join(j) for j in jobs if any(needle in x for x in j)]
    return hits[0] if len(hits) == 1 else None


def _ci_lexicon_step_errors(ci):
    """أخطاءُ خطوة المعجم في ci.yml (قائمةٌ فارغة = سليمة). نصٌّ لا ملفّ، فيُختبر ذاتيًّا."""
    mine = [st for st in _ci_steps(ci) if _GUARD in st]
    if len(mine) != 1:
        return [f"{len(mine)} خطوةً تشغّل {_GUARD} في ci.yml، والمطلوبُ واحدة"]
    st, errs = mine[0], []
    if re.search(r"""(?m)^\s+(?:-\s+)?["']?(continue-on-error|if|shell)["']?\s*:""", st):
        errs.append("خطوةُ المعجم مشروطةٌ أو لا تُفشِل السير أو بصدفةٍ أخرى (`if:`/`continue-on-error`/`shell:`)")
    # ‏والوظيفةُ التي تحويها كذلك: ‏`if:` أو `continue-on-error` على الوظيفة كلِّها يُسقط الإلزامَ والخطوةُ سليمة.
    job = _ci_job_of(ci, _GUARD)
    if job is None:
        errs.append("لا وظيفةَ واحدةً تحت jobs تُعرف بها خطوةُ المعجم — لا يُقاس شرطُها")
    elif re.search(r"""(?m)^    ["']?(continue-on-error|if)["']?\s*:""", job):
        errs.append("الوظيفةُ التي تحوي خطوةَ المعجم مشروطةٌ أو لا تُفشِل السير (`if:`/`continue-on-error` في مستواها)")
    # الإصدارُ من upstream.json لا رقمٌ مكتوب: يُقرأ في متغيّرٍ ثمّ يُثبَّت به.
    var = re.search(r"""(?m)^\s+(\w+)=\$\(python3? -c "[^"\n]*\['toolchain'\]\['typescript'\][^"\n]*"\)\s*$""", st)
    npm = re.search(r"""(?m)^\s+npm (?:i|install)\b([^\n]*)--prefix "?([^"\s]+)"? "?typescript@\$\{?(\w+)\}?"?\s*$""", st)
    if not var:
        errs.append("لا سطرَ يقرأ toolchain.typescript من upstream.json في متغيّر")
    if not npm:
        errs.append("لا سطرَ `npm i … --prefix <مجلّد> typescript@$<متغيّر>`")
    elif var and npm.group(3) != var.group(1):
        errs.append(f"npm يثبّت typescript@${npm.group(3)} والإصدارُ مقروءٌ في {var.group(1)}")
    if npm and "--ignore-scripts" not in npm.group(1):
        errs.append("npm بلا --ignore-scripts: سكربتاتُ التثبيت تجري في CI")
    # الاختبارُ آخرُ أمر، ومصرِّفُه من المجلّد نفسِه.
    lines = [ln.strip() for ln in st.split("\n") if ln.strip()]
    last = lines[-1] if lines else ""
    m = re.fullmatch(r'MIHRAB_TSC="?([^"\s]+)"? node ' + re.escape(_GUARD), last)
    if not m:
        errs.append(f"آخرُ أمرٍ في الخطوة ليس `MIHRAB_TSC=<مصرِّف> node {_GUARD}` — بل «{last[:80]}»")
    elif npm and m.group(1) != npm.group(2) + "/node_modules/typescript/lib/tsc.js":
        errs.append(f"MIHRAB_TSC={m.group(1)} ليس مصرِّفَ ما ثبّته npm في {npm.group(2)}")
    return errs


def _lock_compiler_version(lock_text):
    """إصدارُ المصرِّف الفعليّ في package-lock.json للمنبع: ‏typescript المسمّى في ‏node_modules/@typescript/old إن غلّفه
    ‏@typescript/typescript6، وإلّا ‏node_modules/typescript نفسُه. ‏None إن لم يُعرف."""
    pk = json.loads(lock_text).get("packages", {})
    old = pk.get("node_modules/@typescript/old")
    if old and old.get("name") == "typescript":
        return old.get("version")
    top = pk.get("node_modules/typescript")
    if top and top.get("name", "typescript") == "typescript":
        return top.get("version")
    return None


_GOOD_STEP = """jobs:
  patch-layer:
    runs-on: ubuntu-latest
    steps:
      - name: L0 — المعجم
        run: |
          TS_VERSION=$(python -c "import json; print(json.load(open('upstream.json', encoding='utf-8'))['toolchain']['typescript'])")
          npm i --no-save --no-package-lock --ignore-scripts --no-audit --no-fund --prefix "$RUNNER_TEMP/tsc" "typescript@$TS_VERSION"
          MIHRAB_TSC="$RUNNER_TEMP/tsc/node_modules/typescript/lib/tsc.js" node tests/lexicon/check_lexicon.mjs
"""


@check("معجمُ العناوين سلوكيًّا في CI: خطوةٌ في ci.yml تثبّت tsc المنبع من upstream.json وتمرّره بـMIHRAB_TSC وتُفشِل السير، "
       "والإصدارُ = قفلُ المنبع [BR-15 · T53]",
       subject=_GUARD, reads=[".github/workflows/ci.yml", "upstream.json", "tests/run.sh"])
def _lexicon_runs_in_ci():
    # ‏اختبارٌ ذاتيّ: السليمةُ تمرّ، وكلُّ عطبٍ يُعرف يحمرّ.
    assert _ci_lexicon_step_errors(_GOOD_STEP) == [], _ci_lexicon_step_errors(_GOOD_STEP)
    bad = {
        "مشروطة": _GOOD_STEP.replace("        run: |", "        continue-on-error: true\n        run: |"),
        "رقمٌ مكتوب": _GOOD_STEP.replace('"typescript@$TS_VERSION"', '"typescript@6.0.3"'),
        "بلا --ignore-scripts": _GOOD_STEP.replace("--ignore-scripts ", ""),
        "بلا MIHRAB_TSC": _GOOD_STEP.replace('MIHRAB_TSC="$RUNNER_TEMP/tsc/node_modules/typescript/lib/tsc.js" ', ""),
        "مصرِّفٌ آخر": _GOOD_STEP.replace('MIHRAB_TSC="$RUNNER_TEMP/tsc/', 'MIHRAB_TSC="$RUNNER_TEMP/other/'),
        "أمرٌ بعده": _GOOD_STEP.rstrip("\n") + "\n          true\n",
        "بلا خطوة": "",
        "وظيفةٌ مشروطة": _GOOD_STEP.replace("    runs-on:", "    if: false\n    runs-on:"),
        "وظيفةٌ لا تُفشِل": _GOOD_STEP.replace("    runs-on:", "    continue-on-error: true\n    runs-on:"),
    }
    for why, text in bad.items():
        assert _ci_lexicon_step_errors(text), f"_ci_lexicon_step_errors لا يعضّ على «{why}»"
    lock_wrapped = json.dumps({"packages": {
        "node_modules/typescript": {"version": "6.0.2", "name": "@typescript/typescript6"},
        "node_modules/@typescript/old": {"version": "6.0.3", "name": "typescript"}}})
    lock_plain = json.dumps({"packages": {"node_modules/typescript": {"version": "5.9.3"}}})
    assert _lock_compiler_version(lock_wrapped) == "6.0.3", "_lock_compiler_version يقرأ الغلافَ لا المصرِّف"
    assert _lock_compiler_version(lock_plain) == "5.9.3", "_lock_compiler_version لا يقرأ typescript غيرَ مغلَّف"

    # ‏الواقع: الخطوةُ في ci.yml، والإصدارُ المثبَّت رقمٌ كامل.
    errs = _ci_lexicon_step_errors(_read(os.path.join(ROOT, ".github", "workflows", "ci.yml")))
    assert not errs, "خطوةُ المعجم في ci.yml: " + "؛ ".join(errs)
    pinned = json.loads(_read(os.path.join(ROOT, "upstream.json")))["toolchain"].get("typescript", "")
    assert re.fullmatch(r"\d+\.\d+\.\d+", pinned), (
        f"toolchain.typescript={pinned!r} في upstream.json ليس إصدارًا كاملًا x.y.z (مدًى يثبّت ما يصادف يومَ التشغيل)")
    # ‏وrun.sh يشغّله بـMIHRAB_TSC كذلك، لا بشجرة المنبع وحدَها.
    runsh = _read(os.path.join(ROOT, "tests", "run.sh"))
    assert re.search(r'(?m)^LEX_TSC="\$\{MIHRAB_TSC:-\}"$', runsh) and '[[ -f "$LEX_TSC" ]]' in runsh, (
        "tests/run.sh يتخطّى المعجم بلا شجرة المنبع ولو ضُبط MIHRAB_TSC")
    # ‏القفلُ من HEAD لا من نسخة العمل: شجرةُ المنبع مرقَّعة (رُقَعُ VSCodium ومحراب)، وما يُقارَن إصدارُ المنبع نفسِه.
    if _upstream("vscode/package-lock.json", "إصدارُ tsc المثبَّت لمعجم العناوين = قفلُ المنبع [T53]"):
        import subprocess
        r = subprocess.run(["git", "-C", os.path.join(ROOT, ".upstream", "vscode"), "show", "HEAD:package-lock.json"],
                           capture_output=True, text=True, encoding="utf-8")
        assert r.returncode == 0, f"تعذّر قراءةُ package-lock.json من HEAD في .upstream/vscode: {r.stderr.strip()[:200]}"
        want = _lock_compiler_version(r.stdout)
        assert want == pinned, (f"toolchain.typescript={pinned} في upstream.json، ومصرِّفُ المنبع في قفله {want} — "
                                "حدِّث upstream.json مع ترقية المنبع")
