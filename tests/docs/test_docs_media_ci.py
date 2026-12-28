# -*- coding: utf-8 -*-
"""[MEDIA-03] سيرُ توليد فيديو التوثيق (‏.github/workflows/docs-media.yml) ومنطقُه (‏build/docs_media_ci.py).

السيرُ لا يجري قبل الدمج (يرفع إلى الإصدار ويدفع إلى فرع)، فما يمنع فيديو بلا سيناريو، أو مفتاحًا مكشوفًا،
أو أصلًا مستبدَلًا، مكتوبٌ في الـYAML والسكربت: يُقرآن هنا نصًّا، ويُشغَّل منطقُ السكربت بـgit وgh مزيَّفين.

    python tests/docs/test_docs_media_ci.py
"""
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import re
import shutil
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
WF = os.path.join(ROOT, ".github", "workflows", "docs-media.yml")
SCRIPT = os.path.join(ROOT, "build", "docs_media_ci.py")

_spec = importlib.util.spec_from_file_location("docs_media_ci", SCRIPT)
ci = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ci)

bad = ran = 0
# العددُ ثابت: حالةٌ تسقط من الجدول، أو فرعٌ لا يُبلَغ، يُنقص `ran` والاختبارُ أخضر.
TOTAL = 55


def report(ok, tag, label, detail=""):
    global bad, ran
    ran += 1
    print(("  ✅ " if ok else "  ❌ ") + "[MEDIA-03/%s] %s" % (tag, label) + ("" if ok else " — " + str(detail)))
    bad += not ok


def exits(fn):
    """رسالةُ SystemExit، أو None إن مرّ."""
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            fn()
    except SystemExit as e:
        return str(e)
    return None


@contextlib.contextmanager
def patched(**kw):
    saved = {k: getattr(ci, k) for k in kw}
    for k, v in kw.items():
        setattr(ci, k, v)
    try:
        yield
    finally:
        for k, v in saved.items():
            setattr(ci, k, v)


# ── المنطق ────────────────────────────────────────────────────────────────
diff = "site/videos/a.json\nsite/videos/sub/b.json\nsite/assets/video/a.vtt\nsite/videos/a.json\nsite/videos/c.json\n"
report(ci.changed(diff) == ["a", "c"], "changed", "سيناريوهاتُ site/videos/ وحدَها، مرّةً واحدة", ci.changed(diff))
report(not ci.valid("a\n") and not ci.valid("a/b") and ci.valid("docs-search"), "name-newline",
       "اسمٌ بسطرٍ جديدٍ في آخره ليس اسمًا: لا يضيف سطرًا إلى $GITHUB_OUTPUT")

known = ["a", "b", "c"]
report(ci.pick("all", [], known) == known, "pick-all", "‏`all` كلُّ السيناريوهات", ci.pick("all", [], known))
report(ci.pick("b a b", ["c", "a"], known) == ["b", "a", "c"], "pick-given",
       "المُدخَلُ بالاسم ومعه ما يحتاجه الفرع، بلا تكرار: تشغيلٌ بيدك حلّ محلَّ تشغيلٍ ينتظر لا يُسقط ما كان له",
       ci.pick("b a b", ["c", "a"], known))
report(ci.pick(None, ["c"], known) == ["c"] and ci.pick("  ", ["c"], known) == ["c"], "pick-branch",
       "بلا مُدخَل: ما يحتاجه الفرع")
# سيناريو يسجّل محرابًا نفسَه: لا محرابَ على آلة السير، فيُترك من الفرع ومن all ولا يُسقط غيرَه، ويُرفض إن سُمّي.
got = (ci.pick("all", [], known, ["b"]), ci.pick(None, ["b", "c"], known, ["b"]))
report(got == (["a", "c"], ["c"]), "pick-app", "سيناريو محراب يُترك، ويُولَّد غيرُه", got)
msg = exits(lambda: ci.pick("a b", [], known, ["b"]))
report(msg is not None and "make_docs_video.py b --app" in msg, "pick-app-named", "وإن سُمّي قيل كيف يُولَّد", msg)
got = {n: ci.needs_app(n) for n in ("start", "docs-search", "no-such")}
report(got == {"start": True, "docs-search": False, "no-such": False}, "needs-app", "‏`app` في السيناريو هو ما يميّزه", got)
report(ci.pick(None, [], known) == [], "pick-none", "لا سيناريو يحتاج توليدًا: لا شيء")
for tag, given, want in (("pick-unknown", "z", "لا سيناريو"), ("pick-bad-name", "a;rm", "غيرُ صالح"),
                         ("pick-path", "../a", "غيرُ صالح")):
    msg = exits(lambda: ci.pick(given, [], known + ["../a", "a;rm"]))
    report(msg is not None and want in msg, tag, "«%s» يُرفض قبل أن يُولَّد شيء" % given, msg)

# الفرعُ كلُّه: ‏git مزيَّف. نقطةُ الافتراق B، والمولَّدُ ما في رسائل الإيداعات من بصمات: ‏a وُلِّد من نسخته
# هذه، وb آخرَ مرّةٍ من نسخةٍ غيرِها (وقبلها من هذه: أُعيد إليها)، وc لم يُولَّد، وd وُلِّد غيرُه ببصمته
# (البصمةُ لكلّ اسمٍ لا للملفّ وحدَه). والسجلُّ الأحدثُ أوّلًا.
calls = []
BLOB = {"a": "1" * 40, "b": "2" * 40, "c": "3" * 40, "d": "4" * 40}
LOG = ("[MEDIA-03] …\n\nMihrab-Scenario: a %s\nMihrab-Scenario: b %s\n\n[MEDIA-03] …\n\nMihrab-Scenario: x %s\n"
       "not a trailer: Mihrab-Scenario: c %s\n\n[MEDIA-03] …\n\nMihrab-Scenario: b %s\n"
       % (BLOB["a"], "9" * 40, BLOB["d"], BLOB["c"], BLOB["b"]))


def fake_git(*args):
    calls.append(args)
    if args[0] == "merge-base":
        return "B\n"
    if args[0] == "diff":
        return "site/videos/a.json\nsite/videos/b.json\nsite/videos/c.json\nsite/videos/d.json\n"
    if args[0] == "log":
        return LOG
    if args[0] == "rev-parse":
        return BLOB[re.search(r"videos/(\w+)\.json", args[1]).group(1)] + "\n"
    raise AssertionError(args)


SHA = "c" * 40
with patched(_git=fake_git):
    got = ci.branch_names(SHA)
    report(got == ["b", "c", "d"], "branch-stale",
           "يُولَّد ما ليست بصمتُه الحاليّةُ في آخر سطرٍ باسمه من الفرع، والسطرُ كلُّه لا بعضُه", got)
    d_args = next((a for a in calls if a[0] == "diff"), ())
    l_args = next((a for a in calls if a[0] == "log"), ())
    report(calls[0][:2] == ("merge-base", "origin/main") and "B" in d_args and SHA in d_args
           and "--no-renames" in d_args and "--diff-filter=AM" in d_args and "B..%s" % SHA in l_args
           and "--topo-order" in l_args,
           "branch-diff", "من نقطة الافتراق عن main إلى رأس الفرع؛ والمنقولُ اسمٌ جديدٌ لا «R» يسقط", (d_args, l_args))
    calls.clear()
    msg = exits(lambda: ci.branch_names("x; rm -rf /"))
    report(msg is not None and "بصمةُ" in msg and not calls, "branch-bad-sha", "بصمةٌ غيرُ صالحة تُرفض قبل git", msg)
    m = ci.message(["a", "c"], SHA)
    report(m.startswith("[MEDIA-03] ") and m.endswith("\n\nMihrab-Scenario: a %s\nMihrab-Scenario: c %s\n"
                                                      % (BLOB["a"], BLOB["c"]))
           and ("rev-parse", "%s:site/videos/a.json" % SHA) in calls, "message",
           "رسالةُ الإيداع: بصمةُ كلِّ سيناريو وُلِّد منه في سطرٍ يُقرأ ثانيةً", m)


def real_git_case():
    """التاريخُ نفسُه بـgit حقيقيّ في مستودعٍ مؤقّت: رسائلُ الإيداعات، وبصماتُ الملفّات، ودمجٌ من main."""
    import stat
    import subprocess
    r = tempfile.mkdtemp(prefix="media-git-")
    cfg = tempfile.mkdtemp(prefix="media-git-cfg-")
    # لا إعدادَ من جهاز المطوِّر (‏gitconfig عامٌّ أو للنظام) يغيّر ما يُكتب أو يُقرأ.
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.path.join(cfg, "gitconfig"), GIT_CONFIG_NOSYSTEM="1")
    open(env["GIT_CONFIG_GLOBAL"], "w").close()
    base = ["git", "-C", r, "-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false",
            "-c", "core.hooksPath=", "-c", "init.defaultBranch=main"]

    def g(*a, data=None):
        return subprocess.run(base + list(a), capture_output=True, check=True, env=env,
                              input=data).stdout.decode().strip()

    def put(rel, text):
        os.makedirs(os.path.dirname(os.path.join(r, rel)), exist_ok=True)
        with open(os.path.join(r, rel), "w", encoding="utf-8") as f:
            f.write(text)

    def commit(msg):
        g("add", "-A")
        g("commit", "-q", "--allow-empty", "-F", "-", data=msg.encode("utf-8"))

    def bot(names):
        with patched(ROOT=r, _git=real):
            commit(ci.message(names, g("rev-parse", "HEAD")))

    real = ci._git

    def writable(fn, path, _):
        os.chmod(path, stat.S_IWRITE)
        fn(path)

    hook = {"onexc": writable} if sys.version_info >= (3, 12) else {"onerror": writable}

    try:
        g("init", "-q")
        for n in ("a", "c", "f"):
            put("site/videos/%s.json" % n, '{"narration": "long enough to be detected as a rename %s"}' % n)
            put("site/assets/video/%s.vtt" % n, "1")
        commit("main")
        g("update-ref", "refs/remotes/origin/main", "HEAD")
        g("checkout", "-q", "-b", "video/x")
        put("site/videos/a.json", "a2")
        put("site/videos/c.json", "c2")
        put("site/videos/d.json", "d1")
        put("site/videos/h.json", "h1")            # ولُّد عندك: ترجمتُه معه بلا بصمة
        put("site/assets/video/h.vtt", "h1")
        commit("edit")
        put("site/assets/video/a.vtt", "2")
        commit("vtt")
        bot(["a"])                                  # وُلِّد a من a2
        put("site/videos/a.json", "a3")
        commit("edit a")
        bot(["a"])                                  # ثمّ من a3
        put("site/videos/a.json", "a2")             # وأُعيد إلى a2: الفيديو في الفرع من a3
        commit("revert a")
        bot(["c"])                                  # وُلِّد c وترجمتُه كما هي: إيداعٌ فارغٌ ببصمته
        g("mv", "site/videos/d.json", "site/videos/e.json")
        g("mv", "site/videos/f.json", "site/videos/g.json")
        commit("rename")
        g("checkout", "-q", "main")
        put("site/videos/k.json", "k1")
        commit("main moves")
        g("update-ref", "refs/remotes/origin/main", "HEAD")
        g("checkout", "-q", "video/x")
        g("merge", "-q", "--no-edit", "main")
        put("site/videos/c.json", "c3")             # عُدِّل بعد توليده
        commit("edit again")
        with patched(ROOT=r, _git=real):
            return ci.branch_names(g("rev-parse", "HEAD"))
    except Exception as e:  # noqa: BLE001   ‏git غائبٌ أو أقدم: حالةٌ حمراءُ برسالة لا أثر
        return "git: %r" % (e,)
    finally:
        for x in (r, cfg):
            shutil.rmtree(x, **hook)


got = real_git_case()
report(got == ["a", "c", "e", "g", "h"], "branch-real-git",
       "بـgit حقيقيّ: المولَّدُ من نسخته لا يُعاد ولو لم تتغيّر ترجمتُه، والمعدَّلُ بعده يُعاد، والمُعادُ إلى نسخةٍ "
       "وُلِّدت قبلُ يُعاد، والمنقولُ باسمه الجديد، "
       "وما وُلِّد عندك بلا بصمة، ودمجُ main لا يغيّر شيئًا", got)

lock = {"tag": "docs-media", "videos": {"a": {"file": "a-111111111111.mp4"}, "b": {"file": "b-222222222222.mp4"}}}
report(ci.lock_files(["b", "a"], lock) == ["b-222222222222.mp4", "a-111111111111.mp4"], "lock-files",
       "ملفُّ كلِّ اسمٍ من القفل")
msg = exits(lambda: ci.lock_files(["a", "c"], lock))
report(msg is not None and "c" in msg and "التوليد" in msg, "lock-missing",
       "اسمٌ ليس في القفل يُرفض: لم يُكتب فلا يُرفع", msg)
report(ci.to_upload(["a.mp4", "b.mp4"], ["b.mp4", "old.mp4"]) == ["a.mp4"], "to-upload",
       "القائمُ في الإصدار بالاسم نفسِه لا يُعاد رفعُه")
report(ci.branch_files(["a"]) == ["site/data/media.lock.json", "site/assets/video/a.png", "site/assets/video/a.vtt"],
       "branch-files", "ما يُودَع: القفلُ وغلافُ الفيديو وترجمتُه", ci.branch_files(["a"]))

d = tempfile.mkdtemp(prefix="media-ci-")
try:
    cache, vdir, lock_path = (os.path.join(d, x) for x in ("cache", "video", "lock.json"))
    os.makedirs(cache)
    os.makedirs(vdir)
    with open(lock_path, "w", encoding="utf-8") as f:
        json.dump(lock, f)
    for p in (os.path.join(cache, "a-111111111111.mp4"), os.path.join(cache, "b-222222222222.mp4"),
              os.path.join(vdir, "a.png"), os.path.join(vdir, "a.vtt")):
        with open(p, "wb") as f:
            f.write(b"x")
    gh = []

    def fake_gh(*args):
        gh.append(args)
        return "b-222222222222.mp4\nold.mp4\n" if args[:2] == ("release", "view") else ""

    with patched(_gh=fake_gh, LOCK=lock_path, CACHE=cache, VIDEO_DIR=vdir):
        out = exits(lambda: ci.upload(["a", "b"]))
        ups = [a for a in gh if a[:2] == ("release", "upload")]
        report(out is None and len(ups) == 1 and ups[0][2] == "docs-media" and ups[0][3].endswith("a-111111111111.mp4")
               and not any("--clobber" in a for a in gh), "upload", "يُرفع الغائبُ وحدَه إلى إصدار القفل، بلا --clobber",
               (out, gh))

        # سباق: فرعٌ آخر رفع البايتاتِ نفسَها بين السؤال والرفع؛ الاسمُ بصمتُه فالقائمُ هو هو.
        state = {"up": False}

        def racing_gh(*args):
            if args[:2] == ("release", "upload"):
                state["up"] = True
                raise SystemExit("❌ gh release upload: already exists")
            return "a-111111111111.mp4\n" if state["up"] else ""

        with patched(_gh=racing_gh):
            msg = exits(lambda: ci.upload(["a"]))
        report(msg is None, "upload-race", "أصلٌ رفعه غيرُه بالاسم نفسِه أثناء الرفع لا يُسقط التشغيل", msg)

        def failing_gh(*args):
            if args[:2] == ("release", "upload"):
                raise SystemExit("❌ gh release upload: 401")
            return ""

        with patched(_gh=failing_gh):
            msg = exits(lambda: ci.upload(["a"]))
        report(msg is not None and "401" in msg, "upload-fails", "رفعٌ فشل والأصلُ غائب: يُسقط برسالته", msg)

        os.remove(os.path.join(cache, "a-111111111111.mp4"))
        msg = exits(lambda: ci.upload(["a"]))
        report(msg is not None and "المخبأ" in msg, "upload-not-cached", "ملفٌّ لم يُولَّد هنا لا يُرفع", msg)
        with open(os.path.join(cache, "a-111111111111.mp4"), "wb") as f:
            f.write(b"x")

        pv = os.path.join(d, "preview")
        ci.preview(pv, ["a"])
        got = sorted(os.listdir(pv))
        report(got == ["a-111111111111.mp4", "a.png", "a.vtt", "lock.json"], "preview",
               "المعاينةُ ما وُلِّد هنا وحدَه والقفل، لا كلُّ ما في المخبأ", got)

    # ‏main(): العقدُ مع السير — ‏`names=` لـ$GITHUB_OUTPUT، وسطرٌ لكلّ ملفٍّ لـxargs، والاسمُ يُفحص في كلّ أمر.
    def run_main(argv):
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = ci.main(argv)
        except SystemExit as e:
            return None, str(e)
        return rc, buf.getvalue()

    with patched(scenarios=lambda: ["a", "b", "c", "d"], _git=fake_git):
        rc, out = run_main(["names", "--sha", SHA, "--input", ""])
        report(rc == 0 and out == "names=b c d\n", "main-names", "دفعٌ بلا مُدخَل: ‏`names=` بما يحتاجه الفرع", out)
        rc, out = run_main(["names", "--sha", SHA, "--input", "a"])
        report(rc == 0 and out == "names=a b c d\n", "main-input",
               "المُدخَلُ بالاسم يُولَّد ولو كانت ترجمتُه جديدة، ومعه ما يحتاجه الفرع", out)
        with patched(needs_app=lambda n: n == "c"):
            rc, out = run_main(["names", "--sha", SHA, "--input", ""])
        report(rc == 0 and out == "names=b d\n", "main-app", "‏`names` يترك سيناريو محراب في الفرع", out)
        rc, out = run_main(["files", "a", "b"])
        report(rc == 0 and out.splitlines() == ci.branch_files(["a", "b"]), "main-files",
               "‏`files` سطرٌ لكلّ مسار", out)
        rc, out = run_main(["upload", "../a"])
        report(rc is None and "غيرُ صالح" in out, "main-recheck", "‏`upload` و`files` يفحصان الاسمَ ثانيةً", out)
        rc, out = run_main(["message", "--sha", SHA, "a"])
        report(rc == 0 and out == ci.message(["a"], SHA), "main-message", "‏`message` الرسالةُ كما هي لـ`git commit -F -`",
               out)
        rc, out = run_main(["message", "--sha", "HEAD", "a"])
        report(rc is None and "بصمةُ" in out, "main-message-sha", "‏`message` ببصمةٍ غيرِ صالحة يُرفض", out)
finally:
    shutil.rmtree(d, ignore_errors=True)

# ── السير ─────────────────────────────────────────────────────────────────
with open(WF, encoding="utf-8") as f:
    wf = f.read()
head, _, body = wf.partition("\njobs:\n")
job_head, _, steps_text = body.partition("\n    steps:\n")
steps = re.split(r"(?m)^      - ", steps_text)[1:]
names = [re.match(r"name: (.+)", st) for st in steps]
by_name = {m.group(1): st for m, st in zip(names, steps) if m}


def runs(st):
    m = re.search(r"(?ms)^        run: \|\n(.*?)(?=^        \S|\Z)|^        run: (.+)$", st)
    return (m.group(1) or m.group(2) or "") if m else ""


report(steps and all(names) and len(by_name) == len(steps), "wf-steps-named",
       "كلُّ خطوةٍ باسمٍ أوّلَها لا يتكرّر: لا خطوةَ تفوت الفحوصَ أدناه",
       [st.splitlines()[0] for st, m in zip(steps, names) if not m])
forms = re.findall(r"(?m)^        run:(.*)$", wf)
report(forms and all(f == " |" or re.match(r" [^|>\s]", f) for f in forms), "wf-run-forms",
       "‏`run: |` أو سطرٌ واحد: صيغٌ أخرى (‏`|-` و`>`) لا تقرؤها الفحوصُ أدناه", forms)
on = head.split("\non:\n", 1)[-1].split("\npermissions:", 1)[0]
report(re.search(r"(?m)^    branches: \['video/\*\*'\]$", on) is not None and "main" not in on
       and "paths: ['site/videos/*.json']" in on, "wf-trigger",
       "يجري على دفعٍ إلى `video/**` وحدَها يغيّر سيناريو", on)
job_if = re.match(r"  generate:\n    if: (.+)\n", body)
report(bool(job_if) and job_if.group(1) == "github.ref != 'refs/heads/main' && startsWith(github.ref, 'refs/heads/')",
       "wf-not-main", "وظيفةُ التوليد لا على main ولا على وسم، ولو شُغِّلت منهما", job_if and job_if.group(1))
top = re.search(r"(?m)^permissions:\n  contents: (\w+)\n\n", head)
job_perm = re.search(r"(?m)^    permissions:\n((?:      .*\n)+)", job_head)
perm_lines = [ln.split("#")[0].strip() for ln in job_perm.group(1).splitlines()] if job_perm else []
report(bool(top) and top.group(1) == "read" and perm_lines == ["contents: write"] and wf.count(": write") == 1,
       "wf-permissions", "القراءةُ للسير، والكتابةُ للمحتوى وحدَه في وظيفة التوليد", (top and top.group(1), perm_lines))
holders = sorted(n for n, st in by_name.items() if re.search(r"\bsecrets\b", st))
# وفي غير خطوة التوليد لا يُذكر سرٌّ إلّا في سطر `HAS_AZURE`: سؤالٌ عن وجوده لا قيمتُه. ولا تمرّره خطوةُ التوليد
# إلى ما بعدها عبر $GITHUB_ENV.
leaks = [ln.strip() for n, st in by_name.items() if n != "التوليد"
         for ln in st.splitlines() if re.search(r"\bsecrets\b", ln) and not ln.strip().startswith("HAS_AZURE:")]
has = re.search(r"(?m)^ *HAS_AZURE: (.+)$", by_name.get("الصوت", ""))
gen_step = by_name.get("التوليد", "")
report(holders == ["التوليد", "الصوت"] and not leaks and not re.search(r"\bsecrets\b", head + job_head)
       and bool(has) and re.fullmatch(r"\$\{\{ secrets\.\w+ != '' && secrets\.\w+ != '' \}\}", has.group(1))
       and "MIHRAB_AZURE_SPEECH_KEY: ${{ secrets" in gen_step and "GITHUB_ENV" not in runs(gen_step), "wf-secrets",
       "مفتاحُ Azure في خطوة التوليد لا يخرج منها، ووجودُه وحدَه في خطوة الصوت", (holders, leaks))
inj = [n for n, st in by_name.items() if "${{" in runs(st)]
report(not inj, "wf-no-injection", "لا `${{ }}` في نصّ أمر: المدخلاتُ في البيئة", inj)
co = by_name.get("الفرع", "")
report(re.search(r"(?m)^          fetch-depth: 0$", co) is not None
       and re.search(r"(?m)^          ref: \$\{\{ github\.ref \}\}$", co) is not None and "github.sha" not in wf,
       "wf-branch-tip", "رأسُ الفرع بتاريخه كلِّه، لا الإيداعُ الذي أطلق التشغيل: من ينتظر في الطابور يولّد من الأحدث")
voice = by_name.get("الصوت", "")
rev = re.search(r"piper-voices/resolve/([0-9a-f]+)/", voice)
loop = re.search(r"for f in ([^;]+); do\n +curl [^\n]+\n +done", voice)
pairs = dict((f, s) for s, f in re.findall(r"\b([0-9a-f]{64}) \"\$dir/([^\"]+)\"", voice))
report(bool(rev) and len(rev.group(1)) == 40 and bool(loop) and sorted(loop.group(1).split()) == sorted(pairs)
       and len(set(pairs.values())) == len(pairs) and re.search(r"(?m)\| sha256sum -c -$", voice) is not None
       and wf.count("curl ") == 1 and "wget" not in wf, "wf-model-pinned",
       "نموذجُ Piper من إيداعٍ مثبَّت، وكلُّ ملفٍّ يُجلَب له بصمتُه، ولا جلبَ غيرُه", (rev and rev.group(1), pairs))
installs = re.findall(r"(?m)^.*\b(?:pip3?|npm|npx|yarn|uv|apt-get)\b.*\binstall\b.*$", wf)
pips = [ln.strip() for ln in installs if "apt-get" not in ln]
report(len(pips) == 2 and all(re.fullmatch(r"pip install -q '[\w.-]+==[\d.]+'", p) for p in pips), "wf-pip-pinned",
       "كلُّ حزمةٍ بإصدارٍ مثبَّت", pips)
with open(SCRIPT, encoding="utf-8") as f:
    script = f.read()
report("--clobber" not in wf and "--clobber" not in script, "wf-no-clobber", "لا يُستبدل أصلٌ في الإصدار")
pub = {n: "env.PUBLISH == 'true'" in by_name.get(n, "") for n in ("الرفعُ إلى الإصدار", "القفلُ في الفرع")}
pv = by_name.get("أثرُ المعاينة", "")
report(all(pub.values()) and "PUBLISH" not in pv + by_name.get("المعاينة", "PUBLISH") and "/preview/" in pv
       and ".video-cache" not in pv, "wf-publish",
       "‏`publish: false` لا يرفع ولا يدفع، والمعاينةُ ما وُلِّد هنا في كلّ تشغيل", pub)
report("PUBLISH: ${{ github.event_name == 'push' || inputs.publish }}" in job_head, "wf-publish-push",
       "الدفعُ يَنشر: ‏`publish` لا يُعطى فيه")
push = runs(by_name.get("القفلُ في الفرع", ""))
report('python build/docs_media_ci.py message --sha "$GEN_SHA" $NAMES | git commit -q --allow-empty -F -' in push,
       "wf-commit-trailer", "الإيداعُ يُكتب ولو لم يتغيّر ملفّ، وفيه بصمةُ كلِّ سيناريو وُلِّد منه", push)
retry = push.split('if ! git push origin "HEAD:$GITHUB_REF_NAME"; then', 1)[-1]
# الشرطُ بسطره كلِّه: ‏`!` إن سقطت قُلب المعنى — يُترك ما يجب نقلُه ويُبنى فوق سيناريو تغيّر.
guard = retry.find("            if ! git diff --quiet \"$GEN_SHA\" FETCH_HEAD -- 'site/videos/*.json'; then\n")
# ويُنقل إيداعُ السير وحدَه (‏--onto … GEN_SHA): ما حذفه دفعٌ بالإجبار لا يعود؛ وإن صار فارغًا بقي ببصمته.
rebase = retry.find('            if ! git rebase -q --empty=keep --onto FETCH_HEAD "$GEN_SHA" || ')
report(push.count('git push origin "HEAD:$GITHUB_REF_NAME"') == 2 and "--force" not in push and " -f " not in push
       and "git pull" not in push and 0 <= guard < rebase and push.count("git rebase") == 1, "wf-push-branch",
       "يدفع إلى الفرع بلا إجبار؛ وإن تقدّم الفرعُ بسيناريو تُرك للتشغيل الذي ينتظر، وإلّا يُنقل إيداعُه وحدَه "
       "عليه ويُعاد مرّة",
       push)
fails_summary = re.findall(r'(?s)echo "[^"]*" \\\n +>> "\$GITHUB_STEP_SUMMARY"\n +exit (\d)', retry)
report(fails_summary == ["0", "1"], "wf-push-summary", "كلُّ خروجٍ بلا دفعٍ يقول في الملخّص لماذا وما العمل",
       fails_summary)
report(re.search(r'(?m)^ *link="\$GITHUB_SERVER_URL/\$GITHUB_REPOSITORY/compare/main\.\.\.\$GITHUB_REF_NAME\?expand=1"$',
                 push) is not None and re.search(r'(?m)^ *echo "### [^"]*\$link" >> "\$GITHUB_STEP_SUMMARY"$', push),
       "wf-link", "رابطُ فتح الطلب في الملخّص بعد الدفع", push)
which_step = by_name.get("أيُّ فيديو يُولَّد", "")
which = runs(which_step)
report("GITHUB_STEP_SUMMARY" in which, "wf-nothing-summary", "تشغيلٌ بلا ما يُولَّد يقول ذلك في الملخّص، لا أخضرُ صامت")
report(voice.count("GITHUB_STEP_SUMMARY") == 2, "wf-voice-summary", "الملخّصُ يقول أيُّ صوتٍ وُلِّد به: ‏Azure أو Piper")
shells = re.findall(r"(?m)^ *shell: (\S+)", wf)
report(re.search(r"(?m)^defaults:\n  run:\n(?:    #.*\n)*    shell: bash$", wf) is not None and shells == ["bash"],
       "wf-bash", "‏`shell: bash` صراحةً ولا خطوةَ تغيّره: ‏pipefail", shells)
gen = runs(gen_step)
report(gen.index("fetch_docs_media.py") < gen.index("make_docs_video.py") if "make_docs_video.py" in gen and
       "fetch_docs_media.py" in gen else False, "wf-fetch-first", "فيديو القفل يُجلَب قبل التوليد: الأداةُ تبني الموقع")
report('--input "$NAMES"' in which and "NAMES: ${{ inputs.names }}" in which_step
       and 'sha=$(git rev-parse HEAD)' in which and 'echo "GEN_SHA=$sha" >> "$GITHUB_ENV"' in which
       and '--sha "$sha"' in which, "wf-names-env",
       "الأسماءُ من المُدخَل تمرّ بالسكربت وتُفحص، والرأسُ الذي وُلِّد منه يبقى للإيداع", which)

print("─── %d/%d ───" % (ran - bad, TOTAL))
if ran != TOTAL:
    print("  ❌ جرت %d حالة، والمتوقَّع %d: حالةٌ سقطت أو أُضيفت بلا عدّ" % (ran, TOTAL))
    sys.exit(1)
sys.exit(1 if bad else 0)
