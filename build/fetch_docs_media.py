#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يجلب فيديو التوثيق إلى `site/.video-cache/` كما يسجّله `site/data/media.lock.json` [MEDIA-01]، ويضيف إليه.

    python build/fetch_docs_media.py                    # من أصول إصدار `docs-media` في المستودع
    python build/fetch_docs_media.py --from DIR         # من مجلّدٍ محلّيٍّ فيه الملفّاتُ بأسمائها
    python build/fetch_docs_media.py --add FILE.mp4 --name الاسم
                                                        # يكتب مدخلَ الفيديو في القفل وينسخه إلى المخبأ
    (‏`--lock`/`--cache` لقفلٍ ومخبأٍ غيرِ اللذين في المستودع: أداةُ «متطابق» تجلب لمرجعٍ آخر)

الفيديو لا يُلتزَم في المستودع (ثنائيٌّ يكبر مع كلّ تحديث)، ولا يجلبه `site/build.py` (البناءُ بلا شبكة
[DET-01]). فهذا السكربتُ خطوةٌ قبل البناء: في CI قبل فحص الموقع وقبل النشر، ومحلّيًّا مرّةً.
وكلُّ ملفٍّ يُطابَق ببصمته sha256 وحجمه قبل أن يُكتَب باسمه: ما في المخبأ هو ما في القفل أو لا شيء،
فأصلٌ استُبدل في الإصدار أو جلبٌ مبتور لا يصل إلى زائر. وملفٌّ في المخبأ يطابق يُترَك بلا جلب.

و`--add` يقرأ البصمةَ والحجمَ من الملفّ، والأبعادَ والمدّةَ والصوتَ من صناديقه (‏`build/lib/mp4info.py`)،
ويرفض ما لا يصلح للموقع: غيرُ H.264، أو بلا `faststart`، أو فوق السقف. ثمّ يبقى رفعُه إلى الإصدار
(‏`gh release upload docs-media <الملفّ>` بالاسم الذي يطبعه) قبل دمج الطلب — والأصولُ القديمةُ لا تُحذف
من الإصدار: إيداعاتٌ سابقةٌ تُبنى بها، والتراجعُ يحتاجها.
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.error
import urllib.request

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(HERE, "lib"))
import mp4info  # noqa: E402
import urls  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "site"))
sys.dont_write_bytecode = True   # لا `__pycache__` في site/sitegen — [GEN-01]
import sitegen.text as text  # noqa: E402   تحقّقُ القفل نفسُه الذي يقرأ به البناء

LOCK = text.VIDEO_LOCK
CACHE = os.path.join(ROOT, "site", ".video-cache")
TRIES = 3


def _ok(data, e):
    return len(data) == e["size"] and hashlib.sha256(data).hexdigest() == e["sha256"]


def _download(url, size):
    """الملفُّ من url، بثلاث محاولاتٍ لعطبٍ عابر؛ و404 لا يُعاد: الأصلُ لم يُرفَع."""
    for n in range(1, TRIES + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "mihrab-docs-media"})
            with urllib.request.urlopen(req, timeout=120) as r:
                return r.read(size + 1)
        except urllib.error.HTTPError as err:
            if err.code == 404 or n == TRIES:
                raise SystemExit("❌ %s ← HTTP %d — هل رُفع الأصلُ إلى الإصدار بهذا الاسم؟" % (url, err.code))
        except (urllib.error.URLError, OSError) as err:
            if n == TRIES:
                raise SystemExit("❌ %s ← %s (بعد %d محاولات)" % (url, err, TRIES))
        time.sleep(2 ** n)


def fetch(src=None):
    tag, videos = text.read_video_lock()
    if not videos:
        print("ℹ️  لا فيديو في %s" % os.path.relpath(LOCK, ROOT))
        return 0
    base = urls.get("downloads") + tag + "/"
    os.makedirs(CACHE, exist_ok=True)
    for stem, e in sorted(videos.items()):
        dst = os.path.join(CACHE, e["file"])
        if os.path.isfile(dst):
            with open(dst, "rb") as f:
                if _ok(f.read(), e):
                    print("✅ %s في المخبأ" % e["file"])
                    continue
        if src:
            path = os.path.join(src, e["file"])
            if not os.path.isfile(path):
                raise SystemExit("❌ %s غيرُ موجودٍ في %s" % (e["file"], src))
            with open(path, "rb") as f:
                data = f.read(e["size"] + 1)
        else:
            data = _download(base + e["file"], e["size"])
        if not _ok(data, e):
            print("❌ %s لا يطابق القفل: ‎%d‎ بايت، والمتوقَّع ‎%d‎ ببصمة %s…"
                  % (e["file"], len(data), e["size"], e["sha256"][:12]), file=sys.stderr)
            return 1
        tmp = dst + ".part"
        with open(tmp, "wb") as f:
            f.write(data)
        os.replace(tmp, dst)
        print("✅ %s ‏(‎%d‎ كيلوبايت)" % (e["file"], len(data) // 1024))
    return 0


def add(path, stem):
    with open(path, "rb") as f:
        data = f.read()
    info = mp4info.info(data)
    video = [t for t in (info or {}).get("tracks", []) if t["handler"] == "vide"]
    if not info or len(video) != 1:
        raise SystemExit("❌ %s ليس MP4 بمسار فيديو واحد" % path)
    sha = hashlib.sha256(data).hexdigest()
    entry = {"file": "%s-%s.mp4" % (stem, sha[:12]), "sha256": sha, "size": len(data),
             "width": video[0]["width"], "height": video[0]["height"],
             "duration": round(info["duration"], 3),
             "audio": any(t["handler"] == "soun" for t in info["tracks"])}
    bad = mp4info.problems(data, entry)
    if bad:
        raise SystemExit("❌ %s: %s" % (path, "؛ ".join(bad)))
    lock = {"tag": "docs-media", "videos": {}}
    if os.path.isfile(LOCK):
        with open(LOCK, encoding="utf-8") as f:
            lock = json.load(f)
    lock["videos"][stem] = entry
    lock["videos"] = dict(sorted(lock["videos"].items()))
    # يُتحقَّق من القفل الجديد كما يقرؤه البناءُ (السقوفُ والشكل) **قبل** أن يحلّ محلَّ القائم: رفضٌ هنا
    # لا يترك في الشجرة قفلًا معطوبًا يوقف كلَّ بناءٍ بعده.
    tmp = LOCK + ".part"
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(lock, f, ensure_ascii=False, indent=2)
        f.write("\n")
    real = text.VIDEO_LOCK
    text.VIDEO_LOCK = tmp
    try:
        text.read_video_lock()
    except BaseException:   # أيُّ رفضٍ أو عطب: لا يبقى `.part` بجوار القفل
        os.remove(tmp)
        raise
    finally:
        text.VIDEO_LOCK = real
    os.replace(tmp, LOCK)
    os.makedirs(CACHE, exist_ok=True)
    shutil.copyfile(path, os.path.join(CACHE, entry["file"]))
    print("✅ «%s» في القفل ‏(‎%dx%d‎، ‎%.2f‎ ثانية%s)، وفي المخبأ.\n   ارفعه قبل الدمج: gh release upload %s %s"
          % (stem, entry["width"], entry["height"], entry["duration"], "" if entry["audio"] else "، بلا صوت",
             lock.get("tag", "docs-media"), os.path.join(CACHE, entry["file"])))
    return 0


def main(argv=None):
    global LOCK, CACHE
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--from", dest="src", metavar="DIR", help="مجلّدٌ محلّيٌّ بدلَ أصول الإصدار")
    ap.add_argument("--add", metavar="FILE.mp4", help="يكتب مدخلَ الفيديو في القفل وينسخه إلى المخبأ")
    ap.add_argument("--name", help="اسمُ الفيديو مع --add (يُدرَج بـ`![وصف](الاسم.mp4)`)")
    ap.add_argument("--lock", help="قفلٌ غيرُ site/data/media.lock.json")
    ap.add_argument("--cache", help="مخبأٌ غيرُ site/.video-cache")
    a = ap.parse_args(argv)
    if a.lock:
        LOCK = text.VIDEO_LOCK = os.path.abspath(a.lock)
    if a.cache:
        CACHE = os.path.abspath(a.cache)
    if a.add:
        if not (a.name and text._VID_NAME.match(a.name + ".mp4")):
            raise SystemExit("❌ ‏--name اسمٌ بحروفٍ لاتينيّةٍ صغيرةٍ وأرقامٍ وشرطات")
        return add(a.add, a.name)
    return fetch(a.src)


if __name__ == "__main__":
    sys.exit(main())
