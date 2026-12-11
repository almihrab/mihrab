# -*- coding: utf-8 -*-
"""إعدادُ المضيف الثابت: ‏`_headers` و`_redirects` في جذر المخرَج [HOST-01/02].

المضيفُ يقرأ الملفَّين من جذر ما يُرفَع: الأوّلُ ترويساتٌ لكلّ مسار، والثاني تحويلات. ولا خادمَ لنا
يرسل ترويسة، فما لم يُكتَب هنا لا يُرسَل.

**السياسةُ (CSP) صارمةٌ لأنّ المخرَج يحتملها:** سكربتاتُه ملفّاتٌ من أصله لا كتلٌ في الصفحة، ولا
معالجَ حدثٍ مضمَّنًا فيه (‏[HOST-01] يقيس المخرَجَ كلَّه)، ولا يحمّل شيئًا من أصلٍ آخر [OUT-03]. والأنماطُ
وحدها تحتاج `'unsafe-inline'`: كتلُ `<style>` في الصفحات، وهي لا تنفّذ شيئًا.
و`media-src 'self'`: الفيديو وترجمتُه النصّيّة من أصل الموقع وحده، لا من إصدارات GitHub ولا من
`site` (صفحةُ ‎404‎ لا تعرض فيديو).
و`frame-ancestors 'none'`: لا صفحةَ من الموقع تُضمَّن في إطار — لا يحتاجه أحد، ويمنع خداعَ النقر.

**وأصلُ `site` مع `'self'`:** صفحةُ ‎404‎ تحمّل أنماطَها وخطوطَها وسكربتَها وبحثَها بعناوين مطلقة من
`site` (تُقدَّم تحت أيّ مسارٍ مفقود، فلا يصحّ فيها مسارٌ نسبيّ). وحيث يُخدَم الموقعُ من أصلٍ غيرِ `site`
— معاينةُ فرعٍ عند المضيف، أو قبل أن يُوجَّه `site` إليه — تصل بلا شيءٍ منها لو كانت `'self'` وحدها.

**و`Access-Control-Allow-Origin: *` حيث يُطلَب الملفُّ من أصلٍ آخر:**
- ‏`/notes/*`: المحرِّرُ يجلب ملاحظاتِ الإصدار من أصل `vscode-file://vscode-app`، وبلا الترويسة يسقط
  الجلبُ بـ`Failed to fetch` وcurl يرى ‎200‎. ونوعُها `text/markdown` صراحةً لا تخمينَ المضيف من
  الامتداد: مع nosniff يصير نوعٌ آخرُ تنزيلًا بدل نصٍّ يُقرأ.
- ‏`/dl/*`: نسخةُ المتصفّح تجلب المانيفستَ من أصل المحرِّر.
- ‏`/assets/fonts/*`: صفحةُ ‎404‎ تُقدَّم من أصل المحرِّر أيضًا وتحمّل خطوطَها من هنا، و`@font-face`
  عابرُ الأصل تحكمه CORS.
كلُّها نصوصٌ عامّةٌ بلا كعكةٍ ولا اعتماد، فـ`*` لا تكشف شيئًا.

**وتغذيةُ المحدِّث (‏`update_feed` في urls.json، مسارُها مشتقٌّ منه) [UPD-01]:** ‏JSON صريحٌ، و`no-cache`:
كلُّ طلبٍ يُعاد التحقّقُ منه عند المضيف، فإصدارٌ سُحب لا تبقى تغذيتُه في ذاكرةٍ على الطريق. و`max-age`
موجبٌ لا يقصّر عمرَها بل يطيله عن افتراض المضيف (يُعاد التحقّقُ في كلّ طلب).

**و`Strict-Transport-Security` بمدّةٍ قصيرةٍ أوّلًا:** المتصفّحُ يحفظ السياسةَ طوالَ `max-age` من آخر
ردٍّ رآه، ويرفض بعدها أيَّ اتّصالٍ بلا HTTPS بلا زرِّ تجاوز. فشهادةٌ تتعطّل تُقفل الموقعَ على زوّاره حتّى
تنقضي المدّة. لذلك تبدأ عشرين دقيقة يسألها مجسُّ الحيّ يوميًّا، وتُرفع إلى سنةٍ في طلبٍ مستقلّ بعد أيّامٍ بلا
عطب. وبلا `includeSubDomains` ولا `preload`: ‏`www` قاعدةُ تحويلٍ في اللوحة لا يمرّ بهذا الملفّ، والمحرِّرُ
على أصله مضيفٌ مستقلّ، وكلاهما قرارٌ يُتّخذ وحده.

**والتحويلات:** ‏`/dl/` مجلّدٌ بلا فهرس (فيه المانيفستُ وتغذيةُ المحدِّث)، ومن كتبه يقصد صفحةَ التنزيل.
"""

from urllib.parse import urlsplit

from .data import ORIGIN, URLS

_SITE = "%s://%s" % urlsplit(ORIGIN)[:2]   # أصلُ `site` بلا مساره: المصدرُ في CSP أصلٌ لا مسار
CSP = "; ".join((
    "default-src 'none'",
    "script-src 'self' " + _SITE,
    "style-src 'self' 'unsafe-inline' " + _SITE,
    "img-src 'self' data: " + _SITE,
    "font-src 'self' data: " + _SITE,
    "media-src 'self'",
    "connect-src 'self' " + _SITE,
    "manifest-src 'self'",
    "base-uri 'none'",
    "form-action 'none'",
    "frame-ancestors 'none'",
))

UPDATE_FEED_PATH = "/" + URLS["update_feed"][len(URLS["site"]):].strip("/") + "/*"

HSTS = "max-age=1200"   # عشرون دقيقة؛ تُرفع إلى سنةٍ بعد أيّامٍ بلا عطب

HEADERS = (
    ("/*", (
        ("Content-Security-Policy", CSP),
        ("X-Content-Type-Options", "nosniff"),
        ("Referrer-Policy", "strict-origin-when-cross-origin"),
        ("Strict-Transport-Security", HSTS),
    )),
    ("/notes/*", (
        ("Access-Control-Allow-Origin", "*"),
        ("Content-Type", "text/markdown; charset=utf-8"),
        ("Cache-Control", "public, max-age=300"),
    )),
    ("/dl/*", (
        ("Access-Control-Allow-Origin", "*"),
    )),
    # تغذيةُ المحدِّث [UPD-01]: ‏JSON صريح، ويُعاد التحقّقُ منها في كلّ طلب (انظر أعلى الملفّ).
    (UPDATE_FEED_PATH, (
        ("Content-Type", "application/json; charset=utf-8"),
        ("Cache-Control", "no-cache"),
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
