# -*- coding: utf-8 -*-
"""فحصُ `build/patch_xterm_bidi.py` [DR-08]: ورقةُ الاتّجاه ورقعةُ xterm معًا لا واحدةَ بلا أختها — الورقةُ تقلب التخطيط
والمرقِّعُ يقلب حسابَ الأعمدة، موصولٌ لشجرتَي المكتبيّ والويب وقبل التحزيم في node_modules.asar. ورقةُ الاتّجاه
`patches/mihrab-rtl.css` و`build/build.sh` مرجعان يُعلنان في `reads`.

منقولٌ من نقطة الدخول، وزيد فيه أمران [TST-04]: يُطلب كلُّ إعلانٍ في قاعدته من الورقة لا في أيّ موضعٍ منها،
ويُشغَّل المرقِّعُ على حزمةٍ وهميّةٍ فيرفض إصدارًا أو مِرساةً لم تُقَس، ولا يرقّع حزمةً مرّتين. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_xterm_bidi` (ثانية)،
و`--where build/patch_xterm_bidi.py` يسرده.
"""
import contextlib
import io
import json
import os
import tempfile

from lint_checks._css import _css_decls, _css_rules_any_depth, _split_selector_list, _strip_css_comments
from lint_checks._framework import BUILD, M, ROOT, _read, check
from lint_checks._patchers import _patcher_module


# ── المرقِّعُ مشغَّلًا على حزمةٍ وهميّة: يرقّع ما قِيس وحدَه [DR-08]
def _xterm_patcher_refuses_what_it_did_not_measure():
    """حزمةٌ فيها المراسي كلُّها تُرقَّع مرّةً، وإصدارٌ آخرُ أو مِرساةٌ غائبةٌ أو مكرّرةٌ يُوقف المرقِّعَ ولا يمسّ الملفّ."""
    mod = _patcher_module("build/patch_xterm_bidi.py", "_mihrab_patch_xterm_bidi")
    # المراسي من ثوابت المرقِّع نفسِها (‏`X_OLD` وبديلُه `X_NEW`): مِرساةٌ تُضاف تُقاس هنا بلا تعديل، ومِرساةٌ تسقط من
    # قائمة الترقيع يغيب بديلُها من الخرج فيحمرّ.
    olds = [k[:-len("_OLD")] for k in vars(mod) if k.endswith("_OLD")]
    alone = [f"{k}_OLD بلا {k}_NEW" for k in olds if not hasattr(mod, k + "_NEW")]
    assert not alone, f"build/patch_xterm_bidi.py: ثابتُ مِرساةٍ بلا بديله — {'، '.join(alone)} [DR-08]"
    pairs = {k: (getattr(mod, k + "_OLD"), getattr(mod, k + "_NEW")) for k in olds}
    assert {"MOUSE", "SEL"} <= set(pairs), f"ثوابتُ المراسي في build/patch_xterm_bidi.py لا تُقرأ: {sorted(pairs)} [DR-08]"
    good = "a;" + ";b;".join(old for old, _new in pairs.values()) + "c"

    def _run(src, version):
        with tempfile.TemporaryDirectory() as app:
            pkg = os.path.join(app, "node_modules", "@xterm", "xterm")
            lib = os.path.join(pkg, "lib", "xterm.js")
            os.makedirs(os.path.dirname(lib))
            with open(lib, "w", encoding="utf-8", newline="") as f:
                f.write(src)
            if version is not None:
                with open(os.path.join(pkg, "package.json"), "w", encoding="utf-8") as f:
                    json.dump({"version": version}, f)
            said = io.StringIO()
            with contextlib.redirect_stdout(said), contextlib.redirect_stderr(said):
                try:
                    code = mod.main(app)
                except SystemExit as e:
                    code = e.code
            return code, _read(lib), said.getvalue()

    # بلا package.json (شجرةُ الويب الثابتة) يُرقَّع بالمراسي وحدَها.
    for version in (mod.SUPPORTED_VERSION, None):
        code, out, said = _run(good, version)
        lost = [k + "_NEW" for k, (_old, new) in pairs.items() if new not in out]
        assert code == 0 and out.startswith(mod.HELPER) and not lost, (
            f"build/patch_xterm_bidi.py لا يرقّع حزمةً فيها المراسي كلُّها (الإصدار: {version or 'بلا package.json'}؛ "
            f"خرج بـ{code}؛ البديلُ الغائب: {lost}): {said.strip()[-200:]} [DR-08]")
        assert _run(out, version)[:2] == (0, out), (
            "build/patch_xterm_bidi.py يرفض حزمةً رقّعها سلفًا أو يغيّرها — يفشل البناءُ الثاني أو يُقلَب حسابُ الأعمدة مرّتين [DR-08]")
    refused = [("إصدارٌ لم يُقَس", good, mod.SUPPORTED_VERSION + "0", "التثبيتُ معلَنٌ ولا يُطبَّق")]
    for k, (old, _new) in pairs.items():
        refused += [(f"مِرساةُ {k}_OLD مكرّرة", good + old, mod.SUPPORTED_VERSION, "شرطُ العدّ أُرخي"),
                    (f"مِرساةُ {k}_OLD غائبة", good.replace(old, ""), mod.SUPPORTED_VERSION, "شرطُ العدّ أُرخي")]
    for what, src, version, why in refused:
        code, out, _said = _run(src, version)
        assert code == 1, (
            f"build/patch_xterm_bidi.py لا يرفض حزمةً فيها «{what}» (خرج بـ{code}) — {why}، فيُرقَّع نصٌّ مصغَّرٌ لم يُقرأ [DR-08]")
        assert out == src, (
            f"build/patch_xterm_bidi.py يرفض حزمةً فيها «{what}» لكنّه كتب فيها قبل الخروج — تبقى حزمةٌ نصفُ مرقَّعة [DR-08]")


# ── الورقةُ والمرقِّعُ معًا [DR-08] (من نقطة الدخول)
@check("اتّجاهُ الطرفيّة [DR-08]: الورقةُ ورقعةُ xterm **معًا** — لا واحدةَ بلا أختها",
       subject="build/patch_xterm_bidi.py", reads=["patches/manifest.py", "patches/mihrab-rtl.css", "build/build.sh"])
def _terminal_direction_sheet_and_patch_are_paired():
    """أخطرُ حالةٍ هنا ليست غيابَهما بل **وجودُ إحداهما وحدَها**.

    الورقةُ تقلب التخطيطَ، ورقعةُ `patch_xterm_bidi.py` تقلب حسابَ الأعمدة. فإن
    شُحنت الورقةُ بلا الرقعة رأى المستخدمُ نصًّا عربيًّا صحيحًا **وحدَّد غيرَه** عند
    النقر (قِيس قبل الرقعة: نقرةٌ عند x=975 ⇒ تحديدٌ عند x=166). وإن شُحنت الرقعةُ
    بلا الورقة فلا صفَّ يمينيًّا أصلًا، فتقيس شيئًا لا يقع.

    ولذلك الاقترانُ نفسُه هو المفحوص، لا كلٌّ على حدة.
    """
    sheet = _read(os.path.join(ROOT, M.CSS_PATCH))
    # شاهدُ تفعيلٍ موجَب: المِسطرةُ ترى الورقةَ أصلًا قبل أيّ تأكيدٍ عليها.
    assert sheet.count("monaco-workbench[dir=") >= 10, (
        "ورقةُ الاتّجاه لا تُقرأ كما يُتوقَّع — كلُّ توكيدٍ بعدها يمرّ على العمى.")

    # كلُّ إعلانٍ في قاعدته هو: ‏`unicode-bidi: plaintext` في قاعدةٍ أخرى من الورقة لا يقلب صفوفَ الطرفيّة.
    # والصيغُ المتكافئة سواء: علامتا الاقتباس، والمسافةُ حول `>`، و`!important` لا تغيّر ما يُطلب.
    def _sel(sel):
        return " ".join(sel.replace("'", '"').replace(">", " > ").split())
    rules = [([_sel(s) for s in _split_selector_list(sel)],
              {k: v.replace("!important", "").strip() for k, v in _css_decls(body)})
             for sel, body in _css_rules_any_depth(_strip_css_comments(sheet))]
    rtl = '.monaco-workbench[dir="rtl"] '
    parts = {
        "direction: rtl على الشاشة": (rtl + ".xterm-screen", "direction", "rtl"),
        "unicode-bidi: plaintext للصفّ": (rtl + ".xterm-rows > div", "unicode-bidi", "plaintext"),
        "display: inline للعناصر": (rtl + ".xterm-rows span", "display", "inline"),
    }

    def _values(sel, prop):
        return [d[prop] for sels, d in rules if sel in sels and prop in d]
    assert "ltr" not in _values(rtl + ".xterm-screen", "direction"), (
        "ورقةُ الاتّجاه عادت تفرض `direction: ltr` على الطرفيّة — وهي الحجّةُ التي "
        "سقطت بعد ترقيع حساب الأعمدة [DR-08].")
    have_sheet = [k for k, (sel, prop, want) in parts.items() if want in _values(sel, prop)]

    patcher = os.path.join(BUILD, "patch_xterm_bidi.py")
    have_patch = os.path.isfile(patcher)
    # موصولٌ لكلِّ شجرةِ خرجٍ تُشحَن — المكتبيُّ **والويب** — لا مرّةً واحدةً في أيِّهما.
    # ووجودُ الاسم في build.sh لم يعد يكفي: بعد أن صار النداءُ مرّتين، صار مُصابُ PF-03
    # (‏terminal-bidi-patch-unwired) يفصل نداءَ المكتبيّ والحارسُ يبقى أخضرَ على نداء
    # الويب — أي حارسٌ يقيس وجودَ اسمٍ لا وصلَ رقعة. فيُطلَب الوجهان بالاسم.
    _bsh = _read(os.path.join(BUILD, "build.sh"))
    _targets = ("$APP_DIR", "$WEB_DIR")
    _unwired = [t for t in _targets
                if 'patch_xterm_bidi.py" "' + t + '"' not in _bsh]
    wired = not _unwired

    if len(have_sheet) == 3 and have_patch and wired:
        # والرقعةُ مقيّدةٌ بإصدارٍ مثبَّت وبعدِّ المراسي: المُصغِّرُ يبدّل الأسماءَ بين النسخ.
        _xterm_patcher_refuses_what_it_did_not_measure()
        # ‏**ومنذ 1.143 يُحزَم xterm المكتبيُّ في node_modules.asar**، فلا يبلغه نداءُ
        # ‏"$APP_DIR" أعلاه (يبقى لشجرةٍ تشحنه مجلّدًا مفتوحًا). الطريقُ الحقيقيُّ قبل
        # التحزيم، وحلقتاه: خطوتُه في APPLY_STEPS (يطبّقها المنفِّذ من كتلة الحقن بعد npm ci، فينجو من reset)،
        # والشاهدُ داخل الأرشيف بعد البناء. سقوطُ الأولى يمرّ هنا أخضرَ ولا يحمرّ إلّا في (ط-0أ2) بعد بناءٍ
        # كامل — والحارسُ الرخيصُ يُمسكه قبل ذلك.
        def _code(txt):
            return "\n".join(ln for ln in txt.splitlines() if not ln.lstrip().startswith("#"))
        _bsh_code = _code(_bsh)
        _asar_missing = [what for what, ok in (
            ("خطوتُه («patcher»، «build/patch_xterm_bidi.py»، «.») في APPLY_STEPS قبل التحزيم",
             ("patcher", "build/patch_xterm_bidi.py", ".") in [tuple(x) for x in M.APPLY_STEPS]),
            ("الشاهدُ داخل الأرشيف (--verify-asar) في build.sh",
             'patch_xterm_bidi.py" --verify-asar "$APP_DIR"' in _bsh_code),
        ) if not ok]
        assert not _asar_missing, (
            "اقترانُ [DR-08] قبل التحزيم مكسور — xterm المكتبيُّ يُشحَن داخل node_modules.asar "
            "منذ 1.143، والناقص: " + " · ".join(_asar_missing))
        return

    missing = [k for k in parts if k not in have_sheet]
    raise AssertionError(
        "اقترانُ [DR-08] مكسور — والنصفُ أسوأُ من العدم: "
        + ("ناقصٌ من الورقة: " + " · ".join(missing) + ". " if missing else "")
        + ("والمُرقِّع `build/patch_xterm_bidi.py` مفقود. " if not have_patch else "")
        + ("وغيرُ موصولٍ بـbuild.sh لـ: " + " · ".join(_unwired) + ". " if _unwired else ""))
