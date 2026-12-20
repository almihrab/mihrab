# -*- coding: utf-8 -*-
"""فحصُ `build/patch_ms_loopback.py` [BR-08]: المرقِّعُ في الخطّة، ويبدّل في لقطة قالب الدخول شعارَ VS Code ونصَّه ورابطَه،
وتشغيلُه الثاني لا يغيّر شيئًا، ويرى فحصُ القالب الاسمَ الإنجليزيَّ إن عاد إليه (دفاعٌ ثانٍ خلف رفض المرقِّع).

منقولٌ من نقطة الدخول، وزيدت فيه حالةُ الدفاع الثاني [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_ms_loopback` (ثوانٍ)،
و`--where build/patch_ms_loopback.py` يسرده.
"""
import os
import re
import subprocess
import sys

from lint_checks._auth_pages import _MS_LOOPBACK_PATCHER, _MS_LOOPBACK_TARGET, _ms_loopback_module
from lint_checks._framework import B, M, ROOT, _product, _read, _urls_mod, check


# ── صفحةُ دخول Microsoft [BR-08] (من نقطة الدخول)
_MS_LOOPBACK_VSCODE_PNG = "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAJYAAACW"


# نصُّ القالب واتّجاهُه بعد التعريب، والإنجليزيّةُ ومواضعُ اليسار في رأسه التي تغيب.
_MS_LOOPBACK_AR = ('<html lang="ar" dir="rtl">', "<title>تسجيلُ الدخول بحساب Microsoft</title>",
                   "سُجِّل دخولُك، ويمكنك إغلاقُ هذه الصفحة الآن.", "تعذّر تسجيلُ الدخول:",
                   '<div class="error-text" dir="auto" lang="en"></div>',
                   "background-position: right center;", "padding-right: 36px;", "letter-spacing: normal;")


_MS_LOOPBACK_EN = ("Microsoft Account - Sign In", "You are signed in now", "An error occurred while signing in",
                   "background-position: left center;", "padding-left: 36px;", "letter-spacing: -0.04rem;")


def _ms_loopback_errors(patched):
    """أخطاءُ قالبٍ مرقَّع: شعارُ VS Code ورابطُه ونصُّه غائبة، وقوسُ محراب واسمُه وموقعُه حاضرةٌ مرّةً واحدة."""
    import base64
    errs = []
    with open(os.path.join(ROOT, *B.BRANDING_MS_LOOPBACK_LOGO.split("/")), "rb") as f:
        uri = "data:image/svg+xml;base64," + base64.b64encode(f.read()).decode("ascii")
    site, name, loc = _urls_mod().get("site"), _product()["nameLong"], _product()["defaultLocale"]
    for bad, what in ((_MS_LOOPBACK_VSCODE_PNG, "شعارُ VS Code (‏PNG المضمَّن)"),
                      ("code.visualstudio.com", "رابطُ code.visualstudio.com"),
                      ("Visual Studio Code", "نصُّ «Visual Studio Code»")):
        if bad in patched:
            errs.append(f"{what} باقٍ في القالب المرقَّع")
    for good, what in ((f"url('{uri}')", f"قوسُ محراب ({B.BRANDING_MS_LOOPBACK_LOGO}) خلفيّةً لرابط الرأس"),
                       (f'<a class="branding" href="{site}">', f"رابطُ الرأس إلى موقع محراب ({site})")):
        if patched.count(good) != 1:
            errs.append(f"{what}: وقع {patched.count(good)} مرّةً لا مرّةً واحدة")
    if not re.search(r'<a class="branding"[^>]*>\s*' + re.escape(f'<span lang="{loc}">{name}</span>') + r"\s*</a>",
                     patched):
        errs.append(f"نصُّ رابط الرأس ليس اسمَ المنتج («{name}») في ‎<span lang=\"{loc}\">‎")
    for ar in _MS_LOOPBACK_AR:
        if patched.count(ar) != 1:
            errs.append(f"«{ar}» وقع {patched.count(ar)} مرّةً لا مرّةً واحدة")
    left = [en for en in _MS_LOOPBACK_EN if en in patched]
    if left:
        errs.append(f"نصٌّ إنجليزيٌّ أو اتّجاهٌ من اليسار باقٍ: {left}")
    return errs


@check("صفحةُ دخول Microsoft [BR-08]: المرقِّعُ في الخطّة، ويبدّل في اللقطة شعارَ VS Code ونصَّه ورابطَه، ومرّتين كمرّة",
       subject="build/patch_ms_loopback.py", reads=["patches/manifest.py", "assets/branding/manifest.py", "urls.json", "tests/bundle/check_injected.py", "product-overrides/product.json", "assets/branding/sessions/mihrab-sessions-icon.svg", "tests/apply/snapshot/extensions/microsoft-authentication/src/node/loopbackTemplate.ts"])
def _ms_loopback_wired():
    import tempfile
    step = ("patcher", _MS_LOOPBACK_PATCHER, _MS_LOOPBACK_TARGET)
    assert step in list(M.APPLY_STEPS), f"لا خطوةَ {step} في APPLY_STEPS — صفحةُ دخول Microsoft بهويّة VS Code [BR-08]"
    mod = _ms_loopback_module()
    # قوسٌ مملوءٌ لا خطّيّ: يُرسم ‎24px‎ على ‎#2C2C32‎، فخطٌّ ‎≈1.2px‎ يهبط بالتنعيم دون ‎3:1‎ [BR-08 · WCAG 1.4.11].
    logo = _read(os.path.join(ROOT, *B.BRANDING_MS_LOOPBACK_LOGO.split("/")))
    assert "stroke" not in logo and 'fill="#' in logo, (
        f"شعارُ صفحة Microsoft ({B.BRANDING_MS_LOOPBACK_LOGO}) خطّيٌّ أو بلا تعبئة — يُرسم ‎24px‎ على ‎#2C2C32‎ "
        "فيهبط خطُّه دون ‎3:1‎ [BR-08]")
    assert mod.logo() == B.BRANDING_MS_LOOPBACK_LOGO, f"المرقِّعُ لا يقرأ الشعارَ من BRANDING_MS_LOOPBACK_LOGO ({mod.logo()})"
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_MS_LOOPBACK_TARGET.split("/")))
    assert _ms_loopback_errors(snap), "اللقطةُ نفسُها تجتاز فحصَ القالب المرقَّع — الفحصُ لا يعضّ"
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "loopbackTemplate.ts")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(snap)
        texts = []
        for _ in range(2):
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, _MS_LOOPBACK_PATCHER), path],
                               capture_output=True)
            assert r.returncode == 0, (
                f"{_MS_LOOPBACK_PATCHER} فشل على اللقطة: {r.stderr.decode('utf-8', 'replace')[:200]}")
            texts.append(_read(path))
    errs = _ms_loopback_errors(texts[0])
    assert not errs, "قالبُ Microsoft المرقَّع [BR-08]: " + " · ".join(errs)
    assert texts[0] == texts[1], f"{_MS_LOOPBACK_PATCHER} غيّر القالبَ في تشغيله الثاني — ليس idempotent"
    # ‏دفاعٌ ثانٍ: المرقِّعُ يرفض الاسمَ الإنجليزيَّ قبله، فيُقاس الفرعُ هنا على قالبٍ مرقَّعٍ أُعيد إليه الاسم.
    ours = f'<span lang="{_product()["defaultLocale"]}">{_product()["nameLong"]}</span>'
    left = _ms_loopback_errors(texts[0].replace(ours, '<span lang="en">Visual Studio Code</span>', 1))
    assert any("نصُّ «Visual Studio Code» باقٍ" in e for e in left), (
        f"_ms_loopback_errors لا يرى «Visual Studio Code» باقيًا في رابط الرأس ({left[:2]})")
    # ما لم يُقرأ لا يُرقَّع: موضعٌ مكرّرٌ أو غائبٌ في قالبٍ تغيّر يُفشل المرقِّعَ لا يُرقَّع نصفُه.
    for label, broken in (("صورةٌ ثانية", snap.replace("background-size: 24px;",
                                                       "background-size: 24px;\nbackground: url('data:image/png;base64,AAAA');", 1)),
                          ("بلا رابط code.visualstudio.com", snap.replace('href="https://code.visualstudio.com/"', 'href="#"')),
                          ("نصٌّ آخرُ في الرابط", snap.replace("Visual Studio Code", "VS Code", 1)),
                          ("عنوانٌ آخر", snap.replace("Microsoft Account - Sign In", "Microsoft - Sign In", 1)),
                          ("نصٌّ إنجليزيٌّ أضافه المنبع", snap.replace(
                              '<div class="error-text"></div>',
                              '<div class="error-text"></div>\n\t\t\t<p>Please try again.</p>', 1)),
                          ("جملةٌ إنجليزيّة في السكربت", snap.replace(
                              ".textContent = error + ' - ' + description;",
                              ".textContent = 'Sign in failed: ' + error;", 1)),
                          ("جملةٌ بعلامتَي تنصيصٍ مزدوجتين", snap.replace(
                              ".textContent = error + ' - ' + description;",
                              '.textContent = "Sign in failed: " + error;', 1)),
                          ("سمةٌ مقروءة بالإنجليزيّة", snap.replace(
                              '<a class="branding" href="https://code.visualstudio.com/">',
                              '<a class="branding" href="https://code.visualstudio.com/" title="Go home">', 1))):
        assert broken != snap, f"حالةُ «{label}» لم تغيّر اللقطة — تغيّر القالبُ في المنبع؟"
        _t, err = mod.patch(broken)
        assert err, f"{_MS_LOOPBACK_PATCHER} يرقّع قالبًا فيه «{label}» بدل أن يفشل"
    # قيمةٌ تكسر القالب (نصَّ TS أو HTML) تُفشل المرقِّعَ لا الصفحةَ في المتصفّح بعد الدخول.
    for fn, value in (("name", "محراب`x"), ("name", "a${b}"), ("site", 'https://x/"><b>'), ("lang", "")):
        saved = getattr(mod, fn)
        setattr(mod, fn, lambda v=value: v)
        try:
            _t, err = mod.patch(snap)
        finally:
            setattr(mod, fn, saved)
        assert err, f"{_MS_LOOPBACK_PATCHER} يُدرج {fn}()=«{value}» في القالب بدل أن يفشل"
    inj = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    # ‏مسجَّلٌ بـ@check وبالاسم كاملًا — سلسلةٌ جزئيّة يرضيها ‎_ms_loopback_shipped_off‎ أيضًا.
    assert re.search(r"^@check\(.*\)\ndef _ms_loopback_shipped\(\):", inj, re.M), \
        "لا شاهدَ L2 لصفحة دخول Microsoft في tests/bundle/check_injected.py [BR-08]"
