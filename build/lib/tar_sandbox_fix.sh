#!/bin/sh
# ‏[T150] ‏`mihrab-sandbox-fix` في أعلى أرشيف tar: يُفتح محرابٌ حيث فُكّ الأرشيفُ بحسابك على أوبنتو 24.04، بلا نقلٍ إلى /opt.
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
# والاستعمالُ في `usage` أدناه (‏‎--help‎): الأمرُ وحدَه في سطره ثمّ العربيّةُ ثمّ الإنجليزيّة، فلا يقلبه اتّجاهُ الطرفيّة.
#
# وما يجري بصلاحيّة المدير (‏‎--apply‎ و‎--remove-root‎ بعد sudo) لا يقرأ من البيئة شيئًا ولا ينفّذ شيئًا من مجلّد محراب:
# يعيد فحصَ المسار، ويكتب النصَّ في ملفٍّ مؤقّتٍ يفحصه `apparmor_parser` قبل أن يُنسخ إلى ‎/etc/apparmor.d‎.
# ويكتب أو يحذف ملفًّا عليه رأسُه هو وحدَه (‏‎# mihrab-sandbox-fix target:‎)، لا ملفًّا كتبه غيرُه بالاسم نفسِه.
# صَدَفةُ POSIX (‏dash)، ويقيسها tests/static/test_tar_sandbox_fix.py.
# و‎MIHRAB_FIX_TEST_ROOT‎ للاختبار وحدَه: يضع ‎/etc/apparmor.d‎ تحته ويُبقي PATH (فيه البدائلُ المزيّفة). و‏sudo يمسح البيئةَ
# ‏(‏env_reset)، فلا يبلغ المديرَ منه شيء.
set -u
_fix_dir=/etc/apparmor.d
_fix_head='# mihrab-sandbox-fix target: '
if [ -n "${MIHRAB_FIX_TEST_ROOT-}" ]; then
	_fix_dir="$MIHRAB_FIX_TEST_ROOT/etc/apparmor.d"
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
say() { printf '%s\n' "$@" >&2; }
die() { say "$@"; exit 1; }

usage() {
	cat <<'EOF_USAGE'
  ./mihrab-sandbox-fix
يكتب ملفَّ AppArmor لمحراب في مجلّد هذه الأداة، فيُفتح هناك (يطلب كلمةَ مرور حسابك بـsudo).
Writes an AppArmor profile for Mihrab in this tool's folder, so it opens there (asks for your password via sudo).

  ./mihrab-sandbox-fix --remove
  ./mihrab-sandbox-fix --remove "/المسار/إلى/mihrab"
يزيل إذنَ هذا المجلّد، أو إذنَ مسارٍ آخر ولو حُذف مجلّدُه (والمسارُ بين علامتَي تنصيص).
Removes the permission of this folder, or of another path even if its folder is gone (quote the path).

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
			say "في المسار حرفٌ لا يُكتب في ملفّ AppArmor، من هذه:" '  " \ * ? [ ] { } ^ @' \
				"فانقل المجلّدَ إلى مسارٍ بلا هذه الحروف، أو فُكَّ الأرشيفَ في /opt بالأمر في صفحة التنزيل." \
				"The path has a character AppArmor cannot take (one of those above): move the folder to a path without" \
				"them, or extract the archive into /opt with the command on the download page." "  $1"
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

# ما يحتاجه هذا الجهاز: ‏«kernel» إن منعت النواةُ المساحاتِ بغير AppArmor (فلا ملفَّ يسمح، كما يقف bin/mihrab)،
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
	trap 'rm -f "$_tmp"' EXIT
	profile_text "$_t" > "$_tmp" || exit 1
	apparmor_parser -Q -K "$_tmp" || die "رفض apparmor_parser النصّ: لم يُكتب شيء." "apparmor_parser rejected the profile: nothing was written."
	install -o root -g root -m 0644 "$_tmp" "$_f" || exit 1
	if ! apparmor_parser -r "$_f"; then
		# وما حُمِّل قبلها بالاسم نفسِه (إعادةُ التشغيل فوق ملفّها) يُفرَّغ: لا إذنَ في النواة بلا ملفّ.
		apparmor_parser -R "$_f" 2>/dev/null
		rm -f "$_f"
		die "لم يُحمَّل الملفّ فحُذف." "The profile did not load, so it was removed."
	fi
	say "كُتب الملفّ وحُمِّل:" "Wrote and loaded:" "  $_f"
}

remove() {
	_t="$1"
	_f="$_fix_dir/$(name_of "$_t")"
	removable "$_t" "$_f" || exit 1
	apparmor_parser -R "$_f" 2>/dev/null || true
	rm -f "$_f" || exit 1
	say "أُزيل الإذن، فيمكنك الآن حذفُ المجلّد:" "Removed the permission; you can now delete the folder:" "  ${_t%/*}"
}

# قبل sudo وبعده: الملفُّ يقرؤه كلُّ أحد (0644)، فلا تُطلب كلمةُ المرور لما لا يُحذف.
removable() {
	[ -e "$2" ] || die "لا إذنَ لهذا المسار (‏‎--list‎ يعرض ما له إذن):" "There is no permission for this path (--list shows the ones that have one):" "  $1"
	ours "$2" "$1" || die "الملفُّ لهذا الاسم لم تكتبه هذه الأداة لهذا المسار: لا يُحذف." "That profile was not written by this tool for this path: not removing it." "  $2"
}

list() {
	_any=
	for _f in "$_fix_dir"/mihrab-*; do
		[ -f "$_f" ] || continue
		_l="$(head -n 1 -- "$_f")"
		case "$_l" in "$_fix_head"*) ;; *) continue ;; esac
		_t="${_l#"$_fix_head"}"
		_any=1
		if [ -e "$_t" ]; then printf '%s\n' "$_t"; else printf '%s  (غائب / missing)\n' "$_t"; fi
	done
	[ -n "$_any" ] || say "لا ملفّاتٍ كتبتها هذه الأداة." "No profiles written by this tool."
}

# يُشغَّل بالمدير من sudo أدناه، ولا يُقبل إلّا بالمدير.
as_root() {
	[ "$(id -u)" = 0 ] || die "‎$1‎ للمدير وحدَه: شغّل ./mihrab-sandbox-fix بلا خيار." "$1 is for root only: run ./mihrab-sandbox-fix without options."
}

case "${1-}" in
	--apply)
		[ $# = 2 ] || die "‎--apply‎ يأخذ مسارًا واحدًا." "--apply takes one path."
		as_root --apply
		apply "$2"
		exit 0 ;;
	--remove-root)
		[ $# = 2 ] || die "‎--remove-root‎ يأخذ مسارًا واحدًا." "--remove-root takes one path."
		as_root --remove-root
		path_ok "$2" || exit 1
		remove "$2"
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
			# ومجلّدٌ حُذف فلا يُعرف أنّه مجلّد: إن لم يكن لمساره إذنٌ وكان لـ‎…/mihrab‎ فيه، فهو.
			if [ ! -e "$_fix_dir/$(name_of "$_t")" ] && [ -e "$_fix_dir/$(name_of "${_t%/}/mihrab")" ]; then
				_t="${_t%/}/mihrab"
			fi
		else
			_t="$(here_target)" || exit 1
		fi
		path_ok "$_t" || exit 1
		removable "$_t" "$_fix_dir/$(name_of "$_t")" || exit 1
		if [ "$(id -u)" = 0 ]; then remove "$_t"; else exec sudo -- "$(readlink -f -- "$0")" --remove-root "$_t"; fi
		exit 0 ;;
	'') ;;
	-h | --help)
		usage
		exit 0 ;;
	*) die "خيارٌ لا يُعرف: $1 (‏‎--help‎)" "Unknown option: $1 (--help)" ;;
esac

_t="$(here_target)" || exit 1
_run="\"${_t%/*}/bin/mihrab\""
case "$(need)" in
	kernel)
		die "هذه الأداةُ لا تصلح لنظامك: يمنع وسيلةَ الحماية التي يعتمد عليها محراب بغير AppArmor، فلا ملفَّ يسمح بها." \
			"فُكَّ الأرشيفَ في /opt بصلاحيّة المدير بالأمر في صفحة التنزيل، أو ثبّت حزمةَ deb أو rpm." \
			"This tool cannot help on this system: it blocks the sandbox Mihrab relies on without AppArmor." \
			"Extract the archive into /opt as root with the command on the download page, or install the deb or rpm." ;;
	no)
		say "لا يحتاج هذا النظامُ إلى هذه الأداة: شغّل محرابًا بهذا:" "This system does not need this tool: run Mihrab with:" "  $_run"
		exit 0 ;;
esac
path_ok "$_t" && is_mihrab "$_t" && parents_ok "$_t" || exit 1
say "تكتب الأداةُ ملفَّ AppArmor يسمح لمحراب في هذا المسار بوسيلة الحماية التي يعتمد عليها:" "  $_t" \
	"والإذنُ لهذا المسار لا لمحراب نفسِه: ما وُضع مكانَه بعدُ ناله، وما يشغّله محرابٌ (كطرفيّته وامتداداته) يناله كذلك، كما" \
	"كان لكلّ برنامجٍ على أوبنتو 22.04. والفكُّ في /opt بصلاحيّة المدير لا يحتاج إلى هذا." \
	"This tool writes an AppArmor profile that lets Mihrab at this path use the sandbox it relies on. The permission is" \
	"for the path, not for Mihrab: anything later put in its place gets it, and programs Mihrab starts (such as its" \
	"terminal and extensions) get it too, as every program did on Ubuntu 22.04. Extracting into /opt as root needs none of this." ""
if [ "$(id -u)" = 0 ]; then
	apply "$_t"
	say "" "شغّله بحسابك لا بالمدير:" "Run it as your user, not as root:" "  $_run"
	exit 0
fi
say "اكتب كلمةَ مرور حسابك حين تُطلب (لا تظهر وأنت تكتبها)، أو اضغط Ctrl+C للإلغاء." \
	"Type your account password when asked (it is not shown), or press Ctrl+C to cancel." ""
sudo -- "$(readlink -f -- "$0")" --apply "$_t" \
	|| die "" "لم يُكتب شيء. وإن لم يقبل sudo كلمةَ المرور فيلزم حسابٌ يملك صلاحيّة المدير." "Nothing was written. If sudo refused, this needs an account that can use sudo."
say "" "تمّ. شغّله الآن، وكلّما أردته:" "Done. Run it now, and whenever you want:" "  $_run"
