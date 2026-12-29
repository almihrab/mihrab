/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — تطبيقُ أندرويد ولوحةُ المفاتيح موصولَين بالمنضدة (الطبقة 3) [PHN-01 · T394].
 *
 *  يستورده ‏workbench.web.main.ts وحدَه (‏build/patch_phone_mode.py)، ولا يفعل شيئًا على غير جهازٍ محمول. والمنطقُ في
 *  ‏mihrabShell.ts.
 *--------------------------------------------------------------------------------------------*/

import { addDisposableListener, EventType, getActiveElement, isEditableElement, isHTMLElement } from '../../base/browser/dom.js';
import { mainWindow } from '../../base/browser/window.js';
import { CancellationError } from '../../base/common/errors.js';
import { Emitter, Event } from '../../base/common/event.js';
import { Disposable } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { IContextKey, IContextKeyService, RawContextKey } from '../../platform/contextkey/common/contextkey.js';
import { IContextMenuService, IContextViewService } from '../../platform/contextview/browser/contextView.js';
import { IDialogService } from '../../platform/dialogs/common/dialogs.js';
import { InstantiationType, registerSingleton } from '../../platform/instantiation/common/extensions.js';
import { createDecorator } from '../../platform/instantiation/common/instantiation.js';
import { IQuickInputService } from '../../platform/quickinput/common/quickInput.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { TerminalService } from '../contrib/terminal/browser/terminalService.js';
import { DialogService } from '../services/dialogs/common/dialogService.js';
import { AUX_WINDOW_GROUP } from '../services/editor/common/editorService.js';
import { IWorkbenchLayoutService } from '../services/layout/browser/layoutService.js';
import { phoneMenuBack } from './mihrabMenuSheet.js';
import { BackActions, BackRank, BrowserBack, ICloseWatcher, IExported, KEYBOARD_CLASS, KEYBOARD_CONTEXT, KeyboardGuess, opensDetachedWindow, parseShellMessage, SHELL_HELLO, TypingIntent } from './mihrabShell.js';

export const MihrabKeyboardContext = new RawContextKey<boolean>(KEYBOARD_CONTEXT, false, true);

/** أفي تطبيق أندرويد نحن؟ */
export const MihrabAppContext = new RawContextKey<boolean>('mihrabApp', false, true);

/** نسبةُ خطّ النظام في آخر فتح: التطبيقُ يخبر بها بعد أن تُرسم الصفحة، فبلا هذا يقفز الخطُّ عند كلّ فتح. */
const FONT_SCALE_KEY = 'mihrab.fontScale';

/** ما يُكتب به في المحرّر بالطريقتين، وفي الطرفيّة. لا حقولُ البحث وإعادةِ التسمية: من فتحها يريد أن يكتب. */
const TEXT_INPUT = '.native-edit-context, .inputarea, .xterm-helper-textarea';

/** وما يُلمس منهما ليُكتب فيه. لا شريطُ البحث وأزرارُه فوق المحرّر. */
const TEXT_AREA = '.monaco-editor .editor-scrollable, .xterm-screen';

/** القائمةُ وما حولها: من كان يكتب وفتحها يكمل بعدها، اختار منها أو أغلقها. */
const MENU = '.context-view, .shadow-root-host';

export const IMihrabShellService = createDecorator<IMihrabShellService>('mihrabShellService');

export interface IMihrabShellService {
	readonly _serviceBrand: undefined;
	/** لوحةُ مفاتيح الشاشة مفتوحة. */
	readonly keyboard: boolean;
	readonly onDidChangeKeyboard: Event<boolean>;
	/** نسبةُ خطّ النظام كما اختارها المستخدمُ في إعدادات الهاتف. و1 في المتصفّح: لا يخبر بها. */
	readonly fontScale: number;
	readonly onDidChangeFontScale: Event<number>;
	/** ما يغلقه زرُّ الرجوع، في التطبيق وفي المتصفّح. */
	readonly back: BackActions;
	/** نقرةُ اهتزازٍ خفيفة، إن سمح بها النظام. */
	tap(): void;
	/** داخل التطبيق: وصلت قناتُه. ولا يُعرف إلّا بعد وصولها، فيُنتظر الحدث [T399]. */
	readonly app: boolean;
	readonly onDidConnect: Event<void>;
	/** أُجيب ضغطٌ مطوّلٌ على النصّ: رفعُ الإصبع بعده لا يفتح لوحةَ المفاتيح. */
	held(): void;
	/** ما سيأخذ المؤشّرَ الآن يُقرأ ولا يُكتب فيه: لا يفتح لوحةَ المفاتيح ولو كان صاحبُه يكتب قبله. */
	read(): void;
	/** زرٌّ يُلمس ليُكتب بعده: يؤذن للوحة المفاتيح أن تُفتح لما سيأخذ المؤشّر. */
	type(): void;
	/** يسأل النظامُ أين، ثمّ ينسخ التطبيقُ إلى هناك: ملفًّا كما هو، أو ‏ZIP. في التطبيق وحدَه. */
	export(paths: readonly string[], zip: boolean, name: string): Promise<IExported>;
}

export class MihrabShellService extends Disposable implements IMihrabShellService {

	declare readonly _serviceBrand: undefined;

	private readonly _onDidChangeKeyboard = this._register(new Emitter<boolean>());
	readonly onDidChangeKeyboard = this._onDidChangeKeyboard.event;
	private readonly _onDidChangeFontScale = this._register(new Emitter<number>());
	readonly onDidChangeFontScale = this._onDidChangeFontScale.event;
	private readonly _onDidConnect = this._register(new Emitter<void>());
	readonly onDidConnect = this._onDidConnect.event;

	readonly back = new BackActions(any => {
		this.send({ type: 'back', any });
		this.browserBack.set(any && !this.port);
	});
	private readonly browserBack = new BrowserBack(() => {
		const { CloseWatcher } = mainWindow as unknown as { CloseWatcher?: new () => ICloseWatcher };
		return CloseWatcher && new CloseWatcher();
	}, () => this.back.run());
	keyboard = false;
	fontScale = 1;

	/** منفذُ التطبيق، أو لا شيءَ في المتصفّح. */
	private port: MessagePort | undefined;
	/** من سأل عن الحافظة وينتظر جوابَ التطبيق. */
	private readonly pastes = new Map<number, (text: string) => void>();
	/** ومن ينتظر نسخةً تُكتب خارج التطبيق. */
	private readonly exports = new Map<number, (done: IExported) => void>();
	private asked = 0;
	private readonly guess = new KeyboardGuess();
	private readonly intent = new TypingIntent();
	/** بدءُ اللمسة القائمة على النصّ. */
	private touch: PointerEvent | undefined;

	constructor() {
		super();
		if (!isMobile) {
			return;
		}

		this.fontScale = Number(mainWindow.localStorage.getItem(FONT_SCALE_KEY)) || 1;
		this._register(addDisposableListener(mainWindow, 'message', (e: MessageEvent) => this.connect(e)));
		const measure = () => this.measure();
		this._register(addDisposableListener(mainWindow.visualViewport ?? mainWindow, EventType.RESIZE, measure));
		this._register(addDisposableListener(mainWindow, EventType.FOCUS_IN, e => {
			this.allowKeyboard(e.target);
			measure();
		}));
		this._register(addDisposableListener(mainWindow, EventType.FOCUS_OUT, measure));
		this._register(addDisposableListener(mainWindow, EventType.POINTER_DOWN, e => {
			const target = isHTMLElement(e.target) ? e.target : undefined;
			this.touch = target?.closest(TEXT_AREA) ? e : undefined;
			if (!this.touch && !this.keyboard && !target?.closest(MENU)) {
				this.intent.elsewhere();
			}
		}, true));
		this._register(addDisposableListener(mainWindow, EventType.CONTEXT_MENU, () => { this.touch = undefined; }, true));
		// قبل أن ينقل المحرّرُ المؤشّرَ إليه، فيصله وقد أُذن له.
		this._register(addDisposableListener(mainWindow, EventType.POINTER_UP, e => {
			if (this.touch && this.intent.touched(e.timeStamp - this.touch.timeStamp, e.clientX - this.touch.clientX, e.clientY - this.touch.clientY)) {
				this.allowKeyboard(getActiveElement());
			}
			this.touch = undefined;
		}, true));
		measure();
	}

	get app(): boolean {
		return !!this.port;
	}

	tap(): void {
		this.send({ type: 'tap' }); // لا في المتصفّح: اهتزازُه لا يتبع إعدادَ النظام
	}

	held(): void {
		this.touch = undefined;
	}

	read(): void {
		this.intent.elsewhere();
	}

	type(): void {
		this.intent.typing = true;
		this.allowKeyboard(getActiveElement());
	}

	export(paths: readonly string[], zip: boolean, name: string): Promise<IExported> {
		return new Promise(resolve => {
			this.exports.set(++this.asked, resolve);
			this.send({ type: 'export', id: this.asked, paths, zip, name });
		});
	}

	private send(message: object): void {
		this.port?.postMessage(JSON.stringify(message));
	}

	private connect(e: MessageEvent): void {
		// رسالةُ التطبيق وحدَها بلا مُرسِلٍ ولا أصل. وما يرسله إطارٌ (صفحةُ إضافة) يحمل أصلَه ولو أُزيل قبل أن تصل فخلت من المُرسِل.
		if (e.data !== SHELL_HELLO || e.source !== null || e.origin !== '' || !e.ports[0]) {
			return;
		}
		// لا يأذن WebView لصفحةٍ بقراءة الحافظة ولا يسأل عنها، فيقرؤها التطبيق. والاستبدالُ هنا لا في خدمة الحافظة، ليشمل من
		// يقرأ من المتصفّح مباشرة. وتبلغه الإضافاتُ كذلك، كما في نسخة سطح المكتب.
		mainWindow.navigator.clipboard.readText = () => new Promise(resolve => {
			this.pastes.set(++this.asked, resolve);
			this.send({ type: 'paste', id: this.asked });
		});
		this.pastes.forEach(answer => answer('')); // سُئل التطبيقُ على منفذٍ أُغلق
		this.pastes.clear();
		this.port?.close();
		this.port = e.ports[0];
		this.browserBack.set(false); // الرجوعُ للتطبيق من الآن
		this._onDidConnect.fire(); // صار ‏app صادقًا: يرسم التنقّلُ وجهاتِ التطبيق [T399]
		this.port.onmessage = m => this.receive(m.data);
		this.send({ type: 'ready' });
		this.send({ type: 'back', any: this.back.any });
		this.allowKeyboard(getActiveElement()); // محرّرٌ أخذ المؤشّرَ قبل أن يتّصل التطبيق
	}

	private receive(data: unknown): void {
		const m = parseShellMessage(data);
		if (m?.type === 'back') {
			this.back.run();
		} else if (m?.type === 'clipboard') {
			this.pastes.get(m.id)?.(m.text);
			this.pastes.delete(m.id);
		} else if (m?.type === 'exported') {
			this.exports.get(m.id)?.(m);
			this.exports.delete(m.id);
		} else if (m) {
			this.setKeyboard(m.keyboard);
			if (m.fontScale !== this.fontScale) {
				this.fontScale = m.fontScale;
				mainWindow.localStorage.setItem(FONT_SCALE_KEY, String(m.fontScale));
				this._onDidChangeFontScale.fire(m.fontScale);
			}
		}
	}

	private measure(): void {
		if (this.port) {
			return; // التطبيقُ يخبر بها يقينًا
		}
		const viewport = mainWindow.visualViewport, active = getActiveElement();
		const height = viewport ? viewport.height * viewport.scale : mainWindow.innerHeight;
		this.setKeyboard(this.guess.update(mainWindow.innerWidth, height, !!active && isEditableElement(active)));
	}

	/**
	 * يأذن لحقل النصّ أن يفتح اللوحةَ أو يمنعه، والمؤشّرُ باقٍ فيه: لو نُزع منه لم يجد «نسخ» وأخواتُه محرّرًا تعمل فيه. ولوحةٌ
	 * موصولةٌ تكتب في الحالين. وفي التطبيق وحدَه: فتحُ اللوحة في المتصفّح ظنّ.
	 */
	private allowKeyboard(target: EventTarget | null): void {
		if (this.port && isHTMLElement(target) && target.matches(TEXT_INPUT)) {
			target.inputMode = this.intent.typing ? '' : 'none';
		}
	}

	private setKeyboard(open: boolean): void {
		if (open === this.keyboard) {
			return;
		}
		this.keyboard = open;
		const active = getActiveElement(), text = !!active?.matches(TEXT_INPUT);
		this.intent.keyboard(open, text ? 'text' : active?.closest(MENU) ? 'menu' : 'other');
		this.allowKeyboard(active);
		// من أغلق اللوحةَ في حقلٍ آخر يريد أن يقرأ: لو بقي المؤشّرُ فيه فتحتها اللمسةُ التالية أينما وقعت. ولوحةُ الأوامر تُغلق حين
		// تفقد المؤشّر، فتُترك. وفي التطبيق وحدَه كذلك.
		if (!open && !text && this.port && isHTMLElement(active) && isEditableElement(active) && !active.closest('.quick-input-widget')) {
			active.blur();
		}
		this._onDidChangeKeyboard.fire(open);
	}
}

registerSingleton(IMihrabShellService, MihrabShellService, InstantiationType.Delayed);

/** يرفض النافذةَ المستقلّة، ولا يكون إلّا في التطبيق [T982]. */
let refuseWindow: (() => never) | undefined;

// والطرفيّةُ يُخرجها المنبعُ من اللوحة، أو يُنشئها، قبل أن يطلب نافذتَها: فتُرفض في الخدمة نفسِها قبل ذلك. وفي الصنف لا في
// نسخته: الخدمةُ تُنشأ متأخّرةً ويُحفظ ما أُخذ من دوالّها.
const { moveIntoNewEditor, createTerminal } = TerminalService.prototype;
TerminalService.prototype.moveIntoNewEditor = function (source) {
	refuseWindow?.();
	return moveIntoNewEditor.call(this, source);
};
TerminalService.prototype.createTerminal = async function (options) {
	if ((options?.location as { viewColumn?: number } | undefined)?.viewColumn === AUX_WINDOW_GROUP) {
		refuseWindow?.();
	}
	return createTerminal.call(this, options);
};

export class MihrabPhoneShell extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabPhoneShell';

	private readonly context: IContextKey<boolean>;

	constructor(
		@IMihrabShellService shell: IMihrabShellService,
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IContextKeyService contextKeyService: IContextKeyService,
		@IQuickInputService quickInputService: IQuickInputService,
		@IContextMenuService contextMenuService: IContextMenuService,
		@IContextViewService contextViewService: IContextViewService,
		@IDialogService dialogService: IDialogService,
	) {
		super();
		this.context = MihrabKeyboardContext.bindTo(contextKeyService);
		if (!isMobile) {
			return;
		}

		this._register(shell.onDidChangeKeyboard(open => this.setKeyboard(open)));
		this.setKeyboard(shell.keyboard);
		const app = MihrabAppContext.bindTo(contextKeyService);
		app.set(shell.app);
		this._register(shell.onDidConnect(() => app.set(true)));
		const oneWindow = () => {
			// وخطأُ الإلغاء لا يُعرض عطلًا.
			refuseWindow = () => {
				dialogService.info('لا نوافذ مستقلة في تطبيق أندرويد', 'لم يُنقل شيء من مكانه.');
				throw new CancellationError();
			};
			// المنبعُ يفتح النافذةَ قبل أن ينقل إليها المحرّر، فإن رُفضت بقي ونصُّه مكانَهما [T982].
			const open = mainWindow.open;
			mainWindow.open = (url, target, features) => {
				if (opensDetachedWindow(url?.toString(), features)) {
					refuseWindow?.();
				}
				return open.call(mainWindow, url, target, features);
			};
		};
		if (shell.app) {
			oneWindow();
		} else {
			this._register(Event.once(shell.onDidConnect)(oneWindow));
		}

		const quickInput = this._register(shell.back.add(BackRank.QuickInput, () => quickInputService.cancel()));
		this._register(quickInputService.onShow(() => quickInput.set(true)));
		this._register(quickInputService.onHide(() => quickInput.set(false)));
		const menu = this._register(shell.back.add(BackRank.Menu, () => phoneMenuBack() || contextViewService.hideContextView(true)));
		this._register(contextMenuService.onDidShowContextMenu(() => menu.set(true)));
		this._register(contextMenuService.onDidHideContextMenu(() => menu.set(false)));
		// والسؤالُ فوق كلّ شيء، وقد يُفتح قبلنا أو ينتظر غيرُه دورَه: فيُقرأ ما بقي منها ولا يُعدّ.
		const { model } = dialogService as DialogService;
		const dialog = this._register(shell.back.add(BackRank.Dialog, () => this.pressEscape()));
		const asking = () => dialog.set(model.dialogs.length > 0);
		this._register(model.onWillShowDialog(asking));
		this._register(model.onDidShowDialog(asking));
		asking();
		// لمسةٌ حول القائمة تأخذ المؤشّرَ منها إلى لا مكان فلا تعيده إلى المحرّر: نمنعها ونغلق القائمةَ نحن.
		this._register(addDisposableListener(mainWindow, EventType.MOUSE_DOWN, e => {
			const target = e.composedPath()[0];
			if (isHTMLElement(target) && target.classList.contains('context-view-block')) {
				e.preventDefault();
				contextViewService.hideContextView(true);
			}
		}, true));
	}

	/** المنضدةُ لا تعطي ما يغلق نافذةَ سؤال، ومفتاحُ الهروب يلغيها. وما لا يُلغى منها يبقى، ولا يغادر الرجوعُ محراب. */
	private pressEscape(): void {
		for (const type of [EventType.KEY_DOWN, EventType.KEY_UP]) {
			(getActiveElement() ?? mainWindow).dispatchEvent(new KeyboardEvent(type, { key: 'Escape', code: 'Escape', keyCode: 27, bubbles: true, cancelable: true, composed: true }));
		}
	}

	private setKeyboard(open: boolean): void {
		this.layoutService.mainContainer.classList.toggle(KEYBOARD_CLASS, open);
		this.context.set(open);
	}
}

registerWorkbenchContribution2(MihrabPhoneShell.ID, MihrabPhoneShell, WorkbenchPhase.BlockRestore);
