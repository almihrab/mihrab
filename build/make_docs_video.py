#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يولّد فيديو التوثيق من سيناريو مكتوب: صوتٌ وتسجيلٌ وترجمةٌ وغلافٌ ومدخلٌ في القفل [MEDIA-02].

    python build/make_docs_video.py docs-search          # من site/videos/docs-search.json

السيناريو فقرةٌ تُقال (`narration`) فيها علاماتُ `{1}` و`{2}`… حيث يحدث شيءٌ في الصفحة، وأفعالُ كلِّ علامةٍ
في `at`؛ أو قائمةُ خطواتٍ لكلٍّ جملةٌ (`say`) وأفعال (`do`). والفقرةُ تُقسَم عند العلامات وأواخر الجمل قِطَعًا،
لكلّ قطعةٍ سطرُها في الترجمة، والتي تبدأ بعلامةٍ تبدأ معها أفعالُها. فالأداة:
  ١. تبني الموقعَ في مجلّدٍ مؤقّت وتتحقّق من الصفحة، قبل أن تطلب صوتًا.
  ٢. تولّد الصوت: ‏Azure Speech يقرأ الفقرةَ كلَّها مرّةً واحدة فيبقى الكلامُ متّصلًا، ويقول أين وقعت كلُّ قطعةٍ منه
     (‏`<bookmark>` في SSML) فيُقطَع عندها؛ وPiper (بلا مفتاح Azure) يقرأ كلَّ قطعةٍ وحدَها.
  ٣. تخدم الموقعَ محلّيًّا وتسجّل الصفحةَ بمتصفّحٍ خفيّ (‏build/lib/record_page.mjs): كلُّ قطعةٍ تدوم ما دام
     كلامُها أو أفعالُها، أيُّهما أطول.
  ٤. تجمع بـffmpeg الإطاراتِ والقطعَ كلًّا في موضعها من التسجيل: H.264 وAAC وfaststart.
  ٥. تكتب `site/assets/video/<الاسم>.vtt` من القطع نفسِها بأوقاتها، والغلافَ من الفيديو عند `poster`.
  ٦. تسجّله في القفل وتنسخه إلى المخبأ (‏`fetch_docs_media.py --add`)، ثمّ يبقى رفعُه إلى الإصدار.

فالجملةُ تُكتب مرّةً واحدة: منها الصوتُ والترجمةُ ونصُّ الفيديو تحت المشغّل. وإن احتاج الصوتُ تشكيلًا أكملَ ممّا
يُقرأ تحت الفيديو ففي `speak`: الكلماتُ نفسُها بتشكيلها كلِّه.

وسيناريو فيه `app` بدلَ `page` يسجّل محرابًا نفسَه لا صفحةً: بلا بناءٍ للموقع ولا متصفّح، بنسخةٍ من محراب يسمّيها
‏`--app` (أو MIHRAB_APP)، ومجلّدِ امتداداته `--app-extensions` (أو MIHRAB_APP_EXTENSIONS)، وملفِّ تعريفٍ جديد.

والأدواتُ من البيئة أو الأعلام:
  ‏MIHRAB_AZURE_SPEECH_KEY وMIHRAB_AZURE_SPEECH_REGION (ومعهما MIHRAB_AZURE_VOICE اختيارًا)، أو
  ‏MIHRAB_PIPER (أمرُ piper) وMIHRAB_PIPER_VOICE (ملفُّ النموذج ‎.onnx‎)؛ وMIHRAB_FFMPEG، وMIHRAB_BROWSER.
"""
import argparse
import array
import http.server
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import wave
from xml.sax.saxutils import escape as _xml

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SCENARIOS = os.path.join(ROOT, "site", "videos")
VIDEO_DIR = os.path.join(ROOT, "site", "assets", "video")
RECORDER = os.path.join(HERE, "lib", "record_page.mjs")
_NAME = re.compile(r"^[a-z0-9][a-z0-9-]*$")

LEAD = 0.6     # ثانيةٌ قبل أوّل خطوة: الصفحةُ كما هي قبل أن يتغيّر شيء
GAP = 0.5      # بعد كلّ جملة: نفَسٌ قبل التي تليها
TAIL = 1.2     # بعد آخر خطوة: النتيجةُ تُرى قبل أن ينتهي
# زرُّ المفتاح على الشاشة (‏record_page.mjs): يظهر قبل الضغط بـ`lead` فيُرى وهو يُضغط، ويبقى بعده `show`.
KEYCAP = {"lead": 0.4, "show": 1.6}
FPS = 30
# رخصةُ ClArTTS ‏(CC BY 4.0) تطلب المصدرَ ورابطَ الرخصة، والمولِّدُ يجعل `[نص](https://…)` رابطًا.
VOICE_NOTE = ("الصوت: مولَّدٌ آليًّا بـPiper، نموذجُ ar_JO-clartts المدرَّب على [ClArTTS](https://arxiv.org/abs/2303.00069) "
              "(‏[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/))، لا صوتُ إنسانٍ يقرأ.")
AZURE_VOICE = "ar-SA-HamedNeural"
AZURE_NOTE = ("الصوت: مولَّدٌ آليًّا بخدمة [Azure Speech](https://learn.microsoft.com/azure/ai-services/speech-service/) "
              "من Microsoft (‏%s)، لا صوتُ إنسانٍ يقرأ.")

_ACTIONS = {"focus": str, "click": str, "type": str, "key": str, "wait": (int, float)}
# أفعالُ محراب نفسِه: الفأرةُ على عنصر (‏point) وضغطُه (‏tap)، واختصارٌ يُرى اسمُه (‏press)، وفتحُ مجلّد السيناريو (‏open).
_APP_ACTIONS = {"point": {"text"}, "tap": {"text"}, "press": {"name"}, "open": set()}
_CHORD = re.compile(r"^(?:(?:Ctrl|Shift|Alt)\+)+[A-Z`,]$")
_KEYS = ("Enter", "ArrowDown", "ArrowUp", "Escape", "Tab", "/")   # وهي `KEYS` في record_page.mjs
_SAY = re.compile(r"^[^\s<>&]+(?: [^\s<>&]+)*$")   # كلماتٌ بينها مسافةٌ واحدة
_MARK = re.compile(r"\{(\d+)\}")
_ENDS = ".؟!?…"   # آخرُ الجملة: عنده يبدأ سطرٌ جديدٌ في الترجمة، وبعده نفَسٌ في صوت Piper
_CLOSE = "»)]"    # إغلاقٌ بعد آخر الجملة لا يقطعها عنه: «انتهى.» آخرُ جملة
_PUNCT = _ENDS + "،؛:,;" + _CLOSE   # ما يُنقل قبله العلامة: ترقيمٌ أو إغلاقٌ يختم ما قبلها؛ لا `"` و`'`: يفتحان أيضًا
_END = re.compile(r"[%s][%s]*$" % (re.escape(_ENDS), re.escape(_CLOSE)))
CAPTION_MAX = 80   # حروفُ سطر الترجمة: سطران على الهاتف
FADE = 0.01        # ثانية: خفوتُ طرفَي كلِّ قطعة صوت
SILENT = 327       # ‏|عيّنة| ‏16 بت دونها صمت (‎1%‎ من المدى)


def _bare(w):
    """الكلمةُ بلا تشكيل."""
    return re.sub("[\u064b-\u0652\u0670]", "", w)


def _ends(say):
    """القطعةُ آخرُ جملة: ترقيمُ نهايةٍ، وبعده إغلاقٌ إن كان (‏«…انتهى.»)."""
    return bool(_END.search(say))


def _num(v):
    return type(v) in (int, float)


def load_scenario(path):
    """السيناريو بعد التحقّق منه كلِّه، أو SystemExit برسالةٍ تسمّي الخطأ — قبل أن يُولَّد صوتٌ أو يُفتح متصفّح."""
    try:
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
    except ValueError:   # قرصٌ غيرُ قرص المستودع على ويندوز
        rel = path
    try:
        with open(path, encoding="utf-8") as f:
            s = json.load(f)
    except (OSError, ValueError) as err:
        raise SystemExit("❌ %s: لا يُقرأ سيناريو: %s" % (rel, err))

    def bad(what):
        raise SystemExit("❌ %s: %s" % (rel, what))

    if not isinstance(s, dict):
        bad("السيناريو كائنُ JSON")
    extra = set(s) - {"_comment", "page", "start", "viewport", "scale", "theme", "poster", "steps", "narration", "at", "app", "speak"}
    if extra:
        bad("مفاتيحُ مجهولة: %s" % "، ".join(sorted(extra)))
    app = s.get("app")
    if ("app" in s) == ("page" in s) or ("app" in s and "start" in s):
        bad("السيناريو إمّا صفحةٌ في الموقع (‏page) وإمّا محرابٌ نفسُه (‏app)، و‏start للصفحة وحدَها")
    if app is not None:
        if not (isinstance(app, dict) and {"folder", "ready"} <= set(app) <= {"folder", "ready", "add", "trust", "settings"}
                and all(isinstance(app.get(k, "س"), str) and app.get(k, "س") for k in ("folder", "ready", "add"))
                and app.get("trust", True) is True and isinstance(app.get("settings", {}), dict)):
            bad("‏app: ‏{\"folder\": مجلّدٌ بجوار السيناريو، \"ready\": ملفٌّ فيه، \"add\": مجلّدٌ ثانٍ، \"trust\": true، "
                "\"settings\": إعدادات}")
        folder = os.path.join(os.path.dirname(path), *app["folder"].split("/"))
        if ".." in app["folder"].split("/") or not os.path.isfile(os.path.join(folder, app["ready"])):
            bad("‏app: لا ملفَّ «%s» في «%s»" % (app["ready"], app["folder"]))
        # الاسمان يختلفان: يُنسخان متجاورين، ويُعرف الثاني في المستكشف باسمه
        if "add" in app:
            second = app["add"].rstrip("/").split("/")
            if {"..", ".", ""} & set(second) or not os.path.isdir(os.path.join(os.path.dirname(path), *second)) or \
                    second[-1] == app["folder"].rstrip("/").split("/")[-1]:
                bad("‏app: ‏add مجلّدٌ ثانٍ بجوار السيناريو باسمٍ غيرِ اسم الأوّل: «%s»" % app["add"])
    page = s.get("page", "app/" if app else None)
    # بلا نقطة: لا `..` يخرج من الموقع، ولا مضيفٌ ولا امتداد
    if not (isinstance(page, str) and re.match(r"^[a-z0-9][a-z0-9/_-]*/$", page)):
        bad("‏page مسارُ صفحةٍ في الموقع بشرطةٍ في آخره، مثل \"docs/\"")
    if "start" in s and not (isinstance(s["start"], str) and s["start"].strip()):
        bad("‏start مُحدِّدُ CSS لعنصرٍ يُمرَّر إليه قبل أن يبدأ التسجيل")
    vp = s.get("viewport")
    # نافذةُ سطح مكتبٍ كاملة: الموقعُ بتخطيطه الذي يراه المستخدم، لا نافذةٌ ضيّقةٌ مكبَّرة بتخطيط الهاتف.
    if not (isinstance(vp, list) and len(vp) == 2 and all(type(x) is int for x in vp)
            and 1280 <= vp[0] <= 1920 and 720 <= vp[1] <= 1200):
        bad("‏viewport نافذةُ سطح مكتب: عرضٌ صحيحٌ بين ‎1280‎ و‎1920‎ وارتفاعٌ بين ‎720‎ و‎1200‎، مثل [1280, 800]")
    sc = s.get("scale")
    if not (_num(sc) and sc >= 1):
        bad("‏scale تكبيرٌ من ‎1‎ فصاعدًا، وسقفُه أبعادُ ‎4K‎ تحته")
    w, h = round(vp[0] * sc), round(vp[1] * sc)
    # ‏‎4K‎ أقصى: فوقه لا يفكّه عتادُ أغلب المتصفّحات، ولا يسعه مستوى H.264 ‏5.2.
    if w > 3840 or h > 2400:
        bad("‏viewport × scale أكبرُ من ‎3840×2400‎ (‏‎%gx%g‎): صغّر scale" % (vp[0] * sc, vp[1] * sc))
    if w % 2 or h % 2 or abs(w - vp[0] * sc) > 1e-9 or abs(h - vp[1] * sc) > 1e-9:
        bad("‏viewport × scale أبعادٌ صحيحةٌ زوجيّة (‏H.264)، وهي هنا ‎%gx%g‎" % (vp[0] * sc, vp[1] * sc))
    if s.get("theme") not in ("dark", "light"):
        bad("‏theme ‏\"dark\" أو \"light\"")
    if ("steps" in s) == ("narration" in s) or ("at" in s and "narration" not in s):
        bad("السيناريو إمّا فقرةٌ (‏narration ومعها at) وإمّا خطوات (‏steps)، لا الاثنان ولا لا شيء")

    def actions(where, do):
        if not isinstance(do, list):
            bad("%s: الأفعالُ قائمة" % where)
        for a in do:
            keys = set(a) if isinstance(a, dict) else set()
            known = dict(_ACTIONS, **{k: str for k in _APP_ACTIONS}) if app else _ACTIONS
            main = keys & set(known)
            with_ = {"every"} if main == {"type"} else _APP_ACTIONS.get(next(iter(main), None), set()) if app else set()
            if len(main) != 1 or keys - main - with_:
                bad("%s: فعلٌ واحدٌ من %s في كلّ عنصر: %s"
                    % (where, "، ".join(known), json.dumps(a, ensure_ascii=False)))
            k = main.pop()
            v = a[k]
            ok = (_num(v) and 0 < v <= 30) if k == "wait" else (isinstance(v, str) and v)
            if k == "key":
                ok = v in _KEYS
            if k == "press":
                ok = ok and bool(_CHORD.match(v)) and isinstance(a.get("name"), str) and bool(a["name"])
            if k == "open":
                ok = v == "folder" or v == "add" and "add" in app
            if "text" in a:
                ok = ok and isinstance(a["text"], str) and bool(a["text"])
            if k == "type" and "every" in a:
                ok = ok and _num(a["every"]) and 0 < a["every"] <= 2
            if not ok:
                bad("%s: قيمةُ «%s» لا تصلح: %s" % (where, k, json.dumps(a, ensure_ascii=False)))

    if "narration" in s:
        text, at = s["narration"], s.get("at")
        if not (isinstance(text, str) and text.strip()):
            bad("‏narration فقرةُ التعليق نصًّا")
        nums = [int(m) for m in _MARK.findall(text)]
        if nums != list(range(1, len(nums) + 1)):
            bad("علاماتُ narration ‏{1} ثمّ {2}… بترتيبها، كلٌّ مرّةً واحدة: %s" % nums)
        if not (isinstance(at, dict) and set(at) == {str(n) for n in nums}):
            bad("‏at أفعالُ كلِّ علامةٍ في narration، بمفاتيحها \"1\" و\"2\"… لا أكثر ولا أقلّ")
        for k in sorted(at, key=int):
            actions("العلامة {%s}" % k, at[k])
        if re.search(r"[{}]", _MARK.sub("", text)):
            bad("‏narration: ‏`{` أو `}` ليست علامةً ‏{رقم}")
        # علامةٌ بين حرفين تشقّ الكلمة: ‏Piper ينطق نصفَيها، وAzure يقرؤهما كلمتين
        if re.search(r"[\w\u064B-\u0652](?:\{\d+\})+\w", text):
            bad("‏narration: علامةٌ في وسط كلمة — ضعها بين كلمتين")
        steps = []
        for say, mark in split_narration(text):
            # كلُّ قطعةٍ سطرٌ في الترجمة كما هي (انظر `say` في الخطوات أدناه). والفارغةُ علامةٌ في آخر الفقرة
            # أو علامتان متجاورتان: أفعالٌ بلا كلام.
            if say and not _SAY.match(say):
                bad("‏narration: «%s» — سطرٌ واحد، بلا `<` ولا `>` ولا `&` ولا مسافتين متتاليتين" % say)
            if say and not re.search(r"\w", say):
                bad("‏narration: «%s» قطعةٌ بلا كلمة: ترقيمٌ يتيمٌ يُنطق ويُكتب سطرًا وحدَه" % say)
            steps.append({"say": say, "do": at[str(mark)] if mark else [], "flow": True})
        # ‏speak: الفقرةُ نفسُها بتشكيلٍ كاملٍ للصوت (الإعرابُ يُسمع)، والترجمةُ من narration كما يقرؤها الناس.
        if "speak" in s:
            spoken = s["speak"].split() if isinstance(s["speak"], str) and _SAY.match(s["speak"]) else []
            words = [w for st in steps for w in st["say"].split()]
            if [_bare(w) for w in spoken] != [_bare(w) for w in words]:
                bad("‏speak حروفُ narration نفسُها كلمةً كلمة، بلا علامات، ولا يختلفان إلّا بالتشكيل")
            for st in steps:
                n = len(st["say"].split())
                st["speak"], spoken = " ".join(spoken[:n]), spoken[n:]
        if not any(st["say"] for st in steps):
            bad("‏narration بلا كلام: علاماتٌ وحدَها")
        s["steps"] = steps
    else:
        if "speak" in s:
            bad("‏speak مع narration؛ وفي steps لكلّ خطوةٍ speak")
        steps = s.get("steps")
        if not (isinstance(steps, list) and steps):
            bad("‏steps قائمةُ خطواتٍ لا تخلو")
        for n, st in enumerate(steps, 1):
            if not isinstance(st, dict) or set(st) - {"say", "speak", "do"}:
                bad("الخطوة %d: ‏{\"say\": جملة، \"speak\": نطقُها إن خالف، \"do\": [أفعال]} لا غير" % n)
            say = st.get("say")
            # الجملةُ تُكتب في الترجمة كما هي، ويقرؤها المولِّدُ منها كما هي: فلا ما يغيّره الطريق
            # (‏`<` و`&` وسمٌ وكيانٌ في WebVTT، و`>` يكتب `-->` توقيتًا زائفًا، وفاصلُ سطرٍ يقطع الجملة،
            # ومسافتان تُضمّان).
            if not (isinstance(say, str) and _SAY.match(say)):
                bad("الخطوة %d: ‏say جملةٌ في سطرٍ واحد، بلا `<` ولا `>` ولا `&` ولا مسافتين متتاليتين" % n)
            if "speak" in st and not (isinstance(st["speak"], str) and _SAY.match(st["speak"])):
                bad("الخطوة %d: ‏speak نطقُ الجملة في سطرٍ واحد" % n)
            actions("الخطوة %d" % n, st.get("do", []))
            st.setdefault("do", [])
    opens = [a["open"] for st in s["steps"] for a in st["do"] if "open" in a]
    if "add" in opens and "folder" not in opens[:opens.index("add")]:
        bad("‏open: المجلّدُ الثاني (‏add) يُضاف بعد أن يُفتح الأوّل (‏folder)")
    poster = s.get("poster")
    if not (_num(poster) and poster >= 0):
        bad("‏poster ثانيةُ الغلاف في الفيديو")
    s.setdefault("_comment", "")
    return s


def split_narration(text):
    """الفقرةُ قِطَعًا: ‏[(النص، رقمُ العلامة التي تبدأ بها أو None)]. تُقطَع عند كلّ علامةٍ وبعد كلّ آخرِ جملة،
    والقطعةُ الأطولُ من CAPTION_MAX عند فاصلتها الأقربِ إلى وسطها: سطرُ ترجمةٍ لا يغطّي الصفحة.
    وعلاماتٌ قبل ترقيمٍ أو إغلاقٍ تُنقل بعده (‏«عنه{2}.» ⇐ «عنه.{2}»، و«الطرفية{1}»» ⇐ «الطرفية»{1}»):
    الترقيمُ لآخر قطعته، والحدثُ بعد أن يُقال."""
    text = re.sub(r"\s*((?:\{\d+\})+)([%s]+)" % re.escape(_PUNCT), r"\2\1", text.strip())
    out, buf, mark = [], "", None
    for tok in re.split(r"(\{\d+\})", text):
        m = _MARK.fullmatch(tok)
        if m:
            if buf.strip() or mark is not None:
                out.append((buf.strip(), mark))
            buf, mark = "", int(m.group(1))
            continue
        parts = re.sub(r"([%s][%s]*)\s+" % (re.escape(_ENDS), re.escape(_CLOSE)), "\\1\0", tok).split("\0")
        for i, p in enumerate(parts):
            if i:
                if buf.strip() or mark is not None:
                    out.append((buf.strip(), mark))
                buf, mark = "", None
            buf += p
    if buf.strip() or mark is not None:
        out.append((buf.strip(), mark))
    return [q for say, mark in out for q in _split_long(say, mark)]


def _split_long(say, mark):
    """قطعةٌ أطولُ من CAPTION_MAX تُقسَم عند الفاصلة الأقربِ إلى وسطها، والعلامةُ للنصف الأوّل.
    ولا تنقطع جملةٌ عند Azure: علامةٌ بين القطعتين في الطلب نفسِه."""
    if len(say) <= CAPTION_MAX:
        return [(say, mark)]
    cuts = [m.end() for m in re.finditer(r"[،,؛;] ", say)
            if re.search(r"\w", say[:m.start()]) and re.search(r"\w", say[m.end():])]
    if not cuts:
        return [(say, mark)]
    at = min(cuts, key=lambda i: abs(i - len(say) / 2))
    return _split_long(say[:at].strip(), mark) + _split_long(say[at:].strip(), None)


def plan(s, durations, gaps=None):
    """ما يُعطى للمسجِّل: السيناريو، ولكلّ خطوةٍ أقلُّ مدّةٍ لها = طولُ جملتها والنفَسُ بعدها (‏GAP إلّا أن يُعطى)."""
    gaps = [GAP] * len(durations) if gaps is None else gaps
    return {"viewport": s["viewport"], "scale": s["scale"], "theme": s["theme"], "start": s.get("start"),
            "lead": LEAD, "tail": TAIL, "keycap": dict(KEYCAP),
            "steps": [{"do": st["do"], "hold": round(d + g, 3)} for st, d, g in zip(s["steps"], durations, gaps)]}


def concat_list(timeline, frame_dir):
    """قائمةُ ffmpeg concat: كلُّ إطارٍ يدوم إلى أن يصل الذي بعده، والأخيرُ إلى نهاية التسجيل.
    والأوّلُ من الصفر: ما قبل أوّل إطارٍ واصلٍ هو الصفحةُ نفسُها."""
    fr = timeline["frames"]
    out = []
    for i, f in enumerate(fr):
        start = 0.0 if i == 0 else f["t"]
        end = fr[i + 1]["t"] if i + 1 < len(fr) else timeline["end"]
        out.append("file %s\nduration %.3f" % (_quote(frame_dir, f["file"]), max(0.001, end - start)))
    # المُفكِّك يُهمل مدّةَ الإطار الأخير إن لم يتكرّر
    out.append("file %s" % _quote(frame_dir, fr[-1]["file"]))
    return "\n".join(out) + "\n"


def _quote(d, f):
    """مسارٌ في قائمة concat بين علامتَي اقتباس. و`'` فيه (‏`O'Neil` في TEMP، أو `--keep`) تُغلق الاقتباسَ
    ثمّ تُهرَّب ثمّ تفتحه من جديد، كما تفهمها ffmpeg."""
    return "'%s'" % os.path.join(d, f).replace("\\", "/").replace("'", "'\\''")


def _ts(t):
    ms = int(round(t * 1000))
    return "%02d:%02d:%02d.%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def vtt(says, marks, end, note=VOICE_NOTE):
    """الترجمةُ من الجمل نفسِها: كلُّ جملةٍ من بداية خطوتها إلى بداية التي تليها، والأخيرةُ إلى النهاية.
    و`NOTE الصوت:` لا يعرضه المشغّل، ويُكتب تحت نصّ الفيديو في الصفحة نسبةً للصوت."""
    parts = ["WEBVTT", "NOTE " + note] if note else ["WEBVTT"]
    for i, say in enumerate(says):
        if not say.strip():   # قطعةٌ بلا كلام (علامةٌ في آخر الفقرة): أفعالٌ لا سطر
            continue
        stop = marks[i + 1] if i + 1 < len(marks) else end
        parts.append("%s --> %s\n%s" % (_ts(marks[i]), _ts(stop), say.strip()))
    return "\n\n".join(parts) + "\n"


def audio_filter(marks, n_video_inputs=1, durs=None):
    """كلُّ جملةٍ في موضع خطوتها (‏adelay بالمللي ثانية)، ثمّ تُمزج بلا تطبيعٍ يخفض صوتَها.
    ومع durs يُخفَت طرفا كلِّ قطعةٍ ‎10ms‎: قطعُ Azure في وسط الكلام لا يقع على صفرٍ فيُسمع نقرة."""
    chains, labels = [], []
    for i, t in enumerate(marks):
        ms = int(round(t * 1000))
        fade = ("afade=t=in:d=%g,afade=t=out:st=%.3f:d=%g," % (FADE, max(0.0, durs[i] - FADE), FADE)) if durs else ""
        chains.append("[%d:a]%sadelay=%d|%d[a%d]" % (i + n_video_inputs, fade, ms, ms, i))
        labels.append("[a%d]" % i)
    chains.append("%samix=inputs=%d:normalize=0:dropout_transition=0,apad[aout]" % ("".join(labels), len(marks)))
    return ";".join(chains)


def mix_args(ffmpeg, wavs, marks, end, out, durs=None):
    """قطعُ الكلام كلُّها في ملفّ صوتٍ واحدٍ بطول الفيديو، كلٌّ في موضعها."""
    args = [ffmpeg, "-y", "-loglevel", "error"]
    for p in wavs:
        args += ["-i", p]
    return args + ["-filter_complex", audio_filter(marks, 0, durs), "-map", "[aout]", "-t", "%.3f" % end,
                   "-c:a", "pcm_s16le", out]


def encode_args(ffmpeg, list_path, wavs, marks, end, w, h, out, durs=None):
    vf = "[0:v]scale=%d:%d:flags=lanczos,fps=%d,format=yuv420p[v]" % (w, h, FPS)
    args = [ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", list_path]
    for p in wavs:
        args += ["-i", p]
    return args + ["-filter_complex", vf + ";" + audio_filter(marks, durs=durs),
                   "-map", "[v]", "-map", "[aout]", "-t", "%.3f" % end,
                   "-c:v", "libx264", "-preset", "veryslow", "-crf", "30",
                   "-c:a", "aac", "-b:a", "64k", "-ac", "1",
                   "-movflags", "+faststart", out]


# ── ما يلمس الأدوات والشبكة ──

def _run(args, what, timeout=600, **kw):
    try:
        r = subprocess.run(args, capture_output=True, timeout=timeout, **kw)
    except OSError as err:
        raise SystemExit("❌ %s: لا يعمل «%s»: %s" % (what, args[0], err))
    except subprocess.TimeoutExpired:
        raise SystemExit("❌ %s لم ينتهِ في ‎%d‎ ثانية — عالقٌ؟ (‏--keep يُبقي ما كُتب للمراجعة)" % (what, timeout))
    if r.returncode:
        tail = (r.stderr or b"").decode("utf-8", "replace").strip().splitlines()[-8:]
        raise SystemExit("❌ %s فشل (‎%d‎):\n   %s" % (what, r.returncode, "\n   ".join(tail)))
    return r


def wav_seconds(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def _samples(path):
    """عيّناتُ WAV ‏16 بت: ‏(العيّنات، كم منها في الثانية)."""
    with wave.open(path, "rb") as w:
        data, per = array.array("h", w.readframes(w.getnframes())), w.getframerate() * w.getnchannels()
    if sys.byteorder == "big":
        data.byteswap()
    return data, per


def mute_piece(path, pieces):
    """رقمُ أوّل قطعةٍ (ملفُّها، موضعُها) لا يُسمع آخرُ كلامها في موضعه من `path`، أو None. الصمتُ يملأ مكانَ ما سقط في
    المزج، فطولُ الملفّ كاملٌ ولا يقوله. ونصفُ الثانية قبل آخر الكلام سعةٌ للخفوت عند القطع."""
    data, per = _samples(path)
    for i, (piece, t) in enumerate(pieces):
        own, own_per = _samples(piece)
        last = next((k for k in range(len(own) - 1, -1, -1) if abs(own[k]) > SILENT), None)
        if last is None:
            continue
        end = min(t + last / float(own_per), len(data) / float(per))
        # نصفُ العتبة: الترميزُ يُخفت آخرَ الكلام قليلًا، ورفضُ فيديو سليمٍ يأتي بعد دفع ثمن الصوت
        if not any(abs(x) > SILENT // 2 for x in data[int(max(t, end - 0.5) * per):int(end * per)]):
            return i
    return None


def synth(piper, voice, text, out):
    _run(piper + ["-m", voice, "-f", out], "Piper", input=text.encode("utf-8"))
    return wav_seconds(out)


class Piper:
    """كلُّ قطعةٍ تُقرأ وحدَها. ونفَسٌ بعد آخر الجملة فقط: في وسطها (علامةٌ قبل «فينتقل») يُكمل الكلام."""

    def __init__(self, cmd, model):
        self.cmd, self.model = cmd, model
        self.note = VOICE_NOTE

    def speak(self, steps, work):
        out = []
        for i, st in enumerate(steps):
            text = st.get("speak", st["say"])
            if not text:
                out.append((None, 0.0))
                continue
            p = os.path.join(work, "say%02d.wav" % i)
            out.append((p, synth(self.cmd, self.model, text, p)))
        return out

    def gaps(self, steps):
        return [GAP if not st.get("flow") or _ends(st["say"]) else 0.0 for st in steps]


def ssml(texts, voice):
    """النصُّ كلُّه في طلبٍ واحد، و`<bookmark mark="bN"/>` قبل القطعة N: ‏Azure يقول أين وقعت من الصوت."""
    body = "".join(('<bookmark mark="b%d"/>' % i if i else "") + _xml(t) + " " for i, t in enumerate(texts))
    return ('<speak version="1.0" xmlns="http://www.w3.org/2001/10/synthesis" xml:lang="ar-SA">'
            '<voice name="%s">%s</voice></speak>' % (_xml(voice), body.strip()))


def cut_wav(data, offsets, work):
    """يقطع صوتَ Azure (‏WAV) عند مواضع العلامات بالثواني: قطعةٌ لكلّ ما بين علامتين، والأولى من الصفر.
    والصمتُ في أوّل قطعةٍ يُترك لآخر التي قبلها: علامةٌ بعد آخر الجملة تقع قبل وقفتها أو بعدها، والقطعةُ
    تبدأ بكلامها فيبدأ حدثُها معه، كما يعد التوثيق."""
    import io
    with wave.open(io.BytesIO(data), "rb") as w:
        params, rate = w.getparams(), w.getframerate()
        frames = w.readframes(w.getnframes())
    width = params.sampwidth * params.nchannels
    total = len(frames) // width
    cuts = [0] + [min(total, max(0, int(round(t * rate)))) for t in offsets] + [total]
    if params.sampwidth == 2:   # ‏PCM ‏16 بت: صيغةُ Azure هنا
        s = array.array("h")
        s.frombytes(frames[:total * width])
        if sys.byteorder == "big":
            s.byteswap()
        ch = params.nchannels
        for k in range(1, len(cuts) - 1):
            c, stop = cuts[k], max(cuts[k], cuts[k + 1])
            while c < stop and all(abs(s[c * ch + j]) <= SILENT for j in range(ch)):
                c += 1
            cuts[k] = c
    out = []
    for i in range(len(cuts) - 1):
        a, b = cuts[i], max(cuts[i], cuts[i + 1])
        if b == a:
            out.append((None, 0.0))
            continue
        p = os.path.join(work, "say%02d.wav" % i)
        with wave.open(p, "wb") as o:
            o.setparams(params)
            o.writeframes(frames[a * width:b * width])
        out.append((p, (b - a) / float(rate)))
    return out


def _azure_speak(key, region, doc):
    """‏(WAV، {علامة: ثانية}) من Azure Speech. ‏SDK لا REST: ‏REST لا يُرجع مواضعَ `<bookmark>`."""
    try:
        import azure.cognitiveservices.speech as sdk
    except ImportError:
        raise SystemExit("❌ ‏Azure Speech يحتاج ‏`pip install azure-cognitiveservices-speech`")
    cfg = sdk.SpeechConfig(subscription=key, region=region)
    cfg.set_speech_synthesis_output_format(sdk.SpeechSynthesisOutputFormat.Riff24Khz16BitMonoPcm)
    syn = sdk.SpeechSynthesizer(speech_config=cfg, audio_config=None)
    marks = {}
    syn.bookmark_reached.connect(lambda e: marks.__setitem__(e.text, e.audio_offset / 1e7))   # بوحدة ‎100ns‎
    r = syn.speak_ssml_async(doc).get()
    if r.reason != sdk.ResultReason.SynthesizingAudioCompleted:
        d = getattr(r, "cancellation_details", None)
        raise SystemExit("❌ ‏Azure Speech: %s %s\n   تحقّق من المفتاح والمنطقة (مثل `westeurope`)، "
                         "أو ولِّد بـPiper: ‏`--tts piper`" % (r.reason, getattr(d, "error_details", "") or ""))
    dur = getattr(r, "audio_duration", None)
    return r.audio_data, marks, dur.total_seconds() if dur is not None else None


class Azure:
    """الفقرةُ كلُّها في طلبٍ واحد فيبقى الكلامُ متّصلًا، ثمّ تُقطَع عند العلامات. ولا نفَسَ يُضاف بين قطع الفقرة:
    الوقفاتُ في الصوت؛ وخطواتُ `steps` جملٌ منفصلةٌ فبينها نفَس."""

    def __init__(self, key, region, voice=AZURE_VOICE):
        self.key, self.region, self.voice = key, region, voice
        self.note = AZURE_NOTE % voice

    def speak(self, steps, work):
        import io
        texts = [st.get("speak", st["say"]) for st in steps]
        data, marks, dur = _azure_speak(self.key, self.region, ssml(texts, self.voice))
        want = ["b%d" % i for i in range(1, len(texts))]
        missing = [m for m in want if m not in marks]
        if missing:
            raise SystemExit("❌ ‏Azure Speech لم يُبلغ عن موضع القطع قبل %s — أعد المحاولة، فإن تكرّر "
                             "فولِّد بـPiper: ‏`--tts piper`"
                             % "، ".join("«%s»" % texts[int(m[1:])] for m in missing))
        # ما يُقطَع يُتحقَّق منه قبلُ: صوتٌ رأسُه يقول غيرَ طوله، أو علامةٌ بعد آخره أو قبل سابقتها،
        # تُخرج قطعًا صامتةً أو مكرَّرةً بلا خطأ.
        try:
            with wave.open(io.BytesIO(data), "rb") as w:
                secs = w.getnframes() / float(w.getframerate())
        except (wave.Error, EOFError) as err:
            raise SystemExit("❌ ‏Azure Speech: الصوتُ ليس WAV: %s" % err)
        if dur is not None and abs(secs - dur) > 0.1:
            raise SystemExit("❌ ‏Azure Speech: طولُ الصوت ‎%.2f‎ ثانية والخدمةُ تقول ‎%.2f‎" % (secs, dur))
        offsets = [marks[m] for m in want]
        if offsets != sorted(offsets) or any(t < 0 or t > secs + 0.05 for t in offsets):
            raise SystemExit("❌ ‏Azure Speech: مواضعُ القطع خارجَ الصوت (‎%.2f‎ ثانية) أو بغير ترتيبها: %s "
                             "— أعد المحاولة، فإن تكرّر فولِّد بـPiper: ‏`--tts piper`"
                             % (secs, ", ".join("%.2f" % t for t in offsets)))
        out = cut_wav(data, offsets, work)
        mute = [t for t, (p, _) in zip(texts, out) if t and not p]
        if mute:
            raise SystemExit("❌ ‏Azure Speech: قطعٌ بلا صوت: %s — أعد صياغتها أو ادمجها بما قبلها"
                             % "، ".join("«%s»" % t for t in mute))
        return out

    def gaps(self, steps):
        return [0.0 if st.get("flow") else GAP for st in steps]


def silences(steps, pl, tl):
    """قطعٌ في وسط جملةٍ طالت أفعالُها عن كلامها: الصوتُ يسكت بينها وبين التي بعدها، والكلامُ لم يتمّ.
    تحذيرٌ لا رفض: الفيديو صحيح، والعلاجُ في السيناريو (علامةُ الفعل الطويل قبل كلامٍ أطول)."""
    out = []
    marks = tl["marks"]
    for i, st in enumerate(steps[:len(marks) - 1]):
        if not (st.get("flow") and st["say"]) or _ends(st["say"]):
            continue
        over = marks[i + 1] - marks[i] - pl["steps"][i]["hold"]
        if over > 0.25:
            out.append("سكتةٌ ‎%.1f‎ ثانية في وسط الكلام بعد «%s»: أفعالُ القطعة أطولُ منها — "
                       "انقل علامتَها إلى ما قبل كلامٍ أطول، أو قصّر `every` و`wait`" % (over, st["say"]))
    return out


def record_budget(p):
    """أقصى ما يحتاجه التسجيل بالثواني: الخطواتُ كلُّها بأطول احتمالَيها، وتحميلُ الصفحة، وهامش."""
    acts = 0.0
    for st in p["steps"]:
        t = sum(a.get("wait", 0) + len(a.get("type", "")) * a.get("every", 0.25)
                + (p["keycap"]["lead"] if "key" in a or "press" in a else 0)
                + (60 if "open" in a else 1 if "tap" in a or "point" in a else 0) for a in st["do"])
        acts += max(t + 1, st["hold"])
    # ومحرابٌ أبطأ من صفحة: النافذةُ ثمّ رسمُها ثمّ إغلاقُ الترحيب، ولكلٍّ انتظارُه في المسجِّل.
    return int(p["lead"] + p["tail"] + acts + (150 if "app" in p else 60))


def _free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _serve(directory):
    class H(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *a, **k):
            super().__init__(*a, directory=directory, **k)

        def log_message(self, *a):
            pass

    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


_BROWSERS = [r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
             r"C:\Program Files\Google\Chrome\Application\chrome.exe",
             "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
             "google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "microsoft-edge"]


def _which(c):
    return c if os.path.isfile(c) else shutil.which(c)


def _browser_path(given):
    """متصفّحٌ سُمّي (‏--browser أو MIHRAB_BROWSER) يُستعمل أو يُرفض بصوت، لا يُستبدل بغيره خلسة."""
    named = given or os.environ.get("MIHRAB_BROWSER")
    if named:
        found = _which(named)
        if not found:
            raise SystemExit("❌ المتصفّحُ «%s» غيرُ موجود (‏--browser أو MIHRAB_BROWSER)" % named)
        return found
    for c in _BROWSERS:
        found = _which(c)
        if found:
            return found
    raise SystemExit("❌ لا متصفّحَ Chromium (‏Edge أو Chrome): سمِّه بـ--browser أو MIHRAB_BROWSER")


def _start_browser(path, work):
    port = _free_port()
    args = [path, "--headless=new", "--remote-debugging-port=%d" % port,
            "--user-data-dir=" + os.path.join(work, "profile"), "--hide-scrollbars",
            "--no-first-run", "--no-default-browser-check", "--lang=ar", "about:blank"]
    if hasattr(os, "geteuid") and os.geteuid() == 0:
        args.insert(1, "--no-sandbox")   # ‏Chromium يرفض العملَ بصلاحيّة root بلا هذا (حاويات CI)
    proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(80):
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/json/version" % port, timeout=1).read()
            return proc, port
        except OSError:
            time.sleep(0.25)
    _stop_browser(proc)
    raise SystemExit("❌ لم يفتح المتصفّحُ منفذَ CDP")


def app_env(environ, home):
    """بيئةُ محرابٍ الذي يُسجَّل. محرّرٌ يشغّل هذه الأداةَ من طرفيّته يورثها ELECTRON_RUN_AS_NODE، فيصير محرابٌ Node بلا
    نافذة؛ وسرُّ الصوت لا يصل إلى طرفيّةٍ تُصوَّر. ومجلّدُ المستخدم مؤقّت: قائمةُ المجلّدات الموثوقة فيه لا في ملفّ التعريف،
    وهي واحدةٌ لكلّ نسخ محراب، فالتسجيلُ كان يكتب في قائمة صاحب الجهاز ويقرأ أسماءَ مجلّداته."""
    env = {k: v for k, v in environ.items()
           if not re.match(r"(VSCODE_|ELECTRON_|MIHRAB_AZURE|AZURE_|(HOME|USERPROFILE)$)", k, re.I)}
    return dict(env, HOME=home, USERPROFILE=home)


def app_paths(exe, extensions):
    """ملفُّ تشغيل محراب ومجلّدُ امتداداته، أو SystemExit: بلا الامتداد يُسجَّل المثالُ بلا ألوانٍ ومن اليسار بلا خطأ."""
    exe = exe or os.environ.get("MIHRAB_APP")
    if not (exe and os.path.isfile(exe)):
        raise SystemExit("❌ السيناريو يسجّل محرابًا نفسَه: سمِّ ملفَّ تشغيله بـ--app أو MIHRAB_APP")
    extensions = extensions or os.environ.get("MIHRAB_APP_EXTENSIONS")
    if not (extensions and os.path.isdir(extensions)):
        raise SystemExit("❌ سمِّ مجلّدَ امتدادات محراب بـ--app-extensions أو MIHRAB_APP_EXTENSIONS، ولو فارغًا: «%s»"
                         % (extensions or ""))
    return exe, os.path.abspath(extensions)


def app_home(s, scenario_dir, work):
    """ملفُّ تعريفٍ ومجلّدُ مستخدمٍ جديدان ونسخةٌ من ملفّات المثال في مجلّد العمل، ولو بقي فيه ما قبلها (‏--keep):
    ‏(التعريف، المستخدم، المجلّد، المجلّدُ الثاني أو None)."""
    profile, home, files = (os.path.join(work, n) for n in ("app-profile", "app-home", "files"))
    for old in (profile, home, files):
        if os.path.exists(old):
            try:
                shutil.rmtree(old)
            except OSError as e:
                raise SystemExit("❌ لا يُحذف %s من تسجيلٍ سابق: أغلق محرابًا الذي فتحه، أو سمِّ --keep آخر (%s)" % (old, e))
    os.makedirs(os.path.join(profile, "User"))
    os.makedirs(home)
    settings = {"window.restoreWindows": "none", "workbench.startupEditor": "none", "update.mode": "none",
                "extensions.autoUpdate": False, "extensions.autoCheckUpdates": False,
                "workbench.secondarySideBar.defaultVisibility": "hidden", "extensions.ignoreRecommendations": True,
                "window.autoDetectColorScheme": False,
                # ملفّاتُ السيناريو من المستودع: لا سؤالَ عن الثقة يأخذ المفاتيحَ وسط التسجيل، إلّا في فيديو يشرحها
                "security.workspace.trust.enabled": "trust" in s["app"],
                "workbench.colorTheme": "محراب الداكنة" if s["theme"] == "dark" else "محراب الفاتحة"}
    settings.update(s["app"].get("settings", {}))
    with open(os.path.join(profile, "User", "settings.json"), "w", encoding="utf-8") as f:
        json.dump(settings, f, ensure_ascii=False)
    copies = []
    for rel in (s["app"]["folder"], s["app"].get("add")):
        source = rel and os.path.join(scenario_dir, *rel.rstrip("/").split("/"))
        copies.append(source and shutil.copytree(source, os.path.join(files, os.path.basename(source))))
    return profile, home, copies[0], copies[1]


def _start_app(exe, extensions, s, scenario_dir, work):
    """محرابٌ بنافذةٍ بلا مجلّد: ‏(العمليّة، المنفذ، ما يحتاجه المسجِّلُ ليفتح المجلّد، بيئتُه)."""
    profile, home, folder, add = app_home(s, scenario_dir, work)
    args = ["--user-data-dir=" + profile, "--extensions-dir=" + extensions]
    port = _free_port()
    env = app_env(os.environ, home)
    proc = subprocess.Popen([exe, "--remote-debugging-port=%d" % port] + args
                            + ["--skip-release-notes", "--skip-welcome", "--disable-updates", "--new-window"]
                            + ([] if "trust" in s["app"] else ["--disable-workspace-trust"]),
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, env=env)
    for _ in range(120):
        try:
            urllib.request.urlopen("http://127.0.0.1:%d/json/version" % port, timeout=1).read()
            return proc, port, dict(exe=exe, args=args, folder=folder, ready=s["app"]["ready"], add=add), env
        except OSError:
            time.sleep(0.25)
    _stop_browser(proc)
    raise SystemExit("❌ لم يفتح محرابٌ منفذَ CDP")


def _stop_browser(proc):
    """المسجِّلُ أغلقه بـ`Browser.close`؛ وإلّا فيُقتل. والانتظارُ كي تترك عمليّاتُه ملفَّ التعريف قبل حذفه."""
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        if os.name == "nt":   # ‏kill يقتل الأمَّ وحدَها، وأبناؤها (الطرفيّةُ ومضيفُ الامتدادات) يمسكون المجلّد
            subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], stdout=subprocess.DEVNULL,
                           stderr=subprocess.DEVNULL)
        proc.kill()
        proc.wait()


def _rmtree(path):
    for _ in range(5):
        shutil.rmtree(path, ignore_errors=True)
        if not os.path.exists(path):
            return
        time.sleep(1)
    print("⚠️  بقي مجلّدُ العمل %s — احذفه بيدك" % path, file=sys.stderr)


def make(name, tts, ffmpeg, browser, keep=None, app=None, extensions=None):
    path = os.path.join(SCENARIOS, name + ".json")
    s = load_scenario(path)
    w, h = round(s["viewport"][0] * s["scale"]), round(s["viewport"][1] * s["scale"])
    work = keep or tempfile.mkdtemp(prefix="mihrab-video-")
    os.makedirs(work, exist_ok=True)
    proc = srv = None
    try:
        says = [st["say"] for st in s["steps"]]
        # الموقعُ قبل الصوت: صفحةٌ غيرُ موجودةٍ يُسجَّل بدلَها 404 بلا خطأ، ويُكتشف هنا قبل طلب Azure المدفوع.
        site = os.path.join(work, "site")
        if "app" not in s:
            _run([sys.executable, os.path.join(ROOT, "site", "build.py")], "بناءُ الموقع",
                 env=dict(os.environ, MIHRAB_SITE_OUT=site, PYTHONDONTWRITEBYTECODE="1"))
        if "app" not in s and not os.path.isfile(os.path.join(site, *s["page"].split("/"), "index.html")):
            raise SystemExit("❌ ‏page «%s» ليست صفحةً في الموقع المبنيّ" % s["page"])

        if "app" in s:
            app, extensions = app_paths(app, extensions)
        spoken = tts.speak(s["steps"], work)
        wavs, durs = [p for p, _ in spoken], [d for _, d in spoken]
        print("✅ الصوت: %d قطعة، ‎%.1f‎ ثانية" % (len([p for p in wavs if p]), sum(durs)))
        url, env = "app", None
        if "app" not in s:
            srv = _serve(site)
            url = "http://127.0.0.1:%d/%s" % (srv.server_address[1], s["page"])

        pl = plan(s, durs, tts.gaps(s["steps"]))
        if "app" in s:
            proc, port, pl["app"], env = _start_app(app, extensions, s, os.path.dirname(path), work)
        plan_path = os.path.join(work, "plan.json")
        with open(plan_path, "w", encoding="utf-8") as f:
            json.dump(pl, f, ensure_ascii=False)
        if "app" not in s:
            proc, port = _start_browser(_browser_path(browser), work)
        frames = os.path.join(work, "frames")
        _run(["node", RECORDER, str(port), url, plan_path, frames], "التسجيل", timeout=record_budget(pl), env=env)
        _stop_browser(proc)
        proc = None
        with open(os.path.join(frames, "timeline.json"), encoding="utf-8") as f:
            tl = json.load(f)
        print("✅ التسجيل: %d إطارًا في ‎%.1f‎ ثانية" % (len(tl["frames"]), tl["end"]))
        for warn in silences(s["steps"], pl, tl):
            print("⚠️  " + warn, file=sys.stderr)
        # الغلافُ إطارٌ قبل النهاية بإطارٍ على الأقلّ: ‏`-ss` على النهاية لا يجد ما يكتب.
        if s["poster"] > tl["end"] - 1.0 / FPS:
            raise SystemExit("❌ ‏poster ‎%g‎ لا يقع في الفيديو (‎%.2f‎ ثانية)" % (s["poster"], tl["end"]))

        lst = os.path.join(work, "list.txt")
        with open(lst, "w", encoding="utf-8") as f:
            f.write(concat_list(tl, frames))
        out = os.path.join(work, name + ".mp4")
        # القطعةُ بلا كلامٍ لا صوتَ لها يُمزج: أفعالُها في الصورة وحدَها
        heard = [(p, t, d) for p, t, d in zip(wavs, tl["marks"], durs) if p]
        # الصوتُ يُمزج وحدَه ثمّ يُضمّ إلى الصورة: مزجُ قطعٍ كثيرةٍ والصورةُ في أمرٍ واحدٍ قطع الصوتَ عند ‎16.4‎ من ‎53‎.
        mixed = os.path.join(work, "mix.wav")
        _run(mix_args(ffmpeg, [p for p, _, _ in heard], [t for _, t, _ in heard], tl["end"], mixed,
                      durs=[d for _, _, d in heard]), "مزجُ الصوت")
        _run(encode_args(ffmpeg, lst, [mixed], [0.0], tl["end"], w, h, out), "الترميز")
        # يُقاس صوتُ الفيديو نفسِه: صوتٌ ينقطع في وسطه لا يقوله الترميزُ ولا القفل، ويسمعه القارئُ أوّلًا.
        back = os.path.join(work, "back.wav")
        _run([ffmpeg, "-y", "-loglevel", "error", "-i", out, "-vn", "-c:a", "pcm_s16le", back], "قياسُ الصوت")
        if abs(wav_seconds(back) - tl["end"]) > 0.3:
            raise SystemExit("❌ صوتُ الفيديو ‎%.1f‎ ثانية والفيديو ‎%.1f‎: انقطع في الترميز" % (wav_seconds(back), tl["end"]))
        mute = mute_piece(back, [(p, t) for p, t, _ in heard])
        if mute is not None:
            raise SystemExit("❌ القطعةُ التي عند ‎%.1f‎ لا يُسمع آخرُها في الفيديو (القطعة %d): سقطت في المزج أو انقطعت" % (heard[mute][1], mute + 1))

        # الغلافُ والترجمةُ يُكتبان في مجلّد العمل، ولا يحلّان محلَّ ما في المستودع إلّا بعد أن يقبل `--add`
        # الفيديو: رفضٌ لا يترك ترجمةً جديدةً بجوار فيديو قديمٍ يقول غيرَها.
        poster = os.path.join(work, name + ".png")
        _run([ffmpeg, "-y", "-loglevel", "error", "-ss", "%.3f" % s["poster"], "-i", out,
              "-frames:v", "1", poster], "الغلاف")
        if not os.path.isfile(poster):
            raise SystemExit("❌ لم يُكتب الغلاف عند ‎%g‎" % s["poster"])
        captions = os.path.join(work, name + ".vtt")
        with open(captions, "w", encoding="utf-8", newline="\n") as f:
            f.write(vtt(says, tl["marks"], tl["end"], note=tts.note))
        r = _run([sys.executable, os.path.join(HERE, "fetch_docs_media.py"), "--add", out, "--name", name],
                 "التسجيلُ في القفل")
        os.makedirs(VIDEO_DIR, exist_ok=True)
        shutil.copyfile(poster, os.path.join(VIDEO_DIR, name + ".png"))
        shutil.copyfile(captions, os.path.join(VIDEO_DIR, name + ".vtt"))
        print(r.stdout.decode("utf-8", "replace").rstrip())
        print("✅ site/assets/video/%s.png و.vtt مكتوبان. شاهده واسمعه، ثمّ ارفعه بالأمر أعلاه." % name)
        return 0
    finally:
        if proc:
            _stop_browser(proc)
        if srv:
            srv.shutdown()
        if not keep:
            _rmtree(work)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("name", help="اسمُ الفيديو: site/videos/<الاسم>.json")
    ap.add_argument("--tts", choices=("auto", "azure", "piper"), default="auto",
                    help="الصوت: ‏auto = ‏Azure إن وُجد مفتاحُه وإلّا Piper")
    ap.add_argument("--piper", default=os.environ.get("MIHRAB_PIPER", "piper"), help="أمرُ piper")
    ap.add_argument("--voice", default=os.environ.get("MIHRAB_PIPER_VOICE"), help="نموذجُ صوت Piper ‎.onnx‎")
    ap.add_argument("--azure-voice", default=os.environ.get("MIHRAB_AZURE_VOICE") or AZURE_VOICE,
                    help="صوتُ Azure، مثل %s" % AZURE_VOICE)
    ap.add_argument("--ffmpeg", default=os.environ.get("MIHRAB_FFMPEG", "ffmpeg"))
    ap.add_argument("--browser", help="متصفّحُ Chromium (‏Edge أو Chrome)")
    ap.add_argument("--app", help="ملفُّ تشغيل محراب، لسيناريو يسجّله نفسَه (أو MIHRAB_APP)")
    ap.add_argument("--app-extensions", metavar="DIR", help="مجلّدُ امتداداته (أو MIHRAB_APP_EXTENSIONS)")
    ap.add_argument("--keep", metavar="DIR", help="يُبقي الإطاراتِ والصوتَ في DIR للمراجعة")
    a = ap.parse_args(argv)
    if not _NAME.match(a.name):
        raise SystemExit("❌ الاسمُ بحروفٍ لاتينيّةٍ صغيرةٍ وأرقامٍ وشرطات")
    return make(a.name, pick_tts(a), a.ffmpeg, a.browser, a.keep and os.path.abspath(a.keep),
                a.app, a.app_extensions)


def pick_tts(a, env=None):
    """‏Azure إن طُلب أو وُجد مفتاحُه ومنطقتُه، وإلّا Piper. والمطلوبُ بالاسم يُستعمل أو يُرفض بصوت، لا يُستبدل."""
    env = os.environ if env is None else env
    key, region = env.get("MIHRAB_AZURE_SPEECH_KEY"), env.get("MIHRAB_AZURE_SPEECH_REGION")
    if a.tts == "azure" or (a.tts == "auto" and key):
        if not (key and region):
            raise SystemExit("❌ ‏Azure Speech يحتاج MIHRAB_AZURE_SPEECH_KEY وMIHRAB_AZURE_SPEECH_REGION معًا، "
                             "أو ولِّد بـPiper: ‏`--tts piper`")
        if not re.match(r"^[a-zA-Z]{2}-[a-zA-Z]{2,4}-\w+Neural$", a.azure_voice):
            raise SystemExit("❌ صوتُ Azure اسمٌ مثل %s ‏(`--azure-voice` أو MIHRAB_AZURE_VOICE): «%s»"
                             % (AZURE_VOICE, a.azure_voice))
        return Azure(key, region, a.azure_voice)
    if a.voice and not os.path.isfile(a.voice):
        raise SystemExit("❌ نموذجُ Piper «%s» غيرُ موجود (‏--voice أو MIHRAB_PIPER_VOICE)" % a.voice)
    if not a.voice:
        raise SystemExit("❌ لا صوت: مفتاحُ Azure ‏(MIHRAB_AZURE_SPEECH_KEY وMIHRAB_AZURE_SPEECH_REGION)، أو نموذجُ "
                         "Piper ‏(--voice أو MIHRAB_PIPER_VOICE: ملفُّ ‎.onnx‎ لـar_JO-clartts-medium)")
    return Piper([a.piper], a.voice)


if __name__ == "__main__":
    sys.exit(main())
