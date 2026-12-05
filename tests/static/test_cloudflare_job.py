# -*- coding: utf-8 -*-
"""[DEP-01] وظيفةُ `cloudflare` في `docs-pages.yml`: حدودُها، وخطوتا المشروع والتحقّق على مضيفٍ مزيَّف.

النشرُ نفسُه لا يُقاس قبل الدمج (يحتاج المفتاحَ الحقيقيّ ولا يجري إلّا على main)، فما يمنع نشرًا
أخضرَ لم يحدث هو خطوتان مكتوبتان في الـYAML. وعطبٌ فيهما يجعل الإخفاقَ صامتًا لا أحمر، فيُشغَّلان
هنا كما هما ببديلٍ لـcurl وnpx وsleep (وjq حين يغيب): كلُّ فرعٍ برمز خروجه ورسالته.

    python tests/static/test_cloudflare_job.py
"""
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
WF = os.path.join(ROOT, ".github", "workflows", "docs-pages.yml")

bad = ran = 0
SLEPT = 0
# العددُ ثابت: حالةٌ تسقط من الجدول، أو فرعٌ لا يُبلَغ، يُنقص `ran` والاختبارُ أخضر.
TOTAL = 25


def report(ok, label, detail=""):
    global bad, ran
    ran += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok else " — " + detail))
    bad += not ok


def _bash():
    """bash الذي يشغّل السكربتات: على ويندوز bash ‏Git لا ‏WSL (‏System32 يسبقه في PATH من PowerShell)."""
    found = shutil.which("bash")
    if os.name != "nt" or (found and "system32" not in found.lower()):
        return found
    git = shutil.which("git")
    for rel in ((os.pardir, "bin", "bash.exe"), (os.pardir, os.pardir, "bin", "bash.exe")):
        c = os.path.normpath(os.path.join(os.path.dirname(git or ""), *rel))
        if git and os.path.isfile(c):
            return c
    return None


with open(WF, encoding="utf-8") as f:
    text = f.read()

# الوظيفةُ نصًّا: من `  cloudflare:` إلى الوظيفة التالية في العمود نفسِه (مفتاحٌ لا تعليق).
_m = re.search(r"^  cloudflare:\n(.*?)(?=^  [A-Za-z_-]+:\s*$)", text, re.M | re.S)
job = _m.group(1) if _m else ""
report(bool(job), "الوظيفةُ `cloudflare` في docs-pages.yml")


def _run_block(name):
    """كتلةُ `run: |` للخطوة المسمّاة، بلا إزاحتها."""
    m = re.search(r"^      - name: " + re.escape(name) + r"\n(?:        (?!run:).*\n)*        run: \|\n((?:(?:          .*)?\n)+)",
                  job, re.M)
    if not m:
        return ""
    return "\n".join(l[10:] for l in m.group(1).splitlines()) + "\n"


# ── الحدود: ما يمنع نشرَ فرعٍ آخر على الإنتاج، ومفتاحًا يراه غيرُ من يحتاجه ──
_if = re.search(r"^    if: (.*)$", job, re.M)
# الشرطُ كلُّه لا جزؤه: ‏`… || …` يحمل النصَّين ويسمح بكلّ فرع.
report(bool(_if) and " ".join(_if.group(1).split()) == "github.ref == 'refs/heads/main' && github.event_name != 'schedule'",
       "الوظيفةُ على main وحده ولا تعمل في الجدولة",
       "‏`workflow_dispatch` من فرعٍ آخر ينشره على الإنتاج: %r" % (_if.group(1) if _if else None))
report(re.search(r"^    environment:\n      name: cloudflare$", job, re.M) is not None,
       "الوظيفةُ في بيئة `cloudflare` (قاعدةُ الفرع وسرّاه)")
report(re.search(r"^    permissions:\n      contents: read\n(?!      )", job, re.M) is not None,
       "صلاحيّاتُ GitHub في الوظيفة قراءةٌ وحدها")
report(re.search(r"^    defaults:\n      run:\n(?:        .*\n)*?        shell: bash\n", job, re.M) is not None,
       "الخطواتُ بـ`shell: bash` (‏-eo pipefail)، لا الافتراضيّ `bash -e` الذي يُخفي فشلَ أوّل الأنبوب")
_jobenv = re.search(r"^    env:\n((?:      .*\n)+)", job, re.M)
report(_jobenv is not None and "secrets." not in _jobenv.group(1),
       "المفتاحُ ليس في بيئة الوظيفة (يراه التثبيتُ حينئذٍ)")
_secret_steps = re.findall(r"^      - name: (.*)\n        env:\n(?:          .*\n)*?          CLOUDFLARE_API_TOKEN: \$\{\{ secrets\.", job, re.M)
report(job.count("secrets.CLOUDFLARE_API_TOKEN") == 3 and len(_secret_steps) == 3,
       "المفتاحُ في الخطوات الثلاث التي تكلّم Cloudflare وحدها", repr(_secret_steps))
report("npm ci --ignore-scripts" in job and "npx --yes" not in job and job.count("npx --no-install wrangler") == 2,
       "wrangler من القفل وحده (‏`npm ci --ignore-scripts` و`npx --no-install`)")

PROJECT_SH = _run_block("مشروعُ Cloudflare Pages")
VERIFY_SH = _run_block("تحقّقٌ ممّا يخدمه المضيف")
report(bool(PROJECT_SH) and bool(VERIFY_SH), "خطوتا المشروع والتحقّق تُستخرَجان")

# ── المضيفُ المزيَّف ──
CURL = r'''#!/bin/bash
out=""; fmt=""; head=0; url=""
while [ $# -gt 0 ]; do case "$1" in -o) out=$2; shift 2;; -w) fmt=$2; shift 2;; -H) shift 2;; -sSI|-I) head=1; shift;; -*) shift;; *) url=$1; shift;; esac; done
emit() { if [ -n "$out" ]; then printf '%s' "$1" > "$out"; else printf '%s' "$1"; fi; }
case "$url" in
  https://api.cloudflare.com/*)
    n=$(( $(cat "$M_STATE/api" 2>/dev/null || echo 0) + 1 )); echo $n > "$M_STATE/api"
    if [ "$M_NET" = fail ]; then [ -n "$fmt" ] && printf 000; echo "curl: (6) Could not resolve host" >&2; exit 6; fi
    codes=${M_CODES:-200}; code=$(echo "$codes" | cut -d, -f$n); [ -z "$code" ] && code=${codes##*,}
    sha=$M_SHA; [ -n "$M_STALE" ] && [ "$n" -le "$M_STALE" ] && sha=old
    # آخرُ نشرٍ على هذا الإيداع دائمًا، ونشرُ الإنتاج على `$sha`: ‏`M_SHA=zzz` = المعاينةُ وصلت والإنتاجُ لا.
    emit "{\"result\":{\"production_branch\":\"${M_BRANCH:-main}\",\"subdomain\":\"proj-x.pages.test\",\"latest_deployment\":{\"deployment_trigger\":{\"metadata\":{\"commit_hash\":\"$GITHUB_SHA\"}}},\"canonical_deployment\":{\"deployment_trigger\":{\"metadata\":{\"commit_hash\":\"$sha\"}}}}}"
    [ -n "$fmt" ] && printf '%s' "$code";;
  */dl/) [ -n "$fmt" ] && printf '%s' "${M_DL:-302}";;
  */dl/releases.json) emit "${M_MAN:-MANIFEST}";;
  */) n=$(( $(cat "$M_STATE/root" 2>/dev/null || echo 0) + 1 )); echo $n > "$M_STATE/root"
      # ‏M_TLS=fail: لا يُتَّصل أبدًا؛ وعددٌ: يفشل أوّلَ N أسئلة (شهادةٌ لم تصدر بعد).
      if [ "$M_TLS" = fail ] || { [ -n "$M_TLS" ] && [ "$n" -le "$M_TLS" ]; }; then echo "curl: (35) TLS connect error" >&2; exit 35; fi
      if [ "$head" = 1 ]; then echo "HTTP/2 200"; [ "$M_CSP" != no ] && echo "content-security-policy: default-src 'none'"; fi;;
  *) echo "curl: عنوانٌ لا يعرفه المضيفُ المزيَّف: $url" >&2; exit 7;;
esac
exit 0
'''
NPX = '#!/bin/bash\necho "npx $*" >> "$M_STATE/npx.log"\n'
SLEEP = '#!/bin/bash\necho "$1" >> "$M_STATE/sleeps"\n'
# ‏jq حين يغيب (ويندوز)، وعلى لينكس jq نفسُه: ‏`-r '.a.b.c' [ملف]` يمشي المسارَ كلَّه كما يمشيه jq،
# فمسارٌ آخرُ مفتاحه صحيحٌ وأوّلُه خطأ (‏`latest_deployment` بدل `canonical_deployment`) يُرى `null`.
JQ = r'''#!/bin/bash
exec "$M_PY" -c '
import json, sys
v = json.load(open(sys.argv[2], encoding="utf-8") if len(sys.argv) > 2 else sys.stdin)
for k in sys.argv[1].lstrip(".").split("."):
    v = v.get(k) if isinstance(v, dict) else None
print("null" if v is None else v)' "$2" ${3:+"$3"}
'''

BASH = _bash()


def run(script, **env):
    """⇒ (رمزُ الخروج، الإخراج، ما كُتب في GITHUB_ENV، نداءاتُ npx، نداءاتُ الواجهة)."""
    with tempfile.TemporaryDirectory() as tmp:
        b = os.path.join(tmp, "bin")
        st = os.path.join(tmp, "state")
        ws = os.path.join(tmp, "ws", "public", "dl")
        for d in (b, st, ws):
            os.makedirs(d)
        tools = {"curl": CURL, "npx": NPX, "sleep": SLEEP}
        if not shutil.which("jq"):
            tools["jq"] = JQ
        for n, body in tools.items():
            with open(os.path.join(b, n), "w", encoding="utf-8", newline="\n") as f:
                f.write(body)
        with open(os.path.join(ws, "releases.json"), "w", encoding="utf-8", newline="") as f:
            f.write("MANIFEST")
        sh = os.path.join(tmp, "step.sh")
        with open(sh, "w", encoding="utf-8", newline="\n") as f:
            f.write(script)
        genv = os.path.join(tmp, "github_env")
        open(genv, "w").close()
        e = dict(os.environ, M_STATE=st, RUNNER_TEMP=st, GITHUB_ENV=genv, GITHUB_WORKSPACE=os.path.join(tmp, "ws"),
                 GITHUB_SHA="abc123", PROJECT="proj", CLOUDFLARE_API_TOKEN="t", CLOUDFLARE_ACCOUNT_ID="acct",
                 SUBDOMAIN="proj-x.pages.test", M_SHA="abc123", M_PY=sys.executable)
        e.pop("CREATED", None)
        e.update(env)
        # صدفةُ الوظيفة (‏`shell: bash`، يُقاس أعلاه): ‏`bash --noprofile --norc -eo pipefail {0}`.
        # والبديلُ أوّلَ PATH بصيغة bash.
        r = subprocess.run([BASH, "-c", 'chmod +x "$1"/*; PATH="$(cygpath -u "$1" 2>/dev/null || echo "$1"):$PATH"; '
                            'exec bash --noprofile --norc -eo pipefail "$2"', "_", b, sh], env=e, capture_output=True)
        out = (r.stdout + r.stderr).decode("utf-8", "replace")

        def rd(p):
            return open(p, encoding="utf-8").read() if os.path.exists(p) else ""
        api = rd(os.path.join(st, "api")).strip()
        global SLEPT
        SLEPT = rd(os.path.join(st, "sleeps")).split().count("10")   # نومٌ بمدّته: ‏`sleep 1` لا يُعَدّ
        return r.returncode, out, rd(genv), rd(os.path.join(st, "npx.log")), int(api or 0)


if not BASH:
    report(False, "خطوتا Cloudflare على مضيفٍ مزيَّف", "لا bash في PATH")
elif PROJECT_SH and VERIFY_SH:
    # ── خطوةُ المشروع ──
    rc, out, genv, npx, _ = run(PROJECT_SH)
    report(rc == 0 and "SUBDOMAIN=proj-x.pages.test" in genv and "CREATED" not in genv and not npx,
           "مشروعٌ قائمٌ بفرع main ⇒ عنوانُه يُصدَّر ولا إنشاء", repr((rc, out[-200:], genv, npx)))
    rc, out, genv, npx, _ = run(PROJECT_SH, M_CODES="404,200")
    report(rc == 0 and "pages project create proj --production-branch main" in npx and "CREATED=1" in genv,
           "مشروعٌ غائب ⇒ يُنشأ بفرع إنتاجٍ main ويُعلَّم أنّه جديد", repr((rc, out[-200:], genv, npx)))
    rc, out, genv, npx, _ = run(PROJECT_SH, M_BRANCH="production")
    report(rc == 1 and "::error::" in out and "production" in out and "SUBDOMAIN" not in genv,
           "مشروعٌ بفرع إنتاجٍ غيرِ main ⇒ يسقط (وإلّا صار النشرُ معاينةً خضراء)", repr((rc, out[-200:])))
    for codes, label in (("403", "مفتاحٌ مرفوض (403)"), ("404,403", "إنشاءٌ ثمّ مشروعٌ لا يُقرأ")):
        rc, out, genv, npx, _ = run(PROJECT_SH, M_CODES=codes)
        report(rc == 1 and "::error::" in out and codes[-3:] in out, label + " ⇒ يسقط برمزه",
               repr((rc, out[-200:])))
    rc, out, genv, npx, _ = run(PROJECT_SH, M_NET="fail")
    report(rc == 1 and "::error::" in out and "000" in out,
           "فشلُ الشبكة ⇒ رسالةٌ بـ000، لا خروجٌ صامتٌ بـ`-e`", repr((rc, out[-200:])))

    # ── خطوةُ التحقّق ──
    rc, out, _, _, api = run(VERIFY_SH)
    report(rc == 0 and api == 1, "المضيفُ يخدم هذا البناء ⇒ أخضرُ من أوّل سؤال", repr((rc, api, out[-200:])))
    rc, out, _, _, api = run(VERIFY_SH, M_STALE="2")
    report(rc == 0 and api == 3 and SLEPT == 2, "انتشارٌ يتأخّر سؤالين ⇒ ينتظر (‏10 ثوانٍ لكلّ سؤال) ثمّ يخضرّ",
           repr((rc, api, SLEPT, out[-200:])))
    for env, why, label in (
            (dict(M_SHA="zzz"), "نشرُ الإنتاج على zzz", "نشرُ الإنتاج على إيداعٍ آخر (والمعاينةُ على هذا)"),
            (dict(M_CSP="no"), "بلا Content-Security-Policy", "المضيفُ لا يرسل السياسة (لم يقرأ `_headers`)"),
            (dict(M_DL="404"), "أعاد 404 لا 302", "‏`/dl/` لا يحوّل (لم يقرأ `_redirects`)"),
            (dict(M_MAN="OTHER"), "يخالف مخرَجَ هذا البناء", "المانيفستُ المخدوم غيرُ ما بُني")):
        rc, out, _, _, api = run(VERIFY_SH, **env)
        report(rc == 1 and "::error::" in out and why in out and api == 12 and SLEPT == 12,
               label + " ⇒ يسقط بعد مهلته", repr((rc, api, SLEPT, out[-200:])))
    rc, out, _, _, api = run(VERIFY_SH, M_TLS="fail")
    report(rc == 1 and "بلا Content-Security-Policy" in out and api == 12 and SLEPT == 12,
           "عنوانٌ لا يُتَّصل به (شهادتُه لم تصدر) ⇒ يسقط بعد مهلته", repr((rc, api, out[-200:])))
    rc, out, _, _, api = run(VERIFY_SH, M_TLS="2")
    report(rc == 0 and api == 3 and SLEPT == 2, "عنوانٌ يُتَّصل به بعد سؤالين ⇒ ينتظر ثمّ يخضرّ",
           repr((rc, api, SLEPT, out[-200:])))
    rc, out, _, _, api = run(VERIFY_SH, M_SHA="zzz", CREATED="1")
    report(rc == 1 and api == 60 and SLEPT == 60, "مشروعٌ أُنشئ الآن ⇒ مهلةٌ أطول (شهادةُ عنوانه الجديد)",
           repr((rc, api, SLEPT)))

report(ran + 1 == TOTAL, "عددُ الفحوص ثابت (%d)" % TOTAL, "جرى %d" % (ran + 1))
print("─── %d/%d ───" % (ran - bad, ran))
sys.exit(1 if bad else 0)
