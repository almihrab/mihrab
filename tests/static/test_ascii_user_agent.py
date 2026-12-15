# -*- coding: utf-8 -*-
"""[UA-01] ترويسةُ User-Agent بالاسم اللاتينيّ: لا اسمَ عربيًّا في ترويسة HTTP.

  ‏(١) ‏`patch_ascii_user_agent.py` على شجرة VSCodium من لقطة L1 لكلّ نظام، بنهايات LF وCRLF: لا يبقى
      ‏`appName` ولا `nameLong` في ترويسة، والوسمُ بعدده في كلّ ملفّ، ولم يتغيّر سطرٌ غيرُ سطور الترويسة،
      و`env.appName` خارجها باقٍ، والمرّةُ الثانيةُ لا تغيّر. و`nameShort` يُقرأ من product-overrides ولاتينيّ.
  ‏(٢) ما لا يُرقَّع: موضعٌ ناقصٌ أو زائد، ونصفُ ترقيع، واسمٌ غيرُ لاتينيّ — فشلٌ بلا كتابة.
  ‏(٣) بوّابة (ي-5) في build.sh: في المستوى الأعلى بعد (ي-4)، وتُشغَّل على حزمٍ مصنوعة. الشكلُ القديمُ مقيسٌ
      على بناءٍ حقيقيّ، والمرقَّعُ مستنتَجٌ منه (يقيسه بناءُ CI بالبوّابة نفسِها): المرقَّعةُ تمرّ، وأيُّ ترويسةٍ
      يبدأ قالبُها بـappName/nameLong في أيّ حزمةٍ تُسقط، وحزمةٌ بلا الترويسة اللاتينيّة تُسقط (لا «نظيفةٌ» على لا شيء).

    python tests/static/test_ascii_user_agent.py
"""
import difflib
import importlib.util
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
SNAP = os.path.join(ROOT, "tests", "apply", "snapshot")


def _load(name, path):
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.dont_write_bytecode = _dwb


P = _load("_ascii_user_agent", os.path.join(ROOT, "build", "patch_ascii_user_agent.py"))
VT = _load("_vscodium_tree", os.path.join(ROOT, "tests", "apply", "vscodium_tree.py"))
JSON, ACCOUNT, FLOWS, SERVER, MCP = P.FILES
WANT = {JSON: 1, ACCOUNT: 1, FLOWS: 1, SERVER: 3, MCP: 1}
# ترويسةٌ من الاسم الطويل، بأيّ قارئ: ما تبحث عنه البوّابةُ في الحزمة، هنا في المصدر.
LONG_UA = re.compile(r"'[Uu]ser-[Aa]gent':\s*`\$\{[\w.]*\.(appName|nameLong)\}")

ran = bad = 0


def report(ok, label, detail=""):
    global ran, bad
    ran += 1
    if not ok:
        bad += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok or not detail else " — " + str(detail)))


def _pristine(rel):
    with open(os.path.join(SNAP, *rel.split("/")), encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n")


def _diff(before, after):
    """(المحذوف، المضاف) سطرًا سطرًا."""
    d = list(difflib.ndiff(before.split("\n"), after.split("\n")))
    return [l[2:] for l in d if l.startswith("- ")], [l[2:] for l in d if l.startswith("+ ")]


NAME = P.name_short()
report(NAME == "Mihrab", "‏nameShort من product-overrides هو «Mihrab»", NAME)

# ── (١) على شجرة VSCodium ─────────────────────────────────────────────────────
print("── (١) المرقِّعُ على شجرة VSCodium من اللقطة ──")
for os_name in VT.OSES:
    trees = VT.build_from_snapshot(SNAP, ROOT, list(P.FILES), _pristine, os_name)
    for rel in P.FILES:
        base = trees[rel]
        short = rel.rsplit("/", 1)[1]
        if base is None:
            report(False, f"[{os_name}] {short} في الشجرة")
            continue
        report(len(LONG_UA.findall(base)) == WANT[rel], f"[{os_name}] {short}: الترويسةُ العربيّة {WANT[rel]} مرّةً قبل الترقيع",
               len(LONG_UA.findall(base)))
        for eol in ("\n", "\r\n"):
            tag = f"[{os_name}·{'CRLF' if eol != chr(10) else 'LF'}] {short}"
            src = base.replace("\n", eol)
            new, why = P.apply_text(rel, src, NAME)
            report(why is None and new is not None, f"{tag} طُبِّق", why)
            if new is None:
                continue
            report(not LONG_UA.search(new), f"{tag} لا ترويسةَ من appName ولا nameLong")
            report(new.count(P.MARK) == WANT[rel], f"{tag} الوسمُ {WANT[rel]} مرّة", new.count(P.MARK))
            gone, added = _diff(src.replace(eol, "\n"), new.replace(eol, "\n"))
            report(len(gone) == len(added) == WANT[rel] and all(LONG_UA.search(l) for l in gone)
                   and all(P.MARK in l for l in added), f"{tag} لم يتغيّر غيرُ سطور الترويسة", (gone[:1], added[:1]))
            # وكلُّ سطرٍ جديدٍ هو القديمُ بعينه إلّا الاسم: القارئُ (‏env أو vscode.env أو product) والمضيفُ باقيان.
            expect_added = [re.sub(r"\$\{[\w.]+\.appName\} \(", NAME + " (", l).replace(".nameLong}", ".nameShort}")
                            for l in gone]
            report([l.replace(P.MARK, "") for l in added] == expect_added, f"{tag} لم يتغيّر في السطر غيرُ الاسم",
                   (added[:1], expect_added[:1]))
            if rel == MCP:
                report("`${product.nameShort}/${product.version}`" in new, f"{tag} ‏MCP من nameShort")
            else:
                report(f"`{NAME} (${{" in new, f"{tag} الاسمُ اللاتينيّ قبل appHost")
            if rel in (JSON, FLOWS):
                # ‏appName خارج الترويسة يبقى (وصفُ الرمز الشخصيّ في flows.ts): الرقعةُ لا تمسّ إلّا الترويسة.
                report(base.count("appName") - WANT[rel] == new.count("appName"), f"{tag} ‏appName خارج الترويسة باقٍ")
            out = new
            same_eol = ("\r" not in out) if eol == "\n" else (out.count("\n") == out.count("\r\n"))
            report(same_eol, f"{tag} نهاياتُ الأسطر كما دخلت")
            again, w = P.apply_text(rel, new, NAME)
            report(w == "skip" and again == new, f"{tag} المرّةُ الثانيةُ لا تغيّر")

# ── (٢) ما لا يُرقَّع ─────────────────────────────────────────────────────────
print("── (٢) ما لا يُرقَّع: فشلٌ بلا كتابة ──")
srv, js, mcp = _pristine(SERVER), _pristine(JSON), _pristine(MCP)
ua = "'User-Agent': `${vscode.env.appName} (${vscode.env.appHost})`"
CASES = [
    ("githubServer: موضعٌ ثالثٌ غائب (منبعٌ تغيّر)", SERVER, srv.replace(ua, "'User-Agent': 'x'", 1), "تغيّر المنبع"),
    ("githubServer: موضعٌ رابع", SERVER, srv + "\n// " + ua + "\n", "تغيّر المنبع"),
    ("jsonClientMain: لا ترويسة", JSON, js.replace("${env.appName} (", "${env.appHost} ("), "تغيّر المنبع"),
    ("extHostMcp: الترويسةُ صارت بقارئٍ آخر", MCP, mcp.replace("${product.nameLong}/", "${this.product.nameLong}/"),
     "تغيّر المنبع"),
    ("نصفُ ترقيع: الوسمُ والقديمُ معًا", SERVER, "// " + P.MARK + "\n" + srv, "نصفُ ترقيع"),
    ("نصفُ ترقيع: وسمٌ ناقص", SERVER, P.apply_text(SERVER, srv, NAME)[0].replace(P.MARK, "", 1), "نصفُ ترقيع"),
    ("نصفُ ترقيع: الوسمُ بعدده والقديمُ باقٍ", JSON,
     P.apply_text(JSON, js, NAME)[0] + "\n// " + "'User-Agent': `${env.appName} (${env.appHost})`" + "\n", "نصفُ ترقيع"),
    ("مرقَّعٌ سلفًا باسمٍ آخر", JSON, P.apply_text(JSON, js, "Other")[0], "باسمٍ غيرِ"),
    ("مرقَّعٌ وأحدُ المواضع الثلاثة باسمٍ آخر", SERVER,
     P.apply_text(SERVER, srv, NAME)[0].replace("`" + NAME + " (", "`Other (", 1), "باسمٍ غيرِ"),
    ("‏MCP مرقَّعٌ والقارئُ nameLong عاد", MCP, P.apply_text(MCP, mcp, NAME)[0].replace(".nameShort}/", ".nameLong}/"),
     "باسمٍ غيرِ"),
]
for label, rel, text, expect in CASES:
    new, why = P.apply_text(rel, text, NAME)
    report(new is None and why and expect in why, label, why)

d = tempfile.mkdtemp(prefix="mihrab_ua01_")
try:
    for bad_name in ("محراب", "Mih`rab", "${x}", ""):
        p = os.path.join(d, "product.json")
        with open(p, "w", encoding="utf-8") as f:
            f.write('{"nameShort": %s}' % __import__("json").dumps(bad_name))
        try:
            P.name_short(p)
            report(False, f"اسمٌ غيرُ لاتينيّ بسيط يُرفض: {bad_name!r}")
        except ValueError:
            report(True, f"اسمٌ غيرُ لاتينيّ بسيط يُرفض: {bad_name!r}")
    PATCHER = os.path.join(ROOT, "build", "patch_ascii_user_agent.py")

    def _tree(root, override=None):
        for rel in P.FILES:
            p = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(p), exist_ok=True)
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write((override or {}).get(rel, _pristine(rel)))

    def _disk(root, rel):
        with open(os.path.join(root, *rel.split("/")), encoding="utf-8", newline="") as f:
            return f.read()

    # وعلى القرص نجاحًا: كلُّ ملفٍّ كما يكتبه apply_text، والمرّةُ الثانيةُ تخرج بـ0 ولا تغيّر.
    ok_dir = os.path.join(d, "ok")
    _tree(ok_dir)
    r = subprocess.run([sys.executable, PATCHER, ok_dir], capture_output=True, text=True, encoding="utf-8")
    first = {rel: _disk(ok_dir, rel) for rel in P.FILES}
    report(r.returncode == 0 and all(first[rel] == P.apply_text(rel, _pristine(rel), NAME)[0] for rel in P.FILES),
           "على القرص: المرقِّعُ يخرج بـ0 وكلُّ ملفٍّ مكتوبٌ كما يُرقِّعه apply_text", f"خرج {r.returncode} · {r.stderr.strip()[:120]}")
    r = subprocess.run([sys.executable, PATCHER, ok_dir], capture_output=True, text=True, encoding="utf-8")
    report(r.returncode == 0 and r.stdout.count("مُرقَّع مسبقًا") == len(P.FILES)
           and all(_disk(ok_dir, rel) == first[rel] for rel in P.FILES),
           "على القرص: المرّةُ الثانيةُ تخرج بـ0 وتتخطّى الملفّاتِ كلَّها ولا تغيّرها", f"خرج {r.returncode}")

    # وعلى القرص فشلًا: ملفٌّ يفشل لا يُكتَب، والمرقِّعُ يخرج بـ1، ولا يبقى .tmp — والملفّاتُ السليمةُ تُرقَّع.
    for rel in P.FILES:
        p = os.path.join(d, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8", newline="") as f:
            f.write(srv.replace(ua, "'User-Agent': 'x'", 1) if rel == SERVER else _pristine(rel))
    r = subprocess.run([sys.executable, PATCHER, d],
                       capture_output=True, text=True, encoding="utf-8")
    with open(os.path.join(d, *SERVER.split("/")), encoding="utf-8", newline="") as f:
        srv_after = f.read()
    leftovers = [n for _d, _s, fs in os.walk(d) for n in fs if n.endswith(".tmp")]
    report(r.returncode == 1 and P.MARK not in srv_after and "[UA-01]" in r.stderr and not leftovers,
           "على القرص: ملفٌّ ناقصٌ يُسقط المرقِّعَ (خرج 1) ولا يُكتَب، ولا يبقى .tmp",
           f"خرج {r.returncode} · {r.stderr.strip()[:120]}")
    others = [rel for rel in P.FILES if rel != SERVER and P.MARK not in _disk(d, rel)]
    report(not others, "على القرص: الملفّاتُ السليمةُ تُرقَّع وإن فشل غيرُها (تُعرف كلُّ المشكلات في جولةٍ واحدة)", others)
    r = subprocess.run([sys.executable, os.path.join(ROOT, "build", "patch_ascii_user_agent.py")],
                       capture_output=True, text=True, encoding="utf-8")
    report(r.returncode == 2 and "الاستعمال" in r.stderr, "بلا وسيط: رسالةُ الاستعمال وخرج 2", r.returncode)
finally:
    shutil.rmtree(d, ignore_errors=True)

# ── (٣) بوّابة (ي-5) في build.sh ─────────────────────────────────────────────
print("── (٣) بوّابةُ الحزمة (ي-5) تُشغَّل ──")
with open(os.path.join(ROOT, "build", "build.sh"), encoding="utf-8") as f:
    sh = f.read()
m4 = re.search(r"^# ── \(ي-4\).*?\n.*?^done\n", sh, re.M | re.S)
m = re.search(r"^# ── \(ي-5\).*?\n(.*?)(?=^# ── )", sh, re.M | re.S)
report(bool(m), "كتلةُ (ي-5) موجودةٌ في build.sh")
bash = shutil.which("bash")
if m and not bash:
    report(False, "لا bash لتشغيل الكتلة")
elif m:
    gate = m.group(1)
    report("exit 1" in gate and gate.count("[UA-01]") >= 3, "الكتلةُ تُسقط البناءَ برسائل [UA-01]")
    report('"$_ua_json"' in gate and '"$_ua_host"' in gate, "الكتلةُ المستخرَجةُ كاملة: فيها الفحصان الموجبان")
    sys.path.insert(0, os.path.join(ROOT, "tests", "static"))
    from lint_checks._sh import _sh_block_depths  # noqa: E402
    head = sh[:m.start()].count("\n")
    _end, depths, _neg = _sh_block_depths(sh)
    span = range(head, head + 1 + gate.count("\n"))
    lines = sh.split("\n")
    nested = [i + 1 for i in span if lines[i][:1] not in ("", " ", "\t", "#")
              and not re.match(r"(fi|done)\b", lines[i]) and depths[i] != 0]  # ‏fi/done يُغلقان ما فُتح في الكتلة
    report(depths[head] == 0 and not nested, "الكتلةُ في المستوى الأعلى من build.sh: كلُّ سطرٍ يبدأ عمودَه الأوّل بعمق 0",
           nested[:3])
    report(bool(m4) and m4.end() <= m.start(), "الكتلةُ بعد (ي-4)، أي بعد ضبط مجلّدات الحزم")

    # الأشكالُ المصغَّرة: القديمةُ كما قِيست في بناءٍ حقيقيّ (1.143.18337)، والمرقَّعةُ مستنتَجةٌ منها ويقيسها بناءُ CI.
    # والقارئُ اسمٌ قصيرٌ يختاره المصغِّر.
    JSON_JS = "extensions/json-language-features/client/dist/node/jsonClientMain.js"
    GH_JS = "extensions/github-authentication/dist/extension.js"
    HOST_JS = "out/vs/workbench/api/node/extensionHostProcess.js"
    WORKER_JS = "out/vs/workbench/api/worker/extensionHostWorkerMain.js"
    OLD_EXT = 'headers:{"User-Agent":`${ba.env.appName} (${ba.env.appHost})`}'
    NEW_EXT = 'headers:{"User-Agent":`Mihrab (${ba.env.appHost})`}'
    OLD_MCP = 'let d={...o.transportHeaders,"user-agent":`${_r.nameLong}/${_r.version}`}'
    NEW_MCP = 'let d={...o.transportHeaders,"user-agent":`${_r.nameShort}/${_r.version}`}'
    GOOD = {JSON_JS: NEW_EXT, GH_JS: NEW_EXT, HOST_JS: NEW_MCP, WORKER_JS: NEW_MCP}
    # ‏بلا تصغير: مسافةٌ وتعليقُ الوسم قبل القالب — يمرّ، فلا سقوطَ كاذبٌ إن بقي التعليق.
    SPACED = {**GOOD, JSON_JS: 'headers:{"User-Agent": /* mihrab-ascii-user-agent */ `Mihrab (${ba.env.appHost})`}',
              HOST_JS: '"user-agent": /* mihrab-ascii-user-agent */ `${$e.nameShort}/${$e.version}`'}

    def run_gate(app, web=None, static=None, grep_fails=False):
        d = tempfile.mkdtemp(prefix="mihrab_ua01_gate_")
        try:
            for top, files in (("app", app), ("web", web if isinstance(web, dict) else {}),
                               ("static", static if isinstance(static, dict) else {})):
                for rel, body in files.items():
                    p = os.path.join(d, top, *rel.split("/"))
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p, "w", encoding="utf-8") as f:
                        f.write(body)
            env = dict(os.environ, APP_DIR=d.replace("\\", "/") + "/app")
            env.pop("WEB_DIR", None)
            env.pop("STATIC_DIR", None)
            if grep_fails:  # ‏grep لا يستطيع القراءة (خرج 2): لا يُعَدّ «نظيفًا»
                b = os.path.join(d, "bin")
                os.makedirs(b)
                with open(os.path.join(b, "grep"), "w", encoding="utf-8", newline="\n") as f:
                    f.write("#!/bin/sh\nexit 2\n")
                os.chmod(os.path.join(b, "grep"), 0o755)
                env["PATH"] = b + os.pathsep + env.get("PATH", "")
            for name, val, top in (("WEB_DIR", web, "web"), ("STATIC_DIR", static, "static")):
                if val is not None:  # "missing": المتغيّرُ مضبوطٌ والمجلّدُ غائب
                    env[name] = d.replace("\\", "/") + "/" + top
            r = subprocess.run([bash, "-c", "set -euo pipefail\n" + gate], env=env, capture_output=True, text=True, encoding="utf-8")
            return r.returncode, r.stderr
        finally:
            shutil.rmtree(d, ignore_errors=True)

    LONG = "من الاسم الطويل"  # رسالةُ البوّابة عن الترويسة العربيّة، لا رسالتُها عن غياب الترويسة اللاتينيّة
    GATE = [
        ("الحزمةُ المرقَّعة ⇒ تمرّ", GOOD, None, None, 0, ""),
        ("المرقَّعةُ مع حزمتَي ويبٍ نظيفتين ⇒ تمرّ", GOOD, {"out/x.js": "a.b=1;"}, {"out/x.js": "a.b=1;"}, 0, ""),
        ("بلا تصغير (مسافةٌ وتعليقُ الوسم، وقارئٌ بـ$) ⇒ تمرّ", SPACED, None, None, 0, ""),
        ("امتدادُ JSON بالاسم الطويل ⇒ تُسقط", {**GOOD, JSON_JS: OLD_EXT}, None, None, 1, (LONG, "jsonClientMain.js")),
        ("امتدادُ GitHub بالاسم الطويل ⇒ تُسقط", {**GOOD, GH_JS: OLD_EXT}, None, None, 1, (LONG, "github-authentication")),
        ("عاملُ مضيف الامتدادات بـnameLong ⇒ تُسقط", {**GOOD, WORKER_JS: OLD_MCP}, None, None, 1,
         (LONG, "extensionHostWorkerMain")),
        ("موضعٌ جديدٌ في امتدادٍ آخر ⇒ تُسقط", {**GOOD, "extensions/new/dist/a.js": OLD_EXT}, None, None, 1,
         (LONG, "extensions/new")),
        ("ترويسةٌ بعلامتَي تنصيصٍ مفردتين ⇒ تُسقط", {**GOOD, "out/y.js": "headers:{'User-Agent':`${e.appName}`}"}, None, None, 1,
         (LONG, "out/y.js")),
        ("ترويسةٌ بمسافةٍ بعد النقطتين وقارئٍ بـ$ ⇒ تُسقط", {**GOOD, "out/s.js": 'h={"User-Agent": `${$e.appName} (x)`}'},
         None, None, 1, (LONG, "out/s.js")),
        ("ترويسةٌ عربيّةٌ في حزمة الويب ⇒ تُسقط", GOOD, {"out/z.js": OLD_EXT}, None, 1, (LONG, "web/out/z.js")),
        ("ترويسةٌ عربيّةٌ في الحزمة الثابتة ⇒ تُسقط", GOOD, None, {"out/z.js": OLD_EXT}, 1, (LONG, "static/out/z.js")),
        ("ما في node_modules لا يُقرأ ⇒ تمرّ", {**GOOD, "node_modules/p/i.js": OLD_EXT}, None, None, 0, ""),
        ("لا امتدادَ JSON ⇒ تُسقط (لا «نظيفة» على لا شيء)", {k: v for k, v in GOOD.items() if k != JSON_JS}, None, None, 1,
         "jsonClientMain.js"),
        ("امتدادُ JSON باسمٍ عربيٍّ حرفيّ ⇒ تُسقط", {**GOOD, JSON_JS: 'headers:{"User-Agent":`محراب (${ba.env.appHost})`}'},
         None, None, 1, "jsonClientMain.js"),
        ("مضيفُ الامتدادات بلا nameShort ⇒ تُسقط", {**GOOD, HOST_JS: "a.b=1;"}, None, None, 1, "extensionHostProcess.js"),
        ("‏WEB_DIR مضبوطٌ بلا مجلّد ⇒ تُسقط", GOOD, "missing", None, 1, "لا مجلّدَ"),
        ("‏STATIC_DIR مضبوطٌ بلا مجلّد ⇒ تُسقط", GOOD, None, "missing", 1, "لا مجلّدَ"),
    ]
    for label, app, web, static, code, needle in GATE:
        rc, err = run_gate(app, web, static)
        needles = needle if isinstance(needle, tuple) else (needle,)
        report(rc == code and all(n in err for n in needles), label, f"خرج {rc} · {err.strip()[:140]}")
    rc, err = run_gate(GOOD, grep_fails=True)
    report(rc == 1 and "تعذّرت قراءةُ" in err, "‏grep لا يستطيع القراءة (خرج 2) ⇒ تُسقط، لا «نظيفة»", f"خرج {rc} · {err.strip()[:140]}")

print(f"─── {ran - bad}/{ran} نجحت ───")
sys.exit(1 if bad else 0)
