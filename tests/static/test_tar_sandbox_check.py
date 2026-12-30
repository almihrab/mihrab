# -*- coding: utf-8 -*-
"""[TAR-01] فحصُ الحاجز في `bin/mihrab` من أرشيف لينكس (‏build/lib/tar_sandbox_check.sh): متى يقف ومتى يمضي.

لماذا: من فكّ الأرشيفَ بحسابه على أوبنتو 24.04 لا يُفتح له محراب، و`cli.js` يفصله عن الطرفيّة بلا مخرَج فلا يرى
شيئًا. فالفحصُ يقول له لماذا وأين الأمر. وخطؤه في الاتّجاهين مؤذٍ: يقف حيث يُفتح محرابٌ (‏/opt، نواةٌ لا تمنع، ملفُّ
AppArmor) فيحبس من لا علّةَ عنده، أو يمضي حيث لا يُفتح فيعود الصمت. ولا يُقاس على نظامٍ يمنع فعلًا إلّا في الرحلة،
فهنا يُشغَّل الفحصُ المُصيَّرُ نفسُه بـsh (‏dash على لينكس، كما يشغّل `#!/usr/bin/env sh` على أوبنتو)، وملفّاتُ
‏‎/proc/sys‎ والبيتُ في مجلّدٍ مؤقّت، و`stat` و`findmnt` ومحرابٌ مزيَّفةٌ وحدَها في PATH، وتشكو إلى stderr كالحقيقيّة
حين تفشل (فما لا يُسكته الفحصُ يظهر):

  ‏(١) الشروط: كلُّ صفٍّ في الجدول حالةٌ واحدة، ويُقاس الخروجُ ونصُّ الرسالة ونوعُها (AppArmor أو النواة) والرابط،
      وأنّ المُمضى بلا كلمةٍ في stderr. ومنها الوسائطُ وargv.json التي تطفئ الحاجزَ أو لا تبدأ كروميوم.
      ‏[T150] ولمنع AppArmor ولمنع النواة [T152] سطرٌ قبل الرابط: أمرُ ‎mihrab-sandbox-fix‎ بمسار مجلّد محراب، و«أدناه» في سطرَي العلاج،
      إلّا حيث ترفض الأداة.
  ‏(٢) ما يُسأل: ‏`stat` عن `chrome-sandbox` في مجلّد محراب، ومحرابٌ بـ‎ELECTRON_RUN_AS_NODE=1‎ عن ملفّه، ولا يُسأل
      محرابٌ حيث لا يلزم.
  ‏(٣) الأدواتُ الحقيقيّة: صيغةُ `stat` و`findmnt` على لينكس، وشيفرةُ سؤال محراب بـnode تقرأ ما يقرؤه Python
      (وحيث AppArmor يعمل فالجوابُ غيرُ فارغ). ومعها ما يربط الفحصَ بغيره: ‏dataFolderName في product.json،
      وصفُّ `first-run-linux` في الصفحة.

    python tests/static/test_tar_sandbox_check.py
"""
import contextlib
import json
import os
import pathlib
import re
import select
import shutil
import subprocess
import sys
import tempfile
import time

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
import urls  # noqa: E402

SRC = urls.render(open(os.path.join(ROOT, "build", "lib", "tar_sandbox_check.sh"), encoding="utf-8").read())
LINK = urls.get("download_page") + "#first-run-linux"

ran = bad = 0


def report(ok, label, detail=""):
    global ran, bad
    ran += 1
    if not ok:
        bad += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok or not detail else " — " + str(detail)))


def _sh():
    """dash على لينكس (‏sh أوبنتو)، وsh من Git على ويندوز لا WSL."""
    if os.name != "nt":
        return shutil.which("dash") or shutil.which("sh")
    git = shutil.which("git")
    for base in (pathlib.Path(git).parents if git else []):
        for rel in (("usr", "bin", "sh.exe"), ("bin", "sh.exe")):
            if base.joinpath(*rel).is_file():
                return str(base.joinpath(*rel))
    return None


SH = _sh()
if not SH:
    report(False, "sh حاضر (dash على لينكس، وsh من Git على ويندوز)")
    print(f"\n{ran - bad}/{ran}")
    sys.exit(1)
print("sh:", SH)

# في البيت لا ‎/tmp‎ (ومنه مجلّدُ ويندوز المؤقّت في Git Bash): الرسالةُ لا تذكر الأداةَ تحت ‎/tmp‎، ويُقاس ذلك وحدَه أدناه.
tmp = os.path.realpath(tempfile.mkdtemp(prefix=".tar01-check-", dir=os.path.expanduser("~")))
T = pathlib.Path(tmp).as_posix()
FAKE = os.path.join(tmp, "fake")
FAKE_NO_MNT = os.path.join(tmp, "fake-no-findmnt")
FAKE_NOTIFY = os.path.join(tmp, "fake-notify")  # ‏[T238] ومعها notify-send
APP = os.path.join(tmp, "app")
LOG = T + "/calls.log"


def put(path, text, mode=0o755):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as h:
        h.write(text)
    os.chmod(path, mode)


# ‏أدواتٌ بالأوامر المضمَّنة في sh وحدَها: ‏PATH لا يحمل غيرها، فما يطلبه الفحصُ ولم يُزيَّف يفشل هنا لا يمرّ.
# وتشكو إلى stderr حين تفشل كالحقيقيّة: ‏`2>/dev/null` ساقطٌ يُرى في الحالات التي تمضي.
STAT = ('#!/bin/sh\necho "stat $*" >> "%s"\n'
        '[ -n "$FAKE_STAT" ] || { echo "stat: cannot statx: No such file or directory" >&2; exit 1; }\n'
        'printf \'%%s\\n\' "$FAKE_STAT"\n' % LOG)
MNT = '#!/bin/sh\necho "findmnt $*" >> "%s"\nprintf \'%%s\\n\' "$FAKE_MNT"\n' % LOG
ELECTRON = ('#!/bin/sh\necho "electron ELECTRON_RUN_AS_NODE=$ELECTRON_RUN_AS_NODE $1" >> "%s"\n'
            '[ -z "$FAKE_AA_ERR" ] || echo "$FAKE_AA_ERR" >&2\nprintf \'%%s\' "$FAKE_AA"\n' % LOG)
# ‏يسجّل وسائطَه سطرًا لكلّ وسيط ثمّ ينتظر: الفحصُ يرسله إلى الخلفيّة، فخروجُه لا ينتظره. و`sleep` بمساره المطلق:
# ‏PATH لا يحمل غيرَ المزيَّف.
SLEEP = (shutil.which("sleep") or "sleep").replace("\\", "/")
# ينتظر ملفَّ ‎$FAKE_GO‎ (ويضعه الاختبارُ بعد أن يعود الفحص، وإلّا فثماني ثوانٍ) ثمّ يكتب ‎$FAKE_DONE‎: إن وُجد هذا حين
# يعود الفحصُ فقد انتظره. وملفّان لكلّ تشغيل: ما يكتبه مزيَّفُ تشغيلٍ سابقٍ متأخّرًا لا يقع في سجلّ التالي.
# ومع ‎$FAKE_ID‎ يعرف ‎-p‎ و‎-r‎ كما في 0.8 ويطبع ذلك الرقم، وبلا ذلك فهو أقدمُ منهما فيرفضهما بلا إشعار.
NOTIFY = ('#!/bin/sh\nif [ "${7-}" = -p ]; then [ -n "${FAKE_ID-}" ] && [ ${#9} -lt 10 ] || exit 1; echo "$FAKE_ID"; fi\n{ echo "notify-send"; for a in "$@"; do echo "  $a"; done; } >> "%s"\n'
          'i=0; while [ ! -e "$FAKE_GO" ] && [ $i -lt 80 ]; do i=$((i+1)); "%s" 0.1; done\n: > "$FAKE_DONE"\n'
          % (LOG, SLEEP))
_runs = [0]
LIMIT = 20  # ثانيةً لتشغيلٍ واحدٍ للفحص: السليمُ دون الثانية
HOME = os.path.join(tmp, "home")
for d in (FAKE, FAKE_NO_MNT, FAKE_NOTIFY):
    put(os.path.join(d, "stat"), STAT)
for d in (FAKE, FAKE_NOTIFY):
    put(os.path.join(d, "findmnt"), MNT)
put(os.path.join(FAKE_NOTIFY, "notify-send"), NOTIFY)
put(os.path.join(APP, "mihrab"), ELECTRON)
put(os.path.join(APP, "bin", "mihrab"), "")

# ‏الفحصُ كما يُدرَج: بعد `VSCODE_PATH` و`ELECTRON` من code.sh، وملفّاتُ ‎/proc/sys‎ تحت المجلّد المؤقّت.
report(SRC.count("/proc/sys/") == 3 and "@@" not in SRC, "الفحصُ مُصيَّرٌ ويقرأ ثلاثةَ ملفّاتٍ من ‎/proc/sys‎", SRC.count("/proc/sys/"))
SCRIPT = ('VSCODE_PATH="%s/app/bin/.."\nELECTRON="$VSCODE_PATH/mihrab"\n' % T
          + SRC.replace("/proc/sys/", T + "/proc/sys/") + "echo REACHED\n")
# ‏ملفٌّ لا ‎-c‎: سطرُ أوامر ويندوز يقطع النصَّ الطويل فيشكو sh من Git نهايةً بلا علامة تنصيص.
SCRIPT_FILE = os.path.join(tmp, "mihrab")
with open(SCRIPT_FILE, "w", encoding="utf-8", newline="\n") as h:
    h.write(SCRIPT)
SYS = {"restrict": "kernel/apparmor_restrict_unprivileged_userns", "clone": "kernel/unprivileged_userns_clone",
       "maxns": "user/max_user_namespaces"}


def run(sysvals=None, stat_out="", mnt="rw,relatime", aa="unconfined", args=(), helper=True, findmnt=True, skip=None, display="DISPLAY",
        aa_err="", argv=None, portable=None, portable_env=None, notify=False, stderr_tty=False, script=None, session=None):
    shutil.rmtree(os.path.join(tmp, "proc"), ignore_errors=True)
    shutil.rmtree(HOME, ignore_errors=True)
    shutil.rmtree(os.path.join(APP, "data"), ignore_errors=True)
    os.makedirs(HOME)
    if argv is not None:
        put(os.path.join(HOME, ".mihrab", "argv.json"), argv, 0o644)
    shutil.rmtree(os.path.join(tmp, "vp"), ignore_errors=True)
    if portable_env is not None:
        os.makedirs(os.path.join(tmp, "vp"))
        if portable_env:
            put(os.path.join(tmp, "vp", "argv.json"), portable_env, 0o644)
    if portable is not None:
        os.makedirs(os.path.join(APP, "data"))
        if portable:
            put(os.path.join(APP, "data", "argv.json"), portable, 0o644)
    for k, v in (sysvals or {}).items():
        put(os.path.join(tmp, "proc", "sys", *SYS[k].split("/")), v + "\n", 0o644)
    helper_path = os.path.join(APP, "chrome-sandbox")
    if helper:
        put(helper_path, "#!/bin/sh\n")
    elif os.path.exists(helper_path):
        os.remove(helper_path)
    if os.path.exists(LOG):
        os.remove(LOG)
    fake = FAKE_NOTIFY if notify else FAKE if findmnt else FAKE_NO_MNT
    env = {"PATH": pathlib.Path(fake).as_posix() if os.name != "nt" else fake,
           "FAKE_STAT": stat_out, "FAKE_MNT": mnt, "FAKE_AA": aa, "FAKE_AA_ERR": aa_err,
           "HOME": pathlib.Path(HOME).as_posix()}
    if portable_env is not None:
        env["VSCODE_PORTABLE"] = T + "/vp"
    if os.name == "nt":
        env["SYSTEMROOT"] = os.environ.get("SYSTEMROOT", "")
    if skip is not None:
        env["MIHRAB_SKIP_SANDBOX_CHECK"] = skip
    if notify and display:  # ‏[T238] سطحُ مكتبٍ يُرى عليه الإشعار: X11 أو Wayland
        env[display] = {"DISPLAY": ":0", "WAYLAND_DISPLAY": "wayland-0"}[display]
    if session:  # ‏[T925] مجلّدُ الجلسة، وفيه رقمُ إشعارٍ سابق
        env.update(XDG_RUNTIME_DIR=pathlib.Path(session).as_posix(), FAKE_ID="42")
    _runs[0] += 1
    done = os.path.join(tmp, "notify-done-%d" % _runs[0])
    env["FAKE_DONE"] = pathlib.Path(done).as_posix() if os.name != "nt" else done
    env["FAKE_GO"] = env["FAKE_DONE"] + "-go"
    # ‏[T901] أنبوبٌ يرثه كلُّ ما يشغّله الفحصُ ولو في الخلفيّة: نهايتُه تقول إنّ لا أحدَ بقي، فلا يُنتظر إشعارٌ لم يُستدعَ.
    # ‏(لينكس وحدَه: ويندوز لا يورّثه.)
    alive_r, alive_w = os.pipe() if notify and os.name != "nt" else (None, None)
    held = {} if alive_w is None else {"pass_fds": (alive_w,)}
    t0 = time.monotonic()
    if stderr_tty:  # ‏stderr طرفيّةٌ حقيقيّة (‏pty، لينكس وحده): من شغّله من الطرفيّة
        import pty
        mfd, sfd = pty.openpty()
        os.write(mfd, b"\n")  # ‏Enter في مدخلها: من ينتظره خطأً يُرى ولا يعلق
        cmd = [SH, script or SCRIPT_FILE, *args]
        try:
            p = subprocess.run(cmd, env=env, stdin=sfd, stdout=subprocess.PIPE, stderr=sfd, timeout=LIMIT, **held)
        except subprocess.TimeoutExpired:
            p = subprocess.CompletedProcess(cmd, 124, b"")
        os.close(sfd)
        err = b""
        while select.select([mfd], [], [], 0.3)[0]:
            try:
                chunk = os.read(mfd, 65536)
            except OSError:
                break
            if not chunk:
                break
            err += chunk
        os.close(mfd)
        r = subprocess.CompletedProcess(p.args, p.returncode, p.stdout.decode("utf-8", "replace"),
                                        err.decode("utf-8", "replace").replace("\r\n", "\n"))
    else:
        cmd = [SH, script or SCRIPT_FILE, *args]
        try:
            r = subprocess.run(cmd, env=env, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=LIMIT, **held)
        except subprocess.TimeoutExpired:  # ‏[T901] حالةٌ علقت تُسمّى وتفشل وحدَها، ولا ينهار الاختبارُ قبل ما بعدها
            r = subprocess.CompletedProcess(cmd, 124, "", f"لم ينتهِ في {LIMIT} ثانية")
    r.elapsed = time.monotonic() - t0
    r.waited = os.path.exists(done)
    r.done = done
    # ‏notify-send في الخلفيّة: يُنتظر سطرُ الرابط (آخرُ ما يكتبه، بلا إزاحة: هو سطرٌ في نصّ الإشعار)، حتى يأتي أو لا يبقى أحد.
    if alive_w is not None:
        os.close(alive_w)
    end = time.monotonic() + (0 if not notify else 3 if alive_r is None else 20)
    while time.monotonic() < end:
        if os.path.exists(LOG) and LINK in open(LOG, encoding="utf-8").read().splitlines():
            break
        if alive_r is not None and select.select([alive_r], [], [], 0)[0]:  # نهايةُ الأنبوب: لا أحدَ يكتب فيه
            break
        time.sleep(0.02)
    if alive_r is not None:
        os.close(alive_r)
    open(done + "-go", "w").close()
    log = open(LOG, encoding="utf-8").read().splitlines() if os.path.exists(LOG) else []
    return r, log


def reap(pid):
    """حالةُ خروجه، ومن لم يخرج في المهلة يُقتل: يفشل فحصُه ولا يعلق الاختبار."""
    end = time.monotonic() + LIMIT
    while time.monotonic() < end:
        got, st = os.waitpid(pid, os.WNOHANG)
        if got:
            return st
        time.sleep(0.05)
    os.kill(pid, 9)
    return os.waitpid(pid, 0)[1]


def outcome(r):
    if r.returncode == 0 and r.stdout.strip() == "REACHED" and not r.stderr:
        return "run"
    lines = r.stderr.strip().splitlines()
    # بالعربيّة السببُ ثمّ العلاج، ثمّ بالإنجليزيّة كذلك، والرابطُ وحدَه آخرًا.
    # ‏[T150، T152] وقبل الرابط سطرٌ سادس: أمرُ الأداة بمسار مجلّد محراب كاملًا بين علامتَي تنصيص.
    fix_cmd = lines[4] if len(lines) == 6 else ""
    if fix_cmd:
        lines = lines[:4] + lines[5:]
    if r.returncode != 1 or r.stdout or len(lines) != 5 or lines[-1] != LINK:
        return "?"
    fix_ar, fix_en = lines[1], lines[3]
    # ‏nosuid وحدَه: المساعدُ صالحٌ والقرصُ يُسقط بتَّه، فلا يُقال «نقلُ هذا المجلّد لا يكفي».
    if "nosuid" in lines[0] and "nosuid" in lines[2] and "الأرشيفُ سليم" in lines[0] and "the archive is fine" in lines[2]:
        ok = all(w in fix_ar for w in ("/opt", "deb", "rpm")) and all(w in fix_en for w in ("/opt", "deb", "rpm"))
        ok = ok and all("chrome-sandbox" in l and "root" in l for l in (lines[0], lines[2]))
        return "nosuid" if ok and not fix_cmd and "لا يكفي" not in fix_ar and "not enough" not in fix_en else "?"
    # ‏[T152] مساعدٌ صالحٌ في مسارٍ فيه مسافة: علاجُه النقل، فلا يُقال «لا يكفي».
    if "مسافة" in lines[0] and "has a space" in lines[2]:
        ok = "الأرشيفُ سليم" in lines[0] and "the archive is fine" in lines[2] and "لا يكفي" not in fix_ar
        if fix_cmd:  # منعُ AppArmor: ملفُّ الأداة لا يعبأ بالمسافة
            return "space-tool" if ok and fix_cmd.endswith('/mihrab-sandbox-fix"') and "الإصلاح بالأمر أدناه" in fix_ar and "the fix tool below" in fix_en else "?"
        ok = ok and "بلا مسافات" in fix_ar and "without spaces" in fix_en
        moved = "أعِد المجلّد" in fix_ar and "mihrab-sandbox-fix" in fix_ar and "Move the folder back" in fix_en and "mihrab-sandbox-fix" in fix_en
        return "?" if not ok else "space-moved" if moved else "space" if "mihrab-sandbox-fix" not in fix_ar + fix_en else "?"
    if not all(w in fix_ar for w in ("/opt", "deb", "rpm", "نقلُ هذا المجلّد لا يكفي")) \
            or not all(w in fix_en for w in ("/opt", "deb", "rpm", "moving this folder is not enough")):
        return "?"
    if not ("الأرشيفُ سليم" in lines[0] and "the archive is fine" in lines[2]):
        return "?"
    # ‏[T150، T152] ‏mihrab-sandbox-fix علاجٌ للمنعَين، بالعربيّة والإنجليزيّة، وحيث يرفض (‎/tmp‎) لا يُذكر.
    # ‏المسارُ مسارُ مجلّد محراب (‏‎…/app‎ في الاختبار، و‎/d/…‎ من sh على ويندوز)، وسطرا العلاج يشيران إليه «أدناه».
    none = not fix_cmd and "أداة الإصلاح" not in fix_ar and "fix tool" not in fix_en
    tool = (re.fullmatch(r'  "/[^"]*/app/mihrab-sandbox-fix"', fix_cmd) is not None
            and "أداة الإصلاح بالأمر أدناه" in fix_ar and "the fix tool below" in fix_en)
    if "أوبنتو 24.04" in lines[0] and "Ubuntu 24.04" in lines[2]:
        return "apparmor" if tool else "apparmor-bare" if none else "?"
    if "لا تنفع هنا: في مسار المجلّد مسافة" in fix_ar and "path has a space" in fix_en and not fix_cmd:
        return "kernel-space" if "نظامُك يمنع" in lines[0] else "?"
    if "نظامُك يمنع" in lines[0] and "this system blocks" in lines[2]:
        return "kernel" if tool else "kernel-bare" if none else "?"
    return "?"


print("── (١) الشروط")
AA = {"restrict": "1"}
GOOD = "0 4755"
CASES = [
    ("لا ملفَّ في ‎/proc/sys‎ (نواةٌ قديمة)", {}, {}, "run"),
    ("‏apparmor_restrict=0", {"restrict": "0"}, {}, "run"),
    ("‏apparmor_restrict=1 ومساعدٌ بحسابك 755", AA, {"stat_out": "1000 755"}, "apparmor"),
    ("‏apparmor_restrict=1 ومساعدٌ root:4755 (‏/opt)", AA, {"stat_out": GOOD}, "run"),
    ("‏ومساعدٌ root:4755 على nosuid: رسالتُه", AA, {"stat_out": GOOD, "mnt": "rw,nosuid,nodev,relatime"}, "nosuid"),
    ("‏ومساعدٌ root:4755 على nosuid وحدَه", AA, {"stat_out": GOOD, "mnt": "nosuid"}, "nosuid"),
    ("‏ومساعدٌ root:4755 على nosuidx ليس nosuid", AA, {"stat_out": GOOD, "mnt": "rw,nosuidx"}, "run"),
    ("‏ومساعدٌ بحسابك على nosuid: عيبُ الحساب أوّلًا", AA, {"stat_out": "1000 755", "mnt": "rw,nosuid"}, "apparmor"),
    ("‏ومساعدٌ root:4755 على nosuid وملفُّ AppArmor على محراب", AA,
     {"stat_out": GOOD, "mnt": "rw,nosuid", "aa": "mihrab (enforce)"}, "run"),
    ("‏unprivileged_userns_clone=0 ومساعدٌ root:4755 على nosuid", {"clone": "0"}, {"stat_out": GOOD, "mnt": "nosuid"}, "nosuid"),
    ("‏ومساعدٌ root:4755 ولا findmnt", AA, {"stat_out": GOOD, "findmnt": False}, "run"),
    ("‏ومساعدٌ root:755 (بلا setuid: ‏tar بحسابك يُسقطه)", AA, {"stat_out": "0 755"}, "apparmor"),
    ("‏ومساعدٌ root:4754 (لا ينفّذه غيرُ المالك والمجموعة)", AA, {"stat_out": "0 4754"}, "apparmor"),
    ("‏ومساعدٌ root:4750", AA, {"stat_out": "0 4750"}, "apparmor"),
    ("‏ومساعدٌ 1000:4755", AA, {"stat_out": "1000 4755"}, "apparmor"),
    ("‏ومساعدٌ 10:4755 (رقمٌ يبدأ بغير 0)", AA, {"stat_out": "10 4755"}, "apparmor"),
    ("‏ومساعدٌ root:6755", AA, {"stat_out": "0 6755"}, "run"),
    ("‏ومساعدٌ root:4711", AA, {"stat_out": "0 4711"}, "run"),
    ("‏ومساعدٌ root:5755 (‏setuid ولزوق)", AA, {"stat_out": "0 5755"}, "run"),
    ("‏ومساعدٌ root:2755 (‏setgid وحدَه)", AA, {"stat_out": "0 2755"}, "apparmor"),
    ("‏ومساعدٌ root:1755 (لزوقٌ وحدَه)", AA, {"stat_out": "0 1755"}, "apparmor"),
    ("‏ومساعدٌ root:3755", AA, {"stat_out": "0 3755"}, "apparmor"),
    ("‏ومساعدٌ root:4756 (يقرؤه الآخرون ويكتبونه ولا ينفّذونه)", AA, {"stat_out": "0 4756"}, "apparmor"),
    ("‏ومساعدٌ غائب (‏stat يفشل)", AA, {"helper": False}, "apparmor"),
    ("‏و`stat` يقول root:4755 والمساعدُ غائب (‏‎-x‎)", AA, {"stat_out": GOOD, "helper": False}, "apparmor"),
    ("‏ومساعدٌ بحسابك وملفُّ AppArmor على محراب «mihrab (unconfined)»", AA, {"stat_out": "1000 755", "aa": "mihrab (unconfined)"}, "run"),
    ("‏ومساعدٌ بحسابك وملفُّ AppArmor على محراب «mihrab (enforce)»", AA, {"stat_out": "1000 755", "aa": "mihrab (enforce)"}, "run"),
    ("‏ومساعدٌ بحسابك ومحرابٌ «unconfined» (بلا ملفّ)", AA, {"stat_out": "1000 755", "aa": "unconfined"}, "apparmor"),
    ("‏ومساعدٌ بحسابك ومحرابٌ «unconfined\\n»", AA, {"stat_out": "1000 755", "aa": "unconfined\n"}, "apparmor"),
    ("‏ومساعدٌ بحسابك ومحرابٌ يشكو إلى stderr", AA, {"stat_out": "1000 755", "aa": "unconfined", "aa_err": "warning: x"}, "apparmor"),
    ("‏ومساعدٌ بحسابك وجوابُ محراب فارغ (‏AppArmor مطفأ: الشكُّ لا يحبس)", AA, {"stat_out": "1000 755", "aa": ""}, "run"),
    ("‏unprivileged_userns_clone=0 ومساعدٌ بحسابك", {"clone": "0"}, {"stat_out": "1000 755"}, "kernel"),
    ("‏unprivileged_userns_clone=0 وملفُّ AppArmor لا ينفع", {"clone": "0"}, {"stat_out": "1000 755", "aa": "mihrab (enforce)"}, "kernel"),
    ("‏unprivileged_userns_clone=0 ومساعدٌ root:4755", {"clone": "0"}, {"stat_out": GOOD}, "run"),
    ("‏unprivileged_userns_clone=1", {"clone": "1"}, {"stat_out": "1000 755"}, "run"),
    ("‏max_user_namespaces=0", {"maxns": "0"}, {"stat_out": "1000 755"}, "kernel"),
    ("‏max_user_namespaces=0 مع apparmor_restrict=1: النواةُ أوّلًا", {"maxns": "0", "restrict": "1"},
     {"stat_out": "1000 755", "aa": "mihrab (enforce)"}, "kernel"),
    ("‏max_user_namespaces=15000", {"maxns": "15000"}, {"stat_out": "1000 755"}, "run"),
    ("‏‎--no-sandbox‎ (أطفأ الحاجزَ بنفسه)", AA, {"stat_out": "1000 755", "args": ("--no-sandbox",)}, "run"),
    ("‏‎--no-sandbox‎ بعد وسيطٍ آخر", AA, {"stat_out": "1000 755", "args": ("ملفّ.txt", "--no-sandbox")}, "run"),
    ("‏‎--no-sandboxx‎ ليس ‎--no-sandbox‎", AA, {"stat_out": "1000 755", "args": ("--no-sandboxx",)}, "apparmor"),
    ("‏MIHRAB_SKIP_SANDBOX_CHECK=1", AA, {"stat_out": "1000 755", "skip": "1"}, "run"),
    ("‏MIHRAB_SKIP_SANDBOX_CHECK فارغٌ لا يتخطّى", AA, {"stat_out": "1000 755", "skip": ""}, "apparmor"),
    ("‏‎--disable-chromium-sandbox‎", AA, {"stat_out": "1000 755", "args": ("--disable-chromium-sandbox",)}, "run"),
    *[(f"‏‎{' '.join(a)}‎ (‏cli.js بـnode وحده)", AA, {"stat_out": "1000 755", "args": a}, "run") for a in (
        ("--version",), ("-v",), ("--help",), ("-h",), ("--list-extensions",), ("--install-extension", "x.y"),
        ("--install-extension=x.y",), ("--uninstall-extension", "x.y"), ("--update-extensions",),
        ("--locate-extension", "x.y"), ("--locate-shell-integration-path", "bash"), ("--add-mcp", "{}"),
        ("--install-source", "x"), ("--telemetry",), ("tunnel",), ("serve-web",), ("agent",))],
    # وما يفتح نافذةً يُفحص: قائمةُ التخطّي لا تكبر بصمت.
    *[(f"‏‎{' '.join(a)}‎ يفتح نافذةً فيُفحص", AA, {"stat_out": "1000 755", "args": a}, "apparmor") for a in (
        ("x.txt",), ("settings.json",), (".",), ("chat",), ("--status",), ("-n",), ("--new-window",), ("--goto", "f:1"),
        ("--disable-extensions",), ("--user-data-dir", "/tmp/u"))],
    ("‏‎a tunnel‎: ‏tunnel ليس الأمر", AA, {"stat_out": "1000 755", "args": ("a", "tunnel")}, "apparmor"),
    ("‏‎--versions‎ ليس ‎--version‎", AA, {"stat_out": "1000 755", "args": ("--versions",)}, "apparmor"),
    ("‏argv.json فيه ‎\"disable-chromium-sandbox\": true‎", AA,
     {"stat_out": "1000 755", "argv": '{\n\t"locale": "ar",\n\t"disable-chromium-sandbox": true\n}\n'}, "run"),
    ("‏argv.json فيه المفتاحُ بلا سطرٍ أخير", AA, {"stat_out": "1000 755", "argv": '{ "disable-chromium-sandbox": true }'}, "run"),
    ("‏argv.json فيه المفتاحُ معلَّقًا", AA,
     {"stat_out": "1000 755", "argv": '{\n\t// "disable-chromium-sandbox": true\n}\n'}, "apparmor"),
    ("‏argv.json فيه المفتاحُ false", AA, {"stat_out": "1000 755", "argv": '{\n\t"disable-chromium-sandbox": false\n}\n'}, "apparmor"),
    ("‏argv.json فيه المفتاحُ false وغيرُه true", AA,
     {"stat_out": "1000 755", "argv": '{ "disable-chromium-sandbox": false, "enable-crash-reporter": true }'}, "apparmor"),
    ("‏argv.json فيه القيمةُ في السطر التالي", AA,
     {"stat_out": "1000 755", "argv": '{\n\t"disable-chromium-sandbox":\n\t\ttrue\n}\n'}, "run"),
    ("‏argv.json فيه مسافةٌ قبل النقطتين", AA, {"stat_out": "1000 755", "argv": '{ "disable-chromium-sandbox" : true }'}, "run"),
    ("‏argv.json فيه المفتاحُ وبعده تعليق ‎//‎", AA,
     {"stat_out": "1000 755", "argv": '{\n\t"disable-chromium-sandbox": true // للآلة الافتراضيّة\n}\n'}, "run"),
    ("‏argv.json فيه المفتاحُ في تعليق ‎/* */‎", AA,
     {"stat_out": "1000 755", "argv": '{\n\t/* "disable-chromium-sandbox": true */\n}\n'}, "apparmor"),
    ("‏argv.json فيه المفتاحُ في تعليق ‎/* */‎ من أسطر", AA,
     {"stat_out": "1000 755", "argv": '{\n/*\n\t"disable-chromium-sandbox": true\n*/\n"locale": "ar"\n}\n'}, "apparmor"),
    ("‏argv.json فيه المفتاحُ بعد تعليق ‎/* */‎", AA,
     {"stat_out": "1000 755", "argv": '{\n\t/* x */ "disable-chromium-sandbox": /* y */ true\n}\n'}, "run"),
    ("‏argv.json فيه ‎*/‎ في نصٍّ قبل تعليق ‎/* */‎", AA,
     {"stat_out": "1000 755", "argv": '{"x": "a*/b", /* c */ "disable-chromium-sandbox": true}'}, "run"),
    ("‏argv.json فيه ‎*/‎ في نصٍّ قبل المفتاح في تعليق", AA,
     {"stat_out": "1000 755", "argv": '{"x": "a*/b", /* "disable-chromium-sandbox": true */ "locale": "ar"}'}, "apparmor"),
    ("‏argv.json فيه ‎/*‎ داخلَ تعليق ‎/* */‎", AA,
     {"stat_out": "1000 755", "argv": '{\n\t/* "a": 1, /* x */\n\t"disable-chromium-sandbox": true\n}\n'}, "run"),
    ("‏argv.json بأسطر CRLF والقيمةُ في السطر التالي", AA,
     {"stat_out": "1000 755", "argv": '{\r\n\t"disable-chromium-sandbox":\r\n\t\ttrue\r\n}\r\n'}, "run"),
    ("‏argv.json فيه المفتاحُ في السطر 200", AA,
     {"stat_out": "1000 755", "argv": "{\n" + "// x\n" * 198 + '"disable-chromium-sandbox": true\n}\n'}, "run"),
    ("‏argv.json فيه المفتاحُ بعد السطر 200 لا يُقرأ", AA,
     {"stat_out": "1000 755", "argv": "{\n" + "// x\n" * 199 + '"disable-chromium-sandbox": true\n}\n'}, "apparmor"),
    ("‏argv.json فيه 16 تعليقَ ‎/* */‎ ثمّ المفتاح", AA,
     {"stat_out": "1000 755", "argv": "{\n" + "/* x */\n" * 16 + '"disable-chromium-sandbox": true\n}\n'}, "run"),
    ("‏argv.json فيه 16 تعليقًا والمفتاحُ في السابع عشر: يبقى الفحص", AA,
     {"stat_out": "1000 755", "argv": "{\n" + "/* x */\n" * 16 + '/* "disable-chromium-sandbox": true */\n}\n'}, "apparmor"),
    ("‏argv.json فيه ‎/*‎ لا يُغلق", AA,
     {"stat_out": "1000 755", "argv": '{\n\t"disable-chromium-sandbox": true /* x\n}\n'}, "run"),
    ("‏argv.json في ‎data/‎ المحمول", AA,
     {"stat_out": "1000 755", "portable": '{\n\t"disable-chromium-sandbox": true\n}\n'}, "run"),
    ("‏argv.json في ‎$VSCODE_PORTABLE‎", AA,
     {"stat_out": "1000 755", "portable_env": '{\n\t"disable-chromium-sandbox": true\n}\n'}, "run"),
    ("‏‎$VSCODE_PORTABLE‎ بلا argv.json: لا يُقرأ ما في البيت", AA,
     {"stat_out": "1000 755", "portable_env": "", "argv": '{\n\t"disable-chromium-sandbox": true\n}\n'}, "apparmor"),
    ("‏‎data/‎ المحمولُ بلا argv.json: لا يُقرأ ما في البيت (كما في upstream)", AA,
     {"stat_out": "1000 755", "portable": "", "argv": '{\n\t"disable-chromium-sandbox": true\n}\n'}, "apparmor"),
]
logs = {}
for label, sysvals, kw, want in CASES:
    r, log = run(sysvals, **kw)
    got = outcome(r)
    logs[label] = log
    report(got == want, f"{label} ⇐ {want}", (got, r.returncode, r.stdout.strip()[-100:], r.stderr.strip()[-300:]))

print("── (١أ) مجلّدٌ لا تصلح فيه الأداة، ومسافةٌ في المسار [T152]")


def script_at(app_dir):
    """الفحصُ من مجلّدٍ آخر لمحراب."""
    for rel, text in (("mihrab", ELECTRON), ("bin/mihrab", ""), ("chrome-sandbox", "#!/bin/sh\n")):
        put(os.path.join(app_dir, *rel.split("/")), text)
    f = os.path.join(tmp, "script-%d" % len(os.listdir(tmp)))
    put(f, SCRIPT.replace(T + "/app/bin/..", pathlib.Path(app_dir).as_posix() + "/bin/.."))
    return f


sp = script_at(os.path.join(tmp, "with space", "app"))
for label, sysvals, kw, want in (
        ("منعُ AppArmor ومساعدٌ صالحٌ ومسافة", AA, {"stat_out": GOOD}, "space-tool"),
        ("منعُ النواة ومساعدٌ صالحٌ ومسافة", {"clone": "0"}, {"stat_out": GOOD}, "space"),
        ("مسافةٌ وملفُّ AppArmor على محراب", AA, {"stat_out": GOOD, "aa": "mihrab-1 (unconfined)"}, "run"),
        ("مسافةٌ ولا منع", {"restrict": "0"}, {"stat_out": GOOD}, "run"),
        ("منعُ AppArmor ومساعدٌ بحسابك ومسافة: الأداةُ تصلح", AA, {"stat_out": "1000 755"}, "apparmor"),
        ("منعُ النواة ومساعدٌ بحسابك ومسافة: الأداةُ ترفض ويُقال لماذا", {"clone": "0"}, {"stat_out": "1000 755"}, "kernel-space")):
    r, log = run(sysvals, script=sp, **kw)
    report(outcome(r) == want, f"{label} ⇐ {want}", (outcome(r), r.returncode, r.stderr.strip()[-400:]))
if sys.platform.startswith("linux"):
    hs = os.path.join(tmp, "with space", "app", "chrome-sandbox")
    for sysvals, want in (({"clone": "0"}, "space-moved"), (AA, "space-tool")):
        # رابطُ الأداة إلى نسختها ثمّ نُقل المجلّدُ إلى مسارٍ فيه مسافة
        os.remove(hs)
        os.symlink(os.path.join(APP, "chrome-sandbox"), hs)
        r, log = run(sysvals, stat_out=GOOD, script=sp)
        report(outcome(r) == want, f"رابطُ الأداة في مجلّدٍ نُقل إلى مسارٍ فيه مسافة ⇐ {want}", (outcome(r), r.stderr.strip()[-600:]))
    for base in ("/tmp", "/var/tmp", "/dev/shm"):
        shared = tempfile.mkdtemp(prefix="tar01-tmp-", dir=base)
        # ‏‎/dev/shm‎ قد يكون noexec، فلا يُشغَّل منه محرابُ المزيَّف الذي يُسأل لمنع AppArmor.
        for sub, sysvals, want in (("app", AA, "apparmor-bare"), ("app", {"clone": "0"}, "kernel-bare"), ("a b/app", {"clone": "0"}, "kernel-bare")):
            if base == "/dev/shm" and sysvals is AA:
                continue
            r, log = run(sysvals, stat_out="1000 755", script=script_at(os.path.join(shared, *sub.split("/"))))
            report(outcome(r) == want, f"وتحت ‎{base}‎ لا تُذكر الأداة ({sub}): ترفضه ⇐ {want}", (outcome(r), r.stderr.strip()[-400:]))
        shutil.rmtree(shared, ignore_errors=True)
else:
    print("  ⏭  ‏‎/tmp‎ يُقاس على لينكس (CI)")

print("── (١ب) بلا طرفيّة: إشعارٌ على سطح المكتب [T238]")
r, log = run(AA, stat_out="1000 755", notify=True)
body = "\n".join(log[log.index("notify-send") + 1:]) if "notify-send" in log else ""
report(outcome(r) == "apparmor", "ومع notify-send الرسالةُ في stderr كما هي", (outcome(r), r.stderr.strip()[-200:]))
report(body.startswith("  -u\n  critical\n  -a\n  محراب\n  لا يُفتح محرابٌ من هذا المجلّد\n  ") and body.endswith("\n" + LINK)
       and "شغّل bin/mihrab في الطرفيّة" in body and "run bin/mihrab in a terminal" in body,
       "‏stderr ليس طرفيّة ⇐ notify-send ‎-u critical‎ باسم محراب، وفيه bin/mihrab بالعربيّة والإنجليزيّة والرابطُ آخرًا", log)
report(not r.waited and r.elapsed < 6, "والإشعارُ في الخلفيّة: الخروجُ لا ينتظره (‏notify-send المزيَّف ينتظر إذنَ الاختبار أو 8 ثوانٍ، ثمّ يكتب ملفَّه)",
       (r.waited, round(r.elapsed, 2)))
for _ in range(120):  # ‏ضبطٌ موجب: الملفُّ يظهر بعد الإذن للمزيَّف، فغيابُه أعلاه ليس لأنّ مسارَه خطأ
    if os.path.exists(r.done):
        break
    time.sleep(0.1)
report(os.path.exists(r.done), "وملفُّ الانتهاء يظهر بعد الإذن للمزيَّف: غيابُه حين عاد الفحصُ يُقاس فعلًا", r.done)
# ‏[T925] والعاجلُ في GNOME يبقى ويحجب ما بعده: يحلّ محلَّ سابقه، ويترك رقمَه لمن بعده (وهو رقمُ أداة الإصلاح أيضًا).
SESSION = os.path.join(tmp, "session")
IDF = os.path.join(SESSION, "mihrab-notify-id")
put(IDF, "7\n", 0o600)
r, log = run(AA, stat_out="1000 755", notify=True, session=SESSION)
end = time.monotonic() + 5
while open(IDF, encoding="utf-8").read() != "42\n" and time.monotonic() < end:
    time.sleep(0.02)
report(log[-3:] == ["  -p", "  -r", "  7"] and log.count("notify-send") == 1 and open(IDF, encoding="utf-8").read() == "42\n",
       "والإشعارُ يحلّ محلَّ سابقه ويُحفظ رقمُه", (log[-4:], open(IDF, encoding="utf-8").read()))
for was, left, args, name in (("--help", "42\n", ["  -p"], "ورقمٌ فاسدٌ في الملفّ لا يُمرَّر"),
                              ("99999999999", "", None, "ورقمٌ يرفضه notify-send يُشعَر بدونه، ولا يبقى في الملفّ")):
    put(IDF, was + "\n", 0o600)
    r, log = run(AA, stat_out="1000 755", notify=True, session=SESSION)
    end = time.monotonic() + 5
    while open(IDF, encoding="utf-8").read() != left and time.monotonic() < end:
        time.sleep(0.02)
    report((log[-1:] == args if args else log[-1:] == [LINK]) and log.count("notify-send") == 1 and open(IDF, encoding="utf-8").read() == left,
           name, (log[-3:], open(IDF, encoding="utf-8").read()))
if sys.platform.startswith("linux") and os.stat("/tmp").st_uid != os.getuid():
    # ‏‎/tmp‎ يُكتب فيه وليس لحسابنا. وثلاثًا: طقمٌ آخر على الجهاز قد يحذف الملفَّ قبل أن يُقرأ.
    theirs = "/tmp/mihrab-notify-id"
    try:
        foreign = os.stat(theirs).st_uid != os.getuid()
    except FileNotFoundError:  # حذفه طقمٌ آخر
        foreign = False
    if foreign:  # لا نكتبه ولا نحذفه: الفحصُ لا يقيس شيئًا، فيُقال ولا يخضرّ
        print("  ⏭  مجلّدُ جلسةٍ لحسابٍ آخر: ‏%s لحسابٍ آخر على هذا الجهاز، فاحذفه ليُقاس" % theirs)
    for n in () if foreign else (1, 2, 3):
        with contextlib.suppress(FileNotFoundError, PermissionError):  # حذفه طقمٌ آخر قبل chmod، أو هو لغيرنا
            put(theirs, "7\n", 0o600)
        r, log = run(AA, stat_out="1000 755", notify=True, session="/tmp")
        report(log[-1:] == ["  -p"] and log.count("notify-send") == 1, "ومجلّدُ جلسةٍ لحسابٍ آخر: لا يُقرأ فيه (%d)" % n, log[-3:])
    with contextlib.suppress(FileNotFoundError, PermissionError):
        os.remove(theirs)
r, log = run(AA, stat_out="1000 755", notify=True, display="WAYLAND_DISPLAY")
report("notify-send" in log, "وWayland وحده (‏WAYLAND_DISPLAY بلا DISPLAY) ⇐ إشعار", (outcome(r), log))
report(not re.search(r"[&<>]", LINK), "والرابطُ بلا ‎& < >‎: ‏GNOME يقرأ نصَّ الإشعار وسومًا", LINK)
r, log = run(AA, stat_out="1000 755", notify=True, display=False)
report(outcome(r) == "apparmor" and "notify-send" not in log, "وبلا شاشة (‏DISPLAY وWAYLAND_DISPLAY فارغان) ⇐ لا إشعار", (outcome(r), log))
r, log = run(AA, stat_out=GOOD, mnt="rw,nosuid", notify=True)
report(outcome(r) == "nosuid" and "notify-send" in log, "وفي رسالة nosuid كذلك", (outcome(r), log))
r, log = run({"clone": "0"}, stat_out=GOOD, notify=True, script=sp)
report(outcome(r).startswith("space") and "notify-send" in log, "وفي رسالة المسافة كذلك", (outcome(r), log))
r, log = run(AA, stat_out=GOOD, notify=True)
report(outcome(r) == "run" and "notify-send" not in log, "ومحرابٌ يُفتح ⇐ لا إشعار", (outcome(r), log))
if sys.platform.startswith("linux"):
    r, log = run(AA, stat_out="1000 755", notify=True, stderr_tty=True)
    report(r.returncode == 1 and LINK in r.stderr and "notify-send" not in log,
           "‏stderr طرفيّة (‏pty) ⇐ الرسالةُ أمامه، ولا إشعار", (r.returncode, log, r.stderr[-200:]))
    report(r.stderr.lstrip("\n").startswith("\033[?2501h") and r.stderr.endswith("\033[?2501l"), "وVTE يجعل اتّجاهَ كلّ سطرٍ من نصّه، ثمّ يعود", r.stderr[:80])
    report("Press Enter" not in r.stderr, "ومن طرفيّةٍ تُكتب فيها الأوامر: لا ينتظر Enter", r.stderr[-200:])

    # ‏[T151] طرفيّةٌ فُتحت له وحدَها («Run as a Program» في أوبنتو 24.04) تُغلق حين يخرج: ينتظر Enter.
    import pty
    put(os.path.join(tmp, "proc", "sys", *SYS["restrict"].split("/")), "1\n", 0o644)
    # ومن حوّل الرسالةَ إلى ملفٍّ لا ينتظر: لا يرى ما يُطلب منه.
    errf = os.path.join(tmp, "stderr.txt")
    pid, fd = pty.fork()
    if not pid:
        os.dup2(os.open(errf, os.O_WRONLY | os.O_CREAT, 0o644), 2)
        os.execve(SH, [SH, SCRIPT_FILE], {"PATH": FAKE, "FAKE_STAT": "1000 755", "FAKE_MNT": "rw", "FAKE_AA": "unconfined", "FAKE_AA_ERR": "", "HOME": HOME})
    end, gone = time.monotonic() + 10, 0
    while not gone and time.monotonic() < end:
        time.sleep(0.05)
        gone = os.waitpid(pid, os.WNOHANG)[0]
    if not gone:
        os.write(fd, b"\n")
        reap(pid)
    os.close(fd)
    said = open(errf, encoding="utf-8").read()
    report(bool(gone) and LINK in said, "ورسالةٌ محوَّلةٌ إلى ملفّ: يخرج ولا ينتظر Enter", gone)
    report("\033" not in said, "ولا رموزَ طرفيّةٍ فيها", said[:80])
    pid, fd = pty.fork()
    if not pid:
        os.execve(SH, [SH, SCRIPT_FILE], {"PATH": FAKE, "FAKE_STAT": "1000 755", "FAKE_MNT": "rw", "FAKE_AA": "unconfined", "FAKE_AA_ERR": "", "HOME": HOME})
    out, end = b"", time.monotonic() + 20
    while b"Press Enter to close" not in out and time.monotonic() < end:
        try:
            out += os.read(fd, 4096) if select.select([fd], [], [], 0.2)[0] else b""
        except OSError:
            break
    time.sleep(0.2)
    waits = os.waitpid(pid, os.WNOHANG)[0] == 0
    code = None
    if waits:
        os.write(fd, b"\n")
        code = os.waitstatus_to_exitcode(reap(pid))
    os.close(fd)
    said = out.decode("utf-8", "replace")
    report("2501l" not in said, "ولا يعود الاتّجاهُ قبل Enter", said[-120:])
    report(waits and code == 1 and LINK in said and "اضغط Enter" in said, "وطرفيّةٌ فُتحت له وحدَه: الرسالةُ تبقى حتى Enter، ثمّ 1", (waits, code, said[-300:]))

    # ‏[T926] وأسطرُها تُكسر بعرض الطرفيّة عند المسافات، بـawk وstty من النظام.
    import fcntl
    import struct
    import termios
    import unicodedata
    TOOLS = os.path.join(tmp, "tools")
    os.makedirs(TOOLS)
    for t in ("awk", "stty"):
        os.symlink(shutil.which(t), os.path.join(TOOLS, t))
    WIDE = {"PATH": FAKE + ":" + TOOLS, "FAKE_STAT": "1000 755", "FAKE_MNT": "rw", "FAKE_AA": "unconfined", "FAKE_AA_ERR": "", "HOME": HOME}
    plain = subprocess.run([SH, SCRIPT_FILE], env=WIDE, capture_output=True, start_new_session=True, timeout=60).stderr.decode("utf-8")
    report(LINK in plain and max(map(len, plain.split("\n"))) > 150, "وفي أنبوبٍ ومعه awk: الأسطرُ كما هي بلا كسر", plain)
    pid, fd = pty.fork()
    if not pid:
        fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 24, 60, 0, 0))
        os.execve(SH, [SH, SCRIPT_FILE], WIDE)
    out, end = b"", time.monotonic() + 20
    while b"Press Enter to close" not in out and time.monotonic() < end:
        try:
            out += os.read(fd, 4096) if select.select([fd], [], [], 0.2)[0] else b""
        except OSError:
            break
    os.write(fd, b"\n")
    reap(pid)
    os.close(fd)
    said = [l for l in out.decode("utf-8", "replace").replace("\r", "").replace("\033[?2501h", "").split("\n") if not l.startswith("  ")]
    wide = [sum(not unicodedata.combining(c) and unicodedata.category(c) != "Cf" for c in l) for l in said]
    report(LINK in said and 50 < max(wide) <= 60, "وفي الطرفيّة لا سطرَ أعرضُ منها (‏60)، والرابطُ سطرٌ", said)
    report(not [l for l in said if re.search("[\u0620-\u064a]", l) and re.match("[^\u0620-\u064a]*[A-Za-z]", l)], "ولا سطرَ عربيًّا يبدأ بكلمةٍ لاتينيّة: ‏VTE يقلبه", said)
else:
    print("  ⏭  ‏stderr طرفيّةً (‏pty) يُقاس على لينكس (CI)")
wraps = [re.search(r"LC_ALL=C awk -v w=\S+ '(.*?)' >&2", open(os.path.join(ROOT, "build", "lib", f), encoding="utf-8").read(), re.S) for f in ("tar_sandbox_check.sh", "tar_sandbox_fix.sh")]
report(all(wraps) and wraps[0].group(1) == wraps[1].group(1), "وكسرُ الأسطر في الفحص والأداة نصٌّ واحد [T926]")

print("── (٢) ما يُسأل")
helper = T + "/app/bin/../chrome-sandbox"
log = logs["‏apparmor_restrict=1 ومساعدٌ root:4755 (‏/opt)"]
report(log == [f"stat -L -c %u %a {helper}", f"findmnt -n -o OPTIONS -T {helper}"],
       "‏`stat -L` ثمّ `findmnt` عن `chrome-sandbox` في مجلّد محراب، ولا يُسأل محرابٌ والمساعدُ صالح", log)
log = logs["‏ومساعدٌ بحسابك ومحرابٌ «unconfined» (بلا ملفّ)"]
report(len(log) == 2 and log[1].startswith("electron ELECTRON_RUN_AS_NODE=1 -e"),
       "ومحرابٌ يُسأل بـ‎ELECTRON_RUN_AS_NODE=1 -e‎ حين لا يصلح المساعد", log)
log = logs["‏unprivileged_userns_clone=0 وملفُّ AppArmor لا ينفع"]
report(not [c for c in log if c.startswith("electron")], "ولا يُسأل محرابٌ حين تمنع النواةُ نفسُها", log)
for label in ("لا ملفَّ في ‎/proc/sys‎ (نواةٌ قديمة)", "‏‎--no-sandbox‎ (أطفأ الحاجزَ بنفسه)", "‏MIHRAB_SKIP_SANDBOX_CHECK=1"):
    report(logs[label] == [], f"ولا يُسأل شيءٌ حين: {label}", logs[label])

print("── (٣) الأدواتُ الحقيقيّة")
if sys.platform.startswith("linux"):
    f = os.path.join(tmp, "suid")
    put(f, "", 0o4755)
    r = subprocess.run(["stat", "-L", "-c", "%u %a", f], capture_output=True, text=True)
    report(r.stdout.strip() == f"{os.getuid()} 4755", "‏`stat -L -c '%u %a'` يطبع «الرقم 4755»", r.stdout.strip())
    if shutil.which("findmnt"):
        r = subprocess.run(["findmnt", "-n", "-o", "OPTIONS", "-T", f], capture_output=True, text=True)
        report(r.returncode == 0 and re.fullmatch(r"[\w=,.:/-]+", r.stdout.strip() or "-"),
               "‏`findmnt -n -o OPTIONS -T` يطبع خياراتٍ مفصولةً بفواصل", r.stdout.strip())
    else:
        print("  ⏭  findmnt غائب: الفحصُ يتخطّاه كذلك")
else:
    print("  ⏭  ‏stat وfindmnt يُقاسان على لينكس (CI)")
js = re.search(r"\"\$ELECTRON\" -e '([^']*)'", SRC)
report(bool(js), "شيفرةُ سؤال محراب حاضرة")
node = shutil.which("node")
if js and node:
    r = subprocess.run([node, "-e", js.group(1)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    want = ""
    for f in ("/proc/self/attr/apparmor/current", "/proc/self/attr/current"):
        try:
            want = open(f, encoding="utf-8").read()
            break
        except OSError:
            pass
    report(r.returncode == 0 and r.stdout == want and not r.stderr,
           "وnode يطبع بها ما يقرؤه Python من ملفّ AppArmor في ‎/proc/self/attr‎ (أو لا شيء)", (r.returncode, r.stdout, want, r.stderr[-200:]))
    # ‏حيث AppArmor يعمل (عدّاءُ أوبنتو) فالجوابُ غيرُ فارغ، وإلّا فالقياسُ «لا شيء = لا شيء» لا يُثبت شيئًا.
    if os.path.isdir("/sys/kernel/security/apparmor"):
        report(bool(want.strip()), "وAppArmor يعمل هنا: الجوابُ غيرُ فارغ", repr(want))
    else:
        print("  ⏭  لا AppArmor هنا: الجوابُ الفارغ يُقاس على عدّاء أوبنتو (CI)")
elif js:
    report(False, "node حاضر لقياس شيفرة السؤال")
# ‏ما يربط الفحصَ بغيره: مجلّدُ البيانات (‏argv.json) ومعرّفُ الصفّ الذي يدلّ عليه الرابط.
data = json.load(open(os.path.join(ROOT, "product-overrides", "product.json"), encoding="utf-8"))["dataFolderName"]
report('"${HOME-}/%s/argv.json"' % data in SRC, f"‏argv.json في ‎~/{data}‎ كما في product.json (‏dataFolderName)", data)
pages = open(os.path.join(ROOT, "site", "sitegen", "pages.py"), encoding="utf-8").read()
report(LINK.endswith("#first-run-linux") and pages.count('id="first-run-linux"') == 1,
       "ومطويّةُ first-run-linux في صفحة التنزيل مرّةً واحدة: الرابطُ لا يبلغ أعلى الصفحة")

shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{ran - bad}/{ran}")
sys.exit(1 if bad else 0)
