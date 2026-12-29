import XCTest

final class TypingTests: XCTestCase {
    private let app = XCUIApplication()
    private func find(_ f: String, _ v: Any) -> XCUIElement { app.descendants(matching: .any).matching(NSPredicate(format: f, argumentArray: [v])).firstMatch }
    private func key(_ names: [String]) {
        let p = NSPredicate(format: "label IN %@ OR identifier IN %@", names, names), k = app.descendants(matching: .any).matching(p).firstMatch
        guard k.waitForExistence(timeout: 5) else { print(app.debugDescription); return XCTFail("no key \(names)") }
        k.tap()
    }
    /// يبدل اللوحة بزر الكرة حتى تظهر العربية
    private func arabic() { for _ in 0..<4 where !app.keyboards.firstMatch.keys["س"].exists { key(["Next keyboard", "لوحة المفاتيح التالية"]); sleep(1) } }
    override func tearDown() { XCUIDevice.shared.orientation = .portrait }
    /// يلمس المحرر، ويكتب بأزرار اللوحة العربية زرًا زرًا، ويمسح حرفًا.
    func testArabicKeyboard() {
        guard reopenUntilOpened(app) else { return XCTFail("the folder stayed refused after three launches") }
        app.launchArguments = ["-stage", "typing"]; app.launch()
        let board = app.keyboards.firstMatch
        // ضابط: حقل أصلي
        let done = app.buttons["تم"]; XCTAssertTrue(done.waitForExistence(timeout: 60))
        XCTAssertTrue(board.waitForExistence(timeout: 10), "control: no keyboard in a native field")
        // شاشتا تعريف من آبل: الأولى عن السحب، والثانية بعد أول تبديل
        func skip() { for t in ["Continue", "متابعة"] where app.buttons[t].exists { app.buttons[t].tap(); sleep(1) } }
        skip(); arabic(); sleep(1); skip(); key(["س"]); key(["ل"]); shot("native"); done.tap()
        XCTAssertTrue(find("label CONTAINS %@", "TYPE-NOW").waitForExistence(timeout: 120), "editor not ready"); sleep(2)
        press { app.coordinate(withNormalizedOffset: CGVector(dx: 0.35, dy: 0.45)).tap() }; _ = board.waitForExistence(timeout: 10); shot("tap")
        guard board.exists else { return XCTFail("no keyboard after one tap in the editor") }
        arabic()
        for c in ["س", "ل", "ا", "م"] { key([c]) }
        key(["space", "مسافة", "المسافة"]); for c in ["ب", "ك", "ك"] { key([c]) }
        key(["delete", "Delete", "حذف"]); shot("typed")
        XCTAssertTrue(find("label CONTAINS %@", "T376-DONE").waitForExistence(timeout: 60), "typing check did not finish"); shot("end")
    }
    private func editor(_ stage: String, _ first: String) {
        app.launchArguments = ["-stage", stage]; app.launch(); XCTAssertTrue(find("label CONTAINS %@", first).waitForExistence(timeout: 120), "editor not ready"); sleep(2)
        press { app.coordinate(withNormalizedOffset: CGVector(dx: 0.35, dy: 0.45)).tap() }; XCTAssertTrue(app.keyboards.firstMatch.waitForExistence(timeout: 10), "no keyboard")
    }
    /// نص عربي طويل فيه همزات وأرقام وكلمة إنجليزية: يصل كله، بلا حرف ناقص أو مكرر.
    func testLongText() {
        editor("long", "STEP-long text")
        app.typeText("السلام عليكم ورحمة الله وبركاته، هذا نص طويل يكتبه المستخدم على الهاتف: لا يضيع منه حرف، ولا يتكرر. والهمزة أ إ آ ؤ ئ، والأرقام 123، وكلمة code بينها.")
        XCTAssertTrue(find("label CONTAINS %@", "T376-DONE").waitForExistence(timeout: 110)); shot("long text"); app.terminate()
    }
    /// السهم من لوحة مفاتيح خارجية، وسطر جديد من الأداة (لا من مفتاح Enter). واختصارات Command لا تُثبت هنا: الأداة ترسل الحرف بلا Command، وتضيع أولها حتى في حقل أصلي.
    func testHardwareKeys() {
        editor("keys", "STEP-typed"); let step = { (n: String) in XCTAssertTrue(self.find("label CONTAINS %@", "STEP-" + n).waitForExistence(timeout: 60), "stopped before " + n) }
        app.typeText("سطر أول\nسطر ثان") // ‏.return و.escape لا ترسلهما الأداة على iOS
        step("arrow"); app.typeKey(.upArrow, modifierFlags: []); app.typeText("X"); shot("arrow")
        XCTAssertTrue(find("label CONTAINS %@", "T376-DONE").waitForExistence(timeout: 90)); app.terminate()
    }
    /// الهاتف يُدار قبل أول لمسة: لمسة واحدة تظهر اللوحة، والثانية لا تخفيها.
    func testLandscapeKeyboard() {
        guard reopenUntilOpened(app) else { return XCTFail("the folder stayed refused after three launches") }
        app.launchArguments = ["-stage", "wide"]; app.launch(); let board = app.keyboards.firstMatch
        XCTAssertTrue(find("label CONTAINS %@", "TYPE-NOW").waitForExistence(timeout: 120), "editor not ready")
        XCUIDevice.shared.orientation = .landscapeLeft; sleep(4); let f = app.frame; XCTAssertGreaterThan(f.width, f.height, "the app did not turn")
        let spot = app.coordinate(withNormalizedOffset: CGVector(dx: 0.45, dy: 0.25)); press { spot.tap() } // السطر الأول: مع اللوحة لا يبقى للنص غيره تقريبًا
        let up = board.waitForExistence(timeout: 10); shot("landscape"); guard up else { return XCTFail("no keyboard after one tap in landscape") }
        sleep(2); spot.tap(); sleep(2); XCTAssertTrue(board.exists, "the second tap hid the keyboard")
        arabic(); key(["س"]); shot("landscape typed")
        XCTAssertTrue(find("label CONTAINS %@", "T376-DONE").waitForExistence(timeout: 60), "typing check did not finish")
        // قائمة فيها حقل كتابة صغير: الصفحة لا تكبر. الجواب في السجل، ويحكم عليه verdict.py
        find("label CONTAINS %@", "UTF-8").tap(); sleep(4); shot("landscape list")
    }
}
