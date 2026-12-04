# -*- coding: utf-8 -*-
"""إعدادُ المضيف الثابت في المخرَج: الترويساتُ والتحويلات [HOST-01/02].

يقيس ما في `site/public/_headers` و`_redirects` كما سيقرؤه المضيف، لا ما في المولِّد: الحارسُ
لا يستورد `sitegen/host.py`، فقيمةٌ تُرخى هناك تظهر هنا."""
from .core import *  # noqa: F401,F403

# الوسومُ التي تحرسها أقسامُ هذه الوحدة، بما يمسكه كلٌّ منها — منها يُولَّد جدولُها في
# `site/guide/checks.md` (‏`python tests/docs/check_site.py --list`)، ويحرس التطابقَ [GRD-03].
TAGS = {
    "HOST-01": "سياسةَ أمانٍ (CSP) ناقصةً أو مرخاةً في `_headers`، أو ترويسةَ CORS غائبةً عن ملفٍّ يُطلَب من أصلٍ آخر، أو سكربتًا أو معالجَ حدثٍ مضمَّنًا في صفحةٍ تمنعه السياسة",
    "HOST-02": "تحويلًا في `_redirects` بصيغةٍ لا يقرؤها المضيف، أو إلى صفحةٍ ليست في المخرَج",
}

# ما يجب أن تقوله السياسةُ على كلّ مسار: كلُّ توجيهٍ بقيمه كاملةً، لا أكثر.
_CSP_EXACT = {
    "default-src": {"'none'"},
    "script-src": {"'self'"},
    "base-uri": {"'none'"},
    "form-action": {"'none'"},
    "frame-ancestors": {"'none'"},
    "connect-src": {"'self'"},
}
# ومسارٌ يُطلَب من أصلٍ آخر ⇒ ‏`Access-Control-Allow-Origin: *`.
_CORS = ("/notes/*", "/dl/*", "/assets/fonts/*")


def _parse_headers(text):
    """صيغةُ المضيف: سطرُ مسارٍ في أوّل العمود، ثمّ ‎`  الاسم: القيمة`‎ مزاحةً. يُرجع {مسار: {اسمٌ صغير: قيمة}}."""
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
        cur[name.strip().lower()] = value.strip()
    return blocks


def _csp(value):
    out = {}
    for part in value.split(";"):
        words = part.split()
        if words:
            out[words[0].lower()] = set(words[1:])
    return out


# سكربتٌ ينفَّذ وهو في الصفحة نفسِها: وسمُ `<script>` بلا `src` وبنوعٍ غيرِ البيانات، أو معالجُ حدث.
_SCRIPT_TAG = re.compile(r"<script\b([^>]*)>", re.I)
_HANDLER = re.compile(r"<[a-z][^>]*?\son[a-z]+\s*=", re.I)


def s44_host01_headers(c):
    """[HOST-01] الترويساتُ: السياسة، وCORS، وما تمنعه السياسةُ في الصفحات"""
    path = os.path.join(OUT, "_headers")
    if not os.path.exists(path):
        bad("[HOST-01] لا `_headers` في المخرَج: المضيفُ لا يرسل سياسةَ أمانٍ ولا CORS")
        return
    with open(path, encoding="utf-8") as f:
        blocks = _parse_headers(f.read())

    every = blocks.get("/*", {})
    csp = _csp(every.get("content-security-policy", ""))
    if not csp:
        bad("[HOST-01] ‏`/*` بلا Content-Security-Policy")
    for d, want in sorted(_CSP_EXACT.items()):
        if csp and csp.get(d) != want:
            bad("[HOST-01] ‏CSP: ‏%s = %s، والمطلوب %s" % (d, " ".join(sorted(csp.get(d, ()))) or "(غائب)",
                                                       " ".join(sorted(want))))
    for d, vals in sorted(csp.items()):
        for v in sorted(vals & {"'unsafe-eval'", "*"}):
            bad("[HOST-01] ‏CSP: ‏%s يسمح بـ%s" % (d, v))
    if every.get("x-content-type-options", "").lower() != "nosniff":
        bad("[HOST-01] ‏`/*` بلا X-Content-Type-Options: nosniff")
    if not every.get("referrer-policy"):
        bad("[HOST-01] ‏`/*` بلا Referrer-Policy")

    for p in _CORS:
        if blocks.get(p, {}).get("access-control-allow-origin") != "*":
            bad("[HOST-01] ‏%s بلا Access-Control-Allow-Origin: * — يُطلَب من أصلٍ آخر فيسقط الجلب" % p)
    ctype = blocks.get("/notes/*", {}).get("content-type", "")
    if not ctype.lower().startswith("text/markdown"):
        bad("[HOST-01] ‏/notes/* بلا Content-Type: text/markdown — المضيفُ لا يعرف `.md`")

    # والسياسةُ لا تحرس نفسَها: صفحةٌ فيها ما تمنعه تنكسر عند الزائر بصمت (زرٌّ لا يستجيب).
    for page in sorted(glob.glob(os.path.join(OUT, "**", "*.html"), recursive=True)):
        rel = os.path.relpath(page, OUT).replace(os.sep, "/")
        with open(page, encoding="utf-8") as f:
            text = f.read()
        for m in _SCRIPT_TAG.finditer(text):
            attrs = m.group(1)
            if re.search(r"\bsrc\s*=", attrs, re.I):
                continue
            if re.search(r"""\btype\s*=\s*["']application/(?:ld\+)?json["']""", attrs, re.I):
                continue
            bad("[HOST-01] %s: سكربتٌ مضمَّنٌ تمنعه السياسة: %s" % (rel, m.group(0)[:80]))
        for m in _HANDLER.finditer(text):
            bad("[HOST-01] %s: معالجُ حدثٍ مضمَّنٌ تمنعه السياسة: %s" % (rel, m.group(0)[-60:]))


def s45_host02_redirects(c):
    """[HOST-02] التحويلات: صيغةٌ يقرؤها المضيف، ووجهةٌ في المخرَج"""
    path = os.path.join(OUT, "_redirects")
    if not os.path.exists(path):
        bad("[HOST-02] لا `_redirects` في المخرَج")
        return
    with open(path, encoding="utf-8") as f:
        lines = f.read().splitlines()
    for n, line in enumerate(lines, 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split()
        if len(parts) != 3 or not parts[0].startswith("/") or parts[2] not in ("301", "302"):
            bad("[HOST-02] ‏_redirects سطر %d: «المصدر الوجهة 301|302» مطلوب: %r" % (n, line))
            continue
        dest = parts[1]
        if not dest.startswith("/"):
            bad("[HOST-02] ‏_redirects سطر %d: وجهةٌ خارج الموقع: %s" % (n, dest))
            continue
        target = os.path.join(OUT, *dest.strip("/").split("/"))
        if dest.endswith("/"):
            target = os.path.join(target, "index.html")
        if not os.path.isfile(target):
            bad("[HOST-02] ‏_redirects سطر %d: الوجهةُ %s ليست في المخرَج" % (n, dest))
