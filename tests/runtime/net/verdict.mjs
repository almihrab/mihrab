// حكمُ مِجَسّ الشبكة الحيّ [NET-PROBE]: ما رآه الوكيلُ ومراقبُ الاتّصالات مقابلَ network.json.
// بلا تطبيقٍ ولا شبكة: يختبره network_verdict.test.mjs في الوظيفة السريعة، ويستدعيه network.live.mjs بعد كلّ سيناريو.
//
// ‏`net`: محتوى network.json مُصيَّرَ الرموز (رمزُ موقع المشروع ⇐ عنوانُه الحقيقيّ)، يصيّره build/lib/urls.py.
//
// **الحكمُ على الأصل لا على الاتّصال**: الوكيلُ يرى مضيفًا ومنفذًا، لا الميزةَ التي طلبته. فأصلٌ يشترك فيه اتّصالان يُقبل إن
// قُبل أحدُهما، ولا يشهد لاتّصالٍ إلّا إن كان صاحبَه الوحيدَ **المسموحَ في السيناريو** (‏uniqueOwner):
// ‏raw.githubusercontent.com (قائمةُ الحظر ومخطّطاتُ JSON، كلاهما automatic) لا يشهد لأحدهما في default؛ وopen-vsx.org يشهد
// لتحديثات الامتدادات في default وإن كان المعرضُ يملكه كذلك. أمّا قائمةُ مفاتيح الإيقاف المجرَّبة فأشدّ: لا يُحسب مفتاحٌ
// مجرَّبًا إلّا من أصلٍ لا يملكه اتّصالٌ آخرُ إطلاقًا (‏strictSeen).

// الحلقةُ المحلّيّة: لا تغادر الجهاز، لكنّها لا تُقبل إلّا إلى الوكيل أو إلى منفذٍ تملكه شجرةُ التطبيق نفسُها (تُصغي عليه
// أو هو طرفُ مقبسٍ لها) — وكيلٌ آخرُ على الجهاز (‏127.0.0.1:7890) قد يحمل الاتّصالَ إلى الخارج بلا أن نراه.
const LOOPBACK = new Set(["127.0.0.1", "::1", "::ffff:127.0.0.1"]);
// طرفٌ بعيدٌ صفريّ: مقبسٌ لم يتّصل بعد، لا اتّصال.
const UNBOUND = new Set(["0.0.0.0", "::"]);
// مضيفُ الشاهد: يطلبه المِجَسّ عبر http.proxy في كلّ سيناريو، فيردّه الوكيلُ محلّيًّا ولا يمرّره (‏.invalid لا يُحلّ أبدًا).
// يشهد أنّ مضيفَ الامتدادات يمرّ بالوكيل، وأنّ المراقبَ يرى اتّصالًا به — حتّى في off حيث لا شيءَ غيرُه.
export const CANARY_HOST = "canary.net-probe.invalid";
// أطولُ دورةٍ للمراقب تُقبل: فوقها تصير العيّناتُ أبعدَ من أن يُقال إنّها تراقب.
export const MAX_CYCLE_MS = 3000;

// أصلُ ما مرّ بالوكيل: ‏CONNECT مضيف:منفذ ⇐ https://مضيف (والمنفذُ إن لم يكن 443)، وHTTP صريحٌ ⇐ http://…
export function originOf(ev) {
  const host = ev.host && ev.host.includes(":") ? `[${ev.host}]` : ev.host;
  if (ev.kind === "connect") return ev.port === 443 ? `https://${host}` : `https://${host}:${ev.port}`;
  if (ev.kind === "http") return ev.port === 80 ? `http://${host}` : `http://${host}:${ev.port}`;
  return null;
}

// الاتّصالاتُ التي تقع على هذا النظام: ‏platforms تسمّيه.
const onPlatform = (net, platform) => (net.connections || []).filter(c => (c.platforms || []).includes(platform));

// أصلٌ ⇐ معرّفاتُ الاتّصالات التي تذكره (في origins أو redirects).
export function originIndex(conns) {
  const idx = new Map();
  for (const c of conns)
    for (const o of [...(c.origins || []), ...(c.redirects || [])]) {
      const k = o.replace(/\/+$/, "");
      if (!idx.has(k)) idx.set(k, []);
      idx.get(k).push(c.id);
    }
  return idx;
}

// إعداداتُ «كلُّ شيءٍ مطفأ»: لكلّ اتّصالٍ يقع بلا طلب (‏automatic وafter_consent) طريقةُ إيقافه إن كانت إعدادًا.
// وما يُطفأ بجوابٍ أو فعلٍ يبقى على حاله: السيناريو لا يجيب ولا يسجّل الدخول، فلا يقع.
export function offSettings(net, platform) {
  const out = {};
  for (const c of onPlatform(net, platform))
    if (c.class !== "on_request" && c.off && "setting" in c.off) out[c.off.setting] = c.off.value;
  return out;
}

// إعداداتُ «طلبَ المستخدمُ الميزة»: الاتّصالاتُ المسمّاة تُشغَّل بعكس قيمة إيقافها (المنطقيّة وحدها).
export function onSettings(net, ids) {
  const out = {};
  for (const id of ids) {
    const c = (net.connections || []).find(x => x.id === id);
    if (!c) throw new Error(`اتّصالٌ غيرُ موجود في network.json: ${id}`);
    if (!c.off || typeof c.off.value !== "boolean") throw new Error(`${id}: لا إعدادَ منطقيًّا يشغّله`);
    out[c.off.setting] = !c.off.value;
  }
  return out;
}

// السيناريوهات. ‏allow: أصنافٌ يُسمح بأصولها، وallowIds: اتّصالاتٌ بأعيانها فوقها.
// ‏expect: اتّصالاتٌ يجب أن تُرى من أصلٍ لا يملكه غيرُها من المسموح في السيناريو. ‏witness: شاهدُ القياس (غيابُه قياسٌ معطوب)
// أم الميزةُ المقيسة نفسُها (غيابُها حكمٌ فاشل). ‏none: لا اتّصالَ إطلاقًا. ‏seed: يُزرع STORAGE_SEED قبله. ‏keep: في «solo:»
// المفتاحُ الذي تُرك على ما يُشحن به. وكلُّ ما سوى default يُقرأ بعد default بشاهده.
export const ON_REQUEST_PROBED = ["npm-package-info", "ts-types"];
// اتّصالاتُ «مفتاحٌ وحدَه»: كلُّ ما يقع بلا طلبٍ ويُطفأ بإعداد. وما ثبت منها يُكتب رقمُ بنائه بيدٍ في `off.measured_alone`،
// وبه وحدَه تقول صفحةُ الخصوصيّة (‏site/sitegen/privacy.py) «قيس إيقافُه».
export const soloIds = (net, platform) => onPlatform(net, platform).filter(c => c.class !== "on_request" && offText(c)).map(c => c.id);
// ما يُزرع في تخزين التطبيق قبل off وsolo: إصدارٌ سابقٌ أقدم، فيرى التطبيقُ «أوّلَ تشغيلٍ بعد ترقية» ويطلب ملاحظاتِ الإصدار
// (‏update.ts: ‏ProductContribution). بلا هذا لا يطلبها ملفُّ تعريفٍ جديدٌ أبدًا، فلا يُجرَّب مفتاحُها في off ولا وحدَه.
// ولا يُزرع في default: يبقى تثبيتًا جديدًا كما يُشحن، فلا يُعلَّق CI بمحتوى صفحة الملاحظات (صورةٌ فيها من أصلٍ آخر).
export const STORAGE_SEED = { "releaseNotes/lastVersion": "1.0.0" };
export function scenarios(net, platform) {
  const list = [
    { name: "default", title: "كما يُشحن ⇐ أصولُ automatic وحدها، والشاهدُ json-schemas يُرى",
      settings: {}, allow: ["automatic"], allowIds: [], expect: ["json-schemas"], witness: true, none: false, seed: false },
    { name: "off", title: "كلُّ اتّصالٍ يقع بلا طلبٍ مطفأٌ بإعداده ⇐ لا اتّصالَ إطلاقًا",
      settings: offSettings(net, platform), allow: [], allowIds: [], expect: [], witness: false, none: true, seed: true },
    // ميزةٌ في كلّ سيناريو: ‏npm-package-info وts-types يذهبان إلى registry.npmjs.org كلاهما، فلو شُغِّلا معًا شهد
    // أحدُهما للآخر. وحدَها تُرى أنّ إعدادَها نفسَه يُطلق الاتّصال.
    ...ON_REQUEST_PROBED.map(id => ({ name: `on_request:${id}`, title: `شُغِّل ${id} وحدَه ⇐ يُرى أصلُه، ولا يُقبل غيرُ أصوله وأصولِ automatic`,
      settings: onSettings(net, [id]), allow: ["automatic"], allowIds: [id], expect: [id], witness: false, none: false, seed: false })),
    // مفتاحٌ وحدَه: كلُّ المفاتيح مطفأةٌ إلّا مفتاحَه، يبقى على ما يُشحن به. ‏off يقول إنّ المفاتيحَ معًا تُسكت كلَّ شيء، وهذا
    // يقول إنّ إعادةَ هذا وحدَه تُعيد أصلَه — فهو يتحكّم في اتّصاله والبقيّةُ مطفأة، ولو شاركه أصلَه غيرُه (مطفأٌ هنا).
    // ولا يقول إنّ إطفاءَه وحدَه والبقيّةُ على ما تُشحن به يوقفه: ميزةٌ أخرى مشغَّلةٌ قد تطلب الأصلَ نفسَه.
    ...soloIds(net, platform).map(id => {
      const settings = offSettings(net, platform);
      const keep = (net.connections || []).find(c => c.id === id).off.setting;
      delete settings[keep];
      return { name: `solo:${id}`, title: `المفاتيحُ كلُّها مطفأةٌ إلّا ‏${keep} (‏${id}، على ما يُشحن به) ⇐ يُرى أصلُه، ولا أصلَ غيرُه`,
               settings, allow: [], allowIds: [id], expect: [id], witness: false, none: false, seed: true, keep };
    }),
  ];
  // إعداداتُ السيناريو لا تمسّ الوكيل: ‏http.proxy يكتبه المُطلِق، ولو غيّره سيناريو لخرج التطبيقُ من القياس.
  for (const s of list)
    for (const k of Object.keys(s.settings))
      if (k.startsWith("http.")) throw new Error(`${s.name}: إعدادُ ${k} يمسّ الوكيل`);
  return list;
}

// اختيارُ السيناريوهات من ‎--only‎: أسماءٌ بفاصلةٍ لاتينيّةٍ أو عربيّة، و«on_request» أو «solo» وحدَها كلُّ سيناريوهاتها. وdefault يُضاف
// دائمًا: هو شاهدُ القياس، وكلُّ ما سواه يُقرأ بعده. وoff يُضاف مع أيّ «solo:»: بلا off في التشغيلة نفسِها لا يُنسب
// أصلٌ عاد في solo إلى مفتاحه (قد يطلبه ما لا يُطفأ بإعداد). يُرجع {run, added, addedOff, error}.
export function selectScenarios(all, only) {
  if (!only) return { run: all, added: false, addedOff: false, error: null };
  const want = new Set();
  for (const raw of only.split(/[,،]/).map(s => s.trim()).filter(Boolean)) {
    const hit = raw === "on_request" || raw === "solo" ? all.filter(s => s.name.startsWith(`${raw}:`)) : all.filter(s => s.name === raw);
    if (!hit.length) return { run: [], added: false, addedOff: false, error: `«${raw}» غيرُ معروف. المعروفة: ${all.map(s => s.name).join(",")} (و‎on_request‎ وsolo وحدَهما كلُّ سيناريوهاتهما)` };
    for (const s of hit) want.add(s.name);
  }
  const added = !want.has("default");
  want.add("default");
  const addedOff = [...want].some(n => n.startsWith("solo:")) && !want.has("off");
  if (addedOff) want.add("off");
  return { run: all.filter(s => want.has(s.name)), added, addedOff, error: null };
}

// سيناريو يُقرأ بعد default: إن لم يقم default سليمًا (شاهدُه رُئي ولا قياسَ معطوبًا فيه) فهو بلا معنى.
export function dependsOnDefault(sc, defaultOk) {
  return sc.name !== "default" && defaultOk !== true
    ? [`«default» لم يقم سليمًا بشاهده: «${sc.name}» لا يُقرأ في هذه التشغيلة`] : [];
}

// الاتّصالُ الوحيدُ صاحبُ الأصل بين المعطَين: شاهدٌ لا لبسَ فيه. وإلّا null.
const uniqueOwner = (ids) => (ids && ids.length === 1 ? ids[0] : null);

const byId = (conns) => new Map(conns.map(c => [c.id, c]));
const offText = (c) => (c && c.off && "setting" in c.off ? `${c.off.setting}=${JSON.stringify(c.off.value)}` : "");
// ما يميّز المتّصلَ في User-Agent آخرُه (‏Electron/… وnpm/… وnode)، لا بادئةُ Chromium المشتركة.
const uaTail = (ua) => {
  const toks = (ua || "").match(/[\w.-]+\/[\w.-]+/g) || [];
  return toks.length ? toks.slice(-2).join(" ") : (ua || "").slice(0, 40);
};

// الحكم. ‏proxied: أحداثُ الوكيل، وtcp: ما رآه المراقب (‏parseTcp)، وproxyPort منفذُ الوكيل.
// يُرجع {fails, op, notes, limits, seen, strictSeen, hits}:
//   ‏fails أحكامٌ فاشلة تقول أين الخلل (خروج 1)، وop ما يجعل القياسَ نفسَه موضعَ شكّ (خروج 2)، وnotes ما رُئي سليمًا،
//   وlimits حدودُ القياس (أصولٌ مشتركة) يطبعها المُطلِق مرّةً واحدة، وseen المشهودُ لها من أصلٍ لا يملكه غيرُها من المسموح،
//   وstrictSeen من أصلٍ لا يملكه غيرُها إطلاقًا (لقائمة مفاتيح الإيقاف المجرَّبة)، وhits الأصولُ المسموحةُ التي رُئيت.
export function verdict({ net, platform, scenario, proxied, tcp, proxyPort }) {
  const conns = onPlatform(net, platform);
  const conn = byId(conns);
  const all = originIndex(conns);
  const allowedConns = conns.filter(c => scenario.allow.includes(c.class) || scenario.allowIds.includes(c.id));
  const allowed = originIndex(allowedConns);
  const fails = [], op = [], notes = [], limits = [];
  const seen = new Set(), strictSeen = new Set(), hits = [];
  const origins = new Map();
  for (const ev of proxied) {
    if (ev.kind === "rejected") { fails.push(`طلبٌ لم يفهمه الوكيل (${ev.why}): ‏${ev.url} — لا يُعرف إلى أين ذهب (اقرأ proxy.json)`); continue; }
    const o = originOf(ev);
    if (!o) continue;
    const e = origins.get(o) || { n: 0, ua: ev.ua || "" };
    e.n++;
    origins.set(o, e);
  }
  for (const [o, { n, ua }] of [...origins].sort()) {
    const who = ua ? ` [${uaTail(ua)}]` : "";
    const owners = all.get(o) || [];
    if (scenario.none) {
      const named = owners.map(id => `${id} (${offText(conn.get(id)) ? `‏${offText(conn.get(id))}` : conn.get(id).class})`);
      fails.push(!owners.length
        ? `${o} (${n}×)${who}: ليس في network.json، ووقع والمفاتيحُ كلُّها مطفأة — التطبيقُ يتّصل بما لم يُعلَن`
        : owners.length === 1 ? `${o} (${n}×)${who}: أصلُ ${named[0]} — مفتاحُه لم يوقفه`
        : `${o} (${n}×)${who}: أحدُ هؤلاء لم يوقفه مفتاحُه: ${named.join("، ")}`);
      continue;
    }
    if (allowed.has(o)) {
      const mine = allowed.get(o);
      const u = uniqueOwner(mine);
      if (u) seen.add(u);
      hits.push(o);
      if (uniqueOwner(owners)) strictSeen.add(owners[0]);
      notes.push(`${o} (${n}×) ← ${mine.join("، ")}${u ? "" : " (مشترك)"}`);
      if (owners.length > 1) limits.push(`${o}: يملكه ${owners.join("، ")} — لا يُفرَّق بينها`);
    } else if (owners.length) {
      fails.push(`${o} (${n}×)${who}: أصلُ ${owners.map(id => `${id} (${conn.get(id).class})`).join("، ")} — وقع في «${scenario.name}» ولا يقع فيه: إمّا إيقافُه لا يعمل، أو صنفُه في network.json خطأ`);
    } else {
      fails.push(`${o} (${n}×)${who}: ليس في network.json — إن كان مقصودًا فأضِفه إلى origins اتّصالِه، وإلّا فالتطبيقُ يتّصل بما لم يُعلَن`);
    }
  }
  for (const id of scenario.expect)
    if (!seen.has(id)) {
      if (scenario.witness) op.push(`الشاهدُ ${id} لم يُرَ من أصلٍ لا يملكه غيرُه: القياسُ نفسُه موضعُ شكّ (هل مرّ التطبيقُ بالوكيل؟)، فلا يُقرأ ما سواه`);
      else if (scenario.keep) fails.push(`تُرك ‏${scenario.keep} على ما يُشحن به (والبقيّةُ مطفأة) ولم يُرَ أصلُ ${id}: هل يُشحن مشغَّلًا، وهل وقع ما يُطلقه في نافذة المِجَسّ (لملاحظات الإصدار: ‏STORAGE_SEED)؟`);
      else fails.push(`شُغِّل ${id} (‏${Object.entries(scenario.settings).map(([k, v]) => `${k}=${JSON.stringify(v)}`).join("، ")}) ولم يُرَ أصلُه: هل يُطلقه الإعداد، وهل طلب المِجَسُّ ما يحتاجه (‏net/probe/extension.js)؟`);
    }
  // منافذُ الشجرة: ما تُصغي عليه، وطرفُ كلّ مقبسٍ لها — اتّصالٌ بين عمليّتين منها يُرى من الطرفين.
  const own = new Set([proxyPort, ...(tcp.LISTEN || []).map(l => l.port), ...(tcp.TCP || []).map(t => t.local).filter(Boolean)]);
  for (const t of tcp.TCP || []) {
    if (UNBOUND.has(t.remote)) continue;
    if (LOOPBACK.has(t.remote)) {
      if (!own.has(t.port))
        fails.push(`اتّصالٌ محلّيٌّ بمنفذٍ ليس الوكيلَ ولا التطبيق: ${t.remote}:${t.port} من ${t.name} (pid ${t.pid}) — قد يكون وكيلًا آخرَ على الجهاز يحمله إلى الخارج؛ سطرُ PROC في tcp.tsv يسمّي العمليّة`);
      continue;
    }
    fails.push(`اتّصالٌ لم يمرّ بالوكيل: ${t.remote}:${t.port} من ${t.name} (pid ${t.pid}) — الخللُ في التطبيق (يتجاهل الوكيل) لا في network.json؛ سطرُ PROC في tcp.tsv يسمّي أمرَه`);
  }
  return { fails, op, notes, limits, seen, strictSeen, hits };
}

// مخرجُ مراقب الاتّصالات (‏tcpwatch.ps1): ‏«READY» ثمّ «PROC\tpid\tname cmd» و«TCP\tpid\tremote\tport\tname\tlocal»
// و«LISTEN\tpid\tport\tname» و«WARN\tرسالة»، وفي آخره «END\tcycleMaxMs».
export function parseTcp(text) {
  const out = { TCP: [], LISTEN: [], PROC: [], WARN: [], ready: false, end: null };
  // ‏Add-Content -Encoding UTF8 في PowerShell 5 يبدأ الملفَّ بعلامة ترتيب البايتات: بدونها لا يُرى READY.
  for (const line of text.replace(/^\uFEFF/, "").split(/\r?\n/)) {
    const f = line.split("\t");
    if (f[0] === "TCP" && f.length >= 5) out.TCP.push({ pid: Number(f[1]), remote: f[2], port: Number(f[3]), name: f[4], local: Number(f[5]) || 0 });
    else if (f[0] === "LISTEN" && f.length >= 4) out.LISTEN.push({ pid: Number(f[1]), port: Number(f[2]), name: f[3] });
    else if (f[0] === "PROC" && f.length >= 3) out.PROC.push({ pid: Number(f[1]), cmd: f[2] });
    else if (f[0] === "WARN") out.WARN.push(f.slice(1).join("\t"));
    else if (f[0] === "READY") out.ready = true;
    else if (f[0] === "END") out.end = { cycleMaxMs: Number(f[1]) || 0 };
  }
  return out;
}

// هل المراقبُ رأى؟ مراقبٌ مات أو عمي أو تعثّر يجعل «لا اتّصالَ خارجَ الوكيل» صفرًا فارغًا. يُرجع أسبابَ الشكّ (فارغةٌ = سليم):
// بدأ (‏READY)، وبلغ آخرَه (‏END)، ولم تفشل له دورة (‏WARN)، ودورتُه دون MAX_CYCLE_MS، ورأى العمليّةَ الجذر، وإن مرّ بالوكيل
// شيءٌ — والشاهدُ يمرّ به في كلّ سيناريو — رأى اتّصالًا به.
export function watcherProblems(tcp, rootPid, proxyPort, proxiedCount) {
  const p = [];
  if (!tcp.ready) p.push("المراقبُ لم يبدأ (لا READY)");
  if (!tcp.end) p.push("المراقبُ لم يبلغ آخرَه (لا END): مات في الطريق");
  if (tcp.WARN.length) p.push(`فشلت للمراقب ${tcp.WARN.length} دورة (أوّلُها: ${tcp.WARN[0].slice(0, 120)}): ما بينها لم يُرَ`);
  if (tcp.end && tcp.end.cycleMaxMs > MAX_CYCLE_MS) p.push(`أطولُ دورةٍ للمراقب ${tcp.end.cycleMaxMs} م.ث فوق ${MAX_CYCLE_MS}: العيّناتُ متباعدةٌ لا تراقب`);
  if (!tcp.PROC.some(x => x.pid === rootPid)) p.push(`المراقبُ لم يرَ العمليّةَ الجذر (pid ${rootPid})`);
  if (proxiedCount > 0 && !tcp.TCP.some(t => LOOPBACK.has(t.remote) && t.port === proxyPort))
    p.push(`مرّ بالوكيل ${proxiedCount} اتّصالًا ولم يرَ المراقبُ أيًّا منها: هو أعمى عن اتّصالات التطبيق`);
  return p;
}

// هل مرّ الشاهدُ بالوكيل؟ يطلبه المِجَسّ عبر http.proxy في كلّ سيناريو: غيابُه أنّ مضيفَ الامتدادات لا يمرّ بالوكيل.
export function canaryProblems(proxied) {
  return proxied.some(e => e.kind === "canary") ? []
    : [`الشاهدُ ${CANARY_HOST} لم يمرّ بالوكيل: مضيفُ الامتدادات لا يمرّ به (‏http.proxy)، أو المِجَسّ لم يطلبه`];
}

// هل طُبِّقت إعداداتُ السيناريو؟ المِجَسّ يكتب لكلّ مفتاح «cfg مفتاح = قيمة» و«reg مفتاح = true|false» (هل يسجّله أحد).
// ‏getConfiguration().get يُرجع قيمةَ settings.json ولو لم يسجّل المفتاحَ أحد، فمفتاحٌ غيّر المنبعُ اسمَه يُقرأ بقيمته
// المكتوبة ولا يوقف شيئًا — والتسجيلُ (‏inspect().defaultValue) هو ما يقول إنّه حيّ. يُرجع ما خالف.
export function settingsProblems(probeLog, settings) {
  const got = new Map(), reg = new Map();
  for (const m of probeLog.matchAll(/^\S+\tcfg (\S+) = (.*)$/gm)) got.set(m[1], m[2].trim());
  for (const m of probeLog.matchAll(/^\S+\treg (\S+) = (true|false)$/gm)) reg.set(m[1], m[2] === "true");
  const p = [];
  for (const [k, v] of Object.entries(settings)) {
    if (!got.has(k)) p.push(`${k}: لم يقرأه المِجَسّ`);
    else if (got.get(k) !== JSON.stringify(v)) p.push(`${k}: ‏${got.get(k)} لا ${JSON.stringify(v)} — الإعدادُ لم يُطبَّق`);
    if (got.has(k) && reg.get(k) !== true) p.push(`${k}: لا يسجّله أحدٌ في الحزمة — هل غيّر المنبعُ اسمَه؟ صحِّح off.setting في network.json`);
  }
  return p;
}

// ما ثبت من مفاتيح الإيقاف في تشغيلة: ‏results سيناريوهاتُها ({name, fails, op, hits}). بلا off سليمٍ فيها (لا ❌ ولا ⛔) لا
// يثبت شيء (‏null): نجاحُ «solo:X» لا يُنسب إلى مفتاح X إلّا إن رُئي أنّ المفاتيحَ كلَّها مطفأةً لا تترك اتّصالًا. وإلّا
// فخريطةُ ما نجح له «solo:» بلا ❌ ولا ⛔ ⇐ الأصولُ التي ثبت بها.
export function switchProofs(results) {
  const off = results.find(r => r.name === "off");
  if (!off || off.fails.length || off.op.length) return null;
  return new Map(results.filter(r => r.name.startsWith("solo:") && !r.fails.length && !r.op.length)
    .map(r => [r.name.slice("solo:".length), r.hits || []]));
}

// مفاتيحُ «off»: ما ثبت منها وحدَه، وما جُرِّب مع غيره، وما لم يُجرَّب، وما لا يُطفأ بإعداد. ‏alone: من switchProofs —
// أُعيد مفتاحُه وحدَه فعاد أصلُه (معرّفٌ ⇐ الأصولُ التي ثبت بها). ‏together: ما رُئي في default من أصلٍ لا يملكه اتّصالٌ آخرُ إطلاقًا (‏strictSeen) — فصفرُه
// في off يقول إنّ المفاتيحَ معًا توقفه، لا إنّ مفتاحَه يتحكّم فيه. وما ثبت بأصولٍ كلُّها مشتركةٌ يُوسم: ‏solo يثبت أنّ
// مفتاحَه يتحكّم في الاتّصال بذلك الأصل، لا أيُّ شيفرةٍ طلبته؛ وأصلٌ لا يملكه غيرُه يكفي ليُرفع الوسم. يطبعه المُطلِق في آخر التشغيلة إن ثبت off.
export function offCoverage(net, platform, { alone, together }) {
  const out = { alone: [], together: [], untested: [], byUser: [] };
  const conns = onPlatform(net, platform);
  const idx = originIndex(conns);
  for (const c of conns.filter(c => c.class !== "on_request")) {
    if (!offText(c)) { out.byUser.push(`${c.id} (${c.off && c.off.answer ? "جوابٌ لا يُعطى" : "فعلٌ لا يُفعل"})`); continue; }
    const by = alone.get(c.id);
    const shared = !!by && by.length > 0 && by.every(o => (idx.get(o) || []).length > 1);
    const line = `${c.id} (‏${offText(c)})${shared ? " — ثبت بأصلٍ مشترك، انظر حدودَ القياس" : ""}`;
    (alone.has(c.id) ? out.alone : together.has(c.id) ? out.together : out.untested).push(line);
  }
  return out;
}
