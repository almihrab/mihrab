# -*- coding: utf-8 -*-
"""فحوصُ مولِّد سمات محراب `extensions/mihrab-themes/gen_themes.py` وما يكتبه في themes/: مقروئيّةُ التبويبات في سمتَي
الزجاج، وشريطُ العنوان بلون القشرة، وإطارُ خانة الاختيار في السمات الأربع [RTL-9]، وطبقاتُ التحديد والبحث [THM-01]،
وشريطا السطر [THM-01c]، وألوانُ محرّر الفروق [THM-01h]، والخيارُ المفعَّل ومقبضُ التمرير [THM-01k]، ومقبضُ عرض مربّع البحث [THM-01l]، ونتيجةُ بحث الطرفيّة الحاليّة [THM-01m]،
وأقواسُ سمتَي التباين العالي [THM-01o]، وتباينُ كلّ رمزٍ وتمايزُ اللوحة واشتقاقُ القشرة منها [L0-8ب]، والسماتُ مولَّدةٌ لا مكتوبةٌ بيد وكلُّ لغةٍ تُلوَّن [TH-01].

منقولةٌ كما هي [TST-04]: الأوّلان من css_layer.py، وإطارُ الخانة من checkbox_border.py، والطبقاتُ من editor_layers.py،
فحُذفت الوحدتان (كلتاهما تحرس gen_themes.py، والمرآةُ باسم الملفّ المحروس)، وصارت سلسلتا توثيقهما تعليقًا فوق قسمَيهما،
وسقط من الطبقات تعريفا `EXT` و`NON_TEXT` المكرَّران بقيمتيهما. وفي آخر الملفّ فحصان من نقطة الدخول،
‏`_theme_contrast` و`_themes_are_generated_and_color_every_language`، ومعهما ثوابتُهما (العتبتان،
وأنواعُ التباين العالي، والفئاتُ الدلاليّة) و`_lab` و`_delta_e`، منقولةً كما هي أيضًا، إلّا شرطَي قواعد التلوين [TH-01]،
فقد صارا في `_token_rule_errors` بشهودٍ مزروعة. يكتشفها L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module extensions.mihrab_themes.gen_themes` (ثانية)،
و`--where extensions/mihrab-themes/gen_themes.py` يسردها.
"""
import importlib.util as _ilu
import itertools
import json
import os
import re
import sys

from lint_checks._contrast import AA_MIN, AA_NON_TEXT, _contrast, _mix_hex, _parse_hex, _srgb_to_lin, colors_of
from lint_checks._css import _glass_body
from lint_checks._framework import M, ROOT, check



# ── مقروئيّةُ التبويبات وشريطُ العنوان في سمتَي الزجاج (من css_layer.py)
@check("سمتا الزجاج: التبويبُ النشطُ حبّةٌ تُرى ونصُّ التبويبات مقروء",
       subject="extensions/mihrab-themes/gen_themes.py", reads=["extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "patches/mihrab-glass.css", "patches/manifest.py"])
def _glass_tabs_readable(over=None):
    """الحبّةُ النشطةُ بلون المحرّر حرفًا كانت نصًّا عائمًا لا زرًّا في الداكنة (مراجعةُ التجربة): تتميّز عن شريط
    التبويبات ‎≥1.3:1‎ ولها حافّةٌ بلون التمييز في الورقة، ونصُّها ونصُّ غيرِ النشطة ‎≥4.5:1‎."""
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    for fn in M.GLASS_THEME_FILES:
        c = colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8")))
        if over:
            c = {**c, **over[fn]}
        strip = c["editor.background"]
        active = c["modernEditorTab.activeBackground"]
        assert _contrast(active, strip) >= 1.3, f"{fn}: الحبّةُ النشطة {active} لا تتميّز عن {strip}"
        for fg, bg in (("modernEditorTab.activeForeground", active), ("tab.inactiveForeground", strip)):
            r = _contrast(c[fg], bg)
            assert r >= AA_MIN, f"{fn}: {fg} = {c[fg]} فوق {bg} تباينه {r:.2f}:1 < {AA_MIN}:1"
    body = _glass_body()
    assert re.search(r"\.tab\.active\s*\{[^}]*box-shadow\s*:\s*inset 0 0 0 1px var\(--mihrab-glass-accent-edge\)", body), (
        "الحبّةُ النشطةُ بلا حافّةٍ بلون التمييز في الورقة")
    # والحافّةُ مؤشّرُ حالةٍ غيرُ نصّيّ: ‎≥3:1‎ مع الحبّة ومع الصفّ المحدَّد (WCAG 1.4.11 — مراجعةُ الاختبارات).
    edge = re.search(r"--mihrab-glass-accent-edge\s*:\s*([^;]+);", body).group(1).strip()
    m = re.fullmatch(r"color-mix\(in srgb, var\(--vscode-focusBorder\) (\d+)%, transparent\)", edge)
    assert edge == "var(--vscode-focusBorder)" or m, f"حافّةُ الحالة ليست من لون التمييز: {edge}"
    alpha = 1.0 if not m else int(m.group(1)) / 100
    for fn in M.GLASS_THEME_FILES:
        c = colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8")))
        if over:
            c = {**c, **over[fn]}
        for under in ("modernEditorTab.activeBackground", "list.inactiveSelectionBackground"):
            r = _contrast(_mix_hex(c["focusBorder"], c[under], alpha), c[under])
            assert r >= AA_NON_TEXT, f"{fn}: حافّةُ الحالة فوق {under} تباينها {r:.2f}:1 < {AA_NON_TEXT}:1"


@check("سمتا الزجاج: شريطُ العنوان بلون القشرة نفسِه ونصُّه مقروء — لا شريطٌ بلونين حين يغيب الزجاج",
       subject="extensions/mihrab-themes/gen_themes.py", reads=["extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "patches/manifest.py"])
def _titlebar_matches_shell():
    """المنبعُ يلوّن عنصرَ الشريط بـ`titleBar.*Background` والقشرةَ بلونٍ منفصل (‏titlebarPart.ts)، وأزرارُ
    النافذة الأصليّة تأخذ لونَ الشريط. فإن اختلفا رأى من أطفأ الزجاجَ شريطًا بلونين وكتلةً تحت الأزرار
    (مراجعةُ الشيفرة)."""
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    for fn in M.GLASS_THEME_FILES:
        c = colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8")))
        for bar, shell in (("titleBar.activeBackground", "modernUI.shellBackground"),
                           ("titleBar.inactiveBackground", "modernUI.inactiveShellBackground")):
            assert c.get(bar, "").upper() == c.get(shell, "").upper(), (
                f"{fn}: {bar} = {c.get(bar)} ≠ {shell} = {c.get(shell)} — عدِّلهما معًا في extensions/mihrab-themes/gen_themes.py")
        # ونصُّ الشريط ‎≥4.5:1‎ فوقه نشطًا وغيرَ نشط: تعميقُ الشريط إلى لون القشرة أنزل نصَّ النافذة غيرِ النشطة
        # في الفاتحة إلى ‎3.05:1‎ (مراجعةُ الشيفرة) — والقرارُ ألّا يُستثنى غيرُ النشط.
        for fg, bg in (("titleBar.activeForeground", "titleBar.activeBackground"),
                       ("titleBar.inactiveForeground", "titleBar.inactiveBackground")):
            r = _contrast(c[fg], c[bg])
            assert r >= AA_MIN, f"{fn}: {fg} = {c[fg]} فوق {c[bg]} تباينه {r:.2f}:1 < {AA_MIN}:1"


# ── إطارُ خانة الاختيار [RTL-9] (من checkbox_border.py)
# [RTL-9] إطارُ خانة الاختيار يُرى في سمات محراب الأربع: على الحوار وعلى خلفيّة الخانة نفسها.
#
# الخانةُ («تذكّر قراري» في سؤال الثقة، وخاناتُ الإعدادات) لا يرسم حدَّها إلّا ‏`checkbox.border`، وافتراضُه في المنبع
# إطارُ القائمة المنسدلة، وافتراضُ هذا في السمة الداكنة خلفيّةُ القائمة. وسمةُ محراب الداكنة تجعل خلفيّةَ القائمة
# لونَ الحوار، فغابت الخانةُ عن صورة رحلة فتح الحديث. فالحارسُ يتبع سلسلةَ الافتراض كما في المنبع (عقودٌ في L1)،
# ويقيس اللونَ الفعليَّ على خلفيّة الحوار (‏editorWidget.background) وعلى خلفيّة الخانة (‏checkbox.background ⇐ القائمة).
EXT = "extensions/mihrab-themes"
NON_TEXT = 3.0  # ‏WCAG 1.4.11: حدُّ عنصر تحكّم
# افتراضاتُ المنبع (‏inputColors.ts، ‏editorColors.ts، ‏baseColors.ts) بنوع السمة: لونٌ أو مفتاحٌ آخر يُتبَع.
DEFAULTS = {
    "checkbox.border": dict.fromkeys(("dark", "light", "hcDark", "hcLight"), "dropdown.border"),
    "dropdown.border": {"dark": "dropdown.background", "light": "#CECECE", "hcDark": "contrastBorder", "hcLight": "contrastBorder"},
    "checkbox.background": dict.fromkeys(("dark", "light", "hcDark", "hcLight"), "dropdown.background"),
    "dropdown.background": {"dark": "#3C3C3C", "light": "#FFFFFF", "hcDark": "#000000", "hcLight": "#FFFFFF"},
    "editorWidget.background": {"dark": "#252526", "light": "#F3F3F3", "hcDark": "#0C141F", "hcLight": "#FFFFFF"},
    "contrastBorder": {"hcDark": "#6FC3DF", "hcLight": "#0F4A85"},
}


def _kind(ui):
    return {"vs-dark": "dark", "vs": "light", "hc-black": "hcDark", "hc-light": "hcLight"}[ui]


def _resolve(colors, key, kind, seen=()):
    if key in colors:
        return colors[key][:7]
    nxt = DEFAULTS.get(key, {}).get(kind)
    assert nxt and key not in seen, f"لا لونَ ولا افتراضَ معروفًا لـ{key} في سمة {kind}"
    return nxt if nxt.startswith("#") else _resolve(colors, nxt, kind, seen + (key,))


def _weak(colors, kind):
    """ما يقلّ تباينُه عن ‎3:1‎: [(الخلفيّة، التباين)]."""
    border = _resolve(colors, "checkbox.border", kind)
    out = []
    for ground in ("editorWidget.background", "checkbox.background"):
        c = round(_contrast(border, _resolve(colors, ground, kind)), 2)
        if c < NON_TEXT:
            out.append((ground, c))
    return out


@check("سماتُ محراب: إطارُ خانة الاختيار يُرى على الحوار وعلى خلفيّتها [RTL-9]",
       subject="extensions/mihrab-themes/gen_themes.py",
       reads=["extensions/mihrab-themes/themes", "extensions/mihrab-themes/package.json"])
def _checkbox_border_visible():
    ext = os.path.join(ROOT, *EXT.split("/"))
    themes = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))["contributes"]["themes"]
    assert len(themes) == 4, f"{EXT}/package.json يعلن {len(themes)} سمات لا أربعًا — حدِّث الحارس"
    errs = []
    for t in themes:
        colors = json.load(open(os.path.join(ext, *t["path"].lstrip("./").split("/")), encoding="utf-8"))["colors"]
        kind = _kind(t["uiTheme"])
        errs += [f"{t['path']}: إطارُ الخانة على {g} {c}:1" for g, c in _weak(colors, kind)]
        # شاهد: بلا مفتاح السمة يرجع الافتراضُ، وفي الداكنة هو لونُ الحوار نفسه — الحارسُ يراه.
        if kind == "dark":
            bare = {k: v for k, v in colors.items() if k != "checkbox.border"}
            assert _weak(bare, kind), f"{t['path']}: الحارسُ لا يرى غيابَ الخانة بلا ‏checkbox.border"
    assert not errs, " · ".join(errs) + f" — الحدُّ {NON_TEXT}:1؛ عيِّن checkbox.border في extensions/mihrab-themes/gen_themes.py"


# ── طبقاتُ التحديد والبحث [THM-01] (من editor_layers.py)
# [THM-01] طبقاتُ التحديد والبحث فوق محرّر سمتَي محراب: تُرى، والكودُ فوقها يُقرأ.
#
# كلُّ طبقةٍ تحت النصّ تُضعف الكودَ فوقها بقدر ما تُرى، فلكلّ طبقةٍ حدّان معًا: فرقُها عن المحرّر (وعن السطر الحاليّ
# إن ظهرت وليس في المحرّر تحديد) وأضعفُ لون كودٍ فوقها. والحدُّ هو الأعلى من حدّ الخطّة وقيمةِ السمة المقيسة ناقصَ
# هامشٍ صغير، فتغييرٌ يُضعف طبقةً يحمرّ هنا ويقول أيَّ حدٍّ سقط.
#
# الشفّافُ (‏#RRGGBBAA) يُدمج فوق ما تحته كما يفعل المتصفّح: قناةً قناة في sRGB، ثمّ تقريبٌ إلى بايت (‏round في
# Python؛ يبتعد عن المتصفّح ‎±1‎ في القناة، أي نحو ‎0.01‎ من التباين — وكلُّ هامشٍ هنا أوسع). والتحديدُ يُقاس على المحرّر
# وحده: السطرُ الحاليّ لا يُرسَم في المتن ما دام في المحرّر تحديدٌ غيرُ فارغ (‏currentLineHighlight.ts — عقدٌ في L1).
#
# والحدودُ للمحرّر المركَّز: تكراراتُ التحديد تُرسَم بنصف شفافيّتها حين يفقد المحرّرُ التركيز (‏highlightDecorations.ts —
# عقدٌ في L1)، وذاك خفوتٌ مقصودٌ في المنبع.
#
# ‏[THM-01d] والطبقاتُ حين تجتمع على النصّ نفسه تُقاس بترتيب رسمها في المنبع، من بياناتٍ لا من صيغة:
# ‏tests/static/editor_layer_stacks.json (ويقرؤها اختبارُ أداة لون المحرّر ‏extensions/mihrab-welcome/accent-color.test.js فيقيس طبقاتِها على التراكبات نفسِها). والمحرّرُ يرسم الزخارفَ فوق التحديد
# ولا يضع تكرارَ التحديد عليه: فتراكبٌ يخالف ذلك في البيانات يرفضه الحارس، وتراكبٌ يرسمه المحرّرُ وليس فيها يطلبه.
# وسماتُ التباين العالي لا تُقاس هنا: لها حارسُها ومفتاحُ ‏selectionForeground.
THEMES = {"dark": "themes/mihrab-dark-color-theme.json", "light": "themes/mihrab-light-color-theme.json"}

SELECTION = "editor.selectionBackground"
INACTIVE = "editor.inactiveSelectionBackground"
OCCURRENCES = ("editor.selectionHighlightBackground", "editor.wordHighlightBackground",
               "editor.wordHighlightTextBackground", "editor.wordHighlightStrongBackground")
OTHER_MATCHES = "editor.findMatchHighlightBackground"
# ‏OCCURRENCES[0] تكرارُ التحديد، والبقيّةُ أنواعُ تظليل الكلمة؛ والتكرارُ لا يقع على السطر الحاليّ (لا يُرسَم بلا تحديد).
# (أدنى فرقٍ عن المحرّر، أدنى فرقٍ عن السطر الحاليّ أو None، أدنى كودٍ فوقها). والقيمةُ المقيسةُ يومَ وُضع الحدّ في
# التعليق (المحرّر · السطر الحاليّ · الكود)، وحدُّ الخطّة بين قوسين حيث يغلب.
FLOORS = {
    "dark": {
        SELECTION: (1.60, None, 2.75),      # 1.66 · — · 2.84
        INACTIVE: (1.30, None, 3.40),       # 1.34 · — · 3.52
        OCCURRENCES[:1]: (1.17, None, 3.40),  # 1.21 · — · 3.49
        OCCURRENCES[1:]: (1.17, 1.17, 3.40),  # 1.21 · 1.21 · 3.49
        OTHER_MATCHES: (1.30, 1.30, 3.00),  # 1.36 · 1.39 · 3.05 (الخطّة 3.0)
    },
    "light": {
        SELECTION: (1.35, None, 3.35),      # 1.39 · — · 3.42 (الخطّة 3.35)
        INACTIVE: (1.18, None, 3.85),       # 1.21 · — · 3.93
        OCCURRENCES[:1]: (1.15, None, 3.60),  # 1.17 · — · 3.70 (الخطّة 1.15)
        OCCURRENCES[1:]: (1.15, 1.15, 3.60),  # 1.17 · 1.16 · 3.70 (الخطّة 1.15)
        OTHER_MATCHES: (1.30, 1.25, 3.30),  # 1.31 · 1.27 · 3.40 (الخطّة 1.30 · 1.25)
    },
}
# التحديدُ النشطُ يتميّز عن غير النشط وعن التكرارات (الداكنة 1.24 و1.37؛ الفاتحة 1.15 و1.19). حدُّ الخطّة.
# وفي الداكنة تضمنه حدودُ الطبقات وحدها (بحثٌ عشوائيٌّ في الألوان الشفّافة لم يُسقطه)؛ في الفاتحة تبلغه طفرتان.
APART = 1.15
# ‏[THM-01d] التراكباتُ الواقعيّة: من البيانات المشتركة (انظر رأسَ هذا القسم).
STACKS_FILE = "tests/static/editor_layer_stacks.json"
LINE = "line"
MANY = "many:"
# أقصى بُعدٍ بين ‏measured والقياس (تقريبٌ إلى رقمين)، وما يُقبل من هامش الحدّ دون المقيس: بين 0.05 و0.10 لكلّ تراكب.
# (والبياناتُ تضع 0.10، و0.05 للاستثناءات المسمّاة ولكلّ تراكبٍ فيه شريطُ سطر: أضيقُ الحدود، فلا تسوء قبل رفعها —
# اختيارٌ لا يفرضه الحارس، وأداةُ لون المحرّر تطابقه.)
# حدٌّ أوسعُ لا يحرس شيئًا، وأضيقُ يحمرّ بفرق تقريب.
MEASURED_TOLERANCE = 0.01
MIN_MARGIN, MAX_MARGIN = 0.05, 0.10
# ‏[THM-01c] شريطا السطر: نطاقُ البحث في التحديد (‏findScope) وشريطُ السطر الذي يُنتقل إليه (‏rangeHighlight). تكتبهما سمتانا
# ‏[THM-01c-2] (في ‏REQUIRED)، ولونُ المنبع (‏`upstream` في ملفّ البيانات، ويطابقه هذا الحارسُ بملفّات المنبع في اللقطة) مرجعٌ
# لا يسوء عنه الكودُ فوقهما إلّا بقدر (‏_line_bands).
FIND_SCOPE = "editor.findRangeHighlightBackground"
RANGE = "editor.rangeHighlightBackground"
# صنفُ كلّ مفتاح، ومرتبةُ رسمه من المنبع (عقودٌ في L1): السطرُ الحاليّ والتحديدان قاعدةٌ واحدة (0)؛ ثمّ ما هو كاملُ السطر
# قبل الزخارف العاديّة كلّها، وبينهما باسم الصنف (‏findScope ‏0.1 ثمّ rangeHighlight ‏0.2؛ وكلاهما بلا zIndex)؛ ثمّ تكرارُ
# التحديد (1)، ثمّ تظليلُ الكلمة (2)، ثمّ بقيّةُ النتائج (3، ‏zIndex 10) — إلّا فوق ألف نتيجة (‏`many:`) فتفقد zIndex وتنزل
# باسم صنفها (‏findMatch) تحت التكرار وتظليل الكلمة (0.5)، وتبقى فوق الشريطين (عاديّةٌ لا كاملةُ السطر).
_CLASS = {LINE: "line", SELECTION: "sel", INACTIVE: "ina", FIND_SCOPE: "scope", RANGE: "range", OCCURRENCES[0]: "occ",
          **{k: "word" for k in OCCURRENCES[1:]}, OTHER_MATCHES: "other"}
_RANK = {"line": 0, "sel": 0, "ina": 0, "scope": 0.1, "range": 0.2, "occ": 1, "word": 2, "other": 3}
_KEYS = {"line": [LINE], "sel": [SELECTION], "ina": [INACTIVE], "scope": [FIND_SCOPE], "range": [RANGE],
         "occ": [OCCURRENCES[0]], "word": list(OCCURRENCES[1:]), "other": [OTHER_MATCHES]}
# ما لا يُقاس وحدَه في ‏FLOORS (شروطُه في ‏_line_bands): فيُطلب وحدَه في البيانات، فوق المحرّر وفوق السطر الحاليّ.
_ALONE = ("scope", "range")
# ملفّا المنبع (في لقطة L1، فيُقرآن في CI) اللذان يسجّلان افتراضَ الشريطين، وعليهما عقدٌ في L1.
_UPSTREAM_DEFAULTS = {RANGE: "src/vs/editor/common/core/editorColorRegistry.ts",
                      FIND_SCOPE: "src/vs/platform/theme/common/colors/editorColors.ts"}


def _upstream_default_errors(upstream):
    """أخطاءُ ‏`upstream` في ملفّ البيانات أمام ما يسجّله المنبعُ في اللقطة: لونُ كلّ شريطٍ في السمتين حرفًا (بلا اعتبارٍ لحالة
    الحروف). لونٌ قديمٌ هنا كان يقيس الكودَ فوق ما لا يُرسَم."""
    errs = []
    if set(upstream) != set(_UPSTREAM_DEFAULTS):
        errs.append(f"مفاتيحُ upstream في {STACKS_FILE} هي {sorted(upstream)} والمنبعُ يسجّل {sorted(_UPSTREAM_DEFAULTS)} — "
                    "اجعلها مفتاحًا لكلّ شريط")
    for k, rel in _UPSTREAM_DEFAULTS.items():
        with open(os.path.join(ROOT, "tests", "apply", "snapshot", *rel.split("/")), encoding="utf-8") as f:
            src = f.read()
        m = re.search(r"registerColor\('%s',\s*\{ dark: '(#[0-9a-fA-F]+)', light: '(#[0-9a-fA-F]+)'" % re.escape(k), src)
        if not m:
            errs.append(f"tests/apply/snapshot/{rel}: لا يُقرأ افتراضُ {k} — تغيّرت صيغةُ تسجيله؛ "
                        "حدِّث التعبيرَ في ‏_upstream_default_errors")
            continue
        want = {"dark": m.group(1).upper(), "light": m.group(2).upper()}
        if {t: str(v).upper() for t, v in (upstream.get(k) or {}).items()} != want:
            errs.append(f"‏upstream.{k} = {upstream.get(k)} والمنبعُ {want} (tests/apply/snapshot/{rel}) — حدِّث upstream في {STACKS_FILE} "
                        "وأعد قياسَ حدود التراكبات")
    return errs


def _classes(stack):
    """أصنافُ مواضع التراكب من الأسفل، أو سببٌ (نصّ) يمنع قراءتها."""
    out = []
    for alts in stack["layers"]:
        unknown = [k for k in alts if k not in _CLASS]
        if unknown:
            return f"مفتاحٌ ليس طبقةً معروفة: {', '.join(unknown)}"
        cls = {_CLASS[k] for k in alts}
        if len(cls) != 1:
            return f"بدائلُ موضعٍ واحدٍ من طبقاتٍ مختلفة: {alts} ⇒ {sorted(cls)}"
        cls = cls.pop()
        if sorted(alts) != sorted(_KEYS[cls]):
            return f"الموضعُ يحمل بعضَ بدائله: {alts} — والمطلوب {_KEYS[cls]}"
        out.append(cls)
    return out


def _drawable(stack):
    """سببُ أنّ المحرّرَ لا يرسم التراكب، أو None. ‏`stack["layers"]`: مواضعُ من الأسفل، كلٌّ قائمةُ بدائل؛ و`id` يبدأ
    بـ‏`many:` فوق ألف نتيجة."""
    classes = _classes(stack)
    if isinstance(classes, str):
        return classes
    many = stack["id"].startswith(MANY)
    if many and "other" not in classes:
        return "‏many: بلا بقيّة النتائج — وهي وحدَها تتغيّر فوق ألف نتيجة"
    layers = [c for c in classes if c != "line"]
    if len(layers) < 2 and not (len(layers) == 1 and layers[0] in _ALONE):
        return "طبقةٌ واحدة (والسطرُ الحاليّ أرضٌ لا طبقة) — تُقاس في ‏FLOORS"
    ranks = [0.5 if c == "other" and many else _RANK[c] for c in classes]
    if ranks != sorted(ranks) or len(set(ranks)) != len(ranks):
        return (f"ليست بترتيب الرسم: مراتبُها {ranks}، والمطلوبُ تصاعدٌ بلا تكرار — السطرُ والتحديدان 0 (قاعدةٌ واحدة)، "
                "نطاقُ البحث 0.1، شريطُ السطر 0.2، تكرارُ التحديد 1، تظليلُ الكلمة 2، بقيّةُ النتائج 3 (و0.5 في ‏many:)")
    if ranks[0] == 0 and "occ" in classes:
        return "تكرارُ التحديد لا يُرسَم على التحديد ولا على السطر الحاليّ"
    return None


def _every_drawable():
    """كلُّ تراكبٍ يرسمه المحرّر ‏{(أصناف, many)}: يولَّد من القاعدة نفسِها ليُطلب كلٌّ منه في البيانات. و`many:` لا يُعَدّ إلّا
    حين تكون بقيّةُ النتائج تحت شيء — وإلّا فهو نظيرُه بلا ‏many:."""
    out = set()
    for base, mid, top, many in itertools.product((None, "line", "sel", "ina"), itertools.product((False, True), repeat=2),
                                                  itertools.product((False, True), repeat=3), (False, True)):
        cls = [c for c, on in zip(("occ", "word", "other"), top) if on]
        if many:
            if "other" not in cls or cls == ["other"]:
                continue
            cls = ["other"] + [c for c in cls if c != "other"]
        cls = ([base] if base else []) + [c for c, on in zip(_ALONE, mid) if on] + cls
        st = {"id": (MANY if many else "") + "+".join(cls), "layers": [_KEYS[c] for c in cls]}
        if _drawable(st) is None:
            out.add((tuple(cls), many))
    return out


@check("شريطا السطر (‏rangeHighlight وfindScope) في المنبع كاملا السطر، فيُرسَمان تحت الزخارف كلّها [THM-01c]",
       subject="extensions/mihrab-themes/gen_themes.py",
       reads=["tests/apply/snapshot/range_classes.json", "tests/apply/vscodium_tree.py", "upstream.json"])
def _range_classes_whole_line():
    """جردُ اللقطة (يكتبه refresh_snapshot من المنبع؛ ويعيد L1 حسابَه بمنبعٍ محضَّر): كلُّ زخرفةٍ بالصنفين كاملةُ السطر إلّا
    الاستثناءَ المسمّى، وبلا zIndex، ولا ذكرَ لهما لا يقرؤه المحلِّل، ولا مستدعيَ لـhighlightRange يذكر isWholeLine — وعليه
    يرتّبهما حارسُ الطبقات. وإيداعُه إيداعُ المنبع المثبَّت."""
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = _ilu.spec_from_file_location("_mihrab_vscodium_tree", os.path.join(ROOT, "tests", "apply", "vscodium_tree.py"))
        VT = _ilu.module_from_spec(spec)
        spec.loader.exec_module(VT)
    finally:
        sys.dont_write_bytecode = _dwb
    path = os.path.join(ROOT, "tests", "apply", "snapshot", VT.RANGE_INVENTORY)
    assert os.path.isfile(path), f"لا {VT.RANGE_INVENTORY} في اللقطة — شغّل tests/apply/refresh_snapshot.py"
    with open(path, encoding="utf-8") as f:
        inv = json.load(f)
    with open(os.path.join(ROOT, "upstream.json"), encoding="utf-8") as f:
        pin = json.load(f).get("vscode", {}).get("commit")
    errs = VT.range_class_selftest() + ["جردُ اللقطة: " + e for e in VT.range_class_errors(inv)]
    if inv.get("vscode_commit") != pin:
        errs.append(f"جردُ اللقطة من إيداع VS Code {inv.get('vscode_commit')} لا المثبَّت {pin} — حدِّثه: "
                    "python tests/apply/refresh_snapshot.py")
    assert not errs, " · ".join(errs)


CURRENT_APART = 1.15
# مفاتيحُ شفّافةٌ وجوبًا: ما تحتها نصٌّ أو علاماتٌ أخرى. (وأداةُ لون المحرّر في THM-01b تعدّ ما كتبه المستخدمُ من الطبقات له بوجوده لا بقيمته، إلّا مع حالةٍ لا تعرف الطبقات: مجموعةٌ كلُّها بما نكتبه حرفًا لمحرّر الملفّ وليس فيها مفتاحٌ لا نكتبه، مع بصمة ذلك المحرّر — ‏layersFor حتميّة — فهي لنا.)
TRANSLUCENT = (SELECTION, INACTIVE, *OCCURRENCES, OTHER_MATCHES,
               "minimap.findMatchHighlight", "editorOverviewRuler.findMatchForeground",
               "minimap.selectionOccurrenceHighlight", "editorOverviewRuler.selectionHighlightForeground",
               "editorOverviewRuler.wordHighlightForeground", "editorOverviewRuler.wordHighlightStrongForeground",
               "terminal.selectionBackground",
               "terminal.findMatchHighlightBackground", RANGE, FIND_SCOPE)
# علاماتُ الخريطة المصغّرة والمسطرة: ‎≥3:1‎ مع المحرّر، وعلامةُ البحث أقوى من علامات التكرارات.
FIND_MARKS = ("minimap.findMatchHighlight", "editorOverviewRuler.findMatchForeground")
OCCURRENCE_MARKS = ("minimap.selectionOccurrenceHighlight", "editorOverviewRuler.selectionHighlightForeground",
                    "editorOverviewRuler.wordHighlightForeground", "editorOverviewRuler.wordHighlightStrongForeground")
# ‏[THM-01f] تطابقُ القوس: مربّعٌ على القوس وقرينه حين يقف المؤشّرُ عند قوس، فوق التحديد وتحت بقيّة الزخارف (عقدٌ في L1).
# تعبئتُه شفّافة (‏#00000000، قرارُ المالك 2026-12-22): كانت في الداكنة لونَ التحديد نفسَه فبدا القوسُ محدَّدًا، وفي الفاتحة
# تقارب تعبئةَ التكرارات. فإن عادت مرئيّةً فبُعدُها ‏ΔE ≥ BRACKET_FILL_DE عن المحرّر والتحديد والتكرارات فوقه. والإطارُ وحده
# يُري القوسين: ‎≥3:1‎ فوق المحرّر والسطر الحاليّ والتحديد.
BRACKET_FILL, BRACKET_BORDER = "editorBracketMatch.background", "editorBracketMatch.border"
BRACKET_FILL_DE = 5.0
# ‏[THM-01n] ألوانُ أزواج الأقواس بعمق التداخل، والقوسُ الخاطئ: تكتبها السمتان، فلا يعود افتراضُ المنبع (أخضرُه في الفاتحة
# ‏3.45:1، وأحمرُه 3.11 في السمتين). تُقاس مع ألوان الكود فوق كلّ طبقةٍ وتراكب (‏_code_colors)، فلا ينزل قوسٌ تحت حدّ الكود فيها
# (والخاطئُ فيها احتياطٌ: شرطُه على السطر الحاليّ أشدُّ اليوم).
# والمستوياتُ الرابعُ إلى السادس شفّافةٌ في المنبع فلا تُرسم، ولا تكتبها السمة.
BRACKET_PAIRS = tuple(f"editorBracketHighlight.foreground{i}" for i in (1, 2, 3))
BRACKET_BAD = "editorBracketHighlight.unexpectedBracket.foreground"
# وتمايزُها بعضِها عن بعض، والخاطئِ عنها، ‏ΔE76: المقيس 54.7 في الفاتحة و59.0 في الداكنة.
BRACKET_APART = 50.0
# وفوق تعبئة التطابق، على (المحرّر، السطر الحاليّ، التحديد)، حدٌّ لها أعلى من أضعف الكود. المقيس: الداكنة 6.00 · 5.38 · 3.61؛
# الفاتحة 6.24 · 5.64 · 4.48 — والحدُّ دونه بنحو 0.05 (من القيمة غير المقرَّبة) فلا يسوء صامتًا، ولا يبعد عنه أكثرَ من ‏MAX_MARGIN.
# وما دامت التعبئةُ شفّافة فحدّا السطر والتحديد تابعان لحدّ المحرّر (النسبةُ بين تباينَي اللون الواحد على الأرضيّتين ثابتة)، فلا
# تُسقط أحدَهما طفرةٌ وحده؛ ويصيران مستقلَّين إن عادت التعبئةُ مرئيّةً أو تغيّر لونُ السطر أو التحديد.
BRACKET_GLYPH_MIN = {"dark": (5.94, 5.33, 3.55), "light": (6.19, 5.59, 4.42)}
REQUIRED = (*TRANSLUCENT, "editor.findMatchBackground", "editor.findMatchBorder", "editor.findMatchHighlightForeground",
            "editor.wordHighlightStrongBorder", BRACKET_FILL, BRACKET_BORDER, *BRACKET_PAIRS, BRACKET_BAD,
            "terminal.findMatchBackground", "terminal.findMatchBorder")
# أدنى فرقٍ لبقيّة النتائج في الطرفيّة عن خلفيّتها (المقيس: 1.36 · 1.31).
TERMINAL_OTHER = {"dark": 1.30, "light": 1.28}
# ‏[THM-01m] النتيجةُ الحاليّةُ في الطرفيّة مُصمَتةٌ كما تُرسم. (نصُّ الطرفيّة فوقها **قبل** تصحيح ‏minimumContrastRatio، لونُها عن
# الخلفيّة، لونُها عن بقيّة النتائج). المقيس: ‎4.16 · 3.04 · 2.23‎ في الداكنة، و‎3.78 · 2.27 · 1.74‎ في الفاتحة.
TERMINAL_CURRENT = {"dark": (4.00, 3.00, 2.10), "light": (3.70, 2.20, 1.65)}


def _rgba(h):
    """‏(r,g,b) والشفافيّةُ ‎0–1‎ من ‏#RRGGBB أو ‏#RRGGBBAA."""
    h = h.lstrip("#")
    assert len(h) in (6, 8), f"لونٌ ليس ‏#RRGGBB ولا ‏#RRGGBBAA: #{h}"
    return _parse_hex(h[:6]), (int(h[6:], 16) / 255 if len(h) == 8 else 1.0)


def _over(color, below):
    """اللونُ فوق ما تحته كما يرسمه المتصفّح: ‏sRGB قناةً قناة، ثمّ بايت."""
    (c, a), b = _rgba(color), _parse_hex(below.lstrip("#"))
    return "#" + "".join(f"{round(x * a + y * (1 - a)):02X}" for x, y in zip(c, b))


def _code_colors(td):
    """كلُّ لونٍ يُكتب به كودٌ فوق المحرّر: نصُّه وألوانُ الأقواس والصياغة والدلالة."""
    out = {td["colors"][k] for k in ("editor.foreground", *BRACKET_PAIRS, BRACKET_BAD)}
    for rule in td.get("tokenColors", []):
        fg = (rule.get("settings") or {}).get("foreground")
        if fg:
            out.add(fg)
    for v in (td.get("semanticTokenColors") or {}).values():
        fg = v.get("foreground") if isinstance(v, dict) else v
        if isinstance(fg, str):
            out.add(fg)
    return sorted(out)


def _brackets_told_apart(name, c, apart):
    """ألوانُ أزواج الأقواس والقوسِ الخاطئ في سمة: لا مفتاحَ لا يقيسه أحد، وبلا شفافيّة، وبين كلّ لونين ‏ΔE ≥ ‏`apart`."""
    # القياسُ على ألوانٍ بلا شفافيّة (‏_weakest)، فيُرفض الشفّافُ هنا برسالةٍ تسمّي مفتاحَه.
    brackets = sorted(k for k in c if k.startswith("editorBracketHighlight."))
    extra = [k for k in brackets if k not in (*BRACKET_PAIRS, BRACKET_BAD)]
    assert not extra, (f"[{name}] ‏{', '.join(extra)}: لونُ قوسٍ لا يقيسه أحد — أضِفه إلى BRACKET_PAIRS في "
                       "tests/static/lint_checks/extensions/mihrab_themes/gen_themes.py، أو احذفه من extensions/mihrab-themes/gen_themes.py")
    for k in brackets:
        assert len(c[k].lstrip("#")) == 6, f"[{name}] ‏{k} = {c[k]} ليس ‏#RRGGBB — اكتب لونَ القوس بلا شفافيّة في extensions/mihrab-themes/gen_themes.py"
    for (k1, k2) in itertools.combinations(brackets, 2):
        d = _delta_e(c[k1], c[k2])
        assert d >= apart, (f"[{name}] ‏{k1} = {c[k1]} و{k2} = {c[k2]} يتقاربان: ΔE {d:.1f} < {apart} — "
                            "لا يُعرف مستوى القوس، أو لا يُعرف الخاطئُ منها؛ باعِدهما في extensions/mihrab-themes/gen_themes.py")


def _named(c, by):
    """اللونُ في رسالة الخطأ، ومعه مفتاحُه إن كان لونَ قوس: علاجُه لونُ القوس لا الطبقة."""
    keys = [k for k in (*BRACKET_PAIRS, BRACKET_BAD) if c[k] == by]
    return f"{by} (لونُ ‏{keys[0]}: أوضِحه هو أوّلًا)" if keys else by


def _weakest(code, ground):
    return min((_contrast(c[:7], ground), c) for c in code)


def _stack_worst(st, colors, ed, lh, code):
    """أضعفُ كودٍ فوق تراكبٍ من البيانات بألوان ‏`colors`، على كلّ بدائل مواضعه: ‏(التباين، اللون، البدائل)."""
    worst = None
    for combo in itertools.product(*st["layers"]):
        ground = ed
        for k in combo:
            ground = lh if k == LINE else _over(colors[k], ground)
        w, by = _weakest(code, ground)
        if worst is None or w < worst[0]:
            worst = (w, by, combo)
    return worst


@check("سمتا محراب: طبقاتُ التحديد والبحث تُرى والكودُ فوقها يُقرأ [THM-01]",
       subject="extensions/mihrab-themes/gen_themes.py",
       reads=["extensions/mihrab-themes/themes", "extensions/mihrab-themes/package.json", STACKS_FILE,
              *("tests/apply/snapshot/" + rel for rel in _UPSTREAM_DEFAULTS.values())])
def _editor_layers():
    ext = os.path.join(ROOT, *EXT.split("/"))
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    # شاهدُ العدّ: كلُّ سمةٍ غيرِ عالية التباين تعلنها الحزمة تُقاس هنا، ولا سمةَ تُقاس لا تعلنها — سمةٌ جديدةٌ أو
    # أُعيدت تسميتُها كانت ستسقط من القياس بصمت.
    regular = {t["path"].lstrip("./") for t in pkg["contributes"]["themes"] if not t.get("uiTheme", "").startswith("hc")}
    assert regular == set(THEMES.values()), (
        f"سماتُ الحزمة غيرُ عالية التباين {sorted(regular)} ليست ما يقيسه الحارس {sorted(THEMES.values())} — "
        "حدِّث THEMES وFLOORS في tests/static/lint_checks/extensions/mihrab_themes/gen_themes.py")
    data = json.load(open(os.path.join(ROOT, *STACKS_FILE.split("/")), encoding="utf-8"))
    stacks = data["stacks"]
    errs = _upstream_default_errors(data.get("upstream") or {})
    assert not errs, f"{STACKS_FILE}: " + " · ".join(errs)
    for st in stacks:
        miss = [f for f in ("id", "what", "layers", "floor", "measured") if f not in st]
        assert not miss, f"{STACKS_FILE}: تراكبٌ ينقصه {', '.join(miss)}: {st.get('id', st)}"
        for f in ("floor", "measured"):
            assert set(st[f]) == set(THEMES), f"{STACKS_FILE}: ‏{st['id']}.{f} لسماتٍ {sorted(st[f])} لا {sorted(THEMES)}"
    ids = [st["id"] for st in stacks]
    assert len(ids) == len(set(ids)), f"معرّفاتٌ مكرّرة في {STACKS_FILE}: {sorted({i for i in ids if ids.count(i) > 1})}"
    for st in stacks:
        why = _drawable(st)
        assert why is None, f"{STACKS_FILE}: ‏{st['id']} تراكبٌ لا يرسمه المحرّر — {why}"
        for t in THEMES:
            # يشمله شرطُ الهامش بعده، ويبقى لأنّ رسالته أوضحُ للمصلح: الحدُّ فوق المقيس لا «دونه بقليل».
            assert st["floor"][t] <= st["measured"][t], (
                f"{STACKS_FILE}: ‏{st['id']} حدُّ {t} {st['floor'][t]} فوق المقيس {st['measured'][t]} — الحدُّ دونه")
            gap = round(st["measured"][t] - st["floor"][t], 4)
            assert MIN_MARGIN <= gap <= MAX_MARGIN, (
                f"{STACKS_FILE}: ‏{st['id']} حدُّ {t} {st['floor'][t]} دون المقيس {st['measured'][t]} بـ{gap}، والمطلوبُ بين "
                f"{MIN_MARGIN} و{MAX_MARGIN} — أبعدُ لا يحرس شيئًا، وأقربُ يحمرّ بفرق تقريب")
    have = {(tuple(_classes(st)), st["id"].startswith(MANY)) for st in stacks}
    want = _every_drawable()
    show = lambda sig: (MANY if sig[1] else "") + "+".join(sig[0])  # noqa: E731
    assert have <= want, (f"{STACKS_FILE}: تراكبٌ لا يولّده المولّد ‏_every_drawable: {', '.join(sorted(map(show, have - want)))} "
                          "— صنفٌ في ‏_CLASS لا يولّده ‏_every_drawable (أضِفه إلى قوائم أصنافه هناك)، أو ‏many: لا يختلف عن نظيره بلا many: (بقيّةُ النتائج في أعلاه)")
    assert want <= have, (f"{STACKS_FILE}: تراكبٌ يرسمه المحرّرُ وليس في البيانات: {', '.join(sorted(map(show, want - have)))} "
                          "— أضِفه بحدّه")
    for name, rel in THEMES.items():
        td = json.load(open(os.path.join(ext, *rel.split("/")), encoding="utf-8"))
        c = td["colors"]
        miss = sorted(k for k in (*REQUIRED, *OCCURRENCES) if k not in c)
        assert not miss, (f"[{name}] مفاتيحُ غائبة: {', '.join(miss)} — يعود افتراضُ المنبع صامتًا؛ "
                          "أعِدها في EDITOR_LAYERS_* أو WB_* في extensions/mihrab-themes/gen_themes.py")
        for k in TRANSLUCENT:
            assert len(c[k].lstrip("#")) == 8 and not c[k].upper().endswith("FF"), (
                f"[{name}] ‏{k} = {c[k]} مُصمَت — يُخفي ما تحته (نصًّا أو علاماتٍ أخرى)")
        _brackets_told_apart(name, c, BRACKET_APART)
        ed, lh = c["editor.background"], c["editor.lineHighlightBackground"]
        r = min(_contrast(c[BRACKET_BAD], g) for g in (ed, lh))
        assert r >= AA_MIN, (f"[{name}] القوسُ الخاطئ {c[BRACKET_BAD]} فوق المحرّر والسطر الحاليّ: {r:.2f}:1 < {AA_MIN} — "
                             "علامةُ خطأٍ لا تُقرأ؛ أوضِحها في extensions/mihrab-themes/gen_themes.py")
        code = _code_colors(td)
        layer = {}
        for keys, (vis, vis_lh, read) in FLOORS[name].items():
            for k in (keys if isinstance(keys, tuple) else (keys,)):
                g = layer[k] = _over(c[k], ed)
                grounds = [("المحرّر", ed, g, vis)] + ([("السطر الحاليّ", lh, _over(c[k], lh), vis_lh)] if vis_lh else [])
                for where, base, on, floor in grounds:
                    r = _contrast(on, base)
                    assert r >= floor, (f"[{name}] ‏{k} = {c[k]} لا يكاد يُرى فوق {where}: {r:.3f}:1 < {floor} — "
                                        "ارفع شفافيّتَه في extensions/mihrab-themes/gen_themes.py")
                    w, by = _weakest(code, on)
                    assert w >= read, (f"[{name}] الكودُ فوق ‏{k} = {c[k]} (فوق {where}) لا يُقرأ: {_named(c, by)} ‏{w:.2f}:1 < "
                                       f"{read} — خفِّف الطبقةَ في extensions/mihrab-themes/gen_themes.py")
        for k in (INACTIVE, *OCCURRENCES):
            r = _contrast(layer[SELECTION], layer[k])
            assert r >= APART, f"[{name}] التحديدُ لا يتميّز عن ‏{k}: {r:.2f}:1 < {APART} — لا يُعرف أيُّهما المحدَّد"
        for st in stacks:
            w, by, combo = _stack_worst(st, c, ed, lh, code)
            floor = st["floor"][name]
            assert w >= floor, (f"[{name}] الكودُ فوق طبقاتٍ من الأسفل: {' ثمّ '.join(combo)} ({st['id']}: {st['what']}) "
                                f"لا يُقرأ: {_named(c, by)} ‏{w:.3f}:1 < {floor} — خفِّف إحداها في extensions/mihrab-themes/gen_themes.py")
            assert abs(w - st["measured"][name]) <= MEASURED_TOLERANCE, (
                f"[{name}] ‏{st['id']}: المقيسُ الآن {w:.3f} والمكتوبُ في {STACKS_FILE} {st['measured'][name]} — "
                "حدِّث measured (والحدَّ معه إن ارتفع)")

        # النتيجةُ الحاليّة: مُصمَتة، نصُّها لونٌ واحدٌ يُقرأ فوقها وفوق البقيّة (المفتاحُ معكوسٌ عن وصفه في المنبع —
        # عقدٌ في L1)، وإطارُها حالةٌ تُرى فوق المحرّر وفوق تعبئتها، وهي أوضحُ من البقيّة لا مثلَها.
        cur, ink = c["editor.findMatchBackground"], c["editor.findMatchHighlightForeground"]
        assert len(cur.lstrip("#")) == 6, (f"[{name}] ‏editor.findMatchBackground = {cur} شفّاف — تحته ألوانُ الكود "
                                           "ونصُّه بلونٍ واحد، فيُقاس الحبرُ على ما لا نعرفه")
        for what, ground in (("النتيجة الحاليّة", cur), ("بقيّة النتائج", layer[OTHER_MATCHES])):
            r = _contrast(ink, ground)
            assert r >= AA_MIN, (f"[{name}] نصُّ النتيجة الحاليّة {ink} فوق {what} {ground}: {r:.2f}:1 < {AA_MIN} "
                                 "— يُرسَم فوقهما معًا حين تتداخلان")
        r = _contrast(cur, layer[OTHER_MATCHES])
        assert r >= CURRENT_APART, f"[{name}] النتيجةُ الحاليّة لا تتميّز عن البقيّة: {r:.2f}:1 < {CURRENT_APART}"
        assert _contrast(cur, ed) > _contrast(layer[OTHER_MATCHES], ed), (
            f"[{name}] النتيجةُ الحاليّة {cur} أخفى من البقيّة {c[OTHER_MATCHES]} فوق المحرّر — انقلب ترتيبُهما")
        assert "editor.findMatchForeground" not in c, (
            f"[{name}] ‏editor.findMatchForeground يلوّن **بقيّة** النتائج في المنبع (معكوسٌ عن وصفه): يمحو ألوانَ "
            "الكود فيها — احذفه من extensions/mihrab-themes/gen_themes.py")
        term_bg = c.get("terminal.background", ed)
        for k, grounds in (("editor.findMatchBorder", (ed, cur)), ("editor.wordHighlightStrongBorder", (ed,)),
                           (BRACKET_BORDER, (ed, lh, layer[SELECTION])), ("terminal.findMatchBorder", (term_bg,))):
            for ground in grounds:
                r = _contrast(c[k][:7], ground)
                assert r >= NON_TEXT, f"[{name}] ‏{k} = {c[k]} فوق {ground}: {r:.2f}:1 < {NON_TEXT} — إطارٌ لا يُرى"

        # ‏[THM-01f] تطابقُ القوس: تعبئةٌ لا تُشبه طبقةً أخرى، وحرفُ القوس فوقها يُقرأ.
        fill = c[BRACKET_FILL]
        if _rgba(fill)[1] > 0:
            on_ed = _over(fill, ed)
            for k in (None, SELECTION, *OCCURRENCES):
                g = ed if k is None else layer[k]
                d = _delta_e(on_ed, g)
                assert d >= BRACKET_FILL_DE, (
                    f"[{name}] تعبئةُ تطابق القوس {fill} لا تتميّز عن {'المحرّر' if k is None else k}: ΔE {d:.1f} < "
                    f"{BRACKET_FILL_DE} — يبدو القوسُ {'بلا تمييز' if k is None else 'محدَّدًا' if k == SELECTION else 'تكرارَ كلمة'}؛ "
                    "اجعلها ‏#00000000 في extensions/mihrab-themes/gen_themes.py")
        assert "editorBracketMatch.foreground" not in c, (
            f"[{name}] ‏editorBracketMatch.foreground يلوّن حرفَي القوس المطابَقَين بلونٍ واحد (‏!important في المنبع) فيمحو "
            "ألوانَ الأزواج التي يقيسها هذا الفحص — احذفه من extensions/mihrab-themes/gen_themes.py، أو قِسه هنا بدلها")
        for (where, g), floor in zip((("المحرّر", ed), ("السطر الحاليّ", lh), ("التحديد", layer[SELECTION])),
                                     BRACKET_GLYPH_MIN[name]):
            ground = _over(fill, g)
            w, key = min((_contrast(c[k], ground), k) for k in BRACKET_PAIRS)
            fix = "خفِّف التعبئةَ أو اجعلها ‏#00000000" if _rgba(fill)[1] > 0 else f"اكتب ‏{key} أوضحَ"
            assert w >= floor, (f"[{name}] حرفُ القوس المطابَق {c[key]} (‏{key}) فوق تعبئته {fill} على {where}: {w:.2f}:1 < {floor} "
                                f"— {fix} في extensions/mihrab-themes/gen_themes.py، أو أنزل BRACKET_GLYPH_MIN بقياسٍ يقبله المالك")
            assert w - floor <= MAX_MARGIN, (
                f"[{name}] حرفُ القوس المطابَق على {where} صار {w:.3f}:1، أبعدُ من حدّه {floor} بأكثرَ من {MAX_MARGIN} — "
                "ارفع BRACKET_GLYPH_MIN إلى المقيس ناقصَ 0.05 فلا يسوء بعدها صامتًا")

        # علاماتُ الخريطة المصغّرة والمسطرة.
        marks = {k: _contrast(_over(c[k], ed), ed) for k in (*FIND_MARKS, *OCCURRENCE_MARKS)}
        for k, r in marks.items():
            assert r >= NON_TEXT, f"[{name}] علامةُ ‏{k} = {c[k]} لا تُرى فوق المحرّر: {r:.2f}:1 < {NON_TEXT}"
        weakest_find = min(FIND_MARKS, key=marks.get)
        strongest_occ = max(OCCURRENCE_MARKS, key=marks.get)
        assert marks[weakest_find] >= marks[strongest_occ], (
            f"[{name}] علامةُ البحث ‏{weakest_find} ({marks[weakest_find]:.2f}:1) أخفى من علامة التكرارات ‏{strongest_occ} "
            f"({marks[strongest_occ]:.2f}:1) — ما يُبحث عنه يضيع بين التكرارات")

        # الطرفيّة: لا يُضبط فيها لونُ نصّ النتيجة، ونتيجتُها الحاليّةُ تُرسم مُصمَتة؛ وتحديدُها تحديدُ المحرّر.
        assert c["terminal.selectionBackground"] == c[SELECTION], (
            f"[{name}] تحديدُ الطرفيّة {c['terminal.selectionBackground']} غيرُ تحديد المحرّر {c[SELECTION]}")
        t_cur, t_other = c["terminal.findMatchBackground"], _over(c["terminal.findMatchHighlightBackground"], term_bg)
        assert _rgba(t_cur)[1] == 1, (f"[{name}] ‏terminal.findMatchBackground = {t_cur} بشفافيّةٍ لا تُرسم: ‏xterm يسقطها، "
                                      "فالحسابُ عليها يكذب — اكتبه ‏#RRGGBB كما يُرى [THM-01m]")
        text_min, bg_min, other_min = TERMINAL_CURRENT[name]
        r = _contrast(c.get("terminal.foreground", c["editor.foreground"]), t_cur)
        assert r >= text_min, f"[{name}] نصُّ الطرفيّة فوق نتيجة البحث الحاليّة بلا تصحيح: {r:.2f}:1 < {text_min} [THM-01m]"
        r = _contrast(t_other, term_bg)
        assert r >= TERMINAL_OTHER[name], (f"[{name}] بقيّةُ نتائج الطرفيّة {c['terminal.findMatchHighlightBackground']} "
                                           f"لا تكاد تُرى: {r:.2f}:1 < {TERMINAL_OTHER[name]}")
        r = _contrast(t_cur, term_bg)
        assert r >= bg_min, f"[{name}] نتيجةُ الطرفيّة الحاليّة {t_cur} خافتةٌ على خلفيّتها: {r:.2f}:1 < {bg_min} [THM-01m]"
        assert _contrast(t_cur, term_bg) > _contrast(t_other, term_bg), (
            f"[{name}] نتيجةُ الطرفيّة الحاليّة {t_cur} أخفى من البقيّة — انقلب ترتيبُهما [THM-01m]")
        r = _contrast(t_cur, t_other)
        assert r >= other_min, f"[{name}] نتيجةُ الطرفيّة الحاليّة {t_cur} لا تتميّز عن البقيّة: {r:.2f}:1 < {other_min} [THM-01m]"


# ── ‏[THM-01c-2] شريطا السطر بلونَي سمتَينا: شروطُ تمييزهما (اعتمدها المالك 2026-12-20 و21، في خطّة THM-01c)، والكودُ فوقهما
# لا يسوء عن لون المنبع إلّا بقدر. عتباتٌ ومرسًى ثوابتُ هنا لا من البيانات: إعادةُ كتابة ‏measured وfloor مع شريطٍ أعتم لا
# تُسكت المرسى. والقيمةُ المقيسةُ يومَ وُضعت في التعليق (الداكنة · الفاتحة).
BAND_OTHER_MIN = 1.25    # 1. بقيّةُ النتائج فوق الشريط عن الشريط (1.38 · 1.31)؛ وإطارُ النتيجة الحاليّة فوقه بحدّه ‏NON_TEXT (8.31 · 5.20)
BAND_DE_EDITOR = 5.0     # 2 و7. كلٌّ من الشريطين فوق المحرّر عن المحرّر، ‏ΔE76 (الشريط 8.1 · 15.8؛ النطاق 5.5 · 6.4)
BAND_DE_LINE = 5.0       # 3. الشريطُ عن السطر الحاليّ (5.6 · 12.7)، والشريطُ فوق السطر الحاليّ عنه (7.1 · 14.8)
# (و1 إلى 5 و7، ومن 6 تمييزُ الألوان، شروطُ أداة لون المحرّر فوق المحرّر المخصَّص، بحدودها: ‏BAND_DE_MIN و‏BAND_SELECTION_KEEP ‏[THM-01c-3] و‏BAND_OTHER_MIN
# و‏NON_TEXT و‏BAND_DE_SCOPE و‏BAND_DE_ACCENT ‏[THM-01c-4] في extensions/mihrab-welcome/accent-color.js — من غيّر حدًّا هنا غيّره هناك.)
BAND_DE_SCOPE = 3.0      # 4. الشريطُ عن النطاق (12.9 · 20.4)، والشريطُ فوق النطاق عن النطاق (9.1 · 16.0)
# 5. ظهورُ التحديد تحت الشريط نسبةً إلى ظهوره بلا شريط، النشطُ (0.91 · 0.84) وغيرُه (0.99 · 0.87). وهو حدُّ ظهور الطبقة المخفَّفة
# في extensions/mihrab-welcome/accent-color.test.js (‏VISIBLE_KEEP)، وحدُّ أداة لون المحرّر للتحديد تحت شريط السطر فوق المحرّر
# المخصَّص (‏BAND_SELECTION_KEEP في accent-color.js ‏[THM-01c-3]).
BAND_SELECTION_KEEP = 0.65
BAND_DE_ACCENT = 10.0    # 6. لا ذهبيّ ولا فيروزيّ: كلٌّ من الشريطين عن بقيّة النتائج والحاليّة والتحديد (أدناها 15.6 · 11.7)
# 6. أضعفُ كودٍ فوق كلّ تراكبٍ فيه شريطٌ لا ينقص عمّا كان عليه والشريطان بلون المنبع أكثرَ من هذا (أقصى نزولٍ 0.199 · 0.087).
BAND_DROP_MAX = 0.25
# 6. ولا تحت أضعف تراكبٍ على 3bc54692 والشريطان بلون المنبع: 1.7022 (‏selection+range+word+other) · 2.4365
# (‏many:selection+scope+other+word)، ناقصَ ‏MEASURED_TOLERANCE مقرَّبًا إلى رقمين (الفاتحةُ أشدُّ من الطرح بـ0.0035).
# أدناها الآن 1.693 · 2.445: الداكنةُ تحت القيمة الدقيقة بـ0.009 داخل التسامح، فأيُّ تعتيمٍ لاحقٍ لشريطها يحمرّ هنا.
BAND_WEAKEST_ANCHOR = {"dark": 1.69, "light": 2.43}
# 6. ولا يعبر حدَّ قراءة الكود ‏AA_MIN نزولًا تراكبٌ كان فوقه بلون المنبع.


@check("سمتا محراب: شريطا السطر يتميّزان ولا يُنزلان الكودَ فوقهما [THM-01c-2]",
       subject="extensions/mihrab-themes/gen_themes.py",
       reads=["extensions/mihrab-themes/themes", STACKS_FILE])
def _line_bands():
    ext = os.path.join(ROOT, *EXT.split("/"))
    data = json.load(open(os.path.join(ROOT, *STACKS_FILE.split("/")), encoding="utf-8"))
    bands = {RANGE: "شريطُ السطر", FIND_SCOPE: "نطاقُ البحث"}
    lighten = {RANGE: "شريطَ السطر", FIND_SCOPE: "نطاقَ البحث"}  # مفعولُ «خفِّف»
    fix = "في EDITOR_LAYERS_* في extensions/mihrab-themes/gen_themes.py"
    errs, blind = [], []
    for name, rel in THEMES.items():
        td = json.load(open(os.path.join(ext, *rel.split("/")), encoding="utf-8"))
        c = td["colors"]
        miss = [k for k in bands if k not in c]
        assert not miss, (f"[{name}] غائبٌ من السمة: {', '.join(miss)} — وإلّا لعاد لونُ المنبع دون تنبيه؛ "
                          f"أعِده {fix}")
        ed, lh = c["editor.background"], c["editor.lineHighlightBackground"]
        on_ed = {k: _over(c[k], ed) for k in bands}
        r_ed, s_ed = on_ed[RANGE], on_ed[FIND_SCOPE]

        def need(v, floor, what):
            if v < floor:
                errs.append(f"[{name}] {what}: {v:.2f} < {floor} — {fix}")

        need(_contrast(_over(c[OTHER_MATCHES], r_ed), r_ed), BAND_OTHER_MIN, f"بقيّةُ النتائج لا تكاد تُرى فوق شريط السطر {c[RANGE]}")
        need(_contrast(c["editor.findMatchBorder"][:7], r_ed), NON_TEXT, f"إطارُ النتيجة الحاليّة لا يُرى فوق شريط السطر {c[RANGE]}")
        for k, what in bands.items():
            need(_delta_e(on_ed[k], ed), BAND_DE_EDITOR, f"{what} {c[k]} لا يتميّز عن المحرّر (ΔE)")
        need(_delta_e(r_ed, lh), BAND_DE_LINE, f"شريطُ السطر {c[RANGE]} لا يتميّز عن السطر الحاليّ (ΔE)")
        need(_delta_e(_over(c[RANGE], lh), lh), BAND_DE_LINE, f"شريطُ السطر {c[RANGE]} فوق السطر الحاليّ لا يتميّز عنه (ΔE)")
        need(_delta_e(r_ed, s_ed), BAND_DE_SCOPE, f"شريطُ السطر {c[RANGE]} لا يتميّز عن نطاق البحث {c[FIND_SCOPE]} (ΔE)")
        need(_delta_e(_over(c[RANGE], s_ed), s_ed), BAND_DE_SCOPE,
             f"شريطُ السطر {c[RANGE]} فوق نطاق البحث لا يتميّز عنه (ΔE)")
        for k in (SELECTION, INACTIVE):
            sel = _over(c[k], ed)
            keep = (_contrast(_over(c[RANGE], sel), r_ed) - 1) / (_contrast(sel, ed) - 1)
            need(keep, BAND_SELECTION_KEEP, f"{k} يختفي تحت شريط السطر {c[RANGE]} (ظهورُه نسبةً إليه بلا شريط)")
        accents = {"بقيّة النتائج": _over(c[OTHER_MATCHES], ed), "النتيجة الحاليّة": c["editor.findMatchBackground"],
                   "التحديد": _over(c[SELECTION], ed)}
        for k, what in bands.items():
            for acc, g in accents.items():
                need(_delta_e(on_ed[k], g[:7]), BAND_DE_ACCENT, f"{what} {c[k]} يقارب لونَ {acc} فيختلط به (ΔE)")
        upstream = {**c, **{k: v[name] for k, v in data["upstream"].items()}}
        code = _code_colors(td)
        moved = False
        for st in data["stacks"]:
            here = [lighten[k] for k in bands if any(k in alts for alts in st["layers"])]
            if not here:
                continue
            w, by, combo = _stack_worst(st, c, ed, lh, code)
            up = _stack_worst(st, upstream, ed, lh, code)[0]
            moved = moved or abs(up - w) > 1e-9
            how = f"{by} فوق {' ثمّ '.join(combo)}: {up:.3f} بلون المنبع ← {w:.3f} — خفِّف {' أو '.join(here)} {fix}"
            if up - w > BAND_DROP_MAX:
                errs.append(f"[{name}] {st['id']}: الكودُ ينقص عمّا كان عليه والشريطان بلون المنبع أكثرَ من {BAND_DROP_MAX} ({how})")
            if w < BAND_WEAKEST_ANCHOR[name]:
                errs.append(f"[{name}] {st['id']}: الكودُ تحت أضعف تراكبٍ على 3bc54692 والشريطان بلون المنبع "
                            f"({BAND_WEAKEST_ANCHOR[name]}؛ {how})")
            if up >= AA_MIN > w:
                errs.append(f"[{name}] {st['id']}: الكودُ نزل تحت {AA_MIN} وكان فوقه والشريطان بلون المنبع ({how})")
        # شاهد: قاعدتا النزول والعبور تقارنان بلونَي المنبع لا بلونَي السمة — لو تساويا في كلّ تراكبٍ لصمتتا.
        if not moved:
            blind.append(f"[{name}] قاعدةُ النزول لا ترى لونَ المنبع: أضعفُ الكود بلونَي المنبع يساوي ما بلونَي السمة في كلّ "
                        "تراكب — ‏upstream لا يدخل الحساب في ‏_line_bands")
    # أوّلُ عشرين خطأً: شريطٌ ينكسر يُخرج أخطاءً لكلّ تراكبٍ فيه. وفي سطرٍ واحدٍ بفاصل (لا سطرٍ لكلّ خطأ): أداةُ الطفرات
    # لا تأخذ من خرج الفحص إلّا ما يليه أعمقَ منه (‏failureText في tests/meta/dump_norm.mjs)، والسطورُ التالية لا تُزاح.
    errs = blind + errs  # الشاهدُ أوّلًا: لا يقصّه الحدُّ عن آخر القائمة
    assert not errs, " · ".join(errs[:20] + ([f"… و{len(errs) - 20} غيرُها"] if len(errs) > 20 else []))


# ── ‏[THM-01h] محرّرُ الفروق: ألوانُه زخارفُ تُرسَم فوق التحديد لا تحته، فتُضعف الكودَ والتحديدَ معًا. وترتيبُها من المنبع (عقودٌ
# في L1): كاملُ السطر أوّلًا، ثمّ العاديّ، وداخلَ كلٍّ باسم الصنف. فالتغييرُ داخل السطر: لونُ السطر ثمّ لونُ النصّ؛ والسطرُ المضافُ
# أو المحذوفُ كلُّه: لونُ النصّ كاملَ السطر (‏char-insert) ثمّ لونُ السطر (‏line-insert). ويُقاس الترتيبان ويُؤخذ الأضعف. وفوقهما
# تظليلُ الكلمة وبقيّةُ نتائج البحث. وسماتُ التباين العالي بلا خلفيّة: إطاراتٌ من المنبع.
DIFF = {"المضاف": ("diffEditor.insertedLineBackground", "diffEditor.insertedTextBackground", "diffEditorOverview.insertedForeground"),
        "المحذوف": ("diffEditor.removedLineBackground", "diffEditor.removedTextBackground", "diffEditorOverview.removedForeground")}
# لا تُكتب: لونُ الهامش يُنزل أرقامَ الأسطر (ولا يتلوّن بلا مفتاحه: البديلُ في style.css بفاصلتين فيبطل، وعقدٌ في L1
# يثبته)، ومفتاحُ الإطار يؤطّر السطرَ والكلمةَ معًا.
DIFF_UNSET = ("diffEditorGutter.insertedLineBackground", "diffEditorGutter.removedLineBackground",
              "diffEditor.insertedTextBorder", "diffEditor.removedTextBorder")
# علاماتُ تغطية الاختبارات: المنبعُ يشتقّها من لونَي النصّ فتبهت معهما، فتُكتب. وفي الهامش رقمُ السطر فوقها.
COVERAGE = {"المغطّى": ("testing.coveredGutterBackground", "testing.coveredMinimapBackground"),
            "غير المغطّى": ("testing.uncoveredGutterBackground", "testing.uncoveredMinimapBackground")}
# ‏(الحدّ، المقيس) لكلّ سمة، والمقيسُ أضعفُ المضاف والمحذوف (أو المغطّى وغيره). ويُطابَق المقيسُ بالقياس كما في
# التراكبات: قياسٌ يفقد ترتيبًا أو أرضيّةً أو محاكاةً يرتفع فلا يكسر حدًّا، ويحمرّ هنا.
DIFF_FLOORS = {
    "code": {"dark": (3.15, 3.21), "light": (3.35, 3.42)},
    "code+sel": {"dark": (2.35, 2.42), "light": (2.85, 2.9)},
    "code+word": {"dark": (2.65, 2.72), "light": (2.9, 2.99)},
    "code+sel+word": {"dark": (2.05, 2.11), "light": (2.5, 2.57)},
    "code+find": {"dark": (2.25, 2.34), "light": (2.75, 2.84)},
    "code+sel+find": {"dark": (1.8, 1.86), "light": (2.45, 2.54)},
    "line": {"dark": (13.0, 14.98), "light": (11.0, 12.77)},
    "text": {"dark": (10.0, 11.28), "light": (8.0, 9.04)},
    "keep": {"dark": (0.6, 0.64), "light": (0.6, 0.65)},
    "apart": {"dark": (28.0, 30.56), "light": (25.0, 27.07)},
    "apart-cvd": {"dark": (25.0, 28.51), "light": (22.0, 24.03)},
    "sel-hue": {"dark": (20.0, 22.77), "light": (11.0, 12.18)},
    "cov-gutter": {"dark": (18.0, 19.49), "light": (16.0, 17.14)},
    "cov-minimap": {"dark": (24.0, 25.77), "light": (20.0, 21.48)},
    "cov-number": {"dark": (2.4, 2.47), "light": (2.3, 2.36)},
    "cov-cvd": {"dark": (32.0, 35.5), "light": (36.0, 39.63)},
}
DIFF_WHAT = {
    "code": "الكودُ فوق {} لا يُقرأ",
    "code+sel": "الكودُ المحدَّدُ فوق {} لا يُقرأ",
    "code+word": "الكودُ فوق {} وعليه تظليلُ الكلمة لا يُقرأ",
    "code+sel+word": "الكودُ المحدَّدُ فوق {} وعليه تظليلُ الكلمة لا يُقرأ",
    "code+find": "الكودُ فوق {} وهو من بقيّة نتائج البحث لا يُقرأ",
    "code+sel+find": "الكودُ المحدَّدُ فوق {} وهو من بقيّة نتائج البحث لا يُقرأ",
    "line": "سطرُ {} لا يتميّز عن المحرّر (ΔE)",
    "text": "نصُّ {} لا يتميّز عن سطره (ΔE)",
    "keep": "التحديدُ يختفي تحت {} (ظهورُه نسبةً إليه بلا فروق)",
    "apart": "{} يقارب نظيرَه (ΔE)",
    "apart-cvd": "{} يقارب نظيرَه لمن لا يميّز الأحمرَ من الأخضر (ΔE)",
    "sel-hue": "{} يقارب لونَ التحديد فيُظنّ محدَّدًا (ΔE)",
    "cov-gutter": "علامةُ {} في الهامش لا تتميّز عنه (ΔE)",
    "cov-minimap": "علامةُ {} في الخريطة المصغّرة لا تتميّز عنها (ΔE)",
    "cov-number": "رقمُ السطر فوق علامة {} لا يُقرأ",
    "cov-cvd": "علامةُ {} تقارب نظيرتَها لمن لا يميّز الأحمرَ من الأخضر (ΔE)",
}
# بقيّةُ الشروط تأخذ أضعفَ الجهتين فلا تعرف أيُّهما أيّ: تبديلُ اللونين يقرأ المستخدمُ معه الحذفَ إضافة. فالمضافُ (والمغطّى) أزرقُ من
# نظيره في كلّ موضع: قناةُ الأزرق ناقصَ الأحمر بعد الدمج فوق المحرّر، بهذا الفارق على الأقلّ.
DIFF_BLUER_MIN = 40
# ‏protanopia وdeuteranopia في ‏RGB الخطّيّ (Machado وآخرون 2009، الشدّةُ كاملة).
CVD = {"protan": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
       "deutan": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881))}


def _as_seen(color, kind):
    """اللونُ كما يراه من لا يميّز الأحمرَ من الأخضر، ‏#RRGGBB."""
    rgb = [_srgb_to_lin(x) for x in _parse_hex(color)]
    out = []
    for row in CVD[kind]:
        v = min(1.0, max(0.0, sum(m * x for m, x in zip(row, rgb))))
        out.append(round(255 * (12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055)))
    return "#" + "".join(f"{x:02X}" for x in out)


def _blueness(color):
    r, _, b = _parse_hex(color)
    return b - r


def _diff_measures(c, code):
    """‏{شرط: {الجهة: قيمة}} لسمةٍ ألوانُها ‏`c`: نسبُ تباينٍ لشروط ‏code* و‏cov-number، ونسبةٌ لـkeep، و‏ΔE76 للبقيّة."""
    ed, lh = c["editor.background"], c["editor.lineHighlightBackground"]

    def paint(ground, *keys):
        for k in keys:
            ground = _over(c[k], ground)
        return ground
    out = {k: {} for k in DIFF_FLOORS}
    grounds = {"": (ed, lh), "+sel": (paint(ed, SELECTION), paint(ed, INACTIVE))}
    tops = {"": ((),), "+word": tuple((k,) for k in OCCURRENCES[1:]), "+find": ((OTHER_MATCHES,),)}
    sel = paint(ed, SELECTION)
    for what, (line, text, _) in DIFF.items():
        orders = ((line, text), (text, line))
        for g, bases in grounds.items():
            for t, over in tops.items():
                out["code" + g + t][what] = min(_weakest(code, paint(b, *o, *top))[0]
                                                for b in bases for o in orders for top in over)
        out["line"][what] = min(_delta_e(paint(b, line), b) for b in (ed, lh))
        out["text"][what] = _delta_e(paint(ed, line, text), paint(ed, line))
        out["keep"][what] = min((_contrast(paint(sel, *o), paint(ed, *o)) - 1) / (_contrast(sel, ed) - 1) for o in orders)
        out["sel-hue"][what] = min(_delta_e(paint(ed, *o), sel) for o in ((line,), (line, text), (text, line)))
    (l1, t1, _), (l2, t2, _) = DIFF.values()
    pairs = [(paint(ed, l1), paint(ed, l2)), (paint(ed, l1, t1), paint(ed, l2, t2)), (paint(ed, t1, l1), paint(ed, t2, l2))]
    out["apart"]["المضاف"] = min(_delta_e(a, b) for a, b in pairs)
    out["apart-cvd"]["المضاف"] = min(_delta_e(_as_seen(a, k), _as_seen(b, k)) for a, b in pairs for k in CVD)
    marks = {what: [paint(ed, k) for k in keys] for what, keys in COVERAGE.items()}
    for what, (gutter, minimap) in marks.items():
        out["cov-gutter"][what] = _delta_e(gutter, ed)
        out["cov-minimap"][what] = _delta_e(minimap, ed)
        out["cov-number"][what] = _contrast(c["editorLineNumber.foreground"], gutter)
    out["cov-cvd"]["المغطّى"] = min(_delta_e(_as_seen(a, k), _as_seen(b, k)) for a, b in zip(*marks.values()) for k in CVD)
    return out


@check("سمتا محراب: المضافُ والمحذوفُ في محرّر الفروق يتميّزان، والكودُ والتحديدُ فوقهما يُقرآن [THM-01h]",
       subject="extensions/mihrab-themes/gen_themes.py", reads=["extensions/mihrab-themes/themes"])
def _diff_editor():
    fix = "في DIFF_* في extensions/mihrab-themes/gen_themes.py"
    errs = []
    for name, rel in THEMES.items():
        td = json.load(open(os.path.join(ROOT, *EXT.split("/"), *rel.split("/")), encoding="utf-8"))
        c, ed = td["colors"], td["colors"]["editor.background"]
        used = [k for keys in (*DIFF.values(), *COVERAGE.values()) for k in keys]
        miss = [k for k in used if k not in c]
        assert not miss, (f"[{name}] غائبٌ من السمة: {', '.join(miss)} — يعود صامتًا إلى ما في "
                          f"المنبع (أخضرُ وأحمرُ للفروق، وعلامةُ تغطيةٍ باهتةٌ مشتقّة)؛ أعِده {fix}")
        errs += [f"[{name}] ‏{k} مكتوب، ولا يُكتب: لونُ الهامش يُنزل أرقامَ الأسطر، والإطارُ يؤطّر السطرَ والكلمةَ معًا — احذفه {fix}"
                 for k in DIFF_UNSET if k in c]
        errs += [f"[{name}] ‏{k} = {c[k]} مُصمَت — يُخفي ما تحته — اجعله ‏#RRGGBBAA {fix}" for k in used
                 if len(c[k].lstrip("#")) != 8 or c[k].upper().endswith("FF")]
        for cond, by in _diff_measures(c, _code_colors(td)).items():
            floor, measured = DIFF_FLOORS[cond][name]
            errs += [f"[{name}] {DIFF_WHAT[cond].format(what)}: {v:.2f} < {floor} — {fix}" for what, v in by.items() if v < floor]
            low = min(by.values())
            if low >= floor and abs(low - measured) > MEASURED_TOLERANCE:
                errs.append(f"[{name}] ‏{cond}: المقيسُ الآن {low:.2f} والمكتوبُ في DIFF_FLOORS {measured} — إن غيّرتَ لونًا فحدِّثه "
                            "(والحدَّ معه إن ارتفع)، وإلّا فالقياسُ نفسُه تغيّر")
        for what, (_, _, mark) in DIFF.items():
            r = _contrast(_over(c[mark], ed), ed)
            if r < NON_TEXT:
                errs.append(f"[{name}] علامةُ {what} في المسطرة {c[mark]} لا تُرى: {r:.2f}:1 < {NON_TEXT} — {fix}")
        for sides in (DIFF, COVERAGE):
            for blue, orange in zip(*sides.values()):
                gap = _blueness(_over(c[blue], ed)) - _blueness(_over(c[orange], ed))
                if gap < DIFF_BLUER_MIN:
                    errs.append(f"[{name}] ‏{blue} ليس أزرقَ من {orange} (الفارق {gap} < {DIFF_BLUER_MIN}): المضافُ أزرقُ والمحذوفُ "
                                f"برتقاليّ في كلّ موضع، وإلّا قُرئ الحذفُ إضافة — {fix}")
    assert not errs, " · ".join(errs[:20])


# ── المضافُ والمحذوفُ في ملفّات diff وpatch [T586]
# الزرقةُ (الأزرقُ ناقصًا الأحمر) لكلّ لونٍ وحدَه، لا الفارقُ بينهما: محذوفٌ أخضرُ أقلُّ زرقةً من المضاف أيضًا.
# المقيس: المضافُ 98 إلى 122، والمحذوفُ ‎-120‎ إلى ‎-143‎، وأخضرُ النصوص ‎-35‎ إلى ‎-50‎.
PATCH_SCOPES = ("markup.inserted", "markup.deleted")
PATCH_BLUE_MIN, PATCH_ORANGE_MAX = 60, -90


def _patch_file_errors(rules):
    """أخطاءُ لونَي السطر المضاف والمحذوف: يغلب آخرُ قاعدةٍ لنطاقٍ بعينه، ويغلبها ما هو أخصّ (‏markup.inserted.diff، أو نطاقٌ له أب)."""
    errs, found = [], {}
    for r in rules:
        s, fg = r.get("scope") or [], (r.get("settings") or {}).get("foreground")
        for sel in (s.split(",") if isinstance(s, str) else s):
            *parents, last = sel.split() or [""]
            for scope in PATCH_SCOPES:
                if not fg or not (last + ".").startswith(scope + "."):
                    continue
                if parents or last != scope:
                    errs.append(f"‏{sel.strip()} أخصُّ من {scope} فيغلبه")
                else:
                    found[scope] = fg
    errs += [f"‏{s} بلا لون" for s in PATCH_SCOPES if not found.get(s)]
    blue, orange = (found.get(s) for s in PATCH_SCOPES)
    if blue and _blueness(blue) < PATCH_BLUE_MIN:
        errs.append(f"المضافُ {blue} ليس أزرق (الزرقة {_blueness(blue)} < {PATCH_BLUE_MIN})")
    if orange and _blueness(orange) > PATCH_ORANGE_MAX:
        errs.append(f"المحذوفُ {orange} ليس برتقاليًّا (الزرقة {_blueness(orange)} > {PATCH_ORANGE_MAX})")
    return errs


@check("السماتُ الأربع: المضافُ أزرقُ والمحذوفُ برتقاليّ في ملفّات diff وpatch [T586]",
       subject="extensions/mihrab-themes/gen_themes.py", reads=["extensions/mihrab-themes/themes"])
def _patch_files():
    def rule(scope, fg):
        return {"scope": scope, "settings": {"foreground": fg}}
    blue, orange, green = "#6FB2D8", "#E2926A", "#A8CC85"
    ins, dele = rule("markup.inserted", blue), rule("markup.deleted", orange)
    for label, rules, want in (
            ("سليمة", [ins, dele], None),
            ("آخرُ قواعدها خطٌّ بلا لون", [ins, dele, {"scope": "markup.inserted", "settings": {"fontStyle": "bold"}}], None),
            ("بلا لونٍ للمحذوف", [ins], "بلا لون"),
            ("آخرُ قواعدها مضافٌ أخضر", [ins, dele, rule("markup.inserted", green)], "ليس أزرق"),
            ("آخرُ قواعدها محذوفٌ أخضر", [ins, dele, rule("markup.deleted", green)], "ليس برتقاليًّا"),
            ("بنطاقٍ أخصّ", [rule("a, markup.deleted.diff", green), ins, dele], "أخصُّ من"),
            ("بنطاقٍ له أب", [rule(["source.diff markup.deleted"], green), ins, dele], "أخصُّ من")):
        got = " · ".join(_patch_file_errors(rules))
        assert (want in got) if want else not got, f"‏`_patch_file_errors` يخطئ في سمةٍ {label}: «{got}» [T586]"
    themes = os.path.join(ROOT, *EXT.split("/"), "themes")
    files = sorted(f for f in os.listdir(themes) if f.endswith("-color-theme.json"))
    assert len(files) == 4, f"‏{len(files)} سمةً فُحصت لا أربعًا [T586]"
    errs = []
    for f in files:
        errs += [f"[{f}] {e}" for e in _patch_file_errors(json.load(open(os.path.join(themes, f), encoding="utf-8"))["tokenColors"])]
    assert not errs, " · ".join(errs) + (" — المضافُ أزرقُ والمحذوفُ برتقاليّ، وإلّا قُرئ الحذفُ إضافة؛ أصلِح mihrab_token_colors في "
                                         "extensions/mihrab-themes/gen_themes.py [T586]")


# ── الخيارُ المفعَّل ومقبضُ التمرير [THM-01k]
OPTION_BORDER = "inputOption.activeBorder"
OPTION_ON = {"editorWidget.background": {"dark": 5.20, "light": 4.10}, "input.background": {"dark": 5.20, "light": 4.65}}
# حافّةُ مربّع البحث (القسم 36 في ورقة الهويّة) على خلفيّته (المقيس: 1.63 · 1.37). وافتراضُ المنبع خُمسُ لون النصّ، بعقدٍ في L1.
WIDGET_EDGE, WIDGET_EDGE_ALPHA = "editorWidget.border", "33"
WIDGET_EDGE_MIN = {"dark": 1.50, "light": 1.30}
SLIDER = ("scrollbarSlider.background", "scrollbarSlider.hoverBackground", "scrollbarSlider.activeBackground")
# (الحدّ، المقيس) على المحرّر، لكلّ حالة. والسقفُ: مقبضٌ أشدُّ منه ينافس الكودَ بجواره.
SLIDER_FLOORS = {"dark": ((1.50, 1.58), (2.05, 2.12), (2.55, 2.63)), "light": ((1.45, 1.53), (1.95, 2.03), (2.40, 2.49))}
SLIDER_CAP = 3.5
# ‏[THM-01l] مقبضُ عرض مربّع البحث في الطرفيّة بلا لونٍ ساكنًا. ونظيرُه في مربّع المحرّر لا يُكتب: يلوّن مقابضَ المتصفّح المدمج أيضًا.
FIND_SASH, SHARED_SASH = "simpleFindWidget.sashBorder", "editorWidget.resizeBorder"
SLIDER_STEP = 1.15       # بين حالةٍ والتي تليها
SLIDER_ALPHA_MAX = 0x80  # فوقها يحجب المقبضُ علاماتِ المسطرة تحته
SLIDER_MARKS = {"editorOverviewRuler.findMatchForeground": {"dark": 2.40, "light": 1.88},
                "editorOverviewRuler.wordHighlightForeground": {"dark": 1.90, "light": 1.82}}


@check("سمتا محراب: الخيارُ المفعَّل بلون التركيز، وحافّةُ مربّع البحث تُرى، ومقبضُ التمرير يُرى وتُرى العلاماتُ تحته [THM-01k]، ومقبضُ عرضه بلا خطٍّ ساكنًا [THM-01l]",
       subject="extensions/mihrab-themes/gen_themes.py", reads=["extensions/mihrab-themes/themes"])
def _option_and_slider():
    fix = "في WB_DARK/WB_LIGHT في extensions/mihrab-themes/gen_themes.py"
    errs = []
    for name, rel in THEMES.items():
        c = json.load(open(os.path.join(ROOT, *EXT.split("/"), *rel.split("/")), encoding="utf-8"))["colors"]
        ed = c["editor.background"]
        miss = [k for k in (OPTION_BORDER, *SLIDER) if k not in c]
        assert not miss, f"[{name}] غائبٌ من السمة: {', '.join(miss)} — يعود صامتًا إلى أزرق المنبع ورماديِّه؛ أعِده {fix}"
        if "widget.border" in c:
            errs.append(f"[{name}] ‏widget.border مكتوب — يحيط لوحاتٍ كثيرةً غيرَ مربّع البحث؛ حافّتُه في {M.IDENTITY_CSS} (القسم 36)، فاحذفه {fix}")
        if c[OPTION_BORDER].upper() != c["focusBorder"].upper():
            errs.append(f"[{name}] ‏{OPTION_BORDER} = {c[OPTION_BORDER]} ليس focusBorder ({c['focusBorder']}) — إطارٌ بلونٍ وتعبئةٌ بآخر؛ {fix}")
        if _rgba(c.get(FIND_SASH, "#454545"))[1] != 0:
            errs.append(f"[{name}] ‏{FIND_SASH} = {c.get(FIND_SASH)} ليس شفّافًا تمامًا — خطٌّ يلاصق حافّةَ مربّع البحث في الطرفيّة فتبدو أسمكَ [THM-01l]؛ {fix}")
        if SHARED_SASH in c:
            errs.append(f"[{name}] ‏{SHARED_SASH} مكتوب — يلوّن مقابضَ المتصفّح المدمج أيضًا؛ مقبضُ مربّع المحرّر في {M.IDENTITY_CSS} (القسم 36) [THM-01l]، فاحذفه {fix}")
        for under, floors in OPTION_ON.items():
            r = _contrast(c[OPTION_BORDER][:7], c[under])
            if r < floors[name]:
                errs.append(f"[{name}] إطارُ الخيار المفعَّل على {under}: {r:.2f} < {floors[name]} — {fix}")
        edge = c.get(WIDGET_EDGE) or c.get("editorWidget.foreground", c["foreground"])[:7] + WIDGET_EDGE_ALPHA
        r = _contrast(_over(edge, c["editorWidget.background"]), c["editorWidget.background"])
        if r < WIDGET_EDGE_MIN[name]:
            errs.append(f"[{name}] حافّةُ مربّع البحث لا تُرى على خلفيّته: {r:.2f} < {WIDGET_EDGE_MIN[name]} — {fix}")
        drawn = []
        for key, (floor, measured) in zip(SLIDER, SLIDER_FLOORS[name]):
            alpha = round(_rgba(c[key])[1] * 255)
            if alpha > SLIDER_ALPHA_MAX:
                errs.append(f"[{name}] ‏{key} = {c[key]} أكثفُ من ‎50%‎ — يحجب علاماتِ المسطرة تحته؛ {fix}")
            on = _over(c[key], ed)
            r = _contrast(on, ed)
            drawn.append(r)
            if not floor <= r <= SLIDER_CAP:
                errs.append(f"[{name}] ‏{key} على المحرّر: {r:.2f} خارج {floor}–{SLIDER_CAP} — {fix}")
            elif abs(r - measured) > MEASURED_TOLERANCE:
                errs.append(f"[{name}] ‏{key}: المقيسُ الآن {r:.2f} والمكتوبُ في SLIDER_FLOORS {measured} — إن غيّرتَ لونًا فحدِّثه")
            for mark, floors in SLIDER_MARKS.items():
                m = _contrast(_over(c[key], _over(c[mark], ed)), on)
                if m < floors[name]:
                    errs.append(f"[{name}] ‏{mark} تحت {key}: {m:.2f} < {floors[name]} — علامةٌ تضيع تحت المقبض؛ {fix}")
        for a, b, key in zip(drawn, drawn[1:], SLIDER[1:]):
            if b / a < SLIDER_STEP:
                errs.append(f"[{name}] ‏{key} لا يتميّز عن الحالة قبله: {b / a:.2f} < {SLIDER_STEP} — {fix}")
    assert not errs, " · ".join(errs[:20])


# ── تباينُ السمات الأربع وتمايزُ لوحتها، أرقامٌ لا ذوق [L0-8ب] (من نقطة الدخول)
# عتبتان تحرسان قرارَي تصميمٍ سبق أن انكسرا صامتين، فصارا مُلزَمَين عدديًّا:
#   AA_MIN  — في lint_checks/_contrast.py مع حساب التباين، لأنّ L0-6 يقيس بهما أيضًا.
#   DE_MIN  — أدنى فارق ΔE76 مقبول بين فئتين دلاليّتين. اللوحة السابقة جعلت «مفتاح» و«رقم»
#             على بُعد 9.4 فقط (ذهبان متطابقان عمليًّا) و«نصّ» و«دالّة» على بُعد 11.6؛ عتبة 25
#             هي أدنى فارق يبقى مُدرَكًا على شاشة مكتبيّة مع تفاوت المعايرة.
DE_MIN = 25.0


# سمتا التباين العالي تُلزَمان بعتبة **AAA (‏1.4.6)** لا AA: من يختارهما يختارهما لحاجة بصريّة،
# فالوفاء بالحدّ الأدنى العامّ فيهما يُفرِغهما من معناهما. تُشتقّ العتبة من `type` في ملفّ السمة.
AAA_MIN = 7.0


HC_TYPES = ("hcDark", "hcLight")


# الفئات الدلاليّة الخمس التي يجب أن تتمايز. الرماديّات (تعليق/عامل/متغيّر) مستثناة عمدًا:
# هدوؤها مقصود، وتمايزها بالوظيفة والمَيْل (italic) لا باللون.
SEMANTIC_KINDS = ("keyword", "type", "function", "string", "number")


def _lab(h):
    r, g, b = (_srgb_to_lin(c) for c in _parse_hex(h))
    # sRGB → XYZ (D65) → CIELAB، بمرجع أبيض D65.
    x = (0.4124 * r + 0.3576 * g + 0.1805 * b) / 0.95047
    y = 0.2126 * r + 0.7152 * g + 0.0722 * b
    z = (0.0193 * r + 0.1192 * g + 0.9505 * b) / 1.08883

    def f(t):
        return t ** (1 / 3) if t > 0.008856 else 7.787 * t + 16 / 116
    fx, fy, fz = f(x), f(y), f(z)
    return (116 * fy - 16, 500 * (fx - fy), 200 * (fy - fz))


def _delta_e(c1, c2):
    """ΔE76 (إقليديّ في CIELAB) — كافٍ لحارس «هل اللونان متمايزان؟»؛ لا نحتاج دقّة CIEDE2000."""
    return sum((a - b) ** 2 for a, b in zip(_lab(c1), _lab(c2))) ** 0.5


@check("سماتُ محراب: تباين AA لكلّ رمز (وAAA لعاليتَي التباين) + تمايز اللوحة (ΔE) + اشتقاق القشرة من اللوحة",
       subject="extensions/mihrab-themes/gen_themes.py", reads=["extensions/mihrab-themes/package.json", "extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-hc-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-hc-light-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json"])
def _theme_contrast():
    ext = os.path.join(ROOT, "extensions", "mihrab-themes")
    if not os.path.isdir(ext):
        return  # لا إضافة سمات في هذا الفرع — تخطٍّ
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    for t in pkg.get("contributes", {}).get("themes", []):
        tp = os.path.join(ext, *t["path"].lstrip("./").split("/"))
        td = json.load(open(tp, encoding="utf-8"))
        label = td.get("name", t["path"])
        bg = td["colors"]["editor.background"]
        # العتبة تتبع نوع السمة: AAA لعاليتَي التباين، AA لغيرهما.
        is_hc = td.get("type") in HC_TYPES
        thr, thr_name = (AAA_MIN, "WCAG AAA") if is_hc else (AA_MIN, "WCAG AA")

        # (1) تباين — كلّ لون رمزٍ نحويّ ودلاليّ على خلفيّة محرّره الفعليّة.
        def _assert_aa(color, what, thr=thr, thr_name=thr_name):
            ratio = _contrast(color, bg)
            assert ratio >= thr, (
                f"[{label}] {what} = {color} على {bg} تباينه {ratio:.2f}:1 < {thr}:1 "
                f"({thr_name}) — أغمِق/فتِّح اللون في extensions/mihrab-themes/gen_themes.py")

        for rule in td["tokenColors"]:
            fg = rule.get("settings", {}).get("foreground")
            if fg:
                _assert_aa(fg, f"نطاق نحويّ «{rule.get('name') or rule.get('scope')}»")
        for kind, val in td.get("semanticTokenColors", {}).items():
            fg = val.get("foreground") if isinstance(val, dict) else val
            if fg:
                _assert_aa(fg, f"رمز دلاليّ «{kind}»")

        # (2) تمايز اللوحة — الفئات الخمس الدلاليّة متباعدة ΔE76 ≥ DE_MIN، وإلّا انهارت
        #     اللوحة إلى كتل متشابهة وضاع معنى التلوين (الانحدار الذي أوقعته لوحة سابقة).
        sem = td.get("semanticTokenColors", {})
        present = {k: sem[k] for k in SEMANTIC_KINDS if isinstance(sem.get(k), str)}
        assert len(present) == len(SEMANTIC_KINDS), (
            f"[{label}] فئات دلاليّة مفقودة من semanticTokenColors: "
            f"{sorted(set(SEMANTIC_KINDS) - set(present))}")
        kinds = sorted(present)
        for i, a in enumerate(kinds):
            for b in kinds[i + 1:]:
                d = _delta_e(present[a], present[b])
                assert d >= DE_MIN, (
                    f"[{label}] «{a}» ({present[a]}) و«{b}» ({present[b]}) متقاربان: "
                    f"ΔE76={d:.1f} < {DE_MIN} — لونان لا يُميَّزان أثناء القراءة؛ "
                    f"باعِد بينهما في extensions/mihrab-themes/gen_themes.py")

        # (3) اشتقاق القشرة من اللوحة — الذهب/الأزرق في عناصر بيئة العمل يجب أن يساويا
        #     نبرتَي «مفتاح»/«نوع» حرفيًّا. تُمسَك بذلك القشرةُ التي تتخلّف عن إعادة تلوين
        #     اللوحة (انجراف حدث فعلًا: بقي #785006/#0B626E من لوحة سابقة بعد تبديلها).
        colors = td["colors"]
        # (2ب) سمة تباين عالٍ بلا `contrastBorder` ليست عالية التباين فعلًا: VS Code يرسم
        #      الحدود حول العناصر انطلاقًا منه؛ بدونه تعود القشرة تعتمد فروق خلفيّة خافتة.
        if is_hc:
            for req in ("contrastBorder", "contrastActiveBorder"):
                assert colors_of(td).get(req), (
                    f"[{label}] سمة عالية التباين بلا «{req}» — لن تُرسَم الحدود "
                    f"فتفقد السمة سبب وجودها")

        for ui_key, kind in (("list.highlightForeground", "keyword"),
                             ("progressBar.background", "keyword"),
                             ("textLink.foreground", "type")):
            if ui_key in colors and kind in present:
                assert colors[ui_key].lower() == present[kind].lower(), (
                    f"[{label}] {ui_key} = {colors[ui_key]} ≠ لون «{kind}» ({present[kind]}) — "
                    f"القشرة منجرفة عن اللوحة؛ اشتقّها في extensions/mihrab-themes/gen_themes.py")


# ── أقواسُ التباين العالي [THM-01o]
# أدنى فرقٍ بين ألوان الأقواس الأربعة، ‏ΔE76: المقيس 46.4 في الفاتحة (الخاطئُ والثاني) و68.5 في الداكنة.
# والحدُّ دون حدّ السمتين العاديّتين (‏BRACKET_APART): أحمرُ الفاتحة هنا أغمقُ ليبلغ ‏7:1، فهو أقربُ إلى الأرجوانيّ.
HC_BRACKET_APART = 45.0


@check("سمتا محراب عاليتا التباين: القوسُ المطابَق لا يثقب التحديد، وألوانُ الأقواس تُقرأ وتتمايز [THM-01o]",
       subject="extensions/mihrab-themes/gen_themes.py",
       reads=["extensions/mihrab-themes/themes", "extensions/mihrab-themes/package.json"])
def _hc_brackets():
    ext = os.path.join(ROOT, *EXT.split("/"))
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    hc = [t["path"] for t in pkg["contributes"]["themes"] if t.get("uiTheme", "").startswith("hc")]
    assert len(hc) == 2, f"سماتُ التباين العالي في الحزمة {hc} لا اثنتان — حدِّث العددَ هنا وقِس الجديدة"
    for path in hc:
        td = json.load(open(os.path.join(ext, *path.lstrip("./").split("/")), encoding="utf-8"))
        name, c = td["name"], td["colors"]
        miss = [k for k in (BRACKET_FILL, BRACKET_BORDER, *BRACKET_PAIRS, BRACKET_BAD) if k not in c]
        assert not miss, (f"[{name}] مفاتيحُ غائبة: {', '.join(miss)} — يعود افتراضُ المنبع صامتًا؛ "
                          "أعِدها في WB_HC_* في extensions/mihrab-themes/gen_themes.py")
        assert _rgba(c[BRACKET_FILL])[1] == 0, (
            f"[{name}] تعبئةُ تطابق القوس {c[BRACKET_FILL]} مرئيّة: تُخفي التحديدَ تحت القوس — "
            "اجعلها ‏#00000000 في extensions/mihrab-themes/gen_themes.py")
        ed, sel = c["editor.background"], c["editor.selectionBackground"]
        for where, g in (("المحرّر", ed), ("التحديد", sel)):
            r = _contrast(c[BRACKET_BORDER], g)
            assert r >= NON_TEXT, (f"[{name}] إطارُ تطابق القوس {c[BRACKET_BORDER]} فوق {where} {g}: {r:.2f}:1 < {NON_TEXT} "
                                   "— لا يُرى القوسان؛ أوضِحه في extensions/mihrab-themes/gen_themes.py")
        assert "editorBracketMatch.foreground" not in c, (
            f"[{name}] ‏editorBracketMatch.foreground يغلب ألوانَ الأزواج ونصَّ التحديد (‏!important في المنبع) — احذفه من "
            "extensions/mihrab-themes/gen_themes.py")
        _brackets_told_apart(name, c, HC_BRACKET_APART)
        # داخل التحديد يُكتب النصُّ كلُّه بـ‏editor.selectionForeground في التباين العالي (عقدان في L1: الصنفُ وقاعدتُه)، فالقياسُ على المحرّر وحده.
        for k in (*BRACKET_PAIRS, BRACKET_BAD):
            r = _contrast(c[k], ed)
            assert r >= AAA_MIN, (f"[{name}] ‏{k} = {c[k]} على المحرّر {ed}: {r:.3f}:1 < {AAA_MIN} (WCAG AAA) — "
                                  "قوسٌ لا يُقرأ؛ باعِده عن الخلفيّة في extensions/mihrab-themes/gen_themes.py")


# ── السماتُ مولَّدةٌ وكلُّ لغةٍ تُلوَّن [TH-01] (من نقطة الدخول)
# نطاقاتٌ عامّة: وجودُها هو الفرقُ بين سمةٍ للغةٍ واحدةٍ وسمةٍ لمحرِّر.
_NEEDED_SCOPES = ("markup.heading", "entity.name.tag", "keyword.control", "variable", "entity.name.function")


def _token_rule_errors(rules, ours):
    """أخطاءُ قواعد التلوين في سمةٍ واحدة: نطاقٌ عامٌّ بلا لون، أو قواعدُ محراب ليست آخرَها فيغلبها الأساسُ صامتًا."""
    blob = json.dumps([r.get("scope") for r in rules], ensure_ascii=False)
    missing = [n for n in _NEEDED_SCOPES if n not in blob]
    errs = ["نطاقاتٌ غيرُ ملوَّنةٍ ⇒ لغاتٌ كاملةٌ بلا لون: " + " · ".join(missing)] if missing else []
    if not ours or rules[-len(ours):] != ours:
        errs.append("آخرُ القواعد ليست قواعدَ محراب — الأساسُ يغلب قواعدَنا")
    return errs


@check("سماتُ محراب مولَّدةٌ لا مكتوبةٌ بيد · وكلُّ لغةٍ تُلوَّن [TH-01]",
       subject="extensions/mihrab-themes/gen_themes.py", reads=["extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-hc-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-hc-light-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/tokens/base-dark.json", "extensions/mihrab-themes/tokens/base-hc-dark.json", "extensions/mihrab-themes/tokens/base-hc-light.json", "extensions/mihrab-themes/tokens/base-light.json"])
def _themes_are_generated_and_color_every_language():
    """كانت السماتُ الأربعُ تحمل سبعَ قواعد، ستٌّ منها للغةٍ واحدة.

    فكلُّ ملفٍّ غيرِها يُفتَح بلونٍ واحد — وقِيس على المشحون: ملفُّ HTML من ‎13‎ شظيّةً
    كلُّها اللونُ الافتراضيّ. والسمةُ **مفروضةٌ افتراضًا**، فلا يختارها المستخدم ليكتشف
    نقصَها. والفحصُ يرسو على **نطاقاتٍ بالاسم** لا على عددٍ وحدَه: عدٌّ يمرّ على سبعين
    قاعدةً كلُّها للغةٍ واحدة.
    """
    gen_dir = os.path.join(ROOT, "extensions", "mihrab-themes")
    sys.path.insert(0, gen_dir)
    try:
        import gen_themes as G  # noqa: E402  (لا أثرَ جانبيًّا: التنفيذُ تحت __main__)
    finally:
        sys.path.remove(gen_dir)

    try:
        G.main(check=True)
    except SystemExit as e:
        raise AssertionError(str(e))

    # ‏شهودٌ مزروعة: فحصُ الانجراف أعلاه يسبق الشرطين على الملفّات الحقيقيّة، فلا يُرى أنّهما يعملان إلّا هنا.
    mine = [{"scope": "comment"}]
    whole = [{"scope": list(_NEEDED_SCOPES)}] + mine
    assert _token_rule_errors(whole, mine) == [], "‏`_token_rule_errors` يرفض قواعدَ سليمة [TH-01]"
    for n in _NEEDED_SCOPES:
        cut = [{"scope": [x for x in _NEEDED_SCOPES if x != n]}] + mine
        assert any(n in e for e in _token_rule_errors(cut, mine)), f"‏`_token_rule_errors` يقبل سمةً بلا «{n}» [TH-01]"
    # ‏والشاهدُ الثاني على المقارنة نفسها: ‏`rules[-0:]` هي القواعدُ كلُّها، فلا تساوي قائمةً فارغة.
    for label, rules, ours in (("قواعدُ محراب أوّلُها", mine + whole[:1], mine), ("بلا قواعدَ لمحراب", whole, [])):
        assert any("آخرُ القواعد" in e for e in _token_rule_errors(rules, ours)), f"‏`_token_rule_errors` يقبل سمةً {label} [TH-01]"

    seen = 0
    for fn, _name, _tt, pal, _wb, _variant in G.THEME_SET:
        with open(os.path.join(gen_dir, "themes", fn), encoding="utf-8") as fh:
            rules = json.load(fh)["tokenColors"]
        seen += 1
        # ‏قواعدُ محرابٍ تُقارَن بما يُخرجه المولِّدُ نفسُه لا بقائمةٍ مكتوبةٍ هنا تنجرف.
        errs = _token_rule_errors(rules, G.mihrab_token_colors(pal))
        assert not errs, "‏" + fn + ": " + " ؛ ".join(errs) + " [TH-01]"
    assert seen == 4, "‏" + str(seen) + " سمةً فُحصت لا أربعًا — الجردُ ناقص."
