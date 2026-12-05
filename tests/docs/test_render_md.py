#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""جدولُ حالاتٍ لـ`render_md` في `site/sitegen/text.py` [MD-01] — ما يُرسَم بالبايت، وما يُرفَض.

    python tests/docs/test_render_md.py

لماذا جدولٌ لا الحارسُ وحده: ‏[MD-01] في `check_site.py` يقيس مخرَجَ **المحتوى الحاليّ**، وكثيرٌ من
فروع القوائم لا يمرّنه محتوى اليوم (بندٌ يبدأ برقمٍ غير ١، عنوانٌ مكرَّر). وما يمرّنه يُعطَب فيُسقط
المخرَجُ كتلةً أو سطرًا والحارسُ أخضر (قِيس: كتلُ الكود داخل الخطوات تختفي من خمس صفحات، وسطرُ
التكملة يختفي، وكلمتان تلتصقان، والقائمةُ المتداخلة تُسطَّح — كلُّها خضراء). هنا يُقاس كلُّ فرعٍ بحالته.
"""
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
FIG = ('<figure><img src="../assets/media/steps-with-code.png" alt="%s" width="737" height="447" '
       'loading="lazy" decoding="async"></figure>')

# (المدخل، المتوقَّع بالبايت أو REJ، الوسم) — الوسمُ في سطر الفشل لتُقرأ المُصاباتُ عليه.
CASES = [
    # ── تعليقُ HTML ──
    ("a\n\n<!-- مولَّد: x -->\n\nb", "<p>a</p>\n<p>b</p>", "comment-dropped"),
    ("<!-- x\n-->", REJ, "comment-multiline"),
    # ── ما أُزيح تحت البند ──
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
    ("![خطوات](steps-with-code.png)", FIG % "خطوات", "img-block"),
    ('![a "<b>" &](steps-with-code.png)', FIG % "a &quot;&lt;b&gt;&quot; &amp;", "img-alt-escaped"),
    ("a\n![x](steps-with-code.png)", "<p>a</p>\n" + FIG % "x", "img-ends-para"),
    ("1. a\n   ![x](steps-with-code.png)\n2. b", "<ol><li>a" + FIG % "x" + "</li><li>b</li></ol>", "img-in-item"),
    ("`![x](y.png)`", "<p><code>![x](y.png)</code></p>", "img-in-code"),
    ("![](steps-with-code.png)", REJ, "img-no-alt"),
    ("![ ](steps-with-code.png)", REJ, "img-blank-alt"),
    ("a ![x](steps-with-code.png) b", REJ, "img-inline"),
    ("| ![x](steps-with-code.png) |", REJ, "img-in-table"),
    ("## ![x](steps-with-code.png)", REJ, "img-in-heading"),
    ("> ![x](steps-with-code.png)", REJ, "img-in-quote"),
    ("- ![x](steps-with-code.png)", REJ, "img-item-text"),
    ("![x](steps-with-code.png) b", REJ, "img-trailing-text"),
    ('![x](steps-with-code.png "t")', REJ, "img-title"),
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
     '<figure><img src="../assets/media/edge.png" alt="x" width="10" height="20" loading="lazy" decoding="async"></figure>',
     "img-at-cap"),
]


def _run(src, tag):
    try:
        return render_md(src, "t", base=None if tag == "img-no-base" else DOCS_BASE)[0]
    except SystemExit:
        return REJ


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
    # رسالةُ الصورة داخل نصٍّ تسمّي الملفَّ وتقتبس النصَّ كما كُتب (لا علاماتِ الكود المخبوءة).
    try:
        render_md("`a` ![ b", "page.md", base=DOCS_BASE)
        msg = None
    except SystemExit as e:
        msg = str(e)
    if not (msg and msg.startswith("page.md: ") and msg.endswith("`a` ![ b") and "\x00" not in msg):
        fails.append("[MD-01/img-inline-msg] رسالةُ الرفض لا تسمّي الملفَّ أو لا تقتبس النصَّ كما كُتب: %r" % msg)
    total = len(CASES) + len(FIXTURES) + 1
    if fails:
        print("❌ %d حالةً خاطئة من %d:" % (len(fails), total))
        for f in fails:
            print("   · %s" % f)
        return 1
    print("╚══ ✅ %d حالةً كما يُتوقَّع ══╝" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
