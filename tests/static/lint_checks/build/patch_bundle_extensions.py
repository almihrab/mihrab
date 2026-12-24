# -*- coding: utf-8 -*-
"""فحوصُ `build/patch_bundle_extensions.py`، بترتيبها: وسمُ إصدار رُقَع النواة مشتقٌّ من قالب الحقن وحاضرٌ فيه،
و`build.sh` يسأل الوحدةَ عنه لا يقرأ نصَّها (L0-2أ)؛ وكتلةُ الحقن تطبّق الطبقةَ الثالثة بالمنفِّذ (‏`patches/apply.py`)
بوضع build على الشجرة بعد أصول الهويّة، وتفشل إن غاب أو فشل [L3-03]؛ وكتلةُ أصول الهويّة فيها = BRANDING_INJECT سطرًا
سطرًا وجداولُ الوجهات مشتقّةٌ منه، وتعمل في bash بعد التجهيز فتحمل كلُّ وجهةٍ بايتاتِ مصدرها (فحصٌ سلوكيّ)، ومساعداتُها
تعضّ على بياناتٍ فاسدة (اختبارٌ ذاتيّ)؛ ولكلّ وجهة حقنٍ في sessions والمصادقة قارئٌ مسجَّلٌ أو سببٌ معلَن،
ووجهاتُ الحقن وقرّاؤها و‎`set -e`‎ قائمةٌ في المنبع [L0-7]؛ ومرقِّعاتُ مصدر vscode تُطبَّق بعد الـreset بخطوةٍ في
المانيفست، لا من build.sh مباشرةً [SRC-01].

منقولةٌ كما هي [TST-04]: الأوّلُ من inject.py، والثاني من apply_plan.py (وحُذفت الوحدتان، إذ لم يبقَ فيهما فحص)،
والستّةُ الأخيرة من نقطة الدخول ومعها مساعداتُها وجدولا القرّاء (‏_INJECT_CONSUMERS و_INJECT_NO_READER)؛
وحُذف من فحص [SRC-01] استيرادُ importlib.util المحلّيّ، فالوحدةُ تستورده في رأسها. وفحصُ [SRC-01] يمشي
`build/patch_*.py` كلَّها ولا يعلنها في `reads`.
وقالبُ الحقن المحمَّل صار `_pbe_template` لأنّ `_inject_template` المنقولَ يقرأ القالبَ من نصّ المصدر.
يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module build.patch_bundle_extensions` (نحو دقيقة: الفحصُ
السلوكيّ واختبارُه الذاتيّ يشغّلان bash مرّاتٍ)،
و`--where build/patch_bundle_extensions.py` يسردها.
"""
import importlib.util
import os
import re
import subprocess
import sys
import tempfile

from lint_checks._apply import _rmtree
from lint_checks._brand_stage import (_INJECT_WHERE, _STAGE_END, _STAGE_FIX, _STAGE_SRC, _STAGE_START, _STAGE_WHERE,
                                       _diff_msg, _stage_errors)
from lint_checks._filetypes import _filetype_created_dests
from lint_checks._framework import B, BUILD, M, ROOT, _bash, _read, _upstream, check
from lint_checks._parallel import _in_parallel
from lint_checks._sh import _sh_blank, _sh_block, _sh_block_depths, _sh_block_info, _sh_expand


@check("إصدار رُقَع النواة: VERSION_MARK حاضر في INJECT (لا حقنٌ بائت)",
       subject="build/patch_bundle_extensions.py", reads=["build/build.sh"])
def _core_patch_version_embedded():
    """رفعُ CORE_PATCH_VERSION دون تحديث التعليق داخل INJECT خطأٌ **حدث فعلًا**.

    ‏patch_bundle_extensions يتحقّق منه وقت التشغيل ويُجهض — لكنّ ذلك يقع داخل `build.sh`
    بعد دقائق من التجهيز. هنا يصير الفشلُ ثانيتين. (ولو غاب الحارسان معًا لبقي البناءُ
    يستعمل حقنًا بائتًا بلا الرُقَع الجديدة — نجاحٌ كاذب، أسوأ من إخفاق.)
    """
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_pbe", os.path.join(BUILD, "patch_bundle_extensions.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.VERSION_MARK in mod.INJECT, (
        f"«{mod.VERSION_MARK}» غير موجود في INJECT — حدّث التعليق داخل الكتلة مع رفع الإصدار.")

    # **والاتّجاهُ المعاكس — وهو الذي وقع.** الفحصُ أعلاه يمسك «رُفِع الإصدارُ ونُسِي
    # التعليق». أمّا «وُسِّعت الكتلةُ ونُسِي الإصدارُ» فكان يمرّ صامتًا: يرى المرقِّعُ
    # وسمَه الحاليَّ في `build.sh` المُرقَّع من بناءٍ سابق فيتخطّى، ولا يُستعاد الملفُّ
    # نظيفًا، ولا تُحقَن الرقعةُ الجديدة. البناءُ ينجح والرقعةُ غائبة.
    #
    # قِيس يوم 2026-09-04: أُضيفت رقعةُ بيانات نسخةِ ويندوز إلى INJECT بلا رفعِ الإصدار،
    # فبُني ‎1.126.05942‎ كاملًا والثنائيّاتُ ما زالت تقول «VSCodium» و«Microsoft
    # Corporation». وما كشفه إلّا حارسُ L2 الذي كُتب للرقعة نفسِها.
    # **لا بصمةَ مكتوبةً بيد بعد اليوم.** حُرِس هذا الموضعُ ببصمةٍ ثابتةٍ ثمّ بسجلٍّ
    # بالإصدارات، وكلاهما يسأل «هل حدّثتَ الثابت؟» لا «هل تغيّر المحتوى؟» — وجُرِّب
    # المسارُ الذي يُبطلهما (تغييرُ الحقن ثمّ نسخُ البصمة الجديدة من رسالة الخطأ)
    # فمرّ أخضرَ والوسمُ لم يتحرّك. فصار الوسمُ **مشتقًّا من المحتوى**، والخطوةُ
    # اليدويّةُ التي كانت تُنسى لم تعد موجودة.
    #
    # فما يبقى للحارس شيئان: أنّ الاشتقاق يعمل، وأنّ الوسمَ فعلًا داخلَ الحقن.
    import hashlib
    expect = mod._derive_mark(mod._INJECT_TEMPLATE)
    assert mod.VERSION_MARK == expect, (
        f"الوسمُ ليس مشتقًّا من القالب ({mod.VERSION_MARK} ≠ {expect}) — "
        f"أُعيد إلى الكتابة اليدويّة، فعاد بابُ «حقنٍ يُتخطّى صامتًا».")
    assert "{MARK}" not in mod.INJECT, "موضعُ الوسم لم يُستبدَل — سيُحقَن `{MARK}` حرفيًّا"
    assert mod._INJECT_TEMPLATE.count("{MARK}") == 1,         "موضعُ الوسم ليس واحدًا في القالب — الاشتقاقُ يفترض موضعًا واحدًا"
    # وحسّاسيّةٌ فعليّة: حرفٌ واحدٌ يغيّر الوسم.
    mutated = mod._INJECT_TEMPLATE.replace("محراب:", "محراب :", 1)
    assert mod._derive_mark(mutated) != mod.VERSION_MARK,         "الاشتقاقُ لا يتأثّر بتغيّر المحتوى — دالّةٌ ميّتة"
    del hashlib

    # **وما يقرؤه `build.sh` فعلًا.** الطبقةُ تستورد الوحدةَ، و`build.sh` كان يقرأ
    # نصَّها بـ`sed` بحثًا عن `CORE_PATCH_VERSION = "…"`. فلمّا صار الوسمُ مشتقًّا
    # اختفى الثابتُ من النصّ وسقط البناءُ بـ«تعذّر الاشتقاق» — والطبقاتُ الأربعُ
    # خضراء. صار `build.sh` **يسأل الوحدةَ** لا يقرأ نصَّها؛ وهذا يشترط بقاءَ ذلك.
    sh = _read(os.path.join(BUILD, "build.sh"))
    assert "sed -n 's/.*CORE_PATCH_VERSION" not in sh, (
        "‏build.sh يقرأ CORE_PATCH_VERSION من نصّ الملفّ — والثابتُ مشتقٌّ لا مكتوب. "
        "اسأل الوحدةَ باستيرادها.")
    assert "m.CORE_PATCH_VERSION" in sh, (
        "‏build.sh لا يشتقّ CORE_PATCH_VERSION من الوحدة — مصدرُ الحقيقة انفصل، "
        "فيحرس البناءُ وسمًا غيرَ الذي يُحقَن.")


def _load_path(path, name):
    dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        sys.dont_write_bytecode = dwb
    return mod


def _pbe_mod():
    return _load_path(os.path.join(BUILD, "patch_bundle_extensions.py"), "_pbe_plan")


def _pbe_template():
    return _pbe_mod()._INJECT_TEMPLATE


# سطرُ البداية الذي تبدأ به الطبقةُ الثالثة في كتلة الحقن، وآخرُ ما قبله: أصولُ الهويّة.
_INJECT_L3_HEAD = "  # محراب: الطبقةُ الثالثة — منفِّذُ `patches/apply.py`"
_INJECT_BRANDING_LAST = 'echo "محراب: طُبِّقت هويّةُ صفحة الدخول بحساب GitHub"'
# بقايا الطريق القديم: نسخٌ بجوار الشجرة يشغّلها الحقن. أيٌّ منها في القالب يعني طريقًا ثانيًا للطبقة الثالثة.
_INJECT_RESIDUE = (".mihrab-patch-", "_mihrab_apply", ".mihrab-core", ".mihrab-kawkab-mono", "for _sheet in")

_FAKE_EXECUTOR = (
    "import os, sys\n"
    "with open(os.environ['FAKE_LOG'], 'w', encoding='utf-8') as f:\n"
    "    f.write(repr((sys.argv[1:], os.path.basename(os.getcwd()))))\n"
    "sys.exit(int(os.environ.get('FAKE_RC', '0')))\n")


@check("كتلةُ الحقن تطبّق الطبقةَ الثالثة بالمنفِّذ: بوضع build على الشجرة بعد أصول الهويّة، وتفشل إن غاب أو فشل [L3-03]",
       subject="build/patch_bundle_extensions.py")
def _inject_runs_executor():
    """البناءُ يطبّق الطبقةَ الثالثة من كتلة الحقن (داخل build.sh المنبع بعد `cd vscode`). يُشغَّل نصُّها نفسُه في
    bash بمنفِّذٍ وهميٍّ يسجّل ما استُدعي به: الوسائط، ومن أيّ مجلّد. وMIHRAB_ROOT غائبًا أو فشلُ المنفِّذ يوقفان
    الكتلةَ برسالتها — لا تُكمل إلى التصريف بشجرةٍ نصفِ مرقَّعة."""
    text = _pbe_template()
    left = [r for r in _INJECT_RESIDUE if r in text]
    assert not left, (f"في كتلة الحقن بقايا الطريق القديم {left} — الطبقةُ الثالثة تُطبَّق بالمنفِّذ وحده، "
                      f"فصفُّ المرقِّع في APPLY_STEPS (patches/manifest.py) لا سطرٌ في الحقن")
    assert text.count(_INJECT_L3_HEAD) == 1, "لا سطرَ بدايةٍ واحدًا للطبقة الثالثة في كتلة الحقن"
    a = text.index(_INJECT_L3_HEAD)
    assert text.count(_INJECT_BRANDING_LAST) == 1, (
        f"آخرُ سطرٍ في كتلة الهويّة ({_INJECT_BRANDING_LAST}) ليس في القالب مرّةً واحدة — تغيّر؟ "
        "حدِّث _INJECT_BRANDING_LAST في lint_checks/build/patch_bundle_extensions.py وإلّا لم يُقَس ترتيبُ الطبقة الثالثة بعدها")
    assert text.index(_INJECT_BRANDING_LAST) < a, (
        "الطبقةُ الثالثة تسبق أصولَ الهويّة في كتلة الحقن — مرقِّعاتٌ ترقّع ما تنسخه الهويّة (code-icon.svg …)")
    snippet = text[a:]
    bash = _bash()
    assert bash, "لا bash لتشغيل كتلة الحقن — ثبّت Git for Windows"
    tmp = tempfile.mkdtemp(prefix="mihrab-l0-inject-")
    try:
        root = os.path.join(tmp, "repo")
        os.makedirs(os.path.join(root, "patches"))
        with open(os.path.join(root, "patches", "apply.py"), "w", encoding="utf-8") as f:
            f.write(_FAKE_EXECUTOR)
        tree = os.path.join(tmp, "up", "vscode")
        os.makedirs(tree)
        script = os.path.join(tmp, "up", "inject.sh")
        with open(script, "w", encoding="utf-8", newline="\n") as f:
            f.write('set -e\ncd "$(dirname "$0")/vscode" || exit 97\n_MIHRAB_PY="$L0_PY"\n' + snippet + "\nexit 0\n")
        logf = os.path.join(tmp, "log")
        py = sys.executable.replace("\\", "/")

        def run(**kv):
            env = {k: v for k, v in os.environ.items() if k not in ("MIHRAB_ROOT", "FAKE_RC")}
            env.update(L0_PY=py, FAKE_LOG=logf, PYTHONDONTWRITEBYTECODE="1")
            env.update({k: v for k, v in kv.items() if v is not None})
            if os.path.exists(logf):
                os.remove(logf)
            r = subprocess.run([bash, script.replace("\\", "/")], capture_output=True, env=env)
            called = None
            if os.path.exists(logf):
                with open(logf, encoding="utf-8") as f:
                    called = f.read()
            return r.returncode, r.stderr.decode("utf-8", "replace"), called

        rc, err, called = run(MIHRAB_ROOT=root.replace("\\", "/"))
        assert rc == 0, f"كتلةُ الحقن لم تنجح بمنفِّذٍ ناجح (rc={rc}): {err[-300:]}"
        assert called == repr((["--mode", "build", "--tree", "."], "vscode")), (
            f"كتلةُ الحقن استدعت المنفِّذَ بغير «--mode build --tree .» من جذر الشجرة: {called}")
        rc, err, called = run(MIHRAB_ROOT=root.replace("\\", "/"), FAKE_RC="1")
        assert rc == 1 and "فشلت الطبقةُ الثالثة" in err, (
            f"فشلُ المنفِّذ لم يوقف كتلةَ الحقن برسالتها (rc={rc}): {err[-300:]}")
        rc, err, called = run()
        assert rc == 1 and called is None and "MIHRAB_ROOT" in err, (
            f"كتلةُ الحقن بلا MIHRAB_ROOT لم تتوقّف قبل أيّ تطبيق برسالةٍ تسمّيه (rc={rc}): {err[-300:]}")
        rc, err, called = run(MIHRAB_ROOT=os.path.join(tmp, "nowhere").replace("\\", "/"))
        assert rc == 1 and called is None and "MIHRAB_ROOT" in err and "فشلت الطبقةُ الثالثة" not in err, (
            f"MIHRAB_ROOT بلا patches/apply.py لم يوقفه حارسُ الجذر برسالته (rc={rc}): {err[-300:]}")
    finally:
        _rmtree(tmp)


# ── كتلةُ أصول الهويّة في الحقن: جدولُها، وتشغيلُها مع التجهيز، واختبارُ مساعداتها [L0-7] (من نقطة الدخول)
def _sh_opens(t):
    """هل يفتح السطرُ كتلة؟ بنهايته لا ببدايته (‏`… | while read x; do` حلقةٌ)."""
    import re
    return bool(re.search(r"(^|[;|&\s])(then|do)\s*$", t) or re.match(r"case\b.*\bin\s*$", t))


def _sh_closes(t):
    import re
    return bool(re.match(r"(fi|done|esac)\b", t))


# مجلّدُ التجهيز قاتلٌ قبل كتلة الهويّة: ‏cd في أيّ فرعٍ قبلها (‏if/for/دالّة/{ }) يُكذِب شرطَها فتُتخطّى كلُّها
# بصمت؛ والقائمةُ السوداء للأشكال لا تنتهي، أمّا هذا السطرُ فيُفشِل البناءَ مهما كان سببُ الغياب.
_STAGE_DIR_FATAL = re.compile(r'^\s*\[ -d \.\./\.mihrab-branding \] \|\| \{ echo "[^"]*" >&2; exit 1; \}\s*$')


def _inject_module_errors(tpl, inject, mark, body):
    """ما يكتبه المرقِّعُ فعلًا (‏INJECT بوسمه) = القالبُ المقروءُ من المصدر؛ تعديلُه في بايثون بعد التعريف
    (‏`INJECT = INJECT.replace(…)`) لا يُرى في نصّ المصدر. وسائطُ لا وحدةٌ مستوردة، فتُختبر ذاتيًّا."""
    want = _inject_template(body)
    if tpl != want or inject != want.replace("{MARK}", mark):
        return ["build/patch_bundle_extensions.py يغيّر _INJECT_TEMPLATE أو INJECT بعد تعريفه — ما يُحقَن غيرُ ما يُفحص"]
    return []


def _inject_template(body):
    """قيمةُ `_INJECT_TEMPLATE` كما تصل إلى bash (بعد تفسير هروب بايثون)، لا نصُّها في المصدر:
    ‏`\\\\` في المصدر شرطةٌ واحدة في القالب، و`\\"` علامةُ اقتباس — فمحلّلُ الصدفة على نصّ المصدر يضلّ."""
    import ast
    tree = ast.parse(body)
    for node in tree.body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "_INJECT_TEMPLATE" for t in node.targets):
            return ast.literal_eval(node.value)
    raise AssertionError("لا `_INJECT_TEMPLATE` في build/patch_bundle_extensions.py (تغيّر اسمُ القالب؟)")


def _inject_parts(body, with_prefix=False, split=False):
    """(أسطرُ كتلة الهويّة داخل شرطها، وبقيّةُ قالب الحقن) — بلا أسطر التعليق. نهايةُ الكتلة الـ`fi`
    المطابقُ لشرط ‎`-d`‎ (بالعمق)، فسطرٌ بعده خارجها ولو سبق شرطَ locale. و‎`split`‎ يفصل البقيّةَ:
    (الكتلة، ما بعدها، ما قبلها) — لـ‎`_inject_table_errors(…, before=)`‎. و«ما قبلها» ما يُنفَّذ قبلها:
    جسمُ دالّةٍ معرَّفةٍ قبلها في «ما بعدها» (قد تُستدعى بعدها)."""
    import re
    head = "if [ -d ../.mihrab-branding ]; then"
    where = " (build/patch_bundle_extensions.py، ‎_INJECT_TEMPLATE‎)"
    # الشرطُ حرفيًّا (خطأٌ في اسمه يتخطّى الهويّةَ كلَّها والبناءُ أخضر)، وعلى سطره وحده.
    assert re.search(r"(?m)^  if \[ -d \.\./\.mihrab-branding \]; then$", body), \
        f"كتلةُ الهويّة ليست تحت `if [ -d ../.mihrab-branding ]; then` حرفيًّا{where}"
    key = '_INJECT_TEMPLATE = """'
    assert key in body, f"لا `{key}` في build/patch_bundle_extensions.py (تغيّر اسمُ القالب؟)"
    tpl = _inject_template(body).replace("\\\n", " ")
    tl = tpl.splitlines()
    a = next((i for i, ln in enumerate(tl) if ln.strip() == head), None)
    assert a is not None, f"كتلةُ الهويّة ليست في القالب نفسه{where}"
    code = [(i, ln.strip()) for i, ln in enumerate(tl) if ln.strip() and not ln.lstrip().startswith("#")]
    # ولا شيءَ يلفّها في القالب: شرط، ‏`cond && {`، دالّةٌ لا تُستدعى، heredoc — كلُّها تتخطّاها بصمت.
    # ‏_sh_block_info محلّلُ الصدفة في هذا الملفّ نفسِه (يعرف المجموعاتِ والدوالَّ وheredoc).
    _end, depths, _neg, owners = _sh_block_info("\n".join(tl))
    assert depths[a] == 0, (f"كتلةُ الهويّة ليست على عمق صفرٍ في قالب الحقن (عمقُها {depths[a]}: شرطٌ أو "
                            f"مجموعةٌ أو دالّةٌ أو heredoc يلفّها فيتخطّاها بصمت){where}")
    # ولا تغييرَ لسياقها في القالب كلِّه: ‏cd/pushd/popd على العمق صفر (فيكذب ‎`[ -d ../.mihrab-branding ]`‎)،
    # و‏alias وexpand_aliases و‏`enable -n`، ودالّةٌ تظلّل أمرًا تستعمله الكتلة (‏cp، [، test، echo، exit).
    shadow = []
    for i, ln in enumerate(tl):
        t = ln.strip()
        if not t or t.startswith("#"):
            continue
        # في موضع الأمر وفي أيّ عمق. و‏cd لا يُمنع هنا: السطرُ القاتل على مجلّد التجهيز قبل الكتلة يُفشِل
        # البناءَ إن تغيّر المجلّد بأيّ شكل، و‎`( cd x && … )`‎ في قشرةٍ فرعيّة إعادةُ هيكلةٍ سليمة.
        cmd = r"(?:^|[;&|(]\s*|\b(?:then|do|else)\s+)"
        if re.search(cmd + r"(alias\b|shopt\s+-s\s+expand_aliases\b|enable\s+-n\b|hash\s+-p\b)", t) or \
                re.search(cmd + r"(?:function\s+(?:cp|test|echo|exit|\[)\b|(?:cp|test|echo|exit|\[)\s*\(\s*\))", t) or \
                re.search(r"(?:^|[;&|\s])(?:export\s+)?PATH\+?=", t):
            shadow.append(t)
    assert not shadow, (f"قالبُ الحقن يغيّر سياقَ كتلة الهويّة (‏alias، أو hash -p، أو PATH=، أو "
                        f"دالّةٌ تظلّل cp/test/echo/exit): {shadow[0]} — لُفَّ الانتقالَ في قشرةٍ فرعيّة "
                        f"‎`( cd …; … )`‎ أو انقله بعد كتلة الهويّة{where}")
    # والتمييزُ بين ما قبل الكتلة وما بعدها (‏`split`) قائمٌ على ‎`set -e`‎ في build.sh المنبع: وجهةٌ مجلّدُها
    # ممحوٌّ قبل الكتلة تُفشِل ‏cp بعدها البناءَ. ‏`set +e` في القالب يجعل ذلك الفشلَ صامتًا.
    errexit_off = [ln.strip() for ln in tl if not ln.lstrip().startswith("#")
                   and re.search(r"(?:^|[;&|({]\s*|\b(?:then|do|else)\s+)set\b[^;&|\n]*?\s"
                                 r"(?:\+[a-zA-Z]*e[a-zA-Z]*|\+o\s+errexit)\b", ln.strip())]
    assert not errexit_off, (f"قالبُ الحقن يطفئ ‎`set -e`‎ ({errexit_off[0]}): فشلُ نسخ أصلٍ يصير صامتًا "
                             f"والبناءُ يُشحن بأصل VSCodium{where}")
    # ولا خروجَ قبلها على العمق صفر (‏`return 0` يتخطّى ما بعده كلَّه؛ ‏`exit 1` في فرع خطأٍ عمقُه > 0).
    early = [tl[i].strip() for i in range(a) if depths[i] == 0 and not tl[i].lstrip().startswith("#")
             and re.search(r"\b(?:return\b|exit\b(?!\s+[1-9]))", tl[i])]
    assert not early, f"خروجٌ في قالب الحقن قبل كتلة الهويّة يتخطّاها: {early[0]}{where}"
    fat = [i for i in range(a) if _STAGE_DIR_FATAL.match(tl[i])]
    assert fat, ("لا فحصَ قاتلًا لمجلّد التجهيز قبل كتلة الهويّة — المطلوب ‎`[ -d ../.mihrab-branding ] || "
                 f"{{ echo \"…\" >&2; exit 1; }}`‎ قبلها مباشرةً (بدونه يتخطّى ‏cd أو تجهيزٌ لم يجرِ الكتلةَ كلَّها بصمت){where}")
    between = [tl[i].strip() for i in range(fat[-1] + 1, a)
               if tl[i].strip() and not tl[i].lstrip().startswith("#") and not re.match(r'echo (?:"[^"$`]*"|\'[^\']*\')$', tl[i].strip())]
    assert not between, (f"السطرُ «{between[0]}» يفصل الفحصَ القاتل لمجلّد التجهيز عن كتلة الهويّة — انقله قبل "
                         f"الفحص أو بعد الكتلة (‏echo \"…\" وحده مقبولٌ بينهما){where}")
    d, b = 0, None
    for i, t in code:
        if i < a:
            continue
        d += 1 if _sh_opens(t) else -1 if _sh_closes(t) else 0
        if d == 0:
            b = i
            break
    assert b is not None, f"كتلةُ الهويّة بلا `fi` يغلقها{where}"
    inner = [ln for ln in tl[a + 1:b] if not ln.lstrip().startswith("#")]
    outside = [ln for ln in tl[:a] + tl[b + 1:] if not ln.lstrip().startswith("#")]
    if split:
        # «قبل الكتلة» زمنُ التنفيذ لا موضعُ السطر: جسمُ دالّةٍ معرَّفةٍ قبلها قد يُستدعى بعدها، فيُقاس
        # كما بعدها. والحكمُ **مغلق**: لا يُعدّ السطرُ قبلها إلّا إن كان كلُّ
        # مالكٍ في سلسلته بنيةَ تحكّمٍ (‏for/while/until/if/case) ولم يكن هو تعريفَ دالّة — فدالّةُ السطر الواحد،
        # و‎`{`‎ على سطرٍ تالٍ، وجسمُ القشرة الفرعيّة، كلُّها «بعدها».
        ctl_re = re.compile(r"^\s*(?:for|while|until|if|elif|else|case)\b")
        fn_re = re.compile(r"(?:^\s*|[;&|]\s*)(?:function\s+[\w-]+|[\w-]+\s*\(\s*\))")

        def runs_before(i):
            if fn_re.search(tl[i]):
                return False
            j, seen = owners[i], set()
            while j is not None:
                if j in seen or not ctl_re.match(tl[j]):
                    return False
                seen.add(j)
                j = owners[j]
            return True
        code_ = [i for i in range(a) if not tl[i].lstrip().startswith("#")]
        after = [tl[i] for i in code_ if not runs_before(i)] + \
            [ln for ln in tl[b + 1:] if not ln.lstrip().startswith("#")]
        return inner, after, [tl[i] for i in code_ if runs_before(i)]
    if with_prefix:
        # الكتلةُ نفسُها بشرطها وfi‌ها (ما يلفّها يرفضه فحصُ العمق أعلاه؛ وما قبلها في القالب يحتاج شجرةً حقيقيّة).
        return inner, outside, "\n".join(tl[a:b + 1])
    return inner, outside


_TABLES_WHERE = " (الجدول: assets/branding/manifest.py)"


def _inject_table_errors(lines, table, outside=(), before=()):
    """أخطاءُ كتلة حقن الهويّة مقابل BRANDING_INJECT (قائمةٌ فارغة = سليمة). أسطرٌ لا ملفّ، فتُختبر ذاتيًّا.

    ‏`lines` أسطرُ الكتلة **داخل** ‎`if [ -d ../.mihrab-branding ]`‎ (بلا سطره)، و`outside` بقيّةُ قالب الحقن.
    سطرُ النسخ يُطابَق **كاملًا** (‏`cp -f ../.mihrab-branding/<اسم> <وجهة>` ولا شيءَ قبله أو بعده)، فلا
    يمرّ سطرٌ معطَّل (‏`: # cp …`، ‏`echo cp …`). ويُتتبَّع التداخلُ (‏for…done، ‏if…fi): متغيّرُ الحلقة
    يُوسَّع في حلقته وحدها، والقاتلُ لا يقع تحت أيّ شرط، والمشروطُ تحت شرطٍ واحدٍ باسمه هو. ولا خروجَ
    مبكّرٌ في الكتلة، ولا سطرَ في القالب يمسّ وجهةً غيرَ سطر نسخها.

    و‎`before`‎ أسطرُ القالب **قبل** الكتلة: لا تُقاس على الوجهات، فالكتلةُ بعدها تكتب كلَّ وجهةٍ بـ‎`cp -f`‎
    (والقالبُ تحت ‎`set -ex`‎ في build.sh المنبع: وجهةٌ مجلّدُها ممحوٌّ تُفشِل البناء لا تُشحن بأصل VSCodium).
    كحلقة الإضافات المدمجة: ‎`rm -rf "extensions/${_mname}"`‎ ثمّ ‎`cp -r`‎. ويبقى عليها ما يخصّ مجلّدَ التجهيز
    نفسَه (ذكرُه، أو أمرٌ هدّامٌ عليه)، فمحوُه قبل الكتلة يُسقطها كلَّها."""
    import re
    errs = []
    cp_re = re.compile(r'^\s*cp -f "?\.\./\.mihrab-branding/([^"\s]+)"?\s+"?([^"\s]+)"?\s*$')
    for_re = re.compile(r"^\s*for (\w+) in ([\w. -]+?);\s*do\s*$")
    if_re = re.compile(r"^\s*if (.+?);\s*then\s*$")
    if_f = re.compile(r'^\[ -f "?\.\./\.mihrab-branding/([^"\s]+)"? \]$')
    # ‏`${_x}` وحده، أو بسابقةٍ ولاحقةٍ حرفيّتين (‏`ft-${_ft}.ico`): الاسمُ القاتلُ = السابقة + القيمة + اللاحقة.
    fatal_re = re.compile(r'^\s*\[ -f "\.\./\.mihrab-branding/([\w.-]*)\$\{(\w+)\}([\w.-]*)" \] \|\| '
                          r'\{ echo "[^"]*" >&2; exit 1; \}\s*$')
    stack = []          # [("for", المتغيّر, القيم) | ("if", اسمُ الأصل أو None)]
    got, guards, fatal = set(), {}, set()
    # ‏echo بلا استبدال أمر: ‎`echo "$(rm -rf …)"`‎ أمرٌ مخبوء. ‏${متغيّر} وحده مقبول.
    echo_re = re.compile(r'''^\s*echo (?:"(?:[^"$`\\]|\$\{\w+\})*"|'[^']*')\s*$''')
    # **قائمةٌ بيضاء**: كلُّ سطرٍ في الكتلة واحدٌ من أشكالٍ معروفة، وما عداها خطأ. فلا يُحصى ما قد
    # يتخطّى النسخ (‏`cond && {`، دالّةٌ لا تُستدعى، heredoc، ‏break/continue، alias، case، else…).
    for ln in lines:
        # تنسيقٌ بريء: تعليقٌ ذيليّ على سطر cp (خارج الاقتباس) و‎`fi;`‎/‎`done;`‎. ولا يُجرَّد إلّا من سطرٍ
        # يبدأ بـcp: ‎`: # cp …`‎ سطرٌ معطَّل لا تعليقٌ ذيليّ.
        if ln.lstrip().startswith("cp "):
            ln = re.sub(r"""\s+#[^"'`]*$""", "", ln)
        t = ln.strip()
        if t in ("fi;", "done;"):
            t = t[:-1]
            ln = t
        if not t:
            continue
        m = for_re.match(ln)
        if m:
            if not m.group(2).split():
                errs.append(f"حلقةٌ بلا قيم لا تدور (ما تحتها لا يُنفَّذ): {t}")
            stack.append(("for", m.group(1), m.group(2).split()))
            continue
        m = if_re.match(ln)
        if m:
            g = if_f.match(m.group(1).strip())
            if not g:
                errs.append(f"شرطٌ غيرُ ‎`[ -f ../.mihrab-branding/<أصل> ]`‎ في كتلة الهويّة: {t}")
            stack.append(("if", g.group(1) if g else None))
            continue
        if t in ("done", "fi"):
            if stack and stack[-1][0] == ("for" if t == "done" else "if"):
                stack.pop()
            else:
                errs.append(f"«{t}» بلا ما يغلقه (تداخلٌ مكسور في الكتلة)")
            continue
        m = fatal_re.match(ln)
        if m:
            loop = next((f for f in reversed(stack) if f[0] == "for" and f[1] == m.group(2)), None)
            if loop is None:
                errs.append(f"فحصٌ قاتل بـ${m.group(2)} خارج حلقته: {t}")
            elif any(f[0] == "if" for f in stack):
                errs.append(f"قائمةُ ${m.group(2)} القاتلة تحت شرط — قد لا تُفحص: {t}")
            else:
                fatal.update(m.group(1) + v + m.group(3) for v in loop[2])
            continue
        m = cp_re.match(ln)
        if m:
            loops = {f[1]: f[2] for f in stack if f[0] == "for"}
            try:
                pairs = _sh_expand(loops, m.group(1), m.group(2))
            except AssertionError:
                errs.append(f"سطرُ نسخٍ بمتغيّرٍ خارج حلقته: {t}")
                continue
            ifs = [f[1] for f in stack if f[0] == "if"]
            for name, dest in pairs:
                got.add((name, dest))
                guards[(name, dest)] = ifs
            continue
        if echo_re.match(ln):
            continue
        if re.match(r'\[ -f "?\.\./\.mihrab-branding/[^$"\s]+"? \] \|\|', t):
            errs.append(f"فحصٌ قاتلٌ باسمٍ حرفيّ خارج قوائم ‎`for _…asset`‎ القاتلة (‏_masset/_sasset/_wasset) — انقل الاسمَ إلى إحداها: {t}")
        elif re.search(r"\b(exit|return)\b", t):
            errs.append(f"خروجٌ في كتلة الهويّة يتخطّى ما بعده: {t}")
        elif re.search(r"\[ -f[^\n]*\.mihrab-branding/\$\{?\w+", t):
            errs.append(f"قائمةٌ تفحص ولا تُفشِل البناء (‏`exit 1` غائب؟): {t}")
        elif re.search(r"\bcp\b[^\n]*\.mihrab-branding/", t):
            errs.append(f"سطرُ نسخٍ بشكلٍ غير معروف (معطَّل أو مركَّب؟) — المطلوب ‎`cp -f ../.mihrab-branding/<اسم> "
                        f"<وجهة>`‎ وحده على سطره: {t}")
        else:
            errs.append(f"سطرٌ خارج الأشكال المعروفة في كتلة الهويّة (for · if [ -f ] · cp · فحصٌ قاتل · "
                        f"echo \"…\") — ما ليس نسخَ أصلٍ (‏mkdir وغيرُه) مكانُه خارجَ الكتلة: {t}{_INJECT_WHERE}")
    if stack:
        errs.append(f"كتلةٌ لم تُغلق: {[f[0] for f in stack]}")
    want = {(n, d) for n, d, _f in table}
    if got != want:
        errs.append(_diff_msg("الحقنُ ≠ BRANDING_INJECT", [
            ("في BRANDING_INJECT ولا سطرَ cp له في الحقن", want - got),
            ("سطرُ cp في الحقن بلا صفٍّ في BRANDING_INJECT", got - want)]))
    want_fatal = {n for n, _d, f in table if f}
    if fatal != want_fatal:
        errs.append(_diff_msg("القوائمُ القاتلة (‏for _masset/_sasset/_wasset) ≠ صفوفُ BRANDING_INJECT القاتلة", [
            ("قاتلٌ في الجدول وغائبٌ عن قائمةٍ قاتلة", want_fatal - fatal),
            ("في قائمةٍ قاتلة وليس قاتلًا في الجدول", fatal - want_fatal)]))
    for n, d, f in table:
        if (n, d) not in guards:
            continue
        ifs = guards[(n, d)]
        if f and ifs:
            errs.append(f"{n} ← {d}: قاتلٌ في الجدول ونسخُه تحت شرط ({ifs}) — انقله خارج الشرط، أو اجعل "
                        f"الصفَّ غيرَ قاتل{_INJECT_WHERE}")
        if not f and ifs != [n]:
            errs.append(f"{n} ← {d}: شروطُه {ifs} لا شرطٌ واحدٌ باسمه (خطأٌ في الشرط يتخطّاه بصمت) — اجعله "
                        f"تحت ‎`if [ -f ../.mihrab-branding/{n} ]; then`‎ وحده{_INJECT_WHERE}")
    # ولا سطرَ آخر في القالب يمسّ وجهةً محقونة (‏rm، أو نسخٌ من مصدرٍ آخر فوقها، أو checkout).
    # ولا أمرٌ هدّامٌ على مجلّد وجهة (‏`git checkout -- resources/win32` يعيد أصولَ VSCodium كلَّها).
    dests = {d for _n, d, _f in table}
    # كلُّ مجلّدٍ أمٍّ لوجهة (‏resources، src/vs، …) والجذرُ نفسُه: ‎`cp -rp ../src/stable/* .`‎ يعيد كلَّ شيء.
    ancestors = {"."}
    for d in dests:
        parts = d.split("/")[:-1]
        ancestors.update("/".join(parts[:i]) for i in range(1, len(parts) + 1))
    import fnmatch
    wreck = re.compile(r"\b(rm|mv|ln|cp|install|rsync|tar|unzip|find|cd|pushd|git\s+(checkout|restore|reset|stash|clean))\b"
                       r"|\bsed\s+-i\b")

    VAR = "\x00"

    def toks_of(t):
        # رموزُ المسار مطبَّعة: بلا اقتباس ولا ‎;()‎، و‎{a,b}‎ موسَّعة، و‎${…}‎ علامةُ متغيّر (‏VAR) تصير
        # نمطًا (‏*) في مسارٍ فيه / وحده — فلا يُخلَط ‎`"${x}"`‎ بـ‎`*`‎ حرفيّةٍ.
        out = set()
        for x in re.split(r"[\s;()|&<>]+", t):
            x = re.sub(r"\$\{?\w+\}?", VAR, x.replace('"', "").replace("'", ""))
            if not x or x.startswith("-"):
                continue
            m = re.search(r"\{([^{}]*,[^{}]*)\}", x)
            alts = [x[:m.start()] + p + x[m.end():] for p in m.group(1).split(",")] if m else [x]
            for y in alts:
                y = re.sub(r"^\./", "", y).rstrip("/") or "."
                out.add(y)
        return out

    def stage_tok(tok):
        last = tok.rsplit("/", 1)[-1]
        return last.startswith(".m") and fnmatch.fnmatchcase(".mihrab-branding", last.replace(VAR, "*"))

    def touches(tok):
        if stage_tok(tok):
            return True  # ‏`../.mihrab-*` أو ‎`../.mihrab-${x}`‎: قد يكون مجلّدَ التجهيز فيُرفض احتياطًا  # ‏`rm -rf ../.mihrab-*`: مجلّدُ التجهيز يُمحى فيكذب شرطُ ‎-d‎ ويُتخطّى الحقنُ كلُّه
        if tok in ancestors:
            return True
        if "/" not in tok:
            # نمطٌ حرفيّ بلا مسار (‏`rm -rf *`، ‏`re*`، ‏`resource?`) يُقارَن بالمقطع الأوّل من كلّ مجلّدٍ أمّ؛
            # واسمٌ بلا مسار فيه متغيّر، أو بلا نمط، لا يُحكم عليه (قيمتُه لا تُعرف ساكنًا).
            if VAR in tok or not re.search(r"[*?\[]", tok):
                return False
            return any(fnmatch.fnmatchcase(a_.split("/")[0], tok) for a_ in ancestors if a_ != ".")
        tok = tok.replace(VAR, "*")
        return any(fnmatch.fnmatchcase(d, tok) for d in dests) or \
            any(fnmatch.fnmatchcase(a_, tok) for a_ in ancestors)
    pre = set(range(len(lines) + len(outside), len(lines) + len(outside) + len(before)))
    for k, (ln, inside) in enumerate([(x, True) for x in lines] + [(x, False) for x in outside]
                                     + [(x, False) for x in before]):
        t = ln.strip()
        if not t:
            continue
        if _STAGE_DIR_FATAL.match(ln):
            continue  # السطرُ القاتل على مجلّد التجهيز: شكلُه محروسٌ حرفيًّا، ونصُّ رسالته ليس أوامر
        if not inside and ".mihrab-branding" in t:
            errs.append(f"سطرٌ خارج كتلة الهويّة يذكر مجلّدَها — نسخُ أصول الهويّة مكانُه داخل كتلة ‎`-d`‎ "
                        f"(فيطابقها BRANDING_INJECT ويجري عليها القاتلُ والشرط)؛ وإن لم يكن نسخًا فأزِل ذكرَ المجلّد، "
                        f"وأيقونةُ مضيف الويب مكانُها `ICONS` في build/patch_web_host.py: {t}")
            continue
        if inside and (cp_re.match(ln) or ".mihrab-branding/" in t):
            continue  # سطرُ نسخٍ من مجلّد الهويّة داخل الكتلة: قاعدتُه في الحلقة أعلاه (لا يُوصف مرّتين)
        if k not in pre and any(d in t for d in dests):
            errs.append(f"سطرٌ يمسّ وجهةً محقونة غيرَ سطر نسخها: {t}")
            continue
        if not wreck.search(t):
            continue
        hit = sorted(x for x in toks_of(t) if touches(x) and (k not in pre or stage_tok(x)))
        if hit:
            errs.append(f"أمرٌ هدّامٌ على مجلّدٍ فيه وجهاتٌ محقونة ({hit}): {t}")
    return [e if "(الكتلة:" in e or "(الجدول:" in e else e + _INJECT_WHERE for e in errs]


def _branding_consistency_errors(stage, inject, assets, svg, sessions, lm_src):
    """اتّساقُ جداول المانيفست (قائمةٌ فارغة = سليمة). جداولُ لا M، فتُختبر ذاتيًّا بجداول فاسدة:
    أسماءُ التجهيز = أسماءُ الحقن، وكلُّ مصدرٍ معلَنٍ مجهَّز، وجداولُ الوجهات مشتقّةٌ من الحقن."""
    errs = []
    src_of = {}
    names = [n for _s, n in stage]
    dup = sorted({n for n in names if names.count(n) > 1})
    if dup:
        errs.append(f"اسمُ تجهيزٍ مكرَّرٌ في BRANDING_STAGE (مصدرٌ يكتب فوق آخر): {dup}")
    for src, name in stage:
        src_of.setdefault(name, src)
    sn, inn = set(src_of), {n for n, _d, _f in inject}
    if sn != inn:
        errs.append(_diff_msg("أسماءُ BRANDING_STAGE ≠ أسماءُ BRANDING_INJECT", [
            ("يُجهَّز ولا يُحقَن", sn - inn), ("يُحقَن ولا يُجهَّز (ممّ يُجهَّز؟)", inn - sn)], _TABLES_WHERE))
    staged = {s for s, _n in stage}
    declared = {s for s, _d in list(assets) + list(svg) + list(sessions)} | set(lm_src.values())
    if declared - staged:
        errs.append(f"مصادرُ معلَنةٌ لا يجهّزها build.sh (غائبةٌ عن BRANDING_STAGE): {sorted(declared - staged)}")
    win = {(src_of[n], d[len("resources/win32/"):]) for n, d, _f in inject
           if d.startswith("resources/win32/") and n in src_of}
    have = set(assets)
    if have != win:
        errs.append(_diff_msg("BRANDING_ASSETS + BRANDING_WIN32_TREE ≠ ما يحقنه الحقنُ في resources/win32", [
            ("يُحقَن ولا صفَّ له في BRANDING_ASSETS أو BRANDING_WIN32_TREE (فلا يقيسه L2)", win - have),
            ("في أحد الجدولين ولا يُحقَن", have - win)], _TABLES_WHERE))
    srcs = {(src_of[n], d) for n, d, _f in inject if d.startswith("src/") and n in src_of}
    have = set(svg) | set(sessions)
    if have != srcs:
        errs.append(_diff_msg("BRANDING_SVG_ASSETS + BRANDING_SESSIONS_ASSETS ≠ ما يحقنه الحقنُ في src/", [
            ("يُحقَن ولا صفَّ له في أحد الجدولين", srcs - have), ("في أحد الجدولين ولا يُحقَن", have - srcs)],
            _TABLES_WHERE))
    if set(svg) & set(sessions):
        errs.append(f"صفٌّ في جدولَي SVG وsessions معًا: {sorted(set(svg) & set(sessions))}")
    for name, want in sorted(lm_src.items()):  # ‏{code.png: BRANDING_LINUX_SOURCE، code.icns: BRANDING_MAC_SOURCE}
        if src_of.get(name) != want:
            errs.append(f"{name} يُجهَّز من {src_of.get(name)} لا من مصدره المعلَن ({want})")
    return errs


def _linux_tree_errors(stage, inject, tree):
    """وجهاتُ الحقن في resources/linux/rpm = BRANDING_LINUX_TREE (يقيسها L2 في الشجرة). جداولُ لا M."""
    src_of = {}
    for s_, n in stage:
        src_of.setdefault(n, s_)
    got = {(src_of.get(n), d[len("resources/linux/"):]) for n, d, _f in inject if d.startswith("resources/linux/rpm/")}
    if got != set(tree):
        return [_diff_msg("BRANDING_LINUX_TREE ≠ ما يحقنه الحقنُ في resources/linux/rpm", [
            ("يُحقَن ولا صفَّ له في BRANDING_LINUX_TREE (فلا يقيسه L2)", got - set(tree)),
            ("في BRANDING_LINUX_TREE ولا يُحقَن", set(tree) - got)], _TABLES_WHERE)]
    return []


# وجهاتُ الحقن ومَن يقيسها: كلُّ بادئةٍ لها جدولٌ يقيسه L2 (أو مصدرٌ معلَنٌ لأيقونتَي لينكس/macOS).
_INJECT_DEST_TABLES = (("resources/win32/", "BRANDING_ASSETS أو BRANDING_WIN32_TREE"), ("src/", "BRANDING_SVG_ASSETS أو BRANDING_SESSIONS_ASSETS"),
                       ("resources/linux/rpm/", "BRANDING_LINUX_TREE"), ("extensions/", "BRANDING_AUTH_ASSETS"),
                       ("resources/darwin/", "BRANDING_MAC_FILETYPES"))


_INJECT_DEST_LM = ("resources/linux/code.png", "resources/darwin/code.icns")


def _auth_tree_errors(stage, inject, auth):
    """وجهاتُ الحقن في extensions/ = BRANDING_AUTH_ASSETS (يقيسها L2 بايتيًّا في الحزمة)، ولا وجهةَ حقنٍ
    خارج بادئةٍ لها جدول (وجهةٌ جديدةٌ بلا جدولٍ لا يقيسها L2 فتنحدر بصمت). جداولُ لا M."""
    src_of = {}
    for s_, n in stage:
        src_of.setdefault(n, s_)
    errs = []
    got = {(src_of.get(n), d) for n, d, _f in inject if d.startswith("extensions/")}
    if got != set(auth):
        errs.append(_diff_msg("BRANDING_AUTH_ASSETS ≠ ما يحقنه الحقنُ في extensions/", [
            ("يُحقَن ولا صفَّ له في BRANDING_AUTH_ASSETS (فلا يقيسه L2)", got - set(auth)),
            ("في BRANDING_AUTH_ASSETS ولا يُحقَن", set(auth) - got)], _TABLES_WHERE))
    stray = sorted(d for _n, d, _f in inject
                   if d not in _INJECT_DEST_LM and not any(d.startswith(p) for p, _t in _INJECT_DEST_TABLES))
    if stray:
        errs.append(f"وجهاتُ حقنٍ بلا جدولٍ يقيسها L2: {stray} — البادئاتُ المعروفة: "
                    + " · ".join(f"{p} ← {t}" for p, t in _INJECT_DEST_TABLES) + _TABLES_WHERE)
    return errs


def _mac_tree_errors(stage, inject, mac):
    """وجهاتُ الحقن في resources/darwin/ (سوى code.icns، أيقونةِ التطبيق) = BRANDING_MAC_FILETYPES: (مصدرُ PNG،
    اسمٌ هناك) — يقيسها L2 في حزمة macOS بايتيًّا. جداولُ لا M، فتُختبر ذاتيًّا."""
    src_of = {}
    for s_, n in stage:
        src_of.setdefault(n, s_)
    p = "resources/darwin/"
    got = {(src_of.get(n), d[len(p):]) for n, d, _f in inject
           if d.startswith(p) and d not in _INJECT_DEST_LM}
    if got == set(mac):
        return []
    return [_diff_msg("BRANDING_MAC_FILETYPES ≠ ما يحقنه الحقنُ في resources/darwin/", [
        ("يُحقَن ولا صفَّ له في BRANDING_MAC_FILETYPES (فلا يقيسه L2)", got - set(mac)),
        ("في BRANDING_MAC_FILETYPES ولا يُحقَن", set(mac) - got)], _TABLES_WHERE)]


def _win32_partition_errors(assets, tree):
    """صفٌّ في الجدولين معًا لا يُعرف أيُقاس في التطبيق أم في الشجرة. جداولُ لا M، فتُختبر ذاتيًّا."""
    both = sorted(set(assets) & set(tree))
    return [f"صفٌّ في BRANDING_ASSETS وBRANDING_WIN32_TREE معًا (يُشحن في التطبيق أم يبقى في الشجرة؟): {both}"] if both else []


def _branding_tables_args():
    # وجهاتُ resources/win32 جدولان: ما يُشحن داخل التطبيق (‏BRANDING_ASSETS، يقيسه L2 في app/resources/win32)
    # وما يبقى في الشجرة (‏BRANDING_WIN32_TREE: صورُ المُثبِّت والبلاطة). مجموعُهما = ما يحقنه الحقن هناك.
    return (B.BRANDING_STAGE, B.BRANDING_INJECT, list(B.BRANDING_ASSETS) + list(B.BRANDING_WIN32_TREE),
            B.BRANDING_SVG_ASSETS, B.BRANDING_SESSIONS_ASSETS,
            {"code.png": B.BRANDING_LINUX_SOURCE, "code.icns": B.BRANDING_MAC_SOURCE})


@check("كتلةُ حقن الهويّة = BRANDING_INJECT سطرًا سطرًا (الاسم · الوجهة · القاتل · الشرط)، وجداولُ الوجهات مشتقّةٌ منه",
       subject="build/patch_bundle_extensions.py", reads=["assets/branding/manifest.py"])
def _branding_inject_table():
    body = _read(os.path.join(BUILD, "patch_bundle_extensions.py"))
    lines, outside, before = _inject_parts(body, split=True)
    errs = _inject_table_errors(lines, B.BRANDING_INJECT, outside, before)
    # والقالبُ الذي يكتبه المرقِّع هو المقروءُ هنا: تعديلُه في بايثون بعد تعريفه (‏replace…) لا يُرى في المصدر.
    import importlib.util
    spec = importlib.util.spec_from_file_location("_mihrab_pbe", os.path.join(BUILD, "patch_bundle_extensions.py"))
    PB = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(PB)
    errs += _inject_module_errors(PB._INJECT_TEMPLATE, PB.INJECT, PB.VERSION_MARK, body)
    errs += _branding_consistency_errors(*_branding_tables_args())
    errs += _win32_partition_errors(B.BRANDING_ASSETS, B.BRANDING_WIN32_TREE)
    errs += _linux_tree_errors(B.BRANDING_STAGE, B.BRANDING_INJECT, B.BRANDING_LINUX_TREE)
    errs += _auth_tree_errors(B.BRANDING_STAGE, B.BRANDING_INJECT, B.BRANDING_AUTH_ASSETS)
    errs += _mac_tree_errors(B.BRANDING_STAGE, B.BRANDING_INJECT, B.BRANDING_MAC_FILETYPES)
    assert not errs, " · ".join(errs)


def _run_bash_snippet(text):
    """يشغّل مقطعًا في مجلّدٍ مؤقّت فيه ‎../.mihrab-branding‎ (فلا يفشل القاتلُ إلّا إن تغيّر المجلّد). ⇒ رمزُ الخروج."""
    import subprocess
    import tempfile
    import shutil
    tmp = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(tmp, ".mihrab-branding"))
        os.makedirs(os.path.join(tmp, "vscode"))
        sp = os.path.join(tmp, "s.sh")
        with open(sp, "w", encoding="utf-8", newline="\n") as f:
            f.write('cd "$(dirname "$0")/vscode" || exit 97\n' + text + "\nexit 0\n")
        return subprocess.run([_bash(), sp.replace("\\", "/")], capture_output=True, timeout=60).returncode
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _branding_behavior_run(body, build_sh, drop=None):
    """يشغّل كتلةَ التجهيز من build.sh ثمّ كتلةَ الهويّة من الحقن في bash، على شجرة vscode وهميّة وجهاتُها
    كلُّها «أصلُ المنبع»، و‎ROOT‎ نسخةٌ مؤقّتة. ⇒ (رمزُ الخروج، {الوجهة: بايتاتها}، ذيلُ المخرَج، أسماءُ
    ما جُهِّز). ‏drop: اسمٌ يُحذف من مجلّد التجهيز قبل الحقن (لقياس القاتل)."""
    import subprocess
    import tempfile
    import shutil
    bash = _bash()
    assert bash, ("لا bash لتشغيل التجهيز والحقن — ثبّت Git for Windows (أو ضع bash.exe الخاصّ به في PATH)؛ "
                  "bash الخاصّ بـWSL في System32 مستبعَدٌ عمدًا: لا يفهم مسارات C:/")
    _inner, _outside, prefix = _inject_parts(body, with_prefix=True)
    stage_lines = _sh_block(build_sh, _STAGE_START, _STAGE_END, _STAGE_SRC, _STAGE_FIX)  # يرفع برسالةٍ إن غابت علامة
    serr = _stage_errors(stage_lines)[0]
    assert not serr, "التجهيزُ معطوبٌ شكلًا — لا يُنفَّذ (فيه `rm -rf \"$BRAND_STAGE\"`): " + serr[0]
    a = build_sh.index(_STAGE_START)
    stage = build_sh[a:build_sh.index(_STAGE_END, a)]
    tmp = tempfile.mkdtemp()

    def fwd(p):
        return p.replace("\\", "/")
    try:
        # ‏ROOT نسخةٌ مؤقّتة من الأصول والمولِّد: حتى لو أخطأ سطرٌ فمسح ما حوله، لا يمسّ الشجرةَ الحقيقيّة.
        root = os.path.join(tmp, "root")
        shutil.copytree(os.path.join(ROOT, "assets", "branding"), os.path.join(root, "assets", "branding"),
                        ignore=shutil.ignore_patterns("__pycache__"))
        vs = os.path.join(tmp, "up", "vscode")
        for _n, d, _f in B.BRANDING_INJECT:
            p = os.path.join(vs, *d.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "wb") as f:
                f.write(b"UPSTREAM-VSCODIUM")
        # ما جُهِّز يُسجَّل قبل الحقن (ويُسجَّل قبل حذف drop) ليُعرف أين الخلل.
        script = "\n".join([
            f"ROOT='{fwd(root)}'", f"UP='{fwd(os.path.join(tmp, 'up'))}'", f"PY_BIN='{fwd(sys.executable)}'",
            stage, 'ls -1 "$UP/.mihrab-branding" > "$UP/.staged" 2>/dev/null',
            f'rm -f "$UP/.mihrab-branding/{drop}"' if drop else "",
            'cd "$UP/vscode" || exit 97', prefix, "exit 0", ""])
        sp = os.path.join(tmp, "run.sh")
        with open(sp, "w", encoding="utf-8", newline="\n") as f:
            f.write(script)
        r = subprocess.run([bash, fwd(sp)], capture_output=True, timeout=300)
        got = {}
        for _n, d, _f in B.BRANDING_INJECT:
            p = os.path.join(vs, *d.split("/"))
            got[d] = open(p, "rb").read() if os.path.isfile(p) else None
        lst = os.path.join(tmp, "up", ".staged")
        staged = set(open(lst, encoding="utf-8").read().split()) if os.path.isfile(lst) else set()
        tail = (r.stdout + r.stderr).decode("utf-8", "replace").strip().splitlines()[-3:]
        return r.returncode, got, " | ".join(tail), staged
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _branding_expected():
    """{اسمُ التجهيز: البايتاتُ المتوقَّعة}: نسخةُ المصدر (و‎.icns‎ أصولٌ ملتزَمةٌ يرسمها gen_ico.py). المصدرُ
    الغائب يُتخطّى هنا: يُبلغ عنه حارسُ التجهيز («غير موجود — شغّل gen_ico.py») لا خطأُ ملفٍّ خام."""
    out = {}
    for src, name in B.BRANDING_STAGE:
        p = os.path.join(ROOT, *src.split("/"))
        if name in out or not os.path.isfile(p):
            continue
        with open(p, "rb") as f:
            out[name] = f.read()
    return out


def _branding_behavior_errors(body=None, build_sh=None, fatal_check=True):
    """التجهيزُ والحقنُ **يعملان**: كلُّ وجهةٍ في BRANDING_INJECT تحمل بايتاتِ مصدرها بعد التشغيل، وغيابُ
    أصلٍ قاتلٍ يُفشِل الحقن. حكمٌ على الأثر لا على شكل الأسطر: لفٌّ أو تعطيلٌ أو محوٌ بأيّ صيغة يُرى هنا.
    والرسالةُ تقول أين الخلل: ما لم يُجهَّز (‏build.sh) غيرُ ما جُهِّز ولم يُحقَن (الحقن)."""
    body = _read(os.path.join(BUILD, "patch_bundle_extensions.py")) if body is None else body
    build_sh = _read(os.path.join(BUILD, "build.sh")) if build_sh is None else build_sh
    try:
        rc, got, tail, staged = _branding_behavior_run(body, build_sh)
    except (AssertionError, ValueError) as e:
        # لا يُعاد نصُّ الخطأ كاملًا: حارسُه الساكن يقوله مرّةً واحدة.
        stage_side = str(e).startswith("التجهيزُ معطوبٌ") or "build.sh" in str(e)
        which, home = (("build.sh يجهّز كلَّ أصلٍ معلَن", "build.build_sh") if stage_side
                       else ("كتلةُ حقن الهويّة", "build.patch_bundle_extensions"))
        return [f"متخطًّى: أصلِح أوّلًا ما يقوله حارسُ «{which}…» (‏--module {home})"]
    names = sorted({n for n, _d, _f in B.BRANDING_INJECT})
    unstaged = [n for n in names if n not in staged]
    if unstaged:
        # التجهيزُ هو الخلل: مجلّدٌ غائب يتخطّى كتلةَ الحقن كلَّها، فتعدادُ الوجهات ضجيجٌ يدلّ على الملفّ الخطأ.
        return [f"بعد التجهيز لم يُجهَّز {unstaged} في ../.mihrab-branding — الحقنُ لم يُقَس (المخرَج: {tail})"
                f"{_STAGE_WHERE}"]
    want = _branding_expected()
    bad = []
    for n, d, _f in B.BRANDING_INJECT:
        if n in want and got.get(d) != want[n]:
            state = "لم يُمسّ (أصلُ المنبع)" if got.get(d) == b"UPSTREAM-VSCODIUM" else \
                "غائب" if got.get(d) is None else "بمحتوًى آخر"
            bad.append(f"{d} {state} لا {n}")
    if bad and len(bad) == len(B.BRANDING_INJECT):
        return [f"جُهِّز كلُّ شيءٍ ولم تصل أيُّ وجهة — كتلةُ الهويّة لم تُنفَّذ (المخرَج: {tail}){_INJECT_WHERE}"]
    errs = []
    if bad:
        errs.append("جُهِّز ولم يُحقَن كما ينبغي: " + " · ".join(bad) + _INJECT_WHERE)
    elif rc != 0:
        errs.append(f"التجهيزُ ثمّ الحقنُ خرجا بـ{rc} على شجرةٍ وهميّة سليمة: {tail}{_INJECT_WHERE}")
    fatal = next((n for n, _d, f in B.BRANDING_INJECT if f), None)
    if fatal and fatal_check and not errs:
        rc2, _g, tail2, _s = _branding_behavior_run(body, build_sh, drop=fatal)
        if rc2 == 0:
            errs.append(f"غيابُ {fatal} (قاتلٌ في BRANDING_INJECT) لا يُفشِل الحقن — يُشحن مكانَه أصلُ VSCodium{_INJECT_WHERE}")
        elif fatal not in tail2:
            errs.append(f"غيابُ {fatal} أفشل الحقنَ لسببٍ آخر لا لفحصه القاتل: {tail2}{_INJECT_WHERE}")
    return errs


@check("التجهيزُ والحقنُ يعملان في bash: كلُّ وجهةٍ تحمل بايتاتِ مصدرها، وغيابُ القاتل يُفشِل (فحصٌ سلوكيّ)",
       subject="build/patch_bundle_extensions.py",
       reads=["build/build.sh", "assets/branding/manifest.py"] + sorted({s for s, _n in B.BRANDING_STAGE}))
def _branding_behavior():
    errs = _branding_behavior_errors()
    assert not errs, " · ".join(errs)


# ‏وجزءُ التجهيز في مرآة build.sh، وأجزاءُ الصور وci والبلاطة والاكتمال في مرايا `lint_checks/assets/branding/` [TST-04].
@check("مساعداتُ L0 لحقن الهويّة تعضّ على بياناتٍ فاسدة (اختبارٌ ذاتيّ)",
       subject="build/patch_bundle_extensions.py", reads=["build/build.sh", "assets/branding/manifest.py"])
def _branding_helpers_selftest():
    import re

    # حقنُ الهويّة: الأصلُ سليم، وكلُّ طفرةٍ في الكتلة تُحمِّر.
    body = _read(os.path.join(BUILD, "patch_bundle_extensions.py"))
    # الكتلةُ الحاليّة معطوبة ⇒ يُحمِّر «كتلةُ حقن الهويّة» بسببها؛ لا يُختبر المساعدُ عليها هنا (ولا يُكرَّر خطؤها).
    try:
        inj, outside, before = _inject_parts(body, split=True)
        inj_ok = not _inject_table_errors(inj, B.BRANDING_INJECT, outside, before)
    except AssertionError:
        inj, outside, before, inj_ok = [""], [], [], False

    def idx(target):
        k = next((i for i, ln in enumerate(inj) if target in ln), None)
        assert k is not None, f"لا سطرَ يحوي «{target}» في كتلة الحقن (تغيّر شكلُها؟)"
        return k

    def around(target, before, after):
        # يلفّ أوّلَ سطرٍ يحوي target بسطرين (أو يُدرج سطرًا قبله إن كان after فارغًا).
        i = idx(target)
        return inj[:i] + [before, inj[i]] + ([after] if after else []) + inj[i + 1:]

    def wrap(target, pre, post):
        i = idx(target)
        return inj[:i] + pre + [inj[i]] + post + inj[i + 1:]

    def first_for(fatal_loop):
        # أوّلُ حلقةٍ قاتلة (يليها فحصُ ‎[ -f … ] ||‎) أو أوّلُ حلقةِ نسخ (يليها cp).
        for k, ln in enumerate(inj):
            if re.match(r"\s*for \w+ in [^;]+;\s*do\s*$", ln):
                nxt = next((x for x in inj[k + 1:] if x.strip()), "")
                if ("[ -f" in nxt) == fatal_loop and (fatal_loop or nxt.strip().startswith("cp -f")):
                    return k
        raise AssertionError("لا حلقةَ " + ("قاتلة" if fatal_loop else "نسخ") + " في كتلة الحقن")

    def loop_end(k):
        j = next((i for i in range(k + 1, len(inj)) if inj[i].strip() == "done"), None)
        assert j is not None, "حلقةٌ بلا done في كتلة الحقن"
        return j

    def drop_loop_value():
        k = first_for(False)
        out = list(inj)
        out[k] = re.sub(r"\s+[\w.-]+(;\s*do\s*)$", r"\1", inj[k])
        assert out != inj, "حذفُ قيمةٍ من حلقة النسخ لم يغيّر شيئًا"
        return out

    def add_fatal():
        k = first_for(True)
        extra = next(n for n, _d, f in B.BRANDING_INJECT if not f)
        out = list(inj)
        out[k] = re.sub(r"(\bin )", r"\g<1>" + extra + " ", inj[k], count=1)
        return out

    def move_after_done(target):
        i = idx(target)
        j = loop_end(i - 1 if i else i)
        return inj[:i] + inj[i + 1:j + 1] + [inj[i]] + inj[j + 1:]

    def swap(old, new):
        out = [ln.replace(old, new, 1) if old in ln else ln for ln in inj]
        assert out != inj, f"طفرةُ الحقن «{old}» لم تغيّر شيئًا (تغيّر شكلُ الكتلة؟)"
        return out

    def drop_fatal():
        # أوّلُ اسمٍ قاتلٍ في الجدول يُحذف من قائمته (من الجدول لا من نصٍّ ثابت: إضافةُ أصلٍ لا تكسرها).
        name = next(n for n, _d, f in B.BRANDING_INJECT if f)
        pat = re.compile(r"(?<![\w.-])" + re.escape(name) + r"(?![\w.-]) ?")
        out = [pat.sub("", ln, 1) if re.match(r"\s*for \w+ in ", ln) and pat.search(ln) else ln for ln in inj]
        assert out != inj, f"الاسمُ القاتل {name} غائبٌ عن قوائم الحقن"
        return out

    def fatal_loop_under_if():
        k = first_for(True)
        j = loop_end(k)
        return inj[:k] + ["    if [ -f ../.mihrab-branding/code.png ]; then"] + inj[k:j + 1] + ["    fi"] + inj[j + 1:]

    def after_fatal_for(line):
        k = first_for(True)
        return inj[:k + 1] + [line] + inj[k + 1:]

    first_cp = next((ln.strip() for ln in inj if ln.strip().startswith("cp -f ../.mihrab-branding/")), "")

    def src_swap():
        # أوّلُ سطر cp لصفٍّ قاتلٍ ثابت (بلا متغيّر) يأخذ مصدرًا قاتلًا آخر — من الجدول لا من نصٍّ ثابت.
        fat = [n for n, _d, f in B.BRANDING_INJECT if f and "$" not in n]
        pat = re.compile(r'^(\s*cp -f "?\.\./\.mihrab-branding/)([^"\s$]+)("?\s+.*)$')
        for k, ln in enumerate(inj):
            m = pat.match(ln)
            if m and m.group(2) in fat:
                other = next(n for n in fat if n != m.group(2))
                return inj[:k] + [m.group(1) + other + m.group(3)] + inj[k + 1:]
        raise AssertionError("لا سطرَ cp ثابتٌ لصفٍّ قاتل في كتلة الحقن")
    NOFORM = "خارج الأشكال المعروفة"
    # (الأسطرُ المعطوبة، ونصٌّ يجب أن يرد في خطئها): «أيُّ خطأ» لا يكفي — حالةٌ متداخلة تحجب إضعافَ فرعٍ آخر.
    ibad = {} if not inj_ok else {
        "مصدرٌ آخر لوجهةٍ قاتلة": (src_swap(), "الحقنُ ≠ BRANDING_INJECT"),
        "سطرٌ معطَّل": (swap(first_cp, ": # " + first_cp), "سطرُ نسخٍ بشكلٍ غير معروف"),
        "echo": (swap(first_cp, "echo " + first_cp), "سطرُ نسخٍ بشكلٍ غير معروف"),
        "وجهةٌ أخرى": (swap("resources/darwin/code.icns", "resources/darwin/codeX.icns"), "الحقنُ ≠ BRANDING_INJECT"),
        "شرطٌ باسمٍ آخر": (swap("if [ -f ../.mihrab-branding/code.png ]", "if [ -f ../.mihrab-branding/code2.png ]"),
                           "خطأٌ في الشرط"),
        "قاتلٌ بلا exit": (swap("exit 1; }", "true; }"), "تفحص ولا تُفشِل البناء"),
        "اسمٌ ساقط من القائمة القاتلة": (drop_fatal(), "قاتلٌ في الجدول وغائبٌ عن قائمةٍ قاتلة"),
        "حلقةٌ ناقصة": (drop_loop_value(), "في BRANDING_INJECT ولا سطرَ cp له"),
        "نسخٌ خارج حلقته": (move_after_done("letterpress-${_lp}.svg"), "بمتغيّرٍ خارج حلقته"),
        "قاتلٌ تحت if false": (around(first_cp, "    if false; then", "    fi"), "ونسخُه تحت شرط"),
        "شرطٌ مزدوج": (around("if [ -f ../.mihrab-branding/code.png ]", "    if false; then", ""), "شروطُه"),
        "خروجٌ مبكّر": (around(first_cp, "    exit 0", ""), "خروجٌ في كتلة الهويّة"),
        "كتابةٌ فوق وجهة": (inj + ["    rm -f resources/win32/default.ico"], "يمسّ وجهةً محقونة"),
        "cp || true": (swap(first_cp, first_cp + " || true"), "سطرُ نسخٍ بشكلٍ غير معروف"),
        "-d بدل -f": (swap("if [ -f ../.mihrab-branding/code.png ]", "if [ -d ../.mihrab-branding/code.png ]"),
                      "شرطٌ غيرُ"),
        "قاتلٌ تحت شرطِ اسمه": (wrap("cp -f ../.mihrab-branding/code-icon.svg",
                                     ["    if [ -f ../.mihrab-branding/code-icon.svg ]; then"], ["    fi"]),
                                "ونسخُه تحت شرط"),
        "نسخٌ ثانٍ فوق وجهة": (inj + ["    cp -f ../.mihrab-branding/code_70x70.png resources/win32/code.ico"],
                               "سطرُ cp في الحقن بلا صفٍّ"),
        "اسمٌ زائد في قائمةٍ قاتلة": (add_fatal(), "في قائمةٍ قاتلة وليس قاتلًا"),
        "قاتلٌ تحت شرط المنصّة": (wrap(first_cp, ['    if [ "$OS_NAME" = windows ]; then'], ["    fi"]),
                                  "ونسخُه تحت شرط"),
        "قائمةٌ قاتلة تحت شرط": (fatal_loop_under_if(), "القاتلة تحت شرط"),
        "قاتلٌ في case": (wrap(first_cp, ['    case "$OS_NAME" in', "    windows)"], ["    ;;", "    esac"]), NOFORM),
        "قاتلٌ في مجموعةٍ مشروطة": (wrap(first_cp, ["    false && {"], ["    }"]), NOFORM),
        "قاتلٌ تحت ‎[ … ] && {‎": (wrap(first_cp, ['    [ "${OS_NAME:-}" = windows ] && {'], ["    }"]), NOFORM),
        "قاتلٌ في دالّة": (wrap(first_cp, ["    _f() {"], ["    }"]), NOFORM),
        "قاتلٌ في heredoc": (wrap(first_cp, ["    : <<'OFF'"], ["OFF"]), NOFORM),
        "alias cp": ([inj[0], "    alias cp=true"] + inj[1:], NOFORM),
        "continue في الحلقة القاتلة": (after_fatal_for("      continue"), NOFORM),
        "else بعد شرط الاسم": (wrap("if [ -f ../.mihrab-branding/code.png ]", [], ["    else"]), NOFORM),
        "echo فيه استبدالُ أمر": (inj + ['    echo "$(rm -rf resources/win32)"'], NOFORM),
        "echo بعلامة `": (inj + ['    echo "`rm -rf src`"'], NOFORM),
        "حلقةٌ بلا قيم": (wrap(first_cp, ["    for _o in  ; do"], ["    done"]), "حلقةٌ بلا قيم"),
        "fi يغلق حلقة": (inj[:loop_end(first_for(False))] + ["    fi"] + inj[loop_end(first_for(False)) + 1:],
                         "بلا ما يغلقه"),
        "حلقةٌ بلا done": (inj[:loop_end(first_for(False))] + inj[loop_end(first_for(False)) + 1:], "كتلةٌ لم تُغلق"),
        "فحصٌ قاتلٌ في حلقةٍ أخرى": (inj[:first_for(False) + 1]
                                     + ['      [ -f "../.mihrab-branding/${_masset}" ] || { echo "x" >&2; exit 1; }']
                                     + inj[first_for(False) + 1:], "خارج حلقته"),
        "فحصٌ قاتلٌ حرفيّ": (inj + ['    [ -f ../.mihrab-branding/code.ico ] || { echo "x" >&2; exit 1; }'],
                             "خارج قوائم"),
    }
    for label, (lines, want) in (ibad.items() if inj_ok else ()):
        got_errs = _inject_table_errors(lines, B.BRANDING_INJECT, outside)
        assert any(want in e for e in got_errs), \
            f"_inject_table_errors لا يعضّ على «{label}» بخطئه المقصود «{want}» (أعاد: {got_errs[:2]})"
    if inj_ok:
        for extra in ("  cp -f x resources/win32/code.ico", "  git checkout -- resources/win32",
                      "  rm -rf resources/darwin/", "  cp -rf ../vscodium/resources/win32 resources/",
                      "  cp -rp ../src/stable/* .", "  find resources/win32 -name '*.ico' -delete",
                      "  rsync -a ../vscodium/src/ src/", "  cp -f ../vscodium/icons/*.ico resources/win32/",
                      "  cp ../stable/code.ico resources/win32", "  cp -f ../x/code-icon.svg src/vs/workbench/browser/media/",
                      "  rm -f resources/win32/*.ico", "  rm -rf resources/win*", "  rm -rf resources;",
                      '  rm -rf "resources"/win32', "  rm -rf resources/{win32,linux}",
                      "  tar xf x.tgz -C resources", "  unzip -o x.zip -d resources",
                      "  rm -rf resources/win32; true", '  rm -rf "resources/win32"/*', "  tar -C resources/win32 -xf x",
                      "  pushd resources/win32", "  cd resources/win32", "  mv x resources/win32/",
                      "  ln -sf x resources/win32/code.ico", "  git restore resources", "  git reset --hard -- src",
                      "  git stash -- resources", "  sed -i s/a/b/ resources/win32/code.ico", "  rm -rf ./resources/win32",
                      "  cp -f ../.mihrab-branding/code_70x70.png resources/win32/code.ico",
                      "  rm -rf resources/win32 ../.mihrab-branding/x",
                      "  cp -f ../vscodium/code.ico resources/win32/code.ico  # .mihrab-branding/",
                      "  rm -rf *", "  rm -rf re*", "  rm -rf resource?", "  rm -rf ../.mihrab-*",
                      '  rm -rf "../.mihrab-${x}"',
                      "  mv ../.mihrab-b* /tmp/"):
            assert any("يمسّ" in e or "هدّام" in e or "يذكر مجلّدَها" in e
                       for e in _inject_table_errors(inj, B.BRANDING_INJECT, outside + [extra])), \
                f"_inject_table_errors لا يرى سطرًا خارج الكتلة يمسّ وجهةً محقونة: {extra.strip()}"
        # الترتيب: ما **قبل** الكتلة لا يُقاس على الوجهات (تكتبها الكتلةُ بعده)، وما يمسّ مجلّدَ التجهيز
        # يُرفض قبلها وبعدها؛ والسطرُ نفسُه بعد الكتلة يُرفض.
        _reinstall = '  rm -rf "extensions/${_mname}"'
        assert not _inject_table_errors(inj, B.BRANDING_INJECT, outside, list(before) + [_reinstall]), \
            "_inject_table_errors يرفض إعادةَ تثبيت إضافةٍ قبل الكتلة (الكتلةُ تكتب وجهاتِها بعدها)"
        assert any("هدّام" in e for e in _inject_table_errors(inj, B.BRANDING_INJECT, outside + [_reinstall], before)), \
            "_inject_table_errors لا يرى محوَ مجلّد إضافةٍ فيها وجهةٌ محقونة بعد الكتلة"
        for extra in ("  rm -rf ../.mihrab-*", '  rm -rf "../.mihrab-${x}"', "  mv ../.mihrab-b* /tmp/",
                      "  cp -f ../.mihrab-branding/code.ico resources/win32/code.ico"):
            assert any("هدّام" in e or "يذكر مجلّدَها" in e
                       for e in _inject_table_errors(inj, B.BRANDING_INJECT, outside, list(before) + [extra])), \
                           f"_inject_table_errors لا يرى سطرًا قبل الكتلة يمسّ مجلّدَ التجهيز: {extra.strip()}"
        # وجسمُ دالّةٍ معرَّفةٍ قبل الكتلة ويُستدعى بعدها يُقاس كما بعدها، و‎`set +e`‎ في القالب مرفوض.
        _HEAD_LINE = "  if [ -d ../.mihrab-branding ]; then\n"
        _MEXT_LINE = "  for _mext in ../.mihrab-extensions/*/; do\n"
        for _fn in ("  _x() { git checkout -- resources/win32; }\n",
                    "  _x()\n  {\n    git checkout -- resources/win32\n  }\n",
                    "  _x() (\n    git checkout -- resources/win32\n  )\n"):
            _b = body.replace(_MEXT_LINE, _fn + _MEXT_LINE, 1)
            assert _b != body, "مرساةُ حلقة الإضافات المدمجة تغيّرت في الاختبار الذاتيّ — حدِّث _MEXT_LINE"
            _i, _o, _p = _inject_parts(_b, split=True)
            assert any("هدّام" in e for e in _inject_table_errors(_i, B.BRANDING_INJECT, _o, _p)), \
                f"_inject_parts يعدّ جسمَ دالّةٍ «قبل الكتلة»: {_fn.strip().splitlines()[0]}"
        for _off in ("  set +e", "  set +ex", "  set +o errexit", "  true; set +e", "  if true; then set +e; fi",
                     "  { set +e; }", "  set -x +e", "  set +o pipefail +o errexit"):
            _b = body.replace(_HEAD_LINE, _off + "\n" + _HEAD_LINE, 1)
            assert _b != body, "مرساةُ رأس كتلة الهويّة تغيّرت في الاختبار الذاتيّ"
            try:
                _inject_parts(_b, split=True)
                raise AssertionError(f"_inject_parts يقبل ‎`{_off.strip()}`‎ في القالب")
            except AssertionError as e:
                assert "يطفئ" in str(e), f"_inject_parts يقبل ‎`{_off.strip()}`‎ في القالب ({str(e)[:80]})"
        # والكتلةُ كلُّها تحت شرطٍ يلفّها، أو بشرطٍ محرَّف، أو سياقٌ يتغيّر قبلها: _inject_parts يرفضها بخطئه
        # المقصود. الأسطرُ تُدرَج **قبل** السطر القاتل على مجلّد التجهيز: بينه وبين الرأس يُسقطها شرطُ التلاصق
        # أوّلًا فيحجب إضعافَ فحص العمق أو السياق.
        head = "  if [ -d ../.mihrab-branding ]; then"
        tail = "  # محراب: الطبقةُ الثالثة — منفِّذُ"
        assert body.count(tail) == 1, "لا سطرَ واحدًا يلي كتلةَ الهويّة في القالب (تغيّر شكلُها؟)"
        F = next((x + "\n" for x in body.split("\n") if _STAGE_DIR_FATAL.match(x)), None)
        assert F, "لا سطرَ قاتلًا على مجلّد التجهيز في القالب (يقولها حارسُ «كتلةُ حقن الهويّة»)"

        def pre(text):
            return body.replace(F, text + "\n" + F, 1)

        def wrap_all(open_, close):
            return body.replace(F, open_ + "\n" + F, 1).replace(tail, close + "\n" + tail, 1)
        DEPTH, CTX, EXIT = "عمق صفر", "يغيّر سياقَ", "خروجٌ في قالب الحقن"
        for label, bad_body, want in (
                ("كتلةٌ تحت شرطٍ يلفّها", wrap_all('  if [ -n "${MIHRAB_BRAND:-}" ]; then', "  fi"), DEPTH),
                ("كتلةٌ تحت ‎false && {‎", wrap_all("  false && {", "  }"), DEPTH),
                ("كتلةٌ في دالّة", wrap_all("  _mb() {", "  }"), DEPTH),
                ("كتلةٌ في heredoc", wrap_all("  : <<'OFF'", "OFF"), DEPTH),
                ("كتلةٌ في case", wrap_all("  case x in\n  y)", "  ;;\n  esac"), DEPTH),
                ("كتلةٌ في subshell دالّة", wrap_all("  _mb() (", "  )"), DEPTH),
                ("شرطُ الكتلة محرَّف", body.replace(head, "  if [ -d ../.mihrab-brandng ]; then", 1), "حرفيًّا"),
                ("false && قبل الرأس", body.replace(head, "  false && \\\\\n" + head, 1), "ليست في القالب"),
                ("return قبل الكتلة", pre("  return 0 2>/dev/null"), EXIT),
                ("خروجٌ مشروط قبل الكتلة", pre("  [ -d x ] || exit 0"), EXIT),
                ("علمُ تخطٍّ بـreturn", pre('  [ -n "${SKIP_BRAND:-}" ] && return 0'), EXIT),
                ("علمُ تخطٍّ بـtest", pre('  test -n "${SKIP_BRAND:-}" && exit 0'), EXIT),
                ("if على سطرٍ واحد", pre('  if [ -n "${SKIP_BRAND:-}" ]; then exit 0; fi'), EXIT),
                ("دالّةٌ تظلّل cp", pre("  cp() { :; }"), CTX),
                ("alias cp", pre("  shopt -s expand_aliases\n  alias cp=:"), CTX),
                ("alias بعد ;", pre("  true; alias cp=true"), CTX),
                ("function cp بلا أقواس", pre("  function cp { :; }"), CTX),
                ("hash -p", pre("  hash -p /bin/true cp"), CTX),
                ("PATH=", pre('  PATH="$PWD/fake:$PATH"'), CTX),
                ("سطرٌ بين القاتل والرأس", body.replace(head, "  mkdir -p x\n" + head, 1), "يفصل الفحصَ القاتل"),
                ("لا قاتلَ لمجلّد التجهيز", body.replace(F, "", 1), "لا فحصَ قاتلًا")):
            assert bad_body != body, f"طفرةُ «{label}» لم تغيّر شيئًا"
            try:
                _inject_parts(bad_body)
            except (AssertionError, ValueError) as e:
                assert want in str(e), f"_inject_parts يعضّ على «{label}» بغير خطئه المقصود «{want}»: {e}"
                continue
            raise AssertionError(f"_inject_parts لا يعضّ على «{label}»")
        # وتنسيقٌ بريء لا يُحمِّر: سطرٌ فارغ داخل الحلقة القاتلة، واقتباسُ مسارَي cp، ومسافاتٌ بينهما.
        k = first_for(True)
        benign = {
            "سطرٌ فارغ في الحلقة القاتلة": inj[:k + 1] + [""] + inj[k + 1:],
            "مسارا cp مقتبَسان": [re.sub(r"^(\s*cp -f )(\S+) (\S+)$", r'\1"\2" "\3"', ln) if ln.strip() == first_cp else ln
                                  for ln in inj],
            "مسافاتٌ بين مسارَي cp": [ln.replace(" resources/", "    resources/", 1) if ln.strip() == first_cp else ln
                                      for ln in inj],
            "تعليقٌ ذيليّ على cp": [ln + "  # أيقونة التطبيق" if ln.strip() == first_cp else ln for ln in inj],
            "fi; وdone;": [ln.rstrip() + ";" if ln.strip() in ("fi", "done") else ln for ln in inj],
            "echo باقتباسٍ مفرد": inj + ["    echo 'محراب: تمّ'"],
        }
        for label, lines in benign.items():
            assert lines != inj, f"تنسيقُ «{label}» لم يغيّر شيئًا"
            e = _inject_table_errors(lines, B.BRANDING_INJECT, outside)
            assert not e, f"_inject_table_errors يرفض تنسيقًا بريئًا «{label}»: {e[:1]}"

    # الفحصُ السلوكيّ: يعضّ على مصدرٍ آخر لوجهة، وعلى التجهيز المعطَّل (لا يعرف الأشكالَ، يرى الأثر).
    if inj_ok and _bash() and not _branding_behavior_errors(fatal_check=False):
        bsh = _read(os.path.join(BUILD, "build.sh"))
        src_line = next(x for x in inj if x.strip().startswith("cp -f ../.mihrab-branding/"))
        m_ = re.match(r'^(\s*cp -f \.\./\.mihrab-branding/)(\S+)(\s.*)$', src_line)
        fat = [n for n, _d, f in B.BRANDING_INJECT if f and n != m_.group(2) and "$" not in n]
        staged_line = next(x for x in bsh.splitlines() if re.match(r'\[\[ -f "\$BRAND_SRC/[^"$]+" \]\] && cp', x))
        staged_name = re.search(r'"\$BRAND_STAGE/([^"]+)"', staged_line).group(1)
        # وفرعا رمز الخروج والقاتل (‏fatal_check=True): قاتلٌ لا يُفشِل، وخروجٌ برمزٍ آخر بعد آخر نسخ.
        last_cp = [x for x in inj if x.strip().startswith("cp -f ../.mihrab-branding/")][-1]
        beh = (  # (الطفرة، الحقن، build.sh، فحصُ القاتل، الخطأ المقصود)
            ("مصدرٌ آخر في الحقن", body.replace(src_line, m_.group(1) + fat[0] + m_.group(3), 1), bsh, False,
             "بمحتوًى آخر"),
            ("تجهيزٌ لا ينسخ", body, bsh.replace(f'"$BRAND_STAGE/{staged_name}"', '"$BRAND_STAGE/x.png"', 1), False,
             f"لم يُجهَّز ['{staged_name}']"),
            ("قاتلٌ لا يُفشِل", re.sub(r'(\$\{_masset\}" >&2; )exit 1; \}', r"\1true; }", body, count=1), bsh, True,
             "لا يُفشِل الحقن"),
            ("خروجٌ بـ3 بعد آخر نسخ", body.replace(last_cp, last_cp + "\n    exit 3", 1), bsh, True, "خرجا بـ3"),
            ("القاتلُ يُفشِل بلا اسم الأصل", re.sub(r'(أصل هوية مفقود) \.\./\.mihrab-branding/\$\{_masset\}', r"\1",
                                                     body, count=1), bsh, True, "لسببٍ آخر"))
        for label, b_, s_, _fc, _w in beh:
            assert (b_, s_) != (body, bsh), f"طفرةُ السلوك «{label}» لم تغيّر شيئًا"
        # كلُّ طفرةٍ تشغيلٌ (أو اثنان) مستقلٌّ في bash: على التوازي، والحكمُ هنا بترتيبها.
        got = _in_parallel([lambda b_=b_, s_=s_, fc=fc: _branding_behavior_errors(b_, s_, fatal_check=fc)
                            for _l, b_, s_, fc, _w in beh])
        assert len(got) == len(beh), f"{len(got)} نتيجةً لـ{len(beh)} طفرةً سلوكيّة — سقطت طفرةٌ من التوزيع"
        for (label, _b, _s, _fc, want), e in zip(beh, got, strict=True):
            assert any(want in x for x in e), \
                f"_branding_behavior_errors لا يعضّ على «{label}» بخطئه المقصود «{want}» ({e[:2]})"
        fatal_dir = next((x for x in body.split("\n") if _STAGE_DIR_FATAL.match(x)), None)
        assert fatal_dir, "لا سطرَ قاتلًا على مجلّد التجهيز في القالب (يقولها حارسُ «كتلةُ حقن الهويّة»)"
        for label, b_ in (("( cd … ) قبل الكتلة", body.replace(fatal_dir, "  ( cd extensions && ls )\n" + fatal_dir, 1)),
                          ("cd بعد الكتلة", body.replace("  # محراب: الطبقةُ الثالثة — منفِّذُ",
                                                          "  cd .\n  # محراب: الطبقةُ الثالثة — منفِّذُ", 1))):
            assert b_ != body, f"تنسيقُ «{label}» لم يغيّر شيئًا"
            try:
                _inject_parts(b_)
            except AssertionError as e:
                raise AssertionError(f"_inject_parts يرفض شكلًا سليمًا «{label}»: {e}")
        # و‏cd في فرعٍ قبل الكتلة (‏if/for/{ }/دالّة، ‏&&، ‏||): لا يُرى شكلًا، لكنّ القاتلَ على مجلّد التجهيز يُفشِله.
        tpl_run = _inject_template(body)
        a_ = tpl_run.index(fatal_dir.strip())
        for label, pre in (("cd في if", "  if true; then cd /; fi\n"), ("cd في { }", "  { cd /; }\n"),
                           ("cd في for", "  for _z in a; do cd /; done\n"), ("cd في دالّة", "  _g() { cd /; }; _g\n"),
                           ("cd بعد &&", "  true && cd /\n"), ("pushd", "  pushd / >/dev/null\n")):
            sc = pre + tpl_run[a_:a_ + tpl_run[a_:].index("\n") + 1]
            rr = _run_bash_snippet(sc)
            assert rr != 0, f"القاتلُ على مجلّد التجهيز لا يُفشِل بعد «{label}»"

    # ‏resources/linux/rpm: الجدولُ يمرّ، وجدولٌ فارغٌ أو بمصدرٍ آخر يُحمِّر.
    assert not _linux_tree_errors(B.BRANDING_STAGE, B.BRANDING_INJECT, B.BRANDING_LINUX_TREE), "_linux_tree_errors يرفض الجدول"
    for label, tbl, frag in (("جدولٌ فارغ", [], "يُحقَن ولا صفَّ له في BRANDING_LINUX_TREE"),
                             ("مصدرٌ آخر", [("assets/branding/linux/mihrab.svg", "rpm/code.xpm")], "في BRANDING_LINUX_TREE ولا يُحقَن")):
        e = _linux_tree_errors(B.BRANDING_STAGE, B.BRANDING_INJECT, tbl)
        assert any(frag in x for x in e), f"_linux_tree_errors لا يعضّ على «{label}» ({e[:2]})"

    # ‏extensions/: الجدولُ يمرّ؛ وجدولٌ ناقص، أو بمصدرٍ آخر، أو وجهةُ حقنٍ بلا بادئةٍ معروفة تُحمِّر.
    assert not _auth_tree_errors(B.BRANDING_STAGE, B.BRANDING_INJECT, B.BRANDING_AUTH_ASSETS), "_auth_tree_errors يرفض الجدول"
    _ico_swap = [("assets/branding/web/mihrab-favicon.ico" if d.endswith("favicon.ico") else s_, d)
                 for s_, d in B.BRANDING_AUTH_ASSETS]
    for label, inj, tbl, frag in (
            ("جدولٌ ناقص", B.BRANDING_INJECT, B.BRANDING_AUTH_ASSETS[1:], "يُحقَن ولا صفَّ له في BRANDING_AUTH_ASSETS"),
            ("مصدرٌ آخر", B.BRANDING_INJECT, _ico_swap, "في BRANDING_AUTH_ASSETS ولا يُحقَن"),
            ("وجهةٌ بلا جدول", list(B.BRANDING_INJECT) + [("code.ico", "resources/server/favicon.ico", True)],
             B.BRANDING_AUTH_ASSETS, "وجهاتُ حقنٍ بلا جدولٍ يقيسها L2: ['resources/server/favicon.ico']")):
        e = _auth_tree_errors(B.BRANDING_STAGE, inj, tbl)
        assert any(frag in x for x in e), f"_auth_tree_errors لا يعضّ على «{label}» ({e[:2]})"

    # ‏resources/darwin/: الجدولُ يمرّ؛ وجدولٌ ناقص، أو بمصدرٍ آخر (‏‎.png‎ لا ‎.icns‎)، أو وجهةٌ زائدة تُحمِّر.
    assert not _mac_tree_errors(B.BRANDING_STAGE, B.BRANDING_INJECT, B.BRANDING_MAC_FILETYPES), "_mac_tree_errors يرفض الجدول"
    _mac_swap = [(s_.replace(".icns", ".png"), n) if n == "c.icns" else (s_, n) for s_, n in B.BRANDING_MAC_FILETYPES]
    for label, inj, tbl, frag in (
            ("جدولٌ ناقص", B.BRANDING_INJECT, B.BRANDING_MAC_FILETYPES[1:], "يُحقَن ولا صفَّ له في BRANDING_MAC_FILETYPES"),
            ("مصدرٌ آخر", B.BRANDING_INJECT, _mac_swap, "في BRANDING_MAC_FILETYPES ولا يُحقَن"),
            ("وجهةٌ زائدة", list(B.BRANDING_INJECT) + [("ft-c.icns", "resources/darwin/swift.icns", True)],
             B.BRANDING_MAC_FILETYPES, "يُحقَن ولا صفَّ له في BRANDING_MAC_FILETYPES")):
        e = _mac_tree_errors(B.BRANDING_STAGE, inj, tbl)
        assert any(frag in x for x in e), f"_mac_tree_errors لا يعضّ على «{label}» ({e[:2]})"

    # تقسيمُ resources/win32: الجدولان المنفصلان يمرّان، وصفٌّ فيهما معًا يُحمِّر.
    assert not _win32_partition_errors(B.BRANDING_ASSETS, B.BRANDING_WIN32_TREE), "_win32_partition_errors يرفض الجدولين"
    e = _win32_partition_errors(B.BRANDING_ASSETS, list(B.BRANDING_WIN32_TREE) + [B.BRANDING_ASSETS[0]])
    assert len(e) == 1 and str([B.BRANDING_ASSETS[0]]) in e[0], f"_win32_partition_errors لا يسمّي الصفَّ الذي في الجدولين ({e[:2]})"

    # قالبُ الوحدة: المطابقُ يمرّ، وكلُّ افتراقٍ (القالب، أو INJECT بعد التعريف) يُحمِّر.
    tpl0 = _inject_template(body)
    assert not _inject_module_errors(tpl0, tpl0.replace("{MARK}", "M1"), "M1", body), "_inject_module_errors يرفض المطابق"
    for label, args in (("قالبٌ آخر", (tpl0 + "x", tpl0.replace("{MARK}", "M1"), "M1", body)),
                        ("INJECT مُعدَّل", (tpl0, tpl0.replace("{MARK}", "M1").replace("cp -f", ": cp -f", 1), "M1", body))):
        e = _inject_module_errors(*args)
        assert any("بعد تعريفه" in x for x in e), f"_inject_module_errors لا يعضّ على «{label}» ({e[:2]})"

    # الاتّساق: الجداولُ السليمة تمرّ، وكلُّ فسادٍ يُحمِّر بخطئه المقصود.
    args = _branding_tables_args()
    if not _branding_consistency_errors(*args):
        stage, inject, assets, svg, sessions, lm = args

        def ren(rows, old, new):
            out = [tuple(new if x == old else x for x in r) for r in rows]
            assert out != list(rows), f"طفرةُ الجدول «{old}» لم تغيّر شيئًا"
            return out
        other_src = [(("assets/branding/workbench/other.svg" if n == "code-icon.svg" else s_), n) for s_, n in stage]
        cbad2 = {
            "code.icns أُعيدت تسميتُه في الحقن وحده": ((stage, ren(inject, "code.icns", "code2.icns"), assets, svg,
                                                         sessions, lm), "أسماءُ BRANDING_STAGE"),
            "وجهةُ SVG خاطئة": ((stage, inject, assets, [(a_, d_ + "x") for a_, d_ in svg], sessions, lm),
                                 "BRANDING_SVG_ASSETS + BRANDING_SESSIONS_ASSETS"),
            "صفٌّ ناقص في BRANDING_ASSETS": ((stage, inject, list(assets)[1:], svg, sessions, lm),
                                            "BRANDING_ASSETS + BRANDING_WIN32_TREE ≠"),
            "صفٌّ في الجدولين": ((stage, inject, assets, list(svg) + [list(sessions)[0]], sessions, lm),
                                 "في جدولَي SVG وsessions معًا"),
            "مصدرُ لينكس آخر": ((stage, inject, assets, svg, sessions,
                                  dict(lm, **{"code.png": "assets/branding/logo/mihrab-mark-dark-256.png"})),
                                 "لا من مصدره المعلَن"),
            "مصدرٌ معلَنٌ غيرُ مجهَّز": ((other_src, inject, assets, svg, sessions, lm), "مصادرُ معلَنةٌ لا يجهّزها"),
            "اسمُ تجهيزٍ مكرَّر": ((list(stage) + [("assets/branding/logo/mihrab-mark-dark-256.png", "code.png")],
                                   inject, assets, svg, sessions, lm), "اسمُ تجهيزٍ مكرَّر"),
            "مصدرُ code.icns وحده آخر": (([(("assets/branding/logo/mihrab-mark-dark-256.png" if n == "code.icns" else s_), n)
                                           for s_, n in stage], inject, assets, svg, sessions, lm),
                                         "code.icns يُجهَّز من"),
        }
        for label, (a6, want) in cbad2.items():
            e = _branding_consistency_errors(*a6)
            assert any(want in x for x in e), \
                f"_branding_consistency_errors لا يعضّ على «{label}» بخطئه المقصود «{want}» ({e[:2]})"


# ── وجهاتُ الحقن ومَن يقرؤها في المنبع [L0-7] (من نقطة الدخول)
# مَن يقرأ وجهاتِ الحقن في المنبع: (وجهةُ الحقن، ملفٌّ تحت ‎.upstream/vscode‎، أنماطٌ يجب أن تبقى فيه). وجهةٌ لا
# يقرؤها أحدٌ بعد ترقية ⇒ الحقنُ أخضرُ والشعارُ الظاهرُ آتٍ من مكانٍ آخر (كصفحة Microsoft: ‏media/ فيها لا يُقرأ).
# ولكلّ وجهةٍ في جدولَي sessions والمصادقة صفٌّ هنا أو سببٌ في _INJECT_NO_READER (يفرضه _inject_reader_errors).
_SM = "src/vs/sessions/browser/media/"


_GH = "extensions/github-authentication/media/"


_INJECT_CONSUMERS = (
    (_SM + "sessions-logo-light.svg", "src/vs/sessions/browser/parts/mobile/mobileChatShell.css",
     (r"url\('\.\./\.\./media/sessions-logo-light\.svg'\)",)),
    (_SM + "sessions-logo-dark.svg", "src/vs/sessions/browser/parts/mobile/mobileChatShell.css",
     (r"url\('\.\./\.\./media/sessions-logo-dark\.svg'\)",)),
    (_SM + "sessions-logo-light.svg", "src/vs/sessions/contrib/policyBlocked/browser/media/sessionsPolicyBlocked.css",
     (r"url\('(\.\./)+browser/media/sessions-logo-light\.svg'\)",)),
    (_SM + "sessions-logo-dark.svg", "src/vs/sessions/contrib/policyBlocked/browser/media/sessionsPolicyBlocked.css",
     (r"url\('(\.\./)+browser/media/sessions-logo-dark\.svg'\)",)),
    # نافذةُ الوكلاء الصوتيّة (‏agentsVoiceWindowService.ts) تطلبه بمساره في المصدر، والحزمةُ لا تشحنه هناك (عطبُ
    # منبع: صورتُها مكسورةٌ في الحزمة)، فلا تُعدّ قارئًا هنا ولا يقيسها L2.
    (_SM + "sessions-icon.svg", "src/vs/workbench/contrib/chat/electron-browser/agentSessions/media/openInAgents.css",
     (r"url\('(\.\./)+sessions/browser/media/sessions-icon\.svg'\)",)),
    (_SM + "vscode-icon.svg", "src/vs/sessions/browser/media/openInVSCode.css", (r"url\('\./vscode-icon\.svg'\)",)),
    ("src/vs/sessions/contrib/aquarium/browser/vscodeLogoPath.ts", "src/vs/sessions/contrib/aquarium/browser/fish.ts",
     (r"import \{ VSCODE_LOGO_PATH \} from '\./vscodeLogoPath\.js';",)),
    (_GH + "code-icon.svg", "extensions/github-authentication/media/index.html", (r'<img src="code-icon\.svg"',)),
    # ‏flows يخدم ‎media/‎ بخادم الحلقة، و‏authServer يخدم ما تحته بمساره (فيصل ‎/favicon.ico‎ الذي يطلبه المتصفّح
    # من تلقاء نفسه، و‎code-icon.svg‎ الذي تطلبه الصفحة).
    (_GH + "favicon.ico", "extensions/github-authentication/src/flows.ts",
     (r"new LoopbackAuthServer\(path\.join\(__dirname, '\.\./media'\)",)),
    (_GH + "favicon.ico", "extensions/github-authentication/src/node/authServer.ts",
     (r"sendFile\(res, path\.join\(serveRoot, reqUrl\.pathname\.substring\(1\)\)\)",)),
    (_GH + "code-icon.svg", "extensions/github-authentication/src/node/authServer.ts",
     (r"sendFile\(res, path\.join\(serveRoot, reqUrl\.pathname\.substring\(1\)\)\)",)),
)


# وجهاتٌ تُحقن ولا قارئَ لها في المنبع، بسببها. (‏build/next/resources.ts يشحن ‎contrib/chat/browser/media/*.svg‎،
# ولا يذكرهما CSS ولا شيفرة: نحقنهما كي لا يُشحن أصلٌ بعلامة VS Code إن عاد إليهما قارئ.)
_INJECT_NO_READER = {
    "src/vs/sessions/contrib/chat/browser/media/letterpress-sessions-dark.svg": "يُشحن ولا يقرؤه شيءٌ في المنبع",
    "src/vs/sessions/contrib/chat/browser/media/letterpress-sessions-light.svg": "يُشحن ولا يقرؤه شيءٌ في المنبع",
}


def _inject_reader_errors(dests, consumers, no_reader):
    """كلُّ وجهةٍ في ‎`dests`‎ لها قارئٌ في ‎`consumers`‎ أو سببٌ في ‎`no_reader`‎، لا الاثنان، ولا صفَّ لوجهةٍ لا تُحقن.
    جداولُ لا M، فتُختبر ذاتيًّا. (‏L0 بلا ‎.upstream‎: وجهةٌ جديدةٌ بلا قارئٍ مسجَّل تُرى في الفحص السريع.)"""
    have = {d for d, _r, _p in consumers}
    errs = []
    none_ = sorted(set(dests) - have - set(no_reader))
    if none_:
        errs.append(f"وجهاتُ حقنٍ بلا قارئٍ في _INJECT_CONSUMERS ولا سببٍ في _INJECT_NO_READER: {none_} — أضِف "
                    "الملفَّ الذي يقرؤها في المنبع ونمطَه (tests/static/lint_checks/build/patch_bundle_extensions.py)")
    both = sorted(have & set(no_reader))
    if both:
        errs.append(f"وجهاتٌ لها قارئٌ وسببُ «لا قارئ» معًا: {both} — احذف أحدَهما: صفَّ القارئ من _INJECT_CONSUMERS "
                    "أو السببَ من _INJECT_NO_READER (tests/static/lint_checks/build/patch_bundle_extensions.py)")
    stray = sorted((have | set(no_reader)) - set(dests))
    if stray:
        errs.append(f"صفوفُ قارئٍ لوجهاتٍ لا تُحقن: {stray} — أُزيلت من BRANDING_INJECT؟ فاحذف صفَّها من "
                    "_INJECT_CONSUMERS (tests/static/lint_checks/build/patch_bundle_extensions.py)")
    return errs


def _reader_dests():
    return [d for _s, d in list(B.BRANDING_SESSIONS_ASSETS) + list(B.BRANDING_AUTH_ASSETS)]


@check("لكلّ وجهة حقنٍ في sessions والمصادقة قارئٌ مسجَّلٌ في المنبع (أو سببٌ معلَن)، والمساعدُ يعضّ",
       subject="build/patch_bundle_extensions.py", reads=["assets/branding/manifest.py"])
def _inject_readers_declared():
    errs = _inject_reader_errors(_reader_dests(), _INJECT_CONSUMERS, _INJECT_NO_READER)
    assert not errs, " · ".join(errs)
    d0 = _INJECT_CONSUMERS[0][0]
    for label, cons, nr, frag in (
            ("وجهةٌ بلا قارئ", [c for c in _INJECT_CONSUMERS if c[0] != d0], _INJECT_NO_READER, "بلا قارئٍ"),
            ("قارئٌ وسببٌ معًا", _INJECT_CONSUMERS, {**_INJECT_NO_READER, d0: "x"}, "معًا"),
            ("صفٌّ لوجهةٍ لا تُحقن", list(_INJECT_CONSUMERS) + [(_SM + "x.svg", "a.css", ("x",))],
             _INJECT_NO_READER, "لا تُحقن")):
        e = _inject_reader_errors(_reader_dests(), cons, nr)
        assert any(frag in x for x in e), f"_inject_reader_errors لا يعضّ على «{label}» ({e[:2]})"


def _upstream_head(vs):
    """(مجموعةُ ملفّات HEAD، قارئُ نصِّ ملفٍّ من HEAD) في ‎.upstream/vscode‎ — **من المنبع لا من القرص**: L0 في CI
    يجري بعد build.sh، و‏`cp -f` الحقنِ يُنشئ الوجهةَ إن بقي مجلّدُها ولو حذفها المنبع. ومستودعٌ بلا git ⇒ القرص."""
    import subprocess
    r = subprocess.run(["git", "-C", vs, "ls-tree", "-r", "--name-only", "HEAD"], capture_output=True)
    if r.returncode != 0:
        files = {os.path.relpath(os.path.join(dp, f), vs).replace(os.sep, "/")
                 for dp, _d, fs in os.walk(vs) for f in fs} if os.path.isdir(vs) else set()
        return files, (lambda rel: _read(os.path.join(vs, *rel.split("/"))))
    files = set(r.stdout.decode("utf-8", "replace").splitlines())

    def show(rel):
        return subprocess.run(["git", "-C", vs, "show", "HEAD:" + rel], capture_output=True,
                              check=True).stdout.decode("utf-8", "replace")
    return files, show


@check("وجهاتُ حقن الهويّة في المنبع (‏HEAD)، ومَن يقرأ وجهاتِ sessions والمصادقة ما زال يقرؤها، و‎`set -e`‎ قائم",
       subject="build/patch_bundle_extensions.py",
       reads=["assets/branding/manifest.py", "build/patch_filetype_icons.py",
              "tests/apply/snapshot/build/gulpfile.vscode.ts", "tests/apply/snapshot/build/lib/electron.ts",
              "tests/apply/snapshot/build/win32/code.iss"])
def _branding_inject_upstream():
    import re
    vs = _upstream("vscode", "وجهاتُ حقن الهويّة ومَن يقرؤها في المنبع")
    if vs is None:
        return
    files, show = _upstream_head(vs)
    # أيقوناتُ الأنواع التي يضيفها patch_filetype_icons.py لا يشحنها المنبع: الحقنُ يُنشئها ولا يستبدلها.
    created = _filetype_created_dests()
    missing = [d for _n, d, _f in B.BRANDING_INJECT if d not in files and d not in created]
    assert not missing, (f"وجهاتُ حقنٍ غائبةٌ عن المنبع (‏HEAD في ‎.upstream/vscode‎): {missing} — نقلها المنبع؟ "
                         "حدِّث BRANDING_INJECT وكتلةَ الحقن وجدولَ وجهتها")
    for _d, rel, pats in _INJECT_CONSUMERS:
        assert rel in files, (f"‏.upstream/vscode/{rel} غائب — ابحث عن اسم الوجهة في ‎.upstream/vscode‎ وحدِّث "
                              "_INJECT_CONSUMERS (tests/static/lint_checks/build/patch_bundle_extensions.py)")
        body = show(rel)
        for pat in pats:
            assert re.search(pat, body), (
                f"‏.upstream/vscode/{rel} لم يعد فيه /{pat}/ — إن نُقلت الوجهة فحدِّث BRANDING_INJECT وكتلةَ الحقن "
                "وBRANDING_SESSIONS_ASSETS/BRANDING_AUTH_ASSETS؛ وإن تغيّرت الصياغةُ وحدها فحدِّث النمطَ في _INJECT_CONSUMERS "
                "(tests/static/lint_checks/build/patch_bundle_extensions.py)")
    # ‏`before=` في _inject_table_errors قائمٌ على ‎`set -e`‎ في build.sh المنبع (حيث يُحقن القالب).
    bsh = _upstream("build.sh", "‎`set -e`‎ في build.sh المنبع الذي يُحقن فيه قالبُ الحقن")
    if bsh is not None:
        text = _read(bsh)
        on = re.search(r"(?m)^set -[a-zA-Z]*e", text)
        assert on, ("build.sh المنبع بلا سطر ‎`set -e`‎ — فشلُ نسخ أصلٍ في الحقن يصير صامتًا، وتمييزُ ما قبل كتلة "
                    "الهويّة (‏before= في _inject_table_errors) يفقد أساسَه")
        import importlib.util
        spec = importlib.util.spec_from_file_location("_mihrab_pbe_anchor", os.path.join(BUILD, "patch_bundle_extensions.py"))
        PB = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(PB)
        at = text.find(PB.ANCHOR)
        assert at > on.start(), "مرساةُ الحقن (‏ANCHOR في patch_bundle_extensions.py) غائبةٌ عن build.sh المنبع أو قبل ‎`set -e`‎"
        off = re.search(r"(?m)^\s*set\b[^\n#]*\s(?:\+[a-zA-Z]*e|\+o\s+errexit)", text[on.end():at])
        assert not off, (f"build.sh المنبع يطفئ ‎`set -e`‎ قبل مرساة الحقن ({off.group(0).strip()}) — فشلُ نسخ أصلٍ "
                         "في الحقن يصير صامتًا")


# ── مرقِّعاتُ مصدر vscode تُطبَّق بعد الـreset [SRC-01] (من نقطة الدخول)
@check("مرقِّعُ مصدرِ vscode يُطبَّق بعد الـreset [SRC-01]",
       subject="build/patch_bundle_extensions.py", reads=["build/build.sh", "patches/manifest.py"])
def _vscode_source_patchers_survive_reset():
    """‏[SRC-01] رُقعةٌ تُطبَّق قبل `dev/build.sh` تُمحى ولا يُقال.

    ‏`dev/build.sh` يُجري `git add . ; git reset --hard` داخل شجرة vscode، فكلُّ
    تعديلٍ على `src/**` أو `extensions/**` سبقه **يزول**. ولهذا يُطبِّق المنفِّذُ (‏patches/apply.py)
    الطبقةَ الثالثة من كتلة الحقن داخل `build.sh` المنبع **بعد** `cd vscode`.

    والعطبُ صامتٌ مضاعَف: المرقِّعُ يُنادى مبكّرًا، ويجد الملفَّ مُرقَّعًا من تجربةٍ
    يدويّةٍ سابقة، فيطبع «مُرقَّعٌ سلفًا» — **شهادةُ نجاحٍ لملفٍّ يُمحى بعد سطور**.
    وقع فعلًا في `patch_esbuild_fileurl.py`: السجلُّ يقول «مُرقَّعٌ سلفًا» في السطر 18،
    والملفُّ غيرُ مُرقَّعٍ في السطر 22، وسقط بناءُ الويب بالعطب نفسِه بعد 6.7 دقيقة.

    فالقاعدةُ بنيويّة: من كانت `FILES` له في شجرة vscode فطريقُه صفٌّ في APPLY_STEPS، ولا يُنادى من
    `build.sh` مباشرةً. ونداءُ المنفِّذ في القالب على عمقِ الصفر وفشلُه قاتل.
    """
    build_sh = _read(os.path.join(BUILD, "build.sh"))
    # وأهدافُ مرقِّعات «الملفّ المفرد» من المانيفست: لا `FILES` لها، فكانت كلُّها خارجَ هذا
    # الفحص — ومسارُها في شجرة vscode كلِّها لا في `src/` وحدها: `git reset --hard` يمحو `build/` و`cli/` كذلك.
    manifest_targets = {n: list(t) for n, m, t in M.PATCHERS if m == "file"}
    in_tree = ("src/", "extensions/", "build/", "cli/")
    steps = {p.rsplit("/", 1)[-1]: arg for k, p, arg in M.APPLY_STEPS if k == "patcher"}

    # والعمقُ في الكتل: سطرٌ داخلَ `if false; then … fi` أو دالّةٍ لا تُنادى نصُّه سليمٌ وأثرُه غائب
    # (قِيس: كان يمرّ أخضر). وشاهدُ المحلِّل أن ينتهيَ النصّان على صفرٍ لا يهبطان تحته.
    import importlib.util as _ilu
    _spec = _ilu.spec_from_file_location("_src01_pbe", os.path.join(BUILD, "patch_bundle_extensions.py"))
    _pbe = _ilu.module_from_spec(_spec)
    _spec.loader.exec_module(_pbe)
    for label, text in (("build.sh", build_sh), ("قالبُ الحقن INJECT", _pbe.INJECT)):
        end, _d, neg = _sh_block_depths(text)
        assert end == 0 and neg is None, (
            "‏[SRC-01] محلِّلُ الكتل أعمى على " + label + ": ينتهي على عمق " + str(end)
            + (" ويهبط تحت الصفر في السطر " + str(neg) if neg else "")
            + " — كتلُه غيرُ متوازنةٍ عنده، فلا يُقاس موضعُ نداء المنفِّذ.")
    inj_lines = _pbe.INJECT.split("\n")
    inj_depths = _sh_block_depths(_pbe.INJECT)[1]
    inj_seen = _sh_blank(_pbe.INJECT).split("\n")
    call = [i for i, l in enumerate(inj_lines)
            if re.match(r'^\s*"\$\{_MIHRAB_PY\}" "\$\{MIHRAB_ROOT\}/patches/apply\.py" --mode build --tree \. '
                        r'\|\| \{[^\n}]*exit 1; \}$', l)]
    assert len(call) == 1, (
        "‏[SRC-01] لا نداءَ واحدًا للمنفِّذ في قالب الحقن بصيغة "
        "`\"${_MIHRAB_PY}\" \"${MIHRAB_ROOT}/patches/apply.py\" --mode build --tree . || { …; exit 1; }` — "
        "نداءٌ يُبلَع فشلُه أو غائبٌ يترك الشجرةَ بلا ترقيع.")
    assert "|| {" in inj_seen[call[0]] and inj_depths[call[0]] == 0, (
        "‏[SRC-01] نداءُ المنفِّذ في القالب داخلَ كتلة (عمقُه " + str(inj_depths[call[0]]) + ") أو يراه المحلِّلُ "
        "نصًّا مقتبسًا — `if false` حولَه يُبقي النصَّ ويُغيِّب الترقيع.")

    wired = 0
    for name in sorted(os.listdir(BUILD)):
        if not (name.startswith("patch_") and name.endswith(".py")):
            continue
        # مرقِّعاتُ البناء ترقّع سكربتاتِ VSCodium أو المخرَج لا شجرةَ vscode. والفاصلُ تصنيفُ المانيفست لا
        # بادئةُ المسار: ‏`build/` اسمٌ لمجلّدين (‏`vscode/build` و`build/` في VSCodium نفسِه).
        if name in M.BUILD_PATCHERS:
            continue
        spec = importlib.util.spec_from_file_location("_src_" + name[:-3],
                                                      os.path.join(BUILD, name))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        files = getattr(mod, "FILES", None) or ()
        if isinstance(files, str):
            files = (files,)
        # ‏`FILES` في مرقِّعات الجداول ثلاثيّاتُ (مسار، وسم، تعديلات) لا مسارات.
        files = [f if isinstance(f, str) else f[0] for f in files
                 if isinstance(f, str) or (isinstance(f, (tuple, list)) and f)]
        targets = [f for f in files + manifest_targets.get(name, [])
                   if isinstance(f, str) and f.startswith(in_tree)]
        if not targets:
            continue
        wired += 1
        # ‏(أ) خطوةٌ في الخطّة — يطبّقها المنفِّذ بعد الـreset — بوسيطها: هدفُ المانيفست لمرقِّع الملفّ المفرد
        # (‏L1 يقيس ملفًّا والبناءُ يرقّع غيرَه إن افترقا)، و`.` لمن يرقّع قائمته FILES من جذر الشجرة.
        assert name in steps, (
            "‏[SRC-01] " + name + " يعدّل شجرةَ vscode (" + targets[0] + ") وليس خطوةً في APPLY_STEPS — "
            "لا يطبّقه أحدٌ بعد `git reset --hard`. أضِف صفَّه (patches/README.md «أضفتَ مرقِّعًا؟»).")
        if name in manifest_targets:
            assert (steps[name] or "").split() == manifest_targets[name], (
                "‏[SRC-01] " + name + " وسيطُه في APPLY_STEPS «" + str(steps[name]) + "» والمانيفستُ يقول «"
                + " ".join(manifest_targets[name]) + "» — L1 يقيس ملفًّا والبناءُ يرقّع غيرَه.")
        # ‏(ب) ولا يُنادى مباشرةً من build.sh: النداءُ المبكّر يطبع نجاحًا ثمّ يُمحى أثرُه.
        for i, line in enumerate(build_sh.splitlines(), 1):
            code = line.split("#", 1)[0]
            assert "build/" + name not in code, (
                "‏[SRC-01] " + name + " يُذكَر في شيفرة build.sh:" + str(i)
                + " — وهو يعدّل شجرةَ vscode، فنداؤه هنا يُمحى أثرُه بـ`git reset --hard` في "
                "`dev/build.sh` **بعد أن يطبع نجاحَه**، ونسخُه طريقٌ ثانٍ لا يقرؤه أحد. يطبّقه المنفِّذ من صفّه.")

    # والغرضُ ألّا يمرّ الفحصُ وهو يقيس صفرًا: كلُّ مرقِّعِ ملفٍّ مفردٍ في المانيفست يُقاس هنا
    # حتمًا (أهدافُه في شجرة vscode)، فأقلُّ من عددها يعني أنّ أحدَها سقط من الحلقة.
    assert wired >= len(manifest_targets), (
        "‏[SRC-01] لم يُقَس إلّا " + str(wired) + " مرقِّعًا لشجرة vscode، والمانيفستُ وحده فيه "
        + str(len(manifest_targets)) + " — الفحصُ أعمى.")
