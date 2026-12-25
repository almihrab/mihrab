# الحكم على جولة: python3 verdict.py log.txt [host.txt] [--strict-time]. يخرج بواحد إن نقص فحص مطلوب أو فشل.
import re, statistics, sys
args = [a for a in sys.argv[1:] if not a.startswith("--")]; device = "--device" in sys.argv; strict = device or "--strict-time" in sys.argv
lines = [m.groups() for m in (re.match(r"\[(\w*)\] (\d+) (.*)", l) for l in open(args[0], encoding="utf8")) if m]
host = [l.strip() for l in open(args[1], encoding="utf8")] if len(args) > 1 else None
FOLDER = ["links in place", "create, edit and save in editor", "new folder, rename, delete", "binary 3 MB round trip", "delete full folder without asking",
    "full folder intact, then deleted when asked", "delete the opened folder itself", "outside: read sibling folder", "outside: encoded parent", "outside: read through link",
    "outside: write through link", "outside: write through broken link", "outside: delete through link", "outside: move out", "outside: another folder id", "delete link, not its target",
    "workbench storage hidden from extensions", "bridge object in worker", "test port answers stage only", "webview limited to its roots", "webview with whole folder allowed", "webview with no roots",
    "worker cannot fetch folder addresses", "open untitled text", "markdown preview opened", "extensions active"]
NEED = {"set": ["write setting"], "get": ["setting kept"], "idle": ["extensions active"], "files": FOLDER, "picker": ["read host file"] + FOLDER,
    "again": ["folder kept after kill", "file content kept", "preview tab restored", "unsaved text restored"], "typing": ["arabic soft keyboard"], "store": ["install from Open VSX"]}
if device: NEED = {k: NEED[k] for k in ("set", "get", "idle", "files")}  # على الجهاز: اختيار المجلد باليد، والباقي آلي
SHOWN = ("files",) if device else ("files", "picker", "again"); INNER = ("files",) if device else ("files", "picker"); COLD = 30 if device else 5
HOST = ["files: outside untouched", "files: bytes on disk", "picker: ui test", "picker: outside untouched", "picker: bytes on disk", "typing: ui test", "app: no crash"]
bad, warn = [], []
said = lambda s, w: any(st == s and t.startswith(w) for st, _, t in lines)
for s, names in NEED.items():
    for n in names:
        if not any(st == s and re.match(re.escape("PASS " + n) + r"( \||$)", t) for st, _, t in lines): bad.append(f"{s}: {n}: " + next((t for st, _, t in lines if st == s and t.startswith("FAIL " + n)), "did not run"))
    if not said(s, "DONE"): bad.append(f"{s}: did not finish")
    if s != "store" and not said(s, "PASS offline"): bad.append(f"{s}: offline not proven")
for st, ms, t in lines:
    if t.startswith(("FAIL", "FATAL", "web process died")) and not any(t.startswith("FAIL " + n) for n in NEED.get(st, [])): bad.append(f"{st}: {t}")
    if "is unresponsive" in t and int(ms) > 30000: bad.append(f"{st}: extensions stopped responding at {ms} ms")
# النص في الصفحة لا يكفي: يجب أن يرسم على الشاشة
for s in SHOWN:
    d = [int(m[1]) for st, _, t in lines if st == s for m in [re.match(r"PREVIEW drawn=(\d+)", t)] if m]
    if not d or max(d) < 300: bad.append(f"{s}: preview not visible, drawn={d}")
# الإطار الرئيسي وحده يصل إلى الجسر: محاولة من webview، ومحاولة من الورشة نفسها داخل إطار
for s in INNER:
    for h in (r"\S+\.webview", "app"):
        if not any(st == s and re.match(rf"bridge REFUSED frame main=false host={h}$", t) for st, _, t in lines): bad.append(f"{s}: no refusal seen for host {h}")
for s in INNER:
    if not said(s, "PASS framed bridge"): bad.append(f"{s}: framed bridge not refused")
    if not any(st == s and re.match("workbench databases .*vscode", t) for st, _, t in lines): bad.append(f"{s}: control: workbench databases not seen from the workbench")
if any("same-origin iframe" in t for _, _, t in lines): bad.append("extension host shares the workbench origin")
if not device and not said("typing", "native field text=سل"): bad.append("typing: control: native field did not get the letters")
if device and [t for _, _, t in lines if t.startswith("outside contains")][-1:] != ["outside contains سر.txt"]: bad.append("outside changed, or not checked")
if host is not None:
    for n in HOST:
        if "PASS " + n not in host: bad.append("host: " + next((l for l in host if l.startswith("FAIL " + n.split(":")[0])), n + " missing"))
    bad += ["host: " + l for l in host if l.startswith("FAIL setup") or l.startswith("FAIL no ")]
def first(kind, stage): return next((int(m[1]) for st, _, t in lines if st == stage for m in [re.match(kind + r" (\d+) ms", t)] if m), None)
cold = [first("WORKBENCH", f"cold{i}") for i in range(1, COLD + 1)]
print("first launch after install:", first("WORKBENCH", "warm"), "ms | cold:", cold, "| files shown after kill:", first("FILES", "again"), "ms")
if None in cold: bad.append(f"cold: launch without a workbench {cold}")
else:
    slow = [c for c in cold if c > 10000]; print("cold median:", statistics.median(cold))
    if slow: (bad if strict else warn).append(f"cold: {len(slow)} of {COLD} over 10 s: {slow}")
for w in warn: print("SLOW (shared machine, not judged)", w)
for b in bad: print("NOT OK", b[:300])
print("VERDICT", "FAILED" if bad else "PASSED", f"({len(bad)} problems)"); sys.exit(bool(bad))
