// قياسُ T169: رسالةُ انهيار الصفحة — node crash.mjs <الاسم> <المنفذ> <crash|kill> <ud>
// يُسقط الصفحةَ (‏Page.crash، أو قتلُ عمليّتها)، ويقرأ المربّعَ (UI Automation وAX) ويلتقطه، ثمّ ينقر «إعادة فتح».
import { spawn, spawnSync } from "node:child_process";
import { writeFileSync, mkdirSync } from "node:fs";
import { CDP, sleep, listTargets } from "../../tests/runtime/harness.mjs";
const [name, port, how, ud, exe, file] = process.argv.slice(2);
const mac = process.platform === "darwin";
mkdirSync("out", { recursive: true });
const sh = (c, a, input) => { const r = spawnSync(c, a, { encoding: "utf8", timeout: 90000, input }); return ((r.stdout || "") + (r.stderr || "")).trim(); };
let n = 0;
const ps = (code) => { const f = `out/.${name}-${n++}.ps1`; writeFileSync(f, "\ufeff[Console]::OutputEncoding=[Text.Encoding]::UTF8\n" + code); return sh("powershell", ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File", f]); };
const out = { name, how };
const save = () => writeFileSync(`out/${name}.json`, JSON.stringify(out, null, 1));
const wb = async (s) => { for (let i = 0; i < s; i++) { try { const c = await CDP.attach(+port); if (await c.evaluate("!!document.querySelector('.monaco-workbench .part.titlebar')")) return c; } catch { /* */ } await sleep(1000); } return null; };
const main = await wb(120); if (!main) { out.fail = "no workbench"; save(); console.log(`BAD ${name} no workbench`); process.exit(0); }
await sleep(6000);
if (file) { const env = { ...process.env }; delete env.ELECTRON_RUN_AS_NODE; spawn(exe, ["--user-data-dir=" + ud, "--reuse-window", file], { stdio: "ignore", detached: true, env }).unref(); await sleep(7000); }
const TABS = "[...document.querySelectorAll('.tabs-container .tab')].map(t=>t.getAttribute('data-resource-name')||t.innerText)";
out.titleBefore = await main.evaluate("document.title"); out.tabsBefore = await main.evaluate(TABS);
await sleep(+(process.env.WAIT || 0) * 1000);
out.pages = (await listTargets(+port)).filter((t) => t.type === "page").length;
if (how === "crash") main.cmd("Page.crash").catch(() => {});
else if (mac) out.kill = sh("bash", ["-c", `pgrep -f -- '--type=renderer.*${ud}' | tee /dev/stderr | xargs kill -9`]);
else out.kill = ps(`Get-CimInstance Win32_Process -Filter "Name='Mihrab.exe'" | ? { $_.CommandLine -like '*--type=renderer*' } | % { "$($_.ProcessId)"; taskkill /F /PID $_.ProcessId }`);
await sleep(5000);
const HEAD = String.raw`Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes,System.Drawing
Add-Type 'using System;using System.Runtime.InteropServices;public class D{[DllImport("user32.dll")]public static extern bool SetProcessDPIAware();[DllImport("user32.dll")]public static extern bool SetCursorPos(int x,int y);[DllImport("user32.dll")]public static extern bool SetWindowPos(IntPtr h,IntPtr a,int x,int y,int w,int g,uint f);[DllImport("user32.dll")]public static extern void mouse_event(uint f,uint x,uint y,uint d,UIntPtr e);}'; [void][D]::SetProcessDPIAware()
$A=[System.Windows.Automation.AutomationElement]; $T=[System.Windows.Automation.Condition]::TrueCondition
$c=New-Object System.Windows.Automation.PropertyCondition($A::ClassNameProperty,'#32770')
$ws=@($A::RootElement.FindAll('Descendants',$c) | ? { (Get-Process -Id $_.Current.ProcessId -ErrorAction SilentlyContinue).ProcessName -eq 'Mihrab' })
foreach($w in $ws){ [void][D]::SetWindowPos([IntPtr]$w.Current.NativeWindowHandle,[IntPtr](-1),0,0,0,0,0x43) }; Start-Sleep -Milliseconds 400
`;
const READ_PS = HEAD + String.raw`foreach($w in $ws){ $r=$w.Current.BoundingRectangle; "W` + "`t" + String.raw`$($r.X),$($r.Y),$($r.Width),$($r.Height)` + "`t" + String.raw`$($w.Current.Name)"
 foreach($e in $w.FindAll('Descendants',$T)){ if($e.Current.Name){ $b=$e.Current.BoundingRectangle; "E` + "`t" + String.raw`$($e.Current.ControlType.ProgrammaticName)` + "`t" + String.raw`$($b.X),$($b.Y),$($b.Width),$($b.Height)` + "`t" + String.raw`$($e.Current.Name -replace '\r?\n',' ⏎ ')"; $tp=$null; if($e.TryGetCurrentPattern([System.Windows.Automation.TogglePattern]::Pattern,[ref]$tp)){ "C` + "`t" + String.raw`$($tp.Current.ToggleState)" } } } }`;
// JXA: كلُّ عناصر أوراق النوافذ ونوافذِ الحوار، نصًّا وموضعًا.
const JXA = (act) => `const se=Application("System Events");const o=[];
const T=(f)=>{try{return f()}catch(e){return null}};
const walk=(e,d,f)=>{f(e);if(d<8)for(const k of T(()=>e.uiElements())||[])walk(k,d+1,f)};
for(const p of se.applicationProcesses.whose({backgroundOnly:false})()){const pn=T(()=>p.name())||"";if(!/محراب|Mihrab|Electron/i.test(pn))continue;
 for(const w of T(()=>p.windows())||[]){const sheets=T(()=>w.sheets())||[];const roots=sheets.length?sheets:(T(()=>w.subrole())==="AXDialog"?[w]:[]);
  o.push(["P",pn,T(()=>w.name()),T(()=>w.subrole()),sheets.length].join("\\t"));
  for(const s of roots){o.push(["W",[...T(()=>s.position())||[],...T(()=>s.size())||[]].join(","),""].join("\\t"));
   let done=false;walk(s,0,(e)=>{const r=T(()=>e.role());const t=[T(()=>e.value()),T(()=>e.title()),T(()=>e.description())];
    if(${act}&&!done&&r==="AXButton"&&t.some(x=>/^(إعادة فتح|نافذة جديدة|Reopen|New Window)/.test(x||""))){e.click();done=true;o.push("clicked")}
    if(!${act})o.push(["E",r,[...T(()=>e.position())||[],...T(()=>e.size())||[]].join(","),t.filter(x=>x!==null&&x!=="").join("|").replace(/\\r?\\n/g," ⏎ ")].join("\\t"))})}}}
o.join("\\n")`;
const jxa = (act) => { const f = `out/.${name}-${n++}.js`; writeFileSync(f, JXA(act)); return sh("osascript", ["-l", "JavaScript", f]); };
const GONE = /توقّفت|انتهت|terminated/;
let raw = "";
for (let i = 0; i < 12 && !GONE.test(raw); i++) { raw = mac ? jxa(false) : ps(READ_PS); if (!GONE.test(raw)) await sleep(2000); }
out.raw = raw.split(/\r?\n/);
out.texts = out.raw.filter((l) => l.startsWith("E")).map((l) => l.split("\t")).filter((t) => t[3]).map((t) => ({ role: t[1], box: t[2], text: t[3] }));
out.codes = out.texts.filter((t) => /السبب|Reason/.test(t.text)).map((t) => [...t.text.slice(t.text.search(/السبب|Reason/))].map((c) => /[\u0600-\u06ff ]/.test(c) ? c : `<${c === "\u200e" ? "" : c + " "}U+${c.codePointAt(0).toString(16).toUpperCase().padStart(4, "0")}>`).join(""));
out.checkbox = out.raw.filter((l) => l.startsWith("C\t") || /CheckBox/.test(l));
if (mac) sh("screencapture", ["-x", `out/${name}-screen.png`]);
else out.shot = ps(`Add-Type -AssemblyName System.Windows.Forms,System.Drawing; $s=[Windows.Forms.Screen]::PrimaryScreen.Bounds; $b=New-Object Drawing.Bitmap $s.Width,$s.Height; [Drawing.Graphics]::FromImage($b).CopyFromScreen(0,0,0,0,$b.Size); $b.Save("$PWD/out/${name}-screen.png")`);
out.click = mac ? jxa(true) : ps(HEAD + String.raw`foreach($w in $ws){ foreach($e in $w.FindAll('Descendants',$T)){ if($e.Current.Name -match '^(إعادة فتح|نافذة جديدة|Reopen|New Window)' -and $e.Current.ControlType.ProgrammaticName -ne 'ControlType.Text'){ $b=$e.Current.BoundingRectangle; [void][D]::SetCursorPos([int]($b.X+$b.Width/2),[int]($b.Y+$b.Height/2)); Start-Sleep -Milliseconds 300; [D]::mouse_event(2,0,0,0,[UIntPtr]::Zero); [D]::mouse_event(4,0,0,0,[UIntPtr]::Zero); "clicked $($e.Current.Name)"; break } } }`);
await sleep(8000);
const again = await wb(40);
out.reopened = again ? await again.evaluate("({title:document.title,dir:document.querySelector('.monaco-workbench')?.getAttribute('dir')})") : null;
if (again) for (let i = 0; i < 15; i++) { out.tabsAfter = await again.evaluate(TABS); if (out.tabsAfter.length) break; await sleep(1000); }
out.dialogGone = !GONE.test(mac ? jxa(false) : ps(READ_PS));
save();
const all = out.texts.map((t) => t.text);
const title = all.find((t) => GONE.test(t)) || "", reason = all.find((t) => /السبب|Reason/.test(t)) || "";
const ok = title && !/السبب|Reason|'/.test(title) && /السبب: /.test(reason) && /‎-?\d+‎/.test(reason) && !/crashed|killed|abnormal|oom|exit/.test(reason) && out.reopened && out.dialogGone;
console.log(`${ok ? "OK " : "BAD"} ${name} title=${JSON.stringify(title)} reason=${JSON.stringify(reason)} click=${out.click} reopened=${JSON.stringify(out.reopened)} gone=${out.dialogGone} tabs=${JSON.stringify([out.tabsBefore, out.tabsAfter])} box=${JSON.stringify(out.checkbox)} codes=${JSON.stringify(out.codes)}`);
process.exit(0);
