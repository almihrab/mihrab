# -*- coding: utf-8 -*-
"""فحوصُ ‏`build/prepare.sh`، محضِّرِ شجرة VSCodium على لينكس وmacOS: يعيد الاستنساخَ والجلبَ بعد فشلٍ عابر [NET-01]،
ويرفض شجرةً على غير الإيداع المثبَّت وتثبيتًا ليس إيداعًا كاملًا، و`--check` يفحص الشجرةَ بلا شبكة [PIN-01].

منقولةٌ من نقطة الدخول [TST-04]، ومعها مُشغِّلُها `_net_prepare_run`، وصارت كتلةُ `SKIP_SOURCE` من build.sh تُشغَّل
ولا يُطابَق نصُّها. والإيداعان المزيَّفان في المساعد _pin.py،
تستورده هذه الوحدةُ ومرآةُ prepare.ps1. يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module build.prepare_sh` (ثوانٍ)،
و`--where build/prepare.sh` يسردها.
"""
import os
import re

from lint_checks._framework import BUILD, _bash, _read, check
from lint_checks._pin import _PIN_MOVED, _PIN_SHA
from lint_checks._sh import _posix


def _net_prepare_run(fails, existing, head=_PIN_SHA, commit=_PIN_SHA, stale=_PIN_SHA, args="", out=False,
                     upstream_text=None, nojq=False):
    """⇒ (رمزُ الخروج، عددُ استدعاءات git، ثواني الانتظار[، الخرج]) لنسخةٍ من `prepare.sh` في جذرٍ
    مؤقّت (لا يمسّ `.upstream` الحقيقيّ)، و`git` مزيَّفٌ في PATH يفشل أوّلَ `fails` مرّة، و`sleep` لا ينتظر.

    و`git` المزيَّفُ **صارمٌ وذو حال** [PIN-01]: يجيب `git -C <…/.upstream> rev-parse HEAD` وحدَها
    — لا إيداعًا مسمًّى ولا دليلًا آخر — بما في `.git/fakehead`، ولا يعدّها نداءَ شبكة. والشجرةُ
    الموجودةُ تبدأ على `stale`، والاستنساخُ و`checkout` ينقلانها إلى `head`؛ فالفحصُ قبل المزامنة
    يرى `stale` لا ما يُبنى. وجلبُ وسمٍ نُقل بلا `+` يُرفض كما يرفضه git الحقيقيّ. و`commit` هو
    المثبَّتُ في upstream.json (أو `upstream_text` الملفُّ كلُّه)، و`args` وسيطُ السكربت. و`nojq`
    يُخفي jq بـ`BASH_ENV` فيجري التحليلُ الاحتياطيّ ولو كان jq على العدّاء."""
    import shutil
    import subprocess
    import tempfile as _tf
    bash = _bash()
    assert bash, "لا bash لتشغيل prepare.sh [NET-01]"
    with _tf.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, "build"))
        shutil.copy(os.path.join(BUILD, "prepare.sh"), os.path.join(d, "build", "prepare.sh"))
        with open(os.path.join(d, "upstream.json"), "w", encoding="utf-8") as fh:
            fh.write(upstream_text if upstream_text is not None else
                     '{"vscodium": {"repo": "https://example.invalid/r", "tag": "1.0", "commit": "%s"}}\n' % commit)
        if existing:
            os.makedirs(os.path.join(d, ".upstream", ".git"))
            with open(os.path.join(d, ".upstream", ".git", "fakehead"), "w", encoding="utf-8", newline="\n") as fh:
                fh.write(stale + "\n")
        fake = os.path.join(d, "fakebin")
        os.makedirs(fake)
        cnt = _posix(os.path.join(d, "count"))
        with open(os.path.join(fake, "git"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write('#!/usr/bin/env bash\n'
                     'if [ "$3" = rev-parse ]; then\n'
                     '  case "$2" in */.upstream) ;; *) exit 128 ;; esac\n'
                     '  [ "$#" -eq 4 ] && [ "$1" = -C ] && [ "$4" = HEAD ] && [ -f "$2/.git/fakehead" ] '
                     '&& { cat "$2/.git/fakehead"; exit 0; }\n'
                     '  exit 128\n'
                     'fi\n'
                     'n=$(( $(cat "%s" 2>/dev/null || echo 0) + 1 )); echo "$n" > "%s"\n'
                     '[ "$n" -le %d ] && exit 128\n'
                     '[ "$3" = fetch ] && case "${@: -1}" in +*) ;; '
                     '*) [ "$(cat "$2/.git/fakehead")" = "%s" ] || exit 1 ;; esac\n'
                     '[ "$1" = clone ] && { mkdir -p "${@: -1}/.git"; echo "%s" > "${@: -1}/.git/fakehead"; }\n'
                     '[ "$3" = checkout ] && echo "%s" > "$2/.git/fakehead"\n'
                     'exit 0\n' % (cnt, cnt, fails, head, head, head))
        slept = _posix(os.path.join(d, "slept"))
        with open(os.path.join(fake, "sleep"), "w", encoding="utf-8", newline="\n") as fh:
            fh.write('#!/usr/bin/env bash\necho $(( $(cat "%s" 2>/dev/null || echo 0) + $1 )) > "%s"\n' % (slept, slept))
        for f in ("git", "sleep"):
            os.chmod(os.path.join(fake, f), 0o755)
        env = ""
        if nojq:
            benv = os.path.join(d, "nojq.sh")
            with open(benv, "w", encoding="utf-8", newline="\n") as fh:
                fh.write('command() { if [ "$1" = -v ] && [ "$2" = jq ]; then return 1; fi; builtin command "$@"; }\n')
            env = 'export BASH_ENV="%s"; ' % _posix(benv)
        cmd = '%sexport PATH="%s:$PATH"; bash "%s/build/prepare.sh" %s' % (env, _posix(fake), _posix(d), args)
        r = subprocess.run([bash, "-c", cmd], capture_output=True, timeout=60)
        vals = []
        for name in ("count", "slept"):
            try:
                with open(os.path.join(d, name), encoding="utf-8") as fh:
                    vals.append(int(fh.read().strip()))
            except (OSError, ValueError):
                vals.append(0)
    res = (r.returncode,) + tuple(vals)   # رمزُ الخروج، ونداءاتُ git، وثواني الانتظار
    return res + ((r.stdout + r.stderr).decode("utf-8", "replace"),) if out else res


@check("prepare.sh يعيد الاستنساخَ والجلبَ بعد فشلٍ عابر، والفشلُ الأخيرُ يُسقط [NET-01]",
       subject="build/prepare.sh")
def _prepare_sh_retry_behaviour():
    """استنساخٌ يفشل مرّتين ثمّ ينجح ⇒ صفرٌ بعد ثلاث؛ ويفشل دائمًا ⇒ غيرُ صفريٍّ بعد أربع. وشجرةٌ
    موجودة: جلبٌ يفشل مرّةً ثمّ ينجح ثمّ `checkout` ⇒ صفرٌ بعد ثلاثة استدعاءات."""
    rc, calls, slept = _net_prepare_run(2, existing=False)
    assert rc == 0 and calls == 3, "استنساخٌ يفشل مرّتين ⇒ خروجٌ %d بعد %d، والمطلوب 0 بعد 3 [NET-01]" % (rc, calls)
    assert slept == 90, "prepare.sh: انتظارٌ %d ثانيةً بين فشلَين ونجاح، والمطلوب 30+60 — إعادةٌ فوريّة لا تنفع مع 429 [NET-01]" % slept
    rc, calls, slept = _net_prepare_run(99, existing=False)
    assert rc != 0 and calls == 4, "استنساخٌ يفشل دائمًا ⇒ خروجٌ %d بعد %d، والمطلوب غيرُ صفريٍّ بعد 4 [NET-01]" % (rc, calls)
    # ‏غيرُ الصفر وحدَه لا يكفي: فشلٌ أخيرٌ يُبلَّغ نجاحًا يمضي إلى `check_pin` فيسقط هناك بـ128 من git، والخروجُ
    # ‏غيرُ صفريٍّ كذلك. فالمطلوب 1 بعينه، رمزُ `net_retry` نفسِه — وهذا يفترض أنّ git المزيَّف في `_net_prepare_run`
    # ‏يخرج بغير 1 (‏128)؛ إن صار يخرج بـ1 عاد net-prepare-last-not-fatal حيًّا.
    assert rc == 1, ("استنساخٌ يفشل دائمًا ⇒ خروجٌ %d لا 1 — مضى السكربتُ بعد الفشل الأخير إلى خطوةٍ تالية "
                     "فسقط فيها، والفشلُ الأخيرُ يُسقط بنفسه [NET-01]" % rc)
    assert slept == 180, "prepare.sh: انتظارٌ %d ثانيةً قبل الفشل الأخير، والمطلوب 30+60+90 [NET-01]" % slept
    rc, calls, slept = _net_prepare_run(1, existing=True)
    assert rc == 0 and calls == 3, "جلبٌ يفشل مرّةً في شجرةٍ موجودة ⇒ خروجٌ %d بعد %d، والمطلوب 0 بعد 3 [NET-01]" % (rc, calls)
    assert slept == 30, "prepare.sh: انتظارٌ %d ثانيةً بعد جلبٍ فشل مرّة، والمطلوب 30 [NET-01]" % slept


@check("prepare.sh يرفض شجرةً على غير الإيداع المثبَّت، وتثبيتًا ليس إيداعًا كاملًا [PIN-01]",
       subject="build/prepare.sh")
def _prepare_sh_pinned_commit():
    """الوسمُ اسمٌ يمكن نقلُه: شجرةٌ صارت بعد المزامنة على غير المثبَّت ⇒ فشلٌ برسالة [PIN-01]، في
    الاستنساخ وفي تحديث شجرةٍ موجودة. وشجرةٌ قديمةٌ تُنقل إلى المثبَّت ⇒ نجاح (الفحصُ بعد المزامنة لا
    قبلها). وتثبيتٌ غائبٌ أو مختصَرٌ أو بحروفٍ كبيرة أو بحرفٍ زائد ⇒ فشلٌ قبل أيّ نداءٍ للشبكة."""
    for existing in (False, True):
        rc, _, _, o = _net_prepare_run(0, existing=existing, head=_PIN_MOVED, out=True)
        assert rc != 0 and "[PIN-01]" in o, (
            "وسمٌ يشير إلى إيداعٍ غيرِ المثبَّت ⇒ خروجٌ %d (شجرةٌ موجودة=%s)، والمطلوب فشلٌ برسالة [PIN-01]: %s"
            % (rc, existing, o[-200:]))
    rc, _, _, o = _net_prepare_run(0, existing=False, out=True)
    assert rc == 0, "الشجرةُ على الإيداع المثبَّت ⇒ خروجٌ %d، والمطلوب 0 [PIN-01]: %s" % (rc, o[-200:])
    rc, _, _, o = _net_prepare_run(0, existing=True, stale=_PIN_MOVED, out=True)
    assert rc == 0, ("شجرةٌ قديمةٌ تُنقل إلى الإيداع المثبَّت ⇒ خروجٌ %d، والمطلوب 0 — الفحصُ يرى الشجرةَ "
                     "قبل المزامنة [PIN-01]: %s" % (rc, o[-200:]))
    for bad in ("", _PIN_SHA[:12], _PIN_SHA.upper(), _PIN_SHA + "0"):
        rc, calls, _ = _net_prepare_run(0, existing=False, head=bad, commit=bad)
        assert rc != 0 and calls == 0, ("vscodium.commit=%r ⇒ خروجٌ %d بعد %d نداء، والمطلوب فشلٌ قبل الشبكة — "
                                        "تثبيتٌ ليس إيداعًا كاملًا يمرّ فحصَ الصيغة [PIN-01]" % (bad, rc, calls))
    # بلا jq: ‏`commit` في vscode وفي vscodium، وvscode أوّلًا — يُقرأ ما في vscodium وحدَه.
    two = ('{\n  "vscode": {\n    "commit": "%s"\n  },\n  "vscodium": {\n    "repo": "https://example.invalid/r",\n'
           '    "tag": "1.0",\n    "_note": "x^{commit}"%s\n  }\n}\n')   # ‏`}` داخل قيمةٍ لا يُنهي الكتلة
    rc, _, _, o = _net_prepare_run(0, existing=False, head=_PIN_MOVED, nojq=True, out=True,
                                   upstream_text=two % (_PIN_SHA, ',\n    "commit": "%s"' % _PIN_MOVED))
    assert rc == 0, ("بلا jq: قُرئ commit من كتلة vscode لا vscodium ⇒ خروجٌ %d، والمطلوب 0 — "
                     "التحليلُ الاحتياطيّ لا يقتصر على كتلة الكائن [PIN-01]: %s" % (rc, o[-200:]))
    rc, calls, _ = _net_prepare_run(0, existing=False, nojq=True, upstream_text=two % (_PIN_SHA, ""))
    assert rc != 0 and calls == 0, ("بلا jq: vscodium بلا commit وvscode به ⇒ خروجٌ %d بعد %d نداء، والمطلوب "
                                    "فشلٌ قبل الشبكة — التحليلُ الاحتياطيّ لا يقتصر على كتلة الكائن [PIN-01]" % (rc, calls))


def _prepare_block_run(block, skip, tree, fail=False):
    """⇒ (رمزُ الخروج، نداءاتُ prepare.sh بوسائطها) لكتلةٍ من build.sh تحت `set -euo pipefail`، و`bash` فيها دالّةٌ
    تطبع ما نودي به (وتفشل مع `fail`)، والشجرةُ موجودةٌ أو غائبة."""
    import subprocess
    import tempfile as _tf
    bash = _bash()
    assert bash, "لا bash لتشغيل كتلة SKIP_SOURCE من build.sh [PIN-01]"
    with _tf.TemporaryDirectory() as d:
        if tree:
            os.makedirs(os.path.join(d, "up", ".git"))
        sp = os.path.join(d, "s.sh")
        with open(sp, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("set -euo pipefail\nROOT=/r\nUP=\"$1/up\"\nlog() { :; }\n"
                     'bash() { echo "CALL ${*#/r/build/}"; return %d; }\n' % (1 if fail else 0) + block + "\n")
        env = {k: v for k, v in os.environ.items() if k != "SKIP_SOURCE"}
        if skip:
            env["SKIP_SOURCE"] = "yes"
        r = subprocess.run([bash, sp.replace("\\", "/"), d.replace("\\", "/")], env=env, capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
    return r.returncode, re.findall(r"^CALL (.*?)\s*$", r.stdout, re.M)


@check("prepare.sh --check يفحص الشجرةَ الموجودة بلا شبكة، وbuild.sh يناديه حين يتخطّى التحضير [PIN-01]",
       subject="build/prepare.sh", reads=["build/build.sh"])
def _prepare_sh_check_mode():
    """‏`SKIP_SOURCE=yes` يعيد شجرةً موجودةً بلا استنساخ: بلا هذا الطريق لا يُسأل إيداعُها أصلًا."""
    rc, calls, _, o = _net_prepare_run(0, existing=True, stale=_PIN_SHA, args="--check", out=True)
    assert rc == 0 and calls == 0, "‏--check على الإيداع المثبَّت ⇒ خروجٌ %d بعد %d نداء، والمطلوب 0 بلا شبكة: %s" % (
        rc, calls, o[-200:])
    rc, calls, _, o = _net_prepare_run(0, existing=True, stale=_PIN_MOVED, args="--check", out=True)
    assert rc != 0 and calls == 0 and "[PIN-01]" in o, (
        "‏--check على إيداعٍ غيرِ المثبَّت ⇒ خروجٌ %d بعد %d نداء، والمطلوب فشلٌ برسالة [PIN-01] بلا شبكة: %s"
        % (rc, calls, o[-200:]))
    rc, calls, _ = _net_prepare_run(0, existing=False, args="--check")
    assert rc != 0 and calls == 0, "‏--check بلا شجرة ⇒ خروجٌ %d بعد %d نداء، والمطلوب فشلٌ بلا شبكة" % (rc, calls)
    for bad in ("--chek", "--check junk"):
        rc, calls, _ = _net_prepare_run(0, existing=True, args=bad)
        assert rc == 2 and calls == 0, ("prepare.sh %s ⇒ خروجٌ %d بعد %d نداء، والمطلوب 2 بلا شبكة — وسيطٌ خاطئٌ "
                                        "يمضي إلى تحضيرٍ كامل [PIN-01]" % (bad, rc, calls))
    # ‏تُشغَّل الكتلةُ ولا يُطابَق نصُّها: شرطٌ معكوسٌ أو `[ … ]` بدل `[[ … ]]` صياغةٌ أخرى للحكم نفسِه.
    b = _read(os.path.join(BUILD, "build.sh"))
    blk = next((x for x in re.findall(r"^if .*?^fi$", b, re.M | re.S) if "build/prepare.sh" in x), None)
    assert blk, ("build.sh بلا كتلة SKIP_SOURCE التي تنادي prepare.sh؛ وإن نُقل النداءُ عمدًا إلى غير كتلة `if … fi` "
                 "فحدِّث الاستخراجَ في tests/static/lint_checks/build/prepare_sh.py [PIN-01]")
    rc, calls = _prepare_block_run(blk, skip=True, tree=True)
    rc_bad, calls_bad = _prepare_block_run(blk, skip=True, tree=True, fail=True)
    assert rc == 0 and calls == ["prepare.sh --check"] and rc_bad != 0, (
        "build.sh يتخطّى prepare.sh مع SKIP_SOURCE=yes ولا ينادي prepare.sh --check أو يبتلع فشلَه: نداءاتُه %s (خروج %d)، "
        "ومع فشل prepare.sh نداءاتُه %s (خروج %d)، والمطلوب --check وحدَه وأن يُسقط فشلُه البناء — وإلّا بُنيت شجرةٌ على غير "
        "الإيداع المثبَّت [PIN-01]" % (calls, rc, calls_bad, rc_bad))
    rc, calls = _prepare_block_run(blk, skip=False, tree=True)
    assert rc == 0 and calls == ["prepare.sh"], (
        "build.sh بلا SKIP_SOURCE ⇒ نداءاتُه %s (خروج %d)، والمطلوب prepare.sh كاملًا [PIN-01]" % (calls, rc))
    rc, calls = _prepare_block_run(blk, skip=True, tree=False)
    assert rc == 0 and calls == ["prepare.sh"], (
        "build.sh مع SKIP_SOURCE=yes بلا شجرة ⇒ نداءاتُه %s (خروج %d)، والمطلوب prepare.sh كاملًا [PIN-01]" % (calls, rc))
