# -*- coding: utf-8 -*-
"""صفحةُ 404 من كلّ أصل [W404]، وروابطُ الهويّة، وملاحظاتُ الإصدار [RN-01]، وتغذيةُ المحدِّث [UPD-01]، وصفحةُ التنزيل [DSN-05]، والصفحةُ الأولى [DSN-06].

أقسامُ `main()` القديمة بنصّها، وما أُضيف بعدها (‏`s51`)، بترتيبها في `check_site.py` (‏`SECTIONS`)."""
import html
import shutil
import subprocess
import tempfile
from html.parser import HTMLParser

from .core import *  # noqa: F401,F403


def _outside_site(page, site):
    """عناوينُ `page` التي على مضيف `site` وليست تحت مساره، مرتَّبة."""
    host = "/".join(site.split("/", 3)[:3]) + "/"
    return sorted({m.group(0) for m in re.finditer(r"https?://[^\s\"'<>)]+", page)
                   if m.group(0).startswith(host) and not (m.group(0) + "/").startswith(site)})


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
    "DSN-06": "نافذةَ محرّرٍ في الصفحة الأولى لا يقلبها زرّاها أو لا يقول نصُّها ما فيها، أو يعيد المتصفّحُ اختيارَهما بعد الرجوع، أو تنقلب وحدَها لمن طلب تقليلَ الحركة أو قبل أن تُرى، أو توقفها سحبةُ التمرير، أو تبقى على السطر المكسور ولم يختره الزائر، أو زرًّا لا يعمل بلا جافاسكربت، أو لقطةً بلا نظيرتها في السمة الأخرى أو بأبعادٍ غير أبعادها، أو حجمًا غيرَ ما في الإصدار، أو زرَّ تنزيلٍ لا يوافق جهازَ الزائر، أو يسبقه في ترتيب الصفحة ما ليس فعلَه الأوّل، أو من لا نسخةَ لمعالجه لا يُقال له، أو متنًا لا يحاذي الترويسة",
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


# زوّارُ الصندوق: ثمانيةُ أجهزة، وسبعةٌ ينقص إصدارَهم أصل.
_DL_VISITS = 15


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
    #    و`site` اليومَ بلا مسار، فلا يخالف هذه القاعدةَ عنوانٌ في الصفحة: تُجرَّب أوّلًا على موقعٍ تحت بادئة.
    _pre = "https://h.example/mihrab/"
    _got = _outside_site('<a href="https://h.example/download/"><a href="%sdocs/"><b data-base="%s">'
                         '<a href="https://other.example/x">' % (_pre, _pre[:-1]), _pre)
    check(_got == ["https://h.example/download/"], lambda: "‏`_outside_site` (‏tests/docs/site_guard/release.py) لا يعضّ على موقعٍ "
          "تحت بادئة: وجد %s، والمنتظَرُ ['https://h.example/download/'] وحده [W404]" % _got)
    off = _outside_site(nf, URLS["site"])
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
                "keyboardShortcutsUrlLinux", "keyboardShortcutsUrlMac", "privacyStatementUrl"):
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


def _mb(asset):
    return "%d ميغابايت" % round(asset["size"] / 1e6)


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
        # وحجمُ كلّ ملفٍّ في زرّه. و`no-arm64-asset` أصولُه في الصندوق بلا أحجام، فأزرارُه أسماؤها وحدَها.
        want = [(assets[i]["file"], text if who == "no-arm64-asset" else "%s %s" % (text, _mb(assets[i])))
                for i, text in filter(None, (main, other))]
        want.append(("#first-run-" + system, "ما تراه في أوّل تشغيل"))
        check(links == want, lambda: "[DSN-05] بطاقةُ %s تقود إلى %s لا %s" % (who, links, want))
        check(said in words and not (unsaid and unsaid in words),
              lambda: "[DSN-05] نصُّ بطاقة %s لا يوافقه: %s" % (who, words))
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
    check(ios and '<a href="%s/issues/new">فأخبرنا</a>' % html.escape(URLS["repo"].rstrip("/")) in ios.group(1),
          "[DSN-05] من جرّبه على iPhone لا يجد أين يخبرنا")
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


def _all(node, tag, cls=None):
    """كلُّ عنصرٍ بوسمه (وصنفه) في شجرة `_page_tree`، بترتيب الصفحة."""
    out = []
    for kid in node[2]:
        if not isinstance(kid, str):
            if kid[0] == tag and (cls is None or cls in kid[1].get("class", "").split()):
                out.append(kid)
            out += _all(kid, tag, cls)
    return out


def _text(node):
    return "".join(k if isinstance(k, str) else _text(k) for k in node[2])


def s61_dsn06_home(c):
    # ── [DSN-06] الصفحةُ الأولى: نافذةٌ ينقلب اتّجاهُها، ولقطتان بالسمتين، وزرُّ تنزيلٍ لجهاز الزائر ──
    home = read("index.html")
    tree = _page_tree(home)[0]
    with open(os.path.join(SITE, "data", "releases.json"), encoding="utf-8") as f:
        release = json.load(f)
    assets = {a["id"]: a for a in release["assets"]}
    node = shutil.which("node")
    need(node, lambda: "[DSN-06] ‏node غائب: سلوكُ الصفحة الأولى لا يُقاس")

    # المخبوز: محراب بنصّه، ولا زرَّ لا يعمل بلا سكربت.
    say, codes = _all(tree, "p", "say"), _all(tree, "div", "win-code")
    need(len(say) == 1 and [x[1].get("data-file") for x in codes] == ["md", "py"],
         lambda: "[DSN-06] نافذةُ المحرّر غائبةٌ عن الصفحة الأولى أو بغير ملفّيها")
    lines = {(f, d): say[0][1].get("data-%s-%s" % (f, d), "") for f in ("md", "py") for d in ("rtl", "ltr")}
    check(len(set(lines.values())) == 4 and all(lines.values()), lambda: "[DSN-06] لا أربعَ جملٍ لأربع حالاتِ النافذة: %s" % lines)
    baked = [(x[1].get("dir"), "hidden" in x[1]) for x in codes]
    check(_text(say[0]) == lines["md", "rtl"] and baked == [("rtl", False), ("ltr", True)],
          lambda: "[DSN-06] النافذةُ بلا سكربتٍ ليست محرابًا بنصّه: %s، «%s»" % (baked, _text(say[0])))
    bare = re.search(r'<noscript><style>([^<]*)\{display:none\}</style></noscript><div class="flip">', home)
    check(bare and set(bare.group(1).split(",")) == {".flip-pick", ".win-side button"} and "<noscript><span>ملاحظات.md</span>" in home,
          "[DSN-06] أزرارُ النافذة ظاهرةٌ بلا جافاسكربت ولا تفعل شيئًا")
    picks = [x[1] for x in _all(tree, "input") if x[1].get("name") == "flip"]
    check([x.get("value") for x in picks] == ["ltr", "rtl"] and all(x.get("autocomplete") == "off" for x in picks),
          "[DSN-06] المتصفّحُ يعيد اختيارَ زرّ القلب بعد الرجوع، فيخالف النافذة")
    # وسكربتا الصفحتين: بلاهما كلُّ ما يقيسه الصندوقان لا يعمل عند أحد.
    for page, want in (("index.html", ["docs.js", "site.js", "home.js"]), ("download/index.html", ["docs.js", "site.js"])):
        has = [x.rsplit("/", 1)[-1] for x in re.findall(r'<script src="([^"]*)" defer>', read(page))]
        check(has == want, lambda: "[DSN-06] ‏%s يحمّل %s لا %s" % (page, has, want))
    # وبابُ محراب المتصفّح وروابطُ الخطوات.
    app = html.escape(URLS["app"].rstrip("/"))
    doors = [x[1]["href"].rstrip("/") for x in _all(tree, "a") if "data-dl-app" in x[1] or _text(x) == "افتحه الآن"]
    check(doors == [app, app], lambda: "[DSN-06] «جرّبه في المتصفّح» و«افتحه الآن» يقودان إلى %s لا %s" % (doors, app))
    with open(os.path.join(SITE, "data", "site.json"), encoding="utf-8") as f:
        told = json.load(f)
    links = [(x[1]["href"], _text(x)) for box in _all(tree, "ol", "steps") for x in _all(box, "a")]
    want = [("./%s/" % s["href"], s["more"]) for s in told["steps"]]
    check(links == want and all(os.path.isfile(os.path.join(OUT, h, "index.html")) for h, _ in links),
          lambda: "[DSN-06] روابطُ الخطوات %s لا %s، أو إلى صفحةٍ غائبة" % (links, want))
    # واسمُ العمود في كلّ خليّة: على أضيق الشاشات هو وحدَه ما يقول لمن القيمة.
    cols = [[x[1].get("data-l") for x in _all(row, "td")] for box in _all(tree, "tbody") for row in _all(box, "tr")]
    check(cols == [["المتصفّح", "المكتب"]] * len(told["compare"]), lambda: "[DSN-06] خلايا الجدول بلا اسم عمودها: %s" % cols)
    # والسطرُ الذي تصفه الجمل هو المعلَّم، وفيه اسمُ ملفٍّ لاتينيٌّ بين عربيّتين: بلاه لا ينشقّ شيء.
    hit = _all(tree, "div", "hit")
    check(len(hit) == 1 and re.search(r"^3[\u0600-\u06FF ]+`zakat\.py`، [\u0600-\u06FF ]+\.$", _text(hit[0])),
          lambda: "[DSN-06] السطرُ المعلَّم ليس السطرَ 3 الذي تصفه الجمل: %s" % [_text(x) for x in hit])

    # السلوك في الصندوق: كلُّ حالةٍ يوافق زرُّها ونصُّها وأشرطتُها اتّجاهَ ملفّها.
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "home.json"), "w", encoding="utf-8") as f:
            json.dump(tree, f)
        r = subprocess.run([node, os.path.join(ROOT, "tests", "docs", "home_sandbox.js"),
                            os.path.join(OUT, "assets", "home.js"), os.path.join(tmp, "home.json")],
                           capture_output=True, encoding="utf-8", errors="replace", timeout=60)
    need(r.returncode == 0, lambda: "[DSN-06] صندوقُ home.js رمى: %s" % r.stderr[-300:])
    got = json.loads(r.stdout)

    def looks(d, f="md", live="polite"):
        name, lang = {"md": ("ملاحظات.md", "Markdown"), "py": ("zakat.py", "Python")}[f]
        return {"ltr": d == "ltr", "swap": False, "pick": d, "say": lines[f, d], "live": live, "tab": name, "lang": lang,
                "pressed": "true,false" if f == "md" else "false,true", "codes": d + ",-" if f == "md" else "-,ltr",
                "around": ",".join([d] * 3)}

    def same(name, seen, want):
        diff = [{k: (x.get(k), w[k]) for k in w if x.get(k) != w[k]} for x, w in zip(seen, want)]
        check(not any(diff) and len(seen) == len(want), lambda: "[DSN-06] النافذةُ %s ليست كما يُنتظَر (ما هي، ما يُنتظَر): %s" % (name, diff))
    same("في عرضها الأوّل", [got["show"][0], got["show"][-1]], [looks("ltr", live=None), looks("rtl")])
    same("حين يختار الزائر", got["chosen"][1:], [looks("rtl"), looks("rtl", "py"), looks("ltr", "py")])
    same("حين يُنقر «محراب» والعرضُ يجري", got["during"], [looks("rtl")])
    same("حين يُفتح ملفٌّ وهي تنقلب", got["quick"][:1], [looks("rtl", "py")])
    same("لمن طلب تقليلَ الحركة", got["still"][:2], [looks("rtl"), looks("ltr")])
    same("في متصفّحٍ بلا مراقب", [got["noEye"]], [looks("rtl")])
    check(got["watched"] and got["unseen"] == [] and got["wait"] == [5000] and got["gone"],
          lambda: "[DSN-06] العرضُ يبدأ قبل أن يُرى السطر أو يتكرّر: %s" % {k: got[k] for k in ("watched", "unseen", "wait", "gone")})
    check(got["started"] == [[True, True], [False, True]],
          lambda: "[DSN-06] النافذةُ تنزلق عند التحميل أو تبقى بلا حركةٍ بعده: %s" % got["started"])
    check(got["swiped"] == [1, None], lambda: "[DSN-06] سحبةُ التمرير توقف العرض: %s" % got["swiped"])
    check(got["quick"][1] == 0 and got["still"][2] == 0, "[DSN-06] مؤقّتٌ يبقى بعد أن استقرّت النافذة")
    stuck = {k: v for k, v in got["touched"].items() if v != ["rtl", -1, True, looks("rtl", "py" if k == "file click" else "md")]}
    check(len(got["touched"]) == 11 and not stuck, lambda: "[DSN-06] النافذةُ تبقى على السطر المكسور بعد أن لمسها الزائر: %s" % stuck)
    check(got["english"] == [0, looks("ltr"), looks("ltr")],
          lambda: "[DSN-06] من اختار الإنجليزيَّ بنفسه لا يبقى عليه: %s" % got["english"])
    check(got["slipped"] == [["ltr", [5000], looks("rtl")]] * 2,
          lambda: "[DSN-06] ضغطٌ على زرٍّ لم يصر نقرًا يقلب النافذةَ تحت الإصبع أو يوقفها: %s" % got["slipped"])

    # الأنماط: الأشرطةُ تعبر إلى الجهة الأخرى، ولا حركةَ لمن طلب تقليلَها.
    css = " ".join(read("assets/mihrab-home.css").split())
    for vw in (1200, 390):
        side = {}
        for d in ("rtl", "ltr"):
            win = [("div", {"win"} | ({"ltr"} if d == "ltr" else set()), False, True)]
            get = lambda cls, prop: c._css_get(c._rules, c._tokens, win + [("div", {cls}, False, False)], prop, vw, raw=True)
            side[d] = (get("win-act", "left"), get("win-ed", "margin-left"), get("win-ed", "margin-right"), get("win-side", "left"))
        check(side["rtl"][0].startswith("calc(100% -") and re.fullmatch(r"\d+px", side["ltr"][0])
              and side["ltr"][1] == side["rtl"][2] and side["ltr"][2] == "0",
              lambda: "[DSN-06] شريطُ النشاط لا ينتقل إلى الجهة الأخرى على %d: %s" % (vw, side))
        # والملفّان بجانبه على الحاسوب، فينتقلان معه؛ وعلى الهاتف شريطٌ بعرض النافذة تحت النصّ في الحالين.
        files = side["rtl"][3], side["ltr"][3]
        check(files[0].startswith("calc(100% -") and re.fullmatch(r"\d+px", files[1]) if vw == 1200 else files == ("6px", "6px"),
              lambda: "[DSN-06] الملفّان في غير موضعهما على %d (محراب، ثمّ الإنجليزيّ): %s" % (vw, files))
    check(re.search(r"@media \(prefers-reduced-motion: reduce\) \{ \.win-act, \.win-side, \.win-ed, \.win-code \{ transition: none; \} \}", css),
          "[DSN-06] النافذةُ تتحرّك لمن طلب تقليلَ الحركة")
    check(c._css_get(c._rules, c._tokens, [("main", {"page", "home"}, False, False), ("section", {"front"}, True, False)], "background", 794, prn=True, raw=True) == "none",
          "[DSN-06] خلفيّةُ المطلع الداكنةُ تُطبَع تحت نصٍّ أسود")
    # الزرُّ الأصليُّ شفّاف: ما يراه الزائرُ من تركيزه واختياره على اسمه.
    for state, look in ((":focus-visible", "outline: 2px solid"), (":checked", "background: var(--accent); color: var(--bg);")):
        check(".flip-pick label:has(%s) { %s" % (state, look) in css, lambda: "[DSN-06] زرُّ القلب لا يُظهر ‎%s‎" % state)
    # و`display` على ملفٍّ يغلب سمةَ `hidden`، فيظهر الملفّان معًا.
    loud = [sel.strip() for sels, body in re.findall(r"([^{}]+)\{([^{}]*)\}", css) for sel in sels.split(",")
            if re.search(r"\.win-code(?![\w-])[^ >+~]*$", sel.strip()) and re.search(r"(?<![\w-])display:(?!\s*none)", body)]
    check(not loud, lambda: "[DSN-06] قاعدةٌ تُظهر الملفَّ وهو ‎hidden‎: %s" % loud)
    check(".win.start :is(.win-act, .win-side, .win-ed, .win-code) { transition: none; }" in css,
          "[DSN-06] أشرطةُ النافذة تنزلق عند تحميل الصفحة")
    check(".win.swap :is(.win-code, .win-side) { opacity: 0; }" in css, "[DSN-06] أسماءُ الملفّات تقفز ظاهرةً والنافذةُ تنقلب")
    touch = lambda path, prop: c._css_get(c._rules, c._tokens, path, prop, 412, coarse=True)
    tap = touch([("div", {"win-side"}, False, False), ("button", set(), False, False)], "min-height")
    step = [("ol", {"steps"}, False, False), ("a", set(), False, True)]
    pad = [touch(step, k) for k in ("padding-top", "padding-bottom")]
    inline = c._css_get(c._rules, c._tokens, step, "display", 412, coarse=True, raw=True)
    check(tap is not None and tap >= 44, lambda: "[DSN-06] زرُّ الملفّ على اللمس %r دون ‎44‎" % tap)
    check(None not in pad and sum(pad) >= 24 and inline == "inline-block",
          lambda: "[DSN-06] رابطُ الخطوة على اللمس حشوُه %s و`display: %s`: دون ‎44‎" % (pad, inline))
    # وزرُّ البطاقة على 320 لا يسع اسمَه وحجمَه: ينزل الحجمُ تحته سطرًا كاملًا، لا «156» في سطرٍ و«ميغابايت» في آخر.
    btn = [("div", {"dl-pick"}, False, False), ("a", {"btn", "btn-ghost"}, False, False)]
    fold = (c._css_get(c._rules, c._tokens, btn, "flex-wrap", 320, raw=True),
            c._css_get(c._rules, c._tokens, btn + [("span", {"sz"}, False, True)], "white-space", 320, raw=True))
    check(fold == ("wrap", "nowrap"), lambda: "[DSN-06] حجمُ الملفّ في زرّ البطاقة ينقسم على الهاتف الضيّق: %s" % (fold,))
    # والمتنُ بعرض لوح الترويسة في الصفحتين.
    bar = c._css_get(c._rules, c._tokens, [("header", {"site-header"}, False, False)], "max-width", 1440) - 32
    for name, path in (("التنزيل", [("main", {"page", "dl"}, False, False)]),
                       ("الأولى", [("main", {"page", "home"}, False, False), ("section", {"sec", "in"}, False, False)])):
        wide = c._css_get(c._rules, c._tokens, path, "max-width", 1440)
        check(wide and wide - 48 == bar, lambda: "[DSN-06] متنُ الصفحة %s ‏%s لا يحاذي لوحَ الترويسة %g" % (name, wide and wide - 48, bar))

    # اللقطات: لكلٍّ نظيرتُها في السمة الأخرى، وأبعادُها نسبةُ ملفّها، ولا تنزل المخفيّة.
    shots = _all(tree, "div", "show")
    check(len(shots) >= 2, "[DSN-06] لقطاتُ الصفحة الأولى غائبة")
    for box in shots:
        imgs = [x[1] for x in _all(box, "img")]
        names = [x["src"].rsplit("/", 1)[-1] for x in imgs]
        check([x.get("class") for x in imgs] == ["only-d", "only-l"] and names[0].replace("-dark.", "-light.") == names[1] != names[0]
              and all(x.get("loading") == "lazy" for x in imgs),
              lambda: "[DSN-06] لقطةٌ بلا نظيرتها في السمة الأخرى أو تُنزَّل معها: %s" % names)
        for x in imgs:
            with open(os.path.join(OUT, x["src"]), "rb") as f:
                head = f.read(30)
            real = ([int.from_bytes(head[k:k + 3], "little") + 1 for k in (24, 27)] if head[12:16] == b"VP8X"
                    else [int.from_bytes(head[k:k + 2], "little") & 0x3FFF for k in (26, 28)])
            shown = int(x["width"]), int(x["height"])
            check(abs(shown[1] - real[1] * shown[0] / real[0]) < 1,
                  lambda: "[DSN-06] أبعادُ %s في الصفحة %s وملفُّها %s: التخطيطُ يقفز" % (x["src"], shown, real))
    # الأرقام من المانيفست.
    sizes = [round(a["size"] / 1e6) for a in assets.values()]
    desk = [_text(x) for x in _all(tree, "td") if "ميغابايت" in _text(x) and x[1].get("data-l") == "المكتب"]
    check(desk == ["%d إلى %d ميغابايت بحسب نظامك" % (min(sizes), max(sizes))],
          lambda: "[DSN-06] حجمُ نسخ المكتب في الجدول %s لا ما في الإصدار" % desk)
    meta = _all(tree, "p", "cta-meta")
    check(meta and _text(meta[0]).startswith("الإصدار %s. " % release["version"]) and 'data-dl-meta>' in home,
          lambda: "[DSN-06] الصفحةُ الأولى بلا سكربتٍ لا تذكر الإصدار %s" % release["version"])

    # زرُّ التنزيل لكلّ زائر: ملفُّه حين نعرفه، وصفحةُ التنزيل حيث يُختار، ومحرابُ المتصفّح أوّلًا حيث لا نسخة.
    visits = _dl_sandbox(node)["visits"]
    page, files, every = "../download/", "../download/#files", "كلُّ الأنظمة والملفّات"
    lacking = "لا نسخةَ لمعالج جهازك في الإصدار %s" % release["version"]
    want = {
        "windows": ("win-x64-setup", "نزِّل لويندوز", "dl", "أجهزة x64"), "windows-arm64": ("win-arm64-setup", "نزِّل لويندوز", "dl", "أجهزة ARM64"),
        "no-arm64-asset": ("win-x64-setup", "نزِّل لويندوز", "dl", "أجهزة x64"),
        "mac": (None, "نزِّل لماك", "dl", "تختار المعالجَ في الصفحة التالية."), "mac-intel": ("mac-x64", "نزِّل لماك", "dl", "بمعالج Intel"),
        "mac-intel-late": ("mac-x64", "نزِّل لماك", "dl", "بمعالج Intel"),
        "linux": (None, "نزِّل للينكس", "dl", "تختار الحزمةَ في الصفحة التالية."),
        "linux-arm64": (None, every, "app", "لا نسخةَ للينكس على ARM64 بعد. "),
        "linux-arm64-bare": (None, every, "app", "لا نسخةَ للينكس على ARM64 بعد. "),
        "no-intel-asset": (None, every, "app", lacking + ". "), "no-x64-asset": (None, every, "app", lacking + ". "),
        "no-mac-asset": (None, every, "dl", "لا بناءَ جاهزٌ لماك في الإصدار"),
        "android": (None, "نسخُ الحاسوب", "app", "يعمل على جهازك"), "ios": (None, "نسخُ الحاسوب", "app", "لم نجرّبه على iPhone"),
    }
    for who, (asset, text, first, said) in want.items():
        if asset and asset not in assets:
            continue
        seen = visits[who]["home"]
        if asset and who != "no-arm64-asset":
            text += " " + _mb(assets[asset])
        need_href = assets[asset]["file"] if asset else page
        check((seen["text"], seen["direct"], seen["first"]) == (text, bool(asset), first)
              and (seen["href"].rsplit("/", 1)[-1] if asset else seen["href"]) == need_href,
              lambda: "[DSN-06] زرُّ الصفحة الأولى لزائر %s: %s لا %s" % (who, seen, (text, need_href, first)))
        check(seen["order"] == ("app,dl" if first == "app" else "dl,app"),
              lambda: "[DSN-06] الفعلُ الأوّلُ لزائر %s ليس أوّلَ الزرّين في الصفحة: %s" % (who, seen["order"]))
        check(who != "mac-intel-late" or seen["kept"], "[DSN-06] زرُّ التنزيل يفقد التركيزَ حين يُنقل")
        check(said in seen["meta"], lambda: "[DSN-06] سطرُ الزرّ لزائر %s لا يوافقه: %s" % (who, seen["meta"]))
        if who in ("windows", "mac", "linux"):
            check(seen["links"] == [[every, files]], lambda: "[DSN-06] زائرُ %s لا يجد بقيّةَ الملفّات: %s" % (who, seen["links"]))
    # ومن لا نسخةَ لمعالجه تقول له صفحةُ التنزيل كذلك، ولا أحدَ غيره. ولا تُذكر حزمُ لينكس إن لم تكن في القائمة.
    app_left = "ويبقى لك محرابُ المتصفّح."
    arm = "لا نسخةَ للينكس على ARM64 بعد"
    want = {"linux-arm64": [arm, "حزمُ لينكس أدناه لأجهزة x64، ولا تعمل على جهازك. " + app_left],
            "linux-arm64-bare": [arm, app_left], "no-intel-asset": [lacking, app_left], "no-x64-asset": [lacking, app_left]}
    told = {k: v["none"] for k, v in visits.items() if v["none"]}
    check(told == want, lambda: "[DSN-06] «لا نسخةَ» في صفحة التنزيل: %s لا %s" % (told, want))
    none = re.search(r'data-dl-none hidden>(.*?)</a></div></div>', read("download/index.html"), re.S)
    check(none and 'href="%s"' % html.escape(URLS["app"]) in none.group(1), "[DSN-06] من لا نسخةَ لمعالجه لا يجد محرابَ المتصفّح")
