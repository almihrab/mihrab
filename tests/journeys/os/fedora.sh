#!/usr/bin/env bash
# رحلاتُ حزمة rpm [UXJ-01]: لا عدّاءَ لفيدورا على GitHub، فتُشغَّل في حاويتها. يُشغَّل فيها بالمدير، ويشغّل الأمرَ المعطى
# بمستخدمٍ عاديّ رقمُه ‎$UX_UID‎ (صاحبُ مجلّد النتائج على العدّاء) له sudo بلا كلمة مرور كما على العدّاء.
set -euo pipefail
# سطحُ المكتب والأدواتُ التي يثبّتها ux-journeys.yml على أوبنتو، وخطُّ نوتو العربيُّ الذي في فيدورا المكتبيّة ولا تحمله الحاوية.
dnf install -y -q --setopt=install_weak_deps=False nodejs sudo util-linux procps-ng xorg-x11-server-Xvfb xauth xfwm4 xfce4-appfinder \
  xterm xdotool ImageMagick wmctrl xsetroot setxkbmap dbus-daemon xdg-user-dirs fontconfig \
  dejavu-sans-mono-fonts google-noto-sans-arabic-vf-fonts > /tmp/dnf.log 2>&1 || { tail -40 /tmp/dnf.log >&2; exit 1; }
id ux > /dev/null 2>&1 || useradd -m -u "$UX_UID" ux
echo 'ux ALL=(ALL) NOPASSWD: ALL' > /etc/sudoers.d/ux
# نظامُ الصورة في env.json: ‏ImageOS من العدّاء يقول أوبنتو.
export ImageOS="$(. /etc/os-release; echo "$PRETTY_NAME")" HOME=/home/ux USER=ux LOGNAME=ux
exec setpriv --reuid=ux --regid=ux --init-groups bash -c 'xdg-user-dirs-update; exec "$@"' bash "$@"
