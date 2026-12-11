#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""صفحةُ الدخول بحساب GitHub بالعربيّة ومن اليمين [BR-08] — الطبقة 3.

## المشكلة

بعد الدخول بحساب GitHub يفتح امتدادُ المصادقة صفحةً في المتصفّح
(‏`extensions/github-authentication/media/index.html`). شعارُها قوسُ محراب وهالتُه تيليّة، لكنّ نصَّها
إنجليزيٌّ من اليسار (‏`lang="en"`): «Launching ‹app›»، «You will be redirected…»، ورسالةُ الخطأ. واسمُ
التطبيق العربيّ يُدرَج من معاملٍ في الرابط داخل جملةٍ إنجليزيّة، فيُنطق ويُرتَّب كأنّه إنجليزيّ.

## الحلّ

استبدالاتٌ في الصفحة، كلٌّ منها يقع **مرّةً واحدة** في المنبع وإلّا يفشل البناء:
  • ‎`<html lang="ar" dir="rtl">`‎، والعنوانُ «تسجيلُ الدخول بحساب GitHub».
  • «جارٍ فتحُ ‹الاسم›»: الاسمُ في ‎`<bdi>`‎ لا ‎`<span>`‎، فهو من خارج الصفحة واتّجاهُه يُعزل عمّا حوله.
  • «ستُحوَّل إليه بعد لحظات.» و«إن لم يحدث شيء، فافتح هذا الرابط.»، و«تعذّر تسجيلُ الدخول:».
  • في الوضع المحمول (بلا ‎`redirect_uri`‎): «سُجِّل دخولُك بنجاح.» و«يمكنك الآن إغلاقُ هذه النافذة.»
  • رسالةُ الخطأ الخام من الخادم تبقى كما تصل: حاويتُها ‎`dir="auto" lang="en"`‎.

وبعد الاستبدال لا يبقى في الصفحة نصٌّ إنجليزيّ: لا كلمةٌ لاتينيّة في نصّها المرئيّ ولا في سماتها المقروءة
(‏alt وtitle وaria-label وplaceholder) إلّا «GitHub»، ولا في سلاسل سكربتها (بأيّ علامة تنصيص) جملةٌ لاتينيّة أو كلمةٌ
تبدأ بحرفٍ كبير؛ وإلّا فالمنبعُ أضاف نصًّا لم نقرأه، فيفشل البناء بدل صفحةٍ نصفُها إنجليزيّ.

ومُرقَّعٌ سلفًا يُتخطّى (الوسمُ تعليقُ HTML بعد ‎`<head>`‎). يتبع نهاياتِ الملفّ [CRLF-01]. كتابةٌ ذرّيّة.
الاستعمال: python patch_github_auth_page.py <مسار index.html>
"""
import os
import re
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

MARK = "<!-- mihrab-github-page -->"
HEAD = "<head>"
# (ما في المنبع، ما يصير). الاسمُ في ‎<bdi>‎ بالصنف نفسه: سكربتُ الصفحة يملؤه بـ‎querySelectorAll('.app-name')‎.
REPLACE = (
    ('<html lang="en">', '<html lang="ar" dir="rtl">'),
    ("<title>GitHub Authentication - Sign In</title>", "<title>تسجيلُ الدخول بحساب GitHub</title>"),
    ('<h1 class="title">Launching <span class="app-name"></span></h1>',
     '<h1 class="title">جارٍ فتحُ <bdi class="app-name"></bdi></h1>'),
    ('<p class="subtitle">You will be redirected in a few moments.</p>',
     '<p class="subtitle">ستُحوَّل إليه بعد لحظات.</p>'),
    ('<p class="detail">If nothing happens, <a href="#" id="fallback-link">open this link in your browser</a>.</p>',
     '<p class="detail">إن لم يحدث شيء، <a href="#" id="fallback-link">فافتح هذا الرابط</a>.</p>'),
    ('<p class="subtitle">An error occurred while signing in:</p>',
     '<p class="subtitle">تعذّر تسجيلُ الدخول:</p>'),
    ('<div class="detail"></div>', '<div class="detail" dir="auto" lang="en"></div>'),
    ("'You have successfully signed in.'", "'سُجِّل دخولُك بنجاح.'"),
    ("'You can now close this window.'", "'يمكنك الآن إغلاقُ هذه النافذة.'"),
)
# أسماءُ أعلامٍ تبقى بحروفها في النصّ المرئيّ.
ALLOW = ("GitHub",)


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
    for old, _new in REPLACE + ((HEAD, None),):
        n = text.count(old)
        if n != 1:
            return text, (f"«{old}» وقع {n} مرّةً لا مرّةً واحدة — تغيّرت صفحةُ المنبع، "
                          "ولا يُرقَّع موضعٌ لم يُقرأ [BR-08]")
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
        print("الاستعمال: python patch_github_auth_page.py <مسار index.html>", file=sys.stderr)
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
    print("✅ رُقِّع index.html (صفحةُ دخول GitHub: عربيّةٌ من اليمين).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
