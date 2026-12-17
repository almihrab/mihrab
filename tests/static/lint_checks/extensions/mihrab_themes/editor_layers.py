# -*- coding: utf-8 -*-
"""[THM-01] طبقاتُ التحديد والبحث فوق محرّر سمتَي محراب: تُرى، والكودُ فوقها يُقرأ.

كلُّ طبقةٍ تحت النصّ تُضعف الكودَ فوقها بقدر ما تُرى، فلكلّ طبقةٍ حدّان معًا: فرقُها عن المحرّر (وعن السطر الحاليّ
إن ظهرت وليس في المحرّر تحديد) وأضعفُ لون كودٍ فوقها. والحدُّ هو الأعلى من حدّ الخطّة وقيمةِ السمة المقيسة ناقصَ
هامشٍ صغير، فتغييرٌ يُضعف طبقةً يحمرّ هنا ويقول أيَّ حدٍّ سقط.

الشفّافُ (‏#RRGGBBAA) يُدمج فوق ما تحته كما يفعل المتصفّح: قناةً قناة في sRGB، ثمّ تقريبٌ إلى بايت (‏round في
Python؛ يبتعد عن المتصفّح ‎±1‎ في القناة، أي نحو ‎0.01‎ من التباين — وكلُّ هامشٍ هنا أوسع). والتحديدُ يُقاس على المحرّر
وحده: السطرُ الحاليّ لا يُرسَم في المتن ما دام في المحرّر تحديدٌ غيرُ فارغ (‏currentLineHighlight.ts — عقدٌ في L1).

والحدودُ للمحرّر المركَّز: تكراراتُ التحديد تُرسَم بنصف شفافيّتها حين يفقد المحرّرُ التركيز (‏highlightDecorations.ts —
عقدٌ في L1)، وذاك خفوتٌ مقصودٌ في المنبع.

‏[THM-01d] والطبقاتُ حين تجتمع على النصّ نفسه تُقاس بترتيب رسمها في المنبع، من بياناتٍ لا من صيغة:
‏tests/static/editor_layer_stacks.json (وسيقرؤها اختبارُ أداة لون المحرّر في ‏THM-01b). والمحرّرُ يرسم الزخارفَ فوق التحديد
ولا يضع تكرارَ التحديد عليه: فتراكبٌ يخالف ذلك في البيانات يرفضه الحارس، وتراكبٌ يرسمه المحرّرُ وليس فيها يطلبه.
وسماتُ التباين العالي لا تُقاس هنا: لها حارسُها ومفتاحُ ‏selectionForeground.
"""
import itertools
import json
import os

from lint_checks._contrast import AA_MIN, _contrast, _parse_hex
from lint_checks._framework import ROOT, check

EXT = "extensions/mihrab-themes"
THEMES = {"dark": "themes/mihrab-dark-color-theme.json", "light": "themes/mihrab-light-color-theme.json"}
NON_TEXT = 3.0  # ‏WCAG 1.4.11: إطارٌ أو علامةٌ تدلّ على حالة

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
# ‏[THM-01d] التراكباتُ الواقعيّة: من البيانات المشتركة (انظر رأسَ الملفّ).
STACKS_FILE = "tests/static/editor_layer_stacks.json"
LINE = "line"
MANY = "many:"
# أقصى بُعدٍ بين ‏measured والقياس (تقريبٌ إلى رقمين)، وما يُقبل من هامش الحدّ دون المقيس: بين 0.05 و0.10 لكلّ تراكب.
# (والبياناتُ تضع 0.10، و0.05 للاستثناءين والدَّين المسمّى: أضيقُ الحدود، فلا تسوء قبل رفعها — اختيارٌ لا يفرضه الحارس.)
# حدٌّ أوسعُ لا يحرس شيئًا، وأضيقُ يحمرّ بفرق تقريب.
MEASURED_TOLERANCE = 0.01
MIN_MARGIN, MAX_MARGIN = 0.05, 0.10
# صنفُ كلّ مفتاح، ومرتبةُ رسمه من المنبع (عقودٌ في L1): السطرُ الحاليّ والتحديدان قاعدةٌ واحدة (0)، ثمّ تكرارُ التحديد (1)،
# ثمّ تظليلُ الكلمة (2)، ثمّ بقيّةُ النتائج (3، ‏zIndex 10) — إلّا فوق ألف نتيجة (‏`many:`) فتفقد zIndex وتنزل باسم صنفها
# (‏findMatch) تحت التكرار وتظليل الكلمة (0.5).
_CLASS = {LINE: "line", SELECTION: "sel", INACTIVE: "ina", OCCURRENCES[0]: "occ",
          **{k: "word" for k in OCCURRENCES[1:]}, OTHER_MATCHES: "other"}
_RANK = {"line": 0, "sel": 0, "ina": 0, "occ": 1, "word": 2, "other": 3}
_KEYS = {"line": [LINE], "sel": [SELECTION], "ina": [INACTIVE], "occ": [OCCURRENCES[0]], "word": list(OCCURRENCES[1:]),
         "other": [OTHER_MATCHES]}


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
    if sum(c != "line" for c in classes) < 2:
        return "طبقةٌ واحدة (والسطرُ الحاليّ أرضٌ لا طبقة) — تُقاس في ‏FLOORS"
    ranks = [0.5 if c == "other" and many else _RANK[c] for c in classes]
    if ranks != sorted(ranks) or len(set(ranks)) != len(ranks):
        return (f"ليست بترتيب الرسم: مراتبُها {ranks}، والمطلوبُ تصاعدٌ بلا تكرار — السطرُ والتحديدان 0 (قاعدةٌ واحدة)، "
                "تكرارُ التحديد 1، تظليلُ الكلمة 2، بقيّةُ النتائج 3 (و0.5 في ‏many:)")
    if ranks[0] == 0 and "occ" in classes:
        return "تكرارُ التحديد لا يُرسَم على التحديد ولا على السطر الحاليّ"
    return None


def _every_drawable():
    """كلُّ تراكبٍ يرسمه المحرّر ‏{(أصناف, many)}: يولَّد من القاعدة نفسِها ليُطلب كلٌّ منه في البيانات. و`many:` لا يُعَدّ إلّا
    حين تكون بقيّةُ النتائج تحت شيء — وإلّا فهو نظيرُه بلا ‏many:."""
    out = set()
    for base in (None, "line", "sel", "ina"):
        for top in itertools.product((False, True), repeat=3):
            for many in (False, True):
                cls = [c for c, on in zip(("occ", "word", "other"), top) if on]
                if many:
                    if "other" not in cls or cls == ["other"]:
                        continue
                    cls = ["other"] + [c for c in cls if c != "other"]
                cls = ([base] if base else []) + cls
                st = {"id": (MANY if many else "") + "+".join(cls), "layers": [_KEYS[c] for c in cls]}
                if _drawable(st) is None:
                    out.add((tuple(cls), many))
    return out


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
       reads=["extensions/mihrab-themes/themes", "extensions/mihrab-themes/package.json", STACKS_FILE])
def _editor_layers():
    ext = os.path.join(ROOT, *EXT.split("/"))
    pkg = json.load(open(os.path.join(ext, "package.json"), encoding="utf-8"))
    # شاهدُ العدّ: كلُّ سمةٍ غيرِ عالية التباين تعلنها الحزمة تُقاس هنا، ولا سمةَ تُقاس لا تعلنها — سمةٌ جديدةٌ أو
    # أُعيدت تسميتُها كانت ستسقط من القياس بصمت.
    regular = {t["path"].lstrip("./") for t in pkg["contributes"]["themes"] if not t.get("uiTheme", "").startswith("hc")}
    assert regular == set(THEMES.values()), (
        f"سماتُ الحزمة غيرُ عالية التباين {sorted(regular)} ليست ما يقيسه الحارس {sorted(THEMES.values())} — "
        "حدِّث THEMES وFLOORS في editor_layers.py")
    data = json.load(open(os.path.join(ROOT, *STACKS_FILE.split("/")), encoding="utf-8"))
    stacks = data["stacks"]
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
    assert have <= want, (f"{STACKS_FILE}: تراكبُ ‏many: لا يختلف عن نظيره بلا many: (بقيّةُ النتائج في أعلاه): "
                          f"{', '.join(sorted(map(show, have - want)))}")
    assert want <= have, (f"{STACKS_FILE}: تراكبٌ يرسمه المحرّرُ وليس في البيانات: {', '.join(sorted(map(show, want - have)))} "
                          "— أضِفه بحدّه")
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
        for st in stacks:
            worst = None
            for combo in itertools.product(*st["layers"]):
                ground = ed
                for k in combo:
                    ground = lh if k == LINE else _over(c[k], ground)
                w, by = _weakest(code, ground)
                if worst is None or w < worst[0]:
                    worst = (w, by, combo)
            w, by, combo = worst
            floor = st["floor"][name]
            assert w >= floor, (f"[{name}] الكودُ فوق طبقاتٍ من الأسفل: {' ثمّ '.join(combo)} ({st['id']}: {st['what']}) "
                                f"لا يُقرأ: {by} ‏{w:.3f}:1 < {floor} — خفِّف إحداها في gen_themes.py")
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
