// يسجّل صفحةً من الموقع خطوةً خطوة كما يصفها سيناريو الفيديو [MEDIA-02]، عبر CDP في متصفّحٍ مفتوح.
//
//   node build/lib/record_page.mjs <منفذ CDP> <رابط الصفحة> <plan.json> <مجلّد الإطارات>
//
// ‏plan.json يكتبه build/make_docs_video.py: السيناريو، ومعه لكلّ خطوةٍ `hold` = أقلُّ مدّةٍ لها بالثواني
// (طولُ تعليقها المولَّد وفُسحةٌ بعده). فالخطوةُ تدوم ما بقيت أفعالُها أو تعليقُها، أيُّهما أطول:
// الصورةُ لا تسبق الكلامَ ولا تتأخّر عنه. ولا شيءَ هنا يعرف الصوت أو ffmpeg.
//
// ويكتب في المجلّد الإطاراتِ JPEG، و`timeline.json`: لكلّ إطارٍ ملفُّه ووقتُه، ولكلّ خطوةٍ بدايتُها،
// والأوقاتُ كلُّها بالثواني من بداية التسجيل.
import fs from "node:fs";
import path from "node:path";

const [port, url, planPath, outdir] = process.argv.slice(2);
if (!outdir) {
  console.error("الاستعمال: node record_page.mjs <منفذ> <رابط> <plan.json> <مجلّد>");
  process.exit(2);
}
if (typeof WebSocket === "undefined") {
  console.error(`❌ ‏Node ‎${process.versions.node}‎ بلا WebSocket مدمج: المسجِّلُ يحتاج Node ‏22 أو أحدث`);
  process.exit(2);
}
const plan = JSON.parse(fs.readFileSync(planPath, "utf8"));
fs.mkdirSync(outdir, { recursive: true });

const list = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const page = list.find(t => t.type === "page");
if (!page) { console.error("❌ لا صفحةَ في المتصفّح على المنفذ " + port); process.exit(1); }
const ws = new WebSocket(page.webSocketDebuggerUrl);
let id = 0;
const pend = new Map();
const frames = [];
let recording = false;
let t0 = 0;
const now = () => Date.now() / 1000;

ws.onmessage = e => {
  const m = JSON.parse(e.data);
  if (m.id && pend.has(m.id)) {
    const { ok, fail } = pend.get(m.id);
    pend.delete(m.id);
    if (m.error) fail(new Error(`${m.error.message} (${m.error.code})`)); else ok(m.result);
    return;
  }
  if (m.method === "Page.screencastFrame") {
    const p = m.params;
    if (recording) {
      const f = path.join(outdir, `f${String(frames.length).padStart(5, "0")}.jpg`);
      fs.writeFileSync(f, Buffer.from(p.data, "base64"));
      // وقتُ الوصول لا `metadata.timestamp`: ساعتُه ساعةُ المُصيِّر، والعلاماتُ بساعة هذه العمليّة.
      frames.push({ file: path.basename(f), t: Math.max(0, now() - t0) });
    }
    ws.send(JSON.stringify({ id: ++id, method: "Page.screencastFrameAck", params: { sessionId: p.sessionId } }));
  }
};
await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });
const send = (method, params = {}) => new Promise((ok, fail) => {
  const i = ++id;
  pend.set(i, { ok, fail });
  ws.send(JSON.stringify({ id: i, method, params }));
});
const sleep = s => new Promise(r => setTimeout(r, Math.max(0, s) * 1000));
const evaluate = async expr => {
  const r = await send("Runtime.evaluate", { expression: expr, returnByValue: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.text);
  return r.result.value;
};
// ‏[الرمز، رقمُه في ويندوز، ما يُكتب على الزرّ، اسمُه بالعربيّة]: رمزُ المفتاح كما على لوحة المفاتيح، يُرسم زرًّا أسفلَ
// الصفحة لحظةَ يُضغط وتحته اسمُه كما يُنطق، فيرى المشاهدُ المفتاحَ الذي يسمع اسمَه. ومتى يظهر وكم يبقى من الخطّة
// (‏`keycap`): الأداةُ تحسبه في مهلة التسجيل.
const KEYS = { Enter: ["Enter", 13, "Enter ↵", "مفتاح الإدخال"], ArrowDown: ["ArrowDown", 40, "↓", "السهم السفليّ"],
               ArrowUp: ["ArrowUp", 38, "↑", "السهم العلويّ"], Escape: ["Escape", 27, "Esc", "مفتاح الهروب"],
               Tab: ["Tab", 9, "Tab ⇥", "مفتاح الجدولة"], "/": ["Slash", 191, "/", "الشرطة المائلة"] };

// يجري في الصفحة لا هنا، ويعرّف دالّتين:
//   ‏`window.__mihrabKeycap(رمز، اسم، قبلَ الضغط، بعدَه)` بالملّي ثانية. وقبلَ الضغط سالبٌ لصفحةٍ فتحها المفتاحُ نفسُه:
//   الزرُّ ظاهرٌ مرفوعًا بلا ظهورٍ ولا ضغطٍ ثانيًا. أسفلَ الصفحة تحت تذييلها، والأسهمُ أكبرُ وأثقل (رسمُها في الخطّ
//   أرفعُ من غيرها)، والاسمُ بخطّ الموقع العربيّ (‏`--font-ar` يعبر إلى الظلّ) لا بخطّ النظام.
//   ‏`window.__mihrabRing()`: حلقةُ ضوءٍ تتّسع وتخبو حول ما صار في البؤرة بعد الضغط — الزرُّ أسفلَ الشاشة والحدثُ
//   أعلاها، فالحلقةُ تقول للعين أين حدث.
// وكلاهما في ظلٍّ مغلق (‏shadow DOM): لا يمسّه CSS الموقع ولا يمسّه، ولا يأخذ تركيزًا ولا نقرة، ولا يقرؤه قارئُ الشاشة.
function installKeycap() {
  let timers = [];
  const layer = (id, css, sheet) => {
    const host = document.createElement("div");
    host.id = id;
    host.setAttribute("aria-hidden", "true");
    host.style.cssText = css + ";z-index:2147483647;pointer-events:none";
    const root = host.attachShadow({ mode: "closed" });
    const style = document.createElement("style");
    style.textContent = sheet;
    root.append(style);
    host.__root = root;
    document.body.appendChild(host);
    return host;
  };
  const show = (label, name, lead, hold) => {
    if (!document.body) {
      document.addEventListener("DOMContentLoaded", () => show(label, name, lead, hold), { once: true });
      return;
    }
    let host = document.getElementById("mihrab-keycap");
    if (!host) {
      // ‎24px‎ فوق حافّة الإطار: أقربُ منها يزحم اللوحَ إلى الحافّة ويقع تحت أزرار المشغّل.
      host = layer("mihrab-keycap", "position:fixed;left:0;right:0;bottom:24px;display:flex;justify-content:center",
        // لوحٌ داكنٌ نصفُ شفّافٍ خلف الزرّ واسمِه: الزرُّ فاتحٌ، فعلى صفحةٍ فاتحةٍ (‏`theme: light`) كان
        // يذوب فيها ولا يُرى منه إلّا ظلُّه، وعلى الداكنة يفصله عمّا تحته من نصّ.
        ".w{display:flex;flex-direction:column;align-items:center;gap:10px;opacity:0;padding:16px 22px 12px;" +
        "border-radius:20px;background:rgba(6,12,16,.8);-webkit-backdrop-filter:blur(6px);backdrop-filter:blur(6px);" +
        "border:1px solid rgba(255,255,255,.08);" +
        "box-shadow:0 10px 30px rgba(0,0,0,.35)}" +
        ".w.on{opacity:1}" +
        ".k{direction:ltr;min-width:72px;height:72px;padding:0 22px;box-sizing:border-box;display:flex;" +
        "align-items:center;justify-content:center;font:600 28px/1 'Segoe UI',system-ui,sans-serif;color:#1f2328;" +
        "border-radius:12px;border:1px solid #8b929b;background:linear-gradient(#fdfdfe,#e3e6ea);" +
        "box-shadow:inset 0 -6px 0 #c7ccd3,0 6px 0 #5f6670,0 14px 28px rgba(0,0,0,.55);" +
        "transform:translateY(10px);transition:transform .09s,box-shadow .09s}" +
        ".k.arrow{font-size:42px;font-weight:700}" +
        ".w.on .k{transform:none}" +
        ".w.down .k{transform:translateY(5px);box-shadow:inset 0 -3px 0 #c7ccd3,0 1px 0 #5f6670,0 6px 14px rgba(0,0,0,.45)}" +
        // والاسمُ على اللوح نفسِه بلا شريطٍ له: شريطٌ داكنٌ في لوحٍ داكنٍ صندوقٌ في صندوق.
        ".n{direction:rtl;font:600 18px/1.5 var(--font-ar,system-ui),sans-serif;color:#f1f4f5;padding:0 4px}");
      const w = document.createElement("div");
      w.className = "w";
      const cap = document.createElement("div");
      cap.className = "k";
      const nm = document.createElement("div");
      nm.className = "n";
      w.append(cap, nm);
      host.__root.append(w);
      host.__w = w;
      host.__cap = cap;
      host.__name = nm;
    }
    const w = host.__w;
    timers.forEach(clearTimeout);
    timers = [];
    host.__cap.textContent = label;
    host.__cap.classList.toggle("arrow", /^[←↑→↓]$/.test(label));
    host.__name.textContent = name;
    w.classList.remove("down");
    if (lead >= 0) {
      requestAnimationFrame(() => w.classList.add("on"));
      timers.push(setTimeout(() => w.classList.add("down"), lead));
      timers.push(setTimeout(() => w.classList.remove("down"), lead + 160));
    } else {
      w.classList.add("on");
    }
    timers.push(setTimeout(() => w.classList.remove("on"), Math.max(0, lead) + hold));
    return true;
  };
  const ring = () => {
    const el = document.activeElement;
    if (!el || el === document.body || !document.body) return false;
    const r = el.getBoundingClientRect();
    const old = document.getElementById("mihrab-keyring");
    if (old) old.remove();
    const host = layer("mihrab-keyring",
      `position:fixed;left:${r.left - 6}px;top:${r.top - 6}px;width:${r.width + 12}px;height:${r.height + 12}px`,
      "@keyframes p{from{opacity:1;transform:scale(.97)}to{opacity:0;transform:scale(1.04)}}" +
      ".r{position:absolute;inset:0;box-sizing:border-box;border:3px solid var(--gold,#E3BE68);border-radius:12px;" +
      "box-shadow:0 0 18px 2px var(--gold,#E3BE68);animation:p .9s ease-out forwards}");
    const rg = document.createElement("div");
    rg.className = "r";
    host.__root.append(rg);
    let frames = 0;
    const follow = () => {
      if (host.isConnected === false || ++frames > 60) return;
      const b = el.getBoundingClientRect();
      Object.assign(host.style, { left: b.left - 6 + "px", top: b.top - 6 + "px" });
      requestAnimationFrame(follow);
    };
    requestAnimationFrame(follow);
    setTimeout(() => host.remove(), 950);
    return true;
  };
  window.__mihrabKeycap = show;
  window.__mihrabRing = ring;
}
const KEYCAP_JS = `(${installKeycap})()`;

// يُظهر الزرَّ ثمّ ينتظر حتّى لحظة ضغطه. والزرُّ زينة: إن لم يُرسم (صفحةٌ تتبدّل) ضُغط المفتاحُ بلاه، فلا يسقط
// التسجيل. وما بعد الضغط يُتابَع بلا انتظار: مفتاحٌ فتح صفحةً جديدة (‏Enter على نتيجة) محا الزرَّ معها، فيُرسم فيها
// بقيّةَ مدّته. ومفتاحٌ بعده يُنهي متابعتَه (‏`capGen`)، فلا يُرسم رمزٌ قديمٌ على صفحة مفتاحٍ لاحق.
// والصفحةُ وحدَها تُعذَر: توقيتٌ ليس رقمًا (حقلٌ تغيّر اسمُه في جانبٍ واحد) خطأٌ يُسقط التسجيل، وتسجيلٌ ضُغطت
// فيه مفاتيح ولم يُرسم زرٌّ واحدٌ يسقط في آخره (‏`capsDrawn`) — لا فيديو بلا زرٍّ وبلا رسالة.
let capGen = 0, keysPressed = 0, capsDrawn = 0;
async function keycap(cap, name) {
  const { lead, show } = plan.keycap;
  if (!(lead >= 0 && show > 0)) throw new Error(`توقيتُ زرّ المفتاح في الخطّة غيرُ رقم: ${JSON.stringify(plan.keycap)}`);
  const g = ++capGen;
  keysPressed++;
  const call = (l, h) => `window.__mihrabKeycap(${JSON.stringify(cap)}, ${JSON.stringify(name)}, ${l}, ${h})`;
  const first = call(lead * 1000, show * 1000);
  try { if (await evaluate(first) === true) capsDrawn++; } catch { /* الصفحةُ تتبدّل: يُضغط بلا زرّ */ }
  await sleep(lead);
  const until = now() + show;
  (async () => {
    while (recording && g === capGen && now() < until - 0.2) {
      await sleep(0.1);
      if (!(recording && g === capGen)) break;
      try {
        await evaluate(`document.readyState !== "loading" && !document.getElementById("mihrab-keycap") &&
          (${call(-1, Math.round((until - now()) * 1000))}, true)`);
      } catch { /* الصفحةُ تتبدّل: المحاولةُ التالية */ }
    }
  })();
}

// بعد الضغط بقليل (تنتقل البؤرةُ أوّلًا)، بلا انتظار: الحلقةُ زينةٌ كالزرّ لا تؤخّر الخطوة ولا تُسقطها.
function ring() {
  (async () => {
    await sleep(0.06);
    if (!recording) return;
    try { await evaluate("window.__mihrabRing && window.__mihrabRing()"); } catch { /* الصفحةُ تتبدّل */ }
  })();
}

async function act(a) {
  if ("wait" in a) return sleep(a.wait);
  if ("focus" in a || "click" in a) {
    const sel = JSON.stringify(a.focus ?? a.click);
    const verb = "focus" in a ? "focus" : "click";
    const found = await evaluate(`(() => { const el = document.querySelector(${sel}); if (!el) return false;
      ${verb === "focus" ? "el.focus({preventScroll: true})" : "el.click()"}; return true; })()`);
    if (!found) throw new Error(`لا عنصرَ يطابق ${sel}`);
    return;
  }
  if ("type" in a) {
    for (const ch of a.type) {
      await send("Input.insertText", { text: ch });
      await sleep(a.every ?? 0.25);
    }
    return;
  }
  if ("key" in a) {
    const [code, vk, cap, name] = KEYS[a.key];
    await keycap(cap, name);
    // ‏`text` لمفتاحٍ يكتب حرفًا: بلاه لا يصل `keydown` بـ`e.key` الذي تنتظره الصفحة
    const text = a.key.length === 1 ? a.key : undefined;
    await send("Input.dispatchKeyEvent", { type: text ? "keyDown" : "rawKeyDown", key: a.key, code,
                                           windowsVirtualKeyCode: vk, text });
    await send("Input.dispatchKeyEvent", { type: "keyUp", key: a.key, code, windowsVirtualKeyCode: vk });
    ring();
    return;
  }
  throw new Error("فعلٌ مجهول: " + JSON.stringify(a));
}

const [w, h] = plan.viewport;
const marks = [];
let end = 0;
// ‏المتصفّحُ يُغلَق من هنا نجحَ التسجيلُ أو فشل، فتخرج عمليّاتُه كلُّها وتترك ملفَّ التعريف لمن يحذفه
// (‏kill في الأداة يقتل الأمَّ وحدها على ويندوز). والردُّ قد لا يصل: الاتّصالُ يُغلَق مع المتصفّح.
try {
  await send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: plan.scale, mobile: false });
  await send("Emulation.setEmulatedMedia", { features: [{ name: "prefers-color-scheme", value: plan.theme }] });
  await send("Page.enable");
  // ‏`keycap` في كلّ صفحةٍ تُفتح، فيبقى زرُّ «Enter» ظاهرًا على الصفحة التي فتحها.
  await send("Page.addScriptToEvaluateOnNewDocument", { source: KEYCAP_JS });
  await send("Page.navigate", { url });
  await sleep(2.5);   // تحميلٌ وخطوط: لا إطارَ نصفِ مرسوم في أوّل الفيديو
  // ‏`start`: العنصرُ تحت الترويسة من أوّل إطار — حيث ترفعه الصفحةُ نفسُها (‏`show` في docs.js: ‏`--header-h` ‏+ ‎12‎)
  // حين تفيض نتائجُه —، فلا تمريرَ يهزّ الصفحةَ حين يُركَّز عليه أو يُكتب فيه بعدُ.
  if (plan.start) {
    const sel = JSON.stringify(plan.start);
    const found = await evaluate(`(() => { const el = document.querySelector(${sel}); if (!el) return false;
      const hh = parseFloat(getComputedStyle(document.documentElement).getPropertyValue("--header-h")) || 0;
      window.scrollBy({top: el.getBoundingClientRect().top - hh - 12, behavior: "instant"}); return true; })()`);
    if (!found) throw new Error(`لا عنصرَ يطابق ${sel}`);
    await sleep(0.4);
  }
  // ‏JPEG لا PNG: ترميزُ الإطار أسرع فيصل أكثرُ منها أثناء الكتابة (‏PNG ‏~3 إطارات في الثانية)، والجودةُ
  // فوق ما يُبقيه H.264 بعدها.
  await send("Page.startScreencast", { format: "jpeg", quality: 92, maxWidth: Math.round(w * plan.scale),
                                       maxHeight: Math.round(h * plan.scale), everyNthFrame: 1 });
  t0 = now();
  recording = true;
  await sleep(plan.lead);

  for (const step of plan.steps) {
    const start = now();
    marks.push(start - t0);
    for (const a of step.do) await act(a);
    await sleep(step.hold - (now() - start));
  }
  if (keysPressed && !capsDrawn) throw new Error(`ضُغط ${keysPressed} مفتاحًا ولم يُرسم زرٌّ واحد على الشاشة`);
  await sleep(plan.tail);
  end = now() - t0;
  recording = false;
  await send("Page.stopScreencast");
} finally {
  recording = false;
  await Promise.race([send("Browser.close").catch(() => {}), sleep(2)]);
  ws.close();
}
if (!frames.length) { console.error("❌ لم يصل إطارٌ واحد"); process.exit(1); }
fs.writeFileSync(path.join(outdir, "timeline.json"), JSON.stringify({ frames, marks, end }, null, 1));
console.log(`✅ ${frames.length} إطارًا في ${end.toFixed(2)} ثانية`);
