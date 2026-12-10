# -*- coding: utf-8 -*-
"""ترحيلٌ مؤقّت من `tests/meta/mutants.json` (ملفٍّ واحد) إلى ملفٍّ لكلّ حارس [TST-05].

**مؤقّت**: يُحذف حين لا يبقى فرعٌ مفتوحٌ تفرّع قبل التقسيم، ومعه حالتُه في test_lint_framework.py
ومُصاباتُ `tst05-migrate-*` (بندٌ في العمل المؤجَّل). أمّا رفضُ الملفّ القديم في المحمِّل فباقٍ.

وضعان:

    python tests/meta/migrate_mutants.py --split <rev>
        يولّد `tests/meta/mutants/` كلَّه من `<rev>:tests/meta/mutants.json` **مكانَ ما فيه**، ثمّ يتحقّق
        أنّ المعرّفاتِ هي معرّفاتُ المصدر بلا زيادةٍ ولا نقص. يُستعمل يومَ التقسيم من أحدث main لحظةَ
        الدمج؛ ومُصاباتُ طلبِ التقسيم نفسِه تُعاد بعده (‏`--fix` يضعها في ملفّات حرّاسها).

    python tests/meta/migrate_mutants.py --branch <rev> [--onto <ref>]
        فرعٌ تفرّع قبل التقسيم وما زال يعدّل `mutants.json`. يُطبَّق على ملفّات الحرّاس الحاليّة **ما غيّره
        الفرعُ وحده**: فرقُ `<rev>:mutants.json` عن نسخته في نقطة التفرّع (‏`git merge-base <rev> <ref>`،
        والافتراضُ `origin/main`)، بالمعرّف — إضافةٌ وتعديلٌ وحذف. وقوائمُ `_meta.json` (‏`uncovered*`)
        بالعنصر: ما أضافه الفرعُ يُضاف وما حذفه يُحذف، وما أضافه main يبقى.

وصفةُ فرعٍ قديم (main حذف `mutants.json`، فيتعارض عليه rebase أو الدمج):

    git fetch origin
    B=$(git rev-parse HEAD)          # رأسُ الفرع قبل التقسيم — احفظه (أو بعدُ: ORIG_HEAD، أو git reflog)
    git rebase origin/main           # أو: git merge origin/main
        # rebase: عند كلّ تعارضٍ على mutants.json: git rm tests/meta/mutants.json ثمّ git rebase --continue
        #         (وإيداعٌ لم يلمس غيرَه يصير فارغًا: git rebase --skip)
        # merge:  git rm tests/meta/mutants.json ثمّ git commit
    python tests/meta/migrate_mutants.py --branch "$B"
    git add -A tests/meta && git commit -m "[TST-05] ترحيلُ مُصابات الفرع إلى ملفّات حرّاسها"

**ولا يكفي `--fix`**: لا يقرأ الملفَّ القديم، فتضيع معه مُصاباتُ الفرع.

**ولماذا الدمجُ الثلاثيّ لا «المعرّفُ الغائب»**: امتصاصُ ما لا يوجد يُسقط بصمتٍ تعديلَ الفرع على
مُصابٍ موجود، ويُحيي ما حذفه main. وأخذُ ملفّ الفرع كاملًا يُلغي ما عدّله main. فما لم يغيّره الفرعُ
لا يُلمَس. وما غيّره الطرفان بقيمتين مختلفتين يبقى على قيمة main ويُطبع بقيمة الفرع لتنقلها بيدك
(والخروجُ 1)، وما سواه يُكتب. وإعادةُ التشغيل بعد ذلك لا تضرّ: ما طُبّق لا يُطبَّق ثانيةً.
"""
import json
import os
import shutil
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import mutants_spec as S  # noqa: E402

ROOT = S.ROOT


def _git(*args):
    r = subprocess.run(["git", *args], cwd=ROOT, capture_output=True)
    if r.returncode:
        raise S.SpecError(f"git {' '.join(args)}: {r.stderr.decode('utf-8', 'replace').strip()}")
    return r.stdout.decode("utf-8")


def _legacy_at(rev):
    """⇒ (meta، {id: مُصاب}) من `<rev>:tests/meta/mutants.json`."""
    try:
        d = json.loads(_git("show", f"{rev}:{S.LEGACY}"))
    except ValueError as e:
        raise S.SpecError(f"{rev}:{S.LEGACY} ليس JSON — {e}") from None
    if not isinstance(d, dict) or not isinstance(d.get("mutants"), list):
        raise S.SpecError(f"{rev}:{S.LEGACY} بلا مصفوفة `mutants`")
    meta = {k: v for k, v in d.items() if k != "mutants"}
    muts = {}
    for m in d["mutants"]:
        mid = m.get("id") if isinstance(m, dict) else None
        if not isinstance(mid, str):
            raise S.SpecError(f"{rev}:{S.LEGACY}: مُصابٌ بلا `id` نصّيّ: {m!r:.80}")
        if mid in muts:
            raise S.SpecError(f"{rev}:{S.LEGACY}: معرّفٌ مكرَّر `{mid}`")
        muts[mid] = m
    return meta, muts


def _write(meta, muts):
    """يكتب السجلَّ كلَّه مكانَ ما في المجلّد، ثمّ يحذف الملفَّ القديمَ إن بقي.

    يُكتب في `mutants.new` ثمّ تُبدَّل الأسماء (القديمُ إلى `mutants.old`، والجديدُ مكانَه) ثمّ يُحذف
    القديم: ملفٌّ مقفولٌ على ويندوز (فهرسةٌ أو محرّر) يُفشل خطوةً بعينها ويبقى سجلٌّ كاملٌ مسمًّى."""
    base = os.path.join(ROOT, *S.DIR.split("/"))
    tmp, old = base + ".new", base + ".old"
    by = {}
    for m in muts.values():
        if not (isinstance(m.get("guardFile"), str) and S._safe_guard(m["guardFile"])
                and isinstance(m.get("file"), str)):
            raise S.SpecError(f"`{m.get('id')}`: ‏`guardFile`/`file` غيرُ صالح {m.get('guardFile')!r}")
        by.setdefault(m["guardFile"], []).append(m)
    try:
        for d in (tmp, old):
            shutil.rmtree(d) if os.path.exists(d) else None
        os.makedirs(tmp)
        with open(os.path.join(tmp, S.META), "w", encoding="utf-8", newline="\n") as f:
            f.write(S._dump(meta))
        for gf, arr in by.items():
            full = os.path.join(tmp, *gf.split("/")) + ".json"
            os.makedirs(os.path.dirname(full), exist_ok=True)
            with open(full, "w", encoding="utf-8", newline="\n") as f:
                f.write(S._dump(sorted(arr, key=S.order_key)))
        if os.path.exists(base):
            os.replace(base, old)
        os.replace(tmp, base)
    except OSError as e:
        raise S.SpecError(f"تعذّرت الكتابة ({e}). السجلُّ الكامل الجديد في {tmp} إن وُجد، والسابقُ في "
                          f"{base} أو {old} — لا شيءَ حُذف") from None
    shutil.rmtree(old, ignore_errors=True)
    legacy = os.path.join(ROOT, *S.LEGACY.split("/"))
    if os.path.exists(legacy):
        os.remove(legacy)


def _current():
    """⇒ (meta، {id: مُصاب}) من ملفّات الحرّاس الحاليّة، متجاهلًا ملفًّا قديمًا تركه rebase."""
    legacy = os.path.join(ROOT, *S.LEGACY.split("/"))
    hidden = legacy + ".migrating"
    if os.path.exists(legacy):
        os.replace(legacy, hidden)
    try:
        spec = S.load(ROOT, check_order=False)
    finally:
        if os.path.exists(hidden):
            os.replace(hidden, legacy)
    muts = spec.pop("mutants")
    return spec, {m["id"]: m for m in muts}


def three_way(base, branch, cur):
    """⇒ (الناتج، [تعارض]، عدّاداتُ +/~/−). كلُّها قواميسُ {مفتاح: قيمة}؛ لا يغيّر مُدخَلاته."""
    out, conflicts, n = dict(cur), [], {"+": 0, "~": 0, "-": 0}
    for k in sorted(set(base) | set(branch)):
        b, br = base.get(k), branch.get(k)
        if b == br:
            continue                                  # لم يغيّره الفرع: لا يُلمَس
        c = cur.get(k)
        if c == br:
            continue                                  # main فعل الشيءَ نفسه
        if c != b:
            conflicts.append(k)                       # غيّره الطرفان (أو حذفه main وعدّله الفرع)
            continue
        if br is None:
            del out[k]
            n["-"] += 1
        else:
            out[k] = br
            n["+" if b is None else "~"] += 1
    return out, conflicts, n


# هويّةُ بندٍ في `uncovered*`: ما يسمّيه (الحارس، أو القسم، ومعه نصُّ الفرع) لا نصُّ سببه.
IDENT = ("guardFile", "section", "expect")


def _ident(x):
    if isinstance(x, dict) and any(f in x for f in IDENT):
        x = [x.get(f) for f in IDENT]
    return json.dumps(x, sort_keys=True, ensure_ascii=False)


def merge_meta(base, branch, cur):
    """‏`three_way` على حقول `_meta.json`، والقائمةُ في الأطراف الثلاثة تُدمج بهويّة بنودها (‏`IDENT`): بندٌ
    أضافه كلُّ طرف ليس تعارضًا، وتعديلُ الطرفين البندَ نفسَه بقيمتين تعارض.
    ⇒ (الناتجُ بترتيب حقول main، [(الموضع، قيمةُ الفرع)]، عدّادات)."""
    lists = {k for k in set(base) | set(branch)
             if all(isinstance(d.get(k), list) for d in (base, branch, cur))}
    pick = lambda d: {k: v for k, v in d.items() if k not in lists}  # noqa: E731
    out, conflicts, n = three_way(pick(base), pick(branch), pick(cur))
    conflicts = [(k, branch.get(k)) for k in conflicts]
    for k in sorted(lists):
        idx = lambda arr: {_ident(x): x for x in arr}  # noqa: E731
        bi, ri, ci = idx(base[k]), idx(branch[k]), idx(cur[k])
        o, c, _n = three_way(bi, ri, ci)
        conflicts += [(f"{k} {i}", ri.get(i)) for i in c]
        merged = [o[i] for i in ci if i in o] + [v for i, v in o.items() if i not in ci]
        if merged != cur[k]:
            n["~"] += 1
        out[k] = merged
    return {k: out[k] for k in [*cur, *branch] if k in out}, conflicts, n


def main(argv):
    ok = (len(argv) == 2 and argv[0] in ("--split", "--branch")) or \
         (len(argv) == 4 and argv[0] == "--branch" and argv[2] == "--onto")
    if not ok:
        print(__doc__.split("وضعان:")[1].split("**ولماذا")[0], file=sys.stderr)
        return 2
    mode, rev = argv[:2]
    onto = argv[3] if len(argv) == 4 else "origin/main"
    try:
        if mode == "--split":
            meta, muts = _legacy_at(rev)
            _write(meta, muts)
            got = S.load(ROOT)
            ids = [m["id"] for m in got["mutants"]]
            if sorted(ids) != sorted(muts) or {m["id"]: m for m in got["mutants"]} != muts or \
                    {k: v for k, v in got.items() if k != "mutants"} != meta:
                raise S.SpecError("ما كُتب لا يطابق المصدرَ مُصابًا مُصابًا — لا تُودِعه")
            print(f"✅ {len(muts)} مُصابًا من {rev}:{S.LEGACY} في "
                  f"{len({m['guardFile'] for m in muts.values()})} ملفَّ حارس، مطابقةً للمصدر")
        else:
            mb = _git("merge-base", rev, onto).strip()
            bmeta, bmuts = _legacy_at(mb)
            rmeta, rmuts = _legacy_at(rev)
            cmeta, cmuts = _current()
            muts, c1, n = three_way(bmuts, rmuts, cmuts)
            meta, c2, nm = merge_meta(bmeta, rmeta, cmeta)
            _write(meta, muts)
            S.load(ROOT)
            print(f"{'⚠️' if c1 or c2 else '✅'} ما غيّره الفرعُ منذ {mb[:7]}: +{n['+']} ~{n['~']} −{n['-']} مُصابًا"
                  + (f"، و{sum(nm.values())} حقلًا في _meta.json" if sum(nm.values()) else ""))
            if c1 or c2:
                said = lambda v: "حذفه" if v is None else json.dumps(v, ensure_ascii=False)  # noqa: E731
                print("❌ غيّر الفرعُ وmain الشيءَ نفسه بقيمتين مختلفتين — بقيت قيمةُ main. انقل ما يلزم من "
                      "قيمة الفرع بيدك، ثمّ `python tests/meta/mutants_spec.py --fix`. (وإعادةُ التشغيل بعدها "
                      "تطبع هذا ثانيةً وتخرج بـ1: متوقَّع، فالقيمةُ المدموجة غيرُ قيمتَي الطرفين.)")
                for k in c1:
                    print(f"   مُصاب `{k}` في الفرع: {said(rmuts.get(k))}")
                for k, v in c2:
                    print(f"   في _meta.json `{k}` في الفرع: {said(v)}")
                return 1
    except S.SpecError as e:
        print(f"❌ {e}")
        return 1
    return 0


if __name__ == "__main__":
    for _s in (sys.stdout, sys.stderr):
        _s.reconfigure(encoding="utf-8")
    sys.exit(main(sys.argv[1:]))
