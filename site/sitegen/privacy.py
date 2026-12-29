# -*- coding: utf-8 -*-
"""صفحةُ الخصوصيّة (‏`/privacy/`) من `network.json` نفسِه [PRIV-PAGE].

شرطُ SignPath Foundation: برنامجٌ ينقل بياناتٍ إلى أنظمةٍ أخرى يصف ذلك في سياسة خصوصيّة، وتذكر سياسةُ
التوقيع سياسةَ الخصوصيّة وسياساتِ الأطراف الأخرى التي يمسّ المستخدمَ عملُها. والاتّصالاتُ موصوفةٌ في
`network.json` تقرؤه فحوصُ البناء واختبارُ الشبكة الحيّ؛ فالصفحةُ تُولَّد منه لا تُنسخ: نسختان تختلفان
بعد أوّل اتّصالٍ جديد، والزائرُ يقرأ القديمة.

⛔ **الصفحةُ لا تَعِد بأكثرَ ممّا قيس.** «قيس إيقافُه» لا يُكتب إلّا لاتّصالٍ معه `off.measured_alone`
(سيناريو solo: المفاتيحُ الأخرى مطفأة)؛ ولا تقول إنّ القائمةَ كلُّ ما يتّصل به محراب. وحدودُ القياس قسمٌ فيها.
"""
import html
import urllib.parse

from .data import NETWORK, REPO, render_urls
from .data import NETWORK_LIB as network
from .templates import nav_html, page_shell, toc_html, toc_phone_html
from .text import render_md

SLUG = "privacy"
TITLE = "سياسة الخصوصيّة"
SRC = "network.json"

PLATFORM_NAMES = {"win": "ويندوز", "mac": "ماك", "linux": "لينكس"}
# صاحبُ رابط السياسة باسمه لا بمضيفه: «سياسةُ GitHub» يقرؤها الزائر، و`docs.github.com` لا.
POLICY_NAMES = {
    "docs.github.com": "GitHub",
    "www.cloudflare.com": "Cloudflare",
    "www.eclipse.org": "مؤسّسة Eclipse",
    "docs.npmjs.com": "npm",
    "privacy.microsoft.com": "Microsoft",
}

# الأقسامُ بترتيبها: ما يقع بلا طلبٍ أوّلًا، فهو ما يسأل عنه القارئ.
CLASS_SECTIONS = (
    ("automatic", "ما يتّصل دون أن تطلبه",
     "تقع هذه بإعدادات محراب كما يُشحن، ولكلٍّ منها ما يوقفه."),
    ("after_consent", "ما يتّصل بعد إذنك",
     "يسألك محرابٌ أوّلَ مرّة، ولا يتّصل إن رفضت."),
    ("on_request", "ما يتّصل حين تطلبه",
     "لا تقع إلّا حين تستعمل الميزةَ بنفسك، أو تشغّل ما هو مطفأٌ منها افتراضًا."),
)
# العنوانُ يحمل قيدَه: «مقيس» وحدَها تُقرأ وعدًا عامًّا.
MEASURED = "قيس إيقافُه (والبقيّةُ مطفأة)"
SHORT_MEASURED = "قيس إيقافُه"
NOT_MEASURED = "إيقافُه لم يُقَس آليًّا بعد."


def _host(url):
    return urllib.parse.urlsplit(render_urls(url)).hostname or url


def _platforms(plats):
    if set(plats) == set(PLATFORM_NAMES):
        return "ويندوز وماك ولينكس"
    names = [PLATFORM_NAMES[p] for p in plats]
    return names[0] + " وحدَه" if len(names) == 1 else " و".join(names)


def _off_md(off):
    return network.off_text(off, code=lambda s: "`%s`" % s)


def _connection_md(c):
    lines = ["### " + c["title"], "", c["what"], "",
             "- **متى:** " + c["when"],
             "- **إلى:** %s — %s" % (c["operator"], "، ".join("`%s`" % _host(o) for o in c["origins"]))]
    if c.get("redirects"):
        lines.append("- **ويحوّل إلى:** " + "، ".join("`%s`" % _host(o) for o in c["redirects"]))
    lines.append("- **على:** " + _platforms(c["platforms"]))
    off = c.get("off")
    if off:
        lines.append("- **ما يوقفه:** " + _off_md(off))
    # الحدودُ بعد «ما يوقفه» مباشرة: تقيّد المفتاحَ نفسَه.
    if c.get("gap"):
        lines.append("- **حدودُه:** " + c["gap"])
    if off and c["class"] != "on_request":
        # «بأحد أصوله»: القياسُ رأى أصلًا لا كلَّ أصل (تنزيلُ التحديث لا يقع بلا إصدارٍ أحدث)، وقد يملكه اتّصالٌ آخر.
        if off.get("measured_alone"):
            lines.append("- **%s:** على ويندوز في البناء %s، اتّصل محرابٌ بأحد أصوله وهذا الإعدادُ على ما "
                         "يُشحن به، ولم يتّصل حين أُطفئ معها." % (MEASURED, off.get("measured_alone")))
        else:
            lines.append("- " + NOT_MEASURED)
    lines.append("- **سياسةُ الخصوصيّة:** " + "، ".join(
        "[%s](%s)" % (POLICY_NAMES.get(_host(p), _host(p)), p) for p in c["policies"]))
    return "\n".join(lines)


# تطبيقُ أندرويد ليس في `network.json`: الملفُّ عن الحاسوب، وفحوصُه تقيس ويندوز. فقسمُه مكتوبٌ هنا بما تطلبه سياسةُ Google Play: ما يصل إليه
# التطبيق، وما يُشارَك ومع من، وكيف يُحمى، وكم يبقى، وكيف يُحذف، ومن يُسأل. وما قيس فيه قيس على محاكٍ في 2026-12-29.
ANDROID_HEAD = "تطبيق أندرويد"
ANDROID = [
    "## " + ANDROID_HEAD, "",
    "تطبيقُ «محراب» لأندرويد من المطوِّر نفسِه، «محراب». والمحرّرُ وخادمُه يعملان داخله على هاتفك.",
    "",
    "- **ما يصلنا منه:** لا يرسل التطبيقُ إلينا شيئًا من تلقاء نفسه. لا خادمَ لنا يستقبل ملفّاتِك أو ما تكتبه، ولا حسابَ في محراب، ولا إعلانات، ولا قياسَ استعمال. "
    "وإن شغّلت أمرَ فحص الإصدار الجديد أو فتحت ملاحظات الإصدار قرأ التطبيقُ ملفًّا من موقع محراب، فيرى الموقعُ ومستضيفُه Cloudflare عنوانَ IP. وما قد يصلنا من متجر Google مذكورٌ أدناه.",
    "- **ما يبقى على هاتفك:** مشاريعُك وإعداداتُك وإضافاتُك، ودخولُك إلى GitHub إن سجّلته. ولا يُنسخ شيءٌ منها احتياطيًّا إلى حسابك في Google.",
    "- **كيف يُحمى:** يعزل أندرويد مساحةَ التطبيق عن التطبيقات الأخرى. وما تحفظه الإضافاتُ من أسرار، كدخولك إلى GitHub، معمًّى بمفتاحٍ مشتقٍّ من مفتاحٍ في مخزن "
    "مفاتيح أندرويد. واتّصالاتُ محراب نفسِه المذكورةُ في هذه الصفحة مشفّرةٌ بـHTTPS.",
    "- **ما يصل إليه من هاتفك:** الملفّاتُ التي تختارها أنت من شاشة أندرويد عند الإدخال، والمكانُ الذي تختاره عند التصدير، والحافظةُ حين تلصق أو حين "
    "تطلبها إضافة. ويستأذنك في الإشعارات، ويعمل إن رفضت.",
    "- **ما نعرفه ممّا يتّصل دون أن تطلبه:** قائمةُ الإضافات الخبيثة، وتحديثاتُ الإضافات، ومخطّطاتُ JSON، وحسابُ GitHub إن سجّلت دخولك، "
    "كما هي [أعلاه](#ما-يتّصل-دون-أن-تطلبه). ولا يحدّث التطبيقُ نفسَه، ولا يفحص الإصدارَ الجديدَ من تلقاء نفسه.",
    "- **ما يتّصل حين تطلبه:** معرضُ الإضافات وبقيّةُ ما في [هذا القسم](#ما-يتّصل-حين-تطلبه)، وفحصُ الإصدار الجديد وملاحظاتُ الإصدار إن شغّلت أمرَيهما. وما تأمر به في "
    "الطرفيّة يتّصل بموقعه: npm وpip بسجلَّي حزمهما ما لم تغيّرهما، وGit بالمستودع الذي تعطيه إيّاه.",
    "- **مكوّن Google الذي يعرض التطبيق:** اسمُه WebView، وهو جزءٌ من أندرويد. يحاول حين تكتب في حقلٍ أن يسأل `content-autofill.googleapis.com` عن "
    "حقول الصفحة. يقطع محرابٌ هذه الصلةَ قبل أن يُرسَل السؤال، وترى Google محاولةَ الاتّصال وعنوانَ IP. وأوقفنا إرسالَ قياساته إلى Google.",
    "- **متجر Google Play:** إن ثبّتَ التطبيقَ منه فله [سياستُه](https://policies.google.com/privacy)، وقد يعطينا أعدادَ التثبيت، وتقاريرَ الأعطال ممّن أذن بها في هاتفه.",
    "- **الحذف:** حذفُ التطبيق يحذف كلَّ ما فيه، إلّا إن اخترتَ إبقاءَ بياناته حين يسألك أندرويد. فصدِّر مشاريعَك قبله، وما صدّرتَه يبقى حيث وضعته. "
    "ولا نحتفظ نحن بشيءٍ يُطلب حذفُه.",
    "- **من تسأل:** [صفحةُ البلاغات](%s/issues/new) في المستودع، وهي عامّةٌ يقرؤها غيرُنا." % REPO,
    "",
    "**ما قيس:** على محاكي أندرويد، رُوقبت اتّصالاتُ التطبيق أربعَ دقائق وهو مفتوحٌ بلا عمل: لم يتّصل إلّا بقائمة الإضافات الخبيثة. وعند البحث عن إضافةٍ وتثبيتها "
    "اتّصل بمعرض الإضافات (‏Open VSX). وعند الكتابة في لوحة الأوامر حاول WebView سؤالَ Google، ولم يُرسَل السؤال.",
    "",
    "**ما لم يُقَس:** هاتفٌ حقيقيّ، ودخولُ GitHub، وإيقافُ قياسات WebView، وما يفعله أندرويد نفسُه، وما بعد هذه الدقائق.",
    "",
]


def titles(cls):
    return [c["title"] for c in NETWORK["connections"] if c["class"] == cls]


def privacy_md():
    conns = NETWORK["connections"]
    auto = titles("automatic")
    consent = titles("after_consent")
    out = [
        "## باختصار", "",
        "- محرابٌ لا يرسل قياسَ استعمالٍ ولا تقاريرَ أعطال: بناؤه بلا عناوينها، كما في VSCodium الذي بُني منه، "
        "ولم يرَ القياسُ أدناه اتّصالًا بها. ولا يطلب حسابًا.",
        "- ما نعرفه ممّا يتّصل دون أن تطلب: %s. وما يتّصل بعد إذنك: %s. ولكلٍّ منها ما يوقفه، مفصَّلًا أدناه."
        % ("، و".join(auto), "، و".join(consent)),
        "- " + NETWORK["every_connection"],
        "- الإضافاتُ التي تثبّتها برامجُ لأصحابها: تتّصل بما يشاؤون وتخضع لسياساتهم. هذه الصفحةُ عن محراب نفسِه.",
        "",
    ]
    for cls, head, intro in CLASS_SECTIONS:
        group = [c for c in conns if c["class"] == cls]
        if not group:
            continue
        out += ["## " + head, "", intro, ""]
        for c in group:
            out += [_connection_md(c), ""]
    out += ["## عناوين لا يتّصل بها محراب", "",
            "في إعدادات محراب عناوينُ أخرى لا يتّصل بها من تلقاء نفسه:", ""]
    out += ["- **%s:** %s" % (n["title"], n["why"]) for n in NETWORK["not_connections"]]
    out += ["", *ANDROID]
    out += [
        "## كيف قسنا هذا، وحدوده", "",
        "تُولَّد هذه الصفحةُ من ملفٍّ واحدٍ في المستودع، [network.json](%s/blob/main/network.json)، "
        "تقرؤه كذلك فحوصُ البناء واختبارُ الشبكة الحيّ. إلّا قسمَ [%s](#%s)، فهو مكتوبٌ في "
        "[privacy.py](%s/blob/main/site/sitegen/privacy.py)، وما قيس فيه مذكورٌ عنده. وما يلي عن الحاسوب."
        % (REPO, ANDROID_HEAD, ANDROID_HEAD.replace(" ", "-"), REPO),
        "",
        "- **في كلّ بناءٍ لويندوز x64** يُشغَّل محرابٌ مرّتين، دقائقَ في كلّ مرّة، ويُراقَب كلُّ اتّصالٍ يفتحه فيها "
        "وهو يفتح ملفّاتِ JSON وJavaScript: بإعداداته كما يُشحن فلا يتّصل إلّا بما في هذه الصفحة، ثمّ بكلِّ إعدادٍ في «ما يوقفه» في القسمين الأوّلين مضبوطًا على ما يوقف، "
        "وبلا حساب GitHub ولا جوابٍ عن سؤال الإذن، فلا يتّصل بشيء.",
        "- **وما كُتب عنده «%s»** جُرِّب يدويًّا على ويندوز: أُطفئت المفاتيحُ كلُّها إلّا هو، فاتّصل محرابٌ "
        "بأحد أصوله ولم يتّصل بغيره." % MEASURED,
        "",
        "### ما لم يُقَس", "",
        "- إطفاءُ مفتاحٍ واحدٍ والبقيّةُ تعمل: ما قيس هو كلُّ مفتاحٍ عنده «%s» وحدَه يعمل والبقيّةُ مطفأة، لا هو وحدَه مطفأ."
        % SHORT_MEASURED,
        "- ما يقع بعد دقائق التشغيل الأولى (الفحصُ كلَّ ساعةٍ أو كلَّ اثنتي عشرةَ ساعة)، وما يحتاج فعلًا لا يفعله "
        "القياس (تسجيلُ الدخول، وتثبيتُ إضافة): موعدُه وما يُرسَل فيه موصوفان من الشيفرة.",
        "- حين يشترك اتّصالان في موقعٍ واحد يثبت القياسُ أنّ المفتاحَ يتحكّم في الاتّصال بذلك الموقع، لا أيُّ ميزةٍ طلبته.",
        "- القياسُ يرى اتّصالاتِ TCP، لا استعلاماتِ DNS ولا UDP، وقد يفوته اتّصالٌ يبدأ وينتهي بين فحصين.",
        "- ماك ولينكس: الشيفرةُ نفسُها، والقياسُ على ويندوز وحدَه. ونسخةُ المتصفّح لم تُقَس.",
        "- ما يُرسَل في الاتّصال: القياسُ يرى إلى أيّ موقعٍ اتّصل محرابٌ، لا محتوى الطلب؛ وما يُرسَل "
        "موصوفٌ أعلاه من شيفرة كلِّ ميزة.",
        "- ما في شيفرة VS Code التي بُني عليها محرابٌ من طرقٍ لم نعرفها: هذه القائمةُ ما نعرفه ونقيسه، "
        "لا ضمانٌ أنّها كلُّ شيء. وجدتَ اتّصالًا غائبًا عنها؟ [أبلغنا](%s/issues/new)." % REPO,
        "",
        "## موقع محراب", "",
        "- يستضيفه Cloudflare، فيرى عنوانَ IP كلِّ من يطلب منه صفحة "
        "([سياسةُ Cloudflare](https://www.cloudflare.com/privacypolicy/)). ويطلب Cloudflare من متصفّحك أن "
        "يبلّغه هو (`a.nel.cloudflare.com`) إن تعذّر تحميلُ صفحة: عنوانَها ونوعَ الخطأ، ويصله معه عنوانُ IP جهازك "
        "(‏Network Error Logging)؛ ولا يُبلَّغ عن الطلبات الناجحة.",
        "- لا يحفظ الموقعُ على جهازك إلّا اختيارَين في متصفّحك: السمةَ (فاتحة أو داكنة)، ونظامَك في صفحة الاختصارات. "
        "ولا يحمّل خطوطًا ولا سكربتاتٍ من موقعٍ آخر.",
        "- التنزيلُ من إصدارات محراب على GitHub "
        "([سياسةُ GitHub](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement)).",
        "",
        "## إن تغيّر هذا", "",
        "تتغيّر هذه الصفحةُ مع الملفّ الذي تُولَّد منه، وسجلُّ تغييراته في "
        "[المستودع](%s/commits/main/network.json). ولقسم تطبيق أندرويد [سجلُّه](%s/commits/main/site/sitegen/privacy.py)." % (REPO, REPO),
    ]
    return "\n".join(out) + "\n"


# [PRIV-04] فقرةٌ إنجليزيّةٌ تحت العنوان لمن لا يقرأ العربيّة، ومنهم مراجعُ SignPath: ما في الصفحة، ومن أين
# تُولَّد. وتقول «ما نعرفه» و«ما لم نقِس» كما يقولهما المتن، فلا تَعِد بأكثرَ منه. والفقرةُ كلُّها لاتينيّةُ
# الاتّجاه: جملٌ كاملةٌ تُقرأ من اليسار، لا عبارةٌ قصيرةٌ معزولةٌ في سطرٍ عربيّ.
EN_LINE = (
    "Privacy policy. This page lists the connections we know of that the Mihrab apps for desktop and Android make to the internet: "
    "when, to whom, what each reveals and how to stop it, with what we measured and what we did not; "
    "and what the Mihrab website sees of its visitors. "
    'The desktop part is generated from <a href="%s/blob/main/network.json"><code>network.json</code></a>, the same '
    "file our build checks and our live network test read. The details below are in Arabic."
)


# ولمراجع Google Play ولمن جاء من المتجر: جوابُ التطبيق في رأس الصفحة، لا بعد اثني عشر اتّصالًا للحاسوب.
EN_ANDROID = (
    'Mihrab for Android (<a href="#%s">section in Arabic</a>): the app sends us nothing on its own; if you check for a new version or open the release notes, it reads a file from our website, which sees your IP address. Your projects, settings and sign-in secrets '
    "stay in the app's private storage on your phone and are not backed up to Google. The app connects to the services listed "
    "on this page, and each of them sees your IP address. Android's WebView also tries to reach a Google autofill server; the app cuts "
    "that connection before the request is sent, but Google sees your IP address. Google Play may give us install counts, and crash "
    "reports from users who agreed to share them. Uninstalling the app deletes its data unless you choose to keep it. "
    'Questions: <a href="%s/issues/new">our public issue tracker</a>.'
)


def build_privacy():
    base = ".."
    body_html, headings = render_md(render_urls(privacy_md()), SRC, base=base)
    android = next((h[1] for h in headings if ANDROID_HEAD in h), "")
    article = (
        '<main class="content">'
        '<h1>%s</h1>' % html.escape(TITLE)
        + '<p class="sub">ما يتّصل به محرابٌ بالإنترنت على الحاسوب وأندرويد، ومتى، وإلى من، وكيف توقفه؛ وما يراه موقعُ محراب ممّن يزوره.</p>'
        + '<p class="sub"><a href="#%s">%s</a> له قسمٌ وحدَه: ما يبقى على هاتفك، وما يتّصل به، وكيف تحذفه.</p>' % (android, ANDROID_HEAD)
        + '<p class="sub" lang="en" dir="ltr">%s</p>' % (EN_LINE % html.escape(REPO, quote=True))
        + '<p class="sub" lang="en" dir="ltr">%s</p>' % (EN_ANDROID % (android, html.escape(REPO, quote=True)))
        + toc_phone_html(headings)
        + body_html
        + '</main>'
    )
    layout = ('<div class="layout"><nav class="site-nav" id="site-nav" aria-label="التنقّل">%s</nav>%s%s</div>'
              % (nav_html(None, base), article, toc_html([h for h in headings if h[0] == 2])))
    return page_shell(
        TITLE, layout, base,
        "خصوصيّةُ محراب: الاتّصالاتُ التي يجريها المحرّرُ من تلقاء نفسه، وإلى من، وكيف توقفها، وما قيس منها.",
        canon_path=SLUG + "/", with_nav=True)
