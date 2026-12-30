محراب — أرشيفٌ محمولٌ للينكس

شغّله من الطرفيّة في هذا المجلّد (انقر بالزرّ الأيمن في فراغٍ من المجلّد ثمّ «افتح في الطرفيّة»):

  ./bin/mihrab

فإن لم يُفتح قال لك السببَ وما تفعل. والنقرُ على الملفّ mihrab نفسِه قد لا يُظهر شيئًا، والنقرُ على
bin/mihrab يفتحه نصًّا في «الملفّات».

على أوبنتو 24.04 وما بعده لا يُفتح محرابٌ من مجلّدٍ فككتَ فيه الأرشيفَ بحسابك العاديّ، والأرشيفُ سليم:
النظامُ يمنع وسيلةَ الحماية التي يعتمد عليها، وبديلُها chrome-sandbox لا يعمل إلّا إذا ملكه المدير (root).
فضعه في /opt بصلاحيّة المدير. ضع الأرشيفَ في مجلّد التنزيلات، وأغلق محرابًا إن كان مفتوحًا.
وإن كنت تحدّث ووضعتَ ملفّاتٍ لك داخل /opt/mihrab فانقلها إلى مجلّدك الشخصيّ قبل الأمر: يُحذف المجلّدُ كلُّه
ويوضع الجديدُ مكانَه. ثمّ الصق هذا في الطرفيّة واكتب كلمةَ مرور حسابك حين تُطلب:

  cd "$(xdg-user-dir DOWNLOAD)" &&
  sudo rm -rf /opt/mihrab.new &&
  sudo mkdir -m 755 /opt/mihrab.new &&
  sudo tar --no-same-owner -C /opt/mihrab.new \
    --transform='s|^mihrab-linux-[^/]*|.|' \
    -xzf {{tar}} &&
  sudo rm -rf /opt/mihrab && sudo mv /opt/mihrab.new /opt/mihrab

ثمّ شغّله، الآنَ وكلّما أردته:

  /opt/mihrab/bin/mihrab

والأمرُ نفسُه للإصدار الأحدث. وإن قال لك إنّ القرصَ nosuid فهذا الأمرُ يصلحه كذلك: /opt على قرص النظام.
أو ثبّت حزمةَ deb أو rpm بدلَه: لا تحتاج شيئًا من هذا.

أو أبقِه في هذا المجلّد: شغّل هذا في الطرفيّة هنا، واكتب كلمةَ مرور حسابك حين تُطلب:

  ./mihrab-sandbox-fix

ثمّ افتحه من قائمة التطبيقات، فالأداةُ تضعه فيها، أو كما في أوّل هذا الملفّ. وتكتب الأداةُ
لمحراب في هذا المسار ملفَّ AppArmor يسمح له بوسيلة الحماية التي يعتمد عليها. والإذنُ لهذا المسار لا
لمحراب نفسِه: ما وُضع مكانَه بعدُ ناله، وما يشغّله محرابٌ (كطرفيّته وإضافاته) يناله كذلك، كما كان
لكلّ برنامجٍ على أوبنتو 22.04.

وبلا طرفيّة: انقر الأداةَ بالزرّ الأيمن ثمّ «Run as a Program» (أو ما يقابله بلغة نظامك)، فتُطلب كلمةُ
المرور في طرفيّةٍ تُفتح أو في نافذة، بحسب نظامك. وحيث لا طرفيّةَ تأتيك النتيجةُ إشعارًا إن كان نظامُك
يعرض الإشعارات.

وللإصدار الأحدث أغلق محرابًا، ثمّ شغّل هذا من هذا المجلّد، وضع اسمَ الأرشيف الجديد في التنزيلات مكانَ
NEW-ARCHIVE.tar.gz. فيحلّ الجديدُ محلَّ القديم هنا ويبقى الإذن:

  tar --strip-components=1 -xzf "$(xdg-user-dir DOWNLOAD)/NEW-ARCHIVE.tar.gz"

أمّا فكُّه بالفأرة فيضعه في مجلّدٍ جديدٍ باسم الإصدار: أزِل إذنَ هذا المجلّد، ثمّ شغّل الأداةَ في الجديد.

وقبل حذف المجلّد أو نقله أزِل إذنَه ومدخلَه في القائمة بهذا، ثمّ شغّل الأداةَ من مكانه الجديد إن نقلتَه:

  ./mihrab-sandbox-fix --remove

وعلى نظامٍ آخر تمنع نواتُه تلك الوسيلةَ (تقول لك رسالةُ bin/mihrab «نظامُك يمنع») تضع الأداةُ بدلَ
ذلك نسخةً من chrome-sandbox يملكها المدير في /usr/local/lib/mihrab. فهناك شغّلها ثانيةً بعد كلّ
إصدارٍ أحدث، ولا تصلح في مسارٍ فيه مسافة. وأمرُ الإزالة نفسُه يحذف النسخة، فشغّله كذلك قبل حذف
المجلّد أو نقله.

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
open. If you are updating and you put files of your own in /opt/mihrab, move them to your home folder before
you run the command: it deletes that whole folder and puts the new one in its place. Then paste the command
in the Arabic section above (it is the same in both languages) into a terminal and type your password when
asked. Then run /opt/mihrab/bin/mihrab. The same command updates to a newer release, and also fixes the
"nosuid" case: /opt is on the system disk. Or install the deb or rpm instead: then you need none of this.

Or keep it in this folder: run this in a terminal here and type your account password when asked:

  ./mihrab-sandbox-fix

Then open Mihrab from your applications menu, where the tool adds it, or as at the top of this file. The
tool writes an AppArmor profile that lets Mihrab at this path use the sandbox it relies on. The
permission is for the path, not for Mihrab: anything later put in its place gets it, and programs Mihrab
starts (such as its terminal and extensions) get it too, as every program did on Ubuntu 22.04.

Without a terminal: right-click the tool, then "Run as a Program". You are asked for the password in a
terminal that opens or in a window, depending on your system. Where there is no terminal, the result
arrives as a notification, if your system shows them.

For a newer release, close Mihrab, then run this from this folder, with the name of the new archive in
your Downloads folder in place of NEW-ARCHIVE.tar.gz. The new release replaces this one here and the
permission stays:

  tar --strip-components=1 -xzf "$(xdg-user-dir DOWNLOAD)/NEW-ARCHIVE.tar.gz"

Extracting it with the mouse puts it in a new folder named after the release instead: remove this
folder's permission, then run the tool in the new one.

Before deleting or moving the folder, remove its permission and menu entry with this, then run the
tool again from the new place if you moved it:

  ./mihrab-sandbox-fix --remove

On another system whose kernel blocks that sandbox (bin/mihrab says "this system blocks"), the tool puts
a root-owned copy of chrome-sandbox in /usr/local/lib/mihrab instead. There, run it again after every
newer release, and keep the folder on a path without spaces. ./mihrab-sandbox-fix --remove removes the
copy too: run it before deleting or moving the folder.

Full steps, and how to verify the archive's checksum first:

@@download_page@@#first-run-linux
