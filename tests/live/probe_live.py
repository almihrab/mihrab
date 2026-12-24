#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مجسُّ الحيّ [LIVE-01] — يسأل الخادمَ لا الشجرة.

عشرُ جولاتٍ من الحرّاس قاست الشجرةَ، وأربعةٌ من أعطاب الجولة العاشرة كانت على سطوحٍ
لا يقيسها أيُّ حارس: الخادمُ الحيّ (الخطوطُ ‎404‎، صفحةُ ‎404‎ الافتراضيّة للخادم)، والشهادةُ
(تنتهي ‎2026-12-19‎ ومجسُّ التجديد يسأل عن نطاقٍ آخر)، وCI الحيّ (أحمرُ ثلاثَ عشرةَ
دفعة). قياسُ المحلّل: ‎85%‎ من الوقائع وجدها وكيلٌ يقيس بيده لا حارس. وهذا المجسُّ هو
الصنفُ الوحيد الذي يستحيل فيه التطابقُ الذاتيّ: شاهدُه الشبكةُ لا الشجرة.

يحتاج شبكةً فلا يدخل `quick`؛ موطنُه الوظيفةُ المجدوَلةُ في `docs-pages.yml` وتشغيلٌ
محلّيٌّ صريح. عشرةُ أسئلة:
  ١) الشهادةُ تبقى ≥ ‎14‎ يومًا (‏Cloudflare يجدّدها قبل نهايتها بنحو ثلاثين) — للموقع، وللمحرِّر حين يُنشر.
  ٢) `fonts.css` الحيّ = المبنيّ (أو، بلا مخرَجٍ محلّيّ، يعلن الأوجهَ التي تعد بها الشجرة).
  ٣) مسارٌ لا وجودَ له يردّ ‎404‎ **بصفحتنا** لا بصفحة المضيف الافتراضيّة — على الموقع، وعلى المحرِّر حين يُنشر.
  ٤) كلُّ ملفٍّ في المانيفست الحيّ يُخدَم (‏200/206 على HEAD).
  ٥) آخرُ تشغيلٍ **منتهٍ** لمصفوفة البناء على `main` ناجح، وتشغيلٌ جارٍ بعده يُعلَن (إن وُجد `gh`؛
     وإلّا يُعلَن التخطّي).
  ٦) ما نُشر هو ما في الشجرة: المانيفستُ الحيّ = `site/data/releases.json`، وروابطُ المستودع في
     الصفحة الأولى والتنزيل والتوثيق على منظّمة `repo`.
  ٧) ملاحظاتُ الإصدار تُخدَم حيث يطلبها المحرِّر (‏`release_notes`): كلُّ `release-notes/v*.md` مُصيَّرًا كما
     في الشجرة، وبترويسة CORS — المحرِّرُ يجلب من أصل `vscode-file://vscode-app` [RN-01].
  ٨) للموقع عنوانٌ واحد [ق-15]: ‏`www` يحوّل إلى الجذر بـ‎301‎ بمساره واستعلامه (قاعدةٌ يدويّةٌ في لوحة
     Cloudflare لا يحرسها غيرُ هذا)، وموقعُ Pages القديم على مضيف المنظّمة يعيد ‎404‎ (إطفاؤه يدويٌّ في
     إعدادات المستودع، فلا يبقى حيًّا بصمت).
  ٩) المضيفُ يرسل ما كتبه `site/sitegen/host.py` [HOST-01/02]: السياسةُ وnosniff وReferrer-Policy على الصفحة
     الأولى **وعلى صفحة ‎404‎**، ونوعُ ملاحظات الإصدار كما كُتب لا مضافًا إليه، و`/dl` و`/dl/` تحويلٌ لا ملفّ.
     (قِيس على Cloudflare Pages في ‎2026-12-06‎: كلُّ ذلك كما كُتب.)
  ١٠) المحرِّرُ على أصله كما رفعه `app-deploy.yml` [DEP-03]، **حين يحمل مانيفستُ الشجرة `web`** (وإلّا لم
     يُنشر بعد، فأسئلتُه وأسئلةُ أصله في ١ و٣ متخطّاةٌ مُعلَنة): سياسةُ `app_host.py` حرفيًّا على `/`
     و`/index.html`، ومستندا الإطار ‎200‎ بلا تحويلٍ ولا سياسة، وملفٌّ تحت `node_modules/@…` يُخدَم — والتحويلُ
     إلى `%40` (قِيس في `wrangler dev` وحده) يُعلَن إن وقع. وشاهدُ الإصدار (‏`mihrab-web.json`) هو `web`
     مانيفستِ الشجرة: نشرٌ سقط أو تُخطّي بعد مانيفستٍ جديد يترك إصدارًا سابقًا يجتاز كلَّ ما سواه.

**أصلٌ لا يُتَّصل به سؤالٌ أحمرُ لا سقوط:** كلُّ طلبٍ يمرّ بـ`get`، وفشلُ الاتّصال (اسمٌ لا يُحلّ، مهلة،
اتّصالٌ مرفوض) يعود رمزَ ‎0‎ فتُكمل الأسئلةُ الباقية، ويُذكر سببُه مرّةً لكلّ مضيفٍ في آخر التقرير.
والشبكةُ في ثلاثة منافذَ وحدها (‏`_transport` و`peercert` و`gh_runs`) يستبدلها
`tests/static/test_probe_live.py` بمضيفٍ مزيَّف.
"""
import datetime as _dt
import http.client
import json
import os
import pathlib
import re
import socket
import ssl
import subprocess
import sys
import urllib.error
import urllib.request
from urllib.parse import urlsplit

for _s in (sys.stdout, sys.stderr):
    try:
        _s.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass

ROOT = next((str(p) for p in pathlib.Path(os.path.abspath(__file__)).parents if (p / "upstream.json").is_file()), None) or sys.exit(f"upstream.json غير موجود فوق {__file__}")  # جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
SITE = os.path.join(ROOT, "site")
sys.dont_write_bytecode = True   # لا `__pycache__` في build/lib
sys.path.insert(0, os.path.join(ROOT, "build", "lib"))
import urls  # noqa: E402
import app_host  # noqa: E402
sys.path.insert(0, SITE)
from sitegen import host as site_host  # noqa: E402
URLS = urls.load()
ORIGIN = URLS["site"].rstrip("/")
# المضيفُ وحده للشهادة: ‏`site` قد يحمل مسارًا.
HOST = ORIGIN.split("//", 1)[-1].split("/", 1)[0]
# من urls.json لا مشتقًّا من مضيف الموقع: المحرِّرُ أصلٌ منفصلٌ قد لا يشارك الموقعَ مضيفَه.
APP = URLS["app"].rstrip("/")
APP_HOST = urlsplit(APP).hostname
# ‏[WEB-13] إطاراتُ الـwebview من نطاق `webview`، كلٌّ باسمٍ يبدأ ببصمةٍ لا تُعرَف مسبقًا والقاعدةُ عامّة.
# فيسأل المجسُّ اسمًا ثابتًا تحته: قاعدةٌ ناقصةٌ أو سجلٌّ خاطئٌ أو شهادةٌ لم تصدر تُفرغ كلَّ لوحةٍ والصفحةُ خضراء.
# والاسمُ بشكل البصمة (‏52 حرفًا base32) لا كلمةٌ تُغري بسجلٍّ صريحٍ يُنشأ للتجربة فيخفي غيابَ السجلّ العامّ.
WEBVIEW_HOST = "a" * 52 + "." + urlsplit(URLS["webview"]).hostname
WEBVIEW = "https://" + WEBVIEW_HOST
# ملفٌّ تحت `node_modules/@…` في كلّ نسخة ويب: المضيفُ يحوّل `@` في المسار (قِيس في wrangler dev).
APP_NM = "node_modules/@xterm/xterm/lib/xterm.js"
ORG = URLS["repo"].rstrip("/").rsplit("/", 2)[-2]
UA = "mihrab-live-probe/1 (+" + URLS["repo"] + ")"
TIMEOUT = 20
fails, notes = [], []
unreachable = {}   # مضيفٌ ⇒ سببُ أوّلِ فشلِ اتّصالٍ به


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """لا يتبع التحويل: ‎301/302‎ تُرفَع `HTTPError` برمزها وترويساتها فتُلتقَط في `get`."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_NOFOLLOW = urllib.request.build_opener(_NoRedirect)
_hop = {"url": None}   # آخرُ وجهة تحويلٍ في الطلب الجاري: فشلٌ بعدها يُنسب إليها لا إلى مضيف الطلب


class _Follow(urllib.request.HTTPRedirectHandler):
    """يتبع التحويلَ كالافتراضيّ، ويحفظ وجهتَه."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _hop["url"] = newurl
        return super().redirect_request(req, fp, code, msg, headers, newurl)


_FOLLOW = urllib.request.build_opener(_Follow)


def _headers(msg):
    """سطرا ترويسةٍ بالاسم نفسِه يُجمعان بفاصلةٍ كما يطبّقهما المتصفّح، لا يُختصران إلى أوّلهما كما
    يفعل `dict()` على `HTTPMessage`: سطرُ سياسةٍ ثانٍ (قاعدةُ تحويلٍ في اللوحة) يُرى عدمَ مطابقة."""
    if msg is None:
        return {}
    return {k: ", ".join(msg.get_all(k)) for k in dict.fromkeys(msg.keys())}


def _transport(url, method, follow):
    # ‏`follow=False` لمن يسأل عن التحويل نفسِه: `urlopen` يتبع ‎301‎ افتراضيًّا فيرى ‎200‎
    # الوجهةِ بدل التحويل — قِيس بخادمٍ محلّيٍّ يردّ ‎301‎ — فيعمى عن `Location`.
    req = urllib.request.Request(url, method=method, headers={"User-Agent": UA})
    _open = _FOLLOW.open if follow else _NOFOLLOW.open
    try:
        with _open(req, timeout=TIMEOUT) as r:
            return r.status, _headers(r.headers), (r.read() if method == "GET" else b"")
    except urllib.error.HTTPError as e:
        return e.code, _headers(e.headers), (e.read() if method == "GET" else b"")


def get(url, method="GET", follow=True):
    """⇒ (الرمز، الترويساتُ بأسماءٍ صغيرة، الجسم). فشلُ الاتّصال ⇒ ‎0‎ ويُسجَّل سببُه لمضيفه.

    الأسماءُ صغيرةٌ لأنّ HTTP لا يفرّق بين حالاتها، والمضيفُ حرٌّ في كتابتها."""
    _hop["url"] = None
    try:
        st, hd, body = _transport(url, method, follow)
    # ‏HTTPError التُقط في `_transport`. و`HTTPException` ليس من OSError: ردٌّ انقطع في منتصفه
    # (‏IncompleteRead) أو سطرُ حالةٍ معطوب.
    except (urllib.error.URLError, OSError, http.client.HTTPException) as e:
        # فشلٌ بعد تحويلٍ يُنسب إلى وجهته، ومعه مضيفُ الطلب.
        origin = urlsplit(url).hostname
        where = urlsplit(_hop["url"] or url).hostname
        if where != origin:
            where += " (وجهةُ تحويلٍ من %s)" % origin
        unreachable.setdefault(where, "%s: %s" % (type(e).__name__, getattr(e, "reason", e)))
        return 0, {}, b""
    return st, {k.lower(): v for k, v in hd.items()}, body


def peercert(host):
    ctx = ssl.create_default_context()
    with socket.create_connection((host, 443), timeout=TIMEOUT) as sock:
        with ctx.wrap_socket(sock, server_hostname=host) as ss:
            return ss.getpeercert()


def gh_runs():
    """⇒ آخرُ تشغيلاتِ مصفوفة البناء على main (الأحدثُ أوّلًا)، أو None حين لا `gh` أو لا صلاحيّة."""
    try:
        r = subprocess.run(["gh", "run", "list", "--workflow", "build-matrix.yml", "--branch", "main",
                            "--limit", "10", "--json", "status,conclusion,headSha,createdAt"],
                           capture_output=True, timeout=60, cwd=ROOT)
        if r.returncode == 0 and r.stdout.strip():
            runs = json.loads(r.stdout)
            return runs if isinstance(runs, list) else None
    except (OSError, subprocess.SubprocessError, ValueError):
        pass
    return None


def tree_manifest():
    """⇒ ‏`site/data/releases.json` بلا تعليقه: ما نُشر يُقابَل به، و`web` فيه يقول إنّ المحرِّرَ نُشر."""
    with open(os.path.join(SITE, "data", "releases.json"), encoding="utf-8") as f:
        return {k: v for k, v in json.load(f).items() if k != "_comment"}


def now():
    return _dt.datetime.now(_dt.timezone.utc)


def check(cond, msg):
    (notes if cond else fails).append(("✅ " if cond else "❌ ") + msg)


# ── ١) الشهادة ──
def q1_cert(hosts):
    for host in hosts:
        try:
            cert = peercert(host)
            exp = _dt.datetime.strptime(cert["notAfter"], "%b %d %H:%M:%S %Y %Z").replace(tzinfo=_dt.timezone.utc)
            days = (exp - now()).days
            # ‏Cloudflare يجدّد قبل النهاية بنحو ثلاثين يومًا؛ وأقلُّ من 14 يعني أنّ التجديدَ تعطّل.
            check(days >= 14, "شهادةُ %s تنتهي بعد %d يومًا (%s) — التجديدُ في Cloudflare تعطّل [LIVE-01]"
                  % (host, days, exp.date()))
        except (OSError, ssl.SSLError, KeyError, ValueError) as e:
            fails.append("❌ تعذّر قراءةُ شهادة %s: %s [LIVE-01]" % (host, e))


# ── ٢) fonts.css الحيّ مقابل الشجرة ──
def q2_fonts():
    st, hd, body = get(ORIGIN + "/assets/fonts.css")
    live_css = body.decode("utf-8", "replace")
    faces_live = re.findall(r'url\("fonts/([^"]+)"\)', live_css)
    with open(os.path.join(SITE, "sitegen", "fonts.py"), encoding="utf-8") as _b:
        _bpy = _b.read()
    _i = _bpy.index("FONT_FACES = [")
    wanted = sorted(set(re.findall(r'\("([^"]+\.woff2)"', _bpy[_i:_bpy.index("]", _i)])))
    check(st == 200, "‏/assets/fonts.css الحيّ يردّ %d [LIVE-01]" % st)
    missing = [w for w in wanted if w not in faces_live]
    check(not missing, "الأوجهُ التي تَعِد بها الشجرة (%d) مُعلَنةٌ حيًّا — ينقص: %s [LIVE-01]"
          % (len(wanted), "، ".join(missing) or "لا شيء"))
    for fn in wanted:
        s2, _h, _ = get(ORIGIN + "/assets/fonts/" + fn, "HEAD")
        check(s2 == 200, "‏%s حيًّا ⇒ %d [LIVE-01]" % (fn, s2))
    s3, h3, _ = get(ORIGIN + "/assets/fonts/" + wanted[0], "HEAD") if wanted else (0, {}, b"")
    if wanted:
        check(h3.get("access-control-allow-origin") in ("*", APP),
              "ترويسةُ CORS على الخطوط حيًّا = %r (تحتاجها صفحةُ 404 من %s) [LIVE-01]"
              % (h3.get("access-control-allow-origin"), APP))


# ── ٣) صفحةُ 404 صفحتُنا على الأصلين ──
def q3_not_found(bases):
    for base in bases:
        s4, h4, b4 = get(base + "/mihrab-live-probe-no-such-page-%d/" % int(now().timestamp()))
        txt = b4.decode("utf-8", "replace")
        ours = "محراب" in txt and "<center>nginx</center>" not in txt
        check(s4 == 404, "‏%s: مسارٌ مفقودٌ يردّ %d [LIVE-01]" % (base, s4))
        check(ours, "‏%s: صفحةُ 404 صفحتُنا لا صفحةُ المضيف [LIVE-01]" % base)


# ── ٤) المانيفستُ الحيّ يُخدَم ──
def q4_manifest():
    """⇒ المانيفستُ الحيّ كائنًا، أو None: يقابله السؤالُ السادس بالشجرة."""
    s5, _h5, b5 = get(ORIGIN + "/dl/releases.json")
    check(s5 == 200, "‏/dl/releases.json حيًّا ⇒ %d [LIVE-01]" % s5)
    if s5 == 200:
        try:
            man = json.loads(b5.decode("utf-8"))
            if not isinstance(man, dict):
                fails.append("❌ المانيفستُ الحيّ ليس كائنًا JSON بل %s [LIVE-01]" % type(man).__name__)
                return None
            base = (man.get("base") or "dl/").strip("/")
            # الثنائيّاتُ تحت `origin` المانيفست (إصدارات GitHub تحوّل إلى مخزنها، فيُتبَع التحويل).
            root = (man.get("origin") or ORIGIN).rstrip("/")
            for a in man.get("assets", []):
                if not a.get("file"):
                    continue
                s6, _h6, _ = get("%s/%s/%s" % (root, base, a["file"]), "HEAD", follow=True)
                check(s6 in (200, 206), "‏%s ⇒ %d [LIVE-01]" % (a["file"], s6))
            return man
        except ValueError as e:
            fails.append("❌ المانيفستُ الحيّ ليس JSON: %s [LIVE-01]" % e)
    return None


# ── ٥) آخرُ مصفوفةِ بناءٍ على main ──
def q5_ci():
    runs = gh_runs()
    if runs is None:
        notes.append("⏭️  gh غيرُ متاح أو بلا صلاحيّة — سؤالُ CI متخطًّى مُعلَنًا [LIVE-01]")
        return
    # تشغيلٌ جارٍ لا حكمَ له بعد، والمُلغى لا حكمَ له أبدًا: مجموعةُ التزامن في build-matrix.yml تُلغي
    # المنتظِرَ حين تصل دفعةٌ ثالثة. كلاهما يُعلَن، ويُحكَم على آخرِ منتهٍ بنتيجةٍ قبلهما.
    for r in runs:
        if r.get("status") != "completed":
            notes.append("⏳ مصفوفةُ بناءٍ جاريةٌ على main ‏(%s، %s) — يُحكَم على آخرِ منتهٍ [LIVE-01]"
                         % (r.get("headSha", "")[:7], r.get("createdAt", "")[:10]))
            continue
        if r.get("conclusion") in ("cancelled", "skipped"):
            notes.append("⏭️  مصفوفةُ بناءٍ %s على main ‏(%s، %s) — يُحكَم على ما قبلها [LIVE-01]"
                         % (r.get("conclusion"), r.get("headSha", "")[:7], r.get("createdAt", "")[:10]))
            continue
        run = r
        break
    else:
        notes.append("⏭️  لا تشغيلَ منتهيًا لمصفوفة البناء على main — سؤالُ CI متخطًّى مُعلَنًا [LIVE-01]")
        return
    check(run.get("conclusion") == "success",
          "آخرُ مصفوفةِ بناءٍ على main: %s (%s، %s) [LIVE-01]"
          % (run.get("conclusion"), run.get("headSha", "")[:7], run.get("createdAt", "")[:10]))


# ── ٦) ما نُشر هو ما في الشجرة ──
def q6_tree(man):
    # كان `deploy_site.sh` يسأل بعد كلّ نشرٍ: أتحمل الصفحاتُ المنشورةُ منظّمتَنا في روابط المستودع؟
    # (بقيت صفحةُ التنزيل أسبوعًا على الاسم القديم لأنّ أحدًا لم يُعِد النشر.) والنشرُ اليومَ بسير الموقع عند
    # كلّ دمج، فالعطبُ الباقي موقعٌ حيٌّ متأخّرٌ عن main (نشرٌ فشل أو تُخطّي): يُسأل هنا.
    try:
        _tree = tree_manifest()
        if man is not None:   # غيابُه أو عطبُه أحمرُ في السؤال الرابع
            _live = {k: v for k, v in man.items() if k != "_comment"}
            check(_live == _tree, "المانيفستُ الحيّ = ‏site/data/releases.json ‏(%s حيًّا، %s في الشجرة) [LIVE-01]"
                  % (_live.get("version"), _tree.get("version")))
    except ValueError as e:
        fails.append("❌ تعذّرت مقارنةُ المانيفست الحيّ بالشجرة: %s [LIVE-01]" % e)
    for _page in ("", "download/", "docs/"):
        s7, _h7, b7 = get(ORIGIN + "/" + _page)
        if s7 != 200:
            fails.append("❌ ‏%s/%s ⇒ %d [LIVE-01]" % (ORIGIN, _page, s7))
            continue
        # كلُّ رابطٍ إلى مستودعٍ اسمُه `mihrab*` يحمل منظّمتَنا: لا يُكتب الاسمُ القديمُ هنا، فهو يتقادم.
        _stale = sorted(set(m for m in re.findall(r"github\.com/[A-Za-z0-9_-]+/mihrab[A-Za-z0-9_-]*",
                                                  b7.decode("utf-8", "replace"))
                            if not m.startswith("github.com/%s/" % ORG)))
        check(not _stale, "‏/%s: روابطُ المستودع على منظّمة %s%s [LIVE-01]"
              % (_page, ORG, (" — غيرُها: " + ", ".join(_stale)) if _stale else ""))


# ── ٧) ملاحظاتُ الإصدار حيث يطلبها المحرِّر ──
def q7_notes():
    _rn = URLS["release_notes"]
    _rn_dir = os.path.join(ROOT, "release-notes")
    for _n in sorted(f for f in os.listdir(_rn_dir) if f.startswith("v") and f.endswith(".md")):
        with open(os.path.join(_rn_dir, _n), encoding="utf-8", newline="") as f:
            _want = urls.render(f.read())
        s8, h8, b8 = get(_rn + "/" + _n)
        _acao = h8.get("access-control-allow-origin")
        check(s8 == 200 and b8.decode("utf-8", "replace") == _want and _acao in ("*", "vscode-file://vscode-app"),
              "‏%s/%s ⇒ %d، %s الشجرة، ACAO=%s [RN-01]"
              % (_rn, _n, s8, "يطابق" if b8.decode("utf-8", "replace") == _want else "يخالف", _acao))


# ── ٨) للموقع عنوانٌ واحد [ق-15] ──
def q8_one_address():
    # الاسمان من `repo` لا مكتوبَين: موقعُ Pages كان على ‹منظّمة›.github.io/‹مستودع›/.
    _old = "https://%s.github.io/%s/" % (ORG.lower(), URLS["repo"].rstrip("/").rsplit("/", 1)[-1])
    s9, _h9, _ = get(_old, follow=False)
    check(s9 == 404, "‏%s ⇒ %d، والمتوقَّع 404: أُطفئ GitHub Pages؟ (الإعدادات ← Pages) [LIVE-01]" % (_old, s9))
    _www = "https://www.%s/mihrab-live-probe/?q=1" % HOST
    s10, h10, _ = get(_www, follow=False)
    _loc = h10.get("location")
    check(s10 == 301 and _loc == ORIGIN + "/mihrab-live-probe/?q=1",
          "‏%s ⇒ %d إلى %s [LIVE-01]" % (_www, s10, _loc))
    # ‏`http://` يحوّل إلى `https://` بمساره واستعلامه: HSTS لا يُحفظ إلّا من ردٍّ بـHTTPS، فالزيارةُ الأولى
    # تعتمد على «Always Use HTTPS» في اللوحة، وهي إعدادٌ يدويٌّ خارج المستودع كقاعدة `www`.
    _http = "http://%s/mihrab-live-probe/?q=1" % HOST
    s11, h11, _ = get(_http, follow=False)
    _loc = h11.get("location")
    check(s11 in (301, 308) and _loc == ORIGIN + "/mihrab-live-probe/?q=1",
          "‏%s ⇒ %d إلى %s: «Always Use HTTPS» في اللوحة؟ [LIVE-01]" % (_http, s11, _loc))



def _expected(headers, path):
    """⇒ ‹اسمٌ صغير: قيمة› ممّا كُتب لمسارٍ في `HEADERS`: ‏`/*` يطابق كلَّ مسار، و`/x/*` ما تحته."""
    out = {}
    for pat, pairs in headers:
        if pat == path or (pat.endswith("/*") and path.startswith(pat[:-1])):
            out.update((k.lower(), v) for k, v in pairs)
    return out


def _same(base, path, hd, keys):
    """ترويساتُ `keys` الحيّةُ هي المكتوبةُ حرفيًّا لذلك المسار."""
    want = _expected(site_host.HEADERS if base == ORIGIN else app_host.HEADERS, path)
    for k in keys:
        check(hd.get(k) == want.get(k), "‏%s%s: ‏%s كما كُتب%s [LIVE-01]"
              % (base, path, k, "" if hd.get(k) == want.get(k) else " — حيًّا: %r" % hd.get(k)))


# ── ٩) المضيفُ يرسل ما كتبه إعدادُ الموقع ──
def q9_site_host():
    keys = ("content-security-policy", "x-content-type-options", "referrer-policy", "strict-transport-security")
    st, hd, _ = get(ORIGIN + "/", follow=False)
    check(st == 200, "‏%s/ ⇒ %d [LIVE-01]" % (ORIGIN, st))
    _same(ORIGIN, "/", hd, keys)
    # صفحةُ ‎404‎ تُخدَم تحت أيّ مسار: `_headers` يطابق مسارَ الطلب، فـ`/*` يحملها.
    miss = "/mihrab-live-probe-headers-%d/" % int(now().timestamp())
    st, hd, _ = get(ORIGIN + miss, follow=False)
    check(st == 404, "‏%s%s ⇒ %d [LIVE-01]" % (ORIGIN, miss, st))
    _same(ORIGIN, miss, hd, keys)
    notes_dir = urlsplit(URLS["release_notes"]).path.rstrip("/")
    md = sorted(f for f in os.listdir(os.path.join(ROOT, "release-notes")) if f.startswith("v") and f.endswith(".md"))
    if md:
        st, hd, _ = get(URLS["release_notes"] + "/" + md[-1], "HEAD", follow=False)
        _same(ORIGIN, notes_dir + "/" + md[-1], hd, ("content-type",))
    for src, dst, code in site_host.REDIRECTS:
        st, hd, _ = get(ORIGIN + src, "HEAD", follow=False)
        loc = hd.get("location")
        check(st == code and loc in (dst, ORIGIN + dst),
              "‏%s%s ⇒ %d إلى %s، والمكتوب %d إلى %s [LIVE-01]" % (ORIGIN, src, st, loc, code, dst))


# ── ١٠) المحرِّرُ على أصله ──
def q10_app(web):
    for path in ("/", "/index.html"):
        st, hd, body = get(APP + path, follow=False)
        check(st == 200 and b"<html" in body.lower(), "‏%s%s ⇒ %d [DEP-03]" % (APP, path, st))
        _same(APP, path, hd, ("content-security-policy", "x-content-type-options"))
    for f in app_host.FRAMES:
        st, hd, _ = get(APP + "/" + f, follow=False)
        check(st == 200 and "content-security-policy" not in hd,
              "‏%s ⇒ %d%s، والمتوقَّع 200 بلا تحويلٍ ولا سياسة [DEP-03]"
              % (f.rsplit("/", 1)[-1], st, "، بسياسة" if "content-security-policy" in hd else ""))
    # ‏[WEB-13] صفحةُ الـwebview من نطاقها: هي نفسُها التي على `app` بايتًا ببايت (العاملُ واحد، فلا
    # إصدارَ آخر)، بلا تحويلٍ ولا سياسة. وما خارج `pre/` لا يُخدَم هناك: لا محرِّرَ كاملًا في أصلٍ ثالث.
    pre = app_host.FRAMES[1]
    st_a, _h, mine = get(APP + "/" + pre, follow=False)
    st, hd, body = get(WEBVIEW + "/" + pre, follow=False)
    check(st == 200 and "content-security-policy" not in hd and st_a == 200 and body == mine,
          "‏%s/%s ⇒ %d%s، والمتوقَّع 200 بلا سياسة وبمحتوى `app` نفسِه — لوحاتُ الـwebview فارغة [WEB-13]"
          % (WEBVIEW, pre.rsplit("/", 1)[-1], st,
             "، بسياسة" if "content-security-policy" in hd else "" if body == mine else "، بمحتوًى غيرِ محتوى `app`"))
    st, _hd, _ = get(WEBVIEW + "/", follow=False)
    check(st != 200, "‏%s/ ⇒ 200 — المحرِّرُ كاملًا يُخدَم على نطاق الإطارات، والقاعدةُ يجب أن تقتصر على `pre/` [WEB-13]"
          % WEBVIEW)
    # وقاعدةٌ على `/out/*` تترك الجذرَ وتخدم شيفرةَ الورشة كلَّها: إطارُ مضيف الامتدادات خارج `pre/`.
    st, _hd, _ = get(WEBVIEW + "/" + app_host.FRAMES[0], follow=False)
    check(st != 200, "‏%s/%s ⇒ 200 — شيفرةُ الورشة تُخدَم على نطاق الإطارات خارج `pre/` [WEB-13]"
          % (WEBVIEW, app_host.FRAMES[0].rsplit("/", 1)[-1]))
    st, hd, _ = get(APP + "/" + APP_NM, "HEAD", follow=False)
    if st in (301, 302, 307, 308) and "%40" in (hd.get("location") or ""):
        notes.append("ℹ️  ‏`@` في المسار يحوّله المضيفُ إلى `%%40` (‏%d) — رحلةٌ يتبعها المتصفّح [DEP-03]" % st)
        st, hd, _ = get(APP + "/" + APP_NM, "HEAD")
    check(st == 200, "‏%s ⇒ %d [DEP-03]" % (APP_NM, st))
    # ‏[WEB-30] حزمةُ اللغة التي يسمّيها `boot.js` تُخدَم: بدونها تُطلَب ترجمةُ كلِّ إضافةٍ مدمجةٍ من لا شيء.
    st, _hd, body = get(APP + "/extensions/language-pack-ar/package.json", follow=False)
    try:
        locs = (json.loads(body.decode("utf-8-sig")).get("contributes") or {}).get("localizations") or [] if st == 200 else []
    except (ValueError, AttributeError):
        locs = []
    check(any(isinstance(l, dict) and l.get("languageId") == "ar" for l in locs),
          "‏%s/extensions/language-pack-ar/package.json ⇒ %d، بلا localizations للعربيّة — ترجماتُ الإضافات المدمجة "
          "لا مصدرَ لها في المتصفّح [WEB-30]" % (APP, st))
    st, _hd, body = get(APP + "/" + app_host.WITNESS, follow=False)
    try:
        live = json.loads(body.decode("utf-8")) if st == 200 else None
    except ValueError:
        live = None
    check(live == web, "‏%s/%s = `web` مانيفستِ الشجرة (حيًّا: %s، في الشجرة: %s) — نشرٌ سقط أو تُخطّي؟ [DEP-03]"
          % (APP, app_host.WITNESS, live.get("file") if isinstance(live, dict) else "%d" % st, web.get("file")))


def main():
    del fails[:], notes[:]
    unreachable.clear()
    try:
        web = tree_manifest().get("web")
        if web is not None and not isinstance(web, dict):
            raise ValueError("`web` ليس كائنًا: %r" % (web,))
    except (OSError, ValueError, AttributeError) as e:   # مانيفستُ الشجرة معطوب: أحمرُ، والأسئلةُ تمضي بلا محرِّر
        fails.append("❌ مانيفستُ الشجرة (site/data/releases.json) لا يُقرأ: %s [LIVE-01]" % e)
        web = None
    if not web:
        notes.append("⏭️  مانيفستُ الشجرة بلا `web`: المحرِّرُ لم يُنشر، فأسئلةُ %s متخطّاةٌ مُعلَنة [DEP-03]" % APP)
    q1_cert([HOST] + ([APP_HOST, WEBVIEW_HOST] if web else []))
    q2_fonts()
    q3_not_found([ORIGIN] + ([APP] if web else []))
    man = q4_manifest()
    q5_ci()
    q6_tree(man)
    q7_notes()
    q8_one_address()
    q9_site_host()
    if web:
        q10_app(web)
    for host, why in sorted(unreachable.items()):
        fails.append("❌ ‏%s لا يُتَّصل به: %s — أسئلتُه أعلاه ‎0‎ [LIVE-01]" % (host, why))
    for n in notes:
        print("  " + n)
    for f in fails:
        print("  " + f)
    print("─── الحيّ: %d ✅ · %d ❌ ───" % (len(notes), len(fails)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
