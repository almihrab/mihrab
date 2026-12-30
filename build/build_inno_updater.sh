#!/usr/bin/env bash
# ‏[UPD-09] يبني أداةَ تبديل الملفّات في تحديث ويندوز (‏inno_updater.exe) من مصدر VSCodium المثبَّت برقعتنا.
#
# لماذا نبنيها: نوافذُها إنجليزيّةٌ واسمُها فيها «Visual Studio Code»، ونصوصُها مكتوبةٌ في شيفرتها فلا تُمرَّر إليها.
# والرقعةُ (‏patches/inno-updater) نصوصٌ وعرضٌ وحدَهما: تبديلُ الملفّات كما هو، ويقيسه tests/updater/test_updater_exe.py.
#
# الاستعمال: bash build/build_inno_updater.sh <مجلّدُ العمل> [<مجلّدُ المخرَج>]     (ويندوز، وفيه rustup وMSVC لـx86، والشبكة)
#   المخرَج: ‏inno_updater.exe وبصمتُه، و‏unins000.dat لاختباره. ومجلّدُ العمل جديدٌ أو من تشغيلةٍ سابقة.
# والبصمةُ لا تُثبَّت في المستودع: الرابطُ (‏link.exe) من صورة العدّاء، فالبايتاتُ تختلف بين صورتين. المثبَّتُ المدخلات.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
[[ $# -ge 1 ]] || { echo "الاستعمال: bash build/build_inno_updater.sh <مجلّدُ العمل> [<مجلّدُ المخرَج>]" >&2; exit 2; }
WORK="$1"; OUT="${2:-$1/out}"
PY="${PYTHON:-python}"
TARGET="i686-pc-windows-msvc"

pin() { "$PY" -c 'import json,sys
d=json.load(open(sys.argv[1],encoding="utf-8"))
for k in sys.argv[2].split("."): d=d[k]
print(d)' "$ROOT/upstream.json" "$1" | tr -d '\r'; }
REPO="$(pin innoUpdater.repo)"; TAG="$(pin innoUpdater.tag)"; COMMIT="$(pin innoUpdater.commit)"; RUST="$(pin toolchain.rust)"

mkdir -p "$WORK" "$OUT"
WORK="$(cd "$WORK" && pwd)"; OUT="$(cd "$OUT" && pwd)"      # مطلقان: ينتقل السكربتُ إلى مجلّد المصدر قبل النسخ
SRC="$WORK/inno-updater"
if [[ ! -d "$SRC/.git" ]]; then
  git init -q "$SRC"
fi
# المصدرُ بلا ‎.gitattributes‎، والرقعةُ تمسّ ملفّين نهاياتُ أسطرهما CRLF: التحويلُ يُسقطها.
git -C "$SRC" config core.autocrlf false
echo "▶ inno-updater ${COMMIT:0:10} من $REPO …"
git -C "$SRC" cat-file -e "$COMMIT^{commit}" 2>/dev/null || git -C "$SRC" fetch -q --depth 1 "$REPO" "$COMMIT"
git -C "$SRC" checkout -q --force --detach "$COMMIT"
git -C "$SRC" clean -fdq                 # ما أضافته رقعةٌ في تشغيلةٍ سابقة. وtarget متجاهَلٌ فيبقى مخبأ البناء
[[ "$(git -C "$SRC" rev-parse HEAD)" == "$COMMIT" ]] || { echo "❌ المصدرُ ليس على الإيداع المثبَّت" >&2; exit 1; }

VERSION="$(sed -n 's/^version = "\(.*\)"\r\{0,1\}$/\1/p' "$SRC/Cargo.toml" | head -1)"
[[ "v$VERSION" == "$TAG" ]] || { echo "❌ الإيداعُ المثبَّتُ نسختُه v$VERSION والوسمُ في upstream.json ‏$TAG [UPD-09]" >&2; exit 1; }

# رقعةٌ واحدةٌ باسمها لا كلُّ ما في المجلّد: الحارسُ (‏lint_checks/patches/inno_updater) يفحصها هي.
PATCH="$ROOT/patches/inno-updater/001-arabic.patch"
git -C "$SRC" apply --whitespace=nowarn "$PATCH" || { echo "❌ لم تُطبَّق ${PATCH##*/} على ${COMMIT:0:10} [UPD-09]" >&2; exit 1; }
echo "   ✅ ${PATCH##*/}"
cp -f "$ROOT/assets/branding/windows/mihrab.ico" "$SRC/resources/code.ico"

command -v rustup >/dev/null || { echo "❌ rustup غير موجود: https://rustup.rs" >&2; exit 1; }
rustup toolchain install "$RUST" --profile minimal --no-self-update --target "$TARGET" >/dev/null
export RUSTUP_TOOLCHAIN="$RUST"
cd "$SRC"                       # ‏build.rs يشغّل ‎.\tools\rc.exe‎ من جذر المصدر
unset CARGO_TARGET_DIR          # الناتجُ يُنسخ أدناه من target
echo "▶ الاختبارات (‏${RUST}، ‏$TARGET) …"
cargo test --locked --target "$TARGET"
echo "▶ البناء …"
cargo build --release --locked --target "$TARGET"

cp -f "target/$TARGET/release/inno_updater.exe" "$OUT/inno_updater.exe"
cp -f src/fixtures/unins000.dat "$OUT/unins000.dat"      # لـtests/updater/test_updater_exe.py
"$PY" -c 'import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],"rb").read()).hexdigest())' \
  "$OUT/inno_updater.exe" | tr -d '\r' > "$OUT/inno_updater.exe.sha256"
echo "✅ $OUT/inno_updater.exe ($(cat "$OUT/inno_updater.exe.sha256"))"
