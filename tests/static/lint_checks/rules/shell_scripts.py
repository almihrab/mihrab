# -*- coding: utf-8 -*-
"""سكربتاتُ الصدفة في `build/` و`tests/`: لا نداءَ `python` مجرَّدًا، فالمفسِّرُ يُحلّ بـ`resolve_py_bin` من `build/lib/pybin.sh` [PY-01]؛
وفهرسُ أرشيفٍ لا يُمرَّر في أنبوبٍ إلى قارئٍ يخرج مبكِّرًا (‏`grep -q` و`head`)، فيُقتَل الكاتبُ ويُقرأ الحكمُ معكوسًا [PIPE-01].
ولا متغيّرَ بلا أقواسٍ يليه حرفٌ غيرُ ASCII (‏`"$X»"`): ‏bash 3.2 على ماك يضمّ أوّلَ بايتاته إلى الاسم [SH-02].
وكلُّ فخّ EXIT في سكربتٍ يعمل على ماك يعدّ النجاحَ ولا يثق بـ`$?` وحده: هناك يخرج الخطأُ القاتلُ بحالة 0 [SH-03].

فحصُ [PY-01] يمشي `tests/**/*.sh` أيضًا، فيعلن النمطين ويمشيهما (‏`PY01_PATTERNS`).

فحصا [PY-01] و[PIPE-01] منقولان من نقطة الدخول [TST-04]، و[SH-02] و[SH-03] جديدان؛ يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module rules.shell_scripts` (ثانية).
"""
import glob
import os
import re

from lint_checks._framework import BUILD, ROOT, _read, check

PATTERN = "build/**/*.sh"
PY01_PATTERNS = (PATTERN, "tests/**/*.sh")
# ‏[SH-02] يقرأ سيرَ العمل أيضًا: خطوةُ `run:` على عدّاء ماك تعمل بـ/bin/bash 3.2 نفسِه.
SH02_PATTERNS = PY01_PATTERNS + (".github/workflows/*.yml",)


# ── مفسِّرُ بايثون وأنابيبُ الأرشيف [PY-01 · PIPE-01] (من نقطة الدخول)
@check("لا نداءَ `python` مجرَّدًا في أيّ سكربت [PY-01]",
       pattern=PY01_PATTERNS, reads=["build/lib/pybin.sh", "build/build.sh"])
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
    # ‏`**` في glob لا يدخل مجلّدًا يبدأ بنقطة، فلا يبلغ `.toolchain`: سلسلةُ أدواتٍ مُنزَّلة لا سكربتاتُنا (كما
    # يستثنيها [PIPE-01])، وسطرُ `python` مجرَّدٌ فيها كان سيُحمِّر وظيفةَ البناء وحدها، حيث تُنزَّل.
    scripts = sorted(f for p in PY01_PATTERNS for f in glob.glob(os.path.join(ROOT, *p.split("/")), recursive=True)
                     if "node_modules" not in f.replace(os.sep, "/").split("/"))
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


# ── متغيّرٌ ملتصقٌ بحرفٍ غيرِ لاتينيّ [SH-02]
_BARE = re.compile(r"(?<!\\)\$[A-Za-z_][A-Za-z0-9_]*(?=[^\x00-\x7f])")


@check("لا متغيّرَ بلا أقواسٍ يليه حرفٌ غيرُ ASCII في أيّ سكربت: ‏bash 3.2 على ماك يضمّه إلى الاسم [SH-02]",
       pattern=SH02_PATTERNS)
def _no_bare_var_before_non_ascii():
    """‏`"$SUB_STATUS»"` يقرؤه bash على ماك اسمًا هو `SUB_STATUS` مضمومًا إليه أوّلُ بايتٍ من «»»، فلا يُعرَّف.

    مكتبةُ C عند آبل تعدّ البايتَ المفردَ 0xC0–0xFF حرفًا من Latin-1 في لغةٍ UTF-8
    (‏0xC2 هو «Â»، و0xD8 هو «Ø»)، وbash 3.2 الذي يشحنه ماك يسأل عن كلّ بايتٍ وحدَه،
    فيضمّ أوّلَ بايتات الحرف العربيّ أو «» أو العلامة الخفيّة ‎U+200E‎ إلى اسم المتغيّر.
    فيصير الاسمُ غيرَ معرّف: مع `set -u` يسقط السكربت هناك، وبدونه تفرغ القيمةُ بصمت.
    سقط هكذا sign_mac.sh على عدّاء ماك عند `$SUB_STATUS»` قبل أن يطبع سجلَّ رفض آبل [MAC-SIGN].
    ولا يظهر على لينكس ولا ويندوز، ولا في bash 3.2 على musl: فالحارسُ هنا لا في التشغيل.

    والإصلاحُ واحد: ‏`${name}`. وتُستثنى أسطرُ التعليق وحدها. والنمطُ ‏`[A-Za-z0-9_]` لا `\\w`:
    ‏`\\w` في بايثون يطابق الحرفَ العربيَّ نفسَه، فلا يرى الحارسُ شيئًا.
    """
    scripts = sorted(f for p in SH02_PATTERNS for f in glob.glob(os.path.join(ROOT, *p.split("/")), recursive=True)
                     if "node_modules" not in f.replace(os.sep, "/").split("/"))
    assert scripts, "‏[SH-02] لا سكربتاتٍ تُقاس — الحارسُ يقيس الهواء"
    offenders = []
    for f in scripts:
        rel = os.path.relpath(f, ROOT).replace(os.sep, "/")
        for i, line in enumerate(_read(f).splitlines(), 1):
            if line.lstrip().startswith("#"):
                continue
            for m in _BARE.finditer(line):
                offenders.append(f"{rel}:{i}: {m.group(0)} ← ${{{m.group(0)[1:]}}}")
    assert not offenders, (
        "‏[SH-02] متغيّرٌ بلا أقواسٍ يليه حرفٌ غيرُ ASCII: على ماك (bash 3.2) يُضمّ أوّلُ بايتاته إلى الاسم، "
        "فيسقط السكربت مع set -u أو تفرغ القيمة. أحِطه بأقواس:\n   " + "\n   ".join(offenders))


# ── فخُّ EXIT على ماك [SH-03]
_MAC_ROOTS = ("build/build.sh", "build/package_assets.sh")   # ما تشغّله وظائفُ ماك في build-matrix.yml
# ما يُشغَّل أو يُستورد وحدَه (‏`bash …` و`. …` و`source …`)، لا ما يُذكر نصًّا أو يُنسخ إلى أرشيف لينكس.
_SH_REF = re.compile(r"(?:^|[\s;&|({])(?:bash|\.|source)\s+\"?\$[A-Za-z_]+/(build/[A-Za-z0-9_/]+\.sh)")
_TRAP = re.compile(r"""^\s*trap\s+(?P<h>'[^']*'|"[^"]*"|[A-Za-z_][A-Za-z0-9_]*)\s+(?:[A-Z0-9 ]*\s)?EXIT\b""")
_GUARD = re.compile(r"\(\(\s*([A-Za-z_][A-Za-z0-9_]*)\s*\)\)\s*\|\|\s*exit\b")
_LINUX_ONLY = "# [SH-03] لينكس وحده"


def _mac_scripts():
    """سكربتاتُنا التي تبلغها وظائفُ ماك: الجذران، وما يشغّلانه أو يستوردانه من build/*.sh، وما تشغّله هي."""
    seen, todo = set(), list(_MAC_ROOTS)
    while todo:
        rel = todo.pop()
        path = os.path.join(ROOT, *rel.split("/"))
        if rel in seen or not os.path.isfile(path):
            continue
        seen.add(rel)
        for line in _read(path).splitlines():
            if not line.lstrip().startswith("#"):
                todo += _SH_REF.findall(line)
    return sorted(seen)


@check("كلُّ فخّ EXIT في سكربتٍ يعمل على ماك يعدّ النجاحَ ولا يثق بـ`$?` وحده: ‏bash 3.2 يُخرج الخطأَ القاتلَ بحالة 0 [SH-03]",
       pattern=PY01_PATTERNS, reads=list(_MAC_ROOTS))
def _mac_exit_trap_counts_success():
    """على ماك (‏bash 3.2.57) يبلغ خطأُ توسيعٍ قاتل فخَّ EXIT و`$?` صفر، ومثالُه متغيّرٌ غيرُ معرّفٍ مع `set -u`.

    فيخرج السكربتُ بحالة آخر أمرٍ في الفخّ، وهي 0 غالبًا (‏`rm -rf`)، فيمرّ سقوطُه نجاحًا ويكمل ما بعده.
    قِيس على ماك: ‏sign_mac.sh القديمُ وقف على `$APPLE_TEAM_ID` ملتصقًا بحرفٍ عربيّ [SH-02] قبل فحص الهويّة،
    وخرج بـ0. وحفظُ `$?` أوّلَ الفخّ لا يكفي، فهو صفرٌ هناك (قِيس في bash 3.2.57).

    فالقاعدة: الفخُّ دالّةٌ فيها `(( <علم> )) || exit …` (اسمُها مجرَّدًا أو بين علامتَي اقتباس)، والعلمُ
    يُضبط 1 مرّةً واحدةً في **آخر سطرٍ منفَّذ** من السكربت: لو ضُبط قبله لعاد كلُّ ما بعده يُخرج الخطأَ القاتلَ بـ0. والفخُّ في قسمٍ لا يعمل إلّا على لينكس يُعلَّم في سطره بـ«# [SH-03] لينكس وحده».
    """
    scripts = _mac_scripts()
    assert "build/sign_mac.sh" in scripts, (
        "‏[SH-03] sign_mac.sh ليس بين سكربتات ماك المستخرَجة: تغيّر نداؤه في package_assets.sh، "
        "فالحارسُ يقيس غيرَ ما يظنّ")
    offenders = []
    for rel in scripts:
        text = _read(os.path.join(ROOT, *rel.split("/")))
        for i, line in enumerate(text.splitlines(), 1):
            m = _TRAP.match(line)
            if not m or _LINUX_ONLY in line:
                continue
            h = m.group("h")
            body = None
            if h[0] in "'\"" and re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", h[1:-1]):
                h = h[1:-1]  # ‏`trap 'cleanup' EXIT` هو `trap cleanup EXIT`
            if h[0] not in "'\"":
                body = re.search(r"^\s*" + re.escape(h) + r"\s*\(\)\s*\{(.*?)^\s*\}", text, re.M | re.S)
            guard = body and _GUARD.search(body.group(1))
            if not guard:
                offenders.append(f"{rel}:{i}: {line.strip()[:80]}  (لا دالّةَ فيها «(( علم )) || exit»)")
            else:
                code = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.lstrip().startswith("#")]
                sets = [ln for ln in code if ln == guard.group(1) + "=1"]
                if not code or code[-1] != guard.group(1) + "=1" or len(sets) != 1:
                    offenders.append(f"{rel}:{i}: العلمُ {guard.group(1)}=1 ليس آخرَ سطرٍ منفَّذ ولا وحيدًا: "
                                     "ما بعد أوّلِ ضبطٍ له يخرج خطؤه القاتلُ بـ0 على ماك")
    assert not offenders, (
        "‏[SH-03] فخُّ EXIT في سكربتٍ يعمل على ماك يثق بـ`$?`، وهناك يخرج الخطأُ القاتلُ بـ0. "
        "اجعله دالّةً فيها «(( DONE )) || exit $(( rc ? rc : 1 ))»، واضبط DONE=1 في آخر السكربت:\n   "
        + "\n   ".join(offenders))
