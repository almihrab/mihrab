// مشغّلُ رحلات المستخدم [UXJ-01]. يُشغَّل على عدّاءٍ يُرمى بعده، لا على جهاز مطوّر: يثبّت محرابًا ويحرّك الفأرة.
//   node tests/journeys/run.mjs --target win-x64-setup --installer <ملفّ> --out out [--journeys r01,r02,r06,m9]
import { createHash } from "node:crypto";
import { createReadStream, existsSync, readdirSync, writeFileSync } from "node:fs";
import { release } from "node:os";
import { basename, join, resolve } from "node:path";
import { pipeline } from "node:stream/promises";
import { flagOrExit } from "./harness.mjs";
import { desktop, UNZIPPED } from "./desktop.mjs";
import { createJournal, verdict } from "./journal.mjs";
import { LIMITS } from "./limits.mjs";
import r01 from "./r01-install.mjs";
import r02 from "./r02-first-open.mjs";
import r06 from "./r06-first-file.mjs";
import m9 from "./m9-interaction.mjs";

const JOURNEYS = { r01, r02, r06, m9 };
const TARGETS = {
  "win-x64-setup": { os: "win", installed: "C:\\Users\\uxuser\\AppData\\Local\\Programs\\Mihrab\\Mihrab.exe" },
  "win-arm64-setup": { os: "win", installed: "C:\\Users\\uxuser\\AppData\\Local\\Programs\\Mihrab\\Mihrab.exe" },
  "win-x64-zip": { os: "win", installed: `${UNZIPPED.win}\\Mihrab.exe` },
  "mac-arm64": { os: "mac", installed: "/Applications/محراب.app" },
  "mac-x64": { os: "mac", installed: "/Applications/محراب.app" },
  "linux-x64-deb": { os: "linux", installed: "/usr/bin/mihrab" },
  "linux-x64-rpm": { os: "linux", installed: "/usr/bin/mihrab" },
  "linux-x64-tar": { os: "linux", installed: `${UNZIPPED.linux}/mihrab` },
  // ‏/opt/mihrab/mihrab يطابق PROCESS في desktop.mjs، فيُعرف محرابٌ يعمل ويُغلق كما في غيره.
  "linux-x64-tar-opt": { os: "linux", installed: "/opt/mihrab/bin/mihrab" },
};

const argv = process.argv.slice(2);
const stop = m => { console.error(`❌ ${m}`); process.exit(2); };
if (process.env.GITHUB_ACTIONS !== "true") stop("الرحلاتُ تثبّت محرابًا وتحرّك الفأرةَ ولوحةَ المفاتيح، فلا تعمل إلّا على عدّاء GitHub: gh workflow run ux-journeys.yml -f run_id=<رقم تشغيلة البناء>");
const target = flagOrExit(argv, "--target", "", "win-x64-setup");
const installer = resolve(flagOrExit(argv, "--installer", "", "Mihrab.deb"));
const out = resolve(flagOrExit(argv, "--out", "out", "out"));
const ids = flagOrExit(argv, "--journeys", Object.keys(JOURNEYS).join(","), "r01,r06").split(",");
if (!TARGETS[target]) stop(`هدفٌ مجهول «${target}». المعروف: ${Object.keys(TARGETS).join("، ")}`);
if (TARGETS[target].os !== desktop.os) stop(`الهدفُ ${target} لا يعمل على ${process.platform}`);
const unknown = ids.filter(i => !JOURNEYS[i]);
if (unknown.length) stop(`رحلاتٌ مجهولة: ${unknown.join("، ")}`);
if (ids[0] !== "r01") stop("‏r01 تثبّت محرابًا، فتكون أوّلَ الرحلات");

if (!/-\d+\.\d+\.\d+-/.test(basename(installer))) stop(`لا رقمَ إصدارٍ في اسم الملفّ: ${basename(installer)}`);

const j = createJournal({ out, target, shoot: async f => { await desktop.app?.rest().catch(() => {}); desktop.shot(f); }, check: () => desktop.app?.noErrors(), limits: LIMITS });
const sha = createHash("sha256");
await pipeline(createReadStream(installer), sha);
const { installed } = TARGETS[target];
// يُكتب قبل الرحلات كي لا يضيع إن انقطعت. و`build` هو البناءُ المختبَر، و`journeysCommit` إيداعُ الرحلات نفسِها.
const env = {
  target, installer: basename(installer), sha256: sha.digest("hex"), build: JSON.parse(process.env.BUILD || "null"), journeysCommit: process.env.GITHUB_SHA,
  os: `${process.platform} ${release()} ${process.arch}`, runner: process.env.ImageOS, image: process.env.ImageVersion, journeys: ids,
};
const saveEnv = () => writeFileSync(join(out, "env.json"), JSON.stringify(env, null, 1));
saveEnv();
// تحسينٌ للصورة لا شرطٌ للرحلات، والدقّةُ الفعليّةُ في env.json.
if (desktop.os === "mac") try { console.log(desktop.ctl("resize", 1920, 1080)); } catch (e) { console.error(`⚠️  تكبيرُ الشاشة: ${e.message}`); }
for (const id of ids) {
  console.log(`\n═══ ${id}`);
  await j.journey(id, async step => {
    if (id !== "r01" && !existsSync(installed)) return step("installed", { goal: "أن تجد محرابًا مثبَّتًا", expect: "ثبّتته r01" }, () => { throw new Error(`لا تطبيقَ في ${installed}`); });
    await JOURNEYS[id](step, { desktop, installer, installed, target });
  });
  desktop.app = null;
  try { await desktop.cleanup(); } catch (e) { await j.journey(`${id}-cleanup`, () => { throw e; }); }
}
try { env.screen = desktop.shot(join(out, "shots", "zz-end.png")); } catch (e) { console.error(`⚠️  صورةُ الختام: ${e.message}`); }
saveEnv();

const { errors, code } = verdict({ limits: LIMITS, target, steps: j.steps, journeys: ids, broken: j.broken() });
console.log(`\n${j.steps.filter(s => s.result === "pass").length}/${j.steps.length} خطوة، و${readdirSync(join(out, "shots")).length} صورة`);
for (const e of errors) console.error(`❌ ${e}`);
process.exit(code);
