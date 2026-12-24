# -*- coding: utf-8 -*-
"""جذرُ المستودع في ملفّات الطقم: كلُّ ملفٍّ يحسبه بالبحث عن `upstream.json` لا بعدّ
المستويات، وكلُّ صعودٍ مسموحٍ معلَنٌ في `CLIMB_ALLOWED` بسببٍ مكتوب [TST-02].

يقرأ `.py` و`.mjs` و`.js` و`.cjs` و`.sh` وحدها، بأنماطه الثلاثة (‏`*.*js` يغطّي `.js` و`.mjs` و`.cjs`)،
ويتخطّى اللقطة `tests/apply/snapshot/`.

منقولٌ من نقطة الدخول، ومعه `CLIMB_ALLOWED`، ويعرّف `HERE` بنفسه ليسأل git عن جذر الشجرة، ورسالتاه
تسمّيان ملفَّ القائمة الجديد، و`_git_top` يأخذ مُشغِّلَه وسيطًا ليُختبر بـgit مزيَّف [TST-04]. يكتشفه L0 (‏`_discover`) بلا سطرِ استيراد.
تشغيلُه وحدَه: ‏`python tests/static/lint_patchers.py --module rules.repo_root` (نحو ربع دقيقة).
"""
import inspect
import os
import re
import subprocess
import sys

from lint_checks._framework import ROOT, _read, check

PATTERNS = ("tests/**/*.py", "tests/**/*.*js", "tests/**/*.sh")
# ‏مجلّدُ هذا الملفّ: منه يسأل الفحصُ git عن جذر شجرة العمل.
HERE = os.path.dirname(os.path.abspath(__file__))


# ── جذرُ المستودع بالبحث لا بالعدّ [TST-02] (من نقطة الدخول)
# صعودٌ بالعدّ مسموحٌ به تحت `tests/`، بسببٍ مكتوب. المفتاح (الملفّ، نصٌّ من السطر)، والإعفاءُ
# للمقطع المطابَق **داخل** ذلك النصّ وحده، لا للسطر كلِّه: صعودٌ آخرُ في السطر نفسِه يُرى. والمدخلُ
# الذي لم يعد يطابق شيئًا يُفشِل الفحص، فلا تبقى القائمةُ تغطّي ما زال.
CLIMB_ALLOWED = {
    ("tests/run.sh", '"$HERE/../.upstream/'):
        "المشغّلُ في جذر tests/ ويبقى فيه بعد النقل؛ `..` منه هو جذرُ المستودع دائمًا",
    ("tests/run.sh", '"$HERE/../extensions/'):
        "المشغّلُ في جذر tests/ ويبقى فيه بعد النقل؛ `..` منه هو جذرُ المستودع دائمًا",
    ("tests/bundle/check_injected.py", "os.path.dirname(os.path.dirname(_apps[0]))"):
        "يصعد داخل حزمة التطبيق المبنيّة (‏resources/app ← الجذر المُوزَّع)، لا داخل المستودع",
    ("tests/docs/site_guard/core.py", "DOCS_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))"):
        "‏site_guard حزمةٌ فرعيّةٌ من docs/ تنتقل معها؛ أبوها هو docs/ أينما كانت",
    ("tests/docs/dl_sandbox.js", "'data-base' ? '..'"):
        "قيمةُ سِمةٍ في DOM وهميّ (‏data-base لصفحةٍ في مجلّدٍ فرعيّ)، لا مسارُ ملفّ",
    ("tests/docs/site_guard/guides.py", 'if joined == ".." or joined.startswith("../"):'):
        "يحلّ رابطَ href داخل مخرَج الموقع كما يحلّه المتصفّح ويرفض ما خرج منه، لا يصعد في المستودع",
    ("tests/docs/site_guard/guides.py", 'if path.endswith("/") or path in ("", ".", ".."):'):
        "رابطُ href ينتهي بمجلّدٍ فيُكمَل بـ index.html كما يفعل المضيف، لا مسارُ ملفٍّ في المستودع",
    ("tests/docs/test_render_md.py", 'DOCS_BASE = ".."'):
        "أصلُ الموقع من صفحةٍ في التوثيق كما يمرّره build.py إلى render_md لروابط الصور، لا مسارُ ملفّ",
    ("tests/meta/mutation.mjs", '!r.split("/").includes("..")'):
        "يرفض `..` في مسارات الطفرات، لا يصعد بها",
    ("tests/meta/mutants_spec.py", 'all(p not in ("", os.curdir, os.pardir) for p in gf.split("/"))'):
        "يرفض الصعودَ في `guardFile` كي لا يكتب `--fix` خارج مجلّد المُصابات، لا يصعد به",
    ("tests/static/test_lint_framework.py", 'js(m("a", os.pardir + "/x.py"))'):
        "حارسٌ مزيَّفٌ يصعد في حالةِ اختبارٍ لذلك الرفض، لا مسارٌ يُفتَح",
    ("tests/meta/mutation.mjs", '.replace("$HERE/../", "")'):
        "يحوّل نصَّ run.sh (‏`$HERE/../extensions/…`) إلى مسارٍ من الجذر، لا يصعد بنفسه",
    ("tests/static/test_urls.py", '(os.pardir, "bin", "bash.exe"), (os.pardir, os.pardir, "bin", "bash.exe")'):
        "يصعد من مجلّد git.exe المثبَّت إلى bash.exe بجواره، لا داخل المستودع",
    ("tests/static/test_cloudflare_job.py", '(os.pardir, "bin", "bash.exe"), (os.pardir, os.pardir, "bin", "bash.exe")'):
        "يصعد من مجلّد git.exe المثبَّت إلى bash.exe بجواره، لا داخل المستودع",
    ("tests/static/test_app_deploy.py", '(os.pardir, "bin", "bash.exe"), (os.pardir, os.pardir, "bin", "bash.exe")'):
        "يصعد من مجلّد git.exe المثبَّت إلى bash.exe بجواره، لا داخل المستودع",
    ("tests/static/test_inno_updater.py", '(os.pardir, "bin", "bash.exe"), (os.pardir, os.pardir, "bin", "bash.exe")'):
        "يصعد من مجلّد git.exe المثبَّت إلى bash.exe بجواره، لا داخل المستودع",
    ("tests/journeys/harness.mjs", 'export { CDP, flagOrExit, sleep } from "../runtime/harness.mjs"'):
        "استيرادٌ ثابتٌ في موضعٍ واحد: نقلُ المجلّد يُسقطه عند التحميل بصوت، في journal.test.mjs قبل أيّ رحلة",
    ("tests/journeys/harness.mjs", 'export { BUSY_REASON, portBusy } from "../runtime/ports.mjs"'):
        "استيرادٌ ثابتٌ في موضعٍ واحد: نقلُ المجلّد يُسقطه عند التحميل بصوت، في journal.test.mjs قبل أيّ رحلة",
    ("tests/static/lint_checks/_framework.py", "os.path.dirname(os.path.dirname(os.path.realpath(git)))"):
        "يصعد من git.exe المثبَّت إلى جذر Git لإيجاد bash.exe، لا داخل المستودع",
    ("tests/static/lint_checks/patches/core/mihrabSettingsMirror_ts.py", "joinPath(dirname(dirname(machineSettings)), 'mihrab-settings')"):
        "نصٌّ من شيفرة المنتج يُبحث عنه: مجلّدُ بيانات الخادم على جهاز المستخدم، لا مسارٌ في المستودع",
}


def _git_top(run=subprocess.run):
    """⇒ (جذرُ شجرة العمل، None)، أو (None، السبب) حين لا شجرةَ تُطابَق: لا git على المسار، أو خارجه (نسخةٌ مؤقّتة).
    وأيُّ رفضٍ آخر (‏dubious ownership) يحمرّ لا يُتخطّى. و`run` لاختبارٍ يزيّف git."""
    env = dict(os.environ, LC_ALL="C", LANGUAGE="C")
    try:
        r = run(["git", "-C", HERE, "rev-parse", "--show-toplevel"], capture_output=True, text=True, env=env)
    except FileNotFoundError:
        return None, "لا git على المسار"
    if r.returncode == 0:
        return r.stdout.strip(), None
    assert "not a git repository" in r.stderr, (
        "git rev-parse رفض: %s — لم يُطابَق الجذرُ بشجرة العمل [TST-02]" % r.stderr.strip())
    return None, "خارج git"


@check("جذرُ المستودع بالبحث عن upstream.json لا بعدّ المستويات [TST-02]",
       pattern=PATTERNS)
def _tests_root_by_search():
    """لا ملفَّ تحت `tests/` يبلغ جذرَ المستودع أو مجلّدًا شقيقًا بعدّ `..`.

    نقلُ ملفٍّ مستوًى واحدًا (‏`static/` ← `L0-static/…`) يكسر كلَّ صعودٍ بالعدّ بصمت: المسارُ
    يُحسَب، ويشير إلى مجلّدٍ آخر، وكثيرٌ من الفحوص يتخطّى حين لا يجد ملفَّه. فالجذرُ يُحسَب في كلّ
    ملفٍّ بأوّل أبٍ فيه `upstream.json`، وكلُّ مسارٍ آخر يُبنى منه (‏`join(ROOT, "tests", …)`).
    ولا ملفَّ مشتركًا لذلك عمدًا: استيرادُه نفسُه يحتاج مسارًا نسبيًّا، فيعود العدُّ في سطر الاستيراد.

    شاهدُ التفعيل: كلُّ إسنادٍ لـ`ROOT` يُشتقّ من موضع الملفّ (‏`HERE`، `__file__`،
    `import.meta`) يبحث عن `upstream.json` في **شيفرته** لا في تعليقه، ويُرى منها في `.py` و`.mjs`
    كليهما، ويُرى بحثُ الصدفة في `.sh`: ماسحٌ يُسقط امتدادًا بعطبٍ يحمرّ. و`ROOT` الثابتُ في اختبار
    وحدةٍ (‏`dump_norm.test.mjs`: مسارٌ مُختلَق) ليس صعودًا فلا يُعَدّ.

    والبحثُ يقف عند أقرب `upstream.json`، وشجراتُ العمل تقع داخل نسخة المالك (‏`.claude/worktrees/`).
    فشجرةٌ بلا العلامة كانت ستختبر نسخةَ المالك فوقها بلا خطأ؛ لذلك يُطابَق الجذرُ بجذر git.

    سطورُ هذا الفحص نفسِه وقائمةِ `CLIMB_ALLOWED` تُستثنى من المسح: فيها الأنماطُ التي يبحث عنها.

    **حدودُه** (صيغٌ معروفة لا برهان): يرى الجملةَ الملفوفة على أسطر، والاسمَ المُسنَد من موضع الملفّ
    (‏`D = dirname(…)` ثمّ `dirname(D)`). ولا يرى ما يمرّ عبر ثابتٍ أو حسابٍ أو دالّة: ‏`UP = '../..'`
    ثمّ `resolve(HERE, UP)`، ‏`list(…parents)[1]`، ‏`HERE.split(sep).slice(0, -2)`. مطاردتُها بأنماطٍ
    أكثر تكلّف أكثرَ ممّا تنفع؛ والمراجعةُ تراها. وما داخل نصٍّ متعدّد الأسطر (‏`${…}` في قالبٍ ممتدّ)
    يُفحص للصعود سطرًا سطرًا ولا يُضمّ. والنثرُ في docstring أو قالب يُفحص كالشيفرة، وكذلك جسمُ
    heredoc في الصدفة: المثالُ التاريخيّ مكانُه تعليقُ `#`/`//`، والمقصودُ منه في CLIMB_ALLOWED.

    **النطاقُ مجمَّد**: صيغةٌ جديدةٌ لا يراها الفحص تُضاف إلى «حدوده» أعلاه أو إلى CLIMB_ALLOWED، لا
    إلى الماسح. كلُّ جولةٍ وسّعت الماسحَ أصلحت عطبًا وكشفت التالي (مراجعةُ الجولات ٣–٥).
    """
    # ‏أوّلًا جذرُ git: في الحالة التي وُضع لها (شجرةُ عملٍ بلا `upstream.json` داخل نسخة المالك) يمسح
    # الفحصُ ملفّاتِ المالك، فلو جاء آخرًا لاختبأ السببُ وراء فشلٍ لا علاقةَ له به.
    # ‏البحثُ يتجاوز شجرةً بلا علامةٍ إلى النسخة فوقها، فيُفحَص أنّ جذرَ git ليس **تحت** الجذر المحسوب.
    # والعكسُ سليم: مستودعُنا مجلّدٌ داخل مستودعٍ أكبر (‏subtree) جذرُ git فيه **فوق** جذرنا. ولا يحمي
    # هذا إلّا تشغيلاتِ L0؛ السكربتُ المُشغَّل وحده لا يُفحَص.
    top, why = _git_top()
    if top is None:
        print(f"       ⏭️  {why}: لم يُطابَق الجذرُ بشجرة العمل [TST-02]")
    else:
        t = os.path.normcase(os.path.realpath(top))
        r = os.path.normcase(os.path.realpath(ROOT))
        # ‏قرصان مختلفان (‏subst، أو نقلٌ عبر junction): لا يكون أحدُهما تحت الآخر، و`commonpath` يرمي.
        below = (t != r and os.path.splitdrive(t)[0] == os.path.splitdrive(r)[0]
                 and os.path.commonpath([t, r]) == r)
        assert not below, ("الجذرُ بالبحث %s ليس جذرَ git %s بل فوقه — شجرةُ عملٍ بلا upstream.json تختبر "
                           "النسخةَ فوقها [TST-02]" % (ROOT, top))
    # ‏git مزيَّف: رفضٌ لسببٍ آخر يحمرّ بنصّه، و«خارج git» وغيابُه عن المسار وحدَهما يُتخطّيان.
    def asked(text=None):
        def run(*_a, **_k):
            if text is None:
                raise FileNotFoundError("git")
            return subprocess.CompletedProcess([], 128, "", text)
        try:
            return _git_top(run)
        except (AssertionError, OSError) as e:
            return f"{type(e).__name__}: {e}"
    me = "‏`_git_top` (‏tests/static/lint_checks/rules/repo_root.py)"
    got = asked("fatal: not a git repository (or any of the parent directories): .git\n")
    assert got == (None, "خارج git"), (
        f"{me} لا يتخطّى «not a git repository» بـ«خارج git»: {got} — فيحمرّ الفحصُ في كلّ نسخةٍ مؤقّتة [TST-02]")
    got = asked()
    assert got == (None, "لا git على المسار"), (
        f"{me} لا يتخطّى غيابَ git عن المسار: {got} — فيحمرّ الفحصُ على جهازٍ بلا git [TST-02]")
    got = asked("fatal: detected dubious ownership in repository at '/x'\n")
    assert "dubious ownership" in str(got), f"{me} يتخطّى رفضَ git لسببٍ غير «not a git repository»: {got} [TST-02]"

    # ‏أصولُ الموضع: أسماءٌ تحمل مجلّدَ الملفّ أو مسارَه. وكلُّ اسمٍ يُسنَد منها في الملفّ نفسِه
    # (‏`const D = dirname(fileURLToPath(import.meta.url))`، `P = Path(__file__).parent`) يصير أصلًا
    # هو الآخر، فلا يُفلت الصعودُ بتسمية المجلّد اسمًا غيرَ HERE. وما كان منها **مجلّدًا** (‏`dirname(`
    # أو `.parent` في إسناده) فأبوه صعود: ‏`dirname(D)`، ‏`D.parent`.
    BASE_ORIGIN = ("HERE", "__dirname", "__file__", "import.meta", "$0", "BASH_SOURCE")
    BASE_DIRS = ("HERE", "__dirname")
    ASSIGN = re.compile(r"^\s*(?:export\s+)?(?:(?:const|let|var)\s+)?([A-Za-z_$][\w$]*)\s*(?::\s*[\w.\[\]]+\s*)?=(?!=)(.*)$")
    YIELDS_DIR = re.compile(r"dirname\(|\.parent\b")
    LITERAL = re.compile(r"\"[^\"]*\"|'[^']*'|`[^`$]*`")
    DOTDOT = r"""["'`](?:\./)*\.\./"""                                         # "../…" و"./../…"

    def alt(names):
        return "(?:%s)" % "|".join(r"(?<![\w.])" + re.escape(n) + r"(?![\w$])" for n in sorted(names))

    def climbs_for(origin, dirs):
        o, d = alt(origin), alt(dirs)
        return [
            re.compile(r"dirname\([^;\n]*dirname\("),                          # dirname(… dirname(…))
            re.compile(r"dirname\((?:[\w.]+\()*\s*" + d + r"\s*\)"),            # dirname(HERE)، dirname(realpath(D))
            re.compile(r"""(["'`])\.\.\1"""),                                   # ".." مكوِّنُ مسار
            re.compile(r"new URL\(\s*" + DOTDOT),                               # new URL("../…")
            re.compile(r"""^\s*(?:import|export)\b[^;\n]*\bfrom\s*""" + DOTDOT),  # import … from "../dx/…"
            re.compile(r"\b(?:import|require)\(\s*" + DOTDOT),                  # import("../…")، require("../…")
            # ‏نسبةً إلى مجلّد العمل لا إلى الملفّ: ينكسر بالنقل وبتغيير مجلّد التشغيل كليهما.
            re.compile(r"\b(?:open|readFileSync|readFile|existsSync|statSync|readdirSync)\(\s*" + DOTDOT),
            re.compile(o + r"""[^;\n]*?["'`/\\]\.\.(?![\w.])"""),              # HERE … "../…" و"\\..\\"
            re.compile(r"\b(?:os\.(?:path\.)?)?pardir\b"),                    # os.pardir، os.path.pardir، pardir
            re.compile(r"^\s*from\s+\.\."),                                    # from ..x import y
            re.compile(r"\brsplit\(\s*os\.sep"),                                # HERE.rsplit(os.sep, 2)[0]
            re.compile(r"\bsplit\(\s*" + d + r"\s*\)\s*\[\s*0"),               # os.path.split(HERE)[0]
            re.compile(r"\.parent\s*\.parent\b|\.parents\[\s*-?\d+\s*\]|\bHERE\w*\.parent\b|"
                       + d + r"\)?\.parent\b"),                                 # pathlib
        ]
    SH_CLIMBS = [
        re.compile(r"/\.\.(?![\w.])"),                                      # …/.. أيًّا كان ما بعده
        re.compile(r"\b(?:cd|pushd)\s+\.\.(?![\w.])"),
        re.compile(r"""dirname\s+["']?\$\(\s*dirname"""),
        re.compile(r"""(?:^|[;&|]\s*|\s)(?:source|\.)\s+["']?(?:\./)*\.\./"""),  # . ../lib.sh
    ]
    ROOT_DEF = re.compile(r"^\s*(?:export\s+)?(?:(?:const|let|var)\s+)?ROOT\s*(?::\s*[\w.\[\]]+\s*)?=(?!=)(.*)$")
    FROM_HERE = re.compile(alt(BASE_ORIGIN))
    # ‏التعليقُ الذيليّ يُحذف لفحص `ROOT` وحده (كي لا يكفيه `# upstream.json` في التعليق). أمّا أنماطُ
    # الصعود فتجري على السطر كاملًا: الحذفُ يقطع ما بعد `" # "` أو `"https:// "` داخل نصٍّ فيُخفي شيفرةً.
    TAIL = {".py": re.compile(r"(?:^|\s)#\s.*$"), ".sh": re.compile(r"(?:^|\s)#\s.*$")}
    TAIL_JS = re.compile(r"(?:^|\s)//\s.*$")
    SH_SEARCH = re.compile(r"""\[\s*!?\s*-f\s+["']?\$\w+/upstream\.json""")
    JOIN_MAX = 12

    TRIPLE = re.compile(r'"""[\s\S]*?"""|' + r"'''[\s\S]*?'''")
    BARE_JS = re.compile(r"`[^`]*`")  # ‏قالبُ JS المُغلَق في سطره، بـ`${…}` أو بدونه
    ESCAPED = re.compile(r"\\.")      # ‏`"'\""`: الاقتباسُ المُهرَّب لا يُغلق نصًّا ولا يفتحه
    # ‏تعبيرٌ نمطيٌّ في JS (‏`/`/`): يُفرَّغ قبل البحث عن قالب، وإلّا ظُنّت علامتُه فتحًا.
    REGEX_JS = re.compile(r"([=(,:!&|?;{}]\s*|^\s*|\breturn\s+)/(?![/*])(?:\[[^\]\n]*\]|[^/\n\[])+/[a-z]*")
    JS_EXT = (".mjs", ".js", ".cjs")

    def scan_line(s, quotes, comment, triples):
        """⇒ (السطرُ بنصوصٍ مفرَّغة حتّى التعليق، فاتحُ نصٍّ متعدّد الأسطر أو None). يمرّ حرفًا حرفًا:
        الاقتباسُ الثلاثيّ يُرى **قبل** أن يُفرَّغ المفرد (التعبيرُ النمطيّ كان يأكل الفاتحَ فلا يُتتبَّع docstring)،
        و`#`/`//` داخل نصٍّ ليس تعليقًا. والقالبُ (‏`` ` ``) الذي لا يُغلق في سطره فاتح؛ والمفردُ غيرُ المُغلق
        يُترك (خطأُ صياغةٍ لا نصٌّ ممتدّ)."""
        out, i = [], 0
        while i < len(s):
            t = next((x for x in triples if s.startswith(x, i)), None)
            if t:
                return "".join(out), t
            if s.startswith(comment, i):
                break
            c = s[i]
            if c in quotes:
                j = s.find(c, i + 1)
                if j < 0:
                    if c == "`":
                        return "".join(out), "`"
                    break
                out.append('""')
                i = j + 1
                continue
            out.append(c)
            i += 1
        return "".join(out), None

    def physical(text, ext):
        """⇒ [(رقمُ السطر، السطرُ كاملًا، شيفرتُه بلا تعليقٍ ذيليّ، شيفرتُه بنصوصٍ مفرَّغة، داخلَ نصّ؟)]
        لكلّ سطرٍ غيرِ تعليق، و⇒ موضعَ نصٍّ متعدّد الأسطر لم يُغلق حتّى آخر الملفّ (أو None).

        تتبُّعُ النصوص متعدّدة الأسطر (‏docstring بايثون، قالبُ JS) يخدم **عدَّ الأقواس وفحوصَ رأس
        السطر وحدها**: سطرٌ داخل نصٍّ لا يفتح جملةً ولا يُسنِد ROOT. أمّا أنماطُ الصعود فتجري على كلّ
        سطرٍ أيًّا كان الظنّ، فلا يُخفي خطأُ التتبّع صعودًا. وخطؤه يُرى: نصٌّ «مفتوح» حتّى آخر الملفّ
        يحمرّ."""
        tail = TAIL.get(ext, TAIL_JS)
        out, open_by, opened_at = [], None, None
        for no, ln in enumerate(text.splitlines(), 1):
            rest, inside = ln, bool(open_by)
            if open_by:  # داخلَ نصٍّ متعدّد الأسطر: ما بعد الإغلاق شيفرة
                at = ESCAPED.sub("__", rest).find(open_by)
                if at < 0:
                    out.append((no, ln, "", "", True))
                    continue
                # ‏ما قبل الإغلاق داخلَ النصّ (‏`  ${join(HERE, "../x")}` ثمّ الإغلاق): يُفحص للصعود كذلك.
                out.append((no, rest[:at + len(open_by)], "", "", True))
                rest, open_by, inside = rest[at + len(open_by):], None, False
            s = rest.lstrip()
            # ‏التعليقُ بصيغة لغة الملفّ: ‏`**({} …)` في بايثون شيفرةٌ لا سطرُ تعليقِ JS. و`*/ const ROOT = …`
            # في JS شيفرةٌ بعد إغلاق تعليق.
            if ext in (".py", ".sh"):
                comment = s.startswith("#")
            else:
                comment = s.startswith(("//", "/*")) or (s.startswith("*") and not s.startswith("*/"))
            if comment:
                continue
            # ‏`bare`: الشيفرةُ والنصوصُ مفرَّغة، لعدّ الأقواس. المُهرَّبُ أوّلًا، ثمّ النصوصُ المُغلقة، ثمّ
            # التعليقُ الذيليّ (فـ`# see """` لا يفتح نصًّا)، ثمّ يُبحث عن نصٍّ يُفتح ولا يُغلق: يُقطع عنده،
            # فما بعده نصٌّ لا شيفرة، وقوسُه (‏`"""… url(`) لا يفتح جملة.
            bare = ESCAPED.sub("__", rest)
            if ext == ".py":
                bare, open_by = scan_line(TRIPLE.sub('""', bare), ("'", '"'), "#", ('"""', "'''"))
            elif ext in JS_EXT:
                bare, open_by = scan_line(REGEX_JS.sub(r'\1""', bare), ("'", '"', "`"), "//", ())
            else:
                bare = tail.sub("", LITERAL.sub('""', bare))
            if open_by:
                opened_at = no
            if s:
                out.append((no, rest, tail.sub("", rest), bare, inside))
        return out, (opened_at if open_by else None)

    def statements(lines):
        """⇒ [(السطرُ الأوّل، الجملةُ مضمومة، شيفرتُها مضمومة)]: الجملةُ الممتدّة على أسطرٍ ما دامت
        أقواسُها مفتوحة (‏`dirname(⏎ dirname(…))` كما يلفّه black). الأقواسُ تُعدّ **بعد تفريغ النصوص**،
        فـ`"url("` لا يفتح جملة؛ وحتّى JOIN_MAX سطرًا."""
        out, buf, cbuf, start, n, depth = [], "", "", 0, 0, 0
        for no, raw, code, bare, _inside in lines:
            if not n:
                start, buf, cbuf = no, raw, code
            else:
                buf += " " + raw.strip()
                cbuf += " " + code.strip()
            n += 1
            depth += bare.count("(") - bare.count(")")
            if depth > 0 and n < JOIN_MAX:
                continue
            out.append((start, buf, cbuf))
            n, depth = 0, 0
        if n:
            out.append((start, buf, cbuf))
        return out

    own = os.path.abspath(__file__)
    src = _read(own).splitlines()
    a = src.index("CLIMB_ALLOWED = {")
    own_skip = set(range(a + 1, src.index("}", a) + 2))
    body, first = inspect.getsourcelines(sys._getframe().f_code)
    own_skip.update(range(first, first + len(body)))

    base = os.path.join(ROOT, "tests")
    snapshot = os.path.join(base, "apply", "snapshot") + os.sep
    bad, used, roots = {}, set(), {".py": 0, ".mjs": 0, ".sh": 0}
    # ‏os.walk لا glob: ‏glob يُسقط المجلّداتِ المخفيّة (‏`tests/.x/`) بصمت. ولا تخطّيَ «للثنائيّ»:
    # كلُّ ملفٍّ بهذه الامتدادات نصٌّ يُقرأ UTF-8 (‏regex-richness.cjs فيه NUL ويُقرأ)، وما لا يُقرأ يحمرّ.
    for path in sorted(os.path.join(d, f) for d, _, fs in os.walk(base) for f in fs):
        ext = os.path.splitext(path)[1]
        if path.startswith(snapshot) or ext not in (".py", ".mjs", ".js", ".cjs", ".sh"):
            continue
        rel = os.path.relpath(path, ROOT).replace(os.sep, "/")
        keys = [k for k in CLIMB_ALLOWED if k[0] == rel]
        lines, unclosed = physical(_read(path), ext)
        lines = [x for x in lines if not (path == own and x[0] in own_skip)]
        if unclosed and not (path == own and unclosed in own_skip):
            bad[(rel, unclosed, "str")] = ("%s:%d: نصٌّ متعدّد الأسطر «مفتوح» حتّى آخر الملفّ — تتبُّعُ النصوص "
                                           "ضلّ، ففحوصُ رأس السطر بعده عمياء" % (rel, unclosed))
        code_lines = [x for x in lines if not x[4]]
        # ‏فحصُ ROOT وتتبّعُ الأسماء على كلّ سطرٍ غيرِ تعليق كذلك: خطآن في تتبّع النصوص يتعادلان في آخر
        # الملفّ فلا يراهما شاهدُ «المفتوح»، وما بينهما شيفرةٌ ظُنّت نصًّا. إصابةٌ زائدةٌ في docstring
        # تحمرّ ظاهرةً، واسمٌ زائدٌ يزيد الأنماطَ فقط؛ فلا يُعمي خطأُ التتبّع فحصًا، بل يمسّ الضمَّ وحده.
        any_lines = [(n_, c_ or r_) for n_, r_, c_, _b, _i in lines]

        origin, dirs = set(BASE_ORIGIN), set(BASE_DIRS)
        for _ in range(3):  # سلاسلُ الأسماء: D من import.meta، ثمّ E من D …
            o = re.compile(alt(origin))
            for _no, c in any_lines:
                m = ASSIGN.match(c)
                # ‏النصوصُ الحرفيّة تُفرَّغ: ‏`{ "$HERE": "tests" }` نصٌّ لا موضعُ ملفّ.
                if m and m.group(1) != "ROOT" and o.search(LITERAL.sub('""', m.group(2))):
                    origin.add(m.group(1))
                    if YIELDS_DIR.search(m.group(2)) or re.fullmatch(r"\s*" + alt(dirs) + r"\s*;?\s*", m.group(2)):
                        dirs.add(m.group(1))
        pats = climbs_for(origin, dirs) + (SH_CLIMBS if ext == ".sh" else [])
        joined = statements(code_lines)

        # ‏إسنادُ ROOT: على الجملة المضمومة (‏`ROOT = next(⏎ …)` كما يلفّه black)، وعلى كلّ سطرٍ فعليّ
        # كذلك (سطرٌ ضُمَّ خطأً إلى جملةٍ قبله لا يغيب). ويُعدّ الموضعُ مرّةً واحدة.
        seen_roots = set()
        if ext != ".sh":  # في الصدفة يُسنَد الجذرُ ثمّ تصعد به حلقةٌ يراها SH_SEARCH
            for no, code in [(n_, c_) for n_, _r, c_ in joined] + any_lines:
                m = ROOT_DEF.match(code)
                if not (m and FROM_HERE.search(m.group(1))) or no in seen_roots:
                    continue
                seen_roots.add(no)
                if "upstream.json" in m.group(1):
                    roots[ext] = roots.get(ext, 0) + 1
                else:
                    bad[(rel, no, "root")] = "%s:%d: ROOT لا يبحث عن upstream.json" % (rel, no)
        if ext == ".sh":
            roots[".sh"] += sum(1 for _n, c in any_lines if SH_SEARCH.search(c))
        # ‏أنماطُ الصعود على **كلّ** سطرٍ غيرِ تعليق (داخلَ نصٍّ أو لا) وعلى الجملة المضمومة: الأوّلُ يرى ما
        # في رأس السطر (‏`from "../"`) ولا يعميه خطأُ تتبّع النصوص، والثاني ما لُفَّ على أسطر.
        for no, text in [(n_, r_) for n_, r_, _c, _b, _i in lines] + [(n_, r_) for n_, r_, _c in joined]:
            for pat in pats:
                for hit in pat.finditer(text):
                    # الإعفاءُ للمقطع المطابَق داخل **أيِّ** ظهورٍ للمفتاح في السطر، لا للسطر كلِّه.
                    cover = [k for k in keys
                             for at in (x.start() for x in re.finditer(re.escape(k[1]), text))
                             if at <= hit.start() and hit.end() <= at + len(k[1])]
                    if cover:
                        used.update(cover)
                    else:
                        bad.setdefault((rel, no, "climb"), "%s:%d: %s" % (rel, no, text.strip()[:90]))
    blind = [e for e, n in roots.items() if n < 1]
    assert not blind, ("لا إسنادَ لـROOT يبحث عن upstream.json في %s تحت tests/ — البحثُ لا يرى شيئًا%s [TST-02]"
                       % ("، ".join(blind),
                          " (بحثُ الصدفة اليومَ في tests/static/test_curl_shim.sh وحده: هل أُعيدت كتابتُه؟)"
                          if ".sh" in blind else ""))
    stale = sorted(set(CLIMB_ALLOWED) - used)
    assert not stale, ("مدخلٌ في CLIMB_ALLOWED (‏tests/static/lint_checks/rules/repo_root.py) لا يطابق شيئًا: "
                       + " ؛ ".join("%s ‹%s›" % k for k in stale) + " — احذفه [TST-02]")
    assert not bad, ("صعودٌ بعدّ المستويات تحت tests/ (ينكسر بصمتٍ حين يُنقل الملفّ): "
                     + " ؛ ".join(bad.values()) + " — ابحث عن upstream.json: "
                     "`ROOT = next((str(p) for p in …parents if (p / \"upstream.json\").is_file()), None) "
                     "or sys.exit(…)` (وفي JS ‏`statSync(…)?.isFile()`) ثمّ join(ROOT, \"tests\", …)، "
                     "أو أضِف المسموحَ إلى CLIMB_ALLOWED (‏tests/static/lint_checks/rules/repo_root.py) بسببٍ مكتوب. ومثالٌ نثريّ في docstring أو قالب يُفحص "
                     "كالشيفرة: أعِد صياغتَه أو انقله إلى تعليق `#`/`//` [TST-02]")
