#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""أداةُ توليد فيديو التوثيق بلا صوتٍ ولا متصفّحٍ ولا ffmpeg [MEDIA-02].

    python tests/docs/test_video_gen.py

‏`build/make_docs_video.py` يلمس أدواتٍ لا تكون في CI (‏Piper ونموذجُه، ومتصفّحٌ خفيّ، وffmpeg)، فيُقاس هنا
ما يقرّره هو لا ما تفعله هي:
  · سيناريو يُرفض قبل أن يُولَّد صوت، وكلُّ جملةٍ يقبلها تعود من الترجمة المكتوبة كما هي. والفقرةُ (‏narration)
    تُقسَم قِطَعًا عند علاماتها وأواخر جملها.
  · الصوت: ‏SSML لـAzure بعلامةٍ بين كلّ قطعتين، وقطعُ صوته عندها، والنفَس، واختيارُ Azure أو Piper.
  · خطّةُ المسجِّل، وقائمةُ الإطارات، والترجمةُ، وخيوطُ الصوت، وأعلامُ الترميز.
  · ‏`make()` بأدواتٍ مزيّفة: الصوتُ والترجمةُ يأخذان أوقاتَ الخطوات نفسَها من التسجيل، والأبعادُ من السيناريو،
    ورفضُ `--add` لا يكتب في المستودع شيئًا.
  · ‏`record_page.mjs` يُصاغ (‏`node --check`)، ومفاتيحُه وأفعالُه هي ما يقبله السيناريو.
ومعها المستودعُ نفسُه: كلُّ سيناريو في `site/videos/` يُقرأ، وجملُه جملُ ترجمته المنشورة بترتيبها،
وأوقاتُها متزايدةٌ لا تتجاوز مدّةَ الفيديو في القفل — سيناريو عُدِّل ولم يُولَّد فيديوه يُرى هنا لا في الصفحة.
"""
import argparse
import contextlib
import datetime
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
import wave
import xml.etree.ElementTree as ET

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

APP = {"folder": "sub/مجلّد", "ready": "ملفّ.alif"}   # يكتبه `_load` و`_fake_make` بجوار السيناريو
ADD = "sub/ثانٍ"

GOOD = {"page": "docs/", "viewport": [1280, 800], "scale": 1, "theme": "dark", "poster": 2,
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


def _app(*do, app=APP, **kw):
    return _with(**dict({"page": None, "app": app, "steps": [{"say": "أ", "do": list(do)}]}, **kw))


def _app_files(d):
    p = os.path.join(d, *APP["folder"].split("/"))
    os.makedirs(p, exist_ok=True)
    with open(os.path.join(p, APP["ready"]), "w", encoding="utf-8") as f:
        f.write("س")
    os.makedirs(os.path.join(d, *ADD.split("/")), exist_ok=True)
    os.makedirs(os.path.join(d, "أخرى", "مجلّد"), exist_ok=True)


def _say(s):
    return _with(steps=[{"say": s}])


_AT = {"1": [{"key": "/"}], "2": [{"key": "Enter"}]}


def _narr(text="أ{1} ب.{2}", at=_AT, **kw):
    return _with(**dict({"steps": None, "narration": text, "at": json.loads(json.dumps(at)) if at is not None else None},
                        **kw))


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
    (_with(viewport=[1280]), False, "scn-viewport-one"),
    (_with(viewport=[1280.0, 800]), False, "scn-viewport-float"),
    # نافذةُ سطح مكتب: الهاتفُ المكبَّر (‏‎480×300‎ ×2) يُرفض ولو كان فيديوه ‎960×600‎.
    (_with(viewport=[480, 300], scale=2), False, "scn-viewport-phone"),
    (_with(viewport=[1280, 720]), True, "scn-viewport-at-floor"),
    (_with(viewport=[1278, 800]), False, "scn-viewport-under-floor"),
    (_with(viewport=[1280, 718]), False, "scn-viewport-under-floor-h"),
    (_with(viewport=[1920, 1200]), True, "scn-viewport-at-cap"),
    (_with(viewport=[1922, 1080]), False, "scn-viewport-over-cap"),
    (_with(viewport=[1280, 1202]), False, "scn-viewport-over-cap-h"),
    (_with(scale=0.5), False, "scn-scale-small"),
    (_with(scale=3), True, "scn-scale-at-cap"),
    # ‏‎4K‎ أقصى للفيديو: ‎1920×1200‎ بتكبير ‎2‎ ‏= ‎3840×2400‎، وبتكبير ‎3‎ فوقه.
    (_with(viewport=[1920, 1200], scale=2), True, "scn-dims-at-4k"),
    (_with(viewport=[1920, 1200], scale=3), False, "scn-dims-over-4k"),
    (_with(viewport=[1920, 800], scale=2.5), False, "scn-dims-over-4k-w"),
    (_with(scale=3.5), False, "scn-scale-over-cap"),
    (_with(scale=True), False, "scn-scale-bool"),
    # ‏H.264 بـyuv420p يحتاج أبعادًا زوجيّة: ‎1281×1.5‎ كسرٌ، و‎1282×1.5‎ = ‎1923‎ فرديّ.
    (_with(viewport=[1281, 800], scale=1.5), False, "scn-dims-fraction"),
    (_with(viewport=[1282, 800], scale=1.5), False, "scn-dims-odd"),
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
    # الفقرة: علاماتٌ بترتيبها، وأفعالٌ لكلٍّ منها لا أكثر ولا أقلّ، وكلُّ قطعةٍ سطرٌ يعود من الترجمة.
    (_narr(), True, "narr-ok"),
    (_narr("{1}أ.{2}"), True, "narr-mark-first"),
    (_narr(steps=GOOD["steps"]), False, "narr-and-steps"),
    (_with(at=_AT), False, "narr-at-without-narration"),
    (_narr(at=None), False, "narr-no-at"),
    (_narr(at=dict(_AT, **{"3": []})), False, "narr-at-extra"),
    (_narr(at={"1": []}), False, "narr-at-missing"),
    (_narr("أ{2} ب.{1}"), False, "narr-marks-order"),
    (_narr("أ{1} ب.{1}", at={"1": []}), False, "narr-mark-twice"),
    (_narr("أ{0} ب.", at={"0": []}), False, "narr-mark-zero"),
    (_narr("أ{1} ب.{3}", at={"1": [], "3": []}), False, "narr-mark-gap"),
    (_narr(" "), False, "narr-blank"),
    (_narr(1), False, "narr-not-str"),
    (_narr("أ < ب{1} ج.{2}"), False, "narr-lt"),
    (_narr("أ  ب{1} ج.{2}"), False, "narr-two-spaces"),
    (_narr("أ\nب{1} ج.{2}"), False, "narr-newline"),
    (_narr(at={"1": [{"key": "F5"}], "2": []}), False, "narr-bad-action"),
    (_narr(at={"1": {"key": "/"}, "2": []}), False, "narr-at-not-list"),
    (_narr("كت{1}اب.{2}"), False, "narr-mark-in-word"),
    (_narr("كلمةً{1}كلمة.{2}"), False, "narr-mark-in-word-tashkeel"),   # الحركةُ ليست \w
    (_narr("أ {x} ب{1} ج.{2}"), False, "narr-stray-brace"),
    (_narr("{1}{2}"), False, "narr-no-speech"),
    (_narr("أ.{1} - .{2}"), False, "narr-punct-piece"),
    (_narr("اكتب «الطرفية{1}» ثمّ انتظر.{2}"), True, "narr-quote-close"),
    # ‏speak مع الفقرة: حروفُها نفسُها كلمةً كلمة، والتشكيلُ وحدَه يختلف.
    (_narr("كتب{1} ولد.{2}", speak="كَتَبَ وَلَدٌ."), True, "narr-speak-ok"),
    (_narr("كتبَ{1} ولد.{2}", speak="كَتَبَ وَلَدٌ."), True, "narr-speak-both-marked"),
    (_narr("كتب{1} ولد.{2}", speak="كَتَبَ وَالِدٌ."), False, "narr-speak-letters"),
    (_narr("كتب{1} ولد.{2}", speak="كَتَبَ."), False, "narr-speak-short"),
    (_narr("أكل{1} ولد.{2}", speak="اكَلَ وَلَدٌ."), False, "narr-speak-hamza"),
    (_narr("كتب{1} ولد.{2}", speak="كَتَبَ، وَلَدٌ."), False, "narr-speak-punct"),
    (_narr("كتب{1} ولد.{2}", speak="كَتَبَ{1} وَلَدٌ."), False, "narr-speak-mark"),
    (_narr("كتب{1} ولد.{2}", speak=1), False, "narr-speak-not-str"),
    (_with(speak="أ ب ج"), False, "steps-speak-top"),
    # محرابٌ نفسُه (‏app) بدلَ صفحةٍ في الموقع، ومعه أفعالُه.
    (_app(), True, "app-ok"),
    (_app(app=dict(APP, settings={"editor.fontSize": 16})), True, "app-settings"),
    (_app(page="docs/"), False, "app-and-page"),
    (_app(start="#q"), False, "app-start"),
    (_app(app=None), False, "app-neither"),
    (_app(app="x"), False, "app-not-object"),
    (_app(app={"folder": APP["folder"]}), False, "app-no-ready"),
    (_app(app=dict(APP, extra=1)), False, "app-unknown-key"),
    (_app(app=dict(APP, settings=[])), False, "app-settings-not-object"),
    (_app(app=dict(APP, ready="غائب.alif")), False, "app-ready-missing"),
    (_app(app=dict(APP, folder="sub/../sub/مجلّد")), False, "app-dotdot"),
    (_app({"tap": ".x", "text": "ملف"}, {"point": ".y"}, {"press": "Ctrl+`", "name": "الطرفيّة"},
          {"open": "folder"}, {"key": "Escape"}, {"type": "س", "every": 0.1}), True, "app-actions"),
    (_app({"press": "Ctrl+Shift+P", "name": "لوحة الأوامر"}), True, "app-press-two-mods"),
    (_app({"press": "Ctrl+,", "name": "الإعدادات"}), True, "app-press-comma"),
    (_app({"press": "Ctrl+Shift+P"}), False, "app-press-no-name"),
    (_app({"press": "P", "name": "س"}), False, "app-press-no-mod"),
    (_app({"press": "Meta+P", "name": "س"}), False, "app-press-mod-unknown"),
    (_app({"open": "file"}), False, "app-open-other"),
    (_app({"open": "folder"}, {"open": "add"}, app=dict(APP, add=ADD, trust=True)), True, "app-add"),
    (_app({"open": "folder"}, {"open": "add"}), False, "app-open-add-unnamed"),
    (_app(app=dict(APP, add="sub/غائب")), False, "app-add-missing"),
    (_app(app=dict(APP, add="sub/../sub/ثانٍ")), False, "app-add-dotdot"),
    (_app(app=dict(APP, add=".")), False, "app-add-dot"),
    (_app({"open": "add"}, {"open": "folder"}, app=dict(APP, add=ADD)), False, "app-add-first"),
    (_app(app=dict(APP, add="أخرى/مجلّد")), False, "app-add-same-name"),
    (_app(app=dict(APP, add=1)), False, "app-add-not-str"),
    (_app(app=dict(APP, trust=False)), False, "app-trust-false"),
    (_app({"tap": ".x", "text": ""}), False, "app-text-empty"),
    (_app({"tap": ".x", "every": 1}), False, "app-every-on-tap"),
    (_step({"tap": ".x"}), False, "page-tap"),
    (_step({"open": "folder"}), False, "page-open"),
]

# ‏(الفقرة، القطعُ: [(النص، العلامة)]، الوسم)
SPLIT_CASES = [
    ("أ{1} ب.", [("أ", None), ("ب.", 1)], "split-mid"),
    ("{1}أ", [("أ", 1)], "split-first"),
    # الترقيمُ بعد العلامة لآخر الجملة، والعلامةُ بعده: قطعةٌ فارغةٌ أفعالُها بعد آخر كلمة.
    ("أ{1}.", [("أ.", None), ("", 1)], "split-mark-end"),
    ("أ{1}، ب", [("أ،", None), ("ب", 1)], "split-mark-comma"),
    ("أ. ب؟ ج! د", [("أ.", None), ("ب؟", None), ("ج!", None), ("د", None)], "split-sentences"),
    ("أ{1}{2} ب", [("أ", None), ("", 1), ("ب", 2)], "split-adjacent"),
    ("أ.ب", [("أ.ب", None)], "split-no-space"),   # ‏«v1.2» لا يُقطع: آخرُ الجملة نقطةٌ ثمّ مسافة
    ("أ{1}؟ ب", [("أ؟", None), ("ب", 1)], "split-mark-qmark"),
    ("أ{1}؛ ب", [("أ؛", None), ("ب", 1)], "split-mark-semicolon"),
    ("أ{1}! ب", [("أ!", None), ("ب", 1)], "split-mark-bang"),
    ("أ{1}… ب", [("أ…", None), ("ب", 1)], "split-mark-ellipsis"),
    ("أ{1}!? ب", [("أ!?", None), ("ب", 1)], "split-mark-latin"),
    ("اكتب «ب{1}» ج", [("اكتب «ب»", None), ("ج", 1)], "split-mark-guillemet"),
    ("اضغط (ج{1}). د", [("اضغط (ج).", None), ("د", 1)], "split-mark-paren"),
    ("أ{1}{2}.", [("أ.", None), ("", 1), ("", 2)], "split-marks-before-dot"),
    ("أ {1}.", [("أ.", None), ("", 1)], "split-space-before-mark"),
    # سطرٌ أطولُ من CAPTION_MAX يُقسَم عند الفاصلة الأقربِ إلى وسطه، والعلامةُ للنصف الأوّل.
    # والفاصلةُ الأولى بعيدةٌ عن الوسط: الأقربُ لا الأولى.
    ("{1}" + "ا" * 10 + "، " + "ب" * 50 + "، " + "ج" * 30 + ".",
     [("ا" * 10 + "، " + "ب" * 50 + "،", 1), ("ج" * 30 + ".", None)], "split-long-caption"),
    # ونصفٌ أطولُ من CAPTION_MAX يُقسَم هو أيضًا.
    ("ا" * 60 + "، " + "ب" * 60 + "، " + "ج" * 60 + ".",
     [("ا" * 60 + "،", None), ("ب" * 60 + "،", None), ("ج" * 60 + ".", None)], "split-long-recursive"),
    # فاصلةٌ لا كلمةَ قبلها ليست موضعَ قطع: نصفٌ هو «،» وحدَها.
    ("، " + "ا" * 85 + "، ب", [("، " + "ا" * 85 + "،", None), ("ب", None)], "split-long-lead-comma"),
    # الاقتباسُ المستقيم يفتح: لا تُنقل العلامةُ بعده.
    ('قال {1}"نعم" هنا.', [("قال", None), ('"نعم" هنا.', 1)], "split-quote-opens"),
    # آخرُ الجملة داخلَ إغلاق: «انتهى.» آخرُ جملة.
    ("قال «انتهى.» ثمّ (ب.) ج", [("قال «انتهى.»", None), ("ثمّ (ب.)", None), ("ج", None)], "split-end-in-quote"),
    ("ا" * 90, [("ا" * 90, None)], "split-long-no-comma"),
]



def _load(obj, d):
    _app_files(d)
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
            says = [x for x in says if x]   # قطعةٌ بلا كلامٍ لا سطرَ لها
            if cues != says:
                fails.append("[MEDIA-02/%s-roundtrip] الجملُ لا تعود من الترجمة: %r ⇐ %r" % (tag, says, cues))
    for src, want, tag in SPLIT_CASES:
        got = gen.split_narration(src)
        if got != want:
            fails.append("[MEDIA-02/%s] ‏split_narration(%r) = %r، والمتوقَّع %r" % (tag, src, got, want))
    # الفقرةُ خطواتٌ بأفعال علاماتها، وما ليس بعد علامةٍ بلا أفعال.
    s = _load(_narr(), d)
    want = [{"say": "أ", "do": [], "flow": True}, {"say": "ب.", "do": _AT["1"], "flow": True},
            {"say": "", "do": _AT["2"], "flow": True}]
    if s["steps"] != want:
        fails.append("[MEDIA-02/narr-steps] خطواتُ الفقرة %r، والمتوقَّع %r" % (s["steps"], want))
    # ‏speak مع الفقرة: لكلّ قطعةٍ كلماتُها منه، والترجمةُ من narration.
    s = _load(_narr("كتب{1} ولد صغير.{2}", speak="كَتَبَ وَلَدٌ صَغِيرٌ."), d)
    got = [(st["say"], st.get("speak")) for st in s["steps"]]
    if got != [("كتب", "كَتَبَ"), ("ولد صغير.", "وَلَدٌ صَغِيرٌ."), ("", "")]:
        fails.append("[MEDIA-02/narr-speak-split] ما يُنطَق من كلّ قطعة: %r" % got)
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
    want = {"viewport": [1280, 800], "scale": 1, "theme": "dark", "start": None, "lead": gen.LEAD, "tail": gen.TAIL,
            "keycap": {"lead": 0.4, "show": 1.6},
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
    # وكلُّ مفتاحٍ ينتظر زرَّه قبل أن يُضغط: ‎150‎ سهمًا في خطوةٍ قصيرةِ الجملة.
    keys = dict(want, steps=[{"do": [{"key": "ArrowDown"}] * 150, "hold": 1.0}])
    floor = keys["lead"] + keys["tail"] + 150 * want["keycap"]["lead"]
    if not floor + 30 < gen.record_budget(keys) <= floor + 120:
        fails.append("[MEDIA-02/plan-budget-keys] مهلةُ التسجيل ‎%d‎ لا تسع انتظارَ زرّ كلِّ مفتاح (‎%.1f‎)"
                     % (gen.record_budget(keys), floor))


def app_cases(fails):
    """محرابٌ يُسجَّل: المهلةُ تسع فتحَ المجلّد والفأرة، والبيئةُ بلا سرٍّ ولا ما يجعله Node."""
    base = {"lead": gen.LEAD, "tail": gen.TAIL, "keycap": {"lead": 0.4}}
    for tag, do, need in (("app-budget-open", [{"open": "folder"}], 60), ("app-budget-tap", [{"tap": "a"}] * 40, 40),
                          ("app-budget-point", [{"point": "a"}] * 40, 40),
                          ("app-budget-press", [{"press": "Ctrl+P", "name": "س"}] * 100, 40)):
        got = gen.record_budget(dict(base, steps=[{"do": do, "hold": 1.0}]))
        if not need + 60 <= got <= need + 120:
            fails.append("[MEDIA-02/%s] مهلةُ التسجيل ‎%d‎ لا تسع أفعالَ محراب (‎%d‎)" % (tag, got, need))
    got = gen.app_env({"PATH": "p", "ELECTRON_RUN_AS_NODE": "1", "VSCODE_PID": "1", "MIHRAB_AZURE_SPEECH_KEY": "k",
                       "MIHRAB_AZURE_SPEECH_REGION": "r", "AZURE_SPEECH_KEY": "k", "MIHRAB_APP": "a",
                       "UserProfile": "صاحبه", "HOME": "صاحبه"}, "مؤقّت")
    if {k: v for k, v in got.items() if k not in ("HOME", "USERPROFILE")} != {"PATH": "p", "MIHRAB_APP": "a"}:
        fails.append("[MEDIA-02/app-env] بيئةُ محرابٍ الذي يُصوَّر: %r" % sorted(got))
    if (got.get("HOME"), got.get("USERPROFILE")) != ("مؤقّت", "مؤقّت") or "صاحبه" in got.values():
        fails.append("[MEDIA-02/app-env-user] محرابٌ الذي يُصوَّر يكتب في مجلّد صاحب الجهاز: %r" % got)
    if gen.record_budget(dict(base, app={}, steps=[{"do": [], "hold": 1.0}])) < 150:
        fails.append("[MEDIA-02/app-budget-start] مهلةُ التسجيل لا تسع فتحَ محراب قبل أوّل إطار")
    # ملفُّ التشغيل ومجلّدُ الامتدادات: الغائبُ يُرفض برسالةٍ تسمّي علمَه، لا يُسجَّل بلا امتداد.
    saved = {k: os.environ.pop(k, None) for k in ("MIHRAB_APP", "MIHRAB_APP_EXTENSIONS")}
    try:
        for tag, exe, ext, flag in (("app-missing", os.path.join(ROOT, "لا-محراب.exe"), ROOT, "--app أو"),
                                    ("app-ext-missing", __file__, os.path.join(ROOT, "لا-امتدادات"), "--app-extensions"),
                                    ("app-ext-unnamed", __file__, None, "--app-extensions")):
            try:
                gen.app_paths(exe, ext)
                fails.append("[MEDIA-02/%s] غائبٌ لم يُرفض" % tag)
            except SystemExit as e:
                if flag not in str(e):
                    fails.append("[MEDIA-02/%s] الرفضُ لا يسمّي العلم: %s" % (tag, e))
        if gen.app_paths(__file__, ROOT) != (__file__, os.path.abspath(ROOT)):
            fails.append("[MEDIA-02/app-paths] الموجودان لم يُقبلا كما هما")
    finally:
        os.environ.update({k: v for k, v in saved.items() if v is not None})


def app_home_cases(fails, d):
    """ملفُّ التعريف وملفّاتُ المثال جديدةٌ في كلّ مرّة، والامتداداتُ لا تتحدّث وسط التسجيل، والإغلاقُ للشجرة كلِّها."""
    work = os.path.join(d, "home")
    scn = _app(app=dict(APP, folder=APP["folder"] + "/"))
    _app_files(d)
    for _ in range(2):
        profile, home, folder, add = gen.app_home(scn, d, work)
        if os.listdir(home) or add is not None:
            fails.append("[MEDIA-02/app-home-user] مجلّدُ المستخدم فيه من المرّة السابقة، أو مجلّدٌ ثانٍ لم يُطلب: %r، %r"
                         % (os.listdir(home), add))
        if os.path.basename(folder) != APP["folder"].split("/")[-1] or os.listdir(folder) != [APP["ready"]] or \
                os.listdir(os.path.join(profile, "User")) != ["settings.json"]:
            fails.append("[MEDIA-02/app-home-fresh] بقي ما كُتب في المرّة السابقة، أو ضاع اسمُ المجلّد: %s، %r، %r"
                         % (folder, os.listdir(folder), os.listdir(os.path.join(profile, "User"))))
        for stale in (os.path.join(folder, "زائد"), os.path.join(profile, "User", "قديم"),
                      os.path.join(home, "قديم")):
            with open(stale, "w") as f:
                f.write("")
    with open(os.path.join(profile, "User", "settings.json"), encoding="utf-8") as f:
        got = json.load(f)

    def held(path, **kw):
        raise PermissionError("ممسوك")

    rmtree = gen.shutil.rmtree
    try:
        gen.shutil.rmtree = held
        gen.app_home(scn, d, work)
        fails.append("[MEDIA-02/app-home-held] مجلّدٌ ممسوكٌ من تسجيلٍ سابقٍ لم يُرفض")
    except (SystemExit, OSError) as e:
        if not isinstance(e, SystemExit) or "--keep" not in str(e):
            fails.append("[MEDIA-02/app-home-held] الرفضُ لا يقول ما العمل: %r" % e)
    finally:
        gen.shutil.rmtree = rmtree
    if any(got.get(k) is not False for k in ("extensions.autoUpdate", "extensions.autoCheckUpdates")):
        fails.append("[MEDIA-02/app-ext-update] امتدادٌ قد يتحدّث وسط التسجيل في مجلّد صاحبه")
    # الأمرُ والبيئةُ اللذان يُفتح بهما محرابٌ نفسُه: ملفُّ التعريف الجديدُ لا ملفُّ صاحب الجهاز، ولا سرَّ في البيئة.
    opened, popen, urlopen = [], gen.subprocess.Popen, gen.urllib.request.urlopen
    os.environ["MIHRAB_AZURE_SPEECH_KEY"], key = "سرّ", os.environ.get("MIHRAB_AZURE_SPEECH_KEY")
    try:
        gen.subprocess.Popen = lambda args, **kw: opened.append((args, kw.get("env") or os.environ))
        gen.urllib.request.urlopen = lambda *a, **kw: io.BytesIO()
        light = _app(theme="light", app=dict(APP, settings={"editor.fontSize": 21}))
        _, port, plan, env = gen._start_app("m.exe", "x", light, d, work)
    finally:
        gen.subprocess.Popen, gen.urllib.request.urlopen = popen, urlopen
        os.environ.pop("MIHRAB_AZURE_SPEECH_KEY")
        if key is not None:
            os.environ["MIHRAB_AZURE_SPEECH_KEY"] = key
    args, passed = opened[0]
    if passed.get("USERPROFILE") != os.path.join(work, "app-home"):
        fails.append("[MEDIA-02/app-open-user] محرابٌ يُفتح بمجلّد صاحب الجهاز: %r" % passed.get("USERPROFILE"))
    if "--user-data-dir=" + profile not in args or "--extensions-dir=x" not in args or args[0] != "m.exe" or \
            "--remote-debugging-port=%d" % port not in args or not set(plan["args"]) <= set(args):
        fails.append("[MEDIA-02/app-open-args] محرابٌ يُفتح بغير ملفّ التعريف الجديد أو امتداداته: %r" % args)
    if "MIHRAB_AZURE_SPEECH_KEY" in passed or passed != env:
        fails.append("[MEDIA-02/app-open-env] سرُّ الصوت يصل إلى محرابٍ الذي يُصوَّر")
    with open(os.path.join(profile, "User", "settings.json"), encoding="utf-8") as f:
        now = json.load(f)
    themes = got["workbench.colorTheme"], now["workbench.colorTheme"], now.get("editor.fontSize")
    if themes != ("محراب الداكنة", "محراب الفاتحة", 21):
        fails.append("[MEDIA-02/app-open-settings] السمتان وإعدادُ السيناريو: %r" % (themes,))
    trust_cases(fails, d, work, args, got)
    seen = []

    class Stuck:
        pid = 77

        def wait(self, timeout=None):
            if timeout:
                raise subprocess.TimeoutExpired("m", timeout)

        def kill(self):
            seen.append("kill")

    name, run = gen.os.name, gen.subprocess.run
    try:
        gen.os.name, gen.subprocess.run = "nt", lambda args, **kw: seen.append(args)
        gen._stop_browser(Stuck())
    finally:
        gen.os.name, gen.subprocess.run = name, run
    if seen != [["taskkill", "/PID", "77", "/T", "/F"], "kill"]:
        fails.append("[MEDIA-02/app-stop-tree] الإغلاقُ على ويندوز يترك أبناءَ محراب: %r" % seen)


def trust_cases(fails, d, work, plain_args, plain_settings):
    """الثقةُ معطّلةٌ إلّا في سيناريو يشرحها: العلمُ في الأمر يغلب الإعداد، فيُنزع الاثنان معًا. ومعها المجلّدُ الثاني."""
    off = "--disable-workspace-trust"
    opened, popen, urlopen = [], gen.subprocess.Popen, gen.urllib.request.urlopen
    try:
        gen.subprocess.Popen = lambda args, **kw: opened.append(args)
        gen.urllib.request.urlopen = lambda *a, **kw: io.BytesIO()
        _, _, plan, _ = gen._start_app("m.exe", "x", _app(app=dict(APP, add=ADD + "/", trust=True)), d, work)
    finally:
        gen.subprocess.Popen, gen.urllib.request.urlopen = popen, urlopen
    with open(os.path.join(work, "app-profile", "User", "settings.json"), encoding="utf-8") as f:
        on = json.load(f)["security.workspace.trust.enabled"]
    if (off in plain_args, plain_settings["security.workspace.trust.enabled"], off in opened[0], on) != \
            (True, False, False, True):
        fails.append("[MEDIA-02/app-trust] الثقةُ بلا trust ثمّ به: %r، %r" % (plain_args, (opened[0], on)))
    if plan["add"] != os.path.join(work, "files", "ثانٍ") or not os.path.isdir(plan["add"]):
        fails.append("[MEDIA-02/app-add-copied] المجلّدُ الثاني لم يُنسخ بجوار الأوّل باسمه: %r" % plan["add"])


def silence_cases(fails):
    """سكتةٌ في وسط جملةٍ (أفعالُ قطعتها أطولُ من كلامها) تُحذَّر منها؛ وبعد آخر الجملة أو في الخطوات لا."""
    steps = [{"say": "أ", "flow": True}, {"say": "ب.", "flow": True}, {"say": "«ج.»", "flow": True},
             {"say": "د", "flow": True}, {"say": "هـ"}]
    pl = {"steps": [{"hold": 1.0}] * 5}
    # علامةٌ لكلّ خطوة: الأولى طالت ثانية، والثانيةُ والثالثةُ بعد آخر جملتهما، والرابعةُ ‎0.1‎ فقط.
    tl = {"marks": [0.0, 2.0, 4.0, 6.0, 7.1]}
    got = gen.silences(steps, pl, tl)
    if len(got) != 1 or "«أ»" not in got[0] or "انقل علامتَها" not in got[0]:
        fails.append("[MEDIA-02/silences] التحذيرُ من سكتةٍ في وسط الكلام: %r" % got)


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
    # بالمدد: طرفا كلِّ قطعةٍ يخفتان ‎10ms‎ قبل موضعها، فلا نقرةَ حيث قُطع الكلام.
    af = gen.audio_filter([0.6], durs=[1.5])
    if "[1:a]afade=t=in:d=0.01,afade=t=out:st=1.490:d=0.01,adelay=600|600[a0]" not in af:
        fails.append("[MEDIA-02/audio-fade] طرفا القطعة بلا خفوت: %r" % af)
    # الصوتُ يُمزج وحدَه: القطعُ في مواضعها، وملفٌّ واحدٌ بطول الفيديو كلِّه.
    args = gen.mix_args("ff", ["a.wav", "b.wav"], [0.6, 2.0], 9.5, "m.wav", durs=[1.0, 1.0])
    if args[:8] != ["ff", "-y", "-loglevel", "error", "-i", "a.wav", "-i", "b.wav"] or \
            args[8:] != ["-filter_complex", gen.audio_filter([0.6, 2.0], 0, [1.0, 1.0]), "-map", "[aout]",
                         "-t", "9.500", "-c:a", "pcm_s16le", "m.wav"]:
        fails.append("[MEDIA-02/mix] أمرُ مزج الصوت: %r" % args)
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


def _wav(secs, rate, mute=(), channels=1, width=2, level=3000):
    """صوتٌ WAV بطول secs، عيّناتُه كلامٌ (‏level) إلّا ما بين (من، إلى) في mute فصمت: ضجيجٌ ‏±100 كوقفات
    الصوت الحقيقيّ، لا أصفار."""
    n = int(round(secs * rate))
    loud = level.to_bytes(width, "little", signed=True)
    hush = [(v).to_bytes(width, "little", signed=True) for v in (100, -100)]
    body = bytearray()
    for i in range(n):
        quiet = any(a * rate <= i < b * rate for a, b in mute)
        body += (hush[i % 2] if quiet else loud) * channels
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(width)
        w.setframerate(rate)
        w.writeframes(bytes(body))
    return buf.getvalue()


def _fake_sdk(marks_ticks, secs, reason="done", duration=None):
    """وحدةُ azure.cognitiveservices.speech مزيّفة: ‏SpeechSynthesizer يُطلق bookmark_reached بالـticks ثمّ يُرجع صوتًا."""
    import types
    sdk = types.ModuleType("azure.cognitiveservices.speech")
    sdk.ResultReason = types.SimpleNamespace(SynthesizingAudioCompleted="done", Canceled="canceled")
    sdk.SpeechSynthesisOutputFormat = types.SimpleNamespace(Riff24Khz16BitMonoPcm="fmt")
    seen = {}

    class Config:
        def __init__(self, subscription, region):
            seen["key"], seen["region"] = subscription, region

        def set_speech_synthesis_output_format(self, f):
            seen["format"] = f

    class Event:
        def __init__(self):
            self.handlers = []

        def connect(self, h):
            self.handlers.append(h)

    class Synth:
        def __init__(self, speech_config, audio_config):
            self.bookmark_reached = Event()

        def speak_ssml_async(self, doc):
            seen["doc"] = doc
            for name, ticks in marks_ticks.items():
                for h in self.bookmark_reached.handlers:
                    h(types.SimpleNamespace(text=name, audio_offset=ticks))
            res = types.SimpleNamespace(
                reason=reason, audio_data=_wav(secs, 1000),
                audio_duration=datetime.timedelta(seconds=secs if duration is None else duration),
                cancellation_details=types.SimpleNamespace(error_details="401 مفتاحٌ خاطئ"))
            return types.SimpleNamespace(get=lambda: res)

    sdk.SpeechConfig, sdk.SpeechSynthesizer = Config, Synth
    return sdk, seen


def _with_sdk(sdk, fn):
    names = ("azure", "azure.cognitiveservices", "azure.cognitiveservices.speech")
    saved = {n: sys.modules.get(n) for n in names}
    for n in names[:2]:
        sys.modules[n] = types_module(n)
    sys.modules[names[2]] = sdk
    if sdk is None:
        sys.modules[names[2]] = None   # ‏import يرفع ImportError
    try:
        return fn()
    finally:
        for n, v in saved.items():
            if v is None:
                sys.modules.pop(n, None)
            else:
                sys.modules[n] = v


def types_module(name):
    import types
    return types.ModuleType(name)


def voice_cases(fails, d):
    # ‏SSML: نصٌّ سليمُ البنية، والقطعُ بترتيبها، وعلامةٌ قبل كلّ قطعةٍ بعد الأولى، والصوتُ المسمّى.
    texts = ["أ & ب", "ج", ""]
    doc = gen.ssml(texts, "ar-SA-HamedNeural")
    try:
        root = ET.fromstring(doc)
    except ET.ParseError as e:
        fails.append("[MEDIA-02/ssml-xml] ‏SSML غيرُ سليم البنية: %s\n%s" % (e, doc))
        root = None
    if root is not None:
        ns = "{http://www.w3.org/2001/10/synthesis}"
        voice = root.find(ns + "voice")
        marks = [b.get("mark") for b in root.iter(ns + "bookmark")]
        said = "".join(voice.itertext()) if voice is not None else ""
        if voice is None or voice.get("name") != "ar-SA-HamedNeural" or root.get(
                "{http://www.w3.org/XML/1998/namespace}lang") != "ar-SA":
            fails.append("[MEDIA-02/ssml-voice] الصوتُ أو اللغةُ في SSML: %s" % doc)
        if marks != ["b1", "b2"]:
            fails.append("[MEDIA-02/ssml-marks] علاماتُ SSML %r، والمتوقَّع b1 وb2 بين القطع" % marks)
        if said.split() != "أ & ب ج".split():
            fails.append("[MEDIA-02/ssml-text] ما يُقرأ من SSML: %r" % said)
    # القطع: من الصفر إلى أوّل علامة، وبين كلّ علامتين، وإلى النهاية؛ والفارغةُ لا ملفّ، والعلامةُ بعد النهاية تُقصّ.
    got = gen.cut_wav(_wav(1.0, 1000), [0.25, 0.25, 0.75, 9], d)
    secs = [round(t, 3) for _, t in got]
    if secs != [0.25, 0.0, 0.5, 0.25, 0.0] or [p is None for p, _ in got] != [False, True, False, False, True]:
        fails.append("[MEDIA-02/cut-wav] قطعُ الصوت %r" % got)
    elif [round(gen.wav_seconds(p), 3) for p, _ in got if p] != [0.25, 0.5, 0.25]:
        fails.append("[MEDIA-02/cut-wav-files] ملفّاتُ القطع ليست بأطوالها")
    # صمتٌ في أوّل قطعةٍ يُترك لآخر التي قبلها: العلامةُ عند آخر الجملة قبل وقفتها، والحدثُ يبدأ مع الكلام.
    got = gen.cut_wav(_wav(1.0, 1000, mute=[(0.4, 0.6)]), [0.4], d)
    if [round(t, 3) for _, t in got] != [0.6, 0.4]:
        fails.append("[MEDIA-02/cut-trim] الصمتُ في أوّل القطعة لم يُترك للتي قبلها: %r" % got)
    # مجسَّمٌ ‏24 بت: القطعُ على حدود الإطارات (عرضُ العيّنة × القنوات)، فالأطوالُ كما هي.
    got = gen.cut_wav(_wav(1.0, 1000, channels=2, width=3), [0.25], d)
    if [round(gen.wav_seconds(p), 3) for p, _ in got if p] != [0.25, 0.75]:
        fails.append("[MEDIA-02/cut-stereo] قطعُ صوتٍ مجسَّمٍ ‏24 بت: %r" % got)
    # ‏Azure: علامةٌ غائبة، أو بعد آخر الصوت، أو قبل سابقتها، أو صوتٌ يقول رأسُه غيرَ طوله، أو قطعةٌ بنصٍّ بلا صوت:
    # كلٌّ يُرفض بصوت، لا قطعٌ صامتةٌ أو مكرَّرة.
    three = [{"say": "أ"}, {"say": "ب"}, {"say": "ج"}]
    saved = gen._azure_speak
    # وكلٌّ برسالته: الترتيبُ والنهايةُ يُكشفان قبل القطع، لا «قطعٌ بلا صوت» بعده تخفي سببَها.
    for tag, ret, why in (
            ("azure-missing-mark", (_wav(1.0, 1000), {"b1": 0.5}, 1.0), "لم يُبلغ"),
            ("azure-mark-past-end", (_wav(1.0, 1000), {"b1": 0.5, "b2": 500.0}, 1.0), "خارجَ الصوت"),
            ("azure-marks-unsorted", (_wav(1.0, 1000), {"b1": 0.7, "b2": 0.3}, 1.0), "بغير ترتيبها"),
            ("azure-duration-mismatch", (_wav(1.0, 1000), {"b1": 0.3, "b2": 0.6}, 2.0), "طولُ الصوت"),
            ("azure-mute-piece", (_wav(1.0, 1000, mute=[(0.3, 0.6)]), {"b1": 0.3, "b2": 0.6}, 1.0), "بلا صوت"),
            # والحدود: طولٌ يختلف ‎0.15‎، وعلامةٌ قبل الصفر، وأخرى بعد النهاية بـ‎0.1‎؛ وما ليس WAV.
            ("azure-duration-edge", (_wav(1.0, 1000), {"b1": 0.3, "b2": 0.6}, 1.15), "طولُ الصوت"),
            ("azure-mark-negative", (_wav(1.0, 1000), {"b1": -0.1, "b2": 0.6}, 1.0), "خارجَ الصوت"),
            ("azure-mark-just-past", (_wav(1.0, 1000), {"b1": 0.3, "b2": 1.1}, 1.0), "خارجَ الصوت"),
            ("azure-not-wav", (b"junk-not-a-wave-file", {"b1": 0.3, "b2": 0.6}, 1.0), "ليس WAV")):
        gen._azure_speak = lambda key, region, doc, ret=ret: ret
        try:
            gen.Azure("k", "r").speak(three, d)
            fails.append("[MEDIA-02/%s] صوتُ Azure المعطوبُ مرّ" % tag)
        except SystemExit as e:
            if why not in str(e):
                fails.append("[MEDIA-02/%s] رُفض برسالةٍ لا تسمّي سببَه («%s»): %s" % (tag, why, e))
        except Exception as e:  # noqa: BLE001   انهيارٌ بدلَ رسالة
            fails.append("[MEDIA-02/%s] صوتُ Azure المعطوبُ أسقط الأداةَ بلا رسالة: %r" % (tag, e))
        finally:
            gen._azure_speak = saved
    # وداخلَ الحدود يُقبل: طولٌ يختلف ‎0.08‎ ثانية.
    gen._azure_speak = lambda key, region, doc: (_wav(1.0, 1000), {"b1": 0.3, "b2": 0.6}, 1.08)
    try:
        if len(gen.Azure("k", "r").speak(three, d)) != 3:
            fails.append("[MEDIA-02/azure-edges-ok] صوتٌ سليمٌ داخلَ الحدود لم يُقطع ثلاثًا")
    except SystemExit as e:
        fails.append("[MEDIA-02/azure-edges-ok] صوتٌ سليمٌ داخلَ الحدود رُفض: %s" % e)
    finally:
        gen._azure_speak = saved
    # ‏speak يُقرأ بـAzure أيضًا بدلَ say: النطقُ المصحَّح لا يضيع على الصوت المدفوع.
    docs = []
    gen._azure_speak = lambda key, region, doc: (docs.append(doc), (_wav(1.0, 1000), {"b1": 0.5}, 1.0))[1]
    try:
        gen.Azure("k", "r").speak([{"say": "أ"}, {"say": "ب", "speak": "بيه"}], d)
    except SystemExit as e:
        docs.append(str(e))
    finally:
        gen._azure_speak = saved
    if not docs or "بيه" not in docs[0] or ">ب<" in docs[0]:
        fails.append("[MEDIA-02/azure-speak] ‏Azure لم يقرأ speak بدلَ say: %r" % docs)
    # ‏_azure_speak مع SDK مزيّف: المواضعُ بالـticks (‏‎100ns‎)، والإلغاءُ رسالةٌ لا WAV فارغ، وغيابُ الحزمة رسالة.
    sdk, seen = _fake_sdk({"b1": 5000000, "b2": 15000000}, 2.0)
    data, marks, dur = _with_sdk(sdk, lambda: gen._azure_speak("k", "westeurope", "<speak/>"))
    if marks != {"b1": 0.5, "b2": 1.5} or dur != 2.0 or seen.get("key") != "k" or seen.get("doc") != "<speak/>" \
            or seen.get("region") != "westeurope" or seen.get("format") != "fmt":
        fails.append("[MEDIA-02/azure-sdk] ‏_azure_speak: ‏%r %r %r" % (marks, dur, seen))
    sdk, _ = _fake_sdk({}, 1.0, reason="canceled")
    try:
        _with_sdk(sdk, lambda: gen._azure_speak("k", "r", "<speak/>"))
        fails.append("[MEDIA-02/azure-sdk-canceled] إلغاءٌ من Azure مرّ")
    except SystemExit as e:
        if "401" not in str(e):
            fails.append("[MEDIA-02/azure-sdk-canceled] الإلغاءُ بلا سببه: %s" % e)
    try:
        _with_sdk(None, lambda: gen._azure_speak("k", "r", "<speak/>"))
        fails.append("[MEDIA-02/azure-sdk-missing] غيابُ الحزمة مرّ")
    except SystemExit as e:
        if "azure-cognitiveservices-speech" not in str(e):
            fails.append("[MEDIA-02/azure-sdk-missing] غيابُ الحزمة بلا اسمها: %s" % e)
    # النفَس: ‏Piper بعد آخر الجملة (‏«.» و«؟») وفي الخطوات، لا في وسط الفقرة ولا في القطعة الفارغة؛
    # وAzure في الخطوات وحدَها: وقفاتُ الفقرة في صوته.
    steps = [{"say": "أ", "flow": True}, {"say": "ب.", "flow": True}, {"say": "", "flow": True}, {"say": "ج"},
             {"say": "د؟", "flow": True}, {"say": "«هـ.»", "flow": True}]
    if gen.Piper([], "").gaps(steps) != [0.0, gen.GAP, 0.0, gen.GAP, gen.GAP, gen.GAP] or \
            gen.Azure("k", "r").gaps(steps) != [0.0, 0.0, 0.0, gen.GAP, 0.0, 0.0]:
        fails.append("[MEDIA-02/gaps] النفَسُ بعد القطع: ‏Piper %r، وAzure %r"
                     % (gen.Piper([], "").gaps(steps), gen.Azure("k", "r").gaps(steps)))
    # اختيارُ الصوت: المطلوبُ يُستعمل أو يُرفض بصوت، لا يُستبدل بغيره خلسة.
    model = os.path.join(d, "m.onnx")
    with open(model, "w") as f:
        f.write("")
    key = {"MIHRAB_AZURE_SPEECH_KEY": "k", "MIHRAB_AZURE_SPEECH_REGION": "westeurope"}

    def ns(tts="auto", voice=model, azure_voice=gen.AZURE_VOICE):
        return argparse.Namespace(tts=tts, piper="piper", voice=voice, azure_voice=azure_voice)

    for tag, a, env, want in (
            ("tts-auto-azure", ns(), key, gen.Azure),
            ("tts-auto-piper", ns(), {}, gen.Piper),
            ("tts-piper-forced", ns("piper"), key, gen.Piper),
            ("tts-azure-no-key", ns("azure"), {}, None),
            ("tts-key-no-region", ns(), {"MIHRAB_AZURE_SPEECH_KEY": "k"}, None),
            ("tts-auto-region-only", ns(), {"MIHRAB_AZURE_SPEECH_REGION": "westeurope"}, gen.Piper),
            ("tts-no-voice", ns(voice=os.path.join(d, "no.onnx")), {}, None),
            ("tts-azure-bad-voice", ns(azure_voice="Hamed; rm"), key, None)):
        try:
            got = type(gen.pick_tts(a, env))
        except SystemExit:
            got = None
        if got is not want:
            fails.append("[MEDIA-02/%s] اختيارُ الصوت %s، والمتوقَّع %s" % (
                tag, got and got.__name__, want and want.__name__))


LAST_STDERR = [""]
ENVS = []   # بيئةُ المسجِّل في كلّ تشغيل


def _fake_make(d, scenario, marks, end, add_ok=True, keep=True, tts=None, page=True, heard=None, mute=(), app=None):
    """يشغّل make() على سيناريو بأدواتٍ مزيّفة؛ يعيد (الأوامر، الجمل المنطوقة، ما في VIDEO_DIR، الخطأ).
    ‏keep=False: بلا `--keep`، ومجلّدُ العمل المؤقّت هو `work` نفسُه ليُرى أحُذف. والصوتُ Piper إلّا أن يُعطى.
    و`heard` طولُ الصوت الذي يُقرأ من الفيديو المرمَّز (وإلّا فطولُه كلُّه)، و`mute` ما صمت منه."""
    names = ("SCENARIOS", "VIDEO_DIR", "synth", "_run", "_serve", "_browser_path", "_start_browser", "_stop_browser",
             "_start_app")
    saved = {n: getattr(gen, n) for n in names}
    calls, spoken = [], []
    scn, vid, work = (os.path.join(d, x) for x in ("videos", "video", "work"))
    for p in (scn, vid, work):
        shutil.rmtree(p, ignore_errors=True)
        os.makedirs(p)
    with open(os.path.join(scn, "t.json"), "w", encoding="utf-8") as f:
        json.dump(scenario, f, ensure_ascii=False)
    _app_files(scn)
    exe, ext = os.path.join(d, "m.exe"), os.path.join(d, "x")
    os.makedirs(ext, exist_ok=True)
    with open(exe, "w") as f:
        f.write("")

    def synth(piper, voice, t, out):
        spoken.append(t)
        with open(out, "wb") as f:
            f.write(_wav(1.0 + len(spoken), 1000))
        return 1.0 + len(spoken)

    def run(args, what, timeout=600, **kw):
        calls.append((what, args, timeout))
        if what == "بناءُ الموقع" and page:
            p = os.path.join(kw["env"]["MIHRAB_SITE_OUT"], *scenario["page"].split("/"))
            os.makedirs(p, exist_ok=True)
            with open(os.path.join(p, "index.html"), "w") as f:
                f.write("")
        elif what == "التسجيل":
            fr = args[-1]
            os.makedirs(fr, exist_ok=True)
            with open(os.path.join(fr, "timeline.json"), "w", encoding="utf-8") as f:
                json.dump({"frames": [{"file": "f0.jpg", "t": 0.1}], "marks": marks, "end": end}, f)
            ENVS.append(kw.get("env"))
        elif what == "قياسُ الصوت":
            with open(args[-1], "wb") as f:
                f.write(_wav(end if heard is None else heard, 1000, mute=mute))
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
    gen._start_app = lambda exe, ext, s, sdir, w: (calls.append(("محراب", [exe, ext, sdir], 0)) or object(), 9,
                                                   {"exe": "m", "args": [], "folder": "f", "ready": "r"}, {"نظيفة": "1"})
    mkdtemp = gen.tempfile.mkdtemp
    gen.tempfile.mkdtemp = lambda **kw: work
    err, stderr = None, io.StringIO()
    try:
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(stderr):
            gen.make("t", tts or gen.Piper(["piper"], "v.onnx"), "ff", None, keep=work if keep else None,
                     app=app or exe, extensions=ext)
    except SystemExit as e:
        err = str(e)
    finally:
        LAST_STDERR[0] = stderr.getvalue()
        gen.tempfile.mkdtemp = mkdtemp
        for n, v in saved.items():
            setattr(gen, n, v)
    return calls, spoken, sorted(os.listdir(vid)), err


def make_cases(fails, d):
    scn = _with(viewport=[1280, 800], scale=1, poster=3,
                steps=[{"say": "أ"}, {"say": "ب", "speak": "بيه"}, {"say": "ج"}])
    marks, end = [0.6, 2.25, 4.5], 7.0
    calls, spoken, files, err = _fake_make(d, scn, marks, end)
    if err:
        fails.append("[MEDIA-02/make-ok] ‏make() رفض سيناريو سليمًا: %s" % err)
        return
    by = {what: (args, t) for what, args, t in calls}
    enc = " ".join(by.get("الترميز", ([], 0))[0])
    mix = " ".join(by.get("مزجُ الصوت", ([], 0))[0])
    # الصوتُ في موضع خطوته من التسجيل نفسِه، والأبعادُ من viewport × scale، والطولُ نهايةُ التسجيل.
    for cmd, needs in ((mix, ("adelay=600|600", "adelay=2250|2250", "adelay=4500|4500", "-t 7.000")),
                       (enc, ("mix.wav", "adelay=0|0", "scale=1280:800", "-t 7.000"))):
        for need in needs:
            if need not in cmd:
                fails.append("[MEDIA-02/make-sync] أمرُ المزج أو الترميز بلا «%s»: %s" % (need, cmd))
    # يُقاس صوتُ الفيديو المرمَّز نفسِه لا الملفّ الممزوج: صوتٌ انقطع في وسطه يُرفض، ولا يُكتب شيء.
    back = by.get("قياسُ الصوت", ([], 0))[0]
    if "-i" not in back or not back[back.index("-i") + 1].endswith("t.mp4"):
        fails.append("[MEDIA-02/make-heard-source] الصوتُ المقيسُ ليس من الفيديو المرمَّز: %r" % back)
    for heard, ok in ((2.0, False), (end - 0.4, False), (end - 0.2, True)):
        c2, _, files2, err = _fake_make(d, scn, marks, end, heard=heard)
        if (err is None) is not ok or (not ok and (files2 or any(w == "التسجيلُ في القفل" for w, _, _ in c2))):
            fails.append("[MEDIA-02/make-heard] صوتٌ ‎%.1f‎ لفيديو ‎%.1f‎: %s، وكُتب %r" % (heard, end, err, files2))
    # والطولُ كاملٌ وقطعةٌ سقطت في المزج: مكانُها صمت.
    for mute, ok in (([(2.25, 5.25)], False), ([(4.4, end)], False), ([(4.0, 5.25)], False), ([(3.0, 4.0)], True)):
        _, _, files2, err = _fake_make(d, scn, marks, end, mute=mute)
        if (err is None) is not ok or (not ok and files2):
            fails.append("[MEDIA-02/make-mute] صمتٌ في %r: %s، وكُتب %r" % (mute, err, files2))
    # الترميزُ يُخفت الكلامَ قليلًا: ما فوق نصف العتبة مسموع، وما دونه صمت.
    piece, out = os.path.join(d, "piece.wav"), os.path.join(d, "out.wav")
    for level, want in ((gen.SILENT - 50, None), (gen.SILENT // 2 - 20, 0)):
        for p, v in ((piece, 3000), (out, level)):
            with open(p, "wb") as f:
                f.write(_wav(1.0, 1000, level=v))
        if gen.mute_piece(out, [(piece, 0.0)]) != want:
            fails.append("[MEDIA-02/make-faint] صوتٌ شدّتُه %d في الفيديو: المتوقَّع %r" % (level, want))
    calls, spoken, files, err = _fake_make(d, scn, marks, end)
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

    # صفحةٌ ليست في الموقع المبنيّ: تُرفض قبل أن يُولَّد صوت (‏Azure مدفوع) أو يُفتح متصفّح.
    calls, spoken, _, err = _fake_make(d, scn, marks, end, page=False)
    if not err or spoken or any(w == "التسجيل" for w, _, _ in calls):
        fails.append("[MEDIA-02/make-page-missing] صفحةٌ غائبةٌ: صوتٌ %r أو تسجيلٌ قبل الرفض (%s)" % (spoken, err))

    # علامتان متجاورتان في وسط الفقرة: القطعةُ الفارغةُ بينهما، وكلُّ صوتٍ في موضع خطوته هو لا التي قبلها.
    calls, spoken, _, err = _fake_make(d, _narr("أ{1}{2} ب.", viewport=[1280, 800], scale=1, poster=3),
                                       marks, end)
    enc = dict((w, a) for w, a, _ in calls).get("مزجُ الصوت", [])
    wav_at = {}
    for i, a in enumerate(enc[:-1]):   # آخرُها ملفُّ المزج
        if a.endswith(".wav"):
            wav_at[os.path.basename(a)] = len(wav_at)
    fc = enc[enc.index("-filter_complex") + 1] if "-filter_complex" in enc else ""
    delay = {n: re.search(r"\[%d:a\][^;]*adelay=(\d+)\|" % k, fc) for n, k in wav_at.items()}
    got = {n: int(m.group(1)) if m else None for n, m in delay.items()}
    if err or got != {"say00.wav": 600, "say02.wav": 4500} or fc.count("afade=t=in") != 2:
        fails.append("[MEDIA-02/make-narr-place] مواضعُ الأصوات %r، والمتوقَّع «أ» عند ‎600‎ و«ب.» عند ‎4500‎ (%s)"
                     % (got, err))

    # الفقرةُ بـPiper: ‏«أ» ثمّ «ب.» بعد {1}، ثمّ {2} في آخرها بلا كلام. ‏ثلاثُ خطوات، وصوتان لا ثلاثة.
    nar = _narr(viewport=[1280, 800], scale=1, poster=3)
    calls, spoken, _, err = _fake_make(d, nar, marks, end)
    by = {what: (args, t) for what, args, t in calls}
    enc = by.get("مزجُ الصوت", ([], 0))[0]
    if err or spoken != ["أ", "ب."]:
        fails.append("[MEDIA-02/make-narr-speak] ما يُنطَق من الفقرة: %r (%s)" % (spoken, err))
    flat = " ".join(enc)
    if "adelay=4500" in flat or sum(1 for a in enc[:-1] if a.endswith(".wav")) != 2 or "adelay=2250|2250" not in flat:
        fails.append("[MEDIA-02/make-narr-audio] القطعةُ بلا كلامٍ لها صوتٌ في الترميز، أو غاب صوتُ غيرها: %s" % flat)
    with open(os.path.join(d, "video", "t.vtt"), encoding="utf-8") as f:
        cues, _ = text.read_vtt(f.read().encode("utf-8"))
    if cues != ["أ", "ب."]:
        fails.append("[MEDIA-02/make-narr-vtt] سطورُ الترجمة من الفقرة: %r" % cues)
    with open(os.path.join(d, "work", "plan.json"), encoding="utf-8") as f:
        holds = [st["hold"] for st in json.load(f)["steps"]]
    # في وسط الجملة لا نفَس (‏«أ» ثمّ «ب.» كلامٌ واحد)، وبعد آخرها نفَس، والقطعةُ الفارغةُ لا تُمسك شيئًا.
    if holds != [2.0, round(3.0 + gen.GAP, 3), 0.0]:
        fails.append("[MEDIA-02/make-narr-hold] مددُ قطع الفقرة بـPiper: %r" % holds)

    # محرابٌ نفسُه: لا يُبنى موقعٌ ولا يُفتح متصفّح، ومحرابٌ بعد الصوت (نافذتُه لا تنتظره)، وما يفتح به المجلّدَ
    # في الخطّة، والمسجِّلُ ببيئة محراب لا بيئة الأداة: منها يفتح النافذةَ ثانيةً.
    _, spoken, _, err = _fake_make(d, _app(steps=[{"say": "أ"}]), marks[:1], end, page=False,
                                   app=os.path.join(d, "غائب.exe"))
    if not err or spoken:
        fails.append("[MEDIA-02/make-app-before-voice] محرابٌ غائبٌ يُرفض بعد دفع ثمن الصوت: %r (%s)" % (spoken, err))
    del ENVS[:]
    calls, spoken, files, err = _fake_make(d, _app(steps=[{"say": "أ"}, {"say": "ب", "do": [{"open": "folder"}]},
                                                          {"say": "ج"}]), marks, end, page=False)
    order = [w for w, _, _ in calls]
    if err or "بناءُ الموقع" in order or order[:2] != ["محراب", "التسجيل"] or files != ["t.png", "t.vtt"] or \
            calls[0][1] != [os.path.join(d, "m.exe"), os.path.join(d, "x"), os.path.join(d, "videos")]:
        fails.append("[MEDIA-02/make-app] سيناريو محراب: %r، وكُتب %r (%s)" % (order, files, err))
    with open(os.path.join(d, "work", "plan.json"), encoding="utf-8") as f:
        if json.load(f).get("app") != {"exe": "m", "args": [], "folder": "f", "ready": "r"}:
            fails.append("[MEDIA-02/make-app-plan] ما يفتح به المسجِّلُ المجلّدَ ليس في الخطّة")
    if ENVS != [{"نظيفة": "1"}]:
        fails.append("[MEDIA-02/make-app-env] المسجِّلُ ببيئةٍ غيرِ بيئة محراب: %r" % ENVS)

    # الفقرةُ بـAzure: طلبٌ واحد، ويُقطَع الصوتُ عند علاماته، ولا نفَسَ يُضاف، والنسبةُ لـAzure.
    seen = []

    def speak(key, region, doc):
        seen.append(doc)
        return _wav(2.0, 1000), {"b1": 0.5, "b2": 2.0}, 2.0

    saved, gen._azure_speak = gen._azure_speak, speak
    try:
        calls, spoken, _, err = _fake_make(d, nar, marks, end, tts=gen.Azure("k", "westeurope", "ar-SA-HamedNeural"))
    finally:
        gen._azure_speak = saved
    if err or spoken or len(seen) != 1:
        fails.append("[MEDIA-02/make-azure-one] ‏Azure: طلبٌ واحدٌ ولا Piper — طلبات %d، وPiper %r (%s)"
                     % (len(seen), spoken, err))
        return
    with open(os.path.join(d, "work", "plan.json"), encoding="utf-8") as f:
        holds = [st["hold"] for st in json.load(f)["steps"]]
    if holds != [0.5, 1.5, 0.0]:
        fails.append("[MEDIA-02/make-azure-hold] مددُ القطع من مواضع العلامات بلا نفَس: %r" % holds)
    # «أ» ‎0.5‎ ثانية وأفعالُها حتّى ‎2.25‎: سكتةٌ في وسط الجملة يُحذَّر منها.
    if "سكتةٌ" not in LAST_STDERR[0] or "«أ»" not in LAST_STDERR[0]:
        fails.append("[MEDIA-02/make-azure-silence] ‏make() لم يحذّر من سكتةٍ في وسط الكلام: %r" % LAST_STDERR[0])
    with open(os.path.join(d, "video", "t.vtt"), encoding="utf-8") as f:
        _, notes = text.read_vtt(f.read().encode("utf-8"))
    if notes != [gen.AZURE_NOTE % "ar-SA-HamedNeural"]:
        fails.append("[MEDIA-02/make-azure-note] نسبةُ الصوت في ترجمة Azure: %r" % notes)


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
    # كلُّ مفتاحٍ بما يُكتب على زرّه واسمِه بالعربيّة تحته، والزرُّ يُرسم قبل أن يُضغط المفتاح، وفي كلّ صفحةٍ تُفتح بعدُ.
    caps = re.findall(r'(?:^|[{,])\s*"?([A-Za-z]+|/)"?:\s*\["\w+", \d+, "([^"]+)", "([^"]+)"\]', m.group(1), re.M) if m else []
    if sorted(k for k, _, _ in caps) != sorted(keys) or not all(c.strip() and re.fullmatch("[\u0621-\u065f\u0670 ]+", n)
                                                                for _, c, n in caps):
        fails.append("[MEDIA-02/rec-keycap-label] مفتاحٌ بلا ما يُكتب على زرّه أو بلا اسمه بالعربيّة في KEYS: %r" % (caps,))
    # الرمزُ والاسمُ ثالثُ العناصر ورابعُها، ويُرسمان في سطرٍ يجري (لا تعليق) قبل أن يُضغط المفتاح.
    kb = src[src.find('if ("key" in a) {'):]
    first = re.search(r"^ *const \[code, vk, cap, name\] = KEYS\[a\.key\];\n *await keycap\(cap, name\);$", kb, re.M)
    if not (first and first.end() < kb.find("Input.dispatchKeyEvent")):
        fails.append("[MEDIA-02/rec-keycap-first] زرُّ المفتاح لا يُرسم قبل أن يُضغط، أو برمزٍ أو اسمٍ غيرِ رمزه واسمه")
    # والحلقةُ حول ما صار في البؤرة بعد أن يُرفع المفتاح، لا قبل أن يُضغط.
    after = re.search(r'type: "keyUp"[^\n]*\n *ring\(\);\n *return;', kb)
    if not (after and after.start() < kb.find("\n  }")):
        fails.append("[MEDIA-02/rec-keyring-after] لا حلقةَ حول ما تغيّر بعد ضغط المفتاح")
    keycap_page_cases(fails, node, src)
    keycap_node_cases(fails, node, src)
    loop_end = src.find("  await sleep(plan.tail);")
    if not 0 <= src.find("  if (keysPressed && !capsDrawn) throw new Error(") < loop_end:
        fails.append("[MEDIA-02/rec-keycap-none-drawn] تسجيلٌ ضُغطت فيه مفاتيح ولم يُرسم زرٌّ واحدٌ لا يسقط")
    reg = src.find('send("Page.addScriptToEvaluateOnNewDocument", { source: KEYCAP_JS })')
    if not 0 <= reg < src.find('send("Page.navigate"'):
        fails.append("[MEDIA-02/rec-keycap-every-page] الزرُّ لا يُعرَّف في كلّ صفحةٍ قبل فتح الأولى")
    acts = set(re.findall(r'"(\w+)" in a', src))
    want = set(gen._ACTIONS) | set(gen._APP_ACTIONS)
    if acts != want:
        fails.append("[MEDIA-02/rec-actions] أفعالُ المسجِّل %r، والسيناريو يقبل %r" % (sorted(acts), sorted(want)))
    mods = re.search(r"const MODS = \{(.*?)\};", src)
    mods = set(re.findall(r"(\w+):", mods.group(1))) if mods else set()
    if mods != {"Ctrl", "Shift", "Alt"} or not all(gen._CHORD.match(m + "+P") for m in mods):
        fails.append("[MEDIA-02/rec-mods] مفاتيحُ الاختصار في المسجِّل %r غيرُ ما يقبله السيناريو" % sorted(mods))
    # كلُّ مفتاحٍ يقبله السيناريو في الاختصار غيرَ الحروف له رمزُه في المسجِّل: وإلّا ضُغط «Key,» ولا يفتح شيئًا.
    named = re.search(r"const \[code, vk\] = \{(.*?)\}\[k\]", src)
    named = set(re.findall(r'"(.)": \[', named.group(1))) if named else set()
    taken = {chr(c) for c in range(33, 127) if gen._CHORD.match("Ctrl+" + chr(c)) and not chr(c).isupper()}
    if named != taken:
        fails.append("[MEDIA-02/rec-chord-keys] رموزُ المسجِّل %r، والسيناريو يقبل %r" % (sorted(named), sorted(taken)))
    if 'which === "add" ? [["--add", add], path.basename(add)] :' not in src or \
            "e.textContent.trim() === ${JSON.stringify(row)}" not in src or "return openFolder(a.open);" not in src or \
            '${which === "add"} && !!document.querySelector(".monaco-dialog-box")' not in src:
        fails.append("[MEDIA-02/rec-open-add] المسجِّلُ لا يضيف المجلّدَ الثاني إلى المفتوح، أو لا يعود عند السؤال عن الثقة به")
    shut, spawned = src.find('{ type, key: "Escape", code: "Escape"'), src.find("spawn(exe, [")
    if not 0 <= src.find("const at = now();\n  recording = false;") < shut < spawned:
        fails.append("[MEDIA-02/rec-open-menu] قائمةٌ مفتوحةٌ لا تُغلق قبل فتح المجلّد والتسجيلُ واقف")
    # الساعةُ واقفةٌ ما دام المجلّدُ يُفتح: الوقتُ كلُّه بها، وإلّا ظهر في الفيديو جمودٌ وتأخّرت الترجمة.
    clocked = re.search(r"const clock = \(\) => now\(\) - t0 - paused;", src)
    if not clocked or len(re.findall(r"now\(\) - t0", src)) != 1 or "paused += now() - at;" not in src:
        fails.append("[MEDIA-02/rec-clock] وقتٌ في المسجِّل لا يطرح ما وقف فيه التسجيل")
    ap = re.search(r"const \{([^}]*)\} = plan\.app;", src)
    if not ap or {x.strip() for x in ap.group(1).split(",")} != {"exe", "args", "folder", "ready", "add"}:
        fails.append("[MEDIA-02/rec-plan-app] المسجِّلُ يقرأ من plan.app غيرَ ما تكتبه الأداة")
    # حقولُ الخطّة: اسمٌ تغيّر في جانبٍ واحد يصير undefined في المسجِّل، و`sleep(NaN)` صفرٌ بلا رسالة.
    pl = gen.plan(gen.load_scenario(os.path.join(gen.SCENARIOS, "docs-search.json")), [1.0] * 4)
    for obj, have in (("plan", set(pl) | {"app"}), ("step", set(pl["steps"][0]))):
        used = set(re.findall(r"\b%s\.(?!json\b)(\w+)" % obj, src))   # لا «plan.json» في التعليقات
        if used != have:
            fails.append("[MEDIA-02/rec-plan-fields] المسجِّلُ يقرأ %s.%r، والأداةُ تكتب %r" % (obj, sorted(used), sorted(have)))
    kc = re.search(r"const \{([^}]*)\} = plan\.keycap;", src)
    kc_used = {x.strip() for x in kc.group(1).split(",")} if kc else set()
    if kc_used != set(pl["keycap"]):
        fails.append("[MEDIA-02/rec-plan-fields] المسجِّلُ يقرأ plan.keycap.%r، والأداةُ تكتب %r"
                     % (sorted(kc_used), sorted(pl["keycap"])))


_KEYCAP_PROBE = r"""
const fn = require("fs").readFileSync(0, "utf8");
const KEYCAP_JS = new Function(fn + "\nreturn KEYCAP_JS;")();
const byId = {};
let timers = [], raf = [], tid = 0;
function el(tag) {
  const cls = new Set();
  return { tag, attrs: {}, style: {}, kids: [],
    classList: { add: c => cls.add(c), remove: c => cls.delete(c), toggle: (c, f) => f ? cls.add(c) : cls.delete(c),
                 has: c => cls.has(c) },
    setAttribute(k, v) { this.attrs[k] = v; }, append(...c) { this.kids.push(...c); },
    appendChild(c) { this.kids.push(c); if (c.id) byId[c.id] = c; return c; },
    remove() { if (byId[this.id] === this) delete byId[this.id]; this.isConnected = false; },
    attachShadow(o) { this.shadowMode = o.mode; return el("#shadow"); } };
}
const document = { body: el("body"), documentElement: el("html"), createElement: el,
                   getElementById: id => byId[id] || null, addEventListener() {} };
document.activeElement = document.body;
document.body.getBoundingClientRect = () => ({ left: 0, top: 0, width: 1280, height: 800 });
const window = {};
require("vm").runInNewContext(KEYCAP_JS, { window, document, requestAnimationFrame: f => raf.push(f),
  setTimeout: (f, ms) => { timers.push([ms, f, ++tid]); return tid; },
  clearTimeout: id => { timers = timers.filter(t => t[2] !== id); } });
const frames = () => { for (let i = 0; i < 100 && raf.length; i++) raf.splice(0).forEach(f => f()); };
const run = each => timers.splice(0).sort((a, b) => a[0] - b[0]).forEach(t => { t[1](); if (each) each(); });
const look = h => ({ css: h ? h.style.cssText : "", hidden: h ? h.attrs["aria-hidden"] : null,
                     sheet: h && h.__root && h.__root.kids[0] ? h.__root.kids[0].textContent : "",
                     shadow: h ? h.shadowMode : null, inBody: document.body.kids.includes(h) });
const out = { defined: typeof window.__mihrabKeycap === "function" && typeof window.__mihrabRing === "function" };
if (out.defined) {
  out.drawn = window.__mihrabKeycap("↓", "السهم السفليّ", 400, 1600);
  frames();
  const host = byId["mihrab-keycap"], w = host && host.__w, cap = host && host.__cap;
  Object.assign(out, { cap: look(host), label: cap ? cap.textContent : null,
    name: host && host.__name ? host.__name.textContent : null,
    on: w ? w.classList.has("on") : false, arrow: cap ? cap.classList.has("arrow") : false,
    times: timers.map(t => t[0]).sort((a, b) => a - b), down: [] });
  run(() => out.down.push(w ? w.classList.has("down") : null));
  out.offAfter = w ? !w.classList.has("on") : false;
  // مفتاحان متتاليان: مؤقّتاتُ الأوّل تُلغى، فلا يُخفي إخفاؤه الثاني قبل وقته.
  window.__mihrabKeycap("↓", "السهم السفليّ", 400, 1600);
  window.__mihrabKeycap("Enter ↵", "مفتاح الإدخال", 400, 1600);
  frames();
  out.pendingAfterTwo = timers.map(t => t[0]).sort((a, b) => a - b);
  out.secondLabel = cap ? cap.textContent : null;
  timers = [];
  // صفحةٌ فتحها المفتاح (قبلَ الضغط سالب): ظاهرٌ من فوره، ولا ضغطَ ثانٍ، ويختفي بعد بقيّة مدّته.
  w.classList.remove("on");
  window.__mihrabKeycap("Enter ↵", "مفتاح الإدخال", -1, 800);
  out.reopened = { on: w.classList.has("on"), times: timers.map(t => t[0]), down: [] };
  run(() => out.reopened.down.push(w.classList.has("down")));
  // الحلقة: لا شيءَ حين البؤرةُ على الصفحة، وحول العنصر المركَّز، وتتبعه إن تمرّر، ثمّ تزول.
  out.ringOnBody = window.__mihrabRing();
  const field = el("input");
  let fieldTop = 50;
  field.getBoundingClientRect = () => ({ left: 100, top: fieldTop, width: 200, height: 40 });
  document.activeElement = field;
  out.ringed = window.__mihrabRing();
  const rh = byId["mihrab-keyring"];
  out.ring = look(rh);
  fieldTop = 20;
  frames();
  out.ringTop = rh ? rh.style.top : null;
  out.ringTimes = timers.map(t => t[0]);
  run();
  out.ringGone = !byId["mihrab-keyring"];
}
console.log(JSON.stringify(out));
"""


def keycap_page_cases(fails, node, src):
    """الزرُّ والحلقةُ كما يُحقَنان في الصفحة: ‏`KEYCAP_JS` يعرّفهما فعلًا، ويُرسمان في ظلٍّ مغلق لا يأخذ نقرةً ولا
    يقرؤه قارئُ الشاشة. الزرُّ أسفلَ الصفحة برمز المفتاح واسمِه تحته، يُضغط ثمّ يُرفع ثمّ يختفي في وقته، ومفتاحٌ بعده
    يلغي مؤقّتاتِه؛ وعلى صفحةٍ فتحها المفتاح يظهر بلا ضغطٍ ثانٍ. والحلقةُ حول ما في البؤرة وحدَه، تتبعه إن تمرّر، ثمّ
    تزول. يجري في ‏node بصفحةٍ مزيَّفة صغيرة، والإطاراتُ والمؤقّتاتُ تُدار باليد."""
    m = re.search(r"^function installKeycap\(\) \{\n.*?^\}\nconst KEYCAP_JS = [^\n]*\n", src, re.S | re.M)
    if not m:
        fails.append("[MEDIA-02/rec-keycap-page] لا `installKeycap` ثمّ `KEYCAP_JS` في المسجِّل")
        return
    r = subprocess.run([node, "-e", _KEYCAP_PROBE], input=m.group(0).encode("utf-8"), capture_output=True)
    try:
        got = json.loads(r.stdout.decode("utf-8"))
    except ValueError:
        fails.append("[MEDIA-02/rec-keycap-page] الزرُّ لا يُحقَن: %s" % r.stderr.decode("utf-8", "replace")[-300:])
        return

    def layer_ok(x, *more):
        css = (x or {}).get("css", "").replace(" ", "")
        return (x or {}).get("hidden") == "true" and x.get("shadow") == "closed" and x.get("inBody") \
            and all(k in css for k in ("pointer-events:none", "position:fixed") + more)

    want = {"defined": True, "drawn": True, "label": "↓", "name": "السهم السفليّ", "on": True, "arrow": True,
            "times": [400, 560, 2000], "down": [True, False, False], "offAfter": True,
            "pendingAfterTwo": [400, 560, 2000], "secondLabel": "Enter ↵",
            "reopened": {"on": True, "times": [800], "down": [False]}}
    bad = {k: got.get(k) for k, v in want.items() if got.get(k) != v}
    # ولوحٌ داكنٌ خلف الزرّ واسمِه: بلا خلفيّةٍ يذوب الزرُّ الفاتحُ في صفحةٍ فاتحة. القواعدُ التي موضوعُها اللوحُ
    # نفسُه (آخرُ مركّبٍ في المحدِّد فيه `.w`: ‏`.w` و`.w.on` و`:host .w` و`div.w`… لا `.w .k` الذي يلوّن الزرّ داخله)
    # تُجمع خلفيّاتُها بترتيبها، والداخليّةُ في `@media{…}` معها: الأولى في `.w{…}` لوحٌ ‏`rgba` قاتم، ولا خلفيّةَ
    # بعدها تبدّله (قاعدةٌ ثانيةٌ أو `.w.on{background}` أو `background-image` يُرسم فوقه).
    sheet = (got.get("cap") or {}).get("sheet", "")
    backs = []
    for sel, body in re.findall(r"([^{}]+)\{([^{}]*)\}", sheet):
        if any(re.search(r"\.w(?![\w-])", re.split(r"[\s>+~]+", part.strip())[-1]) for part in sel.split(",")):
            backs += [(sel.strip(), v.strip()) for v in re.findall(r"\bbackground(?:-color|-image)?\s*:([^;]*)", body)]
    plate = (backs[:1] and backs[0][0] == ".w" and re.fullmatch(
        r"rgba\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d*\.?\d+)(%?)\s*\)", backs[0][1])) or None
    alpha = (float(plate.group(4)) / (100 if plate.group(5) else 1)) if plate else 0
    if not (plate and len(backs) == 1 and max(map(int, plate.groups()[:3])) <= 40 and alpha >= 0.5):
        fails.append("[MEDIA-02/rec-keycap-plate] لا لوحَ داكنًا (‏‎rgba‎ قاتمٌ لا يقلّ عتامةً عن ‎.5‎) خلف الزرّ واسمِه، "
                     "أو قاعدةٌ `.w…` بعدها تبدّل خلفيّتَه: %r" % (backs, ))
    if bad or not layer_ok(got.get("cap"), "bottom:24px"):
        fails.append("[MEDIA-02/rec-keycap-page] الزرُّ في الصفحة غيرُ ما يُنتظر: %r (‏%r)" % (bad, got.get("cap")))
    ring_css = (got.get("ring") or {}).get("css", "").replace(" ", "")
    if not (got.get("ringOnBody") is False and got.get("ringed") is True and layer_ok(got.get("ring"))
            and "left:94px;top:44px;width:212px;height:52px" in ring_css and got.get("ringTop") == "14px"
            and got.get("ringTimes") == [950] and got.get("ringGone")):
        fails.append("[MEDIA-02/rec-keyring-page] الحلقةُ حول ما في البؤرة غيرُ ما يُنتظر: %r" % (
            {k: got.get(k) for k in ("ringOnBody", "ringed", "ring", "ringTop", "ringTimes", "ringGone")},))


_KEYCAP_NODE_PROBE = r"""
const code = require("fs").readFileSync(0, "utf8");
const log = [];
let t = 0;
const ctx = { JSON, Error, Promise, plan: { keycap: { lead: 0.4, show: 1.6 } }, recording: true, draw: true, fail: false,
  now: () => t,
  sleep: s => { log.push(["sleep", Math.round(s * 1000) / 1000]); t += Math.max(0, s); return Promise.resolve(); },
  evaluate: async e => { log.push(["eval", e]); if (ctx.fail) throw new Error("context destroyed"); return ctx.draw; } };
require("vm").runInNewContext(code + "\nthis.keycap = keycap; this.ring = ring; this.stats = () => [keysPressed, capsDrawn];", ctx);
const tick = async n => { for (let i = 0; i < n; i++) await new Promise(r => setImmediate(r)); };
const evals = re => log.filter(x => x[0] === "eval" && re.test(x[1]));
(async () => {
  const out = {};
  await ctx.keycap("↓", "السهم السفليّ");
  out.first = log.slice(0, 2);
  await tick(60);
  out.remaining = evals(/, -1, \d+\)/).map(x => +x[1].match(/, -1, (\d+)\)/)[1]);
  log.length = 0;
  await ctx.keycap("↓", "السهم السفليّ");
  const mark = log.length;
  await ctx.keycap("Enter ↵", "مفتاح الإدخال");
  await tick(60);
  out.staleAfter = log.slice(mark).filter(x => x[0] === "eval" && x[1].includes('"↓"')).length;
  log.length = 0;
  ctx.recording = false;
  await ctx.keycap("↓", "السهم السفليّ");
  ctx.ring();
  await tick(60);
  out.whenStopped = evals(/, -1, |__mihrabRing/).length;
  ctx.recording = true;
  log.length = 0;
  ctx.ring();
  await tick(20);
  out.ringLog = log.slice();
  out.stats = ctx.stats();
  ctx.draw = undefined;
  await ctx.keycap("↓", "السهم السفليّ");
  out.statsNoDraw = ctx.stats();
  ctx.fail = true;
  out.failThrew = await ctx.keycap("↓", "السهم السفليّ").then(() => false, () => true);
  ctx.fail = false;
  ctx.plan.keycap = { lead: 0.4, hold: 1.6 };
  out.badPlanThrew = await ctx.keycap("↓", "السهم السفليّ").then(() => false, () => true);
  ctx.recording = false;
  await tick(60);
  console.log(JSON.stringify(out));
})();
"""


def keycap_node_cases(fails, node, src):
    """‏`keycap()` و`ring()` في المسجِّل نفسِه بساعةٍ مزيّفة: الزرُّ بالملّي ثانية ثمّ انتظارُ الضغط، ومتابعتُه بعد الضغط
    ببقيّة مدّته، ومفتاحٌ بعده يُنهيها، وانتهاءُ التسجيل يوقفها ويوقف الحلقة، والحلقةُ بعد ‎0.06‎ ثانية؛ وزرٌّ لم يُرسم
    يُعدّ، وصفحةٌ تتبدّل تُعذَر، وتوقيتٌ ليس رقمًا يُسقط."""
    m = re.search(r"^let capGen = 0.*?^function ring\(\) \{\n.*?^\}\n", src, re.S | re.M)
    if not m:
        fails.append("[MEDIA-02/rec-keycap-node] لا `capGen` و`keycap` و`ring` في المسجِّل")
        return
    r = subprocess.run([node, "-e", _KEYCAP_NODE_PROBE], input=m.group(0).encode("utf-8"), capture_output=True)
    try:
        got = json.loads(r.stdout.decode("utf-8"))
    except ValueError:
        fails.append("[MEDIA-02/rec-keycap-node] المسبارُ لا يجري: %s" % r.stderr.decode("utf-8", "replace")[-300:])
        return
    first = got.get("first") or [[None, ""], [None, None]]
    rem = got.get("remaining") or []
    ok = {
        "first": first[0][0] == "eval" and first[0][1].endswith('"↓", "السهم السفليّ", 400, 1600)')
        and first[1] == ["sleep", 0.4],
        "follow": len(rem) >= 5 and all(0 < x < 1600 for x in rem) and rem == sorted(rem, reverse=True),
        "stale": got.get("staleAfter") == 0,
        "stopped": got.get("whenStopped") == 0,
        "ring": got.get("ringLog") == [["sleep", 0.06], ["eval", "window.__mihrabRing && window.__mihrabRing()"]],
        "counts": got.get("stats") == [4, 4] and got.get("statsNoDraw") == [5, 4],
        "page-excused": got.get("failThrew") is False,
        "bad-plan": got.get("badPlanThrew") is True,
    }
    bad = sorted(k for k, v in ok.items() if not v)
    if bad:
        fails.append("[MEDIA-02/rec-keycap-node] ‏keycap/ring في المسجِّل: %s — %r" % ("، ".join(bad), got))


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
        says = [st["say"] for st in s["steps"] if st["say"]]   # القطعةُ بلا كلامٍ لا سطرَ لها
        if cues != says:
            fails.append("[MEDIA-02/repo-sync] جملُ site/videos/%s.json غيرُ جمل ترجمته المنشورة — عُدِّل السيناريو "
                         "ولم يُولَّد الفيديو من جديد:\n      %r\n      %r" % (n, says, cues))
        spans = [(_secs(m.groups()[:4]), _secs(m.groups()[4:])) for m in _TIME.finditer(data.decode("utf-8"))]
        ok = spans and all(a < b for a, b in spans) and all(spans[i][1] <= spans[i + 1][0] for i in range(len(spans) - 1))
        if not ok or spans[-1][1] > videos[n]["duration"] + 0.05:
            fails.append("[MEDIA-02/repo-times] أوقاتُ ترجمة %s متداخلةٌ أو بعد نهاية الفيديو (‎%g‎): %r"
                         % (n, videos[n]["duration"], spans))
        # شفرةُ الصفحة هي شفرةُ الفيديو واللقطات: من عدّل إحداهما وحدَها تقول الصفحةُ غيرَ ما يُرى فيها.
        ready = "app" in s and os.path.join(gen.SCENARIOS, *s["app"]["folder"].split("/"), s["app"]["ready"])
        page = os.path.join(ROOT, "site", "content", n + ".md")
        if ready and os.path.isfile(page):
            with open(page, encoding="utf-8") as f, open(ready, encoding="utf-8") as g:
                body, code = f.read(), g.read().strip()
                shown = re.findall(r"^```%s\n(.*?)^```$" % os.path.splitext(ready)[1][1:], body, re.M | re.S)
                # صفحةٌ لا تعرض الشفرةَ لا تُقارَن؛ والتي تعرضها بلا اسم لغتها تظهر فيها من اليسار
                if (shown or code in body) and [x.strip() for x in shown] != [code]:
                    fails.append("[MEDIA-02/repo-code] شفرةُ site/content/%s.md غيرُ %s" % (n, os.path.basename(ready)))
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
        voice_cases(fails, d)
        browser_cases(fails, d)
        app_home_cases(fails, d)
    app_cases(fails)
    concat_cases(fails)
    silence_cases(fails)
    vtt_cases(fails)
    ffmpeg_cases(fails)
    recorder_cases(fails)
    n = repo_cases(fails)
    accepted = sum(1 for _, ok, _ in SCENARIO_CASES if ok)
    # السيناريو (ومعه عودةُ جمل كلِّ مقبولٍ منه) وتقطيعُ الفقرة وخطواتُها والـJSON المعطوب، والخطّةُ ٤،
    # و‏make() ‏٢٥، والصوتُ ٣٢ (‏SSML ٤، والقطعُ ٤، وAzure المعطوبُ ٩ والسليمُ عند الحدود وspeak، والـSDK ‏٣،
    # والنفَس، والاختيارُ ٨)،
    # والسكتةُ ١، والقائمةُ ٣، والترجمةُ ٢ و٣ للنسبة، وخيوطُ الصوت ٢ والترميزُ بأعلامه وأوّلِه وآخرِه،
    # والمتصفّحُ ٤، والمسجِّلُ ٨، والمستودعُ ٦ لكلّ سيناريو. ومحرابٌ ١٧ وفي ‏make() ‏٤، وقياسُ الصوت ١٠، وشفرةُ الصفحة ١، والمزجُ ١، و‏speak ‏١،
    # والثقةُ والمجلّدُ الثاني ومجلّدُ المستخدم ٨.
    total = (len(SCENARIO_CASES) + accepted + len(SPLIT_CASES) + 1 + 1 + 4 + 25 + 32 + 1 + 3 + 2 + 3 + 2
             + len(ENCODE_NEEDS) + 1 + 4 + 8 + 6 * n + 17 + 4 + 10 + 1 + 1 + 1 + 8)
    if fails:
        print("❌ %d حالةً خاطئة من %d:" % (len(fails), total))
        for f in fails:
            print("   · %s" % f)
        return 1
    print("╚══ ✅ %d حالةً كما يُتوقَّع (منها %d سيناريو في المستودع) ══╝" % (total, n))
    return 0


if __name__ == "__main__":
    sys.exit(main())
