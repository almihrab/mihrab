import XCTest

final class PickerTests: XCTestCase {
    /// يختار مجلدًا من «على الـiPhone»، خارج حاوية التطبيق.
    func testPickFolder() {
        let app = XCUIApplication(); app.launchArguments = ["-stage", "picker"]; app.launch()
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
        guard there else { print(app.debugDescription); return XCTFail("folder not in picker") }
        (cell.exists ? cell : exact).tap()
        let open = app.buttons.matching(NSPredicate(format: "label IN %@", ["Open", "فتح"])).firstMatch
        XCTAssertTrue(open.waitForExistence(timeout: 15)); sleep(1); shot("inside"); open.tap()
        XCTAssertTrue(find("label CONTAINS %@", "T376-DONE").waitForExistence(timeout: 200), "tests did not finish"); shot("after")
        XCUIDevice.shared.press(.home); sleep(5); app.terminate()
    }
    private func shot(_ n: String) {
        let a = XCTAttachment(screenshot: XCUIScreen.main.screenshot()); a.name = n; a.lifetime = .keepAlways; add(a)
    }
}
