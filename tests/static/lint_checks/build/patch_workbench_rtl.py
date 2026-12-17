# -*- coding: utf-8 -*-
"""فحوصُ `build/patch_workbench_rtl.py`، بترتيبها: ورقةُ الهويّة محقونةٌ في مسار البناء كلِّه، ومعها نافذةُ الوكلاء
(‏build/patch_sessions_identity.py) [VA-05]؛ وورقةُ الزجاج محقونةٌ فيه بعد ورقة الهويّة؛
فلا تبقى إحداهما ملفًّا يتيمًا.

منقولةٌ من css_layer.py كما هي [TST-04]؛ يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module build.patch_workbench_rtl` (ثانية)،
و`--where build/patch_workbench_rtl.py` يسردها.
"""
import os
import re
import subprocess
import sys

from lint_checks._css import IDENTITY_CLASSES
from lint_checks._framework import M, ROOT, _read, check


_SESSIONS_WB = "src/vs/sessions/browser/workbench.ts"
_SESSIONS_PATCHER = "build/patch_sessions_identity.py"


def _sessions_identity_errors(patched, base):
    """أخطاءُ استيراد ورقة الهويّة في workbench.ts لنافذة الوكلاء بعد الترقيع: سطرٌ واحد، يشير إلى نسخة media/
    التي تنسخها `shell_assets` (‏apply.py: ‏MEDIA)، وبعد كلّ أوراق النافذة نفسِها كي تفوز عند تساوي الخصوصيّة."""
    import posixpath
    errs = []
    lines = patched.replace("\r\n", "\n").split("\n")
    ours = [i for i, ln in enumerate(lines) if re.match(r"import '[^']*/" + re.escape(base) + r"';", ln)]
    if len(ours) != 1:
        return [f"استيرادُ «{base}» في {_SESSIONS_WB} وقع {len(ours)} مرّةً لا مرّةً واحدة"]
    spec = re.match(r"import '([^']+)'", lines[ours[0]]).group(1)
    media = re.search(r'^MEDIA = "([^"]+)"', _read(os.path.join(ROOT, "patches", "apply.py")), re.M).group(1)
    target = posixpath.normpath(posixpath.join(posixpath.dirname(_SESSIONS_WB), spec))
    if target != f"{media}/{base}":
        errs.append(f"الاستيرادُ يشير إلى {target} لا إلى {media}/{base} حيث تنسخها shell_assets — esbuild "
                    "لن يجدها")
    own = [i for i, ln in enumerate(lines) if re.match(r"import '\./media/[^']+\.css';", ln)]
    if not own or ours[0] < max(own):
        errs.append("استيرادُ ورقة الهويّة ليس بعد أوراق نافذة الوكلاء — لا تفوز عند تساوي الخصوصيّة")
    return errs


def _sessions_identity_wired(base, inj):
    """ورقةُ الهويّة تبلغ نافذةَ الوكلاء [VA-05 · BR-07]: حزمتُها مستقلّةٌ لا تستورد workbench.ts المحرّر.
    خطوةٌ في الخطّة بعد `shell_assets` (ينفّذها `patches/apply.py` في البناء) ← سلوكُه على اللقطة
    (‏مكانُ الاستيراد ومسارُه، وidempotent) ← وشاهدُ L2 على ‏sessions.desktop.main.css."""
    import tempfile
    step = ("patcher", _SESSIONS_PATCHER, _SESSIONS_WB)
    steps = list(M.APPLY_STEPS)
    assert step in steps, f"لا خطوةَ {step} في APPLY_STEPS — ورقةُ الهويّة لا تبلغ نافذةَ الوكلاء [VA-05]"
    assert steps.index(("shell", "shell_assets", None)) < steps.index(step), (
        "خطوةُ نافذة الوكلاء قبل shell_assets — الاستيرادُ يشير إلى ورقةٍ لم تُنسَخ بعد [VA-05]")
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_SESSIONS_WB.split("/")))
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "workbench.ts")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(snap)
        runs = [subprocess.run([sys.executable, "-B", os.path.join(ROOT, _SESSIONS_PATCHER), path],
                               capture_output=True) for _ in range(2)]
        patched = _read(path)
    assert all(r.returncode == 0 for r in runs), (
        f"{_SESSIONS_PATCHER} فشل على اللقطة: {runs[0].stderr.decode('utf-8', 'replace')[:200]}")
    errs = _sessions_identity_errors(patched, base)
    assert not errs, "؛ ".join(errs) + " [VA-05]"
    # الحارسُ يعضّ: استيرادٌ قبل أوراق النافذة، ومسارٌ لا تنسخ إليه shell_assets، واستيرادٌ مكرَّر.
    good = re.search(r"\nimport '[^']*/" + re.escape(base) + r"';[^\n]*", patched.replace("\r\n", "\n")).group(0)
    clean = patched.replace("\r\n", "\n").replace(good, "", 1)
    first = clean.index("\nimport './media/")
    for label, bad, frag in (
            ("قبل أوراق النافذة", clean[:first] + good + clean[first:], "ليس بعد أوراق"),
            ("مسارٌ آخر", patched.replace("/workbench/browser/media/", "/sessions/browser/media/"), "لا إلى"),
            ("مكرَّر", patched.replace(good, good + good), "مرّةً لا مرّةً واحدة")):
        assert any(frag in e for e in _sessions_identity_errors(bad, base)), (
            f"_sessions_identity_errors لا يعضّ على «{label}»")
    for probe in ("def _sessions_identity_css", "sheet.count(witness) >= _IDENTITY_SRC.count(witness)",
                  "assert cls in sheet"):
        assert probe in inj, (
            f"شاهدُ L2 على ورقة نافذة الوكلاء («{probe}») سقط من check_injected.py — لا دليلَ على وصولها [VA-05]")


@check("ورقة الهويّة [VA-05]: محقونةٌ في مسار البناء كلِّه — لا ملفًّا يتيمًا",
       subject="build/patch_workbench_rtl.py", reads=["patches/mihrab-identity.css", "patches/apply.py", "build/patch_sessions_identity.py", "tests/apply/snapshot/src/vs/sessions/browser/workbench.ts", "tests/bundle/check_injected.py", "patches/manifest.py"])
def _identity_css_wired():
    """ملفٌّ مُنشأٌ ولا يُنسَخ ولا يُستورَد **أسوأُ من عدمه**: يُقرأ في المستودع كأنّه يعمل.

    فالفصلُ لا يكتمل بإنشاء ملفّ، بل بأن يبلغ الحزمةَ. والمسارُ كلُّه: خطوةُ `shell_assets` في APPLY_STEPS
    (يطبّقها المنفِّذ في البناء والتشغيل الحيّ) ← المنفِّذُ ينسخ ‏`M.IDENTITY_CSS` إلى media/ (بايتاتُه يقيسها
    `_apply_shell_assets`) ← الاستيراد (‏`patch_workbench_rtl.py`).
    """
    base = os.path.basename(M.IDENTITY_CSS)
    assert ("shell", "shell_assets", None) in [tuple(x) for x in M.APPLY_STEPS], (
        "لا خطوةَ shell_assets في APPLY_STEPS — لا تُنسَخ الأوراقُ إلى media/ فورقةُ الهويّة يتيمة [VA-05]")
    wiring = [
        ("patches/apply.py", "m.IDENTITY_CSS", "نسخُها إلى media/ في المنفِّذ"),
        ("build/patch_workbench_rtl.py", "media/" + base, "استيرادُها في workbench.ts"),
    ]
    for rel, needle, what in wiring:
        text = _read(os.path.join(ROOT, rel))
        assert needle in text, f"{what}: لا ذكرَ لـ«{needle}» في {rel} — ورقةُ الهويّة يتيمة [VA-05]"
    # **وترتيبُ الاستيراد جزءٌ من العقد لا تفصيل**: ورقةُ الهويّة تأتي ثانيةً كي تفوز عند
    # تساوي الخصوصيّة. وعكسُ السطرين تغييرٌ صامتٌ لا يُسقِط بناءً ولا مِجَسًّا.
    wb = _read(os.path.join(ROOT, "build/patch_workbench_rtl.py"))
    i_rtl = wb.find("media/" + os.path.basename(M.CSS_PATCH))
    i_id = wb.find("media/" + base)
    assert 0 <= i_rtl < i_id, (
        "ترتيبُ استيراد الورقتين معكوسٌ في patch_workbench_rtl.py — الهويّةُ يجب أن تأتي "
        "بعد الاتّجاه كي تفوز عند تساوي الخصوصيّة [VA-05]")
    # **والوسمُ لا يكفي وحدَه للـidempotency بعد نموّ الرُقعة**: شجرةٌ رُقِّعت قبل VA-05
    # تحمل الوسمَ وتنقصها ورقةُ الهويّة، فالتخطّي بالوسم كان يترك الشعارَ غائبًا بلا خطأ.
    assert "IDENTITY_IMPORT in text" in wb, (
        "patch_workbench_rtl.py يتخطّى بالوسم وحدَه — شجرةٌ مُرقَّعةٌ بنسخةٍ أقدم لن تُكمَل، "
        "فتخرج ترويسةُ الترحيب بلا شعارٍ ولا رسالةَ خطأ [VA-05]")
    # **والمِجَسُّ الخامس**: مِجَسّات L2 هي دليلُ الوصول الوحيد بعد التحزيم — سقوطُها من
    # `check_injected.py` يترك الاستيرادَ بلا شاهد.
    inj = _read(os.path.join(ROOT, "tests/bundle/check_injected.py"))
    for cls in IDENTITY_CLASSES:
        assert cls in inj, (
            f"مِجَسُّ «{cls}» سقط من توكيدات L2 — لا دليلَ على وصول ورقة الهويّة [VA-05]")
    # كلُّ مِجَسٍّ باسمه لا الجدولُ وحده: الجدولُ يُذكَر في مِجَسَّي سطح المكتب والويب معًا، فسقوطُ أحدهما يخفى.
    for probe, where in (('CSS, witness, _IDENTITY_SRC.count(witness))', "حزمة سطح المكتب"),
                         ("css.count(witness) >= _IDENTITY_SRC.count(witness)", "ورقة الويب الثابتة")):
        assert probe in inj, (
            f"شواهدُ قواعد الهويّة على أصنافٍ منبعيّة سقطت من توكيدات L2 في {where} — لا دليلَ على وصولها [VA-05]")
    _sessions_identity_wired(base, inj)
    ident = _read(os.path.join(ROOT, M.IDENTITY_CSS))
    for cls, witness, what in M.IDENTITY_UPSTREAM_TARGETS:
        assert witness in ident, (
            f"شاهدُ L2 «{witness}» ({what}) ليس في {M.IDENTITY_CSS} — مِجَسٌّ يبحث عمّا لا نشحنه [VA-05]")


def _patch_workbench_tree(tmp, text):
    """يشغّل مرقِّعَ الاتّجاه (كودَ الإنتاج) على نسخةٍ من workbench.ts ويُرجع (رمز الخروج، النصّ)."""
    path = os.path.join(tmp, "workbench.ts")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_workbench_rtl.py"), path],
                       capture_output=True)
    return r.returncode, _read(path)


@check("ورقة الزجاج: محقونةٌ في مسار البناء كلِّه وبعد ورقة الهويّة — لا ملفًّا يتيمًا",
       subject="build/patch_workbench_rtl.py", reads=["tests/apply/snapshot/src/vs/workbench/browser/workbench.ts", "patches/apply.py", "tests/bundle/check_injected.py"])
def _glass_css_wired():
    """الترتيبُ جزءٌ من العقد: الزجاجُ **أخيرًا** لأنّه يُصفِّر متغيّراتِ ألوان اللوحات، فقاعدةٌ بعده قد
    تعيد اللونَ المُصمَت. ويُقاس **سلوكًا** لا بحثًا عن اسم (مراجعةُ الاختبارات: حذفُ الورقة من الحقن، وقلبُ
    الترتيب، وتعطيلُ إكمالِ شجرةٍ قديمة — كلُّها كانت تمرّ لأنّ الاسمَ باقٍ في تعريف الثابت):
    يُشغَّل المرقِّعُ على workbench.ts نظيفةً، ومرقَّعةً قبل ورقة الهويّة، وقبل الزجاج، ثمّ مرّةً ثانية.
    """
    import tempfile
    base = os.path.basename(M.GLASS_CSS)
    order = ["media/" + os.path.basename(x) for x in (M.CSS_PATCH, M.IDENTITY_CSS, M.GLASS_CSS)]
    snap = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "workbench", "browser", "workbench.ts")
    pristine = _read(snap)

    def assert_order(text, label):
        pos = [text.find(n) for n in order]
        assert all(p >= 0 for p in pos) and pos == sorted(pos), (
            f"{label}: الأوراقُ الثلاث ليست مستوردةً كلُّها بترتيب rtl ← identity ← glass: {dict(zip(order, pos))}")
        assert all(text.count(n) == 1 for n in order), f"{label}: ورقةٌ مستوردةٌ أكثرَ من مرّة"

    with tempfile.TemporaryDirectory() as tmp:
        rc, fresh = _patch_workbench_tree(tmp, pristine)
        assert rc == 0, "مرقِّعُ الاتّجاه فشل على workbench.ts نظيفة"
        assert_order(fresh, "شجرةٌ نظيفة")
        rc, again = _patch_workbench_tree(tmp, fresh)
        assert rc == 0 and again == fresh, "مرقِّعُ الاتّجاه ليس idempotent"
        glass_line = next(l for l in fresh.splitlines() if order[2] in l)
        ident_line = next(l for l in fresh.splitlines() if order[1] in l)
        for label, old in (("مرقَّعةٌ قبل الزجاج", fresh.replace("\n" + glass_line, "", 1)),
                           ("مرقَّعةٌ قبل ورقة الهويّة", fresh.replace("\n" + glass_line, "", 1).replace("\n" + ident_line, "", 1))):
            assert order[2] not in old
            rc, done = _patch_workbench_tree(tmp, old)
            assert rc == 0, f"{label}: فشل الإكمال"
            assert_order(done, label)
    # والنسخُ: المنفِّذُ يدور على الأوراق الثلاث بثوابت المانيفست في خطوة shell_assets (بايتاتُها يقيسها
    # ‏`_apply_shell_assets`)، والبناءُ والتشغيلُ الحيّ يطبّقانها منه. فيُقاس أنّ الحلقةَ تذكر ثابتَ الزجاج.
    loops = re.findall(r"for rel in \(([^)]*)\):", _read(os.path.join(ROOT, "patches", "apply.py")))
    assert loops and all("m.GLASS_CSS" in l for l in loops), (
        f"patches/apply.py: حلقةُ نسخ الأوراق لا تنسخ ورقةَ الزجاج ({base}): {loops}")
    assert "--mihrab-glass-tint" in _read(os.path.join(ROOT, "tests/bundle/check_injected.py")), (
        "مِجَسُّ ورقة الزجاج سقط من توكيدات L2 — لا دليلَ على وصولها إلى الحزمة")
