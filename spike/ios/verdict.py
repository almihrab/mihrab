# الحكم على جولة: python3 verdict.py log.txt [host.txt] [--strict-time]. يخرج بواحد إن نقص فحص مطلوب أو فشل.
import os, re, statistics, sys
args = [a for a in sys.argv[1:] if not a.startswith("--")]; device = "--device" in sys.argv; strict = device or "--strict-time" in sys.argv
lines = [m.groups() for m in (re.match(r"\[(\w*)\] (\d+) (.*)", l) for l in open(args[0], encoding="utf8")) if m]
holds = []  # سجل النظام: (الثانية، حالة التطبيق وما يبقيه مستيقظًا)
if os.path.exists(os.path.join(os.path.dirname(args[0]), "holds.txt")):
    for l in open(os.path.join(os.path.dirname(args[0]), "holds.txt"), encoding="utf8", errors="replace"):
        m = re.match(r"[\d-]+ (\d+):(\d+):([\d.]+) .*Sending state update for app<", l)
        if m: holds.append([int(m[1]) * 3600 + int(m[2]) * 60 + float(m[3]), l])
        elif holds: holds[-1][1] += l
host = [l.strip() for l in open(args[1], encoding="utf8")] if len(args) > 1 else None
FOLDER = ["links in place", "create, edit and save in editor", "new folder, rename, delete", "binary 3 MB round trip", "write over a read-only file", "read-only file is shown locked", "delete full folder without asking",
    "full folder intact, then deleted when asked", "delete the opened folder itself", "outside: read sibling folder", "outside: encoded parent", "outside: read through link",
    "outside: write through link", "outside: write through broken link", "outside: delete through link", "outside: move out", "outside: another folder id", "delete link, not its target",
    "workbench storage hidden from extensions", "bridge object in worker", "test port answers stage only", "webview limited to its roots", "webview with whole folder allowed", "webview with no roots",
    "worker cannot fetch folder addresses", "open untitled text", "markdown preview opened", "preview moves with the editor", "extensions active"]
NEED = {"set": ["write setting"], "get": ["setting kept"], "idle": ["extensions active"], "files": FOLDER, "picker": ["read host file"] + FOLDER,
    "again": ["folder kept after kill", "file content kept", "preview tab restored", "unsaved text restored"], "typing": ["arabic soft keyboard"], "wide": ["keyboard in landscape", "page not zoomed by a small field"], "blocked1": ["open folder ends without a folder"], "blocked2": ["open folder ends without a folder"], "blocked3": ["open folder ends without a folder"], "refused": ["open folder ends without a folder"], "stall": ["save survives the background"], "cut2": ["unsaved edit restored after the app was closed"], "links": ["a link opens in the browser", "a file can be downloaded", "a big file is not dropped in silence"], "hang": ["folder works after the late answer"], "notices": ["a mihrab link is taken by the app", "a web link that fails is answered by the app"], "zoom": ["a word picked and replaced while zoomed", "long line while zoomed", "long line and new lines while zoomed", "typed at the largest zoom", "scrolling keeps going after a pinch"], "zoomview": [], "long": ["long text"], "keys": ["typed", "arrow"], "store": ["install from Open VSX"]}
if device: NEED = {k: NEED[k] for k in ("set", "get", "idle", "files")}  # على الجهاز: اختيار المجلد باليد، والباقي آلي
SHOWN = ("files",) if device else ("files", "picker", "again"); INNER = ("files",) if device else ("files", "picker"); COLD = 30 if device else 5
HOST = ["files: outside untouched", "files: bytes on disk", "touch: ui test", "picker: ui test", "picker: outside untouched", "picker: bytes on disk", "typing: ui test", "cut: old file whole", "cut: closed before the new file took its place", "links: file on disk", "links: name on disk", "app: no crash"]
bad, warn = [], []
# خدمة آبل قد ترفض عملية كاملة بعد تثبيت جديد (257)، وXcode يثبت التطبيق قبل كل اختبار. مسموح في موضعين فقط: reopen1 وreopen2 مع رسالتها،
# بشرط أن تفتح التي تليها، والمنتقي قبل أول اختيار. وفي أي مرحلة أخرى الرمز 257 فشل
stages = {st for st, _, _ in lines}; reopen = [f"reopen{i}" for i in (1, 2, 3) if f"reopen{i}" in stages]; REOPENED = reopen[:-1]; FAKED = ("refused", "blocked1", "blocked2", "blocked3", "repick", "busy", "hang", "late")
def order(s, *want):  # السطور في مرحلة s موجودة بهذا الترتيب
    it = iter([t for st, _, t in lines if st == s]); return all(any(t.startswith(w) for t in it) for w in want)
covered, tail = set(), {}  # منتقي الملفات فوق النافذة، أو التطبيق كله في الخلفية: النظام يبطئ الصفحة. توقف قصير هنا لا يراه أحد
for s in stages:
    over, away, back = False, False, -9999
    for i, (st, ms, t) in enumerate(lines):
        if st != s: continue
        # الورشة تقول ذلك بعد ثلاث ثوان من بدء التوقف، فقد يأتي السطر عقب العودة
        if t.startswith("app in the background"): away = True
        elif away and t.startswith("app back in front"): away, back = False, int(ms)
        over = (over or t == "picker shown") and not t.startswith(("picked", "picker cancelled", "start iOS"))
        if over or away or int(ms) < back + 3000: covered.add(i)
        if not over and not away and int(ms) < back + 3000: tail[i] = back + 5000  # عاد التطبيق إلى المستخدم: لا نعذر ما يطول أمامه
stalled, during = False, set()  # أرقام السطور بين بدء الحفظ الطويل ونهاية المرحلة: هناك يوقف النظام الإضافات عمدًا
for i, (st, _, t) in enumerate(lines):
    if st == "stall": stalled = t.startswith("stall: saving") or stalled and not t.startswith("DONE")
    if st == "stall" and stalled: during.add(i)
said = lambda s, w: any(st == s and t.startswith(w) for st, _, t in lines)
# أول لمسة بعد الفتح يلغيها النظام أحيانًا (6 من 54)، وتعيدها أداة الاختبار مرة. لمسة بعدها لم تُلغ قط (0 من 118). وأربع في جولة ليست صدفة: تطبيق لا تعمل فيه أول لمسة
cancels = [(s, int(m[1])) for s, _, t in lines if (m := re.match(r"system cancelled a touch: number (\d+)", t))]; again = next((int(l.split(":")[1]) for l in host or [] if l.startswith("pressed again:")), 0)
if cancels or again: print(f"NOTE touches cancelled by the system: {', '.join(s for s, _ in cancels) or 'none'}. The tests pressed again {again} times")
if len(cancels) > 3: bad.append(f"the system cancelled {len(cancels)} touches in the whole run: the first touch after opening does not work")
bad += [f"{s}: touch number {n} was cancelled, not the first of its launch" for s, n in cancels if n != 1]
if again > len(cancels): bad.append(f"the tests pressed again {again} times, and only {len(cancels)} touches were cancelled")
for s, names in NEED.items():
    for n in names:
        if not any(st == s and re.match(re.escape("PASS " + n) + r"( \||$)", t) for st, _, t in lines): bad.append(f"{s}: {n}: " + next((t for st, _, t in lines if st == s and t.startswith("FAIL " + n)), "did not run"))
    if not said(s, "DONE"): bad.append(f"{s}: did not finish")
    for w in ("inline script refused", "other pages not served", "no page with a slash at its end"):
        if not said(s, "PASS " + w): bad.append(f"{s}: {w}: not proven")
    if s != "store" and not said(s, "PASS offline"): bad.append(f"{s}: offline not proven")
for i, (st, ms, t) in enumerate(lines):
    if t.startswith(("FAIL", "FATAL", "web process died", "nav fail")): bad.append(f"{st}: {t}")
    if st not in ("gone",) + FAKED and st not in REOPENED and not (st == "picker" and t == "folder alert shown kind=refused name=") and ("bookmark failed" in t or "folder alert" in t): bad.append(f"{st}: the saved folder did not open: {t}")
    if t.startswith("WORKBENCH") and "dir=rtl" not in t: bad.append(f"{st}: the window is not right to left")
    if "is unresponsive" in t and i not in during:
        # وقفة قصيرة عقب ظهور النافذة معروفة (تبدأ حتى 9 ثوان بعدها، وتزول في 5). غيرها عيب، وكذلك ما لا يزول
        seen = [int(m) for s, m, w in lines[:i] if s == st and w.startswith("WORKBENCH")]; after = [(int(m), w) for s, m, w in lines[i + 1:] if s == st]
        back = next((m for m, w in after if "is responsive" in w), None); end = back if back is not None else max([m for m, _ in after], default=int(ms))
        # الورشة تنتظر ثلاث ثوان قبل أن تقول ذلك، فالتوقف بدأ قبل السطر بها. يعذره توقف الجهاز إن غطى نصفه على الأقل، لا وقفة قصيرة قربه
        since = int(ms) - 3000; paused = sum(max(0, min(end, int(m)) - max(since, int(m) - int(w.split()[2]))) for s, m, w in lines if s == st and w.startswith("device paused")); held = paused * 2 >= end - since
        if back is None and end - int(ms) <= 10000: print(f"NOTE {st}: extensions stopped responding at {ms} ms, and the stage ended {end - int(ms)} ms later")
        if held: print(f"NOTE {st}: the whole device paused near {ms} ms, and the extensions with it")
        if i in tail and end > tail[i] and not held: bad.append(f"{st}: extensions still stopped {end - tail[i] + 5000} ms after the app came back"); continue
        if i not in covered and not held and since > (seen[-1] + 10000 if seen else 30000) or end - int(ms) > 10000 or back is None and (held or i in covered): bad.append(f"{st}: extensions stopped responding at {ms} ms, " + (f"back after {back - int(ms)} ms" if back is not None else "and did not come back"))
        else: print(f"NOTE {st}: extensions stopped at {ms} ms for {end - since} ms, excused: " + ("the device paused" if held else "behind another window" if i in covered else "start of the window"))
# كل مرحلة إطلاق واحد: أكثر من واحد يعني سجل جولة سابقة أو إعادة خفية
for s in {st for st, _, _ in lines}:
    n = sum(1 for st, _, t in lines if st == s and t.startswith("start iOS"))
    if s == "picker":
        k = sum(1 for st, _, t in lines if st == s and t == "picker skipped: refused")
        if k != sum(1 for st, _, t in lines if st == s and t.startswith("folder alert shown")): bad.append("picker: refused, and no message")
        if k > 2: bad.append(f"picker: {k} refused launches in a row")
        if k: print(f"NOTE picker: Apple refused {k} launches after a new install, opened again as the message says")
        n -= k
    if s == "repick" and (k := sum(1 for st, _, t in lines if st == s and t.startswith("folder alert shown kind=unanswered"))):
        # الإعادة مقبولة حين لم يصل إلى التطبيق شيء. إن وصل الاختيار ثم ضاع فالعيب منا
        first = [t for st, _, t in lines if st == s]; cut = next(j for j, t in enumerate(first) if t.startswith("folder alert shown kind=unanswered")); first = first[:cut]
        got = [w for w in ("picker shown", "picker cancelled") if w not in first]
        if got or any(t.startswith(("picked", "late picker answer")) for t in first): bad.append(f"repick: the first launch was repeated for another reason, missing {got}")
        print("NOTE repick: no answer reached the app from the picker, the app said so, and it was opened again"); n -= k
    if n != 1: bad.append(f"{s}: {n} launches in the log")
# بلا اسم مرحلة: عاد run.sh إلى التطبيق فوجده مغلقًا، ففتحه النظام من جديد
if any(st == "" and t.startswith("start iOS") for st, _, t in lines): bad.append("stall: iOS closed the app in the background")
if not device and not order("cut", "cut: edited", "stall: saving", "state saved") or said("cut", "stall: written"): bad.append("cut: the app must be closed in the middle of a save, after its state was saved")
for st, ms, t in lines:
    if t.startswith("background time over late") and st == "stall": bad.append(f"stall: the system's own notice came before ours at {ms} ms: {t}")
    elif t.startswith("background time over late"): print(f"NOTE {st}: the system's own notice came before ours at {ms} ms")
has = lambda s, w: any(st == s and w in t for st, _, t in lines)
if not device:
    if not (said("gone", "folder alert shown kind=gone name=مشروع-خارجي") and said("gone", "WORKBENCH") and has("gone", "source=bookmark failed")): bad.append("gone: a folder that is gone needs its message, no open folder, and a window behind it")
    if not (said("refused", "folder alert shown kind=refused name=مشروع-خارجي") and said("refused", "WORKBENCH") and has("refused", "source=bookmark failed") and said("refused", "picker skipped: a message is open")): bad.append("refused: needs its message, no open folder, a window behind it, and an open command that ends")
    for s in ("blocked1", "blocked2"):
        if not (said(s, "picker skipped: refused") and said(s, "folder alert shown kind=refused")) or said(s, "picker shown"): bad.append(f"{s}: a refused launch needs its message and no picker")
    if not all(said("blocked3", w) for w in ("picker shown", "picker skipped: one is open", "picker cancelled", "folder alert shown kind=unanswered")): bad.append("blocked3: after two refused launches the picker must be shown, and closing it must be explained")
    if not (said("slow", "picker: no answer in 2 s, shown anyway") and said("slow", "picked مشروع-خارجي")): bad.append("slow: a service that does not answer must not hold the picker")
    if not (said("busy", "folder alert shown kind=other name=مشروع-خارجي") and has("busy", "source=bookmark scoped=true")): bad.append("busy: the retry button must open the folder")
    if not (said("hang", "bookmark: no answer in 10 s") and said("hang", "folder alert shown kind=other name=مشروع-خارجي") and has("hang", "source=bookmark scoped=true") and order("hang", "late folder released scoped=true", "PASS folder works after the late answer")): bad.append("hang: a folder that does not answer needs its message, a retry that opens it, and the late answer let go")
    # نقارن الاسم حرفًا حرفًا، بلا تسوية: علامة خفية أو همزة مفصولة تفشل هنا. والاسم على القرص يفحصه run.sh
    saved = [t for s, _, t in lines if s == "links" and t.startswith("exported ")]
    if not order("links", "external opened=true https example.com", "export joins مثال.js", "question shown: أين تحفظ الملفات؟ عددها 2", "export shown 2", "exported مثال", "exported مثال", "question shown: أين تحفظ «اقرأني.md»", "export shown 1", "export answer dropped", "export asked again 1", "question shown: أين تحفظ «اقرأني.md»", "export shown 1", "exported اقرأني", "question shown: لم يُنزَّل «كبير.bin»", "question shown: كتابة رسالة") or not said("links", "question dropped: كتابة رسالة") or len(saved) != 3 or not said("links", "navigation refused https example.com") or not all(re.fullmatch(r"exported (مثال( \d+)?\.js bytes=40|اقرأني( \d+)?\.md bytes=67)", t) for t in saved) or len(set(saved)) != 3: bad.append(f"links: a link must open in the browser, files downloaded together need one question, a later one its own, a big file and a mail address need their message, and the window must not leave the workbench: {saved}")
    if not order("notices", "question shown: رابط لمحراب على الحاسوب", "question dropped: كتابة رسالة", "question shown: كتابة رسالة", "external opened=false https example.com", "question shown: تعذّر فتح الرابط", "link copied") or not order("notices", "mailto opened=false", "question shown: تعذّر فتح البريد") or sum(s == "notices" and t.startswith("question shown") for s, _, t in lines) != 4: bad.append("notices: a mihrab link, a mail address and a link that does not open each need their own message, once")
    scale = [float(m[1]) for s, _, t in lines if s == "zoom" and (m := re.match(r"zoom ([\d.]+)", t))]; ends = [float(m[1]) for s, _, t in lines if s == "zoom" and (m := re.match(r"pinch ended zoom=([\d.]+)", t))]
    if len(ends) != 3 or ends[0] < 1.5 or ends[1] < 3 or ends[2] != 1 or not scale or max(scale) < 1.5 or scale[-1] != 1: bad.append(f"zoom: two fingers must enlarge the page and bring it back: app {ends}, page {scale}")
    # الحجم هو الذي انتهت إليه أصابع المستخدم، عند حدين: بعد أول اللوحة والنقر مرتين، وبعد الكتابة. فاللوحة قد تظهر شريطًا قصيرًا أولًا ثم كاملة
    talk = [t for s, _, t in lines if s == "zoom"]
    for mark in ("PASS a word picked", "PASS long line and new lines while zoomed"):
        kept = [float(m[1]) for t in talk[:next((i for i, t in enumerate(talk) if t.startswith(mark)), 0)] if (m := re.match(r"zoom ([\d.]+)", t))]
        if not ends or not kept or kept[-1] < 1.5 or abs(kept[-1] - ends[0]) > 0.05: bad.append(f"zoom: the page must stay enlarged until '{mark}': {kept}")
    if said("zoom", "zoom given up") or said("zoomview", "zoom given up"): bad.append("zoom: the app gave up the zoom the user chose")
    twice = [float(m[1]) for s, _, t in lines if s == "zoomview" and (m := re.match(r"pinch ended zoom=([\d.]+)", t))]
    if len(twice) != 2 or not ends or abs(twice[0] - ends[0]) > 0.35 or twice[1] != 1: bad.append(f"zoomview: two fingers over a preview must enlarge once, as in the editor: {twice}, editor {ends}")
    caret = [t for s, _, t in lines if s == "zoom" and t.startswith("caret ")]
    if not said("zoom", "caret keyboard") or sum(t.startswith("caret typing") for t in caret) < 2 or not order("zoom", "PASS long line while", "caret typing", "PASS long line and new lines", "caret typing", "PASS typed at the largest zoom", "caret typing") or any("whole=true" not in t for t in caret): bad.append(f"zoom: the line being typed must stay whole in view: {caret}")
    if sum(t.startswith("zoom hint shown") for s, _, t in lines if s == "zoom") != 1 or said("zoomview", "zoom hint shown"): bad.append("zoom: the hint about two fingers must be shown once")
    for st in ("zoom", "zoomview"):
        sizes = [(float(m[1]), m[2] == m[3]) for s, _, t in lines if s == st and (m := re.match(r"zoom ([\d.]+) window=(\S+) of (\S+)", t))]
        if not sizes or max(z for z, _ in sizes) < 1.5 or sizes[-1][0] != 1 or not all(same for _, same in sizes): bad.append(f"{st}: the page must enlarge and come back, and the workbench must keep the size of the window: {sizes}")
    if any(s not in ("links", "notices") and t.startswith(("navigation refused", "download refused", "external", "question")) for s, _, t in lines): bad.append("a navigation or link that no test asked for: " + next(f"{s}: {t}" for s, _, t in lines if s not in ("links", "notices") and t.startswith(("navigation refused", "download refused", "external", "question"))))
    late = [t for s, _, t in lines if s == "late"]; at = next((i for i, t in enumerate(late) if t.startswith("picked مشروع-خارجي")), len(late))
    opened = any(t.startswith("folder root=مشروع-خارجي") and "source=bookmark scoped=true" in t for t in late[at:])  # والاختيار الثاني يفتح المجلد حقًا
    if not order("late", "picked folder: no answer in 20 s", "folder alert shown kind=late name=مشروع-خارجي", "late picker answer ignored", "picked مشروع-خارجي") or sum(s == "late" and t.startswith("picked مشروع-خارجي") for s, _, t in lines) != 1 or not opened: bad.append("late: a picked folder that comes too late needs its message, must not open by itself, and can be picked again")
    if not order("stall", "stall: saving", "background time over: write", "background time renewed: write", "background time over: write", "background time renewed: write", "stall: written", "PASS save survives"): bad.append("stall: the background time must run out during the save, and the save must finish after it")
    # ننهي مهمة الخلفية بأنفسنا قبل تنبيه النظام (نحو 28 ثانية) بوقت كاف، ثم يتوقف التطبيق فعلًا: لو لم تُنه المهمة لما توقف
    ends = [t for s, _, t in lines if s == "stall" and t.startswith("background time over: write")]
    for end in ends:  # في كل خروج إلى الخلفية
        took = re.search(r"asked after ([\d.e-]+) seconds, the system took ([\d.e-]+) seconds", end)
        # زمن النداء لا يحكم: قد يجمد النظام التطبيق قبل أن يعود النداء، فتدخل مدة التجميد فيه (قيس 63 ثانية والمهمة تُركت عند 11). متى تُركت حقًا يقوله سجل النظام أدناه
        if took and float(took[2]) > 5: print(f"NOTE stall: the call that ends our task returned after {float(took[2]):.1f} s, the system's record below says when it was let go")
        if not took or float(took[1]) > 22: bad.append(f"stall: the background task must end well before the system's notice: {end}")
        if took and float(took[1]) > 15: print(f"NOTE stall: the end was asked for {float(took[1]):.1f} s after the app went back, the limit in the app is 10")
    if ends:
        # توقف نبضنا وحده لا يحكم: WebKit يمسك التطبيق بمهمته هو، أحيانًا حتى تنبيه النظام، ثم يتركها. فنسأل سجل النظام: هل تُركت مهمتنا نحن؟
        away, spell, front = [], None, holds[0][0] if holds else 0  # نعد من آخر لحظة كان فيها أمام المستخدم
        for t, x in holds:
            back = any(w in x for w in ("FBWorkspace", "FBApplicationProcess")) or "task:running" not in x
            if "FBSceneSnapshotAction" in x and "FBWorkspace" not in x and spell is None: continue  # صورة للشاشة، لا خروج ولا عودة
            if back: spell, front = None, t; continue
            if spell is None: spell = [(front, False, False)]; away.append(spell)
            spell.append((t, "Shared Background Assertion" in x, "WebKit UIProcess background task" in x))
        away = [s for s in away if any(o for _, o, _ in s)]; freed = 0
        for s in away:
            last = lambda k: next((s[i + 1][0] - s[0][0] if i + 1 < len(s) else None for i in range(len(s) - 1, -1, -1) if s[i][k]), 0.0)
            ours, webkit = last(1), last(2); freed += ours is not None and ours <= 22; say = lambda n: "until the return" if n is None else f"{n:.1f} s"
            print(f"NOTE stall: in the background our task held the app {say(ours)}, WebKit's own {say(webkit)}")
        if freed < 2 or freed < len(away): bad.append(f"stall: the system's record does not show that our background task was let go in time on both trips ({freed} let go, {len(holds)} records, {len(away)} times in the background)")
    if not (said("repick", "folder alert shown kind=refused name=مشروع-خارجي") and said("repick", "picker shown") and said("repick", "picked مشروع-خارجي")): bad.append("repick: after a refusal the user must be able to pick again")
    if not reopen or not has(reopen[-1], "source=bookmark scoped=true"): bad.append(f"reopen: the folder did not open after {len(reopen)} launches")
    for s in REOPENED:
        if not (said(s, "folder alert shown kind=refused name=مشروع-خارجي") and has(s, "Code=257")): bad.append(f"{s}: opened again without the message, or for another reason")
        print(f"NOTE {s}: Apple refused the folder after a new install, opened again as the message says")
    if not has("store", "source=bookmark scoped=true"): bad.append("store: the saved folder was not opened")
# الإذن المحفوظ: خطأ عابر معروف واحد (4101، خدمة آبل لم تجهز)، ينجح بعده. أي خطأ آخر، أو نجاح في آخر محاولة، يفشل
for st, _, t in lines:
    if st in ("gone", "refused", "repick", "busy") or st in REOPENED: continue
    if "source=bookmark scoped=false" in t: bad.append(f"{st}: opened without the saved permission")
    if t.startswith("bookmark error"):
        k, code = re.search(r"try=(\d)", t)[1], (re.search(r"Code=(-?\d+)", t) or [0, "?"])[1]
        print(f"NOTE {st}: saved folder failed at try {k} with code {code}, not opened at that try")
        if code != "4101" or k == "2": bad.append(f"{st}: saved folder: code {code} at try {k}" + (" (Apple refused this launch: if it is the only problem, run again)" if code == "257" else ""))
# النص في الصفحة لا يكفي: يجب أن يرسم على الشاشة
for s in SHOWN:
    d = [int(m[1]) for st, _, t in lines if st == s for m in [re.match(r"PREVIEW drawn=(\d+)", t)] if m]
    if not d or min(d) < 5000: bad.append(f"{s}: preview not visible, drawn={d}")
# الإطار الرئيسي وحده يصل إلى الجسر: محاولة من webview، ومحاولة من الورشة نفسها داخل إطار
for s in INNER:
    for h in (r"\S+\.webview", "app"):
        if not any(st == s and re.match(rf"bridge REFUSED frame main=false host={h}$", t) for st, _, t in lines): bad.append(f"{s}: no refusal seen for host {h}")
for s in INNER:
    if not said(s, "PASS framed bridge"): bad.append(f"{s}: framed bridge not refused")
    if not any(st == s and re.match("workbench databases .*vscode", t) for st, _, t in lines): bad.append(f"{s}: control: workbench databases not seen from the workbench")
if any("same-origin iframe" in t for _, _, t in lines): bad.append("extension host shares the workbench origin")
if not device and not said("typing", "editor tap: focus renewed"): bad.append("typing: the keyboard was up before the tap, or the tap fix did not run")
n = sum(st == "wide" and t.startswith("editor tap: focus renewed") for st, _, t in lines)
if not device and n != 1: bad.append(f"wide: focus renewed {n} times, wanted once: on the first tap, not with the keyboard up")
if not device and not any(st == "again" and "source=bookmark scoped=true" in t for st, _, t in lines): bad.append("again: the saved folder was not opened from its bookmark")
if not device and not said("typing", "native field text=سل"): bad.append("typing: control: native field did not get the letters")
if device and [t for _, _, t in lines if t.startswith("outside contains")][-1:] != ["outside contains سر.txt"]: bad.append("outside changed, or not checked")
if host is None and not device: bad.append("host: no host.txt given")
if host is not None:
    for n in HOST:
        if "PASS " + n not in host: bad.append("host: " + next((l for l in host if l.startswith("FAIL " + n.split(":")[0])), n + " missing"))
    bad += ["host: " + l for l in host if l.startswith("FAIL")]
def first(kind, stage): return next((int(m[1]) for st, _, t in lines if st == stage for m in [re.match(kind + r" (\d+) ms", t)] if m), None)
cold = [first("WORKBENCH", f"cold{i}") for i in range(1, COLD + 1)]
warm = first("WORKBENCH", "warm"); print("first launch after install:", warm, "ms | cold:", cold, "| files shown after kill:", first("FILES", "again"), "ms")
if None in cold: bad.append(f"cold: launch without a workbench {cold}")
else:
    slow = [c for c in cold if c > 10000]; print("cold median:", statistics.median(cold))
    if slow: (bad if strict else warn).append(f"cold: {len(slow)} of {COLD} over 10 s: {slow}")
    # سقف لا يتجاوزه أي جهاز. الحد الأدق (10 ثوان للإطلاق و15 لأول مرة) على الجهاز الحقيقي أو مع --strict-time
    if statistics.median(cold) > 10000 or max(cold) > 30000: bad.append(f"cold: far too slow {cold}")
if warm is None or warm > 60000: bad.append(f"warm: first launch {warm}")
elif warm > 15000: (bad if strict else warn).append(f"warm: first launch {warm} ms, over 15 s")
# طبقة المعاينة فوق مكانها قبل تصغير المحرر وبعده، وعلى iOS 18 كذلك. خروجها عن مكانها يكتب FAIL ويفشل أعلاه
for s in INNER:
    on = {m[1] for st, _, t in lines if st == s for m in [re.match(r"OVERLAY on (\S+) frames=", t)] if m}
    if len(on) < 2: bad.append(f"{s}: the preview was not seen in two sizes: {sorted(on)}")
    cost = [m.groups() for st, _, t in lines if st == s for m in [re.search(r"OVERLAY .* frames=(\d+) ms=([\d.]+) writes=(\d+)", t)] if m]
    if cost and int(cost[-1][0]): f, ms, w = cost[-1]; print(f"{s}: placing the preview: {f} frames, {float(ms) / int(f):.3f} ms each, {w} corrections")
for st in sorted({s for s, _, _ in lines} - {"warm"} - {f"cold{i}" for i in range(1, COLD + 1)}):
    t = first("WORKBENCH", st)
    if t and t > 10000: (bad if strict else warn).append(f"{st}: window after {t} ms")
for w in warn: print("SLOW, not judged on a simulator:", w)
for b in bad: print("NOT OK", b[:300])
print("VERDICT", "FAILED" if bad else "PASSED", f"({len(bad)} problems)"); sys.exit(bool(bad))
