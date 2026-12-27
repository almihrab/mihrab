# -*- coding: utf-8 -*-
"""قوالبُ الصفحة المشتركة: الترويسة، والتنقّل، والفهرس، والتذييل، والغلاف."""
import html
import json

from .data import APP, DEV_NAV, NAV, ORIGIN, REPO, SITE, UPSTREAM_DOCS
from .text import plain

# ═════════════════════ القوالب ═════════════════════
MARK_SVG = (
    '<svg class="%s" viewBox="0 0 100 128" fill="none" stroke-linecap="round" aria-hidden="true">'
    '<path d="M22 116V58A56 56 0 0 1 50 8 56 56 0 0 1 78 58V116" stroke="var(--accent)" stroke-width="8"/>'
    '<path d="M35 116V74A28 28 0 0 1 50 50 28 28 0 0 1 65 74V116" stroke="var(--accent)" '
    'stroke-width="5" opacity=".5"/><path d="M50 85V109" stroke="var(--gold)" stroke-width="7"/></svg>'
)

# شمسٌ وقمر، وCSS يُظهر أحدَهما بحسب السمة.
THEME_ICONS = (
    '<svg class="sun" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" aria-hidden="true"><circle cx="12" cy="12" r="4.2"/>'
    '<path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M18.4 5.6 17 7M7 17l-1.4 1.4"/></svg>'
    '<svg class="moon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linejoin="round" aria-hidden="true">'
    '<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/></svg>'
)


# الدليلان: لكلٍّ اسمٌ واحدٌ يُقال به في كلّ موضع (الترويسةُ والدرجُ والبابُ والتذييل)،
# ومسارُه من الجذر، وفهرسُ بحثه ونصُّ حقله، وتنقّلُه. اسمٌ ثانٍ لدليلٍ واحد يترك الزائرَ يربط
# بين «دليل المستخدم» على البطاقة و«التوثيق» في العنوان بنفسه. و«المساهم» لا «المطوّر»: كلُّ من
# يستعمل محرّرَ أكوادٍ مطوّر، فـ«للمطوّرين» تُقرأ صفحةَ واجهاتٍ برمجيّة لا دليلَ بناء المحرّر.
# ‏`data-index` و`data-other` على `<body>` يقرؤهما `docs.js`.
GUIDES = {
    "user": {"name": "التوثيق", "href": "docs/", "index": "search-index.json",
             "placeholder": "ابحث في التوثيق…", "nav": NAV, "prefix": ""},
    "dev": {"name": "دليل المساهم", "href": "dev/", "index": "dev/search-index.json",
            "placeholder": "ابحث في دليل المساهم…", "nav": DEV_NAV, "prefix": "dev/"},
}
OTHER_GUIDE = {"user": "dev", "dev": "user"}


def nav_html(active, base, guide="user", inside=True):
    """درجُ الدليل `guide`: سطرُ التبديل بين الدليلين، ثمّ «جرّب»، ثمّ أقسامُه.

    ‏`inside=False` للصفحة الأولى والتنزيل: ليستا في دليل، فلا يُعلَّم أيُّ الدليلين حاليًّا.
    """
    # ── ومحرابُ المتصفّح **أوّلَ عنصرٍ في الدرج** ──
    # رابطُ الترويسة إليه يُخفى تحت ‎560px‎ (‏انظر التعليلَ المقيسَ في
    # `mihrab-home.css`: الترويسةُ تفيض ‎143‎ بكسلًا على ‎320px‎ ولا يسع فيه
    # ما يكفي إلّا هذا الرابط). والدرجُ هو المكانُ الذي يفتحه زائرُ الجوّال
    # **حتمًا** لأنّه تنقّلُه الوحيد في صفحات التوثيق — فهو التعويضُ الطبيعيّ.
    # وبدونه نكون أخفينا عن زائر الجوّال الشيءَ الوحيدَ في هذا الموقع الذي
    # يعمل على جهازه.
    #
    # وهو ظاهرٌ على المكتب كذلك ولا ضررَ: الدرجُ قائمةُ تنقّلٍ، ومحرابُ
    # المتصفّح وجهةٌ من وجهاته. و`rel="noopener"` لأنّه أصلٌ آخرُ فعلًا.
    # والسهمُ للعين لا للأذن: قارئُ الشاشة كان ينطق «محرابُ المتصفّح سهمٌ إلى أعلى
    # اليمين» — فيُخفى عنه، ويُقال له بنصٍّ مخفيٍّ ما يعنيه السهم: موقعٌ آخر.
    # ولا «نافذةٌ جديدة»: الرابطُ بلا `target`، يفتح في التبويب نفسِه.
    #
    # ── وسطرُ التبديل بين الدليلين **أوّلًا** ──
    # تحت ‎900px‎ يُخفى رابطا الدليلين من الترويسة، والدرجُ تنقّلُ الجوّال الوحيد: بلا هذا
    # السطر لا طريقَ من صفحةٍ في دليلٍ إلى الدليل الآخر ولا إلى صفحته الأولى. وفوق ‎900px‎
    # يُخفى (‏`.guide-switch` في `mihrab-docs.css`): الترويسةُ تحمل الرابطين نفسيهما.
    def _sw(key):
        cur = ' aria-current="true"' if inside and key == guide else ""
        return '<a href="%s/%s"%s>%s</a>' % (base, GUIDES[key]["href"], cur,
                                            html.escape(GUIDES[key]["name"]))
    parts = ['<p class="guide-switch">%s<span aria-hidden="true"> · </span>%s</p>'
             % (_sw("user"), _sw("dev"))]
    parts += ['<h2>%s</h2><ul><li><a class="nav-app" href="%s" rel="noopener">'
             '%s <span aria-hidden="true">↗</span>'
             '<span class="sr-only">(موقعٌ آخر)</span></a></li></ul>'
             % (html.escape("جرّب"), html.escape(APP),
                html.escape("محرابُ المتصفّح"))]
    nav, prefix = GUIDES[guide]["nav"], GUIDES[guide]["prefix"]
    for section, items in nav:
        parts.append("<h2>%s</h2><ul>" % html.escape(section))
        for slug, title in items:
            cur = ' aria-current="page"' if slug == active else ""
            parts.append('<li><a href="%s/%s%s/"%s>%s</a></li>'
                         % (base, prefix, slug, cur, html.escape(title)))
        parts.append("</ul>")
    return "".join(parts)


def toc_html(headings):
    if len(headings) < 2:
        return ""
    items = "".join(
        '<li class="lvl-%d"><a href="#%s">%s</a></li>' % (lvl, hid, html.escape(plain(txt)))
        for lvl, hid, txt in headings)
    return ('<nav class="site-toc" aria-label="في هذه الصفحة">'
            '<div class="toc-title">في هذه الصفحة</div><ul>%s</ul></nav>' % items)


def toc_phone_html(headings):
    """فهرسُ الصفحة حيث لا عمودَ له (‏‎1200px‎ فأقلّ): مطويٌّ تحت العنوان، ويعمل بلا سكربت."""
    if len(headings) < 2:
        return ""
    return ('<details class="toc-m"><summary>في هذه الصفحة</summary><ul>%s</ul></details>'
            % "".join('<li><a href="#%s">%s</a></li>' % (hid, html.escape(plain(txt)))
                      for lvl, hid, txt in headings if lvl == 2))


def pager_html(slug, base, guide):
    """السابقُ والتالي بترتيب تنقّل الدليل، عبر أقسامه."""
    items = [it for _s, its in GUIDES[guide]["nav"] for it in its]
    at = [s for s, _t in items].index(slug)
    def side(i, rel, label):
        if not 0 <= i < len(items):
            return ""
        return ('<a rel="%s" href="%s/%s%s/"><span>%s</span>%s</a>'
                % (rel, base, GUIDES[guide]["prefix"], items[i][0], label, html.escape(items[i][1])))
    return ('<nav class="pager" aria-label="بين صفحات الدليل">%s%s</nav>'
            % (side(at - 1, "prev", "السابق"), side(at + 1, "next", "التالي")))


def src_note_html(meta):
    """تذييلُ النسبة — شرطُ رخصة CC BY، ودليلُ صدقٍ في آنٍ واحد.

    ولا ذكرَ لعلامةِ مايكروسوفت كتسميةٍ للمنتج: الترخيصُ يُجيز النصَّ لا العلامة.
    """
    if not meta.get("source_path"):
        return ""
    url = UPSTREAM_DOCS + meta["source_path"]
    bits = ['تُرجم عن <a href="%s" rel="nofollow">صفحة المنبع</a>' % html.escape(url)]
    if meta.get("translated_at"):
        bits.append('حُدّث %s' % html.escape(meta["translated_at"]))
    bits.append('بترخيص <a href="https://creativecommons.org/licenses/by/3.0/us/" '
                'rel="license nofollow">CC BY 3.0 US</a>')
    return ('<div class="src-note">%s<br>محراب مشروعٌ مستقلٌّ لا صلةَ له بمايكروسوفت.</div>'
            % ' <span class="dot">·</span> '.join(bits))


def drift_banner_html(meta):
    """الانجرافُ الكبيرُ وحده يعترض القارئ فوق المقال. وما دونه يبقى في التذييل."""
    if meta.get("drift") != "major":
        return ""
    return ('<div class="drift-banner"><b>تنبيه</b>'
            '<span>هذه الترجمة أقدمُ من الأصل الإنجليزيّ. '
            'راجِع <a href="%s">صفحة المنبع</a> للتفاصيل المستجدّة.</span></div>'
            % html.escape(UPSTREAM_DOCS + meta.get("source_path", "")))


FOOTER_LINKS = [
    ("المنتج", [
        ("{base}/", "الصفحة الأولى"),
        ("{base}/download/", "نزِّل محراب"),
        # وهو أصلٌ آخرُ فعلًا لا مسارٌ في هذا الموقع، فعنوانُه مطلقٌ عمدًا —
        # ويستثنيه حارسُ الروابط المطلقة في `check_site.py` بالاسم لهذا السبب.
        (APP, "محرابُ المتصفّح"),
        ("{base}/docs/", "التوثيق"),
        ("{base}/keyboard/", "بطاقةُ الاختصارات"),
    ]),
    ("ابدأ", [
        ("{base}/start/", "البدء في دقيقة"),
        ("{base}/interface/", "جولة في الواجهة"),
        ("{base}/settings/", "الإعدادات"),
        ("{base}/extensions/", "الامتدادات"),
    ]),
    ("المشروع", [
        (REPO, "المستودع على GitHub"),
        (REPO + "/issues/new", "أبلِغ عن عطب"),
        ("{base}/dev/", GUIDES["dev"]["name"]),
        (REPO + "/blob/main/LICENSE", "الرخصة"),
        # ‏[SIGN-05] في التذييل لا في صفحةٍ واحدة: شرطُ SignPath رابطٌ من الصفحة الرئيسيّة
        # بعبارة «Code signing policy» بنصّها، والتذييلُ يحملها إليها وإلى التنزيل وكلِّ صفحة.
        # والعنصرُ الثالث اسمٌ لاتينيّ يُكتب بجانب العربيّ في وسمٍ يحدّد لغتَه واتّجاهَه.
        ("{base}/code-signing-policy/", "سياسة توقيع الشيفرة", "Code signing policy"),
        # ‏[PRIV-PAGE] بجانبها: سياسةُ التوقيع تحيل إليها، وشرطُ SignPath سياسةُ خصوصيّةٍ يصلها القارئ.
        ("{base}/privacy/", "الخصوصيّة"),
    ]),
]


def header_html(base, active, with_search, with_nav=False, guide="user"):
    """ترويسةٌ واحدة لكلّ الصفحات.

    البحثُ يظهر في صفحات التوثيق وحدها: حقلُ بحثٍ في صفحةٍ لا فهرسَ لها يَعِد
    بما لا يفي، وحقلٌ فارغٌ في الصفحة الأولى يزاحم الزرَّ الوحيد الذي أتى له الزائر.
    """
    # ‏`id` باقٍ على حقل الترويسة وحدَه: اختصارُ `/` يقصده بالاسم، وهو واحدٌ
    # في كلّ صفحة. وصندوقُ `/docs/` الأوسطُ بلا `id` — انظر التعليل هناك.
    # ‏`aria-expanded` و`role="status"`: قارئُ الشاشة كان لا يُخبَر أنّ نتائجَ
    # ظهرت البتّة — يكتب المستخدمُ ولا شيءَ يُعلَن، فيبدو الحقلُ معطوبًا كما بدا
    # للمبصر حين كان الصندوقُ الأوسطُ ميّتًا. و`status` لا `alert`: إعلانٌ مهذّبٌ
    # ينتظر صمتَ القارئ ولا يقطع ما يقرؤه بعد كلّ ضغطةِ مفتاح.
    # ── ⛔ ولا `aria-live` على **قائمة** النتائج ──
    # كانت `role="status" aria-live="polite"` على الحاوية التي يُعاد بناءُ
    # محتواها كلِّه عند كلّ ضغطةِ مفتاح. فكتابةُ «طرفيّة» — سبعةُ محارف — تُنتج
    # سبعَ إعلاناتٍ متتالية، كلٌّ منها **اثنتا عشرة نتيجةً بعناوينها وأقسامها**:
    # نحو مئةِ سطرٍ منطوقٍ لكلمةٍ واحدة. و`polite` لا تُنقذ — هي تؤجّل ولا
    # تُلغي، فالطابورُ يتراكم ويُنطَق بعد فراغ اليد. وقارئُ الشاشة الذي أُضيف
    # الإعلانُ لأجله يصير أسوأَ حالًا ممّن لا إعلانَ عنده.
    #
    # فالمنطوقُ سطرٌ واحدٌ قصيرٌ يصف العدد، والقائمةُ نفسُها صامتةٌ يبلغها
    # المستخدمُ بـTab كأيّ روابط. و`aria-expanded` باقٍ يصف الحالة.
    # ── ⚠️ والإخفاءُ بلا جافاسكربت يشمل **كلّ** صندوق، لا الأوسطَ وحدَه ──
    # كانت `<noscript>` تُخفي `.home-search` في `/docs/` فقط، وحقلُ الترويسة
    # — وهو في **أربعَ عشرةَ صفحةَ توثيقٍ كلِّها** — يبقى ظاهرًا وهو جافاسكربت
    # خالصٌ لا يجلب فهرسًا ولا يردّ حرفًا. فمن عطّل السكربتات نجا من الحقل في
    # الصفحة الواحدة التي تحته فيها فهرسٌ كامل، ووقع فيه في الثلاثَ عشرةَ
    # التي لا بديلَ فيها إلّا الدرجُ الجانبيّ. وهو العلاجُ عينُه يُطبَّق نصفَ
    # تطبيق. و`.site-links` تُدفَع إلى الحافّة بدلَ الحقل الذاهب كي لا تلتصقَ
    # بالعلامة.
    # وزرّا «القائمة» والسمة مثلُه: لا يفعلان شيئًا بلا سكربت، فيُخفَيان في كلّ صفحة.
    noscript_hide = ('<noscript><style>.search-box,.search-key,.nav-toggle,.theme-toggle{display:none}'
                     '.site-header .site-links{margin-inline-start:auto}'
                     '</style></noscript>')

    # ── و«/» يُعلَن على كلّ حقلٍ قد يستقبله: مفتاحٌ مرسومٌ على حافّة الحقل للعين، و`aria-keyshortcuts` للأذن ──
    # والمفتاحُ `aria-hidden` (الإعلانُ للأذن هو `aria-keyshortcuts`)، ولا يُكتب في التلميح: «/» في آخر نصٍّ
    # عربيٍّ تُقرأ شرطةً لا مفتاحًا. و`.search-key` في `mihrab-docs.css` يخفيه حين يُكتب في الحقل أو
    # يُركَّز وعلى جهاز لمس؛ و`docs.js` يرفعه حيث لا يصدق: عن هذا الحقل في صفحة الاختصارات وعلى اللمس.
    # ── وتلميحٌ قصيرٌ للضيّق (‏`data-placeholder-short`، يضعه `docs.js` حين لا يتّسع الحقلُ للكامل) ──
    # الحقلُ بين ‎561‎ و‎720‎ يضيق عن التلميح الكامل فيُقصّ وسطَ كلمة («ابحث في التو»، و«ابحث في دليل
    # المساهم» أطول): قِيس عرضُه ‎95px‎ عند ‎561‎ في صفحة توثيق، والتلميحُ ‎~99px‎ والدليلُ أطولُ منه.
    # والحقلُ نفسُه مخفيٌّ بلا جافاسكربت (‏`noscript_hide`)، فلا يفوت أحدًا أن يضعه السكربت.
    mid = ('<div class="header-search search-box">'
           '<input type="search" id="site-search" class="search-input" '
           'placeholder="%s" data-placeholder-short="ابحث…" aria-label="بحث" aria-keyshortcuts="/" '
           'role="combobox" aria-expanded="false" aria-autocomplete="list" '
           'aria-controls="site-search-results">'
           '<kbd class="search-key" aria-hidden="true">/</kbd>'
           '<div class="search-results" id="site-search-results" hidden></div>'
           '<div class="sr-only search-status" role="status" aria-live="polite">'
           '</div></div>' % html.escape(GUIDES[guide]["placeholder"])
           if with_search else '<div class="header-spacer"></div>')
    mid = noscript_hide + mid

    def link(href, text, cls="", key=None):
        cur = ' aria-current="true"' if key and key == active else ""
        c = ' class="%s"' % cls if cls else ""
        return '<a href="%s"%s%s>%s</a>' % (href, c, cur, html.escape(text))

    # ── ورابطُ المحرِّر **ثابتٌ في الترويسة** ──
    # كان محرابُ المتصفّح — المنتَجُ الذي يعمل اليومَ في كلّ جهازٍ بلا تثبيتٍ ولا
    # انتظار — غيرَ مذكورٍ في الترويسة ولا في التذييل ولا في زرّي الشاشة الأولى.
    # جسرُه الوحيدُ بطاقةٌ **تحت الطيّة**، بعد لقطةِ شاشةٍ بعرض الصفحة. فزائرُ
    # الجوّال — وهو من لا يعنيه التنزيلُ أصلًا — يرى صفحةَ تنزيلٍ لا تخصّه ويغادر،
    # والمحرِّرُ على بعد تمريرةٍ واحدةٍ منه.
    #
    # ‏`rel="noopener"` لأنّه أصلٌ آخرُ فعلًا: عزلُ الأصل هو علّةُ الفصل كلِّه،
    # فلا يُمنَح المفتوحُ مرجعًا إلى نافذتنا.
    # ‏«ساهِم» بابُ الجمهور الثاني، فعلُ أمرٍ كـ«نزِّل». ويُخفى مع «التوثيق» تحت ‎900px‎ (الصنفُ
    # نفسُه): الشريطُ لا يسعهما على الجوّال، فالبديلُ سطرُ التبديل في الدرج ورابطٌ تحت أزرار الصفحة الأولى.
    links = ('<nav class="site-links" aria-label="أقسام الموقع">%s%s%s%s</nav>' % (
        link(base + "/docs/", "التوثيق", "docs-link", "docs"),
        link(base + "/dev/", "ساهِم", "docs-link", "dev"),
        '<a class="app-link" href="%s" rel="noopener">جرّبه في المتصفّح</a>'
        % html.escape(APP),
        link(base + "/download/", "نزِّل", "cta", "download"),
    ))

    # ── زرُّ «القائمة» **حيث يوجد درجٌ يفتحه** ──
    # كان يُطبَع في كلّ صفحة، و`#nav-toggle{display:inline-block}` تحت 900px غيرُ
    # مشروطةٍ بوجود `.site-nav`. فعلى الجوّال تحمل الصفحةُ الأولى و`/docs/`
    # و`/download/` و`404` زرًّا ظاهرًا **لا يفعل شيئًا** (‏docs.js يشترط
    # `navBtn && nav`، وnav معدوم) — وفي الوقت نفسِه يُخفى رابطُ «التوثيق» من
    # الترويسة تحت 900px. فالزائرُ على الهاتف يفقد التوثيقَ من الشريط، يرى زرَّ
    # قائمةٍ، يضغطه… ولا شيء. وزرٌّ ميّتٌ أسوأُ من غيابه: الغيابُ يدفعه للتمرير،
    # والموتُ يقنعه أنّ الموقعَ معطوب. و`aria-controls` كان يشير إلى `site-nav`
    # غيرِ الموجود أصلًا، فقارئُ الشاشة يَعِد بهدفٍ لا وجودَ له.
    # ومنذ [DSN-01] للأولى والتنزيل والفهرسين درجٌ (‏`drawer` في `page_shell`)، فلا يغيب الزرُّ إلّا عن ‎404‎.
    nav_btn = ('<button class="icon-btn nav-toggle" id="nav-toggle" type="button" '
               'aria-expanded="false" aria-controls="site-nav">القائمة</button>'
               if with_nav else "")

    return ('<header class="site-header">'
            '<a class="brand" href="%s/">%s<span>محراب</span></a>'
            '%s%s'
            '<button class="icon-btn theme-toggle" id="theme-toggle" type="button" aria-label="بدّل السمة">%s</button>'
            '%s'
            '</header>' % (base, MARK_SVG % "mark", mid, links, THEME_ICONS, nav_btn))


# وعمودُ «ابدأ» في صفحات دليل المساهم يبدأ دليلَه هو: روابطُ «البدء في دقيقة» و«الإعدادات» هناك
# تُخرج قارئَه إلى دليلٍ لم يأتِ له.
DEV_FOOTER_START = ("ابدأ", [
    ("{base}/dev/start/", "من أين تبدأ"),
    ("{base}/dev/layout/", "خريطة المستودع"),
])


def footer_html(base, guide="user"):
    cols = []
    cols_src = [DEV_FOOTER_START if guide == "dev" and h == "ابدأ" else (h, i) for h, i in FOOTER_LINKS]
    for heading, items in cols_src:
        lis = "".join('<li><a href="%s">%s%s</a></li>'
                      % (it[0].format(base=base), html.escape(it[1]),
                         ' <span lang="en" dir="ltr">(%s)</span>' % html.escape(it[2]) if len(it) > 2 else "")
                      for it in items)
        cols.append("<div><h4>%s</h4><ul>%s</ul></div>" % (html.escape(heading), lis))
    return (
        '<footer class="site-footer"><div class="footer-in">'
        '<div class="footer-brand">'
        '<a class="brand" href="%s/">%s<span>محراب</span></a>'
        '<p>محرّرُ أكوادٍ عربيُّ الواجهة والاتّجاه، مبنيٌّ على VSCodium. '
        'مجّانيٌّ ومفتوحُ المصدر.</p></div>'
        '%s</div>'
        # النِسبةُ والتبرّؤ في كلّ صفحة لا في صفحات التوثيق وحدها: زائرُ الصفحة
        # الأولى هو من قد يظنّ محرابًا منتجَ مايكروسوفت، لا قارئُ صفحةِ الاختصارات.
        '<div class="footer-legal">محراب مشروعٌ مستقلٌّ لا صلةَ له بمايكروسوفت ولا '
        'برعايتها. مبنيٌّ على <a href="https://vscodium.com/">VSCodium</a>، '
        'والتوثيقُ مترجَمٌ عن <a href="https://github.com/microsoft/vscode-docs">vscode-docs</a> '
        'بترخيص CC BY 3.0 US.</div></footer>'
        % (base, MARK_SVG % "mark", "".join(cols)))


def page_shell(title, body, base, description="", active=None, canon_path="",
               with_search=True, extra_js=(), with_nav=False, icon=None, guide="user", drawer=None):
    """قالبُ الصفحة.

    ‏`drawer`: درجُ تنقّلٍ للجوّال في صفحةٍ بلا عمود تنقّل. قيمتُه `inside` في `nav_html`،
    و`None` بلا درج.

    والورقتان (‏`mihrab-docs.css` و`mihrab-home.css`) تُحمَّلان في كلّ صفحة، وفُصلتا
    عمدًا: التوثيقُ يُقرأ والصفحةُ الأولى تُقنِع، ودمجُهما يجعل كلَّ تعديلٍ تسويقيّ
    يخاطر بتخطيط صفحات التوثيق كلِّها.
    """
    if drawer is not None:
        with_nav = True
        body = ('<div class="drawer"><nav class="site-nav" id="site-nav" aria-label="التنقّل">%s</nav></div>%s'
                % (nav_html(None, base, guide, inside=drawer), body))
    css = ['<link rel="stylesheet" href="%s/assets/fonts.css">' % base,
           '<link rel="stylesheet" href="%s/assets/mihrab-docs.css">' % base,
           '<link rel="stylesheet" href="%s/assets/mihrab-home.css">' % base]
    scripts = ['<script src="%s/assets/docs.js" defer></script>' % base]
    scripts += ['<script src="%s/assets/%s" defer></script>' % (base, j) for j in extra_js]

    full_title = title if title.startswith("محراب") else "%s — محراب" % title
    return """<!doctype html>
<html lang="ar" dir="rtl">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title}</title>
<meta name="description" content="{desc}">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="website">
<meta property="og:locale" content="ar_AR">
<meta name="theme-color" content="#F3F7F5" media="(prefers-color-scheme: light)">
<meta name="theme-color" content="#0F1F23" media="(prefers-color-scheme: dark)">
<link rel="icon" href="{icon}" type="image/svg+xml">
<link rel="canonical" href="{canon}">
{css}
<body data-base="{base}" data-index="{index}" data-other="{other}" data-other-name="{other_name}">
{header}
<div class="nav-scrim" hidden></div>
{body}
{footer}
{scripts}
</html>
""".format(title=html.escape(full_title), desc=html.escape(description), base=base,
           icon=html.escape(icon or base + "/assets/icon.svg"),
           canon=html.escape(ORIGIN + "/" + canon_path),
           css="\n".join(css),
           index=html.escape(GUIDES[guide]["index"]),
           other=html.escape(GUIDES[OTHER_GUIDE[guide]]["href"]),
           other_name=html.escape(GUIDES[OTHER_GUIDE[guide]]["name"]),
           header=header_html(base, active, with_search, with_nav, guide),
           body=body, footer=footer_html(base, guide), scripts="\n".join(scripts))


# ── جزيرةُ بيانات: لواجهة المنتج (`pages`) ──

def data_island(el_id, obj):
    """بياناتٌ لـsite.js داخل الصفحة لا في طلبٍ ثانٍ.

    `</` تُهرَّب: سلسلةٌ في JSON تحوي `</script>` تُنهي الوسمَ مبكّرًا وتفتح ثغرةَ
    حقنٍ — وهو عطبٌ لا يظهر إلّا حين يكتب أحدُهم وسمًا في نصٍّ تسويقيّ بعد سنة.
    """
    payload = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return ('<script type="application/json" id="%s">%s</script>'
            % (el_id, payload.replace("</", "<\\/")))
