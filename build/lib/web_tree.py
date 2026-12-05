#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""نسخةُ الويب أصلًا في الإصدار [WEB-11]: تحزيمُ الشجرة الثابتة (‏`vscode-web`) أرشيفًا حتميًّا.

الشجرةُ يبنيها `build.sh` ويعرّبها `patch_web_host.py`، وتُنشَر على مضيفٍ ثابتٍ (Cloudflare
Workers Static Assets) من أصلِ الإصدار لا من بناءٍ جديد: فنسخةُ الويب هي نسخةُ المكتب نفسُها في كلّ إصدار.
وحدودُ المضيف تُفحَص **قبل** الرفع لا عند النشر: ملفٌّ فوق الحدّ يُرفض هناك بعد أن صار
الإصدارُ عامًّا، فيبقى الإصدارُ بلا نسخة ويب.

  web_tree.py check <الشجرة>           ⇒ أعطابُ الحدود، والخروجُ 1 إن وُجد عطب
  web_tree.py pack  <الشجرة> <الأرشيف>  ⇒ يفحص ثمّ يحزم ثمّ يقرأ ما كتب ويقابله بالشجرة

والأرشيفُ حتميّ: ترتيبٌ بالاسم، وزمنٌ صفر، ومالكٌ صفر، وأذوناتٌ ثابتة، ورأسُ gzip بلا زمن —
فالشجرةُ نفسُها بالأداة نفسِها تعطي البايتاتِ نفسَها، وبصمةُ الإصدار تصف المحتوى وحده.

⚠️ والمضيفُ يجب أن يرفع `node_modules/`: فيه ‏1006 ملفّاتٍ يحتاجها المحرِّر (‏`vscode-oniguruma`
للتلوين، و`@xterm`، و`katex`…). والرفعُ المباشرُ إلى Cloudflare **Pages** يُسقط `**/node_modules`
و`**/.git` والوصلاتِ الرمزيّةَ بلا خطأ (قِيس في مصدر wrangler 4.171.0، ‏`pages validate`)، أمّا
**Workers Static Assets** فلا يُسقط إلّا `.assetsignore` و`_headers` و`_redirects`. فنشرُ المحرِّر
بالثاني، ويُسأل بعد النشر عن ملفٍّ تحت `node_modules/`.
"""
import gzip
import hashlib
import os
import sys
import tarfile

sys.dont_write_bytecode = True

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

# حدودُ Cloudflare للنشر الواحد (الخطّةُ المجّانيّة): عددُ الملفّات وحجمُ الملفّ الواحد.
MAX_FILES = 20000
MAX_FILE = 25 * 1024 * 1024
# أسماءٌ في الجذر يقرؤها المضيفُ إعدادًا لا ملفًّا يُخدَم: إعدادُه يُكتب عند النشر لا في الشجرة.
# و`.assetsignore` ليس هنا: منقَّطٌ يُسقطه `hidden()` قبل أن يبلغ الفحص.
HOST_NAMES = ("_headers", "_redirects", "_routes.json", "_worker.js", "functions")


def hidden(rel):
    """ملفٌّ منقَّطٌ أو تحت مجلّدٍ منقَّط: بقايا بناءٍ لا تُخدَم — شاهدُ زمن البناء (‏`.mihrab-built-at`)،
    ونسخُ الترقيع الأصليّة (‏`.mihrab-nls-orig.json`، يقرؤها البناءُ لا المحرِّر)، و`.npmrc`."""
    return any(part.startswith(".") for part in rel.split("/"))


def files(root):
    """⇒ ([المساراتُ النسبيّة بشرطةٍ مائلة، مرتّبة]، [وصلاتٌ رمزيّة]) — بلا المنقَّط."""
    out, links = [], []
    for d, dirs, names in os.walk(root):
        dirs.sort()
        for n in sorted(names) + [x for x in dirs if os.path.islink(os.path.join(d, x))]:
            p = os.path.join(d, n)
            rel = os.path.relpath(p, root).replace(os.sep, "/")
            if os.path.islink(p):
                links.append(rel)
            elif not hidden(rel):
                out.append(rel)
    return sorted(out), sorted(links)


def problems(root):
    """أعطابُ الشجرة أمام حدود المضيف (قائمةٌ فارغةٌ إن سلمت)."""
    if not os.path.isdir(root):
        return ["لا شجرةَ في %s" % root]
    got, links = files(root)
    out = ["%s: وصلةٌ رمزيّة — المضيفُ الثابتُ لا يتبعها" % x for x in links]
    out += ["%s: يقرؤه المضيفُ إعدادًا لا ملفًّا يُخدَم — إعدادُه يُكتب عند النشر" % x
            for x in got if x.split("/")[0] in HOST_NAMES]
    if "index.html" not in got:
        out.append("لا index.html في جذر الشجرة — لا صفحةَ تُقلِع المحرِّر")
    if len(got) > MAX_FILES:
        out.append("%d ملفًّا والحدُّ %d" % (len(got), MAX_FILES))
    for rel in got:
        n = os.path.getsize(os.path.join(root, *rel.split("/")))
        if n > MAX_FILE:
            out.append("%s: %d بايتًا والحدُّ %d (‏%.1f من %.0f ميغابايت)"
                       % (rel, n, MAX_FILE, n / 1048576, MAX_FILE / 1048576))
    return out


def _sha(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def pack(root, out):
    """يحزم الشجرةَ في `out` حتميًّا. يرفع ValueError بالأعطاب قبل أن يكتب شيئًا."""
    probs = problems(root)
    if probs:
        raise ValueError("؛ ".join(probs))
    got, _ = files(root)
    tmp = out + ".new"
    try:   # لا يبقى `.new` يتيمٌ في dist/ فيرفعه أثرُ CI
        with open(tmp, "wb") as raw, gzip.GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as gz, \
                tarfile.open(fileobj=gz, mode="w", format=tarfile.PAX_FORMAT) as tar:
            for rel in got:
                p = os.path.join(root, *rel.split("/"))
                ti = tarfile.TarInfo(rel)
                ti.size, ti.mtime, ti.mode = os.path.getsize(p), 0, 0o644
                ti.uid = ti.gid = 0
                ti.uname = ti.gname = ""
                with open(p, "rb") as f:
                    tar.addfile(ti, f)
        os.replace(tmp, out)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    return got


def verify(out, root):
    """ما في الأرشيف = ما في الشجرة: الأسماءُ نفسُها، والبصمةُ نفسُها لكلّ ملفّ."""
    want, _ = files(root)
    seen, bad = [], []
    with tarfile.open(out, "r:gz") as tar:
        for m in tar:
            seen.append(m.name)
            if not m.isfile():
                bad.append("%s: ليس ملفًّا في الأرشيف" % m.name)
                continue
            h = hashlib.sha256(tar.extractfile(m).read()).hexdigest()
            if os.path.isfile(os.path.join(root, *m.name.split("/"))) and \
                    h != _sha(os.path.join(root, *m.name.split("/"))):
                bad.append("%s: محتواه في الأرشيف غيرُ ما في الشجرة" % m.name)
    if seen != want:
        bad.append("الأسماءُ تخالف الشجرة: %d في الأرشيف و%d في الشجرة" % (len(seen), len(want)))
    return bad


def main(argv):
    if len(argv) == 2 and argv[0] == "check":
        probs = problems(argv[1])
    elif len(argv) == 3 and argv[0] == "pack":
        try:
            names = pack(argv[1], argv[2])
        except (ValueError, OSError) as e:
            probs = [str(e)]
        else:
            probs = verify(argv[2], argv[1])
            if probs:
                os.remove(argv[2])
            else:
                big = max(names, key=lambda r: os.path.getsize(os.path.join(argv[1], *r.split("/"))))
                print("   ✅ %s: %d ملفًّا (الحدُّ %d)، أكبرُها %s ‏%.1f من %d ميغابايت، البصمة %s"
                      % (os.path.basename(argv[2]), len(names), MAX_FILES, big,
                         os.path.getsize(os.path.join(argv[1], *big.split("/"))) / 1048576,
                         MAX_FILE // 1048576, _sha(argv[2])[:12]))
    else:
        sys.stderr.write("الاستعمال: web_tree.py check <الشجرة> | pack <الشجرة> <الأرشيف>\n")
        return 2
    for p in probs:
        sys.stderr.write("❌ نسخةُ الويب [WEB-11]: %s\n" % p)
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
