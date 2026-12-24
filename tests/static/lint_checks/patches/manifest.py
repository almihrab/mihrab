# -*- coding: utf-8 -*-
"""فحوصُ مانيفست الرُقَع `patches/manifest.py`: خطّةُ التطبيق (‏`APPLY_STEPS`) سليمة — ملفّاتُها موجودة ولا
تكرار، وكلُّ متطلَّبٍ يسبق تابعَه، والمشتقّاتُ منها، ولكلّ رقعةِ منبعٍ وجهةُ اقتراح [L3-03 · L1-01]؛ وكلُّ مرقِّعٍ
فيه موجودٌ على القرص؛ وكلُّ رقعةٍ في patches/core/ خطوةٌ في الخطّة ومذكورةٌ في patches/README.md؛ وكلُّ مرقِّعٍ على
القرص (‏`build/patch_*.py` و`build/bake_*.py`) مسجَّلٌ فيه مرّةً واحدة [PM-01]؛ وعقودُ لون نتيجة بحث الطرفيّة فيه [THM-01m].

منقولةٌ كما هي [TST-04]: الأوّلُ من apply_plan.py، والثاني من manifest.py (اليوم docs/upstream_report.py)، والثالثُ
من patch_shape.py (وحُذفت تلك الوحدة، إذ لم يبقَ فيها فحص)، والرابعُ من نقطة الدخول. والرابعُ يمشي
`build/patch_*.py` و`build/bake_*.py` ولا يعلنها في `reads`، فـ`--where build/patch_x.py` لا يسرده.
يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module patches.manifest` (ثانية)،
و`--where patches/manifest.py` يسردها.
و`--module manifest` (اسمُ وحدة تقرير المنبع قبل نقلها [TST-04]) يطابق ذيلَ هذه الوحدة، فلا يشغّلها: يسرد الوحداتِ التي
ذهبت إليها فحوصُ الاسم القديم، ومنها هذه (‏`OLD_MODULES`).
"""
import os
import subprocess
import sys

from lint_checks._apply import _apply_mod, _env
from lint_checks._framework import BUILD, M, ROOT, _read, check


# ‏منقولٌ من apply_plan.py [TST-04].
@check("خطّةُ التطبيق سليمة: ملفّاتُها موجودة، ولا تكرار، وكلُّ متطلَّبٍ يسبق تابعَه، والمشتقّاتُ منها، ولكلّ رقعةِ منبعٍ وجهةُ اقتراح [L3-03 · L1-01]",
       subject="patches/manifest.py", reads=["patches/apply.py", "build/lib/manifests.py", "patches/core", "patches/mihrab-rtl.css", "patches/mihrab-identity.css", "patches/mihrab-glass.css", "patches/fonts/kawkab-mono.woff2"])
def _apply_plan_shape():
    ap = _apply_mod()
    with _env(MIHRAB_ARABIC_FONT=None):   # الخطُّ المحزوم نفسُه، لا ما في بيئة من يشغّل الطقم
        errs = ap.preflight(list(M.APPLY_STEPS), M, ROOT)
    assert not errs, "خطّةُ التطبيق معطوبة:\n   " + "\n   ".join(errs)
    keys = [(k, p, a) for k, p, a in M.APPLY_STEPS]
    dup = sorted({k for k in keys if keys.count(k) > 1})
    assert not dup, f"خطوةٌ مكرّرة في APPLY_STEPS: {dup}"
    order = [p.rsplit("/", 1)[-1] for k, p, _a in M.APPLY_STEPS if k == "patcher"]
    for dependent, prereqs in M.PATCHER_PREREQUISITES.items():
        assert dependent in order, (f"{dependent} في PATCHER_PREREQUISITES وليس في APPLY_STEPS — أضِف صفَّه إلى "
                                    f"الجدول أو احذفه من PATCHER_PREREQUISITES")
        for pre in prereqs:
            assert pre in order and order.index(pre) < order.index(dependent), (
                f"{dependent} يُطبَّق قبل متطلَّبه {pre} — يسقط البناءُ عنده. انقل صفَّه بعد {pre} في APPLY_STEPS")
    # المشتقّان يقرؤهما L0: كلُّ مرقِّعِ مصدرٍ في PATCHERS إلّا مرقِّعاتِ المخرَج، وكلُّ رقعةٍ في CORE_DIFFS.
    assert [n for n, _m, _t in M.PATCHERS] == [n for n in order if n not in M.L3_BUILD_PATCHERS], (
        "PATCHERS ليس مشتقًّا من APPLY_STEPS — لا يُحرَّر PATCHERS يدويًّا: أضِف الصفَّ إلى APPLY_STEPS")
    assert list(M.CORE_DIFFS) == [p for k, p, _a in M.APPLY_STEPS if k == "diff"] and M.CORE_DIFFS, (
        "CORE_DIFFS ليس مشتقًّا من APPLY_STEPS (أو فارغ) — لا يُحرَّر CORE_DIFFS يدويًّا: أضِف الصفَّ إلى APPLY_STEPS")
    # ‏[L1-01] كلُّ رقعةِ منبعٍ تعلن أين تُقترَح، ومنه يعرف L1 أعلى النقيِّ يقيسها: رقعةٌ بلا مدخلٍ لا تُقاس عليه
    # ولو كانت لمايكروسوفت، ومدخلٌ بلا رقعةٍ بقيّةُ حذفٍ تُضلِّل قارئَ الجدول.
    proposed = getattr(M, "DIFF_PROPOSED_TO", None)
    assert isinstance(proposed, dict), "DIFF_PROPOSED_TO غاب عن patches/manifest.py — أين تُقترَح كلُّ رقعةِ منبع [L1-01]"
    lost = [p for p in M.CORE_DIFFS if p not in proposed]
    stale = [p for p in proposed if p not in M.CORE_DIFFS]
    assert not lost and not stale, (
        "DIFF_PROPOSED_TO لا يطابق رُقَعَ المنبع في APPLY_STEPS"
        + (" · بلا مدخل: " + " · ".join(lost) if lost else "") + (" · مدخلٌ بلا رقعة: " + " · ".join(stale) if stale else ""))
    allowed = {M.PROPOSED_MICROSOFT, M.PROPOSED_VSCODIUM}
    bad = {p: t for p, t in proposed.items() if t not in allowed}
    assert not bad, f"وجهةُ اقتراحٍ مجهولة في DIFF_PROPOSED_TO: {bad} — المسموح: {sorted(allowed)}"
    assert any(p.endswith("/patch_xterm_bidi.py") for k, p, _a in M.APPLY_STEPS if k == "patcher"), (
        "xterm_bidi غاب عن APPLY_STEPS — يُرقَّع في شجرة المصدر قبل التحزيم [DR-08]")
    # ‏`--dry-run` كما يشغّله المطوّر: عمليّةٌ مستقلّة، تحمّل المانيفستَ بنفسها وتطبع الخطّةَ كلَّها.
    env = {k: v for k, v in os.environ.items() if k != "MIHRAB_ARABIC_FONT"}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "patches", "apply.py"), "--dry-run"],
                       capture_output=True, text=True, encoding="utf-8", errors="replace", env=env)
    n = len(M.APPLY_STEPS)
    assert r.returncode == 0 and f"الخطّة: {n} خطوة" in r.stdout and f"{n:02d}/{n:02d}" in r.stdout, (
        f"‏apply.py --dry-run لم يطبع الخطّةَ سليمة (rc={r.returncode}):\n{(r.stdout + r.stderr)[-600:]}")


# ‏منقولٌ من manifest.py [TST-04].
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


# ‏منقولٌ من patch_shape.py [TST-04]، وحُذفت تلك الوحدة.
@check("كلُّ رُقعةِ منبعٍ موصولةٌ: ملفُّها في patches/core/ خطوةٌ في APPLY_STEPS، ومذكورةٌ في patches/README.md",
       subject="patches/manifest.py", reads=["patches/core", "patches/README.md"])
def _core_diffs_wired():
    """رُقعةٌ في `patches/core/` لا يطبّقها أحدٌ **تُقرأ كأنّها تعمل**.

    والتطبيقُ صفٌّ واحد: خطوةُ `diff` في APPLY_STEPS (‏patches/manifest.py) يطبّقها المنفِّذ في البناء والتشغيل
    الحيّ، وفشلُها قاتلٌ هناك (يقيسه `_apply_executor_behaviour`). فيُقاس هنا الاتّجاهُ الآخر: كلُّ ملفٍّ `.patch`
    على القرص له صفّ — ملفٌّ بلا صفٍّ يخرج المنتجُ ناقصَه ولا يفشل شيء. وصفٌّ بلا ملفٍّ يُقال هنا أيضًا، قبل أن
    يُسقط المنفِّذُ البناءَ بعد جلب المنبع.
    """
    diffs = list(getattr(M, "CORE_DIFFS", []))
    assert diffs, "لا رُقَعَ منبعٍ في المانيفست — عمِيَ الفحص"
    missing = [d for d in diffs if not os.path.isfile(os.path.join(ROOT, *d.split("/")))]
    assert not missing, f"رُقعةُ منبعٍ مفقودة: {missing} — خطوةٌ في APPLY_STEPS (patches/manifest.py) بلا ملفّ: أعِد الملفّ، أو احذف خطوتَه من APPLY_STEPS"
    core = os.path.join(ROOT, "patches", "core")
    on_disk = sorted("patches/core/" + n for n in os.listdir(core) if n.endswith(".patch"))
    orphan = [p for p in on_disk if p not in diffs]
    assert not orphan, (f"رُقَعٌ في patches/core/ بلا خطوةٍ في APPLY_STEPS — لا تُطبَّق: {orphan}. أضِف لكلٍّ منها خطوتَها "
                        f"(\"diff\", \"<المسار>\", None) في موضعها من الخطّة (patches/README.md «أضفتَ رقعةَ منبع؟»)")
    readme = _read(os.path.join(ROOT, "patches/README.md"))
    for diff in diffs:
        # ورقعةٌ بلا سطرٍ في جدول `patches/README.md` دَينٌ لا يعرفه أحدٌ بعد أشهر.
        assert os.path.basename(diff) in readme, (
            f"‏{diff} غيرُ مذكورٍ في patches/README.md — رقعةٌ تُشحَن بلا مبرَّرٍ مكتوب")


# ── كلُّ مرقِّعٍ على القرص مسجَّلٌ في المانيفست [PM-01] (من نقطة الدخول)
@check("كلُّ مرقِّعٍ على القرص مسجَّلٌ في المانيفست [PM-01]",
       subject="patches/manifest.py")
def _every_patcher_registered():
    """المانيفستُ كان يُقرأ في اتّجاهٍ واحد: **مسجَّلٌ ⇐ موجودٌ على القرص**.

    والاتّجاهُ الآخرُ هو الذي يُؤذي: مُرقِّعٌ يُكتَب ويُوصَل بالبناء **ولا يُسجَّل** لا
    يدخل L1 إطلاقًا — لا مرساةَ تُفحَص، ولا idempotency، ولا نهاياتُ سطر. ولا رسالةَ
    تقول ذلك: القائمةُ تمرّ خضراءَ على ما فيها، والغائبُ غائبٌ عن العدّ أيضًا.

    وثمنُه قِيس: `patch_welcome_web_entries.py` بقي خارجَ القائمة، فمرّت مِرساتُه ذاتُ
    الـ`\n` الحرفيّ من كلّ طبقة، ونجح البناءُ على لينكس، **وسقط على ويندوز بعد `npm ci`
    وترقيعِ المنبع كلِّه**. خمسةُ مرقِّعاتٍ كانت خارج القائمة يومَ كُتِب هذا الحارس.

    والتصنيفُ إلزاميّ لا اختياريّ: إمّا `PATCHERS` (يُقاس على مصدر منبعٍ نظيف في L1)
    وإمّا `BUILD_PATCHERS` (لا مصدرَ منبعٍ له — ناتجُ بناءٍ أو سكربتُ VSCodium، وقاطعُه
    L2). و**لا ثالثَ**: ثالثٌ يعني بابًا يعود منه الصنفُ نفسُه.
    """
    import glob
    on_disk = sorted(os.path.basename(p) for p in
                     glob.glob(os.path.join(ROOT, "build", "patch_*.py")) +
                     glob.glob(os.path.join(ROOT, "build", "bake_*.py")))
    assert on_disk, "لا مرقِّعاتٍ في build/ — مسارٌ خاطئٌ في الحارس نفسِه (tests/static/lint_checks/patches/manifest.py) [PM-01]"
    src = {p for p, _m, _t in M.PATCHERS}
    build = set(M.BUILD_PATCHERS)
    both = src & build
    assert not both, (
        "مرقِّعاتٌ في القائمتين معًا: " + "، ".join(sorted(both)) +
        " — والتصنيفُ يحدّد أيُّ طبقةٍ تقيسها، فالازدواجُ يعني قياسًا متناقضًا [PM-01]")
    missing = [p for p in on_disk if p not in src and p not in build]
    assert not missing, (
        "مرقِّعاتٌ على القرص خارجَ المانيفست: " + "، ".join(missing) +
        " — ومرقِّعٌ غيرُ مسجَّلٍ لا يدخل L1: لا مرساةَ تُفحَص ولا نهاياتُ سطرٍ تُجرَّب، "
        "ولا شيءَ يقول ذلك. سجّله في patches/manifest.py: في PATCHERS (له مصدرُ منبعٍ نظيف) أو في "
        "BUILD_PATCHERS (يعمل على ناتج بناءٍ أو سكربتِ VSCodium) [PM-01]")
    ghost = [p for p in sorted(src | build) if p not in on_disk]
    assert not ghost, (
        "مسجَّلٌ ولا وجودَ له على القرص: " + "، ".join(ghost) + " [PM-01]")


# ── ‏[THM-01m] عقودُ لون نتيجة البحث الحاليّة في الطرفيّة: عليها يقوم قياسُه في lint_checks/extensions/mihrab_themes/gen_themes.py
@check("بحثُ الطرفيّة: عقودُ المنبع على أنّ النتيجة الحاليّة مُصمَتةٌ والبقيّةَ ممزوجةٌ والنصَّ يُصحَّح [THM-01m]",
       subject="patches/manifest.py", reads=[])
def _terminal_match_contracts():
    pinned = [needle for _rel, needle, why in M.UPSTREAM_CONTRACTS if "[THM-01m]" in why]
    missing = [part for part in ("activeMatchBackground: findMatchBackground?.toString()", "findMatchHighlightBackground?.blend(terminalBackground)",
                                 "default: 4.5,") if not any(part in n for n in pinned)]
    assert not missing, f"لا عقدَ [THM-01m] في UPSTREAM_CONTRACTS على {' · '.join(missing)} — عليه يقوم قياسُ نتيجة الطرفيّة"
