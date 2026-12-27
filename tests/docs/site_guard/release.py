# -*- coding: utf-8 -*-
"""صفحةُ 404 من كلّ أصل [W404]، وروابطُ الهويّة، وملاحظاتُ الإصدار [RN-01]، وتغذيةُ المحدِّث [UPD-01]، وصفحةُ التنزيل [DSN-05].

أقسامُ `main()` القديمة بنصّها، وما أُضيف بعدها (‏`s51`)، بترتيبها في `check_site.py` (‏`SECTIONS`)."""
import html
import shutil
import subprocess
from html.parser import HTMLParser

from .core import *  # noqa: F401,F403


def _urls_product():
    """تجاوزاتُ الهويّة مُصيَّرةً من `urls.json` (‏`build/lib/urls.py`)، بلا `__pycache__` [GEN-01]."""
    return urls_mod().product()

# الوسومُ التي تحرسها أقسامُ هذه الوحدة، بما يمسكه كلٌّ منها — منها يُولَّد جدولُها في
# `site/dev/checks.md` (‏`python tests/docs/check_site.py --list`)، ويحرس التطابقَ [GRD-03].
TAGS = {
    "W404": "أصولَ صفحة 404 غيرَ مطلقة وهي تُقدَّم من الأصلين، ومعها رابطَ تنزيلٍ لا يذكره المانيفست، وأصلًا تشير إليه الصفحاتُ ولا يكتبه البناء",
    "RN-01": "قاعدةَ ملاحظات الإصدار في الهويّة خارجَ `notes` من الموقع، وملاحظاتٍ في المخرَج تنقص عن `release-notes/` أو تزيد، أو تخالف مصدرَها مُصيَّرًا، أو تحمل رمزًا، أو لا تبدأ بـ«# »",
    "UPD-01": "تغذيةَ محدِّثٍ في المخرَج تخالف releases.json: مثبِّتًا بلا تغذية، أو رابطًا أو بصمةً غيرَ ما لأصله، أو إصدارًا أو معرّفَ بناءٍ أو وقتًا غيرَ ما في المانيفست، أو حقلًا يُسقطها المحدِّثُ صامتًا، أو تغذيةً لماك أو لمنصّةٍ لا أصلَ لها؛ وإصدارًا غيرَ X.Y.Z وإيداعًا ناقصًا",
    "DSN-05": "بطاقةَ تنزيلٍ لا توافق نظامَ الزائر أو تعرض بديلًا لا أصلَ له، أو زرًّا أو سطرًا باسم غير ملفّه، أو هاتفًا يُعرض عليه مثبِّتٌ أو نصُّ أندرويد على iPhone، أو قائمةَ ملفّاتٍ يرسمها السكربتُ غيرَ المخبوزة، أو بصمةً مقصوصةً بلا سكربتٍ أو على الورق، أو زرَّ نسخٍ لا ينسخها كاملةً أو يسكت حين يتعذّر النسخ، أو مطويّةَ «أوّل تشغيل» لا تُفتح لنظام الزائر أو لرابطها، أو أمرَ تحقّقٍ غيرَ أمر نظامه، أو أمرًا بلا عزل اتّجاه أو يُقصّ على الهاتف أو يغطّي زرُّ «انسخ» أوّلَه، أو منصّةً بلا أصلٍ تختفي من القائمة",
}


def _dl_sandbox(node):
    """‏site.js المنشورُ على صفحة التنزيل المبنيّة في `tests/docs/dl_sandbox.js`: ما يراه كلُّ زائر."""
    try:
        r = subprocess.run([node, os.path.join(ROOT, "tests", "docs", "dl_sandbox.js"),
                            os.path.join(OUT, "assets", "site.js"),
                            os.path.join(OUT, "download", "index.html"),
                            os.path.join(OUT, "dl", "releases.json")],
                           capture_output=True, encoding="utf-8", errors="replace", timeout=60)
        return json.loads(r.stdout)
    except (subprocess.TimeoutExpired, ValueError) as e:
        return {"runs": 0, "hrefs": [], "visits": {}, "errors": ["خرجُ الصندوق ليس JSON: %s" % e]}


# زوّارُ الصندوق: ثمانيةُ أجهزة، وثلاثةٌ ينقص إصدارَهم أصل.
_DL_VISITS = 11


def s39_w404_every_origin(c):
    _c = vars(c)
    if "DL_BASE" in _c:
        DL_BASE = _c['DL_BASE']
    if "DL_FILES" in _c:
        DL_FILES = _c['DL_FILES']
    if "DL_ROOT" in _c:
        DL_ROOT = _c['DL_ROOT']
    if "DL_ORIGIN" in _c:
        DL_ORIGIN = _c['DL_ORIGIN']
    if "DL_VERSION" in _c:
        DL_VERSION = _c['DL_VERSION']
    # ── صفحةُ ‎404‎: أصولُها تصل من **كلّ** أصلٍ تُقدَّم منه [W404] ──
    # هي الصفحةُ الوحيدةُ التي تُقدَّم من أصلين — أصلِ الموقع وأصلِ المحرِّر
    # بـ`alias` — ولذلك **كلُّ** عناوينها مطلقةٌ بأصل الموقع عمدًا، على خلاف كلّ
    # صفحةٍ أخرى. فهي ساقطةٌ من الفحصين أعلاه بطبيعتها، وكانت ساقطةً من كلّ فحص:
    # طفرةٌ حوّلت أصلَها المطلقَ إلى مضيفٍ غريب ⇒ مرّت خضراءَ في كلّ طبقة.
    #
    # ويُقاس ضلعان، لأنّ أحدَهما وحدَه أوقعَنا مرّتين:
    #   ١) المضيفُ هو أصلُ الموقع لا شيءٌ آخر — وإلّا كانت الصفحةُ تُحمّل من مكانٍ
    #      لا نملكه، أو (كما وقع أوّلًا) بشرطةٍ من الجذر فتُحلّ على أصل الورشة
    #      حيث لا `assets/` ⇒ حلقةُ ‎404‎ مغلقة.
    #   ٢) وسياسةُ **كلّ** `location = /404.html` في إعداد nginx تسمح بذلك المضيف.
    nf = read("404.html")
    # الأصلُ مخطّطٌ ومضيفٌ وحدهما: ‏`site` قد يحمل مسارًا (المخرَجُ يصلح تحت بادئة، ق-02).
    origin = "/".join(URLS["site"].split("/", 3)[:3])
    app = URLS["app"].rstrip("/")

    # ① **لا عنوانَ نسبيًّا البتّة.** وهذا هو الضلعُ الذي كان ناقصًا: الحارسُ كان
    #    يسأل «أكلُّ مضيفٍ مذكورٍ مشروع؟» — سؤالٌ يجيب عنه العدمُ بنعم. فطفرةُ
    #    تحويلِ `<أصل الموقع>/assets/…` إلى `/assets/…` (وهي **العطبُ
    #    الأصليُّ حرفًا بحرف**) مرّت خضراء: لا مضيفَ غريبًا، لأنّه لا مضيفَ. وعلى
    #    أصلِ المحرِّر تُحلّ الشرطةُ على حمولة الورشة حيث لا `assets/` ⇒ صفحةٌ
    #    عاريةٌ وكلُّ رابطٍ فيها ‎404‎: حلقةٌ مغلقة.
    rel = sorted({m.group(1) for m in re.finditer(r'(?:href|src)="([^"]*)"', nf)
                  if not m.group(1).startswith(("https://", "http://", "mailto:",
                                                "data:", "#"))})
    check(not rel, lambda: "‏404.html تحمل عنوانًا غيرَ مطلق: %s — وهي تُقدَّم من أصلين (`alias`)، "
        "فالشرطةُ من الجذر تُحلّ على حمولة الورشة حيث لا `assets/`: الصفحةُ تصل "
        "عاريةً وكلُّ رابطٍ فيها ‎404‎ [W404]" % ", ".join(rel))

    # ② **وكلُّ مضيفٍ في الملفّ لا ما ورد في `href`/`src` وحدَه.** `srcset`
    #    و`url()` في نمطٍ سطريٍّ وسمةٌ بلا اقتباسٍ كلُّها تُحمِّل من الشبكة
    #    ولا يلتقطها تعبيرٌ مقيَّدٌ بسمتين (قِيس: ثلاثُ طفراتٍ مرّت خضراء).
    #    والمقارنةُ **بالمضيف تامًّا لا بالبادئة**: `https://github.com.evil`
    #    يبدأ بـ`https://github.com` ومرّ أخضرَ كذلك.
    ALLOW = {origin, app, "https://github.com", "https://vscodium.com"}
    nf_hosts = {"https://" + m.group(1)
                for m in re.finditer(r"https?://([A-Za-z0-9._-]+)", nf)}
    need(nf_hosts, lambda: "لا أصولَ مطلقةً في 404.html — تغيّرت بنيتُها [W404]")
    extra = sorted(nf_hosts - ALLOW)
    check(not extra, lambda: "‏404.html تحمّل من مضيفٍ غيرِ أصل الموقع: %s — وهي تُقدَّم من أصلين، "
        "فكلُّ عنوانٍ فيها يجب أن يكون مطلقًا بأصل الموقع [W404]" % ", ".join(extra))
    # ③ **وكلُّ عنوانٍ على مضيف الموقع تحت `site` بمساره.** الموقعُ قد يكون تحت بادئة على
    #    مضيفٍ مشترك، والمضيفُ وحده يُخدَم لغيره: ‏`<المضيف>/assets/…` بلا البادئة مضيفٌ
    #    صحيحٌ وملفٌّ لا وجودَ له، فتصل الصفحةُ عاريةً كما في ①. (والمسارُ نفسُه بلا شرطةٍ أخيرة
    #    سليم: ‏`data-base` يُلحَق به `/…`.)
    off = sorted({m.group(0) for m in re.finditer(r"https?://[^\s\"'<>)]+", nf)
                  if m.group(0).startswith(origin + "/") and not (m.group(0) + "/").startswith(URLS["site"])})
    check(not off, lambda: "‏404.html تشير إلى مضيف الموقع خارجَ مساره (‏`site`: %s): %s [W404]"
          % (URLS["site"], ", ".join(off)))

    REF = re.compile(r'(?:href|src)="((?!https?:|//|#|mailto:)[^"]+)"')
    for rel in ("index.html", "download/index.html", "docs/index.html",
                "keyboard/index.html"):
        page_dir = os.path.dirname(os.path.join(OUT, rel))
        for m in REF.finditer(read(rel)):
            url = m.group(1).split("#")[0].split("?")[0]
            if not url or url.endswith("/"):
                continue          # صفحةٌ لا أصل — تُغطّى بفحص الصفحات أعلاه
            norm = url.lstrip("./")
            if norm.startswith(DL_BASE):
                name = norm[len(DL_BASE):]
                if name not in DL_FILES:
                    bad("رابطُ تنزيلٍ لا يذكره المانيفست (%s): %s [W404]" % (rel, url))
                continue
            target = os.path.normpath(os.path.join(page_dir, url))
            if not os.path.exists(target):
                bad("أصلٌ مُشارٌ إليه ولا وجودَ له في المخرَج (%s): %s [W404]" % (rel, url))

    # ── والثنائيّاتُ في مخزنٍ آخر: روابطُها مطلقة، فلا يراها REF أعلاه ──
    # ‏`origin` في المانيفست هو `downloads` في urls.json لا نسخةٌ ثانيةٌ تنحرف، وكلُّ رابطٍ تحت
    # `origin` + `base` في صفحة التنزيل يسمّي ملفًّا في المانيفست، وكلُّ ملفٍّ فيه له رابط.
    # ويجري ما دام المانيفستُ يحمل أصولًا، لا بشرط وجود `origin` أو `version`: غيابُ أحدهما يعيد
    # الروابطَ نسبيّةً تحت مسارٍ لا يخدمه الموقع (‏`../v<…>/<ملف>`)، فهو نفسُه عطبٌ لا إذنٌ بالتخطّي.
    if DL_FILES:
        check(DL_ORIGIN == URLS["downloads"], lambda: "‏`origin` في site/data/releases.json ليس `downloads` "
              "من urls.json: %s لا %s [W404]" % (DL_ORIGIN, URLS["downloads"]))
        _dl = read("download/index.html")
        _abs = {html.unescape(m.group(1))[len(DL_ROOT):]
                for m in re.finditer(r'href="([^"]+)"', _dl) if html.unescape(m.group(1)).startswith(DL_ROOT)}
        check(_abs == DL_FILES, lambda: "روابطُ التنزيل المطلقة (‏%s…) لا تطابق ملفّاتِ المانيفست: زائدٌ %s، "
              "ناقصٌ %s [W404]" % (DL_ROOT, sorted(_abs - DL_FILES), sorted(DL_FILES - _abs)))
        # وإصداراتُ GitHub تُعنوَن بالوسم: ‏`base` هو `v<version>/`. والحارسُ يشتقّ DL_ROOT من `base`
        # نفسِه، فوسمٌ خاطئٌ (أو `version` يفترق عنه) تتّفق عليه الصفحةُ والحارسُ وكلُّ زرٍّ ‎404‎.
        check(DL_BASE == "v%s/" % DL_VERSION, lambda: "‏`base` ليس وسمَ الإصدار في site/data/releases.json: "
              "%s لا v%s/ — إصداراتُ GitHub تُعنوَن بالوسم [W404]" % (DL_BASE, DL_VERSION))

        # ‏site.js يعيد كتابةَ `href` كلِّ زرّ (‏`assetUrl`) عند فتح الصفحة، وأغلبُ الزوّار ينزّلون منه:
        # يُنفَّذ المنشورُ نفسُه في صندوقٍ (‏`tests/docs/dl_sandbox.js`) على الصفحة المبنيّة والمانيفستِ
        # الذي يخدمه الموقع، تحت وكيلِ مستخدمٍ لكلّ نظام، ويُشترط أن يكتب روابطَ الصفحة المخبوزة نفسَها.
        _node = shutil.which("node")
        if not _node:
            bad("‏node غائبٌ — صندوقُ site.js لا يُشغَّل [W404]")
        else:
            _sb = _dl_sandbox(_node)
            for _e in _sb.get("errors", []):
                bad("صندوقُ site.js: %s [W404]" % _e)
            _js = {h for h in _sb.get("hrefs", []) if not h.endswith("/")}
            _want = {DL_ROOT + f for f in DL_FILES}
            check(_sb.get("runs") == _DL_VISITS and _js == _want, lambda: "‏site.js يفترق عن الرابط المخبوز: يكتب %s "
                  "والصفحةُ %s (‏%s تشغيلًا من %d) [W404]" % (sorted(_js - _want) or "—",
                                                          sorted(_want - _js) or "—", _sb.get("runs"), _DL_VISITS))


def s40_manifest_platforms(c):
    """منصّاتُ المانيفست المخبوز"""
    _c = vars(c)
    if "data" in _c:
        data = _c['data']
    # ── كلُّ منصّةٍ في المانيفست معروفةٌ في site.json ──
    ids = {p["id"] for p in data["platforms"]}
    with open(os.path.join(SITE, "data", "releases.json"), encoding="utf-8") as f:
        rel_data = json.load(f)
    for a in rel_data.get("assets", []):
        if a.get("id") not in ids:
            bad("أصلٌ بمعرّفِ منصّةٍ مجهول في releases.json: %r" % a.get("id"))
        for k in ("file", "size", "sha256"):
            if not a.get(k):
                bad("أصل %r بلا %s — الصفحةُ ستعرض صفًّا ناقصًا." % (a.get("id"), k))
    if rel_data.get("assets") and not rel_data.get("version"):
        bad("releases.json فيه أصولٌ بلا `version` — الصفحةُ ستُخفيها كلَّها.")
    # نسخةُ الويب خارجَ الجدول، في مفتاحها: يجلبها نشرُ المحرِّر بهذا الاسم ويقابل بصمتَها.
    _web = rel_data.get("web")
    if _web is not None:
        if _web.get("file") != "Mihrab-%s-web.tar.gz" % rel_data.get("version"):
            bad("نسخةُ الويب في releases.json ليست أصلَ هذا الإصدار: %r — ينشر المحرِّرُ غيرَ ما في الصفحة"
                % _web.get("file"))
        if not (isinstance(_web.get("size"), int) and _web["size"] > 0
                and re.fullmatch(r"[0-9a-f]{64}", str(_web.get("sha256") or ""))):
            bad("نسخةُ الويب في releases.json بلا حجمٍ أو بصمة — لا يُقابَل ما يُجلَب بما نُشر")


def s41_identity_links(c):
    """مفاتيحُ `product.json` التي تشير إلى صفحاتٍ لا تُبنى"""
    _c = vars(c)
    if "data" in _c:
        data = _c['data']
    # ── روابطُ الهويّة تطابق ما يُبنى فعلًا ──
    # عطبٌ سبق أن أُبلغ عنه من هذا الصنف: مفتاحٌ في product.json يشير إلى صفحةٍ
    # لا وجودَ لها، فيقود «مساعدة ← التوثيق» إلى 404.
    # ‏[URL-02] مُصيَّرةً: القيمُ في الملفّ رموزٌ (‏`@@…@@docs/`)، والخامُ لا يبدأ بأصلٍ أبدًا.
    prod = _urls_product()
    canon = URLS["site"]
    for key in ("documentationUrl", "downloadUrl", "keyboardShortcutsUrlWin",
                "keyboardShortcutsUrlLinux", "keyboardShortcutsUrlMac"):
        url = prod.get(key)
        if not url:
            continue
        if not url.startswith(canon):
            bad("product.json:%s لا يشير إلى %s — %s" % (key, canon, url))
            continue
        path = url[len(canon):].strip("/")
        target = os.path.join(OUT, path, "index.html") if path else os.path.join(OUT, "index.html")
        if not os.path.isfile(target):
            bad("product.json:%s يشير إلى صفحةٍ لا تُبنى: %s" % (key, url))


def s43_rn01_notes_published(c):
    """ملاحظاتُ الإصدار في المخرَج حيث يطلبها المحرِّر"""
    # ── ملاحظاتُ الإصدار تُبنى مع الموقع [RN-01] ──
    # المحرِّرُ يطلب `<releaseNotesBaseUrl>/v<كبير>_<صغير>.md`، والفشلُ عنده صامت: جلبٌ يسقط فيرتدّ
    # القارئُ إلى صفحةٍ في المتصفّح. فيُقاس المخرَجُ لا المولِّد: القاعدةُ تحت الموقع، وفي `notes/`
    # ملفٌّ لكلّ مصدرٍ في `release-notes/` لا أقلّ ولا أكثر، وكلٌّ هو مصدرُه مُصيَّرًا بلا رمزٍ باقٍ.
    _um = urls_mod()
    base = _urls_product().get("releaseNotesBaseUrl", "")
    check(base == URLS["site"] + "notes",
          lambda: "releaseNotesBaseUrl = %r لا %r — المحرِّرُ يطلب ملاحظاتٍ لا يبنيها الموقع [RN-01]"
          % (base, URLS["site"] + "notes"))
    src = os.path.join(ROOT, "release-notes")
    want = sorted(n for n in os.listdir(src) if n.startswith("v") and n.endswith(".md"))
    out_dir = os.path.join(OUT, "notes")
    got = sorted(os.listdir(out_dir)) if os.path.isdir(out_dir) else []
    check(want and got == want,
          lambda: "ملاحظاتُ المخرَج %s لا تطابق release-notes/ %s [RN-01]" % (got, want))
    for name in want:
        p = os.path.join(out_dir, name)
        if not os.path.isfile(p):
            continue
        with open(p, encoding="utf-8", newline="") as f:
            built = f.read()
        with open(os.path.join(src, name), encoding="utf-8", newline="") as f:
            raw = f.read()
        check(built == _um.render(raw), lambda: "notes/%s يخالف مصدرَه المُصيَّر [RN-01]" % name)
        check(not _um.LOOSE.search(built), lambda: "notes/%s يحمل رمزَ عنوانٍ غيرَ مُصيَّر [RN-01]" % name)
        check(re.match(r"#\s", built), lambda: "notes/%s لا يبدأ بـ«# » [RN-01]" % name)


def s51_upd01_update_feed(c):
    """تغذيةُ المحدِّث في المخرَج تطابق المانيفست"""
    # ── [UPD-01] ما يقرؤه المحدِّث هو ما في releases.json ──
    # المحدِّثُ يُسقط التغذيةَ **صامتًا** إن نقصها `url` أو `version` أو `productVersion`، أو
    # `timestamp` والمهلةُ غيرُ صفر — فلا يرى المستخدمُ تحديثًا ولا خطأ، ولا نحن. ويشغّل ما ينزّله
    # بعد مقابلته بـ`sha256hash` إن وُجدت، وبلا فحصٍ إن غابت. فيُقاس المخرَجُ مستقلًّا عن المولِّد:
    # الحسابُ هنا مكتوبٌ ثانيةً (الوقتُ بـ`datetime`، ومعرّفُ البناء بـ`sha1` كما في `version.sh`).
    # والفروعُ التي يرفض فيها المولِّدُ مانيفستًا فاسدًا لا تبلغها هذه الأقسام (البناءُ يفشل قبلها)؛
    # يقيسها `tests/docs/test_update_feed.py`، وما هنا خطُّ دفاعٍ ثانٍ مع `--no-build`.
    import datetime
    import hashlib
    with open(os.path.join(SITE, "data", "releases.json"), encoding="utf-8") as f:
        rel = json.load(f)
    root = URLS["update_feed"]
    check(root.startswith(URLS["site"]), lambda: "update_feed خارجَ الموقع: %s [UPD-01]" % root)
    feed_dir = os.path.join(OUT, *root[len(URLS["site"]):].split("/"))
    got = set()
    for d, _, files in os.walk(feed_dir):
        for n in files:
            got.add(os.path.relpath(os.path.join(d, n), feed_dir).replace(os.sep, "/"))
    want = {}
    ver = rel.get("version")
    if ver and rel.get("assets"):
        check(re.fullmatch(r"[0-9]+\.[0-9]+\.[0-9]+", ver),
              lambda: "releases.json:version %r ليس X.Y.Z — يحذف المحدِّثُ ما بعد الثالث [UPD-01]" % ver)
        try:
            ts = int(datetime.datetime.strptime(rel.get("published") or "", "%Y-%m-%dT%H:%M:%SZ")
                     .replace(tzinfo=datetime.timezone.utc).timestamp() * 1000)
        except ValueError:
            ts = None
            bad("releases.json:published ليس وقتًا UTC — المحدِّثُ لا يبدأ المهلةَ فلا يحدّث أبدًا [UPD-01]")
        build = hashlib.sha1((str(ver) + "\n").encode("utf-8")).hexdigest()
        common = {"name": ver, "version": build, "productVersion": ver, "timestamp": ts}
        assets_root = str(rel.get("origin") or "").rstrip("/") + "/" + str(rel.get("base") or "").lstrip("/")
        for a in rel["assets"]:
            p = str(a.get("id") or "").split("-")
            if p[0] in ("win", "linux") and len(p) < 3:
                bad("معرّفُ أصلٍ بلا معماريّةٍ أو نوع: %r [UPD-01]" % a.get("id"))
                continue
            if p[0] == "win" and p[2] == "setup":
                want["stable/win32/%s/user/latest.json" % p[1]] = dict(
                    common, url=assets_root + str(a.get("file")), sha256hash=a.get("sha256"))
            # ‏[UPD-02b] كلُّ نسخةٍ لم يثبّتها Inno تطلب `archive/` (رقعةُ 038)، ولو لم يُنشر لمعماريّتها
            # أرشيف: نسخةُ arm64 المنقولةُ مجلّدًا كانت تجد ‎404‎.
            if p[0] == "win":
                want["stable/win32/%s/archive/latest.json" % p[1]] = dict(common, url=URLS["download_page"])
            elif p[0] == "linux":
                want["stable/linux/%s/latest.json" % p[1]] = dict(common, url=URLS["download_page"])
        check(re.fullmatch(r"[0-9a-f]{40}", str(rel.get("commit") or "")),
              lambda: "releases.json بلا `commit` كامل — يكتبه publish_release.sh [UPD-01]")
    check(not any("/darwin/" in "/" + g for g in got),
          lambda: "تغذيةٌ لماك: Squirrel.Mac يرفض تطبيقًا غيرَ موقَّع، فيَعِد المحدِّثُ ولا يفي [UPD-01]")
    check(got == set(want), lambda: "تغذياتُ المخرَج %s لا تطابق أصولَ releases.json %s [UPD-01]"
          % (sorted(got), sorted(want)))
    for rel_path in sorted(set(want) & got):
        with open(os.path.join(feed_dir, *rel_path.split("/")), encoding="utf-8") as f:
            feed = json.load(f)
        for k in ("url", "version", "productVersion", "timestamp"):
            check(feed.get(k), lambda: "%s بلا %s — يُسقطها المحدِّثُ صامتًا [UPD-01]" % (rel_path, k))
        if rel_path.endswith("/user/latest.json"):
            check(re.fullmatch(r"[0-9a-f]{64}", str(feed.get("sha256hash") or "")),
                  lambda: "%s:sha256hash ليس 64 خانةً ستّ عشريّةً صغيرة — يتخطّى المحدِّثُ الفحصَ أو يفشل [UPD-01]"
                  % rel_path)
            check(str(feed.get("url") or "").startswith("https://"),
                  lambda: "%s:url ليس https [UPD-01]" % rel_path)
            # ‏[UPD-02b] رقعةُ 038 ترفض مثبِّتًا خارج `updateDownloadPrefix` (‏`downloads`): أصولٌ منشورةٌ
            # من مستودعٍ آخر تُرفَض عند كلّ مستخدمٍ صامتًا إلّا من السجلّ.
            check(str(feed.get("url") or "").startswith(URLS["downloads"]),
                  lambda: "%s:url خارجَ بادئة downloads (%s) — يرفضه المحدِّث [UPD-02b]"
                  % (rel_path, URLS["downloads"]))
            # وما بعد البادئة وسمٌ ثمّ ملفٌّ بحروف رقعة 038، بلا مقطعٍ من نقاطٍ وحدها يطبّعه WHATWG.
            _rest = str(feed.get("url") or "")[len(URLS["downloads"]):].split("/")
            check(len(_rest) == 2 and all(re.fullmatch(r"[A-Za-z0-9._+-]+", p) and p.strip(".") != ""
                                          for p in _rest),
                  lambda: "%s:url ما بعد البادئة %r ليس وسمًا ثمّ ملفًّا تقبله رقعةُ 038 [UPD-02b]"
                  % (rel_path, "/".join(_rest)))
        for k, v in sorted(want[rel_path].items()):
            check(feed.get(k) == v, lambda: "%s:%s = %r لا %r [UPD-01]" % (rel_path, k, feed.get(k), v))
        check(set(feed) == set(want[rel_path]),
              lambda: "%s يحمل حقولًا غيرَ المنتظرة: %s [UPD-01]" % (rel_path, sorted(set(feed) ^ set(want[rel_path]))))


class _DlList(HTMLParser):
    """سطورُ قائمة الملفّات المخبوزة كما يعيدها الصندوق: لكلّ عنصرٍ وسمُه ونصُّه ورابطُه واسمُه."""

    def __init__(self):
        super().__init__()
        self.rows, self.stack = [], []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        row = [tag, "", a.get("href", ""), a.get("aria-label", "")]
        self.stack.append(row)
        if tag in ("h3", "b", "span", "bdi", "code", "a"):
            self.rows.append(row)

    def handle_data(self, data):
        for row in self.stack:
            row[1] += data

    def handle_endtag(self, tag):
        self.stack.pop()


def s60_dsn05_download(c):
    # ── [DSN-05] صفحةُ التنزيل: بطاقةُ نظام الزائر، والملفّاتُ مجموعاتٍ ببصماتها، و«أوّلُ تشغيل» مطويًّا ──
    dl = read("download/index.html")
    with open(os.path.join(SITE, "data", "releases.json"), encoding="utf-8") as f:
        assets = {a["id"]: a for a in json.load(f)["assets"]}
    node = shutil.which("node")
    need(node, lambda: "[DSN-05] ‏node غائب: سلوكُ صفحة التنزيل لا يُقاس")
    visits = _dl_sandbox(node).get("visits", {})
    need(len(visits) == _DL_VISITS, lambda: "[DSN-05] الصندوقُ زار %d من %d" % (len(visits), _DL_VISITS))

    # القائمةُ المخبوزة هي ما يرسمه السكربت سطرًا بسطر، وبصمتُها كاملةٌ بلا قصٍّ ولا زرٍّ لا يعمل بلا سكربت.
    m = re.search(r'<div data-dl-table>(.*?)</div></section>', dl, re.S)
    need(m, lambda: "[DSN-05] قائمةُ الملفّات غائبةٌ عن الصفحة المخبوزة")
    baked = _DlList()
    baked.feed(m.group(1))
    drawn = visits["windows"]["list"]
    diff = [(b, d) for b, d in zip(baked.rows, drawn) if b != d]
    check(baked.rows == drawn, lambda: "[DSN-05] قائمةُ السكربت غيرُ المخبوزة (%d و%d عنصرًا): %s"
          % (len(drawn), len(baked.rows), diff[:1]))
    check('class="hash cut"' not in m.group(1) and "<button" not in m.group(1),
          "[DSN-05] البصمةُ مقصوصةٌ أو زرُّها ظاهرٌ في الصفحة بلا سكربت")
    check([r[1] for r in baked.rows if r[0] == "h3"] == ["ويندوز", "لينكس", "ماك"],
          "[DSN-05] الملفّاتُ ليست ثلاثَ مجموعاتٍ: ويندوز ولينكس وماك")
    check(any(r[1] == "لم يُبنَ بعد لهذا الإصدار" for r in visits["no-arm64-asset"]["list"]),
          "[DSN-05] منصّةٌ بلا أصلٍ في الإصدار تختفي من القائمة بدل أن تقول إنّها لم تُبنَ")

    # نصُّ الزرّ مع ملفّه، والنصوصُ مكتوبةٌ هنا لا مقروءةٌ من site.json: `as_other` يُعرض في بطاقة المنصّة الأخرى،
    # وعكسُه ينزّل لصاحب معالج Intel ما لا يعمل عنده.
    named = {
        "win-x64-setup": "ويندوز 10 و11، مثبِّت exe", "win-x64-zip": "ويندوز 10 و11، محمول zip",
        "win-arm64-setup": "ويندوز ARM64، مثبِّت exe", "linux-x64-deb": "أوبنتو ودبيان، حزمة deb",
        "linux-x64-rpm": "فيدورا وRHEL، حزمة rpm", "linux-x64-tar": "لينكس x64، محمول tar.gz",
        "mac-arm64": "معالج Apple، أرشيف zip", "mac-x64": "معالج Intel، أرشيف zip",
    }
    rows = {r[2].rsplit("/", 1)[-1]: r[3] for r in drawn if r[0] == "a" and r[3]}
    wrong = {i: rows.get(assets[i]["file"]) for i, n in named.items()
             if i in assets and rows.get(assets[i]["file"]) != "نزِّل " + n}
    check(not wrong, lambda: "[DSN-05] اسمُ السطر في القائمة لا يوافق ملفَّه: %s" % wrong)

    # البطاقة: (زرُّها، زرُّ بديلها، ما في نصّها، ما ليس فيه). والأصولُ من المانيفست، فغيابُ أحدها يُسقط توقّعَه.
    win, arm = ("win-x64-setup", "نزِّل المثبِّت"), ("win-arm64-setup", "نزِّل المثبِّت")
    deb, rpm = ("linux-x64-deb", "نزِّل حزمةَ deb"), ("linux-x64-rpm", "نزِّل حزمةَ rpm")
    apple, intel = ("mac-arm64", "نزِّل لمعالج Apple"), ("mac-x64", "نزِّل لمعالج Intel")
    cards = {
        "windows": (win, ("win-arm64-setup", "نزِّل لأجهزة ARM64"), "أجهزة x64", None),
        "windows-arm64": (arm, ("win-x64-setup", "نزِّل لأجهزة x64"), "أجهزة ARM64", None),
        "no-arm64-asset": (win, None, "أجهزة x64", None),
        "mac": (apple, intel, "لا يخبرنا متصفّحُك", None),
        "mac-intel": (intel, apple, "بمعالج Intel", "لا يخبرنا"),
        "linux": (deb, rpm, "حزمةُ rpm", None),
        "no-rpm-asset": (deb, None, "لأوبنتو", "rpm"),
    }
    for who, (main, other, said, unsaid) in cards.items():
        if main[0] not in assets or (other and other[0] not in assets):
            continue
        card = visits[who]["pick"] or []
        links = [(x[1].rsplit("/", 1)[-1], x[0]) for x in card if len(x) == 2]
        words = " ".join(x[0] for x in card)
        system = {"win": "windows", "linux": "linux", "mac": "mac"}[main[0].partition("-")[0]]
        want = [(assets[i]["file"], text) for i, text in filter(None, (main, other))]
        want.append(("#first-run-" + system, "ما تراه في أوّل تشغيل"))
        check(links == want, lambda: "[DSN-05] بطاقةُ %s تقود إلى %s لا %s" % (who, links, want))
        check(said in words and not (unsaid and unsaid in words),
              lambda: "[DSN-05] نصُّ بطاقة %s لا يوافقه: %s" % (who, words))
        if who == "no-arm64-asset":  # أصولُه في الصندوق بلا أحجام
            check(card[-2][0] == "ما تراه في أوّل تشغيل", lambda: "[DSN-05] بطاقةٌ بلا حجمٍ يبدأ سطرُها بـ%r" % card[-2][0])
        else:
            size = "%d ميغابايت" % round(assets[main[0]]["size"] / 1e6)
            check(size in words, lambda: "[DSN-05] بطاقةُ %s بلا حجم ملفّها %s" % (who, size))
        check(visits[who]["phone"] is None, lambda: "[DSN-05] بطاقةُ الهاتف ظاهرةٌ لزائر %s" % who)
    check(visits["linux-arm64"]["pick"] is None, "[DSN-05] لينكس ARM64 يُعرض عليه ملفُّ x64 لا يعمل عنده")
    check(visits["no-intel-asset"]["pick"] is None, "[DSN-05] ماك بمعالج Intel يُعرض عليه ملفُّ Apple لا يعمل عنده")
    # الهاتف إلى محراب المتصفّح، ولكلٍّ نصُّه: iOS لم يُجرَّب [AND-03].
    got = {k: (visits[k]["pick"], visits[k]["phone"]) for k in ("android", "ios")}
    check(got == {"android": (None, [False, True]), "ios": (None, [True, False])},
          lambda: "[DSN-05] الهاتفُ لا يُوجَّه إلى محراب المتصفّح بنصّ نظامه: %s" % got)
    phone = re.search(r'data-dl-phone hidden>(.*?)</a></div></div>', dl, re.S)
    droid = re.search(r"<p data-dl-android>(.*?)</p>", phone.group(1)) if phone else None
    check(droid and "على هاتفك تجرّبه في المتصفّح" in droid.group(1), "[DSN-05] بطاقةُ أندرويد لا تقول إنّه يُجرَّب في المتصفّح")
    ios = re.search(r"<p data-dl-ios hidden>(.*?)</p>", phone.group(1)) if phone else None
    check(phone and 'href="%s"' % html.escape(URLS["app"]) in phone.group(1) and ios and "لم نجرّبه على iPhone" in ios.group(1),
          "[DSN-05] بطاقةُ الهاتف لا تقود إلى محراب المتصفّح، أو تَعِد iPhone بما لم يُجرَّب")

    # المطويّات: نظامُ الزائر مفتوح، والتي يقصدها الرابطُ تُفتح ويُنتقل إليها.
    opened = {k: v["open"] for k, v in visits.items()}
    want = {"windows": ["first-run-windows"], "linux": ["first-run-linux"], "android": [], "ios": [],
            "mac": ["first-run-linux", "first-run-mac"], "mac-intel": ["first-run-mac"]}
    check(all(opened[k] == v for k, v in want.items()),
          lambda: "[DSN-05] مطويّاتُ «أوّل تشغيل» المفتوحة %s لا %s" % ({k: opened[k] for k in want}, want))
    check(visits["mac"]["scrolled"] == ["first-run-linux"],
          "[DSN-05] رابطُ ‎#first-run-linux‎ لا ينتقل إلى مطويّته بعد فتحها")

    stuck = {k: v["follow"] for k, v in visits.items() if v["follow"] != [True, True]}
    check(not stuck, lambda: "[DSN-05] رابطٌ إلى مطويّةٍ والصفحةُ مفتوحة لا يفتحها (أوّلَ مرّة، ثمّ ثانيةً بعد إغلاقها): %s" % stuck)

    # النسخ: البصمةُ كاملةً، ويُقال إنّها نُسخت؛ وإن مُنعت الحافظةُ تُبسَط وتُحدَّد ويُقال ذلك.
    sha = next((r[1] for r in baked.rows if r[0] == "code"), "")
    ok = visits["windows"]["copy"] or {}
    check(re.fullmatch("[0-9a-f]{64}", sha) and ok.get("written") == [sha],
          lambda: "[DSN-05] زرُّ البصمة لا ينسخها كاملة: %s لا %s" % (ok.get("written"), sha))
    check(ok.get("say") == [["sr-only", "نُسخت البصمة"]] and (ok.get("label") or "").startswith("انسخ البصمة: ويندوز 10 و11"),
          lambda: "[DSN-05] زرُّ البصمة بلا اسم ملفّه أو لا يقول إنّه نسخ: %s" % ok)
    check((ok.get("text"), ok.get("later")) == ("نُسخت", "انسخ البصمة"),
          lambda: "[DSN-05] زرُّ البصمة لا يُظهر أنّه نسخ ثمّ يعود: %s" % ok)
    # ‏`fail` لا `sr-only`: الرسالةُ للمبصر أيضًا. وواحدةٌ لا اثنتان: المحدَّدةُ آخرُ ما نُقر.
    for who, why in (("linux", "الممنوع"), ("no-rpm-asset", "بلا HTTPS")):
        no = visits[who]["copy"] or {}
        check(no.get("selected", [])[-1:] == [sha] and no.get("box") == "hash",
              lambda: "[DSN-05] النسخُ %s يمرّ بلا تحديد البصمة: %s" % (why, no))
        check([x[0] for x in no.get("say", [])] == ["fail"] and "تعذّر" in no["say"][0][1],
              lambda: "[DSN-05] النسخُ %s بلا رسالةٍ ظاهرةٍ واحدةٍ عند سطره: %s" % (why, no.get("say")))

    # التحقّق: أمرُ كلّ نظامٍ في كتلته باسم ملفٍّ له، وكلُّ أمرٍ في الصفحة معزولُ الاتّجاه.
    j = dl.find('class="section dl-verify"')
    cmds = [html.unescape(x) for x in re.findall(r"<pre><code[^>]*>(.*?)</code></pre>", dl[j:dl.find("</section>", j)], re.S)]
    want = [(tool, first) for tool, first in (
        ("Get-FileHash -Algorithm SHA256 .\\", "win-"), ("sha256sum ", "linux-"), ("shasum -a 256 ", "mac-"))]
    want = [tool + next((a["file"] for i, a in assets.items() if i.startswith(p)), "<اسم الملفّ>") for tool, p in want]
    check(cmds == want, lambda: "[DSN-05] أوامرُ التحقّق %s لا %s" % (cmds, want))
    check(len(re.findall(r'<pre><code dir="ltr">', dl)) == dl.count("<pre"),
          "[DSN-05] أمرٌ في صفحة التنزيل بلا عزل اتّجاه")

    # الأنماط: القصُّ حيث الزرُّ وحدَه، والورقُ بالبصمة كاملةً والمطويّاتُ مبسوطة، والأمرُ يلتفّ على الهاتف.
    css = " ".join(read("assets/mihrab-home.css").split())
    paper = css[css.find("@media print {"):]
    check(re.findall(r"([^{}]*\.sha) \{[^}]*text-overflow", css) == [" .cut .sha"],
          "[DSN-05] البصمةُ تُقصّ خارجَ ‎.cut‎، فلا تُقرأ بلا سكربت")
    check(".cut .sha { overflow: visible; white-space: normal; }" in paper
          and ".dl-os::details-content { content-visibility: visible; display: block;" in paper,
          "[DSN-05] الورقُ يقصّ البصمةَ أو يطوي الخطوات")
    for box in (("details", {"dl-os"}, False, False), ("section", {"dl-verify"}, False, False)):
        wrap = c._css_get(c._rules, c._tokens, [box, ("pre", set(), False, False)], "white-space", 390, raw=True)
        check(wrap == "pre-wrap", lambda: "[DSN-05] الأمرُ يُقصّ على الهاتف في %s: %s" % (box[1], wrap))
    # ‏`display` يغلب سمةَ `hidden`: بطاقةُ الهاتف لزائر الحاسوب، وبطاقةٌ فارغةٌ بلا سكربت.
    shown = [sel.strip() for sels, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css) for sel in sels.split(",")
             if re.search(r"\.dl-pick(?![\w-])[^ >+~]*$", sel.strip()) and ":not([hidden])" not in sel
             and re.search(r"(?<![\w-])display:(?!\s*none)", body)]
    check(".dl-pick:not([hidden]) { display: grid;" in css and not shown,
          lambda: "[DSN-05] قاعدةٌ تُظهر البطاقةَ وهي ‎hidden‎: %s" % shown)
    side = {k: c._css_get(c._rules, c._tokens, [("pre", set(), False, False), ("button", {"copy-btn"}, False, True)], k, 1200, raw=True)
            for k in ("left", "right")}
    check(side["right"] and not side["left"], lambda: "[DSN-05] زرُّ النسخ يغطّي أوّلَ الأمر عند التحويم: %s" % side)
    touch = c._css_get(c._rules, c._tokens, [("main", {"page", "dl"}, False, False), ("button", {"copy-sha"}, False, False)],
                       "min-height", 412, coarse=True)
    check(touch is not None and touch >= 44, lambda: "[DSN-05] زرُّ «انسخ البصمة» على اللمس %r دون ‎44‎" % touch)
