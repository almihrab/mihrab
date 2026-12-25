import XCTest

final class TypingTests: XCTestCase {
    /// يلمس المحرر، ويكتب بأزرار اللوحة العربية زرًا زرًا، ويمسح حرفًا.
    func testArabicKeyboard() {
        let app = XCUIApplication(); app.launchArguments = ["-stage", "typing"]; app.launch()
        func find(_ f: String, _ v: Any) -> XCUIElement { app.descendants(matching: .any).matching(NSPredicate(format: f, argumentArray: [v])).firstMatch }
        let board = app.keyboards.firstMatch
        func key(_ names: [String]) {
            let p = NSPredicate(format: "label IN %@ OR identifier IN %@", names, names), k = app.descendants(matching: .any).matching(p).firstMatch
            guard k.waitForExistence(timeout: 5) else { print(app.debugDescription); return XCTFail("no key \(names)") }
            k.tap()
        }
        /// يبدل اللوحة بزر الكرة حتى تظهر العربية
        func arabic() { for _ in 0..<4 where !board.keys["س"].exists { key(["Next keyboard", "لوحة المفاتيح التالية"]); sleep(1) } }
        // ضابط: حقل أصلي
        let done = app.buttons["تم"]; XCTAssertTrue(done.waitForExistence(timeout: 60))
        XCTAssertTrue(board.waitForExistence(timeout: 10), "control: no keyboard in a native field")
        // شاشتا تعريف من آبل: الأولى عن السحب، والثانية بعد أول تبديل
        func skip() { for t in ["Continue", "متابعة"] where app.buttons[t].exists { app.buttons[t].tap(); sleep(1) } }
        skip(); arabic(); sleep(1); skip(); key(["س"]); key(["ل"]); shot("native"); done.tap()
        XCTAssertTrue(find("label CONTAINS %@", "TYPE-NOW").waitForExistence(timeout: 120), "editor not ready"); sleep(2)
        app.coordinate(withNormalizedOffset: CGVector(dx: 0.35, dy: 0.45)).tap(); _ = board.waitForExistence(timeout: 10); shot("tap")
        guard board.exists else { return XCTFail("no keyboard after one tap in the editor") }
        arabic()
        for c in ["س", "ل", "ا", "م"] { key([c]) }
        key(["space", "مسافة", "المسافة"]); for c in ["ب", "ك", "ك"] { key([c]) }
        key(["delete", "Delete", "حذف"]); shot("typed")
        XCTAssertTrue(find("label CONTAINS %@", "T376-DONE").waitForExistence(timeout: 60), "typing check did not finish"); shot("end")
    }
    private func shot(_ n: String) {
        let a = XCTAttachment(screenshot: XCUIScreen.main.screenshot()); a.name = n; a.lifetime = .keepAlways; add(a)
    }
}
