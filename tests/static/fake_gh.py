# -*- coding: utf-8 -*-
"""‏`gh` مزيَّفٌ لـ[REL-01] في test_urls.py: يسجّل كلَّ نداءٍ ويحاكي إصدارات GitHub في ملفّ حالة.

لا شبكة. الحالةُ في `$FAKE_GH_DIR/state.json` والسجلُّ في `$FAKE_GH_DIR/log.jsonl`.
  FAKE_GH_TAMPER=1     البصمةُ «الواصلة» غيرُ بصمة الملفّ (رفعٌ فاسد).
  FAKE_GH_PUBLISHED=1  الإصدارُ قائمٌ منشورًا قبل النداء الأوّل.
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
st = json.load(open(SP, encoding="utf-8")) if os.path.exists(SP) else (
    {"release": {"draft": False, "assets": {}}} if os.environ.get("FAKE_GH_PUBLISHED") else {"release": None})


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


rel = st["release"]
if args[:2] == ["auth", "status"]:
    sys.exit(0)
if args[:2] == ["release", "view"]:
    if rel is None:
        sys.stderr.write("release not found\n")
        sys.exit(1)
    print("true" if rel["draft"] else "false")
elif args[:2] == ["release", "create"]:
    st["release"] = {"draft": "--draft" in args, "assets": {}}
    save()
elif args[:2] == ["release", "upload"]:
    for p in plain(args[2:])[1:]:
        if os.name == "nt" and p.startswith("/"):        # ‏/c/… من bash ‏Git
            p = p[1] + ":" + p[2:]
        data = open(p, "rb").read()
        h = hashlib.sha256(data + (b"x" if os.environ.get("FAKE_GH_TAMPER") else b"")).hexdigest()
        rel["assets"][os.path.basename(p)] = {"size": len(data), "digest": "sha256:" + h}
    save()
elif args[:2] == ["release", "edit"]:
    if "--draft=false" in args:
        rel["draft"] = False
    save()
elif args[0] == "api":
    path = plain(args[1:])[0]
    if "/commits/" in path:
        print(path.rsplit("/", 1)[1])
    elif path.endswith("/releases"):
        if rel is not None:
            print(7)
    elif path.endswith("/releases/7/assets"):
        for n, a in rel["assets"].items():
            print(json.dumps({"name": n, "size": a["size"], "digest": a["digest"], "state": "uploaded"}))
    else:
        sys.exit(4)
else:
    sys.stderr.write("fake gh: نداءٌ غيرُ متوقّع %r\n" % args)
    sys.exit(3)
