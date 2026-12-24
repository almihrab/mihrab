# -*- coding: utf-8 -*-
"""[LIVE-01] مجسُّ الحيّ (‏`tests/live/probe_live.py`) على مضيفٍ مزيَّف، بلا شبكة.

المجسُّ يسأل الخادمَ لا الشجرة، فلا يجري إلّا مجدوَلًا. وما يُقاس هنا قرارُه لا الخادم.
والمضيفُ المزيَّف يرسل ترويساتِه ويحوّل كما يقرأ Cloudflare ‏`_headers` و`_redirects` المولَّدَين
(‏`site/sitegen/host.py` و`build/lib/app_host.py`)، بمطابقةٍ مكتوبةٍ هنا لا مستعارةٍ من المجسّ:
  • عالَمٌ سليمٌ مبنيٌّ من الشجرة ⇒ أخضر.
  • كلُّ عطبٍ يسأل عنه سؤالٌ ⇒ أحمرُ برسالة سؤاله.
  • أصلٌ لا يُتَّصل به ⇒ أحمرُ مذكورٌ باسم مضيفه، والأسئلةُ الباقيةُ تجري (كان يسقط بـURLError).
  • التحويلُ يُسأل بلا تتبّع: مضيفٌ مزيَّفٌ يتبعه لمن طلب التتبّع فيرى ‎200‎ الوجهة.

    python tests/static/test_probe_live.py
"""
import contextlib
import copy
import datetime as _dt
import importlib.util
import io
import json
import os
import pathlib
import shutil
import sys
import tempfile
import http.client
import urllib.error
import urllib.request
from urllib.parse import urlsplit

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")
sys.dont_write_bytecode = True

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
spec = importlib.util.spec_from_file_location("_probe_live", os.path.join(ROOT, "tests", "live", "probe_live.py"))
pl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pl)   # بلا `__main__`: لا يسأل شيئًا حتّى يُستدعى `main`
REAL_TRANSPORT = pl._transport   # يُستبدل في `run`، ويُسأل وحده بلا شبكة في آخر الاختبار

bad = ran = 0
# العددُ ثابت: حالةٌ تسقط من الجدول، أو فرعٌ لا يُبلَغ، يُنقص `ran` والاختبارُ أخضر.
TOTAL = 72


def report(ok, label, detail=""):
    global bad, ran
    ran += 1
    print(("  ✅ " if ok else "  ❌ ") + label + ("" if ok else " — " + detail))
    bad += not ok


# ── العالَمُ السليم: من الشجرة لا من المجسّ ──
NOW = _dt.datetime(2026, 12, 6, 12, 0, tzinfo=_dt.timezone.utc)
URLS = pl.urls.load()
SITE = URLS["site"].rstrip("/")
APP = URLS["app"].rstrip("/")
HOST = urlsplit(SITE).hostname
ORG, NAME = URLS["repo"].rstrip("/").rsplit("/", 2)[-2:]
OURS_404 = "<html><title>محراب — الصفحة غير موجودة</title></html>".encode("utf-8")
NGINX_404 = b"<html><center>nginx</center></html>"

# ‏`fonts.css` من مولِّد الموقع نفسِه لا من قالبٍ يحاكي تعبيرَ المجسّ: لو غيّر المولِّدُ صياغتَه
# لحمرّ المجسُّ الحيّ، فيحمرّ هنا قبله.
sys.path.insert(0, os.path.join(ROOT, "site"))
from sitegen.fonts import FONT_FACES, write_fonts_css  # noqa: E402
_fd = tempfile.mkdtemp(prefix="probe-fonts-")
try:
    with contextlib.redirect_stdout(io.StringIO()):
        write_fonts_css(_fd)
    with open(os.path.join(_fd, "fonts.css"), "rb") as f:
        FONTS_CSS = f.read()
finally:
    shutil.rmtree(_fd, ignore_errors=True)
FACES = sorted({fn for fn, *_ in FONT_FACES})
# العالَمُ السليمُ بلا `web` (المحرِّرُ لا يُسأل)، و`with_web` يضيفه مزيَّفًا: مانيفستُ الشجرة حين يحمل
# `web` حقيقيًّا لا تقابله بصمةُ الشاهد المزيَّفة، فتحمرّ عوالمُ «بلا web» كلُّها.
with open(os.path.join(ROOT, "site", "data", "releases.json"), "rb") as f:
    _m = json.loads(f.read())
_m.pop("web", None)
MANIFEST = json.dumps(_m, ensure_ascii=False, indent=2).encode("utf-8")
NOTES = {}
for _n in sorted(os.listdir(os.path.join(ROOT, "release-notes"))):
    if _n.startswith("v") and _n.endswith(".md"):
        with open(os.path.join(ROOT, "release-notes", _n), encoding="utf-8", newline="") as f:
            NOTES[_n] = pl.urls.render(f.read()).encode("utf-8")


def parse_headers(text):
    """‏`_headers` كما يقرؤه المضيف: سطرُ مسارٍ ثمّ ‹اسم: قيمة› مُزاحةً تحته."""
    rules, cur = [], None
    for line in text.splitlines():
        if line and not line[0].isspace():
            cur = (line.strip(), {})
            rules.append(cur)
        elif line.strip():
            k, _, v = line.strip().partition(":")
            cur[1][k.strip()] = v.strip()
    return rules


def host_headers(rules, path):
    out = {}
    for pat, hd in rules:
        if pat == path or (pat.endswith("*") and path.startswith(pat[:-1])):
            out.update(hd)
    return out


SITE_RULES = parse_headers(pl.site_host.build_headers())
APP_RULES = parse_headers(pl.app_host.build_headers())
SITE_REDIRECTS = [l.split() for l in pl.site_host.build_redirects().splitlines() if l.strip()]
TREE = {k: v for k, v in json.loads(MANIFEST).items() if k != "_comment"}
WEB = {"file": "Mihrab-%s-web.tar.gz" % TREE["version"], "size": 10, "sha256": "ab" * 32}
APP_PAGE = b"<html><title>editor</title></html>"
NM_AT = "/" + pl.APP_NM.replace("@", "%40")
PACK = "/extensions/language-pack-ar/package.json"   # [WEB-30]


def healthy():
    """⇒ {الرابط: (الرمز، الترويسات، الجسم)}، والمضيفُ المجهولُ لا يُتَّصل به."""
    r = {SITE + "/assets/fonts.css": (200, {}, FONTS_CSS)}
    for x in FACES:
        r[SITE + "/assets/fonts/" + x] = (200, {"Access-Control-Allow-Origin": "*"}, b"")
    r[SITE + "/dl/releases.json"] = (200, {"Access-Control-Allow-Origin": "*"}, MANIFEST)
    m = json.loads(MANIFEST)
    for a in m["assets"]:
        r["%s/%s/%s" % (m["origin"].rstrip("/"), m["base"].strip("/"), a["file"])] = (200, {}, b"")
    link = ('<a href="https://github.com/%s/%s">' % (ORG, NAME)).encode()
    for page in ("", "download/", "docs/"):
        r[SITE + "/" + page] = (200, {}, link)
    for n, body in NOTES.items():
        r[URLS["release_notes"] + "/" + n] = (200, {"Access-Control-Allow-Origin": "*"}, body)
    r["https://%s.github.io/%s/" % (ORG.lower(), NAME)] = (404, {}, b"")
    r["http://%s/mihrab-live-probe/?q=1" % HOST] = (301, {"Location": SITE + "/mihrab-live-probe/?q=1"}, b"")
    r["https://www.%s/mihrab-live-probe/?q=1" % HOST] = (301, {"Location": SITE + "/mihrab-live-probe/?q=1"}, b"")
    for src, dst, code in SITE_REDIRECTS:
        r[SITE + src] = (int(code), {"Location": dst}, b"")
    # المحرِّر: لا يُسأل إلّا حين يحمل مانيفستُ الشجرة `web` (‏`with_web`).
    for path in ("/", "/index.html"):
        r[APP + path] = (200, {}, APP_PAGE)
    for f in pl.app_host.FRAMES:
        r[APP + "/" + f] = (200, {}, b"<html>frame</html>")
    # ‏[WEB-13] صفحةُ الـwebview على نطاقها هي نفسُها التي على `app`، وما خارج `pre/` لا يُخدَم (لا مسار ⇒ 404).
    r[pl.WEBVIEW + "/" + pl.app_host.FRAMES[1]] = (200, {}, b"<html>frame</html>")
    r[APP + "/" + pl.APP_NM] = (307, {"Location": NM_AT}, b"")   # كما قِيس في wrangler dev
    r[APP + NM_AT] = (200, {}, b"xterm")
    r[APP + "/" + pl.app_host.WITNESS] = (200, {}, json.dumps(WEB).encode())
    r[APP + PACK] = (200, {}, json.dumps({"contributes": {"localizations": [{"languageId": "ar", "translations": []}]}}).encode())
    return {"routes": r, "hosts": {HOST, urlsplit(APP).hostname, pl.WEBVIEW_HOST, "github.com", "%s.github.io" % ORG.lower(), "www." + HOST},
            "missing": (404, {}, OURS_404), "cert_days": 60, "cert_error": None, "cert_days_by_host": {},
            "tree": dict(TREE), "strip": {},
            "ci": [{"status": "completed", "conclusion": "success", "headSha": "a" * 40,
                    "createdAt": "2026-12-06T00:00:00Z"}]}


def with_web(w):
    """مانيفستٌ يحمل `web` في الشجرة وحيًّا: المحرِّرُ نُشر فيُسأل."""
    w["tree"]["web"] = dict(WEB)
    live = json.loads(MANIFEST)
    live["web"] = dict(WEB)
    w["routes"][SITE + "/dl/releases.json"] = (200, {"Access-Control-Allow-Origin": "*"}, json.dumps(live).encode())


def run(world):
    seen = []

    def transport(url, method, follow):
        seen.append((url, method, follow))
        host = urlsplit(url).hostname
        if host not in world["hosts"]:
            raise urllib.error.URLError(OSError(11001, "getaddrinfo failed"))
        if url in world.get("raise", {}):
            hop = world.get("hop", {}).get(url)
            if hop and follow:   # كما يفعل `_Follow`: يحفظ الوجهةَ ثمّ يفشل عندها
                pl._hop["url"] = hop
            raise world["raise"][url]
        st, hd, body = world["routes"].get(url, world["missing"])
        path = urlsplit(url).path or "/"
        rules = SITE_RULES if host == HOST else APP_RULES if host == urlsplit(APP).hostname else []
        hd = dict(host_headers(rules, path), **hd)   # ترويسةُ الطريق تغلب (‏None ⇒ تُحذف)
        for k in world["strip"].get(url, ()) + world["strip"].get(path, ()):
            hd.pop(k, None)
        hd = {k: v for k, v in hd.items() if v is not None}
        if st in (301, 302, 307, 308) and follow:   # كما يفعل urlopen: يرى الوجهةَ لا التحويل
            loc = hd.get("Location", "")
            st, hd, body = world["routes"].get(loc if "//" in loc else "https://%s%s" % (host, loc),
                                               (200, {}, b"<html>target</html>"))
        return st, dict(hd), (body if method == "GET" else b"")

    def peercert(host):
        if world["cert_error"]:
            raise world["cert_error"]
        days = world["cert_days_by_host"].get(host, world["cert_days"])
        return {"notAfter": (NOW + _dt.timedelta(days=days)).strftime("%b %d %H:%M:%S %Y GMT")}

    pl._transport, pl.peercert, pl.now = transport, peercert, (lambda: NOW)
    pl.gh_runs = lambda: copy.deepcopy(world["ci"])
    pl.tree_manifest = world.get("tree_fn") or (lambda: copy.deepcopy(world["tree"]))
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            rc = pl.main()
        except Exception as e:   # سقوطُ المجسّ يُرى فحصًا أحمرَ باسمه لا سقوطًا للاختبار
            rc = "سقط: %s: %s" % (type(e).__name__, e)
    return rc, out.getvalue() + ("" if isinstance(rc, int) else "\n" + rc), seen


def broken(change):
    w = healthy()
    change(w)
    return w


rc, out, seen = run(healthy())
report(rc == 0 and "  ❌ " not in out, "عالَمٌ سليمٌ مبنيٌّ من الشجرة ⇒ أخضر", out[-600:])
report(any(u == SITE + "/download/" for u, _m, _f in seen) and any(u.endswith(".md") for u, _m, _f in seen)
       and any(u.startswith("https://www.") for u, _m, _f in seen) and any(u == SITE + "/dl" for u, _m, _f in seen),
       "أسئلةُ الموقع التسعةُ كلُّها سُئلت", repr(seen[-5:]))
report(not any(urlsplit(u).hostname == urlsplit(APP).hostname for u, _m, _f in seen)
       and "مانيفستُ الشجرة بلا `web`" in out,
       "مانيفستٌ بلا `web` ⇒ المحرِّرُ لا يُسأل، وتخطّيه مُعلَن", out[-400:])

w = healthy()
w["hosts"].discard(urlsplit(APP).hostname)
rc, out, _ = run(w)
report(rc == 0, "بلا `web` أصلُ المحرِّر لا يُحلّ ولا يهمّ (لم يُنشر بعد) ⇒ أخضر", out[-400:])

rc, out, seen = run(broken(with_web))
_app = [u for u, _m, _f in seen if urlsplit(u).hostname == urlsplit(APP).hostname]
report(rc == 0 and "  ❌ " not in out and APP + "/index.html" in _app and _app.count(APP + "/" + pl.APP_NM) == 2
       and any("/mihrab-live-probe-no-such-page-" in u for u in _app),
       "مانيفستٌ يحمل `web` ومحرِّرٌ سليم ⇒ أخضر، وأصلُه مسؤول (الصفحة، و404، وملفٌّ تحت node_modules/@)", out[-600:])
report("‏`@` في المسار يحوّله المضيفُ إلى `%40` (‏307)" in out, "تحويلُ `@` إلى `%40` يُعلَن ولا يُحمِّر", out[-400:])


def nm_direct(w):
    with_web(w)
    w["routes"][APP + "/" + pl.APP_NM] = (200, {}, b"xterm")


rc, out, _ = run(broken(nm_direct))
report(rc == 0 and "%40" not in out, "ملفُّ `@` يُخدَم بلا تحويل ⇒ أخضرُ بلا إعلان", out[-400:])


def app_down(w):
    with_web(w)
    w["hosts"].discard(urlsplit(APP).hostname)


rc, out, seen = run(broken(app_down))
report(rc == 1 and "‏%s لا يُتَّصل به: URLError: " % urlsplit(APP).hostname in out
       and "getaddrinfo" in out and "وجهةُ تحويل" not in out,
       "أصلُ المحرِّر لا يُحلّ ⇒ أحمرُ باسم مضيفه وسببه، لا سقوط", out[-600:])
report(rc == 1 and any(u.startswith("https://www.") for u, _m, _f in seen) and "✅ ‏/dl/releases.json حيًّا" in out,
       "والأسئلةُ بعده تجري (المانيفست، والعنوانُ الواحد)", out[-600:])
report(out.count("لا يُتَّصل به") == 1, "سببُ المضيف يُذكر مرّةً واحدة لا لكلّ طلب", out[-600:])

rc, out, _ = run(healthy())
report(rc == 0 and "لا يُتَّصل به" not in out, "تشغيلٌ ثانٍ لا يرث مضيفًا معطوبًا من الأوّل", out[-400:])


def upper_headers(w):
    for k, (st, hd, body) in list(w["routes"].items()):
        w["routes"][k] = (st, {h.upper(): v for h, v in hd.items()}, body)


rc, out, _ = run(broken(upper_headers))
report(rc == 0, "أسماءُ الترويسات بأيّ حالة (‏ACCESS-CONTROL-ALLOW-ORIGIN، LOCATION) ⇒ أخضر", out[-600:])


def font_acao_gone(w):
    for x in FACES:
        w["strip"][SITE + "/assets/fonts/" + x] = ("Access-Control-Allow-Origin",)


def dl_asset_gone(w):
    m = json.loads(MANIFEST)
    del w["routes"]["%s/%s/%s" % (m["origin"].rstrip("/"), m["base"].strip("/"), m["assets"][0]["file"])]


def manifest_other(w):
    m = json.loads(MANIFEST)
    m["version"] = "0.0.1"
    w["routes"][SITE + "/dl/releases.json"] = (200, {}, json.dumps(m).encode())


def note_other(w):
    n = sorted(NOTES)[-1]
    w["routes"][URLS["release_notes"] + "/" + n] = (200, {"Access-Control-Allow-Origin": "*"}, b"# other")


def note_no_acao(w):
    w["strip"][URLS["release_notes"] + "/" + sorted(NOTES)[-1]] = ("Access-Control-Allow-Origin",)


def www_no_query(w):
    w["routes"]["https://www.%s/mihrab-live-probe/?q=1" % HOST] = (301, {"Location": SITE + "/mihrab-live-probe/"}, b"")


def cert_unreadable(w):
    w["cert_error"] = OSError("connection reset")


def ci_running_after_red(w):
    w["ci"] = [{"status": "in_progress", "conclusion": "", "headSha": "b" * 40, "createdAt": "2026-12-06T01:00:00Z"},
               {"status": "completed", "conclusion": "failure", "headSha": "a" * 40, "createdAt": "2026-12-06T00:00:00Z"}]


MISS = "/mihrab-live-probe-headers-%d/" % int(NOW.timestamp())   # مسارُ صفحة 404 في السؤال التاسع


def notes_type_appended(w):
    n = sorted(NOTES)[-1]
    w["routes"][URLS["release_notes"] + "/" + n] = (
        200, {"Access-Control-Allow-Origin": "*", "Content-Type": "text/markdown; charset=utf-8, text/plain"}, NOTES[n])


def web_and(change):
    def both(w):
        with_web(w)
        change(w)
    return both


# رابطٌ على منظّمةٍ أخرى يُركَّب ولا يُكتب: [ORG-01] يرفض المرجعَ المكتوبَ إلى غير منظّمتنا.
STALE = "/".join(("github.com", "old" + "-org", NAME))

CASES = (
    (lambda w: w.update(cert_days=10), "شهادةُ %s تنتهي بعد 10 يومًا" % HOST, "شهادةٌ تنتهي بعد عشرة أيّام"),
    (cert_unreadable, "تعذّر قراءةُ شهادة %s" % HOST, "شهادةٌ لا تُقرأ"),
    (lambda w: w["routes"].update({SITE + "/assets/fonts.css": (200, {}, b"")}), "ينقص: " + FACES[0],
     "‏fonts.css الحيّ بلا الأوجه"),
    (font_acao_gone, "ترويسةُ CORS على الخطوط حيًّا = None", "خطوطٌ بلا CORS"),
    (lambda w: w["routes"].pop(SITE + "/assets/fonts/" + FACES[-1]), "‏%s حيًّا ⇒ 404" % FACES[-1],
     "خطٌّ تعلنه الورقةُ ولا يُخدَم"),
    (lambda w: w.update(missing=(404, {}, NGINX_404)), "‏%s: صفحةُ 404 صفحتُنا" % SITE, "صفحةُ 404 من المضيف"),
    (lambda w: w.update(missing=(200, {}, OURS_404)), "‏%s: مسارٌ مفقودٌ يردّ 200" % SITE, "مسارٌ مفقودٌ يردّ 200"),
    (dl_asset_gone, json.loads(MANIFEST)["assets"][0]["file"] + " ⇒ 404", "ملفٌّ في المانيفست لا يُخدَم"),
    (lambda w: w["routes"].update({SITE + "/dl/releases.json": (200, {}, b"<html>")}), "المانيفستُ الحيّ ليس JSON",
     "مانيفستٌ حيٌّ ليس JSON"),
    (manifest_other, "(0.0.1 حيًّا", "مانيفستٌ حيٌّ متأخّرٌ عن الشجرة"),
    (lambda w: w["routes"].update({SITE + "/download/": (200, {}, ('<a href="https://%s">' % STALE).encode())}),
     "غيرُها: " + STALE, "صفحةُ التنزيل على منظّمةٍ قديمة"),
    (lambda w: w["routes"].update({SITE + "/download/": (404, {}, b"")}), "‏%s/download/ ⇒ 404" % SITE,
     "صفحةُ التنزيل ساقطة"),
    (note_other, "يخالف الشجرة", "ملاحظاتُ إصدارٍ تخالف الشجرة"),
    (note_no_acao, "ACAO=None", "ملاحظاتُ إصدارٍ بلا CORS"),
    (lambda w: w["routes"].update({"https://%s.github.io/%s/" % (ORG.lower(), NAME): (200, {}, b"")}),
     "أُطفئ GitHub Pages؟", "موقعُ Pages القديم حيّ"),
    (www_no_query, "إلى %s/mihrab-live-probe/ " % SITE, "‏www يحوّل بلا الاستعلام"),
    (lambda w: w["routes"].update({"http://%s/mihrab-live-probe/?q=1" % HOST: (200, {}, b"<html>")}),
     "‏http://%s/mihrab-live-probe/?q=1 ⇒ 200 إلى None: «Always Use HTTPS»" % HOST, "‏http يُخدَم بلا تحويلٍ إلى https"),
    (lambda w: w["ci"][0].update(conclusion="failure"), "آخرُ مصفوفةِ بناءٍ على main: failure", "مصفوفةُ البناء حمراء"),
    (ci_running_after_red, "آخرُ مصفوفةِ بناءٍ على main: failure", "تشغيلٌ جارٍ بعد أحمرَ منتهٍ"),
    # ── ٩) المضيفُ يرسل ما كتبه إعدادُ الموقع ──
    (lambda w: w["routes"].update({SITE + "/": (200, {"Content-Security-Policy": "default-src *"}, b"")}),
     "‏%s/: ‏content-security-policy كما كُتب — حيًّا: 'default-src *'" % SITE, "سياسةٌ على الصفحة الأولى غيرُ المكتوبة"),
    (lambda w: w["strip"].update({MISS: ("Content-Security-Policy",)}),
     "‏%s%s: ‏content-security-policy كما كُتب — حيًّا: None" % (SITE, MISS), "صفحةُ 404 بلا سياسة"),
    (lambda w: w["strip"].update({"/": ("X-Content-Type-Options",)}),
     "‏%s/: ‏x-content-type-options كما كُتب" % SITE, "الصفحةُ الأولى بلا nosniff"),
    (lambda w: w["strip"].update({"/": ("Strict-Transport-Security",)}),
     "‏%s/: ‏strict-transport-security كما كُتب — حيًّا: None" % SITE, "الصفحةُ الأولى بلا HSTS (نشرٌ لم يصل)"),
    (notes_type_appended, "‏content-type كما كُتب — حيًّا: 'text/markdown; charset=utf-8, text/plain'",
     "نوعُ ملاحظات الإصدار مضافٌ إليه لا مستبدَل"),
    (lambda w: w["routes"].update({SITE + "/dl": (200, {}, b"")}), "‏%s/dl ⇒ 200 إلى None" % SITE,
     "‏/dl ملفٌّ لا تحويل"),
    (lambda w: w["routes"].update({SITE + "/dl/": (302, {"Location": "/elsewhere/"}, b"")}),
     "‏%s/dl/ ⇒ 302 إلى /elsewhere/" % SITE, "‏/dl/ يحوّل إلى غير صفحة التنزيل"),
    # ── ١٠) المحرِّرُ على أصله، حين يحمل المانيفستُ `web` ──
    (web_and(lambda w: w["routes"].update({APP + "/": (200, {"Content-Security-Policy": "default-src *"}, APP_PAGE)})),
     "‏%s/: ‏content-security-policy كما كُتب — حيًّا: 'default-src *'" % APP, "سياسةُ المحرِّر غيرُ المكتوبة"),
    (web_and(lambda w: w["strip"].update({APP + "/index.html": ("Content-Security-Policy",)})),
     "‏%s/index.html: ‏content-security-policy كما كُتب — حيًّا: None" % APP, "‏/index.html بلا سياسة"),
    (web_and(lambda w: w["routes"].update({APP + "/" + pl.app_host.FRAMES[0]: (200, {"Content-Security-Policy": "x"}, b"")})),
     "%s ⇒ 200، بسياسة" % pl.app_host.FRAMES[0].rsplit("/", 1)[-1], "مستندُ إطارٍ بسياسة الصفحة"),
    (web_and(lambda w: w["routes"].update({APP + "/" + pl.app_host.FRAMES[1]: (307, {"Location": "/x"}, b"")})),
     "%s ⇒ 307" % pl.app_host.FRAMES[1].rsplit("/", 1)[-1], "مستندُ إطارٍ يُحوَّل (‏html_handling الافتراضيّ)"),
    (web_and(lambda w: w["routes"].pop(pl.WEBVIEW + "/" + pl.app_host.FRAMES[1])),
     "‏%s/index.html ⇒ 404" % pl.WEBVIEW, "صفحةُ الـwebview غائبةٌ عن نطاقها (قاعدةُ العامل ناقصة) [WEB-13]"),
    (web_and(lambda w: w["routes"].update({pl.WEBVIEW + "/" + pl.app_host.FRAMES[1]: (200, {}, b"<html>old</html>")})),
     "بمحتوًى غيرِ محتوى `app`", "صفحةُ الـwebview على نطاقها من إصدارٍ آخر [WEB-13]"),
    (web_and(lambda w: w["routes"].update({pl.WEBVIEW + "/" + pl.app_host.FRAMES[1]: (200, {"Content-Security-Policy": "x"}, b"<html>frame</html>")})),
     "‏%s/index.html ⇒ 200، بسياسة" % pl.WEBVIEW, "صفحةُ الـwebview على نطاقها بسياسة الصفحة [WEB-13]"),
    (web_and(lambda w: w["routes"].update({pl.WEBVIEW + "/" + pl.app_host.FRAMES[1]: (307, {"Location": "/x"}, b"")})),
     "‏%s/index.html ⇒ 307" % pl.WEBVIEW, "صفحةُ الـwebview على نطاقها تُحوَّل [WEB-13]"),
    (web_and(lambda w: w["cert_days_by_host"].update({pl.WEBVIEW_HOST: 5})),
     "شهادةُ %s تنتهي بعد 5 يومًا" % pl.WEBVIEW_HOST, "شهادةُ نطاق الإطارات تقترب من نهايتها [WEB-13]"),
    (web_and(lambda w: w["routes"].update({pl.WEBVIEW + "/": (200, {}, APP_PAGE)})),
     "‏%s/ ⇒ 200 — المحرِّرُ كاملًا" % pl.WEBVIEW, "المحرِّرُ كاملًا على نطاق الإطارات (القاعدةُ أوسعُ من `pre/`) [WEB-13]"),
    (web_and(lambda w: w["routes"].update({pl.WEBVIEW + "/" + pl.app_host.FRAMES[0]: (200, {}, b"<html>host</html>")})),
     "شيفرةُ الورشة تُخدَم على نطاق الإطارات خارج `pre/`", "قاعدةٌ على `/out/*`: الجذرُ لا، وشيفرةُ الورشة نعم [WEB-13]"),
    (web_and(lambda w: w["routes"].update({APP + NM_AT: (404, {}, b"")})), "%s ⇒ 404" % pl.APP_NM,
     "ملفٌّ تحت node_modules/@ لا يُخدَم"),
    (web_and(lambda w: w["routes"].update({APP + "/": (200, {}, b"<p>parked</p>")})), "‏%s/ ⇒ 200" % APP,
     "أصلُ المحرِّر يخدم غيرَ صفحة HTML"),
    (web_and(lambda w: w["routes"].update({APP + "/" + pl.app_host.WITNESS: (200, {}, json.dumps(
        dict(WEB, file="Mihrab-0.0.1-web.tar.gz")).encode())})),
     "حيًّا: Mihrab-0.0.1-web.tar.gz", "المحرِّرُ يخدم إصدارًا سابقًا (نشرٌ سقط بعد مانيفستٍ جديد)"),
    (web_and(lambda w: w["routes"].pop(APP + "/" + pl.app_host.WITNESS)), "حيًّا: 404", "لا شاهدَ إصدارٍ على المحرِّر"),
    (web_and(lambda w: w["routes"].pop(APP + PACK)), "language-pack-ar/package.json ⇒ 404",
     "حزمةُ اللغة لا تُخدَم على المحرِّر [WEB-30]"),
    (web_and(lambda w: w["routes"].update({APP + PACK: (200, {}, b'{"contributes": {"localizations": [{"languageId": "fr"}]}}')})),
     "بلا localizations للعربيّة", "حزمةُ اللغة بلا العربيّة [WEB-30]"),
    (lambda w: w["routes"].update({SITE + "/": (200, {"Content-Security-Policy": pl.site_host.CSP + ", default-src *"},
                                                 w["routes"][SITE + "/"][2])}),
     "‏%s/: ‏content-security-policy كما كُتب — حيًّا" % SITE, "سطرُ سياسةٍ ثانٍ على الصفحة الأولى (مجموعًا)"),
    (web_and(lambda w: w["cert_days_by_host"].update({urlsplit(APP).hostname: 5})),
     "شهادةُ %s تنتهي بعد 5 يومًا" % urlsplit(APP).hostname, "شهادةُ المحرِّر تقترب من نهايتها"),
    (web_and(lambda w: w.update(missing=(404, {}, NGINX_404)) or w["routes"].update(
        {SITE + MISS: (404, {}, OURS_404)})), "‏%s: صفحةُ 404 صفحتُنا" % APP, "صفحةُ 404 على المحرِّر من المضيف"),
)
for change, why, label in CASES:
    rc, out, _ = run(broken(change))
    report(rc == 1 and any(why in l for l in out.splitlines() if "❌" in l), label + " ⇒ أحمرُ برسالته", out[-700:])


def cut_mid_reply(w):
    w["raise"] = {SITE + "/assets/fonts.css": http.client.IncompleteRead(b"")}


rc, out, seen = run(broken(cut_mid_reply))
report(rc == 1 and "سقط" not in out and "‏%s لا يُتَّصل به: IncompleteRead" % HOST in out
       and any(u.startswith("https://www.") for u, _m, _f in seen),
       "ردٌّ ينقطع في منتصفه (‏IncompleteRead) ⇒ أحمرُ باسم مضيفه، والأسئلةُ بعده تجري", out[-600:])


STORE = "objects.example"   # مخزنُ الأصول الذي تحوّل إليه إصداراتُ GitHub


def redirect_target_down(w):
    m = json.loads(MANIFEST)
    u = "%s/%s/%s" % (m["origin"].rstrip("/"), m["base"].strip("/"), m["assets"][0]["file"])
    w["raise"] = {u: urllib.error.URLError(OSError(11001, "getaddrinfo failed"))}
    w["hop"] = {u: "https://%s/asset?sig=1" % STORE}


rc, out, _ = run(broken(redirect_target_down))
report(rc == 1 and "‏%s (وجهةُ تحويلٍ من github.com) لا يُتَّصل به" % STORE in out
       and "‏github.com لا يُتَّصل به" not in out,
       "فشلٌ عند وجهة تحويلٍ يُنسب إليها، ومعه مضيفُ الطلب", out[-600:])

# والمعالجُ الحقيقيّ يحفظ الوجهة: يُستدعى بلا شبكة (يبني الطلبَ التالي ولا يرسله).
pl._hop["url"] = None
_req = urllib.request.Request("https://github.com/x", method="HEAD")
_nxt = pl._Follow().redirect_request(_req, None, 302, "Found", {}, "https://%s/y" % STORE)
report(pl._hop["url"] == "https://%s/y" % STORE and _nxt is not None and _nxt.full_url == pl._hop["url"],
       "‏`_Follow` يتبع التحويلَ ويحفظ وجهتَه", repr((pl._hop, _nxt)))

for body, kind in ((b"[]", "list"), (b"null", "NoneType")):
    w = healthy()
    w["routes"][SITE + "/dl/releases.json"] = (200, {}, body)
    rc, out, _ = run(w)
    report(rc == 1 and "سقط" not in out and "المانيفستُ الحيّ ليس كائنًا JSON بل " + kind in out
           and "المانيفستُ الحيّ = " not in out,
           "مانيفستٌ حيٌّ %s ⇒ أحمرُ برسالته لا سقوط، ولا مقارنةَ بالشجرة" % body.decode(), out[-600:])

# والمضيفُ المزيَّف يتبع التحويلَ لمن طلبه فيرى ‎200‎ الوجهة: سؤالٌ يتبعه يحمرّ والتحويلُ سليم.
rc, out, seen = run(healthy())
report(all(not f for u, _m, f in seen if u.startswith(("https://www.", "http://")) or ".github.io/" in u)
       and any(u.startswith("http://") for u, _m, _f in seen),
       "‏www وhttp وموقعُ Pages القديم يُسألان بلا تتبّع التحويل", repr([x for x in seen if "www." in x[0]]))

w = healthy()
w["ci"] = None
rc, out, _ = run(w)
report(rc == 0 and "سؤالُ CI متخطًّى مُعلَنًا" in out, "‏gh غيرُ متاح ⇒ تخطٍّ مُعلَنٌ لا أحمر", out[-400:])

w = healthy()
w["ci"].insert(0, {"status": "in_progress", "conclusion": "", "headSha": "b" * 40, "createdAt": "2026-12-06T01:00:00Z"})
rc, out, _ = run(w)
report(rc == 0 and "مصفوفةُ بناءٍ جاريةٌ على main ‏(bbbbbbb" in out and "آخرُ مصفوفةِ بناءٍ على main: success" in out,
       "تشغيلٌ جارٍ بعد أخضرَ منتهٍ ⇒ يُعلَن، والحكمُ للمنتهي", out[-400:])

w = healthy()
w["ci"] = [{"status": "completed", "conclusion": "cancelled", "headSha": "c" * 40, "createdAt": "2026-12-06T02:00:00Z"},
           {"status": "completed", "conclusion": "skipped", "headSha": "d" * 40, "createdAt": "2026-12-06T01:30:00Z"}] + w["ci"]
rc, out, _ = run(w)
report(rc == 0 and "مصفوفةُ بناءٍ cancelled على main ‏(ccccccc" in out and "مصفوفةُ بناءٍ skipped" in out
       and "آخرُ مصفوفةِ بناءٍ على main: success" in out,
       "تشغيلٌ ألغاه الطابورُ أو تُخطّي ⇒ يُعلَن، والحكمُ لما قبله", out[-400:])


def tree_broken(w):
    def bad():
        raise ValueError("Expecting value: line 1 column 1")
    w["tree_fn"] = bad


rc, out, seen = run(broken(tree_broken))
report(rc == 1 and "سقط" not in out and "مانيفستُ الشجرة (site/data/releases.json) لا يُقرأ" in out
       and any(u.startswith("https://www.") for u, _m, _f in seen),
       "مانيفستُ شجرةٍ معطوب ⇒ أحمرُ برسالته لا سقوط، والأسئلةُ تمضي", out[-500:])

w = healthy()
w["tree"]["web"] = "Mihrab-0.0.2-web.tar.gz"
rc, out, seen = run(w)
report(rc == 1 and "سقط" not in out and "`web` ليس كائنًا" in out and not any(u.startswith(APP) for u, _m, _f in seen),
       "‏`web` نصٌّ لا كائن في مانيفست الشجرة ⇒ أحمرُ برسالته، والمحرِّرُ لا يُسأل", out[-500:])

w = healthy()
w["ci"] = [{"status": "queued", "conclusion": "", "headSha": "b" * 40, "createdAt": "2026-12-06T01:00:00Z"}]
rc, out, _ = run(w)
report(rc == 0 and "لا تشغيلَ منتهيًا" in out, "لا تشغيلَ منتهيًا ⇒ تخطٍّ مُعلَن", out[-400:])

# ‏`_transport` الحقيقيّ بلا شبكة: سطرا ترويسةٍ بالاسم نفسِه يُجمعان، لا يُختصران إلى أوّلهما.
import email.parser  # noqa: E402


class _Resp:
    def __init__(self, raw):
        self.status, self.headers = 200, email.parser.Parser(_class=http.client.HTTPMessage).parsestr(raw)

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False

    def read(self):
        return b""


class _Opener:
    def open(self, req, timeout=None):
        return _Resp("Content-Security-Policy: a\nX-Content-Type-Options: nosniff\nContent-Security-Policy: b\n\n")


_saved = pl._NOFOLLOW
pl._NOFOLLOW = _Opener()
try:
    _st, _hd, _ = REAL_TRANSPORT("https://example.invalid/", "HEAD", False)
finally:
    pl._NOFOLLOW = _saved
report(_hd.get("Content-Security-Policy") == "a, b" and _hd.get("X-Content-Type-Options") == "nosniff",
       "سطرا سياسةٍ في الردّ يُجمعان (‏a, b) لا يُختصران إلى أوّلهما", repr(_hd))

report(ran + 1 == TOTAL, "عددُ الفحوص ثابت (%d)" % TOTAL, "جرى %d" % (ran + 1))
print("─── %d/%d ───" % (ran - bad, ran))
sys.exit(1 if bad else 0)
