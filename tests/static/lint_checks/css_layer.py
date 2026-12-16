# -*- coding: utf-8 -*-
"""L0-6: طبقةُ CSS — أوراقُ محراب الثلاث (‏mihrab-rtl.css وmihrab-identity.css وmihrab-glass.css) وما يُحقَن معها:
قصرُ القواعد على RTL وأصنافِ الهويّة، وبوّابةُ الزجاج، وقيمُ الورقة وتباينُها فوق السمتين وفوق النافذة الشفّافة،
ولونُ التطبيق ومظهرُ الزجاج في امتداد الترحيب؛ ومعها ما جاورها في القسم: لقطةُ L1، ومحرّرُ الدمج، وإبرازُ
يونيكود، والخطُّ العربيّ المحزوم ووصلُه، وصندوقُ رسالة الالتزام، ووحدةُ التصحيح، وحدودُ الكلمة.

منقولٌ من lint_patchers.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
وفحوصُ النافذة الشفّافة ولون التطبيق ومظهر الزجاج تبدّل `_contrast` و`_glass_values` بـ`patched(...)` لا
بـ`globals()`: يبدّلهما في كلِّ وحدةٍ تحمل نسختَهما، فقارئٌ لهما خارج هذه الوحدة يرى المبدَّلَ أيضًا.
"""
import json
import os
import re
import subprocess
import sys

from lint_checks._contrast import AA_MIN, _contrast, _parse_hex, colors_of
from lint_checks._css import (
    BACKDROP_QUERY, _css_decls, _css_rules_any_depth, _css_rules_in_context, _glass_backdrop_split, _glass_body,
    _glass_theme_classes, _is_shape_rule, _split_selector_list, _strip_css_comments)
from lint_checks._metrics import _upstream_round
from lint_checks.card import _INACTIVE_BUTTON_HOVER_TC  # استثناءا حارسَي التكديس والتمويه [GP-02]
from lint_checks.core import BUILD, M, ROOT, _read, check, patched

# أصنافُ الهويّة المحقونة — من المانيفست لا نسخةً محلّيّة [VA-05].
IDENTITY_CLASSES = M.IDENTITY_CLASSES


@check("لقطة L1 مواكِبة لوسم المنبع المثبَّت (upstream.json)",
       subject="tests/apply/snapshot/SNAPSHOT_TAG.txt", reads=["upstream.json"])
def _snapshot_matches_upstream():
    # يُغلق حلقيّة L1-في-CI: لو رُقِّي المنبع دون refresh_snapshot، يصير الفحص على لقطة
    # قديمة بلا معنى. نُلزِم أنّ وسم اللقطة = وسم upstream.json (وإلّا: حدِّث اللقطة).
    tag_file = os.path.join(ROOT, "tests", "apply", "snapshot", "SNAPSHOT_TAG.txt")
    up_file = os.path.join(ROOT, "upstream.json")
    # ‏اللقطةُ متتبَّعة، فغيابُها مسارٌ خاطئ لا «فرعٌ بلا لقطة»: نقلُ `apply/` دون تحديث هذا السطر
    # كان سيُحوِّل الفحصَ إلى نجاحٍ صامت [TST-02].
    assert os.path.isfile(tag_file), "لا %s — هل نُقلت اللقطة؟" % os.path.relpath(tag_file, ROOT)
    assert os.path.isfile(up_file), "لا upstream.json في الجذر %s" % ROOT
    up_tag = json.load(open(up_file, encoding="utf-8")).get("vscodium", {}).get("tag", "")
    snap_tag = ""
    for line in open(tag_file, encoding="utf-8"):
        if "tag:" in line:
            snap_tag = line.split("tag:", 1)[1].strip()
            break
    assert snap_tag == up_tag, (
        f"لقطة L1 ({snap_tag}) ≠ وسم المنبع ({up_tag}) — شغّل `python tests/apply/refresh_snapshot.py` بعد ترقية المنبع؛ "
        "لا تحرّر SNAPSHOT_TAG.txt باليد: يخضرّ الفحصُ واللقطةُ قديمة")


@check("mihrab-rtl.css: أقواس متوازنة وكلّ قاعدة مقصورة على [dir=rtl]",
       subject="patches/mihrab-rtl.css", reads=["patches/manifest.py"])
def _css_lint():
    css_path = os.path.join(ROOT, M.CSS_PATCH)
    text = _read(css_path)
    assert text.count("{") == text.count("}"), "أقواس CSS غير متوازنة"
    body = _strip_css_comments(text)
    # استخرج المحدّدات على المستوى الأعلى (قبل كلّ '{' بعمق 0)
    selectors, depth, buf = [], 0, []
    for ch in body:
        if ch == "{":
            if depth == 0:
                selectors.append("".join(buf).strip())
                buf = []
            depth += 1
        elif ch == "}":
            depth -= 1
            buf = []
        elif depth == 0:
            buf.append(ch)
    selectors = [s for s in selectors if s]
    assert len(selectors) >= 15, f"عدد قواعد CSS منخفض بشكل مريب: {len(selectors)}"
    for sel in selectors:
        # تخطَّ القواعد الشرطيّة (@media/@supports…) — محدّداتها الداخليّة تُفحَص بذاتها.
        if sel.lstrip().startswith("@"):
            continue
        # افحص **كلّ جزء بفاصلة** لا السلسلة كاملةً: «.foo, [dir=rtl] .bar» يحوي [dir=rtl]
        # لكنّ .foo عالميّ متسرّب — الفحص على المجموع يمرّره خطأً (نجاح كاذب).
        for part in sel.split(","):
            part = part.strip()
            if not part:
                continue
            # **لا استثناءَ بعد اليوم** [VA-05]: كان هنا إعفاءٌ لأصناف الهويّة، وقد نُقِلت
            # قواعدُها إلى `patches/mihrab-identity.css`. فصارت هذه الورقةُ **اتّجاهًا خالصًا**
            # وصار الشرطُ مطلقًا. وقاعدةُ هويّةٍ تُكتَب هنا سهوًا تسقط هنا صراحةً.
            assert '[dir="rtl"]' in part, (
                f"جزء محدّد غير مقصور على RTL (تسرّب عالميّ): «{part[:60]}» ضمن «{sel[:40]}…» — "
                f"إن كانت قاعدةَ هويّةٍ لا اتّجاه فمكانُها {M.IDENTITY_CSS} [VA-05]")
    # وحارسٌ معاكس: الأصنافُ نفسُها لا تعود إلى هنا من الباب الآخر.
    for idc in IDENTITY_CLASSES:
        assert idc not in body, (
            f"صنفُ هويّةٍ «{idc}» عاد إلى {M.CSS_PATCH} — مكانُه {M.IDENTITY_CSS} [VA-05]")


@check("محرّرُ الدمج [SC-02]: انعكاسُ اللوحات مقبولٌ عن قياس — فلا قاعدةَ تردُّه بيدٍ",
       subject="patches/mihrab-rtl.css")
def _merge_editor_not_flipped_back():
    """يحرس القرارَ التاسع في `docs/rtl/typography-decisions.md` **ساكنًا**.

    القرارُ بالقبول قرارُ **إبقاءٍ**، وأخطرُ ما يصيبه أن يُنقَض ضمنًا بيدٍ حسنةِ النيّة:
    يقرأ أحدُهم القاعدةَ 3 (لوحا الفرق يُثبَّتان LTR) فيقيس عليها محرّرَ الدمج ويضيف
    قاعدةً «تُصلِح» الانعكاس — فيُلغى قرارٌ مبنيٌّ على قياسٍ حيٍّ بسطرٍ لا قياسَ خلفه.

    والقلبُ هنا **مشتقٌّ من `dir=rtl` على الجذر وحدَه**؛ فما يُمنَع هو **ردُّه يدويًّا**:
    ‏`direction` أو `flex-direction: row-reverse` أو `order` على حاويات اللوحات.
    والمنعُ على `mihrab-rtl.css` — الورقةُ الوحيدةُ التي تملك سطحَ العناصر المنبعيّة.
    """
    body = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    import re as _re
    # ‏**شاهدُ تفعيلٍ موجَبٌ قبل التأكيد السالب.** حكمُ هذا الفحص كلُّه «لا قاعدةَ تفعل
    # كذا»، والصوابُ **ألّا توجد** كتلةُ `.merge-editor` أصلًا — فالقرارُ قرارُ إبقاء.
    # فلا يصلح وجودُ الكتلة شاهدًا، ويصلح **أنّ المِسطرة ترى الورقة**: بلا كتلةٍ واحدةٍ
    # مُحلَّلةٍ يمرّ الفحصُ أخضرَ سواءٌ أكانت الورقةُ نظيفةً أم كان المحلِّلُ أعمى (انتقلت
    # الورقةُ، أو كُتبت بصياغةٍ متداخلةٍ لا يفهمها التعبيرُ النمطيّ). وهما حالان لا
    # يفرّق بينهما إلّا هذا التوكيد.
    blocks = [(m.group(1), m.group(2)) for m in _re.finditer(r"([^{}]*)\{([^{}]*)\}", body)]
    assert len(blocks) >= 20, (
        f"‏{len(blocks)} كتلةً فقط حُلِّلت من {M.CSS_PATCH} — المِسطرةُ لا ترى الورقة، "
        "وكلُّ تأكيدات هذا الفحص السالبةِ بعدها تمرّ على العمى لا على النظافة [SC-02].")
    touching = [b for b in blocks if "merge-editor" in b[0]]
    # كلُّ كتلةٍ محدِّدُها يمسّ `.merge-editor`: يُفحَص متنُها لا اسمُها.
    for sel, decls in touching:
        for prop, bad in (("direction", None),
                          ("flex-direction", "row-reverse"),
                          ("order", None)):
            hit = _re.search(r"(?<![\w-])" + prop + r"\s*:\s*([^;]+)", decls)
            if not hit:
                continue
            val = hit.group(1).strip()
            if bad is not None and bad not in val:
                continue
            raise AssertionError(
                f"قاعدةٌ تردُّ انعكاسَ محرّر الدمج يدويًّا: «{sel.strip()[:60]}» ⇐ {prop}: {val} — "
                "القرارُ التاسع [SC-02] قبِل الانعكاسَ عن قياسٍ حيّ (كلُّ لوحةٍ تحمل اسمَها ظاهرًا، "
                "فالموضعُ زائدٌ عن الاسم). إن كان معك قياسٌ ينقضه فانقض القرارَ في الوثيقة أوّلًا.")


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


_SESSIONS_WB = "src/vs/sessions/browser/workbench.ts"
_SESSIONS_PATCHER = "build/patch_sessions_identity.py"


def _sessions_identity_errors(patched, base):
    """أخطاءُ استيراد ورقة الهويّة في workbench.ts لنافذة الوكلاء بعد الترقيع: سطرٌ واحد، يشير إلى نسخة media/
    التي تنسخها `shell_assets` (‏apply.py: ‏MEDIA)، وبعد كلّ أوراق النافذة نفسِها كي تفوز عند تساوي الخصوصيّة."""
    import posixpath
    errs = []
    lines = patched.replace("\r\n", "\n").split("\n")
    ours = [i for i, ln in enumerate(lines) if re.match(r"import '[^']*/" + re.escape(base) + r"';", ln)]
    if len(ours) != 1:
        return [f"استيرادُ «{base}» في {_SESSIONS_WB} وقع {len(ours)} مرّةً لا مرّةً واحدة"]
    spec = re.match(r"import '([^']+)'", lines[ours[0]]).group(1)
    media = re.search(r'^MEDIA = "([^"]+)"', _read(os.path.join(ROOT, "patches", "apply.py")), re.M).group(1)
    target = posixpath.normpath(posixpath.join(posixpath.dirname(_SESSIONS_WB), spec))
    if target != f"{media}/{base}":
        errs.append(f"الاستيرادُ يشير إلى {target} لا إلى {media}/{base} حيث تنسخها shell_assets — esbuild "
                    "لن يجدها")
    own = [i for i, ln in enumerate(lines) if re.match(r"import '\./media/[^']+\.css';", ln)]
    if not own or ours[0] < max(own):
        errs.append("استيرادُ ورقة الهويّة ليس بعد أوراق نافذة الوكلاء — لا تفوز عند تساوي الخصوصيّة")
    return errs


def _sessions_identity_wired(base, inj):
    """ورقةُ الهويّة تبلغ نافذةَ الوكلاء [VA-05 · BR-07]: حزمتُها مستقلّةٌ لا تستورد workbench.ts المحرّر.
    خطوةٌ في الخطّة بعد `shell_assets` (ينفّذها `patches/apply.py` في البناء) ← سلوكُه على اللقطة
    (‏مكانُ الاستيراد ومسارُه، وidempotent) ← وشاهدُ L2 على ‏sessions.desktop.main.css."""
    import tempfile
    step = ("patcher", _SESSIONS_PATCHER, _SESSIONS_WB)
    steps = list(M.APPLY_STEPS)
    assert step in steps, f"لا خطوةَ {step} في APPLY_STEPS — ورقةُ الهويّة لا تبلغ نافذةَ الوكلاء [VA-05]"
    assert steps.index(("shell", "shell_assets", None)) < steps.index(step), (
        "خطوةُ نافذة الوكلاء قبل shell_assets — الاستيرادُ يشير إلى ورقةٍ لم تُنسَخ بعد [VA-05]")
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_SESSIONS_WB.split("/")))
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "workbench.ts")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(snap)
        runs = [subprocess.run([sys.executable, "-B", os.path.join(ROOT, _SESSIONS_PATCHER), path],
                               capture_output=True) for _ in range(2)]
        patched = _read(path)
    assert all(r.returncode == 0 for r in runs), (
        f"{_SESSIONS_PATCHER} فشل على اللقطة: {runs[0].stderr.decode('utf-8', 'replace')[:200]}")
    errs = _sessions_identity_errors(patched, base)
    assert not errs, "؛ ".join(errs) + " [VA-05]"
    # الحارسُ يعضّ: استيرادٌ قبل أوراق النافذة، ومسارٌ لا تنسخ إليه shell_assets، واستيرادٌ مكرَّر.
    good = re.search(r"\nimport '[^']*/" + re.escape(base) + r"';[^\n]*", patched.replace("\r\n", "\n")).group(0)
    clean = patched.replace("\r\n", "\n").replace(good, "", 1)
    first = clean.index("\nimport './media/")
    for label, bad, frag in (
            ("قبل أوراق النافذة", clean[:first] + good + clean[first:], "ليس بعد أوراق"),
            ("مسارٌ آخر", patched.replace("/workbench/browser/media/", "/sessions/browser/media/"), "لا إلى"),
            ("مكرَّر", patched.replace(good, good + good), "مرّةً لا مرّةً واحدة")):
        assert any(frag in e for e in _sessions_identity_errors(bad, base)), (
            f"_sessions_identity_errors لا يعضّ على «{label}»")
    for probe in ("def _sessions_identity_css", "sheet.count(witness) >= _IDENTITY_SRC.count(witness)",
                  "assert cls in sheet"):
        assert probe in inj, (
            f"شاهدُ L2 على ورقة نافذة الوكلاء («{probe}») سقط من check_injected.py — لا دليلَ على وصولها [VA-05]")


@check("ورقة الهويّة [VA-05]: محقونةٌ في مسار البناء كلِّه — لا ملفًّا يتيمًا",
       subject="build/patch_workbench_rtl.py", reads=["patches/mihrab-identity.css", "patches/apply.py", "build/patch_sessions_identity.py", "tests/apply/snapshot/src/vs/sessions/browser/workbench.ts", "tests/bundle/check_injected.py", "patches/manifest.py"])
def _identity_css_wired():
    """ملفٌّ مُنشأٌ ولا يُنسَخ ولا يُستورَد **أسوأُ من عدمه**: يُقرأ في المستودع كأنّه يعمل.

    فالفصلُ لا يكتمل بإنشاء ملفّ، بل بأن يبلغ الحزمةَ. والمسارُ كلُّه: خطوةُ `shell_assets` في APPLY_STEPS
    (يطبّقها المنفِّذ في البناء والتشغيل الحيّ) ← المنفِّذُ ينسخ ‏`M.IDENTITY_CSS` إلى media/ (بايتاتُه يقيسها
    `_apply_shell_assets`) ← الاستيراد (‏`patch_workbench_rtl.py`).
    """
    base = os.path.basename(M.IDENTITY_CSS)
    assert ("shell", "shell_assets", None) in [tuple(x) for x in M.APPLY_STEPS], (
        "لا خطوةَ shell_assets في APPLY_STEPS — لا تُنسَخ الأوراقُ إلى media/ فورقةُ الهويّة يتيمة [VA-05]")
    wiring = [
        ("patches/apply.py", "m.IDENTITY_CSS", "نسخُها إلى media/ في المنفِّذ"),
        ("build/patch_workbench_rtl.py", "media/" + base, "استيرادُها في workbench.ts"),
    ]
    for rel, needle, what in wiring:
        text = _read(os.path.join(ROOT, rel))
        assert needle in text, f"{what}: لا ذكرَ لـ«{needle}» في {rel} — ورقةُ الهويّة يتيمة [VA-05]"
    # **وترتيبُ الاستيراد جزءٌ من العقد لا تفصيل**: ورقةُ الهويّة تأتي ثانيةً كي تفوز عند
    # تساوي الخصوصيّة. وعكسُ السطرين تغييرٌ صامتٌ لا يُسقِط بناءً ولا مِجَسًّا.
    wb = _read(os.path.join(ROOT, "build/patch_workbench_rtl.py"))
    i_rtl = wb.find("media/" + os.path.basename(M.CSS_PATCH))
    i_id = wb.find("media/" + base)
    assert 0 <= i_rtl < i_id, (
        "ترتيبُ استيراد الورقتين معكوسٌ في patch_workbench_rtl.py — الهويّةُ يجب أن تأتي "
        "بعد الاتّجاه كي تفوز عند تساوي الخصوصيّة [VA-05]")
    # **والوسمُ لا يكفي وحدَه للـidempotency بعد نموّ الرُقعة**: شجرةٌ رُقِّعت قبل VA-05
    # تحمل الوسمَ وتنقصها ورقةُ الهويّة، فالتخطّي بالوسم كان يترك الشعارَ غائبًا بلا خطأ.
    assert "IDENTITY_IMPORT in text" in wb, (
        "patch_workbench_rtl.py يتخطّى بالوسم وحدَه — شجرةٌ مُرقَّعةٌ بنسخةٍ أقدم لن تُكمَل، "
        "فتخرج ترويسةُ الترحيب بلا شعارٍ ولا رسالةَ خطأ [VA-05]")
    # **والمِجَسُّ الخامس**: مِجَسّات L2 هي دليلُ الوصول الوحيد بعد التحزيم — سقوطُها من
    # `check_injected.py` يترك الاستيرادَ بلا شاهد.
    inj = _read(os.path.join(ROOT, "tests/bundle/check_injected.py"))
    for cls in IDENTITY_CLASSES:
        assert cls in inj, (
            f"مِجَسُّ «{cls}» سقط من توكيدات L2 — لا دليلَ على وصول ورقة الهويّة [VA-05]")
    # كلُّ مِجَسٍّ باسمه لا الجدولُ وحده: الجدولُ يُذكَر في مِجَسَّي سطح المكتب والويب معًا، فسقوطُ أحدهما يخفى.
    for probe, where in (('CSS, witness, _IDENTITY_SRC.count(witness))', "حزمة سطح المكتب"),
                         ("css.count(witness) >= _IDENTITY_SRC.count(witness)", "ورقة الويب الثابتة")):
        assert probe in inj, (
            f"شواهدُ قواعد الهويّة على أصنافٍ منبعيّة سقطت من توكيدات L2 في {where} — لا دليلَ على وصولها [VA-05]")
    _sessions_identity_wired(base, inj)
    ident = _read(os.path.join(ROOT, M.IDENTITY_CSS))
    for cls, witness, what in M.IDENTITY_UPSTREAM_TARGETS:
        assert witness in ident, (
            f"شاهدُ L2 «{witness}» ({what}) ليس في {M.IDENTITY_CSS} — مِجَسٌّ يبحث عمّا لا نشحنه [VA-05]")


def _backdrop_patch_texts():
    """ما تكتبه ‏build/patch_window_backdrop.py في كلّ ملفّ (نصوصُها الجديدة موصولة) — من الوحدة نفسِها لا من مصدرها نصًّا."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_mihrab_patch_window_backdrop", os.path.join(ROOT, "build", "patch_window_backdrop.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return {rel.rsplit("/", 1)[1]: "\n".join(new for _old, new, _n in edits) for rel, _mark, edits in mod.FILES}


BACKDROP_RELEASES = ("10.0.19045", "10.0.22000", "10.0.22621", "10.0.26300", "24.6.0")
BACKDROP_VALUES = ("none", "clear", "blur", None, "acrylic")


def _backdrop_expected(os_, native, value, rel):
    """النوعُ الذي يجب أن تعيده ‏mihrabWindowBackdrop: ويندوز وماك بشريطٍ مخصَّص وحده؛ ‏none مُصمَتة؛ ‏clear بطلبه؛ وما سواهما
    (الغيابُ وقيمةٌ غريبة) زجاجُ النظام على ويندوز ١١ ‏22H2 (البناء ‎22621‎) فأحدث، وقبله مُصمَتة؛
    و‏[MAC-02] على ماك بلا شرط إصدار (رقمُ نواته ‏24.6.0 لا يُقاس ببناء ويندوز)."""
    if os_ not in ("win", "mac") or native or value == "none":
        return None
    if value == "clear":
        return "clear"
    return "blur" if os_ == "mac" or int(rel.split(".")[2]) >= 22621 else None


_BACKDROP_TABLE = []


def _backdrop_table():
    """يُشغِّل ‏mihrabWindowBackdrop كما تكتبها الرقعةُ (بلا أنواعها) بـnode على كلّ (النظام، أصليّ، القيمة، الإصدار) — مرّةً واحدة."""
    if _BACKDROP_TABLE:
        return _BACKDROP_TABLE[0]
    wt = _backdrop_patch_texts()["windows.ts"]
    i = wt.index("export function mihrabWindowBackdrop(")
    fn = wt[i:wt.index("\n}\n", i) + 2]
    js = re.sub(r"^export function mihrabWindowBackdrop\(configurationService: IConfigurationService\): [^{]+\{",
                "function mihrabWindowBackdrop(configurationService) {", fn)
    js = js.replace("getValue<unknown>(", "getValue(")
    assert js.startswith("function mihrabWindowBackdrop(configurationService) {") and "<" not in js, (
        f"توقيعُ mihrabWindowBackdrop تغيّر فلا يُشغَّل: {fn[:120]}")
    cases = [[w, n, v, r] for w in ("win", "mac", "linux") for n in (False, True) for v in BACKDROP_VALUES for r in BACKDROP_RELEASES]
    script = ("const C=JSON.parse(process.argv[1]);const out={};for(const [w,n,v,r] of C){"
              "const isWindows=w==='win',isMacintosh=w==='mac';const hasNativeTitlebar=()=>n;const release=()=>r;"
              "const configurationService={getValue:k=>k==='mihrab.appearance.windowBackdrop'?(v??undefined):undefined};"
              "const f=eval('('+process.argv[2]+')');const x=f(configurationService);"
              "out[JSON.stringify([w,n,v,r])]=x===undefined?null:x;}console.log(JSON.stringify(out));")
    try:
        res = subprocess.run(["node", "-e", script, json.dumps(cases), js], capture_output=True, text=True, encoding="utf-8", timeout=120)
    except FileNotFoundError:
        raise AssertionError("لا node — جدولُ mihrabWindowBackdrop لا يُشغَّل")
    assert res.returncode == 0, f"تعذّر تشغيلُ mihrabWindowBackdrop: {res.stderr[-300:]}"
    _BACKDROP_TABLE.append(json.loads(res.stdout))
    return _BACKDROP_TABLE[0]


def _overlay_l2_table():
    """‏[GP-04] فحصُ L2 لطبقة أزرار النظام (‏overlay_update وsessions_registered في check_injected.py) على أشكالٍ مصغَّرةٍ مكتوبةٍ
    باليد قبل أيّ بناء (مراجعةُ الاختبارات): ما يجب قبولُه يُقبل، وما يجب رفضُه يُرفض."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_mihrab_check_injected", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    inj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inj)
    clear = r'(?:"#[0-9A-Fa-f]{6}00"|[\w$]+)'
    named = 'function Q(w){return W.has(w)||X&&!O.has(w)}'
    ok = {
        "الدالّةُ باسمها": named + ';e.setTitleBarOverlay({color:Q(e)?"#00000000":k,symbolColor:s})',
        "مدموجةً بقوسين": 'e.setTitleBarOverlay({color:(W.has(e)||X&&!O.has(e))?"#00000000":k})',
        "مدموجةً بلا قوسين": 'e.setTitleBarOverlay({color:W.has(e)||X&&!O.has(e)?C:k})',
    }
    bad = {
        "مجموعةُ الزجاج وحدها": 'e.setTitleBarOverlay({color:W.has(e)?"#00000000":k})',
        "المجموعتان مبدَّلتان": 'function Q(w){return O.has(w)||X&&!W.has(w)}e.setTitleBarOverlay({color:Q(e)?"#00000000":k})',
        "بلا شرط ويندوز": 'function Q(w){return W.has(w)||!O.has(w)}e.setTitleBarOverlay({color:Q(e)?"#00000000":k})',
        "على نافذةٍ أخرى": named + ';e.setTitleBarOverlay({color:Q(t)?"#00000000":k})',
        "بشرط نظامٍ آخر": 'function Q(w){return W.has(w)||Y&&!O.has(w)}e.setTitleBarOverlay({color:Q(e)?"#00000000":k})',
        "بلا الوكلاء": 'function Q(w){return W.has(w)||X}e.setTitleBarOverlay({color:Q(e)?"#00000000":k})',
    }
    wrong = [k for k, v in ok.items() if not (inj.overlay_update(v, "W", clear, "X") or (None, None))[1] == "O"]
    wrong += [k for k, v in bad.items() if inj.overlay_update(v, "W", clear, "X")]
    reg_ok = ['n.isSessionsWindow&&O.add(this._win)', 'if(n.isSessionsWindow)O.add(this._win)', 'if(n.isSessionsWindow){O.add(this._win)']
    reg_bad = ['n.isSessionsWindow&&W.add(this._win)', 'O.add(this._win)', 'n.isSessionsWindow||O.add(this._win)']
    wrong += [f"تسجيلُ الوكلاء: {v}" for v in reg_ok if not inj.sessions_registered(v, "O")]
    wrong += [f"تسجيلُ الوكلاء مقبولٌ خطأً: {v}" for v in reg_bad if inj.sessions_registered(v, "O")]
    assert not wrong, "فحصُ L2 لطبقة أزرار النظام يخطئ على الأشكال المكتوبة باليد: " + "؛ ".join(wrong)
    # والفحصُ نفسُه يستدعيهما — وإلّا مرّ الجدولُ وفحصُ الحزمة لا يقيس شيئًا.
    src = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    for call in ("upd = overlay_update(mj, wset, clear, win_os)", "sessions_registered(mj, upd[1])"):
        assert call in src, f"فحصُ الحزمة لا يستدعي {call.split('(')[0].split('= ')[-1]} — overlay_update مختبَرةٌ ولا يستعملها"


# ما يخرجه المُصغِّر من الرقعة (‏F ويندوز، ‏V ماك، ‏L لينكس) — مأخوذٌ من حزمة المنبع المرقَّع بعد ‏esbuild --minify لا مكتوبٌ
# باليد، ومعه ما يجاوره.
BACKDROP_MAIN_MIN = (
    'var O="#00000000";'
    'a.s=new S("window.systemColorTheme",F||V?"auto":"default");'
    'function Y(i){if(!(F||V)||M(i))return;let n=i.getValue("mihrab.appearance.windowBackdrop");if(n!=="none")return n==="clear"?"clear":V||Number(u().split(".")[2])>=22621?"blur":void 0}'
    'function J(i){return`:root { --mihrab-window-backdrop: ${i}; } html, body { background: transparent !important; }`}'
    'function Q(w){return k.has(w)||F&&!p.has(w)}'
    'let K=!e.isSessionsWindow&&(V||W.frame===!1)?Y(c):void 0;K==="blur"?V?W.vibrancy="fullscreen-ui":W.backgroundMaterial="acrylic":K==="clear"&&(W.transparent=!0),'
    'K&&!V&&(W.backgroundColor="#00000000"),K&&typeof W.titleBarOverlay=="object"&&(W.titleBarOverlay.color=O);'
    'let y=e.isSessionsWindow&&F?N(r,"resources/win32/sessions.ico"):void 0;if(this._win=new E.BrowserWindow(W),s("code/didCreateCodeBrowserWindow"),K){let G=this._win;if(k.add(G),'
    'K==="clear"&&F&&(this.mihrabEmulatedFullScreen=!1,G.on("enter-full-screen",()=>{this.mihrabEmulatedFullScreen=!0}),G.on("leave-full-screen",()=>{this.mihrabEmulatedFullScreen=!1})),'
    'G.webContents.on("dom-ready",()=>{G.webContents.insertCSS(J(K))}),'
    'V){let H=z=>{G.isDestroyed()||G.setBackgroundColor(z)},B=0,R=()=>{B++,H(this.themeMainService.getBackgroundColor())};G.webContents.on("did-navigate",R),G.webContents.on("render-process-gone",R),'
    'this._register(this.onDidSignalReady(()=>{let z=B;G.webContents.executeJavaScript("new Promise(r => requestAnimationFrame(() => requestAnimationFrame(() => r(0))))")'
    '.then(()=>{z===B&&H("#00000000")},()=>{})}))}}e.isSessionsWindow&&p.add(this._win);'
    't.setTitleBarOverlay({color:Q(t)?O:b});V&&e.height!==void 0&&t.setWindowButtonPosition(h(e.height));'
    'setFullScreen(e,t){typeof this.mihrabEmulatedFullScreen=="boolean"&&(this.mihrabEmulatedFullScreen=e),f()}'
    'get isFullScreen(){if(typeof this.mihrabEmulatedFullScreen=="boolean")return this.mihrabEmulatedFullScreen;}'
    'updateBackgroundColor(e,t){for(let r of X())if(r.id===e){k.has(r)||r.setBackgroundColor(t.c);break}}'
    'setBrowserColor(e){this._view.setBackgroundColor(e)}')
BACKDROP_WB_MIN = (
    '{"window.systemColorTheme":{type:"string",default:F||V?"auto":"default",included:!L,scope:1}};["window.controlsStyle","mihrab.appearance.windowBackdrop"];'
    'i(!L&&this.mihrabWindowBackdrop.handleChange(this.configurationService.getValue("mihrab.appearance.windowBackdrop")??"blur"))')


def _backdrop_l2_table():
    """‏[MAC-02] فحصا الحزمة للنافذة (‏backdrop_main و‏backdrop_workbench) على ما يخرجه المُصغِّر وعلى عيّناتٍ معطوبة: كلُّ عطبٍ هنا
    تعديلٌ واحدٌ يجب أن يُرفَض — فلو ضَعُف تعبيرٌ احمرّ هنا قبل أيّ بناء (مراجعةُ الاختبارات)."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("_mihrab_check_injected", os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    inj = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(inj)

    def passes(fn, text):
        try:
            fn(text)
        except AssertionError:
            return False
        return True

    def swap(s):  # الاسمان وحدَهما لا حرفاهما: في ‏mihrabEmulatedFullScreen حرفُ ‏F
        return re.sub(r"(?<![\w$])[FV](?![\w$])", lambda m: {"F": "V", "V": "F"}[m.group(0)], s)
    main_bad = {
        "الإعلامُ على ويندوز وحده": ('G.webContents.on("dom-ready"', 'F&&G.webContents.on("dom-ready"'),
        "مراقِبا الشاشة الكاملة خارج شرط ويندوز": ('F&&(this.mihrabEmulatedFullScreen=!1,G.on', 'F&&(this.mihrabEmulatedFullScreen=!1),(G.on'),
        "حالُ الشاشة الكاملة على ماك": ('K==="clear"&&F&&', 'K==="clear"&&'),
        "مادّةٌ أخرى": ('"fullscreen-ui"', '"under-window"'),
        "شفّافةٌ قبل الرسم على ماك": ("K&&!V&&(W.backgroundColor", "K&&(W.backgroundColor"),
        "تشفّ على ويندوز أيضًا بعد الرسم": ("V){let H=", "!L){let H="),
        "النافذةُ لا تشفّ بعد الرسم": ('z===B&&H("#00000000")', 'z===B'),
        "تشفّ وتحميلٌ آخرُ جارٍ": ('z===B&&H(', 'H('),
        "تشفّ بجاهزيّة صفحةٍ مضت": ('z===B&&H(', 'this.isReady&&H('),
        "التحميلُ لا يُعدّ": ('R=()=>{B++,', 'R=()=>{'),
        "العدُّ لا يُقرأ عند الجاهزيّة": ('let z=B;G.webContents', 'let z=0;G.webContents'),
        "إعادةُ التحميل تكشف ما خلفها": ('G.webContents.on("did-navigate",R),', ''),
        "نقرةٌ تُلغى تُطفئ الزجاج": ('"did-navigate"', '"did-start-navigation"'),
        "الانهيارُ يكشف ما خلفها": ('G.webContents.on("render-process-gone",R),', ''),
        "لونٌ غيرُ لون السمة": ("this.themeMainService.getBackgroundColor()", "this.themeMainService.getColorScheme()"),
        "إطارٌ واحدٌ لا إطاران": ("requestAnimationFrame(() => requestAnimationFrame(() => r(0)))", "requestAnimationFrame(() => r(0))"),
        "شفّافةٌ فورَ إنشائها": ("p.add(this._win);", 'p.add(this._win);this._win.setBackgroundColor("#00000000");'),
        "مُصمَتةٌ بعد أن شفّت": ("p.add(this._win);", 'p.add(this._win);this._register(this.onDidSignalReady(()=>this._win.setBackgroundColor("#111111")));'),
        "لونٌ بعد الكتلة بـ?.": ("p.add(this._win);", 'p.add(this._win);this._win?.setBackgroundColor("#111111");'),
        "لونٌ بعد الكتلة لنافذةٍ من قائمة": ("p.add(this._win);", 'p.add(this._win);X()[0].setBackgroundColor("#111111");'),
        "لونٌ بعد الكتلة مكانَ لون المتصفّح المدمج": ("this._view.setBackgroundColor(e)", "this._win.setBackgroundColor(e)"),
        "مادّةُ ماك تُلغى بعد الإنشاء": ("p.add(this._win);", "p.add(this._win);this._win.setVibrancy(null);"),
        "مادّةٌ تُلغى بعد الإنشاء": ("p.add(this._win);", 'p.add(this._win);this._win.setBackgroundMaterial("none");'),
        "مادّةٌ تُحذَف قبل الإنشاء": ("let y=e.isSessionsWindow", "delete W.vibrancy;let y=e.isSessionsWindow"),
        "مادّةٌ تُلغى قبل الإنشاء": ("let y=e.isSessionsWindow", "W.vibrancy=void 0;let y=e.isSessionsWindow"),
        "خياراتٌ تُكتَب فوقها قبل الإنشاء": ("let y=e.isSessionsWindow", "Object.assign(W,{vibrancy:void 0});let y=e.isSessionsWindow"),
        "الصفحةُ مُصمَتة": ("html, body { background: transparent !important; }", "html, body { background: white; }"),
        "طبقةُ الأزرار مُصمَتةٌ عند الإنشاء": ('K&&typeof W.titleBarOverlay=="object"&&(W.titleBarOverlay.color=O)', "0"),
        "لونُ طبقة الأزرار مُصمَت": ('O="#00000000"', 'O="#1e1e1eff"'),
        "حالُ الشاشة الكاملة لا تُحفَظ": ("(this.mihrabEmulatedFullScreen=e)", "0"),
        "حالُ الشاشة الكاملة لا تُقرأ": ("return this.mihrabEmulatedFullScreen;", "return!1;"),
        "بشرط إصدار ويندوز على ماك": ("V||Number(", "Number("),
        "ماك خارج النوع": ("if(!(F||V)||M(i))", "if(!F||M(i))"),
        "بشرط frame على ماك": ("(V||W.frame===!1)", "W.frame===!1"),
        "المادّتان مبدَّلتان": ("?V?W.vibrancy", "?F?W.vibrancy"),
        "وضعُ النظام على ويندوز وحده": ('F||V?"auto"', 'F?"auto"'),
        "وضعُ النظام على لينكس": ('F||V?"auto"', 'F||L?"auto"'),
        "لونٌ لاحقٌ يغطّي": ("let y=e.isSessionsWindow", 'W.backgroundColor="#1e1e1e";let y=e.isSessionsWindow'),
        "مادّةٌ تُنزَع بعد الإنشاء": ("k.add(G),", "k.add(G),G.setVibrancy(null),"),
        "حفظُ الألوان يعيدها مُصمَتة": ("k.has(r)||r.setBackgroundColor", "r.setBackgroundColor"),
    }
    # وما يجاور الكتلةَ ولا يمسّ الخلفيّة يُقبل: فحصٌ يحمرّ لسطرٍ سليمٍ في المنبع يُعطّل الترقيةَ بلا عطب.
    main_ok = {
        "حذفُ خيارٍ آخر": "delete W.icon;",
        "قراءةُ الخيار": "if(W.transparent===!0)f();",
        "حذفُ خيارٍ يبدأ اسمُه باسمها": "delete W.transparentTitle;",
    }
    wb_bad = {
        "وضعُ النظام بشرطٍ مكرَّر": ("default:F||V?", "default:F||F?"),
        "وضعُ النظام على لينكس": ("default:F||V?", "default:F||L?"),
        "وضعُ النظام على ويندوز وحده": ("default:F||V?", "default:F?"),
        "إعادةُ التشغيل بلا ماك": ("i(!L&&this", "i(!V&&!L&&this"),
        "إعادةُ التشغيل على لينكس وحده": ("i(!L&&this", "i(L&&this"),
    }
    wrong = [f"الصحيحُ مرفوض ({n})" for n, fn, s in (("الرئيسة", inj.backdrop_main, BACKDROP_MAIN_MIN), ("الواجهة", inj.backdrop_workbench, BACKDROP_WB_MIN))
             if not passes(fn, s)]
    for fn, sample, bad in ((inj.backdrop_main, BACKDROP_MAIN_MIN, main_bad), (inj.backdrop_workbench, BACKDROP_WB_MIN, wb_bad)):
        for name, (old, new) in bad.items():
            assert sample.count(old) == 1, f"عيّنةُ «{name}»: الوسمُ وقع {sample.count(old)} مرّة"
            if passes(fn, sample.replace(old, new)):
                wrong.append(f"مقبولٌ خطأً: {name}")
    anchor = "let y=e.isSessionsWindow"
    wrong += [f"مرفوضٌ خطأً: {name}" for name, extra in main_ok.items()
              if not passes(inj.backdrop_main, BACKDROP_MAIN_MIN.replace(anchor, extra + anchor))]
    # ويندوز وماك مبدَّلان في الرقعة كلِّها (والمنبعُ كما هو): لا يكشفه إلّا ربطُ الاسمين بشيفرة المنبع.
    up = ('F?N(r,"resources/win32/sessions.ico")', "V&&e.height!==void 0")
    swapped = swap(BACKDROP_MAIN_MIN).replace(swap(up[0]), up[0]).replace(swap(up[1]), up[1])
    if passes(inj.backdrop_main, swapped):
        wrong.append("مقبولٌ خطأً: ويندوز وماك مبدَّلان")
    # ولكلّ اسمٍ رابطُه وحدَه: أحدُهما لينكس في الرقعة كلِّها، والمنبعُ كما هو.
    for name, os_name, anchor in (("لينكس مكانَ ويندوز", "F", up[0]), ("لينكس مكانَ ماك", "V", up[1])):
        one = re.sub(rf"(?<![\w$]){os_name}(?![\w$])", "L", BACKDROP_MAIN_MIN.replace(anchor, "@@")).replace("@@", anchor)
        if passes(inj.backdrop_main, one):
            wrong.append(f"مقبولٌ خطأً: {name}")
    assert not wrong, "فحصُ L2 للنافذة التي يُرى ما خلفها يخطئ على عيّنات المُصغِّر: " + "؛ ".join(wrong)
    src = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    for call in ("    backdrop_main(mj)\n", "    backdrop_workbench(wb)\n"):
        assert call in src, f"فحصُ الحزمة لا يستدعي {call.strip()} — مختبَرةٌ ولا يستعملها"


def _clear_overlay_table(wt):
    """يُشغِّل ‏mihrabClearOverlay كما تكتبها الرقعةُ (بلا أنواعها) بـnode على كلّ (ويندوز، في مجموعة الزجاج، في مجموعة الوكلاء)."""
    i = wt.index("export function mihrabClearOverlay(")
    fn = wt[i:wt.index("\n}\n", i) + 2]
    js = fn.replace("export function mihrabClearOverlay(win: electron.BrowserWindow): boolean {", "function mihrabClearOverlay(win) {")
    assert js.startswith("function mihrabClearOverlay(win) {") and "<" not in js, f"توقيعُ mihrabClearOverlay تغيّر فلا يُشغَّل: {fn[:120]}"
    cases = [[w, b, o] for w in (True, False) for b in (False, True) for o in (False, True)]
    script = ("const C=JSON.parse(process.argv[1]);const out={};for(const [w,b,o] of C){const isWindows=w;"
              "const mihrabBackdropWindows={has:()=>b};const mihrabOpaqueOverlayWindows={has:()=>o};"
              "const f=eval('('+process.argv[2]+')');out[JSON.stringify([w,b,o])]=f({})===true;}console.log(JSON.stringify(out));")
    try:
        res = subprocess.run(["node", "-e", script, json.dumps(cases), js], capture_output=True, text=True, encoding="utf-8", timeout=120)
    except FileNotFoundError:
        raise AssertionError("لا node — جدولُ mihrabClearOverlay لا يُشغَّل")
    assert res.returncode == 0, f"تعذّر تشغيلُ mihrabClearOverlay: {res.stderr[-300:]}"
    return json.loads(res.stdout)


def _strip_not(selector):
    """يحذف `:not(…)` بما فيها: صنفٌ داخلها **نفيٌ** لا شرط — `.x:not(.gate)` خارج البوّابة."""
    out, i = [], 0
    while i < len(selector):
        if selector.startswith(":not(", i):
            depth, i = 1, i + 5
            while i < len(selector) and depth:
                depth += {"(": 1, ")": -1}.get(selector[i], 0)
                i += 1
            continue
        out.append(selector[i])
        i += 1
    return "".join(out)


def _has_class(selector, cls):
    """الصنفُ نفسُه لا بادئتُه: `.modern-ui-frosted-glass-x` ليس `.modern-ui-frosted-glass`."""
    return re.search(r"\." + re.escape(cls) + r"(?![\w-])", selector) is not None


# ‏الخصائصُ الاتّجاهيّة: أسماءٌ بعينها، وكلُّ خاصّيّةٍ ينتهي اسمُها أو مقطعٌ منه بجهةٍ فيزيائيّة أو منطقيّة.
_DIRECTIONAL_PROPS = ("direction", "text-align", "float", "clear", "unicode-bidi", "writing-mode",
                      "text-indent", "flex-direction", "order", "transform", "translate", "left", "right")
_DIRECTIONAL_RE = re.compile(r"-(left|right)(-|$)|-inline(-|$)|(^|-)(start|end)-(start|end)")


def _split_css_values(value):
    """يقسم قيمةَ CSS على المسافات **خارج** الأقواس: ‏`calc(a + b) 0` قيمتان لا أربع."""
    out, depth, cur = [], 0, ""
    for ch in value:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
        if ch == " " and depth == 0:
            if cur:
                out.append(cur)
            cur = ""
        else:
            cur += ch
    if cur:
        out.append(cur)
    return out


def _css_calls(text, name):
    """متونُ كلِّ استدعاءٍ `name(…)` في النصّ بأقواسٍ متوازنة (‏`radial-gradient(… color-mix(…) …)` كاملًا)."""
    out, i = [], 0
    while True:
        i = text.find(name + "(", i)
        if i < 0:
            return out
        j, depth = i + len(name) + 1, 1
        while j < len(text) and depth:
            depth += {"(": 1, ")": -1}.get(text[j], 0)
            j += 1
        out.append(text[i + len(name) + 1:j - 1])
        i = j


def _horizontally_centred(value):
    """‏`background-position` متماثلٌ حول المحور العموديّ: المحورُ الأفقيُّ ‏center/50% وحده — ‏`0` أو `10%`
    أوّلَ القيمة جهةٌ (يسار)، وكلمةٌ عموديّةٌ أوّلًا (‏`top 10%`) تجعل الثانيةَ هي الأفقيّة (مراجعةُ الاختبارات)."""
    centre = ("center", "50%")
    vals = _split_css_values(value)
    if len(vals) == 1:
        return vals[0] in centre + ("top", "bottom")
    if len(vals) == 2:
        first, second = vals
        if first in ("top", "bottom"):
            return second in centre
        return first in centre
    return False


def _directional_violation(prop, value):
    """سببٌ نصّيٌّ إن كانت الخاصّيّةُ أو قيمتُها تعرف الاتّجاه، وإلّا None."""
    if prop in _DIRECTIONAL_PROPS or _DIRECTIONAL_RE.search(prop):
        return prop
    if prop == "scale":
        # تكبيرٌ متساوٍ موجبٌ متماثلٌ حول المحور؛ قيمةٌ سالبةٌ أو محوران مختلفان يقلبان أو يميلان جهة.
        vals = _split_css_values(value)
        if not (all(re.fullmatch(r"[\d.]+%?", v) for v in vals) and len(set(vals)) == 1):
            return "scale: " + value
    if prop == "background":
        # موضعٌ قبل الصورة أو بعدها (‏`0 0 url(x)` · `url(x) 0 0`) — مراجعةُ الاختبارات S11. ما عدا الصورَ والتكرارَ
        # والألوانَ والدوالَّ من الكلمات قيمةُ موضعٍ (وما بعد `/` حجم).
        for layer in _split_selector_list(value):
            words = [w for w in _split_css_values(layer.strip())
                     if "(" not in w and not w.startswith("#") and w not in (
                         "no-repeat", "repeat", "repeat-x", "repeat-y", "round", "space", "transparent",
                         "fixed", "scroll", "local", "border-box", "padding-box", "content-box", "text")]
            if "/" in words:
                words = words[:words.index("/")]
            pos = [w for w in words if re.match(r"^(-?[\d.]+(%|px|em|rem)?|left|right|center|top|bottom)$", w)]
            if pos and not _horizontally_centred(" ".join(pos[:2])):
                return "background بموضعٍ أفقيّ: " + layer.strip()[:60]
    if prop.startswith("background-position") and not _horizontally_centred(value):
        return prop + ": " + value
    if prop == "box-shadow":
        for layer in _split_selector_list(value):  # الفاصلةُ في المستوى الأعلى وحده
            vals = [v for v in _split_css_values(layer.strip()) if v != "inset"]
            if not vals:
                continue
            x = vals[0]
            num = re.match(r"^-?[\d.]+", x)
            if (num and float(num.group()) != 0) or x.startswith(("var(", "calc(")):
                return "box-shadow بإزاحةٍ أفقيّةٍ أو غيرِ معروفة: " + layer.strip()
    if prop == "inset":
        vals = _split_css_values(value)
        if not (len(vals) in (1, 2, 3) or (len(vals) == 4 and vals[1] == vals[3])):
            return "inset غيرُ متماثل: " + value
    return None


@check("mihrab-glass.css: كلُّ قاعدةٍ خلف بوّابة الزجاج المنبعيّة وسمتَي محراب، وبلا اتّجاه",
       subject="patches/mihrab-glass.css", reads=["extensions/mihrab-themes/package.json", "extensions/mihrab-welcome/package.json", "patches/manifest.py"])
def _glass_css_lint():
    """يحرس ما يجعل الزجاجَ آمنًا: أنّه **لا يظهر إلّا حيث قرّر المنبعُ أنّ الزجاجَ ممكن**.

    ‏(١) كلُّ محدّدٍ يحمل صنفَ البوّابة `modern-ui-frosted-glass` **شرطًا** — لا داخل `:not()` ولا بادئةً
        لصنفٍ آخر (مراجعةُ الاختبارات: كانت مطابقةَ سلسلةٍ جزئيّة فمرّ `:not(.modern-ui-frosted-glass)`).
    ‏(٢) وكلُّ محدّدٍ يحمل صنفَ سمةِ زجاجٍ واحدًا على الأقلّ مشتقًّا من package.json (قاعدةٌ تخصّ
        الداكنةَ وحدها مشروعة)، ولا صنفَ سمةٍ غيرُها في الورقة.
    ‏(٣) لا خاصّيّةَ اتّجاهيّة: كلُّ ما يسمّي جهةً فيزيائيّةً أو منطقيّة (‏`-left/-right` و`-inline`
        و`start-start`…)، و`translate`، و`background-position` بجهة، وظلٌّ بإزاحةٍ أفقيّة، و`inset`
        غيرُ متماثل حول المحور العموديّ.
    ‏(٤) القيمُ التي يقرؤها حارسُ التباين معرَّفةٌ **مرّةً واحدة** ومستعملةٌ فعلًا: الأسطحُ الثلاثة من
        `var(--mihrab-glass-tint)` والتوهّجان من لونَي السمة — وإلّا قاس الحارسُ شيئًا لا يُرسَم.
    """
    text = _read(os.path.join(ROOT, M.GLASS_CSS))
    assert text.count("{") == text.count("}"), "أقواس CSS غير متوازنة في ورقة الزجاج"
    body = _strip_css_comments(text)
    rules = _css_rules_any_depth(body)
    assert len(rules) >= 5, f"{len(rules)} قاعدةً فقط حُلِّلت من {M.GLASS_CSS} — المِسطرةُ لا ترى الورقة"
    classes = _glass_theme_classes()
    for sel, _decls in rules:
        for part in _split_selector_list(sel):
            positive = _strip_not(part)
            if _is_shape_rule(part):
                assert any(_has_class(positive, c) for c in classes.values()), part[:70]
                continue
            assert _has_class(positive, M.GLASS_GATE_CLASS), (
                f"محدّدٌ في {M.GLASS_CSS} خارج بوّابة الزجاج: «{part[:70]}» — يرسم زجاجًا مع "
                "التباين العالي أو تقليل الشفافيّة أو بلا معالجٍ رسوميّ")
            assert any(_has_class(positive, c) for c in classes.values()), (
                f"محدّدٌ في {M.GLASS_CSS} لا يحمل صنفَ سمةٍ من سمتَي محراب: «{part[:70]}»")
    found = set(re.findall(r"mihrab-mihrab-themes-[A-Za-z0-9_-]+", body))
    stray = found - set(classes.values())
    assert not stray, (
        f"صنفُ سمةٍ في {M.GLASS_CSS} لا تشتقّه package.json: {sorted(stray)} — "
        "إمّا انجرف عن اسم ملفّ السمة (فلا يطابق شيئًا) وإمّا سمةٌ خارج الزجاج")
    for sel, decls in rules:
        for prop, value in _css_decls(decls):
            if prop.startswith("--"):
                continue
            why = _directional_violation(prop, value)
            assert why is None, (
                f"خاصّيّةٌ اتّجاهيّةٌ «{why}» في {M.GLASS_CSS} («{sel[:50]}») — "
                f"الزجاجُ متماثلٌ حول المحور؛ ما يخصّ الاتّجاه مكانُه {M.CSS_PATCH}")
    # (٤) التعريفُ الواحد والاستعمالُ الفعليّ.
    # التوهّجان يُعرَّفان مرّتين عن قصد: القيمةُ المقيسة، وخفوتُها في النافذة غير النشطة — بشرط أن يكون الخفوتُ
    # أدنى (والحارسُ يقيس الأعلى). وما سواهما مرّةً واحدة.
    for var in ("--mihrab-glow-teal", "--mihrab-glow-bottom"):
        vals = [float(x) for x in re.findall(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", body)]
        assert len(vals) == 2 and vals[1] < vals[0], (
            f"{var}: المتوقَّعُ تعريفٌ مقيسٌ ثمّ خفوتٌ أدنى للنافذة غير النشطة، والموجود {vals}")
        inactive = [d for s_, d in _css_rules_any_depth(body) if ".part.titlebar.inactive" in s_ and var in d]
        assert len(inactive) == 1, f"{var}: خفوتُه ليس في قاعدة النافذة غير النشطة وحدَها"
    # التعريفُ الواحد في النافذة المُصمَتة؛ وكتلةُ النافذة الشفّافة تعيد تعريفَ الكثافة بأرضيّتها ويقيسها حارسُها.
    body = _glass_body()
    defs = re.findall(r"(--mihrab-[\w-]+)\s*:", body)
    for var in ("--mihrab-glass-tint-base", "--mihrab-glass-tint",
                "--mihrab-glass-header-tint", "--mihrab-glass-sidebar", "--mihrab-glass-panel",
                "--mihrab-glass-activitybar", "--mihrab-glass-header"):
        assert defs.count(var) == 1, (
            f"{var} معرَّفٌ {defs.count(var)} مرّة في {M.GLASS_CSS} — حارسُ التباين يقرأ تعريفًا واحدًا")
    for var in ("--mihrab-glass-sidebar", "--mihrab-glass-panel", "--mihrab-glass-activitybar"):
        val = re.search(re.escape(var) + r"\s*:\s*([^;]+);", body).group(1)
        assert "var(--mihrab-glass-tint)" in val, (
            f"{var} لا يستعمل var(--mihrab-glass-tint) — كثافةٌ حرفيّةٌ لا يقيسها حارسُ التباين: {val}")
    assert "var(--mihrab-glass-header-tint)" in re.search(r"--mihrab-glass-header\s*:\s*([^;]+);", body).group(1)
    # ‏(٤ب) التوهّجاتُ متناظرةٌ حول المحور العموديّ (الورقةُ تعلّل ذلك: شريطٌ جانبيٌّ يمينًا في RTL ويسارًا
    #     لمن قلب الاتّجاه): لكلّ توهّجٍ في ‎100%‎ نظيرُه في ‎0%‎ بالحجم واللون نفسَيهما. ورأسُ القسم يُرسَم
    #     من متغيّره المقيس (مراجعةُ الاختبارات، الجولة 3).
    # المتنُ كلُّه يُقارَن (الحجمُ واللونُ ونقاطُ الإيقاف) بعد حذف الموضع — لا ما قبل أوّل قوس (مراجعةُ الاختبارات R5)؛
    # وكلُّ ‏radial-gradient توهّجٌ مقيسٌ من ‏color-mix بمتغيّرَي التوهّج — لا لونٌ حرفيٌّ يفلت من التناظر
    # ومن نموذج التباين معًا (R6).
    by_pos = {}
    for g in _css_calls(body, "radial-gradient"):
        m = re.match(r"\s*([^,]*?)\s+at\s+(\d+%)\s+(\d+%)\s*,(.*)$", g, re.S)
        assert m, f"توهّجٌ بلا موضعٍ صريح في {M.GLASS_CSS}: {g[:60]}"
        size, x, y, rest = m.groups()
        assert re.match(r"\s*color-mix\(in srgb, var\(--mihrab-glow-color\) "
                        r"var\(--mihrab-glow-(teal|bottom)\), transparent\)", rest), (
            f"توهّجٌ ليس من لون التمييز بنسبتَي التوهّج المقيستين: {g[:80]} — يُرسَم ما لا يُقاس")
        by_pos[(x, y)] = " ".join((size + "|" + rest).split())
    assert by_pos, f"لا توهّجاتٍ في {M.GLASS_CSS}"
    for (x, y), val in by_pos.items():
        mirror = ({"0%": "100%", "100%": "0%"}.get(x, x), y)
        assert by_pos.get(mirror) == val, f"التوهّجُ عند {x} {y} بلا نظيرٍ متماثلٍ عند {mirror[0]} {y}: {val} ≠ {by_pos.get(mirror)}"
    # ولا تدرّجٌ مخروطيٌّ أو متكرّر: لا يمرّ بفحص التناظر ولا بنموذج التباين (مراجعةُ الاختبارات S10).
    for kind in ("conic-gradient", "repeating-linear-gradient", "repeating-radial-gradient", "repeating-conic-gradient"):
        assert kind + "(" not in body, f"‏{kind} في {M.GLASS_CSS} — خارجَ فحص التناظر والتباين"
    # والتدرّجاتُ الخطّيّةُ رأسيّةٌ (‏0/180deg أو to top/bottom): ‏160deg كان ضوءًا من اليسار في الاتّجاهين
    # يناقض توهّجَ الجهة الأخرى (مراجعةُ التجربة).
    for g in _css_calls(body, "linear-gradient"):
        first = g.split(",", 1)[0].strip()
        if re.match(r"(-?[\d.]+(deg|turn|rad)|to\s)", first):
            assert re.fullmatch(r"(0|180)deg|0turn|0\.5turn|to (top|bottom)", first), (
                f"تدرّجٌ خطّيٌّ مائل «{first}» في {M.GLASS_CSS} — يعرف جهةً فلا يتماثل حول المحور")
    assert re.search(r"--vscode-sideBarSectionHeader-background\s*:\s*var\(--mihrab-glass-header\)", body), (
        "رأسُ القسم لا يُرسَم من --mihrab-glass-header — الحارسُ يقيس كثافةً غيرَ المرسومة")
    # ‏(٥) والمقيسُ هو المرسوم (مراجعةُ الاختبارات، الجولة الثانية): معادلةُ الكثافة بنصّها (‏`min` أو إشارةٌ مقلوبة
    #     كانا ينزلان بها إلى ‎15%‎ والحارسُ يقرأ الأساسَ وحده)، واللمعةُ من متغيّرَيها لا أبيضَ حرفيًّا، وكلُّ
    #     طبقةٍ زخرفيّةٍ على بطاقةٍ ترسم متغيّرَ سطحها لا كثافةً مكتوبة.
    # [AC-04] الكثافةُ تتبع إعدادَ المنبع نقطةً بنقطة، وتنزل عن الأساس حتّى ‎15%‎ — فيقيسها حارسُ «المظهر» عند كلّ
    # كثافةٍ بتوهّجٍ يخفّفه الامتداد (‏_accent_look)، بهذه المعادلة نفسِها (‏glassFor).
    tint = " ".join(re.search(r"--mihrab-glass-tint\s*:\s*([^;]+);", body).group(1).split())
    assert tint == "calc(var(--mihrab-glass-tint-base) + var(--modern-ui-glass-opacity, 80%) - 80%)", (
        f"معادلةُ --mihrab-glass-tint تغيّرت: «{tint}» — حارسُ المظهر يقيس الكثافةَ بهذه المعادلة وحدَها")
    # ولونُ التوهّج: اللونُ الذي يكتبه الامتداد (شفافيّتُه قوّةُ التوهّج)، وإلّا لونُ التمييز كاملًا — كافتراض
    # المساهَم في ‏package.json، فالامتدادُ الغائبُ والامتدادُ الذي لم يكتب شيئًا يرسمان الشيءَ نفسَه.
    # واحتياطُه لمن عطّل الامتداد: لونُ التمييز يخفّ نقطتين لكلّ نقطةٍ تشفّ تحت الافتراض — يقيسه ‏_accent_look عند كلّ كثافة.
    gc = " ".join(re.search(r"--mihrab-glow-color\s*:\s*([^;]+);", body).group(1).split())
    assert gc == ("var(--vscode-mihrab-glassGlow, color-mix(in srgb, var(--vscode-focusBorder) calc(100% - max(0%, 80% - "
                  "var(--modern-ui-glass-opacity, 80%)) * 2), transparent))"), f"--mihrab-glow-color ليس بالصيغة المقيسة: «{gc}»"
    # ولا تضبط الورقةُ لونَ التوهّج نفسَه: قيمةٌ فيها تغلب ما يكتبه الامتدادُ فيُرسَم ما لم يُقَس (مراجعةُ الاختبارات).
    assert not re.search(r"--vscode-mihrab-glassGlow\s*:", body), "الورقةُ تضبط ‏--vscode-mihrab-glassGlow — تغلب ما يكتبه الامتداد"
    assert defs.count("--mihrab-glow-color") == 1, "--mihrab-glow-color معرَّفٌ أكثرَ من مرّة"
    pkg = json.load(open(os.path.join(ROOT, "extensions", "mihrab-welcome", "package.json"), encoding="utf-8"))
    glow_c = [c for c in pkg.get("contributes", {}).get("colors", []) if c.get("id") == "mihrab.glassGlow"]
    assert len(glow_c) == 1 and set(glow_c[0]["defaults"].values()) == {"focusBorder"} and len(glow_c[0]["defaults"]) == 4, (
        f"‏mihrab.glassGlow غيرُ مساهَمٍ بافتراض ‏focusBorder في الأنواع الأربعة: {glow_c}")
    sheen_val = re.search(r"--mihrab-glass-sheen\s*:\s*([^;]+);", body).group(1)
    assert "var(--mihrab-glass-sheen-top)" in sheen_val and "var(--mihrab-glass-sheen-bottom)" in sheen_val, (
        "اللمعةُ لا تُرسَم من --mihrab-glass-sheen-top/-bottom — الحارسُ يقيس غيرَ ما يُرسَم")
    assert not re.search(r"white\s+\d", sheen_val), f"نسبةُ أبيضَ حرفيّةٌ في اللمعة: {sheen_val}"
    for sel, decls in rules:
        if "::before" not in sel or ".part" not in sel:
            continue
        for prop, value in _css_decls(decls):
            if prop == "background":
                assert re.fullmatch(r"var\(--mihrab-glass-sheen\),\s*var\(--mihrab-glass-(sidebar|panel|activitybar|titlebar)\)", value), (
                    f"طبقةُ بطاقةٍ ترسم غيرَ متغيّرَي اللمعة والسطح: «{sel[-60:]}» ← {value}")
    for var, color in (("--mihrab-glow-teal", "--mihrab-glow-color"), ("--mihrab-glow-bottom", "--mihrab-glow-color")):
        # **كلُّ** استعمالٍ للنسبة من اللون نفسِه — لا أحدُها: توهّجٌ واحدٌ بلونٍ آخر يكفي ليُرسَم ما لا يُقاس.
        uses = re.findall(r"color-mix\(\s*in\s+srgb\s*,\s*([^,]+?)\s+var\(" + re.escape(var) + r"\)", body)
        assert uses and all(u.strip() == f"var({color})" for u in uses), (
            f"التوهّجُ {var} يُمزَج بغير {color}: {uses} — الحارسُ يقيس لونًا لا يُرسَم")


def _glow_inactive(body):
    """توهّجُ النافذة غير النشطة: ما تضبطه قاعدةُ ‏`:has(.part.titlebar.inactive)` (أخفضُ من النشط — يحرسه فحصُ الورقة)."""
    for sel, decls in _css_rules_any_depth(body):
        if ".part.titlebar.inactive" in sel and "--mihrab-glow-teal" in decls:
            pct = lambda var: float(re.search(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", decls).group(1)) / 100
            return {"teal_inactive": pct("--mihrab-glow-teal"), "bottom_inactive": pct("--mihrab-glow-bottom")}
    raise AssertionError("لا قاعدةَ لتوهّج النافذة غير النشطة في الورقة — الحارسُ لا يدري ما يقيس")


def _glass_values():
    """القيمُ التي يقيسها حارسُ التباين، مقروءةً من الورقة: الكثافةُ الدنيا، والتوهّجان، وكثافةُ الرأس،
    واللمعةُ لكلّ سمة (تعريفُها العامّ، وما تتجاوزه قاعدةٌ تخصّ سمةً بعينها)."""
    body = _glass_body()

    def pct(var, text=body):
        return float(re.search(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", text).group(1)) / 100

    classes = _glass_theme_classes()
    sheen = {}
    for fn, cls in classes.items():
        # القواعدُ التي تعرّف اللمعةَ متساويةُ التخصيص (‏`:is()` يأخذ تخصيصَ أخصِّ أعضائه = صنفٌ واحد)،
        # فيغلب **آخرُها في المصدر** كما في المتصفّح — لا «الخاصّةُ بالسمة» أينما كانت (مراجعةُ الاختبارات: نقلُ
        # قاعدة الداكنة قبل العامّة كان يمرّ والمرسومُ ‎16%‎). وتُقاس ذروتا اللمعة معًا: العلويّةُ والسفليّة.
        vals = {}
        for sel, decls in _css_rules_any_depth(body):
            positive = _strip_not(sel)
            if not _has_class(positive, cls):
                continue
            # على القشرة نفسِها وحدَها: هناك يُحسَب المتغيّرُ المرسومُ ويُورَث، وتعريفٌ على عنصرٍ سليلٍ لا
            # يغيّره (مراجعةُ الاختبارات: قاعدةٌ على ‏`.part` كانت تُقرَأ قيمةً للسمة).
            if re.search(r"[\s>+~]", re.sub(r"\([^()]*\)", "", positive).strip()):
                continue
            for edge in ("top", "bottom"):
                var = "--mihrab-glass-sheen-" + edge
                if var in decls:
                    vals[edge] = pct(var, decls)
        assert set(vals) == {"top", "bottom"}, f"لا لمعةَ كاملةً معرَّفةً لـ{fn} في {M.GLASS_CSS}: {vals}"
        sheen[fn] = max(vals.values())
    # التشبيعُ لكلّ سمة (أخفُّ في الفاتحة — مراجعةُ التجربة)، من متغيّره، وكلُّ ‏backdrop-filter يشبّع به وحده.
    sat = {}
    for fn, cls in classes.items():
        for sel, decls in _css_rules_any_depth(body):
            positive = _strip_not(sel)
            if _has_class(positive, cls) and not re.search(r"[\s>+~]", re.sub(r"\([^()]*\)", "", positive).strip()) \
                    and "--mihrab-glass-saturate" in decls:
                sat[fn] = pct("--mihrab-glass-saturate", decls)
        assert fn in sat, f"لا ‏--mihrab-glass-saturate لـ{fn} في {M.GLASS_CSS}"
    # والفاتحةُ لا تتشبّع أكثرَ من الداكنة: التشبيعُ فوق قشرةٍ فاتحةٍ يلوّن البطاقةَ أضعافَ ما يفعل فوق داكنة،
    # فتصير شجرةُ الملفّات لوحةً ملوّنةً بجوار الكود والسمتان لا تبدوان عائلةً واحدة (مراجعةُ التجربة).
    # (التباينُ وحدَه لا يمسك هذا: النصُّ الداكنُ يبقى مقروءًا فوق زجاجٍ أشدَّ لونًا.)
    light = [fn for fn in sat if "light" in fn]
    dark = [fn for fn in sat if "dark" in fn]
    assert all(sat[l] <= min(sat[d] for d in dark) for l in light), (
        f"تشبيعُ الفاتحة أشدُّ من الداكنة في {M.GLASS_CSS}: {sat}")
    for f in re.findall(r"backdrop-filter\s*:([^;]+);", body):
        assert "saturate(" not in f or "saturate(var(--mihrab-glass-saturate))" in f, (
            f"تمويهٌ يشبّع بغير --mihrab-glass-saturate: {f.strip()} — حارسُ التباين يقيس المتغيّرَ وحده")
    # وطبقاتُ البطاقات تموِّه بمتغيّرها وحدَه، وهو ‎≥20px‎: نموذجُ التباين «متشائمٌ» على افتراض أنّ التمويهَ يمحو
    # تفاصيلَ ما خلف البطاقة (حدودَ التوهّج وما يُرسَم خلفها)، وتمويهٌ ضعيفٌ (‏2px) أو صفريٌّ لا يكشفه حارسٌ ولا بكسلُ الفاتحة الخافت
    # (مراجعةُ الاختبارات Lh/Lg).
    blur = re.search(r"--mihrab-glass-blur\s*:\s*(\d+(?:\.\d+)?)px", body)
    assert blur and float(blur.group(1)) >= 20, f"--mihrab-glass-blur دون ‎20px‎ أو غيرُ معرَّف: {blur and blur.group(0)}"
    # المستثنى قاعدةُ القسم ٧أ وحدها: تطفئ التمويهَ في النافذة غير النشطة والمؤشّرُ على زرّ، وهناك لا يموّه أصلًا — الحاويةُ
    # المعتَّمة جذرُ خلفيّة، فيرى التمويهُ لا شيء (قِيس: الشريطُ بالتمويه وبلا تمويهٍ متطابق)؛ فإطفاؤه يُبقي ما يُرى لا يغيّره.
    for sel, decls in _css_rules_any_depth(body):
        if ".part" in sel and "::before" in sel:
            only_hover = all(" ".join(x.split()).startswith(_INACTIVE_BUTTON_HOVER_TC) for x in _split_selector_list(sel))
            if only_hover and dict(_css_decls(decls)) == {"backdrop-filter": "none"}:
                continue
            for prop, value in _css_decls(decls):
                if prop == "backdrop-filter":
                    assert value == "blur(var(--mihrab-glass-blur)) saturate(var(--mihrab-glass-saturate))", (
                        f"طبقةُ بطاقةٍ تموِّه بغير متغيّرَي الورقة («{sel[-50:]}»): {value}")
    # وحبّةُ شريط العنوان (القسم ٧) أخفُّ من البطاقات بنسبةٍ مكتوبة: معادلتُها بنصّها، ويُقاس نصُّ الشريط فوقها.
    tb = " ".join(re.search(r"--mihrab-glass-titlebar\s*:\s*([^;]+);", body).group(1).split())
    assert tb == "color-mix(in srgb, var(--vscode-sideBar-background) var(--mihrab-glass-titlebar-tint), transparent)", (
        f"--mihrab-glass-titlebar ليس بالصيغة المقيسة: «{tb}»")
    tb_tint = re.fullmatch(r"calc\(var\(--mihrab-glass-tint\) - (\d+(?:\.\d+)?)%\)",
                           " ".join(re.search(r"--mihrab-glass-titlebar-tint\s*:\s*([^;]+);", body).group(1).split()))
    assert tb_tint, "--mihrab-glass-titlebar-tint ليس «كثافةَ البطاقات ناقصَ نسبة» — الحارسُ لا يدري ما يقيس"
    return {"tint": pct("--mihrab-glass-tint-base"), "teal": pct("--mihrab-glow-teal"),
            "titlebar_off": float(tb_tint.group(1)) / 100, **_glow_inactive(body),
            "bottom": pct("--mihrab-glow-bottom"), "header": pct("--mihrab-glass-header-tint"), "sheen": sheen,
            "saturate": sat}


def _mix_hex(a, b, t):
    """`color-mix(in srgb, a t, b)` على قناة sRGB نفسِها كما يفعل المتصفّح."""
    ca, cb = _parse_hex(a), _parse_hex(b)
    return "#" + "".join(f"{round(x * t + y * (1 - t)):02X}" for x, y in zip(ca, cb))


AA_NON_TEXT = 3.0


def _saturate(hexc, amount, linear):
    """‏`saturate()` بمصفوفة Filter Effects، في sRGB أو في الخطّيّ (‏color-interpolation-filters).
    لا نعرف أيَّ الفضاءين يطبّقه Chromium على ‏backdrop-filter دون قياسٍ حيّ — فيُحسَب الاثنان ويغلب الأسوأ."""
    s = amount
    m = ((0.213 + 0.787 * s, 0.715 - 0.715 * s, 0.072 - 0.072 * s),
         (0.213 - 0.213 * s, 0.715 + 0.285 * s, 0.072 - 0.072 * s),
         (0.213 - 0.213 * s, 0.715 - 0.715 * s, 0.072 + 0.928 * s))
    c = [x / 255 for x in _parse_hex(hexc)]
    if linear:
        c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    out = [min(1.0, max(0.0, sum(m[i][j] * c[j] for j in range(3)))) for i in range(3)]
    if linear:
        out = [12.92 * x if x <= 0.0031308 else 1.055 * x ** (1 / 2.4) - 0.055 for x in out]
    return "#" + "".join(f"{round(x * 255):02X}" for x in out)


def _split_top_commas(value):
    """يقسم قائمةَ طبقاتٍ على الفواصل **خارج** الأقواس."""
    out, depth, cur = [], 0, ""
    for ch in value:
        depth += (ch == "(") - (ch == ")")
        if ch == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += ch
    return out + [cur.strip()] if cur.strip() else out


@check("mihrab-glass.css: القشرةُ توهّجاتٌ وحدَها — لا بلاطةَ زخرفةٍ تقطعها الفجواتُ أسهمًا",
       subject="patches/mihrab-glass.css")
def _glass_shell_no_tile():
    """فجوةُ ‎10px‎ (القسم 2) أضيقُ من أيّ بلاطةٍ تُرسَم على القشرة: لا يظهر منها في الفجوة إلّا طرفٌ مقصوص.
    كانت زخرفةٌ نجميّةٌ ‎48px‎ تبدو أسهمًا ومقابضَ سحب، ثمّ حُصرت في إطار النافذة فانتقلت الأسهمُ إلى حافّتَيها
    (مراجعتا التجربة والشيفرة)؛ فحُذفت بقرار المالك. وهذا الحارسُ يمنع عودتَها أو بلاطةً غيرَها إلى القشرة:
    كلُّ طبقاتها تدرّجاتٌ بمقاس النافذة، بلا صورةٍ ولا مقاسِ بلاطة.
    """
    body = _glass_body()
    rules = [d for sel, d in _css_rules_any_depth(body) if sel.rstrip().endswith("> .monaco-grid-view")]
    assert len(rules) == 1, f"قاعدةُ القشرة وُجدت {len(rules)} مرّة"
    decls = dict(_css_decls(rules[0]))
    image = decls.get("background-image")
    assert image, "لا background-image في قاعدة القشرة — أين التوهّجات؟"
    layers = _split_top_commas(image)
    tiles = [x[:60] for x in layers if not x.startswith(("radial-gradient(", "linear-gradient("))]
    assert not tiles, f"طبقةٌ غيرُ تدرّجٍ على القشرة (بلاطة؟): {tiles}"
    # وما يُدخل بلاطةً من بابٍ آخر في الورقة كلِّها: الاختصارُ `background:` على القشرة، ومقاسُ خلفيّةٍ في أيّ قاعدةٍ
    # تستهدف القشرة، وطبقةٌ زائفةٌ عليها (مراجعةُ الشيفرة م-٤).
    for sel, d in _css_rules_any_depth(body):
        if ".monaco-grid-view" not in sel or ".monaco-grid-view " in sel:
            continue
        dd = dict(_css_decls(d))
        assert "background" not in dd, f"الاختصارُ background على القشرة («{sel[:60]}») يتجاوز هذا الحارس"
        # ‏`::before` والصيغةُ القديمةُ `:before`/`:after` سواء (مراجعةُ الاختبارات T7).
        assert not re.search(r"::?(before|after)\b", sel), (
            f"طبقةٌ زائفةٌ على القشرة («{sel[:60]}») — بلاطةٌ لا يراها الحارس")
        # وكلُّ قاعدةٍ على القشرة — لا الرئيسةُ وحدَها — تدرّجاتٌ فقط (نسخةُ حالةٍ كـ`:not(.x)` — T8).
        extra = [x[:60] for x in _split_top_commas(dd.get("background-image", ""))
                 if x and not x.startswith(("radial-gradient(", "linear-gradient("))]
        assert not extra, f"طبقةٌ غيرُ تدرّجٍ على القشرة في «{sel[:60]}» (بلاطة؟): {extra}"
        size = dd.get("background-size")
        assert size is None or all(v == "100% 100%" for v in _split_top_commas(size)), (
            f"background-size = {size} — مقاسُ بلاطةٍ على القشرة تقطعه الفجواتُ")


# ألوانُ القائمة الافتراضيّة في المنبع حين لا تكتبها السمة (‏colors/menuColors.ts ← inputColors.ts):
# ‏menu.background ← dropdown.background، و‏menu.foreground ← dropdown.foreground (‏#F0F0F0 داكنًا، و`foreground` فاتحًا).
_MENU_FG_DEFAULT = {"vs-dark": "#F0F0F0"}


@check("mihrab-glass.css: قاعدةُ القوائم على حاوياتها الأربع، ومضيفُ الظلّ مجرّدًا بلا :has() ولا :host",
       subject="patches/mihrab-glass.css")
def _glass_menu_hosts():
    """متغيّراتُ القوائم تعبر حدَّ الظلّ بالوراثة من المضيف — فالمضيفُ يُطابَق **مجرّدًا**: القائمةُ داخل ظلّه لا في
    ذرّيّته، و`:has(.monaco-menu-container)` لا يرى داخل الظلّ فلا يطابق أبدًا (سقط بها زجاجُ قائمة سياق المحرّر
    كلُّه، ولم يمسكه إلّا L3 — مراجعتا الشيفرة والاختبارات). ويُمسَك هنا ثابتًا بلا بناء."""
    body = _glass_body()
    m = re.search(r"([^{}]+)\{[^{}]*--mihrab-menu-item-height\s*:\s*var\(--mihrab-glass-menu-item-height\)", body)
    assert m, "لا قاعدةَ تضبط --mihrab-menu-item-height من --mihrab-glass-menu-item-height"
    sels = [" ".join(s.split()) for s in _split_top_commas(m.group(1).strip())]
    host = [s for s in sels if ".shadow-root-host" in s]
    assert all(not re.search(r":has\(|:host", s) for s in host), (
        f"مضيفُ الظلّ بشرطٍ لا يرى داخل الظلّ: {host} — ‏:has()/:host لا يبلغان القائمة فيسقط زجاجُ قائمة المحرّر")
    tails = [s.rsplit(") ", 1)[-1] for s in sels]
    want = [".context-view.monaco-menu-container", ".shadow-root-host", ".menubar-menu-items-holder", ".action-widget"]
    assert sorted(tails) == sorted(want), f"حاوياتُ القائمة {tails} لا {want}"
    # بنودُ ‏.action-widget صفوفُ قائمةٍ تأخذ ‏cornerRadius-small من قاعدة ‏.modern-ui في المنبع (‎4px‎) لا ‏medium:
    # فيأخذ الصفُّ نفسُه زاويةَ البند (قِيس على البناء: ‎4px‎ ⇐ ‎8px‎ — مراجعةُ التجربة)، لا ‏small كلُّه في القائمة (مراجعةُ الشيفرة).
    aw = [x for x in re.finditer(r"([^{}]+)\{([^{}]*)\}", body)
          if [" ".join(s.split()).rsplit(") ", 1)[-1] for s in _split_top_commas(x.group(1).strip())]
          == [".action-widget .monaco-list .monaco-list-row:not(.separator)"]
          and re.search(r"(?<![-\w])border-radius\s*:\s*var\(--mihrab-glass-menu-item-radius\)", x.group(2))]
    # ‏cornerRadius-small على أيّ قاعدةٍ في ‏.action-widget لا على ‏`.action-widget {` وحدها (مراجعةُ الاختبارات).
    assert not [x for x in re.finditer(r"([^{}]+)\{([^{}]*)\}", body)
                if ".action-widget" in x.group(1) and re.search(r"--vscode-cornerRadius-small\s*:", x.group(2))], (
        "‏cornerRadius-small مضبوطٌ على ‏.action-widget كلِّها — يبلغ منزلقَ التمرير وحقلَ البحث وأزرارَ الرأس")
    assert aw, "بنودُ القوائم الحديثة (‏.action-widget) بزاوية ‏cornerRadius-small المنبع (‎4px‎) لا زاويةِ بند القائمة"
    # الحافّةُ للوحة المفاتيح لا للفأرة: البندُ المركَّزُ **تحت المؤشّر** وحده بلا حافّة، في القائمتين اللتين في الصفحة
    # (قِيس: ‏:focus-visible يطابق عند المرور فلا تعمل قاعدةُ المنبع — مراجعةُ التجربة). بلا ‏:hover تسقط حافّةُ لوحة المفاتيح كلُّها.
    # درجاتُ النافذة القصيرة (مراجعتا الشيفرة والاختبارات): ‏‎≤848/804/756px‎ ⇐ ‏‎28/26/24px‎ **بهذا الترتيب** في المصدر — الأضيقُ
    # بعد الأوسع فيغلبه لتساوي الخصوصيّة — وكلٌّ خلف بوّابة السمتين. البندُ ‏h يحتاج نافذةً ‏‎≥ 23h + 154‎ (حدُّ القائمة ‏vh − 70
    # مقيسًا، و«ملف» بندًا ‏22 وهامشُ بند): فكلُّ درجةٍ يجب أن تبدأ فوق حدّ ما بعدها **بهامش ‎3px‎ على الأقلّ** — الحدُّ مقيسٌ
    # تقريبًا (‏~70)، وبهامش ‎1px‎ يكفي بكسلٌ ليختفي «خروج» (مراجعتا التجربة والاختبارات).
    tiers = re.findall(r"@media\s*\(max-height:\s*(\d+)px\)\s*\{\s*([^{}]+?)\s*\{\s*--mihrab-glass-menu-item-height\s*:\s*(\d+)px\s*;\s*\}\s*\}", body)
    got = [(int(h), int(v)) for h, _s, v in tiers]
    assert got == [(848, 28), (804, 26), (756, 24)], (
        f"درجاتُ النافذة القصيرة {got} لا [(848, 28), (804, 26), (756, 24)] بهذا الترتيب — الأضيقُ يجب أن يأتي بعد الأوسع")
    for _h, sel, _v in tiers:
        assert re.search(r"floating-panels\.modern-ui-frosted-glass:is\(\.mihrab-[^)]*dark[^)]*,\s*\.mihrab-[^)]*light[^)]*\)\s*$", " ".join(sel.split())), (
            f"درجةُ النافذة القصيرة ليست خلف بوّابة سمتَي محراب: {sel[:90]}")
    base_h = float(re.search(r"--mihrab-glass-menu-item-height\s*:\s*(\d+)px", body).group(1))
    bounds = [(10**9, base_h)] + [(h, v) for h, v in got]
    # الدرجةُ الصغرى تمتدّ إلى ما دون حدّها، فلا شرطَ عليها (‏‎125%‎ على ‎1366×768‎ حدٌّ معروف).
    for (upper, v), (lower, _v2) in zip(bounds, bounds[1:]):
        need = 23 * v + 154
        assert lower + 1 - need >= 3, (
            f"البندُ {v:g}px يبدأ من نافذةٍ {lower + 1}px وهو يحتاج {need}px لتتّسع «ملف» بهامشِ بند — والهامشُ دون ‎3px‎")
    hv = [x for x in re.finditer(r"([^{}]+)\{([^{}]*)\}", body)
          if re.search(r"outline\s*:\s*none\s*!important", x.group(2))
          and ".action-menu-item" in x.group(1)]
    hv_tails = sorted(" ".join(s.split()).rsplit(") ", 1)[-1] for x in hv for s in _split_top_commas(x.group(1).strip()))
    assert hv_tails == sorted([".context-view.monaco-menu-container .monaco-menu .action-item.focused:hover > .action-menu-item",
                               ".menubar-menu-items-holder .monaco-menu .action-item.focused:hover > .action-menu-item"]), (
        f"حافّةُ البند تحت الفأرة: {hv_tails} — يجب أن تُخفى عن البند الذي تحت المؤشّر وحده (‏.focused:hover) في القائمتين")


@check("mihrab-glass.css: نصُّ القوائم الزجاجيّة واختصاراتُها ‎≥4.5:1‎، وحافّةُ التحديد ‎≥3:1‎، فوق المحرّر والقشرة والتوهّج حتّى أدنى شفافيّة",
       subject="patches/mihrab-glass.css", reads=["extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/package.json", "build/patch_menu_tokens.py", "patches/manifest.py"])
def _glass_menu_contrast(over=None, floor=None):
    """القائمةُ (القسم ٦) زجاجٌ مصبوغٌ بلون التمييز بكثافة «إعدادِ المستخدم ناقصَ عشر نقاط» — فوق ما يقع خلفها:
    المحرّرُ غالبًا، والقشرةُ وذروةُ توهّجها أحيانًا (قائمةُ شريط القوائم، وقائمةُ السياق قرب الحافّة). والإعدادُ
    ينزل إلى ‎50%‎ (‏ModernUIFrostedGlassOpacity.Minimum)، فالقائمةُ إلى ‎40%‎: يُقاس النصُّ عند الافتراضيّ وعند الأدنى،
    على خلفيّة القائمة وعلى البند المحدَّد (‏list.hoverBackground بلون التمييز). والتمويهُ لا يُحسَب (متشائم).
    """
    body = _glass_body()
    num = lambda var: float(re.search(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", body).group(1)) / 100
    tint, selection = num("--mihrab-glass-menu-tint"), num("--mihrab-glass-menu-selection")
    m = re.search(r"--modern-ui-glass-menu-background:\s*color-mix\(in srgb,\s*color-mix\(in srgb,\s*var\(--vscode-focusBorder\)\s*"
                  r"var\(--mihrab-glass-menu-tint\),\s*var\(--modern-ui-solid-menu-background\)\)\s*"
                  r"calc\(var\(--modern-ui-glass-opacity, 80%\) - (\d+)%\),\s*transparent\)", body)
    assert m, "صيغةُ خلفيّة القائمة ليست المقيسة: مزجُ لون التمييز بلون القائمة، بكثافة الإعداد ناقصَ نسبة"
    off = float(m.group(1)) / 100
    v = _glass_values()
    theme_cls = _glass_theme_classes()

    # افتراضُ شفافيّة الاختصار من المُرقِّع نفسِه (قيمةُ المنبع) لا منسوخًا (مراجعةُ الشيفرة).
    kb_default = re.search(r'KB_OPACITY = "var\(--mihrab-menu-keybinding-opacity, ([\d.]+)\)"',
                           _read(os.path.join(ROOT, "build", "patch_menu_tokens.py")))
    assert kb_default, "KB_OPACITY في patch_menu_tokens.py ليس بالصيغة المقيسة"
    kb_default = float(kb_default.group(1))
    kb_rules = {fn: re.search(r"\." + re.escape(theme_cls[fn]) + r"\s*\{[^}]*--mihrab-menu-keybinding-opacity\s*:\s*([\d.]+)\s*;", body)
                for fn in M.GLASS_THEME_FILES}
    # كلُّ ضبطٍ للمتغيّر في الورقة يجب أن يُنسَب إلى قاعدة سمةٍ بعينها هنا — وإلّا قِيس الافتراضُ وهو غيرُ ما يُرسَم
    # (قاعدةٌ عامّةٌ للسمتين، أو ‏:is()، أو قيمةُ ‏var()) — فيفشل الحارسُ لا يتفاءل (مراجعةُ الشيفرة).
    seen = len(re.findall(r"--mihrab-menu-keybinding-opacity\s*:", body))
    assert seen == sum(1 for x in kb_rules.values() if x), (
        f"--mihrab-menu-keybinding-opacity يُضبط {seen} مرّةً ولا يُنسب منها إلى قاعدة سمةٍ إلّا "
        f"{sum(1 for x in kb_rules.values() if x)} — لا يدري الحارسُ أيَّ شفافيّةٍ يقيس")

    def kb_opacity(fn):
        """شفافيّةُ الاختصار: افتراضُ المُرقِّع، أو ما تضبطه الورقةُ في قاعدةٍ تخصّ هذه السمةَ وحدها."""
        return float(kb_rules[fn].group(1)) if kb_rules[fn] else kb_default
    edges = []
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    worst = []
    for fn in M.GLASS_THEME_FILES:
        # [AC-04] قيمُ السمة: لكلّ سمةٍ توهّجُها حين يقيس حارسُ المظهر (‏_accent_look)، وإلّا قيمُ الورقة.
        vf = {**v, **(v.get("per") or {}).get(fn, {})}
        td = json.load(open(os.path.join(ext, fn), encoding="utf-8"))
        c = colors_of(td)
        if over:
            c = {**c, **over[fn]}
        kind = td.get("type", "dark")
        menu_bg = c.get("menu.background") or c.get("dropdown.background")
        assert menu_bg, f"[{fn}] لا menu.background ولا dropdown.background"
        fg = c.get("menu.foreground") or c.get("dropdown.foreground") or _MENU_FG_DEFAULT.get(
            "vs-dark" if kind == "dark" else "vs", None) or c.get("foreground")
        inner = _mix_hex(c["focusBorder"], menu_bg, tint)
        grounds = [("المحرّر", c["editor.background"])]
        for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground"):
            if k in c:
                grounds.append((k, c[k]))
                grounds += [(f"توهّج {name}/{k}", _mix_hex(c[key], c[k], a))
                            for name, key, a in (("الفيروزيّ", "focusBorder", vf["teal"]), ("السفليّ", "focusBorder", vf["bottom"]))]
        for opacity in (0.80, 0.50):
            alpha = max(floor, opacity - off) if floor is not None else opacity - off
            for where, back in grounds:
                bg = _mix_hex(inner, back, alpha)
                sel = _mix_hex(c["focusBorder"], bg, selection)
                # والاختصارُ (‏.keybinding) بلون النصّ نفسِه وشفافيّة ‏--mihrab-menu-keybinding-opacity (‏0.7 افتراضًا، ‏0.85 في الفاتحة)، تُرفَع على
                # البند المحدَّد (‏opacity: unset) — نصٌّ يُقرأ ليُتعلَّم (مراجعةُ التجربة: ‎4.3:1‎ في الفاتحة).
                for state, ground, text in (("القائمة", bg, fg), ("البند المحدَّد", sel, fg), ("الاختصار", bg, _mix_hex(fg, bg, kb_opacity(fn)))):
                    r = _contrast(text, ground)
                    worst.append((r, f"[{td.get('name', fn)}] {state} فوق {where} بشفافيّة {round(opacity * 100)}%: {text} على {ground} = {r:.2f}"))
                # حافّةُ البند المحدَّد لِتنقُّل لوحة المفاتيح (‏menu.selectionBorder): مؤشّرُ حالةٍ غيرُ نصّيّ ‎≥3:1‎ مع خلفيّة القائمة
                # ومع صبغة التحديد معًا (مراجعةُ التجربة: الصبغةُ وحدها ‎1.6:1‎) — بحدّها هي، ‎3‎ (‏WCAG 1.4.11).
                edge = c.get("menu.selectionBorder")
                assert edge, f"[{fn}] لا menu.selectionBorder — التنقّلُ بلوحة المفاتيح بلا مؤشّرٍ ‎≥3:1‎"
                for ground in (bg, sel):
                    r = _contrast(edge, ground)
                    edges.append((r, f"[{td.get('name', fn)}] حافّةُ التحديد فوق {where} بشفافيّة {round(opacity * 100)}%: {edge} على {ground} = {r:.2f}"))
    worst.sort()
    bad = [w for r, w in worst if r < AA_MIN]
    assert not bad, f"{len(bad)} حالة دون ‎4.5:1‎ — أدناها: " + " · ".join(bad[:3])
    edges.sort()
    bad = [w for r, w in edges if r < AA_NON_TEXT]
    assert not bad, f"{len(bad)} حالة لحافّة التحديد دون ‎3:1‎ — أدناها: " + " · ".join(bad[:3])


@check("mihrab-glass.css: نصُّ لوحة الأوامر والإشعارات ‎≥4.5:1‎ فوق المحرّر والقشرة والتوهّج حتّى أدنى شفافيّة",
       subject="patches/mihrab-glass.css", reads=["extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/package.json", "patches/manifest.py"])
def _glass_popup_contrast(over=None, floor=None):
    """لوحةُ الأوامر والإشعاراتُ (القسم ١٠) بكثافة «إعدادِ المستخدم ناقصَ عشر نقاط»: الإعدادُ ينزل إلى ‎50%‎ فهي إلى ‎40%‎
    (مراجعةُ الاختبارات: لم يكن يقيسها حارس). ألوانُها كما يشتقّها المنبع: ‏quickInput.*/notifications.* ← ‏editorWidget.* ← ‏foreground."""
    body = _glass_body()
    offs = [float(x) / 100 for x in re.findall(r"--modern-ui-glass-(?:quick-input|notifications)-background\s*:\s*color-mix\([^;]*?"
                                               r"calc\(var\(--modern-ui-glass-opacity, 80%\) - (\d+)%\)", body)]
    assert len(offs) == 2, f"صيغتا زجاج لوحة الأوامر والإشعارات: وُجد {len(offs)}"
    v = _glass_values()
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    worst = []
    for fn in M.GLASS_THEME_FILES:
        # [AC-04] قيمُ السمة: لكلّ سمةٍ توهّجُها حين يقيس حارسُ المظهر (‏_accent_look)، وإلّا قيمُ الورقة.
        vf = {**v, **(v.get("per") or {}).get(fn, {})}
        td = json.load(open(os.path.join(ext, fn), encoding="utf-8"))
        c = colors_of(td)
        if over:
            c = {**c, **over[fn]}
        widget_bg = c.get("editorWidget.background")
        widget_fg = c.get("editorWidget.foreground") or c["foreground"]
        surfaces = [("لوحة الأوامر", c.get("quickInput.background") or widget_bg, c.get("quickInput.foreground") or widget_fg),
                    ("الإشعار", c.get("notifications.background") or widget_bg, c.get("notifications.foreground") or widget_fg)]
        grounds = [("المحرّر", c["editor.background"])]
        for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground"):
            if k in c:
                grounds.append((k, c[k]))
                grounds += [(f"توهّج {name}/{k}", _mix_hex(c[key], c[k], a))
                            for name, key, a in (("الفيروزيّ", "focusBorder", vf["teal"]), ("السفليّ", "focusBorder", vf["bottom"]))]
        for (name, bg, fg), off in zip(surfaces, offs):
            assert bg, f"[{fn}] لا لونَ لخلفيّة {name}"
            for opacity in (0.80, 0.50):
                for where, back in grounds:
                    ground = _mix_hex(bg, back, max(floor, opacity - off) if floor is not None else opacity - off)
                    r = _contrast(fg, ground)
                    worst.append((r, f"[{td.get('name', fn)}] {name} فوق {where} بشفافيّة {round(opacity * 100)}%: {fg} على {ground} = {r:.2f}"))
    worst.sort()
    bad = [w for r, w in worst if r < AA_MIN]
    assert not bad, f"{len(bad)} حالة دون ‎4.5:1‎ — أدناها: " + " · ".join(bad[:3])


@check("mihrab-glass.css: تباين AA للنصّ فوق الزجاج عند ذروة التوهّج — لا فوق القشرة الهادئة",
       subject="patches/mihrab-glass.css", reads=["extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/package.json", "patches/manifest.py"])
def _glass_contrast(over=None):
    """يحسب ما يراه القارئ فعلًا، طبقةً فوق طبقة كما يرسمها المتصفّح:

      القشرةُ (النشطةُ وغيرُ النشطة) ← التوهّجُ بكامل شدّته عند ذروته ← تعبئةُ البطاقة بكثافتها
      الدنيا ← **اللمعةُ البيضاءُ** بنسبة سمتها ← (رأسُ القسم بكثافته فوق ذلك كلِّه) ← النصّ.

    والنموذجُ متشائمٌ: لا تمويهَ يخفّف التوهّج، واللمعةُ بذروتها (أعلى البطاقة، حيث العنوانُ وذروةُ
    التوهّج معًا) **وبلا لمعةٍ** معًا (فهي في الفاتحة ترفع التباين). وكان يغفل اللمعةَ فأخضرَّ وعنوانُ
    الشريط في الداكنة ‎3.5:1‎ (مراجعتا الشيفرة والاختبارات)، ويغفل سطحَ شريط الأنشطة وأيقوناتِه غيرَ النشطة
    (‎2.2:1‎؛ وحدُّها ‎3:1‎ لأنّها عناصرُ غيرُ نصّيّة — WCAG 1.4.11).
    """
    v = _glass_values()
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    TEXT = ("foreground", "sideBar.foreground", "sideBarTitle.foreground",
            "panelTitle.activeForeground", "activityBar.foreground", "sideBarSectionHeader.foreground")
    for fn in M.GLASS_THEME_FILES:
        # [AC-04] قيمُ السمة: لكلّ سمةٍ توهّجُها حين يقيس حارسُ المظهر (‏_accent_look)، وإلّا قيمُ الورقة.
        vf = {**v, **(v.get("per") or {}).get(fn, {})}
        td = json.load(open(os.path.join(ext, fn), encoding="utf-8"))
        c = colors_of(td)
        if over:
            c = {**c, **over[fn]}
        label = td.get("name", fn)
        shells = [c[k] for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground") if k in c]
        assert shells, f"[{label}] لا لونَ قشرة"
        # ما خلف البطاقة يُشبَّع قبل أن تُركَّب عليه التعبئة (‏backdrop-filter): ‏saturate يزيد التوهّجَ حدّةً.
        peaks = [(f"{name}/{shell}/{space}", _saturate(_mix_hex(c[key], shell, a), vf["saturate"][fn], space == "خطّيّ"))
                 for shell in shells
                 for name, key, a in (("الفيروزيّ", "focusBorder", vf["teal"]),
                                      ("السفليّ", "focusBorder", vf["bottom"]))
                 for space in ("sRGB", "خطّيّ")]
        surfaces = ("sideBar.background", "panel.background",
                    "modernActivityBar.background" if "modernActivityBar.background" in c else "activityBar.background")
        # حبّةُ شريط العنوان (القسم ٧): لونُ الشريط الجانبيّ بكثافة البطاقات ناقصَ نسبتها، ونصُّ الشريط فوقها نشطًا وغيرَ
        # نشط — فوق ذروة التوهّج أعلى النافذة حيث هي.
        # والنافذةُ غيرُ النشطة بقشرتها وتوهّجها الخافت (‏`:has(.part.titlebar.inactive)`)، لا بذروة النشطة.
        states = [("titleBar.activeForeground", "modernUI.shellBackground", vf["teal"], vf["bottom"]),
                  ("titleBar.inactiveForeground", "modernUI.inactiveShellBackground", vf["teal_inactive"], vf["bottom_inactive"])]
        for k, shell_key, teal, bottom in states:
            shell = c.get(shell_key) or c["modernUI.shellBackground"]
            for glow, backdrop in [(f"{name}/{shell}/{space}", _saturate(_mix_hex(c[key], shell, a), vf["saturate"][fn], space == "خطّيّ"))
                                   for name, key, a in (("الفيروزيّ", "focusBorder", teal), ("السفليّ", "focusBorder", bottom))
                                   for space in ("sRGB", "خطّيّ")]:
                for sheen in (0.0, vf["sheen"][fn]):
                    glass = _mix_hex("#FFFFFF", _mix_hex(c["sideBar.background"], backdrop, vf["tint"] - vf["titlebar_off"]), sheen)
                    r = _contrast(c[k], glass)
                    assert r >= AA_MIN, (
                        f"[{label}] {k} = {c[k]} فوق حبّة شريط العنوان عند ذروة التوهّج {glow} ولمعةٍ {sheen:.0%} "
                        f"({glass}) تباينه {r:.2f}:1 < {AA_MIN}:1 — خفّف نقصانَ --mihrab-glass-titlebar-tint في {M.GLASS_CSS}")
        for surface_key in surfaces:
            for glow, backdrop in peaks:
                for sheen in (0.0, vf["sheen"][fn]):
                    glass = _mix_hex("#FFFFFF", _mix_hex(c[surface_key], backdrop, vf["tint"]), sheen)
                    grounds = [("البطاقة", glass)]
                    if surface_key == "sideBar.background" and "sideBarSectionHeader.background" in c:
                        grounds.append(("رأس القسم", _mix_hex(c["sideBarSectionHeader.background"], glass, vf["header"])))
                    for where, ground in grounds:
                        checks = [(k, AA_MIN) for k in TEXT if k in c]
                        if "activityBar" in surface_key:
                            checks.append(("activityBar.inactiveForeground", AA_NON_TEXT))
                        for k, need in checks:
                            if k not in c:
                                continue
                            r = _contrast(c[k], ground)
                            assert r >= need, (
                                f"[{label}] {k} = {c[k]} فوق {where} ({surface_key}) عند ذروة التوهّج {glow} "
                                f"ولمعةٍ {sheen:.0%} ({ground}) تباينه {r:.2f}:1 < {need}:1 — أغمِق/فتِّح اللون في "
                                f"gen_themes.py أو خفّف اللمعةَ أو ارفع --mihrab-glass-tint-base في {M.GLASS_CSS}")


@check("[AC-05] نافذةٌ يُرى ما خلفها: القشرةُ وحدها تشفّ، والبطاقاتُ والقوائمُ ولوحةُ الأوامر تُقرأ ‎≥4.5:1‎ فوق الأسود والأبيض",
       subject="patches/mihrab-glass.css", reads=["build/patch_window_backdrop.py", "extensions/mihrab-welcome/package.json", "tests/bundle/check_injected.py", "extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/package.json", "build/patch_menu_tokens.py", "patches/manifest.py"])
def _glass_window_backdrop():
    """على ويندوز وماك تُجعَل النافذةُ شفّافة (‏build/patch_window_backdrop.py) فيقع خلف القشرة ما لا نعرفه: صورةٌ، أو مستندٌ أبيض،
    أو نافذةٌ أخرى. فتشفّ القشرةُ وحدها بقدر ‏--mihrab-window-shell، وتُحمى الأسطحُ بكثافةٍ دنيا. وهنا: ‏(١) الرقعةُ تُعلِم
    الصفحةَ بالنوعين اللذين تسألهما الورقةُ بأعيانهما، ‏(٢) الكتلةُ بصيغها المقيسة — أرضيّاتٌ فوق صيغ النافذة المُصمَتة نفسِها
    لا مكانَها، والقشرةُ على العنصر والشبكةُ شفّافة، ‏(٣) **حرّاسُ التباين الأربعة أنفسُهم** بالقشرة كما تصير فوق الأسود وفوق
    الأبيض (وكلُّ ما خلفها بينهما)، وبكثافة البطاقات الدنيا، وبأرضيّتَي القوائم ولوحة الأوامر — عند كلّ قوّة توهّجٍ من ‏0
    إلى الكاملة (التباينُ ليس رتيبًا فيها). والتمويهُ لا يبلغ ما خلف النافذة فلا يُحسَب."""
    solid, block = _glass_backdrop_split()
    assert block, f"لا كتلةَ نافذةٍ شفّافة في {M.GLASS_CSS} («{BACKDROP_QUERY}»)"
    patcher = _read(os.path.join(ROOT, "build", "patch_window_backdrop.py"))
    assert "--mihrab-window-backdrop: ${mode};" in patcher, "الرقعةُ لا تُعلِم الصفحةَ بـ--mihrab-window-backdrop"
    wrong = {k: v for k, v in _backdrop_table().items() if v != _backdrop_expected(*json.loads(k))}
    assert not wrong, ("‏mihrabWindowBackdrop: خارج ويندوز وماك وبشريط العنوان الأصليّ لا شيء؛ و‏none مُصمَتة، و‏clear بطلبه، وما سواهما "
                       "(والغيابُ) زجاجُ النظام بشرط ويندوز ١١ ‏22H2 (وماك بلا شرط) — خالف الجدولَ في (النظام، أصليّ، القيمة، الإصدار): "
                       + "؛ ".join(f"{k} ⇐ {v}" for k, v in list(wrong.items())[:4]))
    # ما تُعلِم به الرقعةُ يُستنتج من سلوك ‏mihrabWindowBackdrop نفسِها (جدولٌ يُشغَّل بـnode) لا من تعليق النوع.
    sent = {r for r in _backdrop_table().values() if r is not None}
    asked = set(re.findall(r"style\(--mihrab-window-backdrop: (\w+)\)", BACKDROP_QUERY))
    assert sent == asked, f"الرقعةُ تُعلِم بـ{sorted(sent)} والورقةُ تسأل {sorted(asked)} — نوعٌ لا تشفّ معه القشرة أو لا يُحمى"
    # الإعدادُ: قيمُه ما تفهمه الرقعة، وافتراضُه ما تفعله حين يغيب المفتاح — والعمليّةُ الرئيسةُ لا تعرف افتراضاتِ الامتداد،
    # فالغيابُ عندها هو الافتراض (قرارُ المستخدم: ‏blur، و‏clear اختيار).
    pkg = json.load(open(os.path.join(ROOT, "extensions", "mihrab-welcome", "package.json"), encoding="utf-8"))
    setting = pkg["contributes"]["configuration"]["properties"]["mihrab.appearance.windowBackdrop"]
    assert set(setting["enum"]) == sent | {"none"} and setting["default"] == "blur", (
        f"الإعداد: القيم {setting['enum']} والافتراض {setting['default']} — والرقعةُ تفهم {sorted(sent | {'none'})} وافتراضُها blur")
    # والنافذةُ تُنشأ بما يقوله النوعُ، وتُسجَّل فيتخطّاها حفظُ الألوان، وتُعلَم صفحتُها بعد كلّ تحميل — والصفحةُ شفّافةُ الخلفيّة.
    texts = _backdrop_patch_texts()
    wi, wt = texts["windowImpl.ts"], texts["windows.ts"]
    shape = {
        "تُسأل للنافذة الرئيسة بشريطٍ مخصَّص وحدها": r"const mihrabBackdrop = !config\.isSessionsWindow && \(isMacintosh \|\| options\.frame === false\) \? "
                                                      r"mihrabWindowBackdrop\(configurationService\) : undefined;",
        # ‏[MAC-02] مادّةُ ماك ‏fullscreen-ui بالقياس: يمرّ منها ‎6–8%‎ في السمتين، ومن under-window أقلُّ من ‎3%‎ (لا يُلاحَظ).
        "‏acrylic (وعلى ماك ‏fullscreen-ui) لـblur وtransparent لـclear": r"if \(mihrabBackdrop === 'blur'\) \{\s*if \(isMacintosh\) \{\s*options\.vibrancy = 'fullscreen-ui';[^\n]*\n\s*"
                                               r"\} else \{\s*options\.backgroundMaterial = 'acrylic';\s*\}\s*\} else if \(mihrabBackdrop === 'clear'\) \{\s*"
                                               r"options\.transparent = true;\s*\}",
        "بلونٍ شفّافٍ عند الإنشاء على ويندوز وحده": r"options\.transparent = true;\s*\}\s*if \(mihrabBackdrop && !isMacintosh\) \{\s*options\.backgroundColor = '#00000000';[^\n]*\n\s*\}",
        "تُضاف النافذةُ إلى mihrabBackdropWindows": r"new electron\.BrowserWindow\(options\);[^}]*?if \(mihrabBackdrop\) \{\s*"
                                                     r"const win = this\._win;\s*mihrabBackdropWindows\.add\(win\);",
        "تُعلَم الصفحةُ بعد كلّ تحميل": r"win\.webContents\.on\('dom-ready', \(\) => \{ void win\.webContents\.insertCSS\("
                                        r"mihrabBackdropCss\(mihrabBackdrop\)\); \}\);",
    }
    missing = [k for k, pat in shape.items() if not re.search(pat, wi)]
    assert not missing, f"إنشاءُ النافذة: ليس {'، ولا '.join(missing)}"
    # أزرارُ النظام (‏controlsStyle: native) على الزجاج: لونُ طبقتها شفّافٌ عند الإنشاء وفي كلّ تحديث — الصفحةُ ترسله مُصمَتًا
    # (‏makeOpaque) ومسارُ التعتيم (‏dimColor) يُسقط الشفافيّة، فكانت كتلةً داكنةً فوق الزجاج (قِيست حيّة).
    assert re.search(r"export const MIHRAB_CLEAR_OVERLAY = '#[0-9A-Fa-f]{6}00';", wt), (
        "‏MIHRAB_CLEAR_OVERLAY ليس لونًا شفّافًا (#RRGGBB00) — أزرارُ النظام كتلةٌ فوق الزجاج")
    overlay = {
        # قبل ‏`new BrowserWindow(options)`: تلي كتلةَ النوع مباشرةً (النصوصُ موصولة، فالموضعُ لا يُعرف إلّا بما يجاوره).
        "شفّافةً عند الإنشاء": r"options\.backgroundColor = '#00000000';[^\n]*\n\s*\}\s*"
                               r"if \(mihrabBackdrop && typeof options\.titleBarOverlay === 'object'\) \{\s*"
                               r"options\.titleBarOverlay\.color = MIHRAB_CLEAR_OVERLAY;",
        "شفّافةً في كلّ تحديث (ومنه التعتيم)": r"color: mihrabClearOverlay\(win\) \? MIHRAB_CLEAR_OVERLAY : ",
    }
    missing = [k for k, pat in overlay.items() if not re.search(pat, wi)]
    assert not missing, f"أزرارُ النظام ليست {'، ولا '.join(missing)} — كتلةٌ داكنةٌ فوق الزجاج"
    # ‏[GP-04] وبلا زجاج على ويندوز أيضًا: ‏mihrabClearOverlay يُشغَّل بـnode على (ويندوز، زجاج، الوكلاء) — زجاجٌ أو ويندوز
    # ليست نافذةَ الوكلاء. وبمجموعتها لا بمجموعة الزجاج (تلك يتخطّاها حفظُ الألوان فتفقد المُعتمةُ خلفيّتَها — مراجعةُ الشيفرة).
    got = _clear_overlay_table(wt)
    wrong = {k: v for k, v in got.items() if v != (json.loads(k)[1] or (json.loads(k)[0] and not json.loads(k)[2]))}
    assert not wrong, ("‏mihrabClearOverlay: الطبقةُ شفّافةٌ للزجاج، ولكلّ نافذةٍ على ويندوز غيرِ نافذة الوكلاء — خالف الجدولَ في "
                       "(ويندوز، زجاج، الوكلاء): " + "؛ ".join(f"{k} ⇐ {v}" for k, v in list(wrong.items())[:4]))
    # بعد كتلة الزجاج مباشرةً وقبل ‏setWin (أوّلِ ‏updateWindowControls) — النصوصُ موصولة، فالموضعُ بما يجاوره.
    assert re.search(r"\}, \(\) => \{[^}\n]*\}\);\s*\}\)\);\s*\}\s*\}\s*if \(config\.isSessionsWindow\) \{\s*"
                     r"mihrabOpaqueOverlayWindows\.add\(this\._win\);", wi), (
        "نافذةُ الوكلاء لا تُسجَّل في mihrabOpaqueOverlayWindows بعد إنشائها — طبقتُها تصير شفّافةً على ويندوز")
    _overlay_l2_table()
    _backdrop_l2_table()
    assert "mihrabClearOverlay" not in texts["themeMainServiceImpl.ts"] and "mihrabOpaqueOverlayWindows" not in texts["themeMainServiceImpl.ts"], (
        "حفظُ الألوان يقرأ مجموعةَ الطبقة لا مجموعةَ الزجاج — نافذةٌ مُعتمةٌ تفقد لونَ خلفيّتها")
    assert ("return `:root { --mihrab-window-backdrop: ${mode}; } html, body { background: transparent !important; }`;" in wt), (
        "‏mihrabBackdropCss: الصفحةُ تبقى مُصمَتةً (بلا html, body شفّافين) أو لا تُعلَم بالنوع")
    # ما قيس على البناء ويُصلَح في الرقعة نفسِها: (أ) حفظُ الألوان لا يعيد النافذةَ مُصمَتة، (ب) الشاشةُ الكاملةُ في ‏clear —
    # Electron يحاكيها فيقول ‏isFullScreen() ‏false فكان F11 يدخل ولا يخرج: الحالُ تُبدَأ عند الإنشاء، وتُحفَظ عند طلبها، وتُقرأ منها.
    assert "if (!mihrabBackdropWindows.has(window)) {" in patcher, "حفظُ الألوان (updateBackgroundColor) يعيد النافذةَ الشفّافةَ مُصمَتة"
    fs_parts = {"تُبدَأ عند إنشاء نافذة clear على ويندوز وحده (ماك يعرف حالَه)": r"if \(mihrabBackdrop === 'clear' && isWindows\) \{\\n\"\s*\"\t+this\.mihrabEmulatedFullScreen = false;",
                "تُحفَظ عند طلبها": r"if \(typeof this\.mihrabEmulatedFullScreen === 'boolean'\) \{\\n\"\s*\"\t+this\.mihrabEmulatedFullScreen = fullscreen;",
                "تُقرأ منها": r"if \(typeof this\.mihrabEmulatedFullScreen === 'boolean'\) \{\\n\"\s*\"\t+return this\.mihrabEmulatedFullScreen;"}
    missing = [k for k, pat in fs_parts.items() if not re.search(pat, patcher)]
    assert not missing, f"حالُ الشاشة الكاملة لنافذة clear لا {'، ولا '.join(missing)} — F11 يدخل ولا يخرج"
    # وما يدخلها أو يخرجها من غير ‏setFullScreen (فيديو في صفحة، أو النظام) يُحفَظ من حدثَي Electron — وإلّا كذبت الحالُ عكسًا.
    for ev, val in (("enter-full-screen", "true"), ("leave-full-screen", "false")):
        assert re.search(r"win\.on\('" + ev + r"', \(\) => \{ this\.mihrabEmulatedFullScreen = " + val + r"; \}\);", patcher), (
            f"حالُ الشاشة الكاملة لنافذة clear لا تُحفَظ من «{ev}» — شاشةٌ كاملةٌ من غير F11 تُبقيها قديمةً فيحتاج F11 ضغطتين")
    # ‏[MAC-02] والكتلةُ متّصلةٌ بترتيبها: الحالُ ومراقِباها داخل شرط ويندوز (ماك يعرف حالَه)، والإعلامُ خارجه لكلّ نظام —
    # وإلّا بقيت صفحةُ ماك مُصمَتةً كما كانت قبل MAC-02 (مراجعةُ الاختبارات: نجا العطبان).
    assert re.search(r"mihrabBackdropWindows\.add\(win\);\s*if \(mihrabBackdrop === 'clear' && isWindows\) \{\s*this\.mihrabEmulatedFullScreen = false;\s*(?://[^\n]*\s*)*"
                     r"win\.on\('enter-full-screen', [^\n]*\n\s*win\.on\('leave-full-screen', [^\n]*\n\s*\}\s*win\.webContents\.on\('dom-ready', [^\n]*\n\s*if \(isMacintosh\) \{", wi), (
        "بعد تسجيل النافذة ليس: حالُ الشاشة الكاملة ومراقِباها على ويندوز وحده، ثمّ إعلامُ الصفحة لكلّ نظام")
    # وعلى ماك لونُها لونُ السمة حتّى تُرسم الواجهة (الإقلاعُ وكلُّ تحميل)، ثمّ شفّاف — وإلّا ظهرت لوحًا فارغًا فوق سطح المكتب (مراجعةُ التجربة).
    assert re.search(r"if \(isMacintosh\) \{\s*(?://[^\n]*\s*)*const mihrabColour = \(colour: string\) => \{ if \(!win\.isDestroyed\(\)\) \{ win\.setBackgroundColor\(colour\); \} \};\s*"
                     r"let mihrabLoads = 0;[^\n]*\n\s*const mihrabCover = \(\) => \{ mihrabLoads\+\+; mihrabColour\(this\.themeMainService\.getBackgroundColor\(\)\); \};\s*"
                     r"win\.webContents\.on\('did-navigate', mihrabCover\);[^\n]*\n\s*win\.webContents\.on\('render-process-gone', mihrabCover\);\s*"
                     r"this\._register\(this\.onDidSignalReady\(\(\) => \{\s*const load = mihrabLoads;[^\n]*\n\s*"
                     r"win\.webContents\.executeJavaScript\('new Promise\(r => requestAnimationFrame\(\(\) => requestAnimationFrame\(\(\) => r\(0\)\)\)\)'\)\.then\(\(\) => \{\s*"
                     r"if \(load === mihrabLoads\) \{\s*mihrabColour\('#00000000'\);\s*\}\s*\}, \(\) => \{[^}\n]*\}\);\s*\}\)\);\s*\}", wi), (
        "ماك: النافذةُ ليست بلون السمة حتّى تُرسم الواجهة ثمّ شفّافة — لوحٌ فارغٌ لحظةَ الإقلاع، أو زجاجٌ لا يظهر")
    # ولا يُبطله سطرٌ آخر: لا لونَ ولا مادّةَ يُكتبان في غير مواضعهما (مراجعةُ الاختبارات: نجا لونٌ يُكتب بعد الكتلة).
    once = {"win.setBackgroundColor(": 1, ".setBackgroundColor(": 1, "mihrabColour(": 2, "mihrabLoads": 4, "options.backgroundColor =": 1, "options.vibrancy": 1,
            "options.backgroundMaterial": 1, ".setVibrancy(": 0, ".setBackgroundMaterial(": 0, "delete options": 0, "Object.assign(options": 0}
    extra = {k: wi.count(k) for k, n in once.items() if wi.count(k) != n}
    assert not extra, f"windowImpl.ts: خلفيّةُ النافذة تُكتب في غير موضعها، فيُبطل سطرٌ ما قبله: {extra}"
    # (ج) افتراضُ ‏window.systemColorTheme يتغيّر حيث زجاجُ النظام (ويندوز وماك ‏[MAC-02]) ولينكس كالمنبع، وفي الموضعين معًا:
    # بدونه على ماك تضع المادّةُ الفاتحةُ غشاوةً رماديّةً على السمة الداكنة (قِيس).
    assert patcher.count("isWindows || isMacintosh ? 'auto' : 'default'") == 2 and "'auto'); //" not in patcher and "default: 'auto'," not in patcher, (
        "افتراضُ window.systemColorTheme ليس ‏auto على ويندوز وماك وحدهما، أو في موضعٍ دون الآخر — زجاجُ النظام بغير وضع السمة")
    # (د) مراجعةُ التجربة: تغييرُ النوع يسأل أن يُعاد التشغيل (relauncher)، وغيابُه افتراضُه — وإلّا غيّره المستخدمُ فلم يرَ شيئًا.
    rl = {"في قائمة المراقَبة": "'mihrab.appearance.windowBackdrop', // ",
          "بمراقِبٍ نصّيّ": "private readonly mihrabWindowBackdrop = new ChangeObserver('string');",
          "يُسأل عند تغيّره بافتراضه": "this.mihrabWindowBackdrop.handleChange(this.configurationService.getValue<string>('mihrab.appearance.windowBackdrop') ?? '"
                                     + setting["default"] + "')"}
    rl["على ويندوز وماك"] = "processChanged(!isLinux && this.mihrabWindowBackdrop.handleChange("
    missing = [k for k, s in rl.items() if s not in patcher]
    assert not missing, f"تغييرُ نوع النافذة لا يسأل إعادةَ التشغيل: ليس {'، ولا '.join(missing)}"
    # والإعدادُ يُوجَد بالبحث بلا تشكيل — هو طريقُ العودة من «صافية».
    kws = setting.get("keywords", [])
    assert {"شفافية", "transparent"} <= set(kws), f"الإعدادُ بلا كلماتٍ يُبحَث بها عنه (شفافية، transparent): {kws}"

    G = r"\.monaco-workbench\.floating-panels\.modern-ui-frosted-glass:is\([^)]*\)"
    rules = _css_rules_any_depth(block)
    # الكتلةُ محصورةٌ في قواعدها الأربع وخواصّها بأعيانها: حرّاسُ البنية (سياقُ التكديس، ترتيبُ الطبقات، البلاط) تقرأ الورقةَ بلا
    # الكتلة (‏_glass_body)، فما يُزاد فيها لا يراه غيرُ هذا الحارس (مراجعةُ الاختبارات: ‏z-index وصورةُ خلفيّةٍ نجتا).
    allowed = {"": {"--mihrab-window-shell", "--mihrab-glass-tint", "--modern-ui-glass-notifications-background", "background-color"},
               " > .monaco-grid-view": {"background-color"},
               " .context-view.monaco-menu-container": {"--modern-ui-glass-menu-background"},
               " .shadow-root-host": {"--modern-ui-glass-menu-background"},
               " .menubar-menu-items-holder": {"--modern-ui-glass-menu-background"},
               " .action-widget": {"--modern-ui-glass-menu-background"},
               " .quick-input-widget:not(.quick-input-widget-overlay)": {"--modern-ui-glass-quick-input-background"}}
    seen_tails = []
    for sel, decls in rules:
        props = {k for k, _ in _css_decls(decls)}
        for part in _split_selector_list(sel):
            part = " ".join(part.split())
            m = re.match(G, part)
            tail = part[m.end():] if m else None
            assert tail in allowed, f"قاعدةٌ في كتلة النافذة الشفّافة خارج ما يُقاس: «{part[-80:]}»"
            assert props <= allowed[tail], (
                f"خاصّيّةٌ في كتلة النافذة الشفّافة لا يراها حارسٌ غيرُ هذا: {sorted(props - allowed[tail])} على «{tail or 'القشرة'}»")
            seen_tails.append(tail)
    assert sorted(seen_tails) == sorted(allowed), f"قواعدُ كتلة النافذة الشفّافة: {seen_tails}"
    shell_rule = [d for sel, d in rules if re.fullmatch(G, sel.strip())]
    assert len(shell_rule) == 1, f"قاعدةُ القشرة في كتلة النافذة الشفّافة: {len(shell_rule)}"
    d = shell_rule[0]
    shell = re.search(r"--mihrab-window-shell\s*:\s*(\d+(?:\.\d+)?)%", d)
    assert shell, "لا --mihrab-window-shell بنسبةٍ حرفيّة"
    shell = float(shell.group(1)) / 100
    assert 0 < shell < 1, f"كثافةُ القشرة {shell:.0%} — لا تشفّ أو لا تُرى"
    assert re.search(r"background-color\s*:\s*color-mix\(in srgb, var\(--modern-ui-shell-background\) var\(--mihrab-window-shell\), transparent\)", d), (
        "القشرةُ لا تُرسَم بكثافة --mihrab-window-shell من لونها")
    assert any(re.fullmatch(G + r"\s*>\s*\.monaco-grid-view", sel.strip()) and re.search(r"background-color\s*:\s*transparent", dd)
               for sel, dd in rules), "الشبكةُ ترسم القشرةَ ثانيةً — طبقتان شفّافتان تكثفان"
    OP = r"calc\(var\(--modern-ui-glass-opacity, 80%\) - (\d+)%\)"
    tint = re.search(r"--mihrab-glass-tint\s*:\s*max\((\d+)%, calc\(var\(--mihrab-glass-tint-base\) \+ var\(--modern-ui-glass-opacity, 80%\) - 80%\)\)", d)
    assert tint, "كثافةُ البطاقات في النافذة الشفّافة ليست أرضيّةً فوق صيغة المُصمَتة"
    tint = float(tint.group(1)) / 100
    floors = {}
    for name, pat in (("القوائم", r"--modern-ui-glass-menu-background\s*:\s*color-mix\(in srgb, color-mix\(in srgb, var\(--vscode-focusBorder\) "
                                    r"var\(--mihrab-glass-menu-tint\), var\(--modern-ui-solid-menu-background\)\) max\((\d+)%, " + OP + r"\), transparent\)"),
                      ("لوحة الأوامر", r"--modern-ui-glass-quick-input-background\s*:\s*color-mix\(in srgb, var\(--modern-ui-solid-quick-input-background\) "
                                         r"max\((\d+)%, " + OP + r"\), transparent\)"),
                      ("الإشعارات", r"--modern-ui-glass-notifications-background\s*:\s*color-mix\(in srgb, var\(--vscode-notifications-background\) "
                                      r"max\((\d+)%, " + OP + r"\), transparent\)")):
        m = re.search(pat, block)
        assert m, f"كثافةُ {name} في النافذة الشفّافة ليست أرضيّةً فوق صيغة المُصمَتة"
        floors[name] = (float(m.group(1)) / 100, m.group(2))
    # الأرضيّةُ فوق الصيغة **نفسِها**: نقصانُ الإعداد كما في المُصمَتة، وإلّا تباعدتا.
    for name, var in (("القوائم", "--modern-ui-glass-menu-background"), ("لوحة الأوامر", "--modern-ui-glass-quick-input-background"),
                      ("الإشعارات", "--modern-ui-glass-notifications-background")):
        off = re.search(re.escape(var) + r"\s*:\s*color-mix\([^;]*?" + OP, solid)
        assert off and off.group(1) == floors[name][1], f"نقصانُ {name} في النافذة الشفّافة غيرُ نقصانها في المُصمَتة"
    assert floors["لوحة الأوامر"][0] == floors["الإشعارات"][0], "لوحةُ الأوامر والإشعاراتُ بأرضيّتين — حارسُهما يقيس واحدة"

    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    cols = {fn: colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8"))) for fn in M.GLASS_THEME_FILES}
    base = _glass_values()
    for desk, desk_name in (("#000000", "الأسود"), ("#FFFFFF", "الأبيض")):
        over = {fn: {k: _mix_hex(c[k], desk, shell) for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground") if k in c}
                for fn, c in cols.items()}
        for k10 in range(0, 11):
            k = k10 / 10
            v = {**base, "tint": tint, "teal": base["teal"] * k, "bottom": base["bottom"] * k,
                 "teal_inactive": base["teal_inactive"] * k, "bottom_inactive": base["bottom_inactive"] * k}
            with patched(_glass_values=lambda: v):
                for fn_, kw in ((_glass_contrast, {}), (_glass_tabs_readable, {}),
                                (_glass_menu_contrast, {"floor": floors["القوائم"][0]}),
                                (_glass_popup_contrast, {"floor": floors["لوحة الأوامر"][0]})):
                    try:
                        fn_(over=over, **kw)
                    except AssertionError as e:
                        raise AssertionError(f"نافذةٌ شفّافةٌ ‎{1 - shell:.0%}‎ فوق {desk_name}، توهّجٌ ‎{k:.0%}‎، بطاقاتٌ ‎{tint:.0%}‎، "
                                             f"قوائمُ ‎{floors['القوائم'][0]:.0%}‎، لوحةُ الأوامر ‎{floors['لوحة الأوامر'][0]:.0%}‎: {e}") from None


@check("[AC-01] لونُ التطبيق: نموذجُ الامتداد نموذجُ حرّاس الزجاج بقيمه، وألوانُه السبعة تجتازها بالنموذجين معًا",
       subject="extensions/mihrab-welcome/accent-color.js", reads=["patches/mihrab-glass.css", "extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/package.json", "build/patch_menu_tokens.py", "patches/manifest.py"])
def _accent_model():
    """لونُ التطبيق يكتب ‏focusBorder، ومنه يُشتقّ التوهّجُ وصبغةُ القوائم وحبّةُ التبويب — فكلُّ لونٍ يعرضه يجب أن يجتاز
    حرّاسَ الزجاج الثلاثة كما يجتازها الفيروزيّ. والامتدادُ يقرّب اللونَ المخصَّص بنموذجٍ منقولٍ عنها (‏MODEL في
    accent-color.js)؛ فهنا: ‏(١) قيمُ النموذج هي ما تقرؤه الحرّاسُ من السمتين والورقة، ‏(٢) الألوانُ السبعةُ تجتاز
    الحرّاسَ أنفسَهم (والتبويبات) بالسمة وفوقها ما يكتبه الامتدادُ فعلًا (‏customizationsFor) — ومعها عيّناتُ اللون المخصَّص
    بعد تقريبها، ‏(٣) أدنى تباينٍ في نموذج الامتداد (يُشغَّل بـnode) هو أدناه هنا بعينه
    — وإلّا قرّب الامتدادُ لونًا مخصَّصًا بنموذجٍ غيرِ ما يُرسَم. (كان النموذجُ قد بقي على صيغة القسم 1 فرسبت ستّةٌ
    من السبعة لمّا اتّسعت الحرّاسُ.)"""
    rel = os.path.join("extensions", "mihrab-welcome", "accent-color.js")
    src = _read(os.path.join(ROOT, rel))
    m = re.search(r"// MODEL-BEGIN\nconst MODEL = (\{.*?\});\n// MODEL-END", src, re.S)
    assert m, f"لا كتلةَ MODEL بين علامتيها في {rel}"
    model = json.loads(m.group(1))
    body = _glass_body()
    v = _glass_values()
    num = lambda var: float(re.search(re.escape(var) + r"\s*:\s*(\d+(?:\.\d+)?)%", body).group(1)) / 100
    off = lambda var: float(re.search(re.escape(var) + r"\s*:\s*color-mix\([^;]*?calc\(var\(--modern-ui-glass-opacity, 80%\) - (\d+)%\)",
                                      body).group(1)) / 100
    want = {"tint": v["tint"], "teal": v["teal"], "bottom": v["bottom"], "tealInactive": v["teal_inactive"],
            "bottomInactive": v["bottom_inactive"], "titlebarOff": v["titlebar_off"], "header": v["header"],
            "menuTint": num("--mihrab-glass-menu-tint"), "menuSelection": num("--mihrab-glass-menu-selection"),
            "menuOff": off("--modern-ui-glass-menu-background"), "quickInputOff": off("--modern-ui-glass-quick-input-background"),
            "notificationsOff": off("--modern-ui-glass-notifications-background")}
    got = model["glass"]
    assert set(got) == set(want) and all(abs(got[k] - want[k]) < 1e-9 for k in want), (
        f"نسبُ الزجاج في {rel} غيرُ نسب الورقة: " + str({k: (got.get(k), want[k]) for k in want if got.get(k) != want[k]}))
    kb_default = float(re.search(r'KB_OPACITY = "var\(--mihrab-menu-keybinding-opacity, ([\d.]+)\)"',
                                 _read(os.path.join(ROOT, "build", "patch_menu_tokens.py"))).group(1))
    theme_cls = _glass_theme_classes()
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    TEXT = ("foreground", "sideBar.foreground", "sideBarTitle.foreground", "panelTitle.activeForeground",
            "activityBar.foreground", "sideBarSectionHeader.foreground")
    files = {"dark": "mihrab-dark-color-theme.json", "light": "mihrab-light-color-theme.json"}
    assert set(files.values()) == set(M.GLASS_THEME_FILES), f"سمتا الزجاج تغيّرتا: {M.GLASS_THEME_FILES}"
    for name, fn in files.items():
        td = json.load(open(os.path.join(ext, fn), encoding="utf-8"))
        c = colors_of(td)
        kind = td.get("type", "dark")
        kb = re.search(r"\." + re.escape(theme_cls[fn]) + r"\s*\{[^}]*--mihrab-menu-keybinding-opacity\s*:\s*([\d.]+)\s*;", body)
        widget_bg, widget_fg = c.get("editorWidget.background"), c.get("editorWidget.foreground") or c["foreground"]
        want_t = {"sheen": v["sheen"][fn], "saturate": v["saturate"][fn], "keybindingOpacity": float(kb.group(1)) if kb else kb_default,
                  "colors": {
                      "editor": c["editor.background"], "sideBar": c["sideBar.background"], "panel": c["panel.background"],
                      "activityBar": c.get("modernActivityBar.background") or c["activityBar.background"],
                      "shell": c["modernUI.shellBackground"],
                      "inactiveShell": c.get("modernUI.inactiveShellBackground") or c["modernUI.shellBackground"],
                      "sectionHeader": c.get("sideBarSectionHeader.background"),
                      "text": [c[k] for k in TEXT if k in c], "activityInactive": c["activityBar.inactiveForeground"],
                      "titleActive": c["titleBar.activeForeground"], "titleInactive": c["titleBar.inactiveForeground"],
                      "menuBackground": c.get("menu.background") or c.get("dropdown.background"),
                      "menuForeground": c.get("menu.foreground") or c.get("dropdown.foreground") or _MENU_FG_DEFAULT.get(
                          "vs-dark" if kind == "dark" else "vs", None) or c.get("foreground"),
                      "menuEdge": c["menu.selectionBorder"],
                      "quickInputBackground": c.get("quickInput.background") or widget_bg,
                      "quickInputForeground": c.get("quickInput.foreground") or widget_fg,
                      "notificationsBackground": c.get("notifications.background") or widget_bg,
                      "notificationsForeground": c.get("notifications.foreground") or widget_fg}}
        assert model.get(name) == want_t, (
            f"نموذجُ «{name}» في {rel} غيرُ ما تقرؤه الحرّاسُ: " +
            str({k: (model.get(name, {}).get("colors", {}).get(k), x) for k, x in want_t["colors"].items()
                 if model.get(name, {}).get("colors", {}).get(k) != x} or
                {k: (model.get(name, {}).get(k), want_t[k]) for k in ("sheen", "saturate", "keybindingOpacity")}))
    # ما يكتبه الامتدادُ لكلّ لونٍ في كلّ سمة، وكلُّ تباينٍ يقيسه نموذجُه — من node: الألوانُ السبعةُ كما في ACCENTS،
    # و**عيّناتٌ من اللون المخصَّص بعد تقريبها** (‏resolveAccent): ‏violations حَكَمٌ على ‏fitAccent في الامتداد، فهنا
    # حَكَمٌ مستقلٌّ عنه — حرّاسُ Python — يقيس ما يُطبَّق لمن كتب لونًا فاقعًا (مراجعةُ الاختبارات).
    # و‏node شرطٌ لا يُتخطّى: البناءُ نفسُه يحتاجه، ووظيفتا CI اللتان تشغّلان L0 تشغّلان ‏node --test في الخطوة نفسِها
    # — فغيابُه عطبٌ في البيئة لا نسخةُ عملٍ نظيفة (خلافًا لـ‏.upstream الذي يُتخطّى بإعلان).
    samples = ["#FF0000", "#FFFF00", "#00FF00", "#0000FF", "#FFFFFF", "#000000", "#808080", "#CC1122"]
    script = ("const A=require(process.argv[1]);const S=JSON.parse(process.argv[2]);"
              "const items=A.ACCENTS.map(a=>({id:a.id,dark:a.dark,light:a.light}));"
              "for(const h of S){const r=A.resolveAccent(A.CUSTOM_ID,h);if(!r)throw new Error('لا يُقرَّب '+h);"
              "items.push({id:'custom'+h,dark:r.dark,light:r.light});}"
              "for(const it of items){const r={},w={},v={};for(const t of ['dark','light']){w[t]=A.customizationsFor(it[t],A.THEMES[t]);"
              "const c=A.glassChecks(it[t],A.THEMES[t]);for(const k in c.raw){r[k]=Math.min(r[k]??Infinity,c.raw[k]);"
              "(v[k]??=[]).push(...c.seen[k].map(x=>x.toFixed(9)));}}Object.assign(it,{raw:r,seen:v,write:w});}"
              "console.log(JSON.stringify(items));")
    try:
        out = subprocess.run(["node", "-e", script, os.path.join(ROOT, rel), json.dumps(samples)], capture_output=True, text=True,
                             encoding="utf-8", timeout=300)
    except FileNotFoundError:
        raise AssertionError("لا node — نموذجُ لون التطبيق في الامتداد لا يُطابَق بحرّاس الزجاج")
    assert out.returncode == 0, f"تعذّر تشغيلُ نموذج الامتداد: {out.stderr[-300:]}"
    js = {it["id"]: it for it in json.loads(out.stdout)}
    presets = [(i, it["dark"], it["light"]) for i, it in js.items()]
    assert presets[0][0] == "teal" and len(presets) == 7 + len(samples), (
        f"ألوانُ التطبيق في {rel}: {[p[0] for p in presets]}")
    # (٢) كلُّ لونٍ يجتاز الحرّاسَ بما يكتبه الامتدادُ فوق السمة — ويُسجَّل أدنى تباينٍ في كلٍّ من الثلاثة.
    orig = _contrast
    py = {}
    for pid, dark, light in presets:
        over = {files[t]: js[pid]["write"][t] for t in files}
        assert over[files["dark"]]["focusBorder"] == dark and over[files["light"]]["focusBorder"] == light, (
            f"«{pid}»: الامتدادُ لا يكتب لونَه نفسَه في ‏focusBorder")
        for group, fn_ in (("glass", _glass_contrast), ("menu", _glass_menu_contrast), ("popup", _glass_popup_contrast),
                           ("tabs", _glass_tabs_readable)):
            seen = []
            try:
                with patched(_contrast=lambda a, b: seen.append(orig(a, b)) or seen[-1]):
                    fn_(over=over)
            except AssertionError as e:
                raise AssertionError(f"لونُ التطبيق «{pid}» ({dark} · {light}) يرسب في حارس {group}: {str(e)[:300]}")
            assert seen, f"لونُ التطبيق «{pid}»: حارسُ {group} لم يقس تباينًا واحدًا — التبديلُ لم يبلغ قارئَه [TST-04]"
            py[(pid, group)] = (min(seen), {f"{x:.9f}" for x in seen})
    # (٣) نموذجُ الامتداد يقيس الحالاتِ نفسَها ويحسب الأدنى نفسَه — مجموعةُ التباينات كلُّها لا الأدنى وحدَه: نموذجٌ
    # أسقط التوهّجَ السفليَّ من القوائم بقي أدناه أدنى L0 في الألوان السبعة (مُصابٌ نجا) وهو يقبل لونًا مخصَّصًا يرسب.
    # (والتبويباتُ يقيسها ‏violations() في الامتداد بقيودها، لا هنا.)
    bad = []
    for (pid, group), (low, cases) in py.items():
        if group == "tabs":
            continue
        theirs = set(js[pid]["seen"][group])
        if abs(js[pid]["raw"][group] - low) > 1e-9 or theirs != cases:
            bad.append((pid, group, round(js[pid]["raw"][group], 3), round(low, 3),
                        f"في L0 وحده: {sorted(cases - theirs)[:2]}", f"في الامتداد وحده: {sorted(theirs - cases)[:2]}"))
    assert not bad, f"نموذجُ الامتداد يقيس غيرَ ما تقيسه الحرّاس (لون، حارس، أدنى الامتداد، أدنى L0، …): {bad[:3]}"


@check("[AC-03] إطارُ البطاقة يُميّزها ‎≥1.3:1‎ عن القشرة وعن نفسِها في السمتين عند كلّ كثافة — لا تذوب بلا توهّج",
       subject="patches/mihrab-glass.css", reads=["extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/package.json", "patches/manifest.py"])
def _glass_card_ring():
    """بلا توهّجٍ (‏glowStrength ‏0) أو بزجاجٍ أشفّ لا يُميّز البطاقةَ عن القشرة إلّا إطارُها: البطاقةُ عن قشرتها ‎1.02–1.07:1‎.
    يُقرأ الإطارُ من الورقة لكلّ سمة (لونُ سمةٍ بنسبة: التعريفُ العامّ، وما تتجاوزه قاعدةُ السمة — آخرُها يغلب كما في
    المتصفّح)، ويُركَّب فوق البطاقة بكثافتها الدنيا والافتراضيّة والعليا (‎15/45/65%‎) فوق القشرتين، ويُقاس ‎≥1.3:1‎ مع
    القشرة خارجه ومع البطاقة داخله."""
    body = _glass_body()
    cls = _glass_theme_classes()
    pat = r"--mihrab-glass-ring\s*:\s*color-mix\(in srgb, var\(--vscode-([\w-]+)\) (\d+(?:\.\d+)?)%, transparent\)"
    assert re.search(r"inset 0 0 0 1px var\(--mihrab-glass-ring\)", body), "الإطارُ معرَّفٌ ولا يُرسَم على طبقة البطاقة"
    ext = os.path.join(ROOT, "extensions", "mihrab-themes", "themes")
    v = _glass_values()
    for fn in M.GLASS_THEME_FILES:
        m = None
        for sel, decls in _css_rules_any_depth(body):
            positive = _strip_not(sel)
            if _has_class(positive, cls[fn]) and not re.search(r"[\s>+~]", re.sub(r"\([^()]*\)", "", positive).strip()):
                m = re.search(pat, decls) or m
        assert m, f"لا إطارَ للبطاقة في {fn} ({M.GLASS_CSS}): ‏--mihrab-glass-ring بلون سمةٍ بنسبة"
        c = colors_of(json.load(open(os.path.join(ext, fn), encoding="utf-8")))
        key = m.group(1).replace("-", ".", 1)
        shells = [c[k] for k in ("modernUI.shellBackground", "modernUI.inactiveShellBackground") if k in c]
        for shell in shells:
            for tint in (v["tint"] - 0.30, v["tint"], v["tint"] + 0.20):
                card = _mix_hex(c["sideBar.background"], shell, tint)
                ring = _mix_hex(c[key], card, float(m.group(2)) / 100)
                for other, where in ((shell, "القشرة"), (card, "البطاقة")):
                    r = _contrast(ring, other)
                    assert r >= 1.3, (f"[{fn}] إطارُ البطاقة ({c[key]} بـ{m.group(2)}%) عن {where} {other} بكثافة {tint:.2f}: "
                                      f"{r:.2f}:1 < 1.3 — تذوب البطاقةُ بلا توهّج")


@check("[AC-03/04] مظهرُ الزجاج: عند كلّ كثافةٍ وقوّة توهّج، التوهّجُ الذي يكتبه الامتدادُ يجتاز الحرّاسَ وأقوى منه يرسب",
       subject="extensions/mihrab-welcome/accent-color.js", reads=["patches/mihrab-glass.css", "extensions/mihrab-themes/themes/mihrab-dark-color-theme.json", "extensions/mihrab-themes/themes/mihrab-light-color-theme.json", "extensions/mihrab-themes/package.json", "build/patch_menu_tokens.py", "patches/manifest.py"])
def _accent_look():
    """كثافةُ الزجاج تنزل حتّى ‎15%‎ (‏modernUIFrostedGlassOpacity ‏50)، فيظهر التوهّجُ من خلف البطاقات. الامتدادُ يكتب لكلّ
    لونٍ وسمةٍ أقوى توهّجٍ لا يرسب ما دونه (نسبةٌ ‏‎0–100‎ — المنبعُ يرسم الشفافيّةَ بمنزلتين، فهي المستوياتُ المرسومة) في
    ‏mihrab.glassGlow (‏glowFor). هنا حَكَمٌ مستقلّ — حرّاسُ Python بقيم الورقة وقد طُبِّقت عليها الكثافةُ والتوهّجُ **بالشفافيّة
    المرسومة** — يقيس: ‏(١) ما يكتبه الامتدادُ يجتاز الحرّاسَ الثلاثة، وما دونه (الصفرُ ونصفُه)، ‏(٢) ونسبةٌ أقوى ترسب إن
    خُفِّف — أوّلُ رسوبٍ بالتعريف، فلا يُخفَّف بلا داع، ‏(٣) والبايتُ المكتوبُ يُرسَم بالنسبة نفسِها، ‏(٤) والفيروزيُّ
    بالمظهر الافتراضيّ لا يكتب شيئًا، ‏(٥) **واحتياطُ الورقة** لمن عطّل الامتداد يجتاز بالألوان السبعة عند كلّ كثافة."""
    rel = os.path.join("extensions", "mihrab-welcome", "accent-color.js")
    samples = ["#FF0000", "#FFFF00", "#FFFFFF", "#000000"]
    looks = [(50, 100), (65, 100), (64.6, 100), (100, 100), (50, 40), (80, 60)]
    script = ("const A=require(process.argv[1]);const S=JSON.parse(process.argv[2]),L=JSON.parse(process.argv[3]);"
              "const items=A.ACCENTS.map(a=>({id:a.id,dark:a.dark,light:a.light}));"
              "for(const h of S){const r=A.resolveAccent(A.CUSTOM_ID,h);items.push({id:'custom'+h,dark:r.dark,light:r.light});}"
              "const out=[];for(const it of items)for(const [op,g] of L){const look=A.lookOf(true,op,g);"
              "const w={};for(const t of ['dark','light'])w[t]={a:A.glowFor(it[t],A.THEMES[t],look),"
              "write:A.customizationsFor(it[t],A.THEMES[t])};"
              "out.push({id:it.id,dark:it.dark,light:it.light,op,g,w,blocks:A.desiredBlocks(it.id==='teal'?'teal':(A.ACCENTS.some(a=>a.id===it.id)?it.id:'custom'),"
              "it.id.startsWith('custom')?it.id.slice(6):'',look)});}"
              "console.log(JSON.stringify({out,teal:A.desiredBlocks('teal','',A.DEFAULT_LOOK),labels:{dark:A.THEMES.dark.label,light:A.THEMES.light.label}}));")
    try:
        res = subprocess.run(["node", "-e", script, os.path.join(ROOT, rel), json.dumps(samples), json.dumps(looks)],
                             capture_output=True, text=True, encoding="utf-8", timeout=300)
    except FileNotFoundError:
        raise AssertionError("لا node — مظهرُ الزجاج في الامتداد لا يُطابَق بحرّاس الزجاج")
    assert res.returncode == 0, f"تعذّر تشغيلُ نموذج الامتداد: {res.stderr[-300:]}"
    js = json.loads(res.stdout)
    assert js["teal"] == {}, f"الفيروزيُّ بالمظهر الافتراضيّ يكتب: {js['teal']}"
    files = {"dark": "mihrab-dark-color-theme.json", "light": "mihrab-light-color-theme.json"}
    base = _glass_values()

    def scaled(op, pct):
        k = pct / 100
        return {"tint": base["tint"] + (op - 80) / 100, "teal": base["teal"] * k, "bottom": base["bottom"] * k,
                "teal_inactive": base["teal_inactive"] * k, "bottom_inactive": base["bottom_inactive"] * k}

    def passes(over, op, alphas):
        v = {**base, "per": {files[t]: scaled(op, a) for t, a in alphas.items()}}
        try:
            with patched(_glass_values=lambda: v):
                for fn_ in (_glass_contrast, _glass_menu_contrast, _glass_popup_contrast):
                    fn_(over=over)
            return True
        except AssertionError:
            return False

    for it in js["out"]:
        want = it["g"]
        over = {fn: it["w"][t]["write"] for t, fn in files.items()}
        alphas = {t: it["w"][t]["a"] for t in files}
        tag0 = f"«{it['id']}» كثافة {it['op']} توهّج {it['g']}%"
        assert passes(over, it["op"], alphas), f"{tag0}: التوهّجُ الذي يكتبه الامتداد {alphas}% يرسب في حرّاس الزجاج"
        for lower in (0, 0.5):
            low = {t: int(a * lower) for t, a in alphas.items()}
            assert passes(over, it["op"], low), f"{tag0}: ما دون ما يكتبه الامتداد ({low}%) يرسب — ليس أوّلَ رسوب"
        for t, fn in files.items():
            a = alphas[t]
            tag = f"«{it['id']}» {t} كثافة {it['op']} توهّج {it['g']}%"
            assert isinstance(a, int) and 0 <= a <= want, f"{tag}: توهّجٌ {a} ليس نسبةً صحيحةً في ‎0–{want}‎"
            if a < want:
                assert not passes(over, it["op"], {**alphas, t: a + 1}), (
                    f"{tag}: خُفِّف التوهّجُ إلى {a}% و{a + 1}% يجتاز — تخفيفٌ بلا داع")
            byte = int(a * 2.55 + 0.5)
            assert round(byte / 255, 2) == a / 100, f"{tag}: البايتُ {byte} يُرسَم {byte / 255:.2f} لا {a / 100}"
            block = it["blocks"].get(f"[{js['labels'][t]}]", {})
            got = block.get("mihrab.glassGlow")
            exp = None if (a == 100 and it["op"] >= 80) else (it[t] + f"{byte:02X}")
            assert got == exp, f"{tag}: يكتب ‏mihrab.glassGlow = {got}، والمنتظَر {exp}"
    # (٥) احتياطُ الورقة (لا امتداد: لا لونَ مساهَم، والتوهّجُ ‏focusBorder مخفَّفًا بالكثافة) — للألوان السبعة، عند كلّ كثافةٍ
    # صحيحةٍ تحت الافتراض وكسريّة. معادلتُه بنصّها يحرسها فحصُ الورقة؛ وهنا أنّها تحت ما يُقرأ.
    presets = [it for it in js["out"] if not it["id"].startswith("custom") and it["op"] == 50 and it["g"] == 100]
    assert len(presets) == 7, [it["id"] for it in presets]
    for op in [x for x in range(50, 80)] + [64.6]:
        k = 100 - max(0, 80 - op) * 2
        for it in presets:
            over = {fn: it["w"][t]["write"] for t, fn in files.items()}
            assert passes(over, op, {t: k for t in files}), (
                f"احتياطُ الورقة بلا امتداد: «{it['id']}» عند كثافة {op} وتوهّجٍ {k}% يرسب — اخفض معامل --mihrab-glow-color")


@check("mihrab-glass.css: لا سياقَ تكديسٍ على اللوحات ولا فيها — ما يطفو منها لا يُحبَس خلف المحرّر",
       subject="patches/mihrab-glass.css")
def _glass_no_stacking_context():
    """سياقُ تكديسٍ على اللوحة **أو على أيّ سليلٍ لها** يحبس ما يطفو منه (قائمةُ الإكمال في صندوق الالتزام،
    والقوائمُ المنسدلة) فيظهر **خلف** المحرّر — حدث فعلًا مع `isolation: isolate`. فلا خاصّيّةَ تُنشئ سياقًا
    في أيّ قاعدةٍ تمسّ لوحةً أو ما فيها (مراجعةُ الاختبارات: كان يفحص ذيلَ `.part` وحده فمرّ `z-index` على الأبناء
    و`isolation` على المحتوى و`scale` على اللوحة). المستثنى: الطبقاتُ الزخرفيّة (‏`::before` بلا أبناء)،
    والرأسُ اللاصق (‏`.monaco-tree-sticky-container`: يموّه ما يمرّ تحته، ولا يطفو منه شيء)، و‏`opacity: 1` (لا تُنشئ
    سياقًا)، والتعتيمُ داخل حاوية شريط النافذة غير النشطة والمؤشّرُ على زرٍّ (القسم ٧أ): المنبعُ يجعل الحاويةَ نفسَها سياقًا
    بتعتيمها، فينزل السياقُ مستوًى واحدًا تلك اللحظة، ولا قائمةَ مفتوحةً في نافذةٍ غير نشطة."""
    body = _glass_body()
    STACKING = {"isolation", "z-index", "transform", "translate", "rotate", "scale", "filter", "backdrop-filter",
                "opacity", "will-change", "contain", "mix-blend-mode", "perspective", "clip-path", "mask",
                "mask-image", "container-type", "content-visibility"}
    for sel, decls in _css_rules_any_depth(body):
        for part in _split_selector_list(sel):
            if ".part" not in part or "::" in part:
                continue
            for prop, value in _css_decls(decls):
                if prop == "backdrop-filter" and part.rstrip().endswith(".monaco-tree-sticky-container"):
                    continue
                if prop == "opacity" and value.strip() == "1":
                    continue
                if prop == "opacity" and " ".join(part.split()).startswith(_INACTIVE_BUTTON_HOVER_TC + " >"):
                    continue
                stacking = prop in STACKING or (prop == "position" and value in ("fixed", "sticky"))
                assert not stacking, (
                    f"«{prop}: {value}» في {M.GLASS_CSS} على لوحةٍ أو سليلٍ لها («{part[-60:]}») — "
                    "يُنشئ سياقَ تكديسٍ يحبس ما يطفو منه خلف المحرّر")


@check("mihrab-glass.css: طبقةُ الزجاج تحت المحتوى بترتيب الرسم — تموِّه بلا سياق تكديس",
       subject="patches/mihrab-glass.css")
def _glass_layer_paint_order():
    """بلا سياق تكديسٍ على اللوحة، طبقةٌ بـ`z-index` سالبٍ تسقط إلى سياق الشبكة فلا يموّه Chromium ما خلفها
    (قِيس: الزخرفةُ حادّةٌ خلف اللوحة). فالطبقةُ ‏`z-index: auto` وأبناءُ اللوحة المباشرون مموضَعون نسبيًّا."""
    body = _glass_body()
    for sel, decls in _css_rules_any_depth(body):
        if ".part" in sel and "::before" in sel:
            for prop, value in _css_decls(decls):
                # سالبٌ لا يموِّه بلا سياق تكديس، وموجبٌ يرسم الزجاجَ **فوق** النصّ (مراجعةُ الاختبارات S3).
                assert not (prop == "z-index" and value.strip() != "auto"), (
                    f"طبقةُ زجاجٍ بـz-index {value} («{sel[-50:]}») — تُرسَم تحت المحتوى بترتيب الرسم وحدَه")
    # المُموضَعون: عنوانُ البطاقة وأبناءُ المحتوى — **لا المحتوى نفسُه**: شريطُ التقدّم ابنُه المطلق وكتلةُ
    # احتوائه البطاقةُ في المنبع (‏part.css)، وتموضعُ المحتوى كان ينزل به داخل القائمة (مراجعةُ الشيفرة).
    parts = r"\.part:is\(\.sidebar, \.auxiliarybar, \.panel, \.activitybar\)"
    positioned = [sel for sel, decls in _css_rules_any_depth(body)
                  if ("position", "relative") in _css_decls(decls)]
    flat = " | ".join(" ".join(p.split()) for sel in positioned for p in _split_selector_list(sel))
    assert re.search(parts + r" > :not\(\.content\)", flat) and re.search(
        parts + r" > \.content > :not\(\.monaco-progress-container\)", flat), (
        "عنوانُ البطاقة وأبناءُ المحتوى غيرُ مموضَعين — تُرسَم طبقةُ الزجاج فوق المحتوى")
    for sel in positioned:
        for p in _split_selector_list(sel):
            assert not re.search(parts + r" > (\*|\.content)\s*$", " ".join(p.split())), (
                f"المحتوى نفسُه مموضَعٌ («{p[-60:]}») — ينزل شريطُ التقدّم داخل القائمة")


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
                f"{fn}: {bar} = {c.get(bar)} ≠ {shell} = {c.get(shell)} — عدِّلهما معًا في gen_themes.py")
        # ونصُّ الشريط ‎≥4.5:1‎ فوقه نشطًا وغيرَ نشط: تعميقُ الشريط إلى لون القشرة أنزل نصَّ النافذة غيرِ النشطة
        # في الفاتحة إلى ‎3.05:1‎ (مراجعةُ الشيفرة) — والقرارُ ألّا يُستثنى غيرُ النشط.
        for fg, bg in (("titleBar.activeForeground", "titleBar.activeBackground"),
                       ("titleBar.inactiveForeground", "titleBar.inactiveBackground")):
            r = _contrast(c[fg], c[bg])
            assert r >= AA_MIN, f"{fn}: {fg} = {c[fg]} فوق {c[bg]} تباينه {r:.2f}:1 < {AA_MIN}:1"


def _patch_workbench_tree(tmp, text):
    """يشغّل مرقِّعَ الاتّجاه (كودَ الإنتاج) على نسخةٍ من workbench.ts ويُرجع (رمز الخروج، النصّ)."""
    path = os.path.join(tmp, "workbench.ts")
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_workbench_rtl.py"), path],
                       capture_output=True)
    return r.returncode, _read(path)


@check("ورقة الزجاج: محقونةٌ في مسار البناء كلِّه وبعد ورقة الهويّة — لا ملفًّا يتيمًا",
       subject="build/patch_workbench_rtl.py", reads=["tests/apply/snapshot/src/vs/workbench/browser/workbench.ts", "patches/apply.py", "tests/bundle/check_injected.py"])
def _glass_css_wired():
    """الترتيبُ جزءٌ من العقد: الزجاجُ **أخيرًا** لأنّه يُصفِّر متغيّراتِ ألوان اللوحات، فقاعدةٌ بعده قد
    تعيد اللونَ المُصمَت. ويُقاس **سلوكًا** لا بحثًا عن اسم (مراجعةُ الاختبارات: حذفُ الورقة من الحقن، وقلبُ
    الترتيب، وتعطيلُ إكمالِ شجرةٍ قديمة — كلُّها كانت تمرّ لأنّ الاسمَ باقٍ في تعريف الثابت):
    يُشغَّل المرقِّعُ على workbench.ts نظيفةً، ومرقَّعةً قبل ورقة الهويّة، وقبل الزجاج، ثمّ مرّةً ثانية.
    """
    import tempfile
    base = os.path.basename(M.GLASS_CSS)
    order = ["media/" + os.path.basename(x) for x in (M.CSS_PATCH, M.IDENTITY_CSS, M.GLASS_CSS)]
    snap = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "workbench", "browser", "workbench.ts")
    pristine = _read(snap)

    def assert_order(text, label):
        pos = [text.find(n) for n in order]
        assert all(p >= 0 for p in pos) and pos == sorted(pos), (
            f"{label}: الأوراقُ الثلاث ليست مستوردةً كلُّها بترتيب rtl ← identity ← glass: {dict(zip(order, pos))}")
        assert all(text.count(n) == 1 for n in order), f"{label}: ورقةٌ مستوردةٌ أكثرَ من مرّة"

    with tempfile.TemporaryDirectory() as tmp:
        rc, fresh = _patch_workbench_tree(tmp, pristine)
        assert rc == 0, "مرقِّعُ الاتّجاه فشل على workbench.ts نظيفة"
        assert_order(fresh, "شجرةٌ نظيفة")
        rc, again = _patch_workbench_tree(tmp, fresh)
        assert rc == 0 and again == fresh, "مرقِّعُ الاتّجاه ليس idempotent"
        glass_line = next(l for l in fresh.splitlines() if order[2] in l)
        ident_line = next(l for l in fresh.splitlines() if order[1] in l)
        for label, old in (("مرقَّعةٌ قبل الزجاج", fresh.replace("\n" + glass_line, "", 1)),
                           ("مرقَّعةٌ قبل ورقة الهويّة", fresh.replace("\n" + glass_line, "", 1).replace("\n" + ident_line, "", 1))):
            assert order[2] not in old
            rc, done = _patch_workbench_tree(tmp, old)
            assert rc == 0, f"{label}: فشل الإكمال"
            assert_order(done, label)
    # والنسخُ: المنفِّذُ يدور على الأوراق الثلاث بثوابت المانيفست في خطوة shell_assets (بايتاتُها يقيسها
    # ‏`_apply_shell_assets`)، والبناءُ والتشغيلُ الحيّ يطبّقانها منه. فيُقاس أنّ الحلقةَ تذكر ثابتَ الزجاج.
    loops = re.findall(r"for rel in \(([^)]*)\):", _read(os.path.join(ROOT, "patches", "apply.py")))
    assert loops and all("m.GLASS_CSS" in l for l in loops), (
        f"patches/apply.py: حلقةُ نسخ الأوراق لا تنسخ ورقةَ الزجاج ({base}): {loops}")
    assert "--mihrab-glass-tint" in _read(os.path.join(ROOT, "tests/bundle/check_injected.py")), (
        "مِجَسُّ ورقة الزجاج سقط من توكيدات L2 — لا دليلَ على وصولها إلى الحزمة")


@check("إبراز يونيكود [AR-04]: إطفاء nonBasicASCII للنصوص العربيّة — مقصورًا على اللغة لا عالميًّا",
       subject="extensions/mihrab-shell/package.json", reads=["extensions/mihrab-welcome/unicode-guard.js"])
def _unicode_highlight_scoped():
    """‏`editor.unicodeHighlight.nonBasicASCII` افتراضُه `inUntrustedWorkspace`: في مساحةِ عملٍ
    غير موثوقة — وهي حالُ أيّ مشروعٍ مُنزَّل — يُبرِز **كلَّ** محرفٍ خارج ‎U+0020–U+007E‎، فيغرق
    ملفُّ README عربيٌّ كلُّه في مستطيلاتٍ صفراء.

    **ولماذا مقصورًا على نطاقات اللغة:** خيارات المحرّر `LANGUAGE_OVERRIDABLE`
    (‏editorConfigurationSchema.ts:19)، فالإطفاءُ ينحصر في اللغات التي غير-ASCII هو متنُها.
    إسقاطه عالميًّا يُطفئ حمايةً حقيقيّة في كلّ لغةٍ أخرى — ولذا يمنعه هذا الفحص صراحةً.

    ولا إعفاءَ بالاسم (`allowedCharacters`) في أيّ نطاق: `shouldHighlightNonBasicASCII` يفحص
    `allowedCodePoints` **أوّلًا ويعود None** (unicodeTextModelHighlighter.ts:190) — أي قبل
    الملتبِس والخفيّ معًا — فكلُّ محرفٍ يُعفى يفقد حمايتَه كاملةً في نطاقه. كان الإعفاءُ قائمًا
    لِلُغةٍ واحدةٍ معرّفاتُها عربيّة، وأُزيل معها؛ والنثرُ العربيّ لا يُبرَز بالملتبِس أصلًا.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    assert os.path.isfile(shell), "لا mihrab-shell/package.json — لا شيءَ يُقاس [AR-04]"
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    KEY = "editor.unicodeHighlight.nonBasicASCII"
    # ‏`markdown`/`plaintext`: توثيقُ محرابٍ ونصوصُه عربيّة. و`git-commit`/`git-rebase`: رسالةُ
    # الالتزام تُحرَّر **داخل** المحرّر، ورسائلُ هذا المشروع نفسِه عربيّةٌ مخلوطةٌ بلاتينيّ ملتصق
    # (`macOS`، أسماءُ ملفّات). واللغتان مشحونتان في `git-base`.
    SCOPES = ("markdown", "plaintext", "git-commit", "git-rebase")
    scoped_all = {sc: defaults.get(f"[{sc}]", {}) for sc in SCOPES}
    for sc, sv in scoped_all.items():
        assert sv.get(KEY) is False, (
            f"لا إطفاء `{KEY}: false` داخل `[{sc}]` في mihrab-shell — فتحُ مجلّدٍ "
            f"غير موثوق يُبرِز كلَّ حرفٍ عربيٍّ كتحذير يونيكود [AR-04]")
    assert KEY not in defaults, (
        f"‏`{KEY}` مضبوط **عالميًّا** — هذا يُطفئ حماية التماثل البصريّ في كلّ لغة. "
        f"احصره في نطاقات اللغة [AR-04]")
    # مجموعةٌ **مغلقة**: نطاقٌ لغويٌّ جديدٌ يحمل مفاتيحَ إبراز يونيكود يجب أن يُخفق حتّى
    # يُقرَّر عمدًا. بلا هذا كان يمرّ `"[yaml]": {nonBasicASCII: false}` أخضرَ — أي توسّعٌ
    # صامتٌ في إسقاط الحماية بلا قرارٍ ولا حيثيّة. (رصدَته مراجعةٌ هندسيّة بطفرةٍ مرّت.)
    PREFIX = "editor.unicodeHighlight."
    stray = sorted(k for k, v in defaults.items()
                   if k.startswith("[") and k not in {f"[{sc}]" for sc in SCOPES}
                   and isinstance(v, dict) and any(x.startswith(PREFIX) for x in v))
    assert not stray, (
        "نطاقاتٌ لغويّةٌ تضبط إبرازَ يونيكود خارج المجموعة المقرَّرة — كلُّ نطاقٍ إسقاطُ "
        "حمايةٍ يحتاج حيثيّة: " + " ".join(stray) + " [AR-04]")
    # حارسُ التعافي (`unicode-guard.js`) يفحص النطاقاتِ بالاسم كي يكشف ما يُظلِّلها. نطاقٌ
    # يُضاف هنا ولا يُضاف هناك يبقى بلا تشخيصٍ ولا إصلاح: يرى المستخدمُ الإطاراتِ ويقول له
    # الأمرُ «لم أجد شيئًا». فالقائمتان مصدرٌ واحدٌ يُفحَص تطابقُه.
    guard_js = os.path.join(ROOT, "extensions", "mihrab-welcome", "unicode-guard.js")
    assert os.path.isfile(guard_js), "لا unicode-guard.js — حارسُ التعافي غائب [AR-04]"
    m = re.search(r"const LANGS = \[([^\]]*)\]", _read(guard_js))
    assert m, "لا `LANGS` في unicode-guard.js — انجرف شكلُها فعمِيَ فحصُ التطابق [AR-04]"
    guard_langs = set(re.findall(r'"([^"]+)"', m.group(1)))
    assert guard_langs == set(SCOPES), (
        "نطاقاتُ القشرة ≠ نطاقاتُ حارس التعافي — نطاقٌ بلا تشخيص: "
        f"{sorted(set(SCOPES) ^ guard_langs)} [AR-04]")

    # الحمايةُ التي نُبقيها عمدًا: لا نُطفئ الملتبِس ولا الخفيّ، ولا نُعفي محرفًا بالاسم —
    # لا عالميًّا ولا في نطاق.
    for keep in ("editor.unicodeHighlight.ambiguousCharacters",
                 "editor.unicodeHighlight.invisibleCharacters",
                 "editor.unicodeHighlight.allowedCharacters"):
        assert keep not in defaults, (
            f"‏`{keep}` مضبوطٌ عالميًّا — يُسقِط حماية التماثل البصريّ/المحارف الخفيّة [AR-04]")
        for sc, sv in scoped_all.items():
            assert keep not in sv, (
                f"‏`{keep}` مضبوطٌ في `[{sc}]` — يُسقِط حماية التماثل البصريّ/المحارف "
                f"الخفيّة في نطاقه [AR-04]")


@check("وصلُ الخطّ بملفٍّ مجاور بعد البناء: ورقةٌ بلا قاعدة Kawkab تُفشِله لا تُتخطّى [AR-02]",
       subject="build/patch_workbench_font.py")
def _workbench_font_missing_rule_fatal():
    """‏patch_workbench_font.py يعمل على ناتج البناء: ورقةٌ محزومةٌ بلا قاعدة @font-face تعني أنّ خطوةَ
    shell_assets في المنفِّذ لم تحقنها. كان هذا «سقوطًا رشيقًا» يمرّ بخروجٍ صفر، فيُشحَن محرّرٌ بلا خطٍّ عربيّ
    أحاديّ العرض صامتًا (تنكسر المسطراتُ والتحديدُ الكتليّ). يُشغَّل المرقِّعُ على شجرةٍ مؤقّتةٍ بالحالتين."""
    import tempfile
    script = os.path.join(BUILD, "patch_workbench_font.py")
    sheet = os.path.join("out", "vs", "workbench", "workbench.desktop.main.css")
    with tempfile.TemporaryDirectory() as tmp:
        css = os.path.join(tmp, sheet)
        os.makedirs(os.path.dirname(css))
        with open(css, "w", encoding="utf-8") as f:
            f.write(".monaco-workbench{color:red}\n")
        r = subprocess.run([sys.executable, "-B", script, tmp], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        assert r.returncode != 0 and "Kawkab Mono" in r.stderr and "shell_assets" in r.stderr, (
            f"ورقةٌ بلا قاعدة الخطّ لم توقف patch_workbench_font.py برسالةٍ تسمّي shell_assets "
            f"(rc={r.returncode}): {(r.stdout + r.stderr)[-300:]}")
        with open(css, encoding="utf-8") as f:
            assert f.read() == ".monaco-workbench{color:red}\n", "الورقةُ تغيّرت مع أنّ المرقِّع فشل"
        # ولا ورقةَ أصلًا: الرسالةُ الأخرى، لا خروجٌ صفر.
        os.remove(css)
        r = subprocess.run([sys.executable, "-B", script, tmp], capture_output=True, text=True,
                           encoding="utf-8", errors="replace", timeout=60)
        assert r.returncode != 0 and "لا ورقةَ أنماطٍ محزومة" in r.stderr, (
            f"شجرةٌ بلا ورقةٍ محزومة لم توقف المرقِّع برسالتها (rc={r.returncode}): {r.stderr[-300:]}")


@check("الخطّ العربيّ المحزوم [AR-02]: config ↔ حقن data:URI ↔ لا url() كاسر للبناء",
       subject="extensions/mihrab-shell/package.json", reads=["patches/mihrab-rtl.css", "patches/apply.py", "build/build.sh", "extensions/mihrab-welcome/print-command.js", "extensions/mihrab-welcome/bundled-font.js", ".gitignore"])
def _arabic_font():
    # قيم متوقَّعة (بيانات فحص تطابق مصدر الإعداد؛ استثناء literal مقبول للاختبارات).
    BUNDLED_FONT_FAMILY = "Kawkab Mono"  # الخطّ المحزوم (OFL)، أوّل المكدّس
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return  # لا قشرة في هذا الفرع — تخطٍّ
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    ff = defaults.get("editor.fontFamily")
    assert ff, "لا editor.fontFamily افتراضيّ في mihrab-shell [AR-02]"
    # الخطّ المحزوم أوّل المكدّس (وإلّا لا يُفضَّل عند توفّره)، والمكدّس ينتهي بـmonospace،
    # وفيه احتياطيّ عربيّ لأنظمةٍ بلا الخطّ المحزوم (وإلّا عربيّة رديئة في السقوط الرشيق).
    first = ff.split(",")[0].strip().strip("'\"")
    assert first == BUNDLED_FONT_FAMILY, \
        f"«{BUNDLED_FONT_FAMILY}» ليس أوّل مكدّس editor.fontFamily (لن يُفضَّل عند توفّره): «{first}» [AR-02]"
    assert ff.rstrip().endswith("monospace"), "مكدّس editor.fontFamily لا ينتهي بـmonospace [AR-02]"
    assert ("Segoe UI" in ff) or ("Noto Sans Arabic" in ff), \
        "مكدّس editor.fontFamily بلا احتياطيّ عربيّ (Segoe UI/Noto Sans Arabic) — عربيّة رديئة بلا الخطّ المحزوم [AR-02]"
    assert defaults.get("terminal.integrated.fontFamily") == ff, \
        "terminal.integrated.fontFamily لا يطابق editor.fontFamily (اتّساق أسطح الخطّ) [AR-02]"

    # **حارس الانحدار الحرِج:** الورقة الساكنة يجب ألّا تحوي url() نسبيًّا لـ.woff2 — esbuild
    # (optimize.ts) يحلّ url() في الـCSS المحزوم زمن البناء، و.woff2 بلا loader ⇒ يفشل البناء
    # («No loader…») وغيابُ الملفّ يفشله («Could not resolve»). الحقن الآمن data: URI فقط.
    css_body = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    assert "woff2" not in css_body, \
        f"مرجع woff2 عاد إلى {M.CSS_PATCH} الساكنة — url() نسبيّ يكسر بناء esbuild؛ استعمل حقن data:URI [AR-02]"

    # وصل البناء: المنفِّذُ (‏patches/apply.py، خطوةُ shell_assets) يحقن @font-face بمصدر data: URI (base64)
    # من ARABIC_FONT أو MIHRAB_ARABIC_FONT — لا loader ولا رُقعة نواة (يتركه esbuild حرفيًّا). بايتاتُه يقيسها
    # ‏`_apply_shell_assets`، وتصديرُ build.sh للخطّ البديل `_build_sh_prepares_executor`؛ وهنا أنّ الصيغةَ data:.
    build_sh = _read(os.path.join(ROOT, "build", "build.sh"))
    apply_py = _read(os.path.join(ROOT, "patches", "apply.py"))
    for needle in ("@font-face", BUNDLED_FONT_FAMILY, "data:font/woff2", "base64"):
        assert needle in apply_py, \
            f"المنفِّذ لا يحقن @font-face بـdata:URI base64 (ينقص «{needle}») — قد يعود url() الكاسر [AR-02]"

    # [PR-01↔AR-02] التصديرُ للطباعة يُضمِّن الخطّ المحزوم data:URI من media/ ليطبع به عينه
    # لا بخطٍّ نظاميّ: build.sh ينسخه إلى welcome/media، وprint-command.js يقرؤه ويبنيه.
    welcome = os.path.join(ROOT, "extensions", "mihrab-welcome")
    assert os.path.isdir(welcome), "‏extensions/mihrab-welcome مفقود — لا يُقاس نسخُ خطّ الطباعة [PR-01↔AR-02]"
    # نفحص أمر cp **الفعليّ** لا مجرّد ظهور «media/kawkab-mono.woff2» نصًّا (يظهر في سطر
    # log أيضًا) كي لا يمرّ الحارس أخضر لو حُذف النسخ وبقي التسجيل — نجاح كاذب (أسوة بحرّاس
    # أصول الهوية التي تجرّد غير-الكود وتفحص سطر cp حقيقيًّا).
    bsh_code = [ln for ln in build_sh.splitlines() if not ln.lstrip().startswith("#")]
    assert 'WELCOME_MEDIA="$STAGE_EXT/mihrab-welcome/media"' in "\n".join(bsh_code), \
        "build.sh لا يعرّف WELCOME_MEDIA لمجلّد media لوحة الترحيب [PR-01↔AR-02]"
    assert any("cp -f" in ln and "WELCOME_MEDIA/kawkab-mono.woff2" in ln for ln in bsh_code), \
        "build.sh لا ينسخ الخطّ فعلًا إلى media/ لوحة الترحيب (سطر cp لا سطر log) [PR-01↔AR-02]"
    # السلسلةُ من حلقتين: أمرُ الطباعة يفوّض، والوحدةُ المشتركةُ تبني الـURI.
    # ويُفحَص **الطرفان** لا أحدُهما: فحصُ الأمر وحدَه يمرّ أخضرَ لو صار التفويضُ إلى
    # دالّةٍ لا تبني شيئًا، وفحصُ الوحدة وحدَها يمرّ أخضرَ لو كفّ الأمرُ عن ندائها.
    print_js = _read(os.path.join(welcome, "print-command.js"))
    font_js = _read(os.path.join(welcome, "bundled-font.js"))
    assert "loadFontDataUri" in print_js, \
        "print-command.js لا ينادي مُحمِّلَ الخطّ المشترك [PR-01↔AR-02]"
    assert "data:font/woff2" in font_js and "base64" in font_js, \
        "bundled-font.js لا يبني data:URI للخطّ المحزوم [PR-01↔AR-02]"
    # وبصمةُ الصيغة: `readFileSync` ينجح على ملفٍّ مقتطعٍ وعلى كعبٍ فارغ، و«الحمولةُ
    # موجودة» تأكيدٌ ينجح عليهما معًا — فالحارسُ يشترط أن يبقى فحصُ البصمة قائمًا.
    assert "wOF2" in font_js, \
        "bundled-font.js لا يفحص بصمةَ WOFF2 — «قُرئ الملفّ» ليس «الملفُّ خطّ» [AR-02]"
    # و[PR-01] يشترط أن يبقى للتصدير مسارُ فشلٍ صريح: ملفٌّ يُطبَع بخطٍّ ساقطٍ عند غير
    # مُصدِّره أسوأُ من فشلٍ يُصلَح، لأنّ الانحرافَ الصامتَ يُوقَّع عليه. والمُحمِّلُ لا
    # مستهلكَ له غيرُ التصدير (كانت له سياسةٌ «اختياريّة» للوحةٍ أُزيلت في 2026-11-22)،
    # فيُشترَط أن يرمي في الحالتين — الغيابِ والبصمةِ المغايرة — وألّا يُرجِع `null` قطّ.
    _font_code = "\n".join(ln for ln in font_js.splitlines()
                           if not ln.lstrip().startswith(("*", "//", "/*")))
    for _why in ("COPY.missing", "COPY.corrupt"):
        assert f"throw new Error({_why}" in _font_code, \
            f"bundled-font.js لا يرمي على {_why} — تصديرُ الطباعة يسقط رشيقًا فيكذب [PR-01]"
    assert "return null" not in _font_code, \
        "bundled-font.js عاد يُرجِع null — سقوطٌ رشيقٌ لا مستهلكَ يقبله، والتصديرُ يكذب [PR-01]"
    # الخطّ ثنائيّ يُحقَن وقت البناء (كـbin/) ويُقرأ من extensionPath/media؛ يجب تجاهله في git
    # كي لا يُودَع لو أسقطه مطوّر في media/ (المتعقَّب لوسائط الجولة) للتجربة المحلّيّة.
    gitignore = _read(os.path.join(ROOT, ".gitignore"))
    assert "extensions/mihrab-welcome/media/kawkab-mono.woff2" in gitignore, \
        ".gitignore لا يتجاهل خطّ media المحقون (extensions/mihrab-welcome/media/kawkab-mono.woff2) — خطر إيداعه [AR-01↔AR-02]"


@check("صندوق رسالة الالتزام [SC-01]: المفتاحان اللذان تقبلهما قائمةُ السماح مضبوطان",
       subject="extensions/mihrab-shell/package.json")
def _scm_input_defaults():
    """
    ‏[SC-01] صندوقُ الرسالة في جزء المصادر **لا يقرأ خدمةَ الإعدادات**: `isSimpleWidget: true`
    (‏`scmInput.ts:613`) ⇒ `editorConfiguration.ts:73-88` تبني الخياراتِ من كائنٍ مُمرَّرٍ بلا
    حقن `IConfigurationService`. فما يبلغ الصندوقَ هو ما يقرؤه `SCMInputWidget` بيده في
    **قائمةِ سماحٍ مغلقة** (‏`scmInput.ts:310`). ومن مفاتيحنا الخمسة لا يبلغه إلّا اثنان،
    وبطريقٍ غير مباشر: `scm.inputFontFamily: "editor"` (يُحيل إلى `editor.fontFamily`،
    ‏`scmInput.ts:315-317`) و`scm.inputFontSize`.

    وهذا الحارسُ يمنع **انحدارًا صامتًا** بعينه: إسقاطُ أحد المفتاحين لا يكسر شيئًا ولا
    يُظهِر خطأً — يعود الصندوقُ إلى خطّ القشرة وحجمِ ‎13‎، فيكتب المستخدمُ أطولَ نصٍّ عربيٍّ
    في يومه بوجهٍ لم يُقَس وحجمٍ دون المقيس، ولا حارسَ في الطبقتين الأخريَين يبلغه
    (‏`.view-line` وحدَها ما تفحصه الحرّاسُ الحيّة، والصندوقُ ليس منها).

    ويُقاس التساوي مع `editor.fontSize` لا رقمٌ مكتوبٌ بيده: القياسُ في VA-04 خاصّيّةُ
    **وجهٍ** لا خاصّيّةُ سطح، فانجرافُ أحد الرقمين وحده يكسر الحجّةَ التي بُني عليها.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    fam = defaults.get("scm.inputFontFamily")
    assert isinstance(fam, str) and fam.strip().lower() == "editor", (
        "‏`scm.inputFontFamily` ليس `editor` في mihrab-shell — صندوقُ رسالة الالتزام "
        "يعود إلى خطّ القشرة (افتراضُ المنبع `default`) بدل الوجه المحزوم [SC-01]")
    size = defaults.get("scm.inputFontSize")
    editor_size = defaults.get("editor.fontSize")
    assert size == editor_size, (
        f"‏`scm.inputFontSize`={size} لا يساوي `editor.fontSize`={editor_size} — "
        f"القياسُ في VA-04 خاصّيّةُ وجهٍ لا خاصّيّةُ سطح، فلا يجوز أن ينجرف أحدُهما [SC-01]")


@check("وحدةُ التصحيح [DG-01]: المفاتيحُ الثلاثةُ مضبوطةٌ ومشدودةٌ إلى قياس المحرّر",
       subject="extensions/mihrab-shell/package.json")
def _debug_console_defaults():
    """
    ‏[DG-01] وحدةُ التصحيح **نسخةٌ ثانيةٌ من عطب SC-01**: ‏`repl.ts:750` ينشئ حقلَ الإدخال
    بـ`getSimpleCodeEditorWidgetOptions()` و`simpleEditorOptions.ts:61` يمرّر
    ‏`isSimpleWidget: true`. والفرقُ أنّها **لا تقرأ `editor.*` إطلاقًا** بل ثلاثةَ مفاتيحَ
    خاصّةٍ بها — وهي **مفتوحةٌ لنا كلُّها**، فالبندُ يُغلَق من الطبقة الأولى بلا رقعةٍ ولا
    قاعدة. المقيسُ حيًّا قبلَها: ‏14px · ‏1.429em · ‏Consolas.

    والحارسُ يمنع **انحدارًا صامتًا**: إسقاطُ مفتاحٍ منها لا يرمي خطأً ولا يكسر بناءً —
    تعود وحدةُ التصحيح إلى خطٍّ لاتينيٍّ وارتفاعِ سطرٍ يقصّ التشكيل، في السطح الذي يقرأ
    فيه المستخدمُ **نتيجةَ برنامجه ورسالةَ خطئه**. ولا حارسَ حيٌّ يبلغه في المسار العاديّ
    (‏`debug_panes.live.mjs` يحتاج جلسةَ تنقيحٍ يبنيها بنفسه).

    والأرقامُ **مشدودةٌ إلى قياسِ المحرّر لا مكتوبةٌ بيد**: الحجمُ يساوي `editor.fontSize`
    (‏VA-04)، وارتفاعُ السطر يُقرأ بالبكسل هنا لا بالمضاعِف (‏`debug.console.lineHeight`
    بكسلات، و‎0‎ تعني «احسبه بمعامِل ‎1.4‎») فيجب أن يبلغ حاصلَ الحجم × مضاعِف **النثر** —
    كتلةِ `[plaintext]` لا جذرِ الكود [TY-02]: الوحدةُ تعرض مخرَجًا ورسائلَ قد تُشكَّل —
    وإلّا انجرف أحدُهما وحدَه وسقطت الحجّةُ التي بُني عليها الآخر.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    fam = defaults.get("debug.console.fontFamily")
    editor_fam = defaults.get("editor.fontFamily")
    assert fam == editor_fam, (
        "‏`debug.console.fontFamily` لا يطابق `editor.fontFamily` — وحدةُ التصحيح تعود "
        "إلى خطٍّ لاتينيٍّ (المقيسُ حيًّا: Consolas) في السطح الذي يقرأ فيه المستخدمُ "
        "مخرَجَ برنامجه [DG-01]")
    size = defaults.get("debug.console.fontSize")
    editor_size = defaults.get("editor.fontSize")
    assert size == editor_size, (
        f"‏`debug.console.fontSize`={size} لا يساوي `editor.fontSize`={editor_size} — "
        f"قياسُ VA-04 خاصّيّةُ وجهٍ لا خاصّيّةُ سطح [DG-01]")
    lh_px = defaults.get("debug.console.lineHeight")
    # يتبع **النثرَ** لا جذرَ الكود [TY-02]: الوحدةُ تعرض مخرَجًا ورسائلَ قد تُشكَّل كالطرفيّة.
    lh_em = (defaults.get("[plaintext]") or {}).get("editor.lineHeight")
    assert isinstance(lh_px, (int, float)) and lh_px > 0, (
        "‏`debug.console.lineHeight` غائبٌ أو صفر — والصفرُ يعني في المنبع «احسبه بمعامِل "
        "‎1.4‎»، وهو دون أرضيّة الحبر المقيسة ‎2.683em‎ فيُقصّ التشكيل [DG-01 · TY-02]")
    assert isinstance(lh_em, (int, float)), (
        "لا `editor.lineHeight` في كتلة `[plaintext]` — ووحدةُ التصحيح تُشتقّ منها، فلا يُتخطّى "
        "التطابقُ صامتًا [DG-01 · TY-02]")
    if isinstance(size, (int, float)):
        want = _upstream_round(size * lh_em)
        assert abs(lh_px - want) <= 1, (
            f"‏`debug.console.lineHeight`={lh_px}px لا يطابق قياسَ النثر "
            f"({size} × {lh_em} ≈ {want}px) — الرقمُ يُشتقّ ولا يُكتَب بيد [DG-01 · TY-02]")


@check("حدودُ الكلمة [IN-01]: الفواصلُ بادئتُها المنبعُ حرفًا، وزيادتُها ترقيمٌ لا فاصلُ عدد",
       subject="extensions/mihrab-shell/package.json", reads=["tests/apply/snapshot/src/vs/editor/common/core/wordHelper.ts"])
def _word_separators_prefix():
    """
    ‏[IN-01] ‏`editor.wordSeparators` سُلَّميّةٌ من نوع `string`: تجاوزُها **يستبدل**
    الافتراضَ ولا يُضيف إليه (‏`editorOptions.ts:6763` يسجّلها `EditorStringOption`
    بافتراضٍ هو `USUAL_WORD_SEPARATORS`، و`WordCharacterClassifier` يتلو السلسلةَ
    المُمرَّرةَ وحدَها حرفًا حرفًا). فنحن مضطرّون إلى **نسخ ثابتٍ منبعيٍّ** إلى ملفّنا كي
    نزيد عليه اثنَي عشرَ محرفَ ترقيمٍ عربيّ.

    وهذا يفتح بابَ انحدارٍ صامتٍ من جهتين، والحارسُ يسدّهما:

      (أ) **نقصٌ في البادئة.** لو كُتبت الزيادةُ وحدَها («،؛؟») سقط الواحدُ والثلاثون
          محرفًا اللاتينيّة، فصارت `()` و`[]` و`.` جزءًا من الكلمة والتقط النقرُ المزدوجُ
          على `اطبع(نص)` السطرَ كلَّه. عطبٌ فادحٌ لا يرمي خطأً ولا يكسر بناءً.
      (ب) **انجرافُ المنبع.** لو زاد المنبعُ محرفًا إلى `USUAL_WORD_SEPARATORS` بقيت
          نسختُنا ناقصةً بلا إشعار. ولذلك تُقرأ البادئةُ **من ملفّ المنبع نفسِه** — أو من
          لقطة L1 المُلتزَمة (‏`REFERENCE_FILES`) لأنّ `.upstream/` مُتجاهَلٌ في git وبلا
          الارتداد يكون لُبُّ الفحص معطَّلًا في CI صامتًا. الصنفُ نفسُه الذي يحرسه AR-04.

    والشرطُ الثالثُ ليس شكليًّا: **«٫» U+066B و«٬» U+066C ممنوعتان**. هما فاصلا *عدد*
    عربيَّان لا علامتا ترقيم، وإضافتُهما تشقّ ‎٣٫١٤‎ إلى ‎٣‎ — أي تُدخِل انحدارًا في
    أرقام المستخدم ثمنًا لمكسبٍ لا وجودَ له، إذ لا تردان في النثر أصلًا. قِيست الزيادةُ
    محرفًا محرفًا قبل الشحن، وهذان وحدَهما سقطا في القياس.
    """
    shell = os.path.join(ROOT, "extensions", "mihrab-shell", "package.json")
    if not os.path.isfile(shell):
        return
    defaults = json.load(open(shell, encoding="utf-8")).get("contributes", {}).get("configurationDefaults", {})
    ours = defaults.get("editor.wordSeparators")
    assert isinstance(ours, str) and ours, (
        "‏`editor.wordSeparators` غائبٌ من mihrab-shell — يعود حدُّ الكلمة إلى المِسطرة "
        "اللاتينيّة، فيلتقط النقرُ المزدوجُ الفاصلةَ العربيّةَ مع الكلمة [IN-01]")

    REL = os.path.join("src", "vs", "editor", "common", "core", "wordHelper.ts")
    src_path = os.path.join(ROOT, ".upstream", "vscode", REL)
    if not os.path.isfile(src_path):
        src_path = os.path.join(ROOT, "tests", "apply", "snapshot", REL)
    assert os.path.isfile(src_path), (
        "لا `wordHelper.ts` — لا في المنبع المثبَّت ولا في لقطة L1. شغّل "
        "`python tests/apply/refresh_snapshot.py` والتزِم اللقطة [IN-01]")
    m = re.search(r"USUAL_WORD_SEPARATORS\s*=\s*'((?:\\.|[^'\\])*)'",
                  open(src_path, encoding="utf-8").read())
    assert m, "تعذّر إيجاد `USUAL_WORD_SEPARATORS` في المنبع — تغيّر شكلُه؟ [IN-01]"
    upstream = m.group(1).replace("\\\\", "\\").replace("\\'", "'")
    # تحقّقٌ من أنّنا أمسكنا الثابتَ الصحيح لا سلسلةً أخرى بالاسم نفسِه.
    assert "(" in upstream and "." in upstream and len(upstream) >= 20, (
        f"الثابتُ المُلتقَط لا يشبه قائمةَ فواصل ({upstream!r}) — مرساةٌ أمسكت غيرَه [IN-01]")

    assert ours.startswith(upstream), (
        f"‏`editor.wordSeparators` لا يبدأ بالافتراض المنبعيِّ حرفًا. المنبع: {upstream!r}\n"
        f"وقيمتُنا: {ours!r}\n"
        "والقيمةُ **تستبدل** ولا تضيف — فالنقصُ هنا يجعل الأقواسَ والنقطةَ جزءًا من "
        "الكلمة، وهو عطبٌ لا يرمي خطأً [IN-01]")

    extra = ours[len(upstream):]
    assert extra, (
        "‏`editor.wordSeparators` يساوي الافتراضَ المنبعيَّ بلا زيادة — نسخٌ بلا سبب. "
        "إمّا أن يُزاد الترقيمُ العربيُّ وإمّا أن يُحذَف المفتاحُ كلُّه [IN-01]")
    for ch in ("٫", "٬"):
        assert ch not in extra, (
            f"‏{ch!r} فاصلُ **عدد** عربيٌّ لا علامةُ ترقيم — إضافتُه تشقّ ‎٣٫١٤‎ إلى ‎٣‎ "
            f"بلا مكسبٍ في النثر [IN-01]")
    for ch in "،؛؟":
        assert ch in extra, (
            f"‏{ch!r} غائبٌ عن الزيادة — وهو أكثرُ الترقيم العربيّ ورودًا، والعطبُ الذي "
            f"فُتح البندُ لأجله [IN-01]")
