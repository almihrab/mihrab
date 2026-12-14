# -*- coding: utf-8 -*-
"""تغذيةُ المحدِّث [UPD-01]: ‏`latest.json` لكلّ منصّةٍ يسأل فيها المحدِّثُ عن إصدارٍ أحدث، من `releases.json`.

المحدِّثُ خدمةُ VSCodium (رقعتاها `patches/11-update-use-github-release.patch`
و`patches/12-update-add-cooldown.patch` في مستودعه)، يطلب
`<updateUrl>/<الجودة>/<النظام>/<المعماريّة>[/<الهدف>]/latest.json` ويقرأ منه:

- `url`: ما يُنزَّل في مثبِّت ويندوز، أو ما يُفتَح في المتصفّح في أرشيفه.
- `version`: **معرّفُ البناء** عنده (‏`IUpdate.version`: ‏«Build commit ID»). تعرض نافذةُ التحديث سبعَ
  خاناتٍ منه بجوار الرقم، ويسمّي به ملفّاتِه المؤقّتة (‏`getUpdatePackagePath`)، فرقعةُ 038 [UPD-02a] لا تقبل فيه غيرَ 40 خانةً ست عشريّةً صغيرة. فنضع فيه ما يحمله
  البناءُ نفسُه في `product.json:commit`: ‏VSCodium يحسبه `sha1("<الإصدار>\\n")` (‏`version.sh`:
  ‏`BUILD_SOURCEVERSION`) — فتطابق نافذةُ التحديث سطرَ «الإصدار الحاليّ» وحوارَ «حول» بعد التثبيت.
  أمّا إيداعُ git فيبقى في `releases.json:commit` للتتبّع، ولا يصل المستخدمَ.
- `productVersion`: ما يُقارَن بإصدار المثبَّت (‏semver بعد `normalizeVersion`) — رقمُ الإصدار نفسُه.
- `sha256hash`: في المنبع يُقابَل به المنزَّلُ قبل تشغيله إن وُجد، ويُتخطّى الفحصُ إن غاب
  (‏`update.sha256hash ? checksum : undefined`). والبصمةُ على الموقع والملفُّ على GitHub، فهي تكشف
  العبثَ **بملفّ GitHub وحده**؛ ومن يملك الموقعَ يملك `url` و`sha256hash` معًا. فرقعةُ النواة 038
  [UPD-02a] تجعل البصمةَ شرطًا، وترفض `url` غيرَ قانونيٍّ أو خارج `updateDownloadPrefix` (‏`downloads`، يضعه
  [UPD-02b] في product.json): فمن يملك الموقعَ وحدَه لا يجعل المحدِّثَ **ينزّل** ملفًّا خارج إصدارات المستودع،
  ولا يفتح له في الأرشيف إلّا ما تحت `downloadUrl` (صفحةِ التنزيل). ويبقى له أن يختار **أيَّ أصلٍ تحتها**:
  مثبِّتَ إصدارٍ أقدم والتغذيةُ تعلن `productVersion` أحدث، أو أصلَ منصّةٍ أخرى. والتحقّقُ من التوقيع بعد SignPath
  طبقةٌ لاحقةٌ لا شرط.
- `timestamp`: بدايةُ مهلة `update.minReleaseAge` بالمللي ثانية، وتعرضه النافذةُ تاريخًا للإصدار. والوقتُ من
  التغذية نفسِها، فالمهلةُ تحمي من إصدارٍ معطوبٍ يُسحَب خلال يوم، لا من مالك الموقع.
  تغذيةٌ بلا وقتٍ **يُسقطها المحدِّثُ صامتًا** ما دامت المهلةُ غيرَ صفر — فلا تحديثَ ولا خطأ.
- `name`: لا يقرؤه المحدِّث؛ رقمُ الإصدار كما تكتبه تغذياتُ VSCodium.

وحقلٌ ناقصٌ من `url`/`version`/`productVersion` يُسقط التغذيةَ كلَّها عنده بلا خطأ؛ فالنقصُ هنا
**يُفشل البناء** بدل أن يصل المستخدمَ صمتًا.

ما يُكتَب:
- مثبِّتُ ويندوز للمستخدم (‏`win-<arch>-setup`) ⇐ `win32/<arch>/user/` برابط الأصل وبصمته:
  يُنزَّل ويُثبَّت.
- أرشيفُ ويندوز ⇐ `win32/<arch>/archive/` **لكلّ معماريّةٍ لها أصلٌ لويندوز**، مثبِّتًا كان أو أرشيفًا:
  المحدِّثُ يفتح `url` في المتصفّح ولا ينزّل، فالرابطُ صفحةُ التنزيل. ولا يُشترط أرشيفٌ منشور: رقعةُ 038
  [UPD-02a] تعدّ أرشيفًا كلَّ نسخةٍ لم يثبّتها Inno (‏`isInnoSetupInstall`) — مجلّدٌ نُسخ من نسخةٍ مثبَّتة،
  أو أرشيفٌ قديم — وكانت نسخةُ arm64 من هذا الصنف تطلب `archive/` فتجد ‎404‎ لأنّ لا أرشيفَ لها [UPD-02b].
- لينكس ⇐ `linux/<arch>/`: المحدِّثُ يفتح `downloadUrl` من product.json إن وُجد (وهو صفحةُ التنزيل)،
  وإلّا `url`؛ فيُكتب `url` صفحةَ التنزيل أيضًا لا حزمةً بعينها. وتُكتب ولا يقرؤها محرابٌ اليوم:
  ‏`updateUrl` فارغٌ في لينكس [UPD-02b]، فتبقى جاهزةً إن شُغِّل المحدِّثُ فيه.
- ماك: **لا شيء**. ‏Squirrel.Mac لا يقبل تطبيقًا غيرَ موقَّع، فتغذيةٌ له وعدٌ لا يُوفى؛ يبقى إشعارُ
  الإصدار [ON-04].

وأرقامُ الأنماط `[0-9]` لا `\\d`: ‏`\\d` في بايثون يطابق الأرقامَ العربيّةَ أيضًا (‏`١.١.١`) فيمرّ هنا
ويسقط في semver عند المحدِّث.
"""
import hashlib
import re

QUALITY = "stable"
_SHA = re.compile(r"[0-9a-f]{64}")
_COMMIT = re.compile(r"[0-9a-f]{40}")
_XYZ = re.compile(r"[0-9]+\.[0-9]+\.[0-9]+")
_UTC = re.compile(r"([0-9]{4})-([0-9]{2})-([0-9]{2})T([0-9]{2}):([0-9]{2}):([0-9]{2})Z")
_WIN = re.compile(r"win-(x64|arm64)-(setup|zip)")
_LINUX = re.compile(r"linux-(x64|arm64)-[a-z0-9]+")
# ما بعد بادئة الأصول في رابط المثبِّت: وسمٌ ثمّ ملفّ، بحروف رقعة 038 [UPD-02a] نفسِها، ولا مقطعَ
# من نقطةٍ أو نقطتين (يطبّعه WHATWG فيختلف `href` عن الرابط). غيرُ ذلك يرفضه المحدِّثُ عند كلّ مستخدمٍ صامتًا.
_SEGMENT = re.compile(r"[A-Za-z0-9._+-]+")
# معرّفٌ لويندوز أو لينكس لا يطابق ما سبق يُفشل البناء: تجاهلُه يترك منصّةً بلا تغذيةٍ صامتًا،
# وتسميتُه كما هي تخطئ ما يطلبه المحدِّث (‏`process.arch`: ‏`arm` لا `armhf`).
_KNOWN_FAMILY = re.compile(r"(win|linux)-.*")


class UpdateFeedError(Exception):
    pass


def build_commit(version):
    """معرّفُ البناء كما يحسبه `version.sh` في VSCodium: ‏`echo "$RELEASE_VERSION" | sha1sum`."""
    return hashlib.sha1((version + "\n").encode("ascii")).hexdigest()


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
    if not _XYZ.fullmatch(version):
        raise UpdateFeedError("الإصدار %r ليس X.Y.Z: ‏normalizeVersion يحذف ما بعد الثالث، فتحديثٌ يختلف"
                              " فيه وحدَه لا يراه أحد" % version)
    commit = releases.get("commit") or ""
    if not _COMMIT.fullmatch(commit):
        raise UpdateFeedError("‏`commit` ليس معرّفَ إيداعٍ كاملًا (40 خانة): %r — يكتبه publish_release.sh"
                              % commit)
    base = {"name": version, "version": build_commit(version), "productVersion": version,
            "timestamp": _timestamp_ms(releases.get("published"))}
    root_base = releases.get("base") or ""
    if not root_base.endswith("/"):
        raise UpdateFeedError("‏`base` بلا شرطةٍ أخيرة: %r — يُلصَق اسمُ الملفّ بالوسم" % root_base)
    root = (releases.get("origin") or "").rstrip("/") + "/" + root_base.lstrip("/")
    feeds = {}

    def put(path, feed):
        # مسارٌ واحدٌ لأصلَين (‏deb وrpm وtar في لينكس) مقصودٌ ما دام المحتوى واحدًا؛ وإن اختلف
        # غلب الأخيرُ صامتًا — مثبِّتان ببصمتَين — فيُرفض.
        if path in feeds and feeds[path] != feed:
            raise UpdateFeedError("%s: أصلان بالوجهة نفسها ومحتوًى مختلف" % path)
        feeds[path] = feed

    for a in assets:
        aid = a.get("id") or ""
        m = _WIN.fullmatch(aid)
        if m and m.group(2) == "setup":
            if not _SHA.fullmatch(a.get("sha256") or ""):
                raise UpdateFeedError("%s بلا بصمة: المحدِّثُ يشغّل ما لا يقابله بشيء" % aid)
            if not root.startswith("https://"):
                raise UpdateFeedError("قاعدةُ الأصول ليست https: %r" % root)
            if not a.get("file"):
                raise UpdateFeedError("%s بلا `file`" % aid)
            for seg in (root_base.strip("/"), a["file"]):
                if not _SEGMENT.fullmatch(seg) or seg in (".", "." * 2):
                    raise UpdateFeedError("%s: ‏%r ليس مقطعًا تقبله رقعةُ 038 (وسمٌ ثمّ ملفٌّ بـ[A-Za-z0-9._+-])"
                                          " — يُرفض التحديثُ عند كلّ مستخدم [UPD-02b]" % (aid, seg))
            put("%s/win32/%s/user/latest.json" % (QUALITY, m.group(1)),
                dict(base, url=root + a["file"], sha256hash=a["sha256"]))
        if m:
            put("%s/win32/%s/archive/latest.json" % (QUALITY, m.group(1)), dict(base, url=download_page))
        else:
            m = _LINUX.fullmatch(aid)
            if m:
                put("%s/linux/%s/latest.json" % (QUALITY, m.group(1)), dict(base, url=download_page))
            elif _KNOWN_FAMILY.fullmatch(aid):
                raise UpdateFeedError("%s: معرّفٌ لا تعرف التغذيةُ وجهتَه — أضِفه إلى update.py" % aid)
    return feeds
