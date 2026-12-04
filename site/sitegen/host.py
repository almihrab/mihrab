# -*- coding: utf-8 -*-
"""إعدادُ المضيف الثابت: ‏`_headers` و`_redirects` في جذر المخرَج [HOST-01/02].

المضيفُ يقرأ الملفَّين من جذر ما يُرفَع: الأوّلُ ترويساتٌ لكلّ مسار، والثاني تحويلات. ولا خادمَ لنا
يرسل ترويسة، فما لم يُكتَب هنا لا يُرسَل.

**السياسةُ (CSP) صارمةٌ لأنّ المخرَج يحتملها:** سكربتاتُه ملفّاتٌ من أصله لا كتلٌ في الصفحة، ولا
معالجَ حدثٍ مضمَّنًا فيه (‏[HOST-01] يقيس المخرَجَ كلَّه)، ولا يحمّل شيئًا من أصلٍ آخر [OUT-03]. والأنماطُ
وحدها تحتاج `'unsafe-inline'`: كتلُ `<style>` في الصفحات، وهي لا تنفّذ شيئًا.
و`frame-ancestors 'none'`: لا صفحةَ من الموقع تُضمَّن في إطار — لا يحتاجه أحد، ويمنع خداعَ النقر.

**و`Access-Control-Allow-Origin: *` حيث يُطلَب الملفُّ من أصلٍ آخر:**
- ‏`/notes/*`: المحرِّرُ يجلب ملاحظاتِ الإصدار من أصل `vscode-file://vscode-app`، وبلا الترويسة يسقط
  الجلبُ بـ`Failed to fetch` وcurl يرى ‎200‎. ونوعُها `text/markdown` صراحةً: المضيفُ لا يعرف `.md`.
- ‏`/dl/*`: نسخةُ المتصفّح تجلب المانيفستَ من أصل المحرِّر.
- ‏`/assets/fonts/*`: صفحةُ ‎404‎ تُقدَّم من أصل المحرِّر أيضًا وتحمّل خطوطَها من هنا، و`@font-face`
  عابرُ الأصل تحكمه CORS.
كلُّها نصوصٌ عامّةٌ بلا كعكةٍ ولا اعتماد، فـ`*` لا تكشف شيئًا.

**والتحويلات:** ‏`/dl/` مجلّدٌ بلا فهرس (فيه المانيفستُ وحده)، ومن كتبه يقصد صفحةَ التنزيل.
"""

CSP = "; ".join((
    "default-src 'none'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",
    "img-src 'self' data:",
    "font-src 'self' data:",
    "connect-src 'self'",
    "manifest-src 'self'",
    "base-uri 'none'",
    "form-action 'none'",
    "frame-ancestors 'none'",
))

HEADERS = (
    ("/*", (
        ("Content-Security-Policy", CSP),
        ("X-Content-Type-Options", "nosniff"),
        ("Referrer-Policy", "strict-origin-when-cross-origin"),
    )),
    ("/notes/*", (
        ("Access-Control-Allow-Origin", "*"),
        ("Content-Type", "text/markdown; charset=utf-8"),
        ("Cache-Control", "public, max-age=300"),
    )),
    ("/dl/*", (
        ("Access-Control-Allow-Origin", "*"),
    )),
    ("/assets/fonts/*", (
        ("Access-Control-Allow-Origin", "*"),
    )),
)

REDIRECTS = (
    ("/dl", "/download/", 302),
    ("/dl/", "/download/", 302),
)


def build_headers():
    out = []
    for path, pairs in HEADERS:
        out.append(path)
        out.extend("  %s: %s" % kv for kv in pairs)
    return "\n".join(out) + "\n"


def build_redirects():
    return "".join("%s %s %d\n" % r for r in REDIRECTS)
