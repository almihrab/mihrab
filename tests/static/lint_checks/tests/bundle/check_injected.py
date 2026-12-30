# -*- coding: utf-8 -*-
"""‏`tests/bundle/check_injected.py`: مِجَسّاتُ L2 تعضّ على حزمٍ وأشجارٍ وهميّة — سليمةٌ تمرّ، وكلُّ عطبٍ يُعرف يحمرّ:
نصوصُ نافذة الوكلاء [BR-09]، ومؤشّرُ «يعمل…» [NLS-02]، وصفحاتُ الدخول الثلاث (قالبُ Microsoft، ونصُّ صفحة GitHub،
وهالتُها) [BR-08]، وسمكُ الحوض وماؤه [BR-10]، ومنتقي الأيقونات: تسميتُه [BR-11] وأسهمُه [RTL-4] وتباعدُه [RTL-5]؛
وصورُ المُثبِّت وأيقونةُ RPM في الشجرة وبلاطةُ قائمة ابدأ، وسجلُّ ويندوز (‏code.iss)، وأيقوناتُ أنواع الملفّات في macOS،
وأصولُ نافذة الوكلاء وأصولُ صفحة GitHub، وأيقونةُ التطبيق في لينكس وmacOS [BR-07]؛ وورقةُ هويّة نافذة الوكلاء [BRD-5a2].

الأوّلان من langpack.py، والباقي من نقطة الدخول [TST-04]؛ ومساراتُ مرقِّعات الدخول ومحمِّلاتُها في `_auth_pages.py`،
تشاركها مرايا المرقِّعات الثلاثة، وألوانُ الحوض في `_aquarium.py`، واللقطةُ المرقَّعةُ لأنواع الملفّات في `_filetypes.py`.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module tests.bundle.check_injected` (ثوانٍ)،
و`--where tests/bundle/check_injected.py` يسردها.
"""
import contextlib
import json
import os
import re

from lint_checks._aquarium import _aquarium_colours, _rgb3
from lint_checks._auth_pages import (_GITHUB_HALO_EXTRA, _GITHUB_HALO_TARGET, _GITHUB_HALO_VSCODE, _GITHUB_PAGE_TARGET,
                                     _MS_LOOPBACK_TARGET, _github_halo_module, _github_links, _github_page_module,
                                     _ms_loopback_module)
from lint_checks._filetypes import _filetype_patched_snapshot
from lint_checks._nls_bake import _progress_l2, _progress_write_out
from lint_checks._framework import BUILD, B, ROOT, _read, _urls_mod, check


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
    pm, pk, _pe = B.BRANDING_AGENTS_PRODUCT_TEXTS[0]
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


@check("مِجَسُّ L2 لنصوص الوكلاء التي تعني المنتج يعضّ على حزمٍ وهميّة (سليمة · إنجليزيّةٌ باقية · خليط · اسمُ زرٍّ تُرجم · "
       "مفتاحٌ غائب · خريطةٌ لا تطابق) [BR-09]",
       subject="tests/bundle/check_injected.py",
       reads=["assets/branding/manifest.py"])
def _l2_agents_product_texts_selftest():
    import io
    import shutil
    import tempfile
    inj = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    assert re.search(r"^@check\(.*\)\ndef _agents_product_texts_shipped\(\):", inj, re.M), \
        "لا شاهدَ L2 لنصوص الوكلاء التي تعني المنتج في check_injected.py [BR-09]"
    L2 = _progress_l2()
    shown = {}
    for help_key, _m, _k, label in B.BRANDING_AGENTS_HELP_LABELS:
        shown.setdefault(help_key, []).append(f"«{label}»")
    texts = [(m, k, "نصٌّ عربيّ " + " ".join(shown.get(k, []))) for m, k, _en in B.BRANDING_AGENTS_PRODUCT_TEXTS]
    labels = sorted({(m, k, label) for _h, m, k, label in B.BRANDING_AGENTS_HELP_LABELS})
    first = texts[0]
    tmp = tempfile.mkdtemp(prefix="mihrab-br09-product-")
    try:
        L2.APP = tmp
        out = os.path.join(tmp, "out")
        os.makedirs(out)

        def ok(rows, extra=0):
            _progress_write_out(out, rows, extra)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._agents_product_texts_shipped()
                return True
            except AssertionError:
                return False
        silent = [(m, k, t.replace(f"«{labels[0][2]}»", "")) for m, k, t in texts]
        renamed = [(m, k, "أُنشئت في" if k == "createdIn" else t) for m, k, t in labels]
        cases = (
            ("سليمة", True, texts + labels, 0),
            ("الاسمُ وحدَه", True, [first[:2] + ("محراب",)] + texts[1:] + labels, 0),
            ("إنجليزيّةٌ باقية", False, [first[:2] + ("Customizations",)] + texts[1:] + labels, 0),
            ("خليطٌ من تطبيع الاسم", False, [first[:2] + ("محراب Customizations",)] + texts[1:] + labels, 0),
            ("جملةٌ إنجليزيّةٌ في نصٍّ عربيّ", False, [first[:2] + ("نصٌّ عربيّ cannot be edited",)] + texts[1:] + labels, 0),
            ("اسمُ زرٍّ تُرجم ولم يتبعه الشرح", False, texts + renamed, 0),
            ("اسمُ زرٍّ غائب", False, silent + labels[1:], 0),
            ("اسمُ زرٍّ لا يذكره الشرح", False, silent + labels, 0),
            ("اسمٌ بين «» بلا صفٍّ في الجدول", False,
             [(m, k, t + " «زرٌّ آخر»" if k in shown else t) for m, k, t in texts] + labels, 0),
            ("مفتاحٌ غائب", False, texts[1:] + labels, 0),
            ("خريطةٌ لا تطابق المصفوفة", False, texts + labels, 1),
        )
        for label, want, rows, extra in cases:
            assert ok(rows, extra) == want, f"مِجَسُّ L2 لنصوص الوكلاء التي تعني المنتج {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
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
        # قاعدةُ تقليل الحركة وحدَها تنكسر وبنيةُ الورقة باقية: لو قُصّ ما بعد الوسم لأمسكه فحصُ الروابط المسطَّرة
        # قبل فحص الحركة، فلا يُقاس فحصُ الحركة نفسُه.
        no_motion = patched.replace("prefers-reduced-motion: reduce", "prefers-reduced-motion: no-preference", 1)
        assert no_motion != patched, "حالةُ «قاعدةُ الحركة لا تخصّ من طلب تقليلها» لم تُبنَ"
        cases = (
            ("مرقَّعة", True, patched),
            ("مرقَّعة بنهايات CRLF (‏Windows)", True, patched.replace("\n", "\r\n")),
            ("ورقةُ المنبع", False, snap),
            ("قاعدةُ الحركة لا تخصّ من طلب تقليلها", False, no_motion),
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


# ── مِجَسّاتُ L2 للحوض ومنتقي الأيقونات [BR-10 · BR-11 · RTL-4 · RTL-5] (من نقطة الدخول)
@check("مِجَسُّ L2 لسمك الحوض يعضّ على حزمٍ وهميّة (مرقَّعة · منبعيّة · نوعٌ بلونه · ماءٌ بلونه · قاعدةٌ غائبة · غياب) [BR-10]",
       subject="tests/bundle/check_injected.py", reads=["assets/branding/manifest.py"])
def _l2_aquarium_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_aq", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    t, g = B.BRANDING_AQUARIUM_TEAL, B.BRANDING_AQUARIUM_GOLD
    th, gh = t.lower()[1:], g.lower()[1:]
    tr, gr = (",".join(map(str, _rgb3(c))) for c in (t, g))
    # الشكلُ كما يكتبه المصغِّر (قِيس على حزمةٍ مبنيّة): التدرّجُ سداسيٌّ بشفافيّة، والوهجان rgba.
    js_ok = f'x={{stable:"{t}",insiders:"{g}",exploration:"{t}"}};'
    css_ok = (f".agents-aquarium-water{{opacity:0;background:linear-gradient(160deg,#{th}0f,#{th}0d 55%,#{gh}0a)}}"
              ".agents-aquarium-water.visible{opacity:1}"
              ".agents-aquarium-water:before,.agents-aquarium-water:after{content:\"\";position:absolute}"
              f".agents-aquarium-water:before{{background:radial-gradient(closest-side,rgba({tr},.1),rgba({tr},.05) 35%,"
              "transparent 75%)}"
              f".agents-aquarium-water:after{{background:radial-gradient(closest-side,rgba({gr},.08),rgba({gr},.04) 35%,"
              "transparent 75%)}"
              "@media(prefers-reduced-motion:reduce){.agents-aquarium-water:before{animation:none}}")
    tmp = tempfile.mkdtemp()
    try:
        L2.APP = tmp

        def ok(js, css):
            shutil.rmtree(os.path.join(tmp, "out"), ignore_errors=True)
            for rel, text in ((L2._AQUARIUM_JS, js), (L2._AQUARIUM_CSS, css)):
                if text is not None:
                    p = os.path.join(tmp, *rel.split("/"))
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p, "w", encoding="utf-8", newline="") as f:
                        f.write(text)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._aquarium_shipped()
                return True
            except AssertionError:
                return False
        js_up = 'x={stable:"#007ACC",insiders:"#24bfa5",exploration:"#E04F00"};'
        cases = (
            ("مرقَّعة", True, js_ok, css_ok),
            ("المنبعُ كلُّه", False, js_up, css_ok.replace(f"#{th}0f", "#24bfa50f")),
            ("نوعٌ بلون قناته", False, js_ok.replace(f'exploration:"{t}"', 'exploration:"#E04F00"'), css_ok),
            ("ألوانُ السمك مكرّرة", False, js_ok + js_ok, css_ok),
            ("الماءُ بأزرق Stable سداسيًّا", False, js_ok, css_ok.replace(f"#{th}0d 55%", "#007acc0d 55%")),
            ("الوهجُ بأخضر Insiders ‏rgba", False, js_ok, css_ok.replace(f"rgba({tr},.05)", "rgba(36,191,165,.05)")),
            ("وقفةُ تدرّجٍ رابعة بـhsl", False, js_ok,
             css_ok.replace(f"#{gh}0a)", f"#{gh}0a,hsl(300 50% 49%/.05))", 1)),
            ("وقفةُ تدرّجٍ رابعة بسداسيٍّ قصير", False, js_ok, css_ok.replace(f"#{gh}0a)", f"#{gh}0a,#07c)", 1)),
            ("وهجٌ غائب", False, js_ok, css_ok.replace(".agents-aquarium-water:after{background:radial-gradient",
                                                        ".agents-aquarium-water:after{background:none;x:radial", 1)),
            ("لا ورقة", False, js_ok, None),
            ("لا حزمة", False, None, css_ok),
        )
        for label, want, js, css in cases:
            assert ok(js, css) == want, f"مِجَسُّ L2 لسمك الحوض {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # تعبيرُ الألوان مكتوبٌ في L0 وL2 مستقلّين عمدًا؛ فيُقارَنان على نصٍّ واحدٍ بكلّ الصيغ.
    sample = "#24bfa50f #007ACC rgba(0,122,204,.1) rgb(188 63 188) #1e8a79 rgba( 168 , 122 , 34 , .04)"
    assert _aquarium_colours(sample) == L2._css_colours(sample), (
        f"قارئا الألوان يختلفان بين L0 وL2: {_aquarium_colours(sample)} ≠ {L2._css_colours(sample)}")


@check("مِجَسُّ L2 لمنتقي الأيقونات يعضّ على حزمٍ وهميّة (مرقَّعة · منبعيّة · موضعٌ خام · قائمةٌ غيرُ ملفوفة · بلا دوالّ · غياب) [BR-11]",
       subject="tests/bundle/check_injected.py", reads=["assets/branding/manifest.py"])
def _l2_icon_select_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil as _sh
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_is", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    esc = lambda s: "".join(c if ord(c) < 128 else f"\\u{ord(c):04X}" for c in s)  # noqa: E731
    q = lambda xs: ",".join(f'"{esc(x)}"' for x in xs)  # noqa: E731
    # الشكلُ كما يكتبه esbuild مصغِّرًا (قِيس: الملفُّ المرقَّع عبر esbuild ‏--minify --charset=ascii): الدوالُّ قبل الصنف.
    helpers = (f'const g="{B.BRANDING_ICON_SELECT_ID}",$="{B.BRANDING_ICON_SELECT_LABEL}",'
               f'_=[{q(B.BRANDING_ICON_SELECT_ALIASES)}],T=new Set([{q(B.BRANDING_ICON_SELECT_HIDDEN)}]);'
               "function p(c){return c===g?$:c}function b(c){return c.filter(u=>!T.has(u.id))}")
    box = ("class x{domId=`icon_select_box_id_${++x.InstanceCount}`;create(){return l.value=this.renderIcons("
           "b(this.options.icons),[],i),h=>{for(const d of b(this.options.icons)){const r=N(h,d.id,(m,E)=>"
           "this.matchesContiguous(m,E))}}}renderIcons(){r.title=p(d.id),r.role=\"button\";"
           "this.iconIdElement&&(t?this.iconIdElement.set(p(t.icon.id),t.highlightMatches):0)}"
           "matchesContiguous(e,t){return null}}")
    up_box = (box.replace("b(this.options.icons)", "this.options.icons").replace("N(h,d.id,(m,E)=>this.matchesContiguous(m,E))",
              "this.matchesContiguous(h,d.id)").replace("p(d.id)", "d.id").replace("p(t.icon.id)", "t.icon.id"))
    ok_js = "var a=1;" + helpers + box
    tmp = tempfile.mkdtemp()
    try:
        L2.APP = tmp

        def ok(js_by_bundle):
            _sh.rmtree(os.path.join(tmp, "out"), ignore_errors=True)
            for rel, js in zip(L2._ICON_SELECT_BUNDLES, js_by_bundle):
                if js is not None:
                    p = os.path.join(tmp, *rel.split("/"))
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p, "w", encoding="utf-8", newline="") as f:
                        f.write(js)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._icon_select_label_shipped()
                return True
            except AssertionError:
                return False
        cases = (
            ("مرقَّعة", True, (ok_js, ok_js)),
            ("المنبعُ كلُّه", False, (ok_js, "var a=1;" + up_box)),
            ("التلميحُ خام", False, (ok_js.replace("r.title=p(d.id)", "r.title=d.id"), ok_js)),
            ("الاسمُ تحت الشبكة خام", False, (ok_js, ok_js.replace("set(p(t.icon.id)", "set(t.icon.id"))),
            ("تسميةٌ لقارئ الشاشة خام", False, (ok_js.replace('r.role="button"', 'r.role="button",r.ariaLabel=d.id'), ok_js)),
            ("البحثُ في المعرّف", False, (ok_js.replace("N(h,d.id,(m,E)=>this.matchesContiguous(m,E))",
                                                       "this.matchesContiguous(h,d.id)"), ok_js)),
            ("قائمةٌ غيرُ ملفوفة", False, (ok_js.replace("renderIcons(b(this.options.icons)", "renderIcons(this.options.icons"),
                                           ok_js)),
            ("الصيغُ المُسقَطة غائبة", False, (ok_js, ok_js.replace("T=new Set(", "T=new Map("))),
            ("البدائلُ بلا العربيّ", False, (ok_js.replace(q(B.BRANDING_ICON_SELECT_ALIASES),
                                                          q(B.BRANDING_ICON_SELECT_ALIASES[:1])), ok_js)),
            ("الصنفُ مكرّر", False, (ok_js + box, ok_js)),
            ("لا حزمة", False, (ok_js, None)),
        )
        for label, want, js in cases:
            assert ok(js) == want, f"مِجَسُّ L2 لمنتقي الأيقونات {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لأسهم المنتقي يعضّ على حزمٍ وهميّة (مرقَّعة · منبعيّة · سهمان بلا قلب · دالّةٌ بلا اتّجاه · غياب) [RTL-4]",
       subject="tests/bundle/check_injected.py")
def _l2_icon_select_rtl_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil as _sh
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_rtl4", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # الشكلُ كما يكتبه esbuild مصغِّرًا (قِيس: الملفُّ المرقَّع عبر esbuild ‏--minify، والتسجيلُ كما في حزمة 1.143).
    helper = 'function C(e){return f.getWindow(e.domNode).getComputedStyle(e.domNode).direction==="rtl"}'
    reg = ('zt.registerCommandAndKeybindingRule({id:"iconSelectBox.focus%s",weight:200,when:D.and(W,D.or(O,N.toNegated())),'
           'primary:%d,handler:()=>{let s=cP.getFocusedWidget();s&&(C(s)?s.focus%s():s.focus%s())}});')
    ok_js = helper + (reg % ("Next", 17, "Previous", "Next")) + (reg % ("Previous", 15, "Next", "Previous"))
    up_reg = ('zt.registerCommandAndKeybindingRule({id:"iconSelectBox.focus%s",weight:200,primary:%d,'
              'handler:()=>{let s=cP.getFocusedWidget();s&&s.focus%s()}});')
    up_js = (up_reg % ("Next", 17, "Next")) + (up_reg % ("Previous", 15, "Previous"))
    tmp = tempfile.mkdtemp()
    try:
        L2.APP = tmp

        def ok(js_by_bundle):
            _sh.rmtree(os.path.join(tmp, "out"), ignore_errors=True)
            for rel, js in zip(L2._ICON_RTL_BUNDLES, js_by_bundle):
                if js is not None:
                    p = os.path.join(tmp, *rel.split("/"))
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p, "w", encoding="utf-8", newline="") as f:
                        f.write(js)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._icon_select_rtl_shipped()
                return True
            except AssertionError:
                return False
        cases = (
            ("مرقَّعة", True, (ok_js, ok_js)),
            ("المنبعُ كلُّه", False, (ok_js, up_js)),
            ("سميُّ الدالّة بعيدًا ودالّتُنا غائبة", False,
             (ok_js.replace(helper, "", 1) + ";" * L2._ICON_RTL_BEFORE + helper, ok_js)),
            ("دالّةُ الاتّجاه تقرأ الاتّجاهَ المضمَّن", False,
             (ok_js.replace(helper, 'function C(e){return e.domNode.style.direction==="rtl"}', 1), ok_js)),
            ("‏→ بلا قلب", False, (ok_js.replace("s&&(C(s)?s.focusPrevious():s.focusNext())", "s&&s.focusNext()", 1), ok_js)),
            ("‏→ مقلوبٌ عكسًا", False, (ok_js.replace("C(s)?s.focusPrevious():s.focusNext()",
                                                     "C(s)?s.focusNext():s.focusPrevious()", 1), ok_js)),
            ("دالّةُ الاتّجاه لا تقرأ rtl", False, (ok_js, ok_js.replace('direction==="rtl"', 'direction==="ltr"'))),
            ("دالّةُ الاتّجاه غائبة", False, (ok_js.replace(helper, ""), ok_js)),
            ("التسجيلُ مكرّر", False, (ok_js + (reg % ("Next", 17, "Previous", "Next")), ok_js)),
            ("لا حزمة", False, (ok_js, None)),
        )
        for label, want, js in cases:
            assert ok(js) == want, f"مِجَسُّ L2 لأسهم المنتقي {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لتباعد المنتقي يعضّ على حزمٍ وهميّة (مرقَّعة · منبعيّة · خاصّيّةٌ غائبة · مكرّرة · فيزيائيّةٌ باقية · غياب) [RTL-5]",
       subject="tests/bundle/check_injected.py")
def _l2_icon_select_layout_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil as _sh
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_rtl5", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # الشكلُ كما يكتبه esbuild مصغِّرًا (قِيس: المنبعُ في حزمة 1.143، والمرقَّعُ عبر esbuild ‏--minify).
    head = ('class Q{constructor(){this.domId=`' + L2._ICON_SELECT_START + '${++R}`}matchesContiguous(e,t){return null}'
            'layout(e){this.domNode.style.width=`${e.width}px`;let t=e.width-30;if(this.numberOfElementsPerRow===0)'
            'throw new Error("Insufficient width");let i=t%this.iconContainerWidth,n=Math.floor(i/this.numberOfElementsPerRow);'
            'for(let{element:a}of this.renderedIcons)')
    tail = 'this.scrollableElement&&this.scrollableElement.scanDomNode()}getFocus(){return[]}}'
    up = (head + 'a.style.marginRight=`${n}px`;let r=i%this.numberOfElementsPerRow;this.iconsContainer&&('
          'this.iconsContainer.style.paddingLeft=`${Math.floor(r/2)}px`,this.iconsContainer.style.paddingRight='
          '`${Math.ceil(r/2)}px`),' + tail)
    ok_js = (up.replace("style.marginRight=", "style.marginInlineEnd=").replace("style.paddingLeft=", "style.paddingInlineStart=")
             .replace("style.paddingRight=", "style.paddingInlineEnd="))
    tmp = tempfile.mkdtemp()
    try:
        L2.APP = tmp

        def ok(js_by_bundle):
            _sh.rmtree(os.path.join(tmp, "out"), ignore_errors=True)
            for rel, js in zip(L2._ICON_SELECT_BUNDLES, js_by_bundle):
                if js is not None:
                    p = os.path.join(tmp, *rel.split("/"))
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p, "w", encoding="utf-8", newline="") as f:
                        f.write(js)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._icon_select_layout_shipped()
                return True
            except AssertionError:
                return False
        cases = (
            ("مرقَّعة", True, (ok_js, ok_js)),
            ("المنبعُ في نافذة الوكلاء", False, (ok_js, up)),
            ("الهامشُ فيزيائيّ", False, (ok_js.replace("style.marginInlineEnd=", "style.marginRight=", 1), ok_js)),
            ("الحشوُ غائب", False, (ok_js.replace("this.iconsContainer.style.paddingInlineEnd=`${Math.ceil(r/2)}px`", "", 1),
                                   ok_js)),
            ("الهامشُ مكرّر", False, (ok_js.replace("a.style.marginInlineEnd=", "a.style.marginInlineEnd=a.style.marginInlineEnd=", 1),
                                     ok_js)),
            ("منطقيّةٌ وفيزيائيّةٌ معًا", False, (ok_js.replace("a.style.marginInlineEnd=", "a.style.marginLeft=0,a.style.marginInlineEnd=", 1),
                                                ok_js)),
            ("الصنفُ مكرّر", False, (ok_js + ok_js, ok_js)),
            ("لا حزمة", False, (ok_js, None)),
        )
        for label, want, js in cases:
            assert ok(js) == want, f"مِجَسُّ L2 لتباعد المنتقي {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


# ── مِجَسّاتُ L2 للشجرة والحزمة على ويندوز وmacOS ولينكس ونافذة الوكلاء (من نقطة الدخول)
@check("مِجَسّاتُ L2 للشجرة (صورُ مُثبِّت ويندوز وأيقونةُ RPM) ولبلاطة ويندوز المشحونة تعضّ على شجرةٍ وحزمةٍ وهميّتين [BR-07]",
       subject="tests/bundle/check_injected.py",
       reads=["assets/branding/manifest.py"] + sorted({s for s, _t in B.BRANDING_WIN32_TREE + B.BRANDING_LINUX_TREE}))
def _l2_win32_selftest():
    import importlib.util
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_w", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    tmp = tempfile.mkdtemp()

    def verdict(fn):
        import contextlib
        import io
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                fn()
            return "pass"
        except L2._Skip:
            return "skip"
        except AssertionError:
            return "fail"
    try:
        # صورُ المُثبِّت في الشجرة: غائبةٌ ⇒ تخطٍّ؛ مطابقةٌ ⇒ نجاح؛ واحدةٌ أخرى أو غائبة ⇒ فشل.
        tree = os.path.join(tmp, "win32")
        L2.TREE_WIN32, L2.TREE_FOREIGN, L2.TREE_REQUIRED = tree, False, False
        assert verdict(L2._win32_tree_assets) == "skip", "مِجَسّ الشجرة لا يُعلن تخطّيًا حين لا شجرة"
        L2.TREE_REQUIRED = True
        assert verdict(L2._win32_tree_assets) == "fail", "مِجَسّ الشجرة يتخطّى والشجرةُ مطلوبة (‏MIHRAB_REQUIRE_TREE)"
        L2.TREE_FOREIGN = True
        assert verdict(L2._win32_tree_assets) == "fail", "مِجَسّ الشجرة يتخطّى شجرةً أجنبيّة والشجرةُ مطلوبة"
        L2.TREE_REQUIRED, L2.TREE_FOREIGN = False, False
        os.makedirs(tree)
        for src, target in B.BRANDING_WIN32_TREE:
            shutil.copy(os.path.join(ROOT, *src.split("/")), os.path.join(tree, target))
        assert verdict(L2._win32_tree_assets) == "pass", "مِجَسّ الشجرة يرفض الشجرةَ السليمة"
        # والشجرةُ الأجنبيّة (‏DIST مُجاوَزٌ بلا TREE) لا تُقاس **وهي موجودةٌ سليمة**: نتيجتُها لبناءٍ آخر.
        L2.TREE_FOREIGN, L2.TREE_REQUIRED = True, False
        assert verdict(L2._win32_tree_assets) == "skip", "مِجَسّ الشجرة يقيس شجرةً أجنبيّة (تُنسب إلى حزمةٍ أخرى)"
        L2.TREE_REQUIRED = True
        assert verdict(L2._win32_tree_assets) == "fail", "مِجَسّ الشجرة يقبل شجرةً أجنبيّة والشجرةُ مطلوبة"
        L2.TREE_FOREIGN, L2.TREE_REQUIRED = False, False
        first = os.path.join(tree, B.BRANDING_WIN32_TREE[0][1])
        with open(first, "r+b") as f:
            f.seek(100)
            b = f.read(1)
            f.seek(100)
            f.write(bytes([b[0] ^ 0xFF]))
        assert verdict(L2._win32_tree_assets) == "fail", "مِجَسّ الشجرة يقبل صورةً بمحتوًى آخر"
        os.remove(first)
        assert verdict(L2._win32_tree_assets) == "fail", "مِجَسّ الشجرة يقبل صورةً غائبة"
        # أيقونةُ RPM في الشجرة: غائبةٌ ⇒ تخطٍّ (أو فشلٌ إن طُلبت)؛ مطابقةٌ ⇒ نجاح؛ مختلفةٌ ⇒ فشل.
        lt = os.path.join(tmp, "linux")
        L2.TREE_LINUX = lt
        assert verdict(L2._linux_tree_assets) == "skip", "مِجَسّ RPM لا يُعلن تخطّيًا حين لا شجرة"
        L2.TREE_REQUIRED = True
        assert verdict(L2._linux_tree_assets) == "fail", "مِجَسّ RPM يتخطّى والشجرةُ مطلوبة"
        L2.TREE_REQUIRED = False
        for src, target in B.BRANDING_LINUX_TREE:
            os.makedirs(os.path.dirname(os.path.join(lt, *target.split("/"))), exist_ok=True)
            shutil.copy(os.path.join(ROOT, *src.split("/")), os.path.join(lt, *target.split("/")))
        assert verdict(L2._linux_tree_assets) == "pass", "مِجَسّ RPM يرفض الشجرةَ السليمة"
        L2.TREE_FOREIGN = True
        assert verdict(L2._linux_tree_assets) == "skip", "مِجَسّ RPM يقيس شجرةً أجنبيّة (تُنسب إلى حزمةٍ أخرى)"
        L2.TREE_REQUIRED = True
        assert verdict(L2._linux_tree_assets) == "fail", "مِجَسّ RPM يقبل شجرةً أجنبيّة والشجرةُ مطلوبة"
        L2.TREE_FOREIGN, L2.TREE_REQUIRED = False, False
        xp = os.path.join(lt, *B.BRANDING_LINUX_TREE[-1][1].split("/"))
        with open(xp, "a", encoding="ascii") as f:
            f.write("/* x */")
        assert verdict(L2._linux_tree_assets) == "fail", "مِجَسّ RPM يقبل أيقونةً بمحتوًى آخر"
        os.remove(xp)
        assert verdict(L2._linux_tree_assets) == "fail", "مِجَسّ RPM يقبل أيقونةً غائبةً والمجلّدُ موجود"
        # البلاطةُ المشحونة: اسمُها من nameShort، ومجلّدُ الإصدار مصيَّر.
        dist = os.path.join(tmp, "dist")
        os.makedirs(os.path.join(dist, "resources", "app"))
        with open(os.path.join(dist, "resources", "app", "product.json"), "w", encoding="utf-8") as f:
            json.dump({"nameShort": "اسمٌ-قصير"}, f)
        L2.DIST, L2.APP = dist, os.path.join(dist, "resources", "app")
        src_tile = _read(os.path.join(ROOT, next(s_ for s_, t in B.BRANDING_WIN32_TREE
                                                  if t == "VisualElementsManifest.xml")))
        shipped = os.path.join(dist, "اسمٌ-قصير.VisualElementsManifest.xml")
        for label, text, want in (("مصيَّرٌ فارغًا", src_tile.replace("@@VERSIONFOLDER@@", ""), "pass"),
                                  ("مصيَّرٌ بمجلّد إصدار", src_tile.replace("@@VERSIONFOLDER@@", "0123abcdef\\"), "pass"),
                                  ("مصيَّرٌ بلا فاصل", src_tile.replace("@@VERSIONFOLDER@@", "0123abcdef"), "fail"),
                                  ("غيرُ مصيَّر", src_tile, "fail"),
                                  ("بلاطةُ VSCodium", src_tile.replace("@@VERSIONFOLDER@@", "").replace(
                                      'ShortDisplayName="', 'ShortDisplayName="VSCodium').replace("#0D1F1C", "#2D2D30"),
                                   "fail")):
            with open(shipped, "w", encoding="utf-8") as f:
                f.write(text)
            assert verdict(L2._start_tile) == want, f"مِجَسّ البلاطة: «{label}» ⇒ {want} متوقَّعًا"
        os.remove(shipped)
        assert verdict(L2._start_tile) == "fail", "مِجَسّ البلاطة يقبل حزمةً بلا بلاطة"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لسجلّ ويندوز (code.iss) يعضّ: لقطةٌ غيرُ مُرقَّعة · امتدادٌ يعود إلى default · أيقونةٌ لا تُشحن",
       subject="tests/bundle/check_injected.py", reads=["assets/branding/manifest.py", "build/patch_filetype_icons.py", "tests/apply/snapshot/build/win32/code.iss", "tests/apply/snapshot/build/gulpfile.vscode.ts", "tests/apply/snapshot/build/lib/electron.ts"])
def _l2_iss_registry_selftest():
    import importlib.util
    import io
    spec = importlib.util.spec_from_file_location("_l2_ci_iss", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    with contextlib.redirect_stdout(io.StringIO()):
        spec.loader.exec_module(L2)
    spec = importlib.util.spec_from_file_location("_ft_icons_l2", os.path.join(BUILD, "patch_filetype_icons.py"))
    ft = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(ft)
    shipped = set(B.BRANDING_FILETYPES_WIN) | {"code"}
    iss = _filetype_patched_snapshot()["build/win32/code.iss"]
    assert not L2._iss_registry_errors(iss, ft.WIN_ICONS, shipped), (
        "مِجَسُّ L2 يرفض سجلَّ ويندوز في لقطة المنبع المُرقَّعة: " + " · ".join(L2._iss_registry_errors(iss, ft.WIN_ICONS, shipped)[:3]))
    raw = _read(os.path.join(ROOT, "tests", "apply", "snapshot", "build", "win32", "code.iss"))
    assert len(L2._iss_registry_errors(raw, ft.WIN_ICONS, shipped)) == len(ft.WIN_ICONS), (
        "مِجَسُّ L2 لا يرى كلَّ امتدادٍ في code.iss غيرِ المُرقَّع على default")
    rs = "}.rs\\DefaultIcon"
    k = iss.index(rs)
    back = iss[:k] + iss[k:].replace("\\win32\\rust.ico", "\\win32\\default.ico", 1)
    assert back != iss and L2._iss_registry_errors(back, ft.WIN_ICONS, shipped), "امتدادٌ عاد إلى default يمرّ في مِجَسّ L2"
    gone = L2._iss_registry_errors(iss, ft.WIN_ICONS, shipped - {"rust"})
    assert any("لا تُشحن" in e for e in gone), "سجلٌّ يشير إلى أيقونةٍ لا تُشحن يمرّ في مِجَسّ L2"
    print(f"  ↳ {len(ft.WIN_ICONS)} امتدادًا في اللقطة المُرقَّعة")


@check("مِجَسُّ L2 لأيقونات أنواع الملفّات في macOS يعضّ على حزمٍ وهميّة (سليمة · غيرُ مقروءة · VSCodium · أيقونةُ نوعٍ آخر · غياب)",
       subject="tests/bundle/check_injected.py",
       reads=["assets/branding/manifest.py"] + sorted({s for s, _n in B.BRANDING_MAC_FILETYPES}))
def _l2_mac_filetypes_selftest():
    import contextlib
    import importlib.util
    import io
    import plistlib
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    rows = list(B.BRANDING_MAC_FILETYPES)
    tmp = tempfile.mkdtemp()
    try:
        res = os.path.join(tmp, "Resources")
        os.makedirs(res)
        plist = os.path.join(tmp, "Info.plist")

        def write_plist(names):
            with open(plist, "wb") as f:
                plistlib.dump({"CFBundleDocumentTypes": [{"CFBundleTypeIconFile": n} for n in names]}, f)

        def good():
            write_plist([n for _s, n in rows])
            for s_, n in rows:
                shutil.copy(os.path.join(ROOT, *s_.split("/")), os.path.join(res, n))

        def ok():
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._mac_doc_icons(plist, res, rows)
                return True
            except AssertionError:
                return False
        good()
        assert ok(), "مِجَسّ L2 لأيقونات macOS يرفض الحزمةَ السليمة"
        for (s_, n), (other, _o) in ((rows[0], rows[-1]), (rows[-1], rows[0])):
            tp = os.path.join(res, n)
            for label, act in (
                    ("أيقونةً لا يقرؤها Info.plist", lambda: write_plist([x for _s, x in rows if x != n])),
                    ("أصلَ VSCodium", lambda: open(tp, "wb").write(b"icns\x00\x00\x00\x08")),
                    ("أيقونةَ نوعٍ آخر", lambda: shutil.copy(os.path.join(ROOT, *other.split("/")), tp)),
                    ("غيابَها", lambda: os.remove(tp))):
                good()
                act()
                assert not ok(), f"مِجَسّ L2 لأيقونات macOS يقبل في {n} {label}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لورقة الهويّة في نافذة الوكلاء يعضّ على حزمٍ وهميّة (ورقةٌ من جذرٍ آخر · حزمةٌ غائبة · بلا ورقة)",
       subject="tests/bundle/check_injected.py")
def _l2_sessions_identity_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_sid", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    good_css = ".a{}" + L2._IDENTITY_SRC
    tmp = tempfile.mkdtemp()
    try:
        out, mout = os.path.join(tmp, "out"), os.path.join(tmp, "min")
        L2.OUT, L2.MIN_OUT, L2.JS, L2.TREE_REQUIRED = out, mout, os.path.join(out, "editor.js"), False

        def put(root, name, text="x"):
            p = os.path.join(root, *L2._SESSIONS_DIR, name) if name != "editor" else L2.JS
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8") as f:
                f.write(text)

        def ok():
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._sessions_identity_css()
                return True
            except AssertionError:
                return False
        e = L2._SESSIONS_ENTRY
        cases = (
            ("سليمة", True, [(out, e + ".js"), (out, e + ".css", good_css)]),
            ("بلا ورقة الهويّة", False, [(out, e + ".js"), (out, e + ".css", ".a{}")]),
            ("JS في الحزمة والورقةُ في ناتج التصغير وحدَه", False, [(out, e + ".js"), (mout, e + ".css", good_css)]),
            ("حزمةُ المحرّر بلا حزمة الوكلاء", False, [(out, "editor")]),
            ("لا حزمةَ أصلًا", True, []),
        )
        for label, want, files in cases:
            shutil.rmtree(out, ignore_errors=True)
            shutil.rmtree(mout, ignore_errors=True)
            for f in files:
                put(*f)
            assert ok() == want, f"مِجَسُّ L2 لورقة الهويّة في نافذة الوكلاء {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
        shutil.rmtree(out, ignore_errors=True)
        L2.TREE_REQUIRED = True
        assert not ok(), "مِجَسُّ L2 لورقة الهويّة في نافذة الوكلاء يتخطّى مع MIHRAB_REQUIRE_TREE=1"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("مِجَسّا L2 لأصول الوكلاء وصفحة GitHub يعضّان على حزمٍ وهميّة، صفًّا صفًّا (سليمة · أصلُ VSCodium · تبديل · غياب)",
       subject="tests/bundle/check_injected.py",
       reads=["assets/branding/manifest.py"] + sorted({s for s, _d in B.BRANDING_SESSIONS_ASSETS + B.BRANDING_AUTH_ASSETS}))
def _l2_sessions_auth_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # أصلُ VSCodium: علامةٌ مملوءةٌ بأزرق VS Code (لا لونَ من ألوان قوسنا).
    upstream = b'<svg xmlns="http://www.w3.org/2000/svg"><path fill="#0065A9" d="M0 0h16v16z"/></svg>'
    rows = [(s_, d) for s_, d in B.BRANDING_SESSIONS_ASSETS
            if d.startswith(L2._SESSIONS_MEDIA) and d.rsplit("/", 1)[-1].startswith("sessions-")]
    tmp = tempfile.mkdtemp()
    try:
        app = os.path.join(tmp, "resources", "app")
        media = os.path.join(app, "out", "media")
        os.makedirs(media)
        L2.APP, L2.OUT_MEDIA = app, media

        def ok(fn):
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    fn()
                return True
            except AssertionError:
                return False

        def put(src, dest_path):
            os.makedirs(os.path.dirname(dest_path), exist_ok=True)
            shutil.copy(os.path.join(ROOT, *src.split("/")), dest_path)

        def sessions_good():
            for s_, d in rows:
                put(s_, os.path.join(media, d.rsplit("/", 1)[-1]))

        def auth_good():
            for s_, d in B.BRANDING_AUTH_ASSETS:
                put(s_, os.path.join(app, *d.split("/")))
        sessions_good()
        auth_good()
        assert ok(L2._sessions_media_svgs), "مِجَسّ L2 لأصول الوكلاء يرفض الحزمةَ السليمة"
        assert ok(L2._github_auth_media), "مِجَسّ L2 لصفحة GitHub يرفض الحزمةَ السليمة"
        srcs = [s_ for s_, _d in rows]
        for s_, d in rows:
            name = d.rsplit("/", 1)[-1]
            tp = os.path.join(media, name)
            other = next(x for x in srcs if L2._arch_colors(L2._readtext(os.path.join(ROOT, *x.split("/"))))
                         != L2._arch_colors(L2._readtext(os.path.join(ROOT, *s_.split("/")))))
            src_text = L2._readtext(os.path.join(ROOT, *s_.split("/")))
            c0 = sorted(L2._arch_colors(src_text))[0]
            # أصلٌ يشمل ألوانَ المصدر ويزيد (أيقونةُ التطبيق في خانة الزرّ)، والمصدرُ نفسُه بلونٍ واحدٍ مغيَّر.
            wider = src_text + '<path fill="#A87A22" d="M0 0"/>'
            recolored = src_text.replace(c0, "#123456").replace(c0.upper(), "#123456")
            for label, act in (("أصلَ VSCodium", lambda: open(tp, "wb").write(upstream)),
                               ("أصلًا آخر من أصولنا", lambda: put(other, tp)),
                               ("أصلًا تشمل ألوانُه ألوانَ المصدر", lambda: open(tp, "w", encoding="utf-8").write(wider)),
                               ("المصدرَ بلونٍ مغيَّر", lambda: open(tp, "w", encoding="utf-8").write(recolored)),
                               ("غيابَه", lambda: os.remove(tp))):
                sessions_good()
                act()
                assert not ok(L2._sessions_media_svgs), f"مِجَسّ L2 لأصول الوكلاء يقبل في {name} {label}"
        sessions_good()
        for s_, d in B.BRANDING_AUTH_ASSETS:
            tp = os.path.join(app, *d.split("/"))
            with open(os.path.join(ROOT, *s_.split("/")), "rb") as f:
                flip = bytearray(f.read())
            flip[len(flip) // 2] ^= 0xFF
            for label, act in (("بايتًا مغيَّرًا", lambda: open(tp, "wb").write(bytes(flip))),
                               ("غيابَه", lambda: os.remove(tp))):
                auth_good()
                act()
                assert not ok(L2._github_auth_media), f"مِجَسّ L2 لصفحة GitHub يقبل في {d} {label}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لأيقونة لينكس/macOS يعضّ على حزمٍ وهميّة (سليمة · شعارٌ آخر · غائبة)",
       subject="tests/bundle/check_injected.py", reads=["assets/branding/manifest.py", B.BRANDING_LINUX_SOURCE, B.BRANDING_MAC_SOURCE,
              "assets/branding/logo/mihrab-mark-dark-256.png"])
def _l2_linux_mac_icon_selftest():
    import importlib.util
    import platform
    import plistlib
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    good = os.path.join(ROOT, *B.BRANDING_LINUX_SOURCE.split("/"))
    good_icns = os.path.join(ROOT, *B.BRANDING_MAC_SOURCE.split("/"))
    other = os.path.join(ROOT, "assets", "branding", "logo", "mihrab-mark-dark-256.png")
    real_system, tmp = platform.system, tempfile.mkdtemp()
    try:
        def verdict(sysname, dist):
            import contextlib
            import io
            platform.system = lambda: sysname
            L2.DIST, L2.APP = dist, os.path.join(dist, "resources", "app")
            try:
                with contextlib.redirect_stdout(io.StringIO()):  # «↳ لينكس: …» قياسٌ وهميّ لا يُطبع
                    L2._linux_mac_icon()
                return "pass"
            except L2._Skip:
                return "skip"
            except AssertionError:
                return "fail"
        lin = os.path.join(tmp, "lin")
        png = os.path.join(lin, "resources", "app", "resources", "linux", "code.png")
        os.makedirs(os.path.dirname(png))
        shutil.copy(good, png)
        assert verdict("Linux", lin) == "pass", "مِجَسّ لينكس يرفض الحزمةَ السليمة"
        shutil.copy(other, png)
        assert verdict("Linux", lin) == "fail", "مِجَسّ لينكس يقبل شعارًا آخر"
        with open(good, "rb") as f:
            flip = bytearray(f.read())
        flip[len(flip) // 2] ^= 0xFF  # الطولُ نفسُه والبدايةُ نفسُها: المقارنةُ بالمحتوى كلِّه
        with open(png, "wb") as f:
            f.write(flip)
        assert verdict("Linux", lin) == "fail", "مِجَسّ لينكس يقبل ملفًّا بالطول نفسه ومحتوًى آخر"
        os.remove(png)
        assert verdict("Linux", lin) == "fail", "مِجَسّ لينكس يقبل غيابَ code.png"
        mac = os.path.join(tmp, "mac")
        os.makedirs(os.path.join(mac, "Resources"))
        with open(os.path.join(mac, "Info.plist"), "wb") as f:
            plistlib.dump({"CFBundleIconFile": "اسمٌ-من-plist.icns"}, f)
        icns = os.path.join(mac, "Resources", "اسمٌ-من-plist.icns")
        for src, want in ((good_icns, "pass"), (other, "fail")):
            shutil.copy(src, icns)
            assert verdict("Darwin", mac) == want, f"مِجَسّ macOS: {os.path.basename(src)} ⇒ {want} متوقَّعًا"
        with open(good_icns, "rb") as f:
            flip = bytearray(f.read())
        flip[len(flip) // 2] ^= 0xFF
        with open(icns, "wb") as g:
            g.write(flip)
        assert verdict("Darwin", mac) == "fail", "مِجَسّ macOS يقبل ‎.icns‎ بالطول نفسه ومحتوًى آخر"
        with open(icns, "r+b") as g:
            g.truncate(100)
        assert verdict("Darwin", mac) == "fail", "مِجَسّ macOS يقبل ‎.icns‎ مبتورًا"
        assert verdict("Windows", lin) == "skip", "مِجَسّ لينكس/macOS على ويندوز لا يُعلَن تخطّيًا"
    finally:
        platform.system = real_system
        shutil.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لترتيب أزرار التخطيط يعضّ على حزمٍ وهميّة (مرقَّعة · منبعيّة · ‏-1 في 1_layout · مكرَّرة · شكلُ تصغيرٍ آخر · غياب) [LAY-01]",
       subject="tests/bundle/check_injected.py")
def _l2_layout_order_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil as _sh
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_lay01", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # المقاطعُ كما في حزمة 1.143.18259 (منسوخةٌ منها): زرُّ الرئيسيّ icon قبل toggled، والثانويّ بعده، و«تخصيصُ التخطيط»
    # في navigation وفي 1_layout.
    when = ('when:D.and(jb.negate(),D.or(D.equals("config.workbench.layoutControl.type","toggles"),'
            'D.equals("config.workbench.layoutControl.type","both")),D.equals("config.workbench.sideBar.location","%s")),order:%s}}')
    primary = '{id:F.LayoutControlMenu,item:{group:"navigation",command:{id:dj.ID,title:d(7785,null),icon:QOr,toggled:{condition:SB,icon:Tui}},' + when
    aux = '{id:F.LayoutControlMenu,item:{group:"navigation",command:{id:LK.ID,title:d(7959,null),toggled:{condition:Lz,icon:NOr},icon:OOr},' + when
    nav = ('{id:F.LayoutControlMenu,when:D.and(jb.toNegated(),D.equals("config.workbench.layoutControl.type","both"),Hvn.negate()),'
           'group:"navigation"%s}')
    over = ('{id:F.LayoutControlMenu,when:D.and(jb.toNegated(),D.equals("config.workbench.layoutControl.type","both"),Hvn),'
            'group:"1_layout"%s}')

    def js(p_left, p_right, a_left, a_right, nav_order=",order:-1", over_order=""):
        return ",".join([primary % ("left", p_left), primary % ("right", p_right), aux % ("right", a_right),
                         aux % ("left", a_left), nav % nav_order, over % over_order])
    patched = js("2", "0", "0", "2")
    tmp = tempfile.mkdtemp()
    try:
        L2.JS = os.path.join(tmp, "workbench.desktop.main.js")

        def ok(text):
            if os.path.exists(L2.JS):
                os.remove(L2.JS)
            if text is not None:
                with open(L2.JS, "w", encoding="utf-8", newline="") as f:
                    f.write(text)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._layout_control_order()
                return True
            except AssertionError:
                return False
        assert L2._layout_orders(js("0", "2", "2", "0", nav_order="")) == {
            "primary": [("left", "0"), ("right", "2")], "aux": [("left", "2"), ("right", "0")], "customize": [None]}, \
            "مِجَسُّ L2 لا يقرأ رتبَ المنبع كما هي"
        cases = (
            ("مرقَّعة", True, patched),
            ("المنبعُ كلُّه", False, js("0", "2", "2", "0", nav_order="")),
            ("زرّا الرئيسيّ كالمنبع", False, js("0", "2", "0", "2")),
            ("‏-1 في 1_layout لا في navigation", False, js("2", "0", "0", "2", nav_order="", over_order=",order:-1")),
            ("تخصيصُ التخطيط برتبة 0", False, js("2", "0", "0", "2", nav_order=",order:0")),
            ("زرٌّ مكرَّر", False, patched + "," + primary % ("right", "0")),
            ("شكلُ تصغيرٍ آخر (toggled قبل icon في الرئيسيّ)", False,
             patched.replace("icon:QOr,toggled:{condition:SB,icon:Tui}}", "toggled:{condition:SB,icon:Tui},icon:QOr}")),
            ("لا حزمة", False, None),
        )
        for label, want, text in cases:
            assert ok(text) == want, f"مِجَسُّ L2 لترتيب أزرار التخطيط {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لاتّجاه النافذة المنفصلة يعضّ على حزمٍ وهميّة (مرقَّعة · منبعيّة · dir وحده · مكرَّرة · الوكلاءُ بلا رقعة · غياب) [T168]",
       subject="tests/bundle/check_injected.py")
def _l2_aux_window_dir_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil as _sh
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t168", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # المقطعُ كما في حزمة 1.143.18245 (منسوخٌ منها؛ وفي sessions.desktop.main.js مثلُه باسمٍ آخرَ للدالّة).
    js = ('t.add(hjt(bt.document.documentElement,e.document.documentElement)),t.add(hjt(bt.document.body,e.document.body)),'
          't.add(hjt(this.layoutService.mainContainer,i,%s)),rn("code/auxiliaryWindow/didApplyHTML"),i}')
    tmp = tempfile.mkdtemp()
    try:
        L2.JS = os.path.join(tmp, "out", "vs", "workbench", "workbench.desktop.main.js")
        sjs = L2._AUX_SESSIONS_JS = os.path.join(tmp, "out", "vs", "sessions", "sessions.desktop.main.js")
        for d in (L2.JS, sjs):
            os.makedirs(os.path.dirname(d), exist_ok=True)

        def ok(wb, ses):
            for path, text in ((L2.JS, wb), (sjs, ses)):
                if os.path.exists(path):
                    os.remove(path)
                if text is not None:
                    with open(path, "w", encoding="utf-8", newline="") as f:
                        f.write(text)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._aux_window_dir()
                return True
            except AssertionError:
                return False
        good = js % '["class","dir"]'
        cases = (
            ("مرقَّعة", True, good, good.replace("hjt(", "HQt(")),
            ("المنبع", False, js % '["class"]', js % '["class"]'),
            ("dir وحده", False, js % '["dir"]', good),
            ("مكرَّرة", False, good + good, good),
            ("الوكلاءُ بلا رقعة", False, good, js % '["class"]'),
            ("لا حزمة", False, None, good),
            ("لا حزمةَ للوكلاء", False, good, None),
        )
        for label, want, wb, ses in cases:
            assert ok(wb, ses) == want, f"مِجَسُّ L2 لاتّجاه النافذة المنفصلة {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لرسالة انهيار الصفحة يعضّ على خرائطَ وهميّة (مرقَّعة · منبعيّة · كلمةٌ غيرُ مخبوزة · مفتاحٌ غائب · لا وحدة · عنوانٌ إنجليزيّ · سطرُ سببٍ معطوب · سطرٌ بلا تضمين · العلامتان في غير موضعهما · خريطةٌ لا تطابق · غياب) [T169]",
       subject="tests/bundle/check_injected.py")
def _l2_crash_reason_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil as _sh
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t169", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    mod = "vs/platform/windows/electron-main/windowImpl"
    reasons = {"clean-exit": "خروج طبيعيّ", "abnormal-exit": "خروج غير طبيعيّ", "killed": "إيقاف قسريّ", "crashed": "انهيار",
               "oom": "نفاد الذاكرة", "launch-failed": "تعذّر التشغيل", "integrity-failure": "فشل فحص السلامة",
               "memory-eviction": "إخلاء من الذاكرة"}
    good = {"appGone": "توقّفت النافذة عن العمل فجأةً", "mihrab.appGoneReason": "\u202bالسبب: {0} (الرمز {1})\u202c",
            "appGoneDetailWorkspace": "\u202bنعتذر.\u202c", "appGoneDetailEmptyWindow": "\u202bنعتذر أيضًا.\u202c",
            **{"mihrab.goneReason." + r: t for r, t in reasons.items()}}

    def tree(entries, other=True):
        keys = ([["vs/other", ["x"]]] if other else []) + ([[mod, list(entries)]] if entries is not None else [])
        msgs = (["س"] if other else []) + (list(entries.values()) if entries is not None else [])
        return keys, msgs
    tmp = tempfile.mkdtemp()
    try:
        L2.OUT = tmp

        def ok(keys_msgs):
            for n in ("nls.keys.json", "nls.messages.json"):
                if os.path.exists(os.path.join(tmp, n)):
                    os.remove(os.path.join(tmp, n))
            if keys_msgs is not None:
                for n, v in zip(("nls.keys.json", "nls.messages.json"), keys_msgs):
                    with open(os.path.join(tmp, n), "w", encoding="utf-8") as f:
                        json.dump(v, f, ensure_ascii=False)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._crash_reason_shipped()
                return True
            except AssertionError:
                return False
        upstream = {"appGone": "انتهت", "appGoneDetails": "انتهت (السبب: '{0}'، الرمز: '{1}')"}
        keys, msgs = tree(good)
        cases = (
            ("مرقَّعة", True, (keys, msgs)),
            ("المنبعُ كما هو", False, tree(upstream)),
            ("مرقَّعةٌ وقالبُ المنبع باقٍ", False, tree({**good, "appGoneDetails": "x"})),
            ("كلمةٌ غيرُ مخبوزة", False, tree({**good, "mihrab.goneReason.oom": "oom"})),
            ("مفتاحٌ غائب", False, tree({k: v for k, v in good.items() if k != "mihrab.goneReason.killed"})),
            ("لا وحدة", False, tree(None)),
            ("العنوانُ إنجليزيّ", False, tree({**good, "appGone": "The window terminated unexpectedly"})),
            ("سطرُ السبب باقتباس", False, tree({**good, "mihrab.appGoneReason": "\u202bالسبب: '{0}' (الرمز {1})\u202c"})),
            ("سطرُ السبب بلا الرمز", False, tree({**good, "mihrab.appGoneReason": "\u202bالسبب: {0}\u202c"})),
            ("سطرُ السبب بلا RLE", False, tree({**good, "mihrab.appGoneReason": "السبب: {0} (الرمز {1})\u202b\u202c"})),
            ("جملةٌ بلا PDF", False, tree({**good, "appGoneDetailWorkspace": "\u202b\u202cنعتذر."})),
            ("العلامتان في رسالةٍ أخرى", False, tree({**good, "appStalledDetail": "\u202bس\u202c"})),
            ("خريطةٌ لا تطابق", False, (keys, msgs[:-1])),
            ("لا خريطة", False, None),
        )
        for label, want, km in cases:
            assert ok(km) == want, f"مِجَسُّ L2 لرسالة الانهيار {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لفرع auto في themeMainServiceImpl يعضّ على حزمٍ وهميّة (مرقَّعة · حالتان مدمَجتان · منبعيّة · معكوسة · مكرَّرة · default آخر · غياب) [T171]",
       subject="tests/bundle/check_injected.py")
def _l2_hc_system_theme_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil as _sh
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t171", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # المقطعُ كما في mainImpl.js من 1.143.18245 (منسوخٌ منه)، وما بعده كما يُخرجه المصغِّرُ للرقعة.
    pref = 'this.getPreferredBaseTheme()??this.getStoredBaseTheme()){'
    head = 'case"auto":switch(this.stateService.getItem(ln)?this.getStoredBaseTheme():' + pref
    kept = 'return{dark:this.mihrabHighContrastDark??ar.nativeTheme.shouldUseDarkColors,highContrast:!0}'
    up = 'case"auto":switch(' + pref + 'case"vs":ar.nativeTheme.themeSource="light";break;case"vs-dark":ar.nativeTheme.themeSource="dark";break;default:ar.nativeTheme.themeSource="system"}break;'
    hc = 'case"hc-black":ar.nativeTheme.themeSource="dark";break;case"hc-light":ar.nativeTheme.themeSource="light";break;'
    patched = kept + up.replace("default:", hc + "default:").replace("switch(" + pref, head[len('case"auto":'):])
    merged = (kept + head + 'case"vs":case"hc-light":ar.nativeTheme.themeSource="light";break;case"vs-dark":case"hc-black":'
              'ar.nativeTheme.themeSource="dark";break;default:ar.nativeTheme.themeSource="system"}break;')
    tmp = tempfile.mkdtemp()
    real = L2._bundle_pair
    try:
        main = os.path.join(tmp, "mainImpl.js")
        L2._bundle_pair = lambda rel: main

        def ok(text):
            if os.path.exists(main):
                os.remove(main)
            if text is not None:
                with open(main, "w", encoding="utf-8", newline="") as f:
                    f.write("x();" + text + "y();")
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._hc_system_theme_shipped()
                return True
            except AssertionError:
                return False
        assert L2._hc_auto_sources(up) == [], "مِجَسُّ L2 يقرأ فرعَ المنبع، والمقترحةُ فيه قبل المحفوظة"
        cases = (
            ("مرقَّعة", True, patched),
            ("حالتان مدمَجتان بجسمٍ واحد", True, merged),
            ("المنبعُ", False, up),
            ("العاليتان معكوستان", False, patched.replace(hc, hc.replace('"dark"', '"x"').replace('"light"', '"dark"').replace('"x"', '"light"'))),
            ("العاليةُ الداكنة وحدها", False, patched.replace(hc, hc.split("break;")[0] + "break;")),
            ("العائلةُ لا تُقرأ", False, patched.replace("this.mihrabHighContrastDark??", "")),
            ("فرعان", False, patched + patched.replace(kept, "")),
            ("default بغير system", False, patched.replace('default:ar.nativeTheme.themeSource="system"', 'default:ar.nativeTheme.themeSource="dark"')),
            ("لا حزمة", False, None),
        )
        for label, want, text in cases:
            assert ok(text) == want, f"مِجَسُّ L2 لفرع auto {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        L2._bundle_pair = real
        _sh.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لشرط عرض الطرفيّة يعضّ على حزمٍ وهميّة (مرقَّعة · الشرطُ القديم · بلا شرط · بلا الخادم المتّصل · بلا طرفيّة الإضافة · سطحُ المكتب مقلوب · وصفان · لا حزمة)، في كلٍّ من الحزم الخمس وحدها [T343 · T1164]",
       subject="tests/bundle/check_injected.py")
def _l2_terminal_view_condition_selftest():
    import contextlib
    import importlib.util
    import io
    import shutil as _sh
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t343", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # المقطعُ كما في workbench.js من بناء الخادم 1.143.17878 (منسوخٌ منه)، وفيه الشرطُ القديم.
    old = ('canToggleVisibility:!0,canMoveView:!0,ctorDescriptor:new pi(mrt),windowEnablement:3,when:D.or(kt.processSupported,kt.webExtensionContributedProfile),openCommandActionDescriptor:{id:"workbench.action.terminal.toggleTerminal"')
    was = "D.or(kt.processSupported,kt.webExtensionContributedProfile)"
    assert old.count(was) == 1
    good = old.replace(was, "D.or(cu.negate(),SC,kt.webExtensionContributedProfile,kt.groupCount)")
    tmp = tempfile.mkdtemp()
    try:
        web, static = os.path.join(tmp, "web"), os.path.join(tmp, "static")
        L2.JS, L2._AUX_SESSIONS_JS = os.path.join(tmp, "workbench.js"), os.path.join(tmp, "sessions.js")
        bundles = {
            "المنضدة": L2.JS,
            "نافذة الوكلاء": L2._AUX_SESSIONS_JS,
            "خادم الويب": os.path.join(web, "out", "vs", "code", "browser", "workbench", "workbench.js"),
            "منضدة الشجرة الثابتة": os.path.join(static, "out", "vs", "workbench", "workbench.web.main.internal.js"),
            "وكلاء الشجرة الثابتة": os.path.join(static, "out", "vs", "sessions", "sessions.web.main.internal.js"),
        }

        def put(path, text):
            if text is None:
                os.remove(path)
                return
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write("x();" + text + "y();")

        def ok(trees=True):
            L2._web_dir, L2._static_dir = (lambda: web if trees else None), (lambda: static if trees else None)
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    L2._terminal_view_condition_shipped()
                return True
            except AssertionError:
                return False
        cases = (
            ("مرقَّعة", True, good),
            ("الشرطُ القديم", False, old),
            ("بلا شرط", False, old.replace("when:" + was + ",", "")),
            ("بلا الخادم المتّصل", False, good.replace("cu.negate(),SC,", "cu.negate(),")),
            ("بلا طرفيّة الإضافة", False, good.replace(",kt.groupCount)", ")")),
            ("سطحُ المكتب مقلوب", False, good.replace("cu.negate()", "cu")),
            ("وصفان", False, good + good),
            ("لا حزمة", False, None),
        )
        for path in bundles.values():
            put(path, good)
        for where, path in bundles.items():
            for label, want, text in cases:
                put(path, text)
                assert ok() == want, f"مِجَسُّ L2 لشرط عرض الطرفيّة {'يرفض' if want else 'يقبل'} حالةَ «{label}» في {where}"
                put(path, good)
        for where in ("خادم الويب", "منضدة الشجرة الثابتة", "وكلاء الشجرة الثابتة"):
            os.remove(bundles[where])
        assert ok(trees=False), "مِجَسُّ L2 لشرط عرض الطرفيّة يسقط بلا شجرتَي الويب، وغيابُهما يقيسه غيرُه"
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لوضع الهاتف يعضّ على حزمٍ وهميّة (سليمة · غائبٌ عن الويب · مكرَّر · بلا 049 · في سطح المكتب · في الوكلاء · لا حزمة) [T391]",
       subject="tests/bundle/check_injected.py")
def _l2_phone_mode_selftest():
    import importlib.util
    import shutil as _sh
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t391", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    nav = 'ue(nv,"ID","workbench.contrib.mihrabPhoneNav");'
    keys = 'ue(kr,"ID","workbench.contrib.mihrabKeyRow");'
    status = 'var St=ye("mihrabStatusService");'
    head = status + 'ue(hd,"ID","workbench.contrib.mihrabPhoneHead");'
    start = 'ue(sr,"ID","workbench.contrib.mihrabPhoneStart");'
    strip = 'ue(st,"ID","workbench.contrib.mihrabSelectionStrip");'
    suggest = 'ue(sg,"ID","workbench.contrib.mihrabSuggestStrip");'
    pinch = 'ue(pz,"ID","workbench.contrib.mihrabPinchZoom");'
    names = 'ue(bn,"ID","workbench.contrib.mihrabButtonNames");'
    run = 'ue(rn,"ID","workbench.contrib.mihrabRunView");'
    export = 'ue(xp,"ID","workbench.contrib.mihrabExport");'
    commit = 'ue(cb,"ID","workbench.contrib.mihrabCommitBar");'
    mirror = 'ue(mr,"ID","workbench.contrib.mihrabSettingsMirror");'
    mode = 'ue(gt,"ID","workbench.contrib.mihrabPhoneMode");ue(ht,"ID","workbench.contrib.mihrabPhoneShell");' + keys + nav + head + start + strip + suggest + pinch + names + run + export + mirror + commit
    lone = 'ue(gt,"ID","workbench.contrib.mihrabPhoneMode");'
    page = ('<meta name="viewport" content="user-scalable=no, interactive-widget=resizes-content">'
            "globalThis._VSCODE_NLS_LANGUAGE = 'ar';settings.productConfiguration.builtInExtensionsLanguagePackUrlTemplate = baseUrl + '/extensions/language-pack-{language}';")
    copy = "this._configurationModel=this._configurationModel.merge(),this.updateConfigurationModel(e,this.getConfigurationProperties());"
    menu = "if(this.delegate.canRelayout===!1&&!((rd||mb)&&rb.pointerEvents)){this.hide();return}"
    room = "this.workbenchGrid.layout(this._mainContainerDimension.width-Sw(),this._mainContainerDimension.height-Bh());"
    copy += menu + room
    good, desk = mode + copy, copy
    tmp = tempfile.mkdtemp()
    try:
        reh, static = os.path.join(tmp, "reh"), os.path.join(tmp, "static")
        paths = {"reh": os.path.join(reh, "out", "vs", "code", "browser", "workbench", "workbench.js"),
                 "static": os.path.join(static, "out", "vs", "workbench", "workbench.web.main.internal.js"),
                 "web_agents": os.path.join(static, "out", "vs", "sessions", "sessions.web.main.internal.js"),
                 "page": os.path.join(reh, "out", "vs", "code", "browser", "workbench", "workbench.html"),
                 "pack": os.path.join(reh, "extensions", "language-pack-ar", "package.json"),
                 "desktop": os.path.join(tmp, "desktop.js"), "agents": os.path.join(tmp, "agents.js")}
        L2.JS, L2._AUX_SESSIONS_JS = paths["desktop"], paths["agents"]
        for p in paths.values():
            os.makedirs(os.path.dirname(p), exist_ok=True)

        def result(trees=(reh, static), **texts):
            L2._web_dir, L2._static_dir = (lambda: trees[0]), (lambda: trees[1])
            for name, p in paths.items():
                text = texts.get(name, page if name == "page" else good if name in ("reh", "static") else desk)
                if os.path.exists(p):
                    os.remove(p)
                if text is not None:
                    with open(p, "w", encoding="utf-8", newline="") as f:
                        f.write(text)
            try:
                L2._phone_mode_web_only()
                return "مرّ"
            except AssertionError:
                return "فشل"
            except L2._Skip:
                return "تخطٍّ"
        for label, want, kw in (
            ("سليمة", "مرّ", {}),
            ("بلا شجرةٍ ثابتة", "مرّ", {"trees": (reh, None), "static": None}),
            ("بلا شجرةِ ويب", "تخطٍّ", {"trees": (None, None)}),
            ("بلا شجرةِ ويبٍ والوضعُ في سطح المكتب", "فشل", {"trees": (None, None), "desktop": good}),
            ("غائبٌ عن خادم الويب", "فشل", {"reh": copy}),
            ("غائبٌ عن الشجرة الثابتة", "فشل", {"static": copy}),
            ("مكرَّر", "فشل", {"static": lone + good}),
            ("ويبٌ بلا الرقعة 049", "فشل", {"static": good.replace("this._configurationModel=this._configurationModel.merge()", "")}),
            ("بلا قناة التطبيق", "فشل", {"reh": lone + keys + nav + head + start + strip + suggest + pinch + names + run + export + mirror + commit + copy}),
            ("قناةُ التطبيق في سطح المكتب", "فشل", {"desktop": mode.replace(lone, "").replace(keys, "").replace(nav + head + start + strip + suggest + pinch + names + run + export + mirror + commit, "") + copy}),
            ("بلا صفّ المفاتيح", "فشل", {"static": good.replace(keys, "")}),
            ("صفُّ المفاتيح في سطح المكتب", "فشل", {"desktop": keys + copy}),
            ("بلا التنقّل السفليّ", "فشل", {"static": good.replace(nav, "")}),
            ("التنقّلُ السفليّ مكرَّر", "فشل", {"reh": nav + good}),
            ("التنقّلُ السفليّ في سطح المكتب", "فشل", {"desktop": nav + copy}),
            ("بلا شريط الاقتراحات", "فشل", {"static": good.replace(suggest, "")}),
            ("شريطُ الاقتراحات في سطح المكتب", "فشل", {"desktop": suggest + copy}),
            ("بلا التكبير بإصبعين", "فشل", {"reh": good.replace(pinch, "")}),
            ("التكبيرُ بإصبعين في سطح المكتب", "فشل", {"desktop": pinch + copy}),
            ("بلا اسم الزرّ بالضغط المطوّل", "فشل", {"reh": good.replace(names, "")}),
            ("اسمُ الزرّ بالضغط المطوّل في سطح المكتب", "فشل", {"desktop": names + copy}),
            ("بلا رأس الهاتف", "فشل", {"static": good.replace(head, status)}),
            ("بلا شاشة البداية", "فشل", {"static": good.replace(start, "")}),
            ("شاشةُ البداية في سطح المكتب", "فشل", {"desktop": start + copy}),
            ("بلا صفحة الحالة", "فشل", {"static": good.replace(status, "")}),
            ("رأسُ الهاتف مكرَّر", "فشل", {"reh": head.replace(status, "") + good}),
            ("رأسُ الهاتف في سطح المكتب", "فشل", {"desktop": head.replace(status, "") + copy}),
            ("صفحةُ الحالة في سطح المكتب", "فشل", {"desktop": status + copy}),
            ("بلا شريط التحديد", "فشل", {"static": good.replace(strip, "")}),
            ("شريطُ التحديد في سطح المكتب", "فشل", {"desktop": strip + copy}),
            ("بلا زرّ التشغيل", "فشل", {"reh": good.replace(run, "")}),
            ("زرُّ التشغيل في سطح المكتب", "فشل", {"desktop": run + copy}),
            ("بلا تصدير المشروع", "فشل", {"reh": good.replace(export, "")}),
            ("تصديرُ المشروع في سطح المكتب", "فشل", {"desktop": export + copy}),
            ("بلا نسخة الإعدادات", "فشل", {"reh": good.replace(mirror, "")}),
            ("نسخةُ الإعدادات في سطح المكتب", "فشل", {"desktop": mirror + copy}),
            ("بلا شريط الإيداع", "فشل", {"reh": good.replace(commit, "")}),
            ("شريطُ الإيداع في سطح المكتب", "فشل", {"desktop": commit + copy}),
            ("صفُّ المفاتيح يغطّي المحرّر", "فشل", {"reh": good.replace("-Bh()", "")}),
            ("القائمةُ تُغلق مع لوحة المفاتيح", "فشل", {"static": good.replace("(rd||mb)", "rd")}),
            ("لوحةُ المفاتيح تغطّي الصفحة", "فشل", {"page": page.replace(", interactive-widget=resizes-content", "")}),
            ("صفحةٌ لا تعلن العربيّة", "فشل", {"page": page.replace("'ar'", "'en'")}),
            ("صفحةٌ لا تسمّي حزمةَ اللغة", "فشل", {"page": page.replace("LanguagePackUrlTemplate", "")}),
            ("خادمٌ بلا حزمة اللغة", "فشل", {"pack": None}),
            ("في سطح المكتب", "فشل", {"desktop": good}),
            ("في نافذة الوكلاء", "فشل", {"agents": good}),
            ("في نافذة الوكلاء بالمتصفّح", "فشل", {"web_agents": good}),
            ("شجرةُ ويبٍ بلا حزمة", "فشل", {"reh": None}),
        ):
            got = result(**kw)
            assert got == want, f"مِجَسُّ L2 لوضع الهاتف في حالة «{label}»: {got} لا {want}"
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


def _judge_web_bundles(L2, probe, name, good, cases, rel=None):
    """يضع كلَّ حالةٍ في حزمة خادم الويب ثمّ في حزمة الشجرة الثابتة، والأخرى سليمة، ويقيس حكمَ `probe`. ‏`cases`: ‏[(الاسم، أيُقبل، النصّ)].

    و`rel` ملفٌّ آخر في الشجرتين مكانَ حزمة المحرّر (عاملُ الإضافات)."""
    import shutil
    import tempfile
    tmp = tempfile.mkdtemp()
    try:
        web, static = os.path.join(tmp, "web"), os.path.join(tmp, "static")
        bundles = {"خادم الويب": os.path.join(web, "out", "vs", "code", "browser", "workbench", "workbench.js"),
                   "الشجرة الثابتة": os.path.join(static, "out", "vs", "workbench", "workbench.web.main.internal.js")}
        if rel:
            bundles = {"خادم الويب": os.path.join(web, *rel), "الشجرة الثابتة": os.path.join(static, *rel)}

        def put(path, text):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write("x();" + text + "y();")

        def verdict():
            try:
                probe()
                return True
            except L2._Skip:
                return "تخطٍّ"
            except AssertionError:
                return False
        L2._web_dir, L2._static_dir = (lambda: web), (lambda: static)
        for path in bundles.values():
            put(path, good)
        for where, path in bundles.items():
            for label, want, text in cases:
                put(path, text)
                assert verdict() is want, f"مِجَسُّ L2 ({name}) {'يرفض' if want else 'يقبل'} حالةَ «{label}» في {where}"
            os.remove(path)
            assert verdict() is False, f"مِجَسُّ L2 ({name}) يقبل شجرةً بلا حزمة: {where}"
            put(path, good)
        L2._web_dir = L2._static_dir = lambda: None
        assert verdict() == "تخطٍّ", f"مِجَسُّ L2 ({name}) لا يتخطّى حين لا شجرةَ ويبٍ مبنيّة"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لرسائل الخادم يعضّ على حزمٍ وهميّة (مرقَّعة · منبعيّة · مكرَّرة · لا حزمة، في كلٍّ من الحزم الثلاث) [T622]",
       subject="tests/bundle/check_injected.py")
def _l2_socket_bytes_selftest():
    import importlib.util
    import shutil as _sh
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t622", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    head = 'this._socket=new WebSocket(e),this.traceSocketEvent("created",{type:"BrowserWebSocket",url:e})'
    good = head + (',this._socket.binaryType="arraybuffer",this._isClosed=!1,'
                   'this._socketMessageListener=l=>{this.traceSocketEvent("read",l.data),this._onData.fire(l.data)}')
    upstream = head + ",this._fileReader=new FileReader,this._queue=[],this._isReading=!1,this._isClosed=!1,"
    tmp = tempfile.mkdtemp()
    try:
        reh, static = os.path.join(tmp, "reh"), os.path.join(tmp, "static")
        paths = {"خادم الويب": os.path.join(reh, "out", "vs", "code", "browser", "workbench", "workbench.js"),
                 "الشجرة الثابتة": os.path.join(static, "out", "vs", "workbench", "workbench.web.main.internal.js"),
                 "سطح المكتب": os.path.join(tmp, "desktop.js")}
        L2.JS = paths["سطح المكتب"]
        for p in paths.values():
            os.makedirs(os.path.dirname(p), exist_ok=True)

        def passes(trees, texts):
            L2._web_dir, L2._static_dir = (lambda: trees[0]), (lambda: trees[1])
            for name, p in paths.items():
                if os.path.exists(p):
                    os.remove(p)
                if texts.get(name, good) is not None:
                    with open(p, "w", encoding="utf-8", newline="") as f:
                        f.write(texts.get(name, good))
            try:
                L2._socket_bytes_shipped()
                return True
            except AssertionError:
                return False
        assert passes((reh, static), {}), "مِجَسُّ L2 لرسائل الخادم يرفض حزمًا مرقَّعة"
        assert passes((None, None), {}), "مِجَسُّ L2 لرسائل الخادم يسقط بلا شجرتَي الويب، وغيابُهما يقيسه غيرُه"
        for where in paths:
            for label, text in (("منبعيّة", upstream), ("مكرَّرة", good + good), ("لا حزمة", None),
                                ("Blob", good.replace(',this._socket.binaryType="arraybuffer"', "")), ("لا يُسلِّم", good.replace(",this._onData.fire(l.data)", ""))):
                assert not passes((reh, static), {where: text}), f"مِجَسُّ L2 لرسائل الخادم يقبل حالةَ «{label}» في {where}"
    finally:
        _sh.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لفتح المجلّد في المتصفّح يعضّ على حزمٍ وهميّة (مرقَّعة · منبعيّة · كلُّ جزءٍ ساقطٌ وحدَه · لا حزمة) [T417]",
       subject="tests/bundle/check_injected.py")
def _l2_web_open_folder_selftest():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t417", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # المقاطعُ من حزمة ويبٍ كاملةٍ بـesbuild الذي يبني به المنبع: ‏{الجزء: (بالرقعة، {حالة: ما يُرفض})}، و«المنبع» كما هو بلا رقعة.
    pick = ('async pickFolderAndOpen(n){let e=this.getFileSystemSchema(n);if(n.defaultUri||(n.defaultUri=await this.defaultFolderPath(e)),'
            'this.shouldUseSimplified(e))return super.pickFolderAndOpenSimplified(e,n);if(!this.environmentService.remoteAuthority)'
            'return this.commandService.executeCommand("setRootFolder");throw new Error(d(25375,null))}')
    enter = ('if(i){if(await this.fireDidEnterWorkspace(o,i.workspace),!this.environmentService.remoteAuthority)return;'
             'await this.hostService.openWindow([{workspaceUri:e}],{forceReuseWindow:!0})}')
    asked = 'await this.hostService.openWindow([{workspaceUri:e}],{forceReuseWindow:!0})'
    show = ('qe.registerCommand({id:m$e,handler:async s=>{let n=s.get(Uy),e=s.get(ye),t=s.get(It),i=await Sdo(s);i?.length&&(await '
            'n.addFolders(i.map(o=>({uri:o}))),await ydo(e,t))}});qe.registerCommand({id:Ain,handler:async s=>{let n=s.get(Uy),e=s.get(Be),'
            't=s.get(ye),i=s.get(It),o=await Sdo(s);o?.length&&(await n.updateFolders(0,e.getWorkspace().folders.length,'
            'o.map(r=>({uri:r}))),await ydo(t,i))}});async function ydo(s,n){Ut&&!n.remoteAuthority&&await '
            's.executeCommand("workbench.files.action.focusFilesExplorer")}')
    when = 'Lin=D.or(gF,D.and(kYt,Ql.notEqualsTo("workspace")));'
    first = ('f1:!0,precondition:Lin,keybinding:{weight:200,primary:void 0,linux:{primary:kn(2089,2093)},win:{primary:kn(2089,2093)}}})}'
             'Gt.registerKeybindingRule({id:lU.ID,weight:200,when:D.and(lu,Lin),primary:void 0,mac:{primary:kn(2089,2093)}});')
    then = 'precondition:D.and(gF.toNegated(),Ql.isEqualTo("workspace")),keybinding:{weight:200,primary:2093,secondary:[kn(2089,2093)]}})}'
    menu = 'command:{id:lU.ID,title:d(7157,null)},order:2,when:Lin});'
    ctx = 'D.or(D.and(Ql.notEqualsTo("workspace"),Iw.isEqualTo("")),D.and(Ql.notEqualsTo("workspace"),lu))),group:"2_open",order:1});'
    warn = 'when:D.and(D.has("editorIsOpen"),gF,' + ctx
    plain = 'when:D.and(D.or(D.has("editorIsOpen")?.negate(),gF.toNegated()),' + ctx
    parts = {
        "pick": (pick, {"بعد الشرط لا يُرمى": pick.replace("throw new Error(d(25375,null))", ""),
                        "المنبع": pick.replace('if(!this.environmentService.remoteAuthority)return this.commandService.executeCommand("setRootFolder");', ""),
                        "الزرُّ يختار مع خادمٍ أيضًا": pick.replace("if(!this.environmentService.remoteAuthority)", "")}),
        "enter": (enter, {"المنبع": "i&&(await this.fireDidEnterWorkspace(o,i.workspace)," + asked + ")",
                          "النافذةُ تُطلب قبل الشرط": enter.replace("if(await this.fire", "if(" + asked + ",await this.fire").replace(")return;" + asked, ")return"),
                          "الشرطُ مقلوب": enter.replace("!this.environmentService", "this.environmentService")}),
        "show": (show, {"المنبع": show.split("async function ydo")[0].replace("(await n.", "await n.").replace(",await ydo(e,t))", "").replace(",await ydo(t,i))", ""),
                        "المجلّدُ الثاني لا يُرى": show.replace(",await ydo(t,i))", ")"),
                        "المجلّدُ المضافُ لا يُرى": show.replace(",await ydo(e,t))", ")"),
                        "المستكشفُ يظهر مع خادمٍ وحدَه": show.replace("&&!n.remoteAuthority", "&&n.remoteAuthority")}),
        "when": (when, {"المنبع": "", "الشرطُ في كلّ مساحة عمل": when.replace('Ql.notEqualsTo("workspace")', "Ql")}),
        "first": (first, {"المنبع": first.split("Gt.")[0].replace("Lin", "gF"),
                          "الشرطُ معرَّفٌ والاختصارُ لا يستعمله": first.replace("precondition:Lin", "precondition:gF"),
                          "ماك بلا اختصار": first.split("Gt.")[0],
                          "اختصارٌ ميّتٌ في قائمة تطبيق ماك": first.replace("D.and(lu,Lin)", "D.and(gF.toNegated(),Lin)")}),
        "then": (then, {"اختصارٌ آخر": then.replace("[kn(2089,2093)]", "[kn(2089,2092)]"),
                        "المنبع": then.replace(",secondary:[kn(2089,2093)]", "")}),
        "menu": (menu, {"المنبع": menu.replace("Lin", "gF")}),
        "warn": (warn, {"المنبع": warn.replace("gF,", "")}),
        "plain": (plain, {"المنبع": plain.replace('D.or(D.has("editorIsOpen")?.negate(),gF.toNegated())', 'D.has("editorIsOpen")?.negate()')}),
    }

    def bundle(part=None, bad=""):
        return "".join(bad if name == part else ok for name, (ok, _bad) in parts.items())
    good = bundle()
    cases = [("مرقَّعة", True, good), ("منبعيّة", False, "".join(bad["المنبع"] for _ok, bad in parts.values())),
             # جزءٌ لا يحمل تعريفَ الشرط: بتكرار التعريف يُرفض لاسمَين لا للعدد.
             ("مكرَّرة", False, good + enter)]
    for part, (ok, bad) in parts.items():
        for label, text in bad.items():
            assert text != ok, f"حالةُ «{part}: {label}» لا تغيّر المقطع"
            cases.append((f"{part}: {label}", False, bundle(part, text)))
    _judge_web_bundles(L2, L2._web_open_folder_shipped, "فتح المجلّد", good, cases)


@check("مِجَسُّ L2 لملفّات الجهاز في المتصفّح يعضّ على حزمٍ وهميّة (مرقَّعة · منبعيّة · كلُّ جزءٍ ساقطٌ وحدَه · لا حزمة) [T423]",
       subject="tests/bundle/check_injected.py")
def _l2_web_local_files_selftest():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t423", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # المقاطعُ من ملفّات الرقعة 056 مصغَّرةً بـesbuild المنبع: ‏{الجزء: (بالرقعة، {حالة: ما يُرفض})}، و«المنبع» كما هو بلا رقعة.
    pick = ('const t=c();if(!d.supported(t))return this.uploadAndOpenFiles();let r;try{[r]=await t.showOpenFilePicker({multiple:!1})}'
            'catch(o){return this.onPickerError(o)}')
    save = 'let o;try{o=await n.showSaveFilePicker({types:x,suggestedName:m(e),startIn:l})}catch(g){return this.onPickerError(g)}'
    ask = 'let r;try{r=await t.showSaveFilePicker({types:x,startIn:n})}catch(o){return this.onPickerError(o)}'
    show = 'else{const o=await t.showDirectoryPicker({startIn:n});r=await this.fileSystemProvider.registerDirectoryHandle(o)}}catch(o){this.onPickerError(o)}'
    down = 'const l=o?.getModel();if(l)return void this.downloadTextModel(l)}}'
    name = ('getWorkspaceLabel(e,t){if(N(e)){if(oe&&!this.environmentService.remoteAuthority&&e.folders.length===1&&e.configuration&&'
            'x(e.configuration,this.environmentService))return this.doGetSingleFolderWorkspaceLabel(e.folders[0].uri,t);const r=j(e);')
    head = 'this._register(this.contextService.onDidChangeWorkspaceFolders(()=>{r(),this.updateWorkspaceTitleCase()})),'
    empty = 'when:D.and(HW.toNegated(),gF.toNegated()),group:"2_open",order:1});'
    parts = {
        "pick": (pick, {"المنبع": 'const t=c();if(!d.supported(t))return this.showUnsupportedBrowserWarning("open");let r;try{[r]=await t.showOpenFilePicker({multiple:!1})}catch{return}',
                        "«فتح ملفّ» يفتح الحوار": pick.replace("this.uploadAndOpenFiles()", 'this.showUnsupportedBrowserWarning("open")'),
                        "رفضُ الفتح يُبتلع": pick.replace("(o){return this.onPickerError(o)}", "{return}")}),
        "save": (save, {"المنبع": save.replace("(g){return this.onPickerError(g)}", "{return}")}),
        "ask": (ask, {"المنبع": ask.replace("(o){return this.onPickerError(o)}", "{return}"),
                      "يُقرأ خطأٌ آخر": ask.replace("onPickerError(o)", "onPickerError(r)")}),
        "show": (show, {"المنبع": show.replace("(o){this.onPickerError(o)}", "{}")}),
        "down": (down, {"المنبع": down.replace("return void this.downloadTextModel(l)", "{U(E.fromString(l.getValue()).buffer,m(l.uri));return}")}),
        "name": (name, {"المنبع": 'getWorkspaceLabel(e,t){if(N(e)){const r=j(e);',
                        "الاسمُ مع خادمٍ أيضًا": name.replace("!this.environmentService.remoteAuthority&&", ""),
                        "اسمُ أوّلِ مجلّدٍ من مجلّدات": name.replace("e.folders.length===1", "e.folders.length>0")}),
        "head": (head, {"المنبع": "", "الرأسُ يتبدّل وحالةُ الأحرف لا": head.replace(",this.updateWorkspaceTitleCase()", "")}),
        "empty": (empty, {"المنبع": "", "الزرُّ حيث يُفتح المجلّد": empty.replace("HW.toNegated()", "HW")}),
    }

    def bundle(part=None, bad=""):
        return "".join(bad if key == part else ok for key, (ok, _bad) in parts.items())
    good = bundle()
    cases = [("مرقَّعة", True, good), ("منبعيّة", False, "".join(bad["المنبع"] for _ok, bad in parts.values())),
             ("مكرَّرة", False, good + down)]
    for part, (ok, bad) in parts.items():
        for label, text in bad.items():
            assert text != ok, f"حالةُ «{part}: {label}» لا تغيّر المقطع"
            cases.append((f"{part}: {label}", False, bundle(part, text)))
    _judge_web_bundles(L2, L2._web_local_files_shipped, "ملفّات الجهاز", good, cases)


@check("مِجَسُّ L2 لعلامات التبويب في المتصفّح يعضّ على حزمٍ وهميّة (مرقَّعة · منبعيّة · كلُّ جزءٍ ساقطٌ وحدَه · لا حزمة) [T658]",
       subject="tests/bundle/check_injected.py")
def _l2_web_tabs_selftest():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t658", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # المقاطعُ من شجرةٍ مرقَّعةٍ صغّرها esbuild: ‏{الجزء: (بالرقعة، المنبعُ أو ما يُرفض)}.
    parts = {
        "claim": ("async initServices(){let e=new fo,t=await jYo(this.resolveWorkspace()),i=W();", "async initServices(){let e=new fo,t=this.resolveWorkspace(),i=W();"),
        "profile": ('return n&&i.push(["profile",n.name]),i.length?i:void 0', 'return n&&!n.isDefault&&i.push(["profile",n.name]),i.length?i:void 0'),
        "recovery": ('static{this.ID="workbench.contrib.mihrabTabRecovery"}', ""),
        "pick-lost": ('static{this.ID="workbench.contrib.mihrabFolderPickLost"}', ""),
        "picking": ("let a=await sKe.during(()=>s.showDirectoryPicker({startIn:o}));", "let a=await s.showDirectoryPicker({startIn:o});"),
        "lock": ('GYo="mihrab.tab.",$Yo="mihrab.tabWindow",', '$Yo="mihrab.tabWindow",'),
        "hidden": ('this._register(G(b.document,"visibilitychange",()=>{b.document.visibilityState==="hidden"&&this.backupNow()}))',
                   'this._register(G(b.document,"visibilitychange",()=>{b.document.visibilityState==="visible"&&this.backupNow()}))'),
    }

    def bundle(part=None):
        return "".join(bad if key == part else ok for key, (ok, bad) in parts.items())
    good = bundle()
    cases = [("مرقَّعة", True, good), ("منبعيّة", False, "".join(bad for _ok, bad in parts.values())), ("مكرَّرة", False, good + parts["claim"][0])]
    cases += [(f"بلا {part}", False, bundle(part)) for part in parts]
    _judge_web_bundles(L2, L2._web_tabs_shipped, "علامات التبويب", good, cases)


@check("مِجَسُّ L2 لألوان أوّل تشغيلٍ يعضّ على حزمٍ وهميّة (مشحونة · خلفيّةُ المنبع · جدولٌ واحد · لا حزمة) [T187 · T756]",
       subject="tests/bundle/check_injected.py", reads=[f"extensions/mihrab-themes/themes/mihrab-{k}-color-theme.json" for k in ("dark", "light")])
def _l2_first_launch_selftest():
    import importlib.util
    import shutil as _sh
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t187", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    dark, light = (json.loads(_read(os.path.join(ROOT, "extensions", "mihrab-themes", "themes", f"mihrab-{k}-color-theme.json")))["colors"]["editor.background"]
                   for k in ("dark", "light"))
    mj, table = f'var a="{light}",b="{dark}";', lambda c: f'x={{"editor.background":"{c}","a.b":"#000000"}};'
    first = 'y={"workbench.sideBar.location":"right","workbench.modernUI":!0};'
    tmp = tempfile.mkdtemp()
    real = L2._bundle_pair, L2.JS
    try:
        main, js = os.path.join(tmp, "mainImpl.js"), os.path.join(tmp, "wb.js")
        L2._bundle_pair, L2.JS = (lambda rel: main), js
        for label, want, m, w in (
            ("مشحونة", True, mj, table(dark) + table(light) + first),
            ("مشحونةٌ باقتباسٍ مائل", True, mj.replace('"', "`"), (table(dark) + table(light) + first).replace('"', "`")),
            ("خلفيّةُ المنبع", False, mj.replace(dark, "#1F1F1F"), table(dark) + table(light) + first),
            ("جدولُ الداكنة وحده", False, mj, table(dark) + first),
            ("بلا تخطيطٍ أوّل [T849]", False, mj, table(dark) + table(light)),
            ("التخطيطُ الأوّل يسارًا [T849]", False, mj, table(dark) + table(light) + first.replace('"right"', '"left"')),
            ("لا حزمة", False, None, table(dark) + table(light) + first),
        ):
            for path, text in ((main, m), (js, w)):
                if os.path.exists(path):
                    os.remove(path)
                if text is not None:
                    with open(path, "w", encoding="utf-8", newline="") as f:
                        f.write(text)
            try:
                L2._first_launch_colours_shipped()
                got = True
            except AssertionError:
                got = False
            assert got == want, f"مِجَسُّ L2 لألوان أوّل تشغيلٍ {'يرفض' if want else 'يقبل'} حالةَ «{label}»"
    finally:
        L2._bundle_pair, L2.JS = real
        _sh.rmtree(tmp, ignore_errors=True)


@check("مِجَسُّ L2 لمكان صفحات الإضافات في سفاري يعضّ على حزمٍ وهميّة (مرقَّعة · منبعيّة · كلُّ جزءٍ ساقطٌ وحدَه · لا حزمة) [T662]",
       subject="tests/bundle/check_injected.py")
def _l2_web_overlay_selftest():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t662", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # المقاطعُ من ملفّ الرقعة 062 مصغَّرًا بـesbuild: ‏(بالرقعة، المنبعُ أو طلبُ الدمج بلا إصلاحنا).
    parts = [
        ("()=>{this._manualSyncFrame.clear(),this._syncWithAnchors(),this._updateManualSync()}", "()=>{this._manualSyncFrame.clear(),this._syncWithAnchors()}"),
        ("this._updateClipping(t?.clippingContainer),this._updateZIndex(e),this._manualAnchorSync&&this._startManualSync(g(e))}",
         "this._updateClipping(t?.clippingContainer),this._updateZIndex(e)}"),
        ("const d=parseFloat(n.left)+a,u=parseFloat(n.top)+l,y=parseFloat(n.width)+h,m=parseFloat(n.height)+c;t.left=`${d}px`",
         "t.left=`${parseFloat(n.left)+a}px`,t.top=`${parseFloat(n.top)+l}px`,t.width=`${parseFloat(n.width)+h}px`"),
    ]
    good = "".join(ok for ok, _bad in parts)
    cases = [("مرقَّعة", True, good), ("منبعيّة", False, parts[1][1]), ("مكرَّرة", False, good + parts[0][0])]
    cases += [(f"الجزءُ {i + 1}", False, good.replace(ok, bad)) for i, (ok, bad) in enumerate(parts)]
    _judge_web_bundles(L2, L2._web_overlay_shipped, "صفحات الإضافات", good, cases)


@check("مِجَسُّ L2 لخطّافات المضيف في المتصفّح يعضّ على حزمٍ وهميّة (مرقَّعة · منبعيّة · كلُّ جزءٍ ساقطٌ وحدَه) [T450]",
       subject="tests/bundle/check_injected.py")
def _l2_web_host_hooks_selftest():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t450", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # من window.ts مصغَّرًا بـesbuild، بالرقعة وبلاها.
    head, tail = "this.openerService.setDefaultExternalOpener({openExternal:async e=>{", "let t=!1;if(this.browserEnvironmentService.options?.openerAllowedExternalUrlPrefixes){"
    ask = "if(await this.browserEnvironmentService.options?.externalURLOpener?.openExternal(e))return!0;"
    flush, usb = 'y.registerCommand("_workbench.flushStorage",e=>e.get(me).flush(de.SHUTDOWN)),', 'y.registerCommand("workbench.experimental.requestUsbDevice",'
    good = head + ask + tail + flush + usb
    cases = [("مرقَّعة", True, good), ("مرقَّعةٌ والقيمةُ رقم", True, good.replace("de.SHUTDOWN", "1")),
             ("منبعيّة", False, head + tail + usb), ("مكرَّرة", False, good + good),
             ("المضيفُ لا يُسأل", False, head + tail + flush + usb), ("الجوابُ لا يُنتظر", False, good.replace("if(await this", "if(this")),
             ("المضيفُ يُسأل بعنوانٍ آخر", False, good.replace("openExternal(e))", "openExternal(t))")),
             ("بلا أمرِ الحفظ", False, head + ask + tail + usb), ("حفظٌ ينتظر دورَه", False, good.replace("de.SHUTDOWN", "")), ("حفظٌ بلا سببه", False, good.replace("de.SHUTDOWN", "0"))]
    _judge_web_bundles(L2, L2._web_host_hooks_shipped, "خطّافات المضيف", good, cases)


@check("مِجَسّا L2 لموارد صفحات الإضافات من المضيف يعضّان على حزمٍ وهميّة (مرقَّعة · منبعيّة · كلُّ جزءٍ ساقطٌ وحدَه) [T450]",
       subject="tests/bundle/check_injected.py")
def _l2_web_resource_host_selftest():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t450r", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # من حزمةٍ كاملةٍ بناها esbuild من المصدر: ‏(بالرقعة، ما يُرفض).
    scheme = [
        ("if(!/^[a-z][a-z0-9+.-]*$/.test(n)||n===Z.http||n===Z.https||n===Z.file)throw new Error(`Webview resources cannot be served from the scheme '${n}'.`);", ""),
        ("function ADe(){return`'self' ${NP.scheme}://*.${lbo}`}", "const ADe=`'self' https://*.${lbo}`;"),
        ("s.scheme===Z.https||NP.isServedByHost&&s.scheme===NP.scheme&&s.authority.endsWith(`.${Cmi}`)?s:", "s.scheme===Z.https?s:"),
    ]
    window = scheme + [
        ("async open(){this.configuration.webviewResourceProvider&&NP.setScheme(this.configuration.webviewResourceProvider.scheme);let[e]=", "async open(){let[e]="),
        ("uiKind:Vt?2:1,webviewResourceScheme:NP.isServedByHost?NP.scheme:void 0}", "uiKind:Vt?2:1}"),
        ("let o=new O,r=this._environmentService.options?.webviewResourceProvider;r&&o.add(r.registerWebview(e,()=>t.contentOptions.localResourceRoots??[])),", "let o=new O,"),
        ('(this._options.disableServiceWorker||NP.isServedByHost)&&(r.disableServiceWorker="true"),', 'this._options.disableServiceWorker&&(r.disableServiceWorker="true"),'),
        ("NP.isServedByHost&&this._register(this._fileService.registerProvider(NP.scheme,e))}", "}"),
        ("{renderOutputPart:async(a,l,d,u,p)=>{let h=Xe();return this._mainThreadWebview.addWebview(h,d,", "{renderOutputPart:async(a,l,d,u,p)=>{let h=`chat-output-${++this._webviewHandlePool}`;return this._mainThreadWebview.addWebview(h,d,"),
        ("connect-src https:${PDe()};", "connect-src https:;"),
        ("default-src 'none'; ${l}${PDe()}; media-src https:${PDe()}; script-src", "default-src 'none'; ${l}; media-src https:; script-src"),
        ("default-src 'none'; img-src https:${PDe()}; media-src https:${PDe()}; script-src", "default-src 'none'; img-src https:; media-src https:; script-src"),
        ("allowedMediaProtocols:NP.isServedByHost?{override:[Z.http,Z.https,NP.scheme]}:void 0,", ""),
    ]
    worker = scheme + [
        ("t.webviewResourceScheme&&ol.setScheme(t.webviewResourceScheme);let Ms=d.set(pe.ExtHostWebviews,", "let Ms=d.set(pe.ExtHostWebviews,"),
        ("return!ol.isServedByHost||n===t?n:n.with({authority:`${this.#e}.${n.authority}`})}", "return n}"),
    ]
    rel = ("out", "vs", "workbench", "api", "worker", "extensionHostWorkerMain.js")
    for name, probe, parts, where in (("موارد الصفحات في النافذة", L2._web_resource_window_shipped, window, None),
                                      ("موارد الصفحات في عامل الإضافات", L2._web_resource_worker_shipped, worker, rel)):
        good = "".join(ok for ok, _bad in parts)
        cases = [("مرقَّعة", True, good), ("منبعيّة", False, "".join(bad for _ok, bad in parts)), ("مكرَّرة", False, good + parts[-1][0])]
        cases += [(f"الجزءُ {i + 1}", False, good.replace(ok, bad)) for i, (ok, bad) in enumerate(parts)]
        if where is None:
            cases.append(("الجذورُ تُؤخذ مرّةً لا لحظةَ السؤال", False, good.replace("()=>t.contentOptions.localResourceRoots??[]", "t.contentOptions.localResourceRoots??[]")))
        _judge_web_bundles(L2, probe, name, good, cases, where)


@check("مِجَسُّ L2 للمعرّفات المحجوزة في المتصفّح يعضّ على حزمٍ وهميّة (مرقَّعة · منبعيّة · كلُّ جزءٍ ساقطٌ وحدَه) [T451]",
       subject="tests/bundle/check_injected.py")
def _l2_web_reserved_selftest():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t451", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # المقاطعُ من ملفّ الرقعة 064 مصغَّرًا بـesbuild: ‏(بالرقعة، بلاها).
    parts = [
        ("this.reservedExtensionIds=new Set(m.reservedExtensionIds?.map(L=>L.toLowerCase())),w&&", "w&&"),
        ("void 0,o);this.assertNotReserved(s.identifier);const i=await", "void 0,o),i=await"),
        ("async addWebExtension(e,o){this.assertNotReserved(e.identifier);const t=!!", "async addWebExtension(e,o){const t=!!"),
        ('return this.reservedExtensionIds.has(o)||this.reservedExtensionIds.size>0&&o.includes("%")}', "return this.reservedExtensionIds.has(o)}"),
        ('scanning",i);continue}if(this.isReserved(n.identifier)){this.logService.info(', 'scanning",i);continue}let c;'),
        ("return{...s.manifest,id:e,identifier:new yi(e),isBuiltin:s.type===0", "return{id:e,identifier:new yi(e),isBuiltin:s.type===0,...s.manifest"),
        ("if(!e.isBuiltin&&!e.isUserBuiltin&&this._productService.reservedExtensionIds?.some(r=>yi.equals(r,e.identifier)))return!1;", ""),
    ]
    good = "".join(ok for ok, _bad in parts)
    cases = [("مرقَّعة", True, good), ("منبعيّة", False, "".join(bad for _ok, bad in parts)), ("مكرَّرة", False, good + parts[1][0])]
    cases += [(f"الجزءُ {i + 1}", False, good.replace(ok, bad)) for i, (ok, bad) in enumerate(parts)]
    _judge_web_bundles(L2, L2._web_reserved_shipped, "المعرّفات المحجوزة", good, cases)


@check("مِجَسّاتُ L2 النصّيّة: كلُّ مسارٍ في جدولها داخل التطبيق المبنيّ أو ناتج التصغير، لا نسبيٌّ إلى مجلّد التشغيل [T907]",
       subject="tests/bundle/check_injected.py")
def _l2_marker_paths_in_app():
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_t907", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    assert L2.BUNDLE_MARKERS, "جدولُ المِجَسّات فارغ"
    roots = tuple(os.path.normpath(p) + os.sep for p in (L2.APP, L2.MIN_OUT))
    stray = [f"{desc}: {path}" for desc, path, _needle, _minc in L2.BUNDLE_MARKERS
             if not os.path.normpath(path).startswith(roots)]
    assert not stray, "مِجَسٌّ مسارُه خارج التطبيق المبنيّ، فيقول «ملفّ الحزمة مفقود» في كلّ بناء: " + " · ".join(stray)


@check("مِجَسُّ L2 لهويّة الإضافة (084) يعضّ على حزمٍ وهميّة (مرقَّعة · منبعيّة · ناقصة · غائبة) [SEC-2]",
       subject="tests/bundle/check_injected.py")
def _l2_extension_identity_selftest():
    import importlib.util
    import shutil
    import tempfile
    spec = importlib.util.spec_from_file_location(
        "_mihrab_check_injected_sec2", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    L2 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(L2)
    # المقطعان من ملفّ الرقعة 084 مصغَّرًا بـesbuild، ومن حزمة المنبع.
    ours = "return{...u.manifest,id:e,identifier:new oe(e),isBuiltin:u.type===0,preRelease:u.preRelease}"
    theirs = "return{id:e,identifier:new oe(e),isBuiltin:u.type===0,preRelease:u.preRelease,...u.manifest}"
    tmp = tempfile.mkdtemp()
    try:
        web = os.path.join(tmp, "web")
        L2.JS, L2._AUX_SESSIONS_JS = os.path.join(tmp, "desktop.js"), os.path.join(tmp, "sessions.js")
        wants = {L2.JS: 2, L2._AUX_SESSIONS_JS: 2, os.path.join(web, "out", "server-main.js"): 1}
        os.makedirs(os.path.join(web, "out"))

        def put(path, parts):
            with open(path, "w", encoding="utf-8", newline="") as f:
                f.write("x();" + ";".join(parts) + ";y();")

        def accepts():
            try:
                L2._extension_identity_shipped()
                return True
            except AssertionError:
                return False
        L2._web_dir = lambda: web
        for path, n in wants.items():
            put(path, [ours] * n)
        assert accepts(), "مِجَسُّ L2 (هويّة الإضافة) يرفض حزمًا مرقَّعة"
        for path, n in wants.items():
            name = os.path.basename(path)
            for label, parts in (("منبعيّة", [theirs] * n), ("ناقصة", [ours] * (n - 1) + [theirs]), ("زائدة", [ours] * (n + 1))):
                put(path, parts)
                assert not accepts(), f"مِجَسُّ L2 (هويّة الإضافة) يقبل حزمةً {label}: {name}"
            os.remove(path)
            assert not accepts(), f"مِجَسُّ L2 (هويّة الإضافة) يقبل حزمةً غائبة: {name}"
            put(path, [ours] * n)
        L2._web_dir = lambda: None
        assert accepts(), "مِجَسُّ L2 (هويّة الإضافة) يرفض بناءً بلا خادم"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
