# -*- coding: utf-8 -*-
"""[UPD-06] ‏`inno_updater` من VSCodium بنسخةٍ وبصمةٍ مثبَّتتين، لـx64 **وarm64**، قبل مهمّة gulp.

لماذا: نسخةُ المنبع (0.26.0) تعدّ غيابَ `new_Mihrab.exe` خطأً وتنتظر من يغلق رسالتها، فلا يتمّ تحديثُ arm64
(كشفه الاختبارُ الحيّ [UPD-05] على عدّاء arm64). والتغليفُ لا يُرى إلّا في بناءٍ بعد ساعة، والعطبُ لا يُرى إلّا
في تحديثٍ حقيقيّ على جهاز arm64 — فيُقاس هنا بلا بناءٍ ولا شبكة:

  ‏(١) البنية: ‏`install_inno_updater` يُنادى داخل فرع المثبِّت ‏(x64 **أو** arm64) قبل مهمّة gulp التي تنسخ الأداة،
      ولا شرطَ معماريّةٍ يحصره في واحدة؛ والبصمةُ 64 خانةً ستّ عشريّة، والرابطُ يحمل النسخةَ من متغيّرها.
  ‏(٢) السلوك: الدالّةُ تُقتطَع من السكربت وتُشغَّل بـcurl وهميّ:
      - الملفُّ حاضرٌ ببصمته ⇐ لا تنزيل.
      - تنزيلٌ ببصمةٍ مطابقة ⇐ الملفُّ في موضعه، ولا ‎.part‎ باقٍ.
      - بصمةٌ لا تطابق ⇐ خروجٌ بخطأ، والملفُّ القديمُ لم يُمسّ، ولا ‎.part‎.
      - curl فشل ⇐ خروجٌ بخطأ، والملفُّ القديمُ لم يُمسّ.

    python tests/static/test_inno_updater.py
"""
import hashlib
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
PKG = os.path.join(ROOT, "build", "package_assets.sh")
SRC = open(PKG, encoding="utf-8").read()

ran = bad = 0


def report(ok, label, detail=""):
    global ran, bad
    ran += 1
    if not ok:
        bad += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok or not detail else " — " + str(detail)))


print("── (١) البنية")
m = re.search(r'^  if want win-x64-setup \|\| want win-arm64-setup; then\n(.*?)^  fi\n', SRC, re.M | re.S)
report(bool(m), "فرعُ أداة التحديث لمثبِّتَي x64 وarm64 حاضر")
block = m.group(1) if m else ""
lines = [l.strip() for l in block.splitlines() if l.strip() and not l.strip().startswith("#")]
report(lines[:2] == ["install_inno_updater", 'gulp_task "vscode-win32-$VSCODE_ARCH-inno-updater"'],
       "install_inno_updater يُنادى قبل مهمّة gulp التي تنسخ الأداة", lines)
report("VSCODE_ARCH ==" not in block and '"x64"' not in block and "arm64\"" not in block,
       "لا شرطَ معماريّةٍ يحصر الأداةَ في واحدة", block.strip())
ver = re.search(r'^INNO_UPDATER_VERSION="([0-9.]+)"$', SRC, re.M)
sha = re.search(r'^INNO_UPDATER_SHA256="([0-9a-f]+)"$', SRC, re.M)
report(bool(ver), "النسخةُ مثبَّتة", ver.group(1) if ver else "")
report(bool(sha) and len(sha.group(1)) == 64, "البصمةُ 64 خانةً ستّ عشريّة", sha.group(1) if sha else "")
report("/releases/download/v$INNO_UPDATER_VERSION/inno_updater.exe" in SRC, "الرابطُ يحمل النسخةَ من متغيّرها")
fn = re.search(r'^INNO_UPDATER_VERSION=.*?^install_inno_updater\(\) \{\n.*?^\}\n', SRC, re.M | re.S)
report(bool(fn), "الدالّةُ تُقتطَع من السكربت")
if not fn:
    print(f"\n{ran - bad}/{ran} ✅")
    sys.exit(1)

def _bash():
    """bash الذي يشغّل السكربتات: على ويندوز bash ‏Git لا ‏WSL (‏System32 يسبقه في PATH من PowerShell)."""
    found = shutil.which("bash")
    if os.name != "nt" or (found and "system32" not in found.lower()):
        return found
    git = shutil.which("git")
    for rel in ((os.pardir, "bin", "bash.exe"), (os.pardir, os.pardir, "bin", "bash.exe")):
        c = os.path.normpath(os.path.join(os.path.dirname(git or ""), *rel))
        if git and os.path.isfile(c):
            return c
    return None


BASH = _bash()
print("── (٢) السلوك بـcurl وهميّ")
if not BASH:
    report(False, "bash ‏(Git على ويندوز) موجود", "لا bash")
    print(f"\n{ran - bad}/{ran} ✅")
    sys.exit(1)
GOOD, EVIL = b"MZ good inno_updater", b"MZ tampered"
GOOD_SHA = hashlib.sha256(GOOD).hexdigest()


def run(mode, present=None):
    """⇐ (خرج، محتوى الوجهة أو None، أبقي .part؟، نودي curl؟)"""
    with tempfile.TemporaryDirectory() as t:
        t = pathlib.Path(t)
        dest = t / "up" / "vscode" / "build" / "win32" / "inno_updater.exe"
        dest.parent.mkdir(parents=True)
        if present is not None:
            dest.write_bytes(present)
        (t / "bin").mkdir()
        fake = t / "bin" / "curl"
        # الوهميّ يكتب ما يُطلب منه في ملفّ -o، أو يفشل؛ ويسجّل أنّه نودي.
        fake.write_text("#!/usr/bin/env bash\n"
                        "echo called >> \"$FAKE_LOG\"\n"
                        "out=''; while [[ $# -gt 0 ]]; do [[ $1 == -o ]] && { out=$2; shift; }; shift; done\n"
                        "case \"$FAKE_MODE\" in fail) printf 'MZ half' > \"$out\"; exit 22 ;; good) printf 'MZ good inno_updater' > \"$out\" ;; "
                        "evil) printf 'MZ tampered' > \"$out\" ;; esac\n", encoding="utf-8", newline="\n")
        fake.chmod(0o755)
        script = t / "s.sh"
        # البصمةُ المثبَّتةُ تُستبدل ببصمة «الجيّد» الوهميّ بعد الاقتطاع: ما يُقاس هو المقارنةُ لا الرقم.
        script.write_text("set -euo pipefail\n" + fn.group(0)
                          + f'INNO_UPDATER_SHA256="{GOOD_SHA}"\ninstall_inno_updater\n', encoding="utf-8", newline="\n")
        env = {**os.environ, "FAKE_MODE": mode, "FAKE_LOG": (t / "log").as_posix(), "UP": (t / "up").as_posix(),
               "PY_BIN": pathlib.Path(sys.executable).as_posix(), "VSCODE_ARCH": "arm64"}
        r = subprocess.run([BASH, "-c", 'chmod +x "$1"/*; PATH="$(cygpath -u "$1" 2>/dev/null || echo "$1"):$PATH"; '
                            'exec bash --noprofile --norc "$2"', "_", (t / "bin").as_posix(), script.as_posix()],
                           env=env, capture_output=True, encoding="utf-8")
        content = dest.read_bytes() if dest.exists() else None
        return (r.returncode, content, pathlib.Path(str(dest) + ".part").exists(), (t / "log").exists(), r.stderr.strip())


def has_warning(err):
    return "ببصمةٍ غيرِ المثبَّتة" in err


code, content, part, called, err = run("good", present=GOOD)
report(code == 0 and not called and content == GOOD and not has_warning(err), "حاضرٌ ببصمته ⇐ لا تنزيل ولا تنبيه", (code, called, err))
code, content, part, called, err = run("good", present=b"MZ upstream 0.26.0")
report(code == 0 and called and content == GOOD and not part and has_warning(err),
       "نسخةٌ ببصمةٍ أخرى حاضرة ⇐ تنبيهٌ مسمّى، وتُنزَّل المثبَّتةُ وتحلّ محلّها", (code, called, part, err))
code, content, part, called, err = run("good")
report(code == 0 and content == GOOD and not part and not has_warning(err), "غائب ⇐ يُنزَّل ويوضع بلا تنبيه، ولا ‎.part‎ باقٍ", (code, part, err))
code, content, part, called, err = run("evil", present=b"MZ upstream 0.26.0")
report(code != 0 and content == b"MZ upstream 0.26.0" and not part and "بصمة" in err,
       "بصمةٌ لا تطابق ⇐ خطأٌ مسمّى، والقديمُ لم يُمسّ، ولا ‎.part‎", (code, content, part, err))
code, content, part, called, err = run("fail", present=b"MZ upstream 0.26.0")
report(code == 22 and called and content == b"MZ upstream 0.26.0" and not part,
       "curl فشل في منتصف النقل ⇐ خروجُه نفسُه، والقديمُ لم يُمسّ، ولا ‎.part‎",
       (code, called, content, err))

print(f"\n{ran - bad}/{ran} ✅")
sys.exit(1 if bad else 0)
