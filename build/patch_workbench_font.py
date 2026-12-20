#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""‏[AR-02] الخطُّ العربيُّ المحزوم يُحمَّل فعلًا — لا `data:` تحجبها سياسةُ الأمان.

## العطبُ ولماذا لم يُرَ سنةً كاملة

خطوةُ `shell_assets` في المنفِّذ (‏`patches/apply.py`) تحقن `@font-face` لـKawkab Mono **قبل** التحزيم، بمصدر
‏`data:` URI. والاختيارُ كان صحيحًا لمشكلتِه: `esbuild` يحلّ `url()` النسبيَّ زمنَ البناء
ولا مُحمِّلَ عنده لـ`.woff2` ⇒ «No loader is configured». لكنّ `workbench.html` يحمل
‏`font-src 'self' vscode-remote-resource: …` — **بلا `data:`**. فالمتصفّحُ يحجب الخطَّ.

وقِيس حيًّا في النسخة المشحونة، لا استُنتج:

    document.fonts ⇒ ["Kawkab Mono:error"]
    securitypolicyviolation ⇒ "font-src data"

**ولماذا لم يُرَ:** `editor.fontFamily` يبدأ بـKawkab ثمّ `Cascadia Mono`. وكانت
‏Cascadia تُصيّر العربيّةَ بعرضٍ موحّدٍ تحت Chromium 142، فبدا الأمرُ سليمًا وحارسُ
‏`TY-03` أخضر. وفي Chromium 148 (ترقية المنبع 1.126) كفّت عن ذلك، فانكشف العطبُ
الأصليُّ فجأةً كأنّه انحدارُ ترقية — وهو أقدمُ منها. أمّا `VA-02ب` فكان أحمرَ طوالَ
الوقتِ بتعليلٍ خاطئ («محدِّدُ اللغة قد يكون مات صامتًا») — والسببُ الحقيقيُّ هذا.

## لماذا رقعةٌ بعد الحزم لا توسيعُ السياسة

الطريقُ الأقصرُ كان إضافةَ `data:` إلى `font-src`. رُفض: توسيعُ سياسةِ أمانٍ في النافذة
الرئيسة ثمنٌ دائمٌ لمشكلةِ أداةِ بناءٍ مؤقّتة، والخطوطُ مُحلِّلاتٌ ثنائيّةٌ معقّدةٌ وسطحُ
هجومٍ معروف. وبعد الحزم لا `esbuild` بعدُ، فـ`url()` النسبيُّ يعمل، و`'self'` يغطّيه
أصلًا. وهذه سابقةُ `patch_xterm_bidi.py` نفسُها: ما لا يُصلَحُ في المصدرِ يُصلَحُ في المشحون.

**ومكسبٌ ثانٍ مقيس:** حذفُ الـbase64 يُنقِص `workbench.desktop.main.css` نحوَ ‏142 ك.ب.

## وما لا يُصلحه — يُقال ولا يُدَّعى

وضعُ التطوير (‏`launch.mjs`) يبقى على `data:` المحجوبة: الورقةُ هناك تُحمَّل من المصدر
بلا تحزيم. فالمشحونُ — وهو ما يصلُ المستخدم — يُصلَح، والتطويرُ يبقى ساقطًا لبقيّة
المكدّس. يُذكَر كي لا يُقرأ اختلافُ القياس بين الوضعين انحدارًا.

## ورخصتُه معه [LIC-02]

كلُّ نسخةٍ من الخطّ يضعها المرقِّع تصحبها رخصتُه ‏`kawkab-mono.OFL.txt` في المجلّد نفسِه،
تُنسخ من بجانب مصدر الخطّ. وغيابُها يوقف البناء: ‏OFL-1.1 يشترط أن تصحب الرخصةُ كلَّ نسخةٍ تُوزَّع،
فنضعها بجانب كلّ نسخةٍ ليجدها من يجد الخطّ.

الاستعمال:  python build/patch_workbench_font.py <APP_DIR>
"""
import io
import os
import re
import shutil
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# ثلاثُ أوراقٍ لا واحدة — بعددِ الأشجار التي تُشحَن: المكتبيّ، وبناءُ الخادم
# (`vscode-reh-web-*`)، والبناءُ الثابت (`vscode-web`). والعطبُ نفسُه في الثلاث —
# سياسةُ الويب `font-src 'self' blob:` لا تحوي `data:` هي الأخرى.
#
# والثالثةُ أُضيفت متأخّرة، وكان غيابُها صامتًا مرّتين: الأداةُ تخرج بـ«لا ورقةَ أنماطٍ
# محزومة»، والحارسُ في L2 كان يعدّ قواعدَ الاتّجاه في **ورقةٍ لا تحمّلها الصفحةُ
# الثابتة أصلًا** فيبقى أخضر. يُختار كلُّ موجودٍ لا أوّلُه.
CSS_CANDIDATES = (
    os.path.join("out", "vs", "workbench", "workbench.desktop.main.css"),
    os.path.join("out", "vs", "code", "browser", "workbench", "workbench.css"),
    os.path.join("out", "vs", "workbench", "workbench.web.main.internal.css"),
)
FONT_SRC_REL = os.path.join("extensions", "mihrab-welcome", "media", "kawkab-mono.woff2")
# احتياطٌ من المستودع نفسِه: البناءُ الثابت (`vscode-web`) لا يشحن `mihrab-welcome`
# (يحتاج Node) فلا نسخةَ للخطّ في شجرته — والخطُّ لازمٌ فيها كما في أختَيها.
FONT_SRC_REPO = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "patches", "fonts", "kawkab-mono.woff2")
FONT_NAME = "kawkab-mono.woff2"
WOFF2_MAGIC = b"wOF2"

# ‏[LIC-02] ورخصةُ الخطّ بجانب كلّ نسخةٍ منه: ‏OFL-1.1 (البندُ ٢) يشترط أن تصحب الرخصةُ
# وإشعارُ الحقوق كلَّ نسخةٍ تُوزَّع، والخطُّ نفسُه لا يحمل إلّا رابطَها (‏nameID 14). وقِيس الإصدارُ
# 1.143.18359 فإذا نسختاه في الحزمة بلا نصّها. فنضعها بجانب كلّ نسخةٍ ليجدها من يجد الخطّ.
# المصدرُ بجانب مصدر الخطّ: ‏`kawkab-mono.OFL.txt` في media/ الترحيب (‏build.sh يضعها)،
# أو `OFL.txt` في `patches/fonts/` حين يُؤخذ الخطُّ من المستودع.
LICENSE_NAME = "kawkab-mono.OFL.txt"
LICENSE_SOURCES = (LICENSE_NAME, "OFL.txt")
# أجزاءُ نصّ OFL-1.1 التي تُشترط، كلٌّ بتعبيره: الترويسةُ وحدَها لا تمرّ (لا شروطَ فيها ولا إخلاء)،
# ولا المتنُ وحدَه (لا سطرَ إشعارٍ في رأسه، و«Copyright Holder» في تعريفاته ليست إشعارًا).
# وسطرُ الإشعار Copyright يتبعه «(c)» أو «©» أو رقمُ السنة: هذه صيغُ خطوط OFL الشائعة، ومنها
# «Copyright 2012 Google Inc.»، ولا تطابق «Copyright Holder».
# ويقرؤها L2 من هنا (‏tests/bundle/check_injected.py)، فلا تُكتب قائمتان تتباعدان.
LICENSE_MARKS = (
    ("إشعارُ الحقوق في رأسها (سطرٌ يبدأ بـCopyright وبعده سنةٌ أو (c) أو ©)", r"(?mi)^Copyright\s*(?:\(c\)|©|\d{4})"),
    ("اسمُ الرخصة ونسختُها (SIL Open Font License, Version 1.1)", r"SIL Open Font License,? Version 1\.1"),
    ("شروطُها (PERMISSION & CONDITIONS)", r"PERMISSION & CONDITIONS"),
    ("إخلاءُ المسؤوليّة (DISCLAIMER)", r"\bDISCLAIMER\b"),
)
# ‏ما يُقال لمن يرى الفشل، لا لمن يقرأ README.
LICENSE_FIX = ("ضع نصَّ رخصة الخطّ كاملًا باسم OFL.txt في مجلّده، أو أزل MIHRAB_ARABIC_FONT ليُستعمل الخطُّ "
               "المضمَّن. والمسارُ يقبل اليوم خطوطًا بترخيص OFL-1.1 وحدها")


def license_problems(txt):
    """أجزاءُ OFL-1.1 الغائبةُ عن `txt`، بأسمائها؛ وقائمةٌ فارغةٌ لنصٍّ كامل."""
    return [name for name, rx in LICENSE_MARKS if not re.search(rx, txt)]

# المِرساة: قاعدةُ `@font-face` التي حقنتها خطوةُ shell_assets (‏patches/apply.py) قبل التحزيم، بعد التصغير
# (‏esbuild يُسقط علامتَي الاقتباس حول الاسم).
# تُطابَق بجسمها كلِّه (‏base64 طويل) لا برأسها وحدَه، فلا يُستبدَل نصفُ قاعدة.
RULE_RE = re.compile(r'@font-face\{font-family:Kawkab Mono;[^}]*\}')
NEW_RULE = ('@font-face{font-family:Kawkab Mono;font-style:normal;font-weight:400;'
            'font-display:swap;src:url(' + FONT_NAME + ') format("woff2")}')


def fail(msg):
    print("❌ " + msg, file=sys.stderr)
    sys.exit(1)


def _sheets_with_rule(app_dir):
    """كلُّ ورقةٍ في `out/` تحمل قاعدةَ Kawkab — **مسحًا لا قائمةً**.

    ‏**والقائمةُ المكتوبةُ بيدٍ تُغلِق ما عُرِف يومَ كُتِبت لا ما يجيء.** كانت
    ثلاثةَ أسماء، ثمّ قِيست ورقةٌ رابعةٌ خارجَها في الشجرة الثابتة:

        out/vs/sessions/sessions.web.main.internal.css
        @font-face{font-family:Kawkab Mono;…;src:url(data:font/woff2;base64,…)}

    وأثرُها اليومَ صفرٌ في السلوك (‏`boot.js` لا يستوردها) و≈112 ك.ب ميتةٍ في
    شجرةٍ تُنشَر. لكنّ **الصنفَ** هو [AR-02] بعينه: سياستُنا `font-src 'self'`
    بلا `data:`، فيومَ تُفتَح تلك الواجهةُ — والنواةُ تضيفها لا نحن — تُصيَّر
    عربيّتُها بلاتينيٍّ ساقطٍ **بصمت**، وتُقرأ انحدارَ ترقيةٍ وهي أقدمُ منها.
    وذاك التشخيصُ الخاطئُ عينُه كلّف سنةً في المرّة الأولى.

    والمسحُ مقصورٌ على `out/`: امتداداتُ المنبع تحمل خطوطَها ولا شأنَ لنا بها.
    """
    hits = []
    out = os.path.join(app_dir, "out")
    if not os.path.isdir(out):
        return hits
    for dp, dn, fn in os.walk(out):
        dn[:] = [d for d in dn if d != "node_modules"]
        for f in fn:
            if not f.endswith(".css"):
                continue
            p = os.path.join(dp, f)
            try:
                txt = io.open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            if RULE_RE.search(txt) or NEW_RULE in txt:
                hits.append(p)
    return sorted(hits)


def main(app_dir):
    found = _sheets_with_rule(app_dir)
    if not found:
        # ‏القائمةُ القديمةُ تبقى **أرضيّةَ تشخيصٍ** لا معيارَ انتقاء: غيابُ كلّ ورقةٍ يعني شجرةً ليست
        # ما قِيس، ووجودُها بلا قاعدةٍ يعني أنّ خطوةَ shell_assets في المنفِّذ لم تحقنها — والخطُّ شرطٌ
        # لا تحسين (غيابُه يوقف البناء قبل هذا كلّه [AR-02])، فلا يُشحَن محرّرٌ بلا خطٍّ صامتًا.
        _known = [r for r in CSS_CANDIDATES
                  if os.path.isfile(os.path.join(app_dir, r))]
        if not _known:
            fail("لا ورقةَ أنماطٍ محزومة تحت " + os.path.join(app_dir, "out") + " — والمعروفُ منها: "
                 + " · ".join(CSS_CANDIDATES))
        fail("لا قاعدةَ @font-face لـKawkab Mono في أيّ ورقةٍ تحت " + os.path.join(app_dir, "out")
             + " — والمعروفُ منها " + " · ".join(_known) + ". إمّا لم تحقنها خطوةُ shell_assets "
             "(‏patches/apply.py) في الشجرة قبل البناء — سجلُّ المنفِّذ في سجلّ البناء، و"
             "‏python patches/apply.py --dry-run أوّلًا — وإمّا تغيّر شكلُها المصغَّر عن RULE_RE [AR-02]")
    rc = 0
    for css in found:
        rc = _patch_one(css, app_dir) or rc
    return rc


def _font_source(app_dir):
    """نسخةُ الخطّ في media/ الترحيب إن وُجدت، وإلّا نسخةُ المستودع؛ وغيابُهما معًا قاتل."""
    font_src = os.path.join(app_dir, FONT_SRC_REL)
    if not os.path.isfile(font_src):
        font_src = FONT_SRC_REPO
    if not os.path.isfile(font_src):
        fail("القاعدةُ محقونةٌ ولا ملفَّ خطٍّ لنسخه: " + os.path.join(app_dir, FONT_SRC_REL) +
             " ولا " + FONT_SRC_REPO + " — لا يُترك مصدرٌ يشير إلى ملفٍّ غيرِ موجود.")
    return font_src


def _ship_license(dst_dir, font_src):
    """‏[LIC-02] ينسخ رخصةَ الخطّ من بجانب مصدره إلى `dst_dir` باسم LICENSE_NAME.

    غيابُها، أو نصٌّ ينقصه جزءٌ من LICENSE_MARKS، يوقف البناء: الخطُّ لا يُشحن بلا رخصته."""
    d = os.path.dirname(font_src)
    lic = next((os.path.join(d, n) for n in LICENSE_SOURCES if os.path.isfile(os.path.join(d, n))), None)
    if lic is None:
        fail("لا رخصةَ بجانب الخطّ (" + " أو ".join(LICENSE_SOURCES) + " في " + d + ") — "
             "‏OFL-1.1 يشترط أن تصحب الرخصةُ كلَّ نسخةٍ تُوزَّع، فلا يُشحن الخطُّ بلاها. " + LICENSE_FIX + " [LIC-02]")
    txt = io.open(lic, encoding="utf-8", errors="replace").read()
    missing = license_problems(txt)
    if missing:
        fail("رخصةُ الخطّ " + lic + " ينقصها من نصّ OFL-1.1: " + " · ".join(missing) + ". "
             + LICENSE_FIX + " [LIC-02]")
    dst = os.path.join(dst_dir, LICENSE_NAME)
    tmp = dst + ".mihrab-tmp"
    shutil.copyfile(lic, tmp)
    os.replace(tmp, dst)


def _patch_one(css, app_dir):

    src = io.open(css, encoding="utf-8", newline="").read()

    if NEW_RULE in src:
        # ‏[LIC-02] والرخصةُ تُتحقَّق هنا أيضًا: شجرةٌ وُصلت قبل أن تُنسخ الرخصةُ تبقى بلاها لو عُدّت «لا عمل».
        _ship_license(os.path.dirname(css), _font_source(app_dir))
        print("  ⏭️ الخطُّ العربيُّ موصولٌ بملفٍّ سلفًا (لا عمل غيرُ رخصته)")
        return 0

    hits = RULE_RE.findall(src)
    if len(hits) != 1:
        # الورقةُ اختيرت لأنّ فيها القاعدة (‏_sheets_with_rule)، فصفرٌ هنا أو أكثرُ من واحدة = ليست ما قِيس.
        fail("قاعدةُ @font-face وقعت " + str(len(hits)) + " مرّةً لا مرّةً واحدة — "
             "الورقةُ ليست ما قِيس. لا يُستبدَل موضعٌ لم يُقرأ.")

    font_src = _font_source(app_dir)
    with io.open(font_src, "rb") as f:
        head = f.read(4)
    if head != WOFF2_MAGIC:
        fail("ملفُّ الخطّ ليس WOFF2 سليمًا (بصمةُ الصيغة لا تطابق): " + font_src)

    # الرخصةُ أوّلًا: إن غابت توقّف المرقِّعُ قبل أن تُمسّ الورقةُ أو يُنسخ الخطّ.
    _ship_license(os.path.dirname(css), font_src)
    font_dst = os.path.join(os.path.dirname(css), FONT_NAME)
    tmp_font = font_dst + ".mihrab-tmp"
    shutil.copyfile(font_src, tmp_font)
    os.replace(tmp_font, font_dst)

    out = RULE_RE.sub(lambda _m: NEW_RULE, src, count=1)
    tmp = css + ".mihrab-tmp"
    io.open(tmp, "w", encoding="utf-8", newline="").write(out)
    os.replace(tmp, css)          # ذرّيّة: لا ورقةَ نصفَ مكتوبةٍ لو انقطع

    saved = (len(src) - len(out)) / 1024.0
    print("  ✅ الخطُّ العربيُّ المحزوم يُحمَّل من ملفٍّ مجاور (‏%s، ورخصتُه %s بجانبه) — "
          "لا data: تحجبها CSP [AR-02]؛ الورقةُ أخفُّ %.0f ك.ب" % (FONT_NAME, LICENSE_NAME, saved))
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        fail("الاستعمال: python build/patch_workbench_font.py <APP_DIR>")
    sys.exit(main(sys.argv[1]))
