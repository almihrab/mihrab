#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يولّد فيديو التوثيق من سيناريو مكتوب: صوتٌ وتسجيلٌ وترجمةٌ وغلافٌ ومدخلٌ في القفل [MEDIA-02].

    python build/make_docs_video.py docs-search          # من site/videos/docs-search.json

السيناريو قائمةُ خطوات، لكلٍّ جملةٌ تُقال (`say`) وأفعالٌ في الصفحة (`do`). فالأداة:
  ١. تولّد صوتَ كلّ جملةٍ بـPiper، فتعرف طولَها.
  ٢. تبني الموقعَ في مجلّدٍ مؤقّت وتخدمه محلّيًّا، وتفتح متصفّحًا خفيًّا بالسمة المطلوبة.
  ٣. تسجّل الصفحةَ (‏build/lib/record_page.mjs): كلُّ خطوةٍ تدوم ما دامت أفعالُها أو جملتُها، أيُّهما أطول.
  ٤. تجمع بـffmpeg الإطاراتِ والجملَ كلًّا في موضع خطوتها: H.264 وAAC وfaststart.
  ٥. تكتب `site/assets/video/<الاسم>.vtt` من الجمل نفسِها بأوقاتها، والغلافَ من الفيديو عند `poster`.
  ٦. تسجّله في القفل وتنسخه إلى المخبأ (‏`fetch_docs_media.py --add`)، ثمّ يبقى رفعُه إلى الإصدار.

فالجملةُ تُكتب مرّةً واحدة: منها الصوتُ والترجمةُ ونصُّ الفيديو تحت المشغّل. والأدواتُ من البيئة أو الأعلام:
  ‏MIHRAB_PIPER (أمرُ piper)، وMIHRAB_PIPER_VOICE (ملفُّ النموذج ‎.onnx‎)، وMIHRAB_FFMPEG، وMIHRAB_BROWSER.
"""
import argparse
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
FPS = 30
# رخصةُ ClArTTS ‏(CC BY 4.0) تطلب المصدرَ ورابطَ الرخصة، والمولِّدُ يجعل `[نص](https://…)` رابطًا.
VOICE_NOTE = ("الصوت: مولَّدٌ آليًّا بـPiper، نموذجُ ar_JO-clartts المدرَّب على [ClArTTS](https://arxiv.org/abs/2303.00069) "
              "(‏[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/))، لا صوتُ إنسانٍ يقرأ.")

_ACTIONS = {"focus": str, "click": str, "type": str, "key": str, "wait": (int, float)}
_KEYS = ("Enter", "ArrowDown", "ArrowUp", "Escape", "Tab", "/")   # وهي `KEYS` في record_page.mjs
_SAY = re.compile(r"^[^\s<>&]+(?: [^\s<>&]+)*$")   # كلماتٌ بينها مسافةٌ واحدة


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
    extra = set(s) - {"_comment", "page", "start", "viewport", "scale", "theme", "poster", "steps"}
    if extra:
        bad("مفاتيحُ مجهولة: %s" % "، ".join(sorted(extra)))
    page = s.get("page")
    # بلا نقطة: لا `..` يخرج من الموقع، ولا مضيفٌ ولا امتداد
    if not (isinstance(page, str) and re.match(r"^[a-z0-9][a-z0-9/_-]*/$", page)):
        bad("‏page مسارُ صفحةٍ في الموقع بشرطةٍ في آخره، مثل \"docs/\"")
    if "start" in s and not (isinstance(s["start"], str) and s["start"].strip()):
        bad("‏start مُحدِّدُ CSS لعنصرٍ يُمرَّر إليه قبل أن يبدأ التسجيل")
    vp = s.get("viewport")
    if not (isinstance(vp, list) and len(vp) == 2 and all(type(x) is int and 240 <= x <= 1920 for x in vp)):
        bad("‏viewport عرضٌ وارتفاعٌ صحيحان بين ‎240‎ و‎1920‎، مثل [480, 300]")
    sc = s.get("scale")
    if not (_num(sc) and 1 <= sc <= 3):
        bad("‏scale تكبيرٌ بين ‎1‎ و‎3‎")
    w, h = round(vp[0] * sc), round(vp[1] * sc)
    if w % 2 or h % 2 or abs(w - vp[0] * sc) > 1e-9 or abs(h - vp[1] * sc) > 1e-9:
        bad("‏viewport × scale أبعادٌ صحيحةٌ زوجيّة (‏H.264)، وهي هنا ‎%gx%g‎" % (vp[0] * sc, vp[1] * sc))
    if s.get("theme") not in ("dark", "light"):
        bad("‏theme ‏\"dark\" أو \"light\"")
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
        if not isinstance(st.get("do", []), list):
            bad("الخطوة %d: ‏do قائمة" % n)
        for a in st.get("do", []):
            keys = set(a) if isinstance(a, dict) else set()
            main = keys & set(_ACTIONS)
            if len(main) != 1 or keys - main - ({"every"} if main == {"type"} else set()):
                bad("الخطوة %d: فعلٌ واحدٌ من %s في كلّ عنصر: %s"
                    % (n, "، ".join(_ACTIONS), json.dumps(a, ensure_ascii=False)))
            k = main.pop()
            v = a[k]
            ok = (_num(v) and 0 < v <= 30) if k == "wait" else (isinstance(v, str) and v)
            if k == "key":
                ok = v in _KEYS
            if k == "type" and "every" in a:
                ok = ok and _num(a["every"]) and 0 < a["every"] <= 2
            if not ok:
                bad("الخطوة %d: قيمةُ «%s» لا تصلح: %s" % (n, k, json.dumps(a, ensure_ascii=False)))
    poster = s.get("poster")
    if not (_num(poster) and poster >= 0):
        bad("‏poster ثانيةُ الغلاف في الفيديو")
    s.setdefault("_comment", "")
    for st in steps:
        st.setdefault("do", [])
    return s


def plan(s, durations):
    """ما يُعطى للمسجِّل: السيناريو، ولكلّ خطوةٍ أقلُّ مدّةٍ لها = طولُ جملتها والنفَسُ بعدها."""
    return {"viewport": s["viewport"], "scale": s["scale"], "theme": s["theme"], "start": s.get("start"),
            "lead": LEAD, "tail": TAIL,
            "steps": [{"do": st["do"], "hold": round(d + GAP, 3)} for st, d in zip(s["steps"], durations)]}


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
        stop = marks[i + 1] if i + 1 < len(marks) else end
        parts.append("%s --> %s\n%s" % (_ts(marks[i]), _ts(stop), say.strip()))
    return "\n\n".join(parts) + "\n"


def audio_filter(marks, n_video_inputs=1):
    """كلُّ جملةٍ في موضع خطوتها (‏adelay بالمللي ثانية)، ثمّ تُمزج بلا تطبيعٍ يخفض صوتَها."""
    chains, labels = [], []
    for i, t in enumerate(marks):
        ms = int(round(t * 1000))
        chains.append("[%d:a]adelay=%d|%d[a%d]" % (i + n_video_inputs, ms, ms, i))
        labels.append("[a%d]" % i)
    chains.append("%samix=inputs=%d:normalize=0:dropout_transition=0,apad[aout]" % ("".join(labels), len(marks)))
    return ";".join(chains)


def encode_args(ffmpeg, list_path, wavs, marks, end, w, h, out):
    vf = "[0:v]scale=%d:%d:flags=lanczos,fps=%d,format=yuv420p[v]" % (w, h, FPS)
    args = [ffmpeg, "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", list_path]
    for p in wavs:
        args += ["-i", p]
    return args + ["-filter_complex", vf + ";" + audio_filter(marks),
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


def synth(piper, voice, text, out):
    _run(piper + ["-m", voice, "-f", out], "Piper", input=text.encode("utf-8"))
    return wav_seconds(out)


def record_budget(p):
    """أقصى ما يحتاجه التسجيل بالثواني: الخطواتُ كلُّها بأطول احتمالَيها، وتحميلُ الصفحة، وهامش."""
    acts = 0.0
    for st in p["steps"]:
        t = sum(a.get("wait", 0) + len(a.get("type", "")) * a.get("every", 0.25) for a in st["do"])
        acts += max(t + 1, st["hold"])
    return int(p["lead"] + p["tail"] + acts + 60)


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


def _stop_browser(proc):
    """المسجِّلُ أغلقه بـ`Browser.close`؛ وإلّا فيُقتل. والانتظارُ كي تترك عمليّاتُه ملفَّ التعريف قبل حذفه."""
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()


def _rmtree(path):
    for _ in range(5):
        shutil.rmtree(path, ignore_errors=True)
        if not os.path.exists(path):
            return
        time.sleep(1)
    print("⚠️  بقي مجلّدُ العمل %s — احذفه بيدك" % path, file=sys.stderr)


def make(name, piper, voice, ffmpeg, browser, keep=None):
    path = os.path.join(SCENARIOS, name + ".json")
    s = load_scenario(path)
    w, h = round(s["viewport"][0] * s["scale"]), round(s["viewport"][1] * s["scale"])
    work = keep or tempfile.mkdtemp(prefix="mihrab-video-")
    os.makedirs(work, exist_ok=True)
    proc = srv = None
    try:
        says = [st["say"] for st in s["steps"]]
        wavs, durs = [], []
        for i, st in enumerate(s["steps"]):
            p = os.path.join(work, "say%02d.wav" % i)
            durs.append(synth(piper, voice, st.get("speak", st["say"]), p))
            wavs.append(p)
        print("✅ الصوت: %d جملة، ‎%.1f‎ ثانية" % (len(says), sum(durs)))

        site = os.path.join(work, "site")
        _run([sys.executable, os.path.join(ROOT, "site", "build.py")], "بناءُ الموقع",
             env=dict(os.environ, MIHRAB_SITE_OUT=site, PYTHONDONTWRITEBYTECODE="1"))
        srv = _serve(site)
        url = "http://127.0.0.1:%d/%s" % (srv.server_address[1], s["page"])

        pl = plan(s, durs)
        plan_path = os.path.join(work, "plan.json")
        with open(plan_path, "w", encoding="utf-8") as f:
            json.dump(pl, f, ensure_ascii=False)
        proc, port = _start_browser(_browser_path(browser), work)
        frames = os.path.join(work, "frames")
        _run(["node", RECORDER, str(port), url, plan_path, frames], "التسجيل", timeout=record_budget(pl))
        _stop_browser(proc)
        proc = None
        with open(os.path.join(frames, "timeline.json"), encoding="utf-8") as f:
            tl = json.load(f)
        print("✅ التسجيل: %d إطارًا في ‎%.1f‎ ثانية" % (len(tl["frames"]), tl["end"]))
        # الغلافُ إطارٌ قبل النهاية بإطارٍ على الأقلّ: ‏`-ss` على النهاية لا يجد ما يكتب.
        if s["poster"] > tl["end"] - 1.0 / FPS:
            raise SystemExit("❌ ‏poster ‎%g‎ لا يقع في الفيديو (‎%.2f‎ ثانية)" % (s["poster"], tl["end"]))

        lst = os.path.join(work, "list.txt")
        with open(lst, "w", encoding="utf-8") as f:
            f.write(concat_list(tl, frames))
        out = os.path.join(work, name + ".mp4")
        _run(encode_args(ffmpeg, lst, wavs, tl["marks"], tl["end"], w, h, out), "الترميز")

        # الغلافُ والترجمةُ يُكتبان في مجلّد العمل، ولا يحلّان محلَّ ما في المستودع إلّا بعد أن يقبل `--add`
        # الفيديو: رفضٌ لا يترك ترجمةً جديدةً بجوار فيديو قديمٍ يقول غيرَها.
        poster = os.path.join(work, name + ".png")
        _run([ffmpeg, "-y", "-loglevel", "error", "-ss", "%.3f" % s["poster"], "-i", out,
              "-frames:v", "1", poster], "الغلاف")
        if not os.path.isfile(poster):
            raise SystemExit("❌ لم يُكتب الغلاف عند ‎%g‎" % s["poster"])
        captions = os.path.join(work, name + ".vtt")
        with open(captions, "w", encoding="utf-8", newline="\n") as f:
            f.write(vtt(says, tl["marks"], tl["end"]))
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
    ap.add_argument("--piper", default=os.environ.get("MIHRAB_PIPER", "piper"), help="أمرُ piper")
    ap.add_argument("--voice", default=os.environ.get("MIHRAB_PIPER_VOICE"), help="نموذجُ الصوت ‎.onnx‎")
    ap.add_argument("--ffmpeg", default=os.environ.get("MIHRAB_FFMPEG", "ffmpeg"))
    ap.add_argument("--browser", help="متصفّحُ Chromium (‏Edge أو Chrome)")
    ap.add_argument("--keep", metavar="DIR", help="يُبقي الإطاراتِ والصوتَ في DIR للمراجعة")
    a = ap.parse_args(argv)
    if not _NAME.match(a.name):
        raise SystemExit("❌ الاسمُ بحروفٍ لاتينيّةٍ صغيرةٍ وأرقامٍ وشرطات")
    if not (a.voice and os.path.isfile(a.voice)):
        raise SystemExit("❌ نموذجُ الصوت: ‏--voice أو MIHRAB_PIPER_VOICE ملفُّ ‎.onnx‎ (‏ar_JO-clartts-medium)")
    return make(a.name, [a.piper], a.voice, a.ffmpeg, a.browser, a.keep and os.path.abspath(a.keep))


if __name__ == "__main__":
    sys.exit(main())
