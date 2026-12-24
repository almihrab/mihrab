# -*- coding: utf-8 -*-
"""فحصُ `build/patch_github_auth_halo.py` [BR-08]: المرقِّعُ في الخطّة، ويلوّن في لقطة ورقة صفحة GitHub الهالةَ بتيل القوس
(لونِ خطّ شعار الصفحة) ويضيف تقليلَ الحركة، ولونُ الروابط من سمتَي محراب بتباينٍ ‎4.5:1‎ على خلفيّتَي الصفحة، وتشغيلُه
الثاني لا يغيّر شيئًا.

منقولٌ من نقطة الدخول [TST-04]، وزيد فيه تشغيلُ links() على سمتين لونُ روابطهما غيرُ صالحٍ وغائب. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_github_auth_halo` (ثوانٍ)،
و`--where build/patch_github_auth_halo.py` يسرده.
"""
import json
import os
import re
import subprocess
import sys

from lint_checks._auth_pages import (_GITHUB_HALO_EXTRA, _GITHUB_HALO_PATCHER, _GITHUB_HALO_TARGET, _GITHUB_HALO_VSCODE,
                                     _github_halo_module, _github_links)
from lint_checks._contrast import _contrast
from lint_checks._framework import B, M, ROOT, _read, check


# ── هالةُ صفحة دخول GitHub [BR-08] (من نقطة الدخول)
def _github_halo_errors(patched):
    """أخطاءُ ورقةٍ مرقَّعة: لونا هالة VS Code غائبان، والمتغيّراتُ الثمانية بتيل القوس، وقاعدةُ تقليل الحركة حاضرة."""
    errs = []
    css = re.sub(r"\s+", " ", patched)
    left = _GITHUB_HALO_VSCODE.search(css)
    if left:
        errs.append(f"لونُ هالة VS Code «{left.group(0)}» باقٍ")
    h = B.BRANDING_GITHUB_AUTH_HALO
    teal = ", ".join(str(int(h[i:i + 2], 16)) for i in (1, 3, 5))
    for p in ("", "insiders-"):
        for n in (0, 50, 70, 100):
            got = len(re.findall(rf"--vscode-{p}filter-{n}: drop-shadow\([^;()]*rgba\({re.escape(teal)},", css))
            if got != 1:
                errs.append(f"--vscode-{p}filter-{n} بتيل القوس ‏rgba({teal}, …): {got} لا 1")
    if not re.search(r"@media \(prefers-reduced-motion: reduce\) \{ \.vscode-icon \{ animation: none; "
                     r"filter: var\(--vscode-filter-100\); \} \}", css):
        errs.append("لا قاعدةَ prefers-reduced-motion تُوقف الحركةَ وتُبقي الهالةَ كاملة")
    got = re.findall(r"--vscode-textLink-foreground: (#[0-9A-Fa-f]{6});", css)
    if [g.upper() for g in got] != [c.upper() for c in _github_links()]:
        errs.append(f"لونُ الروابط {got} ≠ روابطُ سمتَي محراب (الداكنة ثمّ الفاتحة) {_github_links()}")
    if not re.search(r"(?:^|\}) ?a \{ text-decoration: underline;", css):
        errs.append("الروابطُ بلا خطٍّ تحتها")
    return errs


@check("هالةُ صفحة دخول GitHub [BR-08]: المرقِّعُ في الخطّة، ويلوّن في اللقطة الهالةَ بتيل القوس ويضيف تقليلَ الحركة، ومرّتين كمرّة",
       subject="build/patch_github_auth_halo.py", reads=["patches/manifest.py", "assets/branding/manifest.py", "tests/bundle/check_injected.py",
              "assets/branding/workbench/mihrab-appicon.svg", "extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "tests/apply/snapshot/extensions/github-authentication/media/auth.css"])
def _github_halo_wired():
    import tempfile
    step = ("patcher", _GITHUB_HALO_PATCHER, _GITHUB_HALO_TARGET)
    assert step in list(M.APPLY_STEPS), f"لا خطوةَ {step} في APPLY_STEPS — هالةُ صفحة GitHub بأزرق VS Code [BR-08]"
    mod = _github_halo_module()
    # الهالةُ امتدادُ القوس: لونُها لونُ خطِّ الشعار الذي تحيط به (‏code-icon.svg في الصفحة).
    logo_src = [s_ for s_, d in B.BRANDING_AUTH_ASSETS if d.endswith("/code-icon.svg")]
    assert len(logo_src) == 1, f"لا صفَّ code-icon.svg واحدًا في BRANDING_AUTH_ASSETS: {logo_src}"
    strokes = {c.upper() for c in re.findall(r'stroke="(#[0-9A-Fa-f]{6})"', _read(os.path.join(ROOT, *logo_src[0].split("/"))))}
    assert B.BRANDING_GITHUB_AUTH_HALO.upper() in strokes, (
        f"BRANDING_GITHUB_AUTH_HALO ({B.BRANDING_GITHUB_AUTH_HALO}) ليس لونَ خطِّ شعار الصفحة {logo_src[0]} "
        f"{sorted(strokes)} — هالةٌ بلونٍ ثانٍ حول القوس")
    assert mod.halo() == B.BRANDING_GITHUB_AUTH_HALO, f"المرقِّعُ لا يقرأ اللونَ من BRANDING_GITHUB_AUTH_HALO ({mod.halo()})"
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_GITHUB_HALO_TARGET.split("/")))
    # لونُ روابط السمة على خلفيّة الصفحة نفسِها (داكنةُ ‎:root‎ ثمّ فاتحةُ ‎prefers-color-scheme: light‎): ‎4.5:1‎ لنصّ الرابط.
    bgs = re.findall(r"--vscode-editor-background: (#[0-9A-Fa-f]{6});", snap)
    assert len(bgs) == 2, f"خلفيّتا صفحة GitHub (داكنةٌ وفاتحة) في اللقطة: {bgs} — تغيّرت ورقةُ المنبع؟"
    for (scheme, link), bg in zip(zip(("الداكنة", "الفاتحة"), _github_links()), bgs):
        assert _contrast(link, bg) >= 4.5, (
            f"رابطُ السمة {scheme} {link} على خلفيّة الصفحة {bg}: ‎{_contrast(link, bg):.2f}:1‎ دون ‎4.5:1‎ [WCAG 1.4.3]")
    assert list(mod.links()) == _github_links(), f"المرقِّعُ لا يقرأ لونَ الروابط من سمتَي محراب ({mod.links()})"
    assert _github_halo_errors(snap), "اللقطةُ نفسُها تجتاز فحصَ الورقة المرقَّعة — الفحصُ لا يعضّ"
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "auth.css")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(snap)
        texts = []
        for _ in range(2):
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, _GITHUB_HALO_PATCHER), path],
                               capture_output=True)
            assert r.returncode == 0, (
                f"{_GITHUB_HALO_PATCHER} فشل على اللقطة: {r.stderr.decode('utf-8', 'replace')[:200]}")
            texts.append(_read(path))
    errs = _github_halo_errors(texts[0])
    assert not errs, "ورقةُ GitHub المرقَّعة [BR-08]: " + " · ".join(errs)
    assert texts[0] == texts[1], f"{_GITHUB_HALO_PATCHER} غيّر الورقةَ في تشغيله الثاني — ليس idempotent"
    # ما لم يُقرأ لا يُرقَّع: متغيّرٌ غائبٌ أو مكرّر، أو قاعدةُ تقليل حركةٍ سلفًا، تُفشل المرقِّعَ لا تُرقِّع نصفَها.
    first = re.search(r"\t--vscode-filter-50:[^\n]*\n", snap).group(0)
    for label, broken in (("متغيّرٌ غائب", snap.replace(first, "", 1)),
                          ("متغيّرٌ مكرّر", snap.replace(first, first + first, 1)),
                          ("متغيّرٌ لا نعرفه", snap.replace(first, first + first.replace("filter-50", "filter-25"), 1)),
                          ("بلا .vscode-icon", snap.replace(".vscode-icon {", ".code-icon {", 1)),
                          ("تقليلُ حركةٍ سلفًا", snap + "\n@media (prefers-reduced-motion: reduce) {}\n"),
                          ("قاعدةٌ مضافة بأزرق VS Code", snap + _GITHUB_HALO_EXTRA),
                          ("لونُ روابطٍ آخرُ في المنبع", snap.replace("--vscode-textLink-foreground: #4daafc;",
                                                                    "--vscode-textLink-foreground: #3794ff;", 1)),
                          ("لونُ روابطٍ مكرّر", snap.replace("--vscode-textLink-foreground: #005FB8;",
                                                             "--vscode-textLink-foreground: #005FB8;\n\t\t"
                                                             "--vscode-textLink-foreground: #005FB8;", 1))):
        assert broken != snap, f"حالةُ «{label}» لم تغيّر اللقطة — تغيّرت الورقةُ في المنبع؟"
        _t, err = mod.patch(broken)
        assert err, f"{_GITHUB_HALO_PATCHER} يرقّع ورقةً فيها «{label}» بدل أن يفشل"
    # اللونُ من halo() لا ثابتٌ في المرقِّع: لونٌ آخر صالحٌ يبلغ المتغيّراتِ الثمانية، ولونٌ ليس ‎#RRGGBB‎ يُفشله.
    saved = mod.halo
    try:
        mod.halo = lambda: "#123456"
        other, err = mod.patch(snap)
        mod.halo = lambda: "teal"
        _t, bad = mod.patch(snap)
    finally:
        mod.halo = saved
    assert not err and other.count("rgba(18, 52, 86,") == 8, (
        f"{_GITHUB_HALO_PATCHER} لا يقرأ اللونَ من halo(): ‎#123456‎ بلغ {other.count('rgba(18, 52, 86,')} متغيّرًا لا 8 ({err})")
    assert bad, f"{_GITHUB_HALO_PATCHER} يقبل لونًا ليس ‎#RRGGBB‎ بدل أن يفشل"
    # لونُ الروابط من links() لا ثابتٌ في المرقِّع: لونان آخران يبلغان الإعلانين بترتيبهما، وقيمةٌ ليست ‎#RRGGBB‎ تُفشله.
    saved = mod.links
    try:
        mod.links = lambda: ("#123456", "#654321")
        other, err = mod.patch(snap)
        mod.links = lambda: ("#123456", None)
        _t, bad = mod.patch(snap)
    finally:
        mod.links = saved
    got = re.findall(r"--vscode-textLink-foreground: (#[0-9A-Fa-f]{6});", other)
    assert not err and got == ["#123456", "#654321"], (
        f"{_GITHUB_HALO_PATCHER} لا يقرأ لونَ الروابط من links() بترتيبه (الداكن ثمّ الفاتح): {got} ({err})")
    assert bad, f"{_GITHUB_HALO_PATCHER} يقبل لونَ روابطٍ ليس ‎#RRGGBB‎ بدل أن يفشل"
    # و‏links() نفسُها لا بديلُها: سمةٌ لونُ روابطها ليس ‎#RRGGBB‎ أو غائبٌ تعطي None، فيفشل المرقِّع.
    saved = mod.ROOT
    with tempfile.TemporaryDirectory() as d:
        for rel, colors in zip(mod.THEMES, ({"textLink.foreground": "teal"}, {})):
            p = os.path.join(d, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                json.dump({"colors": colors}, f)
        try:
            mod.ROOT = d
            got = mod.links()
        finally:
            mod.ROOT = saved
    assert got == (None, None), (
        f"links() في {_GITHUB_HALO_PATCHER} تعيد {got} لسمتين لونُ روابطهما «teal» وغائب، لا (None, None) — "
        "فيُكتب في صفحة دخول GitHub لونُ روابطَ غيرُ صالحٍ بدل أن يفشل المرقِّع [BR-08]")
    inj = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    assert re.search(r"^@check\(.*\)\ndef _github_auth_halo_shipped\(\):", inj, re.M), \
        "لا شاهدَ L2 لهالة صفحة GitHub في tests/bundle/check_injected.py [BR-08]"
