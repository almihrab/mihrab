# -*- coding: utf-8 -*-
"""فحصُ ورقة الهويّة `patches/mihrab-identity.css` [VA-05]: أصنافُنا وحدَها (ومنبعيّةٌ معلَنةٌ مثبَّتةٌ بعقد L1)،
وبلا خاصّيّةٍ اتّجاهيّة ولا تداخلٍ ولا قاعدةِ @ غيرِ شرطيّة. وجدولُ أصناف الهويّة `IDENTITY_CLASSES` في المساعد
`_css.py`، يقرؤه هذا الحارسُ وحارسُ ورقة الاتّجاه (‏patches/mihrab_rtl_css.py) وحارسُ الحقن (‏build/patch_workbench_rtl.py).

وقوسُ محراب مكانَ رمز VS Code في الورقة نفسِها [BR-07]: في خطّ الأيقونات وتبويب المحرّر (القسم 35، الحرفُ مُفرَغ
والقوسُ بمسار الأصل وحجمِ الحرف ولونِ موضعه، وكلُّ معرّفٍ يرسم حرفَ VS Code له قاعدة)، وفي خانة مؤشّر «يعمل…» (القسم
34). مسارُ القوس من `assets/branding/sessions/mihrab-sessions-icon.svg`.
وحافّةُ مربّعَي البحث في سمتَي محراب (القسم 36) [THM-01k]، ومقبضُ عرض مربّع المحرّر بلا خطٍّ ساكنًا [THM-01l].

وصفُّ ترويسة الترحيب يتّسع للشعار فلا يُقصّ أعلاه حين تقصر النافذة [T462] (القسم 17ب).

منقولٌ من css_layer.py كما هو، وفحصا القوس من نقطة الدخول [TST-04]؛ يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module patches.mihrab_identity_css` (ثوانٍ)،
و`--where patches/mihrab-identity.css` يسرده.
"""
import os

from lint_checks._css import (IDENTITY_CLASSES, _css_decls, _css_rules_in_context, _glass_theme_classes,
                              _split_selector_list, _strip_css_comments)
from lint_checks._framework import M, ROOT, _read, check


@check("mihrab-identity.css [VA-05]: هويّةٌ خالصةٌ — أصنافُنا وحدَها وبلا خاصّيّةٍ اتّجاهيّة",
       subject="patches/mihrab-identity.css", reads=["patches/manifest.py"])
def _identity_css_lint():
    """يحرس **الحدَّين** اللذين يجعلان فصلَ الورقتين صادقًا لا محاسبيًّا.

    الفصلُ بلا حارسٍ يصير بابًا خلفيًّا: قاعدةُ اتّجاهٍ تُكتَب هنا فتنجو من قصر `[dir="rtl"]`
    المفروضِ على الورقة الأخرى — أي أنّ التنظيمَ نفسَه يصير ثغرة. فالشرطان:

      ‏(١) **كلُّ محدّدٍ يستهدف صنفًا نملكه أو منبعيًّا معلَنًا (‏`IDENTITY_UPSTREAM_TARGETS`).** وهذا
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
    # (محدِّدًا وخاصّيّاتٍ). ولا يُقبل من قواعد @ إلّا الشرطيّة (‏@media و‏@supports و‏@container)؛ أمّا ‏@font-face و‏@keyframes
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
    at_rules = sorted(set(re.findall(r"@[\w-]+", body)) - {"@media", "@supports", "@container"})
    assert not at_rules, (
        f"قاعدةُ @ غيرُ شرطيّةٍ في {M.IDENTITY_CSS}: {', '.join(at_rules)} — الورقةُ لا تحمل إلّا قواعدَ "
        "على أصنافٍ معلَنة، مغلَّفةً بـ@media/@supports/@container عند الحاجة [VA-05]")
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
        # ‏`border:` (الأضلاعُ الأربعة) لا اتّجاهَ فيها، وفي آخرها «order:» حرفًا.
        flat = "".join(d.split()).lower().replace("border:", "")
        for prop in BANNED:
            assert prop not in flat, (
                f"خاصّيّةٌ اتّجاهيّةٌ «{prop.rstrip(':')}» في {M.IDENTITY_CSS} — "
                f"ورقةُ الهويّة لا تحمل اتّجاهًا؛ مكانُها {M.CSS_PATCH} [VA-05]")


# ── قوسُ محراب مكانَ رمز VS Code في خطّ الأيقونات وفي مؤشّر «يعمل…» [BR-07] (من نقطة الدخول)
def _css_rules(css, nested=False):
    """[(المحدِّد، {خاصّيّة: قيمة})] للقواعد **العليا** في نصّ CSS (القيمُ مطبَّعةُ الفراغ). نصٌّ لا ملفّ.
    قاعدةٌ داخل ‏@media/‏@supports مشروطةٌ فلا تُعَدّ عليا (مراجعةُ الاختبارات)؛ ‏nested=True يُعيدها كلَّها."""
    import re
    out = []
    for sel, decls, ats in _css_rules_in_context(_strip_css_comments(css)):
        if ats and not nested:
            continue
        props = {}
        for decl in re.split(r";(?=(?:[^\"]*\"[^\"]*\")*[^\"]*$)", decls):
            if ":" in decl:
                k, v = decl.split(":", 1)
                props[k.strip()] = " ".join(v.split())
        out.append((" ".join(sel.split()), props))
    return out


_CHAT_ARCH_SLOT = ".chat-working-logo.chat-working-logo-no-icon"


def _arch_mask_errors(props, arch_subpaths, where="قاعدة القوس"):
    """أخطاءُ قناعَي القوس (‏mask و-webkit-mask) في خاصّيّات قاعدةٍ واحدة: رابطُ data: SVG مسارُه = ‏arch_subpaths."""
    import re
    import urllib.parse
    errs = []
    for prop in ("mask", "-webkit-mask"):
        m = re.search(r'url\("data:image/svg\+xml,([^"]+)"\)', props.get(prop, ""))
        d = re.search(r"\bd='([^']+)'", urllib.parse.unquote(m.group(1))) if m else None
        if not d:
            errs.append(f"لا قناعَ ‏{prop} بمسار SVG في {where} — انسخ مسارَ #mihrab-arch من الأصل")
        elif " ".join(d.group(1).split()) != " ".join(arch_subpaths):
            errs.append(f"مسارُ القوس في ‏{prop} ({where}) ≠ القوسِ المملوء في "
                        "assets/branding/sessions/mihrab-sessions-icon.svg كاملًا بعموده — حدِّث القاعدةَ من الأصل")
    return errs


_CODICON_ARCH_CLASSES = ("codicon-vscode", "codicon-vscode-insiders", "codicon-vscode-outline",
                         "codicon-vscode-insiders-outline")


def _codicon_alias_errors(lib_ts, named_ts=""):
    """كلُّ معرّفٍ يُسجَّل في codiconsLibrary.ts على حرفٍ من حروف VS Code (حروفُ أصناف _CODICON_ARCH_CLASSES) صنفُه
    بين أصنافنا: اسمٌ جديدٌ للحرف نفسه يُظهر علامةَ VS Code تحت صنفٍ لا قاعدةَ له."""
    import re
    regs = re.findall(r"register\('([\w-]+)',\s*(0x[0-9a-fA-F]+)\)", lib_ts)
    ours = {cp.lower() for i, cp in regs if f"codicon-{i}" in _CODICON_ARCH_CLASSES}
    errs = []
    if len(ours) != len(_CODICON_ARCH_CLASSES):
        errs.append(f"ليس لكلّ صنفٍ في _CODICON_ARCH_CLASSES سطرُ تسجيلٍ في codiconsLibrary.ts ({len(ours)} حروف) — "
                    "راجِع المعرّفات")
    # والحرفُ الصريحُ في codicons.ts أيضًا (‏register('export', 0xebac)): فيه يضيف المنبعُ الرموزَ المنفردة.
    all_regs = regs + re.findall(r"register\('([\w-]+)',\s*(0x[0-9a-fA-F]+)\)", named_ts)
    drawers = {i: cp for i, cp in all_regs if cp.lower() in ours}
    # والاسمُ المشتقّ بالاسم (‏codicons.ts: ‏register('dialog-error', 'error')) يرسم حرفَ الرمز الذي يسمّيه، ولو عبر
    # سلسلة (‏b ← a ← vscode): يُتتبَّع حتى الثبات.
    named = re.findall(r"register\('([\w-]+)',\s*'([\w-]+)'\)", lib_ts + "\n" + named_ts)
    grew = True
    while grew:
        grew = False
        for i, target in named:
            if target in drawers and i not in drawers:
                drawers[i] = f"اسمٌ لرمز «{target}»"
                grew = True
    for i, how in drawers.items():
        if f"codicon-{i}" not in _CODICON_ARCH_CLASSES:
            errs.append(f"المعرّفُ «{i}» يرسم حرفَ VS Code ({how}) ولا قاعدةَ له في القسم 35 — أضِف codicon-{i} إلى "
                        "_CODICON_ARCH_CLASSES وإلى القاعدتين")
    return errs


def _codicon_arch_errors(css, arch_subpaths):
    """أخطاءُ قوس محراب مكانَ رمز VS Code في خطّ الأيقونات (القسم 35). لكلّ صنفٍ قاعدتان في المستوى الأعلى:
    ‏`.codicon.<الصنف>::before` كتلةٌ بحجم الحرف في وسط صندوقه، و`.predefined-file-icon.<الصنف>::before` (التبويب)
    قناعٌ ‎13px‎ لا يمسّ صندوقَ التسمية. كلتاهما تُفرغ الحرفَ، بلون الموضع، وتصمد في الألوان القسريّة، ولا حركة."""
    errs = []
    rules = _css_rules(css)

    def rule_for(want):
        hits = [p for sel, p in rules if want in [s.strip() for s in _split_selector_list(sel)]]
        return hits[-1] if hits else None
    for cls in _CODICON_ARCH_CLASSES:
        for kind, want, where in (("codicon", f".codicon.{cls}::before", "في الأيقونات"),
                                  ("file", f".predefined-file-icon.{cls}::before", "في تبويب المحرّر ومنتقياته")):
            p = rule_for(want)
            if p is None:
                errs.append(f"لا قاعدةَ في المستوى الأعلى (لا داخل @media) على «{want}» — يبقى رمزُ VS Code {where}")
                continue
            if p.get("content") != '""':
                errs.append(f"المحتوى في «{want}» {p.get('content')!r} لا \"\" — حرفُ VS Code يبقى تحت القناع")
            if kind == "codicon":
                if (p.get("display"), p.get("width"), p.get("height"), p.get("margin")) != ("block", "1em", "1em", "0 auto"):
                    errs.append(f"مقاسُ «{want}» ليس كتلةً بحجم الحرف في وسط صندوقه (‏display: block؛ width/height: 1em؛ "
                                "margin: 0 auto) — القوسُ لا يحلّ محلَّ الرمز")
            else:
                if any(k in p for k in ("display", "width", "height", "padding", "margin")):
                    errs.append(f"«{want}» يمسّ مقاسَ صندوق التسمية — ‎16px‎ وحشوتُه من المنبع، والقناعُ وحده يُحجَّم")
                for prop in ("mask", "-webkit-mask"):
                    if "center / 13px no-repeat" not in p.get(prop, ""):
                        errs.append(f"قناعُ ‏{prop} في «{want}» ليس ‎13px‎ في الوسط — يمتدّ القوسُ على صندوق التسمية كلِّه")
            if p.get("background-color") != "currentColor":
                errs.append(f"لونُ «{want}» {p.get('background-color')!r} لا currentColor — القوسُ لا يتبع لونَ موضعه "
                            "(العنصرُ المحدَّد، والسمة)")
            if p.get("forced-color-adjust") != "preserve-parent-color":
                errs.append(f"‏forced-color-adjust في «{want}» {p.get('forced-color-adjust')!r} لا preserve-parent-color — "
                            "‏none تُعيد لونَ المؤلِّف في ألوان ويندوز القسريّة، وبلا قيمةٍ تصير الخلفيّةُ بلون اللوحة فيختفي القوس")
            errs += _arch_mask_errors(p, arch_subpaths, f"«{want}»")
    for sel, props in _css_rules(css, nested=True):
        if "codicon-vscode" in sel and any(k in props for k in ("animation", "animation-name", "transition")):
            errs.append(f"حركةٌ في «{sel}» — رمزُ القوس ساكنٌ كالحرف الذي يحلّ محلَّه")
    return errs


@check("رمزُ VS Code في خطّ الأيقونات قوسُ محراب: الحرفُ مُفرَغ، والقوسُ بمسار الأصل وحجمِ الحرف ولونِ موضعه [BR-07]",
       subject="patches/mihrab-identity.css", reads=["patches/manifest.py", "assets/branding/sessions/mihrab-sessions-icon.svg", "tests/apply/snapshot/src/vs/base/common/codicons.ts", "tests/apply/snapshot/src/vs/base/common/codiconsLibrary.ts"])
def _codicon_arch_css():
    css = _read(os.path.join(ROOT, M.IDENTITY_CSS))
    snap = os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "base", "common")
    lib = _read(os.path.join(snap, "codiconsLibrary.ts"))
    named = _read(os.path.join(snap, "codicons.ts"))
    arch = _mihrab_arch_subpaths()
    errs = _codicon_arch_errors(css, arch) + _codicon_alias_errors(lib, named)
    assert not errs, " · ".join(errs) + f" ({M.IDENTITY_CSS}، القسم 35)"
    # اختبارٌ ذاتيّ **في نصّ القسم 35 وحده**: تحويرٌ في قسمٍ سابقٍ لا يُحسب.
    i = css.index("/* ── 35.")
    head, sec = css[:i], css[i:]
    wrapped = sec.replace(".codicon.codicon-vscode::before,\n", "@media (max-width: 1px) {\n.codicon.codicon-vscode::before,\n", 1)
    wrapped = wrapped.replace("\n}\n\n.predefined-file-icon.codicon-vscode::before", "\n}\n}\n\n.predefined-file-icon.codicon-vscode::before", 1)
    pulse = "\n@media (min-width: 1px) {\n.codicon.codicon-vscode::before {\n\tanimation: mihrab-pulse 1.6s infinite;\n}\n}\n"
    for label, bad, frag in (
            ("Insiders ساقط", sec.replace(",\n.codicon.codicon-vscode-insiders::before", "", 1), "codicon-vscode-insiders"),
            ("الحرفُ باقٍ", sec.replace(".codicon.codicon-vscode-insiders-outline::before {\n\tcontent: \"\";",
                                       ".codicon.codicon-vscode-insiders-outline::before {", 1), "المحتوى"),
            ("مقاسٌ ثابت", sec.replace("\twidth: 1em;", "\twidth: 16px;", 1), "مقاسُ"),
            ("بلا توسيط", sec.replace("\tmargin: 0 auto;\n", "", 1), "مقاسُ"),
            ("لونٌ ثابت", sec.replace("background-color: currentColor;", "background-color: #1E8A79;", 1), "لونُ"),
            ("ألوانٌ قسريّةٌ بـnone", sec.replace("forced-color-adjust: preserve-parent-color;", "forced-color-adjust: none;", 1),
             "preserve-parent-color"),
            ("مسارٌ آخر", sec.replace("A40 40 0 0 1 48 30", "A40 40 0 0 1 48 31"), "مسارُ القوس"),
            ("تبويبٌ ساقط", sec.replace(",\n.predefined-file-icon.codicon-vscode-insiders::before", "", 1), "تبويب المحرّر"),
            ("تبويبٌ بمقاس", sec.replace(".predefined-file-icon.codicon-vscode-insiders-outline::before {\n\tcontent: \"\";",
                                        ".predefined-file-icon.codicon-vscode-insiders-outline::before {\n\tcontent: \"\";"
                                        "\n\twidth: 1em;", 1), "يمسّ مقاسَ"),
            ("تبويبٌ بقناعٍ ممتدّ", sec.replace("center / 13px no-repeat", "center / contain no-repeat", 1), "يمتدّ القوسُ"),
            ("القاعدةُ مشروطة", wrapped, "لا قاعدةَ في المستوى الأعلى"),
            ("نبضٌ تحت ‏@media", sec + pulse, "حركةٌ")):
        assert bad != sec, f"مرساةُ الاختبار الذاتيّ «{label}» تغيّرت في القسم 35 من {M.IDENTITY_CSS} — حدِّثها"
        e = _codicon_arch_errors(head + bad, arch)
        assert any(frag in x for x in e), f"_codicon_arch_errors لا يعضّ على «{label}» ({e[:2]})"
    alias = lib + "\n\tvscodeStable: register('vscode-stable', 0xec29),\n"
    assert any("vscode-stable" in x for x in _codicon_alias_errors(alias, named)), (
        "_codicon_alias_errors لا يعضّ على «اسمٌ آخر للحرف» (تسجيلٌ ثالثٌ لحرف VS Code)")
    by_name = named + "\n\tchatVscode: register('chat-vscode', 'vscode'),\n"
    assert any("chat-vscode" in x for x in _codicon_alias_errors(lib, by_name)), (
        "_codicon_alias_errors لا يعضّ على «اسمٌ مشتقٌّ بالاسم» (‏register('chat-vscode', 'vscode') في codicons.ts)")
    raw_cp = named + "\n\tvscodeMark: register('vscode-mark', 0xec29),\n"
    assert any("vscode-mark" in x for x in _codicon_alias_errors(lib, raw_cp)), (
        "_codicon_alias_errors لا يعضّ على «حرفٌ صريحٌ في codicons.ts» (‏register('vscode-mark', 0xec29))")
    # الفرعُ قبل أصله في الملفّ: مرورٌ واحدٌ لا يكفي.
    chain = named + "\n\tchatVscodeB: register('chat-vscode-b', 'chat-vscode'),\n\tchatVscode: register('chat-vscode', 'vscode'),\n"
    assert any("chat-vscode-b" in x for x in _codicon_alias_errors(lib, chain)), (
        "_codicon_alias_errors لا يعضّ على «سلسلةُ أسماء» (‏register('chat-vscode-b', 'chat-vscode'))")
    assert not _codicon_alias_errors(lib, named), "_codicon_alias_errors يحمّر على المنبع النظيف"


def _chat_arch_errors(css, arch_subpaths):
    """أخطاءُ قوس محراب في خانة مؤشّر «يعمل…» في ورقة الهويّة: الخانةُ ظاهرةٌ بلا مرشِّح، ووجهُ VS Code داخلها
    مخفيٌّ صراحةً، والقوسُ قناعٌ بلون descriptionForeground مسارُه = ‏arch_subpaths (من الأصل)، ولا حركةَ فيه."""
    rules = dict(_css_rules(css))
    errs = []
    slot = rules.get(_CHAT_ARCH_SLOT, {})
    if slot.get("visibility") != "visible":
        errs.append("الخانةُ لا تُظهَر (visibility: visible) — يبقى المنبعُ يخفيها فلا قوس")
    if slot.get("filter") != "none":
        errs.append("مرشِّحُ المنبع الرماديّ (filter: grayscale) باقٍ على الخانة — اكتب filter: none")
    face = rules.get(_CHAT_ARCH_SLOT + " > .chat-working-logo-face", {})
    if face.get("display") != "none":
        errs.append("وجهُ VS Code داخل الخانة لا يُخفى صراحةً (display: none) — إظهارُ الخانة يُظهر علامةَ VS Code")
    mark = rules.get(_CHAT_ARCH_SLOT + "::before", {})
    if mark.get("background-color") != "var(--vscode-descriptionForeground)":
        errs.append(f"لونُ القوس {mark.get('background-color')!r} لا var(--vscode-descriptionForeground) — لونٌ ثانويٌّ "
                    "يتبع السمة ويصمد في التباين العالي")
    errs += _arch_mask_errors(mark, arch_subpaths)
    forced = [dict(_css_decls(d)) for sel, d, ats in _css_rules_in_context(_strip_css_comments(css))
              if " ".join(sel.split()) == _CHAT_ARCH_SLOT + "::before" and "@media (forced-colors: active)" in ats]
    if not any(f.get("forced-color-adjust") == "none" and f.get("background-color", "").lower() == "canvastext"
               for f in forced):
        errs.append("لا قاعدةَ ‏@media (forced-colors: active) للقوس (‏forced-color-adjust: none؛ background-color: "
                    "CanvasText) — في ألوان ويندوز القسريّة يصير القوسُ بلون الخلفيّة فيختفي")
    # الحركةُ في أيّ عمق (‏@media أيضًا)، على القواعد التي تمسّ الخانةَ وحدها: ‏@keyframes بريئةٌ في قسمٍ آخر لا تُحمِّر.
    for sel, props in _css_rules(css, nested=True):
        if "chat-working-logo" in sel and any(k in props for k in ("animation", "animation-name", "transition")):
            errs.append(f"حركةٌ في «{sel}» — القوسُ ساكنٌ بقرار المالك (لمعانُ النصّ هو إشارةُ «يعمل»)")
    return errs


def _mihrab_arch_subpaths():
    """المساراتُ الفرعيّةُ للقوس المملوء (‏#mihrab-arch) في أصل sessions كلُّها: [خارجٌ، فتحة، عمود]."""
    import re
    svg = _read(os.path.join(ROOT, "assets", "branding", "sessions", "mihrab-sessions-icon.svg"))
    d = re.search(r'id="mihrab-arch"[^>]*\sd="([^"]+)"', svg).group(1)
    subs = ["M" + " ".join(x.split()) for x in d.split("M") if x.strip()]
    assert len(subs) == 3, f"القوسُ المملوء في الأصل ليس خارجًا وفتحةً وعمودًا ({len(subs)} مسارات) — راجِع الحارس"
    return subs


@check("قوسُ محراب في خانة مؤشّر «يعمل…»: ساكنٌ بمسار الأصل ولونِ السمة، ووجهُ VS Code مخفيٌّ صراحةً [BR-07]",
       subject="patches/mihrab-identity.css", reads=["patches/manifest.py", "assets/branding/sessions/mihrab-sessions-icon.svg"])
def _chat_arch_css():
    css = _read(os.path.join(ROOT, M.IDENTITY_CSS))
    arch = _mihrab_arch_subpaths()
    errs = _chat_arch_errors(css, arch)
    assert not errs, " · ".join(errs) + f" ({M.IDENTITY_CSS}، القسم 34)"
    # اختبارٌ ذاتيّ: كلُّ عطبٍ واقعيٍّ يُحمِّر.
    slot = _CHAT_ARCH_SLOT + " {\n\tvisibility: visible;\n\tfilter: none;\n}"
    for label, bad, frag in (
            ("الوجهُ غيرُ مخفيّ", css.replace(_CHAT_ARCH_SLOT + " > .chat-working-logo-face {", ".x-unused {", 1),
             "وجهُ VS Code"),
            ("الخانةُ مخفيّة", css.replace(slot, slot.replace("visibility: visible;", "visibility: hidden;"), 1),
             "لا تُظهَر"),
            ("المرشِّحُ الرماديّ", css.replace(slot, slot.replace("filter: none;", "filter: grayscale(1);"), 1), "مرشِّحُ"),
            ("لونٌ ثابت", css.replace("background-color: var(--vscode-descriptionForeground);\n\t-webkit-mask",
                                      "background-color: #1E8A79;\n\t-webkit-mask", 1), "لونُ القوس"),
            ("مسارٌ آخر", css.replace("A40 40 0 0 1 48 30", "A40 40 0 0 1 48 31"), "مسارُ القوس"),
            ("نبض", css.replace("\tbackground-color: var(--vscode-descriptionForeground);\n\t-webkit-mask",
                                "\tanimation: mihrab-pulse 1.6s infinite;\n\tbackground-color: var(--vscode-descriptionForeground);"
                                "\n\t-webkit-mask", 1), "حركةٌ"),
            ("الوجهُ مشروطٌ بـ‏@media", css.replace(_CHAT_ARCH_SLOT + " > .chat-working-logo-face {\n\tdisplay: none;\n}",
                                                  "@media (max-width: 1px) {\n" + _CHAT_ARCH_SLOT
                                                  + " > .chat-working-logo-face {\n\tdisplay: none;\n}\n}", 1),
             "وجهُ VS Code"),
            ("بلا ألوانٍ قسريّة", css.replace("forced-color-adjust: none;", "forced-color-adjust: auto;", 1),
             "forced-colors"),
            ("ألوانٌ قسريّةٌ معكوسة", css.replace("@media (forced-colors: active)",
                                                   "@media not (forced-colors: active)", 1), "forced-colors"),
            ("ألوانٌ قسريّةٌ مطفأة", css.replace("@media (forced-colors: active)", "@media (forced-colors: none)", 1),
             "forced-colors"),
            ("نبضٌ تحت ‏@media", css + "\n@media (min-width: 1px) {\n" + _CHAT_ARCH_SLOT
             + "::before {\n\tanimation: mihrab-pulse 1.6s infinite;\n}\n}\n", "حركةٌ")):
        assert bad != css, f"مرساةُ الاختبار الذاتيّ «{label}» تغيّرت في {M.IDENTITY_CSS} — حدِّثها"
        e = _chat_arch_errors(bad, arch)
        assert any(frag in x for x in e), f"_chat_arch_errors لا يعضّ على «{label}» ({e[:2]})"
    calm = "@keyframes mihrab-unrelated {\n\tfrom { opacity: 0; }\n\tto { opacity: 1; }\n}\n" + css
    assert not _chat_arch_errors(calm, arch), "_chat_arch_errors يُحمِّر على ‏@keyframes بريئةٍ في قسمٍ آخر"


# ── حافّةُ مربّع البحث في سمتَي محراب [THM-01k]
@check("ورقةُ الهويّة: حافّةُ مربّعَي البحث في سمتَي محراب وحدَهما، وبلون widget.border إن كتبه المستخدم [THM-01k]، ومقبضُ المحرّر بلا خطٍّ ساكنًا [THM-01l]",
       subject="patches/mihrab-identity.css", reads=["extensions/mihrab-themes/package.json", "patches/manifest.py"])
def _find_widget_edge():
    # محدِّدُ المربّع المشترك (0,2,1): فوق قاعدة المنبع العامّة، ودون إلغاء المتصفّح المدمج للحافّة (0,3,0) أيًّا كان الترتيب.
    want = {sel for t in _glass_theme_classes().values()
            for sel in (f".monaco-workbench.{t} .monaco-editor .find-widget", f".monaco-workbench:where(.{t}) div.simple-find-part")}
    # ‏[THM-01l] مقبضُ عرض مربّع المحرّر: بلا خطٍّ ساكنًا، ولونُ المستخدم في ‏editorWidget.resizeBorder أوّلًا.
    sash = {f".monaco-workbench.{t} .monaco-editor .find-widget .monaco-sash" for t in _glass_theme_classes().values()}
    want |= sash
    got = {}
    for sel, props in _css_rules(_read(os.path.join(ROOT, M.IDENTITY_CSS)), nested=True):
        for part in (p.strip() for p in sel.split(",")):
            if ".find-widget" in part or ".simple-find-part" in part:
                assert part not in got, f"محدِّدٌ مكرَّر «{part}» في {M.IDENTITY_CSS} — الأخيرُ يغلب صامتًا [THM-01k]"
                got[part] = props
    assert set(got) == want, (
        f"محدِّداتُ حافّة مربّع البحث في {M.IDENTITY_CSS} ليست مربّعَي البحث في سمتَي محراب: ناقص "
        f"{sorted(want - set(got))}، زائد {sorted(set(got) - want)} — سمةُ طرفٍ ثالثٍ لا تُمَسّ [THM-01k]")
    edge = {"border": "1px solid var(--vscode-widget-border, var(--vscode-contrastBorder, var(--vscode-editorWidget-border)))"}
    line = {"background-color": "var(--vscode-editorWidget-resizeBorder, transparent)"}
    for part in sorted(sash):
        assert got[part] == line, f"«{part}» = {got[part]} لا {line} — مقبضُ العرض بلا خطٍّ ساكنًا إلّا بلونٍ كتبه المستخدم [THM-01l]"
    for part, props in ((p, got[p]) for p in sorted(want - sash)):
        assert props == edge, f"«{part}» = {props} لا {edge} — ما كتبه المستخدمُ في widget.border ثمّ contrastBorder أوّلًا، وسُمكُ المنبع كما هو [THM-01k]"
    top = {p.strip() for s, _p in _css_rules(_read(os.path.join(ROOT, M.IDENTITY_CSS))) for p in s.split(",")}
    assert want <= top, f"حافّةُ مربّع البحث تحت شرطِ @: {sorted(want - top)} — لا تُرسَم إلّا أحيانًا [THM-01k]"


@check("نافذةُ الوكلاء: يذهب الاختصارُ من زرّ «جديد» حين يضيق الصفّ، فيُقرأ عنوانُ «الجلسات» [T610]",
       subject="patches/mihrab-identity.css")
def _sessions_header_hint():
    """العتبةُ تُحكم من الجهتين: عند أضيق شريطٍ (‎170px‎، والصفُّ ‎150‎ بعد حشوته) لا بدّ أن يختفي، وعند العرض الافتراضيّ يبقى."""
    import re
    rules = _css_rules_in_context(_strip_css_comments(_read(os.path.join(ROOT, M.IDENTITY_CSS))))
    row = [(d, at) for s, d, at in rules if s == ".agent-sessions-header-row:has(.new-session-keybinding-hint)"]
    assert row and "container-type: inline-size" in row[0][0] and not row[0][1], "صفُّ الرأس ليس حاويةً يُقاس عرضُها: شرطُ @container يقرأ غيرَه [T610]"
    hint = [(d, at) for s, d, at in rules
            if s == ".agent-sessions-header-row .agent-sessions-compact-new-button.monaco-button .new-session-keybinding-hint"]
    assert len(hint) == 1 and "display: none" in hint[0][0], "لا قاعدةَ واحدةً تخفي الاختصار [T610]"
    m = re.fullmatch(r"@container \(max-width: (\d+)px\)", " · ".join(hint[0][1]))
    assert m, f"إخفاءُ الاختصار بلا شرطِ عرض الصفّ: {hint[0][1]} [T610]"
    assert 177 <= int(m.group(1)) <= 220, f"العتبةُ {m.group(1)}px: دون 177 يُقصّ العنوان، وفوق 220 يغيب الاختصارُ والمكانُ يسعه [T610]"


# ── [T462] صفُّ ترويسة الترحيب يتّسع لشعار القوس (القسم 17ب).
_HEAD_ROW = (".monaco-workbench .part.editor > .content .gettingStartedContainer:not(.width-constrained):not(.height-constrained)"
             " .gettingStartedSlideCategories > .gettingStartedCategoriesContainer:has(> .header > .mihrab-welcome-mark)")
_HEAD_WANT = {"grid-template-rows": "minmax(min-content, 25%) minmax(min-content, auto) min-content"}
_HEAD_PINS = ("grid-template-rows: 25% minmax(min-content, auto) min-content;", "\tgrid-area: header;\n\talign-self: end;",
              "classList.toggle('height-constrained'")

_MARK_IN_HEADER = (r""""\t\tconst header = $('.header', {},\n"
    "\t\t\t$('.mihrab-welcome-pattern', { 'aria-hidden': 'true' }),\n"
    "\t\t\t$('.mihrab-welcome-mark', {""")


def _head_row_errors(css):
    got = [(s, p) for s, p in _css_rules(css, nested=True) if any(k.startswith("grid") or k == "all" for k in p)]
    return [] if got == [(_HEAD_ROW, _HEAD_WANT)] and (_HEAD_ROW, _HEAD_WANT) in _css_rules(css) else [f"قواعدُ الشبكة = {got}"]


@check("ترويسةُ الترحيب لا يُقصّ شعارُها حين تقصر النافذة [T462]",
       subject="patches/mihrab-identity.css", reads=["patches/manifest.py", "build/patch_welcome_rtl.py"])
def _welcome_mark_fits():
    css = _read(os.path.join(ROOT, M.IDENTITY_CSS))
    errs = _head_row_errors(css)
    assert not errs, f"{M.IDENTITY_CSS}، القسم 17ب [T462]: " + " · ".join(errs) + f" لا [({_HEAD_ROW!r}, {_HEAD_WANT})]"
    for what, bad in (("تعيد الربعَ الثابت", css + "\n.gettingStartedCategoriesContainer:has(.mihrab-welcome-mark) { grid-template-rows: 25% auto auto; }\n"),
                      ("مشروطةً بـ@media", css.replace(_HEAD_ROW + " {", "@media print {\n" + _HEAD_ROW + " {", 1).replace(
                          "auto) min-content;\n}", "auto) min-content;\n}\n}", 1))):
        assert bad != css and _head_row_errors(bad), f"الفحصُ لا يرى القاعدةَ {what} [T462]"
    # المحدِّدُ يشترط `> .header > .mihrab-welcome-mark`: لو لُفّ الشعارُ بعنصرٍ لم تطابق القاعدةُ شيئًا.
    built = _read(os.path.join(ROOT, "build", "patch_welcome_rtl.py"))
    assert _MARK_IN_HEADER in built, f"الشعارُ ليس ابنًا مباشرًا للترويسة في build/patch_welcome_rtl.py، فلا تطابقه القاعدة [T462]"
    pinned = [n for _r, n, why in M.UPSTREAM_CONTRACTS if "[T462]" in why]
    missing = [p for p in _HEAD_PINS if not any(p in n for n in pinned)]
    assert not missing, f"لا عقدَ [T462] في UPSTREAM_CONTRACTS على {missing} — لو غيّر المنبعُ صفوفَه بقيت القاعدةُ بلا معنى"
