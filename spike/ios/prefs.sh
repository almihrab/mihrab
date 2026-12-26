# لغة المحاكي ومنطقته ولوحتا المفاتيح، ثم إعادة تشغيله لتسري. المحاكي $1 يعمل قبل الاستدعاء.
# نكتب من داخل المحاكي. أما defaults مع مسار ينتهي بـ.GlobalPreferences.plist فيكتب في إعدادات الماك نفسه،
# واللوحات المكتوبة في الملف قبل أول إقلاع يمسحها النظام.
sim_prefs() (
  # && لا set -e: الثاني لا يعمل إن استدعيت الدالة قبل ||
  s="xcrun simctl spawn $1 defaults write"; xcrun simctl bootstatus "$1" -b >/dev/null &&
  $s -g AppleLanguages -array $3 && $s -g AppleLocale -string "$2" &&
  $s -g AppleKeyboards -array "ar@sw=Arabic;hw=Automatic" "en_US@sw=QWERTY;hw=Automatic" &&
  $s com.apple.keyboard.preferences DidShowContinuousPathIntroduction -bool true &&
  xcrun simctl shutdown "$1" && xcrun simctl boot "$1" && xcrun simctl bootstatus "$1" -b >/dev/null
)
