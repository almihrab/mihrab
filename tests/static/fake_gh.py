# -*- coding: utf-8 -*-
"""‏`gh` مزيَّفٌ لـ[REL-01] في test_urls.py: يسجّل كلَّ نداءٍ ويحاكي إصدارات GitHub في ملفّ حالة.

لا شبكة. الحالةُ في `$FAKE_GH_DIR/state.json` والسجلُّ في `$FAKE_GH_DIR/log.jsonl`.
يحاكي ما يعتمد عليه السكربت من GitHub الحقيقيّ:
  • ‏`api …/releases` يعيد الإصدارات كاملةً، صفحتين، وفي الأولى إصدارٌ آخرُ بوسمٍ آخر: من لا يمرّر
    ‏`--paginate` لا يرى إصدارَه، ومن يختار بغير `tag_name` يختار غيرَه.
  • ‏`--jq` يُرفض (خروجٌ بـ3): السكربتُ يختار في بايثون، فيُقاس منطقُه هنا لا في jq.
  • ‏`release create --target` على وسمٍ قائم يأخذ إيداعَ الوسم لا الهدف.

  FAKE_GH_TAMPER=1        البصمةُ «الواصلة» غيرُ بصمة الملفّ (رفعٌ فاسد).
  FAKE_GH_STATE=<حالة>    حالةُ الأصل الواصل غيرُ `uploaded` (والبصمةُ صحيحة).
  FAKE_GH_PUBLISHED=1     الإصدارُ قائمٌ منشورًا قبل النداء الأوّل.
  FAKE_GH_DRAFT=<إيداع>   الإصدارُ قائمٌ مسودّةً على هذا الإيداع (استئناف).
  FAKE_GH_STALE=1         …وفيها أصلٌ من تشغيلٍ سابق.
  FAKE_GH_DUP_DRAFT=1     مسودّتان بالوسم نفسه على `--target` (‏GitHub يسمح: المسودّةُ لا تُنشئ وسمًا).
  FAKE_GH_TAG=<إيداع>     الوسمُ قائمٌ على هذا الإيداع بلا إصدار.
  FAKE_GH_TAG_ANNOTATED=1 …وسمًا مشروحًا (‏`object.type == "tag"`، والبصمةُ بصمةُ كائن الوسم).
  FAKE_GH_SNEAK=1         أصلٌ دخيلٌ يصل إلى الإصدار أثناء الرفع.
  FAKE_GH_EDIT_FAIL=1     النشرُ الأخير يفشل.
  FAKE_GH_LIST_LAG=<ن>     المسودّةُ المُنشأةُ لا تظهر في `api …/releases` إلّا بعد ن سؤالٍ عنها (تأخّرُ القائمة، قِيس).
"""
import hashlib
import json
import os
import sys

D = os.environ["FAKE_GH_DIR"]
SP, LOG = os.path.join(D, "state.json"), os.path.join(D, "log.jsonl")
args = sys.argv[1:]
with open(LOG, "a", encoding="utf-8") as f:
    f.write(json.dumps(args, ensure_ascii=False) + "\n")
E = os.environ.get
TAG = "v9.9.9"   # الإصدارُ الذي تنشره حالاتُ [REL-01] كلُّها
OTHER = {"id": 3, "tag_name": "v0.0.1", "draft": True, "target_commitish": "c" * 40, "assets": {}}
if os.path.exists(SP):
    st = json.load(open(SP, encoding="utf-8"))
else:
    st = {"releases": [OTHER], "tag": E("FAKE_GH_TAG")}
    if E("FAKE_GH_PUBLISHED"):
        st["releases"].append({"id": 7, "tag_name": TAG, "draft": False, "target_commitish": "a" * 40, "assets": {}})
    elif E("FAKE_GH_DRAFT"):
        st["releases"].append({"id": 7, "tag_name": TAG, "draft": True, "target_commitish": E("FAKE_GH_DRAFT"),
                               "assets": {"Mihrab-old.zip": {"size": 1, "digest": "sha256:" + "0" * 64}}
                               if E("FAKE_GH_STALE") else {}})
    if E("FAKE_GH_DUP_DRAFT"):
        st["releases"] += [{"id": i, "tag_name": TAG, "draft": True, "target_commitish": "a" * 40, "assets": {}}
                           for i in (7, 8)]


def save():
    json.dump(st, open(SP, "w", encoding="utf-8"))


def plain(a):
    """الوسائطُ الموضعيّة: بلا الخيارات وقيمِها."""
    out, skip = [], False
    for x in a:
        if skip:
            skip = False
        elif x in ("-R", "--target", "--title", "--notes", "--json", "--jq"):
            skip = True
        elif not x.startswith("-"):
            out.append(x)
    return out


def by_tag(tag):
    m = [r for r in st["releases"] if r["tag_name"] == tag]
    if not m:
        sys.stderr.write("release not found\n")
        sys.exit(1)
    return m[0]


def asset_json(n, a):
    return {"name": n, "size": a["size"], "digest": a["digest"], "state": a.get("state", "uploaded")}


_pos = plain(args[2:]) if args[:1] == ["release"] else []
if args[:2] == ["auth", "status"]:
    sys.exit(0)
if args[0] == "api" and "--jq" in args and "/commits/" not in plain(args[1:])[0]:
    sys.stderr.write("fake gh: ‏--jq غيرُ مقيس هنا %r\n" % args)
    sys.exit(3)
if args[:2] == ["release", "create"]:
    tag = _pos[0]
    if any(r["tag_name"] == tag for r in st["releases"]):
        sys.stderr.write("a release with the same tag name already exists\n")
        sys.exit(1)
    tgt = st["tag"] or (args[args.index("--target") + 1] if "--target" in args else "main")
    st["releases"].append({"id": 7, "tag_name": tag, "draft": "--draft" in args, "target_commitish": tgt, "assets": {}})
    st["lag"] = int(E("FAKE_GH_LIST_LAG") or 0)
    save()
elif args[:2] == ["release", "upload"]:
    rel = by_tag(_pos[0])
    for p in _pos[1:]:
        if os.name == "nt" and p.startswith("/"):        # ‏/c/… من bash ‏Git
            p = p[1] + ":" + p[2:]
        data = open(p, "rb").read()
        h = hashlib.sha256(data + (b"x" if E("FAKE_GH_TAMPER") else b"")).hexdigest()
        rel["assets"][os.path.basename(p)] = {"size": len(data), "digest": "sha256:" + h,
                                              "state": E("FAKE_GH_STATE") or "uploaded"}
    if E("FAKE_GH_SNEAK"):
        rel["assets"]["Mihrab-sneak.zip"] = {"size": 1, "digest": "sha256:" + "0" * 64}
    save()
elif args[:2] == ["release", "edit"]:
    rel = by_tag(_pos[0])
    if E("FAKE_GH_EDIT_FAIL"):
        sys.stderr.write("HTTP 502\n")
        sys.exit(1)
    if "--draft=false" in args:
        rel["draft"] = False
    save()
elif args[0] == "api":
    path = plain(args[1:])[0]
    if "/commits/" in path:
        print(path.rsplit("/", 1)[1])
    elif path.endswith("/releases"):
        shown = st["releases"]
        if st.get("lag"):   # ‏المُنشأةُ للتوّ غائبةٌ عن القائمة هذه المرّة
            st["lag"] -= 1
            shown = [r for r in shown if r["tag_name"] != TAG]
            save()
        pages = [shown[:1], shown[1:]] if "--paginate" in args else [shown[:1]]
        for pg in pages:
            print(json.dumps([dict(r, assets=[asset_json(n, a) for n, a in r["assets"].items()]) for r in pg],
                             indent=2))
    elif "/git/ref/tags/" in path:
        if not st["tag"]:
            print(json.dumps({"message": "Not Found", "status": "404"}))
            sys.stderr.write("gh: Not Found (HTTP 404)\n")
            sys.exit(1)
        obj = ({"type": "tag", "sha": "d" * 40} if E("FAKE_GH_TAG_ANNOTATED") else {"type": "commit", "sha": st["tag"]})
        print(json.dumps({"ref": "refs/tags/" + path.rsplit("/", 1)[1], "object": obj}))
    elif path.endswith("/assets"):
        rid = int(path.split("/")[-2])
        rel = next(r for r in st["releases"] if r["id"] == rid)
        items = [asset_json(n, a) for n, a in rel["assets"].items()]
        pages = [items[:1], items[1:]] if "--paginate" in args else [items[:1]]
        for pg in pages:
            print(json.dumps(pg))
    else:
        sys.exit(4)
else:
    sys.stderr.write("fake gh: نداءٌ غيرُ متوقّع %r\n" % args)
    sys.exit(3)
