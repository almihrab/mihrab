# -*- coding: utf-8 -*-
"""[T150] أداةُ `mihrab-sandbox-fix` في أرشيف لينكس (‏build/lib/tar_sandbox_fix.sh): ما تكتبه وما ترفضه.

لماذا: الأداةُ تكتب بصلاحيّة المدير ملفًّا في ‎/etc/apparmor.d‎ يسمح لمحراب في مسارٍ يكتب فيه المستخدم بمساحات أسماء
المستخدم. فخطؤها مؤذٍ: مسارٌ فيه نمطٌ (‎*‎) أو سطرٌ جديدٌ يكتب في الملفّ ما لم يُرَد، ومجلّدٌ يكتب فيه غيرُك (‎/tmp‎) يعطيه
الإذن، وكتابةٌ فوق ملفٍّ لم تكتبه تكسر غيرَها، وحذفٌ بلا رأسها يحذف ما ليس لها. والقياسُ الحقيقيّ على أوبنتو 24.04
(تحميلُ الملفّ، وفتحُ محراب بحاجزه، وعودةُ الانهيار بعد الحذف) في استطلاع T150 وفي الرحلة linux-x64-tar-opt، فهنا
تُشغَّل الأداةُ نفسُها بـsh وفي PATH بدائلُ مزيّفة: لـsudo و‎apparmor_parser‎ وinstall تسجّل ما طُلب منها، ولـid وgetent وls تجيب من البيئة، و‎/etc/apparmor.d‎
و‎/proc/sys‎ تحت مجلّدٍ مؤقّتٍ في البيت (‏MIHRAB_FIX_TEST_ROOT؛ والبيتُ لأنّ الأداةَ ترفض ما تحت ‎/tmp‎):

  ‏(١) ما يحتاجه النظام: لا منع، أو لا ‎abi/4.0‎: لا تحتاج وتخرج بـ0 بلا sudo. ومنعُ النواة بغير AppArmor: لا تصلح، تخرج بـ1.
  ‏(٢) الكتابة: ‏sudo بالمسار الحقيقيّ للأداة (ومن رابطٍ إليها) و‎--apply‎ ومسارِ محراب، والملفُّ برأسه واسمِه من بصمة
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

    python tests/static/test_tar_sandbox_fix.py
"""
import hashlib
import os
import pathlib
import shutil
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
SRC_PATH = os.path.join(ROOT, "build", "lib", "tar_sandbox_fix.sh")
SRC = open(SRC_PATH, encoding="utf-8").read()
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


def put(path, text, mode=0o755):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as h:
        h.write(text)
    os.chmod(path, mode)


# ‏sudo يسجّل وسائطَه ويشغّلها بحساب المدير المزيَّف، أو يفشل بلا تشغيلٍ مع ‎$FAKE_SUDO_FAIL‎ (كلمةُ مرورٍ خاطئة، Ctrl+C).
# و‏id يقول ‎$FAKE_UID‎ (‏0 تحت sudo). و‏apparmor_parser يسجّل ويفشل حين يطلب ذلك ‎$FAKE_AA_FAIL‎ (‏Q للفحص، r للتحميل)،
# و‏install ينسخ وحسب (لا root على جهاز الاختبار).
put(os.path.join(FAKE, "sudo"), '#!/bin/sh\necho "sudo $*" >> "%s"\n'
    '[ -z "${FAKE_SUDO_FAIL-}" ] || { echo "sudo: 3 incorrect password attempts" >&2; exit 1; }\n'
    '[ "$1" = -- ] && shift\nFAKE_UID=0 exec "$@"\n' % LOG)
put(os.path.join(FAKE, "id"), '#!/bin/sh\n[ "$1" = -u ] && echo "${FAKE_UID:-1000}"\n')
put(os.path.join(FAKE, "apparmor_parser"),
    '#!/bin/sh\necho "apparmor_parser $*" >> "%s"\n'
    'case "$1:${FAKE_AA_FAIL-}" in -Q:Q | -r:r) echo "AppArmor parser error" >&2; exit 1 ;; esac\n' % LOG)
put(os.path.join(FAKE, "install"),
    '#!/bin/sh\necho "install $*" >> "%s"\nfor a in "$@"; do src="$dst"; dst="$a"; done\ncp "$src" "$dst"\n' % LOG)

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
    return d


def reset_etc(abi=True, restrict="1", clone=None, maxns=None):
    shutil.rmtree(os.path.join(tmp, "root"), ignore_errors=True)
    os.makedirs(os.path.join(ETC, "abi"))
    if abi:
        put(os.path.join(ETC, "abi", "4.0"), "", 0o644)
    for rel, v in (("kernel/apparmor_restrict_unprivileged_userns", restrict),
                   ("kernel/unprivileged_userns_clone", clone), ("user/max_user_namespaces", maxns)):
        if v is not None:
            put(os.path.join(SYS, rel), v + "\n", 0o644)


def run(app, *args, uid="1000", aa_fail="", tool=None, sudo_fail="", cwd=None, grp=None):
    if os.path.exists(LOG):
        os.remove(LOG)
    env = {"PATH": FAKE + ":/usr/bin:/bin", "MIHRAB_FIX_TEST_ROOT": T + "/root", "FAKE_UID": uid,
           "FAKE_AA_FAIL": aa_fail, "FAKE_SUDO_FAIL": sudo_fail, "LANG": "C.UTF-8", **(grp or {})}
    tool = tool or os.path.join(app, "mihrab-sandbox-fix")
    r = subprocess.run([SH, tool, *args], env=env, capture_output=True, timeout=60, cwd=cwd)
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
for kw, label in (({"clone": "0"}, "unprivileged_userns_clone=0"), ({"maxns": "0"}, "max_user_namespaces=0"),
                  ({"clone": "0", "restrict": "1"}, "‏clone=0 مع منع AppArmor")):
    reset_etc(**kw)
    r = run(APP)
    report(r.returncode == 1 and "لا تصلح لنظامك" in r.out and "cannot help" in r.out and "/opt" in r.out
           and "sudo" not in r.calls and not profiles(), "‏%s: لا تصلح، وتقول ‎/opt‎ وdeb، بلا sudo" % label, r.out + r.calls)

# ── (٢) الكتابة ──
print("(٢) الكتابة")
reset_etc()
r = run(APP)
f = os.path.join(ETC, name_of(TGT))
text = open(f, encoding="utf-8").read() if os.path.exists(f) else ""
self_path = APP + "/mihrab-sandbox-fix"
report(r.returncode == 0 and ("sudo -- %s --apply %s\n" % (self_path, TGT)) in r.calls,
       "‏sudo بالمسار الحقيقيّ للأداة و‎--apply‎ ومسارِ محراب (عربيٌّ بمسافة)", r.out + r.calls)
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
report("ما وُضع مكانَه بعدُ ناله" in pre and "كطرفيّته وامتداداته" in pre and "أوبنتو 22.04" in pre
       and "anything later put in its place" in pre and "programs Mihrab starts" in pre and "Ubuntu 22.04" in pre,
       "يقول الثمنَ قبل sudo بالعربيّة والإنجليزيّة: المسارُ، وما يشغّله محراب، وأوبنتو 22.04", pre)
report("كلمةَ مرور حسابك" in pre and "Ctrl+C" in pre, "ويقول قبل sudo إنّ كلمةَ المرور تُطلب وكيف يُلغى", pre)
# ومن رابطٍ رمزيٍّ إليها (‏~/bin/mihrab-sandbox-fix مثلًا): ‏sudo بمسارها الحقيقيّ، والمسارُ مسارُ محراب بجانبها لا بجانب الرابط.
LINK = os.path.join(tmp, "link-to-fix")
os.symlink(os.path.join(APP, "mihrab-sandbox-fix"), LINK)
reset_etc()
r = run(APP, tool=LINK)
report(r.returncode == 0 and ("sudo -- %s --apply %s\n" % (self_path, TGT)) in r.calls and profiles() == [name_of(TGT)],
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
r = run(APP, "--apply", uid="0")
report(r.returncode != 0 and "مسارًا واحدًا" in r.out, "‏‎--apply‎ بلا مسار يُرفض", r.out)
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
    report(r.returncode != 0 and not profiles() and "apparmor_parser" not in r.calls and "لا يُكتب في ملفّ AppArmor" in r.out,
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
report(r.returncode != 0 and "sudo" not in r.calls and not profiles() and "لا يُكتب في ملفّ AppArmor" in r.out,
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
report(r.returncode == 0 and not profiles() and ("sudo -- %s --remove-root %s\n" % (self_path, TGT)) in r.calls
       and ("apparmor_parser -R " + ETC + "/" + name_of(TGT)) in r.calls and ("  " + APP) in r.out.splitlines(),
       "‏‎--remove‎ بلا مسار: ملفُّ هذا المجلّد، يُفرَّغ من النواة ثمّ يُحذف، ويسمّي المجلّدَ الذي يُحذف الآن", r.out + r.calls)
r = run(APP, "--remove")
report(r.returncode != 0 and "لا إذنَ لهذا المسار" in r.out and "sudo" not in r.calls,
       "ومرّةً ثانية: لا إذن، ولا sudo", r.out + r.calls)
for args, cwd, label in (((APP,), None, "بمسار المجلّد"), (("mihrab",), APP, "بمسارٍ نسبيّ"), ((".",), APP, "بـ‎.‎"),
                         ((), None, "من رابطٍ إليها")):
    run(APP)
    r = run(APP, "--remove", *args, cwd=cwd, tool=LINK if label == "من رابطٍ إليها" else None)
    report(r.returncode == 0 and not profiles() and ("--remove-root %s\n" % TGT) in r.calls, "‏‎--remove‎ %s" % label, r.out + r.calls)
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
report(r.returncode != 0 and "لا يُكتب في ملفّ AppArmor" in r.out, "‏‎--remove-root‎ يعيد فحصَ المسار", r.out)
r = run(APP, "--remove", "/home/a*b/mihrab")
report(r.returncode != 0 and "sudo" not in r.calls, "‏‎--remove‎ لمسارٍ فيه ‎*‎ يُرفض قبل sudo", r.out)

# ── (٦) المصدرُ وأوامرُ الصفحة ──
print("(٦) المصدرُ وأوامرُ الصفحة")
report(SRC.startswith("#!/bin/sh\n") and "\r" not in SRC, "‏‎#!/bin/sh‎ ونهاياتُ أسطر لينكس", SRC[:30])
report("\tPATH=/usr/sbin:/usr/bin:/sbin:/bin\n" in SRC and SRC.count("PATH=") == 1,
       "بلا وضع الاختبار: PATH ثابتٌ للنظام، ولا إسنادَ آخرَ له", "")
report('exec sudo -- "$(readlink -f -- "$0")" --remove-root' in SRC and 'sudo -- "$(readlink -f -- "$0")" --apply' in SRC,
       "‏sudo بالمسار الحقيقيّ للأداة لا ‎$0‎", "")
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

shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{ran - bad}/{ran}")
sys.exit(1 if bad else 0)
