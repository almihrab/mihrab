#!/bin/sh
# ‏[T150] ‏`mihrab-sandbox-fix` في مجلّد أرشيف tar: يُفتح محرابٌ حيث فُكّ الأرشيفُ بحسابك على أوبنتو 24.04، بلا نقلٍ إلى /opt.
# ‏(‏`fix_linux_tar` في build/package_assets.sh يضعه في نسخة الأرشيف وحدَها، فحزمتا deb وrpm بلا هذا.)
#
# أوبنتو 24.04 يمنع مساحات أسماء المستخدم عن كلّ برنامجٍ لا ملفَّ AppArmor له يسمح بها
# ‏(‏kernel.apparmor_restrict_unprivileged_userns=1)، فيلجأ كروميوم إلى `chrome-sandbox` ولا يقبله إلّا ملكًا لـroot.
# وهذه الأداةُ تكتب لمحراب في هذا المجلّد ملفًّا باسم مساره يسمح بها، كما يكتب أوبنتو لمتصفّحاته وكما يوصي كروميوم
# في وثيقته ‎apparmor-userns-restrictions‎. فيعمل حاجزُ كروميوم الأوّل، ولا يُمسّ `chrome-sandbox`.
#
# الثمنُ مُعلَنٌ للمستخدم: الإذنُ لمسارٍ في مجلّدٍ يكتب فيه هو، فما وُضع في ذلك المسار نال المساحاتِ كذلك، وما يشغّله
# محرابٌ يرثه (‏flags=(unconfined): طرفيّتُه نالت ‎unshare -Ur‎ في استطلاع T150). وهو ما كان لكلّ برنامجٍ على أوبنتو
# 22.04، ولا صلاحيّةَ مديرٍ فيه. والفكُّ في /opt أو حزمةُ deb أوّلًا، وهذه بعدهما.
#
# ‏[T152] وحيث تمنع النواةُ نفسُها المساحاتِ (‏unprivileged_userns_clone=0 أو max_user_namespaces=0) لا ملفَّ يسمح، فتضع نسخةً
# من `chrome-sandbox` لـroot ببتّ setuid في ‎/usr/local/lib/mihrab/<بصمة المسار>/‎، وتجعل الذي في مجلّد محراب رابطًا إليها.
# والرابطُ لا ‎CHROME_DEVEL_SANDBOX‎: كروميوم لا يقرؤه وبجانب البرنامج `chrome-sandbox` (‏setuid_sandbox_host.cc، وقيس).
# ولا يُعطى بتُّ setuid إلّا لما بصمتُه بصمةُ مساعد هذا الأرشيف (‏`fix_linux_tar` يكتبها في ‎_fix_helper‎)، وتُحسب على النسخة
# بعد أن صارت في مجلّدٍ لا يكتب فيه إلّا root، لا على ما في مجلّد المستخدم. وتحمي من ملفٍّ تالفٍ أو مبدَّل، لا ممّن يملك
# حسابَك: له أن يبدّل الأداةَ نفسَها قبل أن تكتب كلمةَ المرور. ومسارٌ فيه مسافة يُرفض هنا وحدَه: كروميوم يقطع
# أمرَ المساعد عندها (قيس: «failed to execvp»). وفكُّ إصدارٍ أحدث يضع ملفًّا مكانَ الرابط، فتُشغَّل ثانيةً.
#
# ولا يكتب المديرُ في مجلّد محراب ولا يحذف منه إلّا إن كان هو وما فوقه للمدير وحدَه: صاحبُ المجلّد يضع مكانَ ما يُكتب رابطًا
# إلى ملفٍّ للنظام. فالرابطُ يضعه حسابُك ويزيله.
#
# ‏[T151] ومن شغّلها بلا طرفيّة (مديرُ ملفّاتٍ يشغّل البرنامجَ بلا نافذة، أو اختصار) تأتيه نافذةُ كلمة المرور من polkit بـpkexec،
# وما تقوله إشعارًا بـnotify-send. وفي الطرفيّة ‏sudo كما هو، إلّا حيث لا sudo. و«الملفّات» في أوبنتو 24.04 تفتح لـ«Run as a
# Program» طرفيّةً تُغلق حين تنتهي الأداة، فتنتظر الأداةُ فيها ضغطةَ Enter.
#
# والاستعمالُ في `usage` أدناه (‏‎--help‎): الأمرُ وحدَه في سطره ثمّ العربيّةُ ثمّ الإنجليزيّة، فلا يقلبه اتّجاهُ الطرفيّة.
#
# وما يجري بصلاحيّة المدير (‏‎--apply‎ و‎--apply-helper‎ و‎--remove-root‎ بعد sudo أو pkexec) لا يقرأ من البيئة شيئًا ولا ينفّذ شيئًا من مجلّد محراب:
# يعيد فحصَ المسار، ويكتب النصَّ في ملفٍّ مؤقّتٍ يفحصه `apparmor_parser` قبل أن يُنسخ إلى ‎/etc/apparmor.d‎.
# ويكتب أو يحذف ملفًّا عليه رأسُه هو وحدَه (‏‎# mihrab-sandbox-fix target:‎)، لا ملفًّا كتبه غيرُه بالاسم نفسِه.
# صَدَفةُ POSIX (‏dash)، ويقيسها tests/static/test_tar_sandbox_fix.py.
# و‎MIHRAB_FIX_TEST_ROOT‎ للاختبار وحدَه: يضع ‎/etc/apparmor.d‎ و‎/usr/local/lib‎ تحته ويُبقي PATH (فيه البدائلُ المزيّفة). و‏sudo يمسح البيئةَ
# ‏(‏env_reset) وكذلك pkexec، فلا يبلغ المديرَ منه شيء.
set -u
_fix_dir=/etc/apparmor.d
_fix_lib=/usr/local/lib/mihrab
_fix_head='# mihrab-sandbox-fix target: '
_fix_helper='{{helper_sha}}'
if [ -n "${MIHRAB_FIX_TEST_ROOT-}" ]; then
	_fix_dir="$MIHRAB_FIX_TEST_ROOT/etc/apparmor.d"
	_fix_lib="$MIHRAB_FIX_TEST_ROOT/usr/local/lib/mihrab"
else
	PATH=/usr/sbin:/usr/bin:/sbin:/bin
	export PATH
fi
LC_ALL=C.UTF-8
export LC_ALL

# السطورُ إلى stderr كما هي: العربيّةُ ثمّ الإنجليزيّة، والمسارُ أو الأمرُ في سطرٍ وحدَه بإزاحة سطرين (‏VTE على أوبنتو
# يقلب السطرَ المختلط، فيصير ‎./x‎ ‎x/.‎).
_fix_nl='
'
# ‏[T926] وفي الطرفيّة تُكسر الأسطرُ الطويلة عند المسافات بعرضها: الطرفيّةُ تكسرها في وسط الكلمة. والمسارُ والأمرُ (بإزاحة سطرين)
# كما هما ليُنسخا. والعرضُ بالحروف لا البايتات وبلا التشكيل، ولا يبدأ سطرٌ عربيٌّ بكلمةٍ لاتينيّة: ‏VTE يأخذ اتّجاهَه من أوّله.
say_tty() {
	if [ -t 2 ] && command -v awk >/dev/null 2>&1; then
		_w="$(stty size <&2 2>/dev/null)" _w="${_w#* }"
		case "$_w" in '' | *[!0-9]* | [0-9] | 1[0-9]) _w=80 ;; esac
		printf '%s\n' "$@" | LC_ALL=C awk -v w="$_w" 'function lat(x, p) { p = match(x, /\330[\240-\277]|\331[\200-\212]/); return !p || substr(x, 1, p - 1) ~ /[A-Za-z]/ }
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
		printf '%s\n' "$@" >&2
	fi
}
say() { say_tty "$@"; _fix_said="${_fix_said:+$_fix_said$_fix_nl}$(printf '%s\n' "$@")"; }
die() { say "$@"; exit 1; }

# ومن قُطع (‏Ctrl+C، إغلاقُ النافذة) يخرج من بابه: ‏dash لا ينفّذ EXIT عند الإشارة، فتبقى بقايا.
trap 'exit 130' INT
trap 'exit 143' TERM HUP

# ‏[T151] سطحُ مكتبٍ بلا طرفيّة: لا يُرى stderr ولا يسأل sudo عن كلمة المرور. و‏‎/dev/tty‎ لا ‎[ -t 0 ]‎: مدخلٌ محوَّلٌ في
# الطرفيّة (‏‎</dev/null‎) يبقى فيه sudo قادرًا على السؤال. وبعد pkexec لا DISPLAY، فلا يُشعِر المديرُ أحدًا.
_fix_said=
_fix_gui=
[ -n "${DISPLAY-}${WAYLAND_DISPLAY-}" ] && ! ( : > /dev/tty ) 2>/dev/null && _fix_gui=1
# النصُّ يُقرأ وسومًا في GNOME، وفي المسار قد يكون ‎& < >‎. وفي الخلفيّة: إشعارٌ بلا خادمٍ قد ينتظر.
# ‏[T925] والعاجلُ في GNOME يبقى حتى يُغلق ويحجب ما بعده: فيحلّ كلُّ إشعارٍ محلَّ سابقه، ورقمُه في مجلّد الجلسة (ومنه إشعارُ
# bin/mihrab أيضًا). وnotify-send أقدمُ من ‎-p‎ يرفضه، فيُشعَر كما كان.
_fix_note=
notify() {
	[ -n "$_fix_gui" ] && command -v notify-send >/dev/null 2>&1 || return 0
	(
		# سابقُه في الخلفيّة أيضًا: يُنتظر رقمُه، ثانيتين على الأكثر.
		_i=0
		while [ -n "$_fix_note" ] && kill -0 "$_fix_note" && [ $_i -lt 20 ]; do _i=$((_i + 1)); sleep 0.1; done
		_body="$(printf '%s' "${2#"$_fix_nl"}" | sed 's/&/\&amp;/g; s/</\&lt;/g; s/>/\&gt;/g')"
		# ومجلّدُ الجلسة لصاحبه وحدَه: من شغّلها بحسابٍ آخر وبقيت له بيئةُ الأوّل لا يقرأ فيه ولا يكتب.
		_idf=/dev/null _id=
		[ -O "${XDG_RUNTIME_DIR-}" ] && _idf="$XDG_RUNTIME_DIR/mihrab-notify-id"
		[ -r "$_idf" ] && read -r _id < "$_idf"
		case "$_id" in *[!0-9]*) _id= ;; esac
		if _id="$(notify-send -u critical -a محراب "$1" "$_body" -p ${_id:+-r "$_id"})"; then
			printf '%s\n' "$_id" > "$_idf"
		else
			notify-send -u critical -a محراب "$1" "$_body"
			printf '' > "$_idf" # رقمٌ رفضه لا يُعاد
		fi
	) >/dev/null 2>&1 &
	_fix_note=$!
}
# ‏[T925] ‏VTE (طرفيّةُ أوبنتو) يعرض السطرَ العربيَّ من اليسار فتتبدّل أجزاؤه حول الكلمة اللاتينيّة: ‎2501‎ يجعل اتّجاهَ كلّ سطرٍ من نصّه،
# وغيرُه من الطرفيّات يتجاهله. ولا يفعله ما يجري بصلاحيّة المدير تحت الأداة، فهي تضعه وتعيده.
_fix_bidi=
case "${1-}" in --apply | --apply-helper | --remove-root) ;; *) [ -t 2 ] && _fix_bidi=1 && printf '\033[?2501h' >&2 ;; esac
bidi_off() { [ -z "$_fix_bidi" ] || printf '\033[?2501l' >&2; }
# طرفيّةٌ فُتحت لهذه الأداة وحدَها (هي قائدةُ جلستها: الحقلُ السادس في stat) تُغلق حين تخرج، فلا تُقرأ النتيجة.
_fix_wait=
pause() {
	[ -n "$_fix_wait" ] && [ -t 0 ] && { read -r _ _ _ _ _ _sid _ < "/proc/$$/stat"; } 2>/dev/null && [ "$_sid" = "$$" ] || return 0
	printf '\n%s\n%s\n' "اضغط Enter لإغلاق النافذة." "Press Enter to close this window." >&2
	read -r _ || :
}
_new=
finish() {
	# ‏‎--remove‎ قُطع أو فشل: النسخةُ العاديّة تُحذف والرابطُ باقٍ، إلّا إن حُذف ما يشير إليه فتحلّ محلَّه.
	[ -z "$_new" ] || if [ -e "$_l" ]; then rm -f -- "$_new"; else mv -fT -- "$_new" "$_l"; fi
	case "$1" in
		0) ;;
		130 | 143) return ;;
		*) notify "لم تُكمل أداةُ محراب عملَها" "$_fix_said" ;;
	esac
	pause
}
trap 'finish $?; bidi_off' EXIT

# بمسارها الحقيقيّ لا ‎$0‎: ما وافق عليه المستخدمُ هو ما يُشغَّل. ‏[T926] وبلا مسارِ محرابٍ حين يكون بجانبها: نافذةُ polkit تعرض أوّلَ
# الأمر وآخرَه وحدَهما، فكان آخرُه ‎…/mihrab‎ كأنّ محرابًا هو الذي يُشغَّل بالمدير. فيعرفه المديرُ من مسار الأداة نفسِها.
_fix_cancelled=
elevate() {
	_me="$(readlink -f -- "$0")" || return 1
	if command -v pkexec >/dev/null 2>&1 && { [ -n "$_fix_gui" ] || ! command -v sudo >/dev/null 2>&1; }; then
		pkexec "$_me" "$@"
		_rc=$?
		# ‏126: أُغلقت النافذةُ بلا كلمة مرور.
		[ "$_rc" != 126 ] || _fix_cancelled=1
		return "$_rc"
	else
		sudo -- "$_me" "$@"
	fi
}

usage() {
	cat <<'EOF_USAGE'
  ./mihrab-sandbox-fix
يسمح لمحراب في مجلّد هذه الأداة بوسيلة الحماية التي يعتمد عليها، فيُفتح هناك،
ويضعه في قائمة التطبيقات (يطلب كلمةَ مرور حسابك).
Lets Mihrab in this tool's folder use the sandbox it relies on, so it opens
there, and adds it to your applications menu (asks for your password).

  ./mihrab-sandbox-fix --remove
  ./mihrab-sandbox-fix --remove "/المسار/إلى/mihrab"
يزيل إذنَ هذا المجلّد ومدخلَه في القائمة، أو إذنَ مسارٍ آخر ومدخلَه ولو حُذف
مجلّدُه (والمسارُ بين علامتَي تنصيص).
Removes the permission and menu entry of this folder, or of another path even
if its folder is gone (quote the path).

  ./mihrab-sandbox-fix --list
يعرض المساراتِ التي لها إذن، ويعلّم ما غاب.
Lists the paths that have a permission, and marks the missing ones.
EOF_USAGE
}

# ‏`mihrab` في مجلّد هذه الأداة، بمساره الحقيقيّ: AppArmor يطابق المسارَ بعد الروابط.
here_target() {
	_self="$(readlink -f -- "$0")" || return 1
	printf '%s/mihrab\n' "${_self%/*}"
}

# المسارُ نصٌّ بين علامتَي تنصيصٍ في ملفّ AppArmor: ‏‎" \‎ تُنهيه أو تهرّبه، و‎* ? [ ] { } ^‎ أنماطٌ تطابق غيرَه،
# و‎@‎ يبدأ متغيّرًا (‎@{HOME}‎)، والتحكّمُ يقطع السطر. فلا يُقبل إلّا مسارٌ مطلقٌ بلا شيءٍ من هذا وبترميز UTF-8 سليم،
# والحروفُ العربيّة والمسافاتُ مقبولة. ولا تحت مجلّدات النظام: ما هناك يملكه المدير، فلا يُحتاج إلى هذا أصلًا.
path_ok() {
	case "$1" in
		/*) ;;
		*) say "المسارُ ليس مطلقًا:" "The path is not absolute:" "  $1"; return 1 ;;
	esac
	case "$1" in
		*'"'* | *\\* | *'*'* | *'?'* | *'['* | *']'* | *'{'* | *'}'* | *'^'* | *'@'*)
			say "في المسار حرفٌ لا تقبله هذه الأداة، من هذه:" '  " \ * ? [ ] { } ^ @' \
				"فانقل المجلّدَ إلى مسارٍ بلا هذه الحروف، أو فُكَّ الأرشيفَ في /opt بالأمر في صفحة التنزيل." \
				"The path has a character this tool cannot take (one of those above): move the folder to a path without them, or extract the archive into /opt with the command on the download page." "  $1"
			return 1 ;;
	esac
	# والسطرُ الجديد أوّلًا وبنفسه: ‏grep يقسم ما يقرؤه عنده، فلا يراه ‎[[:cntrl:]]‎، و‎-x‎ يكفيه سطرٌ واحدٌ يطابق
	# (فيمرّ بايتٌ لا يُقرأ قبل السطر). ومسارٌ بسطرٍ جديدٍ يكتب أسطرًا في ملفٍّ يحمّله المدير.
	case "$1" in
		*"$_fix_nl"*) _cntrl=1 ;;
		*) _cntrl= ; printf '%s' "$1" | LC_ALL=C grep -q '[[:cntrl:]]' && _cntrl=1 ;;
	esac
	if [ -n "$_cntrl" ]; then
		say "في المسار حرفُ تحكّم: انقل المجلّد إلى مسارٍ بلا سطرٍ جديدٍ ولا جدولة." \
			"The path has a control character: move the folder to a path without newlines or tabs."
		return 1
	fi
	# ونقطةُ grep بلغة UTF-8 لا تطابق بايتًا لا يُقرأ حرفًا، فمسارٌ (سطرٌ واحدٌ هنا) لا يطابقه كلُّه ليس UTF-8 سليمًا
	# ‏(بلا iconv). وبلا لغة C.UTF-8 يقرأ grep البايتات فيمرّ كلُّ شيء: فيُسأل أوّلًا هل يرى «é» حرفًا واحدًا.
	if ! printf '\303\251\n' | LC_ALL=C.UTF-8 grep -qx '.'; then
		say "لا يُفحص ترميزُ المسار هنا: لغةُ C.UTF-8 غائبة." "The path encoding cannot be checked here: the C.UTF-8 locale is missing."
		return 1
	fi
	if ! printf '%s\n' "$1" | LC_ALL=C.UTF-8 grep -qax '.*'; then
		say "المسارُ ليس بترميز UTF-8 سليم." "The path is not valid UTF-8."
		return 1
	fi
	case "$1" in
		/usr/* | /bin/* | /sbin/* | /lib/* | /lib32/* | /lib64/* | /libx32/* | /snap/* | /proc/* | /sys/* | /dev/* | /etc/* | /boot/*)
			say "محرابٌ هنا في مجلّدٍ للنظام: لا يحتاج إلى هذه الأداة." "Mihrab here is in a system folder: it does not need this tool." "  $1"
			return 1 ;;
	esac
}

not_mihrab() {
	say "لا يبدو هذا مجلّدَ محراب: شغّل الأداةَ من المجلّد الذي فككتَ فيه الأرشيف. $2" \
		"This does not look like a Mihrab folder: run the tool from the folder you extracted the archive into. $3" "  ${1%/*}"
}

# محرابٌ حقًّا: ملفٌّ عاديٌّ تنفيذيّ (‏ELF)، وبجانبه resources/app/product.json باسم تطبيقه.
is_mihrab() {
	[ -f "$1" ] && [ ! -L "$1" ] && [ -x "$1" ] \
		|| { not_mihrab "$1" "لا ملفَّ mihrab تنفيذيًّا فيه." "There is no executable mihrab file in it."; return 1; }
	[ "$(head -c 4 -- "$1" | od -An -c | tr -d ' ')" = '177ELF' ] \
		|| { not_mihrab "$1" "الملفُّ mihrab فيه ليس برنامجًا (ELF)." "Its mihrab file is not a program (ELF)."; return 1; }
	_pj="${1%/*}/resources/app/product.json"
	[ -f "$_pj" ] && [ ! -L "$_pj" ] && grep -q '"applicationName": *"mihrab"' "$_pj" 2>/dev/null \
		|| { not_mihrab "$1" "لا resources/app/product.json لمحراب فيه." "There is no Mihrab resources/app/product.json in it."; return 1; }
}

# لا يكتب في الملفّ ولا في مجلّدٍ فوقه أحدٌ غيرُ مالكه والمدير: وإلّا وضع غيرُه مكانَ محراب ما شاء فنال الإذن، أو بدّل
# الأداةَ بين تشغيلك وsudo. فـ‎/tmp‎ و‎/var/tmp‎ (يكتب فيهما كلُّ أحد) مرفوضان، والإذنُ يبقى بعد حذفهما. والمجلّدُ الشخصيّ
# يصلح. ‏‎%a‎ ثُمانيٌّ: ‏‎002‎ كتابةُ الآخرين فمرفوضة، و‎020‎ كتابةُ المجموعة فتُقبل إن كانت المجموعةُ خاصّةً بالمالك.
# كتابةُ المجموعة الخاصّة: أوبنتو يعطي كلَّ حسابٍ مجموعةً باسمه (‏USERGROUPS_ENAB) و‏umask ‏002، فمجلّداتُه ‎775‎ ولا يكتب
# فيها غيرُه. وتكون خاصّةً إن كان اسمُها اسمَه، وهي مجموعتُه الأولى، ولا عضوَ فيها، ولا حسابَ غيرُه مجموعتُه الأولى هي.
# وفي المجلّد ذي ACL (‏‎+‎ في ‎ls -ld‎) خانةُ المجموعة في ‎%a‎ قناعُ ACL لا إذنُ المجموعة، فقد يكتب فيه غيرُه: لا يُقبل.
# وحساباتُ الشبكة التي لا تُعدَّد (‏sssd بلا enumerate) لا يراها العدّ: مجموعةٌ باسمه بلا أعضاء يندر أن تكون أولى لغيره.
own_group() {
	_pw="$(getent passwd "$1")" && _gr="$(getent group "$2")" || return 1
	[ "${_gr%%:*}" = "${_pw%%:*}" ] && [ -z "${_gr##*:}" ] \
		&& [ "$(printf '%s\n' "$_pw" | cut -d: -f4)" = "$2" ] \
		&& [ "$(getent passwd | cut -d: -f4 | grep -cx -- "$2")" = 1 ]
}

parents_ok() {
	_o="$(stat -c %u -- "$1" 2>/dev/null)" || return 1
	_d="$1"
	while :; do
		_s="$(stat -c '%u %g %a' -- "$_d" 2>/dev/null)" || return 1
		_u="${_s%% *}" _m="${_s##* }" _g="${_s#* }" _g="${_g% *}"
		if { [ "$_u" != 0 ] && [ "$_u" != "$_o" ]; } || [ $((0$_m & 002)) != 0 ] \
			|| { [ $((0$_m & 020)) != 0 ] && { ! own_group "$_u" "$_g" || [ "$(ls -ld -- "$_d" | cut -c11)" = + ]; }; }; then
			say "يكتب غيرُك في هذا المجلّد أو فيما فوقه، فيستطيع أن يضع مكانَ محراب ما شاء فينال الإذن:" \
				"Someone else can write to this folder or one above it, and could put anything in Mihrab's place to get the permission:" \
				"  $_d"
			# ومجلّدُ صاحب محراب يصلحه هو بأمرٍ واحد، وغيرُه (‏‎/tmp‎ للمدير) لا يُصلَح بل يُترك. والمسارُ بين علامتَي
			# اقتباسٍ مفردتين (و' فيه '\''): ‏‎$‎ و‏‎`‎ مسموحان فيه، ولا يمدّهما الصقُ الأمر.
			if [ "$_u" = "$_o" ] && [ "$_o" != 0 ]; then
				say "فأزِل إذنَ الكتابة عن غيرك بهذا الأمر، ثمّ شغّل الأداةَ ثانيةً:" \
					"Remove write permission for others with this command, then run the tool again:" \
					"  chmod go-w '$(printf '%s' "$_d" | sed "s/'/'\\\\''/g")'"
			else
				say "فانقل المجلّدَ إلى مجلّدك الشخصيّ وشغّل الأداةَ من هناك، أو فُكَّ الأرشيفَ في /opt بالأمر في صفحة التنزيل." \
					"Move the folder into your home folder and run the tool from there, or extract the archive into /opt with the command on the download page."
			fi
			return 1
		fi
		[ "$_d" = / ] && return 0
		_d="${_d%/*}"
		[ -n "$_d" ] || _d=/
	done
}

# اسمُ الملفّ من بصمة المسار: مسارٌ واحدٌ ملفٌّ واحد، ولا يدخل المسارُ اسمَ ملف.
name_of() { printf 'mihrab-%s\n' "$(printf '%s' "$1" | sha256sum | cut -c1-16)"; }

profile_text() {
	_n="$(name_of "$1")"
	printf '%s%s\n' "$_fix_head" "$1"
	printf '%s\n' '# كتبته mihrab-sandbox-fix: يسمح لمحراب في هذا المسار بمساحات أسماء المستخدم، فيعمل حاجزُ كروميوم.' \
		'# احذفه بـ: ./mihrab-sandbox-fix --remove (أو sudo apparmor_parser -R هذا الملفّ ثمّ احذفه).' \
		'abi <abi/4.0>,' 'include <tunables/global>' ''
	printf 'profile %s "%s" flags=(unconfined) {\n' "$_n" "$1"
	printf '  userns,\n'
	printf '  include if exists <local/%s>\n' "$_n"
	printf '}\n'
}

# الملفُّ لنا إن كان سطرُه الأوّلُ رأسَنا لهذا المسار بعينه.
ours() { [ -f "$1" ] && [ "$(head -n 1 -- "$1")" = "$_fix_head$2" ]; }

# ما يحتاجه هذا الجهاز: ‏«kernel» إن منعت النواةُ المساحاتِ بغير AppArmor (فلا ملفَّ يسمح، بل نسخةُ المساعد)،
# و«yes» إن منعها AppArmor 4 (‏abi/4.0)، و«no» إن لم يمنع شيء. وفي الاختبار تُقرأ الملفّاتُ تحت ‎MIHRAB_FIX_TEST_ROOT‎.
_fix_sys=/proc/sys
[ -n "${MIHRAB_FIX_TEST_ROOT-}" ] && _fix_sys="$MIHRAB_FIX_TEST_ROOT/proc/sys"
is_v() { _v=; { read -r _v < "$_fix_sys/$1"; } 2>/dev/null; [ "$_v" = "$2" ]; }
need() {
	if is_v kernel/unprivileged_userns_clone 0 || is_v user/max_user_namespaces 0; then echo kernel
	elif is_v kernel/apparmor_restrict_unprivileged_userns 1 && [ -e "$_fix_dir/abi/4.0" ]; then echo yes
	else echo no
	fi
}

apply() {
	_t="$1"
	path_ok "$_t" && is_mihrab "$_t" && parents_ok "$_t" || exit 1
	# ومسارٌ كما يطابقه AppArmor: بلا ‎//‎ ولا ‎..‎ ولا رابطٍ في مجلّدٍ فوقه (‏‎//usr‎ كان يتخطّى مجلّداتِ النظام).
	[ "$(readlink -f -- "$_t")" = "$_t" ] || die "المسارُ ليس مسارَه الحقيقيّ:" "The path is not its real path:" "  $_t"
	_f="$_fix_dir/$(name_of "$_t")"
	if [ -e "$_f" ] && ! ours "$_f" "$_t"; then
		die "فيه ملفٌّ لم تكتبه هذه الأداة لهذا المسار: لا يُكتب فوقه." "It holds a profile this tool did not write for this path: not overwriting it." "  $_f"
	fi
	_tmp="$(mktemp)" || exit 1
	# وملفٌّ نُسخ ولم يُحمَّل (رُفض أو قُطع) يُحذف، وما حُمِّل قبلها بالاسم نفسِه (إعادةُ التشغيل فوق ملفّها) يُفرَّغ: لا إذنَ في
	# النواة بلا ملفّ.
	_half=
	trap 'rm -f "$_tmp"; [ -z "$_half" ] || { apparmor_parser -R "$_f" 2>/dev/null; rm -f "$_f"; }; bidi_off' EXIT
	profile_text "$_t" > "$_tmp" || exit 1
	apparmor_parser -Q -K "$_tmp" || die "رفض apparmor_parser النصّ: لم يُكتب شيء." "apparmor_parser rejected the profile: nothing was written."
	_half=1
	install -o root -g root -m 0644 "$_tmp" "$_f" || exit 1
	apparmor_parser -r "$_f" || die "لم يُحمَّل الملفّ فحُذف." "The profile did not load, so it was removed."
	_half=
	say "كُتب الملفّ وحُمِّل:" "Wrote and loaded:" "  $_f"
}

# ‏[T152] كروميوم يقطع أمرَ المساعد عند المسافة، فلا يعمل `chrome-sandbox` من مسارٍ هي فيه، أيًّا كان مالكُه.
no_space() {
	case "$1" in
		*' '*)
			say "في المسار مسافة، ولا يعمل chrome-sandbox من مسارٍ فيه مسافة: انقل المجلّدَ إلى مسارٍ بلا مسافات، ثمّ شغّل الأداةَ من هناك." \
				"The path has a space, and chrome-sandbox does not work from such a path: move the folder to a path without spaces, then run the tool from there." \
				"  $1"
			return 1 ;;
	esac
}

helper_dir() { printf '%s/%s\n' "$_fix_lib" "$(name_of "$1")"; }

# مجلّدُ النسخة لنا برأسه، أو فارغٌ: محاولةٌ قُتلت بعد إنشائه.
helper_ours() {
	_h="$(helper_dir "$1")"
	ours "$_h/target" "$1" || { [ -d "$_h" ] && [ ! -L "$_h" ] && [ -z "$(ls -A -- "$_h")" ]; }
}

# القرصُ الذي عليه الملفُّ (بعد الروابط) مركَّبٌ بـnosuid: النواةُ تُسقط بتَّ setuid فيه.
nosuid() {
	case ",$(findmnt -n -o OPTIONS -T "$(readlink -f -- "$1")" 2>/dev/null)," in *,nosuid,*) return 0 ;; esac
	return 1
}

is_helper() { [ "$(sha256sum < "$1" | cut -c1-64)" = "$_fix_helper" ]; }

# نسخةٌ تامّةٌ من هذا الأرشيف حاضرة: يكفي الرابط، بلا كلمة مرور.
helper_ready() {
	_c="$(helper_dir "$1")/chrome-sandbox"
	[ "$(stat -c '%u %a' -- "$_c" 2>/dev/null)" = "0 4755" ] && is_helper "$_c" && ! nosuid "$_c"
}

apply_helper() {
	_t="$1"
	path_ok "$_t" && no_space "$_t" && is_mihrab "$_t" && parents_ok "$_t" || exit 1
	[ "$(readlink -f -- "$_t")" = "$_t" ] || die "المسارُ ليس مسارَه الحقيقيّ:" "The path is not its real path:" "  $_t"
	_h="$(helper_dir "$_t")"
	_src="${_t%/*}/chrome-sandbox"
	[ -f "$_src" ] || die "لا chrome-sandbox في مجلّد محراب: فُكَّ الأرشيفَ ثانيةً." "There is no chrome-sandbox in the Mihrab folder: extract the archive again." "  $_src"
	if { [ -e "$_h" ] || [ -L "$_h" ]; } && ! helper_ours "$_t"; then
		die "فيه ما لم تكتبه هذه الأداة لهذا المسار: لا يُكتب فوقه." "It holds something this tool did not write for this path: not overwriting it." "  $_h"
	fi
	# و‎install -d‎ يمضي خلف الرابط ويغيّر أذونات ما يشير إليه.
	[ ! -L "$_fix_lib" ] || die "المجلّدُ رابطٌ رمزيّ:" "This folder is a symbolic link:" "  $_fix_lib"
	# محاولةٌ وقفت قبل النسخة لا تترك شيئًا.
	_tmp=
	trap '[ -z "$_tmp" ] || rm -f -- "$_tmp"; [ -e "$_h/chrome-sandbox" ] || { rm -f -- "$_h/target"; rmdir -- "$_h" "$_fix_lib"; } 2>/dev/null; bidi_off' EXIT
	# ‏‎/usr/local/lib‎ في دبيان ‏2775، فيرث ما يُنشأ فيه بتَّ setgid، ولا يزيله ‎-m 0755‎.
	install -d -o root -g root -m 0755 "$_fix_lib" "$_h" && chmod g-s "$_fix_lib" "$_h" || exit 1
	for _p in "$_fix_lib" "$_h"; do
		[ "$(stat -c '%u %a' -- "$_p")" = "0 755" ] \
			|| die "المجلّدُ ليس للمدير وحدَه:" "This folder is not writable by root only:" "  $_p"
	done
	! nosuid "$_h" || die "القرصُ الذي عليه هذا المجلّدُ مركَّبٌ بخيار nosuid، فلا يعمل chrome-sandbox منه: ثبّت حزمةَ deb أو rpm." \
		"The filesystem of this folder is mounted nosuid, so chrome-sandbox cannot work from it: install the deb or rpm." "  $_h"
	# الرأسُ أوّلًا: محاولةٌ انقطعت بعده تُستأنف وتُزال، لا تقف عندها `ours`.
	printf '%s%s\n' "$_fix_head" "$_t" > "$_h/target" && chmod 0644 "$_h/target" || exit 1
	_tmp="$(mktemp "$_h/.new.XXXXXX")" || exit 1
	cat -- "$_src" > "$_tmp" || exit 1
	is_helper "$_tmp" \
		|| die "المساعدُ chrome-sandbox في مجلّد محراب ليس الذي في هذا الأرشيف، فلا يُعطى صلاحيّةَ المدير: فُكَّ الأرشيفَ ثانيةً." \
			"The chrome-sandbox in the Mihrab folder is not the one from this archive, so it is not given root's permission: extract the archive again." "  $_src"
	# ‏chown قبل chmod: تغييرُ المالك يُسقط بتَّ setuid.
	chown root:root "$_tmp" && chmod 4755 "$_tmp" && mv -f -- "$_tmp" "$_h/chrome-sandbox" || exit 1
	say "كُتبت نسخةُ chrome-sandbox:" "Wrote the chrome-sandbox copy:" "  $_h/chrome-sandbox"
	# ومجلّدُ محراب للمدير وحدَه (‏‎/opt‎ على قرصٍ بـnosuid) لا يكتب فيه حسابُك.
	! root_only "$_t" || link_helper "$_t" || :
}

# المجلّدُ وكلُّ ما فوقه للمدير، ولا يكتب فيه غيرُه: فلا يبدّل أحدٌ ما يكتبه المديرُ فيه.
root_only() { [ "$(stat -c %u -- "$1" 2>/dev/null)" = 0 ] && ( parents_ok "$1" ) 2>/dev/null; }

# لصاحب هذا التشغيل أن يكتب في مجلّد محراب بأمان: حسابُك في مجلّدك، والمديرُ في مجلّده وحدَه.
writes_here() { if [ "$(id -u)" = 0 ]; then root_only "$1"; else [ -w "${1%/*}" ]; fi; }

linked() { [ "$(readlink -- "${1%/*}/chrome-sandbox" 2>/dev/null)" = "$(helper_dir "$1")/chrome-sandbox" ]; }

# لا يُنادى والمديرُ في مجلّدٍ يبدّله غيرُه. و‎mv -T‎ يضعه بخطوةٍ واحدة.
link_helper() {
	_l="${1%/*}/chrome-sandbox"
	rm -f -- "$_l.mihrab-new"
	ln -s -- "$(helper_dir "$1")/chrome-sandbox" "$_l.mihrab-new" && mv -fT -- "$_l.mihrab-new" "$_l"
}
cannot_link() {
	die "كُتبت النسخةُ ولم يُكتب الرابطُ إليها في مجلّد محراب:" "The copy was written, but the link to it could not be made in the Mihrab folder:" "  ${1%/*}" \
		"لإزالة النسخة:" "To remove the copy:" "  \"${1%/*}/mihrab-sandbox-fix\" --remove"
}

# وقبل الإزالة تُحفظ منه نسخةٌ عاديّة، وبعدها تحلّ محلَّ الرابط: لا يبقى في المجلّد رابطٌ إلى ما حُذف. وما قُطع بينهما في `finish`.
unlink_ready() {
	linked "$1" && writes_here "$1" && [ -f "${1%/*}/chrome-sandbox" ] || return 0
	_l="${1%/*}/chrome-sandbox"
	_new="$_l.mihrab-new"
	rm -f -- "$_new"
	cp -- "$_l" "$_new" && chmod 755 "$_new" || return 1
}
unlink_done() { [ -z "$_new" ] || mv -fT -- "$_new" "$_l" && _new=; }

remove() {
	_t="$1"
	_f="$_fix_dir/$(name_of "$_t")"
	_h="$(helper_dir "$_t")"
	removable "$_t" "$_f" || exit 1
	unlink_ready "$_t" || exit 1
	if [ -e "$_f" ]; then
		apparmor_parser -R "$_f" 2>/dev/null || true
		rm -f "$_f" || exit 1
	fi
	if [ -e "$_h" ]; then
		rm -f -- "$_h/chrome-sandbox" "$_h"/.new.* && rm -f -- "$_h/target" && rmdir -- "$_h" || exit 1
		rmdir -- "$_fix_lib" 2>/dev/null || true
	fi
	unlink_done || exit 1
	say "أُزيل الإذن، فيمكنك الآن حذفُ المجلّد:" "Removed the permission; you can now delete the folder:" "  ${_t%/*}"
}

menu_is_yours() {
	say "وإن كان محرابٌ في قائمة تطبيقاتك فشغّل الأمرَ نفسَه بحسابك، بلا sudo، ليُزال منها." \
		"If Mihrab is in your applications menu, run the same command as your user, without sudo, to remove it there."
}

# قبل sudo وبعده: الملفُّ يقرؤه كلُّ أحد (0644)، فلا تُطلب كلمةُ المرور لما لا يُحذف.
removable() {
	_h="$(helper_dir "$1")"
	if [ ! -e "$2" ] && [ ! -e "$_h" ]; then
		say "لا إذنَ لهذا المسار (‏‎--list‎ يعرض ما له إذن):" "There is no permission for this path (--list shows the ones that have one):" "  $1"
		[ "$(id -u)" != 0 ] || menu_is_yours
		exit 1
	fi
	[ ! -e "$_h" ] || helper_ours "$1" || die "المجلّدُ لهذا الاسم لم تكتبه هذه الأداة لهذا المسار: لا يُحذف." "That folder was not written by this tool for this path: not removing it." "  $_h"
	[ ! -e "$2" ] || ours "$2" "$1" || die "الملفُّ لهذا الاسم لم تكتبه هذه الأداة لهذا المسار: لا يُحذف." "That profile was not written by this tool for this path: not removing it." "  $2"
}

list() {
	_any=
	for _f in "$_fix_dir"/mihrab-* "$_fix_lib"/mihrab-*/target; do
		[ -f "$_f" ] || continue
		_l="$(head -n 1 -- "$_f")"
		case "$_l" in "$_fix_head"*) ;; *) continue ;; esac
		_t="${_l#"$_fix_head"}"
		_any=1
		if [ -e "$_t" ]; then printf '%s\n' "$_t"; else printf '%s  (غائب / missing)\n' "$_t"; fi
	done
	[ -n "$_any" ] || say "لا ملفّاتٍ كتبتها هذه الأداة." "No profiles written by this tool."
}

# ‏[T926] ومحرابٌ في قائمة التطبيقات، وبأيقونته في الشريط: بلا ملفّ ‎.desktop‎ لا تعرف GNOME أيقونةَ النافذة فتضع ترسًا. ملفٌّ واحدٌ
# في مجلّدك لآخر مجلّدٍ شُغّلت فيه الأداة (لا مدخلٌ لكلّ إصدار)، وعليه رأسُها: لا تكتب فوق غيره. و‎TryExec‎ يخفيه إن حُذف
# المجلّد. واسمُه غيرُ ما تضعه حزمتا deb وrpm: ما في مجلّدك يحجب ما في النظام بالاسم نفسِه.
# وفي ‎Exec‎ يُهرَّب ‎$‎ و‏‎`‎ بشَرطتين (نصُّ الملفّ ثمّ علامتا التنصيص). ومسارٌ فيه ‎%‎ لا مدخلَ له (أدناه)، وما سواها ممّا يكسره يرفضه path_ok.
menu_file() {
	case "${XDG_DATA_HOME-}" in
		/*) printf '%s/applications/mihrab-archive.desktop\n' "$XDG_DATA_HOME" ;;
		*) [ -n "${HOME-}" ] && printf '%s/.local/share/applications/mihrab-archive.desktop\n' "$HOME" ;;
	esac
}
# والمدخلُ يبقى بعد المجلّد كما يبقى الإذن: فلا مدخلَ لمجلّدٍ يكتب فيه غيرُك أو يملكه، ولو كان النظامُ لا يحتاج إلى الأداة. ومجلّدٌ في
# مساره ‎%‎ لا تعرض GNOME مدخلَه، مهرَّبًا كان أو لا (قيس على 24.04).
yours() { _u="$(stat -c %u -- "$1" 2>/dev/null)" && { [ "$_u" = "$(id -u)" ] || [ "$_u" = 0 ]; }; }
add_to_menu() {
	_x="${1%/*}/bin/mihrab"
	[ "$(id -u)" != 0 ] && _f="$(menu_file)" && [ -x "$_x" ] && yours "$1" && yours "$_x" || return 1
	case "$1" in *%*) _why=" لأنّ في مساره ‎%‎" _why_en=" because its path has a %"; return 1 ;; esac
	if ! ( path_ok "$1" && parents_ok "$1" && parents_ok "$_x" ) 2>/dev/null; then
		_why=" لأنّ غيرَك يكتب في مجلّده أو فيما فوقه، أو لأنّ مسارَه لا تقبله هذه الأداة" _why_en=" because others can write to its folder or one above it, or this tool does not accept its path"
		return 1
	fi
	if [ -e "$_f" ] || [ -L "$_f" ]; then
		case "$(head -n 1 -- "$_f" 2>/dev/null)" in "$_fix_head"*) ;; *) return 1 ;; esac
	fi
	_x="$(printf '%s' "$_x" | sed 's/[$`]/\\\\&/g')"
	mkdir -p -- "${_f%/*}" 2>/dev/null && _tmp="$(mktemp "$_f.XXXXXX" 2>/dev/null)" || return 1
	{
		printf '%s%s\n' "$_fix_head" "$1"
		printf '%s\n' '[Desktop Entry]' 'Type=Application' 'Name=محراب' 'GenericName=محرّر شيفرة' 'Keywords=mihrab;editor;code;' \
			"Exec=\"$_x\" %F" "TryExec=${1%/*}/bin/mihrab" "Icon=${1%/*}/mihrab.png" \
			'StartupNotify=false' 'StartupWMClass=mihrab' 'Categories=TextEditor;Development;IDE;' 'Actions=new-empty-window;' '' \
			'[Desktop Action new-empty-window]' 'Name=نافذة فارغة جديدة' "Exec=\"$_x\" --new-window %F"
	} > "$_tmp" && chmod 644 "$_tmp" && mv -fT -- "$_tmp" "$_f" || { rm -f -- "$_tmp"; return 1; }
}
in_menu() { [ "$(id -u)" != 0 ] && _f="$(menu_file)" && ours "$_f" "$1"; }
# ما يُقال لمن لا طرفيّةَ له، بلا المسار: GNOME يجمع الأسطرَ في سطرٍ فينقلب المسارُ الطويل ويُقطع [T925].
how_to_open() {
	_why= _why_en=
	if add_to_menu "$1"; then
		_how="افتح محرابًا من قائمة التطبيقات."
		_how_en="Open Mihrab from your applications."
		say "" "وُضع محرابٌ في قائمة التطبيقات." "Mihrab is now in your applications menu."
	else
		_how="في مجلّد bin انقر mihrab بالزرّ الأيمن ثمّ «Run as a Program» أو ما يقابله."
		_how_en="In the bin folder, right-click mihrab, then choose Run as a Program."
		[ "$(id -u)" = 0 ] || say "" "ولم يُوضع محرابٌ في قائمة التطبيقات$_why." "Mihrab was not added to your applications menu$_why_en."
	fi
}

# يُشغَّل بالمدير من sudo أدناه، ولا يُقبل إلّا بالمدير.
as_root() {
	[ "$(id -u)" = 0 ] || die "‎$1‎ للمدير وحدَه: شغّل ./mihrab-sandbox-fix بلا خيار." "$1 is for root only: run ./mihrab-sandbox-fix without options."
}

case "${1-}" in
	--apply)
		[ $# -le 2 ] || die "‎--apply‎ يأخذ مسارًا واحدًا على الأكثر." "--apply takes at most one path."
		as_root --apply
		_t="${2-$(here_target)}"
		apply "$_t"
		exit 0 ;;
	--apply-helper)
		[ $# -le 2 ] || die "‎--apply-helper‎ يأخذ مسارًا واحدًا على الأكثر." "--apply-helper takes at most one path."
		as_root --apply-helper
		_t="${2-$(here_target)}"
		apply_helper "$_t"
		exit 0 ;;
	--remove-root)
		[ $# -le 2 ] || die "‎--remove-root‎ يأخذ مسارًا واحدًا على الأكثر." "--remove-root takes at most one path."
		as_root --remove-root
		_t="${2-$(here_target)}"
		path_ok "$_t" || exit 1
		remove "$_t"
		exit 0 ;;
	--list)
		list
		exit 0 ;;
	--remove)
		[ $# -le 2 ] || die "‎--remove‎ يأخذ مسارًا واحدًا على الأكثر." "--remove takes at most one path."
		if [ $# = 2 ]; then
			_t="$2"
			[ -e "$_t" ] && _t="$(readlink -f -- "$_t")"
			[ -d "$_t" ] && _t="$_t/mihrab"
			# ومجلّدٌ حُذف فلا يُعرف أنّه مجلّد: إن لم يكن لمساره إذنٌ وكان لـ‎…/mihrab‎ فيه إذنٌ أو مدخلٌ في القائمة، فهو.
			_n="$(name_of "${_t%/}/mihrab")"
			if [ ! -e "$_fix_dir/$(name_of "$_t")" ] && [ ! -e "$(helper_dir "$_t")" ] \
				&& { [ -e "$_fix_dir/$_n" ] || [ -e "$_fix_lib/$_n" ] || in_menu "${_t%/}/mihrab"; }; then
				_t="${_t%/}/mihrab"
			fi
		else
			_t="$(here_target)" || exit 1
		fi
		path_ok "$_t" || exit 1
		# وحيث لم يُحتج إلى إذنٍ لا يبقى إلّا المدخلُ في القائمة.
		if in_menu "$_t" && [ ! -e "$_fix_dir/$(name_of "$_t")" ] && [ ! -e "$(helper_dir "$_t")" ]; then
			rm -f -- "$(menu_file)" || exit 1
			say "أُزيل محرابٌ من قائمة التطبيقات، ولا إذنَ لهذا المسار." "Removed Mihrab from your applications menu; this path has no permission." "  ${_t%/*}"
			notify "أُزيل محرابٌ من القائمة" "${_t%/*}"
			exit 0
		fi
		removable "$_t" "$_fix_dir/$(name_of "$_t")" || exit 1
		_gone="أُزيل إذنُ محراب"
		if [ "$(id -u)" = 0 ]; then
			remove "$_t"
			menu_is_yours
		else
			unlink_ready "$_t" || die "لا يُكتب في مجلّد محراب:" "Cannot write to the Mihrab folder:" "  ${_t%/*}"
			if [ "$_t" = "$(here_target)" ]; then set --; else set -- "$_t"; fi
			if ! elevate --remove-root "$@"; then
				[ -z "$_fix_cancelled" ] || die "أُلغي، ولم يُزَل شيء." "Cancelled: nothing was removed."
				die "لم يُزَل شيء." "Nothing was removed."
			fi
			unlink_done || exit 1
			if in_menu "$_t"; then
				rm -f -- "$(menu_file)" || exit 1
				say "وأُزيل محرابٌ من قائمة التطبيقات." "Also removed Mihrab from your applications menu."
				_gone="أُزيل إذنُ محراب، وأُزيل من القائمة"
			fi
		fi
		! linked "$_t" || say "وبقي chrome-sandbox في المجلّد رابطًا إلى ما حُذف: إن أبقيتَ المجلّدَ فشغّل فيه الأداةَ بحسابك بعد أن تفكَّ الأرشيفَ ثانيةً." \
			"The chrome-sandbox in that folder still links to what was removed: to keep the folder, extract the archive again and run the tool there with your account."
		notify "$_gone" "${_t%/*}"
		exit 0 ;;
	'') ;;
	-h | --help)
		usage
		exit 0 ;;
	*) die "خيارٌ لا يُعرف: $1 (‏‎--help‎)" "Unknown option: $1 (--help)" ;;
esac

_fix_wait=1
_t="$(here_target)" || exit 1
_run="\"${_t%/*}/bin/mihrab\""
_do=--apply _apply=apply
case "$(need)" in
	kernel) _do=--apply-helper _apply=apply_helper ;;
	no)
		say "لا يحتاج هذا النظامُ إلى هذه الأداة: شغّل محرابًا بهذا:" "This system does not need this tool: run Mihrab with:" "  $_run"
		how_to_open "$_t"
		notify "أداةُ محراب" "لا يحتاج هذا النظامُ إلى هذه الأداة. $_how
This system does not need this tool. $_how_en"
		exit 0 ;;
esac
[ "$_do" = --apply ] || no_space "$_t" || exit 1
path_ok "$_t" && is_mihrab "$_t" && parents_ok "$_t" || exit 1
if [ "$_do" = --apply-helper ]; then
	# ملكُ المدير ببتّ setuid (في /opt بأمر الصفحة، أو رابطُ هذه الأداة)، وقرصُه لا يُسقط البتّ: لا يُطلب شيء.
	if [ "$(stat -L -c '%u %a' -- "${_t%/*}/chrome-sandbox" 2>/dev/null)" = "0 4755" ] && ! nosuid "${_t%/*}/chrome-sandbox"; then
		say "المساعدُ chrome-sandbox هنا للمدير كما يلزم: شغّل محرابًا بهذا:" "The chrome-sandbox here is already owned by root as needed: run Mihrab with:" "  $_run"
		how_to_open "$_t"
		notify "أداةُ محراب" "محرابٌ جاهزٌ هنا ولا يلزمه شيء. $_how
Mihrab is already set up here. $_how_en"
		exit 0
	fi
	say "نظامُك يمنع وسيلةَ الحماية التي يعتمد عليها محراب، وبديلُها chrome-sandbox لا يعمل إلّا إذا ملكه المدير. فتضع الأداةُ نسخةً منه للمدير ببتّ setuid هنا، كالتي تثبّتها حزمةُ deb، وتجعل الذي في مجلّد محراب رابطًا إليها:" "  $(helper_dir "$_t")" \
		"وبعد كلّ إصدارٍ أحدث شغّل الأداةَ ثانيةً، وقبل حذف المجلّد أو نقله أزِلها بـ‎--remove‎." \
		"This system blocks the sandbox Mihrab relies on, and its fallback, chrome-sandbox, works only when owned by root. This tool puts a root-owned setuid copy of it in the folder above, like the one the deb installs, and links to it from the Mihrab folder. Run the tool again after every newer release; before deleting or moving the folder, remove the copy with --remove." ""
else
say "تكتب الأداةُ ملفَّ AppArmor يسمح لمحراب في هذا المسار بوسيلة الحماية التي يعتمد عليها:" "  $_t" \
	"والإذنُ لهذا المسار لا لمحراب نفسِه: ما وُضع مكانَه بعدُ ناله، وما يشغّله محرابٌ (كطرفيّته وإضافاته) يناله كذلك، كما كان لكلّ برنامجٍ على أوبنتو 22.04. والفكُّ في /opt بصلاحيّة المدير لا يحتاج إلى هذا." \
	"This tool writes an AppArmor profile that lets Mihrab at this path use the sandbox it relies on. The permission is for the path, not for Mihrab: anything later put in its place gets it, and programs Mihrab starts (such as its terminal and extensions) get it too, as every program did on Ubuntu 22.04. Extracting into /opt as root needs none of this." ""
fi
if [ "$(id -u)" = 0 ]; then
	"$_apply" "$_t"
	if [ "$_do" = --apply ] || linked "$_t"; then
		say "" "شغّله بحسابك لا بالمدير:" "Run it as your user, not as root:" "  $_run"
	elif root_only "$_t"; then
		cannot_link "$_t"
	else
		say "" "وبقي أن تشغّل الأداةَ بحسابك لا بالمدير، فتجعل chrome-sandbox في مجلّدك رابطًا إلى النسخة (بلا كلمة مرور):" \
			"One step is left: run the tool as your user, not as root, to link to the copy from your folder (no password):" \
			"  \"${_t%/*}/mihrab-sandbox-fix\""
	fi
	exit 0
fi
if [ "$_do" = --apply ] || ! helper_ready "$_t"; then
	# ‏[T151] الثمنُ قبل نافذة كلمة المرور، ومن الطرفيّة هو فوق سؤال sudo. وهو هنا قصيرٌ وحدَه ليظهر كاملًا بلا توسيع: ‏GNOME يعرض منه قبل التوسيع نحوَ سطرين.
	if [ "$_do" = --apply ]; then
		notify "محراب يطلب كلمةَ المرور" "ليعمل من هذا المجلّد. ويشمل الإذنُ كلَّ ما يوضع مكانَه وما يشغّله.
Lets Mihrab run from this folder, and anything put in its place or started by it."
	else
		notify "محراب يطلب كلمةَ المرور" "ليضع نسخةً من chrome-sandbox يملكها المدير. أعِد تشغيلَ الأداة بعد كلّ إصدار.
Installs a root-owned chrome-sandbox. Rerun after updates."
	fi
	say "اكتب كلمةَ مرور حسابك حين تُطلب (لا تظهر وأنت تكتبها)، أو اضغط Ctrl+C للإلغاء." \
		"Type your account password when asked (it is not shown), or press Ctrl+C to cancel." ""
	_fix_said=
	if ! elevate "$_do"; then
		[ -z "$_fix_cancelled" ] || die "" "أُلغي، ولم يُكتب شيء." "Cancelled: nothing was written."
		die "" "لم يُكتب شيء. وإن لم تُقبل كلمةُ المرور فيلزم حسابٌ يملك صلاحيّة المدير. وشغّلها في الطرفيّة لترى السببَ كاملًا." \
			"Nothing was written. If the password was refused, this needs an account that can use sudo. Run it in a terminal to see the full reason."
	fi
fi
_fix_said=
[ "$_do" = --apply ] || linked "$_t" || link_helper "$_t" || cannot_link "$_t"
how_to_open "$_t"
say "" "تمّ. شغّله الآن، وكلّما أردته:" "Done. Run it now, and whenever you want:" "  $_run"
notify "محرابٌ جاهز" "تمّ. $_how
Done. $_how_en"
