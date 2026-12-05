# -*- coding: utf-8 -*-
"""الدليلان وروابطُ الموقع الداخليّة وما يُرسَم من Markdown [DEV-01] [LNK-01] [MD-01].

للموقع دليلان: التوثيقُ على الجذر، ودليلُ المساهم تحت `/dev/`، ولكلٍّ فهرسُ بحثه يختاره `docs.js`
من `data-index` على `<body>`. وعطوبُ هذا كلِّه لا ترمي خطأً: فهرسٌ خاطئٌ يُرجع نتائجَ الدليل الآخر،
ورابطٌ بعمقٍ خاطئٍ يقود إلى ‎404‎، والصفحةُ تبدو سليمة. فيُقاس المخرَجُ كما يراه المتصفّح، ولا
يُستورَد المولِّد: قيمةٌ تُرخى هناك تظهر هنا.
"""
import html as _html
import json
import posixpath
import re
from urllib.parse import unquote

from .core import *  # noqa: F401,F403

TAGS = {
    "DEV-01": "صفحةً تبحث في فهرس الدليل الآخر أو في فهرسٍ غائب، أو «لا نتائج» لا تدلّ على الدليل الآخر باسمه، أو نتيجةَ بحثٍ إلى صفحةٍ غائبة أو في الدليل الخطأ، أو صفحةً في `site/dev/` بلا نتيجة، أو بابًا غائبًا عن الصفحة الأولى أو سطرَ المساهم تحت أزرارها، أو ترويسةً أو تذييلًا بلا رابط دليل المساهم، أو تذييلَ صفحة مساهمٍ يقود إلى التوثيق، أو سطرَ تبديلٍ ناقصًا في الدرج، أو رابطًا خارجيًّا في متن دليل المساهم بلا علامة «موقعٌ آخر»",
    "LNK-01": "رابطًا نسبيًّا أو سكربتًا أو صورةً أو ورقةً في أيّ صفحةٍ لا يجد هدفَه في المخرَج، أو مرساةً (‏`#…`) لا عنوانَ بها في صفحتها، أو رابطًا من جذر النطاق، أو حرفَ تحكّمٍ في صفحة",
    "MD-01": "تعليقَ HTML ظاهرًا نصًّا في صفحة، أو قائمةً مرقّمةً قطعتها كتلةُ كودٍ أو فقرة، أو معرِّفًا مكرَّرًا في صفحة",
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
        # وسطرُ التبديل في الدرج: تحت ‎900px‎ الطريقُ الوحيدُ من صفحة محتوى إلى الدليل الآخر.
        if 'id="site-nav"' in src:
            sw = re.search(r'<p class="guide-switch">(.*?)</p>', src, re.S)
            # والسماتُ بأيّ ترتيب: وسمُ الرابط كاملًا أوّلًا، ثمّ `href` و`aria-current` منه.
            cur = [re.search(r'\bhref="([^"]*)"', t).group(1)
                   for t in re.findall(r'<a\b[^>]*>', sw.group(1)) if 'aria-current="true"' in t] if sw else []
            if not (sw and re.search(r'href="[^"]*/docs/"', sw.group(1))
                    and re.search(r'href="[^"]*/dev/"', sw.group(1))
                    and len(cur) == 1 and cur[0].endswith("/" + ("dev/" if in_dev else "docs/"))):
                bad("[DEV-01] سطرُ التبديل بين الدليلين ناقصٌ في درج %s" % page)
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
    # والبابان في الصفحة الأولى، وسطرُ المساهم تحت أزرارها: مدخلُه على الجوّال حيث تُخفى روابطُ الترويسة.
    home = read("index.html")
    doors = re.search(r'<div class="doors">(.*?)</div></section>', home, re.S)
    for href in ("./docs/", "./dev/"):
        if not doors or 'href="%s"' % href not in doors.group(1):
            bad("[DEV-01] بابٌ غائبٌ عن الصفحة الأولى: %s" % href)
    if not re.search(r'<p class="cta-dev">[^<]*<a href="\./dev/">', home):
        bad("[DEV-01] سطرُ المساهم غائبٌ تحت أزرار الصفحة الأولى")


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
