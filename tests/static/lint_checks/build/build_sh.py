# -*- coding: utf-8 -*-
"""فحوصُ `build/build.sh`، بترتيبها: كلُّ مرقِّعٍ في L3_BUILD_PATCHERS يُستدعى منه لا للتحقّق وحدَه؛ ويهيّئ
المنفِّذ: يصدّر MIHRAB_ROOT، ويفحص الخطّةَ قبل المنبع، والخطُّ البديلُ مطلقٌ وغيابُه قاتل، ولا ينسخ شيئًا [L3-03].

منقولةٌ كما هي [TST-04]: الأوّلُ من manifest.py، والثاني من apply_plan.py. يكتشفها L0 (‏`_discover`) بلا سطرِ
استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module build.build_sh` (ثانية)،
و`--where build/build.sh` يسردها.
"""
import os
import re
import subprocess
import tempfile

from lint_checks._apply import _rmtree
from lint_checks._sh import _sh_block_depths
from lint_checks._framework import BUILD, M, ROOT, _bash, _read, check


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


def _build_sh_live():
    with open(os.path.join(BUILD, "build.sh"), encoding="utf-8") as f:
        return [ln for ln in f.read().split("\n") if not ln.lstrip().startswith("#")]


def _font_export_block(lines):
    """كتلةُ تصدير MIHRAB_ARABIC_FONT من build.sh: من شرطها إلى `fi` الذي يغلقها."""
    a = lines.index('if [[ -n "${MIHRAB_ARABIC_FONT:-}" ]]; then')
    b = lines.index("fi", a)
    return "\n".join(lines[a:b + 1])


@check("build.sh يهيّئ المنفِّذ: يصدّر MIHRAB_ROOT، ويفحص الخطّةَ قبل المنبع، والخطُّ البديلُ مطلقٌ وغيابُه قاتل، ولا نسخ [L3-03]",
       subject="build/build.sh", reads=["patches/manifest.py"])
def _build_sh_prepares_executor():
    """الحقنُ يجد المنفِّذَ بـMIHRAB_ROOT، ويشغّله في شجرة المنبع: مسارُ خطٍّ نسبيٌّ إلى مجلّد التشغيل يُحَلّ هناك
    إلى غيره، فيُصدَّر مطلقًا. والخطّةُ المعطوبة تُكتشف في ثانية التهيئة لا بعد جلب المنبع. وسطرُ نسخٍ إلى جوار
    الشجرة طريقٌ ثانٍ لا يقرؤه أحد — يُظَنّ أنّه المطبَّق."""
    lines = _build_sh_live()
    live = "\n".join(lines)
    assert 'export MIHRAB_ROOT="$ROOT"' in lines, "build.sh لا يصدّر MIHRAB_ROOT — كتلةُ الحقن لا تجد المنفِّذ"
    # السطرُ يبدأ بالأمر نفسِه (لا `: ` ولا `true &&` قبله)، وتاليه فرعُ فشلٍ قاتلٌ وحده (لا `|| true ||`).
    dry = [i for i, ln in enumerate(lines) if re.match(r'"\$PY_BIN" "\$ROOT/patches/apply\.py" --dry-run\b', ln)]
    assert len(dry) == 1, f"build.sh لا يفحص الخطّةَ بـapply.py --dry-run مرّةً واحدة في مطلع سطر ({len(dry)})"
    assert lines[dry[0]].rstrip().endswith("\\") and re.match(r"\s*\|\| \{[^{}]*exit 1; \}\s*$", lines[dry[0] + 1]), (
        "فشلُ --dry-run في build.sh لا يوقف البناء — المنتظَر سطرُه ثمّ `|| { …; exit 1; }` وحده")
    upstream = next((i for i, ln in enumerate(lines) if "patch_bundle_extensions.py" in ln and "$PY_BIN" in ln), None)
    assert upstream is not None and dry[0] < upstream, (
        "فحصُ الخطّة في build.sh يأتي بعد ترقيع build.sh المنبع — يُكتشف العطبُ بعد جلب المنبع لا قبله")
    # ‏وكلاهما والتصديرُ في عمق صفر قبل ترقيع build.sh المنبع: داخلَ `if false` أو دالّةٍ لا تُستدعى
    # يبقى السطرُ ولا يعمل، فيُكتشف الغيابُ في كتلة الحقن بعد جلب المنبع.
    with open(os.path.join(BUILD, "build.sh"), encoding="utf-8") as f:
        full = f.read().split("\n")
    _end, depths, _neg = _sh_block_depths("\n".join(full))
    up_full = next(i for i, ln in enumerate(full) if "patch_bundle_extensions.py" in ln and "$PY_BIN" in ln)
    for label, pred in (("export MIHRAB_ROOT", lambda ln: ln == 'export MIHRAB_ROOT="$ROOT"'),
                        ("apply.py --dry-run", lambda ln: ln.startswith('"$PY_BIN" "$ROOT/patches/apply.py" --dry-run'))):
        at = [i for i, ln in enumerate(full) if pred(ln)]
        assert len(at) == 1 and depths[at[0]] == 0 and at[0] < up_full, (
            f"‏{label} في build.sh ليس سطرًا واحدًا في عمق صفر قبل ترقيع build.sh المنبع "
            f"(مواضع {at}، أعماق {[depths[i] for i in at]}) — داخلَ شرطٍ أو دالّة لا يعمل")
    copies = [ln.strip() for ln in lines if re.search(r'cp -[a-z]*f? "\$ROOT/(build/patch_|patches/core|patches/mihrab-)', ln)
              and '"$UP/.mihrab-' in ln]
    assert not copies, ("build.sh ما زال ينسخ الطبقةَ الثالثة إلى جوار الشجرة — لا يقرؤها أحد بعد المنفِّذ:\n   "
                        + "\n   ".join(copies[:5]))
    font = '"${MIHRAB_ARABIC_FONT:-$ROOT/' + M.ARABIC_FONT + '}"'
    assert font in live, f"خطُّ build.sh الافتراضيّ (للترحيب) ليس ARABIC_FONT ({M.ARABIC_FONT}) — وحِّدهما: ‏{font}"

    bash = _bash()
    assert bash, "لا bash لتشغيل كتلة الخطّ من build.sh"
    block = _font_export_block(lines)
    tmp = tempfile.mkdtemp(prefix="mihrab-l0-font-")
    try:
        os.makedirs(os.path.join(tmp, "fonts"))
        with open(os.path.join(tmp, "fonts", "alt.woff2"), "wb") as f:
            f.write(b"ALT")
        script = os.path.join(tmp, "font.sh")
        with open(script, "w", encoding="utf-8", newline="\n") as f:
            f.write("set -e\nwinpath() { printf '%s' \"$1\"; }\n" + block + '\nprintf "%s" "${MIHRAB_ARABIC_FONT:-}"\n')

        def run(val):
            env = {k: v for k, v in os.environ.items() if k != "MIHRAB_ARABIC_FONT"}
            if val is not None:
                env["MIHRAB_ARABIC_FONT"] = val
            r = subprocess.run([bash, script.replace("\\", "/")], capture_output=True, cwd=tmp, env=env)
            return r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")

        rc, out, err = run("fonts/alt.woff2")
        assert rc == 0 and out.endswith("/fonts/alt.woff2") and out != "fonts/alt.woff2", (
            f"خطٌّ بديلٌ بمسارٍ نسبيّ لم يُصدَّر مطلقًا (rc={rc}): «{out}» {err[-200:]}")
        rc, out, err = run("fonts/none.woff2")
        assert rc != 0 and "MIHRAB_ARABIC_FONT" in err, f"خطٌّ بديلٌ غائب لم يوقف build.sh (rc={rc})"
        rc, out, err = run(None)
        assert rc == 0 and out == "", f"بلا MIHRAB_ARABIC_FONT صدّرت الكتلةُ شيئًا: «{out}»"
    finally:
        _rmtree(tmp)
