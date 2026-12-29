#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""صفحةُ المضيف وهويّتُها على شجرة `vscode-web` الثابتة (محرابٌ بلا خادم).

‏`vscode-web` **مكتبةٌ لا موقع**: لا `index.html` فيه ولا `product.json`. يُصدِّر
‏`create()` وينتظر أن تكتب أنت الصفحةَ التي تُقلِعه. ومن هذا الغياب ينشأ عملُ هذا
المُرقِّع: كلُّ ما تفرضه بقيّةُ الخطوات على `product.json` لا موضعَ له هنا، فيُفرَض
على أربعةِ ملفّاتٍ **يراها الزائرُ مباشرة**:

  • `index.html` و`boot.js` — يُنسَخان من `web/` في المستودع (مصدرُ الحقيقة)، **مُصيَّرَين**:
    رموزُ العناوين (‏`@@…@@`) تُستبدَل من `urls.json` هنا لا في نشرٍ لاحق [URL-02].
  • `manifest.json` — يشحنه المنبعُ من `resources/server/`، **ويعيد VSCodium كتابتَه**
    إلى `name/short_name = "VSCodium"` و`lang = "en-US"`. فزرُّ «تثبيتُ التطبيق»
    كان يعرض اسمَ المنبع، ومانيفستٌ إنجليزيٌّ فوق صفحةٍ تقول `lang="ar"`.
  • `favicon.ico` و`code-{192,512}.png` — أيقوناتُ VSCodium حرفيًّا. أيقونةُ التبويب.

ولا حارسَ كان يمسك شيئًا من هذا: طبقةُ L2 تقيس `product.json`، ولا `product.json`
في هذه الشجرة.

و`--reh` لشجرة الخادم (`vscode-reh-web-*`، أي ‏`serve-web`): صفحتُه يولّدها الخادمُ نفسُه
من `product.json` (فلا صفحةَ مضيفٍ هنا)، لكنّه يخدم `resources/server/` كما يشحنه المنبع:
‏favicon وأيقونتا PWA ومانيفستٌ باسم VSCodium بالإنجليزيّة. فيُكتب فيه الأربعةُ نفسُها
بمانيفستٍ للخادم (‏`REH_MANIFEST`).

    python patch_web_host.py [--verify] [--reh] <مسار vscode-web أو vscode-reh-web-*>
"""
import json
import os
import re
import shutil
import sys

sys.dont_write_bytecode = True   # لا `__pycache__` في build/lib من بناءٍ أو فحص
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "lib"))
import urls  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC_WEB = os.path.join(ROOT, "web")
BRAND = os.path.join(ROOT, "assets", "branding")
OVERRIDES = os.path.join(ROOT, "product-overrides", "product.json")

# صفحةُ المضيف: مصدرُها المستودعُ لا الشجرةُ المبنيّة. تُنسَخ في كلّ بناءٍ فلا تنجو
# نسخةٌ قديمةٌ في شجرةٍ لم تُنظَّف.
# ‏`boot-early.js` ثالثُهم [WEB-09]: خرج من `index.html` كي تستغني سياسةُ الأمان
# عن `'unsafe-inline'`. وكلُّهم يُنسَخون من المستودع ويُقارَنون بايتًا ببايت في
# `--verify` — فنسخةٌ نجت من بناءٍ سابقٍ تُرفَض قبل أن تُنشَر.
PAGE_FILES = ("index.html", "boot.js", "boot-early.js")

PRODUCT_JS = "product.web.js"
PRODUCT_PREFIX = "globalThis._MIHRAB_PRODUCT="

# ── الهويّةُ تُشتَقّ ولا تُكتَب مرّتين ──
# كانت مكتوبةً حرفيًّا في `boot.js`، فافترقت عن `product-overrides/product.json` في
# خمسةِ مفاتيح: ثلاثةُ روابطَ إلى صفحاتٍ لا وجودَ لها، و`latestUrlTemplate`، و
# ‏`controlUrl` — قائمةُ الإضافات المحظورة من Eclipse، وهي **حمايةٌ** للمستخدم لا
# زينة. اسمان لهويّةٍ واحدةٍ يفترقان بصمت، فصار المصدرُ واحدًا.
#
# وما يُنتقى: ما له معنًى في متصفّح. مفاتيحُ ويندوز و`darwinBundleIdentifier`
# و`serverApplicationName` لا موضعَ لها في صفحة، وحملُها إليها تشويشٌ لا هويّة.
WEB_PRODUCT_KEYS = (
    "nameShort", "nameLong", "applicationName", "dataFolderName", "urlProtocol",
    "defaultLocale", "quality",
    "extensionsGallery", "linkProtectionTrustedDomains",
    "documentationUrl", "reportIssueUrl", "requestFeatureUrl", "licenseUrl",
    "releaseNotesUrl", "downloadUrl", "twitterUrl", "privacyStatementUrl",
    "keyboardShortcutsUrlWin", "keyboardShortcutsUrlLinux", "keyboardShortcutsUrlMac",
    "tipsAndTricksUrl", "introductoryVideosUrl", "newsletterSignupUrl",
    "updateUrl", "serverDownloadUrlTemplate",
)

# ── [WEB-28] ملفّاتُ الإضافة في المتصفّح ──
# المكتبيُّ ينزّل حزمةَ ‎.vsix‎ ويفكّها، فلا يحتاج غيرَ `serviceUrl`. والمتصفّحُ لا يفكّ
# حزمة: يقرأ ملفّاتِ الإضافة واحدًا واحدًا من عنوانٍ يبنيه من `resourceUrlTemplate`،
# فإن غاب رمى «No extension gallery service configured» قبل أيّ طلبٍ لملفّاتها، فظهر
# للمستخدم «خطأ أثناء تثبيت الإضافة» — في **كلّ** إضافةٍ من السوق، لا في واحدة.
# (‏webExtensionsScannerService.toWebExtensionFromGallery ⇐ extensionResourceLoader
# ‏.getExtensionGalleryResourceURL).
# والقيمةُ مشتقّةٌ من `serviceUrl` لا مكتوبةٌ ثانيةً: سوقٌ واحدٌ وأصلٌ واحد. ولا تدخل
# product-overrides: المكتبيُّ لا يحتاجها للتثبيت، لكنّه يقرؤها لمعاينة سمات السوق
# (‏workbenchThemeService)، فوجودُها هناك يفتح طلباتٍ لم تُقَس. وشجرةُ الخادم
# (‏serve-web) تأخذ product.json من product-overrides، فلا يصلها هذا الإصلاح بعد [T374].
# ومعه في المتصفّح: معاينةُ سمات السوق [T375]، وترويساتُ X-Client-* على «موارد السوق». وسلطةُ
# السوق عند المنبع ما بعد أوّل نقطةٍ في اسم المضيف (‏_getExtensionGalleryAuthority: ‏open-vsx.org ⇐ org)،
# فالترويساتُ تُلحَق بكلّ مضيفٍ من مقطعين ينتهي بـ.org، لا بـopen-vsx.org وحده؛ وconnect-src يحدّ ما يُطلب
# أصلًا، وأصلُنا (نطاقُ `app` في urls.json، وسلطتُه ما بعد أوّل نقطةٍ منه) لا يطابقه.
GALLERY_SERVICE_SUFFIX = "/vscode/gallery"
GALLERY_RESOURCE_SUFFIX = "/vscode/unpkg/{publisher}/{name}/{version}/{path}"


def _gallery_resource_template(gallery):
    svc = str((gallery or {}).get("serviceUrl") or "")
    if not svc.endswith(GALLERY_SERVICE_SUFFIX):
        raise ValueError("extensionsGallery.serviceUrl لا ينتهي بـ" + GALLERY_SERVICE_SUFFIX +
                         " (" + svc[:90] + ") — لا يُعرف منه عنوانُ ملفّات الإضافة في "
                         "المتصفّح، فلا يُثبَّت فيه شيء [WEB-28]")
    return svc[:-len(GALLERY_SERVICE_SUFFIX)] + GALLERY_RESOURCE_SUFFIX


def _gallery_resource_errors(gallery):
    """عيوبُ `resourceUrlTemplate` في هويّة ويبٍ مكتوبة، مقيسةً بلا الاشتقاق نفسِه [WEB-28]."""
    gallery = gallery if isinstance(gallery, dict) else {}
    if not gallery.get("serviceUrl"):
        return [PRODUCT_JS + ".extensionsGallery بلا serviceUrl — لا سوقَ في المتصفّح إطلاقًا [WEB-28]"]
    res = str(gallery.get("resourceUrlTemplate") or "")
    if not res:
        return [PRODUCT_JS + ".extensionsGallery.resourceUrlTemplate غائب — "
                "المتصفّحُ لا يثبّت إضافةً من السوق [WEB-28]"]
    origin = "/".join(str(gallery.get("serviceUrl") or "").split("/")[:3])
    errs = []
    if not res.startswith(origin + "/vscode/unpkg/"):
        errs.append(PRODUCT_JS + ".extensionsGallery.resourceUrlTemplate = " + res[:120] +
                    " — ليس على أصل serviceUrl ومسارِ /vscode/unpkg/ [WEB-28]")
    missing = [t for t in ("{publisher}", "{name}", "{version}", "{path}") if t not in res]
    if missing:
        errs.append(PRODUCT_JS + ".extensionsGallery.resourceUrlTemplate ينقصه " +
                    " ".join(missing) + " — المنبعُ يملأ الأربعةَ كلَّها [WEB-28]")
    return errs

# ── [T451] معرّفاتُ إضافاتنا محجوزةٌ في المتصفّح ──
# المحرّرُ في المتصفّح يقدّم المثبَّتةَ على المدمجة بمعرّفها إن كانت أحدث، فإضافةٌ غريبةٌ بمعرّف إضافةٍ لنا تأخذ مكانَها. والرقعةُ 064 ترفض
# تثبيتَ ما في `reservedExtensionIds`. والقائمةُ من مجلّد `extensions/` لا مكتوبةٌ ثانيةً: إضافةٌ جديدةٌ تدخلها وحدَها.
# ولا تدخل product-overrides: الرقعةُ في خدمة المتصفّح.
OUR_EXTENSIONS = os.path.join(ROOT, "extensions")


def _reserved_extension_ids():
    ids = []
    for name in sorted(os.listdir(OUR_EXTENSIONS)):
        path = os.path.join(OUR_EXTENSIONS, name, "package.json")
        if os.path.isfile(path):
            with open(path, encoding="utf-8-sig") as f:
                man = json.load(f)
            ids.append(man["publisher"] + "." + man["name"])
    return ids


def _reserved_id_errors(web, reserved):
    """إضافاتٌ لنا مشحونةٌ في الشجرة وليست في القائمة، مقيسةً من الشجرة لا من المصدر [T451]."""
    root = os.path.join(web, "extensions")
    reserved = {str(i).lower() for i in reserved or []}
    if not reserved:
        return [PRODUCT_JS + ".reservedExtensionIds غائبٌ أو فارغ — إضافةٌ غريبةٌ تأخذ مكانَ إضافةٍ لنا [T451]"]
    missing = []
    for name in sorted(os.listdir(root)) if os.path.isdir(root) else []:
        path = os.path.join(root, name, "package.json")
        if not os.path.isfile(path) or not os.path.isdir(os.path.join(OUR_EXTENSIONS, name)):
            continue
        with open(path, encoding="utf-8-sig") as f:
            man = json.load(f)
        ident = str(man.get("publisher")) + "." + str(man.get("name"))
        if ident.lower() not in reserved:
            missing.append(ident)
    return [PRODUCT_JS + ".reservedExtensionIds ينقصه " + " ".join(missing) + " [T451]"] if missing else []


# ── [WEB-30] ترجماتُ الإضافات المدمجة من حزمتنا المشحونة ──
# ‏`boot.js` يسمّي `extensions/language-pack-{language}` من هذه الشجرة (رقعةُ 048)، ولا يُسأل السوق. فحزمةٌ
# غائبةٌ أو بلا لغة الواجهة أو بملفٍّ مذكورٍ لا وجودَ له: كلُّ إضافةٍ مدمجةٍ تنشط تطلب ما لا يُخدَم، بلا رسالةٍ يراها أحد.
LANGUAGE_PACK_DIR = "extensions/language-pack-{language}"


def _language_pack_errors(web, language):
    """عيوبُ حزمة اللغة المشحونة في شجرةٍ مبنيّة، كما يقرؤها المتصفّح [WEB-30]."""
    rel = LANGUAGE_PACK_DIR.replace("{language}", str(language))
    root = os.path.join(web, *rel.split("/"))
    try:
        man = json.loads(open(os.path.join(root, "package.json"), encoding="utf-8-sig").read())
    except (OSError, ValueError) as e:
        return [rel + "/package.json غيرُ مقروء (" + type(e).__name__ + ") — ترجماتُ الإضافات المدمجة "
                "لا مصدرَ لها في المتصفّح [WEB-30]"]
    locs = [l for l in ((man.get("contributes") or {}).get("localizations") or [])
            if isinstance(l, dict) and l.get("languageId") == language]
    if not locs:
        return [rel + "/package.json بلا localizations للغة " + repr(language) + " [WEB-30]"]
    errs = []
    for t in locs[0].get("translations") or []:
        if not isinstance(t, dict):
            errs.append(rel + ": عنصرٌ في translations ليس كائنًا (" + repr(t)[:40] + ") [WEB-30]")
            continue
        path = str(t.get("path") or "")
        if not os.path.isfile(os.path.join(root, *[x for x in path.split("/") if x not in ("", ".")])):
            errs.append(rel + ": ترجمةُ " + str(t.get("id")) + " تشير إلى " + path +
                        " وليس في الشجرة — طلبٌ يقبض 404 عند كلّ تنشيط [WEB-30]")
    return errs


# الأيقونات: (اسمُ الهدف في الشجرة, مصدرُه في المستودع)
# ── [WEB-07] ما لا يُقرأ لا يُشحَن ─────────────────────────────────────────────
# ‏`out/nls.metadata.json` بياناتُ بناءٍ لا بياناتُ تشغيل: صفرُ إشاراتٍ إليه في
# `src/` كلِّه (قِيس)، ومستهلكُه الوحيدُ في المنبع سكربتُ CI يرفعه إلى خدمة الترجمة
# (`build/azure-pipelines/upload-nlsmetadata.ts`). ومع ذلك يخرج في الشجرة الثابتة،
# فيُخدَم من الموقع بـ**‏1.9 م.ب** ويحمل «‏VSCodium» ستًّا وتسعين مرّة —
# «‏VSCodium for Web»، «‏Quality type of VSCodium»…
#
# وليس تسرّبًا نظريًّا: ملفٌّ عامٌّ على نطاقنا يُنزَّل بعنوانٍ مباشر، ويُفهرَس، ويقرؤه
# من يسأل «على أيّ شيءٍ بُني محراب؟» فيجد جوابًا **نصفَه صحيحٌ ولا نقوله نحن**.
# ونحن نقول الجوابَ كاملًا في وثائقنا؛ الفرقُ أن يُقال قصدًا لا أن يُنسى.
#
# والحذفُ لا التعريب: التعريبُ يُبقي ‎1.9‎ م.ب من حمولةٍ ميّتةٍ على كلّ نشر، والحذفُ
# يُنهي الفئةَ. وهو **مقصورٌ على الشجرة الثابتة**: المكتبيُّ لا يُخدَم بعنوان.
DEAD_WEIGHT = ("out/nls.metadata.json",)

ICONS = (
    ("favicon.ico", os.path.join(BRAND, "windows", "mihrab.ico")),
    ("code-192.png", os.path.join(BRAND, "web", "mihrab-pwa-192.png")),
    ("code-512.png", os.path.join(BRAND, "web", "mihrab-pwa-512.png")),
)

# ‏`display_override` و`display` كما يشحنهما المنبع — لا سببَ لمخالفتهما.
# و`start_url`/`scope` نسبيّان: محرابٌ الثابت قد يُخدَم من جذرِ نطاقٍ أو من مسارٍ
# فرعيّ (‏`/mihrab/`)، ومسارٌ مطلقٌ يكسر الثانيَ صامتًا.
MANIFEST = {
    "name": "محراب",
    "short_name": "محراب",
    # الوصفُ يظهر في واجهة التثبيت الموسَّعة (حين تُضاف `screenshots`) وفي معلومات التطبيق
    # المثبَّت — فلا «بلا تثبيت» فيه.
    "description": "محرِّرُ شيفرةٍ عربيُّ الاتّجاه، يعمل كلُّه داخل متصفّحك.",
    "lang": "ar",
    "dir": "rtl",
    "start_url": "./",
    "scope": "./",
    "display": "standalone",
    "display_override": ["window-controls-overlay"],
    # أرضيّةُ شاشة الإقلاع نفسُها ⇒ لا قفزةَ لونٍ بين شاشة النظام وأوّلِ إطار.
    "background_color": "#0d1f1c",
    "theme_color": "#0d1f1c",
    "icons": [
        {"src": "code-192.png", "type": "image/png", "sizes": "192x192",
         "purpose": "any maskable"},
        {"src": "code-512.png", "type": "image/png", "sizes": "512x512",
         "purpose": "any maskable"},
    ],
}

# ── خادمُ الويب (‏`serve-web`): المانيفستُ والأيقوناتُ في `resources/server/` ──
# يخدمها الخادمُ من `{أساس}/{منتج}/static/resources/server/` (‏`webClientServer.ts`:
# ‏`WORKBENCH_WEB_BASE_URL = basePath + productPath + /static`، و`productPath` مقطعٌ واحد:
# ‏`/${getServerProductSegment()}`)، والمحرّرُ نفسُه على `{أساس}/`. فـ`start_url` نسبيٌّ
# يصعد أربعًا إلى `{أساس}/`: المنبعُ يكتب `/`، فالتطبيقُ المثبَّت خلف `--server-base-path`
# أو وكيلٍ بـ`X-Forwarded-Prefix` يفتح جذرَ النطاق لا محراب. والنسبيُّ يُحَلّ من عنوان
# المانيفست، وهو يحمل الأساسَ أيًّا كان. ولا `scope`: افتراضُه مجلّدُ `start_url`، أي `{أساس}/`
# (و`"./"` المنسوخُ من مانيفست المضيف يحصر التطبيقَ في `static/resources/server/`).
# حدٌّ معروف من المنبع: الرابطُ الذي يطبعه الخادم، وإعادةُ إدخال الرمز (`?tkn=`)، كلاهما يُحوِّل إلى
# ‏`{أساس}` **بلا** شرطةٍ أخيرة (‏`_handleRoot`)، فيقع خارج النطاق `{أساس}/` ويظهر شريطُ العنوان حتّى
# أوّلِ تنقّل؛ ولا نسبيَّ يعبّر عن الأساس بلا شرطة. يبقى أفضلَ كثيرًا من `/` المنبع الذي يخرج من الخادم كلِّه.
# ويقرأ L0 من المنبع المواضعَ التي يقوم عليها هذا العمقُ (في أربعةِ ملفّات)، فترقيةٌ تغيّرها تحمرّ.
REH_DIR = "resources/server"
REH_START_URL = "../../../../"
REH_MANIFEST = dict({k: v for k, v in MANIFEST.items() if k != "scope"},
                    start_url=REH_START_URL,
                    # محرابٌ مثبَّتٌ على جهازك أو خادمك، والمتصفّحُ واجهتُه — لا «داخل متصفّحك».
                    description="محرِّرُ شيفرةٍ عربيُّ الاتّجاه، يعمل على خادمك وتفتحه من متصفّحك.")

LEAKS = ("vscodium", "microsoft")


def fail(msg):
    print("❌ " + msg, file=sys.stderr)
    return 1


def _write_atomic(path, data):
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data)
    os.replace(tmp, path)


def _read_overrides():
    """تجاوزاتُ الهويّة **مُصيَّرةً** بلا مفاتيح التعليق (‏`_comment*` ليست هويّةً ولا تُشحَن).
    والقراءةُ الخامُ ترى `@@…@@` لا عنوانًا — فتكتبه في الصفحة كما هو [URL-02]."""
    return urls.product()


def _page_bytes(name):
    """صفحةُ المضيف كما تُشحَن: المصدرُ مُصيَّرًا، والبايتاتُ خارجَ الرمز كما هي [CRLF-01]."""
    with open(os.path.join(SRC_WEB, name), encoding="utf-8", newline="") as f:
        return urls.render(f.read()).encode("utf-8")


def _web_product(over):
    prod = {k: over[k] for k in WEB_PRODUCT_KEYS if k in over}
    if "extensionsGallery" in prod:
        gallery = dict(prod["extensionsGallery"])
        gallery["resourceUrlTemplate"] = _gallery_resource_template(gallery)
        prod["extensionsGallery"] = gallery
    prod["reservedExtensionIds"] = _reserved_extension_ids()
    return prod


def _manifest_bytes(manifest):
    return (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")


def _write_identity(dest, manifest):
    """المانيفستُ والأيقوناتُ في `dest` — مشتركةٌ بين الشجرة الثابتة وشجرة الخادم."""
    _write_atomic(os.path.join(dest, "manifest.json"), _manifest_bytes(manifest))
    print("  ✓ manifest.json (محراب · ar · rtl)")
    for name, src in ICONS:
        if not os.path.isfile(src):
            return fail("أصلُ الأيقونة مفقود: " + src +
                        " — وَلِّدها بـ‏`py -3 assets/branding/gen_ico.py`")
        with open(src, "rb") as f:
            _write_atomic(os.path.join(dest, name), f.read())
        print("  ✓ " + name + " ⟵ " + os.path.basename(src))
    return 0


def _rel(path):
    """المسارُ نسبةً إلى المستودع للرسائل — ومطلقًا إن كان على قرصٍ آخر (‏`relpath` يرمي على ويندوز)."""
    try:
        return os.path.relpath(path, ROOT).replace(os.sep, "/")
    except ValueError:
        return path


def _icon_errors(dest, where):
    """كلُّ أيقونةٍ مشحونة = مصدرُها بايتيًّا. فحصُ التوقيع وحدَه كان يقبل أيقونةَ VSCodium
    (‏ICO وPNG صالحان) — وهي ما يُشحَن إن سقط النسخ أو نجت شجرةٌ من بناءٍ سابق."""
    errs = []
    for name, src in ICONS:
        p = os.path.join(dest, name)
        if not os.path.isfile(p):
            errs.append("أيقونةٌ مفقودة: " + where + name)
            continue
        if not os.path.isfile(src):
            errs.append("أصلُ الأيقونة مفقود: " + _rel(src) +
                        " — وَلِّدها بـ‏`py -3 assets/branding/gen_ico.py`")
            continue
        with open(p, "rb") as a, open(src, "rb") as b:
            if a.read() != b.read():
                errs.append(where + name + " ≠ " + _rel(src) +
                            " بايتيًّا — أيقونةٌ ليست أيقونتَنا (أُسقِط النسخ، أو نجت من بناءٍ سابق)")
    return errs


def reh_errors(web):
    """بوّابةُ شجرة الخادم: ‏`resources/server/` = مانيفستُ الخادم + أيقوناتُنا بايتيًّا."""
    dest = os.path.join(web, *REH_DIR.split("/"))
    where = REH_DIR + "/"
    if not os.path.isdir(dest):
        return ["لا " + where + " في " + os.path.basename(os.path.normpath(web)) +
                " — شجرةٌ ليست شجرةَ خادم ويب (‏vscode-reh-web-*)"]
    errs = []
    mpath = os.path.join(dest, "manifest.json")
    try:
        with open(mpath, "rb") as f:
            got = f.read()
    except OSError as e:
        errs.append("تعذّرت قراءةُ " + where + "manifest.json: " + str(e))
    else:
        if got != _manifest_bytes(REH_MANIFEST):
            try:
                man = json.loads(got.decode("utf-8"))
                drift = sorted(k for k in set(man) | set(REH_MANIFEST) if man.get(k) != REH_MANIFEST.get(k))
            except ValueError:
                drift = ["(ليس JSON)"]
            errs.append(where + "manifest.json ≠ REH_MANIFEST في: " + " · ".join(drift) +
                        " — «تثبيتُ التطبيق» يعرض مانيفستَ المنبع أو مانيفستًا قديمًا")
    errs += _icon_errors(dest, where)
    return errs


def apply_reh(web):
    dest = os.path.join(web, *REH_DIR.split("/"))
    if not os.path.isdir(dest):
        return fail("لا " + REH_DIR + "/ في " + web + " — شجرةٌ ليست شجرةَ خادم ويب")
    print("  هويّةُ خادم الويب (" + REH_DIR + "/):")
    return _write_identity(dest, REH_MANIFEST)


def verify_reh(web):
    errs = reh_errors(web)
    if errs:
        for e in errs:
            print("❌ " + e, file=sys.stderr)
        return 1
    print("  ✅ هويّةُ خادم الويب سليمة (" + REH_DIR + "/: المانيفست · الأيقونات = المصدر)")
    return 0


def apply(web):
    if not os.path.isfile(OVERRIDES):
        return fail("تجاوزاتُ الهويّة مفقودة: " + OVERRIDES)
    try:
        prod = _web_product(_read_overrides())
    except ValueError as e:
        return fail(str(e))
    body = (PRODUCT_PREFIX + json.dumps(prod, ensure_ascii=False, indent=2) + ";\n")
    _write_atomic(os.path.join(web, PRODUCT_JS), body.encode("utf-8"))
    print("  ✓ " + PRODUCT_JS + " (" + str(len(prod)) + " مفتاحًا ⟵ product-overrides)")

    for name in PAGE_FILES:
        src = os.path.join(SRC_WEB, name)
        if not os.path.isfile(src):
            return fail("صفحةُ المضيف مفقودةٌ من المستودع: " + src)
        _write_atomic(os.path.join(web, name), _page_bytes(name))
        print("  ✓ " + name)

    rc = _write_identity(web, MANIFEST)
    if rc:
        return rc

    for rel in DEAD_WEIGHT:
        dead = os.path.join(web, *rel.split("/"))
        if os.path.isfile(dead):
            kb = os.path.getsize(dead) // 1024
            os.remove(dead)
            print("  ✓ حُذِف " + rel + " (" + str(kb) + " ك.ب — بياناتُ بناءٍ لا تُقرأ) [WEB-07]")
    return 0


def verify(web):
    errs = []

    # ‏[WEB-07] وجودُه يعني أنّ خطوةَ الحذف لم تُشغَّل — أو شجرةٌ نجت من بناءٍ سابق.
    for rel in DEAD_WEIGHT:
        if os.path.isfile(os.path.join(web, *rel.split("/"))):
            errs.append(rel + " ما زال في الشجرة — بياناتُ بناءٍ لا يقرؤها أحد، "
                        "تُخدَم بميغابايتَين وتحمل اسمَ التوزيعة الأمّ [WEB-07]")

    for name in PAGE_FILES:
        dst, src = os.path.join(web, name), os.path.join(SRC_WEB, name)
        if not os.path.isfile(dst):
            errs.append("صفحةُ المضيف غائبةٌ عن الشجرة: " + name +
                        " — البناءُ الثابتُ بلا صفحةٍ حزمةٌ لا يفتحها أحد")
            continue
        # المتوقَّعُ مُصيَّرٌ مستقلًّا لا منسوخٌ من الشجرة: نسخٌ خامٌ يخالفه هنا فيحمرّ.
        with open(dst, "rb") as a:
            if a.read() != _page_bytes(name):
                errs.append(name + " في الشجرة يخالف `web/" + name + "` مُصيَّرًا "
                            "— نسخةٌ قديمةٌ نجت من بناءٍ سابق، أو نُسخت بلا تصيير [URL-02]")

    # ── الهويّةُ في الشجرة تطابق المصدرَ الوحيد ──
    ppath = os.path.join(web, PRODUCT_JS)
    if not os.path.isfile(ppath):
        errs.append(PRODUCT_JS + " غائب — الصفحةُ تُقلِع بلا هويّةٍ إطلاقًا")
    else:
        txt = open(ppath, encoding="utf-8").read()
        if not txt.startswith(PRODUCT_PREFIX):
            errs.append(PRODUCT_JS + " لا يبدأ بـ" + PRODUCT_PREFIX)
        else:
            got = json.loads(txt[len(PRODUCT_PREFIX):].rstrip().rstrip(";"))
            try:
                want = _web_product(_read_overrides())
            except ValueError as e:
                want = None
                errs.append(str(e))
            if want is not None and got != want:
                drift = sorted(set(got) ^ set(want)) or \
                    sorted(k for k in want if got.get(k) != want[k])
                errs.append("هويّةُ الويب انحرفت عن product-overrides في: " +
                            " · ".join(drift))
            for key, expect in (("nameLong", "محراب"), ("defaultLocale", "ar")):
                if got.get(key) != expect:
                    errs.append(PRODUCT_JS + "." + key + " = " + repr(got.get(key)))
            # ‏[WEB-28] مقيسٌ مستقلًّا عن `_web_product`: لو سقط الاشتقاقُ من الطرفين
            # تساويا وسكتت المقارنةُ أعلاه، والمتصفّحُ بلا تثبيتٍ إطلاقًا.
            errs.extend(_gallery_resource_errors(got.get("extensionsGallery")))
            errs.extend(_reserved_id_errors(web, got.get("reservedExtensionIds")))
            if got.get("updateUrl") is not None:
                errs.append("updateUrl ليس null — تحديثٌ يجرّ منبعًا")
            _sdl = str(got.get("serverDownloadUrlTemplate") or "")
            if any(k in _sdl.lower() for k in LEAKS):
                errs.append("serverDownloadUrlTemplate يشير إلى المنبع: " + _sdl[:90])

    # ── [WEB-10] كلّ عنوانٍ مُبكّرٍ يشير إلى ملفٍّ موجود في الشجرة ──
    # ‏`preload` و`modulepreload` عناوينُ **مكتوبةٌ باليد** في `web/index.html`،
    # ومقابلاتُها في الشجرة يولّدها `gulp` ويسمّيها المنبع. فإعادةُ تسميةٍ
    # واحدةٌ في ترقيةٍ تترك الوسمَ يشير إلى لا شيء — **والمتصفّح لا يشتكي شكوى
    # مرئيّة**: يدفع رحلةً، يقبض 404، يمضي. فيبقى السطرُ في الصفحة سنينَ
    # يكلّف ولا ينفع، وهو **عكسُ ما وُضِع له** بالضبط. ومُلتقِطُ `boot-early.js`
    # يتخطّى التبكيرَ عمدًا (سطر 149 هناك) — فلا حارسَ حيًّا عليه إطلاقًا،
    # وهذا موضعُ الفحص الوحيد الذي يرى الصفحةَ والشجرةَ معًا.
    idx = os.path.join(web, "index.html")
    if os.path.isfile(idx):
        _page = open(idx, encoding="utf-8").read()
        _pre = re.findall(
            r'<link\s(?=[^>]*rel="(?:module)?preload")[^>]*\shref="([^"]+)"', _page)
        if not _pre:
            errs.append("‏لا وسمَ تبكيرٍ في index.html — والفحصُ يقيس صفرًا. "
                        "إن أُسقِط التبكيرُ عمدًا فأسقِط هذا معه بسببٍ مكتوب [WEB-10]")
        for href in _pre:
            if "://" in href or href.startswith("//"):
                errs.append("‏تبكيرٌ إلى أصلٍ خارجيّ: " + href +
                            " — والصفحةُ تخدم من أصلِها وحده [CSP-01]")
                continue
            if not os.path.isfile(os.path.join(web, *href.split("/"))):
                errs.append("‏تبكيرٌ إلى ملفٍّ ليس في الشجرة: " + href +
                            " — رحلةٌ تُدفع لتقبض 404، وتبكيرٌ يُبطِئ بدل أن يُسرِع [WEB-10]")
        # ‏**والخطُّ خاصّةً: تبكيرٌ بلا `crossorigin` يضاعف التنزيل ولا يوفّر.**
        # الخطوطُ تُجلَب في وضع CORS مجهولٍ حتّى من أصلِها، فطلبُ التبكير
        # بلا الرّاية لا يطابق طلبَ `@font-face` فيُنزّل الملفُّ مرّتَين. وهذا
        # عطبٌ **يبدو ناجحًا**: الخطُّ يظهر، والكلفةُ وحدها تضاعفت.
        for m in re.finditer(r'<link\s[^>]*\sas="font"[^>]*>', _page):
            if "crossorigin" not in m.group(0):
                errs.append("‏تبكيرُ خطٍّ بلا `crossorigin` — يُنزّل الخطُّ مرّتَين "
                            "والمظهرُ سليم [WEB-10]")

    errs.extend(_language_pack_errors(web, _read_overrides().get("defaultLocale")))

    mpath = os.path.join(web, "manifest.json")
    try:
        man = json.loads(open(mpath, encoding="utf-8").read())
    except (OSError, ValueError) as e:
        errs.append("تعذّرت قراءةُ manifest.json: " + str(e))
        man = {}
    for key in ("name", "short_name"):
        if man.get(key) != "محراب":
            errs.append("manifest." + key + " = " + repr(man.get(key)) +
                        " — «تثبيتُ التطبيق» يعرض اسمًا ليس اسمَنا")
    if man.get("lang") != "ar":
        errs.append("manifest.lang = " + repr(man.get("lang")) +
                    " فوق صفحةٍ تقول lang=\"ar\"")
    if man.get("dir") != "rtl":
        errs.append("manifest.dir = " + repr(man.get("dir")) + " لا rtl")
    if man and man != MANIFEST:
        errs.append("manifest.json ≠ MANIFEST في: " + " · ".join(
            sorted(k for k in set(man) | set(MANIFEST) if man.get(k) != MANIFEST.get(k))) +
            " — مانيفستٌ قديمٌ نجا من بناءٍ سابق")

    errs += _icon_errors(web, "")

    # ‏[URL-02] ولا رمزَ باقٍ فيما يُخدَم: ‏`@@…@@` في رابطٍ يصل الزائرَ نصًّا لا وجهة.
    for name in PAGE_FILES + ("manifest.json", PRODUCT_JS):
        p = os.path.join(web, name)
        if os.path.isfile(p):
            m = urls.LOOSE.search(open(p, encoding="utf-8", errors="replace").read())
            if m:
                errs.append("رمزُ عنوانٍ غيرُ مُصيَّر في " + name + ": " + m.group(0) + " [URL-02]")

    # تسرّبُ اسمِ المنبع في **ما يُخدَم للزائر**. لا يُستثنى `boot.js` ولا `index.html`:
    # ‏sourceMappingURL أو تعليقٌ منسيٌّ يصل المتصفّحَ كما يصله المتن.
    for name in PAGE_FILES + ("manifest.json", PRODUCT_JS):
        p = os.path.join(web, name)
        if not os.path.isfile(p):
            continue
        low = open(p, encoding="utf-8", errors="replace").read().lower()
        for leak in LEAKS:
            if leak in low:
                errs.append("«" + leak + "» في " + name + " — يصل المتصفّحَ كما هو")

    if errs:
        for e in errs:
            print("❌ " + e, file=sys.stderr)
        return 1
    print("  ✅ صفحةُ المضيف وهويّتُها سليمة (الصفحة · الإقلاع · المانيفست · الأيقونات)")
    return 0


def main(argv):
    args = [a for a in argv if a not in ("--verify", "--reh")]
    if len(args) != 1:
        print(__doc__, file=sys.stderr)
        return 2
    web = args[0]
    if not os.path.isdir(web):
        return fail("ليس مجلّدًا: " + web)
    if "--reh" in argv:
        return verify_reh(web) if "--verify" in argv else apply_reh(web)
    if "--verify" in argv:
        return verify(web)
    return apply(web)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
