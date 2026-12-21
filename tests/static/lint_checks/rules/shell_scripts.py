# -*- coding: utf-8 -*-
"""سكربتاتُ الصدفة في `build/`: لا نداءَ `python` مجرَّدًا، فالمفسِّرُ يُحلّ بـ`resolve_py_bin` من `build/lib/pybin.sh` [PY-01]؛
وفهرسُ أرشيفٍ لا يُمرَّر في أنبوبٍ إلى قارئٍ يخرج مبكِّرًا (‏`grep -q` و`head`)، فيُقتَل الكاتبُ ويُقرأ الحكمُ معكوسًا [PIPE-01].

فحصُ [PY-01] يمشي `tests/**/*.sh` أيضًا، والنمطُ يسمّي `build/` وحدَها لأنّ التصريحَ نمطٌ واحد، فـ`--where tests/run.sh`
لا يسرده وإن مشاه (مؤجَّل: أن يقبل `pattern=` أنماطًا عدّة [TST-04]).

منقولان من نقطة الدخول [TST-04]، وحُذف من فحص [PY-01] استيرادُ glob غيرُ المستعمل. يكتشفهما L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُهما وحدَهما: ‏`python tests/static/lint_patchers.py --module rules.shell_scripts` (ثانية).
"""
import os
import re

from lint_checks._framework import BUILD, ROOT, _read, check

PATTERN = "build/**/*.sh"


# ── مفسِّرُ بايثون وأنابيبُ الأرشيف [PY-01 · PIPE-01] (من نقطة الدخول)
@check("لا نداءَ `python` مجرَّدًا في أيّ سكربت [PY-01]",
       pattern=PATTERN, reads=["build/lib/pybin.sh", "build/build.sh"])
def _no_bare_python_invocation():
    """الصنفُ الذي كسر بناءَ لينكس **مرّتين في ساعة**، وبقي بعدهما في خمسة ملفّات.

    ‏`python` المجرَّد غائبٌ عن أوبونتو 24.04، وعلى توزيعاتٍ أقدمَ هو بايثون 2 —
    والثانيةُ أخبثُ لأنّ الأمرَ يوجد فيفشل المُرقِّعُ بخطأِ صياغةٍ في ملفٍّ سليم.
    وأُصلِح موضعان بالاسم، ثمّ كُتب في رسالة الإيداع «فلا يتكرّران» — وذلك صحيحٌ
    للموضعَين وخاطئٌ للصنف: بقي `python` في جالب الأدوات وجالبٍ آخرَ ونشرِ الموقع
    ونشرِ الإصدار، وكلُّها تعمل على لينكس في CI.

    والقاعدة: يُحلّ المفسّرُ بـ`resolve_py_bin` من `build/lib/pybin.sh` ثمّ يُنادى
    `$PY_BIN`. ويُستثنى شكلان: التعريفُ داخل `pybin.sh` نفسِه، ومسارُ ارتدادٍ محروسٌ
    بـ`command -v python` قبله مباشرةً.
    """
    roots = [os.path.join(ROOT, "build"), os.path.join(ROOT, "tests")]
    scripts = []
    for r in roots:
        for base, dirs, names in os.walk(r):
            # ‏`.toolchain` سلسلةُ أدواتٍ مُنزَّلة لا سكربتاتُنا (كما يستثنيها [PIPE-01]): سطرُ
            # ‏`python` مجرَّدٌ فيها كان سيُحمِّر وظيفةَ البناء وحدها، حيث تُنزَّل.
            dirs[:] = [d for d in dirs if d not in (".git", "__pycache__", "node_modules", ".toolchain")]
            scripts += [os.path.join(base, n) for n in sorted(names) if n.endswith(".sh")]
    assert scripts, "لا سكربتاتٍ تُقاس — الحارسُ يقيس الهواء"

    # الأمرُ `python` في موضع الفعل: بداية سطر، أو بعد `|` أو `&&` أو `$(` أو `;`.
    CALL = re.compile(r"(?:^|[|;&(]|&&|\|\|)\s*python(?![0-9A-Za-z_.-])")
    GUARD = re.compile(r"command -v python\b")
    offenders = []
    for f in scripts:
        rel = os.path.relpath(f, ROOT).replace(os.sep, "/")
        if rel.endswith("build/lib/pybin.sh"):
            continue  # هنا يُعرَّف الحلُّ نفسُه
        lines = _read(f).splitlines()
        for i, line in enumerate(lines):
            code = line.split("#", 1)[0]
            if not CALL.search(code):
                continue
            # ارتدادٌ محروس: `command -v python` في السطر نفسِه أو الذي قبله.
            window = "\n".join(lines[max(0, i - 1):i + 1])
            if GUARD.search(window):
                continue
            offenders.append(f"{rel}:{i + 1}: {line.strip()[:70]}")

    assert not offenders, (
        "نداءُ `python` مجرَّدًا في:\n       " + "\n       ".join(offenders)
        + "\n       استعمل: . \"$ROOT/build/lib/pybin.sh\" ثمّ resolve_py_bin ثمّ \"$PY_BIN\"")

    # مرسًى موجب: الحلُّ المشترك موجودٌ وموصولٌ ببناءٍ فعليّ. لو حُذف، صار الحارسُ
    # يمنع شيئًا بلا بديل — وذلك أسوأُ من غيابه.
    lib = os.path.join(BUILD, "lib", "pybin.sh")
    assert os.path.isfile(lib), "‏build/lib/pybin.sh مفقود — الحارسُ يمنع بلا بديل"
    assert "resolve_py_bin" in _read(os.path.join(BUILD, "build.sh")), \
        "‏build.sh لا يستدعي resolve_py_bin — الحلُّ موجودٌ وغيرُ موصول"


@check("فهرسُ أرشيفٍ يُكتَب ثمّ يُقرأ، ولا يُمرَّر لقارئٍ يخرج مبكِّرًا [PIPE-01]",
       pattern=PATTERN)
def _archive_listing_is_not_piped_to_early_reader():
    """‏حارسٌ يحمرّ **لحظةَ نجاحه** — وقد وقعت هذه مرّتَين في هذا المستودع.

    ‏`grep -q` يخرج عند أوّل تطابقٍ فيغلق الأنبوب، فيموت المُنتِجُ بـSIGPIPE
    (‏141). و`set -o pipefail` يعطي الأنبوبَ حالةَ المُنتِج، فيصير **التطابقُ
    فشلًا**. قِيس على أرشيفٍ سليمٍ بناه البناءُ نفسُه:

        tar tzf … | grep -q "^./bin/mihrab-server"
        PIPESTATUS = 141 0     ⇐ grep طابق · tar قُتِل · والحكمُ «لم يطابق»

    ورسالةُ الفشل حينها تصف الأرشيفَ بأنّه بلا نقطةِ دخولٍ وهي فيه — أي
    تشخيصٌ يقود إلى المكان الخاطئ. ولم يمسكها فحصٌ ساكنٌ ولا قياسٌ يدويّ
    (‏الطرفيّةُ التفاعليّةُ بلا `pipefail`)، بل **بناءٌ كاملٌ بعد أربعين دقيقة**.

    والنطاقُ مُعلَنٌ ولا يُوسَّع بلا قياس: **مُنتِجٌ بطيءٌ طويلُ المخرَج**
    (`tar t`) في أنبوبٍ إلى قارئٍ يخرج مبكِّرًا. أنابيبُ `ss -ltn | grep -q`
    وأمثالُها خارجَه: مخرَجُها يسع مخزنَ الأنبوب فلا يبلغ المُنتِجُ SIGPIPE
    أصلًا. وحارسٌ يوسّع دعواه فوق ما قاس يمنع صوابًا ويفقد ثقةَ قارئه.
    """
    _early = ("grep -q", "grep -m", "head -")
    _scripts = []
    for _d in ("build",):
        for _dp, _dn, _fn in os.walk(os.path.join(ROOT, _d)):
            _dn[:] = [x for x in _dn if x not in (".toolchain", "node_modules")]
            _scripts += [os.path.join(_dp, f) for f in _fn if f.endswith(".sh")]
    assert _scripts, "‏[PIPE-01] لا سكربتَ صَدَفةٍ في build/ — الفحصُ يقيس صفرًا"
    for _rel in sorted(_scripts):
        _txt = _read(_rel)
        if "pipefail" not in _txt:
            continue
        for _i, _line in enumerate(_txt.split("\n"), 1):
            _code = _line.split("#", 1)[0]
            if "tar t" not in _code or "|" not in _code:
                continue
            _rhs = _code.split("|", 1)[1]
            _hit = [w for w in _early if w in _rhs]
            assert not _hit, (
                "‏[PIPE-01] " + os.path.relpath(_rel, ROOT).replace(os.sep, "/")
                + ":" + str(_i) + " يمرّر فهرسَ أرشيفٍ إلى «" + _hit[0] + "» تحت "
                "`pipefail` — فالقارئُ يخرج عند أوّل تطابقٍ ويموت `tar` بـSIGPIPE، "
                "وحالةُ الأنبوب 141: **التطابقُ يصير فشلًا**. اكتب الفهرسَ إلى ملفٍّ "
                "ثمّ اقرأه:\n"
                "     _l=\"$(mktemp)\"; tar tzf \"$X\" > \"$_l\" || …\n"
                "     grep -q … \"$_l\" || …\n"
                "   وهذا أرخصُ كذلك: الفهرسُ يُقرأ مرّةً لا مرّتَين.")
