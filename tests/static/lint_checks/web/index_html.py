# -*- coding: utf-8 -*-
"""‏`web/index.html`، صفحةُ مضيف المتصفّح، مع سكربتَي إقلاعها `boot.js` و`boot-early.js` [WEB-04]: الصفحةُ تصل سكربتاتِها
بالترتيب [WEB-09]، والسمةُ الافتراضيّةُ من سمات mihrab-themes، والهويّةُ تُقرأ ولا تُكتَب مرّتين، ووجهةُ الـwebview لا من المنبع ولا من أصلنا،
بل من مفتاح `webview` في urls.json و`{{uuid}}` أوّلَ الاسم وتنتهي بمجلّد `pre/` [WEB-13]،
والتكبيرُ مسموح، ومستمِعُ الأخطاء في طور الالتقاط، ووسومُ التبكير من الأصل نفسه [WEB-10].

منقولٌ من نقطة الدخول ومعه توكيدا [WEB-13] [TST-04]، ورسائلُه تسمّي `boot-early.js` حيث انتقل ما تصفه منذ [WEB-09].
يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module web.index_html` (ثانية)، و`--where web/index.html` يسرده.
"""
import json
import os
import re

from lint_checks._framework import ROOT, _read, check
from lint_checks._source import _code


# ── صفحةُ مضيف المتصفّح تفي بما تَعِد [WEB-04] (من نقطة الدخول)
@check("صفحةُ مضيفِ المتصفّح تفي بما تَعِد [WEB-04]",
       subject="web/index.html", reads=["web/boot.js", "web/boot-early.js", "extensions/mihrab-themes/package.json"])
def _web_host_page_contract():
    """أربعةُ عيوبٍ قِيست في `web/` وكلُّها كانت خارج كلّ طبقة — لأنّ الملفّين جديدان.

    الشجرةُ الثابتةُ بلا `product.json`، فصفحةُ المضيف هي الهويّةُ كلُّها **وسلوكُ
    الإقلاع كلُّه**. وخطأٌ حرفيٌّ واحدٌ فيها لا يُسقِط بناءً ولا يُحمِّر فحصًا: يُسقِط
    السمةَ، أو يحجب المحرِّرَ، أو يجلب إطارًا من شبكة المنبع — صامتًا.
    """
    web = os.path.join(ROOT, "web")
    boot = _code(_read(os.path.join(web, "boot.js")))
    # ‏[WEB-09] سلوكُ الإقلاع انتقل من كتلةٍ داخل الصفحة إلى `boot-early.js`. والحارسُ
    # يقرأ **الاثنين معًا** لا الصفحةَ وحدَها: أوّلُ صياغةٍ بعد النقل كانت ستمرّ خضراءَ
    # على صفحةٍ فارغةٍ من كلّ ما تفحصه — وهو أسوأُ ما يقع لحارس. والصفحةُ تبقى مقروءةً
    # لما هو فيها فعلًا (وسومٌ ووصلات)، والدمجُ لِما قد يسكن هنا أو هناك.
    early = _code(_read(os.path.join(web, "boot-early.js")))
    html_only = _code(_read(os.path.join(web, "index.html")), html_mode=True)
    html = html_only + "\n" + early

    # وربطُ الملفّ بالصفحة **مقيسٌ لا مفترَض**: ملفٌّ سليمٌ لا تصله الصفحةُ لا يعمل،
    # ووسمٌ بـ`type="module"` يُؤجَّل بعد الوحدات فيصل `_VSCODE_FILE_ROOT` متأخّرًا.
    assert '<script src="boot-early.js"></script>' in html_only, (
        "‏index.html لا تصل `boot-early.js` بوسمٍ كلاسيكيّ — إمّا لا تصله أصلًا "
        "(فلا يُضبَط `_VSCODE_FILE_ROOT`)، وإمّا وصلته وحدةً مؤجَّلةً بعد الوحدات "
        "التي تقرؤه [WEB-09]")
    assert html_only.find('src="boot-early.js"') < html_only.find('src="boot.js"'), (
        "‏boot-early.js بعد boot.js في الصفحة — الترتيبُ يقلب شرطَ الإقلاع [WEB-09]")

    # (أ) اسمُ السمة **حرفيّ**، وانحرافُه يعني ارتدادًا إلى Dark Modern — أي أنّ
    #     محرابَ المتصفّح يبدو VS Code. كان «محراب الداكن» والصوابُ «محراب الداكنة».
    m = re.search(r"'workbench\.colorTheme':\s*'([^']+)'", boot)
    assert m, "‏boot.js بلا سمةٍ افتراضيّة — الورشةُ ترتدّ إلى سمة المنبع"
    theme = m.group(1)
    pkg = json.loads(_read(os.path.join(ROOT, "extensions", "mihrab-themes", "package.json")))
    labels = [t.get("label") for t in pkg.get("contributes", {}).get("themes", [])]
    assert theme in labels, (
        "سمةُ boot.js «" + theme + "» ليست من سمات mihrab-themes " + str(labels)
        + " — الورشةُ سترتدّ إلى سمة المنبع بلا شكوى")

    # (ب) الهويّةُ تُقرأ ولا تُكتَب مرّتين. مفاتيحُ المنتَج الحرفيّةُ هنا تعني نسخةً
    #     ثانيةً من `product-overrides/product.json` تفترق عنها بصمت — وقد افترقت.
    assert "_MIHRAB_PRODUCT" in boot, \
        "‏boot.js لا يقرأ الهويّةَ المشتقّة — عاد يكتبها بنفسه؟"
    for key in ("nameLong", "extensionsGallery", "documentationUrl", "licenseUrl"):
        assert ('"' + key + '"') not in boot and ("'" + key + "'") not in boot \
            and (key + ":") not in boot, \
            "«" + key + "» مكتوبٌ حرفيًّا في boot.js — هويّةٌ ثانيةٌ تنحرف عن product-overrides"
    assert "product.web.js" in html, \
        "‏index.html لا يصل product.web.js — الصفحةُ تُقلِع بلا هويّة"

    # (ج) وجهةُ الـwebview: تركُها فارغةً **لا** يخدمها محلّيًّا — المنبعُ يرتدّ إلى
    #     ‏`{{uuid}}.vscode-cdn.net`. أي أنّ الصمتَ هنا يعني شبكةَ مايكروسوفت.
    # ‏`\b…:` لا `in`: أوّلُ صياغةٍ قبلت `_webviewEndpoint:` — أي أنّ تعطيلَ الحقل
    # بحرفٍ واحدٍ كان يمرّ من تحتها. كشفه مُصابُ PF-03 لا القراءة.
    assert re.search(r"\bwebviewEndpoint:", boot), (
        "لا `webviewEndpoint` في boot.js — والمنبعُ يرتدّ إلى vscode-cdn.net، "
        "فمعاينةُ Markdown تُرسل عنوانَ الزائر إلى شبكة المنبع ثمّ ترجع 404")
    assert "webviewContentExternalBaseUrlTemplate" not in boot, \
        "مفتاحان لوجهةٍ واحدة — `webviewEndpoint` يسبقه فيصير الثاني وهمًا"
    # ‏[WEB-13] ولا أصلُنا نفسُه: `pre/index.html` لا يعمل إلّا تحت اسمٍ يبدأ ببصمته (تجزئةُ أصل
    #     الورشة مع معرّفٍ عشوائيٍّ لكلّ webview)، فوجهةٌ من أصلنا (‏`document.baseURI` أو مسارٌ
    #     نسبيّ) تعني كلَّ لوحةٍ فارغة. والوجهةُ من مفتاح `webview` في urls.json لا نطاقٌ حرفيّ،
    #     و`{{uuid}}` أوّلُ الاسم لا في المسار.
    m = re.search(r"\bwebviewEndpoint:\s*'([^']*)'", boot)
    assert m and m.group(1).startswith("https://{{uuid}}.@@webview|bare@@/"), (
        "وجهةُ الـwebview في boot.js ليست `https://{{uuid}}.@@webview|bare@@/…`: "
        + repr(m.group(1) if m else None) + " — من أصلنا يرفضها `pre/index.html` فتفرغ كلُّ لوحة [WEB-13]")
    assert m.group(1).endswith("/out/vs/workbench/contrib/webview/browser/pre/"), (
        "وجهةُ الـwebview في boot.js لا تنتهي بمجلّد `pre/` في الشجرة المنشورة: " + repr(m.group(1)) + " [WEB-13]")

    # (د) الاسمُ الصحيحُ للخيار: `workspaceTrustEnabled` ليس في الـAPI فيُتجاهَل صامتًا،
    #     والنتيجةُ كانت تتحقّق بالمصادفة لا بالقرار.
    # آيفون وآيباد [T422]: كروم وإدج عليهما محرّكُ سفاري، فلا يفتحان مجلّدًا. والماكُ بلا لمسٍ ليس آيباد.
    assert re.search(r"\? \(ios \? '[^']*آيفون وآيباد[^']*' : '[^']*Chrome أو Edge[^']*'\)", boot) and re.search(
        r"const ios = /iPhone\|iPad\|iPod/\.test\(navigator\.userAgent\)\s*\|\| \(/Macintosh/\.test\(navigator\.userAgent\) && navigator\.maxTouchPoints > 1\);", boot), (
        "الشريطُ ينصح بـChrome أو Edge على آيفون وآيباد أيضًا، ولا يفتحان مجلّدًا هناك، أو يُعَدّ كلُّ ماكٍ آيباد [T422]")
    assert "workspaceTrustEnabled:" not in boot, \
        "‏workspaceTrustEnabled ليس في IWorkbenchConstructionOptions — الاسمُ enableWorkspaceTrust"
    # ونفيُ الخطأ لا يُثبِت الصواب: حذفُ المفتاح كلِّه كان يمرّ، والنتيجةُ تعود
    # مصادفةً (`disableWorkspaceTrust = !options.enableWorkspaceTrust`) — وهو بعينه
    # ما يشكو منه التعليقُ في boot.js. فيُطلَب الاسمُ الصحيحُ صراحةً.
    assert re.search(r"\benableWorkspaceTrust:", boot), \
        "لا `enableWorkspaceTrust` في boot.js — القرارُ يتحقّق بالمصادفة لا بالقصد"

    # (هـ) الاستيرادُ ديناميّ: الساكنُ يُقيَّم قبل أن يُنفَّذ سطرٌ من الملفّ، فلا يبلّغ
    #      أحدٌ حين تفشل الحزمةُ نفسُها — وهو أرجحُ عطبِ نشرٍ ثابت.
    assert "await import(" in boot, \
        "استيرادٌ ساكنٌ في boot.js — فشلُ الحزمة يترك الزائرَ أمام شريطٍ يدور إلى الأبد"

    # (و) وشاشةُ الإقلاع لا تُرسَم فوق ورشةٍ تعمل. الشاشةُ inset:0;z-index:9999.
    assert "document.querySelector('.monaco-workbench')" in html, \
        "‏fail() في boot-early.js بلا حارسِ «الورشةُ ظهرت» — شاشةُ فشلٍ تحجب محرِّرًا يعمل"
    # `html` مجرَّدٌ سلفًا في الأعلى — ولا يُجرَّد ثانيةً: تجريدان مختلفان في ملفٍّ
    # واحدٍ يعني أنّ الحارسَ يقيس نصَّين لا نصًّا.
    assert not re.search(r"once:\s*true", html), \
        "‏{ once: true } على مُلتقِط الأخطاء يحرقه على أوّل خطأٍ ثانويّ فيُعمينا عن الحاسم"

    # (ز) وثلاثةُ وعودٍ للمستخدم: لا منعَ تكبير (WCAG 1.4.4)، ولا فكَّ وصلٍ للعربيّة،
    #     ولا صمتَ أمام زائرٍ بلا جافاسكربت.
    # يُقاس **وسمُ viewport نفسُه** لا الملفُّ كلُّه: التعليقُ الذي يشرح لماذا حُذفا
    # يذكرهما بحكم موضوعه، ومنعُه يجعل الحارسَ يعاقب التوثيق.
    vp = re.search(r'<meta\s+name="viewport"[^>]*>', html)
    assert vp, "لا <meta viewport> — الصفحةُ تُعرَض بعرضِ سطحِ مكتبٍ على الهاتف"
    assert "user-scalable" not in vp.group(0) and "maximum-scale" not in vp.group(0), \
        "منعُ التكبير في <meta viewport> — مخالفةُ WCAG 1.4.4 (تغييرُ حجم النصّ)"
    # ‏[T416] والحدُّ الأدنى للتصغير لازم: ‏getClientArea تقرأ `innerWidth`، وكروم أندرويد يصغّر الصفحةَ بعد التدوير لتسع
    # محتوًى أعرض، فيكبر `innerWidth` معها وتبقى المنضدةُ بعرض الوضع الأفقيّ (قِيس: 411 صار 914).
    assert re.search(r"\bminimum-scale=1(?:\.0)?\s*[,\"]", vp.group(0)), (
        "لا `minimum-scale=1.0` في <meta viewport> — تدويرُ هاتف أندرويد ثمّ إعادتُه يترك الواجهةَ مصغَّرةً إلى نصفها [T416]")
    assert "width=device-width" in vp.group(0), "لا `width=device-width` في <meta viewport> — الواجهةُ بعرضٍ ثابتٍ لا بعرض الهاتف [T416]"
    # ويُقاس **كلُّ ما يورَث إلى الاسم** لا قاعدتُه وحدَها: `letter-spacing` على
    # `#mihrab-boot` أو على `body` يبلغ `.name` بالوراثة، فتنفصل الحروفُ كما لو
    # كُتِبت في قاعدته. والمسافةُ قبل `{` ليست مضمونةً كذلك.
    for _sel in (r"#mihrab-boot\s*\.name\s*\{", r"#mihrab-boot\s*\{", r"\bbody\s*\{"):
        for _m in re.finditer(_sel + r"[^}]*", html):
            assert "letter-spacing" not in _m.group(0), (
                "‏letter-spacing يبلغ «محراب» فيفكّ وصلَ حروفها — وهي أوّلُ كلمةٍ "
                "يراها الزائر، وهي العلامةُ نفسُها")
    assert "<noscript>" in html, "لا <noscript> — زائرٌ بلا جافاسكربت يرى مستطيلًا صامتًا"
    # و`aria-busy` على حاوية الإقلاع **تعكس نيّتَها**: تأمر قارئَ الشاشة بكتم
    # التحديثات الحيّة في شجرته، و`#mihrab-hint` بداخلها `aria-live` — فتُكتَم
    # المراحلُ الأربعُ ورسالةُ الفشل معًا. أُضيفت مرّةً بوصفها تحسينًا للوصول.
    assert "aria-busy" not in html, (
        "‏`aria-busy` في صفحة المضيف تكتم `aria-live` بداخلها — تحسينُ وصولٍ "
        "ينقلب صمتًا")

    # (ط) والالتقاطُ في طورِ **الالتقاط**: أخطاءُ الموارد (وسمُ script يرجع 404 أو
    #     نوعَ MIME خاطئًا) لا تصعد إلى `window`. ومستمِعٌ بلا `capture` لا يرى العطبَ
    #     الذي نُقلت آلةُ الحالة إلى الصفحة لأجله — قِيس أنّه لم يكن يراه، فبقي
    #     الزائرُ أمام شريطٍ يدور ١٢٠ ثانيةً على نشرٍ ناقص.
    #
    # ويُقاس **الاستدعاءُ نفسُه** لا جِوارُه: أوّلُ صياغةٍ كانت نافذةَ ١٤٠٠ محرفٍ تنتهي
    # بـ`, true)`. فبإسقاط `true` من مستمِع `error` وإضافةِ أيّ مستمِعٍ آخر بـ`, true)`
    # في المدى يبقى الحارسُ أخضر (قِيس: المسافةُ إلى `unhandledrejection` ٦٧٧ محرفًا)
    # — ونموُّ جسمِ المُعالِج فوق الحدّ يُحمِّره كذبًا. فيُقتطَع الاستدعاءُ بموازنة
    # الأقواس، ويُسأل عن وسيطه الثالث.
    _at = html.find("addEventListener('error'")
    if _at < 0:
        _at = html.find('addEventListener("error"')
    assert _at >= 0, "لا مستمِعَ `error` في boot-early.js ولا في index.html إطلاقًا"
    _depth, _end = 0, -1
    for _k in range(html.index("(", _at), len(html)):
        if html[_k] == "(":
            _depth += 1
        elif html[_k] == ")":
            _depth -= 1
            if _depth == 0:
                _end = _k
                break
    assert _end > 0, "استدعاءُ `addEventListener` غيرُ مغلق (‏index.html + boot-early.js) — بنيةٌ لم تُقرأ"
    _call = html[_at:_end + 1]
    assert re.search(r",\s*true\s*\)\s*$", _call), (
        "مستمِعُ `error` في boot-early.js بلا `capture` — أخطاءُ الموارد لا تصعد إلى "
        "window، فيبقى الزائرُ أمام شريطٍ يدور حتّى المهلة")

    # (ط) [WEB-10] وسومُ التبكير: **الطرفُ الذي يُقرأ من الصفحة وحدها.**
    #     الوجودُ في الشجرة يفحصه `patch_web_host.py --verify` لأنّه وحده يرى
    #     المبنيَّ؛ وما يلي يُقرأ هنا لأنّه خطأٌ في الصفحة نفسِها، ولأنّ فحصَ
    #     البناء لا يجري إلّا في بناءٍ كامل.
    #
    #     و`crossorigin` على تبكير الخطّ **ليست زينةً**: الخطوطُ تُجلَب في وضع
    #     CORS مجهولٍ حتّى من أصلِها، فتبكيرٌ بلا الرّاية لا يطابق طلبَ
    #     `@font-face` **فيُنزَّل الخطُّ مرّتَين**. وهو عطبٌ **يبدو ناجحًا**:
    #     الخطُّ يظهر، والصفحةُ تعمل، والكلفةُ وحدها تضاعفت — أي أنّ التحسينَ
    #     صار ضررًا بلا أثرٍ مرئيّ. وهذا أخبثُ من تبكيرٍ مكسورٍ يُرى.
    _pre = re.findall(
        r'<link\s(?=[^>]*rel="(?:module)?preload")[^>]*\shref="([^"]+)"', html_only)
    assert _pre, (
        "‏لا وسمَ تبكيرٍ في `web/index.html` — والفحصُ يقيس صفرًا. إن أُسقِط "
        "التبكيرُ عمدًا فأسقِط فحصَ [WEB-10] من tests/static/lint_checks/web/index_html.py معه بسببٍ مكتوب")
    for _h in _pre:
        assert "://" not in _h and not _h.startswith("//"), (
            "‏تبكيرٌ إلى أصلٍ خارجيّ: " + _h + " — والصفحةُ تخدم من أصلِها وحده، "
            "وسياسةُ الأمان تحجبه فتدفع رحلةً لا تقبض شيئًا [CSP-01][WEB-10]")
    for _m in re.finditer(r'<link\s[^>]*\sas="font"[^>]*>', html_only):
        assert "crossorigin" in _m.group(0), (
            "‏تبكيرُ خطٍّ بلا `crossorigin` — الخطوطُ تُجلَب في وضع CORS مجهولٍ "
            "حتّى من أصلِها، فالتبكيرُ لا يطابق طلبَ `@font-face` ويُنزَّل الخطُّ "
            "مرّتَين. تحسينٌ يضاعف الكلفةَ ومظهرُه سليم [WEB-10]")

    # (ح) ولوحُ الترحيب: موجودٌ ومعرَّبٌ في هذه الشجرة، و`'none'` كانت تُخفيه فتترك
    #     الزائرَ الأوّلَ أمام فراغٍ لا يشرح شيئًا.
    assert "'workbench.startupEditor': 'none'" not in boot, \
        "‏startupEditor='none' يُخفي لوحَ ترحيبٍ **مبنيًّا ومعرَّبًا** — فراغٌ بلا سبب"


@check("شريطُ «محرابٌ يعمل في متصفّحك» لا يغطّي لوحةَ الأوامر ولا التنقّلَ ولا شريطَ الحالة [T702]",
       subject="web/boot.js", reads=["patches/core/mihrabPhoneBar.ts", "patches/core/mihrabKeyRow.ts"])
def _notice_under_the_menus():
    boot = _code(_read(os.path.join(ROOT, "web", "boot.js")))
    at = boot.find("function capabilityNotice()")
    assert at > 0, "لا capabilityNotice في boot.js: الشريطُ نُقل، فانقل فحصَه معه [T702]"
    body = boot[at:boot.index("\n}", at)]
    assert "workbench.appendChild(bar)" in body and "document.body.appendChild" not in body, (
        "الشريطُ على الصفحة لا في المنضدة، فيعلو على كلّ ما فيها ويغطّي حقلَ لوحة الأوامر على الهاتف [T702]")
    layers = [int(z) for z in re.findall(r"z-index:\s*(\d+)", body)]
    assert layers and all(35 < z < 40 for z in layers), (
        f"طبقةُ الشريط {layers}: فوق مقابض اللوحات (35) ودون ألواح الهاتف (40) والقوائم ولوحة الأوامر [T702]")
    assert "getBoundingClientRect().bottom - status.top" in body, (
        "الشريطُ لا يقف فوق شريط الحالة حيث هو: ارتفاعُه 38 في سمتَي محراب، وعلى الهاتف تحته التنقّل [T702]")
    bars = _read(os.path.join(ROOT, "patches", "core", "mihrabPhoneBar.ts"))
    for name in ("--mihrab-phone-bar", "--mihrab-phone-right", "--mihrab-phone-left"):
        assert f"var({name},0px)" in body and f"'{name}'" in bars, (
            f"«{name}» ليس في الشريط وفي mihrabPhoneBar.ts معًا: يقف فوق ما تحجزه أشرطةُ الهاتف [T702]")
    keys = _read(os.path.join(ROOT, "patches", "core", "mihrabKeyRow.ts"))
    assert "querySelector(':scope > .mihrab-key-row') ? 'none' : 'flex'" in body and "'.mihrab-key-row'" in keys, (
        "الشريطُ يغطّي سطرَ الكتابة ولوحةُ المفاتيح مفتوحة: يختفي ما دام صفُّ المفاتيح (mihrabKeyRow.ts) في المنضدة [T702]")
    assert "new ResizeObserver(place)" in body and "resized.observe(el)" in body, (
        "لا يُعاد وضعُ الشريط حين يُدار الهاتف أو يُخفى شريطُ الحالة [T702]")
    assert "(pointer: coarse)" in body and "min-height:44px" in body, "زرُّ «فهمت» أقصرُ من هدف اللمس (44) على الهاتف [T702]"


@check("شاشةُ الإقلاع تبقى حتّى تلبس المنضدةُ سمتَها، ولا تحبسها [T704]", subject="web/boot.js")
def _splash_until_themed():
    boot = _code(_read(os.path.join(ROOT, "web", "boot.js")))
    at = boot.find("const seen = new MutationObserver(")
    assert at > 0, "لا مراقبَ لظهور المنضدة في boot.js: انقل الفحصَ معه [T704]"
    body = boot[at:boot.index("seen.observe(document.body", at)]
    assert r"/-(json|tmTheme)(\s|$)/.test(workbench.className)" in body and "attributeFilter: ['class']" in body, (
        "شاشةُ الإقلاع تُرفع قبل السمة: في أوّل زيارةٍ يكبر شريطُ الحالة أمام الزائر ويتحرّك المحرّر [T704]")
    assert "if (dressed()) { show(); }\n  });" in body, (
        "العائدُ سمتُه على المنضدة من أوّل رسم، فلا يتغيّر صنفُها: ينتظر المهلةَ كلَّها [T704]")
    late = re.search(r"setTimeout\(show, (\d+)\)", body)
    assert late and int(late.group(1)) <= 2000, "سمةٌ لا تصل تحبس المحرّرَ خلف شاشة الإقلاع: لا مهلةَ، أو أطولُ من ثانيتين [T704]"
    assert body.count("boot.ok()") == 1 and body.index("function show()") < body.index("boot.ok()"), (
        "‏boot.ok() خارج show(): تُرفع الشاشةُ قبل السمة [T704]")
    once = body[body.index("function show()"):body.index("boot.ok()")]
    assert "theme.disconnect();" in once and "clearTimeout(late);" in once, (
        "‏show() تعمل أكثرَ من مرّة: كلُّ تبديل سمةٍ أو انقضاءُ المهلة يضع شريطَ تنبيهٍ آخر [T704]")
