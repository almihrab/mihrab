// ‏r01 التثبيت [UXJ-01]: المبتدئةُ تريد محرابًا على جهازها. وما يُفعل بأمرٍ من النظام بدلَ الفأرة مذكورٌ في README.
import { copyFileSync, existsSync, mkdirSync, mkdtempSync, readdirSync, readFileSync, readlinkSync, rmSync, statSync, writeFileSync } from "node:fs";
import { homedir, tmpdir } from "node:os";
import { basename, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { sleep } from "./harness.mjs";
import { until } from "./app.mjs";
import { parseControls, run, UNZIPPED } from "./desktop.mjs";

/** يكتب ويندوز زرَّي التأكيد بلغة واجهته، لا المثبّت. */
const YES = /^(نعم|Yes)$/;

/** عنوانُ صفحة التثبيت كما يكتبه المعالجُ العربيّ (‏WizardInstalling في build/patch_installer_arabic.py). */
export const INSTALLING = "جارٍ التثبيت";
/** صفحةُ الخصوصيّة بعد الترخيص [INS-PRIV]. */
const PRIVACY = "الخصوصية";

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
    s.did("فتحُ ملفّ التثبيت"); await openSetup();
    if (controls().some(c => c.text === "التالي" && c.on)) throw new Error("«التالي» يعمل قبل الموافقة على الترخيص");
  });
  await step("cancel-midway", { goal: "أن تتراجع في وسط التثبيت", expect: "سؤالُ تأكيدٍ بالعربيّة" }, async s => {
    await agree(); await press("التالي"); await page(PRIVACY); await press("التالي"); await page("اختر مكان التثبيت");
    s.did("«التالي» ثمّ «إلغاء الأمر»"); await press("إلغاء الأمر");
    await until("سؤال تأكيد الإلغاء", () => controls().some(c => YES.test(c.text)));
  });
  await step("cancel-confirmed", { goal: "أن تتراجع في وسط التثبيت", expect: "يُغلق المثبّتُ ولا يبقى شيءٌ مثبَّتًا" }, async s => {
    const yes = controls().find(c => YES.test(c.text)).text; s.did(`«${yes}»`); await press(yes);
    await until("إغلاق المثبّت", () => !controls().length);
    if (existsSync(installed)) throw new Error("بقي محرابٌ على الجهاز بعد الإلغاء");
  });
  await step("license", { goal: "أن تعيد التثبيت وتوافق على الترخيص", expect: "نصُّ الترخيص مقروء، و«التالي» صار يعمل" }, async s => {
    await openSetup(); s.did("نقر «قرأت الاتفاقية وأوافق على شروطها»"); await agree();
    await until("تفعيل «التالي»", () => controls().some(c => c.text === "التالي" && c.on));
  });
  for (const [id, title, goal, expect] of [
    ["privacy", PRIVACY, "أن تعرف بمَ يتّصل محرابٌ قبل أن تثبّته", "ما يتّصل دون أن تطلب وما يوقفه، بالعربيّة ومن اليمين"],
    ["folder", "اختر مكان التثبيت", "أن تعرف أين سيوضع محراب", "مجلّدٌ مقترحٌ وزرُّ استعراض"],
    ["start-menu", "اختر مجلد قائمة ابدأ", "أن تجد محرابًا لاحقًا في قائمة ابدأ", "اسمُ المجلّد «محراب»"],
    ["tasks", "اختر المهام الإضافية", "أن تختار ما يضاف", "الخياراتُ مفهومةٌ بالعربيّة، وحالتُها الافتراضيّة ظاهرة"],
    ["ready", "جاهز للتثبيت", "أن تراجع ما اختارته", "ملخّصٌ بالعربيّة وزرُّ «تثبيت»"],
  ]) await step(id, { goal, expect }, async s => {
    s.did("«التالي»"); await press("التالي"); await page(title);
    // نصُّ الصفحة في عنصر RichEdit: عنوانُها وحده لا يقول إنّ فيها ما وُعد به.
    if (title === PRIVACY && !controls().some(c => /RichEdit/i.test(c.cls) && c.text.includes("محراب"))) throw new Error("صفحةُ الخصوصيّة بلا نصّ");
  });
  await step("installing", { goal: "أن تعرف أنّ التثبيت يمضي", expect: "شريطُ تقدّمٍ ووصفٌ بالعربيّة" }, async s => {
    s.did("«تثبيت»"); await press("تثبيت"); await page(INSTALLING, 180000);
  });
  await step("finished", { goal: "أن تعرف أنّ التثبيت تمّ وما الخطوةُ التالية", expect: "رسالةُ اكتمالٍ تقول كيف تفتحه" }, () => page("اكتمل تثبيت محراب", 300000));
  await step("first-launch", { ...shown, goal: "أن تنهي المثبّتَ فيفتح محراب" }, async s => {
    s.did("«إنهاء»، و«تشغيل محراب» مختارٌ سلفًا"); await press("إنهاء");
    await until("إغلاق المثبّت", () => !controls().length, 30000);
    if (!existsSync(installed)) throw new Error(`المثبّتُ اكتمل ولا تطبيقَ في ${installed}`);
    await desktop.opened();
  });
  await step("close-app", { goal: "أن تغلقه", expect: "تُغلق النافذةُ وينتهي البرنامج" }, async s => { s.did("Alt+F4"); await desktop.close("alt", "f4"); });
  await step("start-menu-launch", { ...shown, goal: "أن تجده غدًا في قائمة ابدأ" }, async s => {
    const dir = join(desktop.home, "AppData", "Roaming", "Microsoft", "Windows", "Start Menu", "Programs", "محراب");
    const link = existsSync(dir) && readdirSync(dir).find(f => f.startsWith("محراب") && f.endsWith(".lnk"));
    if (!link) throw new Error(`لا اختصارَ لمحراب في قائمة ابدأ: ${dir}`);
    // قائمةُ ابدأ الظاهرةُ لحساب العدّاء لا للمستخدم العاديّ، فيُفتح اختصارُها نفسُه.
    s.did("فتحُ مجلّد قائمة ابدأ «محراب» في مستكشف الملفّات"); desktop.start("explorer.exe", [dir]); await sleep(8000); await s.shot(); desktop.ctl("close-folders");
    await until("إغلاق المجلّد", () => !desktop.appWindow(), 15000, 700); // اسمُه «محراب»، فيُحسب نافذةَ التطبيق
    s.did("فتحُ اختصار محراب منه"); desktop.ctl("run", join(dir, link), ""); await desktop.opened();
  });
  await step("close-again", { goal: "أن تغلقه", expect: "تُغلق النافذةُ وينتهي البرنامج" }, async s => { s.did("Alt+F4"); await desktop.close("alt", "f4"); });
}

async function macApp(step, { desktop, installer, installed }) {
  const unz = join(homedir(), "Downloads", "mihrab");
  await step("unzip", { goal: "أن تفكّ الملفَّ الذي نزّلته", expect: "مجلّدُ التنزيلات وفيه تطبيقُ محراب باسمه العربيّ وأيقونته" }, async s => {
    mkdirSync(unz, { recursive: true });
    copyFileSync(installer, join(homedir(), "Downloads", "Mihrab.zip"));
    s.did("فكُّ الضغط بأمر ditto، وفتحُ المجلّد"); run("ditto", ["-xk", installer, unz], { timeout: 180000 });
    run("open", [unz]); await sleep(4000);
    if (!existsSync(join(unz, "محراب.app"))) throw new Error(`لا محراب.app في الأرشيف: ${readdirSync(unz)}`);
  });
  await step("move", { goal: "أن تضعه مع تطبيقاتها", expect: "محرابٌ في مجلّد التطبيقات" }, async s => {
    s.did("نقلُه إلى التطبيقات بأمر ditto"); run("ditto", [join(unz, "محراب.app"), installed], { timeout: 180000 });
    // ما يضعه المتصفّحُ على الملفّ المنزَّل، وبدونه لا يظهر التحذيرُ الذي يراه كلُّ مستخدم.
    run("xattr", ["-rw", "com.apple.quarantine", `0081;${Math.floor(Date.now() / 1000).toString(16)};Safari;`, installed]);
    run("open", ["-R", installed]); await sleep(4000);
  });
  const ui = what => run("osascript", ["-e", `tell application "System Events" to tell process "CoreServicesUIAgent" to ${what}`]);
  await step("gatekeeper", { goal: "أن تفتحه أوّلَ مرّة", expect: "تحذيرُ ماك: لم يُتحقَّق من محراب، وفيه Done وMove to Trash" }, async s => {
    s.did("فتحُه بأمر open"); desktop.start("open", [installed]);
    await until("أزرار تحذير ماك", () => /Done/.test(ui("get name of every button of window 1")), 90000, 2000);
  });
  await step("allow", { goal: "أن تسمح له بأمر الطرفيّة", expect: "يختفي التحذير، ولا رسالةَ بعد الأمر" }, async s => {
    s.did("نقرُ Done"); await desktop.clickElement('process "CoreServicesUIAgent"', 'button "Done" of window 1');
    // العمليّةُ قد تنتهي بعد آخر نوافذها، فيتعذّر سؤالُها عنها.
    const asking = () => run("osascript", ["-e", 'tell application "System Events" to exists process "CoreServicesUIAgent"']) === "true";
    await until("زوال تحذير ماك", () => !asking() || ui("count windows") === "0", 15000, 700);
    const command = `xattr -dr com.apple.quarantine ${installed}`;
    s.did(`${command} في الطرفيّة`); run("open", ["-a", "Terminal"]); await sleep(4000); desktop.type(command); await sleep(500); desktop.key("", "enter");
    await until("زوال الحجر عن محراب", () => !/com\.apple\.quarantine/.test(run("xattr", [installed])), 15000, 1000);
    await sleep(800); await s.shot(); run("pkill", ["-x", "Terminal"], { ok: [0, 1] });
  });
  await step("first-launch", shown, async s => {
    s.did("فتحُه بأمر open ثانيةً"); desktop.start("open", [installed]); await desktop.opened();
  });
  await step("close-app", { goal: "أن تغلقه", expect: "ينتهي البرنامج" }, async s => {
    s.did("Cmd+Q"); await desktop.close("cmd", "q");
  });
}

async function debPackage(step, { desktop, installer, installed }) {
  await step("apt-install", { goal: "أن تثبّت الحزمةَ بأمر النظام", expect: "الطرفيّةُ تنتهي بلا خطأ" }, async s => {
    const done = "/tmp/mihrab-apt.rc";
    s.did("sudo apt-get install -y /tmp/Mihrab.deb في الطرفيّة");
    // ‏apt يقرأ الحزمةَ بمستخدمه ‎_apt‎، ولا يصل إلى بيت العدّاء.
    copyFileSync(installer, "/tmp/Mihrab.deb");
    desktop.start("xterm", ["-geometry", "130x40", "-e", "bash", "-c", `sudo apt-get install -y /tmp/Mihrab.deb; echo $? > ${done}.tmp; mv ${done}.tmp ${done}; sleep 8`]);
    await until("انتهاء apt", () => existsSync(done), 240000, 1000);
    const rc = readFileSync(done, "utf8").trim();
    if (rc !== "0") throw new Error(`apt خرج بـ${rc}`);
    if (!existsSync(installed)) throw new Error(`لا محرابَ في ${installed} بعد التثبيت`);
  });
  await step("find-in-menu", { goal: "أن تجده في قائمة التطبيقات باسمه العربيّ", expect: "محرابٌ باسمه وأيقونته في نتيجة البحث. الحكمُ للصورة: القائمةُ لا يُقرأ ما فيها" }, async s => {
    await sleep(8000);
    desktop.start("xfce4-appfinder", []); await sleep(4000);
    s.did("بحثٌ عن «محراب»"); desktop.type("محراب"); await sleep(2500);
  });
  await step("first-launch", shown, async s => {
    s.did("Enter على النتيجة"); desktop.key("", "enter"); await desktop.opened();
  });
  await step("close-app", { goal: "أن تغلقه", expect: "تُغلق النافذة" }, async s => {
    s.did("Alt+F4"); await desktop.close("alt", "f4");
  });
}

/** ملفُّ zip على ويندوز: بلا مثبّت، يُفكّ في التنزيلات ويُفتح محرابٌ من مجلّده. */
async function windowsZip(step, { desktop, installer, installed }) {
  const dir = UNZIPPED.win, zip = join(desktop.home, "Downloads", "Mihrab.zip");
  const folderOpen = () => desktop.windows().some(w => w === "Mihrab" || w.startsWith("Mihrab -"));
  await step("unzip", { goal: "أن تفكّ الملفَّ الذي نزّلته", expect: "مجلّدٌ فيه Mihrab.exe بأيقونة محراب" }, async s => {
    console.log(desktop.ctl("prepare", installer));
    rmSync(dir, { recursive: true, force: true });
    copyFileSync(installer, zip);
    // علامةُ «من الإنترنت» كما يضعها المتصفّح، و«استخراج الكلّ» ينقلها إلى ما فكّه: بدونها لا يظهر تحذيرُ ويندوز الذي يراه كلُّ من نزّله.
    s.did("«استخراج الكلّ» إلى Downloads\\Mihrab بالمستكشف، ثمّ فتحُ المجلّد"); console.log(desktop.ctl("unzip-downloaded", zip, dir));
    let count = -1;
    await until("اكتمال الاستخراج", () => { const n = existsSync(installed) && readdirSync(dir, { recursive: true }).length; const same = n && n === count; count = n; return same; }, 600000, 3000);
    desktop.start("explorer.exe", [dir]); await until("نافذة المجلّد", folderOpen, 15000, 700); await sleep(3000); await s.shot();
    desktop.ctl("close-folders"); await until("إغلاق المجلّد", () => !folderOpen(), 15000, 700);
  });
  await step("first-launch", { ...shown, goal: "أن تفتح Mihrab.exe من المجلّد", expect: `${shown.expect}. وإن حذّر ويندوز من ملفٍّ نزّلته فالتحذيرُ يُصوَّر ثمّ يُقبل` }, async s => {
    s.did("فتحُ Mihrab.exe"); desktop.ctl("run", installed, "");
    const warning = () => desktop.windows().find(w => /Security Warning|SmartScreen|protected your PC/i.test(w));
    const seen = await until("نافذة محراب أو تحذير ويندوز", () => (desktop.appWindow() && "app") || warning(), 60000, 1000);
    if (seen !== "app") {
      await s.shot(); s.did(`تحذير ويندوز «${seen}»، ثمّ «Run»`);
      const run = parseControls(desktop.ctl("controls", "cmd")).find(c => /Button/.test(c.cls) && c.on && /^Run( anyway)?$/.test(c.text));
      if (!run) throw new Error(`لا زرَّ Run في التحذير. النوافذ: ${desktop.windows().join(" | ")}`);
      desktop.click(run.x, run.y);
    }
    await desktop.opened();
  });
  await step("close-app", { goal: "أن تغلقه", expect: "تُغلق النافذةُ وينتهي البرنامج" }, async s => {
    // من يفتحه بنقرتين في المستكشف يجده في المقدّمة، وتشغيلُه بمستخدمٍ آخر قد لا يعطيه التركيز.
    s.did("نقرةٌ في شريط الحالة ثمّ Alt+F4"); desktop.ctl("focus", "Mihrab"); await desktop.close("alt", "f4");
  });
}

/** أرشيفُ tar على لينكس: يُفكّ في التنزيلات بأمرٍ في الطرفيّة، ولا يُضاف إلى قائمة التطبيقات. */
async function linuxTar(step, { desktop, installer, installed }) {
  const dir = UNZIPPED.linux, done = "/tmp/mihrab-tar.rc";
  await step("untar", { goal: "أن تفكّ الأرشيفَ الذي نزّلته", expect: "الطرفيّةُ تنتهي بلا خطأ، وفي المجلّد ملفُّ mihrab" }, async s => {
    const archive = join(homedir(), "Downloads", "Mihrab.tar.gz");
    // بقايا تشغيلةٍ سابقة تجعل الخطوةَ تنجح قبل أن يعمل tar.
    rmSync(done, { force: true }); rmSync(dir, { recursive: true, force: true });
    mkdirSync(dir, { recursive: true }); copyFileSync(installer, archive);
    const command = `tar -xzf ${archive} -C ${dir}`;
    s.did(`${command} في الطرفيّة`);
    desktop.start("xterm", ["-geometry", "130x40", "-e", "bash", "-c", `${command}; echo $? > ${done}.tmp; mv ${done}.tmp ${done}; ls -l ${dir} | head -30; sleep 10`]);
    await until("انتهاء tar", () => existsSync(done), 240000, 1000);
    const rc = readFileSync(done, "utf8").trim();
    if (rc !== "0") throw new Error(`tar خرج بـ${rc}`);
    if (!existsSync(installed)) throw new Error(`لا mihrab في ${dir}: ${readdirSync(dir).slice(0, 20)}`);
    await sleep(1500);
  });
  await step("first-launch", { ...shown, goal: "أن تفتح محرابًا من مجلّده في الطرفيّة", expect: `${shown.expect}، ولا خطأَ في الطرفيّة` }, async s => {
    await sleep(9000); // تُغلق طرفيّةُ tar نفسُها
    // من الطرفيّة كما يفعل من فكّ الأرشيف، فما يطبعه محرابٌ إن لم يفتح يُرى في الصورة ويُكتب في السجلّ. والمسارُ كاملٌ لأنّ PROCESS يطابقه.
    const log = "/tmp/mihrab-tar-launch.log"; rmSync(log, { force: true });
    s.did(`${installed} في الطرفيّة`);
    desktop.start("xterm", ["-geometry", "130x20+0+0", "-e", "bash", "-c", `${installed} 2>&1 | tee ${log}; sleep 30`]);
    try { await desktop.opened(); } catch (e) {
      await s.shot();
      throw new Error(`${e.message}. وطبع: ${existsSync(log) ? readFileSync(log, "utf8").trim().slice(-600) : "(لا شيء)"}`);
    }
  });
  await step("close-app", { goal: "أن تغلقه", expect: "تُغلق النافذة" }, async s => { s.did("Alt+F4"); await desktop.close("alt", "f4"); });
}

/** أمرا صفحة التنزيل في «أوّل تشغيل» كما يولّدهما site/sitegen/pages.py، واسمُ الأرشيف المنشور الذي فيهما [TAR-01]. */
function pageCommands() {
  const HERE = dirname(fileURLToPath(import.meta.url));
  const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })(); // جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
  const site = join(ROOT, "site");
  const py = `import html, json, sys; sys.path.insert(0, ${JSON.stringify(site)}); from sitegen import pages; `
    + 'print(json.dumps([html.unescape(pages._tar_opt_install()), pages.TAR_OPT_RUN, '
    + 'next(a["file"] for a in pages.RELEASES["assets"] if a.get("id") == "linux-x64-tar")]))';
  const [install, start, published] = JSON.parse(run("python3", ["-B", "-c", py]));
  return { install, start, published };
}

/** أرشيفُ tar في ‎/opt‎ بأمر صفحة التنزيل نفسِه [TAR-01]: على 24.04 لا يُفتح ما فكّه المستخدمُ بحسابه. */
async function linuxTarOpt(step, { desktop, installer, installed }) {
  const page = pageCommands();
  // الأمرُ يحمل اسمَ الأرشيف المنشور، والمختبَرُ من تشغيلة البناء: يوضع اسمُه مكانه، ولا يُمسّ غيرُه.
  if (page.install.split(page.published).length !== 2) throw new Error(`اسمُ الأرشيف المنشور ليس في أمر الصفحة مرّةً واحدة: ${page.install}`);
  if (page.start !== installed) throw new Error(`أمرُ التشغيل في الصفحة ${page.start}، والهدفُ يفتح ${installed}`);
  const script = "/tmp/mihrab-opt.sh";
  writeFileSync(script, page.install.replace(page.published, basename(installer)) + "\n");
  /** يلصق أمرَ الصفحة في طرفيّةٍ تُفتح في البيت كما تُفتح للمستخدم، ويعيد رمزَ خروجه. */
  const paste = async (label, done) => {
    rmSync(done, { force: true });
    desktop.start("xterm", ["-geometry", "130x40", "-e", "bash", "-c", `cd; cat ${script}; bash ${script}; echo $? > ${done}.tmp; mv ${done}.tmp ${done}; ls -l /opt/mihrab | head -20; sleep 10`]);
    await until(label, () => existsSync(done), 300000, 1000);
    return readFileSync(done, "utf8").trim();
  };
  const owners = () => run("stat", ["-c", "%n %U:%G %a", "/opt/mihrab", "/opt/mihrab/chrome-sandbox"]);
  /** ما يكتب فيه حسابُ المستخدم من التثبيت: البتّاتُ وحدَها لا تكفي، فقوائمُ ACL قد تعطي الكتابة. */
  const writable = () => run("bash", ["-c", 'for f in /opt/mihrab /opt/mihrab/bin /opt/mihrab/mihrab /opt/mihrab/chrome-sandbox /opt/mihrab/bin/mihrab; do [ -w "$f" ] && echo "$f"; done; true']);
  const config = join(homedir(), ".config", "Mihrab");

  await step("opt-install", { goal: "أن تضع الأرشيفَ في ‎/opt‎ بأمر صفحة التنزيل", expect: "الطرفيّةُ تنتهي بلا خطأ، و‎/opt/mihrab‎ للمدير لا يكتب فيه حسابُ المستخدم، و‎chrome-sandbox‎ للمدير ببتّ setuid" }, async s => {
    // في التنزيلات باسمه كما ينزّله المتصفّح: أمرُ الصفحة يبحث عنه هناك بـ‏xdg-user-dir.
    const downloads = run("xdg-user-dir", ["DOWNLOAD"]);
    mkdirSync(downloads, { recursive: true }); copyFileSync(installer, join(downloads, basename(installer)));
    s.did(`لصقُ أمر الصفحة في الطرفيّة (‏${downloads})`);
    const rc = await paste("انتهاء الأمر", "/tmp/mihrab-opt.rc");
    if (rc !== "0") throw new Error(`أمرُ الصفحة خرج بـ${rc}`);
    // قوائمُ ACL في السجلّ: ‏/opt على العدّاء فيه ACL افتراضيّ، فيه صار المجلّدُ 777 بلا ‎-m 755‎.
    console.log(run("bash", ["-c", "getfacl -p /opt /opt/mihrab /opt/mihrab/chrome-sandbox 2>&1 || true"]));
    const got = owners();
    if (got !== "/opt/mihrab root:root 755\n/opt/mihrab/chrome-sandbox root:root 4755") throw new Error(`المالكُ والأذونات: ${got}`);
    const open = writable();
    if (open) throw new Error(`يكتب فيه حسابُ المستخدم: ${open}`);
    await sleep(1500);
  });
  await step("first-launch", { ...shown, goal: "أن تفتح محرابًا بأمر الصفحة الثاني", expect: `${shown.expect}، ولا خطأَ في الطرفيّة` }, async s => {
    await sleep(9000); // تُغلق طرفيّةُ الأمر الأوّل نفسُها
    const log = "/tmp/mihrab-opt-launch.log"; rmSync(log, { force: true });
    s.did(`${page.start} في الطرفيّة`);
    desktop.start("xterm", ["-geometry", "130x20+0+0", "-e", "bash", "-c", `${page.start} 2>&1 | tee ${log}; sleep 30`]);
    try { await desktop.opened(); } catch (e) {
      await s.shot();
      // ‏bin/mihrab يفصل التطبيقَ عن الطرفيّة، فما يطبعه حين لا يُفتح يُرى بتشغيله هو مباشرة.
      const why = mkdtempSync(join(tmpdir(), "mihrab-opt-why-"));
      const direct = run("bash", ["-c", `timeout 20 /opt/mihrab/mihrab --user-data-dir=${why} 2>&1 | tail -5`], { ok: [0, 1, 124] });
      throw new Error(`${e.message}. وطبع: ${existsSync(log) ? readFileSync(log, "utf8").trim().slice(-300) : "(لا شيء)"}. ومباشرةً: ${direct.slice(-600)}`);
    }
  });
  await step("sandbox", { goal: "أن يعمل محرابٌ بحاجزه لا بلا حاجز", expect: "النواةُ تمنع مساحاتِ الأسماء لغير المدير، ومُصيِّراتُ محراب في مساحتَي pid وnet غيرِ مساحتنا وعليها مرشّحُ Seccomp، ولا ‎--no-sandbox‎ في أيّ عمليّة" }, async s => {
    // بلا المنع لا يُحتاج ‏chrome-sandbox أصلًا، فلا تُثبت الخطوةُ شيئًا.
    const restrict = readFileSync("/proc/sys/kernel/apparmor_restrict_unprivileged_userns", "utf8").trim();
    if (restrict !== "1") throw new Error(`kernel.apparmor_restrict_unprivileged_userns=${restrict}: لا منعَ هنا، فالخطوةُ لا تقيس الحاجز`);
    const all = run("pgrep", ["-af", "^/opt/mihrab/mihrab( |$)"], { ok: [0, 1] }).split("\n").filter(Boolean);
    const loose = all.filter(l => l.includes("--no-sandbox"));
    if (loose.length) throw new Error(`عمليّاتٌ بلا حاجز: ${loose.map(l => l.slice(0, 200)).join(" | ")}`);
    const renderers = all.filter(l => l.includes("--type=renderer")).map(l => l.split(" ")[0]);
    if (!renderers.length) throw new Error(`لا مُصيِّر. العمليّات: ${all.map(l => l.slice(0, 120)).join(" | ")}`);
    const ours = readlinkSync("/proc/self/ns/net");
    const seen = renderers.map(pid => {
      const status = readFileSync(`/proc/${pid}/status`, "utf8");
      const field = k => (status.match(new RegExp(`^${k}:\\s*(.*)$`, "m")) || [])[1]?.trim();
      // مساحةُ الشبكة لا تُقرأ إلّا بالمدير: العمليّةُ المعزولة لا يتتبّعها مالكُها.
      return { pid, seccomp: field("Seccomp"), nspid: field("NSpid"), net: run("sudo", ["readlink", `/proc/${pid}/ns/net`]) };
    });
    console.log(JSON.stringify({ restrict, ours, renderers: seen }));
    s.did(`قراءةُ ‎/proc‎ لـ${seen.length} مُصيِّر`);
    const bad = seen.filter(r => r.seccomp !== "2" || (r.nspid || "").split(/\s+/).length < 2 || r.net === ours);
    if (bad.length) throw new Error(`مُصيِّراتٌ بلا حاجز: ${JSON.stringify(bad)}`);
  });
  await step("close-app", { goal: "أن تغلقه", expect: "تُغلق النافذة" }, async s => { s.did("Alt+F4"); await desktop.close("alt", "f4"); });
  await step("reinstall", { goal: "أن تحدّثه بالأمر نفسِه، كما تقول الصفحة", expect: `الأمرُ ينجح ومحرابٌ في مكانه للمدير، وإعداداتُه في ${config} باقية` }, async s => {
    await sleep(9000);
    if (!existsSync(config)) throw new Error(`لا إعداداتَ في ${config} بعد أوّل تشغيل`);
    const mark = join(config, "mihrab-ux-reinstall.txt"); writeFileSync(mark, "قبل التحديث\n");
    s.did("لصقُ أمر الصفحة نفسِه مرّةً ثانية");
    const rc = await paste("انتهاء الأمر الثاني", "/tmp/mihrab-opt2.rc");
    if (rc !== "0") throw new Error(`أمرُ الصفحة خرج في المرّة الثانية بـ${rc}`);
    if (!existsSync(installed) || existsSync("/opt/mihrab.new")) throw new Error(`بعد التحديث: ${installed} ${existsSync(installed) ? "موجود" : "غائب"}، و‎/opt/mihrab.new‎ ${existsSync("/opt/mihrab.new") ? "باقٍ" : "غائب"}`);
    const got = owners();
    if (got !== "/opt/mihrab root:root 755\n/opt/mihrab/chrome-sandbox root:root 4755") throw new Error(`المالكُ والأذونات بعد التحديث: ${got}`);
    const open = writable();
    if (open) throw new Error(`يكتب فيه حسابُ المستخدم بعد التحديث: ${open}`);
    if (!existsSync(mark)) throw new Error(`مسّ التحديثُ ${config}`);
    rmSync(mark);
  });
}

const INSTALL = { "win-x64-setup": windowsSetup, "win-x64-zip": windowsZip, "mac-arm64": macApp, "mac-x64": macApp, "linux-x64-deb": debPackage, "linux-x64-tar": linuxTar, "linux-x64-tar-opt": linuxTarOpt };
export default (step, ctx) => {
  if (!INSTALL[ctx.target]) throw new Error(`لا طريقةَ تثبيتٍ للهدف ${ctx.target} في r01-install.mjs`);
  return INSTALL[ctx.target](step, ctx);
};
