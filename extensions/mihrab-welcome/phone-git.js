"use strict";
/**
 * ‏Git على الهاتف [T634]: ما يناديه شريطُ الإيداع (patches/core) ولا تعطيه إضافةُ git وحدَها.
 *
 * - الاسمُ والبريد يُسأل عنهما قبل أوّل إيداع: المنبعُ يترك الإيداعَ يفشل ويحيل إلى صفحةٍ إنجليزيّة.
 * - الدفعُ يسحب أوّلًا، وما رفضه الخادمُ يُقال سببُه ومعه زرُّ حلِّه: المنبعُ يقول «اسحب أوّلًا» لكلّ رفض، ولو كان الملفُّ كبيرًا.
 * - ولا شيءَ يضيع: الإيداعُ على الهاتف باقٍ في كلّ فشل، وتقول ذلك كلُّ رسالةِ دفع. ولا دفعَ قسريٌّ هنا.
 */
const fs = require("fs");
const path = require("path");
const { execFile } = require("child_process");
const { plain } = require("./plain-text.js");

const COMMANDS = {
  commit: "mihrab.phoneGit.commit",
  sync: "mihrab.phoneGit.sync",
  init: "mihrab.phoneGit.init",
  clone: "mihrab.phoneGit.clone",
};

/** ما يرفضه GitHub في ملفٍّ واحد. */
const BIG = 100 * 1024 * 1024;
const SAFE = "لم يُدفع. إيداعك محفوظ على الهاتف.";
const LATER = "لاحقًا";

const ASK = {
  name: "ما اسمك؟ يظهر مع كل إيداع.",
  email: "ما بريدك؟ يراه من يرى المشروع.",
  hidden: "هذا بريد من GitHub يخفي بريدك ويربط الإيداع بحسابك. اتركه كما هو.",
  unsent: "يُكتب في إيداعاتك التي لم تُدفع.",
  badEmail: "اكتب بريدًا كاملًا، مثل name@example.com",
};

/** رقمٌ واسمٌ كما يكتبهما GitHub لمن أخفى بريدَه: يصل الإيداعُ إلى حسابه ولا يظهر بريدُه. */
function hiddenEmail(account) {
  return account && /^\d+$/.test(account.id) ? `${account.id}+${account.label}@users.noreply.github.com` : "";
}

function validEmail(text) {
  return /^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$/.test(text.trim());
}

/** اسمُ ملفٍّ أو فرعٍ في جملتنا: بلا عزلٍ تنتقل نقطتُه أو قوسُه إلى الطرف الآخر. */
const iso = (name) => `\u2068${name}\u2069`;

/**
 * ⇒ {text, action} لما رُفض من دفع. والترتيبُ مقصود: كلُّ رفضٍ فيه «failed to push some refs»، والسببُ الأدقُّ قبله.
 * ‏`then` تُقال إن عُرض التراجع: بغيره لا تحلّ المشكلة.
 */
function pushProblem(error, branch, github = true) {
  const said = `${error?.stderr ?? ""}\n${error?.stdout ?? ""}\n${error?.message ?? ""}`;
  const code = error?.gitErrorCode;
  const big = /File (.+?) is [\d.]+ [KMG]B; this exceeds GitHub's file size limit/.exec(said);
  if (big || /\bGH001\b/.test(said))
    return { text: `${big ? `الملف ${iso(path.posix.basename(big[1]))}` : "في الإيداع ملف"} أكبر من 100 م.ب، وGitHub لا يقبله.`, action: "undo", file: big?.[1] };
  if (/\bGH007\b/.test(said)) return { text: "بريدك مخفي في GitHub، وهو ظاهر في إيداعاتك. غيّره، ثم يُدفع عملك.", action: "email" };
  // قبل الفرع المحميّ: رمزُه GH013 كذلك، وفرعٌ جديدٌ يُرفض مثلَه.
  if (/\bGH009\b|PUSH PROTECTION|cannot contain secrets/i.test(said))
    return { text: `في ${iso(/^\W*(?:remote:)?\s*path: (.+?):\d+\s*$/m.exec(said)?.[1] ?? "الإيداع")} مفتاح أو كلمة سر، وGitHub لا يقبل ذلك.`, then: "احذفه من الملف، ثم أودع من جديد.", action: "undo", commits: [...said.matchAll(/commit: ([0-9a-f]{40})/g)].map((m) => m[1]) };
  if (/\bGH0(06|13)\b/.test(said)) return { text: `الفرع ${iso(branch)} محمي، ولا يُدفع إليه مباشرة. ادفع عملك في فرع جديد.`, action: "branch" };
  if (/\((fetch first|non-fast-forward)\)/.test(said)) return { text: `في ${github ? "GitHub" : "الخادم"} إيداعات ليست على هاتفك. اسحبها أولًا ثم ادفع.`, action: "sync" };
  if (code === "AuthenticationFailed" || /could not read (Username|Password)|terminal prompts disabled/i.test(said))
    return github ? { text: "انتهى دخولك إلى GitHub.", action: "login" } : { text: "لم يقبل الخادم الاسم أو الرمز.", action: "retry" };
  if (code === "RemoteConnectionError" || /Could not resolve host|Failed to connect|Connection (timed out|reset|refused)|Network is unreachable|early EOF|unexpected disconnect/i.test(said))
    return { text: "لا اتصال. أعد المحاولة حين تعود الشبكة.", action: "retry" };
  return { text: "رفضه الخادم.", action: "details" };
}

const ACTIONS = {
  undo: "تراجع عن آخر إيداع", email: "غيّر البريد", branch: "أنشئ فرعًا", sync: "اسحب ثم ادفع", retry: "أعد المحاولة",
  login: "سجّل الدخول", details: "أظهر التفاصيل", files: "أظهر الملفات", changes: "أظهر التغييرات", clone: "استنسخه",
};

/** ⇒ {text, action} لسحبٍ وقف، أو ما يقوله الدفعُ إن كان السببُ في الشبكة أو الدخول. */
function pullProblem(error, branch, github = true) {
  const at = github ? "GitHub" : "الخادم";
  const said = `${error?.stdout ?? ""}\n${error?.stderr ?? ""}`;
  if (error?.gitErrorCode === "Conflict" || /^CONFLICT \(/m.test(said))
    return { text: `تغيّر السطر نفسه عندك وفي ${at}. افتح كل ملف واختر: «الحالي» ما عندك، و«الوارد» ما في ${at}. ثم جهّزه وأودع.`, action: "files" };
  if (error?.gitErrorCode === "DirtyWorkTree" || /local changes to the following files would be overwritten|untracked working tree files would be overwritten/i.test(said))
    return { text: "عندك تغييرات لم تُودع في ملفات سيغيّرها السحب. أودعها أولًا ثم اسحب.", action: "changes" };
  if (/refusing to merge unrelated histories/.test(said))
    return { text: `بدأ المستودع في ${at} وحده، فلا سجل يجمعه بمشروعك. استنسخه، ثم انقل ملفاتك إليه.`, action: "clone" };
  const p = pushProblem(error, branch, github);
  return p.action === "details" ? { text: "لم يكتمل السحب. عملك كما كان.", action: "details" } : p;
}

const isGitHub = (url) => /^(https:\/\/([^@/]+@)?github\.com\/|git@github\.com:|ssh:\/\/git@github\.com\/)/i.test(url ?? "");

/** ⇒ ما فوق الحدّ ممّا سيدخل الإيداع، بمساره في المستودع. والمحذوفُ لا حجمَ له. */
function tooBig(root, paths, size = (p) => fs.statSync(p).size) {
  return paths.filter((p) => { try { return size(p) > BIG; } catch { return false; } }).map((p) => path.relative(root, p).split(path.sep).join("/"));
}

/** سطرُ ‎.gitignore‎ لملفٍّ بعينه: من الجذر، وما فيه من علاماتٍ للنمط حروفٌ لا نمط. */
const ignoreLine = (file) => "/" + file.replace(/[\\*?[\] ]/g, "\\$&");

/** ما قاله Git لمن طلب التفاصيل: مستندٌ للقراءة، فلا يُسأل عن حفظه. و‎.log‎ من اليسار، والنصُّ العاديُّ في محراب من اليمين. */
const DETAILS = "mihrab-git", texts = [];
const details = { provideTextDocumentContent: ({ path: p }) => texts[/\d+/.exec(p)] ?? "" };

class PhoneGit {
  constructor(vscode, git, { log = () => {}, run } = {}) {
    this.vscode = vscode;
    this.git = git;
    this.log = log;
    // ‏`input` يُغلق دائمًا: ما ينتظر منه شيئًا لا يعلق. وما خرج قبل أن يقرأه خطؤه في `e`.
    this.run = run ?? ((args, env, input = "") => new Promise((resolve, reject) =>
      execFile(git.git.path, args, { encoding: "utf8", maxBuffer: 1 << 26, env: { ...process.env, ...env } }, (e, out) => (e ? reject(e) : resolve(out)))
        .stdin.on("error", () => {}).end(input)));
    /** لمستان على الزرّ لا تبدآن عملين. */
    this.busy = new Set();
  }

  repository(root) {
    return this.git.repositories.find((r) => r.rootUri.fsPath === root) ?? (this.git.repositories.length === 1 && !root ? this.git.repositories[0] : null);
  }

  async once(repo, work) {
    const key = repo.rootUri.fsPath;
    if (this.busy.has(key)) return false;
    this.busy.add(key);
    try { return await work(); } finally { this.busy.delete(key); }
  }

  /** ⇒ ما يقوله Git في هذا المستودع. وبلا جوابٍ أو بخطأٍ: ليس فيه. */
  async git1(repo, ...args) { return (await this.run(["-C", repo.rootUri.fsPath, ...args]).catch(() => "")).trim(); }

  /**
   * الدخولُ إلى GitHub قبل Git: من ألغاه هنا لا يسأله Git عن اسمٍ وكلمةِ سرّ. ⇒ الجلسة، أو undefined
   * ‏"new" لمن رفض GitHub دخولَه المحفوظ: بغيرها تعود الجلسةُ المرفوضةُ نفسُها.
   */
  async session(ask) {
    try {
      const how = ask === "new" ? { forceNewSession: true } : ask ? { createIfNone: true } : { silent: true };
      return await this.vscode.authentication.getSession("github", ["repo", "workflow", "user:email", "read:user"], how);
    } catch (e) {
      this.log(`الدخول: ${e?.message ?? e}`);
      return undefined;
    }
  }

  /** ⇒ هل يُعرف مَن يودع. ويُسأل مرّةً لكلّ المشاريع. */
  async identity(repo, again = false) {
    // لا repo.getConfig: تقرأ ما في المشروع وحدَه، وما نحفظه لكلّ المشاريع.
    const known = (key) => this.git1(repo, "config", "--get", key);
    const name = await known("user.name"), email = await known("user.email");
    if (!again && name && email) return true;
    const account = (await this.session(again))?.account; // من رُفض بريدُه دخل من قبل، وقد لا يكون أذن لإضافتنا بعد
    const ask = (prompt, value, validateInput) => this.vscode.window.showInputBox({ prompt, value, ignoreFocusOut: true, validateInput });
    let who = name;
    if (!name) {
      who = (await ask(ASK.name, account?.label ?? "", (t) => (t.trim() ? undefined : ASK.name)))?.trim();
      if (!who) return false;
    }
    const hidden = hiddenEmail(account), what = [hidden ? ASK.hidden : ASK.email, again && ASK.unsent].filter(Boolean).join(" ");
    const mail = (await ask(what, hidden || (again ? "" : email), (t) => (validEmail(t) ? undefined : ASK.badEmail)))?.trim();
    if (!mail) return false;
    if (who !== name) await this.run(["config", "--global", "user.name", who]);
    await this.run(["config", "--global", "user.email", mail]);
    // بريدٌ كُتب في المشروع وحدَه يغلب العامّ، فيبقى الرفضُ بعد تغييره.
    if ((await known("user.email")) !== mail) await repo.setConfig("user.email", mail);
    return true;
  }

  /** ⇒ هل أُودع. الوصفُ من حقل المستودع، ويمسحه المنبعُ حين ينجح. */
  commit(root) {
    const repo = this.repository(root);
    if (!repo) return Promise.resolve(false);
    return this.once(repo, async () => {
      const { state } = repo, message = repo.inputBox.value.trim();
      if (!message || state.mergeChanges.length) return false;
      const staged = state.indexChanges.length > 0;
      const entering = staged ? state.indexChanges : [...state.workingTreeChanges, ...(state.untrackedChanges ?? [])];
      const merging = fs.existsSync(path.join(repo.rootUri.fsPath, ".git", "MERGE_HEAD")); // دمجٌ حُلَّ بما كان عندك لا يغيّر ملفًّا، وإيداعُه يُنهيه
      if (!entering.length && !merging) return false;
      if (!(await this.identity(repo))) return false;
      const all = entering.map((c) => (c.renameUri ?? c.uri).fsPath), big = tooBig(repo.rootUri.fsPath, all);
      const left = big.length ? await this.askBig(repo, big, all, staged) : { staged };
      if (!left) return false;
      try {
        await repo.commit(message, left.staged ? {} : { all: true });
        return true;
      } catch (e) {
        this.later("لم يُودع. ملفاتك كما هي.", { text: "", action: "details" }, e, repo);
        return false;
      }
    });
  }

  /** ⇒ {staged} لما يُودع بعد الجواب، أو undefined: لا يُودع شيء. */
  async askBig(repo, big, entering, staged) {
    const { window } = this.vscode, one = big.length === 1, names = big.map((f) => iso(path.posix.basename(f))).join("، ");
    const leave = one ? "استثنه" : "استثنها", keep = one ? "أودعه على الهاتف فقط" : "أودعها على الهاتف فقط";
    const said = await window.showWarningMessage(plain(one ? `${names} أكبر من 100 م.ب، وGitHub لا يقبله.` : `ملفات أكبر من 100 م.ب، وGitHub لا يقبلها: ${names}.`), { modal: true, detail: one ? "إن أودعته فلن يُدفع هذا الإيداع ولا ما بعده." : "إن أودعتها فلن يُدفع هذا الإيداع ولا ما بعده." }, leave, keep);
    if (said === keep) return { staged };
    if (said !== leave) return undefined;
    const root = repo.rootUri.fsPath, tracked = (await this.git1(repo, "-c", "core.quotePath=false", "ls-tree", "-r", "--name-only", "HEAD")).split("\n");
    // ما يتابعه Git من قبل لا يخرج بـ‎.gitignore‎: يبقى تغييرًا لم يُودع.
    const fresh = big.filter((f) => !tracked.includes(f)), ignore = path.join(root, ".gitignore");
    if (fresh.length) {
      const now = fs.existsSync(ignore) ? fs.readFileSync(ignore, "utf8") : "";
      fs.writeFileSync(ignore, `${now}${now && !now.endsWith("\n") ? "\n" : ""}${fresh.map(ignoreLine).join("\n")}\n`);
    }
    const out = big.map((f) => path.join(root, f)), rest = entering.filter((p) => !big.includes(path.relative(root, p).split(path.sep).join("/")));
    if (staged) await repo.revert(out);
    else if (rest.length || fresh.length) await repo.add(fresh.length ? [...new Set([...rest, ignore])] : rest);
    await repo.status();
    if (rest.length || (!staged && fresh.length)) return { staged: true };
    void window.showInformationMessage(plain(one ? "استُثني الملف، فلم يبق ما يُودع." : "استُثنيت الملفات، فلم يبق ما يُودع."));
    return undefined;
  }

  /** الخادمُ الذي يُدفع إليه الفرع. */
  remote(repo) {
    const { remotes, HEAD } = repo.state;
    return remotes.find((r) => r.name === (HEAD?.upstream?.remote ?? "origin")) ?? remotes[0];
  }

  /** ⇒ هل يُدفع إلى GitHub: برسالةٍ تسمّيه، ودخولٍ إليه. */
  toGitHub(repo) { const r = this.remote(repo); return !!r && isGitHub(r.pushUrl ?? r.fetchUrl); }

  /** أوّلُ كلِّ رسالةٍ ما دام في الهاتف إيداعٌ لم يُدفع، ولو وقف العملُ قبل الدفع. */
  safe(repo) { const { HEAD } = repo.state; return HEAD?.upstream && !HEAD.ahead ? "" : SAFE; }

  /** ⇒ هل وصل. يسحب ما في الخادم ويدمجه ثمّ يدفع. */
  sync(root) {
    const repo = this.repository(root);
    if (!repo) return Promise.resolve(false);
    return this.once(repo, async () => {
      const remote = this.remote(repo), github = this.toGitHub(repo);
      if (github && !(await this.session(true))) return false;
      let step = "pull";
      try {
        if (!remote) { step = "push"; await this.vscode.commands.executeCommand("github.publish"); return false; }
        await repo.fetch({ remote: remote.name });
        // فرعٌ لم يُربط بعدُ وفي الخادم مثلُه (مستودعٌ أُنشئ ومعه README): بلا ربطٍ لا يُعرف أنّ فيه جديدًا، فيُرفض كلُّ دفع.
        const here = repo.state.HEAD?.name;
        if (here && !repo.state.HEAD.upstream && (await this.git1(repo, "rev-parse", "--verify", "-q", `refs/remotes/${remote.name}/${here}`))) {
          await repo.setBranchUpstream(here, `${remote.name}/${here}`);
          await repo.status();
        }
        if (repo.state.HEAD?.behind) {
          if (!(await this.identity(repo))) return false; // الدمجُ إيداع
          await repo.pull();
        }
        step = "push";
        const { HEAD } = repo.state, up = HEAD?.upstream;
        // بالخادم والفرع دائمًا: بلا اسميهما لا يصل الرفضُ إلى إضافة GitHub.
        if (!up) await repo.push(remote.name, HEAD?.name, true);
        else if (HEAD.ahead) await repo.push(up.remote, up.name === HEAD.name ? HEAD.name : `${HEAD.name}:${up.name}`);
        // ما عالجته إضافةُ GitHub (لا إذن، أو سرٌّ في الشيفرة) يعود بلا خطأ، ولم يُدفع.
        return !!repo.state.HEAD?.upstream && !repo.state.HEAD.ahead;
      } catch (e) {
        const branch = repo.state.HEAD?.name ?? "";
        this.later(this.safe(repo), (step === "pull" ? pullProblem : pushProblem)(e, branch, !remote || github), e, repo);
        return false;
      }
    });
  }

  /** دفعٌ من قوائم المنبع لا من زرّنا. وما لإضافة GitHub (لا إذن، وسرٌّ في الشيفرة) يبقى لها. */
  async handlePushError(repo, _remote, _refspec, error) {
    if (this.busy.has(repo.rootUri.fsPath) || error?.gitErrorCode === "PermissionDenied" || /\bGH009\b/.test(error?.stderr ?? "")) return false;
    this.later(SAFE, pushProblem(error, repo.state.HEAD?.name ?? "", this.toGitHub(repo)), error, repo);
    return !!repo.state.HEAD?.upstream; // أوّلُ دفعٍ من «نشر»: من قال له «عولج» قال هو «نُشر»
  }

  /** بعد أن ينتهي العملُ لا فيه: ما دامت الرسالةُ مفتوحةً لا يتعطّل الزرّ. */
  later(first, problem, error, repo) {
    setTimeout(() => this.say(first, problem, error, repo).catch((x) => this.log(String(x))), 0);
  }

  /** تقول السببَ، ويفعل زرُّها الحلَّ. */
  async say(first, problem, error, repo) {
    const { window, commands, workspace, Uri } = this.vscode;
    let { action, then } = problem;
    if (action === "undo" && !(await this.inLast(repo, problem))) { action = "details"; then = ""; }
    this.log(`${error?.gitErrorCode ?? ""} ${error?.stderr ?? error?.message ?? error}`);
    const button = ACTIONS[action];
    if ((await window.showErrorMessage(plain([first, problem.text, then].filter(Boolean).join(" ")), button, LATER)) !== button) return;
    switch (action) {
      // من المنبع: يعيد الملفّاتِ إلى التغييرات، والوصفَ إلى حقله.
      case "undo": await commands.executeCommand("git.undoCommit", repo.rootUri); break;
      case "email": {
        const old = await this.git1(repo, "config", "--get", "user.email");
        if ((await this.identity(repo, true)) && (await this.newEmail(repo, old))) await this.sync(repo.rootUri.fsPath);
        break;
      }
      case "branch": await commands.executeCommand("git.branch", repo.rootUri); break;
      case "login": if (await this.session("new")) await this.sync(repo.rootUri.fsPath); break;
      case "sync": case "retry": await this.sync(repo.rootUri.fsPath); break;
      case "clone": await commands.executeCommand(COMMANDS.clone); break;
      case "files": case "changes": await commands.executeCommand("workbench.view.scm"); break;
      default: {
        const n = texts.push([error?.stderr, error?.stdout, error?.message].filter(Boolean).join("\n")) - 1;
        await window.showTextDocument(await workspace.openTextDocument(Uri.from({ scheme: DETAILS, path: `/Git-${n}.log` })), { preview: true });
      }
    }
  }

  /** التراجعُ يحلّ المشكلةَ حين يكون سببُها في آخر إيداعٍ وحدَه. */
  async inLast(repo, { file, commits }) {
    const head = await this.git1(repo, "rev-parse", "HEAD");
    // وملفٌّ في إيداعين لم يُدفعا يبقى في أوّلهما بعد التراجع.
    if (file) return (await this.git1(repo, "rev-list", "HEAD", "--not", "--remotes", "--", `:(literal)${file}`)) === head;
    return !!commits?.length && commits.every((c) => c === head);
  }

  /**
   * ⇒ هل كُتب ما لم يُدفع من إيداعاته ببريده الجديد، بوصفها وتاريخها وملفّاتها كما هي: التراجعُ عن آخرها وحدَه يُبقي البريدَ القديمَ
   * في ما قبله، فيُرفض الدفعُ كلَّ مرّة. ولا يُمسّ ملفٌّ في المشروع، ولا ما في الخادم، ولا بريدُ غيره: مؤلِّفًا كان أو مُودِعًا.
   * والفرعُ الحاليُّ وحدَه: ما لم يُدفع في فرعٍ آخر يُسأل عنه حين يُدفع.
   */
  async newEmail(repo, old) {
    while (this.busy.has(repo.rootUri.fsPath)) await new Promise((r) => setTimeout(r, 200)); // عملٌ آخرُ جارٍ: ينتظره، فقد طُلب التغييرُ وحُفظ البريد
    return this.once(repo, async () => {
      try {
        const at = ["-C", repo.rootUri.fsPath], [mail, me] = [await this.git1(repo, "config", "--get", "user.email"), await this.git1(repo, "config", "--get", "user.name")];
        const own = (name, email) => (email === old || name === me ? mail : email);
        const head = (await this.run([...at, "rev-parse", "HEAD"])).trim(), made = new Map();
        for (const line of (await this.run([...at, "rev-list", "--reverse", "--topo-order", "--parents", "HEAD", "--not", "--remotes"])).split("\n").filter(Boolean)) {
          const [id, ...parents] = line.split(" ");
          const [tree, an, ae, ad, cn, ce, cd, ...body] = (await this.run([...at, "show", "-s", "--format=%T%x00%an%x00%ae%x00%aI%x00%cn%x00%ce%x00%cI%x00%B", id])).split("\0");
          const author = own(an, ae), committer = own(cn, ce);
          if (author === ae && committer === ce && !parents.some((p) => made.has(p))) continue; // لا شيءَ فيه يتغيّر، فيبقى هو نفسَه
          const now = await this.run([...at, "commit-tree", tree, ...parents.flatMap((p) => ["-p", made.get(p) ?? p]), "-F", "-"],
            { GIT_AUTHOR_NAME: an, GIT_AUTHOR_EMAIL: author, GIT_AUTHOR_DATE: ad, GIT_COMMITTER_NAME: cn, GIT_COMMITTER_EMAIL: committer, GIT_COMMITTER_DATE: cd }, body.join("\0").slice(0, -1));
          made.set(id, now.trim());
        }
        if (made.has(head)) await this.run([...at, "update-ref", "-m", "mihrab: email", "HEAD", made.get(head), head]);
      } catch (e) {
        this.later(SAFE, { text: "ولم يتغيّر البريد فيه.", action: "details" }, e, repo);
        return false;
      }
      await repo.status().catch(() => {}); // كُتب البريد، والدفعُ بعده يقرأ الحالَ من جديد
      return true;
    });
  }

  /** ⇒ هل بدأ السجلّ. ولا يبدأ في مجلّد المشاريع نفسِه: كانت تصير كلُّها مستودعًا واحدًا. */
  async init(folder, projects) {
    if (!folder || (projects && path.resolve(folder.fsPath) === path.resolve(projects))) return false;
    return !!(await this.git.init(folder, { defaultBranch: "main" }));
  }

  async clone(projects) { await this.vscode.commands.executeCommand("git.clone", undefined, projects); }
}

/** مجلّدُ المشاريع في تطبيق أندرويد. وفي غيره لا يُعرف. */
const projectsFolder = (env = process.env) => (env.MIHRAB_USR && env.HOME ? path.join(env.HOME, "projects") : undefined);

function activatePhoneGit(vscode, context, log, env = process.env) {
  let made;
  const phone = () => (made ??= (async () => {
    const ext = vscode.extensions.getExtension("vscode.git");
    const api = ext && (ext.isActive ? ext.exports : await ext.activate()).getAPI(1);
    if (!api) return undefined; // مجلّدٌ لم يُوثَق به بعد: يُسأل عنها ثانيةً مع الأمر التالي
    const phoneGit = new PhoneGit(vscode, api, { log });
    // في تطبيق أندرويد وحدَه: على الحاسوب رسائلُ المنبع كما هي.
    if (env.MIHRAB_USR) context.subscriptions.push(api.registerPushErrorHandler(phoneGit));
    return phoneGit;
  })().catch((e) => { log(`git: ${e?.message ?? e}`); }).then((p) => { if (!p) made = undefined; return p; }));
  const on = (id, work) => vscode.commands.registerCommand(id, async (arg) => { const p = await phone(); return p ? work(p, arg) : false; });
  context.subscriptions.push(
    vscode.workspace.registerTextDocumentContentProvider(DETAILS, details),
    on(COMMANDS.commit, (p, root) => p.commit(root)),
    on(COMMANDS.sync, (p, root) => p.sync(root)),
    on(COMMANDS.init, (p) => p.init(vscode.workspace.workspaceFolders?.[0]?.uri, projectsFolder(env))),
    on(COMMANDS.clone, (p) => p.clone(projectsFolder(env))),
  );
  if (env.MIHRAB_USR) {
    void phone();
    // [T651] الامتدادُ يعمل قبل الثقة بالمجلّد ولا إضافةَ git حينئذ. فإن لم تُطلب ثانيةً حين تحضر قالت قوائمُ المنبع أوّلَ رفضٍ برسالته.
    context.subscriptions.push(vscode.extensions.onDidChange(() => void phone()));
  }
}

module.exports = { activatePhoneGit, PhoneGit, COMMANDS, ASK, SAFE, ACTIONS, LATER, hiddenEmail, validEmail, pushProblem, pullProblem, tooBig, ignoreLine, isGitHub, projectsFolder };
