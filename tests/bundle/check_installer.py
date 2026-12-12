# -*- coding: utf-8 -*-
"""[SIGN-02] بياناتُ مثبِّت ويندوز المبنيّ — الملفُّ الذي سيُوقَّع.

قيودُ SignPath ترفض التوقيعَ إن خالفت بياناتُ الملفّ ما سُجِّل للمشروع. وكان المثبِّتُ (قِيس على
‏1.143.18259): ‏`ProductName` = محراب (‏Inno يأخذه من `AppName`)، و`LegalCopyright` فارغًا. وفحصُ
‏[BR-04] في `check_injected.py` يقيس الثنائيّاتِ داخل الحزمة قبل أن يُبنى المثبِّت، فلم يره قطّ.

    python tests/bundle/check_installer.py <setup.exe> <الإصدار> <Mihrab.exe>

يُقاس:
  ‏`ProductName`    = ‏`PRODUCT_SIGNED` في `patch_win_metadata.py` (‏Mihrab)
  ‏`CompanyName`    = ‏`COMPANY` (‏Mihrab)
  ‏`LegalCopyright` = ‏«Copyright © <سنة>» + ‏`COPYRIGHT_TAIL` — و«©» لأنّ Inno يكتب «(C)» رمزًا —
                     وسنتُه سنةُ `Mihrab.exe` من البناء نفسِه، ونصُّه نصُّ حقوقِ `Mihrab.exe` و«(C)» فيه «©»
  ‏`ProductVersion` = الإصدارُ المختوم (‏product.json المشحون)

ولا تخطّيَ هنا: من يناديه بنى مثبِّتًا، فغيابُ PowerShell أو ملفٍّ فشل.
"""
import importlib.util
import os
import pathlib
import re
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات

_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
_spec = importlib.util.spec_from_file_location("_win_metadata", os.path.join(ROOT, "build", "patch_win_metadata.py"))
META = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(META)
sys.dont_write_bytecode = _dwb

FIELDS = ("ProductName", "CompanyName", "LegalCopyright", "ProductVersion")


def expected_copyright(year):
    """نصُّ `LegalCopyright` في المثبِّت لسنةٍ ما، كما يكتبه Inno («(C)» ⇐ «©»)."""
    return "Copyright © " + str(year) + META.COPYRIGHT_TAIL


def problems(setup, version, exe_copyright):
    """⇒ قائمةُ المخالفات (فارغةٌ = سليم). ‏`setup` قاموسُ الحقول، و`exe_copyright` حقوقُ `Mihrab.exe`."""
    out = []
    if setup.get("ProductName") != META.PRODUCT_SIGNED:
        out.append("ProductName = %r لا %r — قيدُ SignPath يرفض التوقيع"
                   % (setup.get("ProductName"), META.PRODUCT_SIGNED))
    if setup.get("CompanyName") != META.COMPANY:
        out.append("CompanyName = %r لا %r" % (setup.get("CompanyName"), META.COMPANY))
    if setup.get("ProductVersion") != version:
        out.append("ProductVersion = %r لا الإصدارُ المختوم %r" % (setup.get("ProductVersion"), version))
    m = re.fullmatch(r"Copyright \(C\) (\d{4})" + re.escape(META.COPYRIGHT_TAIL), exe_copyright or "")
    if not m:
        out.append("حقوقُ Mihrab.exe (%r) ليست بصيغة [LIC-01] — لا سنةَ يُقاس عليها المثبِّت" % (exe_copyright,))
    elif setup.get("LegalCopyright") != expected_copyright(m.group(1)):
        out.append("LegalCopyright = %r لا %r (حقوقُ Mihrab.exe من البناء نفسِه بـ«©»)"
                   % (setup.get("LegalCopyright"), expected_copyright(m.group(1))))
    return out


def read_fields(path):
    """حقولُ VS_VERSION_INFO بقارئ ويندوز نفسِه (‏.VersionInfo في .NET) — انظر `_version_fields` في check_injected."""
    import shutil
    ps = shutil.which("powershell") or shutil.which("pwsh")
    if not ps:
        raise RuntimeError("لا PowerShell لقراءة VERSIONINFO")
    # ‏`'' + $v.X` لا `$v.X`: حقلٌ قيمتُه `$null` لا يُخرج سطرًا، فتصعد الحقولُ بعده إلى أسماءٍ غيرِ أسمائها.
    script = ("[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
              "$v=(Get-Item -LiteralPath $env:MIHRAB_VI_PATH).VersionInfo;"
              + "".join("Write-Output ('' + $v.%s);" % f for f in FIELDS))
    r = subprocess.run([ps, "-NoProfile", "-NonInteractive", "-Command", script], capture_output=True,
                       env=dict(os.environ, MIHRAB_VI_PATH=path), timeout=60)
    if r.returncode != 0:
        raise RuntimeError("PowerShell خرج %d: %s" % (r.returncode, r.stderr.decode("utf-8", "replace")[-200:]))
    return _parse(r.stdout)


def _parse(stdout):
    """خرجُ PowerShell (سطرٌ لكلّ حقلٍ بترتيب FIELDS) ⇐ قاموس. سطورٌ ناقصةٌ ⇐ RuntimeError لا حقولٌ فارغة."""
    lines = stdout.decode("utf-8", "replace").replace("\r", "").split("\n")
    if lines and lines[-1] == "":
        lines.pop()
    if len(lines) != len(FIELDS):
        raise RuntimeError("خرجُ VERSIONINFO %d سطرًا لا %d: %r" % (len(lines), len(FIELDS), lines[:6]))
    # ‏Inno يحشو الحقولَ بمسافاتٍ في نهايتها (قِيس)؛ القيمةُ ما قبلها.
    return {f: lines[i].strip() for i, f in enumerate(FIELDS)}


def main(argv):
    if len(argv) != 3:
        print("الاستعمال: python tests/bundle/check_installer.py <setup.exe> <الإصدار> <Mihrab.exe>", file=sys.stderr)
        return 2
    setup, version, exe = argv
    for p in (setup, exe):
        if not os.path.isfile(p):
            print("❌ [SIGN-02] لا ملفّ: " + p, file=sys.stderr)
            return 1
    try:
        fields = read_fields(setup)
        exe_cp = read_fields(exe)["LegalCopyright"]
    except (RuntimeError, OSError, subprocess.SubprocessError) as e:
        print("❌ [SIGN-02] تعذّرت قراءةُ VERSIONINFO: %s" % e, file=sys.stderr)
        return 1
    bad = problems(fields, version, exe_cp)
    for b in bad:
        print("❌ [SIGN-02] %s: %s" % (os.path.basename(setup), b), file=sys.stderr)
    if bad:
        return 1
    print("✅ [SIGN-02] %s: ProductName=%s · CompanyName=%s · %s · %s" % (
        os.path.basename(setup), fields["ProductName"], fields["CompanyName"], fields["LegalCopyright"], version))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
