#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""نشرُ المحرِّر على أصل `app` [DEP-03]: من نسخة الويب في الإصدار إلى ما يرفعه wrangler.

يقرأ `app-deploy.yml` المانيفستَ (‏`site/data/releases.json`)، فإن حمل `web` نزّل الأرشيفَ من
إصدار GitHub وسلّمه هنا. وهنا يُقابَل بالبصمة والحجم المكتوبين في المانيفست، ويُفكّ،
وتُفحص حدودُ المضيف [WEB-11]، ويُكتب إعدادُ المضيف بجواره:

  app_host.py manifest <releases.json>             ⇒ ‏web=true|false وما يلزم التنزيلَ في $GITHUB_OUTPUT
  app_host.py unpack <الأرشيف> <sha256> <الحجم> <404.html> <مجلّد العمل>
      ⇒ ‏<العمل>/app/ (الشجرة + ‏_headers + ‏_redirects + ‏404.html + ‏mihrab-web.json)، و<العمل>/wrangler.json، و<العمل>/csp.txt، و<العمل>/frames.txt

**Workers Static Assets لا Pages:** ‏`pages deploy` يُسقط `**/node_modules` صامتًا، وفيه ما يحتاجه
المحرِّر (انظر `web_tree.py`). والعاملُ بلا شيفرة (لا `main`): ملفّاتٌ ثابتةٌ وإعدادُها فقط.
ولا `routes`: ربطُ النطاق يدويٌّ في اللوحة، فالمفتاحُ لا يحتاج صلاحيّةً على النطاق.

**و`mihrab-web.json` شاهدُ الإصدار:** هو `web` المانيفست نفسُه (الملفُّ والحجمُ والبصمة). يسأله
التحقّقُ بعد النشر ومجسُّ الحيّ كلَّ يوم: نشرٌ سقط أو تُخطّي بعد مانيفستٍ جديد يترك المحرِّرَ على إصدارٍ
سابقٍ يجتاز كلَّ سؤالٍ آخر.

**و`html_handling: none`:** الافتراضيُّ (‏`auto-trailing-slash`) يحوّل كلَّ `x.html` بـ‎307‎ إلى `x`، ومنها
إطارُ مضيف الامتدادات (‏`webWorkerExtensionHostIframe.html`) وصفحةُ الـwebview (‏`pre/index.html`):
كلُّ إطارٍ يمرّ بتحويلٍ ويُخدَم بعنوانٍ غيرِ الذي طلبته الورشة. وبلا معالجةٍ لا يُخدَم `/` إلّا بقاعدة
‏`/ /index.html 200` في `_redirects` (إعادةُ كتابةٍ لا تحويل). قِيس الثلاثةُ بـ`wrangler dev` (‏4.171.0).
⚠️ ومسارٌ فيه `@` (‏`node_modules/@xterm/…`) يحوّله المضيفُ بـ‎307‎ إلى `%40` أيًّا كان الإعداد: رحلةٌ زائدةٌ
لكلّ ملفٍّ منها يتبعها المتصفّح، ولا إعدادَ يمنعها.

**السياسةُ (CSP) على `/` و`/index.html` وحدهما** (كلاهما يخدم الصفحة): هي سياسةُ الورشة التي قِيست بـ`Report-Only` في إدج نظيف
(صفرُ مخالفات، ومضيفُ الامتدادات حيّ). و`'unsafe-eval'` حدُّ منصّةٍ لا كسل (‏`new Function` آليّةُ
تحميل الامتدادات)، و`'unsafe-inline'` في الأنماط كذلك (السماتُ تُبنى وقتَ التشغيل).
**ولا تُرسَل على `/out/*`:** هناك مستندان (إطارُ مضيف الامتدادات وصفحةُ الـwebview) يحملان
سياستَيهما المنبعيّتَين، وتقاطُعُ سياستنا معهما يقتل مضيفَ الامتدادات بلا صفحةٍ بيضاء.
وOpen VSX وتحويلُه (‏eclipsecontent) في `img-src`: أيقوناتُ الإضافات في المعرض وصفحاتِها صورٌ من هناك،
وبدونهما تُرفَض كلُّها فيظهر المعرضُ بلا أيقونةٍ واحدة [WEB-29]. وهما في `font-src` كذلك: سمةُ أيقونات المنتج
المثبّتةُ من السوق (‏Fluent Icons مثلًا) تحمّل خطَّها من ملفّات الإضافة هناك، وبدونهما تبقى الأيقوناتُ مربّعاتٍ فارغة [WEB-29].
وأصلُ `site` في `connect-src`: ملاحظاتُ الإصدار والمانيفستُ هناك (بـCORS)، و`'self'` هنا أصلُ `app`.
و`frame-src` يقبل أسماءَ نطاق `webview` كلَّها: هناك تُخدَم إطاراتُ الـwebview، كلٌّ باسمٍ يبدأ
ببصمةٍ لا تُعرَف مسبقًا [WEB-13].
و`frame-ancestors 'none'`: لا تأطير، وما تحت الإطار يمسكه [WEB-12] حيث لا ترويسة.

**وملفّاتُ `/extensions/` تُقرأ من أيّ أصل [T962]:** سكربتاتُ معاينة Markdown وخلايا النصّ في الدفتر وحداتُ ES
على أصل `app`، والصفحةُ التي تطلبها على نطاق `webview`. والمتصفّحُ لا يشغّل وحدةً من أصلٍ آخر بلا
‏`Access-Control-Allow-Origin`، فكانت المعاينةُ فارغةً وفي الخلايا خطأُ تحميلٍ بدل نصّها. و`*` لا نطاقٌ بعينه: اسمُ كلّ
إطارٍ يبدأ ببصمةٍ لا تُعرَف مسبقًا، والترويسةُ لا تقبل `https://*.`. وليس هناك إلّا الإضافاتُ المدمجة، ملفّاتٌ منشورةٌ بلا
دخول: لا يوضع تحت `/extensions/` ما يخصّ مستخدمًا أو يحتاج دخولًا.

**وصفحةُ ‎404‎ من الموقع:** تحمّل أنماطَها وخطوطَها بعناوين `site` المطلقة، فتصلح من أي أصل.
وتصل بلا سياسة: ‏`_headers` يطابق مسارَ الطلب لا الملفَّ المخدوم، فلا كتلةَ تخصّها. ثمنٌ مقبول: صفحةٌ
ثابتةٌ بلا زرٍّ ولا نموذج.

**وعنوانُ workers.dev أصلٌ ثانٍ دائمٌ للمحرِّر** (تخزينُه وأذوناتُ مجلّداته منفصلة): يسأله التحقّقُ بعد
كلّ نشر، لأنّه موجودٌ قبل ربط النطاق وبعده، ولا يتبع خطأً في الربط. والسياسةُ و[WEB-12] عليه كما على `app`.
"""
import hashlib
import json
import os
import re
import shutil
import sys
import tarfile
from urllib.parse import urlsplit

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import urls  # noqa: E402
import web_tree  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

WORKER = "mihrab-app"                  # اسمُ العامل عند Cloudflare، ويُنشأ في أوّل نشر
COMPAT_DATE = "2026-12-01"            # ثابتٌ عمدًا: تاريخٌ يتحرّك يغيّر سلوكَ المضيف بلا إيداع

_SITE = "%s://%s" % urlsplit(urls.get("site"))[:2]
# إطاراتُ الـwebview من نطاقها المستقلّ، تحت اسمٍ يبدأ بالبصمة [WEB-13] (انظر `boot.js`).
_WEBVIEW_FRAMES = "https://*." + urlsplit(urls.get("webview")).netloc
CSP = "; ".join((
    "default-src 'none'",
    "script-src 'self' 'unsafe-eval'",
    "style-src 'self' 'unsafe-inline'",
    # أيقوناتُ الإضافات في المعرض وصفحاتِها من Open VSX، وتُحوَّل إلى eclipsecontent [WEB-29].
    "img-src 'self' data: blob: https://open-vsx.org https://openvsx.eclipsecontent.org",
    # خطوطُ سمات الأيقونات (‏product icon theme) تُحمَّل من الإضافة المثبّتة على Open VSX [WEB-29].
    "font-src 'self' data: https://open-vsx.org https://openvsx.eclipsecontent.org",
    "media-src 'self' data: blob:",
    "connect-src 'self' data: blob: https://open-vsx.org https://openvsx.eclipsecontent.org "
    "https://raw.githubusercontent.com " + _SITE,
    "worker-src 'self' blob:",
    "child-src 'self' blob:",
    "frame-src 'self' blob: " + _WEBVIEW_FRAMES,
    "manifest-src 'self'",
    "base-uri 'none'",
    "form-action 'none'",
    "frame-ancestors 'none'",
))

# ‏`/*` تطابق `/` أيضًا، والمضيفُ يجمع الاسمَ نفسَه من كتلتين بفاصلة: لا اسمَ في الكتلتين معًا.
# ولا `Cache-Control`: المضيفُ يرسل `public, max-age=0, must-revalidate` لكلّ ملفّ، وهو ما يلزم
# مسارًا غيرَ مبصوم (حزمةٌ مخزَّنةٌ من إصدارٍ سابقٍ لا تعرف ما تغيّر).
HEADERS = (
    ("/*", (
        ("X-Content-Type-Options", "nosniff"),
        ("Referrer-Policy", "strict-origin-when-cross-origin"),
    )),
    ("/", (
        ("Content-Security-Policy", CSP),
    )),
    ("/index.html", (
        ("Content-Security-Policy", CSP),
    )),
    ("/extensions/*", (
        ("Access-Control-Allow-Origin", "*"),
    )),
)
# المستندان تحت `/out/` اللذان تُحمِّلهما الورشةُ في إطارٍ بسياستَيهما المنبعيّتين. غيابُ أحدهما
# يُرفض قبل الرفع، والتحقّقُ بعد النشر يسألهما من frames.txt.
FRAMES = (
    "out/vs/workbench/services/extensions/worker/webWorkerExtensionHostIframe.html",
    "out/vs/workbench/contrib/webview/browser/pre/index.html",
)

WITNESS = "mihrab-web.json"   # في جذر ما يُرفع: ‏`web` المانيفست الذي نُشر منه

# ‏`/` بلا معالجة HTML لا يُخدَم، فيُعاد كتابتُه إلى الصفحة (‏200: ‏المحتوى لا التحويل).
REDIRECTS = (("/", "/index.html", 200),)


def build_redirects():
    return "".join("%s %s %d\n" % r for r in REDIRECTS)


def build_headers():
    out = []
    for path, pairs in HEADERS:
        out.append(path)
        out.extend("  %s: %s" % kv for kv in pairs)
    return "\n".join(out) + "\n"


def build_config():
    return {
        "name": WORKER,
        "compatibility_date": COMPAT_DATE,
        "assets": {"directory": "app", "not_found_handling": "404-page", "html_handling": "none"},
        "workers_dev": True,           # عنوانُه على workers.dev يسأله التحقّقُ بعد النشر
        "preview_urls": False,
    }


def manifest(path):
    """⇒ (أزواجُ المخرَج، رسالةٌ، رمزُ الخروج). بلا `web` ⇒ ‏web=false ورسالةٌ لا خطأ."""
    with open(path, encoding="utf-8") as f:
        doc = json.load(f)
    web = doc.get("web")
    version = doc.get("version")
    if web is None:
        return [("web", "false")], ("::notice::الإصدارُ %s بلا نسخة ويب (‏`web` في المانيفست) — لا نشرَ للمحرِّر"
                                    % version), 0
    probs = []
    if not isinstance(version, str) or not re.fullmatch(r"[0-9A-Za-z][0-9A-Za-z.\-]*", version):
        probs.append("الإصدار %r" % (version,))
    if not isinstance(web, dict):
        return [], "::error::‏`web` في المانيفست ليس كائنًا: %r" % (web,), 1
    want = "Mihrab-%s-web.tar.gz" % version
    if web.get("file") != want:
        probs.append("الملفّ %r لا %r" % (web.get("file"), want))
    if not isinstance(web.get("sha256"), str) or not re.fullmatch(r"[0-9a-f]{64}", web["sha256"]):
        probs.append("البصمة %r" % (web.get("sha256"),))
    if not isinstance(web.get("size"), int) or isinstance(web.get("size"), bool) or web["size"] <= 0:
        probs.append("الحجم %r" % (web.get("size"),))
    if probs:
        return [], "::error::نسخةُ الويب في المانيفست معطوبة: " + "؛ ".join(probs), 1
    return [("web", "true"), ("version", version), ("tag", "v" + version), ("file", web["file"]),
            ("sha256", web["sha256"]), ("size", str(web["size"]))], \
        "نسخةُ الويب: %s (%d بايتًا)" % (web["file"], web["size"]), 0


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def unpack(archive, sha256, size, not_found, work):
    """يقابل الأرشيفَ بالمانيفست، ويفكّه في `<work>/app`، ويكتب إعدادَ المضيف. يرفع ValueError بالعطب."""
    got = os.path.getsize(archive)
    if got != size:
        raise ValueError("الأرشيفُ %d بايتًا والمانيفستُ يقول %d" % (got, size))
    h = _sha(archive)
    if h != sha256:
        raise ValueError("بصمةُ الأرشيف %s والمانيفستُ يقول %s" % (h, sha256))
    app = os.path.join(work, "app")
    if os.path.exists(app):
        raise ValueError("%s موجودٌ قبل الفكّ" % app)
    # الأعضاءُ تُقرأ قبل أن يُكتب شيء: ملفّاتٌ عاديّةٌ بأسماءٍ نسبيّةٍ داخل الشجرة وحدها.
    with tarfile.open(archive, "r:gz") as tar:
        members = tar.getmembers()
        for m in members:
            parts = m.name.split("/")
            if not m.isfile() or m.name.startswith("/") or "\\" in m.name or ":" in m.name or any(p in ("", ".", "..") for p in parts):
                raise ValueError("%r في الأرشيف ليس ملفًّا نسبيًّا داخل الشجرة" % m.name)
        os.makedirs(app)
        for m in members:
            dst = os.path.join(app, *m.name.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with tar.extractfile(m) as src, open(dst, "wb") as out:
                shutil.copyfileobj(src, out)
    probs = web_tree.problems(app)
    if os.path.exists(os.path.join(app, "404.html")):
        probs.append("404.html في الشجرة — صفحةُ الخطأ من الموقع تُكتب عند النشر")
    if os.path.exists(os.path.join(app, WITNESS)):
        probs.append(WITNESS + " في الشجرة — شاهدُ الإصدار يُكتب عند النشر")
    for p in FRAMES:
        if not os.path.isfile(os.path.join(app, *p.split("/"))):
            probs.append("مستندُ إطارٍ غائب: " + p)
    if probs:
        raise ValueError("؛ ".join(probs))
    shutil.copyfile(not_found, os.path.join(app, "404.html"))
    with open(os.path.join(app, WITNESS), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"file": os.path.basename(archive), "size": size, "sha256": sha256}, f, sort_keys=True)
        f.write("\n")
    with open(os.path.join(app, "_headers"), "w", encoding="utf-8", newline="\n") as f:
        f.write(build_headers())
    with open(os.path.join(app, "_redirects"), "w", encoding="utf-8", newline="\n") as f:
        f.write(build_redirects())
    with open(os.path.join(work, "wrangler.json"), "w", encoding="utf-8", newline="\n") as f:
        json.dump(build_config(), f, ensure_ascii=False, indent=2)
        f.write("\n")
    with open(os.path.join(work, "csp.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write(CSP + "\n")
    with open(os.path.join(work, "frames.txt"), "w", encoding="utf-8", newline="\n") as f:
        f.write("".join(p + "\n" for p in FRAMES))
    return len(members)


def main(argv):
    if len(argv) == 2 and argv[0] == "manifest":
        pairs, msg, rc = manifest(argv[1])
        print(msg)
        out = os.environ.get("GITHUB_OUTPUT")
        if out and not rc:
            with open(out, "a", encoding="utf-8", newline="\n") as f:
                f.write("".join("%s=%s\n" % kv for kv in pairs))
        return rc
    if len(argv) == 6 and argv[0] == "unpack" and argv[3].isdigit():
        try:
            n = unpack(argv[1], argv[2], int(argv[3]), argv[4], argv[5])
        except (ValueError, OSError, tarfile.TarError) as e:
            print("::error::نسخةُ الويب [DEP-03]: %s" % e)
            return 1
        print("   ✅ %d ملفًّا في %s، ومعها _headers و_redirects و404.html وwrangler.json" % (n, os.path.join(argv[5], "app")))
        return 0
    sys.stderr.write("الاستعمال: app_host.py manifest <releases.json> | "
                     "unpack <الأرشيف> <sha256> <الحجم> <404.html> <مجلّد العمل>\n")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
