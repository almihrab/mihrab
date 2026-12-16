# -*- coding: utf-8 -*-
"""L0-6: طبقةُ CSS — ورقتا محراب (‏mihrab-rtl.css وmihrab-identity.css) وحقنُ الأوراق الثلاث في مسار البناء:
قصرُ القواعد على RTL وأصنافِ الهويّة، ولونُ التطبيق ومظهرُ الزجاج في امتداد الترحيب، ومقروئيّةُ التبويبات في سمتَي الزجاج؛
ومعها ما جاورها في القسم: لقطةُ L1، ومحرّرُ الدمج، وإبرازُ يونيكود، والخطُّ العربيّ المحزوم ووصلُه، وصندوقُ
رسالة الالتزام، ووحدةُ التصحيح، وحدودُ الكلمة.

منقولٌ من lint_patchers.py كما هو [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
وحرّاسُ ورقة الزجاج نفسِها (بوّابتُها وحدودُها وقشرتُها ومضيفو القوائم وتباينُها والنافذةُ الشفّافة وحلقةُ البطاقة
وسياقُ التكديس وترتيبُ الرسم) انتقلت إلى patches/mihrab_glass_css.py؛ ولونُ التطبيق
ومظهرُ الزجاج هنا يعيدان تشغيلَها، ويبدّلان `_contrast` و`_glass_values` بـ`patched(...)` لا بـ`globals()`:
يبدّلهما في كلِّ وحدةٍ تحمل نسختَهما، فحارسُ الزجاج في وحدته يرى المبدَّلَ أيضًا.
"""
import json
import os
import re
import subprocess
import sys

from lint_checks._contrast import AA_MIN, AA_NON_TEXT, _contrast, _mix_hex, colors_of
from lint_checks._css import _css_rules_in_context, _glass_body, _glass_theme_classes, _strip_css_comments
from lint_checks._glass import _MENU_FG_DEFAULT, _glass_values
from lint_checks._metrics import _upstream_round
from lint_checks.core import BUILD, M, ROOT, _read, check, patched
# ‏حرّاسُ لون التطبيق ومظهرِ الزجاج يعيدون تشغيلَ حرّاس الورقة على ما يكتبه الامتداد.
from lint_checks.patches.mihrab_glass_css import _glass_contrast, _glass_menu_contrast, _glass_popup_contrast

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
