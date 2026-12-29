# -*- coding: utf-8 -*-
"""نسخةٌ عندنا من حزم Termux المقفَلة [T817]: أصولٌ في إصدار `termux-packages`، يأخذ منها البناءُ قبل Termux.

    python android/termux_mirror.py upload     # يرفع ما في runtime.lock.json وليس في الإصدار (يلزمه gh)
    python android/termux_mirror.py changes <قفلٌ أقدم>    # ما تغيّر بين القفلين، سطرًا لكلّ حزمة

والقديمُ لا يُحذف من الإصدار: إيداعاتٌ سابقةٌ تُبنى به، ونسخٌ عند الناس فيها برامجُه. وسقفُ GitHub ألفُ أصلٍ في الإصدار، فإن قاربه
فُتح إصدارٌ ثانٍ. ويشغّله كلَّ أحدٍ ‎.github/workflows/termux-lock.yml‎.
"""
import json
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import build_apk as B  # noqa: E402

TITLE = "حزم Termux لتطبيق أندرويد"
NOTES = f"نسخةٌ من حزم Termux التي يُبنى بها تطبيقُ أندرويد، يجلبها android/build_apk.py ببصمتها. ليست إصدارًا لمحراب. مصدرُ كلٍّ منها ووصفةُ بنائها: {B.RECIPES}"


def gh(*args):
    r = subprocess.run(["gh", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        B.die(f"gh {' '.join(args[:2])}: {r.stderr.strip()}")
    return r.stdout


def locked(lock):
    """⇒ {اسمُ الأصل: الحزمة}. وما لا معماريّةَ له مرّةً واحدة."""
    return {os.path.basename(B.mirror_url(e)): e for arch in lock["termux"].values() for e in arch.values()}


def upload():
    """يرفع كلَّ ما يقدر عليه، ثمّ يقف إن بقي ما حذفه Termux قبل أن يُنسخ."""
    if B.MIRROR_TAG not in gh("release", "list", "--limit", "1000", "--json", "tagName", "-q", ".[].tagName").split():
        # سابقُ نشرٍ وليس الأحدث: لا يعرضه موقعٌ ولا محدِّثٌ إصدارًا لمحراب.
        gh("release", "create", B.MIRROR_TAG, "--prerelease", "--latest=false", "--title", TITLE, "--notes", NOTES)
    # رفعٌ انقطع قد يُبقي أصلًا ناقصًا باسمه: ما تمّ وبصمتُه بصمةُ القفل هو وحدَه عندنا، وغيرُه يُستبدل.
    done = [a for a in json.loads(gh("release", "view", B.MIRROR_TAG, "--json", "assets"))["assets"] if a["state"] == "uploaded"]
    # بلا بصمةٍ من GitHub لا نعرف أهو أصلُنا أم غيرُه: نقف، ولا نرفع فوقه.
    blind = [a["name"] for a in done if not a.get("digest")]
    if blind:
        B.die("أصولٌ في الإصدار لا يعطي gh بصمتَها، فلم يُرفع شيء: " + "، ".join(blind) + " — حدِّث gh وأعد المحاولة، فإن بقيت فنزّلها وقارنها بما في القفل قبل أن تمسّها")
    have = {(a["name"], a["digest"]) for a in done}
    lost = []
    with tempfile.TemporaryDirectory() as tmp:
        for name, e in sorted(locked(B.load_lock()).items()):
            if (name, e["digest"]) in have:
                continue
            try:
                data = B.fetch(B.TERMUX + B.urllib.parse.quote(e["file"]), e["digest"], os.path.join(tmp, "cache"), skip=(404,))
            except FileNotFoundError:
                lost.append(e["file"])
                continue
            path = os.path.join(tmp, name)
            with open(path, "wb") as f:
                f.write(data)
            gh("release", "upload", B.MIRROR_TAG, path, "--clobber")
            print("✅ رُفع " + name)
    if lost:
        B.die("حذفها Termux وليست عندنا: " + "، ".join(lost) + " — حدِّث القفل (‏python android/build_apk.py --update-lock) وجرّب التطبيق")
    print("✅ كلُّ ما في القفل في الإصدار")


def version(e):
    return re.fullmatch(r"[^_]+_(.+)_(?:all|aarch64|x86_64)\.deb", os.path.basename(e["file"]))[1]


def changes(old, new):
    """⇒ أسطرُ «الحزمة: القديمُ ← الجديد». والتي أُعيد بناؤها بالرقم نفسِه تُذكر: بصمتُها غيرُ الأولى."""
    out = {}
    for arch, packages in new["termux"].items():
        for name, e in packages.items():
            was = old["termux"].get(arch, {}).get(name)
            if was != e:
                a, b = version(was) if was else "جديدة", version(e)
                out[f"- {name}: " + (f"{a} ← {b}" if a != b else f"{b}، بُنيت من جديد")] = None
    return sorted(out)


def main(argv):
    if argv == ["upload"]:
        return upload()
    if len(argv) == 2 and argv[0] == "changes":
        with open(argv[1], encoding="utf-8") as f:
            return print("\n".join(changes(json.load(f), B.load_lock())))
    sys.exit(__doc__)


if __name__ == "__main__":
    main(sys.argv[1:])
