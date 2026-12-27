#!/usr/bin/env bash
# مُشغِّلُ ما يمنعه أندرويد (android/native/exec.c) [T347]: يُصرَّف بمصرِّف لينكس، ومجلّداتُ أندرويد مجلّداتٌ مؤقّتة، ومكانَ مُحمِّل
# النظام برنامجٌ يقول ما طُلب منه. فيُعرف ما سُلِّم له وما شُغِّل كما هو. وتشغيلُه على أندرويد نفسِه في tests/android/smoke.mjs.
#
#   bash tests/android/exec.test.sh        خرج 0 = نجح · 1 = فشل. وعلى غير لينكس يُتخطّى.
set -uo pipefail
[[ "$(uname -s)" == Linux ]] || { echo "  ⏭️  مُشغِّلُ أندرويد: يُقاس على لينكس"; exit 0; }
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
until [[ -f "$ROOT/upstream.json" ]]; do [[ "$ROOT" != / ]] || { echo "upstream.json غير موجود فوق ${BASH_SOURCE[0]}" >&2; exit 2; }; ROOT="$(dirname "$ROOT")"; done
T="$(realpath "$(mktemp -d)")"; trap 'rm -rf "$T"' EXIT
mkdir -p "$T"/{data/home/بيت,data/app,data/usr/bin,system}
bad=0
is() { if [[ "$2" == "$3" ]]; then echo "  ✅ $1"; else echo "  ❌ $1 — جاء «$2» والمنتظر «$3»"; bad=1; fi; }

printf '#include <stdio.h>\nint main(int n, char **v) { printf("linker"); for (int i = 1; i < n; i++) printf("|%%s", v[i]); puts(""); }\n' > "$T/l.c"
printf '#include <stdio.h>\n#include <string.h>\nint main(int n, char **v) { char *s = strrchr(v[0], 47); printf("%%s", s ? s + 1 : v[0]); for (int i = 1; i < n; i++) printf("|%%s", v[i]); puts(""); }\n' > "$T/p.c"
cc -o "$T/system/linker" "$T/l.c" && cc -o "$T/data/app/prog" "$T/p.c" \
  && cc -shared -fPIC -Wall -Werror -D_GNU_SOURCE "-DLINKER=\"$T/system/linker\"" "-DDATA=\"$T/data/\"" "-DPACKAGE=\"$T/data/app/\"" "-DSYSTEM=\"$T/system/\"" \
       -o "$T/x.so" "$ROOT/android/native/exec.c" -ldl || { echo "  ❌ لم يُصرَّف"; exit 1; }

cd "$T/data/home/بيت"
cp "$T/data/app/prog" own
ln -s "$T/data/app/prog" "$T/data/usr/bin/tool"; cp "$T/data/app/prog" "$T/system/env"
ln -s "$T/data/app/prog" "$T/data/usr/bin/own"
script() { printf '%b' "$2" > "$1"; chmod +x "$1"; }
script hook "#!$T/data/usr/bin/tool\nx\n"
script flags "#!$T/data/usr/bin/tool -a  b c \r\nx\n"
script env1 '#!/usr/bin/mihrab-none/env -S x\n'
script termux '#!/data/data/com.termux/files/usr/bin/tool\n'
script elsewhere '#!/opt/none/tool\n'
script none 'echo x\n'
script loop "#!$PWD/loop\n"
printf '#!%s\n' "$T/data/usr/bin/tool" > notx
script short "#!$T/data/usr/bin/tool"
mkdir -p folder/own
sh="$(command -v bash)"
# كلُّ تشغيلٍ من bash محمَّلٍ فيها: تتفرّع ثمّ تنفّذ، كما يفعل Node وGit.
go() { env MIHRAB_USR="$T/data/usr" LD_PRELOAD="$T/x.so" "$sh" -c "$1; :" 2>/dev/null; }
code() { go "$1" > /dev/null; go "$1 >/dev/null; echo \$?" | tail -1; }

is "برنامجُ الحزمة يُشغَّل كما هو، ولو برابطٍ إليه"       "$(go "$T/data/usr/bin/tool 1 '2 3'")"  "tool|1|2 3"
is "وبرنامجٌ في مجلّد المشروع يُسلَّم للمُحمِّل بمساره الكامل" "$(go "./own 1 '2 3'")"                 "linker|$PWD/./own|1|2 3"
is "والسكربتُ يُسلَّم لمُفسِّره، ومعه مسارُه ووسائطُه"      "$(go "./hook 1 '2 3'")"                "tool|./hook|1|2 3"
is "ووسيطُ السطر الأوّل واحدٌ مهما كثرت كلماتُه"          "$(go "./flags 1")"                     "tool|-a  b c|./flags|1"
is "وما ليس في مكانه من ‎/usr‎ يُوجد باسمه"              "$(go "./env1 1")"                      "env|-S x|./env1|1"
is "وكذلك مُفسِّرٌ بمسار Termux"                         "$(go "./termux 1")"                    "tool|./termux|1"
is "ولا يُبحث عن غيرهما: المفقودُ مفقود"                 "$(code "$(command -v env) ./elsewhere")" "127" # من env: رمزُ bash يختلف بإصداره (126 في 5.3)
is "وسكربتٌ بلا سطرٍ أوّل تتولّاه الصدفة"                "$(go ./none)"                          "x"
is "وما لا إذنَ بتشغيله لا يُشغَّل"                       "$(code ./notx)"                        "126"
is "وسكربتٌ مُفسِّرُه نفسُه لا يدور إلى الأبد"            "$(code ./loop)"                        "126"
is "وبالاسم من PATH، ومجلّدٌ ناقصٌ فيه لا يُبدَّل بغيره"    "$(go "PATH=$PWD/none:/usr/none:$PWD:$T/data/usr/bin; $(command -v env) own 1")" "linker|$PWD/own|1"
is "ومجلّدٌ في PATH باسم البرنامج يُتخطّى"               "$(go "PATH=$PWD/folder:$PWD; $(command -v env) own 1")" "linker|$PWD/own|1"
is "وسكربتٌ بلا سطرٍ أوّل يشغّله برنامجٌ غيرُ الصدفة"      "$(go "$(command -v env) ./none")"      "x"
is "وسكربتٌ كلُّه سطرٌ واحدٌ بلا آخر"                     "$(go "./short 1")"                     "tool|./short|1"
# VS Code يحذف LD_PRELOAD من بيئة ما يشغّله.
is "ويبقى محمَّلًا وإن حذفه الأب"                         "$(go "env -u LD_PRELOAD $sh -c './own; :'")" "linker|$PWD/./own"
is "وبلا MIHRAB_USR لا يضيف نفسَه"                       "$(env LD_PRELOAD="$T/x.so" "$sh" -c 'env -u LD_PRELOAD env; :' | grep -c LD_PRELOAD)" "0"
exit $bad
