# -*- coding: utf-8 -*-
"""فحوصُ افتراضات قشرة محراب `extensions/mihrab-shell/package.json` (‏configurationDefaults): إبرازُ يونيكود في
نطاقات اللغة [AR-04]، والخطُّ العربيُّ المحزوم [AR-02]، وصندوقُ رسالة الالتزام [SC-01]، ووحدةُ التصحيح [DG-01]،
وحدودُ الكلمة [IN-01]، وتنزيلُ أنواع TypeScript مطفأٌ [DEF-01]، ومعلوماتُ حزم npm مطفأةٌ [NPM-01]، وارتفاعُ السطر
وقفلُ مسار GPU [TY-02، DR-05]، وحجمُ الخطّ من حصيلة القياس [VA-04]، واتّجاهُ المحرّر ltr افتراضًا [DR-02]، ورسمُ الطرفيّة
بلا WebGL [DR-05/ب]، ومؤشّرُ «يعمل…» في المحادثة بلا علامة VS Code [BR-07]، والمظهرُ الزجاجيّ افتراضًا [GD-01].

منقولةٌ كما هي [TST-04]: الخمسةُ الأولى من css_layer.py، وتنزيلُ الأنواع من network.py، ومعلوماتُ npm من npm_online.py
فحُذفت تلك الوحدة إذ لم يبقَ فيها فحص (فمن كان يشغّل `--module npm_online` يشغّل الآن هذه الوحدةَ لفحص الافتراض،
و`build.patch_npm_online_info` لفحص المرقِّع). وفي آخر الملفّ ستّةُ فحوصٍ من نقطة الدخول، من `_line_height_and_gpu`
إلى `_modern_ui_default`، ومعها مساعدا مؤشّر المحادثة والمظهر الزجاجيّ وثوابتُهما، منقولةً كما هي أيضًا.
يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module extensions.mihrab_shell.package_json` (ثانية)،
و`--where extensions/mihrab-shell/package.json` يسردها.
وتستورد `_net` من المساعد _network.py كما تفعل مرآةُ network.json، فلا تقترن بها في `--changed`.
"""
import copy
import json
import math
import os
import re

from lint_checks._css import _strip_css_comments
from lint_checks._framework import M, ROOT, _read, _upstream, check
from lint_checks._metrics import _upstream_round
from lint_checks._network import _net


@check("إبراز يونيكود [AR-04]: إطفاء nonBasicASCII للنصوص العربيّة — مقصورًا على اللغة لا عالميًّا",
       subject="extensions/mihrab-shell/package.json", reads=["extensions/mihrab-welcome/unicode-guard.js"])
def _unicode_highlight_scoped():
    """‏`editor.unicodeHighlight.nonBasicASCII` افتراضُه `inUntrustedWorkspace`: في مساحةِ عملٍ
    غير موثوقة — وهي حالُ أيّ مشروعٍ مُنزَّل — يُبرِز **كلَّ** محرفٍ خارج ‎U+0020–U+007E‎، فيغرق
    ملفُّ README عربيٌّ كلُّه في مستطيلاتٍ صفراء.

    **ولماذا مقصورًا على نطاقات اللغة:** خيارات المحرّر `LANGUAGE_OVERRIDABLE`
    (‏editorConfigurationSchema.ts:19)، فالإطفاءُ ينحصر في اللغات التي غير-ASCII هو متنُها.
    إسقاطه عالميًّا يُطفئ حمايةً حقيقيّة في كلّ لغةٍ أخرى — ولذا يمنعه هذا الفحص صراحةً.

    ولا إعفاءَ بالاسم (`allowedCharacters`) في أيّ نطاق: `shouldHighlightNonBasicASCII` يفحص
    `allowedCodePoints` **أوّلًا ويعود None** (unicodeTextModelHighlighter.ts:190) — أي قبل
    الملتبِس والخفيّ معًا — فكلُّ محرفٍ يُعفى يفقد حمايتَه كاملةً في نطاقه. كان الإعفاءُ قائمًا
    لِلُغةٍ واحدةٍ معرّفاتُها عربيّة، وأُزيل معها؛ والنثرُ العربيّ لا يُبرَز بالملتبِس أصلًا.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    assert os.path.isfile(shell), "لا mihrab-shell/package.json — لا شيءَ يُقاس [AR-04]"
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    KEY = "editor.unicodeHighlight.nonBasicASCII"
    # ‏`markdown`/`plaintext`: توثيقُ محرابٍ ونصوصُه عربيّة. و`git-commit`/`git-rebase`: رسالةُ
    # الالتزام تُحرَّر **داخل** المحرّر، ورسائلُ هذا المشروع نفسِه عربيّةٌ مخلوطةٌ بلاتينيّ ملتصق
    # (`macOS`، أسماءُ ملفّات). واللغتان مشحونتان في `git-base`.
    SCOPES = ("markdown", "plaintext", "git-commit", "git-rebase")
    scoped_all = {sc: defaults.get(f"[{sc}]", {}) for sc in SCOPES}
    for sc, sv in scoped_all.items():
        assert sv.get(KEY) is False, (
            f"لا إطفاء `{KEY}: false` داخل `[{sc}]` في mihrab-shell — فتحُ مجلّدٍ "
            f"غير موثوق يُبرِز كلَّ حرفٍ عربيٍّ كتحذير يونيكود [AR-04]")
    assert KEY not in defaults, (
        f"‏`{KEY}` مضبوط **عالميًّا** — هذا يُطفئ حماية التماثل البصريّ في كلّ لغة. "
        f"احصره في نطاقات اللغة [AR-04]")
    # مجموعةٌ **مغلقة**: نطاقٌ لغويٌّ جديدٌ يحمل مفاتيحَ إبراز يونيكود يجب أن يُخفق حتّى
    # يُقرَّر عمدًا. بلا هذا كان يمرّ `"[yaml]": {nonBasicASCII: false}` أخضرَ — أي توسّعٌ
    # صامتٌ في إسقاط الحماية بلا قرارٍ ولا حيثيّة. (رصدَته مراجعةٌ هندسيّة بطفرةٍ مرّت.)
    PREFIX = "editor.unicodeHighlight."
    stray = sorted(k for k, v in defaults.items()
                   if k.startswith("[") and k not in {f"[{sc}]" for sc in SCOPES}
                   and isinstance(v, dict) and any(x.startswith(PREFIX) for x in v))
    assert not stray, (
        "نطاقاتٌ لغويّةٌ تضبط إبرازَ يونيكود خارج المجموعة المقرَّرة — كلُّ نطاقٍ إسقاطُ "
        "حمايةٍ يحتاج حيثيّة: " + " ".join(stray) + " [AR-04]")
    # حارسُ التعافي (`unicode-guard.js`) يفحص النطاقاتِ بالاسم كي يكشف ما يُظلِّلها. نطاقٌ
    # يُضاف هنا ولا يُضاف هناك يبقى بلا تشخيصٍ ولا إصلاح: يرى المستخدمُ الإطاراتِ ويقول له
    # الأمرُ «لم أجد شيئًا». فالقائمتان مصدرٌ واحدٌ يُفحَص تطابقُه.
    guard_js = os.path.join(ROOT, "extensions", "mihrab-welcome", "unicode-guard.js")
    assert os.path.isfile(guard_js), "لا unicode-guard.js — حارسُ التعافي غائب [AR-04]"
    m = re.search(r"const LANGS = \[([^\]]*)\]", _read(guard_js))
    assert m, "لا `LANGS` في unicode-guard.js — انجرف شكلُها فعمِيَ فحصُ التطابق [AR-04]"
    guard_langs = set(re.findall(r'"([^"]+)"', m.group(1)))
    assert guard_langs == set(SCOPES), (
        "نطاقاتُ القشرة ≠ نطاقاتُ حارس التعافي — نطاقٌ بلا تشخيص: "
        f"{sorted(set(SCOPES) ^ guard_langs)} [AR-04]")

    # الحمايةُ التي نُبقيها عمدًا: لا نُطفئ الملتبِس ولا الخفيّ، ولا نُعفي محرفًا بالاسم —
    # لا عالميًّا ولا في نطاق.
    for keep in ("editor.unicodeHighlight.ambiguousCharacters",
                 "editor.unicodeHighlight.invisibleCharacters",
                 "editor.unicodeHighlight.allowedCharacters"):
        assert keep not in defaults, (
            f"‏`{keep}` مضبوطٌ عالميًّا — يُسقِط حماية التماثل البصريّ/المحارف الخفيّة [AR-04]")
        for sc, sv in scoped_all.items():
            assert keep not in sv, (
                f"‏`{keep}` مضبوطٌ في `[{sc}]` — يُسقِط حماية التماثل البصريّ/المحارف "
                f"الخفيّة في نطاقه [AR-04]")


@check("الخطّ العربيّ المحزوم [AR-02]: config ↔ حقن data:URI ↔ لا url() كاسر للبناء",
       subject="extensions/mihrab-shell/package.json", reads=["patches/mihrab-rtl.css", "patches/apply.py", "build/build.sh", "extensions/mihrab-welcome/print-command.js", "extensions/mihrab-welcome/bundled-font.js", ".gitignore"])
def _arabic_font():
    # قيم متوقَّعة (بيانات فحص تطابق مصدر الإعداد؛ استثناء literal مقبول للاختبارات).
    BUNDLED_FONT_FAMILY = "Kawkab Mono"  # الخطّ المحزوم (OFL)، أوّل المكدّس
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return  # لا قشرة في هذا الفرع — تخطٍّ
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    ff = defaults.get("editor.fontFamily")
    assert ff, "لا editor.fontFamily افتراضيّ في mihrab-shell [AR-02]"
    # الخطّ المحزوم أوّل المكدّس (وإلّا لا يُفضَّل عند توفّره)، والمكدّس ينتهي بـmonospace،
    # وفيه احتياطيّ عربيّ لأنظمةٍ بلا الخطّ المحزوم (وإلّا عربيّة رديئة في السقوط الرشيق).
    first = ff.split(",")[0].strip().strip("'\"")
    assert first == BUNDLED_FONT_FAMILY, \
        f"«{BUNDLED_FONT_FAMILY}» ليس أوّل مكدّس editor.fontFamily (لن يُفضَّل عند توفّره): «{first}» [AR-02]"
    assert ff.rstrip().endswith("monospace"), "مكدّس editor.fontFamily لا ينتهي بـmonospace [AR-02]"
    assert ("Segoe UI" in ff) or ("Noto Sans Arabic" in ff), \
        "مكدّس editor.fontFamily بلا احتياطيّ عربيّ (Segoe UI/Noto Sans Arabic) — عربيّة رديئة بلا الخطّ المحزوم [AR-02]"
    assert defaults.get("terminal.integrated.fontFamily") == ff, \
        "terminal.integrated.fontFamily لا يطابق editor.fontFamily (اتّساق أسطح الخطّ) [AR-02]"

    # **حارس الانحدار الحرِج:** الورقة الساكنة يجب ألّا تحوي url() نسبيًّا لـ.woff2 — esbuild
    # (optimize.ts) يحلّ url() في الـCSS المحزوم زمن البناء، و.woff2 بلا loader ⇒ يفشل البناء
    # («No loader…») وغيابُ الملفّ يفشله («Could not resolve»). الحقن الآمن data: URI فقط.
    css_body = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    assert "woff2" not in css_body, \
        f"مرجع woff2 عاد إلى {M.CSS_PATCH} الساكنة — url() نسبيّ يكسر بناء esbuild؛ استعمل حقن data:URI [AR-02]"

    # وصل البناء: المنفِّذُ (‏patches/apply.py، خطوةُ shell_assets) يحقن @font-face بمصدر data: URI (base64)
    # من ARABIC_FONT أو MIHRAB_ARABIC_FONT — لا loader ولا رُقعة نواة (يتركه esbuild حرفيًّا). بايتاتُه يقيسها
    # ‏`_apply_shell_assets`، وتصديرُ build.sh للخطّ البديل `_build_sh_prepares_executor`؛ وهنا أنّ الصيغةَ data:.
    build_sh = _read(os.path.join(ROOT, "build", "build.sh"))
    apply_py = _read(os.path.join(ROOT, "patches", "apply.py"))
    for needle in ("@font-face", BUNDLED_FONT_FAMILY, "data:font/woff2", "base64"):
        assert needle in apply_py, \
            f"المنفِّذ لا يحقن @font-face بـdata:URI base64 (ينقص «{needle}») — قد يعود url() الكاسر [AR-02]"

    # [PR-01↔AR-02] التصديرُ للطباعة يُضمِّن الخطّ المحزوم data:URI من media/ ليطبع به عينه
    # لا بخطٍّ نظاميّ: build.sh ينسخه إلى welcome/media، وprint-command.js يقرؤه ويبنيه.
    welcome = os.path.join(ROOT, "extensions", "mihrab-welcome")
    assert os.path.isdir(welcome), "‏extensions/mihrab-welcome مفقود — لا يُقاس نسخُ خطّ الطباعة [PR-01↔AR-02]"
    # نفحص أمر cp **الفعليّ** لا مجرّد ظهور «media/kawkab-mono.woff2» نصًّا (يظهر في سطر
    # log أيضًا) كي لا يمرّ الحارس أخضر لو حُذف النسخ وبقي التسجيل — نجاح كاذب (أسوة بحرّاس
    # أصول الهوية التي تجرّد غير-الكود وتفحص سطر cp حقيقيًّا).
    bsh_code = [ln for ln in build_sh.splitlines() if not ln.lstrip().startswith("#")]
    assert 'WELCOME_MEDIA="$STAGE_EXT/mihrab-welcome/media"' in "\n".join(bsh_code), \
        "build.sh لا يعرّف WELCOME_MEDIA لمجلّد media لوحة الترحيب [PR-01↔AR-02]"
    assert any("cp -f" in ln and "WELCOME_MEDIA/kawkab-mono.woff2" in ln for ln in bsh_code), \
        "build.sh لا ينسخ الخطّ فعلًا إلى media/ لوحة الترحيب (سطر cp لا سطر log) [PR-01↔AR-02]"
    # السلسلةُ من حلقتين: أمرُ الطباعة يفوّض، والوحدةُ المشتركةُ تبني الـURI.
    # ويُفحَص **الطرفان** لا أحدُهما: فحصُ الأمر وحدَه يمرّ أخضرَ لو صار التفويضُ إلى
    # دالّةٍ لا تبني شيئًا، وفحصُ الوحدة وحدَها يمرّ أخضرَ لو كفّ الأمرُ عن ندائها.
    print_js = _read(os.path.join(welcome, "print-command.js"))
    font_js = _read(os.path.join(welcome, "bundled-font.js"))
    assert "loadFontDataUri" in print_js, \
        "print-command.js لا ينادي مُحمِّلَ الخطّ المشترك [PR-01↔AR-02]"
    assert "data:font/woff2" in font_js and "base64" in font_js, \
        "bundled-font.js لا يبني data:URI للخطّ المحزوم [PR-01↔AR-02]"
    # وبصمةُ الصيغة: `readFileSync` ينجح على ملفٍّ مقتطعٍ وعلى كعبٍ فارغ، و«الحمولةُ
    # موجودة» تأكيدٌ ينجح عليهما معًا — فالحارسُ يشترط أن يبقى فحصُ البصمة قائمًا.
    assert "wOF2" in font_js, \
        "bundled-font.js لا يفحص بصمةَ WOFF2 — «قُرئ الملفّ» ليس «الملفُّ خطّ» [AR-02]"
    # و[PR-01] يشترط أن يبقى للتصدير مسارُ فشلٍ صريح: ملفٌّ يُطبَع بخطٍّ ساقطٍ عند غير
    # مُصدِّره أسوأُ من فشلٍ يُصلَح، لأنّ الانحرافَ الصامتَ يُوقَّع عليه. والمُحمِّلُ لا
    # مستهلكَ له غيرُ التصدير (كانت له سياسةٌ «اختياريّة» للوحةٍ أُزيلت في 2026-11-22)،
    # فيُشترَط أن يرمي في الحالتين — الغيابِ والبصمةِ المغايرة — وألّا يُرجِع `null` قطّ.
    _font_code = "\n".join(ln for ln in font_js.splitlines()
                           if not ln.lstrip().startswith(("*", "//", "/*")))
    for _why in ("COPY.missing", "COPY.corrupt"):
        assert f"throw new Error({_why}" in _font_code, \
            f"bundled-font.js لا يرمي على {_why} — تصديرُ الطباعة يسقط رشيقًا فيكذب [PR-01]"
    assert "return null" not in _font_code, \
        "bundled-font.js عاد يُرجِع null — سقوطٌ رشيقٌ لا مستهلكَ يقبله، والتصديرُ يكذب [PR-01]"
    # الخطّ ثنائيّ يُحقَن وقت البناء (كـbin/) ويُقرأ من extensionPath/media؛ يجب تجاهله في git
    # كي لا يُودَع لو أسقطه مطوّر في media/ (المتعقَّب لوسائط الجولة) للتجربة المحلّيّة.
    gitignore = _read(os.path.join(ROOT, ".gitignore"))
    assert "extensions/mihrab-welcome/media/kawkab-mono.woff2" in gitignore, \
        ".gitignore لا يتجاهل خطّ media المحقون (extensions/mihrab-welcome/media/kawkab-mono.woff2) — خطر إيداعه [AR-01↔AR-02]"


@check("صندوق رسالة الالتزام [SC-01]: المفتاحان اللذان تقبلهما قائمةُ السماح مضبوطان",
       subject="extensions/mihrab-shell/package.json")
def _scm_input_defaults():
    """
    ‏[SC-01] صندوقُ الرسالة في جزء المصادر **لا يقرأ خدمةَ الإعدادات**: `isSimpleWidget: true`
    (‏`scmInput.ts:613`) ⇒ `editorConfiguration.ts:73-88` تبني الخياراتِ من كائنٍ مُمرَّرٍ بلا
    حقن `IConfigurationService`. فما يبلغ الصندوقَ هو ما يقرؤه `SCMInputWidget` بيده في
    **قائمةِ سماحٍ مغلقة** (‏`scmInput.ts:310`). ومن مفاتيحنا الخمسة لا يبلغه إلّا اثنان،
    وبطريقٍ غير مباشر: `scm.inputFontFamily: "editor"` (يُحيل إلى `editor.fontFamily`،
    ‏`scmInput.ts:315-317`) و`scm.inputFontSize`.

    وهذا الحارسُ يمنع **انحدارًا صامتًا** بعينه: إسقاطُ أحد المفتاحين لا يكسر شيئًا ولا
    يُظهِر خطأً — يعود الصندوقُ إلى خطّ القشرة وحجمِ ‎13‎، فيكتب المستخدمُ أطولَ نصٍّ عربيٍّ
    في يومه بوجهٍ لم يُقَس وحجمٍ دون المقيس، ولا حارسَ في الطبقتين الأخريَين يبلغه
    (‏`.view-line` وحدَها ما تفحصه الحرّاسُ الحيّة، والصندوقُ ليس منها).

    ويُقاس التساوي مع `editor.fontSize` لا رقمٌ مكتوبٌ بيده: القياسُ في VA-04 خاصّيّةُ
    **وجهٍ** لا خاصّيّةُ سطح، فانجرافُ أحد الرقمين وحده يكسر الحجّةَ التي بُني عليها.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    fam = defaults.get("scm.inputFontFamily")
    assert isinstance(fam, str) and fam.strip().lower() == "editor", (
        "‏`scm.inputFontFamily` ليس `editor` في mihrab-shell — صندوقُ رسالة الالتزام "
        "يعود إلى خطّ القشرة (افتراضُ المنبع `default`) بدل الوجه المحزوم [SC-01]")
    size = defaults.get("scm.inputFontSize")
    editor_size = defaults.get("editor.fontSize")
    assert size == editor_size, (
        f"‏`scm.inputFontSize`={size} لا يساوي `editor.fontSize`={editor_size} — "
        f"القياسُ في VA-04 خاصّيّةُ وجهٍ لا خاصّيّةُ سطح، فلا يجوز أن ينجرف أحدُهما [SC-01]")


@check("وحدةُ التصحيح [DG-01]: المفاتيحُ الثلاثةُ مضبوطةٌ ومشدودةٌ إلى قياس المحرّر",
       subject="extensions/mihrab-shell/package.json")
def _debug_console_defaults():
    """
    ‏[DG-01] وحدةُ التصحيح **نسخةٌ ثانيةٌ من عطب SC-01**: ‏`repl.ts:750` ينشئ حقلَ الإدخال
    بـ`getSimpleCodeEditorWidgetOptions()` و`simpleEditorOptions.ts:61` يمرّر
    ‏`isSimpleWidget: true`. والفرقُ أنّها **لا تقرأ `editor.*` إطلاقًا** بل ثلاثةَ مفاتيحَ
    خاصّةٍ بها — وهي **مفتوحةٌ لنا كلُّها**، فالبندُ يُغلَق من الطبقة الأولى بلا رقعةٍ ولا
    قاعدة. المقيسُ حيًّا قبلَها: ‏14px · ‏1.429em · ‏Consolas.

    والحارسُ يمنع **انحدارًا صامتًا**: إسقاطُ مفتاحٍ منها لا يرمي خطأً ولا يكسر بناءً —
    تعود وحدةُ التصحيح إلى خطٍّ لاتينيٍّ وارتفاعِ سطرٍ يقصّ التشكيل، في السطح الذي يقرأ
    فيه المستخدمُ **نتيجةَ برنامجه ورسالةَ خطئه**. ولا حارسَ حيٌّ يبلغه في المسار العاديّ
    (‏`debug_panes.live.mjs` يحتاج جلسةَ تنقيحٍ يبنيها بنفسه).

    والأرقامُ **مشدودةٌ إلى قياسِ المحرّر لا مكتوبةٌ بيد**: الحجمُ يساوي `editor.fontSize`
    (‏VA-04)، وارتفاعُ السطر يُقرأ بالبكسل هنا لا بالمضاعِف (‏`debug.console.lineHeight`
    بكسلات، و‎0‎ تعني «احسبه بمعامِل ‎1.4‎») فيجب أن يبلغ حاصلَ الحجم × مضاعِف **النثر** —
    كتلةِ `[plaintext]` لا جذرِ الكود [TY-02]: الوحدةُ تعرض مخرَجًا ورسائلَ قد تُشكَّل —
    وإلّا انجرف أحدُهما وحدَه وسقطت الحجّةُ التي بُني عليها الآخر.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    fam = defaults.get("debug.console.fontFamily")
    editor_fam = defaults.get("editor.fontFamily")
    assert fam == editor_fam, (
        "‏`debug.console.fontFamily` لا يطابق `editor.fontFamily` — وحدةُ التصحيح تعود "
        "إلى خطٍّ لاتينيٍّ (المقيسُ حيًّا: Consolas) في السطح الذي يقرأ فيه المستخدمُ "
        "مخرَجَ برنامجه [DG-01]")
    size = defaults.get("debug.console.fontSize")
    editor_size = defaults.get("editor.fontSize")
    assert size == editor_size, (
        f"‏`debug.console.fontSize`={size} لا يساوي `editor.fontSize`={editor_size} — "
        f"قياسُ VA-04 خاصّيّةُ وجهٍ لا خاصّيّةُ سطح [DG-01]")
    lh_px = defaults.get("debug.console.lineHeight")
    # يتبع **النثرَ** لا جذرَ الكود [TY-02]: الوحدةُ تعرض مخرَجًا ورسائلَ قد تُشكَّل كالطرفيّة.
    lh_em = (defaults.get("[plaintext]") or {}).get("editor.lineHeight")
    assert isinstance(lh_px, (int, float)) and lh_px > 0, (
        "‏`debug.console.lineHeight` غائبٌ أو صفر — والصفرُ يعني في المنبع «احسبه بمعامِل "
        "‎1.4‎»، وهو دون أرضيّة الحبر المقيسة ‎2.683em‎ فيُقصّ التشكيل [DG-01 · TY-02]")
    assert isinstance(lh_em, (int, float)), (
        "لا `editor.lineHeight` في كتلة `[plaintext]` — ووحدةُ التصحيح تُشتقّ منها، فلا يُتخطّى "
        "التطابقُ صامتًا [DG-01 · TY-02]")
    if isinstance(size, (int, float)):
        want = _upstream_round(size * lh_em)
        assert abs(lh_px - want) <= 1, (
            f"‏`debug.console.lineHeight`={lh_px}px لا يطابق قياسَ النثر "
            f"({size} × {lh_em} ≈ {want}px) — الرقمُ يُشتقّ ولا يُكتَب بيد [DG-01 · TY-02]")


@check("حدودُ الكلمة [IN-01]: الفواصلُ بادئتُها المنبعُ حرفًا، وزيادتُها ترقيمٌ لا فاصلُ عدد",
       subject="extensions/mihrab-shell/package.json", reads=["tests/apply/snapshot/src/vs/editor/common/core/wordHelper.ts"])
def _word_separators_prefix():
    """
    ‏[IN-01] ‏`editor.wordSeparators` سُلَّميّةٌ من نوع `string`: تجاوزُها **يستبدل**
    الافتراضَ ولا يُضيف إليه (‏`editorOptions.ts:6763` يسجّلها `EditorStringOption`
    بافتراضٍ هو `USUAL_WORD_SEPARATORS`، و`WordCharacterClassifier` يتلو السلسلةَ
    المُمرَّرةَ وحدَها حرفًا حرفًا). فنحن مضطرّون إلى **نسخ ثابتٍ منبعيٍّ** إلى ملفّنا كي
    نزيد عليه اثنَي عشرَ محرفَ ترقيمٍ عربيّ.

    وهذا يفتح بابَ انحدارٍ صامتٍ من جهتين، والحارسُ يسدّهما:

      (أ) **نقصٌ في البادئة.** لو كُتبت الزيادةُ وحدَها («،؛؟») سقط الواحدُ والثلاثون
          محرفًا اللاتينيّة، فصارت `()` و`[]` و`.` جزءًا من الكلمة والتقط النقرُ المزدوجُ
          على `اطبع(نص)` السطرَ كلَّه. عطبٌ فادحٌ لا يرمي خطأً ولا يكسر بناءً.
      (ب) **انجرافُ المنبع.** لو زاد المنبعُ محرفًا إلى `USUAL_WORD_SEPARATORS` بقيت
          نسختُنا ناقصةً بلا إشعار. ولذلك تُقرأ البادئةُ **من ملفّ المنبع نفسِه** — أو من
          لقطة L1 المُلتزَمة (‏`REFERENCE_FILES`) لأنّ `.upstream/` مُتجاهَلٌ في git وبلا
          الارتداد يكون لُبُّ الفحص معطَّلًا في CI صامتًا. الصنفُ نفسُه الذي يحرسه AR-04.

    والشرطُ الثالثُ ليس شكليًّا: **«٫» U+066B و«٬» U+066C ممنوعتان**. هما فاصلا *عدد*
    عربيَّان لا علامتا ترقيم، وإضافتُهما تشقّ ‎٣٫١٤‎ إلى ‎٣‎ — أي تُدخِل انحدارًا في
    أرقام المستخدم ثمنًا لمكسبٍ لا وجودَ له، إذ لا تردان في النثر أصلًا. قِيست الزيادةُ
    محرفًا محرفًا قبل الشحن، وهذان وحدَهما سقطا في القياس.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    ours = defaults.get("editor.wordSeparators")
    assert isinstance(ours, str) and ours, (
        "‏`editor.wordSeparators` غائبٌ من mihrab-shell — يعود حدُّ الكلمة إلى المِسطرة "
        "اللاتينيّة، فيلتقط النقرُ المزدوجُ الفاصلةَ العربيّةَ مع الكلمة [IN-01]")

    REL = os.path.join("src", "vs", "editor", "common", "core", "wordHelper.ts")
    src_path = os.path.join(ROOT, ".upstream", "vscode", REL)
    if not os.path.isfile(src_path):
        src_path = os.path.join(ROOT, "tests", "apply", "snapshot", REL)
    assert os.path.isfile(src_path), (
        "لا `wordHelper.ts` — لا في المنبع المثبَّت ولا في لقطة L1. شغّل "
        "`python tests/apply/refresh_snapshot.py` والتزِم اللقطة [IN-01]")
    m = re.search(r"USUAL_WORD_SEPARATORS\s*=\s*'((?:\\.|[^'\\])*)'",
                  open(src_path, encoding="utf-8").read())
    assert m, "تعذّر إيجاد `USUAL_WORD_SEPARATORS` في المنبع — تغيّر شكلُه؟ [IN-01]"
    upstream = m.group(1).replace("\\\\", "\\").replace("\\'", "'")
    # تحقّقٌ من أنّنا أمسكنا الثابتَ الصحيح لا سلسلةً أخرى بالاسم نفسِه.
    assert "(" in upstream and "." in upstream and len(upstream) >= 20, (
        f"الثابتُ المُلتقَط لا يشبه قائمةَ فواصل ({upstream!r}) — مرساةٌ أمسكت غيرَه [IN-01]")

    assert ours.startswith(upstream), (
        f"‏`editor.wordSeparators` لا يبدأ بالافتراض المنبعيِّ حرفًا. المنبع: {upstream!r}\n"
        f"وقيمتُنا: {ours!r}\n"
        "والقيمةُ **تستبدل** ولا تضيف — فالنقصُ هنا يجعل الأقواسَ والنقطةَ جزءًا من "
        "الكلمة، وهو عطبٌ لا يرمي خطأً [IN-01]")

    extra = ours[len(upstream):]
    assert extra, (
        "‏`editor.wordSeparators` يساوي الافتراضَ المنبعيَّ بلا زيادة — نسخٌ بلا سبب. "
        "إمّا أن يُزاد الترقيمُ العربيُّ وإمّا أن يُحذَف المفتاحُ كلُّه [IN-01]")
    for ch in ("٫", "٬"):
        assert ch not in extra, (
            f"‏{ch!r} فاصلُ **عدد** عربيٌّ لا علامةُ ترقيم — إضافتُه تشقّ ‎٣٫١٤‎ إلى ‎٣‎ "
            f"بلا مكسبٍ في النثر [IN-01]")
    for ch in "،؛؟":
        assert ch in extra, (
            f"‏{ch!r} غائبٌ عن الزيادة — وهو أكثرُ الترقيم العربيّ ورودًا، والعطبُ الذي "
            f"فُتح البندُ لأجله [IN-01]")


# ── تنزيلُ أنواع TypeScript مطفأٌ افتراضًا [DEF-01]: مفتاحان في قشرة محراب، لأنّ المنبعَ لا يقرأ الموحَّدَ إلّا إن ضبطه
# المستخدمُ (‏readUnifiedConfig) ويرجع إلى القديم. وعقودُ L1 (‏patches/manifest.py) تقيس سطرَي القراءة والرجوع وأثرَ
# الإطفاء في spawner.ts على شجرة كلّ نظام؛ وهنا يُقاس أنّ المفتاحين معرَّفان في امتداد المنبع ويقبل افتراضَ امتدادٍ لهما.
_ATA_OLD, _ATA_NEW = "typescript.disableAutomaticTypeAcquisition", "js/ts.tsserver.automaticTypeAcquisition.enabled"
_ATA_WANT = {_ATA_OLD: True, _ATA_NEW: False}
# ‏readUnifiedConfig لا يرجع إلى _ATA_OLD مباشرةً: يقرأ أوّلًا هذا المفتاحَ في قسم typescript (‏fallbackSection)، ولا يبلغ
# القديمَ إلّا إن لم يُعرَّف. وللمنبع مثلُه في نسخة الويب (‏typescript.tsserver.web.typeAcquisition.enabled، افتراضُه true):
# فلو عرّفه للمكتب بافتراض true لعاد التنزيلُ ولم يُقرأ افتراضُنا القديم، وكلُّ عقدٍ أخضر.
_ATA_ALIAS = "typescript.tsserver.automaticTypeAcquisition.enabled"
# نطاقاتُ package.json بأسماء ConfigurationScope التي تعدّها allowedScopes (‏configurationExtensionPoint.ts). والمنبعُ
# يجعل الغائبَ وما لا يعرفه WINDOW (‏parseScope)، فكذلك هنا.
_SCOPE_NAMES = {"application": "APPLICATION", "machine": "MACHINE", "window": "WINDOW", "resource": "RESOURCE",
                "language-overridable": "LANGUAGE_OVERRIDABLE", "machine-overridable": "MACHINE_OVERRIDABLE"}


def _ts_properties(ts_pkg):
    conf = ts_pkg.get("contributes", {}).get("configuration", [])
    props = {}
    for block in conf if isinstance(conf, list) else [conf]:
        props.update(block.get("properties", {}))
    return props


def _type_acquisition_errors(defaults, ts_pkg, ext_point_ts, net):
    """أخطاءُ افتراض تنزيل الأنواع: القشرةُ تضبط المفتاحين بقيمتَي الإطفاء، والمفتاحان معرَّفان في
    extensions/typescript-language-features/package.json بنطاقٍ تقبله افتراضاتُ الامتدادات وبلا disallowConfigurationDefault،
    ولا يعرّف المنبعُ المفتاحَ الوسيط _ATA_ALIAS (وإن عرّفه فالقشرةُ تطفئه كذلك)، واتّصالُ ts-types في network.json يذكرهما
    مصدرًا ويوقفه الموحَّدُ. قيمٌ مقروءةٌ لا مسارات."""
    import re
    errs = []
    for key, want in _ATA_WANT.items():
        if defaults.get(key) is not want:
            errs.append(f"`{key}` = {defaults.get(key)!r} لا {want!r} في extensions/mihrab-shell/package.json — "
                        + ("يعود npm يُنزِّل الأنواعَ بلا سؤال" if key == _ATA_OLD
                           else "تقول صفحةُ الإعدادات «مفعَّل» والميزةُ مطفأة"))
    allowed = re.search(r"const allowedScopes = \[(.*?)\];", ext_point_ts)
    allowed = set(re.findall(r"ConfigurationScope\.(\w+)", allowed.group(1))) if allowed else set()
    if not allowed:
        errs.append("لا ‏allowedScopes في configurationExtensionPoint.ts — تغيّر قبولُ افتراضات الامتدادات في المنبع؟ "
                    "اقرأه وحدِّث هذا الفحصَ وعقدَه")
    props = _ts_properties(ts_pkg)
    for key in list(_ATA_WANT) + ([_ATA_ALIAS] if _ATA_ALIAS in props else []):
        prop = props.get(key)
        if prop is None:
            errs.append(f"المنبعُ لم يعد يعرِّف `{key}` في امتداد TypeScript — افتراضُ القشرة يقع على مفتاحٍ لا يقرؤه "
                        "أحد؛ اقرأ readDisableAutomaticTypeAcquisition في المنبع وحدِّث القشرةَ وnetwork.json")
            continue
        scope = _SCOPE_NAMES.get(str(prop.get("scope", "window")), "WINDOW")
        if allowed and scope not in allowed:
            errs.append(f"`{key}` صار بنطاق {scope} وافتراضاتُ الامتدادات لا تُقبل إلّا لـ{sorted(allowed)} — يحذف المنبعُ "
                        "افتراضَنا بتحذيرٍ في السجلّ فيعود التنزيل (يحتاج رقعةً لا configurationDefaults)")
        if prop.get("disallowConfigurationDefault"):
            errs.append(f"`{key}` صار disallowConfigurationDefault — يحذف المنبعُ افتراضَنا فيعود التنزيل")
    if _ATA_ALIAS in props and defaults.get(_ATA_ALIAS) is not False:
        errs.append(f"المنبعُ صار يعرّف `{_ATA_ALIAS}` (افتراضُه {props[_ATA_ALIAS].get('default')!r}) — ‏readUnifiedConfig يقرؤه قبل "
                    f"المفتاح القديم، فيعود التنزيلُ ولا يُقرأ افتراضُنا؛ اضبطه false في القشرة وفي network.json")
    conn = [c for c in net.get("connections", []) if c.get("id") == "ts-types"]
    if len(conn) != 1:
        errs.append("لا اتّصالَ ts-types واحدًا في network.json — تنزيلُ الأنواع بلا سطرٍ يقوله للمستخدم")
    else:
        src = (conn[0].get("source") or {}).get("setting") or []
        want_src = sorted(set(_ATA_WANT) | ({_ATA_ALIAS} & set(props)))
        if sorted(src) != want_src:
            errs.append(f"ts-types في network.json مصدرُه {src} لا المفاتيحُ التي يقرؤها المنبع {want_src}")
        if conn[0].get("off") != {"setting": _ATA_NEW, "value": False}:
            errs.append(f"ts-types في network.json يُوقَف بـ{conn[0].get('off')} لا بـ`{_ATA_NEW}` = false — "
                        "المفتاحُ الذي يراه المستخدمُ في صفحة الإعدادات")
    return errs


@check("تنزيلُ أنواع TypeScript مطفأٌ افتراضًا: المفتاحان في القشرة بقيمتَي الإطفاء، ويقبلهما المنبعُ من امتداد، "
       "وnetwork.json يقولهما [DEF-01]",
       subject="extensions/mihrab-shell/package.json",
       reads=["network.json", "tests/apply/snapshot/extensions/typescript-language-features/package.json",
              "tests/apply/snapshot/src/vs/workbench/api/common/configurationExtensionPoint.ts"])
def _type_acquisition_default():
    """في المنبع يشغّل محرّرُ JavaScript برنامجَ npm فيُنزِّل حزمَ ‎@types‎ بلا سؤال (قِيس 17 اتّصالًا على 1.143.18337).
    والقشرةُ تطفئه بمفتاحين، ولا مرقِّعَ يمسّه: لو أعاد المنبعُ تسميةَ مفتاحٍ أو منع افتراضَه لعاد التنزيلُ بصمت."""
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    snap = os.path.join(ROOT, "tests", "apply", "snapshot")
    ts_pkg = json.load(open(os.path.join(snap, "extensions", "typescript-language-features", "package.json"),
                            encoding="utf-8"))
    ext_point_ts = _read(os.path.join(snap, "src", "vs", "workbench", "api", "common",
                                      "configurationExtensionPoint.ts")).replace("\r\n", "\n")
    net = _net().load()
    base = (defaults, ts_pkg, ext_point_ts, net)
    errs = _type_acquisition_errors(*base)
    assert not errs, " · ".join(errs)
    # اختبارٌ ذاتيّ: كلُّ عطبٍ واقعيٍّ يُحمِّر.
    import copy

    def pkg_alias(default):
        p = copy.deepcopy(ts_pkg)
        conf = p["contributes"]["configuration"]
        block = next(b for b in (conf if isinstance(conf, list) else [conf]) if _ATA_OLD in b.get("properties", {}))
        block["properties"][_ATA_ALIAS] = {"type": "boolean", "default": default, "scope": "window"}
        return p

    def pkg_with(key, **change):
        p = copy.deepcopy(ts_pkg)
        conf = p["contributes"]["configuration"]
        for block in conf if isinstance(conf, list) else [conf]:
            if key in block.get("properties", {}):
                if change.get("drop"):
                    del block["properties"][key]
                else:
                    block["properties"][key].update(change)
        return p

    def net_with(**change):
        n = copy.deepcopy(net)
        for c in n["connections"]:
            if c.get("id") == "ts-types":
                if change.get("drop"):
                    c["id"] = "ts-types-old"
                else:
                    c.update(change)
        return n
    cases = (
        ("القديمُ محذوف", ({k: v for k, v in defaults.items() if k != _ATA_OLD}, ts_pkg, ext_point_ts, net), "يعود npm"),
        ("القديمُ false", ({**defaults, _ATA_OLD: False}, ts_pkg, ext_point_ts, net), "يعود npm"),
        ("الموحَّدُ true", ({**defaults, _ATA_NEW: True}, ts_pkg, ext_point_ts, net), "«مفعَّل»"),
        ("المنبعُ أسقط القديم", (defaults, pkg_with(_ATA_OLD, drop=True), ext_point_ts, net), "لم يعد يعرِّف"),
        ("نطاقُ APPLICATION", (defaults, pkg_with(_ATA_OLD, scope="application"), ext_point_ts, net), "بنطاق APPLICATION"),
        ("disallowConfigurationDefault", (defaults, pkg_with(_ATA_NEW, disallowConfigurationDefault=True), ext_point_ts,
                                          net), "disallowConfigurationDefault"),
        ("المنبعُ عرّف المفتاحَ الوسيط", (defaults, pkg_alias(True), ext_point_ts, net), "قبل المفتاح القديم، فيعود"),
        ("المنبعُ غيّر قبولَ الافتراضات", (defaults, ts_pkg, ext_point_ts.replace(
            "const allowedScopes = [", "const permittedScopes = [", 1), net), "allowedScopes"),
        ("network.json بلا ts-types", (defaults, ts_pkg, ext_point_ts, net_with(drop=True)), "لا اتّصالَ ts-types"),
        ("مصدرٌ بمفتاحٍ واحد", (defaults, ts_pkg, ext_point_ts, net_with(
            source={"setting": [_ATA_OLD], "inherited": True})), "مصدرُه"),
        ("إيقافٌ بالمفتاح القديم", (defaults, ts_pkg, ext_point_ts, net_with(
            off={"setting": _ATA_OLD, "value": True})), "يُوقَف بـ"),
    )
    for label, args, frag in cases:
        e = _type_acquisition_errors(*args)
        assert any(frag in x for x in e), f"_type_acquisition_errors لا يعضّ على «{label}» ({e[:2]})"
    # والمفتاحُ الوسيطُ معرَّفًا: القشرةُ تطفئه وnetwork.json يذكره ⇒ سليم؛ ونسيانُه في المصدر يُحمِّر.
    alias_defaults = {**defaults, _ATA_ALIAS: False}
    alias_src = {"setting": sorted(set(_ATA_WANT) | {_ATA_ALIAS}), "inherited": True}
    assert not _type_acquisition_errors(alias_defaults, pkg_alias(True), ext_point_ts, net_with(source=alias_src)), (
        "_type_acquisition_errors يرفض المفتاحَ الوسيطَ مطفأً في القشرة ومذكورًا في network.json")
    e = _type_acquisition_errors(alias_defaults, pkg_alias(True), ext_point_ts, net)
    assert any("مصدرُه" in x for x in e), f"_type_acquisition_errors لا يعضّ على مفتاحٍ وسيطٍ غائبٍ عن المصدر ({e[:2]})"
    # ونطاقٌ مسموحٌ لا يُحمِّر، ولا نطاقٌ لا يعرفه المنبع (يجعله WINDOW).
    for sc in ("resource", "no-such-scope"):
        assert not _type_acquisition_errors(defaults, pkg_with(_ATA_OLD, scope=sc), ext_point_ts, net), (
            f"_type_acquisition_errors يرفض نطاقَ {sc} الذي يقبله المنبع")


# ‏_SNAP و_KEY مكرَّران في build/patch_npm_online_info.py كي لا تستورد إحدى الوحدتين من الأخرى فيقترن
# `--changed` [TST-04].
_SNAP = os.path.join(ROOT, "tests", "apply", "snapshot")
_KEY = "npm.fetchOnlinePackageInfo"
# المنبعُ يحمي ما في restrictedConfigurations من مساحة عملٍ غيرِ موثوقة بهذا السطر وحدَه: لو غيّره لصارت الحمايةُ بلا أثر.
_RESTRICTED_READ = ("configuration.restrictedProperties = extension.description.capabilities?.untrustedWorkspaces?.supported === "
                    "'limited' ? extension.description.capabilities?.untrustedWorkspaces.restrictedConfigurations : undefined;")


def _npm_default_errors(defaults, npm_pkg, ext_point_ts, net):
    """أخطاءُ افتراض معلومات حزم npm: القشرةُ تضبط _KEY بـfalse، والمفتاحُ معرَّفٌ في امتداد npm بنطاقٍ تقبله
    افتراضاتُ الامتدادات وبلا disallowConfigurationDefault، واتّصالُ npm-package-info في network.json يقول إنّه
    مطفأٌ افتراضًا (‏on_request) ويُوقَف بـ_KEY. قيمٌ مقروءةٌ لا مسارات."""
    errs = []
    if defaults.get(_KEY) is not False:
        errs.append(f"`{_KEY}` = {defaults.get(_KEY)!r} لا False في extensions/mihrab-shell/package.json — "
                    "يعود ما تكتبه من أسماء الحزم يُرسَل إلى سجلّ npm بلا سؤال")
    allowed = re.search(r"const allowedScopes = \[(.*?)\];", ext_point_ts)
    allowed = set(re.findall(r"ConfigurationScope\.(\w+)", allowed.group(1))) if allowed else set()
    if not allowed:
        errs.append("لا ‏allowedScopes في configurationExtensionPoint.ts — تغيّر قبولُ افتراضات الامتدادات في المنبع؟ "
                    "اقرأه وحدِّث هذا الفحص")
    if _RESTRICTED_READ not in ext_point_ts:
        errs.append("configurationExtensionPoint.ts لم يعد يقرأ restrictedConfigurations من امتدادٍ «محدود» — حمايةُ الإعداد "
                    "في المجلّد غير الموثوق قد لا تعمل؛ اقرأه وحدِّث المرقِّعَ والحارس")
    prop = _ts_properties(npm_pkg).get(_KEY)
    if prop is None:
        errs.append(f"المنبعُ لم يعد يعرِّف `{_KEY}` في امتداد npm — افتراضُ القشرة يقع على مفتاحٍ لا يقرؤه أحد؛ "
                    "اقرأ onlineEnabled() في packageJSONContribution.ts وحدِّث القشرةَ وnetwork.json")
    else:
        scope = _SCOPE_NAMES.get(str(prop.get("scope", "window")), "WINDOW")
        if allowed and scope not in allowed:
            errs.append(f"`{_KEY}` صار بنطاق {scope} وافتراضاتُ الامتدادات لا تُقبل إلّا لـ{sorted(allowed)} — يحذف المنبعُ "
                        "افتراضَنا بتحذيرٍ في السجلّ فيعود الاتّصال")
        if prop.get("disallowConfigurationDefault"):
            errs.append(f"`{_KEY}` صار disallowConfigurationDefault — يحذف المنبعُ افتراضَنا فيعود الاتّصال")
    conn = [c for c in net.get("connections", []) if c.get("id") == "npm-package-info"]
    if len(conn) != 1:
        errs.append("لا اتّصالَ npm-package-info واحدًا في network.json — معلوماتُ حزم npm بلا سطرٍ يقولها للمستخدم")
    else:
        c = conn[0]
        if c.get("class") != "on_request":
            errs.append(f"npm-package-info في network.json صنفُه {c.get('class')!r} لا on_request — وهو مطفأٌ افتراضًا")
        if (c.get("source") or {}).get("setting") != [_KEY]:
            errs.append(f"npm-package-info في network.json مصدرُه {(c.get('source') or {}).get('setting')} لا [{_KEY}]")
        if c.get("off") != {"setting": _KEY, "value": False}:
            errs.append(f"npm-package-info في network.json يُوقَف بـ{c.get('off')} لا بـ`{_KEY}` = false")
    return errs


@check("معلوماتُ حزم npm مطفأةٌ افتراضًا: المفتاحُ في القشرة false، ويقبله المنبعُ من امتداد، وnetwork.json يقوله [NPM-01]",
       subject="extensions/mihrab-shell/package.json",
       reads=["network.json", "tests/apply/snapshot/extensions/npm/package.json",
              "tests/apply/snapshot/src/vs/workbench/api/common/configurationExtensionPoint.ts"])
def _npm_online_default():
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    npm_pkg = json.load(open(os.path.join(_SNAP, "extensions", "npm", "package.json"), encoding="utf-8"))
    ext_point_ts = _read(os.path.join(_SNAP, "src", "vs", "workbench", "api", "common",
                                      "configurationExtensionPoint.ts")).replace("\r\n", "\n")
    net = _net().load()
    errs = _npm_default_errors(defaults, npm_pkg, ext_point_ts, net)
    assert not errs, " · ".join(errs)

    def pkg_with(**change):
        p = copy.deepcopy(npm_pkg)
        conf = p["contributes"]["configuration"]
        for block in conf if isinstance(conf, list) else [conf]:
            if _KEY in block.get("properties", {}):
                if change.get("drop"):
                    del block["properties"][_KEY]
                else:
                    block["properties"][_KEY].update(change)
        return p

    def net_with(**change):
        n = copy.deepcopy(net)
        for c in n["connections"]:
            if c.get("id") == "npm-package-info":
                if change.get("drop"):
                    c["id"] = "npm-package-info-old"
                else:
                    c.update(change)
        return n
    base = (defaults, npm_pkg, ext_point_ts, net)
    cases = (
        ("الافتراضُ محذوف", ({k: v for k, v in defaults.items() if k != _KEY},) + base[1:], "يعود ما تكتبه"),
        ("الافتراضُ true", ({**defaults, _KEY: True},) + base[1:], "يعود ما تكتبه"),
        ("المنبعُ أسقط المفتاح", (defaults, pkg_with(drop=True), ext_point_ts, net), "لم يعد يعرِّف"),
        ("نطاقُ APPLICATION", (defaults, pkg_with(scope="application"), ext_point_ts, net), "بنطاق APPLICATION"),
        ("disallowConfigurationDefault", (defaults, pkg_with(disallowConfigurationDefault=True), ext_point_ts, net),
         "disallowConfigurationDefault"),
        ("المنبعُ غيّر قبولَ الافتراضات", (defaults, npm_pkg, ext_point_ts.replace(
            "const allowedScopes = [", "const permittedScopes = [", 1), net), "allowedScopes"),
        ("المنبعُ لم يعد يحمي", (defaults, npm_pkg, ext_point_ts.replace("restrictedConfigurations", "trustedOnly"), net),
         "لم يعد يقرأ restrictedConfigurations"),
        ("network.json بلا npm-package-info", (defaults, npm_pkg, ext_point_ts, net_with(drop=True)),
         "لا اتّصالَ npm-package-info"),
        ("صنفٌ automatic", (defaults, npm_pkg, ext_point_ts, net_with(**{"class": "automatic"})), "صنفُه"),
        ("مصدرٌ آخر", (defaults, npm_pkg, ext_point_ts, net_with(source={"setting": ["npm.other"], "inherited": True})),
         "مصدرُه"),
        ("إيقافٌ بفعل", (defaults, npm_pkg, ext_point_ts, net_with(off={"action": "x"})), "يُوقَف بـ"),
    )
    for label, args, frag in cases:
        e = _npm_default_errors(*args)
        assert any(frag in x for x in e), f"_npm_default_errors لا يعضّ على «{label}» ({e[:2]})"
    for sc in ("resource", "no-such-scope"):
        assert not _npm_default_errors(defaults, pkg_with(scope=sc), ext_point_ts, net), (
            f"_npm_default_errors يرفض نطاقَ {sc} الذي يقبله المنبع")


# سطوحُ `rtl` في القشرة [DR-02]، قائمتان مغلقتان: مضمونٌ عربيٌّ بطبعه (نثرٌ بأرضيّة التشكيل [TY-02])، ولغاتُ كودٍ كلماتُها
# المحجوزةُ عربيّةٌ وقِيس انقلابُها في السطر اليساريّ (بأرضيّة الكود)، وكلٌّ منها بمعرِّف الإضافة التي تعرّفها في السوق.
RTL_CONTENT = ("markdown", "plaintext", "git-commit", "git-rebase", "scminput")
RTL_CODE = {"alif": "skepr.aliflang"}


# ‏منقولةٌ من نقطة الدخول [TST-04]: طباعةُ السطر وحجمُ الخطّ واتّجاهُ المحرّر والطرفيّةُ ومؤشّرُ المحادثة والمظهرُ الزجاجيّ.
@check("طباعة السطر [TY-02 · DR-05]: سطرُ الكود يتّسع للهمزة وسطرُ النثر للتشكيل، وصفُّ الطرفيّة بوحدتها + قفل مسار GPU",
       subject="extensions/mihrab-shell/package.json", reads=["extensions/mihrab-welcome/import-settings.js", "tests/apply/snapshot/src/vs/editor/common/config/editorOptions.ts", "tests/dx/arabic_ink.measured.json"])
def _line_height_and_gpu():
    """يحرس أرقامًا لكلٍّ منها اشتقاقٌ مكتوب، لا ذوقٌ ولا نسخٌ يدويّ.

    **‏`editor.lineHeight`** مشتقٌّ من مدى الحبر العربيّ المقيس، ويُقرأ من المصدر
    الواحد `tests/dx/arabic_ink.measured.json` لا من رقمٍ منسوخٍ هنا. والرقمُ السابق
    ‎1.798em‎ كان خطأً في الأساس: قِيس من كونتورات الرسوم منفردةً (‏«أ» U+0623 عند
    ‎+1.265‎ وتنوينُ الكسر U+064D عند ‎−0.533‎) فلم يركّب علامةً على قاعدةٍ قطّ، وGPOS
    يرفعها فوق ذلك. والمقيسُ حيًّا ‎2.683em‎. وافتراضُ المنبع ‎1.35‎ (ويندوز/لينكس) دونه
    بمرّتين. فالحدُّ **محسوبٌ لا مختار**.

    **وله أرضيّتان لسطحين** (‏`_two_floors` في ملفّ القياس): الجذرُ للكود، وأرضيّتُه
    العربيّةُ بلا تشكيل (‏`plainInkEm` ‏‎1.867em‎: قمّةُ «أ» وذيلُ «ع»)؛ وكتلُ اللغات التي
    تمنح `rtl` للنثر (لا للكود العربيّ، ‏`RTL_CODE`)، وأرضيّتُها التشكيلُ المركَّب. كان ‎2.8‎ للجذر كلِّه، فصار سطرُ الكود
    ‎42px‎ وعمودُ الأرقام يتّسع معه، لحالةٍ نادرةٍ في الكود.

    والحارسُ **ذو حدّين**: أرضيّةٌ تمنع القصّ، وسقفٌ يمنع الاتّجاهَ الآخر. حارسٌ أُحاديٌّ
    يدفع الرقمَ صعودًا بلا ثمنٍ مرئيّ، وكلُّ زيادةٍ فوق الحاجة أسطرٌ تخرج من الشاشة.

    **‏`terminal.integrated.lineHeight`** مضاعِفُ صندوق الحرف لا em، فحدّاه من قياس
    الطرفيّة نفسِها (‏`_terminal_measurement`)، والقياسُ مربوطٌ بحجم خطّها.

    **‏`experimentalGpuAcceleration`** يُقفَل على `off`: طبقةُ GPU المنبعيّة بلا أيّ معالجة
    اتّجاه، والحمايةُ اليومَ ظرفيّةٌ («مطفأٌ افتراضيًّا في المنبع») لا بنيويّة. ويومَ يقلب
    المنبعُ الافتراضَ يسقط اتّجاهُ المحرّر **في مزامنةٍ روتينيّةٍ بلا سطر خطأٍ واحد**.
    """
    ink = json.load(open(os.path.join(ROOT, "tests", "dx", "arabic_ink.measured.json"),
                        encoding="utf-8"))
    MIN_LINE_HEIGHT = ink["composedInkEm"]   # أرضيّةُ النثر المقيسة — تحتها اقتطاعٌ للتشكيل
    MIN_CODE_LINE_HEIGHT = ink["plainInkEm"]  # أرضيّةُ الكود: عربيّةٌ بلا تشكيل، بهمزاتها
    MAX_INK_HEADROOM = 1.10  # السقف: ‎10٪‎ فوق الحاجة المقيسة، فلا يُشترى الأمانُ بأسطر
    # التقريبُ تقريبُ المنبع لا تقريبُ بايثون — والحالتان اللتان يفترقان عندهما:
    assert (_upstream_round(28.5), _upstream_round(20.5)) == (29, 21), (
        "‏`_upstream_round` لا يقرّب النصفَ إلى أعلى كـ`Math.round` (‏fontInfo.ts:43) — فيحكم "
        "الحارسُ على ‎1.9×15‎ بـ‎28px‎ والمحرّرُ يرسم ‎29px‎ [TY-02]")
    # والأرضيّتان مقيستان بالبكسل: الـem المكتوبُ يطابق حاصلَ القياس لا يُعدَّل باليد.
    for em_key, px, size, where in (
            ("plainInkEm", ink["_plain_measurement"]["plainInkPx"],
             ink["_plain_measurement"]["atFontSizePx"], "_plain_measurement"),
            ("composedInkEm", ink["_measurement"]["composedInkPx"],
             ink["_measurement"]["atFontSizePx"], "_measurement")):
        assert round(px / size, 3) == ink[em_key], (
            f"‏`{em_key}` = {ink[em_key]} لا يطابق قياسَه في `{where}`: {px}px ÷ {size} = "
            f"{round(px / size, 3)} — الأرضيّةُ تُقاس ولا تُكتب باليد [TY-02]")
    MAX_EM_VALUE = 8         # المنبع يقرأ ما دونها مضاعِفَ em (fontInfo.ts:37)
    FONT_SIZES = range(10, 21)  # مدى أحجام الخطّ العمليّ الذي يجب أن تصمد فيه القيمة
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get(
        "configurationDefaults", {})

    def bounded(lh, floor, where):
        """قيمةٌ واحدةٌ بين أرضيّتها وسقفها في كلّ حجمٍ عمليّ، **بعد** تقريب المنبع."""
        assert isinstance(lh, (int, float)), (
            f"لا `editor.lineHeight` في {where} — يُورَث افتراضُ المنبع ‎1.35‎ (ويندوز/لينكس) "
            f"فتتداخل قمّةُ الهمزة نفسُها مع السطر فوقها [TY-02]")
        assert lh < MAX_EM_VALUE, (
            f"‏`editor.lineHeight` = {lh} في {where} ‏≥ {MAX_EM_VALUE} فيُقرأ **بكسلات** لا "
            f"مضاعِفَ em (fontInfo.ts:37) — فلا يتبع حجمَ خطّ المستخدم [TY-02]")
        # **الفحصُ بعد التقريب لا قبله.** المنبع يفعل `Math.round(lineHeight)` (fontInfo.ts:43)،
        # فقيمةٌ تساوي الأرضيّةَ بالضبط تنكسر عند أحجامٍ بعينها. والمطلوبُ قيمةٌ تصمد **في كلّ
        # حجمٍ عمليّ** — وهذا سببُ ‎2.8‎ للنثر و‎2.0‎ للكود دون الأرضيّتين نفسَيهما.
        broken = [s for s in FONT_SIZES if _upstream_round(lh * s) / s < floor]
        assert not broken, (
            f"‏`editor.lineHeight` = {lh} في {where} ينكسر بعد تقريب المنبع عند أحجام {broken} "
            f"— ‏`Math.round(lh×size)/size` ينزل دون الأرضيّة المشتقّة {floor} فيتداخل الحبرُ "
            f"مع السطر المجاور (أعلاه ‎+1.265em‎ عند «أ») [TY-02]")
        over = [s for s in FONT_SIZES if _upstream_round(lh * s) / s > floor * MAX_INK_HEADROOM]
        assert not over, (
            f"‏`editor.lineHeight` = {lh} في {where} يتجاوز الحاجةَ المقيسة {floor}em بأكثرَ من "
            f"‏{round((MAX_INK_HEADROOM - 1) * 100)}٪ عند أحجام {over} — الأمانُ من التداخل يُشترى "
            f"هنا بأسطرٍ تخرج من الشاشة. الحارسُ ذو حدّين قصدًا: لولا السقفُ لَما مَنَعَ شيئًا "
            f"إلّا في اتّجاهٍ واحد [TY-02]")

    # **الجذرُ للكود**، وأرضيّتُه العربيّةُ بلا تشكيل: كان ‎2.8‎ للجذر كلِّه فدُفع ثمنُ
    # التشكيل المتطرّف (‏«أٌإٍ») في كلّ سطرٍ من كلّ ملفّ: 42px للسطر، ضعفُ افتراض المنبع.
    lh = defaults.get("editor.lineHeight")
    bounded(lh, MIN_CODE_LINE_HEIGHT, "الجذر (الكود)")
    # **والنثرُ مشتقٌّ لا مسرود**: كلُّ كتلة لغةٍ تمنح `rtl` [DR-02] مضمونُها عربيٌّ بطبعه،
    # فتحمل أرضيّةَ التشكيل المركَّب. كتلةٌ جديدةٌ بـ`rtl` بلا ارتفاعٍ ترث الجذرَ فيُرسِبها هذا.
    # إلّا لغةَ كودٍ عربيّةَ المفردات (‏`RTL_CODE`): يمينيّةٌ وسطرُها سطرُ كود.
    prose = {k: v for k, v in defaults.items()
             if k.startswith("[") and isinstance(v, dict) and v.get("editor.textDirection") == "rtl"
             and k[1:-1] not in RTL_CODE}
    assert prose, "لا كتلةَ لغةٍ بـ`rtl` — فلا سطحَ نثرٍ يحمل أرضيّةَ التشكيل [TY-02 · DR-02]"
    for lang, block in prose.items():
        bounded(block.get("editor.lineHeight"), MIN_LINE_HEIGHT, f"{lang} (نثر)")
    # **وكتلةُ لغةِ كودٍ تضبط ارتفاعَها** تحمل أرضيّةَ الكود على الأقلّ: تخفيفُ كثافة لغةٍ
    # في الافتراضات انحدارٌ صامتٌ لا يمرّ على الجذر. بلا سقف: كودٌ مشكولٌ بطبعه (لغةٌ
    # عربيّةُ المفردات مثلًا) قد يُعطى قيمةَ النثر عمدًا.
    for lang, block in defaults.items():
        if (lang.startswith("[") and isinstance(block, dict) and lang not in prose
                and "editor.lineHeight" in block):
            clh = block["editor.lineHeight"]
            low = [s for s in FONT_SIZES
                   if not isinstance(clh, (int, float)) or clh >= MAX_EM_VALUE
                   or _upstream_round(clh * s) / s < MIN_CODE_LINE_HEIGHT]
            assert not low, (
                f"‏`editor.lineHeight` = {clh!r} في {lang} (كود) ينكسر عند أحجام {low} — دون "
                f"أرضيّة الكود المقيسة {MIN_CODE_LINE_HEIGHT} فتتداخل قمّةُ الهمزة مع السطر فوقها [TY-02]")
    # الاشتقاقُ موثَّقٌ **بجانب القيمة وبمحتواه** لا بذكرِ رمزٍ: رقمٌ بلا سندٍ يصير ذوقًا
    # بعد ستّة أشهر، وتوكيدٌ يقنع بورودِ «TY-02» في أيّ مكانٍ لا يفحص شيئًا.
    note = str(defaults.get("_comment_line_height", ""))
    prose_lh = {str(b.get("editor.lineHeight")) for b in prose.values()}
    missing_note = [t for t in ("TY-02", str(MIN_LINE_HEIGHT), str(MIN_CODE_LINE_HEIGHT), str(lh),
                                *sorted(prose_lh), "1.265", "1.35")
                    if t not in note]
    assert not missing_note, (
        "‏`_comment_line_height` لا يحمل الاشتقاقَ كاملًا (ينقصه: " + " · ".join(missing_note) +
        ") — الرقمُ بلا سندِه يصير ذوقًا [TY-02]")

    # **الطرفيّةُ بوحدةٍ أخرى** [TY-02/ج]: ‏`floor(صندوق الحرف × القيمة)`، والصندوقُ ‎2.07em‎.
    # كان الحارسُ يقارن قيمتَها بأرضيّة المحرّر (em) وبلا سقف، فلم يقبل دون ‎2.683‎
    # وبقيت ‎2.8‎: صفٌّ ‎86px‎ وسطران في اللوحة. فالحدّان من قياس الطرفيّة نفسِها: أصغرُ قيمةٍ لا تقصّ، و‎10٪‎ فوقها.
    term = ink.get("_terminal_measurement")
    assert term, "لا `_terminal_measurement` في arabic_ink.measured.json — ارتفاعُ صفّ الطرفيّة بلا سند [TY-02/ج]"
    table = {float(k): v for k, v in term["byLineHeight"].items()}
    for value, row in table.items():
        want_row = math.floor(term["charBoxPx"] * value)
        assert row["rowPx"] == want_row, (
            f"صفُّ الطرفيّة عند {value} مكتوبٌ {row['rowPx']}px وfloor({term['charBoxPx']} × "
            f"{value}) = {want_row}px — القياسُ يُعاد ولا يُعدَّل باليد [TY-02/ج]")
        assert len(row["clippedTopDevicePx"]) == len(term["devicePixelRatios"]), (
            f"قياسُ القصّ عند {value} لا يغطّي كثافاتِ الشاشة كلَّها [TY-02/ج]")
        assert min(row["clippedTopDevicePx"]) >= 0, (
            f"قصٌّ سالبٌ عند {value} — العددُ بكسلاتٌ مقصوصة لا إزاحة [TY-02/ج]")
    clean = [v for v, row in table.items() if not any(row["clippedTopDevicePx"])]
    cut = [v for v, row in table.items() if any(row["clippedTopDevicePx"])]
    assert clean and cut and max(cut) < min(clean), (
        "قياسُ الطرفيّة لا يحصر الأرضيّة بين قيمةٍ تقصّ وأخرى لا تقصّ [TY-02/ج]")
    term_floor = min(clean)
    tlh = defaults.get("terminal.integrated.lineHeight")
    assert isinstance(tlh, (int, float)) and tlh >= term_floor, (
        f"‏`terminal.integrated.lineHeight` = {tlh!r} دون الأرضيّة المقيسة {term_floor} "
        f"— يُقصّ أعلى التشكيل في مخرجات الطرفيّة [TY-02/ج]")
    assert tlh <= term_floor * MAX_INK_HEADROOM, (
        f"‏`terminal.integrated.lineHeight` = {tlh!r} فوق سقف الطرفيّة: الصفُّ "
        f"{math.floor(term['charBoxPx'] * tlh)}px، والسقفُ {term_floor * MAX_INK_HEADROOM:.2f}. "
        f"القيمةُ مضاعِفُ صندوق الحرف لا em كالمحرّر، "
        f"والزيادةُ أسطرٌ تخرج من اللوحة [TY-02/ج]")
    tfs = defaults.get("terminal.integrated.fontSize")
    assert tfs == term["atFontSizePx"], (
        f"‏`terminal.integrated.fontSize` = {tfs!r} والأرضيّةُ مقيسةٌ عند "
        f"{term['atFontSizePx']} — يُعاد قياسُ الطرفيّة عند الحجم الجديد [TY-02/ج]")
    tnote = str(defaults.get("_comment_terminal_line_height", ""))
    # عباراتٌ لا أرقامٌ مفردة: «1.4» جزءٌ من «1.45»، و«1.5» كثافةُ شاشةٍ أيضًا.
    missing_tnote = [t for t in (f"والقيمةُ {tlh} مقيسةٌ", f"و{max(cut)} تقصّ",
                                 f"صفٌّ {math.floor(term['charBoxPx'] * tlh)}px",
                                 f"{term['charBoxPx']}px في", "floor(صندوق الحرف × القيمة)")
                     if t not in tnote]
    assert not missing_tnote, (
        "‏`_comment_terminal_line_height` لا يحمل الاشتقاقَ (ينقصه: " +
        " · ".join(missing_tnote) + ") [TY-02/ج]")
    # وشاشةُ استيراد الإعدادات تقول الحدَّ للمستخدم حين تعارض قيمتُه قيمتَنا.
    impact = _read(os.path.join(ROOT, "extensions", "mihrab-welcome", "import-settings.js"))
    tline = impact.partition('"terminal.integrated.lineHeight":')[2].partition('",')[0]
    assert f"دون ‎{term_floor}‎" in tline, (
        f"‏`import-settings.js` لا يقول للمستخدم حدَّ الطرفيّة المقيس {term_floor} [TY-02/ج]")

    gpu = defaults.get("editor.experimentalGpuAcceleration")
    assert gpu == "off", (
        f"‏`editor.experimentalGpuAcceleration` = {gpu!r} (متوقَّع 'off') — طبقةُ GPU "
        f"المنبعيّة بلا معالجة اتّجاه، ويومَ يقلب المنبعُ الافتراضَ يسقط الاتّجاهُ صامتًا [DR-05]")
    # واسمُ المفتاح مُتحقَّقٌ منه في **اللقطة المتعقَّبة** لا في `.upstream/` — تلك مُتجاهَلةٌ
    # في git وغائبةٌ عن CI، فالتحقّقُ عبرها كان يُتخطّى صامتًا حيث يلزم أكثرَ ما يلزم.
    snap = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "editor", "common",
                        "config", "editorOptions.ts")
    assert os.path.isfile(snap), (
        "لقطةُ `editorOptions.ts` مفقودة — لا سبيلَ للتحقّق من اسم مفتاح GPU [DR-05]")
    assert "experimentalGpuAcceleration" in _read(snap), (
        "‏`experimentalGpuAcceleration` غيرُ موجودٍ في لقطة `editorOptions.ts` — أُعيدت "
        "تسميتُه في المنبع، فإعدادُنا صار بلا أثر [DR-05]")


@check("حجم الخطّ [VA-04]: مربوطٌ بحصيلة قياسٍ ملتزَمة، لا برقمٍ منسوخٍ في تعليق",
       subject="extensions/mihrab-shell/package.json", reads=["tests/dx/arabic_ink.measured.json", "tests/dx/arabic_legibility.measured.json",
                "tests/dx/arabic_legibility.py"])
def _font_size_measured():
    """يحرس `editor.fontSize` — **وقد كان آخرَ رقمٍ في الطباعة بلا قياس**.

    ## الحارسُ يقرأ القياسَ، لا يصدّق التعليق
    ‏`tests/dx/arabic_legibility.measured.json` حصيلةٌ **مولَّدةٌ** من كونتورات الوجه
    (‏`arabic_legibility.py --json`). والحارسُ يشتقّ منها حدودَه. ونسخةٌ أولى منه كانت
    تطابق سلاسلَ نصّيّةً في التعليق (`"0.135"`) — أي **ترضى بنسخِ الرقم لا بصحّته**.

    ## والحدُّ الأدنى ليس أرضيّةَ الوضوح
    أرضيّةُ الوضوح المقيسة ‎12px‎، و**افتراضُ المنبع ‎14‎ يعلوها** — فحدٌّ عندها لا يمنع
    شيئًا، ويجعل الرجوعَ إلى ‎14‎ (وهو الانحدارُ الوحيدُ المحتمَل) يمرّ بلا اعتراض. فالحدُّ
    الأدنى هنا **‎15‎**: القرارُ المتّخَذُ بعد القياس. ومن أراد خفضَه يغيّر الحارسَ معه —
    وهذا هو المقصود: أن يكون التغييرُ قرارًا لا انزلاقًا.

    ## والحدُّ الأعلى مقيس
    ‏`14 ÷ bandRatio` = معادلةُ ارتفاع الحبر اللاتينيّ الكاملة. وفوقها كلفةُ أعمدةٍ بلا
    مقابلٍ بصريّ — وتقدُّمُ الوجه ‎0.70em‎ يجعل كلَّ بكسلٍ أغلى ممّا يبدو.
    """
    UPSTREAM_DEFAULT = 14      # افتراضُ المنبع على ويندوز/لينكس — نقطةُ الانطلاق لا الهدف
    DECIDED_SIZE = 15          # القرارُ بعد القياس (‏[قرارات الطباعة §٤])
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return
    measured_path = os.path.join(ROOT, "tests", "dx", "arabic_legibility.measured.json")
    assert os.path.isfile(measured_path), (
        "حصيلةُ القياس `tests/dx/arabic_legibility.measured.json` مفقودة — "
        "والقرارُ يستند إليها [VA-04]")
    m = json.load(open(measured_path, encoding="utf-8"))
    for key in ("solidEm", "bandRatio", "floorLegiblePx", "sha256", "unitsPerEm"):
        assert key in m, f"حصيلةُ القياس بلا «{key}» — أُنتِجت بنسخةٍ أقدم من الأداة [VA-04]"

    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get(
        "configurationDefaults", {})
    size = defaults.get("editor.fontSize")
    assert isinstance(size, (int, float)), (
        "لا `editor.fontSize` افتراضيّ — يُورَث افتراضُ المنبع ‎14‎ الموضوعُ لِـ`x-height` "
        f"لاتينيّ، ونطاقُ الجسم العربيّ في الوجه المحزوم أقصرُ منه (النسبة {m['bandRatio']}) [VA-04]")
    max_size = round(UPSTREAM_DEFAULT / m["bandRatio"])
    assert DECIDED_SIZE <= size <= max_size, (
        f"‏`editor.fontSize` = {size} خارج النطاق [{DECIDED_SIZE}, {max_size}] — الحدُّ "
        f"الأدنى هو القرارُ المتّخَذ بعد القياس (والرجوعُ دونه رجوعٌ إلى افتراض المنبع "
        f"{UPSTREAM_DEFAULT} الذي قِيس عجزُه)، والأعلى `{UPSTREAM_DEFAULT} ÷ "
        f"{m['bandRatio']}` = معادلةُ ارتفاع الحبر اللاتينيّ الكاملة [VA-04]")
    # وأرضيّةُ الوضوح المقيسة لا تُخرَق مهما تغيّر القرار.
    assert size >= m["floorLegiblePx"], (
        f"‏`editor.fontSize` = {size} دون أرضيّة الوضوح المقيسة {m['floorLegiblePx']}px — "
        f"الفارقُ المميِّزُ ({m['solidEm']}em) ينزل تحت ‎1.5px‎ فتلتبس عائلاتُ الرسم [VA-04]")
    # وارتفاعُ السطر يجب أن يصمد **عند هذا الحجم بالذات** بعد تقريب المنبع.
    ink = json.load(open(os.path.join(ROOT, "tests", "dx", "arabic_ink.measured.json"),
                         encoding="utf-8"))
    for lh, floor, where in ((defaults.get("editor.lineHeight"), ink["plainInkEm"], "الكود"),
                             ((defaults.get("[plaintext]") or {}).get("editor.lineHeight"),
                              ink["composedInkEm"], "النثر")):
        assert isinstance(lh, (int, float)), (
            f"لا `editor.lineHeight` لِـ{where} — فلا يُفحص صمودُه عند هذا الحجم [TY-02]")
        assert _upstream_round(lh * size) / size >= floor, (
            f"‏`lineHeight`={lh} ({where}) مع `fontSize`={size} يعطي "
            f"{_upstream_round(lh * size) / size:.3f}em بعد تقريب المنبع — دون الأرضيّة {floor} [TY-02]")
    # **الطرفيّةُ تتبع**: حجّةُ VA-04 خاصّيّةُ **وجهٍ** لا خاصّيّةُ محرّر، والوجهُ نفسُه
    # مضبوطٌ للطرفيّة. فتركُها على ‎14‎ يجعل المخرجاتِ العربيّةَ أصغرَ ممّا قِيس أنّه كافٍ.
    tsize = defaults.get("terminal.integrated.fontSize")
    assert tsize == size, (
        f"‏`terminal.integrated.fontSize` = {tsize!r} ≠ `editor.fontSize` = {size} — "
        f"عجزُ ارتفاع الحبر خاصّيّةُ وجهٍ لا خاصّيّةُ محرّر، والوجهُ واحدٌ في السطحين [VA-04]")
    # والسندُ **مربوطٌ بالحصيلة لا منسوخًا**: أرقامُ التعليق تُقارَن بالمقيس.
    note = str(defaults.get("_comment_font_size", ""))
    for key in ("solidEm", "bandRatio"):
        val = str(m[key])
        assert val in note, (
            f"‏`_comment_font_size` لا يذكر «{key}» = {val} كما قِيس — "
            f"السندُ الذي يخالف حصيلتَه سندٌ يكذب [VA-04]")
    assert "VA-04" in note and "arabic_legibility" in note, (
        "‏`_comment_font_size` بلا إحالةٍ إلى البند والأداة [VA-04]")
    # والقياسُ نفسُه موجودٌ وقابلٌ لإعادة التشغيل، **وحصيلتُه منسوبةٌ إلى وجهٍ بعينه**.
    assert os.path.isfile(os.path.join(ROOT, "tests", "dx", "arabic_legibility.py")), (
        "‏`tests/dx/arabic_legibility.py` مفقود — والسندُ يحيل إليه [VA-04]")
    assert len(m["sha256"]) == 64, (
        "بصمةُ الوجه المقيس ناقصة — رقمٌ بلا وجهٍ يُنسَب إليه رقمٌ معلَّق [VA-04]")


@check("اتّجاه المحرّر [DR-02]: الافتراضُ ltr ⇐ rtl تُمنَح صراحةً للغات المضمون العربيّ وللكود العربيّ المفردات",
       subject="extensions/mihrab-shell/package.json", reads=["patches/core/030-simple-editor-rtl-input.patch",
                "tests/runtime/ty02.mjs"])
def _editor_direction_defaults_to_ltr():
    """يحرس **شكلَ** الإعداد لا محتواه: الافتراضُ يفشل نحو الأمان لا نحو الخطأ.

    كان هذا الحارسُ نفسُه يفحص قائمةَ استثناءٍ من فرضٍ عالميٍّ `rtl` — ‏سبعةَ أسماءٍ من
    ثمانيةَ عشر — و**كان أخضرَ فوق ‎٥٣‎ لغةً مشحونةً تُصيَّر يمينًا بلا حرفٍ عربيٍّ واحد**
    (‏rust · go · java · csharp · sql · lua · ruby · php · swift · dart · ini · diff · latex
    وسائرُها). وكان فيه أخضرانِ كاذبانِ فوق ذلك: `!= "rtl": return` يجعل **حذفَ المفتاح**
    يُخضِره فراغًا، ويجعل `"auto"` تمرّ صامتة — و`auto` تحت واجهةٍ عربيّةٍ **هي rtl حرفًا**
    (‏`editorOptions.ts`: `isRtlLanguage(platform.language)`)، أي أنّ أخطرَ قيمةٍ ممكنةٍ كانت
    تُنتج العطبَ نفسَه بلا صوت. والمشروعُ يعرف ذلك ومكتوبٌ عنده: `scm_input.live.mjs` يستثني
    تجربةَ `rtl ⇄ auto` لهذا السبب بالذات.

    فالحارسُ اليوم **توكيدٌ لا شرط**: لا `return` مبكرًا إلّا شاهدُ تفعيلٍ موجَب (وجودُ
    القشرة)، وتوكيداتٌ تمسك الشكلَ كلَّه — لا أسماءً في قائمةٍ تطول.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    assert os.path.isfile(shell), (
        "قشرةُ محراب مفقودة — ولا حارسَ بلا محروس [DR-02]")
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get(
        "configurationDefaults", {})

    # (١) المفتاحُ موجودٌ في الجذر. غيابُه ليس «لا رأيَ لنا» بل تسليمٌ لافتراض المنبع —
    #     وهو ما كان الحارسُ القديم يقبله صامتًا.
    assert "editor.textDirection" in defaults, (
        "‏`editor.textDirection` غائبٌ عن جذر `configurationDefaults` — "
        "والصمتُ هنا تسليمٌ لافتراضِ المنبع لا حيادٌ [DR-02]")

    # (٢) وقيمتُه `ltr` **توكيدًا**. و`auto` مرفوضةٌ بالاسم: منطقُها المكتوب يتبع لغةَ
    #     الواجهة لا المستند، فتردّ rtl في محرابٍ عربيٍّ أيًّا كان الملفّ.
    root = defaults["editor.textDirection"]
    assert root == "ltr", (
        f"‏جذرُ `editor.textDirection` = {root!r} والمطلوب 'ltr'. "
        "و'auto' ليست مَخرجًا: هي تتبع لغةَ الواجهة (isRtlLanguage(platform.language)) "
        "فتساوي 'rtl' في واجهةٍ عربيّة — وهي أخطرُ من rtl لأنّها تبدو حيادًا [DR-02]")

    # (٣) و`rtl` تُمنَح صراحةً — قائمةٌ **مغلقةٌ** لسطوحِ المضمون العربيّ في هذا المشروع.
    #     ومعها لغاتُ الكود العربيّةُ المفردات، بقائمتها المغلقة هي الأخرى.
    both = sorted(set(RTL_CONTENT) & set(RTL_CODE))
    assert not both, (
        "لغةٌ في قائمتَي النثر والكود معًا: " + " · ".join(both) +
        " — ولكلٍّ أرضيّةُ ارتفاعِ سطر، فتخرج من أرضيّة النثر بلا صوت [DR-02 · TY-02]")
    granted = (*RTL_CONTENT, *RTL_CODE)
    missing = [lang for lang in granted
               if (defaults.get(f"[{lang}]") or {}).get("editor.textDirection") != "rtl"]
    assert not missing, (
        "لغاتٌ من القائمتين بلا `rtl` بنطاق لغة: " + " · ".join(missing) +
        " — قلبُ الافتراض بلا منحٍ صريحٍ يسلب العربيّةَ اتّجاهَها [DR-02]")

    # (٤) ولا يعود الاتّجاهُ الجانبيُّ ينمو استثناءاتٍ من جديد: كلُّ كتلةٍ تحمل
    #     `editor.textDirection` يجب أن تكون من القائمة المغلقة وبقيمة `rtl`.
    strays = sorted(
        k[1:-1] for k, v in defaults.items()
        if k.startswith("[") and k.endswith("]") and isinstance(v, dict)
        and "editor.textDirection" in v
        and (k[1:-1] not in granted or v["editor.textDirection"] != "rtl"))
    assert not strays, (
        "كتلُ اتّجاهٍ خارج القائمة المغلقة: " + " · ".join(strays) +
        " — القائمةُ لا تطول باسمٍ بعد اسم، وذاك هو العطبُ الذي قُلِب الافتراضُ لأجله [DR-02]")

    # (٤ب) ولغةُ الكود تعرّفها إضافةٌ في السوق لا نشحنها، فلا يُثبَت معرِّفُها من المشحون في (٥):
    #      سندُها اسمُ الإضافة التي قُرئ منها المعرِّف، مكتوبًا بجانب القيمة. ولو شُحنت لغةٌ منها
    #      يومًا صار مكانُها (٥).
    note = str(defaults.get("_comment_text_direction", ""))
    unsourced = [f"{lang} ({ext})" for lang, ext in RTL_CODE.items()
                 if not re.fullmatch(r"[\w-]+\.[\w-]+", ext)
                 or not re.search(rf"(?<![\w.-]){re.escape(ext)}(?![\w-])", note)]
    assert not unsourced, (
        "لغةُ كودٍ يمينيّةٌ بلا إضافتها في `_comment_text_direction`: " + " · ".join(unsourced) +
        " — معرِّفٌ لا يُعرَف مصدرُه كتلةٌ ميّتةٌ لا يكشفها شيء [DR-02]")
    # والمجسُّ الحيّ لارتفاع السطر يشتقّ النثرَ من `rtl` كذلك، فيستثني لغاتِ الكود نفسَها.
    probe = re.search(r"const RTL_CODE = new Set\(\[([^\]]*)\]\)",
                      _read(os.path.join(ROOT, "tests", "runtime", "ty02.mjs")))
    assert probe and set(re.findall(r'"([^"]+)"', probe[1])) == set(RTL_CODE), (
        "‏`RTL_CODE` في tests/runtime/ty02.mjs لا يطابق لغاتِ الكود اليمينيّة هنا — "
        "فيقيس المجسُّ الحيُّ كودًا بأرضيّة النثر أو العكس [DR-02 · TY-02]")

    # (٥) وكلُّ اسمٍ من لغات المضمون **معرِّفُ لغةٍ مشحونٌ فعلًا** — فالكتلةُ المطبعيّةُ ميّتةٌ
    #     بلا أثرٍ ومَن يكتبها يصدّق أنّها تعمل. يُقرأ المشحونُ من امتدادات المنبع،
    #     ويُضاف المضمَّنان في النواة بعد إثباتِ وجودِهما في المصدر لا بالثقة.
    up = os.path.join(ROOT, ".upstream", "vscode")
    ext_dir = _upstream("vscode/extensions", "معرِّفاتُ اللغات المشحونة لقائمة rtl [DR-02](٥)")
    if ext_dir:
        shipped = set()
        # **ومن مصدرَين لا مصدرٍ واحد.** كان المسحُ يقرأ امتداداتِ المنبع وحدَها، ولغةُ
        # امتدادٍ من امتداداتنا نحن لا تظهر هناك إلّا بعد أن ينسخه البناء إلى
        # شجرة المنبع. فالحارسُ كان يقيس **حالةَ بناءٍ سابق** لا حقيقةَ الشحن: يحمرّ على
        # شجرةٍ نظيفةٍ أو أثناء بناءٍ يجري، ويخضرّ لأنّ بناءً قديمًا خلّف نسخةً — والاثنان
        # لا علاقةَ لهما بصحّة القائمة. وامتداداتُ محرابٍ **مشحونةٌ بالتعريف**: تُقرأ من
        # مصدرها في المستودع. (رُصد عند ترقية المنبع إلى 1.126، على شجرةٍ أُعيد ضبطُها.)
        for base in (ext_dir, os.path.join(ROOT, "extensions")):
            if not os.path.isdir(base):
                continue
            for name in os.listdir(base):
                pkg = os.path.join(base, name, "package.json")
                if not os.path.isfile(pkg):
                    continue
                try:
                    data = json.load(open(pkg, encoding="utf-8"))
                except (ValueError, OSError):
                    continue
                for lang in (data.get("contributes") or {}).get("languages") or []:
                    if lang.get("id"):
                        shipped.add(lang["id"])
        builtins = {
            "plaintext": os.path.join(
                up, "src", "vs", "editor", "common", "languages", "modesRegistry.ts"),
            "scminput": os.path.join(
                up, "src", "vs", "workbench", "contrib", "scm", "browser", "scmInput.ts"),
        }
        for lang, src in builtins.items():
            if os.path.isfile(src) and f"'{lang}'" in open(src, encoding="utf-8").read():
                shipped.add(lang)
        assert shipped, "لم يُقرأ معرِّفُ لغةٍ واحدٍ من المنبع — الفحصُ نفسُه معطوب [DR-02]"
        ghosts = [lang for lang in RTL_CONTENT if lang not in shipped]
        assert not ghosts, (
            "أسماءٌ في قائمة rtl ليست معرِّفاتِ لغةٍ مشحونة: " + " · ".join(ghosts) +
            " — كتلةٌ ميّتةٌ تُقرأ عاملةً [DR-02]")
        ours = [lang for lang in RTL_CODE if lang in shipped]
        assert not ours, (
            "لغةُ كودٍ يمينيّةٌ صارت مشحونة: " + " · ".join(ours) +
            " — سندُها المشحونُ لا إضافةُ السوق، فراجِع (٤ب) [DR-02]")

    # (٦) والاقترانُ الذي بدونه يصير القلبُ انحدارًا: الصناديقُ البسيطة «ودجاتٌ» تقرأ
    #     الجذرَ مباشرةً، فلولا `overrideIdentifier` لسلبها قلبُ الجذرِ اتّجاهَها —
    #     صندوقُ الالتزام أوّلَها [SC-01]. الشاهدُ في الرقعة نفسِها.
    patch = os.path.join(ROOT, "patches", "core", "030-simple-editor-rtl-input.patch")
    assert os.path.isfile(patch), "رقعةُ ٠٣٠ مفقودة — قلبُ الافتراض بلا `overrideIdentifier` يسلب صندوقَ الالتزام اتّجاهَه [SC-01 · DR-02]"
    body = open(patch, encoding="utf-8").read()
    reads = [ln for ln in body.splitlines()
             if ln.startswith("+") and "'editor.textDirection'" in ln]
    assert reads, (
        "رقعةُ ٠٣٠ لا تقرأ `editor.textDirection` للصناديق البسيطة [SC-01 · DR-02]")
    assert all("overrideIdentifier" in ln for ln in reads), (
        "‏`getSimpleEditorOptions` يقرأ `editor.textDirection` بلا `overrideIdentifier` — "
        "فيسري الجذرُ (ltr) وتُهمَل تجاوزاتُ اللغة، ويصير قلبُ الافتراض سَلبًا "
        "لصندوق الالتزام ولحقل المحادثة [SC-01 · DR-02]")
    # وارتفاعُ السطر يُقرأ بالمعرِّف نفسِه [TY-02]: الجذرُ ‎2.0‎ للكود وكتلةُ `[scminput]` ‎2.8‎،
    # فقراءةٌ بلا معرِّفٍ (رقعةٌ أُعيد توليدُها عند مزامنة المنبع) تُنزل الصندوقَ إلى قيمة الكود.
    lh_reads = [ln for ln in body.splitlines()
                if ln.startswith("+") and "getValue<number>('editor.lineHeight'" in ln]
    assert lh_reads and all("overrideIdentifier: 'scminput'" in ln for ln in lh_reads), (
        "رقعةُ ٠٣٠ تقرأ `editor.lineHeight` لصندوق الالتزام بلا `overrideIdentifier: 'scminput'` — "
        "فيأخذ الصندوقُ قيمةَ الكود ‎2.0‎ لا قيمةَ النثر ‎2.8‎ ويتداخل تشكيلُ رسالة الالتزام [SC-01 · TY-02]")
    assert "getSimpleEditorOptions(this.configurationService, 'scminput')" in body, (
        "صندوقُ الالتزام لا يمرّر معرِّفَه — فكتلةُ `[scminput]` ميّتةٌ بلا أثر "
        "[SC-01 · DR-02]")


@check("مسارُ رسم الطرفيّة `off` [DR-05/ب] — ‏WebGL يرسم خليّةً خليّةً فلا تتّصل العربيّة",
       subject="extensions/mihrab-shell/package.json")
def _terminal_gpu_is_off():
    """‏`DR-05` أقفل مسارَ **المحرّر** الرسوميّ بحجّة «طبقةُ GPU بلا معالجة اتّجاه».

    والحجّةُ نفسُها لم تكن مطبَّقةً على الطرفيّة — وهي السطحُ الذي يقرأ فيه المستخدمُ
    مخرَجَ برنامجه. وافتراضُ المنبع `auto` ⇒ WebGL، وقِيس على المشحون: أربعُ لوحاتِ
    رسمٍ وصفرُ صفوفٍ في DOM. ومسارُ WebGL يرسم من **أطلسِ رسومٍ خليّةً خليّة**، فالوصلُ
    السياقيُّ العربيُّ مستحيلٌ بنيويًّا: «مرحبا» ستّةُ حروفٍ منفصلة. وبلّغ المستخدمُ عنه
    بالاسم: «الحروف مقطعة».

    والحارسُ يمنع سقوطَ المفتاح صامتًا: إسقاطُه لا يرمي خطأً ولا يكسر بناءً — تعود
    الطرفيّةُ إلى WebGL وتتقطّع الحروفُ من جديد، ولا حارسَ حيًّا يبلغ هذا السطح.

    ويُقاس مع `editor.experimentalGpuAcceleration`: الحجّةُ واحدةٌ، فانفرادُ أحدهما
    بالقفل يعني أنّ الآخرَ سقط بلا قرار.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    assert os.path.isfile(shell), "‏mihrab-shell/package.json مفقود — الفحصُ يحرس العدم."
    defaults = json.load(open(shell, encoding="utf-8")).get(
        "contributes", {}).get("configurationDefaults", {})
    assert len(defaults) >= 20, (
        "‏" + str(len(defaults)) + " مفتاحًا فقط في configurationDefaults — الجردُ لا يُقرأ، "
        "وكلُّ توكيدٍ بعده يمرّ على العمى.")
    term = defaults.get("terminal.integrated.gpuAcceleration")
    assert term == "off", (
        "‏`terminal.integrated.gpuAcceleration` = " + repr(term) + " لا `off` — الطرفيّةُ "
        "ترسم بـWebGL خليّةً خليّةً من أطلسِ رسوم، فتتقطّع الحروفُ العربيّة [DR-05/ب].")
    ed = defaults.get("editor.experimentalGpuAcceleration")
    assert ed == "off", (
        "‏`editor.experimentalGpuAcceleration` = " + repr(ed) + " لا `off` — الحجّةُ واحدةٌ "
        "للسطحين، وانفرادُ الطرفيّة بالقفل يعني أنّ المحرّرَ سقط بلا قرار [DR-05].")


_CHAT_PROGRESS_KEY, _CHAT_PROGRESS_VALUE = "chat.experimental.persistentProgress", "drawMonochromeNoIcon"


def _chat_progress_errors(defaults, constants_ts, config_ts, ext_point_ts):
    """أخطاءُ افتراض مؤشّر «يعمل…» في قشرة محراب مقابلَ المنبع: المفتاحُ مضبوطٌ على «بلا علامة»، والمفتاحُ والقيمةُ
    معرَّفان في constants.ts (‏ChatConfiguration.PersistentProgress وChatProgressAnimation)، وكتلةُ الإعداد في
    chatProgressConfiguration.ts يقبل المنبعُ افتراضَ امتدادٍ لها: نطاقُها (إن وُجد) من ‏allowedScopes في
    configurationExtensionPoint.ts، وبلا ‏disallowConfigurationDefault — وإلّا حذف المنبعُ افتراضَنا بتحذيرٍ في السجلّ
    وحده. نصٌّ لا ملفّ."""
    import re
    errs = []
    got = defaults.get(_CHAT_PROGRESS_KEY)
    if got != _CHAT_PROGRESS_VALUE:
        errs.append(f"`{_CHAT_PROGRESS_KEY}` = {got!r} لا {_CHAT_PROGRESS_VALUE!r} — يعود المؤشّرُ يرسم علامةَ VS Code "
                    "أسفل الردّ الجاري (extensions/mihrab-shell/package.json)")
    key = re.search(r"\bPersistentProgress = '([^']+)'", constants_ts)
    if not key or key.group(1) != _CHAT_PROGRESS_KEY:
        errs.append(f"المنبعُ سمّى المفتاحَ {repr(key.group(1)) if key else 'اسمًا آخر'} لا {_CHAT_PROGRESS_KEY!r} — "
                    "افتراضُ القشرة يقع على مفتاحٍ لا يقرؤه أحد؛ حدِّث المفتاحَ في extensions/mihrab-shell/package.json "
                    "و_CHAT_PROGRESS_KEY")
    enum = re.search(r"export enum ChatProgressAnimation \{(.*?)\}", constants_ts, re.S)
    values = set(re.findall(r"=\s*'([^']+)'", enum.group(1))) if enum else set()
    if _CHAT_PROGRESS_VALUE not in values:
        errs.append(f"{_CHAT_PROGRESS_VALUE!r} ليست من قيم ChatProgressAnimation في المنبع ({sorted(values)}) — "
                    "القارئُ يردّها إلى off أو يُنذر؛ اختر القيمةَ الجديدة التي تُخفي العلامة، وحدِّث القشرةَ "
                    "و_CHAT_PROGRESS_VALUE وعقودَ patches/manifest.py")
    allowed = re.search(r"const allowedScopes = \[(.*?)\];", ext_point_ts)
    allowed = set(re.findall(r"ConfigurationScope\.(\w+)", allowed.group(1))) if allowed else set()
    if not allowed:
        errs.append("لا ‏allowedScopes في configurationExtensionPoint.ts — تغيّر قبولُ افتراضات الامتدادات في المنبع؟ "
                    "اقرأه وحدِّث هذا الفحصَ وعقدَه")
    block = re.search(r"\[ChatConfiguration\.PersistentProgress\]: \{(.*?)\n\t\},", config_ts, re.S)
    if not block:
        errs.append("لا كتلةَ [ChatConfiguration.PersistentProgress] في chatProgressConfiguration.ts — نُقل الإعداد؟ "
                    "ابحث عن ChatConfiguration.PersistentProgress في المنبع وحدِّث مسارَ اللقطة وعقدَها")
    else:
        scope = re.search(r"['\"]?\bscope['\"]?\s*:\s*ConfigurationScope\.(\w+)", block.group(1))
        if scope and allowed and scope.group(1) not in allowed:
            errs.append(f"إعدادُ المؤشّر صار بنطاق {scope.group(1)} وافتراضاتُ الامتدادات لا تُقبل إلّا لـ{sorted(allowed)} — "
                        "يحذف المنبعُ افتراضَنا بتحذيرٍ في السجلّ، فتعود العلامة (الافتراضُ يحتاج رقعةً لا configurationDefaults)")
        if re.search(r"\bdisallowConfigurationDefault:\s*true", block.group(1)):
            errs.append("إعدادُ المؤشّر صار ‏disallowConfigurationDefault — يحذف المنبعُ افتراضَنا بتحذيرٍ في السجلّ، "
                        "فتعود العلامة (الافتراضُ يحتاج رقعةً لا configurationDefaults)")
    return errs


@check("مؤشّرُ «يعمل…» في المحادثة بلا علامة VS Code: افتراضُ القشرة = مفتاحُ المنبع وقيمتُه، ويقبله المنبعُ من امتداد [BR-07]",
       subject="extensions/mihrab-shell/package.json", reads=["tests/apply/snapshot/src/vs/workbench/contrib/chat/common/constants.ts", "tests/apply/snapshot/src/vs/workbench/contrib/chat/browser/chatProgressConfiguration.ts", "tests/apply/snapshot/src/vs/workbench/api/common/configurationExtensionPoint.ts"])
def _chat_progress_default():
    """‏`chat.experimental.persistentProgress` افتراضُه في المنبع `draw`: علامةُ VS Code الملوّنة تُرسم متحرّكةً أسفل الردّ
    الجاري حتّى يكتمل. وقشرةُ محراب تضبطه `drawMonochromeNoIcon`. ولا مرقِّعَ يمسّه، فلو انجرف المنبعُ عادت العلامةُ
    بصمت: عقودُ L1 (‏patches/manifest.py) تقيس أنّ القيمةَ لا تُرسَم وتُخفي الخانة، وهنا يُقاس أنّ القشرةَ تقول القيمةَ
    التي يعرفها المنبع وأنّ المنبعَ يقبلها من امتداد."""
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    vs = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "workbench")
    snap = os.path.join(vs, "contrib", "chat")
    constants_ts = _read(os.path.join(snap, "common", "constants.ts")).replace("\r\n", "\n")
    config_ts = _read(os.path.join(snap, "browser", "chatProgressConfiguration.ts")).replace("\r\n", "\n")
    ext_point_ts = _read(os.path.join(vs, "api", "common", "configurationExtensionPoint.ts")).replace("\r\n", "\n")
    base = (defaults, constants_ts, config_ts, ext_point_ts)
    errs = _chat_progress_errors(*base)
    assert not errs, " · ".join(errs)
    # اختبارٌ ذاتيّ: كلُّ عطبٍ واقعيٍّ يُحمِّر.
    head = "\t\ttype: 'string',\n\t\tdefault: ChatProgressAnimation.Draw,"

    def with_line(line):
        return config_ts.replace(head, "\t\ttype: 'string',\n\t\t" + line + "\n\t\tdefault: ChatProgressAnimation.Draw,", 1)
    for label, args, frag in (
            ("افتراضُ المنبع draw", ({**defaults, _CHAT_PROGRESS_KEY: "draw"},) + base[1:], "يرسم علامةَ"),
            ("المفتاحُ محذوف", ({k: v for k, v in defaults.items() if k != _CHAT_PROGRESS_KEY},) + base[1:], "يرسم علامةَ"),
            ("المنبعُ أعاد تسمية المفتاح", (defaults, constants_ts.replace(
                "'chat.experimental.persistentProgress'", "'chat.progress.animation'", 1), config_ts, ext_point_ts),
             "سمّى المفتاحَ"),
            ("المنبعُ أسقط القيمة", (defaults, constants_ts.replace(
                "DrawMonochromeNoIcon = 'drawMonochromeNoIcon',", "", 1), config_ts, ext_point_ts), "ليست من قيم"),
            ("نطاقُ APPLICATION", (defaults, constants_ts, with_line("scope: ConfigurationScope.APPLICATION,"),
                                   ext_point_ts), "بنطاق APPLICATION"),
            ("نطاقُ APPLICATION_MACHINE", (defaults, constants_ts, with_line("scope: ConfigurationScope.APPLICATION_MACHINE,"),
                                           ext_point_ts), "بنطاق APPLICATION_MACHINE"),
            ("disallowConfigurationDefault", (defaults, constants_ts, with_line("disallowConfigurationDefault: true,"),
                                              ext_point_ts), "disallowConfigurationDefault"),
            ("المنبعُ غيّر قبولَ الافتراضات", (defaults, constants_ts, config_ts, ext_point_ts.replace(
                "const allowedScopes = [", "const permittedScopes = [", 1)), "allowedScopes")):
        assert args != base, f"مرساةُ الاختبار الذاتيّ «{label}» تغيّرت في اللقطة — حدِّثها"
        e = _chat_progress_errors(*args)
        assert any(frag in x for x in e), f"_chat_progress_errors لا يعضّ على «{label}» ({e[:2]})"
    # ونطاقٌ مسموحٌ لا يُحمِّر (القائمةُ مسموحةٌ لا محظورة).
    assert not _chat_progress_errors(defaults, constants_ts, with_line("scope: ConfigurationScope.WINDOW,"), ext_point_ts), (
        "_chat_progress_errors يرفض نطاقَ WINDOW المسموح")


_MODERN_UI_KEY = "workbench.experimental.modernUI"


def _modern_ui_errors(defaults, layout_service_ts, contrib_ts, ext_point_ts, themes_md):
    """أخطاءُ افتراض المظهر الزجاجيّ في قشرة محراب [GD-01]: ‏`workbench.experimental.modernUI` = true (رقعةُ VSCodium
    تجعل افتراضَ المنبع false)، والمفتاحُ هو ما يسمّيه المنبعُ ‏LayoutSettings.MODERN_UI، وكتلتُه في workbench.contribution.ts
    يقبل المنبعُ افتراضَ امتدادٍ لها (النطاق وdisallowConfigurationDefault)، وصفحةُ السمات على الموقع تقول طريقَ الرجوع إلى
    مظهر VS Code ما دام الزجاجُ افتراضًا. نصٌّ لا ملفّ."""
    import re
    errs = []
    got = defaults.get(_MODERN_UI_KEY)
    if got is not True:
        errs.append(f"`{_MODERN_UI_KEY}` = {got!r} لا true — رقعةُ VSCodium تطفئ الواجهةَ الحديثة، فتعود النافذةُ بلا "
                    "بطاقاتٍ ولا زجاج (extensions/mihrab-shell/package.json)")
    mkey = re.search(r"\bMODERN_UI = '([^']+)'", layout_service_ts)
    if not mkey or mkey.group(1) != _MODERN_UI_KEY:
        errs.append(f"المنبعُ سمّى المفتاحَ {repr(mkey.group(1)) if mkey else 'اسمًا آخر'} لا {_MODERN_UI_KEY!r} — "
                    "افتراضُ القشرة يقع على مفتاحٍ لا يقرؤه أحد؛ حدِّث المفتاحَ في extensions/mihrab-shell/package.json "
                    "و_MODERN_UI_KEY وصفحةَ السمات")
    scopes_ok = re.search(r"const allowedScopes = \[(.*?)\];", ext_point_ts)
    scopes_ok = set(re.findall(r"ConfigurationScope\.(\w+)", scopes_ok.group(1))) if scopes_ok else set()
    if not scopes_ok:
        errs.append("لا ‏allowedScopes في configurationExtensionPoint.ts — تغيّر قبولُ افتراضات الامتدادات في المنبع؟ "
                    "اقرأه وحدِّث هذا الفحصَ وعقدَه")
    setting = re.search(r"\[LayoutSettings\.MODERN_UI\]: \{(.*?)\n\t\t\t\},", contrib_ts, re.S)
    if not setting:
        errs.append("لا كتلةَ [LayoutSettings.MODERN_UI] في workbench.contribution.ts — نُقل الإعداد؟ ابحث عن "
                    "LayoutSettings.MODERN_UI في المنبع وحدِّث مسارَ اللقطة وعقدَها")
    else:
        mscope = re.search(r"['\"]?\bscope['\"]?\s*:\s*ConfigurationScope\.(\w+)", setting.group(1))
        if mscope and scopes_ok and mscope.group(1) not in scopes_ok:
            errs.append(f"الواجهةُ الحديثة صارت بنطاق {mscope.group(1)} وافتراضاتُ الامتدادات لا تُقبل إلّا لـ{sorted(scopes_ok)} — "
                        "يحذف المنبعُ افتراضَنا بتحذيرٍ في السجلّ فيعود مظهرُ VS Code (الافتراضُ يحتاج رقعةً لا configurationDefaults)")
        if re.search(r"\bdisallowConfigurationDefault['\"]?:\s*true", setting.group(1)):
            errs.append("الواجهةُ الحديثة صارت ‏disallowConfigurationDefault — يحذف المنبعُ افتراضَنا بتحذيرٍ في السجلّ "
                        "فيعود مظهرُ VS Code (الافتراضُ يحتاج رقعةً لا configurationDefaults)")
    sec = re.search(r"^## المظهر الزجاجيّ[^\n]*\n(.*?)(?=^## |\Z)", themes_md, re.M | re.S)
    if not sec:
        errs.append("لا قسمَ «## المظهر الزجاجيّ» في site/content/themes.md — الزجاجُ افتراضٌ ولا يجد المستخدمُ طريقَ الرجوع "
                    "إلى مظهر VS Code")
    else:
        # التشكيلُ يُنزع قبل المقارنة: «ألغِ» و«ألغ» تعليمةٌ واحدة.
        bare = re.sub("[\u064B-\u0652]", "", sec.group(1))
        own = re.escape(_MODERN_UI_KEY) + r"(?![\w.])"
        keyed = [p for p in bare.split("\n\n") if re.search(own, p)]
        back = [p for p in keyed if "VS Code" in p and ("ألغ تحديد" in p or "أزل العلامة" in p
                                                    or re.search(own + r"\"?:\s*false", p))]
        if not keyed:
            errs.append(f"قسمُ «المظهر الزجاجيّ» في صفحة السمات لا يذكر `{_MODERN_UI_KEY}` — البحثُ في الإعدادات عن غيره "
                        "لا يجد الإعدادَ الذي يعيد مظهرَ VS Code")
        elif not back:
            errs.append("قسمُ «المظهر الزجاجيّ» لا يقول طريقَ الرجوع إلى مظهر VS Code: لا فقرةَ فيها المفتاحُ و«VS Code» "
                        "و«ألغِ تحديد» (أو «أزل العلامة» أو «: false»)")
        fg = re.search(r"\bMODERN_UI_FROSTED_GLASS = '([^']+)'", layout_service_ts)
        # الاسمُ من داخل العلامتين لا ما بينهما كلُّه: ‏`@id:…` و`"…": false` صيغتان صحيحتان.
        named = {n for span in re.findall(r"`([^`]+)`", sec.group(1))
                 for n in re.findall(r"[\w.]*[Ff]rosted\w*", span)}
        # مفاتيحُ الزجاج كما يسمّيها المنبع (الأساسُ وكثافتُه…): يُقبل أيٌّ منها، ويُشترط الأساسُ.
        known = set(re.findall(r"\bMODERN_UI_FROSTED_GLASS\w* = '([^']+)'", layout_service_ts))
        if fg and (named - known or fg.group(1) not in named):
            errs.append(f"مفتاحُ الزجاج في صفحة السمات {sorted(named - known) or 'غائب'} لا {fg.group(1)!r} كما يسمّيه "
                        "المنبع — من يبحث عنه في الإعدادات لا يجده")
    return errs


@check("المظهرُ الزجاجيّ افتراضُ محراب: القشرةُ تشغّل الواجهةَ الحديثة بمفتاح المنبع، ويقبله المنبعُ من امتداد، والموقعُ يقول طريقَ الرجوع [GD-01]",
       subject="extensions/mihrab-shell/package.json", reads=["tests/apply/snapshot/src/vs/workbench/services/layout/browser/layoutService.ts", "tests/apply/snapshot/src/vs/workbench/browser/workbench.contribution.ts", "tests/apply/snapshot/src/vs/workbench/api/common/configurationExtensionPoint.ts", "site/content/themes.md"])
def _modern_ui_default():
    """‏`workbench.experimental.modernUI` افتراضُه true في المنبع وfalse بعد رقعة VSCodium، وبه وحدَه تظهر البطاقاتُ العائمة
    وورقةُ الزجاج (صنفُ floating-panels بوّابتُها). وقشرةُ محراب تضبطه true. ولا مرقِّعَ يمسّه، فلو انجرف المنبعُ عادت النافذةُ
    بلا زجاجٍ بصمت: عقودُ L1 (‏patches/manifest.py) تقيس المفتاحَ والكتلةَ والتطبيقَ الحيّ، وهنا يُقاس أنّ القشرةَ تقول المفتاحَ
    الذي يعرفه المنبع، وأنّ المنبعَ يقبله من امتداد، وأنّ الموقعَ يقول طريقَ الرجوع."""
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    vs = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "workbench")
    layout_service_ts = _read(os.path.join(vs, "services", "layout", "browser", "layoutService.ts")).replace("\r\n", "\n")
    contrib_ts = _read(os.path.join(vs, "browser", "workbench.contribution.ts")).replace("\r\n", "\n")
    ext_point_ts = _read(os.path.join(vs, "api", "common", "configurationExtensionPoint.ts")).replace("\r\n", "\n")
    themes_md = _read(os.path.join(ROOT, "site", "content", "themes.md")).replace("\r\n", "\n")
    base = (defaults, layout_service_ts, contrib_ts, ext_point_ts, themes_md)
    errs = _modern_ui_errors(*base)
    assert not errs, " · ".join(errs)
    # اختبارٌ ذاتيّ: كلُّ عطبٍ واقعيٍّ يُحمِّر.
    head = "[LayoutSettings.MODERN_UI]: {\n\t\t\t\t'type': 'boolean',"

    def with_line(line):
        return contrib_ts.replace(head, head + "\n\t\t\t\t" + line, 1)
    sec_start = themes_md.index("## المظهر الزجاجيّ")
    sec_end = themes_md.find("\n## ", sec_start)
    sec_end = len(themes_md) - 1 if sec_end < 0 else sec_end
    for label, args, frag in (
            ("افتراضُ VSCodium false", ({**defaults, _MODERN_UI_KEY: False},) + base[1:], "لا true"),
            ("السلسلةُ \"true\"", ({**defaults, _MODERN_UI_KEY: "true"},) + base[1:], "لا true"),
            ("المفتاحُ محذوف", ({k: v for k, v in defaults.items() if k != _MODERN_UI_KEY},) + base[1:], "لا true"),
            ("المنبعُ أعاد تسمية المفتاح", (defaults, layout_service_ts.replace(
                "'workbench.experimental.modernUI'", "'workbench.modernUI'", 1), contrib_ts, ext_point_ts, themes_md),
             "سمّى المفتاحَ"),
            ("الكتلةُ نُقلت", (defaults, layout_service_ts, contrib_ts.replace(head, "[LayoutSettings.MODERN_UI_V2]: {", 1),
                               ext_point_ts, themes_md), "لا كتلةَ"),
            ("نطاقُ APPLICATION", (defaults, layout_service_ts, with_line("scope: ConfigurationScope.APPLICATION,"),
                                   ext_point_ts, themes_md), "بنطاق APPLICATION"),
            ("disallowConfigurationDefault", (defaults, layout_service_ts, with_line("'disallowConfigurationDefault': true,"),
                                              ext_point_ts, themes_md), "disallowConfigurationDefault"),
            ("المنبعُ غيّر قبولَ الافتراضات", (defaults, layout_service_ts, contrib_ts, ext_point_ts.replace(
                "const allowedScopes = [", "const permittedScopes = [", 1), themes_md), "allowedScopes"),
            ("قسمُ الموقع محذوف", base[:4] + (themes_md[:sec_start] + themes_md[sec_end + 1:],), "لا قسمَ"),
            ("نطاقُ APPLICATION مقتبسًا", (defaults, layout_service_ts, with_line("'scope': ConfigurationScope.APPLICATION,"),
                                         ext_point_ts, themes_md), "بنطاق APPLICATION"),
            ("قسمُ الموقع بلا المفتاح", base[:4] + (themes_md.replace(_MODERN_UI_KEY, "الواجهة الحديثة"),), "لا يذكر"),
            ("قسمُ الموقع بلا VS Code", base[:4] + (themes_md.replace("VS Code", "المنبع"),), "طريقَ الرجوع"),
            ("قسمُ الموقع يقول الاتّجاهَ المعاكس", base[:4] + (themes_md.replace("ألغِ تحديدَ المربّع", "حدِّد المربّع")
                                                     .replace(": false`", ": true`"),), "طريقَ الرجوع"),
            ("قسمُ الموقع بمفتاحٍ أطول", base[:4] + (themes_md.replace(
                _MODERN_UI_KEY + "`", _MODERN_UI_KEY + "EditorTabStyle`").replace(
                _MODERN_UI_KEY + "\": false", _MODERN_UI_KEY + "EditorTabStyle\": false"),), "لا يذكر"),
            ("مفتاحُ الزجاج في الموقع قديم", base[:4] + (themes_md.replace(
                "`workbench.modernUIFrostedGlass`", "`workbench.experimental.modernUIFrostedGlass`"),), "مفتاحُ الزجاج"),
            ("مفتاحُ الزجاج في الموقع مختصر", base[:4] + (themes_md.replace(
                "`workbench.modernUIFrostedGlass`", "`workbench.frostedGlass`"),), "مفتاحُ الزجاج"),
            ("مفتاحُ الزجاج غائبٌ عن الموقع", base[:4] + (themes_md.replace(
                "`workbench.modernUIFrostedGlass`", "إعدادِ الزجاج"),), "مفتاحُ الزجاج")):
        assert args != base, f"مرساةُ الاختبار الذاتيّ «{label}» تغيّرت في اللقطة — حدِّثها"
        e = _modern_ui_errors(*args)
        assert any(frag in x for x in e), f"_modern_ui_errors لا يعضّ على «{label}» ({e[:2]})"
    assert not _modern_ui_errors(*base[:4], themes_md.replace("بالطريقة نفسها،", "بالطريقة نفسها (وكثافتُه `workbench.modernUIFrostedGlassOpacity`)،")), "_modern_ui_errors يرفض مفتاحَ كثافة الزجاج الحقيقيّ في المنبع"
    for form in ("`@id:workbench.modernUIFrostedGlass`", "`\"workbench.modernUIFrostedGlass\":false`"):
        assert not _modern_ui_errors(*base[:4], themes_md.replace("`workbench.modernUIFrostedGlass`", form)), \
            f"_modern_ui_errors يرفض مفتاحَ الزجاج بصيغة {form}"
    assert not _modern_ui_errors(*base[:4], themes_md.replace("ألغِ تحديدَ المربّع", "ألغ تحديد المربع")
                                 .replace(": false`", "`")), "_modern_ui_errors يرفض «ألغ تحديد» بلا تشكيل"
    assert not _modern_ui_errors(defaults, layout_service_ts, with_line("scope: ConfigurationScope.WINDOW,"),
                                 ext_point_ts, themes_md), "_modern_ui_errors يرفض نطاقَ WINDOW المسموح"
