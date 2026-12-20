# -*- coding: utf-8 -*-
"""[SIGN-07] سيرُ توقيع ويندوز (‏`release-windows.yml`) وقياسُ الموقَّع (‏`tests/bundle/check_signed.py`)،
و[SIGN-08] بروفةُ التوقيع في build-matrix.yml والسكربتُ المشترك بينهما (‏`tests/bundle/verify_signed.sh`)،
و[SIGN-09] إعدادُ الأثر في SignPath (‏`.signpath/artifact-configuration.xml`) وقيودُه على المثبِّتَين.

التوقيعُ نفسُه لا يُقاس قبل القبول في SignPath (لا مشروعَ ولا رمز)، فيُقاس ما يقرّر قبله وبعده:
  • البوّابة (وظيفةُ `ready`) كما هي ببيئاتٍ مزيَّفة: لا إعدادَ ⇒ خضراءُ بلا بناء، وإعدادٌ ناقصٌ أو فرعٌ
    غيرُ main أو إعادةُ تشغيلٍ ⇒ حمراء، والإعدادُ كاملًا ⇒ مفعَّل.
  • الحدود: ‏workflow_dispatch وحده، والبناءُ هو build-matrix.yml، والرمزُ في خطوتين وحدهما، وكلُّ إجراءٍ
    مثبَّتٌ بالإيداع (وفي build-matrix.yml كذلك، وما اشتركا فيه بالإيداع نفسِه [T38])، والعدّاءاتُ كلُّها من GitHub (شرطُ SignPath للمشاريع المفتوحة)، ولا ذاكرةَ مخبّأة.
  • ما يربط السيرَ بالبناء: اسمُ الأثر، والمعماريّتان، واسمُ المثبِّت، ومجموعةُ التزامن.
  • ‏`check_signed.problems` على حالاتٍ مزيَّفة: كلُّ مخالفةٍ تُرى، والسليمُ يمرّ.
  • ‏`read_signature` على ملفٍّ موقَّعٍ حقيقيّ حيث PowerShell (‏quick-windows).
  • البروفة: سكربتُ ما بعد التوقيع واحدٌ في السيرين، وشهادتُها مؤقّتةٌ غيرُ موثوقةٍ باسمٍ تعرفه check_signed،
    ولا يُرفع ما وقّعته، وتُمحى بعده. و`collect` يُشغَّل بـbash على آثار بناءٍ مزيَّفة.

    python tests/static/test_release_windows.py
"""
import copy
import importlib.util
import os
import pathlib
import re
import shutil
import struct
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")
sys.dont_write_bytecode = True

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")
WF = os.path.join(ROOT, ".github", "workflows", "release-windows.yml")
BM = os.path.join(ROOT, ".github", "workflows", "build-matrix.yml")
PKG = os.path.join(ROOT, "build", "package_assets.sh")
VS = os.path.join(ROOT, "tests", "bundle", "verify_signed.sh")
_spec = importlib.util.spec_from_file_location("_check_signed", os.path.join(ROOT, "tests", "bundle", "check_signed.py"))
CS = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(CS)

bad = ran = 0
# العددُ ثابت: حالةٌ تسقط من الجدول، أو فرعٌ لا يُبلَغ، يُنقص `ran` والاختبارُ أخضر.
TOTAL = 110


def report(ok, label, detail=""):
    global bad, ran
    ran += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok else " — " + detail))
    bad += not ok


def _read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


wf, bm, pkg, vs = _read(WF), _read(BM), _read(PKG), _read(VS)


def _job(text, name):
    m = re.search(r"^  " + re.escape(name) + r":\n((?:(?:    .*|\s*)\n)+?)(?=^  \S|\Z)", text, re.M)
    return m.group(1) if m else ""


def _run_block(job, name):
    m = re.search(r"^      - name: " + re.escape(name) + r"\n(?:        (?!run:).*\n)*        run: \|\n((?:(?:          .*)?\n)+)",
                  job, re.M)
    return "\n".join(l[10:] for l in m.group(1).splitlines()) + "\n" if m else ""


READY, BUILD, SIGN = _job(wf, "ready"), _job(wf, "build"), _job(wf, "sign")
report(bool(READY) and bool(BUILD) and bool(SIGN) and re.findall(r"^  (\w[\w-]*):$", wf.split("\njobs:\n", 1)[-1], re.M) == ["ready", "build", "sign"],
       "ثلاثُ وظائفَ بالترتيب: ready ثمّ build ثمّ sign")

# ── المُطلِق: يدُ صاحب المشروع وحدها ──
_on = re.search(r"^on:\n((?:  .*\n)+)", wf, re.M)
_triggers = re.findall(r"^  (\w+):", _on.group(1), re.M) if _on else []
report(_triggers == ["workflow_dispatch"], "يُطلَق بـworkflow_dispatch وحده (لا دفعَ ولا طلبَ دمجٍ ولا جدولة)", repr(_triggers))
report(re.search(r"^        options: \[test-signing, release-signing\]\n        default: test-signing$", wf, re.M) is not None,
       "السياسةُ اختيارٌ بين test-signing وrelease-signing، والافتراضُ الاختبار")
report(re.search(r"^concurrency:\n  group: release-windows\n  cancel-in-progress: false$", wf, re.M) is not None,
       "تشغيلةٌ واحدةٌ ولا إلغاء: طلبٌ ينتظر موافقةً لا يقطعه إطلاقٌ ثانٍ")
report(re.search(r"^permissions:\n  contents: read\n(?!  )", wf, re.M) is not None, "صلاحيّاتُ GitHub قراءةٌ وحدها")

# ── البوّابة: تُشغَّل كما هي ──
GATE = _run_block(READY, "إعدادُ SignPath")
report("enabled=" in GATE, "خطوةُ البوّابة تُستخرَج")
BASH = shutil.which("bash")


def gate(**env):
    with tempfile.TemporaryDirectory() as d:
        out = os.path.join(d, "out")
        open(out, "w").close()
        e = {k: v for k, v in os.environ.items() if not k.startswith(("SIGNPATH", "ORG", "PROJECT", "HAS_TOKEN"))}
        e.update({"REF": "refs/heads/main", "ATTEMPT": "1", "ORG": "", "PROJECT": "", "HAS_TOKEN": "false", "GITHUB_OUTPUT": out})
        e.update(env)
        r = subprocess.run([BASH, "-c", GATE], env=e, capture_output=True, timeout=30)
        return r.returncode, open(out, encoding="utf-8").read().strip(), r.stdout.decode("utf-8", "replace")


FULL = {"ORG": "0f0e", "PROJECT": "mihrab", "HAS_TOKEN": "true"}
CASES = [
    ("لا إعدادَ ⇒ خضراء، غيرُ مفعَّل، وإعلان", {}, 0, "enabled=false", "::notice"),
    ("الإعدادُ كاملًا ⇒ مفعَّل", FULL, 0, "enabled=true", ""),
    ("رمزٌ بلا متغيّرين ⇒ حمراء", {"HAS_TOKEN": "true"}, 1, "", "ناقص"),
    ("متغيّران بلا رمز ⇒ حمراء", {"ORG": "0f0e", "PROJECT": "mihrab"}, 1, "", "ناقص"),
    ("فرعٌ غيرُ main ⇒ حمراء ولو كمُل الإعداد", dict(FULL, REF="refs/heads/x"), 1, "", "main وحده"),
    ("فرعٌ غيرُ main ⇒ حمراء ولو غاب الإعداد", {"REF": "refs/heads/x"}, 1, "", "main وحده"),
    ("إعادةُ تشغيلٍ ⇒ حمراء", dict(FULL, ATTEMPT="2"), 1, "", "إعادةُ تشغيل"),
]
for label, env, rc, out, msg in CASES:
    if not BASH:
        report(False, "البوّابة: " + label, "لا bash")
        continue
    got_rc, got_out, got_msg = gate(**env)
    report(got_rc == rc and got_out == out and msg in got_msg, "البوّابة: " + label,
           "rc=%d out=%r msg=%r" % (got_rc, got_out, got_msg[-200:]))

# ── البناءُ والتوقيعُ خلف البوّابة ──
report(re.search(r"^    needs: ready\n    if: needs\.ready\.outputs\.enabled == 'true'\n    uses: \./\.github/workflows/build-matrix\.yml$", BUILD, re.M) is not None,
       "البناءُ هو build-matrix.yml نفسُه، ولا يجري إلّا مفعَّلًا")
report(not re.search(r"^    (secrets|permissions|with):", BUILD, re.M),
       "وظيفةُ البناء بلا `secrets:` (ولا inherit) ولا صلاحيّاتٍ ولا مُدخَلات: رمزُ SignPath لا يصل إلى npm وشيفرة الأطراف الأخرى")
report(re.search(r"^permissions:\n  contents: read\n(?!  )", bm, re.M) is not None
       and not re.search(r": *write\b|write-all", bm) and set(re.findall(r"secrets\.(\w+)", bm)) <= {"GITHUB_TOKEN"},
       "build-matrix.yml يطلب القراءةَ وحدها ولا سرَّ إلّا GITHUB_TOKEN: يُستدعى بلا وراثة أسرار، ولا ينشر من سير التوقيع")
report(re.search(r"^    needs: \[ready, build\]\n    if: needs\.ready\.outputs\.enabled == 'true'$", SIGN, re.M) is not None,
       "التوقيعُ بعد البناء، ولا يجري إلّا مفعَّلًا")
report(re.search(r"^  workflow_call:\n    outputs:\n      version:\n", bm, re.M) is not None and "${{ needs.build.outputs.version }}" in SIGN,
       "الإصدارُ من مُخرَج build-matrix.yml (‏workflow_call)")

# ── الرمز: خطوتان وحدهما ──
report(wf.count("secrets.SIGNPATH_API_TOKEN") == 2
       and "HAS_TOKEN: ${{ secrets.SIGNPATH_API_TOKEN != '' }}" in READY
       and "api-token: ${{ secrets.SIGNPATH_API_TOKEN }}" in SIGN
       and re.search(r"^    env:\n(?:      .*\n)*?      \S+: \$\{\{ secrets\.", SIGN, re.M) is None,
       "الرمزُ في البوّابة (وجودُه لا قيمتُه) وفي طلب التوقيع وحدهما")
report(len(re.findall(r"\$\{\{ secrets\.", wf)) == 2, "لا سرَّ آخرَ في السير")
_gate_vars = set(re.findall(r"vars\.(\w+)", READY))
_req = SIGN[SIGN.find("- name: طلبُ التوقيع"):SIGN.find("- name: الطلبُ لم يكتمل")]
report(_gate_vars == {"SIGNPATH_ORGANIZATION_ID", "SIGNPATH_PROJECT_SLUG"} and set(re.findall(r"vars\.(\w+)", _req)) == _gate_vars,
       "متغيّراتُ البوّابة هي متغيّراتُ طلب التوقيع: خطأٌ في اسمٍ لا يظهر أوّلَ مرّةٍ بعد القبول", repr(_gate_vars))
report("ARTIFACT_CONFIG: installers" in SIGN and "artifact-configuration-slug: ${{ env.ARTIFACT_CONFIG }}" in _req,
       "إعدادُ الأثر باسمه (‏installers) لا الافتراضيّ")

# ── الإجراءاتُ مثبَّتةٌ بالإيداع، والعدّاءاتُ من GitHub، ولا ذاكرةَ مخبّأة ──
_uses = re.findall(r"uses: (\S+)", wf)
_unpinned = [u for u in _uses if not u.startswith("./") and not re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", u)]
report(bool(_uses) and not _unpinned, "كلُّ إجراءٍ مثبَّتٌ بإيداعٍ كامل (‏40 حرفًا)", repr(_unpinned))
report(any(u.startswith("signpath/github-action-submit-signing-request@") for u in _uses), "طلبُ التوقيع بإجراء SignPath")
# ‏[T38] والبناءُ الذي يصنع ما يُوقَّع (build-matrix.yml، وفيه البروفة) مثبَّتٌ كذلك، والإجراءُ الواحدُ بإيداعٍ واحدٍ
# في السيرين: تحديثُه في أحدهما وحده يعني أنّ ما بُني غيرُ ما يقيسه سيرُ التوقيع.
PIN_HINT = ("الإيداعُ من: git ls-remote https://github.com/<الإجراء> 'refs/tags/<الوسم>' 'refs/tags/<الوسم>^{}'، "
            "وخذ سطرَ `^{}` إن جاء (وسمٌ معلَّم: السطرُ الآخر كائنُ الوسم لا إيداعُ الشيفرة)، وإلّا السطرَ الوحيد؛ "
            "والوسمُ بعده تعليقًا: ‎uses: <الإجراء>@<الإيداع>  # <الوسم>‎")
SPLIT_HINT = "اكتب الإيداعَ الجديد في السيرين معًا"


def pin_problems(files):
    """⇒ مخالفاتُ التثبيت في {اسمُ الملفّ: نصُّه}: إجراءٌ بلا إيداعٍ كامل، أو إجراءٌ بإيداعين، وكلٌّ بما يُصلحه."""
    out, shas = [], {}
    for name, text in files.items():
        uses = [u for u in re.findall(r"uses: (\S+)", text) if not u.startswith("./")]
        if not uses:
            out.append("%s: لا إجراءَ مقروء" % name)
        bad = [u for u in uses if not re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", u)]
        if bad:
            out.append("%s: غيرُ مثبَّت %r — %s" % (name, bad, PIN_HINT))
        for u in uses:
            a, _, sha = u.partition("@")
            shas.setdefault(a, {}).setdefault(sha, []).append(name)
    for a, by_sha in sorted(shas.items()):
        if len(by_sha) > 1:
            where = "، ".join("%s: %s" % ("+".join(sorted(set(n))), s[:12]) for s, n in sorted(by_sha.items()))
            out.append("%s بإيداعين (%s) — %s" % (a, where, SPLIT_HINT))
    return out


_pins = pin_problems({"build-matrix.yml": bm, "release-windows.yml": wf})
report(not _pins, "‏build-matrix.yml وrelease-windows.yml: كلُّ إجراءٍ مثبَّتٌ بإيداعٍ كامل، وما اشتركا فيه بإيداعٍ واحد", repr(_pins))
_A, _B = "actions/checkout@" + "a" * 40, "actions/checkout@" + "b" * 40
_p = pin_problems({"build-matrix.yml": "      - uses: actions/setup-node@v4\n", "release-windows.yml": "      - uses: %s\n" % _A})
report(any("build-matrix.yml: غيرُ مثبَّت" in g and "setup-node@v4" in g and "^{}" in g for g in _p),
       "التثبيت: إجراءٌ بوسمٍ يُسمّى بملفّه، ومعه من أين يُؤخذ الإيداع", repr(_p))
_p = pin_problems({"build-matrix.yml": "      - uses: %s\n" % _B, "release-windows.yml": "      - uses: %s\n" % _A})
report(any("build-matrix.yml: bbbbbbbbbbbb" in g and "release-windows.yml: aaaaaaaaaaaa" in g and "في السيرين معًا" in g for g in _p),
       "التثبيت: إجراءٌ بإيداعين يُسمّى كلُّ إيداعٍ بملفّه، ومعه أن يُكتب في السيرين", repr(_p))
_p = pin_problems({"build-matrix.yml": "steps:\n", "release-windows.yml": "      - uses: %s\n" % _A})
report(_p == ["build-matrix.yml: لا إجراءَ مقروء"], "التثبيت: ملفٌّ لا يُقرأ فيه إجراءٌ لا يمرّ خاليًا", repr(_p))
_runners = (re.findall(r"runs-on: (.+)", wf) + re.findall(r"\bos: ([\w.-]+)", bm)
            + [r for r in re.findall(r"runs-on: (.+)", bm) if r.strip() != "${{ matrix.os }}"])
report(bool(_runners) and all(re.fullmatch(r"(ubuntu|windows|macos)-[\w.-]+", r.strip()) for r in _runners),
       "كلُّ عدّاءٍ هنا وفي build-matrix.yml تستضيفه GitHub", repr(_runners))
report("actions/cache" not in wf + bm and not re.search(r"^\s+cache:", wf + bm, re.M),
       "لا ذاكرةَ مخبّأةً من بناءٍ سابق")

# ── ما يربط السيرَ بالبناء ──
report("name: mihrab-${{ matrix.arch }}-${{ runner.os }}" in bm and "pattern: mihrab-*-Windows" in SIGN,
       "اسمُ أثر البناء (‏mihrab-<معمارية>-Windows) هو ما يُنزَّل")
_win_arches = re.findall(r"os: windows-[\w.-]+,\s+arch: (\w+)", bm)
report(sorted(_win_arches) == sorted(CS.ARCHES) and "ARCHES=(%s)" % " ".join(CS.ARCHES) in vs and 'for arch in "${ARCHES[@]}"; do' in vs,
       "معماريّاتُ ويندوز في المصفوفة هي ما يُوقَّع وما يقيسه check_signed", repr(_win_arches))
report('STEM="Mihrab-$VERSION"' in pkg and '"$STEM-win-$VSCODE_ARCH-setup.exe"' in pkg
       and 'Mihrab-$version-win-$arch-setup.exe' in vs and 'Mihrab-$version-win-x64-setup.exe' in vs
       and CS.expected_names("1.2.3")[0] == "Mihrab-1.2.3-win-arm64-setup.exe",
       "اسمُ المثبِّت واحدٌ في التغليف والسكربت المشترك وcheck_signed")
report("          MIHRAB_REQUIRE_POWERSHELL=1 python tests/static/test_release_windows.py\n" in bm,
       "‏quick-windows يشترط PowerShell: ‏read_signature لا يُتخطّى هناك")
report("group: build-${{ github.workflow }}-${{ github.ref }}" in bm,
       "مجموعةُ تزامن البناء باسم السير المُطلِق: دفعاتُ main لا تُلغي بناءَ التوقيع")

# ── ترتيبُ الخطوات: رفعُ غيرِ الموقَّع ⇐ الطلب ⇐ القياس ⇐ البصمات ⇐ الرفع ──
VERIFY = 'run: bash tests/bundle/verify_signed.sh verify unsigned signed "$VERSION" '
COLLECT = 'run: bash tests/bundle/verify_signed.sh collect built unsigned "$VERSION"'
_order = [SIGN.find(s) for s in ("- name: المحاولةُ الأولى وحدها", COLLECT, "id: unsigned", "- name: موعدُ الموافقة", "signing-request@",
                                  "- name: الطلبُ لم يكتمل", VERIFY + '"${{ inputs.policy }}"',
                                  "name: mihrab-windows-signed-${{ inputs.policy }}")]
report(all(i >= 0 for i in _order) and _order == sorted(_order),
       "الترتيب: فحصُ المحاولة، فجمعُ المثبِّتَين، فرفعُهما، فالموعد، فالطلب، فشرحُ فشله، فالقياسُ والتثبيتُ والبصمات، فالرفع", repr(_order))
report(SIGN.find("- name: المحاولةُ الأولى وحدها") == SIGN.find("- name:"), "فحصُ المحاولة أوّلُ خطوات التوقيع")
report("if: failure() && steps.request.outcome == 'failure'" in SIGN, "شرحُ فشل الطلب يظهر حين يفشل الطلب وحده")
_vs_verify = vs[vs.find("  verify)"):vs.find("  *)")]
_steps = [_vs_verify.find(s) for s in ('"$PY_BIN" "$ROOT/tests/bundle/check_signed.py" "$unsigned" "$signed" "$version" "$policy"',
                                       "MSYS2_ARG_CONV_EXCL='*' /usr/bin/timeout 600 ", '[[ ! -f "$dir/Mihrab.exe" ]]',
                                       '(cd "$signed" && sha256sum Mihrab-*-setup.exe | tee SHA256SUMS)')]
report(all(i >= 0 for i in _steps) and _steps == sorted(_steps) and "/VERYSILENT" in _vs_verify and "'/MERGETASKS=!runcode'" in _vs_verify,
       "السكربت: القياسُ، فتثبيتٌ صامتٌ بلا تشغيلٍ بعده وسقفُه عشرُ دقائق، فـMihrab.exe نزل، فالبصماتُ من الموقَّع", repr(_steps))
report(SIGN.find("- name: الملخّص") > SIGN.find("name: mihrab-windows-signed-${{ inputs.policy }}") > 0
       and re.search(r"^      - name: قياسُ الموقَّع وتثبيتُه والبصمات\n(?:        #.*\n)*        timeout-minutes: 15\n", SIGN, re.M) is not None,
       "الملخّصُ بعد رفع الأثر (لا يذكر أثرًا لم يُرفع)، ولخطوة القياس والتثبيت سقفُ ربع ساعة")
_sum = _run_block(SIGN, "الملخّص")
report('>> "$GITHUB_STEP_SUMMARY"' in _sum and "لا يُنشر" in _sum and "publish_release.sh" in _sum and "cat signed/SHA256SUMS" in _sum,
       "الملخّص: تحذيرُ الاختبار، والبصمات، وأمرُ النشر")
_att = _run_block(SIGN, "المحاولةُ الأولى وحدها")
if BASH:
    _rc = [subprocess.run([BASH, "-c", _att], env=dict(os.environ, ATTEMPT=a), capture_output=True, timeout=30).returncode for a in ("1", "2")]
    report(bool(_att) and _rc == [0, 1], "التوقيع: المحاولةُ الأولى تمرّ والثانية («Re-run failed jobs») تُرفض", repr(_rc))
else:
    report(False, "التوقيع: فحصُ المحاولة", "لا bash")
report("github-artifact-id: ${{ steps.unsigned.outputs.artifact-id }}" in SIGN and "wait-for-completion: true" in SIGN
       and "output-artifact-directory: signed" in SIGN and "signing-policy-slug: ${{ inputs.policy }}" in SIGN,
       "الطلبُ يرسل أثرَ هذه التشغيلة، وينتظر، ويُنزّل الموقَّعَ بالسياسة المختارة")
_code = "\n".join(l for l in wf.splitlines() if not l.lstrip().startswith("#"))
# ‏publish_release.sh يُذكر في الملخّص نصًّا يُطبع (‏echo) لا أمرًا يجري.
report(not re.search(r"gh release|softprops|action-gh-release", _code)
       and all("echo" in l for l in _code.splitlines() if "publish_release" in l), "لا نشرَ من السير: النشرُ بيد صاحب المشروع")

# ── بروفةُ التوقيع [SIGN-08] ──
REH = _job(bm, "sign-rehearsal")
report(bool(REH) and re.search(r"^    needs: build\n    runs-on: windows-2022\n", REH, re.M) is not None
       and "VERSION: ${{ needs.build.outputs.version }}" in REH,
       "build-matrix.yml: وظيفةُ البروفة بعد البناء كلِّه، على ويندوز x64، بإصدار البناء")
report(REH.count(COLLECT) == 1 and REH.count(VERIFY + "rehearsal") == 1 and SIGN.count(COLLECT) == 1 and SIGN.count(VERIFY) == 1
       and sum("verify_signed.sh" in l for l in wf.splitlines() if not l.lstrip().startswith("#")) == 2,
       "السيران يناديان السكربتَ نفسَه بالأمرين نفسيهما: ما تقيسه البروفةُ هو ما يجري على الموقَّع")
_rorder = [REH.find(s) for s in (COLLECT, "- name: توقيعٌ بشهادةٍ مؤقّتة", VERIFY + "rehearsal", "- name: محوُ الشهادة والملفّات")]
report(all(i >= 0 for i in _rorder) and _rorder == sorted(_rorder), "البروفة: الجمع، فالتوقيع، فالقياس، فالمحو", repr(_rorder))
_subj = re.search(r"^      REHEARSAL_SUBJECT: (.+)$", REH, re.M)
report(bool(_subj) and _subj.group(1) == "CN=" + CS.REHEARSAL_CN and CS._subject_names(_subj.group(1)).get("CN") == CS.REHEARSAL_CN,
       "اسمُ شهادة البروفة واحدٌ في السير وcheck_signed", repr(_subj and _subj.group(1)))
_sign = REH[REH.find("- name: توقيعٌ بشهادةٍ مؤقّتة"):REH.find("- name: قياسُ الموقَّع وتثبيتُه والبصمات")]
report("New-SelfSignedCertificate -Type CodeSigningCert -Subject $env:REHEARSAL_SUBJECT" in _sign
       and "-CertStoreLocation Cert:\\CurrentUser\\My " in _sign and "Root" not in _sign and ".AddHours(2)" in _sign,
       "الشهادةُ ذاتيّةُ التوقيع في مخزن المستخدم وحده، لا في الجذور الموثوقة، وتعيش ساعتين")
report(re.search(r"sign /fd sha256 /sha1 \$cert\.Thumbprint ", _sign) is not None and not re.search(r"\s/(t|tr|td)\s", _sign)
       and "Copy-Item unsigned\\*.exe signed\\" in _sign,
       "‏signtool يوقّع نسخةً في signed/ بـSHA-256 بلا ختمِ وقت (لا خادمَ خارجيّ)، وunsigned/ يبقى الأصل")
report("upload-artifact" not in REH, "البروفةُ لا ترفع شيئًا: مثبِّتٌ بشهادةٍ مؤقّتةٍ لا يخرج من العدّاء")
_title = re.search(r"^      SIGN_TITLE: (.+)$", REH, re.M)
report(bool(_title) and _title.group(1) == CS.REHEARSAL_TITLE and 'REHEARSAL_TITLE="%s"' % CS.REHEARSAL_TITLE in vs
       and CS.error_title("rehearsal") == CS.REHEARSAL_TITLE and CS.error_title("test-signing") != CS.REHEARSAL_TITLE,
       "عنوانُ أخطاء البروفة واحدٌ في الوظيفة والسكربت وcheck_signed، ولا تحمله سياستا SignPath", repr(_title and _title.group(1)))
_rsum = _run_block(REH, "الملخّص")
report('>> "$GITHUB_STEP_SUMMARY"' in _rsum and "لا توقيعَ حقيقيّ، ولا أثرَ مرفوع" in _rsum
       and REH.find("- name: الملخّص") > REH.find(VERIFY + "rehearsal"),
       "ملخّصُ البروفة بعد قياسها يقول: لا توقيعَ حقيقيّ ولا أثرَ مرفوع")
report(_sign.count("::error title=$($env:SIGN_TITLE)::") == 2 and "title=بروفة" not in _sign and _sign.count("— ${hint}: ") == 2,
       "خطآ التوقيع في البروفة بعنوان الوظيفة وجملتِها، لا بعنوانٍ مكتوبٍ باليد")
report("Where-Object { $_.Directory.Parent.Name -match '^\\d+(\\.\\d+){3}$' }" in _sign and "MSYS2_ARG_CONV_EXCL='*' /usr/bin/timeout 600 " in vs,
       "‏signtool من مجلّدات الإصدار وحدها، والمهلةُ بمسار coreutils لا timeout الخاصّ بويندوز")
_clean = REH[REH.find("- name: محوُ الشهادة والملفّات"):]
report("if: always()" in _clean and "Where-Object Subject -eq $env:REHEARSAL_SUBJECT | Remove-Item" in _clean
       and "Remove-Item -Recurse -Force signed, unsigned, built" in _clean, "المحوُ يجري دائمًا: الشهادةُ باسمها، والمجلّداتُ الثلاثة")
_ruses = re.findall(r"uses: (\S+)", REH)
report(len(_ruses) == 3 and all(re.fullmatch(r"[\w.-]+/[\w.-]+@[0-9a-f]{40}", u) for u in _ruses) and set(_ruses) <= set(_uses),
       "إجراءاتُ البروفة مثبَّتةٌ بالإيداع نفسِه الذي في سير التوقيع", repr(_ruses))

# كتلُ pwsh في البروفة تُعرَب بمُعرب PowerShell نفسِه: خطأُ إعرابٍ (مثل `$hint:` داخل نصٍّ مزدوج، يُقرأ نطاقًا)
# يُسقط الخطوةَ كلَّها في كلّ تشغيلة، ولا يراه فحصٌ نصّيّ.
def _pwsh_blocks(job):
    out = []
    for m in re.finditer(r"^      - name: (.+)\n((?:        .*\n)+)", job, re.M):
        body = m.group(2)
        if re.search(r"^        shell: pwsh$", body, re.M):
            r = re.search(r"^        run: \|\n((?:(?:          .*)?\n)+)", body, re.M)
            if r:
                out.append((m.group(1), "\n".join(l[10:] for l in r.group(1).splitlines()) + "\n"))
    return out


_PSB = _pwsh_blocks(REH)
_ps_exe = shutil.which("powershell") or shutil.which("pwsh")
if _ps_exe and os.name == "nt":
    _parse_bad = []
    with tempfile.TemporaryDirectory() as _d:
        for _n, (_label, _code) in enumerate(_PSB):
            _f = os.path.join(_d, "b%d.ps1" % _n)
            with open(_f, "w", encoding="utf-8-sig") as _fh:
                _fh.write(_code)
            _r = subprocess.run([_ps_exe, "-NoProfile", "-NonInteractive", "-Command",
                                 "[Console]::OutputEncoding=[Text.Encoding]::UTF8; $e=$null; "
                                 "[void][System.Management.Automation.Language.Parser]::ParseFile($env:MIHRAB_PS_FILE,[ref]$null,[ref]$e); "
                                 "$e | ForEach-Object { $_.Message }"],
                                env=dict(os.environ, MIHRAB_PS_FILE=_f), capture_output=True, timeout=60)
            _msg = _r.stdout.decode("utf-8", "replace").strip()
            if _r.returncode != 0 or _msg:
                _parse_bad.append("%s: %s" % (_label, _msg or _r.stderr.decode("utf-8", "replace")[-200:]))
    report(len(_PSB) == 2 and not _parse_bad, "كتلتا pwsh في البروفة (التوقيعُ والمحو) يُعربهما PowerShell بلا خطأ",
           repr((len(_PSB), _parse_bad)))
elif os.environ.get("MIHRAB_REQUIRE_POWERSHELL") == "1":
    report(False, "إعرابُ كتل pwsh", "‏MIHRAB_REQUIRE_POWERSHELL=1 ولا PowerShell على ويندوز")
else:
    print("  ⏭️ إعرابُ كتل pwsh: لا PowerShell على ويندوز هنا (يُقاس في quick-windows)")
    ran += 1

# ‏collect كما هو، على آثار بناءٍ مزيَّفة.
def collect(version, files):
    with tempfile.TemporaryDirectory() as d:
        for rel in files:
            os.makedirs(os.path.join(d, "built", os.path.dirname(rel)), exist_ok=True)
            open(os.path.join(d, "built", rel), "wb").write(rel.encode())
        open(os.path.join(d, "upstream.json"), "w").write("{}")
        os.makedirs(os.path.join(d, "build", "lib"))
        shutil.copy(os.path.join(ROOT, "build", "lib", "pybin.sh"), os.path.join(d, "build", "lib"))
        r = subprocess.run([BASH, VS, "collect", "built", "unsigned", version], cwd=d, capture_output=True, timeout=60,
                           env={k: v for k, v in os.environ.items() if k != "GITHUB_ACTIONS"})
        got = sorted(os.listdir(os.path.join(d, "unsigned"))) if os.path.isdir(os.path.join(d, "unsigned")) else None
        return r.returncode, got, r.stderr.decode("utf-8", "replace")


def built(version):
    return (["mihrab-%s-Windows/Mihrab-%s-win-%s-setup.exe" % (a, version, a) for a in CS.ARCHES]
            + ["mihrab-x64-Windows/Mihrab-%s-win-x64.zip" % version])


for label, version, files, rc, want in [
    ("المثبِّتان وحدهما، بلا zip", "1.2.3", built("1.2.3"), 0, CS.expected_names("1.2.3")),
    ("مثبِّتٌ ناقص ⇒ فشل", "1.2.3", built("1.2.3")[:1], 1, None),
    # ملفّاتُه موجودةٌ باسمه: يُرفض لصيغته لا لغيابها.
    ("إصدارٌ من أربعة أجزاء ⇒ فشل ولو وُجدت ملفّاتُه", "1.2.3.4", built("1.2.3.4"), 1, None),
]:
    if not BASH:
        report(False, "collect: " + label, "لا bash")
        continue
    _rc, _got, _err = collect(version, files)
    report(_rc == rc and (want is None or _got == want), "collect: " + label, "rc=%d got=%r err=%r" % (_rc, _got, _err[-200:]))
if BASH:
    _r = subprocess.run([BASH, VS, "sign"], cwd=ROOT, capture_output=True, timeout=30)
    report(_r.returncode == 1 and "الاستعمال" in _r.stderr.decode("utf-8", "replace"), "السكربت: أمرٌ مجهولٌ ⇒ فشلٌ بالاستعمال")
    with tempfile.TemporaryDirectory() as _d:
        _r = subprocess.run([BASH, VS, "collect", "built", "unsigned", "1.2.3"], cwd=_d, capture_output=True, timeout=30)
    report(_r.returncode == 1 and "جذر المستودع" in _r.stderr.decode("utf-8", "replace"),
           "السكربت: خارجَ جذر المستودع ⇒ فشلٌ يقول ذلك، لا مساراتٌ خاطئةٌ بصمت")
    # فشلُ البروفة بعنوانها وبما يفعله صاحبُ الطلب، وفشلُ السير الحقيقيّ بعنوانه.
    for _t, _want, _hint in ((CS.REHEARSAL_TITLE, CS.REHEARSAL_TITLE, True), (None, "توقيع ويندوز", False)):
        with tempfile.TemporaryDirectory() as _d:
            open(os.path.join(_d, "upstream.json"), "w").write("{}")
            os.makedirs(os.path.join(_d, "build", "lib"))
            shutil.copy(os.path.join(ROOT, "build", "lib", "pybin.sh"), os.path.join(_d, "build", "lib"))
            _e = {k: v for k, v in os.environ.items() if k != "SIGN_TITLE"}
            _e["GITHUB_ACTIONS"] = "true"
            if _t:
                _e["SIGN_TITLE"] = _t
            _r = subprocess.run([BASH, VS, "collect", "built", "unsigned", "1.2.3"], cwd=_d, env=_e, capture_output=True, timeout=30)
        _out = _r.stdout.decode("utf-8", "replace")
        report(_r.returncode == 1 and ("::error title=%s::" % _want) in _out and (("لم يُرسَل شيءٌ إلى SignPath" in _out) == _hint),
               "السكربت: عنوانُ الخطأ «%s»%s" % (_want, "، ومعه أنّ شيئًا لم يُرسَل وأين السبب" if _hint else " بلا جملة البروفة"), repr(_out[-300:]))
else:
    report(False, "السكربت: أمرٌ مجهول", "لا bash")
    report(False, "السكربت: خارجَ الجذر", "لا bash")
    report(False, "السكربت: عنوانُ البروفة", "لا bash")
    report(False, "السكربت: عنوانُ السير", "لا bash")

# ── إعدادُ الأثر [SIGN-09] ──
try:
    CFG, _cfg_err = CS.load_config(), ""
except (ValueError, OSError) as e:
    CFG, _cfg_err = [], str(e)
report(not _cfg_err, "إعدادُ الأثر في المستودع يُقرأ: جذرُه، ومُعامِلُ version مطلوبًا، وzip فيه pe-file بتوقيعه", _cfg_err)
META = CS.INST.META
report([p for p, _ in CFG] == ["Mihrab-${version}-win-%s-setup.exe" % a for a in ("x64", "arm64")]
       and sorted(p.replace("${version}", "1.2.3") for p, _ in CFG) == CS.expected_names("1.2.3"),
       "إعدادُ الأثر: المثبِّتان باسمَي التغليف وcheck_signed، و`${version}` الإصدار", repr([p for p, _ in CFG]))
report(all(a == {"product-name": META.PRODUCT_SIGNED, "company-name": META.COMPANY, "product-version": "${version}"} for _, a in CFG),
       "قيودُ الإعداد هي ما يكتبه patch_win_metadata.py (‏PRODUCT_SIGNED وCOMPANY) والإصدارُ المبنيّ، بلا LegalCopyright",
       repr([a for _, a in CFG]))
_req2 = SIGN[SIGN.find("- name: طلبُ التوقيع"):SIGN.find("- name: الطلبُ لم يكتمل")]
report("          parameters: |\n            version: ${{ toJSON(env.VERSION) }}\n" in _req2,
       "طلبُ التوقيع يمرّر الإصدارَ مُعامِلَ version (‏JSON)، فيسمّي الإعدادُ المثبِّتَين ويقيد إصدارَهما")
_good_fields = {n: {"fields": {"ProductName": "Mihrab", "CompanyName": "Mihrab", "ProductVersion": "1.2.3"}} for n in CS.expected_names("1.2.3")}
report(CS.config_problems("1.2.3", _good_fields, CFG) == [], "قيودُ الإعداد: مثبِّتان سليمان يمرّان",
       repr(CS.config_problems("1.2.3", _good_fields, CFG)))


def cfg_case(label, signed, config, needle, hint):
    # والرسالةُ تقول أين تُصلح (‏hint): البياناتُ أم الإعداد.
    got = CS.config_problems("1.2.3", signed, config)
    report(any(needle in g and hint in g for g in got), "قيودُ الإعداد: " + label, repr(got))


_f = copy.deepcopy(_good_fields); _f[CS.expected_names("1.2.3")[1]]["fields"]["ProductVersion"] = "1.2.3+abc"
cfg_case("إصدارٌ بلاحقةٍ لا يساوي القيد ⇒ يُرفض", _f, CFG, "أن يُرفض طلبُ التوقيع الحقيقيّ", CS.DATA_HINT)
_f = copy.deepcopy(_good_fields); _f[CS.expected_names("1.2.3")[0]]["fields"]["ProductName"] = "محراب"
cfg_case("اسمُ منتجٍ آخر ⇒ يُرفض", _f, CFG, "ProductName", "build/patch_win_metadata.py")
cfg_case("إعدادٌ بلا مثبِّت arm64", _good_fields, CFG[:1], "يسمّي", CS.CONFIG_HINT)
cfg_case("مثبِّتٌ مكرَّرٌ في الإعداد", _good_fields, CFG + CFG[:1], "عناصرَ في إعداد الأثر", "artifact-configuration.xml")
cfg_case("إعدادٌ بلا قيد الإصدار (شرطُ SignPath Foundation)", _good_fields,
         [(p, {k: v for k, v in a.items() if k != "product-version"}) for p, a in CFG], "بلا قيد product-version", "فلا يُسقَط")


def load_case(label, xml, needle):
    with tempfile.TemporaryDirectory() as d:
        f = os.path.join(d, "c.xml")
        with open(f, "w", encoding="utf-8") as fh:
            fh.write(xml)
        try:
            CS.load_config(f)
            got = "لا خطأ"
        except ValueError as e:
            got = str(e)
    report(needle in got, "إعدادُ الأثر يُرفض: " + label, got)


_xml = _read(CS.CONFIG)
load_case("قيدٌ لا نقرأ حقلَه (file-version)", _xml.replace('company-name="Mihrab" product-version', 'file-version="1" company-name="Mihrab" product-version', 1), "قيدٌ لا نقرأ حقلَه")
load_case("pe-file بلا authenticode-sign", _xml.replace("<authenticode-sign />", "", 1), "authenticode-sign")
load_case("مُعامِلُ الإصدار غيرُ مطلوب", _xml.replace('required="true"', 'required="false"'), "المُعامِلات")
load_case("zip داخل zip (المثبِّتان ليسا في الجذر)", _xml.replace("<zip-file>", "<zip-file><zip-file>").replace("</zip-file>", "</zip-file></zip-file>"), "عنصرٌ غيرُ pe-file")
load_case("مساحةُ أسماءٍ أخرى", _xml.replace("artifact-configuration/v1", "artifact-configuration/v2"), "الجذرُ")
_bad = CS.problems("1.2.3", "rehearsal", {}, {}, config=CFG[:1])
report(any("إعدادُ الأثر يسمّي" in g for g in _bad), "check_signed.problems يقيس قيودَ الإعداد في كلّ سياسة، ومنها البروفة", repr(_bad[:3]))


def _broken_config():
    raise ValueError("مُعامِلاتٌ فاسدة")


_load, CS.load_config = CS.load_config, _broken_config
try:
    _bad = CS.problems("1.2.3", "rehearsal", {}, {})
finally:
    CS.load_config = _load
report(any("لا يُقرأ: مُعامِلاتٌ فاسدة" in g and "artifact-configuration.xml، ثمّ يُلصق" in g for g in _bad),
       "إعدادٌ لا يُقرأ ⇒ مخالفةٌ تقول سببَه وأين يُصلح", repr(_bad[-1:]))

# ── check_signed.problems ──
V = "1.143.18500"
FIELDS = {"ProductName": "Mihrab", "CompanyName": "Mihrab", "LegalCopyright": "Copyright © 2026 x", "ProductVersion": V}


def fake_pe(tag):
    """مثبِّتٌ مزيَّف: ‏MZ وترويسةُ PE32 (‏0x10b) بستّة عشر مُدخلًا، ثمّ متنٌ يميّزه `tag`، ثمّ «بيانات Inno»."""
    opt = bytearray(224)
    struct.pack_into("<H", opt, 0, 0x10B)
    head = bytearray(0x40)
    head[:2] = b"MZ"
    struct.pack_into("<I", head, 0x3C, 0x40)
    return bytes(head) + b"PE\0\0" + bytes(20) + bytes(opt) + (tag * 50) + b"inno-overlay-" + tag


def sign_pe(data, pad=b"\0\0\0", cert=b"CERT" * 8):
    """ما يفعله التوقيع: ‏CheckSum، ومُدخلُ الشهادات، وحشوٌ ثمّ الجدولُ في الآخر."""
    out = bytearray(data)
    opt = 0x40 + 24
    struct.pack_into("<I", out, opt + 64, 0xABCD)
    off = len(data) + len(pad)
    struct.pack_into("<II", out, opt + 96 + 32, off, len(cert))
    return bytes(out) + pad + cert


RAW = {n: fake_pe(n.encode()) for n in CS.expected_names(V)}


def side(status, subject="", signed=False):
    return {n: {"fields": dict(FIELDS), "status": status, "subject": subject,
                "bytes": sign_pe(RAW[n]) if signed else RAW[n]} for n in CS.expected_names(V)}


U = side("NotSigned")
S_REL = side("Valid", "CN=SignPath Foundation, O=SignPath Foundation, C=AT", True)
S_TEST = side("UnknownError", "CN=SignPath Test Certificate", True)
X64, ARM = CS.expected_names(V)[1], CS.expected_names(V)[0]


def bad_case(label, policy, u, s, needle):
    got = CS.problems(V, policy, u, s)
    report(any(needle in g for g in got), "check_signed: " + label, repr(got))


report(CS.problems(V, "release-signing", U, S_REL) == [], "check_signed: إصدارٌ سليمٌ يمرّ", repr(CS.problems(V, "release-signing", U, S_REL)))
report(CS.problems(V, "test-signing", U, S_TEST) == [], "check_signed: توقيعُ اختبارٍ سليمٌ يمرّ", repr(CS.problems(V, "test-signing", U, S_TEST)))
_s = copy.deepcopy(S_REL); _s.pop(CS.expected_names(V)[0])
bad_case("موقَّعٌ ناقص", "release-signing", U, _s, "الموقَّع:")
_s = copy.deepcopy(S_REL); _s["SHA256SUMS"] = {"fields": {}, "status": "NotSigned", "subject": ""}
bad_case("موقَّعٌ بملفٍّ زائد", "release-signing", U, _s, "الموقَّع:")
_u = copy.deepcopy(U); _u[CS.expected_names(V)[1]]["status"] = "Valid"
bad_case("غيرُ الموقَّع يحمل توقيعًا", "release-signing", _u, S_REL, "يحمل توقيعًا")
_s = copy.deepcopy(S_REL); _s[CS.expected_names(V)[0]]["fields"]["ProductVersion"] = "1.0.0"
bad_case("حقلٌ تغيّر بالتوقيع", "release-signing", U, _s, "ProductVersion تغيّر")
_s = copy.deepcopy(S_REL); _s[CS.expected_names(V)[1]]["status"] = "HashMismatch"
bad_case("إصدارٌ بتوقيعٍ غيرِ صالح", "release-signing", U, _s, "لا Valid")
bad_case("إصدارٌ بموقِّعٍ آخر", "release-signing", U, side("Valid", "CN=Someone Else", True), "الموقِّع")
bad_case("إصدارٌ باسمٍ يحوي الموقِّعَ ولا يساويه", "release-signing", U,
         side("Valid", 'CN="Not SignPath Foundation Ltd", O=Not SignPath Foundation Ltd', True), "الموقِّع")
_s = copy.deepcopy(S_REL); _s[X64]["bytes"], _s[ARM]["bytes"] = _s[ARM]["bytes"], _s[X64]["bytes"]
bad_case("المثبِّتان متبادلان بين الاسمين", "release-signing", U, _s, "ليس غيرَ الموقَّع نفسَه")
_s = copy.deepcopy(S_REL); _b = bytearray(_s[X64]["bytes"]); _b[300] ^= 1; _s[X64]["bytes"] = bytes(_b)
bad_case("بايتٌ تغيّر في المتن", "release-signing", U, _s, "عند البايت 300")
_s = copy.deepcopy(S_REL); _s[X64]["bytes"] = sign_pe(RAW[X64], pad=b"\0x\0")
bad_case("بين الأصل والجدول بايتٌ غيرُ صفريّ", "release-signing", U, _s, "غيرُ صفريّة")
_s = copy.deepcopy(S_REL); _s[X64]["bytes"] = sign_pe(RAW[X64]) + b"tail"
bad_case("بعد جدول الشهادات ذيل", "release-signing", U, _s, "جدولُ الشهادات")
_s = copy.deepcopy(S_REL); _s[X64]["bytes"] = RAW[X64]
bad_case("موقَّعٌ بلا جدول شهادات", "release-signing", U, _s, "جدولُ الشهادات")
_s = copy.deepcopy(S_TEST); _s[X64]["status"] = "HashMismatch"
bad_case("اختبارٌ عُبث به بعد توقيعه", "test-signing", U, _s, "HashMismatch")
bad_case("اختبارٌ بشهادةٍ غيرِ SignPath", "test-signing", U, side("UnknownError", "CN=Someone", True), "ليس شهادةَ SignPath")
bad_case("توقيعُ اختبارٍ يُرفض سياسةَ إصدار", "release-signing", U, S_TEST, "لا Valid")
bad_case("اختبارٌ لم يُوقَّع", "test-signing", U, side("NotSigned", "", True), "NotSigned")
bad_case("سياسةٌ مجهولة", "prod", U, S_REL, "سياسةٌ مجهولة")
S_REH = side("UnknownError", "CN=" + CS.REHEARSAL_CN, True)
report(CS.problems(V, "rehearsal", U, S_REH) == [], "check_signed: بروفةٌ سليمةٌ تمرّ", repr(CS.problems(V, "rehearsal", U, S_REH)))
bad_case("بروفةٌ بتوقيعٍ موثوق (ليست شهادةَ البروفة)", "rehearsal", U, side("Valid", "CN=" + CS.REHEARSAL_CN, True), "rehearsal يقبل")
bad_case("بروفةٌ باسمٍ آخر", "rehearsal", U, side("UnknownError", "CN=SignPath Test Certificate", True), "لا CN=")
bad_case("بروفةٌ باسمٍ يحوي اسمَها ولا يساويه", "rehearsal", U, side("UnknownError", "CN=" + CS.REHEARSAL_CN + " 2", True), "لا CN=")
_s = copy.deepcopy(S_REH); _s[X64]["status"] = "HashMismatch"
bad_case("بروفةٌ عُبث بها بعد توقيعها", "rehearsal", U, _s, "HashMismatch")
_s = copy.deepcopy(S_REH); _b = bytearray(_s[ARM]["bytes"]); _b[200] ^= 1; _s[ARM]["bytes"] = bytes(_b)
bad_case("بروفةٌ ببايتٍ تغيّر", "rehearsal", U, _s, "عند البايت 200")
bad_case("شهادةُ البروفة لا تمرّ سياسةَ الاختبار", "test-signing", U, S_REH, "ليس شهادةَ SignPath")

# ── read_signature على ملفٍّ موقَّعٍ حقيقيّ ──
_ps = shutil.which("powershell") or shutil.which("pwsh")
if _ps and os.name == "nt":
    _signed = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
    st, subj = CS.read_signature(_signed)
    # ‏powershell.exe موقَّعٌ بالفهرس (‏catalog) لا مضمَّنًا: Valid وموقِّعُه Microsoft.
    report(st == "Valid" and "Microsoft" in subj, "read_signature: ‏powershell.exe ‏Valid وموقِّعُه Microsoft", repr((st, subj)))
    with tempfile.TemporaryDirectory() as d:
        # سكربتُ PowerShell صيغةٌ يقبل Authenticode توقيعَها: بلا توقيعٍ ⇒ NotSigned (والنصُّ المجرَّد UnknownError).
        p = os.path.join(d, "plain.ps1")
        with open(p, "w") as f:
            f.write("Write-Output 1\n")
        st, subj = CS.read_signature(p)
    report(st == "NotSigned" and subj == "", "read_signature: ملفٌّ بلا توقيع ‏NotSigned", repr((st, subj)))
elif os.environ.get("MIHRAB_REQUIRE_POWERSHELL") == "1":
    # ‏quick-windows يضبطه: تخطٍّ هناك يعني أنّ read_signature لم يُقَس قطّ ولا يحمرّ شيء.
    report(False, "read_signature", "‏MIHRAB_REQUIRE_POWERSHELL=1 ولا PowerShell على ويندوز")
    ran += 1
else:
    print("  ⏭️ read_signature: لا PowerShell على ويندوز هنا (يُقاس في quick-windows)")
    ran += 2

print("─── %d/%d ───" % (ran - bad, TOTAL))
if ran != TOTAL:
    print("❌ جرى %d فحصًا لا %d" % (ran, TOTAL))
    sys.exit(1)
if bad:
    sys.exit(1)
print("✅ [SIGN-07] %d/%d" % (ran, TOTAL))
