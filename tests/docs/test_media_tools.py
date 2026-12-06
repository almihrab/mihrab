#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""أدواتُ فيديو التوثيق بلا شبكة [MEDIA-01]: قارئُ صناديق MP4، وسكربتُ الجلب، ونسخُ البناء.

    python tests/docs/test_media_tools.py

الحارسُ (‏`check_site.py`) يقيس مخرَجًا بُني من مخبأٍ سليمٍ دائمًا، فلا يمرّن ما يحمي حين لا يكون سليمًا:
جلبٌ ببايتٍ مقلوبٍ أو بحجمٍ زائد، ومخبأٌ معطوب، وفيديو بترميزٍ آخر أو بلا faststart، وقفلٌ يُكتب بـ`--add`.
فهنا ملفّاتُ MP4 مصنوعةٌ صندوقًا صندوقًا، ومجلّداتٌ مؤقّتة بدلَ الإصدار والمخبأ والقفل.
"""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
import pathlib
import struct
import sys
import tempfile

sys.dont_write_bytecode = True   # لا `__pycache__` في site/sitegen ولا build/ — [GEN-01]
ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
sys.path.insert(0, os.path.join(ROOT, "site"))
import mp4info  # noqa: E402
import sitegen.text as text  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass


def _load(name, rel):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ROOT, *rel.split("/")))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


fetch = _load("fetch_docs_media", "build/fetch_docs_media.py")
site_build = _load("site_build", "site/build.py")


# ── MP4 صندوقًا صندوقًا ──
def box(kind, payload):
    return struct.pack(">I4s", 8 + len(payload), kind.encode()) + payload


def full(kind, ver, payload):
    return box(kind, bytes([ver, 0, 0, 0]) + payload)


def trak(handler, codec, w=0, h=0, tkhd_ver=0):
    if tkhd_ver == 1:
        head = b"\x00" * 8 * 2 + b"\x00" * 4 + b"\x00" * 4 + b"\x00" * 8   # ctime mtime id reserved duration
    else:
        head = b"\x00" * 4 * 5
    tk = full("tkhd", tkhd_ver, head + b"\x00" * 8 + b"\x00" * 8 + b"\x00" * 36 + struct.pack(">II", w << 16, h << 16))
    hd = full("hdlr", 0, b"\x00" * 4 + handler.encode() + b"\x00" * 12)
    sd = full("stsd", 0, struct.pack(">I", 1) + box(codec, b"\x00" * 8))
    return box("trak", tk + box("mdia", hd + box("minf", box("stbl", sd))))


def mp4(codec="avc1", w=10, h=20, dur=11130, scale=1000, moov_first=True, audio=False, mvhd_ver=0, tkhd_ver=0,
        large_mdat=False, zero_mdat=False, video_tracks=1):
    if mvhd_ver == 1:
        mv = full("mvhd", 1, b"\x00" * 16 + struct.pack(">IQ", scale, dur) + b"\x00" * 80)
    else:
        mv = full("mvhd", 0, b"\x00" * 8 + struct.pack(">II", scale, dur) + b"\x00" * 80)
    tracks = trak("vide", codec, w, h, tkhd_ver) * video_tracks + (trak("soun", "mp4a") if audio else b"")
    moov = box("moov", mv + tracks)
    payload = b"\x00" * 64
    if large_mdat:
        mdat = struct.pack(">I4sQ", 1, b"mdat", 16 + len(payload)) + payload
    elif zero_mdat:   # حجمُ 0: الصندوقُ يمتدّ إلى آخر الملفّ
        mdat = struct.pack(">I4s", 0, b"mdat") + payload
    else:
        mdat = box("mdat", payload)
    ftyp = box("ftyp", b"isom\x00\x00\x02\x00")
    return ftyp + (moov + mdat if moov_first else mdat + moov)


ENTRY = {"width": 10, "height": 20, "duration": 11.13, "audio": False}
CHECKS = []      # وسومُ حالات الجلب والإضافة كما تُقاس: العددُ منها لا يُكتب باليد
COPY_CASES = 3

# (البايتات، تعديلٌ على المدخل، ما يُنتظَر في المشاكل أو None للسليم، الوسم)
MP4_CASES = [
    (mp4(), {}, None, "mp4-ok"),
    (mp4(mvhd_ver=1, tkhd_ver=1), {}, None, "mp4-v1-boxes"),
    (mp4(large_mdat=True), {}, None, "mp4-largesize"),
    (mp4(dur=11180), {}, None, "mp4-duration-within"),
    (mp4(dur=11190), {}, "مدّتُه", "mp4-duration-off"),
    (mp4(dur=11070), {}, "مدّتُه", "mp4-duration-short"),
    (mp4(zero_mdat=True), {}, None, "mp4-size-zero-box"),
    (mp4(scale=0), {}, "ليس MP4", "mp4-scale-zero"),
    (mp4(video_tracks=2), {}, "مسارُ فيديو", "mp4-two-video"),
    (mp4(video_tracks=0, audio=True), {"audio": True}, "مسارُ فيديو", "mp4-audio-only"),
    (mp4(codec="hvc1"), {}, "H.264", "mp4-hevc"),
    (mp4(codec="av01"), {}, "H.264", "mp4-av1"),
    (mp4(w=20, h=10), {}, "أبعادُه", "mp4-dims"),
    (mp4(moov_first=False), {}, "moov", "mp4-not-faststart"),
    (mp4(audio=True), {}, "فيه صوت", "mp4-audio-undeclared"),
    (mp4(), {"audio": True}, "بلا صوت", "mp4-audio-missing"),
    (mp4(audio=True), {"audio": True}, None, "mp4-audio-declared"),
    (mp4()[:-20], {}, "ليس MP4", "mp4-truncated"),
    (box("ftyp", b"isom") + box("mdat", b"x"), {}, "ليس MP4", "mp4-no-moov"),
    (b"not an mp4 at all", {}, "ليس MP4", "mp4-garbage"),
]


def mp4_cases(fails):
    for data, mod, want, tag in MP4_CASES:
        try:
            got = mp4info.problems(data, dict(ENTRY, **mod))
        except Exception as e:  # noqa: BLE001   انهيارٌ بدلَ رسالةٍ عطب، ويُرى في سطر الحالة بوسمها
            got = ["انهار: %r" % e]
        ok = (not got) if want is None else any(want in g for g in got)
        if not ok:
            fails.append("[MEDIA-01/%s] mp4info.problems: %r، والمتوقَّع %s" % (tag, got, "لا شيء" if want is None else want))


# ── الجلبُ والإضافة: قفلٌ ومخبأٌ و«إصدار» في مجلّدٍ مؤقّت ──
def _entry_for(data, stem="v"):
    sha = hashlib.sha256(data).hexdigest()
    return {"file": "%s-%s.mp4" % (stem, sha[:12]), "sha256": sha, "size": len(data), "width": 10, "height": 20,
            "duration": 11.13, "audio": False}


@contextlib.contextmanager
def _sandbox():
    real = text.VIDEO_LOCK, fetch.LOCK, fetch.CACHE
    with tempfile.TemporaryDirectory() as d:
        dirs = {k: os.path.join(d, k) for k in ("src", "cache")}
        for p in dirs.values():
            os.makedirs(p)
        dirs["lock"] = os.path.join(d, "media.lock.json")
        try:
            yield dirs
        finally:
            text.VIDEO_LOCK, fetch.LOCK, fetch.CACHE = real


def _run_fetch(argv):
    """‏(رمزُ الخروج، النصّ): ‏`SystemExit` برسالةٍ خروجٌ بـ1 كما يراه CI، وأيُّ استثناءٍ آخرَ انهيار."""
    out = io.StringIO()
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            rc = fetch.main(argv)
    except SystemExit as e:
        rc = e.code if isinstance(e.code, int) else 1
        out.write(str(e.code))
    except Exception as e:  # noqa: BLE001   انهيارٌ بدلَ رسالة: خروجٌ غيرُ 0 و1، ويُرى في سطر الحالة بوسمها
        rc = 99
        out.write("انهار: %r" % e)
    return rc, out.getvalue()


def fetch_cases(fails):
    data = mp4()

    def check(tag, cond, why):
        CHECKS.append(tag)
        if not cond:
            fails.append("[MEDIA-01/%s] %s" % (tag, why))

    def setup(dirs, src_bytes=None, cache_bytes=None):
        e = _entry_for(data)
        with open(dirs["lock"], "w", encoding="utf-8") as f:
            json.dump({"tag": "docs-media", "videos": {"v": e}}, f)
        if src_bytes is not None:
            with open(os.path.join(dirs["src"], e["file"]), "wb") as f:
                f.write(src_bytes)
        if cache_bytes is not None:
            with open(os.path.join(dirs["cache"], e["file"]), "wb") as f:
                f.write(cache_bytes)
        return e, ["--lock", dirs["lock"], "--cache", dirs["cache"], "--from", dirs["src"]]

    def cached(dirs, e):
        p = os.path.join(dirs["cache"], e["file"])
        return open(p, "rb").read() if os.path.isfile(p) else None

    with _sandbox() as dirs:
        e, argv = setup(dirs, src_bytes=data)
        rc, out = _run_fetch(argv)
        check("fetch-ok", rc == 0 and cached(dirs, e) == data, "جلبٌ سليمٌ لم يكتب الملفَّ كما هو: %d %s" % (rc, out[-200:]))
    flipped = bytes([data[0] ^ 1]) + data[1:]
    with _sandbox() as dirs:
        e, argv = setup(dirs, src_bytes=flipped)
        rc, out = _run_fetch(argv)
        check("fetch-flipped", rc == 1 and not os.listdir(dirs["cache"]),
              "بايتٌ مقلوبٌ في المصدر: خروج %d، والمخبأ %s" % (rc, os.listdir(dirs["cache"])))
    with _sandbox() as dirs:
        e, argv = setup(dirs, src_bytes=data + b"\x00")
        rc, out = _run_fetch(argv)
        check("fetch-oversize", rc == 1 and not os.listdir(dirs["cache"]), "ملفٌّ ببايتٍ زائد قُبل: خروج %d" % rc)
    with _sandbox() as dirs:
        e, argv = setup(dirs, cache_bytes=data)   # المصدرُ فارغ: المخبأُ المطابق لا يُجلَب ثانية
        rc, out = _run_fetch(argv)
        check("fetch-cached", rc == 0 and cached(dirs, e) == data, "مخبأٌ مطابقٌ أُعيد جلبُه: خروج %d %s" % (rc, out[-200:]))
    with _sandbox() as dirs:
        e, argv = setup(dirs, src_bytes=data, cache_bytes=flipped)
        rc, out = _run_fetch(argv)
        check("fetch-cache-corrupt", rc == 0 and cached(dirs, e) == data, "مخبأٌ معطوبٌ لم يُستبدَل: خروج %d" % rc)
    with _sandbox() as dirs:
        e, argv = setup(dirs)
        rc, out = _run_fetch(argv)
        check("fetch-src-missing", rc == 1 and "غيرُ موجود" in out, "ملفٌّ غائبٌ عن --from: خروج %d %r" % (rc, out[-200:]))

    # ‏--add: يكتب المدخلَ من الملفّ نفسِه، ويرفض ما لا يصلح دون أن يمسّ القفل.
    def add_case(tag, blob, name, ok, start=None, want_dur=11.13, cap=None):
        with _sandbox() as dirs:
            with open(dirs["lock"], "w", encoding="utf-8") as f:
                json.dump(start or {"tag": "docs-media", "videos": {}}, f)
            src = os.path.join(dirs["src"], "in.mp4")
            with open(src, "wb") as f:
                f.write(blob)
            before = open(dirs["lock"], encoding="utf-8").read()
            real_max = text.VIDEO_MAX
            if cap:
                text.VIDEO_MAX = cap
            try:
                rc, out = _run_fetch(["--lock", dirs["lock"], "--cache", dirs["cache"], "--add", src, "--name", name])
            finally:
                text.VIDEO_MAX = real_max
            lock = json.load(open(dirs["lock"], encoding="utf-8"))
            if ok:
                e = lock["videos"].get(name, {})
                want = _entry_for(blob, name)
                want["duration"] = want_dur
                # وما كان في القفل قبلُ باقٍ كما هو، ووسمُ الإصدار لا يعود إلى قيمته الافتراضيّة.
                kept = all(lock["videos"].get(k) == v for k, v in (start or {}).get("videos", {}).items())
                same_tag = lock.get("tag") == (start or {}).get("tag", "docs-media")
                check(tag, rc == 0 and e == want and cached(dirs, e) == blob and kept and same_tag
                      and not os.path.exists(dirs["lock"] + ".part"),
                      "‏--add لم يكتب المدخلَ المتوقَّع أو لم ينسخ الملفّ أو مسّ ما سواه: %d %r %s" % (rc, lock, out[-200:]))
            else:
                check(tag, rc == 1 and open(dirs["lock"], encoding="utf-8").read() == before and not os.listdir(dirs["cache"])
                      and not os.path.exists(dirs["lock"] + ".part"),
                      "‏--add قبل ما لا يصلح أو مسّ القفل: خروج %d %s" % (rc, out[-200:]))

    add_case("add-ok", data, "v", True)
    add_case("add-hevc", mp4(codec="hvc1"), "v", False)
    add_case("add-not-faststart", mp4(moov_first=False), "v", False)
    add_case("add-bad-name", data, "../v", False)
    add_case("add-garbage", b"junk", "v", False)
    # سقوفُ القفل لا يقيسها mp4info: يرفضها تحقّقُ القفل قبل أن يحلّ محلَّ القائم.
    add_case("add-side-over", mp4(w=8000), "v", False)
    add_case("add-too-long", mp4(dur=4_000_000), "v", False)
    add_case("add-too-big", data, "v", False, cap=len(data) - 1)
    # مدّةٌ بكسرٍ طويلٍ تُكتب بثلاث خاناتٍ عشريّة (‏33391/3000 = 11.1303…).
    add_case("add-duration-rounded", mp4(dur=33391, scale=3000), "v", True)
    other = mp4(w=10, h=20, dur=5000)
    add_case("add-keeps-others", data, "v", True,
             start={"tag": "docs-media-2", "videos": {"a": dict(_entry_for(other, "a"), duration=5.0)}})

    # الجلبُ من الشبكة بلا شبكة: ‏`urlopen` يُستبدَل بما يسجّل الروابط، و`sleep` بما لا ينتظر.
    def net_case(tag, respond, want_rc, want_calls):
        calls = []

        class _Resp:
            def __init__(self, body):
                self.body = body

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

            def read(self, n=-1):
                return self.body[:n] if n >= 0 else self.body

        def fake(req, timeout=None):
            calls.append(req.full_url)
            return respond(req.full_url, _Resp)

        real = fetch.urllib.request.urlopen, fetch.time.sleep
        fetch.urllib.request.urlopen, fetch.time.sleep = fake, lambda s: None
        try:
            with _sandbox() as dirs:
                e, argv = setup(dirs)
                rc, out = _run_fetch(argv[:4])   # بلا --from
                url_ok = all(u.endswith("/releases/download/docs-media/" + e["file"]) for u in calls)
                check(tag, rc == want_rc and len(calls) == want_calls and url_ok
                      and (want_rc != 0 or cached(dirs, e) == data),
                      "جلبٌ من الشبكة: خروج %d بعد %d نداءً %r %s" % (rc, len(calls), calls, out[-200:]))
        finally:
            fetch.urllib.request.urlopen, fetch.time.sleep = real

    def http_error(code):
        def respond(url, _Resp):
            raise fetch.urllib.error.HTTPError(url, code, "x", None, None)
        return respond

    net_case("net-ok", lambda url, R: R(data), 0, 1)
    net_case("net-404-once", http_error(404), 1, 1)
    net_case("net-502-retried", http_error(502), 1, fetch.TRIES)


# ── نسخُ البناء (‏`_copy_videos`): دفاعٌ ثانٍ قبل الحارس ──
def copy_cases(fails):
    data = mp4()
    real = text.VIDEO_LOCK, site_build.VIDEO_CACHE
    for tag, cache_bytes, ok in (("copy-ok", data, True), ("copy-missing", None, False),
                                 ("copy-flipped", bytes([data[0] ^ 1]) + data[1:], False)):
        with tempfile.TemporaryDirectory() as d:
            e = _entry_for(data)
            text.VIDEO_LOCK = os.path.join(d, "media.lock.json")
            site_build.VIDEO_CACHE = os.path.join(d, "cache")
            os.makedirs(site_build.VIDEO_CACHE)
            with open(text.VIDEO_LOCK, "w", encoding="utf-8") as f:
                json.dump({"tag": "docs-media", "videos": {"v": e}}, f)
            if cache_bytes is not None:
                with open(os.path.join(site_build.VIDEO_CACHE, e["file"]), "wb") as f:
                    f.write(cache_bytes)
            out = os.path.join(d, "out")
            try:
                site_build._copy_videos(out)
                # نسخٌ لِما لا يطابق القفلَ نسخٌ كذلك: يُحسب «نسخ» ولو اختلفت البايتات، فيُرى في حالة التوقّف.
                got = ok is False or open(os.path.join(out, e["file"]), "rb").read() == data
            except SystemExit:
                got = False
            finally:
                text.VIDEO_LOCK, site_build.VIDEO_CACHE = real
            if got is not ok:
                fails.append("[MEDIA-01/%s] ‏_copy_videos: %s، والمتوقَّع %s" % (tag, "نسخ" if got else "توقّف",
                                                                              "النسخ" if ok else "التوقّف"))


def main():
    print("╔══ [MEDIA-01] أدواتُ فيديو التوثيق ══╗")
    fails = []
    mp4_cases(fails)
    fetch_cases(fails)
    copy_cases(fails)
    total = len(MP4_CASES) + len(CHECKS) + COPY_CASES
    if fails:
        print("❌ %d حالةً خاطئة من %d:" % (len(fails), total))
        for f in fails:
            print("   · %s" % f)
        return 1
    print("╚══ ✅ %d حالةً كما يُتوقَّع ══╝" % total)
    return 0


if __name__ == "__main__":
    sys.exit(main())
