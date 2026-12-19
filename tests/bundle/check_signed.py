# -*- coding: utf-8 -*-
"""[SIGN-07] مثبِّتا ويندوز بعد توقيع SignPath — ما عاد من التوقيع هو ما أُرسل، موقَّعًا.

يناديه tests/bundle/verify_signed.sh بعد التوقيع، وقبل التثبيت وحساب البصمات: في release-windows.yml بعد طلب SignPath،
وفي «بروفةُ التوقيع» من build-matrix.yml بعد توقيعٍ بشهادةٍ مؤقّتة [SIGN-08]:

    python tests/bundle/check_signed.py <مجلّدُ غيرِ الموقَّع> <مجلّدُ الموقَّع> <الإصدار> <السياسة>

يُقاس:
  • الملفّاتُ في المجلّدين هي المثبِّتان بالاسمين نفسيهما (‏Mihrab-<الإصدار>-win-{x64,arm64}-setup.exe)، لا ناقصٌ ولا زائد.
  • كلُّ موقَّعٍ هو غيرُ الموقَّع نفسُه بايتًا ببايت، إلّا ما يكتبه التوقيع: حقلُ CheckSum في الترويسة الاختياريّة،
    ومُدخلُ جدول الشهادات (‏Security directory)، وما بعد نهاية الأصل (حشوٌ ثمّ الجدولُ نفسُه في آخر الملفّ).
    فتبادلُ المثبِّتَين بين الاسمين، أو مثبِّتٌ آخرُ بالبيانات نفسِها، لا يمرّ.
  • غيرُ الموقَّع بلا توقيع: توقيعٌ سابقٌ يعني أنّ الملفَّ ليس ما بناه البناء.
  • حقولُ VERSIONINFO (‏FIELDS في check_installer.py، وقد قاسها البناءُ على غير الموقَّع) لم تتغيّر بالتوقيع.
  • التوقيع: سياسةُ ‏`release-signing` ⇒ ‏`Valid`، و`O` في موقِّعه (أو `CN`) هو ‏SignPath Foundation بالضبط.
    وسياسةُ ‏`test-signing` تُوقِّع بشهادة اختبارٍ لا يثق بها ويندوز ⇒ ‏Status من `TEST_OK` (توقيعٌ سليمُ البصمة
    جذرُه غيرُ موثوق)، وفي موقِّعه «SignPath». و`HashMismatch` (ملفٌّ تغيّر بعد توقيعه) مرفوضٌ في السياستين.
  • سياسةُ ‏`rehearsal` [SIGN-08] للبروفة وحدها، ولا تُرخي ما فوقها: ‏CN موقِّعها ‏REHEARSAL_CN بالضبط، وStatus من
    ‏`REHEARSAL_OK` (جذرٌ غيرُ موثوق، فلا Valid: شهادةٌ موثوقةٌ هنا ليست شهادةَ البروفة). وسيرُ التوقيع لا يمرّرها:
    مُدخَلُه اختيارٌ بين سياستَي SignPath وحدهما.

  • قيودُ إعداد الأثر في SignPath (‏`.signpath/artifact-configuration.xml`) [SIGN-09]: لكلّ مثبِّتٍ عنصرٌ واحدٌ باسمه،
    وكلُّ قيدٍ فيه (‏product-name وأخواتُه، و`${version}` هو الإصدار) يساوي حقلَ الملفّ حرفًا بحرف. ونتوقّع أن يرفض
    ‏SignPath طلبًا خالفه فيه ملفّ، فيُقاس هنا على كلّ دفعة (البروفة) قبل أن يُرسَل طلبٌ حقيقيّ. و`copyright` مقروءٌ
    هنا (فلصقُه يُقاس إن عاد)، لكنّه ليس في الإعداد بقرار المالك: سنةُ LegalCopyright تتغيّر، ويقيسه check_installer.py.
    وكلُّ مخالفةٍ تقول أين تُصلح: البياناتُ في build/patch_win_metadata.py، والقيودُ في ملفّ الإعداد.

ولا تخطّيَ هنا: من يناديه وقّع، فغيابُ PowerShell أو ملفٍّ فشل.
"""
import importlib.util
import json
import os
import pathlib
import re
import struct
import subprocess
import sys
import xml.etree.ElementTree as ET

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")

_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
_spec = importlib.util.spec_from_file_location("_check_installer", os.path.join(ROOT, "tests", "bundle", "check_installer.py"))
INST = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(INST)
sys.dont_write_bytecode = _dwb

ARCHES = ("x64", "arm64")
POLICIES = ("test-signing", "release-signing", "rehearsal")
SIGNER = "SignPath Foundation"
# ‏Get-AuthenticodeSignature لتوقيعٍ سليمٍ بشهادةٍ جذرُها غيرُ موثوق: ‏UnknownError (سلسلةٌ لا تنتهي بجذرٍ موثوق) أو NotTrusted.
TEST_OK = ("Valid", "UnknownError", "NotTrusted")
# البروفة [SIGN-08]: شهادةٌ ذاتيّةُ التوقيع في مخزن المستخدم وحده (‏build-matrix.yml، ‏REHEARSAL_SUBJECT هناك).
REHEARSAL_CN = "Mihrab signing rehearsal (untrusted)"
REHEARSAL_OK = ("UnknownError", "NotTrusted")
# عنوانُ أخطائها، هنا وفي verify_signed.sh ووظيفةِ البروفة (‏SIGN_TITLE).
REHEARSAL_TITLE = "بروفةُ التوقيع (لا توقيعَ حقيقيّ)"


# ‏[SIGN-09] إعدادُ الأثر `installers` كما يُلصق في SignPath، وقيودُه بأسماء حقول VERSIONINFO التي نقرؤها.
CONFIG = os.path.join(ROOT, ".signpath", "artifact-configuration.xml")
NS = "{http://signpath.io/artifact-configuration/v1}"
RESTRICTIONS = {"product-name": "ProductName", "product-version": "ProductVersion",
                "company-name": "CompanyName", "copyright": "LegalCopyright"}
# شرطُ SignPath Foundation: اسمُ المنتج وإصدارُه مفروضان في كلّ ملفٍّ موقَّع.
REQUIRED_RESTRICTIONS = ("product-name", "product-version")
# أين تُصلح المخالفة: ملحقٌ بكلّ رسالةٍ من config_problems.
CONFIG_HINT = "الإصلاحُ في .signpath/artifact-configuration.xml، ثمّ يُلصق في SignPath من جديد بعد الدمج"
DATA_HINT = ("البياناتُ يكتبها build/patch_win_metadata.py، والقيدُ في .signpath/artifact-configuration.xml: "
             "أصلِح البياناتِ إن كان التغييرُ غيرَ مقصود، وإن غيّرتَ القيدَ فالصقه في SignPath من جديد بعد الدمج")
REQUIRED_HINT = ("وهو شرطُ SignPath Foundation فلا يُسقَط: أعِده في .signpath/artifact-configuration.xml "
                 "والصقه في SignPath من جديد بعد الدمج")


def load_config(path=CONFIG):
    """⇒ قائمةُ (مسار، {قيد: قيمة}) لعناصر pe-file في جذر zip-file، أو ValueError بسببٍ مقروء."""
    root = ET.parse(path).getroot()
    if root.tag != NS + "artifact-configuration":
        raise ValueError("الجذرُ %s لا artifact-configuration في %s" % (root.tag, NS))
    params = {p.get("name"): p.get("required") for p in root.iter(NS + "parameter")}
    if params != {"version": "true"}:
        raise ValueError("المُعامِلات %r لا version مطلوبًا وحده" % params)
    files = [c for c in root if c.tag != NS + "parameters"]
    if len(files) != 1 or files[0].tag != NS + "zip-file":
        raise ValueError("الأثرُ ليس zip-file واحدًا: %r" % [c.tag for c in files])
    out = []
    for el in files[0]:
        if el.tag != NS + "pe-file":
            raise ValueError("عنصرٌ غيرُ pe-file في الأثر: %s" % el.tag)
        signs = [c.tag for c in el]
        if signs != [NS + "authenticode-sign"]:
            raise ValueError("%s: ‏%r لا authenticode-sign وحده" % (el.get("path"), signs))
        attrs = {k: v for k, v in el.attrib.items() if k != "path"}
        unknown = sorted(set(attrs) - set(RESTRICTIONS))
        if unknown:
            raise ValueError("%s: قيدٌ لا نقرأ حقلَه: %s" % (el.get("path"), "، ".join(unknown)))
        out.append((el.get("path"), attrs))
    return out


def config_problems(version, signed, config):
    """⇒ مخالفاتُ قيود الإعداد: كلُّ مثبِّتٍ له عنصرٌ واحدٌ باسمه، وكلُّ قيدٍ يساوي حقلَه."""
    out = []
    by_name = {}
    for path, attrs in config:
        by_name.setdefault(path.replace("${version}", version), []).append(attrs)
    if sorted(by_name) != expected_names(version):
        out.append("إعدادُ الأثر يسمّي %s لا %s — %s" % (sorted(by_name), expected_names(version), CONFIG_HINT))
    for name in expected_names(version):
        entries = by_name.get(name, [])
        if len(entries) > 1:
            out.append("%s: ‏%d عناصرَ في إعداد الأثر لا واحد — %s" % (name, len(entries), CONFIG_HINT))
        if len(entries) != 1:
            continue
        attrs = entries[0]
        for r in REQUIRED_RESTRICTIONS:
            if r not in attrs:
                out.append("%s: إعدادُ الأثر بلا قيد %s، %s" % (name, r, REQUIRED_HINT))
        s = signed.get(name)
        if s is None:
            continue
        for r, want in sorted(attrs.items()):
            want = want.replace("${version}", version)
            got = s["fields"].get(RESTRICTIONS[r])
            if got != want:
                out.append("%s: ‏%s = %r وقيدُ SignPath (%s) %r — يُتوقَّع أن يُرفض طلبُ التوقيع الحقيقيّ. %s"
                           % (name, RESTRICTIONS[r], got, r, want, DATA_HINT))
    return out


def expected_names(version):
    return sorted("Mihrab-%s-win-%s-setup.exe" % (version, a) for a in ARCHES)


def _subject_names(subject):
    """⇒ {المفتاح: القيمة} من Subject شهادةٍ (‏`CN=…, O=…, C=…`)؛ القيمُ المقتبَسةُ بعلامتي تنصيصٍ تُفكّ."""
    out = {}
    for part in re.findall(r'(\w+)=("(?:[^"]|"")*"|[^,]*)', subject or ""):
        k, v = part
        v = v.strip()
        if v.startswith('"') and v.endswith('"'):
            v = v[1:-1].replace('""', '"')
        out.setdefault(k.upper(), v)
    return out


def pe_layout(data):
    """⇒ (موضعُ CheckSum، موضعُ مُدخل الشهادات، موضعُ الجدول، حجمُه) من ترويسة PE، أو ValueError."""
    if len(data) < 0x40 or data[:2] != b"MZ":
        raise ValueError("ليس ملفَّ PE (لا MZ)")
    pe = struct.unpack_from("<I", data, 0x3C)[0]
    if data[pe:pe + 4] != b"PE\0\0":
        raise ValueError("ليس ملفَّ PE (لا توقيعَ PE عند %d)" % pe)
    opt = pe + 24
    magic = struct.unpack_from("<H", data, opt)[0]
    dirs = {0x10B: opt + 96, 0x20B: opt + 112}.get(magic)
    if dirs is None:
        raise ValueError("ترويسةٌ اختياريّةٌ مجهولة 0x%x" % magic)
    sec = dirs + 4 * 8
    off, size = struct.unpack_from("<II", data, sec)
    return opt + 64, sec, off, size


def same_except_signature(unsigned, signed):
    """⇒ None إن كان `signed` هو `unsigned` موقَّعًا (لا غير)، وإلّا سببُ الاختلاف."""
    try:
        ck, sec, off, size = pe_layout(signed)
        if pe_layout(unsigned)[:2] != (ck, sec):
            return "ترويستا PE مختلفتا الموضع"
    except (ValueError, struct.error) as e:
        return str(e)
    n = len(unsigned)
    if size == 0 or off < n or off + size != len(signed):
        return "جدولُ الشهادات (%d، %d) ليس بعد نهاية الأصل (%d) إلى آخر الملفّ (%d)" % (off, size, n, len(signed))
    if any(signed[n:off]):
        return "بين نهاية الأصل وجدول الشهادات بايتاتٌ غيرُ صفريّة"
    a, b = bytearray(unsigned), bytearray(signed[:n])
    for start, width in ((ck, 4), (sec, 8)):
        a[start:start + width] = b[start:start + width] = bytes(width)
    if a != b:
        first = next(i for i in range(n) if a[i] != b[i])
        return "يختلف عن غير الموقَّع عند البايت %d" % first
    return None


def problems(version, policy, unsigned, signed, config=None):
    """⇒ قائمةُ المخالفات (فارغةٌ = سليم). ‏`config` من load_config (‏None ⇒ ملفُّ المستودع).

    ‏`unsigned` و`signed`: ‏{اسمُ الملفّ: {"fields": {...}, "status": "...", "subject": "...", "bytes": b"..."}}.
    """
    out = []
    if policy not in POLICIES:
        return ["سياسةٌ مجهولة %r (المعروف: %s)" % (policy, "، ".join(POLICIES))]
    want = expected_names(version)
    try:
        out += config_problems(version, signed, load_config() if config is None else config)
    except (ValueError, OSError, ET.ParseError) as e:
        out.append("إعدادُ الأثر (‏.signpath/artifact-configuration.xml) لا يُقرأ: %s — %s" % (e, CONFIG_HINT))
    for label, files in (("غيرُ الموقَّع", unsigned), ("الموقَّع", signed)):
        if sorted(files) != want:
            out.append("%s: %s لا %s" % (label, sorted(files), want))
    for name in want:
        u, s = unsigned.get(name), signed.get(name)
        if u is None or s is None:
            continue
        if u["status"] != "NotSigned":
            out.append("%s: غيرُ الموقَّع يحمل توقيعًا (%s) — ليس ما بناه البناء" % (name, u["status"]))
        for f in INST.FIELDS:
            if s["fields"].get(f) != u["fields"].get(f):
                out.append("%s: ‏%s تغيّر بالتوقيع: %r ⇐ %r" % (name, f, u["fields"].get(f), s["fields"].get(f)))
        why = same_except_signature(u["bytes"], s["bytes"])
        if why:
            out.append("%s: ليس غيرَ الموقَّع نفسَه موقَّعًا: %s" % (name, why))
        if policy == "release-signing":
            if s["status"] != "Valid":
                out.append("%s: التوقيعُ %s لا Valid" % (name, s["status"]))
            names = _subject_names(s["subject"])
            if SIGNER not in (names.get("O"), names.get("CN")):
                out.append("%s: الموقِّع %r لا %s" % (name, s["subject"], SIGNER))
        elif policy == "rehearsal":
            if s["status"] not in REHEARSAL_OK:
                out.append("%s: التوقيعُ %s (‏rehearsal يقبل %s)" % (name, s["status"], "، ".join(REHEARSAL_OK)))
            if _subject_names(s["subject"]).get("CN") != REHEARSAL_CN:
                out.append("%s: الموقِّع %r لا CN=%s" % (name, s["subject"], REHEARSAL_CN))
        else:
            if s["status"] not in TEST_OK:
                out.append("%s: التوقيعُ %s (‏test-signing يقبل %s)" % (name, s["status"], "، ".join(TEST_OK)))
            if "SignPath" not in (s["subject"] or ""):
                out.append("%s: الموقِّع %r ليس شهادةَ SignPath" % (name, s["subject"]))
    return out


def error_title(policy):
    """عنوانُ الخطأ في صفحة التشغيلة. البروفة [SIGN-08] بعنوانها: لا يظنّ قارئُ طلب دمجٍ أحمرَ أنّ شيئًا وُقِّع حقًّا."""
    return REHEARSAL_TITLE if policy == "rehearsal" else "قياسُ الموقَّع"


def read_signature(path):
    """⇒ (Status، Subject) من Get-AuthenticodeSignature."""
    import shutil
    ps = shutil.which("powershell") or shutil.which("pwsh")
    if not ps:
        raise RuntimeError("لا PowerShell لقراءة التوقيع")
    script = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
              "$s=Get-AuthenticodeSignature -LiteralPath $env:MIHRAB_SIG_PATH;"
              "Write-Output ('' + $s.Status);"
              "Write-Output ('' + $s.SignerCertificate.Subject);")
    r = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True,
                       env=dict(os.environ, MIHRAB_SIG_PATH=path), timeout=60)
    if r.returncode != 0:
        raise RuntimeError("PowerShell خرج %d: %s" % (r.returncode, r.stderr.decode("utf-8", "replace")[-200:]))
    lines = r.stdout.decode("utf-8", "replace").replace("\r", "").split("\n")
    if len(lines) < 2:
        raise RuntimeError("خرجُ التوقيع ناقص: %r" % lines)
    return lines[0].strip(), lines[1].strip()


def read_dir(d):
    out = {}
    for name in sorted(os.listdir(d)):
        p = os.path.join(d, name)
        if not os.path.isfile(p):
            out[name + "/"] = {"fields": {}, "status": "?", "subject": "", "bytes": b""}
            continue
        status, subject = read_signature(p)
        with open(p, "rb") as f:
            data = f.read()
        out[name] = {"fields": INST.read_fields(p), "status": status, "subject": subject, "bytes": data}
    return out


def main(argv):
    if len(argv) != 4:
        print("الاستعمال: python tests/bundle/check_signed.py <غيرُ الموقَّع> <الموقَّع> <الإصدار> <السياسة>", file=sys.stderr)
        return 2
    udir, sdir, version, policy = argv
    for d in (udir, sdir):
        if not os.path.isdir(d):
            print("❌ [SIGN-07] لا مجلّد: " + d, file=sys.stderr)
            return 1
    try:
        unsigned, signed = read_dir(udir), read_dir(sdir)
    except (RuntimeError, OSError, subprocess.SubprocessError) as e:
        print("❌ [SIGN-07] تعذّرت القراءة: %s" % e, file=sys.stderr)
        return 1
    bad = problems(version, policy, unsigned, signed)
    for b in bad:
        print("❌ [SIGN-07] " + b, file=sys.stderr)
        if os.environ.get("GITHUB_ACTIONS") == "true":
            print("::error title=%s::%s" % (error_title(policy), b))
    if bad:
        return 1
    for name, s in sorted(signed.items()):
        print("✅ [SIGN-07] %s: %s · %s · %s" % (name, policy, s["status"], s["subject"]))
    print(json.dumps({n: s["fields"] for n, s in signed.items()}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
