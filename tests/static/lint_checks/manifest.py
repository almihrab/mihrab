# -*- coding: utf-8 -*-
"""L0-3، بترتيب فحوصه: مانيفستُ الرُقَع متّسقٌ مع القرص، وشجرةُ patches/README.md تطابقه، ومرقِّعاتُ
الطبقة الثالثة يستدعيها build.sh، والمانيفستان في موضعيهما، وتقريرُ المنبع
(‏`docs/اقتراحات تعديلات المصدر/README.md`) يغطّي كلَّ رقعةٍ ولا يذكر زائلة، ولكلّ صفٍّ قسمُه،
ومراسيه تحلّ، وأرقامُه مفاتيح، وأعدادُ ملفّاته ما يمسّه المرقِّع فعلًا.

منقولٌ من lint_patchers.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
"""
import os
import re
import subprocess

from lint_checks.core import B, BUILD, M, ROOT, _read, check


@check("مانيفست الرُقَع متّسق (كلّ مرقِّع موجود على القرص)",
       subject="patches/manifest.py", reads=["build", "patches/core"])
def _manifest_consistency():
    for name, mode, _targets in M.PATCHERS:
        assert os.path.isfile(os.path.join(BUILD, name)), f"build/{name}: مرقِّع مفقود — صفٌّ في PATCHERS (patches/manifest.py) بلا ملفّ: أعِده، أو احذف صفَّه"
        assert mode in ("file", "root"), f"patches/manifest.py: وضع غير معروف لـbuild/{name}: {mode} — المسموح file أو root"
    for name in M.BUILD_PATCHERS:
        assert os.path.isfile(os.path.join(BUILD, name)), f"build/{name}: مرقِّع بناء مفقود — صفٌّ في BUILD_PATCHERS (patches/manifest.py) بلا ملفّ: أعِده، أو احذف صفَّه"
    # رُقَعُ المنبع موجودةٌ وملفّاتُها قابلةٌ للاشتقاق:
    for diff in getattr(M, "CORE_DIFFS", []):
        assert os.path.isfile(os.path.join(ROOT, diff.replace("/", os.sep))), f"{diff}: رُقعةُ منبعٍ مفقودة — خطوةٌ في APPLY_STEPS (patches/manifest.py) بلا ملفّ: أعِد الملفّ، أو احذف خطوتَه من APPLY_STEPS"
        assert M.core_diff_files(ROOT, diff), f"{diff}: رُقعةٌ بلا ملفّات — فرقٌ فارغ؛ أعِد توليدَها بأمر «أضفتَ رقعةَ منبع؟» في patches/README.md"


@check("شجرةُ patches/README.md تطابق المانيفست في الاتّجاهين (مرقِّعات · وحدات TS · أوراق)",
       subject="patches/README.md", reads=["patches/manifest.py", "patches/core"])
def _l3_tree_matches_manifest():
    """شجرةُ `patches/README.md` خريطةُ المطوّر إلى الطبقة الثالثة: منها يعرف أين يسكن المرقِّع.

    وجدولُها السابق تجمّد على «سبعِ رُقَع» والمرقِّعاتُ أكثرُ منها بكثير — خريطةٌ ناقصةٌ تُرسِل
    القارئَ إلى البحث في المستودع، وهو ما وُضعت لتمنعه؛ وخريطةٌ باليةٌ (اسمٌ حُذف مرقِّعُه أو
    أُعيدت تسميتُه) تُرسِله إلى ملفٍّ غير موجود. فيُقاس الاتّجاهان معًا.

    ويُقرأ **ما بين سورَي الكتلة تحت عنوان الشجرة وحدَه**، وتُطابَق الأسماءُ كاملةً: البحثُ في
    الملفّ كلِّه كان يُبقي الفحصَ أخضرَ لاسمٍ حُذف من الشجرة وبقي في النثر تحتها.
    """
    readme = _read(os.path.join(ROOT, "patches/README.md"))
    m = re.search(r"^## الشجرة المعتمدة\r?\n.*?^```\r?\n(.*?)^```", readme, re.S | re.M)
    assert m, "لا كتلةَ شجرةٍ تحت «## الشجرة المعتمدة» في patches/README.md — عمِيَ الفحص"
    # ما بعد «←» تعليقٌ للقارئ لا اسمُ ملفّ: «← يمسّ workbench.ts» لا يُعدّ مدخلًا في الشجرة.
    names = "\n".join(ln.split("←")[0] for ln in m.group(1).splitlines())
    in_tree = set(re.findall(r"(?<![\w.-])([\w-]+\.(?:py|ts|css))(?![\w.-])", names))
    l3_build = set(M.L3_BUILD_PATCHERS)
    assert l3_build <= set(M.BUILD_PATCHERS), (
        f"L3_BUILD_PATCHERS خارج BUILD_PATCHERS: {sorted(l3_build - set(M.BUILD_PATCHERS))}")
    core_dir = os.path.join(ROOT, "patches", "core")  # موضعُ وحدات TS اليوم — يُحدَّث مع النقل
    expected = ({n for n, _m, _t in M.PATCHERS} | l3_build
                | {f for f in os.listdir(core_dir) if f.endswith(".ts")}
                | {os.path.basename(p) for p in (M.CSS_PATCH, M.IDENTITY_CSS, M.GLASS_CSS)}
                | {"manifest.py", "apply.py"})  # المانيفست ومنفِّذُه، في جذر الشجرة
    assert len(expected) > 20, f"المتوقَّعُ في الشجرة {len(expected)} اسمًا فقط — عمِيَ الفحص"
    missing, extra = sorted(expected - in_tree), sorted(in_tree - expected)
    # مرقِّعُ بناءٍ في الشجرة لم يُعلَن من الطبقة الثالثة: الأرجحُ نسيانُ L3_BUILD_PATCHERS لا إعادةُ تسمية.
    unlisted = sorted(set(extra) & set(M.BUILD_PATCHERS))
    assert not unlisted, (
        f"في الشجرة وفي BUILD_PATCHERS لا في L3_BUILD_PATCHERS: {unlisted} — أضِفها إلى L3_BUILD_PATCHERS")
    assert not missing and not extra, (
        (f"غائبةٌ عن شجرة patches/README.md: {missing} — أضِفها في مجلّد موضوعها. " if missing else "")
        + (f"في الشجرة بلا مقابلٍ في المانيفست: {extra} — حُذف أو أُعيدت تسميتُه؟" if extra else ""))


@check("كلُّ مرقِّعٍ في L3_BUILD_PATCHERS يُستدعى من build.sh لا للتحقّق وحدَه",
       subject="build/build.sh", reads=["patches/manifest.py"])
def _l3_build_patchers_called():
    """مرقِّعُ المخرَج لا يُنسَخ ولا يُحقَن: يُستدعى من `build.sh` بعد البناء، وهذا وحدَه ما يجعله يعمل.

    والفحوصُ القائمة خاصّةٌ بمرقِّعٍ واحدٍ كلٌّ منها، فمرقِّعٌ جديدٌ يُسجَّل في المانيفست ولا يُستدعى
    كان يبقى أخضرَ ويُشحَن المنتجُ بلا أثره. ويُطلَب استدعاءٌ **يعدّل** بالمفسِّر
    (‏`"$PY_BIN" "$ROOT/build/<name>" "…`): لا استدعاءُ `--verify` وحدَه — التحقّقُ من ترقيعٍ لم يقع
    يفشل لكنّه لا يُثبت أنّ أحدًا يرقّع — ولا سطرُ `cp` الذي ينسخ مرقِّعًا ذا مرحلتين إلى المنبع.

    وحدٌّ معروف: يكفي استدعاءٌ واحد، فلا يُشترَط لكلّ مجلّد هدف (سطحُ المكتب · الويب · الثابت) —
    ذاك يحتاج أن يعرف المانيفستُ أهدافَ كلّ مرقِّع، وموضعُه المانيفستُ الكامل.
    """
    build_sh = _read(os.path.join(ROOT, "build/build.sh"))
    live = [ln for ln in build_sh.splitlines() if not ln.lstrip().startswith("#")]
    names = list(M.L3_BUILD_PATCHERS)
    assert names, "L3_BUILD_PATCHERS فارغة — عمِيَ الفحص"
    uncalled = [n for n in names
                if not any(f'"$PY_BIN" "$ROOT/build/{n}" "' in ln for ln in live)]
    assert not uncalled, (
        f"مرقِّعاتُ L3_BUILD_PATCHERS لا يستدعيها build.sh للترقيع: {uncalled} — تُسجَّل ولا تعمل")


# ──────── L0-3ب: تقريرُ المنبع يواكب الرُقَع ────────
UPSTREAM_REPORT = os.path.join(ROOT, "docs", "اقتراحات تعديلات المصدر", "README.md")


# الاسمُ القديم مركَّبًا: لو كُتب حرفيًّا لوجده الحارسُ في نفسه.
_OLD_MANIFEST = "patch_" + "manifest"
_LOADER = "build/lib/manifests.py"
_LOADER_PATH_LINE = 'sys.path.insert(0, os.path.join(ROOT, "build", "lib"))'


@check("المانيفستان في موضعيهما، والاسمُ القديم لا يعود (رُقَعٌ في patches · هويّةٌ في assets/branding)",
       subject="build/lib/manifests.py", reads=["patches/manifest.py", "assets/branding/manifest.py"])
def _manifest_homes():
    """خرج مانيفست الرُّقَع من `tests/` إلى `patches/manifest.py`، وجداولُ الهويّة إلى
    `assets/branding/manifest.py`، ويحمّلهما كلُّ قارئٍ عبر `build/lib/manifests.py`. يُقاس:

    - ما حُمِّل هو الملفُّ المقصود، وأسماءُ `BRANDING_*` كلُّها في مانيفست الهويّة ولا شيءَ منها في
      مانيفست الرُّقَع: جدولٌ في الملفّ الخطأ لا يقرؤه أحد (القرّاءُ يقرؤون `B.BRANDING_*`).
    - لا قارئَ يحمّل مانيفستًا بنفسه (‏`import manifest` أو `spec_from_file_location`)، وكلُّ من ينادي
      المحمِّلَ يُدرج `build/lib` بالجذر. ويُقاس هذا نصًّا لا تشغيلًا: في عمليّة L0 الواحدة
      يُخبَّأ `manifests` بعد أوّل استيراد، فسطرُ إدراجٍ خاطئٌ في قارئٍ ثانٍ لا يظهر إلّا في CI.
    - الاسمُ القديم لا يعود في ملفٍّ متتبَّعٍ أو جديدٍ غيرِ مُتجاهَل (‏`git ls-files -co`)، ومنها مسوّداتُك
      المحلّيّة: استيرادٌ سيفشل أو مسارٌ يُضلّ القارئ. ويُستثنى سجلُّ المُصابات (‏`tests/meta/mutants/`) وحده: فيه
      مُصابُ هذا الحارس، ونصُّه الاسمُ القديم نفسُه.

    والقياسُ النصّيُّ **صيغٌ معروفة** لا برهان: يمسك `import manifest`، و`spec_from_file_location` بمسارٍ
    حرفيٍّ إلى `manifest.py`، وصيغتَي المحمِّل غيرِ المعتمدتين (‏`from manifests import` · `import manifests as`)؛
    ولا يمسك مسارًا في متغيّر، ولا `runpy`، ولا `importlib.import_module`. وسطرٌ يبدأ بـ`import manifest`
    في نصّ توثيقٍ يُحمِّر الفحصَ صاخبًا. ويُستثنى هذا الملفّ من القياس النصّيّ: فيه الصيغُ أمثلةً.

    وحدٌّ معروف: حملُ مانيفست الرُّقَع من غير موضعه لا مُصابَ له هنا، لأنّ L0 يقرأ منه عند الاستيراد
    (‏`IDENTITY_CLASSES`) فيسقط كلُّه قبل هذا الفحص — صاخبًا لا صامتًا.
    """
    for mod, rel in ((M, "patches/manifest.py"), (B, "assets/branding/manifest.py")):
        got = os.path.normcase(os.path.abspath(mod.__file__))
        assert got == os.path.normcase(os.path.join(ROOT, *rel.split("/"))), (
            f"حُمِّل {got} مكانَ {rel} — حمِّله عبر {_LOADER} لا بمسارٍ مكتوبٍ في القارئ")
    upper = lambda mod: sorted(n for n in vars(mod) if re.fullmatch(r"[A-Z][A-Z0-9_]*", n))
    stray = [n for n in upper(B) if not n.startswith("BRANDING_")]
    assert not stray, f"في assets/branding/manifest.py أسماءٌ ليست BRANDING_*: {stray} — مكانُها patches/manifest.py"
    stray = [n for n in upper(M) if n.startswith("BRANDING_")]
    assert not stray, f"في patches/manifest.py جداولُ هويّة: {stray} — انقلها إلى assets/branding/manifest.py"
    assert not os.path.exists(os.path.join(ROOT, "tests", _OLD_MANIFEST + ".py")), (
        f"tests/{_OLD_MANIFEST}.py عاد — انقل تعديلك إلى patches/manifest.py (أو assets/branding/manifest.py "
        "لجداول BRANDING_*) واحذفه")
    try:
        r = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"],
                           cwd=ROOT, capture_output=True, check=True)
    except (OSError, subprocess.CalledProcessError) as e:
        raise AssertionError(f"يحتاج هذا الفحصُ نسخةَ git (‏git ls-files): {e}") from None
    needle = _OLD_MANIFEST.encode()
    hits, self_load, no_path = [], [], []
    for p in sorted(p for p in r.stdout.decode("utf-8").split("\0") if p):
        if p.startswith("tests/meta/mutants/"):
            continue
        try:
            with open(os.path.join(ROOT, p), "rb") as f:
                data = f.read()
        except OSError:
            continue
        if needle in data:
            hits.append(p)
        if not p.endswith(".py") or p in (_LOADER, "tests/static/lint_checks/manifest.py"):
            continue
        text = data.decode("utf-8", "replace")
        if re.search(r"^\s*(?:import manifest\b|from manifest import|from manifests import|import manifests as)",
                     text, re.M) or re.search(
                r"spec_from_file_location\([^)]*manifest\.py", text):
            self_load.append(p)
        if re.search(r"\bmanifests\.(?:patches|branding)\(", text) and _LOADER_PATH_LINE not in text:
            no_path.append(p)
    assert not hits, (f"الاسمُ القديم {_OLD_MANIFEST} في: {hits} — اكتب المسارَ الجديد مكانه: patches/manifest.py، "
                      "أو assets/branding/manifest.py لجداول BRANDING_*")
    assert not self_load, f"يحمّل مانيفستًا بنفسه: {self_load} — استعمل manifests.patches(ROOT) / manifests.branding(ROOT)"
    assert not no_path, f"ينادي المحمِّلَ ولا يُدرج build/lib بالجذر: {no_path} — أضِف {_LOADER_PATH_LINE}"


def _report_drop_column():
    """عمودُ «الرُقَع التي يُسقطها» من الجدول الموجز وحده — لا كلُّ التقرير ولا كلُّ الجدول.

    قصرُ الفحص على هذا العمود مقصود من الطرفين: ذِكرُ الرقعة عَرَضًا في فقرةٍ لا يعني أنّ
    لها مقترحًا مقابلًا (فيمرّ الفحصُ كذبًا)، و`dir` و`nameShort` في عمود الوصف أسماءُ
    خصائصَ لا رُقَعٍ (فيُخفق كذبًا). العمودُ الثالث وحده هو الربطُ رقعةً↔مقترحًا.
    """
    text = _read(UPSTREAM_REPORT)
    i = text.find("## الجدول الموجز")
    assert i >= 0, "لا «## الجدول الموجز» في تقرير المنبع — تغيّرت بنيتُه فعمِيَ الفحص."
    j = text.find("\n## ", i + 1)
    rows = [ln for ln in text[i:j if j > 0 else len(text)].splitlines()
            if ln.lstrip().startswith("|")]
    assert len(rows) >= 5, f"الجدول الموجز شبهُ فارغ ({len(rows)} سطرًا) — عمِيَ الفحص."
    cells = []
    for ln in rows:
        parts = ln.split("|")
        assert len(parts) >= 6, f"صفٌّ بأعمدةٍ غيرِ متوقَّعة في الجدول الموجز: {ln[:60]}"
        cells.append(parts[3])
    return "\n".join(cells)


@check("تقريرُ المنبع يغطّي كلّ رقعة (رقعةٌ بلا مقترحٍ = دَينٌ خفيّ)",
       subject="docs/اقتراحات تعديلات المصدر/README.md", reads=["build", "patches/manifest.py"])
def _upstream_report_covers_patchers():
    """طلبُ المستخدم: «التقرير يُحدَّث بعد كلّ إضافةِ رقعةٍ في محراب».

    بلا حارسٍ يبقى ذلك وعدًا يعتمد على الذاكرة: تُضاف رقعةٌ، ويُنسى بندُها، فيبدو
    التقريرُ كاملًا وهو ناقص — وهذا أسوأ من غيابه، لأنّه يُطمئن. القائمةُ تُشتقّ من
    **القرص** لا من المانيفست: `patch_cli_macapp` مثلًا ليس في المانيفست (يرقّع
    VSCodium لا vscode) ومع ذلك يستحقّ بندًا (م-١٠).
    """
    assert os.path.isfile(UPSTREAM_REPORT), (
        "تقريرُ اقتراحات المنبع مفقود: docs/اقتراحات تعديلات المصدر/README.md")
    table = _report_drop_column()

    stems = {f[len("patch_"):-3] for f in os.listdir(BUILD)
             if f.startswith("patch_") and f.endswith(".py")}
    stems |= {f[:-3] for f in M.BUILD_PATCHERS if not f.startswith("patch_")}
    missing = sorted(s for s in stems if f"`{s}`" not in table)
    assert not missing, (
        "رُقَعٌ بلا بندٍ في الجدول الموجز — أضِف لكلٍّ مقترحَ المنبع الذي يُسقطها: "
        + " · ".join(missing))


@check("تقريرُ المنبع لا يذكر رقعةً زائلة (بندٌ ميّت يوهم بدَينٍ لم يعد قائمًا)",
       subject="docs/اقتراحات تعديلات المصدر/README.md", reads=["build"])
def _upstream_report_has_no_stale_rows():
    table = _report_drop_column()
    known = set(os.listdir(BUILD))
    stale = []
    for tok in re.findall(r"`([^`]+)`", table):
        if "." in tok or "/" in tok:   # ملفّاتٌ ومساراتٌ لا أسماءُ رُقَع
            continue
        if f"patch_{tok}.py" not in known and f"{tok}.py" not in known:
            stale.append(tok)
    assert not stale, (
        "أسماءُ رُقَعٍ في الجدول الموجز بلا ملفٍّ في build/ — أُزيلت الرقعةُ ولم يُحدَّث "
        "التقرير، أو أُخطئ الاسم: " + " · ".join(sorted(set(stale))))


def _report_proposal_heads(text):
    """عناوينُ البنود: `[(الرقم، المحرفُ الذي يليه مباشرةً، الموضع)]`.

    **مستخرِجٌ واحدٌ يستهلكه حارسان** عمدًا. كانا يعرّفان الصيغةَ مرّتين — أحدُهما
    `find("## م-N)")` نصًّا والآخرُ تعبيرًا نمطيًّا — فانجرفا: عنوانٌ بشَرطةٍ سقط من
    الأوّل بصمت. تعريفان لعرفٍ واحدٍ ينجرفان حتمًا؛ فليكن التعريفُ هنا وحدَه.

    و**لا `\\s*` بين الرقم والمحرف**: `## م-٢٥ ) عنوان` بمسافةٍ واحدة كان يمرّ من فحص
    الصيغة (المسافةُ تُبتلَع فيُرى القوس) ولا يطابقه `find` — أي عينُ الثقب. و`(.?)`
    لا `(.)` كي يُلتقَط عنوانٌ عارٍ في آخر السطر بدل أن يفلت من الفحصين معًا.
    """
    return [(m.group(1), m.group(2), m.start())
            for m in re.finditer(r"(?m)^##[ \t]+م-([٠-٩]+)(.?)", text)]


def _report_table_nums(text):
    """أرقامُ البنود في الجدول الموجز، بترتيب ورودها (التكرارُ محفوظٌ عمدًا)."""
    i = text.find("## الجدول الموجز")
    j = text.find("\n## ", i + 1)
    rows = [ln for ln in text[i:j if j > 0 else len(text)].splitlines()
            if ln.lstrip().startswith("|")]
    return [m.group(1) for ln in rows for m in [re.search(r"\[م-([٠-٩]+)\]", ln)] if m]


@check("تقريرُ المنبع: لكلّ صفٍّ في الجدول قسمٌ مكتوب (لا فهرسَ يحيل إلى فراغ)",
       subject="docs/اقتراحات تعديلات المصدر/README.md")
def _upstream_report_rows_have_sections():
    """الصفُّ وحده ليس بندًا. حذفُ قسم «م-13» كاملًا مع إبقاء صفّه كان يمرّ أخضرَ —
    فيبدو التقريرُ مغطّيًا وهو فهرسٌ يحيل إلى لا شيء. (رصدَته مراجعةٌ هندسيّة بطفرة.)
    """
    text = _read(UPSTREAM_REPORT)
    nums = _report_table_nums(text)
    assert len(nums) >= 10, f"لم أستخرج أرقامَ البنود من الجدول ({len(nums)}) — عمِيَ الفحص."
    pos = {n: k for n, nxt, k in _report_proposal_heads(text) if nxt == ")"}
    thin = []
    for n in nums:
        k = pos.get(n, -1)
        if k < 0:
            thin.append(f"م-{n} (لا قسم)")
            continue
        end = text.find("\n## ", k + 1)
        body = [ln for ln in text[k:end if end > 0 else len(text)].splitlines()[1:]
                if ln.strip() and ln.strip() != "---"]
        # المقياسُ **الفراغُ** لا الطول: حدُّ 400 محرفٍ جرّبناه فأخفق على م-12 وم-14 وهما
        # قسمان تامّان قصيران (عطبُ سطرين لا يحتاج صفحة). ثلاثةُ أسطرٍ ومئةُ محرفٍ تفصل
        # «قسمٌ مكتوب» عن «عنوانٌ يليه فاصل» بلا حكمٍ على الإسهاب.
        if len(body) < 3 or len(" ".join(body)) < 100:
            thin.append(f"م-{n} (قسمٌ فارغ)")
    assert not thin, (
        "بنودٌ في الفهرس بلا متنٍ مكتوب — مقترحٌ بلا نصٍّ لا يُرفَع ولا يُسقِط رقعة: "
        + " · ".join(thin))


@check("تقريرُ المنبع: مراسي الفهرس تحلّ إلى عناوينَ موجودة",
       subject="docs/اقتراحات تعديلات المصدر/README.md")
def _upstream_report_anchors_resolve():
    """رابطٌ ميّتٌ في فهرسٍ من ٥٠٠ سطرٍ لا يُكتشَف بالقراءة. المرساةُ تُشتقّ من العنوان
    بقاعدة GitHub: خفضُ الحالة، حذفُ الترقيم، والمسافةُ شَرطة."""
    text = _read(UPSTREAM_REPORT)
    # كلُّ مستويات العناوين لا `## ` وحدَها: أوّلُ عنوانٍ فرعيٍّ برابطٍ **صحيح** كان
    # يُسقِط الفحصَ أحمرَ كاذبًا. ولاحقةُ التكرار (`-1`) كما تفعل GitHub.
    heads, seen = set(), {}
    for ln in text.splitlines():
        m = re.match(r"(#{2,6})\s+(.*)", ln)
        if not m:
            continue
        slug = re.sub(r"[^\w؀-ۿ\s-]", "", m.group(2).strip().lower(), flags=re.UNICODE)
        slug = re.sub(r"\s+", "-", slug.strip())
        n = seen.get(slug, 0)
        seen[slug] = n + 1
        heads.add(slug if n == 0 else f"{slug}-{n}")
    dead = sorted({a for a in re.findall(r"\]\(#([^)]+)\)", text) if a not in heads})
    assert not dead, "مراسٍ في الفهرس لا عنوانَ لها: " + " · ".join(dead)


@check("تقريرُ المنبع: رقمُ البند مفتاحٌ — لا تكرارَ ولا صيغةَ عنوانٍ شاذّة",
       subject="docs/اقتراحات تعديلات المصدر/README.md")
def _upstream_report_numbers_are_keys():
    """‏رقمُ البند هو ما نُحيل به إليه من الوثائق ومن رسائل الالتزام ومن الرُقَع. فإن
    حمَله بندان صار المرجعُ ملتبسًا، **والأسوأُ أنّ الحارسَ القائمَ يعمى عنده**:
    `_upstream_report_rows_have_sections` يبحث عن `## م-{n})` فيجد أوّلَ صاحبِ الرقم
    ويمرّ أخضرَ، بينما البندُ الثاني قد يكون بلا قسمٍ أصلًا. وهذا ما وقع فعلًا: بندان
    برقم `م-١٨`، وأحدُهما عنوانُه بشَرطةٍ لا بقوس (`## م-١٨ — …`) فما طابقه فحصُ
    المتن قطُّ — ومع ذلك كان اللوحُ كلُّه أخضر.

    ولذلك يؤكِّد هذا الفحصُ **الصيغةَ** كذلك لا التكرارَ وحدَه: عنوانُ بندٍ لا ينتهي
    رقمُه بقوسٍ هو عنوانٌ خارجَ مدى كلِّ حارسٍ يعتمد `## م-N)`، أي ثقبٌ صامتٌ في
    التغطية لا مسألةَ ذوقٍ في التنسيق.
    """
    text = _read(UPSTREAM_REPORT)
    # شاهدُ تفعيلٍ موجَب قبل أيّ توكيدٍ سالب: لو تغيّرت بنيةُ العناوين فلم نستخرج شيئًا
    # لصار «لا تكرار» صادقًا على الفراغ — وهو أخضرُ كاذبٌ من الصنف الذي نطارده هنا.
    # وشاهدان لأنّ العَرَضَ كان في **الجدول والعناوين معًا**؛ فحصُ العناوين وحدَه كان
    # يترك صفَّين برقمٍ واحدٍ يمرّان خضراوين، وهما نصفُ ما بُلِّغ.
    heads = _report_proposal_heads(text)
    table = _report_table_nums(text)
    assert len(heads) >= 10, (
        f"لم أستخرج عناوينَ البنود ({len(heads)}) — تغيّرت بنيةُ التقرير فعمِيَ الفحص.")
    assert len(table) >= 10, (
        f"لم أستخرج صفوفَ الجدول ({len(table)}) — تغيّرت بنيتُه فعمِيَ نصفُ الفحص.")

    odd = sorted({f"م-{n}" for n, nxt, _ in heads if nxt != ")"})
    assert not odd, (
        "عناوينُ بنودٍ بصيغةٍ لا تُطابِق `## م-N)` — وهي الصيغةُ التي تبحث عنها حرّاسُ "
        "التغطية، فالبندُ يبقى بلا فحصِ متنٍ وهو يبدو مغطّى: " + " · ".join(odd))

    nums = [n for n, _, _ in heads]
    dup = sorted({f"م-{n}" for n in nums if nums.count(n) > 1}
                 | {f"م-{n}" for n in table if table.count(n) > 1})
    assert not dup, (
        "رقمُ بندٍ يحمله عنوانان أو صفّان — المرجعُ يصير ملتبسًا وفحصُ المتن يعمى عن "
        "الثاني: " + " · ".join(dup))

    # والاتّجاهُ المعاكس: قسمٌ لا صفَّ له. `rows_have_sections` يمشي جدولًا ⇐ قسمًا وحده،
    # فبندٌ يُكتَب متنُه ويُنسى صفُّه يبقى غيرَ مذكورٍ في الجدول الموجز — وهو الجدولُ الذي
    # يقرؤه حارسُ تغطية الرُقَع. فيصير البندُ موجودًا ومحجوبًا في آن.
    orphan = sorted({f"م-{n}" for n in nums} - {f"م-{n}" for n in table})
    assert not orphan, (
        "أقسامُ بنودٍ بلا صفٍّ في الجدول الموجز — المتنُ مكتوبٌ والفهرسُ لا يذكره: "
        + " · ".join(orphan))


@check("تقريرُ المنبع: أعدادُ الملفّات في الجدول = ما يمسّه المرقِّع فعلًا",
       subject="docs/اقتراحات تعديلات المصدر/README.md", reads=["patches/manifest.py", "build"])
def _upstream_report_counts_match():
    """‏«٩ ملفّات» و«١٦ ملفًّا» أرقامٌ منسوخةٌ يدويًّا تتقادم بصمتٍ عند تغيّر `FILES` —
    فيُرفَع إلى المنبع مقترحٌ يَعِد بإسقاط تسعةٍ وهي أحدَ عشر. (رصدَته مراجعةٌ هندسيّة.)
    """
    ARABIC_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩", "0123456789")
    table = _report_drop_column()
    # أرقامٌ عربيّةٌ **ولاتينيّة**: حصرُها في `[٠-٩]` كان يُمرِّر «(11 ملفًّا)» أخضرَ.
    # و«ملف» بلا شدّةٍ ولا تنوين ليطابق «ملفّات» و«ملفًّا» معًا.
    pairs = [(s, n) for cell in table.splitlines()
             for s, n in re.findall(r"`([a-z_]+)`\s*\(([٠-٩\d]+)\s*ملف", cell)]
    assert pairs, "لا عددَ ملفّاتٍ في عمود الرُقَع — تغيّرت صياغةُ الجدول فعمِيَ الفحص."
    unchecked = []
    for stem, num in pairs:
        patcher = f"patch_{stem}.py"
        # لا تخطٍّ صامت: رقمٌ لمرقِّعٍ لا نعرف كيف نتحقّق منه يُعلَن، لا يُبتلَع — وهو
        # عينُ «التخطّي الصامت» الذي أُزيل من L2. (رصدَته مراجعةٌ هندسيّة.)
        if patcher not in M.ROOT_PATCHER_FILES_ATTR:
            unchecked.append(f"{stem} ({num})")
            continue
        actual = len(M.root_target_files(BUILD, patcher))
        claimed = int(num.translate(ARABIC_DIGITS))
        assert claimed == actual, (
            f"التقرير يقول إنّ `{stem}` يمسّ {claimed} ملفًّا، و`FILES` تقول {actual} "
            "— رقمٌ متقادمٌ في مقترحٍ يُرفَع إلى المنبع")
    assert not unchecked, (
        "أعدادُ ملفّاتٍ في الجدول لا مصدرَ يتحقّق منها (المرقِّعُ ليس مرقِّعَ جذرٍ ذا `FILES`) "
        "— اذكرها بلا رقمٍ أو اجعلها مشتقّة: " + " · ".join(unchecked))
