# -*- coding: utf-8 -*-
"""صفحةُ سياسة توقيع الشيفرة (‏`/code-signing-policy/`) من وثيقة المستودع نفسِها [SIGN-05].

شرطُ SignPath Foundation: سياسةُ توقيعٍ يصل إليها القارئ من الصفحة الرئيسيّة للمشروع برابطٍ
بعبارة «Code signing policy». والوثيقةُ مكتوبةٌ في `docs/` ويقرؤها من يتصفّح المستودع؛ فالصفحةُ
تُولَّد منها لا تُنسخ: نسختان تختلفان بعد أوّل تعديل، والمراجِعُ يقرأ إحداهما.

وروابطُ الوثيقة النسبيّة (‏`../patches/`) تعمل على GitHub وحده، فتُحوَّل إلى روابط المستودع.
ورابطٌ نسبيٌّ لا يبدأ بـ`../` أو يصعد بعده (‏`../../`)، أو رابطٌ مرجعيٌّ (‏`[x]: …`) نسبيّ، أو صورةٌ نسبيّة،
يُسقط البناء: لا نعرف أين يقع، فلا نخمّن. وما في الكود يُعرض كما هو، فلا يُمسّ.
"""
import html
import os
import re

from .data import REPO, SITE, SITE_DIR, render_urls
from .templates import nav_html, page_shell, toc_html, toc_phone_html
from .text import render_md

SLUG = "code-signing-policy"
TITLE = "سياسة توقيع الشيفرة"
# العبارةُ بنصّها كما يطلبها البرنامج: يبحث عنها مراجعُه في الصفحة الرئيسيّة.
EN_TITLE = "Code signing policy"
DOC_REL = "docs/سياسة-توقيع-الشيفرة.md"
DOC = os.path.join(os.path.dirname(SITE_DIR), *DOC_REL.split("/"))

# سطرُ النسبة بنصّه الذي يطلبه البرنامج. **لا يُنشر قبل القبول**: الإصداراتُ اليوم غيرُ
# موقَّعة، فالسطرُ قبل ذلك ادّعاءٌ كاذب. يظهر حين يُقلب `signing.attribution` في `site.json`.
ATTRIBUTION_TEXT = "Free code signing provided by SignPath.io, certificate by SignPath Foundation"
ATTRIBUTION_HTML = ('Free code signing provided by <a href="https://signpath.io/">SignPath.io</a>, '
                    'certificate by <a href="https://signpath.org/">SignPath Foundation</a>')

# رابطٌ سطريّ بصيغتيه (‏`](x)` و`](<x>)`)، وعنوانُه الاختياريّ بأيّ علامة تنصيص يبقى كما هو.
_LINK = re.compile(r'\]\(\s*<?([^)\s<>]+)>?(\s+(?:"[^"]*"|\'[^\']*\'))?\s*\)')
# تعريفُ رابطٍ مرجعيّ (‏`[x]: …`)، لا تعريفُ حاشية (‏`[^1]: …`).
_REF = re.compile(r"^\s*\[(?!\^)[^\]]+\]:\s*<?(\S+?)>?(?:\s|$)", re.M)
_IMAGE = re.compile(r"!\[[^\]]*\]\(\s*<?([^)\s<>]+)")
# ما يُعرض حرفيًّا في Markdown: كتلٌ مسوَّرة، ثمّ كودٌ سطريّ.
_CODE = re.compile(r"(```.*?```|`[^`\n]*`)", re.S)


def attribution_on():
    return bool(SITE.get("signing", {}).get("attribution"))


def _relative(url):
    return not re.match(r"(https?:|mailto:|#)", url)


def _stop(what, url):
    raise SystemExit("%s: %s (%s) — لا نعرف موضعَه في المستودع [SIGN-05]" % (DOC_REL, what, url))


def _prose_links(prose):
    for url in _REF.findall(prose):
        if _relative(url):
            _stop("رابطٌ مرجعيٌّ نسبيّ، اكتبه سطريًّا بـ../", url)
    for url in _IMAGE.findall(prose):
        if _relative(url):
            _stop("صورةٌ نسبيّة: رابطُ المستودع صفحةٌ لا صورة", url)

    def fix(m):
        url, title = m.group(1), m.group(2) or ""
        if not _relative(url):
            return m.group(0)
        if not url.startswith("../") or ".." in url[3:].split("/"):
            _stop("رابطٌ نسبيٌّ لا يبدأ بـ../ أو يصعد بعده", url)
        rel = url[3:]
        return "](%s/%s/main/%s%s)" % (REPO, "tree" if rel.endswith("/") else "blob", rel.rstrip("/"), title)
    return _LINK.sub(fix, prose)


def repo_links(md):
    """‏`](../x)` في النثر ⇐ رابطُ المستودع: ‏`tree` لمجلّدٍ (ينتهي بـ`/`) و`blob` لملفّ. والكودُ لا يُمسّ."""
    parts = _CODE.split(md)
    for i in range(0, len(parts), 2):
        parts[i] = _prose_links(parts[i])
    return "".join(parts)


# قسمُ الملخّص الإنجليزيّ في الوثيقة: أوّلُ أقسامها، ويقرؤه مراجعُ SignPath بلغته. والصفحةُ عربيّةُ
# الاتّجاه، فيُلفّ القسمُ بعنوانه في كتلةٍ لاتينيّةِ الاتّجاه: بلا ذلك تنقلب نقاطُ جمله وأقواسُها
# ويلتصق بالطرف الأيمن. ويبقى في الوثيقة قسمًا عاديًّا فيقرؤه من يتصفّح المستودع كما هو.
EN_HEADING = "In English"
EN_ID = "In-English"


def wrap_english(body_html):
    """‏`<h2 id="In-English">` وما بعده حتّى العنوانِ التالي ⇐ `<section lang="en" dir="ltr">`.
    وغيابُه، أو أن يسبقه قسمٌ آخر، يُسقط البناء: الملخّصُ لمن يفتح الصفحةَ فيقرأ أوّلَها."""
    start = body_html.find('<h2 id="%s">' % EN_ID)
    if start < 0:
        raise SystemExit("%s: لا قسمَ «## %s» [SIGN-10]" % (DOC_REL, EN_HEADING))
    if "<h2" in body_html[:start]:
        raise SystemExit("%s: قسمُ «## %s» ليس أوّلَ الأقسام [SIGN-10]" % (DOC_REL, EN_HEADING))
    end = body_html.find("<h2", start + 1)
    if end < 0:
        raise SystemExit("%s: لا قسمَ بعد «## %s» [SIGN-10]" % (DOC_REL, EN_HEADING))
    return (body_html[:start] + '<section class="sign-en" lang="en" dir="ltr">'
            + body_html[start:end] + "</section>" + body_html[end:])


def build_signing_policy():
    with open(DOC, encoding="utf-8") as f:
        src = f.read()
    # عنوانُ الوثيقة سطرُها الأوّل، والصفحةُ تكتب عنوانَها بنفسها.
    if not src.startswith("# "):
        raise SystemExit("%s: لا يبدأ بعنوان «# …» [SIGN-05]" % DOC_REL)
    # ما بعد آخر فاصلٍ (‏`---`) ملاحظةٌ لمن يحرّر الوثيقة في المستودع («تُنشر على الموقع، عدّلها هنا»)،
    # لا لزائر الموقع؛ و`render_md` لا يعرف الفاصلَ فيكتبه «---» نصًّا. فيُقطع الذيلُ كلُّه.
    body = src.split("\n", 1)[1]
    if "\n---\n" not in body:
        raise SystemExit("%s: لا فاصلَ «---» قبل ملاحظة المحرِّر في آخرها [SIGN-05]" % DOC_REL)
    body = body.rsplit("\n---\n", 1)[0]
    body_md = repo_links(render_urls(body))
    base = ".."
    body_html, headings = render_md(body_md, DOC_REL, base=base)
    body_html = wrap_english(body_html)
    attribution = ('<p class="sign-attribution" lang="en" dir="ltr">%s</p>' % ATTRIBUTION_HTML
                   if attribution_on() else "")
    article = (
        '<main class="content">'
        '<h1>%s</h1>' % html.escape(TITLE)
        # الفقرةُ عربيّةُ الاتّجاه والعبارةُ داخلها معزولة: فقرةٌ لاتينيّةُ الاتّجاه تلتصق بالطرف الأيسر.
        + '<p class="sub"><span lang="en" dir="ltr">%s</span></p>' % html.escape(EN_TITLE)
        + attribution
        + toc_phone_html(headings)
        + body_html
        + '</main>'
    )
    layout = ('<div class="layout"><nav class="site-nav" id="site-nav" aria-label="التنقّل">%s</nav>%s%s</div>'
              % (nav_html(None, base), article, toc_html(headings)))
    return page_shell(
        TITLE, layout, base,
        "سياسةُ توقيع الشيفرة في محراب (Code signing policy): ما سنوقّعه حين يبدأ التوقيع، ومن يوقّع، "
        "وكيف تتحقّق بنفسك.",
        canon_path=SLUG + "/", with_nav=True)
