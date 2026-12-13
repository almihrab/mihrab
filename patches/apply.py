#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""منفِّذُ الطبقة الثالثة: يطبّق `APPLY_STEPS` من `patches/manifest.py` على شجرة مصدر vscode، بترتيبها.

الجدولُ يقول **ماذا** يُطبَّق وبأيّ ترتيب، وهذا الملفّ يقول **كيف**. فمن أراد أن يعرف ما سيجري يقرأ
الجدول، أو يطبع الخطّةَ بلا تنفيذ:

    python patches/apply.py --dry-run
    python patches/apply.py --mode build --tree <شجرة vscode>
    python patches/apply.py --mode dev   --tree .upstream/vscode
    python patches/apply.py --mode check --tree <نسخة git مؤقّتة من المنبع>   (يشغّله L1؛ لا تمرِّر .upstream/vscode: يعدّلها)

أنواعُ الخطوات:
  - **مرقِّع**: `python -B <المرقِّع> <الوسيط>` من جذر الشجرة.
  - **رقعةُ منبع**: `git apply` إن انطبقت. وإلّا سُئل: أمطبَّقةٌ سلفًا؟ (‏`--check --reverse`) — فشلٌ في build،
    وتخطٍّ مُعلَنٌ باسمها في dev. وإلّا سُجِّلت مساراتُ الرقعة في الفهرس ثمّ `git apply --3way`:
    ‏`--3way` يشترط أن يطابق الملفُّ الفهرسَ، ورُقَعُ VSCodium تعدّل الشجرةَ بلا تسجيل — فكان الاحتياطُ
    نفسُه يسقط بـ«does not match index» على ملفٍّ مسّته. ولا يُبدأ بـ`--3way`: قِيس أنّ ‎036‎ (‏`product.ts` و
    ‏`update.config.contribution.ts` تمسّهما ‎00-brand-remove-branding‎ و‎12-update-add-cooldown‎) سقطت به ثلاثَ
    عشرةَ دفعةً متتالية ولم تُطبَّق على CI قطّ، والتطبيقُ العاديّ يمرّ عليها [APPLY-01].
  - **أصولُ القشرة** (‏`shell_assets`): الأوراقُ الثلاث إلى media/، والخطُّ العربيُّ `@font-face` بمصدر data:
    مُقدَّمًا إلى ورقة الاتّجاه — لا `url()` نسبيّ: esbuild بلا مُحمِّلٍ لـ`.woff2` فيُسقِط البناء.

الأوضاع:
  - `build`: صارم. كلُّ خطوةٍ تُطبَّق أو يتوقّف التطبيقُ عندها.
  - `dev`: للتشغيل الحيّ على شجرةٍ تُزامَن مرارًا. رقعةُ منبعٍ مطبَّقةٌ سلفًا تُتخطّى **باسمها في السجلّ**؛
    وكلُّ ما سواها كالبناء. والمرقِّعاتُ تتخطّى بنفسها ما وجدت وسمَه.
  - `check`: لـL1 (‏`tests/apply/check_anchors.py`) على نسخةٍ مؤقّتةٍ من شجرة VSCodium، مرّةً لكلّ نظام: كالبناء تمامًا، إلّا أنّ
    خطوةً تحتاج في الشجرة ما ليس فيها (‏TREE_NEEDS: ‏`node_modules`) تُتخطّى **باسمها ورقمِها في السجلّ** بدلَ أن
    يتوقّف، فتبقى أرقامُ الخطوات كما في `--dry-run` والبناء.

مَن يستدعيه: البناءُ بوضع `build` — كتلةُ الحقن في build.sh المنبع (‏`build/patch_bundle_extensions.py`) بعد
‏`cd vscode`، و`build/build.sh` يفحص الخطّةَ قبلها بـ`--dry-run` — والتشغيلُ الحيّ (‏`build/dev_sync.py`) بوضع `dev`، وL1 بوضع `check`.
والخطُّ العربيّ إن غاب يوقف البناء: لا تُشحن قشرةٌ بخطٍّ بديلٍ صامت.

**لا تخطّيَ صامتًا في أيّ وضع.** قبل أن تُمسّ الشجرة يُتحقَّق أنّ كلَّ ملفٍّ في الخطّة موجود (المرقِّعات
والرُّقَع والأوراق والخطّ، والخطُّ غيرُ فارغ)، وإلّا توقّف التطبيقُ برسالةٍ تذكر الخطوةَ ورقمها. وكلُّ فشلٍ بعدها يوقفه كذلك.
الخروج: 0 نجاح، 1 فشلُ خطوة، 2 خطّةٌ معطوبة أو استعمالٌ خاطئ.
"""
import argparse
import base64
import os
import shutil
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

KINDS = ("patcher", "diff", "shell")
KIND_AR = {"patcher": "مرقِّع", "diff": "رقعةُ منبع", "shell": "أصولُ القشرة"}
# ما تفعله كلُّ خطوةِ قشرة، يُطبَع في الخطّة والسجلّ مكانَ الوسيط.
SHELL_AR = {"shell_assets": "الأوراقُ الثلاث إلى media/ والخطُّ العربيّ مُقدَّمًا إلى mihrab-rtl.css"}
# متغيّراتُ git التي تنقل المستودعَ أو الفهرس: موروثةً من خطّافٍ أو سكربتٍ تجعل `git apply` يعمل على مستودعٍ آخر.
_GIT_LOCATION_ENV = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                     "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_PREFIX", "GIT_NAMESPACE")
MEDIA = "src/vs/workbench/browser/media"
# ما يحتاجه مرقِّعٌ في **الشجرة** لا في المستودع: يُفحص قبل أن تُمسّ، فلا يسقط التطبيقُ عنده بعد خطواتٍ عمِلت.
TREE_NEEDS = {"patch_xterm_bidi.py": ("node_modules/@xterm/xterm/package.json", "شغّل npm ci في الشجرة أوّلًا")}
# قاعدةُ الخطّ كما كتبتها كتلةُ الحقن قبل المنفِّذ حرفًا بحرف (‏printf ثمّ `\n`) — والبايتاتُ يقيسها L0.
FONT_FACE = ('@font-face{font-family:"Kawkab Mono";font-style:normal;font-weight:400;font-display:swap;'
             'src:url("data:font/woff2;base64,%s") format("woff2");}\n')


class StepError(Exception):
    """فشلُ خطوة: يحمل الرسالةَ العربيّةَ التي تُطبَع."""


def load_manifest():
    sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
    _dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # لا `__pycache__` في build/lib
    try:
        import manifests  # noqa: E402
        return manifests.patches(ROOT)
    finally:
        sys.dont_write_bytecode = _dwb
        sys.path.pop(0)


def log(msg):
    print(msg, flush=True)


def _label(i, n, step):
    kind, path, arg = step
    if kind == "shell":
        tail = f" · {SHELL_AR[path]}" if path in SHELL_AR else ""
    elif arg == ".":
        tail = " · الهدف: ملفّاتُه (FILES فيه)"
    elif arg:
        tail = f" · الهدف: {arg}"
    else:
        tail = ""
    return f"{i:02d}/{n:02d} {KIND_AR.get(kind, kind)}: {path}{tail}"


def font_source(m, root):
    """مسارُ الخطّ: `MIHRAB_ARABIC_FONT` إن ضُبط، وإلّا ما في المانيفست."""
    alt = os.environ.get("MIHRAB_ARABIC_FONT")
    return os.path.abspath(alt) if alt else os.path.join(root, *m.ARABIC_FONT.split("/"))


def _shell_inputs(m, root):
    return [os.path.join(root, *rel.split("/")) for rel in (m.CSS_PATCH, m.IDENTITY_CSS, m.GLASS_CSS)] + [
        font_source(m, root)]


def preflight(steps, m, root):
    """⇒ قائمةُ أخطاء الخطّة (فارغةٌ إن سلمت). لا يمسّ الشجرة."""
    errs = []
    n = len(steps)
    for i, step in enumerate(steps, 1):
        if not (isinstance(step, tuple) and len(step) == 3):
            errs.append(f"الخطوة {i:02d}/{n:02d}: ليست ثلاثيّةً (نوع، مسار، وسيط): {step!r}")
            continue
        kind, path, arg = step
        if kind not in KINDS:
            errs.append(f"{_label(i, n, step)} — نوعُ الخطوة «{kind}» غيرُ معروف؛ الأنواع: {'، '.join(KINDS)}")
            continue
        if kind == "shell":
            if path not in SHELL_STEPS:
                errs.append(f"{_label(i, n, step)} — لا خطوةَ قشرةٍ بهذا الاسم؛ المعروف: {'، '.join(SHELL_STEPS)}")
                continue
            for need in _shell_inputs(m, root):
                size = os.path.getsize(need) if os.path.isfile(need) else None
                if size is None:
                    errs.append(f"{_label(i, n, step)} — ملفٌّ مفقود: {need}")
                elif size == 0:
                    errs.append(f"{_label(i, n, step)} — ملفٌّ فارغ: {need}")
            continue
        if kind == "patcher" and not arg:
            errs.append(f"{_label(i, n, step)} — المرقِّعُ بلا هدف: الوسيطُ الثالث مسارُ الملفّ الذي يرقّعه، "
                        f"أو «.» إن كان يرقّع ملفّاتِ قائمته FILES")
        if kind == "diff" and arg is not None:
            errs.append(f"{_label(i, n, step)} — رقعةُ المنبع لا تأخذ هدفًا: الوسيطُ الثالث None")
        if not os.path.isfile(os.path.join(root, *path.split("/"))):
            errs.append(f"{_label(i, n, step)} — ملفٌّ مفقود: {path}")
    return errs


# ── الخطوات ──────────────────────────────────────────────────────────────────────────

def run_patcher(root, tree, path, arg):
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    cmd = [sys.executable, "-B", os.path.join(root, *path.split("/")), arg]
    sys.stdout.flush()
    rc = subprocess.run(cmd, cwd=tree, env=env).returncode
    if rc != 0:
        raise StepError(f"خرج المرقِّعُ بـ{rc}: {' '.join(cmd[2:])} (من {tree}).\n"
                        f"   إن قال «المرساة غير موجودة» فقد تغيّر المنبع: ‏python tests/apply/check_anchors.py")


def _git(tree, *args):
    env = {k: v for k, v in os.environ.items() if k not in _GIT_LOCATION_ENV}
    return subprocess.run(["git", *args], cwd=tree, env=env, capture_output=True, text=True,
                          encoding="utf-8", errors="replace")


def git_toplevel(tree):
    """⇒ جذرُ مستودع git الذي فيه الشجرة، أو None. الرُّقَعُ تُطبَّق نسبةً إليه، فيجب أن يكون الشجرةَ نفسَها:
    شجرةٌ ليست مستودعًا تجعل `git apply` يرقّع مستودعَ أبيها، أو يتخطّى المسارات «خارجه» بلا كلمة."""
    try:
        r = _git(tree, "rev-parse", "--show-toplevel")
    except OSError:   # لا git في PATH
        return None
    return r.stdout.strip() if r.returncode == 0 and r.stdout.strip() else None


def is_repo_root(tree):
    """الشجرةُ جذرُ مستودعها؟ ‏samefile لا مقارنةُ نصوص: ‏git يردّ حالةَ الأحرف الحقيقيّة، و`--tree` قد يُكتب بغيرها
    على نظام ملفّاتٍ لا يميّز الحالة (macOS · ويندوز)."""
    top = git_toplevel(tree)
    try:
        return top is not None and os.path.samefile(top, tree), top
    except OSError:
        return False, top


def diff_paths(patch):
    """مساراتُ `+++ b/…` في الرقعة، بلا `\\r` (رقعةٌ بنهايات CRLF كانت تعطي اسمًا لا يُوجد).
    ومسارٌ يقتبسه git (‏`+++ "b/…"` لمحارفَ خاصّة) يُرفَض بدلَ أن يُتجاهَل فيسقط الاحتياطُ بلا سبب ظاهر."""
    out = []
    with open(patch, encoding="utf-8", errors="surrogateescape", newline="") as f:
        for line in f:
            if line.startswith('+++ "'):
                raise StepError(f"مسارٌ مقتبَس في الرقعة ({line.strip()}) — لا يُسجَّل في الفهرس لاحتياط --3way؛ "
                                f"أعِد توليدَها بـgit -c core.quotePath=false diff، أو سمِّ الملفّ بلا محارفَ خاصّة")
            if line.startswith("+++ b/"):
                rel = line[len("+++ b/"):].rstrip("\r\n").split("\t")[0]
                if rel and rel not in out:
                    out.append(rel)
    return out


def apply_diff(root, tree, path, _arg, mode):
    patch = os.path.join(root, *path.split("/"))
    name = os.path.basename(path)
    first = _git(tree, "apply", patch)
    if first.returncode == 0:
        log(f"   ✅ {name}: طُبِّقت")
        return
    # ‏`--3way` يقبل رقعةً مطبَّقةً سلفًا بلا كلمة (الدمجُ الثلاثيّ يرى التعديلَ نفسَه في الطرفين)، فيُسأل قبله.
    # في dev هذا حالُ كلِّ مزامنةٍ ثانية؛ وفي build شجرةٌ غيرُ نظيفة، أو منبعٌ تبنّى الرقعةَ فصارت ميّتة.
    if _git(tree, "apply", "--check", "--reverse", patch).returncode == 0:
        if mode == "dev":
            log(f"   ⏭️ {name}: مطبَّقةٌ سلفًا في هذه الشجرة فتُخطّيت (وضع dev)")
            return
        raise StepError(f"{name} مطبَّقةٌ سلفًا في الشجرة. إمّا أنّ الشجرةَ ليست نظيفة — أعِد تجهيزَ المنبع ثمّ "
                        f"شغّل من جديد — وإمّا أنّ المنبعَ تبنّى الرقعة: احذف صفَّها من APPLY_STEPS، وملفَّها من "
                        f"patches/core/، وصفَّها من جدول «النوع 2» في patches/README.md.")
    for rel in diff_paths(patch):
        _git(tree, "add", "--", rel)
    second = _git(tree, "apply", "--3way", patch)
    if second.returncode == 0:
        log(f"   ✅ {name}: طُبِّقت بـ--3way بعد أن رُدَّ التطبيقُ العاديّ")
        return
    # ‏--3way الفاشل يترك علاماتِ تعارضٍ في الملفّات: تُسمّى، فلا تفشل كلُّ مزامنةٍ تاليةٍ بلا سببٍ ظاهر.
    conflicted = _git(tree, "diff", "--name-only", "--diff-filter=U").stdout.split()
    hint = (f"\n   تُرِكت علاماتُ تعارضٍ في: {' · '.join(conflicted)} — أرجِعها: git -C <الشجرة> checkout -- <الملفّ>"
            if conflicted else "")
    raise StepError(f"لم تُطبَّق {name}: تغيّر المنبعُ تحتها فلا العاديُّ ولا الثلاثيُّ ينطبق. أعِد توليدَها على "
                    f"المنبع الجديد (patches/README.md «أضفتَ رقعةَ منبع؟»، وأصلُ كلِّ رقعةٍ في «النوع 2»).{hint}\n"
                    f"   ‏git apply:\n{first.stderr.strip()}\n"
                    f"   ‏git apply --3way:\n{second.stderr.strip()}")


def shell_assets(m, root, tree):
    media = os.path.join(tree, *MEDIA.split("/"))
    if not os.path.isdir(media):
        raise StepError(f"لا مجلّد {MEDIA} في الشجرة: إمّا أنّ --tree ليس جذرَ مصدر vscode، "
                        f"وإمّا أنّ المنبعَ نقل المجلّد — فيُعدَّل MEDIA في patches/apply.py")
    for rel in (m.CSS_PATCH, m.IDENTITY_CSS, m.GLASS_CSS):
        shutil.copyfile(os.path.join(root, *rel.split("/")), os.path.join(media, os.path.basename(rel)))
        log(f"   ✅ ورقةُ الأنماط ← {MEDIA}/{os.path.basename(rel)}")
    font = font_source(m, root)
    with open(font, "rb") as f:
        b64 = base64.b64encode(f.read()).decode("ascii")
    if not b64:
        raise StepError(f"ملفُّ الخطّ فارغ: {font}")
    css = os.path.join(media, os.path.basename(m.CSS_PATCH))
    with open(css, "rb") as f:
        body = f.read()
    # كتابةٌ ذرّيّة: انقطاعٌ في منتصفها لا يترك ورقةً مبتورة تمرّ في مزامنةٍ تالية.
    part = css + ".mihrab-part"
    try:
        with open(part, "wb") as f:
            f.write((FONT_FACE % b64).encode("ascii") + body)
        os.replace(part, css)
    except OSError:
        if os.path.exists(part):
            os.remove(part)
        raise
    log(f"   ✅ الخطُّ العربيّ Kawkab Mono (@font-face بـdata: URI) من {font}")


SHELL_STEPS = {"shell_assets": shell_assets}


def run(steps, m, root, tree, mode):
    """يطبّق الخطّةَ على الشجرة. ⇒ رمزُ الخروج (0 · 1 · 2)."""
    errs = preflight(steps, m, root)
    if errs:
        print("محراب: خطّةُ التطبيق معطوبة — لم تُمَسّ الشجرة:", file=sys.stderr)
        for e in errs:
            print("   ❌ " + e, file=sys.stderr)
        print("   أصلِح السطرَ في APPLY_STEPS (patches/manifest.py) ثمّ: python patches/apply.py --dry-run",
              file=sys.stderr)
        return 2
    if any(s[0] == "diff" for s in steps):
        root_ok, top = is_repo_root(tree)
        if not root_ok:
            print(f"محراب: الشجرةُ ليست جذرَ مستودع git ({tree}" + (f" · جذرُه {top}" if top else " · لا مستودع")
                  + ") — رُقَعُ المنبع تُطبَّق نسبةً إلى جذر المستودع. لم تُمَسّ الشجرة. مرِّر في --tree جذرَ "
                  "مستودع vscode نفسَه (مثلًا .upstream/vscode).", file=sys.stderr)
            return 2
    missing = [(p, need, how) for k, p, _a in steps if k == "patcher"
               for base, (need, how) in TREE_NEEDS.items() if p.rsplit("/", 1)[-1] == base
               if not os.path.isfile(os.path.join(tree, *need.split("/")))]
    skip = {}
    if missing and mode == "check":
        # شجرةُ L1 من ملفّات المنبع التي تمسّها الخطّة، لا مستودعٌ مثبَّتُ الحزم: ما يحتاج الحزمَ يقيسه L2.
        # يُتخطّى في موضعه من الحلقة، فلا تتغيّر أرقامُ ما بعده عن `--dry-run`.
        skip = {p: need for p, need, _how in missing}
    elif missing:
        for p, need, how in missing:
            print(f"محراب: {p} يحتاج {need} في الشجرة ولا يجده — {how}. لم تُمَسّ الشجرة.", file=sys.stderr)
        return 2
    n = len(steps)
    for i, step in enumerate(steps, 1):
        kind, path, arg = step
        if kind == "patcher" and path in skip:
            log(f"محراب: ⏭️ {_label(i, n, step)} — يحتاج {skip[path]} ولا حزمَ في شجرة check فيُتخطّى (يقيسه L2)")
            continue
        log(f"محراب: {_label(i, n, step)}")
        try:
            if kind == "patcher":
                run_patcher(root, tree, path, arg)
            elif kind == "diff":
                apply_diff(root, tree, path, arg, mode)
            elif kind == "shell":
                SHELL_STEPS[path](m, root, tree)
            else:
                raise StepError(f"نوعُ الخطوة «{kind}» غيرُ معروف")
        except Exception as e:  # noqa: BLE001 — كلُّ فشلٍ في خطوةٍ يُسمّيها ويوقف التطبيق، لا أثرُ مكدّسٍ بلا رقمها
            sys.stdout.flush()
            print(f"محراب: فشلت الخطوةُ {_label(i, n, step)}\n   {e}", file=sys.stderr)
            return 1
    if skip:
        log(f"محراب: طُبِّقت خطواتُ الطبقة الثالثة ({n - len(skip)} من {n}، والمتخطّى ما يحتاج الحزم) — وضع {mode}")
    else:
        log(f"محراب: طُبِّقت خطواتُ الطبقة الثالثة كلُّها ({n}) — وضع {mode}")
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(description="منفِّذُ الطبقة الثالثة: يطبّق APPLY_STEPS على شجرة vscode "
                                             "(يستدعيه البناءُ من كتلة الحقن، والتشغيلُ الحيّ من dev_sync، "
                                             "وL1 بوضع check)")
    ap.add_argument("--mode", choices=("build", "dev", "check"), default="build",
                    help="build (الافتراضيّ): صارم، والرقعةُ المطبَّقةُ سلفًا فشل · "
                         "dev: تُتخطّى مُعلَنةً باسمها (لشجرةٍ تُزامَن مرارًا) · "
                         "check: كالبناء على نسخةٍ مؤقّتة (يشغّله L1)، وما يحتاج node_modules يُتخطّى باسمه")
    ap.add_argument("--tree", help="جذرُ شجرة مصدر vscode")
    ap.add_argument("--dry-run", action="store_true", help="اطبع الخطّةَ وتحقّق من ملفّاتها بلا تنفيذ")
    a = ap.parse_args(argv)
    m = load_manifest()
    steps = list(m.APPLY_STEPS)
    if a.dry_run:
        for i, step in enumerate(steps, 1):
            log(_label(i, len(steps), step))
        errs = preflight(steps, m, ROOT)
        for e in errs:
            print("   ❌ " + e, file=sys.stderr)
        log(f"الخطّة: {len(steps)} خطوة" + (" — معطوبة" if errs else " — ملفّاتُها كلُّها موجودة"))
        log("(لم يُنفَّذ شيء)")
        return 2 if errs else 0
    if not a.tree:
        ap.error("--tree مطلوبٌ إلّا مع --dry-run")
    tree = os.path.abspath(a.tree)
    if not os.path.isdir(os.path.join(tree, "src", "vs")):
        print(f"محراب: لا src/vs في {tree} — ‏--tree يأخذ جذرَ مصدر vscode (مثلًا .upstream/vscode)", file=sys.stderr)
        return 2
    return run(steps, m, ROOT, tree, a.mode)


if __name__ == "__main__":
    sys.exit(main())
