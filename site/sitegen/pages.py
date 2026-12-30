# -*- coding: utf-8 -*-
"""الصفحاتُ المولَّدة بلا ملفّ محتوى: الأولى، والتنزيل، والاختصارات، و404."""
import html
import json
import os
import urllib.parse

from .data import APP, ASSETS, DATA, NETWORK, ORIGIN, RELEASES, REPO, SITE
from .privacy import titles as privacy_titles
from .templates import GUIDES, MARK_SVG, data_island, page_shell
from .text import _chord_inner, inline, webp_size


# ═════════════════════════════════════════════════════════════════════════
#  واجهةُ المنتج — الصفحةُ الأولى وصفحةُ التنزيل
# ═════════════════════════════════════════════════════════════════════════

def _shot(s):
    """لقطةٌ بالسمتين، والمعروضةُ منهما ما يوافق سمةَ الصفحة (‏`.only-d` و`.only-l`). و`lazy` تمنع تنزيلَ الأخرى."""
    out = []
    for theme, cls in (("dark", "only-d"), ("light", "only-l")):
        name = "%s-%s.webp" % (s["img"], theme)
        size = webp_size(os.path.join(ASSETS, "shots", name))
        if not size:
            raise SystemExit("❌ ‏site/assets/shots/%s ليست WebP نعرف ترويستَها (‏VP8 أو VP8X)" % name)
        w, h = size
        out.append('<img class="%s" src="./assets/shots/%s" width="%d" height="%d" loading="lazy" alt="%s">'
                   % (cls, name, s["shown"], round(h * s["shown"] / w), html.escape(s["alt"])))
    return "".join(out)


# ملفّا نافذة المحرّر بتلوينهما: ‏`b` عنوانٌ أو كلمةُ لغة، و`q` سلسلة، و`c` تعليق، و`n` رقم.
_WIN_MD = (
    '<b># خطّة المشروع</b>', '',
    'هذا المشروع يحسب الزكاة في ملف <span class="q">`zakat.py`</span>، ثم يطبع النتيجة.', '',
    '- [x] كتابة الدالّة <span class="q">`calculate_zakat`</span>',
    '- [ ] إضافة اختبارات؛ انظر README.md!', '',
    'Python لغة سهلة، ونستعمل منها الإصدار 3.12.')
_WIN_PY = (
    '<span class="c"># حساب الزكاة لمبلغ من المال</span>',
    'NISAB_GRAMS = <span class="n">85</span>  <span class="c"># نصاب الذهب بالغرام</span>', '',
    '<b>def</b> calculate_zakat(amount, gold_price):',
    '    <span class="q">"""تعيد مقدار الزكاة الواجب في المال"""</span>',
    '    <b>if</b> amount &lt; NISAB_GRAMS * gold_price:',
    '        <b>return</b> <span class="n">0</span>',
    '    <b>return</b> amount * <span class="n">0.025</span>')


def _window():
    """نافذةُ المحرّر التي ينقلب اتّجاهُها [DSN-06]: محراب، والملفُّ نفسُه في محرّرٍ إنجليزيّ الاتّجاه.

    نصٌّ لا صورة: العطبُ الذي تُريه خوارزميّةُ الاتّجاه في متصفّح الزائر نفسِه، على سطرٍ واحدٍ بسمتَي `dir`.
    والمخبوزُ هو محراب بنصّه، فمن عطّل السكربتَ يقرأ نافذةً صحيحة؛ و`noscript` يُخفي الزرّين واسمَي الملفّين
    زرّين ويضع مكانَ هذين نصًّا. و`autocomplete="off"` لأنّ المتصفّحَ يعيد اختيارَ الزرّ بعد الرجوع إلى الصفحة
    ولا يُخبر home.js، فيضيء «محراب» فوق النافذة المكسورة. والجملُ كلُّها في سمات `.say`، فلا نصَّ في home.js.
    """
    say = SITE["window"]
    attrs = "".join(' data-%s-%s="%s"' % (f, d, html.escape(say[f][d])) for f in ("md", "py") for d in ("rtl", "ltr"))

    def code(name, lines, more):
        rows = "".join('<div%s><i aria-hidden="true">%d</i><span>%s</span></div>'
                       % (' class="hit"' if name == "md" and n == 3 else ' class="late"' if name == "md" and n > 6 else "", n, line)
                       for n, line in enumerate(lines, 1))
        return '<div class="win-code" data-file="%s"%s>%s</div>' % (name, more, rows)

    icons = "".join('<svg viewBox="0 0 24 24">%s</svg>' % p for p in (
        '<path d="M8 3h8l4 4v10H8zM8 7H4v14h12v-4"/>',
        '<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6"/>',
        '<circle cx="7" cy="5" r="2"/><circle cx="7" cy="19" r="2"/><circle cx="17" cy="8" r="2"/>'
        '<path d="M7 7v10M17 10c0 4-10 3-10 7"/>',
        '<path d="M4 9h7v11H4zM4 13h16v7H4zM14 3h7v7h-7z"/>'))
    return (
        '<noscript><style>.flip-pick,.win-side button{display:none}</style></noscript>'
        '<div class="flip"><fieldset class="flip-pick" aria-label="اقلب اتّجاهَ المحرّر">'
        '<label><input type="radio" name="flip" value="ltr" autocomplete="off">محرّرٌ إنجليزيُّ الاتّجاه</label>'
        '<label><input type="radio" name="flip" value="rtl" autocomplete="off" checked>محراب</label></fieldset>'
        '<p class="say"' + attrs + '>' + html.escape(say["md"]["rtl"]) + '</p></div>'
        '<div class="win" role="group" aria-label="محاكاةٌ لنافذة المحرّر">'
        '<div class="win-act" aria-hidden="true">' + icons + '</div>'
        '<div class="win-side" dir="rtl"><b>المستكشف</b>'
        '<button type="button" data-file="md" data-lang="Markdown" aria-pressed="true"><bdi>ملاحظات.md</bdi></button>'
        '<button type="button" data-file="py" data-lang="Python" aria-pressed="false"><bdi>zakat.py</bdi></button>'
        '<noscript><span>ملاحظات.md</span></noscript></div>'
        '<div class="win-ed"><div class="win-tab" dir="rtl"><bdi>ملاحظات.md</bdi></div>'
        + code("md", _WIN_MD, ' dir="rtl"') + code("py", _WIN_PY, ' dir="ltr" hidden') + '</div>'
        '<div class="win-bar" dir="rtl" aria-hidden="true"><span>س 3، ع 1</span><span class="x">مسافات: 4</span>'
        '<span class="x">UTF-8</span><span class="lang">Markdown</span></div></div>')


# أقواسُ المحراب خلف المطلع: القوسُ نفسُه متّسعًا سبعَ مرّات.
_NICHE = (
    '<svg class="niche" viewBox="0 0 100 128" fill="none" stroke="currentColor" stroke-width=".32" aria-hidden="true">'
    + "".join('<path d="M%d 128V58A%d %d 0 0 1 50 %s %d %d 0 0 1 %d 58V128"/>' % (x, r, r, top, r, r, 100 - x)
              for x, r, top in ((36, 28, "29"), (31, 38, "21.5"), (26, 48, "14"), (21, 58, "6.5"),
                                (16, 68, "-1"), (11, 78, "-8.5"), (6, 88, "-16")))
    + '</svg>')


def build_not_found():
    """صفحةُ ‎404‎ — بقِشرة الموقع لا بصفحة nginx العارية.

    ## العطب، مقيسًا

    كلُّ مسارٍ مجهولٍ على الموقع كان يردّ:

        <html><head><title>404 Not Found</title>…<center>nginx</center>

    إنجليزيٌّ، يساريٌّ، يقول «‏nginx» — على منتَجٍ **كلُّ دعواه الاتّجاهُ
    والعربيّة**، وفي اللحظة التي تُختبَر فيها العناية. والتحذيرُ من هذا كان
    مكتوبًا بأيدينا في إعداد nginx للموقع منذ أسابيع؛ كُتب الحذرُ ولم
    تُكتَب الصفحة.

    ## ومن يهبط هنا ليس تائهًا بالصدفة

    كُتبت يومَ كان أصلُ الموقع هو المحرِّرَ نفسَه، فكان أغلبُ من يهبط هنا يحمل
    `/workbench.html` أو `/out/…` محفوظًا. والموقعُ اليومَ على مضيفٍ ثابتٍ لم يكن المحرِّرُ
    عليه يومًا، فالنصُّ لا يحكي انتقالًا: يقول أين المحرِّر وما هذا الموقع، ويقدّم
    الوجهاتِ الثلاثَ صراحةً بدل «الصفحة غير موجودة» وحدَها.

    ولا تَعِد بتحويلٍ من نطاقاتٍ قديمة: الخادمُ الذي كان يحوّل متوقّف. وعدٌ لا يقيسه شيءٌ
    يصدق يومَ كُتب فقط.
    """
    app = APP
    _ORIGIN = html.escape(ORIGIN)
    app_host = app.replace("https://", "").rstrip("/")
    # ── والصفحةُ تعرف أين تقف ──
    # تُقدَّم من الأصلين، ونصُّها يخاطب زائرَ الموقع. فمن ضلّ على
    # أصل المحرِّر نفسِه كان يقرأ أنّ المحرِّرَ «استقلّ بأصلٍ خاصّ» — وهو
    # واقفٌ عليه. فقرتان: الثانيةُ مخفيّةٌ يُظهرها `docs.js` حين يطابق المضيفُ
    # `data-app-host`. وبلا سكربت تبقى الأولى، وهي صحيحةٌ من الأصل الأوّل.
    body = (
        '<main class="page notfound" data-app-host="%s">' % html.escape(app_host)
        + '<section class="hero">' + (MARK_SVG % "mark-lg")
        + '<h1>لا شيءَ هنا</h1>'
        + '<p class="tagline">الصفحةُ التي طلبتَها ليست في هذا الموضع.</p>'
        + '<p class="lede lede-site">وإن كنتَ تبحث عن <b>محرابِ المتصفّح</b> فهو على '
          'أصلٍ خاصٍّ به — ‏<code>%s</code> — وهذا الموقعُ للتوثيق والتنزيل.</p>'
          % html.escape(app_host)
        + '<p class="lede lede-app" hidden>أنتَ على <b>محرابِ المتصفّح</b> نفسِه — '
          '‏<code>%s</code> — لكنّ هذا المسارَ لا يقود إلى شيءٍ فيه. افتح المحرِّرَ '
          'من بابه، أو عُد إلى موقع محراب للتوثيق والتنزيل.</p>'
          % html.escape(app_host)
        + '<div class="cta-row">'
          '<a class="btn btn-primary" href="%s" rel="noopener">افتح محرابَ المتصفّح</a>'
          '<a class="btn btn-soft" href="%s/download/">نزِّل محراب</a>'
          '<a class="btn btn-ghost" href="%s/docs/">تصفّح التوثيق</a>'
          '</div>' % (html.escape(app), _ORIGIN, _ORIGIN)
        + '</section>'
        + '</main>')
    # ── ولماذا الأصلُ كاملًا لا شرطةٌ من الجذر ──
    # مسارٌ نسبيٌّ ممتنع: `error_page` داخليّةٌ لا تحويل، فالصفحةُ تُقدَّم من **أيّ**
    # عمقٍ طلبَه الزائر وينكسر النسبيُّ على `/a/b/c`.
    #
    # والمطلقُ **من الجذر** (`/assets/…`) كان الخطأ: هذه الصفحةُ تُقدَّم من أصلين
    # — أصلُ الموقع وأصلُ المحرِّر بـ`alias` — وجذرُ الثاني حمولةُ الورشة، لا
    # `assets/` فيها ولا `docs/`. قِيس حيًّا: `<أصل المحرِّر>/assets/mihrab-home.css`
    # ⇐ ‎404‎. فكانت تصل **بلا ورقةِ أنماطٍ ولا خطوط**، وكلُّ رابطٍ فيها يردّ ‎404‎
    # ثانيةً: حلقةٌ مغلقة، على الصفحة الوحيدة التي وظيفتُها إنقاذُ التائه.
    #
    # فالأصلُ يُكتَب كاملًا، بمسار `site`. وهي الصفحةُ الوحيدةُ التي يصحّ فيها ذلك: لا تُنقَل
    # إلى بادئةٍ أخرى أصلًا (عنوانُها المعياريُّ مكتوبٌ صراحةً)، ووظيفتُها أن تدلّ على الدار
    # من خارجها. ويحرس ذلك [W404] في `check_site.py`: كلُّ أصلٍ فيها على أصل
    # الموقع، وكلُّ مضيفٍ تسمح به سياسةُ كلّ `location = /404.html` حيّة.
    # ── والأيقونةُ مضمَّنةٌ لا مطلقة ──
    # الورقةُ والسكربتُ يصلان من أصل الموقع لأنّ سياسةَ الورشة تسمح بهما
    # (‏`style-src`/`script-src … <أصل الموقع>`)، أمّا `img-src 'self' data:`
    # فلا — قِيس حيًّا (الجولة ‎15‎) على `<أصل المحرِّر>/<مفقود>`: «Loading the image
    # <أصل الموقع>/assets/icon.svg violates … img-src» مرّتين، والتبويبُ
    # بلا أيقونة. و`data:` مسموحٌ في السياستين معًا، والأيقونةُ ‎235‎ بايتًا.
    with open(os.path.join(ASSETS, "icon.svg"), encoding="utf-8") as _f:
        _icon = "data:image/svg+xml," + urllib.parse.quote(_f.read().strip())
    return page_shell(
        # ‏بلا « — محراب»: `page_shell` يلحقها، وكانت الترويسةُ تقرأ
        # «لا شيءَ هنا — محراب — محراب».
        "لا شيءَ هنا", body, ORIGIN,
        "الصفحةُ غير موجودة. محرابُ المتصفّح على أصلٍ خاصٍّ به.",
        canon_path="404.html", with_search=False, icon=_icon)


def build_landing():
    """الصفحةُ الأولى [DSN-06]: الدعوى، ونافذةٌ تُريها، ولقطتان، والمتصفّحُ والمكتب جنبًا إلى جنب، والبدء."""
    hero = SITE["hero"]
    app = html.escape(APP)

    def shots():
        for i, s in enumerate(SITE["shots"]):
            yield ('<div class="show%s"><div class="t"><h3>%s</h3><p>%s</p></div><div>%s</div></div>'
                   % (" r" if i % 2 else "", html.escape(s["title"]), inline(s["body"]), _shot(s)))

    # ── المتصفّحُ والمكتب ──
    # الحجمُ من المانيفست لا من النصّ. و`data-l` اسمُ العمود حين يصير الصفُّ بنودًا على أضيق الشاشات.
    mb = [round(a["size"] / 1e6) for a in RELEASES.get("assets", []) if a.get("size")]
    rows = "".join(
        '<tr><th scope="row">%s</th><td data-l="المتصفّح">%s</td><td data-l="المكتب">%s</td></tr>'
        % (html.escape(name), inline(web),
           inline(desk.replace("{min}", str(min(mb))).replace("{max}", str(max(mb))) if mb or "{" not in desk else "بحسب نظامك"))
        for name, web, desk in SITE["compare"])

    # ‏`./` لا `../`: هذه الصفحةُ على الجذر. والمتصفّحُ يُثبّت `..` عند الجذر
    # فيعمل الرابطُ على جذر الأصل بالمصادفة — ويكسر تحت بادئة (مرآةٌ
    # تحت مسار) حيث يقفز `..` فوقها.
    steps = "".join('<li><h3>%s</h3><p>%s <a href="./%s/">%s</a></p></li>'
                    % (html.escape(s["title"]), inline(s["body"]), s["href"], html.escape(s["more"]))
                    for s in SITE["steps"])

    # ── بابان لجمهورين ──
    # من يستعمل محرابًا ومن يبنيه يقرآن دليلين مختلفين. ومسارُ كلّ دليلٍ من `GUIDES` لا من site.json.
    doors = "".join('<a class="door" href="./%s"><b>%s</b><span>%s</span></a>'
                    % (GUIDES[d["guide"]]["href"], html.escape(d["title"]), inline(d["body"]))
                    for d in SITE["doors"])

    version = ("الإصدار %s. " % html.escape(RELEASES["version"])) if RELEASES.get("version") else ""
    body = (
        '<main class="page home">'
        '<section class="front">' + _NICHE
        + '<div class="in"><div class="pitch"><div><p class="what">%s</p>' % html.escape(hero["what"])
        + '<h1>%s</h1></div>' % " ".join("<span>%s</span>" % html.escape(t) for t in hero["title"])
        + '<div><p>%s</p>' % html.escape(hero["lede"])
        # النصُّ الابتدائيّ للزرّ محافظ: يعمل بلا جافاسكربت، وsite.js يستبدله
        # بالبناء المطابق لنظام الزائر حين يعرفه. زرٌّ يقول «نزِّل لويندوز» قبل
        # أن نعرف النظامَ يكذب على نصف الزوّار.
        # و«جرّبه في المتصفّح» بجانبه لا تحت الطيّة: هو أخفُّ طريقٍ إلى التجربة. وحيث لا نسخةَ لجهاز الزائر
        # ينقله site.js قبله في الصفحة نفسِها لا في CSS، فالترتيبُ واحدٌ للعين وللوحة المفاتيح ولقارئ الشاشة.
        + '<div class="cta-row">'
          '<a class="btn btn-primary" data-dl-primary href="./download/">نزِّل محراب</a>'
          '<a class="btn btn-soft" data-dl-app href="%s" rel="noopener">جرّبه في المتصفّح</a>'
          '</div>' % app
        + '<p class="cta-meta" data-dl-meta>%s<a href="./download/#files">كلُّ الأنظمة والملفّات</a></p></div></div>' % version
        + '<ul class="trust">%s</ul>' % "".join("<li>%s</li>" % html.escape(t) for t in hero["trust"])
        + _window()
        + '</div></section>'
        + '<section class="sec in"><h2 class="big">ما تراه في أوّل دقيقة</h2>' + "".join(shots())
        + '<div class="ext"><h3>%s</h3><p>%s</p></div></section>'
          % (html.escape(SITE["extensions"]["title"]), inline(SITE["extensions"]["body"]))
        + '<section class="sec in" id="try"><h2 class="big">في المتصفّح الآن، أو على جهازك</h2>'
          '<table class="cmp"><thead><tr><td></td><th scope="col">محرابُ المتصفّح</th><th scope="col">محرابُ المكتب</th></tr></thead>'
          '<tbody>%s</tbody><tfoot><tr><td></td><td><a class="btn btn-soft" href="%s" rel="noopener">افتحه الآن</a></td>'
          '<td><a class="btn btn-primary" href="./download/">نزِّل محراب</a></td></tr></tfoot></table></section>' % (rows, app)
        + '<div class="two in"><section><h2 class="big">من التنزيل إلى أوّل سطر</h2><ol class="steps">%s</ol></section>' % steps
        + '<section><h2 class="big">الدليل</h2><div class="doors">%s</div></section></div>' % doors
        # ⚠️ **دعوى «بلا تتبّع» مجرّدةً أوسعُ ممّا نستطيع البرهنةَ عليه.** خادمُ
        # الموقع يكتب سجلَّ طلباتٍ عاديًّا فيه عنوانُ من طلب — وهو ليس تتبّعًا
        # (لا معرّفَ يُوضَع في جهازك، ولا طرفَ ثالثَ يُسلَّم إليه شيء) لكنّه ليس
        # «لا شيء» أيضًا. فتُضيَّق الدعوى إلى ما يُفحَص في هذه الصفحة بعينها:
        # لا كعكة، ولا سكربتَ تتبّع. والسجلُّ يُفصَّل في صفحة الخصوصيّة (‏`/privacy/`، قسمُ «موقع محراب»).
        + '<p class="quiet in">مجّانيٌّ ومفتوحُ المصدر. بلا حساب، وبلا كعكةٍ ولا سكربتِ تتبّعٍ في هذه الصفحة.</p>'
        + '</main>'
        + data_island("site-platforms", SITE["platforms"])
        + data_island("baked-releases", RELEASES)
    )
    return page_shell(
        "محراب — محرّرُ أكوادٍ عربيُّ الواجهة والاتّجاه", body, ".",
        "%s. %s" % (hero["what"], hero["lede"]), active="home", canon_path="",
        with_search=False, extra_js=("site.js", "home.js"), drawer=False)


TAR_OPT_RUN = "/opt/mihrab/bin/mihrab"
# ‏[T150] أمرا أداة الأرشيف كما يكتبهما المستخدمُ في مجلّده: ‏tests/static/test_tar_sandbox_fix.py يقارنهما بما تقبله الأداة.
TAR_FIX_RUN = "./mihrab-sandbox-fix"
TAR_FIX_REMOVE = "./mihrab-sandbox-fix --remove"
TAR_FIX_LIST = "./mihrab-sandbox-fix --list"
# ‏[T153] الإصدارُ الأحدث فوق مجلّدٍ أذنت له الأداة، من داخله وبأيّ اسمٍ سمّاه صاحبُه: ‏`tar` يُسقط
# ‏mihrab-linux-x64 ويفكّ فيه. ومديرُ الملفّات يفكّه في
# مجلّدٍ باسم الأرشيف وفيه رقمُ الإصدار، فيتغيّر المسار ويسقط الإذن. و`NEW-ARCHIVE` يضع القارئُ مكانَه الاسم.
TAR_FIX_UPDATE = 'tar --strip-components=1 -xzf "$(xdg-user-dir DOWNLOAD)/NEW-ARCHIVE.tar.gz"'


def _tar_opt_install():
    """أمرُ وضع الأرشيف المحمول في ‎/opt‎ بالمدير، باسم الملفّ **المنشور** كما في `_verify_snippet` [TAR-01].

    يُفكّ في ‎/opt/mihrab.new‎ ثمّ يحلّ محلَّ ‎/opt/mihrab‎، فالأمرُ نفسُه للتثبيت الأوّل وللإصدار الأحدث،
    ومحاولةٌ فشلت (أرشيفٌ في غير التنزيلات) لا تترك مجلّدًا يُفشل التالية: ‏`rm -rf` على المؤقّت أوّلًا.
    و`&&` في آخر كلّ سطرٍ يجعل ما يُلصق أمرًا واحدًا يقف عند أوّل فشل، فلا يُشغَّل القديمُ بعد تحديثٍ فشل.
    وأسطرٌ قصيرة لأنّ `pre` في المطويّة يلتفّ على الضيّق (‏mihrab-home.css): التفافٌ داخل اسم ملفٍّ أهونُ من
    التفافٍ يقطع خيارًا. و`xdg-user-dir DOWNLOAD` يعطي مجلّدَ التنزيلات باسمه المحلّيّ («التنزيلات» على
    سطح مكتبٍ عربيّ)، فلا يكتب القارئُ مسارًا ولا يخمّنه.
    و`--no-same-owner` لأنّ الأرشيفاتِ المنشورةَ قبل [TAR-01] تحمل رقمَ حساب عدّاء البناء (‎1001‎): فكُّها
    بالمدير بدونه يجعلها ملكًا لحسابٍ آخرَ على الجهاز. ‏(الاسمُ لـx64 وحده: لا أرشيفَ لينكس arm64 منشورًا.)
    و`--transform` لأنّ الأرشيفَ منذ [T153] مجلّدٌ واحدٌ في أعلاه (‏`mihrab-linux-x64`)، والمنشورَ إلى 1.143.18660
    بلا مجلّد: يُسقطه إن كان، ولا يمسّ القديمَ، فالأمرُ نفسُه للجميع. وأعضاءُ 1.143.18660 بلا `./` (وما قبله
    `./…`)، فكان ‎--strip-components=1‎ يُسقط منه أعلاه كلَّه.
    و`-m 755` لأنّ أرشيفًا بلا عضوٍ للمجلّد نفسِه يترك ‎/opt/mihrab‎ بأذونات `mkdir` وحده، وهذه من قناع
    الجلسة، أو من ACL افتراضيٍّ على ‎/opt‎ إن كان، ويُهمَل القناعُ معه. في عدّاء ubuntu-24.04 على ‎/opt‎
    ‏`default:other::rwx` (و`default:user:runner:rwx`) فصار المجلّدُ 777 (رحلةُ linux-x64-tar-opt): يستبدل فيه
    أيُّ حسابٍ ملفّاتِ محراب. وفي أوبنتو عاديٍّ لا ACL على ‎/opt‎ عادةً، فـ‎-m‎ يثبّت 755 ولا يتّكل على الجلسة.
    """
    tar = next((a["file"] for a in RELEASES.get("assets", [])
                if a.get("id") == "linux-x64-tar"), None) or "<اسم الملفّ>"
    return _cmd_lines([
        'cd "$(xdg-user-dir DOWNLOAD)" &&',
        "sudo rm -rf /opt/mihrab.new &&",
        "sudo mkdir -m 755 /opt/mihrab.new &&",
        "sudo tar --no-same-owner -C /opt/mihrab.new \\",
        "  --transform='s|^mihrab-linux-[^/]*|.|' \\",
        "  -xzf %s &&" % tar,
        "sudo rm -rf /opt/mihrab && sudo mv /opt/mihrab.new /opt/mihrab",
    ])


def _cmd_lines(lines):
    """أمرٌ من أسطرٍ في `pre`: كلُّ سطرٍ في `span.cmd-line` ثمّ ‎\\n‎ [T154].

    على الهاتف يلتفّ السطرُ الطويلُ داخل الخليّة (‏mihrab-docs.css)، فكان باقيه يبدأ أوّلَ السطر كأنّه أمرٌ
    جديد. والسطرُ صندوقٌ بإزاحةٍ معلّقة: باقيه تحت أوّله بأربعة أحرف. و‎\\n‎ بين الأسطر لا داخلها، والصندوقُ
    سطريٌّ (‏inline-block): النسخُ يأخذ الأسطرَ كما هي بلا سطرٍ فارغ."""
    return "\n".join('<span class="cmd-line">%s</span>' % html.escape(line) for line in lines)


def _verify_snippet():
    """أمرُ التحقّق لكلّ نظامٍ في كتلته، باسم ملفٍّ **منشور** لا باسمٍ مُتخيَّل.

    كان مكتوبًا بيدٍ: `Mihrab-Setup.exe` و`mihrab.tar.gz`، وكلاهما اسمٌ لا يستطيع القارئُ الحصولَ عليه،
    فمقتطفُ التحقّق نفسُه يفشل عند أوّل لصقة. ويُشتقّ هنا من المانيفست فلا ينحرف مع التسمية.
    وكلُّ أمرٍ في `pre` وحدَه [DSN-05]: زرُّ النسخ يأخذ أمرَ نظامك لا أمرَي نظامين. وماك بـ`shasum`:
    ‏`sha256sum` لينكسيٌّ لا يأتي مع كلّ إصدارات macOS التي ندعمها.
    """
    out = []
    for prefix, title, cmd, after in (("win-", "ويندوز، في PowerShell:", "Get-FileHash -Algorithm SHA256 .\\%s", ""),
                                      ("linux-", "لينكس:", "sha256sum %s", ""),
                                      ("mac-", "ماك:", "shasum -a 256 %s",
                                       "<p>وإن فكّ سفاري الأرشيفَ وحدَه فالملفُّ في سلّة المهملات: أعِده إلى مجلّد التنزيل ثمّ شغّل الأمر.</p>")):
        # لا أصلَ لهذا النظام في الإصدار: الأمرُ بقالبٍ صريحٍ لا باسمٍ مُختلَق.
        name = next((a["file"] for a in RELEASES.get("assets", [])
                     if a.get("id", "").startswith(prefix)), "<اسم الملفّ>")
        out.append('<p>%s</p><pre><code dir="ltr">%s</code></pre>%s' % (title, html.escape(cmd % name), after))
    return "".join(out)


# أعدادٌ صغيرةٌ بالحروف: «ثلاثٌ من ثمانٍ» تُقرأ جملةً، و«3 من 8» تُقرأ بيانًا
# في جدول — والفرقُ يهمّ في سطرٍ غرضُه الطمأنة.
_AR_NUM = {1: "واحدةٌ", 2: "اثنتان", 3: "ثلاثٌ", 4: "أربعٌ", 5: "خمسٌ",
           6: "ستٌّ", 7: "سبعٌ", 8: "ثمانٍ"}
# والصيغةُ **مضافةً** غيرُها منوَّنةً: «ثمانٍ» تصحّ وحدَها، فإذا تلاها معدودُها
# صارت «ثماني منصّاتٍ» — و«من ثمانٍ منصّاتٍ» لحنٌ ظاهر. والبقيّةُ تُجرَّد من
# التنوين لا غير. وموقعٌ دعواه العربيّةُ لا يُغتفَر له لحنٌ في سطرِ طمأنة.
_AR_NUM_ADDED = {3: "ثلاثِ", 4: "أربعِ", 5: "خمسِ",
                 6: "ستِّ", 7: "سبعِ", 8: "ثماني"}

_AR_MONTHS = ("يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو",
              "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر")


def _fmt_date(iso):
    """‏`2026-08-30` ⇐ «30 أغسطس 2026».

    و**مخبوزٌ لا محسوبٌ في المتصفّح**: `site.js` يعيد كتابتَه من المانيفست الحيّ،
    لكنّ من عطّل السكربتات — أو من لم يصله `site.js` بعدُ على اتّصالٍ متواضع —
    كان يقرأ تاريخًا بصيغة ISO بأرقامٍ لاتينيّةٍ يساريّةِ الاتّجاه في جملةٍ
    عربيّة، وهو بعينه ما أُريد إزالتُه. وجدولُ التنزيل كلُّه خُبِز لهذا السبب؛
    التاريخُ وحدَه كان قد بقي خارج القاعدة. ومن لم يعطّلها كان يرى **وميضَ
    تغيّر** بين المخبوز والمحسوب.

    والارتدادُ إلى النصّ كما هو مقصود: تاريخٌ بصيغةٍ غيرِ متوقّعةٍ يُعرَض خامًا
    ولا يختفي — إخفاءُ المعلومة أسوأُ من عرضِها بصيغةٍ ركيكة.
    """
    try:
        y, m, d = (int(x) for x in str(iso).split("-"))
        # ‏`_AR_MONTHS[m - 1]` مع `m = 0` يلتفّ إلى **ديسمبر** بلا خطأ: تاريخٌ
        # خاطئٌ صامتٌ بدل ارتدادٍ صادق. والشرطُ يجعله يرتدّ كما يرتدّ أيُّ مشوَّه.
        if not 1 <= m <= 12:
            raise ValueError(iso)
        return "%d %s %d" % (d, _AR_MONTHS[m - 1], y)
    except (ValueError, IndexError, TypeError):
        return str(iso)


def _fmt_size(n):
    """صياغةُ الحجم بالعربيّة — نفسُ قاعدة `fmtSize` في site.js حرفًا بحرف."""
    if not n or n < 0:
        return ""
    # عشريّةٌ لا ثنائيّة — كما `fmtSize` في site.js: القسمُ على ‎1048576‎ كان يُظهِر
    # أرشيفَ ويندوز (‏203,053,894 بايت) ‎194‎ في القائمة المخبوزة و‎203‎ بعد الجلب الحيّ.
    mb = n / 1e6
    return ("%.2f غيغابايت" % (mb / 1000)) if mb >= 1000 else ("%d ميغابايت" % round(mb))


# أسماءُ مجموعات الملفّات، بترتيب أوّل ظهورٍ لكلّ نظامٍ في `platforms`، كما في `OS_AR` بـsite.js.
_OS_AR = {"windows": "ويندوز", "linux": "لينكس", "mac": "ماك"}


def _baked_dl_rows():
    """قائمةُ الملفّات **مولَّدةً في HTML** من المانيفست المخبوز، مجموعةً لكلّ نظام [DSN-05].

    كانت الصفحةُ تُسلّم الجدولَ كلَّه لجافاسكربت، فمن عطّل السكربتات يقرأ «لا إصدارَ منشورًا بعد» وتحته
    مقتطفُ تحقّقٍ يسمّي ملفّاتٍ بأسمائها. والمبدأُ في رأس site.js («الصفحةُ كاملةٌ قبل أن يعمل هذا
    الملفّ») يسري هنا: القائمةُ كاملةٌ في HTML، والبصمةُ فيها كلُّها ملتفّةً. وsite.js يعيد رسمَها من
    المانيفست الحيّ فيقصّها ويضيف زرَّ نسخها: قصٌّ بلا زرٍّ يُخفي ما لا يُنال.

    يرجع (المجموعات، أفيه إصدارٌ). وصندوقُ التنزيل يقابل كلَّ سطرٍ هنا بما يرسمه السكربت.
    """
    assets = RELEASES.get("assets") or []
    if not (RELEASES.get("version") and assets):
        return "", False

    # الرابطُ نسبيٌّ (‏`../dl/…`) حين تُخدَم الثنائيّاتُ مع الموقع، ومطلقٌ بـ`origin` حين تعيش
    # في مخزنٍ آخر (إصدارات GitHub) — كما يبنيه site.js (‏`assetUrl`) حرفًا بحرف، فالصفحةُ
    # بلا سكربتٍ وبه تُنزّل الملفَّ نفسَه.
    root = (RELEASES["origin"].rstrip("/") + "/") if RELEASES.get("origin") else "../"
    groups = {}

    def row(p, a):
        name, kind, ext = p.get("name") or p["label"], p.get("kind", ""), p.get("ext", "")
        file = '<div class="file"><b>%s</b> <span class="kind">%s%s</span>%%s</div>' % (
            html.escape(name), html.escape(kind), " <bdi>%s</bdi>" % html.escape(ext) if ext else "")
        rows = groups.setdefault(_OS_AR.get(p.get("os"), "ملفّاتٌ أخرى"), [])
        # ── والمنصّةُ التي لا أصلَ لها في هذا الإصدار تُعرَض ولا تُحذَف: سطرٌ خافتٌ يقول الحقيقةَ أرحمُ من
        # سطرٍ غائب، وقد قرأ الزائرُ في «المتطلّبات» أنّ نظامَه مدعوم.
        if a is None:
            rows.append('<li class="absent">%s<span class="size">لم يُبنَ بعد لهذا الإصدار</span></li>' % (file % ""))
            return
        # ‏`note`: سطرٌ يدلّ على خطوةٍ في «أوّل تشغيل» [TAR-01] — كما يرسمه site.js حرفًا بحرف.
        note = ('<a class="dl-note" href="%s">%s</a>' % (html.escape(p["note_href"]), html.escape(p["note"]))
                if p.get("note") and p.get("note_href") else "")
        sha = ('<div class="hash"><code class="sha">%s</code></div>' % html.escape(a["sha256"])
               if a.get("sha256") else "")
        href = root + (RELEASES.get("base") or "dl/").lstrip("/") + a["file"]
        rows.append(
            '<li>%s<span class="size">%s</span>%s'
            '<a class="btn-sm" href="%s" download aria-label="%s">نزِّل</a></li>'
            % (file % note, html.escape(_fmt_size(a.get("size"))), sha, html.escape(href),
               html.escape("نزِّل %s، %s" % (name, " ".join(filter(None, (kind, ext)))))))

    known = {p["id"] for p in SITE["platforms"]}
    for p in SITE["platforms"]:
        for a in [a for a in assets if a["id"] == p["id"]] or [None]:
            row(p, a)
    for a in assets:
        if a["id"] not in known:
            row({"label": a["id"]}, a)

    return "".join("<h3>%s</h3><ul>%s</ul>" % (title, "".join(rows)) for title, rows in groups.items()), True


def build_download():
    reqs = "".join("<div><dt>%s</dt><dd>%s</dd></div>"
                   % (html.escape(a), html.escape(b)) for a, b in SITE["requirements"])

    baked_rows, has_release = _baked_dl_rows()
    # ── وسطرٌ يقول ما يعنيه الرماديّ ──
    # خمسةُ صفوفٍ رماديّةٍ من ثمانيةٍ تُقرأ «مشروعٌ ناقص» لا «قريبًا»، والصفُّ الرماديُّ هو
    # الموضعُ الوحيد الذي يتعلّم فيه طالبُ مثبِّت ويندوز الحقيقة، فالعلاجُ سطرٌ **فوق** القائمة
    # لا إخفاءٌ تحتها.
    # ويختفي من تلقائه يومَ تمتلئ الثمانية — لا صيانةَ له.
    _ready = len({a["id"] for a in RELEASES.get("assets", [])})
    _total = len(SITE["platforms"])
    pending_note = ""
    if has_release and _ready < _total:
        pending_note = (
            # ‏`data-ready` هو العددُ الذي **خُبِز** في هذا النصّ. وsite.js يقابله
            # بما في المانيفست الحيّ: إن اختلفا فالسطرُ يصف قائمةً غيرَ المعروضة،
            # فيُخفى بدل أن يُكذَّب برقمٍ عتيق. (والصياغةُ بالحروف تعيش هنا، فلا
            # تُعاد كتابتُها في جافاسكربت.)
            '<p class="sub dl-pending" data-ready="%d">%s من %s منصّاتٍ جاهزةٌ '
            'في هذا الإصدار، والباقيةُ تُنشَر حين يخضرّ لها خطُّ البناء — بلا تاريخٍ موعود.</p>'
            % (_ready, _AR_NUM.get(_ready, _ready), _AR_NUM_ADDED.get(_total, _total)))
    stamp = ("الإصدار %s، صدر في %s"
             % (RELEASES["version"], _fmt_date(RELEASES["date"]))
             if RELEASES.get("date") else "الإصدار %s" % RELEASES["version"]) \
        if has_release else "مجّانيٌّ ومفتوحُ المصدر · بلا حساب"

    body = (
        '<main class="page dl">'
        '<section class="dl-hero"><h1>نزِّل محراب</h1>'
        '<p data-dl-version>%s</p></section>' % html.escape(stamp)

        # بطاقةُ نظامك يرسمها site.js: بلا سكربتٍ لا نعرف النظام، والقائمةُ تحتها تكفي.
        + '<div class="dl-pick" data-dl-pick hidden></div>'
        # والهاتفُ إلى محراب المتصفّح. والجملةُ بقدر ما جُرِّب: iOS لم يُجرَّب، فله نصُّه [AND-03].
        + '<div class="dl-pick" data-dl-phone hidden><div><h2>محراب المكتب للحاسوب</h2>'
          '<p data-dl-android>على هاتفك تجرّبه في المتصفّح: تفتح ملفًّا وتحرّره. وللتثبيت افتح هذه الصفحة من حاسوبك.</p>'
          '<p data-dl-ios hidden>محرابُ المتصفّح مجرَّبٌ على أندرويد، ولم نجرّبه على iPhone وiPad بعد؛ فإن جرّبتَه '
          '<a href="%s/issues/new">فأخبرنا</a>. وللتثبيت افتح هذه الصفحة من حاسوبك.</p></div>'
          '<div class="acts"><a class="btn btn-primary" href="%s">جرّبه في المتصفّح</a></div></div>'
          % (html.escape(REPO), html.escape(APP))
        # ومن لا نسخةَ لمعالجه يُقال له: بطاقةٌ غائبةٌ وحدَها تتركه ينزّل من القائمة ما لا يعمل. ونصُّها في site.js (‏`noBuild`).
        + '<div class="dl-pick" data-dl-none hidden><div><h2></h2><p></p></div>'
          '<div class="acts"><a class="btn btn-primary" href="%s">جرّبه في المتصفّح</a></div></div>' % html.escape(APP)

        # القائمةُ مرسومةٌ في HTML من المخبوز، وsite.js يعيد رسمَها من الحيّ إن وصل.
        + '<div data-dl-wrap%s>' % ("" if has_release else " hidden")
        + '<section class="section dl-files" id="files"><h2>كلُّ الملفّات</h2>'
          '<p class="sub">بجانب كلّ ملفٍّ بصمتُه (SHA-256). تطابقُها يثبت أنّ الملفّ وصلك كما غادرَنا. '
          '<a href="#verify">كيف أتحقّق؟</a></p>'
        + pending_note
        + '<div data-dl-table>%s</div></section></div>' % baked_rows

        # حالةُ الفراغ مكتوبةٌ في HTML لا مولَّدةٌ بجافاسكربت: زائرٌ بلا سكربتات
        # يجب أن يقرأ الحقيقةَ لا صفحةً بيضاء — ولا يقرأ نفيَ إصدارٍ منشورٍ فعلًا.
        + '<div class="dl-empty" data-dl-empty%s>' % ("" if not has_release else " hidden")
        + '<b>لا إصدارَ منشورًا بعد</b>'
          '<p>محراب في طورِ ما قبل الإصدار الأوّل. الشفرةُ كاملةٌ ومفتوحة، ويمكنك بناؤه '
          'بنفسك اليوم — البناءُ الكامل يستغرق نحوَ خمسين دقيقة على جهازٍ حديث.</p>'
          '<a class="btn btn-ghost" href="%s/blob/main/build/README.md">تعليماتُ البناء</a>'
          '</div>' % REPO

        # ⤵ «أوّلُ تشغيل» يسبق «تحقّق ممّا نزّلت».
        #    التسلسلُ الزمنيُّ يقول العكسَ (تتحقّق ثمّ تشغّل)، وجُرِّب —
        #    لكنّ الترتيبَ بالحاجة لا بالزمن: **«أوّلُ تشغيل» يحتاجه كلُّ
        #    مستخدمِ ماك وويندوز بلا استثناء، و«تحقّق ممّا نزّلت» يفعله
        #    واحدٌ من مئة**. ودفعُ النادرِ فوق الحتميّ يجعل أوّلَ ما يقرؤه
        #    من نزّل للتوّ شرحًا لا يعنيه. والقسمُ لا يستشهد بما بعده:
        #    يشير إلى قائمة الملفّات **فوقه**، وذلك موجودٌ في محلّه.
        #    ومطويّةٌ لكلّ نظام [DSN-05]، يفتح site.js ما يطابق نظامَ الزائر (‏`first-run-<os>`)
        #    وما يشير إليه رابطٌ إلى الصفحة. وبلا سكربتٍ تُفتح باليد.
        # ── «أوّلُ تشغيل» — القيدُ المُعلَن ميزةُ ثقة، والمكتشَفُ عطبٌ في نظر صاحبه ──
        # قِيس: لا `codesign` ولا `notarize` ولا Authenticode في شجرة البناء. فأوّلُ
        # ما يراه مستخدمُ ماك بعد فكّ ‎١٨٣‎ ميغابايت هو «محراب تالف ولا يمكن فتحه.
        # انقله إلى سلّة المهملات» — وهي رسالةُ **عطبٍ** لا رسالةُ أمان، وآخرُ ما
        # يراه من محراب. ومستخدمُ ويندوز يلقى شاشةَ SmartScreen الزرقاء.
        #
        # والمبدأُ مكتوبٌ في `site.json` منذ البداية — القيودُ **مع** الدعوة لا
        # بعدها — وكان مطبَّقًا على نسخة المتصفّح ومنسيًّا على المكتب.
        #
        # ⏳ ويُحذَف هذا القسمُ يومَ يعمل التوقيعُ (‏SignPath للويندوز، وشهادةُ
        # مطوّرٍ من آبل): شرحُ حاجزٍ زال يُعلِّم الزائرَ أن يتجاوز حواجزَ حقيقيّة.
        + '<section class="section dl-first-run"><h2>أوّلُ تشغيل</h2>'
          '<p class="sub">محراب مفتوحُ المصدر وثنائيّاتُه <b>ليست موقَّعةً بشهادةٍ '
          'تجاريّةٍ بعد</b>، فيعترضك نظامُك في المرّة الأولى وحدَها. هذا متوقَّعٌ ولا '
          'يعني أنّ الملفَّ معطوب، وبصمةُ SHA-256 في القائمة أعلاه هي ما يُثبِت '
          'سلامتَه.</p>'
          '<details class="dl-os" id="first-run-windows"><summary>ويندوز</summary><div><p>تظهر شاشةُ <b>SmartScreen</b> الزرقاء — على المثبِّت، '
          'وعلى <code>Mihrab.exe</code> من النسخة المحمولة كذلك (الملفّاتُ المستخرَجة من '
          'أرشيفٍ منزَّل تحمل علامةَ الويب). اضغط '
          '<b>مزيدٌ من المعلومات</b> ثمّ <b>تشغيل على أيّ حال</b>.</p></div></details>'
          # رسالتان لا واحدة، ولكلٍّ علاجُها: «المطوّرُ غير موثَّق» تُحلّ من لوحة
          # الأمان؛ و«تالف» رسالةُ **الحجر الصحّيّ** ولا زرَّ لها هناك أصلًا —
          # فمن يُعطى علاجَ الأولى وهو يرى الثانية يبحث عن زرٍّ غيرِ موجود.
          # وأسماءُ اللوحة تختلف بين ‎12‎ و‎13+‎، و«الإعدادات» ليست اسمًا في أيّ نسخة.
          # والأسهلُ أوّلًا: «انقر باليمين ← فتح» يتجاوز الحجرَ بلا طرفيّةٍ في
          # أكثر الحالات. وتقديمُ الأمر النصّيِّ عليه يُخيف من لم يفتح طرفيّةً
          # قطّ — وهو جمهورُ محرابٍ الأوّل — ويجعله يظنّ أنّ التثبيت يحتاج خبرة.
          '<details class="dl-os" id="first-run-mac"><summary>ماك</summary><div><p><b>جرّب أوّلًا:</b> انقل محرابًا إلى مجلّد '
          '<b>التطبيقات</b>، ثمّ <b>انقر عليه باليمين ← فتح</b> (لا نقرًا '
          'مزدوجًا)، واختر <b>فتح</b> في النافذة. يكفي هذا في أكثر الحالات.</p>'
          '<p>فإن ظهرت «<b>لا يمكن فتحه لأنّ المطوّر غير موثَّق</b>»: افتح '
          '<b>إعدادات النظام ← الخصوصيّة والأمان</b> (أو <b>تفضيلات النظام ← '
          'الأمان والخصوصيّة ← عامّ</b> على macOS 12)، وستجد أسفلَها زرَّ '
          '<b>افتح على أيّ حال</b>.</p>'
          '<p>وإن ظهرت «<b>تالف ولا يمكن فتحه</b>» فهي الحجرُ الصحّيّ ولا '
          'زرَّ لها. افتح <b>الطرفيّة</b> — اضغط <b>⌘ + مسافة</b> واكتب '
          '<span dir="ltr">Terminal</span> — والصِق هذا السطرَ مرّةً واحدة:</p>'
          # ‏`<pre>` لا `<code>` مجرّدًا: docs.js يضيف زرَّ «انسخ» إلى كلّ `<pre>`
          # وحدَه. وهذا من أوامرَ قليلةٍ نطلب من القارئ تنفيذَها، وفيه اسمُ ملفٍّ عربيٌّ
          # داخل مسارٍ لاتينيّ — أصعبُ ما يُنسَخ بالتحديد اليدويّ وأسهلُ ما يُخطئ فيه من يكتبه بيده.
          '<pre><code dir="ltr">xattr -dr com.apple.quarantine '
          '/Applications/محراب.app</code></pre>'
          '</div></details>'
          # ‏[TAR-01] حاجزُ لينكس ليس التوقيع: أوبنتو 24.04 يمنع البرامجَ من العزل الذي يحمي به
          # كروميوم نفسَه، وبديلُه `chrome-sandbox` لا يعمل إلّا ملكًا لـroot ببتّ setuid، وما يُفكّ بحسابٍ عاديٍّ
          # لا يكون كذلك أبدًا (الانغلاقُ مقيسٌ في رحلة r01، وسقوطُ setuid بفكٍّ عاديٍّ في ubuntu:24.04).
          # فلا يُحذف هذا الصفُّ مع القسم يومَ يعمل التوقيع. والأسهلُ أوّلًا كما في صفّ ماك: deb لا يحتاج
          # طرفيّة. واسمُ `chrome-sandbox` في النصّ لأنّه ما في رسالة كروميوم حين يُشغَّل الملفُّ `mihrab` نفسُه
          # (فحصُ bin/mihrab لا يمرّ به)، فيجد الصفَّ من يبحث به.
          # والتشغيلُ بـ`bin/mihrab` لا بالثنائيّ: ذاك يفصل التطبيقَ عن الطرفيّة كما في حزمة deb، فإغلاقُها
          # لا يغلقه. ورابطُ سطر الأرشيف في القائمة (‏`note` في site.json) إلى `#first-run-linux`، وفحصُ
          # ‏build/lib/tar_sandbox_check.sh يطبعه في طرفيّة من فكّ الأرشيفَ بحسابه: فالمعرّفُ لا يتغيّر.
          '<details class="dl-os" id="first-run-linux"><summary>لينكس</summary><div><p><b>الأسهل:</b> حزمةُ <code>.deb</code> على '
          'أوبنتو ودبيان، وحزمةُ <code>.rpm</code> على فيدورا وRHEL. تُثبِّتان بمدير الحزم مباشرةً، '
          'ولا تحتاجان شيئًا ممّا يلي.</p>'
          '<p>أمّا الأرشيفُ <code>tar.gz</code> فلا يفتح على <b>أوبنتو 24.04</b> وما بعده إن '
          'فككتَه بحسابك العاديّ. فإن شغّلته من الطرفيّة بـ<code dir="ltr">bin/mihrab</code> قال لك السببَ وأرشدك '
          'إلى هذا الموضع، وإن شغّلت الملفَّ <code dir="ltr">mihrab</code> نفسَه فقد لا ترى شيئًا، أو رسالةً فيها '
          '<code dir="ltr">chrome-sandbox</code>. وإن ذكرت الرسالةُ <code dir="ltr">nosuid</code> فالقرصُ الذي '
          'فككتَه عليه يُسقط صلاحيّةَ <code dir="ltr">chrome-sandbox</code>، والأمرُ أدناه يصلحه. والأرشيفُ '
          'سليم: النظامُ يمنع وسيلةَ الحماية التي يعتمد عليها محراب، وبديلُها ملفٌّ لا يعمل إلّا إذا '
          'ملكه المدير (<span dir="ltr">root</span>). فيُفكّ بصلاحيّة المدير:</p>'
          # ‏[T154] خطواتٌ مرقّمة: على الهاتف كانت فقرةً واحدةً طويلة يضيع فيها القارئُ بين الأمر وما قبله.
          '<ol class="dl-steps">'
          '<li>تحقّق من بصمة الأرشيف: هي في سطره بقائمة الملفّات أعلاه، وأمرُ التحقّق في «تحقّق ممّا نزّلت» أدناه، فضع فيه '
          'اسمَ الأرشيف بدلَ اسم المثال.</li>'
          '<li>تأكّد أنّه في مجلّد <b>التنزيلات</b> (الأمرُ يبحث عنه هناك)، فإن نزّلتَه في غيره فانقله إليه. '
          'وأغلق محرابًا إن كان مفتوحًا. <b>وإن كنت تحدّث</b> ووضعتَ ملفّاتٍ لك داخل <code dir="ltr">/opt/mihrab</code> '
          '<b>فانقلها إلى مجلّدك الشخصيّ قبل الأمر</b>: يُحذف المجلّدُ كلُّه ويوضع الجديدُ مكانَه.</li>'
          '<li>افتح <b>الطرفيّة</b> (<b dir="ltr">Ctrl+Alt+T</b>)، والصِق هذا (<b dir="ltr">Ctrl+Shift+V</b>، '
          'أو انقر باليمين ← <b>لصق</b>)، ثمّ اضغط <b>Enter</b> واكتب كلمةَ مرور حسابك حين تُطلب (لا تظهر وأنت '
          'تكتبها، وهذا طبيعيّ):'
          '<pre><code dir="ltr">' + _tar_opt_install() + '</code></pre>'
          'يعمل صامتًا ثوانيَ وهو يفكّ الأرشيف، ثمّ يعود سطرُ الكتابة: هكذا تعرف أنّه انتهى.</li>'
          '<li>شغّله، الآنَ وكلّما أردته:'
          '<pre><code dir="ltr">' + _cmd_lines([TAR_OPT_RUN]) + '</code></pre></li>'
          '</ol>'
          '<p>والأمرُ نفسُه للإصدار الأحدث: يضع الجديدَ مكانَ القديم، وإعداداتُك في '
          '<code dir="ltr">~/.config/Mihrab</code> لا تُمسّ.</p>'
          # ‏[T150] العلاجُ الثالث بعد /opt لا قبله: إذنٌ لمسارٍ يكتب فيه المستخدم، والثمنُ يُقال هنا كما تقوله الأداة.
          '<p><b>أو أبقِه حيث فككتَه</b> على أوبنتو 24.04: في مجلّد الأرشيف أداةٌ '
          '<code dir="ltr">mihrab-sandbox-fix</code> تكتب لمحراب في ذلك المجلّد ملفَّ AppArmor يسمح له بوسيلة '
          'الحماية التي يعتمد عليها. افتح الطرفيّة في المجلّد (انقر بالزرّ الأيمن في فراغٍ منه ثمّ '
          '<b>افتح في الطرفيّة</b>) وشغّلها، واكتب كلمةَ مرور حسابك حين تُطلب:'
          '<pre><code dir="ltr">' + _cmd_lines([TAR_FIX_RUN]) + '</code></pre>'
          'ثمّ افتحه من قائمة التطبيقات، فالأداةُ تضعه فيها، أو شغّله بـ<code dir="ltr">./bin/mihrab</code>. والإذنُ لهذا المسار لا لمحراب نفسِه: ما وُضع مكانَه بعدُ ناله، وما يشغّله محرابٌ (كطرفيّته '
          'وإضافاته) يناله كذلك، كما كان لكلّ برنامجٍ على أوبنتو 22.04. '
          'وقبل نقل المجلّد أزِل إذنَه ومدخلَه في القائمة بأمر الإزالة في «إزالة التثبيت ← النسخةُ المحمولة» أدناه، ثمّ شغّلها من مكانه الجديد.</p>'
          '<p>وللإصدار الأحدث أغلق محرابًا، ثمّ شغّل هذا من المجلّد نفسِه، وضع اسمَ الأرشيف الجديد في التنزيلات مكانَ '
          '<code dir="ltr">NEW-ARCHIVE.tar.gz</code>. فيحلّ الجديدُ محلَّ القديم ويبقى الإذن:'
          '<pre><code dir="ltr">' + _cmd_lines([TAR_FIX_UPDATE]) + '</code></pre>'
          'أمّا فكُّه بالفأرة فيضعه في مجلّدٍ جديدٍ باسم الإصدار: أزِل إذنَ القديم، ثمّ شغّل الأداةَ في الجديد.</p>'
          # أرشيفٌ بلا مجلّدٍ في أعلاه: فكُّ الجديد «مكانَه» يضع بجانب ملفّاته مجلّدًا.
          '<p>والأرشيفُ إلى الإصدار 1.143.18660 كان بلا مجلّدٍ في داخله، وما بعده مجلّدٌ واحدٌ '
          '<code dir="ltr">mihrab-linux-x64</code>. فإن كنت تحدّث منه فلا تعمل بما في «اقرأني.txt» الذي فيه، بل افعل هذا '
          'بدلَ ما سبق:</p><ul>'
          '<li><b>إن كان في <code dir="ltr">/opt</code>:</b> استعمل أمرَ <code dir="ltr">/opt</code> الذي في هذه الصفحة.</li>'
          '<li><b>إن كان في مجلّدٍ فككتَه بحسابك:</b> إن كنت شغّلتَ فيه الأداةَ فأزِل إذنَه أوّلًا بأمر الإزالة في '
          '«إزالة التثبيت ← النسخةُ المحمولة» أدناه. ثمّ فُكَّ الجديدَ خارج مجلّد القديم وشغّله من مجلّده، وشغّل الأداةَ فيه إن احتجتَها. '
          'ثمّ احذف ملفّاتِ القديم.</li></ul>'
          '<p>وإعداداتُك لا تُمسّ.</p>'
          # ‏[T152] منعُ النواة بغير AppArmor: لا ملفَّ يسمح، فنسخةٌ للمدير من المساعد، وتُعاد مع كلّ إصدار.
          '<p>وعلى نظامٍ آخر تقول فيه رسالةُ <code dir="ltr">bin/mihrab</code> «نظامُك يمنع» تضع الأداةُ نفسُها '
          'بدلَ ذلك نسخةً من <code dir="ltr">chrome-sandbox</code> يملكها المدير في '
          '<code dir="ltr">/usr/local/lib/mihrab</code>. فهناك شغّلها ثانيةً بعد كلّ إصدارٍ أحدث، ولا تصلح في '
          'مسارٍ فيه مسافة. وقبل حذف المجلّد أو نقله شغّل أمرَ الإزالة نفسَه: يحذف النسخة.</p>'
          '</div></details></section>'

        + '<section class="section dl-verify" id="verify"><h2>تحقّق ممّا نزّلت</h2>'
          '<p class="sub">شغّل أمرَ نظامك في مجلّد التنزيل قبل التثبيت، ثمّ انسخ بصمةَ الملفّ من القائمة '
          'أعلاه وقارِنها بالناتج. ولا فرقَ بين الأحرف الكبيرة والصغيرة. وإن نزّلتَ غيرَ الملفّ المذكور في الأمر فضع اسمَه مكانَه.</p>'
          '%s'
          '<p>وما سنوقّعه حين يبدأ التوقيع، ومن يوقّعه، وكيف تتحقّق منه في <a href="../code-signing-policy/">'
          'سياسة توقيع الشيفرة <span lang="en" dir="ltr">(Code signing policy)</span></a>.</p>'
          '</section>' % _verify_snippet()

        + '<section class="section"><h2>المتطلّبات</h2>'
          '<dl class="dl-req">%s</dl></section>' % reqs

        # ── «إزالةُ التثبيت» [SIGN-05] ──
        # شرطُ SignPath: ما له مثبِّتٌ له مزيل. والمزيلُ يحذف مجلّدَ التطبيق وحده، فإعداداتُك
        # وامتداداتُك تبقى — وهذا ما يريده من يعيد التثبيت، ويفاجئ من يظنّ أنّه أزال كلَّ شيء.
        # فالصفحةُ تقول أين تبقى. والأسماءُ من `product-overrides/product.json`: ‏`nameShort` (مجلّدُ
        # الإعدادات)، و`dataFolderName` (الامتدادات)، و`nameLong` (‏`.app` ماك)، و`applicationName`
        # (حزمةُ لينكس)، و`win32NameVersion` مع « (User)» (اسمُه في قائمة تطبيقات ويندوز: يضيفها بناءُ
        # المنبع لمثبِّت المستخدم، والاسمُ العربيّ لم يصل إليها بعد — مؤجَّلٌ من INS-01). ويقارنها
        # حارسُ [SIGN-05] به صفًّا صفًّا. والنسخةُ المحمولةُ بلا مجلّد `data` فبياناتُها حيث بياناتُ المثبَّتة.
        # و`.vscode-oss-shared` (‏`sharedDataFolderName`) اسمٌ من Code - OSS نفسِه لم يغيّره أحدٌ في
        # السلسلة، فيكتب فيه كلُّ محرّرٍ مبنيٍّ عليه: لا يُطلب حذفُه مطلقًا.
        + '<section class="section dl-uninstall"><h2>إزالة التثبيت</h2>'
          '<p class="sub">المزيلُ يحذف محرابًا نفسَه ولا يحذف إعداداتِك وإضافاتِك: تبقى لتجدها إن '
          'أعدتَ التثبيت. ولحذفها احذف مجلّدَيها بعد الإزالة.</p>'
          '<details class="dl-os"><summary>ويندوز</summary><div><p>افتح <b>الإعدادات ← التطبيقات ← التطبيقات المثبّتة</b> (في ويندوز 10: '
          '«التطبيقات والميزات»)، وابحث عن <code dir="ltr">Mihrab (User)</code>، ثمّ افتح قائمةَ النقاط الثلاث بجانبه واختر «إلغاء التثبيت». '
          'والإعداداتُ في <code dir="ltr">%APPDATA%\\Mihrab</code>، والإضافاتُ في '
          '<code dir="ltr">%USERPROFILE%\\.mihrab</code>: الصق المسارَ في شريط عنوان المستكشف.</p></div></details>'
          '<details class="dl-os"><summary>ماك</summary><div><p>انقل <code>محراب.app</code> إلى سلّة المهملات. والإعداداتُ في '
          '<code dir="ltr">~/Library/Application Support/Mihrab</code>، والإضافاتُ في '
          '<code dir="ltr">~/.mihrab</code>.</p></div></details>'
          '<details class="dl-os"><summary>لينكس</summary><div><p>أزِله بمدير الحزم (<code dir="ltr">sudo apt remove mihrab</code> أو '
          '<code dir="ltr">sudo dnf remove mihrab</code>). والإعداداتُ في '
          '<code dir="ltr">~/.config/Mihrab</code>، والإضافاتُ في <code dir="ltr">~/.mihrab</code>.</p></div></details>'
          '<details class="dl-os"><summary>النسخةُ المحمولة</summary><div><p>حزمةُ <code>zip</code> لويندوز بلا مزيل: احذف مجلّدَها. وأرشيفُ '
          # والأمرُ في `pre` لا `code` داخل الجملة: على الضيّق كان يتفرّق بين الأسطر بترتيبٍ يقلبه اتّجاهُ النصّ.
          '<code>tar.gz</code> الذي وضعتَه في <code dir="ltr">/opt</code> يُحذف بالمدير:</p>'
          '<pre><code dir="ltr">sudo rm -r /opt/mihrab</code></pre>'
          # ‏[T150] وما أبقيتَه حيث فككتَه بالأداة: إذنُها قبل حذف المجلّد (وبعده بـ--list ثمّ --remove ومسارِه).
          '<p>وما أبقيتَه حيث فككتَه بـ<code dir="ltr">mihrab-sandbox-fix</code> أزِل إذنَه ومدخلَه في قائمة التطبيقات قبل حذف مجلّده، من '
          'الطرفيّة في ذلك المجلّد:</p>'
          '<pre><code dir="ltr">' + _cmd_lines([TAR_FIX_REMOVE]) + '</code></pre>'
          '<p>وإن حذفتَه قبلها فاعرض المساراتِ التي لها إذنٌ بالأداة من نسخةٍ أخرى من الأرشيف (نزّله وفُكَّه في أيّ مجلّد)، ثمّ أزِل كلًّا بمساره بين '
          'علامتَي تنصيص:</p>'
          '<pre><code dir="ltr">' + _cmd_lines([TAR_FIX_LIST, TAR_FIX_REMOVE + ' "/المسار/القديم/mihrab"']) + '</code></pre>'
          '<p>وإعداداتُهما وإضافاتُهما في المواضع نفسِها أعلاه.</p></div></details>'
          '<p class="dl-shared"><b>انتبه:</b> في مجلّد المستخدم أيضًا <code dir="ltr">.vscode-oss-shared</code> '
          '(<code dir="ltr">%USERPROFILE%\\.vscode-oss-shared</code> على ويندوز، و'
          '<code dir="ltr">~/.vscode-oss-shared</code> على ماك ولينكس)، يكتب فيه كلُّ محرّرٍ مبنيٍّ على '
          'Code - OSS، ومنها VSCodium. لا تحذفه إن بقي على جهازك محرّرٌ منها.</p></section>'

        # ── «الخصوصيّة» [PRIV-PAGE] ──
        # خلاصةٌ تحيل إلى `/privacy/`، وأسماءُ الاتّصالات من network.json نفسِه لا منسوخة: النصُّ السابق
        # هنا ذكر المحدِّثَ وحده وقال «ولا يُرسِل عنك شيئًا»، وكلُّ اتّصالٍ يكشف عنوانَ IP ورقمَ الإصدار.
        + '<section class="section"><h2>الخصوصيّة</h2>'
          '<p>محرابٌ لا يرسل قياسَ استعمالٍ ولا تقاريرَ أعطال: بناؤه بلا عناوينها. وما نعرفه ممّا يتّصل دون أن '
          'تطلب: %s؛ وبعد إذنك: %s. ولكلٍّ منها ما يوقفه. %s وما يُرسَل في كلٍّ منها وإلى من، وما قسناه من '
          'ذلك، في <a href="../privacy/">صفحة الخصوصيّة</a>.</p>'
          '</section>' % (html.escape("، و".join(privacy_titles("automatic"))),
                          html.escape("، و".join(privacy_titles("after_consent"))),
                          html.escape(NETWORK["every_connection"]))

        + '</main>'
        + data_island("site-platforms", SITE["platforms"])
        + data_island("baked-releases", RELEASES)
    )
    return page_shell(
        "نزِّل محراب", body, "..",
        "نزِّل محراب — محرّرُ الأكواد العربيّ. ويندوز ولينكس وmacOS، مجّانيٌّ ومفتوحُ المصدر.",
        active="download", canon_path="download/",
        with_search=False, extra_js=("site.js",), drawer=False)


# ═════════════════════ صفحة الاختصارات ═════════════════════
def build_keyboard_page():
    """أهمُّ صفحةٍ في الموقع: بديلُ المنبع لها ملفُّ PDF إنجليزيٌّ وLTR معًا.

    ترتيبُ الأعمدة: الوصفُ العربيّ يمينًا لأنّ المستخدم يبحث بالمعنى («أريد تقسيم
    المحرّر») لا بالمفتاح؛ ثمّ الاختصارُ معزولًا في الوسط؛ ثمّ معرّفُ الأمر اللاتينيّ
    باهتًا — يحتاجه من يحرّر `keybindings.json` ولا يزاحم القارئ العابر.
    """
    with open(os.path.join(DATA, "keybindings.json"), encoding="utf-8") as f:
        data = json.load(f)

    out = []
    for group in data["groups"]:
        rows = []
        for e in group["items"]:
            win, mac = e["win"], e.get("mac") or e["win"]
            # ⚠️ **الملاحظةُ في حقلها لا في اسم الأمر.** «فتح ملفّ — وعلى ماك المكتبيّ
            # الأمرُ «فتح…» (workbench.action.files.openFileFolder) يفتح…» جعل الصفَّ
            # ‎5‎ أسطرٍ على ‎1280‎ (والبقيّةُ سطران)، والمعرّفُ اللاتينيُّ داخل النصّ
            # كلمةٌ لا تنكسر فرفع أدنى عرضِ العمود الأوّل إلى ‎292‎: الجدولُ ‎801‎ في
            # حاويةٍ ‎676‎ وعمودُ المعرّف مقصوصٌ في ‎12‎ صفًّا من ‎13‎ (قِيس على الحيّ،
            # الجولة ‎16‎). فالاسمُ قصيرٌ يُمسَح بالعين، والملاحظةُ سطرٌ باهتٌ تحته
            # يُبحَث فيه ولا يُقرأ في نتيجة الالتقاط.
            note = e.get("note") or ""
            search = " ".join([e["ar"], note, e["id"], win, mac])
            # ⚠️ **بترتيب `chordFromEvent` في docs.js** (‏Ctrl، Cmd، Shift، Alt، ثمّ المفتاح).
            # الالتقاطُ يقارن السلسلةَ حرفًا بحرف، و«Shift+Alt+Cmd+C» كما كُتبت في
            # البيانات لا تطابق «Cmd+Shift+Alt+C» كما يبنيها الحدث — فثلاثةُ اختصاراتِ ماك
            # كانت تُلتقَط «لا أمرَ معروفًا» والصفُّ أمام الزائر (الجولة ‎16‎). يُقنَّن ما
            # يُقارَن لا ما يُعرَض. يحرسه [CAP-01].
            # و«—» علامةُ «بلا اختصار» في البيانات لا ضغطة: كانت تُكتب في `data-chords`
            # فيطابقها محرفٌ مطبوعٌ واحد، وتغذّي رحلةَ [CAP-03] ضغطةً وهميّة.
            chords = "|".join(sorted({_canon_chord(c) for c in (win, mac) if c.strip() != "—"}))
            name = '<span class="cmd-name">%s</span>' % html.escape(e["ar"])
            if note:
                # ‏`kbd-note` لا `note`: الأخيرُ صندوقُ تنبيهٍ في التوثيق (خلفيّةٌ وحدٌّ وحشو).
                name += '<small class="kbd-note">%s</small>' % html.escape(note)
            rows.append(
                '<tr data-search="%s" data-chords="%s">'
                '<td>%s</td>'
                '<td class="k"><span class="keys" data-platform="win">%s</span>'
                '<span class="keys" data-platform="mac" hidden>%s</span></td>'
                '<td class="id"><code>%s</code></td></tr>'
                # ⚠️ والمعرّفُ يقبل الكسرَ بعد النقطة: بلا فرصةِ كسرٍ يكون أدنى عرضِ عموده
                # عرضَه كلَّه (‏323 لـ`newUntitledFile`) ومعه عمودُ الاختصار (لا يلتفّ)،
                # فلا يبقى لاسم الأمر وملاحظته إلّا ‎132‎ من ‎676‎ على ‎1280‎ (قِيس محلّيًّا:
                # ‎8‎ أسطر). `<wbr>` لا يُستعمَل إلّا عند الضيق ولا يدخل النصَّ المنسوخ.
                % (html.escape(search), html.escape(chords), name,
                   _chord_inner(win), _chord_inner(mac),
                   html.escape(e["id"]).replace(".", ".<wbr>")))
        out.append(
            '<section class="kbd-section"><h2 id="%s">%s</h2>'
            # ⚠️ `data-kbd-table` ليس زينة: docs.js يبحث عنه ليقرّر أنّه في صفحة
            # الاختصارات، وبدونه يخرج مبكّرًا فيموت مبدِّلُ النظام والترشيحُ
            # و«التقط اختصارًا» معًا — بصمتٍ تامّ، والصفحةُ تبدو سليمة.
            '<div class="table-wrap"><table class="kbd-table" data-kbd-table>'
            '<thead><tr><th>الأمر</th><th>الاختصار</th><th>معرّف الأمر</th></tr></thead>'
            '<tbody>%s</tbody></table></div></section>'
            % (html.escape(group["id"]), html.escape(group["title"]), "".join(rows)))

    toolbar = (
        '<div class="kbd-toolbar">'
        '<div class="grow"><input type="search" id="kbd-filter" '
        'placeholder="رشِّح بالأمر أو بالمفتاح…" aria-label="ترشيح الاختصارات" aria-keyshortcuts="/">'
        '<kbd class="search-key" aria-hidden="true">/</kbd></div>'
        '<div class="seg" role="group" aria-label="النظام">'
        '<button type="button" data-platform="win" aria-pressed="true">ويندوز / لينكس</button>'
        '<button type="button" data-platform="mac" aria-pressed="false">macOS</button>'
        '</div>'
        '<button class="icon-btn" id="capture-btn" type="button">التقط اختصارًا</button>'
        '<button class="icon-btn print-btn" type="button">اطبع البطاقة</button>'
        '</div>'
        '<div class="capture-box" hidden>'
        '<input type="text" id="capture-field" placeholder="اضغط الاختصار الآن…" '
        'aria-label="التقاط اختصار">'
        '<div class="result dim">سيظهر الأمرُ المطابق هنا.</div></div>'
        '<p class="no-results" hidden>لا اختصارَ يطابق ما كتبت.</p>'
        # ما يُنطَق عند الترشيح — انظر `kbdWord` في docs.js.
        '<div class="sr-only kbd-status" role="status" aria-live="polite"></div>'
    )
    return toolbar + "".join(out), [
        (2, g["id"], g["title"]) for g in data["groups"]]


# ترتيبُ المعدِّلات كما يبنيه `chordFromEvent` في docs.js — والحارسُ [CAP-01] يقرأه من هناك.
_MOD_ORDER = ("Ctrl", "Cmd", "Shift", "Alt")


def _canon_chord(chord):
    """‏«Shift+Alt+Cmd+C» ⇒ «Cmd+Shift+Alt+C»؛ والمتتابعُ («Ctrl+K Ctrl+O») ضغطةً ضغطة."""
    out = []
    for press in chord.split(" "):
        parts = [p.strip() for p in press.split("+") if p.strip()]
        if not parts:
            continue
        mods, key = parts[:-1], parts[-1]
        out.append("+".join([m for m in _MOD_ORDER if m in mods]
                            + [m for m in mods if m not in _MOD_ORDER] + [key]))
    return " ".join(out)
