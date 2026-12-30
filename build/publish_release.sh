#!/usr/bin/env bash
# نشرُ إصدارٍ في إصدارات GitHub، ثمّ كتابةُ مانيفستِه محلّيًّا (‏site/data/releases.json)
#
#   build/publish_release.sh --target <sha> 1.121.05803 win-x64-zip:/c/out/Mihrab-1.121.05803-win-x64-zip.zip \
#                                                       linux-x64-tar:/c/out/Mihrab-1.121.05803-linux-x64-tar.tar.gz
#
# كلُّ وسيطٍ `معرّف_المنصّة:مسار`. المعرّفاتُ المسموحة هي `id` في site/data/site.json
# (win-x64-setup ‏· win-x64-zip ‏· linux-x64-deb …) — ومعرّفٌ خارجَها يوقف السكربت قبل أيّ
# شبكة: أصلٌ بمعرّفٍ مجهول يظهر في الجدول بلا اسمِ منصّةٍ ولا نوع.
# و`web:<Mihrab-…-web.tar.gz>` نسخةُ الويب (‏`package_assets.sh web`): تُرفع مع الإصدار وتُكتب في
# مفتاح `web` من المانيفست لا في `assets` — يجلبها نشرُ المحرِّر، ولا صفَّ لها في الجدول [WEB-11].
#
# ‏`--target <sha>` **إلزاميّ**: الإيداعُ الذي بُنيت منه الثنائيّات (من سجلّ build-matrix). الوسمُ
# ‏`v<الإصدار>` يُنشأ عليه هو لا على HEAD المحلّيّ، فلا يشير الإصدارُ إلى شيفرةٍ لم تُبنَ منها حزمُه.
#
# الترتيب، وكلُّ خطوةٍ شرطٌ لما بعدها:
#   ١) يُفحص كلُّ شيءٍ محلّيًّا قبل أيّ شبكة (الإصدار، المعرّفات، الملفّات، أنّه ليس أقدمَ من المانيفست).
#   ٢) إصدارٌ **مسودّة** يُنشأ (أو تُستأنف مسودّةٌ قائمةٌ على الإيداع نفسه)، وتُرفع الملفّات إليه.
#      المسودّةُ لا يراها أحد.
#   ٣) الحجمُ والبصمةُ يُقرآن **من GitHub بعد الرفع** (‏`size` و`digest`): البصمةُ تصف ما وصل لا ما
#      غادر، وهذا كلُّ معنى نشرِها. وتُقابَل بالمحسوبة محلّيًّا: اختلافُهما رفعٌ فاسدٌ يوقف كلَّ شيء.
#   ٤) يُكتب المانيفست محلّيًّا ذرّيًّا، ثمّ يُنشر الإصدار. **ولا git**: أنت تودع المانيفستَ في طلب
#      دمج، وسيرُ الموقع ينشره عند الدمج — فلا يرى الزائرُ الإصدارَ الجديد قبل أن يراجعه أحد.
#
#   --out <ملف>   يكتب المانيفستَ هناك لا في site/data/releases.json (للاختبار).
#   --force       يقبل إصدارًا أقدمَ من المانيفست الحاليّ (تراجعٌ مقصود).
#   --no-web      يُنشر بلا نسخة ويب، قصدًا. وبدونه يُرفض إصدارٌ بلا `web:` قبل أيّ شبكة: إصدارٌ بلا
#                 نسخة ويب يترك المضيفَ الثابتَ على السابق ولا يراه أحد [WEB-11].
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# مفسّرُ بايثون يُحلّ ولا يُفترَض: `python` المجرَّد غائبٌ عن أوبونتو 24.04.
. "$HERE/build/lib/pybin.sh"
resolve_py_bin || exit 1
# بايثون على ويندوز يكتب إلى أنبوبٍ بترميز المحلّيّة (‏cp1252): أوّلُ حرفٍ عربيٍّ يُسقطه بعد الرفع وقبل المانيفست.
export PYTHONIOENCODING=utf-8

# الأصلُ من urls.json (‏`downloads`، مخزنُ الثنائيّات) والمستودعُ منه، لا مكتوبَين: نسخةٌ ثانيةٌ
# تنحرف بصمتٍ يومَ ينتقل المخزن، فيُطبَع في المانيفست عنوانٌ لم يعد أحدٌ يخدمه — وحارسُ
# الموقع [W404] يرفض مانيفستًا أصلُه غيرُ `downloads`.
. "$HERE/build/lib/urls.sh"
_ORIGIN="$(url_get downloads)" || exit 1
_REPO="$(url_get repo)" || exit 1
_DLPAGE="$(url_get download_page)" || exit 1
[[ "$_REPO" == https://github.com/*/* ]] || { echo "❌ ‏repo في urls.json ليس مستودعًا على GitHub: $_REPO" >&2; exit 1; }
GH_R="${_REPO#https://github.com/}"

OUT="$HERE/site/data/releases.json"
TARGET=""
FORCE=""
NOWEB=""
while [[ "${1:-}" == --* ]]; do
  case "$1" in
    --out)    OUT="${2:?‏--out بلا ملف}"; shift 2;;
    --target) TARGET="${2:?‏--target بلا إيداع}"; shift 2;;
    --force)  FORCE=1; shift;;
    --no-web) NOWEB=1; shift;;
    *) echo "❌ خيارٌ مجهول: $1" >&2; exit 2;;
  esac
done

usage() { echo "الاستعمال: $0 --target <sha> [--out <ملف>] [--force] [--no-web] <الإصدار> <معرّف:مسار> [معرّف:مسار …]" >&2; exit 2; }
(( $# >= 2 )) || usage
[[ -n "$TARGET" ]] || { echo "❌ ‏--target إلزاميّ: الإيداعُ الذي بُنيت منه الثنائيّات" >&2; usage; }
[[ "$TARGET" =~ ^[0-9a-f]{40}$ ]] || { echo "❌ ‏--target ليس بصمةَ إيداعٍ كاملة (40 حرفًا): $TARGET" >&2; exit 2; }
VERSION="$1"; shift
# ‏X.Y.Z وحدَه: تغذيةُ المحدِّث تشترطه (‏normalizeVersion يحذف ما بعد الثالث) [UPD-01]، فإصدارٌ بغيره
# يُنشَر على GitHub ثمّ يُفشل بناءَ الموقع بعده — يُرفض هنا قبل أن يبلغ الشبكة.
[[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]] || { echo "❌ إصدارٌ غيرُ مفهوم: $VERSION (X.Y.Z أرقامًا)" >&2; exit 2; }
TAG="v$VERSION"
# ‏MIHRAB_DRAFT_TRIES/‏MIHRAB_DRAFT_WAIT للاختبار: صبرُ القائمة بعد إنشاء المسودّة (‏8 × 15ث ≈ دقيقتان،
# فوق الدقيقة المقيسة). وقيمةٌ غيرُ عدديّة تُرفض هنا لا في الحلقة: هناك تُقرأ «توقّف» فيُسأل مرّةً بصمت.
DRAFT_TRIES=${MIHRAB_DRAFT_TRIES:-8}; DRAFT_WAIT=${MIHRAB_DRAFT_WAIT:-15}
[[ "$DRAFT_TRIES" =~ ^[1-9][0-9]*$ && "$DRAFT_WAIT" =~ ^[0-9]+$ ]] \
  || { echo "❌ MIHRAB_DRAFT_TRIES ($DRAFT_TRIES) عددٌ موجب، وMIHRAB_DRAFT_WAIT ($DRAFT_WAIT) ثوانٍ" >&2; exit 2; }

VALID=$("$PY_BIN" - "$HERE/site/data/site.json" <<'PY'
import json, sys
print(" ".join(p["id"] for p in json.load(open(sys.argv[1], encoding="utf-8"))["platforms"]))
PY
)
VALID="$VALID web"

# ── ١) كلُّ شيءٍ محلّيًّا قبل أيّ شبكة ──
IDS=(); PATHS=(); SEEN=" "; SEENF=" "
for arg in "$@"; do
  id="${arg%%:*}"; path="${arg#*:}"; base="$(basename "$path")"
  [[ " $VALID " == *" $id "* ]] || { echo "❌ معرّفُ منصّةٍ مجهول: $id" >&2
                                     echo "   المسموح: $VALID" >&2; exit 1; }
  [[ "$SEEN" != *" $id "* ]] || { echo "❌ المعرّفُ $id مكرَّر" >&2; exit 1; }
  [[ "$id" != web || "$base" == "Mihrab-$VERSION-web.tar.gz" ]] \
    || { echo "❌ نسخةُ الويب اسمُها Mihrab-$VERSION-web.tar.gz لا $base" >&2; exit 1; }
  [[ -f "$path" ]] || { echo "❌ ملفٌّ غير موجود: $path" >&2; exit 1; }
  # GitHub يعيد تسميةَ ما فيه غيرُ هذه الأحرف، فيصير رابطُ المانيفست إلى اسمٍ لا وجودَ له.
  [[ "$base" =~ ^[A-Za-z0-9._-]+$ ]] || { echo "❌ اسمُ ملفٍّ يغيّره GitHub: $base" >&2; exit 1; }
  # الأصلُ يُسمّى باسم الملفّ وحده: اسمان متطابقان من مجلّدين يكتب ثانيهما فوق أوّلهما (‏--clobber).
  [[ "$SEENF" != *" $base "* ]] || { echo "❌ اسمُ الملفّ $base مكرَّر" >&2; exit 1; }
  # ‏[VER-01] الإصدارُ في اسم الأصل يقرؤه `package_assets.sh` من product.json المشحون: أصلٌ باسم
  # إصدارٍ آخر بُني برقمٍ آخر، و«حول» فيه غيرُ رقم الإصدار المنشور.
  [[ "$base" == "Mihrab-$VERSION-$id."* ]] \
    || { echo "❌ الأصلُ $id اسمُه $base لا Mihrab-$VERSION-$id.* — بُني برقم إصدارٍ آخر [VER-01]" >&2; exit 1; }
  SEEN+="$id "; SEENF+="$base "; IDS+=("$id"); PATHS+=("$path")
done
[[ "$SEEN" == *" web "* || -n "$NOWEB" ]] \
  || { echo "❌ لا نسخةَ ويب (‏web:dist/Mihrab-$VERSION-web.tar.gz) — أو ‏--no-web قصدًا [WEB-11]" >&2; exit 1; }

# إصدارٌ أقدمُ من المانيفست الحاليّ يُرجع صفحةَ التنزيل إلى الوراء: يُرفض إلّا بـ`--force`.
"$PY_BIN" - "$OUT" "$VERSION" "$FORCE" <<'PY' || exit 1
import json, os, sys
out, new, force = sys.argv[1:4]
if not os.path.exists(out):
    sys.exit(0)
# ‏`"version": null` حالةُ الفراغ المعلَنة (ق-03): لا إصدارَ قبله.
cur = json.load(open(out, encoding="utf-8")).get("version") or "0"
key = lambda v: [int(x) for x in v.split(".")]
if key(new) < key(cur) and not force:
    sys.stderr.write("❌ الإصدارُ %s أقدمُ من المانيفست الحاليّ (%s) — ‏--force للتراجع المقصود\n" % (new, cur))
    sys.exit(1)
PY

command -v gh >/dev/null || { echo "❌ لا ‏gh في PATH" >&2; exit 1; }
gh auth status >/dev/null 2>&1 || { echo "❌ ‏gh بلا دخول: gh auth login" >&2; exit 1; }
gh api "repos/$GH_R/commits/$TARGET" --jq .sha >/dev/null \
  || { echo "❌ الإيداعُ $TARGET ليس في $GH_R — ادفعه أوّلًا" >&2; exit 1; }

# ── ٢) مسودّةٌ تُنشأ أو تُستأنف، ثمّ الرفع ──
# الإصدارُ يُطلب من القائمة كاملةً (‏--paginate) ويُختار هنا لا بـ`--jq`: ‏`releases/tags/<الوسم>`
# لا يرى المسودّات (‏404)، والقائمةُ تعطي حالتَه ومعرّفَه وإيداعَه معًا. ⇒ «none» أو «draft|published id إيداع».
rel_find() {
  local raw; raw=$(gh api --paginate "repos/$GH_R/releases") || return 1
  MIHRAB_RELS="$raw" MIHRAB_TAG="$TAG" "$PY_BIN" - <<'PY'
import json, os, sys
raw, pos, dec, rels = os.environ["MIHRAB_RELS"], 0, json.JSONDecoder(), []
while raw[pos:].strip():   # ‏--paginate يطبع مصفوفةً لكلّ صفحة، متتالية
    pos += len(raw[pos:]) - len(raw[pos:].lstrip())
    page, pos = dec.raw_decode(raw, pos)
    rels += page
m = [r for r in rels if r["tag_name"] == os.environ["MIHRAB_TAG"]]
if len(m) > 1:
    sys.exit("❌ %d إصداراتٍ بالوسم %s" % (len(m), os.environ["MIHRAB_TAG"]))
if not m:
    print("none")
else:   # ‏⇒ الحالة، المعرّف، الإيداع، ثمّ أسماءُ أصوله
    r = m[0]
    print(" ".join(["draft" if r["draft"] else "published", str(r["id"]), r["target_commitish"]]
                   + [a["name"] for a in r.get("assets") or []]))
PY
}
FOUND=$(rel_find) || exit 1
read -r STATE RID RTARGET RASSETS <<<"$FOUND"
case "$STATE" in
  # إصدارٌ منشورٌ لا يُرفع فوقه: بصماتُه أُعلنت، ومن نزّل قبل الرفع الثاني يحمل غيرَ ما يصفه المانيفست.
  published) echo "❌ $TAG منشورٌ — لا يُرفع فوق بصماتٍ أُعلنت" >&2; exit 1;;
  none)
    # وسمٌ قائمٌ بلا إصدار: ‏`release create --target` يتجاهل الهدفَ ويأخذ إيداعَ الوسم.
    # (‏404 = لا وسم. وانقطاعُ الشبكة يُقرأ كذلك، لكنّ `release create` بعده يفشل بالانقطاع نفسه.)
    TREF=$(gh api "repos/$GH_R/git/ref/tags/$TAG" 2>/dev/null) || TREF=""
    TREF=$(MIHRAB_REF="$TREF" "$PY_BIN" -c 'import json, os; r = os.environ["MIHRAB_REF"]; o = json.loads(r)["object"] if r.strip() else None; print("%s %s" % (o["type"], o["sha"]) if o else "")')
    # الوسمُ المشروح يشير إلى كائن وسمٍ لا إلى إيداع: لا يُقارَن، ويُرفض باسمه.
    [[ "$TREF" != tag\ * ]] \
      || { echo "❌ الوسمُ $TAG قائمٌ وسمًا مشروحًا — احذفه، فيُنشئه النشرُ خفيفًا على ${TARGET:0:12}" >&2; exit 1; }
    [[ -z "$TREF" || "$TREF" == "commit $TARGET" ]] \
      || { echo "❌ الوسمُ $TAG قائمٌ على غير ${TARGET:0:12} ($TREF) — احذفه أو مرّر إيداعَه" >&2; exit 1; }
    echo "▶ مسودّةُ $TAG على ${TARGET:0:12} …"
    gh release create "$TAG" -R "$GH_R" --draft --target "$TARGET" --title "محراب $VERSION" \
      --notes "صفحةُ التنزيل: $_DLPAGE"
    # قائمةُ الإصدارات تتأخّر عن الإنشاء: قِيس في نشر 1.143 «none» بعد الإنشاء مباشرةً، وظهرت بعد
    # نحو دقيقة. فتُسأل حتّى ‎$DRAFT_TRIES‎ مرّاتٍ بينها ‎$DRAFT_WAIT‎ ثانية؛ و«none» بعدها لا يعني أنّها
    # لم تُنشأ: تشغيلٌ ثانٍ يجدها مسودّةً فيستأنفها.
    for ((_try = 1; ; _try++)); do
      FOUND=$(rel_find) || exit 1
      read -r STATE RID RTARGET RASSETS <<<"$FOUND"
      [[ "$STATE" == none && $_try -lt $DRAFT_TRIES ]] || break
      echo "   … لم تظهر في القائمة بعد ($_try/$DRAFT_TRIES)، انتظارُ ${DRAFT_WAIT}ث"
      sleep "$DRAFT_WAIT"
    done
    [[ "$STATE" != none ]] || { echo "❌ لم يُعثر على مسودّة $TAG بعد إنشائها ($DRAFT_TRIES محاولات) — إن ظهرت في إصدارات GitHub فأعد التشغيلَ نفسَه: يستأنفها" >&2; exit 1; }
    # غيرُ مسودّة (نُشر باليد أثناء الانتظار): الاستئنافُ لا يصحّ، فلا يُقترح.
    [[ "$STATE" == draft ]] || { echo "❌ $TAG بعد إنشائه ليس مسودّة: «${FOUND}»" >&2; exit 1; };;
  draft) echo "▶ مسودّةُ $TAG قائمة — استئناف"
         # أصلٌ فيها ليس من هذا التشغيل يُرفض قبل رفع مئات الميغابايتات (وما بعد الرفع شبكةُ أمان).
         for n in $RASSETS; do
           [[ "$SEENF" == *" $n "* ]] \
             || { echo "❌ $n في مسودّة $TAG وليس من هذا التشغيل — gh release delete-asset $TAG $n" >&2; exit 1; }
         done;;
  *)     echo "❌ حالةُ $TAG غيرُ مفهومة: «${FOUND}»" >&2; exit 1;;
esac
# الوسمُ لا يُنشأ إلّا عند النشر، على إيداع المسودّة لا على `--target` هذا التشغيل: مسودّةٌ
# من تشغيلٍ سابقٍ على إيداعٍ آخر تُنشر وسمًا على شيفرةٍ لم تُبنَ منها هذه الحزم.
[[ "$RTARGET" == "$TARGET" ]] \
  || { echo "❌ مسودّةُ $TAG على $RTARGET لا على $TARGET — احذفها أو مرّر إيداعَها" >&2; exit 1; }

echo "▶ رفعُ ${#PATHS[@]} ملفّ…"
gh release upload "$TAG" -R "$GH_R" --clobber "${PATHS[@]}"

# ── ٣) ما وصل، من GitHub ──
ASSETS=$(gh api --paginate "repos/$GH_R/releases/$RID/assets")

# ── ٤) المانيفست محلّيًّا، ذرّيًّا ──
ARGS=()
for i in "${!IDS[@]}"; do ARGS+=("${IDS[$i]}" "${PATHS[$i]}"); done
MIHRAB_ASSETS="$ASSETS" "$PY_BIN" - "$OUT" "$HERE/site/data/releases.json" "$VERSION" "$_ORIGIN" "$_REPO" "$TARGET" "${ARGS[@]}" <<'PY' || exit 1
import datetime, hashlib, json, os, re, sys
out, src, version, origin, repo, commit = sys.argv[1:7]
pairs = sys.argv[7:]
# البرنامجُ نفسُه على stdin (‏heredoc)، فما وصل يأتي في البيئة لا في أنبوب.
got, raw, pos, dec = {}, os.environ["MIHRAB_ASSETS"], 0, json.JSONDecoder()
while raw[pos:].strip():   # ‏--paginate يطبع مصفوفةً لكلّ صفحة، متتالية: تُقرأ تيّارًا لا أسطرًا
    pos += len(raw[pos:]) - len(raw[pos:].lstrip())
    page, pos = dec.raw_decode(raw, pos)
    got.update((a["name"], a) for a in page)
assets, probs, web = [], [], None
# أصلٌ في الإصدار ليس من هذا التشغيل (بقيّةُ مسودّةٍ سابقة) يُنشر معه ولا يظهر في المانيفست.
mine = {os.path.basename(pairs[i + 1]) for i in range(0, len(pairs), 2)}
probs += ["%s: في الإصدار وليس من هذا التشغيل — gh release delete-asset" % n for n in sorted(set(got) - mine)]
for i in range(0, len(pairs), 2):
    aid, path = pairs[i], pairs[i + 1]
    name = os.path.basename(path)
    a = got.get(name)
    if not a:
        probs.append("%s: ليس في الإصدار بعد الرفع" % name)
        continue
    m = re.fullmatch(r"sha256:([0-9a-f]{64})", a.get("digest") or "")
    if a.get("state") != "uploaded" or not m:
        probs.append("%s: لم يكتمل وصولُه (state=%r digest=%r)" % (name, a.get("state"), a.get("digest")))
        continue
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    if m.group(1) != h.hexdigest() or a["size"] != os.path.getsize(path):
        probs.append("%s: وصل غيرُ ما غادر (%s/%d على GitHub، %s/%d محلّيًّا)"
                     % (name, m.group(1)[:12], a["size"], h.hexdigest()[:12], os.path.getsize(path)))
        continue
    print("   %s · %d بايت · %s" % (name, a["size"], m.group(1)))
    entry = {"file": name, "size": a["size"], "sha256": m.group(1)}
    if aid == "web":   # نسخةُ الويب خارجَ الجدول: مفتاحُها وحدَها
        web = entry
    else:
        assets.append(dict(id=aid, **entry))
if probs:
    sys.stderr.write("❌ لا مانيفستَ ولا نشر:\n" + "".join("   • %s\n" % p for p in probs))
    sys.exit(1)
comment = json.load(open(out if os.path.exists(out) else src, encoding="utf-8")).get("_comment")
doc = {"_comment": comment} if comment else {}
# ‏`commit` و`published` يقرؤهما مولِّدُ الموقع مع تغذية المحدِّث [UPD-01]: الأوّلُ إيداعُ git للتتبّع
# (والتغذيةُ تحمل معرّفَ البناء المحسوبَ من الإصدار، لا هذا)، والثاني بدايةُ مهلة `update.minReleaseAge`
# — وتغذيةٌ بلا وقتٍ يُسقطها المحدِّثُ صامتًا ما دامت المهلةُ غيرَ صفر. والوقتُ UTC بالثانية، و`date` يومُه.
_now = datetime.datetime.now(datetime.timezone.utc)
doc.update({"version": version, "date": _now.date().isoformat(), "origin": origin,
            "notes_url": repo + "/releases", "base": "v%s/" % version, "assets": assets,
            "commit": commit, "published": _now.strftime("%Y-%m-%dT%H:%M:%SZ")})
if web:
    doc["web"] = web
text = json.dumps(doc, ensure_ascii=False, indent=2) + "\n"
if comment:   # سطرٌ فارغٌ بعد التعليق كما في الملفّ المتعقَّب
    text = text.replace("\n  \"version\"", "\n\n  \"version\"", 1)
tmp = out + ".new"
with open(tmp, "w", encoding="utf-8", newline="\n") as f:
    f.write(text)
os.replace(tmp, out)
PY

# ── والنشرُ أخيرًا: بعد أن قُرئت البصماتُ وكُتب المانيفست ──
LATEST=(); [[ -z "$FORCE" ]] || LATEST=(--latest=false)
gh release edit "$TAG" -R "$GH_R" --draft=false "${LATEST[@]}" >/dev/null \
  || { echo "❌ كُتب $OUT ولم يُنشر $TAG — لا تودعه: روابطُه إلى مسودّة. أعِد التشغيل فيُستأنف" >&2; exit 1; }

echo "✅ $TAG منشورٌ على ${GH_R}، وكُتب $OUT"
echo "   أودِعه في طلب دمج: سيرُ الموقع ينشره عند الدمج، وصفحةُ التنزيل تبقى على الإصدار السابق حتّى ذلك."
