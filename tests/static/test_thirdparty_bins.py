# -*- coding: utf-8 -*-
"""[SIGN-03] ثنائيّاتُ الأطراف الأخرى تُشحن كما وصلت: لا `rcedit` باسمنا على `rg.exe` و`*.node`.

  ‏(١) ‏`patch_win_metadata.py` على `gulpfile.vscode.ts` و`gulpfile.reh.ts` من لقطة L1، بنهايات LF وCRLF: نداءُ
      ‏`patchWin32DependenciesTask(...)` يسقط من موضعه، والدالّةُ باقيةٌ مُشارًا إليها (‏`noUnusedLocals`)، والمرّةُ
      الثانيةُ لا تغيّر. ومرساةٌ مكرَّرةٌ أو غائبة، أو وسمٌ من نسخةٍ قبل [SIGN-03]، أو السطران معًا ⇐ فشلٌ بلا كتابة.
  ‏(٢) ‏`tests/bundle/thirdparty_bins.py` على حزمةٍ وشجرةِ مصدرٍ مصنوعتين وقارئٍ بديل: كلُّ قاعدةٍ تُسقط حالتَها
      باسمها (ومنها بايتٌ واحدٌ تغيّر والحجمُ ثابت، وبعد أوّل ميغابايت)، والسليمُ يمرّ (ومنه ملفٌّ يحمل اسمَ
      «Microsoft» أو «VSCodium» بحقٍّ وبايتاتُه بايتاتُ نظيره)، والنظيرُ الثابتُ في المصدر يُقدَّم على `.build`.
  ‏(٣) أنماطُ الحارس هي أنماطُ مهمّة المنبع في اللقطة نفسِها — ما كانت تختمه هو ما يُقاس.
  ‏(٤) ‏CI: خطوةُ L2 تسمّي شجرةَ المصدر وتشترطها (‏`MIHRAB_TREE_ROOT` · `MIHRAB_REQUIRE_TREE`).
  ‏(٥) توصيلُ الحارس في `check_injected.py` يُقرأ بـast (‏L2 يحتاج بناءً): مسجَّلٌ بـ`@check`، ويمرّر الحزمةَ والشجرةَ
      والاشتراط، وغيابُ PowerShell مع الاشتراط فشل، واسما المتغيّرَين هما ما ترفعه الخطوة.
  ‏(٦) ‏`code.iss`: الملفّاتُ تُكتب بلا مقارنة نُسَخ (‏`ignoreversion`)، فالترقيةُ تبدّل المختومةَ بأصولها.

    python tests/static/test_thirdparty_bins.py
"""
import ast
import contextlib
import importlib.util
import io
import os
import pathlib
import re
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
SNAP = os.path.join(ROOT, "tests", "apply", "snapshot")
GULPS = ("build/gulpfile.vscode.ts", "build/gulpfile.reh.ts")


def _load(name, path):
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec = importlib.util.spec_from_file_location(name, path)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    finally:
        sys.dont_write_bytecode = _dwb


META = _load("_win_metadata", os.path.join(ROOT, "build", "patch_win_metadata.py"))
T = _load("_thirdparty_bins", os.path.join(ROOT, "tests", "bundle", "thirdparty_bins.py"))

ran = bad = 0


def report(ok, label, detail=""):
    global ran, bad
    ran += 1
    if not ok:
        bad += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok or not detail else " — " + str(detail)))


def _rw(path, text=None):
    if text is None:
        with io.open(path, encoding="utf-8", newline="") as f:
            return f.read()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with io.open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def _patch(rel, text):
    """⇐ (نجح، النصّ بعده، الخطأ) لمرقِّع الملفّ `rel` على نصٍّ في شجرةٍ مؤقّتة."""
    edits = next(e for r, _m, e in META.FILES if r == rel)
    with tempfile.TemporaryDirectory() as root:
        p = os.path.join(root, *rel.split("/"))
        _rw(p, text)
        err = io.StringIO()
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(err):
            ok = META._apply(root, rel, META.MARK, edits)
        return ok, _rw(p), err.getvalue()


CALL = "patchWin32DependenciesTask(destinationFolderName)"
DEF = "function patchWin32DependenciesTask("

# ── (١) المرقِّع على اللقطة ──
for rel in GULPS:
    snap = _rw(os.path.join(SNAP, *rel.split("/")))
    report(snap.count(CALL) == 1 and snap.count(DEF) == 1, f"{rel} في اللقطة: نداءٌ واحدٌ ودالّةٌ واحدة",
           f"نداء ×{snap.count(CALL)} · دالّة ×{snap.count(DEF)}")
    for eol in ("\n", "\r\n"):
        src = snap.replace("\r\n", "\n").replace("\n", eol)
        ok, out, err = _patch(rel, src)
        tag = f"{rel} ({'CRLF' if eol == chr(13) + chr(10) else 'LF'})"
        uses = re.findall(r"\bpatchWin32DependenciesTask\b(.?)", out)
        report(ok and CALL not in out and out.count(DEF) == 1 and out.count(META._NO_CALL) == 1
               and sorted(uses) == ["(", ";"],
               f"{tag}: النداءُ ساقط، والدالّةُ باقيةٌ مُشارًا إليها مرّةً", f"نجح={ok} · {uses} · {err!r}")
        # في موضع النداء نفسِه: داخل `if (platform === 'win32') {` والسطرُ بعده يغلقه.
        lines = out.split(eol)
        i = next((k for k, l in enumerate(lines) if META._NO_CALL in l), None)
        report(i is not None and lines[i - 1].strip() == "if (platform === 'win32') {"
               and lines[i + 1].strip() == "}", f"{tag}: في موضع النداء داخل فرع win32",
               lines[i - 1:i + 2] if i else "لا سطر")
        report(out.count("\r\n") == (out.count("\n") if eol == "\r\n" else 0), f"{tag}: النهاياتُ كما وُجدت")
        ok2, out2, _e = _patch(rel, out)
        report(ok2 and out2 == out, f"{tag}: المرّةُ الثانيةُ لا تغيّر")

for rel in GULPS:
    snap = _rw(os.path.join(SNAP, *rel.split("/")))
    call_line = "packageTasks.push(" + CALL + ");"
    _ok, patched, _e = _patch(rel, snap)
    both = patched.replace(META._NO_CALL, META._NO_CALL + "\n" + call_line, 1)
    for label, text in (("مرساةٌ مكرَّرة", snap.replace(call_line, call_line + "\n" + call_line, 1)),
                        ("مرساةٌ غائبة", snap.replace(call_line, "packageTasks.push(otherTask());", 1)),
                        ("وسمٌ من نسخةٍ قبل [SIGN-03] والنداءُ باقٍ",
                         snap.replace("'CompanyName': ", "'CompanyName': /* " + META.MARK + " */ ", 1)),
                        ("السطران معًا (الجديدُ والنداءُ القديم)", both)):
        ok, out, err = _patch(rel, text)
        # الحالتان الأخيرتان يرفضهما المسبار، فرسالتُه تقول الوسم.
        stale = label.startswith(("وسمٌ", "السطران"))
        report(not ok and out == text and bool(err) and ("[SIGN-03]" in err or not stale),
               f"{rel}: {label} ⇐ فشلٌ بلا كتابة", f"نجح={ok} · {err!r}")

# ── (٢) قواعدُ الحارس ──
NM = os.path.join("resources", "app", "node_modules.asar.unpacked")
EXT = os.path.join("resources", "app", "extensions")
MSAL = os.path.join("microsoft-authentication", "dist", "msal-node-runtime.node")
JSD = os.path.join("ms-vscode.js-debug", "src", "win32-app-container-tokens.win32-x64-msvc-X.node")
FILES = {  # المسار في الحزمة ⇐ مسارُ نظيره في شجرة المصدر
    os.path.join(NM, "node-pty", "build", "Release", "conpty.node"): os.path.join("node_modules", "node-pty", "build", "Release", "conpty.node"),
    os.path.join(NM, "@vscode", "ripgrep-universal", "bin", "win32-x64", "rg.exe"): os.path.join("node_modules", "@vscode", "ripgrep-universal", "bin", "win32-x64", "rg.exe"),
    os.path.join(EXT, MSAL): os.path.join("extensions", MSAL),             # نظيرٌ ثابتٌ في المصدر
    os.path.join(EXT, JSD): os.path.join(".build", "extensions", JSD),     # نظيرُه في .build وحده
}
EMPTY = {k: "" for k in T.FIELDS}


def _flip_last(b):
    return b[:-1] + bytes([b[-1] ^ 0xFF])


def _case(fields=None, mutate=None, how=lambda b: b + b"!", size=64, src=True, require=True, drop_src=None,
          files=FILES, extra_src=None):
    """⇐ (العدد، العيوب) على حزمةٍ وشجرةٍ مصنوعتين. ‏`fields`: {اسمُ الملفّ: حقول}، و`mutate`: ملفٌّ تُغيَّر بايتاتُه
    في الحزمة بـ`how`، و`extra_src`: {مسارٌ في المصدر: بايتات} يُكتب فوق ما سبق."""
    with tempfile.TemporaryDirectory() as tmp:
        dist, root = os.path.join(tmp, "dist"), os.path.join(tmp, "vscode")
        writes = []
        for k, (rel, srel) in enumerate(files.items()):
            body = b"MZ" + bytes([k + 1]) * size
            writes.append((dist, rel, how(body) if mutate and rel.endswith(mutate) else body))
            if not (drop_src and rel.endswith(drop_src)):
                writes.append((root, srel, body))
        writes += [(root, r, b) for r, b in (extra_src or {}).items()]
        writes.append((dist, "Mihrab.exe", b"MZ"))  # لنا: لا يقيسه هذا الحارس
        for base, r, b in writes:
            os.makedirs(os.path.dirname(os.path.join(base, r)) or base, exist_ok=True)
            with open(os.path.join(base, r), "wb") as f:
                f.write(b)

        def reader(path):
            name = os.path.basename(path)
            return fields[name] if fields and name in fields else dict(EMPTY)
        return T.problems(dist, root if src else None, reader, require)


n, got = _case()
report(n == 4 and got == [], "السليم: أربعةُ ملفّاتٍ بلا بياناتٍ وبايتاتُها بايتاتُ نظائرها", (n, got))
n, got = _case(fields={"msal-node-runtime.node": dict(EMPTY, CompanyName="Microsoft Corporation",
                                                       LegalCopyright="© Microsoft Corporation")})
report(got == [], "ملفٌّ يحمل اسمَ مايكروسوفت بحقٍّ وبايتاتُه بايتاتُ نظيره يمرّ", got)
n, got = _case(fields={"rg.exe": dict(EMPTY, CompanyName="VSCodium", LegalCopyright="Copyright (C) VSCodium")})
report(got == [], "ملفٌّ يحمل اسمَ VSCodium بحقٍّ وبايتاتُه بايتاتُ نظيره يمرّ", got)
for field, value, needle in (("CompanyName", "Mihrab", "mihrab"), ("ProductName", "محراب", "محراب"),
                             ("FileDescription", "محراب", "محراب"), ("CompanyName", "MIHRAB", "mihrab")):
    n, got = _case(fields={"rg.exe": dict(EMPTY, **{field: value})})
    report(len(got) == 1 and "rg.exe" in got[0] and field in got[0] and needle in got[0],
           f"‏{field} = {value!r} على rg.exe ⇐ عيبٌ واحدٌ ولو طابقت البايتات", got)
vsc = {"rg.exe": dict(EMPTY, LegalCopyright="Copyright (C) 2026 VSCodium")}
for label, kw in (("لا شجرةَ مصدر", dict(src=False, require=False)),
                  ("لا نظيرَ للملفّ", dict(drop_src="rg.exe", require=False))):
    n, got = _case(fields=vsc, **kw)
    report(len(got) == 1 and "rg.exe" in got[0] and "vscodium" in got[0],
           f"‏VSCodium بلا مطابقة بايتات ({label}) ⇐ عيب", got)
for label, kw in (("بايتٌ زائدٌ في آخره", {}),
                  ("بايتٌ واحدٌ والحجمُ ثابت", dict(how=_flip_last)),
                  ("بايتٌ واحدٌ بعد أوّل ميغابايت والحجمُ ثابت", dict(how=_flip_last, size=(1 << 20) + 4096))):
    n, got = _case(mutate="conpty.node", **kw)
    report(len(got) == 1 and "conpty.node" in got[0] and "بايتيًّا" in got[0], f"بايتاتٌ تغيّرت بعد البناء ({label}) ⇐ عيب", got)
stable, built = os.path.join("extensions", MSAL), os.path.join(".build", "extensions", MSAL)
n, got = _case(extra_src={built: b"rebuilt"})
report(got == [], "النظيرُ الثابتُ أوّلًا: ‏.build/extensions أُعيد بناؤه بعد التغليف ولا يُسقط حزمةً سليمة", got)
n, got = _case(extra_src={stable: b"other", built: b"MZ" + bytes([3]) * 64})
report(len(got) == 1 and "msal" in got[0] and "بايتيًّا" in got[0],
       "النظيرُ الثابتُ أوّلًا: يُقارَن هو لا نسخةُ .build ولو طابقت", got)
n, got = _case(drop_src="rg.exe")
report(len(got) == 1 and "rg.exe" in got[0] and "لا نظيرَ" in got[0], "نظيرٌ غائبٌ في المصدر مع الاشتراط ⇐ عيب", got)
n, got = _case(drop_src="rg.exe", require=False)
report(got == [], "نظيرٌ غائبٌ بلا اشتراط ⇐ تُقاس الحقولُ وحدها", got)
n, got = _case(src=False)
report(len(got) == 1 and "الشجرةُ مطلوبة" in got[0], "لا شجرةَ مصدرٍ مع الاشتراط ⇐ عيبٌ واحدٌ معلَن", got)
n, got = _case(src=False, require=False, mutate="conpty.node")
report(got == [] and n == 4, "لا شجرةَ مصدرٍ بلا اشتراط ⇐ الحقولُ وحدها (والبايتاتُ لا تُقاس)", got)
n, got = _case(files={})
report(n == 0 and len(got) == 1 and "لا ثنائيَّ" in got[0], "حزمةٌ بلا ثنائيٍّ مساعد ⇐ عيب (الحارسُ لا يمرّ على العمى)", got)
n, got = _case(fields={"conpty.node": None})
report(len(got) == 1 and "conpty.node" in got[0] and "VERSIONINFO" in got[0], "قارئٌ لا يقرأ ملفًّا ⇐ عيبٌ لا تخطٍّ", got)

with tempfile.TemporaryDirectory() as tmp:
    want = ["a.node", "Y.NODE", "rg.exe", "TGREP.EXE", "x_explorer_command_arm64.dll", "OneAuthInterop.dll"]
    for nm in want + ["Mihrab.exe", "other.exe", "node.dll", "a.node.bak"]:
        with open(os.path.join(tmp, nm), "wb") as f:
            f.write(b"")
    found = T.find(tmp)
report(found == sorted(want), "‏find: أنماطُ المهمّة وحدها وبلا حالة، لا ملفّاتُنا ولا ما يشبهها", found)
for rel, want in ((os.path.join(NM, "a", "b.node"), [os.path.join("S", "node_modules", "a", "b.node")]),
                  (os.path.join("resources", "app", "node_modules", "@vscode", "ripgrep", "rg.exe"),
                   [os.path.join("S", "node_modules", "@vscode", "ripgrep", "rg.exe")]),
                  (os.path.join(EXT, "e", "x.node"), [os.path.join("S", "extensions", "e", "x.node"),
                                                      os.path.join("S", ".build", "extensions", "e", "x.node")]),
                  (os.path.join("bin", "x.node"), [])):
    got = T.candidates(rel, "S")
    report(got == want, f"‏candidates: {rel} ⇐ {want}", got)

# ── (٣) الأنماطُ أنماطُ المنبع: الحارسُ يقيس حزمةَ سطح المكتب، وبناءُ الخادم يختم بعضَها ──
for rel, same in ((GULPS[0], True), (GULPS[1], False)):
    snap = _rw(os.path.join(SNAP, *rel.split("/")))
    body = snap[snap.index(DEF):]
    body = body[:body.index("\n}\n") if "\n}\n" in body else len(body)]
    upstream = sorted(re.findall(r"glob\)?\('\*\*/([^']+)'", body))
    report(bool(upstream) and (upstream == sorted(T.PATTERNS) if same else set(upstream) <= set(T.PATTERNS)),
           f"أنماطُ المهمّة في {rel} " + ("= أنماطُ الحارس" if same else "⊆ أنماطِ الحارس"), (upstream, T.PATTERNS))

# ── (٤) خطوةُ CI: شجرةُ الحزمة صريحةٌ ومطلوبة ──
wf = _rw(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml"))
steps = re.split(r"\n(?=      - name: )", wf)
l2 = [s for s in steps if re.search(r"^        run: python tests/bundle/check_injected\.py\s*$", s, re.M)]
report(len(l2) == 1 and re.search(r"^          MIHRAB_REQUIRE_TREE: '1'\s*$", l2[0], re.M) is not None
       and re.search(r"^          MIHRAB_TREE_ROOT: \$\{\{ format\('\{0\}/\.upstream/vscode', github\.workspace\) \}\}\s*$",
                     l2[0], re.M) is not None,
       "خطوةُ L2 تشترط شجرةَ المصدر وتسمّيها (‏MIHRAB_REQUIRE_TREE · MIHRAB_TREE_ROOT)", len(l2))

# ── (٥) توصيلُ الحارس في check_injected.py (‏L2 لا يُشغَّل هنا: يحتاج بناءً) ──
CJ = _rw(os.path.join(ROOT, "tests", "bundle", "check_injected.py"))
tree = ast.parse(CJ)
fn = next((n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "_thirdparty_as_received"), None)
deco = [d for d in (fn.decorator_list if fn else []) if isinstance(d, ast.Call) and getattr(d.func, "id", "") == "check"]
report(len(deco) == 1 and any(k.arg == "win_only" and getattr(k.value, "value", None) is True for k in deco[0].keywords)
       and "[SIGN-03]" in getattr(deco[0].args[0], "value", ""),
       "‏_thirdparty_as_received مسجَّلٌ بـ@check(…[SIGN-03]…, win_only=True)")
calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call) and getattr(n.func, "attr", "") == "problems"] if fn else []
shape = [ast.unparse(a) for a in calls[0].args] if len(calls) == 1 else []
report(shape[:2] == ["DIST", "src"] and shape[2:3] == ["_version_fields_many(T.find(DIST))"] and shape[3:] == ["TREE_REQUIRED"],
       "‏_thirdparty_as_received ينادي problems(DIST, src, القارئ, TREE_REQUIRED)", shape)
asserts = [ast.unparse(n.test) for n in ast.walk(fn) if isinstance(n, ast.Assert)] if fn else []
report("not TREE_REQUIRED" in asserts, "غيابُ PowerShell مع الاشتراط فشلٌ لا تخطٍّ (‏assert not TREE_REQUIRED)", asserts)
report(re.search(r'^TREE_REQUIRED = os\.environ\.get\("MIHRAB_REQUIRE_TREE"\) == "1"$', CJ, re.M) is not None
       and re.search(r'^_TREE_ROOT = os\.environ\.get\("MIHRAB_TREE_ROOT"\) or ', CJ, re.M) is not None,
       "اسمُ المتغيّرَين في check_injected.py هو ما ترفعه خطوةُ L2")

# ── (٦) المثبِّتُ يكتب الملفّاتِ بلا مقارنة نُسَخ: ترقيةٌ من 1.143 تبدّل المختومةَ بالأصل ──
iss = _rw(os.path.join(SNAP, "build", "win32", "code.iss"))
src_all = [l for l in iss.splitlines() if l.startswith('Source: "*";')]
report(len(src_all) == 1 and "ignoreversion" in src_all[0], "‏code.iss: سطرُ `Source: \"*\"` يحمل ignoreversion", src_all)

print(("✅" if not bad else "❌") + " [SIGN-03] %d/%d" % (ran - bad, ran))
sys.exit(1 if bad else 0)
