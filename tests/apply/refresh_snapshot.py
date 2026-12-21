#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تحديث لقطة L1: ملفّاتُ VS Code النقيّ، ومعها فرقُ VSCodium لكلّ نظام (fixture لـL1 في CI بلا منبع محضَّر).

ينسخ **ملفّاتِ VS Code النقيّ** التي تمسّها الرُقَع من .upstream/vscode عند HEAD إلى
tests/apply/snapshot/ (بنفس البنية النسبيّة). الغرض: تمكين check_anchors.py من العمل في
CI (على GitHub) دون تحضير VSCode كامل.

**ومعها ما تغيّره رُقَعُ VSCodium فيها** [L1-01]: ‏`snapshot/vscodium/<نظام>.patch` لكلّ نظامٍ يُبنى عليه، و`INDEX.json`
بالملفّات المشمولة وما يحذفه VSCodium منها. منها يبني L1 في CI شجرةَ VSCodium التي يرقّعها البناءُ فعلًا
(‏`vscodium_tree.py`). والفرقُ يُقرأ في المراجعة: ترقيةُ VSCodium تُظهر فيه أيَّ سطرٍ غيّرته رُقَعُه في ملفّاتنا.

**وجردُ الوسم usesOnlineServices** [NET-SETTINGS]: ‏`snapshot/online_tags.json`، يقرؤه L0 في CI (‏network_json)، مختومٌ بإيداعَي upstream.json فيحمرّ إن حُرِّر باليد.

**وجردُ شريطَي السطر** [THM-01c]: ‏`snapshot/range_classes.json`، كلُّ زخرفةٍ صنفُها rangeHighlight أو findScope في المنبع
(‏`range_class_inventory` في vscodium_tree.py). يحكم عليه L0 في CI (‏_range_classes_whole_line)، مختومٌ بإيداع VS Code في
upstream.json. موضعٌ جديدٌ غيرُ كامل السطر يُقاس ثمّ يُضاف استثناؤه إلى RANGE_NOT_WHOLE في vscodium_tree.py.

**متى تُشغَّل:** عند ترقية upstream.json (م5 مزامنة، VS Code أو VSCodium)، **أو حين تضيف خطوةً تمسّ ملفًّا ليس في اللقطة**
أو ملفًّا إلى ONLINE_SETTINGS
(وإلّا احمرّ L1 في CI: «أضِفه إلى اللقطة») — بعدها راجع فرق اللقطة (يُظهر ما تغيّر
في المنبع) وأصلح أيّ مرقِّع انجرفت مراسيه، ثمّ التزم اللقطة المحدَّثة مع ترقية المنبع.

الاستعمال: python tests/apply/refresh_snapshot.py [--upstream <مجلّد>]   (يتطلّب .upstream محضَّرًا؛ ‏--upstream لشجرة عملٍ جانبيّة)
"""
import importlib.util
import json
import os
import pathlib
import subprocess
import sys

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
# ‏`--upstream <مجلّد>`: منبعٌ محضَّرٌ خارج الجذر (شجرةُ عملٍ جانبيّة) — كما في check_anchors.py.
_UP_ARG = next((sys.argv[i + 1] for i, a in enumerate(sys.argv[:-1]) if a == "--upstream"), None)
UPSTREAM_VSCODIUM = os.path.abspath(_UP_ARG) if _UP_ARG else os.path.join(ROOT, ".upstream")
UPSTREAM_VSCODE = os.path.join(UPSTREAM_VSCODIUM, "vscode")
SNAPSHOT = os.path.join(HERE, "snapshot")
sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True   # لا `__pycache__` في build/lib
import manifests  # noqa: E402
sys.dont_write_bytecode = _dwb
M = manifests.patches(ROOT)
_vt_spec = importlib.util.spec_from_file_location("_mihrab_vscodium_tree", os.path.join(HERE, "vscodium_tree.py"))
VT = importlib.util.module_from_spec(_vt_spec)
_dwb, sys.dont_write_bytecode = sys.dont_write_bytecode, True
_vt_spec.loader.exec_module(VT)
sys.dont_write_bytecode = _dwb


def all_target_files():
    # من الخطّة بمسارات مرقِّعاتها كما يقرؤها L1 (‏check_anchors.py) — فنقلُ مرقِّعٍ لا يُسقِط ملفّاتِه من اللقطة.
    files = set()
    for kind, path, arg in M.APPLY_STEPS:
        name = path.rsplit("/", 1)[-1]
        if kind == "patcher" and name not in M.L3_BUILD_PATCHERS:
            if arg == ".":
                files.update(M.root_target_files(os.path.join(ROOT, *path.split("/")[:-1]), name))
            else:
                files.add(arg)
        elif kind == "diff":
            # رُقَعُ المنبع (diff): ملفّاتها تُشتقّ من الـdiff نفسه لا تُسرَد.
            files.update(M.core_diff_files(ROOT, path, existing_only=True))
    # ملفّاتُ مرجعٍ لا ترقيع: تشتقّ منها فحوصٌ توقّعاتِها، فبلا نسخةٍ مُلتزَمةٍ تُعطَّل في CI.
    files.update(getattr(M, "REFERENCE_FILES", []))
    return sorted(files)


def write_range_inventory(inv, commit):
    """‏[THM-01c] جردُ شريطَي السطر (‏rangeHighlight وfindScope) في اللقطة: يحكم عليه L0 في CI بلا منبع."""
    with open(os.path.join(SNAPSHOT, VT.RANGE_INVENTORY), "w", encoding="utf-8", newline="\n") as f:
        json.dump({"_comment": "يكتبه tests/apply/refresh_snapshot.py، لا يُحرَّر باليد [THM-01c]", "vscode_commit": commit,
                   "sites": dict(sorted(inv["sites"].items())), "unparsed": dict(sorted(inv["unparsed"].items())),
                   "highlight_range_whole": inv["highlight_range_whole"]},
                  f, ensure_ascii=False, indent=1)
        f.write("\n")


def main():
    if not os.path.isdir(os.path.join(UPSTREAM_VSCODE, ".git")):
        print("❌ لا .upstream/vscode (مستودع git). حضِّره: ./build/prepare.sh (أو build\\prepare.ps1).", file=sys.stderr)
        return 1
    os.makedirs(SNAPSHOT, exist_ok=True)
    written = 0
    for rel in all_target_files():
        r = subprocess.run(["git", "-C", UPSTREAM_VSCODE, "show", f"HEAD:{rel}"],
                           capture_output=True)
        dst = os.path.join(SNAPSHOT, rel.replace("/", os.sep))
        if r.returncode != 0:
            gone = os.path.isfile(dst)  # ‏زال من المنبع: نسختُه القديمة في اللقطة يقرؤها CI كأنّها النقيّ
            if gone:
                os.remove(dst)
            print(f"⚠️ تعذّر جلب {rel}{' — حُذف من اللقطة' if gone else ''}: "
                  f"{r.stderr.decode('utf-8', 'replace')[:120]}", file=sys.stderr)
            continue
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        with open(dst, "wb") as f:
            f.write(r.stdout)
        written += 1
        print(f"  ✎ {rel}")
    # ‏[L1-01] وما تغيّره رُقَعُ VSCodium في الملفّات نفسِها، لكلّ نظام: فرقٌ يُقرأ في المراجعة، وفهرس.
    # ‏L1 في CI يبني منه شجرةَ VSCodium كما يبنيها محلّيًّا من `.upstream/patches` — فالقياسُ واحدٌ في الموضعين.
    files = all_target_files()

    def pristine(rel):
        r = subprocess.run(["git", "-C", UPSTREAM_VSCODE, "show", f"HEAD:{rel}"], capture_output=True)
        return r.stdout.decode("utf-8") if r.returncode == 0 else None
    try:
        up = VT.Upstream(UPSTREAM_VSCODIUM, ROOT)     # يُرفض .upstream على غير الإيداع المثبَّت
        trees = {o: VT.build_from_upstream(up, ROOT, files, pristine, o) for o in VT.OSES}
        VT.write_snapshot(SNAPSHOT, files, pristine, trees, up.commit, VT.placeholders(ROOT))
        # ‏جردُ الوسم usesOnlineServices [NET-SETTINGS]: يقيسه L0 في CI، فملفٌّ جديدٌ يحمله لا يحتاج منبعًا ليُرى.
        inv = VT.online_inventory(UPSTREAM_VSCODE, UPSTREAM_VSCODIUM)
        with open(os.path.join(SNAPSHOT, VT.ONLINE_INVENTORY), "w", encoding="utf-8", newline="\n") as f:
            json.dump({"_comment": "يكتبه tests/apply/refresh_snapshot.py، لا يُحرَّر باليد [NET-SETTINGS]",
                       "vscodium_commit": up.commit, "vscode_commit": inv["vscode_commit"],
                       "vscode": dict(sorted(inv["vscode"].items())),
                       "vscodium_added": dict(sorted(inv["vscodium_added"].items()))},
                      f, ensure_ascii=False, indent=1)
            f.write("\n")
        write_range_inventory(VT.range_class_inventory(UPSTREAM_VSCODE), inv["vscode_commit"])
    except VT.VscodiumTreeError as e:
        print(f"❌ شجرةُ VSCodium: {e}", file=sys.stderr)
        return 1
    changed = {o: sum(1 for r in files if trees[o][r] != pristine(r)) for o in VT.OSES}
    print("  ✎ vscodium/: " + " · ".join(f"{o}: {n} من الملفّات مُعدَّلة" for o, n in changed.items()))
    # وسم الإصدار المصاحب للقطة
    up = os.path.join(ROOT, "upstream.json")
    tag = "?"
    if os.path.isfile(up):
        tag = json.load(open(up, encoding="utf-8")).get("vscodium", {}).get("tag", "?")
    with open(os.path.join(SNAPSHOT, "SNAPSHOT_TAG.txt"), "w", encoding="utf-8") as f:
        f.write(f"vscodium tag: {tag}\nfiles: {written}\n")
    print(f"✅ لقطة محدَّثة: {written} ملفّ (منبع {tag}) في tests/apply/snapshot/")
    return 0


if __name__ == "__main__":
    sys.exit(main())
