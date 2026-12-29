# -*- coding: utf-8 -*-
"""‏`build/sign_mac.sh`: توقيعُ حزمة ماك وتوثيقُها [MAC-SIGN].

طريقتان: مؤقّتٌ ما لم يُطلب غيرُه، وDeveloper ID مع توثيق آبل حين يُطلب صراحةً بـ`MIHRAB_MAC_SIGN=developer-id`.

**السكربتُ يُشغَّل كلُّه هنا، لا يُقرأ نصًّا**، على أيّ نظام: شجرةٌ مؤقّتةٌ لكلّ حالةٍ فيها نسختُه و`.upstream` صغيرٌ
(‏product.json وsign.ts وحزمةٌ فارغة)، وأدواتُ ماك (‏security وcodesign وxcrun وspctl وnode …) بدائلُ في أوّل PATH
تُعيد مخرجاتٍ مسجّلةً وتكتب سجلَّ استدعاءاتها. فيُقاس السلوك: كلُّ فشلٍ يُسقط البناء (لا `|| true` ولا `echo`
بدل `exit`)، والختمُ قبل سؤال Gatekeeper، وطلبُ developer-id بلا سرٍّ لا يرجع إلى المؤقّت، ولا قيمةَ سرٍّ في
المخرجات ولو ورث السكربتُ التتبّعَ من بيئته. والقراءةُ النصّيّةُ وحدها جُرّبت قبل هذا، فمرّت عليها كسورٌ واقعيّة.
والحالاتُ مستقلّة (شجرةٌ لكلٍّ منها)، فتُشغَّل معًا (‏`_in_parallel`).

**وحدُّه معلَن**: البدائلُ تقول ما تقوله آبل في الحالات المسجّلة، لا ما تقوله آبل غدًا. فآبل نفسُها وsign.ts
الحقيقيّ تُقاس أوّلَ مرّةٍ في تشغيلٍ تجريبيٍّ لسير الإصدار على عدّاء ماك بالأسرار الحقيقيّة؛ وإن كان Gatekeeper
معطّلًا على العدّاء فالمقيسُ هناك شرطُ notarized، ويُسأل Gatekeeper الحقيقيّ بتنزيل الأرشيف على جهازٍ نظيف.
وأذوناتُ الملفّات (‏`find ! -perm`) لا تُقاس على ويندوز: NTFS لا يحمل أذونات POSIX.
تشغيلُها وحدَها: ‏`python tests/static/lint_patchers.py --module build.sign_mac_sh`.
"""
import base64
import glob
import json
import os
import re
import shutil
import subprocess
import tempfile
import time

from lint_checks._framework import ROOT, _bash, _read, check
from lint_checks._parallel import _in_parallel

_SCRIPT = os.path.join(ROOT, "build", "sign_mac.sh")
_SECRETS = ("MACOS_CERT_P12_BASE64", "MACOS_CERT_PASSWORD", "APPLE_API_KEY_P8",
            "APPLE_API_KEY_ID", "APPLE_API_ISSUER_ID", "APPLE_TEAM_ID")
_TEAM = "TEAM123456"
# قيمٌ يُبحث عنها في المخرجات. الشهادةُ بـbase64 صالحٍ (يُفكّ فعلًا)، فيُبحث عن الصيغتين. وكلُّ قيمةٍ تبدأ ببادئةٍ
# مميّزة (‏Qz7…)، فطباعةُ جزءٍ منها تُرى أيضًا.
_P12_RAW = "Qz7p12-VALUE-OF-P12"
_SECRET_ENV = {
    "MACOS_CERT_P12_BASE64": base64.b64encode(_P12_RAW.encode()).decode(),
    "MACOS_CERT_PASSWORD": "Qz7pw-VALUE-OF-CERT-PASSWORD",
    "APPLE_API_KEY_P8": "-----BEGIN PRIVATE KEY-----\nQz7key-VALUE-OF-API-KEY\n-----END PRIVATE KEY-----",
    "APPLE_API_KEY_ID": "KEYID12345",
    "APPLE_API_ISSUER_ID": "issuer-0000",
    "APPLE_TEAM_ID": _TEAM,
}
_MUST_NOT_PRINT = ("Qz7", "VALUE-OF", _SECRET_ENV["MACOS_CERT_P12_BASE64"][:12], "deadbeefkcpass")
_ID_LINE = '  1) 0123456789ABCDEF0123456789ABCDEF01234567 "Developer ID Application: Test Person ({})"\n'
_SIGN_TS = ("const a = 'An application in Visual Studio Code wants to use AppleScript.';\n"
            "const b = 'An application in Visual Studio Code wants to use the Microphone.';\n")
_NAME = "محراب"
_PREFIX = "mihrab-l0-macsign-"

# بديلٌ واحدٌ لأدوات ماك كلّها، يُنسخ باسم كلّ أداةٍ ويعرفها من اسمه (لا `exec bash` ثانٍ: ويندوز يُبطئه).
_FAKE = r'''#!/bin/bash
name=${0##*/}
echo "$name $*" >> "$FAKE_LOG"
[[ -z "${MACOS_CERT_P12_BASE64:-}${MACOS_CERT_PASSWORD:-}${APPLE_API_KEY_P8:-}" ]] || echo "env-secret $name" >> "$FAKE_LOG"
case "$name" in
  security)
    case "$1" in
      list-keychains) [[ " $* " == *" -s "* ]] || echo '    "/Users/runner/Library/Keychains/login.keychain-db"' ;;
      find-identity) if [[ " $* " == *" -v "* ]]; then printf '%s' "$FAKE_IDS"; else echo "  (تشخيص)"; fi ;;
    esac ;;
  codesign)
    if [[ " $* " == *" -dv "* ]]; then
      printf 'Executable=x\nTeamIdentifier=%s\nCodeDirectory v=20500 size=1 flags=%s hashes=1\n' "$FAKE_TEAM" "$FAKE_FLAGS" >&2
    elif [[ "$*" == *"--test-requirement"* ]]; then exit "${FAKE_NOTARIZED_RC:-0}"
    elif [[ " $* " == *" --verify "* ]]; then exit "${FAKE_VERIFY_RC:-0}"
    elif [[ " $* " == *" --sign - "* ]]; then exit "${FAKE_ADHOC_RC:-0}"
    fi ;;
  xcrun)
    case "$1 $2" in
      "notarytool submit") printf '%s' "$FAKE_NOTARY"; exit "${FAKE_SUBMIT_RC:-0}" ;;
      "notarytool log") echo "notary-log" ;;
      "stapler staple") exit "${FAKE_STAPLE_RC:-0}" ;;
      "stapler validate") exit "${FAKE_VALIDATE_RC:-0}" ;;
    esac ;;
  spctl)
    if [[ "$1" == --status ]]; then echo "$FAKE_GK"
    else printf '%s: accepted\nsource=%s\n' "${@: -1}" "$FAKE_SOURCE" >&2; exit "${FAKE_SPCTL_RC:-0}"; fi ;;
  openssl) echo deadbeefkcpass ;;
  ditto) : > "${@: -1}" ;;
  plutil) exit 1 ;;
  node)
    f="$PWD/$1"
    if [[ "$1" == build/darwin/sign-mihrab.ts ]] && grep -q "in Mihrab wants" "$f" && ! grep -q "Visual Studio Code" "$f"; then
      echo "node-ok" >> "$FAKE_LOG"
    fi
    exit "${FAKE_NODE_RC:-0}" ;;
esac
exit 0
'''
_TOOLS = ("security", "codesign", "xcrun", "spctl", "openssl", "ditto", "plutil", "node")


def _p(path):
    return path.replace("\\", "/")


def _sweep_stale():
    """شجرةُ تشغيلٍ قُتل (‏taskkill لا يُشغّل `finally`) تبقى في TEMP؛ وما مضت عليه ساعةٌ يُحذف هنا."""
    for d in glob.glob(os.path.join(tempfile.gettempdir(), _PREFIX + "*")):
        try:
            if time.time() - os.path.getmtime(d) > 3600:
                shutil.rmtree(d, ignore_errors=True)
        except OSError:
            pass


def _run(mode="developer-id", drop=(), other_app=False, sign_ts=_SIGN_TS, arch="arm64", **fake):
    """تشغيلٌ واحدٌ في شجرةٍ مؤقّتةٍ خاصّة ⇒ (rc، المخرجات، سجلُّ الاستدعاءات، ما بقي في RUNNER_TEMP، أبقيت sign-mihrab.ts)."""
    root = tempfile.mkdtemp(prefix=_PREFIX)
    try:
        b = os.path.join(root, "build")
        os.makedirs(os.path.join(b, "lib"))
        shutil.copy(_SCRIPT, os.path.join(b, "sign_mac.sh"))
        shutil.copy(os.path.join(ROOT, "build", "lib", "pybin.sh"), os.path.join(b, "lib", "pybin.sh"))
        up = os.path.join(root, ".upstream")
        darwin = os.path.join(up, "vscode", "build", "darwin")
        os.makedirs(darwin)
        with open(os.path.join(up, "vscode", "product.json"), "w", encoding="utf-8") as f:
            json.dump({"nameLong": _NAME}, f, ensure_ascii=False)
        with open(os.path.join(darwin, "sign.ts"), "w", encoding="utf-8", newline="\n") as f:
            f.write(sign_ts)
        app = os.path.join(up, "VSCode-darwin-" + arch, _NAME + ".app")
        os.makedirs(os.path.join(app, "Contents"))
        if other_app:
            app = os.path.join(root, "other", _NAME + ".app")
            os.makedirs(app)
        shims = os.path.join(root, "shims")
        os.makedirs(shims)
        for t in _TOOLS:
            with open(os.path.join(shims, t), "w", encoding="utf-8", newline="\n") as f:
                f.write(_FAKE)
            os.chmod(os.path.join(shims, t), 0o755)
        runner = os.path.join(root, "runner-temp")
        os.makedirs(runner)
        log = os.path.join(root, "calls.log")

        env = {k: v for k, v in os.environ.items() if k != "MIHRAB_MAC_SIGN" and k not in _SECRETS}
        env.update({k: v for k, v in _SECRET_ENV.items() if k not in drop})
        if mode is not None:
            env["MIHRAB_MAC_SIGN"] = mode
        env.update({
            # ماك UTF-8، وعدّاءُ ويندوز cp1252: بلا هذا يرمي python في السكربت خطأً حين يطبع اسمَ المنتج العربيّ.
            "PYTHONUTF8": "1",
            "PATH": shims + os.pathsep + os.environ.get("PATH", ""),
            "VSCODE_ARCH": arch, "RUNNER_TEMP": _p(runner), "FAKE_LOG": _p(log),
            "FAKE_IDS": _ID_LINE.format(_TEAM) + "     1 valid identities found\n",
            "FAKE_TEAM": _TEAM, "FAKE_FLAGS": "0x10000(runtime)",
            "FAKE_NOTARY": '{"id":"sub-1","status":"Accepted"}',
            "FAKE_GK": "assessments enabled", "FAKE_SOURCE": "Notarized Developer ID",
        })
        env.update({k: str(v) for k, v in fake.items()})
        r = subprocess.run([_bash(), _p(os.path.join(b, "sign_mac.sh")), _p(app)], capture_output=True, env=env, timeout=120)
        out = r.stdout.decode("utf-8", "replace") + r.stderr.decode("utf-8", "replace")
        calls = open(log, encoding="utf-8", errors="replace").read() if os.path.exists(log) else ""
        return r.returncode, out, calls, os.listdir(runner), os.path.exists(os.path.join(darwin, "sign-mihrab.ts"))
    finally:
        shutil.rmtree(root, ignore_errors=True)


def _no_secret(out, why):
    leaked = [s for s in _MUST_NOT_PRINT if s in out]
    assert not leaked, f"build/sign_mac.sh طبع قيمةَ سرٍّ ({why}): {leaked} [MAC-SIGN]"


def _plan(env_extra):
    env = {k: v for k, v in os.environ.items() if k != "MIHRAB_MAC_SIGN" and k not in _SECRETS}
    env.update(env_extra)
    r = subprocess.run([_bash(), _p(_SCRIPT), "--plan"], capture_output=True, env=env, timeout=60)
    return r.returncode, r.stdout.decode("utf-8", "replace").strip(), r.stderr.decode("utf-8", "replace")


@check("قرارُ التوقيع صريح: مؤقّتٌ افتراضًا، وDeveloper ID بلا أسرارٍ يسقط لا يرجع إلى المؤقّت [MAC-SIGN]",
       subject="build/sign_mac.sh")
def _sign_mac_plan_table():
    assert _bash(), "لا bash لتشغيل build/sign_mac.sh [MAC-SIGN]"
    full = dict(_SECRET_ENV)
    table = [({}, 0, "adhoc", "بلا MIHRAB_MAC_SIGN"),
             ({"MIHRAB_MAC_SIGN": "adhoc"}, 0, "adhoc", "MIHRAB_MAC_SIGN=adhoc"),
             (full, 0, "adhoc", "الأسرارُ حاضرةٌ بلا طلب: حضورُها لا يجعل كلَّ دفعةٍ إصدارًا"),
             (dict(full, MIHRAB_MAC_SIGN="developer-id"), 0, "developer-id", "developer-id بكلّ الأسرار")]
    missing = [{k: v for k, v in dict(full, MIHRAB_MAC_SIGN="developer-id").items() if k != s} for s in _SECRETS]
    res = _in_parallel([lambda e=e: _plan(e) for e, *_ in table] + [lambda e=e: _plan(e) for e in missing]
                       + [lambda: _plan({"MIHRAB_MAC_SIGN": "developer_id"})])
    for (env, want_rc, want_out, why), (rc, out, err) in zip(table, res):
        assert (rc, out) == (want_rc, want_out), (
            f"build/sign_mac.sh --plan ({why}): المتوقَّع rc={want_rc} «{want_out}»، والناتج rc={rc} «{out}» {err[-200:]} [MAC-SIGN]")
    for s, (rc, out, err) in zip(_SECRETS, res[len(table):]):
        assert rc != 0 and s in err and out != "adhoc", (
            f"developer-id بلا {s} لم يسقط باسمه (rc={rc} «{out}»): إصدارٌ يُنشَر بتوقيعٍ مؤقّتٍ ظنًّا أنّه موثَّق [MAC-SIGN]")
        _no_secret(out + err, f"رسالةُ {s} الناقص")
    rc, out, err = res[-1]
    assert rc != 0 and out not in ("adhoc", "developer-id"), (
        f"قيمةٌ مجهولةٌ لـMIHRAB_MAC_SIGN قُبلت (rc={rc} «{out}»): خطأٌ مطبعيّ في السير يصير توقيعًا مؤقّتًا صامتًا [MAC-SIGN]")


_FAILS = (
    ("آبل رفضت التوثيق (Invalid)", {"FAKE_NOTARY": '{"id":"sub-1","status":"Invalid"}'}),
    ("التوثيقُ لم يكتمل (In Progress)", {"FAKE_NOTARY": '{"id":"sub-1","status":"In Progress"}'}),
    ("ردُّ notarytool ليس JSON", {"FAKE_NOTARY": "network error", "FAKE_SUBMIT_RC": 1}),
    ("التوقيعُ لفريقٍ آخر", {"FAKE_TEAM": "OTHER99999"}),
    ("رقمُ فريقٍ يبدأ برقمنا", {"FAKE_TEAM": _TEAM + "7"}),
    ("بلا وقتِ تشغيلٍ مُقسًّى", {"FAKE_FLAGS": "0x0(none)"}),
    ("التوقيعُ بعد sign.ts لا يجتاز التحقّق", {"FAKE_VERIFY_RC": 1}),
    ("فشلُ الختم", {"FAKE_STAPLE_RC": 1}),
    ("الختمُ لا يجتاز التحقّق", {"FAKE_VALIDATE_RC": 1}),
    ("Gatekeeper يقبلها بلا صفة التوثيق", {"FAKE_SOURCE": "Developer ID"}),
    ("Gatekeeper يرفضها", {"FAKE_SPCTL_RC": 3}),
    ("Gatekeeper معطَّلٌ والتوقيعُ غيرُ موثَّق", {"FAKE_GK": "assessments disabled", "FAKE_NOTARIZED_RC": 1}),
    ("لا هويّة في الشهادة", {"FAKE_IDS": "     0 valid identities found\n"}),
    ("هويّتان للفريق", {"FAKE_IDS": _ID_LINE.format(_TEAM) * 2}),
    ("هويّةُ فريقٍ آخر", {"FAKE_IDS": _ID_LINE.format("OTHER99999")}),
    ("sign.ts سقط", {"FAKE_NODE_RC": 1}),
    ("المعماريّةُ universal", {"arch": "universal"}),
)


@check("طريقُ Developer ID يُشغَّل بأدوات ماك بديلة: كلُّ فشلٍ يُسقط البناء، والختمُ قبل Gatekeeper، ولا سرَّ يُطبع [MAC-SIGN]",
       subject="build/sign_mac.sh")
def _sign_mac_developer_id_runs():
    assert _bash(), "لا bash لتشغيل build/sign_mac.sh [MAC-SIGN]"
    _sweep_stale()
    calls = [lambda: _run(SHELLOPTS="xtrace"),
             lambda: _run(FAKE_FLAGS="0x10000(library-validation,runtime)"),
             lambda: _run(FAKE_GK="assessments disabled"),
             lambda: _run(other_app=True),
             lambda: _run(drop=("APPLE_API_KEY_ID",)),
             lambda: _run(sign_ts="const a = 'An application wants to use the Camera.';\n"),
             lambda: _run(sign_ts=_SIGN_TS + "const c = 'Visual Studio Code needs access';\n")]
    calls += [lambda kw=kw: _run(**kw) for _, kw in _FAILS]
    res = _in_parallel(calls)

    # ── الطريقُ السليم ──
    rc, out, log, left, kept = res[0]
    assert rc == 0, f"طريقُ Developer ID السليم سقط (rc={rc}):\n{out[-1500:]} [MAC-SIGN]"
    _no_secret(out, "الطريقُ السليم والتتبّعُ موروثٌ من البيئة")
    in_args = [ln.split(" ", 1)[0] for ln in log.splitlines()
               if any(v in ln for v in _MUST_NOT_PRINT) and not ln.startswith("security ")]
    assert not in_args, (f"قيمةُ سرٍّ في وسائط {in_args}: تراها كلُّ عمليّةٍ على الجهاز، والمقبولُ منها كلمتا "
                         "المرور في وسائط security وحدها [MAC-SIGN]")
    assert "env-secret" not in log, "الأسرارُ موروثةٌ في بيئة أمرٍ يشغّله السكربت (node وحزمُ npm من بينها) [MAC-SIGN]"
    assert "node-ok" in log, "sign.ts لم يُنادَ بنسخة sign-mihrab.ts المعدَّلة: نصوصُ الأذونات تبقى «Visual Studio Code» [MAC-SIGN]"
    assert re.search(r"^xcrun notarytool submit .* --wait", log, re.M), "الإرسالُ إلى آبل بلا --wait: لا حالةَ تُقرأ [MAC-SIGN]"
    staple, assess = log.find("xcrun stapler staple"), log.find("spctl --assess")
    assert -1 < staple < assess, "Gatekeeper يُسأل قبل الختم أو بلا ختم [MAC-SIGN]"
    assert "security delete-keychain" in log, "سلسلةُ المفاتيح المؤقّتة لا تُحذف [MAC-SIGN]"
    sets = re.findall(r"^security list-keychains -d user -s (.*)$", log, re.M)
    assert sets and "buildagent.keychain" not in sets[-1], (
        f"قائمةُ سلاسل المفاتيح لا تُعاد إلى حالها عند الخروج (آخرُ ضبط: {sets[-1:]}) [MAC-SIGN]")
    assert not left, f"بقي على العدّاء ما فيه الأسرار: {left} [MAC-SIGN]"
    assert not kept, "نسخةُ sign-mihrab.ts بقيت في الشجرة [MAC-SIGN]"
    assert "--sign -" not in log, "طريقُ Developer ID وقّع توقيعًا مؤقّتًا أيضًا [MAC-SIGN]"
    rc, out, *_ = res[1]
    assert rc == 0, f"وقتُ تشغيلٍ مُقسًّى مع علمٍ آخرَ رُفض (rc={rc}): {out[-400:]} [MAC-SIGN]"
    rc, out, log, *_ = res[2]
    assert rc == 0 and "--test-requirement" in log, (
        f"Gatekeeper المعطَّل على العدّاء لم يُستبدل بشرط notarized (rc={rc}): {out[-400:]} [MAC-SIGN]")
    rc, out, log, *_ = res[3]
    assert rc != 0 and "node-ok" not in log, "حزمةٌ في غير مسار sign.ts وُقِّعت: sign.ts يوقّع حزمةً أخرى [MAC-SIGN]"
    # طلبُ developer-id بلا سرٍّ لا يرجع إلى المؤقّت في الطريق الحقيقيّ (لا في --plan وحده)
    rc, out, log, *_ = res[4]
    assert rc != 0 and "توقيعٌ مؤقّت" not in out and "codesign" not in log, (
        f"developer-id بلا APPLE_API_KEY_ID رجع إلى التوقيع المؤقّت أو وقّع (rc={rc}) [MAC-SIGN]")
    for why, (rc, out, log, *_ ) in (("بلا «in Visual Studio Code wants»", res[5]),
                                     ("مع «Visual Studio Code» في صيغةٍ جديدة", res[6])):
        assert rc != 0 and "node-ok" not in log, f"sign.ts {why} لم يُسقط البناء: نصُّ إذنٍ باسم VS Code يُشحن [MAC-SIGN]"

    # ── كلُّ فشلٍ يُسقط البناء ──
    for (why, _), (rc, out, log, left, _kept) in zip(_FAILS, res[7:]):
        assert rc != 0, f"build/sign_mac.sh خرج بـ0 و{why}: حزمةٌ غيرُ موثَّقةٍ تُشحن بصفة الموثَّقة [MAC-SIGN]"
        _no_secret(out, why)
        if "Invalid" in why:
            assert "notarytool log" in log, "رفضُ التوثيق لا يطبع سجلَّ آبل: لا يُعرف أيُّ ثنائيٍّ رُفض [MAC-SIGN]"
            assert "stapler staple" not in log, "خُتمت حزمةٌ رُفض توثيقُها [MAC-SIGN]"
        assert not left, f"بعد «{why}» بقي على العدّاء ما فيه الأسرار [MAC-SIGN]"


@check("الطريقُ المؤقّت يوقّع بلا تقسية ولا يمسّ الأسرار، وفشلُه يُسقط البناء [MAC-SIGN]",
       subject="build/sign_mac.sh")
def _sign_mac_adhoc_runs():
    assert _bash(), "لا bash لتشغيل build/sign_mac.sh [MAC-SIGN]"
    res = _in_parallel([lambda: _run(mode=None), lambda: _run(mode="adhoc"),
                        lambda: _run(mode=None, FAKE_ADHOC_RC=1), lambda: _run(mode=None, FAKE_VERIFY_RC=1)])
    for mode, (rc, out, log, *_ ) in zip((None, "adhoc"), res):
        assert rc == 0, f"التوقيعُ المؤقّت سقط (MIHRAB_MAC_SIGN={mode}, rc={rc}): {out[-600:]} [MAC-SIGN]"
        signs = [ln for ln in log.splitlines() if ln.startswith("codesign --force --deep ") and " --sign - " in ln + " "]
        assert len(signs) == 1, f"التوقيعُ المؤقّت لم يُنادِ codesign --force --deep --sign - مرّةً واحدة: {signs} [MAC-SIGN]"
        assert "runtime" not in signs[0], (
            "‏--options runtime في التوقيع المؤقّت بلا استحقاقات: إعادةُ التوقيع تمسح allow-jit، فيموت مصيِّرُ الصفحات [MAC-SIGN]")
        assert not re.search(r"^(security|xcrun|spctl) ", log, re.M), (
            "الطريقُ المؤقّت تابع إلى طريق Developer ID (سلسلةُ مفاتيح أو توثيق) [MAC-SIGN]")
    assert res[2][0] != 0, "فشلُ التوقيع المؤقّت لم يُسقط البناء: حزمةٌ لا تُقلِع على Apple Silicon تُشحن [MAC-SIGN]"
    assert res[3][0] != 0, "التوقيعُ المؤقّت لا يجتاز التحقّق ولم يُسقط البناء [MAC-SIGN]"


@check("لا تتبّعَ للأوامر في build/sign_mac.sh بأيّ صيغة [MAC-SIGN]",
       subject="build/sign_mac.sh")
def _sign_mac_no_xtrace():
    text = _read(_SCRIPT).splitlines()
    live = "\n".join(re.sub(r"(^|\s)#.*$", "", ln) for ln in text[1:])
    bad = re.search(r"\bset\s+(-[a-z]*x[a-z]*|-o\s+xtrace)\b|BASH_XTRACEFD", live) or re.search(r"\s-[a-z]*x", text[0])
    assert not bad, f"تتبّعُ الأوامر في build/sign_mac.sh يطبع الأسرارَ في السجلّ: «{bad.group(0).strip()}» [MAC-SIGN]"


@check("package_assets.sh يوقّع حزمةَ ماك بـsign_mac.sh قبل أرشفتها، وفشلُه يُسقط التغليف [MAC-SIGN]",
       subject="build/sign_mac.sh", reads=["build/package_assets.sh"])
def _package_assets_calls_sign_mac():
    lines = _read(os.path.join(ROOT, "build", "package_assets.sh")).splitlines()
    try:
        start = lines.index('if [[ "$OS_NAME" == "osx" ]]; then')
    except ValueError:
        raise AssertionError('package_assets.sh بلا قسم macOS بصيغته (if [[ "$OS_NAME" == "osx" ]]) [MAC-SIGN]')
    sect = []
    for ln in lines[start + 1:]:
        if ln == "fi":
            break
        sect.append(re.sub(r"(^|\s)#.*$", "", ln).rstrip())
    want = '    bash "$HERE/build/sign_mac.sh" "$_APP"'
    calls = [i for i, ln in enumerate(sect) if "sign_mac.sh" in ln]
    assert calls, "package_assets.sh لا ينادي build/sign_mac.sh: حزمةُ ماك تُشحن بلا توقيع [MAC-SIGN]"
    assert len(calls) == 1 and sect[calls[0]] == want, (
        f"سطرُ نداء sign_mac.sh في package_assets.sh ليس «{want.strip()}» وحده: «{sect[calls[0]].strip()}» — "
        "‏`|| true` أو ما شابهه يُشحن حزمةً رُفض توثيقُها [MAC-SIGN]")
    assert not [ln for ln in sect if re.search(r"\bset\s+\+[a-z]*e|\bset\s+\+o\s+errexit", ln)], (
        "‏set +e في قسم macOS من package_assets.sh: فشلُ sign_mac.sh لا يوقف الأرشفة [MAC-SIGN]")
    zips = [i for i, ln in enumerate(sect) if re.search(r"\b(zip|ditto)\b", ln)]
    assert zips and min(zips) > calls[0], "package_assets.sh يؤرشف حزمةَ ماك قبل توقيعها [MAC-SIGN]"
