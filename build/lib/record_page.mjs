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
const KEYS = { Enter: ["Enter", 13], ArrowDown: ["ArrowDown", 40], ArrowUp: ["ArrowUp", 38],
               Escape: ["Escape", 27], Tab: ["Tab", 9], "/": ["Slash", 191] };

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
    const [code, vk] = KEYS[a.key];
    // ‏`text` لمفتاحٍ يكتب حرفًا: بلاه لا يصل `keydown` بـ`e.key` الذي تنتظره الصفحة
    const text = a.key.length === 1 ? a.key : undefined;
    await send("Input.dispatchKeyEvent", { type: text ? "keyDown" : "rawKeyDown", key: a.key, code,
                                           windowsVirtualKeyCode: vk, text });
    await send("Input.dispatchKeyEvent", { type: "keyUp", key: a.key, code, windowsVirtualKeyCode: vk });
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
