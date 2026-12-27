# -*- coding: utf-8 -*-
"""صفحةُ سياسة توقيع الشيفرة وروابطُها، وسطرُ النسبة، وقسمُ إزالة التثبيت [SIGN-05].

قسمٌ أُضيف بعد أقسام `main()` القديمة (‏`s52`)، بترتيبه في `check_site.py` (‏`SECTIONS`)."""
import html
import json
import re
import urllib.parse

from .core import *  # noqa: F401,F403

# الوسومُ التي تحرسها أقسامُ هذه الوحدة، بما يمسكه كلٌّ منها — منها يُولَّد جدولُها في
# `site/dev/checks.md` (‏`python tests/docs/check_site.py --list`)، ويحرس التطابقَ [GRD-03].
TAGS = {
    "SIGN-10": "ملخّصًا إنجليزيًّا غائبًا من رأس صفحة السياسة، أو خارجَ كتلةٍ `lang=\"en\" dir=\"ltr\"`، أو يسبقه قسمٌ عربيّ؛ أو اسمَ مثبِّتٍ في جدول «ما نوقعه» لا يذكره الملخّص، أو مثبِّتًا في الملخّص ليس في الجدول؛ أو رابطَ أدوارٍ في «أمن الوصول» غائبًا عنه، أو رابطَ صفحة الخصوصيّة غائبًا؛ أو خلوَّ فقرته الأولى من «releases are not signed yet» وسطرُ النسبة مطفأ، أو بقاءَها فيها وهو مضاء",
    "SIGN-05": "صفحةَ سياسة توقيعٍ غائبةً، أو بلا عنوانها العربيّ أو عبارة «Code signing policy»، أو تنقصها عناوينُ وثيقتها، أو فيها رابطٌ غيرُ مطلق، أو رابطٌ إلى المستودع لا يجد هدفَه، أو كيانُ `&lt;` ظاهرًا نصًّا، أو ملاحظةُ المحرِّر في ذيل الوثيقة (بعد `---`)؛ وصفحةً أولى أو صفحةَ تنزيلٍ بلا رابطٍ إليها بتلك العبارة، أو «تحقّق ممّا نزّلت» بلا إحالةٍ إليها؛ وسطرَ نسبة SignPath منشورًا و`signing.attribution` مطفأ، أو غيرَ كاملٍ وهو مضاء؛ وصفَّ منصّةٍ في «إزالة التثبيت» لا يذكر أسماءَه كما في `product-overrides/product.json`، أو قسمَها بلا تحذير `.vscode-oss-shared`",
}

_EN = "Code signing policy"
_ATTR = "Free code signing provided by"
# النصُّ كاملًا كما يطلبه البرنامج، منسوخًا هنا عمدًا لا مستورَدًا من المولِّد: الحارسُ يقيس ما يُنشر.
_ATTR_FULL = "Free code signing provided by SignPath.io, certificate by SignPath Foundation"
_SLUG = "code-signing-policy"
_DOC = os.path.join(ROOT, "docs", "سياسة-توقيع-الشيفرة.md")


def _text(fragment):
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def s52_sign05_policy_page(c):
    """صفحةُ سياسة التوقيع، ورابطُها بالعبارة المطلوبة، وسطرُ النسبة، وإزالةُ التثبيت"""
    # ── [SIGN-05] ما يبحث عنه مراجعُ SignPath، مقيسًا في المخرَج لا في المولِّد ──
    # شرطُ البرنامج: سياسةُ توقيعٍ يُوصَل إليها من الصفحة الرئيسيّة برابطٍ بعبارة «Code signing
    # policy» بنصّها. والصفحةُ تُولَّد من وثيقة المستودع، فتُقاس بها: عنوانٌ في الوثيقة غائبٌ عن
    # الصفحة يعني أنّ المولِّدَ أسقط قسمًا. وسطرُ النسبة ادّعاءٌ لا يصحّ قبل أوّل إصدارٍ موقَّع.
    rel = _SLUG + "/index.html"
    need(os.path.isfile(os.path.join(OUT, rel)), "[SIGN-05] لا صفحةَ %s في المخرَج" % rel)
    page = read(rel)
    main = page[page.find("<main"):page.find("</main>")]
    check("<h1>سياسة توقيع الشيفرة</h1>" in main, "[SIGN-05] صفحةُ السياسة بلا عنوانها العربيّ")
    check(_EN in main, "[SIGN-05] صفحةُ السياسة بلا عبارة «%s» بنصّها" % _EN)

    # عناوينُ الوثيقة بنصّها المرئيّ: رابطٌ فيها يُقرأ نصُّه، وكودٌ أو كيانٌ يُقارَن بعد نزع علاماته.
    with open(_DOC, encoding="utf-8") as f:
        doc = f.read()
    heads = [html.unescape(re.sub(r"[`*]", "", re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", h))).strip()
             for h in re.findall(r"^## (.+)$", doc, re.M)]
    check(len(heads) >= 5, lambda: "[SIGN-05] وثيقةُ السياسة بلا أقسامها (%d عنوان) — الحارسُ يقيس الهواء" % len(heads))
    shown = {_text(h) for h in re.findall(r"<h2[^>]*>(.*?)</h2>", main, re.S)}
    for h in heads:
        check(h in shown, "[SIGN-05] عنوانُ الوثيقة «%s» غائبٌ عن الصفحة" % h)

    # كلُّ رابطٍ في المتن مطلق، وكلُّ رابطٍ إلى المستودع يجد هدفَه بنوعه: ‏`tree` لمجلّدٍ و`blob` لملفّ.
    # فرابطٌ نسبيٌّ بقي من الوثيقة يقود على الموقع إلى 404، ورابطُ مستودعٍ خاطئٌ يمرّ على LNK-01
    # (يتخطّى الروابطَ الخارجيّة) ويضغطه المراجع.
    hrefs = [html.unescape(h) for h in re.findall(r'href="([^"]*)"', main)]
    loose = [h for h in hrefs if not re.match(r"(https?:|mailto:|#)", h)]
    check(not loose, lambda: "[SIGN-05] روابطُ غيرُ مطلقةٍ في صفحة السياسة: %s" % "، ".join(loose))
    repo = URLS["repo"].rstrip("/") + "/"
    for h in hrefs:
        m = re.match(re.escape(repo) + r"(tree|blob)/main/([^#?]+)", h)
        if not m:
            continue
        # المرساةُ (‏`#قسم`) قسمٌ في الملفّ لا جزءٌ من اسمه، والمسارُ العربيّ قد يُرمَّز بـ`%XX`.
        target = os.path.join(ROOT, *urllib.parse.unquote(m.group(2)).split("/"))
        ok = os.path.isdir(target) if m.group(1) == "tree" else os.path.isfile(target)
        check(ok, "[SIGN-05] رابطُ المستودع %s لا يجد %s" % (h, "مجلّدًا" if m.group(1) == "tree" else "ملفًّا"))
    check("&amp;lt;" not in main and "&amp;gt;" not in main,
          "[SIGN-05] كيانُ &lt; أو &gt; يظهر نصًّا حرفيًّا في صفحة السياسة — هُرِّب مرّتين")

    # ذيلُ الوثيقة بعد `---` لمحرِّرها في المستودع لا لزائر الموقع.
    check("<p>---</p>" not in main and "عدّلها في المستودع" not in main,
          "[SIGN-05] ذيلُ الوثيقة (‏`---` وملاحظةُ المحرِّر) ظاهرٌ في صفحة الموقع")

    # الرابطُ بالعبارة من الصفحة الأولى ومن التنزيل (التذييلُ يحمله إلى كلّ صفحة)، نسبيًّا إلى الموقع
    # نفسِه: ‏LNK-01 يتحقّق من هدفه، ورابطٌ إلى نطاقٍ آخر لا يحمل سياستَنا.
    link = re.compile(r'<a href="\.{1,2}/%s/"[^>]*>[^<]*<span lang="en" dir="ltr">\(%s\)</span></a>'
                      % (_SLUG, re.escape(_EN)))
    for p in ("index.html", "download/index.html"):
        check(link.search(read(p)), "[SIGN-05] %s بلا رابطٍ إلى سياسة التوقيع بعبارة «%s»" % (p, _EN))
    # وفي «تحقّق ممّا نزّلت» نفسِها: من يقرأ عن البصمة يُحال إلى ما سيأتي من التوقيع، والتذييلُ لا يغني عنها.
    dl = read("download/index.html")
    j = dl.find('class="section dl-verify"')
    verify = dl[j:dl.find("</section>", j)] if j >= 0 else ""
    check(link.search(verify), "[SIGN-05] «تحقّق ممّا نزّلت» في صفحة التنزيل لا تحيل إلى سياسة التوقيع")

    # سطرُ النسبة يتبع `signing.attribution` في `site.json`، في الاتّجاهين.
    with open(os.path.join(SITE, "data", "site.json"), encoding="utf-8") as f:
        on = bool(json.load(f).get("signing", {}).get("attribution"))
    if on:
        check(_ATTR_FULL in _text(main), "[SIGN-05] signing.attribution مضاءٌ وسطرُ النسبة غائبٌ عن صفحة السياسة "
              "أو ناقص: «%s»" % _ATTR_FULL)
    else:
        for _pf in sorted(glob.glob(os.path.join(OUT, "**", "*.html"), recursive=True)):
            with open(_pf, encoding="utf-8") as f:
                check(_ATTR not in f.read(), "[SIGN-05] سطرُ نسبة SignPath في %s وsigning.attribution مطفأ — "
                      "ادّعاءٌ قبل أوّل إصدارٍ موقَّع" % os.path.relpath(_pf, OUT))

    # «إزالةُ التثبيت» صفًّا صفًّا بأسماء المجلّدات والتطبيق كما يكتبها البناء.
    with open(os.path.join(ROOT, "product-overrides", "product.json"), encoding="utf-8") as f:
        prod = json.load(f)
    short, data_dir = prod["nameShort"], prod["dataFolderName"]
    want = {
        "ويندوز": ["%APPDATA%\\" + short, "%USERPROFILE%\\" + data_dir, prod["win32NameVersion"] + " (User)"],
        "ماك": ["~/Library/Application Support/" + short, "~/" + data_dir, prod["nameLong"] + ".app"],
        "لينكس": ["~/.config/" + short, "~/" + data_dir, "apt remove " + prod["applicationName"],
                  "dnf remove " + prod["applicationName"]],
        "النسخةُ المحمولة": ["zip", "tar.gz", "احذف مجلّدَها"],
    }
    dl = read("download/index.html")
    i = dl.find("<h2>إزالة التثبيت</h2>")
    check(i >= 0, "[SIGN-05] صفحةُ التنزيل بلا قسم «إزالة التثبيت»")
    sec = dl[i:dl.find("</section>", i)] if i >= 0 else ""
    rows = {_text(th): _text(td) for th, td in re.findall(r"<summary>(.*?)</summary><div>(.*?)</div></details>", sec, re.S)}
    for platform, names in want.items():
        check(platform in rows, "[SIGN-05] «إزالة التثبيت» بلا مطويّة %s" % platform)
        for name in names:
            check(name in rows.get(platform, ""),
                  "[SIGN-05] صفُّ %s في «إزالة التثبيت» لا يذكر %s (من product-overrides/product.json)" % (platform, name))
    check(".vscode-oss-shared" in _text(sec),
          "[SIGN-05] «إزالة التثبيت» لا تحذّر من .vscode-oss-shared المشترك مع غيره من المحرّرات")



def s54_sign10_english_summary(c):
    """الملخّصُ الإنجليزيّ في رأس صفحة السياسة، يطابق المتنَ العربيّ"""
    # ── [SIGN-10] الملخّصُ الإنجليزيّ لمراجع SignPath: أوّلُ ما في الصفحة، معزولُ الاتّجاه، ويطابق
    # المتنَ العربيّ في المثبِّتَين والروابط وحالِ التوقيع، وبقيّةُ نصّه بعهدة المراجعة. يُقاس بالمتن نفسه في الصفحة المبنيّة لا بنصٍّ منسوخٍ هنا: أسماءُ المثبِّتَين من
    # جدول «ما نوقعه»، وروابطُ الأدوار من «أمن الوصول». فإن تغيّر المتنُ ولم يتبعه الملخّص احمرّ.
    page = read(_SLUG + "/index.html")
    main = page[page.find("<main"):page.find("</main>")]
    with open(os.path.join(SITE, "data", "site.json"), encoding="utf-8") as f:
        on = bool(json.load(f).get("signing", {}).get("attribution"))
    m = re.search(r'<section class="sign-en" lang="en" dir="ltr">(.*?)</section>', main, re.S)
    check(m, "[SIGN-10] صفحةُ السياسة بلا ملخّصٍ إنجليزيٍّ في كتلةٍ lang=\"en\" dir=\"ltr\"")
    en = m.group(1) if m else ""
    first_h2 = main.find("<h2")
    check(m and first_h2 > m.start(), "[SIGN-10] قسمٌ عربيٌّ يسبق الملخّصَ الإنجليزيّ في صفحة السياسة")
    rest = main[m.end():] if m else main
    i = rest.find("<h2 id=\"ما-نوقعه\">")
    table = rest[i:rest.find("</table>", i)] if i >= 0 else ""
    signed_ar = set(re.findall(r"<code>(Mihrab-\*-win-[a-z0-9]+-setup\.exe)</code>", table))
    check(len(signed_ar) >= 2, lambda: "[SIGN-10] جدولُ «ما نوقعه» بلا اسمَي المثبِّتَين (%d) — الحارسُ يقيس الهواء"
          % len(signed_ar))
    signed_en = set(re.findall(r"<code>(Mihrab-\*-win-[a-z0-9]+-setup\.exe)</code>", en))
    check(signed_en == signed_ar, lambda: "[SIGN-10] المثبِّتاتُ في الملخّص %s لا تطابق جدولَ «ما نوقعه» %s"
          % (sorted(signed_en), sorted(signed_ar)))
    j = rest.find("<h2 id=\"أمن-الوصول\">")
    access = rest[j:rest.find("<h2", j + 1)] if j >= 0 else ""
    roles = set(re.findall(r'href="(https://github\.com/orgs/[^"]+)"', access))
    check(len(roles) >= 2, lambda: "[SIGN-10] «أمن الوصول» بلا رابطَي الأدوار (%d) — الحارسُ يقيس الهواء" % len(roles))
    en_links = set(re.findall(r'href="([^"]+)"', en))
    for r in sorted(roles):
        check(r in en_links, "[SIGN-10] رابطُ الأدوار %s في «أمن الوصول» غائبٌ عن الملخّص الإنجليزيّ" % html.unescape(r))
    check(URLS["site"].rstrip("/") + "/privacy/" in en_links,
          "[SIGN-10] الملخّصُ الإنجليزيّ بلا رابطٍ إلى صفحة الخصوصيّة")
    # حالُ التوقيع تتبع `signing.attribution` في الاتّجاهين: مطفأٌ ⇐ الملخّصُ يقول إنّها غيرُ موقَّعةٍ بعد، كما
    # يقول «حال التوقيع اليوم»؛ ومضاءٌ بعد القبول ⇐ لا تبقى الجملةُ فتناقضَ سطرَ النسبة فوقها.
    # تُقاس الفقرةُ الأولى وحدها: جملةُ الحال فيها، و«not signed yet» في بندٍ آخر (عن الحزمة المضغوطة مثلًا)
    # لا تغني عن قولها عن الإصدارات.
    # والفقرةُ بسماتها إن كانت لها، والمسافاتُ موحَّدة: جملةٌ مكسورةٌ على سطرين تُقرأ كما يراها القارئ.
    lead = re.search(r"<p[^>]*>(.*?)</p>", en, re.S)
    said = "releases are not signed yet" in " ".join(_text(lead.group(1) if lead else "").split())
    if on:
        check(not said, "[SIGN-10] signing.attribution مضاءٌ والملخّصُ الإنجليزيّ ما زال يقول «not signed yet»")
    else:
        check(said, "[SIGN-10] الملخّصُ لا يقول إنّ الإصدارات غيرُ موقَّعةٍ بعد، وsigning.attribution مطفأ")
