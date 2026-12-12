# -*- coding: utf-8 -*-
"""[SIGN-02] بياناتُ مثبِّت ويندوز: ‏`ProductName` اللاتينيّ و`LegalCopyright`، من `patch_win_metadata.py`.

  ‏(١) المرقِّعُ على `code.iss` في لقطة L1، بنهايات LF وCRLF: سطرُ `VersionInfoProductName` وسطرُ `AppCopyright`
      مرّةً واحدةً كلٌّ، داخل قسم `[Setup]`، وسنةُ الحقوق سنةُ `electron.ts` في الشجرة نفسِها (مصدرِ سنة
      ‏`Mihrab.exe`)؛ والمرّةُ الثانيةُ لا تغيّر. وسنةٌ غائبةٌ أو مكرَّرة، أو وسمٌ من نسخةٍ أقدم ⇐ فشلٌ بلا كتابة.
  ‏(٢) ‏ISCC نفسُه حين يحضر على ويندوز: سكربتٌ بسطور الناشر المرقَّعة يُصرَّف، وتُقرأ بياناتُ المثبِّت الناتج بقارئ
      ويندوز وتُقاس بـ`check_installer.problems` — فيُرى ما يكتبه Inno فعلًا («(C)» ⇐ «©»). ومع
      ‏`MIHRAB_REQUIRE_UPSTREAM=1` على ويندوز غيابُه فشل، وعلى غيره يُتخطّى معلَنًا.
  ‏(٣) ‏`check_installer`: ‏`problems` على جدول (السليمُ يمرّ، وكلُّ حقلٍ خاطئٍ يُسقطه باسمه)، و`_parse` على خرج
      PowerShell (حشوٌ وCRLF، وسطورٌ ناقصة)، و`main` بقارئٍ بديل: رمزُ الخروج لكلّ حال.
  ‏(٤) خطوةُ CI: بعد التغليف، على ويندوز وحدَه، بمثبِّتٍ واحدٍ بالضبط، وبالسطر الذي يمرّر المثبِّتَ والإصدارَ
      المختومَ و`Mihrab.exe` المعماريّة.

    python tests/static/test_installer_meta.py
"""
import contextlib
import importlib.util
import io
import os
import pathlib
import re
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
REQUIRE = os.environ.get("MIHRAB_REQUIRE_UPSTREAM") == "1"
ISS = "build/win32/code.iss"

_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
_spec = importlib.util.spec_from_file_location("_check_installer", os.path.join(ROOT, "tests", "bundle", "check_installer.py"))
CI = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(CI)
sys.dont_write_bytecode = _dwb
META = CI.META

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


_ISS_EDITS = [e for rel, _m, e in META.FILES if rel == ISS]
assert len(_ISS_EDITS) == 1, "‏code.iss ليس في FILES مرّةً واحدة"
WANT_PRODUCT = "VersionInfoProductName=" + META.PRODUCT_SIGNED
WANT_COPY = None   # بعد SNAP_YEAR


UP_ELECTRON = _rw(os.path.join(ROOT, "tests", "apply", "snapshot", *META.EXE_YEAR_SOURCE.split("/")))
_years = re.findall(r"copyright: 'Copyright \(C\) (\d{4}) ", UP_ELECTRON)
assert len(_years) == 1, "سنةُ الحقوق في electron.ts اللقطة ليست مرّةً واحدة: %r" % _years
SNAP_YEAR = _years[0]


def _patch(text, electron=UP_ELECTRON):
    """⇒ (نجح، النصّ بعد الترقيع) على شجرةٍ فيها `code.iss` و`electron.ts` (أو بلاه إن كان None)."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, *ISS.split("/"))
        _rw(p, text)
        if electron is not None:
            _rw(os.path.join(d, *META.EXE_YEAR_SOURCE.split("/")), electron)
        ok = META._apply(d, ISS, META.MARK, _ISS_EDITS[0])
        return ok, _rw(p)


def _setup_section(text):
    m = re.search(r"^\[Setup\]\n(.*?)(?=^\[)", text.replace("\r\n", "\n"), re.S | re.M)
    return m.group(1) if m else ""


# ── (١) المرقِّعُ على اللقطة ──
UP_ISS = _rw(os.path.join(ROOT, "tests", "apply", "snapshot", *ISS.split("/")))
WANT_COPY = "AppCopyright=Copyright (C) " + SNAP_YEAR + META.COPYRIGHT_TAIL
for eol in ("\n", "\r\n"):
    tag = "CRLF" if eol == "\r\n" else "LF"
    src = UP_ISS.replace("\r\n", "\n").replace("\n", eol)
    ok, out = _patch(src)
    lines = out.replace("\r\n", "\n").split("\n")
    report(ok, tag + ": المرقِّعُ ينجح على code.iss")
    report(lines.count(WANT_PRODUCT) == 1 and sum(l.startswith("VersionInfoProductName=") for l in lines) == 1,
           tag + ": ‏" + WANT_PRODUCT + " مرّةً واحدة")
    report(lines.count(WANT_COPY) == 1 and sum(l.startswith("AppCopyright=") for l in lines) == 1,
           tag + ": ‏AppCopyright مرّةً واحدةً بالنصّ المتوقَّع",
           [l for l in lines if l.startswith("AppCopyright=")])
    sec = _setup_section(out).split("\n")
    report(WANT_PRODUCT in sec and WANT_COPY in sec, tag + ": السطران داخل قسم [Setup]")
    report(out.count("\r\n") == (out.count("\n") if eol == "\r\n" else 0), tag + ": نهاياتُ الملفّ كما وُجدت")
    ok2, twice = _patch(out)
    report(ok2 and twice == out, tag + ": المرّةُ الثانيةُ لا تغيّر")

# سنةُ Mihrab.exe من الشجرة لا من الساعة: electron.ts بسنةٍ أخرى ⇐ code.iss بها.
ok, out = _patch(UP_ISS, UP_ELECTRON.replace("Copyright (C) " + SNAP_YEAR + " ", "Copyright (C) 2031 ", 1))
report(ok and ("AppCopyright=Copyright (C) 2031" + META.COPYRIGHT_TAIL) in out.split("\n"),
       "سنةُ AppCopyright سنةُ electron.ts في الشجرة نفسِها (2031 ⇐ 2031)، لا ساعةُ البناء")
dup = UP_ELECTRON.replace("copyright: 'Copyright (C) ", "copyright: 'Copyright (C) 2030 x',\n\tcopyright: 'Copyright (C) ", 1)
for label, el in (("electron.ts غائب", None), ("سنةُ الحقوق مرّتين في electron.ts", dup),
                  ("لا سطرَ حقوقٍ في electron.ts", UP_ELECTRON.replace("copyright: '", "copyright2: '"))):
    ok, out = _patch(UP_ISS, el)
    report(not ok and out == UP_ISS, label + " ⇐ يفشل المرقِّع ولا يكتب code.iss")
# وسمٌ من نسخةٍ أقدمَ من المرقِّع: سطرُ الناشر مرقَّعٌ بلا السطرين الجديدين ⇐ فشلٌ يقول السبب، لا تخطٍّ.
old = UP_ISS.replace("AppPublisher=Microsoft Corporation", "AppPublisher=Mihrab\n; " + META.MARK, 1)
ok, out = _patch(old)
report(not ok and out == old, "code.iss رُقِّع بنسخةٍ أقدم (الوسمُ بلا VersionInfoProductName) ⇐ فشلٌ لا تخطٍّ")
half = old.replace("; " + META.MARK, "; " + META.MARK + "\nVersionInfoProductName=" + META.PRODUCT_SIGNED, 1)
ok, out = _patch(half)
report(not ok and out == half, "code.iss فيه VersionInfoProductName بلا AppCopyright ⇐ فشلٌ لا تخطٍّ")

# ── (٢) ‏ISCC نفسُه ──
inno = os.environ.get("MIHRAB_INNO_DIR") or os.path.join(ROOT, ".upstream", "vscode", "node_modules", "innosetup", "bin")
iscc = os.path.join(inno, "ISCC.exe")
if os.name == "nt" and os.path.isfile(iscc):
    _ok, patched = _patch(UP_ISS)
    pub = [l for l in _setup_section(patched).split("\n")
           if l.startswith(("AppPublisher=", "VersionInfoProductName=", "AppCopyright="))]
    with tempfile.TemporaryDirectory() as d:
        script = os.path.join(d, "t.iss")
        _rw(script, "[Setup]\nAppName=محراب\nAppVersion=1.2.3\n" + "\n".join(pub) + "\n"
            "DefaultDirName={tmp}\\t\nOutputDir=" + d + "\nOutputBaseFilename=t\nUninstallable=no\n")
        r = subprocess.run([iscc, "/Q", script], capture_output=True, text=True, encoding="utf-8", errors="replace")
        built = os.path.join(d, "t.exe")
        try:
            fields = CI.read_fields(built) if r.returncode == 0 and os.path.isfile(built) else None
        except RuntimeError as e:
            fields, r = None, e
        probs = CI.problems(fields, "1.2.3", "Copyright (C) " + SNAP_YEAR + META.COPYRIGHT_TAIL) if fields else ["لم يُبنَ"]
    report(len(pub) == 3 and not probs,
           "ISCC يكتب في المثبِّت ProductName=" + META.PRODUCT_SIGNED + " و" + CI.expected_copyright(SNAP_YEAR),
           " · ".join(probs) + " · " + (str(getattr(r, "stdout", "")) + str(getattr(r, "stderr", r)))[-300:])
elif REQUIRE and os.name == "nt":
    report(False, "ISCC يبني مثبِّتًا بالسطور المرقَّعة", "لا ISCC.exe في " + inno + " والمنبعُ مطلوب")
else:
    print("  ⏭️  ISCC على السطور المرقَّعة — " + ("ليس ويندوز" if os.name != "nt" else "لا ISCC.exe في " + inno)
          + " (يُقاس في وظيفة بناء ويندوز)")

# ── (٣) ‏problems على جدول ──
GOOD = {"ProductName": "Mihrab", "CompanyName": "Mihrab", "ProductVersion": "1.143.18259",
        "LegalCopyright": CI.expected_copyright(2026)}
EXE = "Copyright (C) 2026" + META.COPYRIGHT_TAIL
report(CI.problems(GOOD, "1.143.18259", EXE) == [], "السليمُ يمرّ", CI.problems(GOOD, "1.143.18259", EXE))
CASES = [
    ("ProductName عربيّ (المشحونُ في 1.143.18259)", dict(GOOD, ProductName="محراب"), EXE, "ProductName"),
    ("CompanyName آخر", dict(GOOD, CompanyName="VSCodium"), EXE, "CompanyName"),
    ("ProductVersion غيرُ المختوم", dict(GOOD, ProductVersion="1.143.18258"), EXE, "ProductVersion"),
    ("LegalCopyright فارغ (المشحونُ في 1.143.18259)", dict(GOOD, LegalCopyright=""), EXE, "LegalCopyright"),
    ("LegalCopyright بـ(C) لا ©", dict(GOOD, LegalCopyright="Copyright (C) 2026" + META.COPYRIGHT_TAIL), EXE,
     "LegalCopyright"),
    ("سنةُ المثبِّت غيرُ سنة Mihrab.exe", GOOD, "Copyright (C) 2027" + META.COPYRIGHT_TAIL, "LegalCopyright"),
    ("حقوقُ Mihrab.exe قبل [LIC-01]", GOOD, "Copyright (C) 2026 Mihrab — MIT License", "LIC-01"),
    ("حقوقُ Mihrab.exe فارغة", GOOD, "", "LIC-01"),
]
for label, fields, exe, key in CASES:
    got = CI.problems(fields, "1.143.18259", exe)
    report(len(got) == 1 and key in got[0], label + " ⇐ مخالفةٌ واحدةٌ باسم " + key, got)

# ‏_parse: ما يُخرجه PowerShell فعلًا (حشوُ Inno وCRLF)، وسطورٌ ناقصةٌ تُرفض لا تُملأ فراغًا.
raw = ("Mihrab   \r\nMihrab \r\n" + CI.expected_copyright(2026) + "    \r\n1.143.18259  \r\n").encode("utf-8")
try:
    parsed = CI._parse(raw)
except RuntimeError as e:
    parsed = str(e)
report(parsed == GOOD, "‏_parse: الحشوُ وCRLF ⇐ القيمُ نفسُها", parsed)
for label, data in (("سطرٌ ناقص", b"Mihrab\r\nMihrab\r\n1.0\r\n"), ("لا خرج", b""),
                    ("سطرٌ زائد", b"a\nb\nc\nd\ne\n")):
    try:
        CI._parse(data)
        report(False, "‏_parse: " + label + " ⇐ يُرفض", "قُبل")
    except RuntimeError:
        report(True, "‏_parse: " + label + " ⇐ يُرفض")
report(CI._parse(b"Mihrab\n\nX\n1\n")["LegalCopyright"] == "X", "‏_parse: حقلٌ فارغٌ في الوسط لا يُزيح ما بعده")

# ‏main: رمزُ الخروج هو ما تقرؤه خطوةُ CI — بقارئٍ بديلٍ بلا PowerShell.
_real = CI.read_fields
with tempfile.TemporaryDirectory() as d:
    st, ex = os.path.join(d, "s.exe"), os.path.join(d, "Mihrab.exe")
    for p in (st, ex):
        _rw(p, "x")

    # القارئُ البديلُ يجيب بالاسم لا بالمسار: ملفٌّ غائبٌ يُقرأ أيضًا لو بلغه `main`، فلا يُسقطه إلّا فحصُ الوجود.
    def _fake(setup_fields, err=None):
        def f(p):
            if err:
                raise RuntimeError(err)
            return {"LegalCopyright": EXE} if os.path.basename(p) == "Mihrab.exe" else setup_fields
        return f
    MAIN_CASES = [
        ("مثبِّتٌ سليم", _fake(GOOD), [st, "1.143.18259", ex], 0),
        ("مثبِّتٌ مخالف", _fake(dict(GOOD, ProductName="محراب")), [st, "1.143.18259", ex], 1),
        ("تعذّرت القراءة", _fake(GOOD, "x"), [st, "1.143.18259", ex], 1),
        ("لا مثبِّت", _fake(GOOD), [os.path.join(d, "gone", "s.exe"), "1.143.18259", ex], 1),
        ("لا Mihrab.exe", _fake(GOOD), [st, "1.143.18259", os.path.join(d, "gone", "Mihrab.exe")], 1),
        ("وسيطان", _fake(GOOD), [st, "1.143.18259"], 2),
    ]
    try:
        for label, reader, argv, want in MAIN_CASES:
            CI.read_fields = reader
            with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
                got = CI.main(argv)
            report(got == want, "‏main: " + label + " ⇐ خروج %d" % want, "خرج %r" % (got,))
    finally:
        CI.read_fields = _real

# ── (٤) خطوةُ CI ──
wf = _rw(os.path.join(ROOT, ".github", "workflows", "build-matrix.yml")).replace("\r\n", "\n")
steps = re.split(r"\n(?=      - )", wf)
pack = [i for i, s in enumerate(steps) if "bash build/package_assets.sh" in s]
chk = [i for i, s in enumerate(steps) if "tests/bundle/check_installer.py" in s]
report(len(pack) == 1 and len(chk) == 1 and chk[0] > pack[0], "خطوةُ check_installer.py بعد التغليف، مرّةً واحدة",
       "تغليف %s · فحص %s" % (pack, chk))
if chk:
    st = steps[chk[0]]
    report(re.search(r"^        if: runner\.os == 'Windows'\s*$", st, re.M) is not None,
           "الخطوةُ على ويندوز وحدَه، بشرطٍ معلَنٍ لا بتخطٍّ داخلها")
    want_line = ('python tests/bundle/check_installer.py "${SETUP[0]}" "${{ steps.stamp.outputs.version }}" '
                 '".upstream/${{ matrix.out }}/Mihrab.exe"')
    report(any(l.strip() == want_line for l in st.split("\n")),
           "الخطوةُ تمرّر المثبِّتَ والإصدارَ المختومَ وMihrab.exe المعماريّة، بهذا الترتيب")
    report("SETUP=(dist/*-setup.exe)" in st and "(( ${#SETUP[@]} == 1 ))" in st,
           "الخطوةُ تشترط مثبِّتًا واحدًا بالضبط في dist (لا يُقاس الأوّلُ ويُترك غيرُه)")
    report("|| true" not in st and "continue-on-error" not in st, "الخطوةُ لا تبتلع فشلَها")

print(("✅" if not bad else "❌") + " [SIGN-02] %d/%d" % (ran - bad, ran))
sys.exit(1 if bad else 0)
