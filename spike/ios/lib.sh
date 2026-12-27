# مشترك بين device.sh وsim.sh: الأدوات، وتنزيل محراب المتصفح، وتوليد مشروع Xcode
WEB=v1.143.18359; WEB_SHA=7c1502802a444c29a04126ce5ab53ee08b50e786c0613c5abc8f382778c9ab11; XG=2.49.1; XG_SHA=85a9fc411a8d0c1679093b9cd56f6cc4d6b360758eb8a0819cc730e10730f63b
say() { printf '\n== %s\n' "$*"; }
stop() { printf '\nتوقف: %s\n' "$*" >&2; exit 1; }
node -e 'const [a,b]=process.versions.node.split(".").map(Number);process.exit(a>20||a===20&&b>=11?0:1)' 2>/dev/null || stop "ثبت Node من nodejs.org (20.11 أو أحدث) ثم أعد الأمر"
# إن كان النظام موجهًا إلى أدوات سطر الأوامر نستعمل Xcode المثبت لهذا الأمر وحده، بلا sudo
xcodebuild -version >/dev/null 2>&1 || [ ! -d /Applications/Xcode.app ] || export DEVELOPER_DIR=/Applications/Xcode.app/Contents/Developer
xcodebuild -version >/dev/null 2>&1 || stop "ثبت Xcode من متجر آبل وافتحه مرة، ثم: sudo xcode-select -s /Applications/Xcode.app"
project() {
  # تتغير البصمة مع تغير سكربت التجهيز أو إضافاتنا، فتعاد الشجرة من الأصل
  local stamp; stamp=$WEB-$(cat prepare.mjs ../../build/lib/app_host.py ../../web/boot.js web/*/* | shasum -a 256 | cut -c1-16); mkdir -p build
  if [ "$(cat build/web.stamp 2>/dev/null)" != "$stamp" ]; then
    local tgz=build/web-$WEB.tar.gz
    if [ ! -f "$tgz" ]; then say "تنزيل محراب المتصفح $WEB"; curl -fL --retry 3 "https://github.com/almihrab/mihrab/releases/download/$WEB/Mihrab-${WEB#v}-web.tar.gz" -o build/web.part.gz; mv build/web.part.gz "$tgz"; fi
    echo "$WEB_SHA  $tgz" | shasum -a 256 -c - || { rm -f "$tgz"; stop "بصمة محراب المتصفح لا تطابق، وحذف الملف. أعد الأمر"; }
    rm -rf build/web build/web.part; mkdir -p build/web.part; tar xzf "$tgz" -C build/web.part
    node prepare.mjs build/web.part ../../web/boot.js; mv build/web.part build/web; echo "$stamp" > build/web.stamp
  fi
  if [ ! -x build/xg/xcodegen/bin/xcodegen ]; then
    curl -fL --retry 3 "https://github.com/yonaskolb/XcodeGen/releases/download/$XG/xcodegen.zip" -o build/xg.zip; echo "$XG_SHA  build/xg.zip" | shasum -a 256 -c; mkdir -p build/xg; unzip -qo build/xg.zip -d build/xg
  fi
  build/xg/xcodegen/bin/xcodegen
}
