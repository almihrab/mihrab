// ر01 من الموقع إلى التثبيت [UXJ-01]: المبتدئةُ تريد محرابًا على جهازها. طريقُ كلِّ ملفٍّ هو ما يفعله صاحبُه فعلًا.
import { copyFileSync, existsSync, mkdirSync, readdirSync, readFileSync } from "node:fs";
import { homedir } from "node:os";
import { join } from "node:path";
import { sleep } from "./harness.mjs";
import { until } from "./app.mjs";
import { parseControls, run } from "./desktop.mjs";

/** يكتب ويندوز زرَّي التأكيد بلغة واجهته، لا المثبّت. */
const YES = /^(نعم|Yes)$/;

const shown = { goal: "أن تعرف أنّ محرابًا يعمل", expect: "نافذةُ محراب مفتوحة، والواجهةُ عربيّةٌ من اليمين، بلا رسالة خطأ" };

async function windowsSetup(step, { desktop, installer, installed }) {
  const controls = () => parseControls(desktop.ctl("controls", "setup"));
  const page = (title, ms = 30000) => until(`شاشة «${title}» في المثبّت`, () => controls().some(c => c.text.startsWith(title)) && controls(), ms, 700);
  const press = async (text, where = controls()) => {
    const c = where.find(x => /Button|Radio|Check/.test(x.cls) && x.on && x.text.startsWith(text));
    if (!c) throw new Error(`لا زرَّ «${text}» يعمل. الظاهر: ${where.filter(x => x.text).map(x => x.text.slice(0, 40)).join(" | ")}`);
    desktop.click(c.x, c.y); await sleep(900);
  };
  const openSetup = async () => { desktop.ctl("run", "C:\\ux\\setup.exe", ""); await page("اتفاقية الترخيص", 60000); };
  const agree = () => press("قرأت الاتفاقية");

  await step("open-setup", { goal: "أن تفتح الملفَّ الذي نزّلته", expect: "المثبّتُ بالعربيّة من اليمين، وشاشتُه الأولى الترخيص، و«التالي» معطّلٌ حتى توافق" }, async s => {
    console.log(desktop.ctl("prepare", installer));
    s.did("نقرتان على الملفّ المنزَّل"); await openSetup();
    if (controls().some(c => c.text === "التالي" && c.on)) throw new Error("«التالي» يعمل قبل الموافقة على الترخيص");
  });
  await step("cancel-midway", { goal: "أن تتراجع في وسط التثبيت", expect: "سؤالُ تأكيدٍ بالعربيّة" }, async s => {
    await agree(); await press("التالي"); await page("اختر مكان التثبيت");
    s.did("«التالي» ثمّ «إلغاء الأمر»"); await press("إلغاء الأمر");
    await until("سؤال تأكيد الإلغاء", () => controls().some(c => YES.test(c.text)));
  });
  await step("cancel-confirmed", { goal: "أن تتراجع في وسط التثبيت", expect: "يُغلق المثبّتُ ولا يبقى شيءٌ مثبَّتًا" }, async s => {
    s.did("«نعم»"); await press(controls().find(c => YES.test(c.text)).text);
    await until("إغلاق المثبّت", () => !controls().length);
    if (existsSync(installed)) throw new Error("بقي محرابٌ على الجهاز بعد الإلغاء");
  });
  await step("license", { goal: "أن تعيد التثبيت وتوافق على الترخيص", expect: "نصُّ الترخيص مقروء، و«التالي» صار يعمل" }, async s => {
    await openSetup(); s.did("نقر «قرأت الاتفاقية وأوافق على شروطها»"); await agree();
    await until("تفعيل «التالي»", () => controls().some(c => c.text === "التالي" && c.on));
  });
  for (const [id, title, goal, expect] of [
    ["folder", "اختر مكان التثبيت", "أن تعرف أين سيوضع محراب", "مجلّدٌ مقترحٌ وزرُّ استعراض"],
    ["start-menu", "اختر مجلد قائمة ابدأ", "أن تجد محرابًا لاحقًا في قائمة ابدأ", "اسمُ المجلّد «محراب»"],
    ["tasks", "اختر المهام الإضافية", "أن تختار ما يضاف", "الخياراتُ مفهومةٌ بالعربيّة، وحالتُها الافتراضيّة ظاهرة"],
    ["ready", "جاهز للتثبيت", "أن تراجع ما اختارته", "ملخّصٌ بالعربيّة وزرُّ «تثبيت»"],
  ]) await step(id, { goal, expect }, async s => { s.did("«التالي»"); await press("التالي"); await page(title); });
  await step("installing", { goal: "أن تعرف أنّ التثبيت يمضي", expect: "شريطُ تقدّمٍ ووصفٌ بالعربيّة" }, async s => {
    s.did("«تثبيت»"); await press("تثبيت"); await page("جاري التثبيت", 180000);
  });
  await step("finished", { goal: "أن تعرف أنّ التثبيت تمّ وما الخطوةُ التالية", expect: "رسالةُ اكتمالٍ تقول كيف تفتحه" }, () => page("اكتمل تثبيت محراب", 300000));
  const gone = () => until("انتهاء محراب", () => !desktop.running(), 30000, 1000);
  const open = async () => { await until("نافذة محراب", () => desktop.windows().some(w => /محراب/.test(w)), 60000, 1500); await sleep(10000); };
  await step("first-launch", { ...shown, goal: "أن تنهي المثبّتَ فيفتح محراب" }, async s => {
    s.did("«إنهاء»، و«تشغيل محراب» مختارٌ سلفًا"); await press("إنهاء");
    await until("إغلاق المثبّت", () => !controls().length, 30000);
    if (!existsSync(installed)) throw new Error(`المثبّتُ اكتمل ولا تطبيقَ في ${installed}`);
    await open();
  });
  await step("close-app", { goal: "أن تغلقه", expect: "تُغلق النافذةُ وينتهي البرنامج" }, async s => { s.did("Alt+F4"); desktop.key("alt", "f4"); await gone(); });
  await step("start-menu-launch", { ...shown, goal: "أن تجده غدًا في قائمة ابدأ" }, async s => {
    const dir = join(desktop.home, "AppData", "Roaming", "Microsoft", "Windows", "Start Menu", "Programs", "محراب");
    const link = existsSync(dir) && readdirSync(dir).find(f => f.startsWith("محراب") && f.endsWith(".lnk"));
    if (!link) throw new Error(`لا اختصارَ لمحراب في قائمة ابدأ: ${dir}`);
    // قائمةُ ابدأ الظاهرةُ لحساب العدّاء لا للمستخدم العاديّ، فيُفتح اختصارُها نفسُه.
    s.did("فتح اختصار محراب في قائمة ابدأ"); desktop.ctl("run", join(dir, link), ""); await open();
  });
  await step("close-again", { goal: "أن تغلقه", expect: "تُغلق النافذةُ وينتهي البرنامج" }, async s => { s.did("Alt+F4"); desktop.key("alt", "f4"); await gone(); });
}

async function macApp(step, { desktop, installer, installed }) {
  const unz = join(homedir(), "Downloads", "mihrab");
  await step("unzip", { goal: "أن تفكّ الملفَّ الذي نزّلته", expect: "مجلّدُ التنزيلات وفيه تطبيقُ محراب باسمه العربيّ وأيقونته" }, async s => {
    mkdirSync(unz, { recursive: true });
    copyFileSync(installer, join(homedir(), "Downloads", "Mihrab.zip"));
    s.did("فكُّ الضغط"); run("ditto", ["-xk", installer, unz], { timeout: 180000 });
    run("open", [unz]); await sleep(4000);
    if (!existsSync(join(unz, "محراب.app"))) throw new Error(`لا محراب.app في الأرشيف: ${readdirSync(unz)}`);
  });
  await step("move", { goal: "أن تضعه مع تطبيقاتها", expect: "محرابٌ في مجلّد التطبيقات" }, async s => {
    s.did("نقلُه إلى التطبيقات"); run("ditto", [join(unz, "محراب.app"), installed], { timeout: 180000 });
    // ما يضعه المتصفّحُ على الملفّ المنزَّل، وبدونه لا يظهر التحذيرُ الذي يراه كلُّ مستخدم.
    run("xattr", ["-rw", "com.apple.quarantine", `0081;${Math.floor(Date.now() / 1000).toString(16)};Safari;`, installed]);
    run("open", ["-R", installed]); await sleep(4000);
  });
  const ui = what => run("osascript", ["-e", `tell application "System Events" to tell process "CoreServicesUIAgent" to ${what}`]);
  await step("gatekeeper", { goal: "أن تفتحه أوّلَ مرّة", expect: "تحذيرُ ماك: لم يُتحقَّق من محراب. هذا معلومٌ ومشروحٌ في الموقع" }, async s => {
    s.did("فتحُه من التطبيقات"); desktop.start("open", [installed]);
    await until("أزرار تحذير ماك", () => /Done/.test(ui("get name of every button of window 1")), 90000, 2000);
  });
  await step("allow", { goal: "أن تسمح له بما كُتب في الموقع", expect: "يختفي التحذير، ولا رسالةَ بعد الأمر" }, async s => {
    s.did("Done"); ui('click button "Done" of window 1');
    s.did("xattr -dr com.apple.quarantine"); run("xattr", ["-dr", "com.apple.quarantine", installed]);
    await sleep(1500);
  });
  await step("first-launch", shown, async s => {
    s.did("فتحُه من التطبيقات ثانيةً"); desktop.start("open", [installed]);
    await until("نافذة محراب", () => desktop.windows().some(w => /^(Mihrab|محراب):/.test(w)), 60000, 1500); await sleep(10000);
  });
  await step("close-app", { goal: "أن تغلقه", expect: "ينتهي البرنامج" }, async s => {
    s.did("Cmd+Q"); desktop.key("cmd", "q"); await until("انتهاء محراب", () => !desktop.running(), 30000, 1000);
  });
}

async function debPackage(step, { desktop, installer, installed }) {
  await step("apt-install", { goal: "أن تثبّت الحزمةَ بأمر النظام", expect: "الطرفيّةُ تنتهي بلا خطأ" }, async s => {
    const done = "/tmp/mihrab-apt.rc";
    s.did("sudo apt install ./Mihrab.deb في الطرفيّة");
    // ‏apt يقرأ الحزمةَ بمستخدمه ‎_apt‎، ولا يصل إلى بيت العدّاء.
    copyFileSync(installer, "/tmp/Mihrab.deb");
    desktop.start("xterm", ["-geometry", "130x40", "-e", "bash", "-c", `sudo apt-get install -y /tmp/Mihrab.deb; echo $? > ${done}; sleep 8`]);
    await until("انتهاء apt", () => existsSync(done), 240000, 1000);
    const rc = readFileSync(done, "utf8").trim();
    if (rc !== "0") throw new Error(`apt خرج بـ${rc}`);
    if (!existsSync(installed)) throw new Error(`لا محرابَ في ${installed} بعد التثبيت`);
  });
  await step("find-in-menu", { goal: "أن تجده في قائمة التطبيقات باسمه العربيّ", expect: "محرابٌ باسمه وأيقونته في نتيجة البحث" }, async s => {
    await sleep(8000);
    desktop.start("xfce4-appfinder", []); await sleep(4000);
    s.did("بحثٌ عن «محراب»"); desktop.type("محراب"); await sleep(2500);
  });
  await step("first-launch", shown, async s => {
    s.did("Enter على النتيجة"); desktop.key("", "enter");
    await until("نافذة محراب", () => desktop.windows().some(w => /محراب/.test(w)), 60000, 1500); await sleep(10000);
  });
  await step("close-app", { goal: "أن تغلقه", expect: "تُغلق النافذة" }, async s => {
    s.did("Alt+F4"); desktop.key("alt", "f4");
    await until("انتهاء محراب", () => !desktop.running(), 30000, 1000);
  });
}

export default (step, ctx) => ({ win: windowsSetup, mac: macApp, linux: debPackage })[ctx.desktop.os](step, ctx);
