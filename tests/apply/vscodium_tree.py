# -*- coding: utf-8 -*-
"""شجرةُ VSCodium لملفّات الخطّة: المنبعُ النظيف **بعد رُقَع VSCodium** — ما يرقّعه البناءُ فعلًا.

البناءُ لا يرى VS Code النقيَّ قطّ: `prepare_vscode.sh` يطبّق رُقَعَ VSCodium على الشجرة، ثمّ تأتي خطّتُنا
(‏`APPLY_STEPS`) فوقها. وكان L1 يقيس الخطّةَ على VS Code النقيّ وحدَه، فخفي عنه أمران:
  • رقعةٌ من VSCodium تغيّر سطرًا نرقّعه — فيخضرّ L1 وينكسر البناءُ بعد ساعة.
  • ولا يقدر على رقعةٍ تمسّ شيفرةً **كتبها VSCodium** (المحدِّثُ كلُّه من رقعتَيه 11 و12) — لا مِرساةَ لها في النقيّ.

فهذه الوحدةُ تعيد ما يفعله `prepare_vscode.sh` (‏`.upstream/prepare_vscode.sh` و`utils.sh`) على ملفّات الخطّة وحدَها،
وبترتيبه نفسِه، لكلّ نظامٍ يُبنى عليه (رُقَعُ `patches/<نظام>/` تمسّ ملفّاتٍ نرقّعها، فالشجرةُ ليست واحدة):
  1) ‏`patches/*.json` (أفعالُ الحذف)  2) ‏`patches/*.patch`  3) ‏`patches/<نظام>/*.patch`  4) ‏`patches/user/*.patch`.
وما لا يبلغه بناءُ محراب لا يُطبَّق: ‏`insider/` (نبني stable) و`00-update-disable.patch.yet` (لا نضبط DISABLE_UPDATE).

والعناصرُ النائبة (`!!APP_NAME!!`…) تُستبدَل بقيم بناء محراب: `GH_REPO_PATH` من `repo` في urls.json، و`ORG_NAME`
من سطر تصديره في build/build.sh، والباقي افتراضُ `dev/build.sh` الذي لا نغيّره. والقيمُ لا تمسّ إلّا سطورًا تحملها،
فقيمةٌ خاطئةٌ هنا تُظهر فرقًا في سطرٍ لا يُقاس عليه — لكنّها تُقرأ من مصدرها لا تُكتب ثانيةً.

المصدران:
  • محلّيًّا: الرُّقَعُ من `.upstream` عند HEAD (‏`git show`، لا شجرةُ العمل) — كما يُقرأ المنبعُ النقيّ.
  • في CI (بلا `.upstream`): ما سجّله `refresh_snapshot.py` في `snapshot/vscodium/` — لكلّ نظامٍ فرقٌ موحَّدٌ واحد
    (ما تغيّره رُقَعُ VSCodium في ملفّات الخطّة وحدَها، يُقرأ في المراجعة) وفهرسٌ بالملفّات المحذوفة والمشمولة.
"""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile

# رسائلُه عربيّةٌ يطبعها قارئوه (‏L1 وrefresh_snapshot): لا UnicodeEncodeError على طرفيّة ويندوز [ENC-01].
for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

OSES = ("windows", "linux", "osx")


class VscodiumTreeError(Exception):
    pass


def _git_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, LC_ALL="C")
    return env


def placeholders(root):
    """قيمُ `!!X!!` كما يضبطها بناءُ محراب (‏utils.sh بعد build/build.sh وdev/build.sh)."""
    with open(os.path.join(root, "urls.json"), encoding="utf-8") as f:
        repo = json.load(f)["repo"]
    m = re.match(r"https://github\.com/([^/]+/[^/]+?)/?$", repo)
    if not m:
        raise VscodiumTreeError(f"repo في urls.json ليس مستودعًا على GitHub: {repo}")
    with open(os.path.join(root, "build", "build.sh"), encoding="utf-8") as f:
        org = re.findall(r'^export ORG_NAME="([^"]+)"', f.read(), re.M)
    if len(org) != 1:
        raise VscodiumTreeError(f"سطرُ `export ORG_NAME=` في build/build.sh ليس واحدًا ({len(org)})")
    with open(os.path.join(root, "upstream.json"), encoding="utf-8") as f:
        tag = json.load(f)["vscodium"]["tag"]
    app = "VSCodium"
    binary = "codium"
    return {
        "APP_NAME": app, "APP_NAME_LC": app.lower(), "ASSETS_REPOSITORY": "VSCodium/vscodium",
        "BINARY_NAME": binary, "GH_REPO_PATH": m.group(1), "GLOBAL_DIRNAME": app.lower(),
        "ORG_NAME": org[0], "RELEASE_VERSION": tag, "TUNNEL_APP_NAME": f"{binary}-tunnel",
    }


def _ls(upstream, sub):
    r = subprocess.run(["git", "-C", upstream, "ls-tree", "--name-only", "HEAD", sub + "/"],
                       capture_output=True, env=_git_env())
    if r.returncode != 0:
        raise VscodiumTreeError(f"تعذّر سردُ {sub} في .upstream: {r.stderr.decode('utf-8', 'replace')[:200]}")
    return sorted(r.stdout.decode("utf-8").split())


def _show(upstream, rel):
    r = subprocess.run(["git", "-C", upstream, "show", f"HEAD:{rel}"], capture_output=True, env=_git_env())
    if r.returncode != 0:
        raise VscodiumTreeError(f"تعذّر قراءةُ {rel} من .upstream")
    return r.stdout.decode("utf-8")


def steps(upstream, os_name):
    """[(النوع، المسار)] بترتيب prepare_vscode.sh — النوعُ json أو patch."""
    top = _ls(upstream, "patches")
    out = [("json", p) for p in top if p.endswith(".json")]
    out += [("patch", p) for p in top if p.endswith(".patch")]
    out += [("patch", p) for p in _ls(upstream, f"patches/{os_name}") if p.endswith(".patch")]
    out += [("patch", p) for p in _ls(upstream, "patches/user") if p.endswith(".patch")]
    return out


def touched(patch_text):
    """الملفّاتُ التي يمسّها diff (‏`--- a/` و`+++ b/`، بلا /dev/null)."""
    files = []
    for line in patch_text.splitlines():
        if line.startswith(("--- a/", "+++ b/")):
            rel = line[6:].strip()
            if rel not in files:
                files.append(rel)
    return files


def build_from_upstream(upstream, root, files, pristine, os_name):
    """{rel: محتوى بعد رُقَع VSCodium، أو None إن حذفته} لملفّات `files`.

    `pristine(rel)` يعيد المحتوى النقيّ أو None. ونهاياتُ الأسطر LF (كالنقيّ: `git show` لا يمرّ بـsmudge).
    """
    subs = placeholders(root)
    tmp = tempfile.mkdtemp(prefix="mihrab_vscodium_")
    try:
        present = set()
        for rel in files:
            c = pristine(rel)
            if c is None:
                continue
            dst = os.path.join(tmp, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "w", encoding="utf-8", newline="") as f:
                f.write(c)
            present.add(rel)
        removed = set()
        wanted = set(files)
        for kind, path in steps(upstream, os_name):
            text = _show(upstream, path)
            if kind == "json":
                for entry in json.loads(text):
                    if entry.get("action") != "remove":
                        continue
                    for p in entry.get("paths", []):
                        p = p.rstrip("\r")
                        for rel in list(present):
                            if rel == p or rel.startswith(p.rstrip("/") + "/"):
                                os.remove(os.path.join(tmp, *rel.split("/")))
                                present.discard(rel)
                                removed.add(rel)
                continue
            # ‏ما في الشجرة وحدَه: ملفٌّ لا نقيَّ له يقول عنه L1 «بلا مصدرٍ نظيف»، لا خطأَ تطبيقٍ يُخفي السبب.
            hit = [rel for rel in touched(text) if rel in wanted and rel in present]
            if not hit:
                continue
            for k, v in subs.items():
                text = text.replace(f"!!{k}!!", v)
            pf = os.path.join(tmp, ".vscodium-step.patch")
            with open(pf, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            r = subprocess.run(["git", "apply", "--ignore-whitespace"] + [f"--include={h}" for h in hit] + [pf],
                               cwd=tmp, capture_output=True, env=_git_env())
            os.remove(pf)
            if r.returncode != 0:
                raise VscodiumTreeError(
                    f"رقعةُ VSCodium {path} لا تنطبق على المنبع النقيّ ({os_name}) — المنبعُ والوسمُ المثبَّت "
                    f"لا يتوافقان:\n       {r.stderr.decode('utf-8', 'replace').strip()[:400]}")
            for rel in hit:
                if os.path.isfile(os.path.join(tmp, *rel.split("/"))):
                    present.add(rel)
                    removed.discard(rel)
                else:
                    present.discard(rel)
                    removed.add(rel)
        out = {}
        for rel in files:
            if rel in present:
                with open(os.path.join(tmp, *rel.split("/")), encoding="utf-8", newline="") as f:
                    out[rel] = f.read().replace("\r\n", "\n")
            else:
                out[rel] = None
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ── اللقطة: فرقٌ موحَّدٌ لكلّ نظام + فهرس ─────────────────────────────────────

def snapshot_paths(snapshot_dir):
    base = os.path.join(snapshot_dir, "vscodium")
    return base, os.path.join(base, "INDEX.json")


def write_snapshot(snapshot_dir, files, pristine, trees):
    """يكتب snapshot/vscodium/<نظام>.patch (فرقُ VSCodium على ملفّات الخطّة) وINDEX.json."""
    base, index_path = snapshot_paths(snapshot_dir)
    if os.path.isdir(base):
        shutil.rmtree(base)
    os.makedirs(base)
    index = {"files": sorted(files), "removed": {}}
    for os_name in OSES:
        tree = trees[os_name]
        chunks = []
        for rel in sorted(files):
            a, b = pristine(rel), tree[rel]
            if a == b:
                continue
            if a is None:
                # ملفٌّ يُنشئه VSCodium ونرقّعه: لا يقع اليوم، وفرقُ «من فارغ» لا ينطبق على ملفٍّ غائب.
                raise VscodiumTreeError(f"{rel} يُنشئه VSCodium ({os_name}) — اللقطةُ لا تحمل ملفًّا جديدًا بعد")
            if b is None:
                continue          # الحذفُ في الفهرس لا في الفرق
            chunks.append(_diff(rel, a, b))
        index["removed"][os_name] = sorted(r for r in files if tree[r] is None and pristine(r) is not None)
        with open(os.path.join(base, f"{os_name}.patch"), "w", encoding="utf-8", newline="") as f:
            f.write("".join(chunks))
    with open(index_path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(index, f, ensure_ascii=False, indent=1)
        f.write("\n")


def _diff(rel, a, b):
    tmp = tempfile.mkdtemp(prefix="mihrab_vscodium_diff_")
    try:
        pa, pb = os.path.join(tmp, "a"), os.path.join(tmp, "b")
        for p, c in ((pa, a), (pb, b)):
            with open(p, "w", encoding="utf-8", newline="") as f:
                f.write(c)
        args = ["git", "diff", "--no-index", "--no-color", "--no-ext-diff", "-U3", "--"]
        r = subprocess.run(args + ["a", "b"], cwd=tmp, capture_output=True, env=_git_env())
        if r.returncode not in (0, 1):
            raise VscodiumTreeError(f"تعذّر فرقُ {rel}: {r.stderr.decode('utf-8', 'replace')[:200]}")
        text = r.stdout.decode("utf-8")
        text = re.sub(r"^diff --git a/a b/b$", f"diff --git a/{rel} b/{rel}", text, count=1, flags=re.M)
        text = re.sub(r"^--- a/a$", f"--- a/{rel}", text, count=1, flags=re.M)
        text = re.sub(r"^\+\+\+ b/b$", f"+++ b/{rel}", text, count=1, flags=re.M)
        return text
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def build_from_snapshot(snapshot_dir, files, pristine, os_name):
    """كـbuild_from_upstream لكن من اللقطة. ملفٌّ خارج الفهرس ⇒ VscodiumTreeError (حدِّث اللقطة)."""
    base, index_path = snapshot_paths(snapshot_dir)
    if not os.path.isfile(index_path):
        raise VscodiumTreeError("لا snapshot/vscodium/INDEX.json — شغّل: python tests/apply/refresh_snapshot.py")
    with open(index_path, encoding="utf-8") as f:
        index = json.load(f)
    known = set(index["files"])
    missing = [rel for rel in files if rel not in known]
    if missing:
        raise VscodiumTreeError("ملفّاتٌ في الخطّة لم تُسجَّل في لقطة VSCodium: " + " · ".join(missing[:5])
                                + " — شغّل: python tests/apply/refresh_snapshot.py")
    removed = set(index["removed"].get(os_name, []))
    with open(os.path.join(base, f"{os_name}.patch"), encoding="utf-8", newline="") as f:
        text = f.read()
    tmp = tempfile.mkdtemp(prefix="mihrab_vscodium_snap_")
    try:
        present = set()
        for rel in files:
            c = pristine(rel)
            if c is None:
                continue
            present.add(rel)
            dst = os.path.join(tmp, *rel.split("/"))
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            with open(dst, "w", encoding="utf-8", newline="") as f:
                f.write(c)
        hit = [rel for rel in touched(text) if rel in present]
        if hit:
            pf = os.path.join(tmp, ".vscodium-snapshot.patch")
            with open(pf, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            r = subprocess.run(["git", "apply"] + [f"--include={h}" for h in hit] + [pf],
                               cwd=tmp, capture_output=True, env=_git_env())
            os.remove(pf)
            if r.returncode != 0:
                raise VscodiumTreeError(f"فرقُ لقطة VSCodium ({os_name}) لا ينطبق على اللقطة النقيّة:\n       "
                                        + r.stderr.decode("utf-8", "replace").strip()[:300])
        out = {}
        for rel in files:
            p = os.path.join(tmp, *rel.split("/"))
            if rel in removed or not os.path.isfile(p):
                out[rel] = None
            else:
                with open(p, encoding="utf-8", newline="") as f:
                    out[rel] = f.read().replace("\r\n", "\n")
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
