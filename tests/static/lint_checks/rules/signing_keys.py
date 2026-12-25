# -*- coding: utf-8 -*-
"""لا مفتاحَ توقيعٍ في المستودع: هو عامّ، ومن أخذه وقّع به تطبيقًا يقبله الهاتفُ تحديثًا لتطبيقنا فيقرأ مشاريعَ صاحبه [PHN-01 · T393].

يُفحص كلُّ ما يراه git: المتتبَّعُ ولو كان مُهمَلًا، والجديدُ غيرُ المُهمَل. ويُعرف الملفُّ باسمه: مخزنُ مفاتيحٍ لا يُقرأ نصًّا.
والتصريحُ `android/**` حيث يُتوقَّع المفتاح، لا `**`: ذاك يطابق كلَّ ما يُسأل عنه بـ`--where`.
"""
import re
import subprocess

from lint_checks._framework import ROOT, check

KINDS = ("jks", "keystore", "ks", "bks", "jceks", "p12", "pfx")
# وما كان نسخةً منه: ‏`release.jks.bak` و`key.p12.b64`.
KEY_FILE = re.compile(rf"\.(?:{'|'.join(KINDS)})(?:\.[^/]*)?$", re.I)


def _keys(paths):
    return sorted(p for p in paths if KEY_FILE.search(p))


@check("لا مفتاحَ توقيعٍ في المستودع (‎.jks‎ و‎.keystore‎ و‎.p12‎ وأخواتُها ونسخُها)، و‎.gitignore‎ يهملها",
       pattern="android/**", reads=[".gitignore"])
def _no_signing_keys():
    planted = ["android/debug.jks", "a/B.KEYSTORE", "k.p12", "k.pfx", "k.ks", "k.bks", "k.jceks", "release.jks.bak", "مفتاح.p12.b64"]
    assert _keys([*planted, "src/keystore.ts", "a.jks/readme.md", "links.ts"]) == sorted(planted), f"الفحصُ لا يعرف امتدادَ مفتاح: ‏{KINDS}"
    listed = subprocess.run(["git", "-c", "core.quotepath=off", "ls-files", "-co", "--exclude-standard", "-z"],
                            cwd=ROOT, capture_output=True, check=True).stdout.decode("utf-8").split("\0")
    assert ".gitignore" in listed, "لا تُقرأ ملفّاتُ git المتتبَّعة، فالفحصُ أعمى"
    found = _keys(listed)
    assert not found, (f"مفتاحُ توقيعٍ في المستودع: {'، '.join(found)} — أزِله من الإيداع نفسِه لا بإيداعٍ بعده، وإن دُفع فأبدِله. "
                       "وأين يوضع: android/README.md")
    with open(f"{ROOT}/.gitignore", encoding="utf-8") as fh:
        ignored = {line.strip() for line in fh}
    missing = [k for k in KINDS if not {"*." + k, f"*.{k}.*"} <= ignored]
    assert not missing, f"‏.gitignore لا يهمل: {'، '.join(missing)}"
