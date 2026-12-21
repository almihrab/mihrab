# -*- coding: utf-8 -*-
"""شجرةُ VSCodium: VS Code النقيّ بعد ما يفعله `prepare_vscode.sh` به، بلا رُقَع محراب — ما يرقّعه البناءُ فعلًا.

البناءُ لا يرى VS Code النقيَّ قطّ: `prepare_vscode.sh` يعدّل الشجرة، ثمّ تأتي خطّتُنا (‏`APPLY_STEPS`) فوقها. وكان L1
يقيس الخطّةَ على النقيّ وحدَه، فخفي عنه أمران:
  • تعديلٌ من VSCodium في سطرٍ نرقّعه — فيخضرّ L1 وينكسر البناءُ بعد ساعة.
  • ورقعةٌ تمسّ شيفرةً **كتبها VSCodium** (المحدِّثُ مثلًا: رقعتاه 11 و12) — لا مِرساةَ لها في النقيّ.

وما يفعله `prepare_vscode.sh` بالشجرة أربعةُ أشياء، تُعاد هنا بترتيبه، لكلّ نظامٍ يُبنى عليه (رُقَعُ `patches/<نظام>/`
وأسطرُ `sed` المشروطةُ بالنظام تمسّ ملفّاتٍ نرقّعها، فالشجرةُ ليست واحدة):
  1) النسخ قبل كلّ شيء: ‏`src/stable/*` فوق الشجرة، و`LICENSE` إلى `LICENSE.txt`.
  2) الرُّقَع: ‏`patches/*.json` (أفعالُ الحذف) ثمّ `patches/*.patch` ثمّ `patches/<نظام>/*.patch` ثمّ `patches/user/*.patch`،
     بلا `insider/` (نبني stable) ولا `00-update-disable.patch.yet` (لا نضبط DISABLE_UPDATE).
  3) أسطرُ `replace` (‏`sed -E`) و`sed -i` (‏BRE) التي تلي الرُّقَع — **تُقرأ من السكربت نفسِه** بشروطها (‏OS_NAME وVSCODE_QUALITY)،
     لا تُنسَخ إلى هنا: سطرٌ جديدٌ يُضيفه VSCodium يبلغ القياسَ بلا تعديل.
  4) ‏`undo_telemetry.sh`: عناوينُ ‎*.data.microsoft.com‎ إلى ‎0.0.0.0‎ في كلّ ملفّ.
**وما لا يُحاكى يُفشِل بصوت**: سطرٌ في `prepare_vscode.sh` يذكر ملفًّا نقيسه ولا تعرف هذه الوحدةُ إعادتَه (شرطٌ غيرُ
معروف، أمرٌ غيرُ `replace`/`sed -i`/النسخ كـ`setpath` على JSON، استبدالٌ فيه متغيّرُ صَدَفة، هدفٌ بنمطٍ أو متغيّر)، أو رقعةُ تحزيمٍ (‏`patches/<نظام>/<مجلّد>/`) تمسّه، أو تغيّرَ سطرا
`undo_telemetry.sh` — كلُّها `VscodiumTreeError`. فالقياسُ إمّا أمين وإمّا أحمر.

والعناصرُ النائبة (`!!APP_NAME!!`…) تُستبدَل بقيم بناء محراب: `GH_REPO_PATH` من `repo` في urls.json، و`ORG_NAME` من سطر
تصديره في build/build.sh، و`APP_NAME`/`BINARY_NAME`/`ASSETS_REPOSITORY` افتراضُ `dev/build.sh` الذي لا نغيّره. أمّا
`RELEASE_VERSION` فيتغيّر مع كلّ إيداع (‏build.sh: ختمُ ساعة الإيداع [VER-01]) فيوضع مكانَه حارسٌ لا يشبه رقمًا: مرقِّعٌ
يرسو على الرقم يحمرّ هنا كما سيحمرّ في البناء التالي.

المصدران:
  • محلّيًّا: من `.upstream` عند HEAD (‏`git show`، لا شجرةُ العمل) — ويُرفض `.upstream` على غير الإيداع المثبَّت.
  • في CI (بلا `.upstream`): ما سجّله `refresh_snapshot.py` في `snapshot/vscodium/` — لكلّ نظامٍ فرقٌ موحَّدٌ واحد
    (يُقرأ في المراجعة) وفهرسٌ بالملفّات والمحذوف وإيداعِ VSCodium والقيمِ النائبة التي بُنيت بها.

وللمساهم: ‏`python tests/apply/vscodium_tree.py --materialize <شوكة vscode> --os windows` يطبّق ما سبق كلَّه على
شوكة vscode نظيفةٍ على العقدة المثبَّتة — الشجرةُ نفسُها التي يقيس عليها L1 — لتولّد رقعةً على شيفرة VSCodium.
"""
import fnmatch
import glob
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
RELEASE_VERSION_SENTINEL = "MIHRAB_RELEASE_VERSION_UNSET"
EXTEND = (" — وسِّع المحاكاةَ في tests/apply/vscodium_tree.py، ثمّ `python tests/apply/refresh_snapshot.py` "
          "و`python tests/apply/check_anchors.py`")
_ENV_KNOWN = ("OS_NAME", "VSCODE_QUALITY")


class VscodiumTreeError(Exception):
    pass


def _git_env():
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, LC_ALL="C")
    return env


def _json(root, name):
    with open(os.path.join(root, name), encoding="utf-8") as f:
        return json.load(f)


def pinned_commit(root):
    try:
        return _json(root, "upstream.json")["vscodium"]["commit"]
    except (OSError, ValueError, KeyError):
        raise VscodiumTreeError("لا vscodium.commit في upstream.json — لا يُعرَف على أيّ إيداعٍ يُبنى: "
                                "أضِفه كما يصفه `_commitNote` فيه")


def placeholders(root):
    """قيمُ `!!X!!` كما يضبطها بناءُ محراب (‏utils.sh بعد build/build.sh وdev/build.sh)."""
    repo = _json(root, "urls.json")["repo"]
    m = re.match(r"https://github\.com/([^/]+/[^/]+?)/?$", repo)
    if not m:
        raise VscodiumTreeError(f"repo في urls.json ليس مستودعًا على GitHub: {repo}")
    with open(os.path.join(root, "build", "build.sh"), encoding="utf-8") as f:
        org = re.findall(r'^export ORG_NAME="([^"]+)"', f.read(), re.M)
    if len(org) != 1:
        raise VscodiumTreeError(f"سطرُ `export ORG_NAME=` في build/build.sh ليس واحدًا ({len(org)})")
    app = "VSCodium"
    binary = "codium"
    return {
        "APP_NAME": app, "APP_NAME_LC": app.lower(), "ASSETS_REPOSITORY": "VSCodium/vscodium",
        "BINARY_NAME": binary, "GH_REPO_PATH": m.group(1), "GLOBAL_DIRNAME": app.lower(),
        "ORG_NAME": org[0], "RELEASE_VERSION": RELEASE_VERSION_SENTINEL, "TUNNEL_APP_NAME": f"{binary}-tunnel",
    }


# ── قراءةُ مستودع VSCodium عند HEAD ──────────────────────────────────────────

class Upstream:
    """مستودعُ VSCodium (‏`.upstream`) عند HEAD — ويُرفض إن لم يكن على الإيداع المثبَّت."""

    def __init__(self, path, root):
        self.path = path
        self._cache = {}        # HEAD لا يتغيّر في التشغيل: كلُّ ملفٍّ يُقرأ مرّة
        r = subprocess.run(["git", "-C", path, "rev-parse", "HEAD"], capture_output=True, env=_git_env())
        if r.returncode != 0:
            raise VscodiumTreeError(f"{path} ليس مستودعَ git لـVSCodium — حضِّره: `./build/prepare.sh` "
                                    "(أو `build\\prepare.ps1`)، أو مرِّر `--upstream <مجلّد>`")
        self.commit = r.stdout.decode().strip()
        want = pinned_commit(root)
        if self.commit != want:
            raise VscodiumTreeError(f"‏.upstream على {self.commit[:12]} لا على الإيداع المثبَّت {want[:12]} (upstream.json) — "
                                    "فرُقَعُه غيرُ ما يُبنى. حضِّره من جديد: `./build/prepare.sh` (أو `build\\prepare.ps1`)، "
                                    "أو حدِّث upstream.json في طلبِ ترقية")

    def ls(self, sub, recursive=False):
        args = ["git", "-C", self.path, "ls-tree", "--name-only"] + (["-r"] if recursive else []) + ["HEAD", sub + "/"]
        r = subprocess.run(args, capture_output=True, env=_git_env())
        if r.returncode != 0:
            raise VscodiumTreeError(f"تعذّر سردُ {sub} في .upstream: {r.stderr.decode('utf-8', 'replace')[:200]}")
        return sorted(r.stdout.decode("utf-8").splitlines())

    def show_bytes(self, rel):
        if rel in self._cache:
            return self._cache[rel]
        r = subprocess.run(["git", "-C", self.path, "show", f"HEAD:{rel}"], capture_output=True, env=_git_env())
        if r.returncode != 0:
            raise VscodiumTreeError(f"تعذّر قراءةُ {rel} من .upstream")
        self._cache[rel] = r.stdout
        return r.stdout

    def show(self, rel):
        return self.show_bytes(rel).decode("utf-8")


def steps(up, os_name):
    """[(النوع، المسار)] بترتيب prepare_vscode.sh (بلا ‎.yet‎ وinsider: لا نبنيهما) — النوعُ json أو patch."""
    top = up.ls("patches")
    out = [("json", p) for p in top if p.endswith(".json")]
    out += [("patch", p) for p in top if p.endswith(".patch")]
    out += [("patch", p) for p in up.ls(f"patches/{os_name}") if p.endswith(".patch")]
    out += [("patch", p) for p in up.ls("patches/user") if p.endswith(".patch")]
    return out


def touched(patch_text):
    """الملفّاتُ التي يمسّها diff (‏`--- a/` و`+++ b/`، بلا /dev/null؛ و`rename/copy from/to` لنقلٍ بلا تعديل)."""
    files = []
    for line in patch_text.splitlines():
        m = re.match(r"(?:--- a/|\+\+\+ b/|(?:rename|copy) (?:from|to) )(.+)", line)
        if m:
            rel = m.group(1).strip()
            if rel not in files:
                files.append(rel)
    return files


def added_with(patch_text, needle):
    """{ملفّ: عددُ الأسطر المضافة (‏`+`) التي فيها `needle`} في diff: ما تُدخله الرقعةُ لا ما تمرّ به سياقًا [NET-SETTINGS]."""
    out, rel = {}, None
    for line in patch_text.replace("\r\n", "\n").split("\n"):
        if line.startswith("+++ "):
            rel = line[6:].strip() if line.startswith("+++ b/") else None
        elif line.startswith("+") and rel and needle in line:
            out[rel] = out.get(rel, 0) + 1
    return out


ONLINE_TAG = "usesOnlineServices"
ONLINE_INVENTORY = "online_tags.json"


def parse_grep_counts(stdout):
    """{ملفّ: عدد} من خرج ‎`git grep -c <نمط> HEAD -- …`‎ (‏`HEAD:المسار:العدد`؛ والمسارُ قد يحمل «:»)."""
    counts = {}
    for line in stdout.splitlines():
        if line.strip():
            rel, n = line.split(":", 1)[1].rsplit(":", 1)
            counts[rel] = int(n)
    return counts


def online_inventory(vscode_dir, vscodium_dir):
    """جردُ الوسم usesOnlineServices [NET-SETTINGS]: ‏`vscode` {ملفّ: عددُ أسطره} في src وextensions من VS Code عند HEAD،
    و`vscodium_added` {ملفّ: [رُقَعُ VSCodium التي تُدخل فيه سطرًا يحمله]}. يكتبه refresh_snapshot في اللقطة فيقيسه L0 في
    CI، ويعيد L1 حسابَه بمنبعٍ محضَّر ليقول إن قدُم. لا يرى وسمًا يُدخله سطرُ sed في سكربتات VSCodium أو مرقِّعٌ في build/.
    يرفع VscodiumTreeError إن لم يُقرأ المنبع."""
    out = subprocess.run(["git", "-c", "core.quotePath=false", "-C", vscode_dir, "grep", "-c", ONLINE_TAG, "HEAD", "--",
                          "src", "extensions"], capture_output=True)
    if out.returncode not in (0, 1):
        raise VscodiumTreeError("git grep على المنبع فشل: " + out.stderr.decode("utf-8", "replace")[:200])
    head = subprocess.run(["git", "-C", vscode_dir, "rev-parse", "HEAD"], capture_output=True)
    added = {}
    base = os.path.join(vscodium_dir, "patches")
    # ‏بالمسار النسبيّ بـ«/» لا المطلق: ترتيبُ الفاصل يختلف بين ويندوز وغيره، فيبدو الجردُ قديمًا وليس كذلك.
    names = sorted(os.path.relpath(p, base).replace(os.sep, "/")
                   for p in glob.glob(os.path.join(base, "**", "*.patch"), recursive=True))
    for name in names:
        with open(os.path.join(base, *name.split("/")), encoding="utf-8", errors="replace", newline="") as f:
            for rel in added_with(f.read(), ONLINE_TAG):
                added.setdefault(rel, []).append(name)
    return {"vscode": parse_grep_counts(out.stdout.decode("utf-8", "replace")), "vscodium_added": added,
            "vscode_commit": head.stdout.decode("ascii", "replace").strip()}


def online_tag_errors(inventory, settings, mentions):
    """أخطاءُ الجرد أمام ‏M.ONLINE_SETTINGS وM.ONLINE_TAG_MENTIONS: ملفٌّ يحمل الوسم (في المنبع أو تُدخله رقعةُ VSCodium)
    وليس في الجدولين، أو ملفٌّ في الجدولين لا يحمله في أيٍّ منهما، أو عددُ أسطرٍ تغيّر في ملفّات ONLINE_TAG_MENTIONS.
    فالجدولُ يحكم ما يقرؤه L0، وهذا يحكم الجدول: إعدادٌ يتّصل في ملفٍّ جديدٍ لا يدخل صامتًا."""
    counts, added = inventory.get("vscode") or {}, inventory.get("vscodium_added") or {}
    errs = []
    if not counts:
        errs.append("الجردُ بلا ملفٍّ واحدٍ يحمل الوسم — يقيس الهواء")
    known = set(settings) | set(mentions)
    new = sorted(r for r in counts if r not in known)
    if new:
        errs.append("ملفّاتٌ جديدةٌ في المنبع تحمل الوسم: " + "، ".join(f"{r} ({counts[r]})" for r in new)
                    + " — إعدادٌ يتّصل؟ أضِفه إلى M.ONLINE_SETTINGS ثمّ إلى network.json أو _ACCOUNTED، أو اسمٌ لا إعداد "
                    "فإلى M.ONLINE_TAG_MENTIONS")
    new = sorted(r for r in added if r not in known)
    if new:
        errs.append("رُقَعُ VSCodium تُدخل الوسمَ في ملفّاتٍ ليست في الجدولين: "
                    + "، ".join(f"{r} ({'، '.join(added[r])})" for r in new))
    gone = sorted(r for r in known if r not in counts and r not in added)
    if gone:
        errs.append("ملفّاتٌ في الجدولين فقدت الوسمَ أو زالت: " + "، ".join(gone))
    errs += [f"{r}: الوسمُ في {counts[r]} سطرًا لا {n} (‏M.ONLINE_TAG_MENTIONS)"
             for r, n in sorted(mentions.items()) if r in counts and counts[r] != n]
    return errs


def online_tag_selftest():
    """[رسالةُ خطأ] إن لم يعضّ حكمُ الجرد أو محلِّلُ git grep على عيّناتهما؛ وإلّا []. يشغّله L0 وL1."""
    st, sm = {"a.ts": (("'x'", "x"),), "v.ts": (("'y'", "y"),)}, {"m.ts": 2}
    ok = {"vscode": {"a.ts": 3, "m.ts": 2}, "vscodium_added": {"v.ts": ["p.patch"]}}
    bad = []
    for label, inv, frag in (
            ("ملفٌّ جديد", {**ok, "vscode": {**ok["vscode"], "new.ts": 1}}, "new.ts (1)"),
            ("رقعةُ VSCodium في ملفٍّ جديد", {**ok, "vscodium_added": {"w.ts": ["q.patch"]}}, "w.ts (q.patch)"),
            ("ملفٌّ فقد الوسم", {**ok, "vscode": {"m.ts": 2}}, "فقدت الوسمَ أو زالت: a.ts"),
            ("ذِكرٌ تغيّر عددُه", {**ok, "vscode": {"a.ts": 1, "m.ts": 3}}, "m.ts: الوسمُ في 3 سطرًا لا 2"),
            ("جردٌ فارغ", {"vscode": {}, "vscodium_added": {}}, "يقيس الهواء")):
        if not any(frag in e for e in online_tag_errors(inv, st, sm)):
            bad.append(f"online_tag_errors لا يعضّ على «{label}»")
    if online_tag_errors(ok, st, sm):
        bad.append("online_tag_errors يرفض جردًا سليمًا")
    got = parse_grep_counts("HEAD:src/a.ts:2\nHEAD:extensions/b:c/package.json:1\n")
    if got != {"src/a.ts": 2, "extensions/b:c/package.json": 1}:
        bad.append(f"parse_grep_counts يخطئ ({got})")
    return bad


# ‏[THM-01c] شريطا السطر في المنبع: زخرفةٌ صنفُها rangeHighlight أو findScope تُرسَم على السطر كلّه (‏isWholeLine) تحت
# الزخارف العاديّة كلّها، وعلى ذلك يرتّبها حارسُ L0 (‏lint_checks/extensions/mihrab_themes/gen_themes.py). والافتراضُ
# ‏isWholeLine: false (‏textModel.ts)، فموضعٌ جديدٌ بلا علَمٍ يُرسَم فوق التحديد لا تحته — والعقدُ بالصنف لا بالمواضع.
RANGE_CLASSES = ("rangeHighlight", "findScope")
RANGE_INVENTORY = "range_classes.json"
# الاستثناءُ الوحيدُ بالاسم: ‏RangeHighlightDecorations._RANGE_HIGHLIGHT في codeeditor.ts، لا يأخذه إلّا مستدعٍ لـ
# ‏highlightRange يمرّر isWholeLine (ولا مستدعيَ يفعل — ‏`highlight_range_whole`).
RANGE_NOT_WHOLE = {("src/vs/workbench/browser/codeeditor.ts", "codeeditor-range-highlight")}
_RANGE_TOKEN = re.compile(r"(?<![\w.-])(%s)(?![\w-])" % "|".join(RANGE_CLASSES))


def _ts_mask(text):
    """‏(نصٌّ مقنَّع، [(بداية، نهاية، محتوى)]): التعليقاتُ ومحتوى السلاسل (‏' " `) مسافاتٌ بالطول نفسه فتبقى المواضع، ولا يرى
    عدُّ الأقواس ولا البحثُ عن المفاتيح ما فيها؛ والسلاسلُ الحرفيّةُ بمحتواها. القالبُ يُقنَّع كلُّه مع ‏`${…}`، وتعبيرُ
    ‏regex لا يُميَّز — يكفي ملفّاتِ المنبع التي يُقرأ فيها كائنُ خيارات."""
    out, lits, i, n = list(text), [], 0, len(text)
    while i < n:
        c = text[i]
        if text.startswith("//", i):
            j = text.find("\n", i)
            j = n if j < 0 else j
        elif text.startswith("/*", i):
            j = text.find("*/", i + 2)
            j = n if j < 0 else j + 2
        elif c in "'\"`":
            j = i + 1
            while j < n and text[j] != c and (c == "`" or text[j] != "\n"):
                j += 2 if text[j] == "\\" else 1
            lits.append((i + 1, j, text[i + 1:j]))
            for k in range(i + 1, min(j, n)):
                if out[k] != "\n":
                    out[k] = " "
            i = j + 1
            continue
        else:
            i += 1
            continue
        for k in range(i, j):
            if out[k] != "\n":
                out[k] = " "
        i = j
    return "".join(out), lits


def _enclosing_braces(masked, i):
    """‏(بداية، نهاية) أقربِ كائنٍ ‏{…} يحيط بالموضع ‏i في النصّ المقنَّع (فلا قوسَ من سلسلةٍ أو تعليق)، أو None."""
    depth, start = 0, None
    for j in range(i, -1, -1):
        if masked[j] == "}":
            depth += 1
        elif masked[j] == "{":
            if depth == 0:
                start = j
                break
            depth -= 1
    if start is None:
        return None
    depth = 0
    for j in range(start, len(masked)):
        if masked[j] == "{":
            depth += 1
        elif masked[j] == "}":
            depth -= 1
            if depth == 0:
                return start, j + 1
    return None


def _top_level(masked, span):
    """النصُّ المقنَّع للكائن ‏span بعمقه الأوّل وحده: ما في كائنٍ أو مصفوفةٍ أو استدعاءٍ متداخلٍ مسافات."""
    a, b = span
    out, depth = [], 0
    for ch in masked[a + 1:b - 1]:
        if ch in "{[(":
            depth += 1
        out.append(ch if depth == 0 or ch == "\n" else " ")
        if ch in "}])":
            depth -= 1
    return "".join(out), a + 1


def range_sites(text):
    """‏(مواضع، ذكرٌ لا يُقرأ) لنصّ ملفّ TS. المواضعُ ‏[(الصنف، الوصف أو None، كاملُ السطر؟، فيه zIndex؟)] لكلّ ‏`className: '<صنف>'`
    (أيُّ علامة اقتباس) صنفُه من ‏RANGE_CLASSES وحده، والحقولُ من العمق الأوّل للكائن نفسه لا من تعليقٍ ولا كائنٍ داخله. و«ذكرٌ لا
    يُقرأ» كلُّ سلسلةٍ حرفيّةٍ أخرى فيها الصنفُ كلمةً (صنفان معًا، ثابتٌ يُمرَّر، ‏`className,` مختصرًا…) — يحمرّ ولا يمرّ صامتًا.
    والتعليقُ لا يُحسب، ولا مفتاحُ ‏`localize(`. وكائنٌ لا يُقرأ (بلا أقواس) يُعَدّ غيرَ كامل."""
    masked, lits = _ts_mask(text)
    sites, other, site_at = [], [], set()
    for a, b, content in lits:
        toks = [m.group(1) for m in _RANGE_TOKEN.finditer(content)]
        if not toks:
            continue
        before = masked[max(0, a - 80):a - 1]
        if content.strip() in RANGE_CLASSES and re.search(r"\bclassName\s*:\s*$", before):
            span = _enclosing_braces(masked, a)
            top, off = _top_level(masked, span) if span else ("", 0)
            desc = None
            m = re.search(r"\bdescription\s*:\s*(['\"`])", top)
            if m:
                q = off + m.end()
                desc = next((c for x, _y, c in lits if x == q), None)
            site_at.add(a)
            sites.append((content.strip(), desc, bool(re.search(r"\bisWholeLine\s*:\s*true\b", top)),
                          bool(re.search(r"\bzIndex\s*:", top))))
        elif not re.search(r"\blocalize2?\s*\(\s*$", before):
            other.append(_line_at(text, a))
    # حزام: تعبيرٌ منتظمٌ فيه // أو /* يُقرأ تعليقًا فيحجب ما بعده. فكلُّ ‏`className: '<صنف>'` في النصّ الخام لم يصر موضعًا
    # ولا هو في سطر تعليقٍ (يبدأ بـ// أو /* أو *) يُعَدّ ذكرًا لا يُقرأ — يحمرّ ولا يختفي صامتًا.
    for m in re.finditer(r"\bclassName\s*:\s*(['\"`])(%s)\1" % "|".join(RANGE_CLASSES), text):
        ln = _line_at(text, m.start(2))
        if m.start(2) in site_at or ln.split(": ", 1)[1].startswith(("//", "/*", "*")) or ln in other:
            continue
        other.append(ln)
    return sites, other


def _line_at(text, i):
    """‏«رقمُ السطر: نصُّه» للموضع ‏i (‏120 حرفًا على الأكثر)."""
    s = text.rfind("\n", 0, i) + 1
    e = text.find("\n", i)
    return f"{text.count(chr(10), 0, i) + 1}: {text[s:e if e >= 0 else len(text)].strip()[:120]}"


def _is_test_path(rel):
    return "/test/" in rel or rel.endswith((".test.ts", ".spec.ts"))


# سلاسلُ تذكر الصنفَ ولا تصنع زخرفة، بالملفّ ونصِّ السطر: ‏themeCompatibility يربط إعدادَ الصنف القديم بلونه.
RANGE_MENTIONS_OK = {("src/vs/workbench/services/themes/common/themeCompatibility.ts", "addSettingMapping('rangeHighlight'")}


def range_class_inventory(vscode_dir):
    """جردُ ‏[THM-01c] من VS Code عند HEAD (‏src/**/*.ts، بلا الاختبارات): ‏`sites` {ملفّ: [[الصنف، الوصف، كاملُ السطر، zIndex]]}،
    و‏`unparsed` {ملفّ: [سطرٌ يذكر الصنفَ في سلسلةٍ لا يقرؤها المحلِّل]}، و‏`highlight_range_whole` الملفّاتُ التي تستدعي
    ‏`.highlightRange(` أو تبني ‏IRangeHighlightDecoration وتذكر isWholeLine خارج التعليقات (‏codeeditor.ts نفسُه خارجها). والحدُّ
    مقصود: كائنٌ يُبنى في ملفٍّ ثالثٍ ويُمرَّر لا يُرى هنا. يكتبه refresh_snapshot في اللقطة فيحكم عليه L0 في CI، ويعيد L1
    حسابَه بمنبعٍ محضَّر. يرفع VscodiumTreeError إن لم يُقرأ المنبع."""
    def grep(*args):
        r = subprocess.run(["git", "-c", "core.quotePath=false", "-C", vscode_dir, "grep", "-l", *args, "HEAD", "--", "src/*.ts"],
                           capture_output=True)
        if r.returncode not in (0, 1):
            raise VscodiumTreeError("git grep على المنبع فشل: " + r.stderr.decode("utf-8", "replace")[:200])
        return sorted({ln.split(":", 1)[1] for ln in r.stdout.decode("utf-8", "replace").splitlines() if ln.strip()})

    def show(rel):
        r = subprocess.run(["git", "-C", vscode_dir, "show", f"HEAD:{rel}"], capture_output=True)
        if r.returncode:
            raise VscodiumTreeError(f"git show HEAD:{rel} فشل")
        return r.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    sites, unparsed = {}, {}
    for rel in grep("-E", "|".join(RANGE_CLASSES)):
        if _is_test_path(rel):
            continue
        s, o = range_sites(show(rel))
        o = [x for x in o if not any(rel == r and frag in x for r, frag in RANGE_MENTIONS_OK)]
        if s:
            sites[rel] = [list(x) for x in s]
        if o:
            unparsed[rel] = o
    whole = [rel for rel in grep("-e", ".highlightRange(", "-e", "IRangeHighlightDecoration", "-F")
             if not _is_test_path(rel) and rel != "src/vs/workbench/browser/codeeditor.ts"
             and re.search(r"\bisWholeLine\b", _ts_mask(show(rel))[0])]
    return {"sites": sites, "unparsed": unparsed, "highlight_range_whole": whole}


def range_inventory_differs(stored, live):
    """جردُ اللقطة ‏`stored` غيرُ جرد المنبع ‏`live` في حقلٍ من حقوله (أو غائب) — فاللقطةُ أقدمُ من المنبع."""
    return not stored or {k: stored.get(k) for k in live} != live


_WHERE_EXC = "RANGE_NOT_WHOLE (‏tests/apply/vscodium_tree.py)"
_WHERE_ORDER = "‏_CLASS و‏_RANK (‏tests/static/lint_checks/extensions/mihrab_themes/gen_themes.py)"


def range_class_errors(inventory):
    """أخطاءُ جرد ‏[THM-01c]: موضعٌ من ‏RANGE_CLASSES ليس كاملَ السطر وليس في ‏RANGE_NOT_WHOLE، أو فيه zIndex، أو استثناءٌ زال، أو
    صنفٌ لا موضعَ له، أو ذكرٌ لا يقرؤه المحلِّل، أو مستدعٍ لـhighlightRange يذكر isWholeLine — فشريطٌ يُرسَم فوق التحديد
    لا يمرّ صامتًا."""
    sites, errs = inventory.get("sites") or {}, []
    seen = set()
    for rel, lst in sorted(sites.items()):
        for cls, desc, whole, z in lst:
            if z:
                errs.append(f"{rel}: زخرفةُ {cls} ({desc or 'بلا وصف'}) فيها zIndex — الحارسُ يرتّب الشريطين بينهما باسم الصنف "
                            f"(‏zIndex صفر)؛ قِس الترتيبَ الجديد في المجسّ الحيّ (‏tests/runtime/editor_layers.live.mjs) وحدِّث {_WHERE_ORDER}")
            if whole:
                continue
            if (rel, desc) in RANGE_NOT_WHOLE:
                seen.add((rel, desc))
            else:
                errs.append(f"{rel}: زخرفةُ {cls} ({desc or 'بلا وصف'}) ليست isWholeLine: true — تُرسَم فوق التحديد لا تحته، "
                            f"والحارسُ يرتّبها تحته؛ قِسها وأضِف صنفَها إلى {_WHERE_ORDER}، أو أثبت أنّها لا تُرسَم "
                            f"فأضِفها إلى {_WHERE_EXC}")
    errs += [f"الاستثناءُ ‏{d} في {r} لم يعد غيرَ كامل أو زال — احذفه من {_WHERE_EXC}"
             for r, d in sorted(RANGE_NOT_WHOLE - seen)]
    for cls in RANGE_CLASSES:
        if not any(x[0] == cls for lst in sites.values() for x in lst):
            errs.append(f"لا زخرفةَ صنفُها {cls} في المنبع: الحارسُ يرتّب صنفًا لم يعد يُرسَم، أو تغيّرت صيغةُ كتابته — "
                        "راجع RANGE_CLASSES (‏tests/apply/vscodium_tree.py)")
    for rel, lines in sorted((inventory.get("unparsed") or {}).items()):
        errs += [f"{rel}:{ln} — يذكر الصنفَ بصيغةٍ لا يقرؤها المحلِّل (لا ‏`className: '<صنف>'`)، فلا يُعرف أكاملُ السطر هو؛ "
                 "علِّم المحلِّلَ هذه الصيغة (‏range_sites)، أو أضِف (الملفّ، مقطعًا مميِّزًا من السطر) إلى RANGE_MENTIONS_OK "
                 "إن لم يصنع زخرفة — كلاهما في tests/apply/vscodium_tree.py؛ ثمّ أعِد الجرد: python tests/apply/refresh_snapshot.py"
                 for ln in lines]
    errs += [f"{r}: يستدعي highlightRange أو يبني IRangeHighlightDecoration ويذكر isWholeLine — مستدعٍ يمرّره يرسم الشريطَ "
             "غيرَ كامل فوق التحديد؛ اقرأ المستدعي: إن مرّر isWholeLine: false فقِس الشريطَ في المجسّ الحيّ "
             f"(‏tests/runtime/editor_layers.live.mjs) وحدِّث {_WHERE_ORDER}. وفي الحالين (مرّره أو لم يمرّره) "
             "أعِد الجردَ (python tests/apply/refresh_snapshot.py) بعد أن تعلِّمه أن يتخطّاه باسمه "
             "(‏range_class_inventory في tests/apply/vscodium_tree.py)" for r in inventory.get("highlight_range_whole") or []]
    return errs


def range_class_selftest():
    """[رسالةُ خطأ] إن لم يعضّ محلِّلُ المواضع أو حكمُ الجرد على عيّناتهما؛ وإلّا []. يشغّله L0 وL1."""
    bad = []
    src = ("const A = M.register({\n\tdescription: 'a',\n\tclassName: 'rangeHighlight',\n\tisWholeLine: true\n});\n"
           "const B = M.register({ description: 'b', className: 'findScope', inner: { x: 1 } });\n"
           "const C = M.register({ className: 'rangeHighlight', isWholeLine: false });\n"
           "const D = { className: 'rangeHighlightX', isWholeLine: true };\n"
           "const E = M.register({ inner: { description: 'in' }, description: 'e', className: 'findScope', isWholeLine: true });\n"
           "const F = M.register({ description: \"f\", className: \"rangeHighlight\", isWholeLine: true, zIndex: 3 });\n"
           "const G = M.register({ description: 'g', className: `findScope`, inner: { isWholeLine: true } });\n"
           "const H = M.register({ description: 'h', className: 'rangeHighlight', // isWholeLine: true\n});\n"
           "const I = M.register({ description: '}', className: 'findScope', isWholeLine: true });\n"
           "// className: \"rangeHighlight\", في تعليق\n"
           "const J = M.register({ description: 'j', className: 'rangeHighlight extra', isWholeLine: true });\n"
           "const K = 'findScope';\nconst L = { className: K, cls: 'nb-findScope', css: '.findScope', t: nls.localize('rangeHighlight', 'x') };\n"
           "const M2 = M.register({ description: 'm', className: 'rangeHighlight', /* isWholeLine: true */ });\n"
           "const N = M.register({ description: 'n\\'s', className: 'findScope', isWholeLine: true });\n"
           "const R = /a\\/*/; M.register({ description: 'r', className: 'findScope', isWholeLine: true });\n")
    got = range_sites(src)
    want = ([("rangeHighlight", "a", True, False), ("findScope", "b", False, False), ("rangeHighlight", None, False, False),
             ("findScope", "e", True, False), ("rangeHighlight", "f", True, True), ("findScope", "g", False, False),
             ("rangeHighlight", "h", False, False), ("findScope", "}", True, False), ("rangeHighlight", "m", False, False),
             ("findScope", "n\\'s", True, False)],
            ["16: const J = M.register({ description: 'j', className: 'rangeHighlight extra', isWholeLine: true });",
             "17: const K = 'findScope';",
             "21: const R = /a\\/*/; M.register({ description: 'r', className: 'findScope', isWholeLine: true });"])
    if got != want:
        bad.append(f"range_sites يخطئ ({got})")
    (rel, desc), = RANGE_NOT_WHOLE
    ok = {"sites": {"f.ts": [["rangeHighlight", "x", True, False], ["findScope", "y", True, False]],
                    rel: [["rangeHighlight", desc, False, False]]},
          "unparsed": {}, "highlight_range_whole": []}
    for label, inv, frag in (
            ("موضعٌ غيرُ كامل", {**ok, "sites": {**ok["sites"], "g.ts": [["findScope", "z", False, False]]}},
             "g.ts: زخرفةُ findScope (z) ليست"),
            ("موضعٌ غيرُ كامل في ملفّ الاستثناء",
             {**ok, "sites": {**ok["sites"], rel: ok["sites"][rel] + [["rangeHighlight", "w", False, False]]}},
             f"{rel}: زخرفةُ rangeHighlight (w) ليست"),
            ("استثناءٌ زال", {**ok, "sites": {"f.ts": ok["sites"]["f.ts"]}}, "لم يعد غيرَ كامل"),
            ("صنفٌ بلا موضع", {**ok, "sites": {"f.ts": [["rangeHighlight", "x", True, False]], rel: ok["sites"][rel]}},
             "لا زخرفةَ صنفُها findScope"),
            ("zIndex", {**ok, "sites": {**ok["sites"], "g.ts": [["findScope", "z", True, True]]}}, "g.ts: زخرفةُ findScope (z) فيها zIndex"),
            ("ذكرٌ لا يُقرأ", {**ok, "unparsed": {"u.ts": ["7: x"]}}, "u.ts:7: x — يذكر الصنفَ"),
            ("مستدعٍ يذكر isWholeLine", {**ok, "highlight_range_whole": ["h.ts"]}, "h.ts: يستدعي highlightRange")):
        if not any(frag in e for e in range_class_errors(inv)):
            bad.append(f"range_class_errors لا يعضّ على «{label}»")
    if range_class_errors(ok):
        bad.append("range_class_errors يرفض جردًا سليمًا")
    if range_inventory_differs(ok, ok) or not range_inventory_differs({**ok, "unparsed": {"u.ts": ["1: x"]}}, ok) \
            or not range_inventory_differs(None, ok):
        bad.append("range_inventory_differs لا يفرّق جردَ اللقطة عن جرد المنبع")
    return bad


def _locale_key(name):
    # تقريبُ ترتيب glob في bash تحت لغةٍ غيرِ C (‏en_US.UTF-8): الترقيمُ يُتجاهَل في الموازنة الأولى.
    return re.sub(r"[^0-9a-z]", "", name.lower())


def _order_conflicts(up, os_name, wanted=None):
    """[(أ، ب، ملفّ)]: رقعتان يختلف ترتيبُهما بين C ولغةِ العدّاء وتمسّان ملفًّا واحدًا (من `wanted` إن أُعطيت)."""
    patches = [(p, set(touched(up.show(p)))) for k, p in steps(up, os_name) if k == "patch"]
    patches = [(p, t if wanted is None else t & wanted) for p, t in patches]
    out = []
    for i, (a, ta) in enumerate(patches):
        for b, tb in patches[i + 1:]:
            if a.rsplit("/", 1)[0] == b.rsplit("/", 1)[0] and _locale_key(os.path.basename(a)) > _locale_key(os.path.basename(b)):
                common = ta & tb
                if common:
                    out.append((a, b, sorted(common)[0]))
    return out


def _check_order(up, os_name, wanted):
    """رقعتان يختلف ترتيبُهما بين C ولغةِ العدّاء وتمسّان ملفًّا نقيسه ⇒ الشجرةُ تتبع لغةَ مَن بنى: خطأ."""
    for a, b, rel in _order_conflicts(up, os_name, wanted):
        raise VscodiumTreeError(f"{a} و{b} يختلف ترتيبُهما بين LC_ALL=C ولغةٍ أخرى ويمسّان {rel} — الشجرةُ تتبع "
                                "لغةَ عدّاء VSCodium (لا ندري أيُّهما يسبق في البناء): اعرف LC_ALL الذي يبني به VSCodium "
                                "وحاكِه في _locale_key" + EXTEND)


def _packaging_hits(up, os_name, wanted=None):
    """[(رقعة، ملفّ)]: ‏`patches/<نظام>/<مجلّد>/` يطبّقها التحزيمُ لاحقًا لا prepare_vscode.sh — فلا تُحاكى."""
    out = []
    for p in up.ls(f"patches/{os_name}", recursive=True):
        if p.endswith(".patch") and p.count("/") > 2:
            hit = set(touched(up.show(p)))
            hit = hit if wanted is None else hit & wanted
            if hit:
                out.append((p, sorted(hit)[0]))
    return out


def _check_packaging_patches(up, os_name, wanted):
    for p, rel in _packaging_hits(up, os_name, wanted):
        raise VscodiumTreeError(f"رقعةُ التحزيم {p} تمسّ {rel} ولا تحاكيها شجرةُ VSCodium" + EXTEND)


# ── أسطرُ prepare_vscode.sh: النسخ، وsed، وشروطُها ───────────────────────────

_IF = re.compile(r'^\s*(if|elif) \[\[ "\$\{(\w+)\}" (==|!=) "([^"]*)" \]\]; then\s*(?:#.*)?$')
_EDIT = re.compile(r"""^\s*(replace|sed -i) (["'])(.*)\2\s+("[^"]*"|'[^']*'|[^\s#]+)\s*(?:#.*)?$""")
# ‏**الشبكةُ المغلقة**: سطرٌ فيه أداةٌ تكتب ملفًّا أو تنقل المجلّد — في أيّ موضعٍ منه (بعد `&&` أو `;` أو `-exec`) —
# ولم تقرأه المحاكاةُ تعديلًا تعرفه، لا يُحاكى: يُفحص كلُّ كلماته (‏`_net_hits`)، فلا يسقط بصمت أيًّا كانت صيغتُه.
_EDITCMD = re.compile(r"(?:^|[\s;&|(`])(?:replace|sed|gsed|perl|awk|jq|cp|mv|rm|ln|tee|touch|install|rsync|truncate|"
                      r"patch|find|xargs|cd|pushd|popd|mkdir|rmdir|chmod|git|unzip|tar|curl|wget)(?=$|[\s;&|)`])")
_REDIRECT = re.compile(r"(?:^|[^0-9&>])>>?\s*([^\s;&|]+)")
_EDITY = re.compile(_EDITCMD.pattern + "|" + _REDIRECT.pattern)
_CD = re.compile(r"^\s*(?:cd|pushd|popd)\b")
_SCRIPT_CALL = re.compile(r"(?:^\s*|[;&|({`!]\s*|\b(?:then|do|else)\s+)(?:\w+=\S*\s+)*(?:(?:\.|source|bash|sh|zsh|node|npm|npx|yarn|pnpm|python3?|"
                          r"ruby|perl)\s|[\"']?\.{0,2}/?[\w./-]+\.(?:sh|js|mjs|cjs|ts|py)[\"']?(?=[\s;&|)<>`]|$))")
# ما يستدعيه prepare_vscode.sh المثبَّت ونعرف أنّه لا يمسّ ملفًّا نقيسه: ‏utils.sh يعرّف دوالَّ فقط،
# وpreinstall وnpm ci يثبّتان node_modules. سطرٌ غيرُها يستدعي سكربتًا ⇒ أعمى (يبلغ كلَّ ملفّ) حتّى يُقاس.
_KNOWN_CALLS = {". ../utils.sh", "node build/npm/preinstall.ts", "npm ci && break", "CXX=clang++ npm ci && break"}
# ‏**بنيةُ تطبيق الرُّقَع** كما تحاكيها `steps()` (‏`${OS_NAME}` = ‏{os}): مصدرٌ جديد (مجلّدٌ أو رقعةٌ بعينها) لا تراه
# المحاكاة، فيُرفض حتّى تُعلَّم `steps()` به. و`.yet` تحت DISABLE_UPDATE الذي لا نضبطه، و`insider` لا نبنيه.
_KNOWN_PATCH_SOURCES = {"../patches/" + s for s in ("*.json", "*.patch", "insider/*.patch", "{os}/", "{os}/*.patch",
                                                      "user/*.patch", "00-update-disable.patch.yet")}
_UNBUILT_PATCH_SOURCES = {"../patches/" + s for s in ("insider/*.patch", "00-update-disable.patch.yet")}
# ‏فئاتُ POSIX وحدودُ الكلمة/المخزن في GNU: يقرؤها re في Python حروفًا (‏`[[:space:]]` فئةٌ من `[:space`)
_POSIX_ONLY = re.compile(r"\[([:=.])[^\]]*\1\]|\\[<>`'dDoc]")
def _file_target(dst):
    """‏هدفُ `cp -f` اسمُ ملفّ: لا مكوّنَ فارغًا أو من نقاطٍ وحدَها، وآخرُ مكوّنٍ فيه امتداد (‏`LICENSE.txt`). غيرُه قد
    يكون مجلّدًا ينسخ bash تحته، فتفحصه الشبكة (والأحمرُ الكاذب على ملفٍّ بلا امتدادٍ أهونُ من نسخٍ يسقط بصمت)."""
    parts = dst.split("/")
    return all(p.strip(".") for p in parts) and "." in parts[-1].strip(".")


_PATCH_APPLY = re.compile(r"\b(?:apply_patch|apply_actions|git\s+apply|patch\s+-p\d?)\b")
# ‏ما يوسّعه bash داخل "…": ‏$VAR و${VAR} و$(…) و$1… و`…` (‏`$` قبل فاصلٍ أو في آخر النمط مرساةٌ لا توسيع)
_BASH_EXPANSION = re.compile(r"\$[{(A-Za-z_0-9@*#?!$-]|`")


def _target(raw):
    """الهدفُ كما يراه bash: بلا تنصيص، وبلا `./` في أوّله — أو None إن بقي فيه ما لا نقرؤه مسارًا."""
    t = raw[1:-1] if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'" else raw
    while t.startswith("./"):
        t = t[2:]
    # ‏`;` بعده، و`{a,b}`، و`vscode/` (مجلّدٌ فوقنا): لا نقرؤه مسارًا واحدًا — فتفحصه الشبكة
    bad = not t or t.startswith("vscode/") or any(c.isspace() or c in "\"';{}" for c in t)
    return None if bad else t


def _brace_expand(t):
    m = re.search(r"\{([^{}]*,[^{}]*)\}", t)
    if not m:
        return [t]
    return [x for alt in m.group(1).split(",") for x in _brace_expand(t[:m.start()] + alt + t[m.end():])]


def _net_hits(line, wanted, mark=None):
    """ملفّاتُ `wanted` التي قد يبلغها سطرٌ لا تحاكيه الشجرة: كلمةٌ هي الملفّ أو مجلّدٌ يحويه (أو `.`)، أو نمطٌ أو
    متغيّرٌ قد يطابقه. و`mark`: ‏"blind" المجلّدُ تغيّر قبله أو يستدعي سكربتًا — كلُّ ملفٍّ مبلوغ؛ ‏"func" جسمُ دالّة
    (وسائطُها الموضعيّة ‎$1…‎ يفحصها سطرُ الاستدعاء)؛ ‏"call" استدعاءُ دالّةٍ كهذه (كلُّ وسيطٍ كلمةٌ تُفحص وإن لم
    تُرَ أداةٌ في السطر)؛ ‏"precd" قبل `cd vscode` (المساراتُ تحت vscode/)."""
    if mark == "blind":
        return sorted(wanted)
    import shlex
    line = re.sub(r"\[\[.*?\]\]", " ", line)     # ‏`[[ … ]]` مقارنةٌ لا مسار: متغيّرُها لا يبلغ ملفًّا
    if mark != "call" and not _EDITCMD.search(line):
        # ‏لا أداةَ إلّا التحويل (‏`echo … > ملفّ`): ما يُكتب هدفُ التحويل وحدَه، لا نصُّ echo
        words = [w.strip("\"'") for w in _REDIRECT.findall(line)]
    else:
        try:
            words = shlex.split(line, comments=True)
        except ValueError:
            words = line.split()
    hits = set()
    for w in words:
        w = w.rstrip(";")
        if mark == "func" and re.search(r"\$(?:\{?[0-9@*#]\}?)", w):
            continue
        if mark == "precd":
            if w.rstrip("/") == "vscode":
                w = "."
            elif w.startswith("vscode/"):
                w = w[len("vscode/"):]
            else:
                continue          # ما ليس تحت vscode/ لا يمسّ الشجرة
        while w.startswith("./"):
            w = w[2:]
        if not w or w.startswith("-") or w == "/dev/null":
            continue
        if any(c in w for c in "*?[{$`"):
            pat = re.sub(r"\$\{[^}]*\}|\$\([^)]*\)?|\$\w+|`[^`]*`?", "*", w)
            for alt in _brace_expand(pat):
                alt = alt.rstrip("/")
                hits |= {rel for rel in wanted if fnmatch.fnmatchcase(rel, alt) or fnmatch.fnmatchcase(rel, alt + "/*")}
        elif w in (".", "./"):
            hits |= set(wanted)
        else:
            hits |= {rel for rel in wanted if rel == w or rel.startswith(w.rstrip("/") + "/")}
    return sorted(hits)
_SETPATH = re.compile(r'^\s*setpath(?:_json)?\s+"([^"]+)"')
_SUBST = re.compile(r"""\$\( tr -d '\\n' < \.\./([\w.-]+) \)""")


def _frame(stack, line, kind="if"):
    if not stack or stack[-1]["kind"] != kind:
        raise VscodiumTreeError(f"بنيةٌ لا تقرؤها المحاكاة في prepare_vscode.sh: إغلاقٌ (else/elif/fi/esac) بلا "
                                f"`if` أو `case` مفتوح عند: {line.strip()[:80]}" + EXTEND)
    return stack[-1]


_FUNC = re.compile(r"^\s*(?:function\s+[\w-]+\s*(?:\(\))?|[\w-]+\s*\(\))\s*\{\s*$")
# ‏دالّةٌ بصيغةٍ لا نتتبّع جسمَها: ‏`name()` و`{` في سطرٍ تالٍ، أو `function name` بلا `{`
_FUNC_SPLIT = re.compile(r"^\s*(?:function\s+[\w-]+\s*(?:\(\))?|[\w-]+\s*\(\))\s*$")


def _conditions(lines, funcs=None):
    """لكلّ سطر: قائمةُ شروطه [(متغيّر، معامل، قيمة، موجب)] أو None إن كان تحت شرطٍ غيرِ معروف.

    ‏`case…esac` وجسمُ الدالّة (‏`name() {` … `}`) شرطٌ مجهول: لا ندري أيُّ فرعٍ يجري ولا هل تُستدعى الدالّة.
    وسطرُ `if …; fi` الواحد مجهولُ الشرط هو وحدَه. و`funcs` (مجموعة) تُملأ بأرقام أسطر أجسام الدوالّ (من 0)."""
    stack = []          # إطار: {"kind": if|case|func, "conds": [...], "prior": [(var, op, val)], "unknown": bool}
    out = []
    for i, line in enumerate(lines):
        s = line.strip()
        s = re.sub(r"^(else|fi|esac|done|\})\s+#.*$", r"\1", s)     # ‏`else # linux` كما يكتبه VSCodium
        m = _IF.match(line)
        alone = False       # سطرٌ مجهولُ الشرط وحدَه، لا يفتح إطارًا
        if m and m.group(1) == "if":
            stack.append({"kind": "if", "conds": [(m.group(2), m.group(3), m.group(4), True)],
                          "prior": [m.groups()[1:]], "unknown": False})
        elif m and m.group(1) == "elif":
            fr = _frame(stack, line)
            fr["conds"] = [(v, o, x, False) for v, o, x in fr["prior"]] + [(m.group(2), m.group(3), m.group(4), True)]
            fr["prior"].append(m.groups()[1:])
        elif (s.startswith("if ") and re.search(r"(^|;)\s*fi\s*$", s)) or (s.startswith("case ") and s.endswith("esac")):
            alone = True
        elif s.startswith("if ") or s.startswith("elif "):
            if s.startswith("if "):
                stack.append({"kind": "if", "conds": [], "prior": [], "unknown": True})
            else:
                _frame(stack, line)["unknown"] = True
        elif s.startswith("case "):
            stack.append({"kind": "case", "conds": [], "prior": [], "unknown": True})
        elif _FUNC.match(line):
            stack.append({"kind": "func", "conds": [], "prior": [], "unknown": True})
        elif _FUNC_SPLIT.match(line):
            raise VscodiumTreeError(f"دالّةٌ بصيغةٍ لا تقرؤها المحاكاة في prepare_vscode.sh (`{{` في سطرٍ آخر): {s[:80]}"
                                    + EXTEND)
        elif s == "else":
            fr = _frame(stack, line)
            fr["conds"] = [(v, o, x, False) for v, o, x in fr["prior"]]
        elif s == "fi":
            _frame(stack, line)
            stack.pop()
        elif s == "esac":
            _frame(stack, line, "case")
            stack.pop()
        elif s == "}" and stack and stack[-1]["kind"] == "func":
            stack.pop()
        if funcs is not None and any(fr["kind"] == "func" for fr in stack):
            funcs.add(i)
        if alone or any(fr["unknown"] for fr in stack):
            out.append(None)
        else:
            out.append([c for fr in stack for c in fr["conds"]])
    if stack:
        kind = {"if": "if", "case": "case", "func": "دالّة"}[stack[-1]["kind"]]
        raise VscodiumTreeError(f"بنيةُ if/case/الدوالّ في prepare_vscode.sh لا تُغلَق: إطارُ {kind} مفتوحٌ في آخر الملفّ"
                                + EXTEND)
    return out


def _build_env(os_name):
    """متغيّراتُ شروط prepare_vscode.sh كما يبنيها محراب: النظامُ، والجودةُ stable دائمًا."""
    return {"OS_NAME": os_name, "VSCODE_QUALITY": "stable"}


def _holds(conds, env):
    """True/False، أو None إن كان في الشروط متغيّرٌ لا نعرف قيمتَه."""
    if conds is None:
        return None
    for var, op, val, positive in conds:
        if var not in env:
            return None
        eq = (env[var] == val) if op == "==" else (env[var] != val)
        if eq != positive:
            return False
    return True


def _bre_to_py(pat):
    out, i = [], 0
    while i < len(pat):
        c = pat[i]
        if c == "\\" and i + 1 < len(pat):
            n = pat[i + 1]
            out.append(n if n in "(){}+?|" else "\\" + n)
            i += 2
            continue
        out.append("\\" + c if c in "(){}+?|" else c)
        i += 1
    return "".join(out)


def _sed_repl(rep):
    """دالّةُ استبدالٍ بدلالة sed: ‏& الكلُّ، ‏\\N مجموعة، ‏\\& و\\\\ حرفيّان."""
    parts, i = [], 0
    while i < len(rep):
        c = rep[i]
        if c == "\\" and i + 1 < len(rep):
            n = rep[i + 1]
            parts.append(("g", int(n)) if n.isdigit() else ("s", "\n" if n == "n" else n))
            i += 2
        elif c == "&":
            parts.append(("g", 0))
            i += 1
        else:
            parts.append(("s", c))
            i += 1
    return lambda m: "".join(m.group(v) or "" if k == "g" else v for k, v in parts)


def _split_s(expr):
    # الفاصلُ ما يلي `s` أيًّا كان (‏`s|…|` و`s/…/` كلاهما في prepare_vscode.sh)
    if len(expr) < 2 or expr[0] != "s" or expr[1].isalnum() or expr[1] in "\\\n ":
        return None
    sep = expr[1]
    fields, cur, i = [], [], 2
    while i < len(expr):
        c = expr[i]
        if c == "\\" and i + 1 < len(expr):
            # ‏الفاصلُ المهرَّب في GNU sed يُنزع خطُّه المائل ويبقى الحرفُ بمعناه في النمط (‏match_slash):
            # ‏`s|a\|b|…|` ‏BRE: ‏`|` حرفيّ، وERE (‏replace): تناوب — فيُكتب الحرفُ نفسُه ويقرؤه المحوِّل بحسب النوع.
            cur.append(sep if expr[i + 1] == sep else expr[i:i + 2])
            i += 2
            continue
        if c == sep:
            fields.append("".join(cur))
            cur = []
        else:
            cur.append(c)
        i += 1
    fields.append("".join(cur))
    if len(fields) != 3 or fields[2] not in ("", "g"):
        return None
    return fields, sep


class Edit:
    def __init__(self, lineno, target, pattern, repl, global_, holds):
        self.lineno, self.target, self.pattern, self.repl, self.global_, self.holds = \
            lineno, target, pattern, repl, global_, holds

    def apply(self, text):
        out = []
        for line in text.splitlines(keepends=True):
            body = line.rstrip("\n")
            end = line[len(body):]
            out.append(self.pattern.sub(self.repl, body, count=0 if self.global_ else 1) + end)
        return "".join(out)


TELEMETRY_SEARCH = 'SEARCH="\\.data\\.microsoft\\.com"'
TELEMETRY_REPLACEMENT = 'REPLACEMENT="s|//[^/]+\\.data\\.microsoft\\.com|//0\\.0\\.0\\.0|g"'


def prepare_plan(up, os_name):
    """(نسخٌ قبل الرُّقَع [(من، إلى)], تعديلاتٌ بعدها [Edit أو "telemetry"], أسطرٌ لا تُحاكى [(رقم، نصّ)])."""
    lines = up.show("prepare_vscode.sh").splitlines()
    funcs = set()
    conds = _conditions(lines, funcs)
    env = _build_env(os_name)
    try:
        cd = next(i for i, l in enumerate(lines) if l.startswith("cd vscode"))
        patch_at = next(i for i, l in enumerate(lines) if l.startswith("for file in ../patches/*.json"))
    except StopIteration:
        raise VscodiumTreeError("بنيةُ prepare_vscode.sh ليست ما قِيس (لا `cd vscode` أو لا حلقةَ الرُّقَع)" + EXTEND)
    copies, edits, unknown, copy_lines, blind = [], [], [], set(), {}
    for i, line in enumerate(lines[:cd]):
        s = line.strip()
        h = _holds(conds[i], env)
        if h is False:
            continue
        m = re.match(r"^cp -rp src/(stable|insider)/\* vscode/$", s)
        m2 = re.match(r"^cp -f (\S+) vscode/(\S*[^/\s])$", s)
        if m2 and not _file_target(m2.group(2)):
            m2 = None                           # ‏اسمُ مجلّدٍ لا ملفّ: ‏bash ينسخ تحته
        if m or m2:
            copy_lines.add(i + 1)
            if h is None and m:
                raise VscodiumTreeError(f"prepare_vscode.sh:{i + 1} ينسخ شجرةً تحت شرطٍ لا تعرفه المحاكاة: {s[:120]}" + EXTEND)
            if h is None:
                unknown.append((i + 1, s))
                blind[i + 1] = "precd"
            elif h:
                copies.append(("tree:src/" + m.group(1), "") if m else (m2.group(1), m2.group(2)))
        elif _SCRIPT_CALL.search(line):
            unknown.append((i + 1, s))          # ‏سكربتٌ قبل `cd vscode`: قد يكتب تحت vscode/ ما لا نراه
            blind[i + 1] = "blind"
        elif _EDITY.search(line) and not _CD.match(line):
            unknown.append((i + 1, s))
            blind[i + 1] = "precd"
    _check_patch_structure(lines, funcs, conds, env)
    # ‏أجسامُ الدوالّ: تُفحص بالشبكة (ما عدا وسائطها)، وسطرُ استدعاءِ دالّةٍ يكتب جسمُها يُفحص بكلماته
    writers, callers = set(), set()     # ‏دوالُّ تكتب بأداة، ودوالُّ تستدعي سكربتًا (لا نرى ما يكتب)
    for i in sorted(funcs):
        body_call = _SCRIPT_CALL.search(lines[i]) and lines[i].strip() not in _KNOWN_CALLS
        if not body_call and not (_EDITY.search(lines[i]) and not _SETPATH.match(lines[i])):
            continue
        if not body_call:
            unknown.append((i + 1, lines[i].strip()))
            blind[i + 1] = "func"
        name = next((_FUNC.match(lines[j]) for j in range(i, -1, -1) if _FUNC.match(lines[j])), None)
        if name:
            (callers if body_call else writers).add(re.match(r"\s*(?:function\s+)?([\w-]+)", name.group(0)).group(1))
    writers -= {"setpath", "setpath_json"}       # ‏يحرسها _SETPATH
    # ‏`cd ..` الأخيرُ يُنهي السكربت؛ وأيُّ `cd`/`pushd`/`popd` غيرُه يغيّر ما تعنيه المساراتُ بعده: ‏`blind`
    last_cd = max((i for i, l in enumerate(lines) if re.match(r"^cd \.\.\s*$", l)), default=len(lines))
    moved = False
    for i, line in enumerate(lines):
        if i <= cd or i >= last_cd or i in funcs or _holds(conds[i], env) is False:
            continue
        s = line.strip()
        if s in _KNOWN_CALLS:
            continue
        if _SCRIPT_CALL.search(line) and s != "../undo_telemetry.sh":
            unknown.append((i + 1, s))          # ‏سكربتٌ يُستدعى: لا نرى ما يكتب ⇒ أعمى
            blind[i + 1] = "blind"
            continue
        first = re.match(r"\s*([\w-]+)", line)
        if first and first.group(1) in callers:
            unknown.append((i + 1, s))          # ‏دالّةٌ تستدعي سكربتًا: أعمى كالسكربت نفسِه
            blind[i + 1] = "blind"
            continue
        if first and first.group(1) in writers:
            unknown.append((i + 1, s))          # ‏استدعاءُ دالّةٍ يكتب جسمُها: كلماتُه (وسائطُها) تُفحص
            blind[i + 1] = "call"
            continue
        if _CD.match(line):
            moved = True                        # ‏سطرُ cd نفسُه تفحصه الشبكة بكلماته؛ وما بعده لا تُقرأ مساراتُه
            unknown.append((i + 1, s))
            continue
        if moved and _EDITY.search(line):
            unknown.append((i + 1, s))
            blind[i + 1] = "blind"
            continue
        if i <= patch_at:
            # ‏بين `cd vscode` وحلقة الرُّقَع (دمجُ product.json بـjq): لا يُحاكى منه شيء — فيُعلَن، لا يسقط
            if _EDITY.search(line) and not _SETPATH.match(line) and not re.match(r"^cp \S+\{,\.bak\}$", s):
                unknown.append((i + 1, s))
            continue
        if s == "../undo_telemetry.sh":
            h = _holds(conds[i], env)
            if h is None:
                raise VscodiumTreeError(f"prepare_vscode.sh:{i + 1} undo_telemetry تحت شرطٍ لا تعرفه المحاكاة" + EXTEND)
            elif h:
                tele = up.show("undo_telemetry.sh")
                if TELEMETRY_SEARCH not in tele or TELEMETRY_REPLACEMENT not in tele:
                    raise VscodiumTreeError("سطرا SEARCH/REPLACEMENT في undo_telemetry.sh تغيّرا: TELEMETRY_SEARCH "
                                            "وTELEMETRY_REPLACEMENT لم يعودا ما يجري" + EXTEND)
                edits.append("telemetry")
            continue
        m = _EDIT.match(line)
        h = _holds(conds[i], env)
        if not m:
            if _EDITY.search(line) and not _SETPATH.match(line):
                unknown.append((i + 1, s))      # ‏أداةٌ تكتب بصيغةٍ لا نقرؤها: لا تسقط بصمت
            continue
        cmd, quote, expr, raw_target = m.groups()
        if h is False:
            continue
        if quote == '"':
            expr = expr.replace('\\\\', '\\')
        target = _target(raw_target)
        f = _split_s(expr)
        if f is None or target is None or any(c in target for c in "*?[$"):
            unknown.append((i + 1, s))
            continue
        (pat, rep, flag), sep = f
        # ‏ما يوسّعه bash في النمط أو الاستبدال لا نعرف قيمتَه — يُفحص **قبل** إدخال $( tr … ) الذي لا يوسّعه bash ثانيةً
        if quote == '"' and (_BASH_EXPANSION.search(pat) or _BASH_EXPANSION.search(_SUBST.sub("", rep))):
            unknown.append((i + 1, s))
            continue
        if _POSIX_ONLY.search(pat) or re.search(r"\\[^0-9&\\n]", rep):
            unknown.append((i + 1, s))          # ‏[[:space:]] و\< و\> و\` و\' : معناها في sed غيرُه في Python
            continue
        sub = _SUBST.search(rep)
        if sub:
            rep = rep.replace(sub.group(0), up.show(sub.group(1)).replace("\n", ""))
        pyre = re.compile(pat if cmd == "replace" else _bre_to_py(pat))
        edits.append(Edit(i + 1, target, pyre, _sed_repl(rep), flag == "g", h))
    return copies, edits, unknown, lines, copy_lines, blind


def _check_utils(up, subs):
    """‏apply_patch في utils.sh يستبدل العناصرَ النائبة التي تعرفها placeholders() بعينها: غيرُ ذلك خطأ."""
    try:
        text = up.show("utils.sh")
    except Exception as e:  # noqa: BLE001
        raise VscodiumTreeError(f"تعذّرت قراءةُ utils.sh من VSCodium ({e}) — نُقل أو أُعيدت تسميتُه في الإيداع المثبَّت؟ "
                                "والمحاكاةُ تفترض عناصرَه النائبة" + EXTEND)
    keys = set(re.findall(r'^\s*replace "s\|!!(\w+)!!\|', text, re.M))
    if keys != set(subs):
        raise VscodiumTreeError(f"العناصرُ النائبة في apply_patch (utils.sh) غيرُ ما تعرفه placeholders() — "
                                f"في utils.sh وحدَه: {sorted(keys - set(subs))} · في placeholders() وحدَها: "
                                f"{sorted(set(subs) - keys)} — أضِف الأوّلَ إلى placeholders() بقيمته كما يضبطها بناءُ "
                                "محراب، واحذف الثاني" + EXTEND)


# ‏ترتيبُ مصادر الرُّقَع في steps(): ‏`.yet` قبلها كلِّها، ثمّ json، فالعامّة، فinsider، فالنظام، فالمستخدم
_PATCH_SOURCE_RANK = {"../patches/" + k: n for n, ks in enumerate((("00-update-disable.patch.yet",), ("*.json",),
                      ("*.patch",), ("insider/*.patch",), ("{os}/", "{os}/*.patch"), ("user/*.patch",))) for k in ks}


def _check_patch_structure(lines, funcs, conds, env):
    """كلُّ مصدرِ رُقَعٍ يطبّقه prepare_vscode.sh تعرفه `steps()`، وكلُّ ما تعرفه موجودٌ فيه: غيرُ ذلك خطأ."""
    import shlex
    seen, last = set(), (-1, None)
    for i, line in enumerate(lines):
        if i in funcs or line.lstrip().startswith("#") or _holds(conds[i], env) is False:
            continue
        if "../patches/" not in line and not _PATCH_APPLY.search(line):
            continue
        try:
            words = shlex.split(line, comments=True)
        except ValueError:
            words = line.split()
        srcs = {w.rstrip(";").replace("${OS_NAME}", "{os}") for w in words if "../patches/" in w}
        unknown = srcs - _KNOWN_PATCH_SOURCES
        bare = _PATCH_APPLY.search(line) and not srcs and not re.search(r'\b(?:apply_patch|apply_actions) "\$\{file\}"', line)
        if unknown or bare:
            what = sorted(unknown)[0] if unknown else line.strip()[:80]
            raise VscodiumTreeError(f"prepare_vscode.sh:{i + 1} يطبّق رُقَعًا من مصدرٍ لا تعرفه steps() ({what})، "
                                    "فشجرةُ VSCodium تفوتها رُقَعُه؛ علِّم steps() و_KNOWN_PATCH_SOURCES به" + EXTEND)
        for src in sorted(srcs, key=_PATCH_SOURCE_RANK.get):
            if _PATCH_SOURCE_RANK[src] < last[0]:
                raise VscodiumTreeError(f"prepare_vscode.sh:{i + 1} يطبّق {src} بعد {last[1]}، وsteps() تطبّقه "
                                        "قبله — فالمحاكاةُ تبني بترتيبٍ غيرِ ما يُبنى؛ أعِد ترتيبَ steps() و_PATCH_SOURCE_RANK"
                                        + EXTEND)
            last = (_PATCH_SOURCE_RANK[src], src)
        seen |= srcs
    missing = sorted(_KNOWN_PATCH_SOURCES - seen - _UNBUILT_PATCH_SOURCES)
    if missing:
        raise VscodiumTreeError(f"prepare_vscode.sh لم يعد يطبّق {missing[0]} وsteps() تطبّقه — بنيةُ تطبيق الرُّقَع تغيّرت؛ "
                                "حدِّث steps() و_KNOWN_PATCH_SOURCES" + EXTEND)


def _check_unmodeled(lines, edits, unknown, copy_lines, wanted, os_name, blind=None):
    """كلُّ سطرٍ في prepare_vscode.sh يذكر ملفًّا نقيسه إمّا تعديلٌ نحاكيه بشرطٍ معروف وإمّا خطأ."""
    modeled = {e.lineno for e in edits if e != "telemetry" and e.holds is not None} | copy_lines
    for e in edits:
        if e != "telemetry" and e.holds is None and e.target in wanted:
            raise VscodiumTreeError(f"prepare_vscode.sh:{e.lineno} يعدّل {e.target} تحت شرطٍ لا تعرفه المحاكاة ({os_name})" + EXTEND)
    blind = blind or {}
    for n, s in unknown:
        hit = _net_hits(s, wanted, blind.get(n))
        if hit and blind.get(n) == "blind":
            raise VscodiumTreeError(f"prepare_vscode.sh:{n} لا تحاكيه الشجرة، ولا تُقرأ مساراتُه (‏cd قبله، أو سكربتٌ "
                                    f"يُستدعى) فقد يبلغ أيَّ ملفٍّ نقيسه ({len(hit)}): {s[:120]}" + EXTEND)
        if hit:
            raise VscodiumTreeError(f"prepare_vscode.sh:{n} لا تحاكيه الشجرة، وكلمةٌ فيه مسارٌ أو نمطٌ أو متغيّرٌ قد يبلغ "
                                    f"{hit[0]}: {s[:120]}" + EXTEND)
        for rel in wanted:
            if rel in s:
                raise VscodiumTreeError(f"prepare_vscode.sh:{n} يمسّ {rel} بما لا تحاكيه الشجرة: {s[:120]}" + EXTEND)
    conds = _conditions(lines)
    env = _build_env(os_name)
    for n, line in enumerate(lines, 1):
        if _holds(conds[n - 1], env) is False:
            continue      # سطرٌ لا يجري في هذا البناء
        sp = _SETPATH.match(line)
        if sp and sp.group(1) + ".json" in wanted:
            raise VscodiumTreeError(f"prepare_vscode.sh:{n} يعدّل {sp.group(1)}.json بـsetpath ولا تحاكيه الشجرة" + EXTEND)
        for rel in wanted:
            if rel in line and n not in modeled and not re.match(r"^\s*cp \S+\{,\.bak\}\s*$", line):
                raise VscodiumTreeError(f"prepare_vscode.sh:{n} يذكر {rel} ولا تحاكيه الشجرة: {line.strip()[:120]}" + EXTEND)


def upstream_inputs(up, os_name, files):
    """بصمةُ ما يدخل شجرةَ نظامٍ من `.upstream`: الرُّقَعُ التي تمسّ الملفّات، والنسخُ، وأسطرُ sed السارية عليها."""
    patches = tuple(p for k, p in steps(up, os_name) if k == "json" or set(touched(up.show(p))) & files)
    copies, edits, _u, _l, _c, _b = prepare_plan(up, os_name)
    live = tuple(e.lineno for e in edits if e != "telemetry" and e.holds and e.target in files)
    return patches, tuple(copies), live


def snapshot_inputs(snapshot_dir, os_name):
    """بصمةُ ما يدخل شجرةَ نظامٍ من اللقطة: فرقُه وقائمةُ حذفه."""
    base, index_path = snapshot_paths(snapshot_dir)
    with open(index_path, encoding="utf-8") as f:
        removed = tuple(json.load(f)["removed"].get(os_name, []))
    with open(os.path.join(base, f"{os_name}.patch"), encoding="utf-8", newline="") as f:
        return f.read(), removed


# ── التطبيقُ على مجلّد ───────────────────────────────────────────────────────

def _read(path):
    with open(path, "rb") as f:
        data = f.read()
    if b"\0" in data:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError:
        return None


def _write_text(path, text):
    with open(path, "w", encoding="utf-8", newline="") as f:
        f.write(text)


def prepare(up, root, tree, os_name, only=None):
    """يطبّق ما يفعله prepare_vscode.sh على المجلّد `tree`: كلَّه، أو على ملفّات `only` وحدَها (مجموعةُ مسارات)."""
    subs = placeholders(root)
    _check_utils(up, subs)
    copies, edits, unknown, lines, copy_lines, blind = prepare_plan(up, os_name)
    if only is not None:
        _check_unmodeled(lines, edits, unknown, copy_lines, only, os_name, blind)
        _check_order(up, os_name, only)
        _check_packaging_patches(up, os_name, only)
    # الشجرةُ كاملةً (‏--materialize): ما لا يُحاكى لا يُسقطها — تُعاد أسطرُه ليُعلَن للمساهم، فلا يولِّد رقعةً على ملفّاتها.
    leftover = [(n, l) for n, l in unknown if blind.get(n) != "func"] if only is None else []
    if only is None:
        conds = _conditions(lines)
        env = _build_env(os_name)
        leftover += [(n, l.strip()) for n, l in enumerate(lines, 1)
                     if _SETPATH.match(l) and _holds(conds[n - 1], env) is not False]
        # ‏تعديلٌ تحت شرطٍ لا تعرفه المحاكاة لا يُطبَّق — فيُعلَن مع ما لم يُحاكَ، لا يسقط بصمت
        leftover += [(e.lineno, lines[e.lineno - 1].strip()) for e in edits if e != "telemetry" and e.holds is None]
    leftover = [f"prepare_vscode.sh:{n}: {l[:110]}" for n, l in sorted(set(leftover))]
    if only is None:
        # ‏وما لا يجري في prepare_vscode.sh أصلًا: رقعُ التحزيم، وترتيبٌ تحسمه لغةُ العدّاء
        leftover += [f"{p}: رقعةُ تحزيمٍ تمسّ {rel} بعد prepare_vscode.sh" for p, rel in _packaging_hits(up, os_name)]
        leftover += [f"{a} و{b}: ترتيبُهما تحسمه لغةُ عدّاء VSCodium، ويمسّان {rel}" for a, b, rel in _order_conflicts(up, os_name)]

    def wanted(rel):
        return only is None or rel in only

    # 1) النسخ
    for src, dst in copies:
        if src.startswith("tree:"):
            base = src[5:]
            for rel in up.ls(base, recursive=True):
                rel_in = rel[len(base) + 1:]
                if wanted(rel_in):
                    p = os.path.join(tree, *rel_in.split("/"))
                    os.makedirs(os.path.dirname(p), exist_ok=True)
                    with open(p, "wb") as f:
                        f.write(up.show_bytes(rel))
        elif wanted(dst):
            p = os.path.join(tree, *dst.split("/"))
            os.makedirs(os.path.dirname(p) or tree, exist_ok=True)
            with open(p, "wb") as f:
                f.write(up.show_bytes(src))
    # 2) الرُّقَع
    for kind, path in steps(up, os_name):
        text = up.show(path)
        if kind == "json":
            for entry in json.loads(text):
                if entry.get("action") != "remove":
                    raise VscodiumTreeError(f"{path}: فعلٌ «{entry.get('action', 'بلا action')}» لا تحاكيه "
                                            "المحاكاةُ هنا (تحاكي من apply_actions فعلَ remove وحدَه)، فشجرةُ VSCodium "
                                            "تفوتها مساراتُ هذا المدخل" + EXTEND)
                for p in entry.get("paths", []):
                    p = p.rstrip("\r").rstrip("/")
                    target = os.path.join(tree, *p.split("/"))
                    if only is None:
                        if os.path.isdir(target):
                            shutil.rmtree(target)
                        elif os.path.exists(target):
                            os.remove(target)
                    else:
                        for rel in only:
                            if rel == p or rel.startswith(p + "/"):
                                q = os.path.join(tree, *rel.split("/"))
                                if os.path.exists(q):
                                    os.remove(q)
            continue
        if only is None:
            include = []
        else:
            # ‏ما في الشجرة وحدَه: ملفٌّ لا نقيَّ له يقول عنه L1 «بلا مصدرٍ نظيف»، لا خطأَ تطبيقٍ يُخفي السبب.
            hit = [rel for rel in touched(text) if rel in only and os.path.isfile(os.path.join(tree, *rel.split("/")))]
            if not hit:
                continue
            # ‏رقعةٌ تعيد التسمية: يُضمَّن الاسمُ الجديد أيضًا — git apply يحكم عليها به، فـ--include بالقديم وحدَه
            # يتخطّاها بصمت (rc=0) ويبقى الملفُّ في مساره القديم
            renamed = dict(re.findall(r"^rename from (.+)\nrename to (.+)$", text, re.M))
            include = [f"--include={h}" for h in hit] + [f"--include={renamed[h]}" for h in hit if h in renamed]
        for k, v in subs.items():
            text = text.replace(f"!!{k}!!", v)
        left = sorted(set(re.findall(r"!![A-Z][A-Z0-9_]*!!", text)))
        if left:
            raise VscodiumTreeError(f"{path}: عنصرٌ نائبٌ {left[0]} لا يستبدله apply_patch في utils.sh، فيبقى في "
                                    "البناء حرفيًّا — رقعةُ VSCodium تفترض قيمةً لا يضبطها البناء؛ افحص utils.sh في "
                                    "الإيداع المثبَّت" + EXTEND)
        fd, pf = tempfile.mkstemp(prefix="mihrab_vscodium_step_", suffix=".patch")
        with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
            f.write(text)
        try:
            r = subprocess.run(["git", "apply", "--ignore-whitespace"] + include + [pf],
                               cwd=tree, capture_output=True, env=_git_env())
        finally:
            os.remove(pf)
        if r.returncode != 0:
            raise VscodiumTreeError(
                f"رقعةُ VSCodium {path} لا تنطبق على VS Code النقيّ ({os_name}) — ‏vscode.commit وvscodium.commit "
                f"في upstream.json لا يتوافقان: خذ vscode.commit من upstream/stable.json في وسم VSCodium المثبَّت، "
                f"ثمّ أعِد تحضير .upstream وشغّل `python tests/apply/refresh_snapshot.py`:"
                f"\n       {r.stderr.decode('utf-8', 'replace').strip()[:400]}")
    # 3) و4) أسطرُ sed وundo_telemetry، بترتيب السكربت
    tele = Edit(0, None, re.compile(r"//[^/]+\.data\.microsoft\.com"), _sed_repl("//0.0.0.0"), True, True)
    for e in edits:
        if e == "telemetry":
            for rel in (sorted(only) if only is not None else _walk(tree)):
                p = os.path.join(tree, *rel.split("/"))
                text = _read(p) if os.path.isfile(p) else None
                if text is not None and tele.pattern.search(text):
                    _write_text(p, tele.apply(text))
            continue
        if not e.holds or not wanted(e.target):
            continue
        p = os.path.join(tree, *e.target.split("/"))
        if not os.path.isfile(p):
            raise VscodiumTreeError(f"prepare_vscode.sh:{e.lineno} يعدّل {e.target} وهو غائبٌ عن الشجرة" + EXTEND)
        text = _read(p)
        if text is None:
            raise VscodiumTreeError(f"prepare_vscode.sh:{e.lineno} يعدّل {e.target} وليس نصًّا UTF-8 — "
                                    "لا تُحاكى تعديلاتُ sed على ملفٍّ ثنائيّ" + EXTEND)
        _write_text(p, e.apply(text))
    return leftover


def _walk(tree):
    out = []
    for d, dirs, files in os.walk(tree):
        dirs[:] = [x for x in dirs if x not in (".git", "node_modules")]
        for f in files:
            out.append(os.path.relpath(os.path.join(d, f), tree).replace(os.sep, "/"))
    return sorted(out)


def build_from_upstream(upstream, root, files, pristine, os_name):
    """{rel: محتوى بعد prepare_vscode.sh، أو None إن حذفه} لملفّات `files`. ونهاياتُ الأسطر LF."""
    up = upstream if isinstance(upstream, Upstream) else Upstream(upstream, root)
    tmp = tempfile.mkdtemp(prefix="mihrab_vscodium_")
    try:
        for rel in files:
            c = pristine(rel)
            if c is not None:
                _write_text(os.path.join(_mk(tmp, rel)), c)
        prepare(up, root, tmp, os_name, only=set(files))
        out = {}
        for rel in files:
            p = os.path.join(tmp, *rel.split("/"))
            out[rel] = _read_lf(p) if os.path.isfile(p) else None
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def _mk(base, rel):
    p = os.path.join(base, *rel.split("/"))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    return p


def _read_lf(p):
    with open(p, encoding="utf-8", newline="") as f:
        return f.read().replace("\r\n", "\n")


# ── اللقطة: فرقٌ موحَّدٌ لكلّ نظام + فهرس ─────────────────────────────────────

def snapshot_paths(snapshot_dir):
    base = os.path.join(snapshot_dir, "vscodium")
    return base, os.path.join(base, "INDEX.json")


def write_snapshot(snapshot_dir, files, pristine, trees, commit, subs):
    """يكتب snapshot/vscodium/<نظام>.patch (فرقُ VSCodium على ملفّات الخطّة) وINDEX.json."""
    base, index_path = snapshot_paths(snapshot_dir)
    if os.path.isdir(base):
        shutil.rmtree(base)
    os.makedirs(base)
    index = {"vscodium_commit": commit, "placeholders": subs, "files": sorted(files), "removed": {}}
    for os_name in OSES:
        tree = trees[os_name]
        chunks = []
        for rel in sorted(files):
            a, b = pristine(rel), tree[rel]
            if a == b or b is None:
                continue          # الحذفُ في الفهرس لا في الفرق
            if a is None:
                raise VscodiumTreeError(f"{rel} يُنشئه VSCodium ({os_name}) — اللقطةُ لا تحمل ملفًّا جديدًا بعد" + EXTEND)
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
        for name, c in (("a", a), ("b", b)):
            _write_text(os.path.join(tmp, name), c)
        r = subprocess.run(["git", "diff", "--no-index", "--no-color", "--no-ext-diff", "-U3", "--", "a", "b"],
                           cwd=tmp, capture_output=True, env=_git_env())
        if r.returncode not in (0, 1):
            raise VscodiumTreeError(f"تعذّر فرقُ {rel}: {r.stderr.decode('utf-8', 'replace')[:200]}")
        text = r.stdout.decode("utf-8")
        text = re.sub(r"^diff --git a/a b/b$", f"diff --git a/{rel} b/{rel}", text, count=1, flags=re.M)
        text = re.sub(r"^--- a/a$", f"--- a/{rel}", text, count=1, flags=re.M)
        text = re.sub(r"^\+\+\+ b/b$", f"+++ b/{rel}", text, count=1, flags=re.M)
        return text
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def build_from_snapshot(snapshot_dir, root, files, pristine, os_name):
    """كـbuild_from_upstream لكن من اللقطة. ملفٌّ خارج الفهرس، أو إيداعٌ أو قيمٌ نائبةٌ غيرُ ما يُبنى ⇒ خطأ."""
    base, index_path = snapshot_paths(snapshot_dir)
    refresh = " — شغّل: python tests/apply/refresh_snapshot.py"
    if not os.path.isfile(index_path):
        raise VscodiumTreeError("لا snapshot/vscodium/INDEX.json" + refresh)
    with open(index_path, encoding="utf-8") as f:
        index = json.load(f)
    if index.get("vscodium_commit") != pinned_commit(root):
        raise VscodiumTreeError(f"لقطةُ VSCodium من الإيداع {str(index.get('vscodium_commit'))[:12]} لا المثبَّت" + refresh)
    if index.get("placeholders") != placeholders(root):
        raise VscodiumTreeError("لقطةُ VSCodium بُنيت بقيمٍ نائبةٍ غيرِ ما يبنيه build.sh اليوم (repo أو ORG_NAME تغيّر؟)" + refresh)
    known = set(index["files"])
    missing = [rel for rel in files if rel not in known]
    if missing:
        raise VscodiumTreeError("ملفّاتٌ في الخطّة لم تُسجَّل في لقطة VSCodium: " + " · ".join(missing[:5]) + refresh)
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
            _write_text(_mk(tmp, rel), c)
        hit = [rel for rel in touched(text) if rel in present]
        if hit:
            fd, pf = tempfile.mkstemp(prefix="mihrab_vscodium_snap_", suffix=".patch")
            with os.fdopen(fd, "w", encoding="utf-8", newline="") as f:
                f.write(text)
            try:
                r = subprocess.run(["git", "apply"] + [f"--include={h}" for h in hit] + [pf],
                                   cwd=tmp, capture_output=True, env=_git_env())
            finally:
                os.remove(pf)
            if r.returncode != 0:
                raise VscodiumTreeError(f"فرقُ لقطة VSCodium ({os_name}) لا ينطبق على اللقطة النقيّة — اللقطتان من "
                                        "تحديثين مختلفين: شغّل `python tests/apply/refresh_snapshot.py` وأودِع "
                                        "tests/apply/snapshot/ كلَّها:\n       "
                                        + r.stderr.decode("utf-8", "replace").strip()[:300])
        out = {}
        for rel in files:
            p = os.path.join(tmp, *rel.split("/"))
            out[rel] = None if rel in removed or not os.path.isfile(p) else _read_lf(p)
        return out
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def stale_snapshot(trees, snapshot_dir, root, files, pristine):
    """[(نظام، سبب)]: ما تبنيه اللقطةُ المودَعة غيرُ ما بُني من `.upstream` (‏`trees`) — فـCI يقيس شجرةً قديمة.

    المحاكاةُ تتغيّر (سطرُ sed صار يُقرأ، أو شرطٌ صحّ) واللقطةُ لا تتغيّر معها إلّا بـrefresh_snapshot.py: وكلا
    الوضعين أخضر، كلٌّ على شجرته. فمن عنده `.upstream` يقارن، والفرقُ أحمر."""
    out = []
    for os_name, tree in trees.items():
        try:
            snap = build_from_snapshot(snapshot_dir, root, files, pristine, os_name)
        except VscodiumTreeError as e:
            out.append((os_name, str(e).splitlines()[0]))
            continue
        diff = [rel for rel in files if snap.get(rel) != tree.get(rel)]
        if diff:
            out.append((os_name, f"ملفّاتٌ تختلف: {len(diff)}، أوّلُها {diff[0]}"))
    return out


def build_trees_checked(up, root, files, pristine, snapshot_dir, snap_pristine):
    """{نظام: شجرة} من `.upstream` — ويرفع إن لم تكن اللقطةُ المودَعة ما يُبنى اليوم: فرقُ VSCodium (‏stale_snapshot)،
    أو ملفٌّ نقيٌّ مودَع (‏`snap_pristine`) غيرُ ما في المنبع. فـCI، وهو يقرأ اللقطة، يقيس ما يقيسه المحلّيّ."""
    trees = {o: build_from_upstream(up, root, files, pristine, o) for o in OSES}
    stale = stale_snapshot(trees, snapshot_dir, root, files, pristine)
    drift = [rel for rel in files if snap_pristine(rel) != pristine(rel)]
    if drift:
        stale.append(("VS Code النقيّ", f"ملفّاتٌ في اللقطة غيرُ ما في المنبع أو غائبةٌ عن أحدهما: {len(drift)}، "
                                        f"أوّلُها {drift[0]}"))
    if stale:
        raise VscodiumTreeError("لقطةُ L1 غيرُ ما يُبنى من .upstream (" + " · ".join(f"{o}: {why}" for o, why in stale)
                                + ") — وCI يقرأ اللقطة فيقيس شجرةً غيرَ ما يُبنى. حدِّثها وأودِعها: "
                                "python tests/apply/refresh_snapshot.py")
    return trees


# ── للمساهم: شجرةُ VSCodium كاملةً على شوكة vscode ───────────────────────────

def main(argv, root=None):
    import argparse
    import pathlib
    ap = argparse.ArgumentParser(description="يطبّق ما يفعله prepare_vscode.sh على شوكة vscode نظيفة [L1-01]")
    ap.add_argument("--materialize", required=True, metavar="DIR", help="شوكةُ vscode على العقدة المثبَّتة، بلا تعديل")
    ap.add_argument("--os", required=True, choices=OSES)
    ap.add_argument("--upstream", metavar="DIR", help="مجلّدُ .upstream (الافتراض: .upstream في جذر المستودع)")
    a = ap.parse_args(argv)
    root = root or next(str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file())
    try:
        up = Upstream(os.path.abspath(a.upstream) if a.upstream else os.path.join(root, ".upstream"), root)
        want = _json(root, "upstream.json")["vscode"]["commit"]
        r = subprocess.run(["git", "-C", a.materialize, "rev-parse", "HEAD"], capture_output=True, env=_git_env())
        head = r.stdout.decode().strip()
        if r.returncode != 0 or head != want:
            raise VscodiumTreeError(f"{a.materialize} ليس شوكةَ vscode على العقدة المثبَّتة {want[:12]} (HEAD: {head[:12] or '؟'}) — "
                                    f"ابدأ منها: git -C {a.materialize} checkout -b <فرعك> {want}")
        st = subprocess.run(["git", "-C", a.materialize, "status", "--porcelain"], capture_output=True, env=_git_env())
        if st.stdout.strip():
            raise VscodiumTreeError(f"{a.materialize} فيه تعديلاتٌ غيرُ مودَعة — أودِعها أو خبّئها "
                                    f"(git -C {a.materialize} stash -u) ثمّ أعِد")
        leftover = prepare(up, root, a.materialize, a.os)
    except VscodiumTreeError as e:
        print(f"❌ {e}", file=sys.stderr)
        return 1
    if leftover:
        print(f"⚠️  ما لم يُحاكَ ({len(leftover)}) — ملفّاتُه هنا كما في VS Code النقيّ لا كما تُبنى، فلا تولِّد رقعةً عليها:")
        for line in leftover:
            print(f"   {line}")
    print(f"✅ شجرةُ VSCodium ({a.os}، إيداع {up.commit[:12]}) في {a.materialize}. أودِعها أساسًا، ثمّ اكتب تعديلَك فوقها وأودِعه:\n"
          f"   git -C {a.materialize} add -A\n"
          f"   git -C {a.materialize} commit -qm 'vscodium {a.os}'\n"
          f"   git -C {a.materialize} tag -f vscodium-base-{a.os}\n"
          f"   … ثمّ (‏--output بمسارٍ **مطلق**: بعد -C يُقرأ النسبيُّ من الشوكة): git -C {a.materialize} diff "
          f"--output={os.path.join(root, 'patches', 'core', '0NN-<اسم>.patch')} "
          f"vscodium-base-{a.os}..HEAD -- src/")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
