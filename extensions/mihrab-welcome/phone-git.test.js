"use strict";
// ‏Git على الهاتف [T634]: مستودعاتٌ حقيقيّةٌ في مجلّدٍ مؤقّت، وما يقوله GitHub نصوصُه كما هي.
const { test: run, after } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("fs");
const os = require("os");
const path = require("path");
const { execFileSync } = require("child_process");
const G = require("./phone-git.js");

const work = fs.mkdtempSync(path.join(os.tmpdir(), "mihrab-phone-git-"));
// عملٌ عالقٌ يُسقط اختبارَه ولا يعلّق السير: مهلةٌ لكلّ اختبار، وما بقي بعدها ينتظر يُنهى.
const test = (name, body) => run(name, { timeout: 180000 }, body);
after(() => { setTimeout(() => process.exit(1), 20000).unref(); });
after(() => fs.rmSync(work, { recursive: true, force: true })); // آخرًا: إن فشل المسحُ لم يعمل ما بعده
// إعدادُ Git لهذا الاختبار وحدَه: لا يُقرأ ما على الجهاز ولا يُكتب فيه.
const env = { ...process.env, GIT_CONFIG_GLOBAL: path.join(work, "global"), GIT_CONFIG_NOSYSTEM: "1", GIT_TERMINAL_PROMPT: "0" };
Object.assign(process.env, env);
fs.writeFileSync(env.GIT_CONFIG_GLOBAL, "[init]\n\tdefaultBranch = main\n[pull]\n\trebase = false\n[core]\n\tautocrlf = false\n");
const git = (cwd, ...args) => execFileSync("git", ["-C", cwd, ...args], { encoding: "utf8", stdio: ["ignore", "pipe", "pipe"] }).trim();
const uri = (p) => ({ fsPath: p });

/** واجهةُ إضافة git فوق Git نفسِه: بقدر ما تناديه الوحدة. */
function repository(root, handled = () => false) {
  const attempt = (...args) => { try { return git(root, ...args); } catch (e) { throw Object.assign(e, { gitErrorCode: /^CONFLICT/m.test(e.stdout) ? "Conflict" : undefined }); } };
  const list = (...args) => git(root, "-c", "core.quotePath=false", ...args).split("\n").filter(Boolean).map((n) => ({ uri: uri(path.join(root, n)) }));
  const calls = [];
  return {
    calls, rootUri: uri(root), inputBox: { value: "" },
    state: {
      get HEAD() {
        const name = git(root, "branch", "--show-current");
        try {
          const [behind, ahead] = git(root, "rev-list", "--left-right", "--count", "@{u}...HEAD").split("\t").map(Number);
          return { name, upstream: { remote: "origin", name: git(root, "rev-parse", "--abbrev-ref", "@{u}").slice("origin/".length) }, ahead, behind };
        } catch { return { name }; }
      },
      get remotes() { return git(root, "remote").split("\n").filter(Boolean).map((name) => ({ name, fetchUrl: git(root, "remote", "get-url", name) })); },
      get mergeChanges() { return list("diff", "--name-only", "--diff-filter=U"); },
      get indexChanges() { return list("diff", "--cached", "--name-only"); },
      get workingTreeChanges() { return [...list("diff", "--name-only"), ...list("ls-files", "-o", "--exclude-standard")]; },
      untrackedChanges: [],
    },
    getConfig: async (k) => git(root, "config", "--local", k), setConfig: async (k, v) => git(root, "config", k, v),
    commit: async (m, o) => { if (o.all) git(root, "add", "-A"); attempt("commit", "-qm", m); },
    revert: async (paths) => git(root, "reset", "-q", "--", ...paths), status: async () => { },
    fetch: async (o) => { calls.push("fetch"); attempt("fetch", "-q", o.remote); }, pull: async () => { calls.push("pull"); attempt("pull", "-q", "--no-edit"); },
    add: async (paths) => git(root, "add", "-A", "--", ...paths), setBranchUpstream: async (name, up) => git(root, "branch", "-q", `--set-upstream-to=${up}`, name),
    // كالمنبع: ما رُفض يُعرض على من سجّل نفسَه لرفض الدفع، إن سُمّي الخادمُ والفرع. ومن عالجه عاد بلا خطأ.
    push: async (remote, ref, link) => {
      calls.push("push");
      try { attempt("push", "-q", ...(link ? ["-u"] : []), ...(remote ? [remote, ref] : [])); } catch (e) { if (!remote || !ref || !handled(e.stderr)) throw e; }
    },
  };
}

function host(repos, { answers = [], button, account } = {}) {
  const seen = { asked: [], said: [], ran: [], logins: 0 };
  const say = async (...a) => { seen.said.push(a.map((x) => (typeof x === "string" ? x : "|")).join(" / ")); return typeof button === "function" ? button(a) : button; };
  const vscode = {
    window: {
      showInputBox: async (o) => { seen.asked.push(o); return answers.shift(); },
      showErrorMessage: say, showWarningMessage: say, showInformationMessage: say, showTextDocument: async (d) => { seen.shown = d; },
    },
    workspace: { openTextDocument: async (d) => d }, Uri: { from: (u) => u },
    commands: { executeCommand: async (...a) => { seen.ran.push(a); } },
    authentication: { getSession: async (id, scopes, o) => { if (o.forceNewSession) seen.anew = true; if (o.createIfNone) seen.logins++; if (!account && !o.silent) throw new Error("cancelled"); return account && { account }; } },
  };
  const phone = new G.PhoneGit(vscode, { git: { path: "git" }, repositories: repos, init: async (f, o) => { seen.init = [f.fsPath, o]; return {}; } });
  return { phone, seen };
}
/** ينتظر ما يقع بعد أن يعود الأمر. وبلا شرطٍ ينتظر ليُعرف أنّه لم يقع. */
const settled = async (done) => { for (let i = 0; i < (done ? 200 : 8) && !done?.(); i++) await new Promise((r) => setTimeout(r, 50)); };
/** نتيجةُ الأمر، أو «معلّق» إن لم يعد. وينتهي الانتظارُ معه: حلقةٌ باقيةٌ بعد آخر اختبارٍ تُحسب عملًا عالقًا [T1084]. */
const returned = async (command) => {
  let over = false;
  try { return await Promise.race([command, settled(() => over).then(() => "معلّق")]); } finally { over = true; }
};

let n = 0;
/** ⇒ خادمٌ فارغٌ ونسختان منه: الهاتفُ وغيرُه. */
function pair() {
  const at = path.join(work, String(++n)), server = path.join(at, "server.git"), phone = path.join(at, "phone"), other = path.join(at, "other");
  fs.mkdirSync(at, { recursive: true });
  execFileSync("git", ["init", "-q", "--bare", server]);
  for (const d of [phone, other]) {
    execFileSync("git", ["clone", "-q", server, d], { stdio: "ignore" });
    if (d === phone) {
      git(d, "config", "user.name", "m"); git(d, "config", "user.email", "m@example.com");
      fs.writeFileSync(path.join(d, "a.txt"), "1\n2\n3\n4\n5\n"); git(d, "add", "."); git(d, "commit", "-qm", "one"); git(d, "push", "-qu", "origin", "main");
    } else { git(d, "config", "user.name", "o"); git(d, "config", "user.email", "o@example.com"); }
  }
  return { server, phone, other };
}
const elsewhere = (other, name, text) => { git(other, "pull", "-q"); fs.writeFileSync(path.join(other, name), text); git(other, "add", "."); git(other, "commit", "-qm", "theirs"); git(other, "push", "-q"); };

test("كلُّ رفضٍ بسببه: كلُّها «failed to push some refs»", () => {
  const all = "error: failed to push some refs to 'https://github.com/m/store.git'\n";
  for (const [stderr, part, action] of [
    ["remote: error: File assets/data.zip is 123.45 MB; this exceeds GitHub's file size limit of 100.00 MB\nremote: error: GH001: Large files detected.\n ! [remote rejected] main -> main (pre-receive hook declined)\n", "الملف \u2068data.zip\u2069 أكبر من 100 م.ب", "undo"],
    ["remote: error: GH001: Large files detected. You may want to try Git Large File Storage.\n", "في الإيداع ملف أكبر من 100 م.ب", "undo"],
    ["remote: error: GH006: Protected branch update failed for refs/heads/main.\n ! [remote rejected] main -> main (protected branch hook declined)\n", "الفرع \u2068main\u2069 محمي", "branch"],
    ["remote: error: GH013: Repository rule violations found for refs/heads/main.\n", "الفرع \u2068main\u2069 محمي", "branch"],
    ["remote: error: GH013: Repository rule violations found for refs/heads/main.\nremote: - GITHUB PUSH PROTECTION\nremote:     - Push cannot contain secrets\n", "مفتاح أو كلمة سر", "undo"],
    ["remote: error: GH007: Your push would publish a private email address.\n", "بريدك مخفي", "email"],
    [" ! [rejected]        main -> main (fetch first)\n", "اسحبها أولًا ثم ادفع", "sync"],
    [" ! [rejected]        main -> main (non-fast-forward)\n", "اسحبها أولًا ثم ادفع", "sync"],
    [" ! [remote rejected] main -> main (pre-receive hook declined)\n", "رفضه الخادم", "details"],
  ]) {
    const p = G.pushProblem({ stderr: stderr + all, gitErrorCode: "PushRejected" }, "main");
    assert.ok(p.text.includes(part), `${part} ⇐ ${p.text}`);
    assert.equal(p.action, action);
  }
  assert.equal(G.ACTIONS[G.pushProblem({ stderr: "fatal: unable to access 'https://github.com/m/s.git/': Could not resolve host: github.com", gitErrorCode: "CantAccessRemote" }).action], "أعد المحاولة");
  assert.equal(G.pushProblem({ stderr: "fatal: Authentication failed for 'https://github.com/m/s.git/'", gitErrorCode: "AuthenticationFailed" }).action, "login");
  assert.equal(G.pushProblem({ stderr: "fatal: could not read Username for 'https://github.com': terminal prompts disabled" }).action, "login", "وبلا رمزٍ من إضافة git");
  // خادمٌ غيرُ GitHub: لا يُسمّى GitHub، ولا يُدخل إليه.
  for (const e of [{ gitErrorCode: "AuthenticationFailed" }, { stderr: "(fetch first)" }, { stdout: "CONFLICT (content): x" }, { stderr: "refusing to merge unrelated histories" }]) {
    const p = G.pullProblem(e, "main", false); assert.ok(!p.text.includes("GitHub") && p.action !== "login", p.text);
  }
});

test("إيداعٌ أوّل: يُسأل عن الاسم والبريد مرّةً، ويُحفظان لكلّ المشاريع", async () => {
  const root = path.join(work, "first"); fs.mkdirSync(root); git(root, "init", "-q"); fs.writeFileSync(path.join(root, "a.js"), "1");
  const repo = repository(root), { phone, seen } = host([repo], { answers: ["سارة", "sara@example.com"], account: undefined });
  assert.equal(await phone.commit(root), false, "بلا وصفٍ لا يودع"); assert.equal(seen.asked.length, 0);
  repo.inputBox.value = "أوّلُ إيداع";
  assert.equal(await phone.commit(root), true);
  assert.equal(git(root, "log", "-1", "--format=%an|%ae|%s"), "سارة|sara@example.com|أوّلُ إيداع");
  assert.match(fs.readFileSync(env.GIT_CONFIG_GLOBAL, "utf8"), /sara@example\.com/);
  fs.writeFileSync(path.join(root, "a.js"), "2"); await phone.commit(root);
  assert.equal(seen.asked.length, 2); assert.equal(seen.logins, 0, "الإيداعُ لا يطلب حسابًا");
  git(root, "config", "--global", "--unset", "user.name"); git(root, "config", "--global", "--unset", "user.email");
});

test("من ألغى سؤالَ الاسم لم يحدث له شيء، ومن دخل إلى GitHub يجد بريدَه المخفيّ مكتوبًا", async () => {
  const root = path.join(work, "cancel"); fs.mkdirSync(root); git(root, "init", "-q"); fs.writeFileSync(path.join(root, "a.js"), "1");
  const repo = repository(root); repo.inputBox.value = "وصف";
  const { phone, seen } = host([repo], { answers: ["sara", undefined], account: { id: "42", label: "sara" } });
  assert.equal(await phone.commit(root), false);
  assert.equal(repo.inputBox.value, "وصف"); assert.throws(() => git(root, "rev-parse", "HEAD"));
  assert.deepEqual(seen.asked.map((o) => o.value), ["sara", "42+sara@users.noreply.github.com"]);
  assert.equal(seen.asked[1].prompt, G.ASK.hidden, "بريدٌ غريبٌ مكتوبٌ له: يُقال ما هو، فلا يكتب بريدَه مكانَه");
  assert.equal(seen.asked[1].validateInput("sara@"), G.ASK.badEmail); assert.equal(seen.asked[1].validateInput(" a@b.co "), undefined);
  assert.throws(() => git(root, "config", "--global", "user.name"), "ولا يُحفظ اسمٌ بلا بريد");
});

test("من جهّز ملفًّا أودعه وحدَه، ومن لم يجهّز أودع الكلّ", async () => {
  const { phone: root } = pair(), repo = repository(root), { phone } = host([repo]);
  fs.writeFileSync(path.join(root, "b.js"), "b"); fs.writeFileSync(path.join(root, "c.js"), "c"); git(root, "add", "b.js");
  repo.inputBox.value = "ب"; assert.equal(await phone.commit(root), true);
  assert.equal(git(root, "show", "--name-only", "--format=", "HEAD"), "b.js");
  repo.inputBox.value = "ج"; assert.equal(await phone.commit(root), true);
  assert.equal(git(root, "status", "--porcelain"), "");
});

test("الدفعُ يسحب أوّلًا ويدمج، ولا يسأل، فيصل الاثنان", async () => {
  const { phone: root, other } = pair(), repo = repository(root), { phone, seen } = host([repo]);
  elsewhere(other, "b.txt", "b"); fs.writeFileSync(path.join(root, "c.txt"), "c"); git(root, "add", "."); git(root, "commit", "-qm", "mine");
  assert.equal(await phone.sync(root), true);
  assert.deepEqual(repo.calls, ["fetch", "pull", "push"]); assert.equal(seen.said.length, 0);
  git(other, "pull", "-q"); assert.ok(fs.existsSync(path.join(other, "c.txt")) && fs.existsSync(path.join(other, "b.txt")));
  assert.equal(seen.logins, 0, "خادمٌ غيرُ GitHub لا يُطلب له دخول");
});

test("السطرُ نفسُه في الطرفين: يقف السحبُ ويُقال كيف يُحلّ، ولا يُدفع شيء، والإيداعُ باق", async () => {
  const { phone: root, other } = pair(), repo = repository(root), { phone, seen } = host([repo], { button: G.ACTIONS.files });
  elsewhere(other, "a.txt", "X\n2\n3\n4\n5\n"); fs.writeFileSync(path.join(root, "a.txt"), "Y\n2\n3\n4\n5\n"); git(root, "commit", "-qam", "mine");
  assert.equal(await phone.sync(root), false); await settled(() => seen.ran.length);
  assert.deepEqual(repo.calls, ["fetch", "pull"]);
  assert.match(seen.said[0], /^لم يُدفع\. إيداعك محفوظ على الهاتف\. تغيّر السطر نفسه عندك وفي الخادم/); assert.ok(seen.ran.some(([c]) => c === "workbench.view.scm"));
  assert.equal(git(root, "log", "-1", "--format=%s"), "mine");
  // الحلُّ بما كان عندك لا يغيّر ملفًّا، والإيداعُ يُنهي الدمج.
  git(root, "checkout", "--ours", "a.txt"); git(root, "add", "a.txt"); repo.inputBox.value = "دمج";
  assert.equal(await phone.commit(root), true); assert.equal(git(root, "log", "-1", "--format=%p").split(" ").length, 2);
  assert.equal(await phone.sync(root), true);
});

test("تغييرٌ لم يُودع في ملفٍّ سيغيّره السحب: لا يُمسّ، ويُقال أن يُودع", async () => {
  const { phone: root, other } = pair(), repo = repository(root), { phone, seen } = host([repo]);
  elsewhere(other, "a.txt", "X\n2\n3\n4\n5\n"); fs.writeFileSync(path.join(root, "a.txt"), "mine\n");
  assert.equal(await phone.sync(root), false); await settled(() => seen.said.length);
  assert.match(seen.said[0], /^عندك تغييرات لم تُودع.* \/ أظهر التغييرات \//); assert.equal(fs.readFileSync(path.join(root, "a.txt"), "utf8"), "mine\n");
});

test("خادمٌ يرفض ملفًّا كبيرًا: يُسمّى، والتراجعُ يُعرض إن كان في آخر إيداعٍ وحدَه", async () => {
  const { server, phone: root } = pair(), repo = repository(root);
  fs.writeFileSync(path.join(server, "hooks", "pre-receive"), "#!/bin/sh\necho 'error: File data.zip is 123.45 MB; this exceeds GitHub'\"'\"'s file size limit of 100.00 MB' >&2\necho 'error: GH001: Large files detected.' >&2\nexit 1\n", { mode: 0o755 });
  fs.writeFileSync(path.join(root, "data.zip"), "z"); git(root, "add", "."); git(root, "commit", "-qm", "كبير");
  const { phone, seen } = host([repo], { button: G.ACTIONS.undo });
  assert.equal(await phone.sync(root), false); await settled(() => seen.ran.length);
  assert.ok(seen.said[0].startsWith(`${G.SAFE} الملف \u2068data.zip\u2069 أكبر`), seen.said[0]);
  assert.ok(seen.said[0].endsWith(`${G.ACTIONS.undo} / ${G.LATER}`)); assert.deepEqual(seen.ran[0].slice(0, 1), ["git.undoCommit"]);
  assert.equal(git(root, "log", "-1", "--format=%s"), "كبير");
  fs.writeFileSync(path.join(root, "n.txt"), "n"); git(root, "add", "."); git(root, "commit", "-qm", "بعده");
  await phone.sync(root); await settled(() => seen.said.length > 1);
  assert.ok(seen.said[1].endsWith(`${G.ACTIONS.details} / ${G.LATER}`), seen.said[1]);
  fs.writeFileSync(path.join(root, "data.zip"), "zz"); git(root, "commit", "-qam", "ثانيةً"); await phone.sync(root); await settled(() => seen.said.length > 2);
  assert.ok(seen.said[2].endsWith(`${G.ACTIONS.details} / ${G.LATER}`), "وفي إيداعين لا يحلّه التراجعُ عن آخرهما");
  // والجلبُ قبل الدفع: ما وقف فيه يقول كذلك إنّ الإيداعَ محفوظ.
  git(root, "remote", "set-url", "origin", path.join(root, "none")); await phone.sync(root); await settled(() => seen.said.length > 3); assert.ok(seen.said[3].startsWith(G.SAFE), seen.said[3]);
});

test("ملفٌّ كبيرٌ قبل الإيداع: يُستثنى باسمه وحدَه، أو يُودع لمن أراد", async () => {
  const size = (p) => { if (p.endsWith("gone")) throw new Error("ENOENT"); return p.endsWith("[1] ب.zip") ? 101 * 1024 * 1024 : 100 * 1024 * 1024; };
  assert.deepEqual(G.tooBig("/r", ["/r/a", "/r/gone", "/r/d/[1] ب.zip", "/r/e/[1] ب.zip"], size), ["d/[1] ب.zip", "e/[1] ب.zip"]); assert.deepEqual(G.tooBig("/r", ["/r/a"], size), []);
  const { phone: root } = pair(), repo = repository(root), { phone, seen } = host([repo], { button: "استثنه" });
  for (const f of ["[1] ب.zip", "1 ب.zip"]) fs.writeFileSync(path.join(root, f), "z");
  fs.writeFileSync(path.join(root, ".gitignore"), "out"); git(root, "add", ".");
  const all = ["[1] ب.zip", "1 ب.zip", ".gitignore"].map((f) => path.join(root, f));
  assert.deepEqual(await phone.askBig(repo, ["[1] ب.zip"], all, true), { staged: true });
  assert.match(seen.said[0], /^\u2068\[1\] ب\.zip\u2069 أكبر من 100 م\.ب/);
  git(root, "add", "."); assert.equal(git(root, "-c", "core.quotePath=false", "diff", "--cached", "--name-only"), ".gitignore\n1 ب.zip", "المستثنى وحدَه خارج الإيداع");
  assert.ok(fs.readFileSync(path.join(root, ".gitignore"), "utf8").startsWith("out\n/"));
  assert.equal(await host([repo]).phone.askBig(repo, ["x"], all, false), undefined, "ومن أغلق السؤال لم يودع");
});

test("كبيرٌ يتابعه Git لا يخرج بـ.gitignore، وكبيران يُسأل عنهما معًا، وما سواهما يُودع", async (t) => {
  const { phone: root } = pair(), repo = repository(root), { phone, seen } = host([repo], { button: (a) => a.find((x) => /^استثن/.test(x)) });
  const stat = fs.statSync; t.mock.method(fs, "statSync", (p, ...o) => (/\.zip$/.test(String(p)) ? { size: 101 * 1024 * 1024 } : stat(p, ...o)));
  fs.writeFileSync(path.join(root, "old.zip"), "1"); git(root, "add", "."); git(root, "commit", "-qm", "كان صغيرًا");
  for (const [f, x] of [["old.zip", "2"], ["new.zip", "n"], ["b.js", "b"]]) fs.writeFileSync(path.join(root, f), x);
  fs.rmSync(path.join(root, "a.txt"));
  repo.inputBox.value = "ب"; assert.equal(await phone.commit(root), true);
  assert.match(seen.said[0], /^ملفات أكبر من 100 م\.ب، وGitHub لا يقبلها: \u2068old\.zip\u2069، \u2068new\.zip\u2069\./);
  assert.equal(git(root, "show", "--name-only", "--format=", "HEAD"), ".gitignore\na.txt\nb.js"); assert.equal(git(root, "status", "--porcelain"), "M old.zip");
  assert.equal(await phone.commit(root), false, "وحدَه لا يُودع"); assert.match(seen.said.at(-1), /^استُثني الملف، فلم يبق ما يُودع/);
});

test("GitHub: من ألغى الدخولَ لا يُسأل بعده ولا يُقال له خطأ. ومشروعٌ بلا خادمٍ يُنشر", async () => {
  const { phone: root } = pair(), repo = repository(root), { phone, seen } = host([repo]);
  git(root, "remote", "set-url", "origin", "https://github.com/m/s.git");
  assert.equal(await phone.sync(root), false); await settled();
  assert.deepEqual([seen.logins, seen.said.length, repo.calls.length], [1, 0, 0]);
  git(root, "remote", "remove", "origin"); await phone.sync(root); assert.equal(seen.ran.at(-1)[0], "github.publish");
  assert.ok(G.isGitHub("git@github.com:m/s.git") && G.isGitHub("https://github.com/m/s") && !G.isGitHub("https://github.com.example.org/m/s"));
});

test("دفعٌ من قوائم المنبع: على أندرويد وحدَه يُقال سببُه، وما لإضافة GitHub يبقى لها", async () => {
  const { phone: root } = pair(), repo = repository(root), { phone, seen } = host([repo]);
  const rejected = (stderr, gitErrorCode = "PushRejected") => phone.handlePushError(repo, {}, "main", { stderr, gitErrorCode });
  assert.equal(await rejected("remote: error: GH009: Secrets detected!"), false); assert.equal(await rejected("", "PermissionDenied"), false);
  assert.equal(await rejected(" ! [rejected] main -> main (fetch first)"), true); await settled(() => seen.said.length); assert.ok(seen.said[0].startsWith(`${G.SAFE} في الخادم إيداعات`));
  git(root, "branch", "--unset-upstream"); assert.equal(await rejected(" ! [rejected] main -> main (fetch first)"), false, "أوّلُ دفعٍ من «نشر»: لا يُقال له «عولج»، فيقول «نُشر»"); git(root, "branch", "-q", "--set-upstream-to=origin/main");
  phone.busy.add(root); assert.equal(await rejected(" ! [rejected] main -> main (fetch first)"), false, "وزرُّنا يقول سببَه بنفسه، فلا تُقال مرّتين");
  for (const [env, want] of [[{ MIHRAB_USR: "/u", HOME: work }, 1], [{ HOME: work }, 0]]) {
    let handlers = 0; const on = {}, context = { subscriptions: [] }, api = { git: { path: "git" }, repositories: [], registerPushErrorHandler: () => ++handlers };
    G.activatePhoneGit({ commands: { registerCommand: (id, f) => { on[id] = f; } }, extensions: { getExtension: () => ({ isActive: true, exports: { getAPI: () => api } }), onDidChange: () => 0 }, workspace: { registerTextDocumentContentProvider: () => 0 } }, context, () => { }, env);
    assert.deepEqual(Object.keys(on), Object.values(G.COMMANDS)); assert.equal(await on[G.COMMANDS.commit]("/none"), false);
    assert.equal(handlers, want);
  }
});

test("لمستان على الزرّ عملٌ واحد", async () => {
  const { phone: root } = pair(), repo = repository(root), { phone } = host([repo]);
  fs.writeFileSync(path.join(root, "c.txt"), "c"); git(root, "add", "."); git(root, "commit", "-qm", "mine");
  assert.deepEqual(await Promise.all([phone.sync(root), phone.sync(root)]), [true, false]);
});

test("السجلُّ لا يبدأ في مجلّد المشاريع، والاستنساخُ إليه", async () => {
  const { phone, seen } = host([]), projects = G.projectsFolder({ MIHRAB_USR: "/u", HOME: work });
  assert.equal(await phone.init(uri(projects), projects), false); assert.equal(seen.init, undefined);
  assert.equal(await phone.init(uri(path.join(projects, "store")), projects), true); assert.equal(seen.init[1].defaultBranch, "main");
  await phone.clone(projects); assert.deepEqual(seen.ran[0], ["git.clone", undefined, projects]);
  assert.equal(G.projectsFolder({ HOME: work }), undefined);
});

test("خادمٌ يرفض بريدًا مخفيًّا: يُكتب البريدُ الجديدُ في كلّ ما لم يُدفع، ومعه دمجٌ وإيداعُ غيره، ثمّ يصل", async () => {
  const { server, phone: root, other } = pair(), repo = repository(root); let failed = 0;
  repo.status = async () => { if (!failed++) throw new Error("busy"); }; // قراءةُ الحال إن فشلت بعد كتابة البريد لا توقف الدفع
  // كما يفعل GitHub: بريدٌ مخفيٌّ في أيّ إيداعٍ يرفض الدفعَ كلَّه.
  fs.writeFileSync(path.join(server, "hooks", "pre-receive"), "#!/bin/sh\nwhile read a b c; do git log --format=%ae%n%ce $a..$b | grep -q '^m@example.com$' && { echo 'error: GH007: Your push would publish a private email address.' >&2; exit 1; }; done; exit 0\n", { mode: 0o755 });
  const commit = (name, text, ...more) => { fs.writeFileSync(path.join(root, name), name); git(root, "add", "."); git(root, "commit", "-qm", text, ...more); };
  // إيداعُ غيره كلُّه (مؤلِّفًا ومُودِعًا) قبل إيداعاته وبينها، وإيداعُه هو ببريدٍ أقدم، وإيداعٌ بلا وصف.
  const by = (name, email, file, text) => { fs.writeFileSync(path.join(root, file), file); git(root, "add", "."); git(root, "-c", `user.name=${name}`, "-c", `user.email=${email}`, "commit", "-q", "--allow-empty-message", "-m", text); };
  by("y", "y@example.com", "y0", "قبلي");
  const signed = git(root, "cat-file", "commit", "HEAD").replace("\n\n", "\ngpgsig y\n\n") + "\n"; // موقَّع: من أعاد كتابتَه أضاع توقيعَه
  const first = execFileSync("git", ["-C", root, "hash-object", "-t", "commit", "-w", "--stdin"], { encoding: "utf8", input: signed }).trim(); git(root, "update-ref", "HEAD", first);
  commit("b.txt", "أوّل\n\nوتفصيلُه", "--date=2026-01-02T03:04:05+03:00"); elsewhere(other, "c.txt", "c"); git(root, "pull", "-q", "--no-edit"); commit("d.txt", "لغيري", "--author=x <x@example.com>"); by("y", "y@example.com", "y1", "بيني"); by("m", "older@example.com", "m1", "أقدم"); by("اسمٌ قديم", "m@example.com", "m3", "باسمٍ آخر"); by("m", "m@example.com", "m2", ""); commit("e.txt", "أخير");
  fs.writeFileSync(path.join(root, "a.txt"), "لم يودع"); const tree = git(root, "rev-parse", "HEAD^{tree}");
  const { phone, seen } = host([repo], { answers: ["new@example.com"], button: G.ACTIONS.email });
  assert.equal(await phone.sync(root), false); await settled(() => git(server, "rev-parse", "main") === git(root, "rev-parse", "HEAD"));
  assert.equal(seen.said.length, 1); assert.equal(git(server, "rev-parse", "main^{tree}"), tree); assert.equal(fs.readFileSync(path.join(root, "a.txt"), "utf8"), "لم يودع");
  assert.deepEqual(git(server, "log", "--no-merges", "--format=%ae|%ce|%s", "main").split("\n").sort(), ["m@example.com|m@example.com|one", "new@example.com|new@example.com|", "new@example.com|new@example.com|أخير", "new@example.com|new@example.com|أقدم", "new@example.com|new@example.com|باسمٍ آخر", "new@example.com|new@example.com|أوّل",
    "o@example.com|o@example.com|theirs", "x@example.com|new@example.com|لغيري", "y@example.com|y@example.com|بيني", "y@example.com|y@example.com|قبلي"].sort());
  assert.equal(git(server, "log", "--grep=قبلي", "--format=%H", "main"), first, "ما لا يتغيّر فيه شيءٌ يبقى هو نفسَه");
  assert.equal(git(server, "log", "--grep=أوّل", "--format=%aI|%b", "main"), "2026-01-02T03:04:05+03:00|وتفصيلُه"); assert.equal(git(server, "rev-list", "--count", "--merges", "main"), "1");
});

test("تغييرُ البريد لا يعمل معه إيداعٌ ولا دفع، وإن فشل قيل ولم يُدفع شيء", async () => {
  const { server, phone: root } = pair(), repo = repository(root), before = git(server, "rev-parse", "main");
  fs.writeFileSync(path.join(root, "b"), "b"); git(root, "add", "."); git(root, "commit", "-qm", "b"); const head = git(root, "rev-parse", "HEAD");
  const { phone, seen } = host([repo], { answers: ["new@example.com"], button: ([, b]) => (b === G.ACTIONS.email ? b : undefined) }), run = phone.run; let busy;
  phone.run = async (args, ...more) => { if (args.includes("commit-tree")) { busy = phone.busy.has(root); throw new Error("disk full"); } return run(args, ...more); };
  // وعملٌ جارٍ حين تبدأ الكتابة: يُنتظر. والعدُّ من بدئها لا من لمس الزرّ، فما قبلها أوامرُ Git قد تطول.
  phone.busy.add(root); const write = phone.newEmail; phone.newEmail = (...a) => { setTimeout(() => phone.busy.delete(root), 400); return write.apply(phone, a); };
  await phone.say("", G.pushProblem({ stderr: "GH007" }), {}, repo); await settled(() => seen.said.length > 1);
  assert.equal(busy, true); assert.ok(seen.said[1].startsWith(`${G.SAFE} ولم يتغيّر البريد فيه. / ${G.ACTIONS.details}`), seen.said[1]);
  assert.equal(git(server, "rev-parse", "main"), before); assert.equal(git(root, "rev-parse", "HEAD"), head); assert.equal(phone.busy.size, 0);
});

test("سرٌّ في إيداعٍ أقدم: لا يُعرض التراجعُ عن آخرها، فلا يحلّه", async () => {
  const { phone: root } = pair(), repo = repository(root), { phone, seen } = host([repo]), old = git(root, "rev-parse", "HEAD");
  const say = async (id) => { await phone.say("", G.pushProblem({ stderr: `remote: - Push cannot contain secrets\nremote:       - commit: ${id}\nremote:         path: k.js:1` }), {}, repo); return seen.said.at(-1); };
  const first = await say(old); assert.ok(first.includes(G.ACTIONS.undo)); assert.match(first, /^في \u2068k\.js\u2069 مفتاح .* احذفه من الملف، ثم أودع من جديد\. \//); fs.writeFileSync(path.join(root, "n"), "n"); git(root, "add", "."); git(root, "commit", "-qm", "بعده");
  const later = await say(old); assert.ok(later.includes(G.ACTIONS.details) && !later.includes("احذفه"), later);
});

test("مستودعٌ في الخادم ومعه إيداعات، والفرعُ هنا لم يُربط به: يُسحب ثمّ يُدفع. وما لا يجمعهما سجلٌّ يُقال", async () => {
  const { phone: root, other } = pair(), repo = repository(root), { phone, seen } = host([repo], { button: G.ACTIONS.clone });
  elsewhere(other, "b.txt", "b"); git(root, "branch", "--unset-upstream"); fs.writeFileSync(path.join(root, "c.txt"), "c"); git(root, "add", "."); git(root, "commit", "-qm", "mine");
  assert.equal(await phone.sync(root), true); assert.deepEqual(repo.calls, ["fetch", "pull", "push"]);
  const apart = path.join(work, "apart"); fs.mkdirSync(apart); git(apart, "init", "-q"); git(apart, "config", "user.name", "m"); git(apart, "config", "user.email", "m@example.com"); fs.writeFileSync(path.join(apart, "z"), "z"); git(apart, "add", "."); git(apart, "commit", "-qm", "z");
  git(apart, "remote", "add", "origin", git(root, "remote", "get-url", "origin"));
  const far = host([repository(apart)], { button: G.ACTIONS.clone }); assert.equal(await far.phone.sync(apart), false); await settled(() => far.seen.ran.length);
  assert.match(far.seen.said[0], /^لم يُدفع.* بدأ المستودع في الخادم وحده/); assert.equal(far.seen.ran[0][0], G.COMMANDS.clone); assert.equal(seen.said.length, 0);
});

test("ما عالجته إضافةُ GitHub يعود بلا خطأ: لا يُقال إنّه وصل. والفرعُ باسمٍ آخرَ في الخادم يصله", async () => {
  const { server, phone: root } = pair(); let asked = 0; const repo = repository(root, () => ++asked), { phone, seen } = host([repo]);
  git(root, "checkout", "-qb", "شغلي"); fs.writeFileSync(path.join(root, "c"), "c"); git(root, "add", "."); git(root, "commit", "-qm", "mine");
  const hook = path.join(server, "hooks", "pre-receive"); fs.writeFileSync(hook, "#!/bin/sh\nexit 1\n", { mode: 0o755 });
  assert.equal(await phone.sync(root), false, "أوّلُ دفع"); git(root, "branch", "-q", "--set-upstream-to=origin/main");
  assert.equal(await phone.sync(root), false); assert.deepEqual([asked, seen.said.length], [2, 0]);
  fs.rmSync(hook); assert.equal(await phone.sync(root), true); assert.equal(git(server, "log", "-1", "--format=%s", "main"), "mine");
});

test("نصُّ Git لمن طلب التفاصيل: للقراءة ومن اليسار", async () => {
  const { phone: root } = pair(), repo = repository(root), { phone, seen } = host([repo], { button: G.ACTIONS.details });
  for (const stderr of ["first", "! [remote rejected] main -> main"]) await phone.say("", G.pushProblem({ stderr }), { stderr }, repo);
  let open; G.activatePhoneGit({ commands: { registerCommand: () => 0 }, workspace: { registerTextDocumentContentProvider: (scheme, p) => { open = [scheme, p]; } } }, { subscriptions: [] }, () => { }, {});
  assert.equal(seen.shown.scheme, open[0]); assert.match(seen.shown.path, /\.log$/, "النصُّ العاديُّ في محراب من اليمين"); assert.equal(open[1].provideTextDocumentContent(seen.shown), "! [remote rejected] main -> main");
});

test("ما دامت الرسالةُ مفتوحةً لا يتعطّل الزرّ. ومن انتهى دخولُه يدخل من جديد لا بالجلسة نفسِها", async () => {
  const { phone: root } = pair(), repo = repository(root), { phone, seen } = host([repo], { button: () => new Promise(() => { }) });
  const commit = repo.commit; repo.commit = async () => { throw new Error("hook"); };
  fs.writeFileSync(path.join(root, "c"), "c"); repo.inputBox.value = "و"; assert.equal(await returned(phone.commit(root)), false);
  await settled(() => seen.said.length); assert.match(seen.said[0], /^لم يُودع/); repo.commit = commit; assert.equal(await phone.commit(root), true);
  // والدفعُ كذلك: رُفض ورسالتُه مفتوحة، ثمّ عادت الشبكةُ فيُدفع بلمسةٍ ثانية.
  const push = repo.push; repo.push = async () => { throw Object.assign(new Error("x"), { gitErrorCode: "RemoteConnectionError" }); };
  assert.equal(await returned(phone.sync(root)), false); await settled(() => seen.said.length > 1); assert.match(seen.said[1], /أعد المحاولة/); repo.push = push; assert.equal(await phone.sync(root), true);
  const again = host([repo], { button: G.ACTIONS.login, account: { id: "1", label: "m" } }); await again.phone.say("", G.pushProblem({ gitErrorCode: "AuthenticationFailed" }), {}, repo); assert.equal(again.seen.anew, true);
});

test("من وثق بالمجلّد بعد الإقلاع تعمل أوامرُه، ورفضُ دفعه من قوائم المنبع يُقال سببُه", async () => {
  let ext, changed, handlers = 0; const on = {}, api = { git: { path: "git" }, repositories: [], init: async () => ({}), registerPushErrorHandler: () => ++handlers };
  const start = (env) => G.activatePhoneGit({ commands: { registerCommand: (id, f) => { on[id] = f; } }, extensions: { getExtension: () => ext, onDidChange: (f) => { changed = f; } }, workspace: { registerTextDocumentContentProvider: () => 0, workspaceFolders: [{ uri: uri("/u/store") }] } }, { subscriptions: [] }, () => { }, env);
  start({}); assert.equal(await on[G.COMMANDS.init](), false); ext = { isActive: true, exports: { getAPI: () => api } }; assert.equal(await on[G.COMMANDS.init](), true);
  ext = undefined; start({ MIHRAB_USR: "/u", HOME: work }); await settled(); assert.equal(handlers, 0);
  ext = { isActive: true, exports: { getAPI: () => api } }; changed(); await settled(); changed(); await settled();
  assert.equal(handlers, 1, "يُسجَّل حين تحضر إضافةُ git، ومرّةً واحدة");
});
