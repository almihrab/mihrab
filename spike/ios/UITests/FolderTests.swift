import XCTest

/// أعطال المجلد المحفوظ التي نصنعها في المحاكي. بعد مرحلة again: هذه تفتح المجلد نفسه وتغير التبويب الظاهر فيه.
final class FolderTests: XCTestCase {
    override func setUp() { continueAfterFailure = false; XCTAssertTrue(reopenUntilOpened(XCUIApplication()), "the folder stayed refused after three launches") }
    /// عملية مرفوضة: رسالة بدل المنتقي في تشغيلين، ثم المنتقي مهما كان الجواب. وإغلاقه بلا اختيار يشرح ما حدث.
    func testBlockedPicker() {
        let app = XCUIApplication(), a = app.alerts[reopen], done = app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", "T376-DONE")).firstMatch
        for i in 1...3 {
            app.launchArguments = ["-stage", "blocked\(i)", "-refuseall", "YES"]; app.launch()
            if i == 3 {
                XCTAssertTrue(app.buttons["Browse"].waitForExistence(timeout: 90)); sleep(3); shot("before swipe")
                swipeAway(app)
            }
            XCTAssertTrue(a.waitForExistence(timeout: 90), "no message in launch \(i)"); shot("blocked\(i)"); a.buttons["حسنًا"].tap()
            XCTAssertTrue(done.waitForExistence(timeout: 60)); app.terminate(); sleep(2)
        }
    }
    private func swipeAway(_ app: XCUIApplication) { app.coordinate(withNormalizedOffset: CGVector(dx: 0.64, dy: 0.1)).press(forDuration: 0.1, thenDragTo: app.coordinate(withNormalizedOffset: CGVector(dx: 0.64, dy: 0.98))) }
    /// مجلد محفوظ يُرفض دائمًا: لا يُحبس المستخدم خارج مجلداته، بل يغلق الرسالة ويختار.
    func testRepickAfterRefusal() {
        let app = XCUIApplication(), a = app.alerts[reopen]; app.launchArguments = ["-stage", "repick", "-refuse", "YES"]
        for _ in 0..<2 {
            app.launch(); XCTAssertTrue(a.waitForExistence(timeout: 60)); a.buttons["تابع بلا مجلد"].tap()
            guard choose(app) else { return }
            // النافذة الجديدة تفتح المجلد المختار، والرفض المصنوع باق، فتعود الرسالة
            if a.waitForExistence(timeout: 60) { app.terminate(); return }
            // منتقي آبل لا يجيب أحيانًا، ولا يكشفه سؤالنا قبله. يغلقه المستخدم، فتقول له الرسالة أن يعيد فتح التطبيق
            shot("no answer"); swipeAway(app); XCTAssertTrue(a.waitForExistence(timeout: 30), "a picker that does not answer was closed, and nothing was said"); shot("told"); app.terminate(); sleep(2)
        }
        XCTFail("the picker did not answer in two launches")
    }
    /// خطأ عابر لم يزل في أربع محاولات: زر «أعد المحاولة» يفتح المجلد.
    func testRetryButton() {
        let app = XCUIApplication(); app.launchArguments = ["-stage", "busy", "-busy", "YES"]; app.launch()
        let a = app.alerts["تعذر فتح المجلد"]; XCTAssertTrue(a.waitForExistence(timeout: 60)); shot("busy"); a.buttons["أعد المحاولة"].tap()
        XCTAssertTrue(a.waitForNonExistence(timeout: 10))
        XCTAssertTrue(app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", "مشروع-خارجي")).firstMatch.waitForExistence(timeout: 60), "folder not opened"); shot("retried"); app.terminate()
    }
    /// مجلد محفوظ معلق، كمجلد سحابي بلا شبكة: رسالة بعد عشر ثوان، وزر «أعد المحاولة» يفتحه.
    func testHangingFolder() {
        let app = XCUIApplication(); app.launchArguments = ["-stage", "hang", "-hang", "YES"]; app.launch()
        let a = app.alerts["تعذر فتح المجلد"]; XCTAssertTrue(a.waitForExistence(timeout: 60)); a.buttons["أعد المحاولة"].tap()
        XCTAssertTrue(app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", "مشروع-خارجي")).firstMatch.waitForExistence(timeout: 60), "folder not opened")
        XCTAssertTrue(app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", "T376-DONE")).firstMatch.waitForExistence(timeout: 120), "the folder stopped working after the late answer"); app.terminate()
    }
    /// رابط خارجي: تسأل الورشة عن النطاق، ثم يفتحه المتصفح. وتنزيل ملف يسأل أين يحفظ. ثم تحاول الصفحة أن تغادر فلا تغادر.
    func testLinkAndDownload() {
        let app = XCUIApplication(), browser = XCUIApplication(bundleIdentifier: "com.apple.mobilesafari"); app.launchArguments = ["-stage", "links"]; app.launch()
        let open = app.buttons["فتح"].firstMatch; XCTAssertTrue(open.waitForExistence(timeout: 90), "no question about the site"); shot("link"); open.tap()
        XCTAssertTrue(browser.wait(for: .runningForeground, timeout: 30), "the browser did not open"); sleep(2); app.activate()
        let save = app.buttons.matching(NSPredicate(format: "label IN %@", ["Save", "حفظ"])).firstMatch
        XCTAssertTrue(save.waitForExistence(timeout: 60), "not asked where to save"); sleep(2); shot("download"); save.tap()
        let both = app.buttons["Keep Both"]; if both.waitForExistence(timeout: 5) { both.tap() }
        XCTAssertTrue(save.waitForExistence(timeout: 30), "the second file was lost"); sleep(2); shot("second download"); save.tap()
        if both.waitForExistence(timeout: 5) { both.tap() }
        let big = app.alerts["لم يُنزَّل «كبير.bin»"]; XCTAssertTrue(big.waitForExistence(timeout: 150), "a big file dropped in silence"); shot("big file"); big.buttons["حسنًا"].tap()
        let mail = app.alerts["كتابة رسالة إلى هذا العنوان؟"]; XCTAssertTrue(mail.waitForExistence(timeout: 120), "mail opened without a question"); shot("mail"); mail.buttons["إلغاء"].tap()
        sleep(6); shot("after leaving"); XCTAssertTrue(app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", "T376-DONE")).firstMatch.waitForExistence(timeout: 30), "the window left the workbench"); app.terminate()
    }
    /// المجلد المختار لا يصل في مهلته: رسالة بلا «أعد المحاولة»، فهو لا يفتح المجلد المختار، ثم اختيار جديد يفتحه.
    func testLatePick() {
        let app = XCUIApplication(); app.launchArguments = ["-stage", "late", "-late", "YES"]; app.launch()
        guard choose(app) else { return }
        let a = app.alerts["تأخر المجلد"]; XCTAssertTrue(a.waitForExistence(timeout: 60)); shot("late")
        XCTAssertFalse(a.buttons["أعد المحاولة"].exists, "a retry button that opens another folder"); a.buttons["حسنًا"].tap()
        guard choose(app) else { return }
        XCTAssertTrue(app.buttons["Browse"].waitForNonExistence(timeout: 20)); sleep(8); app.terminate()
    }
    /// خدمة آبل لا تجيب عن السؤال: المنتقي يظهر بعد ثانيتين، ويفتح المجلد.
    func testSlowService() {
        let app = XCUIApplication(); app.launchArguments = ["-stage", "slow", "-slow", "YES"]; app.launch()
        guard choose(app) else { return }
        XCTAssertTrue(app.buttons["Browse"].waitForNonExistence(timeout: 20)); sleep(8); app.terminate()
    }
}
