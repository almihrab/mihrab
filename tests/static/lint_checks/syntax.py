# -*- coding: utf-8 -*-
"""L0-1: صياغةُ المرقِّعات — كلُّ مرقِّعٍ في build/ يُصرَّف، ولا شاهدةَ خلفيّةً في تعليقٍ داخل قالبٍ نصّيّ،
ولا هروبَ نمطيًّا بشرطةٍ واحدة داخله.

منقولٌ من lint_patchers.py كما هو [TST-04]؛ تستورده نقطةُ الدخول في موضع قسمه فيبقى ترتيبُ الفحوص.
"""
import os
import py_compile

from lint_checks.core import BUILD, ROOT, _read, check


@check("كلّ مرقِّعات build/ تُصرَّف (Python)")
def _compile_all():
    pys = [f for f in os.listdir(BUILD) if f.endswith(".py")]
    assert pys, "لا مرقِّعات في build/"
    for f in pys:
        py_compile.compile(os.path.join(BUILD, f), doraise=True)


@check("لا شاهدة خلفيّة في تعليقٍ داخل قالب نصّيّ (فخّ أسقط ملفَّين فعلًا)")
def _no_backtick_in_templates():
    """يمنع فخًّا **وقعنا فيه مرّتين** فأسقط الملفّ كلَّه بـSyntaxError.

    ‏JS ونحن نكتب DOM/CSS داخل قوالب نصّيّة (`` evaluate(`…`) `` و``webview.html = `…` ``)،
    ونشرح داخلها بالعربيّة. وأيّ شاهدةٍ خلفيّة في تعليقٍ **داخل القالب** تُنهي القالب هناك،
    فينهار ما بعده نحويًّا ويصير الخطأ في سطرٍ لا علاقة له بالسبب — أضلَّنا مرّتين:
    مرّةً في لوحةٍ أُزيلت لاحقًا (أمسكها اختبار الوحدة) ومرّةً في `harness.mjs` (أمسكها التشغيل الحيّ).
    الفحص ساكن ورخيص، فيسبق الاثنين.

    نمسح **سطور التعليق وحدها** داخل القوالب: الشاهدة في شيفرةٍ فعليّة داخل القالب قد تكون
    مقصودة (قالب متداخل)، أمّا في تعليقٍ فلا فائدة منها أبدًا — البديل ‎U+200E‎ حولها.
    """
    import re as _re
    targets = [os.path.join(ROOT, "tests", "runtime", "harness.mjs"),
               os.path.join(ROOT, "tests", "runtime", "launch.mjs"),
               os.path.join(ROOT, "tests", "runtime", "rtl.spec.mjs")]
    OPEN = _re.compile(r"(?:evaluate\(|html\s*=\s*|return\s+)`")
    for path in targets:
        assert os.path.isfile(path), f"ملفُّ تشغيلٍ مفقود: {path} — نُقل؟ حدِّث القائمة"
        inside, offenders = False, []
        for i, line in enumerate(_read(path).split("\n"), 1):
            if not inside:
                m = OPEN.search(line)
                # ⚠️ **القالبُ ذو السطر الواحد يُغلَق في سطره.** كان الفحص يفتح الحالة ثمّ
                # `continue` بلا فحص الإغلاق، فيبقى «داخل قالب» حتى يصادف سطرًا يُغلِق —
                # فيُبلِّغ عن كلّ تعليقٍ بينهما زورًا. أوقعَنا فيه أوّلُ سطرٍ من صنف
                # ``evaluate(`…`), 1`` أضفناه: أشعل إنذارًا على تعليقٍ قديمٍ سليم بعده
                # بأربعين سطرًا. **الحارسُ الكاذب أخطرُ من غيابه**: يُعلِّم القارئَ أنّ
                # حمرةَ هذا الفحص ضجيج، فيتجاهلها يوم تصدق.
                if m and "`" not in line[m.end():]:
                    inside = True
                continue
            # نهاية القالب: سطر يُغلقه (`)` أو `;` بعد شاهدة) — تقريبٌ كافٍ لملفّاتنا.
            if _re.search(r"`\s*[);]", line) or line.strip() == "`;":
                inside = False
                continue
            if line.lstrip().startswith("//") and "`" in line:
                offenders.append(i)
        assert not offenders, (
            f"{os.path.basename(path)}: شاهدة خلفيّة في تعليقٍ داخل قالب نصّيّ عند "
            f"السطور {offenders} — تُنهي القالب وتُسقِط الملفّ بـSyntaxError")


@check("لا هروب نمطيّ بشرطةٍ واحدة داخل قالب نصّيّ (فرعُ كشفٍ ماتَ صامتًا)")
def _no_single_escape_in_templates():
    """يمنع الفخّ **الأخطر** في قوالبنا: لا يُسقِط الملفّ، بل يُضعِف الكشف صامتًا.

    ما نكتبه داخل ``evaluate(`…`)`` يمرّ بمرحلتَي تأويل: قالبُ JS عندنا، ثمّ الشيفرة في
    الصفحة. فـ`\\p{L}` بشرطةٍ واحدة يبتلعها القالب ويصل إلى الصفحة `p{L}` — **صنفُ محارفٍ
    حرفيّ** لا فئةٌ يونيكوديّة. لا خطأ نحويّ ولا تحذير: تعبيرٌ صحيحٌ يطابق شيئًا آخر.

    وقع هذا عندنا مرّتين وكلتاهما كلَّفت:
      • `\\s` ⇒ `s` ⇒ `split(/s+/)` شَطَر أسماءَ الأصناف على حرف «s» فصار
        ‎composite-bar‎ ⇒ ‎compo.ite-bar‎، وأعاد الماسحُ ‎25‎ بلاغًا كاذبًا.
      • `\\p{L}` ⇒ `p{L}` ⇒ `strong` صار `null` في كلّ نصٍّ خالٍ من ‎p/L‎، فـ`startsLTR`
        `False` أبدًا، ففرعُ «المحايد الطرفيّ» **ميّتٌ كلُّه** — والفحص أخضر.

    الثاني هو الأسوأ: أخضرُ يعني «مسحنا ولم نجد» بينما الحقيقة «لم نبحث». فلا نتّكل على
    أن نتذكّر المضاعفة — نفرضها ساكنًا.

    نحصر الحروف المرصودة في `pPsSdDwWbB` (لا معنى لأيٍّ منها كهروبٍ نصّيّ)، ونستثني
    `\\n` و`\\t` و`\\u` — فهذه مقصودةٌ حرفيًّا داخل القوالب.
    """
    import re as _re
    targets = [os.path.join(ROOT, "tests", "runtime", "harness.mjs"),
               os.path.join(ROOT, "tests", "runtime", "launch.mjs"),
               os.path.join(ROOT, "tests", "runtime", "rtl.spec.mjs")]
    OPEN = _re.compile(r"(?:evaluate\(|html\s*=\s*|return\s+)`")
    # شرطةٌ **فردٌ** (عددٌ زوجيّ من الشرطات قبلها ⇒ مُضاعَفة ⇒ سليمة) يتبعها حرفُ فئة.
    BAD = _re.compile(r"(?<!\\)(?:\\\\)*\\([pPsSdDwWbB])")
    for path in targets:
        assert os.path.isfile(path), f"ملفُّ تشغيلٍ مفقود: {path} — نُقل؟ حدِّث القائمة"
        inside, offenders = False, []
        for i, line in enumerate(_read(path).split("\n"), 1):
            if not inside:
                # نفس تصحيح القالب ذي السطر الواحد المشروح في `_no_backtick_in_templates`.
                m = OPEN.search(line)
                if m and "`" not in line[m.end():]:
                    inside = True
                continue
            if _re.search(r"`\s*[);]", line) or line.strip() == "`;":
                inside = False
                continue
            if line.lstrip().startswith("//"):
                continue                      # الشرح لا يصل الصفحةَ فلا يضرّ
            for m in BAD.finditer(line):
                if m.group(0).count("\\") % 2:   # فردٌ فعلًا
                    offenders.append((i, m.group(1)))
        assert not offenders, (
            f"{os.path.basename(path)}: هروبٌ بشرطةٍ واحدة داخل قالب نصّيّ عند "
            f"{offenders} — يصل الصفحةَ حرفًا عاديًّا فيموت فرعُ الكشف صامتًا. ضاعِف الشرطة.")
