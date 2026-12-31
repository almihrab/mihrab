# -*- coding: utf-8 -*-
"""[DEP-03] نشرُ المحرِّر (‏`app-deploy.yml` و`build/lib/app_host.py`): المانيفست، والأرشيف، والمضيف.

النشرُ نفسُه لا يُقاس قبل الدمج (يحتاج المفتاحَ وإصدارًا يحمل `web`)، فيُقاس ما يقرّر قبله وبعده:
  • ‏`app_host.py manifest`: مانيفستٌ بلا `web` ⇒ إعلانٌ ولا نشر، و`web` معطوبٌ ⇒ أحمر.
  • ‏`app_host.py unpack`: أرشيفٌ يخالف بصمتَه أو حجمَه، أو يحمل ما ليس ملفًّا نسبيًّا ⇒ لا يُكتب شيء.
  • إعدادُ المضيف: السياسةُ على `/` وحده بقيمها كلِّها، وعاملٌ بلا شيفرةٍ ولا `routes`.
  • حدودُ الوظيفة: main وحده، والمفتاحُ في خطوتي Cloudflare وحدهما، وwrangler من القفل.
  • خطوةُ التحقّق كما هي على مضيفٍ مزيَّف: كلُّ فرعٍ برمز خروجه ورسالته.

    python tests/static/test_app_deploy.py
"""
import contextlib
import importlib.util
import io
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from urllib.parse import urlsplit

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")
sys.dont_write_bytecode = True

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
LIB = os.path.join(ROOT, "build", "lib")
WF = os.path.join(ROOT, ".github", "workflows", "app-deploy.yml")
sys.path.insert(0, LIB)
spec = importlib.util.spec_from_file_location("_app_host", os.path.join(LIB, "app_host.py"))
ah = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ah)
import web_tree  # noqa: E402

bad = ran = 0
# العددُ ثابت: حالةٌ تسقط من الجدول، أو فرعٌ لا يُبلَغ، يُنقص `ran` والاختبارُ أخضر.
TOTAL = 71


def report(ok, label, detail=""):
    global bad, ran
    ran += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok else " — " + detail))
    bad += not ok


SHA = "ab" * 32
GOOD = {"version": "1.2.3", "web": {"file": "Mihrab-1.2.3-web.tar.gz", "size": 10, "sha256": SHA}}


def man(doc):
    with tempfile.TemporaryDirectory() as tmp:
        p = os.path.join(tmp, "releases.json")
        with open(p, "w", encoding="utf-8") as f:
            json.dump(doc, f)
        return ah.manifest(p)


# ── المانيفست ──
pairs, msg, rc = man({"version": "1.2.3", "assets": []})
report(rc == 0 and pairs == [("web", "false")] and msg.startswith("::notice::") and "1.2.3" in msg,
       "مانيفستٌ بلا `web` ⇒ ‏web=false وإعلانٌ، لا خطأ", repr((pairs, msg, rc)))
pairs, msg, rc = man(GOOD)
report(rc == 0 and dict(pairs) == {"web": "true", "version": "1.2.3", "tag": "v1.2.3", "file": GOOD["web"]["file"],
                                   "sha256": SHA, "size": "10"},
       "‏`web` سليم ⇒ الوسمُ والملفُّ والبصمةُ والحجم", repr((pairs, msg, rc)))
for web, why, label in (
        (dict(GOOD["web"], file="Mihrab-1.2.2-web.tar.gz"), "الملفّ", "ملفٌّ لإصدارٍ آخر"),
        (dict(GOOD["web"], file="../x/Mihrab-1.2.3-web.tar.gz"), "الملفّ", "ملفٌّ بمسار"),
        (dict(GOOD["web"], sha256=SHA.upper()), "البصمة", "بصمةٌ بغير صيغتها"),
        (dict(GOOD["web"], sha256=None), "البصمة", "بلا بصمة"),
        (dict(GOOD["web"], size=0), "الحجم", "حجمٌ صفر"),
        (dict(GOOD["web"], size=True), "الحجم", "حجمٌ منطقيّ"),
        (dict(GOOD["web"], size="10"), "الحجم", "حجمٌ نصّ"),
        ("Mihrab-1.2.3-web.tar.gz", "ليس كائنًا", "‏`web` نصٌّ لا كائن")):
    pairs, msg, rc = man(dict(GOOD, web=web))
    report(rc == 1 and pairs == [] and msg.startswith("::error::") and why in msg,
           "‏`web` معطوب (%s) ⇒ أحمرُ بسببه" % label, repr((pairs, msg, rc)))
pairs, msg, rc = man(dict(GOOD, version="1.2.3 x"))
report(rc == 1 and "الإصدار" in msg, "إصدارٌ بمحرفٍ لا يصلح وسمًا ⇒ أحمر", repr((msg, rc)))

# المخرَجُ في $GITHUB_OUTPUT من سطر الأوامر، ولا شيءَ فيه على عطب.
with tempfile.TemporaryDirectory() as tmp:
    out = os.path.join(tmp, "out")
    rel = os.path.join(tmp, "r.json")
    for doc, want_rc in ((GOOD, 0), (dict(GOOD, web=dict(GOOD["web"], size=0)), 1)):
        with open(rel, "w", encoding="utf-8") as f:
            json.dump(doc, f)
        open(out, "w").close()
        r = subprocess.run([sys.executable, os.path.join(LIB, "app_host.py"), "manifest", rel],
                           env=dict(os.environ, GITHUB_OUTPUT=out, PYTHONIOENCODING="utf-8"), capture_output=True)
        written = open(out, encoding="utf-8").read()
        if want_rc == 0:
            report(r.returncode == 0 and "web=true\n" in written and "tag=v1.2.3\n" in written,
                   "سطرُ الأوامر يكتب المخرَجَ في $GITHUB_OUTPUT", repr((r.returncode, written)))
        else:
            report(r.returncode == 1 and written == "", "مانيفستٌ معطوب ⇒ لا مخرَجَ يُكتب ولا ‏web=true",
                   repr((r.returncode, written)))


# ── الأرشيف ──
TREE = {
    "index.html": b"<html>page</html>",
    "product.web.js": b"globalThis._MIHRAB_PRODUCT={}",
    "node_modules/@xterm/xterm/lib/xterm.js": b"xterm",
    "out/vs/workbench/workbench.web.main.internal.css": b"css",
    "out/vs/workbench/services/extensions/worker/webWorkerExtensionHostIframe.html": b"<html>iframe</html>",
    "out/vs/workbench/contrib/webview/browser/pre/index.html": b"<html>webview</html>",
}
NOT_FOUND = b"<html>404</html>"


def make_tree(base, files):
    for rel, data in files.items():
        p = os.path.join(base, *rel.split("/"))
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "wb") as f:
            f.write(data)


def raw_tar(path, members):
    """أرشيفٌ يدويٌّ بأعضاءٍ لا يكتبها `web_tree.pack`: ‏(اسم، نوع، محتوى أو هدف)."""
    with tarfile.open(path, "w:gz") as tar:
        for name, kind, data in members:
            ti = tarfile.TarInfo(name)
            if kind == "file":
                ti.size = len(data)
                tar.addfile(ti, io.BytesIO(data))
            else:
                ti.type = tarfile.SYMTYPE
                ti.linkname = data
                tar.addfile(ti)


def sha(path):
    return ah._sha(path)


def unpack(archive, work, size=None, digest=None):
    nf = os.path.join(os.path.dirname(work), "404.html")
    with open(nf, "wb") as f:
        f.write(NOT_FOUND)
    try:
        return ah.unpack(archive, digest or sha(archive), os.path.getsize(archive) if size is None else size, nf, work), None
    except ValueError as e:
        return None, str(e)
    except Exception as e:   # عطبٌ غيرُ مقصود (‏KeyError من وصلةٍ تُتبَع) يُرى برسالةٍ لا بسقوط الاختبار
        return None, "%s: %s" % (type(e).__name__, e)


with tempfile.TemporaryDirectory() as tmp:
    src = os.path.join(tmp, "src")
    make_tree(src, TREE)
    arc = os.path.join(tmp, "web.tar.gz")
    with contextlib.redirect_stdout(io.StringIO()):
        web_tree.pack(src, arc)

    work = os.path.join(tmp, "w1")
    n, err = unpack(arc, work)
    app = os.path.join(work, "app")
    same = all(open(os.path.join(app, *k.split("/")), "rb").read() == v for k, v in TREE.items())
    report(err is None and n == len(TREE) and same, "أرشيفٌ سليم ⇒ الشجرةُ كما حُزمت", repr((n, err)))
    report(os.path.isfile(os.path.join(app, "_headers")) and open(os.path.join(app, "404.html"), "rb").read() == NOT_FOUND
           and open(os.path.join(app, "_redirects"), encoding="utf-8").read() == ah.build_redirects(),
           "‏_headers و_redirects وصفحةُ ‎404‎ في جذر ما يُرفع")
    try:   # شاهدٌ فارغٌ أو معطوبٌ يُرى فحصًا أحمرَ لا سقوطًا للاختبار
        _wit = json.load(open(os.path.join(app, "mihrab-web.json"), encoding="utf-8")) if err is None else None
    except (OSError, ValueError) as e:
        _wit = "%s: %s" % (type(e).__name__, e)
    report(_wit == {"file": "web.tar.gz", "size": os.path.getsize(arc), "sha256": sha(arc)},
           "‏mihrab-web.json شاهدُ الإصدار: الملفُّ والحجمُ والبصمة كما في `web` المانيفست", repr(_wit))
    FRAMES = ["out/vs/workbench/services/extensions/worker/webWorkerExtensionHostIframe.html",
              "out/vs/workbench/contrib/webview/browser/pre/index.html"]
    report(open(os.path.join(work, "frames.txt"), encoding="utf-8").read() == "".join(p + "\n" for p in FRAMES),
           "‏frames.txt يسمّي مستندَي الإطار، والتحقّقُ يقرؤه")
    cfg = json.load(open(os.path.join(work, "wrangler.json"), encoding="utf-8")) if err is None else {}
    report(cfg.get("assets", {}).get("directory") == "app" and not os.path.exists(os.path.join(app, "wrangler.json"))
           and open(os.path.join(work, "csp.txt"), encoding="utf-8").read() == ah.CSP + "\n",
           "‏wrangler.json وcsp.txt بجوار الشجرة لا فيها (لا يُخدَمان)", repr(cfg))

    for kw, why, label in ((dict(size=os.path.getsize(arc) + 1), "بايتًا", "حجمٌ يخالف المانيفست"),
                           (dict(digest="0" * 64), "بصمةُ الأرشيف", "بصمةٌ تخالف المانيفست")):
        w = os.path.join(tmp, "w-" + label[:3])
        n, err = unpack(arc, w, **kw)
        report(err is not None and why in err and not os.path.exists(os.path.join(w, "app")),
               label + " ⇒ يُرفض قبل أن يُفكّ شيء", repr(err))

    n, err = unpack(arc, work)
    report(err is not None and "موجودٌ قبل الفكّ" in err, "مجلّدُ الشجرة قائمٌ قبل الفكّ ⇒ يُرفض (لا خلطَ بإصدارٍ سابق)",
           repr(err))

    for members, label in (
            ([("index.html", "file", b"x"), ("../evil", "file", b"x")], "عضوٌ يصعد خارج الشجرة"),
            ([("index.html", "file", b"x"), ("/abs", "file", b"x")], "عضوٌ بمسارٍ مطلق"),
            ([("index.html", "file", b"x"), ("a/./b", "file", b"x")], "عضوٌ بمقطع `.`"),
            ([("index.html", "file", b"x"), ("C:x", "file", b"x")], "عضوٌ بنقطتين (‏`C:x` على ويندوز خارج الشجرة)"),
            ([("index.html", "file", b"x"), ("link", "sym", "/etc/passwd")], "وصلةٌ رمزيّة")):
        a = os.path.join(tmp, "bad.tar.gz")
        raw_tar(a, members)
        w = os.path.join(tmp, "w-bad")
        n, err = unpack(a, w)
        report(err is not None and "ليس ملفًّا نسبيًّا" in err and not os.path.exists(os.path.join(w, "app"))
               and not os.path.exists(os.path.join(tmp, "evil")),
               label + " ⇒ يُرفض قبل أن يُكتب شيء", repr(err))
        shutil.rmtree(w, ignore_errors=True)

    for gone in FRAMES:
        a = os.path.join(tmp, "f.tar.gz")
        raw_tar(a, [(k, "file", v) for k, v in TREE.items() if k != gone])
        w = os.path.join(tmp, "w-f")
        n, err = unpack(a, w)
        report(err is not None and "مستندُ إطارٍ غائب: " + gone in err and not os.path.exists(os.path.join(w, "wrangler.json")),
               "شجرةٌ بلا " + gone.rsplit("/", 1)[-1] + " ⇒ تُرفض قبل الرفع", repr(err))
        shutil.rmtree(w, ignore_errors=True)

    for extra, why, label in (({"404.html": b"x"}, "404.html في الشجرة", "شجرةٌ فيها 404.html"),
                              ({"_headers": b"x"}, "_headers", "شجرةٌ فيها إعدادُ مضيف [WEB-11]"),
                              ({"mihrab-web.json": b"{}"}, "mihrab-web.json في الشجرة", "شجرةٌ فيها شاهدُ إصدار")):
        a = os.path.join(tmp, "x.tar.gz")
        raw_tar(a, [(k, "file", v) for k, v in dict(TREE, **extra).items()])
        w = os.path.join(tmp, "w-x")
        n, err = unpack(a, w)
        nf = os.path.join(w, "app", "404.html")
        report(err is not None and why in err and not (os.path.exists(nf) and open(nf, "rb").read() == NOT_FOUND),
               label + " ⇒ يُرفض ولا تُكتب صفحةُ الموقع فوقه", repr(err))
        shutil.rmtree(w, ignore_errors=True)


# ── إعدادُ المضيف: يُقرأ من النصّ كما يقرؤه المضيف، ويُقابَل بقيمٍ مكتوبةٍ هنا لا مستوردة ──
def parse_headers(text):
    blocks, cur = {}, None
    for line in text.splitlines():
        if line and not line[0].isspace():
            cur = blocks.setdefault(line, {})
        elif line.strip():
            k, _, v = line.strip().partition(":")
            k, v = k.strip().lower(), v.strip()
            cur[k] = cur[k] + ", " + v if k in cur else v   # المضيفُ يجمع المكرّرَ بفاصلة
    return blocks


H = parse_headers(ah.build_headers())
_URLS = json.load(open(os.path.join(ROOT, "urls.json"), encoding="utf-8"))
_SITE = "%s://%s" % urlsplit(_URLS["site"])[:2]
# ‏[WEB-13] كلُّ اسمٍ تحت نطاق `webview` (يبدأ ببصمةٍ لا تُعرَف مسبقًا)، لا النطاقُ نفسُه ولا أصلُنا.
_WEBVIEW_FRAMES = "https://*." + urlsplit(_URLS["webview"]).netloc
WANT = {
    "default-src": {"'none'"},
    "script-src": {"'self'", "'unsafe-eval'"},
    "style-src": {"'self'", "'unsafe-inline'"},
    "img-src": {"'self'", "data:", "blob:", "https://open-vsx.org", "https://openvsx.eclipsecontent.org"},   # [WEB-29]
    "font-src": {"'self'", "data:", "https://open-vsx.org", "https://openvsx.eclipsecontent.org"},   # [WEB-29]
    "media-src": {"'self'", "data:", "blob:"},
    "connect-src": {"'self'", "data:", "blob:", "https://open-vsx.org", "https://openvsx.eclipsecontent.org",
                    "https://raw.githubusercontent.com", _SITE},
    "worker-src": {"'self'", "blob:"},
    "child-src": {"'self'", "blob:"},
    "frame-src": {"'self'", "blob:", _WEBVIEW_FRAMES},
    "manifest-src": {"'self'"},
    "base-uri": {"'none'"},
    "form-action": {"'none'"},
    "frame-ancestors": {"'none'"},
}
for _page in ("/", "/index.html"):   # كلاهما يخدم الصفحة (بلا معالجة HTML)
    csp = {w[0]: set(w[1:]) for w in (p.split() for p in H.get(_page, {}).get("content-security-policy", "").split(";")) if w}
    report(csp == WANT, "السياسةُ على `%s` توجيهًا توجيهًا بقيمه كاملة (‏frame-ancestors 'none' وأصلُ site في connect-src)" % _page,
           repr({k: (csp.get(k), WANT.get(k)) for k in set(csp) | set(WANT) if csp.get(k) != WANT.get(k)}))
report(set(H) == {"/*", "/", "/index.html", "/extensions/*"} and
       not any("content-security-policy" in H.get(p, {}) for p in ("/*", "/extensions/*")),
       "لا سياسةَ إلّا على الصفحة (‏`/out/*` يحمل سياستَيه المنبعيّتين)", repr(H))
report([p for p in H if "access-control-allow-origin" in H[p]] == ["/extensions/*"] and
       H["/extensions/*"] == {"access-control-allow-origin": "*"},
       "ملفّاتُ `/extensions/` وحدها تُقرأ من أصلٍ آخر: سكربتاتُ معاينة Markdown وخلايا الدفتر تطلبها صفحةٌ على نطاق `webview` [T962]", repr(H))
report(ah.build_redirects() == "/ /index.html 200\n",
       "‏`/` يُعاد كتابتُه إلى الصفحة بـ‎200‎ (بلا معالجة HTML لا يُخدَم)", repr(ah.build_redirects()))
report(not (set(H.get("/*", {})) & (set(H.get("/", {})) | set(H.get("/index.html", {}))))
       and H.get("/*", {}).get("x-content-type-options") == "nosniff",
       "لا اسمَ في الكتلتين المتداخلتين (المضيفُ يجمعه بفاصلة)، و`nosniff` على كلّ ملفّ", repr(H))
cfg = ah.build_config()
report(cfg.get("assets") == {"directory": "app", "not_found_handling": "404-page", "html_handling": "none"} and
       not {"main", "routes", "route"} & set(cfg) and cfg.get("workers_dev") is True,
       "عاملٌ بلا شيفرةٍ ولا `routes` (النطاقُ يُربط يدويًّا)، وصفحةُ ‎404‎ لكلّ مسارٍ مفقود، و`.html` بلا تحويل",
       repr(cfg))
report(re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(cfg.get("compatibility_date"))) is not None,
       "تاريخُ التوافق ثابتٌ مكتوب", repr(cfg.get("compatibility_date")))


# ── السير ──
with open(WF, encoding="utf-8") as f:
    text = f.read()


def job(name):
    m = re.search(r"^  " + name + r":\n(.*?)(?=^  [A-Za-z_-]+:\s*$|\Z)", text, re.M | re.S)
    return m.group(1) if m else ""


PREP, CF = job("prepare"), job("cloudflare")
report(bool(PREP) and bool(CF), "الوظيفتان `prepare` و`cloudflare` في app-deploy.yml")
report("secrets." not in PREP and "secrets." not in text.split("\njobs:")[0],
       "لا مفتاحَ في `prepare` ولا على مستوى السير (تنفّذ شيفرةَ الشجرة)")
report(re.search(r"^permissions:\n  contents: read\n(?!  )", text, re.M) is not None,
       "صلاحيّاتُ السير قراءةٌ وحدها")
_if = re.search(r"^    if: (.*)$", CF, re.M)
report(bool(_if) and " ".join(_if.group(1).split()) == "github.ref == 'refs/heads/main' && needs.prepare.outputs.web == 'true'",
       "‏`cloudflare` على main وحده وحين يحمل المانيفستُ `web`", repr(_if.group(1) if _if else None))
report(re.search(r"^    environment:\n      name: cloudflare$", CF, re.M) is not None and
       re.search(r"^    permissions:\n      contents: read\n(?!      )", CF, re.M) is not None,
       "‏`cloudflare` في بيئة `cloudflare` (قاعدةُ الفرع وسرّاه) بصلاحيّة قراءة")
report(all(re.search(r"^    defaults:\n      run:\n(?:        .*\n)*?        shell: bash\n", j, re.M) for j in (PREP, CF)),
       "الخطواتُ بـ`shell: bash` (‏-eo pipefail) في الوظيفتين")
_jobenv = re.search(r"^    env:\n((?:      .*\n)+)", CF, re.M)
_steps = re.findall(r"^      - name: (.*)\n        env:\n(?:          .*\n)*?          CLOUDFLARE_API_TOKEN: \$\{\{ secrets\.", CF, re.M)
report(_jobenv is not None and "secrets." not in _jobenv.group(1) and CF.count("secrets.CLOUDFLARE_API_TOKEN") == 2
       and _steps == ["عنوانُ workers.dev للحساب", "النشرُ إلى Cloudflare Workers"],
       "المفتاحُ في خطوتي العنوان والنشر وحدهما، والعنوانُ قبل النشر", repr(_steps))
report("npm ci --ignore-scripts" in CF and "npx --yes" not in text and CF.count("npx --no-install wrangler") == 1
       and "sparse-checkout: .github/cloudflare/" in CF,
       "wrangler من القفل وحده، ولا شيءَ من الشجرة يُنفَّذ مع المفتاح")
_w = re.search(r"^      WORKER: (\S+)", CF, re.M)
_t = re.search(r"^      TRIES: (\d+)", CF, re.M)
report(bool(_t) and _t.group(1) == "30", "مهلةُ التحقّق ثلاثون سؤالًا (خمسُ دقائق لعاملٍ جديد)", repr(_t and _t.group(1)))
report(bool(_w) and _w.group(1) == ah.WORKER, "اسمُ العامل في السير = ‏`WORKER` في app_host.py",
       repr(_w.group(1) if _w else None))
_gated = re.findall(r"^      - (?:name: .*\n        |uses: .*\n        )if: steps\.manifest\.outputs\.web == 'true'$", PREP, re.M)
report(len(_gated) == 3, "التنزيلُ والفكُّ ورفعُ الأثر لا تعمل بلا `web`", "%d من 3" % len(_gated))
_fetch, _build = PREP.find("python build/fetch_docs_media.py\n"), PREP.find("python site/build.py\n")
report(0 <= _fetch < _build, "فيديو التوثيق يُجلَب قبل بناء الموقع (صفحةُ ‎404‎) [MEDIA-01]",
       "%d، %d" % (_fetch, _build))


# ── خطوةُ التحقّق على مضيفٍ مزيَّف ──
def _bash():
    """bash الذي يشغّل السكربتات: على ويندوز bash ‏Git لا ‏WSL (‏System32 يسبقه في PATH من PowerShell)."""
    found = shutil.which("bash")
    if os.name != "nt" or (found and "system32" not in found.lower()):
        return found
    git = shutil.which("git")
    for rel in ((os.pardir, "bin", "bash.exe"), (os.pardir, os.pardir, "bin", "bash.exe")):
        c = os.path.normpath(os.path.join(os.path.dirname(git or ""), *rel))
        if git and os.path.isfile(c):
            return c
    return None


def run_block(name):
    m = re.search(r"^      - name: " + re.escape(name) + r"\n(?:        (?!run:).*\n)*        run: \|\n((?:(?:          .*)?\n)+)",
                  CF, re.M)
    return "\n".join(l[10:] for l in m.group(1).splitlines()) + "\n" if m else ""


VERIFY_SH = run_block("تحقّقٌ ممّا يخدمه المضيف")
SUB_SH = run_block("عنوانُ workers.dev للحساب")
report(bool(VERIFY_SH) and bool(SUB_SH), "خطوتا العنوان والتحقّق تُستخرَجان")

# المضيفُ يخدم من `$M_SERVED` (نسخةُ الشجرة)، والمفاتيحُ تعطب ما يُسأل عنه واحدًا واحدًا.
CURL = r'''#!/bin/bash
out=""; fmt=""; head=0; url=""; follow=0
while [ $# -gt 0 ]; do case "$1" in -o) out=$2; shift 2;; -w) fmt=$2; shift 2;; -H|--max-redirs) shift 2;; -sSI|-I) head=1; shift;; -L) follow=1; shift;; -*) shift;; *) url=$1; shift;; esac; done
case "$url" in
  https://$WORKER.acct.workers.dev/*) path=${url#https://$WORKER.acct.workers.dev/};;
  *) echo "curl: عنوانٌ لا يعرفه المضيفُ المزيَّف: $url" >&2; exit 7;;
esac
[ "$M_NET" = fail ] && { echo "curl: (35) TLS connect error" >&2; exit 35; }
# ما قِيس بـ`wrangler dev`: ‏`@` يُحوَّل إلى `%40` بـ307 دائمًا، و`x.html` إلى `x` مع المعالجة الافتراضيّة.
redir=0
case "$path" in *@*) redir=1;; out/*.html) [ -n "$M_HTMLREDIR" ] && redir=1;; esac
if [ "$head" = 1 ]; then
  if [ "$redir" = 1 ]; then printf 'HTTP/2 307\r\n'; exit 0; fi
  printf 'HTTP/2 200\r\n'
  if { [ -z "$path" ] && [ "$M_CSP" != no ]; } || { [ "$path" = index.html ] && [ "$M_IDXCSP" != no ]; }; then
    printf 'content-security-policy: %s\r\n' "${M_CSPVAL:-$(tr -d '\r\n' < "$M_CSPFILE")}"; fi
  if [ "${path#out/}" != "$path" ] && [ -n "$M_OUTCSP" ]; then printf 'Content-Security-Policy: x\r\n'; fi
  exit 0
fi
if [ "$redir" = 1 ] && [ "$follow" = 0 ]; then
  if [ -n "$out" ]; then : > "$out"; fi; [ -n "$fmt" ] && printf 307; exit 0
fi
[ -z "$path" ] && path=index.html
code=200; file="$M_SERVED/$path"
if [ "$path" = index.html ]; then
  n=$(( $(cat "$M_STATE/root" 2>/dev/null || echo 0) + 1 )); echo $n > "$M_STATE/root"
  [ -n "$M_STALE" ] && [ "$n" -le "$M_STALE" ] && file="$M_STATE/old"
fi
[ "$path" = mihrab-web.json ] && [ -n "$M_WITNESS" ] && file="$M_STATE/old"
case "$path" in node_modules/*) [ -n "$M_NM" ] && code=$M_NM;; out/*.html) [ -n "$M_FRAME" ] && code=$M_FRAME;; esac
if [ ! -f "$file" ] || [ "$code" = 404 ]; then code=${M_404:-404}; file="$M_SERVED/404.html"; [ -n "$M_404BODY" ] && file="$M_STATE/old"; fi
if [ -n "$out" ]; then cat "$file" > "$out"; else cat "$file"; fi
[ -n "$fmt" ] && printf '%s' "$code"
exit 0
'''
SLEEP = '#!/bin/bash\necho "$1" >> "$M_STATE/sleeps"\n'
BASH = _bash()

# واجهةُ Cloudflare لخطوة العنوان: رمزُ ‏`M_CODE` وجسمُ `M_BODY`، و000 انقطاع.
SUB_CURL = r'''#!/bin/bash
out=""; fmt=""
while [ $# -gt 0 ]; do case "$1" in -o) out=$2; shift 2;; -w) fmt=$2; shift 2;; -H) shift 2;; *) shift;; esac; done
if [ "$M_CODE" = 000 ]; then echo "curl: (6) Could not resolve host" >&2; [ -n "$fmt" ] && printf 000; exit 6; fi
printf '%s' "$M_BODY" > "$out"; printf '%s' "$M_CODE"
'''
JQF = r'''#!/bin/bash
exec "$M_PY" -c '
import json, sys
v = json.load(open(sys.argv[2], encoding="utf-8"))
for k in sys.argv[1].lstrip(".").split("."):
    v = v.get(k) if isinstance(v, dict) else None
print("null" if v is None else v)' "$2" "$3"
'''


def subdomain(**env):
    """خطوةُ العنوان ⇒ (رمزُ الخروج، الإخراج، ما كُتب في GITHUB_ENV)."""
    with tempfile.TemporaryDirectory() as tmp:
        b = os.path.join(tmp, "bin")
        os.makedirs(b)
        tools = {"curl": SUB_CURL}
        if not shutil.which("jq"):
            tools["jq"] = JQF
        for n, body in tools.items():
            with open(os.path.join(b, n), "w", encoding="utf-8", newline="\n") as f:
                f.write(body)
        sh = os.path.join(tmp, "step.sh")
        with open(sh, "w", encoding="utf-8", newline="\n") as f:
            f.write(SUB_SH)
        genv = os.path.join(tmp, "github_env")
        open(genv, "w").close()
        e = dict(os.environ, RUNNER_TEMP=tmp, GITHUB_ENV=genv, CLOUDFLARE_API_TOKEN="t", CLOUDFLARE_ACCOUNT_ID="a",
                 M_PY=sys.executable)
        e.update(env)
        r = subprocess.run([BASH, "-c", 'chmod +x "$1"/*; PATH="$(cygpath -u "$1" 2>/dev/null || echo "$1"):$PATH"; '
                            'exec bash --noprofile --norc -eo pipefail "$2"', "_", b, sh], env=e, capture_output=True)
        return r.returncode, (r.stdout + r.stderr).decode("utf-8", "replace"), open(genv, encoding="utf-8").read()


def verify(**env):
    """⇒ (رمزُ الخروج، الإخراج، عددُ مرّات النوم)."""
    with tempfile.TemporaryDirectory() as tmp:
        b, st, ws = (os.path.join(tmp, x) for x in ("bin", "state", "ws"))
        for d in (b, st):
            os.makedirs(d)
        app = os.path.join(ws, "work", "app")
        make_tree(app, dict(TREE, **{"404.html": NOT_FOUND, "mihrab-web.json": b'{"file": "x"}\n'}))
        with open(os.path.join(ws, "work", "csp.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write(ah.CSP + "\n")
        with open(os.path.join(ws, "work", "frames.txt"), "w", encoding="utf-8", newline="\n") as f:
            f.write("".join(p + "\n" for p in ah.FRAMES))
        with open(os.path.join(st, "old"), "wb") as f:
            f.write(b"old")
        for n, body in (("curl", CURL), ("sleep", SLEEP)):
            with open(os.path.join(b, n), "w", encoding="utf-8", newline="\n") as f:
                f.write(body)
        sh = os.path.join(tmp, "step.sh")
        with open(sh, "w", encoding="utf-8", newline="\n") as f:
            f.write(VERIFY_SH)
        # بلا المفتاح: خطوةُ التحقّق لا تكلّم الواجهة، والعنوانُ (‏SUB) من خطوته.
        e = dict(os.environ, M_STATE=st, M_SERVED=app, M_CSPFILE=os.path.join(ws, "work", "csp.txt"), RUNNER_TEMP=st,
                 GITHUB_WORKSPACE=ws, WORKER=ah.WORKER, LC_ALL="C.UTF-8", TRIES="3", SUB="acct")   # المهلةُ تُقاس نصًّا أعلاه، وتُشغَّل قصيرة
        e.update(env)
        r = subprocess.run([BASH, "-c", 'chmod +x "$1"/*; PATH="$(cygpath -u "$1" 2>/dev/null || echo "$1"):$PATH"; '
                            'exec bash --noprofile --norc -eo pipefail "$2"', "_", b, sh], env=e, capture_output=True)
        out = (r.stdout + r.stderr).decode("utf-8", "replace")
        p = os.path.join(st, "sleeps")
        slept = open(p).read().split().count("10") if os.path.exists(p) else 0
        return r.returncode, out, slept


if not BASH:
    report(False, "خطوةُ التحقّق على مضيفٍ مزيَّف", "لا bash في PATH")
elif VERIFY_SH:
    rc, out, slept = verify()
    report(rc == 0 and slept == 0 and "workers.dev" in out, "المضيفُ يخدم هذا الإصدار ⇒ أخضرُ من أوّل سؤال",
           repr((rc, slept, out[-300:])))
    rc, out, slept = verify(M_STALE="2")
    report(rc == 0 and slept == 2, "انتشارٌ يتأخّر سؤالين ⇒ ينتظر ثمّ يخضرّ", repr((rc, slept, out[-300:])))
    for env, why, label in (
            (dict(M_CSP="no"), "سياسةً غيرَ المكتوبة", "‏`/` بلا سياسة (لم يقرأ `_headers`)"),
            (dict(M_CSPVAL="default-src 'none'"), "سياسةً غيرَ المكتوبة", "سياسةٌ غيرُ المكتوبة على `/`"),
            (dict(M_STALE="99"), "أو غيرَ ما رُفع", "صفحةٌ من إصدارٍ سابق"),
            (dict(M_NM="404"), "node_modules", "ملفٌّ تحت `node_modules/` لم يُرفع"),
            (dict(M_WITNESS="old"), "mihrab-web.json أعاد 200 أو غيرَ ما رُفع", "شاهدُ إصدارٍ سابق (نشرٌ لم يصل)"),
            (dict(M_IDXCSP="no"), "index.html يرسل سياسةً غيرَ المكتوبة", "‏`/index.html` بلا سياسة (يخدم الصفحةَ نفسَها)"),
            (dict(M_OUTCSP="1"), "يرسل سياسةَ الصفحة", "سياسةُ الصفحة على مستندَي الإطار تحت `/out/`"),
            (dict(M_FRAME="404"), "webWorkerExtensionHostIframe.html أعاد 404", "مستندُ إطارٍ لم يُرفع"),
            (dict(M_HTMLREDIR="1"), "webWorkerExtensionHostIframe.html أعاد 307", "مستندُ الإطار يُحوَّل (‏`html_handling` الافتراضيّ)"),
            (dict(M_404="200"), "مسارٌ مفقودٌ أعاد 200", "مسارٌ مفقودٌ بـ‎200‎"),
            (dict(M_404BODY="1"), "مسارٌ مفقودٌ أعاد 404 أو غيرَ صفحة 404", "صفحةُ ‎404‎ غيرُ صفحة الموقع"),
            (dict(M_NET="fail"), "لا يُتَّصل به", "عنوانٌ لا يُتَّصل به")):
        rc, out, slept = verify(**env)
        report(rc == 1 and "::error::" in out and why in out and slept == 3 and "wrangler rollback --name mihrab-app" in out,
               label + " ⇒ يسقط بعد مهلته برسالته وأمرِ التراجع", repr((rc, slept, out[-300:])))

    # ── خطوةُ العنوان: قبل الرفع، وكلُّ سببٍ برسالته ──
    for env, ok_, why, label in (
            (dict(M_CODE="200", M_BODY='{"success":true,"result":{"subdomain":"acct"}}'), True, "SUB=acct",
             "عنوانٌ مفعَّل ⇒ يُصدَّر لخطوة التحقّق"),
            (dict(M_CODE="200", M_BODY='{"success":true,"result":null}'), False, "فعِّله من اللوحة",
             "لا عنوانَ workers.dev للحساب"),
            (dict(M_CODE="403", M_BODY='{"success":false,"result":null}'), False, "Workers Scripts: Edit",
             "مفتاحٌ بلا صلاحيّة Workers (403)"),
            (dict(M_CODE="000", M_BODY=""), False, "لا يُتَّصل بها", "شبكةٌ منقطعة")):
        rc, out, genv = subdomain(**env)
        report((rc == 0 and why in genv) if ok_ else (rc == 1 and "::error::" in out and why in out and "SUB=" not in genv),
               label + " ⇒ " + ("أخضر" if ok_ else "يسقط قبل الرفع برسالته"), repr((rc, out[-200:], genv)))

report(ran + 1 == TOTAL, "عددُ الفحوص ثابت (%d)" % TOTAL, "جرى %d" % (ran + 1))
print("─── %d/%d ───" % (ran - bad, ran))
sys.exit(1 if bad else 0)
