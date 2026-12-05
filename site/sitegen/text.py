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


def _chord_html(chord):
    """يبني حاويةَ اختصارٍ معزولةً اتّجاهيًّا.

    المفاتيحُ لا تُترجَم: `Ctrl` يبقى `Ctrl` لا «تحكّم» — فالمكتوبُ على لوحة
    المستخدم لاتينيّ، وترجمتُه تفصل التوثيقَ عن الجهاز.
    """
    parts = [p.strip() for p in chord.split("+") if p.strip()]
    out = []
    for i, p in enumerate(parts):
        if i:
            out.append('<span class="plus">+</span>')
        out.append('<kbd class="chord" dir="ltr">%s</kbd>' % html.escape(p))
    return '<span class="keys">%s</span>' % "".join(out)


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
# والأبعادُ من الملفّ نفسِه في `width`/`height` فلا تقفز الصفحةُ حين تصل الصورة. وPNG وحدَه الآن.
MEDIA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "media")
MEDIA_MAX = 400 * 1024   # حدُّ الصورة الواحدة بالبايت: لقطةُ شاشةٍ مضغوطةٌ دونه بكثير
_IMG = re.compile(r"^!\[([^\]]*)\]\(([^)\s]*)\)$")
_IMG_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*\.png$")


def png_size(path):
    """(العرض، الارتفاع) من ترويسة IHDR، أو None إن لم يكن الملفُّ PNG."""
    with open(path, "rb") as f:
        head = f.read(24)
    if len(head) < 24 or head[:8] != b"\x89PNG\r\n\x1a\n" or head[12:16] != b"IHDR":
        return None
    return int.from_bytes(head[16:20], "big"), int.from_bytes(head[20:24], "big")


def _figure(line, path_hint, base):
    m = _IMG.match(line)
    if not m:
        raise SystemExit("%s: الصورةُ سطرٌ كاملٌ بصيغة `![وصف](اسم.png)` لا غير: %s" % (path_hint, line))
    alt, name = m.group(1).strip(), m.group(2)
    if not alt:
        raise SystemExit("%s: صورةٌ بلا وصف — اكتب ما فيها بين القوسين المربّعين: %s" % (path_hint, line))
    if not _IMG_NAME.match(name):
        raise SystemExit("%s: اسمُ الصورة ملفُّ PNG في `site/assets/media/` بحروفٍ لاتينيّةٍ صغيرةٍ وأرقامٍ "
                         "وشرطات، بلا مجلّد: %s" % (path_hint, name))
    if base is None:
        raise SystemExit("%s: صورةٌ في نصٍّ لا يعرف موضعَ صفحته: %s" % (path_hint, line))
    path = os.path.join(MEDIA_DIR, name)
    if not os.path.isfile(path):
        raise SystemExit("%s: الصورةُ غيرُ موجودة: site/assets/media/%s" % (path_hint, name))
    if os.path.getsize(path) > MEDIA_MAX:
        raise SystemExit("%s: الصورةُ %s أكبرُ من %d كيلوبايت — اضغطها أو قُصّها"
                         % (path_hint, name, MEDIA_MAX // 1024))
    size = png_size(path)
    if not size:
        raise SystemExit("%s: ليست PNG: site/assets/media/%s" % (path_hint, name))
    return ('<figure><img src="%s/assets/media/%s" alt="%s" width="%d" height="%d" '
            'loading="lazy" decoding="async"></figure>' % (base, name, html.escape(alt), size[0], size[1]))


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
            out.append("<pre><code%s>%s</code></pre>" % (cls, html.escape("\n".join(body))))
            continue

        # عنوان
        m = re.match(r"^(#{2,3})\s+(.+)$", stripped)
        if m:
            lvl, txt = len(m.group(1)), m.group(2).strip()
            hid = heading_id(txt)
            headings.append((lvl, hid, txt))
            out.append('<h%d id="%s">%s</h%d>' % (lvl, hid, inline(txt), lvl))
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
            t = ['<div class="table-wrap"><table>']
            if head:
                t.append("<thead><tr>%s</tr></thead>"
                         % "".join("<th>%s</th>" % inline(c) for c in head))
            t.append("<tbody>")
            for r in body:
                t.append("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in r))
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
            out.append("<%s%s>%s</%s>" % (tag, attr, "".join(
                "<li>%s%s</li>" % (txt, "\n".join(extra)) for txt, extra in items), tag))
            continue

        # صورة: سطرٌ كاملٌ يبدأ بـ`![`
        if stripped.startswith("!["):
            out.append(_figure(stripped, path_hint, base))
            i += 1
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
def strip_tags(s):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


_GLOSSARY_CACHE = None


def glossary_aliases(text):
    """بدائلُ المسرد الممنوعةُ لكلّ مصطلحٍ معتمَدٍ ورد في النصّ — لفهرس البحث وحدَه.

    والكلمةُ المفردةُ المنتهيةُ بتاءٍ مربوطة تُلحَق بجمعها السالم (‏«الإضافة» ⇐
    «الإضافات»): ما على الشاشة جمعٌ في الغالب (عنوانُ الشريط الجانبيّ)، والبحثُ
    مطابقةُ نصٍّ لا صرف. ولا يُجمَع المركَّب ولا ما لا ينتهي بالتاء."""
    global _GLOSSARY_CACHE
    if _GLOSSARY_CACHE is None:
        gpath = os.path.join(DATA, "glossary.json")
        terms = []
        if os.path.isfile(gpath):
            with open(gpath, encoding="utf-8") as f:
                terms = json.load(f).get("terms", [])
        _GLOSSARY_CACHE = [(t["ar"], t.get("forbidden", [])) for t in terms if t.get("forbidden")]
    out = []
    for ar, forbidden in _GLOSSARY_CACHE:
        if ar not in text:
            continue
        for w in forbidden:
            if w not in out:
                out.append(w)
            if " " not in w and w.endswith("ة"):
                plural = w[:-1] + "ات"
                if plural not in out:
                    out.append(plural)
    return " ".join(out)
