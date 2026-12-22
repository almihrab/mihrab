محراب — أرشيفٌ محمولٌ للينكس

شغّله من الطرفيّة في هذا المجلّد (انقر بالزرّ الأيمن في فراغٍ من المجلّد ثمّ «افتح في الطرفيّة»):

  ./bin/mihrab

فإن لم يُفتح قال لك السببَ وما تفعل. والنقرُ على الملفّ mihrab نفسِه قد لا يُظهر شيئًا، والنقرُ على
bin/mihrab يفتحه نصًّا في «الملفّات».

على أوبنتو 24.04 وما بعده لا يُفتح محرابٌ من مجلّدٍ فككتَ فيه الأرشيفَ بحسابك العاديّ، والأرشيفُ سليم:
النظامُ يمنع وسيلةَ الحماية التي يعتمد عليها، وبديلُها chrome-sandbox لا يعمل إلّا إذا ملكه المدير (root).
فضعه في /opt بصلاحيّة المدير. ضع الأرشيفَ في مجلّد التنزيلات، وأغلق محرابًا إن كان مفتوحًا، ثمّ الصق هذا
في الطرفيّة واكتب كلمةَ مرور حسابك حين تُطلب:

  cd "$(xdg-user-dir DOWNLOAD)" &&
  sudo rm -rf /opt/mihrab.new &&
  sudo mkdir -m 755 /opt/mihrab.new &&
  sudo tar --no-same-owner -C /opt/mihrab.new \
    -xzf {{tar}} &&
  sudo rm -rf /opt/mihrab && sudo mv /opt/mihrab.new /opt/mihrab

ثمّ شغّله، الآنَ وكلّما أردته:

  /opt/mihrab/bin/mihrab

والأمرُ نفسُه للإصدار الأحدث. أو ثبّت حزمةَ deb أو rpm بدلَه: لا تحتاج شيئًا من هذا.
وإن قال لك إنّ القرصَ nosuid فأمرُ النقل إلى /opt أعلاه يصلحه كذلك: /opt على قرص النظام.
والشرحُ كاملًا، والتحقّقُ من بصمة الأرشيف قبل فكّه:

@@download_page@@#first-run-linux


Mihrab — portable archive for Linux

Run it from a terminal in this folder (right-click an empty spot in the folder, then "Open in Terminal"):

  ./bin/mihrab

If it does not open, it tells you why and what to do. Double-clicking the mihrab file itself may show nothing,
and double-clicking bin/mihrab opens it as text in Files.

On Ubuntu 24.04 and later, Mihrab cannot start from a folder you extracted with your normal account (the
archive is fine): the system blocks the sandbox it relies on, and its fallback, chrome-sandbox, works only
when owned by root. Put it in /opt as root: keep the archive in your Downloads folder, close Mihrab if it is
open, then paste the command in the Arabic section above (it is the same in both languages) into a terminal
and type your password when asked. Then run /opt/mihrab/bin/mihrab. The same command updates to a newer
release, and also fixes the "nosuid" case: /opt is on the system disk. Or install the deb or rpm instead:
then you need none of this.
Full steps, and how to verify the archive's checksum first:

@@download_page@@#first-run-linux
