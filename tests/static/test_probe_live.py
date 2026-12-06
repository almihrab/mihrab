# -*- coding: utf-8 -*-
"""[LIVE-01] مجسُّ الحيّ (‏`tests/live/probe_live.py`) على مضيفٍ مزيَّف، بلا شبكة.

المجسُّ يسأل الخادمَ لا الشجرة، فلا يجري إلّا مجدوَلًا. وما يُقاس هنا قرارُه لا الخادم:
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
import re
import sys
import urllib.error
from urllib.parse import urlsplit

for _s in (sys.stdout, sys.stderr):
    _s.reconfigure(encoding="utf-8")
sys.dont_write_bytecode = True

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
spec = importlib.util.spec_from_file_location("_probe_live", os.path.join(ROOT, "tests", "live", "probe_live.py"))
pl = importlib.util.module_from_spec(spec)
spec.loader.exec_module(pl)   # بلا `__main__`: لا يسأل شيئًا حتّى يُستدعى `main`

bad = ran = 0
# العددُ ثابت: حالةٌ تسقط من الجدول، أو فرعٌ لا يُبلَغ، يُنقص `ran` والاختبارُ أخضر.
TOTAL = 25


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

with open(os.path.join(ROOT, "site", "sitegen", "fonts.py"), encoding="utf-8") as f:
    _fp = f.read()
FACES = sorted(set(re.findall(r'"([^"]+\.woff2)"', _fp[_fp.index("FONT_FACES = ["):])))
with open(os.path.join(ROOT, "site", "data", "releases.json"), "rb") as f:
    MANIFEST = f.read()
NOTES = {}
for _n in sorted(os.listdir(os.path.join(ROOT, "release-notes"))):
    if _n.startswith("v") and _n.endswith(".md"):
        with open(os.path.join(ROOT, "release-notes", _n), encoding="utf-8", newline="") as f:
            NOTES[_n] = pl.urls.render(f.read()).encode("utf-8")


def healthy():
    """⇒ {الرابط: (الرمز، الترويسات، الجسم)}، والمضيفُ المجهولُ لا يُتَّصل به."""
    r = {SITE + "/assets/fonts.css": (200, {}, "".join('@font-face{src:url("fonts/%s")}' % x for x in FACES).encode())}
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
    r["https://www.%s/mihrab-live-probe/?q=1" % HOST] = (301, {"Location": SITE + "/mihrab-live-probe/?q=1"}, b"")
    return {"routes": r, "hosts": {HOST, urlsplit(APP).hostname, "github.com", "%s.github.io" % ORG.lower(), "www." + HOST},
            "missing": (404, {}, OURS_404), "cert_days": 60, "cert_error": None,
            "ci": {"conclusion": "success", "headSha": "a" * 40, "createdAt": "2026-12-06T00:00:00Z"}}


def run(world):
    seen = []

    def transport(url, method, follow):
        seen.append((url, method, follow))
        host = urlsplit(url).hostname
        if host not in world["hosts"]:
            raise urllib.error.URLError(OSError(11001, "getaddrinfo failed"))
        st, hd, body = world["routes"].get(url, world["missing"])
        if st in (301, 302) and follow:   # كما يفعل urlopen: يرى الوجهةَ لا التحويل
            st, hd, body = 200, {}, b"<html>target</html>"
        return st, dict(hd), (body if method == "GET" else b"")

    def peercert(host):
        if world["cert_error"]:
            raise world["cert_error"]
        return {"notAfter": (NOW + _dt.timedelta(days=world["cert_days"])).strftime("%b %d %H:%M:%S %Y GMT")}

    pl._transport, pl.peercert, pl.now = transport, peercert, (lambda: NOW)
    pl.gh_last_run = lambda: copy.deepcopy(world["ci"])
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
       and any(u.startswith("https://www.") for u, _m, _f in seen), "الأسئلةُ الثمانيةُ كلُّها سُئلت", repr(seen[-5:]))


def app_down(w):
    w["hosts"].discard(urlsplit(APP).hostname)


rc, out, seen = run(broken(app_down))
report(rc == 1 and "‏%s لا يُتَّصل به: " % urlsplit(APP).hostname in out and "getaddrinfo" in out,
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
        w["routes"][SITE + "/assets/fonts/" + x] = (200, {}, b"")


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
    n = sorted(NOTES)[-1]
    w["routes"][URLS["release_notes"] + "/" + n] = (200, {}, NOTES[n])


def www_no_query(w):
    w["routes"]["https://www.%s/mihrab-live-probe/?q=1" % HOST] = (301, {"Location": SITE + "/mihrab-live-probe/"}, b"")


def cert_unreadable(w):
    w["cert_error"] = OSError("connection reset")


CASES = (
    (lambda w: w.update(cert_days=10), "شهادةُ %s تنتهي بعد 10 يومًا" % HOST, "شهادةٌ تنتهي بعد عشرة أيّام"),
    (cert_unreadable, "تعذّر قراءةُ شهادة %s" % HOST, "شهادةٌ لا تُقرأ"),
    (lambda w: w["routes"].update({SITE + "/assets/fonts.css": (200, {}, b"")}), "ينقص: " + FACES[0],
     "‏fonts.css الحيّ بلا الأوجه"),
    (font_acao_gone, "ترويسةُ CORS على الخطوط حيًّا = None", "خطوطٌ بلا CORS"),
    (lambda w: w.update(missing=(404, {}, NGINX_404)), "‏%s: صفحةُ 404 صفحتُنا" % SITE, "صفحةُ 404 من المضيف"),
    (lambda w: w.update(missing=(200, {}, OURS_404)), "‏%s: مسارٌ مفقودٌ يردّ 200" % SITE, "مسارٌ مفقودٌ يردّ 200"),
    (dl_asset_gone, json.loads(MANIFEST)["assets"][0]["file"] + " ⇒ 404", "ملفٌّ في المانيفست لا يُخدَم"),
    (lambda w: w["routes"].update({SITE + "/dl/releases.json": (200, {}, b"<html>")}), "المانيفستُ الحيّ ليس JSON",
     "مانيفستٌ حيٌّ ليس JSON"),
    (manifest_other, "(0.0.1 حيًّا", "مانيفستٌ حيٌّ متأخّرٌ عن الشجرة"),
    (lambda w: w["routes"].update({SITE + "/download/": (200, {}, b'<a href="https://github.com/old-org/mihrab">')}),
     "غيرُها: github.com/old-org/mihrab", "صفحةُ التنزيل على منظّمةٍ قديمة"),
    (note_other, "يخالف الشجرة", "ملاحظاتُ إصدارٍ تخالف الشجرة"),
    (note_no_acao, "ACAO=None", "ملاحظاتُ إصدارٍ بلا CORS"),
    (lambda w: w["routes"].update({"https://%s.github.io/%s/" % (ORG.lower(), NAME): (200, {}, b"")}),
     "أُطفئ GitHub Pages؟", "موقعُ Pages القديم حيّ"),
    (www_no_query, "إلى %s/mihrab-live-probe/ " % SITE, "‏www يحوّل بلا الاستعلام"),
    (lambda w: w["ci"].update(conclusion="failure"), "آخرُ مصفوفةِ بناءٍ على main: failure", "مصفوفةُ البناء حمراء"),
)
for change, why, label in CASES:
    rc, out, _ = run(broken(change))
    report(rc == 1 and any(why in l for l in out.splitlines() if "❌" in l), label + " ⇒ أحمرُ برسالته", out[-700:])


# والمضيفُ المزيَّف يتبع التحويلَ لمن طلبه فيرى ‎200‎ الوجهة: سؤالٌ يتبعه يحمرّ والتحويلُ سليم.
rc, out, seen = run(healthy())
report(all(not f for u, _m, f in seen if u.startswith("https://www.") or ".github.io/" in u),
       "‏www وموقعُ Pages القديم يُسألان بلا تتبّع التحويل", repr([x for x in seen if "www." in x[0]]))

w = healthy()
w["ci"] = None
rc, out, _ = run(w)
report(rc == 0 and "سؤالُ CI متخطًّى مُعلَنًا" in out, "‏gh غيرُ متاح ⇒ تخطٍّ مُعلَنٌ لا أحمر", out[-400:])

report(ran + 1 == TOTAL, "عددُ الفحوص ثابت (%d)" % TOTAL, "جرى %d" % (ran + 1))
print("─── %d/%d ───" % (ran - bad, ran))
sys.exit(1 if bad else 0)
