# -*- coding: utf-8 -*-
"""[UP-01] ‏`_upstream()` في lint_checks/_framework.py: الغيابُ يُعلَن، وتحت الراية يحمرّ.

حارسُ الحرّاس لا يبلغ هذا المنطقَ حيث يُشغَّل عادةً: مُصابُه يحتاج منبعًا حاضرًا ليخضرّ
حارسُه على الشجرة السليمة، فيُعلَن «لم يُزرَع» حيث يغيب. وبلا هذا الاختبار كان
`assert not REQUIRE_UPSTREAM` يصير `assert True` ولا يحمرّ شيء — قِيس.
فيُقاس هنا على جذرٍ مؤقّتٍ بالحالات الأربع، بلا منبعٍ حقيقيّ.

ومعه `_policy_files` ‏[BR-05] (‏lint_checks/_policy.py) على شجرةٍ مبنيّةٍ مصنوعة: بنيةُ ماك لا تُقاس إلّا في وظيفة ماك.

    python tests/static/test_upstream_flag.py
"""
import importlib.util
import os
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("_lint_patchers", os.path.join(HERE, "lint_patchers.py"))
lp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lp)
# ‏ومسحُ ملفّات السياسة في مساعده lint_checks/_policy.py [TST-04]: تحميلُ نقطة الدخول أضاف مجلّدَها إلى المسار.
from lint_checks import _policy as P  # noqa: E402
from lint_checks._framework import _upstream, _urls_mod  # noqa: E402
# مستودعُنا من urls.json [URL-01]، يُقرأ قبل أن تُبدِّل `run` جذرَ lint إلى مجلّدٍ مؤقّت.
REPO_PATH = _urls_mod().load()["repo"].split("//", 1)[1]


def run(present, require):
    """⇒ (القيمة أو None، رسالةُ الفشل أو None، عددُ ما سُجِّل تخطّيًا)."""
    with tempfile.TemporaryDirectory() as root:
        if present:
            os.makedirs(os.path.join(root, ".upstream", "patches"))
        lp._upstream_skips.clear()
        # ‏`patched` يبدّل الاسمَ في كلّ وحدةٍ تحمله (‏`_upstream` في lint_checks._framework) ثمّ يعيده،
        # فلا يبقى الجذرُ المؤقّت المحذوف مرجعًا لما بعد الحالة [TST-04].
        with lp.patched(ROOT=root, REQUIRE_UPSTREAM=require):
            try:
                got = _upstream("patches", "شيءٌ يُقاس")
                err = None
            except AssertionError as e:
                got, err = None, str(e)
        return got, err, len(lp._upstream_skips)


CASES = [
    # (حاضر، مطلوب، يُعيد مسارًا، يحمرّ، يُسجَّل تخطّيًا)
    (True, False, True, False, 0),
    (True, True, True, False, 0),
    (False, False, False, False, 1),
    (False, True, False, True, 0),
]
bad = 0
for present, require, want_path, want_err, want_skips in CASES:
    got, err, skips = run(present, require)
    ok = (bool(got) == want_path and (err is not None) == want_err and skips == want_skips
          and (not want_err or "‏.upstream/patches غائب والمنبعُ مطلوب" in err)
          and (not want_path or got.endswith(os.path.join(".upstream", "patches"))))
    label = f"حاضر={present} مطلوب={require}"
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok else f" — أعاد {got!r}، فشل {err!r}، تخطّى {skips}"))
    bad += not ok

# ── [BR-05] ‏`_policy_files`: ما يُعَدّ ملفَّ سياسةٍ في شجرةٍ مبنيّة ──
# شجرةُ ماك لا تُبنى إلّا في وظيفة ماك، وفيها احمرّ #54 أوّلَ مرّة. فبنيتُها تُقاس هنا على
# شجرةٍ مصنوعة: ما يجب أن يُلتقَط، وما يجب أن يُترَك (Info.plist، ومجلّدُ `policies` في حزمة).
APP = "Mihrab.app/Contents"
TREE = {
    # ⇒ (المحتوى، أيُلتقَط، أفي مجلّد السياسة)
    "policies/Mihrab.admx": (b"<policyDefinitions/>", True, True),                   # ويندوز
    "policies/en-us/Mihrab.adml": (b"<policyDefinitionResources/>", True, True),
    "resources/app/policies/policy.json": (b"{}", True, True),                       # لينكس
    APP + "/Resources/app/policies/dev.mihrab.ide.mobileconfig": (b"<key>PayloadType</key>", True, True),
    APP + "/Resources/app/policies/en-us/dev.mihrab.ide.plist": (b"<key>pfm_app_url</key>", True, True),
    APP + "/Resources/stray.mobileconfig": (b"<key>PayloadType</key>", True, False),  # نقلته gulp
    APP + "/Info.plist": (b"<key>CFBundleIdentifier</key>", False, False),
    APP + "/Frameworks/Electron Framework.framework/Resources/Info.plist": (b"<plist/>", False, False),
    "resources/app/node_modules/@azure/core/dist/policies/retry.js": (b"code.visualstudio.com", False, False),
    "resources/app/out/main.js": (b"code.visualstudio.com", False, False),
}
with tempfile.TemporaryDirectory() as root:
    for rel, (body, _w, _d) in TREE.items():
        p = os.path.join(root, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(body)
    got = {r: d for r, _b, d in P._policy_files(root)}
want = {r: d for r, (_b, w, d) in TREE.items() if w}
ok = got == want
print(("  ✅ " if ok else "  ❌ ") + f"‏_policy_files: {len(want)} ملفَّ سياسة، و{len(TREE) - len(want)} تُترَك"
      + ("" if ok else f" — زائد {sorted(set(got) - set(want))}، ناقص {sorted(set(want) - set(got))}، "
                       f"مجلّدٌ مخطوء {sorted(r for r in got if r in want and got[r] != want[r])}"))
bad += not ok

# وكلُّ إبرةٍ من `_POLICY_UPSTREAM` تُمسَك وحدها، وملفٌّ نظيفٌ لا يُمسَك.
LEAKS = [
    ("en-us/dev.mihrab.ide.plist", b"<string>https://github.com/VSCodium/vscodium</string>", "VSCodium"),
    # ‏`!!ORG_NAME!!` بافتراضه: مفتاحُ السجلّ لا وجهةٌ، فلا تمسكه إبرةُ المستودع.
    ("Mihrab.admx", b'key="Software\\Policies\\VSCodium\\Mihrab"', "VSCodium"),
    ("Mihrab.adml", b"see https://code.visualstudio.com/docs/setup/enterprise", "code.visualstudio.com"),
    ("en-us/Mihrab.adml", b"More information: https://aka.ms/vscode/enterprise/extensions/allowed", "aka.ms"),
    # مستودعُنا (‏`REPO_PATH`) لا يُمسَك: إبرةُ المستودع تمسك المنبعَ وحده.
    ("Mihrab.admx", (REPO_PATH + ' key="Software\\Policies\\Mihrab\\Mihrab"').encode("utf-8"), None),
]
got = P._policy_leaks([(r, b, True) for r, b, _n in LEAKS])
want = [(r, n) for r, _b, n in LEAKS if n]
ok = got == want
print(("  ✅ " if ok else "  ❌ ") + f"‏_policy_leaks: {len(want)} هويّاتِ منبع، وملفٌّ نظيف"
      + ("" if ok else f" — أعاد {got!r}"))
bad += not ok

# ‏`pfm_` وحده خارج `policies/` (بيانُ ملفّ سياسةٍ نقلته gulp) يُلتقَط كـ`PayloadType`.
with tempfile.TemporaryDirectory() as root:
    p = os.path.join(root, "Mihrab.app", "Contents", "Resources", "stray.plist")
    os.makedirs(os.path.dirname(p))
    with open(p, "wb") as f:
        f.write(b"<key>pfm_domain</key>")
    got = [r for r, _b, _d in P._policy_files(root)]
ok = got == ["Mihrab.app/Contents/Resources/stray.plist"]
print(("  ✅ " if ok else "  ❌ ") + "‏_policy_files: plist بـ`pfm_` وحده خارج policies/" + ("" if ok else f" — أعاد {got!r}"))
bad += not ok

# خطأُ المسح والقراءة فشلٌ لا صمت: شجرةٌ غائبة (onerror)، وملفٌّ لا يُفتَح (open).
def _raises(fn):
    try:
        fn()
    except AssertionError as e:
        return "BR-05" in str(e)
    return False
with tempfile.TemporaryDirectory() as root:
    gone = os.path.join(root, "VSCode-gone")
    os.makedirs(os.path.join(root, "policies"))
    with open(os.path.join(root, "policies", "Mihrab.admx"), "wb") as f:
        f.write(b"<policyDefinitions/>")
    def _deny(path, *a, **k):
        raise PermissionError(13, "denied", path)
    P.open = _deny
    try:
        read_fails = _raises(lambda: P._policy_files(root))
    finally:
        del P.open
    walk_fails = _raises(lambda: P._policy_files(gone))
ok = walk_fails and read_fails
print(("  ✅ " if ok else "  ❌ ") + f"‏_policy_files: خطأُ المسح يُفشل={walk_fails}، وخطأُ القراءة={read_fails}")
bad += not ok

# ‏`_policy_tree_problems`: مرسًى موجبٌ لكلّ شجرة سطح مكتب، والويب والخادمُ خارجه.
with tempfile.TemporaryDirectory() as up:
    for rel, body in {
        "VSCode-win32-x64/policies/Mihrab.admx": b"<policyDefinitions/>",
        "VSCode-win32-x64/policies/en-us/Mihrab.adml": b"see https://code.visualstudio.com/x "
                                                       + P._policy_link(),              # تسرّب
        # بلا policies/ — وملفٌّ شارد لا يكفي مرسًى: يحمرّ
        "VSCode-linux-x64/resources/app/stray.mobileconfig": b"<key>PayloadType</key>",
        "vscode-web/out/main.js": b"",                                # ويبٌ: لا مرسى
        "vscode-reh-web-win32-x64/out/main.js": b"",                  # خادمٌ: ليس `VSCode-` بحالته
    }.items():
        p = os.path.join(up, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(body)
    probs, measured = P._policy_tree_problems(up)
    _p0, measured_empty = P._policy_tree_problems(os.path.join(up, "vscode-web"))
ok = (measured and not measured_empty and len(probs) == 2
      and any("VSCode-win32-x64/policies/en-us/Mihrab.adml" in p for p in probs)
      and any("VSCode-linux-x64" in p and "لا ملفَّ سياسةٍ" in p for p in probs))
print(("  ✅ " if ok else "  ❌ ") + "‏_policy_tree_problems: تسرّبٌ يُمسَك، وشجرةٌ بلا policies/ تحمرّ، والويبُ والخادمُ لا"
      + ("" if ok else f" — أعاد {probs!r}"))
bad += not ok

# والشاهدُ الإيجابيّ: ملفُّ ADML أو plist بلا رابط صفحة محراب يحمرّ (الرقعةُ لم تبلغ المولِّد، أو
# حذفت الرابطَ حذفًا كما فعل المرقِّعُ قبل الصفحة). و`policy.json` لينكس قيمٌ بلا أوصاف فلا يُطلَب فيه.
APP = "VSCode-darwin-arm64/محراب.app/Contents/Resources/app/policies"
with tempfile.TemporaryDirectory() as up:
    for rel, body in {
        APP + "/dev.mihrab.ide.mobileconfig": b"<key>PayloadType</key>",
        APP + "/en-us/dev.mihrab.ide.plist": b"<key>pfm_description</key> no link here",
        "VSCode-linux-x64/resources/app/policies/policy.json": b"{}",
        "VSCode-win32-x64/policies/Mihrab.admx": b"<policyDefinitions/>",
        "VSCode-win32-x64/policies/en-us/Mihrab.adml": b"<string>More information: </string>",
    }.items():
        p = os.path.join(up, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(body)
    without, _m = P._policy_tree_problems(up)
    with open(os.path.join(up, *(APP + "/en-us/dev.mihrab.ide.plist").split("/")), "wb") as f:
        f.write(b"<key>pfm_description</key> More information: " + P._policy_link())
    withlink, _m = P._policy_tree_problems(up)
ok = (len(without) == 2 and "VSCode-darwin-arm64" in without[0] and "VSCode-win32-x64" in without[1]
      and all("رابطَ صفحة محراب" in w for w in without)
      and len(withlink) == 1 and "VSCode-win32-x64" in withlink[0])
print(("  ✅ " if ok else "  ❌ ") + "‏_policy_tree_problems: ADML ويندوز وplist ماك بلا رابط صفحة محراب يحمرّان، ومعه لا، وpolicy.json لا يُطلَب فيه"
      + ("" if ok else f" — بلا الرابط {without!r}، ومعه {withlink!r}"))
bad += not ok

# وشجرتا ويندوز وماك بلا ملفٍّ موصوفٍ أصلًا: الشاهدُ أعمى فيحمرّ. ولينكس (‏policy.json وحده) لا.
with tempfile.TemporaryDirectory() as up:
    for rel, body in {
        "VSCode-win32-x64/policies/Mihrab.admx": b"<policyDefinitions/>",
        "VSCode-darwin-x64/محراب.app/Contents/Resources/app/policies/dev.mihrab.ide.mobileconfig":
            b"<key>PayloadType</key>",
        "VSCode-linux-x64/resources/app/policies/policy.json": b"{}",
    }.items():
        p = os.path.join(up, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(body)
    blind, _m = P._policy_tree_problems(up)
ok = (len(blind) == 2 and all("لا ملفَّ ADML أو plist" in b for b in blind)
      and any("VSCode-win32-x64" in b for b in blind) and any("VSCode-darwin-x64" in b for b in blind))
print(("  ✅ " if ok else "  ❌ ") + "‏_policy_tree_problems: ويندوز وماك بلا ملفٍّ موصوفٍ يحمرّان، ولينكس لا"
      + ("" if ok else f" — أعاد {blind!r}"))
bad += not ok
TOTAL = len(CASES) + 7
print(f"─── {TOTAL - bad}/{TOTAL} ───")
sys.exit(1 if bad else 0)
