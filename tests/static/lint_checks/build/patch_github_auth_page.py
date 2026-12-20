# -*- coding: utf-8 -*-
"""فحصُ `build/patch_github_auth_page.py` [BR-08]: المرقِّعُ في الخطّة، ويعرّب لقطةَ صفحة دخول GitHub من اليمين ويعزل
الاسمَ والخطأَ الخام، وتشغيلُه الثاني لا يغيّر شيئًا، وفحصُ الإنجليزيّة فيه كفحص مرقِّع صفحة Microsoft.

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_github_auth_page` (ثوانٍ)،
و`--where build/patch_github_auth_page.py` يسرده.
"""
import os
import re
import subprocess
import sys

from lint_checks._auth_pages import (_GITHUB_PAGE_PATCHER, _GITHUB_PAGE_TARGET, _MS_LOOPBACK_PATCHER, _github_page_module,
                                     _ms_loopback_module)
from lint_checks._framework import M, ROOT, _read, check


# ── صفحةُ دخول GitHub [BR-08] (من نقطة الدخول)
# النصوصُ العربيّةُ بحروفها، كلٌّ مرّةً واحدة؛ والإنجليزيّةُ المعروفة غائبة.
_GITHUB_PAGE_AR = ('<html lang="ar" dir="rtl">', "<title>تسجيلُ الدخول بحساب GitHub</title>",
                   '<h1 class="title">جارٍ فتحُ <bdi class="app-name"></bdi></h1>',
                   "ستُحوَّل إليه بعد لحظات.", '<a href="#" id="fallback-link">فافتح هذا الرابط</a>',
                   "تعذّر تسجيلُ الدخول:", '<div class="detail" dir="auto" lang="en"></div>',
                   "'سُجِّل دخولُك بنجاح.'", "'يمكنك الآن إغلاقُ هذه النافذة.'")


_GITHUB_PAGE_EN = ("Launching", "You will be redirected", "If nothing happens", "open this link",
                   "An error occurred", "You have successfully signed in", "You can now close")


def _github_page_errors(patched):
    """أخطاءُ صفحةٍ مرقَّعة: كلُّ نصٍّ عربيٍّ مرّةً واحدة، ولا نصٌّ إنجليزيٌّ معروف، والوسم."""
    errs = []
    for ar in _GITHUB_PAGE_AR:
        if patched.count(ar) != 1:
            errs.append(f"«{ar}» وقع {patched.count(ar)} مرّةً لا مرّةً واحدة")
    left = [en for en in _GITHUB_PAGE_EN if en in patched]
    if left:
        errs.append(f"نصٌّ إنجليزيٌّ باقٍ: {left}")
    if "<!-- mihrab-github-page -->" not in patched:
        errs.append("لا وسمَ المرقِّع")
    return errs


@check("صفحةُ دخول GitHub [BR-08]: المرقِّعُ في الخطّة، ويعرّب اللقطةَ من اليمين ويعزل الاسمَ والخطأَ الخام، ومرّتين كمرّة",
       subject="build/patch_github_auth_page.py", reads=["patches/manifest.py", "build/patch_ms_loopback.py", "tests/bundle/check_injected.py", "tests/apply/snapshot/extensions/github-authentication/media/index.html"])
def _github_page_wired():
    import tempfile
    step = ("patcher", _GITHUB_PAGE_PATCHER, _GITHUB_PAGE_TARGET)
    assert step in list(M.APPLY_STEPS), f"لا خطوةَ {step} في APPLY_STEPS — صفحةُ دخول GitHub إنجليزيّة [BR-08]"
    mod = _github_page_module()
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_GITHUB_PAGE_TARGET.split("/")))
    assert _github_page_errors(snap), "اللقطةُ نفسُها تجتاز فحصَ الصفحة المرقَّعة — الفحصُ لا يعضّ"
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "index.html")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(snap)
        texts = []
        for _ in range(2):
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, _GITHUB_PAGE_PATCHER), path],
                               capture_output=True)
            assert r.returncode == 0, (
                f"{_GITHUB_PAGE_PATCHER} فشل على اللقطة: {r.stderr.decode('utf-8', 'replace')[:200]}")
            texts.append(_read(path))
    errs = _github_page_errors(texts[0])
    assert not errs, "صفحةُ GitHub المرقَّعة [BR-08]: " + " · ".join(errs)
    assert texts[0] == texts[1], f"{_GITHUB_PAGE_PATCHER} غيّر الصفحةَ في تشغيله الثاني — ليس idempotent"
    # بنهايات CRLF كما بـLF: الاستبدالاتُ سطرٌ سطر، والنهاياتُ تبقى كما كانت [CRLF-01].
    crlf, err = mod.patch(snap.replace("\n", "\r\n"))
    assert not err and crlf == texts[0].replace("\n", "\r\n"), f"{_GITHUB_PAGE_PATCHER} لا يرقّع الصفحةَ بنهايات CRLF ({err})"
    # ما لم يُقرأ لا يُرقَّع: نصٌّ غائبٌ أو مكرّرٌ يُفشل المرقِّع، ونصٌّ إنجليزيٌّ أضافه المنبع يُفشله لا يُشحن.
    for label, broken in (("عنوانٌ آخر", snap.replace("GitHub Authentication - Sign In", "GitHub - Sign In", 1)),
                          ("اسمُ التطبيق في عنصرٍ آخر", snap.replace('Launching <span class="app-name"></span>',
                                                                   'Launching <b class="app-name"></b>', 1)),
                          ("حاويةُ خطأٍ ثانية", snap.replace('<div class="detail"></div>',
                                                            '<div class="detail"></div><div class="detail"></div>', 1)),
                          ("نصٌّ إنجليزيٌّ أضافه المنبع", snap.replace(
                              '<div class="detail"></div>', '<div class="detail"></div>\n<p>Please try again.</p>', 1)),
                          ("جملةٌ إنجليزيّة في السكربت", snap.replace(
                              ".textContent = error;", ".textContent = 'Sign in failed: ' + error;", 1)),
                          ("جملةٌ بعلامتَي تنصيصٍ مزدوجتين", snap.replace(
                              ".textContent = error;", '.textContent = "Sign in failed: " + error;', 1)),
                          ("جملةٌ في قالبٍ حرفيّ", snap.replace(
                              ".textContent = error;", ".textContent = `Signed in as ${appName}`;", 1)),
                          ("كلمةٌ إنجليزيّة واحدة في السكربت", snap.replace(
                              ".textContent = error;", ".textContent = 'Done';", 1)),
                          ("سمةٌ مقروءة بالإنجليزيّة", snap.replace(
                              '<img src="code-icon.svg" class="vscode-icon">',
                              '<img src="code-icon.svg" class="vscode-icon" alt="Visual Studio Code">', 1)),
                          ("سمةٌ مقروءة بعلامتَي تنصيصٍ مفردتين", snap.replace(
                              '<img src="code-icon.svg" class="vscode-icon">',
                              "<img src='code-icon.svg' class='vscode-icon' alt='Logo'>", 1))):
        assert broken != snap, f"حالةُ «{label}» لم تغيّر اللقطة — تغيّرت الصفحةُ في المنبع؟"
        _t, err = mod.patch(broken)
        assert err, f"{_GITHUB_PAGE_PATCHER} يرقّع صفحةً فيها «{label}» بدل أن يفشل"
    # ما يُسمح به يبقى: اسمُ العلم «GitHub» في النصّ، ومحدِّداتُ CSS وتعليقاتُ السكربت الإنجليزيّة ليست نصًّا.
    assert not mod.english_left(texts[0]), f"english_left يعدّ في الصفحة المرقَّعة: {mod.english_left(texts[0])}"
    # فحصُ الإنجليزيّة نسخةٌ واحدة في المرقِّعين (الدالّةُ وأنماطُها): توسيعُ واحدٍ يُلزم الآخر.
    import inspect
    ms = _ms_loopback_module()
    apart = [n for n in ("SENTENCE", "WORD", "STRING", "ATTRS") if getattr(mod, n).pattern != getattr(ms, n).pattern]
    if inspect.getsource(mod.english_left) != inspect.getsource(ms.english_left):
        apart.append("english_left")
    assert not apart, (f"فحصُ الإنجليزيّة يختلف بين {_GITHUB_PAGE_PATCHER} و{_MS_LOOPBACK_PATCHER}: {apart} — "
                       "ما ترفضه صفحةٌ تقبله الأخرى")
    inj = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    assert re.search(r"^@check\(.*\)\ndef _github_auth_page_shipped\(\):", inj, re.M), \
        "لا شاهدَ L2 لنصّ صفحة GitHub في tests/bundle/check_injected.py [BR-08]"
