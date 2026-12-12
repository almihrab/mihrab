#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""جدولُ حالاتٍ لـ`tests/apply/vscodium_tree.py` [L1-01] — على مستودع VSCodium وهميّ.

    python tests/apply/test_vscodium_tree.py

لماذا جدولٌ لا L1 وحده: رُقَعُ محراب كلُّها تنطبق اليوم على VS Code النقيّ وعلى شجرة VSCodium معًا، فخطأٌ في بناء
الشجرة لا يُحمِّر L1: رقعةُ نظامٍ لم تُطبَّق، أو رقعةُ insider طُبِّقت، أو ترتيبٌ انقلب، أو شجرةُ العمل قُرئت بدل HEAD —
كلُّها تبقى خضراء حتّى يأتي يومُ ترقيةٍ تختلف فيه. هنا يُقاس كلُّ فرعٍ بحالته، كما يفعله `prepare_vscode.sh`.
"""
import importlib.util
import json
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("_mihrab_vscodium_tree_t", os.path.join(HERE, "vscodium_tree.py"))
VT = importlib.util.module_from_spec(_spec)
sys.dont_write_bytecode = True
_spec.loader.exec_module(VT)

A = "src/a.ts"          # تمسّه رقعتان عامّتان متتاليتان، وعنصرٌ نائب
B = "src/b.ts"          # تمسّه رقعةُ النظام وحدَها
GONE = "src/gone.ts"    # يحذفه ملفُّ json
KEEP = "src/keep.ts"    # لا يمسّه شيء
FILES = [A, B, GONE, KEEP]
PRISTINE = {
    A: "one\ntwo\nthree\n",
    B: "alpha\nbeta\n",
    GONE: "bye\n",
    KEEP: "same\n",
}


def _diff(rel, before, after):
    """فرقٌ موحَّدٌ صغير بسطرٍ واحدٍ مستبدَل (السطرُ الأوسطُ أو الأوّل)."""
    b, a = before.splitlines(), after.splitlines()
    assert len(b) == len(a)
    out = [f"diff --git a/{rel} b/{rel}", f"--- a/{rel}", f"+++ b/{rel}", f"@@ -1,{len(b)} +1,{len(a)} @@"]
    for x, y in zip(b, a):
        if x == y:
            out.append(" " + x)
        else:
            out += ["-" + x, "+" + y]
    return "\n".join(out) + "\n"


def _git(cwd, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, env=env)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")


def _write(base, rel, text):
    p = os.path.join(base, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def make_world(tmp, extra=None):
    """(جذرُ محراب وهميّ، مستودعُ VSCodium وهميّ). `extra`: {مسار: نصّ} يُضاف إلى المستودع."""
    root = os.path.join(tmp, "root")
    up = os.path.join(tmp, "upstream")
    _write(root, "urls.json", json.dumps({"repo": "https://github.com/example/mihrab"}))
    _write(root, "upstream.json", json.dumps({"vscodium": {"tag": "9.9.9"}}))
    _write(root, "build/build.sh", '#!/bin/bash\nexport ORG_NAME="ExampleOrg"\n')
    files = {
        # json أوّلًا: يحذف GONE قبل أيّ رقعة
        "patches/52-remove.json": json.dumps([{"action": "remove", "paths": [GONE]}]),
        # رقعتان عامّتان، والثانيةُ تعتمد على الأولى: الترتيبُ الأبجديّ ملزِم
        "patches/00-first.patch": _diff(A, "one\ntwo\nthree\n", "one\nTWO-!!ORG_NAME!!\nthree\n"),
        "patches/10-second.patch": _diff(A, "one\nTWO-ExampleOrg\nthree\n", "one\nTWO-ExampleOrg\nTHREE\n"),
        # ما لا يبلغه بناءُ محراب: لو طُبِّق لانكسر (سياقُه غيرُ موجود) أو غيّر KEEP
        "patches/00-update-disable.patch.yet": _diff(KEEP, "same\n", "YET\n"),
        "patches/20-disabled.patch.no": _diff(KEEP, "same\n", "NO\n"),
        "patches/insider/00-insider.patch": _diff(KEEP, "same\n", "INSIDER\n"),
        "patches/user/readme.txt": "user patches go here\n",
        # رقعةُ كلّ نظام على B
        "patches/windows/00-win.patch": _diff(B, "alpha\nbeta\n", "alpha\nbeta-windows\n"),
        "patches/linux/00-linux.patch": _diff(B, "alpha\nbeta\n", "alpha\nbeta-linux\n"),
        "patches/osx/00-osx.patch": _diff(B, "alpha\nbeta\n", "alpha\nbeta-osx\n"),
        # مجلّدٌ فرعيٌّ في linux لا يطبّقه prepare_vscode.sh (‏`linux/*.patch` لا `linux/**`)
        "patches/linux/client/00-deep.patch": _diff(KEEP, "same\n", "DEEP\n"),
    }
    files.update(extra or {})
    for rel, text in files.items():
        _write(up, rel, text)
    _git(up, "init", "-q")
    _git(up, "add", "-A")
    _git(up, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--no-verify", "-m", "vscodium")
    return root, up


def pristine(rel):
    return PRISTINE.get(rel)


CASES = []


def case(fn):
    CASES.append(fn)
    return fn


@case
def order_placeholders_and_os(tmp):
    """الترتيبُ: json ثمّ العامّة أبجديًّا ثمّ النظام؛ والعنصرُ النائبُ من build.sh؛ وما ليس للبناء لا يُطبَّق."""
    root, up = make_world(tmp)
    for os_name in VT.OSES:
        t = VT.build_from_upstream(up, root, FILES, pristine, os_name)
        assert t[A] == "one\nTWO-ExampleOrg\nTHREE\n", (os_name, t[A])
        assert t[B] == f"alpha\nbeta-{os_name}\n", (os_name, t[B])
        assert t[GONE] is None, (os_name, "الحذفُ لم يقع")
        assert t[KEEP] == "same\n", (os_name, "طُبِّق ما لا يبلغه البناء: " + repr(t[KEEP]))


@case
def head_not_worktree(tmp):
    """الرُّقَعُ تُقرأ من HEAD: تعديلٌ غيرُ مُودَعٍ في شجرة عمل VSCodium لا يدخل."""
    root, up = make_world(tmp)
    _write(up, "patches/windows/00-win.patch", _diff(B, "alpha\nbeta\n", "alpha\nDIRTY\n"))
    t = VT.build_from_upstream(up, root, FILES, pristine, "windows")
    assert t[B] == "alpha\nbeta-windows\n", t[B]


@case
def broken_patch_is_fatal(tmp):
    """رقعةُ VSCodium لا تنطبق على النقيّ ⇒ خطأٌ يسمّيها، لا شجرةٌ ناقصةٌ صامتة."""
    root, up = make_world(tmp, {"patches/30-broken.patch": _diff(A, "x\ny\nz\n", "x\nY\nz\n")})
    try:
        VT.build_from_upstream(up, root, FILES, pristine, "linux")
    except VT.VscodiumTreeError as e:
        assert "30-broken.patch" in str(e), str(e)
    else:
        raise AssertionError("رقعةٌ لا تنطبق مرّت صامتة")


@case
def untouched_patch_skipped(tmp):
    """رقعةٌ لا تمسّ ملفًّا من الخطّة لا تُطبَّق (ولا يُسقطها غيابُ ملفّها عن الشجرة المؤقّتة)."""
    root, up = make_world(tmp, {"patches/40-other.patch": _diff("src/other.ts", "q\n", "Q\n")})
    t = VT.build_from_upstream(up, root, FILES, pristine, "osx")
    assert t[B] == "alpha\nbeta-osx\n"


@case
def snapshot_roundtrip(tmp):
    """اللقطةُ تعيد الأشجارَ الثلاث كما بُنيت من المستودع، والفرقُ مقصورٌ على ما تغيّر."""
    root, up = make_world(tmp)
    trees = {o: VT.build_from_upstream(up, root, FILES, pristine, o) for o in VT.OSES}
    snap = os.path.join(tmp, "snapshot")
    VT.write_snapshot(snap, FILES, pristine, trees)
    for o in VT.OSES:
        assert VT.build_from_snapshot(snap, FILES, pristine, o) == trees[o], o
        with open(os.path.join(snap, "vscodium", f"{o}.patch"), encoding="utf-8") as f:
            text = f.read()
        assert f"+++ b/{A}" in text and f"+++ b/{B}" in text and KEEP not in text, text
    with open(os.path.join(snap, "vscodium", "INDEX.json"), encoding="utf-8") as f:
        index = json.load(f)
    assert index["removed"] == {o: [GONE] for o in VT.OSES}, index["removed"]


@case
def snapshot_unknown_file_is_fatal(tmp):
    """ملفٌّ جديدٌ في الخطّة لم تُسجِّله اللقطة ⇒ خطأ (حدِّث اللقطة)، لا نسخةٌ نقيّةٌ تُقاس كأنّها VSCodium."""
    root, up = make_world(tmp)
    trees = {o: VT.build_from_upstream(up, root, FILES, pristine, o) for o in VT.OSES}
    snap = os.path.join(tmp, "snapshot")
    VT.write_snapshot(snap, FILES, pristine, trees)
    try:
        VT.build_from_snapshot(snap, FILES + ["src/new.ts"], pristine, "windows")
    except VT.VscodiumTreeError as e:
        assert "src/new.ts" in str(e), str(e)
    else:
        raise AssertionError("ملفٌّ خارج فهرس اللقطة مرّ")


@case
def placeholders_from_sources(tmp):
    """القيمُ تُقرأ من مصادرها: repo من urls.json وORG_NAME من build.sh والوسمُ من upstream.json."""
    root, _up = make_world(tmp)
    p = VT.placeholders(root)
    assert p["GH_REPO_PATH"] == "example/mihrab" and p["ORG_NAME"] == "ExampleOrg" and p["RELEASE_VERSION"] == "9.9.9", p
    _write(root, "build/build.sh", 'export ORG_NAME="A"\nexport ORG_NAME="B"\n')
    try:
        VT.placeholders(root)
    except VT.VscodiumTreeError:
        pass
    else:
        raise AssertionError("سطرا ORG_NAME مرّا — أيُّهما يُبنى به؟")
    _write(root, "build/build.sh", 'export ORG_NAME="A"\n')
    _write(root, "urls.json", json.dumps({"repo": "https://gitlab.com/x/y"}))
    try:
        VT.placeholders(root)
    except VT.VscodiumTreeError:
        pass
    else:
        raise AssertionError("repo خارج GitHub مرّ")


def main():
    failed = 0
    for fn in CASES:
        tmp = tempfile.mkdtemp(prefix="mihrab_vt_test_")
        try:
            fn(tmp)
            print(f"  ✅ {fn.__name__}: {fn.__doc__.strip().splitlines()[0]}")
        except AssertionError as e:
            failed += 1
            print(f"  ❌ {fn.__name__}: {e}")
        except VT.VscodiumTreeError as e:   # خطأُ بناءٍ حيث لا يُنتظَر: فشلُ الحالة لا سقوطُ الجدول
            failed += 1
            print(f"  ❌ {fn.__name__}: خطأٌ غيرُ منتظَر: {e}")
        finally:
            shutil.rmtree(tmp, ignore_errors=True)
    print(f"─── {len(CASES) - failed}/{len(CASES)} حالة ───")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
