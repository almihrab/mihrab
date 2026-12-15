# -*- coding: utf-8 -*-
"""[THM-01] طبقاتُ التحديد والبحث فوق محرّر سمتَي محراب: تُرى، والكودُ فوقها يُقرأ.

كلُّ طبقةٍ تحت النصّ تُضعف الكودَ فوقها بقدر ما تُرى، فلكلّ طبقةٍ حدّان معًا: فرقُها عن المحرّر (وعن السطر الحاليّ
إن ظهرت وليس في المحرّر تحديد) وأضعفُ لون كودٍ فوقها. والحدُّ هو الأعلى من حدّ الخطّة وقيمةِ السمة المقيسة ناقصَ
هامشٍ صغير، فتغييرٌ يُضعف طبقةً يحمرّ هنا ويقول أيَّ حدٍّ سقط.

الشفّافُ (‏#RRGGBBAA) يُدمج فوق ما تحته كما يفعل المتصفّح: قناةً قناة في sRGB، ثمّ تقريبٌ إلى بايت (‏round في
Python؛ يبتعد عن المتصفّح ‎±1‎ في القناة، أي نحو ‎0.01‎ من التباين — وكلُّ هامشٍ هنا أوسع). والتحديدُ يُقاس على المحرّر
وحده: السطرُ الحاليّ لا يُرسَم في المتن ما دام في المحرّر تحديدٌ غيرُ فارغ (‏currentLineHighlight.ts — عقدٌ في L1).

والحدودُ للمحرّر المركَّز: تكراراتُ التحديد تُرسَم بنصف شفافيّتها حين يفقد المحرّرُ التركيز (‏highlightDecorations.ts —
عقدٌ في L1)، وذاك خفوتٌ مقصودٌ في المنبع. وتراكبٌ لا يُقاس عمدًا: لمسةُ بقيّة النتائج فوق التحديد النشط (‏Alt+Enter
يحدّد كلَّ النتائج) تُنزل التعليقَ إلى ‎2.12:1‎ في الداكنة — وهو في Dark+ كذلك، وتخفيفُه يُخفي النتائج.
وسماتُ التباين العالي لا تُقاس هنا: لها حارسُها ومفتاحُ ‏selectionForeground.
"""
import json
import os

from lint_checks._contrast import AA_MIN, _contrast, _parse_hex
from lint_checks.core import ROOT, check

EXT = "extensions/mihrab-themes"
THEMES = {"dark": "themes/mihrab-dark-color-theme.json", "light": "themes/mihrab-light-color-theme.json"}
NON_TEXT = 3.0  # ‏WCAG 1.4.11: إطارٌ أو علامةٌ تدلّ على حالة

SELECTION = "editor.selectionBackground"
INACTIVE = "editor.inactiveSelectionBackground"
OCCURRENCES = ("editor.selectionHighlightBackground", "editor.wordHighlightBackground",
               "editor.wordHighlightTextBackground", "editor.wordHighlightStrongBackground")
OTHER_MATCHES = "editor.findMatchHighlightBackground"
# (أدنى فرقٍ عن المحرّر، أدنى فرقٍ عن السطر الحاليّ أو None، أدنى كودٍ فوقها). والقيمةُ المقيسةُ يومَ وُضع الحدّ في
# التعليق (المحرّر · السطر الحاليّ · الكود)، وحدُّ الخطّة بين قوسين حيث يغلب.
FLOORS = {
    "dark": {
        SELECTION: (1.60, None, 2.75),      # 1.66 · — · 2.84
        INACTIVE: (1.30, None, 3.40),       # 1.34 · — · 3.52
        OCCURRENCES: (1.17, 1.17, 3.40),    # 1.21 · 1.21 · 3.49
        OTHER_MATCHES: (1.30, 1.30, 3.00),  # 1.36 · 1.39 · 3.05 (الخطّة 3.0)
    },
    "light": {
        SELECTION: (1.35, None, 3.35),      # 1.39 · — · 3.42 (الخطّة 3.35)
        INACTIVE: (1.18, None, 3.85),       # 1.21 · — · 3.93
        OCCURRENCES: (1.15, 1.15, 3.60),    # 1.17 · 1.16 · 3.70 (الخطّة 1.15)
        OTHER_MATCHES: (1.30, 1.25, 3.30),  # 1.31 · 1.27 · 3.40 (الخطّة 1.30 · 1.25)
    },
}
# التحديدُ النشطُ يتميّز عن غير النشط وعن التكرارات (الداكنة 1.24 و1.37؛ الفاتحة 1.15 و1.19). حدُّ الخطّة.
# وفي الداكنة تضمنه حدودُ الطبقات وحدها (بحثٌ عشوائيٌّ في الألوان الشفّافة لم يُسقطه)؛ في الفاتحة تبلغه طفرتان.
APART = 1.15
# طبقتان على الكلمة نفسها: التحديدُ شفّافٌ فوق تكرارات الكلمة المحدَّدة نفسِها، ولمسةُ نتيجةٍ فوق تحديدٍ غيرِ نشطٍ فوق
# تكرار. حدُّها دون حدّ الطبقة الواحدة، ودون السمتين الافتراضيّتين (‏2.55‎ و‏3.39‎ للتعليق على تحديدهما): تحديدُهما
# مُصمَتٌ لا يتراكب، وتحديدُنا شفّافٌ ليُرى فوق السطر الحاليّ — مقايضةٌ مقبولة.
# (الطبقاتُ من الأعلى، أدنى كودٍ — داكنة، فاتحة) والمقيس: الداكنة 2.40 · 2.92 · 2.18؛ الفاتحة 2.99 · 3.42 · 2.87.
STACKED = (
    ((SELECTION, OCCURRENCES[0]), 2.30, 2.90),
    ((INACTIVE, OCCURRENCES[0]), 2.80, 3.30),
    ((OTHER_MATCHES, INACTIVE, OCCURRENCES[0]), 2.10, 2.80),
)
CURRENT_APART = 1.15
# مفاتيحُ شفّافةٌ وجوبًا: ما تحتها نصٌّ أو علاماتٌ أخرى. (وأداةُ لون المحرّر في THM-01b تعرف طبقاتِها بلونها بأيّ شفافيّة.)
TRANSLUCENT = (SELECTION, INACTIVE, *OCCURRENCES, OTHER_MATCHES,
               "minimap.findMatchHighlight", "editorOverviewRuler.findMatchForeground",
               "minimap.selectionOccurrenceHighlight", "editorOverviewRuler.selectionHighlightForeground",
               "editorOverviewRuler.wordHighlightForeground", "editorOverviewRuler.wordHighlightStrongForeground",
               "terminal.selectionBackground", "terminal.findMatchBackground",
               "terminal.findMatchHighlightBackground")
# علاماتُ الخريطة المصغّرة والمسطرة: ‎≥3:1‎ مع المحرّر، وعلامةُ البحث أقوى من علامات التكرارات.
FIND_MARKS = ("minimap.findMatchHighlight", "editorOverviewRuler.findMatchForeground")
OCCURRENCE_MARKS = ("minimap.selectionOccurrenceHighlight", "editorOverviewRuler.selectionHighlightForeground",
                    "editorOverviewRuler.wordHighlightForeground", "editorOverviewRuler.wordHighlightStrongForeground")
# ‏editorBracketMatch.background لا يُقاس: في الفاتحة يقارب تعبئةَ تكرارات الكتابة (‎1.02‎) — تمييزُه مؤجَّل، وإطارُه يُقاس.
REQUIRED = (*TRANSLUCENT, "editor.findMatchBackground", "editor.findMatchBorder", "editor.findMatchHighlightForeground",
            "editor.wordHighlightStrongBorder", "editorBracketMatch.border", "terminal.findMatchBorder")
# أدنى فرقٍ لبقيّة النتائج في الطرفيّة عن خلفيّتها (المقيس: 1.36 · 1.31).
TERMINAL_OTHER = {"dark": 1.30, "light": 1.28}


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
    """كلُّ لونٍ يُكتب به كودٌ فوق المحرّر: نصُّه وألوانُ الصياغة والدلالة."""
    out = {td["colors"]["editor.foreground"]}
    for rule in td.get("tokenColors", []):
        fg = (rule.get("settings") or {}).get("foreground")
        if fg:
            out.add(fg)
    for v in (td.get("semanticTokenColors") or {}).values():
        fg = v.get("foreground") if isinstance(v, dict) else v
        if isinstance(fg, str):
            out.add(fg)
    return sorted(out)


def _weakest(code, ground):
    return min((_contrast(c[:7], ground), c) for c in code)


@check("سمتا محراب: طبقاتُ التحديد والبحث تُرى والكودُ فوقها يُقرأ [THM-01]",
       subject="extensions/mihrab-themes/gen_themes.py",
       reads=["extensions/mihrab-themes/themes", "extensions/mihrab-themes/package.json"])
def _editor_layers():
    ext = os.path.join(ROOT, *EXT.split("/"))
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    # شاهدُ العدّ: كلُّ سمةٍ غيرِ عالية التباين تعلنها الحزمة تُقاس هنا، ولا سمةَ تُقاس لا تعلنها — سمةٌ جديدةٌ أو
    # أُعيدت تسميتُها كانت ستسقط من القياس بصمت.
    regular = {t["path"].lstrip("./") for t in pkg["contributes"]["themes"] if not t.get("uiTheme", "").startswith("hc")}
    assert regular == set(THEMES.values()), (
        f"سماتُ الحزمة غيرُ عالية التباين {sorted(regular)} ليست ما يقيسه الحارس {sorted(THEMES.values())} — "
        "حدِّث THEMES وFLOORS في editor_layers.py")
    for name, rel in THEMES.items():
        td = json.load(open(os.path.join(ext, *rel.split("/")), encoding="utf-8"))
        c = td["colors"]
        miss = sorted(k for k in (*REQUIRED, *OCCURRENCES) if k not in c)
        assert not miss, (f"[{name}] مفاتيحُ غائبة: {', '.join(miss)} — يعود افتراضُ المنبع صامتًا؛ "
                          "أعِدها في EDITOR_LAYERS_* في gen_themes.py")
        for k in TRANSLUCENT:
            assert len(c[k].lstrip("#")) == 8 and not c[k].upper().endswith("FF"), (
                f"[{name}] ‏{k} = {c[k]} مُصمَت — يُخفي ما تحته (نصًّا أو علاماتٍ أخرى)")
        ed, lh = c["editor.background"], c["editor.lineHighlightBackground"]
        code = _code_colors(td)
        layer = {}
        for keys, (vis, vis_lh, read) in FLOORS[name].items():
            for k in (keys if isinstance(keys, tuple) else (keys,)):
                g = layer[k] = _over(c[k], ed)
                grounds = [("المحرّر", ed, g, vis)] + ([("السطر الحاليّ", lh, _over(c[k], lh), vis_lh)] if vis_lh else [])
                for where, base, on, floor in grounds:
                    r = _contrast(on, base)
                    assert r >= floor, (f"[{name}] ‏{k} = {c[k]} لا يكاد يُرى فوق {where}: {r:.3f}:1 < {floor} — "
                                        "ارفع شفافيّتَه في gen_themes.py")
                    w, by = _weakest(code, on)
                    assert w >= read, (f"[{name}] الكودُ فوق ‏{k} = {c[k]} (فوق {where}) لا يُقرأ: {by} ‏{w:.2f}:1 < "
                                       f"{read} — خفِّف الطبقةَ في gen_themes.py")
        for k in (INACTIVE, *OCCURRENCES):
            r = _contrast(layer[SELECTION], layer[k])
            assert r >= APART, f"[{name}] التحديدُ لا يتميّز عن ‏{k}: {r:.2f}:1 < {APART} — لا يُعرف أيُّهما المحدَّد"
        for keys, *floors in STACKED:
            ground = ed
            for k in reversed(keys):
                ground = _over(c[k], ground)
            floor = floors[0 if name == "dark" else 1]
            w, by = _weakest(code, ground)
            assert w >= floor, (f"[{name}] الكودُ فوق {' فوق '.join(keys)} (طبقتان على الكلمة نفسها) لا يُقرأ: {by} "
                                f"‏{w:.2f}:1 < {floor} — خفِّف إحداهما في gen_themes.py")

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
            "الكود فيها — احذفه من gen_themes.py")
        term_bg = c.get("terminal.background", ed)
        for k, grounds in (("editor.findMatchBorder", (ed, cur)), ("editor.wordHighlightStrongBorder", (ed,)),
                           ("editorBracketMatch.border", (ed,)), ("terminal.findMatchBorder", (term_bg,))):
            for ground in grounds:
                r = _contrast(c[k][:7], ground)
                assert r >= NON_TEXT, f"[{name}] ‏{k} = {c[k]} فوق {ground}: {r:.2f}:1 < {NON_TEXT} — إطارٌ لا يُرى"

        # علاماتُ الخريطة المصغّرة والمسطرة.
        marks = {k: _contrast(_over(c[k], ed), ed) for k in (*FIND_MARKS, *OCCURRENCE_MARKS)}
        for k, r in marks.items():
            assert r >= NON_TEXT, f"[{name}] علامةُ ‏{k} = {c[k]} لا تُرى فوق المحرّر: {r:.2f}:1 < {NON_TEXT}"
        weakest_find = min(FIND_MARKS, key=marks.get)
        strongest_occ = max(OCCURRENCE_MARKS, key=marks.get)
        assert marks[weakest_find] >= marks[strongest_occ], (
            f"[{name}] علامةُ البحث ‏{weakest_find} ({marks[weakest_find]:.2f}:1) أخفى من علامة التكرارات ‏{strongest_occ} "
            f"({marks[strongest_occ]:.2f}:1) — ما يُبحث عنه يضيع بين التكرارات")

        # الطرفيّة: لا يُضبط فيها لونُ نصّ النتيجة، فنتيجتُها شفّافةٌ ونصُّها يُقرأ فوقها؛ وتحديدُها تحديدُ المحرّر.
        assert c["terminal.selectionBackground"] == c[SELECTION], (
            f"[{name}] تحديدُ الطرفيّة {c['terminal.selectionBackground']} غيرُ تحديد المحرّر {c[SELECTION]}")
        t_cur, t_other = _over(c["terminal.findMatchBackground"], term_bg), _over(c["terminal.findMatchHighlightBackground"], term_bg)
        r = _contrast(c.get("terminal.foreground", c["editor.foreground"]), t_cur)
        assert r >= AA_MIN, f"[{name}] نصُّ الطرفيّة فوق نتيجة البحث: {r:.2f}:1 < {AA_MIN}"
        r = _contrast(t_other, term_bg)
        assert r >= TERMINAL_OTHER[name], (f"[{name}] بقيّةُ نتائج الطرفيّة {c['terminal.findMatchHighlightBackground']} "
                                           f"لا تكاد تُرى: {r:.2f}:1 < {TERMINAL_OTHER[name]}")
        assert _contrast(t_cur, term_bg) > r, (
            f"[{name}] نتيجةُ الطرفيّة الحاليّة {c['terminal.findMatchBackground']} أخفى من البقيّة — انقلب ترتيبُهما")
        r = _contrast(t_cur, t_other)
        assert r >= CURRENT_APART, f"[{name}] نتيجةُ الطرفيّة الحاليّة لا تتميّز عن البقيّة: {r:.2f}:1 < {CURRENT_APART}"
