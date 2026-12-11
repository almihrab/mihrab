#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""صفحةُ إتمام الدخول بحساب Microsoft بهويّة محراب وبالعربيّة من اليمين [BR-08] — الطبقة 3.

## المشكلة

بعد الدخول بحساب Microsoft يفتح امتدادُ المصادقة صفحةً في المتصفّح («You are signed in now…»).
وصفحتُه ليست ملفًّا في `media/` كصفحة GitHub، بل **قالبٌ مضمَّن** في
`extensions/microsoft-authentication/src/node/loopbackTemplate.ts` يُحزَم في `dist/extension.js`.
وفي رأسه رابطٌ إلى `code.visualstudio.com` نصُّه «Visual Studio Code»، وخلفيّتُه شعارُ VS Code
صورةَ PNG مضمَّنةً (‏data URI). فيرى المستخدمُ VS Code في أوّل صفحةٍ بعد دخوله من محراب.

## الحلّ

ثلاثةُ استبدالاتٍ في القالب، كلٌّ منها يقع **مرّةً واحدة** في المنبع وإلّا يفشل البناء:
  • صورةُ الشعار ← القوسُ المملوء (‏`BRANDING_MS_LOOPBACK_LOGO` في `assets/branding/manifest.py`)، data URI
    بـbase64. لا الخطّيُّ الذي في صفحة GitHub: يُرسم هنا ‎24px‎ على ‎#2C2C32‎ فيهبط خطُّه دون ‎3:1‎.
  • نصُّ الرابط ← `nameLong` من هويّة المنتج (‏`product-overrides/product.json`)، في ‎`<span lang>`‎ بلغته
    (‏`defaultLocale`): الصفحةُ ‎`lang="en"`‎، فقارئُ الشاشة كان ينطق الاسمَ العربيَّ بصوتٍ إنجليزيّ.
  • وجهةُ الرابط ← موقعُ محراب (‏`urls.json` → `site`) [URL-04].

ونصُّ الصفحة عربيٌّ من اليمين، كصفحة GitHub (‏`patch_github_auth_page.py`) — كلُّ استبدالٍ مرّةً واحدة أيضًا:
  • ‎`<html lang="ar" dir="rtl">`‎، والعنوانُ «تسجيلُ الدخول بحساب Microsoft» (كان «Microsoft Account - Sign In»:
    يبقى اسمُ الحساب، وتصير الصياغةُ عربيّة).
  • «سُجِّل دخولُك، ويمكنك إغلاقُ هذه الصفحة الآن.» و«تعذّر تسجيلُ الدخول:».
  • الشعارُ يمينَ الاسم: ‎`background-position: right center`‎ و‎`padding-right`‎ بدل اليسار، وإلّا بعُد عنه.
  • ‎`letter-spacing: normal`‎ في رابط الرأس بدل ‎`-0.04rem`‎: التباعدُ السالب يفكّ وصلَ حروف الاسم العربيّ.
  • رسالةُ الخطأ الخام (‏`.error-text`) تبقى كما تصل: ‎`dir="auto" lang="en"`‎.
وبعد الاستبدال لا يبقى في نصّ الصفحة المرئيّ ولا في سماتها المقروءة كلمةٌ لاتينيّة إلّا «Microsoft»، ولا في
سلاسل سكربتها جملةٌ لاتينيّة أو كلمةٌ تبدأ بحرفٍ كبير؛
وإلّا فالمنبعُ أضاف نصًّا لم نقرأه، فيفشل البناء.

ومُرقَّعٌ سلفًا يُتخطّى (الوسمُ تعليقُ HTML في القالب). ويتبع نهاياتِ الملفّ [CRLF-01]. كتابةٌ ذرّيّة.
والقيمُ المُدرَجة (الاسمُ والموقعُ واللغة) تُرفض إن حملت محرفًا يكسر القالب: ‎` و${‎ تكسر نصَّ TS، و‎< > & "‎ والشرطةُ العكسيّةُ تكسر
الـHTML أو تهريبَه. لا يقع اليوم، لكنّ فشلَه حينها في المتصفّح بعد الدخول لا في البناء.
الاستعمال: python patch_ms_loopback.py <مسار loopbackTemplate.ts>
"""
import base64
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# [URL-04 · L3-03]. ويُستورَد بلا بايتكود: لا يترك المرقِّعُ `__pycache__` في build/lib.
_HERE = os.path.dirname(os.path.abspath(__file__))
_LIB = os.path.join(_HERE, "lib")
if not os.path.isfile(os.path.join(_LIB, "urls.py")):
    sys.exit("❌ لا build/lib/urls.py بجوار المرقِّع (" + _HERE + ") — يُشغَّل من build/ في المستودع "
             "(‏patches/apply.py)، لا من نسخةٍ في موضعٍ آخر [URL-04]")
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
sys.path.insert(0, _LIB)
try:
    import urls  # noqa: E402
finally:
    sys.dont_write_bytecode = _dwb
    sys.path.remove(_LIB)

ROOT = urls.ROOT


def logo():
    """مسارُ الشعار من جداول الهويّة (‏assets/branding/manifest.py) عبر المحمِّل الوحيد، من الجذر.
    عند الحاجة لا عند الاستيراد: استيرادُ المرقِّع يكفيه build/lib/urls.py بجواره [L3-03]."""
    sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
    _was, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        import manifests  # noqa: E402
    finally:
        sys.dont_write_bytecode = _was
        sys.path.pop(0)
    return manifests.branding(ROOT).BRANDING_MS_LOOPBACK_LOGO


# ما يكسر القالبَ إن أُدرج: نصُّ TS (‏` و${) أو HTML وتهريبُه.
UNSAFE = ("`", "${", "<", ">", "&", '"', "\\")

MARK = "<!-- mihrab-ms-loopback -->"
# ‏صورةُ PNG مضمَّنة واحدة في القالب: شعارُ VS Code خلفيّةً لرابط الرأس.
OLD_IMAGE = re.compile(r"url\('data:image/png;base64,[A-Za-z0-9+/=]+'\)")
OLD_HREF = 'href="https://code.visualstudio.com/"'
OLD_NAME = re.compile(r"(<a class=\"branding\"[^>]*>\s*)Visual Studio Code(\s*</a>)")
HEAD = "<head>"
# (ما في المنبع، ما يصير): التعريبُ واتّجاهُ الصفحة.
REPLACE = (
    ('<html lang="en">', '<html lang="ar" dir="rtl">'),
    ("<title>Microsoft Account - Sign In</title>", "<title>تسجيلُ الدخول بحساب Microsoft</title>"),
    ("background-position: left center;", "background-position: right center;"),
    ("padding-left: 36px;", "padding-right: 36px;"),
    # تباعدُ الحروف السالبُ يفكّ وصلَ الحروف العربيّة في الاسم («محراب»).
    ("letter-spacing: -0.04rem;", "letter-spacing: normal;"),
    ("You are signed in now and can close this page.", "سُجِّل دخولُك، ويمكنك إغلاقُ هذه الصفحة الآن."),
    ("An error occurred while signing in:", "تعذّر تسجيلُ الدخول:"),
    ('<div class="error-text"></div>', '<div class="error-text" dir="auto" lang="en"></div>'),
)
# أسماءُ أعلامٍ تبقى بحروفها في النصّ المرئيّ.
ALLOW = ("Microsoft",)


def logo_uri(root=None):
    with open(os.path.join(root or ROOT, *logo().split("/")), "rb") as f:
        return "data:image/svg+xml;base64," + base64.b64encode(f.read()).decode("ascii")


def site():
    return urls.get("site")


def name():
    return urls.product()["nameLong"]


def lang():
    return urls.product()["defaultLocale"]


SENTENCE = re.compile(r"[A-Za-z]{2,} +[A-Za-z]{2,}")
# كلمةٌ تبدأ بحرفٍ كبير («Done»): نصٌّ للقارئ لا معرِّف. محدِّداتُ السكربت ومفاتيحُه كلُّها بحروفٍ صغيرة.
WORD = re.compile(r"\b[A-Z][a-z]+\b")
# سلاسلُ السكربت بعلامات التنصيص الثلاث؛ وفي القالب الحرفيّ تُحذف ‎${…}‎ قبل القراءة.
STRING = re.compile(r"'([^'\n]*)'|\"([^\"\n]*)\"|`([^`]*)`")
# سماتٌ يراها المستخدم أو يقرؤها قارئُ الشاشة، بقيمةٍ بين علامتَي تنصيصٍ مزدوجتين أو مفردتين.
ATTRS = re.compile(r"\b(?:alt|title|aria-label|placeholder)\s*=\s*(?:\"([^\"]*)\"|'([^']*)')")


def english_left(html, allow=ALLOW):
    """ما بقي إنجليزيًّا في الصفحة، من ‎<html‎ إلى ‎</html>‎ (ما حوله في ملفٍّ TS شيفرة):
    كلماتٌ لاتينيّة في نصّها المرئيّ وفي سماتها المقروءة (‏alt وtitle وaria-label وplaceholder)، وفي سلاسل سكربتها
    (بأيّ علامة تنصيص) جملةٌ لاتينيّة أو كلمةٌ تبدأ بحرفٍ كبير. ما في ALLOW أسماءُ أعلامٍ تبقى.
    وهذه الدالّةُ وأنماطُها نسخةٌ واحدة في patch_github_auth_page.py وpatch_ms_loopback.py: يقارنهما L0."""
    i, j = html.find("<html"), html.rfind("</html>")
    page = re.sub(r"<!--.*?-->", " ", html[max(i, 0):(j + 7 if j >= 0 else len(html))], flags=re.S)
    left = []
    for script in re.findall(r"<script[^>]*>(.*?)</script>", page, flags=re.S):
        code = re.sub(r"^\s*//.*$", "", script, flags=re.M)
        for m in STRING.finditer(code):
            s = re.sub(r"\$\{[^}]*\}", " ", next(g for g in m.groups() if g is not None))
            for name in allow:
                s = s.replace(name, " ")
            if SENTENCE.search(s) or WORD.search(s):
                left.append(m.group(0))
    text = re.sub(r"<(script|style)[^>]*>.*?</\1>", " ", page, flags=re.S)
    attrs = " ".join(a or b for a, b in ATTRS.findall(text))
    text = re.sub(r"<[^>]+>", " ", text) + " " + attrs
    left += [w for w in re.findall(r"[A-Za-z]{2,}", text) if w not in allow]
    return left


def patch(text):
    """(النصُّ المرقَّع، رسالةُ خطأ أو None). النصُّ مرقَّعٌ سلفًا يعود كما هو."""
    if MARK in text:
        return text, None
    for what, value in (("nameLong", name()), ("site", site()), ("defaultLocale", lang())):
        bad = [c for c in UNSAFE if c in value]
        if bad or not value:
            return text, (f"{what} «{value}» فارغٌ أو فيه ما يكسر القالب ({' '.join(bad)}) [BR-08]")
    for what, n in (("صورةُ PNG المضمَّنة (شعارُ VS Code)", len(OLD_IMAGE.findall(text))),
                    (f"«{OLD_HREF}»", text.count(OLD_HREF)),
                    ("نصُّ «Visual Studio Code» في رابط الرأس", len(OLD_NAME.findall(text))),
                    (f"«{HEAD}»", text.count(HEAD))) + tuple((f"«{old}»", text.count(old)) for old, _n in REPLACE):
        if n != 1:
            return text, (f"{what} وقع {n} مرّةً لا مرّةً واحدة — تغيّر قالبُ المنبع، "
                          "ولا يُرقَّع موضعٌ لم يُقرأ [BR-08]")
    text = OLD_IMAGE.sub(lambda _m: f"url('{logo_uri()}')", text)
    text = text.replace(OLD_HREF, f'href="{site()}"')
    text = OLD_NAME.sub(lambda m: m.group(1) + f'<span lang="{lang()}">{name()}</span>' + m.group(2), text)
    for old, new in REPLACE:
        text = text.replace(old, new)
    left = english_left(text)
    if left:
        return text, (f"نصٌّ إنجليزيٌّ باقٍ في الصفحة بعد التعريب: {left[:5]} — المنبعُ أضاف نصًّا لم نقرأه، "
                      "فعرّبه هنا قبل الترقيع [BR-08]")
    text = text.replace(HEAD, HEAD + MARK, 1)
    return text, None


def main() -> int:
    if len(sys.argv) != 2:
        print("الاستعمال: python patch_ms_loopback.py <مسار loopbackTemplate.ts>", file=sys.stderr)
        return 2
    path = sys.argv[1]
    try:
        with open(path, "r", encoding="utf-8", newline="") as f:
            text = f.read()
    except OSError as e:
        print(f"⚠️ تعذّر فتح {path}: {e}", file=sys.stderr)
        return 1
    if MARK in text:
        print("مُرقَّع مسبقًا — تخطٍّ.")
        return 0
    new, err = patch(text)
    if err:
        print(f"⚠️ {err}", file=sys.stderr)
        return 1
    tmp = path + ".tmp"
    try:
        with open(tmp, "w", encoding="utf-8", newline="") as f:
            f.write(new)
        os.replace(tmp, path)
    except OSError as e:
        try:
            os.remove(tmp)
        except OSError:
            pass
        print(f"⚠️ تعذّر كتابة {path}: {e}", file=sys.stderr)
        return 1
    print("✅ رُقِّع loopbackTemplate.ts (صفحةُ دخول Microsoft: قوسُ محراب واسمُه وموقعُه، بالعربيّة من اليمين).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
