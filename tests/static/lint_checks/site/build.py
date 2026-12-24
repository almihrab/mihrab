# -*- coding: utf-8 -*-
"""‏`site/build.py`، مولِّدُ موقع التوثيق: يُبنى فعلًا في الفحص، لا يُكتفى بقراءة أسماء ملفّاته [SITE-01]، ومخرَجُه خالٍ من
سكربتٍ داخليٍّ تحجبه سياسةُ الجذر [WEB-10].

الفحصان يقرآن بناءً واحدًا للموقع في مجلّدٍ مؤقّت (‏`_site_build`، ‏`MIHRAB_SITE_OUT`)، فلا يعلنان ما يقرؤه المولِّد
من `site/` في `reads`.

منقولان من نقطة الدخول [TST-04]، ويقرأ الثاني `src` سمةً بحدِّها وبقيمة، لا `data-src` ولا `src=""`. يكتشفهما L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُهما وحدَهما: ‏`python tests/static/lint_patchers.py --module site.build` (ثانية، يبني الموقعَ مرّة)،
و`--where site/build.py` يسردهما.
"""
import functools
import os
import subprocess
import sys
import tempfile

from lint_checks._framework import ROOT, _read, check


@functools.lru_cache(maxsize=None)
def _site_build(root):
    """⇒ (رمزُ الخروج، ما طبعه، {مسارُ كلّ صفحة ‎.html‎: نصُّها}) لبناءٍ واحدٍ يقرؤه الفحصان: المولِّدُ والمصدرُ لا
    يتغيّران بينهما، فالبناءُ الثاني يعيد الأوّلَ نفسَه."""
    with tempfile.TemporaryDirectory() as out:
        env = dict(os.environ, MIHRAB_SITE_OUT=out, PYTHONIOENCODING="utf-8")
        r = subprocess.run([sys.executable, "-B", os.path.join(root, "site", "build.py")], cwd=root, env=env,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        pages = {}
        for base, dirs, files in os.walk(out):
            dirs[:] = [d for d in dirs if d not in (".git", "dl")]
            for fn in files:
                if fn.endswith(".html"):
                    p = os.path.join(base, fn)
                    pages[os.path.relpath(p, out).replace(os.sep, "/")] = _read(p)
    return r.returncode, r.stdout + r.stderr, pages


# ── مولِّدُ الموقع ومخرَجُه [SITE-01 · WEB-10] (من نقطة الدخول)
@check("موقعُ التوثيق **يُبنى** [SITE-01]",
       subject="site/build.py")
def _site_actually_builds():
    """أخضرُ يقيس أسماءَ الملفّات لا يُثبِت أنّ الموقعَ يُبنى.

    الحارسُ الوحيدُ الذي كان يلمس `site/content` يقرأ **أسماءً**، فبقي أخضرَ على
    موقعٍ لا يُبنى إطلاقًا: أُدرِجت ترويسةٌ تحذيريّةٌ **فوق** كتلة `---` في أربع
    صفحات، و`site/build.py` يرفض ملفًّا بلا front-matter ⇒ خروجٌ بخطأ.

    وهذا من الصنف نفسِه الذي شُخِّص في الالتزام السابق («حارسٌ يحرس نيّةً لا أثرًا»)
    ثمّ وقعنا فيه في المجلّد المجاور. الدرسُ: **كلُّ ما يُبنى، يُبنى في الفحص** —
    وإلّا فالخضرةُ تقيس الهواء.
    """
    build = os.path.join(ROOT, "site", "build.py")
    if not os.path.isfile(build):
        return
    rc, log, _pages = _site_build(ROOT)
    assert rc == 0, (
        "‏site/build.py يخرج بـ" + str(rc) + " — الموقعُ لا يُبنى:\n       " + (log.strip().splitlines() or [""])[-1][:200])


@check("لا سكربتَ داخليًّا في مخرَج الموقع [WEB-10]",
       subject="site/build.py")
def _site_output_has_no_inline_script():
    """سياسةُ جذر الموقع `script-src 'self'` بلا `'unsafe-inline'` ولا نونس.

    فأيُّ `<script>` بلا `src` يُحجَب — **والصفحةُ تُصيَّر ‎200‎ وتبدو سليمة**. أُوقِع
    فعلًا: صفحةٌ كانت تبني جدولَ التنزيل كلَّه من سكربتٍ داخليّ،
    فصارت بعد تضييق السياسة صفحةً بعنوانٍ ونصٍّ **وبلا رابطِ تنزيلٍ واحد**، بلا
    رسالةِ خطأ ولا ‎404‎ ولا شيءٍ أحمر. والعلاجُ ما فُعل بسكربت الإقلاع [WEB-09].

    و`<script type="application/json">` مستثنًى: لا يُنفَّذ فلا تُستشار له السياسة —
    وهو آليّةُ «جُزُر البيانات» في المولِّد.
    """
    import re as _re

    # ‏`site/public/` متجاهَلٌ في git، فهو غائبٌ في CI دائمًا. والتخطّي عند غيابه
    # جعل الفحصَ يقيس صفرًا في المكان الوحيد الذي يحرس فيه — وشاهدُ التفعيل
    # أحمرَ `main` على ذلك منذ 2026-09-21. فيُقرأ المخرَجُ من بناءٍ يجريه الفحصُ نفسُه (‏`_site_build`، مشتركًا مع [SITE-01]).
    # ‏ويُبنى دائمًا لا حين يغيب: `site/public/` الباقي على جهاز المطوّر قد يكون أقدمَ من
    # المصدر، فيُقاس ما لم يعد يُنشَر.
    rc, _log, pages = _site_build(ROOT)
    assert rc == 0, (
        "‏site/build.py يخرج بـ" + str(rc) + " — لا مخرَجَ يُفحَص [WEB-10]")

    OPEN = _re.compile(r"<script\b([^>]*)>", _re.IGNORECASE)
    # السمةُ بحدِّها وبقيمة: ‏`data-src` ليست `src`، و`src=""` لا تجلب شيئًا — وكلاهما سكربتٌ داخليّ.
    SRC = _re.compile(r"""(?:^|\s)src\s*=\s*(?:"\s*[^"\s]|'\s*[^'\s]|[^"'\s>])""", _re.IGNORECASE)
    ISLAND = _re.compile(r"""(?:^|\s)type\s*=\s*["']application/json""", _re.IGNORECASE)
    bad, seen = [], 0
    for rel, text in sorted(pages.items()):
        for m in OPEN.finditer(text):
            attrs = m.group(1)
            seen += 1
            if SRC.search(attrs) or ISLAND.search(attrs):
                continue
            line = text[:m.start()].count("\n") + 1
            bad.append(f"{rel}:{line}")
    assert seen >= 5, (
        f"لم يُرَ إلّا {seen} وسمَ `script` في المخرَج — إمّا لم يُبنَ الموقعُ أو كُسِر "
        "النمط. لا يُترَك أخضرَ فارغًا [WEB-10]")
    assert not bad, (
        "سكربتٌ داخليٌّ في مخرَج الموقع — تحجبه سياسةُ الجذر فتُصيَّر الصفحةُ ‎200‎ "
        "وقد بطُل ما يبنيه:\n       " + "\n       ".join(bad[:20])
        + "\n       أخرِجه إلى `site/assets/<اسم>.js` وصِلْه بـ`src` [WEB-10 · WEB-09].")
