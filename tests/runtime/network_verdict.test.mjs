// حكمُ مِجَسّ الشبكة الحيّ [NET-PROBE] — بلا تطبيقٍ ولا شبكة: يعمل في الوظيفة السريعة.
//     node --test tests/runtime/network_verdict.test.mjs
import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { readFileSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { canaryProblems, dependsOnDefault, MAX_CYCLE_MS, offCoverage, offSettings, onSettings, originOf, parseTcp, scenarios,
         selectScenarios, settingsProblems, soloIds, STORAGE_SEED, switchProofs, verdict, watcherProblems, ON_REQUEST_PROBED } from "./net/verdict.mjs";

const HERE = dirname(fileURLToPath(import.meta.url));
const ROOT = (() => { for (let d = HERE; ; d = dirname(d)) { if (statSync(join(d, "upstream.json"), { throwIfNoEntry: false })?.isFile()) return d; if (d === dirname(d)) throw new Error(`upstream.json غير موجود فوق ${HERE}`); } })();

const NET = {
  connections: [
    { id: "auto-a", class: "automatic", platforms: ["win", "mac"], origins: ["https://a.example"], redirects: ["https://cdn.a.example", "https://dl.a.example"],
      off: { setting: "a.enable", value: false } },
    { id: "auto-mac", class: "automatic", platforms: ["mac"], origins: ["https://mac.example"], off: { setting: "mac.enable", value: false } },
    { id: "consent", class: "after_consent", platforms: ["win"], origins: ["https://c.example"], off: { answer: "لا" } },
    { id: "acct", class: "automatic", platforms: ["win"], origins: ["https://api.shared"], off: { action: "اخرج" } },
    { id: "ask", class: "on_request", platforms: ["win"], origins: ["https://r.example"], off: { setting: "r.enable", value: false } },
    { id: "ask-shared", class: "on_request", platforms: ["win"], origins: ["https://api.shared"] },
    { id: "auto-b", class: "automatic", platforms: ["win"], origins: ["https://b.example", "https://cdn.a.example"], off: { setting: "b.enable", value: false } },
  ],
};
const PROXY = 5555;
const sc = (over) => ({ name: "t", settings: {}, allow: ["automatic"], allowIds: [], expect: [], witness: false, none: false, ...over });
const ev = (host, port = 443, kind = "connect") => ({ kind, host, port });
const NO_TCP = parseTcp("");
const run = (scenario, proxied, tcp = NO_TCP) => verdict({ net: NET, platform: "win", scenario, proxied, tcp, proxyPort: PROXY });

test("originOf: CONNECT على 443 أصلُه بلا منفذ، وغيرُه بمنفذه، وHTTP الصريح http://، وIPv6 بين قوسين", () => {
  assert.equal(originOf(ev("a.example")), "https://a.example");
  assert.equal(originOf(ev("a.example", 8443)), "https://a.example:8443");
  assert.equal(originOf(ev("a.example", 80, "http")), "http://a.example");
  assert.equal(originOf(ev("::1")), "https://[::1]");
  assert.equal(originOf({ kind: "error", host: "a.example" }), null);
  assert.equal(originOf({ kind: "canary", host: "x", port: 443 }), null);
});

test("verdict: أصلٌ من اتّصالٍ automatic على هذا النظام سليم، وredirects منه", () => {
  const r = run(sc({}), [ev("a.example"), ev("a.example"), ev("b.example")]);
  assert.deepEqual([r.fails, r.op], [[], []]);
  assert.match(r.notes.join("\n"), /a\.example \(2×\) ← auto-a/);
  assert.deepEqual([...r.seen].sort(), ["auto-a", "auto-b"]);
  // مضيفُ تحويلٍ لاتّصالٍ واحدٍ يُقبل ويشهد له.
  const d = run(sc({ expect: ["auto-a"] }), [ev("dl.a.example")]);
  assert.deepEqual(d.fails, []);
  assert.ok(d.seen.has("auto-a"));
});

test("verdict: أصلٌ ليس في network.json يحمرّ ويقول ما العمل، ومعه آخرُ User-Agent", () => {
  const f = run(sc({}), [{ ...ev("evil.example"), ua: "Mozilla/5.0 (Windows NT 10.0) AppleWebKit/537.36 Chrome/140.0 Electron/38.1.0" }]).fails.join("\n");
  assert.match(f, /https:\/\/evil\.example \(1×\) \[Chrome\/140\.0 Electron\/38\.1\.0\]: ليس في network\.json — إن كان مقصودًا فأضِفه/);
});

test("verdict: منفذٌ غيرُ 443 أصلٌ آخر، وHTTP الصريح لا يُطابق https", () => {
  assert.equal(run(sc({}), [ev("a.example", 8443)]).fails.length, 1);
  assert.equal(run(sc({}), [ev("a.example", 80, "http")]).fails.length, 1);
});

test("verdict: اتّصالُ نظامٍ آخر لا يُسمح به على ويندوز", () => {
  assert.match(run(sc({}), [ev("mac.example")]).fails.join("\n"), /ليس في network\.json/);
});

test("verdict: أصلُ اتّصالٍ on_request أو after_consent في سيناريو automatic يحمرّ ويُسمّي صاحبَه وصنفَه", () => {
  assert.match(run(sc({}), [ev("r.example")]).fails.join("\n"), /أصلُ ask \(on_request\) — وقع في «t» ولا يقع فيه/);
  assert.match(run(sc({}), [ev("c.example")]).fails.join("\n"), /أصلُ consent \(after_consent\)/);
});

test("verdict: allowIds يسمح باتّصالٍ on_request بعينه", () => {
  assert.deepEqual(run(sc({ allowIds: ["ask"] }), [ev("r.example")]).fails, []);
});

test("verdict: none — أيُّ اتّصالٍ يحمرّ ويسمّي مفتاحَ الإيقاف، وأصلٌ مشتركٌ يقول «أحدُهم»", () => {
  const off = sc({ name: "off", allow: [], none: true });
  const f = run(off, [ev("a.example"), ev("new.example"), ev("cdn.a.example")]).fails.join("\n");
  assert.match(f, /a\.example \(1×\): أصلُ auto-a \(‏a\.enable=false\) — مفتاحُه لم يوقفه/);
  assert.match(f, /new\.example .*ليس في network\.json، ووقع والمفاتيحُ كلُّها مطفأة/);
  assert.match(f, /cdn\.a\.example .*أحدُ هؤلاء لم يوقفه مفتاحُه: auto-a .*auto-b/);
  assert.deepEqual(run(off, []).fails, []);
});

test("verdict: الشاهدُ الغائب يحمرّ، والحاضرُ لا — شاهدُ القياس قياسٌ معطوب، وشاهدُ الميزة حكمٌ فاشل", () => {
  const w = run(sc({ expect: ["auto-a"], witness: true }), []);
  assert.deepEqual(w.fails, []);
  assert.match(w.op.join("\n"), /الشاهدُ auto-a لم يُرَ .*القياسُ نفسُه موضعُ شكّ/);
  const f = run(sc({ expect: ["ask"], allowIds: ["ask"], settings: { "r.enable": true } }), []);
  assert.deepEqual(f.op, []);
  assert.match(f.fails.join("\n"), /شُغِّل ask \(‏r\.enable=true\) ولم يُرَ أصلُه/);
  assert.deepEqual(run(sc({ expect: ["auto-a"], witness: true }), [ev("a.example")]).op, []);
});

test("verdict: أصلٌ مشترك بين مسموحَين لا يشهد لأحدهما، ويُكتب في حدود القياس", () => {
  // ‏cdn.a.example لـauto-a (redirects) ولـauto-b: يُقبل، ولا يشهد لأيٍّ منهما.
  const r = run(sc({ expect: ["auto-a"], witness: true }), [ev("cdn.a.example")]);
  assert.match(r.op.join("\n"), /auto-a لم يُرَ/);
  assert.match(r.notes.join("\n"), /cdn\.a\.example \(1×\) ← auto-a، auto-b \(مشترك\)/);
  assert.deepEqual(r.limits, ["https://cdn.a.example: يملكه auto-a، auto-b — لا يُفرَّق بينها"]);
});

test("verdict: أصلٌ مشترك مع غيرِ مسموح يشهد للمسموح في السيناريو، لا في القائمة الصارمة", () => {
  // ‏api.shared لـacct (automatic) ولـask-shared (on_request): في سيناريو automatic يشهد لـacct.
  const r = run(sc({}), [ev("api.shared")]);
  assert.ok(r.seen.has("acct"));
  assert.ok(!r.strictSeen.has("acct"), "يملكه ask-shared كذلك: لا يُعدّ مفتاحُ acct مجرَّبًا");
  assert.deepEqual(r.limits, ["https://api.shared: يملكه acct، ask-shared — لا يُفرَّق بينها"]);
  const one = run(sc({}), [ev("a.example")]);
  assert.ok(one.strictSeen.has("auto-a"));
  assert.deepEqual(one.limits, [], "أصلٌ لصاحبٍ واحدٍ ليس حدًّا للقياس");
});

test("verdict: اتّصالٌ لم يمرّ بالوكيل يحمرّ ويقول إنّ الخللَ في التطبيق", () => {
  const tcp = parseTcp("READY\nPROC\t1\tMihrab.exe x\nTCP\t7\t127.0.0.1\t5555\tMihrab.exe\t60001\nTCP\t9\t104.16.1.1\t443\tnode.exe\t60002\nTCP\t8\t0.0.0.0\t0\tx\t0\nEND\t900\n");
  assert.equal(tcp.TCP.length, 3);
  assert.deepEqual(run(sc({}), [], tcp).fails, ["اتّصالٌ لم يمرّ بالوكيل: 104.16.1.1:443 من node.exe (pid 9) — الخللُ في التطبيق (يتجاهل الوكيل) لا في network.json؛ سطرُ PROC في tcp.tsv يسمّي أمرَه"]);
  // وفي none كذلك: صفرُ الوكيل لا يُخفي ما تجاوزه.
  assert.equal(run(sc({ none: true, allow: [] }), [], tcp).fails.length, 1);
});

test("verdict: الحلقةُ المحلّيّة إلى الوكيل أو منفذٍ تملكه الشجرة سليمة، وإلى غيرهما تحمرّ", () => {
  // 6000 تُصغي عليه الشجرة، و60010 طرفُ مقبسٍ لها (الجانبُ المقبول من اتّصالٍ بين عمليّتين منها)، و7890 لا هذا ولا ذاك.
  // و6100 تُصغي عليه الشجرةُ ولم يُرَ طرفُه الآخر (اتّصالٌ بدأ بين عيّنتين).
  const tcp = parseTcp("TCP\t7\t127.0.0.1\t5555\tA\t1\nTCP\t7\t::ffff:127.0.0.1\t5555\tA\t2\nTCP\t7\t127.0.0.1\t6000\tA\t60010\nLISTEN\t3\t6000\tA\n" +
    "TCP\t3\t127.0.0.1\t60010\tA\t6000\nTCP\t7\t127.0.0.1\t7890\tnode.exe\t60011\nLISTEN\t3\t6100\tA\nTCP\t7\t127.0.0.1\t6100\tA\t60012\n");
  assert.deepEqual(run(sc({}), [], tcp).fails, ["اتّصالٌ محلّيٌّ بمنفذٍ ليس الوكيلَ ولا التطبيق: 127.0.0.1:7890 من node.exe (pid 7) — قد يكون وكيلًا آخرَ على الجهاز يحمله إلى الخارج؛ سطرُ PROC في tcp.tsv يسمّي العمليّة"]);
});

test("verdict: طلبٌ رفضه الوكيلُ يحمرّ", () => {
  assert.match(run(sc({}), [{ kind: "rejected", why: "عنوانٌ غيرُ مطلق", url: "/x" }]).fails.join("\n"), /طلبٌ لم يفهمه الوكيل/);
});

test("watcherProblems: مراقبٌ لم يبدأ، أو مات، أو تعثّر، أو تباطأ، أو لم يرَ الجذر، أو لم يرَ الوكيلَ وقد مرّ به شيء", () => {
  const ok = parseTcp("READY\nPROC\t42\tMihrab.exe\nTCP\t42\t127.0.0.1\t5555\tMihrab.exe\t1\nEND\t900\n");
  assert.deepEqual(watcherProblems(ok, 42, 5555, 3), []);
  // ‏PowerShell 5 يكتب علامةَ ترتيب البايتات أوّلَ الملفّ.
  assert.deepEqual(watcherProblems(parseTcp("﻿READY\r\nPROC\t42\tM\r\nTCP\t42\t127.0.0.1\t5555\tM\t1\r\nEND\t9\r\n"), 42, 5555, 3), []);
  assert.match(watcherProblems(parseTcp("PROC\t42\tM\nTCP\t42\t127.0.0.1\t5555\tM\nEND\t1\n"), 42, 5555, 3).join("\n"), /لم يبدأ/);
  assert.match(watcherProblems(parseTcp("READY\nPROC\t42\tM\nTCP\t42\t127.0.0.1\t5555\tM\n"), 42, 5555, 3).join("\n"), /لم يبلغ آخرَه/);
  assert.match(watcherProblems(parseTcp("READY\nPROC\t42\tM\nWARN\tAccess denied\nTCP\t42\t127.0.0.1\t5555\tM\nEND\t1\n"), 42, 5555, 3).join("\n"), /فشلت للمراقب 1 دورة \(أوّلُها: Access denied\)/);
  assert.match(watcherProblems(parseTcp(`READY\nPROC\t42\tM\nTCP\t42\t127.0.0.1\t5555\tM\nEND\t${MAX_CYCLE_MS + 1}\n`), 42, 5555, 3).join("\n"), /أطولُ دورةٍ للمراقب/);
  assert.deepEqual(watcherProblems(parseTcp(`READY\nPROC\t42\tM\nTCP\t42\t127.0.0.1\t5555\tM\nEND\t${MAX_CYCLE_MS}\n`), 42, 5555, 3), []);
  assert.match(watcherProblems(parseTcp("READY\nPROC\t41\tM\nTCP\t42\t127.0.0.1\t5555\tM\nEND\t1\n"), 42, 5555, 3).join("\n"), /لم يرَ العمليّةَ الجذر/);
  assert.match(watcherProblems(parseTcp("READY\nPROC\t42\tM\nEND\t1\n"), 42, 5555, 3).join("\n"), /أعمى عن اتّصالات التطبيق/);
  // لا شيءَ مرّ بالوكيل: لا يُطلب شاهدُ المراقب (والشاهدُ يمرّ في كلّ سيناريو، فهذا لا يقع في تشغيلةٍ سليمة).
  assert.deepEqual(watcherProblems(parseTcp("READY\nPROC\t42\tM\nEND\t1\n"), 42, 5555, 0), []);
});

test("canaryProblems: الشاهدُ لم يمرّ بالوكيل", () => {
  assert.deepEqual(canaryProblems([{ kind: "canary", host: "x", port: 443 }]), []);
  assert.match(canaryProblems([ev("a.example")]).join("\n"), /لم يمرّ بالوكيل: مضيفُ الامتدادات لا يمرّ به/);
});

test("settingsProblems: إعدادٌ لم يُقرأ، أو قيمتُه غيرُ المكتوبة، أو لا يسجّله أحد", () => {
  const log = "0.0\tcfg a.enable = false\n0.0\treg a.enable = true\n0.0\tcfg u.mode = \"none\"\n0.0\treg u.mode = true\n0.0\tcfg gone.key = false\n0.0\treg gone.key = false\n";
  assert.deepEqual(settingsProblems(log, { "a.enable": false, "u.mode": "none" }), []);
  assert.match(settingsProblems(log, { "a.enable": true }).join("\n"), /a\.enable: ‏false لا true — الإعدادُ لم يُطبَّق/);
  assert.match(settingsProblems(log, { "b.enable": false }).join("\n"), /b\.enable: لم يقرأه المِجَسّ/);
  // مفتاحٌ غيّر المنبعُ اسمَه: يُقرأ بقيمته المكتوبة، ولا يسجّله أحد.
  assert.deepEqual(settingsProblems(log, { "gone.key": false }), ["gone.key: لا يسجّله أحدٌ في الحزمة — هل غيّر المنبعُ اسمَه؟ صحِّح off.setting في network.json"]);
});

test("offCoverage: المجرَّبُ وحدَه (‏solo) يغلب المجرَّبَ مع غيره (‏default)، وما لم يُجرَّب، وما لا يُطفأ بإعداد", () => {
  const byUser = ["consent (جوابٌ لا يُعطى)", "acct (فعلٌ لا يُفعل)"];
  const B = "auto-b (‏b.enable=false)";
  assert.deepEqual(offCoverage(NET, "win", { alone: new Map(), together: new Set(["auto-a"]) }), {
    alone: [], together: ["auto-a (‏a.enable=false)"], untested: [B], byUser });
  // ‏auto-b ثبت بـcdn.a.example وحدَه (يشاركه auto-a): يُوسم. وثبت بأصلٍ له وحدَه: لا يُوسم ولو رُئي المشتركُ معه.
  assert.deepEqual(offCoverage(NET, "win", { alone: new Map([["auto-a", ["https://a.example"]], ["auto-b", ["https://cdn.a.example"]]]), together: new Set(["auto-a"]) }), {
    alone: ["auto-a (‏a.enable=false)", `${B} — ثبت بأصلٍ مشترك، انظر حدودَ القياس`], together: [], untested: [], byUser });
  assert.deepEqual(offCoverage(NET, "win", { alone: new Map([["auto-b", ["https://cdn.a.example", "https://b.example"]]]), together: new Set() }).alone, [B]);
  // ‏on_request لا يُحسب ولو نجح له سيناريو: off لا يطفئه.
  assert.deepEqual(offCoverage(NET, "win", { alone: new Map([["ask", []]]), together: new Set() }).alone, []);
});

test("solo: المفاتيحُ كلُّها مطفأةٌ إلّا مفتاحَه، ولا يُسمح إلّا بأصوله — أصلٌ يشاركه فيه مطفأٌ يشهد له، وأصلُ غيره يحمرّ", () => {
  assert.deepEqual(soloIds(NET, "win"), ["auto-a", "auto-b"]);
  assert.deepEqual(soloIds(NET, "mac"), ["auto-a", "auto-mac"]);
  const fixture = { connections: [...NET.connections, ...ON_REQUEST_PROBED.map(id => ({ id, class: "on_request", platforms: ["win"], origins: ["https://x.example"], off: { setting: `${id}.on`, value: false } }))] };
  const solos = scenarios(fixture, "win").filter(s => s.name.startsWith("solo:"));
  assert.deepEqual(solos.map(s => s.name), ["solo:auto-a", "solo:auto-b"]);
  const b = solos[1];
  assert.deepEqual([b.settings, b.allow, b.allowIds, b.expect, b.witness, b.none, b.seed, b.keep],
    [{ "a.enable": false }, [], ["auto-b"], ["auto-b"], false, false, true, "b.enable"]);
  assert.match(b.title, /إلّا ‏b\.enable \(‏auto-b،/);
  // ‏cdn.a.example يملكه auto-a وauto-b: وauto-a مطفأٌ هنا، فرؤيتُه تشهد لـauto-b، وتُعدّ في hits.
  const ok = run(b, [ev("cdn.a.example")]);
  assert.deepEqual([ok.fails, ok.op, [...ok.seen], ok.hits], [[], [], ["auto-b"], ["https://cdn.a.example"]]);
  // وأصلُ auto-a وحدَه يحمرّ: مفتاحُه مطفأٌ ولم يوقفه.
  assert.match(run(b, [ev("b.example"), ev("a.example")]).fails.join("\n"), /a\.example \(1×\): أصلُ auto-a \(automatic\) — وقع في «solo:auto-b»/);
  // وغيابُ أصله حكمٌ فاشلٌ لا قياسٌ معطوب، يسمّي المفتاحَ المتروكَ لا إعداداتِ البقيّة.
  const none = run(b, []);
  assert.deepEqual(none.op, []);
  assert.deepEqual(none.fails, ["تُرك ‏b.enable على ما يُشحن به (والبقيّةُ مطفأة) ولم يُرَ أصلُ auto-b: هل يُشحن مشغَّلًا، وهل وقع ما يُطلقه في نافذة المِجَسّ (لملاحظات الإصدار: ‏STORAGE_SEED)؟"]);
});

test("switchProofs: لا يثبت مفتاحٌ بلا off سليمٍ في التشغيلة نفسِها، ولا solo فيه ❌ أو ⛔", () => {
  const r = (name, fails = [], op = []) => ({ name, fails, op, hits: [`https://${name}.example`] });
  const ok = [r("default"), r("off"), r("solo:a"), r("solo:b", ["x"]), r("solo:c", [], ["y"]), r("on_request:d")];
  assert.deepEqual([...switchProofs(ok)], [["a", ["https://solo:a.example"]]]);
  assert.equal(switchProofs([r("default"), r("solo:a")]), null);
  assert.equal(switchProofs([r("off", ["leak"]), r("solo:a")]), null);
  assert.equal(switchProofs([r("off", [], ["blind"]), r("solo:a")]), null);
  assert.deepEqual([...switchProofs([r("off")])], []);
});

test("STORAGE_SEED: إصدارٌ سابقٌ أقدمُ من كلّ إصدار، فتُطلب ملاحظاتُ الإصدار في off وsolo", () => {
  assert.deepEqual(Object.keys(STORAGE_SEED), ["releaseNotes/lastVersion"]);
  assert.match(STORAGE_SEED["releaseNotes/lastVersion"], /^1\.0\.\d+$/);
});

test("selectScenarios: default يُضاف دائمًا، وon_request أو solo وحدَها كلُّها، والفاصلةُ العربيّة، والمجهولُ يُسمّى", () => {
  const all = ["default", "off", "on_request:x", "on_request:y", "solo:p", "solo:q"].map(name => ({ name }));
  const names = (r) => r.run.map(s => s.name);
  assert.deepEqual(names(selectScenarios(all, "")), ["default", "off", "on_request:x", "on_request:y", "solo:p", "solo:q"]);
  const os = selectScenarios(all, "off,solo");
  assert.deepEqual([names(os), os.addedOff], [["default", "off", "solo:p", "solo:q"], false]);
  // ‏off يُضاف مع أيّ solo، ولا يُضاف بدونه.
  const q = selectScenarios(all, "solo:q");
  assert.deepEqual([names(q), q.added, q.addedOff], [["default", "off", "solo:q"], true, true]);
  assert.equal(selectScenarios(all, "on_request").addedOff, false);
  const o = selectScenarios(all, "off");
  assert.deepEqual([names(o), o.added], [["default", "off"], true]);
  assert.deepEqual(names(selectScenarios(all, "on_request")), ["default", "on_request:x", "on_request:y"]);
  assert.deepEqual(names(selectScenarios(all, "off،on_request:y,off")), ["default", "off", "on_request:y"]);
  assert.equal(selectScenarios(all, "default").added, false);
  assert.match(selectScenarios(all, "on_request:z").error, /«on_request:z» غيرُ معروف\. المعروفة: default,off,on_request:x,on_request:y,solo:p,solo:q/);
});

test("dependsOnDefault: ما سوى default لا يُقرأ إن لم يقم default سليمًا", () => {
  assert.deepEqual(dependsOnDefault({ name: "default" }, false), []);
  assert.deepEqual(dependsOnDefault({ name: "off" }, true), []);
  assert.match(dependsOnDefault({ name: "off" }, false).join(""), /«off» لا يُقرأ/);
  assert.match(dependsOnDefault({ name: "on_request:x" }, null).join(""), /لا يُقرأ/);
});

test("tcpwatch.ps1: الشيفرةُ ASCII خارجَ التعليقات — ‏powershell -File يقرؤه بصفحة النظام (‏cp1252 في CI)", () => {
  const bad = readFileSync(join(HERE, "net", "tcpwatch.ps1"), "utf8").split(/\r?\n/)
    .map((l, i) => [i + 1, l.split("#")[0]]).filter(([, code]) => /[^\x00-\x7f]/.test(code));
  assert.deepEqual(bad.map(([n, code]) => `${n}: ${code.trim()}`), [], "حرفٌ غيرُ ASCII في شيفرة tcpwatch.ps1 يكسر إعرابَه في عدّاء ويندوز");
});

test("offSettings: إيقافُ كلِّ automatic وafter_consent على النظام إن كان إعدادًا، لا on_request ولا جوابٌ ولا فعل", () => {
  assert.deepEqual(offSettings(NET, "win"), { "a.enable": false, "b.enable": false });
  assert.deepEqual(offSettings(NET, "mac"), { "a.enable": false, "mac.enable": false });
});

test("onSettings: عكسُ قيمة الإيقاف، ويرفض المجهولَ وما لا إعدادَ منطقيًّا له", () => {
  assert.deepEqual(onSettings(NET, ["ask"]), { "r.enable": true });
  assert.throws(() => onSettings(NET, ["nope"]), /غيرُ موجود/);
  assert.throws(() => onSettings(NET, ["ask-shared"]), /لا إعدادَ منطقيًّا/);
});

test("scenarios: إعدادٌ يمسّ الوكيل (‏http.*) يُرفض", () => {
  // ميزاتُ on_request المقيسة موجودةٌ كي يبلغ البناءُ الحارسَ لا خطأَ «غيرُ موجود» قبله.
  const asks = ON_REQUEST_PROBED.map(id => ({ id, class: "on_request", platforms: ["win"], origins: ["https://x.example"], off: { setting: `${id}.on`, value: false } }));
  const net = { connections: [{ id: "p", class: "automatic", platforms: ["win"], origins: ["https://p.example"], off: { setting: "http.proxySupport", value: "off" } }, ...asks] };
  assert.throws(() => scenarios(net, "win"), /يمسّ الوكيل/);
});

test("scenarios على network.json الحقيقيّ: default بشاهد، وoff صارمٌ يطفئ كلَّ ما يقع بلا طلب، وon_request ميزةٌ لكلّ سيناريو", () => {
  const PY = process.platform === "win32" ? "python" : "python3";
  const r = spawnSync(PY, ["tests/runtime/net/helpers.py", "network"], { cwd: ROOT, encoding: "utf8", env: { ...process.env, PYTHONIOENCODING: "utf-8" } });
  assert.equal(r.status, 0, r.stderr);
  const net = JSON.parse(r.stdout);
  assert.ok(ON_REQUEST_PROBED.length > 0, "لا ميزةَ on_request تُقاس");
  const all = scenarios(net, "win");
  const [def, off] = all, on = all.filter(s => s.name.startsWith("on_request:")), solo = all.filter(s => s.name.startsWith("solo:"));
  assert.deepEqual(all.map(s => s.name), ["default", "off", ...ON_REQUEST_PROBED.map(id => `on_request:${id}`), ...solo.map(s => s.name)]);
  // ‏default: شاهدٌ automatic، وهو شاهدُ القياس.
  assert.ok(def.expect.length > 0 && def.witness, "default بلا شاهد");
  assert.ok(def.expect.every(id => net.connections.some(c => c.id === id && c.class === "automatic")), "شاهدُ default اتّصالٌ automatic");
  assert.deepEqual([def.allow, def.allowIds, def.none], [["automatic"], [], false]);
  // الزرعُ في off وsolo وحدَهما: default تثبيتٌ جديدٌ كما يُشحن، وon_request لا يعنيه.
  assert.deepEqual(all.filter(s => s.seed).map(s => s.name), ["off", ...solo.map(s => s.name)], "الزرعُ في off وsolo وحدَهما");
  // ‏off صارم: لا صنفَ مسموح، ولا شاهد، ولا اتّصال.
  assert.deepEqual([off.allow, off.allowIds, off.expect, off.none], [[], [], [], true]);
  // كلُّ اتّصالٍ automatic أو after_consent على ويندوز إيقافُه إعدادٌ في off، أو جوابٌ أو فعلٌ لا يقع بلا مستخدم.
  for (const c of net.connections.filter(c => c.class !== "on_request" && c.platforms.includes("win")))
    assert.ok(c.off.setting ? off.settings[c.off.setting] === c.off.value : (c.off.answer || c.off.action), c.id);
  // كلُّ سيناريو on_request يشغّل ميزتَه وحدَها: لا يشهد أحدُها لغيره.
  ON_REQUEST_PROBED.forEach((id, i) => {
    const c = net.connections.find(c => c.id === id);
    assert.equal(c.class, "on_request", id);
    assert.deepEqual(on[i].settings, { [c.off.setting]: !c.off.value }, id);
    assert.deepEqual([on[i].allowIds, on[i].expect, on[i].witness], [[id], [id], false], id);
  });
  // ‏solo لكلّ مفتاحٍ في off: إعداداتُه إعداداتُ off بلا مفتاحه، ولا شيءَ مسموحٌ سوى أصوله.
  assert.deepEqual(solo.map(s => s.name).sort(), net.connections.filter(c => c.class !== "on_request" && c.platforms.includes("win") && c.off.setting).map(c => `solo:${c.id}`).sort());
  for (const s of solo) {
    const c = net.connections.find(c => `solo:${c.id}` === s.name);
    const { [c.off.setting]: _, ...rest } = off.settings;
    assert.deepEqual([s.settings, s.allow, s.allowIds, s.expect, s.none, s.keep], [rest, [], [c.id], [c.id], false, c.off.setting], s.name);
  }
});
