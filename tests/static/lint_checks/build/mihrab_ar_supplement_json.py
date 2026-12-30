# -*- coding: utf-8 -*-
"""‏`build/mihrab_ar_supplement.json`: ما يُخبَز منه عربيٌّ صادق — نصوصُ نافذة الوكلاء التي تعني المحرّر والتي تعني المنتج [BR-09]،
ونصوصُ مؤشّر «يعمل…» وإعداداتُه [NLS-02]. يُشغَّل الخَبزُ نفسُه على شجرةٍ صغيرةٍ ويُقاس ما خبزه. ويقيس الفحصُ الثالث
(‏`_ar_supplement`) الملفَّ كلَّه: JSON صالح، وقيمٌ نصّيّةٌ بلا محارفَ خفيّة، تكافئ الإنجليزيّةَ في الحوامل والبنية وحرفِ
الاختصار، والخَبزُ (‏`build/bake_nls_arabic.py`) يشير إليه. ونصوصُنا العربيّة لا تأمر بأمرٍ ليس أمرَنا [BR-06].

نُقل من langpack.py، والفحصان الثالث والرابع من نقطة الدخول [TST-04]؛ ومِجَسّا L2 اللذان يقيسان به في lint_checks/tests/bundle/check_injected.py.
يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module build.mihrab_ar_supplement_json` (ثوانٍ)، و`--where build/mihrab_ar_supplement.json` يسردها.
"""
import json
import os
import re
import sys

from lint_checks._nls_bake import _progress_l2, _progress_write_out
from lint_checks._framework import BUILD, ROOT, _product, _read, check


@check("نصوصُ نافذة الوكلاء التي تعني المحرّر تُخبَز «المحرّر» بالمصدر، لا «محراب» ولا إنجليزيّة [BR-09]",
       subject="build/mihrab_ar_supplement.json",
       reads=["build/bake_nls_arabic.py", "extensions/language-pack-ar/translations/main.i18n.json", "assets/branding/manifest.py"])
def _agents_editor_texts_baked():
    """نافذةُ الوكلاء تسمّي نافذةَ المحرّر «VS Code». وتطبيعُ الاسم وحده يُخرج «فتح محراب» من داخل محراب نفسِه،
    ويُبقي «Return to محراب Editor» إنجليزيّةً لأنّها بلا ترجمة (قِيس على بناءٍ حقيقيّ). فالعربيّةُ «المحرّر».

    ولا يكفي أن يُقرأ الملفُّ التكميليّ: في الخَبز يفوز مفتاحُ حزمة اللغة على نصّ الملفّ التكميليّ، و`openInVSCode`
    في الحزمة. فيُشغَّل `bake_nls_arabic.py` نفسُه على شجرةٍ صغيرة فيها حزمتُنا ومفاتيحُ الجدول، ويُقاس ما خبزه.
    وفي الجدول `openInVSCode` من وحدةٍ لا تعرفها الحزمة («Open in Editor»): يأخذ ترجمتَه بارتداد المفتاح، وهذا لا
    يعمل إلّا إن اتّفقت ترجماتُ المفتاح في الحزمة كلُّها.
    """
    import shutil
    import subprocess
    import tempfile
    from lint_checks._framework import B, _upstream
    rows = list(B.BRANDING_AGENTS_EDITOR_TEXTS)
    assert len(rows) >= 11, f"جدولُ BRANDING_AGENTS_EDITOR_TEXTS فيه {len(rows)} صفًّا — يقيس أقلَّ ممّا صُنع له"
    for _mod, key, _en, ar in rows:
        assert "المحرّر" in ar and not re.search(r"[A-Za-z]", ar) and "محراب" not in ar, (
            f"‏{key}: «{ar}» — تُقال «المحرّر» بالعربيّة، لا اسمُ المنتج ولا إنجليزيّة [BR-09]")
        # المصدرُ بالاسم لا بنفي صيغ الأمر: «اعرض» و«تحقّق» وأخواتُها أكثرُ من أن يُحصى نفيُها.
        assert ar.split()[0] in ("فتح", "العودة", "التحقّق"), (
            f"‏{key}: «{ar}» لا يبدأ بمصدرٍ معروف (بصيغة الأمر؟) — أوامرُ الواجهة بالمصدر [BR-09]")
    # المنبعُ ما زال يقول ذلك: نصٌّ تغيّر في المنبع يترك الجدولَ يقيس نصًّا لا يُعرَض.
    for mod, key, en, _ar in rows:
        p = _upstream(f"vscode/src/{mod}.ts", f"نصُّ {key} في المنبع [BR-09]")
        if p is None:
            continue
        pat = r"localize2?\(\s*'" + re.escape(key) + r"',\s*(['\"])" + re.escape(en) + r"\1"
        assert re.search(pat, _read(p)), f"‏{mod}.ts: لا ‎localize('{key}', \"{en}\")‎ — تغيّر نصُّ المنبع [BR-09]"
    groups = {}
    for mod, key, en, ar in rows:
        groups.setdefault(mod, []).append((key, en, ar))
    nls_keys = [[mod, [k for k, _e, _a in items]] for mod, items in groups.items()]
    ordered = [(mod, k, e, a) for mod, items in groups.items() for k, e, a in items]
    tmp = tempfile.mkdtemp(prefix="mihrab-br09-")
    try:
        out = os.path.join(tmp, "out")
        tr = os.path.join(tmp, "extensions", "language-pack-ar", "translations")
        os.makedirs(out)
        os.makedirs(tr)
        shutil.copyfile(os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json"),
                        os.path.join(tr, "main.i18n.json"))
        with open(os.path.join(out, "nls.keys.json"), "w", encoding="utf-8") as f:
            json.dump(nls_keys, f, ensure_ascii=False)
        with open(os.path.join(out, "nls.messages.json"), "w", encoding="utf-8") as f:
            json.dump([e for _m, _k, e, _a in ordered], f, ensure_ascii=False)
        r = subprocess.run([sys.executable, "-B", os.path.join(BUILD, "bake_nls_arabic.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"bake_nls_arabic.py فشل على الشجرة الصغيرة: {(r.stderr or r.stdout).strip()[-300:]}"
        with open(os.path.join(out, "nls.messages.json"), encoding="utf-8") as f:
            baked = json.load(f)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    assert len(baked) == len(ordered), f"الخَبزُ أعاد {len(baked)} رسالةً لا {len(ordered)}"
    bad = [f"{mod.rsplit('/', 1)[-1]} ‏{key}: «{got}» لا «{ar}»" for (mod, key, _e, ar), got in zip(ordered, baked)
           if got != ar]
    assert not bad, ("نصوصُ نافذة الوكلاء لا تُخبَز «المحرّر» [BR-09] (العربيّةُ في build/mihrab_ar_supplement.json، "
                     "و`openInVSCode` في حزمة اللغة بكلّ وحداتها):\n    " + "\n    ".join(bad))


@check("نصوصُ نافذة الوكلاء التي تعني المنتج تُخبَز عربيّةً، وأسماءُ الأزرار فيها كما تُعرض [BR-09]",
       subject="build/mihrab_ar_supplement.json",
       reads=["build/bake_nls_arabic.py", "extensions/language-pack-ar/translations/main.i18n.json", "assets/branding/manifest.py", "tests/bundle/check_injected.py"])
def _agents_product_texts_baked():
    """كانت بلا ترجمة، فيُخرج تطبيعُ الاسم خليطًا: «محراب Customizations» و«cannot be edited in محراب». يُشغَّل الخَبزُ
    نفسُه على شجرةٍ صغيرةٍ فيها النصوصُ وأسماءُ الأزرار التي تذكرها، ويُقاس بمِجَسّ L2. والعربيّةُ تقول ما في محراب: قائمةُ
    اختيار طريقة الاتّصال لا يرسمها المنبعُ حين يكون `quality` ‏`stable`، وهو ما يُشحن، فلا يصفها الشرح."""
    import contextlib
    import io
    import shutil
    import subprocess
    import tempfile
    from lint_checks._framework import B, _upstream
    table = list(B.BRANDING_AGENTS_PRODUCT_TEXTS)
    assert len(table) >= 19, f"جدولُ BRANDING_AGENTS_PRODUCT_TEXTS فيه {len(table)} صفًّا — يقيس أقلَّ ممّا صُنع له [BR-09]"
    supp = json.load(open(os.path.join(BUILD, "mihrab_ar_supplement.json"), encoding="utf-8"))
    rows, errs = [], []
    for mod, key, head in table:
        # النصُّ كاملًا إن كان قصيرًا، وإلّا أوّلُه؛ وما لا يحتاج الملفَّ التكميليّ بأوّله.
        hits = [en for en in supp if en == head] or [en for en in supp if en.startswith(head)]
        if key in B.BRANDING_AGENTS_PRODUCT_NO_SUPPLEMENT:
            hits = [head]
        if len(hits) != 1:
            errs.append(f"‏{key}: {len(hits)} نصًّا في الملفّ التكميليّ يبدأ بـ«{head}» لا نصٌّ واحد")
            continue
        rows.append((mod, key, hits[0], key not in B.BRANDING_AGENTS_PRODUCT_NO_SUPPLEMENT))
    labels = sorted({(m, k, en, True) for _h, m, k, en in B.BRANDING_AGENTS_HELP_LABELS})
    for mod, key, en, whole in rows + labels:
        p = _upstream(f"vscode/src/{mod}.ts", f"نصُّ {key} في المنبع [BR-09]")
        pat = r"localize2?\(\s*'" + re.escape(key) + r"',\s*\"" + re.escape(en.replace('"', '\\"')) + ("\"" if whole else "")
        if p is not None and not re.search(pat, _read(p)):
            errs.append(f"‏{mod.rsplit('/', 1)[-1]}.ts: لا ‎localize('{key}', …)‎ بنصّ الجدول — تغيّر نصُّ المنبع")
    assert not errs, "نصوصُ نافذة الوكلاء التي تعني المنتج [BR-09]:\n    " + "\n    ".join(errs)
    tmp = tempfile.mkdtemp(prefix="mihrab-br09p-")
    try:
        out = os.path.join(tmp, "out")
        tr = os.path.join(tmp, "extensions", "language-pack-ar", "translations")
        os.makedirs(out)
        os.makedirs(tr)
        shutil.copyfile(os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json"),
                        os.path.join(tr, "main.i18n.json"))
        _progress_write_out(out, [r[:3] for r in rows + labels])
        r = subprocess.run([sys.executable, "-B", os.path.join(BUILD, "bake_nls_arabic.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"bake_nls_arabic.py فشل على الشجرة الصغيرة: {(r.stderr or r.stdout).strip()[-300:]}"
        L2 = _progress_l2()
        L2.APP = tmp
        with contextlib.redirect_stdout(io.StringIO()):
            L2._agents_product_texts_shipped()
        # والمخبوزُ هو عربيّةُ الملفّ التكميليّ نفسُها: مدخلٌ في حزمة اللغة للوحدة نفسِها يفوز عليها، فتُشحن عربيّةٌ لا
        # صلةَ لها، ومِجَسُّ L2 لا يرى إلّا أنّها عربيّة. ومثلُه مفتاحٌ من وحدةٍ أخرى إن عادت استعارتُه في الخَبز.
        with open(os.path.join(out, "nls.keys.json"), encoding="utf-8") as f:
            flat = [(m, k) for m, ks in json.load(f) for k in ks]
        with open(os.path.join(out, "nls.messages.json"), encoding="utf-8") as f:
            baked = dict(zip(flat, json.load(f)))
        other = [f"‏{key}: «{baked[(mod, key)][:60]}»" for mod, key, en, whole in rows if whole and baked[(mod, key)] != supp[en]]
        assert not other, "نصوصٌ تُخبَز من غير الملفّ التكميليّ (مدخلٌ في حزمة اللغة يغلبه؟) [BR-09]:\n    " + "\n    ".join(other)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


@check("مؤشّرُ «يعمل…» وإعداداتُه تُخبَز عربيّةً صادقة: لا إنجليزيّة، ولا «محراب mark»، والافتراضُ باسمه وقيمتِه [NLS-02]",
       subject="build/mihrab_ar_supplement.json",
       reads=["build/bake_nls_arabic.py", "extensions/mihrab-shell/package.json", "extensions/language-pack-ar/translations/main.i18n.json", "assets/branding/manifest.py", "tests/bundle/check_injected.py"])
def _progress_texts_baked():
    """نصوصُ مؤشّر «يعمل…» أحدثُ من حزمة اللغة، فكانت إنجليزيّةً، وما يذكر علامةَ VS Code منها صار بتطبيع الاسم
    «the محراب mark» (قِيس على بناء 1.143.18298). العربيّةُ في الملفّ التكميليّ بمفتاح النصّ الإنجليزيّ: نصٌّ يتغيّر
    في المنبع يفقد ترجمتَه صامتًا، فيُقابَل المنبعُ إن وُجد، ويُشغَّل الخَبزُ نفسُه على شجرةٍ صغيرة ويُقاس بمِجَسّ L2.
    والأوصافُ تقول افتراضَ محراب باسمه وقيمتِه: قيمةٌ تتغيّر في القشرة تُحمِّر هنا قبل أن يكذب الوصف."""
    import shutil
    import subprocess
    import tempfile
    from lint_checks._framework import B, _upstream
    rows = list(B.BRANDING_PROGRESS_TEXTS)
    assert len(rows) >= 28, f"جدولُ BRANDING_PROGRESS_TEXTS فيه {len(rows)} صفًّا — يقيس أقلَّ ممّا صُنع له [NLS-02]"
    supp = json.load(open(os.path.join(BUILD, "mihrab_ar_supplement.json"), encoding="utf-8"))
    full, errs = [], []
    for mod, key, head in rows:
        # النصُّ كاملًا إن كان قصيرًا («1 subagent» بادئةُ «1 subagent running»)، وإلّا أوّلُه.
        hits = [en for en in supp if en == head] or [en for en in supp if en.startswith(head)]
        if len(hits) != 1:
            errs.append(f"‏{key}: {len(hits)} نصًّا في الملفّ التكميليّ يبدأ بـ«{head}» لا نصٌّ واحد")
            continue
        full.append((mod, key, hits[0]))
        p = _upstream(f"vscode/src/{mod}.ts", f"نصُّ {key} في المنبع [NLS-02]")
        if p is not None and not re.search(r"localize2?\(\s*'" + re.escape(key) + r"',\s*\"" + re.escape(hits[0]) + "\"",
                                           _read(p)):
            errs.append(f"‏{mod.rsplit('/', 1)[-1]}.ts: لا ‎localize('{key}', …)‎ بنصّ الملفّ التكميليّ — تغيّر نصُّ المنبع")
    assert not errs, "نصوصُ مؤشّر «يعمل…» [NLS-02]:\n    " + "\n    ".join(errs)
    # الافتراضُ الذي تقوله الأوصاف هو ما تضبطه القشرة.
    shell = json.load(open(os.path.join(ROOT, "extensions", "mihrab-shell", "package.json"), encoding="utf-8"))
    value = shell["contributes"]["configurationDefaults"]["chat.experimental.persistentProgress"]
    said = f"«{B.BRANDING_PROGRESS_DEFAULT_AR}» ({value})"
    for mod, key, en in full:
        if key in ("chat.persistentProgress", "chat.experimental.persistentProgress"):
            assert said in supp[en], f"‏{key}: الوصفُ لا يقول افتراضَ محراب {said} — قيمةُ القشرة تغيّرت أو الوصف [NLS-02]"
    # والاسمُ اسمُ **تلك** القيمة في القائمة، لا اسمٌ ثابتٌ لقيمةٍ أخرى.
    label_key = f"chat.progressAnimation.{value}.label"
    label = [supp[en] for _m, key, en in full if key == label_key]
    assert label == [B.BRANDING_PROGRESS_DEFAULT_AR], (
        f"اسمُ قيمة القشرة ‏{value} في القائمة {label} لا «{B.BRANDING_PROGRESS_DEFAULT_AR}» الذي تذكره الأوصاف [NLS-02]")
    tmp = tempfile.mkdtemp(prefix="mihrab-nls02-")
    try:
        out = os.path.join(tmp, "out")
        tr = os.path.join(tmp, "extensions", "language-pack-ar", "translations")
        os.makedirs(out)
        os.makedirs(tr)
        shutil.copyfile(os.path.join(ROOT, "extensions", "language-pack-ar", "translations", "main.i18n.json"),
                        os.path.join(tr, "main.i18n.json"))
        _progress_write_out(out, full)
        r = subprocess.run([sys.executable, "-B", os.path.join(BUILD, "bake_nls_arabic.py"), tmp],
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        assert r.returncode == 0, f"bake_nls_arabic.py فشل على الشجرة الصغيرة: {(r.stderr or r.stdout).strip()[-300:]}"
        L2 = _progress_l2()
        L2.APP = tmp
        import contextlib
        import io
        with contextlib.redirect_stdout(io.StringIO()):
            L2._progress_texts_shipped()
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ── الملفّ التكميليّ صالحٌ ومتكافئ وموصولٌ بالخَبز (من نقطة الدخول)
# نصوصٌ تبقى كالإنجليزيّة: أسماءُ منتجاتٍ واختصاراتٌ ومفاتيح. وما عداها بلا حرفٍ عربيٍّ ترجمةٌ ضاعت.
_SUPP_LATIN = frozenset((
    "Alt+Enter", "CRLF", "Claude", "Claude Code: {0}", "Colab", "Copilot", "Copilot Business", "Copilot CLI", "Copilot CLI: {0}",
    "Copilot Chat", "Copilot Enterprise", "Copilot Free", "Copilot Max", "Copilot Pro", "Copilot Pro+", "GitHub", "HTTP", "HTTPS",
    "Jupyter", "LF", "Letter", "MCP", "PID", "SSH...", "VSIX", "Windsurf",
))
# ما يُسقطه نصٌّ من الإنجليزيّة عمدًا أو يغيّره: (أوّلُ الإنجليزيّة، الناقص، الزائد، السبب).
_SUPP_RESHAPED = (
    ("{0} archived turn{1} hidden.", ["{1}"], [], "حرفُ s لجمع الإنجليزيّة"),
    ("When enabled, the agent host persists every emitted OTel span", ["`Export Agent Host Traces Database`"],
     ["`تصدير قاعدة بيانات تتبّعات مضيف الوكيل`"], "اسمُ أمرٍ يظهر بالعربيّة"),
)
# نصوصٌ تبقى إنجليزيّةً عمدًا (أوّلُ كلٍّ منها)، فلا يُضاف لها مدخلٌ في الملفّ.
_SUPP_KEEP_ENGLISH = (
    # تدخل مستودعَ المستخدم أو تُنشر على GitHub بلا أن يراها قبل ذلك، ويقرؤها غيرُه: رسائلُ إيداعٍ وstash ومتنُ طلب السحب.
    "WIP: Save changes before checking out {0}", "WIP: Changes before checking out {0}", "Agent Host changes for {0}",
    "Created from `{0}` targeting `{1}`.", "Saving uncommitted changes before archiving session",
    # موجّها مقارنة الجلسات، وما يُحقن فيهما: تعريبُ بعضها يخلط اللغتين في رسالةٍ واحدةٍ إلى النموذج.
    # ويُحقن فيهما أيضًا اسمُ المحاولة «Attempt {0} ({1})»، وهو عربيٌّ لأنّه يظهر في الواجهة.
    "Judge implementation comparison `{0}`.", "Synthesize the strongest parts of comparison `{0}`",
    "\n\n## Additional synthesis instructions", "\n\n## Strong points from other attempts",
    "No Judge explanation is available;", "Code quality: {0}", "Comparison: {0}", "Solution: {0}", "Validation: {0}", "Winning attempt",
)
# زيادةٌ مقصودةٌ على الأصل: الطلبُ العربيّ قد يجعل الوكيلَ يكتب طلبَ السحب بالعربيّة في مستودعٍ إنجليزيّ.
_SUPP_PR_LANGUAGE = ("Generate a title and description that summarize the changes.", "باللغة المستعملة في المستودع")
# ما يجب أن يبقى بحروفه: الحاملُ والأيقونةُ ووجهةُ الرابط والشيفرةُ والأمرُ والسطرُ الجديد، ووسمُ الاختصار، واسمٌ منقَّطٌ كـeditor.fontSize.
# وre.ASCII ليُرى الاسمُ وقد التصق به حرفُ جرٍّ عربيّ.
_SUPP_TOKENS = re.compile(r"\{\d+\}|\$\([\w~-]+\)|\]\([^)\s]*\)|`[^`]*`|command:[\w.-]+|\n|<keybinding:[^>]*>"
                          r"|(?<![\w.])(?!e\.g\b|i\.e\b)[a-z]\w*(?:\.[A-Za-z]\w*)+", re.ASCII)
# أقلُّ عددٍ يُقبل: حذفُ مئاتٍ يعيدها إنجليزيّةً ولا يكسر شيئًا. يُرفع حين يكبر الملفّ، ولا يُخفض إلّا بحذفٍ مقصود.
_SUPP_MIN = 8900


def _supplement_pairs(pairs):
    seen = {}
    for k, v in pairs:
        assert k not in seen, f"مفتاحٌ مكرّر، وJSON يأخذ الأخيرَ بصمت: {k!r}"
        seen[k] = v
    return seen


def _supplement_token_errors(en, ar):
    from collections import Counter
    want, got = Counter(_SUPP_TOKENS.findall(en)), Counter(_SUPP_TOKENS.findall(ar))
    lost, extra = sorted((want - got).elements()), sorted((got - want).elements())
    for head, less, more, _why in _SUPP_RESHAPED:
        if en.startswith(head):
            return [] if (lost, extra) == (less, more) else [f"استثناؤه في _SUPP_RESHAPED لا يطابقه: ناقصٌ {lost}، وزائدٌ {extra}"]
    return [f"ناقصٌ {lost}، وزائدٌ {extra}"] if lost or extra else []


@check("الملفّ التكميليّ للترجمة: JSON صالح، قيم نصّيّة غير فارغة، تكافؤ الحوامل، ووصل الخبز به",
       subject="build/mihrab_ar_supplement.json", reads=["build/bake_nls_arabic.py"])
def _ar_supplement():
    import re as _re
    supp_path = os.path.join(BUILD, "mihrab_ar_supplement.json")
    assert os.path.isfile(supp_path), "الملفّ التكميليّ mihrab_ar_supplement.json مفقود"
    data = json.load(open(supp_path, encoding="utf-8"), object_pairs_hook=_supplement_pairs)
    assert isinstance(data, dict), "الملفّ التكميليّ ليس كائن JSON"
    assert len(data) >= _SUPP_MIN, f"الملفّ التكميليّ فيه {len(data)} نصًّا، وأقلُّ المقبول {_SUPP_MIN}: ضاعت ترجمات؟"
    stale = sorted(_SUPP_LATIN - set(data)) + [h for h, *_ in _SUPP_RESHAPED if not any(k.startswith(h) for k in data)]
    assert not stale, f"استثناءٌ لا نصَّ له في الملفّ، فاحذفه: {stale}"
    kept = [en for en in data if en.startswith(_SUPP_KEEP_ENGLISH)]
    assert not kept, f"نصٌّ يبقى إنجليزيًّا عمدًا (_SUPP_KEEP_ENGLISH)، فاحذف مدخله: {kept}"
    assert _SUPP_PR_LANGUAGE[1] in data.get(_SUPP_PR_LANGUAGE[0], ""), \
        f"طلبُ إنشاء طلب السحب لا يقول بأيّ لغةٍ يُكتب العنوانُ والوصف: {_SUPP_PR_LANGUAGE[0]!r}"
    mnem = _re.compile(r"&&(.)")
    # محارف تنسيق غير مرئيّة تلوّث النصّ العربيّ بصمت (لا مكان لها في هذه السلاسل):
    # واصلة ليّنة، مسافة/واصل/فاصل صفريّ العرض، واصل الكلمات، BOM. (ترميز صريح — لا محارف
    # غير مرئيّة في الكود نفسه.)
    INVISIBLE = {
        0x00AD: "SOFT-HYPHEN", 0x200B: "ZWSP", 0x200C: "ZWNJ",
        0x200D: "ZWJ", 0x2060: "WORD-JOINER", 0xFEFF: "BOM",
    }
    for en, ar in data.items():
        assert isinstance(en, str) and isinstance(ar, str) and ar, f"زوج غير نصّيّ/فارغ: {en!r}"
        for cp, nm in INVISIBLE.items():
            assert chr(cp) not in ar, f"محرف غير مرئيّ ({nm}) في الترجمة: {en!r}"
        assert _re.search(r"[\u0621-\u064a]", ar) or (en in _SUPP_LATIN and ar == en) or not _re.search(r"[^\W\d_]", _SUPP_TOKENS.sub("", en)), \
            f"بلا حرفٍ عربيّ، وليس في _SUPP_LATIN: {en!r}"
        # تكافؤ الحوامل وأخواتها كـmultiset (لا set) — يمسك اختلال العدد المكرَّر ({0}...{0}).
        errs = _supplement_token_errors(en, ar)
        assert not errs, f"اختلال حوامل بين الإنجليزيّة والعربيّة، أو أيقونةٍ أو رابطٍ أو سطر: {errs[0]}: {en!r}"
        # تكافؤ بنية الماركداون/المعرّفات الحرفيّة: رابط `](`، backtick، وبادئة الرابط http.
        for tok in ("](", "`", "http"):
            assert en.count(tok) == ar.count(tok), \
                f"اختلال بنية «{tok}» بين الإنجليزيّة والعربيّة: {en!r}"
        # علامة اختصار &&: يجب بقاء حرف الوصول اللاتينيّ نفسه (لا مجرّد وجود &&).
        assert {c.lower() for c in mnem.findall(en)} == {c.lower() for c in mnem.findall(ar)}, \
            f"اختلّ حرف اختصار && بين الإنجليزيّة والعربيّة: {en!r}"
    # الخبز يجب أن يشير إلى اسم الملفّ التكميليّ (وإلّا فالوصل مقطوع).
    bake_src = _read(os.path.join(BUILD, "bake_nls_arabic.py"))
    assert "mihrab_ar_supplement.json" in bake_src, "bake_nls_arabic.py لا يشير إلى الملفّ التكميليّ"


# ── نصوصُنا العربيّة تسمّي أمرَنا [BR-06] (من نقطة الدخول)
@check("نصوصُنا العربيّةُ لا تأمر بأمرٍ ليس أمرَنا [BR-06]",
       subject="build/mihrab_ar_supplement.json", reads=["product-overrides/product.json"])
def _our_arabic_text_names_our_own_binary():
    """‏رسالةٌ تعلّم المستخدمَ أمرًا **غيرَ موجودٍ على جهازه** — وكتبناها نحن.

    قِيست في `build/mihrab_ar_supplement.json` (وهو **من عندنا**، لا من المنبع):

        «لم يُعثَر على أنفاق تطوير… ابدأ نفقًا بـ'code tunnel' على جهاز آخر.»

    و`code` ليس ثنائيَّنا: ثنائيُّنا `mihrab` و`mihrab-tunnel`. فالمستخدمُ الذي
    يطيع الرسالةَ حرفيًّا يقرأ `command not found` **بالإنجليزيّة** — أي تُنفَق
    ثقتُه مرّتَين: في الفشل، وفي اكتشاف أنّ المنتَجَ لا يعرف اسمَ نفسِه.

    وهو المعيارُ عينُه الذي يطبّقه `publish_server.sh` على البايتات حين يرفض
    أرشيفَ `vscodium-…` («هذا ليس خادمَنا») — مطبَّقًا هناك وغائبًا عن النصّ.
    """
    import json as _json
    sup = os.path.join(ROOT, "build", "mihrab_ar_supplement.json")
    assert os.path.isfile(sup), (
        "‏[BR-06] `build/mihrab_ar_supplement.json` غائب — والفحصُ يقيس صفرًا")
    _d = _json.loads(_read(sup))
    _app = _product()["applicationName"]
    # أسماءُ ثنائيّاتِ المنبع التي قد تتسلّل إلى نصٍّ نكتبه نحن.
    _foreign = ("code tunnel", "code serve-web", "code-server", "codium tunnel",
                "codium serve-web", "code-tunnel")
    _bad = []
    for _k, _v in _d.items():
        if not isinstance(_v, str):
            continue
        for _f in _foreign:
            if _f in _v:
                _bad.append((_f, _v[:80]))
    assert not _bad, (
        "‏[BR-06] نصٌّ عربيٌّ من عندنا يأمر بأمرِ منبعٍ لا وجودَ له على جهاز "
        "المستخدم:\n   "
        + "\n   ".join("«" + f + "» في: " + v for f, v in _bad)
        + "\n   وثنائيُّنا «" + _app + "» — فالمستخدمُ الذي يطيع الرسالةَ يقرأ "
        "`command not found` بالإنجليزيّة، ويكتشف أنّ المنتَجَ لا يعرف اسمَ نفسِه.")
