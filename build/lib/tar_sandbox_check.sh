# ‏[TAR-01] قبل تشغيل محراب من أرشيف tar: هل يُفتح هنا بحاجزه؟ يُدرَج في نسخة الأرشيف من bin/mihrab وحدَها
# بعد سطر `ELECTRON=` (‏`stage_linux_tar` في build/package_assets.sh)، فحزمتا deb وrpm بلا هذا. والملفُّ التنفيذيّ
# ‏`mihrab` نفسُه لا يمرّ به: يُفتح منه مباشرةً فيطبع كروميوم رسالتَه هو (‏SUID sandbox helper).
#
# كروميوم يعزل المُصيِّرَ بمساحات أسماء المستخدم، فإن منعتها النواةُ لجأ إلى `chrome-sandbox`، ولا يقبله إلّا ملكًا
# لـroot ببتّ setuid. وما يُفكّ بحساب المستخدم لا يكون كذلك، فيخرج محرابٌ: و`cli.js` يفصله عن الطرفيّة
# بلا مخرَج، فلا يرى المستخدمُ شيئًا. فهنا وحدَه يُقال له لماذا وما يفعل.
#
# يقف ويخرج بـ1 حين تمنع النواةُ ولا يصلح المساعد (ولمنع AppArmor شرطٌ ثالث)، وإلّا مضى كما كان:
#   - النواةُ تمنع: ‏apparmor_restrict_unprivileged_userns=1 (أوبنتو 24.04)، أو unprivileged_userns_clone=0،
#     أو max_user_namespaces=0. والملفُّ الغائب لا يمنع.
#   - و`chrome-sandbox` لا يصلح: اختبارُ كروميوم (مالكُه root، وفيه بتُّ setuid، وينفّذه الآخرون)، وفوقه ألّا
#     يكون على نظام ملفّاتٍ بـnosuid (النواةُ تُسقط البتَّ هناك)، وبلا `findmnt` لا يُسأل عنه، ولا يكون في مسار المجلّد
#     مسافة [T152].
#   - ولمنع AppArmor وحدَه: لا ملفَّ AppArmor على محراب (ملفٌّ يحمله يسمح بالمساحات). يُسأل محرابٌ نفسُه عن ملفّه، فهو ما
#     ينفّذه النظامُ بملفّه لا هذه الصَّدَفة: ‏«unconfined» بلا ملفّ ⇐ يقف. وجوابٌ فارغ (‏AppArmor مطفأٌ فلا
#     يمنع شيئًا، أو لم يُقرأ) ⇐ يمضي: الشكُّ لا يحبس أحدًا.
# ولا يقف حيث لا يبدأ كروميوم أو لا حاجزَ أصلًا (كما في upstream ‏mainImpl.ts وcli.ts):
#   - ‏‎--no-sandbox‎ و‎--disable-chromium-sandbox‎، و‎"disable-chromium-sandbox": true‎ في argv.json.
#   - أوامرُ يقضيها cli.js بـnode وحده: ‏‎--help --version‎ وإدارةُ الامتدادات و‎tunnel serve-web agent‎ وغيرُها
#     كما في cli.ts (القائمةُ أدناه). وما يفتح نافذةً (ملفٌّ، ‎chat‎، ‎--status‎، ‎--new-window‎…) يُفحص.
#   - و‎MIHRAB_SKIP_SANDBOX_CHECK‎ غيرَ فارغ: مخرجٌ لمن أخطأ الفحصُ في حقّه.
# صَدَفةُ POSIX (‏dash): ‏bin/mihrab يبدأ بـ`#!/usr/bin/env sh`. والقراءةُ بـ`read` لا `cat`: بلا عمليّة، وملفٌّ غائب
# بلا رسالة.
_mihrab_is() { _mihrab_v=; { read -r _mihrab_v < "$1"; } 2>/dev/null; [ "$_mihrab_v" = "$2" ]; }
# ‏[T238] ومن شغّله بلا طرفيّة (من اختصار ‎.desktop‎ يشير إلى bin/mihrab، أو مديرِ ملفّاتٍ لا يفتح له طرفيّة)
# لا يرى stderr: فإشعارٌ على سطح المكتب إن وُجد notify-send. وفي الخلفيّة: إشعارٌ بلا خادم إشعاراتٍ قد ينتظر ناقلَ
# الجلسة، والخروجُ لا ينتظره. ومن طرفيّةٍ فالرسالةُ أمامه فلا إشعار، وبلا شاشةٍ (‏DISPLAY وWAYLAND_DISPLAY فارغان:
# سكربتٌ أو ‏ssh) لا يراه أحدٌ فلا إشعار.
# أمّا النقرُ المزدوج على bin/mihrab في «الملفّات» على أوبنتو فيفتحه نصًّا ولا يشغّله، والنقرُ على الملفّ mihrab
# نفسِه لا يمرّ بهذا الفحص: لهما «اقرأني.txt» في الأرشيف.
# والرابطُ في نصّ الإشعار يُقرأ وسومًا في GNOME: فلا ‎& < >‎ فيه، ويحرس ذلك test_tar_sandbox_check.py.
_mihrab_notify() {
	[ -t 2 ] && return 0
	[ -n "${DISPLAY-}${WAYLAND_DISPLAY-}" ] || return 0
	command -v notify-send >/dev/null 2>&1 || return 0
	# ‏[T925] ويحلّ محلَّ إشعارٍ سابقٍ لمحراب أو لأداة الإصلاح (رقمُه في مجلّد الجلسة): العاجلُ في GNOME يبقى ويحجب ما بعده.
	(
		_mihrab_body="السببُ والعلاجُ في صفحة التنزيل، أو شغّل bin/mihrab في الطرفيّة لترى الرسالةَ كاملة.
Mihrab cannot start from this folder: see the download page, or run bin/mihrab in a terminal for details.
@@download_page@@#first-run-linux"
		# ومجلّدُ الجلسة لصاحبه وحدَه: من شغّله بحسابٍ آخر وبقيت له بيئةُ الأوّل لا يقرأ فيه ولا يكتب.
		_mihrab_idf=/dev/null _mihrab_id=
		[ -O "${XDG_RUNTIME_DIR-}" ] && _mihrab_idf="$XDG_RUNTIME_DIR/mihrab-notify-id"
		[ -r "$_mihrab_idf" ] && read -r _mihrab_id < "$_mihrab_idf"
		case "$_mihrab_id" in *[!0-9]*) _mihrab_id= ;; esac
		set -- -u critical -a محراب "لا يُفتح محرابٌ من هذا المجلّد" "$_mihrab_body"
		if _mihrab_id="$(notify-send "$@" -p ${_mihrab_id:+-r "$_mihrab_id"})"; then
			printf '%s\n' "$_mihrab_id" > "$_mihrab_idf"
		else
			notify-send "$@"
			printf '' > "$_mihrab_idf" # رقمٌ رفضه لا يُعاد
		fi
	) >/dev/null 2>&1 &
}
# ‏[T151] و«Run as a Program» في «الملفّات» على أوبنتو 24.04 يفتح طرفيّةً تُغلق حين يخرج، فلا تُقرأ الرسالة: ينتظر ضغطةَ Enter حيث
# هو قائدُ جلسة الطرفيّة (الحقلُ السادس في stat)، أي فُتحت له وحدَه، لا حيث كُتب فيها الأمر.
_mihrab_stop() {
	_mihrab_notify
	if [ -t 0 ] && [ -t 2 ] && { read -r _ _ _ _ _ _mihrab_sid _ < "/proc/$$/stat"; } 2>/dev/null && [ "$_mihrab_sid" = "$$" ]; then
		printf '\n%s\n%s\n' "اضغط Enter لإغلاق النافذة." "Press Enter to close this window." >&2
		read -r _ || :
	fi
	[ -t 2 ] && printf '\033[?2501l' >&2
	exit 1
}
# ‏[T926] وفي الطرفيّة تُكسر الأسطرُ الطويلة عند المسافات بعرضها: الطرفيّةُ تكسرها في وسط الكلمة. والمسارُ والأمرُ (بإزاحة سطرين)
# كما هما ليُنسخا. والعرضُ بالحروف لا البايتات وبلا التشكيل، ولا يبدأ سطرٌ عربيٌّ بكلمةٍ لاتينيّة: ‏VTE يأخذ اتّجاهَه من أوّله.
_mihrab_say() {
	if [ -t 2 ] && command -v awk >/dev/null 2>&1; then
		_mihrab_w="$(stty size <&2 2>/dev/null)" _mihrab_w="${_mihrab_w#* }"
		case "$_mihrab_w" in '' | *[!0-9]* | [0-9] | 1[0-9]) _mihrab_w=80 ;; esac
		printf '%s\n' "$1" | LC_ALL=C awk -v w="$_mihrab_w" 'function lat(x, p) { p = match(x, /\330[\240-\277]|\331[\200-\212]/); return !p || substr(x, 1, p - 1) ~ /[A-Za-z]/ }
		/^(  .*)?$/ { print; next }
		{
			n = split($0, t, " "); s = 1; c = 0; ar = $0 ~ /\330[\240-\277]/
			for (i = 1; i <= n; i++) {
				x = t[i]; gsub(/\331[\213-\222]|\342\200[\216\217]/, "", x); gsub(/[\200-\277]/, "", x)
				if (i > s && c + 1 + length(x) > w) {
					b = i
					if (ar) { while (b > s + 1 && lat(t[b])) b--; if (lat(t[b])) b = i }
					for (l = t[s++]; s < b; s++) l = l " " t[s]
					print l; i = b - 1; c = 0
				} else c += length(x) + (i > s)
			}
			for (l = t[s++]; s <= n; s++) l = l " " t[s]
			print l
		}' >&2
	else
		printf '%s\n' "$1" >&2
	fi
}
_mihrab_check=
[ -z "${MIHRAB_SKIP_SANDBOX_CHECK-}" ] && _mihrab_check=1
case "${1-}" in tunnel | serve-web | agent) _mihrab_check= ;; esac
for _mihrab_arg in "$@"; do
	case "$_mihrab_arg" in
		--no-sandbox | --disable-chromium-sandbox | -h | --help | -v | --version | --list-extensions \
			| --install-extension | --install-extension=* | --uninstall-extension | --uninstall-extension=* \
			| --update-extensions | --locate-extension | --locate-extension=* | --locate-shell-integration-path \
			| --locate-shell-integration-path=* | --install-source | --install-source=* | --add-mcp | --add-mcp=* \
			| --telemetry) _mihrab_check= ;;
	esac
done
# ‏argv.json كما يجده upstream (‏bootstrap-node.ts): في ‎$VSCODE_PORTABLE‎ إن وُجد، وإلّا في مجلّد البيانات المحمول
# (‏`data/`) إن وُجد، وإلّا في ‎~/.mihrab‎ (‏dataFolderName). يُجمع نصًّا واحدًا بلا تعليقات ‎//‎ و‎/* */‎ وبلا
# مسافاتٍ وجدولةٍ وCR، فيُعرف المفتاحُ وقيمتُه في سطرٍ أو سطرين. وكلُّ تعليق ‎/*‎ يُغلقه أوّلُ ‎*/‎ بعده لا قبله، فكلُّ
# دورةٍ تُقصّر النصّ، وستَّ عشرةَ دورةً على الأكثر (وما بقي بعدها يُبقي الفحص). وأوّلُ 200 سطرٍ وحدَها (‏argv.json أقلُّ من ذلك بكثير): الجمعُ حرفًا حرفًا بطيءٌ في ملفٍّ ضخم.
# وما يفوته نادرٌ وفي جهة الفحص: ‎//‎ داخلَ نصٍّ أو داخلَ ‎/* */‎ يقطع سطرَه، فقد يقف من أطفأ الحاجز، وله
# ‎MIHRAB_SKIP_SANDBOX_CHECK‎. وفي الجهة الأخرى ما لا يكتبه أحد: المفتاحُ في كائنٍ داخليّ، أو مكرَّرًا آخرُه false
# (‏upstream يقرأ المستوى الأعلى، والأخيرُ يغلب).
_mihrab_argv="${HOME-}/.mihrab/argv.json"
[ -d "$VSCODE_PATH/data" ] && _mihrab_argv="$VSCODE_PATH/data/argv.json"
[ -n "${VSCODE_PORTABLE-}" ] && [ -e "$VSCODE_PORTABLE" ] && _mihrab_argv="$VSCODE_PORTABLE/argv.json"
if [ -n "$_mihrab_check" ] && [ -r "$_mihrab_argv" ]; then
	_mihrab_ws=" 	$(printf '\r')"
	_mihrab_json=
	_mihrab_n=0
	while [ "$_mihrab_n" -lt 200 ] && { IFS= read -r _mihrab_line || [ -n "$_mihrab_line" ]; }; do
		_mihrab_n=$((_mihrab_n + 1))
		_mihrab_line="${_mihrab_line%%//*}"
		while :; do
			case "$_mihrab_line" in
				*[$_mihrab_ws]*) _mihrab_line="${_mihrab_line%%[$_mihrab_ws]*}${_mihrab_line#*[$_mihrab_ws]}" ;;
				*) break ;;
			esac
		done
		_mihrab_json="$_mihrab_json$_mihrab_line"
	done < "$_mihrab_argv"
	_mihrab_n=0
	while [ "$_mihrab_n" -lt 16 ]; do
		_mihrab_n=$((_mihrab_n + 1))
		case "$_mihrab_json" in
			*'/*'*)
				_mihrab_rest="${_mihrab_json#*/\*}"
				case "$_mihrab_rest" in
					*'*/'*) _mihrab_json="${_mihrab_json%%/\**}${_mihrab_rest#*\*/}" ;;
					*) break ;;
				esac ;;
			*) break ;;
		esac
	done
	# وتعليقٌ بقي بعد الحدّ قد يحمل المفتاح: فلا يُسكت الفحص.
	case "$_mihrab_json" in
		*'/*'*'*/'*) ;;
		*'"disable-chromium-sandbox":true'*) _mihrab_check= ;;
	esac
fi
_mihrab_why=
if [ -n "$_mihrab_check" ]; then
	_mihrab_is /proc/sys/kernel/unprivileged_userns_clone 0 && _mihrab_why=kernel
	_mihrab_is /proc/sys/user/max_user_namespaces 0 && _mihrab_why=kernel
	[ -z "$_mihrab_why" ] && _mihrab_is /proc/sys/kernel/apparmor_restrict_unprivileged_userns 1 && _mihrab_why=apparmor
fi
if [ -n "$_mihrab_why" ]; then
	_mihrab_helper="$VSCODE_PATH/chrome-sandbox"
	_mihrab_ok=
	_mihrab_nosuid=
	_mihrab_space=
	# ‏المسارُ الحقيقيّ: ‏‎$VSCODE_PATH‎ ‎…/bin/..‎، وهو ما يُطبع ويُفحص.
	_mihrab_dir="$(cd "$VSCODE_PATH" 2>/dev/null && pwd -P)"
	# ‏`%u %a`: ‏«0 4755». بتُّ setuid في الخانة الأولى (4–7)، وتنفيذُ الآخرين في الأخيرة (فرديّة). وبلا setuid
	# ثلاثةُ أرقامٍ لا أربعة.
	case "$(stat -L -c '%u %a' "$_mihrab_helper" 2>/dev/null)" in
		"0 "[4567]??[1357]) [ -x "$_mihrab_helper" ] && _mihrab_ok=1 ;;
	esac
	if [ -n "$_mihrab_ok" ] && command -v findmnt >/dev/null 2>&1; then
		case ",$(findmnt -n -o OPTIONS -T "$_mihrab_helper" 2>/dev/null)," in *,nosuid,*) _mihrab_ok= _mihrab_nosuid=1 ;; esac
	fi
	# ‏[T152] وكروميوم يقطع أمرَ المساعد عند المسافة («failed to execvp»)، فلا ينفع مساعدٌ صالحٌ في مسارٍ هي فيه.
	if [ -n "$_mihrab_ok" ]; then
		case "$_mihrab_dir" in *' '*) _mihrab_ok= _mihrab_space=1 ;; esac
	fi
	if [ -z "$_mihrab_ok" ] && [ "$_mihrab_why" = apparmor ]; then
		# ‏«unconfined» بلا ملفّ، و«اسم (unconfined)» أو «اسم (enforce)» بملفّ يحمله محراب. ومع تكديس LSM
		# ‏‎/proc/self/attr/apparmor/current‎ هو ملفُّ AppArmor وحدَه، وإلّا ‎/proc/self/attr/current‎.
		case "$(ELECTRON_RUN_AS_NODE=1 "$ELECTRON" -e 'const f=require("fs");for(const p of["/proc/self/attr/apparmor/current","/proc/self/attr/current"]){try{process.stdout.write(f.readFileSync(p,"utf8"));break}catch(e){}}' 2>/dev/null)" in
			unconfined*) ;;
			*) _mihrab_ok=1 ;;
		esac
	fi
	if [ -z "$_mihrab_ok" ]; then
		# ‏[T925] ‏VTE (طرفيّةُ أوبنتو) يعرض السطرَ العربيَّ من اليسار فتتبدّل أجزاؤه حول الكلمة اللاتينيّة: ‎2501‎ يجعل اتّجاهَ كلّ سطرٍ
		# من نصّه (ويعيده `_mihrab_stop`)، وغيرُه من الطرفيّات يتجاهله.
		[ -t 2 ] && printf '\033[?2501h' >&2
		# بالعربيّة سطرين ثمّ بالإنجليزيّة سطرين (وبعدها أمرُ الأداة سطرًا حيث تصلح [T150، T152])، والرابطُ وحدَه آخرًا: طرفيّةٌ بلا اتّجاه تُفسد السطرَ المختلط.
		# والمساعدُ الصالحُ على قرصٍ بـnosuid عيبُه غيرُ عيب الأرشيف المفكوك بحسابك، فله سببُه، ولا يُقال فيه إنّ
		# نقلَ المجلّد لا يكفي: علاجُه قرصٌ بلا nosuid.
		if [ -n "$_mihrab_nosuid" ]; then
			_mihrab_say "لا يُفتح محرابٌ من هذا المجلّد، والأرشيفُ سليم: chrome-sandbox فيه ملكٌ للمدير (root) كما يلزم، لكنّ القرصَ الذي هو عليه مركَّبٌ بخيار nosuid فيتجاهل النظامُ بتَّ setuid فيه."
			_mihrab_say "فُكَّ الأرشيفَ في /opt (أو على قرصٍ آخر بلا nosuid) بصلاحيّة المدير بالأمر في صفحة التنزيل، أو ثبّت حزمةَ deb أو rpm. والرابطُ في آخر الرسالة."
			_mihrab_say "Mihrab cannot start from this folder (the archive is fine): its chrome-sandbox is owned by root with the setuid bit as required, but the filesystem it is on is mounted nosuid, so the bit is ignored."
			_mihrab_say "Extract the archive into /opt (or onto another disk without nosuid) as root with the command on the download page, or install the deb or rpm:"
			_mihrab_say "@@download_page@@#first-run-linux"
			_mihrab_stop
		fi
		# ‏[T150، T152] وعلاجٌ ثالثٌ في المجلّد نفسِه: ‏mihrab-sandbox-fix يكتب لمحراب هنا ملفَّ AppArmor، أو نسخةَ المساعد
		# للمدير حيث تمنع النواةُ نفسُها. ولا يُذكر حيث يرفض: مجلّدٌ يكتب فيه كلُّ أحد، ومسافةٌ مع منع النواة (ويُقال ذلك).
		_mihrab_fix="$_mihrab_dir/mihrab-sandbox-fix"
		_mihrab_no_ar= _mihrab_no_en=:
		case "$_mihrab_dir/" in /tmp/* | /var/tmp/* | /dev/shm/*) _mihrab_fix= ;; esac
		case "$_mihrab_why:$_mihrab_dir" in
			kernel:*' '*)
				[ -z "$_mihrab_fix" ] || {
					_mihrab_no_ar=" وأداةُ الإصلاح mihrab-sandbox-fix لا تنفع هنا: في مسار المجلّد مسافة، فانقله إلى مسارٍ بلا مسافات إن أردتَها."
					_mihrab_no_en=". The fix tool, mihrab-sandbox-fix, does not help here because the folder's path has a space; to use it, move the folder to a path without spaces:"
				}
				_mihrab_fix= ;;
		esac
		if [ -n "$_mihrab_space" ]; then
			_mihrab_say "لا يُفتح محرابٌ من هذا المجلّد، والأرشيفُ سليم: في مساره مسافة، ولا يعمل chrome-sandbox من مسارٍ فيه مسافة."
			_mihrab_en="Mihrab cannot start from this folder (the archive is fine): its path has a space, and chrome-sandbox does not work from such a path."
			if [ -L "$_mihrab_helper" ] && [ "$_mihrab_why" = kernel ]; then
				# وضعته الأداةُ ثمّ نُقل المجلّد: النسخةُ لمساره القديم.
				_mihrab_say "أعِد المجلّدَ إلى مسارٍ بلا مسافات، ثمّ شغّل فيه أداةَ الإصلاح mihrab-sandbox-fix. والرابطُ في آخر الرسالة."
				_mihrab_say "$_mihrab_en"
				_mihrab_say "Move the folder back to a path without spaces, then run the fix tool, mihrab-sandbox-fix, there. Details:"
			elif [ -n "$_mihrab_fix" ]; then
				_mihrab_say "أبقِه مكانَه بأداة الإصلاح بالأمر أدناه، أو فُكَّ الأرشيفَ في /opt بالأمر في صفحة التنزيل، أو ثبّت حزمةَ deb أو rpm. والرابطُ في آخر الرسالة."
				_mihrab_say "$_mihrab_en"
				_mihrab_say "Extract the archive into /opt with the command on the download page, or install the deb or rpm, or keep it where it is by running the fix tool below:"
				_mihrab_say "  \"$_mihrab_fix\""
			else
				_mihrab_say "انقله بصلاحيّة المدير إلى مسارٍ بلا مسافات، أو فُكَّ الأرشيفَ في /opt بالأمر في صفحة التنزيل، أو ثبّت حزمةَ deb أو rpm. والرابطُ في آخر الرسالة."
				_mihrab_say "$_mihrab_en"
				_mihrab_say "Move it as root to a path without spaces, or extract the archive into /opt with the command on the download page, or install the deb or rpm:"
			fi
			_mihrab_say "@@download_page@@#first-run-linux"
			_mihrab_stop
		fi
		if [ "$_mihrab_why" = apparmor ]; then
			_mihrab_say "لا يُفتح محرابٌ من مجلّدٍ فككتَه بحسابك، والأرشيفُ سليم: أوبنتو 24.04 يمنع وسيلةَ الحماية التي يعتمد عليها، وبديلُها chrome-sandbox لا يعمل إلّا إذا ملكه المدير (root)."
		else
			_mihrab_say "لا يُفتح محرابٌ من مجلّدٍ فككتَه بحسابك، والأرشيفُ سليم: نظامُك يمنع وسيلةَ الحماية التي يعتمد عليها، وبديلُها chrome-sandbox لا يعمل إلّا إذا ملكه المدير (root)."
		fi
		if [ "$_mihrab_why" = apparmor ]; then
			_mihrab_en="Ubuntu 24.04 blocks"
		else
			_mihrab_en="this system blocks"
		fi
		_mihrab_say_en() { _mihrab_say "Mihrab cannot start from a folder you extracted yourself (the archive is fine): $_mihrab_en the sandbox it relies on, and its fallback, chrome-sandbox, works only when owned by root with the setuid bit."; }
		if [ -n "$_mihrab_fix" ]; then
			# والأمرُ سطرًا وحدَه بمساره كاملًا بين علامتَي تنصيص: في سطرٍ عربيٍّ يقلبه اتّجاهُ الطرفيّة (‎x/.‎)، ومن شغّل
			# bin/mihrab من مجلّدٍ آخر لا يعرف أين «هنا».
			_mihrab_say "فُكَّ الأرشيفَ في /opt بصلاحيّة المدير بالأمر في صفحة التنزيل (نقلُ هذا المجلّد لا يكفي)، أو ثبّت حزمةَ deb أو rpm، أو أبقِه مكانَه بأداة الإصلاح بالأمر أدناه. والرابطُ في آخر الرسالة."
			_mihrab_say_en
			_mihrab_say "Extract the archive into /opt as root with the command on the download page (moving this folder is not enough), or install the deb or rpm, or keep it where it is by running the fix tool below:"
			_mihrab_say "  \"$_mihrab_fix\""
		else
			_mihrab_say "فُكَّ الأرشيفَ في /opt بصلاحيّة المدير بالأمر في صفحة التنزيل (نقلُ هذا المجلّد لا يكفي)، أو ثبّت حزمةَ deb أو rpm.$_mihrab_no_ar والرابطُ في آخر الرسالة."
			_mihrab_say_en
			_mihrab_say "Extract the archive into /opt as root with the command on the download page (moving this folder is not enough), or install the deb or rpm$_mihrab_no_en"
		fi
		_mihrab_say "@@download_page@@#first-run-linux"
		_mihrab_stop
	fi
fi
