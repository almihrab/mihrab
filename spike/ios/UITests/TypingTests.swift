import XCTest

final class TypingTests: XCTestCase {
    /// يلمس المحرر، ويكتب بأزرار اللوحة العربية زرًا زرًا، ويمسح حرفًا.
    func testArabicKeyboard() {
        let app = XCUIApplication(); app.launchArguments = ["-stage", "typing"]; app.launch()
        func find(_ f: String, _ v: Any) -> XCUIElement { app.descendants(matching: .any).matching(NSPredicate(format: f, argumentArray: [v])).firstMatch }
        XCTAssertTrue(find("label CONTAINS %@", "TYPE-NOW").waitForExistence(timeout: 120), "editor not ready"); sleep(2)
        let board = app.keyboards.firstMatch
        for y in [0.3, 0.4, 0.25] where !board.exists { app.coordinate(withNormalizedOffset: CGVector(dx: 0.4, dy: y)).tap(); _ = board.waitForExistence(timeout: 8) }
        shot("keyboard")
        guard board.exists else { return XCTFail("no keyboard") }
        // شرح لوحة آبل الأولى، إن ظهر
        for t in ["Continue", "متابعة"] where app.buttons[t].exists { app.buttons[t].tap() }
        func key(_ names: [String]) {
            let p = NSPredicate(format: "label IN %@ OR identifier IN %@", names, names), k = board.descendants(matching: .any).matching(p).firstMatch
            guard k.waitForExistence(timeout: 5) else { print(app.debugDescription); return XCTFail("no key \(names)") }
            k.tap()
        }
        for c in ["س", "ل", "ا", "م"] { key([c]) }
        key(["space", "مسافة", "المسافة"]); for c in ["ب", "ك", "ك"] { key([c]) }
        key(["delete", "Delete", "حذف"]); shot("typed")
        XCTAssertTrue(find("label CONTAINS %@", "T376-DONE").waitForExistence(timeout: 60), "typing check did not finish"); shot("end")
    }
    private func shot(_ n: String) {
        let a = XCTAttachment(screenshot: XCUIScreen.main.screenshot()); a.name = n; a.lifetime = .keepAlways; add(a)
    }
}
