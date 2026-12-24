#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""جدولُ حالاتٍ لـ`render_md` في `site/sitegen/text.py` [MD-01] — ما يُرسَم بالبايت، وما يُرفَض.

    python tests/docs/test_render_md.py

لماذا جدولٌ لا الحارسُ وحده: ‏[MD-01] في `check_site.py` يقيس مخرَجَ **المحتوى الحاليّ**، وكثيرٌ من
فروع القوائم لا يمرّنه محتوى اليوم (بندٌ يبدأ برقمٍ غير ١، عنوانٌ مكرَّر). وما يمرّنه يُعطَب فيُسقط
المخرَجُ كتلةً أو سطرًا والحارسُ أخضر (قِيس: كتلُ الكود داخل الخطوات تختفي من خمس صفحات، وسطرُ
التكملة يختفي، وكلمتان تلتصقان، والقائمةُ المتداخلة تُسطَّح — كلُّها خضراء). هنا يُقاس كلُّ فرعٍ بحالته.
"""
import json
import os
import pathlib
import sys
import tempfile

sys.dont_write_bytecode = True   # لا `__pycache__` في site/sitegen — [GEN-01] يرفضه
ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
sys.path.insert(0, os.path.join(ROOT, "site"))
import sitegen.text as text  # noqa: E402
from sitegen.text import render_md  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

REJ = SystemExit   # «يُرفَض»: المولِّدُ يوقف البناءَ برسالة
DOCS_BASE = ".."   # أصلُ الموقع من صفحةٍ في التوثيق (‏`/<slug>/`) كما يمرّره build.py، إلّا في حالة «لا أصل»


def FIG(alt, imgs=None, start="", more="", cls="", cap=""):
    """شكلُ صورةٍ كما يرسمه المولِّد: الصورةُ (أو لقطتاها) وزرُّ تكبيرها، ثمّ قائمةُ أرقامها، ثمّ شرحُها [DSN-07]."""
    imgs = imgs or _IMG("media/steps-with-code.png", alt, 737, 447)
    return ('<figure class="pic%s"%s><div class="shot">%s</div><button class="zoom" type="button" aria-label="كبِّر الصورة: %s" hidden>'
            '%s كبِّر الصورة</button>%s%s</figure>' % (cls, start, imgs, alt, text._PLUS, more, "<figcaption>%s</figcaption>" % cap if cap else ""))


def _IMG(src, alt, w, h, cls=""):
    return '<img%s src="../assets/%s" alt="%s" width="%d" height="%d" loading="lazy" decoding="async">' % (cls, src, alt, w, h)


def PAIR(alt, stem="p", w=10, h=20):
    return "".join(_IMG("shots/%s-%s.webp" % (stem, t), alt, w, h, ' class="only-%s"' % t[0]) for t in ("dark", "light"))


# (المدخل، المتوقَّع بالبايت أو REJ، الوسم) — الوسمُ في سطر الفشل لتُقرأ المُصاباتُ عليه.
CASES = [
    # ضغطتان متتاليتان قبعاتٌ مستقلّةٌ بينهما «ثمّ»، لا قبعةٌ واحدةٌ عليها «K Ctrl».
    ("{{Ctrl+K Z}}", '<p><span class="keys"><span class="stroke" dir="ltr"><kbd class="chord" dir="ltr">Ctrl</kbd><span class="plus">+</span>'
     '<kbd class="chord" dir="ltr">K</kbd></span><span class="then">ثمّ</span><span class="stroke" dir="ltr"><kbd class="chord" dir="ltr">Z</kbd></span></span></p>', "chord-two-strokes"),
    # ── مرساةٌ قديمةٌ لعنوانٍ أُعيدت تسميتُه [BR-15] ──
    ("## ب ج {قديم: ا-ج}", '<h2 id="ب-ج"><a id="ا-ج"></a>ب ج</h2>', "old-anchor"),
    ("## ب\n\n## ج {قديم: ب}", REJ, "old-anchor-taken"),
    ("## ج {قديم: ب}\n\n## ب", '<h2 id="ج"><a id="ب"></a>ج</h2>\n<h2 id="ب-2">ب</h2>', "old-anchor-first"),
    ("## ب {قديم: ب}", REJ, "old-anchor-self"),
    ("## ب {قديم}", REJ, "old-anchor-empty"),
    # ── تعليقُ HTML ──
    ("a\n\n<!-- مولَّد: x -->\n\nb", "<p>a</p>\n<p>b</p>", "comment-dropped"),
    ("<!-- x\n-->", REJ, "comment-multiline"),
    # ── ما أُزيح تحت البند ──
    # ── شفرةٌ كلماتُها عربيّةٌ من اليمين كما في محراب، وغيرُها من اليسار ──
    ("```alif\nس\n```", '<pre class="rtl"><code class="lang-alif">س</code></pre>', "fence-alif-rtl"),
    ("```python\nx\n```", '<pre><code class="lang-python">x</code></pre>', "fence-python-ltr"),
    ("1. a\n   b\n2. c", "<ol><li>a b</li><li>c</li></ol>", "cont-text"),
    ("1. a\n   ```sh\n   x\n   ```\n2. b",
     '<ol><li>a<pre><code class="lang-sh">x</code></pre></li><li>b</li></ol>', "cont-code"),
    ("1. a\n   b\n   ```\n   x\n   ```\n   c",
     "<ol><li>a b<pre><code>x</code></pre>\n<p>c</p></li></ol>", "cont-text-code-text"),
    ("1. a\n   ```\n   x\n\n   y\n   ```", "<ol><li>a<pre><code>x\n\ny</code></pre></li></ol>", "cont-fence-blank"),
    # سطرٌ في العمود صفر داخل السياج (نصُّ heredoc) لا يُبقي إزاحةَ البند في سائر الكود.
    ("1. a\n   ```\n   cat <<EOF\nraw\n   EOF\n   ```", "<ol><li>a<pre><code>cat &lt;&lt;EOF\nraw\nEOF</code></pre></li></ol>",
     "cont-fence-col0"),
    # صيغةُ GitHub: سطرٌ فارغ قبل الكتلة المزاحة وبعدها، والقائمةُ واحدة.
    ("1. a\n\n   ```\n   x\n   ```\n\n2. b", "<ol><li>a<pre><code>x</code></pre></li><li>b</li></ol>", "cont-loose"),
    # والفقرةُ بعد سطرٍ فارغ فقرةٌ ثانيةٌ في البند لا تكملةُ جملته (GitHub يرسمهما فقرتين).
    ("1. a\n\n   b\n2. c", "<ol><li>a<p>b</p></li><li>c</li></ol>", "cont-loose-text"),
    ("- b\n\n  para", "<ul><li>b<p>para</p></li></ul>", "cont-loose-last"),
    # وما بعد السطر الفارغ أقلَّ من عرض المتن ليس من البند.
    ("1. a\n\n text", "<ol><li>a</li></ol>\n<p>text</p>", "blank-below-content"),
    # ── التداخل والأشقّاء ──
    ("- a\n  1. b\n  2. c\n- d", "<ul><li>a<ol><li>b</li><li>c</li></ol></li><li>d</li></ul>", "nested"),
    ("1. a\n 2. b", "<ol><li>a</li><li>b</li></ol>", "sibling-shallow"),
    ("1. a\n\n2. b", "<ol><li>a</li><li>b</li></ol>", "sibling-loose"),
    ("- a\n\n1. b", "<ul><li>a</li></ul>\n<ol><li>b</li></ol>", "list-type-change"),
    # علامةٌ من النوع الآخر دون عرض المتن تنهي القائمة، ولا تصير خطوةً مرقّمة.
    ("1. a\n- b", "<ol><li>a</li></ol>\n<ul><li>b</li></ul>", "type-switch-noblank"),
    ("1. a\n  - b\n2. c", '<ol><li>a</li></ol>\n<ul><li>b</li></ul>\n<ol start="2"><li>c</li></ol>',
     "type-switch-shallow"),
    ("1. a\n\nb", "<ol><li>a</li></ol>\n<p>b</p>", "list-end"),
    ("3. a\n4. b", '<ol start="3"><li>a</li><li>b</li></ol>', "ol-start"),
    ("1. a\n   ## h", REJ, "heading-in-item"),
    # ── الصور: سطرٌ كاملٌ، ووصفٌ شرط، وأبعادُ الملفّ ──
    ("![خطوات](steps-with-code.png)", FIG("خطوات"), "img-block"),
    ('![a "<b>" &](steps-with-code.png)', FIG("a &quot;&lt;b&gt;&quot; &amp;"), "img-alt-escaped"),
    ("a\n![x](steps-with-code.png)", "<p>a</p>\n" + FIG("x"), "img-ends-para"),
    ("1. a\n   ![x](steps-with-code.png)\n2. b", "<ol><li>a" + FIG("x") + "</li><li>b</li></ol>", "img-in-item"),
    ("`![x](y.png)`", "<p><code>![x](y.png)</code></p>", "img-in-code"),
    ("![](steps-with-code.png)", REJ, "img-no-alt"),
    ("![ ](steps-with-code.png)", REJ, "img-blank-alt"),
    ("a ![x](steps-with-code.png) b", REJ, "img-inline"),
    ("| ![x](steps-with-code.png) |", REJ, "img-in-table"),
    ("## ![x](steps-with-code.png)", REJ, "img-in-heading"),
    ("> ![x](steps-with-code.png)", REJ, "img-in-quote"),
    ("- ![x](steps-with-code.png)", REJ, "img-item-text"),
    ("![x](steps-with-code.png) b", REJ, "img-trailing-text"),
    ('![x](steps-with-code.png "شرح **مهمّ**")', FIG("x", cap="شرح <b>مهمّ</b>"), "img-caption"),
    ('![x](steps-with-code.png "")', REJ, "img-caption-empty"),
    ('![x](steps-with-code.png "شرح" ب)', REJ, "img-caption-tail"),
    # خطواتٌ لكلٍّ منها صورتُها وحدَها تُرسَم متجاورة، وتبدأ من رقمها؛ وغيرُها قائمةٌ كما كانت.
    ("3. a\n   ![x](steps-with-code.png)\n4. b\n\n   ![y](steps-with-code.png)",
     '<ol class="walk" role="list" start="3"><li><p>a</p>' + FIG("x") + "</li><li><p>b</p>" + FIG("y") + "</li></ol>", "walk"),
    ("- a\n  ![x](steps-with-code.png)", "<ul><li>a" + FIG("x") + "</li></ul>", "walk-not-bullets"),
    ("1. a\n   ![x](steps-with-code.png)\n\n   c", "<ol><li>a" + FIG("x") + "\n<p>c</p></li></ol>", "walk-not-more"),
    ("![x](absent.png)", REJ, "img-missing"),
    # ملفٌّ موجودٌ بحالة أحرفٍ أخرى: على ويندوز لا يرفضه إلّا شرطُ الاسم (‏`isfile` لا يفرّق بين الأحرف)،
    # ويُكسر على مضيف لينكس.
    ("![x](Steps-With-Code.png)", REJ, "img-bad-name"),
    ("![x](media\\steps-with-code.png)", REJ, "img-backslash"),
    ("![x](../media/steps-with-code.png)", REJ, "img-path"),
    ("![x](steps-with-code.png)", REJ, "img-no-base"),
    # ── العناوين ──
    ("## x\n\n## x", '<h2 id="x">x</h2>\n<h2 id="x-2">x</h2>', "heading-dedup"),
]


# ملفّاتٌ لا تُحفَظ في المستودع (ليست PNG، مبتورة، على حدّ الحجم وفوقه) تُكتب في مجلّدٍ مؤقّتٍ يُشار إليه
# بـ`MEDIA_DIR` أثناءها. (الاسم، البايتات، المدخل، المتوقَّع، الوسم)
_HEAD = b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x0dIHDR" + (10).to_bytes(4, "big") + (20).to_bytes(4, "big")
FIXTURES = [
    ("fake.png", b"not a png at all, just text", REJ, "img-not-png"),
    ("short.png", _HEAD[:12], REJ, "img-truncated"),
    ("nosig.png", b"GIF89a\x00\x00" + _HEAD[8:], REJ, "img-bad-signature"),
    ("noihdr.png", _HEAD[:12] + b"tEXt" + _HEAD[16:], REJ, "img-no-ihdr"),
    ("big.png", _HEAD.ljust(text.MEDIA_MAX + 1, b"\x00"), REJ, "img-too-big"),
    ("edge.png", _HEAD.ljust(text.MEDIA_MAX, b"\x00"),
     FIG("x", _IMG("media/edge.png", "x", 10, 20)),
     "img-at-cap"),
]


# اللقطةُ بالسمتين [DSN-07]: ملفّاها وبياناتُها في مجلّدٍ مؤقّتٍ يُشار إليه بـ`SHOTS_DIR`/`SHOTS_DATA` أثناءها.
# ‏(تعديلٌ على الملفّات، مدخلُ `p` في البيانات، المدخل، المتوقَّع، الوسم) — `None` يحذف الملفّ.
def _webp(w, h, kind=b"X"):
    size = (b"\x10\x00\x00\x00" + (w - 1).to_bytes(3, "little") + (h - 1).to_bytes(3, "little") if kind == b"X"
            else b"\x00\x00\x00\x9d\x01\x2a" + (w | 0x4000).to_bytes(2, "little") + (h | 0x8000).to_bytes(2, "little"))
    return b"RIFF\x00\x00\x00\x00WEBPVP8" + kind + b"\x00\x00\x00\x00" + size


_BOX = {"box": [10, 20, 30, 40]}
_P = "![x](p-{dark,light}.webp)"


def MAP(rows, at=("25%", "40%"), after=""):
    marks = ('<span class="clip" aria-hidden="true"><span class="box" style="left:10%;top:20%;width:30%;height:40%"></span></span>'
             '<span class="n" aria-hidden="true" style="left:{};top:{}">1</span>'.format(*at))
    return FIG("x", PAIR("x") + marks, cls=" map", more='<ol class="parts" role="list">%s</ol>' % "".join(
        '<li><div class="part"><i>%d</i><span>%s</span></div></li>' % (n, t) for n, t in enumerate(rows, 1))) + after


SHOT_CASES = [
    ({}, None, _P, FIG("x", PAIR("x")), "pair"),
    ({"p-dark.webp": _webp(20, 41, b" "), "p-light.webp": _webp(20, 41, b" ")}, None, _P, FIG("x", PAIR("x", h=21)), "pair-vp8"),
    ({"p-light.webp": None}, None, _P, REJ, "pair-one-theme"),
    ({"p-light.webp": _webp(20, 42)}, None, _P, REJ, "pair-two-sizes"),
    ({"p-dark.webp": _webp(21, 40), "p-light.webp": _webp(21, 40)}, None, _P, REJ, "pair-odd-width"),
    ({"p-dark.webp": _webp(20, 40, b"L")}, None, _P, REJ, "pair-lossless"),
    ({"p-dark.webp": _webp(20, 40)[:29], "p-light.webp": _webp(20, 40)[:29]}, None, _P, REJ, "pair-truncated"),
    ({"p-dark.webp": _webp(20, 40).ljust(text.MEDIA_MAX, b"\x00")}, None, _P, FIG("x", PAIR("x")), "pair-at-cap"),
    ({"p-dark.webp": _webp(20, 40).ljust(text.MEDIA_MAX + 1, b"\x00")}, None, _P, REJ, "pair-too-big"),
    ({}, None, "![x](p-dark.webp)", REJ, "pair-single-file"),
    ({}, None, "![x](../shots/p-{dark,light}.webp)", REJ, "pair-path"),
    ({}, {"start": "left"}, _P, FIG("x", PAIR("x"), start=' data-start="left"'), "shot-start"),
    ({}, {"start": "right"}, _P, REJ, "shot-start-other"),
    ({}, {"mark": []}, _P, REJ, "shot-unknown-key"),
    ({}, [_BOX], _P + "\n\n1. أ", REJ, "shot-entry-list"),
    ({}, {"marks": None}, _P + "\n\n1. أ", REJ, "shot-marks-null"),
    ({}, {"marks": [""]}, _P + "\n\n1. أ", REJ, "shot-mark-text"),
    # المرقّمة: القائمةُ تحتها تُرسَم معها، وما بعدها كما هو.
    ({}, {"marks": [_BOX]}, _P + "\n\n1. **أ** ب\n\nج", MAP(["<b>أ</b> ب"], after="\n<p>ج</p>"), "map"),
    ({}, {"marks": [dict(_BOX, at=[1.5, 2])]}, _P + "\n1. أ", MAP(["أ"], at=("1.5%", "2%")), "map-at"),
    ({}, {"marks": [_BOX]}, _P, REJ, "map-no-list"),
    ({}, {"marks": [_BOX]}, _P + "\n\nج", REJ, "map-text-after"),
    ({}, {"marks": [_BOX]}, _P + "\n\n1. أ\n2. ب", REJ, "map-list-longer"),
    ({}, {"marks": [_BOX, _BOX]}, _P + "\n\n1. أ", REJ, "map-list-shorter"),
    ({}, {"marks": [_BOX]}, _P + "\n\n2. أ", REJ, "map-list-from-two"),
    ({}, {"marks": [_BOX]}, _P + "\n\n1. أ\n   تتمّة", REJ, "map-item-two-lines"),
    ({}, {"marks": [_BOX]}, _P + "\n\n1. [أ](../b/)", REJ, "map-item-link"),
    ({}, {"marks": [_BOX]}, _P + "\n\n1.", REJ, "map-item-empty"),
    ({}, {"marks": [{"box": [10, 20, 30]}]}, _P + "\n\n1. أ", REJ, "map-box-short"),
    ({}, {"marks": [{"box": [80, 20, 30, 40]}]}, _P + "\n\n1. أ", REJ, "map-box-past-side"),
    ({}, {"marks": [{"box": [10, 70, 30, 40]}]}, _P + "\n\n1. أ", REJ, "map-box-past-bottom"),
    ({}, {"marks": [dict(_BOX, at=[1, 101])]}, _P + "\n\n1. أ", REJ, "map-at-outside"),
    ({}, {"marks": [{}]}, _P + "\n\n1. أ", REJ, "map-no-box"),
]


def _shot_case(d, files, data, src, want, tag, fails):
    for name, raw in {**{"p-%s.webp" % t: _webp(20, 40) for t in ("dark", "light")}, **files}.items():
        p = os.path.join(d, name)
        if os.path.exists(p):
            os.remove(p)
        if raw is not None:
            with open(p, "wb") as f:
                f.write(raw)
    with open(text.SHOTS_DATA, "w", encoding="utf-8") as f:
        json.dump({} if data is None else {"p": data}, f)
    _check(src, want, tag, fails)


# الفيديو: قفلٌ وغلافٌ وترجمةٌ في مجلّدٍ مؤقّتٍ يُشار إليه بـ`VIDEO_LOCK`/`VIDEO_DIR` أثناءها.
# ‏(تعديلٌ على مدخل القفل السليم، تعديلٌ على الملفّات، المدخل، المتوقَّع، الوسم) — `None` يحذف.
_SHA = "ab" * 32
_ENTRY = {"file": "v-%s.mp4" % _SHA[:12], "sha256": _SHA, "size": 1000, "width": 10, "height": 20,
          "duration": 11.13, "audio": False}
_CREDIT = "الصوت: مولَّد"
_VTT = ("WEBVTT\n\nNOTE %s\n\n00:00.000 --> 00:01.000\nx\n" % _CREDIT).encode("utf-8")
_VID = ('<figure class="video"><div class="screen"><video controls preload="none" playsinline width="10" height="20" '
        'poster="../assets/video/v.png"><source src="../assets/video/v-abababababab.mp4" type="video/mp4">'
        '<track kind="captions" src="../assets/video/v.vtt" srclang="ar" label="العربيّة" default>'
        '<a href="../assets/video/v-abababababab.mp4">نزّل الفيديو (MP4)</a></video></div>'
        '<figcaption>%s <span class="dur">(<span class="sr-only">المدّة </span>'
        '<time datetime="PT%dS" dir="ltr">%d:%02d</time>%s)</span></figcaption></figure>'
        '<details class="transcript"><summary>نصُّ الفيديو</summary><ol class="lines" role="list">%s</ol>%s</details>')


def VID(alt, secs=11, audio=False, cues=("x",)):
    return _VID % (alt, secs, secs // 60, secs % 60, "" if audio else "، بلا صوت",
                   # جملُ الحالات ثانيةٌ لكلٍّ منها من الصفر، إلّا ما قال بدايتَه ونهايتَه وساعتَه.
                   "".join('<li data-a="%s" data-b="%s"><span class="at" dir="ltr">%s</span> <span>%s</span></li>'
                           % (c[1:] + (c[0],) if isinstance(c, tuple) else (k, k + 1, "0:%02d" % k, c)) for k, c in enumerate(cues)),
                   '<p class="credit">%s</p>' % _CREDIT if audio else "")


def _vtt(*blocks):
    return ("WEBVTT\n\n" + "\n\n".join(blocks) + "\n").encode("utf-8")


_CUE = "00:00.000 --> 00:01.000\nx"


VIDEO_CASES = [
    ({}, {}, "![بحث](v.mp4)", VID("بحث"), "vid-block"),
    ({}, {}, '![a "<b>"](v.mp4)', VID("a &quot;&lt;b&gt;&quot;"), "vid-alt-escaped"),
    ({"duration": 75.5}, {}, "![x](v.mp4)", VID("x", 76), "vid-duration-minutes"),
    ({"duration": 74.5}, {}, "![x](v.mp4)", VID("x", 75), "vid-duration-half-up"),
    ({"duration": 4}, {}, "![x](v.mp4)", VID("x", 4), "vid-duration-int"),
    ({"duration": 0.2}, {}, "![x](v.mp4)", VID("x", 1), "vid-duration-min-one"),
    ({"audio": True}, {}, "![x](v.mp4)", VID("x", audio=True), "vid-audio"),
    ({}, {}, "1. a\n   ![x](v.mp4)\n2. b", "<ol><li>a" + VID("x") + "</li><li>b</li></ol>", "vid-in-item"),
    ({}, {}, "![](v.mp4)", REJ, "vid-no-alt"),
    ({}, {}, "![x](w.mp4)", REJ, "vid-not-in-lock"),
    ({}, {}, "a ![x](v.mp4)", REJ, "vid-inline"),
    ({}, {}, "![x](V.mp4)", REJ, "vid-bad-name"),
    ({}, {}, "![x](v.webm)", REJ, "vid-webm"),
    ({}, {"v.png": None}, "![x](v.mp4)", REJ, "vid-no-poster"),
    ({}, {"v.png": "dims:20x10"}, "![x](v.mp4)", REJ, "vid-poster-dims"),
    ({}, {"v.png": "big"}, "![x](v.mp4)", REJ, "vid-poster-big"),
    ({}, {"v.png": "cap"}, "![x](v.mp4)", VID("x"), "vid-poster-at-cap"),
    ({}, {"v.vtt": None}, "![x](v.mp4)", REJ, "vid-no-vtt"),
    # رأسٌ معطوبٌ وتحته جملةٌ سليمة: لا يرفضه إلّا فحصُ الرأس (لا «بلا جملة»).
    ({}, {"v.vtt": b"WEBVTTX\n\n" + _CUE.encode("utf-8")}, "![x](v.mp4)", REJ, "vid-bad-vtt"),
    # ‏BOM تسمح به المواصفة ويكتبه Notepad، فلا يُرفض بأنّه «ليس WebVTT».
    ({}, {"v.vtt": b"\xef\xbb\xbfWEBVTT\n\n" + _CUE.encode("utf-8")}, "![x](v.mp4)", VID("x"), "vid-vtt-bom"),
    ({}, {"v.vtt": b"\xef\xbb\xbfWEBVTTX\n\n" + _CUE.encode("utf-8")}, "![x](v.mp4)", REJ, "vid-vtt-bom-bad"),
    # جملةٌ ملاصقةٌ للرأس: المشغّلُ قد يعرضها، ونصُّ الفيديو كان يُسقطها بصمت.
    # وبعدها جملةٌ سليمة: لا يرفضه إلّا هذا الفحص (لا «بلا جملة»).
    ({}, {"v.vtt": ("WEBVTT\n" + _CUE + "\n\n" + _CUE + "\n").encode("utf-8")}, "![x](v.mp4)", REJ, "vid-vtt-glued"),
    ({}, {"v.vtt": "WEBVTT ع\n\n".encode("utf-8") + _CUE.encode("utf-8")}, "![x](v.mp4)", VID("x"),
     "vid-vtt-header-text"),
    # ‏`.vtt` مسحوبٌ على ويندوز بـ`autocrlf` نهاياتُه CRLF: لا يوقف بناءَ من يعمل عليه، وجملُه تُقرأ.
    ({}, {"v.vtt": b"WEBVTT\r\n\r\n00:00.000 --> 00:01.000\r\nx\r\n"}, "![x](v.mp4)", VID("x"), "vid-vtt-crlf"),
    ({}, {"v.vtt": b"WEBVTT\tx\n\n" + _CUE.encode("utf-8")}, "![x](v.mp4)", VID("x"), "vid-vtt-tab"),
    # نصُّ الفيديو [MEDIA-02]: جملُ الترجمة بترتيبها، سطرُ الجملة الواحدة يُضمّ، ووسومُ WebVTT تُنزع،
    # والكياناتُ تُفكّ ثمّ تُهرَّب مرّةً واحدة. ومعرّفُ الجملة (سطرٌ قبل التوقيت) ليس منها.
    ({}, {"v.vtt": _vtt("1\n00:00.000 --> 00:01.000\nأ\nب", "00:01.000 --> 00:02.000\n<v م>ج &lt; د</v>")},
     "![x](v.mp4)", VID("x", cues=("أ ب", "ج &lt; د")), "vid-transcript-cues"),
    ({}, {"v.vtt": _vtt("NOTE فقط")}, "![x](v.mp4)", REJ, "vid-vtt-no-cue"),
    ({}, {"v.vtt": _vtt("STYLE\n::cue { color: red }", _CUE)}, "![x](v.mp4)", VID("x"), "vid-vtt-style"),
    # سطرُ مسافاتٍ بين فاصلَين يصير كتلةً فارغة: تُتخطّى، لا تُسقط البناء.
    ({}, {"v.vtt": b"WEBVTT\n\n \n\n" + _CUE.encode("utf-8")}, "![x](v.mp4)", VID("x"), "vid-vtt-blank-block"),
    # الصوتُ منسوب: فيديو فيه صوتٌ وترجمتُه بلا `NOTE الصوت:` واحدةٍ لا يُبنى.
    ({"audio": True}, {"v.vtt": _vtt(_CUE)}, "![x](v.mp4)", REJ, "vid-audio-no-credit"),
    ({"audio": True}, {"v.vtt": _vtt("NOTE " + _CREDIT, "NOTE الصوت: آخر", _CUE)}, "![x](v.mp4)", REJ,
     "vid-audio-two-credits"),
    ({"audio": True}, {"v.vtt": _vtt("NOTE\n" + _CREDIT, _CUE)}, "![x](v.mp4)", VID("x", audio=True),
     "vid-audio-credit-next-line"),
    ({"audio": True}, {"v.vtt": _vtt("NOTE مراجعة", "NOTE " + _CREDIT, _CUE)}, "![x](v.mp4)",
     VID("x", audio=True), "vid-audio-other-note"),
    ({"audio": True}, {"v.vtt": _vtt("NOTE الصوت: <b>", _CUE)}, "![x](v.mp4)",
     VID("x", audio=True).replace(_CREDIT, "الصوت: &lt;b&gt;"), "vid-audio-credit-escaped"),
    # النسبةُ «الصوت:» في أوّل الملاحظة لا في وسطها؛ وفاصلُ `NOTE` مسافةٌ أو جدولة.
    ({"audio": True}, {"v.vtt": _vtt("NOTE مراجعة: الصوت: مولَّد", _CUE)}, "![x](v.mp4)", REJ,
     "vid-audio-credit-mid-note"),
    ({"audio": True}, {"v.vtt": _vtt("NOTE\t" + _CREDIT, _CUE)}, "![x](v.mp4)", VID("x", audio=True),
     "vid-audio-credit-tab"),
    # روابطُ النسبة (رخصةُ CC BY): ‏`[نص](https://…)` رابط، وغيرُ https نصٌّ كما كُتب.
    ({"audio": True}, {"v.vtt": _vtt("NOTE الصوت: [م](https://a.b/c) و[ر](http://x.y) و[ج](javascript:x)", _CUE)},
     "![x](v.mp4)", VID("x", audio=True).replace(
         _CREDIT, 'الصوت: <a href="https://a.b/c">م</a> و[ر](http://x.y) و[ج](javascript:x)'),
     "vid-audio-credit-links"),
    ({"audio": True}, {"v.vtt": _vtt('NOTE الصوت: [م](https://a.b/"x)', _CUE)}, "![x](v.mp4)",
     VID("x", audio=True).replace(_CREDIT, 'الصوت: [م](https://a.b/"x)'), "vid-audio-credit-link-quote"),
    # جملةٌ بتوقيتٍ بلا نصّ لا تصير سطرًا فارغًا، والجدولةُ في الجملة تُضمّ مسافة.
    ({}, {"v.vtt": _vtt("00:00.000 --> 00:01.000", "00:01.000 --> 00:02.000\nأ\tب")}, "![x](v.mp4)",
     VID("x", cues=(("أ ب", 1, 2, "0:01"),)), "vid-vtt-empty-cue"),
    # وقتُ الجملة [DSN-08]: بالثواني وأجزائها للسكربت، وبالدقائق للقارئ، بساعةٍ وبلا ساعة، ومعه ما يلي النهايةَ من موضعٍ على الشاشة.
    ({}, {"v.vtt": _vtt("01:15.607 --> 01:16.500 line:0\nأ", "01:00:00.000 --> 01:00:01.050\nب")}, "![x](v.mp4)",
     VID("x", cues=(("أ", "75.607", "76.5", "1:15"), ("ب", "3600", "3601.05", "60:00"))), "vid-cue-times"),
    ({}, {"v.vtt": _vtt("0:01 --> 0:02\nx")}, "![x](v.mp4)", REJ, "vid-cue-bad-time"),
    ({}, {"v.vtt": _vtt("00:02.000 --> 00:02.000\nx")}, "![x](v.mp4)", REJ, "vid-cue-no-length"),
    # فاصلُ الكتل سطرٌ فيه مسافة، ونهاياتُ أسطرٍ بـ`\r` وحدها (‏ماك قديم): كلاهما في المواصفة.
    ({}, {"v.vtt": b"WEBVTT\n \n" + _CUE.encode("utf-8")}, "![x](v.mp4)", VID("x"), "vid-vtt-space-separator"),
    ({}, {"v.vtt": b"WEBVTT\r\r00:00.000 --> 00:01.000\rx\r"}, "![x](v.mp4)", VID("x"), "vid-vtt-lone-cr"),
    ({"file": "v-000000000000.mp4"}, {}, "![x](v.mp4)", REJ, "lock-file-not-hash"),
    ({"file": "w-%s.mp4" % _SHA[:12]}, {}, "![x](v.mp4)", REJ, "lock-file-other-stem"),
    ({"sha256": "AB" * 32, "file": "v-ABABABABABAB.mp4"}, {}, "![x](v.mp4)", REJ, "lock-sha-upper"),
    ({"sha256": None}, {}, "![x](v.mp4)", REJ, "lock-no-sha"),
    # بصمةٌ مقطوعةٌ يُشتقّ منها اسمُ ملفٍّ سليمُ الشكل، فلا يرفضها إلّا طولُها.
    ({"sha256": "ab" * 6}, {}, "![x](v.mp4)", REJ, "lock-sha-short"),
    ({"sha256": "ab" * 32 + "a"}, {}, "![x](v.mp4)", REJ, "lock-sha-long"),
    ({"size": 20 * 1024 * 1024}, {}, "![x](v.mp4)", VID("x"), "lock-size-at-cap"),
    ({"size": 20 * 1024 * 1024 + 1}, {}, "![x](v.mp4)", REJ, "lock-size-over-cap"),
    ({"size": True}, {}, "![x](v.mp4)", REJ, "lock-size-bool"),
    ({"width": 10.0}, {}, "![x](v.mp4)", REJ, "lock-width-float"),
    # ‏‎20.0‎ تساوي ارتفاعَ الغلاف، فلا يرفضها إلّا فحصُ القفل (والصفرُ يرفضه الغلافُ أيضًا).
    ({"height": 20.0}, {}, "![x](v.mp4)", REJ, "lock-height-float"),
    ({"height": 0}, {}, "![x](v.mp4)", REJ, "lock-height-zero"),
    ({"duration": 0}, {}, "![x](v.mp4)", REJ, "lock-duration-zero"),
    ({"duration": "11"}, {}, "![x](v.mp4)", REJ, "lock-duration-str"),
    ({"duration": True}, {}, "![x](v.mp4)", REJ, "lock-duration-bool"),
    ({"duration": float("inf")}, {}, "![x](v.mp4)", REJ, "lock-duration-inf"),
    ({"duration": 3600}, {}, "![x](v.mp4)", VID("x", 3600), "lock-duration-at-cap"),
    ({"duration": 3600.5}, {}, "![x](v.mp4)", REJ, "lock-duration-over-cap"),
    ({"audio": None}, {}, "![x](v.mp4)", REJ, "lock-no-audio"),
    ({"audio": 0}, {}, "![x](v.mp4)", REJ, "lock-audio-int"),
]

# القفلُ كلُّه: (الكائن، يُقبَل؟، الوسم). اسمُ المدخل منه يُشتقّ اسمُ الملفّ الذي يُكتب في المخبأ والمخرَج.
_GOOD = {"tag": "docs-media", "videos": {"v": _ENTRY}}
LOCK_CASES = [
    (_GOOD, True, "lock-ok"),
    ({"tag": "docs-media", "videos": {"../v": dict(_ENTRY, file="../v-%s.mp4" % _SHA[:12])}}, False, "lock-stem-path"),
    ({"tag": "docs-media", "videos": {"V": dict(_ENTRY, file="V-%s.mp4" % _SHA[:12])}}, False, "lock-stem-upper"),
    ({"tag": "docs-media", "videos": {"v": "x"}}, False, "lock-entry-not-object"),
    ({"tag": "docs-media", "videos": [_ENTRY]}, False, "lock-videos-list"),
    ([_GOOD], False, "lock-root-list"),
    ({"videos": {"v": _ENTRY}}, False, "lock-no-tag"),
    ({"tag": "../evil", "videos": {"v": _ENTRY}}, False, "lock-tag-path"),
    ({"tag": "docs/media", "videos": {"v": _ENTRY}}, False, "lock-tag-slash"),
    ({"tag": "docs-media", "videos": {"v": dict(_ENTRY, width=7680)}}, True, "lock-side-at-cap"),
    ({"tag": "docs-media", "videos": {"v": dict(_ENTRY, width=7681)}}, False, "lock-side-over-cap"),
    ({"tag": "docs-media", "videos": {}}, True, "lock-empty"),
]


def _png(w, h):
    return b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\x0dIHDR" + w.to_bytes(4, "big") + h.to_bytes(4, "big")


def _write_lock(d, obj):
    with open(os.path.join(d, "media.lock.json"), "w", encoding="utf-8") as f:
        json.dump(obj, f)   # ‏`inf` يُكتب `Infinity`، وهكذا يقرؤه `json.load` من قفلٍ كُتب يدويًّا


def _video_case(d, entry_mod, file_mod, src, want, tag, fails):
    entry = dict(_ENTRY)
    for k, v in entry_mod.items():
        if v is None:
            entry.pop(k, None)
        else:
            entry[k] = v
    _write_lock(d, {"tag": "docs-media", "videos": {"v": entry}})
    files = {"v.png": "dims:10x20", "v.vtt": _VTT}
    files.update(file_mod)
    for name in ("v.png", "v.vtt"):
        p = os.path.join(d, name)
        if os.path.exists(p):
            os.remove(p)
        data = files[name]
        if data is None:
            continue
        if data in ("big", "cap"):
            data = _png(10, 20).ljust(text.MEDIA_MAX + (data == "big"), b"\x00")
        elif isinstance(data, str):
            w, h = data[5:].split("x")
            data = _png(int(w), int(h))
        with open(p, "wb") as f:
            f.write(data)
    _check(src, want, tag, fails)


def _lock_case(d, obj, ok, tag, fails):
    _write_lock(d, obj)
    try:
        text.read_video_lock()
        got = True
    except SystemExit:
        got = False
    except Exception as e:  # noqa: BLE001   انهيارٌ بدلَ رسالةِ القفل عطبٌ كذلك
        got = "انهار: %r" % e
    if got is not ok:
        fails.append("[MD-01/%s] read_video_lock(%r): %s، والمتوقَّع %s" % (
            tag, obj, got if isinstance(got, str) else ("قُبل" if got else "رُفض"), "القبول" if ok else "الرفض"))


def _run(src, tag):
    try:
        return render_md(src, "t", base=None if tag == "img-no-base" else DOCS_BASE)[0]
    except SystemExit:
        return REJ
    except Exception as e:  # noqa: BLE001   انهيارٌ بدلَ رسالةٍ عطب، ويُرى في سطر الحالة بوسمها
        return "انهار: %r" % e


def _check(src, want, tag, fails):
    got = _run(src, tag)
    if got != want:
        fails.append("[MD-01/%s] render_md(%r): %s، والمتوقَّع %s" % (
            tag, src, "رُفض" if got is REJ else repr(got), "الرفض" if want is REJ else repr(want)))


def main():
    print("╔══ [MD-01] جدولُ حالات render_md ══╗")
    fails = []
    for src, want, tag in CASES:
        _check(src, want, tag, fails)
    real = text.MEDIA_DIR
    with tempfile.TemporaryDirectory() as d:
        text.MEDIA_DIR = d
        try:
            for name, data, want, tag in FIXTURES:
                with open(os.path.join(d, name), "wb") as f:
                    f.write(data)
                _check("![x](%s)" % name, want, tag, fails)
        finally:
            text.MEDIA_DIR = real
    real = text.SHOTS_DIR, text.SHOTS_DATA
    with tempfile.TemporaryDirectory() as d:
        text.SHOTS_DIR, text.SHOTS_DATA = d, os.path.join(d, "shots.json")
        try:
            for case in SHOT_CASES:
                _shot_case(d, *case, fails)
        finally:
            text.SHOTS_DIR, text.SHOTS_DATA = real
    # ولا شرحَ ثانيًا تحت الفيديو: وصفُه ظاهر. والفيديو من القفل الحقيقيّ، فلا يرفضه غيابُه.
    _check('![x](docs-search.mp4 "شرح")', REJ, "vid-caption", fails)
    real = text.VIDEO_DIR, text.VIDEO_LOCK
    with tempfile.TemporaryDirectory() as d:
        text.VIDEO_DIR, text.VIDEO_LOCK = d, os.path.join(d, "media.lock.json")
        try:
            for entry_mod, file_mod, src, want, tag in VIDEO_CASES:
                _video_case(d, entry_mod, file_mod, src, want, tag, fails)
            for obj, ok, tag in LOCK_CASES:
                _lock_case(d, obj, ok, tag, fails)
            # وبلا ملفّ قفلٍ أصلًا: لا فيديو، فاسمُ فيديو يُرفَض لا ينهار البناء.
            os.remove(text.VIDEO_LOCK)
            _check("![x](v.mp4)", REJ, "vid-no-lock", fails)
        finally:
            text.VIDEO_DIR, text.VIDEO_LOCK = real
    # نصُّ فهرس البحث من صفحةٍ فيها فيديو: الوصفُ ونصُّ الفيديو، لا «نزّل الفيديو» ولا المدّة ولا أوقاتُ الجمل
    # ولا عنوانُ النصّ ولا نسبةُ الصوت.
    got = text.strip_tags("<p>a</p>" + VID("وصف", audio=True) + "<p>b</p>")
    if got != "a وصف x b":
        fails.append("[MD-01/strip-video] strip_tags على فيديو: %r، والمتوقَّع 'a وصف x b'" % got)
    # رسالةُ الصورة داخل نصٍّ تسمّي الملفَّ وتقتبس النصَّ كما كُتب (لا علاماتِ الكود المخبوءة).
    try:
        render_md("`a` ![ b", "page.md", base=DOCS_BASE)
        msg = None
    except SystemExit as e:
        msg = str(e)
    if not (msg and msg.startswith("page.md: ") and msg.endswith("`a` ![ b") and "\x00" not in msg):
        fails.append("[MD-01/img-inline-msg] رسالةُ الرفض لا تسمّي الملفَّ أو لا تقتبس النصَّ كما كُتب: %r" % msg)
    # فهرسُ البحث: من اعتاد «الامتدادات» يجد صفحةَ الإضافات، وصفحةٌ لا تذكرها لا تأخذ البديل [BR-15].
    got = text.glossary_aliases("تروسُ الإضافة يفتح").split(), text.glossary_aliases("نصٌّ آخر")
    if "الامتدادات" not in got[0] or got[1]:
        fails.append("[MD-01/search-alias] بدائلُ البحث: %r" % (got,))
    # والعنوانُ جمعٌ: صفحةُ «الإضافات» تأخذ بديلَ «الإضافة»، وإلّا سبقتها صفحةٌ تذكرها في نصّها.
    got = text.glossary_aliases("الإضافات").split()
    if "الامتدادات" not in got:
        fails.append("[MD-01/search-alias-plural] بدائلُ العنوان الجمع: %r" % (got,))
    total = len(CASES) + len(FIXTURES) + len(SHOT_CASES) + len(VIDEO_CASES) + len(LOCK_CASES) + 6
    if fails:
        print("❌ %d حالةً خاطئة من %d:" % (len(fails), total))
        for f in fails:
            print("   · %s" % f)
        return 1
    print("╚══ ✅ %d حالةً كما يُتوقَّع ══╝" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
