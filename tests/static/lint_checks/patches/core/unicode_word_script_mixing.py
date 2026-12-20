# -*- coding: utf-8 -*-
"""فحصُ رقعة النواة `patches/core/033-unicode-word-script-mixing.patch` [AR-05]: خلطُ الكتابتَين في كلمةٍ واحدة يُحاكى
على لقطة `strings.ts` فيُقاس سلوكُه، لا وجودُ الرقعة وحده. اسمُ الوحدة اسمُ الميزة لا رقمُها (انظر `__init__.py`).

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.unicode_word_script_mixing` (ثانية)،
و`--where patches/core/033-unicode-word-script-mixing.patch` يسرده.
"""
import json
import os
import re

from lint_checks._framework import ROOT, _read, check


# ── خلطُ الكتابتَين يُحاكى ويُقاس [AR-05] (من نقطة الدخول)
@check("خلطُ الكتابتَين [AR-05]: الرقعةُ تُحاكى فتُقاس — لا يكفي وجودُها",
       subject="patches/core/033-unicode-word-script-mixing.patch", reads=["tests/apply/snapshot/src/vs/base/common/strings.ts"])
def _unicode_script_mixing_patch_behaves():
    """يشتقّ مُسنَدَ «هذا خلطُ كتابتَين» **من نصّ الرقعة** ثمّ يشغّله على عيّناتٍ مسمّاة.

    **لماذا محاكاةٌ لا تفتيشُ نصّ.** رقعةٌ تُطبَّق بنجاحٍ وشكلُها سليمٌ قد تكون قد قلبت
    المعنى: توسيعُ المُسنَد يُعفي الكلمةَ المختلطةَ حقًّا فيسقط كشفُ الانتحال — وهو **أخضرُ
    كاذبٌ** لا يمسكه إلّا عدُّ الاتّجاهين معًا. ولذلك التوكيداتُ هنا **من الطرفين**:
    ‏`حقل_اسم` يجب أن يصير صفرًا، و`exampاe` يجب أن **يبقى** واحدًا.

    والمُسنَدُ لا يُكتَب هنا بل يُنتزَع من الأسطر المضافة في الرقعة، فمُصابٌ يبدّل
    `isLowerAsciiLetter` بـ`isBasicASCII` يغيّر خرجَ المحاكاة لا شكلَها.

    وجدولُ الالتباس يُشتقّ من `strings.ts` في المنبع المثبَّت لا يُكتَب بالحدس: لو أضاف
    المنبعُ نقطةً عربيّةً جديدةً إلى `_common` تغيّرت الأرقامُ هنا صوتًا لا صمتًا.
    """
    patch = os.path.join(ROOT, "patches", "core",
                         "033-unicode-word-script-mixing.patch")
    if not os.path.isfile(patch):
        raise AssertionError(
            "لا رقعةَ `033-unicode-word-script-mixing.patch` — يعود المستطيلُ الأصفرُ حول "
            "كلّ ألفٍ وهاءٍ في المعرّفات العربيّة [AR-05]")
    body = _read(patch)

    # (أ) المِرساةُ المنبعيّة **وشرطُ عدم الإضعاف معًا**. كانت الرقعةُ تحذف عدّادَ المنبع
    #     `hasBasicASCIICharacters` حذفًا، وكان هذا التوكيدُ يشترط الحذف — أي أنّه كان
    #     يحرس تصميمًا **أضعف**: العدّادُ نفسُه يبوّب فحصَ المحارف الخفيّة (دفاعُ
    #     Trojan Source)، فحذفُه يُرخي البوّابتَين معًا وإحداهما ليست من شأن الشكوى.
    #
    #     وصُحّح في جولة microsoft/vscode: العدّادُ **يبقى** للمحارف الخفيّة، ويُضاف
    #     `hasBasicASCIILetters` وحدَه لفحص الالتباس. فالتوكيدُ اليومَ من طرفَين: السطرُ
    #     المنبعيُّ حاضرٌ **سياقًا** (فالرقعةُ ترسو على الموضع المقصود)، و**غيرُ محذوف**
    #     (فالدفاعُ الآخرُ لم يُمَسّ). ومُصابٌ يحذفه يسقط هنا صوتًا لا صمتًا.
    _UPSTREAM_COUNTER = ("				hasBasicASCIICharacters = "
                         "hasBasicASCIICharacters || isBasicASCII;")
    assert (" " + _UPSTREAM_COUNTER) in body, (
        "سطرُ `hasBasicASCIICharacters || isBasicASCII` ليس سياقًا في الرقعة — انجرف "
        "المنبعُ أو رُقِّع موضعٌ آخر، فما يلي من محاكاةٍ يقيس شيئًا لا يقع [AR-05]")
    assert ("-" + _UPSTREAM_COUNTER) not in body, (
        "الرقعةُ تحذف عدّادَ `hasBasicASCIICharacters` — وهو يبوّب فحصَ المحارف الخفيّة "
        "لا فحصَ الالتباس. حذفُه يُرخي دفاعَ Trojan Source بلا داعٍ: الشكوى في الالتباس "
        "وحدَه، وله عدّادُه `hasBasicASCIILetters` [AR-05]")

    # (ب) انتزاعُ المُسنَد من الأسطر المضافة — لا يُكتَب هنا فيُقاس نفسَه.
    m = re.search(r"\+\s*hasBasicASCIILetters = hasBasicASCIILetters(.*?);",
                  body, re.S)
    assert m, ("لا إسنادَ لـ`hasBasicASCIILetters` في الأسطر المضافة — تغيّر شكلُ الرقعة "
               "فعمِيَ الانتزاع، والمحاكاةُ بلا مُسنَدٍ منتزَعٍ حارسٌ يقيس نفسَه [AR-05]")
    expr = re.sub(r"[\r\n+\t ]", "", m.group(1))
    TOKENS = {
        "||strings.isLowerAsciiLetter(codePoint)": lambda c: "a" <= c <= "z",
        "||strings.isUpperAsciiLetter(codePoint)": lambda c: "A" <= c <= "Z",
        "||strings.isAsciiDigit(codePoint)": lambda c: "0" <= c <= "9",
        "||isBasicASCII": lambda c: ord(c) < 128,
        "||false": lambda c: False,
        "||true": lambda c: True,
    }
    preds, rest = [], expr
    while rest:
        for tok, fn in TOKENS.items():
            if rest.startswith(tok):
                preds.append(fn)
                rest = rest[len(tok):]
                break
        else:
            raise AssertionError(
                f"جزءٌ من مُسنَد خلط الكتابتَين لم يُقرأ: «{rest}» — لا يُحاكى ما لا يُفهَم، "
                "والفشلُ هنا أسلمُ من نجاحٍ يقيس غيرَ المشحون [AR-05]")
    assert preds, "مُسنَدٌ فارغ [AR-05]"

    def mixes(word):
        return any(p(c) for c in word for p in preds)

    # (ج) جدولُ الالتباس من مصدره — وشاهدُ تفعيلٍ موجَبٌ قبل أيّ توكيدٍ سالب.
    #     من لقطة المنبع المودَعة (‏tests/apply/snapshot، يقرؤها L1 أيضًا، ووسمُها محروسٌ بالمثبَّت)،
    #     وإلّا من شجرة المنبع. اللقطةُ أوّلًا: نتيجةٌ واحدةٌ محلّيًّا وفي CI ولو كانت `.upstream` على
    #     إصدارٍ آخر. وكان غيابُ `.upstream` يُنهي الفحصَ هنا أخضرَ — وCI بلا `.upstream`، فما قاس
    #     المحاكاةَ قطّ، ومُصابا `unicode-script-mixing-*` يمرّان فيه وفي كلّ نسخة عمل.
    _rel = ("src", "vs", "base", "common", "strings.ts")
    st = next((p for p in (os.path.join(ROOT, "tests", "apply", "snapshot", *_rel),
                           os.path.join(ROOT, ".upstream", "vscode", *_rel)) if os.path.isfile(p)), None)
    assert st, ("لا strings.ts في `.upstream/vscode` ولا في لقطة المنبع tests/apply/snapshot — "
                "جدولُ الالتباس غائب، فلا تُقاس المحاكاة [AR-05]")
    src = _read(st)
    i = src.find('\'{\\"_common\\"')
    j = src.find("]}'", i)
    assert i > 0 and j > i, "تعذّر انتزاعُ جدول الالتباس من strings.ts [AR-05]"
    data = json.loads(src[i + 1:j + 2].replace('\\"', '"'))
    amb = set()
    for key in ("_common", "_default"):
        arr = data[key]
        amb.update(chr(arr[k]) for k in range(0, len(arr), 2))
    assert "ا" in amb and "ه" in amb, (
        "الألفُ والهاءُ ليستا في جدول الالتباس المنبعيّ — إمّا أُصلح المنبعُ (فتسقط الرقعةُ "
        "كلُّها) أو عمِيَ الانتزاع. كلُّ توكيدٍ بعد هذا يمرّ على العمى [AR-05]")

    SEP = set("`~!@#$%^&*()-=+[{]}" + chr(92) + "|;:'\",.<>/?،؛؟٪۔؞؍٭«»﴿﴾") | set(" \t\r\n")

    def sim(text):
        """قاعدةُ المنبع كما هي، بمُسنَدِ الخلط المنتزَع من الرقعة."""
        n, w = 0, []
        for ch in list(text) + [" "]:
            if ch in SEP:
                if w:
                    word = "".join(w)
                    weird = any(ord(c) > 127 and c not in amb for c in word)
                    if not (not mixes(word) and weird):
                        n += sum(1 for c in word if ord(c) > 127 and c in amb)
                w = []
            else:
                w.append(ch)
        return n

    # (د) الطرفُ الأوّل: المعرّفاتُ العربيّةُ تُعفى. (العَرَضُ الذي بلّغ عنه مستخدم.)
    for word in ("حقل_اسم", "خط_مائل", "نصاب_الفضة", "40_تعابير", "اكتب_ذاكرة"):
        assert sim(word) == 0, (
            f"«{word}» ما زال يُبرَز — الشَرطةُ السفليّةُ والأرقامُ غِراءُ معرّفاتٍ لا خلطَ "
            "كتابتَين، والرقعةُ لم تُسقِط المستطيلَ الأصفر [AR-05]")

    # (هـ) الطرفُ الثاني — **وهو ما يمنع الأخضرَ الكاذب**: الخلطُ الحقيقيُّ يبقى مكشوفًا.
    for word, why in (("exampاe", "ألفٌ عربيّةٌ في معرّفٍ لاتينيّ"),
                      ("faiا", "الحيلةُ نفسُها أقصر"),
                      ("contro١", "رقمٌ عربيٌّ يشبه l"),
                      ("pаssword", "«а» سيريليّة"),
                      ("pcb_ديناميّ", "لاتينيٌّ وعربيٌّ في معرّفٍ واحد"),
                      ("صادx", "عربيٌّ ولاتينيٌّ ملتصقان")):
        assert sim(word) >= 1, (
            f"«{word}» لم يعد يُشخَّص ({why}) — وُسِّع المُسنَدُ فأُعفيت الكلمةُ المختلطةُ "
            "حقًّا. هذا **إسقاطُ حمايةٍ** لا إسكاتَ ضجيج [AR-05]")

    # (و) حدُّ الرقعة مكتوبٌ توكيدًا لا نثرًا: كلمةٌ كلُّها ملتبسٌ لا يطالها بندُ الهروب
    # بأيّ صياغة، فتبقى مُشخَّصةً. تثبيتُه هنا يمنع ادّعاءً أوسعَ من المُنجَز.
    assert sim("٥٥") == 2, (
        "تغيّر سلوكُ «٥٥» — حدُّ الرقعة المُعلَن أنّها لا تطال الأرقامَ العربيّةَ المفردة "
        "في النثر. تغيُّرُه يعني أنّ الوثيقةَ صارت تكذب [AR-05]")
