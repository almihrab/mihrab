# -*- coding: utf-8 -*-
"""سجلُّ المُصابات: ملفٌّ لكلّ حارس، ومحمِّلٌ واحدٌ يجمعها [TST-05].

كان السجلُّ ملفًّا واحدًا (`tests/meta/mutants.json`، نحو 1800 مُصاب) يُلحِق به كلُّ طلبِ دمجٍ
مُصاباتِه في ذيله، فيتعارض كلُّ طلبَين مفتوحَين معًا: 32 من آخر 33 طلبًا مدموجًا لمسته (قِيس
2026-12-10). فصار لكلّ حارسٍ ملفُّه في مرآةٍ لمساره من جذر المستودع:

    tests/meta/mutants/_meta.json                          ← ‏`_description` و`_contract` و`uncovered*`
    tests/meta/mutants/tests/static/lint_patchers.py.json  ← مُصاباتُ هذا الحارس، مصفوفة
    tests/meta/mutants/tests/static/lint_checks/build/patch_config_folder.py.json  ← حارسُها lint_patchers.py --module build.patch_config_folder
    tests/meta/mutants/extensions/mihrab-welcome/accent-color.test.js.json

**والترتيبُ داخل الملفّ ثابت**: بالملفّ المُصاب (‏`file`) ثمّ المعرّف (‏`id`). فالإضافاتُ تقع حيث
موضعُها لا في الذيل كلُّها، ومُصاباتُ الملفّ الواحد كتلةٌ واحدة يقرؤها من يعدّله.

يرفض المحمِّلُ — فيحمرّ فحصُ العقد [TST-05] في L0، و`mutant_anchors.py` في CI، و`mutation.mjs`
(محمِّلُ node يرفض كلَّ ذلك عدا الترتيب):
  · معرّفًا مكرَّرًا عبر الملفّات، أو مُصابًا في ملفّ حارسٍ غيرِ حارسه؛
  · ملفًّا غيرَ مرتَّب، أو فارغًا، أو ليس مصفوفة؛ أو ملفًّا لا ينتهي بـ`.json` في المجلّد (بقايا تعارض)؛
  · ‏`_meta.json` غائبًا أو فيه `mutants`؛ أو `tests/meta/mutants.json` (الشكلَ القديم) حاضرًا؛
  · خطّةَ `--fix` لم تتمّ (انقطع وهو ينقل: يُتمّها `--fix` التالي)؛
  · مفتاحًا لا يعرفه أحد (‏`platfrom` خطأً يُتجاهَل فيُزرع المُصابُ حيث لا يُقاس)، أو `platform` غيرَ النصّ "linux" [T196].

    python tests/meta/mutants_spec.py          # يتحقّق
    python tests/meta/mutants_spec.py --fix    # يضع كلَّ مُصابٍ في ملفّ حارسه ويرتّب (وبعد حلّ تعارضٍ فيها)

و`--fix` لا يقرأ الملفَّ القديم: فرعٌ فُتح قبل التقسيم يُرحَّل بـ`migrate_mutants.py --branch` (‏tests/README.md).
"""
import hashlib
import json
import os
import pathlib
import sys

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات

# المسارُ النسبيُّ بفاصل `/`: هكذا يذكره كلُّ استثناءٍ في L0 (بادئةً لا اسمَ ملفّ).
DIR = "tests/meta/mutants"
META = "_meta.json"
# مجلّدُ الكتابة المؤقّتة لـ`fix` (خارج DIR فلا يقرؤه المحمِّلُ مُصاباتٍ)، وخطّتُه تُكتب فيه آخرًا: ما دامت
# الخطّةُ فيه فـ`fix` انقطع بعد أن بدأ ينقل، والتشغيلُ التالي يُتمّه.
FIXING = "tests/meta/.mutants-fixing"
PLAN = "plan.json"
# الشكلُ القديم: ملفٌّ واحد. يُرفَض وجودُه — إعادةُ أساسِ فرعٍ قديمٍ تُبقيه فتضيع مُصاباتُه بصمت.
LEGACY = "tests/meta/mutants.json"
# مفاتيحُ المُصاب. و`platform` [T196]: مُصابٌ لا يقيسه حارسُه إلّا على تلك المنصّة (صلاحيّاتُ لينكس، dash) —
# يُتخطّى في غيرها «لم يُزرَع (مُعلَن)» لا أخضرَ كاذبًا، ولا يُغطّي حارسَه هناك.
KEYS = {"id", "guardFile", "guard", "file", "old", "new", "expect", "why", "sec", "requires", "platform"}
PLATFORMS = {"linux"}


class SpecError(Exception):
    pass


def path_for(guard_file):
    """⇒ المسارُ النسبيُّ لملفّ مُصابات الحارس `guard_file`."""
    return f"{DIR}/{guard_file}.json"


def order_key(m):
    return (m["file"], m["id"])


def _dump(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2) + "\n"


def _files(root):
    """⇒ [(مسارٌ نسبيّ، مسارٌ مطلق)] لكلّ ملفٍّ تحت المجلّد عدا `_meta.json`، مرتَّبة."""
    base = os.path.join(root, *DIR.split("/"))
    if not os.path.isdir(base):
        raise SpecError(f"لا مجلّد {DIR}")
    out = []
    for d, _, names in os.walk(base):
        for n in names:
            full = os.path.join(d, n)
            rel = os.path.relpath(full, root).replace(os.sep, "/")
            if rel != f"{DIR}/{META}":
                out.append((rel, full))
    return sorted(out)


def _no_constant(name):
    raise ValueError(f"‏{name} ليس JSON")  # كما يرفضه JSON.parse في محمِّل node


def _read_json(full, rel):
    try:
        with open(full, encoding="utf-8") as f:
            return json.load(f, parse_constant=_no_constant)
    except (OSError, ValueError) as e:
        raise SpecError(f"{rel}: لا يُقرأ JSON — {e}") from None


def load(root=ROOT, *, check_order=True):
    """⇒ السجلُّ بشكله القديم: `_meta.json` ومعه `mutants` (كلُّ الملفّات بترتيب مساراتها).

    يرفع `SpecError` على أيّ مخالفةٍ للعقد أعلاه."""
    if os.path.exists(os.path.join(root, *LEGACY.split("/"))):
        raise SpecError(f"{LEGACY} موجود — السجلُّ صار ملفًّا لكلّ حارس تحت {DIR}/، وما فيه لا يقرؤه أحد. "
                        f"فرعٌ قديمٌ بعد إعادة الأساس أو الدمج: python tests/meta/migrate_mutants.py --branch "
                        f"<رأسُ الفرع قبلها: ORIG_HEAD بعدها مباشرةً، أو من git reflog> — الوصفةُ في "
                        f"tests/README.md (سجلُّ المُصابات)")
    if os.path.isfile(os.path.join(root, *FIXING.split("/"), PLAN)):
        raise SpecError(f"‏`--fix` انقطع وهو ينقل (خطّتُه في {FIXING}/) — أعِد `python tests/meta/mutants_spec.py "
                        f"--fix` فيُتمّه")
    meta_full = os.path.join(root, *DIR.split("/"), META)
    if not os.path.isfile(meta_full):
        raise SpecError(f"لا {DIR}/{META}")
    spec = _read_json(meta_full, f"{DIR}/{META}")
    if not isinstance(spec, dict) or "mutants" in spec:
        raise SpecError(f"{DIR}/{META} يجب أن يكون كائنًا بلا `mutants` — المُصاباتُ في ملفّات حرّاسها")
    mutants, owner, bad = [], {}, []
    for rel, full in _files(root):
        if not rel.endswith(".json"):
            bad.append(f"{rel}: ليس ‎.json‎ — لا يقرؤه أحد (بقايا تعارض؟ احذفه)")
            continue
        arr = _read_json(full, rel)
        if not isinstance(arr, list) or not arr or not all(isinstance(m, dict) for m in arr):
            bad.append(f"{rel}: ليس مصفوفةَ مُصاباتٍ غيرَ فارغة")
            continue
        for m in arr:
            mid, gf = m.get("id"), m.get("guardFile")
            if not isinstance(mid, str) or not isinstance(gf, str) or not isinstance(m.get("file"), str):
                bad.append(f"{rel}: مُصابٌ بلا `id`/`guardFile`/`file` نصّيّة: {mid!r}")
                continue
            if path_for(gf) != rel:
                bad.append(f"{rel}: ‏`{mid}` حارسُه {gf} — مكانُه {path_for(gf)}")
            unknown = sorted(set(m) - KEYS)
            if unknown:
                bad.append(f"{rel}: ‏`{mid}` فيه مفتاحٌ مجهول {', '.join(unknown)} — يُتجاهَل بصمت")
            if "platform" in m and (not isinstance(m["platform"], str) or m["platform"] not in PLATFORMS):
                bad.append(f"{rel}: ‏`{mid}` ‏`platform` = {m['platform']!r} — لا يُقبَل إلّا {', '.join(sorted(PLATFORMS))}")
            if "old" in m and m["old"] == m.get("new"):
                bad.append(f"{rel}: ‏`{mid}` ‏`old` و`new` فيه سواء — لا يزرع شيئًا")
            if mid in owner:
                bad.append(f"معرّفٌ مكرَّر `{mid}`: في {owner[mid]} و{rel}")
            owner.setdefault(mid, rel)
        keys = [order_key(m) for m in arr if isinstance(m.get("id"), str) and isinstance(m.get("file"), str)]
        if check_order and keys != sorted(keys):
            bad.append(f"{rel}: غيرُ مرتَّبٍ بـ`file` ثمّ `id` — أصلِحه بـ`python tests/meta/mutants_spec.py --fix`")
        mutants.extend(arr)
    if bad:
        raise SpecError("سجلُّ المُصابات مخالفٌ لعقده [TST-05]:\n  " + "\n  ".join(bad))
    spec["mutants"] = mutants
    return spec


def _safe_guard(gf):
    """حارسٌ مسارُه نسبيٌّ داخل المستودع: لا صعودَ إلى الأب ولا مطلقٌ ولا فاصلُ ويندوز — وإلّا كتب `fix` خارج
    المجلّد — ولا اسمُه `_meta` (ملفُّه `_meta.json` نفسُه)."""
    return ("\\" not in gf and ":" not in gf and path_for(gf) != f"{DIR}/{META}"
            and all(p not in ("", os.curdir, os.pardir) for p in gf.split("/")))


def _sha(full):
    """⇒ بصمةُ الملفّ، أو None إن غاب."""
    try:
        with open(full, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except FileNotFoundError:
        return None


def _finish(root, tmp):
    """يُتمّ خطّةً كُتبت كاملةً في `tmp`: ما بقي فيه يُنقل إلى مكانه، ثمّ يُحذف ما أفرغه النقل. كلُّ خطوةٍ
    تُعاد بلا ضرر، فانقطاعٌ هنا يُتمّه التشغيلُ التالي من حيث وقف.

    وقبل أن يلمس شيئًا: كلُّ ملفٍّ لم تبلغه الخطّةُ بعدُ على بصمته يومَ كُتبت — وإلّا فقد تغيّر بعد الانقطاع
    (تعديلٌ، أو `git checkout` فرعًا آخر)، وإتمامُ الخطّة القديمة يمحوه."""
    import shutil
    with open(os.path.join(tmp, PLAN), encoding="utf-8") as f:
        plan = json.load(f)
    at = lambda rel: os.path.join(root, *rel.split("/"))  # noqa: E731
    before = plan["before"]
    stale = [rel for rel in plan["write"]
             if os.path.exists(os.path.join(tmp, *rel.split("/"))) and _sha(at(rel)) != before.get(rel)]
    stale += [rel for rel in plan["remove"] if _sha(at(rel)) not in (None, before.get(rel))]
    if stale:
        raise SpecError(f"‏`--fix` انقطع، ثمّ تغيّر بعده: {'، '.join(stale)} — وإتمامُ خطّته القديمة يمحو ذلك. "
                        f"قارِن بما في {FIXING}/، ثمّ احذف المجلّد وأعِد `--fix`")
    for rel in plan["write"]:
        t = os.path.join(tmp, *rel.split("/"))
        if os.path.exists(t):
            full = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(full), exist_ok=True)
            os.replace(t, full)
    for rel in plan["remove"]:
        full = os.path.join(root, *rel.split("/"))
        if os.path.exists(full):
            os.remove(full)
    shutil.rmtree(tmp)
    # المجلّداتُ التي أفرغها النقل، من الأعمق — فيفرغ الأبُ بعد ابنه في الجولة نفسها.
    base = os.path.join(root, *DIR.split("/"))
    for d, _dirs, _names in os.walk(base, topdown=False):
        if d != base and not os.listdir(d):
            os.rmdir(d)


def fix(root=ROOT):
    """يضع كلَّ مُصابٍ في ملفّ حارسه مرتَّبًا، ويحذف ما أُفرغ بالنقل وحده.

    ‏(١) يتحقّق من كلّ الملفّات قبل أن يلمس شيئًا: ملفٌّ ليس مصفوفةَ مُصاباتٍ يُرفَض لا يُحذف، و`guardFile`
    يخرج من المجلّد، أو يختلف ملفُّه عن ملفٍّ آخرَ (وجهةٍ أو مصدر) بحالة الأحرف وحدها — على ويندوز هما ملفٌّ
    واحد، فيحذف النقلُ ما كتبه — يُرفَض.
    ‏(٢) يكتب كلَّ ملفٍّ نهائيٍّ في مجلّدٍ مؤقّت، ثمّ الخطّةَ (ما يُنقل وما يُحذف) آخرًا، ثمّ يُتمّها. فانقطاعٌ قبل
    الخطّة لم يلمس السجلّ، وبعدها يُتمّها التشغيلُ التالي — ولو نقلت مُصاباتٍ بين ملفّين قائمين في الاتّجاهين.
    ويرفض المحمِّلُ السجلَّ ما بقيت خطّةٌ لم تتمّ.
    ‏(٣) التكرارُ بمحتوًى واحدٍ يُدمَج؛ وبمحتويين مختلفين يُرفَض — لا يختار بينهما."""
    import shutil
    tmp = os.path.join(root, *FIXING.split("/"))
    if os.path.isfile(os.path.join(tmp, PLAN)):
        _finish(root, tmp)
    shutil.rmtree(tmp, ignore_errors=True)
    by_id, sources, before, bad = {}, [], {}, []
    for rel, full in _files(root):
        if not rel.endswith(".json"):
            bad.append(f"{rel}: ليس ‎.json‎ (بقايا تعارض؟)")
            continue
        arr = _read_json(full, rel)
        if not isinstance(arr, list) or not all(isinstance(m, dict) for m in arr):
            bad.append(f"{rel}: ليس مصفوفةَ مُصابات")
            continue
        for m in arr:
            gf = m.get("guardFile")
            if not (isinstance(gf, str) and _safe_guard(gf) and isinstance(m.get("id"), str)
                    and isinstance(m.get("file"), str)):
                bad.append(f"{rel}: مُصابٌ بلا `id`/`file` نصّيّة أو بـ`guardFile` غيرِ صالح: {m.get('id')!r}")
                continue
            if m["id"] in by_id and by_id[m["id"]] != m:
                bad.append(f"معرّفٌ مكرَّرٌ بمحتويين مختلفين `{m['id']}` — اختر أحدهما بيدك")
            by_id.setdefault(m["id"], m)
        sources.append(rel)
        before[rel] = _sha(full)
    by_rel, folded = {}, {s.casefold(): s for s in sources}
    for m in by_id.values():
        rel = path_for(m["guardFile"])
        if rel not in by_rel and folded.setdefault(rel.casefold(), rel) != rel:
            bad.append(f"{rel} و{folded[rel.casefold()]} يختلفان بحالة الأحرف وحدها — ملفٌّ واحدٌ على ويندوز "
                       f"(صحّح `guardFile`، أو أعِد تسميةَ الملفّ بـ`git mv`)")
        by_rel.setdefault(rel, []).append(m)
    if bad:
        raise SpecError("لا يُصلَح شيءٌ قبل هذا [TST-05]:\n  " + "\n  ".join(sorted(set(bad))))
    for rel, arr in by_rel.items():
        t = os.path.join(tmp, *rel.split("/"))
        os.makedirs(os.path.dirname(t), exist_ok=True)
        with open(t, "w", encoding="utf-8", newline="\n") as f:
            f.write(_dump(sorted(arr, key=order_key)))
    part = os.path.join(tmp, PLAN + ".part")
    with open(part, "w", encoding="utf-8", newline="\n") as f:
        f.write(_dump({"write": sorted(by_rel), "remove": [s for s in sources if s not in by_rel],
                       "before": before}))
    os.replace(part, os.path.join(tmp, PLAN))
    _finish(root, tmp)


def main(argv):
    if argv not in ([], ["--fix"]):
        print("❌ python tests/meta/mutants_spec.py [--fix]", file=sys.stderr)
        return 2
    try:
        if argv:
            fix()
        spec = load()
    except SpecError as e:
        print(f"❌ {e}")
        return 1
    except OSError as e:
        print(f"❌ {e}\n   أعِد `--fix`: ما انقطع بعد كتابة خطّته في {FIXING}/ يُتمّه التشغيلُ التالي، وما قبلها لم يلمس السجلّ")
        return 1
    n = len({m["guardFile"] for m in spec["mutants"]})
    print(f"✅ {len(spec['mutants'])} مُصابًا في {n} ملفَّ حارس، مرتَّبةً بلا تكرار")
    return 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
