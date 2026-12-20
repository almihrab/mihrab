# -*- coding: utf-8 -*-
"""فحصُ `build/patch_icon_select_rtl_keys.py` [RTL-4]: شبكةُ منتقي الأيقونات من اليمين (القسمُ 49 من ورقة الاتّجاه يغلب
القسمَ 27)، وأسهمُها الأفقيّة تتبعها، والمرقِّعُ في الخطّة ومرّتين كمرّة.

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_icon_select_rtl_keys` (ثوانٍ)،
و`--where build/patch_icon_select_rtl_keys.py` يسرده.
"""
import json
import os
import re
import shutil
import subprocess
import sys

from lint_checks._css import _strip_css_comments
from lint_checks._framework import M, ROOT, _read, check
from lint_checks._icon_select import _ICON_RTL_CORE
from lint_checks._patchers import _patcher_module


# ── شبكةُ منتقي الأيقونات من اليمين وأسهمُها [RTL-4] (من نقطة الدخول)
_ICON_RTL_PATCHER = "build/patch_icon_select_rtl_keys.py"


_ICON_RTL_TARGET = "src/vs/workbench/services/userDataProfile/browser/iconSelectBox.ts"


_ICON_RTL_MARK = "/* mihrab-rtl-icon-keys */"


# قاعدةُ الشبكة في ورقة الاتّجاه (القسم 49)، والقاعدةُ التي تغلبها (27: اشتقاقُ الاتّجاه في التلميح).
_ICON_RTL_RULE = ('.monaco-workbench[dir="rtl"] .icon-select-box > .icon-select-box-container .icon-select-icons-container',
                  "unicode-bidi: normal;")


_ICON_RTL_HOVER = '.monaco-workbench[dir="rtl"] .monaco-hover .hover-contents *'


# يشغّل معالجَي السهمين الأفقيّين المرقَّعين في node على صندوقٍ وهميّ، في الاتّجاهين، ويعيد ما استُدعي.
_ICON_RTL_RUN = r"""
const [helper, handlers] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const dom = { getWindow: () => ({ getComputedStyle: (n) => ({ direction: n.dir }) }) };
const mihrabIsRtl = new Function('dom', helper + '\nreturn mihrabIsRtl;')(dom);
const out = {};
for (const [arrow, src] of Object.entries(handlers)) {
	for (const dir of ['rtl', 'ltr']) {
		const calls = [];
		const box = { domNode: { dir }, focusNext: () => calls.push('next'), focusPrevious: () => calls.push('previous') };
		const W = { getFocusedWidget: () => box };
		new Function('WorkbenchIconSelectBox', 'mihrabIsRtl', 'return ' + src)(W, mihrabIsRtl)();
		out[arrow + ':' + dir] = calls;
	}
}
process.stdout.write(JSON.stringify(out));
"""


def _css_specificity(sel):
    """(معرّفات، أصناف/سمات/أصناف زائفة، عناصر) لمحدِّدٍ بسيط بلا :not()/:is() — يكفي محدِّدَي القسمين 27 و49."""
    ids = len(re.findall(r"#[\w-]+", sel))
    cls = len(re.findall(r"\.[\w-]+|\[[^\]]+\]|:(?!:)[\w-]+", sel))
    els = len(re.findall(r"(?:^|[\s>+~])([a-zA-Z][\w-]*)", sel))
    return ids, cls, els


# بنيةُ المنتقي في النواة كما يفترضها محدِّدُ القسم 49 (صندوق ‏> حاوية … شبكة): صنفٌ يُعاد تسميتُه أو غلافٌ يكسر ‏`>`
# يُخمل القاعدةَ فتعود الشبكةُ يسارًا، والمرقِّعُ يقرأ ‏`direction` فيبقى قالبًا — أسهمٌ معكوسةٌ على شبكةٍ يساريّة.
_ICON_RTL_DOM = ("this.domNode = dom.$('.icon-select-box');",
                 "dom.append(this.domNode, dom.$('.icon-select-box-container'));",
                 "dom.$('.icon-select-icons-container',")


def _icon_rtl_dom_errors(core, css):
    """ما يفكّ اقترانَ الشبكة بالأسهم: بنيةُ النواة ليست ما يطابقه القسمُ 49، أو قاعدةٌ تضع ‏`direction` على المنتقي أو
    ما فيه (فيختلف اتّجاهُ عقدة المنتقي، وهو ما يقرؤه المرقِّع، عن اتّجاه الشبكة)."""
    errs = [f"«{s}» وقع {core.count(s)} مرّةً في {_ICON_RTL_CORE} لا مرّةً واحدة — تغيّرت بنيةُ المنتقي التي يطابقها "
            "القسمُ 49" for s in _ICON_RTL_DOM if core.count(s) != 1]
    for m in re.finditer(r"([^{}]+)\{([^{}]*)\}", css):
        if "icon-select" in m.group(1) and re.search(r"(?<![\w-])direction\s*:", m.group(2)):
            errs.append(f"«{m.group(1).strip()}» يضع direction — يختلف اتّجاهُ الشبكة عمّا يقرؤه المرقِّع")
    return errs


def _icon_rtl_vertical_errors(out):
    """السهمان العموديّان لا يُمسّان: الصفُّ التالي هو التالي في الاتّجاهين."""
    errs = []
    for arrow in ("UpArrow", "DownArrow"):
        at = out.index(f"\tprimary: KeyCode.{arrow},")
        if "mihrab" in out[at:out.index("});", at)]:
            errs.append(f"معالجُ {arrow} مرقَّع")
    return errs


def _icon_rtl_handlers(text):
    """{السهم: نصُّ المعالج} لمعالجَي ‏→ و← من الملفّ المرقَّع: من ‏`handler: ` إلى نهاية التسجيل."""
    out = {}
    for arrow in ("RightArrow", "LeftArrow"):
        at = text.index(f"\tprimary: KeyCode.{arrow},")
        m = re.compile(r"\thandler: (\(\) => \{.*?\n\t\})\r?\n\}\);", re.S).search(text, at)
        out[arrow] = m.group(1)
    return out


@check("شبكةُ منتقي الأيقونات من اليمين وأسهمُها تتبعها [RTL-4]: القسمُ 49 يغلب 27، والمرقِّعُ في الخطّة ومرّتين كمرّة، "
       "والمعالجان يعملان في الاتّجاهين",
       subject="build/patch_icon_select_rtl_keys.py", reads=["patches/manifest.py", "patches/mihrab-rtl.css", "tests/bundle/check_injected.py", "tests/apply/snapshot/src/vs/base/browser/ui/icons/iconSelectBox.ts", "tests/apply/snapshot/src/vs/workbench/services/userDataProfile/browser/iconSelectBox.ts"])
def _icon_select_rtl_wired():
    import tempfile
    step = ("patcher", _ICON_RTL_PATCHER, _ICON_RTL_TARGET)
    assert step in list(M.APPLY_STEPS), f"لا خطوةَ {step} في APPLY_STEPS — أسهمُ المنتقي عكسَ شبكته [RTL-4]"
    css = _strip_css_comments(_read(os.path.join(ROOT, M.CSS_PATCH)))
    sel, decl = _ICON_RTL_RULE
    rule = re.search(re.escape(sel) + r"\s*\{([^}]*)\}", css)
    assert rule and decl in rule.group(1), f"لا قاعدةَ «{sel} {{ {decl} }}» في {M.CSS_PATCH} — الشبكةُ تبدأ يسارًا [RTL-4]"
    assert css.count(sel) == 1, f"«{sel}» وقع {css.count(sel)} مرّةً في {M.CSS_PATCH} لا مرّةً واحدة"
    # تغلب قاعدةَ التلميح بتخصيصها لا بترتيبها: إعادةُ ترتيب الأقسام لا تعيد الشبكةَ يسارًا. والقاعدةُ 27 مطلوبةٌ بنصّها:
    # لو تغيّر محدِّدُها لما عرفنا أيغلبه القسمُ 49، فيُراجَع هنا لا يُتخطّى صامتًا.
    assert _ICON_RTL_HOVER in css, (f"«{_ICON_RTL_HOVER}» (القسم 27) ليس في {M.CSS_PATCH} — تغيّر محدِّدُه، فتُراجَع "
                                    "قاعدةُ الشبكة (القسم 49) أتغلبه أم لا [RTL-4]")
    assert _css_specificity(sel) > _css_specificity(_ICON_RTL_HOVER), (
        f"تخصيصُ «{sel}» {_css_specificity(sel)} لا يغلب «{_ICON_RTL_HOVER}» {_css_specificity(_ICON_RTL_HOVER)} — "
        "يتعلّق بترتيب الأقسام [RTL-4]")
    core = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_ICON_RTL_CORE.split("/")))
    errs = _icon_rtl_dom_errors(core, css)
    assert not errs, "الشبكةُ والأسهمُ انفكّتا [RTL-4]: " + " · ".join(errs)
    for case, args in (
            ("صنفُ الشبكة أُعيدت تسميتُه", (core.replace("'.icon-select-icons-container'", "'.icon-select-grid'", 1), css)),
            ("قاعدةٌ تضع direction على المنتقي", (core, css + "\n.icon-select-box-container { direction: ltr; }\n"))):
        assert args != (core, css) and _icon_rtl_dom_errors(*args), f"فحصُ الاقتران لا يرى «{case}» [RTL-4]"
    mod = _patcher_module(_ICON_RTL_PATCHER, "_mihrab_patch_icon_select_rtl_keys")
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_ICON_RTL_TARGET.split("/")))
    assert _ICON_RTL_MARK not in snap, "اللقطةُ مرقَّعةٌ سلفًا — تُؤخذ من المنبع لا من شجرةٍ مرقَّعة"
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "iconSelectBox.ts")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(snap)
        texts = []
        for _ in range(2):
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, _ICON_RTL_PATCHER), path], capture_output=True)
            assert r.returncode == 0, f"{_ICON_RTL_PATCHER} فشل على اللقطة: {r.stderr.decode('utf-8', 'replace')[:200]}"
            texts.append(_read(path))
    assert texts[0] == texts[1], f"{_ICON_RTL_PATCHER} غيّر الملفَّ في تشغيله الثاني — ليس idempotent"
    out = texts[0]
    assert out.count(_ICON_RTL_MARK) == 1 and out.count("mihrabIsRtl(selectBox)") == 2, \
        "المرقَّع: الوسمُ مرّةً، والاتّجاهُ يُقرأ في معالجَين اثنين لا أكثر [RTL-4]"
    errs = _icon_rtl_vertical_errors(out)
    assert not errs, " · ".join(errs) + " — العموديّان لا يتبعان الاتّجاه [RTL-4]"
    row = "\t\t\tselectBox.focusNextRow();"
    assert out.count(row) == 1 and _icon_rtl_vertical_errors(
        out.replace(row, "\t\t\tif (mihrabIsRtl(selectBox)) { selectBox.focusNextRow(); }", 1)), \
        "فحصُ السهمين العموديّين لا يرى معالجَ ‏↓ مرقَّعًا [RTL-4]"
    # نهاياتُ الملفّ [CRLF-01]: ملفٌّ بـCRLF يبقى بـCRLF، لا سطرَ ‏LF وحيدًا بين أسطره.
    crlf, err = mod.patch(snap.replace("\r\n", "\n").replace("\n", "\r\n"))
    assert not err and _ICON_RTL_MARK in crlf and "\n" not in crlf.replace("\r\n", ""), \
        f"{_ICON_RTL_PATCHER} يكتب ‏LF في ملفٍّ بـCRLF [CRLF-01]"
    node = shutil.which("node")
    if node:
        helper = out.split(_ICON_RTL_MARK, 1)[1].split("\nexport class", 1)[0].replace("\r\n", "\n")
        typed = "(box: IconSelectBox): boolean"
        assert helper.count(typed) == 1, f"توقيعُ mihrabIsRtl تغيّر ({typed}) — فحصُ السلوك لا يعرف ما يحذف"
        helper = helper.replace(typed, "(box)")
        r = subprocess.run([node, "-e", _ICON_RTL_RUN], input=json.dumps([helper, _icon_rtl_handlers(out)]),
                           capture_output=True, text=True, encoding="utf-8", timeout=60)
        assert r.returncode == 0, f"معالجا السهمين لا يعملان في node: {r.stderr.strip()[:300]}"
        got = json.loads(r.stdout)
        want = {"RightArrow:rtl": ["previous"], "RightArrow:ltr": ["next"],
                "LeftArrow:rtl": ["next"], "LeftArrow:ltr": ["previous"]}
        assert got == want, f"السهمان الأفقيّان يعملان خطأً [RTL-4]:\n    المتوقَّع {want}\n    الناتج    {got}"
    else:
        assert not os.environ.get("CI"), "لا node في CI — سلوكُ السهمين لا يُقاس [RTL-4]"
        print("  ↳ تخطٍّ: لا node — سلوكُ السهمين لم يُقَس [RTL-4]")
    # ما لم يُقرأ لا يُرقَّع: مرساةٌ أو جسمٌ غائب، أو سهمان متبادلان، أو `dom` بغير اسمه، يُفشل المرقِّعَ لا يُرقِّع نصفَه.
    body = "\t\t\tselectBox.focusNext();\n"
    for case, broken in (
            ("بلا مرساة", snap.replace(mod.ANCHOR, mod.ANCHOR.replace("WorkbenchIconSelectBox", "WorkbenchIconPicker"), 1)),
            ("جسمُ ‏→ غائب", snap.replace(body, "\t\t\tselectBox.focusNextItem();\n", 1)),
            ("جسمُ ‏→ مكرّر", snap.replace(body, body + body, 1)),
            ("السهمان متبادلان", snap.replace("KeyCode.RightArrow,", "KeyCode.@@,", 1).replace(
                "KeyCode.LeftArrow,", "KeyCode.RightArrow,", 1).replace("KeyCode.@@,", "KeyCode.LeftArrow,", 1)),
            ("dom بغير اسمه", snap.replace("import * as dom from", "import * as DOM from", 1))):
        assert broken != snap, f"حالةُ «{case}» لم تغيّر اللقطة — تغيّر الملفُّ في المنبع؟"
        _t, err = mod.patch(broken)
        assert err, f"المرقِّعُ يرقّع ملفًّا فيه «{case}» بدل أن يفشل [RTL-4]"
    inj = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    assert re.search(r"^@check\(.*\)\ndef _icon_select_rtl_shipped\(\):", inj, re.M), \
        "لا شاهدَ L2 لأسهم المنتقي في tests/bundle/check_injected.py [RTL-4]"
    assert "[dir=rtl] .icon-select-box>.icon-select-box-container .icon-select-icons-container{unicode-bidi:normal}" in inj, \
        "لا مِجَسَّ L2 لقاعدة الشبكة (القسم 49) في جدول الحزمة [RTL-4]"
