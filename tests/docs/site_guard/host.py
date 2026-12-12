# -*- coding: utf-8 -*-
"""إعدادُ المضيف الثابت في المخرَج: الترويساتُ والتحويلات [HOST-01/02].

يقيس ما في `site/public/_headers` و`_redirects` كما سيقرؤه المضيف، لا ما في المولِّد: الحارسُ
لا يستورد `sitegen/host.py`، فقيمةٌ تُرخى هناك تظهر هنا. والنصُّ وحده يُقاس هنا؛ وما يرسله المضيفُ
فعلًا (هل يستبدل النوعَ أم يُلحقه، وهل يتقدّم التحويلُ على الملفّ) سؤالٌ لمِجسّ الحيّ."""
from urllib.parse import urlsplit

from .core import *  # noqa: F401,F403

# الوسومُ التي تحرسها أقسامُ هذه الوحدة، بما يمسكه كلٌّ منها — منها يُولَّد جدولُها في
# `site/dev/checks.md` (‏`python tests/docs/check_site.py --list`)، ويحرس التطابقَ [GRD-03].
TAGS = {
    "HOST-01": "سياسةَ أمانٍ (CSP) في `_headers` تخالف المكتوبةَ في `host.py` توجيهًا توجيهًا، أو ترويسةً مكرَّرةً في كتلة، أو ترويسةَ CORS غائبةً عن ملفٍّ يُطلَب من أصلٍ آخر، أو سكربتًا أو معالجَ حدثٍ أو رابطَ `javascript:` في صفحةٍ تمنعه السياسة؛ أو HSTS غائبًا، أو بمدّةٍ دون خمس دقائق، أو بـ`includeSubDomains`/`preload` قبل قرارهما؛ أو تغذيةَ محدِّثٍ بنوعٍ غيرِ JSON أو بذاكرةٍ لا يُعاد التحقّقُ منها في كلّ طلب",
    "HOST-02": "تحويلًا في `_redirects` بصيغةٍ لا يقرؤها المضيف، أو إلى صفحةٍ ليست في المخرَج، أو يحجب ملفًّا فيه",
}

# أصلُ `site` بلا مساره: صفحةُ ‎404‎ تحمّل منه بعناوين مطلقة (انظر `sitegen/host.py`).
_SITE = "%s://%s" % urlsplit(URLS["site"])[:2]
# السياسةُ كلُّها، توجيهًا توجيهًا بقيمه كاملة: توجيهٌ يغيب يرتدّ إلى `default-src 'none'` فينكسر
# الموقعُ عند الزائر، وقيمةٌ تزيد تفتح ما لا يحتاجه؛ وتوجيهٌ لا يُنتظَر عطبٌ كذلك.
_CSP = {
    "default-src": {"'none'"},
    "script-src": {"'self'", _SITE},
    "style-src": {"'self'", "'unsafe-inline'", _SITE},
    "img-src": {"'self'", "data:", _SITE},
    "font-src": {"'self'", "data:", _SITE},
    "media-src": {"'self'"},
    "connect-src": {"'self'", _SITE},
    "manifest-src": {"'self'"},
    "base-uri": {"'none'"},
    "form-action": {"'none'"},
    "frame-ancestors": {"'none'"},
}
# ومسارٌ يُطلَب من أصلٍ آخر ⇒ ‏`Access-Control-Allow-Origin: *`.
_CORS = ("/notes/*", "/dl/*", "/assets/fonts/*")


def _parse_headers(text):
    """صيغةُ المضيف: سطرُ مسارٍ في أوّل العمود، ثمّ ‎`  الاسم: القيمة`‎ مزاحةً. يُرجع {مسار: {اسمٌ صغير: قيمة}}.
    واسمٌ يتكرّر في الكتلة عطب: المضيفُ يجمع القيمتين بفاصلة (‏`*, *` ليست قيمةً تقبلها CORS)."""
    blocks, cur = {}, None
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        if not line[0].isspace():
            if not line.startswith("/"):
                bad("[HOST-01] ‏_headers سطر %d: مسارٌ لا يبدأ بـ/: %r" % (n, line))
                cur = None
                continue
            if line in blocks:
                bad("[HOST-01] ‏_headers سطر %d: المسارُ %s مكرَّر" % (n, line))
            cur = blocks.setdefault(line, {})
            continue
        name, sep, value = line.strip().partition(":")
        if cur is None or not sep or not name.strip() or not value.strip():
            bad("[HOST-01] ‏_headers سطر %d: ترويسةٌ لا يقرؤها المضيف: %r" % (n, line))
            continue
        key = name.strip().lower()
        if key in cur:
            bad("[HOST-01] ‏_headers سطر %d: ‏%s مكرَّرةٌ في الكتلة — يجمعها المضيفُ بفاصلة" % (n, name.strip()))
        cur[key] = value.strip()
    # والمضيفُ يجمع ترويساتِ كلِّ كتلةٍ تطابق الطلب، فالاسمُ نفسُه في كتلتين متداخلتين يُجمَع كذلك:
    # ‏`/*` تطابق كلَّ مسار، و`/dl/*` تطابق `/dl/x`.
    for a in sorted(blocks):
        for b in sorted(blocks):
            if a != b and a.endswith("*") and b.startswith(a[:-1]):
                for key in sorted(set(blocks[a]) & set(blocks[b])):
                    bad("[HOST-01] ‏_headers: ‏%s في %s وفي %s المتداخلة معها — يجمعها المضيفُ بفاصلة" % (key, a, b))
    return blocks


def _csp(value):
    out = {}
    for part in value.split(";"):
        words = part.split()
        if words:
            out[words[0].lower()] = set(words[1:])
    return out


# ما يمنعه `script-src` بلا `'unsafe-inline'` ويُكتب في الصفحة: وسمُ `<script>` بلا `src` وبنوعٍ غيرِ
# البيانات، ومعالجُ حدث، ورابطُ `javascript:`.
_SCRIPT_TAG = re.compile(r"<script\b([^>]*)>", re.I)
_HSTS = re.compile(r"max-age=(\d+)")
_SRC_ATTR = re.compile(r"(?<![\w-])src\s*=", re.I)
_JSON_TYPE = re.compile(r"""(?<![\w-])type\s*=\s*["']application/(?:ld\+)?json["']""", re.I)
_HANDLER = re.compile(r"<[a-z][^>]*?\son[a-z]+\s*=", re.I)
_JS_URL = re.compile(r"""(?<![\w-])(?:href|src|action)\s*=\s*["']?\s*javascript:""", re.I)


def s44_host01_headers(c):
    """[HOST-01] الترويساتُ: السياسة، وCORS، وما تمنعه السياسةُ في الصفحات"""
    path = os.path.join(OUT, "_headers")
    need(os.path.exists(path), "[HOST-01] لا `_headers` في المخرَج: المضيفُ لا يرسل سياسةَ أمانٍ ولا CORS")
    with open(path, encoding="utf-8") as f:
        blocks = _parse_headers(f.read())

    every = blocks.get("/*", {})
    csp = _csp(every.get("content-security-policy", ""))
    check(csp, "[HOST-01] ‏`/*` بلا Content-Security-Policy")
    for d, want in sorted(_CSP.items()):
        got = csp.get(d)
        check(got == want, lambda d=d, got=got, want=want: "[HOST-01] CSP: %s = %s، والمطلوب %s" % (
            d, " ".join(sorted(got)) if got is not None else "(غائب)", " ".join(sorted(want))))
    for d in sorted(set(csp) - set(_CSP)):
        bad("[HOST-01] CSP: توجيهٌ لا يُنتظَر: %s %s" % (d, " ".join(sorted(csp[d]))))
    check(every.get("x-content-type-options", "").lower() == "nosniff",
          "[HOST-01] ‏`/*` بلا X-Content-Type-Options: nosniff")
    check(every.get("referrer-policy"), "[HOST-01] ‏`/*` بلا Referrer-Policy")
    hsts = every.get("strict-transport-security", "")
    check(_HSTS.fullmatch(hsts) and int(_HSTS.fullmatch(hsts).group(1)) >= 300,
          lambda: "[HOST-01] ‏`/*`: ‏Strict-Transport-Security = %r، والمطلوب `max-age=<ثوانٍ ≥ 300>` وحده — "
                  "‏includeSubDomains وpreload قرارٌ مستقلّ يصعب عكسُه" % hsts)

    for p in _CORS:
        check(blocks.get(p, {}).get("access-control-allow-origin") == "*",
              "[HOST-01] %s بلا Access-Control-Allow-Origin: * — يُطلَب من أصلٍ آخر فيسقط الجلب" % p)
    check(blocks.get("/notes/*", {}).get("content-type", "").lower().startswith("text/markdown"),
          "[HOST-01] /notes/* بلا Content-Type: text/markdown — مع nosniff يصير نوعٌ آخرُ تنزيلًا")
    # تغذيةُ المحدِّث [UPD-01]: مسارُها من `update_feed` في urls.json (مكتوبًا هنا ثانيةً لا مستورَدًا
    # من المولِّد)، ونوعُها JSON، ويُعاد التحقّقُ منها في كلّ طلب: ‏`max-age` موجبٌ أو `immutable` يُبقي
    # إصدارًا سُحب معروضًا للمحدِّث.
    _feed = "/" + URLS["update_feed"][len(URLS["site"]):].strip("/") + "/*"
    _fb = blocks.get(_feed, {})
    check(_fb.get("content-type", "").lower().startswith("application/json"),
          lambda: "[HOST-01] %s بلا Content-Type: application/json" % _feed)
    _cc = _fb.get("cache-control", "").lower()
    check("no-cache" in _cc and "immutable" not in _cc and not re.search(r"max-age=[1-9]", _cc),
          lambda: "[HOST-01] %s: ‏Cache-Control = %r، والمطلوب no-cache — إصدارٌ سُحب يبقى في الذواكر" % (_feed, _cc))

    # والسياسةُ لا تحرس نفسَها: صفحةٌ فيها ما تمنعه تنكسر عند الزائر بصمت (زرٌّ لا يستجيب).
    pages = sorted(glob.glob(os.path.join(OUT, "**", "*.html"), recursive=True))
    need(pages, "[HOST-01] لا صفحاتِ HTML في المخرَج — فحصُ المضمَّن لا يرى شيئًا")
    for page in pages:
        rel = os.path.relpath(page, OUT).replace(os.sep, "/")
        with open(page, encoding="utf-8") as f:
            text = f.read()
        inline = [m.group(0)[:80] for m in _SCRIPT_TAG.finditer(text)
                  if not _SRC_ATTR.search(m.group(1)) and not _JSON_TYPE.search(m.group(1))]
        check(not inline, lambda rel=rel, inline=inline:
              "[HOST-01] %s: سكربتٌ مضمَّنٌ تمنعه السياسة: %s" % (rel, inline[0]))
        handlers = [m.group(0)[-60:] for m in _HANDLER.finditer(text)]
        check(not handlers, lambda rel=rel, handlers=handlers:
              "[HOST-01] %s: معالجُ حدثٍ مضمَّنٌ تمنعه السياسة: %s" % (rel, handlers[0]))
        js = [m.group(0) for m in _JS_URL.finditer(text)]
        check(not js, lambda rel=rel, js=js:
              "[HOST-01] %s: رابطُ javascript: تمنعه السياسة: %s" % (rel, js[0]))


def _out_files():
    return [os.path.relpath(p, OUT).replace(os.sep, "/")
            for p in glob.glob(os.path.join(OUT, "**", "*"), recursive=True) if os.path.isfile(p)]


def s45_host02_redirects(c):
    """[HOST-02] التحويلات: صيغةٌ يقرؤها المضيف، ووجهةٌ في المخرَج، ولا ملفَّ يحجبه"""
    path = os.path.join(OUT, "_redirects")
    need(os.path.exists(path), "[HOST-02] لا `_redirects` في المخرَج")
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    files = _out_files()
    for n, line in enumerate(lines, 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 3 or not parts[0].startswith("/") or parts[2] not in ("301", "302"):
            bad("[HOST-02] ‏_redirects سطر %d: «المصدر الوجهة 301|302» مطلوب: %r" % (n, line))
            continue
        src, dest = parts[0], parts[1]
        check(dest.startswith("/"), lambda n=n, dest=dest: "[HOST-02] ‏_redirects سطر %d: وجهةٌ خارج الموقع: %s" % (n, dest))
        if dest.startswith("/"):
            target = dest.strip("/") + ("/index.html" if dest.endswith("/") else "")
            check(target.lstrip("/") in files,
                  lambda n=n, dest=dest: "[HOST-02] ‏_redirects سطر %d: الوجهةُ %s ليست في المخرَج" % (n, dest))
        # والتحويلُ يتقدّم على الملفّ عند المضيف: مصدرٌ يطابق ملفًّا في المخرَج يُخفيه عن الزائر.
        key = src.strip("/")
        if key.endswith("*"):
            hidden = [f for f in files if f.startswith(key[:-1])]
        else:
            hidden = [f for f in files if f in (key, (key + "/index.html").lstrip("/"))]
        check(not hidden, lambda n=n, src=src, hidden=hidden:
              "[HOST-02] ‏_redirects سطر %d: ‏%s يحجب ما في المخرَج: %s" % (n, src, hidden[0]))
