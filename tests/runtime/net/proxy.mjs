// وكيلٌ يسجّل وجهةَ كلّ اتّصالٍ يمرّ به (المضيف والمنفذ والوقت) ويمرّر البايتاتِ كما هي — لا يفكّ التشفير [NET-PROBE].
// يُصغي على 127.0.0.1 بمنفذٍ يختاره النظام (لا منفذَ ثابتٌ يتصادم مع غيره)، ويُرجع الأحداثَ في الذاكرة.
import http from "node:http";
import net from "node:net";
import { CANARY_HOST, MAX_CYCLE_MS } from "./verdict.mjs";

export function startProxy() {
  const events = [];
  const t0 = Date.now();
  const log = (o) => events.push({ t: +((Date.now() - t0) / 1000).toFixed(1), ...o });
  const sockets = new Set();
  const track = (s) => { sockets.add(s); s.on("close", () => sockets.delete(s)); };

  const server = http.createServer((req, res) => {
    // HTTP صريح: يُسجَّل المضيفُ والمسار، ويُمرَّر.
    let u;
    // طلبٌ بلا عنوانٍ مطلق لا يُمرَّر، لكنّه يُسجَّل: الحكمُ يُحمِّره، فلا يمرّ بالوكيل شيءٌ بلا أثر.
    try { u = new URL(req.url); } catch { log({ kind: "rejected", why: "عنوانٌ غيرُ مطلق", url: String(req.url).slice(0, 120) }); res.writeHead(400).end(); return; }
    const port = Number(u.port) || 80;
    log({ kind: "http", method: req.method, host: u.hostname, port, path: u.pathname, ua: req.headers["user-agent"] || "" });
    const up = http.request({ host: u.hostname, port, method: req.method, path: u.pathname + u.search, headers: req.headers },
      (r) => { res.writeHead(r.statusCode, r.headers); r.pipe(res); });
    up.on("error", (e) => { log({ kind: "error", host: u.hostname, err: e.code }); res.destroy(); });
    req.pipe(up);
  });

  // ‏ws:// عبر الوكيل (طلبُ Upgrade) لا يُمرَّر: يُسجَّل بأصله ويُغلق، فيراه الحكمُ كأيّ HTTP صريح.
  server.on("upgrade", (req, sock) => {
    track(sock);
    let u;
    try { u = new URL(req.url); } catch { log({ kind: "rejected", why: "Upgrade بلا عنوانٍ مطلق", url: String(req.url).slice(0, 120) }); sock.destroy(); return; }
    log({ kind: "http", method: "UPGRADE", host: u.hostname, port: Number(u.port) || 80, path: u.pathname, ua: req.headers["user-agent"] || "" });
    sock.destroy();
  });

  server.on("connect", (req, sock, head) => {
    track(sock);
    const i = req.url.lastIndexOf(":");
    const host = req.url.slice(0, i).replace(/^\[|\]$/g, "");
    const port = Number(req.url.slice(i + 1)) || 443;
    // الشاهد: يُردّ محلّيًّا ولا يُمرَّر، ويبقى مقبسُه مفتوحًا كي تراه عيّنةُ المراقب.
    if (host === CANARY_HOST) {
      log({ kind: "canary", host, port, ua: req.headers["user-agent"] || "" });
      sock.write("HTTP/1.1 200 Connection Established\r\n\r\n");
      sock.on("error", () => {});
      // مفتوحٌ ضعفَ أطول دورةٍ مقبولةٍ للمراقب، فتراه عيّنةٌ واحدةٌ على الأقلّ.
      setTimeout(() => sock.destroy(), 2 * MAX_CYCLE_MS);
      return;
    }
    log({ kind: "connect", host, port, ua: req.headers["user-agent"] || "" });
    const up = net.connect(port, host, () => {
      sock.write("HTTP/1.1 200 Connection Established\r\n\r\n");
      if (head && head.length) up.write(head);
      up.pipe(sock); sock.pipe(up);
    });
    track(up);
    up.on("error", (e) => { log({ kind: "error", host, err: e.code }); sock.destroy(); });
    sock.on("error", () => up.destroy());
  });

  return new Promise((resolve, reject) => {
    server.once("error", reject);
    server.listen(0, "127.0.0.1", () => resolve({
      port: server.address().port,
      events,
      close: () => new Promise(r => { for (const s of sockets) s.destroy(); server.close(() => r()); }),
    }));
  });
}
