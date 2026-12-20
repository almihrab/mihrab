# -*- coding: utf-8 -*-
"""‏`tests/bundle/check_injected.py`: مِجَسّاتُ L2 لنصوص نافذة الوكلاء [BR-09] ولمؤشّر «يعمل…» [NLS-02] ولصفحات
الدخول الثلاث (قالبُ Microsoft، ونصُّ صفحة GitHub، وهالتُها) [BR-08] تعضّ على حزمٍ وهميّة — سليمةٌ تمرّ، وكلُّ عطبٍ
يُعرف يحمرّ.

الأوّلان من langpack.py، ومِجَسّاتُ صفحات الدخول الثلاث من نقطة الدخول [TST-04]؛ ومساراتُ المرقِّعات ومحمِّلاتُها في
`_auth_pages.py`، تشاركها مرايا المرقِّعات الثلاثة. ومِجَسُّ أصول الوكلاء وصفحة GitHub معًا (‏`_l2_sessions_auth_selftest`)
باقٍ في نقطة الدخول حتّى تنتقل مرآةُ الوكلاء.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module tests.bundle.check_injected` (ثانيتان)،
و`--where tests/bundle/check_injected.py` يسردها.
"""
import json
import os
import re

from lint_checks._auth_pages import (_GITHUB_HALO_EXTRA, _GITHUB_HALO_TARGET, _GITHUB_HALO_VSCODE, _GITHUB_PAGE_TARGET,
                                     _MS_LOOPBACK_TARGET, _github_halo_module, _github_links, _github_page_module,
                                     _ms_loopback_module)
from lint_checks._nls_bake import _progress_l2, _progress_write_out
from lint_checks._framework import ROOT, _read, _urls_mod, check


@check("مِجَسُّ L2 لنصوص نافذة الوكلاء يعضّ على حزمٍ وهميّة (سليمة · بلا الصوت · نصٌّ خاطئ · مفتاحٌ غائب · نصٌّ لم يُقرَّر · خريطةٌ لا تطابق) [BR-09]",
       subject="tests/bundle/check_injected.py",
       reads=["assets/branding/manifest.py"])
def _l2_agents_editor_texts_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil
    import tempfile
    from lint_checks._framework import B
    inj = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    assert re.search(r"^@check\(.*\)\ndef _agents_editor_texts_shipped\(\):", inj, re.M), \
        "لا شاهدَ L2 لنصوص نافذة الوكلاء في check_injected.py [BR-09]"
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_br09", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    rows = list(B.BRANDING_AGENTS_EDITOR_TEXTS)
    sessions = [r for r in rows if r[0].startswith("vs/sessions/")]
    voice = [r for r in rows if not r[0].startswith("vs/sessions/")]
    assert sessions and voice, "الجدولُ بلا صفوف الوكلاء أو بلا صفوف الصوت — الحالاتُ أدناه لا تقيس شيئًا"
    other = ("vs/workbench/contrib/files/browser/files.contribution", "mihrab.probe", "Open", "فتح")
    pm, pk = B.BRANDING_AGENTS_PRODUCT_TEXTS[0]
    product = (pm, pk, "Customizations synced from VS Code.", "Customizations synced from محراب.")
    fresh = ("vs/sessions/contrib/mihrab/browser/probe", "mihrab.switchToVSCode", "Switch to VS Code", "Switch to محراب")
    lower = ("vs/sessions/contrib/mihrab/browser/probe", "mihrab.slash", "Toggle (/vscode-probe)", "Toggle (/vscode-probe)")
    tmp = tempfile.mkdtemp(prefix="mihrab-br09-l2-")
    try:
        L2.APP = tmp
        out = os.path.join(tmp, "out")
        os.makedirs(out)

        def ok(cases, extra=0, english=True):
            groups = {}
            for mod, key, en, ar in cases:
                groups.setdefault(mod, []).append((key, en, ar))
            with open(os.path.join(out, "nls.keys.json"), "w", encoding="utf-8") as f:
                json.dump([[m, [k for k, _e, _a in items]] for m, items in groups.items()], f, ensure_ascii=False)
            with open(os.path.join(out, "nls.messages.json"), "w", encoding="utf-8") as f:
                json.dump([a for items in groups.values() for _k, _e, a in items] + ["x"] * extra, f, ensure_ascii=False)
            en_path = os.path.join(out, "nls.messages.en.json")
            if english:
                with open(en_path, "w", encoding="utf-8") as f:
                    json.dump([e for items in groups.values() for _k, e, _a in items] + ["x"] * extra, f,
                              ensure_ascii=False)
            elif os.path.exists(en_path):
                os.remove(en_path)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._agents_editor_texts_shipped()
                return True
            except AssertionError:
                return False

        def wrong(r):
            return (r[0], r[1], r[2], "فتح محراب")
        cases = (
            ("سليمة", True, [other] + rows, 0, True),
            ("بلا وحدتَي الصوت", True, [other] + sessions, 0, True),
            ("ومعها نصٌّ يعني المنتجَ مقرَّر", True, [other, product] + rows, 0, True),
            ("نصٌّ للوكلاء خاطئ", False, [other, wrong(sessions[0])] + sessions[1:] + voice, 0, True),
            ("نصٌّ للصوت خاطئ", False, [other] + sessions + [wrong(voice[0])] + voice[1:], 0, True),
            ("مفتاحٌ للوكلاء غائب", False, [other] + sessions[1:] + voice, 0, True),
            ("نصٌّ جديدٌ يسمّي VS Code لم يُقرَّر", False, [other, fresh] + rows, 0, True),
            ("نصٌّ جديدٌ يسمّي vscode بأحرفٍ صغيرة لم يُقرَّر", False, [other, lower] + rows, 0, True),
            ("بلا الإنجليزيّة الأصليّة", False, [other] + rows, 0, False),
            ("خريطةٌ لا تطابق المصفوفة", False, [other] + rows, 1, True),
        )
        for label, want, rows_, extra, english in cases:
            assert ok(rows_, extra, english) == want, f"مِجَسُّ L2 لنصوص نافذة الوكلاء {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لمؤشّر «يعمل…» يعضّ على حزمٍ وهميّة (سليمة · إنجليزيّةٌ باقية · مفتاحٌ جديدٌ في النطاق · «محراب mark» · "
       "«شعار محراب» · «أيقونة محراب» · نصٌّ مشترك · اسمُ الافتراض · مفتاحٌ غائب · خريطةٌ لا تطابق) [NLS-02]",
       subject="tests/bundle/check_injected.py",
       reads=["assets/branding/manifest.py"])
def _l2_progress_texts_selftest():
    import contextlib
    import io
    import shutil
    import tempfile
    from lint_checks._framework import B
    inj = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    assert re.search(r"^@check\(.*\)\ndef _progress_texts_shipped\(\):", inj, re.M), \
        "لا شاهدَ L2 لمؤشّر «يعمل…» في check_injected.py [NLS-02]"
    L2 = _progress_l2()
    label_key = "chat.progressAnimation.drawMonochromeNoIcon.label"
    good = [(m, k, B.BRANDING_PROGRESS_DEFAULT_AR if k == label_key else "نصٌّ عربيّ") for m, k, _en in
            B.BRANDING_PROGRESS_TEXTS]
    cfg = next(m for m, k, _t in good if k == label_key)
    other = ("vs/workbench/contrib/files/browser/files.contribution", "files.probe", "Open the file")

    def shared(english):
        return ("vs/workbench/contrib/chat/browser/agentHost/probe", "probe.value", "معطّل", english)

    def at(key, text):
        return [(m, k, text if k == key else t) for m, k, t in good]
    tmp = tempfile.mkdtemp(prefix="mihrab-nls02-l2-")
    try:
        L2.APP = tmp
        out = os.path.join(tmp, "out")
        os.makedirs(out)

        def ok(rows, extra=0):
            _progress_write_out(out, rows, extra, english=True)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._progress_texts_shipped()
                return True
            except AssertionError:
                return False
        cases = (
            ("سليمة", True, [other] + good, 0),
            ("ومعها «(VS Code)» ومعرّفاتُ إعدادات", True,
             [other] + at("chat.progressAnimation.draw", "يعقد شعارَ المنبع (VS Code) — chat.agent.collapseCompletedResponses"), 0),
            ("إنجليزيّةٌ باقية", False, [other] + at("persistentProgress.takingLonger", "This is taking a little longer"), 0),
            ("جملةٌ إنجليزيّةٌ في نصٍّ عربيّ", False,
             [other] + at("persistentProgress.takingLonger", "يستغرق هذا — taking a little longer"), 0),
            ("مفتاحٌ جديدٌ في النطاق بلا ترجمة", False,
             [other] + good + [(cfg, "chat.progressAnimation.sparkle", "Sparkle the mark")], 0),
            ("«محراب mark»", False, [other] + at("chat.progressAnimation.draw", "يعقد the محراب mark"), 0),
            ("«شعار محراب»", False, [other] + at("chat.progressAnimation.draw", "يعقد شعارَ محراب ويحلّه"), 0),
            ("«أيقونة محراب»", False, [other] + at("chat.progressAnimation.drawMonochrome", "كما في أيقونةِ محراب"), 0),
            ("نصٌّ مشتركٌ مقرَّر خارج المؤشّر", True, [other, shared("Off")] + good, 0),
            ("نصٌّ مشتركٌ لم يُقرَّر خارج المؤشّر", False, [other, shared("Verbose")] + good, 0),
            ("اسمُ الافتراض", False, [other] + at(label_key, "رسم (أحاديّ اللون، بلا أيقونة)"), 0),
            ("مفتاحٌ غائب", False, [other] + [r for r in good if r[1] != "persistentProgress.oneSubagent"], 0),
            ("خريطةٌ لا تطابق المصفوفة", False, [other] + good, 1),
        )
        for label, want, rows, extra in cases:
            assert ok(rows, extra) == want, f"مِجَسُّ L2 لمؤشّر «يعمل…» {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ── مِجَسّاتُ L2 لصفحات الدخول [BR-08] (من نقطة الدخول)
@check("مِجَسُّ L2 لصفحة دخول Microsoft يعضّ على حزمٍ وهميّة (مرقَّعة · مهرَّبة · منبعيّة · رابطٌ آخر · غياب)",
       subject="tests/bundle/check_injected.py", reads=["build/patch_ms_loopback.py", "urls.json", "product-overrides/product.json", "assets/branding/manifest.py",
              "assets/branding/sessions/mihrab-sessions-icon.svg", "tests/apply/snapshot/extensions/microsoft-authentication/src/node/loopbackTemplate.ts"])
def _l2_ms_loopback_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_msl", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_MS_LOOPBACK_TARGET.split("/")))
    patched, err = _ms_loopback_module().patch(snap)
    assert not err, err

    def esc(s):   # ‏esbuild بلا charset: غيرُ ASCII ‎\uXXXX‎
        return "".join(c if ord(c) < 128 else "\\u%04x" % ord(c) for c in s)

    def bundle(t):
        return "var a=1;const loopbackTemplate=`" + t + "`;module.exports={a};"
    tmp = tempfile.mkdtemp()
    try:
        L2.APP = tmp
        js = os.path.join(tmp, *L2._MS_LOOPBACK_BUNDLE.split("/"))

        def ok(text):
            shutil.rmtree(os.path.join(tmp, "extensions"), ignore_errors=True)
            if text is not None:
                os.makedirs(os.path.dirname(js), exist_ok=True)
                with open(js, "w", encoding="utf-8") as f:
                    f.write(text)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._ms_loopback_shipped()
                return True
            except AssertionError:
                return False
        site = _urls_mod().get("site")
        cases = (
            ("مرقَّعة مهرَّبة (كما يكتبها esbuild)", True, bundle(esc(patched))),
            ("مرقَّعة بعربيّةٍ حرفيّة", True, bundle(patched)),
            ("قالبُ المنبع", False, bundle(snap)),
            ("رابطُ الرأس إلى غير موقع محراب", False,
             bundle(esc(patched.replace(f'href="{site}"', 'href="https://example.org/"')))),
            ("الشعارُ مرّتين", False, bundle(esc(patched)) + bundle(esc(patched))),
            ("موسومةٌ بنصٍّ إنجليزيّ", False,
             bundle(esc(patched.replace("سُجِّل دخولُك، ويمكنك إغلاقُ هذه الصفحة الآن.",
                                        "You are signed in now and can close this page.")))),
            ("موسومةٌ والشعارُ يسارًا", False,
             bundle(esc(patched.replace("background-position: right center;", "background-position: left center;")))),
            ("موسومةٌ والخطأُ الخامُ بلا لغته", False,
             bundle(esc(patched.replace('<div class="error-text" dir="auto" lang="en"></div>',
                                        '<div class="error-text"></div>')))),
            ("موسومةٌ ومعها نصٌّ إنجليزيٌّ زائد", False,
             bundle(esc(patched.replace("</body>", "<p>You are signed in now and can close this page.</p></body>", 1)))),
            ("لا حزمة", False, None),
        )
        for label, want, text in cases:
            assert ok(text) == want, f"مِجَسُّ L2 لصفحة دخول Microsoft {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لنصّ صفحة GitHub يعضّ على حزمٍ وهميّة (مرقَّعة · CRLF · منبعيّة · وسمٌ بنصٍّ إنجليزيّ · غياب)",
       subject="tests/bundle/check_injected.py", reads=["build/patch_github_auth_page.py", "tests/apply/snapshot/extensions/github-authentication/media/index.html"])
def _l2_github_page_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_ghp", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_GITHUB_PAGE_TARGET.split("/")))
    patched, err = _github_page_module().patch(snap)
    assert not err, err
    tmp = tempfile.mkdtemp()
    try:
        L2.APP = tmp
        page = os.path.join(tmp, *L2._GITHUB_AUTH_PAGE.split("/"))

        def ok(text):
            shutil.rmtree(os.path.join(tmp, "extensions"), ignore_errors=True)
            if text is not None:
                os.makedirs(os.path.dirname(page), exist_ok=True)
                with open(page, "w", encoding="utf-8", newline="") as f:
                    f.write(text)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._github_auth_page_shipped()
                return True
            except AssertionError:
                return False
        cases = (
            ("مرقَّعة", True, patched),
            ("مرقَّعة بنهايات CRLF (‏Windows)", True, patched.replace("\n", "\r\n")),
            ("صفحةُ المنبع", False, snap),
            ("موسومةٌ بعنوانٍ إنجليزيّ", False, patched.replace('<h1 class="title">جارٍ فتحُ ',
                                                                '<h1 class="title">Launching ', 1)),
            ("موسومةٌ من اليسار", False, patched.replace('<html lang="ar" dir="rtl">', '<html lang="ar">', 1)),
            ("موسومةٌ والخطأُ الخامُ بلا لغته", False,
             patched.replace('<div class="detail" dir="auto" lang="en"></div>', '<div class="detail"></div>', 1)),
            ("موسومةٌ ومعها نصٌّ إنجليزيٌّ زائد", False,
             patched.replace("</body>", "<p>If nothing happens, open this link in your browser.</p>\n</body>", 1)),
            ("لا صفحة", False, None),
        )
        for label, want, text in cases:
            assert ok(text) == want, f"مِجَسُّ L2 لنصّ صفحة GitHub {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لهالة صفحة GitHub يعضّ على حزمٍ وهميّة (مرقَّعة · CRLF · منبعيّة · بلا تقليل حركة · غياب)",
       subject="tests/bundle/check_injected.py", reads=["build/patch_github_auth_halo.py", "assets/branding/manifest.py", "extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "tests/apply/snapshot/extensions/github-authentication/media/auth.css"])
def _l2_github_halo_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_gh", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_GITHUB_HALO_TARGET.split("/")))
    patched, err = _github_halo_module().patch(snap)
    assert not err, err
    tmp = tempfile.mkdtemp()
    try:
        L2.APP = tmp
        css = os.path.join(tmp, *L2._GITHUB_AUTH_CSS.split("/"))

        def ok(text):
            shutil.rmtree(os.path.join(tmp, "extensions"), ignore_errors=True)
            if text is not None:
                os.makedirs(os.path.dirname(css), exist_ok=True)
                with open(css, "w", encoding="utf-8", newline="") as f:
                    f.write(text)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._github_auth_halo_shipped()
                return True
            except AssertionError:
                return False
        no_motion = patched[:patched.index("/* mihrab-github-halo */")] + "/* mihrab-github-halo */\n"
        cases = (
            ("مرقَّعة", True, patched),
            ("مرقَّعة بنهايات CRLF (‏Windows)", True, patched.replace("\n", "\r\n")),
            ("ورقةُ المنبع", False, snap),
            ("الوسمُ بلا قاعدة تقليل الحركة", False, no_motion),
            ("فرعُ insiders بلونه الأصليّ", False,
             re.sub(r"(--vscode-insiders-filter-100:[^;]*rgba\()[^,]+,[^,]+,[^,]+", r"\g<1>36, 191, 165", patched)),
            ("قاعدةٌ مضافة بأزرق VS Code (‏rgba بلا مسافات)", False, patched + _GITHUB_HALO_EXTRA),
            ("روابطُ الفاتحة بلون الداكنة", False,
             patched.replace("--vscode-textLink-foreground: " + _github_links()[1] + ";",
                             "--vscode-textLink-foreground: " + _github_links()[0] + ";", 1)),
            ("روابطُ بلا خطٍّ تحتها", False, patched.replace("text-decoration: underline;", "text-decoration: none;")),
            ("لا ورقة", False, None),
        )
        for label, want, text in cases:
            assert ok(text) == want, f"مِجَسُّ L2 لهالة صفحة GitHub {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # تعبيرُ لون VS Code مكتوبٌ في ثلاثة مواضع عمدًا (المرقِّعُ وL0 وL2 مستقلّة): توسيعُ واحدٍ يُلزم الباقيَين.
    forms = {"المرقِّع": _github_halo_module().VSCODE, "L0": _GITHUB_HALO_VSCODE, "L2": L2._GITHUB_HALO_VSCODE}
    drift = {k: (r.pattern, r.flags) for k, r in forms.items()}
    assert len(set(drift.values())) == 1, (
        "تعبيرُ لون VS Code يختلف بين المرقِّع وL0 وL2 — ما يرفضه المرقِّعُ غيرُ ما يقيسه الفحص: "
        + " · ".join(f"{k}: {v[0][:60]}…" for k, v in drift.items()))
