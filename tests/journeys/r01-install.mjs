// ‏r01 التثبيت [UXJ-01]: المبتدئةُ تريد محرابًا على جهازها. وما يُفعل بأمرٍ من النظام بدلَ الفأرة مذكورٌ في README.
import { copyFileSync, existsSync, lstatSync, mkdirSync, mkdtempSync, readFileSync, readdirSync, realpathSync, rmSync, statSync, writeFileSync } from "node:fs";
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
    console.log(desktop.ctl("prepare", installer, process.execPath));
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

/** حزمةُ النظام بأمرها في الطرفيّة. ‏apt يقرأ الحزمةَ بمستخدمه ‎_apt‎ ولا يصل إلى بيت العدّاء، وdnf يقرؤها بالمدير من التنزيلات. */
const PACKAGES = {
  "linux-x64-deb": { tool: "apt", file: "/tmp/Mihrab.deb", command: "sudo apt-get install -y /tmp/Mihrab.deb" },
  "linux-x64-rpm": { tool: "dnf", file: join(homedir(), "Downloads", "Mihrab.rpm"), command: `sudo dnf install -y ${join(homedir(), "Downloads", "Mihrab.rpm")}` },
};

async function linuxPackage(step, { desktop, installer, installed, target }) {
  const { tool, file, command } = PACKAGES[target];
  await step(`${tool}-install`, { goal: "أن تثبّت الحزمةَ بأمر النظام", expect: "الطرفيّةُ تنتهي بلا خطأ" }, async s => {
    const done = `/tmp/mihrab-${tool}.rc`;
    s.did(`${command} في الطرفيّة`);
    mkdirSync(dirname(file), { recursive: true }); copyFileSync(installer, file);
    desktop.start("xterm", ["-geometry", "130x40", "-e", "bash", "-c", `${command}; echo $? > ${done}.tmp; mv ${done}.tmp ${done}; sleep 8`]);
    await until(`انتهاء ${tool}`, () => existsSync(done), 240000, 1000);
    const rc = readFileSync(done, "utf8").trim();
    if (rc !== "0") throw new Error(`${tool} خرج بـ${rc}`);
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
    console.log(desktop.ctl("prepare", installer, process.execPath));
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
    mkdirSync(dirname(dir), { recursive: true }); copyFileSync(installer, archive);
    // في التنزيلات نفسِها: الأرشيفُ مجلّدٌ واحد [T153]، فلا مجلّدَ يُنشأ قبله.
    const command = `tar -xzf ${archive} -C ${dirname(dir)}`;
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

/** أمرا صفحة التنزيل في «أوّل تشغيل» كما يولّدهما site/sitegen/pages.py، واسمُ الأرشيف المنشور الذي فيهما [TAR-01].
 *  بلا وسوم الصفحة: كلُّ سطرٍ في `span.cmd-line` ‏[T154]، والمتصفّحُ ينسخ النصَّ وحدَه. */
export function pageCommands() {
  const HERE = dirname(fileURLToPath(import.meta.url));
  const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })(); // جذر المستودع: أوّلُ أبٍ فيه upstream.json، لا عدُّ مستويات
  const site = join(ROOT, "site");
  const lib = join(ROOT, "build", "lib");
  const py = `import html, json, re, sys; sys.path[:0] = [${JSON.stringify(site)}, ${JSON.stringify(lib)}]; from sitegen import pages; import urls; `
    + 'print(json.dumps([html.unescape(re.sub(r"</?span[^>]*>", "", pages._tar_opt_install())), pages.TAR_OPT_RUN, '
    + 'next(a["file"] for a in pages.RELEASES["assets"] if a.get("id") == "linux-x64-tar"), '
    + 'urls.get("download_page") + "#first-run-linux"]))';
  const [install, start, published, link] = JSON.parse(run(process.platform === "win32" ? "python" : "python3", ["-B", "-c", py]));
  return { install, start, published, link };
}

/** رايةٌ تطفئ حاجزًا من حواجز كروميوم. و‎--no-zygote-sandbox‎ ليست منها: عمليّةٌ بلا زايغوت، وحاجزُها عليها. */
const SANDBOX_OFF = /--(no-sandbox|disable-(gpu-|seccomp-filter-|namespace-|setuid-)?sandbox)\b/;

/** أرشيفُ tar في ‎/opt‎ بأمر صفحة التنزيل نفسِه [TAR-01]: على 24.04 لا يُفتح ما فكّه المستخدمُ بحسابه. */
async function linuxTarOpt(step, { desktop, installer, installed }) {
  const page = pageCommands();
  const name = basename(installer);
  // الأمرُ يحمل اسمَ الأرشيف المنشور، والمختبَرُ من تشغيلة البناء: يوضع اسمُه مكانه، ولا يُمسّ غيرُه.
  // والاسمُ يدخل bash بلا علامات اقتباس، كما في الصفحة.
  const parts = page.install.split(page.published);
  if (parts.length !== 2) throw new Error(`اسمُ الأرشيف المنشور ليس في أمر الصفحة مرّةً واحدة: ${page.install}`);
  if (!/^[\w.+-]+$/.test(name)) throw new Error(`اسمُ الأرشيف المختبَر فيه ما يفسّره bash: ${name}`);
  if (page.start !== installed) throw new Error(`أمرُ التشغيل في الصفحة ${page.start}، والهدفُ يفتح ${installed}`);
  const work = mkdtempSync(join(tmpdir(), "mihrab-opt-"));
  const script = join(work, "page.sh");
  writeFileSync(script, parts.join(name) + "\n");
  const TERM = "mihrab-ux-term";
  // بعمليّتها لا بنافذتها: ‏wmctrl يخرج بخطأ ما دام سطحُ المكتب بلا نافذة.
  const termOpen = () => run("pgrep", ["-f", `^xterm -T ${TERM} `], { ok: [0, 1] }) !== "";
  /** طرفيّةٌ باسمٍ تعرفها الرحلة، تُغلق نفسَها حين ينتهي ما فيها: لا يأخذ Alt+F4 طرفيّةً بدلَ محراب. */
  const term = async (geometry, bash) => {
    await until("إغلاق الطرفيّة السابقة", () => !termOpen(), 60000, 1000);
    desktop.start("xterm", ["-T", TERM, "-geometry", geometry, "-e", "bash", "-c", bash]);
  };
  /** يشغّل أمرَ الصفحة في طرفيّةٍ تُفتح في البيت كما تُفتح للمستخدم، ويعيد رمزَ خروجه. */
  const runPage = async (label, done) => {
    rmSync(done, { force: true });
    await term("130x40", `cd; cat ${script}; bash ${script}; rc=$?; echo "--- journey check, not part of the command: rc=$rc ---"; ls -l /opt/mihrab | head -20; echo $rc > ${done}.tmp; mv ${done}.tmp ${done}; sleep 6`);
    await until(label, () => existsSync(done), 300000, 1000);
    return readFileSync(done, "utf8").trim();
  };
  const owners = () => run("stat", ["-c", "%n %U:%G %a", "/opt/mihrab", "/opt/mihrab/chrome-sandbox"]);
  const OWNED = "/opt/mihrab root:root 755\n/opt/mihrab/chrome-sandbox root:root 4755";
  /** ما في التثبيت كلِّه ويكتب فيه حسابُ المستخدم أو لا يملكه المدير. ‏`-writable` بـaccess(2)، فيرى قوائمَ ACL. */
  const loose = () => run("bash", ["-c", "find /opt/mihrab \\( -writable -o ! -user root \\) -print | head -20"]);
  const settled = async (what) => {
    const got = owners();
    if (got !== OWNED) throw new Error(`المالكُ والأذونات${what}: ${got}`);
    const open = loose();
    if (open) throw new Error(`في التثبيت ما يكتب فيه حسابُ المستخدم أو لا يملكه المدير${what}: ${open}`);
  };
  const config = join(homedir(), ".config", "Mihrab");
  const did = "تشغيلُ أمر الصفحة نفسِه في الطرفيّة من ملفّ، بدلَ لصقه (‏sudo على العدّاء بلا كلمة مرور)";

  /** يشغّل bin/mihrab من مجلّدٍ في طرفيّة، وينتظر أن يرفض: يخرج بـ1 ويطبع السببَ والعلاجَ والرابط، ولا يبدأ محراب. */
  const refused = async (s, dir, tag, [ar, en] = ["أوبنتو 24.04", "Ubuntu 24.04"]) => {
    const bin = join(dir, "bin", basename(installed)), log = join(work, `${tag}.log`), done = join(work, `${tag}.rc`);
    await term("130x20+0+0", `echo "\\$ ${bin}"; ${bin} 2>&1 | tee ${log}; echo \${PIPESTATUS[0]} > ${done}.tmp; mv ${done}.tmp ${done}; sleep 12`);
    await until("خروج محراب", () => existsSync(done), 60000, 500);
    const rc = readFileSync(done, "utf8").trim(), said = readFileSync(log, "utf8");
    const lines = said.trim().split("\n");
    // بالعربيّة السببُ والعلاج، ثمّ بالإنجليزيّة، ثمّ أمرُ ‎mihrab-sandbox-fix‎ بمسار المجلّد [T150]، والرابطُ وحدَه آخرًا
    // ‏(‏build/lib/tar_sandbox_check.sh).
    if (rc !== "1" || lines.length !== 6 || lines[5] !== page.link || !lines[0].includes(ar) || !lines[2].includes(en)
        || !lines[1].includes("/opt") || !lines[3].includes("/opt") || lines[4] !== `  "${dir}/mihrab-sandbox-fix"`)
      throw new Error(`خرج بـ${rc} وطبع: ${said.slice(-800)}`);
    const started = run("pgrep", ["-af", `^${join(dir, basename(installed))}( |$)`], { ok: [0, 1] });
    if (started) throw new Error(`بدأ محرابٌ مع الرسالة: ${started.slice(0, 300)}`);
    console.log(said);
    await sleep(1500); // الطرفيّةُ مفتوحةٌ في الصورة
  };
  const TOP = basename(UNZIPPED.linux); // المجلّدُ الذي في أعلى الأرشيف [T153]
  /** معرّفاتُ المساحات الثلاث. تُقرأ بالمدير: العمليّةُ المعزولة لا يتتبّعها مالكُها. وما لا يشبه ‎net:[رقم]‎ خطأ، لا مساحةٌ أخرى. */
  const spaces = pid => {
    const out = run("sudo", ["readlink", ...["net", "pid", "user"].map(k => `/proc/${pid}/ns/${k}`)]).split("\n");
    const [net, pidNs, user] = out;
    if (!/^net:\[\d+\]$/.test(net) || !/^pid:\[\d+\]$/.test(pidNs) || !/^user:\[\d+\]$/.test(user) || out.length !== 3)
      throw new Error(`قراءةُ مساحات ${pid} غيرُ مفهومة: ${out.join(" | ")}`);
    return { net, pid: pidNs, user };
  };
  /** حاجزُ chrome-sandbox على كلّ مُصيِّر: مساحتا pid وnet غيرُ مساحتنا، ومساحةُ المستخدم مساحتُنا، ومرشّحُ Seccomp. */
  const suidSandboxed = (s, renderers, more) => {
    const ours = spaces(process.pid);
    const seen = renderers.map(pid => {
      const status = readFileSync(`/proc/${pid}/status`, "utf8");
      return { pid, seccomp: (status.match(/^Seccomp:\s*(\d+)$/m) || [])[1], ...spaces(pid) };
    });
    console.log(JSON.stringify({ ...more, ours, renderers: seen }));
    s.did(`قراءةُ ‎/proc‎ لـ${seen.length} مُصيِّر`);
    const bad = seen.filter(r => r.seccomp !== "2" || r.net === ours.net || r.pid === ours.pid || r.user !== ours.user);
    if (bad.length) throw new Error(`مُصيِّراتٌ بلا حاجز chrome-sandbox: ${JSON.stringify(bad)}، ومساحاتُنا ${JSON.stringify(ours)}`);
  };
  // في البيت كما يفكّه المستخدم، لا في ‎/tmp‎: هناك ترفض الأداةُ أن تعمل، فلا تذكرها الرسالة [T152].
  const mineRoot = join(homedir(), "mihrab-ux-mine");
  const mine = join(mineRoot, TOP), moved = "/opt/mihrab-ux-moved";

  await step("user-folder", { goal: "أن تفتح محرابًا من مجلّدٍ فككتَ فيه الأرشيفَ بحسابك", expect: "لا يُفتح، وتقول الطرفيّةُ لماذا بالعربيّة ثمّ بالإنجليزيّة، وأين أمرُ ‎/opt‎ في صفحة التنزيل برابطه" }, async s => {
    // ما يفعله من لم يقرأ الصفحة: يفكّ الأرشيفَ في مجلّدٍ له ويشغّل bin/mihrab. ‏chrome-sandbox فيه ملكُه بلا setuid.
    if (existsSync(mineRoot)) throw new Error(`${mineRoot} قبل الفكّ`);
    mkdirSync(mineRoot);
    run("tar", ["-xzf", installer, "-C", mineRoot]);
    s.did(`فكُّ الأرشيف بحساب المستخدم في ${mineRoot}، ثمّ bin/mihrab منه في الطرفيّة`);
    await refused(s, mine, "user");
  });
  await step("user-folder-moved", { goal: "أن تنقل المجلّدَ نفسَه إلى ‎/opt‎ بدل أمر الصفحة", expect: "لا يُفتح كذلك، والرسالةُ نفسُها: النقلُ لا يجعل chrome-sandbox للمدير" }, async s => {
    // ‏`sudo mv` يُبقي المالكَ والأذونات: الرسالةُ تقول «نقلُ هذا المجلّد لا يكفي»، وهنا يُقاس أنّه لا يكفي.
    if (existsSync(moved)) throw new Error(`${moved} قبل النقل`);
    run("sudo", ["mv", mine, moved]);
    s.did(`sudo mv ${mine} ${moved}، ثمّ bin/mihrab منه في الطرفيّة`);
    try { await refused(s, moved, "moved"); } finally { run("sudo", ["rm", "-rf", moved]); rmSync(mineRoot, { recursive: true, force: true }); }
  });
  // ‏[T150] العلاجُ الثالث في المجلّد نفسِه: ‏mihrab-sandbox-fix يكتب لمحراب هناك ملفَّ AppArmor. والمسارُ في البيت كما
  // يفكّه المستخدم (الأداةُ ترفض ما تحت ‎/tmp‎: يكتب فيه غيرُه)، عربيٌّ وآخرُه mihrab-linux-x64/mihrab كما يعرفه `PROCESS` في
  // desktop.mjs (بلا مسافة: المسافةُ قيست في استطلاع T150).
  const fixedRoot = join(homedir(), "تجربة-الأداة");
  const fixed = join(fixedRoot, TOP);
  const fixTool = join(fixed, "mihrab-sandbox-fix");
  const header = "# mihrab-sandbox-fix target: " + join(fixed, basename(installed));
  const profiles = () => run("sudo", ["bash", "-c", 'grep -lxF -- "$1" "$2"/mihrab-* 2>/dev/null; true', "bash", header, "/etc/apparmor.d"]);
  /** يشغّل الأداةَ في طرفيّة كما يشغّلها المستخدم، ويعيد رمزَ خروجها (‏sudo على العدّاء بلا كلمة مرور). */
  const fixRun = async (tag, args) => {
    const done = join(work, `${tag}.rc`);
    rmSync(done, { force: true });
    await term("130x20+0+0", `cd ${fixed}; echo "\\$ ./mihrab-sandbox-fix ${args}"; ./mihrab-sandbox-fix ${args}; echo $? > ${done}.tmp; mv ${done}.tmp ${done}; sleep 4`);
    await until("انتهاء الأداة", () => existsSync(done), 120000, 1000);
    return readFileSync(done, "utf8").trim();
  };
  await step("user-folder-fix", { goal: "أن تفتح محرابًا من مجلّدك بـ‎./mihrab-sandbox-fix‎ كما تقول الرسالة", expect: "الأداةُ تنتهي بلا خطأ بعد كلمة المرور، ثمّ يُفتح محرابٌ من المجلّد نفسِه، ومُصيِّراتُه في مساحة مستخدمٍ غيرِ مساحتنا وعليها مرشّحُ Seccomp (حاجزُ المساحات)" }, async s => {
    if (existsSync(fixedRoot)) throw new Error(`${fixedRoot} قبل الفكّ`);
    mkdirSync(fixedRoot, { recursive: true });
    run("tar", ["-xzf", installer, "-C", fixedRoot]);
    if (!existsSync(fixTool)) throw new Error(`لا mihrab-sandbox-fix في مجلّد الأرشيف (${fixTool})`);
    s.did(`فكُّ الأرشيف بحساب المستخدم في ${fixedRoot}، ثمّ ./mihrab-sandbox-fix منه في الطرفيّة`);
    const rc = await fixRun("fix", "");
    if (rc !== "0" || !profiles()) throw new Error(`الأداةُ خرجت بـ${rc}، وملفُّها ${profiles() || "غائب"}`);
    const bin = join(fixed, "bin", basename(installed));
    s.did(`${bin} في الطرفيّة`);
    const own = join(work, "fixed-profile");
    await term("130x20+0+0", `echo "\\$ ${bin}"; ${bin} --user-data-dir=${own} --extensions-dir=${own}-ext 2>&1; sleep 5`);
    await desktop.opened();
    const app = join(fixed, basename(installed));
    try {
      const renderers = run("pgrep", ["-f", `^${app} .*--type=renderer`], { ok: [0, 1] }).split("\n").filter(Boolean);
      if (!renderers.length) throw new Error("لا مُصيِّرَ لمحراب من المجلّد");
      const userNs = pid => run("sudo", ["readlink", `/proc/${pid}/ns/user`]);
      const ours = userNs(process.pid);
      const seen = renderers.map(pid => {
        const status = readFileSync(`/proc/${pid}/status`, "utf8");
        const profile = run("sudo", ["cat", `/proc/${pid}/attr/current`]);
        return { pid, user: userNs(pid), seccomp: (status.match(/^Seccomp:\s*(\d+)$/m) || [])[1], profile };
      });
      console.log(JSON.stringify({ ours, renderers: seen }));
      const bad = seen.filter(r => r.seccomp !== "2" || r.user === ours || !(r.profile.startsWith("mihrab-") && r.profile.endsWith(" (unconfined)")));
      if (bad.length) throw new Error(`مُصيِّراتٌ بلا حاجز المساحات أو بلا ملفّ الأداة: ${JSON.stringify(bad)}، ومساحتُنا ${ours}`);
      s.did("Alt+F4"); await desktop.close("alt", "f4");
    } finally {
      // فشلٌ بعد الفتح يترك محرابًا من المجلّد، فتفشل الخطوةُ التالية بغير سببها.
      run("pkill", ["-9", "-f", `^${app}( |$)`], { ok: [0, 1] });
    }
  });
  await step("user-folder-unfix", { goal: "أن تزيل ما كتبته الأداة بـ‎--remove‎", expect: "الأداةُ تنتهي بلا خطأ ويُحذف ملفُّها، ثمّ لا يُفتح محرابٌ من المجلّد والرسالةُ نفسُها" }, async s => {
    s.did("./mihrab-sandbox-fix --remove في الطرفيّة");
    const rc = await fixRun("unfix", "--remove");
    if (rc !== "0" || profiles()) throw new Error(`‏--remove خرج بـ${rc}، وبقي ${profiles()}`);
    try { await refused(s, fixed, "unfixed"); } finally { rmSync(fixedRoot, { recursive: true, force: true }); }
  });
  // ‏[T152] نواةٌ تمنع المساحاتِ بغير AppArmor (دبيان المقوّاة): يُصنع المنعُ على العدّاء بـ‎max_user_namespaces=0‎، ويُعاد بعدها.
  await step("user-folder-fix-kernel", { goal: "أن تفتحه من مجلّدك حيث تمنع النواةُ نفسُها، بالأداة نفسِها، ثمّ تزيل ما وضعته", expect: "الرسالةُ تقول «نظامُك يمنع» وتذكر الأداة، وبعدها يُفتح محرابٌ بحاجز chrome-sandbox من نسخةٍ للمدير، و‎--remove‎ يحذفها ويعيد الملفّ" }, async s => {
    const MAX = "/proc/sys/user/max_user_namespaces", was = readFileSync(MAX, "utf8").trim();
    const LIB = "/usr/local/lib/mihrab", helper = join(fixed, "chrome-sandbox"), app = join(fixed, basename(installed));
    run("sudo", ["sysctl", "-w", "user.max_user_namespaces=0"]);
    try {
      mkdirSync(fixedRoot, { recursive: true });
      run("tar", ["-xzf", installer, "-C", fixedRoot]);
      s.did(`user.max_user_namespaces=0، وفكُّ الأرشيف في ${fixedRoot}، ثمّ bin/mihrab، ثمّ ./mihrab-sandbox-fix`);
      await refused(s, fixed, "kernel", ["نظامُك يمنع", "this system blocks"]);
      const rc = await fixRun("fix-kernel", "");
      const copy = realpathSync(helper), owner = run("stat", ["-c", "%U:%G %a", copy]);
      if (rc !== "0" || !copy.startsWith(LIB + "/") || owner !== "root:root 4755") throw new Error(`الأداةُ خرجت بـ${rc}، وchrome-sandbox ‏${copy} ‏${owner}`);
      const own = join(work, "kernel-profile"), bin = join(fixed, "bin", basename(installed));
      await term("130x20+0+0", `echo "\\$ ${bin}"; ${bin} --user-data-dir=${own} --extensions-dir=${own}-ext 2>&1; sleep 5`);
      await desktop.opened();
      const renderers = run("pgrep", ["-f", `^${app} .*--type=renderer`], { ok: [0, 1] }).split("\n").filter(Boolean);
      if (!renderers.length) throw new Error("لا مُصيِّرَ لمحراب من المجلّد");
      suidSandboxed(s, renderers, { max_user_namespaces: 0 });
      s.did("Alt+F4، ثمّ ./mihrab-sandbox-fix --remove"); await desktop.close("alt", "f4");
      const off = await fixRun("unfix-kernel", "--remove");
      if (off !== "0" || existsSync(LIB) || !lstatSync(helper).isFile()) throw new Error(`‏--remove خرج بـ${off}، و${LIB} ‏${existsSync(LIB) ? "باقٍ" : "محذوف"}`);
    } finally {
      // كلٌّ وحدَه: فشلُ واحدٍ لا يمنع ما بعده، وأوّلُها يعيد النواةَ كما كانت وإلّا فسدت الخطواتُ بعدها.
      const failed = [];
      for (const undo of [
        () => { run("sudo", ["sysctl", "-w", `user.max_user_namespaces=${was}`]);
          const now = readFileSync(MAX, "utf8").trim(); if (now !== was) throw new Error(`${MAX} بقي ${now} لا ${was}`); },
        () => run("pkill", ["-9", "-f", `^${app}( |$)`], { ok: [0, 1] }),
        () => run("sudo", ["rm", "-rf", LIB]),
        () => rmSync(fixedRoot, { recursive: true, force: true }),
      ]) try { undo(); } catch (e) { failed.push(e.message); }
      if (failed.length) console.error(`لم يُعَد ما قبل الخطوة: ${failed.join(" | ")}`);
      if (readFileSync(MAX, "utf8").trim() !== was) throw new Error(failed.join(" | "));
    }
  });
  await step("opt-install", { goal: "أن تضع الأرشيفَ في ‎/opt‎ بأمر صفحة التنزيل", expect: "الطرفيّةُ تنتهي بلا خطأ، و‎/opt/mihrab‎ كلُّه للمدير لا يكتب فيه حسابُ المستخدم، و‎chrome-sandbox‎ للمدير ببتّ setuid" }, async s => {
    // عدّاءٌ جديد: لا تثبيتَ قبله يجعل الخطوةَ تنجح.
    if (existsSync("/opt/mihrab") || existsSync("/opt/mihrab.new")) throw new Error("في ‎/opt‎ محرابٌ قبل التثبيت");
    // في التنزيلات باسمه كما ينزّله المتصفّح: أمرُ الصفحة يبحث عنه هناك بـ‏xdg-user-dir.
    const downloads = run("xdg-user-dir", ["DOWNLOAD"]);
    mkdirSync(downloads, { recursive: true }); copyFileSync(installer, join(downloads, name));
    s.did(`${did}، والأرشيفُ في ${downloads}`);
    const rc = await runPage("انتهاء الأمر", join(work, "install.rc"));
    if (rc !== "0") throw new Error(`أمرُ الصفحة خرج بـ${rc}`);
    // قوائمُ ACL في السجلّ: على ‏/opt في العدّاء ACL افتراضيّ صار به المجلّدُ 777 قبل ‎-m 755‎.
    console.log(run("bash", ["-c", "getfacl -p /opt /opt/mihrab 2>&1; getfacl -pR --skip-base /opt/mihrab 2>&1 | head -20; true"]));
    await settled("");
  });
  await step("first-launch", { ...shown, goal: "أن تفتح محرابًا بأمر الصفحة الثاني", expect: `${shown.expect}، ولا خطأَ في الطرفيّة` }, async s => {
    const log = join(work, "launch.log");
    s.did(`${page.start} في الطرفيّة`);
    // ‏bin/mihrab يفصل التطبيقَ عن الطرفيّة ويعود، فتُغلق الطرفيّةُ بعد ثوانٍ كما يعود المحثّ للمستخدم.
    await term("130x20+0+0", `echo "\\$ ${page.start}"; ${page.start} 2>&1 | tee ${log}; sleep 5`);
    try { await desktop.opened(); } catch (e) {
      await s.shot();
      // وما يطبعه حين لا يُفتح يُرى بتشغيله هو مباشرة.
      const why = mkdtempSync(join(tmpdir(), "mihrab-opt-why-"));
      const direct = run("bash", ["-c", `timeout 20 /opt/mihrab/mihrab --user-data-dir=${why} 2>&1 | tail -5`], { ok: [0, 1, 124] });
      throw new Error(`${e.message}. وطبع: ${existsSync(log) ? readFileSync(log, "utf8").trim().slice(-300) : "(لا شيء)"}. ومباشرةً: ${direct.slice(-600)}`);
    }
  });
  await step("sandbox", { goal: "أن يعمل محرابٌ بحاجزه لا بلا حاجز", expect: "النواةُ تمنع مساحاتِ الأسماء لغير المدير، ومُصيِّراتُ محراب في مساحتَي pid وnet غيرِ مساحتنا وعليها مرشّحُ Seccomp، ومساحةُ المستخدم مساحتُنا (حاجزُ chrome-sandbox لا حاجزُ المساحات)، ولا رايةَ تطفئ حاجزًا" }, async s => {
    // بلا المنع لا يُحتاج ‏chrome-sandbox أصلًا، فلا تُثبت الخطوةُ شيئًا.
    const restrict = readFileSync("/proc/sys/kernel/apparmor_restrict_unprivileged_userns", "utf8").trim();
    if (restrict !== "1") throw new Error(`kernel.apparmor_restrict_unprivileged_userns=${restrict}: لا منعَ هنا، فالخطوةُ لا تقيس الحاجز`);
    const all = run("pgrep", ["-af", "^/opt/mihrab/mihrab( |$)"], { ok: [0, 1] }).split("\n").filter(Boolean);
    const off = all.filter(l => SANDBOX_OFF.test(l));
    if (off.length) throw new Error(`عمليّاتٌ بحاجزٍ مطفأ: ${off.map(l => l.slice(0, 200)).join(" | ")}`);
    const renderers = all.filter(l => l.includes("--type=renderer")).map(l => l.split(" ")[0]);
    if (!renderers.length) throw new Error(`لا مُصيِّر. العمليّات: ${all.map(l => l.slice(0, 120)).join(" | ")}`);
    suidSandboxed(s, renderers, { restrict });
  });
  await step("close-app", { goal: "أن تغلقه", expect: "تُغلق النافذة" }, async s => { s.did("Alt+F4"); await desktop.close("alt", "f4"); });
  await step("reinstall", { goal: "أن تحدّثه بالأمر نفسِه، كما تقول الصفحة", expect: `الأمرُ ينجح ويحلّ تثبيتٌ جديدٌ محلَّ القديم لا داخلَه، وإعداداتُه في ${config} باقية` }, async s => {
    if (!existsSync(config)) throw new Error(`لا إعداداتَ في ${config} بعد أوّل تشغيل`);
    const mark = join(config, "mihrab-ux-reinstall.txt"); writeFileSync(mark, "قبل التحديث\n");
    // علامةٌ في القديم ورقمُ عقدته: الأرشيفُ نفسُه يوضع مرّتين، فلا يُعرف من المحتوى أنّ الجديدَ حلّ محلّه.
    run("sudo", ["touch", "/opt/mihrab/.ux-old"]);
    const before = statSync("/opt/mihrab").ino;
    s.did(`${did}، مرّةً ثانية`);
    const rc = await runPage("انتهاء الأمر الثاني", join(work, "reinstall.rc"));
    if (rc !== "0") throw new Error(`أمرُ الصفحة خرج في المرّة الثانية بـ${rc}`);
    const left = ["/opt/mihrab/.ux-old", "/opt/mihrab/mihrab.new", "/opt/mihrab.new"].filter(p => existsSync(p));
    if (!existsSync(installed) || left.length || statSync("/opt/mihrab").ino === before)
      throw new Error(`بعد التحديث: ${installed} ${existsSync(installed) ? "موجود" : "غائب"}، والباقي من القديم: ${left.join("، ") || "لا شيء"}، والعقدةُ ${statSync("/opt/mihrab").ino === before ? "هي نفسُها" : "جديدة"}`);
    await settled(" بعد التحديث");
    if (!existsSync(mark)) throw new Error(`مسّ التحديثُ ${config}`);
    rmSync(mark);
    rmSync(work, { recursive: true, force: true });
  });
}

const INSTALL = { "win-x64-setup": windowsSetup, "win-arm64-setup": windowsSetup, "win-x64-zip": windowsZip, "mac-arm64": macApp, "mac-x64": macApp, "linux-x64-deb": linuxPackage, "linux-x64-rpm": linuxPackage, "linux-x64-tar": linuxTar, "linux-x64-tar-opt": linuxTarOpt };
export default (step, ctx) => {
  if (!INSTALL[ctx.target]) throw new Error(`لا طريقةَ تثبيتٍ للهدف ${ctx.target} في r01-install.mjs`);
  return INSTALL[ctx.target](step, ctx);
};
