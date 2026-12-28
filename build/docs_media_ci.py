#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""خطواتُ سير العمل `docs-media.yml` التي فيها منطق: أيُّ فيديو يُولَّد، وما يُرفع إلى الإصدار [MEDIA-03].

    python build/docs_media_ci.py names --sha SHA [--input "أ ب"]
    python build/docs_media_ci.py upload الاسم…        # ما غاب عن إصدار القفل من ملفّاتها يُرفع
    python build/docs_media_ci.py files الاسم…         # ما يُودَع في الفرع: القفلُ وغلافُ كلٍّ وترجمتُه
    python build/docs_media_ci.py preview DIR الاسم…   # الفيديو وغلافُه وترجمتُه والقفلُ في DIR للمعاينة
    python build/docs_media_ci.py message --sha SHA الاسم…  # رسالةُ إيداع السير، وفيها بصمةُ كلِّ سيناريو وُلِّد منه

‏`names` يطبع `names=<أسماء بمسافة>` لـ`$GITHUB_OUTPUT`: كلُّ سيناريو غيّره الفرعُ عن main ولم يُولَّد من نسخته
هذه، ومعه المُدخَلُ بالاسم إن أُعطي (‏`all` كلُّها) — فتشغيلٌ بيدك حلّ محلَّ تشغيلٍ ينتظر لا يُسقط ما كان له. وإيداعُ السير يكتب في رسالته لكلّ فيديو سطرَ
`Mihrab-Scenario: <الاسم> <بصمةُ ملفّ السيناريو>`، فالمولَّدُ ما بصمتُه في أحدث سطرٍ باسمه من الفرع (فسيناريو
أُعيد إلى نسخةٍ وُلِّدت قبلُ يُولَّد ثانيةً: الفيديو في الفرع من نسخةٍ بعدها) — لا ما تقوله
تواريخُ الترجمة، فترجمةٌ وُلِّدت مطابقةً لسابقتها، أو إيداعٌ أُعيد بناؤه على تعديلٍ أحدث، أو دمجٌ حلّ تعارضًا،
لا يُخفي سيناريو لم يُولَّد. والفرعُ كلُّه يُقاس لا الدفعةُ الأخيرة: دفعٌ بالإجبار، أو تشغيلٌ ألغاه GitHub لأنّ
أحدثَ منه ينتظر، أو إيداعٌ لم يُدفع — كلٌّ يترك سيناريو بلا فيديو، فيولّده التشغيلُ التالي. وفيديو وُلِّد
عندك ودُفع إلى فرع `video/` يُولَّد ثانيةً: لا بصمةَ له. وكلُّ اسمٍ سيناريو موجودٌ في `site/videos/` باسمٍ صالح، أو رفضٌ
برسالة: لا يُولَّد صوتٌ مدفوعٌ لاسمٍ خاطئ، ولا يصل اسمٌ غيرُ محسوبٍ إلى أمرٍ في الطرفية.

و`upload` لا يستبدل أصلًا قائمًا أبدًا: اسمُ الملفّ بصمتُه، فالقائمُ بالاسم نفسِه هو هو،
والأصولُ القديمة لا تُمسّ — إيداعاتٌ سابقةٌ تُبنى بها.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCENARIOS = os.path.join(ROOT, "site", "videos")
VIDEO_DIR = os.path.join(ROOT, "site", "assets", "video")
LOCK = os.path.join(ROOT, "site", "data", "media.lock.json")
CACHE = os.path.join(ROOT, "site", ".video-cache")
_NAME = re.compile(r"[a-z0-9][a-z0-9-]*")   # كما في make_docs_video.py، ويُطابَق بـfullmatch: لا سطرَ جديدًا في آخره
_SHA = re.compile(r"[0-9a-f]{40}")
_TRAILER = re.compile(r"(?m)^Mihrab-Scenario: ([a-z0-9][a-z0-9-]*) ([0-9a-f]{40})$")


def valid(name):
    return bool(_NAME.fullmatch(name))


def _git(*args):
    r = subprocess.run(["git", "-C", ROOT] + list(args), capture_output=True)
    if r.returncode:
        raise SystemExit("❌ git %s: %s" % (" ".join(args), r.stderr.decode("utf-8", "replace").strip()))
    return r.stdout.decode("utf-8")


def scenarios():
    return sorted(f[:-5] for f in os.listdir(SCENARIOS) if f.endswith(".json") and valid(f[:-5]))


def needs_app(name):
    """السيناريو يسجّل محرابًا نفسَه (‏`app`) لا صفحةً في الموقع: لا محرابَ على آلة السير، فيُولَّد بيد صاحبه."""
    try:
        with open(os.path.join(SCENARIOS, name + ".json"), encoding="utf-8") as f:
            s = json.load(f)
    except (OSError, ValueError):
        return False   # سيناريو لا يُقرأ ترفضه أداةُ التوليد برسالتها
    return isinstance(s, dict) and "app" in s


def changed(diff):
    """أسماءُ السيناريوهات من `git diff --name-only`: ‏site/videos/<الاسم>.json وحدَها، مرّةً واحدة."""
    out = []
    for line in diff.splitlines():
        m = re.fullmatch(r"site/videos/([^/]+)\.json", line.strip())
        if m and m.group(1) not in out:
            out.append(m.group(1))
    return out


def pick(given, branch_names, known, app=()):
    """المطلوبُ بالاسم (‏`all` كلُّها) وما يحتاجه الفرع؛ وكلُّ اسمٍ سيناريو موجود، أو SystemExit.
    و`app` ما يسجّل محرابًا نفسَه: يُترك من `all` ومن الفرع، ويُرفض إن سُمّي."""
    names = []
    if given is not None and given.strip():
        words = given.split()
        named = [n for n in words if n in app]
        if named:
            raise SystemExit("❌ «%s» يسجّل محرابًا نفسَه، ولا محرابَ هنا — ولِّده عندك: ‏`python build/make_docs_video.py %s --app …`"
                             % ("، ".join(named), named[0]))
        names = [n for n in known if n not in app] if words == ["all"] else words
    names = names + [n for n in branch_names if n not in app]
    seen = []
    for n in names:
        if not valid(n):
            raise SystemExit("❌ اسمُ الفيديو «%s» غيرُ صالح: حروفٌ لاتينيّةٌ صغيرةٌ وأرقامٌ وشرطاتٌ فقط، لا يبدأ بشرطة، وبلا ‎.json‎" % n)
        if n not in known:
            raise SystemExit("❌ لا سيناريو site/videos/%s.json — تحقّق من الاسم (بلا ‎.json‎)، أو اكتب all" % n)
        if n not in seen:
            seen.append(n)
    return seen


def blob(sha, name):
    """بصمةُ ملفّ السيناريو في الإيداع: تتغيّر بأيّ تعديلٍ فيه، ولا تتغيّر بإيداعٍ لا يمسّه."""
    return _git("rev-parse", "%s:site/videos/%s.json" % (sha, name)).strip()


def generated(base, sha):
    """‏{الاسم: البصمة} لآخر توليدٍ لكلّ فيديو في الفرع: من رسائل إيداعات السير بين نقطة الافتراق ورأسه،
    الأحدثُ أوّلًا (‏`--topo-order`: فرعٌ جانبيٌّ دُمج لا يسبق ما بعده)."""
    done = {}
    for name, b in _TRAILER.findall(_git("log", "--topo-order", "--format=%B", "%s..%s" % (base, sha))):
        done.setdefault(name, b)
    return done


def message(names, sha):
    """رسالةُ إيداع السير: سطرُ العنوان، ثمّ بصمةُ كلِّ سيناريو وُلِّد منه."""
    out = ["[MEDIA-03] فيديو التوثيق مولَّدٌ من سيناريوه: %s" % " ".join(names), ""]
    out += ["Mihrab-Scenario: %s %s" % (n, blob(sha, n)) for n in names]
    return "\n".join(out) + "\n"


def branch_names(sha):
    """ما يحتاج توليدًا في الفرع: سيناريوهاتٌ أُضيفت أو عُدِّلت عن main (والمنقولُ اسمٌ جديد) ولم يُولَّد من نسختها."""
    if not _SHA.fullmatch(sha or ""):
        raise SystemExit("❌ بصمةُ إيداعٍ غيرُ صالحة: «%s»" % sha)
    base = _git("merge-base", "origin/main", sha).strip()
    cand = changed(_git("diff", "--name-only", "--no-renames", "--diff-filter=AM", base, sha, "--", "site/videos/"))
    done = generated(base, sha)
    return [n for n in cand if done.get(n) != blob(sha, n)]


def lock_files(names, lock):
    """ملفُّ كلِّ اسمٍ في القفل، أو SystemExit: فيديو وُلِّد ولم يُكتب في القفل لا يُرفع."""
    vids = lock.get("videos", {})
    missing = [n for n in names if n not in vids]
    if missing:
        raise SystemExit("❌ ليس في القفل: %s — لم تسجّله أداةُ التوليد، فانظر خطوةَ «التوليد»" % "، ".join(missing))
    return [vids[n]["file"] for n in names]


def to_upload(files, assets):
    """ما ليس في الإصدار من الملفّات. والقائمُ بالاسم نفسِه لا يُعاد: الاسمُ بصمتُه."""
    have = set(assets)
    return [f for f in files if f not in have]


def branch_files(names):
    """ما يُودَع: القفلُ، وغلافُ كلِّ فيديو وترجمتُه — مساراتٌ من المستودع بشرطةٍ مائلة."""
    out = ["site/data/media.lock.json"]
    for n in names:
        out += ["site/assets/video/%s.png" % n, "site/assets/video/%s.vtt" % n]
    return out


def _gh(*args):
    r = subprocess.run(["gh"] + list(args), capture_output=True)
    if r.returncode:
        raise SystemExit("❌ gh %s: %s" % (" ".join(args[:2]), r.stderr.decode("utf-8", "replace").strip()))
    return r.stdout.decode("utf-8")


def _read_lock():
    with open(LOCK, encoding="utf-8") as f:
        return json.load(f)


def upload(names):
    lock = _read_lock()
    tag = lock.get("tag", "docs-media")
    files = lock_files(names, lock)

    def assets():
        return _gh("release", "view", tag, "--json", "assets", "-q", ".assets[].name").split()

    have = assets()
    for name in to_upload(files, have):
        path = os.path.join(CACHE, name)
        if not os.path.isfile(path):
            raise SystemExit("❌ %s ليس في المخبأ: لم يُولَّد هنا" % name)
        try:
            _gh("release", "upload", tag, path)
        except SystemExit:
            # فرعان ولّدا البايتاتِ نفسَها فسبق أحدُهما: الاسمُ بصمتُه، فالقائمُ هو هو.
            if name not in assets():
                raise
        print("✅ رُفع %s إلى %s" % (name, tag))
    for name in files:
        if name in have:
            print("✅ %s في %s من قبل" % (name, tag))
    return 0


def preview(out, names):
    """ما يُعايَن: فيديو كلِّ اسمٍ وغلافُه وترجمتُه، والقفلُ — لا كلُّ ما في المخبأ."""
    files = lock_files(names, _read_lock())
    os.makedirs(out, exist_ok=True)
    for n, f in zip(names, files):
        for src in (os.path.join(CACHE, f), os.path.join(VIDEO_DIR, n + ".png"), os.path.join(VIDEO_DIR, n + ".vtt")):
            shutil.copyfile(src, os.path.join(out, os.path.basename(src)))
    shutil.copyfile(LOCK, os.path.join(out, os.path.basename(LOCK)))
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    n = sub.add_parser("names")
    n.add_argument("--sha", required=True)
    n.add_argument("--input")
    for c in ("upload", "files", "preview", "message"):
        p = sub.add_parser(c)
        if c == "preview":
            p.add_argument("out")
        if c == "message":
            p.add_argument("--sha", required=True)
        p.add_argument("names", nargs="+")
    a = ap.parse_args(argv)
    known = scenarios()
    if a.cmd == "names":
        given = a.input if (a.input or "").strip() else None
        names = pick(given, branch_names(a.sha), known, [n for n in known if needs_app(n)])
        print("names=%s" % " ".join(names))
        return 0
    names = pick(" ".join(a.names), [], known)
    if a.cmd == "upload":
        return upload(names)
    if a.cmd == "preview":
        return preview(a.out, names)
    if a.cmd == "message":
        if not _SHA.fullmatch(a.sha):
            raise SystemExit("❌ بصمةُ إيداعٍ غيرُ صالحة: «%s»" % a.sha)
        sys.stdout.write(message(names, a.sha))
        return 0
    print("\n".join(branch_files(names)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
