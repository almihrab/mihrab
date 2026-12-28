#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""جدولُ حالاتٍ لـ`tests/apply/vscodium_tree.py` [L1-01] — على مستودع VSCodium وهميّ.

    python tests/apply/test_vscodium_tree.py

لماذا جدولٌ لا L1 وحده: رُقَعُ محراب كلُّها تنطبق اليوم على VS Code النقيّ وعلى شجرة VSCodium معًا، فخطأٌ في بناء
الشجرة لا يُحمِّر L1: رقعةُ نظامٍ لم تُطبَّق، أو رقعةُ insider طُبِّقت، أو ترتيبٌ انقلب، أو سطرُ sed لم يُحاكَ، أو شجرةُ
العمل قُرئت بدل HEAD — كلُّها تبقى خضراء حتّى يأتي يومُ ترقيةٍ تختلف فيه. هنا يُقاس كلُّ فرعٍ بحالته، في مستودعٍ
وهميٍّ صغيرٍ يحمل كلَّ صنفٍ ممّا يفعله `prepare_vscode.sh` الحقيقيّ.
"""
import contextlib
import importlib.util
import io
import json
import os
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

A = "src/a.ts"            # عامّتان ثمّ رقعةُ النظام ثمّ رقعةُ user — كلٌّ تعتمد على سابقتها: الترتيبُ كلُّه يُقاس
B = "src/b.ts"            # رقعةُ النظام وحدَها
GONE = "src/gone/x.ts"    # في مجلّدٍ يحذفه ملفُّ json (حذفُ مجلّد لا ملفّ)
KEEP = "src/keep.ts"      # لا يمسّه ما يبلغه البناء
SED = "build/sed.txt"     # أسطرُ replace (‏ERE) وsed -i (‏BRE) المشروطةُ بالنظام، وundo_telemetry
ANN = "src/ann.ts"        # replace بقيمةٍ من $( tr -d '\n' < ../X )
LIC = "LICENSE.txt"       # cp -f LICENSE vscode/LICENSE.txt
ICON = "resources/icon.txt"   # cp -rp src/stable/* vscode/ (لا src/insider)
FILES = [A, B, GONE, KEEP, SED, ANN, LIC, ICON]
PRISTINE = {
    A: "one\ntwo\nthree\n",
    B: "alpha\nbeta\n",
    GONE: "bye\n",
    KEEP: "same\n",
    SED: ("Microsoft Corporation and Microsoft Corporation\nMicrosoft Corporation 2026 Microsoft\n"
          "https://code.visualstudio.com/x https://code.visualstudio.com/y\nurl https://a.data.microsoft.com/b\n"
          "pipe a|b\n"),
    ANN: "x = [/* BUILTIN_ANNOUNCEMENTS */];\n",
    LIC: "MS license\n",
    ICON: "old icon\n",
}
A_COMMON = "one\nTWO-ExampleOrg\nTHREE\n"
A_OS = A_COMMON + "os-done\n"

PREPARE = r'''#!/usr/bin/env bash
if [[ "${VSCODE_QUALITY}" == "insider" ]]; then
  cp -rp src/insider/* vscode/
else
  cp -rp src/stable/* vscode/
fi

cp -f LICENSE vscode/LICENSE.txt

cd vscode || { echo "'vscode' dir not found"; exit 1; }

cp product.json{,.bak}
jsonTmp=$( jq -s '.[0] * .[1]' product.json ../product.json )

for file in ../patches/*.json; do
  if [[ -f "${file}" ]]; then
    apply_actions "${file}"
  fi
done

for file in ../patches/*.patch; do
  if [[ -f "${file}" ]]; then
    apply_patch "${file}"
  fi
done

if [[ "${VSCODE_QUALITY}" == "insider" ]]; then
  for file in ../patches/insider/*.patch; do
    if [[ -f "${file}" ]]; then
      apply_patch "${file}"
    fi
  done
fi

if [[ -d "../patches/${OS_NAME}/" ]]; then
  for file in "../patches/${OS_NAME}/"*.patch; do
    if [[ -f "${file}" ]]; then
      apply_patch "${file}"
    fi
  done
fi

for file in ../patches/user/*.patch; do
  if [[ -f "${file}" ]]; then
    apply_patch "${file}"
  fi
done

replace "s|\\[\\/\\* BUILTIN_ANNOUNCEMENTS \\*\\/\\]|$( tr -d '\n' < ../announcements-builtin.json )|" src/ann.ts

../undo_telemetry.sh

replace 's|Microsoft Corporation|VSCodium|' "./build/sed.txt"
replace 's|([0-9]) Microsoft|\1 VSCodium|' build/sed.txt

if [[ "${OS_NAME}" == "linux" ]]; then
  sed -i "s/https:\/\/code.visualstudio.com/https:\/\/linux.example/" build/sed.txt
elif [[ "${OS_NAME}" == "windows" ]]; then
  if [[ "${VSCODE_QUALITY}" == "insider" ]]; then
    sed -i 's|code|INSIDER|' build/sed.txt
    sed -i 's|code|INSIDER|2' build/sed.txt
  else
    sed -i 's|https://code.visualstudio.com|https://vscodium.com|g' build/sed.txt
  fi
fi

if [[ "${OS_NAME}" != "osx" ]]; then
  sed -i 's|^\(url\) https|\1: https|' build/sed.txt
fi
sed -i 's|a\|b|A-OR-B|' build/sed.txt
sed -i.bak 's|fetch|F|' src/other.ts

replace "s|8192|${MAX_OLD_SPACE_SIZE}|" build/pkg.json
if [[ "${CI_BUILD}" == "no" ]]; then
  sed -i 's|fetch|FETCH|' src/other.ts
fi
setpath "product" "nameShort" "VSCodium"

cd ..
'''
# ‏apply_patch كما في utils.sh: يستبدل العناصرَ النائبة التي تعرفها placeholders() بعينها
UTILS = "apply_patch() {\n" + "".join(f'  replace "s|!!{k}!!|${{{k}}}|g" "$1"\n' for k in (
    "APP_NAME", "APP_NAME_LC", "ASSETS_REPOSITORY", "BINARY_NAME", "GH_REPO_PATH", "GLOBAL_DIRNAME", "ORG_NAME",
    "RELEASE_VERSION", "TUNNEL_APP_NAME")) + "}\n"
TELEMETRY = "#!/usr/bin/env bash\n" + VT.TELEMETRY_SEARCH + "\n" + VT.TELEMETRY_REPLACEMENT + "\n"

# بلا g: أوّلُ وقوعٍ **في كلّ سطر** (السطرُ الثاني يُستبدل أيضًا)، لا في الملفّ كلِّه ولا كلُّ وقوعات السطر.
_SED_HEAD = "VSCodium and Microsoft Corporation\nVSCodium 2026 VSCodium\n"
SED_WANT = {
    "windows": _SED_HEAD + "https://vscodium.com/x https://vscodium.com/y\nurl: https://0.0.0.0/b\npipe A-OR-B\n",
    "linux": _SED_HEAD + "https://linux.example/x https://code.visualstudio.com/y\nurl: https://0.0.0.0/b\npipe A-OR-B\n",
    "osx": _SED_HEAD + "https://code.visualstudio.com/x https://code.visualstudio.com/y\nurl https://0.0.0.0/b\npipe A-OR-B\n",
}


def _git(cwd, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, env=env)
    assert r.returncode == 0, r.stderr.decode("utf-8", "replace")
    return r.stdout.decode().strip()


def _write(base, rel, text):
    p = os.path.join(base, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _read(base, rel):
    p = os.path.join(base, *rel.split("/"))
    if not os.path.isfile(p):
        return None
    with open(p, encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n")


def _commit(repo):
    _git(repo, "init", "-q")
    _git(repo, "config", "core.autocrlf", "false")
    _git(repo, "add", "-A")
    _git(repo, "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--no-verify", "-m", "x")
    return _git(repo, "rev-parse", "HEAD")


def make_world(tmp, extra=None):
    """(جذرُ محراب وهميّ، مستودعُ VSCodium وهميّ). `extra`: {مسار: نصّ} يُضاف إلى المستودع أو يستبدل."""
    root = os.path.join(tmp, "root")
    up = os.path.join(tmp, "upstream")
    _write(root, "urls.json", json.dumps({"repo": "https://github.com/test-org/test-repo"}))
    _write(root, "build/build.sh", '#!/bin/bash\nexport ORG_NAME="ExampleOrg"\n')
    files = {
        "prepare_vscode.sh": PREPARE,
        "undo_telemetry.sh": TELEMETRY,
        "utils.sh": UTILS,
        "announcements-builtin.json": '[{"id": "x"}]\n',
        "LICENSE": "VSCodium license\n",
        "src/stable/" + ICON: "stable icon\n",
        "src/insider/" + ICON: "insider icon\n",
        # json أوّلًا: يحذف مجلّدًا فيه ملفٌّ من الخطّة
        "patches/52-remove.json": json.dumps([{"action": "remove", "paths": ["src/gone"]}]),
        "patches/00-first.patch": VT._diff(A, PRISTINE[A], "one\nTWO-!!ORG_NAME!!\nthree\n"),
        "patches/10-second.patch": VT._diff(A, "one\nTWO-ExampleOrg\nthree\n", A_COMMON),
        # ما لا يبلغه بناءُ محراب: لو طُبِّق لغيّر KEEP
        "patches/00-update-disable.patch.yet": VT._diff(KEEP, "same\n", "YET\n"),
        "patches/20-disabled.patch.no": VT._diff(KEEP, "same\n", "NO\n"),
        "patches/insider/00-insider.patch": VT._diff(KEEP, "same\n", "INSIDER\n"),
        # رقعةُ user تعتمد على ما أضافته رقعةُ النظام، وتلك على ما أضافته العامّة
        "patches/user/00-user.patch": VT._diff(A, A_OS, A_COMMON + "user-done\n"),
        # رقعةُ التحزيم (مجلّدٌ تحت النظام) لا يطبّقها prepare_vscode.sh — وهنا تمسّ ملفًّا خارج الخطّة
        "patches/linux/client/00-deep.patch": VT._diff("src/other.ts", "q\n", "DEEP\n"),
    }
    for o in VT.OSES:
        files[f"patches/{o}/00-{o}.patch"] = (VT._diff(A, A_COMMON, A_OS)
                                             + VT._diff(B, PRISTINE[B], f"alpha\nbeta-{o}\n"))
    files.update(extra or {})
    for rel, text in files.items():
        _write(up, rel, text)
    commit = _commit(up)
    _write(root, "upstream.json", json.dumps({"vscodium": {"tag": "9.9.9", "commit": commit},
                                              "vscode": {"commit": "?"}}))
    return root, up


def pristine(rel):
    return PRISTINE.get(rel)


def raises(fn, needle):
    try:
        fn()
    except VT.VscodiumTreeError as e:
        assert needle in str(e), f"الخطأُ لا يذكر «{needle}»: {e}"
        return
    raise AssertionError(f"لم يُرفض (المنتظَر خطأٌ يذكر «{needle}»)")


CASES = []


def case(fn):
    CASES.append(fn)
    return fn


@case
def order_and_os(tmp):
    """الترتيبُ كلُّه: json ثمّ العامّة ثمّ النظام ثمّ user؛ والحذفُ مجلّدًا؛ وما ليس للبناء لا يُطبَّق."""
    root, up = make_world(tmp)
    for o in VT.OSES:
        t = VT.build_from_upstream(up, root, FILES, pristine, o)
        assert t[A] == A_COMMON + "user-done\n", (o, t[A])
        assert t[B] == f"alpha\nbeta-{o}\n", (o, t[B])
        assert t[GONE] is None, (o, "حذفُ المجلّد لم يقع")
        assert t[KEEP] == "same\n", (o, "طُبِّق ما لا يبلغه البناء: " + repr(t[KEEP]))


@case
def prepare_edits(tmp):
    """النسخُ (‏src/stable لا insider، وLICENSE)، وsed/replace بشروطها ودلالتها، و$(tr)، وundo_telemetry."""
    root, up = make_world(tmp)
    for o in VT.OSES:
        t = VT.build_from_upstream(up, root, FILES, pristine, o)
        assert t[SED] == SED_WANT[o], (o, t[SED])
        assert t[ANN] == 'x = [{"id": "x"}];\n', (o, t[ANN])
        assert t[LIC] == "VSCodium license\n", (o, t[LIC])
        assert t[ICON] == "stable icon\n", (o, t[ICON])


@case
def placeholders_full(tmp):
    """القيمُ التسعُ كما يبنيها build.sh: من urls.json وbuild.sh، وافتراضُ dev/build.sh، وحارسُ الإصدار."""
    root, _up = make_world(tmp)
    want = {"APP_NAME": "VSCodium", "APP_NAME_LC": "vscodium", "ASSETS_REPOSITORY": "VSCodium/vscodium",
            "BINARY_NAME": "codium", "GH_REPO_PATH": "test-org/test-repo", "GLOBAL_DIRNAME": "vscodium",
            "ORG_NAME": "ExampleOrg", "RELEASE_VERSION": VT.RELEASE_VERSION_SENTINEL,
            "TUNNEL_APP_NAME": "codium-tunnel"}
    got = VT.placeholders(root)
    assert got == want, got
    _write(root, "build/build.sh", 'export ORG_NAME="A"\nexport ORG_NAME="B"\n')
    raises(lambda: VT.placeholders(root), "ORG_NAME")
    _write(root, "build/build.sh", 'export ORG_NAME="A"\n')
    _write(root, "urls.json", json.dumps({"repo": "https://gitlab.com/x/y"}))
    raises(lambda: VT.placeholders(root), "GitHub")


@case
def head_not_worktree(tmp):
    """الرُّقَعُ تُقرأ من HEAD: تعديلٌ غيرُ مُودَعٍ في شجرة عمل VSCodium لا يدخل."""
    root, up = make_world(tmp)
    _write(up, "patches/windows/00-windows.patch", VT._diff(B, PRISTINE[B], "alpha\nDIRTY\n"))
    t = VT.build_from_upstream(up, root, FILES, pristine, "windows")
    assert t[B] == "alpha\nbeta-windows\n", t[B]


@case
def pinned_commit_enforced(tmp):
    """‏.upstream على غير الإيداع المثبَّت في upstream.json ⇒ خطأ، لا قياسٌ على رُقَعٍ أخرى."""
    root, up = make_world(tmp)
    _write(root, "upstream.json", json.dumps({"vscodium": {"tag": "9.9.9", "commit": "0" * 40}}))
    raises(lambda: VT.build_from_upstream(up, root, FILES, pristine, "linux"), "الإيداع المثبَّت")


@case
def broken_patch_is_fatal(tmp):
    """رقعةُ VSCodium لا تنطبق على النقيّ ⇒ خطأٌ يسمّيها، لا شجرةٌ ناقصةٌ صامتة."""
    root, up = make_world(tmp, {"patches/30-broken.patch": VT._diff(A, "x\ny\nz\n", "x\nY\nz\n")})
    raises(lambda: VT.build_from_upstream(up, root, FILES, pristine, "linux"), "30-broken.patch")


@case
def unknown_inputs_are_fatal(tmp):
    """ما تغيّر في مُدخلات prepare_vscode.sh غيرِه: عنصرٌ نائبٌ جديد، فعلُ json جديد — خطأ لا شجرةٌ صامتة."""
    # ‏عنصرٌ نائبٌ في utils.sh لا تعرفه placeholders()
    root, up = make_world(os.path.join(tmp, "1"), {"utils.sh": UTILS + '  replace "s|!!NEW_KEY!!|x|g" "$1"\n'})
    raises(lambda: VT.build_from_upstream(up, root, FILES, pristine, "linux"), "NEW_KEY")
    # ‏عنصرٌ نائبٌ في رقعةٍ لا يستبدله أحد
    root, up = make_world(os.path.join(tmp, "2"), {"patches/30-ph.patch": VT._diff(KEEP, PRISTINE[KEEP],
                                                                                 PRISTINE[KEEP] + "!!NEW_KEY!!\n")})
    raises(lambda: VT.build_from_upstream(up, root, FILES, pristine, "linux"), "!!NEW_KEY!!")
    # ‏فعلُ json غيرُ remove
    root, up = make_world(os.path.join(tmp, "3"), {"patches/53-move.json": json.dumps([{"action": "move", "paths": ["x"]}])})
    raises(lambda: VT.build_from_upstream(up, root, FILES, pristine, "linux"), "«move»")
    # ‏إعادةُ تسميةٍ بلا تعديل يراها touched
    assert VT.touched("diff --git a/src/a.ts b/src/z.ts\nrename from src/a.ts\nrename to src/z.ts\n") == [A, "src/z.ts"]
    # ‏…وتُطبَّق: الملفُّ المنقول يغيب عن مساره القديم في الشجرة
    mv = f"diff --git a/{KEEP} b/src/z.ts\nsimilarity index 100%\nrename from {KEEP}\nrename to src/z.ts\n"
    root, up = make_world(os.path.join(tmp, "4"), {"patches/31-move.patch": mv})
    t = VT.build_from_upstream(up, root, FILES, pristine, "linux")
    assert t[KEEP] is None, f"رقعةُ النقل لم تُطبَّق: {t[KEEP]!r}"


@case
def untouched_patch_skipped(tmp):
    """رقعةٌ لا تمسّ ملفًّا من الخطّة لا تُطبَّق (ولا يُسقطها غيابُ ملفّها عن الشجرة المؤقّتة)."""
    root, up = make_world(tmp, {"patches/40-other.patch": VT._diff("src/other.ts", "q\n", "Q\n")})
    t = VT.build_from_upstream(up, root, FILES, pristine, "osx")
    assert t[B] == "alpha\nbeta-osx\n"


@case
def unmodeled_prepare_is_fatal(tmp):
    """سطرٌ في prepare_vscode.sh يمسّ ملفًّا من الخطّة بما لا تحاكيه الشجرة، أو بشرطٍ لا تعرفه ⇒ خطأ."""
    perl = PREPARE.replace("cd ..\n", "perl -pi -e 's/a/b/' src/keep.ts\ncd ..\n")
    root, up = make_world(os.path.join(tmp, "1"), {"prepare_vscode.sh": perl})
    raises(lambda: VT.build_from_upstream(up, root, FILES, pristine, "osx"), "src/keep.ts")
    cond = 'if [[ "${CI_BUILD}" == "no" ]]; then\n  replace \'s|same|X|\' src/keep.ts\nfi\ncd ..\n'
    root, up = make_world(os.path.join(tmp, "2"), {"prepare_vscode.sh": PREPARE.replace("cd ..\n", cond)})
    raises(lambda: VT.build_from_upstream(up, root, FILES, pristine, "windows"), "شرطٍ لا تعرفه")
    tele = TELEMETRY.replace("0\\.0\\.0\\.0", "127\\.0\\.0\\.1")
    root, up = make_world(os.path.join(tmp, "3"), {"undo_telemetry.sh": tele})
    raises(lambda: VT.build_from_upstream(up, root, FILES, pristine, "linux"), "undo_telemetry.sh")
    unknown = 'if [[ "${CI_BUILD}" == "no" ]]; then\n  %s\nfi\n'
    forms = [
        # نسخُ ملفٍّ من الخطّة تحت شرطٍ مجهول (‏LICENSE.txt منها اليوم)
        (PREPARE.replace("cp -f LICENSE vscode/LICENSE.txt\n", unknown % "cp -f LICENSE vscode/LICENSE.txt"), FILES, "LICENSE.txt"),
        # نسخُ الشجرة وundo_telemetry تحت شرطٍ مجهول: لا يذكران ملفًّا، فيُرفضان بذاتهما
        (PREPARE.replace("  cp -rp src/stable/* vscode/\n", "  " + unknown % "cp -rp src/stable/* vscode/"), FILES, "ينسخ شجرةً"),
        (PREPARE.replace("../undo_telemetry.sh\n", unknown % "../undo_telemetry.sh"), FILES, "undo_telemetry تحت شرطٍ"),
        # ‏setpath على ملفّ JSON من الخطّة: لا يكتب ‎.json‎
        (PREPARE.replace("cd ..\n", 'setpath "build/conf" "a" "b"\ncd ..\n'), FILES + ["build/conf.json"], "setpath"),
        # متغيّرُ صَدَفةٍ في الاستبدال، وهدفٌ بنمط
        (PREPARE.replace("cd ..\n", 'replace "s|same|${X}|" src/keep.ts\ncd ..\n'), FILES, "src/keep.ts"),
        (PREPARE.replace("cd ..\n", "sed -i 's|same|X|' src/*.ts\ncd ..\n"), FILES, "نمطٌ أو متغيّر"),
        # بنيةُ if/fi مكسورة: خطأٌ معلَّل لا IndexError — ‏`fi` زائدة، و`if` لا تُغلَق
        (PREPARE.replace("cd ..\n", "fi\ncd ..\n"), FILES, "بلا `if`"),
        (PREPARE.replace("cd ..\n", 'if [[ "${OS_NAME}" == "linux" ]]; then\ncd ..\n'), FILES, "لا تُغلَق"),
        # ‏case وجسمُ الدالّة: شرطٌ مجهول (أيُّ فرعٍ يجري؟ هل تُستدعى؟)
        (PREPARE.replace("cd ..\n", "case \"${CI_BUILD}\" in\n  no)\n    sed -i 's|same|X|' src/keep.ts\n    ;;\nesac\ncd ..\n"),
         FILES, "شرطٍ لا تعرفه"),
        (PREPARE.replace("cd ..\n", "fix() {\n  sed -i 's|same|X|' src/keep.ts\n}\ncd ..\n"), FILES, "src/keep.ts"),
        # هدفٌ متغيّر، ومتغيّرٌ في **النمط** (لا يطابق شيئًا لو قُرئ حرفيًّا)
        (PREPARE.replace("cd ..\n", "sed -i 's|same|X|' ${F}\ncd ..\n"), FILES, "نمطٌ أو متغيّر"),
        (PREPARE.replace("cd ..\n", 'replace "s|${OLD}|X|" src/keep.ts\ncd ..\n'), FILES, "src/keep.ts"),
        # ‏cp إلى ملفٍّ من الخطّة (لا `cp X{,.bak}` المستثنى)
        (PREPARE.replace("cd ..\n", "cp ../x src/keep.ts\ncd ..\n"), FILES, "src/keep.ts"),
        # فحصُ الذِّكر وحدَه، لا الشبكة: أداةٌ لا تعرفها، و`cp` بعد `cd ..` الأخير (الاستثناءُ لـ`cp X{,.bak}` لا لكلّ cp)
        (PREPARE.replace("cd ..\n", "prettier --write src/keep.ts\ncd ..\n"), FILES, "يذكر src/keep.ts"),
        (PREPARE + "cp -f x.ts vscode/src/keep.ts\n", FILES, "يذكر src/keep.ts"),
        # و`//` قبل `cd vscode` تحت شرطٍ مجهول: لا تطابقه الشبكة ولا يُعدّ سطرَ نسخ، فيبقى لفحص الذِّكر
        (PREPARE.replace("cp -f LICENSE vscode/LICENSE.txt\n", unknown % "cp -f LICENSE vscode//LICENSE.txt"), FILES,
         "يذكر LICENSE.txt"),
        # الشبكةُ المغلقة: أداةٌ تكتب في غير أوّل السطر، أو بصيغةٍ لا تُقرأ، أو هدفٌ لا يُقرأ مسارًا واحدًا
        (PREPARE.replace("cd ..\n", "[[ \"${CI_BUILD}\" == x ]] && sed -i 's|same|X|' src/*.ts\ncd ..\n"), FILES, "قد يبلغ src/"),
        (PREPARE.replace("cd ..\n", "find src -name '*.ts' -exec sed -i 's|same|X|' {} +\ncd ..\n"), FILES, "قد يبلغ src/"),
        (PREPARE.replace("cd ..\n", "sed -i 's|same|X|' src/{keep,zz}.ts\ncd ..\n"), FILES, "src/keep.ts"),
        (PREPARE.replace("cd ..\n", "sed -i -E 's|same|X|' src/*.ts\ncd ..\n"), FILES, "قد يبلغ src/"),
        (PREPARE.replace("cd ..\n", "sed -i 's|same|X|' src/keep.ts;\ncd ..\n"), FILES, "src/keep.ts"),
        (PREPARE.replace("cd ..\n", "cp -r ../overrides/* .\ncd ..\n"), FILES, "قد يبلغ"),
        (PREPARE.replace("cd ..\n", "rm -rf src/gone\ncd ..\n"), FILES, "src/gone/x.ts"),
        # ‏cd في وسط السكربت: ما بعده لا تُقرأ مساراتُه
        (PREPARE.replace("cd ..\n", "cd ../other\nsed -i 's|same|X|' keep.ts\ncd ..\n"), FILES, "cd قبله"),
        (PREPARE.replace("cd ..\n", 'echo x > "${F}"\ncd ..\n'), FILES, "قد يبلغ"),
        # ‏`…` في الاستبدال: توسيعٌ لا نعرف قيمتَه
        (PREPARE.replace("cd ..\n", 'replace "s|same|`cat ../f`|" src/keep.ts\ncd ..\n'), FILES, "src/keep.ts"),
        # مصدرُ رُقَعٍ لا تعرفه steps(): رقعةٌ بعينها، أو git apply، أو مجلّدٌ جديد — وحلقةٌ زالت
        (PREPARE.replace("cd ..\n", "apply_patch ../patches/extra/x.patch\ncd ..\n"), FILES, "مصدرٍ لا تعرفه"),
        (PREPARE.replace("cd ..\n", "git apply ../patches/extra/x.patch\ncd ..\n"), FILES, "مصدرٍ لا تعرفه"),
        (PREPARE.replace("cd ..\n", 'for file in ../patches/helper/*.patch; do apply_patch "${file}"; done\ncd ..\n'),
         FILES, "مصدرٍ لا تعرفه"),
        (PREPARE.replace("for file in ../patches/user/*.patch; do", 'for file in ""; do'),
         FILES, "لم يعد يطبّق"),
        # سكربتٌ يُستدعى: لا نرى ما يكتب ⇒ أعمى
        (PREPARE.replace("cd ..\n", "../fix_more.sh\ncd ..\n"), FILES, "سكربتٌ يُستدعى"),
        (PREPARE.replace("cd ..\n", "bash ../x.sh\ncd ..\n"), FILES, "سكربتٌ يُستدعى"),
        # جسمُ دالّةٍ يكتب بنمط، ودالّةٌ تكتب في وسيطها يُفحص سطرُ استدعائها
        (PREPARE.replace("cd ..\n", "fixit() {\n  sed -i 's|same|X|' src/*.ts\n}\nfixit\ncd ..\n"), FILES, "قد يبلغ src/"),
        (PREPARE.replace("cd ..\n", "fixit() {\n  find \"$1\" -name '*.x' -exec sed -i 's|a|b|' {} +\n}\nfixit src/gone\ncd ..\n"),
         FILES, "src/gone/x.ts"),
        # ‏cp قبل `cd vscode` بمساراتٍ تحت vscode/
        (PREPARE.replace("cp -f LICENSE vscode/LICENSE.txt\n", "cp -f LICENSE vscode/LICENSE.txt\ncp -rp src/common/* vscode/\n"),
         FILES, "قد يبلغ"),
        # سكربتٌ في سطرٍ مُزاح (داخل فرع نظام)، وبعد then، وفي $( )، وفي جسم دالّةٍ تُستدعى
        (PREPARE.replace("cd ..\n", 'if [[ "${OS_NAME}" == "windows" ]]; then\n  node build/x.js\nfi\ncd ..\n'),
         FILES, "سكربتٌ يُستدعى"),
        (PREPARE.replace("cd ..\n", 'if [[ -f x ]]; then ./x.sh; fi\ncd ..\n'), FILES, "سكربتٌ يُستدعى"),
        (PREPARE.replace("cd ..\n", 'V=$( node build/v.js )\ncd ..\n'), FILES, "سكربتٌ يُستدعى"),
        (PREPARE.replace("cd ..\n", "fixs() {\n  node build/y.js\n}\nfixs\ncd ..\n"), FILES, "سكربتٌ يُستدعى"),
        (PREPARE.replace("cp -f LICENSE vscode/LICENSE.txt\n", "cp -f LICENSE vscode/LICENSE.txt\n./fix_tree.sh\n"),
         FILES, "سكربتٌ يُستدعى"),
        # رقعةٌ من متغيّرٍ لا حلقة (‏bare): لا مسارَ ../patches/ يُقرأ
        (PREPARE.replace("cd ..\n", 'apply_patch "${EXTRA}"\ncd ..\n'), FILES, "مصدرٍ لا تعرفه"),
        # ‏cp -f إلى مجلّد: لا اسمَ ملفٍّ يُنسخ إليه فلا يُحاكى نسخًا
        (PREPARE.replace("cp -f LICENSE vscode/LICENSE.txt\n", "cp -f LICENSE vscode/LICENSE.txt\ncp -f x.ts vscode/src/\n"),
         FILES, "قد يبلغ src/a.ts: cp -f x.ts vscode/src/"),
        # ‏صيغُ POSIX/GNU في النمط: يقرؤها Python حروفًا
        (PREPARE.replace("cd ..\n", "sed -i 's|same[[:space:]]*|X|' src/keep.ts\ncd ..\n"), FILES, "src/keep.ts"),
        (PREPARE.replace("cd ..\n", "replace 's|\\<same\\>|X|' src/keep.ts\ncd ..\n"), FILES, "src/keep.ts"),
        (PREPARE.replace("cd ..\n", "sed -i 's|[^[:space:]]same|X|' src/keep.ts\ncd ..\n"), FILES, "src/keep.ts"),
        (PREPARE.replace("cd ..\n", "sed -i 's|same|\\U&|' src/keep.ts\ncd ..\n"), FILES, "src/keep.ts"),
        (PREPARE.replace("cd ..\n", "replace 's|\\d+|X|' src/keep.ts\ncd ..\n"), FILES, "src/keep.ts"),
        (PREPARE.replace("cd ..\n", "sed -i 's|same|\\t|' src/keep.ts\ncd ..\n"), FILES, "src/keep.ts"),
        (PREPARE.replace("cd ..\n", "replace 's|\\D+|X|' src/keep.ts\ncd ..\n"), FILES, "src/keep.ts"),
        (PREPARE.replace("cd ..\n", "sed -i 's|[[=s=]]ame|X|' src/keep.ts\ncd ..\n"), FILES, "src/keep.ts"),
        (PREPARE.replace("cd ..\n", "sed -i 's|\\o163ame|X|' src/keep.ts\ncd ..\n"), FILES, "src/keep.ts"),
        # سكربتٌ في مجموعة { …; } (كـ`{ set +x; }` في prepare_vscode.sh) وبمسارٍ مقتبس
        (PREPARE.replace("cd ..\n", "{ ../x.sh; } 2>/dev/null\ncd ..\n"), FILES, "سكربتٌ يُستدعى"),
        (PREPARE.replace("cd ..\n", '"../x.sh" arg\ncd ..\n'), FILES, "سكربتٌ يُستدعى"),
        # ‏cp -f إلى مجلّدٍ بلا `/` في آخره
        (PREPARE.replace("cp -f LICENSE vscode/LICENSE.txt\n", "cp -f LICENSE vscode/LICENSE.txt\ncp -f x.ts vscode/src\n"),
         FILES, "cp -f x.ts vscode/src"),
        # ترتيبُ الحلقات غيرُ ترتيب steps()
        (PREPARE.replace("for file in ../patches/user/*.patch; do", "for file in ../patches/*.json; do", 1)
         .replace("for file in ../patches/*.json; do", "for file in ../patches/user/*.patch; do", 1), FILES, "_PATCH_SOURCE_RANK"),
        # الدوالُّ بصيغها: ‏`function name {` جسمٌ مجهولُ الشرط، و`{` في سطرٍ آخر بنيةٌ لا تُقرأ
        (PREPARE.replace("cd ..\n", "function fix {\n  sed -i 's|same|X|' src/keep.ts\n}\ncd ..\n"), FILES, "src/keep.ts"),
        (PREPARE.replace("cd ..\n", "fix()\n{\n  sed -i 's|same|X|' src/keep.ts\n}\ncd ..\n"), FILES, "دالّةٌ بصيغةٍ"),
    ]
    for i, (text, files, needle) in enumerate(forms, 4):
        root, up = make_world(os.path.join(tmp, str(i)), {"prepare_vscode.sh": text})
        raises(lambda: VT.build_from_upstream(up, root, files, pristine, "windows"), needle)


@case
def conditions_structure(tmp):
    """‏`if …; fi` في سطرٍ واحد لا يفتح إطارًا: ما بعده تحت شرطه الصحيح (هنا: بلا شرط، فيُطبَّق على كلّ نظام)."""
    one = ('if [[ "${OS_NAME}" == "linux" ]]; then\n  if [[ -f x ]]; then echo; fi\nfi\n'
           "sed -i 's|same|X|' src/keep.ts\ncd ..\n")
    root, up = make_world(os.path.join(tmp, "1"), {"prepare_vscode.sh": PREPARE.replace("cd ..\n", one)})
    for o in VT.OSES:
        t = VT.build_from_upstream(up, root, FILES, pristine, o)
        assert t[KEEP] == "X\n", (o, t[KEEP])
    # ‏`else # تعليق` كما يكتبه VSCodium: فرعُ else يجري على غير linux، لا يسقط ولا يُطبَّق مع فرع if
    branch = ('if [[ "${OS_NAME}" == "linux" ]]; then # linux\n  sed -i \'s|same|L|\' src/keep.ts # brand\n'
              "else # others\n  sed -i 's|same|W|' src/keep.ts\nfi # done\ncd ..\n")
    root, up = make_world(os.path.join(tmp, "2"), {"prepare_vscode.sh": PREPARE.replace("cd ..\n", branch)})
    for o in VT.OSES:
        t = VT.build_from_upstream(up, root, FILES, pristine, o)
        assert t[KEEP] == ("L\n" if o == "linux" else "W\n"), (o, t[KEEP])
    # ‏الفاصلُ المهرَّب في ERE (‏replace): يُنزع الخطُّ المائل ويبقى `|` تناوبًا كما في GNU sed
    ere = "replace 's|zz\\|same|X|' src/keep.ts\ncd ..\n"
    root, up = make_world(os.path.join(tmp, "3"), {"prepare_vscode.sh": PREPARE.replace("cd ..\n", ere)})
    t = VT.build_from_upstream(up, root, FILES, pristine, "osx")
    assert t[KEEP] == "X\n", t[KEEP]


@case
def telemetry_condition_and_search(tmp):
    """‏undo_telemetry تحت شرطٍ معروفٍ كاذب لا يجري؛ وسطرُ SEARCH إن تغيّر خطأ."""
    only_osx = PREPARE.replace("../undo_telemetry.sh\n",
                               'if [[ "${OS_NAME}" == "osx" ]]; then\n  ../undo_telemetry.sh\nfi\n')
    root, up = make_world(os.path.join(tmp, "1"), {"prepare_vscode.sh": only_osx})
    t = VT.build_from_upstream(up, root, FILES, pristine, "linux")
    assert "https://a.data.microsoft.com/b" in t[SED], t[SED]
    tele = TELEMETRY.replace("microsoft\\.com\"\n", "example\\.com\"\n", 1)
    assert tele != TELEMETRY
    root, up = make_world(os.path.join(tmp, "2"), {"undo_telemetry.sh": tele})
    raises(lambda: VT.build_from_upstream(up, root, FILES, pristine, "linux"), "SEARCH/REPLACEMENT")


@case
def mixed_patch_partial(tmp):
    """رقعةُ VSCodium تمسّ ملفًّا من الخطّة وملفًّا خارجها: تُطبَّق على الأوّل وحدَه (‏--include)، لا تسقط لغياب الثاني."""
    mixed = VT._diff(KEEP, "same\n", "MIXED\n") + VT._diff("src/notplan.ts", "n\n", "N\n")
    root, up = make_world(tmp, {"patches/15-mixed.patch": mixed})
    t = VT.build_from_upstream(up, root, FILES, pristine, "linux")
    assert t[KEEP] == "MIXED\n", t[KEEP]


@case
def packaging_patch_on_plan_file_is_fatal(tmp):
    """رقعةُ تحزيمٍ (‏patches/<نظام>/<مجلّد>/) تمسّ ملفًّا نقيسه ⇒ خطأ: لا تحاكيها الشجرة."""
    root, up = make_world(tmp, {"patches/linux/client/01-deep.patch": VT._diff(KEEP, "same\n", "DEEP\n")})
    raises(lambda: VT.build_from_upstream(up, root, FILES, pristine, "linux"), "01-deep.patch")


@case
def locale_order_conflict_is_fatal(tmp):
    """رقعتان يختلف ترتيبُهما بين C ولغةٍ أخرى وتمسّان ملفًّا واحدًا ⇒ خطأ: الشجرةُ تتبع لغةَ العدّاء."""
    extra = {"patches/00-ext-git.patch": VT._diff(KEEP, "same\n", "same\nG\n"),
             "patches/00-extension.patch": VT._diff(KEEP, "same\n", "E\nsame\n")}
    root, up = make_world(tmp, extra)
    raises(lambda: VT.build_from_upstream(up, root, FILES, pristine, "windows"), "LC_ALL=C")


@case
def snapshot_roundtrip(tmp):
    """اللقطةُ تعيد الأشجارَ الثلاث كما بُنيت، والفرقُ مقصورٌ على ما تغيّر، والإيداعُ والقيمُ النائبةُ مُلزِمة."""
    root, up = make_world(tmp)
    u = VT.Upstream(up, root)
    trees = {o: VT.build_from_upstream(u, root, FILES, pristine, o) for o in VT.OSES}
    snap = os.path.join(tmp, "snapshot")
    VT.write_snapshot(snap, FILES, pristine, trees, u.commit, VT.placeholders(root))
    for o in VT.OSES:
        assert VT.build_from_snapshot(snap, root, FILES, pristine, o) == trees[o], o
        with open(os.path.join(snap, "vscodium", f"{o}.patch"), encoding="utf-8") as f:
            text = f.read()
        assert f"+++ b/{A}" in text and f"+++ b/{B}" in text and KEEP not in text, text
    assert len({VT.snapshot_inputs(snap, o) for o in VT.OSES}) == 3, "بصماتُ الأنظمة في اللقطة متطابقة"
    with open(os.path.join(snap, "vscodium", "INDEX.json"), encoding="utf-8") as f:
        index = json.load(f)
    assert index["removed"] == {o: [GONE] for o in VT.OSES}, index["removed"]
    _write(root, "urls.json", json.dumps({"repo": "https://github.com/other/name"}))
    raises(lambda: VT.build_from_snapshot(snap, root, FILES, pristine, "linux"), "قيمٍ نائبة")
    _write(root, "urls.json", json.dumps({"repo": "https://github.com/test-org/test-repo"}))
    _write(root, "upstream.json", json.dumps({"vscodium": {"commit": "1" * 40}}))
    raises(lambda: VT.build_from_snapshot(snap, root, FILES, pristine, "linux"), "لا المثبَّت")


@case
def snapshot_unknown_file_is_fatal(tmp):
    """ملفٌّ جديدٌ في الخطّة لم تُسجِّله اللقطة ⇒ خطأ (حدِّث اللقطة)، لا نسخةٌ نقيّةٌ تُقاس كأنّها VSCodium."""
    root, up = make_world(tmp)
    u = VT.Upstream(up, root)
    trees = {o: VT.build_from_upstream(u, root, FILES, pristine, o) for o in VT.OSES}
    snap = os.path.join(tmp, "snapshot")
    VT.write_snapshot(snap, FILES, pristine, trees, u.commit, VT.placeholders(root))
    raises(lambda: VT.build_from_snapshot(snap, root, FILES + ["src/new.ts"], pristine, "windows"), "src/new.ts")


@case
def snapshot_stale_detected(tmp):
    """اللقطةُ غيرُ ما يُبنى اليوم (تغيّرت المحاكاةُ بعدها) ⇒ ‏stale_snapshot يسمّي النظامَ والملفّ؛ والمطابقةُ صامتة."""
    root, up = make_world(tmp)
    u = VT.Upstream(up, root)
    trees = {o: VT.build_from_upstream(u, root, FILES, pristine, o) for o in VT.OSES}
    snap = os.path.join(tmp, "snapshot")
    VT.write_snapshot(snap, FILES, pristine, trees, u.commit, VT.placeholders(root))
    assert VT.stale_snapshot(trees, snap, root, FILES, pristine) == [], "لقطةٌ مطابقةٌ عُدّت قديمة"
    newer = dict(trees, linux=dict(trees["linux"], **{SED: trees["linux"][SED] + "new\n"}))
    got = VT.stale_snapshot(newer, snap, root, FILES, pristine)
    assert len(got) == 1 and got[0][0] == "linux" and SED in got[0][1], got
    # ‏ما يستدعيه L1 بوضع المنبع: مطابقةٌ تعيد الأشجار، ونقيٌّ مودَعٌ غيرُ المنبع يرفع
    assert VT.build_trees_checked(u, root, FILES, pristine, snap, pristine) == trees
    drifted = lambda rel: "edited\n" if rel == B else pristine(rel)  # noqa: E731
    raises(lambda: VT.build_trees_checked(u, root, FILES, pristine, snap, drifted), "VS Code النقيّ")
    gone_upstream = lambda rel: None if rel == B else pristine(rel)  # noqa: E731
    raises(lambda: VT.build_trees_checked(u, root, FILES, gone_upstream, snap, pristine), "VS Code النقيّ")
    # ‏ولقطةٌ لا تُبنى أصلًا (ملفٌّ غيرُ مسجَّل) قِدَمٌ يُسمّى، لا استثناءٌ يُبتلع
    got = VT.stale_snapshot(trees, snap, root, FILES + ["src/new.ts"], pristine)
    assert [o for o, _ in got] == list(VT.OSES) and all("src/new.ts" in why for _, why in got), got


@case
def l1_uses_checked_trees(tmp):
    """‏check_anchors بوضع المنبع يبني الأشجار ويقيس اللقطةَ عليها: لقطةٌ مطابقةٌ تمرّ، ونقيٌّ مودَعٌ منجرفٌ يُرفع."""
    os.environ["MIHRAB_L1_SOURCE"] = "snapshot"     # التحميلُ وحدَه؛ المنبعُ يُحاكى أدناه
    try:
        spec = importlib.util.spec_from_file_location("_mihrab_l1_t", os.path.join(HERE, "check_anchors.py"))
        CA = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(CA)
    finally:
        os.environ.pop("MIHRAB_L1_SOURCE", None)
    root, up = make_world(tmp)
    u = VT.Upstream(up, root)
    trees = {o: VT.build_from_upstream(u, root, FILES, pristine, o) for o in VT.OSES}
    snap = os.path.join(tmp, "snapshot")
    VT.write_snapshot(snap, FILES, pristine, trees, u.commit, VT.placeholders(root))
    for rel in FILES:
        if pristine(rel) is not None:
            _write(snap, rel, pristine(rel))
    CA.VT, CA.ROOT, CA.UPSTREAM_VSCODIUM, CA.SNAPSHOT = VT, root, up, snap
    CA._have_upstream = lambda: True
    CA.all_source_files = lambda: list(FILES)
    CA._git_show = pristine
    CA._vscode_source = lambda rel: (pristine(rel), "upstream")
    CA._TREES.clear()
    assert CA._vscodium_trees() == trees, "لقطةٌ مطابقةٌ لم تُعِد الأشجار"
    _write(snap, B, "drifted\n")
    CA._TREES.clear()
    raises(CA._vscodium_trees, "VS Code النقيّ")


@case
def materialize_full_tree(tmp):
    """‏--materialize: شوكةُ vscode كاملةً بعد prepare_vscode.sh، ومنها ما ليس في الخطّة (undo_telemetry على كلّ ملفّ)."""
    root, up = make_world(tmp)

    def new_fork(name):
        fork = os.path.join(tmp, name)
        for rel, text in PRISTINE.items():
            _write(fork, rel, text)
        _write(fork, "src/other.ts", "fetch('https://x.data.microsoft.com/y')\n")
        return fork, _commit(fork)

    fork, head = new_fork("fork")
    dirty = os.path.join(tmp, "dirty")          # العقدةُ نفسُها (‏clone)، فلا يرفضها فحصُ HEAD قبل فحص التعديل
    _git(tmp, "clone", "-q", fork, dirty)
    with open(os.path.join(root, "upstream.json"), encoding="utf-8") as f:
        pinned = json.load(f)
    pinned["vscode"]["commit"] = head
    _write(root, "upstream.json", json.dumps(pinned))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        assert VT.main(["--materialize", fork, "--os", "linux", "--upstream", up], root=root) == 0
    # ما لا يُحاكى (‏${…} في الاستبدال، setpath) لا يُسقط الشجرةَ الكاملة، بل يُعلَن سطرًا سطرًا
    assert "build/pkg.json" in out.getvalue() and 'setpath "product"' in out.getvalue(), out.getvalue()
    # ‏وتعديلٌ تحت شرطٍ مجهول (‏CI_BUILD) لا يُطبَّق، ويُعلَن — ومثلُه ما لا يُقرأ (‏sed -i.bak، ودمجُ jq)،
    # ‏ورقعةُ التحزيم (‏patches/linux/client/) التي تجري بعد prepare_vscode.sh
    for needle in ("'s|fetch|FETCH|' src/other.ts", "sed -i.bak", "jq -s", "client/00-deep.patch"):
        assert needle in out.getvalue(), (needle, out.getvalue())
    assert _read(fork, A) == A_COMMON + "user-done\n", _read(fork, A)
    assert _read(fork, SED) == SED_WANT["linux"], _read(fork, SED)
    assert _read(fork, GONE) is None and _read(fork, ICON) == "stable icon\n"
    assert _read(fork, "src/other.ts") == "fetch('https://0.0.0.0/y')\n", _read(fork, "src/other.ts")
    # شوكةٌ على العقدة نفسِها وفيها عملٌ غيرُ مودَعٍ (تنطبق عليها الرُّقَعُ لولا الرفض) تُرفض ولا تُمسّ
    _write(dirty, "notes.txt", "عملٌ غيرُ مودَع\n")
    err = io.StringIO()
    with contextlib.redirect_stderr(err):     # ‏❌ المنتظَر لا يظهر في سجلّ جدولٍ ناجح
        assert VT.main(["--materialize", dirty, "--os", "linux", "--upstream", up], root=root) == 1
    assert "غيرُ مودَعة" in err.getvalue(), err.getvalue()
    assert _read(dirty, A) == PRISTINE[A], "طُبِّقت الرُّقَعُ على شوكةٍ معدَّلة"


@case
def range_inventory_from_head(tmp):
    """جردُ شريطَي السطر [THM-01c]: من HEAD لا شجرةِ العمل، بلا الاختبارات وCSS، والمستدعون والذكرُ الذي لا يُقرأ"""
    up = os.path.join(tmp, "vscode")
    whole = "export const D = M.register({ description: 'd', className: 'rangeHighlight', isWholeLine: true });\n"
    files = {
        "src/vs/a/find.ts": whole,
        "src/vs/a/test/find.ts": "const T = M.register({ description: 't', className: 'findScope' });\n",
        "src/vs/a/find.test.ts": "const T = M.register({ description: 't', className: 'findScope' });\n",
        "src/vs/a/find.css": ".monaco-editor .rangeHighlight { color: red; }\n",
        "src/vs/b/scope.ts": "const S = M.register({ description: 's', className: \"findScope\", zIndex: 1 });\n",
        "src/vs/b/caller.ts": "e.highlightRange({ range: r, isWholeLine: false });\n",
        "src/vs/b/caller2.ts": "e.highlightRange({ range: r }); // isWholeLine: false لا يُحسب\n",
        "src/vs/b/mention.ts": "const k = 'findScope';\nconst n = nls.localize('findScope', 'x');\n",
        "src/vs/workbench/services/themes/common/themeCompatibility.ts": "addSettingMapping('rangeHighlight', c);\n",
        "src/vs/workbench/browser/codeeditor.ts": "x.highlightRange(r, isWholeLine);\n",
    }
    for rel, text in files.items():
        _write(up, rel, text)
    _commit(up)
    _write(up, "src/vs/a/find.ts", whole.replace("true", "false"))   # شجرةُ العمل لا تُقرأ
    _write(up, "src/vs/a/new.ts", "M.register({ className: 'findScope' });\n")
    got = VT.range_class_inventory(up)
    want = {"sites": {"src/vs/a/find.ts": [["rangeHighlight", "d", True, False]],
                      "src/vs/b/scope.ts": [["findScope", "s", False, True]]},
            "unparsed": {"src/vs/b/mention.ts": ["1: const k = 'findScope';"]},
            "highlight_range_whole": ["src/vs/b/caller.ts"]}
    assert got == want, got
    assert not VT.range_inventory_differs(want, got) and VT.range_inventory_differs({**want, "unparsed": {}}, got)


def _rmtree(path):
    def onerror(fn, p, _exc):
        os.chmod(p, 0o700)
        fn(p)
    shutil.rmtree(path, onerror=onerror)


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
            _rmtree(tmp)
    print(f"─── {len(CASES) - failed}/{len(CASES)} حالة ───")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
