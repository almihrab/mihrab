# -*- coding: utf-8 -*-
"""فحصُ `build/patch_icon_select_label.py` [BR-11]: المرقِّعُ في الخطّة، وجدولُه رموزُ القوس في ورقة الهويّة، ويرقّع
لقطةَ منتقي الأيقونات فيُعرض القوسُ باسم محراب، وتشغيلُه الثاني لا يغيّر شيئًا.

منقولٌ من نقطة الدخول كما هو [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_icon_select_label` (ثوانٍ)،
و`--where build/patch_icon_select_label.py` يسرده.
"""
import json
import os
import re
import shutil
import subprocess
import sys

from lint_checks._framework import B, M, ROOT, _read, check
from lint_checks._patchers import _patcher_module


# ── قوسُ محراب في منتقيات الأيقونات [BR-11] (من نقطة الدخول)
_ICON_SELECT_PATCHER = "build/patch_icon_select_label.py"


_ICON_SELECT_TARGET = "src/vs/base/browser/ui/icons/iconSelectBox.ts"


_ICON_SELECT_MARK = "/* mihrab-icon-label */"


# أنواعُ TypeScript في دوالّ محراب ← بدائلُها بلا أنواع، كي يشغّلها node وحده (لا TypeScript في وظيفة L0). كلٌّ يقع
# مرّةً واحدة، فتغيّرُ توقيعٍ في المرقِّع يُحمِّر الفحصَ لا يُسقط تشغيلَه.
_ICON_SELECT_TYPES = (
    (": readonly string[]", ""),
    (": ReadonlySet<string>", ""),
    ("(id: string): string", "(id)"),
    ("(icons: ThemeIcon[]): ThemeIcon[]", "(icons)"),
    ("(value: string, id: string, match: (word: string, label: string) => IMatch[] | null): IMatch[] | null",
     "(value, id, match)"),
)


# سلوكُ الدوالّ على حالات: القائمةُ والاسمُ والبحث. ‏`matchesContiguous` هنا نسخةُ المنبع (‏iconSelectBox.ts).
_ICON_SELECT_RUN = r"""
const [helpers, cases] = JSON.parse(require('fs').readFileSync(0, 'utf8'));
const f = new Function(helpers + '\nreturn { mihrabIconLabel, mihrabIcons, mihrabMatches };')();
const mc = (word, label) => { const i = label.toLowerCase().indexOf(word.toLowerCase()); return i !== -1 ? [{ start: i, end: i + word.length }] : null; };
process.stdout.write(JSON.stringify({
	icons: f.mihrabIcons(cases.icons.map(id => ({ id }))).map(i => i.id),
	labels: cases.icons.map(f.mihrabIconLabel),
	matches: cases.matches.map(([value, id]) => f.mihrabMatches(value, id, mc)),
}));
"""


def _icon_select_errors(text):
    """أخطاءُ iconSelectBox.ts مرقَّعًا: الوسمُ والمواضعُ الخمسة مرّةً، ولا موضعَ يعرض المعرّفَ أو القائمةَ بلا دوالّ محراب."""
    errs = []
    if text.count(_ICON_SELECT_MARK) != 1:
        errs.append(f"الوسم: {text.count(_ICON_SELECT_MARK)} لا 1")
    for want in ("this.renderIcons(mihrabIcons(this.options.icons), [],", "of mihrabIcons(this.options.icons)) {",
                 "mihrabMatches(value, icon.id, (word, label) => this.matchesContiguous(word, label))",
                 "iconContainer.title = mihrabIconLabel(icon.id);",
                 "this.iconIdElement.set(mihrabIconLabel(renderedItem.icon.id),"):
        if text.count(want) != 1:
            errs.append(f"«{want}»: {text.count(want)} لا 1")
    helpers = text.split(_ICON_SELECT_MARK, 1)[-1].split("\n\n", 1)[0] if _ICON_SELECT_MARK in text else ""
    body = text.replace(helpers, "")
    raw = [ln.strip() for ln in re.findall(r"^.*(?:\b\w*[iI]con\.id\b|\boptions\.icons\b|\{\s*id\b[^{}]*\}\s*(?:of\b|=)"
                                           r"|\[['\"]id['\"]\]).*$", body, re.M) if "mihrab" not in ln]
    if raw:
        errs.append(f"موضعٌ يعرض المعرّفَ أو القائمةَ بلا دوالّ محراب: {raw[:3]}")
    return errs


def _icon_select_behaviour(text):
    """يشغّل دوالَّ محراب المحقونة في node على حالات الجدول، ويعيد (المتوقَّع، الناتج)؛ أو None بلا node."""
    node = shutil.which("node")
    if not node:
        # في CI يلزم node؛ ومحلّيًّا بلاه يُقال إنّ نصفَ الفحص لم يُقَس، لا يمرّ صامتًا.
        assert not os.environ.get("CI"), "لا node في CI — سلوكُ دوالّ المنتقي لا يُقاس [BR-11]"
        print("  ↳ تخطٍّ: لا node — سلوكُ دوالّ المنتقي لم يُقَس [BR-11]")
        return None
    helpers = text.split(_ICON_SELECT_MARK, 1)[1].split("\n\n", 1)[0].replace("\r\n", "\n")
    for typed, plain in _ICON_SELECT_TYPES:
        assert helpers.count(typed) == 1, f"«{typed}» وقع {helpers.count(typed)} مرّةً في دوالّ محراب لا مرّةً — تغيّر توقيعٌ"
        helpers = helpers.replace(typed, plain)
    ident, label = B.BRANDING_ICON_SELECT_ID, B.BRANDING_ICON_SELECT_LABEL
    other = "terminal-bash"
    icons = [ident, *B.BRANDING_ICON_SELECT_HIDDEN, other]
    span = lambda s, e: [{"start": s, "end": e}]  # noqa: E731
    want_matches = [(label[:3], ident, span(0, 3)), (label, ident, span(0, len(label))), ("", ident, span(0, 0)),
                    *((alias, ident, []) for alias in B.BRANDING_ICON_SELECT_ALIASES),
                    # جزءٌ من البديل وبحالةٍ أخرى: البحثُ جزئيٌّ كبحث المنبع، لا مطابقةٌ تامّة.
                    *((alias[:3], ident, []) for alias in B.BRANDING_ICON_SELECT_ALIASES),
                    (B.BRANDING_ICON_SELECT_ALIASES[0][:3].upper(), ident, []),
                    ("bash", ident, None), ("bash", other, span(9, 13)), (ident, other, None), (label, other, None)]
    cases = {"icons": icons, "matches": [[v, i] for v, i, _w in want_matches]}
    r = subprocess.run([node, "-e", _ICON_SELECT_RUN], input=json.dumps([helpers, cases]), capture_output=True,
                       text=True, encoding="utf-8", timeout=60)
    assert r.returncode == 0, f"دوالُّ محراب لا تعمل في node: {r.stderr.strip()[:300]}"
    got = json.loads(r.stdout)
    want = {"icons": [ident, other], "labels": [label, *B.BRANDING_ICON_SELECT_HIDDEN, other],
            "matches": [w for _v, _i, w in want_matches]}
    return want, got


@check("قوسُ محراب في منتقيات الأيقونات [BR-11]: المرقِّعُ في الخطّة، والجدولُ رموزُ القوس، ويرقّع اللقطةَ مرّتين كمرّة، "
       "ودوالُّه تعمل",
       subject="build/patch_icon_select_label.py", reads=["patches/manifest.py", "assets/branding/manifest.py", "tests/bundle/check_injected.py", "tests/apply/snapshot/src/vs/base/common/codiconsLibrary.ts", "tests/apply/snapshot/src/vs/base/browser/ui/icons/iconSelectBox.ts"])
def _icon_select_label_wired():
    import tempfile
    step = ("patcher", _ICON_SELECT_PATCHER, _ICON_SELECT_TARGET)
    assert step in list(M.APPLY_STEPS), f"لا خطوةَ {step} في APPLY_STEPS — قوسُ محراب باسم «vscode» في المنتقي [BR-11]"
    ident, label = B.BRANDING_ICON_SELECT_ID, B.BRANDING_ICON_SELECT_LABEL
    aliases, hidden = tuple(B.BRANDING_ICON_SELECT_ALIASES), tuple(B.BRANDING_ICON_SELECT_HIDDEN)
    # الأربعةُ هي رموزُ القوس في ورقة الهويّة (القسم 35)، لا أكثر ولا أقلّ: رمزٌ يُرسم قوسًا ويُعرض باسم VS Code، أو
    # رمزٌ يُسقَط ولا يُرسم قوسًا، كلاهما خطأ.
    arches = {name[len("codicon-"):] for name, *_rest in M.IDENTITY_UPSTREAM_TARGETS if name.startswith("codicon-")}
    assert {ident, *hidden} == arches, (
        f"BRANDING_ICON_SELECT_ID/HIDDEN {sorted({ident, *hidden})} ليست رموزَ القوس في IDENTITY_UPSTREAM_TARGETS "
        f"{sorted(arches)} [BR-11]")
    assert len(set(hidden)) == len(hidden) and ident in aliases and label not in (ident, *hidden), (
        f"جدولُ المنتقي متناقض: الاسم {label!r}، البدائل {aliases!r}، المُسقَطة {hidden!r} [BR-11]")
    assert re.fullmatch(r"[a-z][a-z0-9-]*", label), f"الاسمُ {label!r} ليس معرّفًا إنجليزيًّا كبقيّة أسماء المنتقي [BR-11]"
    lib = _read(os.path.join(ROOT, "tests", "apply", "snapshot", "src", "vs", "base", "common", "codiconsLibrary.ts"))
    assert f"register('{label}'," not in lib, f"«{label}» رمزٌ في المنبع نفسِه — فيظهر الاسمُ لرمزين [BR-11]"
    mod = _patcher_module(_ICON_SELECT_PATCHER, "_mihrab_patch_icon_select_label")
    assert mod.table() == (ident, label, aliases, hidden), f"المرقِّعُ لا يقرأ BRANDING_ICON_SELECT_* ({mod.table()})"
    snap = _read(os.path.join(ROOT, "tests", "apply", "snapshot", *_ICON_SELECT_TARGET.split("/")))
    assert _icon_select_errors(snap), "اللقطةُ نفسُها تجتاز فحصَ المنتقي المرقَّع — الفحصُ لا يعضّ"
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "iconSelectBox.ts")
        with open(path, "w", encoding="utf-8", newline="") as f:
            f.write(snap)
        texts = []
        for _ in range(2):
            r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, _ICON_SELECT_PATCHER), path], capture_output=True)
            assert r.returncode == 0, f"{_ICON_SELECT_PATCHER} فشل على اللقطة: {r.stderr.decode('utf-8', 'replace')[:200]}"
            texts.append(_read(path))
    assert texts[0] == texts[1], f"{_ICON_SELECT_PATCHER} غيّر الملفَّ في تشغيله الثاني — ليس idempotent"
    errs = _icon_select_errors(texts[0])
    assert not errs, "المنتقي المرقَّع [BR-11]: " + " · ".join(errs)
    behaviour = _icon_select_behaviour(texts[0])
    if behaviour:
        want, got = behaviour
        assert got == want, f"دوالُّ محراب في المنتقي تعمل خطأً [BR-11]:\n    المتوقَّع {want}\n    الناتج    {got}"
    # ما لم يُقرأ لا يُرقَّع: مرساةٌ أو موضعٌ غائبٌ أو مكرّر، أو موضعٌ جديدٌ يعرض المعرّف، يُفشل المرقِّعَ لا يُرقِّع نصفَه.
    title = "\t\t\t\ticonContainer.title = icon.id;\n"
    search = "\t\t\t\tconst match = this.matchesContiguous(value, icon.id);\n"
    for case, broken in (
            ("بلا مرساة", snap.replace(mod.ANCHOR, mod.ANCHOR.replace("HighlightedLabel }", "HighlightedLabel as H }"), 1)),
            ("التلميحُ غائب", snap.replace(title, "", 1)),
            ("البحثُ مكرّر", snap.replace(search, search + search, 1)),
            ("موضعٌ جديدٌ يعرض المعرّف", snap.replace(title, title + "\t\t\t\ticonContainer.ariaLabel = icon.id;\n", 1)),
            ("معرّفُ متغيّرٍ آخر", snap.replace(title, title + "\t\t\t\tlabel.textContent = focusedIcon.id;\n", 1)),
            ("معرّفٌ بالتفكيك", snap.replace(title, title + "\t\t\t\tfor (const { id } of icons) { use(id); }\n", 1)),
            ("قائمةٌ جديدةٌ غيرُ ملفوفة", snap.replace(title, title + "\t\t\t\tconst all = this.options.icons;\n", 1))):
        assert broken != snap, f"حالةُ «{case}» لم تغيّر اللقطة — تغيّر الملفُّ في المنبع؟"
        _t, err = mod.patch(broken)
        assert err, f"المرقِّعُ يرقّع ملفًّا فيه «{case}» بدل أن يفشل [BR-11]"
    # الجدولُ من table() لا ثابتٌ في المرقِّع: قيمٌ أخرى تبلغ الدوالّ، وجدولٌ متناقضٌ يُفشله.
    saved = mod.table
    try:
        mod.table = lambda: ("vscode", "mihrab-x", ("y",), ("vscode-outline",))
        other, err = mod.patch(snap)
        bad = []
        for t in (("vscode", "vscode", ("vscode",), ("vscode-outline",)), ("vscode", "mihrab", ("vscode",), ("vscode",))):
            mod.table = lambda t=t: t
            bad.append(mod.patch(snap)[1])
    finally:
        mod.table = saved
    assert not err and "'mihrab-x'" in other and "new Set(['vscode-outline'])" in other and "['y']" in other, \
        f"المرقِّعُ لا يكتب الجدولَ من table() ({err})"
    assert all(bad), "المرقِّعُ يقبل جدولًا متناقضًا (الاسمُ هو المعرّف، أو المعرّفُ مُسقَط) بدل أن يفشل [BR-11]"
    inj = _read(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
    assert re.search(r"^@check\(.*\)\ndef _icon_select_label_shipped\(\):", inj, re.M), \
        "لا شاهدَ L2 لمنتقي الأيقونات في tests/bundle/check_injected.py [BR-11]"
