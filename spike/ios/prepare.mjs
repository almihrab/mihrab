// يجهز شجرة الويب المنشورة لتعمل من عنوان mihrab-app. كل تبديل يجب أن يقع مرة واحدة، وإلا توقف.
import fs from "node:fs"; import path from "node:path"; import { execFileSync } from "node:child_process";
const [tree, bootSource] = process.argv.slice(2), S = "mihrab-app";
const edit = (file, list) => { const p = path.join(tree, file); let s = fs.readFileSync(p, "utf8");
  for (const [re, to] of list) { const n = [...s.matchAll(new RegExp(re.source, "g"))].length; if (n !== 1) throw new Error(`${file}: ${re} found ${n}`); s = s.replace(re, to); }
  fs.writeFileSync(p, s); console.log("ok", file, list.length); };
const resource = [[/scheme:\w+\.https,(authority:`\$\{\w+\.scheme\}\+)/, `scheme:"${S}",$1`], [/`'self' https:\/\/\*\.\$\{/, `\`'self' ${S}://*.\${`]];
const refuse = e => `if(/^mihrab\\.mihrab-|%/i.test(${e}.identifier.id))throw new Error("لا يمكن تثبيت هذه الإضافة: معرفها محجوز لإضافة مدمجة في محراب.");`;
const main = "out/vs/workbench/workbench.web.main.internal.js";
const storage = [...fs.readFileSync(path.join(tree, main), "utf8").matchAll(/([\w$]+)=[\w$]+\("storageService"\)/g)]; if (storage.length !== 1) throw new Error("storage service found " + storage.length);
edit(main, [...resource,
  [/(\w+)\.scheme!==(\w+)\.http&&\1\.scheme!==\2\.https&&\1\.scheme!==\2\.data/, `$1.scheme!=="${S}"&&$&`],
  [/(this\._register\(this\._fileService\.registerProvider\()(\w+)\.http,(\w+)\)\)/, `$1"${S}",$3)),$&`],
  [/this\._options\.disableServiceWorker&&\(/, "!0&&("],
  // أمر يحفظ الحالة الآن، يناديه التطبيق عند الخلفية. والحفظ الدوري كما هو في المنبع
  [/([\w$]+)\.registerCommand\("workbench\.experimental\.requestUsbDevice"/, `$1.registerCommand("_workbench.flushStorage",e=>e.get(${storage[0][1]}).flush(1)),$&`],
  // الجسر الأصلي يسأل الورشة عن جذور الـwebview صاحب الطلب، والورشة مصدرها الوحيد
  [/(Webview already registered"\);)(this\._webviews\.set\((\w+),(\w+)\))/, `$1(globalThis.__mihrabWebviews??=new Map).set($3,$4),$2`],
  // مخازن الإضافات الثلاثة (المثبت، وتحديث المدمجة، وتحديث إضافات المضيف) تُقرأ من دالة واحدة. لا نقرأ منها معرفًا محجوزًا،
  // وإلا أخذت إضافة من المتجر مكان إضافة محراب، ومعها جسر الملفات الذي يعطى بالمعرف (T451)
  [/(if\(!(\w+)\.location\|\|!\2\.identifier\|\|!\2\.version)(\)\{this\.logService\.info\("Ignoring invalid extension while scanning")/, "$1||/^mihrab\\.mihrab-|%/i.test($2.identifier.id)$3"],
  // و% معها: الناشر والاسم قد يأتيان من ملف الترجمة (%key%)، فيصير المعرف محجوزًا بعد الفحص
  // والتثبيت نفسه يُرفض قبل أن يُكتب، من المتجر ومن عنوان: الإضافة المثبتة تصل إلى الجلسة الجارية مباشرة، بلا مرور بالمخازن
  [/async addWebExtension\((\w+),\w+\)\{(?=let \w+=!!\(await this\.scanSystemExtensions\(\))/, `$&${refuse("$1")}`],
  [/(async addExtension\(\w+,\w+,\w+\)\{let (\w+)=await this\.toWebExtension\([^()]*\)),(?=\w+=await this\.toScannedExtension\(\2,!1\);)/, `$1;${refuse("$2")}let `],
  // الرابط الخارجي يُعرض أولًا على المضيف (externalURLOpener في خيارات create)، وما لا يأخذه يمضي كما في المنبع (T453)
  [/setDefaultExternalOpener\(\{openExternal:async (\w+)=>\{/, "$&if(await this.browserEnvironmentService.options?.externalURLOpener?.openExternal($1))return!0;"],
  // مكان المعاينة بالحساب لا بخاصية CSS anchor وحدها (T662)
  [/(this\._updateClipping\(\w+\?\.clippingContainer\),this\._updateZIndex\(\w+\))\}/, "$1,globalThis.__mihrabOverlay(this)}"],
  [/(dispose\(\)\{)(this\.root\.remove\(\)\}get root\(\)\{return this\._root\}setAnchorElement)/, "$1globalThis.__mihrabOverlay(this,!0),$2"],
  [/this\._webviews\.delete\((\w+)\)(?=\}\)\)\}onDidClickLink)/, `globalThis.__mihrabWebviews.delete($1),$&`]]);
// معرف الـwebview عشوائي ولا يعرفه غيره، فيدخل في عنوان كل مورد يطلبه، كما في الرقعة 066. ولا يضاف إلى روابط الويب
edit("out/vs/workbench/api/worker/extensionHostWorkerMain.js", [...resource,
  [/asWebviewUri\((\w+)\)\{return (this\.#\w+=!0),(\w+\(\1,this\.#\w+\))\}/, `asWebviewUri($1){$2;let mihrabUri=$3;return mihrabUri.scheme==="${S}"?mihrabUri.with({authority:this.#e+"."+mihrabUri.authority}):mihrabUri}`],
  // تأكيد فقط: #e هو أول حقل في المنشئ، أي المعرف
  [/this\.#e=(\w+),this\.#t=\w+,this\.#a=\w+,this\.#o=\w+,this\.#s=\w+,this\.#r=\w+/, "$&"]]);
// مضيف الإضافات في أصل وحده: لا يصل إلى مخازن الورشة. الشيفرة تأتيه من أصل الورشة
edit("out/vs/workbench/services/extensions/worker/webWorkerExtensionHostIframe.html", [
  [/(script-src 'self' [^;]*) blob:;/, `$1 blob: ${S}://app;`], [/connect-src 'self'/, `$& ${S}:`]]);
// سياسة أمان النافذة: هي سياسة المحرر المنشور نفسها، بعناوين التطبيق. يرسلها Main.swift مع index.html وحده
{ const lib = path.join(import.meta.dirname, "../../build/lib"), py = process.platform === "win32" ? "python" : "python3";
  const live = execFileSync(py, ["-X", "utf8", "-c", "import app_host; print(app_host.CSP)"], { cwd: lib, encoding: "utf8" }).trim();
  const app = live.replaceAll("'self'", `'self' ${S}://app`).replace(/(frame-src [^;]*?) https:[^;]*/, `$1 ${S}://*.webview ${S}://*.host`);
  if (!/^default-src 'none'; /.test(app) || !app.includes(`${S}://*.webview`) || /unsafe-inline/.test(app.match(/script-src[^;]*/)[0])) throw new Error("csp: " + app);
  fs.writeFileSync(path.join(tree, "csp.txt"), app); console.log("ok csp.txt"); }
// حقل خطه أصغر من 16 يجعل النظام يكبر الصفحة كلها عند الكتابة فيه، فتخرج أطرافها عن الشاشة. للمحرر تكبيره الخاص
edit("index.html", [[/content="width=device-width, initial-scale=1\.0"/, 'content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no"']]);
fs.copyFileSync(bootSource, path.join(tree, "boot.js"));
edit("boot.js", [
  [/const product = globalThis\._MIHRAB_PRODUCT;/, `$&
const native = m => globalThis.webkit.messageHandlers.mihrabNative.postMessage(m);
const info = await native({ op: 'info' });
const say = t => native({ op: 'log', text: String(t).slice(0, 600) });
globalThis.__mihrabSay = say;
const externalURLOpener = { openExternal: url => /^(https?|mihrab):/i.test(url) ? native({ op: 'external', url }).catch(() => false) : false };
// التنزيل نقرة على رابط download، والنافذة لا تنزل. عنوان blob يُلغى قبل أن تُقرأ محتوياته، فنمسك الملف من لحظة إنشاء العنوان إلى إلغائه.
// وما ليس blob ملف أكبر مما تقرؤه الورشة: التطبيق يخبر المستخدم
{ const blobs = new Map(), make = URL.createObjectURL, drop = URL.revokeObjectURL;
  URL.createObjectURL = b => { const u = make.call(URL, b); if (b instanceof Blob) blobs.set(u, b); return u; }; URL.revokeObjectURL = u => { blobs.delete(u); drop.call(URL, u); };
  const send = (name, data) => native({ op: 'export', name, data }).catch(e => say('FAIL export ' + e));
  addEventListener('click', e => { const a = e.target; if (!(a instanceof HTMLAnchorElement) || !a.hasAttribute('download')) return; e.preventDefault();
    const name = a.download, b = blobs.get(a.href); if (!b) return void send(name); const r = new FileReader(); r.onload = () => send(name, r.result.slice(r.result.indexOf(',') + 1)); r.onerror = () => send(name); r.readAsDataURL(b); }, true); }
${fs.readFileSync(path.join(import.meta.dirname, "web", "overlay-sync.js"), "utf8")}
say('origin ' + window.origin + ' secure=' + isSecureContext + ' idb=' + !!globalThis.indexedDB);
for (const k of ['error', 'warn', 'info', 'log']) { const old = console[k].bind(console); console[k] = (...a) => { old(...a); const t = a.map(x => x?.stack ? x.message + ' ' + x.stack : typeof x === 'object' ? JSON.stringify(x) : x).join(' '); if (k === 'error' || /responsive|same-origin iframe/i.test(t)) say('console.' + k + ' ' + t); }; }
addEventListener('error', e => say('error ' + e.message + ' ' + (e.filename || ''))); addEventListener('unhandledrejection', e => say('rejection ' + (e.reason?.message || e.reason) + ' ' + (e.reason?.stack || '')));
if (info.stage && info.stage !== 'store') fetch('https://mihrab.dev/favicon.ico', { mode: 'no-cors' }).then(() => say('FAIL offline: request left the app'), () => say('PASS offline'));
// سياسة الأمان تعمل: سكربت داخل الصفحة لا يعمل، وصفحة أخرى من الحزمة لا تفتح في أصل الورشة. وأي منع آخر يعني أن السياسة تعطل محراب
if (info.stage) { let own = 1; addEventListener('securitypolicyviolation', e => { if (e.blockedURI === 'inline' && own-- > 0) return; say('FAIL csp blocked ' + e.effectiveDirective + ' ' + e.blockedURI + ' ' + (e.sourceFile || '') + ':' + e.lineNumber); });
  const s = document.createElement('script'); s.textContent = 'globalThis.__cspRan = true'; document.head.append(s); s.remove(); say((globalThis.__cspRan ? 'FAIL' : 'PASS') + ' inline script refused');
  fetch('/out/vs/workbench/contrib/webview/browser/pre/index.html').then(r => say((r.ok ? 'FAIL' : 'PASS') + ' other pages not served ' + r.status));
  fetch('/out/vs/workbench/contrib/webview/browser/pre/index.html/').then(r => { say((r.ok ? 'FAIL' : 'PASS') + ' no page with a slash at its end ' + r.status); }); }
if (info.stage) { let t; for (const k of ['resize', 'scroll']) visualViewport.addEventListener(k, () => { clearTimeout(t); t = setTimeout(() => say('zoom ' + (document.documentElement.clientWidth / innerWidth).toFixed(2) + ' window=' + document.querySelector('.monaco-workbench')?.offsetWidth + ' of ' + document.documentElement.clientWidth), 400); }); }
if (info.stage) addEventListener('focusin', e => { if (e.target.closest?.('.quick-input-box')) setTimeout(() => { const z = visualViewport.scale; say((z < 1.01 ? 'PASS' : 'FAIL') + ' page not zoomed by a small field | ' + z.toFixed(2) + ' keyboard=' + globalThis.__mihrabKeyboard); }, 1500); });
// الجسر من إطار في أصل الورشة نفسه: يجب أن يرفضه شرط الإطار الرئيسي وحده
if (info.stage === 'files' || info.stage === 'picker') setTimeout(() => { const f = document.createElement('iframe'); f.hidden = true; f.src = '/manifest.json'; f.onload = async () => { try { await f.contentWindow.webkit.messageHandlers.mihrabNative.postMessage({ op: 'info' }); say('FAIL framed bridge answered'); } catch (e) { say('PASS framed bridge | ' + (e?.message || e)); } f.remove(); }; document.body.append(f); }, 6000);
// هل توقفت الصفحة نفسها والتطبيق يعمل؟ نظير «device paused» في التطبيق. للفحص وحده
if (info.stage) { let last = performance.now(); setInterval(() => { const now = performance.now(), gap = Math.round(now - last); last = now; if (gap > 2000) say('page paused ' + gap + ' ms hidden=' + document.hidden); }, 250); }
setTimeout(async () => { try { say('workbench databases ' + (await indexedDB.databases()).map(d => d.name).sort().join()); } catch (e) { say('workbench databases ? ' + e?.message); } }, 9000);
// الورشة تركز على المحرر بلا لمس، فلا يظهر النظام اللوحة، واللمس بعدها لا يغير التركيز فلا تظهر أيضًا.
// نرفع التركيز عند نقرة على المحرر واللوحة غائبة، والورشة تعيده داخل اللمسة نفسها فتظهر.
// ولا نرفعه عند لمس شريط التمرير. والتطبيق هو الذي يقول هل اللوحة ظاهرة.
{ let at; const where = e => [e.changedTouches[0].clientX, e.changedTouches[0].clientY, e.timeStamp];
  addEventListener('touchstart', e => { at = e.touches.length === 1 ? where(e) : undefined; if (info.stage) say('touch ' + e.changedTouches[0].clientX.toFixed() + ',' + e.changedTouches[0].clientY.toFixed()); }, { capture: true, passive: true });
  if (info.stage) addEventListener('touchcancel', () => say('touch cancelled'), { capture: true, passive: true });
  addEventListener('touchend', e => {
    const editor = e.target instanceof Element && !e.target.closest('.scrollbar, .minimap') && e.target.closest('.monaco-editor'), focus = document.activeElement, b = at && where(e);
    const tap = b && Math.hypot(b[0] - at[0], b[1] - at[1]) < 10 && b[2] - at[2] < 500, shown = globalThis.__mihrabKeyboard === true;
    if (editor && tap && !shown && focus !== document.body && editor.contains(focus)) { focus.blur(); say('editor tap: focus renewed for the keyboard'); }
    else if (info.stage && e.target.closest?.('.monaco-workbench')) say('touch left alone: editor=' + !!editor + ' tap=' + tap + ' ' + (b ? Math.round(b[2] - at[2]) + 'ms' : 'no start') + ' keyboard=' + shown + ' focus=' + (focus?.className || focus?.tagName) + ' on=' + String(e.target.className).slice(0, 80));
  }, { capture: true, passive: true }); }
// إصبعان: التطبيق يكبر النافذة (PinchZoom). والورشة لا ترى الحركة ولا رفع الأصابع، حتى تبدأ لمسة بإصبع واحد، وإلا عدتها تمريرًا أو ضغطة مطولة وفتحت قائمة
{ let two = false; for (const k of ['touchstart', 'touchmove', 'touchend', 'touchcancel']) addEventListener(k, e => { two = e.touches.length > 1 || two && !(k === 'touchstart' && e.touches.length === 1); if (two) { e.stopImmediatePropagation(); if (e.cancelable) e.preventDefault(); } }, { capture: true, passive: false }); }
// الورشة على iOS تأخذ حجمها من الجزء الظاهر، فتنكمش كلما كبر المستخدم الصفحة. نعطيها حجم النافذة كله، ولا نخبرها بتغير لم يغيره
{ const v = visualViewport, root = document.documentElement, size = () => root.clientWidth + 'x' + root.clientHeight;
  for (const [k, from] of [['width', 'clientWidth'], ['height', 'clientHeight']]) Object.defineProperty(v, k, { configurable: true, get: () => root[from] });
  let last = size(); v.addEventListener('resize', e => { const now = size(); if (now === last) e.stopImmediatePropagation(); last = now; }); }
globalThis.__mihrabSave = () => { const t = Date.now(); say('saving state, focus=' + document.hasFocus()); Promise.resolve(globalThis.__mihrabCommands?.executeCommand('_workbench.flushStorage')).then(() => say('state saved in ' + (Date.now() - t) + ' ms'), e => say('FAIL state save ' + e?.message)); };
if (info.stage === 'store') { const t = setInterval(() => { const b = document.querySelector('.monaco-dialog-box .monaco-button'); if (b && /الوثوق/.test(b.textContent)) { clearInterval(t); say('trust dialog: ' + b.textContent); b.click(); } }, 500); }
const filesPort = new MessageChannel(), testPort = new MessageChannel();
const FILE_OPS = ['stat', 'list', 'read', 'write', 'mkdir', 'delete', 'rename', 'pick'];
filesPort.port1.onmessage = async ({ data: { id, op, ...a } }) => { if (!FILE_OPS.includes(op)) return; try { filesPort.port1.postMessage({ id, ok: true, value: await native({ ...a, op }) }); } catch (e) { filesPort.port1.postMessage({ id, ok: false, value: e?.message || String(e) }); } };
testPort.port1.onmessage = ({ data }) => { if (data.op === 'log') { say(data.text); if (data.text === 'DONE links') location.href = 'https://example.com/leave'; } if (data.op === 'stage') testPort.port1.postMessage({ stage: info.stage }); };
const builtin = n => ({ scheme: '${S}', authority: 'app', path: '/extensions/' + n });
new MutationObserver((_, o) => { const e = document.querySelector('.monaco-workbench .part.editor'); if (e?.offsetWidth) { o.disconnect(); requestAnimationFrame(() => say('WORKBENCH ' + Math.round(Date.now() - info.launched) + ' ms dir=' + getComputedStyle(document.querySelector('.monaco-workbench')).direction)); } }).observe(document, { childList: true, subtree: true });
if (info.folder) new MutationObserver((_, o) => { if (document.querySelector('.explorer-folders-view .monaco-list-row')) { o.disconnect(); say('FILES ' + Math.round(Date.now() - info.launched) + ' ms'); } }).observe(document, { childList: true, subtree: true });`],
  [/webviewEndpoint: '[^']*'/, `messagePorts: new Map([['mihrab.mihrab-ios', filesPort.port2], ['mihrab.mihrab-spike-test', testPort.port2]]),
    additionalBuiltinExtensions: [builtin('mihrab-ios'), builtin('mihrab-spike-test')],
    webviewEndpoint: '${S}://{{uuid}}.webview/out/vs/workbench/contrib/webview/browser/pre/'`],
  [/workspace: undefined,/, "workspace: info.folder ? { folderUri: URI.from({ scheme: 'mihrab-file', authority: info.folder.id, path: '/' + info.folder.name }) } : undefined,"],
  [/const \{ create \} = await import/, 'const { create, URI, commands } = await import'],
  [/\n( +)create\(document\.body, \{/, "\n$1globalThis.__mihrabCommands = commands;$&\n    externalURLOpener,"],
  [/async open\(\) \{ return false; \}/, "async open(w) { if (w?.folderUri?.scheme !== 'mihrab-file') return false; try { await native({ op: 'open', folder: w.folderUri.authority }); } catch { return false; } setTimeout(() => location.reload(), 100); return true; }"],
  [/label: '\$\(globe\) محراب في المتصفّح'/, "label: '$(device-mobile) محراب على آيفون'"],
  [/\n\s+capabilityNotice\(\);/, ""]]);
edit("product.web.js", [[/"itemUrl": "https:\/\/open-vsx\.org\/vscode\/item",/, `$&\n    "resourceUrlTemplate": "https://open-vsx.org/vscode/unpkg/{publisher}/{name}/{version}/{path}",`],
  [/"quality": "stable",/, `$&\n  "webEndpointUrlTemplate": "${S}://{{uuid}}.host",\n  "extensionEnabledApiProposals": { "mihrab.mihrab-ios": ["ipc"], "mihrab.mihrab-spike-test": ["ipc"] },`]]);
for (const e of ["mihrab-ios", "mihrab-spike-test"]) fs.cpSync(path.join(import.meta.dirname, "web", e), path.join(tree, "extensions", e), { recursive: true }), fs.writeFileSync(path.join(tree, "extensions", e, "package.nls.json"), "{}");
for (const f of ["out/vs/sessions"]) fs.rmSync(path.join(tree, f), { recursive: true, force: true });
