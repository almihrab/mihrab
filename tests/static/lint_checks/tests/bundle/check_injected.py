# -*- coding: utf-8 -*-
"""‏`tests/bundle/check_injected.py`: مِجَسّا L2 لنصوص نافذة الوكلاء [BR-09] ولمؤشّر «يعمل…» [NLS-02] يعضّان على
حزمٍ وهميّة — سليمةٌ تمرّ، وكلُّ عطبٍ يُعرف يحمرّ.

نُقل من langpack.py [TST-04].
"""
import json
import os
import re

from lint_checks._nls_bake import _progress_l2, _progress_write_out
from lint_checks._framework import ROOT, _read, check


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
