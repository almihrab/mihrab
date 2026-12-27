import XCTest

final class PickerTests: XCTestCase {
    /// يختار مجلدًا من «على الـiPhone»، خارج حاوية التطبيق.
    func testPickFolder() {
        let app = XCUIApplication(); app.launchArguments = ["-stage", "picker"]
        // هذا أول تشغيل بعد تثبيت Xcode، وقد ترفضه خدمة آبل. الرسالة تقول: أغلق وافتح
        for _ in 0..<3 {
            app.launch(); guard choose(app) else { return }
            if !app.alerts[reopen].waitForExistence(timeout: 8) { break }
            shot("refused"); app.terminate(); sleep(2)
        }
        XCTAssertTrue(app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", "T376-DONE")).firstMatch.waitForExistence(timeout: 200), "tests did not finish"); shot("after")
        XCUIDevice.shared.press(.home); sleep(5); app.terminate()
    }
    /// مجلد محفوظ يُرفض دائمًا: لا يُحبس المستخدم خارج مجلداته، بل يغلق الرسالة ويختار.
    func testRepickAfterRefusal() {
        let app = XCUIApplication(); app.launchArguments = ["-stage", "repick", "-refuse", "YES"]; app.launch()
        XCTAssertTrue(app.alerts[reopen].waitForExistence(timeout: 60)); app.alerts[reopen].buttons["تابع بلا مجلد"].tap()
        guard choose(app) else { return }
        // النافذة الجديدة تفتح المجلد المختار، والرفض المصنوع باق، فتعود الرسالة
        XCTAssertTrue(app.alerts[reopen].waitForExistence(timeout: 60)); app.terminate()
    }
    /// خطأ عابر لم يزل في أربع محاولات: زر «أعد المحاولة» يفتح المجلد.
    func testRetryButton() {
        let app = XCUIApplication(); app.launchArguments = ["-stage", "busy", "-busy", "YES"]; app.launch()
        let a = app.alerts["تعذر فتح المجلد"]; XCTAssertTrue(a.waitForExistence(timeout: 60)); shot("busy"); a.buttons["أعد المحاولة"].tap()
        XCTAssertTrue(a.waitForNonExistence(timeout: 10))
        XCTAssertTrue(app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", "مشروع-خارجي")).firstMatch.waitForExistence(timeout: 60), "folder not opened"); shot("retried"); app.terminate()
    }
    /// المنتقي أُغلق بلا جواب: رسالة، لا صمت.
    func testSilentPicker() {
        let app = XCUIApplication(); app.launchArguments = ["-stage", "silent", "-silent", "YES"]; app.launch()
        guard choose(app) else { return }
        XCTAssertTrue(app.alerts[reopen].waitForExistence(timeout: 20), "no message"); shot("silent")
        app.alerts[reopen].buttons["تابع بلا مجلد"].tap()
        XCTAssertTrue(app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", "T376-DONE")).firstMatch.waitForExistence(timeout: 60)); app.terminate()
    }
}

let reopen = "أعد فتح محراب"
extension XCTestCase {
    func choose(_ app: XCUIApplication) -> Bool {
        func find(_ f: String, _ v: Any) -> XCUIElement { app.descendants(matching: .any).matching(NSPredicate(format: f, argumentArray: [v])).firstMatch }
        let cell = find("label BEGINSWITH %@", "مشروع-خارجي,"), exact = find("label == %@", "مشروع-خارجي")
        // «على الـiPhone» قد يكون موقعًا في القائمة، أو زر رجوع حين يفتح المنتقي على مجلد التطبيق
        let mine = find("label == %@", "On My iPhone"), browse = find("label IN %@", ["Browse", "استعراض", "تصفح"])
        let title = app.buttons.matching(NSPredicate(format: "label ENDSWITH %@", "Actions Menu")).firstMatch
        let menu = app.descendants(matching: .any).matching(NSPredicate(format: "label == %@ AND identifier != %@", "On My iPhone", "BackButton"))
        XCTAssertTrue(browse.waitForExistence(timeout: 120))
        var there = false
        for round in 0..<10 {
            there = cell.waitForExistence(timeout: round == 0 ? 15 : 6) || exact.exists
            if there { break }
            shot("round\(round)")
            // على Intel قائمة العنوان بدل زر الرجوع: الرجوع يسقط منتقي آبل في محاكي 26.5. وعلى arm نختبر الرجوع نفسه
            #if arch(x86_64)
            let useMenu = true
            #else
            let useMenu = false
            #endif
            if useMenu && title.exists && app.buttons["BackButton"].exists {
                title.tap(); let item = menu.element(boundBy: 0); if item.waitForExistence(timeout: 4) { item.tap() }
            } else if mine.exists { mine.tap() } else if browse.exists { browse.tap() }
        }
        guard there else { print(app.debugDescription); XCTFail("folder not in picker"); return false }
        (cell.exists ? cell : exact).tap()
        let open = app.buttons.matching(NSPredicate(format: "label IN %@", ["Open", "فتح"])).firstMatch
        XCTAssertTrue(open.waitForExistence(timeout: 15)); sleep(1); shot("inside"); open.tap()
        return true
    }
    /// أول تشغيل بعد التثبيت قد ترفضه خدمة آبل. نفعل ما تقوله الرسالة: نغلق ونفتح، ثلاث مرات على الأكثر.
    func reopenUntilOpened(_ app: XCUIApplication) -> Bool {
        let done = app.descendants(matching: .any).matching(NSPredicate(format: "label CONTAINS %@", "T376-DONE")).firstMatch
        for i in 1...3 {
            app.launchArguments = ["-stage", "reopen\(i)"]; app.launch()
            for _ in 0..<90 where !done.exists && !app.alerts[reopen].exists { sleep(1) }
            let was = app.alerts[reopen].exists; if was { shot("reopen\(i)") }
            app.terminate(); sleep(2); if !was { return true }
        }
        return false
    }
    func shot(_ n: String) {
        let a = XCTAttachment(screenshot: XCUIScreen.main.screenshot()); a.name = n; a.lifetime = .keepAlways; add(a)
    }
}
