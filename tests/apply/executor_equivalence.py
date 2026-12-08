#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تكافؤُ المنفِّذ والحقن [L3-03]: `patches/apply.py` يُنتج **البايتاتِ نفسَها** التي تُنتجها كتلةُ الحقن.

قبل أن ينتقل البناءُ إلى المنفِّذ يجب أن يُثبَت أنّه لا يغيّر شيئًا في المخرَج. فيُطبَّق الطريقان على نسختين
من شجرةٍ واحدة، ثمّ تُقارَن الشجرتان ملفًّا ملفًّا:

  - **أ — الحقن:** تُجهَّز الملفّاتُ بأسمائها في البناء (‏`../.mihrab-patch-*.py` · `../.mihrab-<اسم>.patch` ·
    الأوراق · الخطّ · `../.mihrab-core`)، ويُشغَّل في bash نصُّ كتلة الحقن نفسُه من `patch_bundle_extensions.py`:
    ‏`_mihrab_apply` ثمّ كلُّ ما بعد سطر `patch_main_locale` إلى آخر القالب.
  - **ب — المنفِّذ:** `python patches/apply.py --mode build --tree <ب>`.

الشجرةُ: اللقطةُ المُلتزَمة (‏`tests/apply/snapshot/`) مستودعَ git، ومعها `node_modules/@xterm/xterm` **نظيفةً**
— مرقِّعُ xterm يحتاجها ولا مكانَ لها في اللقطة. ونسخةُ `.upstream` بعد `dev_sync` مرقَّعةٌ سلفًا فلا تصلح:
‏`npm pack @xterm/xterm@<إصدار المنبع>` ثمّ تُفَكّ ويُمرَّر مجلّدُ `package`. ولا يقيس هذا السكربتُ احتياطَ `--3way`:
اللقطةُ منبعٌ نظيف بلا رُقَع VSCodium، فكلُّ رقعةٍ تُطبَّق عاديًّا — والاحتياطُ يقيسه L0 على مستودعٍ مصنوع. فهو أداةُ تحقّقٍ محلّيّة لا فحصُ CI، يُرفَق
ناتجُها في طلب الدمج، ويُحذف مع كتلة الحقن حين ينتقل البناءُ إلى المنفِّذ.

    python tests/apply/executor_equivalence.py --xterm <مجلّد @xterm/xterm نظيف> [--keep]

ولا ينسب كلَّ ملفٍّ متغيّرٍ إلى خطوته: يكفي التكافؤُ بايتًا على الشجرة كلّها، ونسبةُ الملفّات إلى الخطوات
عملُ L1 (‏`check_anchors.py`).

الخروج: 0 تطابق، 1 اختلاف أو فشلُ أحد الطريقين، 2 نقصٌ في المدخلات.
"""
import argparse
import importlib.util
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

sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next((str(p) for p in pathlib.Path(HERE).parents if (p / "upstream.json").is_file()), None) or sys.exit(
    f"upstream.json غير موجود فوق {HERE}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
SNAPSHOT = os.path.join(HERE, "snapshot")


def _load(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _bash():
    """Git Bash على ويندوز (لا bash‏ WSL في System32)، وإلّا ما في PATH — بقائمة `lint_checks/core._bash` نفسِها."""
    if os.name == "nt":
        cands = [r"C:\Program Files\Git\bin\bash.exe", r"C:\Program Files\Git\usr\bin\bash.exe"]
        git = shutil.which("git")
        if git:  # ‏<Git>/cmd/git.exe ⇒ <Git>/bin/bash.exe (‏scoop، قرصٌ آخر)
            base = os.path.dirname(os.path.dirname(os.path.realpath(git)))
            cands += [os.path.join(base, "bin", "bash.exe"), os.path.join(base, "usr", "bin", "bash.exe")]
        for c in cands:
            if os.path.isfile(c):
                return c
    b = shutil.which("bash")
    return None if b and os.name == "nt" and "system32" in b.lower() else b


def _git(cwd, *args):
    subprocess.run(["git", "-c", "core.autocrlf=false", "-c", "user.name=eq", "-c", "user.email=eq@localhost",
                    *args], cwd=cwd, check=True, capture_output=True)


def inject_script(pbe):
    """نصُّ الحقن الذي يُطبِّق الطبقةَ الثالثة: `_mihrab_apply` وما بعد أوّل مرقِّع إلى آخر القالب."""
    t = pbe.INJECT
    a = t.index("  _mihrab_apply() {")
    b = t.index("\n  }\n", a) + len("\n  }\n")
    c = t.index("  if [ -f ../.mihrab-patch-main-locale.py ]; then")
    return 'cd "$(dirname "$0")/vscode" || exit 97\nset -e\n_MIHRAB_PY="$MIHRAB_TEST_PY"\n' + t[a:b] + t[c:] + "\n"


def stage_inject(m, side):
    """ما ينسخه build.sh إلى جوار شجرة vscode، بالأسماء التي يقرؤها الحقن."""
    for kind, path, _arg in m.APPLY_STEPS:
        base = path.rsplit("/", 1)[-1]
        if kind == "patcher":
            dst = ".mihrab-patch-" + base[len("patch_"):-len(".py")].replace("_", "-") + ".py"
        elif kind == "diff":
            dst = ".mihrab-" + base.split("-", 1)[1]
        else:
            continue
        shutil.copyfile(os.path.join(ROOT, *path.split("/")), os.path.join(side, dst))
    for rel in (m.CSS_PATCH, m.IDENTITY_CSS, m.GLASS_CSS):
        shutil.copyfile(os.path.join(ROOT, *rel.split("/")), os.path.join(side, "." + os.path.basename(rel)))
    shutil.copyfile(os.path.join(ROOT, *m.ARABIC_FONT.split("/")), os.path.join(side, ".mihrab-kawkab-mono.woff2"))
    shutil.copytree(os.path.join(ROOT, "patches", "core"), os.path.join(side, ".mihrab-core"))


def staged_missing(text, side):
    """⇒ ما يشترط الحقنُ وجودَه (‏`[ -f ../.mihrab-… ]`) ولم يُجهَّز: كلُّ شرطٍ كاذبٍ خطوةٌ تتخطّاها الكتلةُ
    صامتةً في الطرف أ، فيتطابق الطرفان وكلاهما ناقص."""
    need = sorted(set(re.findall(r"\[ -f \.\./(\.mihrab-[^ \]]+) \]", text)))
    return [n for n in need if not os.path.exists(os.path.join(side, n))]


def _rmtree(path):
    def _retry(func, p, _exc):
        os.chmod(p, stat.S_IWRITE)
        func(p)
    kw = {"onexc": _retry} if sys.version_info >= (3, 12) else {"onerror": _retry}
    shutil.rmtree(path, **kw)


def tree_files(top):
    out = {}
    for d, dirs, files in os.walk(top):
        dirs[:] = [x for x in dirs if x != ".git"]
        for f in files:
            p = os.path.join(d, f)
            with open(p, "rb") as fh:
                out[os.path.relpath(p, top).replace(os.sep, "/")] = fh.read()
    return out


def main():
    ap = argparse.ArgumentParser(description="تكافؤ المنفِّذ والحقن على اللقطة")
    ap.add_argument("--xterm", required=True,
                    help="‏@xterm/xterm نظيفٌ بإصدار المنبع (npm pack ثمّ فكّه) — نسخةُ .upstream مرقَّعةٌ سلفًا")
    ap.add_argument("--keep", action="store_true", help="أبقِ المجلّدَ المؤقّت للفحص اليدويّ")
    a = ap.parse_args()
    bash = _bash()
    if not bash:
        print("❌ لا bash لتشغيل كتلة الحقن", file=sys.stderr)
        return 2
    if not os.path.isfile(os.path.join(a.xterm, "package.json")):
        print(f"❌ لا @xterm/xterm في {a.xterm} — مرّر --xterm من شجرة منبعٍ محضَّرة", file=sys.stderr)
        return 2
    sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
    import manifests  # noqa: E402
    m = manifests.patches(ROOT)
    pbe = _load(os.path.join(ROOT, "build", "patch_bundle_extensions.py"), "_pbe")

    tmp = tempfile.mkdtemp(prefix="mihrab-eq-")
    try:
        # مرقِّعُ الفجوة يقرأ `../extensions/mihrab-themes/package.json` من جوار نسخته — في البناء `.upstream`
        # داخل المستودع؛ وهنا يُوضَع ما يقرؤه في الموضع نفسه.
        os.makedirs(os.path.join(tmp, "extensions", "mihrab-themes"))
        shutil.copyfile(os.path.join(ROOT, "extensions", "mihrab-themes", "package.json"),
                        os.path.join(tmp, "extensions", "mihrab-themes", "package.json"))
        base = os.path.join(tmp, "base", "vscode")
        shutil.copytree(SNAPSHOT, base, ignore=shutil.ignore_patterns("SNAPSHOT_TAG.txt"))
        shutil.copytree(a.xterm, os.path.join(base, "node_modules", "@xterm", "xterm"))
        _git(base, "init", "-q")
        _git(base, "add", "-A")
        _git(base, "commit", "-q", "-m", "base")
        before = tree_files(base)
        sides = {}
        for side in ("inject", "executor"):
            sides[side] = os.path.join(tmp, side)
            shutil.copytree(os.path.dirname(base), sides[side])

        stage_inject(m, sides["inject"])
        text = inject_script(pbe)
        missing = staged_missing(text, sides["inject"])
        if missing:
            print(f"❌ الحقنُ يشترط ملفّاتٍ لم تُجهَّز فيتخطّاها صامتًا: {missing}", file=sys.stderr)
            return 2
        script = os.path.join(sides["inject"], "inject.sh")
        with open(script, "w", encoding="utf-8", newline="\n") as f:
            f.write(text)
        env = dict(os.environ, MIHRAB_TEST_PY=sys.executable.replace("\\", "/"), PYTHONDONTWRITEBYTECODE="1")
        env.pop("MIHRAB_ARABIC_FONT", None)
        env.pop("MIHRAB_URLS_LIB", None)
        # المرقِّعاتُ في البناء نسخٌ بجوار الشجرة لا تجد build/lib بجوارها، فيدلّها عليه build.sh — والمنفِّذ
        # يشغّلها من مكانها في المستودع فلا يحتاجه.
        env_inject = dict(env, MIHRAB_URLS_LIB=os.path.join(ROOT, "build", "lib"))
        print("═══ أ — كتلة الحقن ═══", flush=True)
        ra = subprocess.run([bash, script.replace("\\", "/")], env=env_inject).returncode
        print("═══ ب — المنفِّذ ═══", flush=True)
        rb = subprocess.run([sys.executable, "-B", os.path.join(ROOT, "patches", "apply.py"), "--mode", "build",
                             "--tree", os.path.join(sides["executor"], "vscode")], env=env).returncode
        if ra or rb:
            print(f"❌ فشل أحدُ الطريقين: الحقن {ra} · المنفِّذ {rb}", file=sys.stderr)
            return 1

        fa = tree_files(os.path.join(sides["inject"], "vscode"))
        fb = tree_files(os.path.join(sides["executor"], "vscode"))
        diff = sorted(k for k in set(fa) | set(fb) if fa.get(k) != fb.get(k))
        changed = sorted(k for k in set(fa) | set(before) if fa.get(k) != before.get(k))
        print(f"═══ ملفّاتٌ غيّرها الحقن: {len(changed)} · ملفّاتٌ في الشجرة: {len(fa)} ═══")
        if diff:
            for k in diff:
                print(f"   ❌ {k}: الحقن {len(fa.get(k, b''))} بايت · المنفِّذ {len(fb.get(k, b''))} بايت")
            print(f"❌ {len(diff)} ملفًّا يختلف بين الطريقين")
            return 1
        if not changed:
            print("❌ لم يغيّر الحقنُ شيئًا — المقارنةُ عمياء")
            return 1
        # نسخةُ xterm من شجرةٍ زامنها `dev_sync` مرقَّعةٌ سلفًا، فيتخطّاها المرقِّعُ في الطريقين ولا تُقاس خطوتُه.
        if not any(k.startswith("node_modules/@xterm/xterm/") for k in changed):
            print("❌ لم يتغيّر xterm — النسخةُ المعطاة مرقَّعةٌ سلفًا. خذ نسخةً نظيفةً بالإصدار نفسه:\n"
                  "   npm pack @xterm/xterm@<الإصدار> ثمّ فكّها، ومرّر --xterm <المجلّد>/package")
            return 1
        print(f"✅ متطابقان بايتًا ببايت: {len(changed)} ملفًّا غيّره الطريقان، و{len(fa)} ملفًّا في الشجرة")
        return 0
    finally:
        if a.keep:
            print(f"المجلّدُ المؤقّت: {tmp}")
        else:
            _rmtree(tmp)


if __name__ == "__main__":
    sys.exit(main())
