/*---------------------------------------------------------------------------------------------
 *  رُقعة نواة محراب — اسمُ الزرّ بالضغط المطوّل على الهاتف (الطبقة 3) [PHN-01 · T679].
 *
 *  زرٌّ بأيقونةٍ وحدَها يقول الحاسوبُ اسمَه حين تقف عليه الفأرة، ولا فأرةَ على الهاتف. فمن أطال الضغطَ رأى اسمَه فوق إصبعه،
 *  ورفعُها بعده لا يشغّل الزرّ. وقارئُ الشاشة يعرف الاسمَ بلا هذا. يستورده ‏workbench.web.main.ts وحدَه
 *  (‏build/patch_phone_mode.py). وما يُكتب وأين في ‏mihrabNames.ts.
 *--------------------------------------------------------------------------------------------*/

import './media/mihrabButtonNames.css';
import { $, addDisposableListener, append, EventType, isHTMLElement } from '../../base/browser/dom.js';
import { EventType as TouchEventType } from '../../base/browser/touch.js';
import { mainWindow } from '../../base/browser/window.js';
import { disposableTimeout } from '../../base/common/async.js';
import { Disposable, MutableDisposable } from '../../base/common/lifecycle.js';
import { isMobile } from '../../base/common/platform.js';
import { IWorkbenchContribution, registerWorkbenchContribution2, WorkbenchPhase } from '../common/contributions.js';
import { IWorkbenchLayoutService } from '../services/layout/browser/layoutService.js';
import { buttonName, namePlace } from './mihrabNames.js';
import { PHONE_CLASS } from './mihrabPhone.js';
import { IMihrabShellService } from './mihrabPhoneShell.js';

/** متى يظهر الاسم: دون مهلة المنبع (700)، وقائمةُ النظام إن سبقته تُمنع. وكم يتحرّك الإصبعُ قبل أن يصير تمريرًا. */
const HOLD_AFTER = 450, HOLD_MOVE = 10;

/** كم يبقى بعد رفع الإصبع، وكم يستغرق زوالُه (كما في الورقة). */
const STAYS = 1500, FADES = 150;

/** ما يأتي بعد رفع الإصبع من نقرةٍ يصل في هذه المدّة. وما بعدها ليس من هذا الضغط. */
const LATE = 400;

const BUTTONS = 'button[aria-label], .action-label[aria-label]';

/** التنقّلُ السفليُّ أسماؤه تحته، وصفُّ المفاتيح يكرّر المفتاحَ ما دام مضغوطًا. */
const NOT_HERE = '.mihrab-phone-nav, .mihrab-key-row';

export class MihrabButtonNames extends Disposable implements IWorkbenchContribution {

	static readonly ID = 'workbench.contrib.mihrabButtonNames';

	/** لا يقرؤه قارئُ الشاشة: هو اسمُ الزرّ نفسُه. */
	private readonly element = $('.mihrab-button-name', { 'aria-hidden': 'true' });
	private readonly press = this._register(new MutableDisposable());
	private readonly leaving = this._register(new MutableDisposable());
	private readonly release = this._register(new MutableDisposable());
	private pressed: PointerEvent | undefined;
	/** ظهر الاسمُ لهذا الضغط: لا يشغّل الزرَّ ولا يفتح قائمة. */
	private held = false;

	constructor(
		@IWorkbenchLayoutService private readonly layoutService: IWorkbenchLayoutService,
		@IMihrabShellService private readonly shell: IMihrabShellService,
	) {
		super();
		if (!isMobile) {
			return;
		}
		this._register(addDisposableListener(mainWindow, EventType.POINTER_DOWN, e => this.down(e), true));
		this._register(addDisposableListener(mainWindow, EventType.POINTER_MOVE, e => {
			if (this.pressed && Math.hypot(e.clientX - this.pressed.clientX, e.clientY - this.pressed.clientY) > HOLD_MOVE) {
				this.hide();
			}
		}, true));
		for (const type of [EventType.POINTER_UP, 'pointercancel']) {
			this._register(addDisposableListener(mainWindow, type, () => this.up(), true));
		}
		this._register(addDisposableListener(mainWindow, EventType.RESIZE, () => this.hide()));
		this._register(shell.onDidChangeKeyboard(() => this.hide()));
		// المنبعُ يجيب الضغطَ المطوّلَ بعد رفعه بقائمة الأقسام، والقصيرَ بتشغيل الزرّ. وقائمةُ النظام قد تسبق الاسمَ عند من قصّر مهلتَها.
		for (const type of [EventType.CONTEXT_MENU, TouchEventType.Contextmenu, TouchEventType.Tap, EventType.MOUSE_DOWN, EventType.MOUSE_UP, EventType.CLICK]) {
			this._register(addDisposableListener(mainWindow, type, (e: Event) => {
				if (this.held || (this.press.value && type === EventType.CONTEXT_MENU)) {
					e.preventDefault();
					e.stopPropagation();
				}
			}, true));
		}
		this._register({ dispose: () => this.element.remove() });
	}

	private down(e: PointerEvent): void {
		this.hide();
		if (!e.isPrimary) {
			return; // إصبعٌ ثانية: لا اسمَ لها، والزرُّ الذي ظهر اسمُه بالأولى لا يعمل
		}
		this.release.clear();
		this.held = false;
		this.pressed = e;
		const container = this.layoutService.mainContainer;
		const button = e.pointerType === 'touch' && container.classList.contains(PHONE_CLASS) && isHTMLElement(e.target) ? e.target.closest<HTMLElement>(BUTTONS) : null;
		// ما كُتب اسمُه عليه يُقرأ. والأيقونةُ ليست نصًّا.
		if (!button || !container.contains(button) || button.textContent?.trim() || button.closest(NOT_HERE)) {
			return;
		}
		const name = buttonName(button.getAttribute('aria-label'));
		if (name) {
			this.press.value = disposableTimeout(() => this.show(button, name), HOLD_AFTER);
		}
	}

	private show(button: HTMLElement, name: string): void {
		this.press.clear();
		if (!button.isConnected) {
			return;
		}
		this.held = true;
		this.shell.held();
		this.shell.tap();
		const container = this.layoutService.mainContainer, at = container.getBoundingClientRect();
		this.element.textContent = name;
		this.element.style.left = this.element.style.top = '0'; // يُقاس حيث لا تضيّقه الحافة
		append(container, this.element);
		const { left, top } = namePlace(button.getBoundingClientRect(), this.element.getBoundingClientRect(), { width: mainWindow.innerWidth, height: mainWindow.innerHeight });
		this.element.style.left = `${left - at.left}px`;
		this.element.style.top = `${top - at.top}px`;
	}

	private up(): void {
		this.press.clear();
		this.pressed = undefined;
		if (!this.held) {
			return;
		}
		this.release.value = disposableTimeout(() => this.held = false, LATE);
		if (this.element.isConnected) {
			this.leaving.value = disposableTimeout(() => {
				this.element.classList.add('leaving');
				this.leaving.value = disposableTimeout(() => this.hide(), FADES);
			}, STAYS);
		}
	}

	private hide(): void {
		this.press.clear();
		this.leaving.clear();
		this.element.remove();
		this.element.classList.remove('leaving');
	}
}

registerWorkbenchContribution2(MihrabButtonNames.ID, MihrabButtonNames, WorkbenchPhase.AfterRestored);
