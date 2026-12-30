# -*- coding: utf-8 -*-
"""‏`.github/workflows/build-matrix.yml`، سيرُ بناء الإصدار: وظيفةُ `build` تشغّل L0 بالمنبع مطلوبًا بعد
`bash build/build.sh`، بلا `if:` ولا `continue-on-error` [UP-01]؛ ومُصاباتُ لينكس تُقاس في وظيفةٍ لا ينتظرها البناء [T361]؛
وطفراتُ المنبع آخرُ خطوةٍ في بناء لينكس، وأمرُها يختارها كلَّها إلّا ما يحتاج شجرةً مبنيّةً بعينها [UP-01]؛
ومِجَسُّ الهاتف يعمل على بناء لينكس [T392]؛ وخطوةُ التغليف تمرّر `GITHUB_TOKEN` وصلاحيّةُ السير قراءةٌ لا غير [T893]؛
وأداةُ التحديث تُبنى وتُختبَر على x64 وarm64 [UPD-09].

فحصُ [UP-01] منقولٌ من نقطة الدخول [TST-04]. ويكتشف L0 (‏`_discover`) الوحدةَ بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module github.workflows.build_matrix_yml` (ثانية)،
و`--where .github/workflows/build-matrix.yml` يسرده.
"""
import json
import os
import re

from lint_checks._framework import M, ROOT, _read, check


def _job(wf, name):
    """متنُ الوظيفة ``name`` إلى التي بعدها، أو ``""`` إن غابت."""
    m = re.search(rf"(?m)^  {re.escape(name)}:\n", wf)
    if not m:
        return ""
    body = wf[m.end():]
    nxt = re.search(r"(?m)^  [\w-]+:\n", body)
    return body[:nxt.start()] if nxt else body


def _steps(body):
    """خطواتُ الوظيفة بعد حذف التعليقات: المطابقةُ النصّيّة كانت تقبل `build.sh` في تعليقٍ شاهدًا على
    الترتيب، وتقبل خطوةً عُطِّلت بـ`if:` أو `continue-on-error`."""
    steps = []
    for ln in body.split("\n"):
        if ln.lstrip().startswith("#"):
            continue
        if re.match(r"^      - ", ln):
            steps.append([ln])
        elif steps:
            steps[-1].append(ln)
    return ["\n".join(s) for s in steps]


# ── المنبعُ مطلوبٌ في وظيفة البناء [UP-01] (من نقطة الدخول)
@check("المنبعُ مطلوبٌ في وظيفة البناء: ما يقرأ `.upstream` من L0 يُقاس في CI [UP-01]",
       subject=".github/workflows/build-matrix.yml")
def _upstream_required_in_build():
    """الأجزاءُ التي تمرّ من `_upstream()` تُطبَع «لم يُقَس» حيث يغيب المنبع، ولا تحمرّ إلّا
    تحت `MIHRAB_REQUIRE_UPSTREAM=1`. فإن سقطت الرايةُ من وظيفة البناء — وهي الموضعُ الوحيدُ
    في CI الذي فيه المنبع — عادت هذه الأجزاءُ لا تُقاس أبدًا، والسيرُ أخضر. رايةٌ تُصنَع ولا
    تُرفَع هي العلّةُ نفسُها التي صُنعت لأجلها."""
    wf = _read(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml"))
    body = _job(wf, "build")
    assert body, "لا وظيفةَ `build` في build-matrix.yml [UP-01]"
    steps = _steps(body)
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


# ── مُصاباتُ لينكس في وظيفةٍ وحدَها [T361]
@check("مُصاباتُ لينكس تُقاس في CI في وظيفةٍ لا ينتظرها البناء [T361]",
       subject=".github/workflows/build-matrix.yml")
def _linux_mutants_job():
    """مُصاباتُ ‎"platform": "linux"‎ لا تُزرع على ويندوز، فهذه الوظيفةُ موضعُها الوحيدُ في CI: إن سقطت أو
    عُطِّلت بقي السيرُ أخضرَ ولا يُقاس منها شيء. وانتظارُ البناء لها، بنفسه أو عبر `quick`، يؤخّر كلَّ طلبٍ
    بزمنها، وهو يزيد مع كلّ مُصاب."""
    wf = _read(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml"))
    wf = re.sub(r"(?m)\s+#.*$", "", wf)  # بلا تعليقات: لا تُحمِّر ولا تُخضِّر
    body = _job(wf, "linux-mutants")
    assert body, "لا وظيفةَ `linux-mutants` في build-matrix.yml — مُصاباتُ لينكس لا تُقاس في CI [T361]"
    assert re.search(r"(?m)^    runs-on: ubuntu-", body), "وظيفةُ `linux-mutants` ليست على أوبنتو [T361]"
    assert re.search(r"(?m)^\s+run: node tests/meta/mutation_shards\.mjs [2-8] --platform-only$", body), (
        "وظيفةُ `linux-mutants` لا تشغّل المُصابات كما يجب — المطلوب خطوةٌ سطرُها بلا زيادة: "
        "`run: node tests/meta/mutation_shards.mjs 3 --platform-only` [T361]")
    assert not re.search(r"(?m)^\s+(- )?(continue-on-error|if):", body), (
        "وظيفةُ `linux-mutants` أو خطوةٌ فيها مشروطةٌ أو لا تُفشِل السيرَ (`if:` أو `continue-on-error`) [T361]")
    for job in ("build", "quick"):
        # ‏`needs` بصيغها كلِّها (سطرٌ، وقائمةٌ بأيّ إزاحة، وقوسان على أسطر): من المفتاح إلى المفتاح التالي.
        needs = re.search(r"(?ms)^    needs:(.*?)(?=^    [\w-]+:|\Z)", _job(wf, job))
        assert not (needs and "linux-mutants" in needs.group(1)), (
            f"`{job}` ينتظر `linux-mutants`، فيتأخّر البناءُ في كلّ طلبٍ بزمن المُصابات — "
            f"احذفها من `needs` في وظيفة `{job}` [T361]")


# ── طفراتُ المنبع آخرَ وظيفة البناء [UP-01]
@check("طفراتُ المنبع تُقاس في CI آخرَ بناء لينكس، بعد كلّ تغليفٍ ورفع [UP-01]",
       subject=".github/workflows/build-matrix.yml")
def _upstream_mutants_last():
    """الطفرةُ تعدّل ملفَّ المنبع ثمّ تعيده: خطوةٌ بعدها قد تغلّف ملفًّا معطوبًا إن انقطعت الإعادة. وإن سقطت الخطوةُ
    أو عُطِّلت بقي السيرُ أخضرَ، والفحوصُ التي تقرأ المنبعَ لا يُعرف أتحمرّ حين يجب."""
    steps = _steps(_job(_read(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml")), "build"))
    mine = [i for i, s in enumerate(steps)
            if re.search(r"(?m)^\s+run: node tests/meta/mutation\.mjs --guard --require-upstream$", s)]
    assert mine, (
        "لا خطوةَ في وظيفة `build` سطرُها بلا زيادة: `run: node tests/meta/mutation.mjs --guard --require-upstream` — "
        "طفراتُ المنبع لا تُقاس في CI [UP-01]")
    assert len(mine) == 1, f"عددُ خطوات طفرات المنبع في وظيفة `build`: {len(mine)} — أبقِ الأخيرةَ وحدَها [UP-01]"
    step = steps[mine[0]]
    found = re.findall(r"(?m)^\s+(?:- )?if: *(.*?)\s*$", step)
    assert found == ["runner.os == 'Linux' && matrix.native"], (
        "شرطُ خطوة طفرات المنبع تغيّر — المطلوب بلا زيادة: `if: runner.os == 'Linux' && matrix.native`، "
        f"والموجود: {found or 'لا شرط'} [UP-01]")
    assert "continue-on-error" not in step, "خطوةُ طفرات المنبع لا تُفشِل السيرَ (`continue-on-error`) [UP-01]"
    assert re.search(r"MIHRAB_REQUIRE_UPSTREAM: '1'", step), (
        "خطوةُ طفرات المنبع بلا `MIHRAB_REQUIRE_UPSTREAM: '1'` — طفرةٌ غاب ملفُّها تُتخطّى والسيرُ أخضر [UP-01]")
    assert mine[0] == len(steps) - 1, (
        "بعد خطوة طفرات المنبع خطوةٌ أخرى في وظيفة `build` — انقلها إلى ما قبلها: الطفراتُ تعدّل `.upstream`، فلا "
        "يُغلَّف ولا يُرفع ولا يُقاس شيءٌ بعدها [UP-01]")


@check("في مصفوفة البناء صفُّ لينكس واحدٌ أصليّ: عليه تعمل خطواتُ `runner.os == 'Linux' && matrix.native` [UP-01]",
       subject=".github/workflows/build-matrix.yml")
def _one_native_linux_row():
    """طفراتُ المنبع ومِجَسُّ الهاتف شرطُهما هذا الصفّ: إن صار `native: false` أو تغيّر نظامُه تُتخطّيان بصمتٍ والسيرُ أخضر."""
    body = _job(_read(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml")), "build")
    rows = [r for r in re.findall(r"(?m)^ +- (\{[^}]*\})", body)
            if re.search(r"\bos: ubuntu-", r) and re.search(r"\bnative: true\b", r)]
    assert len(rows) == 1, (
        f"المطلوب في مصفوفة `build` صفٌّ واحدٌ فيه `os: ubuntu-…` و`native: true` (يُقرأ بصيغة ‎`- {{ … }}`‎ وحدَها)، والموجود "
        f"{len(rows)}{': ' + '، '.join(re.findall(r'name: *([^,}]+)', ' '.join(rows))) if rows else ''} — بغيره تُتخطّى طفراتُ "
        "المنبع ومِجَسُّ الهاتف بصمت، أو تتكرّر [UP-01]")


@check("كلُّ طفرةٍ تحتاج المنبعَ يختارها أمرُ CI، إلّا ما يحتاج شجرةً مبنيّةً بعينها [UP-01]",
       subject=".github/workflows/build-matrix.yml", reads=["tests/meta/mutants"])
def _upstream_mutants_selected():
    """الأمرُ يختار بنصّ الحارس (‏`--require-upstream`): طفرةٌ حارسُها بلا الراية لا تُقاس في CI ولا يقول أحد. وما يحتاج
    شجرةً مبنيّةً (‏`.upstream/VSCode-<منصّة>`) عكسُه: قد لا تكون على عدّاء لينكس، فالرايةُ تُحمِّر الخطوةَ بلا عطب."""
    seen, bad = 0, []
    for base, _dirs, names in os.walk(os.path.join(ROOT, "tests", "meta", "mutants")):
        for n in sorted(names):
            text = _read(os.path.join(base, n)) if n.endswith(".json") else ""
            for m in json.loads(text) if '"requires"' in text and n != "_meta.json" else []:
                req = m.get("requires")
                if req is None:
                    continue
                seen += 1
                req = req if isinstance(req, list) else [req]
                elsewhere = any(re.match(r"\.upstream/VSCode-", r) for r in req)
                if elsewhere == ("--require-upstream" in m["guard"].split()):
                    rel = os.path.relpath(os.path.join(base, n), ROOT).replace(os.sep, "/")
                    bad.append(f"‏`{m['id']}` في {rel}: " + ("احذف `--require-upstream` من حارسها، فهي تحتاج شجرةً مبنيّةً تختلف بالمنصّة"
                        if elsewhere else "أضِف `--require-upstream` إلى حارسها"))
    assert seen, "لا طفرةَ فيها `requires` في tests/meta/mutants — خطوةُ طفرات المنبع لا تقيس شيئًا [UP-01]"
    assert not bad, "طفراتٌ لا يختارها أمرُ CI كما يجب — " + "؛ ".join(bad) + " [UP-01]"


# ── مِجَسُّ الهاتف على بناء لينكس [T392]
@check("مِجَسُّ الهاتف يعمل في CI على خادم الويب المبنيّ، وفشلُه يُفشِل البناء [T392]",
       subject=".github/workflows/build-matrix.yml")
def _phone_probe_in_build():
    """وضعُ الهاتف لا يُرى إلّا في محراب المتصفّح مبنيًّا: L2 يرى نصَّه في الحزمة ولا يرى أثرَه، وبناؤنا المحلّيُّ لسطح
    المكتب. فإن سقطت الخطوةُ أو عُطِّلت بقي السيرُ أخضرَ والهاتفُ لا يُقاس."""
    steps = _steps(_job(_read(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml")), "build"))
    mine = [i for i, s in enumerate(steps) if "node tests/runtime/phone_web.live.mjs --server " in s]
    assert mine, "وظيفةُ البناء لا تشغّل `node tests/runtime/phone_web.live.mjs --server …` — وضعُ الهاتف لا يُقاس في CI [T392]"
    step = steps[mine[0]]
    assert re.findall(r"(?m)^\s+if: *(.*?)\s*$", step) == ["runner.os == 'Linux' && matrix.native"], (
        "شرطُ خطوة مِجَسّ الهاتف تغيّر — المطلوب بلا زيادة: `if: runner.os == 'Linux' && matrix.native` [T392]")
    assert "continue-on-error" not in step and re.search(r"(?m)^\s+exit \$rc$", step), (
        "فشلُ مِجَسّ الهاتف لا يُفشِل البناء (`continue-on-error`، أو لا ينتهي سكربتُه بـ`exit $rc`) [T392]")
    built = [j for j, s in enumerate(steps) if re.search(r"(?m)^\s+run:\s*bash build/build\.sh\s*$", s)]
    assert "--only" not in step, "مِجَسُّ الهاتف يقيس بعضَ الحالات (`--only`) — المطلوب كلُّها [T392]"
    assert built and built[0] < mine[0], "مِجَسُّ الهاتف قبل `bash build/build.sh` — لا خادمَ بعدُ يُقاس [T392]"


# ── رمزُ GitHub في خطوة التغليف [T893]
@check("خطوةُ التغليف تمرّر GITHUB_TOKEN، وصلاحيّةُ السير قراءةٌ لا غير [T893]",
       subject=".github/workflows/build-matrix.yml", reads=["patches/manifest.py"])
def _packaging_has_token():
    """مهمّةُ deb في المنبع تسأل api.github.com، وبلا رمزٍ يُحسب السؤالُ على عنوان العدّاء المشترك فيسقط التغليفُ بـ403
    بعد بناءٍ كامل، حينًا دون حين. فسقوطُ السطر لا يُرى في السير الذي أسقطه. وقراءةُ المنبع للرمز عقدان في UPSTREAM_CONTRACTS."""
    wf = _read(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml"))
    # بلا تعليقاتٍ ولا أسطرٍ فارغة: صلاحيّةٌ تُكتب بعد أحدهما من الكتلة نفسِها، ولا يراها تعبيرٌ يقف عنده.
    wf = re.sub(r"\n(?:[ \t]*\n)+", "\n", re.sub(r"(?m)(?:^|[ \t]+)#.*$", "", wf))
    mine = [s for s in _steps(_job(wf, "build")) if re.search(r"(?m)^\s+run: bash build/package_assets\.sh ", s)]
    assert len(mine) == 1, (f"المطلوب في وظيفة `build` خطوةٌ واحدةٌ سطرُها `run: bash build/package_assets.sh …`، "
                            f"والموجود {len(mine)} [T893]")
    assert re.search(r"(?m)^        env:\n(?:          .*\n)*?          GITHUB_TOKEN: \$\{\{ secrets\.GITHUB_TOKEN \}\}\s*$", mine[0]), (
        "خطوةُ التغليف بلا `GITHUB_TOKEN: ${{ secrets.GITHUB_TOKEN }}` في `env` الخطوة نفسِها — طلبُها إلى api.github.com "
        "مجهول، فيسقط التغليفُ بـ403 حين يزدحم عنوانُ العدّاء [T893]")
    blocks = [m.group(0) for m in re.finditer(r"(?m)^( *)permissions:.*(?:\n\1 +.*)*", wf)]
    assert blocks == ["permissions:\n  contents: read"], (
        f"صلاحيّاتُ build-matrix.yml تغيّرت: {blocks} — المطلوب كتلةٌ واحدةٌ في الملفّ كلِّه فيها `contents: read` وحدها: الرمزُ "
        "يصل إلى برامج البناء والتغليف، وصلاحيّةٌ أوسعُ تعطيها الكتابة. ووظيفةٌ تحتاج غيرَها موضعُها سيرٌ آخر [T893]")
    pinned = sum(rel == "build/linux/debian/install-sysroot.ts" and "[T893]" in why for rel, _n, why in M.UPSTREAM_CONTRACTS)
    assert pinned == 2, f"قراءةُ install-sysroot.ts للرمز وإرسالُه بلا عقديهما [T893] في UPSTREAM_CONTRACTS (الموجود {pinned})"


# ── أداةُ التحديث [UPD-09]
@check("أداةُ التحديث تُبنى في CI وتُختبَر على x64 وarm64 [UPD-09]",
       subject=".github/workflows/build-matrix.yml", reads=[".github/workflows/release-windows.yml"])
def _inno_updater_jobs():
    """هاتان الوظيفتان الموضعُ الوحيدُ الذي تُقاس فيه الأداةُ على arm64 وعلى ويندوز بالإنجليزيّة."""
    wf = re.sub(r"(?m)(^|\s+)#.*$", "", _read(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml")))
    signing = re.search(r"(?m)^name: (.+?)\s*$", _read(os.path.join(ROOT, ".github", "workflows", "release-windows.yml")))
    build, test = _job(wf, "inno-updater"), _job(wf, "inno-updater-test")
    assert build and test, "لا وظيفةَ `inno-updater` أو `inno-updater-test` في build-matrix.yml [UPD-09]"
    for name, body, run in (
            ("inno-updater", build, 'bash build/build_inno_updater.sh "$RUNNER_TEMP/updater" updater-out'),
            ("inno-updater-test", test, "python tests/updater/test_updater_exe.py updater-out/inno_updater.exe --shots shots")):
        assert re.findall(r"(?m)^\s+(?:- )?run: (?!\{)(.*?)\s*$", body) == [run], (
            f"وظيفةُ `{name}` لا تشغّل المطلوبَ بلا زيادة: `run: {run}` [UPD-09]")
        assert "continue-on-error" not in body, f"فشلُ وظيفة `{name}` لا يُفشِل السير (`continue-on-error`) [UPD-09]"
        # الشرطُ الوحيدُ للوظيفة: ألّا يستدعيها سيرُ التوقيع. و`always()` لرفع الصور بعد الفشل.
        want = [f"github.workflow != '{signing.group(1)}'"] + (["always()"] if body is test else [])
        assert re.findall(r"(?m)^\s+(?:- )?if: *(.*?)\s*$", body) == want, (
            f"شروطُ وظيفة `{name}` تغيّرت — المطلوب بلا زيادة: {want} [UPD-09]")
    assert re.search(r"(?m)^    needs: inno-updater$", test), "`inno-updater-test` لا تنتظر `inno-updater` [UPD-09]"
    assert re.findall(r"\bos: ([\w-]+)", test) == ["windows-2022", "windows-11-arm"], (
        "`inno-updater-test` لا تعمل على windows-2022 وwindows-11-arm معًا [UPD-09]")
    assert re.search(r"(?m)^    runs-on: \$\{\{ matrix\.os \}\}$", test), "`inno-updater-test` لا تعمل على عدّاء المصفوفة [UPD-09]"
