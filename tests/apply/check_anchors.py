#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L1 — فحص تطبيق مراسي الرُقَع على المنبع المثبَّت (1–2 د، بلا بناء).

**أعلى مردود**: يحوّل «فشل بناء صامت بعد 20 د» إلى «أحمر فوريّ». لكلّ مرقِّع RTL/لغة:
يجهّز نسخة **نظيفة** من ملفّات المنبع التي يمسّها في مجلّد مؤقّت، يشغّل المرقِّع الفعليّ
(كود الإنتاج) عليها، ويتحقّق أنّه: (أ) طبَّق فعلًا (المحتوى تغيّر والوسم حُقن)، (ب) نجح
(خرج 0 — مراسيه طابقت بعددها المتوقَّع)، (ج) idempotent (إعادة التشغيل لا تغيّر شيئًا).

**ويقرأ الخطّةَ نفسَها** (‏`APPLY_STEPS` في `patches/manifest.py`): المرقِّعاتُ ورُقَعُ المنبع منها بمساراتها
وترتيبها، فلا يعرف L1 أين تسكن المرقِّعات. ثمّ **السلسلةُ كاملة**: المنفِّذُ (‏`patches/apply.py --mode check`)
يطبّق الخطّةَ كلَّها بترتيبها على شجرةِ git مؤقّتةٍ من المنبع النظيف — كما يفعل البناء. فما يراه البناءُ وحدَه
(رقعةٌ لا تنطبق بعد مرقِّعٍ سبقها على ملفِّها، مرقِّعٌ لا يجد مرساتَه بعد رقعة) يراه L1.

**على أيّ شجرةٍ يُقاس** [L1-01]: البناءُ لا يرى VS Code النقيَّ قطّ — `prepare_vscode.sh` يطبّق رُقَعَ VSCodium ثمّ تأتي
خطّتُنا فوقها. فكلُّ فحصٍ هنا يُقاس على **شجرة VSCodium** (‏`vscodium_tree.py`)، لكلّ نظامٍ يُبنى عليه (‏windows ·
linux · osx: رُقَعُ `patches/<نظام>/` تمسّ ملفّاتٍ نرقّعها)، ومرّةً واحدةً حيث يتطابق المحتوى. والسلسلةُ لكلّ نظام.
وVS Code **النقيّ** يُقاس لغرضٍ واحد: رقعةُ منبعٍ مقترَحةٌ على microsoft/vscode (‏`DIFF_PROPOSED_TO` في
patches/manifest.py) يجب أن تنطبق عليه، وإلّا فليست صالحةً للاقتراح هناك. وكان هذا الفحصُ يقيس على النقيّ وحدَه:
فرقعةٌ من VSCodium تغيّر سطرًا نرقّعه كانت تُخضِر L1 وتكسر البناءَ بعد ساعة، ورقعةٌ على شيفرةٍ كتبها VSCodium
(المحدِّثُ كلُّه) لم يكن لها ما تُقاس عليه.
مصدر النقيّ (بالأولويّة):
  1) .upstream/vscode (مستودع git، HEAD = نظيف المنبع المثبَّت) — الأوثق والأحدث؛ ورُقَعُ VSCodium من .upstream عند HEAD.
  2) tests/apply/snapshot/ — لقطة مُلتزَمة (لـCI بلا منبع محضَّر)، ومعها snapshot/vscodium/ (فرقُ VSCodium لكلّ نظام).
     حدّثها بـrefresh_snapshot.py.
إن غاب الاثنان، أو غاب عنهما ملفٌّ يمسّه مرقِّع: فشل (خرج 1). اللقطةُ مودَعة، فغيابُها عطب.
الاستعمال: python tests/apply/check_anchors.py [--snapshot] [--keep] [--upstream <مجلّد>]
  ‏--keep: تُبقى شجرةُ «الخطّةُ كاملةً» ويُطبع مسارُها · ‏--upstream: مجلّدُ `.upstream` خارج الجذر (شجرةُ عملٍ جانبيّة)
  خرج 0 = نجاح، 1 = انجرافُ مرساةٍ أو هدفٌ بلا مصدرٍ نظيف
"""
import base64
import concurrent.futures
import hashlib
import importlib.util
import json
import os
import pathlib
import re
import shutil
import stat
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
# ‏`--upstream <مجلّد>`: منبعٌ محضَّرٌ في غير جذر المستودع — شجرةُ عملٍ جانبيّة لا `.upstream` فيها (ولا يُربَط إليها
# رمزيًّا: الرابطُ يجعل `git clean` في الشجرة يمحو المنبع). بلاه: `.upstream` في الجذر.
_UP_ARG = next((sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == "--upstream"), None)
UPSTREAM_VSCODIUM = os.path.abspath(_UP_ARG) if _UP_ARG else os.path.join(ROOT, ".upstream")
UPSTREAM_VSCODE = os.path.join(UPSTREAM_VSCODIUM, "vscode")
SNAPSHOT = os.path.join(HERE, "snapshot")
sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # لا `__pycache__` في build/lib
import manifests  # noqa: E402
sys.dont_write_bytecode = _dwb
M = manifests.patches(ROOT)
APPLY = os.path.join(ROOT, "patches", "apply.py")
_vt_spec = importlib.util.spec_from_file_location("_mihrab_vscodium_tree", os.path.join(HERE, "vscodium_tree.py"))
VT = importlib.util.module_from_spec(_vt_spec)
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # لا `__pycache__` في tests/apply
_vt_spec.loader.exec_module(VT)
sys.dont_write_bytecode = _dwb
_spec = importlib.util.spec_from_file_location("_mihrab_apply", APPLY)
_A = importlib.util.module_from_spec(_spec)
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # لا `__pycache__` في patches/
_spec.loader.exec_module(_A)
sys.dont_write_bytecode = _dwb

# ‏**من الخطّة لا من build/**: مسارُ كلِّ مرقِّعٍ كما في `APPLY_STEPS`، فنقلُه لا يمسّ L1. ويُستثنى ما في
# ‏`L3_BUILD_PATCHERS` (‏xterm_bidi): هدفُه `node_modules` لا مصدرُ المنبع، فلا مصدرَ نظيفًا له هنا.
PLAN_PATCHERS = [(path, arg) for kind, path, arg in M.APPLY_STEPS
                 if kind == "patcher" and path.rsplit("/", 1)[-1] not in M.L3_BUILD_PATCHERS]
PLAN_DIFFS = [path for kind, path, _arg in M.APPLY_STEPS if kind == "diff"]
_PLAN_PATH = {path.rsplit("/", 1)[-1]: path for kind, path, _arg in M.APPLY_STEPS if kind == "patcher"}


def _git_show(relpath):
    """محتوى ملفّ نظيف من .upstream/vscode عند HEAD، أو None إن تعذّر."""
    try:
        out = subprocess.run(
            ["git", "-C", UPSTREAM_VSCODE, "show", f"HEAD:{relpath}"],
            capture_output=True, check=True)
        return out.stdout.decode("utf-8", errors="replace")
    except (subprocess.CalledProcessError, FileNotFoundError):
        return None


def _force_snapshot():
    # `--snapshot` مرادفٌ للمتغيّر البيئيّ، ووجودُه ليس ترفًا: **حارسُ الحرّاس** يشغّل
    # الحُرّاسَ عبر صَدَفةِ النظام، وصيغةُ `VAR=x cmd` لا تعمل على cmd.exe في ويندوز —
    # فمُصابٌ يحتاج وضعَ اللقطة كان سيتعذّر زرعُه، أي حارسٌ بلا مُصابٍ بحُجّةٍ بيئيّة.
    return (os.environ.get("MIHRAB_L1_SOURCE", "").strip().lower() == "snapshot"
            or "--snapshot" in sys.argv[1:])


def _vscode_source(relpath):
    """أعِد محتوى الملفّ من VS Code **النقيّ** من المصدر المتاح (upstream ثمّ snapshot)، أو None.

    MIHRAB_L1_SOURCE=snapshot يُجبِر اللقطة المُلتزَمة (لـCI أو تجاهُل منبع محلّيّ قديم)."""
    if not _force_snapshot() and os.path.isdir(os.path.join(UPSTREAM_VSCODE, ".git")):
        c = _git_show(relpath)
        if c is not None:
            return c, "upstream"
    snap = os.path.join(SNAPSHOT, relpath)
    if os.path.isfile(snap):
        with open(snap, "r", encoding="utf-8", newline="") as f:
            return f.read(), "snapshot"
    return None, None


def _abs(path):
    return os.path.join(ROOT, *path.split("/"))


# ── [L1-01] الطبقتان: VS Code النقيّ، وشجرةُ VSCodium التي يرقّعها البناءُ فعلًا ─────────────────
# ‏`_LAYER[0]` نظامُ شجرة VSCodium التي تُقاس عليها الفحوصُ الآن (‏windows · linux · osx)، أو None لـVS Code النقيّ.
# والافتراضُ شجرةُ VSCodium: البناءُ لا يرى النقيَّ قطّ، فالفحصُ الذي يحمي المستخدمَ هو ما يُقاس عليها. والنقيُّ
# يُقاس لغرضٍ واحد: رقعةٌ مقترَحةٌ على microsoft/vscode (‏`DIFF_PROPOSED_TO`) يجب أن تبقى صالحةً للاقتراح.
_LAYER = [VT.OSES[0]]
_TREES = {}


def _have_upstream():
    return os.path.isdir(os.path.join(UPSTREAM_VSCODE, ".git")) and not _force_snapshot()


def _vscodium_trees():
    """{نظام: {ملفّ: محتوى أو None}} لكلّ ملفّات الخطّة — تُبنى مرّةً. يرفع VT.VscodiumTreeError."""
    if not _TREES:
        files = all_source_files()
        pristine = lambda rel: _vscode_source(rel)[0]  # noqa: E731
        for os_name in VT.OSES:
            if _have_upstream():
                _TREES[os_name] = VT.build_from_upstream(UPSTREAM_VSCODIUM, ROOT, files, pristine, os_name)
            else:
                _TREES[os_name] = VT.build_from_snapshot(SNAPSHOT, files, pristine, os_name)
    return _TREES


def _pristine_source(relpath):
    """محتوى الملفّ في الطبقة المقيسة الآن (‏`_LAYER`) قبل خطّة محراب، أو (None, None)."""
    return _layer_source(relpath, _LAYER[0])


def _layer_source(relpath, os_name):
    """محتوى الملفّ في شجرة VSCodium لنظام `os_name` (أو VS Code النقيّ إن كان None)، أو (None, None)."""
    content, origin = _vscode_source(relpath)
    if os_name is None or content is None:
        return content, origin
    tree = _vscodium_trees()[os_name]
    if relpath not in tree:
        return None, None
    return tree[relpath], f"{origin}+vscodium/{os_name}"


def all_source_files():
    """كلُّ ملفٍّ نقيٍّ يقرؤه L1: أهدافُ الخطّة ومتطلَّباتُها، ومستضيفُ الـwebview، وملفّاتُ العقود."""
    files = list(chain_files())
    extra = [getattr(M, "WEBVIEW_HOST_HTML", None)] + [rel for rel, _n, _w in getattr(M, "UPSTREAM_CONTRACTS", [])]
    for rel in extra:
        if rel and rel not in files:
            files.append(rel)
    return files


def _os_groups(rels):
    """أنظمةُ VSCodium مجموعةً بتطابق محتوى `rels`: [(أنظمة, …)]. ملفٌّ واحدٌ في الأنظمة الثلاثة ⇒ قياسٌ واحد."""
    trees = _vscodium_trees()
    groups = {}
    for os_name in VT.OSES:
        key = tuple(trees[os_name].get(rel) for rel in rels)
        groups.setdefault(key, []).append(os_name)
    return list(groups.values())


def _targets_for(path, arg):
    """ملفّاتُ المنبع التي يمسّها مرقِّعُ الخطوة: وسيطُها، أو قائمةُ FILES فيه إن كان «.»."""
    if arg == ".":
        return M.root_target_files(os.path.dirname(_abs(path)), os.path.basename(path))
    return [arg]


def _patcher_files(path, arg):
    """أهدافُ المرقِّع وأهدافُ متطلَّباته: ما يقرؤه فحصُه من الطبقة."""
    rels = list(_targets_for(path, arg))
    for pre in getattr(M, "PATCHER_PREREQUISITES", {}).get(os.path.basename(path), []):
        pre_path = _PLAN_PATH.get(pre)
        if pre_path:
            rels += [r for r in M.root_target_files(os.path.dirname(_abs(pre_path)), pre) if r not in rels]
    return rels


def _run(path, arg):
    r = subprocess.run([sys.executable, "-B", _abs(path), arg],
                       capture_output=True)
    return r.returncode, (r.stdout + r.stderr).decode("utf-8", errors="replace")


# ── [CRLF-01] نهاياتُ السطر بُعدٌ في القياس لا تفصيلٌ في التنسيق ──────────────
# ‏`git show` لا يمرّ بمرشّح `smudge`، فالمصدرُ النظيفُ هنا **دائمًا LF** مهما كانت
# شجرةُ العمل. وشجرةُ ويندوز تُستنسَخ بـ`core.autocrlf` مفعَّلًا فسطرُها `\r\n`.
# أي أنّ L1 كان يقيس نهاياتٍ لا تُشحَن على نصف منصّاتنا.
#
# وثمنُ الثغرة قِيس: `patch_welcome_web_entries.py` يحمل مِرساةً فيها `\n` حرفيًّا،
# فمرَّ في L1 أخضرَ ونجح على لينكس **وسقط على ويندوز بعد `npm ci` وترقيعِ المنبع
# كلِّه** — أربعون دقيقةً حتّى الرسالة، ورسالةٌ لا تذكر نهاياتِ السطر.
#
# فكلُّ مرقِّعٍ يُجرَّب مرّتين. والكلفةُ ثوانٍ، والمكسبُ أنّ فئةَ العطب هذه تموت
# عند الحاسوب لا عند البناء.
_EOLS = (("LF", "\n"), ("CRLF", "\r\n"))


def _as_eol(text, eol):
    return text.replace("\r\n", "\n").replace("\n", eol)


def check_patcher(path, arg):
    """يعيد (ok:bool, رسالة) — بعد تجربةِ مرقِّع الخطوة على LF وعلى CRLF."""
    msgs = []
    for label, eol in _EOLS:
        ok, msg = _check_patcher_eol(path, arg, eol)
        if ok is None:
            return None, msg           # لا مصدرَ نظيف: سطرٌ واحدٌ يكفي
        if not ok:
            return False, f"[{label}] {msg}"
        msgs.append(msg)
    # الرسالتان متطابقتان عمليًّا؛ تُعرَض إحداهما مع بيانِ أنّ البُعدين قيسا.
    return True, msgs[0] + " · LF+CRLF"


def _check_patcher_eol(path, arg, eol):
    """يعيد (ok:bool, رسالة)."""
    name = os.path.basename(path)
    targets = _targets_for(path, arg)
    tmp = tempfile.mkdtemp(prefix="mihrab_l1_")
    try:
        # جهّز الملفّات النظيفة في البنية النسبيّة
        srcs = {}
        for rel in targets:
            content, origin = _pristine_source(rel)
            if content is None:
                return None, f"لا مصدر نظيف لـ{rel}"
            content = _as_eol(content, eol)
            dst = os.path.join(tmp, rel.replace("/", os.sep))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "w", encoding="utf-8", newline="") as f:
                f.write(content)
            srcs[rel] = (dst, content, origin)

        run_arg = tmp if arg == "." else srcs[targets[0]][0]

        # المتطلَّباتُ أوّلًا على الشجرة نفسِها (‏M.PATCHER_PREREQUISITES)، وناتجُها هو «قبل» هذا المرقِّع.
        for pre in getattr(M, "PATCHER_PREREQUISITES", {}).get(name, []):
            pre_path = _PLAN_PATH.get(pre)
            if pre_path is None:
                return False, f"المتطلَّبُ {pre} ليس في APPLY_STEPS — فلا يسبقه في البناء"
            for rel in M.root_target_files(os.path.dirname(_abs(pre_path)), pre):
                dst = os.path.join(tmp, rel.replace("/", os.sep))
                if not os.path.exists(dst):
                    content, _origin = _pristine_source(rel)
                    if content is None:
                        return None, f"لا مصدر نظيف لـ{rel} (يتطلّبه {pre})"
                    os.makedirs(os.path.dirname(dst), exist_ok=True)
                    with open(dst, "w", encoding="utf-8", newline="") as f:
                        f.write(_as_eol(content, eol))
            rc0, out0 = _run(pre_path, tmp)
            if rc0 != 0:
                return False, f"المتطلَّبُ {pre} خرج {rc0}:\n       {out0.strip()[:300]}"
            for rel, (dst, _c, origin) in list(srcs.items()):
                with open(dst, "r", encoding="utf-8", newline="") as f:
                    srcs[rel] = (dst, f.read(), origin)

        rc1, out1 = _run(path, run_arg)
        if rc1 != 0:
            return False, f"خرج غير صفريّ ({rc1}) — انجراف مرساة؟\n       {out1.strip()[:400]}"
        # تحصين: بعض المرقِّعات متعدّدة المراسي قد تتخطّى مرساةً منجرفة بتحذير وتخرج 0
        # (تطبيق جزئيّ). أيّ تحذير ⇒ فشل (نمنع النجاح الكاذب للتطبيق الجزئيّ).
        if any(t in _HARAKAT.sub("", out1) for t in ("⚠️", "لم تعثر", "لم يعثر", "غير متوقع")):   # بلا تشكيل
            return False, f"تحذير مرساة رغم خرج 0 (تطبيق جزئيّ؟)\n       {out1.strip()[:400]}"

        # (أ) طبَّق فعلًا: محتوى ملفّ واحد على الأقلّ تغيّر
        changed = []
        after = {}
        for rel, (dst, before, _o) in srcs.items():
            with open(dst, "r", encoding="utf-8", newline="") as f:
                a = f.read()
            after[rel] = a
            if a != before:
                changed.append(rel)
        if not changed:
            return False, "لم يتغيّر أيّ ملفّ (المرقِّع لم يطبِّق — مرساة مفقودة صامتًا؟)"
        # ‏**وكلُّ** ملفٍّ مُعلَنٍ تغيّر، لا واحدٌ منها: مُرقِّعٌ يتخطّى ملفًّا صامتًا ويرقّع الباقيَ
        # يُنتج نصفَ رُقعة — وفي فجوة البطاقات نصفُ الرقعة يفيض بالمحتوى عن بطاقته — وكان
        # هذا الحارسُ يقبله («طبَّق 1 ملفّ»). (مراجعةُ الاختبارات، طفرتان M09/M10.)
        skipped = [rel for rel in srcs if rel not in changed]
        if skipped:
            return False, "لم يتغيّر " + " · ".join(skipped) + " وهو مُعلَنٌ في أهداف المُرقِّع (تخطٍّ صامت؟)"

        # (ج) idempotent: إعادة التشغيل تنجح ولا تغيّر شيئًا
        rc2, out2 = _run(path, run_arg)
        if rc2 != 0:
            return False, f"إعادة التشغيل فشلت ({rc2}) — ليس idempotent\n       {out2.strip()[:300]}"
        for rel, (dst, _b, _o) in srcs.items():
            with open(dst, "r", encoding="utf-8", newline="") as f:
                a2 = f.read()
            if a2 != after[rel]:
                return False, f"إعادة التشغيل غيّرت {rel} (تطبيق مزدوج — ليس idempotent)"

        # ولا يُترَك ملفٌّ **مختلطَ النهايات**: مُرقِّعٌ يحقن سطورَ LF في ملفٍّ
        # بـCRLF يُنتج ملفًّا يُصرَّف ويُشحَن ويُفسِد كلَّ فرقٍ بعده — عطبٌ لا يُرى
        # في المحرّر ويُرى في كلّ مراجعة.
        for rel in changed:
            a = after[rel]
            lone = a.count("\n") - a.count("\r\n")
            crlf = a.count("\r\n")
            if lone and crlf:
                return False, (f"{rel} صار مختلطَ النهايات بعد الترقيع "
                               f"({crlf} CRLF · {lone} LF) — المُدرَجُ لا يتبع الملفّ")
            # وتحويلُ الملفّ كلِّه ليس أخفّ: مرقِّعٌ يقرأ بلا `newline=""` يكتب ملفَّ CRLF بنهايات
            # LF كلِّها، فلا يختلط شيءٌ ويتغيّر كلُّ سطرٍ في الفرق (قِيس على patch_policy_links).
            if (eol == "\r\n" and lone) or (eol == "\n" and crlf):
                return False, (f"{rel} تحوّلت نهاياتُه كلُّها بعد الترقيع ({crlf} CRLF · {lone} LF "
                               f"والمُدخَلُ {'CRLF' if eol == chr(13) + chr(10) else 'LF'}) — "
                               "المرقِّعُ لا يكتب الملفَّ كما وجده")

        origin = next(iter(srcs.values()))[2]
        return True, f"طبَّق {len(changed)} ملفّ، idempotent [{origin}]"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def check_core_diff(diff_rel):
    """رُقعةُ منبعٍ (diff): تُطبَّق نظيفةً على المنبع المثبَّت؟ يعيد (ok, رسالة).

    لا مراسيَ هنا تُفحَص فرديًّا — الفحصُ أقوى: نجهّز الملفّات النظيفة التي يمسّها الـdiff
    في مجلّد مؤقّت ونشغّل `git apply --check` عليه. أيّ انجرافٍ في المنبع يظهر فورًا،
    وبنفس الأداة التي يستعملها البناء (patch_bundle_extensions ⇐ `git apply --3way`).
    """
    targets = M.core_diff_files(ROOT, diff_rel, existing_only=True)
    if not targets:
        return False, "رُقعةٌ بلا ملفّات (شكلٌ غير متوقَّع)"
    tmp = tempfile.mkdtemp(prefix="mihrab_l1_diff_")
    try:
        origin = None
        for rel in targets:
            content, org = _pristine_source(rel)
            if content is None:
                return None, f"لا مصدر نظيف لـ{rel}"
            origin = origin or org
            dst = os.path.join(tmp, rel.replace("/", os.sep))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "w", encoding="utf-8", newline="") as f:
                f.write(content)
        patch = os.path.join(ROOT, diff_rel.replace("/", os.sep))
        r = subprocess.run(["git", "apply", "--check", "--verbose", patch],
                           cwd=tmp, capture_output=True)
        if r.returncode != 0:
            err = (r.stdout + r.stderr).decode("utf-8", errors="replace").strip()[:500]
            return False, f"لا تُطبَّق على المنبع المثبَّت (انجراف):{chr(10)}       {err}"
        return True, f"تُطبَّق نظيفةً على {len(targets)} ملفًّا [{origin}]"
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


_CSP_SHA_RE = re.compile(r"'sha256-([A-Za-z0-9+/=]+)'")
_INLINE_SCRIPT_RE = re.compile(r"<script(?![^>]*\ssrc=)[^>]*>(.*?)</script>", re.S)


def check_webview_csp():
    """بصمةُ CSP لمستضيف الـwebview تطابق برنامجَه المضمَّن؟ يعيد (ok, رسالة).

    **ليس فحصَ مرساة — بل كمينٌ يُنزَع قبل أن يقع.** `pre/index.html` يستضيف كلَّ لوحة
    webview في المحرّر، وترويسةُ CSP فيه تسمح ببرنامجٍ مضمَّنٍ واحدٍ ببصمة `sha256-`.
    البصمةُ مصونةٌ **يدويًّا**: لا خطوةَ بناءٍ تعيد حسابها. فأيُّ رقعةِ محرابٍ مستقبليّةٍ
    تلمس جسمَ ذلك البرنامج — ولو بمِحرفٍ — تُبطِل البصمةَ، فيحجب المتصفّحُ البرنامجَ
    وتنطفئ اللوحاتُ كلُّها **صامتةً**: لا خطأً في الطرفيّة ولا لوحًا فارغًا مُعلَّلًا،
    فيُقرأ العطبُ «الامتدادُ لا يعمل» لا «الرقعةُ كسرت CSP».

    والحسابُ على الجسم **بعد تسوية الأسطر إلى LF**: قِيس الطرفان، فبصمةُ CRLF لا تطابق
    الترويسةَ وبصمةُ LF تطابقها حرفًا. وهذا وحدَه فخٌّ ثانٍ على ويندوز، حيث تُسلَّم شجرةُ
    العمل بـCRLF بينما المُسلَّم إلى المتصفّح LF.
    """
    rel = getattr(M, "WEBVIEW_HOST_HTML", None)
    if not rel:
        return None, "لا WEBVIEW_HOST_HTML في البيان"
    content, origin = _pristine_source(rel)
    if content is None:
        return None, f"لا مصدر نظيف لـ{rel}"
    # لو مسَّت رقعةُ نواةٍ هذا الملفَّ، فالمقيسُ هو **ما يُشحَن** لا ما في المنبع.
    touching = [d for d in PLAN_DIFFS
                if rel in M.core_diff_files(ROOT, d, existing_only=True)]
    if touching:
        tmp = tempfile.mkdtemp(prefix="mihrab_csp_")
        try:
            dst = os.path.join(tmp, rel.replace("/", os.sep))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "w", encoding="utf-8", newline="") as f:
                f.write(content)
            for d in touching:
                r = subprocess.run(["git", "apply", os.path.join(ROOT, d.replace("/", os.sep))],
                                   cwd=tmp, capture_output=True)
                if r.returncode != 0:
                    return False, f"تعذّر تطبيق {os.path.basename(d)} لقياس البصمة"
            with open(dst, "r", encoding="utf-8", newline="") as f:
                content = f.read()
            origin = f"{origin}+{len(touching)} رقعة"
        finally:
            shutil.rmtree(tmp, ignore_errors=True)

    declared = _CSP_SHA_RE.findall(content)
    scripts = _INLINE_SCRIPT_RE.findall(content)
    if not declared:
        return False, "لا بصمةَ sha256 في ترويسة CSP — أزيلت أو تغيّر شكلُها"
    if not scripts:
        return False, "لا برنامجَ مضمَّنًا في المستضيف — تغيّر شكلُ الملفّ"
    actual = {base64.b64encode(
        hashlib.sha256(s.replace("\r\n", "\n").encode("utf-8")).digest()).decode()
        for s in scripts}
    missing = [d for d in declared if d not in actual]
    if missing:
        return False, ("بصمةُ CSP لا تطابق البرنامجَ المضمَّن — كلُّ لوحات الـwebview "
                       f"ستنطفئ صامتةً.{chr(10)}       المُعلَنة: {missing[0][:16]}… · "
                       f"المحسوبة: {sorted(actual)[0][:16]}…{chr(10)}"
                       "       أعِد حسابَ السطر 8 من index.html: sha256 على جسم البرنامج بعد تسوية LF.")
    return True, f"بصمةُ CSP تطابق البرنامجَ المضمَّن ({len(scripts)} برنامج) [{origin}]"


# ‏git معزولٌ عن إعداد من يشغّل L1 — له **وللمنفِّذ** الذي يرث البيئةَ نفسَها: لا autocrlf (يكتب ‏`git apply`
# ملفّاتِه CRLF على ويندوز فتختلف السلسلةُ بين الأجهزة)، ولا توقيعَ للإيداع (ينتظر عبارةَ المرور بلا طرفيّة)،
# ولا خطّافات، ولا GIT_DIR موروثٌ يوجّه الأوامرَ إلى مستودعٍ آخر.
_GIT_ENV = dict({k: v for k, v in os.environ.items() if not k.startswith("GIT_")},
                GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")


def _git(cwd, *args):
    return subprocess.run(["git", "-c", "user.name=L1", "-c", "user.email=l1@localhost",
                           "-c", "commit.gpgsign=false", *args],
                          cwd=cwd, env=_GIT_ENV, capture_output=True)


def _rmtree(path):
    """‏git يكتب كائناتِه للقراءة فقط، و`rmtree` على ويندوز يتركها صامتًا — فيبقى مجلّدٌ في المؤقّت من كلّ تشغيل."""
    def _retry(func, p, _exc):
        try:
            os.chmod(p, stat.S_IWRITE)
            func(p)
        except OSError:
            pass
    kw = {"onexc": _retry} if sys.version_info >= (3, 12) else {"onerror": _retry}
    shutil.rmtree(path, **kw)


# ما لا يحقّ لخطوةٍ أن تقوله على منبعٍ نظيف: تحذيرٌ (تطبيقٌ جزئيّ) أو «مطبَّقٌ سلفًا» (وسمُها أدرجته خطوةٌ قبلها،
# فتخطّت بخروجٍ صفر). يُقارَن بلا تشكيل («لم يُعثر» و«لم تُعثَر» سواء). ويُستثنى من سطور المنفِّذ نفسِه سطرا بدءِ
# الخطوة وتخطّيها المُعلَن وحدَهما — يُقاسان بالأرقام — لا كلُّ ما بدأ بـ«محراب:».
_HARAKAT = re.compile("[\u064b-\u0652]")
_CHAIN_SILENT = ("⚠️", "لم تعثر", "لم يعثر", "غير متوقع", "مسبقا", "سلفا", "⏭️")
_EXECUTOR_LINE = re.compile(r"^\s*محراب: (⏭️ )?\d+/\d+ ")


# سطرُ بدءِ الخطوة كما يكتبه المنفِّذ (‏`_label` في patches/apply.py): «محراب: 07/38 مرقِّع: <المسار> · …». بلا
# مرساةِ سطر: مرقِّعٌ يطبع بلا سطرٍ جديدٍ يُلصق السطرَ التاليَ بآخر سطوره. وسطرُ التخطّي «محراب: ⏭️ …» لا يطابقه.
_STEP_RE = re.compile(r"محراب: (\d+)/(\d+) [^:\n]+: (\S+)")


def chain_files():
    """ملفّاتُ المنبع التي تمسّها الخطّةُ كلُّها: أهدافُ المرقِّعات (ومتطلَّباتِها) وملفّاتُ الرُّقَع القائمة."""
    files = []
    for path, arg in PLAN_PATCHERS:
        for rel in _targets_for(path, arg):
            if rel not in files:
                files.append(rel)
    for d in PLAN_DIFFS:
        for rel in M.core_diff_files(ROOT, d, existing_only=True):
            if rel not in files:
                files.append(rel)
    return files


def check_chain(os_name):
    """الخطّةُ كاملةً بترتيبها على شجرةِ git مؤقّتة من المنبع النظيف، بالمنفِّذ نفسِه. يعيد (ok, رسالة).

    الفحصُ المعزولُ أعلاه يقيس كلَّ خطوةٍ على منبعٍ نظيف، والبناءُ يطبّقها متتابعةً: الخطوةُ ترى ما فعلته
    سابقاتُها. فرقعةُ منبعٍ تنطبق نظيفةً قد لا تنطبق بعد مرقِّعٍ يسبقها على ملفِّها، ومرساةٌ تطابق المنبعَ قد
    تُمحى برقعة. هذه لا تظهر إلّا في البناء — بعد أربعين دقيقة — ما لم تُشغَّل السلسلةُ هنا.
    """
    files = chain_files()
    tmp = tempfile.mkdtemp(prefix="mihrab_l1_chain_")
    try:
        origin = None
        for rel in files:
            content, org = _layer_source(rel, os_name)
            if content is None:
                return None, f"لا مصدر نظيف لـ{rel}"
            origin = origin or org
            dst = os.path.join(tmp, rel.replace("/", os.sep))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "w", encoding="utf-8", newline="") as f:
                f.write(content)
        # مجلّدُ الأوراق (‏MEDIA في المنفِّذ): خطوةُ `shell_assets` تنسخ إليه ولا تُنشئه، وفي المنبع النظيف لا ملفَّ
        # فيه تمسّه الخطّة فلا ينشأ بالنسخ أعلاه. فلا يقيس L1 غيابَه؛ تقيسه رسالةُ المنفِّذ في البناء.
        os.makedirs(os.path.join(tmp, *_A.MEDIA.split("/")), exist_ok=True)
        for args in (("init", "-q"), ("add", "-A"), ("commit", "-q", "--no-verify", "-m", "منبعٌ نظيف")):
            r = _git(tmp, *args)
            if r.returncode != 0:
                return False, ("تعذّر تجهيزُ شجرة git المؤقّتة (أهو git في PATH؟): "
                               + r.stderr.decode("utf-8", "replace").strip()[:300])
        try:
            r = subprocess.run([sys.executable, "-B", APPLY, "--mode", "check", "--tree", tmp], capture_output=True,
                               env=dict(_GIT_ENV, PYTHONDONTWRITEBYTECODE="1"), timeout=900)
        except subprocess.TimeoutExpired:
            return False, "المنفِّذ لم ينتهِ في 15 دقيقة على السلسلة — خطوةٌ تنتظر مُدخَلًا؟" + _keep_hint(tmp)
        out = (r.stdout + r.stderr).decode("utf-8", errors="replace")
        if r.returncode != 0:
            tail = "\n       ".join(out.strip().splitlines()[-12:])
            return False, (f"المنفِّذ خرج {r.returncode} على السلسلة:\n       {tail}\n"
                           "       إن اخضرّت الخطوةُ نفسُها في فحصها المنفرد أعلاه فالعلّةُ في الترتيب: خطوةٌ قبلها "
                           "في APPLY_STEPS غيّرت ملفَّها." + _keep_hint(tmp))
        noisy = [ln.strip() for ln in out.splitlines()
                 if not _EXECUTOR_LINE.match(ln) and any(t in _HARAKAT.sub("", ln) for t in _CHAIN_SILENT)]
        if noisy:
            return False, ("خطوةٌ في السلسلة حذّرت أو قالت إنّها مطبَّقةٌ سلفًا على منبعٍ نظيف — تخطّت صامتةً بخروجٍ "
                           "صفر (وسمُها أدرجته خطوةٌ قبلها؟):\n       " + "\n       ".join(noisy[:6]) + _keep_hint(tmp))
        # ‏**ما نُفِّذ لا ما أُعلن تخطّيه**: كلُّ خطوةٍ يبدؤها المنفِّذ يسجّلها برقمها ومسارها، فتُقارَن قائمتُها
        # بالخطّة. والتخطّي في وضع check لِما يحتاج `node_modules` وحدَه، وهو ما يستثنيه L1 أصلًا
        # (‏L3_BUILD_PATCHERS)؛ وخطوةٌ أخرى لم تُنفَّذ خطوةٌ لم تُقَس، والسلسلةُ «خضراء» بدونها.
        found = _STEP_RE.findall(out)
        ran = [p for _i, _n, p in found]
        want = [path for _kind, path, _arg in M.APPLY_STEPS if path.rsplit("/", 1)[-1] not in M.L3_BUILD_PATCHERS]
        total = {int(n) for _i, n, _p in found}
        if ran != want or total - {len(M.APPLY_STEPS)}:
            lost = [x for x in want if x not in ran]
            extra = [x for x in ran if x not in want]
            detail = (" · لم يُنفَّذ: " + " · ".join(lost) if lost else "") + (
                " · نُفِّذ ما ليس في الخطّة: " + " · ".join(extra) if extra else "") or (
                " · الترتيبُ غيرُ ترتيب الخطّة" if ran != want else
                f" · رقّم المنفِّذُ الخطواتِ من {sorted(total)} لا من {len(M.APPLY_STEPS)}")
            advice = ("\n       خطوةٌ لم تُنفَّذ لم تُقَس. إن كانت تحتاج node_modules (‏TREE_NEEDS في patches/apply.py) "
                      "فأضِفها إلى L3_BUILD_PATCHERS في patches/manifest.py؛ وإلّا فوضعُ check تخطّى ما لا يحقّ له "
                      "تخطّيه.") if lost else ""
            return False, (f"لم يشغّل المنفِّذُ في السلسلة الخطّةَ كما هي (نُفِّذ {len(ran)} من {len(want)} متوقَّعة)"
                           f"{detail}{advice}" + _keep_hint(tmp))
        skipped = [x for _kind, x, _arg in M.APPLY_STEPS if x not in ran]
        note = (" · متخطّاة: " + " · ".join(skipped) + " (تحتاج node_modules؛ يقيسها L2)") if skipped else ""
        kept = f" · الشجرةُ باقية: {tmp}" if _keep() else ""
        return True, f"طُبِّقت الخطّةُ متتابعةً: {len(ran)} خطوة على {len(files)} ملفّ{note} [{origin}]{kept}"
    finally:
        if not _keep():
            _rmtree(tmp)


def _keep():
    # ‏`--keep` لا متغيّرٌ بيئيّ وحدَه: صيغةُ `VAR=x cmd` لا تعمل في cmd.exe ولا PowerShell (كـ`--snapshot` أعلاه).
    return os.environ.get("MIHRAB_L1_KEEP", "").strip() == "1" or "--keep" in sys.argv[1:]


def _keep_hint(tmp):
    if _keep():
        return f"\n       الشجرةُ باقيةٌ للفحص: {tmp}"
    return "\n       لإبقاء شجرة السلسلة وفحصِها: python tests/apply/check_anchors.py --keep (ومعه --snapshot إن شئت)"


def check_contracts():
    """[(نجح، رسالة)] لكلّ عقدٍ منبعيٍّ تعتمد عليه ورقةُ الزجاج (‏`M.UPSTREAM_CONTRACTS`)."""
    out = []
    for rel, needle, why in getattr(M, "UPSTREAM_CONTRACTS", []):
        content, src = _pristine_source(rel)
        if content is None:
            out.append((None, f"{rel}: لا مصدرَ نظيف ({why})"))
        elif needle not in content.replace("\r\n", "\n"):
            out.append((False, f"{rel}: «{needle[:60]}» غاب — {why} صار خاملًا [{src}]"))
        else:
            out.append((True, f"{why} [{src}]"))
    return out


def main():
    print("═══ L1: تطبيق مراسي الرُقَع على المنبع المثبَّت ═══")
    have_upstream = os.path.isdir(os.path.join(UPSTREAM_VSCODE, ".git")) and not _force_snapshot()
    have_snapshot = os.path.isdir(SNAPSHOT)
    # **واللقطةُ مودَعة، فغيابُها عطبٌ لا ظرف.** كان هذا يخرج بـ0 — وكذلك كلُّ هدفٍ لا مصدرَ
    # نظيفًا له كان يُعَدّ «تخطّيًا» والطبقةُ خضراء. فمرقِّعٌ جديدٌ يمسّ ملفًّا لم يُضَف إلى اللقطة
    # كان يمرّ في CI بلا أن تُقاس مرساةٌ واحدةٌ له، والملخّصُ يقول «0 فشل».
    if not have_upstream and not have_snapshot:
        print("  ❌ لا .upstream/vscode ولا لقطة tests/apply/snapshot — لا يُقاس شيء. "
              "شغّل: python tests/apply/refresh_snapshot.py")
        return 1
    print(f"  المصدر: {'upstream (git HEAD)' if have_upstream else 'snapshot مُلتزَمة'}")
    failed = skipped = 0

    # وسمُ اللقطة يُقارَن بالوسم المثبَّت. كان `SNAPSHOT_TAG.txt` **يُكتَب ولا يُقرأ**:
    # لقطةٌ من وسمٍ آخر تجعل كلَّ مرساةٍ أدناه تُقاس على شجرةٍ ليست التي نبني عليها،
    # فتخضرّ ‎18‎ مرساةً على منبعٍ لا وجودَ له. أمسك هذا **حارسُ الحرّاس** بعطبٍ مزروع.
    tag_file = os.path.join(SNAPSHOT, "SNAPSHOT_TAG.txt")
    if have_snapshot and not os.path.isfile(tag_file):
        failed += 1
        print("  ❌ لا SNAPSHOT_TAG.txt في اللقطة — لا يُعرَف من أيّ وسمٍ أُخذت. "
              "شغّل: python tests/apply/refresh_snapshot.py")
    elif have_snapshot:
        with open(tag_file, encoding="utf-8") as f:
            head = f.readline().strip()
        recorded = head.split(":", 1)[1].strip() if ":" in head else head
        try:
            with open(os.path.join(ROOT, "upstream.json"), encoding="utf-8") as f:
                pinned = json.load(f)["vscodium"]["tag"]
        except (OSError, ValueError, KeyError):
            pinned = None
        if pinned and recorded != pinned:
            failed += 1
            print(f"  ❌ وسمُ اللقطة {recorded} ≠ الوسم المثبَّت {pinned} — "
                  f"اللقطةُ من شجرةٍ أخرى، فكلُّ مرساةٍ بعدها تُقاس على غير ما يُبنى.")
            print("       شغّل: python tests/apply/refresh_snapshot.py")
        elif pinned:
            print(f"  ✅ وسمُ اللقطة يطابق المثبَّت ({pinned})")
    try:
        _vscodium_trees()
    except VT.VscodiumTreeError as e:
        print(f"  ❌ شجرةُ VSCodium: {e}")
        return 1
    print("  الطبقة: VSCodium (" + " · ".join(VT.OSES) + ") لكلّ فحص، وVS Code النقيّ لرُقَع microsoft/vscode")
    passed = 0
    # ‏**شاهدُ الطبقة**: الفحوصُ كلُّها تخضرّ اليوم على النقيّ وعلى VSCodium معًا، فشجرةٌ لم تُرقَّع، أو فحصٌ يقرأ من
    # النقيّ وهو يظنّه VSCodium، لا يُرى في نتيجةٍ واحدة. فيُقاس الطريقُ نفسُه: رُقَعُ VSCodium غيّرت ملفًّا من ملفّات
    # الخطّة على كلّ نظام (وإلّا فالشجرةُ نقيّةٌ متنكّرة)، والمصدرُ الذي تقرؤه الفحوصُ يعيد نسخةَ الشجرة لا النقيّة.
    for os_name in VT.OSES:
        tree = _TREES[os_name]
        pure = {rel: _vscode_source(rel)[0] for rel in tree}
        if not any(c is not None for c in pure.values()):
            break       # لا نقيَّ أصلًا: تقوله الفحوصُ أدناه بسطرها «بلا مصدرٍ نظيف»، لا شاهدٌ يُخفي السبب
        moved = [rel for rel in tree if tree[rel] != pure[rel]]
        if not moved:
            print(f"  ❌ شجرةُ VSCodium [{os_name}]: لم تغيّر رُقَعُه ملفًّا واحدًا من {len(tree)} — الشجرةُ نقيّةٌ متنكّرة")
            return 1
        if _layer_source(moved[0], os_name)[0] != tree[moved[0]]:
            print(f"  ❌ شجرةُ VSCodium [{os_name}]: مصدرُ الفحوص يعيد {moved[0]} نقيًّا لا بعد رُقَع VSCodium")
            return 1
        print(f"  ✅ شجرةُ VSCodium [{os_name}]: رُقَعُه غيّرت {len(moved)} من {len(tree)} ملفًّا تقيسها الفحوص")

    def report(label, ok, msg, missing_hint):
        nonlocal passed, failed, skipped
        if ok is None:
            skipped += 1
            print(f"  ❌ {label}: {msg}{missing_hint}")
        elif ok:
            passed += 1
            print(f"  ✅ {label}: {msg}")
        else:
            failed += 1
            print(f"  ❌ {label}: {msg}")

    def per_layer(rels, run):
        """يشغّل `run()` مرّةً لكلّ مجموعة أنظمةٍ يختلف فيها محتوى `rels`، ويعيد [(وسم، ok، رسالة)]."""
        out = []
        groups = _os_groups(rels)
        for oses in groups:
            _LAYER[0] = oses[0]
            ok, msg = run()
            tag = "" if len(groups) == 1 else f" [{'·'.join(oses)}]"
            out.append((tag, ok, msg))
        _LAYER[0] = VT.OSES[0]
        return out

    snap_hint = " — أضِفه إلى اللقطة: python tests/apply/refresh_snapshot.py"
    pure_checked = 0
    for path, arg in PLAN_PATCHERS:
        name = os.path.basename(path)
        for tag, ok, msg in per_layer(_patcher_files(path, arg), lambda: check_patcher(path, arg)):
            report(name + tag, ok, msg, snap_hint)
    for diff in PLAN_DIFFS:
        name = os.path.basename(diff)
        rels = M.core_diff_files(ROOT, diff, existing_only=True)
        for tag, ok, msg in per_layer(rels, lambda: check_core_diff(diff)):
            report(name + tag, ok, msg, snap_hint)
        # ‏**الوسمُ نفسُه يُقاس**: المقترَحةُ على microsoft/vscode تُطبَّق على النقيّ (وإلّا فلا تُقترَح هناك)،
        # والمقترَحةُ على VSCodium إن انطبقت على النقيّ نبّهنا: لعلّ مكانَ اقتراحها المنبعُ الأعلى.
        target = M.DIFF_PROPOSED_TO.get(diff)
        _LAYER[0] = None
        ok, msg = check_core_diff(diff)
        _LAYER[0] = VT.OSES[0]
        if target == M.PROPOSED_MICROSOFT:
            pure_checked += 1
            if "+vscodium" in msg:
                ok, msg = False, f"قِيست على شجرة VSCodium لا على النقيّ: {msg}"
            report(f"{name} [VS Code النقيّ · مقترَحةٌ على {target}]", ok, msg, snap_hint)
        elif ok:
            print(f"  ℹ️ {name}: مقترَحةٌ على {target} وتنطبق على VS Code النقيّ أيضًا — "
                  f"أمكانُ اقتراحها {M.PROPOSED_MICROSOFT}؟")
    want_pure = sum(1 for d in PLAN_DIFFS if M.DIFF_PROPOSED_TO.get(d) == M.PROPOSED_MICROSOFT)
    if pure_checked != want_pure:
        report("VS Code النقيّ", False, f"قِيست عليه {pure_checked} رقعة من {want_pure} مقترَحةً على "
               f"{M.PROPOSED_MICROSOFT} — رقعةٌ لم تُقَس عليه قد لا تصلح للاقتراح", "")
    host = getattr(M, "WEBVIEW_HOST_HTML", None)
    for tag, ok, msg in per_layer([host] if host else [], check_webview_csp):
        report("بصمةُ CSP للـwebview" + tag, ok, msg, "")

    # السلاسلُ الثلاث متوازية: كلٌّ في شجرته المؤقّتة ومنفِّذِه، ولا حالةَ مشتركةَ إلّا الأشجارُ المبنيّةُ سلفًا (قراءةً).
    with concurrent.futures.ThreadPoolExecutor(len(VT.OSES)) as pool:
        chains = list(pool.map(check_chain, VT.OSES))
    for os_name, (ok, msg) in zip(VT.OSES, chains):
        report(f"الخطّةُ كاملةً [{os_name}]", ok, msg, " — حدِّث اللقطة: python tests/apply/refresh_snapshot.py")

    contract_files = [rel for rel, _n, _w in getattr(M, "UPSTREAM_CONTRACTS", [])]
    groups = _os_groups(contract_files)
    for oses in groups:
        _LAYER[0] = oses[0]
        tag = "" if len(groups) == 1 else f" [{'·'.join(oses)}]"
        for ok, msg in check_contracts():
            report("عقدُ منبع" + tag, ok, msg, snap_hint)
    _LAYER[0] = VT.OSES[0]

    total = passed + failed + skipped
    print(f"─── {passed}/{total} نجحت، {skipped} بلا مصدرٍ نظيف، {failed} فشل ───")
    return 1 if (failed or skipped) else 0


if __name__ == "__main__":
    sys.exit(main())
