# -*- coding: utf-8 -*-
"""فحوصُ ‏`build/prepare.ps1`، محضِّرِ شجرة VSCodium على ويندوز: يرفض شجرةً على غير الإيداع المثبَّت وتثبيتًا ليس
إيداعًا كاملًا [PIN-01]، ويعيد الاستنساخَ بعد فشلٍ عابر ويرمي بعد الأخير [NET-01].

منقولةٌ من نقطة الدخول [TST-04]، ومعها مُشغِّلاها، وصار فحصُ الإيداع يُقاس بعد آخرِ استنساخٍ ومزامنة لا أوّلِهما. والإيداعان المزيَّفان في المساعد _pin.py.
تحتاج PowerShell: بدونها تتخطّى محلّيًّا بإعلان، وفي CI غيابُها أحمر. يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module build.prepare_ps1` (ثوانٍ)،
و`--where build/prepare.ps1` يسردها.
"""
import os
import re

from lint_checks._framework import BUILD, _read, check
from lint_checks._pin import _PIN_MOVED, _PIN_SHA


_PS1_PIN_FORMAT_CASES = (("", True), (_PIN_SHA[:12], True), (_PIN_SHA.upper(), True), (_PIN_SHA + "0", True),
                         (_PIN_SHA + "\n", True), (_PIN_SHA, False))


def _pin_ps1_run(head):
    """⇒ (هل رمت `Assert-PinnedCommit` و`git rev-parse` يعيد `head`، [هل رمت `Assert-PinFormat` لكلّ
    حالةٍ في `_PS1_PIN_FORMAT_CASES`])؛ أو None إن لم توجد PowerShell. الدالّتان مستخرَجتان من
    `prepare.ps1`، و`git` دالّةٌ في الجلسة (الدالّةُ تسبق البرنامجَ في PowerShell) صارمة: تجيب
    `-C x rev-parse HEAD` وحدَها، وغيرُها رمزُ خروجٍ 128."""
    import re as _re
    import shutil
    import subprocess
    import tempfile as _tf
    ps = shutil.which("pwsh") or (shutil.which("powershell") if os.name == "nt" else None)
    if not ps:
        return None
    src = _read(os.path.join(BUILD, "prepare.ps1")).replace("\r\n", "\n")   # الملفُّ CRLF في الشجرة
    fns = []
    for name in ("Assert-PinFormat", "Assert-PinnedCommit"):
        m = _re.search(r"^function %s\b.*?^}" % name, src, _re.M | _re.S)
        assert m, "prepare.ps1 بلا `function %s` [PIN-01]" % name
        fns.append(m.group(0))
    cases = "".join("try { Assert-PinFormat \"%s\"; $t = 0 } catch { $t = 1 }; Write-Output \"fmt=$t\"\n"
                    % v.replace("\n", "`n") for v, _ in _PS1_PIN_FORMAT_CASES)
    body = ("$ErrorActionPreference = 'Stop'\n" + "\n".join(fns) + "\n"
            "function git { if (($args -join ' ') -cne '-C x rev-parse HEAD') { $global:LASTEXITCODE = 128; return }; "
            "$global:LASTEXITCODE = 0; '%s' }\n"
            "try { Assert-PinnedCommit 'x' 't' '%s'; $t = 0 } catch { $t = 1 }\n"
            "Write-Output \"threw=$t\"\n" % (head, _PIN_SHA) + cases)
    with _tf.TemporaryDirectory() as d:
        sp = os.path.join(d, "t.ps1")
        with open(sp, "w", encoding="utf-8-sig", newline="\n") as fh:   # ‏BOM: PowerShell 5.1 يقرأ بلاه بترميز النظام
            fh.write(body)
        r = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", sp],
                           capture_output=True, timeout=120)
    got = _re.search(rb"threw=(\d)", r.stdout)
    fmt = _re.findall(rb"fmt=(\d)", r.stdout)
    assert got and len(fmt) == len(_PS1_PIN_FORMAT_CASES), (
        "تشغيلُ دالّتَي [PIN-01] لم يُخرج نتيجتَه: %r" % (r.stdout + r.stderr)[-300:])
    return got.group(1) == b"1", [f == b"1" for f in fmt]


@check("prepare.ps1 يرفض شجرةً على غير الإيداع المثبَّت، وتثبيتًا ليس إيداعًا كاملًا [PIN-01]",
       subject="build/prepare.ps1")
def _prepare_ps1_pinned_commit():
    """نظيرُ فحص prepare.sh: إيداعٌ مختلف ⇒ رمي، والمثبَّتُ نفسُه ⇒ لا رمي، وكلُّ صيغةٍ غيرِ إيداعٍ
    كاملٍ ⇒ رمي. والنداءان في موضعهما: فحصُ الصيغة قبل أوّل نداءِ شبكة، وفحصُ الشجرة على `$Work`
    بعد الاستنساخ والمزامنة. ومحلّيًّا بلا PowerShell يُعلَن التخطّي، وعلى CI غيابُها أحمر."""
    src = _read(os.path.join(BUILD, "prepare.ps1")).replace("\r\n", "\n")   # الملفُّ CRLF في الشجرة
    fmt_call = re.findall(r"^Assert-PinFormat \$commit$", src, re.M)
    pin_call = re.findall(r"^Assert-PinnedCommit \$Work \$tag \$commit$", src, re.M)
    assert len(fmt_call) == 1 and len(re.findall(r"^Assert-PinFormat\b", src, re.M)) == 1, (
        "prepare.ps1 لا ينادي `Assert-PinFormat $commit` مرّةً واحدة [PIN-01]")
    assert len(pin_call) == 1 and len(re.findall(r"^Assert-PinnedCommit\b", src, re.M)) == 1, (
        "prepare.ps1 لا ينادي `Assert-PinnedCommit $Work $tag $commit` مرّةً واحدة — يُقاس غيرُ شجرة المنبع [PIN-01]")
    i_fmt, i_pin = src.index(fmt_call[0]), src.index(pin_call[0])
    first_net = src.index("Invoke-NetRetry {")
    # ‏آخرُ كلٍّ منهما لا أوّلُه، وبأيّ ترتيبٍ للوسائط: استنساخٌ ثانٍ بعد الفحص يترك شجرةً لم تُفحَص.
    sync = []
    for what, pat in (("استنساخِ المنبع", r"^\s*git clone\b.*\$Work\b"), ("مزامنةِ الشجرة على الوسم", r"^\s*git -C \$Work checkout\b.*\$tag\b")):
        at = [m.start() for m in re.finditer(pat, src, re.M)]
        assert at, (f"prepare.ps1 لا يُرى فيه أمرُ {what} — فلا يُعرف أنّ فحصَ الإيداع بعده؛ وإن تغيّرت صيغتُه عمدًا "
                    "فحدِّث النمطَ في tests/static/lint_checks/build/prepare_ps1.py [PIN-01]")
        sync.append(at[-1])
    assert i_fmt < first_net, "prepare.ps1 يفحص صيغةَ التثبيت بعد نداء الشبكة لا قبله [PIN-01]"
    assert i_pin > max(sync), "prepare.ps1 يفحص إيداعَ الشجرة قبل الاستنساخ أو المزامنة — يرى الشجرةَ القديمة [PIN-01]"
    assert '"+refs/tags/${tag}:refs/tags/${tag}"' in src, (
        "prepare.ps1 يجلب الوسمَ بلا `+`: وسمٌ نُقل يُرفض جلبُه فتنتهي الإعادةُ بخطأ شبكةٍ كاذب لا برسالة [PIN-01]")
    r = _pin_ps1_run(_PIN_MOVED)
    if r is None:
        assert os.environ.get("GITHUB_ACTIONS") != "true", "لا pwsh على عدّاء CI — prepare.ps1 لم يُقَس [PIN-01]"
        print("  ⏭️ لا PowerShell هنا — prepare.ps1 لم يُقَس [PIN-01]")
        return
    assert r[0] is True, "إيداعٌ غيرُ المثبَّت ⇒ لم ترمِ Assert-PinnedCommit [PIN-01]"
    for (v, want), threw in zip(_PS1_PIN_FORMAT_CASES, r[1]):
        assert threw == want, "Assert-PinFormat %r ⇒ رمي=%s، والمطلوب %s [PIN-01]" % (v, threw, want)
    assert _pin_ps1_run(_PIN_SHA)[0] is False, (
        "الشجرةُ على الإيداع المثبَّت ⇒ رمت Assert-PinnedCommit — لا تسأل `rev-parse HEAD` [PIN-01]")


def _net_ps1_run(fails):
    """⇒ (عددُ النداءات، هل رمى) لـ`Invoke-NetRetry` مستخرَجةً من `prepare.ps1`، بكتلةٍ تفشل أوّلَ
    `fails` مرّة و`Start-Sleep` لا ينتظر؛ أو None إن لم توجد PowerShell."""
    import re as _re
    import shutil
    import subprocess
    import tempfile as _tf
    ps = shutil.which("pwsh") or (shutil.which("powershell") if os.name == "nt" else None)
    if not ps:
        return None
    src = _read(os.path.join(BUILD, "prepare.ps1"))
    m = _re.search(r"^function Invoke-NetRetry\b.*?^}", src, _re.M | _re.S)
    assert m, "prepare.ps1 بلا `function Invoke-NetRetry` — الاستنساخُ بلا إعادة [NET-01]"
    body = ("$ErrorActionPreference = 'Stop'\n" + m.group(0) + "\n"
            "function Start-Sleep { param($Seconds) $global:s += $Seconds }\n$global:n = 0\n$global:s = 0\n"
            "try { Invoke-NetRetry { $global:n++; if ($global:n -le %d) { $global:LASTEXITCODE = 128 } "
            "else { $global:LASTEXITCODE = 0 } } 'x'; $t = 0 } catch { $t = 1 }\n"
            "Write-Output \"calls=$($global:n) threw=$t slept=$($global:s)\"\n" % fails)
    with _tf.TemporaryDirectory() as d:
        sp = os.path.join(d, "t.ps1")
        with open(sp, "w", encoding="utf-8-sig", newline="\n") as fh:   # ‏BOM: PowerShell 5.1 يقرأ بلاه بترميز النظام
            fh.write(body)
        r = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", sp],
                           capture_output=True, timeout=120)
    got = _re.search(rb"calls=(\d+) threw=(\d) slept=(\d+)", r.stdout)
    assert got, "تشغيلُ Invoke-NetRetry لم يُخرج نتيجته: %r" % (r.stdout + r.stderr)[-300:]
    return int(got.group(1)), got.group(2) == b"1", int(got.group(3))


@check("prepare.ps1 يعيد الاستنساخَ بعد فشلٍ عابر، والفشلُ الأخيرُ يرمي [NET-01]",
       subject="build/prepare.ps1")
def _prepare_ps1_retry_behaviour():
    """‏`Invoke-NetRetry` نفسُها تُشغَّل في PowerShell: فشلان ثمّ نجاحٌ ⇒ لا رميَ بعد ثلاثة نداءات؛
    وفشلٌ دائم ⇒ رميٌ بعد أربعة. وأمرُ git لا يرمي في PowerShell، فدالّةٌ لا تسأل `$LASTEXITCODE`
    تمضي «جاهزةً» بعد استنساخٍ فشل. صورُ GitHub (لينكس وويندوز) تحمل pwsh، فغيابُها في CI أحمر؛
    ومحلّيًّا يُعلَن التخطّي ولا يمرّ صامتًا."""
    r = _net_ps1_run(2)
    if r is None:
        assert os.environ.get("GITHUB_ACTIONS") != "true", "لا pwsh على عدّاء CI — prepare.ps1 لم يُقَس [NET-01]"
        print("  ⏭️ لا PowerShell هنا — prepare.ps1 لم يُقَس [NET-01]")
        return
    assert r[:2] == (3, False), "فشلان ثمّ نجاح ⇒ %d نداءً ورميٌ=%s، والمطلوب 3 بلا رمي [NET-01]" % r[:2]
    assert r[2] == 90, "prepare.ps1: انتظارٌ %d ثانيةً بين فشلَين ونجاح، والمطلوب 30+60 — إعادةٌ فوريّة لا تنفع مع 429 [NET-01]" % r[2]
    r = _net_ps1_run(99)
    assert r[:2] == (4, True), "فشلٌ دائم ⇒ %d نداءً ورميٌ=%s، والمطلوب 4 ورمي [NET-01]" % r[:2]
    assert r[2] == 180, "prepare.ps1: انتظارٌ %d ثانيةً قبل الفشل الأخير، والمطلوب 30+60+90 [NET-01]" % r[2]
