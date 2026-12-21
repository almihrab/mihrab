# -*- coding: utf-8 -*-
"""فحصُ `build/patch_layout_control_order.py` [LAY-01]: أزرارُ التخطيط في شريط العنوان مرتّبةٌ للقشرة اليمينيّة —
زرُّ الشريط الذي على اليمين أوّلًا (وهو الأيمن)، و«تخصيصُ التخطيط» قبلهما بلا مقارنة عناوين.

يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module build.patch_layout_control_order`،
و`--where build/patch_layout_control_order.py` يسرده.
"""
import os
import re
import shutil
import subprocess
import sys
import tempfile

from lint_checks._patchers import _diff_lines
from lint_checks._framework import M, ROOT, _read, _upstream, check

_LAYOUT = "src/vs/workbench/browser/actions/layoutActions.ts"
_AUX = "src/vs/workbench/browser/parts/auxiliarybar/auxiliaryBarActions.ts"
_SNAP = os.path.join(ROOT, "tests", "apply", "snapshot")
_TAG = " /* mihrab-layout-order */"
_SIDE = re.compile(r"ContextKeyExpr\.equals\('config\.workbench\.sideBar\.location', '(left|right)'\)\r?\n\t\t\t\),\r?\n"
                   r"\t\t\torder: (-?\d+)")
_CUSTOMIZE_NAV = re.compile(r"EditorActionsInTitleBar\.negate\(\)\r?\n\t+\),\r?\n\t+group: 'navigation',\r?\n\t+order: -1\b")
_CUSTOMIZE_OVERFLOW = re.compile(r"EditorActionsInTitleBar\r?\n\t+\),\r?\n\t+group: '1_layout'\r?\n\t+\}")
# الرتبُ بعد الرقعة: زرُّ الشريط الذي على اليمين 0 (أوّلًا، أي الأيمنُ في القشرة اليمينيّة)، والذي على اليسار 2.
# في layoutActions الزرُّ للشريط الرئيسيّ: موضعُه هو الإعداد. وفي auxiliaryBarActions للثانويّ: موضعُه عكسُ الإعداد.
# المفتاحُ قيمةُ sideBar.location، أي موضعُ الشريط الرئيسيّ.
_WANT = {_LAYOUT: [("left", "2"), ("right", "0")], _AUX: [("left", "0"), ("right", "2")]}
_UPSTREAM_ORDERS = {_LAYOUT: [("left", "0"), ("right", "2")], _AUX: [("left", "2"), ("right", "0")]}
# الفرقُ كلُّه سطرًا سطرًا: ما يُحذف وما يُضاف في كلّ ملفّ، ولا غيرُه.
_DIFF = {
    _LAYOUT: (["\t\t\t\t\tgroup: 'navigation'", "\t\t\torder: 0", "\t\t\torder: 2"],
              ["\t\t\t\t\tgroup: 'navigation',", "\t\t\t\t\torder: -1" + _TAG, "\t\t\torder: 0" + _TAG, "\t\t\torder: 2" + _TAG]),
    _AUX: (["\t\t\torder: 0", "\t\t\torder: 2"], ["\t\t\torder: 0" + _TAG, "\t\t\torder: 2" + _TAG]),
}


def _run(root):
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "build", "patch_layout_control_order.py"), root],
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.returncode, (r.stderr or r.stdout).strip()


def _orders(text):
    """رتبُ زرَّي الشريط في الملفّ: قائمةٌ لا قاموس، فالمكرَّرُ يُرى."""
    return sorted(_SIDE.findall(text))


def _layout_order_errors(before, after):
    """ما يخالف العقدَ في ناتج المرقِّع، والملفّان معًا (‏{المسار: النصّ}): رتبُ زرَّي الشريطين في كلّ ملفّ، و«تخصيصُ
    التخطيط» ‏-1 في تسجيل navigation وحده، والوسمُ على كلّ سطرٍ مبدَّل، ولا سطرَ آخرَ تغيّر. يقرأ ما كتبه المرقِّع
    لا أين وقعت مراسيه — فيمسك رتبتين تبادلتا في الملفّ الخطأ، أو ‏-1 في ‏1_layout، أو رتبةً تغيّرت في تسجيلٍ آخر."""
    errs = []
    for rel in (_LAYOUT, _AUX):
        b, a = before[rel], after[rel]
        got = _orders(a)
        if got != _WANT[rel]:
            errs.append(f"رتبُ زرَّي الشريطين في {os.path.basename(rel)} {got} لا {_WANT[rel]}")
        dels, adds = _diff_lines(b, a)
        want_dels, want_adds = _DIFF[rel]
        if sorted(dels) != want_dels or sorted(adds) != sorted(want_adds):
            errs.append(f"{os.path.basename(rel)}: الفرقُ غيرُ الرتب المقصودة: حُذف {sorted(dels)[:4]} وأُضيف {sorted(adds)[:4]}")
    lay = after[_LAYOUT]
    if len(_CUSTOMIZE_NAV.findall(lay)) != 1:
        errs.append("«تخصيصُ التخطيط» ليس ‏order: -1 في تسجيله في navigation (مرّةً واحدة)")
    if len(_CUSTOMIZE_OVERFLOW.findall(lay)) != 1:
        errs.append("تسجيلُ «تخصيص التخطيط» في ‏1_layout لم يعد كما في المنبع (بلا ‏order)")
    if lay.count("order: -1") != 1:
        errs.append(f"‏order: -1 وقع {lay.count('order: -1')} مرّةً في layoutActions.ts لا مرّةً واحدة")
    return errs


def _tree(tmp, texts):
    for rel, text in texts.items():
        p = os.path.join(tmp, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(text)


def _texts(tmp):
    return {rel: _read(os.path.join(tmp, *rel.split("/"))) for rel in (_LAYOUT, _AUX)}


@check("أزرارُ التخطيط في شريط العنوان: كلُّ زرٍّ في جهة شريطه في القشرة اليمينيّة، و«تخصيصُ التخطيط» أوّلًا بأيّ لغة [LAY-01]",
       subject="build/patch_layout_control_order.py", reads=["tests/apply/snapshot/" + _LAYOUT, "tests/apply/snapshot/" + _AUX])
def _layout_order_output():
    """المنبعُ يرتّب الزرّين لصفٍّ يبدأ من اليسار، فيقع كلٌّ في القشرة اليمينيّة في جهة الآخر (قِيس على 1.143.18259)؛ و«تخصيصُ
    التخطيط» يتعادل مع زرٍّ فيحسمه عنوانٌ إنجليزيٌّ مقابلَ مترجَم. يُشغَّل المرقِّعُ على اللقطة مرّتين ويُقرأ الناتج، ثمّ
    على CRLF، ثمّ بمرساةٍ مكرَّرةٍ في ملفٍّ وغائبةٍ في آخر: يفشل صراحةً ولا يُكتب أيٌّ من الملفّين."""
    before = {rel: _read(os.path.join(_SNAP, *rel.split("/"))) for rel in (_LAYOUT, _AUX)}
    for rel in (_LAYOUT, _AUX):
        assert _orders(before[rel]) == _UPSTREAM_ORDERS[rel], \
            f"رتبُ زرَّي الشريطين في لقطة {os.path.basename(rel)} {_orders(before[rel])} لا كما يفترضه الفحص (تغيّر المنبع؟)"
    tmp = tempfile.mkdtemp(prefix="mihrab-layout-order-")
    try:
        _tree(tmp, before)
        rc, msg = _run(tmp)
        assert rc == 0, f"المُرقِّعُ خرج {rc}: {msg[:200]}"
        after = _texts(tmp)
        errs = _layout_order_errors(before, after)
        assert not errs, "؛ ".join(errs)
        rc, msg = _run(tmp)
        assert rc == 0 and _texts(tmp) == after, f"التشغيلُ الثاني غيّر الملفّين أو فشل ({rc}): {msg[:200]}"
        # نهاياتُ CRLF (شجرةُ منبعٍ على ويندوز): الناتجُ نفسُه، والملفّان CRLF كلُّهما بلا سطرٍ مختلط.
        _tree(tmp, {rel: t.replace("\n", "\r\n") for rel, t in before.items()})
        rc, msg = _run(tmp)
        assert rc == 0, f"المُرقِّعُ خرج {rc} على CRLF: {msg[:200]}"
        for rel, t in _texts(tmp).items():
            assert t.count("\n") == t.count("\r\n") and t.replace("\r\n", "\n") == after[rel], \
                f"المخرَجُ على شجرة CRLF في {os.path.basename(rel)} ليس الناتجَ نفسَه بنهاياته"
        # مرساةٌ مكرَّرةٌ في الملفّ الثاني: فشلٌ صريحٌ، والأوّلُ لا يُرقَّع وحده.
        dup = dict(before)
        dup[_AUX] = before[_AUX] + "\t\t\t\tContextKeyExpr.equals('config.workbench.sideBar.location', 'left')\n\t\t\t),\n\t\t\torder: 2\n"
        _tree(tmp, dup)
        rc, msg = _run(tmp)
        assert rc != 0 and _texts(tmp) == dup, f"المُرقِّعُ مرّ أو كتب ملفًّا والمرساةُ مكرَّرة ({rc}): {msg[:200]}"
        assert "وقعت 2" in msg, f"رسالةُ الفشل لا تقول إنّ المرساةَ مكرَّرة: {msg[:200]}"
        # مرساةٌ غائبة: فشلٌ صريحٌ والملفّان كما هما — لا مرورٌ صامت.
        gone = dict(before)
        gone[_LAYOUT] = before[_LAYOUT].replace("\t\t\t\t\tgroup: 'navigation'\n\t\t\t\t},", "\t\t\t\t\tgroup: 'navigation' \n\t\t\t\t},")
        assert gone[_LAYOUT] != before[_LAYOUT]
        _tree(tmp, gone)
        rc, msg = _run(tmp)
        assert rc != 0 and _texts(tmp) == gone, f"المُرقِّعُ مرّ بلا مرساة ({rc}): {msg[:200]}"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    # اختبارُ الحكم: سلبيّاتٌ تُبنى من الناتج نفسِه فيجب أن يمسكها.
    def bad(rel, f):
        d = dict(after)
        d[rel] = f(after[rel])
        assert d[rel] != after[rel]
        return d
    D, NAV, LAY = "الفرقُ غيرُ الرتب المقصودة", "ليس ‏order: -1 في تسجيله في navigation", "في ‏1_layout لم يعد كما في المنبع"
    for label, b, want in [
        ("المنبعُ بلا رقعة", dict(before), "رتبُ زرَّي الشريطين في layoutActions.ts"),
        ("رتبتا الرئيسيّ كما في المنبع", bad(_LAYOUT, lambda t: t.replace("order: 2" + _TAG, "order: 9").replace(
            "order: 0" + _TAG, "order: 2" + _TAG).replace("order: 9", "order: 0" + _TAG)), "رتبُ زرَّي الشريطين في layoutActions.ts"),
        ("‏-1 في ‏1_layout", bad(_LAYOUT, lambda t: t.replace("group: 'navigation',\n\t\t\t\t\torder: -1" + _TAG, "group: 'navigation'").replace(
            "group: '1_layout'\n", "group: '1_layout',\n\t\t\t\t\torder: -1" + _TAG + "\n")), LAY),
        ("‏-1 محذوف", bad(_LAYOUT, lambda t: t.replace(",\n\t\t\t\t\torder: -1" + _TAG, "")), NAV),
        ("‏-1 أيضًا في القائمة الفرعيّة z_end", bad(_LAYOUT, lambda t: t.replace(
            "group: 'z_end',\n", "group: 'z_end',\n\t\t\t\t\torder: -1" + _TAG + "\n")), "‏order: -1 وقع 2 مرّةً"),
        ("سطرٌ في ‏1_layout تغيّر", bad(_LAYOUT, lambda t: t.replace("\t\t\t\t\tgroup: '1_layout'\n", "\t\t\t\t\tgroup: '1_layout' \n")), LAY),
        ("رتبةٌ بلا وسم", bad(_AUX, lambda t: t.replace("order: 0" + _TAG, "order: 0")), D),
        ("سطرٌ آخرُ تغيّر", bad(_AUX, lambda t: t.replace("\t\t\torder: 2" + _TAG, "\t\t\torder: 2" + _TAG + "\n\t\t\t// x", 1)), D),
        ("رتبةٌ في تسجيلٍ آخر", bad(_LAYOUT, lambda t: t.replace("\t\torder: 1\n", "\t\torder: 7" + _TAG + "\n", 1)), D),
    ]:
        errs = _layout_order_errors(before, b)
        assert any(want in e for e in errs), f"الفحصُ لم يمسك «{label}» بحكمه ({want}): {errs[:2]}"


# ‏MenuId.LayoutControlMenu كما يُسجَّل في المنبع: جردٌ بالملفّ. عنصرٌ جديدٌ في navigation للنافذة الرئيسيّة يتشابك
# برتبنا بصمت — فإن تغيّر الجردُ احمرّ الفحصُ ليُراجَع الترتيب. والتسجيلاتُ الأربعة في الملفّين الأخيرين للنافذة المساعدة وحدها.
_INVENTORY = {
    _LAYOUT: 5,  # القائمةُ الفرعيّة (type=menu)، وزرّا الشريط الرئيسيّ، وتخصيصُ التخطيط في navigation وفي 1_layout
    _AUX: 2,  # زرّا الشريط الثانويّ
    "src/vs/workbench/browser/parts/panel/panelActions.ts": 1,  # زرُّ اللوحة
    "src/vs/workbench/browser/parts/editor/auxiliaryEditorPart.ts": 2,  # النافذةُ المساعدة: الوضعُ المضغوط
    "src/vs/workbench/electron-browser/actions/windowActions.ts": 2,  # النافذةُ المساعدة: فوق النوافذ
}
# عقودُ [LAY-01]: الملفُّ وأوّلُ سطرٍ من النصّ — فعقدٌ نُقل إلى ملفٍّ آخر أو صار نصًّا تافهًا يُرى.
_CONTRACTS = sorted([
    ("src/vs/platform/actions/common/menuService.ts", "// 'navigation' group comes first"),
    ("src/vs/platform/actions/common/menuService.ts", "// sort on priority - default is 0"),
    ("src/vs/workbench/browser/parts/titlebar/titlebarPart.ts", "if (this.layoutToolbarMenu) {"),
    ("src/vs/workbench/browser/parts/panel/panelActions.ts", "ContextKeyExpr.equals('config.workbench.layoutControl.type', 'both')"),
])
_REG = re.compile(r"(?:\bid:\s*|appendMenuItem\(\s*)MenuId\.LayoutControlMenu\b")  # ‏\b يستثني LayoutControlMenuSubmenu


def _inventory(root, rels):
    return {rel: n for rel in rels
            if (n := len(_REG.findall(_read(os.path.join(root, *rel.split("/"))))))}


def _inventory_tree(src):
    """الجردُ على شجرة المنبع كلِّها: كلُّ ملفّ `.ts` فيه التسجيل."""
    found = {}
    for d, _dirs, files in os.walk(src):
        for fn in files:
            if fn.endswith(".ts"):
                p = os.path.join(d, fn)
                with open(p, "rb") as f:
                    if b"LayoutControlMenu" not in f.read():
                        continue
                n = len(_REG.findall(_read(p)))
                if n:
                    found["src/" + os.path.relpath(p, src).replace(os.sep, "/")] = n
    return found


@check("ترتيبُ أزرار التخطيط قائمٌ على المنبع: الفرزُ مجموعةٌ ثمّ ‏order ثمّ العنوان، والشريطُ يعرض navigation وحدها، وجردُ LayoutControlMenu [LAY-01]",
       subject="build/patch_layout_control_order.py",
       reads=["patches/manifest.py"] + ["tests/apply/snapshot/" + r for r in _INVENTORY])
def _layout_order_contracts():
    """الرقعةُ تغيّر ‏order وحده؛ فإن غيّر المنبعُ الفرزَ أو ما يعرضه الشريط تغيّر معناها دون أن تتغيّر مراسيها. فأربعةُ
    عقودٍ [LAY-01] في UPSTREAM_CONTRACTS، وجردُ التسجيلات على اللقطة، وعلى شجرة المنبع كلِّها حين تحضر (وظيفةُ البناء)."""
    tagged = sorted((rel, n.lstrip("\t").split("\n")[0]) for rel, n, why in M.UPSTREAM_CONTRACTS if "[LAY-01]" in why)
    assert tagged == _CONTRACTS, f"عقودُ [LAY-01] في UPSTREAM_CONTRACTS {tagged} لا {_CONTRACTS}"
    got = _inventory(_SNAP, list(_INVENTORY))
    assert got == _INVENTORY, f"جردُ LayoutControlMenu في اللقطة {got} لا {_INVENTORY} — راجِع ترتيبَ أزرار التخطيط"
    src = _upstream("vscode/src", "جردُ تسجيلات LayoutControlMenu في المنبع كلِّه [LAY-01]")
    if src:
        tree = _inventory_tree(src)
        assert tree == _INVENTORY, (f"جردُ LayoutControlMenu في المنبع {tree} لا {_INVENTORY} — "
                                    "تسجيلٌ جديدٌ قد يتشابك برتب أزرار التخطيط")
