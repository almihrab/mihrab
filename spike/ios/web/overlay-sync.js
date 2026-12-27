// المعاينة وصفحات الإضافات طبقة فوق المحرر، يضعها VS Code في مكانها بخاصية CSS anchor. سفاري قبل 26 لا يعرفها، و26 لا يطبقها أحيانًا.
// هنا نقيس المكان ونكتبه بالبكسل عند كل إطار، ما دامت الطبقة ظاهرة، ولا نكتب شيئًا إن كانت في مكانها.
// المنطق من microsoft/vscode#340752 (رخصة MIT) ومعه إصلاحان: محرر مخفي، والعرض في الواجهة اليمينية. هذه صورة للتجربة، والنسخة الدائمة رقعة في المصدر.
globalThis.__mihrabOverlay = (() => {
  const live = new Map(), sum = { frames: 0, ms: 0, writes: 0 }, off = v => isNaN(parseFloat(v));
  const near = (a, b, d) => Math.abs(a.left - b.left) < d && Math.abs(a.top - b.top) < d && Math.abs(a.width - b.width) < d && Math.abs(a.height - b.height) < d;
  const sync = (el, anchor) => {
    if (!el.isConnected || !anchor?.isConnected || !el.getClientRects().length) return;
    const s = el.style;
    // المحرر مخفي: نبعد الصفحة إلى أعلى بحجمها. لو صغرناها إلى صفر لضاع موضع التمرير
    if (!anchor.getClientRects().length) { if (s.top !== '-50000px') { s.top = '-50000px'; sum.writes++; } return; }
    let c = getComputedStyle(el);
    if (off(c.top) || off(c.left)) { s.top = s.left = '0px'; c = getComputedStyle(el); }
    if (off(c.width) || off(c.height)) { s.width = s.height = '0px'; c = getComputedStyle(el); }
    const a = anchor.getBoundingClientRect(), e = el.getBoundingClientRect(); if (near(a, e, 0.5)) return;
    // c حي: نقرأ الأربعة قبل أول كتابة، وإلا تغير العرض التلقائي في الواجهة اليمينية حين يكتب الموضع
    const to = ['left', 'top', 'width', 'height'].map(k => [k, parseFloat(c[k]) + a[k] - e[k] + 'px']); for (const [k, v] of to) s[k] = v; sum.writes++;
  };
  const visible = o => o.content.style.visibility !== 'hidden';
  const run = o => { const l = live.get(o); if (!l || l.frame || !visible(o)) return;
    l.frame = requestAnimationFrame(() => { l.frame = 0; if (!live.has(o) || !visible(o)) return; const t = performance.now();
      if (o._clippingAnchor) sync(o._root, o._clippingAnchor.element); if (o._currentAnchor) sync(o.content, o._currentAnchor.element);
      sum.frames++; sum.ms += performance.now() - t; run(o); }); };
  // قياس للتجربة وحدها: هل كل طبقة ظاهرة فوق مكانها؟ مرتان متتاليتان خارج المكان فشل
  let misses = 0, last = '';
  setInterval(() => { const r = x => { const b = x.getBoundingClientRect(); return [b.left, b.top, b.width, b.height].map(Math.round).join(); };
    const shown = [...live.keys()].filter(o => visible(o) && o._currentAnchor?.element.getClientRects().length); if (!shown.length) { misses = 0; return; }
    const bad = shown.find(o => !near(o.content.getBoundingClientRect(), o._currentAnchor.element.getBoundingClientRect(), 1));
    const now = bad ? `off ${r(bad.content)} anchor ${r(bad._currentAnchor.element)}` : 'on ' + shown.map(o => r(o.content)).join(' '); misses = bad ? misses + 1 : 0;
    if (now !== last || misses === 2) globalThis.__mihrabSay?.((misses === 2 ? 'FAIL ' : '') + `OVERLAY ${now} frames=${sum.frames} ms=${sum.ms.toFixed(1)} writes=${sum.writes}`); last = now; }, 500);
  return (o, gone) => { let l = live.get(o);
    if (gone) { if (l) { cancelAnimationFrame(l.frame); l.watch.disconnect(); live.delete(o); } return; }
    if (!l) { l = { frame: 0, watch: new MutationObserver(() => run(o)) }; l.watch.observe(o.content, { attributes: true, attributeFilter: ['style'] }); live.set(o, l); }
    run(o); };
})();
