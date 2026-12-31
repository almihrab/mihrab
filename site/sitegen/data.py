# -*- coding: utf-8 -*-
"""المساراتُ وبياناتُ الموقع والتنقّل."""
import json
import os
import sys

# جذرُ `site/` لا مجلّدُ هذه الوحدة: درجتان فوق `sitegen/data.py`. وكلُّ مسارٍ مطلقٌ منه،
# فالبناءُ لا يتعلّق بمجلّد العمل.
SITE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(SITE_DIR, "content")
ASSETS = os.path.join(SITE_DIR, "assets")
DATA = os.path.join(SITE_DIR, "data")
# ‏`MIHRAB_SITE_OUT` يسمح بالبناء إلى مجلّدٍ مؤقّت: حارسُ [SITE-01] يبني في
# كلّ تشغيلٍ للطبقة الساكنة **ليُثبِت أنّ الموقعَ يُبنى**، ولا يجوز أن يدوس
# مخرَجًا قائمًا لأجل فحص.
OUT = os.environ.get("MIHRAB_SITE_OUT") or os.path.join(SITE_DIR, "public")
# شاهدُ البناء: وجودُه في `OUT` هو ما يأذن للبناء التالي بمحو المجلّد (انظر `main`).
BUILD_MARK = ".mihrab-site-build"

UPSTREAM_DOCS = "https://github.com/microsoft/vscode-docs/blob/main/"

# ═════════════════════ البيانات ═════════════════════
# النصُّ التسويقيّ ومصفوفةُ المنصّات بياناتٌ لا كود: تغييرُ جملةٍ في الصفحة الأولى
# يجب ألّا يمرَّ بمراجعةِ بايثون.
with open(os.path.join(DATA, "site.json"), encoding="utf-8") as _f:
    SITE = json.load(_f)
with open(os.path.join(DATA, "releases.json"), encoding="utf-8") as _f:
    RELEASES = json.load(_f)


# ═════════════════════ العناوين ═════════════════════
# أصلُ الموقع وأصلُ المحرِّر من `urls.json` لا من site.json: نسخةٌ ثانيةٌ من العنوان تنحرف
# بصمتٍ يومَ ينتقل الموقع [URL-01]. فمدخلاتُ البناء `site/` و`urls.json` ومحمِّلُه
# (‏`same_output.INPUTS`). و`build/lib` أوّلُ `sys.path` وقتَ الاستيراد وحدَه — لا `importlib`
# ‏[DET-01] — فلا يظلّل `urls` ملفٌّ في مجلّد العمل، ولا يبقى المجلّدُ على المسار بعده.
# وبلا بايتكود: لا `__pycache__` في build/lib.
_LIB = os.path.join(os.path.dirname(SITE_DIR), "build", "lib")
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
sys.path.insert(0, _LIB)
try:
    import urls as _URLS_MOD  # noqa: E402
    # ‏`network.json` بمحمِّله وفاحصِ شكله: صفحةُ الخصوصيّة تُولَّد منه [PRIV-PAGE].
    import network as _NETWORK_MOD  # noqa: E402
finally:
    sys.dont_write_bytecode = _dwb
    sys.path.remove(_LIB)
URLS = _URLS_MOD.load()
ORIGIN = URLS["site"].rstrip("/")   # أصلُ الموقع بلا شرطةٍ أخيرة: يُلحَق به `/<مسار>`
APP = URLS["app"]
REPO = URLS["repo"]                  # المستودعُ بلا شرطةٍ أخيرة: يُلحَق به `/issues/new`…
NETWORK_LIB = _NETWORK_MOD          # ‏build/lib/network.py: جملةُ الإيقاف (‏off_text) لصفحة الخصوصيّة [INS-PRIV]
NETWORK = _NETWORK_MOD.load()
_net_bad = _NETWORK_MOD.shape_problems(NETWORK, render=lambda s: _URLS_MOD.render(s, URLS))
if _net_bad:
    raise SystemExit("network.json: %s [PRIV-PAGE]" % "؛ ".join(_net_bad))


def render_urls(text):
    """نصُّ محتوى يحمل `@@مفتاح@@` ⇒ بعناوينه، ويُفشِل على رمزٍ لا يُقرأ [URL-02]."""
    return _URLS_MOD.render(text, URLS)

# ⚠️ كلُّ المسارات نسبيّة (`.` و`..`) عمدًا: المخرَجُ نفسُه يصلح تحت بادئة (مرآةٌ أو
# مستودعٌ على مضيفٍ مشترك) ومن جذر نطاق ومن نسخةٍ محلّيّة، بلا إعادةِ بناء.
# مسارٌ مطلقٌ واحد يربط المخرَج بمضيفٍ بعينه ويكسر غيرَه صامتًا.

# التنقّل: ثلاثةُ أقسامٍ عليا فقط. أكثرُ من ثلاثةٍ يُجبر المستخدمَ على قرارٍ قبل أن
# يعرف ما يريد. والتسميةُ أفعالُ أمرٍ لا أسماءَ مجرّدة: الفعلُ يخاطب القارئ،
# والاسمُ يصف رفًّا في مكتبة.
NAV = [
    ("ابدأ", [
        ("start", "البدء في دقيقة"),
        ("interface", "جولة في الواجهة"),
        ("folders", "فتح مجلّد ومشروع"),
        ("whats-new", "الجديد في محراب"),
    ]),
    ("اكتب", [
        ("editing", "أساسيّات المحرّر"),
        ("keyboard", "اختصارات لوحة المفاتيح"),
        ("search", "البحث والاستبدال"),
        ("intellisense", "الإكمال والتلميحات"),
        ("terminal", "الطرفيّة المدمجة"),
    ]),
    ("اضبط ووسّع", [
        ("settings", "الإعدادات"),
        ("themes", "السمات والمظهر"),
        ("git", "Git ومصادر التحكّم"),
        ("debug", "التنقيح"),
        ("extensions", "الإضافات"),
        ("policies", "سياسات المؤسّسات"),
    ]),
]

SLUG_SECTION = {slug: sec for sec, items in NAV for slug, _t in items}
SLUG_TITLE = {slug: t for _s, items in NAV for slug, t in items}

# ═════════════════════ دليلُ المساهم ═════════════════════
# للموقع جمهوران: من يكتب كودَه في محراب، ومن يبني محرابًا نفسَه. ولكلٍّ دليلُه وتنقّلُه
# وبحثُه: صفحةُ «الرُّقَع» في نتائج من يبحث عن «الطرفيّة» ضجيجٌ لا يعنيه. فدليلُ المساهم
# تحت `/dev/` من `site/dev/*.md`، ومسارُ كلّ صفحةٍ `/dev/<slug>/`، وفهرسُ بحثه منفصل
# (‏`dev/search-index.json`). ومساراتُ دليل المستخدم على الجذر لم تتغيّر: هي مخبوزةٌ في
# المحرّرات المشحونة (انظر تعليلَ `/docs/` في `build.py`).
DEV_CONTENT = os.path.join(SITE_DIR, "dev")
DEV_NAV = [
    ("ابدأ المساهمة", [
        ("start", "من أين تبدأ"),
        ("layout", "خريطة المستودع"),
    ]),
    ("موقع محراب", [
        ("authoring", "كتابة المحتوى"),
        ("checks", "فحوص الموقع"),
        ("deploy", "النشر والإصدارات"),
        ("decisions", "قرارات الموقع"),
    ]),
]
DEV_SLUG_SECTION = {slug: sec for sec, items in DEV_NAV for slug, _t in items}
DEV_SLUG_TITLE = {slug: t for _s, items in DEV_NAV for slug, t in items}
