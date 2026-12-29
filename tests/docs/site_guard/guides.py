# -*- coding: utf-8 -*-
"""الدليلان وروابطُ الموقع الداخليّة وما يُرسَم من Markdown وصورُه وفيديوه [DEV-01] [DSN-01] [DSN-02] [DSN-04] [LNK-01] [MD-01] [IMG-01] [MEDIA-01] [DSN-07] [DSN-08].

للموقع دليلان: التوثيقُ على الجذر، ودليلُ المساهم تحت `/dev/`، ولكلٍّ فهرسُ بحثه يختاره `docs.js`
من `data-index` على `<body>`. وعطوبُ هذا كلِّه لا ترمي خطأً: فهرسٌ خاطئٌ يُرجع نتائجَ الدليل الآخر،
ورابطٌ بعمقٍ خاطئٍ يقود إلى ‎404‎، والصفحةُ تبدو سليمة. فيُقاس المخرَجُ كما يراه المتصفّح، ولا
يُستورَد المولِّد: قيمةٌ تُرخى هناك تظهر هنا.
"""
import html as _html
import json
import posixpath
import re
import shutil
import subprocess
import tempfile
from urllib.parse import unquote

from .core import *  # noqa: F401,F403
from .release import _all, _text

TAGS = {
    "DEV-01": "صفحةً تبحث في فهرس الدليل الآخر أو في فهرسٍ غائب، أو «لا نتائج» لا تدلّ على الدليل الآخر باسمه، أو نتيجةَ بحثٍ إلى صفحةٍ غائبة أو في الدليل الخطأ، أو صفحةً في `site/dev/` بلا نتيجة، أو بابًا غائبًا عن الصفحة الأولى، أو ترويسةً أو تذييلًا بلا رابط دليل المساهم، أو تذييلَ صفحة مساهمٍ يقود إلى التوثيق، أو قائمةً بلا رابطَي الدليلين، أو رابطًا خارجيًّا في متن دليل المساهم بلا علامة «موقعٌ آخر»",
    "DSN-01": "صفحةً بلا قائمةٍ على الهاتف، أو متنًا يبقى في التبويب خلف القائمة المفتوحة، أو قائمةً لا يُغلقها زرُّها أو تبقى روابطُها في التبويب وهي مغلقة، أو قائمةً تبقى مفتوحةً وقد اتّسعت النافذة، أو تُفتح ولا تُرى أو تحت حاجبها أو والصفحةُ الحاليّةُ خارجها، أو زرَّ ترويسةٍ ميّتًا بلا جافاسكربت، أو زرَّ سمةٍ اسمُه الحالةُ لا الوجهة، أو سمةً اختيرت ولا تُحفظ، أو لونَ سمةٍ يختلف بين نسخه (ومنها شريطُ المتصفّح)، أو تباينًا دون ‎4.5‎، أو زرَّ «نزِّل» بلا خطٍّ سفليٍّ يُرى في صفحة التنزيل، أو عنوانًا بغير خطّ العناوين أو بلاتينيّةٍ من وزنٍ آخر",
    "DSN-02": "مقالًا بلا وصفٍ تحت عنوانه، أو سابقًا وتاليًا بغير ترتيب عمود التنقّل، أو «في هذه الصفحة» مطويًّا (‏‎1200px‎ فأقلّ) بغير أقسام العمود أو ظاهرًا معه أو غائبَين معًا، أو قسمًا مقروءًا لا يُعلَّم فيها أو يُعلَّم غيرُه أو يُعلَّم مخفيٌّ، أو صفحةً في فهرس دليلها بلا وصف، أو جدولًا يُقصّ على الهاتف أو خليّةً فيه بلا اسم عمودها ظاهرًا، أو بابًا في فهرسٍ يعود إليه لا إلى الدليل الآخر، أو اختصارًا في متن صفحة الاختصارات يختفي، أو زرَّ نظامٍ لا يبدّل اختصاراتِ الجدول، أو اختصارًا من ضغطتين ثانيتُه قبل أولاه",
    "DSN-04": "صفحةَ توثيقٍ بلا زرِّ بحثٍ في ترويستها أو بلا نافذته أو بنافذتين، أو زرَّ بحثٍ مخفيًّا على عرضٍ أو ظاهرًا بلا جافاسكربت أو يقصّ اسمَه وسطَ كلمةٍ أو يتبع ارتفاعُه خطَّه، أو أزرارَ ترويسةٍ دون ‎40‎، أو نتيجةً إلى مرساةٍ غائبة أو قسمًا بلا نتيجة، أو مقتطفًا فيه رمزُ HTML، أو نافذةً لا يفتحها زرٌّ أو تُفتح فوق القائمة أو لا تعيد البؤرةَ أو تمحو السؤال، أو كلمةً في نصّ قسمٍ لا تقود إليه، أو قائمةً مُرِّرت ولا شيءَ يقول إنّ فوقها بقيّة",
    "LNK-01": "رابطًا نسبيًّا أو سكربتًا أو صورةً أو ورقةً في أيّ صفحةٍ لا يجد هدفَه في المخرَج، أو مرساةً (‏`#…`) لا عنوانَ بها في صفحتها، أو رابطًا من جذر النطاق، أو حرفَ تحكّمٍ في صفحة",
    "MD-01": "تعليقَ HTML ظاهرًا نصًّا في صفحة، أو قائمةً مرقّمةً قطعتها كتلةُ كودٍ أو فقرة، أو معرِّفًا مكرَّرًا في صفحة، أو شفرةَ ألف من اليسار",
    "MEDIA-01": "فيديو بلا `controls` أو يبدأ وحدَه أو يُجلَب مع الصفحة، أو بلا غلافه أو بغلافٍ فوق ‎400‎ كيلوبايت أو بلا ترجمةٍ نصّيّةٍ عربيّةٍ مفعَّلة، أو مصدرًا ليس من `media.lock.json`، أو ملفًّا في المخرَج غيرَ ما بُصم في القفل أو فوق ‎20‎ ميغابايت أو بترميزٍ غيرِ H.264 أو بأبعادٍ أو مدّةٍ أو صوتٍ غيرِ ما في القفل أو بلا faststart، أو فيديو في القفل لا تعرضه صفحة، أو ملفًّا غريبًا في `assets/video/`",
    "IMG-01": "صورةً بلا وصفٍ أو بلا عرضٍ وارتفاع، أو صورةَ متنٍ أبعادُها غيرُ أبعاد ملفّها أو تُحمَّل قبل أن يقترب منها القارئ، أو ملفًّا في `assets/media/` ليس PNG أو في `assets/shots/` ليس WebP، أو أكبرَ من ‎400‎ كيلوبايت أو لا تعرضه صفحة",
    "DSN-07": "لقطةً في التوثيق بلا نظيرتها في السمة الأخرى أو تظهر بغير سمة الصفحة، أو صفحةً فيها صورٌ بلا `media.js` أو تحمّله بلا صورة، أو زرَّ تكبيرٍ يظهر والصورةُ بحجمها أو بلا جافاسكربت، أو يفتح غيرَ صورته أو من غير أوّلها أو لا تعود البؤرةُ إليه، أو رقمًا على صورةٍ لا يضيء ناحيتَه أو يغيب حين تُكبَّر، أو صفحةً تنتقل تحت الفأرة أو مؤشّرًا ساكنًا فتضيء ناحيةٌ أخرى، أو صورةً تبقى خلف الترويسة حين تضيء ناحيتُها، أو نمطًا للصور يصيب غيرَها، أو زرَّ التكبير في فهرس البحث، أو خطوةً بلا رقمها أو لا تجاور صورتَها حيث يتّسع العرض",
    "DSN-08": "فيديو في التوثيق لا يُشغَّل من زرّ غلافه أو يحجبه الزرُّ بعد التشغيل، أو بلا أزرار المتصفّح لمن لا جافاسكربت عنده، أو جملةً في نصّه لا تنتقل إلى وقتها أو لا تُعلَّم حين تُقال، أو قائمةً لا تلحق ما يُقال أو تُشدّ من يد من يتصفّحها، أو ترجمةً فوق الفيديو تغطّي زرَّ المفتاح أو لا تُطفأ، أو شريطَ ترجمةٍ لا يكتب ما يُقال أو يُرى فارغًا، أو تشغيلًا أو تدويرَ هاتفٍ لا يُري الفيديو وشريطَه معًا، أو صفحةً تنتقل بلا حاجةٍ والفيديو يعمل، أو نصًّا يُقصّ على الورق، أو وقتَ جملةٍ في فهرس البحث",
}

_BODY = re.compile(r"<body\b([^>]*)>")
_ATTR = re.compile(r'\b(data-[a-z-]+)="([^"]*)"')
# وما تحمّله الصفحةُ كما تربطه: سكربتٌ بعمقٍ خاطئ يُطفئ البحثَ والدرجَ والروابطُ سليمة.
_HREF = re.compile(r'<(?:a|link)\b[^>]*\bhref="([^"]*)"|<(?:script|img)\b[^>]*\bsrc="([^"]*)"')
# حروفُ التحكّم ما عدا الجدولةَ والسطرَ الجديد: لا تُرى في المتصفّح، وتُرى مربّعاتٍ عند الزائر.
_CTRL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f]")
# ما ليس ملفًّا في المخرَج: أصلٌ آخر، أو بريد، أو مرساةٌ في الصفحة نفسِها (تُقاس مرساتُها وحدَها).
_FOREIGN = re.compile(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", re.I)
_ID = re.compile(r'(?<![\w-])id="([^"]*)"')   # لا `data-id` ولا `aria-…-id`
_IDS = {}


def _ids(rel):
    """معرِّفاتُ صفحةٍ في المخرَج (مرساةُ رابطٍ تقع على أحدها)، مخزّنةً لكلّ صفحة."""
    if rel not in _IDS:
        _IDS[rel] = set(_html.unescape(x) for x in _ID.findall(read(rel)))
    return _IDS[rel]


def _frag_ok(rel, frag):
    """المرساةُ عنوانٌ في الصفحة الهدف؛ ومرساةٌ إلى ملفٍّ ليس صفحةً لا تُقاس."""
    if not frag or not rel.endswith(".html"):
        return True
    return unquote(_html.unescape(frag)) in _ids(rel)


def _pages():
    """كلُّ صفحة HTML في المخرَج، مسارًا نسبيًّا بشرطةٍ أماميّة، بترتيبٍ ثابت."""
    out = []
    for dp, dn, fn in os.walk(OUT):
        dn.sort()
        for f in sorted(fn):
            if f.endswith(".html"):
                out.append(os.path.relpath(os.path.join(dp, f), OUT).replace(os.sep, "/"))
    return out


def _target(page, href):
    """مسارُ هدف الرابط من جذر المخرَج كما يحلّه المتصفّح، أو None إن خرج منه."""
    path = href.split("#", 1)[0].split("?", 1)[0]
    joined = posixpath.normpath(posixpath.join(posixpath.dirname(page), path))
    if joined == ".." or joined.startswith("../"):
        return None
    if path.endswith("/") or path in ("", ".", ".."):
        joined = posixpath.join(joined, "index.html") if joined != "." else "index.html"
    return joined


def _exists(rel):
    full = os.path.join(OUT, *rel.split("/"))
    return os.path.isfile(full) or os.path.isfile(os.path.join(full, "index.html"))


def s46_dev01_guides(c):
    # ── [DEV-01] كلُّ صفحةٍ تبحث في فهرس دليلها، وكلُّ نتيجةٍ تقود إلى صفحةٍ في دليلها ──
    for page in _pages():
        src = read(page)
        m = _BODY.search(src)
        attrs = dict(_ATTR.findall(m.group(1))) if m else {}
        base = attrs.get("data-base")
        # صفحةُ ‎404‎ تُخدَم من أيّ مسار، فأصلُها مطلقٌ لا نسبيّ: لا يُحلّ من موضع ملفّها.
        if base is None or _FOREIGN.match(base):
            continue
        index = attrs.get("data-index")
        if not index:
            bad("[DEV-01] %s بلا `data-index` — البحثُ فيها يجلب فهرسًا لم يختره أحد" % page)
            continue
        in_dev = page.startswith("dev/")
        want = "dev/search-index.json" if in_dev else "search-index.json"
        if index != want:
            bad("[DEV-01] %s تبحث في فهرس الدليل الآخر: ‏`%s` لا `%s`" % (page, index, want))
        # و«لا نتائج» تدلّ على الدليل **الآخر** باسمه: رابطٌ إلى الدليل نفسه يعيد الزائرَ حيث بدأ.
        other = "docs/" if in_dev else "dev/"
        if attrs.get("data-other") != other or not attrs.get("data-other-name", "").strip():
            bad("[DEV-01] %s: «لا نتائج» لا تدلّ على الدليل الآخر — ‏`data-other`=%r والمنتظَر %r، و`data-other-name`=%r"
                % (page, attrs.get("data-other"), other, attrs.get("data-other-name")))
        # والترويسةُ في كلّ صفحةٍ بأصلٍ نسبيّ: غيابُها عطبٌ لا تخطٍّ (ترتيبُ السمات لا يُسقط الفحص).
        links = re.search(r'<nav\b[^>]*\bclass="site-links"[^>]*>(.*?)</nav>', src, re.S)
        if not links or not re.search(r'href="[^"]*/dev/"', links.group(1)):
            bad("[DEV-01] ترويسةٌ بلا رابط دليل المساهم: %s" % page)
        footer = re.search(r'<footer\b.*?</footer>', src, re.S)
        if not footer or not re.search(r'href="[^"]*/dev/"', footer.group(0)):
            bad("[DEV-01] تذييلٌ بلا رابط دليل المساهم: %s" % page)
        # وفي صفحات المساهم يبدأ عمودُ «ابدأ» في التذييل دليلَه هو، لا التوثيق.
        if in_dev and footer:
            start_col = re.search(r'<h4>ابدأ</h4><ul>(.*?)</ul>', footer.group(0), re.S)
            hrefs = re.findall(r'href="([^"]*)"', start_col.group(1)) if start_col else []
            if not hrefs or any("/dev/" not in h for h in hrefs):
                bad("[DEV-01] تذييلُ دليل المساهم يقود إلى التوثيق: %s ⇐ %s" % (page, hrefs))
        # ورابطا الدليلين في القائمة: تحت ‎900px‎ الطريقُ الوحيدُ من صفحة محتوى إلى الدليل الآخر.
        if 'id="site-nav"' in src:
            sw = re.search(r'<ul class="menu-site">(.*?)</ul>', src, re.S)
            # والسماتُ بأيّ ترتيب: وسمُ الرابط كاملًا أوّلًا، ثمّ `href` و`aria-current` منه.
            cur = [re.search(r'\bhref="([^"]*)"', t).group(1)
                   for t in re.findall(r'<a\b[^>]*>', sw.group(1)) if 'aria-current="true"' in t] if sw else []
            if not (sw and re.search(r'href="[^"]*/docs/"', sw.group(1))
                    and re.search(r'href="[^"]*/dev/"', sw.group(1))
                    and (not cur if page in ("index.html", "download/index.html")
                         else len(cur) == 1 and cur[0].endswith("/" + ("dev/" if in_dev else "docs/")))):
                bad("[DEV-01] رابطا الدليلين ناقصان في قائمة %s" % page)
        # وروابطُ متن دليل المساهم إلى أصلٍ آخر تحمل علامتَه (‏↗ ونصًّا مخفيًّا).
        if in_dev:
            main = re.search(r'<main class="content">(.*?)</main>', src, re.S)
            for a in re.findall(r'<a\b[^>]*\bhref="https?://[^"]*"[^>]*>.*?</a>', main.group(1) if main else "", re.S):
                if "↗" not in a or "sr-only" not in a:
                    bad("[DEV-01] رابطٌ خارجيّ بلا علامة «موقعٌ آخر» في %s: %s" % (page, a[:80]))
        for key in ("data-index", "data-other"):
            val = attrs.get(key)
            rel = _target(page, base + "/" + val) if val else None
            if rel is None or not _exists(rel):
                bad("[DEV-01] ‏`%s` في %s يشير إلى ما ليس في المخرَج: %s" % (key, page, attrs.get(key)))
    user = json.loads(read("search-index.json"))
    dev = json.loads(read("dev/search-index.json"))
    for name, entries, inside in (("search-index.json", user, False), ("dev/search-index.json", dev, True)):
        for e in entries:
            url = e.get("url", "")
            if url.startswith("dev/") != inside:
                bad("[DEV-01] نتيجةٌ في الدليل الخطأ: ‏%s في %s" % (url, name))
            elif not _exists(url.rstrip("/")):
                bad("[DEV-01] نتيجةُ بحثٍ إلى صفحةٍ غائبة: %s في %s" % (url, name))
    # وكلُّ صفحةٍ في `site/dev/` لها نتيجة: فهرسٌ يُكتب فارغًا أو تُسقَط منه صفحةٌ لا يرى ما قبله شيئًا.
    found = {e.get("url") for e in dev}
    for f in sorted(os.listdir(os.path.join(SITE, "dev"))):
        if f.endswith(".md") and "dev/%s/" % f[:-3] not in found:
            bad("[DEV-01] ‏site/dev/%s بلا نتيجةٍ في فهرس المساهم" % f)
    # والبابان في الصفحة الأولى. (ومدخلُ المساهم على الجوّال «ساهِم» في القائمة: روابطُ الموقع فيها [DSN-01].)
    home = read("index.html")
    doors = re.search(r'<div class="doors">(.*?)</div></section>', home, re.S)
    for href in ("./docs/", "./dev/"):
        if not doors or 'href="%s"' % href not in doors.group(1):
            bad("[DEV-01] بابٌ غائبٌ عن الصفحة الأولى: %s" % href)


def s56_dsn01_phone_menu(c):
    # ── [DSN-01] كلُّ صفحةٍ لها على الهاتف قائمة ──
    # روابطُ الترويسة تختفي هناك، فبلا الدرج لا يبقى إلّا «نزِّل». و‎404‎ مستثناة: أزرارُها في متنها
    # هي روابطُها كلُّها.
    for page in _pages():
        if page == "404.html":
            continue
        src = read(page)
        if 'id="nav-toggle"' not in src or 'id="site-nav"' not in src:
            bad("[DSN-01] %s بلا قائمةٍ على الهاتف (‏`nav-toggle` و`site-nav`)" % page)
        # والدرجُ خارج `.layout` يسبق المتن: `.drawer ~ main` في `setInert` لا يرى متنًا قبله، فيمضي
        # Tab خلف الحاجب.
        at = src.find('<nav class="site-nav"')
        if not (0 <= src.find('<div class="layout">') < at or 0 <= src.find('<div class="drawer"><nav class="site-nav"') < src.find("<main")):
            bad("[DSN-01] الدرجُ بعد المتن أو خارج `.drawer` في %s: لا يخمل المتنُ والقائمةُ مفتوحة" % page)
        btn = re.search(r'<button[^>]*id="theme-toggle"[^>]*>(.*?)</button>', src, re.S)
        if not (btn and 'class="sun"' in btn.group(1) and 'class="moon"' in btn.group(1) and "aria-label=" in btn.group(0)):
            bad("[DSN-01] زرُّ السمة في %s بلا أيقونتيه أو بلا اسم" % page)
        hidden = re.search(r"<noscript><style>([^<]*)\{display:none\}", src)
        if not hidden or not {".nav-toggle", ".theme-toggle"} <= set(hidden.group(1).split(",")):
            bad("[DSN-01] زرّا الترويسة ظاهران بلا جافاسكربت في %s ولا يفعلان شيئًا" % page)
    inert = re.search(r"function setInert\(.*?querySelectorAll\('([^']*)'\)", read("assets/docs.js"), re.S)
    if not inert or ".drawer ~ main" not in [x.strip() for x in inert.group(1).split(",")]:
        bad("[DSN-01] ‏`setInert` في `docs.js` لا يشمل المتنَ خلف `.drawer`: التبويبُ يمضي خلف الدرج المفتوح")
    # والزرُّ الذي يفتحها يُغلقها، ولا زرَّ إغلاقٍ غيرُه: ترويسةٌ خاملةٌ تحبس من لا Escape عنده.
    if inert and ".site-header" in inert.group(1):
        bad("[DSN-01] ‏`setInert` يُخمل الترويسةَ وفيها زرُّ «القائمة»: لا يُغلقها ما فتحها")
    # والمغلقةُ `visibility: hidden`: شفّافةً وحدَها يقع Tab بعد «القائمة» على روابطَ لا يراها أحد.
    for cls, want in (({"site-nav"}, "hidden"), ({"site-nav", "open"}, "visible")):
        got = c._css_get(c._rules, c._tokens, [("nav", cls, False, False)], "visibility", 360, raw=True)
        if got != want:
            bad("[DSN-01] ‏`visibility` للقائمة %s على الهاتف ‏`%s` لا `%s`" % ("المفتوحة" if "open" in cls else "المغلقة", got, want))
    # والمفتوحةُ تُرى، وفوق حاجبها: مجهولٌ في أحدهما قائمةٌ «مفتوحةٌ» لا يراها أحدٌ أو لا تُنقر.
    look = lambda tag, cls, prop: c._css_get(c._rules, c._tokens, [(tag, cls, False, False)], prop, 360, raw=True)
    if look("nav", {"site-nav", "open"}, "opacity") != "1":
        bad("[DSN-01] القائمةُ المفتوحةُ شفّافة: لا يراها من فتحها")
    layers = [int(look(t, {k}, "z-index") or 0) for t, k in (("div", "nav-scrim"), ("nav", "site-nav"), ("header", "site-header"))]
    if not layers[0] < layers[1] < layers[2]:
        bad("[DSN-01] ترتيبُ الحاجب والقائمة والترويسة %s: ما يُنقر لا يقع تحت الحاجب" % layers)
    # وروابطُ الموقع فيها حيث تُخفى من الترويسة وحدَها.
    for vw, want in ((360, "block"), (900, "block"), (901, "none")):
        got = c._css_get(c._rules, c._tokens, [("nav", {"site-nav"}, False, False), ("ul", {"menu-site"}, False, False)], "display", vw, raw=True)
        if got != want:
            bad("[DSN-01] روابطُ الموقع في القائمة على عرض %d ‏`%s` لا `%s`" % (vw, got, want))
    # والزرّان يظهران حيث يُعوَّل عليهما: «القائمة» تحت ‎900‎، وزرُّ السمة في الدرج تحت ‎560‎ حيث يُخفى أخوه.
    def shown(cls, vw, parent):
        path = [(parent[0], {parent[1]}, False, False), ("button", {"icon-btn", cls}, False, False)]
        return (c._css_get(c._rules, c._tokens, path, "display", vw, raw=True) or "inline-block") != "none"
    header, nav = ("header", "site-header"), ("nav", "site-nav")
    for vw, want in ((360, "block"), (900, "block"), (901, "none"), (1440, "none")):
        got = c._css_get(c._rules, c._tokens, [("div", {"drawer"}, False, False)], "display", vw, raw=True)
        if got != want:
            bad("[DSN-01] ‏`.drawer` على عرض %d ‏`%s` لا `%s`" % (vw, got, want))
    for vw in (360, 560, 561, 900):
        if not shown("nav-toggle", vw, header):
            bad("[DSN-01] زرُّ «القائمة» مخفيٌّ على عرض %d" % vw)
        if not (shown("theme-toggle", vw, header) or shown("nav-theme", vw, nav)):
            bad("[DSN-01] لا زرَّ سمةٍ على عرض %d: لا في الترويسة ولا في القائمة" % vw)


def s58_dsn02_docs_layout(c):
    # ── [DSN-02] المقالُ والفهرسان وجداولُ المحتوى ──
    # الترتيبُ من عمود التنقّل في الصفحة نفسِها لا من المولِّد: السابقُ والتالي يُحسبان منه، وخطأٌ فيهما رابطٌ
    # سليمٌ إلى صفحةٍ أخرى لا يراه فحصُ الروابط.
    text = lambda s: _html.unescape(re.sub(r"<[^>]+>", "", s)).strip()
    seen = {"docs/": 0, "dev/": 0}
    for page in _pages():
        src = read(page)
        nav = re.search(r'<nav class="site-nav"[^>]*>(.*?)</nav>', src, re.S)
        # الفهرسُ والجداولُ في كلّ صفحة، ومنها الخصوصيّةُ وسياسةُ التوقيع وليستا في عمود الدليل.
        wide = re.search(r'<nav class="site-toc"[^>]*>(.*?)</nav>', src, re.S)
        slim = re.search(r'<details class="toc-m">(.*?)</details>', src, re.S)
        cols = [re.findall(pat, m.group(1)) if m else [] for m, pat in (
            (wide, r'<li class="lvl-2"><a href="([^"]*)">'), (slim, r'<li><a href="([^"]*)">'))]
        if cols[0] != cols[1]:
            bad("[DSN-02] «في هذه الصفحة» على الهاتف في %s ‏%s لا %s كما في العمود" % (page, cols[1], cols[0]))
        # وجدولٌ من ثلاثة أعمدةٍ فأكثر يُخفى رأسُه على الهاتف، فتحمل كلُّ خليّةٍ بعد الأولى اسمَ عمودها.
        for tb in re.findall(r'<table class="stack">(.*?)</table>', src, re.S):
            heads = [text(h) for h in re.findall(r"<th>(.*?)</th>", tb, re.S)]
            for row in re.findall(r"<tr>(.*?)</tr>", tb.partition("<tbody>")[2], re.S) if len(heads) > 2 else ():
                tds = [_html.unescape(x) for x in re.findall(r'<td(?: data-l="([^"]*)")?>', row)]
                if tds != [""] + heads[1:]:
                    bad("[DSN-02] خليّةٌ بلا اسم عمودها على الهاتف في %s: %s لا %s" % (page, tds, heads))
                    break
        if '<div class="table-wrap"><table>' in src:
            bad("[DSN-02] جدولٌ في %s بلا `.stack`: يُقصّ على الهاتف" % page)
        cur = re.findall(r'<a href="([^"]*)" aria-current="page">', nav.group(1)) if nav else []
        if not cur:
            continue
        # صفحاتُ الدليل وحدَها: روابطُ الموقع قبل أوّل قسمٍ ليست منها.
        order = re.findall(r'<li><a href="([^"]*)"(?: aria-current="page")?>', nav.group(1).partition("<h2>")[2])
        at = order.index(cur[0])
        seen["dev/" if page.startswith("dev/") else "docs/"] += 1
        desc = re.search(r'<meta name="description" content="([^"]*)">', src)
        lede = re.search(r'</h1><p class="lede">(.*?)</p>', src, re.S)
        if not (lede and desc and text(lede.group(1)) == _html.unescape(desc.group(1)) != ""):
            bad("[DSN-02] %s بلا وصفها تحت العنوان" % page)
        pager = re.search(r'<nav class="pager"[^>]*>(.*?)</nav>', src, re.S)
        got = re.findall(r'<a rel="(\w+)" href="([^"]*)"><span>([^<]*)</span>', pager.group(1)) if pager else []
        want = [(k, order[i], name) for k, i, name in (("prev", at - 1, "السابق"), ("next", at + 1, "التالي")) if 0 <= i < len(order)]
        if got != want:
            bad("[DSN-02] السابقُ والتالي في %s ‏%s لا %s كما في عمود التنقّل" % (page, got, want))
    # والفهرسان: كلُّ صفحةٍ في عمود الدليل لها رابطٌ ووصف.
    for hub, n in seen.items():
        need(n > 1, "[DSN-02] %d صفحةً في دليل %s — تغيّر المخرَج، يُراجَع الحارس" % (n, hub))
        shelf = re.search(r'<div class="shelves">(.*?)</div>', read(hub + "index.html"), re.S)
        items = re.findall(r'<li><a href="[^"]*"><b>([^<]+)</b><span>([^<]*)</span></a></li>', shelf.group(1)) if shelf else []
        if len(items) != n or not all(d.strip() for _t, d in items):
            bad("[DSN-02] فهرسُ %s يعرض %d صفحةً من %d، أو صفحةً بلا وصف" % (hub, len(items), n))
        other = re.search(r'<div class="hub-other">.*?<a href="([^"]*)"', read(hub + "index.html"), re.S)
        there = "../dev/" if hub == "docs/" else "../docs/"
        if not other or other.group(1) != there:
            bad("[DSN-02] بابُ الدليل الآخر في %s إلى %r لا %s" % (hub, other and other.group(1), there))
    # والعمودُ والمطويُّ يتناوبان: أحدُهما ظاهرٌ على كلّ عرض، ولا يظهران معًا.
    show = lambda path, vw: (c._css_get(c._rules, c._tokens, path, "display", vw, raw=True) or "block") != "none"
    for vw in (360, 1200, 1201, 1440):
        both = [show([(t, {k}, False, False)], vw) for t, k in (("nav", "site-toc"), ("details", "toc-m"))]
        if both != [vw > 1200, vw <= 1200]:
            bad("[DSN-02] «في هذه الصفحة» على عرض %d: العمودُ %s والمطويُّ %s" % (vw, *("ظاهر" if x else "مخفيّ" for x in both)))
    for vw, want in ((360, "block"), (640, "block"), (641, None)):
        got = c._css_get(c._rules, c._tokens, [("table", {"stack"}, False, False), ("td", set(), False, False)], "display", vw, raw=True)
        if got != want:
            bad("[DSN-02] خليّةُ جدولِ المحتوى على عرض %d ‏`%s` لا `%s`" % (vw, got, want))
    # واسمُ العمود في `data-l` لا يُرى إلّا بهذه القاعدة، ورأسُ جدول العمودين يبقى لأنّ خلاياه بلا اسم.
    # ‏`_css_get` لا يطابق `[سمة]` ولا `:has`، فتُقرأ القاعدتان بنصّهما.
    rule = lambda sel: [d for m, x, d in c._rules if x.strip() == sel]
    if not any("attr(data-l)" in str(d) for d in rule(".stack [data-l]::before")):
        bad("[DSN-02] اسمُ العمود مكتوبٌ في الخليّة ولا يُعرَض: رأسُ الجدول مخفيٌّ على الهاتف وخلاياه بلا أسماء")
    # و«ثمّ» بين ضغطتين تُقرأ من اليمين: بلا هذه القاعدة تقع الثانيةُ يمينًا، فيُقرأ `Ctrl+S` قبل `Ctrl+K`.
    if not any("rtl" in str(d) for d in rule(".keys:has(.then)")):
        bad("[DSN-02] الاختصارُ من ضغطتين من اليسار: تُقرأ الثانيةُ قبل الأولى")
    heads = [x.strip() for m, x, d in c._rules if ".stack thead" in x and "none" in str(d)]
    if heads != [".stack thead:has(th:nth-child(3))"]:
        bad("[DSN-02] رأسُ جدولِ المحتوى يُخفى على الهاتف بـ%s: جدولُ العمودين يفقد رأسَه بلا بديل" % heads)


def s59_dsn04_search(c):
    # ── [DSN-04] نافذةُ بحثٍ واحدة، يفتحها زرٌّ في ترويسة كلّ صفحةٍ لها فهرس، على كلّ عرض ──
    # والسلوكُ (الفتحُ والإغلاقُ والبؤرةُ والنتائج) يقيسه صندوقُ [CAP-04]؛ وهنا ما لا يراه: الصفحاتُ كلُّها، والفهرسُ، والأنماط.
    without = {"index.html", "download/index.html", "404.html"}
    for page in _pages():
        src = read(page)
        head = re.search(r'<header class="site-header">(.*?)</header>', src, re.S)
        got = [len(re.findall(r'<button class="seek"', head.group(1) if head else "")), src.count("<dialog"),
               len(re.findall(r'<input type="search" id="site-search"', src))]
        if got != [int(page not in without)] * 3:
            bad("[DSN-04] %s: زرُّ البحث في الترويسة ونافذتُه وحقلُها %s لا %d من كلٍّ" % (page, got, page not in without))
            continue
        if page in without:
            continue
        # والزرُّ بلا نصٍّ على الهاتف، والنافذةُ بلا عنوانٍ مرئيّ: اسمُهما في `aria-label` وحدَه.
        names = [re.search(pat, src) for pat in (r'<button class="seek"[^>]*\baria-label="([^"]+)"', r'<dialog[^>]*\baria-label="([^"]+)"',
                                                 r'id="site-search"[^>]*\baria-label="([^"]+)"')]
        if not all(names) or len({m.group(1) for m in names}) != 1:
            bad("[DSN-04] %s: زرُّ البحث أو نافذتُه أو حقلُها بلا اسمٍ لقارئ الشاشة، أو باسمين" % page)
        dialog = re.search(r"<dialog.*?</dialog>", src, re.S).group(0)
        if not re.search(r'class="sr-only search-status" role="status"', dialog) or re.search(r'<ul[^>]*aria-live', dialog):
            bad("[DSN-04] %s: عددُ النتائج لا يُنطَق، أو تُنطَق القائمةُ كلُّها مع كلّ حرف" % page)
        hidden = re.search(r"<noscript><style>([^<]*)\{display:none\}", src)
        if ".site-header .seek~.site-links{margin-inline-start:auto}" not in src:
            bad("[DSN-04] %s: بلا جافاسكربت يلتصق «نزِّل» بالعلامة على الهاتف" % page)
        if not hidden or ".seek" not in hidden.group(1).split(","):
            bad("[DSN-04] %s: زرُّ البحث ظاهرٌ بلا جافاسكربت ولا يفتح شيئًا" % page)
    # وكلُّ نتيجةٍ إلى مرساةٍ في صفحتها، وكلُّ قسمٍ له نتيجة.
    for name, hub in (("search-index.json", "docs/index.html"), ("dev/search-index.json", "dev/index.html")):
        entries = json.loads(read(name))
        # وترتيبُه ترتيبُ رفوف الدليل: أوائلُه تُعرَض قبل الكتابة، وبه يُفصَل بين نتيجتين متساويتين.
        shelves = [x.strip("./") for x in re.findall(r'<li><a href="([^"]*)"><b>', read(hub))]
        if [e["url"].strip("/").split("/")[-1] for e in entries] != shelves:
            bad("[DSN-04] ‏%s: ترتيبُ صفحاته %s لا ترتيبُ الدليل %s" % (name, [e["url"] for e in entries], shelves))
        for e in entries:
            src = read(e["url"] + "index.html")
            main = re.search(r'<main class="content">(.*?)</main>', src, re.S)
            want = [_html.unescape(x) for x in re.findall(r'<h[23][^>]*\bid="([^"]*)"', main.group(1) if main else "")]
            ids = [p.get("id") for p in e["parts"]]
            if ids != [None] + want:
                bad("[DSN-04] ‏%s: أقسامُ %s في الفهرس %s لا أقسامُها %s" % (name, e["url"], ids, want))
            for p in e["parts"]:
                # ورمزٌ يكتبه المتنُ قصدًا (‏«كيانَ `&lt;`») مهروبٌ في مصدر الصفحة، فليس عطبًا.
                raw = [m for m in re.findall(r"&(?:amp|lt|gt|quot|#\w+);", p["h"] + p["x"]) if _html.escape(m) not in src]
                if not (p["x"] or p["h"]) or raw:
                    bad("[DSN-04] ‏%s: قسمٌ فارغٌ أو مقتطفٌ فيه رمزُ HTML في %s: %r" % (name, e["url"], p["h"]))
            if e["parts"][0]["x"].find(_html.unescape(re.search(r'<meta name="description" content="([^"]*)">', src).group(1))) != 0:
                bad("[DSN-04] ‏%s: %s لا تبدأ بوصف صفحتها، وهو ما يُعرَض قبل الكتابة" % (name, e["url"]))
    # والزرُّ ظاهرٌ على كلّ عرض: كان الحقلُ `display: none` تحت ‎560‎ فلا بحثَ على الهاتف.
    header = ("header", {"site-header"}, False, False)
    get = lambda cls, prop, vw, **k: c._css_get(c._rules, c._tokens, [header, ("button", cls, False, False)], prop, vw, raw=True, **k)
    for vw in (320, 390, 560, 561, 768, 900, 901, 1440):
        if get({"seek"}, "display", vw) != "flex" or get({"seek"}, "visibility", vw) == "hidden":
            bad("[DSN-04] زرُّ البحث في الترويسة مخفيٌّ على عرض %d" % vw)
        # وارتفاعٌ مكتوبٌ لا من الخطّ، والتفافٌ يُسقط النصَّ كلَّه حين لا يسعه الزرّ.
        look = [get({"seek"}, p, vw) for p in ("height", "overflow", "flex-wrap")]
        if look[1:] != ["hidden", "wrap"] or look[0] in (None, "auto"):
            bad("[DSN-04] زرُّ البحث على عرض %d ‏%s: ارتفاعُه من خطّه فتقفز الترويسةُ حين يصل الخطّ، أو يُقصّ اسمُه وسطَ كلمة" % (vw, look))
    if c._css_get(c._rules, c._tokens, [("button", {"seek"}, False, False), ("span", set(), False, False)], "white-space", 768, raw=True) != "nowrap":
        bad("[DSN-04] اسمُ زرِّ البحث يلتفّ كلمةً كلمة فيبقى نصفُه ظاهرًا")
    for cls in ({"icon-btn", "nav-toggle"}, {"icon-btn", "theme-toggle"}):
        if get(cls, "min-height", 768) != "40px":
            bad("[DSN-04] زرُّ الترويسة %s ارتفاعُه %s لا ‎40px‎ كجيرانه" % (sorted(cls)[1], get(cls, "min-height", 768)))
    # والنافذةُ المغلقةُ يخفيها المتصفّح، و`display` على `.ask` يُظهرها في كلّ صفحة. والنتائجُ تُمرَّر داخلها.
    ask = lambda path, prop: c._css_get(c._rules, c._tokens, [("dialog", {"ask"}, False, False)] + path, prop, 768, raw=True)
    if ask([], "display"):
        bad("[DSN-04] نافذةُ البحث المغلقةُ ظاهرة: `.ask` تعلن `display: %s`" % ask([], "display"))
    listed = [("ul", {"search-results"}, False, False)]
    if not ask(listed, "max-height") or ask(listed, "overflow-y") != "auto":
        bad("[DSN-04] نتائجُ البحث تخرج من نافذتها: القائمةُ بلا `max-height` أو بلا تمرير")
    if not any("coarse" in str(m) and "hidden" in str(d) for m, x, d in c._rules if x.strip() == "html:has(dialog[open])"):
        bad("[DSN-04] إصبعٌ على النافذة يُمرّر الصفحةَ خلفها")
    if not any("--shell" in str(d) for m, x, d in c._rules if x.strip().startswith(".search-results a:") and "hover" in x):
        bad("[DSN-04] النتيجةُ تحت المؤشّر لا تتميّز على الداكن: خلفيّتُها غيرُ `--shell`")
    # والقائمةُ تُفتح على الصفحة الحاليّة، فقد يكون فوقها بقيّة: الظلُّ ثابتٌ مع الحافّة، وغطاؤه يتحرّك مع المحتوى.
    bg = c._css_get(c._rules, c._tokens, [("nav", {"site-nav"}, False, False)], "background", 390, raw=True) or ""
    if [len(re.findall(r"\b%s\b" % k, bg)) for k in ("local", "scroll")] != [2, 2]:
        bad("[DSN-04] القائمةُ المُمرَّرة لا يقول شيءٌ إنّ فوقها أو تحتها بقيّة")


def _theme_blocks(css):
    """رموزُ الألوان في كلّ كتلةٍ تكتبها: الداكنُ الافتراضيّ، والفاتحُ من النظام، والاختياران."""
    pats = {"الافتراضيّ": r"(?m)^:root\s*\{([^}]*)\}",
            "نظامٌ فاتح": r"@media\s*\(prefers-color-scheme:\s*light\)\s*\{\s*:root\s*\{([^}]*)\}",
            "اختيارُ الفاتح": r':root\[data-theme="?light"?\]\s*\{([^}]*)\}',
            "اختيارُ الداكن": r':root\[data-theme="?dark"?\]\s*\{([^}]*)\}'}
    out = {}
    for name, pat in pats.items():
        m = re.search(pat, css)
        need(m, "[DSN-01] لا كتلةَ ألوانٍ «%s» في mihrab-docs.css" % name)
        out[name] = {k: v.strip().upper() for k, v in re.findall(r"(--[\w-]+)\s*:\s*(#[0-9A-Fa-f]+)", m.group(1))}
    return out


def _contrast(a, b):
    def lum(h):
        v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    hi, lo = sorted((lum(a), lum(b)), reverse=True)
    return (hi + .05) / (lo + .05)


def s57_dsn01_theme_colours(c):
    # ── [DSN-01] ألوانُ السمة مكتوبةٌ في ستّة مواضع، وكلُّها لونٌ واحد ──
    # كتلتا كلّ سمةٍ في CSS، ووسما `theme-color`، و`THEME_BAR` في السكربت: تغيّرت الألوانُ وبقي السكربت،
    # فعاد شريطُ المتصفّح إلى اللون القديم عند كلّ من ضغط زرَّ السمة.
    blocks = _theme_blocks(read("assets/mihrab-docs.css"))
    for a, b in (("نظامٌ فاتح", "اختيارُ الفاتح"), ("الافتراضيّ", "اختيارُ الداكن")):
        diff = sorted(k for k in set(blocks[a]) | set(blocks[b]) if blocks[a].get(k) != blocks[b].get(k))
        if diff:
            bad("[DSN-01] كتلتا «%s» و«%s» تختلفان في: %s" % (a, b, "، ".join(diff)))
    home, js = read("index.html"), read("assets/docs.js")
    # ‏`_css_get` لا يطابق `[attr]`، فيُقرأ وسمُ الحاليّة صنفًا، والوزنُ واحد.
    current = [(m, sel.replace('[aria-current="true"]', ".current"), d) for m, sel, d in c._rules]

    def cta(prop):
        path = [("header", {"site-header"}, False, False), ("nav", {"site-links"}, False, False), ("a", {"cta", "current"}, False, False)]
        return c._css_get(current, c._tokens, path, prop, 1280, raw=True) or "currentColor"
    if "underline" not in cta("text-decoration"):
        bad("[DSN-01] «نزِّل» بلا خطٍّ سفليٍّ في صفحة التنزيل: لا يقول شيءٌ إنّها الحاليّة")
    for mode, block in (("light", blocks["اختيارُ الفاتح"]), ("dark", blocks["اختيارُ الداكن"])):
        meta = re.search(r'<meta name="theme-color" content="(#\w+)" media="\(prefers-color-scheme: %s\)">' % mode, home)
        bar = re.search(r"THEME_BAR = \{[^}]*\b%s: '(#\w+)'" % mode, js)
        got = [m.group(1).upper() if m else None for m in (meta, bar)]
        if got != [block.get("--bg")] * 2:
            bad("[DSN-01] لونُ شريط المتصفّح (%s) في القالب و`THEME_BAR` %s لا `--bg` ‏%s" % (mode, got, block.get("--bg")))
        # وكلُّ لونٍ يُكتَب به يُقرأ على كلّ خلفيّةٍ يقع عليها (‏WCAG AA للنصّ العاديّ).
        pairs = [(ink, bg) for ink in ("--text", "--text-dim", "--gold", "--accent", "--warn")
                 for bg in ("--bg", "--bg-alt", "--surface", "--shell")] + [("--bg", "--accent"), ("--bg", "--accent-hover")]
        for ink, bg in pairs:
            ratio = _contrast(block[ink], block[bg])
            if ratio < 4.5:
                bad("[DSN-01] تباينُ `%s` على `%s` في %s ‏%.2f دون ‎4.5‎" % (ink, bg, mode, ratio))
        # وزرُّ «نزِّل» ملوّنٌ في كلّ صفحة، فخطُّه السفليُّ وحدَه يقول «أنت هنا» في صفحة التنزيل (‏WCAG 1.4.11: ‏‎3‎).
        line = cta("text-decoration-color")
        line = cta("color") if line.lower() == "currentcolor" else line
        hexes = [block.get(v[4:-1], "") for v in (line, cta("background"))]
        need(all(len(h) == 7 for h in hexes), "[DSN-01] لونُ خطّ «نزِّل» أو خلفيّتُه ليس رمزًا معتمًا من ألوان السمة: %r على %r" % (line, cta("background")))
        ratio = _contrast(*hexes)
        if ratio < 3:
            bad("[DSN-01] خطُّ الصفحة الحاليّة `%s` على زرّ «نزِّل» في %s ‏%.2f دون ‎3‎" % (line, mode, ratio))
    # وخطُّ العناوين يُنشر ليُستعمل: وجهٌ لا يشير إليه عنوانٌ، أو مدًى أضيقُ من العربيّة يرسم الكلمةَ بخطّين.
    font = c._css_get(c._rules, c._tokens, [("h1", set(), False, False)], "font-family", 1280, raw=True)
    if font != "var(--font-show)":
        bad("[DSN-01] ‏`h1` بـ`%s` لا بخطّ العناوين" % font)
    # ولاتينيّتُه من خطّ المتن بوزنه: وزنٌ لا وجهَ له يأخذ المتصفّحُ أقربَه، فتُرسم «Git» نحيلةً بجوار الكوفيّ.
    plex = re.findall(r'@font-face\{font-family:"IBM Plex Sans Arabic"[^}]*font-weight:(\d+)[^}]*unicode-range:([^;}]*)', read("assets/fonts.css"))
    whole = {ur for _w, ur in plex}
    kufi = re.findall(r'@font-face\{font-family:"Reem Kufi"[^}]*font-weight:(\d+)', read("assets/fonts.css"))
    for el in (("h1", set(), False, False), ("a", {"brand"}, False, False)):
        weight = c._css_get(c._rules, c._tokens, [el], "font-weight", 1280, raw=True)
        if weight not in kufi or {ur for w, ur in plex if w == weight} != whole:
            bad("[DSN-01] ‏`%s` بوزن %s، ولا بدّ أن يكون للكوفيّ (%s) ولخطّ المتن وجهٌ به: وإلّا اختلف وزنُ العربيّة واللاتينيّة في العنوان" % (el[0], weight, "، ".join(kufi)))
    face = re.search(r'@font-face\{[^}]*"Reem Kufi"[^}]*unicode-range:([^;}]*)', read("assets/fonts.css"))
    if not face or face.group(1).strip().upper() != "U+0600-06FF":
        bad("[DSN-01] مدى خطّ العناوين %r ليس العربيّةَ كلَّها" % (face and face.group(1)))


def s47_lnk01_internal_links(c):
    # ── [LNK-01] كلُّ رابطٍ نسبيٍّ يجد هدفَه ──
    # المولِّدُ يكتب روابطَ نسبيّةً على عمقين (‏`/<slug>/` و`/dev/<slug>/`)، وعمقٌ خاطئٌ لا يرمي خطأً:
    # الصفحةُ تُبنى والرابطُ يقود إلى ‎404‎. فيُحلّ كلُّ رابطٍ من موضع صفحته كما يحلّه المتصفّح.
    # ومعه حرفُ التحكّم: مرجعٌ خلفيٌّ (‏‎\1‎) كُتب حرفًا لا مرجعًا في استبدالٍ بالمولِّد أسقط وسمَ
    # الرابط ونصَّه معًا، فبقي في الصفحة «في ⎕⎕ ↗» بلا رابط — والرابطُ الغائبُ لا يراه فحصُ الروابط.
    for page in _pages():
        src = read(page)
        _ctrl = _CTRL.search(src)
        if _ctrl:
            bad("[LNK-01] حرفُ تحكّمٍ في %s: U+%04X" % (page, ord(_ctrl.group(0))))
        for href in (a or b for a, b in _HREF.findall(src)):
            # مرساةٌ بلا عنوانٍ لا ترمي خطأً: الصفحةُ تُفتح من أوّلها، والقارئُ لا يجد ما وُعد به. وتغييرُ
            # عنوانٍ يكسر كلَّ رابطٍ إلى مرساته، و«بعد تغيير عنوانٍ حدّث ما يشير إليه» كانت قاعدةً بلا حارس.
            if href.startswith("#"):
                if not _frag_ok(page, href[1:]):
                    bad("[LNK-01] مرساةٌ بلا عنوانٍ في %s: %s" % (page, href))
                continue
            if _FOREIGN.match(href):
                continue
            # ورابطٌ من جذر النطاق (‏`/dev/`) يمرّ على جذر المخرَج ويقود إلى ‎404‎ حين يُخدَم الموقعُ
            # تحت مسارٍ فرعيّ (المخرَجُ يصلح تحت بادئة، ق-02): كلُّ روابط المولِّد نسبيّةٌ لهذا.
            if href.startswith("/"):
                bad("[LNK-01] رابطٌ من جذر النطاق في %s: %s — اكتبه نسبيًّا" % (page, href))
                continue
            rel = _target(page, href)
            if rel is None or not _exists(rel):
                bad("[LNK-01] رابطٌ داخليّ مكسور في %s: %s" % (page, href))
                continue
            if "#" in href:
                if not os.path.isfile(os.path.join(OUT, *rel.split("/"))):
                    rel = posixpath.join(rel, "index.html")
                if not _frag_ok(rel, href.partition("#")[2]):
                    bad("[LNK-01] مرساةٌ بلا عنوانٍ في %s: %s" % (page, href))


# قائمةٌ مرقّمةٌ قطعتها كتل: ‏`</ol>` ثمّ كتلةُ كودٍ **واحدة** ثمّ `<ol` ثانية — بلا `start` تبدأ من ١،
# وبه يصحّ الرقمُ والكتلةُ خارج خطوتها، فالقطعُ نفسُه العطب. أو أيُّ كتلٍ بلا عنوانٍ ولا قائمةٍ ثمّ
# `<ol start=`: القائمةُ التالية تُكمل الترقيمَ فهي القائمةُ نفسُها (كودٌ ثمّ سطرُ شرح، أو جدول، أو
# لافتة). ولا يعبر النمطُ عنوانًا ولا قائمةً أخرى (مرقّمةٌ متداخلةٌ تبدأ بـ٣ في بندٍ نقطيّ ليست قطعًا): قائمةٌ ثمّ كودٌ ثمّ عنوانٌ ثمّ قائمةٌ جديدةٌ بنيةٌ سليمة.
_OL_SPLIT = re.compile(r"</ol>\s*(?:<pre>(?:(?!</pre>).)*</pre>\s*<ol\b|(?:(?!<h[1-6]\b|<[ou]l\b).)*?<ol start=)", re.S)
# ما يُعرض كودًا يُستثنى من فحص التعليق: صفحةٌ توثّق العلامةَ نفسَها (‏`<!-- مولَّد -->`) تكتبها كودًا.
_CODE = re.compile(r"<(pre|code)\b.*?</\1>", re.S)


def s48_md01_rendered_markdown(c):
    # ── [MD-01] ما يكتبه الكاتبُ بصيغة GitHub يُرسَم كما يقرؤه فيها ──
    # صفحاتُ المساهم نُقلت من ملفّاتٍ تُقرأ على GitHub، والمولِّدُ يرسم مجموعةً فرعيّةً منها، وما لا
    # يعرفه يمرّ نصًّا **صامتًا**. وقع هذا مرّتين: كتلةُ كودٍ مزاحةٌ تحت خطوةٍ مرقّمة قطعت القائمة
    # فصارت خطواتُ «سياسات المؤسّسات» ١، ١، ١ (في التوثيق المنشور)، وعلاماتُ الجداول المولَّدة
    # (‏`<!-- مولَّد … -->`) كانت ستظهر للزائر نصًّا في صفحة الفحوص.
    for page in _pages():
        src = read(page)
        if "&lt;!--" in _CODE.sub(" ", src):
            bad("[MD-01] تعليقُ HTML ظاهرٌ نصًّا في %s — المولِّدُ يُسقط التعليقَ سطرًا كاملًا" % page)
        if _OL_SPLIT.search(src):
            bad("[MD-01] قائمةٌ مرقّمةٌ قطعتها كتلةٌ في %s: الكتلةُ خارج خطوتها، وما بعدها قائمةٌ جديدة — "
                "أزِح الكتلةَ تحت بندها بعرض متنه، ولا تُبقِ بينهما سطرًا غيرَ مزاح" % page)
        # معرِّفٌ مكرَّر: المرساةُ الثانية لا تُبلَغ أبدًا، و[LNK-01] يجد المعرِّفَ فيرضى.
        _dup = sorted(k for k, v in collections.Counter(_ID.findall(src)).items() if v > 1)
        if _dup:
            bad("[MD-01] معرِّفٌ مكرَّرٌ في %s: %s" % (page, "، ".join(_dup)))
        if re.search(r'<pre><code class="lang-alif">', src):
            bad("[MD-01] شفرةُ ألف من اليسار في %s: كتلتُها `pre.rtl`" % page)
    # شفرةٌ كلماتُها عربيّةٌ من اليمين كما يفتحها محراب، وزرُّ نسخها في الطرف الذي ينتهي عنده السطر.
    _pre = ("pre", {"rtl"}, False, False)
    _side = {k: c._css_get(c._rules, c._tokens, [_pre, ("button", {"copy-btn"}, False, True)], k, 1200, raw=True)
             for k in ("left", "right")}
    _dirs = [[c._css_get(c._rules, c._tokens, p, k, w, raw=True) for k in ("direction", "text-align")]
             for w in (1200, 390) for p in ([_pre], [_pre, ("code", set(), False, False)])]
    check(_dirs == [["rtl", "right"]] * 4, lambda: "[MD-01] شفرةُ ألف تُقرأ من اليسار: %s" % _dirs)
    check(_side["left"] and _side["right"] == "auto", lambda: "[MD-01] زرُّ النسخ يغطّي أوّلَ سطر ألف: %s" % _side)


_IMG = re.compile(r"<img\b[^>]*>")
_IMG_ATTR = re.compile(r'\b([a-z-]+)="([^"]*)"')
_MEDIA_MAX = 400 * 1024   # مكتوبٌ هنا لا مستورَدٌ من المولِّد: حدٌّ يُرخى هناك يظهر هنا


def _png_size(path):
    with open(path, "rb") as f:
        head = f.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def _webp_size(path):
    with open(path, "rb") as f:
        head = f.read(30)
    if len(head) < 30 or head[8:15] != b"WEBPVP8" or head[15:16] not in (b"X", b" "):
        return None
    if head[15:16] == b"X":
        return int.from_bytes(head[24:27], "little") + 1, int.from_bytes(head[27:30], "little") + 1
    return int.from_bytes(head[26:28], "little") & 0x3FFF, int.from_bytes(head[28:30], "little") & 0x3FFF


def s49_img01_media(c):
    # ── [IMG-01] الصورةُ تُقرأ بلا عين، وتحجز مكانَها، ولا تُثقل الصفحة ──
    # ‏`render_md` يرسم `![وصف](اسم.png)` صورةً بأبعاد ملفّها. وعطوبُها كلُّها صامتة: صورةٌ بلا `alt`
    # يقرؤها قارئُ الشاشة اسمَ ملف، وبلا `width`/`height` تقفز الصفحةُ تحت إصبع القارئ حين تصل،
    # وأبعادٌ قديمةٌ بعد استبدال الملفّ تمطّ اللقطة، وصورةٌ بلا `loading="lazy"` تُجلَب ولو لم يبلغها
    # أحد، وملفٌّ في `media/` لا تعرضه صفحةٌ يُشحَن مع كلّ نشر.
    # والوصفُ والأبعادُ مطلوبةٌ من **كلّ** `<img>` في الموقع لا من صور المتن وحدَها، عمدًا: لا صورةَ
    # زخرفيّةً اليوم، ومن يضيف واحدةً بـ`alt=""` يقرّر ذلك هنا صراحةً.
    # ولقطاتُ محراب في `shots/` كذلك: ‏WebP، والملفُّ ضعفُ ما يُعرَض. وأبعادُها في الصفحة الأولى يقيسها [DSN-06].
    dirs = {"media": ("PNG", _png_size, 1), "shots": ("WebP", _webp_size, 2)}
    used = set()
    for page in _pages():
        for tag in _IMG.findall(read(page)):
            a = dict(_IMG_ATTR.findall(tag))
            if not a.get("alt", "").strip():
                bad("[IMG-01] صورةٌ بلا وصفٍ في %s: %s" % (page, tag[:100]))
            if not (a.get("width", "").isdigit() and a.get("height", "").isdigit()):
                bad("[IMG-01] صورةٌ بلا عرضٍ وارتفاعٍ في %s — تقفز الصفحةُ حين تصل: %s" % (page, tag[:100]))
                continue
            rel = _target(page, a.get("src", "")) or ""
            kind = rel.split("/")[1] if rel.startswith("assets/") else ""
            if kind not in dirs:
                continue
            used.add(rel[len("assets/"):])
            if page == "index.html":
                continue
            if a.get("loading") != "lazy" or a.get("decoding") != "async":
                bad("[IMG-01] صورةُ متنٍ بلا `loading=\"lazy\" decoding=\"async\"` في %s: %s" % (page, a.get("src")))
            full = os.path.join(OUT, *rel.split("/"))
            size = dirs[kind][1](full) if os.path.isfile(full) else None
            if size and any(abs(int(a[k]) - px / dirs[kind][2]) > .5 for k, px in zip(("width", "height"), size)):
                bad("[IMG-01] أبعادُ %s في %s ‎%sx%s‎ وأبعادُ ملفّها ‎%dx%d‎"
                    % (a.get("src"), page, a["width"], a["height"], size[0], size[1]))
    for kind, (form, size_of, _) in dirs.items():
        folder = os.path.join(OUT, "assets", kind)
        for f in sorted(os.listdir(folder)) if os.path.isdir(folder) else ():
            full, name = os.path.join(folder, f), "%s/%s" % (kind, f)
            if not os.path.isfile(full):
                bad("[IMG-01] ‏`assets/%s` ليس ملفًّا — الصورُ بلا مجلّداتٍ فرعيّة" % name)
                continue
            if not size_of(full):
                bad("[IMG-01] ‏`assets/%s` ليس %s" % (name, form))
            if os.path.getsize(full) > _MEDIA_MAX:
                bad("[IMG-01] ‏`assets/%s` ‎%d‎ كيلوبايت، والحدُّ ‎%d‎" % (name, os.path.getsize(full) // 1024, _MEDIA_MAX // 1024))
            if name not in used:
                bad("[IMG-01] ‏`assets/%s` لا تعرضه صفحة — يُشحَن بلا قارئ" % name)


_VIDEO = re.compile(r"<video\b[^>]*>.*?</video>", re.S)
_TAG_OPEN = re.compile(r"<(video|source|track)\b[^>]*>")
_BOOL = re.compile(r"\s(autoplay|loop|muted|controls|default|playsinline)(?=[\s>/=])")
_VIDEO_MAX = 20 * 1024 * 1024   # مكتوبٌ هنا لا مستورَدٌ من المولِّد، كحدّ الصورة


def _mp4():
    """‏`build/lib/mp4info.py`: قارئُ صناديق MP4 نفسُه الذي يكتب به `fetch_docs_media.py --add` مدخلَ القفل."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("mp4info", os.path.join(ROOT, "build", "lib", "mp4info.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def s50_media01_video(c):
    # ── [MEDIA-01] الفيديو يُقرأ بلا صوتٍ وبلا عين، ولا يُجلَب قبل أن يُطلَب، وهو ما في القفل ──
    # ‏`render_md` يرسم `![وصف](اسم.mp4)` مشغّلًا من `media.lock.json`. وعطوبُه صامتة: فيديو بلا ترجمةٍ
    # نصّيّة لا يفهمه من لا يسمع، وبلا `preload="none"` يُجلَب مع الصفحة ولو لم يُشغَّل، وبـ`autoplay`
    # يبدأ تحت القارئ، وبغلافٍ غائبٍ مستطيلٌ أسود، وملفٌّ في المخرَج غيرُ ما بُصم في القفل يصل زائرًا
    # لم يراجعه أحد. والسياسةُ (‏[HOST-01]) تحمل `media-src 'self'`: فكلُّ مصدرٍ هنا من أصل الموقع.
    lock = os.path.join(SITE, "data", "media.lock.json")
    videos = {}
    if os.path.isfile(lock):
        with open(lock, encoding="utf-8") as f:
            videos = json.load(f).get("videos", {})
    vdir = os.path.join(OUT, "assets", "video")
    used = set()
    for page in _pages():
        for block in _VIDEO.findall(read(page)):
            tags = _TAG_OPEN.findall(block)
            opens = [m.group(0) for m in _TAG_OPEN.finditer(block)]
            v = dict(_IMG_ATTR.findall(opens[0]))
            # والخاصّيّةُ المنطقيّةُ بقيمةٍ (‏`autoplay=""` و`loop="loop"`) كهي بلا قيمة.
            flags = set(_BOOL.findall(opens[0])) | set(v)
            if "controls" not in flags or flags & {"autoplay", "loop", "muted"}:
                bad("[MEDIA-01] فيديو في %s بلا `controls` أو يبدأ وحدَه (‏autoplay/loop/muted): %s" % (page, opens[0][:120]))
            if v.get("preload") != "none":
                bad("[MEDIA-01] فيديو في %s بلا `preload=\"none\"` — يُجلَب مع الصفحة ولو لم يُشغَّل" % page)
            src = [dict(_IMG_ATTR.findall(t)) for t, n in zip(opens, tags) if n == "source"]
            trk = [(dict(_IMG_ATTR.findall(t)), set(_BOOL.findall(t)) | set(dict(_IMG_ATTR.findall(t)))) for t, n in zip(opens, tags) if n == "track"]
            if len(src) != 1 or src[0].get("type") != "video/mp4":
                bad("[MEDIA-01] فيديو في %s بغير مصدرٍ MP4 واحد" % page)
                continue
            rel = _target(page, src[0].get("src", "")) or ""
            name = posixpath.basename(rel)
            stem = next((k for k, e in videos.items() if e.get("file") == name), None)
            if not rel.startswith("assets/video/") or stem is None:
                bad("[MEDIA-01] فيديو في %s ليس ملفًّا من القفل في `assets/video/`: %s" % (page, src[0].get("src")))
                continue
            used.add(stem)
            e = videos[stem]
            if (v.get("width"), v.get("height")) != (str(e["width"]), str(e["height"])):
                bad("[MEDIA-01] أبعادُ الفيديو %s في %s غيرُ أبعاده في القفل ‎%dx%d‎" % (stem, page, e["width"], e["height"]))
            poster = _target(page, v.get("poster", "")) or ""
            pfull = os.path.join(OUT, *poster.split("/")) if poster else ""
            if poster != "assets/video/%s.png" % stem or not os.path.isfile(pfull):
                bad("[MEDIA-01] فيديو %s في %s بلا غلافه `assets/video/%s.png`" % (stem, page, stem))
            elif _png_size(pfull) != (e["width"], e["height"]):
                bad("[MEDIA-01] غلافُ %s ليس PNG بأبعاد الفيديو" % stem)
            elif os.path.getsize(pfull) > _MEDIA_MAX:
                bad("[MEDIA-01] غلافُ %s فوق ‎%d‎ كيلوبايت — يُجلَب مع الصفحة" % (stem, _MEDIA_MAX // 1024))
            caps = [a for a, fl in trk if a.get("kind") == "captions" and a.get("srclang") == "ar" and "default" in fl]
            vtt = _target(page, caps[0].get("src", "")) if caps else ""
            vfull = os.path.join(OUT, *vtt.split("/")) if vtt else ""
            if vtt != "assets/video/%s.vtt" % stem or not os.path.isfile(vfull):
                bad("[MEDIA-01] فيديو %s في %s بلا ترجمةٍ نصّيّةٍ عربيّةٍ مفعَّلة (‏`<track kind=\"captions\" srclang=\"ar\" default>`)" % (stem, page))
            else:
                with open(vfull, "rb") as f:
                    if not re.match(rb"(?:\xef\xbb\xbf)?WEBVTT[\r\n \t]", f.read(11)):
                        bad("[MEDIA-01] ‏`%s` ليست WebVTT" % vtt)
    for stem, e in sorted(videos.items()):
        full = os.path.join(vdir, e.get("file", ""))
        if not os.path.isfile(full):
            bad("[MEDIA-01] ‏`assets/video/%s` من القفل غائبٌ عن المخرَج" % e.get("file"))
            continue
        with open(full, "rb") as f:
            data = f.read()
        if len(data) != e.get("size") or hashlib.sha256(data).hexdigest() != e.get("sha256"):
            bad("[MEDIA-01] ‏`assets/video/%s` غيرُ ما بُصم في القفل" % e["file"])
        # وما لا تراه البصمة: ترميزٌ غيرُ H.264، وأبعادٌ أو مدّةٌ أو صوتٌ غيرُ ما في القفل، و`moov` بعد `mdat`.
        for why in _mp4().problems(data, e):
            bad("[MEDIA-01] ‏`assets/video/%s`: %s" % (e["file"], why))
        if len(data) > _VIDEO_MAX:
            bad("[MEDIA-01] ‏`assets/video/%s` ‎%d‎ ميغابايت، والحدُّ ‎%d‎" % (e["file"], len(data) >> 20, _VIDEO_MAX >> 20))
        if stem not in used:
            bad("[MEDIA-01] الفيديو %s في القفل لا تعرضه صفحة — يُشحَن بلا مشاهد" % stem)
    if os.path.isdir(vdir):
        known = {e.get("file") for e in videos.values()} | {s + x for s in videos for x in (".png", ".vtt")}
        for f in sorted(os.listdir(vdir)):
            if f not in known:
                bad("[MEDIA-01] ‏`assets/video/%s` ليس فيديو من القفل ولا غلافَه ولا ترجمتَه" % f)


def _media_box(tag, page, tree, node):
    """ما رآه الزائرُ في صندوق `media.js` على صفحةٍ مبنيّة."""
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "page.json"), "w", encoding="utf-8") as f:
            json.dump(tree, f)
        r = subprocess.run([node, os.path.join(ROOT, "tests", "docs", "media_sandbox.js"),
                            os.path.join(OUT, "assets", "media.js"), os.path.join(tmp, "page.json")],
                           capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    need(r.returncode == 0, lambda: "[%s] صندوقُ media.js رمى على %s: %s" % (tag, page, r.stderr[-300:]))
    return json.loads(r.stdout)


def s62_dsn07_images(c):
    # ── [DSN-07] صورُ التوثيق: لقطةٌ بالسمتين، وتكبيرٌ بالحجم الطبيعيّ، وصورةٌ مرقّمة، وخطوةٌ بجانب صورتها ──
    node = shutil.which("node")
    need(node, lambda: "[DSN-07] ‏node غائب: سلوكُ الصور لا يُقاس")
    pairs = maps = walks = 0
    runs = {"كبِّر الصورة"}
    for page in _pages():
        src = read(page)
        tree = _page_tree(src)[0]
        pics = _all(tree, "figure", "pic")
        loads = len(re.findall(r'<script src="[^"]*/assets/media\.js" defer>', src))
        films = _all(tree, "figure", "video")
        if loads != bool(pics or films):
            bad("[DSN-07] ‏%s فيها %d صورة و%d فيديو وتحمّل media.js ‏%d مرّة" % (page, len(pics), len(films), loads))
        if not pics:
            continue
        shots = []
        for pic in pics:
            imgs = [x[1] for x in _all(pic, "img")]
            names = [x["src"].rsplit("/", 1)[-1] for x in imgs]
            shots.append(imgs)
            if len(imgs) == 2:
                pairs += 1
                check([x.get("class") for x in imgs] == ["only-d", "only-l"] and names[0].endswith("-dark.webp")
                      and names[1] == names[0].replace("-dark.", "-light.") and imgs[0]["alt"] == imgs[1]["alt"],
                      lambda: "[DSN-07] لقطةٌ في %s بلا نظيرتها في السمة الأخرى: %s" % (page, names))
                # الصندوقُ يقيس أنّ السكربتَ يطيع السمة؛ وهذا أنّها على لقطة الكود، وأوّلُها يسار.
                check(not names[0].startswith("code-") or pic[1].get("data-start") == "left",
                      lambda: "[DSN-07] لقطةُ الكود في %s تُفتح من يمينها" % page)
            zoom = _all(pic, "button", "zoom")
            check(len(zoom) == 1 and "hidden" in zoom[0][1] and zoom[0][1].get("aria-label") == "كبِّر الصورة: " + imgs[0]["alt"],
                  lambda: "[DSN-07] زرُّ التكبير في %s يظهر بلا جافاسكربت أو لا يسمّي صورتَه: %s" % (page, names))
            nums, rows = _all(pic, "span", "n"), _all(pic, "div", "part")
            want = [str(k) for k in range(1, len(rows) + 1)]
            maps += bool(nums)
            runs |= {" ".join(want)} if len(nums) > 1 else set()
            check([_text(x) for x in nums] == want == [_text(_all(r, "i")[0]) for r in rows] and len(_all(pic, "span", "box")) == len(rows)
                  and (not nums or len(_all(pic, "ol", "parts")) == 1),
                  lambda: "[DSN-07] أرقامُ الصورة %s في %s ليست أرقامَ قائمتها" % (names, page))
        for ol in _all(tree, "ol", "walk"):
            walks += 1
            kinds = [[k[0] for k in li[2] if not isinstance(k, str)] for li in _all(ol, "li")]
            check(kinds == [["p", "figure"]] * len(kinds), lambda: "[DSN-07] خطوةٌ في %s ليست نصًّا ثمّ صورتَه: %s" % (page, kinds))

        got = _media_box("DSN-07", page, tree, node)
        for k, theme in enumerate(("dark", "light")):
            want = [{"src": i[min(k, len(i) - 1)]["src"], "alt": i[0]["alt"], "size": [i[0].get("width"), i[0].get("height")],
                     "left": -1232 if pic[1].get("data-start") == "left" else 0, "top": 0, "hint": True, "at": "shut",
                     "name": "الصورة مكبَّرة", "keys": "0",
                     "nums": [[_text(x), x[1]["style"], "true"] for x in _all(pic, "span", "n")], "shut": True, "back": True} for i, pic in zip(shots, pics)]
            check(got["zoom"][theme] == want, lambda: "[DSN-07] التكبيرُ في %s بالسمة %s (ما فُتح، ما يُنتظَر): %s"
                  % (page, theme, [(a, b) for a, b in zip(got["zoom"][theme], want) if a != b]))
        some, none = [True] * len(pics), [False] * len(pics)
        check([got[k] for k in ("byImage", "stays", "outside", "noHint", "tall")] == [True, True, False, False, True],
              lambda: "[DSN-07] الصورةُ في %s لا تُفتح بنقرها، أو لا تُغلَق بنقر ما حولها، أو يُطلب تمريرُ ما يظهر كلُّه أو لا يُطلب لما يطول: %s"
              % (page, {k: got[k] for k in ("byImage", "stays", "outside", "noHint", "tall")}))
        check([got["wide"], got["noEye"], got["cursor"]] == [[none, None, some], some, [False, True]],
              lambda: "[DSN-07] زرُّ التكبير في %s لا يتبع عرضَ الصورة: %s" % (page, {k: got[k] for k in ("wide", "noEye", "cursor")}))
        rows = [_text(x) for m in _all(tree, "figure", "map")[:1] for x in _all(m, "div", "part")]
        if rows:
            end = str(len(rows) - 1)
            check(got["tags"] == ["BUTTON button"] * len(rows) and got["words"] == rows and got["pressed"] == ["false"] * len(rows),
                  lambda: "[DSN-07] بنودُ الصورة المرقّمة في %s ليست أزرارًا بنصّها: %s" % (page, got["tags"]))
            check(got["hover"] == [[["0", ""], ["", ""], [end, ""], ["", ""]]] * 2,
                  lambda: "[DSN-07] الناحيةُ لا تضيء بالمرور أو التركيز، أو تبقى مضيئةً بعدهما: %s" % got["hover"])
            check(got["pin"] == [["0", "0"], [end, "0"], ["0", "0"], [end, end], ["", ""]],
                  lambda: "[DSN-07] الناحيةُ المختارةُ لا تبقى مضيئةً أو لا تُطفأ بنقرةٍ ثانية: %s" % got["pin"])
            check([got["quiet"], got["moved"], got["jumped"]] == [[False, 0], [0, 1, 1], [0, 1]],
                  lambda: "[DSN-07] الصفحةُ تنتقل بلا حاجةٍ أو تحت الفأرة أو لا تُري ما أُضيء باللمس ولوحة المفاتيح، أو نقرُ الرقم يكبّر الصورة: %s"
                  % [got["quiet"], got["moved"], got["jumped"]])
            check(got["parked"] == ["0", "1"], lambda: "[DSN-07] مؤشّرٌ ساكنٌ انتقلت الصفحةُ تحته يضيء ما وقع عليه، أو لا يضيء حين يتحرّك: %s" % got["parked"])
            check(got.get("list"), "[DSN-07] قائمةُ النواحي بلا اسمٍ يقول ما تفعله أزرارُها")
    check(pairs >= 4 and maps and walks, lambda: "[DSN-07] مكوّنٌ لا تعرضه صفحة، فلا يُقاس: أزواج %d، مرقّمة %d، خطوات %d" % (pairs, maps, walks))

    # الأنماط: السمةُ تختار اللقطة، والمخفيُّ يبقى مخفيًّا، والترتيبُ للعين صورةٌ فشرحٌ فزرٌّ فقائمة.
    css = " ".join(read("assets/mihrab-docs.css").split())
    rules = [sel + " { display: %s; }" % d for sel, d in (
        (":root .only-l", "none"), (':root[data-theme="light"] .only-l', "block"), (':root[data-theme="light"] .only-d', "none"),
        (':root:not([data-theme="dark"]) .only-l', "block"), (':root:not([data-theme="dark"]) .only-d', "none"), (".zoom[hidden]", "none"))]
    lost = [x for x in rules if x not in css]
    check(not lost, lambda: "[DSN-07] اللقطةُ لا تتبع سمةَ الصفحة، أو زرُّ التكبير المخفيُّ ظاهر: %s" % lost)
    # وما يتبع سمةَ الجهاز داخل شرطها: خارجَه يرى من جهازُه داكنٌ اللقطةَ الفاتحة.
    where = [bool(re.search(r"prefers-color-scheme:\s*light", m)) for m, sel, _ in c._rules if "only-" in sel and ":not(" in sel]
    check(where == [True, True], lambda: "[DSN-07] قاعدةُ سمة الجهاز خارج شرطها: %s" % where)
    get = lambda path, prop, vw, **k: c._css_get(c._rules, c._tokens, path, prop, vw, raw=True, **k)
    fig = ("figure", {"pic"}, False, False)
    order = [get([fig, (tag, {cls}, False, False)], "order", 1440) for tag, cls in (("div", "shot"), ("figcaption", "cap"), ("button", "zoom"), ("ol", "parts"))]
    check(order == [None, None, "1", "2"], lambda: "[DSN-07] ترتيبُ ما تحت الصورة: %s" % order)
    step = [("ol", {"walk"}, False, False), ("li", set(), False, False)]
    cols = [get(step, "grid-template-columns", vw) for vw in (1440, 600)]
    check(cols[0] and cols[0].count("minmax") == 2 and cols[1].count("minmax") == 1, lambda: "[DSN-07] الخطوةُ وصورتُها: الأعمدةُ على ‎1440‎ و‎600‎ %s" % cols)
    check(get(step, "counter-increment", 1440) == "list-item" and '.walk p::before { content: counter(list-item) ". ";' in css, "[DSN-07] الخطوةُ بلا رقمها")
    # وما يجعل المكوّنَ يعمل على الشاشة، ولا يراه الصندوق: كلُّ سطرٍ منه إن حُذف بقي السكربتُ سليمًا والصورةُ مكسورة.
    view, shot = ("dialog", {"view"}, False, False), ("div", {"shot"}, False, False)
    for path, prop, want, why in (
            ([view], "display", None, "نافذةُ التكبير لا تختفي حين تُغلَق"),
            ([view], "width", "100vw", "نافذةُ التكبير لا تملأ الشاشة"), ([view], "height", "100dvh", "نافذةُ التكبير لا تملأ الشاشة"),
            ([view], "max-width", "none", "نافذةُ التكبير لا تملأ الشاشة"), ([view], "max-height", "none", "نافذةُ التكبير لا تملأ الشاشة"),
            ([view, ("div", {"pan"}, False, False)], "overflow", "auto", "الصورةُ المكبَّرة لا تُمرَّر"),
            ([view, ("div", {"sheet"}, False, False)], "position", "relative", "أرقامُ المكبَّرة خارجها"),
            ([view, ("div", {"sheet"}, False, False)], "flex", "none", "المكبَّرةُ تنضغط إلى عرض الشاشة"),
            ([view, ("span", {"n"}, False, False)], "position", "absolute", "أرقامُ المكبَّرة خارجها"),
            ([view, ("button", {"shut"}, False, False)], "min-height", "44px", "زرُّ الإغلاق دون ‎44‎"),
            ([fig, shot], "position", "relative", "أرقامُ الصورة خارجها"),
            ([fig, shot], "scroll-margin-top", "calc(var(--header-h) + var(--s3))", "الصورةُ ترجع خلف الترويسة"),
            ([fig, shot, ("span", {"n"}, False, False)], "position", "absolute", "أرقامُ الصورة تحتها لا عليها"),
            ([fig, shot, ("span", {"n"}, False, False)], "translate", "-50% -50%", "الرقمُ منزاحٌ عن موضعه"),
            ([view, ("span", {"n"}, False, False)], "translate", "-50% -50%", "رقمُ المكبَّرة منزاحٌ عن موضعه"),
            ([fig, ("div", {"shot", "can"}, False, False)], "cursor", "zoom-in", "المؤشّرُ لا يقول إنّ الصورةَ تُكبَّر"),
            ([fig, shot, ("span", {"clip"}, False, False)], "position", "absolute", "إطاراتُ النواحي خارج الصورة"),
            ([fig, shot, ("span", {"clip"}, False, False)], "overflow", "hidden", "عتمةُ الناحية تغطّي الصفحة"),
            ([fig, shot, ("span", {"box"}, False, False)], "position", "absolute", "إطاراتُ النواحي خارج الصورة"),
            ([fig, shot, ("span", {"box"}, False, False)], "opacity", "0", "النواحي مضاءةٌ دائمًا"),
            ([fig, shot, ("span", {"box", "on"}, False, False)], "opacity", "1", "الناحيةُ المختارةُ لا تضيء")):
        seen = [get(path, prop, vw) for vw in (1440, 390)]
        check(seen == [want] * 2, lambda: "[DSN-07] %s: ‏`%s` ‏%s لا %s" % (why, prop, seen, want))
    check('.view[open] { display: flex;' in css and '.pic button.part:is(:hover, :focus-visible, [aria-pressed="true"]) { background: var(--shell);' in css,
          "[DSN-07] نافذةُ التكبير بلا تخطيطها، أو البندُ المختارُ لا يُرى")
    # وقواعدُ السمة تغلب كلَّ `display` على الصورة، في التوثيق وفي الصفحة الأولى: وزنُها صنفان، فما دونه أقلّ.
    for path in ([fig, shot, ("img", {"only-l"}, False, False)], [("main", {"page", "home"}, False, False), ("div", {"show"}, False, False), ("img", {"only-l"}, False, False)]):
        strong = [sel for _, sel, decls in c._rules if "only-" not in sel and len(re.findall(r"[.:][\w-]+|\[", sel)) > 1
                  and c._css_get([("", re.sub(r"^:root\S*\s+", "", sel), decls)], c._tokens, path, "display", 1440, raw=True)]
        check(not strong, lambda: "[DSN-07] قاعدةٌ تُظهر لقطتَي السمتين معًا: %s" % strong)
    # والورقةُ في كلّ الصفحات: أرقامُ الكود في نافذة الصفحة الأولى صنفُها `n` كأرقام الصورة، فتبقى في سطرها.
    for name in ("n", "box", "clip", "part", "parts", "shot"):
        free = [get([("div", {"win-code"}, False, False), ("span", {name}, False, False)], prop, vw) for prop in ("position", "display") for vw in (1440, 390)]
        check(free == [None] * 4, lambda: "[DSN-07] نمطُ ‎.%s‎ يخرج من الصورة إلى سائر الموقع: %s" % (name, free))
    noise = [e["url"] for e in json.loads(read("search-index.json")) for part in e["parts"] if any(" %s " % x in " %s " % part["x"] for x in runs)]
    check(not noise, lambda: "[DSN-07] زرُّ التكبير وأرقامُ الصورة في فهرس البحث: %s" % noise)
    zoom = [fig, ("button", {"zoom"}, False, False)]
    check(get(zoom, "min-height", 390, coarse=True) == "44px", "[DSN-07] زرُّ التكبير على اللمس دون ‎44‎")
    check("display: none" in get(zoom, "display", 794, prn=True).join(["display: ", ""]), "[DSN-07] زرُّ التكبير يُطبَع")
    clip = get([fig, ("div", {"shot"}, False, False), ("span", {"clip"}, False, False)], "display", 794, prn=True)
    check(clip and "none" in clip, "[DSN-07] من اختار ناحيةً ثمّ طبع تُطبَع بقيّةُ الصورة معتمة")


def _check_films(where, tree, films, texts, node):
    for film, text, v in zip(films, texts, _media_box("DSN-08", where, tree, node)["video"]):
        size = _all(film, "video")[0][1]
        lines = _all(text, "li")
        spans = [(float(x[1]["data-a"]), float(x[1]["data-b"])) for x in lines]
        at, end = spans[-1][0], 40 * (len(spans) - 1) - 30
        check(v["start"] == ["button", "شغّل الفيديو", "screen"] and v["before"] == [True, False, 0],
              lambda: "[DSN-08] الغلافُ %s بلا زرّ تشغيلٍ باسمه، أو معه أزرارُ المتصفّح: %s" % (where, [v["start"], v["before"]]))
        check(v["after"] == [False, True, 1] and v["focus"] and v["calm"],
              lambda: "[DSN-08] زرُّ الغلاف %s لا يشغّل، أو يبقى فوق الفيديو، أو تضيع البؤرة، أو يمرّر المتصفّحُ بها الصفحةَ من عنده (ظاهر، أزرارُ المتصفّح، تشغيل): %s" % (where, [v["after"], v["focus"], v["calm"]]))
        check(v["rows"] == [["button", _text(x), "LI"] for x in lines], lambda: "[DSN-08] جملُ النصّ %s ليست أزرارًا بنصّها: %s" % (where, v["rows"]))
        check(all(v["says"]), lambda: "[DSN-08] لا شيء %s يقول إنّ الجملةَ تُضغط، للعين أو لقارئ الشاشة: %s" % (where, v["says"]))
        want = ["" if spans[0][0] else "0"] + [str(k) for k in range(len(spans))] + [""]
        check(v["follow"] == want, lambda: "[DSN-08] الجملةُ التي تُقال %s لا تُعلَّم وحدَها: %s لا %s" % (where, v["follow"], want))
        under, full, off = [True, "showing", True], [False, "showing", False], [False, "disabled", True]
        check(v["cc"] == [[False, "showing", True], under, full, full, under, full, under, off, [False, "disabled", False], off, under] and v["cue"] == [True, -5] and v["quiet"] == "true",
              lambda: "[DSN-08] ترجمةُ الفيديو %s تغطّي زرَّ المفتاح المرسومَ أسفلَه، أو لا تُرى، أو لا تُطفأ: %s" % (where, [v["cc"], v["cue"], v["quiet"]]))
        said = [[re.sub(r"^\d+:\d\d ", "", r[1])] for r in v["rows"]]
        said += [said[-1], said[0]]
        check(v["said"] == said and v["first"] == said[0],
              lambda: "[DSN-08] الشريطُ تحت الفيديو %s لا يكتب الجملةَ التي تُقال وحدَها، أو يفرغ قبل الأولى أو بعد الأخيرة: %s" % (where, [v["first"], v["said"]]))
        room = ["max(200px, calc((100svh - var(--header-h) - %dpx) * %s))" % (h + 24, "%g" % (int(size["width"]) / int(size["height"]))) for h in (51, 81, 51)]
        check(v["fit"] == [[room[0], True], [room[1], True], [room[2], False]] and v["order"][:2] == ["screen", "said"],
              lambda: "[DSN-08] الفيديو %s لا يترك في النافذة مكانًا لشريط ترجمته، أو يضيق الشريطُ معه: %s" % (where, [v["fit"], v["order"]]))
        check(v["moves"] == [[m] * 4 for m in ("", "0,68", "0,-176", "0,-2", "0,98", "0,9")] and not v["idle"],
              lambda: "[DSN-08] التشغيلُ %s لا يُري الفيديو وشريطَ ترجمته معًا، أو يحرّك الصفحةَ بلا حاجة: %s" % (where, [v["moves"], v["idle"]]))
        check(v["turn"] == ["0,68", "", "", "", "0,68", "0,68", "", "", ""],
              lambda: "[DSN-08] من أدار هاتفَه وهو يشاهد فيديو %s يضيع منه، أو تُشدّ الصفحةُ من يد من لا يشاهد: %s" % (where, v["turn"]))
        check(v["box"] == [end, 7, end] and v["held"] == [[7, end]] * 3 and v["focused"] == [[7, 7, end]] * 2,
              lambda: "[DSN-08] قائمةُ النصّ %s لا تتبع الجملةَ التي تُقال، أو تُشدّ من يد من يتصفّحها: %s" % (where, [v["box"], v["held"], v["focused"]]))
        check(v["mine"] == [[7, end], [7], [7, end], [7, end], [7, end]],
              lambda: "[DSN-08] قائمةُ النصّ %s توقفها جملةٌ ضغطها القارئُ بعد أن يرجع إلى النافذة أو يُفلت خارجها، أو لا توقفها جملةٌ وصل إليها بلوحة المفاتيح: %s" % (where, v["mine"]))
        check(at < v["jump"][0] < at + 0.1 and v["jump"][1] == [False, True, 1] and v["jump"][2:] == [said[-2], [len(spans) - 1]] and not v["others"],
              lambda: "[DSN-08] نقرُ جملةٍ %s لا يشغّل من وقتها ‎%s‎، أو لا تُكتب فورًا، أو يشغّل غيرَ فيديوها: %s" % (where, at, [v["jump"], v["others"]]))


def s63_dsn08_video(c):
    # ── [DSN-08] الفيديو: زرٌّ على غلافه، ونصُّه يتبع الصوتَ وينتقل إليه ──
    # ما يُرسَم (المشغّلُ والترجمةُ والقفل) عند [MEDIA-01]. وهنا ما يزيده `media.js`، وما يبقى بلاه.
    node = shutil.which("node")
    need(node, lambda: "[DSN-08] ‏node غائب: سلوكُ الفيديو لا يُقاس")
    seen = 0
    for page in _pages():
        tree = _page_tree(read(page))[0]
        films = _all(tree, "figure", "video")
        texts = _all(tree, "details", "transcript")
        check(len(films) == len(texts), lambda: "[DSN-08] في %s ‏%d فيديو و%d نصّ: السكربتُ يقرنها بترتيبها" % (page, len(films), len(texts)))
        if not films:
            continue
        seen += len(films)
        _check_films("في " + page, tree, films, texts, node)
        if seen == len(films):
            # فيديوان في صفحة: نسخةٌ من الأوّل بجملتين أولاهما من الصفر. فالاقترانُ يُقاس وإن كان في الموقع فيديو واحد.
            film, text = json.loads(json.dumps([films[0], texts[0]]))
            ol = _all(text, "ol", "lines")[0]
            ol[2][:] = _all(ol, "li")[:2]
            ol[2][0][1]["data-a"] = "0"
            _all(tree, "body")[0][2].extend([film, text])
            _check_films("في نسخةٍ بفيديوين من " + page, tree, _all(tree, "figure", "video"), _all(tree, "details", "transcript"), node)
    check(seen, "[DSN-08] لا فيديو في صفحة، فلا يُقاس مشغّلُه")

    get = lambda path, prop, vw, **k: c._css_get(c._rules, c._tokens, path, prop, vw, raw=True, **k)
    fig, box = ("figure", {"video"}, False, False), ("details", {"transcript"}, False, False)
    start, lines = [fig, ("div", {"screen"}, False, False), ("button", {"start"}, False, False)], [box, ("ol", {"lines"}, False, False)]
    row = lines + [("li", set(), False, False), ("button", set(), False, False)]
    for path, prop, want, why in (
            (start[:2], "position", "relative", "زرُّ الغلاف خارج الفيديو"), (start, "position", "absolute", "زرُّ الغلاف تحت الفيديو لا عليه"),
            (start, "inset", "0", "زرُّ الغلاف لا يملؤه"), (start, "width", "100%", "زرُّ الغلاف لا يملؤه"),
            (start, "background", "#06141666", "زرُّ الغلاف يحجبه"), (start[:2], "margin-inline", "auto", "الفيديو حين يضيق ليس في الوسط"),
            (lines, "position", "relative", "موضعُ الجملة يُحسب من الصفحة لا من قائمتها"), (lines, "overflow", "auto", "النصُّ الطويلُ لا يُمرَّر"),
            (lines, "overscroll-behavior", None, "العجلةُ والسحبُ فوق نصٍّ قصيرٍ لا يحرّكان الصفحة"),
            (lines, "overscroll-behavior-y", None, "العجلةُ والسحبُ فوق نصٍّ قصيرٍ لا يحرّكان الصفحة"),
            (lines, "max-height", "17rem", "النصُّ الطويلُ يبعد الفيديو عن جمله"),
            (row, "display", "grid", "الوقتُ والجملةُ بلا عمودين"), (row, "grid-template-columns", "3rem 1fr", "الوقتُ والجملةُ بلا عمودين"),
            (row, "background", "none", "الجملُ بأزرار المتصفّح الرماديّة"), (row + [("span", {"at"}, False, False)], "justify-self", "start", "الوقتُ ملتصقٌ بالجملة")):
        got = [get(path, prop, vw) for vw in (1440, 390)]
        check(got == [want] * 2, lambda: "[DSN-08] %s: ‏`%s` ‏%s لا %s" % (why, prop, got, want))
    css = " ".join(read("assets/mihrab-docs.css").split())
    check('.video .start::before { content: ""; grid-area: 1 / 1; width: 92px; height: 108px; border-radius: 46px 46px 16px 16px; background: #E3BE68;' in css
          and re.search(r'\.video \.start::after \{ content: ""; [^}]*clip-path: polygon', css), "[DSN-08] زرُّ الغلاف بلا شكل المحراب أو بلا مثلّث التشغيل")
    check('.transcript .lines [aria-current] { box-shadow: inset -3px 0 var(--gold); }' in css, "[DSN-08] الجملةُ التي تُقال كالتي تحت الفأرة")
    check(get([box, ("summary", set(), False, False)], "padding-block", 390, coarse=True) == "9px", "[DSN-08] عنوانُ «نصُّ الفيديو» على اللمس دون ‎44‎")
    tip = get([box, ("p", {"tip"}, False, False)], "display", 794, prn=True)
    check(tip and "none" in tip, "[DSN-08] «اضغط جملةً» تُطبَع على الورق")
    paper = [get(lines, prop, 794, prn=True) for prop in ("max-height", "overflow")]
    check(paper == ["none", "visible"], lambda: "[DSN-08] النصُّ الطويلُ يُقصّ على الورق: %s" % paper)
    check(".video .start[hidden] { display: none; }" in css, "[DSN-08] زرُّ الغلاف المخفيُّ ظاهرٌ فوق الفيديو")
    check('.transcript .lines button:is(:hover, :focus-visible, [aria-current]) { background: var(--shell); }' in css, "[DSN-08] الجملةُ التي تُقال لا تُرى")
    check('.video .said[hidden] { display: none; } .video .said span { grid-area: 1 / 1; align-self: center; visibility: hidden; } .video .said .on { visibility: visible; }' in css,
          "[DSN-08] جملُ الترجمة تحت الفيديو تُرى معًا، أو يقفز ما تحتها من جملةٍ إلى أخرى، أو يبقى شريطُها وهي مطفأة")
    check('.video .under::cue { visibility: hidden; opacity: 0; color: transparent; background: transparent; }' in css, "[DSN-08] المتصفّحُ يرسم الترجمةَ فوق زرّ المفتاح والشريطُ تحته")
    gone = get([fig, ("p", {"said"}, False, False)], "display", 794, prn=True)
    check(gone and "none" in gone, "[DSN-08] شريطُ الترجمة يُطبَع")
    off = get([fig, ("button", {"start"}, False, False)], "display", 794, prn=True)
    check(off and "none" in off, "[DSN-08] زرُّ التشغيل يُطبَع")
    noise = [e["url"] for e in json.loads(read("dev/search-index.json")) for part in e["parts"] if re.search(r"(?<!\S)0:00 ", part["x"])]
    check(not noise, lambda: "[DSN-08] أوقاتُ الجمل في فهرس البحث: %s" % noise)
