# -*- coding: utf-8 -*-
"""[T150] أداةُ `mihrab-sandbox-fix` في أرشيف لينكس (‏build/lib/tar_sandbox_fix.sh): ما تكتبه وما ترفضه.

لماذا: الأداةُ تكتب بصلاحيّة المدير ملفًّا في ‎/etc/apparmor.d‎ يسمح لمحراب في مسارٍ يكتب فيه المستخدم بمساحات أسماء
المستخدم. فخطؤها مؤذٍ: مسارٌ فيه نمطٌ (‎*‎) أو سطرٌ جديدٌ يكتب في الملفّ ما لم يُرَد، ومجلّدٌ يكتب فيه غيرُك (‎/tmp‎) يعطيه
الإذن، وكتابةٌ فوق ملفٍّ لم تكتبه تكسر غيرَها، وحذفٌ بلا رأسها يحذف ما ليس لها. والقياسُ الحقيقيّ على أوبنتو 24.04
(تحميلُ الملفّ، وفتحُ محراب بحاجزه، وعودةُ الانهيار بعد الحذف) في استطلاع T150 وفي الرحلة linux-x64-tar-opt، فهنا
تُشغَّل الأداةُ نفسُها بـsh وفي PATH بدائلُ مزيّفة: لـsudo و‎apparmor_parser‎ وinstall تسجّل ما طُلب منها، ولـid وgetent وls تجيب من البيئة، و‎/etc/apparmor.d‎
و‎/proc/sys‎ تحت مجلّدٍ مؤقّتٍ في البيت (‏MIHRAB_FIX_TEST_ROOT؛ والبيتُ لأنّ الأداةَ ترفض ما تحت ‎/tmp‎):

  ‏(١) ما يحتاجه النظام: لا منع، أو لا ‎abi/4.0‎: لا تحتاج وتخرج بـ0 بلا sudo.
  ‏(٢) الكتابة: ‏sudo بالمسار الحقيقيّ للأداة (ومن رابطٍ إليها) و‎--apply‎ وحدَه [T926]، والملفُّ برأسه واسمِه من بصمة
      المسار، ويُفحص بـ‎-Q -K‎ قبل النسخ ثمّ يُحمَّل بـ‎-r‎، وما رفضه الفاحصُ لا يُكتب، وما لم يُحمَّل يُفرَّغ ويُحذف، وملفُّها
      القديمُ يُجدَّد، وsudo فاشلٌ أو ملغًى لا يكتب ولا يقول «تمّ». والثمنُ وكلمةُ المرور قبل sudo، والأمرُ بعده بمساره.
  ‏(٣) ما ترفضه، بسببه: كلُّ حرفٍ لا يُكتب في AppArmor، وحروفُ التحكّم والسطرُ الجديد، وما ليس UTF-8 (ومعه سطرٌ جديد)،
      ومجلّداتُ النظام، والمسارُ غيرُ الحقيقيّ، وما ليس محرابًا (رابطٌ، غيرُ تنفيذيّ، غيرُ ELF، بلا product.json أو هو
      رابط)، ومجلّدٌ فوقه يكتب فيه غيرُ مالكه (‎/tmp‎، كتابةُ الآخرين، وكتابةُ مجموعةٍ ليست خاصّةً
      بالمالك أو بـACL؛ والخاصّةُ ‎775‎ تُقبل)، ومجلّدُه يُقال له ‎chmod go-w‎ بين علامتَي اقتباسٍ مفردتين.
  ‏(٤) ملفٌّ لغيرها بالاسم نفسه: لا تكتب فوقه ولا تحذفه، و‎--list‎ يتجاهله.
  ‏(٥) ‏`--remove` و`--list`: بلا مسار، وبمسار المجلّد، وبمسارٍ نسبيّ و‎.‎، ومن رابطٍ إليها، وبمسار مجلّدٍ أو ملفٍّ حُذف، ولا
      sudo لما لا يُحذف، والغائبُ يُعلَّم، وبلا ملفّاتٍ يقول ذلك.
  ‏(٦) المصدرُ وأوامرُ الصفحة: ‏‎#!/bin/sh‎ وPATH الثابت وsudo بالمسار الحقيقيّ، و‏TAR_FIX_RUN/REMOVE/LIST اسمُها في
      الأرشيف وخياراتٌ تعرفها.
  ‏(٧) الحقيقيّ: ‏`apparmor_parser -Q -K` يقبل الملفَّ بمسارٍ عربيٍّ بمسافة وبكلّ حرفٍ تقبله الأداة، حيث يوجد مع ‎abi/4.0‎
      (‏عدّاء 24.04؛ وفي CI لا يُتخطّى).

  ‏(٨) منعُ النواة بغير AppArmor [T152]: نسخةٌ من chrome-sandbox للمدير ‏4755 في ‎/usr/local/lib/mihrab‎ والذي في المجلّد رابطٌ
      إليها، ولا يُعطى البتَّ إلّا ما بصمتُه بصمةُ الأرشيف، ولا مسارٌ فيه مسافة، ولا قرصٌ بـnosuid، ولا مجلّدٌ لغيرها، ولا ما ترفضه (٣)؛
      و‎--remove‎ يعيد الملفَّ ويحذف النسخة، والمديرُ لا يمسّ مجلّدًا يبدّله غيرُه، ومن قُطع لا يترك بقايا. وأنّ كروميوم يعمل بحاجزه هكذا قيس في استطلاعٍ على 24.04، وتقيسه الرحلة.
  ‏(٩) بلا طرفيّة [T151]: ‏pkexec بدل sudo، والثمنُ إشعارًا قبله، والنتيجةُ بعده، وفي الطرفيّة أو بلا شاشةٍ ‏sudo. وطرفيّةٌ فُتحت لها وحدَها تنتظر Enter.
  ‏(١٠) قائمةُ التطبيقات [T926]: ملفٌّ واحدٌ لآخر مجلّد، بأمره المهرَّب وأيقونته واسم نافذته، ولا يُكتب فوق غيره، و‎--remove‎ يزيله.
  ‏(١١) في الطرفيّة تُكسر الأسطرُ بعرضها عند المسافات [T926]، ولا يبدأ سطرٌ عربيٌّ بكلمةٍ لاتينيّة، والمسارُ والأمرُ كما هما.

    python tests/static/test_tar_sandbox_fix.py
"""
import contextlib
import hashlib
import os
import pathlib
import re
import select
import shutil
import stat
import struct
import subprocess
import sys
import tempfile
import time
import unicodedata

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
SRC_PATH = os.path.join(ROOT, "build", "lib", "tar_sandbox_fix.sh")
HELPER = b"\x7fELF chrome-sandbox"
# ‏البصمةُ كما يكتبها `fix_linux_tar` عند التغليف (ويقيسه test_linux_tar.py).
SRC = open(SRC_PATH, encoding="utf-8").read().replace("{{helper_sha}}", hashlib.sha256(HELPER).hexdigest())
HEAD = "# mihrab-sandbox-fix target: "

ran = bad = 0


def report(ok, label, detail=""):
    global ran, bad
    ran += 1
    if not ok:
        bad += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok or not detail else " — " + str(detail)))


# الأداةُ للينكس وحدَه: ‏sh من Git على ويندوز لا يرى ملفَّ ELF بلا ‎.exe‎ تنفيذيًّا، فقياسُه هناك قياسُ ويندوز لا الأداة.
# فعلى لينكس (وظيفةُ quick، أو docker: ‏`docker run --rm -v "$PWD:/w" -w /w python:3.12 python tests/static/test_tar_sandbox_fix.py`).
if os.name == "nt":
    print("  ·  لينكس وحدَه: شغّله في docker أو يقيسه CI (وظيفةُ quick)")
    sys.exit(0)
import fcntl  # noqa: E402  (لا وجودَ لها على ويندوز، وما بعدها)
import pty  # noqa: E402
import termios  # noqa: E402

SH = shutil.which("dash") or shutil.which("sh")
if not SH:
    report(False, "sh حاضر (dash على لينكس)")
    print(f"\n{ran - bad}/{ran}")
    sys.exit(1)
print("sh:", SH)

# في البيت لا ‎/tmp‎: الأداةُ ترفض مسارًا فوقه مجلّدٌ يكتب فيه كلُّ أحد. و‏realpath: الأداةُ تطلب المسارَ الحقيقيّ.
tmp = os.path.realpath(tempfile.mkdtemp(prefix=".t150-fix-", dir=os.path.expanduser("~")))
T = tmp
FAKE = os.path.join(tmp, "fake")
LOG = T + "/calls.log"
ETC = os.path.join(tmp, "root", "etc", "apparmor.d")
SYS = os.path.join(tmp, "root", "proc", "sys")
LIB = os.path.join(tmp, "root", "usr", "local", "lib", "mihrab")


def put(path, text, mode=0o755):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as h:
        h.write(text)
    os.chmod(path, mode)


# ‏sudo يسجّل وسائطَه ويشغّلها بحساب المدير المزيَّف، أو يفشل بلا تشغيلٍ مع ‎$FAKE_SUDO_FAIL‎ (كلمةُ مرورٍ خاطئة، Ctrl+C).
# ومع ‎$FAKE_SUDO_KILL‎ تصل ‏Ctrl+C إلى الأداة عند كلمة المرور، أو بعد أن انتهى ما بعدها (‏after).
# و‏id يقول ‎$FAKE_UID‎ (‏0 تحت sudo). و‏apparmor_parser يسجّل ويفشل حين يطلب ذلك ‎$FAKE_AA_FAIL‎ (‏Q للفحص، r للتحميل)،
# و‏install ينسخ وحسب (لا root على جهاز الاختبار).
put(os.path.join(FAKE, "sudo"), '#!/bin/sh\necho "sudo $*" >> "%s"\n'
    '[ -z "${FAKE_SUDO_FAIL-}" ] || { echo "sudo: 3 incorrect password attempts" >&2; exit 1; }\n'
    'if [ -n "${FAKE_SUDO_KILL-}" ]; then shift; [ "$FAKE_SUDO_KILL" != after ] || FAKE_UID=0 "$@"; kill -INT $PPID; sleep 0.2; exit 1; fi\n'
    '[ "$1" = -- ] && shift\nFAKE_UID=0 exec "$@"\n' % LOG)
put(os.path.join(FAKE, "id"), '#!/bin/sh\n[ "$1" = -u ] && echo "${FAKE_UID:-1000}"\n')
put(os.path.join(FAKE, "apparmor_parser"),
    '#!/bin/sh\necho "apparmor_parser $*" >> "%s"\n'
    'case "$1:${FAKE_AA_FAIL-}" in -Q:Q | -r:r) echo "AppArmor parser error" >&2; exit 1 ;; esac\n' % LOG)
put(os.path.join(FAKE, "install"),
    '#!/bin/sh\necho "install $*" >> "%s"\nfor a in "$@"; do src="$dst"; dst="$a"; done\n'
    'if [ "$1" = -d ]; then shift 7; mkdir -p "$@" && chmod 755 "$@"; else cp "$src" "$dst"; fi\n'
    '[ -z "${FAKE_KILL-}" ] || { kill -"$FAKE_KILL" $PPID; sleep 0.2; }\n' % LOG)
# و‎$FAKE_KILL‎ إشارةٌ تصل إلى الأداة بعد install مباشرةً (‏Ctrl+C، إغلاقُ النافذة)، و‏chmod 755 فيه لا يزيل setgid كما في الحقيقيّ.
# ‏[T152] ‏chown يسجّل ويُسقط setuid كما تفعل النواة، وfindmnt يجيب ‎$FAKE_MNT‎ (أو nosuid لما تحت ‎$FAKE_NOSUID_AT‎)، وcat يعطي
# من chrome-sandbox غيرَ ما فيه مع ‎$FAKE_SWAP‎ (مصدرٌ بُدِّل بين النسخ والبصمة). وstat يمرّ إلى الحقيقيّ، ويقول إنّ ما تحت الجذر
# المزيَّف وما تحت ‎$FAKE_ROOTED‎ للمدير، وإنّ ‎$FAKE_OTHER‎ لحسابٍ آخر (4242).
put(os.path.join(FAKE, "chown"), '#!/bin/sh\necho "chown $*" >> "%s"\nfor a in "$@"; do last="$a"; done\nchmod u-s "$last"\n' % LOG)
put(os.path.join(FAKE, "findmnt"), '#!/bin/sh\nfor a in "$@"; do last="$a"; done\n'
    'if [ -n "${FAKE_NOSUID_AT-}" ]; then case "$last" in "$FAKE_NOSUID_AT"*) echo rw,nosuid; exit ;; esac; fi\n'
    'echo "${FAKE_MNT:-rw,relatime}"\n')
put(os.path.join(FAKE, "cat"), '#!/bin/sh\nfor a in "$@"; do last="$a"; done\n'
    'if [ -n "${FAKE_SWAP-}" ]; then case "$last" in */chrome-sandbox) printf evil; exit ;; esac; fi\nexec /bin/cat "$@"\n')
put(os.path.join(FAKE, "stat"), '#!/bin/sh\nfor a in "$@"; do last="$a"; done\nu=\n'
    '[ "$1" != -L ] || last="$(readlink -f -- "$last")"\n'
    'case "$last" in "$MIHRAB_FIX_TEST_ROOT"/*) u=0 ;; esac\n'
    'if [ -n "${FAKE_ROOTED-}" ]; then case "$last" in "$FAKE_ROOTED"*) u=0 ;; esac; fi\n'
    '[ -z "${FAKE_OTHER-}" ] || [ "$last" != "$FAKE_OTHER" ] || u=4242\n'
    'if [ -n "$u" ]; then /usr/bin/stat "$@" | sed "s/^[0-9]*/$u/"\nelse exec /usr/bin/stat "$@"; fi\n')
# ‏[T151] ‏pkexec كـsudo المزيَّف بلا ‎--‎، وبرمز خروجه حين يُلغى (126)، ويسجّل هل وصل إشعارُ الثمن قبله (وينتظره
# ثانيتين: الإشعارُ في الخلفيّة). و‏notify-send يسجّل العنوانَ والنصَّ، ثمّ يبطؤ ‎$FAKE_SLOW‎ ثانية.
put(os.path.join(FAKE, "pkexec"), '#!/bin/sh\ni=0\n'
    'case "$*" in *--apply*) ;; *) i=20 ;; esac\n'
    'while [ $i -lt 20 ]; do grep -q "^notify محراب يطلب" "%s" 2>/dev/null && { echo price-first >> "%s"; break; }; i=$((i+1)); sleep 0.1; done\n'
    'while [ -n "${FAKE_IDS-}" ] && [ -z "${FAKE_SLOW-}" ] && [ $i -lt 20 ] && [ ! -s "$XDG_RUNTIME_DIR/mihrab-notify-id" ]; do i=$((i+1)); sleep 0.1; done\n'
    'echo "pkexec $*" >> "%s"\n[ -z "${FAKE_SUDO_FAIL-}" ] || exit 126\n'
    'unset DISPLAY WAYLAND_DISPLAY\nFAKE_UID=0 exec "$@"\n' % (LOG, LOG, LOG))
# ومع ‎$FAKE_IDS‎ (ملفّ) يعرف ‎-p‎ و‎-r‎ كما في 0.8: يطبع رقمًا، ويسجّل ما حلّ محلّه. وبلا ذلك فهو أقدمُ منهما فيرفضهما بلا إشعار.
put(os.path.join(FAKE, "notify-send"), '#!/bin/sh\nif [ "${7-}" = -p ]; then\n\t[ -n "${FAKE_IDS-}" ] && [ ${#9} -lt 10 ] || exit 1\n'
    '\tn="${9-}"; [ -n "$n" ] || { n=$(($(/bin/cat "$FAKE_IDS" 2>/dev/null || echo 40)+1)); echo $n > "$FAKE_IDS"; }\n\techo $n\n\techo "note-id $n ${8-new}" >> "%s"\nfi\n' % LOG +
    'printf \'notify %%s\\n\' "$5|$(printf "%%s" "$6" | tr "\\n" "~")" >> "%s"\nsleep "${FAKE_SLOW:-0}"\n' % LOG)

# و‏getent يجيب عن حسابنا ومجموعته من البيئة، لا من نظام الاختبار (مجموعةُ حساب CI الأولى ليست باسمه): ‏‎$FAKE_GR‎ سطرُ
# مجموعتنا، و‏‎$FAKE_PG‎ مجموعةُ حسابنا الأولى، و‏‎$FAKE_PW_MORE‎ حسابٌ آخر في القائمة. ومجموعةٌ غيرُها باسمٍ غيرِ اسمنا.
UID_, GID_ = os.getuid() if hasattr(os, "getuid") else 1000, os.getgid() if hasattr(os, "getgid") else 1000
put(os.path.join(FAKE, "getent"), '#!/bin/sh\nme="me:x:%d:${FAKE_PG:-%d}::/h:/bin/sh"\ncase "$1 ${2-}" in\n'
    '"passwd ") printf \'%%s\\n\' "$me" ${FAKE_PW_MORE:+"$FAKE_PW_MORE"} ;;\n"passwd %d") echo "$me" ;;\n'
    '"group %d") echo "${FAKE_GR:-me:x:%d:}" ;;\n"group "*) echo "other:x:$2:" ;;\n*) exit 2 ;;\nesac\n'
    % (UID_, GID_, UID_, GID_, GID_))

# و‏ls يمرّ إلى الحقيقيّ، ويعلّم ‎$FAKE_ACL‎ بـ‎+‎ كما يعلّم GNU ls مجلّدًا ذا ACL (لا setfacl على كلّ جهاز).
put(os.path.join(FAKE, "ls"), '#!/bin/sh\nfor a in "$@"; do last="$a"; done\n'
    'if [ -n "${FAKE_ACL-}" ] && [ "$last" = "$FAKE_ACL" ]; then /bin/ls "$@" | sed "s/^\\(..........\\)./\\1+/"\n'
    'else exec /bin/ls "$@"; fi\n')

ELF = b"\x7fELF\x02\x01\x01" + b"\0" * 57
APPS = os.path.join(tmp, "apps")


def make_app(name, elf=True, product=True, base=APPS):
    """مجلّدُ محرابٍ مزيَّف، والأداةُ فيه باسمها في الأرشيف. والأذوناتُ كما في الأرشيف (‎--mode=go-w‎)."""
    d = os.path.join(base, name)
    os.makedirs(os.path.join(d, "resources", "app"), exist_ok=True)
    for x in (base, d):
        os.chmod(x, 0o755)
    with open(os.path.join(d, "mihrab"), "wb") as h:
        h.write(ELF if elf else b"#!/bin/sh\n")
    os.chmod(os.path.join(d, "mihrab"), 0o755)
    if product:
        put(os.path.join(d, "resources", "app", "product.json"), '{\n  "applicationName": "mihrab"\n}\n', 0o644)
    put(os.path.join(d, "mihrab-sandbox-fix"), SRC)
    put(os.path.join(d, "bin", "mihrab"), "#!/bin/sh\n")
    helper_file(d)
    return d


def helper_file(d, data=HELPER):
    """‏chrome-sandbox كما يفكّه حسابُ المستخدم: ملفٌّ عاديٌّ 755، مكانَ ما كان (رابطًا أو ملفًّا)."""
    p = os.path.join(d, "chrome-sandbox")
    if os.path.lexists(p):
        os.remove(p)
    with open(p, "wb") as h:
        h.write(data)
    os.chmod(p, 0o755)


def reset_etc(abi=True, restrict="1", clone=None, maxns=None):
    shutil.rmtree(os.path.join(tmp, "root"), ignore_errors=True)
    os.makedirs(os.path.join(ETC, "abi"))
    if abi:
        put(os.path.join(ETC, "abi", "4.0"), "", 0o644)
    for rel, v in (("kernel/apparmor_restrict_unprivileged_userns", restrict),
                   ("kernel/unprivileged_userns_clone", clone), ("user/max_user_namespaces", maxns)):
        if v is not None:
            put(os.path.join(SYS, rel), v + "\n", 0o644)


def run(app, *args, uid=str(UID_), aa_fail="", tool=None, sudo_fail="", cwd=None, grp=None, gui=False, tty=False, path=None, notes=1, umask=-1):
    if os.path.exists(LOG):
        os.remove(LOG)
    env = {"PATH": path or FAKE + ":/usr/bin:/bin", "MIHRAB_FIX_TEST_ROOT": T + "/root", "FAKE_UID": uid,
           "FAKE_AA_FAIL": aa_fail, "FAKE_SUDO_FAIL": sudo_fail, "LANG": "C.UTF-8", **(grp or {})}
    tool = tool or os.path.join(app, "mihrab-sandbox-fix")
    if gui:
        env["DISPLAY"] = ":0"
    cmd = [SH, tool, *args]
    if tty:  # طرفيّةٌ تحكم العمليّة (‏‎/dev/tty‎ يُفتح)، والمخرَجُ في أنبوبٍ كما في غيرها، وEnter في مدخلها: من ينتظره خطأً يُرى ولا يعلق
        cmd = [sys.executable, "-c", "import os,fcntl,termios,sys;os.setsid();m,s=os.openpty();fcntl.ioctl(s,termios.TIOCSCTTY,0);os.write(m,b'\\n');"
               "import subprocess;sys.exit(subprocess.call(sys.argv[1:],stdin=s))", *cmd]
    r = subprocess.run(cmd, env=env, capture_output=True, timeout=60, cwd=cwd, start_new_session=not tty, umask=umask)
    if gui and notes:  # الإشعارُ في الخلفيّة: يُنتظر سطرُه
        end = time.time() + 5
        while time.time() < end and (not os.path.exists(LOG) or open(LOG, encoding="utf-8").read().count("\nnotify ") + open(LOG, encoding="utf-8").read().startswith("notify ") < notes):
            time.sleep(0.02)
    elif gui:
        time.sleep(0.3)  # ولا إشعارَ يُنتظر: مهلةٌ ليظهر ما لا ينبغي
    r.out = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
    r.calls = open(LOG, encoding="utf-8").read() if os.path.exists(LOG) else ""
    return r


def target(app):
    return app + "/mihrab"


def name_of(path):
    return "mihrab-" + hashlib.sha256(path.encode("utf-8")).hexdigest()[:16]


def profiles():
    return sorted(f for f in os.listdir(ETC) if f.startswith("mihrab-"))


def body(path):
    n = name_of(path)
    return 'profile %s "%s" flags=(unconfined) {\n  userns,\n  include if exists <local/%s>\n}\n' % (n, path, n)


# ── (١) ما يحتاجه النظام ──
print("(١) ما يحتاجه النظام")
APP = make_app("محراب تجربة")
TGT = target(APP)
RUN_CMD = '  "%s/bin/mihrab"' % APP
reset_etc(restrict="0")
r = run(APP)
report(r.returncode == 0 and "لا يحتاج" in r.out and RUN_CMD in r.out.splitlines() and "sudo" not in r.calls and not profiles(),
       "النواةُ لا تمنع: لا تحتاج، وأمرُ التشغيل سطرًا بمساره، بلا sudo ولا ملفّ", r.out + r.calls)
reset_etc(restrict=None)
r = run(APP)
report(r.returncode == 0 and "لا يحتاج" in r.out and "sudo" not in r.calls, "بلا ملفّ المنع (نواةٌ أقدم): لا تحتاج", r.out)
reset_etc(abi=False)
r = run(APP)
report(r.returncode == 0 and "لا يحتاج" in r.out and "sudo" not in r.calls,
       "بلا abi/4.0 (‏AppArmor أقدم): لا تحتاج", r.out + r.calls)

# ── (٢) الكتابة ──
print("(٢) الكتابة")
reset_etc()
r = run(APP)
f = os.path.join(ETC, name_of(TGT))
text = open(f, encoding="utf-8").read() if os.path.exists(f) else ""
self_path = APP + "/mihrab-sandbox-fix"
report(r.returncode == 0 and ("sudo -- %s --apply\n" % self_path) in r.calls,
       "‏sudo بالمسار الحقيقيّ للأداة و‎--apply‎ وحدَه (عربيٌّ بمسافة)", r.out + r.calls)
report(profiles() == [name_of(TGT)], "ملفٌّ واحدٌ اسمُه من بصمة المسار (‏sha256، ستّةَ عشرَ حرفًا)", profiles())
report(text.startswith(HEAD + TGT + "\n"), "سطرُه الأوّلُ رأسُ الأداة بالمسار", text[:200])
report(text.endswith(body(TGT)) and "\nabi <abi/4.0>,\ninclude <tunables/global>\n" in text,
       "النصُّ: ‏abi 4.0، والمسارُ بين علامتَي تنصيص، ‏unconfined وuserns وحدَهما، و‏local للمستخدم", text)
calls = r.calls.splitlines()
q = [i for i, l in enumerate(calls) if l.startswith("apparmor_parser -Q -K ")]
ins = [i for i, l in enumerate(calls) if l.startswith("install -o root -g root -m 0644 ")]
load = [i for i, l in enumerate(calls) if l == "apparmor_parser -r " + f]
report(q and ins and load and q[0] < ins[0] < load[0],
       "يُفحص بـ‎-Q -K‎ ثمّ يُنسخ root:root ‏0644 ثمّ يُحمَّل بـ‎-r‎", r.calls)
lines = r.out.splitlines()
report("تمّ. شغّله الآن، وكلّما أردته:" in lines and "Done. Run it now, and whenever you want:" in lines
       and lines[-1] == RUN_CMD, "يقول تمّ، ثمّ أمرُ التشغيل سطرًا أخيرًا بمساره بين علامتَي تنصيص", r.out)
pre = r.out.split("كُتب الملفّ")[0]
report("ما وُضع مكانَه بعدُ ناله" in pre and "كطرفيّته وإضافاته" in pre and "أوبنتو 22.04" in pre
       and "anything later put in its place" in pre and "programs Mihrab starts" in pre and "Ubuntu 22.04" in pre,
       "يقول الثمنَ قبل sudo بالعربيّة والإنجليزيّة: المسارُ، وما يشغّله محراب، وأوبنتو 22.04", pre)
report("كلمةَ مرور حسابك" in pre and "Ctrl+C" in pre, "ويقول قبل sudo إنّ كلمةَ المرور تُطلب وكيف يُلغى", pre)
# ومن رابطٍ رمزيٍّ إليها (‏~/bin/mihrab-sandbox-fix مثلًا): ‏sudo بمسارها الحقيقيّ، والمسارُ مسارُ محراب بجانبها لا بجانب الرابط.
LINK = os.path.join(tmp, "link-to-fix")
os.symlink(os.path.join(APP, "mihrab-sandbox-fix"), LINK)
reset_etc()
r = run(APP, tool=LINK)
report(r.returncode == 0 and ("sudo -- %s --apply\n" % self_path) in r.calls and profiles() == [name_of(TGT)],
       "ومن رابطٍ رمزيٍّ إليها: ‏sudo بمسارها الحقيقيّ ومحرابُ مجلّدها", r.out + r.calls)
# وملفُّها القديم (أداةٌ أقدم) يُجدَّد ويُحمَّل، لا يُترك.
put(f, HEAD + TGT + "\nprofile old {}\n", 0o644)
r = run(APP)
report(r.returncode == 0 and profiles() == [name_of(TGT)] and open(f, encoding="utf-8").read().endswith(body(TGT))
       and ("apparmor_parser -r " + f) in r.calls, "ملفُّها القديمُ بنصٍّ آخر: يُكتب فوقه ويُحمَّل", r.out + r.calls)
reset_etc()
r = run(APP, sudo_fail="1")
report(r.returncode != 0 and not profiles() and "تمّ" not in r.out and "لم يُكتب شيء" in r.out and "sudo" in r.out,
       "‏sudo فاشلٌ أو ملغًى: لا يُكتب شيء، ولا «تمّ»، ويقول لماذا", r.out + r.calls)
reset_etc()
r = run(APP, aa_fail="Q")
report(r.returncode != 0 and not profiles() and "install" not in r.calls and "رفض apparmor_parser" in r.out,
       "رفضه الفاحص (‎-Q‎): لا يُكتب شيء", r.out + r.calls)
r = run(APP, aa_fail="r")
report(r.returncode != 0 and not profiles() and "حُذف" in r.out
       and ("apparmor_parser -R " + f) in r.calls,
       "لم يُحمَّل (‎-r‎): يُفرَّغ ما كان بالاسم نفسِه من النواة ويُحذف الملفّ", r.out + r.calls)
reset_etc()
r = run(APP, uid="0")
report(r.returncode == 0 and "sudo" not in r.calls and profiles() == [name_of(TGT)] and "بحسابك" in r.out
       and r.out.splitlines()[-1] == RUN_CMD, "بالمدير مباشرةً: يكتب بلا sudo، ويقول شغّله بحسابك بالأمر", r.out + r.calls)
r = run(APP, "--apply", TGT)
report(r.returncode != 0 and "للمدير وحدَه" in r.out, "‏‎--apply‎ بلا مدير يُرفض", r.out)
reset_etc()
r = run(APP, "--apply", uid="0")
report(r.returncode == 0 and profiles() == [name_of(TGT)], "‏‎--apply‎ بلا مسار: محرابُ مجلّد الأداة", r.out)
for o in ("--apply", "--apply-helper", "--remove-root"):
    r = run(APP, o, TGT, TGT, uid="0")
    report(r.returncode != 0 and "مسارًا واحدًا" in r.out, "و‎%s‎ بمسارين يُرفض" % o, r.out)
r = run(APP, "--bogus")
report(r.returncode != 0 and "لا يُعرف" in r.out, "خيارٌ لا يُعرف يُرفض", r.out)
r = run(APP, "--help")
help_lines = r.stdout.decode("utf-8").splitlines()
report(r.returncode == 0 and "  ./mihrab-sandbox-fix --remove" in help_lines and "  ./mihrab-sandbox-fix --list" in help_lines
       and "  ./mihrab-sandbox-fix" in help_lines and "Removes the permission" in r.out,
       "‏‎--help‎: كلُّ أمرٍ سطرًا وحدَه، والشرحُ بالعربيّة والإنجليزيّة", r.out)

# ── (٣) ما ترفضه، بسببه ──
print("(٣) ما ترفضه")
reset_etc()
for ch in ['"', "\\", "*", "?", "[", "]", "{", "}", "^", "@"]:
    r = run(APP, "--apply", "/home/u/a%sb/mihrab" % ch, uid="0")
    report(r.returncode != 0 and not profiles() and "apparmor_parser" not in r.calls and "لا تقبله هذه الأداة" in r.out,
           "مسارٌ فيه ‎%s‎ يُرفض قبل الفاحص، بسببه" % ch, r.out + r.calls)
for ch, label in (("\t", "جدولة"), ("\r", "CR"), ("\x01", "‏0x01"), ("\x7f", "‏0x7F"), ("\n", "سطرٌ جديد"),
                  ("\n  capability,\n", "سطرٌ جديدٌ بقاعدة")):
    r = run(APP, "--apply", "/home/u/a%sb/mihrab" % ch, uid="0")
    report(r.returncode != 0 and not profiles() and "تحكّم" in r.out, "مسارٌ فيه %s يُرفض، بسببه" % label, r.out)
for raw, label in ((b"/home/u/\xff/mihrab", "بايتٌ لا يُقرأ"), (b"/home/u/ok\n/\xff/mihrab", "سطرٌ جديدٌ ثمّ بايتٌ لا يُقرأ")):
    p = subprocess.run([SH, APP + "/mihrab-sandbox-fix", "--apply", raw],
                       env={"PATH": FAKE + ":/usr/bin:/bin", "MIHRAB_FIX_TEST_ROOT": T + "/root", "FAKE_UID": "0"},
                       capture_output=True)
    err = p.stderr.decode("utf-8", "replace")
    # ‏وحدَه: بسبب الترميز. ومع سطرٍ جديد: بأيّهما.
    why = ("UTF-8" in err) if b"\n" not in raw else ("UTF-8" in err or "تحكّم" in err)
    report(p.returncode != 0 and why and not profiles(), "مسارٌ فيه %s يُرفض، بسببه" % label, err)
r = run(APP, "--apply", "home/u/mihrab", uid="0")
report(r.returncode != 0 and "مطلقًا" in r.out, "مسارٌ نسبيٌّ يُرفض", r.out)
for p in ("/usr/share/mihrab/mihrab", "/etc/x/mihrab", "/snap/mihrab/mihrab", "/proc/1/mihrab", "/lib/mihrab/mihrab"):
    r = run(APP, "--apply", p, uid="0")
    report(r.returncode != 0 and "مجلّدٍ للنظام" in r.out and not profiles(), "‏%s مجلّدٌ للنظام: يُرفض" % p, r.out)
for p, label in ((APP.replace("/", "//", 1) + "/mihrab", "‎//‎"), (APP + "/../" + os.path.basename(APP) + "/mihrab", "‎..‎")):
    r = run(APP, "--apply", p, uid="0")
    report(r.returncode != 0 and "مسارَه الحقيقيّ" in r.out and not profiles(), "مسارٌ فيه %s ليس الحقيقيّ: يُرفض" % label, r.out)
r = run(APP, "--apply", T + "/apps/لا شيء/mihrab", uid="0")
report(r.returncode != 0 and "لا ملفَّ mihrab" in r.out and not profiles(), "لا mihrab في المسار: يُرفض", r.out)
for name, how, want, label in (
        ("رابط", lambda d: (os.remove(d + "/mihrab"), os.symlink(APP + "/mihrab", d + "/mihrab")), "لا ملفَّ mihrab", "‏mihrab رابطٌ رمزيّ"),
        ("غير-تنفيذيّ", lambda d: os.chmod(d + "/mihrab", 0o644), "لا ملفَّ mihrab", "‏mihrab غيرُ تنفيذيّ"),
        ("ليس-برنامجًا", lambda d: None, "ELF", "‏mihrab ليس ELF"),
        ("منتج-رابط", lambda d: (os.rename(d + "/resources/app/product.json", d + "/p.json"),
                                 os.symlink(d + "/p.json", d + "/resources/app/product.json")), "product.json",
         "‏product.json رابطٌ رمزيّ"),
        ("بلا-منتج", lambda d: None, "product.json", "بلا product.json لمحراب"),
        ("منتجٌ-آخر", lambda d: put(d + "/resources/app/product.json", '{\n  "applicationName": "code"\n}\n', 0o644),
         "product.json", "‏product.json لبرنامجٍ آخر")):
    d = make_app(name, elf=(name != "ليس-برنامجًا"), product=(name != "بلا-منتج"))
    how(d)
    r = run(d)
    report(r.returncode != 0 and want in r.out and "لا يبدو هذا مجلّدَ محراب" in r.out and "sudo" not in r.calls
           and not profiles(), "%s: يُرفض قبل sudo، بسببه" % label, r.out + r.calls)
    r = run(d, "--apply", target(d), uid="0")
    report(r.returncode != 0 and want in r.out and not profiles(), "%s: والمديرُ يعيد الفحصَ نفسَه (‏‎--apply‎)" % label, r.out)
STAR = make_app("a*b")
r = run(STAR)
report(r.returncode != 0 and "sudo" not in r.calls and not profiles() and "لا تقبله هذه الأداة" in r.out,
       "مجلّدُ الأداة نفسُه فيه ‎*‎: يُرفض قبل sudo، بسببه", r.out + r.calls)
# ومجلّدٌ فوقه يكتب فيه غيرُ مالكه: ‏‎/tmp‎ (كلُّ أحد، لزوق)، ومجلّدٌ ومحرابٌ يكتب فيهما الآخرون، وكتابةُ مجموعةٍ ليست خاصّةً
# بالمالك (اسمٌ غيرُ اسمه، أو عضوٌ فيها، أو ليست مجموعتَه الأولى، أو هي الأولى لحسابٍ آخر).
SHARED = tempfile.mkdtemp(prefix="t150-shared-", dir="/tmp")
os.chmod(SHARED, 0o755)
IN_TMP = make_app("محراب", base=SHARED)
NOT_OWN = (("مجموعةٌ باسمٍ غيرِ اسمه", {"FAKE_GR": "staff:x:%d:" % GID_}),
           ("مجموعتُه وفيها عضوٌ آخر", {"FAKE_GR": "me:x:%d:bob" % GID_}),
           # وحسابٌ آخر مجموعتُه الأولى هي، فالعددُ واحدٌ ولا يكشفها إلّا فحصُ مجموعته هو.
           ("مجموعةٌ باسمه ليست مجموعتَه الأولى",
            {"FAKE_PG": "99999", "FAKE_PW_MORE": "bob:x:2000:%d::/h:/bin/sh" % GID_}),
           ("مجموعتُه وهي الأولى لحسابٍ آخر", {"FAKE_PW_MORE": "bob:x:2000:%d::/h:/bin/sh" % GID_}))
CASES = [(None, None, "تحت ‎/tmp‎", None), (APPS, 0o757, "مجلّدٌ فوقه يكتب فيه الآخرون", None),
         (TGT, 0o757, "‏mihrab يكتب فيه الآخرون", None)]
CASES += [(APPS, 0o775, "مجلّدٌ فوقه تكتب فيه " + label, grp) for label, grp in NOT_OWN]
CASES += [(TGT, 0o775, "‏mihrab تكتب فيه " + NOT_OWN[0][0], NOT_OWN[0][1])]
# ومجموعتُه الخاصّة ومعها ACL: خانةُ المجموعة قناعُه، فقد يكتب فيه حسابٌ آخر.
CASES += [(APPS, 0o775, "مجلّدٌ فوقه لمجموعته الخاصّة وفيه ACL", {"FAKE_ACL": APPS})]
# ومجلّدٌ فوقه يملكه حسابٌ عاديٌّ آخر، ولا يكتب فيه غيرُه: يبدّل ما فيه متى شاء. ولا يُقال لك ‎chmod‎ لما ليس لك.
reset_etc()
r = run(APP, grp={"FAKE_OTHER": APPS})
report(r.returncode != 0 and "يكتب غيرُك" in r.out and "انقل المجلّد" in r.out and "chmod" not in r.out and "sudo" not in r.calls
       and not profiles(), "مجلّدٌ فوقه لحسابٍ آخر ‏755: يُرفض قبل sudo، ويُقال انقله", r.out + r.calls)
for path, mode, label, grp in CASES:
    reset_etc()
    if path:
        os.chmod(path, mode)
    app = IN_TMP if path is None else APP
    r = run(app, grp=grp)
    r2 = run(app, "--apply", target(app), uid="0", grp=grp)
    hint = "  chmod go-w '%s'" % path
    report(r.returncode != 0 and r2.returncode != 0 and "يكتب غيرُك" in r.out and "يكتب غيرُك" in r2.out
           and "sudo" not in r.calls and not profiles(), "%s: يُرفض قبل sudo وبعده، بسببه" % label, r.out + r2.out)
    # ومجلّدُه يُصلَح بأمرٍ على سطره، و‏‎/tmp‎ (للمدير) يُنقل منه ولا يُمسّ.
    report((hint in r.out.splitlines()) == (path is not None) and ("انقل المجلّد" in r.out) == (path is None)
           and ("  /tmp" in r.out.splitlines()) == (path is None),
           "%s: ويقول كيف يُصلَح" % label, r.out)
    if path:
        os.chmod(path, 0o755)
# وأمرُ الإصلاح يُلصق كما هو: مجلّدٌ في اسمه ‎$‎ و‏‎`‎ و‏‎'‎ (مسموحةٌ في المسار) يصل إلى chmod باسمه لا بما يمدّه الشلّ.
reset_etc()
ODD = make_app("a$HOME`id`'b")
os.chmod(ODD, 0o757)
r = run(ODD)
line = next((l for l in r.out.splitlines() if l.startswith("  chmod go-w ")), "")
back = subprocess.run([SH, "-c", "printf %s " + line[len("  chmod go-w "):]], capture_output=True).stdout.decode("utf-8")
report(r.returncode != 0 and back == ODD, "أمرُ chmod لمجلّدٍ في اسمه ‎$‎ و‏‎`‎ و‏‎'‎: يُلصق فيصل باسمه", r.out + "\n" + back)
shutil.rmtree(ODD, ignore_errors=True)
# ومجموعتُه الخاصّة (‏umask ‏002 في أوبنتو) تكتب في المجلّد وفي محراب: يُقبل.
for path, label in ((APPS, "مجلّدٌ فوقه ‎775‎ لمجموعته الخاصّة"), (TGT, "‏mihrab ‎775‎ لمجموعته الخاصّة")):
    reset_etc()
    os.chmod(path, 0o775)
    r = run(APP)
    report(r.returncode == 0 and "يكتب غيرُك" not in r.out and profiles() == [name_of(target(APP))],
           "%s: يُقبل ويُكتب الإذن" % label, r.out + r.calls)
    os.chmod(path, 0o755)
shutil.rmtree(SHARED, ignore_errors=True)

# ── (٤) ملفٌّ لغيرها بالاسم نفسه ──
print("(٤) ملفٌّ لغيرها")
reset_etc()
foreign = os.path.join(ETC, name_of(TGT))
put(foreign, "# كتبه غيرُها\nprofile x {}\n", 0o644)
r = run(APP)
report(r.returncode != 0 and open(foreign, encoding="utf-8").read().startswith("# كتبه غيرُها")
       and "لا يُكتب فوقه" in r.out, "لا تكتب فوق ملفٍّ لم تكتبه", r.out)
r = run(APP, "--remove")
report(r.returncode != 0 and os.path.exists(foreign) and "لا يُحذف" in r.out and "sudo" not in r.calls,
       "ولا تحذفه، ولا تطلب sudo لذلك", r.out + r.calls)
put(foreign, HEAD + "/home/other/mihrab\n", 0o644)
r = run(APP)
report(r.returncode != 0 and open(foreign, encoding="utf-8").read().startswith(HEAD + "/home/other/")
       and "لا يُكتب فوقه" in r.out, "ولا ملفًّا برأسها لمسارٍ آخر", r.out)
put(os.path.join(ETC, "mihrab-foreign"), "# ليس لها\n", 0o644)
r = run(APP, "--list")
report("/home/other/mihrab" in r.out and "ليس لها" not in r.out and "mihrab-foreign" not in r.out,
       "‏‎--list‎ يقرأ رؤوسَها وحدَها", r.out)

# ── (٥) ‏--remove و--list ──
print("(٥) ‏--remove و--list")
reset_etc()
r = run(APP, "--list")
report(r.returncode == 0 and "لا ملفّاتٍ كتبتها" in r.out, "‏‎--list‎ بلا ملفّات: يقول ذلك", r.out)
run(APP)
r = run(APP, "--list")
report(r.returncode == 0 and r.out.strip() == TGT, "‏‎--list‎: المسارُ وحدَه", r.out)
r = run(APP, "--remove")
report(r.returncode == 0 and not profiles() and ("sudo -- %s --remove-root\n" % self_path) in r.calls
       and ("apparmor_parser -R " + ETC + "/" + name_of(TGT)) in r.calls and ("  " + APP) in r.out.splitlines(),
       "‏‎--remove‎ بلا مسار: ملفُّ هذا المجلّد، يُفرَّغ من النواة ثمّ يُحذف، ويسمّي المجلّدَ الذي يُحذف الآن", r.out + r.calls)
r = run(APP, "--remove")
report(r.returncode != 0 and "لا إذنَ لهذا المسار" in r.out and "sudo" not in r.calls,
       "ومرّةً ثانية: لا إذن، ولا sudo", r.out + r.calls)
for args, cwd, label in (((APP,), None, "بمسار المجلّد"), (("mihrab",), APP, "بمسارٍ نسبيّ"), ((".",), APP, "بـ‎.‎"),
                         ((), None, "من رابطٍ إليها")):
    run(APP)
    r = run(APP, "--remove", *args, cwd=cwd, tool=LINK if label == "من رابطٍ إليها" else None)
    report(r.returncode == 0 and not profiles() and "--remove-root\n" in r.calls, "‏‎--remove‎ %s" % label, r.out + r.calls)
run(APP)
r = run(APP, "--remove", sudo_fail="1")
report(r.returncode != 0 and profiles() == [name_of(TGT)], "‏‎--remove‎ وsudo فاشل: يبقى الإذن", r.out)
run(APP, "--remove")
GONE = make_app("سيُحذف")
GONE2 = make_app("سيُحذف-٢")
run(GONE)
run(GONE2)
other_tool = os.path.join(tmp, "fx")
put(other_tool, SRC)
shutil.rmtree(GONE)
shutil.rmtree(GONE2)
r = run(APP, "--list")
report(target(GONE) in r.out and "غائب" in r.out, "‏‎--list‎ يعلّم ما حُذف مجلّدُه", r.out)
r = run(APP, "--remove", target(GONE), tool=other_tool)
r2 = run(APP, "--remove", GONE2, tool=other_tool)
report(r.returncode == 0 and r2.returncode == 0 and not profiles(),
       "‏‎--remove‎ لملفٍّ ولمجلّدٍ حُذفا، من أداةٍ في مكانٍ آخر", r.out + r.calls + r2.out)
r = run(APP, "--remove-root", TGT)
report(r.returncode != 0 and "للمدير وحدَه" in r.out, "‏‎--remove-root‎ بلا مدير يُرفض", r.out)
r = run(APP, "--remove-root", "/home/a*b/mihrab", uid="0")
report(r.returncode != 0 and "لا تقبله هذه الأداة" in r.out, "‏‎--remove-root‎ يعيد فحصَ المسار", r.out)
r = run(APP, "--remove", "/home/a*b/mihrab")
report(r.returncode != 0 and "sudo" not in r.calls, "‏‎--remove‎ لمسارٍ فيه ‎*‎ يُرفض قبل sudo", r.out)

# ── (٦) المصدرُ وأوامرُ الصفحة ──
print("(٦) المصدرُ وأوامرُ الصفحة")
report(SRC.startswith("#!/bin/sh\n") and "\r" not in SRC, "‏‎#!/bin/sh‎ ونهاياتُ أسطر لينكس", SRC[:30])
report("\tPATH=/usr/sbin:/usr/bin:/sbin:/bin\n" in SRC and SRC.count("PATH=") == 1,
       "بلا وضع الاختبار: PATH ثابتٌ للنظام، ولا إسنادَ آخرَ له", "")
report(SRC.count('_me="$(readlink -f -- "$0")"') == 1 and '"$0"' not in SRC.replace('$(readlink -f -- "$0")', ""),
       "‏sudo وpkexec بالمسار الحقيقيّ للأداة لا ‎$0‎", "")
sys.path[:0] = [os.path.join(ROOT, "site"), os.path.join(ROOT, "build", "lib")]
from sitegen import pages  # noqa: E402
PKG = open(os.path.join(ROOT, "build", "package_assets.sh"), encoding="utf-8").read()
report('local out="$2/mihrab-sandbox-fix"' in PKG and pages.TAR_FIX_RUN == "./mihrab-sandbox-fix",
       "أمرُ الصفحة ‎./mihrab-sandbox-fix‎ هو اسمُها في الأرشيف (‏fix_linux_tar)", pages.TAR_FIX_RUN)
for cmd in (pages.TAR_FIX_REMOVE, pages.TAR_FIX_LIST):
    opt = cmd.split(" ", 1)
    report(opt[0] == pages.TAR_FIX_RUN and len(opt) == 2 and ("\n\t%s)\n" % opt[1]) in SRC,
           "وأمرُ الصفحة ‎%s‎ خيارٌ تعرفه الأداة" % cmd, cmd)

# ── (٧) الحقيقيّ ──
print("(٧) ‏apparmor_parser الحقيقيّ")
real = shutil.which("apparmor_parser") or ("/usr/sbin/apparmor_parser" if os.path.exists("/usr/sbin/apparmor_parser") else None)
real_ran = False
if real and os.path.exists("/etc/apparmor.d/abi/4.0"):
    real_ran = True
    reset_etc()
    run(APP, uid="0")
    f = os.path.join(ETC, profiles()[0]) if profiles() else ""
    p = subprocess.run([real, "-Q", "-K", f], capture_output=True, text=True) if f else None
    report(p is not None and p.returncode == 0, "‏apparmor_parser -Q -K يقبل الملفَّ بمسارٍ عربيٍّ بمسافة",
           p and (p.stdout + p.stderr))
    # وكلُّ حرفٍ لا ترفضه الأداةُ يقبله الفاحص: ما تسمح به مقيسٌ لا مظنون.
    for ch in "#,()!'$%&+=~<>|:;-_.":
        reset_etc()
        d = make_app("a%sb" % ch)
        run(d, uid="0")
        f = os.path.join(ETC, profiles()[0]) if profiles() else ""
        p = subprocess.run([real, "-Q", "-K", f], capture_output=True, text=True) if f else None
        report(p is not None and p.returncode == 0, "‏apparmor_parser -Q -K يقبل مسارًا فيه ‎%s‎" % ch,
               p and (p.stdout + p.stderr) or "لم يُكتب")
        shutil.rmtree(d, ignore_errors=True)
else:
    print("  ·  لا apparmor_parser مع abi/4.0 هنا: يُقاس على عدّاء أوبنتو 24.04")
# ‏في CI (وظيفةُ quick على ubuntu-latest) لا يُتخطّى: تخطٍّ صامتٌ يُبقي الفاحصَ الحقيقيَّ بلا قياس.
report(not os.environ.get("CI") or real_ran, "في CI قِيس apparmor_parser الحقيقيّ لا تُخطّي")

# ── (٨) منعُ النواة بغير AppArmor [T152] ──
print("(٨) منعُ النواة: نسخةُ المساعد")
K = make_app("نواة")
KT = target(K)
KL = os.path.join(K, "chrome-sandbox")
KD = os.path.join(LIB, name_of(KT))
KC = os.path.join(KD, "chrome-sandbox")
link_of = lambda p: os.readlink(p) if os.path.islink(p) else None
mode = lambda p: oct(os.stat(p).st_mode & 0o7777)
clean = lambda: not os.path.lexists(KD) and not os.path.islink(KL)
for kw, label in (({"clone": "0"}, "unprivileged_userns_clone=0"), ({"maxns": "0"}, "max_user_namespaces=0"),
                  ({"clone": "0", "restrict": "1"}, "‏clone=0 مع منع AppArmor")):
    reset_etc(**kw)
    helper_file(K)
    r = run(K)
    report(r.returncode == 0 and ("sudo -- %s/mihrab-sandbox-fix --apply-helper\n" % K) in r.calls and not profiles()
           and os.path.isfile(KC) and mode(KC) == "0o4755" and open(KC, "rb").read() == HELPER
           and link_of(KL) == KC and r.out.splitlines()[-1] == '  "%s/bin/mihrab"' % K,
           "‏%s: نسخةٌ ‏4755، والذي في المجلّد رابطٌ إليها، ولا ملفَّ AppArmor" % label, r.out + r.calls)
report(sorted(os.listdir(KD)) == ["chrome-sandbox", "target"] and mode(KD) == "0o755" and mode(LIB) == "0o755"
       and open(os.path.join(KD, "target"), encoding="utf-8").read() == HEAD + KT + "\n" and "mihrab-new" not in "".join(os.listdir(K)),
       "والمجلّدُ ‏755 فيه النسخةُ ورأسُها بالمسار وحدَهما، ولا بقايا", os.listdir(KD))
report("chown root:root " in r.calls and "setuid" in r.out.split("كُتبت نسخةُ")[0] and "Run the tool again" in r.out,
       "والنسخةُ root:root، ويقول قبل sudo ما يضعه، وأنّ الإصدارَ الأحدث يعيد تشغيلها", r.out + r.calls)
r = run(K)
report(r.returncode == 0 and "sudo" not in r.calls and "كما يلزم" in r.out, "ومرّةً ثانية: لا يلزم شيء، ولا sudo", r.out + r.calls)
helper_file(K)  # فكُّ إصدارٍ أحدث فوقه: ملفٌّ مكانَ الرابط
r = run(K)
report(r.returncode == 0 and os.path.islink(KL) and "sudo" not in r.calls, "وبعد فكّ الإصدار نفسِه فوقه: تعيد الرابطَ بلا كلمة مرور", r.out + r.calls)
helper_file(K)
os.remove(KC)
with open(KC, "wb") as h:  # نسخةُ إصدارٍ أقدم
    h.write(b"\x7fELF old")
os.chmod(KC, 0o4755)
r = run(K)
report(r.returncode == 0 and os.path.islink(KL) and "sudo" in r.calls and open(KC, "rb").read() == HELPER, "وبعد فكّ إصدارٍ أحدث: تُجدَّد النسخة", r.out + r.calls)
r = run(APP, "--list")
report(r.out.strip() == KT, "‏‎--list‎ يعرض مسارَها", r.out)
r = run(K, "--remove", sudo_fail="1")
report(r.returncode != 0 and os.path.islink(KL) and os.path.isfile(KC) and "chrome-sandbox.mihrab-new" not in os.listdir(K),
       "‏‎--remove‎ وsudo فاشل: كلُّ شيءٍ كما كان، ولا بقايا", r.out)
r = run(K, "--remove")
report(r.returncode == 0 and not os.path.exists(LIB) and not os.path.islink(KL) and open(KL, "rb").read() == HELPER and mode(KL) == "0o755",
       "‏‎--remove‎: تُحذف النسخةُ ومجلّدُها، ويعود chrome-sandbox ملفًّا عاديًّا ‏755", r.out + r.calls)
r = run(K)
gone = make_app("نواة-تُحذف")
run(gone)
shutil.rmtree(gone)
r = run(APP, "--remove", gone, tool=other_tool)
report(r.returncode == 0 and not os.path.exists(os.path.join(LIB, name_of(target(gone)))) and os.path.isfile(KC),
       "‏‎--remove‎ لمجلّدٍ حُذف: نسختُه وحدَها، ونسخةُ غيره تبقى", r.out + r.calls)
run(K, "--remove")
helper_file(K, b"\x7fELF evil")
r = run(K)
report(r.returncode != 0 and "ليس الذي في هذا الأرشيف" in r.out and not os.path.exists(KC) and not os.path.islink(KL)
       and "chown" not in r.calls and not os.path.exists(LIB),
       "‏chrome-sandbox بُدِّل: لا يُعطى بتَّ setuid، ولا رابط، ولا بقايا", r.out + r.calls)
helper_file(K)
r = run(K)
report(r.returncode == 0 and os.path.islink(KL), "ومحاولةٌ بعد الفشل تنجح", r.out + r.calls)
run(K, "--remove")
r = run(K, grp={"FAKE_MNT": "rw,nosuid,nodev"})
report(r.returncode != 0 and "nosuid" in r.out and clean() and not os.path.exists(LIB), "‏‎/usr/local‎ بـnosuid: يُرفض، ولا بقايا", r.out + r.calls)
r = run(APP)
r2 = run(APP, "--apply-helper", TGT, uid="0")
report(r.returncode != 0 and r2.returncode != 0 and "مسافة" in r.out and "مسافة" in r2.out and "sudo" not in r.calls
       and not os.path.exists(LIB), "مسارٌ فيه مسافة: يُرفض قبل sudo وبعده", r.out + r2.out)
put(os.path.join(KD, "x"), "لغيرها\n", 0o644)
r = run(K)
r2 = run(K, "--remove")
report(r.returncode != 0 and "لا يُكتب فوقه" in r.out and r2.returncode != 0 and "لا يُحذف" in r2.out
       and os.listdir(KD) == ["x"], "ومجلّدٌ بالاسم نفسِه لم تكتبه: لا تكتب فيه ولا تحذفه", r.out + r2.out)
shutil.rmtree(LIB)
r = run(K, "--apply-helper", KT)
report(r.returncode != 0 and "للمدير وحدَه" in r.out and clean(), "‏‎--apply-helper‎ بلا مدير يُرفض", r.out)
# والمديرُ لا يكتب في مجلّد محراب ولا يحذف منه إن كان لحسابٍ آخر: صاحبُه يضع مكانَ ما يُكتب رابطًا إلى ملفٍّ للنظام.
VICTIM = os.path.join(tmp, "victim")
put(VICTIM, "سرّ", 0o600)
PLANT = KL + ".mihrab-new"
os.symlink(VICTIM, PLANT)
same = lambda: os.path.islink(PLANT) and open(VICTIM, encoding="utf-8").read() == "سرّ" and mode(VICTIM) == "0o600"
r = run(K, uid="0")
report(r.returncode == 0 and "sudo" not in r.calls and mode(KC) == "0o4755" and not os.path.islink(KL) and same()
       and "بقي أن تشغّل الأداةَ بحسابك" in r.out and r.out.splitlines()[-1] == '  "%s/mihrab-sandbox-fix"' % K,
       "بالمدير مباشرةً في مجلّد حسابٍ آخر: النسخةُ وحدَها، ولا يمسّ المجلّد، ويقول ما بقي", r.out + r.calls)
r = run(K)
report(r.returncode == 0 and "sudo" not in r.calls and os.path.islink(KL) and not os.path.lexists(PLANT)
       and open(VICTIM, encoding="utf-8").read() == "سرّ", "ثمّ بحسابك: الرابطُ بلا كلمة مرور", r.out + r.calls)
os.symlink(VICTIM, PLANT)
r = run(K, "--remove", uid="0")
report(r.returncode == 0 and not os.path.exists(LIB) and link_of(KL) == KC and same() and "وبقي chrome-sandbox" in r.out,
       "و‎--remove‎ بالمدير كذلك: النسخةُ تُحذف، ولا يمسّ المجلّد، ويقول إنّ الرابطَ بقي", r.out + r.calls)
os.remove(PLANT)
helper_file(K)
run(K)
r = run(K, "--remove", uid="0", grp={"FAKE_ROOTED": K})
report(r.returncode == 0 and os.path.islink(KL), "ومجلّدٌ للمدير فوقه مجلّدٌ لحسابٍ آخر: لا يمسّه كذلك", r.out + r.calls)
helper_file(K)
# ومجلّدٌ هو وما فوقه للمدير (‏‎/opt‎) على قرصٍ بـnosuid: المساعدُ فيه للمدير ولا يعمل، فتضع النسخةَ ويكتب المديرُ الرابط.
ALL = {"FAKE_ROOTED": "/"}
os.chmod(KL, 0o4755)
r = run(K, grp=ALL)
report(r.returncode == 0 and "كما يلزم" in r.out and "sudo" not in r.calls, "مساعدٌ للمدير في ‎/opt‎: لا يلزم شيء", r.out + r.calls)
os.chmod(K, 0o555)
r = run(K, grp={**ALL, "FAKE_NOSUID_AT": K})
report("كما يلزم" not in r.out and "sudo" in r.calls and os.path.isfile(KC), "وعلى قرصٍ بـnosuid: تُوضع النسخة", r.out + r.calls)
report(r.returncode != 0 and not os.path.islink(KL) and "ولم يُكتب الرابط" in r.out and ('  "%s/mihrab-sandbox-fix" --remove' % K) in r.out.splitlines(),
       "ومجلّدٌ لا يُكتب فيه: يقول إنّ النسخةَ بقيت وكيف تُزال", r.out)
os.chmod(K, 0o755)
r = run(K, "--apply-helper", KT, uid="0", grp={**ALL, "FAKE_NOSUID_AT": K})
report(r.returncode == 0 and os.path.islink(KL), "والمديرُ يكتب الرابطَ في مجلّده", r.out + r.calls)
r = run(K, "--remove", uid="0", grp=ALL)
report(r.returncode == 0 and not os.path.islink(KL) and open(KL, "rb").read() == HELPER and not os.path.exists(LIB) and "وبقي" not in r.out,
       "ويزيله منه", r.out + r.calls)
# ورابطٌ وضعه المستخدمُ إلى غير نسختها: ليس لها، فلا يُمسّ.
helper_file(K)
run(K)
os.remove(KL)
os.symlink(VICTIM, KL)
r = run(K, "--remove")
report(r.returncode == 0 and link_of(KL) == VICTIM and not os.path.exists(LIB), "ورابطٌ إلى غير نسختها: ‎--remove‎ لا يمسّه", r.out + r.calls)
helper_file(K)
# ‏‎/usr/local/lib‎ في دبيان ‏2775: المجلّدان ‏755 بلا setgid. و‏umask ‏077 للمدير: الرأسُ يقرؤه حسابُك.
os.makedirs(os.path.dirname(LIB), exist_ok=True)
os.chmod(os.path.dirname(LIB), 0o2775)
r = run(K, umask=0o077)
report(r.returncode == 0 and mode(LIB) == "0o755" and mode(KD) == "0o755", "تحت مجلّدٍ ‏2775: يرث setgid فيُزال", r.out + r.calls)
report(mode(os.path.join(KD, "target")) == "0o644" and mode(KC) == "0o4755", "وبـumask ‏077: الرأسُ ‏644 يقرؤه ‎--list‎", r.out)
report(("install -d -o root -g root -m 0755 %s %s\n" % (LIB, KD)) in r.calls, "والمجلّدان root:root", r.calls)
run(K, "--remove")
# ومن قُطع بعد إنشاء المجلّد لا يترك شيئًا، ومن قُتل ترك مجلّدًا فارغًا: لا يمنع بعده.
for sig in ("INT", "TERM", "HUP"):
    r = run(K, grp={"FAKE_KILL": sig})
    report(r.returncode != 0 and clean() and not os.path.exists(LIB) and "لم يُكتب شيء" in r.out, "إشارةُ %s في وسط النسخة: لا بقايا" % sig, r.out + r.calls)
for args, label in (((), "الكتابة"), (("--remove",), "الإزالة")):
    shutil.rmtree(LIB, ignore_errors=True)
    os.makedirs(KD)
    r = run(K, *args)
    report(r.returncode == 0 and (os.path.isfile(KC) if not args else not os.path.exists(LIB)), "مجلّدٌ فارغٌ من محاولةٍ قُتلت: %s تمضي" % label, r.out + r.calls)
helper_file(K)
# و‎--remove‎ يضع نسخةً عاديّةً قبل كلمة المرور: ‏Ctrl+C عندها لا يتركها، وبعد أن حُذفت نسخةُ المدير تحلّ محلَّ الرابط.
helper_file(K)
run(K)
r = run(K, "--remove", grp={"FAKE_SUDO_KILL": "before"})
report(r.returncode != 0 and link_of(KL) == KC and os.path.isfile(KC) and not os.path.lexists(PLANT), "‏Ctrl+C عند كلمة المرور في ‎--remove‎: لا بقايا", r.out + str(os.listdir(K)))
r = run(K, "--remove", grp={"FAKE_SUDO_KILL": "after"})
report(r.returncode != 0 and not os.path.exists(LIB) and link_of(KL) is None and os.path.isfile(KL) and not os.path.lexists(PLANT),
       "وبعد أن حُذفت النسخة: يعود الملفّ، لا رابطٌ إلى ما حُذف", r.out + str(os.listdir(K)))
# والقرصُ المسؤولُ عنه قرصُ النسخة لا قرصُ الرابط، والنسخةُ الحاضرةُ لا تكفي إن فقدت البتَّ أو كانت على قرصٍ يُسقطه.
helper_file(K)
run(K)
r = run(K, grp={"FAKE_NOSUID_AT": K})
report(r.returncode == 0 and "كما يلزم" in r.out and "sudo" not in r.calls, "مجلّدٌ على قرصٍ بـnosuid ورابطُه إلى نسخةٍ سليمة: لا يلزم شيء", r.out + r.calls)
helper_file(K)
os.chmod(KC, 0o755)
r = run(K)
report(r.returncode == 0 and "sudo" in r.calls and mode(KC) == "0o4755", "ونسخةٌ فقدت البتَّ: تُعاد", r.out + r.calls)
helper_file(K)
r = run(K, grp={"FAKE_NOSUID_AT": LIB})
report(r.returncode != 0 and "تمّ." not in r.out and "nosuid" in r.out, "ونسخةٌ حاضرةٌ على قرصٍ بـnosuid: لا يقول تمّ", r.out + r.calls)
shutil.rmtree(LIB, ignore_errors=True)
os.makedirs(os.path.join(tmp, "blank"))
os.makedirs(LIB)
os.symlink(os.path.join(tmp, "blank"), KD)
r = run(K)
report(r.returncode != 0 and "لا يُكتب فوقه" in r.out and not os.listdir(os.path.join(tmp, "blank")), "ومجلّدُ النسخة رابطًا إلى مجلّدٍ فارغ: لا تكتب فيه", r.out)
shutil.rmtree(LIB)
# ومجلّدٌ لا يكتب فيه حسابُك: ‎--remove‎ يحذف النسخةَ ويقول إنّ الرابطَ بقي. والمديرُ في مجلّده وفشل الرابط: لا يُقال له شغّلها بحسابك.
helper_file(K)
run(K)
os.chmod(K, 0o555)
r = run(K, "--remove")
report(r.returncode == 0 and not os.path.exists(LIB) and link_of(KL) == KC and "وبقي chrome-sandbox" in r.out, "‏‎--remove‎ في مجلّدٍ لا يُكتب فيه: تُحذف النسخة، ويُقال إنّ الرابطَ بقي", r.out + r.calls)
os.chmod(K, 0o755)
helper_file(K)
os.chmod(K, 0o555)
r = run(K, uid="0", grp=ALL)
os.chmod(K, 0o755)
report(r.returncode != 0 and "ولم يُكتب الرابط" in r.out and "بحسابك" not in r.out, "والمديرُ في مجلّده وفشل الرابط: يُقال ذلك", r.out + r.calls)
run(K, "--remove")
# والبصمةُ على النسخة لا على المصدر: ‏cat يعطي غيرَ ما في الملفّ، والملفُّ سليم.
r = run(K, grp={"FAKE_SWAP": "1"})
report(r.returncode != 0 and "ليس الذي في هذا الأرشيف" in r.out and clean() and not os.path.exists(LIB), "مصدرٌ بُدِّل وقتَ النسخ: لا يُعطى البتّ", r.out + r.calls)
# وما ترفضه ‎--apply‎ في (٣) ترفضه ‎--apply-helper‎ بالمدير، بسببه، ولا يُكتب شيء.
SH2 = tempfile.mkdtemp(prefix="t152-shared-", dir="/tmp")
os.chmod(SH2, 0o755)
CODE = make_app("code")
put(CODE + "/resources/app/product.json", '{"applicationName": "code"}\n', 0o644)
OPEN = make_app("open")
os.chmod(OPEN, 0o757)
for p, want, label in (("/home/u/a*b/mihrab", "لا تقبله", "نمط"), ("/home/u/a\nb/mihrab", "تحكّم", "سطرٌ جديد"), ("/usr/share/x/mihrab", "للنظام", "مجلّدُ النظام"),
                       (K + "/../" + os.path.basename(K) + "/mihrab", "مسارَه الحقيقيّ", "‎..‎"), (target(CODE), "لا يبدو", "برنامجٌ آخر"),
                       (target(OPEN), "يكتب غيرُك", "مجلّدٌ يكتب فيه الآخرون"), (target(make_app("m", base=SH2)), "يكتب غيرُك", "تحت ‎/tmp‎")):
    r = run(K, "--apply-helper", p, uid="0")
    report(r.returncode != 0 and want in r.out and not os.path.exists(LIB), "‏‎--apply-helper‎ يرفض: %s، بسببه" % label, r.out)
shutil.rmtree(SH2, ignore_errors=True)
r = run(K, grp={"FAKE_OTHER": KD})
report(r.returncode != 0 and "ليس للمدير وحدَه" in r.out and not os.path.exists(KC), "ومجلّدُ النسخة لحسابٍ آخر: يُرفض", r.out)
shutil.rmtree(LIB, ignore_errors=True)
ELSE = os.path.join(tmp, "else")
os.makedirs(ELSE, mode=0o700)
os.makedirs(os.path.dirname(LIB), exist_ok=True)
os.symlink(ELSE, LIB)
r = run(K)
report(r.returncode != 0 and "رابطٌ رمزيّ" in r.out and not os.listdir(ELSE) and mode(ELSE) == "0o700", "و‎/usr/local/lib/mihrab‎ رابطًا: يُرفض، ولا يُمسّ ما يشير إليه", r.out)
os.remove(LIB)
put(os.path.join(KD, "x"), "لغيرها\n", 0o644)
r = run(K, "--remove-root", KT, uid="0")
report(r.returncode != 0 and "لا يُحذف" in r.out and os.listdir(KD) == ["x"], "‏‎--remove-root‎ بالمدير يعيد السؤالَ لمن المجلّد", r.out)
shutil.rmtree(LIB)
# وملفُّ AppArmor الذي قُطع قبل تحميله: يُحذف ويُفرَّغ.
reset_etc()
r = run(K, grp={"FAKE_KILL": "TERM"})
report(r.returncode != 0 and not profiles() and "apparmor_parser -R " in r.calls, "وقطعٌ بين كتابة ملفّ AppArmor وتحميله: لا يبقى", r.out + r.calls)

# ── (٩) بلا طرفيّة [T151] ──
print("(٩) بلا طرفيّة: نافذةُ polkit")
GUI = make_app("a & <b>")
reset_etc()
r = run(GUI, gui=True, notes=2)
notes = [l for l in r.calls.splitlines() if l.startswith("notify ")]
report(r.returncode == 0 and ("pkexec %s/mihrab-sandbox-fix --apply\n" % GUI) in r.calls and "sudo" not in r.calls
       and profiles() == [name_of(target(GUI))], "شاشةٌ بلا طرفيّة: ‏pkexec بالمسار الحقيقيّ، وآخرُ الأمر اسمُ الأداة لا محراب [T926]، والملفُّ يُكتب", r.out + r.calls)
order = [l.split("|")[0] for l in r.calls.splitlines() if l.startswith(("notify", "pkexec"))]
report(len(notes) == 2 and "price-first" in r.calls and any("محراب يطلب كلمةَ المرور|" in n and "كلَّ ما يوضع مكانَه وما يشغّله" in n and "and anything put in its place" in n for n in notes)
       and any("محرابٌ جاهز|تمّ." in n and "Run as a Program" in n and GUI not in n and "/a &" not in n for n in notes), "والثمنُ إشعارٌ قصيرٌ قبلها، والنتيجةُ بعدها بما يُشغَّل، بلا المسار الذي ينقلب في GNOME", (order, notes))
# ‏[T925] والعاجلُ في GNOME يبقى ويحجب ما بعده: كلُّ إشعارٍ يحلّ محلَّ سابقه، في التشغيل نفسِه وفي الذي بعده.
# ولكلّ حالةٍ مجلّدُ جلستها: الرقمُ يُكتب في الخلفيّة، فقد يُكتب بعد أن تعود الأداة.
def session(name, was=None):
    d = os.path.join(tmp, "session-" + name)
    os.makedirs(d)
    if was:
        put(os.path.join(d, "mihrab-notify-id"), was + "\n", 0o600)
    return {"XDG_RUNTIME_DIR": d, "FAKE_IDS": os.path.join(d, "ids")}


def note_ids(r):
    return [l for l in r.calls.splitlines() if l.startswith("note-id ")]


reset_etc()
r = run(GUI, gui=True, notes=2, grp=session("one"))
report(r.returncode == 0 and note_ids(r) == ["note-id 41 new", "note-id 41 -r"], "«جاهز» يحلّ محلَّ «يطلب كلمةَ المرور»", r.calls)
r = run(GUI, "--remove", gui=True, grp=session("next", "7"))
report(r.returncode == 0 and note_ids(r) == ["note-id 7 -r"], "وإشعارُ التشغيل التالي محلَّ الباقي من سابقه", r.calls)
reset_etc()
run(GUI)
r = run(GUI, "--remove", gui=True, grp=session("bad", "--help"))
report(note_ids(r) == ["note-id 41 new"], "ورقمٌ فاسدٌ في الملفّ لا يُمرَّر", r.calls)
reset_etc()
r = run(GUI, gui=True, sudo_fail="1", notes=2, grp={**session("race"), "FAKE_SLOW": "0.5"})
report(note_ids(r) == ["note-id 41 new", "note-id 41 -r"], "ونافذةٌ تفشل فورًا: «لم تُكمل» ينتظر رقمَ ما قبله ويحلّ محلَّه", r.calls)
stuck = session("stuck", "99999999999")
r = run(GUI, "--remove", gui=True, grp=stuck)  # لا إذنَ يُزال: يُشعَر على كلّ حال
r = run(GUI, gui=True, notes=2, grp={**stuck, "FAKE_SLOW": "0.1"})
report(note_ids(r) == ["note-id 41 new", "note-id 41 -r"], "ورقمٌ يرفضه notify-send لا يبقى في الملفّ", r.calls)
# ‏‎/tmp‎ يُكتب فيه وليس لحسابنا. ومرّتين: طقمٌ آخر على الجهاز قد يحذف الملفَّ بين الإشعارين.
# وملفٌّ باقٍ فيه لحسابٍ آخر لا نقرؤه: الفحصُ لا يقيس شيئًا، فيُقال ولا يخضرّ.
try:
    theirs = os.stat("/tmp/mihrab-notify-id").st_uid != os.getuid()
except FileNotFoundError:
    theirs = False
if theirs:
    print("  ⏭  مجلّدُ جلسةٍ لحسابٍ آخر: ‏/tmp/mihrab-notify-id لحسابٍ آخر على هذا الجهاز، فاحذفه ليُقاس")
for n in () if theirs else (1, 2):
    reset_etc()
    r = run(GUI, gui=True, notes=2, grp={**session("theirs%d" % n), "XDG_RUNTIME_DIR": "/tmp"})
    report(note_ids(r) == ["note-id 41 new", "note-id 42 new"], "ومجلّدُ جلسةٍ لحسابٍ آخر: لا يُقرأ فيه ولا يُكتب (%d)" % n, r.calls)
with contextlib.suppress(FileNotFoundError, PermissionError):  # حذفه طقمٌ آخر، أو هو لغيرنا
    os.remove("/tmp/mihrab-notify-id")
reset_etc()
r = run(GUI, gui=True, notes=2, grp={**session("old", "7"), "FAKE_IDS": ""})
report(r.returncode == 0 and r.calls.count("\nnotify ") + r.calls.startswith("notify ") == 2 and "note-id" not in r.calls,
       "وnotify-send أقدمُ من ‎-p‎: يُشعَر كما كان", r.calls)
r = run(GUI, "--remove", gui=True)
notes = [l for l in r.calls.splitlines() if l.startswith("notify ")]
report(any("a &amp; &lt;b&gt;" in n for n in notes) and not any("a & <b>" in n for n in notes), "والمسارُ في الإشعار بلا وسوم (‎& < >‎)", notes)
report(r.returncode == 0 and "pkexec" in r.calls and "notify أُزيل إذنُ محراب|" in r.calls and not profiles(), "و‎--remove‎ كذلك", r.out + r.calls)
r = run(GUI, gui=True, sudo_fail="1", notes=2)
report(r.returncode != 0 and not profiles() and "notify لم تُكمل أداةُ محراب عملَها|أُلغي، ولم يُكتب شيء" in r.calls
       and "لم تُقبل كلمةُ المرور" not in r.out and "جاهز" not in r.calls,
       "وإلغاءُ النافذة (126): لا يُكتب شيء، ويُقال", r.out + r.calls)
reset_etc(restrict="0")
r = run(GUI, gui=True)
report(r.returncode == 0 and "notify أداةُ محراب|لا يحتاج" in r.calls and "pkexec" not in r.calls and "Run as a Program" in r.calls
       and "/bin/mihrab" not in r.calls, "ونظامٌ لا يحتاج: يُقال إشعارًا، بلا المسار", r.calls)
reset_etc(maxns="0")
READY = make_app("جاهز")
os.chmod(os.path.join(READY, "chrome-sandbox"), 0o4755)
r = run(READY, gui=True, grp=ALL)
report(r.returncode == 0 and "notify أداةُ محراب|محرابٌ جاهزٌ هنا" in r.calls and "pkexec" not in r.calls and "Run as a Program" in r.calls
       and "/bin/mihrab" not in r.calls, "وchrome-sandbox للمدير من قبل: كذلك", r.out + r.calls)
reset_etc()
r = run(GUI, gui=True, tty=True, notes=0)
report(r.returncode == 0 and "sudo -- " in r.calls and "pkexec" not in r.calls and "notify" not in r.calls,
       "وفي الطرفيّة: ‏sudo، ولا إشعار", r.out + r.calls)
report("Press Enter" not in r.out, "وطرفيّةٌ تُكتب فيها الأوامر: لا تنتظر", r.out)
report("2501" not in r.out, "ومخرَجٌ محوَّلٌ إلى أنبوب: بلا مفتاح الاتّجاه", r.out[:200])
reset_etc()
r = run(GUI, grp={"WAYLAND_DISPLAY": "wayland-0"})
report(r.returncode == 0 and "pkexec " in r.calls and "sudo -- " not in r.calls, "و‏Wayland بلا DISPLAY: ‏pkexec", r.out + r.calls)
reset_etc()
t0 = time.time()
r = run(GUI, gui=True, notes=2, grp={"FAKE_SLOW": "8"})
report(r.returncode == 0 and time.time() - t0 < 6, "وخادمُ إشعاراتٍ بطيء: لا تنتظره", "%.1f ث" % (time.time() - t0))
reset_etc(maxns="0")
r = run(K, gui=True, notes=2)
report(r.returncode == 0 and "price-first" in r.calls and "notify محراب يطلب كلمةَ المرور|ليضع نسخةً من chrome-sandbox" in r.calls,
       "ومنعُ النواة: نصُّه قبل النافذة", r.calls)
r = run(K, "--remove", gui=True, sudo_fail="1")
report(r.returncode != 0 and "أُلغي، ولم يُزَل شيء" in r.out and os.path.islink(KL), "وإلغاءُ الإزالة: يبقى كلُّ شيء، ويُقال", r.out + r.calls)


def own_terminal(app=None, cols=0, **fake):
    """طرفيّةٌ فُتحت للأداة وحدَها، كما تفعل «الملفّات» في أوبنتو: (المخرَج، أتنتظر، رمزُ الخروج بعد Enter، ما بعد Enter)."""
    pid, fd = pty.fork()
    if not pid:
        if cols:
            fcntl.ioctl(0, termios.TIOCSWINSZ, struct.pack("HHHH", 24, cols, 0, 0))
        tool = (app or GUI) + "/mihrab-sandbox-fix"
        os.execve(SH, [SH, tool], {"PATH": FAKE + ":/usr/bin:/bin", "MIHRAB_FIX_TEST_ROOT": T + "/root", "LANG": "C.UTF-8", "DISPLAY": ":0", **fake})
    out, end = b"", time.time() + 20
    while b"Press Enter to close" not in out and time.time() < end:
        try:
            out += os.read(fd, 4096) if select.select([fd], [], [], 0.2)[0] else b""
        except OSError:  # خرجت الأداة
            break
    time.sleep(0.2)
    waits = os.waitpid(pid, os.WNOHANG)[0] == 0
    if waits:
        os.write(fd, b"\n")
        end = time.time() + 20
        got = 0
        while not got and time.time() < end:
            time.sleep(0.05)
            got, st = os.waitpid(pid, os.WNOHANG)
        if not got:  # علق: يُقتل فيفشل فحصُه، ولا يعلق الاختبار
            os.kill(pid, 9)
            st = os.waitpid(pid, 0)[1]
    else:
        st = -1
    after = b""
    try:
        while select.select([fd], [], [], 0.3)[0]:
            after += os.read(fd, 4096)
    except OSError:
        pass
    os.close(fd)
    return out.decode("utf-8", "replace"), waits, st, after.decode("utf-8", "replace")


reset_etc()
out, waits, st, after = own_terminal()
report(out.startswith("\033[?2501h") and out.count("2501h") == 1, "وVTE يجعل اتّجاهَ كلّ سطرٍ من نصّه، مرّةً لا تعيدها الأداةُ تحت sudo", out)
report(waits and "2501l" not in out and after.endswith("\033[?2501l"), "ويعود بعد Enter لا قبله", (out[-80:], after))
report(waits and "تمّ." in out and "اضغط Enter" in out and st == 0, "طرفيّةٌ فُتحت لها وحدَها: النتيجةُ تبقى حتى Enter", (out, waits, st))
reset_etc()
out, waits, st, after = own_terminal(FAKE_SUDO_FAIL="1")
report(waits and "لم يُكتب شيء" in out and st != 0, "والفشلُ كذلك، ويبقى رمزُه", (out, waits, st))
# ومن شغّلها بالمدير مباشرةً: ما يكتب يعمل في الصدفة نفسِها، وله trap يحلّ محلَّ الأوّل.
reset_etc()
out = own_terminal(FAKE_UID="0")[0]
report("كُتب الملفّ" in out and out.count("2501h") == 1 and out.endswith("\033[?2501l"), "وبحساب المدير يعود الاتّجاهُ بعد ملفّ AppArmor", out)
reset_etc(maxns="0")
out = own_terminal(make_app("مدير"), FAKE_UID="0")[0]
report("كُتبت نسخةُ chrome-sandbox" in out and out.count("2501h") == 1 and out.endswith("\033[?2501l"), "وبعد نسخة chrome-sandbox", out)
# ‏ولا sudo على الجهاز (دبيان بلا مجموعته): ‏pkexec ولو بلا شاشة، فيسأل في الطرفيّة.
BARE = os.path.join(tmp, "bare")
os.makedirs(BARE)
for d in ("/usr/bin", "/bin", FAKE):
    for f in os.listdir(d):
        p = os.path.join(BARE, f)
        if f != "sudo":
            if os.path.lexists(p):
                os.remove(p)
            os.symlink(os.path.join(d, f), p)
reset_etc()
r = run(GUI, path=BARE)
report(r.returncode == 0 and "pkexec " in r.calls and "sudo -- " not in r.calls and len(profiles()) == 1, "وبلا sudo: ‏pkexec", r.out + r.calls)

# ── (١٠) محرابٌ في قائمة التطبيقات [T926] ──
print("(١٠) قائمةُ التطبيقات")
HOME = os.path.join(tmp, "home")
MENUS = os.path.join(HOME, ".local", "share", "applications")
MENU = os.path.join(MENUS, "mihrab-archive.desktop")
IN_HOME = {"HOME": HOME}


def entry(path=MENU):
    return open(path, encoding="utf-8").read() if os.path.isfile(path) else ""


def argv0(text, end=" %F"):
    """أوّلُ كلمةٍ في Exec كما تقرؤها GNOME: نصُّ الملفّ، فعلامتا التنصيص."""
    v = re.search('^Exec="(.*)"' + end + "$", text, re.M)
    if not v or "%" in v.group(1):
        return None
    v = v.group(1).replace("\\\\", "\\")
    return None if re.search(r'(?<!\\)[$`"]', v) else re.sub(r'\\(.)', r"\1", v)


ODD = make_app("ثمن $HOME `id` ")
reset_etc()
r = run(ODD, grp=IN_HOME)
e = entry()
report(r.returncode == 0 and e.startswith(HEAD + target(ODD) + "\n[Desktop Entry]\n") and argv0(e) == argv0(e, " --new-window %F") == ODD + "/bin/mihrab"
       and "\nTryExec=%s/bin/mihrab\n" % ODD in e and "\nIcon=%s/mihrab.png\n" % ODD in e,
       "مدخلٌ يشغّل bin/mihrab بمساره (‎$ `‎ فيه حروفٌ لا أوامر، وفي «نافذة فارغة جديدة» كذلك)، ويختفي إن حُذف، وبأيقونته", e)
report("\nStartupWMClass=mihrab\n" in e and "\nName=محراب\n" in e and stat.S_IMODE(os.stat(MENU).st_mode) == 0o644 if e else False,
       "وباسم نافذته، فتعرفها GNOME، ويقرؤه النظام", e)
report("Mihrab is now in your applications menu." in r.out and r.out.splitlines()[-1] == '  "%s/bin/mihrab"' % ODD, "ويُقال، وأمرُ التشغيل يبقى آخرًا", r.out)
report(os.listdir(MENUS) == ["mihrab-archive.desktop"], "ولا ملفَّ مؤقّتًا يبقى", os.listdir(MENUS) if e else "")
reset_etc()
r = run(GUI, gui=True, notes=2, grp=IN_HOME)
report(entry().startswith(HEAD + target(GUI) + "\n") and "notify محرابٌ جاهز|تمّ. افتح محرابًا من قائمة التطبيقات." in r.calls and "Run as a Program" not in r.calls,
       "ومن مجلّدٍ أحدث: يحلّ محلَّ الأوّل لا بجانبه، والإشعارُ يدلّ على القائمة", r.calls + entry())
r = run(ODD, "--remove", grp=IN_HOME)
report(entry().startswith(HEAD + target(GUI) + "\n"), "و‎--remove‎ لمجلّدٍ آخر لا يمسّه", r.out)
r = run(GUI, "--remove", grp=IN_HOME, sudo_fail="1")
report(r.returncode != 0 and entry(), "وإزالةٌ أُلغيت: يبقى", r.out)
r = run(GUI, "--remove", grp=IN_HOME)
report(r.returncode == 0 and not entry() and not profiles() and "Also removed Mihrab from your applications menu." in r.out, "و‎--remove‎ يزيله مع الإذن، ويقولها", r.out)
r = run(GUI, grp=IN_HOME)
r = run(GUI, "--remove", gui=True, grp=IN_HOME)
report("notify أُزيل إذنُ محراب، وأُزيل من القائمة|" in r.calls and not entry(), "وفي الإشعار كذلك", r.calls)
r = run(GUI, grp=IN_HOME)
r = run(GUI, "--remove", uid="0", grp=IN_HOME)
report(r.returncode == 0 and entry() and "without sudo, to remove it there" in r.out, "وبالمدير يبقى المدخل، ويُقال كيف يُزال", r.out)
r = run(GUI, "--remove", uid="0", grp=IN_HOME)
report(r.returncode != 0 and entry() and "There is no permission" in r.out and "without sudo, to remove it there" in r.out, "وبالمدير ثانيةً، ولا إذن: يُقال كذلك", r.out)
r = run(GUI, "--remove", grp=IN_HOME)
report(r.returncode == 0 and not entry(), "وبحسابه بعده يزول", r.out)
reset_etc(restrict="0")
r = run(GUI, gui=True, grp=IN_HOME)
report(entry() and "notify أداةُ محراب|لا يحتاج هذا النظامُ إلى هذه الأداة. افتح" in r.calls, "ونظامٌ لا يحتاج إلى الإذن: يُوضع كذلك", r.calls)
r = run(GUI, "--remove", grp=IN_HOME)
report(r.returncode == 0 and not entry() and "sudo" not in r.calls and "قائمة التطبيقات" in r.out, "ويُزال بلا كلمة مرور", r.out + r.calls)
GONE = make_app("محذوف")
r = run(GONE, grp=IN_HOME)
shutil.rmtree(GONE)
r = run(GUI, "--remove", GONE, grp=IN_HOME)
report(r.returncode == 0 and not entry(), "ومدخلُ مجلّدٍ حُذف يُزال بمسار المجلّد", r.out)
# والمدخلُ يبقى بعد المجلّد: ما يستطيع غيرُك أن يضع مكانَه ما شاء لا يدخل القائمة، ولو لم يحتج النظامُ إلى الإذن.
NO_BIN = make_app("بلا-bin")
os.chmod(NO_BIN + "/bin/mihrab", 0o644)
OPEN = tempfile.mkdtemp(prefix="t926-menu-", dir="/tmp")
os.chmod(OPEN, 0o755)
LOOSE = make_app("يكتب-فيه-غيرك")
os.chmod(LOOSE, 0o757)
LOOSE_BIN = make_app("bin-يكتب-فيه-غيرك")
os.chmod(LOOSE_BIN + "/bin", 0o757)
for a, why in ((make_app("مشترك", base=OPEN), "تحت ‎/tmp‎"), (LOOSE, "يكتب فيه الآخرون"), (LOOSE_BIN, "يكتب الآخرون في bin فيه"), (make_app("خصم 100%F"), "في اسمه ‎%‎ (لا تعرضه GNOME)"), (make_app('فيه"علامة'), "في اسمه علامةُ تنصيص"), (make_app("فيه\nسطر"), "في اسمه سطرٌ جديد"),
               (NO_BIN, "بلا ‎bin/mihrab‎ يُشغَّل")):
    r = run(a, gui=True, grp=IN_HOME)
    because = "." if a == NO_BIN else " because its path has a %." if "%" in a else " because others can write"
    report(r.returncode == 0 and not entry() and "Run as a Program" in r.calls and "was not added to your applications menu" + because in r.out, "ومجلّدٌ %s: لا مدخل، ويُقال لِمَ، وكيف يُفتح بلا قائمة" % why, r.out + entry())
    if entry():
        os.remove(MENU)
shutil.rmtree(OPEN)
r = run(GUI, uid="4242", grp=IN_HOME)
report(r.returncode == 0 and not entry() and "was not added" in r.out, "ومجلّدٌ يملكه حسابٌ آخر: لا مدخل", r.out + entry())
if entry():
    os.remove(MENU)
for d in (tmp, APPS, GUI, GUI + "/bin", GUI + "/mihrab", GUI + "/bin/mihrab"):  # ‏umask ‏002: كتابةُ المجموعة لمجلّد المدير تُرفض
    os.chmod(d, stat.S_IMODE(os.stat(d).st_mode) & ~0o022)
r = run(GUI, uid="4242", grp={**IN_HOME, **ALL})
report(r.returncode == 0 and entry(), "ومجلّدٌ كلُّه للمدير (‏‎/opt‎): مدخلٌ", r.out)
if entry():
    os.remove(MENU)
put(MENU, "[Desktop Entry]\nName=لغيرها\n", 0o644)
r = run(GUI, gui=True, grp=IN_HOME)
report(entry() == "[Desktop Entry]\nName=لغيرها\n" and "Run as a Program" in r.calls, "وملفٌّ لم تكتبه الأداةُ بالاسم نفسِه: لا يُمسّ، ويُقال كيف يُفتح بلا قائمة", entry())
os.remove(MENU)
os.symlink("/nowhere/x", MENU)
r = run(GUI, grp=IN_HOME)
report(os.path.islink(MENU), "ورابطٌ معلَّقٌ بالاسم نفسِه: لا يُمسّ", os.listdir(MENUS))
os.remove(MENU)
NO_MV = os.path.join(tmp, "no-mv")
os.makedirs(NO_MV)
put(os.path.join(NO_MV, "mv"), "#!/bin/sh\nexit 1\n")
r = run(GUI, grp=IN_HOME, path=NO_MV + ":" + FAKE + ":/usr/bin:/bin")
report(r.returncode == 0 and os.listdir(MENUS) == [] and "Mihrab is now in" not in r.out, "وكتابةٌ لم تتمّ: لا بقايا، ولا يُقال إنّه في القائمة", (os.listdir(MENUS), r.out))
# ونسخةُ chrome-sandbox للمدير: المدخلُ لا يُزال وحدَه ويُقال «لا إذن» وهي باقية.
reset_etc(maxns="0")
helper_file(K)
r = run(K, grp=IN_HOME)
was = entry() and os.path.isfile(KC)
r = run(K, "--remove", grp=IN_HOME)
report(was and r.returncode == 0 and not entry() and not os.path.exists(KC), "ومع نسخة chrome-sandbox: يُزالان معًا", r.out)
reset_etc()
r = run(GUI, uid="0", grp=IN_HOME)
ok_ = r.returncode == 0 and profiles() and not entry()
reset_etc(restrict="0")
r = run(GUI, uid="0", grp={**IN_HOME, **ALL})  # ونظامٌ لا يحتاج: هناك يصل المديرُ إلى سطر القائمة
report(ok_ and r.returncode == 0 and not entry() and "applications menu" not in r.out, "وبالمدير مباشرةً: لا مدخل", r.out)
reset_etc()
r = run(GUI, grp={**IN_HOME, "XDG_DATA_HOME": HOME + "/data"})
report(entry(HOME + "/data/applications/mihrab-archive.desktop") and not entry(), "و‎XDG_DATA_HOME‎ يُتبع", r.out)
r = run(GUI, grp={"HOME": "/proc/nowhere"})
report(r.returncode == 0 and "Mihrab is now in" not in r.out and "تمّ." in r.out, "ومجلّدٌ لا يُكتب فيه: يمضي بلا مدخل", r.out)

# ── (١١) الطرفيّة تُكسر أسطرُها عند المسافات [T926] ──
print("(١١) عرضُ الطرفيّة")


def cells(line):
    return sum(not unicodedata.combining(c) and unicodedata.category(c) != "Cf" for c in line)


reset_etc()
out = own_terminal(cols=60)[0].replace("\033[?2501h", "").replace("\r", "")
body_ = [l for l in out.split("\n") if not l.startswith("  ")]
report("والإذنُ لهذا المسار" in out and max(map(cells, body_)) <= 60 and any(cells(l) > 50 for l in body_), "لا سطرَ أعرضُ من الطرفيّة (‏60)", max(body_, key=cells))
report(not [l for l in body_ if re.search("[\u0620-\u064a]", l) and re.match("[^\u0620-\u064a]*[A-Za-z]", l)], "ولا سطرَ عربيًّا يبدأ بكلمةٍ لاتينيّة: ‏VTE يقلبه", out)
report('\n  "%s/bin/mihrab"\n' % GUI in out and "\n  %s\n" % target(GUI) in out, "والمسارُ والأمرُ سطرًا واحدًا كما هما", out)
words = " ".join(out.split())
reset_etc()
long_ = [l for l in run(GUI).out.split("\n") if len(l) > 60 and not l.startswith("  ") and "Run it now" not in l]
report(len(long_) >= 4 and all(" ".join(l.split()) in words for l in long_), "ولا كلمةَ تضيع من سطرٍ طويل", [l for l in long_ if " ".join(l.split()) not in words])

shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{ran - bad}/{ran}")
sys.exit(1 if bad else 0)
