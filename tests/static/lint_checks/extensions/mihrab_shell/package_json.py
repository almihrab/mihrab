# -*- coding: utf-8 -*-
"""فحوصُ افتراضات قشرة محراب `extensions/mihrab-shell/package.json` (‏configurationDefaults): إبرازُ يونيكود في
نطاقات اللغة [AR-04]، والخطُّ العربيُّ المحزوم [AR-02]، وصندوقُ رسالة الالتزام [SC-01]، ووحدةُ التصحيح [DG-01]،
وحدودُ الكلمة [IN-01]، وتنزيلُ أنواع TypeScript مطفأٌ [DEF-01]، ومعلوماتُ حزم npm مطفأةٌ [NPM-01].

منقولةٌ كما هي [TST-04]: الخمسةُ الأولى من css_layer.py، وتنزيلُ الأنواع من network.py، ومعلوماتُ npm من npm_online.py
فحُذفت تلك الوحدة إذ لم يبقَ فيها فحص (فمن كان يشغّل `--module npm_online` يشغّل الآن هذه الوحدةَ لفحص الافتراض،
و`build.patch_npm_online_info` لفحص المرقِّع). يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module extensions.mihrab_shell.package_json` (ثانية)،
و`--where extensions/mihrab-shell/package.json` يسردها.
وتستورد `_net` من network.py كما يفعل online_settings.py، فيقترن بها `--changed`؛ ونقلُه إلى مساعدٍ مؤجَّلٌ حتى تنتقل
فحوصُ network.json إلى مرآتها.
"""
import copy
import json
import os
import re

from lint_checks._css import _strip_css_comments
from lint_checks._framework import M, ROOT, _read, check
from lint_checks._metrics import _upstream_round
from lint_checks.network import _net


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
