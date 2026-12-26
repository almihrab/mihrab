/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — ما يشغّل الملفّ: طرفيّةٌ حقيقيّةٌ ليس فيها إلّا هو (الطبقة 3) [PHN-01 · T365].
 *
 *  لا داخل صدفةٍ يُكتب فيها: فيُعرف متى انتهى وبأيّ رمز، ولا يُقرأ ذلك من نصّها. والواجهةُ (‏mihrabRunView.ts) لا تعرف إلّا ‏IMihrabRunner،
 *  فما لا يشغّل عمليّاتٍ (آيفون) يكتب مشغّلَه ويترك الواجهةَ كما هي. ويستورده ‏mihrabRunView.ts وحدَه، وهي في نسخة المتصفّح.
 *--------------------------------------------------------------------------------------------*/

import { mainWindow } from '../../../../base/browser/window.js';
import { disposableTimeout } from '../../../../base/common/async.js';
import { Codicon } from '../../../../base/common/codicons.js';
import { Emitter, Event } from '../../../../base/common/event.js';
import { Disposable, IDisposable, MutableDisposable } from '../../../../base/common/lifecycle.js';
import { generateUuid } from '../../../../base/common/uuid.js';
import { InstantiationType, registerSingleton } from '../../../../platform/instantiation/common/extensions.js';
import { createDecorator } from '../../../../platform/instantiation/common/instantiation.js';
import { IShellLaunchConfig, ITerminalLaunchError } from '../../../../platform/terminal/common/terminal.js';
import { ITerminalConfigurationService, ITerminalInstance, ITerminalService } from '../../terminal/browser/terminal.js';
import { commandLine, endOf, IRunCommand, isRunning, keepOutput, lastLine, plainOutput, RunState } from './mihrabRun.js';

/** ما يُمهَل البرنامجُ بعد ‏Ctrl+C قبل أن يُنهى. */
const STOP_AFTER = 2000;

/**
 * من قُتل بإشارةٍ يقول عنه المنبعُ «0»، فيبدو أنّه نجح. وبهذا يُعرف: 128 ورقمُ الإشارة. و‏127 بلا كلمةٍ لبرنامجٍ ليس هنا. وبلا ‏trap
 * تموت الصدفةُ معه بـ‏Ctrl+C فيضيع رمزُه. وما تقوله هي عمّن قُتل (‏«line 1: Killed») لا يُطبع بين كلامه.
 */
const START = 'command -v -- "$0" > /dev/null || exit 127; trap : INT; exec 3>&2 2> /dev/null; "$0" "$@" 2>&3 3>&-; exit $?', NOT_HERE = 127;

/** علامةُ البرنامج في بيئته، وفي المتصفّح ما دام يعمل. */
const MARK = 'MIHRAB_RUN';

/** برنامجٌ شُغّل، حيًّا كان أو انتهى. */
export interface IMihrabRun extends IDisposable {
	readonly command: IRunCommand;
	/** اسمُ الملفّ وحدَه. */
	readonly name: string;
	readonly state: RunState;
	readonly exitCode: number | undefined;
	readonly ms: number | undefined;
	/** آخرُ ما كتبه، بلا ألوان. */
	readonly output: string;
	/** آخرُ سطرٍ منه فيه شيء. */
	readonly last: string;
	/** لم يبدأ أصلًا، وهذا سببُه. */
	readonly notStarted: string | undefined;
	/** بدأ يتوقّف أو انتهى. */
	readonly onDidChange: Event<void>;
	/** كتب شيئًا. وقد يكتب مئاتِ المرّات في الثانية، فلا يُعاد به تخطيطُ الشاشة. */
	readonly onDidWrite: Event<void>;
	/** يعرض ناتجَه هنا، وبهذا القياس. */
	show(host: HTMLElement): void;
	hide(): void;
	/** يأخذ المؤشّرَ ليُكتب له. */
	type(): void;
	/** أوّلَ مرّةٍ يطلب منه أن يقف، وفي الثانية يُنهيه وما ولّده. */
	stop(): void;
}

export const IMihrabRunner = createDecorator<IMihrabRunner>('mihrabRunner');

export interface IMihrabRunner {
	readonly _serviceBrand: undefined;
	/** أفي هذه النسخة ما يشغّل برنامجًا؟ لا في متصفّحٍ بلا خادم. */
	readonly available: boolean;
	readonly onDidChangeAvailable: Event<void>;
	start(command: IRunCommand): Promise<IMihrabRun>;
	/** ينهي ما بقي يعمل من صفحةٍ أُعيد تحميلُها: لا زرَّ له في الجديدة، وقد يمسك منفذًا. */
	endLeftover(): void;
}

class TerminalRun extends Disposable implements IMihrabRun {

	private readonly _onDidChange = this._register(new Emitter<void>());
	readonly onDidChange = this._onDidChange.event;
	private readonly _onDidWrite = this._register(new Emitter<void>());
	readonly onDidWrite = this._onDidWrite.event;

	state: RunState = 'running';
	exitCode: number | undefined;
	ms: number | undefined;
	notStarted: string | undefined;
	readonly name: string;

	private raw = '';
	private started = performance.now();
	private readonly killing = this._register(new MutableDisposable());

	constructor(
		readonly command: IRunCommand,
		private readonly instance: ITerminalInstance,
		private readonly configurationService: ITerminalConfigurationService,
		private readonly killAll: (pid: number | undefined) => void,
		private readonly forget: () => void,
	) {
		super();
		this.name = command.args[command.args.length - 1].replace(/^.*\//, '');
		instance.processReady.then(() => { this.started = performance.now(); });
		this._register(instance.onData(data => {
			this.raw = keepOutput(this.raw, data);
			this._onDidWrite.fire();
		}));
		this._register(instance.onExit(exit => this.ended(exit)));
		this._register(instance.onDisposed(() => this.ended(undefined)));
	}

	get output(): string {
		return plainOutput(this.raw);
	}

	get last(): string {
		return lastLine(plainOutput(this.raw.slice(-4096)));
	}

	private ended(exit: number | ITerminalLaunchError | undefined): void {
		if (!isRunning(this.state)) {
			return;
		}
		this.killing.clear();
		if (typeof exit === 'object') {
			this.notStarted = exit.message;
		} else if (exit === NOT_HERE && !this.raw) {
			this.notStarted = this.command.executable;
		} else {
			this.ms = performance.now() - this.started;
		}
		this.exitCode = typeof exit === 'object' ? exit.code : exit;
		const stopped = this.state === 'stopping';
		this.state = endOf(this.state, typeof exit === 'object' ? exit.code ?? 1 : exit);
		if (stopped) {
			this.kill(); // ما ولّده ولم يقف معه
		}
		if (exit !== undefined) {
			this.forget(); // وإلّا فقد أُغلقت الصفحةُ وهو يعمل
		}
		// المنبعُ يكتب بعد هذا «انتهت العمليّةُ برمز كذا»، والعنوانُ يقوله. ويغلقها بأوّل مفتاح، والناتجُ يُقرأ ولا يُكتب فيه.
		const xterm = this.instance.xterm?.raw;
		if (xterm) {
			if (xterm.textarea) {
				xterm.textarea.disabled = true;
			}
			const write = xterm.write;
			xterm.write = () => { };
			mainWindow.setTimeout(() => { xterm.write = write; }, 0);
		}
		this._onDidChange.fire();
	}

	show(host: HTMLElement): void {
		// يقيس به المنبعُ الحرف، ولا يعرف موضعًا غيرَ لوحته، وقد لا تُفتح أبدًا.
		this.configurationService.setPanelContainer(host);
		this.instance.attachToElement(host);
		this.instance.setVisible(true);
		this.instance.layout({ width: host.clientWidth, height: host.clientHeight });
	}

	hide(): void {
		this.instance.setVisible(false);
	}

	type(): void {
		this.instance.focus(true);
	}

	stop(): void {
		if (this.state === 'running') {
			this.state = 'stopping';
			this.instance.sendText('\x03', false);
			this.killing.value = disposableTimeout(() => this.kill(), STOP_AFTER);
			this._onDidChange.fire();
		} else if (this.state === 'stopping') {
			this.kill();
		}
	}

	private kill(): void {
		this.killAll(this.instance.processId);
	}

	override dispose(): void {
		if (isRunning(this.state)) {
			this.kill();
		}
		this.instance.dispose();
		super.dispose();
	}
}

class TerminalRunner implements IMihrabRunner {

	declare readonly _serviceBrand: undefined;

	constructor(
		@ITerminalService private readonly terminalService: ITerminalService,
		@ITerminalConfigurationService private readonly configurationService: ITerminalConfigurationService,
	) { }

	get onDidChangeAvailable(): Event<void> {
		return this.terminalService.onDidRegisterProcessSupport;
	}

	get available(): boolean {
		return this.terminalService.isProcessSupportRegistered;
	}

	async start(command: IRunCommand): Promise<IMihrabRun> {
		const mark = generateUuid();
		mainWindow.localStorage.setItem(MARK, mark); // قبل أن يبدأ، وفي الحال: لا ينتظر من يُغلق الصفحة
		const instance = await this.create({
			executable: 'bash', args: ['-c', START, command.executable, ...command.args], cwd: command.cwd, name: 'تشغيل', icon: Codicon.play, waitOnExit: true, env: { [MARK]: mark },
			initialText: `\x1b[90m$ ${commandLine(command)}\x1b[39m`,
		});
		return new TerminalRun(command, instance, this.configurationService, pid => this.killAll(mark, pid), () => {
			if (mainWindow.localStorage.getItem(MARK) === mark) {
				mainWindow.localStorage.removeItem(MARK);
			}
		});
	}

	/** لا تُستعاد بعد إعادة التحميل، ولا تظهر بين طرفيّات صاحبها. */
	private create(config: IShellLaunchConfig): Promise<ITerminalInstance> {
		return this.terminalService.createTerminal({ config: { ...config, hideFromUser: true, isTransient: true, ignoreShellIntegration: true }, skipContributedProfileCheck: true });
	}

	endLeftover(): void {
		const mark = mainWindow.localStorage.getItem(MARK);
		if (mark) {
			mainWindow.localStorage.removeItem(MARK);
			this.killAll(mark, undefined);
		}
	}

	/**
	 * بإشارةٍ لا تُهمَل، والمنبعُ لا يرسلها إلّا إلى البرنامج وحدَه. والصدفةُ التي تشغّله أوّلُ عمليّةٍ في طرفيّته، فرقمُها رقمُ مجموعته. وما خرج منها
	 * يُعرف بعلامةٍ ورثها في بيئته. ويُعاد البحثُ إن وُجد شيء: قد يولّد غيرَه والبحثُ جارٍ. ولا ‏/proc في macOS، فتكفيه المجموعة.
	 */
	private killAll(mark: string, pid: number | undefined): void {
		const group = pid === undefined ? '' : `kill -KILL -- -${pid} 2>/dev/null; `;
		this.create({ executable: 'bash', args: ['-c', `${group}for i in 1 2 3; do f=; for e in /proc/[0-9]*/environ; do p=\${e#/proc/}; grep -qs '${MARK}=${mark}' "$e" && kill -KILL "\${p%/environ}" && f=1; done; [ "$f" ] || break; done; true`] });
	}
}

registerSingleton(IMihrabRunner, TerminalRunner, InstantiationType.Delayed);
