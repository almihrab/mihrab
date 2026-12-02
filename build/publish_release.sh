#!/usr/bin/env bash
# نشرُ إصدارٍ في إصدارات GitHub، ثمّ كتابةُ مانيفستِه محلّيًّا (‏site/data/releases.json)
#
#   build/publish_release.sh --target <sha> 1.121.05803 win-x64-zip:/c/out/Mihrab-1.121.05803-win-x64-zip.zip \
#                                                       linux-x64-tar:/c/out/Mihrab-1.121.05803-linux-x64-tar.tar.gz
#
# كلُّ وسيطٍ `معرّف_المنصّة:مسار`. المعرّفاتُ المسموحة هي `id` في site/data/site.json
# (win-x64-setup ‏· win-x64-zip ‏· linux-x64-deb …) — ومعرّفٌ خارجَها يوقف السكربت قبل أيّ
# شبكة: أصلٌ بمعرّفٍ مجهول يظهر في الجدول بلا اسمِ منصّةٍ ولا نوع.
#
# ‏`--target <sha>` **إلزاميّ**: الإيداعُ الذي بُنيت منه الثنائيّات (من سجلّ build-matrix). الوسمُ
# ‏`v<الإصدار>` يُنشأ عليه هو لا على HEAD المحلّيّ، فلا يشير الإصدارُ إلى شيفرةٍ لم تُبنَ منها حزمُه.
#
# الترتيب، وكلُّ خطوةٍ شرطٌ لما بعدها:
#   ١) يُفحص كلُّ شيءٍ محلّيًّا قبل أيّ شبكة (الإصدار، المعرّفات، الملفّات، أنّه ليس أقدمَ من المانيفست).
#   ٢) إصدارٌ **مسودّة** يُنشأ (أو تُستأنف مسودّةٌ قائمة)، وتُرفع الملفّات إليه. المسودّةُ لا يراها أحد.
#   ٣) الحجمُ والبصمةُ يُقرآن **من GitHub بعد الرفع** (‏`size` و`digest`): البصمةُ تصف ما وصل لا ما
#      غادر، وهذا كلُّ معنى نشرِها. وتُقابَل بالمحسوبة محلّيًّا: اختلافُهما رفعٌ فاسدٌ يوقف كلَّ شيء.
#   ٤) يُكتب المانيفست محلّيًّا ذرّيًّا، ثمّ يُنشر الإصدار. **ولا git**: أنت تودع المانيفستَ في طلب
#      دمج، وPages ينشره عند الدمج — فلا يرى الزائرُ الإصدارَ الجديد قبل أن يراجعه أحد.
#
#   --out <ملف>   يكتب المانيفستَ هناك لا في site/data/releases.json (للاختبار).
#   --force       يقبل إصدارًا أقدمَ من المانيفست الحاليّ (تراجعٌ مقصود).
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# مفسّرُ بايثون يُحلّ ولا يُفترَض: `python` المجرَّد غائبٌ عن أوبونتو 24.04.
. "$HERE/build/lib/pybin.sh"
resolve_py_bin || exit 1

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
while [[ "${1:-}" == --* ]]; do
  case "$1" in
    --out)    OUT="${2:?‏--out بلا ملف}"; shift 2;;
    --target) TARGET="${2:?‏--target بلا إيداع}"; shift 2;;
    --force)  FORCE=1; shift;;
    *) echo "❌ خيارٌ مجهول: $1" >&2; exit 2;;
  esac
done

usage() { echo "الاستعمال: $0 --target <sha> [--out <ملف>] [--force] <الإصدار> <معرّف:مسار> [معرّف:مسار …]" >&2; exit 2; }
(( $# >= 2 )) || usage
[[ -n "$TARGET" ]] || { echo "❌ ‏--target إلزاميّ: الإيداعُ الذي بُنيت منه الثنائيّات" >&2; usage; }
[[ "$TARGET" =~ ^[0-9a-f]{40}$ ]] || { echo "❌ ‏--target ليس بصمةَ إيداعٍ كاملة (40 حرفًا): $TARGET" >&2; exit 2; }
VERSION="$1"; shift
[[ "$VERSION" =~ ^[0-9]+(\.[0-9]+)+$ ]] || { echo "❌ إصدارٌ غيرُ مفهوم: $VERSION (أرقامٌ بنقاط)" >&2; exit 2; }
TAG="v$VERSION"

VALID=$("$PY_BIN" - "$HERE/site/data/site.json" <<'PY'
import json, sys
print(" ".join(p["id"] for p in json.load(open(sys.argv[1], encoding="utf-8"))["platforms"]))
PY
)

# ── ١) كلُّ شيءٍ محلّيًّا قبل أيّ شبكة ──
IDS=(); PATHS=(); SEEN=" "
for arg in "$@"; do
  id="${arg%%:*}"; path="${arg#*:}"
  [[ " $VALID " == *" $id "* ]] || { echo "❌ معرّفُ منصّةٍ مجهول: $id" >&2
                                     echo "   المسموح: $VALID" >&2; exit 1; }
  [[ "$SEEN" != *" $id "* ]] || { echo "❌ المعرّفُ $id مكرَّر" >&2; exit 1; }
  [[ -f "$path" ]] || { echo "❌ ملفٌّ غير موجود: $path" >&2; exit 1; }
  # GitHub يعيد تسميةَ ما فيه غيرُ هذه الأحرف، فيصير رابطُ المانيفست إلى اسمٍ لا وجودَ له.
  [[ "$(basename "$path")" =~ ^[A-Za-z0-9._-]+$ ]] || { echo "❌ اسمُ ملفٍّ يغيّره GitHub: $(basename "$path")" >&2; exit 1; }
  SEEN+="$id "; IDS+=("$id"); PATHS+=("$path")
done

# إصدارٌ أقدمُ من المانيفست الحاليّ يُرجع صفحةَ التنزيل إلى الوراء: يُرفض إلّا بـ`--force`.
"$PY_BIN" - "$OUT" "$VERSION" "$FORCE" <<'PY' || exit 1
import json, os, sys
out, new, force = sys.argv[1:4]
if not os.path.exists(out):
    sys.exit(0)
cur = json.load(open(out, encoding="utf-8")).get("version", "0")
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
# إصدارٌ منشورٌ لا يُرفع فوقه: بصماتُه أُعلنت، ومن نزّل قبل الرفع الثاني يحمل غيرَ ما يصفه المانيفست.
STATE=$(gh release view "$TAG" -R "$GH_R" --json isDraft --jq .isDraft 2>/dev/null || echo none)
case "$STATE" in
  false) echo "❌ $TAG منشورٌ — لا يُرفع فوق بصماتٍ أُعلنت" >&2; exit 1;;
  none)  echo "▶ مسودّةُ $TAG على ${TARGET:0:12} …"
         gh release create "$TAG" -R "$GH_R" --draft --target "$TARGET" --title "محراب $VERSION" \
           --notes "صفحةُ التنزيل: $_DLPAGE";;
  true)  echo "▶ مسودّةُ $TAG قائمة — استئناف";;
  *)     echo "❌ حالةُ $TAG غيرُ مفهومة: $STATE" >&2; exit 1;;
esac

echo "▶ رفعُ ${#PATHS[@]} ملفّ…"
gh release upload "$TAG" -R "$GH_R" --clobber "${PATHS[@]}"

# ── ٣) ما وصل، من GitHub ──
# ‏`releases/tags/<الوسم>` لا يرى المسودّات (‏404)، فالمعرّفُ من القائمة.
RID=$(gh api --paginate "repos/$GH_R/releases" --jq ".[] | select(.tag_name == \"$TAG\") | .id")
[[ "$RID" =~ ^[0-9]+$ ]] || { echo "❌ لم يُعثر على مسودّة $TAG بعد الرفع: «$RID»" >&2; exit 1; }
ASSETS=$(gh api --paginate "repos/$GH_R/releases/$RID/assets" --jq '.[] | {name, size, digest, state}')

# ── ٤) المانيفست محلّيًّا، ذرّيًّا ──
ARGS=()
for i in "${!IDS[@]}"; do ARGS+=("${IDS[$i]}" "${PATHS[$i]}"); done
MIHRAB_ASSETS="$ASSETS" "$PY_BIN" - "$OUT" "$HERE/site/data/releases.json" "$VERSION" "$_ORIGIN" "$_REPO" "${ARGS[@]}" <<'PY' || exit 1
import datetime, hashlib, json, os, re, sys
out, src, version, origin, repo = sys.argv[1:6]
pairs = sys.argv[6:]
# البرنامجُ نفسُه على stdin (‏heredoc)، فما وصل يأتي في البيئة لا في أنبوب.
got, raw, pos, dec = {}, os.environ["MIHRAB_ASSETS"], 0, json.JSONDecoder()
while raw[pos:].strip():   # كائناتٌ متتالية (سطرًا سطرًا أو منسَّقة): تُقرأ تيّارًا لا أسطرًا
    pos += len(raw[pos:]) - len(raw[pos:].lstrip())
    a, pos = dec.raw_decode(raw, pos)
    got[a["name"]] = a
assets, probs = [], []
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
    assets.append({"id": aid, "file": name, "size": a["size"], "sha256": m.group(1)})
if probs:
    sys.stderr.write("❌ لا مانيفستَ ولا نشر:\n" + "".join("   • %s\n" % p for p in probs))
    sys.exit(1)
comment = json.load(open(out if os.path.exists(out) else src, encoding="utf-8")).get("_comment")
doc = {"_comment": comment} if comment else {}
doc.update({"version": version, "date": datetime.date.today().isoformat(), "origin": origin,
            "notes_url": repo + "/releases", "base": "v%s/" % version, "assets": assets})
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
gh release edit "$TAG" -R "$GH_R" --draft=false "${LATEST[@]}" >/dev/null

echo "✅ $TAG منشورٌ على $GH_R، وكُتب $OUT"
echo "   أودِعه في طلب دمج: Pages ينشره عند الدمج، وصفحةُ التنزيل تبقى على الإصدار السابق حتّى ذلك."
