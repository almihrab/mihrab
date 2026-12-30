# -*- coding: utf-8 -*-
"""[TAR-01] أرشيفُ لينكس المحمول: مالكُ أعضائه المديرُ رقمًا، وكلُّها تحت مجلّدٍ واحد، وصفحةُ التنزيل تقول كيف يُوضع في ‎/opt‎.

لماذا: أوبنتو 24.04 يمنع عزلَ كروميوم بمساحات أسماء المستخدم، فلا يفتح محرابٌ من الأرشيف إلّا و`chrome-sandbox`
ملكٌ للمدير ببتّ setuid (رحلةُ r01 على 24.04 انغلقت عند أوّل تشغيل). والعلاجُ الموثَّق فكُّه بالمدير في ‎/opt‎، وهو
لا يصحّ إلّا إذا حمل الأرشيفُ المديرَ مالكًا (وإلّا صارت الملفّاتُ ملكًا لحساب عدّاء البناء ‎1001‎ على جهاز
المستخدم) وخلا من عضو `./` (وإلّا غيّر مالكَ المجلّد الذي يُفكّ فيه). والأرشيفُ لا يُبنى إلّا في تغليف لينكس بعد
ساعةٍ من البناء، فيُقاس هنا بلا بناء:

  ‏(١) البنية: الدوالُّ الخمس معرَّفةٌ قبل فرع الأرشيف، والفرعُ يؤرشف نسخةً من الشجرة لا `$OUT` ويقيس أنّ
      ‏`$OUT/bin/mihrab` لم يتغيّر، ولا أمرَ `tar` غيرَ الدالّتين فيه.
  ‏(٢) السلوك: الدالّتان تُقتطَعان وتُشغَّلان على شجرةٍ مصغّرة، ويُقرأ الأرشيفُ بـ`tarfile`:
      - كلُّ عضوٍ ‎uid=gid=0‎ بلا اسمِ مالكٍ ولا مجموعة.
      - كلُّ عضوٍ تحت ‎mihrab-linux-x64/‎ [T153] ولا مكرَّر، والأعضاءُ بترتيب البايتات في كلّ مجلّد (المخفيُّ والعربيُّ
        وذو المسافة)، وأهدافُ الروابط الرمزيّة كما هي. و`verify_linux_tar` يرفض ما خرج عن المجلّد، ومجلّدًا غيرَ 755.
      - ‏`chrome-sandbox` ببتّ setuid كما في الشجرة، و`verify_linux_tar` يقبله (على غير ويندوز: ويندوز لا يحمل
        البتّ)؛ ويرفض أرشيفًا بلا البتّ على كلّ نظام.
      - مجلّدٌ مربوطٌ رمزيًّا يُؤرشَف كاملًا، ومجلّدٌ فارغٌ وأرشيفٌ لا يُكتب ⇐ خروجٌ بخطأ.
      - ‏`stage_linux_tar`: فحصُ الحاجز بعد سطر ELECTRON في نسخة `bin/mihrab` وحدَها، وسائرُ النسخة روابطُ
        صلبة، والأصلُ كما كان؛ وسطرٌ غائبٌ أو مكرَّر ورمزٌ باقٍ وصياغةٌ مكسورة ⇐ خروجٌ بخطأ. (سلوكُ الفحص
        نفسِه في `test_tar_sandbox_check.py`.)
      - ‏`readme_linux_tar` و`fix_linux_tar` [T238، T150]: «اقرأني.txt» و«mihrab-sandbox-fix» ‏(755) في أعلى النسخة،
        ورابطٌ صلبٌ هناك لا يُكتب فيه. (سلوكُ الأداة نفسِها في `test_tar_sandbox_fix.py`.)
  ‏(٣) الصفحة: الموقعُ يُبنى، وفي «أوّل تشغيل» صفُّ لينكس واحدٌ فيه أمرُ ‎/opt‎ باسم الأرشيف المنشور، ويُشغَّل
      الأمرُ نفسُه (بلا sudo وفي مجلّدٍ مؤقّت): تثبيتٌ أوّل، وإصدارٌ أحدث يحلّ محلّه، وأرشيفٌ غائبٌ يفشل
      ويُبقي القديم، ومحاولةٌ بعده تنجح. وصفُّ الأرشيف في الجدول يدلّ على الصفّ، وإزالةُ التثبيت تقول كيف يُحذف وكيف يُزال إذنُ
      ‏`mihrab-sandbox-fix` [T150]، وبعد أمرَي ‎/opt‎ في الصفّ أمرُ الأداة.

    python tests/static/test_linux_tar.py
"""
import hashlib
import html as _html
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
PKG = os.path.join(ROOT, "build", "package_assets.sh")
README_TPL = os.path.join(ROOT, "build", "lib", "tar_readme.txt")
SRC = open(PKG, encoding="utf-8").read()

ran = bad = 0


def report(ok, label, detail=""):
    global ran, bad
    ran += 1
    if not ok:
        bad += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok or not detail else " — " + str(detail)))


print("── (١) البنية")
branch = re.search(r'^  if want "linux-\$VSCODE_ARCH-tar"; then\n(.*?)^  fi\n', SRC, re.M | re.S)
report(bool(branch), "فرعُ الأرشيف المحمول حاضر")
body = [l.strip() for l in (branch.group(1) if branch else "").splitlines()
        if l.strip() and not l.strip().startswith("#")]
TAR = '"$DIST/$STEM-linux-$VSCODE_ARCH-tar.tar.gz"'
# ‏النسخةُ في ‎$UP‎ كالشجرة (‏‎$UP/$OUT_NAME‎): ‏`cp -al` لا يربط عبر نظامَي ملفّات. وبصمةُ ‎$OUT/bin/mihrab‎ قبل
# النسخة وبعدها، والخروجُ إن تغيّرت، فالأرشيفُ من النسخة، ثمّ تُحذف.
SEQ = ['TAR_STAGE="$UP/.mihrab-tar-stage"',
       'TAR_CHECK="$UP/.mihrab-tar-sandbox-check.sh"',
       '"$PY_BIN" "$HERE/build/lib/urls.py" render "$HERE/build/lib/tar_sandbox_check.sh" "$TAR_CHECK"',
       'BIN_SHA="$(sha256_of "$OUT/bin/mihrab")"',
       'stage_linux_tar "$OUT" "$TAR_STAGE" "$TAR_CHECK"',
       '[[ "$(sha256_of "$OUT/bin/mihrab")" == "$BIN_SHA" ]] \\',
       'TAR_README="$UP/.mihrab-tar-readme.txt"',
       '"$PY_BIN" "$HERE/build/lib/urls.py" render "$HERE/build/lib/tar_readme.txt" "$TAR_README"',
       'readme_linux_tar "$TAR_README" "$TAR_STAGE" "$STEM-linux-$VSCODE_ARCH-tar.tar.gz"',
       'fix_linux_tar "$HERE/build/lib/tar_sandbox_fix.sh" "$TAR_STAGE" "$HERE/assets/branding/logo/mihrab-mark-color-1024.png"',
       'pack_linux_tar "$TAR_STAGE" ' + TAR + ' "mihrab-linux-$VSCODE_ARCH"',
       "verify_linux_tar " + TAR + ' "mihrab-linux-$VSCODE_ARCH"',
       'rm -rf "$TAR_STAGE" "$TAR_CHECK" "$TAR_README"']
report([l for l in body if l in SEQ] == SEQ,
       "الفرعُ: يصيّر الفحصَ في ‎$UP‎ لا ‎$OUT‎، ويقيس بصمةَ ‎$OUT/bin/mihrab‎، وينسخ في ‎$UP‎، ويقيسها ثانيةً، ثمّ يؤرشف النسخةَ ويتحقّق ويحذفها", body)
after_sha = body[body.index(SEQ[5]) + 1] if SEQ[5] in body else ""
report("exit 1" in after_sha and "[TAR-01]" in after_sha, "وبصمةٌ تغيّرت توقف التغليف (حزمتا deb وrpm تُبنيان من ‎$OUT‎)", after_sha)
report(not [l for l in body if re.match(r"(\S+=\S+\s+)*tar\s", l)], "ولا أمرَ tar آخرَ في الفرع", body)
fns = {}
for name in ("pack_linux_tar", "verify_linux_tar", "stage_linux_tar", "readme_linux_tar", "fix_linux_tar"):
    m = re.search(r'^%s\(\) \{\n.*?^\}\n' % name, SRC, re.M | re.S)
    report(bool(m), name + " تُقتطَع من السكربت")
    if m:
        fns[name] = m
        # ‏`bash -n` يقبل دالّةً معرَّفةً بعد استدعائها، والاقتطاعُ هنا لا يرى موضعها: فلا يظهر الخطأ إلّا في
        # تغليف الإصدار بعد ساعةٍ «command not found».
        report(bool(branch) and m.start() < branch.start(), name + " معرَّفةٌ قبل فرع الأرشيف")
pack_src = fns["pack_linux_tar"].group(0) if "pack_linux_tar" in fns else ""
# ‏بنيةً لا سلوكًا وحدَه: ‏tar في Git Bash لا يجد اسمًا للرقم 0 فيترك الاسمَ فارغًا بلا ‎--numeric-owner‎ أيضًا، فالقياسُ
# في (٢) لا يراه.
code = "\n".join(l.split(" #")[0] for l in pack_src.splitlines() if not l.lstrip().startswith("#"))
report("--owner=0 --group=0 --numeric-owner" in code, "الدالّةُ تُخزِّن المالكَ رقمًا: ‎--owner=0 --group=0 --numeric-owner‎")
report("--mode=go-w" in code, "وتنزع كتابةَ المجموعة والآخرين من كلّ عضو: ‎--mode=go-w‎ (وعلى ويندوز لا تحمل الشجرةُ 664، فهذا قياسُها هناك)")


def _git_bash():
    """bash من Git على ويندوز، لا `System32\\bash.exe` (‏WSL) الذي يسبقه في PATH حين يُشغَّل Python من cmd."""
    if os.name != "nt":
        return shutil.which("bash")
    # ‏git.exe في ‎<Git>\cmd‎ و‎<Git>\mingw64\bin‎، وbash في ‎<Git>\bin‎: يُطلب من كلّ أبٍ لا بعدّ المستويات.
    git = shutil.which("git")
    for base in (pathlib.Path(git).parents if git else []):
        if (base / "bin" / "bash.exe").is_file():
            return str(base / "bin" / "bash.exe")
    b = shutil.which("bash")
    return None if not b or "system32" in b.lower() else b


print("── (٢) السلوك")
TOP = "mihrab-linux-x64"  # المجلّدُ الذي في أعلى الأرشيف [T153]
BASH = _git_bash()
setuid_measured = False
if len(fns) == 5 and BASH:
    tmp = tempfile.mkdtemp(prefix="tar01-")
    try:
        tree = os.path.join(tmp, "VSCode-linux-x64")
        # ‏`LICENSES.chromium.html` من الشجرة الحقيقيّة: ترتيبُ البايتات يضعه قبل `bin`، وNTFS (بلا حالة أحرف) بعد
        # ‏`chrome-sandbox`، وext4 بترتيب البصمة. و`resources/app/` فيه ‎Q a b zz‎ للترتيب تحت الأعلى (‏--sort=name).
        names = ["mihrab", "chrome-sandbox", "bin", "resources", ".hidden", "مجلّد عربيّ", "LICENSES.chromium.html"]
        for d in ("bin", "resources/app", "مجلّد عربيّ"):
            os.makedirs(os.path.join(tree, d))
        for f in ("mihrab", "chrome-sandbox", "bin/mihrab", "resources/app/zz", "resources/app/a",
                  "resources/app/Q", "resources/app/b", ".hidden", "مجلّد عربيّ/ملفّ", "LICENSES.chromium.html"):
            with open(os.path.join(tree, f), "w", encoding="utf-8") as h:
                h.write(f)
        os.chmod(os.path.join(tree, "chrome-sandbox"), 0o4755)
        # ‏664 كما في ‏ms-vscode.js-debug من البناء الحقيقيّ، و646 و666 ومجلّدٌ 775 لتُرى كتابةُ الآخرين وحدَها
        # والمجلّداتُ أيضًا: لا يكتب فيها غيرُ مالكها في الأرشيف. ورابطٌ رمزيّ (‎rwxrwxrwx‎ دائمًا) لا يُعدّ منها.
        os.chmod(os.path.join(tree, "resources", "app", "a"), 0o664)
        os.chmod(os.path.join(tree, "resources", "app", "b"), 0o666)
        os.chmod(os.path.join(tree, "resources", "app", "zz"), 0o646)
        os.chmod(os.path.join(tree, "resources", "app"), 0o775)
        # والرابطُ على لينكس وحدَه: على ويندوز يُنشأ على جهازٍ دون آخر (وضعُ المطوّر)، فيختلف ما يؤرشفه tar في Git Bash.
        has_link = False
        if os.name != "nt":
            os.symlink("./mihrab", os.path.join(tree, "bin", "link"))
            has_link = True
            # ‏[T153] ورابطٌ صلب: هدفُه في الأرشيف اسمُ عضوٍ تحت المجلّد (‏`h` في ‎flags=rh‎)، وإلّا لم يُفكّ.
            os.link(os.path.join(tree, "bin", "mihrab"), os.path.join(tree, "bin", "hard"))

        # مساراتٌ نسبيّةٌ من `tmp`: ‏tar في Git Bash يقرأ `D:/…` في ‎-f‎ مضيفًا بعيدًا (‏`host:path`).
        def sh(call, *args, env=None):
            return subprocess.run([BASH, "-c", "set -euo pipefail\n" + pack_src + fns["verify_linux_tar"].group(0)
                                   + fns["stage_linux_tar"].group(0) + fns["readme_linux_tar"].group(0)
                                   + fns["fix_linux_tar"].group(0)
                                   + call + ' "$@"\n', "t", *args],
                                  cwd=tmp, capture_output=True, text=True, encoding="utf-8", errors="replace",
                                  env=None if env is None else {**os.environ, **env})

        def members_of(rel):
            try:
                with tarfile.open(os.path.join(tmp, rel), "r:gz") as t:
                    return t.getmembers()
            except (OSError, tarfile.TarError) as e:
                report(False, "الأرشيفُ مقروءٌ بـgzip: " + rel, e)
                return []

        os.chmod(tree, 0o775)  # كما يصنعه قناعُ 002: يصير 755 في الأرشيف
        r = sh("pack_linux_tar", "VSCode-linux-x64", "a.tar.gz", TOP)
        report(r.returncode == 0, "الدالّةُ تكتب الأرشيف", (r.stderr or "").strip()[-300:])
        members = members_of("a.tar.gz") if r.returncode == 0 else []
        owners = sorted({(m.uid, m.gid, m.uname, m.gname) for m in members})
        report(members and owners == [(0, 0, "", "")],
               "كلُّ عضوٍ مالكُه ومجموعتُه 0 بلا اسم (‎--owner=0 --group=0 --numeric-owner‎)", owners)
        out = [m.name for m in members if m.name != TOP and not m.name.startswith(TOP + "/")]
        report(members and members[0].name == TOP and members[0].isdir() and not out,
               "‏[T153] كلُّ عضوٍ تحت مجلّدٍ واحدٍ هو أوّلُها: المجلّدُ الذي يُفكّ فيه لا يتغيّر مالكُه ولا يمتلئ", out)
        seen = [m.name[len(TOP) + 1:] for m in members[1:]]
        report(members and len(seen) == len(set(seen)), "لا عضوَ مكرَّر",
               sorted({n for n in seen if seen.count(n) > 1})[:5])
        top = []
        for n in seen:
            if n.split("/")[0] not in top:
                top.append(n.split("/")[0])
        want = sorted(names, key=lambda n: n.encode("utf-8"))
        report(top == want, "أعلى المجلّد هو أعلى الشجرة كلُّه بترتيب البايتات (المخفيُّ والعربيُّ وذو المسافة)",
               f"{top} ≠ {want}")
        inner = [n.rsplit("/", 1)[1] for n in seen if n.startswith("resources/app/")]
        report(inner == ["Q", "a", "b", "zz"], "وما تحت الأعلى بترتيب البايتات أيضًا (‎--sort=name‎)", inner)
        sandbox = next((m for m in members if m.name == TOP + "/chrome-sandbox"), None)
        # ‏setuid على غير ويندوز، و‎ran‎ يزيد بفحصين فلا يختفي القياسُ بصمت إن انقلب الشرط.
        if os.name != "nt":
            setuid_measured = True
            report(sandbox is not None and (sandbox.mode & 0o7777) == 0o4755, "chrome-sandbox ببتّ setuid كما في الشجرة",
                   oct(sandbox.mode) if sandbox else "غائب")
            loose = [(m.name, oct(m.mode)) for m in members if m.mode & 0o022]
            report(members and not loose, "لا عضوَ يكتب فيه غيرُ مالكه، وإن كان في الشجرة 664 و646 و666 و775 (‎--mode=go-w‎)", loose)
            report(has_link and any(m.name == TOP + "/bin/link" and m.issym() and m.linkname == "./mihrab" for m in members),
                   "وفي الشجرة رابطٌ رمزيّ يبلغ الأرشيف وهدفُه كما هو: verify_linux_tar يُقاس عليه",
                   [m.linkname for m in members if m.issym()])
            hard = [m.linkname for m in members if m.islnk()]
            os.makedirs(os.path.join(tmp, "unhard"))
            r = subprocess.run(["tar", "-xzf", "../a.tar.gz"], cwd=os.path.join(tmp, "unhard"), capture_output=True, text=True)
            pair = [os.path.join(tmp, "unhard", TOP, "bin", n) for n in ("mihrab", "hard")]
            report(hard == [TOP + "/bin/hard"] and r.returncode == 0 and os.path.samefile(*pair),
                   "‏[T153] ورابطٌ صلبٌ هدفُه تحت المجلّد، ويُفكّ ملفًّا واحدًا باسمين", (hard, r.stderr[-200:]))
            r = sh("verify_linux_tar", "a.tar.gz", TOP)
            report(r.returncode == 0, "verify_linux_tar يقبل الأرشيف", r.stderr.strip()[-200:])
            # ‏وأرشيفٌ بلا ‎--mode=go-w‎ يُرفض: ‏chrome-sandbox فيه سليم، والعيبُ كتابةُ المجموعة وحدَها (‏a)، والآخرين
            # وحدَهم (‏zz)، والمجلّد (‏resources/app/). ويُسمّى كلٌّ منها، والاسمُ ذو المسافة كاملًا، ولا يُسمّى الرابط.
            os.chmod(os.path.join(tree, "مجلّد عربيّ", "ملفّ"), 0o664)
            os.chmod(tree, 0o755)
            by_hand = lambda out_, who, what: subprocess.run(
                [BASH, "-c", f"tar -C VSCode-linux-x64 --owner={who} --group={who} --numeric-owner "
                 f"--transform='flags=rh;s|^\\.|{TOP}|' -czf {out_} {what}"], cwd=tmp, check=True)
            by_hand("w.tar.gz", 0, "--no-recursion . --recursion ./chrome-sandbox ./resources ./bin './مجلّد عربيّ'")
            os.chmod(os.path.join(tree, "مجلّد عربيّ", "ملفّ"), 0o644)
            # ‏بلغة C صراحةً: بها يطبع tar العربيّةَ رموزًا ثُمانيّة إلّا بـ‎--quoting-style=literal‎، ولغةُ العدّاء
            # ‏(‏C.UTF-8 على CI) تطبعها كما هي فلا يُرى حذفُه [T196].
            r = sh("verify_linux_tar", "w.tar.gz", TOP, env={"LC_ALL": "C"})
            named = r.stderr.split(": ", 1)[-1].split(" [TAR-01]")[0].split("\n")
            want_named = [TOP + "/" + n for n in ("resources/app/", "resources/app/a", "resources/app/zz", "مجلّد عربيّ/ملفّ")]
            report(r.returncode != 0 and "ما يكتب فيه غيرُ مالكه" in r.stderr
                   and all(w in named for w in want_named) and not [n for n in named if n.startswith(TOP + "/bin/link")],
                   "verify_linux_tar يرفض كتابةَ المجموعة وحدَها والآخرين وحدَهم والمجلّد، ويسمّي كلًّا كاملًا، ولا يعدّ الرابط",
                   (named, r.stderr.strip()[-300:]))
            # ‏ونصفُ المالك: بتُّ setuid على عضوٍ يملكه غيرُ root يُرفض (ويندوز يرفضه للبتّ قبل المالك، فهنا وحدَه).
            subprocess.run([BASH, "-c", f"mkdir -p f/{TOP} && chmod 755 f/{TOP} && cp -p VSCode-linux-x64/chrome-sandbox f/{TOP}/ && cd f && "
                            f"tar --owner=0 --group=0 --numeric-owner --no-recursion -cf ../f.tar {TOP} && "
                            f"tar --owner=1001 --group=1001 --numeric-owner -rf ../f.tar {TOP}/chrome-sandbox && gzip ../f.tar"],
                           cwd=tmp, check=True)
            r = sh("verify_linux_tar", "f.tar.gz", TOP)
            report(r.returncode != 0 and "ليس root ببتّ setuid" in r.stderr,
                   "verify_linux_tar يرفض chrome-sandbox ببتّ setuid يملكه غيرُ root", r.stderr.strip()[-200:])
            # ‏[T153] ومجلّدُ الأعلى 700 (قناعٌ ضيّق): من فكّه بالمدير في ‎/opt‎ لا يدخله حسابُه. وعضوٌ خارجَ المجلّد يُسمّى.
            os.chmod(tree, 0o700)
            by_hand("m.tar.gz", 0, ".")
            r = sh("verify_linux_tar", "m.tar.gz", TOP)
            report(r.returncode != 0 and "ليس للمدير 755" in r.stderr, "‏[T153] verify_linux_tar يرفض مجلّدَ أعلى ليس 755", r.stderr.strip()[-200:])
            os.chmod(tree, 0o755)
            by_hand("o.tar.gz", 0, "--no-recursion . ./chrome-sandbox mihrab")
            r = sh("verify_linux_tar", "o.tar.gz", TOP)
            report(r.returncode != 0 and f"ما ليس تحت {TOP}: mihrab " in r.stderr, "‏[T153] ويرفض عضوًا خارجَ المجلّد ويسمّيه", r.stderr.strip()[-200:])
        else:
            print("  ⏭  بتُّ setuid وقبولُ verify_linux_tar يُقاسان على لينكس (CI): ويندوز لا يحمل البتّ")
        os.chmod(os.path.join(tree, "chrome-sandbox"), 0o755)
        r = sh("pack_linux_tar", "VSCode-linux-x64", "b.tar.gz", TOP)
        r2 = sh("verify_linux_tar", "b.tar.gz", TOP) if r.returncode == 0 else r
        report(r.returncode == 0 and r2.returncode != 0 and "ليس root ببتّ setuid" in r2.stderr,
               "verify_linux_tar يرفض chrome-sandbox بلا بتّ setuid", (r.stderr + r2.stderr).strip()[-200:])
        link = os.path.join(tmp, "link")
        try:
            os.symlink(tree, link, target_is_directory=True)
        except OSError:
            link = None
        if link:
            r = sh("pack_linux_tar", "link", "c.tar.gz", TOP)
            got = [m.name[len(TOP) + 1:] for m in members_of("c.tar.gz")[1:]] if r.returncode == 0 else []
            report(sorted(got) == sorted(seen), "مجلّدٌ مربوطٌ رمزيًّا يُؤرشَف كاملًا لا فارغًا (‎find -H‎)",
                   f"{len(got)} من {len(seen)}")
        else:
            print("  ⏭  لا رابطَ رمزيًّا هنا (ويندوز بلا وضع المطوّر): المجلّدُ المربوط يُقاس على لينكس")
        os.makedirs(os.path.join(tmp, "empty"))
        r = sh("pack_linux_tar", "empty", "d.tar.gz", TOP)
        report(r.returncode != 0 and "فارغٌ أو غائب" in r.stderr, "مجلّدٌ فارغ ⇐ خروجٌ بخطأ مسمّى", r.stderr.strip()[-200:])
        r = sh("pack_linux_tar", "VSCode-linux-x64", "g.tar.gz", "a|b")
        report(r.returncode != 0 and "ما لا يدخل --transform" in r.stderr, "‏[T153] واسمُ مجلّدٍ فيه ‎|‎ ⇐ خروجٌ بخطأ قبل tar", r.stderr.strip()[-200:])
        r = sh("pack_linux_tar", "VSCode-linux-x64", "لا-مجلّد/e.tar.gz", TOP)
        report(r.returncode != 0 and "e.tar.gz" in r.stderr, "أرشيفٌ لا يُكتب ⇐ خروجٌ بخطأ يسمّيه",
               (r.returncode, r.stderr.strip()[-200:]))

        # ‏stage_linux_tar: ذيلُ `bin/mihrab` كما يشحنه المنبعُ (‏code.sh وAPPNAME مُصيَّرًا)، والفحصُ بعد سطر ELECTRON.
        def tree_with(name, script, snippet="echo CHECKED\n"):
            os.makedirs(os.path.join(tmp, name, "bin"))
            for rel, text in (("bin/mihrab", script), ("keep", "keep"), (name + ".snip", snippet)):
                with open(os.path.join(tmp, rel if rel.endswith(".snip") else os.path.join(name, rel)), "w",
                          encoding="utf-8", newline="\n") as h:
                    h.write(text)

        def read(rel):
            with open(os.path.join(tmp, rel), encoding="utf-8", newline="") as h:
                return h.read()

        head = '#!/usr/bin/env sh\nVSCODE_PATH="/usr/share/mihrab"\n'
        anchor = 'ELECTRON="$VSCODE_PATH/mihrab"\n'
        tail = 'CLI="$VSCODE_PATH/resources/app/out/cli.js"\nELECTRON_RUN_AS_NODE=1 "$ELECTRON" "$CLI" "$@"\nexit $?\n'
        tree_with("st", head + anchor + tail)
        os.makedirs(os.path.join(tmp, "stage", "junk"))
        r = sh("stage_linux_tar", "st", "stage", "st.snip")
        report(r.returncode == 0, "stage_linux_tar تنسخ الشجرة", r.stderr.strip()[-300:])
        staged = read("stage/bin/mihrab") if r.returncode == 0 else ""
        report(staged == head + anchor + "echo CHECKED\n" + tail, "و`bin/mihrab` في النسخة فيه الفحصُ بعد سطر ELECTRON وحدَه", staged)
        report(read("st/bin/mihrab") == head + anchor + tail, "و`bin/mihrab` في الشجرة كما كان: منه تُبنى deb وrpm")
        ino = lambda rel: os.stat(os.path.join(tmp, rel)).st_ino
        report(r.returncode == 0 and ino("stage/keep") == ino("st/keep") and ino("stage/bin/mihrab") != ino("st/bin/mihrab"),
               "وسائرُ النسخة روابطُ صلبةٌ إلى الشجرة (‎cp -al‎) إلّا `bin/mihrab`: ملفٌّ جديد")
        report(not os.path.exists(os.path.join(tmp, "stage", "junk")), "ونسخةٌ سابقةٌ تُحذف قبلها: لا بقايا في الأرشيف")
        if os.name != "nt":
            report(stat.S_IMODE(os.stat(os.path.join(tmp, "stage", "bin", "mihrab")).st_mode) == 0o755,
                   "و`bin/mihrab` في النسخة ‏755")
            os.chmod(os.path.join(tmp, "st"), 0o700)
            r = sh("stage_linux_tar", "st", "stage", "st.snip")
            report(r.returncode == 0 and stat.S_IMODE(os.stat(os.path.join(tmp, "stage")).st_mode) == 0o755,
                   "‏[T153] والنسخةُ نفسُها ‏755 وإن كانت الشجرةُ 700: هي مجلّدُ الأعلى في الأرشيف", r.stderr.strip()[-200:])
            os.chmod(os.path.join(tmp, "st"), 0o755)
        for name, script, snippet, why, label in (
                ("st2", head + anchor + anchor + tail, "echo CHECKED\n", "مرّةً واحدة", "سطرُ ELECTRON مرّتين ⇐ خروجٌ بخطأ"),
                ("st3", head + "  " + anchor + tail, "echo CHECKED\n", "مرّةً واحدة", "ولا سطرَ ELECTRON في أوّل السطر ⇐ خروجٌ بخطأ"),
                ("st4", head + anchor + tail, "echo @@" + "download_page@@\n", "رمزُ عنوانٍ باقٍ", "ورمزُ عنوانٍ لم يُصيَّر ⇐ خروجٌ بخطأ"),
                ("st5", head + anchor + tail, "if true; then\n", "لا يُقرأ بـsh", "وفحصٌ يكسر صياغةَ sh ⇐ خروجٌ بخطأ")):
            tree_with(name, script, snippet)
            r = sh("stage_linux_tar", name, name + "-stage", name + ".snip")
            report(r.returncode != 0 and why in r.stderr, label, (r.returncode, r.stderr.strip()[-200:]))
        # ‏و`sh -n` هو dash على أوبنتو (عدّاءُ البناء): صياغةٌ تقبلها bash وحدَها تُرفض. وGit Bash ‏sh فيه bash.
        if os.path.realpath(shutil.which("sh") or "").endswith("dash"):
            tree_with("st7", head + anchor + tail, "cat <<< x\n")
            r = sh("stage_linux_tar", "st7", "st7-stage", "st7.snip")
            report(r.returncode != 0 and "لا يُقرأ بـsh" in r.stderr, "وصياغةُ bash وحدَها (‏`<<<`) تُرفض: ‏sh هنا dash",
                   (r.returncode, r.stderr.strip()[-200:]))
        else:
            print("  ⏭  ‏sh هنا ليس dash: صياغةُ bash وحدَها تُقاس على لينكس (CI)")
        # ‏وشجرةٌ هي رابطٌ رمزيّ: النسخةُ مجلّدٌ لا رابط، و`bin/mihrab` في الشجرة يبقى.
        try:
            os.symlink(os.path.join(tmp, "st"), os.path.join(tmp, "st-link"), target_is_directory=True)
        except OSError:
            print("  ⏭  لا رابطَ رمزيًّا هنا (ويندوز بلا وضع المطوّر): الشجرةُ المربوطة تُقاس على لينكس")
        else:
            r = sh("stage_linux_tar", "st-link", "st-link-stage", "st.snip")
            report(r.returncode == 0 and not os.path.islink(os.path.join(tmp, "st-link-stage"))
                   and read("st/bin/mihrab") == head + anchor + tail
                   and read("st-link-stage/bin/mihrab") == head + anchor + "echo CHECKED\n" + tail,
                   "وشجرةٌ هي رابطٌ رمزيّ تُنسخ مجلّدًا، و`bin/mihrab` في الشجرة كما كان", r.stderr.strip()[-200:])
        # ‏والفحصُ الحقيقيُّ مُصيَّرًا كما في الفرع يُقرأ بـsh في موضعه.
        sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
        import urls as _urls
        real = _urls.render(open(os.path.join(ROOT, "build", "lib", "tar_sandbox_check.sh"), encoding="utf-8").read())
        tree_with("st6", head + anchor + tail, real)
        r = sh("stage_linux_tar", "st6", "st6-stage", "st6.snip")
        report(r.returncode == 0 and real in read("st6-stage/bin/mihrab"),
               "وفحصُ build/lib/tar_sandbox_check.sh مُصيَّرًا يُدرَج ويُقرأ بـsh", r.stderr.strip()[-300:])
        # ‏[T238] ‏readme_linux_tar: القالبُ مُصيَّرًا يُكتب «اقرأني.txt» في أعلى النسخة باسم الأرشيف.
        with open(os.path.join(tmp, "rd.txt"), "w", encoding="utf-8", newline="\n") as h:
            h.write(_urls.render(open(README_TPL, encoding="utf-8").read()))
        os.makedirs(os.path.join(tmp, "rd-stage"))
        r = sh("readme_linux_tar", "rd.txt", "rd-stage", "Mihrab-9.9.9-linux-x64-tar.tar.gz")
        got = read("rd-stage/اقرأني.txt") if r.returncode == 0 else ""
        report(r.returncode == 0 and "-xzf Mihrab-9.9.9-linux-x64-tar.tar.gz &&" in got and "{{" not in got
               and "@@" not in got, "‏readme_linux_tar يكتب «اقرأني.txt» في أعلى النسخة باسم الأرشيف", (r.stderr.strip()[-200:], got[:120]))
        if os.name != "nt":
            report(stat.S_IMODE(os.stat(os.path.join(tmp, "rd-stage", "اقرأني.txt")).st_mode) == 0o644,
                   "و«اقرأني.txt» ‏644")
        with open(os.path.join(tmp, "rd2.txt"), "w", encoding="utf-8", newline="\n") as h:
            h.write("{{tar}} {{tarr}}\n")
        os.makedirs(os.path.join(tmp, "rd2-stage"))
        r = sh("readme_linux_tar", "rd2.txt", "rd2-stage", "a.tar.gz")
        report(r.returncode != 0 and "ما لم يُستبدل" in r.stderr, "وقالبٌ بقي فيه ‎{{‎ ⇐ خروجٌ بخطأ", (r.returncode, r.stderr.strip()[-200:]))
        os.makedirs(os.path.join(tmp, "rd4-stage"))
        r = sh("readme_linux_tar", "rd.txt", "rd4-stage", "a|b&c.tar.gz")
        report(r.returncode != 0 and "ما لا يدخل sed" in r.stderr and not os.path.exists(os.path.join(tmp, "rd4-stage", "اقرأني.txt")),
               "واسمُ أرشيفٍ فيه ‎| &‎ ⇐ خروجٌ بخطأ قبل sed", (r.returncode, r.stderr.strip()[-200:]))
        # ‏المرحلةُ روابطُ صلبة إلى ‎$OUT‎: «اقرأني.txt» رابطًا إلى ملفٍّ خارجها لا يُكتب فيه.
        os.makedirs(os.path.join(tmp, "rd3-stage"))
        with open(os.path.join(tmp, "rd3-out.txt"), "w", encoding="utf-8", newline="\n") as h:
            h.write("OUT\n")
        os.link(os.path.join(tmp, "rd3-out.txt"), os.path.join(tmp, "rd3-stage", "اقرأني.txt"))
        r = sh("readme_linux_tar", "rd.txt", "rd3-stage", "a.tar.gz")
        report(r.returncode == 0 and read("rd3-out.txt") == "OUT\n" and "-xzf a.tar.gz" in read("rd3-stage/اقرأني.txt"),
               "و«اقرأني.txt» رابطٌ صلبٌ في المرحلة ⇐ يُستبدل ولا يُكتب في ملف ‎$OUT‎", (r.stderr.strip()[-200:], read("rd3-out.txt")))
        # ‏[T150] ‏fix_linux_tar: الأداةُ في أعلى النسخة ‏755 باسمها في الأرشيف، ورابطٌ صلبٌ هناك لا يُكتب فيه.
        FIX = os.path.join(ROOT, "build", "lib", "tar_sandbox_fix.sh")
        os.makedirs(os.path.join(tmp, "fx-stage"))
        with open(os.path.join(tmp, "fx-out"), "w", encoding="utf-8", newline="\n") as h:
            h.write("OUT\n")
        os.link(os.path.join(tmp, "fx-out"), os.path.join(tmp, "fx-stage", "mihrab-sandbox-fix"))
        # ‏[T152] وبصمةُ chrome-sandbox في النسخة تُكتب في الأداة: لا تعطي بتَّ setuid إلّا له.
        with open(os.path.join(tmp, "fx-stage", "chrome-sandbox"), "wb") as h:
            h.write(b"helper")
        fixed = open(FIX, encoding="utf-8").read().replace("{{helper_sha}}", hashlib.sha256(b"helper").hexdigest())
        # ‏[T926] وأيقونةُ محراب بجانبها، ورابطٌ صلبٌ باسمها كذلك.
        ICON = pathlib.Path(ROOT, "assets", "branding", "logo", "mihrab-mark-color-1024.png")
        os.link(os.path.join(tmp, "fx-out"), os.path.join(tmp, "fx-stage", "mihrab.png"))
        r = sh("fix_linux_tar", pathlib.Path(FIX).as_posix(), "fx-stage", ICON.as_posix())
        report(r.returncode == 0 and read("fx-stage/mihrab-sandbox-fix") == fixed and "{{" not in fixed
               and read("fx-out") == "OUT\n",
               "‏fix_linux_tar ينسخ الأداةَ إلى «mihrab-sandbox-fix» في أعلى النسخة وفيها بصمةُ chrome-sandbox، ورابطٌ صلبٌ هناك لا يُكتب فيه",
               (r.stderr.strip()[-200:], read("fx-out")))
        icon_ = pathlib.Path(tmp, "fx-stage", "mihrab.png")
        report(icon_.is_file() and icon_.read_bytes() == ICON.read_bytes() and "Icon=${1%/*}/mihrab.png" in fixed
               and re.search(r'^ +fix_linux_tar .* "\$HERE/assets/branding/logo/mihrab-mark-color-1024\.png"$', open(PKG, encoding="utf-8").read(), re.M),
               "و«mihrab.png» بجانبها أيقونةَ محراب، وهي التي يذكرها مدخلُ القائمة [T926]")
        if os.name != "nt":
            report(stat.S_IMODE(os.stat(icon_).st_mode) == 0o644 if icon_.is_file() else False, "وصلاحيّةُ الأيقونة ‏644")
        r = sh("fix_linux_tar", pathlib.Path(FIX).as_posix(), "fx-stage", pathlib.Path(ROOT, "assets", "branding", "linux", "mihrab.svg").as_posix())
        report(r.returncode != 0 and "ليست PNG" in r.stderr, "وأيقونةٌ ليست PNG ⇐ خروجٌ بخطأ", (r.returncode, r.stderr.strip()[-200:]))
        if os.name != "nt":
            report(stat.S_IMODE(os.stat(os.path.join(tmp, "fx-stage", "mihrab-sandbox-fix")).st_mode) == 0o755,
                   "و«mihrab-sandbox-fix» ‏755")
        with open(os.path.join(tmp, "fx-bad.sh"), "w", encoding="utf-8", newline="\n") as h:
            h.write("if then\n")
        os.makedirs(os.path.join(tmp, "fx2-stage"))
        r = sh("fix_linux_tar", "fx-bad.sh", "fx2-stage", ICON.as_posix())
        report(r.returncode != 0 and "لا يُقرأ بـsh" in r.stderr and not os.path.exists(os.path.join(tmp, "fx2-stage", "mihrab-sandbox-fix")),
               "وأداةٌ لا تُقرأ بـ`sh -n` ⇐ خروجٌ بخطأ قبل النسخ", (r.returncode, r.stderr.strip()[-200:]))
        with open(os.path.join(tmp, "fx-nosha.sh"), "w", encoding="utf-8", newline="\n") as h:
            h.write("true\n")
        r = sh("fix_linux_tar", "fx-nosha.sh", "fx-stage", ICON.as_posix())
        report(r.returncode != 0 and "بصمةُ chrome-sandbox لم تُكتب" in r.stderr, "‏[T152] وأداةٌ بلا موضعِ البصمة ⇐ خروجٌ بخطأ",
               (r.returncode, r.stderr.strip()[-200:]))
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
else:
    report(False, "bash (لا WSL) حاضرٌ والدوالُّ الخمس مقتطَعة: السلوكُ لا يُقاس بدونها", BASH)
# ‏شرطُ التخطّي إن انقلب سكت القياسُ على لينكس نفسِه (يقلّ عددُ الخضراء بفحصين): فيُشترط هنا أنّه جرى.
report(not sys.platform.startswith("linux") or setuid_measured, "على لينكس قِيس بتُّ setuid فعلًا لا تُخطّي")

print("── (٣) الصفحة")
rel = json.load(open(os.path.join(ROOT, "site", "data", "releases.json"), encoding="utf-8"))
tar_file = next((a["file"] for a in rel.get("assets", []) if a.get("id") == "linux-x64-tar"), None)
report(bool(tar_file), "الإصدارُ المنشور فيه أرشيفُ linux-x64-tar", tar_file)
app = json.load(open(os.path.join(ROOT, "product-overrides", "product.json"), encoding="utf-8"))["applicationName"]
with tempfile.TemporaryDirectory() as out:
    env = dict(os.environ, MIHRAB_SITE_OUT=out, PYTHONIOENCODING="utf-8")
    r = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "site", "build.py")], cwd=ROOT, env=env,
                       capture_output=True, text=True, encoding="utf-8", errors="replace")
    report(r.returncode == 0, "الموقعُ يُبنى", (r.stdout + r.stderr).strip()[-300:])
    page = os.path.join(out, "download", "index.html")
    text = open(page, encoding="utf-8").read() if os.path.isfile(page) else ""
    # ‏site.js يمسح القائمةَ ويعيد رسمه من المانيفست عند فتح الصفحة، فما يراه الزائرُ ما يرسمه هو: يُشغَّل
    # المنشورُ نفسُه في صندوق `tests/docs/dl_sandbox.js` (وكيلُ مستخدمٍ لكلّ نظام) وتُجمع روابطُ `dl-note`.
    node = shutil.which("node")
    sb = {}
    if node and text:
        r = subprocess.run([node, os.path.join(ROOT, "tests", "docs", "dl_sandbox.js"),
                            os.path.join(out, "assets", "site.js"), page, os.path.join(out, "dl", "releases.json")],
                           capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=60)
        try:
            sb = json.loads(r.stdout)
        except ValueError:
            sb = {"errors": [(r.stdout + r.stderr)[-300:]]}
first = re.search(r'<section class="section dl-first-run">(.*?)</section>', text, re.S)
rows = re.findall(r'<details class="dl-os"(?: id="([^"]*)")?><summary>لينكس</summary><div>(.*?)</div></details>', first.group(1) if first else "", re.S)
report(len(rows) == 1 and rows[0][0] == "first-run-linux",
       "في «أوّل تشغيل» مطويّةُ لينكس واحدةٌ معرَّفُها first-run-linux", [r[0] for r in rows])
cell = _html.unescape(rows[0][1]) if rows else ""
# ‏[T154] كلُّ سطرٍ في `span.cmd-line` و‎\n‎ بينها: النصُّ بلا الوسوم هو ما يُنسخ.
pres_html = re.findall(r'<pre><code dir="ltr">(.*?)</code></pre>', cell, re.S)
pres = [re.sub(r"</?span[^>]*>", "", p) for p in pres_html]
report(bool(pres_html) and all(re.fullmatch(r'(<span class="cmd-line">[^<\n]*</span>\n)*<span class="cmd-line">[^<\n]*</span>', p)
                               for p in pres_html),
       "‏[T154] كلُّ سطرٍ من الأمرين في span.cmd-line، و‎\\n‎ بين الأسطر لا داخلها (النسخُ بلا سطرٍ فارغ)", pres_html[:1])
steps = re.findall(r"<li>(.*?)</li>", re.search(r'<ol class="dl-steps">(.*?)</ol>', cell, re.S).group(1), re.S) if '<ol class="dl-steps">' in cell else []
report(len(steps) == 4 and "بصمة الأرشيف" in steps[0] and "التنزيلات" in steps[1] and "<pre>" in steps[2] and "يعود سطرُ الكتابة" in steps[2]
       and "<pre>" in steps[3], "‏[T154] الخطواتُ مرقّمة: البصمة، فالتنزيلات، فالأمرُ ويعود بعده سطرُ الكتابة، فالتشغيل", [s[:40] for s in steps])
# ‏[T926] الأمرُ يحذف ‎/opt/mihrab‎ كلَّه: ملفٌّ وضعه المستخدمُ فيه يضيع، فيُقال له قبل الأمر لا بعده.
report(len(steps) == 4 and re.search(r"/opt/mihrab</code> <b>فانقلها [^<]*قبل الأمر</b>: يُحذف المجلّدُ كلُّه", steps[1]) is not None,
       "‏[T926] والخطوةُ التي قبل الأمر تطلب نقلَ ملفّات المستخدم من ‎/opt/mihrab‎ وتقول إنّه يُحذف", steps[1:2])
report(cell.startswith("<p><b>الأسهل:</b>") and bool(re.search(r"ممّا يلي\.</p>\s*<p>أمّا الأرشيفُ", cell)),
       "‏[T154] «الأسهل» فقرةٌ وحدَها قبل فقرة الأرشيف: بينهما هامشُ الفقرة لا التصاق", cell[:80])
_css = open(os.path.join(ROOT, "site", "assets", "mihrab-docs.css"), encoding="utf-8").read()
_rule = re.search(r"\.cmd-line\s*\{([^}]*)\}", _css)
report(bool(_rule) and re.search(r"display:\s*inline-block", _rule.group(1)) and re.search(r"padding-inline-start:\s*4ch", _rule.group(1))
       and re.search(r"text-indent:\s*-4ch", _rule.group(1)),
       "‏[T154] و.cmd-line في mihrab-docs.css صندوقٌ سطريٌّ بإزاحةٍ معلّقة (‏4ch و‎-4ch‎): ما يلتفّ يبدأ تحت أوّل سطره", _rule and _rule.group(1))
install = ("cd \"$(xdg-user-dir DOWNLOAD)\" &&\n"
           "sudo rm -rf /opt/mihrab.new &&\n"
           "sudo mkdir -m 755 /opt/mihrab.new &&\n"
           "sudo tar --no-same-owner -C /opt/mihrab.new \\\n"
           "  --transform='s|^mihrab-linux-[^/]*|.|' \\\n"
           f"  -xzf {tar_file} &&\n"
           "sudo rm -rf /opt/mihrab && sudo mv /opt/mihrab.new /opt/mihrab")
report(pres[:1] == [install],
       "أمرُ الوضع في ‎/opt‎ باسم الأرشيف المنشور: مؤقّتٌ يُنظَّف ثمّ يحلّ محلّ القديم، و‎-m 755‎ للمؤقّت، و‎--no-same-owner‎ للأرشيفات القديمة، و‎--transform‎ يُسقط مجلّدَ الأعلى [T153]",
       pres[:1])
report(pres[1:2] == [f"/opt/mihrab/bin/{app}"], f"وأمرُ التشغيل /opt/mihrab/bin/{app} (‏applicationName)", pres[1:2])
# ‏[T150] ثمّ أمرُ الأداة في المجلّد نفسِه، ثمّ أمرُ الإصدار الأحدث فوقه [T153] (أمرُ إزالتها في «إزالة التثبيت»).
UPDATE = 'tar --strip-components=1 -xzf "$(xdg-user-dir DOWNLOAD)/NEW-ARCHIVE.tar.gz"'
report(pres[2:] == ["./mihrab-sandbox-fix", UPDATE], "وبعده أمرُ ‎./mihrab-sandbox-fix‎ للإبقاء حيث فُكّ، ثمّ أمرُ الإصدار الأحدث في المجلّد نفسِه", pres[2:])
# ‏[T238] و«اقرأني.txt» في الأرشيف يحمل الأمرَين نفسَيهما: أمرُ الصفحة بإزاحة سطرين وباسم الأرشيف مكانَ ‎{{tar}}‎.
tpl = open(README_TPL, encoding="utf-8").read().replace("{{tar}}", tar_file or "")
report(bool(pres) and "\n".join("  " + l for l in pres[0].split("\n")) + "\n" in tpl
       and f"\n  /opt/mihrab/bin/{app}\n" in tpl and "@@" + "download_page@@#first-run-linux" in tpl,
       "و«اقرأني.txt» (‏build/lib/tar_readme.txt) فيه أمرُ الصفحة نفسُه وأمرُ التشغيل والرابطُ إلى صفّ لينكس", tpl[:200])
# ‏[T150] وأمرا الأداة سطرًا بإزاحة سطرين ثمّ في الجملة، بالعربيّة والإنجليزيّة.
report(tpl.count("\n  ./mihrab-sandbox-fix\n") == 2 and tpl.count("\n  ./mihrab-sandbox-fix --remove\n") == 2,
       "و«اقرأني.txt» فيه أمرُ ‎./mihrab-sandbox-fix‎ سطرًا، وأمرُ ‎--remove‎ بالعربيّة والإنجليزيّة")
# الأمرُ يحذف ‎/opt/mihrab‎ كلَّه: فالتنبيهُ إلى نقل ملفّات المستخدم قبل الأمر في كلّ لغة، والأمرُ مرّةٌ واحدةٌ في قسم العربيّة.
_ar, _, _en = (re.sub(r"\s+", " ", x) for x in tpl.partition("\nMihrab — portable archive for Linux\n"))
report(re.search(r"داخل /opt/mihrab فانقلها [^.]*قبل الأمر: يُحذف المجلّدُ كلُّه.*sudo rm -rf /opt/mihrab &&", _ar) is not None,
       "و«اقرأني.txt» يطلب بالعربيّة نقلَ ملفّات المستخدم من ‎/opt/mihrab‎ قبل الأمر الذي يحذفه", _ar[:200])
report(re.search(r"files of your own in /opt/mihrab, move them [^.]*: it deletes that whole folder.*Then paste the command", _en) is not None,
       "و«اقرأني.txt» يطلب بالإنجليزيّة نقلَ ملفّات المستخدم من ‎/opt/mihrab‎ قبل الأمر الذي يحذفه", _en[:200])
report(tpl.count("\n  " + UPDATE + "\n") == 2, "‏[T153] وأمرُ الإصدار الأحدث كذلك، كما في الصفحة")
report(text.count("sudo mkdir -m 755 /opt/mihrab.new") == 1, "والأمرُ في الصفحة مرّةً واحدة")
report("24.04" in cell and ".deb" in cell and ".rpm" in cell and "chrome-sandbox" in cell and "لا حاجز" not in cell,
       "ويسمّي أوبنتو 24.04 وchrome-sandbox ويقدّم deb وrpm، ولا يقول «لا حاجز»", cell[:200])
dl_row = re.search(r'<li><div class="file"><b>لينكس x64</b>.*?</li>', text, re.S)
site_json = json.load(open(os.path.join(ROOT, "site", "data", "site.json"), encoding="utf-8"))
note = next((p.get("note") for p in site_json["platforms"] if p["id"] == "linux-x64-tar"), None)
report(bool(dl_row) and f'<a class="dl-note" href="#first-run-linux">{_html.escape(note or "")}</a>' in dl_row.group(0)
       and text.count('class="dl-note"') == 1,
       "صفُّ الأرشيف وحدَه في القائمة المخبوزة يدلّ على #first-run-linux", dl_row.group(0)[:200] if dl_row else "غائب")
report(sb.get("runs") and not sb.get("errors") and sb.get("notes") == [
           {"label": "لينكس x64", "href": "#first-run-linux", "text": note}],
       "وsite.js يرسم الدلالةَ نفسَها على صفّ الأرشيف وحدَه حين يعيد رسم القائمة", sb or "node غائب")
gone = re.search(r'<section class="section dl-uninstall">(.*?)</section>', text, re.S)
report(bool(gone) and '<pre><code dir="ltr">sudo rm -r /opt/mihrab</code></pre>' in gone.group(1), "وإزالةُ التثبيت تقول كيف يُحذف ما في ‎/opt‎ بالمدير")
# ‏[T150] وما أبقته الأداةُ حيث فُكّ: أمرُ إزالة إذنها سطرًا في ‎<pre>‎.
report(bool(gone) and '<pre><code dir="ltr"><span class="cmd-line">./mihrab-sandbox-fix --remove</span></code></pre>' in gone.group(1),
       "وتقول كيف يُزال إذنُ ‎mihrab-sandbox-fix‎ قبل حذف المجلّد")
report(bool(gone) and '<span class="cmd-line">./mihrab-sandbox-fix --list</span>\n<span class="cmd-line">./mihrab-sandbox-fix --remove &quot;/المسار/القديم/mihrab&quot;</span>' in gone.group(1),
       "وبعد حذف المجلّد: ‎--list‎ ثمّ ‎--remove‎ بمسارٍ بين علامتَي تنصيص")

# ‏الأمرُ **الذي في الصفحة** يُشغَّل، طابق المنتظَرَ أم لا (فيُرى ما يفعله الخطأ لا نصُّه وحده): ‏sudo محذوف،
# و‎/opt‎ مجلّدٌ مؤقّت، والتنزيلاتُ مجلّدٌ آخر.
if BASH and pres and len(fns) == 5:
    tmp = tempfile.mkdtemp(prefix="tar01-opt-")
    try:
        posix = pathlib.Path(tmp).as_posix()
        script = (pres[0].replace("sudo ", "").replace("/opt/", posix + "/opt/")
                  .replace('"$(xdg-user-dir DOWNLOAD)"', '"' + posix + '/dl"'))
        # ‏ولا يُشغَّل إلّا ما مساراتُه كلُّها تحت المجلّد المؤقّت: نصُّ الصفحة يتغيّر (وطفراتُها تُزرع فيه)، وزلّةُ
        # حرفٍ (‎/opt /mihrab.new‎) كانت تحذف ‎/opt‎ على الجهاز الذي يشغّل الاختبار (قِيس في حاوية: حُذف ما يملكه).
        rest = re.sub(re.escape(posix) + r"/(?:opt/mihrab(?:\.new)?|dl)(?![\w./-])", "", script)
        # ‏[T153] ونمطُ ‎--transform‎ نصٌّ لا مسار: يُستثنى بنصّه وحدَه، فما تغيّر فيه يوقف التشغيل.
        rest = rest.replace("--transform='s|^mihrab-linux-[^/]*|.|'", "")
        # و`sudo`/`pkexec` باقيان بغير «sudo » يرفعان الأمرَ، و`cd` بلا مجلّدٍ ينقله إلى المجلّد الشخصيّ.
        unsafe = sorted(set(re.findall(r"[/~$`]|\.\.|\bsudo\b|\bpkexec\b|\bcd\s*(?:&&|;|$)", rest, re.M)))
        report(not unsafe, "أمرُ الصفحة لا يلمس إلّا ‎/opt/mihrab‎ و‎/opt/mihrab.new‎ والتنزيلات", (unsafe, script))
        os.makedirs(os.path.join(tmp, "opt"))
        os.makedirs(os.path.join(tmp, "dl"))

        def put(version, old=None):
            tree = os.path.join(tmp, "tree")
            shutil.rmtree(tree, ignore_errors=True)
            os.makedirs(os.path.join(tree, "bin"))
            with open(os.path.join(tree, "bin", app), "w", encoding="utf-8") as h:
                h.write(version)
            # ‏و`old` ما بُني قبل [T153] بلا مجلّد: ‏`.` المنشورُ إلى 1.143.18359 (أعضاؤه `./…`)، و`bin` المنشورُ 1.143.18660 (بلا `./`).
            how = 'tar -C tree -czf "dl/$1" ' + old if old else 'pack_linux_tar tree "dl/$1" ' + TOP
            subprocess.run([BASH, "-c", pack_src + how + "\n", "t", tar_file], cwd=tmp, check=True)

        # و‎HOME‎ مجلّدٌ مؤقّتٌ أيضًا: ما يفلت من الحاجز إلى المجلّد الشخصيّ (‏`cd` وحده، ‏`~`) يبقى هنا.
        os.makedirs(os.path.join(tmp, "home"))
        home_env = dict(os.environ, HOME=os.path.join(tmp, "home"), XDG_CONFIG_HOME=os.path.join(tmp, "home", ".config"))

        # ‏بقناع 000: أذوناتُ المجلّد من الأمر لا من الجلسة. على عدّاء 24.04 صار 777 بلا `-m` من ACL افتراضيٍّ
        # على ‎/opt‎، وقناعُ 000 يُخرجه 777 مثلَه، فيقيس الشيءَ نفسَه بلا ACL.
        def install_now():
            return subprocess.run([BASH, "-c", "umask 000\n" + script], cwd=tmp, env=home_env, capture_output=True, text=True,
                                  encoding="utf-8", errors="replace")

        def installed():
            p = os.path.join(tmp, "opt", "mihrab", "bin", app)
            return open(p, encoding="utf-8").read() if os.path.isfile(p) else None

        if not unsafe:
            top_of = lambda: sorted(os.listdir(os.path.join(tmp, "opt", "mihrab"))) if os.path.isdir(os.path.join(tmp, "opt", "mihrab")) else None
            for old, label in ((".", "المنشورُ إلى 1.143.18359 (‏`./…`)"), ("bin", "المنشورُ 1.143.18660 (بلا `./`)")):
                put("v0", old=old)
                r = install_now()
                report(r.returncode == 0 and installed() == "v0" and top_of() == ["bin"],
                       "‏[T153] والأرشيفُ بلا مجلّد يُوضع بالأمر نفسِه: " + label, (r.stderr[-200:], top_of()))
                shutil.rmtree(os.path.join(tmp, "opt", "mihrab"), ignore_errors=True)
            put("v1")
            r = install_now()
            report(r.returncode == 0 and installed() == "v1" and top_of() == ["bin"],
                   "التثبيتُ الأوّل يضع الأرشيفَ في ‎/opt/mihrab‎ بلا مجلّد الأعلى", (r.stderr[-200:], top_of()))
            mode_now = lambda: stat.S_IMODE(os.stat(os.path.join(tmp, "opt", "mihrab")).st_mode)
            if os.name != "nt":
                report(mode_now() == 0o755, "و‎/opt/mihrab‎ ‏755 بقناع 000: لا يكتب فيه غيرُ مالكه", oct(mode_now()))
            put("v2")
            r = install_now()
            report(r.returncode == 0 and installed() == "v2" and os.listdir(os.path.join(tmp, "opt")) == ["mihrab"],
                   "والإصدارُ الأحدث يحلّ محلّ القديم بلا بقايا", (r.stderr[-200:], os.listdir(os.path.join(tmp, "opt"))))
            if os.name != "nt":
                report(mode_now() == 0o755, "وبعد التحديث ‏755 أيضًا: الأمرُ يعيد mkdir", oct(mode_now()))
            os.remove(os.path.join(tmp, "dl", tar_file))
            r = install_now()
            report(r.returncode != 0 and installed() == "v2", "وأرشيفٌ غائبٌ يفشل ويُبقي المثبَّتَ كما هو", r.returncode)
            # ‏[T153] وأمرُ الإصدار الأحدث في مجلّد المستخدم: من داخله، فيحلّ في المسار نفسِه (وإذنُ الأداة لمسار).
            put("v4")
            for name in (TOP, "محرابي"):  # وباسمٍ غيّره صاحبُه
                up = os.path.join(tmp, "user")
                shutil.rmtree(up, ignore_errors=True)
                os.makedirs(os.path.join(up, name, "bin"))
                upd = UPDATE.replace('"$(xdg-user-dir DOWNLOAD)/NEW-ARCHIVE.tar.gz"', "../../dl/" + tar_file)
                r = subprocess.run([BASH, "-c", upd], cwd=os.path.join(up, name), env=home_env, capture_output=True, text=True, encoding="utf-8", errors="replace")
                f = os.path.join(up, name, "bin", app)
                report(r.returncode == 0 and os.path.isfile(f) and open(f, encoding="utf-8").read() == "v4"
                       and os.listdir(up) == [name] and os.listdir(os.path.join(up, name)) == ["bin"],
                       "‏[T153] وأمرُ الإصدار الأحدث من داخل المجلّد يضعه فيه (‏%s)" % name, (r.stderr[-200:], os.listdir(up)))
            put("v3")
            r = install_now()
            report(r.returncode == 0 and installed() == "v3", "ومحاولةٌ بعد الفشل تنجح: لا مجلّدَ مؤقّتٌ يعترضها",
                   r.stderr[-200:])
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
else:
    report(False, "أمرُ الصفحة يُشغَّل: يلزمه bash وأمرٌ في الصفحة")

print(f"\n{ran - bad}/{ran}")
sys.exit(1 if bad else 0)
