# -*- coding: utf-8 -*-
"""فحصُ ورقة الهويّة `patches/mihrab-identity.css` [VA-05]: أصنافُنا وحدَها (ومنبعيّةٌ معلَنةٌ مثبَّتةٌ بعقد L1)،
وبلا خاصّيّةٍ اتّجاهيّة ولا تداخلٍ ولا قاعدةِ @ غيرِ شرطيّة. وجدولُ أصناف الهويّة `IDENTITY_CLASSES` في المساعد
`_css.py`، يقرؤه هذا الحارسُ وحارسُ ورقة الاتّجاه (‏patches/mihrab_rtl_css.py) وحارسُ الحقن (‏build/patch_workbench_rtl.py).

منقولٌ من css_layer.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.mihrab_identity_css` (ثانية)،
و`--where patches/mihrab-identity.css` يسرده.
"""
import os

from lint_checks._css import IDENTITY_CLASSES, _css_rules_in_context, _strip_css_comments
from lint_checks._framework import M, ROOT, _read, check


@check("mihrab-identity.css [VA-05]: هويّةٌ خالصةٌ — أصنافُنا وحدَها وبلا خاصّيّةٍ اتّجاهيّة",
       subject="patches/mihrab-identity.css", reads=["patches/manifest.py"])
def _identity_css_lint():
    """يحرس **الحدَّين** اللذين يجعلان فصلَ الورقتين صادقًا لا محاسبيًّا.

    الفصلُ بلا حارسٍ يصير بابًا خلفيًّا: قاعدةُ اتّجاهٍ تُكتَب هنا فتنجو من قصر `[dir="rtl"]`
    المفروضِ على الورقة الأخرى — أي أنّ التنظيمَ نفسَه يصير ثغرة. فالشرطان:

      ‏(١) **كلُّ محدّدٍ يستهدف صنفًا نملكه.** فلا قاعدةَ عالميّةٌ تمسّ عنصرًا منبعيًّا. وهذا
          هو ما يُبرّر غيابَ `[dir="rtl"]` أصلًا: لا سطحَ للتسرّب.
      ‏(٢) **لا خاصّيّةَ اتّجاهيّةً واحدة.** `direction`/`text-align`/`float`/`clear`، والحوافُّ
          والحشواتُ والإزاحاتُ **الفيزيائيّةُ الجانبيّة** (`left`/`right`). أمّا `margin: 0 auto`
          فمتماثلٌ حول المحور ⇒ لا اتّجاه فيه، ويُقبَل.
    """
    import re
    path = os.path.join(ROOT, M.IDENTITY_CSS)
    text = _read(path)
    assert text.count("{") == text.count("}"), "أقواس CSS غير متوازنة في ورقة الهويّة"
    # الاستثناءُ المنبعيُّ ضيّقٌ ومحروس: كلُّ صنفٍ فيه مثبَّتٌ بعقد L1 (وإلّا صارت قاعدتُه خاملةً بصمت إن أعاد
    # المنبعُ تسميتَه)، ولا يدخله صنفٌ نملكه.
    _IDENTITY_UPSTREAM = [t for t, _w, _d in getattr(M, "IDENTITY_UPSTREAM_TARGETS", ())]
    def _pinned(t, contracts=M.UPSTREAM_CONTRACTS):
        # بحدود الصنف: إبرةٌ فيها «codicon-vscode-insiders» لا تثبّت «codicon-vscode».
        bound = re.compile(r"(?<![\w-])" + re.escape(t) + r"(?![\w-])")
        if any(bound.search(n) for _r, n, _w in contracts):
            return True

        def has(rel, sub):
            return any(r == rel and sub in n for r, n, _w in contracts)
        # صنفُ رمزٍ (‏codicon-<المعرّف>) لا يَرِد حرفيًّا: يُشتقّ من سطر تسجيله بقالب iconsStyleSheet.ts وباني الأصناف
        # في themables.ts — فالثلاثةُ معًا، كلٌّ في ملفّه، تثبّته.
        ident = t[len("codicon-"):]
        return (t.startswith("codicon-") and has("src/vs/base/common/codiconsLibrary.ts", f"register('{ident}', ")
                and has("src/vs/platform/theme/browser/iconsStyleSheet.ts",
                        ".codicon-${css.className(contribution.id)}:before {")
                and has("src/vs/base/common/themables.ts", "'codicon-' + id"))
    _derived = [("src/vs/platform/theme/browser/iconsStyleSheet.ts", ".codicon-${css.className(contribution.id)}:before {", ""),
                ("src/vs/base/common/themables.ts", "'codicon-' + id", "")]
    assert not _pinned("codicon-vscode", [("a.ts", "'codicon-vscode-insiders'", "")]), (
        "_pinned يثبّت صنفًا بجزءٍ من صنفٍ أطول — «codicon-vscode» من «codicon-vscode-insiders» [VA-05]")
    assert not _pinned("codicon-vscode", [("src/other.ts", "register('vscode', 0x1)", "")] + _derived), (
        "_pinned يقبل سطرَ تسجيلٍ من ملفٍّ آخر غير codiconsLibrary.ts [VA-05]")
    assert _pinned("codicon-vscode", [("src/vs/base/common/codiconsLibrary.ts", "register('vscode', 0x1)", "")] + _derived)
    for t in _IDENTITY_UPSTREAM:
        assert _pinned(t), (
            f"الصنفُ المنبعيّ «{t}» في IDENTITY_UPSTREAM_TARGETS بلا عقدٍ في UPSTREAM_CONTRACTS — قاعدتُه في "
            f"{M.IDENTITY_CSS} تخمد بصمت إن أعاد المنبعُ تسميتَه؛ أضِف عقدًا [VA-05]")
        assert t not in IDENTITY_CLASSES, f"«{t}» مملوكٌ ومنبعيٌّ معًا — احذفه من أحد الجدولين [VA-05]"
    def _upstream_part_ok(part):
        # صنفٌ منبعيٌّ معلَنٌ في محدِّدٍ مركّبٍ واحد. و‏predefined-file-icon يعمّ رموزَ كلّ المحرّرات (تبويبُ الطرفيّة
        # وغيرُه)، فلا يكفي وحده: يُقبل مقرونًا في المركّب نفسه بصنفٍ منبعيٍّ آخر (رمزِ VS Code).
        for comp in re.split(r"[\s>+~]+", part):
            hits = [t for t in _IDENTITY_UPSTREAM if re.search(r"\." + re.escape(t) + r"(?![\w-])", comp)]
            if any(t != "predefined-file-icon" for t in hits):
                return True
        return False
    assert not _upstream_part_ok(".predefined-file-icon::before"), (
        "VA-05 يقبل «.predefined-file-icon» وحده — قاعدةٌ تُفرغ رموزَ كلّ المحرّرات تمرّ [VA-05]")
    assert _upstream_part_ok(".predefined-file-icon.codicon-vscode::before") or "codicon-vscode" not in _IDENTITY_UPSTREAM
    body = _strip_css_comments(text)
    # القواعدُ في **كلّ عمق**: قراءةُ المستوى الأعلى وحده كانت تُعفي ما تحت ‏@media من الشرطَين كليهما
    # (محدِّدًا وخاصّيّاتٍ). ولا يُقبل من قواعد @ إلّا الشرطيّة (‏@media و‏@supports)؛ أمّا ‏@font-face و‏@keyframes
    # و‏@import فلا تستهدف صنفًا، فتفلت من الشرط الأوّل.
    rules = _css_rules_in_context(body)
    selectors = [s for s, _d, _a in rules if s]
    decls = [d for _s, d, _a in rules]
    # ولا تداخلَ أصليًّا (‏`.a { margin-left: 4px; & .b {…} }`): الإعلانُ قبل القاعدة الداخليّة يصير جزءًا من نصّ
    # محدِّدها فيفلت من فحص الخاصّيّات (مراجعةُ الاختبارات). الورقةُ مسطّحة، والشرطُ يُكتَب بـ@media.
    nested = [" ".join(s.split())[:60] for s in selectors if ";" in s or "&" in s]
    assert not nested, (
        f"تداخلُ CSS في {M.IDENTITY_CSS}: «{nested[0]}» — اكتب القاعدةَ الداخليّة مسطّحةً بمحدِّدها الكامل، "
        "فالإعلانُ قبلها يفلت من فحص الخاصّيّات الاتّجاهيّة [VA-05]")
    at_rules = sorted(set(re.findall(r"@[\w-]+", body)) - {"@media", "@supports"})
    assert not at_rules, (
        f"قاعدةُ @ غيرُ شرطيّةٍ في {M.IDENTITY_CSS}: {', '.join(at_rules)} — الورقةُ لا تحمل إلّا قواعدَ "
        "على أصنافٍ معلَنة، مغلَّفةً بـ@media/@supports عند الحاجة [VA-05]")
    assert selectors, f"{M.IDENTITY_CSS} بلا قواعد — الفصلُ بلا محتوًى فصلٌ صوريّ"
    for sel in selectors:
        for part in sel.split(","):
            part = part.strip()
            if not part:
                continue
            assert any(idc in part for idc in IDENTITY_CLASSES) or _upstream_part_ok(part), (
                f"محدّدٌ في {M.IDENTITY_CSS} لا يستهدف صنفَ هويّةٍ مملوكًا: «{part[:60]}» — "
                f"أصنافُ الهويّة المعلَنة: {', '.join(IDENTITY_CLASSES)}، والمنبعيّةُ المعلَنة: "
                f"{', '.join(_IDENTITY_UPSTREAM) or '—'} (‏IDENTITY_UPSTREAM_TARGETS)")
            assert "[dir=" not in part, (
                f"محدّدٌ مقصورٌ على اتّجاهٍ في ورقة الهويّة: «{part[:60]}» — مكانُه {M.CSS_PATCH}")
    # الخاصّيّاتُ الاتّجاهيّة المحظورة. `margin`/`padding` تُفحَص بالاختصار الجانبيّ وحدَه:
    # `margin: 0 auto` و`margin-bottom` غيرُ اتّجاهيّتَين، و`margin-left` اتّجاهيّة.
    # ‏`transform:` في القائمة **عن قصدٍ لا احتياطًا**: `scaleX(-1)` هو أداةُ القلب الأولى
    # في هذا المستودع (القاعدتان ٨ و٢٢ في ورقة الاتّجاه) — فقاعدةُ هويّةٍ تقلب رمزًا به
    # كانت تمرّ من الباب الخلفيّ نفسِه الذي بُني هذا الحارسُ لسدّه.
    BANNED = ("direction:", "text-align:", "float:", "clear:", "unicode-bidi:",
              "writing-mode:", "text-indent:", "flex-direction:", "order:", "transform:",
              "margin-left:", "margin-right:", "padding-left:", "padding-right:",
              "border-left:", "border-right:", "left:", "right:", "inset:", "inset-inline",
              "margin-inline", "padding-inline")
    for d in decls:
        flat = "".join(d.split()).lower()
        for prop in BANNED:
            assert prop not in flat, (
                f"خاصّيّةٌ اتّجاهيّةٌ «{prop.rstrip(':')}» في {M.IDENTITY_CSS} — "
                f"ورقةُ الهويّة لا تحمل اتّجاهًا؛ مكانُها {M.CSS_PATCH} [VA-05]")
