#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""أداةُ توليد فيديو التوثيق بلا صوتٍ ولا متصفّحٍ ولا ffmpeg [MEDIA-02].

    python tests/docs/test_video_gen.py

‏`build/make_docs_video.py` يلمس أدواتٍ لا تكون في CI (‏Piper ونموذجُه، ومتصفّحٌ خفيّ، وffmpeg)، فيُقاس هنا
ما يقرّره هو لا ما تفعله هي:
  · سيناريو يُرفض قبل أن يُولَّد صوت، وكلُّ جملةٍ يقبلها تعود من الترجمة المكتوبة كما هي.
  · خطّةُ المسجِّل، وقائمةُ الإطارات، والترجمةُ، وخيوطُ الصوت، وأعلامُ الترميز.
  · ‏`make()` بأدواتٍ مزيّفة: الصوتُ والترجمةُ يأخذان أوقاتَ الخطوات نفسَها من التسجيل، والأبعادُ من السيناريو،
    ورفضُ `--add` لا يكتب في المستودع شيئًا.
  · ‏`record_page.mjs` يُصاغ (‏`node --check`)، ومفاتيحُه وأفعالُه هي ما يقبله السيناريو.
ومعها المستودعُ نفسُه: كلُّ سيناريو في `site/videos/` يُقرأ، وجملُه جملُ ترجمته المنشورة بترتيبها،
وأوقاتُها متزايدةٌ لا تتجاوز مدّةَ الفيديو في القفل — سيناريو عُدِّل ولم يُولَّد فيديوه يُرى هنا لا في الصفحة.
"""
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True   # لا `__pycache__` في site/sitegen ولا build/ — [GEN-01]
ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
sys.path.insert(0, os.path.join(ROOT, "site"))
import sitegen.text as text  # noqa: E402

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except Exception:  # noqa: BLE001
        pass

_spec = importlib.util.spec_from_file_location("make_docs_video", os.path.join(ROOT, "build", "make_docs_video.py"))
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)

GOOD = {"page": "docs/", "viewport": [640, 400], "scale": 1.5, "theme": "dark", "poster": 2,
        "steps": [{"say": "أ", "do": [{"key": "/"}]}, {"say": "ب", "do": [{"type": "ab", "every": 0.2}]},
                  {"say": "ج"}]}


def _with(**kw):
    s = json.loads(json.dumps(GOOD))
    for k, v in kw.items():
        if v is None:
            s.pop(k, None)
        else:
            s[k] = v
    return s


def _step(*do, say="أ", **extra):
    return _with(steps=[dict({"say": say, "do": list(do)}, **extra)])


def _say(s):
    return _with(steps=[{"say": s}])


# ‏(السيناريو، يُقبَل؟، الوسم)
SCENARIO_CASES = [
    (GOOD, True, "scn-ok"),
    (_with(theme="light"), True, "scn-light"),
    (_with(_comment="ملاحظة"), True, "scn-comment"),
    (_with(extra=1), False, "scn-unknown-key"),
    ([GOOD], False, "scn-not-object"),
    (_with(page=None), False, "scn-no-page"),
    (_with(page="/docs/"), False, "scn-page-absolute"),
    (_with(page="docs"), False, "scn-page-no-slash"),
    (_with(page="docs/../x/"), False, "scn-page-dotdot"),
    (_with(page="https://x.y/"), False, "scn-page-url"),
    (_with(start=".home-search input"), True, "scn-start"),
    (_with(start=" "), False, "scn-start-blank"),
    (_with(start=1), False, "scn-start-not-str"),
    (_with(viewport=[640]), False, "scn-viewport-one"),
    (_with(viewport=[640.0, 400]), False, "scn-viewport-float"),
    (_with(viewport=[240, 240], scale=2), True, "scn-viewport-at-floor"),
    (_with(viewport=[239, 400], scale=2), False, "scn-viewport-under-floor"),
    (_with(viewport=[1920, 1080], scale=1), True, "scn-viewport-at-cap"),
    (_with(viewport=[1921, 1080], scale=1), False, "scn-viewport-over-cap"),
    (_with(scale=0.5), False, "scn-scale-small"),
    (_with(scale=3), True, "scn-scale-at-cap"),
    (_with(scale=3.5), False, "scn-scale-over-cap"),
    (_with(scale=True), False, "scn-scale-bool"),
    # ‏H.264 بـyuv420p يحتاج أبعادًا زوجيّة: ‎641×1.5‎ كسرٌ، و‎642×1.5‎ = ‎963‎ فرديّ.
    (_with(viewport=[641, 400]), False, "scn-dims-fraction"),
    (_with(viewport=[642, 400]), False, "scn-dims-odd"),
    (_with(theme="blue"), False, "scn-theme"),
    (_with(poster=0), True, "scn-poster-zero"),
    (_with(poster=-1), False, "scn-poster-negative"),
    (_with(poster="2"), False, "scn-poster-str"),
    (_with(steps=[]), False, "scn-no-steps"),
    (_with(steps=[{"do": []}]), False, "scn-step-no-say"),
    (_with(steps=[{"say": "أ", "wait": 1}]), False, "scn-step-unknown-key"),
    (_with(steps=[{"say": "أ", "do": {"key": "/"}}]), False, "scn-do-not-list"),
    # الجملةُ تعود من الترجمة كما كُتبت: لا ما يغيّره WebVTT ولا ما يضمّه المولِّد [MEDIA-02].
    (_say("اضغط «/» ثمّ اكتب: الطرفيّة؟ نعم! (‏مثلًا)، وانتهى."), True, "say-punctuation"),
    (_say("  "), False, "say-blank"),
    (_say("أ\nب"), False, "say-newline"),
    (_say("أ\rب"), False, "say-cr"),
    (_say("أ\tب"), False, "say-tab"),
    (_say("أ  ب"), False, "say-two-spaces"),
    (_say(" أ"), False, "say-leading-space"),
    (_say("أ "), False, "say-trailing-space"),
    (_say("أ\u00a0ب"), False, "say-nbsp"),
    (_say("اضغط <Enter>"), False, "say-lt"),
    (_say("أ > ب"), False, "say-gt"),
    (_say("أ & ب"), False, "say-amp"),
    # ‏`-->` في الجملة يقطع الترجمةَ المكتوبة منها: سطرُ توقيتٍ زائف (وفيه `>` كذلك).
    (_say("أ --> ب"), False, "say-arrow"),
    (_step(say="اضغط مفتاحَ الإدخال", speak="اضغط مفتاح الإدخال"), True, "speak-ok"),
    (_step(speak=""), False, "speak-empty"),
    (_step(speak="أ\nب"), False, "speak-newline"),
    (_step(speak=1), False, "speak-not-str"),
    (_step({"key": "/"}, {"key": "Enter"}), True, "scn-keys"),
    (_step({"key": "F5"}), False, "scn-key-unknown"),
    (_step({"key": "/", "type": "x"}), False, "scn-two-actions"),
    (_step({"jump": 1}), False, "scn-action-unknown"),
    (_step("x"), False, "scn-action-not-object"),
    (_step({"focus": ""}), False, "scn-focus-empty"),
    (_step({"click": "a.x"}), True, "scn-click"),
    (_step({"wait": 0}), False, "scn-wait-zero"),
    (_step({"wait": 30}), True, "scn-wait-at-cap"),
    (_step({"wait": 31}), False, "scn-wait-over-cap"),
    (_step({"wait": "1"}), False, "scn-wait-str"),
    (_step({"type": "x", "every": 0}), False, "scn-every-zero"),
    (_step({"type": "x", "every": 2}), True, "scn-every-at-cap"),
    (_step({"type": "x", "every": 2.5}), False, "scn-every-over-cap"),
    (_step({"key": "/", "every": 1}), False, "scn-every-not-type"),
]


def _load(obj, d):
    p = os.path.join(d, "s.json")
    with open(p, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False)
    return gen.load_scenario(p)


def scenario_cases(fails, d):
    for obj, ok, tag in SCENARIO_CASES:
        try:
            s = _load(obj, d)
            got = True
        except SystemExit:
            got = False
        except Exception as e:  # noqa: BLE001   انهيارٌ بدلَ رسالةٍ عطب
            got = "انهار: %r" % e
        if got is not ok:
            fails.append("[MEDIA-02/%s] load_scenario: %s، والمتوقَّع %s" % (
                tag, got if isinstance(got, str) else ("قُبل" if got else "رُفض"), "القبول" if ok else "الرفض"))
            continue
        if got is True:
            # كلُّ سيناريو مقبول: جملُه تعود من ترجمة الأداة كما هي، وإلّا لا يتّفق فحصُ المستودع معها أبدًا.
            says = [st["say"] for st in s["steps"]]
            cues, _ = text.read_vtt(gen.vtt(says, list(range(len(says))), len(says)).encode("utf-8"))
            if cues != says:
                fails.append("[MEDIA-02/%s-roundtrip] الجملُ لا تعود من الترجمة: %r ⇐ %r" % (tag, says, cues))
    with open(os.path.join(d, "s.json"), "w", encoding="utf-8") as f:
        f.write("{")
    try:
        gen.load_scenario(os.path.join(d, "s.json"))
        fails.append("[MEDIA-02/scn-bad-json] JSON معطوبٌ قُبل")
    except SystemExit:
        pass


def plan_cases(fails, d):
    s = _load(GOOD, d)   # من load_scenario كما يُعطاه `plan` في الأداة: خطوةٌ بلا `do` تصير بأفعالٍ فارغة
    got = gen.plan(s, [1.0, 2.25, 0.5])
    want = {"viewport": [640, 400], "scale": 1.5, "theme": "dark", "start": None, "lead": gen.LEAD, "tail": gen.TAIL,
            "steps": [{"do": [{"key": "/"}], "hold": round(1.0 + gen.GAP, 3)},
                      {"do": [{"type": "ab", "every": 0.2}], "hold": round(2.25 + gen.GAP, 3)},
                      {"do": [], "hold": round(0.5 + gen.GAP, 3)}]}
    if got != want:
        fails.append("[MEDIA-02/plan] الخطّة:\n      %r\n      والمتوقَّع %r" % (got, want))
    if gen.plan(_load(_with(start="#q"), d), [1, 1, 1])["start"] != "#q":
        fails.append("[MEDIA-02/plan-start] ‏start لا يصل المسجِّل")
    budget = gen.record_budget(want)
    floor = want["lead"] + want["tail"] + sum(st["hold"] for st in want["steps"])
    if not floor < budget <= floor + 120:
        fails.append("[MEDIA-02/plan-budget] مهلةُ التسجيل ‎%d‎ لا تسع الخطّة (‎%.1f‎)" % (budget, floor))
    # أفعالٌ أطولُ من جملها: المهلةُ منها لا من hold (‏٣ × ‏wait 30، وكتابةُ ‎40‎ حرفًا بالمدّة الافتراضيّة).
    long = dict(want, steps=[{"do": [{"wait": 30}], "hold": 1.0}] * 3 + [{"do": [{"type": "ب" * 40}], "hold": 1.0}])
    floor = long["lead"] + long["tail"] + 90 + 40 * 0.25
    if not floor < gen.record_budget(long) <= floor + 120:
        fails.append("[MEDIA-02/plan-budget-acts] مهلةُ التسجيل ‎%d‎ لا تسع أفعالًا أطولَ من جملها (‎%.1f‎)"
                     % (gen.record_budget(long), floor))


def concat_cases(fails):
    tl = {"frames": [{"file": "f0.jpg", "t": 0.2}, {"file": "f1.jpg", "t": 1.0}, {"file": "f2.jpg", "t": 1.5}],
          "marks": [0.6], "end": 3.0}
    got = gen.concat_list(tl, "D:\\x")
    want = ("file 'D:/x/f0.jpg'\nduration 1.000\nfile 'D:/x/f1.jpg'\nduration 0.500\n"
            "file 'D:/x/f2.jpg'\nduration 1.500\nfile 'D:/x/f2.jpg'\n")
    if got != want:
        fails.append("[MEDIA-02/concat] قائمةُ الإطارات:\n%s\nوالمتوقَّع:\n%s" % (got, want))
    # مجموعُ المدد = طولُ التسجيل: الأوّلُ من الصفر، والأخيرُ إلى النهاية.
    total = sum(float(x.split()[1]) for x in got.splitlines() if x.startswith("duration"))
    if abs(total - tl["end"]) > 1e-6:
        fails.append("[MEDIA-02/concat-total] مجموعُ المدد ‎%.3f‎ لا يساوي ‎%.3f‎" % (total, tl["end"]))
    # ‏`'` في المسار (‏TEMP لمستخدمٍ اسمه O'Neil): تُغلق الاقتباسَ وتُهرَّب وتفتحه، وإلّا انكسرت القائمة.
    got = gen.concat_list({"frames": [{"file": "f0.jpg", "t": 0}], "marks": [], "end": 1.0}, "C:\\O'Neil")
    if not got.startswith("file 'C:/O'\\''Neil/f0.jpg'\n"):
        fails.append("[MEDIA-02/concat-quote] ‏`'` في المسار بلا تهريب: %r" % got)


def vtt_cases(fails):
    got = gen.vtt(["أ", " ب "], [0.6, 61.25], 3725.5, note="الصوت: س")
    want = ("WEBVTT\n\nNOTE الصوت: س\n\n00:00:00.600 --> 00:01:01.250\nأ\n\n"
            "00:01:01.250 --> 01:02:05.500\nب\n")
    if got != want:
        fails.append("[MEDIA-02/vtt] الترجمة:\n%r\nوالمتوقَّع:\n%r" % (got, want))
    cues, notes = text.read_vtt(gen.vtt(["أ", "ب"], [0, 1], 2).encode("utf-8"))
    if cues != ["أ", "ب"] or notes != [gen.VOICE_NOTE]:
        fails.append("[MEDIA-02/vtt-roundtrip] المولِّدُ يقرأ ترجمةَ الأداة: %r %r" % (cues, notes))
    for need in ("الصوت:", "[ClArTTS](https://", "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)"):
        if need not in gen.VOICE_NOTE:
            fails.append("[MEDIA-02/vtt-credit] نسبةُ الصوت بلا «%s» (رخصةُ CC BY: المصدرُ ورابطُ الرخصة)" % need)


ENCODE_NEEDS = ("-movflags +faststart", "-c:v libx264", "format=yuv420p", "scale=960:600", "fps=%d" % gen.FPS,
                "-t 9.500", "-c:a aac", "-i a.wav -i b.wav", "-map [v]", "-map [aout]")


def ffmpeg_cases(fails):
    af = gen.audio_filter([0.6, 2.0005])
    want = ("[1:a]adelay=600|600[a0];[2:a]adelay=2001|2001[a1];"
            "[a0][a1]amix=inputs=2:normalize=0:dropout_transition=0,apad[aout]")
    if af != want:
        fails.append("[MEDIA-02/audio-filter] %r، والمتوقَّع %r" % (af, want))
    args = gen.encode_args("ff", "l.txt", ["a.wav", "b.wav"], [0.6, 2.0], 9.5, 960, 600, "o.mp4")
    flat = " ".join(args)
    for need in ENCODE_NEEDS:
        if need not in flat:
            fails.append("[MEDIA-02/encode] أعلامُ الترميز بلا «%s»: %s" % (need, flat))
    if args[-1] != "o.mp4" or args[0] != "ff":
        fails.append("[MEDIA-02/encode-ends] الأمرُ يبدأ بـffmpeg وينتهي بالملفّ: %r" % args)


# ── make() بأدواتٍ مزيّفة ──
class _R:
    def __init__(self, out=b""):
        self.stdout = out


class _Srv:
    server_address = ("127.0.0.1", 1)

    def shutdown(self):
        pass


def _fake_make(d, scenario, marks, end, add_ok=True, keep=True):
    """يشغّل make() على سيناريو بأدواتٍ مزيّفة؛ يعيد (الأوامر، الجمل المنطوقة، ما في VIDEO_DIR، الخطأ).
    ‏keep=False: بلا `--keep`، ومجلّدُ العمل المؤقّت هو `work` نفسُه ليُرى أحُذف."""
    names = ("SCENARIOS", "VIDEO_DIR", "synth", "_run", "_serve", "_browser_path", "_start_browser", "_stop_browser")
    saved = {n: getattr(gen, n) for n in names}
    calls, spoken = [], []
    scn, vid, work = (os.path.join(d, x) for x in ("videos", "video", "work"))
    for p in (scn, vid, work):
        shutil.rmtree(p, ignore_errors=True)
        os.makedirs(p)
    with open(os.path.join(scn, "t.json"), "w", encoding="utf-8") as f:
        json.dump(scenario, f, ensure_ascii=False)

    def synth(piper, voice, t, out):
        spoken.append(t)
        return 1.0 + len(spoken)

    def run(args, what, timeout=600, **kw):
        calls.append((what, args, timeout))
        if what == "التسجيل":
            fr = args[-1]
            os.makedirs(fr, exist_ok=True)
            with open(os.path.join(fr, "timeline.json"), "w", encoding="utf-8") as f:
                json.dump({"frames": [{"file": "f0.jpg", "t": 0.1}], "marks": marks, "end": end}, f)
        elif what == "الغلاف":
            with open(args[-1], "wb") as f:
                f.write(b"png")
        elif what == "التسجيلُ في القفل" and not add_ok:
            raise SystemExit("❌ مرفوض")
        return _R(b"ok")

    gen.SCENARIOS, gen.VIDEO_DIR = scn, vid
    gen.synth, gen._run, gen._serve = synth, run, lambda directory: _Srv()
    gen._browser_path = lambda given: "browser"
    gen._start_browser = lambda path, w: (object(), 9)
    gen._stop_browser = lambda proc: None
    mkdtemp = gen.tempfile.mkdtemp
    gen.tempfile.mkdtemp = lambda **kw: work
    err = None
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            gen.make("t", ["piper"], "v.onnx", "ff", None, keep=work if keep else None)
    except SystemExit as e:
        err = str(e)
    finally:
        gen.tempfile.mkdtemp = mkdtemp
        for n, v in saved.items():
            setattr(gen, n, v)
    return calls, spoken, sorted(os.listdir(vid)), err


def make_cases(fails, d):
    scn = _with(viewport=[480, 300], scale=2, poster=3,
                steps=[{"say": "أ"}, {"say": "ب", "speak": "بيه"}, {"say": "ج"}])
    marks, end = [0.6, 2.25, 4.5], 7.0
    calls, spoken, files, err = _fake_make(d, scn, marks, end)
    if err:
        fails.append("[MEDIA-02/make-ok] ‏make() رفض سيناريو سليمًا: %s" % err)
        return
    by = {what: (args, t) for what, args, t in calls}
    enc = " ".join(by.get("الترميز", ([], 0))[0])
    # الصوتُ في موضع خطوته من التسجيل نفسِه، والأبعادُ من viewport × scale، والطولُ نهايةُ التسجيل.
    for need in ("adelay=600|600", "adelay=2250|2250", "adelay=4500|4500", "scale=960:600", "-t 7.000"):
        if need not in enc:
            fails.append("[MEDIA-02/make-sync] أمرُ الترميز بلا «%s»: %s" % (need, enc))
    with open(os.path.join(d, "video", "t.vtt"), encoding="utf-8") as f:
        got_vtt = f.read()
    if got_vtt != gen.vtt(["أ", "ب", "ج"], marks, end):
        fails.append("[MEDIA-02/make-vtt] الترجمةُ المكتوبة ليست بأوقات التسجيل:\n%s" % got_vtt)
    if spoken != ["أ", "بيه", "ج"]:
        fails.append("[MEDIA-02/make-speak] ما يُنطَق: %r، والمتوقَّع ‏speak إن كان وإلّا say" % spoken)
    plan_path = by.get("التسجيل", ([""], 0))[0][-2] if "التسجيل" in by else None
    if plan_path:
        with open(plan_path, encoding="utf-8") as f:
            pl = json.load(f)
        if by["التسجيل"][1] != gen.record_budget(pl):
            fails.append("[MEDIA-02/make-timeout] التسجيلُ بلا مهلةٍ من خطّته")
        if [st["hold"] for st in pl["steps"]] != [round(2.0 + gen.GAP, 3), round(3.0 + gen.GAP, 3),
                                                   round(4.0 + gen.GAP, 3)]:
            fails.append("[MEDIA-02/make-hold] مددُ الخطوات ليست أطوالَ جملها: %r" % pl["steps"])
    if files != ["t.png", "t.vtt"]:
        fails.append("[MEDIA-02/make-files] ما كُتب في site/assets/video: %r" % files)
    order = [w for w, _, _ in calls]
    if order.index("التسجيلُ في القفل") < order.index("الغلاف"):
        fails.append("[MEDIA-02/make-order] ‏--add قبل الغلاف: %r" % order)
    shot = by.get("الغلاف", ([], 0))[0]
    if "-ss" not in shot or shot[shot.index("-ss") + 1] != "3.000":
        fails.append("[MEDIA-02/make-poster-time] الغلافُ ليس من ثانية poster (‎3‎): %r" % shot)
    # ‏--keep يُبقي مجلّدَ العمل للمراجعة، وبلاه يُحذف: إطاراتٌ وصوتٌ ونسخةُ موقعٍ في TEMP بعد كلّ تشغيل.
    if not os.path.isfile(os.path.join(d, "work", "plan.json")):
        fails.append("[MEDIA-02/make-keep] ‏--keep لم يُبقِ مجلّدَ العمل")
    _, _, _, err = _fake_make(d, scn, marks, end, keep=False)
    if err or os.path.exists(os.path.join(d, "work")):
        fails.append("[MEDIA-02/make-cleanup] بلا --keep بقي مجلّدُ العمل المؤقّت (%s)" % err)

    # ‏--add يرفض: لا غلافَ ولا ترجمةَ في المستودع.
    _, _, files, err = _fake_make(d, scn, marks, end, add_ok=False)
    if not err or files:
        fails.append("[MEDIA-02/make-add-rejected] رفضُ --add ترك في site/assets/video: %r (%s)" % (files, err))
    # الغلافُ بعد آخر إطار: يُرفض قبل الترميز.
    calls, _, files, err = _fake_make(d, _with(**dict(scn, poster=6.99)), marks, end)
    if not err or any(w == "الترميز" for w, _, _ in calls) or files:
        fails.append("[MEDIA-02/make-poster-late] ‏poster على نهاية الفيديو لم يُرفض قبل الترميز: %s" % err)
    _, _, _, err = _fake_make(d, _with(**dict(scn, poster=6.9)), marks, end)
    if err:
        fails.append("[MEDIA-02/make-poster-inside] ‏poster قبل النهاية بأكثر من إطارٍ رُفض: %s" % err)


def browser_cases(fails, d):
    """متصفّحٌ سُمّي يُستعمل أو يُرفض بصوت: لا يُستبدل بغيره خلسة."""
    real = os.path.join(d, "browser.exe")
    with open(real, "w") as f:
        f.write("")
    saved = os.environ.pop("MIHRAB_BROWSER", None)
    try:
        if gen._browser_path(real) != real:
            fails.append("[MEDIA-02/browser-given] ‏--browser بمسارٍ موجود لم يُستعمل")
        for tag, given, env in (("browser-given-missing", os.path.join(d, "no.exe"), None),
                                ("browser-env-missing", None, os.path.join(d, "no.exe"))):
            if env:
                os.environ["MIHRAB_BROWSER"] = env
            try:
                got = gen._browser_path(given)
                fails.append("[MEDIA-02/%s] متصفّحٌ مسمًّى غيرُ موجودٍ استُبدل بـ%r بدلَ الرفض" % (tag, got))
            except SystemExit:
                pass
            os.environ.pop("MIHRAB_BROWSER", None)
        os.environ["MIHRAB_BROWSER"] = real
        if gen._browser_path(None) != real:
            fails.append("[MEDIA-02/browser-env] ‏MIHRAB_BROWSER لم يُستعمل")
    finally:
        os.environ.pop("MIHRAB_BROWSER", None)
        if saved is not None:
            os.environ["MIHRAB_BROWSER"] = saved


def recorder_cases(fails):
    """المسجِّلُ يُصاغ، ومفاتيحُه وأفعالُه هي ما يقبله السيناريو: مفتاحٌ يقبله هذا ولا يعرفه ذاك يُسقط التسجيل."""
    node = shutil.which("node")
    if not node:
        fails.append("[MEDIA-02/rec-node] لا node لفحص صياغة build/lib/record_page.mjs")
        return
    r = subprocess.run([node, "--check", gen.RECORDER], capture_output=True)
    if r.returncode:
        fails.append("[MEDIA-02/rec-syntax] ‏node --check: %s" % r.stderr.decode("utf-8", "replace")[-300:])
    with open(gen.RECORDER, encoding="utf-8") as f:
        src = f.read()
    m = re.search(r"const KEYS = \{(.*?)\};", src, re.S)
    keys = set(re.findall(r'(?:^|[{,])\s*"?([A-Za-z]+|/)"?:\s*\[', m.group(1), re.M)) if m else set()
    if keys != set(gen._KEYS):
        fails.append("[MEDIA-02/rec-keys] ‏KEYS في المسجِّل %r، والسيناريو يقبل %r" % (sorted(keys), sorted(gen._KEYS)))
    acts = set(re.findall(r'"(\w+)" in a', src))
    if acts != set(gen._ACTIONS):
        fails.append("[MEDIA-02/rec-actions] أفعالُ المسجِّل %r، والسيناريو يقبل %r" % (sorted(acts), sorted(gen._ACTIONS)))
    # حقولُ الخطّة: اسمٌ تغيّر في جانبٍ واحد يصير undefined في المسجِّل، و`sleep(NaN)` صفرٌ بلا رسالة.
    pl = gen.plan(gen.load_scenario(os.path.join(gen.SCENARIOS, "docs-search.json")), [1.0] * 4)
    for obj, have in (("plan", set(pl)), ("step", set(pl["steps"][0]))):
        used = set(re.findall(r"\b%s\.(?!json\b)(\w+)" % obj, src))   # لا «plan.json» في التعليقات
        if used != have:
            fails.append("[MEDIA-02/rec-plan-fields] المسجِّلُ يقرأ %s.%r، والأداةُ تكتب %r" % (obj, sorted(used), sorted(have)))


_TIME = re.compile(r"^(\d\d):(\d\d):(\d\d)\.(\d{3}) --> (\d\d):(\d\d):(\d\d)\.(\d{3})$", re.M)


def _secs(g):
    return int(g[0]) * 3600 + int(g[1]) * 60 + int(g[2]) + int(g[3]) / 1000


def repo_cases(fails):
    """كلُّ سيناريو في المستودع يُقرأ، وله مدخلٌ في القفل، وجملُه جملُ ترجمته بترتيبها،
    وأوقاتُها متزايدةٌ داخل مدّة الفيديو."""
    videos = text.video_lock()
    names = sorted(n[:-5] for n in os.listdir(gen.SCENARIOS) if n.endswith(".json"))
    if not names:
        fails.append("[MEDIA-02/repo-none] لا سيناريو في site/videos/")
    for n in names:
        try:
            s = gen.load_scenario(os.path.join(gen.SCENARIOS, n + ".json"))
        except SystemExit as e:
            fails.append("[MEDIA-02/repo-load] %s" % e)
            continue
        if n not in videos:
            fails.append("[MEDIA-02/repo-lock] site/videos/%s.json بلا مدخلٍ في القفل: ولِّده بـmake_docs_video.py" % n)
            continue
        with open(os.path.join(text.VIDEO_DIR, n + ".vtt"), "rb") as f:
            data = f.read()
        cues, _ = text.read_vtt(data)
        says = [st["say"] for st in s["steps"]]
        if cues != says:
            fails.append("[MEDIA-02/repo-sync] جملُ site/videos/%s.json غيرُ جمل ترجمته المنشورة — عُدِّل السيناريو "
                         "ولم يُولَّد الفيديو من جديد:\n      %r\n      %r" % (n, says, cues))
        spans = [(_secs(m.groups()[:4]), _secs(m.groups()[4:])) for m in _TIME.finditer(data.decode("utf-8"))]
        ok = spans and all(a < b for a, b in spans) and all(spans[i][1] <= spans[i + 1][0] for i in range(len(spans) - 1))
        if not ok or spans[-1][1] > videos[n]["duration"] + 0.05:
            fails.append("[MEDIA-02/repo-times] أوقاتُ ترجمة %s متداخلةٌ أو بعد نهاية الفيديو (‎%g‎): %r"
                         % (n, videos[n]["duration"], spans))
        # النافذةُ والغلافُ كالجمل: سيناريو عُدِّل ولم يُولَّد فيديوه يُرى هنا.
        dims = [round(s["viewport"][0] * s["scale"]), round(s["viewport"][1] * s["scale"])]
        if [videos[n].get("width"), videos[n].get("height")] != dims:
            fails.append("[MEDIA-02/repo-dims] أبعادُ %s في القفل ‎%sx%s‎ والسيناريو يعطي ‎%dx%d‎ — ولِّده من جديد"
                         % (n, videos[n].get("width"), videos[n].get("height"), dims[0], dims[1]))
        if not s["poster"] < videos[n]["duration"]:
            fails.append("[MEDIA-02/repo-poster] ‏poster ‎%g‎ في %s بعد نهاية الفيديو (‎%g‎)"
                         % (s["poster"], n, videos[n]["duration"]))
    return len(names)


def main():
    print("╔══ [MEDIA-02] أداةُ توليد فيديو التوثيق ══╗")
    fails = []
    with tempfile.TemporaryDirectory() as d:
        scenario_cases(fails, d)
        plan_cases(fails, d)
        make_cases(fails, d)
        browser_cases(fails, d)
    concat_cases(fails)
    vtt_cases(fails)
    ffmpeg_cases(fails)
    recorder_cases(fails)
    n = repo_cases(fails)
    accepted = sum(1 for _, ok, _ in SCENARIO_CASES if ok)
    # السيناريو (ومعه عودةُ جمل كلِّ مقبولٍ منه) والـJSON المعطوب، والخطّةُ ٤، و‏make() ‏١٥، والقائمةُ ٣،
    # والترجمةُ ٢ و٣ للنسبة، والصوتُ ١ والترميزُ بأعلامه وأوّلِه وآخرِه، والمتصفّحُ ٤، والمسجِّلُ ٥،
    # والمستودعُ ٦ لكلّ سيناريو.
    total = (len(SCENARIO_CASES) + accepted + 1 + 4 + 15 + 3 + 2 + 3 + 1 + len(ENCODE_NEEDS) + 1 + 4 + 5 + 6 * n)
    if fails:
        print("❌ %d حالةً خاطئة من %d:" % (len(fails), total))
        for f in fails:
            print("   · %s" % f)
        return 1
    print("╚══ ✅ %d حالةً كما يُتوقَّع (منها %d سيناريو في المستودع) ══╝" % (total, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
