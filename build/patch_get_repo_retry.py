#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""‏`get_repo.sh` يجلب vscode مرّةً واحدة، وخطأٌ عابرٌ من GitHub يُسقط البناءَ كلَّه [NET-01].

    python build/patch_get_repo_retry.py <‏.upstream/get_repo.sh>

## العطب

سكربتُ VSCodium يجلب شجرةَ vscode عند الإيداع المثبَّت بسطرٍ واحد:

```sh
git fetch --depth 1 origin "${MS_COMMIT}"
```

بلا إعادة محاولة. وGitHub يردّ أحيانًا على العدّاءات المشتركة بـ‎429‎ (تجاوزُ حدّ الطلبات)
أو ‎504‎، فيسقط بناءٌ كاملٌ لا عطبَ في شيفرته. قِيس على main: ‏`b1b87f9` (‏429، لينكس x64)
و`c6b8027` (‏504، ويندوز arm64)، في يومٍ واحد.

## العلاج

السطرُ نفسُه في حلقةٍ من أربع محاولات، بين كلٍّ منها انتظارٌ يطول (‏30 ثمّ 60 ثمّ 90
ثانية)، مع سطرٍ في السجلّ لكلّ إعادة. وإن فشلت الرابعةُ خرج السكربتُ بـ1 كما كان سيخرج.
و`get_repo.sh` يُلقَّم (`.`) من `dev/build.sh`، فـ`exit` يُنهي البناءَ لا السكربتَ وحده —
وهذا هو المقصود: الفشلُ الأخير فشلٌ.

مقترحٌ للمنبع: إعادةُ المحاولة في `get_repo.sh` نفسِه.
"""
import io
import os
import re
import shutil
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

TRIES = 4
WAIT = 30   # ثوانٍ × رقمِ المحاولة

# نظرةٌ أماميّةٌ لا استهلاك لمحرف الإرجاع [CRLF-02]: الملفُّ يُقرأ ويُكتب بـ`newline=""`.
ANCHOR = re.compile(r'^git fetch --depth 1 origin "\$\{MS_COMMIT\}"(?=\r?$)', re.M)
DONE = re.compile(r'^# \[NET-01\] محراب', re.M)


def fail(msg):
    print("❌ " + msg, file=sys.stderr)
    return 1


def main(path):
    if not os.path.isfile(path):
        return fail("لا ملفَّ get_repo.sh: " + path)
    src = io.open(path, encoding="utf-8", newline="").read()

    if DONE.search(src):
        print("  ⏭️ get_repo.sh يعيد محاولةَ الجلب سلفًا [NET-01]")
        return 0

    n = len(ANCHOR.findall(src))
    if n != 1:
        return fail("مِرساةُ «git fetch --depth 1 origin \"${MS_COMMIT}\"» وقعت " + str(n) +
                    " مرّةً لا مرّةً واحدة — بنيةُ get_repo.sh ليست ما قِيس [NET-01].")

    nl = "\r\n" if "\r\n" in src else "\n"
    lines = [
        "# [NET-01] محراب: GitHub يردّ أحيانًا بـ429 أو 504 على العدّاءات المشتركة، وجلبٌ واحدٌ",
        "# بلا إعادةٍ يُسقط البناءَ كلَّه. أربعُ محاولاتٍ بانتظارٍ يطول، والأخيرةُ فشلٌ كما كان.",
        "for _mihrab_try in %s; do" % " ".join(str(i) for i in range(1, TRIES + 1)),
        '  git fetch --depth 1 origin "${MS_COMMIT}" && break',
        '  if [[ "${_mihrab_try}" -ge %d ]]; then' % TRIES,
        '    echo "[NET-01] فشل جلبُ vscode بعد %d محاولات" >&2' % TRIES,
        "    exit 1",
        "  fi",
        '  echo "[NET-01] فشل جلبُ vscode (المحاولة ${_mihrab_try}) — إعادةٌ بعد $(( _mihrab_try * %d )) ثانية" >&2' % WAIT,
        "  sleep $(( _mihrab_try * %d ))" % WAIT,
        "done",
    ]
    out = ANCHOR.sub(lambda m: nl.join(lines), src, count=1)
    tmp = path + ".mihrab-tmp"
    io.open(tmp, "w", encoding="utf-8", newline="").write(out)
    shutil.copymode(path, tmp)
    os.replace(tmp, path)
    print("  ✅ get_repo.sh يعيد محاولةَ جلب vscode حتّى %d مرّات [NET-01]" % TRIES)
    return 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        sys.exit(2)
    sys.exit(main(sys.argv[1]))
