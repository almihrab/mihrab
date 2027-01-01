# -*- coding: utf-8 -*-
"""[T393] تطبيقُ أندرويد: ما يُحكم عليه من بانيه وملفّاته بلا شبكةٍ ولا SDK. وتشغيلُه نفسُه في android.yml على محاكٍ.

  ‏(١) التنزيل: ما خالفت بصمتُه المقفَلة لا يُستعمل ولا يبقى في المخبأ، و404 من Termux يقول كيف يُحدَّث القفل.
  ‏(٢) القفل: كلُّ حزمةٍ في المعماريّتين ببصمة، وإصداراتُ npm في روابطها.
  ‏(٣) الخادم: ثنائيّاتُ نظام البناء لا تُحمَل، والوحداتُ الأربع تُستبدل، وغيابُ ما يُستبدل يوقف البناء.
      والوحدتان المصرَّفتان مستقلّتان بمكتبة C++ عن Node.
      والرخص: لكلّ محزومٍ نصُّ رخصته ومصدرُ شيفرته في التطبيق، وما لا نصَّ له يوقف البناء.
  ‏(٤) رقمُ الإصدار يزيد بزيادة النسخة: أندرويد يرفض تثبيتَ الأقدم.
  ‏(٥) التوقيع: مفتاحُ CI من أسراره، ومفتاحُ الجهاز يُولَّد مرّةً خارج المستودع.
  ‏(٦) العقد: اسمُ الحزمة تجريبيّ، والخادمُ على 127.0.0.1 برمزٍ عشوائيّ، ولا يُفتح غيرُه
      بلا تشفير، والخدمةُ لا يناديها تطبيقٌ آخر، والأذوناتُ هذه لا غيرُها، والمُجرِّبُ يقصد التطبيقَ نفسَه.

    python tests/static/test_android_app.py
"""
import hashlib
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import textwrap
import urllib.error
import zipfile
from xml.etree import ElementTree

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
APP = os.path.join(ROOT, "android")
sys.path.insert(0, APP)
import build_apk as B  # noqa: E402

ran = bad = 0


def report(ok, label, detail=""):
    global ran, bad
    ran += 1
    if not ok:
        bad += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok or not detail else " — " + str(detail)))


def read(*rel):
    return pathlib.Path(APP, *rel).read_text(encoding="utf-8")


def stops(fn):
    """⇒ نصُّ الخطأ الذي أوقف الباني، أو "" إن لم يقف."""
    try:
        fn()
    except SystemExit as e:
        return str(e.code)
    return ""


tmp = tempfile.mkdtemp(prefix="mihrab-android-")

# ── (١) التنزيل ──
sha = lambda d: "sha256:" + hashlib.sha256(d).hexdigest()  # noqa: E731
served, calls = {"https://x/a": b"good"}, []


def fake_get(url):
    calls.append(url)
    if not isinstance(served.get(url), bytes):
        raise urllib.error.HTTPError(url, served.get(url, 404), "", None, None)
    return served[url]


B.get = fake_get
cache = os.path.join(tmp, "cache")
report(B.fetch("https://x/a", sha(b"good"), cache) == b"good" and B.fetch("https://x/a", sha(b"good"), cache) == b"good" and len(calls) == 1,
       "المطابقُ يُنزَّل مرّةً ثمّ يُقرأ من المخبأ", calls)
before = sorted(os.listdir(cache))
msg = stops(lambda: B.fetch("https://x/a", sha(b"other"), cache))
report("البصمةُ غيرُ المقفَلة" in msg and sorted(os.listdir(cache)) == before, "ما خالف بصمتَه يوقف البناء ولا يبقى في المخبأ", msg)
[pathlib.Path(cache, f).write_bytes(b"tampered") for f in before]
report(B.fetch("https://x/a", sha(b"good"), cache) == b"good", "مخبأٌ عُدِّل لا يُؤخذ منه: يُنزَّل من جديد")
report(not B.digest_ok(b"good", "md5:" + hashlib.md5(b"good").hexdigest()) and not B.digest_ok(b"good", ""), "بصمةٌ بنوعٍ آخر أو فارغةٌ لا تُقبل")
report("--update-lock" in stops(lambda: B.fetch(B.TERMUX + "pool/x.deb", sha(b""), cache)), "‏404 من Termux يقول كيف يُحدَّث القفل")

# ── نسختُنا من حزم Termux [T817] ──
import termux_mirror as M  # noqa: E402
e = {"file": "pool/main/libc/libc++/libc++_30-1_x86_64.deb", "digest": sha(b"deb")}
url, theirs = B.mirror_url(e), B.TERMUX + "pool/main/libc/libc%2B%2B/libc%2B%2B_30-1_x86_64.deb"
report(url == B.urls.get("downloads") + f"termux-packages/{sha(b'deb')[7:19]}-libc___30-1_x86_64.deb", "أصلُ الحزمة عندنا باسمٍ يبدأ ببصمتها، ولا يبدّل GitHub منه حرفًا", url)
served[theirs] = b"deb"
calls.clear()
report(B.fetch_deb(e, os.path.join(tmp, "c1")) == b"deb" and calls == [url, theirs], "ما لم يُرفع إلى إصدارنا بعدُ يُؤخذ من Termux", calls)
del served[theirs]
served[url] = b"deb"
report(B.fetch_deb(e, os.path.join(tmp, "c2")) == b"deb" and calls[2:] == [url], "وما حذفه Termux يُبنى من إصدارنا، ولا يُسأل Termux عنه", calls)
served.update({url: 503, theirs: b"deb"})
msg = stops(lambda: B.fetch_deb(e, os.path.join(tmp, "c5")))
report(msg == "", "وتعطّلُ GitHub لا يوقف البناءَ ما دامت عند Termux", msg)
B.get = lambda u: fake_get(u) if u == theirs else (_ for _ in ()).throw(urllib.error.URLError("انقطع"))
try:
    got = B.fetch_deb(e, os.path.join(tmp, "c6"))
except urllib.error.URLError as err:
    got = err
B.get = fake_get
report(got == b"deb", "ولا انقطاعُ الاتّصال به", got)
served.update({url: b"swapped", theirs: b"deb"})
report("البصمةُ غيرُ المقفَلة" in stops(lambda: B.fetch_deb(e, os.path.join(tmp, "c3"))), "وأصلٌ بُدّل في إصدارنا يوقف البناء")
del served[url], served[theirs]
report("--update-lock" in stops(lambda: B.fetch_deb(e, os.path.join(tmp, "c4"))), "وما ليس في الموضعين يقول كيف يُحدَّث القفل")
asked, keep = [], B.fetch
B.fetch = lambda u, *a, **k: (asked.append(u), sys.exit("وقف"))
stops(lambda: B.add_runtime(None, None, {"termux": {"x86_64": {"libc++": e}}}, "x86_64", tmp, os.path.join(tmp, "rt")))
B.fetch = keep
report(asked == [url] and B.license_sources({"termux": {"x86_64": {"libc++": e}}, "npm": {}}, "x86_64")["libc++"][1] == "Binary: " + url,
       "ومنه يأخذ البناءُ حزمَه، وإليه يشير ملفُّ الرخص", asked)
old = {"termux": {"x86_64": {"a": {"file": "pool/a_1-1_x86_64.deb", "digest": "1"}, "b": {"file": "pool/b_2_all.deb", "digest": "1"}, "c": {"file": "pool/c_3_all.deb", "digest": "1"}}}}
new = {"termux": {"x86_64": {"a": {"file": "pool/a_1-2_x86_64.deb", "digest": "2"}, "b": {"file": "pool/b_2_all.deb", "digest": "2"}, "c": old["termux"]["x86_64"]["c"]}}}
new["termux"]["aarch64"] = {"d": {"file": "pool/d_4_aarch64.deb", "digest": "1"}}
report(M.changes(old, new) == ["- a: 1-1 ← 1-2", "- b: 2، بُنيت من جديد", "- d: جديدة ← 4"], "ما تغيّر في القفل يُعرض حزمةً حزمة", M.changes(old, new))
one, two, both = ({"file": f"pool/{n}.deb", "digest": sha(n.encode())} for n in ("one_1_x86_64", "two_1_aarch64", "both_1_all"))
gone = {"file": "pool/gone_1_all.deb", "digest": sha(b"gone")}
served.update({B.TERMUX + x["file"]: x["file"][5:-4].encode() for x in (one, two, both)})
said, load, gh = [], B.load_lock, M.gh
asset = lambda x, state="uploaded", d=None: {"name": os.path.basename(B.mirror_url(x)), "state": state, "digest": d or x["digest"]}  # noqa: E731
have = {"tags": "docs-media\nv1", "assets": [asset(one), asset(two, "starter"), asset(both, d=sha(b"half"))]}


def fake_gh(*args):
    said.append(args)
    if args[1] == "upload":
        said[-1] = args[:3] + (os.path.basename(args[3]), pathlib.Path(args[3]).read_bytes()) + args[4:]
    if args[1] == "view":
        return json.dumps({"assets": have["assets"]})
    return have["tags"] if args[1] == "list" else ""


M.gh, B.load_lock = fake_gh, lambda: {"termux": {"x86_64": {"g": gone, "o": one, "b": both}, "aarch64": {"t": two, "b": both}}}
msg = stops(M.upload)
ups = [c[2:] for c in said if c[1] == "upload"]
report(sorted(ups) == sorted(("termux-packages", os.path.basename(B.mirror_url(x)), x["file"][5:-4].encode(), "--clobber") for x in (two, both)),
       "يُرفع ما ليس في الإصدار أو انقطع رفعُه، مرّةً لما تشترك فيه المعماريّتان، ولا يُعاد ما فيه", ups)
report("pool/gone_1_all.deb" in msg and "pool/one" not in msg and "--update-lock" in msg, "وما حذفه Termux قبل نسخه يُسمّى بعد رفع غيره، ومعه علاجُه", msg)
make = [c for c in said if c[1] == "create"]
report(len(make) == 1 and {"--prerelease", "--latest=false"} <= set(make[0]), "والإصدارُ يُنشأ أوّلَ مرّة سابقَ نشر: لا يُعرض إصدارًا لمحراب", make)
said.clear()
have.update(tags="v1\ntermux-packages", assets=[asset(x) for x in (one, two, both, gone)])
report(stops(M.upload) == "" and [c[1] for c in said] == ["list", "view"], "وإصدارٌ فيه كلُّ شيءٍ لا يُكتب فيه", said)
for blank in ({"digest": None}, {"digest": ""}, {}):
    said.clear()
    have["assets"] = [{**{k: v for k, v in asset(one).items() if k != "digest"}, **blank}]
    msg = stops(M.upload)
    report(asset(one)["name"] in msg and "فلم يُرفع شيء" in msg and [c[1] for c in said] == ["list", "view"], "وأصلٌ بلا بصمةٍ من GitHub يوقف الرفع، ولا يُرفع فوقه", (msg, said))
have["assets"] = [asset(x) for x in (one, two, both, gone)]
served[B.TERMUX + gone["file"]] = 503
have["assets"].pop()
report("HTTP 503" in stops(M.upload), "وتعطّلُ Termux ساعةً لا يُقال فيه إنّه حذفها")
M.gh, B.load_lock = gh, load

# ── توقيعُ فهرس Termux ── على InRelease حقيقيٍّ محفوظٍ كما نُزّل
real = pathlib.Path(ROOT, "tests/static/termux_inrelease.txt").read_bytes()
DAY, INDEX = 1798516079, "main/binary-aarch64/Packages"   # ساعةُ توقيعه
signed = B.signed_release(real, DAY + 86400)
report(signed.get(INDEX) == "sha256:c2b175e37b4e0fb840069fa0619a6c5c9cc8e88ed4f46fdc3d5c4b50ed0e52d2", "‏InRelease بتوقيع Termux يُقبل، وتُقرأ منه بصماتُ الفهارس", signed.get(INDEX))
evil = b" " + b"0" * 64 + b"  1 " + INDEX.encode() + b"\n"
body = real[real.index(b"\n\n") + 2:real.index(b"-----BEGIN PGP SIGNATURE")]
for what, data in {"بُدّل فيه حرف": real.replace(b"c2b175e3", b"c2b175e4"), "بلا توقيع": body, "فارغ": b""}.items():
    report("توقيعُه ليس" in stops(lambda: B.signed_release(data, DAY)), f"‏InRelease {what}: لا يُحدَّث به القفل")
for data in (evil + real, real + evil):
    try:
        got = B.signed_release(data, DAY)[INDEX]
    except SystemExit:
        got = signed[INDEX]
    report(got == signed[INDEX], "وما أُلصق خارج التوقيع لا يُقرأ", got)
pin, B.TERMUX_KEY = B.TERMUX_KEY, "0" * 40
report("توقيعُه ليس" in stops(lambda: B.signed_release(real, DAY)), "ومفتاحٌ غيرُ المثبَّتة بصمتُه يُرفض وإن صحّ توقيعُه")
B.TERMUX_KEY = pin
report("قديم" in stops(lambda: B.signed_release(real, DAY + 15 * 86400)), "وفهرسٌ موقَّعٌ قديمٌ لا يُرجع القفلَ إلى حزمٍ سابقة")
report("المستقبل" in stops(lambda: B.signed_release(real, DAY - 2 * 86400)), "ولا فهرسٌ يسبق الساعةَ بأكثرَ من يوم")
repo, B.TERMUX_REPO = B.TERMUX_REPO, "x11 stable"
report("ليس فهرسَ «x11 stable»" in stops(lambda: B.signed_release(real, DAY)), "ومستودعٌ آخرُ بالمفتاح نفسِه لا يُقبل")
B.TERMUX_REPO = repo
# التحديثُ كلُّه، والتوقيعُ مفروغٌ منه: ما يُكتب في القفل من فهرسٍ بصمتُه في الموقَّع.
keep = B.signed_release, B.LOCK, B.load_lock
pool = "\n\n".join(f"Package: {p}\nFilename: pool/{p}_9_all.deb\nSHA256: {'a' * 64}" for p in B.PACKAGES).encode()
B.LOCK, B.load_lock = os.path.join(tmp, "new.lock.json"), lambda: {"termux": {}, "npm": {}}
dist, paths = B.TERMUX + "dists/stable/", [f"main/binary-{a}/Packages" for a in B.ABIS.values()]
served.update({dist + "InRelease": real, **{dist + p: pool for p in paths}})
seen = []
B.signed_release = lambda data: seen.append(data) or {paths[0]: sha(pool), paths[1]: sha(b"other")}
msg = stops(B.update_lock)
report(paths[1] in msg and "غيرُ التي في InRelease" in msg and seen == [real] and not os.path.exists(B.LOCK), "وفهرسٌ لا يطابق الموقَّعَ يوقف التحديث، ولا يُكتب القفل", msg)
B.signed_release = lambda data: {p: sha(pool) for p in paths[:1]}
report("غيرُ التي في InRelease" in stops(B.update_lock) and not os.path.exists(B.LOCK), "وفهرسٌ لا يذكره الموقَّعُ كذلك")
B.signed_release = lambda data: {p: sha(pool) for p in paths}
msg = stops(B.update_lock)
report(msg == "" and "_9_all.deb" in pathlib.Path(B.LOCK).read_text(encoding="utf-8"), "وما طابقه يُكتب في القفل", msg)
B.signed_release, B.LOCK, B.load_lock = keep

# ── (٢) القفل ──
lock = B.load_lock()
report(sorted(lock["termux"]) == sorted(B.ABIS.values()) and all(sorted(v) == sorted(B.PACKAGES) for v in lock["termux"].values()),
       "القفلُ فيه حزمُ المعماريّتين كلُّها، ولا زيادة")
report(all(re.fullmatch(r"sha256:[0-9a-f]{64}", e["digest"]) and e["file"].endswith((f"_{a}.deb", "_all.deb"))
           for a, v in lock["termux"].items() for e in v.values()), "كلُّ حزمةٍ ببصمتها وبمعماريّتها")
report(set(lock["npm"]) == {"node-pty", "@parcel/watcher", "node-addon-api"}
       and all(e["integrity"].startswith("sha512-") and e["url"].endswith(f"-{e['version']}.tgz") for e in lock["npm"].values()),
       "مصادرُ npm الثلاثة ببصمةٍ وإصدارٍ يطابق رابطَه")
report(B.parse_index("Package: a\nVersion: 1\nFilename: pool/a.deb\nSHA256: ab\n\nPackage: b\nFilename: pool/b.deb\n") == {"a": {"file": "pool/a.deb", "digest": "sha256:ab"}},
       "فهرسُ Termux: حزمةٌ بلا بصمةٍ لا تدخل القفل")

# ── (٣) الخادم ──
server = os.path.join(tmp, "server")
FILES = ["out/server-main.js", "out/server-main.js.map", "node", "node.exe", "node_modules/x/build/Release/x.node", "node_modules/@vscode/ripgrep/bin/rg",
         "node_modules/rgb/rgb.js", "node_modules/node-pty/build/Release/pty.node", "node_modules/node-pty/conpty.dll", "extensions/git/dist/askpass.sh", *B.REPLACED]
for rel in FILES:
    p = pathlib.Path(server, rel)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(b"from server")
built = {}
for f in B.BUILT.values():
    built[f] = os.path.join(tmp, f)
    pathlib.Path(built[f]).write_bytes(b"from ndk")


def pack(name):
    payload = B.Payload(os.path.join(tmp, name))
    try:
        dropped = B.add_server(payload, server, built)
    finally:
        payload.close()
    with tarfile.open(os.path.join(tmp, name)) as t:
        members = t.getmembers()
        return dropped, {m.name: t.extractfile(m).read() for m in members if m.isfile()}, [m.name + "/" * m.isdir() for m in members], [m.name for m in members if m.isfile() and m.mode & 0o100]


dropped, got, order, runs = pack("a.tar")
report(sorted(got) == sorted(["usr/etc/gitconfig"] + ["mihrab/" + r for r in ["out/server-main.js", "node_modules/rgb/rgb.js", "extensions/git/dist/askpass.sh", "android-pre.js", *B.REPLACED, *B.BUILT]]),
       "من الخادم ما ليس ثنائيًّا ولا خريطةَ مصدر، ومعه الوحداتُ الأربع", sorted(got))
report(sorted(dropped) == sorted(["node", "node.exe", "node_modules/x/build/Release/x.node", "node_modules/@vscode/ripgrep/bin/rg",
                                  "node_modules/node-pty/build/Release/pty.node", "node_modules/node-pty/conpty.dll"]), "ثنائيّاتُ نظام البناء كلُّها متروكة", dropped)
report(all(got["mihrab/" + r] == pathlib.Path(APP, f).read_bytes() for r, f in B.REPLACED.items()) and all(got["mihrab/" + r] == b"from ndk" for r in B.BUILT),
       "المستبدَلُ من ملفّاتنا وممّا صُرِّف، لا من الخادم")
report(runs == ["mihrab/extensions/git/dist/askpass.sh"], "سكربتاتُ الخادم وحدَها بإذن التشغيل: بلا إذنٍ لا يطلب Git الدخولَ إلى GitHub", runs)
report(len(order) == len(set(order)) and all(parent + "/" in order[:i] for i, n in enumerate(order) for parent in [os.path.dirname(n.rstrip("/"))] if parent),
       "كلُّ مجلّدٍ يُذكر في الأرشيف قبل ما فيه، مرّةً: ‏tar في أندرويد يرفض بعضَ ما لم يُذكر مجلّدُه", order)
real, linked = os.path.realpath, os.path.join(server, "out", "server-main.js")
os.path.realpath = lambda f, **kw: "/etc/passwd" if f == linked else real(f, **kw)  # وصلةٌ رمزيّة: لا تُنشأ على ويندوز بلا إذن
report("وصلةٌ في الخادم" in stops(lambda: pack("s.tar")), "وصلةٌ إلى خارج الخادم توقف البناء: لا يُحزَم ملفٌّ من جهاز البناء")
os.path.realpath = real
gone = next(iter(B.REPLACED))
os.remove(os.path.join(server, gone))
report(gone in stops(lambda: pack("b.tar")), "وحدةٌ تُستبدل غابت عن الخادم توقف البناء باسمها")


def deb(files):
    """⇒ أرشيفُ حزمةٍ وهميّة: نصٌّ، أو `->` ورابط."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w") as t:
        for name, body in files.items():
            m = tarfile.TarInfo(name)
            raw = body if isinstance(body, bytes) else body.encode()
            if raw.startswith(b"->"):
                m.type, m.linkname, raw = tarfile.SYMTYPE, body[2:], b""
            m.size = len(raw)
            t.addfile(m, None if m.issym() else io.BytesIO(raw))
    return tarfile.open(fileobj=io.BytesIO(buf.getvalue()))


def licensed(files, sources, name):
    lic, payload = B.Licenses(), B.Payload(os.path.join(tmp, name))
    with deb(files) as t:
        for m in t:
            lic.see(m.name, m, t)
    try:
        lic.write(payload, sources)
    finally:
        payload.close()
    with tarfile.open(os.path.join(tmp, name)) as t:
        return {m.name: t.extractfile(m).read().decode() for m in t if m.isfile()}


DOCS = {"share/doc/bash/copyright": "->../../LICENSES/GPL-3.0.txt", "share/LICENSES/GPL-3.0.txt": "GPL!", "share/doc/libicu/LICENSE": "404: Not Found",
        "share/doc/nodejs-lts/copyright": "node and ICU", "share/doc/zlib/readme": "not a license"}
sources = B.license_sources(lock, "aarch64")
report(set(sources) == {*B.PACKAGES, *lock["npm"]} - {"termux-licenses"} and all(any("Source" in l and "https://" in l for l in v) for v in sources.values()),
       "كلُّ ما يُحزَم يُذكر مصدرُ شيفرته", sources)
got = licensed(DOCS, {n: sources[n] for n in ("bash", "libicu")}, "l.tar")
report("GPL!" in got["usr/share/licenses/bash.txt"] and B.RECIPES + "bash" in got["usr/share/licenses/bash.txt"] and "node and ICU" in got["usr/share/licenses/libicu.txt"],
       "نصُّ الرخصة المشتركُ يُؤخذ من رابطه، ونصُّ libicu من Node", got)
wheel = io.BytesIO()
with zipfile.ZipFile(wheel, "w") as z:
    for n, body in (("pip/x.py", "code"), ("pip-1.dist-info/METADATA", "meta"), ("pip-1.dist-info/licenses/LICENSE.txt", "pip itself"),
                    ("pip-1.dist-info/licenses/src/pip/_vendor/msgpack/COPYING", "inside pip")):
        z.writestr(n, body)
got = licensed({"lib/python3.14/ensurepip/_bundled/pip-1-py3-none-any.whl": wheel.getvalue()}, {"python-ensurepip-wheels": ["pip"]}, "w.tar")
report(got["usr/share/licenses/python-ensurepip-wheels.txt"] == "pip\n\npip itself\n\ninside pip", "رخصةُ pip ورخصُ ما ضمنه تُؤخذ من حزمته نفسِها", got)
report("zlib" in stops(lambda: licensed(DOCS, {"zlib": sources["zlib"]}, "m.tar")), "محزومٌ بلا نصّ رخصةٍ يوقف البناء باسمه")

built, tools = [], os.path.join(tmp, "ndk")
clang = pathlib.Path(tools, "toolchains", "llvm", "prebuilt", {"win32": "windows-x86_64", "darwin": "darwin-x86_64"}.get(sys.platform, "linux-x86_64"),
                     "bin", "clang++" + (".exe" if os.name == "nt" else ""))
clang.parent.mkdir(parents=True)
clang.write_bytes(b"")
real = B.run, B.npm_source, B.module_version
B.run, B.npm_source, B.module_version = built.append, lambda lock, name, cache, work: os.path.join(tmp, name), lambda server, name: lock["npm"][name]["version"]
B.compile_modules(lock, tmp, "x86_64", tools, tmp, tmp, tmp)
B.run, B.npm_source, B.module_version = real
modules = [c for c in built if "-std=c++20" in c]
report(len(modules) == 2 and all("-static-libstdc++" in c and "-Wl,-Bsymbolic" in c for c in modules),
       "الوحدتان المصرَّفتان لا تأخذان من مكتبة C++ التي في Node: خلطُهما يُتلف الذاكرة", modules)

# ── (٤) الإصدار ──
order = ["1.99.99999", "1.143.18627", "1.143.18628", "1.144.1", "2.0.0", "20.999.99999"]
codes = [B.version_code(v) for v in order]
report(codes == sorted(set(codes)) and codes[-1] < 2_100_000_000, "رقمُ الإصدار يزيد بزيادة النسخة، وتحت سقف أندرويد", codes)
report("رقمُ إصدارٍ لا يُقرأ" in stops(lambda: B.version_code("1.143")), "نسخةٌ لا تُقرأ توقف البناء")

# ── (٥) التوقيع ──
ran_tools = []
B.run = lambda cmd, env=None: ran_tools.append((cmd, env)) or pathlib.Path(cmd[cmd.index("-keystore") + 1]).write_bytes(b"k")
report(not pathlib.Path(B.LOCAL_KEY).is_relative_to(ROOT), "المفتاحُ المحلّيُّ خارج المستودع", B.LOCAL_KEY)
B.LOCAL_KEY = os.path.join(tmp, "home", "k.jks")
for name in ("MIHRAB_ANDROID_KEY", "MIHRAB_ANDROID_KEY_PASS"):
    os.environ.pop(name, None)
twice = [B.signing_key("keytool") for _ in range(2)]
report(len(ran_tools) == 1 and all(key == B.LOCAL_KEY for key, _ in twice), "مفتاحُ الجهاز يُولَّد مرّةً ويبقى: وإلّا لم يُثبَّت بناءٌ فوق سابقه", ran_tools)
os.environ["MIHRAB_ANDROID_KEY_PASS"] = "s3cret"
report("مفتاحُ التوقيع ناقص" in stops(lambda: B.signing_key("keytool")), "كلمةٌ بلا مفتاحٍ توقف البناء، ولا يُوقَّع بمفتاحٍ آخر")
os.environ["MIHRAB_ANDROID_KEY"] = os.path.join(tmp, "none.jks")
report("مفتاحُ التوقيع ناقص" in stops(lambda: B.signing_key("keytool")), "مفتاحٌ لا ملفَّ له يوقف البناء")
os.environ["MIHRAB_ANDROID_KEY"] = B.LOCAL_KEY
key, env = B.signing_key("keytool")
report(key == B.LOCAL_KEY and env["MIHRAB_ANDROID_KEY_PASS"] == "s3cret" and len(ran_tools) == 1, "المفتاحُ المُعطى يُستعمل بكلمته")
for name in ("MIHRAB_ANDROID_KEY", "MIHRAB_ANDROID_KEY_PASS"):
    os.environ.pop(name, None)
report("لا تُوقَّع بمفتاح هذا الجهاز" in stops(lambda: B.signing_key("keytool", True)) and len(ran_tools) == 1, "نسخةُ النشر بلا مفتاحنا لا تُوقَّع")
report([bool(B.UNSIGNED.search(n)) for n in ("a-unsigned.apk", "a-unsigned.aab", "a.apk", "a-unsigned.zip")] == [True, True, False, False], "يُوقَّع ما بُني بلا توقيعٍ وحدَه")
builder = read("build_apk.py")
report('sign(o.sdk, made, o.out)' in builder and 'signing_key(keytool, "-release-" in os.path.basename(unsigned))' in builder and "{'release-' if release else ''}" in builder, "ونسخةُ النشر تُعرف من اسم ملفّها حين تُوقَّع وحدَها")
report('"--ks-pass", "env:MIHRAB_ANDROID_KEY_PASS"' in builder and "pass:" not in builder.replace("-storepass:env", ""), "كلمةُ المفتاح لا تُكتب في أمرٍ يراه غيرُه")
flow = pathlib.Path(ROOT, ".github", "workflows", "android.yml").read_text(encoding="utf-8")
steps = [s for s in flow.split("\n      - ") if "secrets." in s]
report(len(steps) == 1 and "android/build_apk.py --sign" in steps[0] and re.search(r'\[\[ -n "\$KEY" && -n "\$MIHRAB_ANDROID_KEY_PASS" \]\] \|\| \{ echo "[^"]+"; exit 1; \}', steps[0])
       and "trap 'rm -f \"$MIHRAB_ANDROID_KEY\"' EXIT" in steps[0], "المفتاحُ في خطوة التوقيع وحدَها، وغيابُه يوقفها، ويُحذف بعدها", steps)
report(flow.count("build_apk.py") == 2 and "build_apk.py --server server --abi ${{ matrix.abi }} --unsigned" in flow, "أدواتُ البناء تعمل قبل أن يحضر المفتاح")
report("--out unsigned ${{ inputs.release && !matrix.emulator && '--release' || '' }}\n" in flow and "        default: false\n" in flow and 'for f in unsigned/*-unsigned.*; do ' in steps[0] and "          path: dist/*\n" in flow,
       "نسخةُ النشر تُطلب بالاسم، ولـarm64 وحده: وx86_64 يبقى نسخةً يدخلها المُجرِّب، وتُوقَّع الحزمتان وتُرفعان")
refuse = re.search(r'from="\$\(gh api "repos/\$GITHUB_REPOSITORY/actions/runs/\$RUN_ID" --jq \.head_repository\.full_name\)"\s+'
                   r'\[\[ "\$from" == "\$GITHUB_REPOSITORY" \]\] \|\| \{ echo "[^"]+"; exit 1; \}', flow)
report(refuse and refuse.end() < flow.index("gh run download"), "لا يُوقَّع بمفتاحنا خادمٌ بُني في نسخةٍ متفرّعة")

# ── (٦) العقد ──
manifest, service, activity = read("AndroidManifest.xml"), read("src/dev/mihrab/android/ServerService.java"), read("src/dev/mihrab/android/MainActivity.java")
report('.redirectOutput(ProcessBuilder.Redirect.appendTo(new File(root, "server.log")))' in service, "ما قاله tar حين يفشل الفكُّ في سجلّ الخادم")
package = re.search(r'<manifest [^>]*package="([^"]+)"', manifest)[1]
report(package.endswith(".preview"), "اسمُ الحزمة تجريبيّ: لم يُنشر التطبيقُ بعد", package)
# [T881] نسخةُ النشر
public = B.release_manifest(manifest)
app = ElementTree.fromstring(public)
name = "{http://schemas.android.com/apk/res/android}"
report(app.get("package") == "dev.mihrab.ide" and app.find("application").get(name + "label") == "محراب" and app.find("application").get(name + "debuggable") is None,
       "نسخةُ النشر باسم محراب، ولا تُفتح للتنقيح", public[:200])
report(all(new in public for _, new in B.PREVIEW) and "لا تُعرف منه نسخةُ النشر" in stops(lambda: B.release_manifest(public)), "وبيانٌ تغيّر يوقف البناءَ، ولا تخرج نسخةٌ تجريبيّةٌ باسم النشر")
report("WebView.setWebContentsDebuggingEnabled((getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0);" in activity and activity.count("setWebContentsDebuggingEnabled(") == 1,
       "وصفحتُها لا يقرؤها من وصل الهاتفَ بـadb")
report(B.PORTS == {False: 48627, True: 48628} and "static final int PORT = Flavor.PORT;" in service and "static final int PORT = {PORTS[release]};" in builder,
       "النسختان على الهاتف نفسِه تعملان معًا: لكلٍّ منفذُها، ولا يتغيّر فيبقى ما حفظته الصفحة")
report(B.BUNDLE_CONFIG["optimizations"]["uncompressNativeLibraries"]["enabled"] is False and 'android:extractNativeLibs="true"' in public and "f\"--config={p('bundle.json')}\"" in builder,
       "وحزمةُ المتجر تُستخرج برامجُها على الهاتف: بغير ذلك لا يعمل Node ولا Git")
asked = sorted(e.get("{http://schemas.android.com/apk/res/android}name", "").removeprefix("android.permission.") for e in ElementTree.fromstring(manifest) if e.tag.startswith("uses-permission"))
report(asked == ["ACCESS_NETWORK_STATE", "FOREGROUND_SERVICE", "FOREGROUND_SERVICE_SPECIAL_USE", "INTERNET", "POST_NOTIFICATIONS"], "الأذوناتُ هذه لا غيرُها: زيادتُها قرارٌ يراه المستخدم")
report(re.search(r'<service android:name="dev\.mihrab\.android\.ServerService" android:exported="false"', manifest) and 'android:allowBackup="false"' in manifest,
       "الخدمةُ لا يناديها تطبيقٌ آخر، ولا يُنسخ رمزُ الخادم احتياطيًّا")
net = read("res/xml/net.xml")
report(net.count('cleartextTrafficPermitted="true"') == 1 and re.findall(r'"true"><domain [^>]*>([^<]+)</domain></domain-config>', net) == ["127.0.0.1"] and "base-config" not in net
       and 'android:networkSecurityConfig="@xml/net"' in manifest, "بلا تشفيرٍ إلى 127.0.0.1 وحدَه")
rules = [([d.text for d in c.findall("domain")], [len(a) for a in c.findall("trust-anchors")]) for c in ElementTree.fromstring(net).findall("domain-config")]
report(rules == [(["127.0.0.1"], []), (["content-autofill.googleapis.com"], [0])], "ولا شهادةَ تُقبل لعنوان ملء الحقول عند Google، وما عداه على حاله", rules)
report(any(m.get(name + "name") == "android.webkit.WebView.MetricsOptOut" and m.get(name + "value") == "true" for m in app.find("application").findall("meta-data")),
       "وقياساتُ WebView لا تُرسل إلى Google")
report('"--host", "127.0.0.1"' in service and '"--connection-token", secret,' in service and 'secret = UUID.randomUUID().toString()' in service and "--without-connection-token" not in service,
       "الخادمُ على 127.0.0.1 برمزٍ عشوائيّ: لا يدخله تطبيقٌ آخر على الهاتف")
listening = re.search(r'if \(l\.equals\("Extension host agent listening on " \+ PORT\)\) \{[^}]*token = secret; setReady\(true\);', service)
report(listening and service.count("setReady(true)") == 1 and not re.search(r"\bready = true", service) and "HttpURLConnection" not in service,
       "الصفحةُ لا تُفتح برمزها إلّا بعد أن يقول خادمُنا إنّه يستمع: المنفذُ قد يسبقه إليه تطبيقٌ آخر")
report(re.findall(r'exec\("/system/bin/rm", "-rf", (.+?)\);', service) == ['root + "/mihrab", root + "/usr"'] and service.count('"-rf"') == 1, "التحديثُ يمحو ملفّاتِ التطبيق وحدَها، لا المشاريع")
report('retry.setOnClickListener(v -> { if (stuck) { shown = null; patience = 30000; } start(); });' in activity and "if (failed) { status = STARTING; failed = false; }" in service
       and re.search(r"private void start\(\) \{ ServerService\.start\(this\); watch\(\); \}", activity), "من فشل عنده الخادمُ يعيد المحاولةَ فتبدأ من جديد")
report("@Override protected void onDestroy() { ui.removeCallbacksAndMessages(null); closePage(); super.onDestroy(); }" in activity
       and re.search(r"onRenderProcessGone\([^)]*\) \{\s*if \(v == web\) \{ closePage\(\); shown = null; \}\s*return true;", activity),
       "النافذةُ إن أُغلقت أُغلقت صفحتُها، والصفحةُ إن أسقطها النظامُ لا تُسقط التطبيق")
report("keep(web.getUrl());" in activity and "if (address == null) address = kept();" in activity
       and re.search(r'void keep\(String at\) \{\s*if \(at == null \|\| !at\.startsWith\(base\(\) \+ "\?"\)\) return;\s*address = at\.replaceAll\("&tkn=\[\^&\]\*\$", ""\);\s*getPreferences\(MODE_PRIVATE\)\.edit\(\)\.putString\("address", address\)\.apply\(\);', activity),
       "المجلّدُ المفتوحُ يُحفظ بلا رمز الخادم، فيُفتح هو بعد أن يُنهي النظامُ التطبيق")
report('return at.startsWith(base() + "?") && (folder == null || new File(folder).isDirectory()) ? at :' in activity, "ومجلّدٌ حُذف لا يُفتح، بل مجلّدُ المشاريع")
report(re.search(r"onJsBeforeUnload\([^)]*\) \{\s*new AlertDialog\.Builder.*?r\.cancel\(\)\).*?r\.confirm\(\)\)\.setOnCancelListener\(d -> r\.cancel\(\)\)\.show\(\);\s*return true;", activity, re.S), "سؤالُ مغادرة الصفحة بالعربيّة، ومن ألغاه بقي")
report("if (!failed) ui.postDelayed(this::watch, up ? 1000 : 200);" in activity, "النافذةُ تتابع الخادمَ والمحرّرُ ظاهر: من سقط خادمُه عاد وحدَه")
report("onPageFinished(WebView v, String u) { page.pageFinished(); keep(u); }" in activity and '''"(w=>!w?document.readyState:/-(json|tmTheme)( |$)/.test(w.className)?'up':'bare')(document.querySelector('.monaco-workbench'))", state''' in activity and activity.count("wait.setVisibility(View.GONE)") == 1 and "if (failed || !up) wait.setVisibility(View.VISIBLE);" in activity
       and "web = null; up = stuck = false;" in activity and re.search(r'\.monaco-workbench.*?if \(page != web \|\| up \|\| ServerService\.failed\) return;.*?\} else if \(!"\\"up\\""\.equals\(state\)\) \{.*?return;\s*\}[^\n]*\n[^\n]*\n\s*page\.postVisualStateCallback\(', activity, re.S),
       "شاشةُ الانتظار تذهب حين يظهر المحرّر، لا حين تنتهي صفحتُه: قد تنتهي ولا يبدأ")
report(re.search(r'if \("\\"bare\\""\.equals\(state\)\) \{\s*if \(bare == 0\) bare = SystemClock\.uptimeMillis\(\);\s*if \(SystemClock\.uptimeMillis\(\) - bare < 10000\) return;\s*\} else', activity)
       and "up = stuck = false; bare = 0;" in activity, "ومحرّرٌ لم تصل سمتُه لا يُرى بألوان غيرِ محراب، وسمةٌ لا تصل لا تحبسه أكثرَ من عشر ثوانٍ [T884]")
report(re.search(r"new WebView\.VisualStateCallback\(\) \{ @Override public void onComplete\(long id\) \{ drawn\(page\); \} \}\);", activity)
       and re.search(r"void drawn\(WebView page\) \{\s*if \(page != web \|\| up \|\| ServerService\.failed\) return;\s*up = true; stuck = false; patience = 15000; wait\.setVisibility\(View\.GONE\);", activity),
       "وتذهب حين يُرسم المحرّرُ لا حين يوجد في الصفحة: بينهما لحظةٌ داكنةٌ لا انتظارَ فيها ولا محرّر")
report("boolean ask = failed || stuck; String say = stuck && !failed ? STUCK : ServerService.status;" in activity and "if (!say.contentEquals(text.getText())) text.setText(say);" in activity
       and "spinner.setVisibility(ask ? View.GONE : View.VISIBLE); retry.setVisibility(ask ? View.VISIBLE : View.GONE);" in activity,
       "محرّرٌ لم يظهر بعد محاولتين: يُقال ما يُفعل ومعه زرُّ «أعد المحاولة»، لا دائرةٌ بلا نهاية")
report("if (web != null) web.setImportantForAccessibility(failed || !up ? View.IMPORTANT_FOR_ACCESSIBILITY_NO_HIDE_DESCENDANTS : View.IMPORTANT_FOR_ACCESSIBILITY_AUTO);" in activity,
       "قارئُ الشاشة يسمع شاشةَ الانتظار لا الصفحةَ خلفها، ويسمع المحرّرَ حين يظهر")
report(re.search(r"if \(!failed && web != null && !up\) look\(web\);", activity) and activity.count("|| up || ServerService.failed) return;") == 2,
       "خادمٌ وقف نهائيًّا يبقى سببُه وزرُّ «أعد المحاولة»، ولو ظهر المحرّرُ بعده")
report("if (!failed && web != null && !up) look(web);" in activity and "else if (!stuck && SystemClock.uptimeMillis() - loading > patience) { if (patience > 15000) stuck = true; else shown = null; patience *= 2; }" in activity
       and "web.requestFocus(); loading = SystemClock.uptimeMillis();" in activity and "private boolean asked, up, stuck; private long loading, bare, patience = 15000;" in activity
       and re.search(r"super\.onStart\(\); loading = SystemClock\.uptimeMillis\(\);[^\n]* watch\(\); \}", activity), "صفحةٌ لم يبدأ محرّرُها تُفتح من جديد، وتطول المهلةُ كلَّ مرّة")
report('if (!"\\"complete\\"".equals(state)) loading = SystemClock.uptimeMillis();' in activity, "وما دامت تُحمَّل فلا تُقاطَع: أوّلُ فتحٍ على هاتفٍ بطيءٍ يطول")
report('.appendQueryParameter("tkn", ServerService.token)' in activity and re.search(r"if \(!r\.isForMainFrame\(\) \|\| u\.startsWith\(base\(\)\)\) return false;", activity),
       "النافذةُ تفتح الخادمَ برمزه، وما عداه يُفتح في متصفّح الهاتف")
link = re.search(r"private WebView link\(\) \{.*?\n    \}\n", activity.replace("\r\n", "\n"), re.S)
report("w.setSupportMultipleWindows(true);" in activity and re.search(r"boolean onCreateWindow\([^)]*\) \{\s*closeLink\(\);\s*\(\(WebView\.WebViewTransport\) to\.obj\)\.setWebView\(link = link\(\)\);\s*to\.sendToTarget\(\);\s*return true;", activity),
       "رابطٌ خارجيٌّ له نافذتُه، فلا يغادر المحرّرُ صفحتَه ولا تتوقّف أزرارُه [T956]")
report(link and "setBlockNetworkLoads(true);" in link[0] and "if (!u.startsWith(base())) outside(u); else if (web != null) web.loadUrl(u);\n                return true;" in link[0]
       and "onRenderProcessGone" in link[0] and "return true; }\n        });" in link[0],
       "ونافذةُ الرابط لا تُحمِّل شيئًا: عنوانُها إلى متصفّح الهاتف، وما كان من المحرّر يُفتح فيه [T956]")
report(re.search(r'private void outside\(String u\) \{\s*if \(u\.startsWith\("https:"\) \|\| u\.startsWith\("http:"\) \|\| u\.startsWith\("mailto:"\)\)\s*try \{ startActivity\(new Intent\(Intent\.ACTION_VIEW, Uri\.parse\(u\)\)\); \}', activity)
       and re.search(r"u\.startsWith\(base\(\)\)\) return false;\s*outside\(u\);\s*return true;", activity),
       "وروابطُ الويب والبريد، لا غيرُها، تخرج إلى الهاتف من النافذة ومن الصفحة [T956]")
report(re.search(r"private void closePage\(\) \{\s*closeLink\(\);", activity) and "if (link != null) link.destroy(); link = null;" in activity and "if (v == link) closeLink(); });" in activity,
       "ولا تبقى نافذةُ رابطٍ بعد فتحه [T956]")
secrets = read("src/dev/mihrab/android/Secrets.java")
report("WebResourceResponse key = Secrets.answer(r, base());" in activity and re.search(r"Secrets\.offer\(base\(\)\);\s*Pages\.offer\(getFilesDir\(\)\);\s*web\.loadUrl\(", activity)
       and '"vscode-secret-key-path=/" + PATH + "; path=/; ' in secrets, "الدخولُ إلى GitHub يبقى بعد إعادة الفتح: الصفحةُ تعرف من أين تأخذ مفتاحَ أسرارها قبل أن تُفتح [T633]")
report("if (!r.getUrl().toString().equals(base + PATH)) return null;" in secrets and 'if ("POST".equals(r.getMethod())) key = key(); else {' in secrets, "والمفتاحُ لطلب صفحتنا وحدَه")
report('KeyStore.getInstance("AndroidKeyStore")' in secrets and 'KEY_ALGORITHM_HMAC_SHA256, "AndroidKeyStore")' in secrets and "if (!store.containsAlias(PATH)) {" in secrets
       and "catch (GeneralSecurityException | IOException | RuntimeException e) { code = 500;" in secrets, "ومفتاحُه في مخزن مفاتيح أندرويد يُولَّد مرّةً واحدة، وتعذُّرُه خطأٌ لا مفتاحٌ آخر: المفتاحُ الآخرُ يمحو ما حُفظ")
# [T887] إطارُ الصفحات («مرحبًا»، ومعاينةُ ماركداون، وصفحاتُ الإضافات) عنوانُه على خادمٍ لمايكروسوفت، وملفّاتُه معنا.
pages = read("src/dev/mihrab/android/Pages.java")
report("return key != null ? key : Pages.answer(r, getFilesDir());" in activity and "shouldInterceptRequest(WebResourceRequest r) { return answer(r, root); }" in pages
       and 'if (host == null || !host.toLowerCase(java.util.Locale.ROOT).endsWith(HOST)) return null;' in pages and pages.count("return null;") == 1 and 'HOST = ".vscode-cdn.net"' in pages,
       "الصفحاتُ داخل المحرّر من ملفّات التطبيق: تُفتح بلا شبكة، ولا يُسأل خادمُ مايكروسوفت عن شيء [T887]")
report(sorted(re.findall(r'lib \+ "/(lib\w+\.so)"\)?, new File\(root, "usr/bin/', service)) == sorted(v for k, v in B.PROGRAMS.items() if k.startswith("bin/"))
       and 'link(lib + "/libgit-remote-http.so", new File(root, "usr/libexec/git-core/" + n))' in service, "ما يربطه التطبيقُ في usr هو ما يحزمه الباني")
# [T347] Git وبايثون وnpm. وما يفعله المُشغِّلُ في tests/android/exec.test.sh، وعملُها معًا في المُجرِّب.
taken = ["bin/python", "bin/python3", "bin/python3.14", "bin/npm", "bin/npx", "lib/python3.14/os.py", "lib/python3.14/ensurepip/_bundled/pip-26.3-py3-none-any.whl",
         "lib/python3.14/lib-dynload/_ssl.cpython-314.so", "lib/node_modules/npm/bin/npm-cli.js", "libexec/git-core/git-submodule", "share/git-core/templates/info/exclude"]
left = ["bin/python3.14-config", "bin/py3compile", "lib/python3.14/test/test_os.py", "lib/python3.14/__pycache__/os.cpython-314.pyc", "lib/python3.14/tkinter/__init__.py",
        "lib/node_modules/npm/docs/output/x.html", "lib/node_modules/npm/man/man1/npm.1.gz", "libexec/git-core/git-svn", "bin/scalar"]
report([f for f in taken if not B.is_runtime(f)] == [] and [f for f in left if B.is_runtime(f)] == [], "بايثون بمكتبته وpip، وnpm، ومن Git ما يلزم؛ بلا اختباراتها ووثائقها",
       [f for f in taken if not B.is_runtime(f)] + [f for f in left if B.is_runtime(f)])
report("0o755 if m.mode & 0o100 else 0o644" in builder and '"native", "exec.c"' in builder and '"jni", "libmihrab-exec.so"' in builder
       and 'e.put("LD_PRELOAD", lib + "/libmihrab-exec.so");' in service and 'e.put("MIHRAB_USR", root + "/usr");' in service, "ما في مجلّد التطبيق من برامجَ وسكربتاتٍ يُشغَّل")
report('run([clang, "-x", "c", "-nostdlib++", f"--target=' in builder and re.search(r'"-Wl,-z,max-page-size=16384", "-Wl,--strip-all", os\.path\.join\(HERE, "native", "exec\.c"\)', builder),
       "والمُشغِّلُ لا يطلب libc++_shared.so، وهو في كلّ برنامج: ما شُغّل بلا LD_LIBRARY_PATH يسقط بها. ويُحمَّل في هاتفٍ صفحاتُه 16 ك.ب")
report('for (String n : new String[]{"git-remote-http", "git-remote-https"}) link(lib + "/libgit-remote-http.so",' in service, "Git يصل https لا http وحدَه: به GitHub كلُّه")
report('e.put("PYTHONHOME"' not in service, "بايثون تعرف مكانَها بنفسها: PYTHONHOME يُبطل بيئاتِ venv")
report('e.put("npm_config_prefix", root + "/home/.local");' in service and 'e.put("PATH", root + "/home/.local/bin:" + root + "/usr/bin:/system/bin");' in service,
       "ما يثبّته npm وpip يبقى بعد التحديث، ويوجد باسمه")
report('for (String n : new String[]{"git-upload-pack", "git-receive-pack"}) link(lib + "/libgit.so", new File(root, "usr/libexec/git-core/" + n));' in service,
       "Git يستنسخ من مجلّدٍ على الهاتف ويدفع إليه: ما يناديه في الطرف الآخر موجود")
report('e.put("GIT_EXEC_PATH", root + "/usr/libexec/git-core");' in service and 'e.put("GIT_SSL_CAINFO", root + "/usr/cacert.pem");' in service, "Git يجد أجزاءَه وشهاداتِ الهاتف")
report('e.put("GIT_CONFIG_SYSTEM", root + "/usr/etc/gitconfig");' in service, "Git يقرأ إعدادَ التطبيق")
said = [subprocess.run(["git", *a], capture_output=True, text=True, cwd=tmp, env={**os.environ, "GIT_CONFIG_SYSTEM": os.path.join(APP, "server", "gitconfig"), "GIT_CONFIG_GLOBAL": os.devnull}).stdout.strip()
        for a in (["ls-remote", "--get-url", "git@github.com:a/b.git"], ["ls-remote", "--get-url", "ssh://git@github.com/a/b.git"], ["config", "pull.rebase"], ["config", "init.defaultBranch"])]
report(said == ["https://github.com/a/b.git"] * 2 + ["false", "main"], "رابطُ ssh إلى GitHub يصير https، ومن سحب وفي الطرفين جديدٌ يُدمجان", said)
report("if (code == FILES) chosen(result == RESULT_OK && data != null ? uris(data) : null);" in activity and "        chosen(null);\n        shell.pageEnded();" in activity
       and "catch (ActivityNotFoundException e) { chosen(null); }" in activity, "«تحميل…» تُجاب ولو لم يُختر شيء: بلا جوابٍ لا تسأل الصفحةُ ثانية")
report("ClipData many = data.getClipData();" in activity and ".putExtra(Intent.EXTRA_ALLOW_MULTIPLE, p.getMode() == FileChooserParams.MODE_OPEN_MULTIPLE);" in activity, "ومن اختار ملفّاتٍ كثيرةً تدخل كلُّها")
# [T394] الصفحةُ لا تعرف من هذا شيئًا إلّا إن أخبرها التطبيق. ويقيسه المُجرِّبُ حيًّا، وهذا يقوله قبل المحاكي.
shell = read("src/dev/mihrab/android/Shell.java")
report(all(n in activity for n in ("shell.setKeyboard(in.isVisible(WindowInsets.Type.ime()));", "shell.setKeyboard(in.getSystemWindowInsetBottom() > in.getStableInsetBottom());",
                                   "if (shell != null) shell.setFontScale(c.fontScale);")), "التطبيقُ يخبر الصفحةَ بلوحة المفاتيح وخطّ النظام")
# [T1172] سحبةٌ تبدأ من طرف الشاشة يأخذها النظامُ «رجوعًا» فيغلق لوحةَ المفاتيح، والصفحةُ لا تراها. ويقيسه المُجرِّبُ حيًّا حيث الرجوعُ بالإيماءة، ويفعّلها emulator.sh.
row = re.search(r"KEY_ROW_HEIGHT = (\d+);", pathlib.Path(ROOT, "patches", "core", "mihrabKeys.ts").read_text(encoding="utf-8")).group(1)
report("                typing = in.isVisible(WindowInsets.Type.ime());\n" in activity
       and "        root.addOnLayoutChangeListener((v, l, t, r, b, ol, ot, or, ob) -> {\n            if (Build.VERSION.SDK_INT < 30) return;\n" in activity
       and f"int end = b - t - v.getPaddingBottom(), row = Math.round({row} * getResources().getDisplayMetrics().density);" in activity
       and "v.setSystemGestureExclusionRects(typing ? List.of(new Rect(0, end - row, r - l, end)) : List.of());" in activity,
       "وتقليبُ صفّ المفاتيح من طرف الشاشة لا يُحسب رجوعًا: ارتفاعُ الصفّ وحدَه، ما دامت لوحةُ المفاتيح مفتوحة")
report("\nadb shell cmd overlay enable-exclusive --category com.android.internal.systemui.navbar.gestural\n" in pathlib.Path(ROOT, "tests", "android", "emulator.sh").read_text(encoding="utf-8"),
       "والمحاكي يرجع بالإيماءة: بغيرها لا يقيس المُجرِّبُ سحبةَ الطرف")
report("onPageStarted(WebView v, String u, Bitmap icon) { page.pageEnded(); }" in activity and re.search(r"onPageFinished\([^)]*\) \{[^}]*page\.pageFinished\(\);", activity)
       and 'case "ready": ready = true; sendState(); break;' in shell, "التطبيقُ يحيّي كلَّ صفحةٍ حتّى تجيب، ثمّ يخبرها بالحال")
report("        if (!loaded || !visible || ready) return;" in shell and "ui.postDelayed(greeting, ++greetings < MINUTE ? RETRY_MS : LATER_MS);" in shell
       and "void pageFinished() { loaded = true; greetings = 0; greet(); }" in shell,
       "والتحيّةُ تُعاد حتّى تجيب الصفحةُ ولو طال: محرّرٌ يظهر متأخّرًا لا يبقى بلا قناة")
report("void setVisible(boolean now) { visible = now; greet(); }" in shell and "        ui.removeCallbacks(greeting);\n" in shell and "RETRY_MS = 250, LATER_MS = 5000, MINUTE = 60000 / RETRY_MS;" in shell
       and "if (shell != null) shell.setVisible(true); watch(); }" in activity and "if (shell != null) shell.setVisible(false); super.onStop(); }" in activity,
       "وصفحةٌ لا تجيب أبدًا (لوحيٌّ يعرف نفسَه حاسوبًا) تُسأل قليلًا بعد دقيقة، ولا تُسأل والتطبيقُ في الخلفيّة")
report("void pageEnded() { page++; loaded = ready = false; port = null; setAny(false); }" in shell and "        shell.pageEnded(); root.removeView(web);" in activity,
       "صفحةٌ ذهبت تذهب معها قناتُها وتحيّتُها وحقُّها في زرّ الرجوع")
report("if (shell == null || !shell.back()) moveTaskToBack(true);" in activity and "if (any) d.registerOnBackInvokedCallback(" in shell and "else d.unregisterOnBackInvokedCallback(" in shell,
       "الرجوعُ يغلق ما في الصفحة قبل أن يخرج، في إصدارات أندرويد كلّها")
report("SDK_INT >= 36) getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, SystemOnBackInvokedCallbacks.moveTaskToBackCallback(this));" in activity,
       "الخروجُ بزرّ الرجوع يُبقي النافذةَ وصفحتَها: من عاد وجد ما ترك")
report('case "paste": send(new JSONObject().put("type", "clipboard").put("id", m.getInt("id")).put("text", clipboard())); break;' in shell
       and "getItemAt(0).getText();" in shell, "الحافظةُ تُقرأ حين تُسأل عنها الصفحةُ وحدَه، ونصًّا لا ملفًّا")
report("clip == null || clip.getItemCount() == 0 ? null : clip.getItemAt(0).getText();" in shell and 'return text == null ? "" : text.toString();' in shell,
       "الحافظةُ الفارغةُ نصٌّ فارغٌ لا انهيار، وما فيها يصل الصفحة")
smoke = pathlib.Path(ROOT, "tests", "android", "smoke.mjs").read_text(encoding="utf-8")
report("return Build.VERSION.SDK_INT >= 30 ? WindowInsets.CONSUMED : in.consumeSystemWindowInsets().consumeDisplayCutout();" in activity
       and "ok(edge === '0px', " in smoke, "وحوافُّ النظام تُحسب مرّةً واحدة: ما ترك التطبيقُ مكانَه لا يُمرَّر إلى الصفحة [T869]")
# لا يعمل المُجرِّبُ في الطلبات بل يدويًّا (android.yml)، فاسمٌ يتكرّر بعد ربطٍ يمرّ أخضر.
if shutil.which("node"):
    parsed = subprocess.run([shutil.which("node"), "--check", os.path.join(ROOT, "tests", "android", "smoke.mjs")], capture_output=True, text=True, encoding="utf-8")
    report(parsed.returncode == 0, "المُجرِّبُ يُقرأ: لا اسمَ مكرّرًا فيه ولا خطأَ صياغة [T365]", parsed.stderr[:300])
else:
    print("⏭️  لم تُقَس صياغةُ المُجرِّب: لا node")
report("await w.subscribe(dir, f, o); await w.unsubscribe(dir, f, o);" in smoke and re.search(r"ok\([^\n]*watched 400", smoke), "والمُجرِّبُ يشغّل مراقبَ الملفّات 400 مرّة: به يُعرف اختلاطُ مكتبتي C++")
port = str(B.PORTS[False])
report(f'const APP = "{package}"' in smoke and f"PORT = {port};" in smoke, "المُجرِّبُ يقصد التطبيقَ نفسَه ومنفذَه", (package, port))
emulator = pathlib.Path(ROOT, "tests", "android", "emulator.sh").read_text(encoding="utf-8")
cut = emulator.find("airplane-mode enable")
report("ok(after.every(other)," in smoke and "const same = (v, i) => Math.abs(v - before[i]) < 0.5;" in smoke and "ok((await read(same)).every(same)," in smoke,
       "المُجرِّبُ يقيس تغيّرَ الخطّ وعودةَ الخطّ")
report('[false, ".mihrab-phone-nav .label"], [false, ".mihrab-phone-head > .name"]];' in smoke and "ok(large, `" in smoke
       and "evaluate(\"['.part.statusbar', " in smoke and "every((v, i) => v > [15, 15, 13][i])" in smoke, "ومعه نصَّ الواجهة، والتطبيقُ مفتوحٌ وحين يُفتح")
report('  } finally {\n    if (scale) adb(["shell", "settings", ' in smoke.replace("\r\n", "\n"), "ويعيد خطَّ الجهاز إلى ما كان وإن فشلت التجربة")
report("const closed = !shown();" in smoke and re.search(r"ok\(closed && await happens\([^\n]*ولمسةٌ على الطرفيّة", smoke), "لمسةُ الطرفيّة تُقاس ولوحةُ المفاتيح مغلقةٌ قبلها")
report("ok(written && await backCloses()," in smoke and re.search(r"return open && await happens\([^\n]*!await commands\(\)\) && front\(\);", smoke),
       "وزرَّ الرجوع في الصفحة التي تُفتح بعد سقوط الخادم: لا يعمل فيها إلّا بالقناة")
report("const answered = question && await happens(" in smoke and "async () => !await asks());" in smoke and "ok(answered && front()," in smoke, "وزرَّ الرجوع ونافذةُ السؤال مفتوحة: يلغيها ولا يخرج")
report("ok(stays && await happens(" in smoke and "const stays = typing && shown() && await field();" in smoke and "list.height * 0.8" in smoke, "وإعادةَ تسمية ملفٍّ في أسفل المستكشف: تبقى لوحةُ المفاتيح والمؤشّرُ فيه")
report("!await commands(), 5000);\n      await sleep(1500);" in smoke, "المُجرِّبُ ينتظر لوحةَ المفاتيح بعد فتح الملفّ، فلا يخرج بـ«رجوع» من التطبيق")
sheet = re.search(r"^const SHEET_CLASS = '([\w-]+)';$", pathlib.Path(ROOT, "patches", "core", "mihrabMenuSheet.ts").read_text(encoding="utf-8"), re.M)
report(bool(sheet) and f"const menu = \"document.querySelector('.{sheet[1]}')\"," in smoke, "والقائمةَ حيث تُفتح على الهاتف: اللوحُ السفليّ باسمه في ‏mihrabMenuSheet.ts [T366]")
report("ok(added && named && await happens(\"التراجع\", async () => await wrote() === unedited, 5000) && shown(), `رأسُ الهاتف" in smoke and 'await touch(".mihrab-phone-head > .undo");' in smoke,
       "ورأسَ الهاتف: اسمَ الملفّ، و«تراجع» ولوحةُ المفاتيح باقية")
report("t.startsWith('الترميز: '))`)) && await cdp.evaluate(\"!document.querySelector('.part.statusbar')?.offsetHeight\"), `" in smoke
       and "await touch('.action-label[aria-label^=\"نهاية السطر\"]', 50, menu);" in smoke and "e.innerText.includes('CRLF'))\")), \"" in smoke, "وصفحةَ الحالة: ما فيها، ولمسَ بندٍ منها والشريطُ مخفيّ")
report("const returned = opened && await happens(" in smoke and "!await sheet() && await picked()" in smoke and "ok(returned && await happens(" in smoke and "async () => !await picked()) && front()," in smoke,
       "ورجوعين بعد التلميح: الأوّلُ يعيد شريطَ التحديد، والثاني يزيل التحديدَ ولا يخرج")
report("for (let was; was !== (was = shown());) await sleep(500);" in smoke, "ثمّ حتّى تستقرّ، فلا يتحرّك زرُّ التشغيل من تحت الإصبع")
report("ok(warned && await happens(" in smoke and "ok(await happens(\"المجلّدُ بعد الإنهاء\"" in smoke and 'adb(["shell", "am", "force-stop", APP]);\n    adb(["shell", "am", "start"' in smoke.replace("\r\n", "\n"), "وسؤالَ المغادرة، والمجلّدَ المفتوحَ بعد أن يُنهى التطبيق")
report(all(s in smoke for s in ('ok(beside, `', "document.querySelector('.editor-instance .mihrab-run-error-line') && !!document.querySelector('.mihrab-run-output.beside')\")), ", 'ok(roomy && shown() && await top() === null, `', "return !row || document.querySelector('.mihrab-run-button') ? null : [code.top, code.bottom - row.top,",
                                  'String(seen) === was && seen[3] < full * 0.6 && Math.abs(seen[0]) <= 1 && Math.abs(seen[1]) <= 2 && seen[2] >= 2.5', "async () => !shown() && await bottom() === null && await top() === 0)", 'ok(down, `')),
       "والهاتفَ بالعرض: الناتجَ بجانب الشيفرة، والكتابةَ، والعودةَ إلى الطول")
report('} finally {\n        set("user_rotation", side);\n        set("accelerometer_rotation", auto);\n' in smoke.replace("\r\n", "\n"), "ويعيد دورانَ الجهاز إلى ما كان وإن فشلت التجربة")
report("ok(less && await happens(" in smoke and "await pull(-whole / 2);" in smoke, "ومقبضَ التحديد يُسحب فيضيق المحدَّدُ ويعود")
report("ok(proposed && !covered && await happens(" in smoke and "if (proposed) await touch(offer);" in smoke, "والاقتراحَ في الشريط: يُكتب بلمسةٍ ونافذةُ المنبع مخفيّة")
report('const offer = ".mihrab-suggest-strip > button[aria-current=true]";' in smoke and 'insertText", { text: word[0] });' in smoke, "ومن أوّل حرف: ما يقبله Tab ملوّن")
report('android:windowSoftInputMode="stateUnchanged|adjustResize"' in manifest and "ok(same && !shown()," in smoke,
       "من أغلق لوحةَ المفاتيح وخرج يعود وهي مغلقة: بلا stateUnchanged يفتحها النظام")
report('[true, ".terminal-wrapper.active .xterm-rows"]' in smoke and 'touch(".terminal-wrapper.active .xterm-screen")' in smoke
       and all(".terminal-wrapper.active " in s for s in re.findall(r'touch\("([^"]*\.xterm[^"]*)"', smoke)),
       "المُجرِّبُ يقيس الطرفيّةَ الظاهرة: على جهازٍ بطيءٍ يفتح اثنتين")
report("const runs = button && await happens(\"التشغيل\", async () => await doing() === \"يعمل\" && alive());" in smoke and "ok(runs && !shown()," in smoke,
       "المُجرِّبُ يقيس أنّ الزرَّ يشغّل برنامجًا يعمل حقًّا، ولوحةُ المفاتيح مغلقة")
report("ok(out && await below() && !shown() && alive()," in smoke and "await below() && !await doing()) && front() && alive()," in smoke,
       "وأنّ الرجوعَ لا يوقفه، ومن خرج وعاد يجد شريطَه")
report('const over = open && await happens("الإيقاف", async () => await doing() === "أوقفته" && !alive());' in smoke and "ok(over," in smoke,
       "وأنّ «أوقف» لا يترك منه عمليّة")
report("const card = other && await happens(" in smoke and "ariaLabel === 'اذهب إلى الخطأ: missing is not defined، ${broken}، السطر 3'`));\n    ok(card," in smoke
       and 'if (card) await touch(".mihrab-run-output button.error");\n    const marked = card && await happens(' in smoke
       and "return !document.querySelector('.mihrab-run-output') && number?.innerText === '3' && !!line && getComputedStyle(line).backgroundColor !== 'rgba(0, 0, 0, 0)';" in smoke
       and "ok(marked && !shown()," in smoke, "المُجرِّبُ يقيس بطاقةَ الخطأ، ولمستَها إلى السطر نفسِه ملوَّنًا، ولوحةُ المفاتيح مغلقة")
report("return node && /enabled=\"true\"/.test(node) &&" in smoke and "const out = zips().filter(z => !had.includes(z));" in smoke
       and 'ok(told && packed.includes("missing(a);"),' in smoke, "المُجرِّبُ يقيس أنّ التصدير كتب في ملفّات الهاتف ZIP فيه المشروع")
report('ok(lines[0] === "hook 42" && lines[1] === "1",' in smoke and 'ok(lines[2] === "True" && /^\\d+\\./.test(lines[3] ?? ""),' in smoke and 'ok(lines[4] === "4",' in smoke
       and "env -u LD_LIBRARY_PATH date +bare\n" in smoke and 'ok(lines[5] === "bare",' in smoke and 'ok(await happens("الدخول", () => /^smoke-user:smoke-pass$/m.test(said347()), 30000),' in smoke,
       "المُجرِّبُ يقيس الأدوات: خطّافٌ ببايثون، وvenv وnpm، وسحبٌ يدمج، وبرنامجٌ ببيئةٍ منقوصة، ودخولٌ يصل خادمَ Git")
report("ariaLabel === \"اذهب إلى الخطأ: NameError: name 'missing' is not defined، ${py}، السطر 3\"`));\n    ok(bitten," in smoke, "وزرَّ التشغيل لملفّ بايثون، وبطاقةَ خطئه")
report("await cdp.evaluate(FEEL);\n      adb([\"shell\", \"input\", \"swipe\"," in smoke and "if (hold < 500 && ms >= 500) {" in smoke and "if (again) await touch(selector, hold, root, up, false);" in smoke,
       "ولمسةٌ أطالها الجهازُ تُعاد مرّةً واحدةً ويُقال، وما لم يصل لا يُعاد")
aimed = re.findall(r'"swipe", \.\.\.([^\n]*?), (?:String\(hold\)|"\d+")', smoke)
report(len(aimed) == smoke.count('"swipe"') and all(a == "path" or a.startswith("await onScreen(") for a in aimed) and "const path = await onScreen([x, y, x, y - up]);" in smoke
       and "const { screenX, screenY } = JSON.parse((await pages()).find(t => t.id === at).description);" in smoke and "(i % 2 ? screenY : screenX)" in smoke,
       "وكلَّ لمسةٍ حيث الصفحةُ من الشاشة كما يقوله WebView: فتحةُ الكاميرا عن يسارها بالعرض [T1191]", aimed)
report("() => secret() === `kept-${pid}`" in smoke and "/secret-${pid}.txt`); killServer(); anew = await editor(" in smoke and "ok(anew && await happens(\"السرُّ بعد إعادة الفتح\"," in smoke and "ok(!/kept-/.test(await cdp.evaluate(" in smoke and "localStorage.getItem('secrets.provider')" in smoke, "المُجرِّبُ يقيس أنّ سرًّا حُفظ يُقرأ بعد إعادة الفتح، ومُعمًّى في التخزين")
report("""ok(offered && await happens("حقلُ المنبع", () => cdp.evaluate("!document.querySelector('.scm-view .scm-input')"), 5000),""" in smoke,
       "المُجرِّبُ يقيس ألّا حقلَ آخرَ للوصف في قائمة التغييرات")
report("ok(saved && /^[0-9a-f]{40}$/m.test(inApp(`cat ${git}/refs/heads/main " in smoke and 'await happens("عرضُ النشر", async () => (await bar()).includes("انشر على GitHub")),' in smoke and "ok(least >= 48," in smoke and ".placeholder.replaceAll('\\u2060', '').includes('${depot}') &&" in smoke and "for (const at of [`0-a-git-${pid}`, depot])" in smoke,
       "المُجرِّبُ يقيس أنّ الإيداعَ من شاشة التغييرات صار في Git، وأنّ ما يُلمس فيها بارتفاع الإصبع")
report("() => tip(hub) !== before && tip(hub) === tip(git), 30000);" in smoke and 'await arrived("انشر على GitHub", "")' in smoke and 'ok(second && await arrived("دفع إيداع واحد", sent),' in smoke,
       "المُجرِّبُ يقيس أنّ زرَّ النشر ثمّ زرَّ الدفع أوصلا الإيداعَ إلى الخادم، لا أنّ الشريطَ قال ذلك")
report('includes("Active default network: none");\n    ok(online === !cut,' in smoke and 'includes("والدفع ينتظر الشبكة"), 5000) && !tip(hub),' in smoke, "المُجرِّبُ يقيس أنّ الصفحةَ تعرف حالَ شبكة الهاتف، وأنّ الدفعَ ينتظرها")
report("ok(new Set(rightward).size >= 5 && rightward.every((x, i) => !i || x >= rightward[i - 1]) && String(leftward) === String(rightward.toReversed())," in smoke, "المُجرِّبُ يقيس أنّ السهمين في سطرٍ مختلطٍ إلى حيث يشيران، ذهابًا وعودة")
report("ok(big > plain * 1.5 && opened === open && Math.abs(again - plain) < 1 && Math.abs(moved - place) < 3," in smoke, "المُجرِّبُ يقيس أنّ إصبعين يكبّران الشيفرةَ ويصغّرانها، ولا يفعلان ما تفعله اللمسة")
report("ok(theme === \"up\"," in smoke, "المُجرِّبُ يقيس أنّ شاشةَ الانتظار تعرف سمةَ المحرّر، بنصّ التطبيق نفسِه [T884]")
report("ok(placed && hidden && await happens(\"العودةُ إلى المعاينة\", async () => await cdp.evaluate(\"window.stayed\") && await layer()) && await happens(\"نصُّ المعاينة بعد العودة\", previewed)," in smoke, "المُجرِّبُ يقيس أنّ المعاينةَ تبقى بعد «الملفّات» والعودة، في مكانها [T888]")
report("?.closest('.view-line > span') === line)" in smoke, "والإصبعان على نصٍّ لا على فراغ")
report("if (s.phone && !kept) ok(!await chat()," in smoke, "المُجرِّبُ يقيس أنّ المحادثةَ مغلقةٌ أوّلَ فتحٍ على الهاتف")
report("""ok(await happens("حالةُ الامتداد", async () => (await cdp.evaluate(state)).includes('"mihrab.sessions"')),""" in smoke, "المُجرِّبُ يقيس أنّ إضافةَ محراب تعمل بمدخل الخادم [T651]")
report("now.length === 1 && now[0].id === left" in smoke and "const left = at;" in smoke, "العودةُ إلى التطبيق تُقاس بصفحةٍ واحدةٍ هي التي تُركت")
report("|| echo --again)" in emulator and 'ARGV.includes("--again")) ok(false' in smoke, "التجربةُ الثانيةُ في CI تفشل إن لم تجد ما ثبّتته الأولى")
report(0 < cut < emulator.find("Active default network: none") < emulator.find("/smoke.mjs\""), "التجربةُ في CI بلا شبكة: التطبيقُ يعمل من نفسه")
wf = {n: pathlib.Path(ROOT, ".github", "workflows", n).read_text(encoding="utf-8") for n in ("android.yml", "build-matrix.yml", "termux-lock.yml")}
report("name: server-web-linux-${{ matrix.arch }}" in wf["build-matrix.yml"] and "/server.tar.zst" in wf["build-matrix.yml"]
       and "          path: ${{ runner.temp }}/server.tar.zst\n" in wf["build-matrix.yml"]
       and "-n server-web-linux-x64 " in wf["android.yml"] and "server-files/server.tar.zst" in wf["android.yml"], "أثرُ الخادم في البناء هو ما ينزّله سيرُ أندرويد")
weekly = wf["termux-lock.yml"]
report("- cron: '20 5 * * 0'" in weekly and "if: github.ref == 'refs/heads/main'" in weekly, "قفلُ Termux يُحدَّث كلَّ أحدٍ من main")
report(re.findall(r"(?m)^ +([a-z-]+): write", weekly) == ["contents"] and "secrets." not in weekly and "gh pr" not in weekly
       and re.findall(r"git push .*", weekly) == ['git push --force origin "HEAD:refs/heads/$branch"'] and "branch=bot/termux-lock" in weekly,
       "وصلاحيّتُه كتابةُ المحتوى وحدَها، ولا يدفع إلّا إلى فرعه")
report(re.search(r'id: current\n +continue-on-error: true\n(?: +.*\n){2} +run: python android/termux_mirror.py upload 2> >\(tee "\$RUNNER_TEMP/lost.txt" >&2\)\n', weekly) and "steps.current.outcome" in weekly
       and re.search(r"--update-lock\n +python android/termux_mirror.py upload\n", weekly), "وتُنسخ حزمُ القفل القائم ثمّ الجديد، ولا يُدفع قفلٌ لم تُنسخ حزمُه")


def bash():
    """‏bash الذي على العدّاء، وعلى ويندوز bash الذي مع Git لا الذي في System32 (‏WSL)."""
    found = shutil.which("bash")
    if os.name != "nt" or (found and "system32" not in found.lower()):
        return found
    # ‏git في ‎cmd/‎ أو ‎mingw64/bin/‎ من مجلّد Git، وbash في ‎bin/‎ منه.
    return next((str(d / "bin/bash.exe") for d in pathlib.Path(shutil.which("git") or "").parents if (d / "bin/bash.exe").is_file()), None)


# خطوةُ «الفرع» تُشغَّل بنصّها على مستودعين مؤقّتين: أصلٌ، ونسخةٌ منه فيها القفلُ الجديد.
step = textwrap.dedent(re.search(r"- name: الفرع\n.*?run: \|\n(.*)\Z", weekly, re.S)[1])
box = pathlib.Path(tmp, "flow")
(box / "work/android").mkdir(parents=True)
# بلا إعداد الجهاز: توقيعُ الإيداعات يفتح نافذةً تنتظر.
clean = {**{k: v for k, v in os.environ.items() if not k.startswith("GIT_")}, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1"}
env = {**clean, "RUNNER_TEMP": box.as_posix(), "GITHUB_STEP_SUMMARY": (box / "sum.md").as_posix(), "GITHUB_SERVER_URL": "https://gh", "GITHUB_REPOSITORY": "o/r"}


def git(*args, at="work"):
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", *args], cwd=box / at, env=clean, capture_output=True, text=True, encoding="utf-8", check=True).stdout.strip()


def flow(text, current="success"):
    """يكتب القفلَ في نسخةٍ على main ويشغّل الخطوة ⇒ (ملخّصُها، رأسُ الفرع في الأصل)."""
    git("reset", "-q", "--hard", "main0")
    (box / "work/android/runtime.lock.json").write_text(text, encoding="utf-8", newline="\n")
    (box / "sum.md").write_text("", encoding="utf-8")
    r = subprocess.run([bash(), "-eo", "pipefail", "-c", step], cwd=box / "work", env={**env, "CURRENT": current}, capture_output=True, text=True, encoding="utf-8")
    return (box / "sum.md").read_text(encoding="utf-8") if r.returncode == 0 else "خرج: " + r.stderr, git("for-each-ref", "--format=%(objectname)", "refs/heads/bot", at="origin.git")


git("init", "-q", "--bare", "origin.git", at=".")
git("init", "-q", "-b", "main")
git("remote", "add", "origin", (box / "origin.git").as_posix())
(box / "work/android/runtime.lock.json").write_text("old\n", encoding="utf-8", newline="\n")
(box / "work/android/termux_mirror.py").write_text("print('- bash: 1 ← 2')\n", encoding="utf-8")
(box / "lost.txt").write_text("❌ حذفها Termux: pool/x.deb\n", encoding="utf-8")
(box / "bin").mkdir()
(box / "bin/python").write_text(f'#!/bin/sh\nexec "{pathlib.Path(sys.executable).as_posix()}" -X utf8 "$@"\n', encoding="utf-8", newline="\n")
os.chmod(box / "bin/python", 0o755)
env["PATH"] = str(box / "bin") + os.pathsep + clean["PATH"]
git("add", ".")
git("commit", "-q", "-m", "0")
git("tag", "main0")
git("push", "-q", "origin", "main", "main:refs/heads/other", "main0", "main0:refs/tags/v1.143.1")
others = lambda: "\n".join(r for r in git("for-each-ref", "--format=%(refname) %(objectname)", at="origin.git").splitlines() if "refs/heads/bot/" not in r)  # noqa: E731
before = others()
none, first, again, newer, urgent = flow("old\n"), flow("new\n"), flow("new\n"), flow("newer\n"), flow("newer\n", "failure")
OPEN = "[افتح الطلب](https://gh/o/r/compare/main...bot/termux-lock?expand=1)"
report("لا جديدَ" in none[0] and OPEN not in none[0] and not none[1], "سيرُ القفل: لا جديد ⇒ لا يدفع ولا يطلب شيئًا", none)
report(all(x in first[0] for x in (OPEN, "- bash: 1 ← 2", "--ref bot/termux-lock", "gh run list")) and "⚠️" not in first[0] and first[1]
       and git("diff", "--name-only", "main0", first[1]) == "android/runtime.lock.json", "وجديدٌ ⇒ يدفع القفلَ وحدَه، وفي ملخّصه الرابطُ والتجربةُ وما تغيّر", first)
report("ما زال" in again[0] and OPEN in again[0] and again[1] == first[1], "والقفلُ نفسُه ينتظر ⇒ يُذكَّر به برابطه، ولا يُدفع ثانيةً", again)
report("أغلقه وأعد فتحَه" in newer[0] and newer[1] not in ("", first[1]), "وأحدثُ منه ⇒ يحلّ محلَّه، ويقول إنّ طلبًا مفتوحًا تُعاد فحوصُه", newer)
report(before.count("\n") == 3 and others() == before, "ولا يمسّ الدفعُ بالإجبار main ولا فرعًا آخر ولا وسمَ إصدار", others())
forced = {p.name: re.findall(r"(?m)^(?!\s*#).*git push .*(?:--force|--mirror|--delete| -f\b| \"?\+).*$", p.read_text(encoding="utf-8")) for p in pathlib.Path(ROOT, ".github/workflows").glob("*.yml")}
report({n for n, v in forced.items() if v} == {"termux-lock.yml"}, "ولا سيرَ غيرَه يدفع بالإجبار", forced)
report("⚠️" in urgent[0] and "pool/x.deb" in urgent[0], "وحزمةٌ ضاعت من قفل main ⇒ التحديثُ عاجلٌ، ويُسمّى ما ضاع", urgent)
report(wf["build-matrix.yml"].count("        if: runner.os == 'Linux' && matrix.native\n        continue-on-error: true\n") == 2, "أثرُ أندرويد لا يُسقط بناءَ لينكس")
uses = {n: set(re.findall(r"uses: (\S+)", t)) for n, t in wf.items()}
report(uses["android.yml"] <= uses["build-matrix.yml"] and all(re.search(r"@[0-9a-f]{40}$", u) for u in uses["android.yml"]), "إجراءاتُ سير أندرويد بإيداعات سير البناء نفسِها",
       uses["android.yml"] - uses["build-matrix.yml"])

shutil.rmtree(tmp, ignore_errors=True)
print(f"\n{ran - bad}/{ran} " + ("✅" if not bad else "❌"))
sys.exit(1 if bad else 0)
