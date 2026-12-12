# -*- coding: utf-8 -*-
"""[BR-05] ‏`ORG_NAME=Mihrab` يبلغ الرُقَعَ ولا يُسقِط مرقِّعًا بعده.

مرقِّعان يقفان في طريقه ولا يُشغَّلان إلّا داخل البناء الكامل، فخطؤهما يظهر بعد ساعة:
  • ‏`patch_dev_build_env.py`: ‏`dev/build.sh` يصدّر `ORG_NAME="VSCodium"` بلا شرط، فيدهس ما
    صدّره build.sh. يُعيد له أدبَ `${VAR:-…}` — هنا يُقاس على نسختَي LF وCRLF، ومرّتين.
  • ‏`patch_win_metadata.py`: رقعةُ VSCodium ‏`59-build-replace-signature` تكتب `!!ORG_NAME!!`
    في `rcedit`. والمرقِّعُ لا يرسو على ذلك السطر بعد [SIGN-03] (يُسقط نداءَ المهمّة كلَّها)، فلا يُسقطه
    اسمٌ فيه أيًّا كان.

    python tests/static/test_org_name.py
"""
import contextlib
import importlib.util
import io
import os
import pathlib
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
BUILD = os.path.join(ROOT, "build")


def _load(name):
    spec = importlib.util.spec_from_file_location("_" + name, os.path.join(BUILD, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


env = _load("patch_dev_build_env")
meta = _load("patch_win_metadata")
bad = ran = 0


def report(ok, label, detail=""):
    global bad, ran
    ran += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok else " — " + detail))
    bad += not ok


def _rw(path, text=None):
    if text is None:
        return io.open(path, encoding="utf-8", newline="").read()
    io.open(path, "w", encoding="utf-8", newline="").write(text)


# ── (١) dev/build.sh: المتغيّران يحترمان البيئة، والباقي لا يُمَسّ ──
DEV = ('export APP_NAME="VSCodium"\n'
       'export GH_REPO_PATH="VSCodium/vscodium"\n'
       'export ORG_NAME="VSCodium"\n'
       'export SHOULD_BUILD="yes"\n'
       'UNAME_ARCH=$( uname -m )\n')
WANT = ('export APP_NAME="VSCodium"\n'
        'export GH_REPO_PATH="${GH_REPO_PATH:-VSCodium/vscodium}"\n'
        'export ORG_NAME="${ORG_NAME:-VSCodium}"\n'
        'export SHOULD_BUILD="yes"\n'
        'UNAME_ARCH="${VSCODE_ARCH:-$( uname -m )}"\n')
for eol in ("\n", "\r\n"):
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "build.sh")
        _rw(p, DEV.replace("\n", eol))
        code1 = env.main(p)
        once = _rw(p)
        code2 = env.main(p)
        twice = _rw(p)
    want = WANT.replace("\n", eol)
    report(code1 == 0 and once == want and code2 == 0 and twice == once,
           "dev/build.sh ‏" + repr(eol) + ": ORG_NAME وGH_REPO_PATH يحترمان البيئة، ومرّةً ثانيةً لا تغيّر",
           f"خرج {code1}/{code2}، والناتج {once!r}")

# والحالةُ التي على القرص فعلًا بعد بناءٍ سابقٍ للإصلاح: GH_REPO_PATH وUNAME_ARCH مُرقَّعان
# وORG_NAME خام. فتخطّي الأوّل لا يجوز أن يقطع الحلقة.
HALF = WANT.replace('export ORG_NAME="${ORG_NAME:-VSCodium}"\n', 'export ORG_NAME="VSCodium"\n')
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "build.sh")
    _rw(p, HALF)
    code = env.main(p)
    got = _rw(p)
report(code == 0 and got == WANT, "dev/build.sh نصفُ مُرقَّع: ORG_NAME يُرقَّع بعد تخطّي GH_REPO_PATH",
       f"خرج {code}، والناتج {got!r}")

# ومرساةٌ غائبةٌ تُفشِل ولا تُتخطّى: `dev/build.sh` بلا `export ORG_NAME` ليس ما قِيس.
with tempfile.TemporaryDirectory() as d:
    p = os.path.join(d, "build.sh")
    _rw(p, DEV.replace('export ORG_NAME="VSCodium"\n', ""))
    # يُلتقَط خطؤه المقصود: سطرُ «❌» في كلّ تشغيلٍ أخضر كان يُرضي أيَّ `expect` يحويه.
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        code = env.main(p)
report(code == 1 and "export ORG_NAME" in err.getvalue(),
       "dev/build.sh بلا `export ORG_NAME`: يُفشِل لا يتخطّى", f"خرج {code}، والرسالة {err.getvalue()!r}")

# ── (٢) patch_win_metadata: ‏gulpfile بعد رقعة 59 بأيّ ORG_NAME — النداءُ يسقط، وسطرُ rcedit لا يُمَسّ ──
RC = ("\t\t\t\t'version-string': {\n"
      "\t\t\t\t\t'CompanyName': '{ORG}',\n"
      "\t\t\t\t\t'LegalCopyright': 'Copyright (C) 2026 {ORG}. All rights reserved',\n"
      "\t\tif (platform === 'win32') {\n"
      "\t\t\tpackageTasks.push(patchWin32DependenciesTask(destinationFolderName));\n"
      "\t\t}\n")
for org in (meta.COMPANY, "VSCodium"):
    for rel in ("build/gulpfile.vscode.ts", "build/gulpfile.reh.ts"):
        edits = next(e for r, _m, e in meta.FILES if r == rel)
        src = RC.replace("{ORG}", org)
        with tempfile.TemporaryDirectory() as root:
            p = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(p))
            _rw(p, src)
            ok = meta._apply(root, rel, meta.MARK, edits)
            out = _rw(p)
        rc_part = src[:src.index("\t\tif (")]
        report(ok and out.startswith(rc_part) and "packageTasks.push(patchWin32" not in out
               and meta._NO_CALL in out,
               f"{rel} بعد رقعة 59 وORG_NAME={org}: النداءُ يسقط وسطرُ rcedit كما هو",
               f"نجح={ok}، والناتج {out!r}")

TOTAL = 4 + 4
if ran != TOTAL:
    print(f"  ❌ شُغِّلت {ran} حالةً لا {TOTAL} — حالةٌ سقطت من الجدول")
    bad += 1
print(f"─── {ran - bad}/{TOTAL} ───")
sys.exit(1 if bad else 0)
