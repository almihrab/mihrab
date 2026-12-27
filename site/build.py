#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مولِّدُ موقع محراب العربيّ — واجهةُ المنتج + التوثيق.

لماذا مولِّدٌ لنا لا قالبٌ جاهز (Docsy/Just-the-Docs/Docusaurus)؟ قرارُ مراجعة التجربة، وسببُه
أنّ دعمَ RTL في تلك القوالب طبقةُ `[dir=rtl]` مضافةٌ لاحقًا: تغطّي التخطيطَ ولا تغطّي
الحالاتِ الحدّيّة — عزلَ bidi، واتّجاهَ الدرج، وتخطيطَ الطباعة. وترقيعُها أطولُ من
كتابةِ ما نملك، وتفرض هويّةً بصريّة تناقض ذهبَ محرابٍ ونقشَه.

الاستعمال:  python site/build.py            → site/public/
            python site/build.py --check    → لا كتابة؛ يتحقّق من السلامة فقط

هذا الملفُّ نقطةُ الدخول وحدَها (‏`main` و`write`)، والمولِّدُ في `sitegen/` — والجدولُ
في `site/README.md`. ولا ملفَّ بايثون آخرَ في جذر `site/`: مجلّدُ السكربت أوّلُ `sys.path`،
فـ`site/json.py` مثلًا يظلّل المكتبةَ القياسيّة لكلّ وحدة (يحرسه [DET-01]).
"""
import hashlib
import html
import json
import os
import re
import shutil
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# المولِّدُ مقسَّمٌ في `sitegen/`. ولا `__pycache__` في شجرة المصدر: البناءُ يُشغَّل من
# النسخة المصدريّة نفسِها، وما يكتبه بجانبها يظهر في `git status` وفي أدوات الإثبات.
sys.dont_write_bytecode = True
# و`sitegen` يُستورَد من مجلّد هذا الملفّ صراحةً: `python -I`/`-P` و`PYTHONSAFEPATH` لا
# تضع مجلّدَ السكربت في `sys.path`، فكان البناءُ يسقط بـ`ModuleNotFoundError` (قِيس بـ`-I`).
_SITE_DIR = os.path.dirname(os.path.abspath(__file__))
if _SITE_DIR not in sys.path:
    sys.path.insert(0, _SITE_DIR)

from sitegen.data import (ASSETS, BUILD_MARK, CONTENT, DEV_CONTENT, DEV_SLUG_SECTION, DEV_SLUG_TITLE,
                          OUT, RELEASES, SLUG_SECTION, SLUG_TITLE, URLS, render_urls)
from sitegen.fonts import write_fonts_css
from sitegen.host import build_headers, build_redirects
from sitegen.notes import NotesError, build_notes
from sitegen.update import UpdateFeedError, build_feeds
from sitegen.pages import build_download, build_keyboard_page, build_landing, build_not_found
from sitegen.privacy import SLUG as PRIVACY_SLUG, build_privacy
from sitegen.signing import SLUG as SIGNING_SLUG, build_signing_policy
from sitegen.strip import StripError, strip_css, strip_js
from sitegen.templates import (
    GUIDES,
    OTHER_GUIDE,
    drift_banner_html,
    nav_html,
    page_shell,
    pager_html,
    seek_html,
    src_note_html,
    toc_html,
    toc_phone_html,
)
from sitegen.text import glossary_aliases, parse_front_matter, render_md, strip_tags, video_lock


def main():
    check_only = "--check" in sys.argv

    pages, index = _collect(CONTENT, SLUG_TITLE, SLUG_SECTION, GUIDES["user"]["prefix"], "NAV")
    dev_pages, dev_index = _collect(DEV_CONTENT, DEV_SLUG_TITLE, DEV_SLUG_SECTION, GUIDES["dev"]["prefix"], "DEV_NAV")

    if check_only:
        print("✅ %d صفحة سليمة." % (len(pages) + len(dev_pages)))
        return 0

    # ── والمخرَجُ يبدأ فارغًا: ما لم يُبنَ هذه المرّة لا يُنشَر ──
    # ‏`docs-pages.yml` ينشر `site/public/` كلَّه إلى Cloudflare Pages، فما فيه
    # يُنشَر. وكان البناءُ يَعِد «ما لم يُبنَ هذه المرّة ليس موجودًا هناك» كاذبًا: البناءُ يكتب فوق الموجود ولا يمحو
    # شيئًا، فصفحةٌ حُذفت من `content/` — أو أصلٌ أُعيدت تسميتُه — يبقى في
    # `public/` ويُنشَر إلى الأبد، بلا خطأٍ في أيّ طبقة.
    #
    # ⚠️ والمحوُ **مشروطٌ بشاهد**: ملفُّ `BUILD_MARK` الذي يكتبه هذا البناءُ نفسُه.
    # مجلّدٌ غيرُ فارغٍ بلا شاهدٍ ليس مخرَجًا سابقًا بل شيءٌ لا نعرفه —
    # `MIHRAB_SITE_OUT` قد يشير إلى أيّ مكان — فيُرفَض بصوتٍ ولا يُمحى.
    # ويحرس الوجهين [OUT-01] ببناءين حقيقيَّين في مجلّدٍ مؤقّت.
    if os.path.isdir(OUT):
        if os.listdir(OUT) and not os.path.isfile(os.path.join(OUT, BUILD_MARK)):
            raise SystemExit(
                "مجلّدُ المخرَج غيرُ فارغٍ وليس من بناءٍ سابق (لا %s فيه) — لن يُمحى: %s"
                % (BUILD_MARK, OUT))
        # **المحتوى لا المجلّد**: `rmtree(OUT)` كان يمحو المجلّدَ نفسَه، فأيُّ
        # مقبضٍ مفتوحٍ عليه (خادمُ معاينةٍ بمجلّد عملٍ داخله، مستكشفُ ملفّات)
        # يُفشِل `rmdir` الأخيرَ على ويندوز بعد أن مُحي المحتوى — فيبقى `public/`
        # فارغًا **بلا شاهد** ويرفض البناءُ التالي مخرَجَه هو. قِيس فعلًا.
        # وثلاثةُ أشياءَ قِيست على ويندوز/بايثون 3.12:
        #   · **الشاهدُ يُمحى آخرًا**: `listdir` يضعه أوّلًا، فأيُّ فشلٍ في المنتصف
        #     كان يترك `public/` غيرَ فارغٍ **بلا شاهد** — والبناءُ التالي يرفض
        #     مخرَجَه هو حتّى يتدخّل أحد.
        #   · **الوصلةُ (‏junction) ليست `islink`** على ويندوز، و`rmtree` يرفضها
        #     بصوت (‏3.12) لكنّ الأمانَ لا يُترَك لرفض المكتبة: تُفكّ بـ`rmdir` من
        #     غير أن يُمَسّ هدفُها.
        #   · **ملفٌّ للقراءة فقط** يُفشِل `os.remove` بـ`PermissionError`؛ يُرفَع
        #     عنه البتُّ ويُعاد — فهو بقايا بناءٍ سابقٍ لا ملكيّةَ لأحدٍ فيه.
        def _rm_readonly(fn, path, _exc):
            os.chmod(path, 0o666)
            fn(path)

        def _wipe(path):
            if os.path.islink(path) or getattr(os.path, "isjunction", lambda _p: False)(path):
                # `unlink` يفكّ الوصلةَ الثلاثةَ (ملفٍّ، مجلّدٍ، junction) على ويندوز وهو
                # العمليّةُ القياسيّةُ على POSIX — بينما `rmdir` على وصلةِ مجلّدٍ يردّ
                # `ENOTDIR` في لينكس فيسقط `docs-pages.yml` عند أوّل
                # وصلة (قياسُ أيمليا). والهدفُ لا يُمَسّ في الحالتين.
                os.unlink(path)
            elif os.path.isdir(path):
                shutil.rmtree(path, onexc=_rm_readonly)
            else:
                try:
                    os.remove(path)
                except PermissionError:
                    os.chmod(path, 0o666)
                    os.remove(path)

        for _e in sorted(os.listdir(OUT)):
            if _e != BUILD_MARK:
                _wipe(os.path.join(OUT, _e))
        _mk = os.path.join(OUT, BUILD_MARK)
        if os.path.exists(_mk):
            os.remove(_mk)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, BUILD_MARK), "w", encoding="utf-8", newline="\n") as f:
        f.write("مولَّد من site/build.py — وجودُه يأذن للبناء التالي بمحو هذا المجلّد.\n")
    # الأصول
    dst_assets = os.path.join(OUT, "assets")
    os.makedirs(dst_assets, exist_ok=True)
    for fn in sorted(os.listdir(ASSETS)):
        src = os.path.join(ASSETS, fn)
        if os.path.isfile(src):
            with open(src, "rb") as f_in:
                data = f_in.read()
            # تعليقاتُ CSS وJS تُجرَّد (‏`sitegen/strip.py`، ويحرسه [MIN-01])، وما سواها يُنسَخ بالبايت.
            _strip = strip_css if fn.endswith(".css") else strip_js if fn.endswith(".js") else None
            if _strip:
                try:
                    data = _strip(data.decode("utf-8"), "site/assets/" + fn).encode("utf-8")
                except StripError as e:
                    raise SystemExit("❌ لا يُجرَّد: %s" % e)
            with open(os.path.join(dst_assets, fn), "wb") as f_out:
                f_out.write(data)
    # ‏`shots/` مجلّد، والحلقةُ أعلاه تتخطّى المجلّدات — فكانت الصفحةُ الأولى تُشير
    # إلى لقطةٍ لا تُنسَخ: مستطيلٌ مكسورٌ فوق الطيّة، بلا خطأٍ في البناء.
    # ‏`fonts/` مستثنًى: `write_fonts_css` ينسخ الموجودَ منه وحده (انظر تعليلَه).
    # و`media/` صورُ المتن (‏`![…](…)` في `render_md`) بالقاعدة نفسِها.
    # و`video/` غلافُ كلِّ فيديو وترجمتُه النصّيّة؛ والفيديو نفسُه بعدها من `.video-cache/`.
    for sub in ("shots", "media", "video"):
        s_dir = os.path.join(ASSETS, sub)
        if not os.path.isdir(s_dir):
            continue
        d_dir = os.path.join(dst_assets, sub)
        os.makedirs(d_dir, exist_ok=True)
        for fn in sorted(os.listdir(s_dir)):
            src = os.path.join(s_dir, fn)
            if os.path.isfile(src):
                with open(src, "rb") as f_in, open(os.path.join(d_dir, fn), "wb") as f_out:
                    f_out.write(f_in.read())
    _copy_videos(os.path.join(dst_assets, "video"))
    write_fonts_css(dst_assets)

    for slug, meta, body_html, headings in pages:
        _write_page(slug, meta, body_html, headings, "user")
    for slug, meta, body_html, headings in dev_pages:
        _write_page(slug, meta, body_html, headings, "dev")

    # ── مركزُ التوثيق: `/docs/` ──
    # الجذرُ صار للمنتج، والتوثيقُ نزل درجةً. ومسارُ كلِّ صفحةِ توثيق **لم يتغيّر**
    # (`/start/` ‏· `/keyboard/`…) عمدًا: تلك المسارات مخبوزةٌ في product.json وفي
    # قائمة «مساعدة» داخل المحرّرات المشحونة سلفًا، ونقلُها يكسرها بلا فائدة.
    docs_body = _hub(
        "user", "كيف تكتب كودَك في محراب، من أوّل تشغيلٍ إلى ضبطه على هواك.", "../%s/",
        {slug: meta["description"] for slug, meta, _b, _h in pages},
        ("تريد أن تبني محرابًا نفسَه؟", "للمساهمين دليلٌ منفصل: المستودعُ والبناءُ والفحوصُ وطلبُ الدمج."))
    docs_home = page_shell(
        "توثيق محراب", docs_body, "..",
        "توثيقُ محرّر محراب بالعربيّة: البدء، المحرّر، الاختصارات، الطرفيّة.",
        active="docs", canon_path="docs/", drawer=True)
    write(os.path.join(OUT, "docs", "index.html"), docs_home)

    # ── دليلُ المساهم: `/dev/` ──
    # البابُ الثاني: لمن يبني محرابًا نفسَه — الرُّقَعُ والبناءُ والفحوص. بحثُه في فهرسه
    # وحدَه (‏`dev/search-index.json`)، فلا تختلط نتائجُه بالتوثيق.
    dev_body = _hub(
        "dev", "كيف يُبنى محراب، ولماذا هو هكذا.", "./%s/",
        {slug: meta["description"] for slug, meta, _b, _h in dev_pages},
        ("تستعمل محرابًا ولا تبنيه؟", "دليلُك التوثيق: البدءُ والاختصاراتُ والإعدادات."))
    write(os.path.join(OUT, "dev", "index.html"), page_shell(
        GUIDES["dev"]["name"], dev_body, "..",
        "دليلُ من يبني محرابًا: خريطةُ المستودع، والبناء، والرُّقَع، والفحوص.",
        active="dev", canon_path="dev/", guide="dev", drawer=True))

    # ── واجهةُ المنتج ──
    write(os.path.join(OUT, "index.html"), build_landing())
    write(os.path.join(OUT, "404.html"), build_not_found())
    write(os.path.join(OUT, "download", "index.html"), build_download())
    # سياسةُ توقيع الشيفرة من وثيقة المستودع [SIGN-05].
    write(os.path.join(OUT, SIGNING_SLUG, "index.html"), build_signing_policy())
    # الخصوصيّةُ من network.json [PRIV-PAGE].
    write(os.path.join(OUT, PRIVACY_SLUG, "index.html"), build_privacy())

    # مانيفستُ الإصدار بجوار الصفحة (‏`releases_manifest` في urls.json): يجلبه site.js، ويقرأ
    # منه إشعارُ الإصدار في امتداد الترحيب. والثنائيّاتُ في إصدارات GitHub (‏`origin`).
    write(os.path.join(OUT, "dl", "releases.json"),
          json.dumps(RELEASES, ensure_ascii=False, indent=2) + "\n")

    # تغذيةُ المحدِّث تحت `update_feed` من urls.json [UPD-01]: من المانيفست نفسِه، فلا تسبق
    # صفحةَ التنزيل ولا تتأخّر عنها — تُنشَر بدمج releases.json كما تُنشَر الصفحة.
    _feed_root = URLS["update_feed"]
    if not _feed_root.startswith(URLS["site"]):
        raise SystemExit("❌ update_feed خارجَ الموقع (%s) — المولِّدُ لا يكتب هناك [UPD-01]" % _feed_root)
    try:
        _feeds = build_feeds(RELEASES, URLS["download_page"])
    except UpdateFeedError as e:
        raise SystemExit("❌ تغذيةُ المحدِّث: %s [UPD-01]" % e)
    for _rel, _feed in _feeds.items():
        write(os.path.join(OUT, *_feed_root[len(URLS["site"]):].split("/"), *_rel.split("/")),
              json.dumps(_feed, ensure_ascii=False, indent=2) + "\n")

    # ملاحظاتُ الإصدار حيث يطلبها المحرِّر (‏`release_notes` في urls.json) [RN-01].
    try:
        _notes = build_notes()
    except NotesError as e:
        raise SystemExit("❌ ملاحظاتُ الإصدار: %s [RN-01]" % e)
    for _name, _text in _notes.items():
        write(os.path.join(OUT, "notes", _name), _text)

    write(os.path.join(OUT, "search-index.json"),
          json.dumps(index, ensure_ascii=False, separators=(",", ":")))
    write(os.path.join(OUT, "dev", "search-index.json"),
          json.dumps(dev_index, ensure_ascii=False, separators=(",", ":")))

    # إعدادُ المضيف الثابت: ترويساتُ الأمان وCORS، وتحويلات [HOST-01/02].
    write(os.path.join(OUT, "_headers"), build_headers())
    write(os.path.join(OUT, "_redirects"), build_redirects())

    print("✅ بُني الموقع: صفحةٌ أولى + تنزيل + مركزُ توثيق + %d صفحة + دليلُ المساهم %d صفحة → %s"
          % (len(pages), len(dev_pages), OUT))
    if not RELEASES.get("version"):
        print("  ℹ️  لا إصدارَ في releases.json — صفحةُ التنزيل تعرض حالةَ الفراغ.")
    return 0


VIDEO_CACHE = os.path.join(_SITE_DIR, ".video-cache")


def _copy_videos(d_dir):
    """كلُّ فيديو في `media.lock.json` من `.video-cache/` إلى المخرَج، ببصمته.

    البناءُ لا يجلب (لا شبكةَ فيه [DET-01])، و`build/fetch_docs_media.py` يجلب. فيديو غائبٌ يوقف
    البناءَ ولا يُتخطّى: صفحةٌ تُنشَر بمشغّلٍ يقود إلى ‎404‎ لا يراها البناءُ ولا الحارسُ بعده."""
    videos = video_lock()
    if videos:
        os.makedirs(d_dir, exist_ok=True)
    for stem, e in sorted(videos.items()):
        src = os.path.join(VIDEO_CACHE, e["file"])
        if not os.path.isfile(src):
            raise SystemExit("❌ الفيديو %s غيرُ مجلوب — شغّل: python build/fetch_docs_media.py" % e["file"])
        with open(src, "rb") as f:
            data = f.read()
        if len(data) != e["size"] or hashlib.sha256(data).hexdigest() != e["sha256"]:
            raise SystemExit("❌ site/.video-cache/%s لا يطابق بصمتَه في media.lock.json — احذفه وأعد الجلب"
                             % e["file"])
        with open(os.path.join(d_dir, e["file"]), "wb") as f:
            f.write(data)


def _page_base(canon):
    """أصلُ الموقع من صفحةٍ مسارُها `canon` (‏`start/` ⇐ `..`، و`dev/checks/` ⇐ `../..`)."""
    return "/".join([".."] * canon.count("/"))


def _write_page(slug, meta, body_html, headings, guide):
    """صفحةُ محتوى في دليلها `guide`: ‏`/<slug>/` للتوثيق و`/dev/<slug>/` لدليل المساهم.

    ومسارُ الصفحة يحدّد أصلَها (‏`..` على عمقٍ واحد و`../..` على عمقين)، فيُشتقّ منه لا يُمرَّر.
    """
    g = GUIDES[guide]
    canon = g["prefix"] + slug + "/"
    base = _page_base(canon)
    title = (SLUG_TITLE if guide == "user" else DEV_SLUG_TITLE)[slug]
    article = (
        '<main class="content">'
        + drift_banner_html(meta)
        + "<h1>%s</h1>" % html.escape(title)
        + '<p class="lede">%s</p>' % html.escape(meta["description"])
        + toc_phone_html(headings)
        + body_html
        + src_note_html(meta)
        + pager_html(slug, base, guide)
        + "</main>"
    )
    layout = ('<div class="layout"><nav class="site-nav" id="site-nav" '
              'aria-label="التنقّل">%s</nav>%s%s</div>'
              % (nav_html(slug, base, guide), article, toc_html(headings)))
    page = page_shell(title, layout, base, meta.get("description", ""),
                      active="docs" if guide == "user" else "dev", canon_path=canon,
                      with_nav=True, guide=guide, extra_js=("media.js",) if re.search(r'<figure class="(?:pic|video)\b', body_html) else ())
    write(os.path.join(OUT, *canon.strip("/").split("/"), "index.html"), page)


def _hub(guide, lede, item_href, descs, other):
    """الصفحةُ الأولى لدليل: عنوانُه، وزرُّ البحث في فهرسه، وأقسامُه بصفحاتها، وبابُ الدليل الآخر.

    ‏`item_href` قالبُ رابطِ الصفحة من موضع الصفحة الأولى (‏`../%s/` لـ`/docs/` و`./%s/` لـ`/dev/`)،
    و`descs` وصفُ كلّ صفحةٍ من ترويستها، و`other` سؤالُ الباب ونصُّه.
    """
    there = GUIDES[OTHER_GUIDE[guide]]
    return (
        '<main class="hub">'
        + "<h1>%s</h1>" % html.escape(GUIDES[guide]["name"])
        + '<p class="lede">%s</p>' % html.escape(lede)
        # البحثُ أبرزُ ما في الصفحة، زرًّا يفتح النافذةَ نفسَها التي يفتحها زرُّ الترويسة و«/» [DSN-04].
        + '<div class="home-search">' + seek_html(guide, " seek-big") + "</div>"
        # ووصفُ كلّ رابطٍ تحته من ترويسة صفحته (‏`description`): من لم يستعمل محرّرًا حديثًا لا يعرف من
        # العنوان وحدَه ما «الإكمال والتلميحات» ولا «مصادر التحكّم».
        + '<div class="shelves">'
        + "".join(
            '<section><h2>%s</h2><ul>%s</ul></section>'
            % (html.escape(section),
               "".join('<li><a href="%s"><b>%s</b><span>%s</span></a></li>'
                       % (item_href % slug, html.escape(title), html.escape(descs[slug]))
                       for slug, title in items))
            for section, items in GUIDES[guide]["nav"])
        + "</div>"
        + '<div class="hub-other"><p><b>%s</b>%s</p><a href="../%s">%s</a></div>'
          % (html.escape(other[0]), html.escape(other[1]), there["href"], html.escape(there["name"]))
        + "</main>"
    )


def _parts(title, description, body_html):
    """نصُّ الصفحة مقسومًا عند عناوينها، ليقود البحثُ إلى القسم لا إلى رأس صفحته [DSN-04].

    الأوّلُ وصفُ الصفحة وما قبل أوّل عنوان (بلا `id`، ونتيجتُه الصفحةُ نفسُها)، ولكلٍّ `id` مرساتِه و`h` عنوانُه و`x` نصُّه.
    """
    # جدولُ الاختصارات: رأسُه ومعرّفُ الأمر واختصارُ ماك (المخفيّ) تملأ المقتطفَ ولا تُقرأ فيه، فيُبحَث في
    # الأخيرَين ولا يُعرَضان. و`<wbr>` كان يصير فراغًا فلا يوجد `workbench.action…` بالبحث.
    # ومن الصورة شرحُها وقائمتُها، لا زرُّ تكبيرها ولا الأرقامُ التي عليها [DSN-07].
    body_html = re.sub(r'<wbr>|<thead>.*?</thead>|<button class="zoom".*?</button>|<span class="n".*?</span>', "", body_html, flags=re.S).replace("</tr>", " · </tr>")
    unseen = r'<td class="id">.*?</td>|<span class="keys" data-platform="mac" hidden>.*?</span></td>'
    chunks = re.split(r'<h[23] id="([^"]*)">(.*?)</h[23]>', body_html, flags=re.S)
    chunks[0] = html.escape(description) + " " + chunks[0]
    out = []
    for hid, head, body in zip([""] + chunks[1::3], [""] + chunks[2::3], chunks[0::3]):
        # وسمٌ بين كلمةٍ وترقيمها يترك فراغًا في موضعه («‏`settings.json` :»)، والمقتطفُ يُقرأ. ومفاتيحُ
        # الاختصار تُوصَل: ‏`Ctrl+S` كما يكتبها السائل.
        def read(h):
            t = re.sub(r"(?<=\S) \+ (?=\S)", "+", html.unescape(strip_tags(h)))
            return re.sub(r" ([:،.؛؟!»)])(?=\s|$)", r"\1", t)
        name, text = read(head), read(re.sub(unseen, "</td>", body, flags=re.S)).removesuffix(" ·")
        part = {"h": name, "x": text, "alt": " ".join(
            filter(None, [glossary_aliases((name or title) + " " + text)] + [read(u) for u in re.findall(unseen, body, re.S)]))}
        # وبدائلُ العنوان وحدَها (صفحةٍ أو قسم): من كتب «الإضافات» يريد «الامتدادات» قبل كلّ قسمٍ يذكرها.
        aka = glossary_aliases(name or title)
        if aka:
            part["aka"] = aka
        out.append(dict(part, id=html.unescape(hid)) if hid else part)
    return out


def _collect(content_dir, titles, sections, url_prefix, nav_name):
    """صفحاتُ دليلٍ واحد وفهرسُ بحثه: ‏`content/` للتوثيق و`dev/` لدليل المساهم.

    ‏`url_prefix` مسارُ الدليل من جذر الموقع كما يقرؤه `docs.js`: فارغٌ لدليل المستخدم
    (مساراتُه على الجذر) و`dev/` لدليل المساهم. و`nav_name` اسمُ قائمة تنقّله في رسائل الخطأ.
    """
    pages, index = [], []
    for slug in titles:
        path = os.path.join(content_dir, slug + ".md")
        if not os.path.isfile(path):
            raise SystemExit("صفحةٌ في التنقّل بلا ملفّ: %s" % os.path.join(content_dir, slug + ".md"))

    for fn in sorted(os.listdir(content_dir)):
        if not fn.endswith(".md"):
            continue
        slug = fn[:-3]
        if slug not in titles:
            raise SystemExit("ملفٌّ خارج التنقّل: %s — أضِفه إلى %s أو احذفه." % (os.path.join(content_dir, fn), nav_name))
        # ‏[URL-02] المحتوى يحمل رموزَ عناوين (رابطُ محرابِ المتصفّح) تُصيَّر قبل كلّ شيء: ما يُحلَّل ويُفهرَس
        # ويُبحَث فيه هو ما يراه الزائر.
        raw = render_urls(open(os.path.join(content_dir, fn), encoding="utf-8").read())
        meta, body_md = parse_front_matter(raw, fn)
        if not meta.get("description"):
            raise SystemExit("%s: بلا `description` في ترويستها، وهو السطرُ تحت عنوانها وفي فهرس الدليل." % fn)
        # أصلُ الموقع من الصفحة لروابط الصور، بالدالّة التي يشتقّه بها `_write_page` لروابط التنقّل.
        body_html, headings = render_md(body_md, fn, base=_page_base(url_prefix + slug + "/"))
        if content_dir == CONTENT and slug == "keyboard":
            kbd_html, kbd_heads = build_keyboard_page()
            body_html += kbd_html
            headings += kbd_heads
        page_html = body_html
        if url_prefix:
            # روابطُ دليل المساهم إلى ملفّات المستودع تخرج إلى GitHub: علامةُ «موقعٌ آخر» كرابط محرابِ
            # المتصفّح في الدرج (السهمُ للعين، والنصُّ المخفيّ للأذن). وبعد نصّ الفهرس، فلا يُبحَث فيها.
            body_html = re.sub(r'(<a href="https?://[^"]*"[^>]*>)(.*?)</a>',
                               r'\1\2 <span aria-hidden="true">↗</span>'
                               r'<span class="sr-only">(موقعٌ آخر)</span></a>', body_html)
        pages.append((slug, meta, body_html, headings))
        # ⚠️ **النصُّ كاملًا لا أوّلُه.** قطعٌ عند ‎1200‎ محرفٍ كان يُسقط جدولَ الاختصارات كلَّه من بحث الموقع.
        # والفهرسُ يُجلَب مرّةً عند أوّل فتحٍ للنافذة.
        # و`alt` بدائلُ المسرد الممنوعة: حزمةُ اللغة المورَّدة تعرض على الشاشة «الإضافات»
        # والمسردُ يعتمد «الامتداد» (‏`_gap` في `glossary.json`) — فمن قرأ الكلمةَ في
        # المحرِّر وكتبها هنا كان يقرأ «لا نتائج». البدائلُ لا تظهر في المتن ولا في النتائج.
        index.append({"url": url_prefix + slug + "/", "title": titles[slug], "section": sections[slug],
                      "parts": _parts(titles[slug], meta["description"], page_html)})
    # بترتيب التنقّل لا بترتيب أسماء الملفّات: أوائلُه تُعرَض في النافذة قبل الكتابة، وبه يُفصَل بين متساويَين.
    order = [url_prefix + slug + "/" for slug in titles]
    index.sort(key=lambda e: order.index(e["url"]))
    return pages, index


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


if __name__ == "__main__":
    sys.exit(main())
