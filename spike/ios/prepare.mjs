// يجهز شجرة الويب المنشورة لتعمل من عنوان mihrab-app. كل تبديل يجب أن يقع مرة واحدة، وإلا توقف.
import fs from "node:fs"; import path from "node:path";
const [tree, bootSource] = process.argv.slice(2), S = "mihrab-app";
const edit = (file, list) => { const p = path.join(tree, file); let s = fs.readFileSync(p, "utf8");
  for (const [re, to] of list) { const n = [...s.matchAll(new RegExp(re.source, "g"))].length; if (n !== 1) throw new Error(`${file}: ${re} found ${n}`); s = s.replace(re, to); }
  fs.writeFileSync(p, s); console.log("ok", file, list.length); };
const resource = [[/scheme:\w+\.https,(authority:`\$\{\w+\.scheme\}\+)/, `scheme:"${S}",$1`], [/`'self' https:\/\/\*\.\$\{/, `\`'self' ${S}://*.\${`]];
edit("out/vs/workbench/workbench.web.main.internal.js", [...resource,
  [/(\w+)\.scheme!==(\w+)\.http&&\1\.scheme!==\2\.https&&\1\.scheme!==\2\.data/, `$1.scheme!=="${S}"&&$&`],
  [/(this\._register\(this\._fileService\.registerProvider\()(\w+)\.http,(\w+)\)\)/, `$1"${S}",$3)),$&`],
  [/this\._options\.disableServiceWorker&&\(/, "!0&&("],
  // الحالة تحفظ دوريًا ولو لم تكن الصفحة في التركيز، وعند الخلفية بطلب من التطبيق
  [/shouldFlushWhenIdle\(\)\{return \w+\(\)\.document\.hasFocus\(\)&&!this\.hasPendingUpdate\}/, "shouldFlushWhenIdle(){return globalThis.__mihrabFlush??=()=>this.flush(1),!this.hasPendingUpdate}"],
  // الجسر الأصلي يسأل الورشة عن جذور الـwebview صاحب الطلب، والورشة مصدرها الوحيد
  [/(Webview already registered"\);)(this\._webviews\.set\((\w+),(\w+)\))/, `$1(globalThis.__mihrabWebviews??=new Map).set($3,$4),$2`],
  [/this\._webviews\.delete\((\w+)\)(?=\}\)\)\}onDidClickLink)/, `globalThis.__mihrabWebviews.delete($1),$&`]]);
// معرف الـwebview عشوائي ولا يعرفه غيره، فيدخل في عنوان كل ملف من المجلد
edit("out/vs/workbench/api/worker/extensionHostWorkerMain.js", [...resource,
  [/asWebviewUri\((\w+)\)\{return (this\.#\w+=!0),(\w+\(\1,this\.#\w+\))\}/, `asWebviewUri($1){$2;let mihrabUri=$3;return $1.scheme==="mihrab-file"?mihrabUri.with({authority:this.#e+"."+mihrabUri.authority}):mihrabUri}`],
  // تأكيد فقط: #e هو أول حقل في المنشئ، أي المعرف
  [/this\.#e=(\w+),this\.#t=\w+,this\.#a=\w+,this\.#o=\w+,this\.#s=\w+,this\.#r=\w+/, "$&"]]);
// مضيف الإضافات في أصل وحده: لا يصل إلى مخازن الورشة. الشيفرة تأتيه من أصل الورشة
edit("out/vs/workbench/services/extensions/worker/webWorkerExtensionHostIframe.html", [
  [/(script-src 'self' [^;]*) blob:;/, `$1 blob: ${S}://app;`], [/connect-src 'self'/, `$& ${S}:`]]);
fs.copyFileSync(bootSource, path.join(tree, "boot.js"));
edit("boot.js", [
  [/const product = globalThis\._MIHRAB_PRODUCT;/, `$&
const native = m => globalThis.webkit.messageHandlers.mihrabNative.postMessage(m);
const info = await native({ op: 'info' });
const say = t => native({ op: 'log', text: String(t).slice(0, 600) });
say('origin ' + window.origin + ' secure=' + isSecureContext + ' idb=' + !!globalThis.indexedDB);
for (const k of ['error', 'warn', 'info', 'log']) { const old = console[k].bind(console); console[k] = (...a) => { old(...a); const t = a.map(x => x?.stack ? x.message + ' ' + x.stack : typeof x === 'object' ? JSON.stringify(x) : x).join(' '); if (k === 'error' || /responsive|same-origin iframe/i.test(t)) say('console.' + k + ' ' + t); }; }
addEventListener('error', e => say('error ' + e.message + ' ' + (e.filename || ''))); addEventListener('unhandledrejection', e => say('rejection ' + (e.reason?.message || e.reason) + ' ' + (e.reason?.stack || '')));
if (info.stage && info.stage !== 'store') fetch('https://mihrab.dev/favicon.ico', { mode: 'no-cors' }).then(() => say('FAIL offline: request left the app'), () => say('PASS offline'));
// الجسر من إطار في أصل الورشة نفسه: يجب أن يرفضه شرط الإطار الرئيسي وحده
if (info.stage === 'files' || info.stage === 'picker') setTimeout(() => { const f = document.createElement('iframe'); f.hidden = true; f.src = '/manifest.json'; f.onload = async () => { try { await f.contentWindow.webkit.messageHandlers.mihrabNative.postMessage({ op: 'info' }); say('FAIL framed bridge answered'); } catch (e) { say('PASS framed bridge | ' + (e?.message || e)); } f.remove(); }; document.body.append(f); }, 6000);
setTimeout(async () => { try { say('workbench databases ' + (await indexedDB.databases()).map(d => d.name).sort().join()); } catch (e) { say('workbench databases ? ' + e?.message); } }, 9000);
if (info.stage === 'typing') { // تجربة: اللمسة الأولى كما هي، والثانية ترفع التركيز عند رفع الإصبع، والثالثة عند وضعه
  let n = 0; const name = () => { const e = document.activeElement; return e?.tagName + '.' + String(e?.className).slice(0, 40); };
  const inEditor = e => e.target instanceof Element && e.target.closest('.monaco-editor');
  addEventListener('touchstart', e => { if (!inEditor(e)) return; n++; say('tap ' + n + ' on ' + e.target.className + ' focus=' + name() + ' height=' + innerHeight); if (n === 3) document.activeElement?.blur(); }, true);
  addEventListener('touchend', e => { if (!inEditor(e)) return; if (n === 2) document.activeElement?.blur(); const k = n; setTimeout(() => say('after tap ' + k + ' focus=' + name() + ' height=' + innerHeight), 1500); }, true);
}
globalThis.__mihrabSave = () => { const t = Date.now(); say('saving state, focus=' + document.hasFocus()); Promise.resolve(globalThis.__mihrabFlush?.()).then(() => say('state saved in ' + (Date.now() - t) + ' ms'), e => say('FAIL state save ' + e?.message)); };
if (info.stage === 'store') { const t = setInterval(() => { const b = document.querySelector('.monaco-dialog-box .monaco-button'); if (b && /الوثوق/.test(b.textContent)) { clearInterval(t); say('trust dialog: ' + b.textContent); b.click(); } }, 500); }
const filesPort = new MessageChannel(), testPort = new MessageChannel();
const FILE_OPS = ['stat', 'list', 'read', 'write', 'mkdir', 'delete', 'rename', 'pick'];
filesPort.port1.onmessage = async ({ data: { id, op, ...a } }) => { if (!FILE_OPS.includes(op)) return; try { filesPort.port1.postMessage({ id, ok: true, value: await native({ ...a, op }) }); } catch (e) { filesPort.port1.postMessage({ id, ok: false, value: e?.message || String(e) }); } };
testPort.port1.onmessage = ({ data }) => { if (data.op === 'log') say(data.text); if (data.op === 'stage') testPort.port1.postMessage({ stage: info.stage }); };
const builtin = n => ({ scheme: '${S}', authority: 'app', path: '/extensions/' + n });
new MutationObserver((_, o) => { const e = document.querySelector('.monaco-workbench .part.editor'); if (e?.offsetWidth) { o.disconnect(); requestAnimationFrame(() => say('WORKBENCH ' + Math.round(Date.now() - info.launched) + ' ms dir=' + getComputedStyle(document.querySelector('.monaco-workbench')).direction)); } }).observe(document, { childList: true, subtree: true });
if (info.folder) new MutationObserver((_, o) => { if (document.querySelector('.explorer-folders-view .monaco-list-row')) { o.disconnect(); say('FILES ' + Math.round(Date.now() - info.launched) + ' ms'); } }).observe(document, { childList: true, subtree: true });`],
  [/webviewEndpoint: '[^']*'/, `messagePorts: new Map([['mihrab.mihrab-ios', filesPort.port2], ['mihrab.mihrab-spike-test', testPort.port2]]),
    additionalBuiltinExtensions: [builtin('mihrab-ios'), builtin('mihrab-spike-test')],
    webviewEndpoint: '${S}://{{uuid}}.webview/out/vs/workbench/contrib/webview/browser/pre/'`],
  [/workspace: undefined,/, "workspace: info.folder ? { folderUri: URI.from({ scheme: 'mihrab-file', authority: info.folder.id, path: '/' + info.folder.name }) } : undefined,"],
  [/const \{ create \} = await import/, 'const { create, URI } = await import'],
  [/async open\(\) \{ return false; \}/, "async open(w) { if (w?.folderUri?.scheme !== 'mihrab-file') return false; try { await native({ op: 'open', folder: w.folderUri.authority }); } catch { return false; } setTimeout(() => location.reload(), 100); return true; }"],
  [/label: '\$\(globe\) محراب في المتصفّح'/, "label: '$(device-mobile) محراب على آيفون'"],
  [/\n\s+capabilityNotice\(\);/, ""]]);
edit("product.web.js", [[/"itemUrl": "https:\/\/open-vsx\.org\/vscode\/item",/, `$&\n    "resourceUrlTemplate": "https://open-vsx.org/vscode/unpkg/{publisher}/{name}/{version}/{path}",`],
  [/"quality": "stable",/, `$&\n  "webEndpointUrlTemplate": "${S}://{{uuid}}.host",\n  "extensionEnabledApiProposals": { "mihrab.mihrab-ios": ["ipc"], "mihrab.mihrab-spike-test": ["ipc"] },`]]);
for (const e of ["mihrab-ios", "mihrab-spike-test"]) fs.cpSync(path.join(import.meta.dirname, "web", e), path.join(tree, "extensions", e), { recursive: true }), fs.writeFileSync(path.join(tree, "extensions", e, "package.nls.json"), "{}");
for (const f of ["out/vs/sessions"]) fs.rmSync(path.join(tree, f), { recursive: true, force: true });
