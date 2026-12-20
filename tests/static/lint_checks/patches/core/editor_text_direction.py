# -*- coding: utf-8 -*-
"""فحصُ رقعة النواة `patches/core/010-editor-text-direction.patch` [DR-07]: جذرُ المحرّر مثبَّتٌ على ltr بلا شرط، فلا
يعود نصٌّ مُصيَّرٌ خارجَ الشاشة. اسمُ الوحدة اسمُ الميزة لا رقمُها (انظر `__init__.py`).

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.core.editor_text_direction` (ثانية)،
و`--where patches/core/010-editor-text-direction.patch` يسرده.
"""
import os

from lint_checks._framework import ROOT, _read, check


# ── جذرُ المحرّر ltr بلا شرط [DR-07] (من نقطة الدخول)
@check("رقعةُ الاتّجاه: جذرُ المحرّر مثبَّتٌ على ltr **بلا شرط** [DR-07]",
       subject="patches/core/010-editor-text-direction.patch")
def _editor_root_direction_is_unconditional():
    """يمنع عودةَ عطبٍ شُوهد في المشحون: نصٌّ مُصيَّرٌ خارجَ الشاشة.

    النظامُ الإحداثيُّ الداخليُّ للمحرّر يساريٌّ ماديًّا — الأبناءُ المطلقون يوضَعون
    بإزاحات `left` داخل حاويةٍ عرضُها ‎16777216‎ بكسل. فجذرٌ يُحسَب `direction: rtl`
    يرسو بهم في أقصى يمين تلك الحاوية: قِيس `‎.view-lines` عند `x = 16776322`،
    فاختفى كلُّ محرفٍ وبقيت أرقامُ الأسطر وحدَها ظاهرة.

    وكانت القاعدةُ مقصورةً على `.text-direction-rtl`، فبقي المحرّرُ **اليساريّ** داخل
    مستندٍ يمينيّ (‏`<html dir="rtl">` — وهو حالُ محرابٍ دائمًا) يرث `rtl` ويقع في
    العطب نفسِه. ويصيب ذلك كلَّ لغةٍ يفرض عليها `mihrab-shell` اتّجاهًا يساريًّا
    [DR-02] — ‏`html` و`javascript` و`python` و`json`… أي أكثرَ ما يُفتَح.
    """
    p = os.path.join(ROOT, "patches", "core", "010-editor-text-direction.patch")
    assert os.path.isfile(p), "رقعةُ اتّجاه المحرّر مفقودة: " + p
    body = _read(p)
    # شاهدُ تفعيلٍ موجَب: المِسطرةُ ترى ورقةَ أنماط المحرّر داخل الرقعة أصلًا.
    assert "b/src/vs/editor/browser/widget/codeEditor/editor.css" in body, (
        "لا جزءَ لـeditor.css في رقعة الاتّجاه — التوكيدان بعده يمرّان على العمى.")
    # ‏**الأخصُّ أوّلًا**: عودةُ الصيغة المشروطة هي الانحدارُ المقصود، ولو سبقها توكيدٌ
    # عامٌّ لسقط هو أوّلًا برسالةٍ لا تسمّي السبب — ولَما قاس المُصابُ ما زُرع لأجله.
    assert "+.monaco-editor.text-direction-rtl {" not in body, (
        "التثبيتُ عاد مقصورًا على `.text-direction-rtl` — وهذا هو العطبُ بعينه: "
        "المحرّرُ **اليساريّ** داخل مستندٍ يمينيٍّ يبقى بلا تثبيت [DR-07].")
    assert "+.monaco-editor {" in body and "+	direction: ltr;" in body, (
        "جذرُ المحرّر غيرُ مثبَّتٍ على ltr في `editor.css` — النصُّ يُدفَع ‎16.7‎ مليون "
        "بكسل خارجَ الشاشة في كلّ محرّرٍ يساريٍّ داخل واجهةٍ عربيّة [DR-07].")
