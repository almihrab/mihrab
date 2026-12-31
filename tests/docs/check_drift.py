#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحصُ انجراف الترجمة — المكافئُ الحرفيّ لطبقة L1 في رُقَع النواة.

هنا تموت ترجماتُ التوثيق عادةً: تُترجَم مرّةً، ثمّ يتغيّر المنبع، فتبقى الترجمةُ
**تكذب بثقة** — وهي حينئذٍ أسوأُ من غيابها، لأنّ القارئ يثق بها ولا يتحقّق.

والصفحةُ الأصيلة التي لا منبعَ لها تكتب `original: true` وحدَه، فلا تُتابَع [DRIFT-07].

فلكلّ صفحةٍ مترجَمة `source_path` و`source_sha`: بصمةُ آخر نسخةٍ من المنبع روجعت عليها.
وهذا الفحصُ يقارنها بالبصمة الحاليّة في `microsoft/vscode-docs` فيرفع رايةً على كلّ
صفحةٍ تحرّك أصلُها — تحويلُ انجرافٍ صامتٍ يُكتشَف بعد شهور إلى أحمرَ فوريّ.

وكلُّ إصدارٍ من VS Code يبدّل سطرَ `DateApproved` في ترويسة ملفّات التوثيق، ولو لم يتغيّر
غيرُه، فتختلف البصمات. ففحصٌ يكتفي بالبصمة أحمرُ دائمًا، ولا يقرؤه أحد. فإذا اختلفت البصمةُ
جُلِبت النسخةُ المسجَّلة وقورن النصّان بلا **قيمة هذا السطر وحدَها** [DRIFT-01].

    python tests/docs/check_drift.py           فحص (يحتاج شبكة)
    python tests/docs/check_drift.py --seed    يكتب البصمةَ الحاليّة في الصفحات الخالية منها
    python tests/docs/check_drift.py --offline يتحقّق من اكتمال البيانات الوصفيّة فقط

الخرج: 0 = لا انجراف، 1 = بياناتٌ ناقصة أو انجراف.
"""
import base64
import difflib
import json
import os
import pathlib
import re
import subprocess
import sys
import urllib.request

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
CONTENT = os.path.join(ROOT, "site", "content")
REPO = "microsoft/vscode-docs"
API = "https://api.github.com/"
# السطرُ كاملًا بتاريخٍ كامل، لا كلُّ سطرٍ فيه الكلمة: ما لا يطابق يبقى في المقارنة.
DATE_LINE = re.compile(r"^DateApproved: \d{1,2}/\d{1,2}/\d{4}$", re.M)


def read_front_matter(path):
    raw = open(path, encoding="utf-8").read()
    if not raw.startswith("---\n"):
        return None, raw
    end = raw.find("\n---\n", 4)
    if end == -1:
        return None, raw
    meta = {}
    for ln in raw[4:end].split("\n"):
        if ":" in ln:
            k, v = ln.split(":", 1)
            meta[k.strip()] = v.strip().strip('"')
    return meta, raw


def write_sha(path, sha):
    raw = open(path, encoding="utf-8").read()
    new = re.sub(r'^source_sha:.*$', 'source_sha: "%s"' % sha, raw, count=1, flags=re.M)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(new)


def api(path):
    """ردُّ GitHub JSON. يُفضَّل `gh` (يحمل الاعتماد ويرفع سقفَ الطلبات)."""
    try:
        out = subprocess.run(["gh", "api", path], capture_output=True, encoding="utf-8", timeout=30)
        if out.returncode == 0 and out.stdout.strip():
            return json.loads(out.stdout)
    except (OSError, ValueError, subprocess.SubprocessError):
        pass
    req = urllib.request.Request(API + path, headers={"User-Agent": "mihrab-docs"})
    tok = os.environ.get("GITHUB_TOKEN")
    if tok:
        req.add_header("Authorization", "Bearer " + tok)
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def text_of(reply):
    return base64.b64decode(reply["content"]).decode("utf-8")


def without_date(text):
    """النصُّ وقد أُفرغت قيمةُ `DateApproved` الأولى في الترويسة. والمتنُ لا يُمَسّ."""
    end = text.find("\n---\n", 4) if text.startswith("---\n") else -1
    if end == -1:
        return text
    return DATE_LINE.sub("DateApproved:", text[:end], count=1) + text[end:]


def change(old, new):
    """⇒ `None` إن لم يتغيّر إلّا تاريخُ الإصدار، وإلّا (أسطرٌ زادت، أسطرٌ نقصت)."""
    old, new = without_date(old), without_date(new)
    if old == new:
        return None
    lines = list(difflib.unified_diff(old.splitlines(True), new.splitlines(True), n=0))[2:]
    return sum(ln[0] == "+" for ln in lines), sum(ln[0] == "-" for ln in lines)


def main():
    seed = "--seed" in sys.argv
    offline = "--offline" in sys.argv
    if not os.path.isdir(CONTENT):
        print("لا مجلّد محتوى: %s" % CONTENT)
        return 1

    missing, drifted, ok, own, dated, unknown = [], [], 0, 0, 0, []
    for fn in sorted(os.listdir(CONTENT)):
        if not fn.endswith(".md"):
            continue
        path = os.path.join(CONTENT, fn)
        meta, _raw = read_front_matter(path)
        if meta is not None and meta.get("original") == "true":
            both = [k for k in ("source_path", "source_sha", "translated_at", "drift") if k in meta]
            if both:
                missing.append((fn, "original ومعه %s — الصفحةُ إمّا أصيلةٌ وإمّا مترجَمة" % "، ".join(both)))
            else:
                own += 1
            continue
        if meta is None or not meta.get("source_path"):
            missing.append((fn, "لا source_path — كلُّ صفحةٍ مترجَمة تُنسَب إلى أصلها (شرطُ CC BY)، والأصيلةُ تكتب original: true"))
            continue
        if "source_sha" not in meta:
            missing.append((fn, "لا حقل source_sha في الترويسة"))
            continue
        if offline:
            if not meta["source_sha"]:
                missing.append((fn, "source_sha فارغ — شغّل --seed"))
            else:
                ok += 1
            continue
        try:
            now = api("repos/%s/contents/%s?ref=main" % (REPO, meta["source_path"]))
            cur = now["sha"]
        except Exception as e:  # شبكةٌ محجوبة أو مسارٌ خاطئ — لا نُخضِّر بالصمت
            unknown.append((fn, str(e)[:90]))
            continue
        if not meta["source_sha"]:
            if seed:
                write_sha(path, cur)
                print("  🌱 %s ← %s" % (fn, cur[:10]))
                ok += 1
            else:
                missing.append((fn, "source_sha فارغ — شغّل --seed"))
        elif meta["source_sha"] != cur:
            try:
                moved = change(text_of(api("repos/%s/git/blobs/%s" % (REPO, meta["source_sha"]))), text_of(now))
            except Exception as e:  # لا مقارنةَ بلا النسخة المسجَّلة: تبقى منجرفةً حتّى يثبت العكس
                drifted.append((fn, meta["source_path"], "تعذّرت المقارنة: %s" % str(e)[:90]))
                continue
            if moved is None:
                ok += 1
                dated += 1
            else:
                drifted.append((fn, meta["source_path"], "أسطرٌ زادت: %d، ونقصت: %d" % moved))
        else:
            ok += 1

    print("═══ انجراف الترجمة ═══")
    for fn, why in missing:
        print("  ❌ %s — %s" % (fn, why))
    for fn, src, how in drifted:
        print("  ⚠️  %s — تحرّك أصلُه: %s (%s)" % (fn, src, how))
        print("      ما تغيّر: https://github.com/%s/commits/main/%s" % (REPO, src))
    if drifted:
        print("  ← اقرأ ما تغيّر، وعدّل الصفحةَ إن لزم، ثمّ اجعل `source_sha: \"\"` فيها وشغّل --seed."
              " التفصيل: site/dev/authoring.md، «عدل صفحة»")
    for fn, why in unknown:
        print("  ⏭️  %s — تعذّر التحقّق: %s" % (fn, why))
    if own:
        print("  ℹ️  %d أصيلةٌ لا أصلَ لها يُتابَع (‏original: true)" % own)
    if dated:
        print("  ℹ️  لم يتغيّر في أصل %d من المواكِبة إلّا تاريخُ الإصدار" % dated)
    print("─── %d مواكِبة، %d منجرفة، %d ناقصة، %d غير محقَّقة ───"
          % (ok, len(drifted), len(missing), len(unknown)))

    # الانجرافُ يحجب: صفحةٌ منجرفة تكذب على القارئ، فتُراجَع.
    return 1 if (missing or drifted) else 0


if __name__ == "__main__":
    sys.exit(main())
