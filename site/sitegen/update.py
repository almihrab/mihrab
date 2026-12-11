# -*- coding: utf-8 -*-
"""تغذيةُ المحدِّث [UPD-01]: ‏`latest.json` لكلّ منصّةٍ يحدّث فيها محرابٌ نفسَه، من `releases.json`.

المحدِّثُ (خدمةُ VSCodium، رقعتاها 11 و12 في المنبع) يطلب
`<updateUrl>/<الجودة>/<النظام>/<المعماريّة>[/<الهدف>]/latest.json` ويقرأ منه:

- `url`: ما يُنزَّل — أو ما يُفتَح في المتصفّح حيث لا يثبّت المحدِّثُ شيئًا (أرشيفُ ويندوز ولينكس).
- `version`: اسمُ الملفّ في ذاكرته المؤقّتة فقط (‏`getUpdatePackagePath`)؛ نضع فيه إيداعَ الإصدار.
- `productVersion`: ما يُقارَن بإصدار المثبَّت (‏semver) — رقمُ الإصدار نفسُه.
- `sha256hash`: يُقابَل به المنزَّلُ قبل تشغيله. البصمةُ على الموقع والملفُّ على GitHub، فهي تكشف
  العبثَ **بملفّ GitHub وحده**. أمّا من يملك الموقعَ فيملك `url` و`sha256hash` معًا — بل يحذف البصمةَ
  فيتخطّى المحدِّثُ الفحصَ كلَّه (‏`update.sha256hash ? checksum : undefined`). **فالثقةُ كلُّها في
  الموقع** حتّى يرفض المحدِّثُ `url` خارج أصل `downloads` وتغذيةَ مثبِّتٍ بلا بصمة، ويتحقّق من
  التوقيع بعد SignPath — شروطٌ قبل أن يصير `updateUrl` غيرَ null [UPD-02].
- `timestamp`: بدايةُ مهلة `update.minReleaseAge` بالمللي ثانية. تغذيةٌ بلا وقتٍ **يرفضها
  المحدِّثُ صامتًا** حين تكون المهلةُ غيرَ صفر — فلا تحديثَ أبدًا ولا خطأ.

وحقلٌ ناقصٌ من `url`/`version`/`productVersion` يُسقط التغذيةَ كلَّها عنده بلا خطأ؛ فالنقصُ هنا
**يُفشل البناء** بدل أن يصل المستخدمَ صمتًا.

ما يُكتَب:
- مثبِّتُ ويندوز للمستخدم (‏`win-<arch>-setup`) ⇐ `win32/<arch>/user/` برابط الأصل وبصمته:
  يُنزَّل ويُثبَّت.
- أرشيفُ ويندوز (‏`win-<arch>-zip`) ⇐ `win32/<arch>/archive/`، ولينكس ⇐ `linux/<arch>/`: المحدِّثُ
  هناك **يفتح `url` في المتصفّح** ولا ينزّل، فالرابطُ صفحةُ التنزيل لا ملفٌّ بعينه.
- ماك: **لا شيء**. ‏Squirrel.Mac لا يقبل تطبيقًا غيرَ موقَّع، فتغذيةٌ له وعدٌ لا يُوفى؛ يبقى إشعارُ
  الإصدار [ON-04].
"""
import re

QUALITY = "stable"
_SHA = re.compile(r"[0-9a-f]{64}")
_COMMIT = re.compile(r"[0-9a-f]{40}")
_WIN = re.compile(r"win-(x64|arm64)-(setup|zip)")
_LINUX = re.compile(r"linux-(x64|arm64)-\w+")
# معرّفٌ لويندوز أو لينكس لا يطابق ما سبق يُفشل البناء: تجاهلُه يترك منصّةً بلا تغذيةٍ صامتًا،
# وتسميتُه كما هي تخطئ ما يطلبه المحدِّث (‏`process.arch`: ‏`arm` لا `armhf`).
_KNOWN_FAMILY = re.compile(r"(win|linux)-.*")


class UpdateFeedError(Exception):
    pass


_UTC = re.compile(r"(\d{4})-(\d{2})-(\d{2})T(\d{2}):(\d{2}):(\d{2})Z")


def _timestamp_ms(published):
    """‏`YYYY-MM-DDTHH:MM:SSZ` ⇐ مللي ثانية منذ 1970 UTC. حسابٌ صريحٌ لا `datetime`: المولِّدُ لا
    يستورد وحداتِ الوقت [DET-01] — والحارسُ يحسبه بـ`datetime` فيقابل طريقتَين."""
    m = _UTC.fullmatch(published or "")
    if not m:
        raise UpdateFeedError("‏`published` ليس وقتًا UTC بصيغة YYYY-MM-DDTHH:MM:SSZ: %r" % published)
    y, mo, d, h, mi, s = (int(g) for g in m.groups())
    leap = y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)
    mdays = (31, 29 if leap else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    if not (1 <= mo <= 12 and 1 <= d <= mdays[mo - 1] and h < 24 and mi < 60 and s < 60):
        raise UpdateFeedError("‏`published` خارجَ المدى: %r" % published)
    # أيّامٌ منذ 1970-01-01 للتقويم الغريغوريّ (خوارزميّةُ days_from_civil).
    y -= mo <= 2
    era = y // 400
    yoe = y - era * 400
    doy = (153 * (mo + (-3 if mo > 2 else 9)) + 2) // 5 + d - 1
    doe = yoe * 365 + yoe // 4 - yoe // 100 + doy
    days = era * 146097 + doe - 719468
    return ((days * 24 + h) * 60 + mi) * 60000 + s * 1000


def build_feeds(releases, download_page):
    """`releases.json` ⇐ ‏{مسارٌ نسبيٌّ تحت قاعدة التغذية: تغذيةٌ}. إصدارٌ فارغٌ ⇐ لا تغذية."""
    version = releases.get("version")
    assets = releases.get("assets") or []
    if not (version and assets):
        return {}
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise UpdateFeedError("الإصدار %r ليس X.Y.Z: ‏normalizeVersion يحذف ما بعد الثالث فلا يرى أحدٌ التحديث"
                              % version)
    commit = releases.get("commit") or ""
    if not _COMMIT.fullmatch(commit):
        raise UpdateFeedError("‏`commit` ليس بصمةَ إيداعٍ كاملة: %r — يكتبه publish_release.sh" % commit)
    base = {"name": version, "version": commit, "productVersion": version,
            "timestamp": _timestamp_ms(releases.get("published"))}
    root = (releases.get("origin") or "").rstrip("/") + "/" + (releases.get("base") or "").lstrip("/")
    feeds = {}
    for a in assets:
        aid = a.get("id") or ""
        m = _WIN.fullmatch(aid)
        if m and m.group(2) == "setup":
            if not _SHA.fullmatch(a.get("sha256") or ""):
                raise UpdateFeedError("%s بلا بصمة: المحدِّثُ يشغّل ما لا يقابله بشيء" % aid)
            if not root.startswith("https://"):
                raise UpdateFeedError("أصلُ الأصول ليس https: %r" % root)
            feeds["%s/win32/%s/user/latest.json" % (QUALITY, m.group(1))] = dict(
                base, url=root + a["file"], sha256hash=a["sha256"])
        elif m:
            feeds["%s/win32/%s/archive/latest.json" % (QUALITY, m.group(1))] = dict(base, url=download_page)
        else:
            m = _LINUX.fullmatch(aid)
            if m:
                feeds["%s/linux/%s/latest.json" % (QUALITY, m.group(1))] = dict(base, url=download_page)
            elif _KNOWN_FAMILY.fullmatch(aid):
                raise UpdateFeedError("%s: معرّفٌ لا تعرف التغذيةُ وجهتَه — أضِفه إلى update.py" % aid)
    return feeds
