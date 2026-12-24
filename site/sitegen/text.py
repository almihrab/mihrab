# -*- coding: utf-8 -*-
"""النصّ: Markdown المضبوط (ومعه اختصاراتُ `{{…}}` في المتن)، والترويسة، ونصُّ فهرس البحث
وبدائلُ المسرد."""
import html
import json
import os
import re

from .data import DATA

# ═════════════════════ Markdown — مجموعةٌ فرعيّة مضبوطة ═════════════════════
# لا نستورد مكتبةً: المحتوى ملكُنا وقواعدُه مغلقة، ومولِّدٌ بلا اعتماديّات يعمل في
# أيّ CI بلا تثبيت. وكلُّ ما لا تدعمه هذه الدالّة يُرفَض صراحةً لا يُتجاهَل صامتًا.

_INLINE_CODE = re.compile(r"`([^`]+)`")
_LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")
_BOLD = re.compile(r"\*\*([^*]+)\*\*")
_KBD = re.compile(r"\{\{([^}]+)\}\}")  # {{Ctrl+Shift+P}} → اختصارٌ معزول


RTL_CODE = ("alif",)   # لغاتُ الكتل المسيَّجة التي تُعرَض من اليمين


def _chord_inner(chord):
    """الفراغُ يفصل **ضغطتين متتاليتين** (‏`Ctrl+K Ctrl+S`) و`+` يفصل مفاتيحَ الضغطة
    الواحدة. كان القسمُ على `+` وحدَه فتُعرَض «Ctrl + K Ctrl + S»: قبعةٌ واحدةٌ
    مكتوبٌ عليها «K Ctrl» — في ستّةِ صفوفٍ ثلاثةٌ منها في «أساسيّات» (قِيس على
    الحيّ، الجولة ‎16‎). فتُرسَم الضغطتان قبعاتٍ مستقلّةً بينهما «ثمّ».

    وكلُّ ضغطةٍ منهما في `.stroke` من اليسار، والحاويةُ من اليمين (‏`.keys:has(.then)`): «ثمّ» عربيّة، فمن
    يقرؤها من اليمين كان يجد الضغطةَ الثانيةَ أوّلًا، و`Ctrl+S` قبل `Ctrl+K` يحفظ الملفّ."""
    strokes = [_stroke(s) for s in chord.split()]
    if len(strokes) < 2:
        return "".join(strokes)
    return '<span class="then">ثمّ</span>'.join('<span class="stroke" dir="ltr">%s</span>' % s for s in strokes)


def _stroke(stroke):
    """مفاتيحُ ضغطةٍ واحدة، بينها `+`."""
    bits = []
    for i, p in enumerate(p.strip() for p in stroke.split("+") if p.strip()):
        if i:
            bits.append('<span class="plus">+</span>')
        bits.append('<kbd class="chord" dir="ltr">%s</kbd>' % html.escape(p))
    return "".join(bits)


def _chord_html(chord):
    """يبني حاويةَ اختصارٍ معزولةً اتّجاهيًّا.

    المفاتيحُ لا تُترجَم: `Ctrl` يبقى `Ctrl` لا «تحكّم» — فالمكتوبُ على لوحة
    المستخدم لاتينيّ، وترجمتُه تفصل التوثيقَ عن الجهاز.
    """
    return '<span class="keys">%s</span>' % _chord_inner(chord)


class InlineImage(SystemExit):
    """صورةٌ داخل نصّ: يرفعها `inline`، ويضيف `render_md` اسمَ الملفّ إلى رسالتها."""


def inline(text):
    """يحوّل التعليم السطريّ. ترتيبُ العمليّات مقصود: الكودُ أوّلًا كي لا يُفسَّر ما بداخله."""
    slots, orig = [], text

    def stash(markup):
        slots.append(markup)
        return "\x00%d\x00" % (len(slots) - 1)

    text = _INLINE_CODE.sub(lambda m: stash("<code>%s</code>" % html.escape(m.group(1))), text)
    text = _KBD.sub(lambda m: stash(_chord_html(m.group(1))), text)
    # ‏`![` خارج الكود داخل جملةٍ أو خليّةٍ أو عنوانٍ أو اقتباسٍ أو نصِّ بند: كان يُرسَم «!» ورابطًا إلى
    # الصورة، صامتًا. والرسالةُ تقتبس النصَّ كما كُتب، و`render_md` يضيف إليها اسمَ الملفّ.
    if "![" in text:
        raise InlineImage("الصورةُ سطرٌ وحدَه بصيغة `![وصف](اسم.png)` لا داخل نصّ، و`![` الحرفيّةُ "
                          "تُكتب بين علامتَي كود: %s" % orig)
    text = html.escape(text)
    text = _BOLD.sub(r"<b>\1</b>", text)
    text = _LINK.sub(lambda m: '<a href="%s">%s</a>' % (m.group(2), m.group(1)), text)
    return re.sub(r"\x00(\d+)\x00", lambda m: slots[int(m.group(1))], text)


_MARK = re.compile(r"^([-*]|\d+\.)\s+")   # علامةُ بندِ قائمة، وطولُ مطابقتها عرضُها مع المسافة


def _indent(line):
    return len(line) - len(line.lstrip())


# ── الصور: سطرٌ كاملٌ `![وصف](اسم.png)`، والملفُّ في `site/assets/media/` ──
# سطرًا لا داخل جملة: الصورةُ كتلةٌ في المتن لا كلمة. والوصفُ شرطٌ (قارئُ الشاشة يقرؤه بدلَ الصورة)،
# والأبعادُ من الملفّ نفسِه في `width`/`height` فلا تقفز الصفحةُ حين تصل الصورة.
# ولقطةُ محرابٍ زوجٌ بالسمتين (‏`اسم-{dark,light}.webp` من `site/assets/shots/`)، والملفُّ ضعفُ عرضها على
# الصفحة لتكون حادّةً على الشاشات الشبكيّة. ولها في `site/data/shots.json` ما لا يقوله الملفّ: أرقامُها
# ومواضعُها، والجهةُ التي تُفتح منها مكبَّرة [DSN-07].
MEDIA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "media")
MEDIA_MAX = 400 * 1024   # حدُّ الصورة الواحدة بالبايت: لقطةُ شاشةٍ مضغوطةٌ دونه بكثير
_IMG = re.compile(r'^!\[([^\]]*)\]\(([^)\s]*)(?:\s+"([^"]+)")?\)$')
_IMG_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*\.png$")
_PAIR_NAME = re.compile(r"^([a-z0-9][a-z0-9-]*)-\{dark,light\}\.webp$")


def png_size(path):
    """(العرض، الارتفاع) من ترويسة IHDR، أو None إن لم يكن الملفُّ PNG."""
    with open(path, "rb") as f:
        head = f.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def webp_size(path):
    """(العرض، الارتفاع) من ترويسة WebP (‏VP8 أو VP8X)، أو None إن لم يكن الملفُّ كذلك."""
    with open(path, "rb") as f:
        head = f.read(30)
    if len(head) == 30 and head[8:16] == b"WEBPVP8X":  # بشفافيّة
        return int.from_bytes(head[24:27], "little") + 1, int.from_bytes(head[27:30], "little") + 1
    if len(head) == 30 and head[8:16] == b"WEBPVP8 ":
        return int.from_bytes(head[26:28], "little") & 0x3FFF, int.from_bytes(head[28:30], "little") & 0x3FFF
    return None


# ── الفيديو: سطرٌ كاملٌ `![وصف](اسم.mp4)`، والفيديو نفسُه ليس في المستودع ──
# يُرفَع أصلًا في إصدار `docs-media` على GitHub، ويُسجَّل في `site/data/media.lock.json` باسم ملفّه
# وبصمته وحجمه وأبعاده ومدّته؛ و`build/fetch_docs_media.py` يجلبه إلى `site/.video-cache/` ويطابق
# البصمة، و`build.py` ينسخه من هناك إلى المخرَج فيُخدَم من أصل الموقع. وبجواره في `site/assets/video/`
# ما يُراجَع في المستودع: الغلافُ `اسم.png` (أوّلُ ما يُرى، والفيديو لا يُجلَب قبل التشغيل)، والترجمةُ
# النصّيّة `اسم.vtt` (من لا يسمع يقرؤها، ومن لا يرى يقرأ الوصف).
_SITE_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VIDEO_DIR = os.path.join(_SITE_ROOT, "assets", "video")
VIDEO_LOCK = os.path.join(_SITE_ROOT, "data", "media.lock.json")
VIDEO_MAX = 20 * 1024 * 1024   # حدُّ الفيديو الواحد بالبايت: المضيفُ يرفض ما فوق ‎25‎ ميغابايت للملفّ
SHOTS_DIR = os.path.join(_SITE_ROOT, "assets", "shots")
SHOTS_DATA = os.path.join(_SITE_ROOT, "data", "shots.json")
_VID_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*\.mp4$")
_SHA = re.compile(r"^[0-9a-f]{64}$")
_TAG = re.compile(r"^[a-z0-9][a-z0-9.-]*$")   # وسمُ الإصدار يُلصَق في رابط الجلب: لا شرطةَ مائلةً ولا `..`
_VID_SIDE = 7680                                # أطولُ ضلعٍ يُقبل (8K)، وأطولُ مدّةٍ ساعة: رقمٌ أكبرُ خطأُ كتابة
_VID_SECS = 3600


_LOCK_DEFAULT = VIDEO_LOCK


def _lock_error(what):
    # المسارُ كما يقرؤه القارئ: قفلُ المستودع باسمه المعروف، وغيرُه (‏`--lock`، أو قفلُ `--add` قبل اعتماده) كاملًا.
    raise SystemExit("%s: %s" % ("site/data/media.lock.json" if VIDEO_LOCK == _LOCK_DEFAULT else VIDEO_LOCK, what))


def read_video_lock():
    """‏(وسمُ الإصدار، {اسم: مدخل}) من `media.lock.json` بعد التحقّق من كلّ شيءٍ فيه؛ وبلا ملفٍّ لا فيديو.

    اسمُ الملفّ `<الاسم>-<أوّل ‎12‎ من البصمة>.mp4`: فيديو جديدٌ اسمٌ جديد، فلا يرى زائرٌ نسخةً
    قديمةً من مخبئه، ولا يُستبدَل أصلٌ منشورٌ في الإصدار تحت قدمَي نشرٍ جارٍ. واسمُ المدخل نفسُه
    مقيَّد: منه يُشتقّ اسمُ الملفّ الذي يُكتب في المخبأ وفي المخرَج، فـ`../x` يكتب خارجهما."""
    if not os.path.isfile(VIDEO_LOCK):
        return None, {}
    with open(VIDEO_LOCK, encoding="utf-8") as f:
        lock = json.load(f)
    if not isinstance(lock, dict) or not isinstance(lock.get("videos"), dict):
        _lock_error("الجذرُ كائنٌ فيه `videos` كائنًا {اسم: مدخل}")
    tag = lock.get("tag")
    if not (isinstance(tag, str) and _TAG.match(tag)):
        _lock_error("`tag` وسمُ إصدارٍ بحروفٍ لاتينيّةٍ صغيرةٍ وأرقامٍ ونقاطٍ وشرطات: %r" % (tag,))
    for stem, e in lock["videos"].items():
        ok = (isinstance(e, dict) and _VID_NAME.match(stem + ".mp4")
              and _SHA.match(str(e.get("sha256", "")))
              and e.get("file") == "%s-%s.mp4" % (stem, e["sha256"][:12])
              and all(type(e.get(k)) is int and e[k] > 0 for k in ("size", "width", "height"))
              and e["size"] <= VIDEO_MAX and max(e["width"], e["height"]) <= _VID_SIDE
              and type(e.get("duration")) in (int, float) and 0 < e["duration"] <= _VID_SECS
              and type(e.get("audio")) is bool)
        if not ok:
            _lock_error("مدخلُ «%s» ناقصٌ أو معطوب — الاسمُ بحروفٍ لاتينيّةٍ صغيرةٍ وأرقامٍ وشرطات، وsha256 كاملة، "
                        "وfile `%s-<أوّل ‎12‎ من البصمة>.mp4`، وsize ‏(≤ ‎%d‎ ميغابايت) وwidth وheight ‏(≤ ‎%d‎) "
                        "أعدادٌ صحيحةٌ موجبة، وduration بالثواني ‏(≤ ‎%d‎)، وaudio ‏true أو false — "
                        "و`python build/fetch_docs_media.py --add` يكتب المدخلَ من الملفّ نفسِه"
                        % (stem, stem, VIDEO_MAX // (1024 * 1024), _VID_SIDE, _VID_SECS))
    return tag, lock["videos"]


def video_lock():
    """‏{اسم: مدخل} من `media.lock.json`، كما في `read_video_lock`."""
    return read_video_lock()[1]


# رابطٌ في نسبة الصوت بعد تهريبها: نصٌّ بلا أقواس، وعنوانُ https بلا مسافةٍ ولا علامةِ اقتباس.
_CREDIT_LINK = re.compile(r"\[([^\[\]]+)\]\((https://[^()\s\"'<>]+)\)")


_CUE_AT = re.compile(r"((?:\d{2,}:)?[0-5]\d:[0-5]\d\.\d{3})[ \t]+-->[ \t]+((?:\d{2,}:)?[0-5]\d:[0-5]\d\.\d{3})(?:[ \t]|$)")


def _cue_times(line):
    """(البداية، النهاية) بالثواني من سطر التوقيت."""
    m = _CUE_AT.match(line)
    at = [sum(float(x) * 60 ** k for k, x in enumerate(reversed(t.split(":")))) for t in m.groups()] if m else [0, 0]
    if at[0] >= at[1]:
        raise ValueError("توقيتٌ بغير صيغته، وقد تسقط جملتُه من الفيديو: «%s». صيغتُه `00:01.000 --> 00:02.500`، وبدايتُه قبل نهايته" % line)
    return tuple(at)


def read_cues(data):
    """جملُ ترجمة WebVTT وملاحظاتُها: ‏(cues, notes)، والجملةُ (نصٌّ بلا وسومٍ في سطرٍ واحد، بدايتُها، نهايتُها).
    ‏`NOTE` لا يعرضه المشغّل، و`NOTE الصوت: …` نسبةُ الصوت تُكتب تحت نصّ الفيديو [MEDIA-02]."""
    text = data.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")
    cues, notes = [], []
    blocks = re.split(r"\n[ \t]*\n", text.strip())
    if "-->" in blocks[0]:
        raise ValueError("جملةٌ ملاصقةٌ لسطر `WEBVTT` بلا سطرٍ فارغٍ بينهما: المشغّلُ قد يعرضها ونصُّ الفيديو يُسقطها")
    for block in blocks[1:]:
        # ‏`STYLE` و`REGION` بلا `-->` (‏المواصفةُ تمنعه فيهما)، فلا يُقرآن جملةً.
        lines = [x.strip() for x in block.split("\n") if x.strip()]
        if not lines:   # فراغٌ بين فاصلين: ‏"a\n\n \n\nb"
            continue
        if lines[0] == "NOTE" or lines[0].startswith(("NOTE ", "NOTE\t")):
            notes.append(" ".join([lines[0][4:].strip()] + lines[1:]).strip())
            continue
        at = next((i for i, x in enumerate(lines) if "-->" in x), None)
        if at is not None and lines[at + 1:]:
            cue = html.unescape(re.sub(r"<[^>]*>", "", " ".join(lines[at + 1:])))
            cues.append((re.sub(r"\s+", " ", cue).strip(),) + _cue_times(lines[at]))
    return cues, notes


def read_vtt(data):
    """كما في `read_cues`، والجملُ نصوصُها وحدَها."""
    cues, notes = read_cues(data)
    return [c[0] for c in cues], notes


def _sec(t):
    return ("%.3f" % t).rstrip("0").rstrip(".")


def _video(alt, name, path_hint, base):
    stem = name[:-4]
    e = video_lock().get(stem)
    if not e:
        raise SystemExit("%s: الفيديو «%s» ليس في site/data/media.lock.json" % (path_hint, stem))
    poster = os.path.join(VIDEO_DIR, stem + ".png")
    if not os.path.isfile(poster):
        raise SystemExit("%s: غلافُ الفيديو غيرُ موجود: site/assets/video/%s.png" % (path_hint, stem))
    if os.path.getsize(poster) > MEDIA_MAX:
        raise SystemExit("%s: غلافُ الفيديو %s.png أكبرُ من %d كيلوبايت" % (path_hint, stem, MEDIA_MAX // 1024))
    if png_size(poster) != (e["width"], e["height"]):
        raise SystemExit("%s: غلافُ الفيديو site/assets/video/%s.png ليس PNG بأبعاد الفيديو ‎%dx%d‎"
                         % (path_hint, stem, e["width"], e["height"]))
    vtt = os.path.join(VIDEO_DIR, stem + ".vtt")
    if not os.path.isfile(vtt):
        raise SystemExit("%s: ترجمةُ الفيديو النصّيّة غيرُ موجودة: site/assets/video/%s.vtt" % (path_hint, stem))
    with open(vtt, "rb") as f:
        data = f.read()
    # نهايةُ السطر CRLF أو LF أو CR وحدَها، وBOM قبلها تسمح به المواصفة (‏Notepad يكتبه)
    if not re.match(rb"(?:\xef\xbb\xbf)?WEBVTT[\r\n \t]", data[:11]):
        raise SystemExit("%s: site/assets/video/%s.vtt ليست WebVTT (أوّلُها `WEBVTT`)" % (path_hint, stem))
    try:
        cues, notes = read_cues(data)
    except ValueError as err:
        raise SystemExit("%s: site/assets/video/%s.vtt: %s" % (path_hint, stem, err))
    if not cues:
        raise SystemExit("%s: site/assets/video/%s.vtt بلا جملة، ومنها يُكتب نصُّ الفيديو تحته" % (path_hint, stem))
    voice = [n for n in notes if n.startswith("الصوت:")]
    if e["audio"] and len(voice) != 1:
        raise SystemExit("%s: في الفيديو «%s» صوت، فترجمتُه site/assets/video/%s.vtt تحمل `NOTE الصوت: …` "
                         "واحدةً تقول من أين هو (مولَّدٌ أم إنسان، ونسبتُه)" % (path_hint, stem, stem))
    v = "%s/assets/video/" % base
    # المدّةُ بالثواني مقرَّبةً نصفًا إلى أعلى (‏`round` مصرفيٌّ: ‎74.5‎ ⇐ ‎74‎)، وأقلُّها ثانية.
    secs = max(1, int(e["duration"] + 0.5))
    # ‏`preload="none"`: لا يُجلَب بايتٌ قبل أن يضغط القارئُ تشغيل، والغلافُ يملأ المكان. ولا `autoplay`.
    # والرابطُ داخل `<video>` لمتصفّحٍ لا يشغّل MP4: يُنزَّل الملفُّ بدلَ مستطيلٍ صامت.
    # والوصفُ ظاهرٌ تحته، وهو اسمُ الـ`<figure>` لقارئ الشاشة؛ فلا `aria-label` على `<video>` يكرّره.
    # والمدّةُ بين قوسين بعد الوصف لا ملاصقةً له، وقارئُ الشاشة يسمع «المدّة» قبل الرقم، ومعها «بلا صوت»
    # لفيديو لا صوتَ فيه: من يرفع الصوتَ لا يظنّ أنّ شيئًا تعطّل.
    # وبعده نصُّ الفيديو جملةً جملة من ترجمته، مطويًّا: من لا يشغّله يقرؤه، والبحثُ يجده. ومع الصوت نسبتُه،
    # وروابطُها (‏`[نص](https://…)` في سطر `NOTE`) كي تفي برخصة CC BY: المصدرُ والرخصةُ رابطان.
    # بعد `</figure>` لا داخلها: ‏`figcaption` أوّلُ أبناء الشكل أو آخرُها، وهو وحدَه اسمُه.
    credit = ('<p class="credit">%s</p>' % _CREDIT_LINK.sub(r'<a href="\2">\1</a>', html.escape(voice[0], quote=False))
              if e["audio"] else "")
    # وكلُّ جملةٍ معها وقتُها: `media.js` يجعلها زرًّا ينتقل إليه، ويعلّم ما يُقال الآن [DSN-08].
    transcript = ('<details class="transcript"><summary>نصُّ الفيديو</summary><ol class="lines" role="list">%s</ol>%s</details>'
                  % ("".join('<li data-a="%s" data-b="%s"><span class="at" dir="ltr">%d:%02d</span> <span>%s</span></li>'
                             % (_sec(a), _sec(b), a // 60, a % 60, html.escape(c)) for c, a, b in cues), credit))
    return ('<figure class="video"><div class="screen"><video controls preload="none" playsinline width="%d" height="%d" poster="%s%s.png">'
            '<source src="%s%s" type="video/mp4">'
            '<track kind="captions" src="%s%s.vtt" srclang="ar" label="العربيّة" default>'
            '<a href="%s%s">نزّل الفيديو (MP4)</a></video></div>'
            '<figcaption>%s <span class="dur">(<span class="sr-only">المدّة </span>'
            '<time datetime="PT%dS" dir="ltr">%d:%02d</time>%s)</span></figcaption></figure>%s'
            % (e["width"], e["height"], v, stem, v, e["file"], v, stem, v, e["file"],
               html.escape(alt), secs, secs // 60, secs % 60, "" if e["audio"] else "، بلا صوت", transcript))


def _img(src, alt, size, cls=""):
    return ('<img%s src="%s" alt="%s" width="%d" height="%d" loading="lazy" decoding="async">'
            % (cls, src, html.escape(alt), size[0], size[1]))


def _pair(alt, stem, path_hint, base):
    """لقطةُ محرابٍ بالسمتين: صورتان، والأنماطُ تُظهر منهما ما يوافق سمةَ الصفحة، و`lazy` تمنع تنزيلَ الأخرى."""
    out, sizes = "", []
    for theme, cls in (("dark", "only-d"), ("light", "only-l")):
        name = "%s-%s.webp" % (stem, theme)
        path = os.path.join(SHOTS_DIR, name)
        if not os.path.isfile(path):
            raise SystemExit("%s: اللقطةُ بالسمتين، وغاب منها site/assets/shots/%s" % (path_hint, name))
        if os.path.getsize(path) > MEDIA_MAX:
            raise SystemExit("%s: اللقطةُ %s أكبرُ من %d كيلوبايت" % (path_hint, name, MEDIA_MAX // 1024))
        size = webp_size(path)
        if not size:
            raise SystemExit("%s: ‏site/assets/shots/%s ليست WebP بفقد (lossy)؛ احفظها بغير خيار lossless" % (path_hint, name))
        if size[0] % 2:
            raise SystemExit("%s: عرضُ site/assets/shots/%s ‎%d‎ وهو فرديّ، والملفُّ ضعفُ ما يُعرَض" % (path_hint, name, size[0]))
        sizes.append(size)
        out += _img("%s/assets/shots/%s" % (base, name), alt, (size[0] // 2, (size[1] + 1) // 2), ' class="%s"' % cls)
    if sizes[0] != sizes[1]:
        raise SystemExit("%s: لقطتا %s بمقاسين: ‎%dx%d‎ داكنةً و‎%dx%d‎ فاتحة" % ((path_hint, stem) + sizes[0] + sizes[1]))
    return out


def _shot_data(stem, path_hint):
    """مدخلُ اللقطة في `site/data/shots.json` بعد التحقّق منه، أو قاموسٌ فارغ."""
    with open(SHOTS_DATA, encoding="utf-8") as f:
        d = json.load(f).get(stem, {})

    def pct(v, count):
        return (isinstance(v, list) and len(v) == count
                and all(isinstance(x, (int, float)) and 0 <= x <= 100 for x in v))
    ok = (isinstance(d, dict) and isinstance(d.get("marks", []), list) and all(isinstance(k, dict) for k in d.get("marks", []))
          and set(d) <= {"start", "marks"} and d.get("start", "left") == "left"
          and all(set(k) <= {"box", "at"} and pct(k.get("box"), 4) and pct(k.get("at", [0, 0]), 2)
                  and k["box"][0] + k["box"][2] <= 100 and k["box"][1] + k["box"][3] <= 100 for k in d.get("marks", [])))
    if not ok:
        raise SystemExit("%s: مدخلُ «%s» في site/data/shots.json غيرُ صالح: `start` قيمتُه `left`، و`marks` لكلٍّ منها "
                         "`box` ‏[يسار، أعلى، عرض، ارتفاع] و`at` ‏[يسار، أعلى] نِسبًا مئويّةً داخل الصورة" % (path_hint, stem))
    return d


# عدسةٌ فيها علامةُ زائد، لزرّ التكبير.
_PLUS = ('<svg viewBox="0 0 20 20" aria-hidden="true"><circle cx="8.5" cy="8.5" r="6"/>'
         '<path d="m13 13 5 5M8.5 6v5M6 8.5h5"/></svg>')


def _parts(lines, i, count, path_hint):
    """(بنودُ القائمة تحت لقطةٍ مرقّمة، السطرُ بعدها): بندٌ في سطرٍ لكلّ رقم، يليها سطرٌ فارغ."""
    while i < len(lines) and not lines[i].strip():
        i += 1
    rows = []
    while i < len(lines) and lines[i].strip():
        rows.append(lines[i].strip())
        i += 1
    want = ["%d." % k for k in range(1, count + 1)]
    if [r.split(" ", 1)[0] for r in rows] != want or any(" " not in r or _LINK.search(r) for r in rows):
        raise SystemExit("%s: تحت اللقطة المرقّمة قائمةٌ من 1 إلى %d، كلُّ بندٍ في سطرٍ وبلا روابط، يليها سطرٌ فارغ"
                         % (path_hint, count))
    return [inline(r.split(" ", 1)[1]) for r in rows], i


def _figure(lines, i, path_hint, base):
    """(وسمُ الشكل، السطرُ بعده). واللقطةُ المرقّمة تأخذ قائمتَها معها."""
    line = lines[i].strip()
    m = _IMG.match(line)
    if not m:
        raise SystemExit('%s: الصورةُ سطرٌ كاملٌ بصيغة `![وصف](اسم.png)` أو `![وصف](اسم.png "شرح")` لا غير: %s' % (path_hint, line))
    alt, name, caption = m.group(1).strip(), m.group(2), (m.group(3) or "").strip()
    if not alt:
        raise SystemExit("%s: صورةٌ بلا وصف — اكتب ما فيها بين القوسين المربّعين: %s" % (path_hint, line))
    pair = _PAIR_NAME.match(name)
    if not (_IMG_NAME.match(name) or _VID_NAME.match(name) or pair):
        raise SystemExit("%s: اسمُ الصورة ملفُّ PNG في `site/assets/media/` (أو لقطةٌ `اسم-{dark,light}.webp` من "
                         "`site/assets/shots/`، أو اسمُ فيديو MP4 من "
                         "`site/data/media.lock.json`) بحروفٍ لاتينيّةٍ صغيرةٍ وأرقامٍ وشرطات، بلا مجلّد: %s"
                         % (path_hint, name))
    if base is None:
        raise SystemExit("%s: صورةٌ في نصٍّ لا يعرف موضعَ صفحته: %s" % (path_hint, line))
    if name.endswith(".mp4"):
        if caption:
            raise SystemExit("%s: الفيديو يظهر وصفُه تحته، فلا شرحَ ثانيًا بين علامتَي اقتباس: %s" % (path_hint, line))
        return _video(alt, name, path_hint, base), i + 1
    data = {}
    if pair:
        imgs, data = _pair(alt, pair.group(1), path_hint, base), _shot_data(pair.group(1), path_hint)
    else:
        path = os.path.join(MEDIA_DIR, name)
        if not os.path.isfile(path):
            raise SystemExit("%s: الصورةُ غيرُ موجودة: site/assets/media/%s" % (path_hint, name))
        if os.path.getsize(path) > MEDIA_MAX:
            raise SystemExit("%s: الصورةُ %s أكبرُ من %d كيلوبايت — اضغطها أو قُصّها"
                             % (path_hint, name, MEDIA_MAX // 1024))
        size = png_size(path)
        if not size:
            raise SystemExit("%s: ليست PNG: site/assets/media/%s" % (path_hint, name))
        imgs = _img("%s/assets/media/%s" % (base, name), alt, size)
    i, marks, parts = i + 1, data.get("marks", []), ""
    if marks:
        rows, i = _parts(lines, i, len(marks), path_hint)
        # الإطاراتُ والأرقامُ للعين: من لا يراها يقرأ القائمةَ والوصف. وmedia.js يجعل كلَّ بندٍ زرًّا يضيء ناحيتَه،
        # فبلا سكربتٍ لا زرَّ لا يعمل. و`role="list"`: سفاري يُسقط دلالةَ قائمةٍ بلا علامات.
        imgs += '<span class="clip" aria-hidden="true">%s</span>' % "".join(
            '<span class="box" style="left:%g%%;top:%g%%;width:%g%%;height:%g%%"></span>' % tuple(k["box"]) for k in marks)
        for n, k in enumerate(marks, 1):
            x, y, w, h = k["box"]
            imgs += '<span class="n" aria-hidden="true" style="left:%g%%;top:%g%%">%d</span>' % (
                tuple(k.get("at", [x + w / 2, y + h / 2])) + (n,))
        parts = '<ol class="parts" role="list">%s</ol>' % "".join(
            '<li><div class="part"><i>%d</i><span>%s</span></div></li>' % (n, r) for n, r in enumerate(rows, 1))
    # ‏`figcaption` آخرُ أبناء الشكل، والأنماطُ ترسمه تحت الصورة قبل الزرّ. والزرُّ مخفيٌّ حتّى يرى media.js أنّ الصورةَ
    # معروضةٌ أصغرَ من حجمها.
    return ('<figure class="pic%s"%s><div class="shot">%s</div>'
            '<button class="zoom" type="button" aria-label="كبِّر الصورة: %s" hidden>%s كبِّر الصورة</button>%s%s</figure>'
            % (" map" if marks else "", ' data-start="left"' if data.get("start") else "", imgs, html.escape(alt), _PLUS, parts,
               "<figcaption>%s</figcaption>" % inline(caption) if caption else ""), i)


def render_md(src, path_hint, _parts=False, base=None):
    """Markdown → (html, headings) — headings تُستعمل لبناء الفهرس الجانبيّ.

    و`base` أصلُ الموقع من الصفحة (‏`..` أو `../..`) لروابط الصور؛ وبلا قيمةٍ تُرفَض الصورة.
    ورفضُ `inline` لصورةٍ داخل نصٍّ لا يعرف ملفَّه: يُضاف اسمُه هنا، في الاستدعاء الأعلى."""
    try:
        return _render_md(src, path_hint, _parts, base)
    except InlineImage as e:
        if _parts:
            raise
        raise SystemExit("%s: %s" % (path_hint, e))


def _render_md(src, path_hint, _parts, base):
    """جسمُ `render_md`.

    و`_parts` للاستدعاء من داخل بند قائمة: الكتلُ قائمةً لا نصًّا واحدًا، فتُضمّ الفقرةُ الأولى
    وحدَها إلى نصّ البند (ضمُّ «<p>…</p>» كلِّه كان يلتقط ما بين أوّل فقرةٍ وآخرها فيكسر الوسوم)."""
    lines = src.split("\n")
    out, headings = [], []
    i, n = 0, len(lines)
    seen_ids = set()

    def heading_id(txt):
        base = re.sub(r"[^\w؀-ۿ]+", "-", txt).strip("-") or "قسم"
        hid, k = base, 2
        while hid in seen_ids:
            hid, k = "%s-%d" % (base, k), k + 1
        seen_ids.add(hid)
        return hid

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # كتلةُ كود
        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            body, i = [], i + 1
            while i < n and not lines[i].strip().startswith("```"):
                body.append(lines[i])
                i += 1
            i += 1
            cls = ' class="lang-%s"' % html.escape(lang) if lang else ""
            # لغةٌ كلماتُها عربيّةٌ تُعرَض من اليمين كما يفتحها محراب (‏DR-02)، وغيرُها من اليسار.
            pre = '<pre class="rtl">' if lang in RTL_CODE else "<pre>"
            out.append("%s<code%s>%s</code></pre>" % (pre, cls, html.escape("\n".join(body))))
            continue

        # عنوان
        m = re.match(r"^(#{2,3})\s+(.+)$", stripped)
        if m:
            lvl, txt = len(m.group(1)), m.group(2).strip()
            # ‏`{قديم: مرساة}` بعد عنوانٍ أُعيدت تسميتُه: مرساتُه السابقةُ تبقى تعمل، فإصداراتٌ شُحنت تحمل
            # رابطَها [BR-15]. والفهرسُ والبحثُ يريان العنوانَ وحدَه.
            old = ""
            alias = re.match(r"^(.*\S)\s+\{قديم:\s*([^\s{}]+)\s*\}$", txt)
            if alias:
                txt, old = alias.group(1), alias.group(2)
            elif "{قديم" in txt:
                raise SystemExit("%s: مرساةٌ قديمةٌ لا تُقرأ — تُكتب `## العنوان {قديم: المرساة}`: %s"
                                 % (path_hint, stripped))
            hid = heading_id(txt)
            if old:
                if old in seen_ids:
                    raise SystemExit("%s: المرساةُ القديمة `%s` معرِّفُ عنوانٍ آخر في الصفحة." % (path_hint, old))
                seen_ids.add(old)
                old = '<a id="%s"></a>' % html.escape(old)
            headings.append((lvl, hid, txt))
            out.append('<h%d id="%s">%s%s</h%d>' % (lvl, hid, old, inline(txt), lvl))
            i += 1
            continue

        if stripped.startswith("# "):
            raise SystemExit(
                "%s: عنوانُ h1 يأتي من `NAV` في sitegen/data.py لا من المتن." % path_hint)

        # جدول
        if stripped.startswith("|"):
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")])
                i += 1
            if len(rows) >= 2 and set("".join(rows[1])) <= set("-: "):
                head, body = rows[0], rows[2:]
            else:
                head, body = None, rows
            # على الهاتف يصير كلُّ صفٍّ كتلة (‏`.stack` في `mihrab-docs.css`)، وما بعد عمودين يحمل اسمَ عموده.
            t = ['<div class="table-wrap"><table class="stack">']
            label = [plain(c) for c in head] if head and len(head) > 2 else []
            if head:
                t.append("<thead><tr>%s</tr></thead>"
                         % "".join("<th>%s</th>" % inline(c) for c in head))
            t.append("<tbody>")
            for r in body:
                t.append("<tr>%s</tr>" % "".join(
                    "<td%s>%s</td>" % (' data-l="%s"' % html.escape(label[k], quote=True) if 0 < k < len(label) else "", inline(c))
                    for k, c in enumerate(r)))
            t.append("</tbody></table></div>")
            out.append("".join(t))
            continue

        # ── اقتباسٌ ⇐ لافتةُ قيد ──
        # كلُّ استعمالٍ لـ`>` في محتوانا واحد: «هذا لا يعمل في نسخة المتصفّح».
        # وكان الراسمُ لا يعرفه أصلًا، فيمرّ **صامتًا** — على خلاف عهد هذا
        # الملفّ نفسِه («وكلُّ ما لا تدعمه هذه الدالّة يُرفَض صراحةً») — فتظهر
        # في سبع صفحاتٍ فقرةٌ تبدأ بـ«‏&gt; » ثمّ تلتحم بالفقرة التي تليها،
        # فيقرأ المبتدئُ علامةً غريبةً وجملتين ملتصقتين في أوّل سطرٍ يراه.
        if stripped.startswith(">"):
            quote = []
            while i < n and lines[i].strip().startswith(">"):
                quote.append(re.sub(r"^>\s?", "", lines[i].strip()))
                i += 1
            out.append('<blockquote class="note">%s</blockquote>'
                       % ("<p>%s</p>" % inline(" ".join(q for q in quote if q))))
            continue

        # ── تعليقُ HTML سطرًا كاملًا: علامةٌ للأدوات لا للقارئ ──
        # علاماتُ الجداول المولَّدة في `dev/checks.md` (‏`--write` يكتب بينها). تُسقَط لا تُعرَض:
        # تمريرُها فقرةً يُظهر للزائر «&lt;!-- مولَّد…». وتعليقٌ على أكثرَ من سطرٍ يوقف البناء.
        if stripped.startswith("<!--"):
            if not stripped.endswith("-->"):
                raise SystemExit("%s: تعليقُ HTML في سطرٍ واحدٍ فقط: %s" % (path_hint, stripped))
            i += 1
            continue

        # قائمة
        if _MARK.match(stripped):
            ordered = bool(re.match(r"^\d+\.\s", stripped))
            start = int(re.match(r"^(\d+)", stripped).group(1)) if ordered else 1
            indent0 = _indent(line)
            items, cin = [], indent0 + 1

            def _next_text(k):
                while k < n and not lines[k].strip():
                    k += 1
                return k

            def _same_type(s):
                return bool(re.match(r"^\d+\.\s", s)) == ordered

            after_blank = False
            while i < n:
                cur = lines[i]
                cs = cur.strip()
                ind = _indent(cur)
                # سطرٌ فارغ: يُتخطّى إن تلاه ما يخصّ القائمة (بندٌ شقيقٌ من نوعها، أو تكملةٌ بعرض المتن) —
                # صيغةُ GitHub المألوفة «خطوة، سطرٌ فارغ، كتلةٌ مزاحة، سطرٌ فارغ، الخطوةُ التالية» — وإلّا
                # انتهت القائمة. وما بعد السطر الفارغ أقلَّ من عرض المتن ليس من البند (كـCommonMark).
                if not cs:
                    k = _next_text(i)
                    nxt = lines[k].strip() if k < n else ""
                    if k < n and items and (_indent(lines[k]) >= cin or (
                            _MARK.match(nxt) and _indent(lines[k]) < cin and _same_type(nxt))):
                        i = k
                        after_blank = True
                        continue
                    break
                m = _MARK.match(cs)
                # بندٌ شقيق: علامةٌ مزاحةٌ أقلَّ من بداية متن البند السابق (كـCommonMark)؛ وما بلغها متداخل.
                # وعلامةٌ من النوع الآخر هناك تنهي القائمة: «- b» بمسافتين تحت «1. a» قائمةٌ نقطيّةٌ جديدة
                # لا خطوةٌ مرقّمةٌ ثانية (كان يُرقَّم صامتًا).
                if m and ind < cin:
                    if not _same_type(cs):
                        break
                    items.append([inline(cs[m.end():]), []])
                    cin = ind + m.end()
                    after_blank = False
                    i += 1
                    continue
                # ما أُزيح تحت البند جزءٌ منه: سطرٌ يكمله، أو كتلةُ كود، أو قائمةٌ متداخلة.
                # وبلا هذا كانت كتلةُ الكود في خطوةٍ مرقّمة تقطع القائمة، فيبدأ ما بعدها من ١.
                if ind > indent0:
                    block, fence = [], False
                    while i < n:
                        b = lines[i]
                        bs = b.strip()
                        if not fence and not bs:
                            k = _next_text(i)
                            if k < n and _indent(lines[k]) >= cin:
                                block.extend([""] * (k - i))
                                i = k
                                continue
                            break
                        if not fence and (_indent(b) <= indent0 or (_MARK.match(bs) and _indent(b) < cin)):
                            break
                        if bs.startswith("```"):
                            fence = not fence
                        block.append(b)
                        i += 1
                    # الإزاحةُ المنزوعة من أسطر البند خارج السياج وسطرَي السياج نفسِه: سطرٌ في العمود صفر داخل
                    # الكود (نصُّ heredoc) لا يجعلها صفرًا فتبقى مسافاتُ الإزاحة في سائر الكود. ولا يُقصّ من
                    # سطرٍ أقلّ إزاحةً منها إلّا مسافاتُه.
                    widths, inside = [], False
                    for b in block:
                        if b.strip().startswith("```"):
                            widths.append(_indent(b))
                            inside = not inside
                        elif b.strip() and not inside:
                            widths.append(_indent(b))
                    cut = min(widths)
                    parts, heads = render_md("\n".join(b[min(cut, _indent(b)):] for b in block),
                                             path_hint, _parts=True, base=base)
                    if heads:
                        raise SystemExit("%s: عنوانٌ داخل بند قائمة — أخرجه منها: %s"
                                         % (path_hint, heads[0][2]))
                    # الفقرةُ الأولى تكملةُ نصّ البند ما لم يسبقها شيءٌ ولا سطرٌ فارغ (السطرُ الفارغ يفصل
                    # فقرتين كما في GitHub، وضمُّهما يلصق جملتين)؛ وما بعدها كتلٌ في البند كما هي.
                    if parts and parts[0].startswith("<p>") and not items[-1][1] and not after_blank:
                        items[-1][0] += " " + parts.pop(0)[3:-4]
                    items[-1][1].extend(parts)
                    after_blank = False
                    continue
                break
            tag = "ol" if ordered else "ul"
            attr = ' start="%d"' % start if start != 1 else ""
            # خطواتٌ لكلٍّ منها صورةٌ وحدَها: الخطوةُ بجانب صورتها. والترقيمُ من العدّاد نفسِه (‏`list-item`) فيتبع `start`.
            if ordered and all(len(extra) == 1 and extra[0].startswith('<figure class="pic"') for _, extra in items):
                out.append('<ol class="walk" role="list"%s>%s</ol>' % (attr, "".join(
                    "<li><p>%s</p>%s</li>" % (txt, extra[0]) for txt, extra in items)))
                continue
            out.append("<%s%s>%s</%s>" % (tag, attr, "".join(
                "<li>%s%s</li>" % (txt, "\n".join(extra)) for txt, extra in items), tag))
            continue

        # صورة: سطرٌ كاملٌ يبدأ بـ`![`
        if stripped.startswith("!["):
            fig, i = _figure(lines, i, path_hint, base)
            out.append(fig)
            continue

        # فقرة
        para = []
        while i < n and lines[i].strip() and not re.match(
                r"^(#{1,3}\s|```|\||[-*]\s|\d+\.\s|>|!\[)", lines[i].strip()):
            para.append(lines[i].strip())
            i += 1
        out.append("<p>%s</p>" % inline(" ".join(para)))

    return (out if _parts else "\n".join(out)), headings


# ═════════════════════ الترويسة (front-matter) ═════════════════════
def parse_front_matter(raw, path_hint):
    if not raw.startswith("---\n"):
        raise SystemExit("%s: لا ترويسةَ front-matter." % path_hint)
    end = raw.find("\n---\n", 4)
    if end == -1:
        raise SystemExit("%s: ترويسةٌ غير مغلقة." % path_hint)
    meta = {}
    for ln in raw[4:end].split("\n"):
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        if ":" not in ln:
            raise SystemExit("%s: سطرُ ترويسةٍ بلا نقطتين: %s" % (path_hint, ln))
        k, v = ln.split(":", 1)
        meta[k.strip()] = v.strip().strip('"')
    return meta, raw[end + 5:]


# ═════════════════════ فهرسُ البحث: النصُّ المجرَّد وبدائلُ المسرد ═════════════════════
def plain(md):
    """نصُّ سطرٍ من التعليم كما يُقرأ: بلا وسمٍ ولا كيان، فمن يضعه في الصفحة يهرّبه مرّةً واحدة."""
    return html.unescape(re.sub(r"<[^>]+>", "", inline(md))).strip()


def strip_tags(s):
    # المشغّلُ (رابطُ «نزّل الفيديو» الاحتياطيّ) ومدّتُه تحت الوصف لا يدخلان نصَّ فهرس البحث: ضجيجٌ في المقتطف.
    # ونصُّ الفيديو يدخله، بلا عنوانه ولا أوقاتِ جمله ولا نسبةِ الصوت.
    s = re.sub(r'<video\b.*?</video>|<span class="dur">\(.*?\)</span>'
               r'|<summary>نصُّ الفيديو</summary>|<span class="at".*?</span>|<p class="credit">.*?</p>', " ", s, flags=re.S)
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


_GLOSSARY_CACHE = None


def glossary_aliases(text):
    """بدائلُ المسرد لكلّ مصطلحٍ معتمَدٍ ورد في النصّ — لفهرس البحث وحدَه: الممنوعةُ (`forbidden`)، وما ليس
    ممنوعًا لأنّ له معنًى آخر ويبحث به القارئ (`search`، مثل «الامتدادات» للإضافات [BR-15]).

    والكلمةُ المفردةُ المنتهيةُ بتاءٍ مربوطة تُلحَق بجمعها السالم (‏«الإضافة» ⇐
    «الإضافات»): ما على الشاشة جمعٌ في الغالب (عنوانُ الشريط الجانبيّ)، والبحثُ
    مطابقةُ نصٍّ لا صرف. ولا يُجمَع المركَّب ولا ما لا ينتهي بالتاء. والمعتمَدُ كذلك يُعرَف بجمعه: عنوانُ الصفحة
    «الإضافات» لا «الإضافة»."""
    def plural(w):
        return w[:-1] + "ات" if " " not in w and w.endswith("ة") else w

    global _GLOSSARY_CACHE
    if _GLOSSARY_CACHE is None:
        gpath = os.path.join(DATA, "glossary.json")
        terms = []
        if os.path.isfile(gpath):
            with open(gpath, encoding="utf-8") as f:
                terms = json.load(f).get("terms", [])
        _GLOSSARY_CACHE = [(t["ar"], t.get("forbidden", []) + t.get("search", [])) for t in terms]
    out = []
    for ar, forbidden in _GLOSSARY_CACHE:
        if ar not in text and plural(ar) not in text:
            continue
        for w in forbidden:
            for form in (w, plural(w)):
                if form not in out:
                    out.append(form)
    return " ".join(out)
