# -*- coding: utf-8 -*-
"""[URL-01] محمِّلُ عناوين المشروع `build/lib/urls.py` على ما يجب أن يقبله ويرفضه.

كلُّ عنوانٍ في المشروع يمرّ منه بعد الطلبات 1ب و1ج، فخطؤه يصير خطأً في كلّ رابطٍ مشحون:
اشتقاقٌ يحلّ خطأً، أو مرشّحٌ يقصّ أكثرَ ممّا ينبغي، أو رمزٌ مجهولٌ يمرّ نصًّا حرفيًّا إلى
المحرّر. فيُقاس هنا على ملفّاتٍ مصنوعة، ثمّ على `urls.json` الحقيقيّ.

    python tests/static/test_urls.py
"""
import importlib.util
import json
import os
import subprocess
import sys
import tempfile

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
LOADER = os.path.join(ROOT, "build", "lib", "urls.py")
spec = importlib.util.spec_from_file_location("_urls", LOADER)
u = importlib.util.module_from_spec(spec)
spec.loader.exec_module(u)

BASE = {
    "site": "https://site.example/",
    "app": "https://app.example",
    "release_notes": "@@app@@/notes",
    "download_page": "@@site@@download/",
    "downloads": "https://files.example/dl/",
    "releases_manifest": "@@downloads@@releases.json",
    "repo": "https://git.example/org/repo",
}

bad = ran = 0


def report(ok, label, detail=""):
    global bad, ran
    ran += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok else " — " + detail))
    bad += not ok


def load(data):
    """⇒ (القيم أو None، رسالةُ الخطأ أو None)."""
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "urls.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(data, f)
        try:
            return u.load(p), None
        except (u.UrlsError, RecursionError) as e:   # انهيارٌ بلا كشف الدائرة يُقرأ سببًا لا يُخفيه
            return None, type(e).__name__ + ": " + str(e)


got, err = load(dict(BASE, _comment="تعليقٌ لا يُقرأ قيمة"))
report(err is None and got["release_notes"] == "https://app.example/notes"
       and got["download_page"] == "https://site.example/download/"
       and got["releases_manifest"] == "https://files.example/dl/releases.json"
       and "_comment" not in got,
       "الاشتقاقُ يُحَلّ، والتعليقُ ليس قيمة", f"{got!r} {err!r}")

for label, data, needle in (
    ("مفتاحٌ مجهولٌ في الاشتقاق يُفشِل", dict(BASE, download_page="@@nowhere@@download/"), "مفتاحٌ مجهول"),
    ("دائرةٌ في الاشتقاق تُفشِل", dict(BASE, site="@@download_page@@"), "دائرة"),
    ("عنوانٌ بلا https يُفشِل", dict(BASE, app="http://app.example"), "https"),
    ("‏`site` بلا شرطةٍ أخيرة يُفشِل", dict(BASE, site="https://site.example"), "ينتهي بـ`/`"),
    ("‏`app` بشرطةٍ أخيرة يُفشِل", dict(BASE, app="https://app.example/"), "بلا شرطةٍ أخيرة"),
    ("مرشّحٌ مجهولٌ في قيمة يُفشِل", dict(BASE, repo="@@app|host@@/r"), "ليس عنوانَ https محلولًا"),
    ("رمزٌ مشوَّهٌ داخل قيمة https يُفشِل", dict(BASE, repo="https://git.example/@@app|host@@"),
     "ليس عنوانَ https محلولًا"),
    ("مفتاحٌ بحروفٍ كبيرة يُفشِل", dict(BASE, Site="https://x.example/"), "مدخلٌ غيرُ صالح"),
    ("مفتاحٌ بلا قاعدةِ شرطة يُفشِل", dict(BASE, issues="https://x.example/y"), "بلا قاعدةِ شرطة"),
    ("مفتاحُ ملفٍّ بشرطةٍ أخيرة يُفشِل", dict(BASE, releases_manifest="https://files.example/dl/x/"),
     "بلا شرطةٍ أخيرة"),
    ("مرشّحٌ على قيمةٍ ليست https يُفشِل بـUrlsError لا بانهيار",
     dict(BASE, app="http://app.example", repo="@@app|origin@@/r"), "ليست https"),
):
    try:
        got, err = load(data)
    except Exception as e:  # انهيارٌ غيرُ UrlsError: يُعَدّ فشلًا لا يُسقط الجدول
        got, err = None, type(e).__name__ + ": " + str(e)
    report(got is None and err is not None and needle in err, label, f"{got!r} {err!r}")

urls, _e = load(BASE)
report(u.render("@@app|origin@@ @@app|bare@@ @@site|bare@@ @@download_page@@ "
                "@@release_notes|origin@@ @@download_page|origin@@", urls)
       == "https://app.example app.example site.example https://site.example/download/ "
          "https://app.example https://site.example",
       "المرشّحان: ‏origin يُبقي المخطّطَ والمضيف، وbare يحذف المخطّطَ والشرطةَ الأخيرة",
       repr(u.render("@@app|origin@@ @@app|bare@@ @@site|bare@@", urls)))

for label, text, needle in (
    ("رمزٌ بمفتاحٍ مجهول في نصٍّ يُفشِل لا يمرّ حرفيًّا", "انظر @@nowhere@@", "مفتاحٍ مجهول"),
    ("رمزٌ بمرشّحٍ مجهول في نصٍّ يُفشِل", "انظر @@site|host@@", "لا يُقرأ"),
    ("رمزٌ بحروفٍ كبيرة يُفشِل", "انظر @@SITE@@", "لا يُقرأ"),
):
    try:
        out, err = u.render(text, urls), None
    except u.UrlsError as e:
        out, err = None, str(e)
    report(out is None and err is not None and needle in err, label, f"{out!r} {err!r}")

src = "سطرٌ\r\n[دليل](@@site@@docs/)\r\nآخِر\n"
report(u.render(src, urls) == "سطرٌ\r\n[دليل](https://site.example/docs/)\r\nآخِر\n",
       "الاستبدالُ لا يمسّ ما خارجَ الرمز: نهاياتُ CRLF وLF كما هي", repr(u.render(src, urls)))

# الملفُّ الحقيقيّ: يُحمَّل، ومفاتيحُه التي سيقرؤها المشحونُ حاضرة.
real = u.load()
need = {"site", "app", "release_notes", "download_page", "downloads", "releases_manifest",
        "tunnel_server", "repo", "mirror"}
report(need <= set(real), "‏urls.json الحقيقيّ يُحمَّل وفيه مفاتيحُ المشحون كلُّها",
       "ناقص: " + ", ".join(sorted(need - set(real))))

r = subprocess.run([sys.executable, LOADER, "get", "release_notes"], capture_output=True)
# ‏stdoutُ ويندوز (‏newline="\r\n") مُحاكًى على كلّ منصّة: فلا ينجو المُصابُ urls-get-crlf على لينكس.
r_win = subprocess.run([sys.executable, "-c",
                        "import io, runpy, sys; "
                        "sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8', newline='\\r\\n'); "
                        "sys.argv = [sys.argv[1], 'get', 'release_notes']; "
                        "runpy.run_path(sys.argv[0], run_name='__main__')", LOADER], capture_output=True)
r2 = subprocess.run([sys.executable, LOADER, "get", "nowhere"], capture_output=True, text=True,
                    encoding="utf-8")
want = (real["release_notes"] + "\n").encode("utf-8")
report(r.returncode == 0 and r.stdout == want and r_win.returncode == 0 and r_win.stdout == want
       and r2.returncode == 1,
       "سطرُ الأوامر: ‏get يطبع القيمةَ المحلولة بـ\\n وحده (لا \\r على ويندوز)، ومفتاحٌ مجهولٌ يخرج بـ1",
       f"{r.returncode} {r.stdout!r} / win {r_win.returncode} {r_win.stdout!r} {r_win.stderr[-200:]!r} / {r2.returncode} {r2.stderr!r}")

# سطرُ الأوامر `render`: يعتمد عليه الطلبُ 1ب في bash.
with tempfile.TemporaryDirectory() as d:
    src_p, out_p = os.path.join(d, "in.txt"), os.path.join(d, "out.txt")
    with open(src_p, "wb") as f:
        f.write("أ\r\n@@repo@@\n".encode("utf-8"))
    r = subprocess.run([sys.executable, LOADER, "render", src_p, out_p], capture_output=True)
    with open(out_p, "rb") as f:
        out = f.read()
    report(r.returncode == 0 and out == ("أ\r\n" + real["repo"] + "\n").encode("utf-8"),
           "سطرُ الأوامر: ‏render يكتب الخرجَ بايتًا ببايت (CRLF كما هو)", repr((r.returncode, out)))
    with open(src_p, "wb") as f:
        f.write(b"@@nowhere@@")
    with open(out_p, "wb") as f:
        f.write(b"OLD")
    r = subprocess.run([sys.executable, LOADER, "render", src_p, out_p], capture_output=True)
    with open(out_p, "rb") as f:
        kept = f.read()
    report(r.returncode == 1 and kept == b"OLD" and not os.path.exists(out_p + ".tmp"),
           "سطرُ الأوامر: ‏render فاشلٌ يخرج بـ1 ولا يمسّ الهدف", repr((r.returncode, kept)))

# ‏[URL-02] قرّاءُ الملفّات المُصيَّرة: ‏`load_json` و`product()` و`write-ext`.
with tempfile.TemporaryDirectory() as d:
    up = os.path.join(d, "urls.json")
    with open(up, "w", encoding="utf-8") as f:
        json.dump(BASE, f)
    small = u.load(up)
    jp = os.path.join(d, "p.json")
    with open(jp, "w", encoding="utf-8") as f:
        f.write('{"a": "@@download_page@@", "b": ["@@app|origin@@"], "n": null}')
    got = u.load_json(jp, small)
    report(got == {"a": "https://site.example/download/", "b": ["https://app.example"], "n": None},
           "‏load_json يصيّر ثمّ يحلّل (نصوصٌ ومصفوفات، وnull كما هي)", repr(got))
    with open(jp, "w", encoding="utf-8") as f:
        f.write('{"a": "@@download_pag@@"}')
    try:
        u.load_json(jp, small)
        report(False, "‏load_json يرفض مفتاحًا مكتوبًا خطأً", "لم يرفض")
    except u.UrlsError as e:
        report("download_pag" in str(e), "‏load_json يرفض مفتاحًا مكتوبًا خطأً", str(e))
    out = json.loads(u.ext_data(small))
    report(out == small and u.ext_data(small) == u.ext_data(dict(reversed(list(small.items())))),
           "‏ext_data: القيمُ المحلولةُ كلُّها، وخرجُه لا يتبع ترتيبَ المفاتيح", repr(out)[:120])

# على الملفّات الحقيقيّة: هويّةُ المنتج مُصيَّرةٌ كاملةً، وسطرُ الأوامر `write-ext` و`product`.
prod = u.product()
left = [k for k, v in prod.items() if isinstance(v, str) and "@@" in v]
report(prod.get("nameLong") == "محراب" and not left and not any(k.startswith("_comment") for k in prod)
       and prod.get("downloadUrl") == real["download_page"],
       "‏product(): هويّةُ المنتج بلا رمزٍ باقٍ ولا تعليق، وdownloadUrl = download_page", repr(left))
with tempfile.TemporaryDirectory() as d:
    r = subprocess.run([sys.executable, LOADER, "write-ext", d], capture_output=True)
    with open(os.path.join(d, "data", "urls.json"), "rb") as f:
        wrote = f.read()
    r2 = subprocess.run([sys.executable, LOADER, "write-ext", os.path.join(d, "nowhere")],
                        capture_output=True)
    report(r.returncode == 0 and wrote == u.ext_data().encode("utf-8") and r2.returncode == 1,
           "سطرُ الأوامر: ‏write-ext يكتب data/urls.json بايتًا ببايت، ومجلّدٌ غائبٌ يخرج بـ1",
           repr((r.returncode, r2.returncode, r2.stderr[-120:])))
r = subprocess.run([sys.executable, LOADER, "product", "releaseNotesBaseUrl"], capture_output=True)
r2 = subprocess.run([sys.executable, LOADER, "product", "updateUrl"], capture_output=True)
report(r.returncode == 0 and r.stdout == (real["release_notes"] + "\n").encode("utf-8")
       and r2.returncode == 1 and "لا مفتاحَ نصّيًّا".encode("utf-8") in r2.stderr,
       "سطرُ الأوامر: ‏product يطبع المفتاحَ مُصيَّرًا، ومفتاحٌ ليس نصًّا يخرج بـ1",
       repr((r.returncode, r.stdout, r2.returncode)))

TOTAL = 27
if ran != TOTAL:
    print(f"  ❌ شُغِّلت {ran} حالةً لا {TOTAL} — حالةٌ سقطت من الجدول")
    bad += 1
print(f"─── {ran - bad}/{TOTAL} ───")
sys.exit(1 if bad else 0)
